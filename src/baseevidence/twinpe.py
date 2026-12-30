"""In-silico paired-flap twinPE (Anzalone et al., Nat Biotechnol 2022) & Bxb1 attB/attP landing-pad designer."""

from __future__ import annotations

from typing import Any, Sequence

from baseevidence.prime_editing import EPEG_MOTIFS, _gc_fraction, _select_epeg_linker
from baseevidence.site_analysis import EDITOR_PRESETS, _matches_iupac, _normalize_sequence, reverse_complement
from baseevidence.thermo import calculate_duplex_tm_c

SCHEMA_ID = "baseevidence-twinpe-analysis/1"

# Canonical minimal Bxb1 recombinase recognition sites (Anzalone et al., Nat Biotechnol 2022, PMC9117393)
TWINPE_PAYLOAD_PRESETS: dict[str, dict[str, Any]] = {
    "bxb1_attb_38bp": {
        "label": "Bxb1 attB minimal landing pad (38 bp)",
        "sequence": "GGCTTGTCGACGACGGCGGTCTCCGTCGTCAGGATCAT",
        "reference": "Anzalone et al., Nat Biotechnol 2022 (PMC9117393)",
    },
    "bxb1_attp_48bp": {
        "label": "Bxb1 attP minimal landing pad (48 bp)",
        "sequence": "GTGGTTTGTCTGGTCAACCACCGCGGTCTCAGTGGTGTACGGTACAAA",
        "reference": "Anzalone et al., Nat Biotechnol 2022 (PMC9117393)",
    },
}


def _build_peg_side(
    *,
    editor_name: str,
    cas_scaffold: str,
    strand: str,
    protospacer: str,
    pam: str,
    pam_pattern: str,
    proto_fwd_span: list[int],
    pam_fwd_span: list[int],
    nick_fwd_position: int,
    pbs_sequence: str,
    rtt_sequence: str,
    epeg_motif: str | None,
    pbs_thermo_cache: dict[str, tuple[float, dict[str, Any]]] | None = None,
    linker_cache: dict[tuple[str, str, str], tuple[str, int, int]] | None = None,
) -> tuple[dict[str, Any], list[str]]:
    if pbs_thermo_cache is not None and pbs_sequence in pbs_thermo_cache:
        pbs_gc, pbs_thermo = pbs_thermo_cache[pbs_sequence]
    else:
        pbs_gc = _gc_fraction(pbs_sequence)
        pbs_thermo = calculate_duplex_tm_c(pbs_sequence, polymer="rna_dna")
        if pbs_thermo_cache is not None:
            pbs_thermo_cache[pbs_sequence] = (pbs_gc, pbs_thermo)
    pbs_tm = pbs_thermo["tm_c"]
    rtt_starts_with_c = len(rtt_sequence) > 0 and rtt_sequence[0] == "C"
    ext_3p = rtt_sequence + pbs_sequence
    warnings: list[str] = []
    if rtt_starts_with_c:
        warnings.append(f"pegRNA({strand}) RTT starts with 5'-C (scaffold G81 pairing risk).")
    if pbs_gc < 0.35 or pbs_gc > 0.65:
        warnings.append(f"pegRNA({strand}) PBS GC ({pbs_gc:.2f}) outside 0.35-0.65.")
    if "TTTT" in protospacer or "TTTT" in ext_3p:
        warnings.append(f"pegRNA({strand}) contains TTTT Pol III terminator motif.")
    if pbs_tm is not None and (pbs_tm < 32.0 or pbs_tm > 58.0):
        warnings.append(f"pegRNA({strand}) PBS RNA:DNA Tm ({pbs_tm:.2f} C) lies outside 32-58 C (preferred 35-42 C).")

    side: dict[str, Any] = {
        "editor": editor_name,
        "cas_scaffold": cas_scaffold,
        "strand": strand,
        "protospacer": protospacer,
        "pam": pam,
        "pam_pattern": pam_pattern,
        "protospacer_forward_span": proto_fwd_span,
        "pam_forward_span": pam_fwd_span,
        "nick_forward_position": nick_fwd_position,
        "pbs_length": len(pbs_sequence),
        "pbs_sequence": pbs_sequence,
        "pbs_gc_fraction": pbs_gc,
        "pbs_tm_c": pbs_tm,
        "pbs_delta_g37_kcal": pbs_thermo["delta_g37_kcal"],
        "pbs_na_eq_mm": pbs_thermo["na_eq_mm"],
        "pbs_thermo_inputs": pbs_thermo["inputs"],
        "rtt_length": len(rtt_sequence),
        "rtt_sequence": rtt_sequence,
        "extension_3p_sequence": ext_3p,
        "rtt_starts_with_c": rtt_starts_with_c,
    }
    if epeg_motif is not None:
        motif_seq = EPEG_MOTIFS[epeg_motif]
        cache_key = (pbs_sequence, protospacer, motif_seq)
        if linker_cache is not None and cache_key in linker_cache:
            linker, pbs_mm, sp_mm = linker_cache[cache_key]
        else:
            linker, pbs_mm, sp_mm = _select_epeg_linker(pbs_sequence, protospacer, motif_seq)
            if linker_cache is not None:
                linker_cache[cache_key] = (linker, pbs_mm, sp_mm)
        full_ext = ext_3p + linker + motif_seq
        side["epeg_motif"] = epeg_motif
        side["epeg_linker"] = linker
        side["epeg_linker_pbs_max_match"] = pbs_mm
        side["epeg_linker_spacer_max_match"] = sp_mm
        side["epeg_extension_length"] = len(full_ext)
        side["epeg_synthesis_caution"] = len(full_ext) > 75
        if len(full_ext) > 75:
            warnings.append(f"pegRNA({strand}) 3' epegRNA extension ({len(full_ext)} nt) exceeds 75 nt synthesis caution threshold.")
    return side, warnings


def analyze_twinpe(
    sequence: str,
    *,
    edit_start: int,
    edit_end: int,
    payload: str = "",
    payload_preset: str | None = None,
    editors: Sequence[str] = ("spcas9_ngg", "spg_ngn"),
    pbs_length: int = 13,
    overlap_length: int = 20,
    min_nick_distance: int = 25,
    max_nick_distance: int = 200,
    epeg_motif: str | None = "tevopreQ1",
    max_candidates: int = 30,
) -> dict[str, Any]:
    """Design paired opposite-strand twinPE pegRNAs for programmable deletions, replacements, or Bxb1 attB/attP insertion.

    Replaces the 1-based inclusive forward-strand span `[edit_start .. edit_end]` with `payload`
    (or the sequence from `payload_preset`). Passing `payload=""` deletes `[edit_start .. edit_end]`.
    """
    seq = _normalize_sequence(sequence)
    seq_len = len(seq)
    if type(edit_start) is not int or type(edit_end) is not int:
        raise ValueError("edit_start and edit_end must be integers")
    if not (1 <= edit_start <= edit_end <= seq_len):
        raise ValueError(f"Require 1 <= edit_start ({edit_start}) <= edit_end ({edit_end}) <= sequence length ({seq_len})")
    if type(pbs_length) is not int or not (8 <= pbs_length <= 20):
        raise ValueError("pbs_length must be an integer between 8 and 20")
    if type(overlap_length) is not int or not (12 <= overlap_length <= 45):
        raise ValueError("overlap_length must be an integer between 12 and 45")
    if type(min_nick_distance) is not int or type(max_nick_distance) is not int or min_nick_distance < 10 or max_nick_distance < min_nick_distance:
        raise ValueError("Invalid min_nick_distance / max_nick_distance bounds")
    if epeg_motif is not None and epeg_motif not in EPEG_MOTIFS:
        raise ValueError(f"Unknown epeg_motif '{epeg_motif}'. Expected one of: {', '.join(sorted(EPEG_MOTIFS))}")

    if payload_preset is not None:
        if payload_preset not in TWINPE_PAYLOAD_PRESETS:
            raise ValueError(f"Unknown payload_preset '{payload_preset}'. Expected one of: {', '.join(sorted(TWINPE_PAYLOAD_PRESETS))}")
        payload_clean = TWINPE_PAYLOAD_PRESETS[payload_preset]["sequence"]
    else:
        payload_clean = "".join(payload.split()).upper()
        if payload_clean and any(ch not in ("A", "C", "G", "T") for ch in payload_clean):
            raise ValueError("payload must contain only A/C/G/T characters")

    editor_list = list(editors)
    if not editor_list:
        raise ValueError("editors cannot be empty")
    for name in editor_list:
        if name not in EDITOR_PRESETS:
            raise ValueError(f"Unknown editor preset: {name}")

    rc_seq = reverse_complement(seq)
    deleted_len = edit_end - edit_start + 1
    inserted_len = len(payload_clean)
    if inserted_len == 0:
        operation = "deletion"
    elif payload_preset is not None:
        operation = f"recombinase_landing_pad_{payload_preset}"
    else:
        operation = "replacement_or_insertion"

    predicted_edited_sequence = seq[: edit_start - 1] + payload_clean + seq[edit_end:]

    # 1. Collect upstream (+)-strand pegRNA_A nick candidates (nick_right_a <= edit_start - 1)
    peg_a_sites: list[dict[str, Any]] = []
    for name in editor_list:
        preset = EDITOR_PRESETS[name]
        p_len = preset.protospacer_length
        pam_len = len(preset.pam)
        for p_start in range(0, seq_len - p_len - pam_len + 1):
            p_end = p_start + p_len
            nick_right = p_end - 3  # 0-based length before nick (last intact base is 1-based nick_right)
            if nick_right > edit_start - 1:
                continue
            if nick_right - pbs_length < 0:
                continue
            if (edit_end - nick_right) > max_nick_distance:
                continue
            pam_seq = seq[p_end : p_end + pam_len]
            if not _matches_iupac(pam_seq, preset.pam):
                continue
            peg_a_sites.append(
                {
                    "editor": preset.name,
                    "cas_scaffold": preset.cas_scaffold,
                    "pam_pattern": preset.pam,
                    "protospacer": seq[p_start:p_end],
                    "pam": pam_seq,
                    "proto_fwd_span": [p_start + 1, p_end],
                    "pam_fwd_span": [p_end + 1, p_end + pam_len],
                    "nick_right": nick_right,
                    "pbs": reverse_complement(seq[nick_right - pbs_length : nick_right]),
                }
            )

    # 2. Collect downstream (-)-strand pegRNA_B nick candidates (nick_b_fwd_0based >= edit_end)
    peg_b_sites: list[dict[str, Any]] = []
    for name in editor_list:
        preset = EDITOR_PRESETS[name]
        p_len = preset.protospacer_length
        pam_len = len(preset.pam)
        for q_start in range(0, seq_len - p_len - pam_len + 1):
            q_end = q_start + p_len
            q_nick_right = q_end - 3
            nick_b_0based = seq_len - q_nick_right  # 0-based start of intact downstream duplex on '+' strand
            if nick_b_0based < edit_end:
                continue
            if q_nick_right - pbs_length < 0:
                continue
            if (nick_b_0based - (edit_start - 1)) > max_nick_distance:
                continue
            pam_seq = rc_seq[q_end : q_end + pam_len]
            if not _matches_iupac(pam_seq, preset.pam):
                continue
            peg_b_sites.append(
                {
                    "editor": preset.name,
                    "cas_scaffold": preset.cas_scaffold,
                    "pam_pattern": preset.pam,
                    "protospacer": rc_seq[q_start:q_end],
                    "pam": pam_seq,
                    "proto_fwd_span": [seq_len - q_end + 1, seq_len - q_start],
                    "pam_fwd_span": [seq_len - (q_end + pam_len) + 1, seq_len - q_end],
                    "nick_b_0based": nick_b_0based,
                    "pbs": reverse_complement(rc_seq[q_nick_right - pbs_length : q_nick_right]),
                }
            )

    # 3. Pair pegRNA_A + pegRNA_B and synthesize complementary 3' flaps
    pbs_thermo_cache: dict[str, tuple[float, dict[str, Any]]] = {}
    linker_cache: dict[tuple[str, str, str], tuple[str, int, int]] = {}
    overlap_thermo_cache: dict[str, tuple[float, dict[str, Any]]] = {}
    candidates: list[dict[str, Any]] = []
    for a in peg_a_sites:
        for b in peg_b_sites:
            inter_nick = b["nick_b_0based"] - a["nick_right"]
            if not (min_nick_distance <= inter_nick <= max_nick_distance):
                continue

            left_bridge = seq[a["nick_right"] : edit_start - 1]
            right_bridge = seq[edit_end : b["nick_b_0based"]]
            edited_span = left_bridge + payload_clean + right_bridge
            span_len = len(edited_span)

            pair_warnings: list[str] = []
            if span_len == 0:
                continue
            if span_len < overlap_length:
                actual_ov = span_len
                flap_a_fwd = edited_span
                flap_b_fwd = edited_span
                overlap_seq = edited_span
                if actual_ov < 15:
                    pair_warnings.append(f"Flap overlap ({actual_ov} nt) is shorter than 15 nt; widen inter-nick span for stable 3'-flap annealing.")
            else:
                actual_ov = overlap_length
                ov_start = (span_len - overlap_length) // 2
                ov_end = ov_start + overlap_length
                flap_a_fwd = edited_span[:ov_end]
                flap_b_fwd = edited_span[ov_start:]
                overlap_seq = edited_span[ov_start:ov_end]

            rtt_a = reverse_complement(flap_a_fwd)
            rtt_b = flap_b_fwd  # antiparallel to (-)-strand synthesized flap reverse_complement(flap_b_fwd)
            if overlap_seq in overlap_thermo_cache:
                ov_gc, overlap_thermo = overlap_thermo_cache[overlap_seq]
            else:
                ov_gc = _gc_fraction(overlap_seq)
                overlap_thermo = calculate_duplex_tm_c(overlap_seq, polymer="dna_dna")
                overlap_thermo_cache[overlap_seq] = (ov_gc, overlap_thermo)
            overlap_tm = overlap_thermo["tm_c"]
            if ov_gc < 0.35 or ov_gc > 0.70:
                pair_warnings.append(f"Flap overlap GC ({ov_gc:.2f}) lies outside typical 0.35-0.70 annealing range.")
            if overlap_tm is not None and (overlap_tm < 50.0 or overlap_tm > 85.0):
                pair_warnings.append(f"Flap overlap DNA:DNA Tm ({overlap_tm:.2f} C) lies outside 50-85 C.")

            side_a, warn_a = _build_peg_side(
                editor_name=a["editor"],
                cas_scaffold=a["cas_scaffold"],
                strand="+",
                protospacer=a["protospacer"],
                pam=a["pam"],
                pam_pattern=a["pam_pattern"],
                proto_fwd_span=a["proto_fwd_span"],
                pam_fwd_span=a["pam_fwd_span"],
                nick_fwd_position=a["nick_right"],
                pbs_sequence=a["pbs"],
                rtt_sequence=rtt_a,
                epeg_motif=epeg_motif,
                pbs_thermo_cache=pbs_thermo_cache,
                linker_cache=linker_cache,
            )
            side_b, warn_b = _build_peg_side(
                editor_name=b["editor"],
                cas_scaffold=b["cas_scaffold"],
                strand="-",
                protospacer=b["protospacer"],
                pam=b["pam"],
                pam_pattern=b["pam_pattern"],
                proto_fwd_span=b["proto_fwd_span"],
                pam_fwd_span=b["pam_fwd_span"],
                nick_fwd_position=b["nick_b_0based"] + 1,
                pbs_sequence=b["pbs"],
                rtt_sequence=rtt_b,
                epeg_motif=epeg_motif,
                pbs_thermo_cache=pbs_thermo_cache,
                linker_cache=linker_cache,
            )
            all_warnings = pair_warnings + warn_a + warn_b
            candidates.append(
                {
                    "inter_nick_distance": inter_nick,
                    "edited_span_length": span_len,
                    "overlap_length": actual_ov,
                    "overlap_sequence": overlap_seq,
                    "overlap_gc_fraction": ov_gc,
                    "overlap_tm_c": overlap_tm,
                    "overlap_thermo_inputs": overlap_thermo["inputs"],
                    "peg_a": side_a,
                    "peg_b": side_b,
                    "warnings": all_warnings,
                }
            )

    candidates.sort(
        key=lambda c: (
            len(c["warnings"]),
            abs(c["inter_nick_distance"] - 70),
            round(abs(c["overlap_gc_fraction"] - 0.50), 4),
            c["peg_a"]["editor"],
            c["peg_b"]["editor"],
            c["peg_a"]["nick_forward_position"],
            c["peg_b"]["nick_forward_position"],
        )
    )
    total_found = len(candidates)
    warning_free_total = sum(1 for c in candidates if not c["warnings"])
    candidates = candidates[:max_candidates]

    return {
        "schema_id": SCHEMA_ID,
        "in_silico_only": True,
        "operation": operation,
        "sequence_length": seq_len,
        "edit_span_1based": [edit_start, edit_end],
        "deleted_length": deleted_len,
        "inserted_length": inserted_len,
        "net_length_change": inserted_len - deleted_len,
        "payload_preset": payload_preset,
        "payload_sequence": payload_clean,
        "predicted_edited_sequence": predicted_edited_sequence,
        "epeg_motif": epeg_motif,
        "editors_checked": editor_list,
        "candidates": candidates,
        "summary": {
            "total_pairs_found": total_found,
            "returned_pairs": len(candidates),
            "warning_free_pairs": warning_free_total,
            "peg_a_nick_sites": len(peg_a_sites),
            "peg_b_nick_sites": len(peg_b_sites),
        },
        "notes": [
            "Paired opposite-strand twinPE 3'-flap geometry (Anzalone et al., Nat Biotechnol 2022, PMC9117393). Bxb1 attB/attP landing-pad integration requires co-delivery of Bxb1 serine integrase and an attP/attB donor plasmid for gene-sized cargo integration.",
        ],
    }
