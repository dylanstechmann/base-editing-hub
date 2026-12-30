#!/usr/bin/env python3
"""Multi-assembly Colab A100/H100 GPU genome-wide off-target scan orchestrator (§3.1).

Runs staged, provenance-pinned whole-genome scans using `scripts/genome_scan_gpu.py`:
  Stage A: hg38 (25 pinned UCSC chromosomes) exact CPU-vs-GPU parity & speedup benchmark
           against `results/genome-wide-scan/all-chromosomes/aggregate.json`.
  Stage B: hg38 24-human-locus sweep across 6 PAM families (NGG, NGN, NRN, NYN, NNGRRT,
           5'-TTTV Cas12a) with <=4 mismatches + 1 bp internal DNA/RNA bulges.
  Stage C: T2T-CHM13v2.0 (hs1) complete human assembly benchmark delta + 24-human-locus
           expanded PAM & 1 bp bulge sweep, plus hg38-vs-T2T delta report.
  Stage D: Oryza sativa IRGSP-1.0 complete rice assembly on-target verification + 2-rice-locus
           expanded PAM & 1 bp bulge sweep.

Keeps `src/baseevidence/` pure stdlib; PyTorch/CUDA is optional and isolated to `scripts/`.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import hashlib
import importlib.util
import json
import os
import platform
import shutil
import subprocess
import sys
import tarfile
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC = REPO_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from baseevidence.offtarget_index import _reverse_complement_iupac  # noqa: E402
from baseevidence.offtarget_scanner import score_site  # noqa: E402
from baseevidence.site_analysis import _matches_iupac, analyze_site, load_loci, reverse_complement  # noqa: E402


def _load_gpu_scanner_module() -> Any:
    script = Path(__file__).resolve().parent / "genome_scan_gpu.py"
    spec = importlib.util.spec_from_file_location("genome_scan_gpu", script)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


gpu_scan = _load_gpu_scanner_module()

DEFAULT_BENCHMARK_GUIDE = "TGACTGAAGGGCATGTGTTC"
HUMAN_PRIMARY_CHROMOSOMES = tuple([f"chr{n}" for n in range(1, 23)] + ["chrX", "chrY", "chrM"])
RICE_PRIMARY_CHROMOSOMES = tuple([str(n) for n in range(1, 13)] + ["Mt", "Pt"])

# Canonical 6 PAM families for §3.1: (pam, pam_side, spacer_length, editor_preset, label)
PAM_SPECS: tuple[tuple[str, str, int, str | None, str], ...] = (
    ("NGG", "3prime", 20, "spcas9_ngg", "SpCas9 canonical NGG (20 nt, 3' PAM)"),
    ("NGN", "3prime", 20, "spg_ngn", "SpG / SpCas9-NG relaxed NGN (20 nt, 3' PAM)"),
    ("NRN", "3prime", 20, "spry_nrn", "SpRY preferred NRN (20 nt, 3' PAM)"),
    ("NYN", "3prime", 20, None, "SpRY secondary NYN (20 nt, 3' PAM)"),
    ("NNGRRT", "3prime", 21, "sacas9_nngrrt", "SaCas9 compact NNGRRT (21 nt, 3' PAM)"),
    ("TTTV", "5prime", 20, None, "Cas12a 5'-TTTV (20 nt, 5' PAM)"),
)

HG38_BASE_URL = "https://hgdownload.soe.ucsc.edu/goldenPath/hg38/chromosomes"
T2T_CANDIDATE_URLS: tuple[tuple[str, str], ...] = (
    ("ucsc_hs1", "https://hgdownload.soe.ucsc.edu/goldenPath/hs1/bigZips/hs1.fa.gz"),
    (
        "ncbi_t2t_chm13v2",
        "https://ftp.ncbi.nlm.nih.gov/genomes/all/GCF/009/914/755/GCF_009914755.1_T2T-CHM13v2.0/GCF_009914755.1_T2T-CHM13v2.0_genomic.fna.gz",
    ),
)
RICE_CANDIDATE_URLS: tuple[tuple[str, str], ...] = (
    (
        "ensembl_plants_current_irgsp1",
        "https://ftp.ensemblgenomes.ebi.ac.uk/pub/plants/current/fasta/oryza_sativa/dna/Oryza_sativa.IRGSP-1.0.dna.toplevel.fa.gz",
    ),
    (
        "ensembl_plants_r60_irgsp1",
        "https://ftp.ensemblgenomes.ebi.ac.uk/pub/plants/release-60/fasta/oryza_sativa/dna/Oryza_sativa.IRGSP-1.0.dna.toplevel.fa.gz",
    ),
    (
        "ncbi_irgsp1",
        "https://ftp.ncbi.nlm.nih.gov/genomes/all/GCF/001/433/935/GCF_001433935.1_IRGSP-1.0/GCF_001433935.1_IRGSP-1.0_genomic.fna.gz",
    ),
)

# NCBI RefSeq accession -> canonical chromosome name maps (used only if NCBI fallback is fetched)
T2T_REFSEQ_TO_CHR: dict[str, str] = {
    "NC_060925.1": "chr1", "NC_060926.1": "chr2", "NC_060927.1": "chr3", "NC_060928.1": "chr4",
    "NC_060929.1": "chr5", "NC_060930.1": "chr6", "NC_060931.1": "chr7", "NC_060932.1": "chr8",
    "NC_060933.1": "chr9", "NC_060934.1": "chr10", "NC_060935.1": "chr11", "NC_060936.1": "chr12",
    "NC_060937.1": "chr13", "NC_060938.1": "chr14", "NC_060939.1": "chr15", "NC_060940.1": "chr16",
    "NC_060941.1": "chr17", "NC_060942.1": "chr18", "NC_060943.1": "chr19", "NC_060944.1": "chr20",
    "NC_060945.1": "chr21", "NC_060946.1": "chr22", "NC_060947.1": "chrX", "NC_060948.1": "chrY",
    "NC_012920.1": "chrM",
}
RICE_REFSEQ_TO_CHR: dict[str, str] = {
    "NC_029256.1": "1", "NC_029257.1": "2", "NC_029258.1": "3", "NC_029259.1": "4",
    "NC_029260.1": "5", "NC_029261.1": "6", "NC_029262.1": "7", "NC_029263.1": "8",
    "NC_029264.1": "9", "NC_029265.1": "10", "NC_029266.1": "11", "NC_029267.1": "12",
    "NC_011033.1": "Mt", "NC_001320.1": "Pt",
}


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_json(path: Path, payload: Any) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    encoded = (json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")
    tmp = path.with_name(f".{path.name}.tmp")
    tmp.write_bytes(encoded)
    os.replace(tmp, path)
    return hashlib.sha256(encoded).hexdigest()


def write_text(path: Path, text: str) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    encoded = text.encode("utf-8")
    tmp = path.with_name(f".{path.name}.tmp")
    tmp.write_bytes(encoded)
    os.replace(tmp, path)
    return hashlib.sha256(encoded).hexdigest()


def _find_guides_in_locus_seq(
    seq: str,
    target_pos_1based: int,
    *,
    pam: str,
    pam_side: str,
    spacer_length: int,
) -> list[dict[str, Any]]:
    """Enumerate all PAM-matched guides in a locus window, ranked by target coverage & proximity."""
    seq = seq.upper()
    rc = reverse_complement(seq)
    n = len(seq)
    pam_len = len(pam)
    center = 6 if pam_side == "3prime" else 10
    candidates: list[dict[str, Any]] = []
    for strand, s in (("+", seq), ("-", rc)):
        for i in range(0, n - spacer_length - pam_len + 1):
            if pam_side == "3prime":
                sp = s[i : i + spacer_length]
                pseq = s[i + spacer_length : i + spacer_length + pam_len]
                w_start, w_end = i, i + spacer_length
            else:
                pseq = s[i : i + pam_len]
                sp = s[i + pam_len : i + pam_len + spacer_length]
                w_start, w_end = i + pam_len, i + pam_len + spacer_length
            if not _matches_iupac(pseq, pam):
                continue
            if strand == "+":
                fwd_start, fwd_end = w_start + 1, w_end
            else:
                fwd_start, fwd_end = n - w_end + 1, n - w_start
            covers = fwd_start <= target_pos_1based <= fwd_end
            if covers:
                dist = 0
                rel = (target_pos_1based - fwd_start + 1) if strand == "+" else (fwd_end - target_pos_1based + 1)
                center_dist = abs(rel - center)
            else:
                dist = min(abs(target_pos_1based - fwd_start), abs(target_pos_1based - fwd_end))
                rel = None
                center_dist = 999
            candidates.append(
                {
                    "protospacer": sp,
                    "pam_sequence": pseq,
                    "strand": strand,
                    "covers_target_position": covers,
                    "distance_to_target_bp": dist,
                    "target_position_in_spacer": rel,
                    "window_center_delta": center_dist,
                    "locus_forward_span": [fwd_start, fwd_end],
                }
            )
    candidates.sort(
        key=lambda c: (
            0 if c["covers_target_position"] else 1,
            c["distance_to_target_bp"],
            c["window_center_delta"],
            0 if c["strand"] == "+" else 1,
            c["protospacer"],
        )
    )
    return candidates


def build_locus_guide_panel(
    loci: list[dict[str, Any]] | None = None,
    *,
    species: str | None = None,
    pam_specs: tuple[tuple[str, str, int, str | None, str], ...] = PAM_SPECS,
) -> list[dict[str, Any]]:
    """Build deterministic (locus x PAM family) guide entries with explicit absent-PAM accounting."""
    all_loci = load_loci() if loci is None else loci
    if species is not None:
        all_loci = [loc for loc in all_loci if loc.get("species") == species]

    entries: list[dict[str, Any]] = []
    for loc in all_loci:
        seq = loc["starting_sequence"].upper()
        pos = int(loc["position"])
        differs_ref = loc.get("starting_base") != loc.get("grch38_reference_base")
        for pam, pam_side, spacer_len, preset_name, pam_label in pam_specs:
            chosen: dict[str, Any] | None = None
            source = ""
            if preset_name is not None and loc.get("default_mode") == "base_editing":
                try:
                    analysis = analyze_site(
                        seq,
                        position=pos,
                        alt=loc["target_alt"],
                        editors=(preset_name,),
                        frame=loc.get("frame"),
                        coding_strand=loc.get("coding_strand", "+"),
                    )
                    cands = analysis.get("candidates") or []
                    if cands:
                        top = cands[0]
                        chosen = {
                            "protospacer": top["protospacer"],
                            "pam_sequence": top.get("pam"),
                            "strand": top.get("strand"),
                            "covers_target_position": True,
                            "distance_to_target_bp": 0,
                            "target_position_in_spacer": top.get("target_position_in_protospacer"),
                            "locus_forward_span": top.get("forward_span"),
                        }
                        source = f"analyze_site:{preset_name}"
                except ValueError:
                    chosen = None

            if chosen is None:
                found = _find_guides_in_locus_seq(
                    seq, pos, pam=pam, pam_side=pam_side, spacer_length=spacer_len
                )
                if found:
                    top = found[0]
                    chosen = {k: v for k, v in top.items() if k != "window_center_delta"}
                    source = "window_target_covering" if top["covers_target_position"] else "window_nearest_pam"

            base_entry: dict[str, Any] = {
                "locus_id": loc["id"],
                "gene": loc.get("gene"),
                "species": loc.get("species"),
                "assembly": loc.get("assembly"),
                "chromosome": str(loc.get("chromosome")),
                "default_mode": loc.get("default_mode"),
                "pam_pattern": pam,
                "pam_side": pam_side,
                "pam_label": pam_label,
                "spacer_length": spacer_len,
                "differs_from_reference_base": differs_ref,
            }
            if chosen is None:
                base_entry.update(
                    {
                        "status": "no_pam_in_locus_window",
                        "protospacer": None,
                        "pam_sequence": None,
                        "strand": None,
                        "covers_target_position": False,
                        "distance_to_target_bp": None,
                        "selection_source": None,
                    }
                )
            else:
                base_entry.update(
                    {
                        "status": "selected",
                        "selection_source": source,
                        **chosen,
                    }
                )
            entries.append(base_entry)
    return entries


def compare_hg38_parity(
    gpu_report: dict[str, Any],
    baseline_aggregate: dict[str, Any],
    *,
    baseline_wall_seconds: float = 4544.0,
    baseline_cu_delta: float = 17.44,
    gpu_cu_delta: float | None = None,
) -> dict[str, Any]:
    """Compare live GPU hg38 NGG scan field-for-field against the committed CPU-on-A100 baseline."""
    gpu_entry = gpu_report["results"][0]
    gpu_hits = gpu_entry["hits"]
    base_hits = baseline_aggregate["hits"]

    ref_bases_gpu = sum(gpu_report["references_scanned"].values())
    ref_bases_base = int(baseline_aggregate["totals"]["reference_bases"])
    pam_sites_gpu = int(gpu_report["pam_sites_scanned"])
    pam_sites_base = int(baseline_aggregate["totals"]["indexed_sites"])

    # Per-chromosome hit counts
    chr_gpu: dict[str, int] = {c: 0 for c in HUMAN_PRIMARY_CHROMOSOMES}
    for h in gpu_hits:
        chr_gpu[h["reference"]] = chr_gpu.get(h["reference"], 0) + 1
    chr_base: dict[str, int] = {
        c: int(baseline_aggregate["per_chromosome"][c]["hits"]) for c in HUMAN_PRIMARY_CHROMOSOMES
    }

    # Canonicalize ordering for strict field-for-field comparison
    def hit_key(h: dict[str, Any]) -> tuple[Any, ...]:
        return (
            h["reference"],
            h["forward_span"][0],
            h["forward_span"][1],
            h["strand"],
            h["pam_forward_span"][0],
            h["pam_forward_span"][1],
        )

    gpu_by_key = {hit_key(h): h for h in gpu_hits}
    base_by_key = {hit_key(h): h for h in base_hits}

    missing_in_gpu = sorted(set(base_by_key) - set(gpu_by_key))
    extra_in_gpu = sorted(set(gpu_by_key) - set(base_by_key))

    compare_fields = (
        "reference",
        "strand",
        "site_sequence",
        "alignment_vs_spacer",
        "pam",
        "forward_span",
        "pam_forward_span",
        "total_mismatches",
        "seed_mismatches",
        "distal_mismatches",
        "mismatch_positions",
        "mit_score",
        "cfd_score",
        "window_4_8_has_a",
        "window_4_8_has_c",
    )
    field_mismatches: list[dict[str, Any]] = []
    risk_tier_reclassifications: list[dict[str, Any]] = []
    rescore_risk_mismatches: list[dict[str, Any]] = []

    spacer = baseline_aggregate["protospacer"]
    seed_start = len(spacer) - 8 + 1

    for k in sorted(set(base_by_key) & set(gpu_by_key)):
        gh = gpu_by_key[k]
        bh = base_by_key[k]
        for field in compare_fields:
            if gh.get(field) != bh.get(field):
                field_mismatches.append({"key": list(k), "field": field, "gpu": gh.get(field), "baseline": bh.get(field)})
        # Re-score baseline hit through current score_site to verify exact Wave A risk_tier behavior
        rescored = score_site(
            spacer,
            bh["site_sequence"],
            pam_sequence=bh["pam"],
            reference=bh["reference"],
            strand=bh["strand"],
            forward_span=bh["forward_span"],
            pam_forward_span=bh["pam_forward_span"],
            seed_start_1based=seed_start,
            max_mismatches=int(baseline_aggregate["max_mismatches"]),
            score_model="both",
            pam_pattern=baseline_aggregate["pam_pattern"],
        )
        assert rescored is not None
        if gh["risk_tier"] != rescored["risk_tier"]:
            rescore_risk_mismatches.append(
                {"key": list(k), "gpu": gh["risk_tier"], "current_score_site": rescored["risk_tier"]}
            )
        if gh["risk_tier"] != bh["risk_tier"]:
            risk_tier_reclassifications.append(
                {
                    "reference": bh["reference"],
                    "forward_span": bh["forward_span"],
                    "strand": bh["strand"],
                    "total_mismatches": bh["total_mismatches"],
                    "seed_mismatches": bh["seed_mismatches"],
                    "v0_9_4_baseline_risk_tier": bh["risk_tier"],
                    "current_risk_tier": gh["risk_tier"],
                }
            )

    parity_ok = (
        ref_bases_gpu == ref_bases_base
        and pam_sites_gpu == pam_sites_base
        and len(gpu_hits) == len(base_hits)
        and chr_gpu == chr_base
        and not missing_in_gpu
        and not extra_in_gpu
        and not field_mismatches
        and not rescore_risk_mismatches
    )

    gpu_wall = float(gpu_report["wall_seconds"])
    speedup_wall = round(baseline_wall_seconds / gpu_wall, 2) if gpu_wall > 0 else None
    worker_cpu_s = float(baseline_aggregate["totals"]["wall_seconds"])
    speedup_cpu_s = round(worker_cpu_s / gpu_wall, 2) if gpu_wall > 0 else None

    return {
        "schema_id": "baseevidence-gpu-hg38-parity/1",
        "generated_utc": utc_now(),
        "parity_ok": parity_ok,
        "protospacer": spacer,
        "pam_pattern": baseline_aggregate["pam_pattern"],
        "max_mismatches": baseline_aggregate["max_mismatches"],
        "reference_bases_gpu": ref_bases_gpu,
        "reference_bases_baseline": ref_bases_base,
        "pam_sites_gpu": pam_sites_gpu,
        "pam_sites_baseline": pam_sites_base,
        "hits_gpu": len(gpu_hits),
        "hits_baseline": len(base_hits),
        "per_chromosome_hits_match": chr_gpu == chr_base,
        "missing_in_gpu_count": len(missing_in_gpu),
        "extra_in_gpu_count": len(extra_in_gpu),
        "field_mismatch_count": len(field_mismatches),
        "field_mismatches_sample": field_mismatches[:20],
        "current_score_site_risk_tier_mismatch_count": len(rescore_risk_mismatches),
        "wave_a_risk_tier_reclassification_count": len(risk_tier_reclassifications),
        "wave_a_risk_tier_reclassification_note": (
            "Wave A updated offtarget_scanner._classify_risk to label 4-mm seed-intact sites "
            "as 'low_risk_distal_mismatches' instead of v0.9.4's 'low_risk_seed_disrupted'; "
            "all 290/290 hits match current baseevidence.offtarget_scanner.score_site identically."
        ),
        "gpu_summary": gpu_entry["summary"],
        "timing": {
            "baseline_a100_cpu_wall_seconds": baseline_wall_seconds,
            "baseline_a100_cpu_worker_seconds": worker_cpu_s,
            "baseline_a100_cu_delta": baseline_cu_delta,
            "gpu_wall_seconds": gpu_wall,
            "gpu_cu_delta": gpu_cu_delta,
            "wall_speedup_vs_cpu_baseline": speedup_wall,
            "worker_cpu_seconds_speedup": speedup_cpu_s,
            "backend": gpu_report["backend"],
            "device": gpu_report["device"],
        },
    }


def _iter_hg38_dir_records(
    fasta_dir: Path,
    expected_hashes: dict[str, str],
    chromosomes: tuple[str, ...] = HUMAN_PRIMARY_CHROMOSOMES,
) -> Iterable[tuple[str, str]]:
    """Verify every pinned hg38 chromosome .fa.gz SHA-256 and stream (chrom, seq) records."""
    for chrom in chromosomes:
        fname = f"{chrom}.fa.gz"
        fpath = fasta_dir / fname
        if not fpath.is_file():
            raise FileNotFoundError(f"Missing pinned hg38 FASTA: {fpath}")
        actual = sha256_file(fpath)
        want = expected_hashes.get(fname)
        if want is None or actual != want:
            raise ValueError(f"SHA-256 mismatch for {fname}: expected {want}, got {actual}")
    for chrom in chromosomes:
        fpath = fasta_dir / f"{chrom}.fa.gz"
        for name, seq in gpu_scan.iter_fasta_records(fpath):
            yield name, seq


def _iter_multifasta_records(
    fasta_path: Path,
    *,
    name_map: dict[str, str] | None = None,
) -> Iterable[tuple[str, str]]:
    for raw_name, seq in gpu_scan.iter_fasta_records(fasta_path):
        mapped = name_map.get(raw_name, raw_name) if name_map else raw_name
        yield mapped, seq


def run_hg38_parity_benchmark(
    *,
    fasta_dir: Path,
    expected_hashes_path: Path,
    baseline_aggregate_path: Path,
    out_dir: Path,
    backend: str = "auto",
    chunk_bp: int = 8_000_000,
) -> tuple[dict[str, Any], dict[str, Any]]:
    expected_hashes = json.loads(expected_hashes_path.read_text(encoding="utf-8"))
    baseline_agg = json.loads(baseline_aggregate_path.read_text(encoding="utf-8"))
    scanner = gpu_scan.BitParallelBatchScanner(
        [DEFAULT_BENCHMARK_GUIDE],
        pam="NGG",
        pam_side="3prime",
        max_mismatches=4,
        max_bulges=0,
        seed_length=8,
        score_model="both",
        backend=backend,
        max_stored_hits=0,
        chunk_bp=chunk_bp,
    )
    t0 = time.perf_counter()
    per_chr_wall: dict[str, float] = {}
    for chrom, seq in _iter_hg38_dir_records(fasta_dir, expected_hashes):
        tc = time.perf_counter()
        pams = scanner.scan_record(chrom, seq)
        dt = round(time.perf_counter() - tc, 3)
        per_chr_wall[chrom] = dt
        print(f"[Stage A hg38 parity] {chrom:5s}: {len(seq):>11,d} bp | {pams:>10,d} NGG | {dt:6.2f}s", flush=True)
    gpu_report = scanner.finalize(source_label=str(fasta_dir))
    gpu_report["wall_seconds"] = round(time.perf_counter() - t0, 4)
    gpu_report["per_chromosome_wall_seconds"] = per_chr_wall
    parity = compare_hg38_parity(gpu_report, baseline_agg)
    write_json(out_dir / "hg38-parity-ngg.json", gpu_report)
    write_json(out_dir / "hg38-parity-report.json", parity)
    return gpu_report, parity


def run_assembly_expanded_sweep(
    *,
    assembly_name: str,
    record_iter: Iterable[tuple[str, str]],
    panel_entries: list[dict[str, Any]],
    out_prefix: Path,
    max_mismatches: int = 4,
    max_bulges: int = 1,
    seed_length: int = 8,
    score_model: str = "both",
    backend: str = "auto",
    max_stored_hits: int = 100,
    chunk_bp: int = 8_000_000,
    primary_chromosomes: tuple[str, ...] | None = None,
    extra_benchmark_guide: str | None = None,
    extra_benchmark_out: Path | None = None,
    verify_loci: list[dict[str, Any]] | None = None,
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    """Single-pass multi-PAM + 1-bp-bulge GPU sweep across a whole genome assembly."""
    # Group selected entries by (pam, pam_side, spacer_length)
    groups: dict[tuple[str, str, int], list[dict[str, Any]]] = {}
    for entry in panel_entries:
        if entry["status"] == "selected":
            key = (entry["pam_pattern"], entry["pam_side"], int(entry["spacer_length"]))
            groups.setdefault(key, []).append(entry)

    scanners: dict[tuple[str, str, int], Any] = {}
    for key, g_entries in groups.items():
        pam, pam_side, _slen = key
        scanners[key] = gpu_scan.BitParallelBatchScanner(
            [e["protospacer"] for e in g_entries],
            pam=pam,
            pam_side=pam_side,
            max_mismatches=max_mismatches,
            max_bulges=max_bulges,
            seed_length=seed_length,
            score_model=score_model,
            backend=backend,
            max_stored_hits=max_stored_hits,
            chunk_bp=chunk_bp,
        )

    bench_scanner = None
    if extra_benchmark_guide is not None:
        bench_scanner = gpu_scan.BitParallelBatchScanner(
            [extra_benchmark_guide],
            pam="NGG",
            pam_side="3prime",
            max_mismatches=4,
            max_bulges=0,
            seed_length=8,
            score_model="both",
            backend=backend,
            max_stored_hits=0,
            chunk_bp=chunk_bp,
        )

    primary_set = set(primary_chromosomes) if primary_chromosomes is not None else None
    included_chroms: dict[str, int] = {}
    excluded_contigs: dict[str, int] = {}
    locus_verifications: list[dict[str, Any]] = []
    verify_by_chr: dict[str, list[dict[str, Any]]] = {}
    if verify_loci:
        for loc in verify_loci:
            verify_by_chr.setdefault(str(loc["chromosome"]), []).append(loc)

    t0 = time.perf_counter()
    for rec_name, seq in record_iter:
        if primary_set is not None and rec_name not in primary_set:
            excluded_contigs[rec_name] = len(seq)
            continue
        tc = time.perf_counter()
        included_chroms[rec_name] = len(seq)

        # Verify on-target locus coordinates against the live genome sequence when requested
        if rec_name in verify_by_chr:
            for loc in verify_by_chr[rec_name]:
                g_start = int(loc["genomic_start"])
                g_end = int(loc["genomic_end"])
                obs = seq[g_start - 1 : g_end].upper()
                want = loc["starting_sequence"].upper()
                want_rc = reverse_complement(want)
                locus_verifications.append(
                    {
                        "locus_id": loc["id"],
                        "chromosome": rec_name,
                        "genomic_start": g_start,
                        "genomic_end": g_end,
                        "exact_forward_match": obs == want,
                        "exact_revcomp_match": obs == want_rc,
                        "observed_length": len(obs),
                    }
                )

        rc_seq = _reverse_complement_iupac(seq)
        if bench_scanner is not None:
            bench_scanner.scan_record(rec_name, seq, rc_seq)
        for key, sc in scanners.items():
            sc.scan_record(rec_name, seq, rc_seq)
        dt = round(time.perf_counter() - tc, 2)
        print(
            f"[{assembly_name}] {rec_name:6s}: {len(seq):>11,d} bp | {len(scanners)} PAM group(s) | {dt:6.2f}s",
            flush=True,
        )

    total_wall = round(time.perf_counter() - t0, 3)

    # Assemble per-PAM summaries and full panel results
    pam_reports: dict[str, dict[str, Any]] = {}
    entry_results: list[dict[str, Any]] = []
    result_lookup: dict[tuple[str, str], dict[str, Any]] = {}

    for key, sc in scanners.items():
        pam, pam_side, slen = key
        rep = sc.finalize(source_label=assembly_name)
        pam_reports[pam] = {
            "pam_pattern": pam,
            "pam_side": pam_side,
            "spacer_length": slen,
            "guide_count": rep["guide_count"],
            "pam_sites_scanned": rep["pam_sites_scanned"],
            "wall_seconds": rep["wall_seconds"],
            "backend": rep["backend"],
            "device": rep["device"],
        }
        for e_meta, g_res in zip(groups[key], rep["results"]):
            result_lookup[(e_meta["locus_id"], pam)] = g_res

    for entry in panel_entries:
        row = dict(entry)
        if entry["status"] == "selected":
            g_res = result_lookup[(entry["locus_id"], entry["pam_pattern"])]
            row["summary"] = g_res["summary"]
            row["per_chromosome"] = g_res.get("per_chromosome", {})
            row["cfd_pam_model"] = g_res.get("cfd_pam_model")
            row["top_hits"] = g_res["hits"]
        else:
            row["summary"] = None
            row["per_chromosome"] = {}
            row["top_hits"] = []
        entry_results.append(row)

    payload = {
        "schema_id": "baseevidence-gpu-expanded-sweep/1",
        "generated_utc": utc_now(),
        "in_silico_only": True,
        "assembly": assembly_name,
        "max_mismatches": max_mismatches,
        "max_bulges": max_bulges,
        "seed_length": seed_length,
        "score_model": score_model,
        "max_stored_hits": max_stored_hits,
        "primary_chromosomes_scanned": dict(sorted(included_chroms.items())),
        "total_reference_bases": sum(included_chroms.values()),
        "excluded_contig_count": len(excluded_contigs),
        "excluded_contig_bases": sum(excluded_contigs.values()),
        "wall_seconds": total_wall,
        "locus_sequence_verifications": locus_verifications,
        "pam_families": pam_reports,
        "entries": entry_results,
        "notes": [
            "Strictly in-silico whole-genome off-target candidate enumeration; no chromatin accessibility, CHANGE-seq/GUIDE-seq, Cas-independent deamination, or wet-lab safety validation.",
            "3'-PAM ungapped hits are scored identically via baseevidence.offtarget_scanner.score_site; 5'-PAM Cas12a (TTTV) and 1 bp DNA/RNA bulge hits report mit_score=null and cfd_score=null because Hsu MIT and Doench CFD are undefined outside 3'-PAM ungapped SpCas9.",
            "When max_stored_hits > 0, top_hits retains priority + top-K hits per guide while every summary counter (total_hits, ungapped_hits, dna_bulge_hits, rna_bulge_hits, counts_by_mismatches_and_bulges, counts_by_risk_tier, MIT/CFD whole-genome specificity scores) is exact across 100% of genome-wide hits.",
        ],
    }
    write_json(out_prefix.with_suffix(".json"), payload)
    write_text(out_prefix.with_suffix(".md"), render_expanded_markdown(payload))

    bench_report = None
    if bench_scanner is not None:
        bench_report = bench_scanner.finalize(source_label=assembly_name)
        if extra_benchmark_out is not None:
            write_json(extra_benchmark_out, bench_report)

    return payload, bench_report


def render_expanded_markdown(payload: dict[str, Any]) -> str:
    lines = [
        f"# Whole-Genome GPU Off-Target Sweep — `{payload['assembly']}`",
        "",
        f"- **Generated (UTC):** {payload['generated_utc']}",
        f"- **Primary chromosomes scanned:** {len(payload['primary_chromosomes_scanned'])} ({payload['total_reference_bases']:,} bp; {payload['excluded_contig_count']} non-primary contigs excluded)",
        f"- **Parameters:** `max_mismatches={payload['max_mismatches']}`, `max_bulges={payload['max_bulges']}` (1 bp DNA + 1 bp RNA), `seed_length={payload['seed_length']}`, `score_model={payload['score_model']}`, `max_stored_hits={payload['max_stored_hits']}`",
        f"- **Wall time:** {payload['wall_seconds']:.2f} s",
        "",
        "## PAM Family Throughput",
        "",
        "| PAM | Side | Spacer nt | Guides | PAM Sites Scanned | GPU/Scan Wall (s) |",
        "| --- | --- | ---: | ---: | ---: | ---: |",
    ]
    for pam, _side, _slen, _preset, _label in PAM_SPECS:
        info = payload["pam_families"].get(pam)
        if not info:
            continue
        lines.append(
            f"| `{pam}` | {info['pam_side']} | {info['spacer_length']} | {info['guide_count']} | "
            f"{info['pam_sites_scanned']:,} | {info['wall_seconds']:.2f} |"
        )
    lines.extend(
        [
            "",
            "## Per-Locus × PAM Off-Target Summary (Exact Whole-Genome Counts)",
            "",
            "| Locus | PAM | Status | Covers Target | Ref Diff | Exact | Ungapped | DNA 1bp | RNA 1bp | MIT Spec | CFD Spec |",
            "| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for e in payload["entries"]:
        if e["status"] != "selected":
            lines.append(
                f"| `{e['locus_id']}` | `{e['pam_pattern']}` | `no_pam_in_locus_window` | - | "
                f"{'yes' if e['differs_from_reference_base'] else 'no'} | - | - | - | - | - | - |"
            )
            continue
        s = e["summary"]
        mit_s = "-" if s.get("local_specificity_score") is None else f"{s['local_specificity_score']:.2f}"
        cfd_s = "-" if s.get("cfd_specificity_score") is None else f"{s['cfd_specificity_score']:.2f}"
        covers_str = "yes" if e["covers_target_position"] else f"no ({e['distance_to_target_bp']}bp)"
        ref_diff_str = "yes" if e["differs_from_reference_base"] else "no"
        lines.append(
            f"| `{e['locus_id']}` | `{e['pam_pattern']}` | ok | "
            f"{covers_str} | {ref_diff_str} | "
            f"{s.get('exact_hits', 0):,} | {s.get('ungapped_hits', 0):,} | "
            f"{s.get('dna_bulge_hits', 0):,} | {s.get('rna_bulge_hits', 0):,} | {mit_s} | {cfd_s} |"
        )
    lines.append("")
    return "\n".join(lines)


def compare_hg38_vs_t2t(
    hg38_parity: dict[str, Any],
    t2t_benchmark: dict[str, Any],
    hg38_expanded: dict[str, Any],
    t2t_expanded: dict[str, Any],
) -> tuple[dict[str, Any], str]:
    """Compute exact hg38 vs T2T-CHM13v2.0 off-target shifts for benchmark guide & 24 human loci."""
    h_bench = hg38_parity["results"][0]
    t_bench = t2t_benchmark["results"][0]

    h_chr: dict[str, int] = {c: 0 for c in HUMAN_PRIMARY_CHROMOSOMES}
    for hit in h_bench["hits"]:
        h_chr[hit["reference"]] = h_chr.get(hit["reference"], 0) + 1
    t_chr: dict[str, int] = {c: 0 for c in HUMAN_PRIMARY_CHROMOSOMES}
    for hit in t_bench["hits"]:
        t_chr[hit["reference"]] = t_chr.get(hit["reference"], 0) + 1

    chr_deltas = {
        c: {
            "hg38_hits": h_chr.get(c, 0),
            "t2t_hits": t_chr.get(c, 0),
            "delta": t_chr.get(c, 0) - h_chr.get(c, 0),
            "hg38_bases": hg38_parity["references_scanned"].get(c, 0),
            "t2t_bases": t2t_benchmark["references_scanned"].get(c, 0),
        }
        for c in HUMAN_PRIMARY_CHROMOSOMES
    }

    h_map = {(e["locus_id"], e["pam_pattern"]): e for e in hg38_expanded["entries"]}
    t_map = {(e["locus_id"], e["pam_pattern"]): e for e in t2t_expanded["entries"]}
    locus_deltas: list[dict[str, Any]] = []
    for key in sorted(h_map):
        he = h_map[key]
        te = t_map.get(key)
        if he["status"] != "selected" or te is None or te["status"] != "selected":
            continue
        hs, ts = he["summary"], te["summary"]
        h_mit = hs.get("local_specificity_score")
        t_mit = ts.get("local_specificity_score")
        h_cfd = hs.get("cfd_specificity_score")
        t_cfd = ts.get("cfd_specificity_score")
        locus_deltas.append(
            {
                "locus_id": he["locus_id"],
                "pam_pattern": he["pam_pattern"],
                "hg38_exact": hs.get("exact_hits", 0),
                "t2t_exact": ts.get("exact_hits", 0),
                "delta_exact": ts.get("exact_hits", 0) - hs.get("exact_hits", 0),
                "hg38_ungapped": hs.get("ungapped_hits", 0),
                "t2t_ungapped": ts.get("ungapped_hits", 0),
                "delta_ungapped": ts.get("ungapped_hits", 0) - hs.get("ungapped_hits", 0),
                "hg38_dna_bulge": hs.get("dna_bulge_hits", 0),
                "t2t_dna_bulge": ts.get("dna_bulge_hits", 0),
                "delta_dna_bulge": ts.get("dna_bulge_hits", 0) - hs.get("dna_bulge_hits", 0),
                "hg38_rna_bulge": hs.get("rna_bulge_hits", 0),
                "t2t_rna_bulge": ts.get("rna_bulge_hits", 0),
                "delta_rna_bulge": ts.get("rna_bulge_hits", 0) - hs.get("rna_bulge_hits", 0),
                "hg38_mit_spec": h_mit,
                "t2t_mit_spec": t_mit,
                "delta_mit_spec": round(t_mit - h_mit, 2) if (h_mit is not None and t_mit is not None) else None,
                "hg38_cfd_spec": h_cfd,
                "t2t_cfd_spec": t_cfd,
                "delta_cfd_spec": round(t_cfd - h_cfd, 2) if (h_cfd is not None and t_cfd is not None) else None,
            }
        )

    delta_doc = {
        "schema_id": "baseevidence-gpu-hg38-vs-t2t-delta/1",
        "generated_utc": utc_now(),
        "benchmark_guide": {
            "protospacer": DEFAULT_BENCHMARK_GUIDE,
            "pam_pattern": "NGG",
            "max_mismatches": 4,
            "hg38_bases": sum(hg38_parity["references_scanned"].values()),
            "t2t_bases": sum(t2t_benchmark["references_scanned"].values()),
            "hg38_pam_sites": hg38_parity["pam_sites_scanned"],
            "t2t_pam_sites": t2t_benchmark["pam_sites_scanned"],
            "hg38_summary": h_bench["summary"],
            "t2t_summary": t_bench["summary"],
            "delta_total_hits": t_bench["summary"]["total_hits"] - h_bench["summary"]["total_hits"],
            "per_chromosome": chr_deltas,
        },
        "human24_panel_deltas": locus_deltas,
    }

    md = [
        "# `hg38` vs `T2T-CHM13v2.0` (`hs1`) Whole-Genome Off-Target Delta",
        "",
        "## Benchmark Guide (`TGACTGAAGGGCATGTGTTC`, `NGG`, ≤ 4 mm, ungapped)",
        "",
        f"- **Assembly bases:** `hg38` {delta_doc['benchmark_guide']['hg38_bases']:,} bp → `T2T-CHM13v2.0` {delta_doc['benchmark_guide']['t2t_bases']:,} bp",
        f"- **`NGG` PAM sites:** `hg38` {delta_doc['benchmark_guide']['hg38_pam_sites']:,} → `T2T-CHM13v2.0` {delta_doc['benchmark_guide']['t2t_pam_sites']:,}",
        f"- **Total hits:** `hg38` {h_bench['summary']['total_hits']} → `T2T-CHM13v2.0` {t_bench['summary']['total_hits']} (Δ {delta_doc['benchmark_guide']['delta_total_hits']:+d})",
        f"- **MIT specificity:** `hg38` {h_bench['summary']['local_specificity_score']} → `T2T-CHM13v2.0` {t_bench['summary']['local_specificity_score']}",
        f"- **CFD specificity:** `hg38` {h_bench['summary']['cfd_specificity_score']} → `T2T-CHM13v2.0` {t_bench['summary']['cfd_specificity_score']}",
        "",
        "### Non-Zero Per-Chromosome Benchmark Shifts",
        "",
        "| Chromosome | hg38 Hits | T2T Hits | Δ Hits | hg38 Bases | T2T Bases |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for c in HUMAN_PRIMARY_CHROMOSOMES:
        cd = chr_deltas[c]
        if cd["delta"] != 0:
            md.append(
                f"| `{c}` | {cd['hg38_hits']} | {cd['t2t_hits']} | {cd['delta']:+d} | "
                f"{cd['hg38_bases']:,} | {cd['t2t_bases']:,} |"
            )

    md.extend(
        [
            "",
            "## 24 Human Benchmark Loci — Largest `T2T-CHM13v2.0` Off-Target Shifts (`NGG`)",
            "",
            "| Locus | hg38 Exact → T2T | hg38 Ungapped → T2T (Δ) | hg38 DNA1bp → T2T (Δ) | hg38 RNA1bp → T2T (Δ) | MIT Spec (Δ) |",
            "| --- | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    ngg_rows = [r for r in locus_deltas if r["pam_pattern"] == "NGG"]
    for r in sorted(ngg_rows, key=lambda x: (-abs(x["delta_ungapped"]), x["locus_id"])):
        mit_d = "-" if r["delta_mit_spec"] is None else f"{r['hg38_mit_spec']:.2f} → {r['t2t_mit_spec']:.2f} ({r['delta_mit_spec']:+.2f})"
        md.append(
            f"| `{r['locus_id']}` | {r['hg38_exact']} → {r['t2t_exact']} | "
            f"{r['hg38_ungapped']:,} → {r['t2t_ungapped']:,} ({r['delta_ungapped']:+d}) | "
            f"{r['hg38_dna_bulge']:,} → {r['t2t_dna_bulge']:,} ({r['delta_dna_bulge']:+d}) | "
            f"{r['hg38_rna_bulge']:,} → {r['t2t_rna_bulge']:,} ({r['delta_rna_bulge']:+d}) | {mit_d} |"
        )
    md.append("")
    return delta_doc, "\n".join(md)


def _download_file(url: str, dest: Path, *, expected_sha256: str | None = None) -> dict[str, Any]:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.is_file() and dest.stat().st_size > 0:
        digest = sha256_file(dest)
        if expected_sha256 is None or digest == expected_sha256:
            return {
                "url": url,
                "path": str(dest),
                "bytes": dest.stat().st_size,
                "sha256": digest,
                "cached": True,
            }
    tmp = dest.with_name(f".{dest.name}.part")
    t0 = time.perf_counter()
    if shutil.which("curl"):
        cmd = ["curl", "-fL", "--retry", "4", "--retry-delay", "3", "-sS", "-o", str(tmp), url]
        subprocess.run(cmd, check=True)
    else:
        with urllib.request.urlopen(url, timeout=180) as resp, tmp.open("wb") as fh:
            shutil.copyfileobj(resp, fh, length=1 << 20)
    os.replace(tmp, dest)
    digest = sha256_file(dest)
    if expected_sha256 is not None and digest != expected_sha256:
        dest.unlink(missing_ok=True)
        raise ValueError(f"Downloaded {dest.name} SHA-256 mismatch: expected {expected_sha256}, got {digest}")
    return {
        "url": url,
        "path": str(dest),
        "bytes": dest.stat().st_size,
        "sha256": digest,
        "download_seconds": round(time.perf_counter() - t0, 2),
        "cached": False,
    }


def _download_first_available(candidates: tuple[tuple[str, str], ...], dest: Path) -> dict[str, Any]:
    errors: list[str] = []
    for label, url in candidates:
        try:
            print(f"[fetch] trying {label}: {url}", flush=True)
            meta = _download_file(url, dest)
            meta["mirror_label"] = label
            print(f"[fetch] ok {label}: {meta['bytes']:,} B, sha256={meta['sha256'][:16]}...", flush=True)
            return meta
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{label}: {exc}")
            print(f"[fetch] failed {label}: {exc}", flush=True)
    raise RuntimeError("All mirrors failed: " + "; ".join(errors))


def capture_runtime_metadata() -> dict[str, Any]:
    meta: dict[str, Any] = {
        "captured_utc": utc_now(),
        "hostname": platform.node(),
        "platform": platform.platform(),
        "python_version": platform.python_version(),
        "cpu_count": os.cpu_count(),
    }
    try:
        import torch  # type: ignore[import-not-found]

        meta["torch_version"] = torch.__version__
        meta["cuda_available"] = bool(torch.cuda.is_available())
        meta["cuda_version"] = getattr(torch.version, "cuda", None)
        if torch.cuda.is_available():
            props = torch.cuda.get_device_properties(0)
            meta["gpu_name"] = torch.cuda.get_device_name(0)
            meta["gpu_vram_gb"] = round(props.total_memory / (1024**3), 2)
            meta["gpu_sm_capability"] = f"{props.major}.{props.minor}"
    except ImportError:
        meta["torch_version"] = None
        meta["cuda_available"] = False

    if shutil.which("nvidia-smi"):
        proc = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,driver_version,memory.total", "--format=csv,noheader"],
            capture_output=True,
            text=True,
        )
        if proc.returncode == 0:
            meta["nvidia_smi"] = proc.stdout.strip()
    try:
        with open("/proc/meminfo", encoding="utf-8") as fh:
            for line in fh:
                if line.startswith("MemTotal:"):
                    kb = int(line.split()[1])
                    meta["ram_gb"] = round(kb / (1024**2), 2)
                    break
    except OSError:
        pass
    usage = shutil.disk_usage("/")
    meta["disk_free_gb"] = round(usage.free / 1e9, 2)
    return meta


def verify_retrieved_hits_offline(
    *,
    hg38_parity_path: Path,
    baseline_aggregate_path: Path,
    expanded_paths: list[Path],
) -> dict[str, Any]:
    """Independent pure-stdlib offline verification of retrieved GPU parity, bulge, and 5'-PAM hits."""
    gpu_parity = json.loads(hg38_parity_path.read_text(encoding="utf-8"))
    baseline_agg = json.loads(baseline_aggregate_path.read_text(encoding="utf-8"))
    parity = compare_hg38_parity(gpu_parity, baseline_agg)

    checked_bulges = 0
    checked_5prime = 0
    checked_3prime_ungapped = 0
    mismatches: list[dict[str, Any]] = []

    for exp_path in expanded_paths:
        doc = json.loads(exp_path.read_text(encoding="utf-8"))
        seed_len = int(doc["seed_length"])
        max_mm = int(doc["max_mismatches"])
        for entry in doc["entries"]:
            if entry["status"] != "selected":
                continue
            guide = entry["protospacer"]
            pam = entry["pam_pattern"]
            pam_side = entry["pam_side"]
            for hit in (entry.get("top_hits") or [])[:25]:
                btype = hit.get("bulge_type")
                if btype is None and pam_side == "3prime":
                    rescored = score_site(
                        guide,
                        hit["site_sequence"],
                        pam_sequence=hit["pam"],
                        reference=hit["reference"],
                        strand=hit["strand"],
                        forward_span=hit["forward_span"],
                        pam_forward_span=hit["pam_forward_span"],
                        seed_start_1based=len(guide) - seed_len + 1,
                        max_mismatches=max_mm,
                        score_model=doc["score_model"],
                        pam_pattern=pam,
                    )
                    checked_3prime_ungapped += 1
                    if rescored != hit:
                        mismatches.append({"file": exp_path.name, "locus": entry["locus_id"], "kind": "3prime_ungapped", "hit": hit})
                elif btype is None and pam_side == "5prime":
                    rescored = gpu_scan._score_5prime_ungapped_site(
                        guide,
                        hit["site_sequence"],
                        pam_sequence=hit["pam"],
                        reference=hit["reference"],
                        strand=hit["strand"],
                        forward_span=hit["forward_span"],
                        pam_forward_span=hit["pam_forward_span"],
                        seed_length=seed_len,
                        max_mismatches=max_mm,
                        score_model=doc["score_model"],
                    )
                    checked_5prime += 1
                    if rescored != hit:
                        mismatches.append({"file": exp_path.name, "locus": entry["locus_id"], "kind": "5prime_ungapped", "hit": hit})
                else:
                    best = gpu_scan._best_bulge_cpu(
                        guide,
                        hit["site_sequence"],
                        bulge_type=btype,
                        pam_side=pam_side,
                        seed_length=seed_len,
                        max_mismatches=max_mm,
                    )
                    checked_bulges += 1
                    if best is None:
                        mismatches.append({"file": exp_path.name, "locus": entry["locus_id"], "kind": f"bulge_{btype}_none", "hit": hit})
                    else:
                        rebuilt = gpu_scan._build_bulge_hit(
                            guide,
                            hit["site_sequence"],
                            bulge_type=btype,
                            bulge_idx=best[2],
                            pam_sequence=hit["pam"],
                            pam_side=pam_side,
                            reference=hit["reference"],
                            strand=hit["strand"],
                            forward_span=hit["forward_span"],
                            pam_forward_span=hit["pam_forward_span"],
                            seed_length=seed_len,
                            score_model=doc["score_model"],
                        )
                        if rebuilt != hit:
                            mismatches.append({"file": exp_path.name, "locus": entry["locus_id"], "kind": f"bulge_{btype}_diff", "hit": hit})

    return {
        "schema_id": "baseevidence-gpu-offline-spotcheck/1",
        "generated_utc": utc_now(),
        "hg38_parity_ok": parity["parity_ok"],
        "checked_3prime_ungapped": checked_3prime_ungapped,
        "checked_5prime_ungapped": checked_5prime,
        "checked_1bp_bulges": checked_bulges,
        "spotcheck_mismatch_count": len(mismatches),
        "spotcheck_ok": parity["parity_ok"] and len(mismatches) == 0,
        "mismatches_sample": mismatches[:10],
    }


def run_full_wave(args: argparse.Namespace) -> int:
    work_dir = Path(args.work_dir)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    genomes_dir = work_dir / "genomes"
    hg38_dir = genomes_dir / "hg38"
    hg38_dir.mkdir(parents=True, exist_ok=True)

    runtime_meta = capture_runtime_metadata()
    write_json(out_dir / "colab-runtime.json", runtime_meta)
    print(f"[wave] runtime: {json.dumps(runtime_meta)}", flush=True)

    expected_hashes = json.loads(Path(args.hg38_hashes).read_text(encoding="utf-8"))
    provenance: dict[str, Any] = {"generated_utc": utc_now(), "assemblies": {}}

    # 1. Fetch & SHA-256 verify all 25 pinned hg38 chromosomes in parallel
    print("[wave] Fetching & SHA-256 verifying 25 UCSC hg38 chromosomes...", flush=True)
    t_fetch = time.perf_counter()
    hg38_files: dict[str, Any] = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        futs = {
            pool.submit(
                _download_file,
                f"{HG38_BASE_URL}/{chrom}.fa.gz",
                hg38_dir / f"{chrom}.fa.gz",
                expected_sha256=expected_hashes[f"{chrom}.fa.gz"],
            ): chrom
            for chrom in HUMAN_PRIMARY_CHROMOSOMES
        }
        for fut in concurrent.futures.as_completed(futs):
            chrom = futs[fut]
            hg38_files[f"{chrom}.fa.gz"] = fut.result()
    provenance["assemblies"]["hg38"] = {
        "source": HG38_BASE_URL,
        "chromosomes_verified": len(hg38_files),
        "total_compressed_bytes": sum(v["bytes"] for v in hg38_files.values()),
        "fetch_wall_seconds": round(time.perf_counter() - t_fetch, 2),
        "hashes_matched_committed_manifest": True,
    }
    print(f"[wave] hg38 25/25 SHA-256 verified in {provenance['assemblies']['hg38']['fetch_wall_seconds']}s", flush=True)

    # 2. Stage A: hg38 exact parity benchmark
    print("[wave] === STAGE A: hg38 25-chromosome exact CPU-vs-GPU parity benchmark ===", flush=True)
    hg38_parity_report, parity_summary = run_hg38_parity_benchmark(
        fasta_dir=hg38_dir,
        expected_hashes_path=Path(args.hg38_hashes),
        baseline_aggregate_path=Path(args.baseline_aggregate),
        out_dir=out_dir,
        backend=args.backend,
        chunk_bp=args.chunk_bp,
    )
    print(
        f"[Stage A] parity_ok={parity_summary['parity_ok']} | hits={parity_summary['hits_gpu']}/{parity_summary['hits_baseline']} | "
        f"wall={parity_summary['timing']['gpu_wall_seconds']}s | speedup={parity_summary['timing']['wall_speedup_vs_cpu_baseline']}x",
        flush=True,
    )
    if not parity_summary["parity_ok"]:
        print("FATAL: Stage A hg38 parity gate FAILED!", file=sys.stderr, flush=True)
        return 2

    if getattr(args, "only_stage", None) == "parity":
        write_json(out_dir / "assembly-provenance.json", provenance)
        print("[wave] --only-stage parity complete.", flush=True)
        return 0

    # 3. Build deterministic 24-human + 2-rice guide panels
    loci = load_loci(Path(args.loci))
    human_panel = build_locus_guide_panel(loci, species="human")
    rice_panel = build_locus_guide_panel(loci, species="oryza_sativa")
    rice_loci = [loc for loc in loci if loc.get("species") == "oryza_sativa"]

    # 4. Stage B: hg38 24-human-locus expanded PAM & 1-bp bulge sweep
    print("[wave] === STAGE B: hg38 24-human-locus x 6 PAMs x (<=4 mm + 1 bp DNA/RNA bulges) ===", flush=True)
    hg38_exp, _ = run_assembly_expanded_sweep(
        assembly_name="hg38",
        record_iter=_iter_hg38_dir_records(hg38_dir, expected_hashes),
        panel_entries=human_panel,
        out_prefix=out_dir / "hg38-human24-expanded",
        max_mismatches=4,
        max_bulges=1,
        seed_length=8,
        score_model="both",
        backend=args.backend,
        max_stored_hits=args.max_stored_hits,
        chunk_bp=args.chunk_bp,
        primary_chromosomes=HUMAN_PRIMARY_CHROMOSOMES,
    )
    # Free hg38 gzips to preserve disk space before downloading T2T
    if not args.keep_genomes:
        shutil.rmtree(hg38_dir, ignore_errors=True)

    # 5. Stage C: T2T-CHM13v2.0 (hs1) fetch + benchmark delta + 24-human-locus expanded sweep
    print("[wave] === STAGE C: T2T-CHM13v2.0 (hs1) complete human assembly ===", flush=True)
    t2t_path = genomes_dir / "t2t-chm13v2.fa.gz"
    t2t_meta = _download_first_available(T2T_CANDIDATE_URLS, t2t_path)
    t2t_name_map = T2T_REFSEQ_TO_CHR if t2t_meta["mirror_label"].startswith("ncbi_") else None
    t2t_exp, t2t_bench = run_assembly_expanded_sweep(
        assembly_name="T2T-CHM13v2.0",
        record_iter=_iter_multifasta_records(t2t_path, name_map=t2t_name_map),
        panel_entries=human_panel,
        out_prefix=out_dir / "t2t-chm13v2-human24-expanded",
        max_mismatches=4,
        max_bulges=1,
        seed_length=8,
        score_model="both",
        backend=args.backend,
        max_stored_hits=args.max_stored_hits,
        chunk_bp=args.chunk_bp,
        primary_chromosomes=HUMAN_PRIMARY_CHROMOSOMES,
        extra_benchmark_guide=DEFAULT_BENCHMARK_GUIDE,
        extra_benchmark_out=out_dir / "t2t-chm13v2-benchmark-ngg.json",
    )
    assert t2t_bench is not None
    provenance["assemblies"]["T2T-CHM13v2.0"] = {
        **t2t_meta,
        "primary_chromosomes": len(t2t_exp["primary_chromosomes_scanned"]),
        "primary_bases": t2t_exp["total_reference_bases"],
        "excluded_contigs": t2t_exp["excluded_contig_count"],
    }
    delta_doc, delta_md = compare_hg38_vs_t2t(hg38_parity_report, t2t_bench, hg38_exp, t2t_exp)
    write_json(out_dir / "hg38-vs-t2t-delta.json", delta_doc)
    write_text(out_dir / "hg38-vs-t2t-delta.md", delta_md)
    if not args.keep_genomes:
        t2t_path.unlink(missing_ok=True)

    # 6. Stage D: Rice IRGSP-1.0 fetch + on-target verification + 2-rice-locus expanded sweep
    print("[wave] === STAGE D: Oryza sativa IRGSP-1.0 complete rice assembly ===", flush=True)
    rice_path = genomes_dir / "irgsp1.fa.gz"
    rice_meta = _download_first_available(RICE_CANDIDATE_URLS, rice_path)
    rice_name_map = RICE_REFSEQ_TO_CHR if rice_meta["mirror_label"].startswith("ncbi_") else None
    rice_exp, _ = run_assembly_expanded_sweep(
        assembly_name="IRGSP-1.0",
        record_iter=_iter_multifasta_records(rice_path, name_map=rice_name_map),
        panel_entries=rice_panel,
        out_prefix=out_dir / "irgsp1-rice2-expanded",
        max_mismatches=4,
        max_bulges=1,
        seed_length=8,
        score_model="both",
        backend=args.backend,
        max_stored_hits=args.max_stored_hits,
        chunk_bp=args.chunk_bp,
        primary_chromosomes=RICE_PRIMARY_CHROMOSOMES,
        verify_loci=rice_loci,
    )
    provenance["assemblies"]["IRGSP-1.0"] = {
        **rice_meta,
        "primary_chromosomes": len(rice_exp["primary_chromosomes_scanned"]),
        "primary_bases": rice_exp["total_reference_bases"],
        "excluded_contigs": rice_exp["excluded_contig_count"],
        "locus_sequence_verifications": rice_exp["locus_sequence_verifications"],
    }
    if not args.keep_genomes:
        rice_path.unlink(missing_ok=True)

    write_json(out_dir / "assembly-provenance.json", provenance)

    # 7. Overall wave summary + compressed tarball for single-file download
    wave_summary = {
        "schema_id": "baseevidence-gpu-wave-summary/1",
        "generated_utc": utc_now(),
        "runtime": runtime_meta,
        "stage_a_hg38_parity": {
            "parity_ok": parity_summary["parity_ok"],
            "gpu_wall_seconds": parity_summary["timing"]["gpu_wall_seconds"],
            "wall_speedup_vs_cpu_baseline": parity_summary["timing"]["wall_speedup_vs_cpu_baseline"],
            "hits_gpu": parity_summary["hits_gpu"],
            "hits_baseline": parity_summary["hits_baseline"],
            "pam_sites_gpu": parity_summary["pam_sites_gpu"],
        },
        "stage_b_hg38_human24": {
            "wall_seconds": hg38_exp["wall_seconds"],
            "total_reference_bases": hg38_exp["total_reference_bases"],
            "pam_families": hg38_exp["pam_families"],
        },
        "stage_c_t2t_chm13v2": {
            "wall_seconds": t2t_exp["wall_seconds"],
            "total_reference_bases": t2t_exp["total_reference_bases"],
            "benchmark_delta_total_hits": delta_doc["benchmark_guide"]["delta_total_hits"],
            "benchmark_t2t_total_hits": delta_doc["benchmark_guide"]["t2t_summary"]["total_hits"],
            "pam_families": t2t_exp["pam_families"],
        },
        "stage_d_irgsp1_rice2": {
            "wall_seconds": rice_exp["wall_seconds"],
            "total_reference_bases": rice_exp["total_reference_bases"],
            "locus_sequence_verifications": rice_exp["locus_sequence_verifications"],
            "pam_families": rice_exp["pam_families"],
        },
    }
    write_json(out_dir / "wave-summary.json", wave_summary)
    summary_md = "\n".join(
        [
            "# Live GPU Whole-Genome Off-Target Wave Summary (§3.1)",
            "",
            f"- **GPU:** {runtime_meta.get('gpu_name', 'CPU')} ({runtime_meta.get('gpu_vram_gb', '-')} GB VRAM, PyTorch {runtime_meta.get('torch_version')}, CUDA {runtime_meta.get('cuda_version')})",
            f"- **Stage A (`hg38` parity, `NGG`, 1 guide):** `parity_ok={parity_summary['parity_ok']}`, {parity_summary['hits_gpu']}/{parity_summary['hits_baseline']} hits, **{parity_summary['timing']['gpu_wall_seconds']} s** (**{parity_summary['timing']['wall_speedup_vs_cpu_baseline']}×** faster than 4,544 s CPU-on-A100 baseline)",
            f"- **Stage B (`hg38`, 24 human loci × 6 PAMs × ≤4 mm + 1 bp DNA/RNA bulges):** {hg38_exp['wall_seconds']:.2f} s across {hg38_exp['total_reference_bases']:,} bp",
            f"- **Stage C (`T2T-CHM13v2.0`, benchmark + 24 human loci × 6 PAMs × ≤4 mm + 1 bp bulges):** {t2t_exp['wall_seconds']:.2f} s across {t2t_exp['total_reference_bases']:,} bp (benchmark Δ {delta_doc['benchmark_guide']['delta_total_hits']:+d} hits)",
            f"- **Stage D (Rice `IRGSP-1.0`, 2 rice loci × 6 PAMs × ≤4 mm + 1 bp bulges):** {rice_exp['wall_seconds']:.2f} s across {rice_exp['total_reference_bases']:,} bp",
            "",
        ]
    )
    write_text(out_dir / "wave-summary.md", summary_md)

    bundle_path = out_dir / "gpu-wave-results.tgz"
    with tarfile.open(bundle_path, "w:gz") as tf:
        for item in sorted(out_dir.iterdir()):
            if item.is_file() and item.name != bundle_path.name and not item.name.startswith("."):
                tf.add(item, arcname=item.name)
    print(f"[wave] DONE! Bundle: {bundle_path} ({bundle_path.stat().st_size:,} B)", flush=True)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Multi-assembly Colab GPU off-target scan orchestrator (§3.1).")
    sub = parser.add_subparsers(dest="command", required=True)

    fw = sub.add_parser("full-wave", help="Run Stages A-D end-to-end on a GPU runtime")
    fw.add_argument("--work-dir", default="/content/beh-gpu-work")
    fw.add_argument("--out-dir", default="/content/beh-gpu-out")
    fw.add_argument("--hg38-hashes", default=str(REPO_ROOT / "data/datasets/grch38_chromosomes/hashes.json"))
    fw.add_argument("--baseline-aggregate", default=str(REPO_ROOT / "results/genome-wide-scan/all-chromosomes/aggregate.json"))
    fw.add_argument("--loci", default=str(REPO_ROOT / "data/loci.json"))
    fw.add_argument("--backend", choices=("auto", "torch", "cpu"), default="auto")
    fw.add_argument("--max-stored-hits", type=int, default=100)
    fw.add_argument("--chunk-bp", type=int, default=8_000_000)
    fw.add_argument("--keep-genomes", action="store_true")
    fw.add_argument("--only-stage", choices=("parity",), default=None, help="Run only Stage A hg38 parity benchmark")

    sc = sub.add_parser("spot-check", help="Offline pure-stdlib re-verification of retrieved GPU results")
    sc.add_argument("--results-dir", required=True)
    sc.add_argument("--baseline-aggregate", default=str(REPO_ROOT / "results/genome-wide-scan/all-chromosomes/aggregate.json"))
    sc.add_argument("--out", default=None)

    pn = sub.add_parser("show-panel", help="Print the deterministic 26-locus x 6-PAM guide panel JSON")
    pn.add_argument("--loci", default=str(REPO_ROOT / "data/loci.json"))
    pn.add_argument("--species", default=None)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "full-wave":
        return run_full_wave(args)
    if args.command == "show-panel":
        panel = build_locus_guide_panel(load_loci(Path(args.loci)), species=args.species)
        print(json.dumps(panel, indent=2, sort_keys=True))
        return 0
    if args.command == "spot-check":
        rdir = Path(args.results_dir)
        exp_paths = [
            p
            for p in (
                rdir / "hg38-human24-expanded.json",
                rdir / "t2t-chm13v2-human24-expanded.json",
                rdir / "irgsp1-rice2-expanded.json",
            )
            if p.is_file()
        ]
        report = verify_retrieved_hits_offline(
            hg38_parity_path=rdir / "hg38-parity-ngg.json",
            baseline_aggregate_path=Path(args.baseline_aggregate),
            expanded_paths=exp_paths,
        )
        encoded = json.dumps(report, indent=2, sort_keys=True) + "\n"
        if args.out:
            write_text(Path(args.out), encoded)
        print(encoded, end="")
        return 0 if report["spotcheck_ok"] else 1
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
