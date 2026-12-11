#!/usr/bin/env python3
"""Guarded, receipted whole-genome off-target scan (all 24 nuclear chromosomes plus chrM).

The driver verifies every pinned gzip FASTA against an expected SHA-256 manifest
and its dataset receipt before any index is built, scans one chromosome at a
time with the library's seed-indexed scanner, deletes the per-chromosome cache
after each scan, and folds the surviving reports into one aggregate. It is
preparation-grade: running the whole genome is a multi-hour job, but every
input and output byte is pinned so a later run can be resumed and audited.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC = REPO_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from baseevidence.datasets import validate_dataset_receipt  # noqa: E402
from baseevidence.offtarget_index import build_index  # noqa: E402
from baseevidence.offtarget_scanner import INDEX_SCHEMA_ID, scan_indexed_reference  # noqa: E402

DEFAULT_PROTOSPACER = "TGACTGAAGGGCATGTGTTC"
PAM = "NGG"
MAX_MISMATCHES = 4
SCORE_MODEL = "both"
SEED_LENGTH = 8
CHROMOSOMES = tuple([f"chr{n}" for n in range(1, 23)] + ["chrX", "chrY", "chrM"])
AGGREGATE_SCHEMA = "baseevidence-genome-scan-all/1"
LOCK_NAME = ".genome_scan_all.lock"
GB = 1_000_000_000
HASH_CHUNK = 1 << 20
REPORT_PREFIX = "report-"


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


def _json_bytes(payload: Any) -> bytes:
    return (json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")


def _write_json(path: Path, payload: Any) -> bytes:
    encoded = _json_bytes(payload)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(f".{path.name}.tmp")
    temp.write_bytes(encoded)
    os.replace(temp, path)
    return encoded


def _nearest_existing(path: Path) -> Path:
    current = path.resolve()
    while not current.exists():
        if current.parent == current:
            return current
        current = current.parent
    return current


def _free_bytes(path: Path) -> int:
    return shutil.disk_usage(_nearest_existing(path)).free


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


def _load_existing_report(
    path: Path, protospacer: str, source_sha256: str, source_url: str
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
        "pam_pattern": PAM,
        "max_mismatches": MAX_MISMATCHES,
        "score_model": SCORE_MODEL,
        "seed_length": SEED_LENGTH,
    }
    for key, wanted in expected_driver.items():
        if driver.get(key) != wanted:
            raise PreparationError(
                f"resume report driver.{key} {driver.get(key)!r} does not match current {wanted!r}; remove {path} and rescan"
            )
    if driver.get("index_verified") is not True:
        raise PreparationError(f"resume report was not index-verified: {path}")
    if report.get("index_verified") is not True:
        raise PreparationError(f"resume report top-level index_verified is not true: {path}")
    return report


def _counts(report: dict[str, Any]) -> dict[str, Any]:
    hits = report.get("hits") or []
    tiers = report.get("summary", {}).get("counts_by_risk_tier", {})
    return {
        "hits": len(hits),
        "exact_hits": int(tiers.get("exact_match", 0)),
        "counts_by_risk_tier": tiers,
        "indexed_sites": report.get("index", {}).get("indexed_pam_sites"),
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
) -> dict[str, Any]:
    """Fold per-chromosome results into one deterministic aggregate (hits by mm, chromosome)."""
    for chromosome, hit in hits:
        hit["chromosome"] = chromosome
    ordered_hits = sorted(
        hits,
        key=lambda pair: (
            pair[1]["total_mismatches"],
            pair[0],
            pair[1]["forward_span"][0],
            pair[1]["strand"],
        ),
    )
    totals = {
        "chromosomes_completed": len(per_chromosome),
        "chromosomes_failed": len(failures),
        "total_hits": len(ordered_hits),
        "exact_hits": sum(entry["exact_hits"] for entry in per_chromosome.values()),
        "reference_bases": sum(entry["reference_bases"] or 0 for entry in per_chromosome.values()),
        "indexed_sites": sum(entry["indexed_sites"] or 0 for entry in per_chromosome.values()),
        "wall_seconds": round(sum(entry["wall_seconds"] for entry in per_chromosome.values()), 3),
    }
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
        "pam_pattern": PAM,
        "max_mismatches": MAX_MISMATCHES,
        "score_model": SCORE_MODEL,
        "chromosomes_expected": scope_list,
        "source_manifest_sha256": dict(sorted(manifest_hashes.items())),
        "per_chromosome": dict(sorted(per_chromosome.items())),
        "totals": {**totals, "counts_by_risk_tier": dict(sorted(tier_totals.items()))},
        "failures": dict(sorted(failures.items())),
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
    lines = [
        title,
        "",
        f"Guide `{aggregate['protospacer']}` / PAM `{aggregate['pam_pattern']}` / max {aggregate['max_mismatches']} mismatches / models {aggregate['score_model']}.",
        "",
        f"- Scope: `{aggregate['scope']}`; chromosomes completed: {totals['chromosomes_completed']} of {len(expected)}",
        f"- Failures: {totals['chromosomes_failed']}",
        f"- Hits: {totals['total_hits']} ({totals['exact_hits']} exact)",
        f"- Indexed PAM sites: {totals['indexed_sites']}",
        "",
        "| Chromosome | Status | Hits | Exact | Wall s | Report SHA-256 |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for chromosome, entry in aggregate["per_chromosome"].items():
        lines.append(f"| {chromosome} | scanned | {entry['hits']} | {entry['exact_hits']} | {entry['wall_seconds']} | `{entry['report_sha256']}` |")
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


def _remove_cache(cache: Path) -> None:
    cache.unlink(missing_ok=True)
    for suffix in ("-journal", "-wal", "-shm"):
        Path(str(cache) + suffix).unlink(missing_ok=True)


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
) -> tuple[dict[str, Any], str, float]:
    fasta = fasta_dir / f"{chromosome}.fa.gz"
    cache = cache_dir / f"{chromosome}.ngg.idx.sqlite"
    report_path = _report_path(out_dir, chromosome)
    started = time.perf_counter()
    try:
        build_index(fasta, cache, pam=PAM, spacer_length=len(guide), block_size=block_size)
        report = scan_indexed_reference(
            guide,
            genome_fasta=fasta,
            index_cache=cache,
            pam=PAM,
            max_mismatches=MAX_MISMATCHES,
            seed_length=SEED_LENGTH,
            score_model=SCORE_MODEL,
            build=False,
            verify_index=True,
            block_size=block_size,
        )
        report["source_file_sha256"] = source_sha256
        report["source_url"] = source_url
        report["cache_retained"] = keep_cache
        report["driver"] = {
            "pam_pattern": PAM,
            "max_mismatches": MAX_MISMATCHES,
            "score_model": SCORE_MODEL,
            "seed_length": SEED_LENGTH,
            "index_verified": True,
        }
        encoded = _write_json(report_path, report)
        return report, hashlib.sha256(encoded).hexdigest(), time.perf_counter() - started
    finally:
        if not keep_cache:
            _remove_cache(cache)


def run(args: argparse.Namespace) -> int:
    fasta_dir = Path(args.fasta_dir)
    out_dir = Path(args.out_dir)
    cache_dir = Path(args.cache_dir)
    guide = args.protospacer.strip().upper()
    chromosomes = _canonical_chromosomes(args.chromosomes)
    filenames = [f"{chrom}.fa.gz" for chrom in chromosomes]

    if len(guide) < 18 or len(guide) > 25:
        raise PreparationError("protospacer must be 18-25 nt")
    if args.block_size < len(guide) + len(PAM):
        raise PreparationError(f"block-size must be at least {len(guide) + len(PAM)}")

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
    if not args.resume and existing_reports:
        raise PreparationError(f"output report exists (use --resume): {existing_reports[0]}")
    if not args.resume and (aggregate_json.exists() or aggregate_md.exists()):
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

    print(
        f"Verifying {len(filenames)} pinned chromosome(s) against receipt and hash manifest; free disk {free / GB:.1f} GB",
        flush=True,
    )

    per_chromosome: dict[str, dict[str, Any]] = {}
    hit_pairs: list[tuple[str, dict[str, Any]]] = []
    failures: dict[str, str] = {}
    skipped = 0

    for chromosome in chromosomes:
        report_path = _report_path(out_dir, chromosome)
        if args.resume and report_path.exists() and report_path.stat().st_size > 0:
            try:
                report = _load_existing_report(report_path, guide, verified[f"{chromosome}.fa.gz"], sources[f"{chromosome}.fa.gz"])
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
                failures[chromosome] = str(error)
                print(f"FAILED {chromosome}: {error}", file=sys.stderr, flush=True)
                _log(log_path, {"time": _utc_now(), "chromosome": chromosome, "status": "failed", "wall_seconds": 0.0, "hits": 0, "exact_hits": 0, "error": str(error)})
                _progress({"chromosome": chromosome, "status": "failed", "wall_seconds": 0.0, "hits": 0, "exact_hits": 0, "error": str(error)})
                continue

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
            )
            counts = _counts(report)
            per_chromosome[chromosome] = {
                "status": "scanned",
                "report_sha256": sha,
                "wall_seconds": round(wall, 3),
                **counts,
            }
            hit_pairs.extend((chromosome, hit) for hit in report.get("hits") or [])
            _log(log_path, {"time": _utc_now(), "chromosome": chromosome, "status": "ok", "wall_seconds": round(wall, 3), "hits": counts["hits"], "exact_hits": counts["exact_hits"], "indexed_sites": counts["indexed_sites"], "report_sha256": sha})
            _progress({"chromosome": chromosome, "status": "ok", "wall_seconds": round(wall, 3), "hits": counts["hits"], "exact_hits": counts["exact_hits"]})
        except Exception as error:  # noqa: BLE001 -- one chromosome must not stop the rest
            wall = time.perf_counter() - started
            failures[chromosome] = f"{type(error).__name__}: {error}"
            print(f"FAILED {chromosome}: {failures[chromosome]}", file=sys.stderr, flush=True)
            _log(log_path, {"time": _utc_now(), "chromosome": chromosome, "status": "failed", "wall_seconds": round(wall, 3), "hits": 0, "exact_hits": 0, "error": failures[chromosome]})
            _progress({"chromosome": chromosome, "status": "failed", "wall_seconds": round(wall, 3), "hits": 0, "exact_hits": 0, "error": failures[chromosome]})

    aggregate = build_aggregate(guide=guide, manifest_hashes=verified, per_chromosome=per_chromosome, hits=hit_pairs, failures=failures, chromosomes=chromosomes)
    _write_json(aggregate_json, aggregate)
    aggregate_md.write_text(_aggregate_markdown(aggregate), encoding="utf-8")

    print(
        f"Scanned {len(per_chromosome)} chromosome(s), skipped {skipped}, {len(failures)} failed; "
        f"{aggregate['totals']['total_hits']} hit(s). Aggregate: {aggregate_json}",
        flush=True,
    )
    return 1 if failures else 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Guarded whole-genome off-target scan over pinned hg38 chromosome FASTAs (preparation-grade; no network).",
    )
    parser.add_argument("--fasta-dir", required=True, help="Directory holding chr1.fa.gz ... chr22.fa.gz, chrX.fa.gz, chrY.fa.gz, chrM.fa.gz")
    parser.add_argument("--protospacer", default=DEFAULT_PROTOSPACER, help=f"Guide protospacer (default: chr21 guide {DEFAULT_PROTOSPACER})")
    parser.add_argument("--out-dir", required=True, help="Destination for per-chromosome reports, log and aggregate")
    parser.add_argument("--receipt", action="append", required=True, metavar="PATH", help="Pinned dataset receipt (repeatable, or pass a directory)")
    parser.add_argument("--expected-hashes", required=True, help="JSON object mapping each FASTA filename to its pinned SHA-256")
    parser.add_argument("--cache-dir", required=True, help="Per-chromosome index cache directory (each cache is deleted after its scan)")
    parser.add_argument("--block-size", type=int, default=1 << 20, help="FASTA streaming block size (default: 1048576)")
    parser.add_argument(
        "--resume",
        action="store_true",
        help="Skip existing reports only if schema, protospacer, raw source SHA, source URL and driver parameters all match",
    )
    parser.add_argument("--keep-cache", action="store_true", help="Keep per-chromosome index caches instead of deleting them")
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


if __name__ == "__main__":
    raise SystemExit(main())
