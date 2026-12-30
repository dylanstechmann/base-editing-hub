"""Local and seed-indexed Cas-dependent off-target mismatch scanners (reference sequence / FASTA)."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

from baseevidence.offtarget_index import (
    INDEX_FORMAT,
    build_index,
    index_metadata,
    iter_candidate_rows,
    readonly_uri,
    verify_index_digest,
    verify_index_source,
)
from baseevidence.site_analysis import (
    COMPLEMENT,
    IUPAC_MAP,
    _matches_iupac,
    _normalize_sequence,
    reverse_complement,
)

SCHEMA_ID = "baseevidence-offtarget-scan/1"
INDEX_SCHEMA_ID = "baseevidence-offtarget-scan-indexed/1"
SCORE_MODELS = ("mit", "cfd", "both")

# Hsu et al. (Nat Biotechnol 2013) 20-nt positional mismatch penalty weights (5' PAM-distal -> 3' PAM-proximal).
MIT_MISMATCH_WEIGHTS_20: tuple[float, ...] = (
    0.0, 0.0, 0.014, 0.0, 0.0,
    0.395, 0.317, 0.0, 0.389, 0.079,
    0.445, 0.508, 0.613, 0.851, 0.732,
    0.828, 0.615, 0.804, 0.685, 0.583,
)

# Doench et al. (Nat Biotechnol 2016, doi:10.1038/nbt.3437) Supplementary Table 19 percent-active
# values, keyed by (guide-RNA base, DNA target-strand base) with position 1 = 5' PAM-distal and
# position 20 = PAM-proximal. The table was transcribed from the primary supplement via the
# CRISPRseek mirror `NatureBiot2016SuppTable19DoenchRoot.csv`; the DNA base is the complement of
# the protospacer (genome) base at that position, matching Doench's `r<guide>:d<revcom(off)>` keys.
CFD_MISMATCH_PENALTIES: dict[tuple[str, str], tuple[float, ...]] = {
    ("A", "A"): (1.0, 0.727272727, 0.705882353, 0.636363636, 0.363636364, 0.714285714, 0.4375, 0.428571429, 0.6, 0.882352941, 0.307692308, 0.333333333, 0.3, 0.533333333, 0.2, 0.0, 0.133333333, 0.5, 0.538461538, 0.6),
    ("A", "C"): (1.0, 0.8, 0.611111111, 0.625, 0.72, 0.714285714, 0.705882353, 0.733333333, 0.666666667, 0.555555556, 0.65, 0.722222222, 0.652173913, 0.466666667, 0.65, 0.192307692, 0.176470588, 0.4, 0.375, 0.764705882),
    ("A", "G"): (0.857142857, 0.785714286, 0.428571429, 0.352941176, 0.5, 0.454545455, 0.4375, 0.428571429, 0.571428571, 0.333333333, 0.4, 0.263157895, 0.210526316, 0.214285714, 0.272727273, 0.0, 0.176470588, 0.19047619, 0.206896552, 0.227272727),
    ("C", "A"): (1.0, 0.909090909, 0.6875, 0.8, 0.636363636, 0.928571429, 0.8125, 0.875, 0.875, 0.941176471, 0.307692308, 0.538461538, 0.7, 0.733333333, 0.066666667, 0.307692308, 0.466666667, 0.642857143, 0.461538462, 0.3),
    ("C", "C"): (0.913043478, 0.695652174, 0.5, 0.5, 0.6, 0.5, 0.470588235, 0.642857143, 0.619047619, 0.388888889, 0.25, 0.444444444, 0.136363636, 0.0, 0.05, 0.153846154, 0.058823529, 0.133333333, 0.125, 0.058823529),
    ("C", "T"): (1.0, 0.727272727, 0.866666667, 0.842105263, 0.571428571, 0.928571429, 0.75, 0.65, 0.857142857, 0.866666667, 0.75, 0.714285714, 0.384615385, 0.35, 0.222222222, 1.0, 0.466666667, 0.538461538, 0.428571429, 0.5),
    ("G", "A"): (1.0, 0.636363636, 0.5, 0.363636364, 0.3, 0.666666667, 0.571428571, 0.625, 0.533333333, 0.8125, 0.384615385, 0.384615385, 0.3, 0.266666667, 0.142857143, 0.0, 0.25, 0.666666667, 0.666666667, 0.7),
    ("G", "G"): (0.714285714, 0.692307692, 0.384615385, 0.529411765, 0.785714286, 0.681818182, 0.6875, 0.615384615, 0.538461538, 0.4, 0.428571429, 0.529411765, 0.421052632, 0.428571429, 0.272727273, 0.0, 0.235294118, 0.476190476, 0.448275862, 0.428571429),
    ("G", "T"): (0.9, 0.846153846, 0.75, 0.9, 0.866666667, 1.0, 1.0, 1.0, 0.642857143, 0.933333333, 1.0, 0.933333333, 0.923076923, 0.75, 0.941176471, 1.0, 0.933333333, 0.692307692, 0.714285714, 0.9375),
    ("U", "C"): (0.956521739, 0.84, 0.5, 0.625, 0.64, 0.571428571, 0.588235294, 0.733333333, 0.619047619, 0.5, 0.4, 0.5, 0.260869565, 0.0, 0.05, 0.346153846, 0.117647059, 0.333333333, 0.25, 0.176470588),
    ("U", "G"): (0.857142857, 0.857142857, 0.428571429, 0.647058824, 1.0, 0.909090909, 0.6875, 1.0, 0.923076923, 0.533333333, 0.666666667, 0.947368421, 0.789473684, 0.285714286, 0.272727273, 0.666666667, 0.705882353, 0.428571429, 0.275862069, 0.090909091),
    ("U", "T"): (1.0, 0.846153846, 0.714285714, 0.476190476, 0.5, 0.866666667, 0.875, 0.8, 0.928571429, 0.857142857, 0.75, 0.8, 0.692307692, 0.619047619, 0.578947368, 0.909090909, 0.533333333, 0.666666667, 0.285714286, 0.5625),
}

# Doench et al. (2016) CFD PAM activity for the PAM's final two bases; 1.0 for ambiguous/unlisted.
CFD_PAM_SCORES: dict[str, float] = {
    "AA": 0.0, "AC": 0.0, "AG": 0.259259259, "AT": 0.0,
    "CA": 0.0, "CC": 0.0, "CG": 0.107142857, "CT": 0.0,
    "GA": 0.069444444, "GC": 0.022222222, "GG": 1.0, "GT": 0.016129032,
    "TA": 0.0, "TC": 0.0, "TG": 0.038961039, "TT": 0.0,
}


def compute_mit_score(mismatch_positions_1based: list[int], spacer_length: int) -> float:
    """Compute Hsu et al. (2013) position-weighted MIT off-target score in [0.0, 1.0]."""
    m = len(mismatch_positions_1based)
    if m == 0:
        return 1.0
    prod = 1.0
    for pos in mismatch_positions_1based:
        # Anchor alignment to the 3' PAM-proximal seed end for 18-25 nt spacers
        idx20 = max(0, min(19, 20 - (spacer_length - pos + 1)))
        prod *= 1.0 - MIT_MISMATCH_WEIGHTS_20[idx20]
    if m == 1:
        return round(prod, 6)
    mean_dist = (mismatch_positions_1based[-1] - mismatch_positions_1based[0]) / (m - 1)
    damping = 1.0 / (((19.0 - min(19.0, mean_dist)) / 19.0) * 4.0 + 1.0)
    density = 1.0 / (m * m)
    return round(prod * damping * density, 6)


# Wild-type SpCas9 PAM patterns for which Doench et al. (2016) CFD PAM activity weights apply.
CFD_WT_SPCAS9_PAM_PATTERNS = frozenset({"NGG", "NRG"})


def _is_wt_spcas9_cfd_pam(pam_pattern: str | None) -> bool:
    if pam_pattern is None:
        return True
    return pam_pattern.strip().upper() in CFD_WT_SPCAS9_PAM_PATTERNS


def compute_cfd_score(
    spacer: str,
    site_sequence: str,
    pam_sequence: str,
    *,
    pam_pattern: str | None = None,
) -> float:
    """Compute the Doench et al. (2016) CFD score in [0.0, 1.0] for one aligned off-target site.

    The CFD table is only defined for 20 guide positions. For 18-25 nt spacers the table is anchored
    at the PAM-proximal end; positions falling outside the published 20 (possible above 20 nt) are
    treated as unpenalized (1.0). Wild-type SpCas9 PAM weights (`CFD_PAM_SCORES`) are applied only
    when `pam_pattern` is None or a wild-type SpCas9 pattern (`NGG`, `NRG`); for engineered or
    ortholog PAMs (`NGN`, `NRN`, `NNGRRT`, etc.) the PAM weight is 1.0 so non-NGG sites are not
    collapsed to zero by wild-type SpCas9 PAM penalties.
    """
    penalty = 1.0
    spacer_length = len(spacer)
    for pos, (guide_base, site_base) in enumerate(zip(spacer, site_sequence), start=1):
        if guide_base == site_base:
            continue
        table_index = 20 - (spacer_length - pos + 1)
        if not 0 <= table_index <= 19:
            continue
        dna_base = COMPLEMENT.get(site_base)
        row = CFD_MISMATCH_PENALTIES.get(("U" if guide_base == "T" else guide_base, dna_base or ""))
        if row is None:
            continue
        penalty *= row[table_index]
    if _is_wt_spcas9_cfd_pam(pam_pattern):
        pam_weight = CFD_PAM_SCORES.get(pam_sequence.upper()[-2:], 1.0)
    else:
        pam_weight = 1.0
    return round(penalty * pam_weight, 6)


def parse_fasta(text: str) -> dict[str, str]:
    """Parse a simple FASTA string into {record_name: ACGT_sequence}."""
    records: dict[str, list[str]] = {}
    current: str | None = None
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        if line.startswith(">"):
            header = line[1:].strip().split()[0] if line[1:].strip() else f"record_{len(records) + 1}"
            if header in records:
                raise ValueError(f"Duplicate FASTA record header: {header}")
            current = header
            records[current] = []
        else:
            if current is None:
                current = "sequence_1"
                records[current] = []
            records[current].append(line)
    if not records:
        raise ValueError("FASTA input contains no sequences")
    return {name: _normalize_sequence("".join(parts)) for name, parts in records.items()}


def load_fasta(path: str | Path) -> dict[str, str]:
    return parse_fasta(Path(path).read_text(encoding="utf-8"))


def _classify_risk(total_mm: int, seed_mm: int) -> str:
    if total_mm == 0:
        return "exact_match"
    if seed_mm == 0 and total_mm <= 2:
        return "high_risk_seed_match"
    if seed_mm <= 1 and total_mm <= 3:
        return "moderate_risk"
    if seed_mm == 0:
        return "low_risk_distal_mismatches"
    return "low_risk_seed_disrupted"


def _validate_scan_inputs(protospacer: str, pam: str, max_mismatches: int, seed_length: int, score_model: str) -> tuple[str, str]:
    spacer = _normalize_sequence(protospacer)
    if not (18 <= len(spacer) <= 25):
        raise ValueError("protospacer length must be between 18 and 25 nt")
    pam_clean = pam.strip().upper()
    if not pam_clean or any(ch not in IUPAC_MAP for ch in pam_clean):
        raise ValueError(f"Invalid IUPAC PAM pattern: {pam!r}")
    if type(max_mismatches) is not int or not (0 <= max_mismatches <= 6):
        raise ValueError("max_mismatches must be an integer between 0 and 6")
    if type(seed_length) is not int or not (1 <= seed_length <= len(spacer)):
        raise ValueError(f"seed_length must be an integer between 1 and {len(spacer)}")
    if score_model not in SCORE_MODELS:
        raise ValueError(f"score_model must be one of {', '.join(SCORE_MODELS)}")
    return spacer, pam_clean


def score_site(
    spacer: str,
    site_sequence: str,
    *,
    pam_sequence: str,
    reference: str,
    strand: str,
    forward_span: list[int],
    pam_forward_span: list[int],
    seed_start_1based: int,
    max_mismatches: int,
    score_model: str,
    pam_pattern: str | None = None,
) -> dict[str, Any] | None:
    """Score one PAM-matched, already-oriented site; return None above the mismatch cutoff.

    Shared by the brute-force local scan and the seed-indexed genome scan so both emit
    field-identical records for the same bytes.
    """
    mismatch_positions = [i + 1 for i, (a, b) in enumerate(zip(spacer, site_sequence)) if a != b]
    total_mm = len(mismatch_positions)
    if total_mm > max_mismatches:
        return None
    seed_mm = sum(1 for pos in mismatch_positions if pos >= seed_start_1based)
    distal_mm = total_mm - seed_mm
    alignment = "".join("." if a == b else b for a, b in zip(spacer, site_sequence))
    win_slice = site_sequence[3:8]
    hit: dict[str, Any] = {
        "reference": reference,
        "strand": strand,
        "site_sequence": site_sequence,
        "alignment_vs_spacer": alignment,
        "pam": pam_sequence,
        "forward_span": forward_span,
        "pam_forward_span": pam_forward_span,
        "total_mismatches": total_mm,
        "seed_mismatches": seed_mm,
        "distal_mismatches": distal_mm,
        "mismatch_positions": mismatch_positions,
        "mit_score": compute_mit_score(mismatch_positions, len(spacer)),
        "window_4_8_has_a": "A" in win_slice,
        "window_4_8_has_c": "C" in win_slice,
        "risk_tier": _classify_risk(total_mm, seed_mm),
    }
    if score_model in ("cfd", "both"):
        hit["cfd_score"] = compute_cfd_score(spacer, site_sequence, pam_sequence, pam_pattern=pam_pattern)
    return hit


def _hit_sort_key(hit: dict[str, Any]) -> tuple[Any, ...]:
    return (
        hit["total_mismatches"],
        -hit["mit_score"],
        -hit.get("cfd_score", 0.0),
        hit["seed_mismatches"],
        hit["reference"],
        hit["forward_span"][0],
        hit["strand"],
    )


def _summarize(hits: list[dict[str, Any]], score_model: str) -> dict[str, Any]:
    tier_counts: dict[str, int] = {}
    for hit in hits:
        tier_counts[hit["risk_tier"]] = tier_counts.get(hit["risk_tier"], 0) + 1
    offtarget_mit_sum = sum(h["mit_score"] for h in hits if h["total_mismatches"] > 0)
    summary: dict[str, Any] = {
        "total_hits": len(hits),
        "local_specificity_score": round(100.0 / (1.0 + offtarget_mit_sum), 2),
        "offtarget_hits_with_window_a": sum(1 for h in hits if h["total_mismatches"] > 0 and h["window_4_8_has_a"]),
        "offtarget_hits_with_window_c": sum(1 for h in hits if h["total_mismatches"] > 0 and h["window_4_8_has_c"]),
        "counts_by_risk_tier": dict(sorted(tier_counts.items())),
    }
    if score_model in ("cfd", "both"):
        offtarget_cfd_sum = sum(h["cfd_score"] for h in hits if h["total_mismatches"] > 0)
        summary["cfd_specificity_score"] = round(100.0 / (1.0 + offtarget_cfd_sum), 2)
    return summary


def _scan_reference_map(
    spacer: str,
    ref_map: dict[str, str],
    *,
    pam_clean: str,
    max_mismatches: int,
    seed_length: int,
    score_model: str,
) -> list[dict[str, Any]]:
    p_len = len(spacer)
    pam_len = len(pam_clean)
    seed_start_1based = p_len - seed_length + 1
    hits: list[dict[str, Any]] = []
    for ref_name, ref_seq in ref_map.items():
        ref_len = len(ref_seq)
        rc_ref = reverse_complement(ref_seq)
        for strand, scan_seq in (("+", ref_seq), ("-", rc_ref)):
            for p_start in range(0, ref_len - p_len - pam_len + 1):
                p_end = p_start + p_len
                pam_seq = scan_seq[p_end : p_end + pam_len]
                if not _matches_iupac(pam_seq, pam_clean):
                    continue
                if strand == "+":
                    fwd_span = [p_start + 1, p_end]
                    pam_span = [p_end + 1, p_end + pam_len]
                else:
                    fwd_span = [ref_len - p_end + 1, ref_len - p_start]
                    pam_span = [ref_len - (p_end + pam_len) + 1, ref_len - p_end]
                hit = score_site(
                    spacer,
                    scan_seq[p_start:p_end],
                    pam_sequence=pam_seq,
                    reference=ref_name,
                    strand=strand,
                    forward_span=fwd_span,
                    pam_forward_span=pam_span,
                    seed_start_1based=seed_start_1based,
                    max_mismatches=max_mismatches,
                    score_model=score_model,
                    pam_pattern=pam_clean,
                )
                if hit is not None:
                    hits.append(hit)
    hits.sort(key=_hit_sort_key)
    return hits


def scan_offtargets(
    protospacer: str,
    *,
    references: dict[str, str] | str,
    pam: str = "NGG",
    max_mismatches: int = 4,
    seed_length: int = 8,
    score_model: str = "mit",
) -> dict[str, Any]:
    """Scan local reference sequences for PAM-matched sites within `max_mismatches` of `protospacer`.

    The default `score_model="mit"` output is byte-compatible with the original local scanner;
    `cfd`/`both` append a CFD score per hit and report the selected model.
    """
    spacer, pam_clean = _validate_scan_inputs(protospacer, pam, max_mismatches, seed_length, score_model)

    if isinstance(references, str):
        ref_map = {"reference": _normalize_sequence(references)}
    else:
        if not references:
            raise ValueError("references cannot be empty")
        ref_map = {str(k): _normalize_sequence(v) for k, v in references.items()}

    hits = _scan_reference_map(
        spacer,
        ref_map,
        pam_clean=pam_clean,
        max_mismatches=max_mismatches,
        seed_length=seed_length,
        score_model=score_model,
    )
    report: dict[str, Any] = {
        "schema_id": SCHEMA_ID,
        "in_silico_only": True,
        "scope": "local_reference_scan_not_whole_genome",
        "protospacer": spacer,
        "pam_pattern": pam_clean,
        "max_mismatches": max_mismatches,
        "seed_length": seed_length,
    }
    if score_model != "mit":
        report["score_model"] = score_model
    if score_model in ("cfd", "both"):
        report["cfd_pam_model"] = "spcas9_wt_ngg" if _is_wt_spcas9_cfd_pam(pam_clean) else "spcas9_wt_ngg_inapplicable"
    report.update(
        {
            "references_scanned": {name: len(seq) for name, seq in ref_map.items()},
            "hits": hits,
            "summary": _summarize(hits, score_model),
            "notes": [
                "Scans only the supplied reference sequences for PAM-matched ungapped mismatches with Hsu et al. (2013) MIT position weights; local_specificity_score is bounded to the supplied references and does not replace whole-genome Cas-OFFinder, CHANGE-seq, or Cas-independent DNA/RNA off-target assays.",
            ],
        }
    )
    if score_model in ("cfd", "both"):
        if _is_wt_spcas9_cfd_pam(pam_clean):
            report["notes"].append(
                "CFD scores use Doench et al. (2016) Supplementary Table 19 percent-active mismatch penalties multiplied by the final-two-base PAM activity; CFD is undefined for bulges/indels and remains in-silico."
            )
        else:
            report["notes"].append(
                f"CFD scores use Doench et al. (2016) mismatch penalties with pam_weight=1.0 because wild-type SpCas9 NGG PAM weights are inapplicable to PAM pattern {pam_clean!r}; CFD is undefined for bulges/indels and remains in-silico."
            )
    return report


def scan_indexed_reference(
    protospacer: str,
    *,
    genome_fasta: str | Path,
    index_cache: str | Path,
    pam: str = "NGG",
    max_mismatches: int = 4,
    seed_length: int = 8,
    score_model: str = "both",
    build: bool = False,
    verify_source: bool = True,
    verify_index: bool = False,
    block_size: int = 1 << 20,
    chunk_count: int | None = None,
) -> dict[str, Any]:
    """Stream a genome FASTA through a seed index and score PAM-adjacent candidate sites.

    Every possibly qualifying site is recovered by a pigeonhole chunk lookup: with at most
    `m` mismatches across `m + 1` fixed spacer chunks, at least one chunk is exact. Candidate
    scoring then reuses the same per-site scorer as `scan_offtargets`.

    `verify_source` re-hashes the FASTA against the index source digest (the CLI flag arrives in a
    later wave); `verify_index=True` additionally re-checks the stored row counts, re-hashes the
    stored site and seed rows, and reports `index_verified`. The default is off to keep
    whole-genome scans cheap.
    """
    spacer, pam_clean = _validate_scan_inputs(protospacer, pam, max_mismatches, seed_length, score_model)
    cache_path = Path(index_cache)
    fasta_path = Path(genome_fasta)
    if build:
        missing = True
    else:
        missing = not cache_path.exists()
    if missing:
        build_kwargs: dict[str, Any] = {"pam": pam_clean, "spacer_length": len(spacer), "block_size": block_size}
        if chunk_count is not None:
            build_kwargs["chunk_count"] = chunk_count
        build_index(fasta_path, cache_path, **build_kwargs)

    meta = index_metadata(cache_path)
    if meta["pam"] != pam_clean:
        raise ValueError(f"Index PAM {meta['pam']!r} does not match requested PAM {pam_clean!r}")
    if meta["spacer_length"] != len(spacer):
        raise ValueError(f"Index spacer length {meta['spacer_length']} does not match protospacer length {len(spacer)}")
    if verify_source and not build:
        verify_index_source(cache_path, fasta_path)
    if verify_index:
        verify_index_digest(cache_path)

    seed_start_1based = len(spacer) - seed_length + 1
    hits: list[dict[str, Any]] = []
    candidate_sites = 0
    seed_queries = 0
    stats = {"seed_rows_fetched": 0, "duplicate_seed_rows": 0}
    connection = sqlite3.connect(readonly_uri(cache_path), uri=True)
    try:
        for row in iter_candidate_rows(connection, spacer, max_mismatches=max_mismatches, stats=stats):
            candidate_sites += 1
            hit = score_site(
                spacer,
                row["site"],
                pam_sequence=row["pam"],
                reference=row["record"],
                strand=row["strand"],
                forward_span=[row["start"], row["end"]],
                pam_forward_span=[row["pam_start"], row["pam_end"]],
                seed_start_1based=seed_start_1based,
                max_mismatches=max_mismatches,
                score_model=score_model,
                pam_pattern=pam_clean,
            )
            if hit is not None:
                hits.append(hit)
        seed_queries = max_mismatches + 1
    finally:
        connection.close()

    pad = len(spacer) + len(pam_clean)
    positions_both_strands = 2 * sum(max(0, length - pad + 1) for length in meta["record_lengths"].values())
    hits.sort(key=_hit_sort_key)
    report: dict[str, Any] = {
        "schema_id": INDEX_SCHEMA_ID,
        "in_silico_only": True,
        "scope": "indexed_reference_genome_scan",
        "protospacer": spacer,
        "pam_pattern": pam_clean,
        "max_mismatches": max_mismatches,
        "seed_length": seed_length,
        "score_model": score_model,
        **({"cfd_pam_model": "spcas9_wt_ngg" if _is_wt_spcas9_cfd_pam(pam_clean) else "spcas9_wt_ngg_inapplicable"} if score_model in ("cfd", "both") else {}),
        "references_scanned": dict(sorted(meta["record_lengths"].items())),
        "index_verified": verify_index,
        "index": {
            "format": INDEX_FORMAT,
            "cache_path": str(cache_path),
            "index_digest": meta["index_digest"],
            "source_digest": meta["source_digest"],
            "record_count": len(meta["record_lengths"]),
            "reference_bases": sum(meta["record_lengths"].values()),
            "indexed_pam_sites": meta["site_count"],
            "seedless_site_count": meta["seedless_site_count"],
            "seed_rows": meta["seed_count"],
            "seed_queries": seed_queries,
            "seed_rows_fetched": stats["seed_rows_fetched"],
            "duplicate_seed_rows": stats["duplicate_seed_rows"],
            "seed_lookup_rows": stats["seed_rows_fetched"],
            "candidate_sites_examined": candidate_sites,
            "positions_both_strands": positions_both_strands,
            "candidate_fraction_of_positions": round(candidate_sites / positions_both_strands, 6) if positions_both_strands else None,
        },
        "hits": hits,
        "summary": _summarize(hits, score_model),
        "notes": [
            "Seed-indexed candidate scan over every supplied FASTA record and both strands; only PAM-adjacent sites enter the index and no seed-recoverable hit is dropped (mismatch chunks are pigeonhole-complete). Indexed-reference specificity remains bounded and is not a whole-genome Cas-OFFinder parity guarantee.",
            "Still in-silico: no chromatin context, no bulges/indels, no Cas-independent DNA/RNA deamination, and no wet-lab or CHANGE-seq validation; candidate prioritization only.",
        ],
    }
    if score_model in ("cfd", "both"):
        if _is_wt_spcas9_cfd_pam(pam_clean):
            report["notes"].append(
                "CFD scores use Doench et al. (2016) Supplementary Table 19 percent-active mismatch penalties multiplied by the final-two-base PAM activity; CFD is undefined for bulges/indels."
            )
        else:
            report["notes"].append(
                f"CFD scores use Doench et al. (2016) mismatch penalties with pam_weight=1.0 because wild-type SpCas9 NGG PAM weights are inapplicable to PAM pattern {pam_clean!r}; CFD is undefined for bulges/indels."
            )
    return report
