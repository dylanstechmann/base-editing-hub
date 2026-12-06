"""Reversible non-DNA-mutating editing analyzers: ADAR RNA base editing and CRISPRi/a promoters."""

from __future__ import annotations

from typing import Any, Sequence

from baseevidence.site_analysis import (
    EDITOR_PRESETS,
    STANDARD_CODON_TABLE,
    _matches_iupac,
    _normalize_sequence,
    reverse_complement,
)

ADAR_SCHEMA_ID = "baseevidence-adar-analysis/1"
PROMOTER_SCHEMA_ID = "baseevidence-promoter-analysis/1"

RNA_COMPLEMENT: dict[str, str] = {"A": "U", "U": "A", "C": "G", "G": "C"}

# Nearest-neighbor ADAR1/ADAR2 preference weights (5'-U > A > C >> G; 3'-G > C ~ A > U)
ADAR_5P_SCORE: dict[str | None, float] = {"U": 1.0, "A": 0.75, "C": 0.60, "G": 0.15, None: 0.50}
ADAR_3P_SCORE: dict[str | None, float] = {"G": 1.0, "C": 0.75, "A": 0.70, "U": 0.55, None: 0.50}

PROMOTER_WINDOWS: dict[str, dict[str, tuple[int, int]]] = {
    "crispri": {"eligible": (-50, 300), "peak": (25, 75)},
    "crispra": {"eligible": (-400, -50), "peak": (-200, -75)},
}


def _normalize_rna(sequence: str) -> str:
    if not isinstance(sequence, str):
        raise ValueError("sequence must be a string")
    cleaned = "".join(sequence.split()).upper().replace("T", "U")
    if not cleaned:
        raise ValueError("sequence must be nonempty")
    invalid = sorted({ch for ch in cleaned if ch not in RNA_COMPLEMENT})
    if invalid:
        raise ValueError(f"RNA sequence contains invalid characters: {', '.join(invalid)}")
    return cleaned


def _rna_codon_impact(rna_seq: str, frame: int, position_1based: int) -> dict[str, Any] | None:
    idx = position_1based - 1
    if idx < frame:
        return None
    codon_start = frame + ((idx - frame) // 3) * 3
    if codon_start + 3 > len(rna_seq):
        return None
    ref_codon = rna_seq[codon_start : codon_start + 3]
    offset = idx - codon_start
    alt_codon = ref_codon[:offset] + "G" + ref_codon[offset + 1 :]
    ref_aa = STANDARD_CODON_TABLE[ref_codon.replace("U", "T")]
    alt_aa = STANDARD_CODON_TABLE[alt_codon.replace("U", "T")]
    if ref_aa == alt_aa:
        consequence = "synonymous"
    elif alt_aa == "*":
        consequence = "nonsense"
    elif ref_aa == "*":
        consequence = "stop_loss"
    else:
        consequence = "missense"
    return {
        "codon_span": [codon_start + 1, codon_start + 3],
        "ref_codon": ref_codon,
        "alt_codon": alt_codon,
        "ref_aa": ref_aa,
        "alt_aa": alt_aa,
        "consequence": consequence,
    }


def _adar_score(up: str | None, down: str | None) -> tuple[float, str]:
    score = round(0.65 * ADAR_5P_SCORE[up] + 0.35 * ADAR_3P_SCORE[down], 3)
    if score >= 0.75:
        tier = "favorable"
    elif score >= 0.45:
        tier = "moderate"
    else:
        tier = "disfavored"
    return score, tier


def analyze_adar_rna(
    sequence: str,
    *,
    position: int,
    duplex_half_window: int = 15,
    frame: int | None = None,
    coding_strand: str = "+",
    shield_bystanders: bool = False,
) -> dict[str, Any]:
    """Evaluate an mRNA adenosine for reversible ADAR A->I(G) RNA base editing."""
    raw_rna = _normalize_rna(sequence)
    if type(position) is not int or position < 1 or position > len(raw_rna):
        raise ValueError(f"position must be an integer between 1 and {len(raw_rna)}")
    if coding_strand not in ("+", "-"):
        raise ValueError("coding_strand must be '+' or '-'")
    if type(shield_bystanders) is not bool:
        raise ValueError("shield_bystanders must be a boolean")
    if type(duplex_half_window) is not int or not (5 <= duplex_half_window <= 50):
        raise ValueError("duplex_half_window must be an integer between 5 and 50")
    if frame is not None and (type(frame) is not int or frame not in (0, 1, 2)):
        raise ValueError("frame must be 0, 1, or 2 when specified")

    if coding_strand == "+":
        rna = raw_rna
        tx_pos = position
    else:
        rna = "".join(RNA_COMPLEMENT[b] for b in reversed(raw_rna))
        tx_pos = len(raw_rna) - position + 1

    if rna[tx_pos - 1] != "A":
        raise ValueError(
            f"ADAR RNA editing targets adenosine ('A') on the '{coding_strand}' coding transcript; "
            f"base at transcript position {tx_pos} (input pos {position}) is '{rna[tx_pos - 1]}'"
        )

    idx = tx_pos - 1
    up = rna[idx - 1] if idx > 0 else None
    down = rna[idx + 1] if idx + 1 < len(rna) else None
    triplet = (up or "-") + "A" + (down or "-")
    score, tier = _adar_score(up, down)

    win_start = max(0, idx - duplex_half_window)
    win_end = min(len(rna), idx + duplex_half_window + 1)
    sense_window = rna[win_start:win_end]

    # Build complementary antisense arRNA (5'->3') with an A-C mismatch opposite the target adenosine
    arrna_unshielded_chars = [RNA_COMPLEMENT[b] for b in reversed(sense_window)]
    target_in_sense = idx - win_start
    arrna_target_idx = (len(sense_window) - 1) - target_in_sense
    arrna_unshielded_chars[arrna_target_idx] = "C"
    arrna_unshielded = "".join(arrna_unshielded_chars)
    arrna_chars = list(arrna_unshielded_chars)

    bystanders: list[dict[str, Any]] = []
    shielded_positions: list[int] = []
    for pos0 in range(win_start, win_end):
        if pos0 == idx or rna[pos0] != "A":
            continue
        b_up = rna[pos0 - 1] if pos0 > 0 else None
        b_down = rna[pos0 + 1] if pos0 + 1 < len(rna) else None
        b_score, b_tier = _adar_score(b_up, b_down)
        shielded = False
        if shield_bystanders and b_tier != "disfavored":
            b_arrna_idx = (len(sense_window) - 1) - (pos0 - win_start)
            arrna_chars[b_arrna_idx] = "G"
            shielded = True
            shielded_positions.append(pos0 + 1)
        b_entry: dict[str, Any] = {
            "position": pos0 + 1,
            "offset_from_target": pos0 - idx,
            "triplet_context": (b_up or "-") + "A" + (b_down or "-"),
            "preference_score": b_score,
            "preference_tier": b_tier,
            "shielded_with_ag_mismatch": shielded,
            "mitigation_hint": "Place an A-G mismatch in the antisense arRNA opposite high-risk bystanders." if b_tier != "disfavored" else "5'-G context naturally lowers bystander deamination.",
        }
        if frame is not None:
            b_entry["codon_impact"] = _rna_codon_impact(rna, frame, pos0 + 1)
        bystanders.append(b_entry)

    arrna_seq = "".join(arrna_chars)
    codon_impact = _rna_codon_impact(rna, frame, tx_pos) if frame is not None else None

    return {
        "schema_id": ADAR_SCHEMA_ID,
        "in_silico_only": True,
        "reversible_rna_level": True,
        "sequence_length": len(rna),
        "position": position,
        "transcript_position": tx_pos,
        "coding_strand": coding_strand,
        "triplet_context": triplet,
        "upstream_5p_base": up,
        "downstream_3p_base": down,
        "preference_score": score,
        "preference_tier": tier,
        "duplex_window_span": [win_start + 1, win_end],
        "sense_window_rna": sense_window,
        "arrna_sequence": arrna_seq,
        "arrna_unshielded_sequence": arrna_unshielded,
        "arrna_flip_base": "C",
        "arrna_target_index_0based": arrna_target_idx,
        "shield_bystanders": shield_bystanders,
        "shielded_bystander_positions": shielded_positions,
        "codon_impact": codon_impact,
        "bystander_count": len(bystanders),
        "bystanders": bystanders,
        "notes": [
            "ADAR edits mRNA A->I (read as G) transiently without altering genomic DNA; effect reverses naturally with transcript turnover.",
            "Nearest-neighbor scoring reflects canonical 5'-U/A/C >> 5'-G ADAR preference; dsRNA secondary structure and endogenous ADAR expression require separate assessment.",
        ],
    }


def analyze_promoter_crispri_a(
    sequence: str,
    *,
    tss_position: int,
    mode: str = "crispri",
    gene_strand: str = "+",
    editors: Sequence[str] = ("spcas9_ngg", "spg_ngn"),
) -> dict[str, Any]:
    """Scan a promoter sequence for reversible CRISPRi (dCas9-KRAB/CRISPRoff) or CRISPRa TSS-window sites."""
    seq = _normalize_sequence(sequence)
    if type(tss_position) is not int or tss_position < 1 or tss_position > len(seq):
        raise ValueError(f"tss_position must be an integer between 1 and {len(seq)}")
    mode_norm = mode.strip().lower()
    if mode_norm not in PROMOTER_WINDOWS:
        raise ValueError("mode must be 'crispri' or 'crispra'")
    if gene_strand not in ("+", "-"):
        raise ValueError("gene_strand must be '+' or '-'")

    selected_names = list(editors)
    if not selected_names:
        raise ValueError("editors cannot be empty")
    unknown = [name for name in selected_names if name not in EDITOR_PRESETS]
    if unknown:
        raise ValueError(f"Unknown editor preset(s): {', '.join(unknown)}")

    elig_min, elig_max = PROMOTER_WINDOWS[mode_norm]["eligible"]
    peak_min, peak_max = PROMOTER_WINDOWS[mode_norm]["peak"]
    peak_center = (peak_min + peak_max) / 2.0

    seq_len = len(seq)
    rc_seq = reverse_complement(seq)
    candidates: list[dict[str, Any]] = []

    for strand, scan_seq in (("+", seq), ("-", rc_seq)):
        for name in selected_names:
            preset = EDITOR_PRESETS[name]
            p_len = preset.protospacer_length
            pam_len = len(preset.pam)
            for p_start in range(0, seq_len - p_len - pam_len + 1):
                p_end = p_start + p_len
                pam_seq = scan_seq[p_end : p_end + pam_len]
                if not _matches_iupac(pam_seq, preset.pam):
                    continue
                if strand == "+":
                    fwd_start, fwd_end = p_start + 1, p_end
                    pam_span = [p_end + 1, p_end + pam_len]
                else:
                    fwd_start, fwd_end = seq_len - p_end + 1, seq_len - p_start
                    pam_span = [seq_len - (p_end + pam_len) + 1, seq_len - p_end]

                midpoint = (fwd_start + fwd_end) / 2.0
                signed_dist = round(midpoint - tss_position if gene_strand == "+" else tss_position - midpoint, 1)
                if not (elig_min <= signed_dist <= elig_max):
                    continue

                protospacer = scan_seq[p_start:p_end]
                gc = round(sum(1 for b in protospacer if b in ("G", "C")) / p_len, 4)
                gc_optimal = 0.40 <= gc <= 0.70
                has_pol3 = "TTTT" in protospacer
                in_peak = peak_min <= signed_dist <= peak_max

                candidates.append(
                    {
                        "editor": preset.name,
                        "cas_scaffold": preset.cas_scaffold,
                        "strand": strand,
                        "protospacer": protospacer,
                        "pam": pam_seq,
                        "pam_pattern": preset.pam,
                        "protospacer_forward_span": [fwd_start, fwd_end],
                        "pam_forward_span": pam_span,
                        "distance_from_tss": signed_dist,
                        "in_optimal_peak": in_peak,
                        "gc_fraction": gc,
                        "gc_optimal": gc_optimal,
                        "has_pol3_terminator": has_pol3,
                    }
                )

    candidates.sort(
        key=lambda c: (
            0 if c["in_optimal_peak"] else 1,
            1 if c["has_pol3_terminator"] else 0,
            0 if c["gc_optimal"] else 1,
            0 if c["editor"] == "spcas9_ngg" else 1,
            abs(c["distance_from_tss"] - peak_center),
            c["protospacer_forward_span"][0],
        )
    )

    return {
        "schema_id": PROMOTER_SCHEMA_ID,
        "in_silico_only": True,
        "reversible_epigenetic_level": True,
        "mode": mode_norm,
        "gene_strand": gene_strand,
        "sequence_length": seq_len,
        "tss_position": tss_position,
        "eligible_window_relative_to_tss": [elig_min, elig_max],
        "optimal_peak_relative_to_tss": [peak_min, peak_max],
        "editors_checked": selected_names,
        "candidates": candidates,
        "summary": {
            "total_candidates": len(candidates),
            "optimal_peak_candidates": sum(1 for c in candidates if c["in_optimal_peak"] and not c["has_pol3_terminator"]),
        },
        "notes": [
            "CRISPRi (dCas9-KRAB / CRISPRoff) and CRISPRa (dCas9-VP64/p300) modulate transcription without cutting or mutating genomic DNA.",
            "Nucleosome occupancy, alternative TSS usage, and delivery kinetics require separate chromatin and experimental evaluation.",
        ],
    }
