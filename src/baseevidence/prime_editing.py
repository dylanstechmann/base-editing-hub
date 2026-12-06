"""In-silico Prime Editing (pegRNA PBS/RTT and PE3/PE3b nick) geometry analyzer."""

from __future__ import annotations

from typing import Any, Sequence

from baseevidence.site_analysis import (
    COMPLEMENT,
    EDITOR_PRESETS,
    _codon_impact,
    _matches_iupac,
    _normalize_sequence,
    reverse_complement,
)
from baseevidence.thermo import calculate_duplex_tm_c

SCHEMA_ID = "baseevidence-prime-analysis/1"
PRIME_EDITORS = ("spcas9_ngg", "spg_ngn", "spry_nrn")

# Structured 3' epegRNA motifs (DNA alphabet 5'->3', Nelson et al., Nat Biotechnol 2022)
EPEG_MOTIFS: dict[str, str] = {
    "tevopreQ1": "CGCGGTTCTATCTAGTTACGCGTTAAACCAACTAGAA",
    "mpknot": "GGGTCAGGAGCCCCCCCCCTGAACCCAGGATAACCCTCAAAGTCGGGG",
}

EPEG_CANDIDATE_LINKERS: tuple[str, ...] = (
    "ATCGATGC", "CTAGCTAG", "GCTAGCTA", "TGCATGCA",
    "ACGTACGT", "GTACGTAC", "CGTACGTA", "TACGTACG",
    "AACCTTGG", "CCAAGGTT", "GGTTCCAA", "TTGGAACC",
    "AGTCAGTC", "CTGACTGA", "GACTGACT", "TCAGTCAG",
    "ACTGGCTA", "CAGTCTGA", "GTCAGACT", "TGACAGTC",
    "CACTTGAG", "GTGAACTC", "AGACCATG", "TCTGGTAC",
)


def _max_revcomp_match(query: str, subject: str) -> int:
    """Return the longest contiguous Watson-Crick complementary run between query and subject."""
    best = 0
    q_len = len(query)
    for start in range(q_len):
        for end in range(q_len, start + best, -1):
            if reverse_complement(query[start:end]) in subject:
                best = end - start
                break
    return best


def _select_epeg_linker(pbs_sequence: str, protospacer: str, motif_seq: str) -> tuple[str, int, int]:
    """Select an 8-nt linker minimizing Watson-Crick pairing with PBS (first) and protospacer."""
    best_key: tuple[int, int, int, int] | None = None
    best_result = (EPEG_CANDIDATE_LINKERS[0], 0, 0)
    for idx, linker in enumerate(EPEG_CANDIDATE_LINKERS):
        pbs_mm = _max_revcomp_match(linker, pbs_sequence)
        sp_mm = _max_revcomp_match(linker, protospacer)
        pol3 = 1 if "TTTT" in (pbs_sequence[-3:] + linker + motif_seq[:3]) else 0
        key = (pbs_mm, sp_mm, pol3, idx)
        if best_key is None or key < best_key:
            best_key = key
            best_result = (linker, pbs_mm, sp_mm)
    return best_result


def _gc_fraction(seq: str) -> float:
    return round(sum(1 for b in seq if b in ("G", "C")) / len(seq), 4) if seq else 0.0


def _classify_prime_edit(ref: str, alt: str) -> str:
    if alt == "":
        return "deletion"
    if len(alt) > 1:
        return "insertion_or_replacement"
    if (ref, alt) in {("A", "G"), ("G", "A"), ("C", "T"), ("T", "C")}:
        return "transition"
    return "transversion"


def _find_pe3_nicks(
    opp_seq: str,
    *,
    seq_len: int,
    primary_strand: str,
    primary_nick_fwd: int,
    target_fwd_pos: int,
    pam_pattern: str,
    protospacer_length: int,
    min_offset: int = 40,
    max_offset: int = 90,
) -> list[dict[str, Any]]:
    """Find opposite-strand Cas9 nicking guides within PE3 distance (+40..+90 or -90..-40 bp)."""
    pam_len = len(pam_pattern)
    opp_strand = "-" if primary_strand == "+" else "+"
    guides: list[dict[str, Any]] = []

    for p_start in range(0, seq_len - protospacer_length - pam_len + 1):
        p_end = p_start + protospacer_length
        pam_seq = opp_seq[p_end : p_end + pam_len]
        if not _matches_iupac(pam_seq, pam_pattern):
            continue
        # H840A/D10A nick sits 3 bp upstream of PAM (between protospacer pos 17 and 18)
        nick_left_idx = p_start + protospacer_length - 4  # 0-based pos 17 (last base before nick)
        if opp_strand == "+":
            nick_fwd = nick_left_idx + 1
            proto_span = [p_start + 1, p_end]
            pam_span = [p_end + 1, p_end + pam_len]
        else:
            nick_fwd = seq_len - nick_left_idx
            proto_span = [seq_len - p_end + 1, seq_len - p_start]
            pam_span = [seq_len - (p_end + pam_len) + 1, seq_len - p_end]

        offset = nick_fwd - primary_nick_fwd
        if primary_strand == "-":
            offset = -offset
        overlaps_edit = proto_span[0] <= target_fwd_pos <= proto_span[1] or pam_span[0] <= target_fwd_pos <= pam_span[1]
        if not (min_offset <= abs(offset) <= max_offset) and not overlaps_edit:
            continue

        protospacer = opp_seq[p_start:p_end]
        guides.append(
            {
                "strand": opp_strand,
                "protospacer": protospacer,
                "pam": pam_seq,
                "nick_forward_position": nick_fwd,
                "nick_offset_from_primary": offset,
                "protospacer_forward_span": proto_span,
                "pam_forward_span": pam_span,
                "pe3_class": "pe3b_edit_overlapping" if overlaps_edit else "pe3_standard",
            }
        )

    guides.sort(key=lambda g: (0 if g["pe3_class"] == "pe3b_edit_overlapping" else 1, abs(abs(g["nick_offset_from_primary"]) - 60), g["nick_forward_position"]))
    return guides[:6]


def _find_silent_helper_mutations(
    seq: str,
    *,
    position: int,
    frame: int,
    coding_strand: str,
    strand: str,
    nick_right: int,
    rtt_end: int,
    pam_seq: str,
    pam_pattern: str,
    pam_fwd_span: list[int],
) -> list[dict[str, Any]]:
    """Find synonymous substitutions inside the RTT window that disrupt the PAM or evade MMR (<=5 bp from target)."""
    seq_len = len(seq)
    if strand == "+":
        rtt_fwd_positions = range(nick_right + 1, rtt_end + 1)
    else:
        rtt_fwd_positions = range(seq_len - rtt_end + 1, seq_len - nick_right + 1)

    pam_start, pam_end = pam_fwd_span
    helpers: list[dict[str, Any]] = []

    for fwd_pos in rtt_fwd_positions:
        if fwd_pos == position:
            continue
        in_pam = pam_start <= fwd_pos <= pam_end
        dist = abs(fwd_pos - position)
        if not in_pam and dist > 5:
            continue
        orig_base = seq[fwd_pos - 1]
        for cand_base in ("A", "C", "G", "T"):
            if cand_base == orig_base:
                continue
            impacts = _codon_impact(seq, frame, {fwd_pos: cand_base}, coding_strand=coding_strand)
            if not impacts or impacts[0]["consequence"] != "synonymous":
                continue
            pam_disrupting = False
            if in_pam:
                pam_idx = (fwd_pos - pam_start) if strand == "+" else (pam_end - fwd_pos)
                pam_base_new = cand_base if strand == "+" else COMPLEMENT[cand_base]
                new_pam = pam_seq[:pam_idx] + pam_base_new + pam_seq[pam_idx + 1 :]
                pam_disrupting = not _matches_iupac(new_pam, pam_pattern)
            mmr_evasion = dist <= 5
            if not (pam_disrupting or mmr_evasion):
                continue
            imp = impacts[0]
            helpers.append(
                {
                    "forward_position": fwd_pos,
                    "forward_change": f"{orig_base}>{cand_base}",
                    "distance_to_target": dist,
                    "pam_disrupting": pam_disrupting,
                    "mmr_evasion_candidate": mmr_evasion,
                    "codon": f"{imp['ref_codon']}->{imp['alt_codon']} ({imp['ref_aa']})",
                }
            )

    helpers.sort(
        key=lambda h: (
            0 if h["pam_disrupting"] else 1,
            0 if h["mmr_evasion_candidate"] else 1,
            h["distance_to_target"],
            h["forward_position"],
            h["forward_change"],
        )
    )
    return helpers[:4]


def analyze_prime_site(
    sequence: str,
    *,
    position: int,
    alt: str,
    editors: Sequence[str] = ("spcas9_ngg", "spg_ngn"),
    pbs_length: int = 13,
    rtt_overhang: int = 10,
    max_nick_distance: int = 15,
    epeg_motif: str | None = None,
    frame: int | None = None,
    coding_strand: str = "+",
) -> dict[str, Any]:
    """Analyze candidate Prime Editing (pegRNA PBS/RTT + PE3 nick) geometries at a target locus."""
    seq = _normalize_sequence(sequence)
    if type(position) is not int or position < 1 or position > len(seq):
        raise ValueError(f"position must be an integer between 1 and {len(seq)}")
    if not isinstance(alt, str):
        raise ValueError("alt must be a string (single base, short replacement, or empty string for deletion)")
    alt_clean = "".join(alt.split()).upper()
    if any(ch not in COMPLEMENT for ch in alt_clean):
        raise ValueError("alt must contain only A/C/G/T bases (or be empty for a 1-bp deletion)")
    if len(alt_clean) > 20:
        raise ValueError("alt replacement length must be <= 20 nt for short pegRNA RTT modeling")
    ref_base = seq[position - 1]
    if alt_clean == ref_base:
        raise ValueError("alt matches reference base; declare a distinct edit")
    if type(pbs_length) is not int or not (8 <= pbs_length <= 20):
        raise ValueError("pbs_length must be an integer between 8 and 20")
    if type(rtt_overhang) is not int or not (5 <= rtt_overhang <= 30):
        raise ValueError("rtt_overhang must be an integer between 5 and 30")
    if type(max_nick_distance) is not int or not (1 <= max_nick_distance <= 35):
        raise ValueError("max_nick_distance must be an integer between 1 and 35")
    if epeg_motif is not None and epeg_motif not in EPEG_MOTIFS:
        raise ValueError(f"Unknown epeg_motif '{epeg_motif}'. Expected one of: {', '.join(sorted(EPEG_MOTIFS))}")
    if frame is not None and (type(frame) is not int or frame not in (0, 1, 2)):
        raise ValueError("frame must be 0, 1, or 2 when specified")
    if coding_strand not in ("+", "-"):
        raise ValueError("coding_strand must be '+' or '-'")

    selected_names = list(editors)
    if not selected_names:
        raise ValueError("editors cannot be empty")
    unknown = [name for name in selected_names if name not in EDITOR_PRESETS]
    if unknown:
        raise ValueError(f"Unknown editor preset(s): {', '.join(unknown)}")

    seq_len = len(seq)
    rc_seq = reverse_complement(seq)
    edit_type = _classify_prime_edit(ref_base, alt_clean)
    target_codon_impact = None
    if frame is not None and len(alt_clean) == 1:
        impacts = _codon_impact(seq, frame, {position: alt_clean}, coding_strand=coding_strand)
        target_codon_impact = impacts[0] if impacts else None
    candidates: list[dict[str, Any]] = []

    for strand, scan_seq, opp_seq, target_idx, scan_alt in (
        ("+", seq, rc_seq, position - 1, alt_clean),
        ("-", rc_seq, seq, seq_len - position, reverse_complement(alt_clean)),
    ):
        for name in selected_names:
            preset = EDITOR_PRESETS[name]
            p_len = preset.protospacer_length
            pam_len = len(preset.pam)
            # H840A nicks 3 bp upstream of PAM: nick_right = p_start + p_len - 3 (first nt synthesized by RT)
            for p_start in range(0, seq_len - p_len - pam_len + 1):
                p_end = p_start + p_len
                nick_right = p_end - 3
                nick_dist = target_idx - nick_right + 1
                if not (1 <= nick_dist <= max_nick_distance):
                    continue
                if nick_right - pbs_length < 0:
                    continue
                rtt_end = target_idx + 1 + rtt_overhang
                if rtt_end > seq_len:
                    continue
                pam_seq = scan_seq[p_end : p_end + pam_len]
                if not _matches_iupac(pam_seq, preset.pam):
                    continue

                protospacer = scan_seq[p_start:p_end]
                flap_pbs_dna = scan_seq[nick_right - pbs_length : nick_right]
                pbs_sequence = reverse_complement(flap_pbs_dna)
                edited_flap_dna = scan_seq[nick_right:target_idx] + scan_alt + scan_seq[target_idx + 1 : rtt_end]
                rtt_sequence = reverse_complement(edited_flap_dna)

                if strand == "+":
                    proto_fwd_span = [p_start + 1, p_end]
                    pam_fwd_span = [p_end + 1, p_end + pam_len]
                    nick_fwd_pos = nick_right  # 1-based base immediately 5' of nick
                else:
                    proto_fwd_span = [seq_len - p_end + 1, seq_len - p_start]
                    pam_fwd_span = [seq_len - (p_end + pam_len) + 1, seq_len - p_end]
                    nick_fwd_pos = seq_len - (nick_right - 1)

                rtt_starts_with_c = bool(rtt_sequence) and rtt_sequence[0] == "C"
                pbs_gc = _gc_fraction(pbs_sequence)
                pbs_thermo = calculate_duplex_tm_c(pbs_sequence, polymer="rna_dna")
                pbs_tm = pbs_thermo["tm_c"]
                warnings: list[str] = []
                if rtt_starts_with_c:
                    warnings.append("RTT 5'-C can base-pair with sgRNA scaffold G81; consider adjusting RTT overhang by +1 nt.")
                if not (0.35 <= pbs_gc <= 0.65):
                    warnings.append(f"PBS GC fraction ({pbs_gc:.2f}) lies outside typical 0.35-0.65 range.")
                if "TTTT" in protospacer or "TTTT" in (rtt_sequence + pbs_sequence):
                    warnings.append("Contains TTTT Pol III termination motif; check promoter/epegRNA compatibility.")
                if pbs_tm is not None and (pbs_tm < 32.0 or pbs_tm > 58.0):
                    warnings.append(f"PBS RNA:DNA Tm ({pbs_tm:.2f} C) lies outside 32-58 C (preferred 35-42 C).")

                pe3_guides = _find_pe3_nicks(
                    opp_seq,
                    seq_len=seq_len,
                    primary_strand=strand,
                    primary_nick_fwd=nick_fwd_pos,
                    target_fwd_pos=position,
                    pam_pattern=preset.pam,
                    protospacer_length=p_len,
                )

                cand: dict[str, Any] = {
                    "editor": preset.name,
                    "cas_scaffold": preset.cas_scaffold,
                    "strand": strand,
                    "protospacer": protospacer,
                    "pam": pam_seq,
                    "pam_pattern": preset.pam,
                    "protospacer_forward_span": proto_fwd_span,
                    "pam_forward_span": pam_fwd_span,
                    "nick_forward_position": nick_fwd_pos,
                    "nick_to_edit_distance": nick_dist,
                    "pbs_length": pbs_length,
                    "pbs_sequence": pbs_sequence,
                    "pbs_gc_fraction": pbs_gc,
                    "pbs_tm_c": pbs_tm,
                    "pbs_delta_g37_kcal": pbs_thermo["delta_g37_kcal"],
                    "pbs_na_eq_mm": pbs_thermo["na_eq_mm"],
                    "pbs_thermo_inputs": pbs_thermo["inputs"],
                    "rtt_length": len(rtt_sequence),
                    "rtt_sequence": rtt_sequence,
                    "extension_3p_sequence": rtt_sequence + pbs_sequence,
                    "rtt_starts_with_c": rtt_starts_with_c,
                    "warnings": warnings,
                    "pe3_nick_guides": pe3_guides,
                }
                if epeg_motif is not None:
                    motif_seq = EPEG_MOTIFS[epeg_motif]
                    linker, pbs_match, sp_match = _select_epeg_linker(pbs_sequence, protospacer, motif_seq)
                    full_ext = rtt_sequence + pbs_sequence + linker + motif_seq
                    cand["epeg_motif"] = epeg_motif
                    cand["epeg_linker"] = linker
                    cand["epeg_motif_sequence"] = motif_seq
                    cand["epeg_extension_3p"] = full_ext
                    cand["epeg_extension_length"] = len(full_ext)
                    cand["epeg_linker_pbs_max_match"] = pbs_match
                    cand["epeg_linker_spacer_max_match"] = sp_match
                    cand["epeg_synthesis_caution"] = len(full_ext) > 75
                if frame is not None:
                    cand["silent_helper_mutations"] = _find_silent_helper_mutations(
                        seq,
                        position=position,
                        frame=frame,
                        coding_strand=coding_strand,
                        strand=strand,
                        nick_right=nick_right,
                        rtt_end=rtt_end,
                        pam_seq=pam_seq,
                        pam_pattern=preset.pam,
                        pam_fwd_span=pam_fwd_span,
                    )
                candidates.append(cand)

    candidates.sort(
        key=lambda c: (
            len(c["warnings"]),
            c["nick_to_edit_distance"],
            0 if c["editor"] == "spcas9_ngg" else 1,
            c["strand"],
            c["protospacer_forward_span"][0],
        )
    )

    return {
        "schema_id": SCHEMA_ID,
        "in_silico_only": True,
        "coordinate_system": "reference_forward_strand_1based",
        "sequence_length": seq_len,
        "position": position,
        "ref_base": ref_base,
        "alt_base": alt_clean,
        "edit_type": edit_type,
        "frame": frame,
        "coding_strand": coding_strand,
        "target_codon_impact": target_codon_impact,
        "parameters": {
            "editors": selected_names,
            "pbs_length": pbs_length,
            "rtt_overhang": rtt_overhang,
            "max_nick_distance": max_nick_distance,
            "epeg_motif": epeg_motif,
        },
        "candidates": candidates,
        "summary": {
            "total_candidates": len(candidates),
            "warning_free_candidates": sum(1 for c in candidates if not c["warnings"]),
            "candidates_with_pe3_nicks": sum(1 for c in candidates if c["pe3_nick_guides"]),
        },
        "notes": [
            "In-silico pegRNA PBS/RTT geometry only (DNA alphabet 5'->3'); epegRNA 3' motif stability, chromatin accessibility, mismatch-repair competition (PE4/PE5), and delivery coverage require separate evaluation.",
        ],
    }
