#!/usr/bin/env python3
"""Optional bit-parallel GPU (PyTorch CUDA / A100 / H100) + pure-stdlib CPU off-target scanner.

Keeps `src/baseevidence/` pure Python standard library while offering:
- High-throughput FP16 Tensor-Core GEMM (CUDA) / FP32 GEMM (torch CPU) ungapped mismatch scanning
  with a bit-identical pure-stdlib 2-bit rolling-bitmask CPU fallback.
- Both 3'-PAM (SpCas9 NGG, SpG NGN, SpRY NRN/NYN, SaCas9 NNGRRT) and 5'-PAM (Cas12a TTTV)
  geometry, with honest PAM-proximal seed semantics and explicit MIT/CFD applicability markers.
- Mathematically lossless 4-quarter GEMM lower-bound prefiltering + exact O(L) prefix/suffix DP
  for 1 bp internal DNA and RNA bulges (`max_bulges=1`), verified against an exhaustive CPU oracle.
- Exact streaming whole-genome accumulators (totals, mismatch x bulge matrices, risk-tier counts,
  MIT/CFD specificity scores, per-chromosome histograms, and window 4-8 A/C counts) with optional
  bounded top-K + priority hit storage (`--max-stored-hits`) so relaxed-PAM/bulge whole-genome runs
  stay compact while never dropping any hit from aggregate statistics.

Every surviving 3'-PAM ungapped candidate site is scored through `baseevidence.offtarget_scanner.score_site`
so emitted hit records, MIT/CFD scores, risk tiers, and summaries are field-for-field identical to
`scan_offtargets` and `scan_indexed_reference`.
"""

from __future__ import annotations

import argparse
import heapq
import json
import sys
import time
from pathlib import Path
from typing import Any, Iterable

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC = REPO_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from baseevidence.offtarget_index import IndexFormatError, _iter_fasta_lines, _reverse_complement_iupac  # noqa: E402
from baseevidence.offtarget_scanner import (  # noqa: E402
    SCORE_MODELS,
    _classify_risk,
    _hit_sort_key,
    _is_wt_spcas9_cfd_pam,
    _summarize,
    _validate_scan_inputs,
    score_site,
)
from baseevidence.site_analysis import IUPAC_MAP  # noqa: E402

SCHEMA_ID = "baseevidence-offtarget-scan-bitparallel/1"
PAM_SIDES = ("3prime", "5prime")

# 2-bit base encoding: A=00, C=01, G=10, T=11; any non-ACGT IUPAC code sets ambig=1.
_LO_CHAR = {"A": 0, "C": 1, "G": 0, "T": 1}
_HI_CHAR = {"A": 0, "C": 0, "G": 1, "T": 1}
_CODE_CHAR = {"A": 0, "C": 1, "G": 2, "T": 3}

# Canonical risk-tier indices for fast GPU histogram accumulation of bulged / 5'-PAM hits.
_BULGE_TIERS = (
    "exact_match",
    "high_risk_seed_match",
    "moderate_risk",
    "low_risk_distal_mismatches",
    "low_risk_seed_disrupted",
)


def _encode_guide_bits(spacer: str) -> tuple[int, int]:
    """Pack a pure-ACGT guide protospacer into (lo_bits, hi_bits) with MSB at index 0."""
    lo = 0
    hi = 0
    for ch in spacer:
        lo = (lo << 1) | _LO_CHAR[ch]
        hi = (hi << 1) | _HI_CHAR[ch]
    return lo, hi


def _pam_allowed_sets(pam: str) -> tuple[frozenset[str], ...]:
    return tuple(frozenset(IUPAC_MAP[code]) for code in pam)


def _quarter_bounds(p_len: int) -> tuple[int, int, int, int, int]:
    """Partition [0, p_len) into 4 contiguous quarters for the lossless 1-bp bulge lower bound."""
    return (0, p_len // 4, p_len // 2, (3 * p_len) // 4, p_len)


def _is_seed_pos(pos_1based: int, p_len: int, seed_length: int, pam_side: str) -> bool:
    if pam_side == "5prime":
        return pos_1based <= seed_length
    return pos_1based >= p_len - seed_length + 1


def _bulge_risk_tier(bulge_type: str, total_mm: int, seed_mm: int) -> str:
    prefix = "bulge_dna_1bp" if bulge_type == "dna" else "bulge_rna_1bp"
    if total_mm == 0:
        return f"{prefix}_zero_mm"
    if seed_mm == 0 and total_mm <= 2:
        return f"{prefix}_high_risk_seed_match"
    if seed_mm <= 1 and total_mm <= 3:
        return f"{prefix}_moderate_risk"
    if seed_mm == 0:
        return f"{prefix}_low_risk_distal_mismatches"
    return f"{prefix}_low_risk_seed_disrupted"


def _bulge_window_4_8_flags(aligned_guide: str, aligned_target: str) -> tuple[bool, bool]:
    """Check whether aligned target bases spanning guide positions 4..8 contain A or C."""
    gp = 0
    has_a = False
    has_c = False
    for gch, tch in zip(aligned_guide, aligned_target):
        if gch != "-":
            gp += 1
            in_win = 4 <= gp <= 8
        else:
            # DNA bulge sitting strictly between guide positions 4..8 (after gp in 4..7)
            in_win = 4 <= gp <= 7
        if in_win and tch != "-":
            if tch == "A":
                has_a = True
            elif tch == "C":
                has_c = True
    return has_a, has_c


def _score_5prime_ungapped_site(
    spacer: str,
    site_sequence: str,
    *,
    pam_sequence: str,
    reference: str,
    strand: str,
    forward_span: list[int],
    pam_forward_span: list[int],
    seed_length: int,
    max_mismatches: int,
    score_model: str,
) -> dict[str, Any] | None:
    """Score one 5'-PAM (Cas12a) ungapped site with 5'-proximal seed semantics.

    Hsu MIT (2013) and Doench CFD (2016) are empirically parameterized for 3'-PAM SpCas9
    and are therefore left explicitly null for 5'-PAM Cas12a hits.
    """
    mismatch_positions = [i + 1 for i, (a, b) in enumerate(zip(spacer, site_sequence)) if a != b]
    total_mm = len(mismatch_positions)
    if total_mm > max_mismatches:
        return None
    seed_mm = sum(1 for pos in mismatch_positions if pos <= seed_length)
    distal_mm = total_mm - seed_mm
    alignment = "".join("." if a == b else b for a, b in zip(spacer, site_sequence))
    win_slice = site_sequence[3:8]
    hit: dict[str, Any] = {
        "reference": reference,
        "strand": strand,
        "site_sequence": site_sequence,
        "alignment_vs_spacer": alignment,
        "pam": pam_sequence,
        "pam_side": "5prime",
        "forward_span": forward_span,
        "pam_forward_span": pam_forward_span,
        "total_mismatches": total_mm,
        "seed_mismatches": seed_mm,
        "distal_mismatches": distal_mm,
        "mismatch_positions": mismatch_positions,
        "mit_score": None,
        "score_model_applicability": "spcas9_mit_cfd_inapplicable_for_5prime_pam_cas12a",
        "window_4_8_has_a": "A" in win_slice,
        "window_4_8_has_c": "C" in win_slice,
        "risk_tier": _classify_risk(total_mm, seed_mm),
    }
    if score_model in ("cfd", "both"):
        hit["cfd_score"] = None
    return hit


def _build_bulge_hit(
    spacer: str,
    window_seq: str,
    *,
    bulge_type: str,
    bulge_idx: int,
    pam_sequence: str,
    pam_side: str,
    reference: str,
    strand: str,
    forward_span: list[int],
    pam_forward_span: list[int],
    seed_length: int,
    score_model: str,
) -> dict[str, Any]:
    """Construct a complete, auditable 1 bp DNA- or RNA-bulge hit record."""
    p_len = len(spacer)
    if bulge_type == "dna":
        d = bulge_idx
        aligned_guide = spacer[:d] + "-" + spacer[d:]
        aligned_target = window_seq
        mismatch_positions: list[int] = []
        for i in range(p_len):
            s_ch = window_seq[i] if i < d else window_seq[i + 1]
            if spacer[i] != s_ch:
                mismatch_positions.append(i + 1)
        bulge_pos_1based = d
    else:
        r = bulge_idx
        aligned_guide = spacer
        aligned_target = window_seq[:r] + "-" + window_seq[r:]
        mismatch_positions = []
        for i in range(p_len):
            if i == r:
                continue
            s_ch = window_seq[i] if i < r else window_seq[i - 1]
            if spacer[i] != s_ch:
                mismatch_positions.append(i + 1)
        bulge_pos_1based = r + 1

    total_mm = len(mismatch_positions)
    seed_mm = sum(1 for pos in mismatch_positions if _is_seed_pos(pos, p_len, seed_length, pam_side))
    distal_mm = total_mm - seed_mm
    alignment_vs_spacer = "".join(
        "+" if gch == "-" else ("-" if tch == "-" else ("." if gch == tch else tch))
        for gch, tch in zip(aligned_guide, aligned_target)
    )
    has_a, has_c = _bulge_window_4_8_flags(aligned_guide, aligned_target)
    hit: dict[str, Any] = {
        "reference": reference,
        "strand": strand,
        "site_sequence": window_seq,
        "aligned_guide": aligned_guide,
        "aligned_target": aligned_target,
        "alignment_vs_spacer": alignment_vs_spacer,
        "bulge_type": bulge_type,
        "bulge_size": 1,
        "bulge_position_1based": bulge_pos_1based,
        "pam": pam_sequence,
        "pam_side": pam_side,
        "forward_span": forward_span,
        "pam_forward_span": pam_forward_span,
        "total_mismatches": total_mm,
        "seed_mismatches": seed_mm,
        "distal_mismatches": distal_mm,
        "mismatch_positions": mismatch_positions,
        "mit_score": None,
        "score_model_applicability": "mit_cfd_undefined_for_bulges",
        "window_4_8_has_a": has_a,
        "window_4_8_has_c": has_c,
        "risk_tier": _bulge_risk_tier(bulge_type, total_mm, seed_mm),
    }
    if score_model in ("cfd", "both"):
        hit["cfd_score"] = None
    return hit


def _extended_hit_sort_key(hit: dict[str, Any]) -> tuple[Any, ...]:
    """Deterministic ranking across ungapped (3'/5' PAM) and 1 bp bulged hits."""
    bulge_size = hit.get("bulge_size", 0)
    if bulge_size == 0 and hit.get("mit_score") is not None:
        return (0, *_hit_sort_key(hit))
    mit_val = hit["mit_score"] if hit.get("mit_score") is not None else -1.0
    cfd_val = hit["cfd_score"] if hit.get("cfd_score") is not None else -1.0
    return (
        bulge_size,
        hit["total_mismatches"],
        -mit_val,
        -cfd_val,
        hit["seed_mismatches"],
        hit.get("bulge_type", ""),
        hit.get("bulge_position_1based", 0),
        hit["reference"],
        hit["forward_span"][0],
        hit["strand"],
    )


def _is_priority_hit(hit: dict[str, Any]) -> bool:
    bulge_size = hit.get("bulge_size", 0)
    if bulge_size == 0:
        return hit["total_mismatches"] <= 2 or hit["risk_tier"] in (
            "exact_match",
            "high_risk_seed_match",
            "moderate_risk",
        )
    return hit["total_mismatches"] <= 1 or (hit["seed_mismatches"] == 0 and hit["total_mismatches"] <= 2)


class _GuideAccumulator:
    """Exact streaming whole-genome statistics + optional bounded top-K hit retention."""

    def __init__(
        self,
        guide: str,
        *,
        pam_clean: str,
        pam_side: str,
        max_mismatches: int,
        max_bulges: int,
        seed_length: int,
        score_model: str,
        max_stored_hits: int = 0,
    ) -> None:
        self.guide = guide
        self.pam_clean = pam_clean
        self.pam_side = pam_side
        self.max_mismatches = max_mismatches
        self.max_bulges = max_bulges
        self.seed_length = seed_length
        self.score_model = score_model
        self.max_stored_hits = max_stored_hits
        self.max_priority_stored = max(max_stored_hits * 5, 500) if max_stored_hits > 0 else 0

        self.total_hits = 0
        self.ungapped_hits = 0
        self.dna_bulge_hits = 0
        self.rna_bulge_hits = 0
        self.exact_hits = 0
        self.offtarget_mit_sum = 0.0
        self.offtarget_cfd_sum = 0.0
        self.has_mit = pam_side == "3prime"
        self.has_cfd = pam_side == "3prime" and score_model in ("cfd", "both")
        self.offtarget_win_a = 0
        self.offtarget_win_c = 0
        self.bulge_win_a = 0
        self.bulge_win_c = 0

        self.tier_counts: dict[str, int] = {}
        self.mm_bulge_counts: dict[str, int] = {}
        self.per_chromosome: dict[str, dict[str, int]] = {}

        self.unbounded_hits: list[dict[str, Any]] = []
        self.priority_hits: list[dict[str, Any]] = []
        # Max-heap via inverted comparison wrapper for non-priority top-K hits
        self._topk_heap: list[tuple[Any, int, dict[str, Any]]] = []
        self._heap_seq = 0
        self.stored_hits_truncated = False

    def _bump_chr(self, ref: str, kind: str, delta: int = 1) -> None:
        row = self.per_chromosome.get(ref)
        if row is None:
            row = {"ungapped": 0, "dna_bulge": 0, "rna_bulge": 0, "exact": 0}
            self.per_chromosome[ref] = row
        row[kind] += delta

    def add_hit(self, hit: dict[str, Any], *, count_stats: bool = True) -> None:
        if count_stats:
            self.total_hits += 1
            btype = hit.get("bulge_type")
            mm = hit["total_mismatches"]
            ref = hit["reference"]
            tier = hit["risk_tier"]
            self.tier_counts[tier] = self.tier_counts.get(tier, 0) + 1
            if btype is None:
                self.ungapped_hits += 1
                self._bump_chr(ref, "ungapped")
                key = f"mm{mm}_b0"
                self.mm_bulge_counts[key] = self.mm_bulge_counts.get(key, 0) + 1
                if mm == 0:
                    self.exact_hits += 1
                    self._bump_chr(ref, "exact")
                else:
                    if self.has_mit and hit.get("mit_score") is not None:
                        self.offtarget_mit_sum += float(hit["mit_score"])
                    if self.has_cfd and hit.get("cfd_score") is not None:
                        self.offtarget_cfd_sum += float(hit["cfd_score"])
                    if hit.get("window_4_8_has_a"):
                        self.offtarget_win_a += 1
                    if hit.get("window_4_8_has_c"):
                        self.offtarget_win_c += 1
            else:
                if btype == "dna":
                    self.dna_bulge_hits += 1
                    self._bump_chr(ref, "dna_bulge")
                    key = f"mm{mm}_dna1"
                else:
                    self.rna_bulge_hits += 1
                    self._bump_chr(ref, "rna_bulge")
                    key = f"mm{mm}_rna1"
                self.mm_bulge_counts[key] = self.mm_bulge_counts.get(key, 0) + 1
                if hit.get("window_4_8_has_a"):
                    self.bulge_win_a += 1
                if hit.get("window_4_8_has_c"):
                    self.bulge_win_c += 1

        if self.max_stored_hits <= 0:
            self.unbounded_hits.append(hit)
            return

        if _is_priority_hit(hit):
            if len(self.priority_hits) < self.max_priority_stored:
                self.priority_hits.append(hit)
            else:
                self.stored_hits_truncated = True
            return

        # Keep top max_stored_hits non-priority hits using a bounded heap.
        # Negate key components so heapq (min-heap) pops the worst hit.
        k = _extended_hit_sort_key(hit)
        # Invert numeric ranking dimensions; strings inverted only as tie-break via sequence counter.
        inv = (-k[0], -k[1], -k[2], -k[3], -k[4]) if len(k) >= 5 and isinstance(k[2], (int, float)) else (-k[0], -k[1], -k[2], -k[3])
        self._heap_seq += 1
        item = (inv, -self._heap_seq, hit)
        if len(self._topk_heap) < self.max_stored_hits:
            heapq.heappush(self._topk_heap, item)
        else:
            self.stored_hits_truncated = True
            if item[0] > self._topk_heap[0][0]:
                heapq.heapreplace(self._topk_heap, item)

    def add_bulge_stats_batch(
        self,
        *,
        reference: str,
        bulge_type: str,
        total_count: int,
        mm_counts: dict[int, int],
        tier_counts: dict[str, int],
        win_a_count: int,
        win_c_count: int,
    ) -> None:
        """Fold exact GPU-aggregated statistics for bulged hits without Python per-hit overhead."""
        if total_count <= 0:
            return
        self.total_hits += total_count
        if bulge_type == "dna":
            self.dna_bulge_hits += total_count
            self._bump_chr(reference, "dna_bulge", total_count)
            suffix = "dna1"
        else:
            self.rna_bulge_hits += total_count
            self._bump_chr(reference, "rna_bulge", total_count)
            suffix = "rna1"
        for mm, cnt in mm_counts.items():
            if cnt > 0:
                k = f"mm{mm}_{suffix}"
                self.mm_bulge_counts[k] = self.mm_bulge_counts.get(k, 0) + cnt
        for tier, cnt in tier_counts.items():
            if cnt > 0:
                self.tier_counts[tier] = self.tier_counts.get(tier, 0) + cnt
        self.bulge_win_a += win_a_count
        self.bulge_win_c += win_c_count

    def finalize(self) -> dict[str, Any]:
        if self.max_stored_hits <= 0:
            hits = list(self.unbounded_hits)
            hits.sort(key=_hit_sort_key if (self.max_bulges == 0 and self.pam_side == "3prime") else _extended_hit_sort_key)
        else:
            self.priority_hits.sort(key=_extended_hit_sort_key)
            extra = [row[2] for row in self._topk_heap]
            extra.sort(key=_extended_hit_sort_key)
            hits = self.priority_hits + extra
            hits.sort(key=_extended_hit_sort_key)

        if self.max_bulges == 0 and self.pam_side == "3prime" and self.max_stored_hits <= 0:
            # Byte- and field-identical summary contract with baseevidence.offtarget_scanner._summarize
            summary = _summarize(hits, self.score_model)
        else:
            summary = {
                "total_hits": self.total_hits,
                "local_specificity_score": (
                    round(100.0 / (1.0 + self.offtarget_mit_sum), 2) if self.has_mit else None
                ),
                "offtarget_hits_with_window_a": self.offtarget_win_a,
                "offtarget_hits_with_window_c": self.offtarget_win_c,
                "counts_by_risk_tier": dict(sorted(self.tier_counts.items())),
            }
            if self.score_model in ("cfd", "both"):
                summary["cfd_specificity_score"] = (
                    round(100.0 / (1.0 + self.offtarget_cfd_sum), 2) if self.has_cfd else None
                )
            if self.max_bulges > 0 or self.max_stored_hits > 0 or self.pam_side == "5prime":
                summary["ungapped_hits"] = self.ungapped_hits
                summary["exact_hits"] = self.exact_hits
                summary["dna_bulge_hits"] = self.dna_bulge_hits
                summary["rna_bulge_hits"] = self.rna_bulge_hits
                summary["bulge_hits_with_window_a"] = self.bulge_win_a
                summary["bulge_hits_with_window_c"] = self.bulge_win_c
                summary["counts_by_mismatches_and_bulges"] = dict(sorted(self.mm_bulge_counts.items()))
                summary["stored_hit_count"] = len(hits)
                summary["stored_hits_truncated"] = self.stored_hits_truncated or (len(hits) < self.total_hits)

        entry: dict[str, Any] = {
            "protospacer": self.guide,
            "pam_pattern": self.pam_clean,
            "max_mismatches": self.max_mismatches,
            "seed_length": self.seed_length,
            "score_model": self.score_model,
            "hits": hits,
            "summary": summary,
        }
        if self.pam_side != "3prime":
            entry["pam_side"] = self.pam_side
        if self.max_bulges > 0:
            entry["max_bulges"] = self.max_bulges
        if self.max_stored_hits > 0 or self.max_bulges > 0 or self.pam_side != "3prime":
            entry["per_chromosome"] = dict(sorted(self.per_chromosome.items()))
        if self.score_model in ("cfd", "both"):
            if self.pam_side == "5prime":
                entry["cfd_pam_model"] = "spcas9_wt_ngg_inapplicable_5prime_pam"
            else:
                entry["cfd_pam_model"] = (
                    "spcas9_wt_ngg" if _is_wt_spcas9_cfd_pam(self.pam_clean) else "spcas9_wt_ngg_inapplicable"
                )
        return entry


def _best_bulge_cpu(
    spacer: str,
    window_seq: str,
    *,
    bulge_type: str,
    pam_side: str,
    seed_length: int,
    max_mismatches: int,
) -> tuple[int, int, int] | None:
    """Exact pure-Python O(L) prefix/suffix DP for optimal 1 bp DNA or RNA bulge alignment."""
    p_len = len(spacer)
    if bulge_type == "dna":
        # window_seq length p_len + 1; delete internal genome index d in 1..p_len-1
        n_pos = p_len - 1
        pref_mm = [0] * n_pos
        pref_seed = [0] * n_pos
        acc_m = 0
        acc_s = 0
        for i in range(n_pos):
            mm = 1 if spacer[i] != window_seq[i] else 0
            acc_m += mm
            if mm and _is_seed_pos(i + 1, p_len, seed_length, pam_side):
                acc_s += 1
            pref_mm[i] = acc_m
            pref_seed[i] = acc_s

        suf_mm = [0] * n_pos
        suf_seed = [0] * n_pos
        acc_m = 0
        acc_s = 0
        for d in range(n_pos, 0, -1):
            # guide index i = d aligns to window_seq[d + 1]
            mm = 1 if spacer[d] != window_seq[d + 1] else 0
            acc_m += mm
            if mm and _is_seed_pos(d + 1, p_len, seed_length, pam_side):
                acc_s += 1
            suf_mm[d - 1] = acc_m
            suf_seed[d - 1] = acc_s

        best_key: tuple[int, int, int] | None = None
        best_tuple: tuple[int, int, int] | None = None
        for idx in range(n_pos):
            d = idx + 1
            tm = pref_mm[idx] + suf_mm[idx]
            if tm > max_mismatches:
                continue
            sm = pref_seed[idx] + suf_seed[idx]
            tie = d if pam_side == "3prime" else -d
            key = (tm, sm, tie)
            if best_key is None or key < best_key:
                best_key = key
                best_tuple = (tm, sm, d)
        return best_tuple

    # RNA bulge: window_seq length p_len - 1; skip internal guide index r in 1..p_len-2
    n_pos = p_len - 2
    if n_pos <= 0:
        return None
    pref_mm = [0] * n_pos
    pref_seed = [0] * n_pos
    acc_m = 0
    acc_s = 0
    for i in range(n_pos):
        mm = 1 if spacer[i] != window_seq[i] else 0
        acc_m += mm
        if mm and _is_seed_pos(i + 1, p_len, seed_length, pam_side):
            acc_s += 1
        pref_mm[i] = acc_m
        pref_seed[i] = acc_s

    suf_mm = [0] * n_pos
    suf_seed = [0] * n_pos
    acc_m = 0
    acc_s = 0
    for r in range(n_pos, 0, -1):
        # guide index i = r + 1 aligns to window_seq[r]
        mm = 1 if spacer[r + 1] != window_seq[r] else 0
        acc_m += mm
        if mm and _is_seed_pos(r + 2, p_len, seed_length, pam_side):
            acc_s += 1
        suf_mm[r - 1] = acc_m
        suf_seed[r - 1] = acc_s

    best_key = None
    best_tuple = None
    for idx in range(n_pos):
        r = idx + 1
        tm = pref_mm[idx] + suf_mm[idx]
        if tm > max_mismatches:
            continue
        sm = pref_seed[idx] + suf_seed[idx]
        tie = r if pam_side == "3prime" else -r
        key = (tm, sm, tie)
        if best_key is None or key < best_key:
            best_key = key
            best_tuple = (tm, sm, r)
    return best_tuple


def _forward_spans(
    w_start: int, w_end: int, pam_s: int, pam_e: int, *, ref_len: int, is_plus: bool
) -> tuple[list[int], list[int]]:
    if is_plus:
        return [w_start + 1, w_end], [pam_s + 1, pam_e]
    return [ref_len - w_end + 1, ref_len - w_start], [ref_len - pam_e + 1, ref_len - pam_s]


def _scan_strand_cpu_bitparallel(
    scan_seq: str,
    *,
    record_name: str,
    strand: str,
    ref_len: int,
    guides: list[str],
    guide_bits: list[tuple[int, int]],
    pam_clean: str,
    pam_sets: tuple[frozenset[str], ...],
    max_mismatches: int,
    seed_start_1based: int,
    score_model: str,
    hits_by_guide: list[list[dict[str, Any]]] | list[_GuideAccumulator],
    pam_side: str = "3prime",
    max_bulges: int = 0,
    seed_length: int | None = None,
) -> int:
    """Pure-stdlib bit-parallel (plus optional 1 bp bulge DP) scan over one oriented strand."""
    p_len = len(guides[0])
    pam_len = len(pam_clean)
    seq_len = len(scan_seq)
    min_needed = p_len - max_bulges + pam_len
    if seq_len < min_needed:
        return 0
    resolved_seed_len = seed_length if seed_length is not None else (p_len - seed_start_1based + 1)
    is_plus = strand == "+"
    use_accum = bool(hits_by_guide) and isinstance(hits_by_guide[0], _GuideAccumulator)

    def emit(g_idx: int, hit: dict[str, Any]) -> None:
        if use_accum:
            hits_by_guide[g_idx].add_hit(hit)  # type: ignore[union-attr]
        else:
            hits_by_guide[g_idx].append(hit)  # type: ignore[union-attr]

    # Fast rolling-bitmask path when ungapped 3'-PAM (exact original hot loop)
    if pam_side == "3prime" and max_bulges == 0:
        mask = (1 << p_len) - 1
        lo_map = _LO_CHAR
        hi_map = _HI_CHAR
        lo = 0
        hi = 0
        ambig = 0
        for idx in range(p_len):
            ch = scan_seq[idx]
            if ch in lo_map:
                lo = (lo << 1) | lo_map[ch]
                hi = (hi << 1) | hi_map[ch]
                ambig <<= 1
            else:
                lo <<= 1
                hi <<= 1
                ambig = (ambig << 1) | 1

        pam_sites = 0
        max_p_start = seq_len - p_len - pam_len
        for p_start in range(max_p_start + 1):
            p_end = p_start + p_len
            if p_start > 0:
                ch = scan_seq[p_end - 1]
                if ch in lo_map:
                    lo = ((lo << 1) | lo_map[ch]) & mask
                    hi = ((hi << 1) | hi_map[ch]) & mask
                    ambig = (ambig << 1) & mask
                else:
                    lo = (lo << 1) & mask
                    hi = (hi << 1) & mask
                    ambig = ((ambig << 1) | 1) & mask

            pam_ok = True
            for offset, allowed in enumerate(pam_sets):
                if scan_seq[p_end + offset] not in allowed:
                    pam_ok = False
                    break
            if not pam_ok:
                continue

            pam_sites += 1
            pam_seq: str | None = None
            site_seq: str | None = None
            fwd_span: list[int] | None = None
            pam_span: list[int] | None = None

            for g_idx, (g_lo, g_hi) in enumerate(guide_bits):
                diff = ((lo ^ g_lo) | (hi ^ g_hi)) | ambig
                if diff.bit_count() <= max_mismatches:
                    if site_seq is None:
                        site_seq = scan_seq[p_start:p_end]
                        pam_seq = scan_seq[p_end : p_end + pam_len]
                        fwd_span, pam_span = _forward_spans(
                            p_start, p_end, p_end, p_end + pam_len, ref_len=ref_len, is_plus=is_plus
                        )
                    assert pam_seq is not None and fwd_span is not None and pam_span is not None
                    hit = score_site(
                        guides[g_idx],
                        site_seq,
                        pam_sequence=pam_seq,
                        reference=record_name,
                        strand=strand,
                        forward_span=fwd_span,
                        pam_forward_span=pam_span,
                        seed_start_1based=seed_start_1based,
                        max_mismatches=max_mismatches,
                        score_model=score_model,
                        pam_pattern=pam_clean,
                    )
                    if hit is not None:
                        emit(g_idx, hit)
        return pam_sites

    # General pure-stdlib CPU path for 5'-PAM and/or 1-bp DNA/RNA bulges
    if pam_side == "3prime":
        pam_lo = p_len - max_bulges
        pam_hi = seq_len - pam_len + 1
    else:
        pam_lo = 0
        pam_hi = seq_len - pam_len - (p_len - max_bulges) + 1

    pam_sites = 0
    for pam_s in range(pam_lo, pam_hi):
        pam_ok = True
        for offset, allowed in enumerate(pam_sets):
            if scan_seq[pam_s + offset] not in allowed:
                pam_ok = False
                break
        if not pam_ok:
            continue
        pam_sites += 1
        pam_e = pam_s + pam_len
        pam_seq = scan_seq[pam_s:pam_e]

        if pam_side == "3prime":
            u_start, u_end = pam_s - p_len, pam_s
            has_u = u_start >= 0
            dna_start, dna_end = pam_s - (p_len + 1), pam_s
            has_dna = max_bulges > 0 and dna_start >= 0
            rna_start, rna_end = pam_s - (p_len - 1), pam_s
            has_rna = max_bulges > 0 and rna_start >= 0
        else:
            u_start, u_end = pam_e, pam_e + p_len
            has_u = u_end <= seq_len
            dna_start, dna_end = pam_e, pam_e + p_len + 1
            has_dna = max_bulges > 0 and dna_end <= seq_len
            rna_start, rna_end = pam_e, pam_e + p_len - 1
            has_rna = max_bulges > 0 and rna_end <= seq_len

        u_seq = scan_seq[u_start:u_end] if has_u else ""
        dna_seq = scan_seq[dna_start:dna_end] if has_dna else ""
        rna_seq = scan_seq[rna_start:rna_end] if has_rna else ""

        for g_idx, guide in enumerate(guides):
            mm0 = p_len + 1
            if has_u:
                mm0 = sum(1 for a, b in zip(guide, u_seq) if a != b)
                if mm0 <= max_mismatches:
                    fwd_span, pam_span = _forward_spans(
                        u_start, u_end, pam_s, pam_e, ref_len=ref_len, is_plus=is_plus
                    )
                    if pam_side == "3prime":
                        hit = score_site(
                            guide,
                            u_seq,
                            pam_sequence=pam_seq,
                            reference=record_name,
                            strand=strand,
                            forward_span=fwd_span,
                            pam_forward_span=pam_span,
                            seed_start_1based=seed_start_1based,
                            max_mismatches=max_mismatches,
                            score_model=score_model,
                            pam_pattern=pam_clean,
                        )
                    else:
                        hit = _score_5prime_ungapped_site(
                            guide,
                            u_seq,
                            pam_sequence=pam_seq,
                            reference=record_name,
                            strand=strand,
                            forward_span=fwd_span,
                            pam_forward_span=pam_span,
                            seed_length=resolved_seed_len,
                            max_mismatches=max_mismatches,
                            score_model=score_model,
                        )
                    if hit is not None:
                        emit(g_idx, hit)

            if has_dna:
                best_dna = _best_bulge_cpu(
                    guide,
                    dna_seq,
                    bulge_type="dna",
                    pam_side=pam_side,
                    seed_length=resolved_seed_len,
                    max_mismatches=max_mismatches,
                )
                if best_dna is not None and (mm0 > max_mismatches or best_dna[0] < mm0):
                    fwd_span, pam_span = _forward_spans(
                        dna_start, dna_end, pam_s, pam_e, ref_len=ref_len, is_plus=is_plus
                    )
                    hit = _build_bulge_hit(
                        guide,
                        dna_seq,
                        bulge_type="dna",
                        bulge_idx=best_dna[2],
                        pam_sequence=pam_seq,
                        pam_side=pam_side,
                        reference=record_name,
                        strand=strand,
                        forward_span=fwd_span,
                        pam_forward_span=pam_span,
                        seed_length=resolved_seed_len,
                        score_model=score_model,
                    )
                    emit(g_idx, hit)

            if has_rna:
                best_rna = _best_bulge_cpu(
                    guide,
                    rna_seq,
                    bulge_type="rna",
                    pam_side=pam_side,
                    seed_length=resolved_seed_len,
                    max_mismatches=max_mismatches,
                )
                if best_rna is not None and (mm0 > max_mismatches or best_rna[0] < mm0):
                    fwd_span, pam_span = _forward_spans(
                        rna_start, rna_end, pam_s, pam_e, ref_len=ref_len, is_plus=is_plus
                    )
                    hit = _build_bulge_hit(
                        guide,
                        rna_seq,
                        bulge_type="rna",
                        bulge_idx=best_rna[2],
                        pam_sequence=pam_seq,
                        pam_side=pam_side,
                        reference=record_name,
                        strand=strand,
                        forward_span=fwd_span,
                        pam_forward_span=pam_span,
                        seed_length=resolved_seed_len,
                        score_model=score_model,
                    )
                    emit(g_idx, hit)
    return pam_sites


def _gpu_quarter_mm(
    torch: Any,
    codes: Any,
    oh_lut: Any,
    base_positions: Any,
    q_offsets: Any,
    guide_q_oh: Any,
    q_len: int,
) -> Any:
    """Compute exact (B, G) mismatch matrix over one guide quarter via one-hot GEMM."""
    b_size = int(base_positions.numel())
    win_codes = codes[base_positions.unsqueeze(1) + q_offsets.unsqueeze(0)]  # (B, q_len)
    win_oh = oh_lut[win_codes.long()].reshape(b_size, 4 * q_len)  # (B, 4*q_len)
    matches = torch.matmul(win_oh, guide_q_oh)  # (B, G) exact integer in 0..q_len
    return (q_len - matches).to(torch.int16)


def _gpu_eval_bulge_candidates(
    torch: Any,
    *,
    bulge_type: str,
    cand_rows: Any,
    cand_guides: Any,
    batch_pam_local: Any,
    batch_pam_global_cpu: list[int],
    codes: Any,
    guide_codes: Any,
    seed_mask: Any,
    u_mm_at_cand: Any,
    p_len: int,
    pam_len: int,
    pam_side: str,
    max_mismatches: int,
    seed_length: int,
    score_model: str,
    record_name: str,
    strand: str,
    ref_len: int,
    is_plus: bool,
    scan_seq: str,
    guides: list[str],
    hits_by_guide: list[Any],
    use_accum: bool,
    device: str,
) -> None:
    """Run exact O(L) prefix/suffix DP on lossless prefilter survivors and emit/aggregate hits."""
    k_cand = int(cand_rows.numel())
    if k_cand == 0:
        return

    w_len = p_len + 1 if bulge_type == "dna" else p_len - 1
    cand_pam_local = batch_pam_local[cand_rows]
    if pam_side == "3prime":
        w_start_local = cand_pam_local - w_len
    else:
        w_start_local = cand_pam_local + pam_len
    w_offs = torch.arange(w_len, dtype=torch.int64, device=device)
    w_codes = codes[w_start_local.unsqueeze(1) + w_offs.unsqueeze(0)]  # (K, w_len)
    g_codes = guide_codes[cand_guides]  # (K, L)

    if bulge_type == "dna":
        n_pos = p_len - 1
        left_mm = (w_codes[:, :n_pos] != g_codes[:, :n_pos]).to(torch.int16)
        right_mm = (w_codes[:, 2 : p_len + 1] != g_codes[:, 1:p_len]).to(torch.int16)
        pref_mm = left_mm.cumsum(dim=1)
        suf_mm = right_mm.flip(dims=[1]).cumsum(dim=1).flip(dims=[1])
        pref_seed = (left_mm * seed_mask[:, :n_pos]).cumsum(dim=1)
        suf_seed = (right_mm * seed_mask[:, 1:p_len]).flip(dims=[1]).cumsum(dim=1).flip(dims=[1])
    else:
        n_pos = p_len - 2
        if n_pos <= 0:
            return
        left_mm = (w_codes[:, :n_pos] != g_codes[:, :n_pos]).to(torch.int16)
        right_mm = (w_codes[:, 1 : p_len - 1] != g_codes[:, 2:p_len]).to(torch.int16)
        pref_mm = left_mm.cumsum(dim=1)
        suf_mm = right_mm.flip(dims=[1]).cumsum(dim=1).flip(dims=[1])
        pref_seed = (left_mm * seed_mask[:, :n_pos]).cumsum(dim=1)
        suf_seed = (right_mm * seed_mask[:, 2:p_len]).flip(dims=[1]).cumsum(dim=1).flip(dims=[1])

    tot_mm = pref_mm + suf_mm
    tot_seed = pref_seed + suf_seed
    tie = torch.arange(n_pos, dtype=torch.int32, device=device)
    if pam_side == "5prime":
        tie = (n_pos - 1) - tie
    rank_key = tot_mm.to(torch.int32) * 10000 + tot_seed.to(torch.int32) * 100 + tie.unsqueeze(0)
    best_pos_idx = rank_key.argmin(dim=1)  # (K,) in 0..n_pos-1
    row_arange = torch.arange(k_cand, dtype=torch.int64, device=device)
    best_mm = tot_mm[row_arange, best_pos_idx]
    best_seed = tot_seed[row_arange, best_pos_idx]

    keep_mask = (best_mm <= max_mismatches) & ((u_mm_at_cand > max_mismatches) | (best_mm < u_mm_at_cand))
    keep_idx = torch.nonzero(keep_mask, as_tuple=False).squeeze(1)
    n_keep = int(keep_idx.numel())
    if n_keep == 0:
        return

    k_rows = cand_rows[keep_idx]
    k_guides = cand_guides[keep_idx]
    k_mm = best_mm[keep_idx]
    k_seed = best_seed[keep_idx]
    k_bidx = best_pos_idx[keep_idx] + 1  # d in 1..L-1 or r in 1..L-2
    k_wcodes = w_codes[keep_idx]  # (n_keep, w_len)

    # Fast GPU streaming aggregation path when bounded storage is enabled on real PyTorch
    max_stored = hits_by_guide[0].max_stored_hits if use_accum else 0
    if use_accum and max_stored > 0 and hasattr(torch, "bincount"):
        # Compute exact window 4..8 A/C flags on GPU for all surviving hits
        j_idx = torch.arange(w_len, dtype=torch.int64, device=device).unsqueeze(0)  # (1, w_len)
        b_col = k_bidx.unsqueeze(1)  # (n_keep, 1)
        if bulge_type == "dna":
            lo_j = torch.where(b_col > 3, 3, 4)
            hi_j = torch.where(b_col > 7, 7, 8)
            in_win = (j_idx >= lo_j) & (j_idx <= hi_j)
        else:
            lo_j = torch.where(b_col <= 2, 2, 3)
            hi_j = torch.where(b_col <= 7, 6, 7)
            in_win = (j_idx >= lo_j) & (j_idx <= hi_j)
        win_a_vec = ((k_wcodes == 0) & in_win).any(dim=1)
        win_c_vec = ((k_wcodes == 1) & in_win).any(dim=1)

        # Tier IDs: 0=zero_mm, 1=high_risk_seed_match, 2=moderate_risk, 3=low_risk_distal, 4=low_risk_seed_disrupted
        tier_id = torch.full((n_keep,), 4, dtype=torch.int64, device=device)
        tier_id = torch.where(k_seed == 0, 3, tier_id)
        tier_id = torch.where((k_seed <= 1) & (k_mm <= 3), 2, tier_id)
        tier_id = torch.where((k_seed == 0) & (k_mm <= 2), 1, tier_id)
        tier_id = torch.where(k_mm == 0, 0, tier_id)
        prefix = "bulge_dna_1bp" if bulge_type == "dna" else "bulge_rna_1bp"
        tier_names = (
            f"{prefix}_zero_mm",
            f"{prefix}_high_risk_seed_match",
            f"{prefix}_moderate_risk",
            f"{prefix}_low_risk_distal_mismatches",
            f"{prefix}_low_risk_seed_disrupted",
        )

        n_guides = len(guides)
        g_counts = torch.bincount(k_guides, minlength=n_guides).cpu().tolist()
        mm_bins = torch.bincount(k_guides * (max_mismatches + 1) + k_mm.to(torch.int64), minlength=n_guides * (max_mismatches + 1)).cpu().tolist()
        tier_bins = torch.bincount(k_guides * 5 + tier_id, minlength=n_guides * 5).cpu().tolist()
        win_a_bins = torch.bincount(k_guides, weights=win_a_vec.to(torch.int64), minlength=n_guides).to(torch.int64).cpu().tolist()
        win_c_bins = torch.bincount(k_guides, weights=win_c_vec.to(torch.int64), minlength=n_guides).to(torch.int64).cpu().tolist()

        for g_idx in range(n_guides):
            cnt = int(g_counts[g_idx])
            if cnt == 0:
                continue
            mm_dict = {m: int(mm_bins[g_idx * (max_mismatches + 1) + m]) for m in range(max_mismatches + 1)}
            t_dict = {tier_names[t]: int(tier_bins[g_idx * 5 + t]) for t in range(5)}
            hits_by_guide[g_idx].add_bulge_stats_batch(
                reference=record_name,
                bulge_type=bulge_type,
                total_count=cnt,
                mm_counts=mm_dict,
                tier_counts=t_dict,
                win_a_count=int(win_a_bins[g_idx]),
                win_c_count=int(win_c_bins[g_idx]),
            )

        # Materialize only priority hits + up to max_stored best non-priority hits per guide for this batch
        is_prio = (k_mm <= 1) | ((k_seed == 0) & (k_mm <= 2))
        prio_idx = torch.nonzero(is_prio, as_tuple=False).squeeze(1)
        selected_indices: list[int] = prio_idx.cpu().tolist()
        non_prio_idx = torch.nonzero(~is_prio, as_tuple=False).squeeze(1)
        if int(non_prio_idx.numel()) > 0:
            # Cap non-priority extraction per guide per batch to max_stored best-ranked hits
            np_guides = k_guides[non_prio_idx]
            np_score = k_mm[non_prio_idx].to(torch.int32) * 100 + k_seed[non_prio_idx].to(torch.int32)
            for g_idx in range(n_guides):
                if g_counts[g_idx] == 0:
                    continue
                g_mask = np_guides == g_idx
                g_sub = non_prio_idx[g_mask]
                n_g = int(g_sub.numel())
                if n_g == 0:
                    continue
                if n_g <= max_stored:
                    selected_indices.extend(g_sub.cpu().tolist())
                else:
                    g_scores = np_score[g_mask]
                    _, top_loc = torch.topk(g_scores, k=max_stored, largest=False)
                    selected_indices.extend(g_sub[top_loc].cpu().tolist())

        if not selected_indices:
            return
        sel_t = torch.tensor(selected_indices, dtype=torch.int64, device=device)
        rows_cpu = k_rows[sel_t].cpu().tolist()
        guides_cpu = k_guides[sel_t].cpu().tolist()
        bidx_cpu = k_bidx[sel_t].cpu().tolist()
        for r_i, g_idx, b_val in zip(rows_cpu, guides_cpu, bidx_cpu):
            pam_s = batch_pam_global_cpu[r_i]
            pam_e = pam_s + pam_len
            pam_seq = scan_seq[pam_s:pam_e]
            if pam_side == "3prime":
                w_s, w_e = pam_s - w_len, pam_s
            else:
                w_s, w_e = pam_e, pam_e + w_len
            fwd_span, pam_span = _forward_spans(w_s, w_e, pam_s, pam_e, ref_len=ref_len, is_plus=is_plus)
            hit = _build_bulge_hit(
                guides[g_idx],
                scan_seq[w_s:w_e],
                bulge_type=bulge_type,
                bulge_idx=int(b_val),
                pam_sequence=pam_seq,
                pam_side=pam_side,
                reference=record_name,
                strand=strand,
                forward_span=fwd_span,
                pam_forward_span=pam_span,
                seed_length=seed_length,
                score_model=score_model,
            )
            hits_by_guide[g_idx].add_hit(hit, count_stats=False)
        return

    # Unbounded / _FakeTensor path: materialize every surviving bulged hit directly
    rows_cpu = k_rows.cpu().tolist()
    guides_cpu = k_guides.cpu().tolist()
    bidx_cpu = k_bidx.cpu().tolist()
    for r_i, g_idx, b_val in zip(rows_cpu, guides_cpu, bidx_cpu):
        pam_s = batch_pam_global_cpu[r_i]
        pam_e = pam_s + pam_len
        pam_seq = scan_seq[pam_s:pam_e]
        if pam_side == "3prime":
            w_s, w_e = pam_s - w_len, pam_s
        else:
            w_s, w_e = pam_e, pam_e + w_len
        fwd_span, pam_span = _forward_spans(w_s, w_e, pam_s, pam_e, ref_len=ref_len, is_plus=is_plus)
        hit = _build_bulge_hit(
            guides[g_idx],
            scan_seq[w_s:w_e],
            bulge_type=bulge_type,
            bulge_idx=int(b_val),
            pam_sequence=pam_seq,
            pam_side=pam_side,
            reference=record_name,
            strand=strand,
            forward_span=fwd_span,
            pam_forward_span=pam_span,
            seed_length=seed_length,
            score_model=score_model,
        )
        if use_accum:
            hits_by_guide[g_idx].add_hit(hit, count_stats=True)
        else:
            hits_by_guide[g_idx].append(hit)


def _scan_strand_torch(
    scan_seq: str,
    *,
    record_name: str,
    strand: str,
    ref_len: int,
    guides: list[str],
    pam_clean: str,
    max_mismatches: int,
    seed_start_1based: int,
    score_model: str,
    hits_by_guide: list[list[dict[str, Any]]] | list[_GuideAccumulator],
    device: str,
    chunk_bp: int = 8_000_000,
    pam_side: str = "3prime",
    max_bulges: int = 0,
    seed_length: int | None = None,
) -> int:
    """Vectorized PyTorch CUDA/CPU GEMM + lossless 4-quarter bulge DP scan over one strand."""
    import torch  # type: ignore[import-not-found]

    p_len = len(guides[0])
    pam_len = len(pam_clean)
    seq_len = len(scan_seq)
    min_needed = p_len - max_bulges + pam_len
    if seq_len < min_needed:
        return 0

    resolved_seed_len = seed_length if seed_length is not None else (p_len - seed_start_1based + 1)
    is_plus = strand == "+"
    use_accum = bool(hits_by_guide) and isinstance(hits_by_guide[0], _GuideAccumulator)
    gemm_dtype = torch.float16 if (device.startswith("cuda") and hasattr(torch, "float16")) else torch.float32

    # Base bitmask LUT for PAM matching (A=1, C=2, G=4, T=8, non-ACGT=0)
    base_lut = torch.zeros(256, dtype=torch.uint8, device=device)
    base_lut[ord("A")] = 1
    base_lut[ord("C")] = 2
    base_lut[ord("G")] = 4
    base_lut[ord("T")] = 8

    # Compact code LUT for GEMM + DP (A=0, C=1, G=2, T=3, non-ACGT=4)
    code_lut = torch.full((256,), 4, dtype=torch.uint8, device=device)
    code_lut[ord("A")] = 0
    code_lut[ord("C")] = 1
    code_lut[ord("G")] = 2
    code_lut[ord("T")] = 3

    oh_lut = torch.tensor(
        [
            [1.0, 0.0, 0.0, 0.0],
            [0.0, 1.0, 0.0, 0.0],
            [0.0, 0.0, 1.0, 0.0],
            [0.0, 0.0, 0.0, 1.0],
            [0.0, 0.0, 0.0, 0.0],
        ],
        dtype=gemm_dtype,
        device=device,
    )

    pam_masks: list[int] = []
    for code in pam_clean:
        m = 0
        for b, bit in (("A", 1), ("C", 2), ("G", 4), ("T", 8)):
            if b in IUPAC_MAP[code]:
                m |= bit
        pam_masks.append(m)

    # Guide code matrix (G, L) and 4-quarter one-hot matrices [(4*q_len, G), ...]
    guide_codes = torch.tensor(
        [[_CODE_CHAR[c] for c in g] for g in guides],
        dtype=torch.uint8,
        device=device,
    )
    q_bounds = _quarter_bounds(p_len)
    q_slices = [(q_bounds[i], q_bounds[i + 1]) for i in range(4)]
    q_lens = [b - a for a, b in q_slices]
    q_offsets = [torch.arange(a, b, dtype=torch.int64, device=device) for a, b in q_slices]

    guide_q_oh: list[Any] = []
    for a, b in q_slices:
        # Build (4*(b-a), G) one-hot matrix
        q_len = b - a
        mat = [[0.0] * len(guides) for _ in range(4 * q_len)]
        for g_idx, g in enumerate(guides):
            for k in range(q_len):
                mat[4 * k + _CODE_CHAR[g[a + k]]][g_idx] = 1.0
        guide_q_oh.append(torch.tensor(mat, dtype=gemm_dtype, device=device))

    # Full-spacer one-hot matrix for fast single-GEMM ungapped-only scans
    full_offsets = torch.arange(p_len, dtype=torch.int64, device=device)
    full_mat = [[0.0] * len(guides) for _ in range(4 * p_len)]
    for g_idx, g in enumerate(guides):
        for k in range(p_len):
            full_mat[4 * k + _CODE_CHAR[g[k]]][g_idx] = 1.0
    guide_full_oh = torch.tensor(full_mat, dtype=gemm_dtype, device=device)

    seed_mask = torch.tensor(
        [[1 if _is_seed_pos(pos, p_len, resolved_seed_len, pam_side) else 0 for pos in range(1, p_len + 1)]],
        dtype=torch.int16,
        device=device,
    )

    if pam_side == "3prime":
        pam_lo_global = p_len - max_bulges
        pam_hi_global = seq_len - pam_len + 1
    else:
        pam_lo_global = 0
        pam_hi_global = seq_len - pam_len - (p_len - max_bulges) + 1

    raw_bytes = scan_seq.encode("ascii")
    step = max(chunk_bp, (p_len + pam_len + max_bulges) * 4)
    total_pam_sites = 0
    # GEMM path memory per batch is O(B * (4*L + G)) fp16 values (no (B, G, L) broadcast), so large
    # batches are safe and avoid tens of thousands of tiny kernel launches on relaxed PAMs (NRN/NYN/NGN).
    max_pam_batch = 524_288 if device.startswith("cuda") else 131_072
    max_pam_batch = max(1, min(max_pam_batch, 400_000_000 // max(1, len(guides) * 8)))

    chunk_pam_lo = pam_lo_global
    while chunk_pam_lo < pam_hi_global:
        chunk_pam_hi = min(pam_hi_global, chunk_pam_lo + step)
        if pam_side == "3prime":
            slice_lo = max(0, chunk_pam_lo - (p_len + max_bulges))
            slice_hi = min(seq_len, (chunk_pam_hi - 1) + pam_len)
        else:
            slice_lo = chunk_pam_lo
            slice_hi = min(seq_len, (chunk_pam_hi - 1) + pam_len + p_len + max_bulges)

        sub = torch.frombuffer(bytearray(raw_bytes[slice_lo:slice_hi]), dtype=torch.uint8).to(device=device)
        sub_long = sub.long()
        encoded = base_lut[sub_long]
        codes = code_lut[sub_long]

        n_pam_cand = chunk_pam_hi - chunk_pam_lo
        pam_local_start = chunk_pam_lo - slice_lo
        pam_ok = torch.ones(n_pam_cand, dtype=torch.bool, device=device)
        for k, pmask in enumerate(pam_masks):
            pam_ok &= (encoded[pam_local_start + k : pam_local_start + k + n_pam_cand] & pmask) != 0

        pam_rel = torch.nonzero(pam_ok, as_tuple=False).squeeze(1)
        count = int(pam_rel.numel())
        total_pam_sites += count
        if count > 0:
            pam_local = pam_rel + pam_local_start
            pam_global_cpu = [chunk_pam_lo + r for r in pam_rel.cpu().tolist()]

            for b_start in range(0, count, max_pam_batch):
                b_end = min(count, b_start + max_pam_batch)
                b_len = b_end - b_start
                b_pam_local = pam_local[b_start:b_end]
                b_pam_global_cpu = pam_global_cpu[b_start:b_end]

                if max_bulges == 0:
                    # Fast single-GEMM ungapped path
                    u_base = (b_pam_local - p_len) if pam_side == "3prime" else (b_pam_local + pam_len)
                    mm_u = _gpu_quarter_mm(torch, codes, oh_lut, u_base, full_offsets, guide_full_oh, p_len)
                    matches = torch.nonzero(mm_u <= max_mismatches, as_tuple=False).cpu().tolist()
                    for row_i, g_idx in matches:
                        pam_s = b_pam_global_cpu[row_i]
                        pam_e = pam_s + pam_len
                        u_s = (pam_s - p_len) if pam_side == "3prime" else pam_e
                        u_e = u_s + p_len
                        fwd_span, pam_span = _forward_spans(
                            u_s, u_e, pam_s, pam_e, ref_len=ref_len, is_plus=is_plus
                        )
                        if pam_side == "3prime":
                            hit = score_site(
                                guides[g_idx],
                                scan_seq[u_s:u_e],
                                pam_sequence=scan_seq[pam_s:pam_e],
                                reference=record_name,
                                strand=strand,
                                forward_span=fwd_span,
                                pam_forward_span=pam_span,
                                seed_start_1based=seed_start_1based,
                                max_mismatches=max_mismatches,
                                score_model=score_model,
                                pam_pattern=pam_clean,
                            )
                        else:
                            hit = _score_5prime_ungapped_site(
                                guides[g_idx],
                                scan_seq[u_s:u_e],
                                pam_sequence=scan_seq[pam_s:pam_e],
                                reference=record_name,
                                strand=strand,
                                forward_span=fwd_span,
                                pam_forward_span=pam_span,
                                seed_length=resolved_seed_len,
                                max_mismatches=max_mismatches,
                                score_model=score_model,
                            )
                        if hit is not None:
                            if use_accum:
                                hits_by_guide[g_idx].add_hit(hit)  # type: ignore[union-attr]
                            else:
                                hits_by_guide[g_idx].append(hit)  # type: ignore[union-attr]
                    continue

                # Unified ungapped + 1 bp DNA/RNA bulge 4-quarter GEMM path
                # Identify valid masks at chromosome edges (almost always 100% True in interior)
                if pam_side == "3prime":
                    has_u_list = [ps >= p_len for ps in b_pam_global_cpu]
                    has_dna_list = [ps >= p_len + 1 for ps in b_pam_global_cpu]
                    has_rna_list = [ps >= p_len - 1 for ps in b_pam_global_cpu]
                else:
                    has_u_list = [ps + pam_len + p_len <= seq_len for ps in b_pam_global_cpu]
                    has_dna_list = [ps + pam_len + p_len + 1 <= seq_len for ps in b_pam_global_cpu]
                    has_rna_list = [ps + pam_len + p_len - 1 <= seq_len for ps in b_pam_global_cpu]

                # Clamp bases safely for edge rows; edge validity masks exclude invalid rows cleanly.
                sub_len = slice_hi - slice_lo
                if pam_side == "3prime":
                    u_base = (b_pam_local - p_len).clamp(0, max(0, sub_len - p_len))
                    dna_base = (b_pam_local - (p_len + 1)).clamp(0, max(0, sub_len - (p_len + 1)))
                    rna_base = (b_pam_local - (p_len - 1)).clamp(0, max(0, sub_len - (p_len - 1)))
                else:
                    u_base = (b_pam_local + pam_len).clamp(0, max(0, sub_len - p_len))
                    dna_base = (b_pam_local + pam_len).clamp(0, max(0, sub_len - (p_len + 1)))
                    rna_base = (b_pam_local + pam_len).clamp(0, max(0, sub_len - (p_len - 1)))

                # Ungapped 4-quarter GEMMs (shared with DNA/RNA suffix for 3'-PAM, or prefix for 5'-PAM!)
                u_q = [
                    _gpu_quarter_mm(torch, codes, oh_lut, u_base, q_offsets[qi], guide_q_oh[qi], q_lens[qi])
                    for qi in range(4)
                ]
                mm_u = u_q[0] + u_q[1] + u_q[2] + u_q[3]
                if not all(has_u_list):
                    invalid_u = torch.tensor([not v for v in has_u_list], dtype=torch.bool, device=device)
                    mm_u = mm_u.masked_fill(invalid_u.unsqueeze(1), p_len + 1)

                # Emit ungapped hits
                u_matches = torch.nonzero(mm_u <= max_mismatches, as_tuple=False).cpu().tolist()
                for row_i, g_idx in u_matches:
                    pam_s = b_pam_global_cpu[row_i]
                    pam_e = pam_s + pam_len
                    u_s = (pam_s - p_len) if pam_side == "3prime" else pam_e
                    u_e = u_s + p_len
                    fwd_span, pam_span = _forward_spans(u_s, u_e, pam_s, pam_e, ref_len=ref_len, is_plus=is_plus)
                    if pam_side == "3prime":
                        hit = score_site(
                            guides[g_idx],
                            scan_seq[u_s:u_e],
                            pam_sequence=scan_seq[pam_s:pam_e],
                            reference=record_name,
                            strand=strand,
                            forward_span=fwd_span,
                            pam_forward_span=pam_span,
                            seed_start_1based=seed_start_1based,
                            max_mismatches=max_mismatches,
                            score_model=score_model,
                            pam_pattern=pam_clean,
                        )
                    else:
                        hit = _score_5prime_ungapped_site(
                            guides[g_idx],
                            scan_seq[u_s:u_e],
                            pam_sequence=scan_seq[pam_s:pam_e],
                            reference=record_name,
                            strand=strand,
                            forward_span=fwd_span,
                            pam_forward_span=pam_span,
                            seed_length=resolved_seed_len,
                            max_mismatches=max_mismatches,
                            score_model=score_model,
                        )
                    if hit is not None:
                        if use_accum:
                            hits_by_guide[g_idx].add_hit(hit)  # type: ignore[union-attr]
                        else:
                            hits_by_guide[g_idx].append(hit)  # type: ignore[union-attr]

                # 1 bp DNA bulge lossless 4-quarter prefilter + exact DP
                if any(has_dna_list):
                    if pam_side == "3prime":
                        # Suffix aligns W_dna[i+1] == W_ungapped[i] -> reuse u_q[1], u_q[2], u_q[3]!
                        dna_pre0 = _gpu_quarter_mm(torch, codes, oh_lut, dna_base, q_offsets[0], guide_q_oh[0], q_lens[0])
                        dna_pre1 = _gpu_quarter_mm(torch, codes, oh_lut, dna_base, q_offsets[1], guide_q_oh[1], q_lens[1])
                        dna_pre2 = _gpu_quarter_mm(torch, codes, oh_lut, dna_base, q_offsets[2], guide_q_oh[2], q_lens[2])
                        dna_suf1, dna_suf2, dna_suf3 = u_q[1], u_q[2], u_q[3]
                    else:
                        # Prefix aligns W_dna[i] == W_ungapped[i] -> reuse u_q[0], u_q[1], u_q[2]!
                        dna_pre0, dna_pre1, dna_pre2 = u_q[0], u_q[1], u_q[2]
                        dna_suf1 = _gpu_quarter_mm(torch, codes, oh_lut, dna_base + 1, q_offsets[1], guide_q_oh[1], q_lens[1])
                        dna_suf2 = _gpu_quarter_mm(torch, codes, oh_lut, dna_base + 1, q_offsets[2], guide_q_oh[2], q_lens[2])
                        dna_suf3 = _gpu_quarter_mm(torch, codes, oh_lut, dna_base + 1, q_offsets[3], guide_q_oh[3], q_lens[3])

                    lb_dna = torch.minimum(
                        torch.minimum(dna_suf1 + dna_suf2 + dna_suf3, dna_pre0 + dna_suf2 + dna_suf3),
                        torch.minimum(dna_pre0 + dna_pre1 + dna_suf3, dna_pre0 + dna_pre1 + dna_pre2),
                    )
                    if not all(has_dna_list):
                        invalid_dna = torch.tensor([not v for v in has_dna_list], dtype=torch.bool, device=device)
                        lb_dna = lb_dna.masked_fill(invalid_dna.unsqueeze(1), p_len + 1)
                    # Skip sites where ungapped is already 0 mm (1-bp bulge cannot strictly improve 0 mm)
                    dna_cand_mask = (lb_dna <= max_mismatches) & (mm_u > 0)
                    dna_pairs = torch.nonzero(dna_cand_mask, as_tuple=False)
                    if int(dna_pairs.numel()) > 0:
                        c_rows = dna_pairs[:, 0]
                        c_guides = dna_pairs[:, 1]
                        _gpu_eval_bulge_candidates(
                            torch,
                            bulge_type="dna",
                            cand_rows=c_rows,
                            cand_guides=c_guides,
                            batch_pam_local=b_pam_local,
                            batch_pam_global_cpu=b_pam_global_cpu,
                            codes=codes,
                            guide_codes=guide_codes,
                            seed_mask=seed_mask,
                            u_mm_at_cand=mm_u[c_rows, c_guides],
                            p_len=p_len,
                            pam_len=pam_len,
                            pam_side=pam_side,
                            max_mismatches=max_mismatches,
                            seed_length=resolved_seed_len,
                            score_model=score_model,
                            record_name=record_name,
                            strand=strand,
                            ref_len=ref_len,
                            is_plus=is_plus,
                            scan_seq=scan_seq,
                            guides=guides,
                            hits_by_guide=hits_by_guide,
                            use_accum=use_accum,
                            device=device,
                        )

                # 1 bp RNA bulge lossless 4-quarter prefilter + exact DP
                if any(has_rna_list):
                    if pam_side == "3prime":
                        # Suffix aligns W_rna[i-1] == W_ungapped[i] -> reuse u_q[1], u_q[2], u_q[3]!
                        rna_pre0 = _gpu_quarter_mm(torch, codes, oh_lut, rna_base, q_offsets[0], guide_q_oh[0], q_lens[0])
                        rna_pre1 = _gpu_quarter_mm(torch, codes, oh_lut, rna_base, q_offsets[1], guide_q_oh[1], q_lens[1])
                        rna_pre2 = _gpu_quarter_mm(torch, codes, oh_lut, rna_base, q_offsets[2], guide_q_oh[2], q_lens[2])
                        rna_suf1, rna_suf2, rna_suf3 = u_q[1], u_q[2], u_q[3]
                    else:
                        # Prefix aligns W_rna[i] == W_ungapped[i] -> reuse u_q[0], u_q[1], u_q[2]!
                        rna_pre0, rna_pre1, rna_pre2 = u_q[0], u_q[1], u_q[2]
                        rna_suf1 = _gpu_quarter_mm(torch, codes, oh_lut, rna_base, q_offsets[1] - 1, guide_q_oh[1], q_lens[1])
                        rna_suf2 = _gpu_quarter_mm(torch, codes, oh_lut, rna_base, q_offsets[2] - 1, guide_q_oh[2], q_lens[2])
                        rna_suf3 = _gpu_quarter_mm(torch, codes, oh_lut, rna_base, q_offsets[3] - 1, guide_q_oh[3], q_lens[3])

                    lb_rna = torch.minimum(
                        torch.minimum(rna_suf1 + rna_suf2 + rna_suf3, rna_pre0 + rna_suf2 + rna_suf3),
                        torch.minimum(rna_pre0 + rna_pre1 + rna_suf3, rna_pre0 + rna_pre1 + rna_pre2),
                    )
                    if not all(has_u_list):
                        # At chromosome edge where RNA window fits but ungapped does not, bypass shared-quarter bound
                        edge_u = torch.tensor([not v for v in has_u_list], dtype=torch.bool, device=device)
                        lb_rna = lb_rna.masked_fill(edge_u.unsqueeze(1), 0)
                    if not all(has_rna_list):
                        invalid_rna = torch.tensor([not v for v in has_rna_list], dtype=torch.bool, device=device)
                        lb_rna = lb_rna.masked_fill(invalid_rna.unsqueeze(1), p_len + 1)
                    rna_cand_mask = (lb_rna <= max_mismatches) & (mm_u > 0)
                    rna_pairs = torch.nonzero(rna_cand_mask, as_tuple=False)
                    if int(rna_pairs.numel()) > 0:
                        c_rows = rna_pairs[:, 0]
                        c_guides = rna_pairs[:, 1]
                        _gpu_eval_bulge_candidates(
                            torch,
                            bulge_type="rna",
                            cand_rows=c_rows,
                            cand_guides=c_guides,
                            batch_pam_local=b_pam_local,
                            batch_pam_global_cpu=b_pam_global_cpu,
                            codes=codes,
                            guide_codes=guide_codes,
                            seed_mask=seed_mask,
                            u_mm_at_cand=mm_u[c_rows, c_guides],
                            p_len=p_len,
                            pam_len=pam_len,
                            pam_side=pam_side,
                            max_mismatches=max_mismatches,
                            seed_length=resolved_seed_len,
                            score_model=score_model,
                            record_name=record_name,
                            strand=strand,
                            ref_len=ref_len,
                            is_plus=is_plus,
                            scan_seq=scan_seq,
                            guides=guides,
                            hits_by_guide=hits_by_guide,
                            use_accum=use_accum,
                            device=device,
                        )
        chunk_pam_lo = chunk_pam_hi
    return total_pam_sites


def _choose_backend(requested: str) -> tuple[str, str]:
    if requested == "cpu":
        return "cpu", "cpu"
    try:
        import torch  # type: ignore[import-not-found]
    except ImportError:
        if requested == "torch":
            raise RuntimeError("PyTorch is not installed; install torch or pass --backend cpu/auto") from None
        return "cpu", "cpu"
    if torch.cuda.is_available():
        return "torch", "cuda"
    if requested == "torch":
        return "torch", "cpu"
    return "cpu", "cpu"


def _validate_extended_inputs(
    protospacers: list[str],
    *,
    pam: str,
    max_mismatches: int,
    seed_length: int,
    score_model: str,
    pam_side: str,
    max_bulges: int,
    max_stored_hits: int,
) -> tuple[list[str], str]:
    if not protospacers:
        raise ValueError("protospacers cannot be empty")
    if pam_side not in PAM_SIDES:
        raise ValueError(f"pam_side must be one of {', '.join(PAM_SIDES)}")
    if type(max_bulges) is not int or max_bulges not in (0, 1):
        raise ValueError("max_bulges must be 0 or 1")
    if type(max_stored_hits) is not int or max_stored_hits < 0:
        raise ValueError("max_stored_hits must be an integer >= 0")
    guides: list[str] = []
    pam_clean = ""
    for raw in protospacers:
        spacer, pam_clean = _validate_scan_inputs(raw, pam, max_mismatches, seed_length, score_model)
        guides.append(spacer)
    if len({len(g) for g in guides}) != 1:
        raise ValueError("All guides in a bit-parallel batch must have the same length")
    return guides, pam_clean


class BitParallelBatchScanner:
    """Reusable multi-chromosome streaming scanner for one (PAM, pam_side, spacer_len, max_bulges) group."""

    def __init__(
        self,
        protospacers: list[str],
        *,
        pam: str = "NGG",
        pam_side: str = "3prime",
        max_mismatches: int = 4,
        max_bulges: int = 0,
        seed_length: int = 8,
        score_model: str = "both",
        backend: str = "auto",
        max_stored_hits: int = 0,
        chunk_bp: int = 8_000_000,
    ) -> None:
        self.guides, self.pam_clean = _validate_extended_inputs(
            protospacers,
            pam=pam,
            max_mismatches=max_mismatches,
            seed_length=seed_length,
            score_model=score_model,
            pam_side=pam_side,
            max_bulges=max_bulges,
            max_stored_hits=max_stored_hits,
        )
        self.pam_side = pam_side
        self.max_mismatches = max_mismatches
        self.max_bulges = max_bulges
        self.seed_length = seed_length
        self.score_model = score_model
        self.max_stored_hits = max_stored_hits
        self.chunk_bp = chunk_bp
        self.resolved_backend, self.device = _choose_backend(backend)
        self.p_len = len(self.guides[0])
        self.seed_start_1based = self.p_len - seed_length + 1
        self.guide_bits = [_encode_guide_bits(g) for g in self.guides]
        self.pam_sets = _pam_allowed_sets(self.pam_clean)
        self.accumulators = [
            _GuideAccumulator(
                g,
                pam_clean=self.pam_clean,
                pam_side=pam_side,
                max_mismatches=max_mismatches,
                max_bulges=max_bulges,
                seed_length=seed_length,
                score_model=score_model,
                max_stored_hits=max_stored_hits,
            )
            for g in self.guides
        ]
        self.references_scanned: dict[str, int] = {}
        self.total_pam_sites = 0
        self.wall_seconds = 0.0

    def scan_record(self, name: str, seq: str, rc_seq: str | None = None) -> int:
        """Scan one chromosome record (plus & minus strands) into this scanner's accumulators."""
        if not seq:
            raise IndexFormatError(f"FASTA record contains no sequence: {name}")
        t0 = time.perf_counter()
        ref_len = len(seq)
        self.references_scanned[name] = ref_len
        if rc_seq is None:
            rc_seq = _reverse_complement_iupac(seq)
        rec_pams = 0
        for strand, scan_seq in (("+", seq), ("-", rc_seq)):
            if self.resolved_backend == "torch":
                rec_pams += _scan_strand_torch(
                    scan_seq,
                    record_name=name,
                    strand=strand,
                    ref_len=ref_len,
                    guides=self.guides,
                    pam_clean=self.pam_clean,
                    max_mismatches=self.max_mismatches,
                    seed_start_1based=self.seed_start_1based,
                    score_model=self.score_model,
                    hits_by_guide=self.accumulators,
                    device=self.device,
                    chunk_bp=self.chunk_bp,
                    pam_side=self.pam_side,
                    max_bulges=self.max_bulges,
                    seed_length=self.seed_length,
                )
            else:
                rec_pams += _scan_strand_cpu_bitparallel(
                    scan_seq,
                    record_name=name,
                    strand=strand,
                    ref_len=ref_len,
                    guides=self.guides,
                    guide_bits=self.guide_bits,
                    pam_clean=self.pam_clean,
                    pam_sets=self.pam_sets,
                    max_mismatches=self.max_mismatches,
                    seed_start_1based=self.seed_start_1based,
                    score_model=self.score_model,
                    hits_by_guide=self.accumulators,
                    pam_side=self.pam_side,
                    max_bulges=self.max_bulges,
                    seed_length=self.seed_length,
                )
        self.total_pam_sites += rec_pams
        self.wall_seconds += time.perf_counter() - t0
        return rec_pams

    def finalize(self, *, source_label: str) -> dict[str, Any]:
        report: dict[str, Any] = {
            "schema_id": SCHEMA_ID,
            "in_silico_only": True,
            "backend": self.resolved_backend,
            "device": self.device,
            "fasta": source_label,
            "pam_pattern": self.pam_clean,
            "max_mismatches": self.max_mismatches,
            "seed_length": self.seed_length,
            "score_model": self.score_model,
            "references_scanned": dict(sorted(self.references_scanned.items())),
            "pam_sites_scanned": self.total_pam_sites,
            "wall_seconds": round(self.wall_seconds, 4),
            "guide_count": len(self.guides),
            "results": [acc.finalize() for acc in self.accumulators],
        }
        if self.pam_side != "3prime":
            report["pam_side"] = self.pam_side
        if self.max_bulges > 0:
            report["max_bulges"] = self.max_bulges
        if self.max_stored_hits > 0:
            report["max_stored_hits"] = self.max_stored_hits
        return report


def iter_fasta_records(fasta_path: str | Path) -> Iterable[tuple[str, str]]:
    """Stream (record_name, uppercase_sequence) pairs from a plain or gzipped FASTA."""
    current_name: str | None = None
    chunks: list[str] = []
    for kind, value in _iter_fasta_lines(Path(fasta_path)):
        if kind == "header":
            if current_name is not None:
                seq = "".join(chunks)
                if not seq:
                    raise IndexFormatError(f"FASTA record contains no sequence: {current_name}")
                yield current_name, seq
            current_name = value
            chunks = []
        else:
            chunks.append(value)
    if current_name is not None:
        seq = "".join(chunks)
        if not seq:
            raise IndexFormatError(f"FASTA record contains no sequence: {current_name}")
        yield current_name, seq


def scan_fasta_bitparallel(
    fasta_path: str | Path,
    protospacers: list[str],
    *,
    pam: str = "NGG",
    max_mismatches: int = 4,
    seed_length: int = 8,
    score_model: str = "both",
    backend: str = "auto",
    pam_side: str = "3prime",
    max_bulges: int = 0,
    max_stored_hits: int = 0,
    chunk_bp: int = 8_000_000,
) -> dict[str, Any]:
    """Scan a plain or gzipped FASTA for one or more equal-length guides with exact parity."""
    t0 = time.perf_counter()
    scanner = BitParallelBatchScanner(
        protospacers,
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
    for name, seq in iter_fasta_records(fasta_path):
        scanner.scan_record(name, seq)
    report = scanner.finalize(source_label=str(fasta_path))
    report["wall_seconds"] = round(time.perf_counter() - t0, 4)
    return report


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Optional bit-parallel GPU/CPU CRISPR off-target scanner (field-identical to baseevidence.offtarget_scanner)."
    )
    parser.add_argument("--fasta", required=True, help="Plain or gzipped reference FASTA")
    parser.add_argument("--protospacer", nargs="+", required=True, help="One or more equal-length guide protospacers (18-25 nt)")
    parser.add_argument("--pam", default="NGG", help="IUPAC PAM pattern (default: NGG)")
    parser.add_argument("--pam-side", choices=PAM_SIDES, default="3prime", help="PAM position relative to protospacer (default: 3prime; use 5prime for Cas12a TTTV)")
    parser.add_argument("--max-mismatches", type=int, default=4, help="Maximum mismatches 0..6 (default: 4)")
    parser.add_argument("--max-bulges", type=int, choices=(0, 1), default=0, help="Maximum internal DNA/RNA bulge length: 0 or 1 (default: 0)")
    parser.add_argument("--seed-length", type=int, default=8, help="PAM-proximal seed length (default: 8)")
    parser.add_argument("--score-model", choices=SCORE_MODELS, default="both", help="Scoring model (default: both)")
    parser.add_argument("--max-stored-hits", type=int, default=0, help="Bounded non-priority hit retention per guide (0 = store all hits; exact summaries always computed)")
    parser.add_argument("--chunk-bp", type=int, default=8_000_000, help="Sequence chunk size in bp for GPU streaming (default: 8000000)")
    parser.add_argument("--backend", choices=("auto", "torch", "cpu"), default="auto", help="Execution backend (default: auto)")
    parser.add_argument("--out", default=None, help="Optional JSON output path")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    report = scan_fasta_bitparallel(
        args.fasta,
        args.protospacer,
        pam=args.pam,
        pam_side=args.pam_side,
        max_mismatches=args.max_mismatches,
        max_bulges=args.max_bulges,
        seed_length=args.seed_length,
        score_model=args.score_model,
        backend=args.backend,
        max_stored_hits=args.max_stored_hits,
        chunk_bp=args.chunk_bp,
    )
    encoded = json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n"
    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(encoded, encoding="utf-8")
    print(encoded, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
