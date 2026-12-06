"""Whole-sequence de novo base-editing knockout scanner (iSTOP premature stops & canonical splice-site disruption)."""

from __future__ import annotations

from typing import Any, Sequence

from baseevidence.site_analysis import (
    COMPLEMENT,
    EDITOR_PRESETS,
    _normalize_sequence,
    analyze_site,
    reverse_complement,
)

SCHEMA_ID = "baseevidence-knockout-scan/1"

# Default base-editing presets covering canonical and relaxed PAMs plus narrowed-window editors
DEFAULT_KNOCKOUT_EDITORS: tuple[str, ...] = (
    "spcas9_ngg",
    "spcas9_ye1_cbe",
    "spcas9_abe8e_y149v",
    "spg_ngn",
    "spry_nrn",
    "sacas9_nngrrt",
)

# Coding-strand codons convertible to premature stop codons by single-base CBE (C->T or G->A on opposite strand):
# (ref_codon) -> list of (codon_offset_0based, coding_alt_base, stop_codon, ref_aa)
ISTOP_CODON_RULES: dict[str, tuple[tuple[int, str, str, str], ...]] = {
    "CAA": ((0, "T", "TAA", "Q"),),
    "CAG": ((0, "T", "TAG", "Q"),),
    "CGA": ((0, "T", "TGA", "R"),),
    "TGG": (
        (1, "A", "TAG", "W"),
        (2, "A", "TGA", "W"),
    ),
}


def scan_knockout_targets(
    sequence: str,
    *,
    frame: int | None = 0,
    coding_strand: str = "+",
    editors: Sequence[str] | None = None,
    include_splice_motifs: bool = True,
    splice_donor_positions: Sequence[int] | None = None,
    splice_acceptor_positions: Sequence[int] | None = None,
) -> dict[str, Any]:
    """Scan a DNA sequence for every DSB-free iSTOP nonsense and canonical splice-site knockout target.

    Args:
        sequence: Forward-strand DNA sequence (A/C/G/T).
        frame: 0-based reading frame offset (0, 1, or 2) on `coding_strand`, or None to scan splice sites only.
        coding_strand: Coding strand orientation ('+' or '-').
        editors: Optional subset of editor preset names from `EDITOR_PRESETS`.
        include_splice_motifs: When True and explicit donor/acceptor positions are not provided,
            scans canonical intronic GT/AG dinucleotides on `coding_strand` (marked as putative motifs).
        splice_donor_positions: Optional explicit 1-based forward-strand positions of splice-donor GT start bases.
        splice_acceptor_positions: Optional explicit 1-based forward-strand positions of splice-acceptor AG start bases.
    """
    seq = _normalize_sequence(sequence)
    if len(seq) < 25:
        raise ValueError("sequence must be at least 25 nt for PAM/window scanning")
    if frame is not None and (type(frame) is not int or frame not in (0, 1, 2)):
        raise ValueError("frame must be 0, 1, 2, or None")
    if coding_strand not in ("+", "-"):
        raise ValueError("coding_strand must be '+' or '-'")

    editor_list = list(DEFAULT_KNOCKOUT_EDITORS if editors is None else editors)
    if not editor_list:
        raise ValueError("editors cannot be empty")
    for name in editor_list:
        if name not in EDITOR_PRESETS:
            raise ValueError(f"Unknown editor preset: {name}")

    seq_len = len(seq)
    coding_seq = seq if coding_strand == "+" else reverse_complement(seq)
    raw_specs: list[dict[str, Any]] = []

    # 1. iSTOP / CRISPR-STOP premature nonsense codons (Billon et al. 2017; Kuscu et al. 2017)
    if frame is not None:
        total_codons = max(1, (seq_len - frame) // 3)
        for codon_idx in range(total_codons):
            c_start = frame + codon_idx * 3
            codon = coding_seq[c_start : c_start + 3]
            if len(codon) < 3:
                break
            rules = ISTOP_CODON_RULES.get(codon)
            if not rules:
                continue
            cds_frac = round((codon_idx + 1) / total_codons, 4)
            nmd_caution = cds_frac > 0.90
            for offset, coding_alt, stop_codon, ref_aa in rules:
                coding_pos_1based = c_start + offset + 1
                if coding_strand == "+":
                    fwd_pos = coding_pos_1based
                    fwd_alt = coding_alt
                else:
                    fwd_pos = seq_len - coding_pos_1based + 1
                    fwd_alt = COMPLEMENT[coding_alt]
                raw_specs.append(
                    {
                        "mechanism": "istop_nonsense",
                        "forward_position": fwd_pos,
                        "ref_base": seq[fwd_pos - 1],
                        "alt_base": fwd_alt,
                        "codon_change": f"{codon}({ref_aa})->{stop_codon}(*)",
                        "codon_index_1based": codon_idx + 1,
                        "cds_fraction": cds_frac,
                        "nmd_escape_caution": nmd_caution,
                        "splice_motif_status": None,
                    }
                )

    # 2. Canonical Splice-Donor (GT) and Splice-Acceptor (AG) disruption (ABE + CBE)
    def _add_donor(fwd_g_pos: int, fwd_t_pos: int, status: str) -> None:
        if 1 <= fwd_g_pos <= seq_len:
            raw_specs.append(
                {
                    "mechanism": "splice_donor",
                    "forward_position": fwd_g_pos,
                    "ref_base": seq[fwd_g_pos - 1],
                    "alt_base": "A" if coding_strand == "+" else "T",
                    "codon_change": "GT->AT (donor G CBE)",
                    "codon_index_1based": None,
                    "cds_fraction": round(fwd_g_pos / seq_len if coding_strand == "+" else (seq_len - fwd_g_pos + 1) / seq_len, 4),
                    "nmd_escape_caution": False,
                    "splice_motif_status": status,
                }
            )
        if 1 <= fwd_t_pos <= seq_len:
            raw_specs.append(
                {
                    "mechanism": "splice_donor",
                    "forward_position": fwd_t_pos,
                    "ref_base": seq[fwd_t_pos - 1],
                    "alt_base": "C" if coding_strand == "+" else "G",
                    "codon_change": "GT->GC (donor T ABE)",
                    "codon_index_1based": None,
                    "cds_fraction": round(fwd_t_pos / seq_len if coding_strand == "+" else (seq_len - fwd_t_pos + 1) / seq_len, 4),
                    "nmd_escape_caution": False,
                    "splice_motif_status": status,
                }
            )

    def _add_acceptor(fwd_a_pos: int, fwd_g_pos: int, status: str) -> None:
        if 1 <= fwd_a_pos <= seq_len:
            raw_specs.append(
                {
                    "mechanism": "splice_acceptor",
                    "forward_position": fwd_a_pos,
                    "ref_base": seq[fwd_a_pos - 1],
                    "alt_base": "G" if coding_strand == "+" else "C",
                    "codon_change": "AG->GG (acceptor A ABE)",
                    "codon_index_1based": None,
                    "cds_fraction": round(fwd_a_pos / seq_len if coding_strand == "+" else (seq_len - fwd_a_pos + 1) / seq_len, 4),
                    "nmd_escape_caution": False,
                    "splice_motif_status": status,
                }
            )
        if 1 <= fwd_g_pos <= seq_len:
            raw_specs.append(
                {
                    "mechanism": "splice_acceptor",
                    "forward_position": fwd_g_pos,
                    "ref_base": seq[fwd_g_pos - 1],
                    "alt_base": "A" if coding_strand == "+" else "T",
                    "codon_change": "AG->AA (acceptor G CBE)",
                    "codon_index_1based": None,
                    "cds_fraction": round(fwd_g_pos / seq_len if coding_strand == "+" else (seq_len - fwd_g_pos + 1) / seq_len, 4),
                    "nmd_escape_caution": False,
                    "splice_motif_status": status,
                }
            )

    has_explicit_splice = splice_donor_positions is not None or splice_acceptor_positions is not None
    if splice_donor_positions is not None:
        for pos in splice_donor_positions:
            if type(pos) is not int or not (1 <= pos <= seq_len):
                raise ValueError(f"splice_donor position out of range: {pos}")
            if coding_strand == "+":
                if pos + 1 > seq_len or seq[pos - 1 : pos + 1] != "GT":
                    raise ValueError(f"Expected '+'-strand GT splice donor at position {pos}")
                _add_donor(pos, pos + 1, "annotated_junction")
            else:
                # '-' coding strand donor GT appears as AC on forward '+' strand (pos is C of AC or A of AC)
                if pos - 1 >= 1 and seq[pos - 2 : pos] == "AC":
                    _add_donor(pos, pos - 1, "annotated_junction")
                elif pos + 1 <= seq_len and seq[pos - 1 : pos + 1] == "AC":
                    _add_donor(pos + 1, pos, "annotated_junction")
                else:
                    raise ValueError(f"Expected '-'-strand GT (forward AC) splice donor at position {pos}")

    if splice_acceptor_positions is not None:
        for pos in splice_acceptor_positions:
            if type(pos) is not int or not (1 <= pos <= seq_len):
                raise ValueError(f"splice_acceptor position out of range: {pos}")
            if coding_strand == "+":
                if pos + 1 > seq_len or seq[pos - 1 : pos + 1] != "AG":
                    raise ValueError(f"Expected '+'-strand AG splice acceptor at position {pos}")
                _add_acceptor(pos, pos + 1, "annotated_junction")
            else:
                # '-' coding strand acceptor AG appears as CT on forward '+' strand
                if pos - 1 >= 1 and seq[pos - 2 : pos] == "CT":
                    _add_acceptor(pos, pos - 1, "annotated_junction")
                elif pos + 1 <= seq_len and seq[pos - 1 : pos + 1] == "CT":
                    _add_acceptor(pos + 1, pos, "annotated_junction")
                else:
                    raise ValueError(f"Expected '-'-strand AG (forward CT) splice acceptor at position {pos}")

    if include_splice_motifs and not has_explicit_splice:
        # Putative canonical donor consensus MAG|GTRAGT (relaxed: GT preceded by AG/G and followed by A/G)
        # and acceptor consensus YAG|G (C/T + AG + G) on coding_strand to avoid noisy dinucleotide floods
        for i in range(2, seq_len - 3):
            if coding_seq[i : i + 2] == "GT" and coding_seq[i - 1] == "G" and coding_seq[i + 2] in ("A", "G"):
                g_cpos = i + 1
                t_cpos = i + 2
                if coding_strand == "+":
                    _add_donor(g_cpos, t_cpos, "putative_consensus_motif")
                else:
                    _add_donor(seq_len - g_cpos + 1, seq_len - t_cpos + 1, "putative_consensus_motif")
            if coding_seq[i : i + 2] == "AG" and coding_seq[i - 1] in ("C", "T") and coding_seq[i + 2] == "G":
                a_cpos = i + 1
                g_cpos = i + 2
                if coding_strand == "+":
                    _add_acceptor(a_cpos, g_cpos, "putative_consensus_motif")
                else:
                    _add_acceptor(seq_len - a_cpos + 1, seq_len - g_cpos + 1, "putative_consensus_motif")

    # 3. Evaluate PAM/window/bystander targetability for every discovered site
    seen_keys: set[tuple[str, int, str]] = set()
    targets: list[dict[str, Any]] = []
    for spec in raw_specs:
        key = (spec["mechanism"], spec["forward_position"], spec["alt_base"])
        if key in seen_keys:
            continue
        seen_keys.add(key)

        site_rep = analyze_site(
            seq,
            position=spec["forward_position"],
            alt=spec["alt_base"],
            editors=editor_list,
            frame=frame if spec["mechanism"] == "istop_nonsense" else None,
            coding_strand=coding_strand,
        )
        total_c = site_rep["summary"]["total_candidates"]
        if total_c == 0:
            continue
        zero_b = site_rep["summary"]["zero_bystander_candidates"]
        best = site_rep["candidates"][0]
        targets.append(
            {
                "mechanism": spec["mechanism"],
                "chemistry": site_rep["chemistry"],
                "forward_position": spec["forward_position"],
                "ref_base": spec["ref_base"],
                "alt_base": spec["alt_base"],
                "codon_change": spec["codon_change"],
                "codon_index_1based": spec["codon_index_1based"],
                "cds_fraction": spec["cds_fraction"],
                "nmd_escape_caution": spec["nmd_escape_caution"],
                "splice_motif_status": spec["splice_motif_status"],
                "total_candidates": total_c,
                "zero_bystander_candidates": zero_b,
                "best_editor": best["editor"],
                "best_cas_scaffold": best["cas_scaffold"],
                "best_strand": best["strand"],
                "best_protospacer": best["protospacer"],
                "best_pam": best["pam"],
                "best_pam_pattern": best["pam_pattern"],
                "best_window_position": best["target_window_position"],
                "best_bystander_count": best["bystander_count"],
                "best_protospacer_forward_span": best["protospacer_forward_span"],
                "best_pam_forward_span": best["pam_forward_span"],
            }
        )

    mech_rank = {"istop_nonsense": 0, "splice_donor": 1, "splice_acceptor": 2}
    targets.sort(
        key=lambda t: (
            0 if t["zero_bystander_candidates"] > 0 else 1,
            0 if not t["nmd_escape_caution"] else 1,
            mech_rank[t["mechanism"]],
            t["cds_fraction"],
            t["forward_position"],
            t["alt_base"],
        )
    )

    return {
        "schema_id": SCHEMA_ID,
        "in_silico_only": True,
        "sequence_length": seq_len,
        "frame": frame,
        "coding_strand": coding_strand,
        "editors_checked": editor_list,
        "targets": targets,
        "summary": {
            "total_targetable_sites": len(targets),
            "istop_sites": sum(1 for t in targets if t["mechanism"] == "istop_nonsense"),
            "splice_donor_sites": sum(1 for t in targets if t["mechanism"] == "splice_donor"),
            "splice_acceptor_sites": sum(1 for t in targets if t["mechanism"] == "splice_acceptor"),
            "zero_bystander_sites": sum(1 for t in targets if t["zero_bystander_candidates"] > 0),
        },
        "notes": [
            "De novo in-silico knockout scan for CBE premature stops (CAA/CAG/CGA/TGG, Billon et al. 2017 / Kuscu et al. 2017) and ABE/CBE canonical splice-site disruption (GT/AG); confirm exon-intron boundaries against Ensembl transcript annotations and validate NMD efficiency experimentally.",
        ],
    }
