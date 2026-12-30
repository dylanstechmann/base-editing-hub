#!/usr/bin/env python3
"""Guarded, receipted whole-genome off-target scan (all 24 nuclear chromosomes plus chrM).

The driver verifies every pinned gzip FASTA against an expected SHA-256 manifest
and its dataset receipt before any index is built, scans chromosomes one per
worker (default one) with the library's seed-indexed scanner, deletes each
per-chromosome cache after its scan, and folds the surviving reports into one
aggregate. It is preparation-grade: running the whole genome is a multi-hour
job, but every input and output byte is pinned so a later run can be resumed
and audited.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import multiprocessing
import os
import shutil
import sys
import time
import types
import uuid
from concurrent.futures import FIRST_COMPLETED, Future, ProcessPoolExecutor, wait
from concurrent.futures.process import BrokenProcessPool
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC = REPO_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from baseevidence.datasets import validate_dataset_receipt  # noqa: E402
from baseevidence.offtarget_index import build_index, verify_index_digest  # noqa: E402
from baseevidence.offtarget_scanner import INDEX_SCHEMA_ID, SCORE_MODELS, _validate_scan_inputs, scan_indexed_reference  # noqa: E402
from baseevidence.site_analysis import analyze_site, load_loci  # noqa: E402

DEFAULT_PROTOSPACER = "TGACTGAAGGGCATGTGTTC"
PAM = "NGG"
MAX_MISMATCHES = 4
SCORE_MODEL = "both"
SEED_LENGTH = 8
CHROMOSOMES = tuple([f"chr{n}" for n in range(1, 23)] + ["chrX", "chrY", "chrM"])
AGGREGATE_SCHEMA = "baseevidence-genome-scan-all/1"
BATCH_AGGREGATE_SCHEMA = "baseevidence-genome-scan-batch/1"
LOCK_NAME = ".genome_scan_all.lock"
GB = 1_000_000_000
HASH_CHUNK = 1 << 20
REPORT_PREFIX = "report-"
CACHE_SUFFIX = ".ngg.idx.sqlite"
# Global budget of pool collapses tolerated before switching to single-worker
# quarantine. Each collapse within the budget requeues every in-flight
# chromosome into a fresh pool without counting it as a per-chromosome failure;
# once the budget is spent, a crash can only fail the chromosome that dies
# alone in quarantine.
PROCESS_CRASH_ATTEMPTS = 2
# A per-run token is appended to every cache filename and build temp so
# concurrent runs that share a cache directory (distinct out-dirs) are fully
# isolated: a run only removes its own cache, sidecars and temps. A temp with a
# foreign token may belong to a run that is still building, so foreign temps are
# swept only once older than this. Completed foreign caches are never swept.
STALE_TEMP_AGE_SECONDS = 2 * 60 * 60


class PreparationError(ValueError):
    """Raised when inputs cannot be verified before the first index build."""


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while True:
            block = handle.read(HASH_CHUNK)
            if not block:
                break
            digest.update(block)
    return digest.hexdigest()


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _json_bytes(payload: Any) -> bytes:
    return (json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")


def _write_json(path: Path, payload: Any) -> bytes:
    encoded = _json_bytes(payload)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(f".{path.name}.tmp")
    temp.write_bytes(encoded)
    os.replace(temp, path)
    return encoded


def _write_text(path: Path, text: str) -> None:
    """Write text atomically with the same temp convention as `_write_json`."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(f".{path.name}.tmp")
    temp.write_text(text, encoding="utf-8")
    os.replace(temp, path)


def _nearest_existing(path: Path) -> Path:
    current = path.resolve()
    while not current.exists():
        if current.parent == current:
            return current
        current = current.parent
    return current


def _free_bytes(path: Path) -> int:
    return shutil.disk_usage(_nearest_existing(path)).free


def _fasta_size(fasta_dir: Path, chromosome: str) -> int:
    try:
        return (fasta_dir / f"{chromosome}.fa.gz").stat().st_size
    except OSError:
        return 0


def _canonical_chromosomes(values: list[str] | None) -> list[str]:
    if not values:
        return list(CHROMOSOMES)
    wanted = []
    for value in values:
        if value not in CHROMOSOMES:
            raise PreparationError(f"unknown chromosome {value!r}; expected one of {', '.join(CHROMOSOMES)}")
        if value not in wanted:
            wanted.append(value)
    return [chrom for chrom in CHROMOSOMES if chrom in wanted]


def _load_expected_hashes(path: Path, filenames: list[str]) -> dict[str, str]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except OSError as error:
        raise PreparationError(f"cannot read expected-hashes JSON: {path}: {error}") from error
    except json.JSONDecodeError as error:
        raise PreparationError(f"expected-hashes JSON is malformed: {path}: {error}") from error
    if not isinstance(payload, dict):
        raise PreparationError("expected-hashes JSON must map filename -> sha256")
    for name in filenames:
        value = payload.get(name)
        if not isinstance(value, str) or len(value) != 64 or any(ch not in "0123456789abcdefABCDEF" for ch in value):
            raise PreparationError(f"expected-hashes JSON has no 64-hex sha256 for {name}")
        payload[name] = value.lower()
    return {name: payload[name] for name in filenames}


def _expand_receipt_paths(paths: list[str]) -> list[Path]:
    expanded: list[Path] = []
    for raw in paths:
        path = Path(raw)
        if path.is_dir():
            expanded.extend(sorted(path.glob("receipt*.json")))
        elif path.is_file():
            expanded.append(path)
        else:
            raise PreparationError(f"receipt path not found: {path}")
    return expanded


def _load_receipts(paths: list[str], filenames: list[str]) -> dict[str, Path]:
    receipts: dict[str, Path] = {}
    for path in _expand_receipt_paths(paths):
        try:
            receipt = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            raise PreparationError(f"cannot read receipt {path}: {error}") from error
        raw_path = receipt.get("raw_path") if isinstance(receipt, dict) else None
        if not isinstance(raw_path, str):
            raise PreparationError(f"receipt has no raw_path: {path}")
        name = Path(raw_path).name
        if name not in filenames:
            continue
        if name in receipts:
            raise PreparationError(f"duplicate receipt for {name}: {receipts[name]} and {path}")
        receipts[name] = path
    missing = [name for name in filenames if name not in receipts]
    if missing:
        raise PreparationError(f"missing receipt(s) for: {', '.join(missing)}")
    return receipts


def _verify_sources(
    fasta_dir: Path, filenames: list[str], expected: dict[str, str], receipts: dict[str, Path]
) -> tuple[dict[str, str], dict[str, str]]:
    """Re-hash every pinned file and require map/receipt agreement before any build."""
    verified: dict[str, str] = {}
    sources: dict[str, str] = {}
    for name in filenames:
        path = fasta_dir / name
        if not path.is_file():
            raise PreparationError(f"pinned FASTA missing: {path}")
        if path.stat().st_size == 0:
            raise PreparationError(f"pinned FASTA is empty: {path}")
        actual = _sha256_file(path)
        if actual != expected[name]:
            raise PreparationError(f"SHA-256 mismatch for {name}: {actual} != expected {expected[name]}")
        receipt_path = receipts[name]
        try:
            receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            raise PreparationError(f"cannot read receipt {receipt_path}: {error}") from error
        if receipt.get("row_count") != 1:
            raise PreparationError(f"receipt {receipt_path} must have row_count 1 for a single file")
        if receipt.get("raw_sha256") != actual:
            raise PreparationError(f"receipt {receipt_path} raw_sha256 does not bind {name}")
        if receipt.get("rows_sha256") != actual:
            raise PreparationError(f"receipt {receipt_path} rows_sha256 does not bind {name}")
        source_url = receipt.get("source_url")
        if not isinstance(source_url, str) or not source_url:
            raise PreparationError(f"receipt {receipt_path} has no source_url")
        try:
            validate_dataset_receipt(receipt, receipt_path.name, receipt_path.parent)
        except ValueError as error:
            raise PreparationError(f"receipt {receipt_path} failed structural validation: {error}") from error
        verified[name] = actual
        sources[name] = source_url
    return verified, sources


def _report_path(out_dir: Path, chromosome: str) -> Path:
    return out_dir / f"{REPORT_PREFIX}{chromosome}.json"


def _is_span(value: Any) -> bool:
    """Accept the scanner's 2-int forward span or a start/end span object."""
    if isinstance(value, dict):
        return type(value.get("start")) is int and type(value.get("end")) is int
    return isinstance(value, list) and len(value) == 2 and all(type(part) is int for part in value)


def _normalize_span(value: dict[str, Any] | list[int]) -> list[int]:
    """Return a 2-int list so aggregation can index a span whatever its source shape."""
    if isinstance(value, dict):
        return [value["start"], value["end"]]
    return value


def _load_existing_report(
    path: Path,
    protospacer: str,
    source_sha256: str,
    source_url: str,
    *,
    pam: str = PAM,
    max_mismatches: int = MAX_MISMATCHES,
    score_model: str = SCORE_MODEL,
    seed_length: int = SEED_LENGTH,
) -> dict[str, Any]:
    """Load a resume report and bind it to the current verified source and parameters."""
    if not path.is_file() or path.stat().st_size == 0:
        raise PreparationError(f"resume report is empty: {path}")
    try:
        report = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise PreparationError(f"resume report is not valid JSON: {path}: {error}") from error
    if not isinstance(report, dict) or report.get("schema_id") != INDEX_SCHEMA_ID:
        raise PreparationError(f"resume report has wrong schema (expected {INDEX_SCHEMA_ID}): {path}")
    actual = report.get("protospacer")
    if not isinstance(actual, str) or actual.upper() != protospacer:
        raise PreparationError(f"resume report protospacer {actual!r} does not match {protospacer!r}: {path}")
    recorded_sha = report.get("source_file_sha256")
    if recorded_sha != source_sha256:
        raise PreparationError(
            f"resume report source_file_sha256 {recorded_sha!r} does not match the current verified raw SHA {source_sha256}; "
            f"the source changed, remove {path} and rescan"
        )
    recorded_url = report.get("source_url")
    if recorded_url != source_url:
        raise PreparationError(f"resume report source_url {recorded_url!r} does not match the receipt {source_url!r}: {path}")
    driver = report.get("driver")
    if not isinstance(driver, dict):
        raise PreparationError(f"resume report has no driver parameter block: {path}")
    expected_driver = {
        "pam_pattern": pam,
        "max_mismatches": max_mismatches,
        "score_model": score_model,
        "seed_length": seed_length,
    }
    for key, wanted in expected_driver.items():
        if driver.get(key) != wanted:
            raise PreparationError(
                f"resume report driver.{key} {driver.get(key)!r} does not match current {wanted!r}; remove {path} and rescan"
            )
    if driver.get("index_verified") is not True:
        raise PreparationError(f"resume report was not index-verified: {path}")
    if type(report.get("index_verified")) is not bool:
        raise PreparationError(f"resume report top-level index_verified must be a boolean: {path}")
    if report.get("index_verified") is not True:
        raise PreparationError(f"resume report top-level index_verified is not true: {path}")
    hits = report.get("hits")
    if not isinstance(hits, list) or not all(isinstance(hit, dict) for hit in hits):
        raise PreparationError(f"resume report hits must be a list of objects: {path}")
    references = report.get("references_scanned")
    if not isinstance(references, dict) or not all(
        isinstance(name, str) and type(length) is int for name, length in references.items()
    ):
        raise PreparationError(f"resume report references_scanned must map record -> integer length: {path}")
    summary = report.get("summary")
    if not isinstance(summary, dict):
        raise PreparationError(f"resume report summary must be an object: {path}")
    tiers = summary.get("counts_by_risk_tier")
    if not isinstance(tiers, dict) or not all(
        isinstance(tier, str) and type(count) is int for tier, count in tiers.items()
    ):
        raise PreparationError(f"resume report summary.counts_by_risk_tier must map tier -> integer count: {path}")
    index = report.get("index")
    if not isinstance(index, dict):
        raise PreparationError(f"resume report index must be an object: {path}")
    if type(index.get("indexed_sites", index.get("indexed_pam_sites"))) is not int:
        raise PreparationError(f"resume report index.indexed_sites must be an integer: {path}")
    if type(index.get("reference_bases")) is not int:
        raise PreparationError(f"resume report index.reference_bases must be an integer: {path}")
    for position, hit in enumerate(hits):
        label = f"hits[{position}]"
        if not _is_span(hit.get("forward_span")):
            raise PreparationError(f"resume report {label}.forward_span must be a span object or list: {path}")
        hit["forward_span"] = _normalize_span(hit["forward_span"])
        if "reverse_span" in hit:
            if not _is_span(hit["reverse_span"]):
                raise PreparationError(f"resume report {label}.reverse_span must be a span object or list: {path}")
            hit["reverse_span"] = _normalize_span(hit["reverse_span"])
        if not isinstance(hit.get("strand"), str):
            raise PreparationError(f"resume report {label}.strand must be a string: {path}")
        if "total_mismatches" in hit:
            if type(hit["total_mismatches"]) is not int:
                raise PreparationError(f"resume report {label}.mismatches must be an integer: {path}")
            if "mismatches" in hit and hit["mismatches"] != hit["total_mismatches"]:
                raise PreparationError(
                    f"resume report {label}.mismatches {hit['mismatches']!r} disagrees with "
                    f"total_mismatches {hit['total_mismatches']!r}: {path}"
                )
        elif type(hit.get("mismatches")) is int:
            hit["total_mismatches"] = hit["mismatches"]
        else:
            raise PreparationError(f"resume report {label}.mismatches must be an integer: {path}")
    return report


_CHROMOSOME_RANK = {chromosome: index for index, chromosome in enumerate(CHROMOSOMES)}


def _canonical_key(chromosome: str) -> tuple[int, str]:
    return (_CHROMOSOME_RANK.get(chromosome, len(CHROMOSOMES)), chromosome)


def _canonical_dict(values: dict[str, Any]) -> dict[str, Any]:
    return {key: values[key] for key in sorted(values, key=_canonical_key)}


def _counts(report: dict[str, Any]) -> dict[str, Any]:
    hits = report.get("hits") or []
    tiers = report.get("summary", {}).get("counts_by_risk_tier", {})
    return {
        "hits": len(hits),
        "exact_hits": int(tiers.get("exact_match", 0)),
        "counts_by_risk_tier": tiers,
        "indexed_sites": (report.get("index") or {}).get("indexed_sites", (report.get("index") or {}).get("indexed_pam_sites")),
        "reference_bases": sum(report.get("references_scanned", {}).values()),
    }


def build_aggregate(
    *,
    guide: str,
    manifest_hashes: dict[str, str],
    per_chromosome: dict[str, dict[str, Any]],
    hits: list[dict[str, Any]],
    failures: dict[str, str],
    chromosomes: list[str] | None = None,
    pam: str = PAM,
    max_mismatches: int = MAX_MISMATCHES,
    score_model: str = SCORE_MODEL,
    seed_length: int = SEED_LENGTH,
) -> dict[str, Any]:
    """Fold per-chromosome results into one deterministic aggregate (hits by mm, chromosome)."""
    for chromosome, hit in hits:
        hit["chromosome"] = chromosome
    ordered_hits = sorted(
        hits,
        key=lambda pair: (
            pair[1]["total_mismatches"],
            _canonical_key(pair[0]),
            pair[1]["forward_span"][0],
            pair[1]["strand"],
        ),
    )
    offtarget_mit_sum = sum(
        float(hit["mit_score"])
        for _, hit in ordered_hits
        if hit["total_mismatches"] > 0 and isinstance(hit.get("mit_score"), (int, float))
    )
    totals: dict[str, Any] = {
        "chromosomes_completed": len(per_chromosome),
        "chromosomes_failed": len(failures),
        "total_hits": len(ordered_hits),
        "exact_hits": sum(entry["exact_hits"] for entry in per_chromosome.values()),
        "reference_bases": sum(entry["reference_bases"] or 0 for entry in per_chromosome.values()),
        "indexed_sites": sum(entry["indexed_sites"] or 0 for entry in per_chromosome.values()),
        "wall_seconds": round(sum(entry["wall_seconds"] for entry in per_chromosome.values()), 3),
        "whole_genome_mit_specificity_score": round(100.0 / (1.0 + offtarget_mit_sum), 2),
    }
    if score_model in ("cfd", "both"):
        offtarget_cfd_sum = sum(
            float(hit["cfd_score"])
            for _, hit in ordered_hits
            if hit["total_mismatches"] > 0 and isinstance(hit.get("cfd_score"), (int, float))
        )
        totals["whole_genome_cfd_specificity_score"] = round(100.0 / (1.0 + offtarget_cfd_sum), 2)
    tier_totals: dict[str, int] = {}
    for entry in per_chromosome.values():
        for tier, count in entry["counts_by_risk_tier"].items():
            tier_totals[tier] = tier_totals.get(tier, 0) + count
    scope_list = list(chromosomes or CHROMOSOMES)
    scope = (
        "whole_genome_substitution_scan_all_24_nuclear_plus_chrM"
        if scope_list == list(CHROMOSOMES)
        else "chromosome_subset_substitution_scan_" + "_".join(scope_list)
    )
    return {
        "schema_id": AGGREGATE_SCHEMA,
        "generated_utc": _utc_now(),
        "in_silico_only": True,
        "scope": scope,
        "protospacer": guide,
        "pam_pattern": pam,
        "max_mismatches": max_mismatches,
        "seed_length": seed_length,
        "score_model": score_model,
        "chromosomes_expected": scope_list,
        "source_manifest_sha256": dict(sorted(manifest_hashes.items())),
        "per_chromosome": _canonical_dict(per_chromosome),
        "totals": {**totals, "counts_by_risk_tier": dict(sorted(tier_totals.items()))},
        "failures": _canonical_dict(failures),
        "hits": [hit for _, hit in ordered_hits],
        "notes": [
            "In-silico substitution-only candidate set over UCSC hg38 primary chromosomes; alternative and random contigs are excluded.",
            "No chromatin/accessibility context, no bulges or indels, no Cas-independent deamination, no CHANGE-seq or wet-lab validation.",
            "N-masked reference bases are scored as mismatches; only PAM-adjacent sites with no all-ACGT 3-4 nt seed chunk are seed-unrecoverable (index.seedless_site_count).",
        ],
    }


def _aggregate_markdown(aggregate: dict[str, Any]) -> str:
    totals = aggregate["totals"]
    expected = aggregate["chromosomes_expected"]
    title = (
        "# Whole-genome off-target scan (in-silico)"
        if expected == list(CHROMOSOMES)
        else f"# Off-target scan subset: {', '.join(expected)} (in-silico)"
    )
    spec_prefix = "Whole-genome" if expected == list(CHROMOSOMES) else "Subset"
    lines = [
        title,
        "",
        f"Guide `{aggregate['protospacer']}` / PAM `{aggregate['pam_pattern']}` / max {aggregate['max_mismatches']} mismatches / models {aggregate['score_model']}.",
        "",
        f"- Scope: `{aggregate['scope']}`; chromosomes completed: {totals['chromosomes_completed']} of {len(expected)}",
        f"- Failures: {totals['chromosomes_failed']}",
        f"- Hits: {totals['total_hits']} ({totals['exact_hits']} exact)",
        f"- {spec_prefix} MIT specificity: {totals.get('whole_genome_mit_specificity_score')}"
        + (f"; CFD specificity: {totals['whole_genome_cfd_specificity_score']}" if "whole_genome_cfd_specificity_score" in totals else ""),
        f"- Indexed PAM sites: {totals['indexed_sites']}",
        "",
        "| Chromosome | Status | Hits | Exact | Wall s | Report SHA-256 |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for chromosome, entry in aggregate["per_chromosome"].items():
        status = "resumed" if entry.get("status") == "skipped" else entry.get("status", "scanned")
        lines.append(f"| {chromosome} | {status} | {entry['hits']} | {entry['exact_hits']} | {entry['wall_seconds']} | `{entry['report_sha256']}` |")
    for chromosome, error in aggregate["failures"].items():
        lines.append(f"| {chromosome} | failed | 0 | 0 | - | {error.replace('|', chr(92) + '|')} |")
    if aggregate["hits"]:
        lines.extend(["", "## Top hits", "", "| Chromosome | Mismatches | Strand | Span |", "| --- | --- | --- | --- |"])
        for hit in aggregate["hits"][:20]:
            lines.append(f"| {hit['chromosome']} | {hit['total_mismatches']} | {hit['strand']} | {hit['forward_span'][0]}-{hit['forward_span'][1]} |")
    lines.extend([
        "",
        "Substitution-only, in-silico prioritization; no chromatin, bulge/indel, CHANGE-seq or wet-lab claim.",
        "",
    ])
    return "\n".join(lines)


def _log(path: Path, payload: dict[str, Any]) -> None:
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(payload, sort_keys=True) + "\n")
        handle.flush()


def _progress(payload: dict[str, Any]) -> None:
    print("PROGRESS " + json.dumps(payload, sort_keys=True), flush=True)


def _sanitize_token(value: str | None) -> str:
    """Reduce a run token to ASCII alphanumerics so it is safe in a filename."""
    return "".join(character for character in (value or "") if character.isascii() and character.isalnum())


def _cache_path(cache_dir: Path, chromosome: str, token: str) -> Path:
    """Return this run's cache filename; the token is the only shared-dir guard."""
    return cache_dir / f"{chromosome}.{_sanitize_token(token)}{CACHE_SUFFIX}"


def _remove_cache(cache: Path, token: str) -> None:
    """Unlink this run's cache, its sidecars and this token's build temps only."""
    cache.unlink(missing_ok=True)
    for suffix in ("-journal", "-wal", "-shm"):
        Path(str(cache) + suffix).unlink(missing_ok=True)
    for stale in cache.parent.glob(f".{cache.name}.{_sanitize_token(token)}*.tmp"):
        stale.unlink(missing_ok=True)


def _aged_temp_paths(directory: Path, patterns: list[str]) -> list[Path]:
    """Return matching temp files older than `STALE_TEMP_AGE_SECONDS`."""
    cutoff = time.time() - STALE_TEMP_AGE_SECONDS
    aged: list[Path] = []
    for pattern in patterns:
        for stale in directory.glob(pattern):
            try:
                if stale.stat().st_mtime < cutoff:
                    aged.append(stale)
            except OSError:
                pass
    return aged


def _sweep_stale_temps(cache_dir: Path, chromosomes: list[str]) -> None:
    """Remove aged foreign build temps for the selected chromosomes.

    This run's own token is fresh, so no own-token temp can exist yet; every
    remaining temp belongs to another (possibly dead) run and is removed only
    once older than `STALE_TEMP_AGE_SECONDS`. Selected chromosomes only, so an
    unselected chromosome keeps its debris until it is selected. Completed
    caches are never swept here.
    """
    patterns = [
        f".{chromosome}{CACHE_SUFFIX}*.tmp" for chromosome in chromosomes
    ] + [
        f".{chromosome}.*{CACHE_SUFFIX}*.tmp" for chromosome in chromosomes
    ]
    for stale in _aged_temp_paths(cache_dir, patterns):
        stale.unlink(missing_ok=True)


def _sweep_stale_report_temps(out_dir: Path, chromosomes: list[str]) -> None:
    """Remove aged report or aggregate temp files a killed parent may have left."""
    patterns = [f".{REPORT_PREFIX}{chromosome}.json.tmp" for chromosome in chromosomes]
    patterns.extend([".aggregate.json.tmp", ".aggregate.md.tmp"])
    for stale in _aged_temp_paths(out_dir, patterns):
        stale.unlink(missing_ok=True)


def _scan_one(
    *,
    chromosome: str,
    fasta_dir: Path,
    cache_dir: Path,
    out_dir: Path,
    guide: str,
    source_sha256: str,
    source_url: str,
    block_size: int,
    keep_cache: bool,
    token: str = "",
    pam: str = PAM,
    max_mismatches: int = MAX_MISMATCHES,
    score_model: str = SCORE_MODEL,
    seed_length: int = SEED_LENGTH,
    chunk_count: int | None = None,
) -> tuple[dict[str, Any], str, float]:
    fasta = fasta_dir / f"{chromosome}.fa.gz"
    cache = _cache_path(cache_dir, chromosome, token)
    report_path = _report_path(out_dir, chromosome)
    previous_sqlite_tmpdir = os.environ.get("SQLITE_TMPDIR")
    os.environ["SQLITE_TMPDIR"] = str(cache_dir)
    started = time.perf_counter()
    try:
        build_kwargs: dict[str, Any] = {
            "pam": pam,
            "spacer_length": len(guide),
            "block_size": block_size,
            "temp_prefix": token,
        }
        if chunk_count is not None:
            build_kwargs["chunk_count"] = chunk_count
        build_index(fasta, cache, **build_kwargs)
        report = scan_indexed_reference(
            guide,
            genome_fasta=fasta,
            index_cache=cache,
            pam=pam,
            max_mismatches=max_mismatches,
            seed_length=seed_length,
            score_model=score_model,
            build=False,
            verify_source=False,
            verify_index=True,
            block_size=block_size,
        )
        report["source_file_sha256"] = source_sha256
        report["source_url"] = source_url
        report["cache_retained"] = keep_cache
        report["driver"] = {
            "pam_pattern": pam,
            "max_mismatches": max_mismatches,
            "score_model": score_model,
            "seed_length": seed_length,
            "index_verified": True,
        }
        encoded = _write_json(report_path, report)
        return report, hashlib.sha256(encoded).hexdigest(), time.perf_counter() - started
    finally:
        if not keep_cache:
            _remove_cache(cache, token)
        _restore_sqlite_tmpdir(previous_sqlite_tmpdir)


def _scan_worker(payload: dict[str, Any]) -> dict[str, Any]:
    """Worker entry point: own exactly one chromosome and return its report digest.

    SQLite temp spill lands on the cache filesystem rather than /tmp so a large
    chromosome's index build cannot overflow a small RAM-backed tmpfs.
    """
    os.environ["SQLITE_TMPDIR"] = str(payload["cache_dir"])
    chromosome = payload["chromosome"]
    started = time.perf_counter()
    try:
        _report, sha, _wall = _scan_one(**payload)
    except Exception as error:  # noqa: BLE001 -- must reach the parent as data
        return {
            "chromosome": chromosome,
            "ok": False,
            "error": f"{type(error).__name__}: {error}",
            "wall_seconds": time.perf_counter() - started,
        }
    return {"chromosome": chromosome, "ok": True, "report_sha256": sha, "wall_seconds": _wall}


def _record_scan_success(
    *,
    chromosome: str,
    report: dict[str, Any],
    sha: str,
    wall: float,
    per_chromosome: dict[str, dict[str, Any]],
    hit_pairs: list[tuple[str, dict[str, Any]]],
    log_path: Path,
) -> None:
    counts = _counts(report)
    per_chromosome[chromosome] = {
        "status": "scanned",
        "report_sha256": sha,
        "wall_seconds": round(wall, 3),
        **counts,
    }
    hit_pairs.extend((chromosome, hit) for hit in report.get("hits") or [])
    _log(
        log_path,
        {
            "time": _utc_now(),
            "chromosome": chromosome,
            "status": "ok",
            "wall_seconds": round(wall, 3),
            "hits": counts["hits"],
            "exact_hits": counts["exact_hits"],
            "indexed_sites": counts["indexed_sites"],
            "report_sha256": sha,
        },
    )
    _progress(
        {
            "chromosome": chromosome,
            "status": "ok",
            "wall_seconds": round(wall, 3),
            "hits": counts["hits"],
            "exact_hits": counts["exact_hits"],
        }
    )


def _record_failure(*, chromosome: str, error: str, wall: float, failures: dict[str, str], log_path: Path) -> None:
    failures[chromosome] = error
    print(f"FAILED {chromosome}: {error}", file=sys.stderr, flush=True)
    _log(
        log_path,
        {
            "time": _utc_now(),
            "chromosome": chromosome,
            "status": "failed",
            "wall_seconds": round(wall, 3),
            "hits": 0,
            "exact_hits": 0,
            "error": error,
        },
    )
    _progress(
        {
            "chromosome": chromosome,
            "status": "failed",
            "wall_seconds": round(wall, 3),
            "hits": 0,
            "exact_hits": 0,
            "error": error,
        }
    )


def _require_fork() -> None:
    """Fail clearly when `--jobs > 1` runs on a platform without fork (e.g. Windows)."""
    try:
        multiprocessing.get_context("fork")
    except ValueError:
        raise PreparationError(
            "--jobs > 1 requires a platform with fork multiprocessing (Linux); use --jobs 1 on this platform"
        ) from None


def _restore_sqlite_tmpdir(previous: str | None) -> None:
    if previous is None:
        os.environ.pop("SQLITE_TMPDIR", None)
    else:
        os.environ["SQLITE_TMPDIR"] = previous


def _new_executor(jobs: int) -> ProcessPoolExecutor:
    return ProcessPoolExecutor(max_workers=jobs, mp_context=multiprocessing.get_context("fork"))


def _terminate_workers(executor: ProcessPoolExecutor, *, timeout: float = 5.0) -> None:
    """SIGTERM every live worker, wait up to timeout, then SIGKILL survivors and reap them."""
    processes = list((getattr(executor, "_processes", None) or {}).values())
    for process in processes:
        try:
            process.terminate()
        except Exception:  # noqa: BLE001 -- already-exited process
            pass
    deadline = time.monotonic() + timeout
    for process in processes:
        remaining = max(0.0, deadline - time.monotonic())
        try:
            process.join(timeout=remaining)
        except Exception:  # noqa: BLE001 -- already-reaped process
            pass
    for process in processes:
        try:
            if process.is_alive():
                process.kill()
                process.join(timeout=2.0)
        except Exception:  # noqa: BLE001 -- already-reaped process
            pass


def _accept_recovered_report(
    *,
    chromosome: str,
    out_dir: Path,
    guide: str,
    source_sha256: str,
    source_url: str,
    started: float,
    keep_cache: bool,
    token: str,
    cache_dir: Path,
    per_chromosome: dict[str, dict[str, Any]],
    hit_pairs: list[tuple[str, dict[str, Any]]],
    log_path: Path,
    pam: str = PAM,
    max_mismatches: int = MAX_MISMATCHES,
    score_model: str = SCORE_MODEL,
    seed_length: int = SEED_LENGTH,
) -> bool:
    """Accept a report a dying worker managed to write just before it crashed.

    The file is re-validated exactly like a resume report (schema, guide, source
    binding and driver block) and only a complete report is accepted, so a
    half-written file cannot become a false success.
    """
    path = _report_path(out_dir, chromosome)
    try:
        if not path.is_file() or path.stat().st_size == 0:
            return False
        report = _load_existing_report(
            path,
            guide,
            source_sha256,
            source_url,
            pam=pam,
            max_mismatches=max_mismatches,
            score_model=score_model,
            seed_length=seed_length,
        )
        sha = _sha256_bytes(path.read_bytes())
    except (OSError, ValueError):
        return False
    _record_scan_success(
        chromosome=chromosome,
        report=report,
        sha=sha,
        wall=time.perf_counter() - started,
        per_chromosome=per_chromosome,
        hit_pairs=hit_pairs,
        log_path=log_path,
    )
    if not keep_cache:
        _remove_cache(_cache_path(cache_dir, chromosome, token), token)
    return True


def _run_parallel(
    *,
    args: argparse.Namespace,
    remaining: list[str],
    fasta_dir: Path,
    cache_dir: Path,
    out_dir: Path,
    guide: str,
    verified: dict[str, str],
    sources: dict[str, str],
    per_chromosome: dict[str, dict[str, Any]],
    hit_pairs: list[tuple[str, dict[str, Any]]],
    failures: dict[str, str],
    log_path: Path,
    token: str = "",
) -> None:
    """Scan `remaining` in a process pool: largest first, bounded in flight, disk-gated.

    The parent alone writes progress, the log, the aggregate and the lock. Each
    worker writes only its own report; the parent re-hashes the exact bytes it
    parses before they may feed the aggregate, so a truncated or swapped report
    cannot pass silently.

    A dead worker collapses the whole pool. The first `PROCESS_CRASH_ATTEMPTS`
    collapses requeue every in-flight chromosome into a fresh multi-worker pool;
    a requeue is not a failure, so healthy siblings survive another chromosome's
    crash. Once that global budget is spent the driver quarantines the rest: each
    remaining chromosome runs alone in a fresh single-worker executor, a crash
    there fails only that chromosome, and the loop recreates the executor for the
    next one. A report already on disk is re-validated and accepted before a
    break or quarantine failure is recorded. Crash paths always reach the
    aggregate; SIGINT instead leaves the completed reports resumable.
    """
    order = {chromosome: index for index, chromosome in enumerate(remaining)}
    sort_key = lambda chromosome: (-_fasta_size(fasta_dir, chromosome), order[chromosome])  # noqa: E731
    remaining.sort(key=sort_key)
    jobs = args.jobs
    executor = _new_executor(jobs)
    pending: dict[Future[dict[str, Any]], tuple[str, float]] = {}
    crash_budget = PROCESS_CRASH_ATTEMPTS
    quarantine = False
    collapses = 0

    def recover(chromosome: str, started: float) -> bool:
        return _accept_recovered_report(
            chromosome=chromosome,
            out_dir=out_dir,
            guide=guide,
            source_sha256=verified[f"{chromosome}.fa.gz"],
            source_url=sources[f"{chromosome}.fa.gz"],
            started=started,
            keep_cache=args.keep_cache,
            token=token,
            cache_dir=cache_dir,
            per_chromosome=per_chromosome,
            hit_pairs=hit_pairs,
            log_path=log_path,
            pam=args.pam,
            max_mismatches=args.max_mismatches,
            score_model=args.score_model,
            seed_length=args.seed_length,
        )

    def log_collapse(reason: str, chromosome: str) -> None:
        nonlocal collapses
        collapses += 1
        print(
            f"INFO: pool collapse {collapses} ({reason}); chromosome {chromosome}",
            file=sys.stderr,
            flush=True,
        )

    def pool_break(reason: str, extra: tuple[str, float] | None = None) -> None:
        nonlocal executor, crash_budget, quarantine
        affected = list(pending.values())
        pending.clear()
        if extra is not None:
            affected.append(extra)
        log_collapse(reason, ", ".join(sorted({chromosome for chromosome, _ in affected})))
        # Terminate and reap live workers, then wait for the old executor manager
        # thread to exit completely before forking a replacement pool (prevents
        # Python 3.12+ fork-after-threads deadlocks and cache/report races).
        _terminate_workers(executor)
        executor.shutdown(wait=True, cancel_futures=True)
        requeue: list[str] = []
        seen: set[str] = set()
        for chromosome, started in affected:
            if chromosome in seen:
                continue
            seen.add(chromosome)
            if not recover(chromosome, started):
                requeue.append(chromosome)
        remaining.extend(requeue)
        remaining.sort(key=sort_key)
        if crash_budget > 0:
            crash_budget -= 1
            executor = _new_executor(jobs)
        else:
            if not quarantine:
                quarantine = True
                print(
                    f"QUARANTINE: pool collapsed {PROCESS_CRASH_ATTEMPTS + 1} times; "
                    "continuing one chromosome at a time in a fresh single-worker executor",
                    file=sys.stderr,
                    flush=True,
                )
            executor = _new_executor(1)

    try:
        while remaining or pending:
            if quarantine and remaining and not pending:
                executor.shutdown(wait=True)
                executor = _new_executor(1)
            capacity = 1 if quarantine else jobs
            if remaining and len(pending) < capacity:
                free = min(_free_bytes(out_dir), _free_bytes(cache_dir))
                required = args.min_free_gb * GB + 10 * GB * len(pending)
                if free >= required or not pending:
                    chromosome = remaining.pop(0)
                    payload = {
                        "chromosome": chromosome,
                        "fasta_dir": fasta_dir,
                        "cache_dir": cache_dir,
                        "out_dir": out_dir,
                        "guide": guide,
                        "source_sha256": verified[f"{chromosome}.fa.gz"],
                        "source_url": sources[f"{chromosome}.fa.gz"],
                        "block_size": args.block_size,
                        "keep_cache": args.keep_cache,
                        "token": token,
                        "pam": args.pam,
                        "max_mismatches": args.max_mismatches,
                        "score_model": args.score_model,
                        "seed_length": args.seed_length,
                        "chunk_count": args.chunk_count,
                    }
                    started = time.perf_counter()
                    try:
                        future = executor.submit(_scan_worker, payload)
                    except (BrokenProcessPool, OSError) as error:
                        if quarantine:
                            log_collapse(repr(error), chromosome)
                            _record_failure(
                                chromosome=chromosome,
                                error=f"{error!r}; submit failed in single-worker quarantine after {collapses} pool collapses",
                                wall=time.perf_counter() - started,
                                failures=failures,
                                log_path=log_path,
                            )
                            _terminate_workers(executor)
                            executor.shutdown(wait=True, cancel_futures=True)
                            executor = _new_executor(1)
                        else:
                            pool_break(repr(error), extra=(chromosome, started))
                    else:
                        pending[future] = (chromosome, started)
                    continue
            finished, _ = wait(pending, return_when=FIRST_COMPLETED)
            for future in finished:
                chromosome, started = pending.pop(future)
                wall = time.perf_counter() - started
                broken = None
                try:
                    result = future.result()
                except BrokenProcessPool as error:
                    broken = error
                except Exception as error:  # noqa: BLE001 -- pool-level failure, e.g. unpickling
                    result = {"ok": False, "error": f"{type(error).__name__}: {error}", "wall_seconds": wall}
                if broken is not None:
                    if quarantine:
                        _terminate_workers(executor)
                        if not recover(chromosome, started):
                            _record_failure(
                                chromosome=chromosome,
                                error=(
                                    f"{broken!r}; worker process died in single-worker quarantine "
                                    f"after {collapses} pool collapses"
                                ),
                                wall=wall,
                                failures=failures,
                                log_path=log_path,
                            )
                        continue
                    pending[future] = (chromosome, started)
                    pool_break(repr(broken))
                    break
                if result.get("ok"):
                    report_path = _report_path(out_dir, chromosome)
                    try:
                        hashed = report_path.read_bytes()
                    except OSError as error:
                        result = {"ok": False, "error": f"{type(error).__name__}: {error}", "wall_seconds": wall}
                    else:
                        actual_sha = _sha256_bytes(hashed)
                        if actual_sha != result["report_sha256"]:
                            report_path.unlink(missing_ok=True)
                            result = {
                                "ok": False,
                                "error": f"report SHA-256 mismatch: worker {result['report_sha256']} != file {actual_sha}",
                                "wall_seconds": wall,
                            }
                        else:
                            try:
                                result["report"] = json.loads(hashed)
                            except json.JSONDecodeError as error:
                                report_path.unlink(missing_ok=True)
                                result = {"ok": False, "error": f"report is not valid JSON: {error}", "wall_seconds": wall}
                if result.get("ok"):
                    _record_scan_success(
                        chromosome=chromosome,
                        report=result["report"],
                        sha=result["report_sha256"],
                        wall=result["wall_seconds"],
                        per_chromosome=per_chromosome,
                        hit_pairs=hit_pairs,
                        log_path=log_path,
                    )
                else:
                    _record_failure(
                        chromosome=chromosome,
                        error=result["error"],
                        wall=result.get("wall_seconds", wall),
                        failures=failures,
                        log_path=log_path,
                    )
    except KeyboardInterrupt:
        for future in pending:
            future.cancel()
        _terminate_workers(executor)
        executor.shutdown(wait=True, cancel_futures=True)
        print("INTERRUPTED: cancelled pending and terminated running workers", file=sys.stderr, flush=True)
        raise
    finally:
        executor.shutdown(wait=True)


def _resolve_guide_batch(args: argparse.Namespace) -> list[tuple[str, str]]:
    """Resolve one or more (guide_id, protospacer) entries for single-guide or batch scans."""
    if getattr(args, "locus_panel", False):
        loci = load_loci()
        track = getattr(args, "locus_track", None)
        if track:
            loci = [loc for loc in loci if track in loc.get("sibling_repos", [])]
        entries: list[tuple[str, str]] = []
        for loc in loci:
            if loc.get("default_mode") != "base_editing":
                continue
            analysis = analyze_site(
                loc["starting_sequence"],
                position=loc["position"],
                alt=loc["target_alt"],
                editors=("spcas9_ngg",),
                frame=loc.get("frame"),
                coding_strand=loc.get("coding_strand", "+"),
            )
            cands = analysis.get("candidates") or []
            if cands:
                entries.append((loc["id"], cands[0]["protospacer"]))
        if not entries:
            raise PreparationError("locus-panel selected no base-editing NGG guide candidates")
        return entries
    multi = getattr(args, "protospacers", None)
    if multi:
        entries = []
        seen: set[str] = set()
        for idx, raw in enumerate(multi, start=1):
            if "=" in raw:
                label, seq = raw.split("=", 1)
                gid = _sanitize_token(label) or f"guide_{idx}"
            else:
                seq = raw
                gid = f"guide_{idx}"
            seq_clean = seq.strip().upper()
            if gid in seen:
                gid = f"{gid}_{idx}"
            seen.add(gid)
            entries.append((gid, seq_clean))
        return entries
    return [("default", args.protospacer.strip().upper())]


def _scan_batch_chromosome(
    *,
    chromosome: str,
    fasta_dir: Path,
    cache_dir: Path,
    out_dir: Path,
    guides: list[tuple[str, str]],
    source_sha256: str,
    source_url: str,
    block_size: int,
    keep_cache: bool,
    token: str,
    pam: str,
    max_mismatches: int,
    score_model: str,
    seed_length: int,
    chunk_count: int | None,
) -> dict[str, tuple[dict[str, Any], str, float]]:
    """Build one chromosome index once and query every guide in the batch against it."""
    fasta = fasta_dir / f"{chromosome}.fa.gz"
    cache = _cache_path(cache_dir, chromosome, token)
    spacer_length = len(guides[0][1])
    previous_sqlite_tmpdir = os.environ.get("SQLITE_TMPDIR")
    os.environ["SQLITE_TMPDIR"] = str(cache_dir)
    started_build = time.perf_counter()
    results: dict[str, tuple[dict[str, Any], str, float]] = {}
    try:
        build_kwargs: dict[str, Any] = {
            "pam": pam,
            "spacer_length": spacer_length,
            "block_size": block_size,
            "temp_prefix": token,
        }
        if chunk_count is not None:
            build_kwargs["chunk_count"] = chunk_count
        build_index(fasta, cache, **build_kwargs)
        verify_index_digest(cache)
        build_wall = time.perf_counter() - started_build
        for idx, (gid, guide) in enumerate(guides):
            t0 = time.perf_counter()
            report = scan_indexed_reference(
                guide,
                genome_fasta=fasta,
                index_cache=cache,
                pam=pam,
                max_mismatches=max_mismatches,
                seed_length=seed_length,
                score_model=score_model,
                build=False,
                verify_source=False,
                verify_index=False,
                block_size=block_size,
            )
            report["index_verified"] = True
            report["source_file_sha256"] = source_sha256
            report["source_url"] = source_url
            report["cache_retained"] = keep_cache
            report["guide_id"] = gid
            report["driver"] = {
                "pam_pattern": pam,
                "max_mismatches": max_mismatches,
                "score_model": score_model,
                "seed_length": seed_length,
                "index_verified": True,
            }
            guide_out = out_dir / gid
            encoded = _write_json(_report_path(guide_out, chromosome), report)
            wall = (time.perf_counter() - t0) + (build_wall if idx == 0 else 0.0)
            results[gid] = (report, hashlib.sha256(encoded).hexdigest(), wall)
        return results
    finally:
        if not keep_cache:
            _remove_cache(cache, token)
        _restore_sqlite_tmpdir(previous_sqlite_tmpdir)


def _scan_batch_worker(payload: dict[str, Any]) -> dict[str, Any]:
    """Parallel batch worker: build one chromosome index once and write reports for all guides."""
    os.environ["SQLITE_TMPDIR"] = str(payload["cache_dir"])
    chromosome = payload["chromosome"]
    try:
        batch_res = _scan_batch_chromosome(**payload)
        meta = {gid: {"report_sha256": sha, "wall_seconds": wall} for gid, (_rep, sha, wall) in batch_res.items()}
        return {"chromosome": chromosome, "ok": True, "guides": meta}
    except Exception as error:  # noqa: BLE001 -- return to parent as data
        return {"chromosome": chromosome, "ok": False, "error": f"{type(error).__name__}: {error}"}


def _run_batch_locked(
    *,
    args: argparse.Namespace,
    fasta_dir: Path,
    out_dir: Path,
    cache_dir: Path,
    guides: list[tuple[str, str]],
    chromosomes: list[str],
    verified: dict[str, str],
    sources: dict[str, str],
) -> int:
    token = _sanitize_token(uuid.uuid4().hex[:10]) or "run"
    _sweep_stale_temps(cache_dir, chromosomes)
    per_guide_chr: dict[str, dict[str, dict[str, Any]]] = {gid: {} for gid, _ in guides}
    per_guide_hits: dict[str, list[tuple[str, dict[str, Any]]]] = {gid: [] for gid, _ in guides}
    per_guide_fail: dict[str, dict[str, str]] = {gid: {} for gid, _ in guides}

    remaining: list[str] = []
    for chromosome in chromosomes:
        if args.resume:
            resumed: dict[str, tuple[dict[str, Any], str]] = {}
            all_present = True
            resume_error: str | None = None
            for gid, guide in guides:
                rpath = _report_path(out_dir / gid, chromosome)
                if not rpath.is_file() or rpath.stat().st_size == 0:
                    all_present = False
                    break
                try:
                    report = _load_existing_report(
                        rpath,
                        guide,
                        verified[f"{chromosome}.fa.gz"],
                        sources[f"{chromosome}.fa.gz"],
                        pam=args.pam,
                        max_mismatches=args.max_mismatches,
                        score_model=args.score_model,
                        seed_length=args.seed_length,
                    )
                    resumed[gid] = (report, _sha256_file(rpath))
                except PreparationError as error:
                    resume_error = f"{gid}: {error}"
                    break
            if resume_error is not None:
                for gid, _ in guides:
                    per_guide_fail[gid][chromosome] = resume_error
                continue
            if all_present:
                for gid, (report, sha) in resumed.items():
                    counts = _counts(report)
                    per_guide_chr[gid][chromosome] = {
                        "status": "skipped",
                        "report_sha256": sha,
                        "wall_seconds": 0.0,
                        **counts,
                    }
                    per_guide_hits[gid].extend((chromosome, hit) for hit in report.get("hits") or [])
                continue
        remaining.append(chromosome)

    if args.jobs > 1 and remaining:
        order = {chromosome: idx for idx, chromosome in enumerate(remaining)}
        remaining.sort(key=lambda c: (-_fasta_size(fasta_dir, c), order[c]))
        executor = _new_executor(args.jobs)
        try:
            future_map: dict[Future[dict[str, Any]], str] = {}
            for chromosome in remaining:
                payload = {
                    "chromosome": chromosome,
                    "fasta_dir": fasta_dir,
                    "cache_dir": cache_dir,
                    "out_dir": out_dir,
                    "guides": guides,
                    "source_sha256": verified[f"{chromosome}.fa.gz"],
                    "source_url": sources[f"{chromosome}.fa.gz"],
                    "block_size": args.block_size,
                    "keep_cache": args.keep_cache,
                    "token": token,
                    "pam": args.pam,
                    "max_mismatches": args.max_mismatches,
                    "score_model": args.score_model,
                    "seed_length": args.seed_length,
                    "chunk_count": args.chunk_count,
                }
                future_map[executor.submit(_scan_batch_worker, payload)] = chromosome
            pending_set = set(future_map)
            while pending_set:
                done, pending_set = wait(pending_set, return_when=FIRST_COMPLETED)
                for fut in done:
                    chromosome = future_map[fut]
                    try:
                        res = fut.result()
                    except Exception as error:  # noqa: BLE001
                        for gid, _ in guides:
                            per_guide_fail[gid][chromosome] = f"{type(error).__name__}: {error}"
                        continue
                    if not res.get("ok"):
                        for gid, _ in guides:
                            per_guide_fail[gid][chromosome] = res.get("error", "batch worker failed")
                        continue
                    for gid, _guide in guides:
                        meta = res["guides"][gid]
                        rpath = _report_path(out_dir / gid, chromosome)
                        raw = rpath.read_bytes()
                        actual_sha = _sha256_bytes(raw)
                        if actual_sha != meta["report_sha256"]:
                            rpath.unlink(missing_ok=True)
                            per_guide_fail[gid][chromosome] = (
                                f"report SHA-256 mismatch: worker {meta['report_sha256']} != file {actual_sha}"
                            )
                            continue
                        report = json.loads(raw)
                        counts = _counts(report)
                        per_guide_chr[gid][chromosome] = {
                            "status": "scanned",
                            "report_sha256": actual_sha,
                            "wall_seconds": round(meta["wall_seconds"], 3),
                            **counts,
                        }
                        per_guide_hits[gid].extend((chromosome, hit) for hit in report.get("hits") or [])
        except KeyboardInterrupt:
            _terminate_workers(executor)
            executor.shutdown(wait=True, cancel_futures=True)
            raise
        finally:
            executor.shutdown(wait=True)
    else:
        for chromosome in remaining:
            try:
                batch_res = _scan_batch_chromosome(
                    chromosome=chromosome,
                    fasta_dir=fasta_dir,
                    cache_dir=cache_dir,
                    out_dir=out_dir,
                    guides=guides,
                    source_sha256=verified[f"{chromosome}.fa.gz"],
                    source_url=sources[f"{chromosome}.fa.gz"],
                    block_size=args.block_size,
                    keep_cache=args.keep_cache,
                    token=token,
                    pam=args.pam,
                    max_mismatches=args.max_mismatches,
                    score_model=args.score_model,
                    seed_length=args.seed_length,
                    chunk_count=args.chunk_count,
                )
                for gid, (report, sha, wall) in batch_res.items():
                    counts = _counts(report)
                    per_guide_chr[gid][chromosome] = {
                        "status": "scanned",
                        "report_sha256": sha,
                        "wall_seconds": round(wall, 3),
                        **counts,
                    }
                    per_guide_hits[gid].extend((chromosome, hit) for hit in report.get("hits") or [])
            except Exception as error:  # noqa: BLE001
                for gid, _ in guides:
                    per_guide_fail[gid][chromosome] = f"{type(error).__name__}: {error}"

    batch_rows: list[dict[str, Any]] = []
    any_failures = False
    for gid, guide in guides:
        agg = build_aggregate(
            guide=guide,
            manifest_hashes=verified,
            per_chromosome=per_guide_chr[gid],
            hits=per_guide_hits[gid],
            failures=per_guide_fail[gid],
            chromosomes=chromosomes,
            pam=args.pam,
            max_mismatches=args.max_mismatches,
            score_model=args.score_model,
            seed_length=args.seed_length,
        )
        guide_out = out_dir / gid
        _write_json(guide_out / "aggregate.json", agg)
        _write_text(guide_out / "aggregate.md", _aggregate_markdown(agg))
        if agg["failures"]:
            any_failures = True
        batch_rows.append(
            {
                "guide_id": gid,
                "protospacer": guide,
                "total_hits": agg["totals"]["total_hits"],
                "exact_hits": agg["totals"]["exact_hits"],
                "whole_genome_mit_specificity_score": agg["totals"]["whole_genome_mit_specificity_score"],
                "whole_genome_cfd_specificity_score": agg["totals"].get("whole_genome_cfd_specificity_score"),
                "counts_by_risk_tier": agg["totals"]["counts_by_risk_tier"],
                "failures": len(agg["failures"]),
            }
        )
    batch_summary = {
        "schema_id": BATCH_AGGREGATE_SCHEMA,
        "generated_utc": _utc_now(),
        "in_silico_only": True,
        "pam_pattern": args.pam,
        "max_mismatches": args.max_mismatches,
        "seed_length": args.seed_length,
        "score_model": args.score_model,
        "chromosomes_expected": chromosomes,
        "guide_count": len(guides),
        "guides": batch_rows,
    }
    _write_json(out_dir / "batch-aggregate.json", batch_summary)
    md_lines = [
        "# Multi-guide whole-genome off-target batch scan (in-silico)",
        "",
        f"PAM `{args.pam}` / max {args.max_mismatches} mismatches / models `{args.score_model}` / {len(chromosomes)} chromosome(s).",
        "",
        "| Guide ID | Protospacer | Total hits | Exact | MIT spec | CFD spec | Failures |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in batch_rows:
        cfd_str = "-" if row["whole_genome_cfd_specificity_score"] is None else str(row["whole_genome_cfd_specificity_score"])
        md_lines.append(
            f"| {row['guide_id']} | `{row['protospacer']}` | {row['total_hits']} | {row['exact_hits']} | "
            f"{row['whole_genome_mit_specificity_score']} | {cfd_str} | {row['failures']} |"
        )
    _write_text(out_dir / "batch-aggregate.md", "\n".join(md_lines) + "\n")
    return 1 if any_failures else 0


def run(args: argparse.Namespace) -> int:
    fasta_dir = Path(args.fasta_dir)
    out_dir = Path(args.out_dir)
    cache_dir = Path(args.cache_dir)
    guides = _resolve_guide_batch(args)
    multi_mode = len(guides) > 1 or bool(getattr(args, "protospacers", None)) or bool(getattr(args, "locus_panel", False))
    guide = guides[0][1]
    chromosomes = _canonical_chromosomes(args.chromosomes)
    filenames = [f"{chrom}.fa.gz" for chrom in chromosomes]

    args.pam = args.pam.strip().upper()
    try:
        for _, gseq in guides:
            _validate_scan_inputs(gseq, args.pam, args.max_mismatches, args.seed_length, args.score_model)
    except ValueError as error:
        raise PreparationError(str(error)) from None
    spacer_lengths = {len(gseq) for _, gseq in guides}
    if len(spacer_lengths) > 1:
        raise PreparationError(f"all guides in a shared-index batch must have equal length; got {sorted(spacer_lengths)}")
    if args.chunk_count is not None and args.chunk_count < args.max_mismatches + 1:
        raise PreparationError(
            f"chunk-count ({args.chunk_count}) must be at least max-mismatches + 1 ({args.max_mismatches + 1})"
        )
    if args.block_size < len(guide) + len(args.pam):
        raise PreparationError(f"block-size must be at least {len(guide) + len(args.pam)}")
    if args.jobs > 1:
        _require_fork()

    free = min(_free_bytes(out_dir), _free_bytes(cache_dir))
    if free < args.min_free_gb * GB:
        raise PreparationError(
            f"free disk {free / GB:.1f} GB is below the {args.min_free_gb:.1f} GB threshold at "
            f"{_nearest_existing(out_dir)} or {_nearest_existing(cache_dir)}"
        )

    missing_files = [f"{chrom}.fa.gz" for chrom in chromosomes if not (fasta_dir / f"{chrom}.fa.gz").is_file()]
    if missing_files:
        raise PreparationError(f"missing {len(missing_files)} of {len(filenames)} expected FASTA files: {', '.join(missing_files)}")
    if not Path(args.expected_hashes).is_file():
        raise PreparationError(f"expected-hashes JSON not found: {args.expected_hashes}")

    expected = _load_expected_hashes(Path(args.expected_hashes), filenames)
    receipts = _load_receipts(args.receipt, filenames)

    aggregate_json = out_dir / "aggregate.json"
    aggregate_md = out_dir / "aggregate.md"
    existing_reports = [path for path in (_report_path(out_dir, chrom) for chrom in chromosomes) if path.exists()]
    if multi_mode:
        for gid, _ in guides:
            gdir = out_dir / gid
            existing_reports.extend(path for path in (_report_path(gdir, chrom) for chrom in chromosomes) if path.exists())
            for agg_file in (gdir / "aggregate.json", gdir / "aggregate.md"):
                if agg_file.exists():
                    existing_reports.append(agg_file)
    if not args.resume and existing_reports:
        raise PreparationError(f"output report exists (use --resume): {existing_reports[0]}")
    if not args.resume and (
        aggregate_json.exists()
        or aggregate_md.exists()
        or (out_dir / "batch-aggregate.json").exists()
        or (out_dir / "batch-aggregate.md").exists()
    ):
        raise PreparationError(f"aggregate output exists (use --resume): {aggregate_json}")

    verified, sources = _verify_sources(fasta_dir, filenames, expected, receipts)

    out_dir.mkdir(parents=True, exist_ok=True)
    cache_dir.mkdir(parents=True, exist_ok=True)
    lock_path = out_dir / LOCK_NAME
    try:
        lock_fd = os.open(lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        raise PreparationError(f"another run holds the lock {lock_path}; remove it only if the other run is gone") from None
    try:
        os.write(lock_fd, f"{os.getpid()} {_utc_now()}\n".encode("utf-8"))
        os.close(lock_fd)
        if multi_mode:
            return _run_batch_locked(
                args=args,
                fasta_dir=fasta_dir,
                out_dir=out_dir,
                cache_dir=cache_dir,
                guides=guides,
                chromosomes=chromosomes,
                verified=verified,
                sources=sources,
            )
        return _run_locked(
            args=args,
            fasta_dir=fasta_dir,
            out_dir=out_dir,
            cache_dir=cache_dir,
            guide=guide,
            chromosomes=chromosomes,
            filenames=filenames,
            verified=verified,
            sources=sources,
            free=free,
        )
    finally:
        lock_path.unlink(missing_ok=True)


def _run_locked(
    *,
    args: argparse.Namespace,
    fasta_dir: Path,
    out_dir: Path,
    cache_dir: Path,
    guide: str,
    chromosomes: list[str],
    filenames: list[str],
    verified: dict[str, str],
    sources: dict[str, str],
    free: int,
) -> int:
    aggregate_json = out_dir / "aggregate.json"
    aggregate_md = out_dir / "aggregate.md"
    log_path = out_dir / "per-chromosome.log"
    token = _sanitize_token(uuid.uuid4().hex[:10]) or "run"
    _sweep_stale_temps(cache_dir, chromosomes)
    _sweep_stale_report_temps(out_dir, chromosomes)

    print(
        f"Verifying {len(filenames)} pinned chromosome(s) against receipt and hash manifest; free disk {free / GB:.1f} GB",
        flush=True,
    )

    per_chromosome: dict[str, dict[str, Any]] = {}
    hit_pairs: list[tuple[str, dict[str, Any]]] = []
    failures: dict[str, str] = {}
    skipped = 0
    remaining: list[str] = []

    for chromosome in chromosomes:
        report_path = _report_path(out_dir, chromosome)
        if args.resume and report_path.exists() and report_path.stat().st_size > 0:
            try:
                report = _load_existing_report(
                    report_path,
                    guide,
                    verified[f"{chromosome}.fa.gz"],
                    sources[f"{chromosome}.fa.gz"],
                    pam=args.pam,
                    max_mismatches=args.max_mismatches,
                    score_model=args.score_model,
                    seed_length=args.seed_length,
                )
                sha = _sha256_file(report_path)
                counts = _counts(report)
                per_chromosome[chromosome] = {
                    "status": "skipped",
                    "report_sha256": sha,
                    "wall_seconds": 0.0,
                    **counts,
                }
                hit_pairs.extend((chromosome, hit) for hit in report.get("hits") or [])
                skipped += 1
                _log(log_path, {"time": _utc_now(), "chromosome": chromosome, "status": "skipped", "wall_seconds": 0.0, "hits": counts["hits"], "exact_hits": counts["exact_hits"], "report_sha256": sha})
                _progress({"chromosome": chromosome, "status": "skipped", "wall_seconds": 0.0, "hits": counts["hits"], "exact_hits": counts["exact_hits"]})
                continue
            except PreparationError as error:
                _record_failure(chromosome=chromosome, error=str(error), wall=0.0, failures=failures, log_path=log_path)
                continue
        remaining.append(chromosome)

    if args.jobs > 1:
        _run_parallel(
            args=args,
            remaining=remaining,
            fasta_dir=fasta_dir,
            cache_dir=cache_dir,
            out_dir=out_dir,
            guide=guide,
            verified=verified,
            sources=sources,
            per_chromosome=per_chromosome,
            hit_pairs=hit_pairs,
            failures=failures,
            log_path=log_path,
            token=token,
        )
    else:
        for chromosome in remaining:
            started = time.perf_counter()
            try:
                report, sha, wall = _scan_one(
                    chromosome=chromosome,
                    fasta_dir=fasta_dir,
                    cache_dir=cache_dir,
                    out_dir=out_dir,
                    guide=guide,
                    source_sha256=verified[f"{chromosome}.fa.gz"],
                    source_url=sources[f"{chromosome}.fa.gz"],
                    block_size=args.block_size,
                    keep_cache=args.keep_cache,
                    token=token,
                    pam=args.pam,
                    max_mismatches=args.max_mismatches,
                    score_model=args.score_model,
                    seed_length=args.seed_length,
                    chunk_count=args.chunk_count,
                )
                _record_scan_success(
                    chromosome=chromosome,
                    report=report,
                    sha=sha,
                    wall=wall,
                    per_chromosome=per_chromosome,
                    hit_pairs=hit_pairs,
                    log_path=log_path,
                )
            except Exception as error:  # noqa: BLE001 -- one chromosome must not stop the rest
                _record_failure(
                    chromosome=chromosome,
                    error=f"{type(error).__name__}: {error}",
                    wall=time.perf_counter() - started,
                    failures=failures,
                    log_path=log_path,
                )

    aggregate = build_aggregate(
        guide=guide,
        manifest_hashes=verified,
        per_chromosome=per_chromosome,
        hits=hit_pairs,
        failures=failures,
        chromosomes=chromosomes,
        pam=args.pam,
        max_mismatches=args.max_mismatches,
        score_model=args.score_model,
        seed_length=args.seed_length,
    )
    _write_json(aggregate_json, aggregate)
    _write_text(aggregate_md, _aggregate_markdown(aggregate))

    retained = ""
    if args.keep_cache:
        count = len(list(cache_dir.glob(f"*.{_sanitize_token(token)}{CACHE_SUFFIX}")))
        if count:
            retained = f"; {count} cache file(s) retained"
    print(
        f"Scanned {len(per_chromosome)} chromosome(s), skipped {skipped}, {len(failures)} failed; "
        f"{aggregate['totals']['total_hits']} hit(s){retained}. Aggregate: {aggregate_json}",
        flush=True,
    )
    return 1 if failures else 0


def _jobs_value(value: str) -> int:
    try:
        jobs = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"must be an integer in 1..32, got {value!r}") from None
    if not 1 <= jobs <= 32:
        raise argparse.ArgumentTypeError(f"must be between 1 and 32, got {jobs}")
    return jobs


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Guarded whole-genome off-target scan over pinned hg38 chromosome FASTAs (preparation-grade; no network).",
    )
    parser.add_argument("--fasta-dir", required=True, help="Directory holding chr1.fa.gz ... chr22.fa.gz, chrX.fa.gz, chrY.fa.gz, chrM.fa.gz")
    parser.add_argument("--protospacer", default=DEFAULT_PROTOSPACER, help=f"Guide protospacer (default: chr21 guide {DEFAULT_PROTOSPACER})")
    parser.add_argument("--protospacers", nargs="+", default=None, help="Multi-guide batch (SPACER or LABEL=SPACER) sharing one index build per chromosome")
    parser.add_argument("--locus-panel", action="store_true", help="Scan top SpCas9 NGG guides across curated base-editing loci in one shared-index pass")
    parser.add_argument("--locus-track", default=None, help="Optional sibling-repo track filter for --locus-panel")
    parser.add_argument("--pam", default=PAM, help=f"IUPAC PAM pattern (default: {PAM})")
    parser.add_argument("--max-mismatches", type=int, default=MAX_MISMATCHES, help=f"Maximum mismatches 0..6 (default: {MAX_MISMATCHES})")
    parser.add_argument("--score-model", choices=SCORE_MODELS, default=SCORE_MODEL, help=f"Off-target score model (default: {SCORE_MODEL})")
    parser.add_argument("--seed-length", type=int, default=SEED_LENGTH, help=f"PAM-proximal seed length (default: {SEED_LENGTH})")
    parser.add_argument("--chunk-count", type=int, default=None, help="Optional seed chunk count (e.g. 5 for 4-nt seeds at max-mismatches<=4; default 7)")
    parser.add_argument("--out-dir", required=True, help="Destination for per-chromosome reports, log and aggregate")
    parser.add_argument("--receipt", action="append", required=True, metavar="PATH", help="Pinned dataset receipt (repeatable, or pass a directory)")
    parser.add_argument("--expected-hashes", required=True, help="JSON object mapping each FASTA filename to its pinned SHA-256")
    parser.add_argument(
        "--cache-dir",
        required=True,
        help="Index cache directory; each run writes token-suffixed <chr>.<token>.ngg.idx.sqlite files (safe to share between concurrent runs) and deletes its own cache after each scan unless --keep-cache",
    )
    parser.add_argument("--block-size", type=int, default=1 << 20, help="FASTA streaming block size (default: 1048576)")
    parser.add_argument(
        "--resume",
        action="store_true",
        help="Skip existing reports only if schema, protospacer, raw source SHA, source URL and driver parameters all match",
    )
    parser.add_argument(
        "--jobs",
        type=_jobs_value,
        default=1,
        help="Parallel worker processes, one chromosome each (default: 1, sequential in-process; max: 32; --jobs > 1 needs fork, i.e. Linux)",
    )
    parser.add_argument(
        "--keep-cache",
        action="store_true",
        help="Keep this run's token-suffixed index caches instead of deleting them (disk then scales with all selected chromosomes; retained caches are never swept)",
    )
    parser.add_argument("--min-free-gb", type=float, default=20.0, help="Refuse to start below this many free GB (default: 20)")
    parser.add_argument("--chromosomes", nargs="+", default=None, help="Subset to scan (default: all 25 pinned chromosomes)")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return run(args)
    except PreparationError as error:
        print(f"ERROR {error}", file=sys.stderr, flush=True)
        return 1
    except KeyboardInterrupt:
        print("INTERRUPTED", file=sys.stderr, flush=True)
        return 130


# Worker functions are pickled by module reference; the test harness loads this
# file under an import spec without inserting it into sys.modules, so register
# the plain module name for child processes (both under `__main__` and the spec).
_module_alias = __name__.rsplit(".", 1)[-1]
if _module_alias not in sys.modules:
    _alias_module = types.ModuleType(_module_alias)
    _alias_module.__dict__.update(globals())
    sys.modules[_module_alias] = _alias_module

if __name__ == "__main__":
    raise SystemExit(main())
