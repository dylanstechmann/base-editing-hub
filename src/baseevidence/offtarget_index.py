"""Streaming FASTA seed index (SQLite) for genome-scale Cas off-target candidate scans.

The index stores only PAM-adjacent protospacer sites from both strands, with deterministic
fixed-width spacer chunks. A query for at most `m` mismatches reads the first `m + 1` chunks:
with `m + 1` chunks and at most `m` mismatches, at least one chunk must be exact, so no
seed-recoverable hit is lost. Indexing is pure standard library and streaming; only
PAM-adjacent chunks are materialized, never the whole genome in memory.

The index digest covers the configuration, every site row and every seed row, so
verification detects altered or deleted seed rows, not just edited site coordinates.
"""

from __future__ import annotations

import array
import gzip
import hashlib
import json
import os
import sqlite3
import tempfile
import threading
import time
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any
from urllib.parse import quote

from baseevidence.site_analysis import IUPAC_MAP, _matches_iupac

_IUPAC_COMPLEMENT = {
    "A": "T", "C": "G", "G": "C", "T": "A",
    "R": "Y", "Y": "R", "S": "S", "W": "W",
    "K": "M", "M": "K", "B": "V", "V": "B",
    "D": "H", "H": "D", "N": "N",
}
_IUPAC_COMPLEMENT_TRANS = str.maketrans(_IUPAC_COMPLEMENT)
_IUPAC_DELETE_TRANS = str.maketrans("", "", "".join(IUPAC_MAP))
_ACGT_DELETE_TRANS = str.maketrans("", "", "ACGT")
_ACGT_SET = frozenset("ACGT")


def _reverse_complement_iupac(sequence: str) -> str:
    return sequence.translate(_IUPAC_COMPLEMENT_TRANS)[::-1]


INDEX_FORMAT = "baseevidence-offtarget-index/2"
DIGEST_ORDER_PK = "pk_v2"
DEFAULT_CHUNK_COUNT = 7
MAX_SUPPORTED_MISMATCHES = 6
DEFAULT_BLOCK_SIZE = 1 << 20
SQL_FETCH_BATCH = 20000
SQL_INSERT_BATCH = 100000
_BUILD_PAGE_SIZE = 16384
_CACHE_SIZE_KIB = -131072
_SEED_BUFFER_LIMIT = 32_000_000
_MAX_UINT32 = 0xFFFFFFFF
_MULTI_SITE_ROWS = 100
_MULTI_SEED_ROWS = 200
_SEEN_BYTEARRAY_CAP = 64_000_000
_SITE_MULTI_SQL = "INSERT INTO sites VALUES " + ",".join(["(?, ?, ?, ?, ?, ?, ?, ?, ?)"] * _MULTI_SITE_ROWS)
_SEED_MULTI_SQL = "INSERT INTO seeds VALUES " + ",".join(["(?, ?, ?)"] * _MULTI_SEED_ROWS)
_SENTINEL = object()
_TEMP_DIR_LOCK = threading.Lock()
_TEMP_DIR_ACTIVE = 0
_TEMP_DIR_PREV: str | None = None

SCHEMA_SQL = """
CREATE TABLE meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE sites (
    id INTEGER PRIMARY KEY,
    record TEXT NOT NULL,
    strand TEXT NOT NULL,
    start INTEGER NOT NULL,
    end INTEGER NOT NULL,
    pam_start INTEGER NOT NULL,
    pam_end INTEGER NOT NULL,
    site TEXT NOT NULL,
    pam TEXT NOT NULL
);
CREATE TABLE seeds (
    chunk_ix INTEGER NOT NULL,
    seed TEXT NOT NULL,
    site_id INTEGER NOT NULL,
    PRIMARY KEY (chunk_ix, seed, site_id)
) WITHOUT ROWID;
"""


class IndexFormatError(ValueError):
    """Raised when an index cache is missing, corrupt, or incompatible."""


def chunk_layout(spacer_length: int, chunk_count: int = DEFAULT_CHUNK_COUNT) -> tuple[tuple[int, ...], tuple[int, ...]]:
    """Return deterministic (offsets, lengths) for near-equal spacer chunks."""
    if spacer_length < chunk_count:
        raise ValueError("spacer length must be at least the chunk count")
    base, extra = divmod(spacer_length, chunk_count)
    lengths = tuple([base + 1] * extra + [base] * (chunk_count - extra))
    offsets: list[int] = []
    cursor = 0
    for length in lengths:
        offsets.append(cursor)
        cursor += length
    return tuple(offsets), lengths


def _is_gzip(path: Path) -> bool:
    if path.suffix.lower() == ".gz":
        return True
    with path.open("rb") as handle:
        return handle.peek(2)[:2] == b"\x1f\x8b"


def _iter_fasta_lines(path: Path) -> Iterator[tuple[str, str]]:
    """Yield ("header", name) and ("sequence", block) events from plain or gzip FASTA."""
    opener = gzip.open if _is_gzip(path) else open
    seen: set[str] = set()
    current: str | None = None
    auto_index = 0
    with opener(path, "rt", encoding="utf-8", newline=None) as handle:
        for raw_line in handle:
            line = raw_line.strip()
            if not line:
                continue
            if line.startswith(">"):
                header = line[1:].strip().split()[0] if line[1:].strip() else f"record_{auto_index + 1}"
                auto_index += 1
                if header in seen:
                    raise IndexFormatError(f"Duplicate FASTA record header: {header}")
                seen.add(header)
                current = header
                yield "header", header
                continue
            sequence = "".join(line.split()).upper()
            if not sequence:
                continue
            if current is None:
                current = "sequence_1"
                auto_index += 1
                seen.add(current)
                yield "header", current
            if sequence.translate(_IUPAC_DELETE_TRANS):
                invalid = sorted({ch for ch in sequence if ch not in IUPAC_MAP})
                raise IndexFormatError(f"FASTA sequence contains unsupported characters: {', '.join(invalid)}")
            yield "sequence", sequence
    if not seen:
        raise IndexFormatError("FASTA input contains no sequences")


def _digest_source(path: Path) -> tuple[str, dict[str, int]]:
    """First pass: hashes normalized FASTA content and records per-record lengths."""
    digest = hashlib.sha256()
    lengths: dict[str, int] = {}
    current: str | None = None
    for kind, value in _iter_fasta_lines(path):
        if kind == "header":
            current = value
            lengths[current] = 0
            digest.update(f">{value}\n".encode())
        else:
            assert current is not None
            lengths[current] += len(value)
            digest.update(value.encode())
    if any(length == 0 for length in lengths.values()):
        empty = [name for name, length in lengths.items() if length == 0]
        raise IndexFormatError(f"FASTA records contain no sequence: {', '.join(empty)}")
    return digest.hexdigest(), lengths


def _longest_acgt_run(pattern: str) -> tuple[int | None, str | None]:
    """Return (start_index, substring) of the longest contiguous A/C/G/T literal inside PAM."""
    best_start: int | None = None
    best_len = 0
    cur_start: int | None = None
    cur_len = 0
    for ix, code in enumerate(pattern):
        if code in _ACGT_SET:
            if cur_start is None:
                cur_start = ix
                cur_len = 1
            else:
                cur_len += 1
            if cur_len > best_len:
                best_start = cur_start
                best_len = cur_len
        else:
            cur_start = None
            cur_len = 0
    if best_start is None or best_len == 0:
        return None, None
    return best_start, pattern[best_start : best_start + best_len]


def _site_rows(
    path: Path,
    *,
    pam: str,
    spacer_length: int,
    chunk_count: int,
    block_size: int,
    source_stats: dict[str, Any] | None = None,
) -> Iterator[tuple[Any, ...]]:
    """Single-pass stream of both strands yielding indexed site rows and optionally recording source digest/lengths."""
    offsets, lengths = chunk_layout(spacer_length, chunk_count)
    chunk_slices = tuple((ix, off, off + ln) for ix, (off, ln) in enumerate(zip(offsets, lengths)))
    window = spacer_length + len(pam)
    current: str | None = None
    buffer = ""
    buffer_start = 0

    literal_index, literal = _longest_acgt_run(pam)
    literal_end = (literal_index + len(literal)) if (literal_index is not None and literal is not None) else -1
    pam_len = len(pam)
    non_literal_checks = tuple(
        (ix, frozenset(IUPAC_MAP[code]))
        for ix, code in enumerate(pam)
        if not (literal_index is not None and literal_index <= ix < literal_end)
    )

    digest = hashlib.sha256() if source_stats is not None else None
    record_lengths: dict[str, int] = {}

    def pam_starts(scan_text: str, limit: int) -> Iterator[int]:
        max_pam_start = limit + spacer_length - 1
        if literal is None or literal_index is None:
            for local in range(limit):
                yield local + spacer_length
            return
        cursor = spacer_length + literal_index
        end_bound = max_pam_start + literal_index + len(literal)
        find = scan_text.find
        while True:
            found = find(literal, cursor, end_bound)
            if found < 0:
                return
            yield found - literal_index
            cursor = found + 1

    def emit(buffer_text: str, buffer_global: int, limit: int) -> Iterator[tuple[Any, ...]]:
        rc_buffer = _reverse_complement_iupac(buffer_text)
        buffer_len = len(buffer_text)
        acgt_delete = _ACGT_DELETE_TRANS
        for strand, scan_text in (("+", buffer_text), ("-", rc_buffer)):
            is_plus = strand == "+"
            for pam_start in pam_starts(scan_text, limit):
                pam_sequence = scan_text[pam_start : pam_start + pam_len]
                if non_literal_checks:
                    matched = True
                    for ix, allowed in non_literal_checks:
                        if pam_sequence[ix] not in allowed:
                            matched = False
                            break
                    if not matched:
                        continue
                elif not _matches_iupac(pam_sequence, pam):
                    continue
                site = scan_text[pam_start - spacer_length : pam_start]
                if is_plus:
                    start0 = buffer_global + pam_start - spacer_length
                    pam_start0 = start0 + spacer_length
                    pam_end0 = pam_start0 + pam_len
                else:
                    start0 = buffer_global + buffer_len - pam_start
                    pam_start0 = start0 - pam_len
                    pam_end0 = start0
                if not site.translate(acgt_delete):
                    seeds = [(ix, site[lo:hi]) for ix, lo, hi in chunk_slices]
                else:
                    seeds = []
                    for ix, lo, hi in chunk_slices:
                        seed = site[lo:hi]
                        if not seed.translate(acgt_delete):
                            seeds.append((ix, seed))
                yield (
                    current,
                    strand,
                    start0 + 1,
                    start0 + spacer_length,
                    pam_start0 + 1,
                    pam_end0,
                    site,
                    pam_sequence,
                    seeds,
                )

    for kind, value in _iter_fasta_lines(path):
        if kind == "header":
            if current is not None:
                limit = max(0, len(buffer) - window + 1)
                if limit:
                    yield from emit(buffer, buffer_start, limit)
            current = value
            record_lengths[current] = 0
            if digest is not None:
                digest.update(f">{value}\n".encode())
            buffer = ""
            buffer_start = 0
            continue
        assert current is not None
        record_lengths[current] += len(value)
        if digest is not None:
            digest.update(value.encode())
        for piece_start in range(0, len(value), block_size):
            buffer += value[piece_start : piece_start + block_size]
            while len(buffer) >= block_size + window:
                limit = len(buffer) - window + 1
                yield from emit(buffer, buffer_start, limit)
                buffer = buffer[limit:]
                buffer_start += limit
    if current is not None:
        limit = max(0, len(buffer) - window + 1)
        if limit:
            yield from emit(buffer, buffer_start, limit)
    if any(length == 0 for length in record_lengths.values()):
        empty = [name for name, length in record_lengths.items() if length == 0]
        raise IndexFormatError(f"FASTA records contain no sequence: {', '.join(empty)}")
    if source_stats is not None:
        assert digest is not None
        source_stats["source_digest"] = digest.hexdigest()
        source_stats["record_lengths"] = record_lengths


def _hash_sites(connection: sqlite3.Connection, digest: hashlib._Hash) -> None:
    """Hash every site row in deterministic coordinate order, rejecting NULL or non-canonical types."""
    cursor = connection.execute(
        "SELECT CASE WHEN "
        "typeof(record) = 'text' AND typeof(strand) = 'text' "
        "AND typeof(start) = 'integer' AND typeof(end) = 'integer' "
        "AND typeof(pam_start) = 'integer' AND typeof(pam_end) = 'integer' "
        "AND typeof(site) = 'text' AND typeof(pam) = 'text' "
        "THEN record || char(9) || strand || char(9) || start || char(9) || end || char(9) || "
        "pam_start || char(9) || pam_end || char(9) || site || char(9) || pam || char(10) "
        "ELSE NULL END "
        "FROM sites ORDER BY record, strand, start, end, site, pam"
    )
    while True:
        batch = cursor.fetchmany(SQL_FETCH_BATCH)
        if not batch:
            break
        try:
            digest.update("".join(row[0] for row in batch).encode())
        except TypeError as exc:
            raise IndexFormatError("Index sites table contains NULL or non-canonical column types") from exc


def _scan_seeds_pk_v2_streaming(
    connection: sqlite3.Connection,
    digest: hashlib._Hash,
    *,
    max_site_id: int | None,
) -> tuple[int, int] | None:
    """Streaming single-scan fallback for pk_v2 seed hashing (and optional count validation)."""
    cursor = connection.execute("SELECT chunk_ix, seed, site_id FROM seeds ORDER BY chunk_ix, seed, site_id")
    if max_site_id is None:
        while True:
            batch = cursor.fetchmany(SQL_FETCH_BATCH)
            if not batch:
                break
            digest.update("".join(f"{r[0]}\t{r[1]}\t{r[2]}\n" for r in batch).encode())
        return None
    cap = min(max(0, max_site_id), _SEEN_BYTEARRAY_CAP)
    seen = bytearray(cap + 1)
    extra_seen: set[int] = set()
    seed_rows = 0
    while True:
        batch = cursor.fetchmany(SQL_FETCH_BATCH)
        if not batch:
            break
        seed_rows += len(batch)
        for cix, sd, sid in batch:
            if type(cix) is not int or type(sd) is not str or type(sid) is not int:
                raise IndexFormatError("Index seeds table contains non-canonical column types")
            if 0 <= sid <= cap:
                seen[sid] = 1
            else:
                extra_seen.add(sid)
        digest.update("".join(f"{r[0]}\t{r[1]}\t{r[2]}\n" for r in batch).encode())
    return seed_rows, seen.count(1) + len(extra_seen)


def _scan_seeds_pk_v2(
    connection: sqlite3.Connection,
    digest: hashlib._Hash,
    *,
    max_site_id: int | None,
) -> tuple[hashlib._Hash, tuple[int, int] | None]:
    """Hash pk_v2 seeds in one sequential B-tree scan, optionally validating counts and distinct sites."""
    base_digest = digest.copy()
    validate = max_site_id is not None
    cap = min(max(0, max_site_id), _SEEN_BYTEARRAY_CAP) if validate else -1
    seen = bytearray(cap + 1) if validate else None
    extra_seen: set[int] = set()
    seed_rows = 0
    fallback = False
    try:
        cursor = connection.execute(
            "SELECT chunk_ix, seed, typeof(chunk_ix), typeof(seed), COUNT(*), "
            "MIN(typeof(site_id) = 'integer'), group_concat(site_id, ',') "
            "FROM seeds GROUP BY chunk_ix, seed ORDER BY chunk_ix, seed"
        )
        for chunk_ix, seed, cix_type, seed_type, cnt, all_int, sids_str in cursor:
            if cix_type != "integer" or seed_type != "text" or all_int != 1:
                if validate:
                    raise IndexFormatError("Index seeds table contains non-canonical column types")
                fallback = True
                break
            if cnt <= 0 or sids_str is None:
                fallback = True
                break
            tokens = sids_str.split(",")
            if len(tokens) != cnt:
                fallback = True
                break
            try:
                tok_iter = iter(tokens)
                prev_sid = int(next(tok_iter))
                if validate:
                    assert seen is not None
                    if 0 <= prev_sid <= cap:
                        seen[prev_sid] = 1
                    else:
                        extra_seen.add(prev_sid)
                    for tok in tok_iter:
                        sid = int(tok)
                        if sid <= prev_sid:
                            fallback = True
                            break
                        prev_sid = sid
                        if 0 <= sid <= cap:
                            seen[sid] = 1
                        else:
                            extra_seen.add(sid)
                else:
                    for tok in tok_iter:
                        sid = int(tok)
                        if sid <= prev_sid:
                            fallback = True
                            break
                        prev_sid = sid
            except (StopIteration, ValueError):
                fallback = True
            if fallback:
                break
            seed_rows += cnt
            lead = f"{chunk_ix}\t{seed}\t"
            prefix = f"\n{lead}"
            if cnt <= SQL_FETCH_BATCH:
                digest.update((lead + sids_str.replace(",", prefix) + "\n").encode())
            else:
                for k in range(0, cnt, SQL_FETCH_BATCH):
                    digest.update((lead + prefix.join(tokens[k : k + SQL_FETCH_BATCH]) + "\n").encode())
    except (sqlite3.DataError, sqlite3.OperationalError):
        fallback = True

    if not fallback:
        if validate:
            assert seen is not None
            return digest, (seed_rows, seen.count(1) + len(extra_seen))
        return digest, None

    seen = None
    extra_seen.clear()
    digest = base_digest.copy()
    counts = _scan_seeds_pk_v2_streaming(connection, digest, max_site_id=max_site_id)
    return digest, counts


def _scan_seeds_legacy(
    connection: sqlite3.Connection,
    digest: hashlib._Hash,
    *,
    count_distinct: bool,
) -> tuple[int, int] | None:
    """Single sequential scan of legacy (site_id, chunk_ix, seed) order for digest and optional counts."""
    cursor = connection.execute("SELECT site_id, chunk_ix, seed FROM seeds ORDER BY site_id, chunk_ix, seed")
    if not count_distinct:
        while True:
            batch = cursor.fetchmany(SQL_FETCH_BATCH)
            if not batch:
                break
            digest.update("".join(f"{r[0]}\t{r[1]}\t{r[2]}\n" for r in batch).encode())
        return None
    seed_rows = 0
    distinct_sites = 0
    prev_sid: Any = _SENTINEL
    while True:
        batch = cursor.fetchmany(SQL_FETCH_BATCH)
        if not batch:
            break
        seed_rows += len(batch)
        for sid, cix, sd in batch:
            if type(sid) is not int or type(cix) is not int or type(sd) is not str:
                raise IndexFormatError("Index seeds table contains non-canonical column types")
            if sid != prev_sid:
                distinct_sites += 1
                prev_sid = sid
        digest.update("".join(f"{r[0]}\t{r[1]}\t{r[2]}\n" for r in batch).encode())
    return seed_rows, distinct_sites


def _digest_config_prefix(meta: dict[str, Any]) -> bytes:
    """Serialize the canonical index configuration prefix hashed at the start of every digest."""
    digest_order = meta.get("digest_order")
    config_payload: dict[str, Any] = {
        "format": INDEX_FORMAT,
        "pam": meta["pam"],
        "spacer_length": meta["spacer_length"],
        "offsets": meta["chunk_offsets"],
        "lengths": meta["chunk_lengths"],
    }
    if digest_order == DIGEST_ORDER_PK:
        config_payload["digest_order"] = DIGEST_ORDER_PK
    return json.dumps(config_payload, sort_keys=True, separators=(",", ":")).encode()


def _compute_and_validate_index_digest(
    connection: sqlite3.Connection,
    meta: dict[str, Any],
    *,
    validate_counts: bool,
) -> str:
    """Hash index config, sites, and seeds in a single scan per table, optionally validating counts."""
    max_site_id: int | None = None
    if validate_counts:
        site_rows, max_id = connection.execute("SELECT COUNT(*), COALESCE(MAX(id), 0) FROM sites").fetchone()
        if site_rows != meta["site_count"]:
            raise IndexFormatError(f"Index sites table holds {site_rows} rows but metadata says {meta['site_count']}")
        max_site_id = int(max_id) if max_id is not None else 0

    digest = hashlib.sha256(_digest_config_prefix(meta))
    digest_order = meta.get("digest_order")

    _hash_sites(connection, digest)

    if digest_order == DIGEST_ORDER_PK:
        digest, seed_counts = _scan_seeds_pk_v2(connection, digest, max_site_id=max_site_id if validate_counts else None)
    else:
        seed_counts = _scan_seeds_legacy(connection, digest, count_distinct=validate_counts)

    if validate_counts:
        assert seed_counts is not None
        seed_rows, distinct_sites = seed_counts
        if seed_rows != meta["seed_count"]:
            raise IndexFormatError(f"Index seeds table holds {seed_rows} rows but metadata says {meta['seed_count']}")
        seedless = meta["site_count"] - distinct_sites
        if seedless != meta["seedless_site_count"]:
            raise IndexFormatError(
                f"Index seeds table leaves {seedless} sites without a seed row but metadata says {meta['seedless_site_count']}"
            )
    return digest.hexdigest()


def _compute_index_digest(connection: sqlite3.Connection, meta: dict[str, Any]) -> str:
    """Hash the index config, every site row and every seed row in fixed orders.

    Sites keep the coordinate ordering used by format /1. Newly built indexes (`pk_v2`)
    stream seed rows in the table's native WITHOUT ROWID primary-key order
    `(chunk_ix, seed, site_id)`, avoiding an external multi-billion-row merge sort on disk
    while still binding every seed row against deletion, duplication, or mutation. Legacy
    caches without `digest_order` fall back to the original `(site_id, chunk_ix, seed)` order.
    """
    return _compute_and_validate_index_digest(connection, meta, validate_counts=False)


def _flush_site_batch(connection: sqlite3.Connection, site_batch: list[tuple[Any, ...]]) -> None:
    """Insert accumulated site rows with multi-row parameterized statements."""
    n_sites = len(site_batch)
    i = 0
    while i + _MULTI_SITE_ROWS <= n_sites:
        params: list[Any] = []
        extend = params.extend
        for row in site_batch[i : i + _MULTI_SITE_ROWS]:
            extend(row)
        connection.execute(_SITE_MULTI_SQL, params)
        i += _MULTI_SITE_ROWS
    if i < n_sites:
        connection.executemany("INSERT INTO sites VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", site_batch[i:])
    site_batch.clear()


def _flush_seed_buckets(
    connection: sqlite3.Connection,
    seed_buckets: list[dict[str, array.array]],
    *,
    digest: hashlib._Hash | None = None,
) -> None:
    """Insert buffered seed buckets in ascending (chunk_ix, seed, site_id) order.

    When all sites fit in a single monotonic flush, passing `digest` hashes the exact
    pk_v2 seed byte stream inline during append-only insertion, avoiding a second
    full-table read of `seeds` during `build_index`.
    """
    for chunk_ix, bucket in enumerate(seed_buckets):
        for seed in sorted(bucket):
            sids = bucket.pop(seed)
            n_sids = len(sids)
            if digest is not None and n_sids:
                line_prefix = f"{chunk_ix}\t{seed}\t"
                joiner = f"\n{line_prefix}"
                for k in range(0, n_sids, SQL_FETCH_BATCH):
                    chunk = sids[k : k + SQL_FETCH_BATCH]
                    digest.update((line_prefix + joiner.join(map(str, chunk)) + "\n").encode())
            j = 0
            while j + _MULTI_SEED_ROWS <= n_sids:
                seed_params: list[Any] = []
                extend_seed = seed_params.extend
                for sid in sids[j : j + _MULTI_SEED_ROWS]:
                    extend_seed((chunk_ix, seed, sid))
                connection.execute(_SEED_MULTI_SQL, seed_params)
                j += _MULTI_SEED_ROWS
            if j < n_sids:
                connection.executemany(
                    "INSERT INTO seeds VALUES (?, ?, ?)",
                    ((chunk_ix, seed, sid) for sid in sids[j:]),
                )
        bucket.clear()


@contextmanager
def _sqlite_temp_storage(connection: sqlite3.Connection) -> Iterator[None]:
    """Ensure SQLite external sorts spill to disk and honor runtime SQLITE_TMPDIR/TMPDIR.

    SQLite >= 3.41 caches SQLITE_TMPDIR/TMPDIR during sqlite3_initialize() (triggered by
    `import sqlite3`), so setting `os.environ["SQLITE_TMPDIR"]` later in Python or inside
    forked workers is otherwise ignored and temp B-trees spill into /var/tmp. Applying
    `PRAGMA temp_store=FILE` and syncing `PRAGMA temp_store_directory` guarantees disk
    spill to the configured directory on both SQLITE_TEMP_STORE=1 and SQLITE_TEMP_STORE=2
    builds, restoring any prior setting on exit.
    """
    connection.execute("PRAGMA temp_store=FILE")
    tmpdir = os.environ.get("SQLITE_TMPDIR") or os.environ.get("TMPDIR")
    applied = False
    if tmpdir and "\x00" not in tmpdir and os.path.isdir(tmpdir):
        global _TEMP_DIR_ACTIVE, _TEMP_DIR_PREV
        escaped = tmpdir.replace("'", "''")
        with _TEMP_DIR_LOCK:
            if _TEMP_DIR_ACTIVE == 0:
                try:
                    row = connection.execute("PRAGMA temp_store_directory").fetchone()
                    _TEMP_DIR_PREV = row[0] if row and row[0] else None
                except sqlite3.OperationalError:
                    _TEMP_DIR_PREV = None
            try:
                connection.execute(f"PRAGMA temp_store_directory = '{escaped}'")
                _TEMP_DIR_ACTIVE += 1
                applied = True
            except sqlite3.OperationalError:
                pass
    try:
        yield
    finally:
        if applied:
            with _TEMP_DIR_LOCK:
                _TEMP_DIR_ACTIVE -= 1
                if _TEMP_DIR_ACTIVE == 0:
                    restore = "" if _TEMP_DIR_PREV is None else _TEMP_DIR_PREV.replace("'", "''")
                    try:
                        connection.execute(f"PRAGMA temp_store_directory = '{restore}'")
                    except sqlite3.Error:
                        pass
                    _TEMP_DIR_PREV = None


def build_index(
    genome_fasta: str | Path,
    index_cache: str | Path,
    *,
    pam: str,
    spacer_length: int,
    block_size: int = DEFAULT_BLOCK_SIZE,
    chunk_count: int = DEFAULT_CHUNK_COUNT,
    temp_prefix: str | None = None,
) -> dict[str, Any]:
    """Build (or rebuild) a deterministic SQLite seed index and return its metadata.

    Pass a `temp_prefix` (for example a per-run token) to tag the build temp file
    so concurrent builders sharing a directory can recognise their own temp.
    `chunk_count` defaults to 7 (supporting up to 6 mismatches); callers needing
    at most `m` mismatches may pass `chunk_count = m + 1` (e.g. 5 for 4-nt seeds
    at `m <= 4`) for smaller indexes and faster queries.
    """
    fasta_path = Path(genome_fasta)
    cache_path = Path(index_cache)
    if not fasta_path.is_file():
        raise IndexFormatError(f"Genome FASTA not found: {fasta_path}")
    if type(chunk_count) is not int or not (1 <= chunk_count <= MAX_SUPPORTED_MISMATCHES + 1):
        raise ValueError(f"chunk_count must be between 1 and {MAX_SUPPORTED_MISMATCHES + 1}")
    if spacer_length < chunk_count:
        raise ValueError(f"spacer_length must be at least {chunk_count}")
    if block_size < spacer_length + len(pam):
        raise ValueError("block_size must be at least spacer length plus PAM length")

    offsets, lengths = chunk_layout(spacer_length, chunk_count)
    meta_store = {
        "pam": pam,
        "spacer_length": spacer_length,
        "chunk_offsets": list(offsets),
        "chunk_lengths": list(lengths),
        "digest_order": DIGEST_ORDER_PK,
    }
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    if temp_prefix is None:
        prefix = f".{cache_path.name}."
    else:
        token = "".join(character for character in temp_prefix if character.isascii() and character.isalnum())
        prefix = f".{cache_path.name}.{token}."
    handle, temp_name = tempfile.mkstemp(prefix=prefix, suffix=".tmp", dir=cache_path.parent)
    os.close(handle)
    temp_path = Path(temp_name)
    # Test-only synchronization hook: sleep after the unique temp exists so a
    # concurrent test can prove two builders never share a temp or final cache.
    test_delay = os.environ.get("GENOME_INDEX_TEST_DELAY")
    if test_delay:
        time.sleep(float(test_delay))
    try:
        connection = sqlite3.connect(temp_path)
        try:
            connection.execute(f"PRAGMA page_size={_BUILD_PAGE_SIZE}")
            connection.execute("PRAGMA journal_mode=OFF")
            connection.execute("PRAGMA synchronous=OFF")
            connection.execute("PRAGMA locking_mode=EXCLUSIVE")
            connection.execute(f"PRAGMA cache_size={_CACHE_SIZE_KIB}")
            with _sqlite_temp_storage(connection):
                connection.executescript(SCHEMA_SQL)

                site_batch: list[tuple[Any, ...]] = []
                seed_buckets: list[dict[str, array.array]] = [{} for _ in range(chunk_count)]
                bucket_appends: list[dict[str, Any]] = [{} for _ in range(chunk_count)]
                site_id = 0
                seed_count = 0
                buffered_seeds = 0
                multi_flush = False
                seedless_sites = 0
                source_stats: dict[str, Any] = {}
                for row in _site_rows(
                    fasta_path,
                    pam=pam,
                    spacer_length=spacer_length,
                    chunk_count=chunk_count,
                    block_size=block_size,
                    source_stats=source_stats,
                ):
                    site_id += 1
                    record, strand, start, end, pam_start, pam_end, site, pam_sequence, seeds = row
                    site_batch.append((site_id, record, strand, start, end, pam_start, pam_end, site, pam_sequence))
                    if seeds:
                        for chunk_ix, seed in seeds:
                            appends = bucket_appends[chunk_ix]
                            try:
                                appends[seed](site_id)
                            except KeyError:
                                typecode = "I" if site_id <= _MAX_UINT32 else "Q"
                                arr = array.array(typecode, (site_id,))
                                seed_buckets[chunk_ix][seed] = arr
                                appends[seed] = arr.append
                            except OverflowError:
                                upgraded = array.array("Q", seed_buckets[chunk_ix][seed])
                                upgraded.append(site_id)
                                seed_buckets[chunk_ix][seed] = upgraded
                                appends[seed] = upgraded.append
                        n_added = len(seeds)
                        seed_count += n_added
                        buffered_seeds += n_added
                    else:
                        seedless_sites += 1
                    if len(site_batch) >= SQL_INSERT_BATCH:
                        _flush_site_batch(connection, site_batch)
                    if buffered_seeds >= _SEED_BUFFER_LIMIT:
                        for appends in bucket_appends:
                            appends.clear()
                        _flush_seed_buckets(connection, seed_buckets)
                        buffered_seeds = 0
                        multi_flush = True
                if site_batch:
                    _flush_site_batch(connection, site_batch)
                for appends in bucket_appends:
                    appends.clear()
                bucket_appends.clear()
                if not multi_flush:
                    digest = hashlib.sha256(_digest_config_prefix(meta_store))
                    _hash_sites(connection, digest)
                    _flush_seed_buckets(connection, seed_buckets, digest=digest)
                    index_digest = digest.hexdigest()
                else:
                    if buffered_seeds:
                        _flush_seed_buckets(connection, seed_buckets)
                    index_digest = _compute_index_digest(connection, meta_store)

                meta = {
                    "format": INDEX_FORMAT,
                    "digest_order": DIGEST_ORDER_PK,
                    "pam": pam,
                    "spacer_length": spacer_length,
                    "chunk_count": chunk_count,
                    "chunk_offsets": list(offsets),
                    "chunk_lengths": list(lengths),
                    "source_digest": source_stats["source_digest"],
                    "index_digest": index_digest,
                    "record_lengths": dict(sorted(source_stats["record_lengths"].items())),
                    "site_count": site_id,
                    "seed_count": seed_count,
                    "seedless_site_count": seedless_sites,
                }
                connection.executemany(
                    "INSERT INTO meta (key, value) VALUES (?, ?)",
                    [(key, json.dumps(value, sort_keys=True)) for key, value in meta.items()],
                )
                connection.commit()
        finally:
            connection.close()
        os.replace(temp_path, cache_path)
    except BaseException:
        temp_path.unlink(missing_ok=True)
        raise
    return meta


def readonly_uri(index_cache: str | Path) -> str:
    """Return a percent-quoted SQLite read-only URI."""
    return f"file:{quote(str(Path(index_cache).resolve()))}?mode=ro"


def _connect_readonly(index_cache: str | Path) -> sqlite3.Connection:
    path = Path(index_cache)
    if not path.is_file():
        raise IndexFormatError(f"Index cache not found: {path}")
    return sqlite3.connect(readonly_uri(path), uri=True)


def _parse_index_meta(raw: dict[str, str], index_cache: str | Path) -> dict[str, Any]:
    """Decode and structurally validate raw metadata key/value strings."""
    try:
        meta = {key: json.loads(value) for key, value in raw.items()}
    except json.JSONDecodeError as exc:
        raise IndexFormatError(f"Corrupt index metadata: {index_cache}") from exc
    required = {
        "format",
        "pam",
        "spacer_length",
        "chunk_count",
        "chunk_offsets",
        "chunk_lengths",
        "source_digest",
        "index_digest",
        "record_lengths",
        "site_count",
        "seed_count",
        "seedless_site_count",
    }
    if meta.get("format") != INDEX_FORMAT:
        raise IndexFormatError(f"Unsupported index format: {meta.get('format')!r}")
    missing = sorted(required - set(meta))
    if missing:
        raise IndexFormatError(f"Index metadata missing keys: {', '.join(missing)}")
    if meta["chunk_count"] != len(meta["chunk_offsets"]) or meta["chunk_count"] != len(meta["chunk_lengths"]):
        raise IndexFormatError("Index chunk metadata is inconsistent")
    return meta


def _validate_row_counts(connection: sqlite3.Connection, meta: dict[str, Any]) -> None:
    """Raise if the stored site/seed row counts disagree with the metadata.

    Uses a bounded direct table over site IDs during a single sequential scan of `seeds`
    instead of SQLite's `COUNT(DISTINCT site_id)` temp B-tree external sort.
    """
    site_rows, max_id = connection.execute("SELECT COUNT(*), COALESCE(MAX(id), 0) FROM sites").fetchone()
    if site_rows != meta["site_count"]:
        raise IndexFormatError(f"Index sites table holds {site_rows} rows but metadata says {meta['site_count']}")
    max_site_id = int(max_id) if max_id is not None else 0
    cap = min(max(0, max_site_id), _SEEN_BYTEARRAY_CAP)
    seen = bytearray(cap + 1)
    extra_seen: set[Any] = set()
    seed_rows = 0
    cursor = connection.execute("SELECT site_id FROM seeds")
    while True:
        batch = cursor.fetchmany(SQL_FETCH_BATCH)
        if not batch:
            break
        seed_rows += len(batch)
        for (sid,) in batch:
            if type(sid) is int and 0 <= sid <= cap:
                seen[sid] = 1
            else:
                extra_seen.add(sid)
    if seed_rows != meta["seed_count"]:
        raise IndexFormatError(f"Index seeds table holds {seed_rows} rows but metadata says {meta['seed_count']}")
    distinct_sites = seen.count(1) + len(extra_seen)
    seedless = meta["site_count"] - distinct_sites
    if seedless != meta["seedless_site_count"]:
        raise IndexFormatError(f"Index seeds table leaves {seedless} sites without a seed row but metadata says {meta['seedless_site_count']}")


def index_metadata(index_cache: str | Path) -> dict[str, Any]:
    """Read and validate index metadata without the full-table row counts."""
    connection = _connect_readonly(index_cache)
    try:
        meta = index_metadata_from_connection(connection, index_cache)
    finally:
        connection.close()
    return meta


def verify_index_digest(index_cache: str | Path) -> dict[str, Any]:
    """Recompute counts and the site-and-seed digest in a single scan per table; raise on mismatch."""
    connection = _connect_readonly(index_cache)
    try:
        meta = index_metadata_from_connection(connection, index_cache)
        connection.execute(f"PRAGMA cache_size={_CACHE_SIZE_KIB}")
        with _sqlite_temp_storage(connection):
            actual = _compute_and_validate_index_digest(connection, meta, validate_counts=True)
    finally:
        connection.close()
    if actual != meta["index_digest"]:
        raise IndexFormatError("Index site/seed digest does not match metadata; the index is corrupt or was tampered with")
    return meta


def verify_index_source(index_cache: str | Path, genome_fasta: str | Path) -> None:
    """Raise if the FASTA bytes no longer match the index's recorded source digest."""
    meta = index_metadata(index_cache)
    digest, lengths = _digest_source(Path(genome_fasta))
    if digest != meta["source_digest"]:
        raise IndexFormatError("Genome FASTA does not match the index source digest; rebuild the index")
    if lengths != meta["record_lengths"]:
        raise IndexFormatError("Genome FASTA record layout does not match the index; rebuild the index")


def iter_candidate_rows(
    connection: sqlite3.Connection,
    spacer: str,
    *,
    max_mismatches: int,
    stats: dict[str, int] | None = None,
) -> Iterator[dict[str, Any]]:
    """Yield each candidate site row recovered from the first `max_mismatches + 1` chunks once.

    Optional `stats` receives `seed_rows_fetched` (raw seed-table rows read, duplicates
    included) and `duplicate_seed_rows` (rows skipped because their site was already seen).
    """
    meta = index_metadata_from_connection(connection)
    offsets = meta["chunk_offsets"]
    lengths = meta["chunk_lengths"]
    if len(spacer) != meta["spacer_length"]:
        raise IndexFormatError("Protospacer length does not match index")
    if not (0 <= max_mismatches <= MAX_SUPPORTED_MISMATCHES):
        raise ValueError("max_mismatches outside supported range")
    if max_mismatches + 1 > meta["chunk_count"]:
        raise IndexFormatError(
            f"Index has chunk_count={meta['chunk_count']} (supports up to {meta['chunk_count'] - 1} mismatches), "
            f"cannot answer max_mismatches={max_mismatches}"
        )
    query = (
        "SELECT s.site_id, si.record, si.strand, si.start, si.end, si.pam_start, si.pam_end, si.site, si.pam "
        "FROM seeds s JOIN sites si ON si.id = s.site_id "
        "WHERE s.chunk_ix = ? AND s.seed = ? ORDER BY s.site_id"
    )
    seen: set[int] = set()
    for chunk_ix in range(max_mismatches + 1):
        offset = offsets[chunk_ix]
        seed = spacer[offset : offset + lengths[chunk_ix]]
        cursor = connection.execute(query, (chunk_ix, seed))
        while True:
            batch = cursor.fetchmany(SQL_FETCH_BATCH)
            if not batch:
                break
            for row in batch:
                if stats is not None:
                    stats["seed_rows_fetched"] = stats.get("seed_rows_fetched", 0) + 1
                if row[0] in seen:
                    if stats is not None:
                        stats["duplicate_seed_rows"] = stats.get("duplicate_seed_rows", 0) + 1
                    continue
                seen.add(row[0])
                yield {
                    "site_id": row[0],
                    "record": row[1],
                    "strand": row[2],
                    "start": row[3],
                    "end": row[4],
                    "pam_start": row[5],
                    "pam_end": row[6],
                    "site": row[7],
                    "pam": row[8],
                }


def index_metadata_from_connection(connection: sqlite3.Connection, index_cache: str | Path = "open connection") -> dict[str, Any]:
    """Read and validate metadata from an open connection, raising `IndexFormatError` when damaged."""
    try:
        tables = {row[0] for row in connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
        missing_tables = sorted({"meta", "sites", "seeds"} - tables)
        if missing_tables:
            raise IndexFormatError(f"Index is missing tables: {', '.join(missing_tables)}")
        raw = dict(connection.execute("SELECT key, value FROM meta").fetchall())
    except sqlite3.DatabaseError as exc:
        raise IndexFormatError(f"Not a valid off-target index: {index_cache}") from exc
    return _parse_index_meta(raw, index_cache)
