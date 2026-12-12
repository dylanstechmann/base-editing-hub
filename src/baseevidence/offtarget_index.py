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

import gzip
import hashlib
import json
import os
import sqlite3
import tempfile
import time
from collections.abc import Iterator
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


def _reverse_complement_iupac(sequence: str) -> str:
    return "".join(_IUPAC_COMPLEMENT[base] for base in reversed(sequence))


INDEX_FORMAT = "baseevidence-offtarget-index/2"
DEFAULT_CHUNK_COUNT = 7
MAX_SUPPORTED_MISMATCHES = 6
DEFAULT_BLOCK_SIZE = 1 << 20
SQL_FETCH_BATCH = 5000
SQL_INSERT_BATCH = 2000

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
            invalid = sorted({ch for ch in sequence if ch not in IUPAC_MAP})
            if invalid:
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


def _site_rows(path: Path, *, pam: str, spacer_length: int, chunk_count: int, block_size: int) -> Iterator[tuple[Any, ...]]:
    """Second pass: stream both strands and yield indexed site rows (scan-strand oriented)."""
    offsets, lengths = chunk_layout(spacer_length, chunk_count)
    window = spacer_length + len(pam)
    current: str | None = None
    buffer = ""
    buffer_start = 0

    literal_index = next((ix for ix, code in enumerate(pam) if code in "ACGT"), None)
    literal = pam[literal_index] if literal_index is not None else None
    pam_len = len(pam)

    def pam_starts(scan_text: str, limit: int) -> Iterator[int]:
        max_pam_start = limit + spacer_length - 1
        if literal is None:
            for local in range(limit):
                yield local + spacer_length
            return
        cursor = literal_index
        while True:
            found = scan_text.find(literal, cursor)
            if found < 0:
                return
            pam_start = found - literal_index
            cursor = found + 1
            if pam_start < spacer_length or pam_start > max_pam_start:
                continue
            yield pam_start

    def emit(buffer_text: str, buffer_global: int, limit: int) -> Iterator[tuple[Any, ...]]:
        rc_buffer = _reverse_complement_iupac(buffer_text)
        buffer_len = len(buffer_text)
        for strand, scan_text in (("+", buffer_text), ("-", rc_buffer)):
            for pam_start in pam_starts(scan_text, limit):
                pam_sequence = scan_text[pam_start : pam_start + pam_len]
                if not _matches_iupac(pam_sequence, pam):
                    continue
                site = scan_text[pam_start - spacer_length : pam_start]
                if strand == "+":
                    start0 = buffer_global + pam_start - spacer_length
                    pam_start0 = start0 + spacer_length
                    pam_end0 = pam_start0 + pam_len
                else:
                    start0 = buffer_global + buffer_len - pam_start
                    pam_start0 = start0 - pam_len
                    pam_end0 = start0
                seeds: list[tuple[int, str]] = []
                for chunk_ix, (chunk_offset, chunk_length) in enumerate(zip(offsets, lengths)):
                    seed = site[chunk_offset : chunk_offset + chunk_length]
                    if all(base in "ACGT" for base in seed):
                        seeds.append((chunk_ix, seed))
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
            buffer = ""
            buffer_start = 0
            continue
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


def _compute_index_digest(connection: sqlite3.Connection, meta: dict[str, Any]) -> str:
    """Hash the index config, every site row and every seed row in fixed orders.

    Sites keep the coordinate ordering used by format /1; seed rows follow in
    `(site_id, chunk_ix, seed)` order. Covering the seed table means a deleted,
    duplicated or altered seed row changes the digest and fails verification.
    """
    digest = hashlib.sha256()
    config = json.dumps(
        {
            "format": INDEX_FORMAT,
            "pam": meta["pam"],
            "spacer_length": meta["spacer_length"],
            "offsets": meta["chunk_offsets"],
            "lengths": meta["chunk_lengths"],
        },
        sort_keys=True,
        separators=(",", ":"),
    )
    digest.update(config.encode())
    for row in connection.execute(
        "SELECT record, strand, start, end, pam_start, pam_end, site, pam FROM sites ORDER BY record, strand, start, end, site, pam"
    ):
        digest.update(("\t".join(str(part) for part in row) + "\n").encode())
    for row in connection.execute("SELECT site_id, chunk_ix, seed FROM seeds ORDER BY site_id, chunk_ix, seed"):
        digest.update(("\t".join(str(part) for part in row) + "\n").encode())
    return digest.hexdigest()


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
    """
    fasta_path = Path(genome_fasta)
    cache_path = Path(index_cache)
    if not fasta_path.is_file():
        raise IndexFormatError(f"Genome FASTA not found: {fasta_path}")
    if spacer_length < chunk_count:
        raise ValueError(f"spacer_length must be at least {chunk_count}")
    if chunk_count != MAX_SUPPORTED_MISMATCHES + 1:
        raise ValueError(f"chunk_count must be {MAX_SUPPORTED_MISMATCHES + 1}")
    if block_size < spacer_length + len(pam):
        raise ValueError("block_size must be at least spacer length plus PAM length")

    source_digest, record_lengths = _digest_source(fasta_path)
    offsets, lengths = chunk_layout(spacer_length, chunk_count)
    meta_store = {"pam": pam, "spacer_length": spacer_length, "chunk_offsets": list(offsets), "chunk_lengths": list(lengths)}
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
            connection.execute("PRAGMA journal_mode=OFF")
            connection.execute("PRAGMA synchronous=OFF")
            connection.executescript(SCHEMA_SQL)

            site_batch: list[tuple[Any, ...]] = []
            seed_batch: list[tuple[int, str, int]] = []
            site_id = 0
            seed_count = 0
            seedless_sites = 0
            for row in _site_rows(fasta_path, pam=pam, spacer_length=spacer_length, chunk_count=chunk_count, block_size=block_size):
                site_id += 1
                record, strand, start, end, pam_start, pam_end, site, pam_sequence, seeds = row
                site_batch.append((site_id, record, strand, start, end, pam_start, pam_end, site, pam_sequence))
                for chunk_ix, seed in seeds:
                    seed_batch.append((chunk_ix, seed, site_id))
                seed_count += len(seeds)
                if not seeds:
                    seedless_sites += 1
                if len(site_batch) >= SQL_INSERT_BATCH:
                    connection.executemany("INSERT INTO sites VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", site_batch)
                    connection.executemany("INSERT INTO seeds VALUES (?, ?, ?)", seed_batch)
                    site_batch.clear()
                    seed_batch.clear()
            if site_batch:
                connection.executemany("INSERT INTO sites VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)", site_batch)
                connection.executemany("INSERT INTO seeds VALUES (?, ?, ?)", seed_batch)
            index_digest = _compute_index_digest(connection, meta_store)

            meta = {
                "format": INDEX_FORMAT,
                "pam": pam,
                "spacer_length": spacer_length,
                "chunk_count": chunk_count,
                "chunk_offsets": list(offsets),
                "chunk_lengths": list(lengths),
                "source_digest": source_digest,
                "index_digest": index_digest,
                "record_lengths": dict(sorted(record_lengths.items())),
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

    A site gets no seed row when all of its chunks contain an ambiguous base, so the
    metadata records how many such seedless sites exist; the distinct-site count must
    then account for every remaining site.
    """
    site_rows = connection.execute("SELECT COUNT(*) FROM sites").fetchone()[0]
    seed_rows = connection.execute("SELECT COUNT(*) FROM seeds").fetchone()[0]
    distinct_sites = connection.execute("SELECT COUNT(DISTINCT site_id) FROM seeds").fetchone()[0]
    if site_rows != meta["site_count"]:
        raise IndexFormatError(f"Index sites table holds {site_rows} rows but metadata says {meta['site_count']}")
    if seed_rows != meta["seed_count"]:
        raise IndexFormatError(f"Index seeds table holds {seed_rows} rows but metadata says {meta['seed_count']}")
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
    """Recompute counts and the site-and-seed digest; raise if either disagrees with metadata."""
    meta = index_metadata(index_cache)
    connection = _connect_readonly(index_cache)
    try:
        _validate_row_counts(connection, meta)
        actual = _compute_index_digest(connection, meta)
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
    query = (
        "SELECT s.site_id, si.record, si.strand, si.start, si.end, si.pam_start, si.pam_end, si.site, si.pam "
        "FROM seeds s JOIN sites si ON si.id = s.site_id "
        "WHERE s.chunk_ix = ? AND s.seed = ? ORDER BY si.id"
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
