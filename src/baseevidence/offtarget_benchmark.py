"""Empirical calibration of MIT (Hsu 2013) vs. CFD (Doench 2016) on pinned GUIDE-seq datasets.

Pure Python 3.11+ standard library. Validates the local SHA-256 dataset receipts
before scoring every site with ``baseevidence.offtarget_scanner`` so the numbers
reflect the exact production MIT and CFD formulas used across the CLI, genome
scanner, and browser explorer.

Two complementary peer-reviewed wild-type SpCas9 GUIDE-seq tables are evaluated:
1. Tsai et al. (2015, Nat Biotechnol 33:187-197, Supplementary Table 2) —
   detected cellular cleavage sites with measured GUIDE-seq read counts across
   10 canonical 20-nt guides (plus 3 truncated guides explicitly separated).
2. Kleinstiver et al. (2015, Nature 523:481-485, 5-gRNA genome-wide candidate
   table) — active GUIDE-seq cleavage sites vs. unedited genomic candidate sites
   (1-6 mismatches), enabling ROC-AUC and PR-AUC (average precision) calibration.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
import os
import statistics
import tempfile
from pathlib import Path
from typing import Any

from baseevidence.audit import parse_json
from baseevidence.datasets import validate_dataset_receipt
from baseevidence.offtarget_scanner import compute_cfd_score, compute_mit_score

SCHEMA_ID = "baseevidence-offtarget-calibration/1"
TSAI_DEFAULT_RAW = Path("data/datasets/guideseq_tsai2015/raw/nbt.3117-S2.txt")
TSAI_DEFAULT_RECEIPT = Path("data/datasets/guideseq_tsai2015/receipt-guideseq-tsai2015.json")
KLEINSTIVER_DEFAULT_RAW = Path("data/datasets/guideseq_kleinstiver2015/raw/Kleinstiver_5gRNA_wholeDataset.csv")
KLEINSTIVER_DEFAULT_RECEIPT = Path("data/datasets/guideseq_kleinstiver2015/receipt-guideseq-kleinstiver2015.json")
SEED_START_1BASED = 13  # PAM-proximal 8 nt of a 20-nt spacer (positions 13..20)
VALID_BASES = frozenset("ACGT")
HIGH_ACTIVITY_READ_FRACTION = 0.01

LIMITS = [
    "GUIDE-seq measures wild-type SpCas9 double-strand DNA cleavage in immortalized human cell lines (U2OS/HEK293), not base-editor deamination, Cas-independent DNA/RNA off-targets, or primary-tissue editing.",
    "Only canonical 20-nt substitution alignments (23-nt protospacer + 3-nt PAM, A/C/G/T) are scored; truncated sgRNAs and DNA/RNA bulge off-targets are excluded from 20-nt MIT/CFD scoring and counted explicitly.",
    "Tsai et al. (2015) Supplementary Table 2 contains detected cleavage sites only (no unedited genomic negatives), so it calibrates quantitative read-count ranking and high-vs-low activity separation rather than genome-wide false-positive rate.",
    "Kleinstiver et al. (2015) covers 5 wild-type SpCas9 guides (54 active sites among 95,829 genomic candidates, where 6-mismatch candidates are predominantly NGG); pooled 1-6 mm ROC-AUC is sensitive to candidate-pool composition, so mismatch-stratified and NGG-only metrics are reported alongside pooled numbers.",
    "CFD scores apply Doench et al. (2016) wild-type SpCas9 PAM weights (pam_pattern='NGG'). Zero entries in Doench's empirical lookup table can assign CFD=0.0 to rare validated off-targets; those zero-collapse cases are audited explicitly.",
]


def _file_sha256(path: Path) -> str:
    with open(path, "rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _round_or_none(value: float | None, digits: int = 4) -> float | None:
    if value is None or not math.isfinite(value):
        return None
    return round(float(value), digits)


def roc_auc(positives: list[float], negatives: list[float]) -> float | None:
    """Exact tie-aware Mann-Whitney ROC-AUC in O((N1+N0) log(N1+N0))."""
    n1, n0 = len(positives), len(negatives)
    if n1 == 0 or n0 == 0:
        return None
    items = [(float(v), 1) for v in positives] + [(float(v), 0) for v in negatives]
    items.sort(key=lambda pair: pair[0])
    rank_sum = 0.0
    i = 0
    total = len(items)
    while i < total:
        j = i
        val = items[i][0]
        pos_in_tie = 0
        while j < total and items[j][0] == val:
            pos_in_tie += items[j][1]
            j += 1
        if pos_in_tie:
            avg_rank = 0.5 * (i + 1 + j)
            rank_sum += pos_in_tie * avg_rank
        i = j
    return (rank_sum - n1 * (n1 + 1) / 2.0) / (n1 * n0)


def average_precision(positives: list[float], negatives: list[float]) -> float | None:
    """Tie-aware average precision (step-function PR-AUC) in O((N1+N0) log(N1+N0))."""
    n1, n0 = len(positives), len(negatives)
    if n1 == 0 or n0 == 0:
        return None
    items = [(float(v), 1) for v in positives] + [(float(v), 0) for v in negatives]
    items.sort(key=lambda pair: -pair[0])
    tp = 0
    seen = 0
    area = 0.0
    i = 0
    total = len(items)
    while i < total:
        j = i
        val = items[i][0]
        group_pos = 0
        while j < total and items[j][0] == val:
            group_pos += items[j][1]
            j += 1
        tp += group_pos
        seen += j - i
        if group_pos:
            area += (group_pos / n1) * (tp / seen)
        i = j
    return area


def spearman_rho(xs: list[float], ys: list[float]) -> float | None:
    """Exact tie-averaged Spearman rank correlation coefficient."""
    n = len(xs)
    if n < 3 or n != len(ys):
        return None

    def _ranks(values: list[float]) -> list[float]:
        order = sorted(range(n), key=lambda idx: values[idx])
        ranks = [0.0] * n
        i = 0
        while i < n:
            j = i
            val = values[order[i]]
            while j < n and values[order[j]] == val:
                j += 1
            avg_rank = 0.5 * (i + 1 + j)
            for k in range(i, j):
                ranks[order[k]] = avg_rank
            i = j
        return ranks

    rx = _ranks(xs)
    ry = _ranks(ys)
    mean_x = sum(rx) / n
    mean_y = sum(ry) / n
    num = sum((a - mean_x) * (b - mean_y) for a, b in zip(rx, ry))
    den_x = math.sqrt(sum((a - mean_x) ** 2 for a in rx))
    den_y = math.sqrt(sum((b - mean_y) ** 2 for b in ry))
    if den_x == 0.0 or den_y == 0.0:
        return None
    return num / (den_x * den_y)


def _display_path(path: Path | None, repo_root: Path | None = None) -> str | None:
    if path is None:
        return None
    if repo_root is not None:
        try:
            return path.resolve().relative_to(repo_root.resolve()).as_posix()
        except ValueError:
            pass
    return path.as_posix()


def default_paths(repo_root: Path | None = None) -> dict[str, Path]:
    root = repo_root or Path(__file__).resolve().parents[2]
    return {
        "tsai_raw": root / TSAI_DEFAULT_RAW,
        "tsai_receipt": root / TSAI_DEFAULT_RECEIPT,
        "kleinstiver_raw": root / KLEINSTIVER_DEFAULT_RAW,
        "kleinstiver_receipt": root / KLEINSTIVER_DEFAULT_RECEIPT,
        "out_dir": root / "results" / "offtarget-calibration",
    }


def _validate_input_receipt(
    raw_path: Path,
    receipt_path: Path | None,
    *,
    allow_unverified: bool,
    label: str,
    repo_root: Path | None = None,
) -> dict[str, Any]:
    if not raw_path.is_file():
        raise ValueError(f"{label}: raw dataset file not found: {raw_path}")
    raw_sha = _file_sha256(raw_path)
    info: dict[str, Any] = {
        "raw_path": _display_path(raw_path, repo_root),
        "raw_sha256": raw_sha,
        "receipt_path": _display_path(receipt_path, repo_root),
        "receipt_sha256": None,
        "receipt_verified": False,
        "source_url": None,
        "retrieved_utc": None,
    }
    if receipt_path is not None and receipt_path.is_file():
        receipt_bytes = receipt_path.read_bytes()
        receipt = parse_json(receipt_bytes)
        raw_rel = receipt.get("raw_path") if isinstance(receipt, dict) else None
        expected_raw = (receipt_path.parent / raw_rel).resolve() if isinstance(raw_rel, str) else None
        if expected_raw is None or expected_raw != raw_path.resolve():
            raise ValueError(
                f"{label}: raw file {raw_path} does not match receipt raw_path {expected_raw}"
            )
        validate_dataset_receipt(
            receipt,
            receipt_path.name,
            receipt_path.parent,
            _precomputed_raw_sha256=raw_sha,
        )
        info["receipt_sha256"] = hashlib.sha256(receipt_bytes).hexdigest()
        info["receipt_verified"] = True
        info["source_url"] = receipt.get("source_url")
        info["retrieved_utc"] = receipt.get("retrieved_utc")
    elif not allow_unverified:
        raise ValueError(
            f"{label}: dataset receipt missing at {receipt_path}; pass --allow-unverified to run unverified"
        )
    return info


def _score_pair(protospacer: str, offtarget_proto: str, pam: str) -> tuple[float, float, int, int]:
    mm_positions = [i + 1 for i, (a, b) in enumerate(zip(protospacer, offtarget_proto)) if a != b]
    seed_mm = sum(1 for pos in mm_positions if pos >= SEED_START_1BASED)
    mit = compute_mit_score(mm_positions, len(protospacer))
    cfd = compute_cfd_score(protospacer, offtarget_proto, pam, pam_pattern="NGG")
    return mit, cfd, len(mm_positions), seed_mm


def _is_canonical_ngg(pam: str) -> bool:
    return len(pam) == 3 and pam[1:] == "GG"


def _summarize_tsai_subset(records: list[dict[str, Any]]) -> dict[str, Any]:
    if not records:
        return {
            "n_sites": 0,
            "mit_mean": None,
            "cfd_mean": None,
            "reads_median": None,
            "mit_spearman_reads": None,
            "cfd_spearman_reads": None,
            "mit_spearman_read_fraction": None,
            "cfd_spearman_read_fraction": None,
            "high_activity_ge_1pct_n": 0,
            "mit_high_activity_roc_auc": None,
            "cfd_high_activity_roc_auc": None,
        }
    mits = [r["mit_score"] for r in records]
    cfds = [r["cfd_score"] for r in records]
    reads = [float(r["reads"]) for r in records]
    fracs = [r["read_fraction"] for r in records]
    hi_mit = [r["mit_score"] for r in records if r["read_fraction"] >= HIGH_ACTIVITY_READ_FRACTION]
    lo_mit = [r["mit_score"] for r in records if r["read_fraction"] < HIGH_ACTIVITY_READ_FRACTION]
    hi_cfd = [r["cfd_score"] for r in records if r["read_fraction"] >= HIGH_ACTIVITY_READ_FRACTION]
    lo_cfd = [r["cfd_score"] for r in records if r["read_fraction"] < HIGH_ACTIVITY_READ_FRACTION]
    return {
        "n_sites": len(records),
        "mit_mean": _round_or_none(statistics.mean(mits), 4),
        "cfd_mean": _round_or_none(statistics.mean(cfds), 4),
        "reads_median": _round_or_none(statistics.median(reads), 2),
        "mit_spearman_reads": _round_or_none(spearman_rho(mits, reads), 4),
        "cfd_spearman_reads": _round_or_none(spearman_rho(cfds, reads), 4),
        "mit_spearman_read_fraction": _round_or_none(spearman_rho(mits, fracs), 4),
        "cfd_spearman_read_fraction": _round_or_none(spearman_rho(cfds, fracs), 4),
        "high_activity_ge_1pct_n": len(hi_mit),
        "mit_high_activity_roc_auc": _round_or_none(roc_auc(hi_mit, lo_mit), 4),
        "cfd_high_activity_roc_auc": _round_or_none(roc_auc(hi_cfd, lo_cfd), 4),
    }


def evaluate_tsai2015(raw_path: Path) -> dict[str, Any]:
    """Evaluate MIT vs. CFD against Tsai et al. (2015) GUIDE-seq Supplementary Table 2."""
    total_rows = 0
    excluded_truncated = 0
    excluded_invalid = 0
    raw_records: list[dict[str, Any]] = []
    guide_read_totals: dict[str, int] = {}

    with open(raw_path, encoding="utf-8", errors="replace", newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        for row in reader:
            total_rows += 1
            target = (row.get("Target_Sequence") or "").strip().upper()
            offtarget = (row.get("Offtarget_Sequence") or "").strip().upper()
            guide_name = (row.get("Targetsite") or "").strip()
            reads_str = (row.get("GUIDE-Seq Reads") or "").strip()
            if len(target) != 23 or len(offtarget) != 23:
                excluded_truncated += 1
                continue
            proto, ot_proto, pam = target[:20], offtarget[:20], offtarget[20:23]
            if (
                any(ch not in VALID_BASES for ch in proto)
                or any(ch not in VALID_BASES for ch in ot_proto)
                or any(ch not in VALID_BASES for ch in pam)
            ):
                excluded_invalid += 1
                continue
            try:
                reads = int(reads_str)
            except ValueError:
                excluded_invalid += 1
                continue
            mit, cfd, total_mm, seed_mm = _score_pair(proto, ot_proto, pam)
            guide_read_totals[guide_name] = guide_read_totals.get(guide_name, 0) + reads
            raw_records.append(
                {
                    "guide": guide_name,
                    "cells": (row.get("Cells") or "").strip(),
                    "protospacer": proto,
                    "offtarget_protospacer": ot_proto,
                    "pam": pam,
                    "is_ngg": _is_canonical_ngg(pam),
                    "reads": reads,
                    "total_mismatches": total_mm,
                    "seed_mismatches": seed_mm,
                    "mit_score": mit,
                    "cfd_score": cfd,
                }
            )

    for rec in raw_records:
        total_for_guide = guide_read_totals.get(rec["guide"], 0)
        rec["read_fraction"] = (rec["reads"] / total_for_guide) if total_for_guide > 0 else 0.0

    offtargets = [r for r in raw_records if r["total_mismatches"] > 0]
    by_pam = {
        "NGG": _summarize_tsai_subset([r for r in offtargets if r["is_ngg"]]),
        "non_NGG": _summarize_tsai_subset([r for r in offtargets if not r["is_ngg"]]),
    }
    by_seed = {
        "seed_intact_0mm": _summarize_tsai_subset([r for r in offtargets if r["seed_mismatches"] == 0]),
        "seed_disrupted_ge1mm": _summarize_tsai_subset([r for r in offtargets if r["seed_mismatches"] >= 1]),
    }
    by_mismatches = {}
    for mm in sorted({r["total_mismatches"] for r in raw_records}):
        by_mismatches[str(mm)] = _summarize_tsai_subset([r for r in raw_records if r["total_mismatches"] == mm])

    by_guide = {}
    for guide in sorted({r["guide"] for r in raw_records}):
        g_all = [r for r in raw_records if r["guide"] == guide]
        g_ot = [r for r in g_all if r["total_mismatches"] > 0]
        by_guide[guide] = {
            "cells": sorted({r["cells"] for r in g_all if r["cells"]}),
            "n_sites": len(g_all),
            "n_offtargets": len(g_ot),
            "total_reads": guide_read_totals[guide],
            "mit_spearman_reads_all": _round_or_none(
                spearman_rho([r["mit_score"] for r in g_all], [float(r["reads"]) for r in g_all]), 4
            ),
            "cfd_spearman_reads_all": _round_or_none(
                spearman_rho([r["cfd_score"] for r in g_all], [float(r["reads"]) for r in g_all]), 4
            ),
            "mit_spearman_reads_offtarget": _round_or_none(
                spearman_rho([r["mit_score"] for r in g_ot], [float(r["reads"]) for r in g_ot]), 4
            ),
            "cfd_spearman_reads_offtarget": _round_or_none(
                spearman_rho([r["cfd_score"] for r in g_ot], [float(r["reads"]) for r in g_ot]), 4
            ),
        }

    zero_cfd_offtargets = [
        {
            "guide": r["guide"],
            "offtarget_sequence": r["offtarget_protospacer"] + r["pam"],
            "pam": r["pam"],
            "total_mismatches": r["total_mismatches"],
            "reads": r["reads"],
            "mit_score": r["mit_score"],
            "cfd_score": r["cfd_score"],
        }
        for r in offtargets
        if r["cfd_score"] == 0.0
    ]

    return {
        "citation": "Tsai et al. (2015) Nat Biotechnol 33:187-197 (PMID 25513782), Supplementary Table 2",
        "assay": "GUIDE-seq (cellular DSB capture, U2OS and HEK293, detected cleavage sites only)",
        "total_rows": total_rows,
        "scored_canonical_20nt_sites": len(raw_records),
        "scored_offtarget_sites": len(offtargets),
        "excluded_truncated_sgrna_rows": excluded_truncated,
        "excluded_invalid_rows": excluded_invalid,
        "guide_count": len(by_guide),
        "all_canonical_sites": _summarize_tsai_subset(raw_records),
        "offtarget_only": _summarize_tsai_subset(offtargets),
        "offtarget_by_pam_class": by_pam,
        "offtarget_by_seed_status": by_seed,
        "by_mismatch_count": by_mismatches,
        "by_guide": by_guide,
        "cfd_zero_collapse_offtarget_count": len(zero_cfd_offtargets),
        "cfd_zero_collapse_examples": zero_cfd_offtargets[:10],
    }


def _classification_metrics(
    pos_mit: list[float],
    neg_mit: list[float],
    pos_cfd: list[float],
    neg_cfd: list[float],
) -> dict[str, Any]:
    return {
        "n_active": len(pos_mit),
        "n_inactive": len(neg_mit),
        "mit_roc_auc": _round_or_none(roc_auc(pos_mit, neg_mit), 4),
        "cfd_roc_auc": _round_or_none(roc_auc(pos_cfd, neg_cfd), 4),
        "mit_pr_auc": _round_or_none(average_precision(pos_mit, neg_mit), 4),
        "cfd_pr_auc": _round_or_none(average_precision(pos_cfd, neg_cfd), 4),
    }


def _operating_points(
    pos_scores: list[float],
    neg_scores: list[float],
    thresholds: tuple[float, ...],
) -> list[dict[str, Any]]:
    n_pos = len(pos_scores)
    n_neg = len(neg_scores)
    points: list[dict[str, Any]] = []
    for threshold in thresholds:
        tp = sum(1 for v in pos_scores if v >= threshold)
        fp = sum(1 for v in neg_scores if v >= threshold)
        recall = (tp / n_pos) if n_pos else None
        precision = (tp / (tp + fp)) if (tp + fp) else None
        fpr = (fp / n_neg) if n_neg else None
        points.append(
            {
                "threshold": threshold,
                "tp": tp,
                "fp": fp,
                "recall": _round_or_none(recall, 4),
                "precision": _round_or_none(precision, 4),
                "false_positive_rate": _round_or_none(fpr, 6),
            }
        )
    return points


def evaluate_kleinstiver2015(raw_path: Path) -> dict[str, Any]:
    """Evaluate MIT vs. CFD active-vs-inactive discrimination on Kleinstiver et al. (2015) GUIDE-seq."""
    total_rows = 0
    excluded_invalid = 0
    # Compact tuples: (guide_proto, mit, cfd, label, reads, total_mm, seed_mm, is_ngg, ot_seq)
    records: list[tuple[str, float, float, int, int, int, int, bool, str]] = []

    with open(raw_path, encoding="utf-8", errors="replace", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            total_rows += 1
            sg = (row.get("sgRNA_seq") or "").strip().upper()
            ot = (row.get("off_seq") or "").strip().upper()
            if len(sg) != 23 or len(ot) != 23:
                excluded_invalid += 1
                continue
            proto, ot_proto, pam = sg[:20], ot[:20], ot[20:23]
            if (
                any(ch not in VALID_BASES for ch in proto)
                or any(ch not in VALID_BASES for ch in ot_proto)
                or any(ch not in VALID_BASES for ch in pam)
            ):
                excluded_invalid += 1
                continue
            try:
                label = int(row.get("label", "0"))
                reads = int(float(row.get("Read", "0")))
            except ValueError:
                excluded_invalid += 1
                continue
            mit, cfd, total_mm, seed_mm = _score_pair(proto, ot_proto, pam)
            records.append(
                (proto, mit, cfd, 1 if label > 0 else 0, reads, total_mm, seed_mm, _is_canonical_ngg(pam), ot)
            )

    def _subset_metrics(predicate) -> dict[str, Any]:
        pm: list[float] = []
        nm: list[float] = []
        pc: list[float] = []
        nc: list[float] = []
        for rec in records:
            if not predicate(rec):
                continue
            if rec[3] == 1:
                pm.append(rec[1])
                pc.append(rec[2])
            else:
                nm.append(rec[1])
                nc.append(rec[2])
        return _classification_metrics(pm, nm, pc, nc)

    strata = {
        "all_sites_0_to_6mm_all_pams": _subset_metrics(lambda r: True),
        "all_sites_0_to_6mm_ngg_only": _subset_metrics(lambda r: r[7]),
        "offtarget_1_to_4mm_all_pams": _subset_metrics(lambda r: 1 <= r[5] <= 4),
        "offtarget_1_to_4mm_ngg_only": _subset_metrics(lambda r: 1 <= r[5] <= 4 and r[7]),
        "offtarget_1_to_5mm_all_pams": _subset_metrics(lambda r: 1 <= r[5] <= 5),
        "offtarget_1_to_5mm_ngg_only": _subset_metrics(lambda r: 1 <= r[5] <= 5 and r[7]),
        "offtarget_1_to_6mm_all_pams": _subset_metrics(lambda r: r[5] >= 1),
        "offtarget_1_to_6mm_ngg_only": _subset_metrics(lambda r: r[5] >= 1 and r[7]),
    }

    by_mismatches: dict[str, Any] = {}
    for mm in sorted({r[5] for r in records}):
        by_mismatches[str(mm)] = {
            "all_pams": _subset_metrics(lambda r, m=mm: r[5] == m),
            "ngg_only": _subset_metrics(lambda r, m=mm: r[5] == m and r[7]),
        }

    by_seed = {
        "seed_intact_0mm": _subset_metrics(lambda r: r[5] >= 1 and r[6] == 0),
        "seed_disrupted_ge1mm": _subset_metrics(lambda r: r[5] >= 1 and r[6] >= 1),
    }

    guides = sorted({r[0] for r in records})
    by_guide = {
        guide: {
            "offtarget_1_to_4mm_all_pams": _subset_metrics(lambda r, g=guide: r[0] == g and 1 <= r[5] <= 4),
            "offtarget_1_to_6mm_all_pams": _subset_metrics(lambda r, g=guide: r[0] == g and r[5] >= 1),
        }
        for guide in guides
    }

    # Operating-point table on the standard 1..4 mm whole-genome scan window
    ot4_pos_mit = [r[1] for r in records if 1 <= r[5] <= 4 and r[3] == 1]
    ot4_neg_mit = [r[1] for r in records if 1 <= r[5] <= 4 and r[3] == 0]
    ot4_pos_cfd = [r[2] for r in records if 1 <= r[5] <= 4 and r[3] == 1]
    ot4_neg_cfd = [r[2] for r in records if 1 <= r[5] <= 4 and r[3] == 0]

    active_reads = [float(r[4]) for r in records if r[3] == 1 and r[5] >= 1]
    active_mits = [r[1] for r in records if r[3] == 1 and r[5] >= 1]
    active_cfds = [r[2] for r in records if r[3] == 1 and r[5] >= 1]

    zero_cfd_active = [
        {
            "guide_protospacer": r[0],
            "offtarget_sequence": r[8],
            "pam": r[8][-3:],
            "total_mismatches": r[5],
            "seed_mismatches": r[6],
            "reads": r[4],
            "mit_score": r[1],
            "cfd_score": r[2],
        }
        for r in records
        if r[3] == 1 and r[2] == 0.0
    ]

    return {
        "citation": "Kleinstiver et al. (2015) Nature 523:481-485 (PMID 26098369), 5-gRNA whole-genome GUIDE-seq candidate benchmark",
        "assay": "GUIDE-seq (active cellular off-targets vs. unedited genomic candidate sites up to 6 mismatches)",
        "total_rows": total_rows,
        "scored_sites": len(records),
        "excluded_invalid_rows": excluded_invalid,
        "guide_count": len(guides),
        "active_sites": sum(1 for r in records if r[3] == 1),
        "inactive_sites": sum(1 for r in records if r[3] == 0),
        "active_offtarget_spearman_reads": {
            "n_active_offtargets": len(active_reads),
            "mit_spearman_reads": _round_or_none(spearman_rho(active_mits, active_reads), 4),
            "cfd_spearman_reads": _round_or_none(spearman_rho(active_cfds, active_reads), 4),
        },
        "classification_strata": strata,
        "by_mismatch_count": by_mismatches,
        "offtarget_by_seed_status": by_seed,
        "by_guide": by_guide,
        "operating_points_1_to_4mm_all_pams": {
            "mit": _operating_points(ot4_pos_mit, ot4_neg_mit, (0.01, 0.02, 0.05, 0.1, 0.2, 0.5)),
            "cfd": _operating_points(ot4_pos_cfd, ot4_neg_cfd, (0.01, 0.02, 0.05, 0.1, 0.2, 0.5)),
        },
        "cfd_zero_collapse_active_count": len(zero_cfd_active),
        "cfd_zero_collapse_active_sites": zero_cfd_active,
    }


def run_offtarget_benchmark(
    *,
    tsai_raw: str | Path = TSAI_DEFAULT_RAW,
    tsai_receipt: str | Path | None = TSAI_DEFAULT_RECEIPT,
    kleinstiver_raw: str | Path = KLEINSTIVER_DEFAULT_RAW,
    kleinstiver_receipt: str | Path | None = KLEINSTIVER_DEFAULT_RECEIPT,
    allow_unverified: bool = False,
    repo_root: Path | None = None,
) -> dict[str, Any]:
    """Run deterministic empirical MIT vs. CFD calibration on both pinned GUIDE-seq datasets."""
    root = repo_root or Path(__file__).resolve().parents[2]
    tsai_path = Path(tsai_raw)
    tsai_rcpt = Path(tsai_receipt) if tsai_receipt is not None else None
    kl_path = Path(kleinstiver_raw)
    kl_rcpt = Path(kleinstiver_receipt) if kleinstiver_receipt is not None else None

    tsai_input = _validate_input_receipt(
        tsai_path, tsai_rcpt, allow_unverified=allow_unverified, label="guideseq_tsai2015", repo_root=root
    )
    kl_input = _validate_input_receipt(
        kl_path, kl_rcpt, allow_unverified=allow_unverified, label="guideseq_kleinstiver2015", repo_root=root
    )

    tsai_res = evaluate_tsai2015(tsai_path)
    kl_res = evaluate_kleinstiver2015(kl_path)

    st4_all = kl_res["classification_strata"]["offtarget_1_to_4mm_all_pams"]
    st4_ngg = kl_res["classification_strata"]["offtarget_1_to_4mm_ngg_only"]
    st6_all = kl_res["classification_strata"]["offtarget_1_to_6mm_all_pams"]
    tsai_ot = tsai_res["offtarget_only"]

    takeaways = [
        (
            f"Within the standard 1-4 mismatch genome-scan window across all PAMs "
            f"({st4_all['n_active']} active / {st4_all['n_inactive']} inactive sites in Kleinstiver 2015), "
            f"CFD substantially outperforms MIT (ROC-AUC {st4_all['cfd_roc_auc']} vs. {st4_all['mit_roc_auc']}; "
            f"PR-AUC {st4_all['cfd_pr_auc']} vs. {st4_all['mit_pr_auc']}), driven by wild-type SpCas9 PAM weighting."
        ),
        (
            f"When restricted strictly to canonical NGG PAMs within 1-4 mismatches "
            f"({st4_ngg['n_active']} active / {st4_ngg['n_inactive']} inactive), MIT's density penalty remains "
            f"competitive (ROC-AUC {st4_ngg['mit_roc_auc']} vs. CFD {st4_ngg['cfd_roc_auc']}; "
            f"PR-AUC {st4_ngg['mit_pr_auc']} vs. {st4_ngg['cfd_pr_auc']}), whereas CFD beats MIT inside fixed "
            f"4-mm and 5-mm NGG tiers and across all 1-5 mm all-PAM tiers."
        ),
        (
            f"Across all 1-6 mismatches ({st6_all['n_active']} active / {st6_all['n_inactive']} inactive), "
            f"CFD achieves higher PR-AUC ({st6_all['cfd_pr_auc']} vs. {st6_all['mit_pr_auc']}), while MIT's "
            f"quadratic 1/m^2 penalty yields higher pooled ROC-AUC ({st6_all['mit_roc_auc']} vs. "
            f"{st6_all['cfd_roc_auc']}) because 6-mismatch NGG negatives make up over half the candidate pool."
        ),
        (
            f"On detected cellular off-targets in Tsai et al. (2015) (n={tsai_ot['n_sites']} canonical 20-nt "
            f"off-target sites across {tsai_res['guide_count']} guides), both scores correlate only moderately "
            f"with raw GUIDE-seq read counts (Spearman rho: MIT {tsai_ot['mit_spearman_reads']}, "
            f"CFD {tsai_ot['cfd_spearman_reads']}), confirming that neither score predicts absolute cellular "
            f"cleavage rate on its own and supporting dual MIT+CFD reporting (--score-model both)."
        ),
    ]

    return {
        "schema_id": SCHEMA_ID,
        "status": "empirical_offtarget_calibration_reported",
        "score_models": ["mit", "cfd"],
        "pam_model_assumed": "NGG (wild-type SpCas9)",
        "seed_definition": "PAM-proximal 8 nt (positions 13-20 of a 20-nt protospacer)",
        "inputs": {
            "guideseq_tsai2015": tsai_input,
            "guideseq_kleinstiver2015": kl_input,
        },
        "key_findings": takeaways,
        "datasets": {
            "guideseq_tsai2015": tsai_res,
            "guideseq_kleinstiver2015": kl_res,
        },
        "limits": list(LIMITS),
    }


def _fmt(val: Any, *, digits: int = 4) -> str:
    if val is None:
        return "n/a"
    if isinstance(val, float):
        return f"{val:.{digits}f}"
    return str(val)


def format_markdown(report: dict[str, Any]) -> str:
    """Render a deterministic Markdown calibration summary."""
    kl = report["datasets"]["guideseq_kleinstiver2015"]
    ts = report["datasets"]["guideseq_tsai2015"]
    lines = [
        "# Empirical Off-Target Calibration: MIT (Hsu 2013) vs. CFD (Doench 2016)",
        "",
        f"- **Schema:** `{report['schema_id']}`",
        f"- **Scoring models:** `{', '.join(report['score_models'])}` (`pam_pattern='NGG'`, seed positions 13-20)",
        f"- **Tsai 2015 receipt verified:** `{report['inputs']['guideseq_tsai2015']['receipt_verified']}` "
        f"(`raw_sha256={report['inputs']['guideseq_tsai2015']['raw_sha256'][:16]}...`)",
        f"- **Kleinstiver 2015 receipt verified:** `{report['inputs']['guideseq_kleinstiver2015']['receipt_verified']}` "
        f"(`raw_sha256={report['inputs']['guideseq_kleinstiver2015']['raw_sha256'][:16]}...`)",
        "",
        "## Key Takeaways",
        "",
    ]
    for finding in report["key_findings"]:
        lines.append(f"- {finding}")

    lines.extend(
        [
            "",
            "## 1. Active vs. Inactive Discrimination — Kleinstiver et al. (2015) GUIDE-seq",
            "",
            f"Source: {kl['citation']} ({kl['active_sites']} active / {kl['inactive_sites']} inactive across {kl['guide_count']} guides).",
            "",
            "| Stratum | Active | Inactive | MIT ROC-AUC | CFD ROC-AUC | MIT PR-AUC | CFD PR-AUC |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for key, row in kl["classification_strata"].items():
        lines.append(
            f"| `{key}` | {row['n_active']} | {row['n_inactive']} | "
            f"{_fmt(row['mit_roc_auc'])} | {_fmt(row['cfd_roc_auc'])} | "
            f"{_fmt(row['mit_pr_auc'])} | {_fmt(row['cfd_pr_auc'])} |"
        )

    lines.extend(
        [
            "",
            "### By Mismatch Count (Kleinstiver 2015)",
            "",
            "| Mismatches | Active (All) | Inactive (All) | MIT AUC (All) | CFD AUC (All) | MIT AUC (NGG) | CFD AUC (NGG) |",
            "| ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for mm, entry in kl["by_mismatch_count"].items():
        all_m, ngg_m = entry["all_pams"], entry["ngg_only"]
        lines.append(
            f"| {mm} | {all_m['n_active']} | {all_m['n_inactive']} | "
            f"{_fmt(all_m['mit_roc_auc'])} | {_fmt(all_m['cfd_roc_auc'])} | "
            f"{_fmt(ngg_m['mit_roc_auc'])} | {_fmt(ngg_m['cfd_roc_auc'])} |"
        )

    lines.extend(
        [
            "",
            "### Operating-Point Thresholds (`1-4 mm`, All PAMs, Kleinstiver 2015)",
            "",
            "| Threshold | MIT Recall | MIT Precision | MIT FPR | CFD Recall | CFD Precision | CFD FPR |",
            "| ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    mit_ops = kl["operating_points_1_to_4mm_all_pams"]["mit"]
    cfd_ops = kl["operating_points_1_to_4mm_all_pams"]["cfd"]
    for m_pt, c_pt in zip(mit_ops, cfd_ops):
        lines.append(
            f"| >= {m_pt['threshold']:.2f} | {_fmt(m_pt['recall'])} | {_fmt(m_pt['precision'])} | "
            f"{_fmt(m_pt['false_positive_rate'], digits=6)} | {_fmt(c_pt['recall'])} | {_fmt(c_pt['precision'])} | "
            f"{_fmt(c_pt['false_positive_rate'], digits=6)} |"
        )

    lines.extend(
        [
            "",
            f"CFD zero-collapse active sites (validated GUIDE-seq positives with `CFD == 0.0`): "
            f"**{kl['cfd_zero_collapse_active_count']}**.",
            "",
            "## 2. Quantitative Cellular Cleavage Ranking — Tsai et al. (2015) GUIDE-seq",
            "",
            f"Source: {ts['citation']} ({ts['scored_canonical_20nt_sites']} canonical 20-nt substitution sites across "
            f"{ts['guide_count']} guides; {ts['excluded_truncated_sgrna_rows']} truncated-sgRNA rows and "
            f"{ts['excluded_invalid_rows']} bulge/non-ACGT row(s) separated out of {ts['total_rows']} total rows).",
            "",
            "| Subset | Sites | MIT Spearman (Reads) | CFD Spearman (Reads) | MIT Spearman (Frac) | CFD Spearman (Frac) | High-Activity (>=1%) AUC (MIT / CFD) |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    ts_rows = [
        ("all_canonical_sites", ts["all_canonical_sites"]),
        ("offtarget_only", ts["offtarget_only"]),
        ("offtarget_NGG", ts["offtarget_by_pam_class"]["NGG"]),
        ("offtarget_non_NGG", ts["offtarget_by_pam_class"]["non_NGG"]),
        ("offtarget_seed_intact", ts["offtarget_by_seed_status"]["seed_intact_0mm"]),
        ("offtarget_seed_disrupted", ts["offtarget_by_seed_status"]["seed_disrupted_ge1mm"]),
    ]
    for label, row in ts_rows:
        lines.append(
            f"| `{label}` | {row['n_sites']} | {_fmt(row['mit_spearman_reads'])} | "
            f"{_fmt(row['cfd_spearman_reads'])} | {_fmt(row['mit_spearman_read_fraction'])} | "
            f"{_fmt(row['cfd_spearman_read_fraction'])} | "
            f"{_fmt(row['mit_high_activity_roc_auc'])} / {_fmt(row['cfd_high_activity_roc_auc'])} |"
        )

    lines.extend(
        [
            "",
            f"Tsai 2015 off-target sites with `CFD == 0.0` (e.g., non-canonical PAM or zero cell in Doench table): "
            f"**{ts['cfd_zero_collapse_offtarget_count']}**.",
            "",
            "## Methodological Limits",
            "",
        ]
    )
    for lim in report["limits"]:
        lines.append(f"- {lim}")
    lines.append("")
    return "\n".join(lines)


def _write_atomic(path: Path, data: bytes) -> None:
    fd, tmp_name = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
        os.chmod(tmp_name, 0o644)
        os.replace(tmp_name, path)
    except BaseException:
        Path(tmp_name).unlink(missing_ok=True)
        raise


def write_benchmark_outputs(report: dict[str, Any], out_dir: str | Path) -> tuple[Path, Path]:
    """Write deterministic report.json and report.md atomically into out_dir."""
    dest = Path(out_dir)
    dest.mkdir(parents=True, exist_ok=True)
    json_path = dest / "report.json"
    md_path = dest / "report.md"
    _write_atomic(json_path, (json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8"))
    _write_atomic(md_path, format_markdown(report).encode("utf-8"))
    return json_path, md_path
