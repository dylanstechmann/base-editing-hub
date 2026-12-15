"""In-silico PAM, editing-window, bystander, and codon-impact analysis for DNA base editors."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Sequence

from baseevidence.audit import load, substitution

COMPLEMENT: dict[str, str] = {"A": "T", "C": "G", "G": "C", "T": "A"}

IUPAC_MAP: dict[str, frozenset[str]] = {
    "A": frozenset("A"),
    "C": frozenset("C"),
    "G": frozenset("G"),
    "T": frozenset("T"),
    "R": frozenset("AG"),
    "Y": frozenset("CT"),
    "S": frozenset("GC"),
    "W": frozenset("AT"),
    "K": frozenset("GT"),
    "M": frozenset("AC"),
    "B": frozenset("CGT"),
    "D": frozenset("AGT"),
    "H": frozenset("ACT"),
    "V": frozenset("ACG"),
    "N": frozenset("ACGT"),
}

STANDARD_CODON_TABLE: dict[str, str] = {
    "TTT": "F", "TTC": "F", "TTA": "L", "TTG": "L",
    "TCT": "S", "TCC": "S", "TCA": "S", "TCG": "S",
    "TAT": "Y", "TAC": "Y", "TAA": "*", "TAG": "*",
    "TGT": "C", "TGC": "C", "TGA": "*", "TGG": "W",
    "CTT": "L", "CTC": "L", "CTA": "L", "CTG": "L",
    "CCT": "P", "CCC": "P", "CCA": "P", "CCG": "P",
    "CAT": "H", "CAC": "H", "CAA": "Q", "CAG": "Q",
    "CGT": "R", "CGC": "R", "CGA": "R", "CGG": "R",
    "ATT": "I", "ATC": "I", "ATA": "I", "ATG": "M",
    "ACT": "T", "ACC": "T", "ACA": "T", "ACG": "T",
    "AAT": "N", "AAC": "N", "AAA": "K", "AAG": "K",
    "AGT": "S", "AGC": "S", "AGA": "R", "AGG": "R",
    "GTT": "V", "GTC": "V", "GTA": "V", "GTG": "V",
    "GCT": "A", "GCC": "A", "GCA": "A", "GCG": "A",
    "GAT": "D", "GAC": "D", "GAA": "E", "GAG": "E",
    "GGT": "G", "GGC": "G", "GGA": "G", "GGG": "G",
}


@dataclass(frozen=True)
class EditorPreset:
    name: str
    cas_scaffold: str
    pam: str
    protospacer_length: int
    window_start: int
    window_end: int
    chemistries: tuple[str, ...]
    notes: str


EDITOR_PRESETS: dict[str, EditorPreset] = {
    "spcas9_ngg": EditorPreset(
        name="spcas9_ngg",
        cas_scaffold="SpCas9",
        pam="NGG",
        protospacer_length=20,
        window_start=4,
        window_end=8,
        chemistries=("ABE", "CBE"),
        notes="Canonical SpCas9 NGG scaffold (BE4max / ABE7.10 / ABE8e core window 4-8).",
    ),
    "spcas9_abe8e_y149v": EditorPreset(
        name="spcas9_abe8e_y149v",
        cas_scaffold="SpCas9",
        pam="NGG",
        protospacer_length=20,
        window_start=4,
        window_end=7,
        chemistries=("ABE",),
        notes="Narrowed-window ABE8e-Y149V variant (Sun et al., 2026; core window 4-7).",
    ),
    "spcas9_ye1_cbe": EditorPreset(
        name="spcas9_ye1_cbe",
        cas_scaffold="SpCas9",
        pam="NGG",
        protospacer_length=20,
        window_start=5,
        window_end=7,
        chemistries=("CBE",),
        notes="Narrowed high-fidelity YE1 cytosine base editor (Doman et al., 2020; core window 5-7).",
    ),
    "spg_ngn": EditorPreset(
        name="spg_ngn",
        cas_scaffold="SpG",
        pam="NGN",
        protospacer_length=20,
        window_start=4,
        window_end=8,
        chemistries=("ABE", "CBE"),
        notes="Relaxed-PAM SpG variant recognizing NGN (Walton et al., 2020).",
    ),
    "spg_ngg": EditorPreset(
        name="spg_ngg",
        cas_scaffold="SpG",
        pam="NGG",
        protospacer_length=20,
        window_start=4,
        window_end=8,
        chemistries=("ABE", "CBE"),
        notes="SpG using only canonical NGG PAMs (subset of the NGN SpG preset).",
    ),
    "spry_nrn": EditorPreset(
        name="spry_nrn",
        cas_scaffold="SpRY",
        pam="NRN",
        protospacer_length=20,
        window_start=4,
        window_end=8,
        chemistries=("ABE", "CBE"),
        notes="Near-PAMless SpRY preferred NRN motifs (Walton et al., 2020); higher off-target screening burden.",
    ),
    "sacas9_nngrrt": EditorPreset(
        name="sacas9_nngrrt",
        cas_scaffold="SaCas9",
        pam="NNGRRT",
        protospacer_length=21,
        window_start=4,
        window_end=12,
        chemistries=("ABE", "CBE"),
        notes="Compact SaCas9 scaffold (21 nt protospacer, NNGRRT PAM, broader activity window 4-12).",
    ),
    "spcas9_opti_cgbe": EditorPreset(
        name="spcas9_opti_cgbe",
        cas_scaffold="SpCas9",
        pam="NGG",
        protospacer_length=20,
        window_start=4,
        window_end=7,
        chemistries=("CGBE",),
        notes="Optimized YE1/UNG C-to-G transversion base editor (OPTI-CGBE, Yuan et al., Nat Commun 2021; window 4-7, WCW/TCW/CCN motif-dependent).",
    ),
    "spg_opti_cgbe": EditorPreset(
        name="spg_opti_cgbe",
        cas_scaffold="SpG",
        pam="NGN",
        protospacer_length=20,
        window_start=4,
        window_end=7,
        chemistries=("CGBE",),
        notes="Relaxed-PAM SpG/Cas9n-NG OPTI-CGBE variant recognizing NGN PAMs (window 4-7; Yuan et al., 2021).",
    ),
    "spcas9_aybe_v3": EditorPreset(
        name="spcas9_aybe_v3",
        cas_scaffold="SpCas9",
        pam="NGG",
        protospacer_length=20,
        window_start=5,
        window_end=8,
        chemistries=("AYBE",),
        notes="AYBEv3 TadA-8e-nCas9(D10A)-MPGv3 (Tong et al., 2023; Addgene #193967, AYBEv3 packaging plasmid; external reference, not a bundled cloning-vector profile); window 5-8 with position-dependent A>C/A>T bias.",
    ),
    "spg_aybe_v3": EditorPreset(
        name="spg_aybe_v3",
        cas_scaffold="SpG",
        pam="NGN",
        protospacer_length=20,
        window_start=5,
        window_end=8,
        chemistries=("AYBE",),
        notes="SpG-PAM extrapolation of the AYBEv3 TadA-8e-nCas9(D10A)-MPGv3 architecture (Addgene #193967, AYBEv3 packaging plasmid; external reference, not a bundled cloning-vector profile); SpG is an architecture extrapolation, not a separately published SpG-AYBE.",
    ),
}

SCHEMA_ID = "baseevidence-site-analysis/1"
DEFAULT_LOCI_RELPATH = "data/loci.json"


def _default_loci_path() -> Path:
    return Path(__file__).resolve().parents[2] / DEFAULT_LOCI_RELPATH


def load_loci(path: str | Path | None = None) -> list[dict[str, Any]]:
    """Load the curated GRCh38 benchmark locus catalog from data/loci.json."""
    target = Path(path) if path is not None else _default_loci_path()
    doc, _ = load(target)
    loci = doc.get("loci")
    if not isinstance(loci, list) or not loci:
        raise ValueError(f"Locus catalog has no entries: {target}")
    return loci


def get_locus(locus_id: str, path: str | Path | None = None) -> dict[str, Any]:
    """Return a single curated locus record by ID."""
    for item in load_loci(path):
        if item.get("id") == locus_id:
            return item
    available = ", ".join(item.get("id", "") for item in load_loci(path))
    raise ValueError(f"Unknown locus '{locus_id}'. Available: {available}")


_COMPLEMENT_TRANS = str.maketrans(COMPLEMENT)


def reverse_complement(seq: str) -> str:
    return seq.translate(_COMPLEMENT_TRANS)[::-1]


def _matches_iupac(candidate: str, pattern: str) -> bool:
    return len(candidate) == len(pattern) and all(base in IUPAC_MAP[code] for base, code in zip(candidate, pattern))


def _normalize_sequence(sequence: str) -> str:
    if not isinstance(sequence, str):
        raise ValueError("sequence must be a string")
    cleaned = "".join(sequence.split()).upper()
    if not cleaned:
        raise ValueError("sequence must be nonempty")
    invalid = sorted({ch for ch in cleaned if ch not in COMPLEMENT})
    if invalid:
        raise ValueError(f"sequence contains non-ACGT characters: {', '.join(invalid)}")
    return cleaned


def _codon_impact(sequence: str, frame: int, edits: dict[int, str], coding_strand: str = "+") -> list[dict[str, Any]]:
    """Compute amino-acid impact for every codon touched by `edits` (1-based forward positions).

    When `coding_strand == "-"`, positions and bases are projected onto `reverse_complement(sequence)`
    using 0-based `frame` on the minus strand, and codon coordinates are mapped back to 1-based forward spans.
    """
    seq_len = len(sequence)
    if coding_strand == "+":
        coding_seq = sequence
        coding_edits = edits
    else:
        coding_seq = reverse_complement(sequence)
        coding_edits = {seq_len - pos + 1: COMPLEMENT[base] for pos, base in edits.items()}

    codons_touched: dict[int, dict[int, str]] = {}
    for pos_1based, new_base in coding_edits.items():
        idx = pos_1based - 1
        if idx < frame:
            continue
        codon_start = frame + ((idx - frame) // 3) * 3
        if codon_start + 3 > seq_len:
            continue
        codons_touched.setdefault(codon_start, {})[idx - codon_start] = new_base

    impacts: list[dict[str, Any]] = []
    for codon_start in sorted(codons_touched):
        ref_codon = coding_seq[codon_start : codon_start + 3]
        alt_bases = list(ref_codon)
        for offset, new_base in codons_touched[codon_start].items():
            alt_bases[offset] = new_base
        alt_codon = "".join(alt_bases)
        ref_aa = STANDARD_CODON_TABLE[ref_codon]
        alt_aa = STANDARD_CODON_TABLE[alt_codon]
        if ref_aa == alt_aa:
            consequence = "synonymous"
        elif alt_aa == "*":
            consequence = "nonsense"
        elif ref_aa == "*":
            consequence = "stop_loss"
        else:
            consequence = "missense"
        fwd_span = [codon_start + 1, codon_start + 3] if coding_strand == "+" else [seq_len - (codon_start + 3) + 1, seq_len - codon_start]
        impacts.append(
            {
                "codon_forward_span": fwd_span,
                "codon_index": (codon_start - frame) // 3 + 1,
                "coding_strand": coding_strand,
                "ref_codon": ref_codon,
                "alt_codon": alt_codon,
                "ref_aa": ref_aa,
                "alt_aa": alt_aa,
                "consequence": consequence,
            }
        )
    return impacts


def _cgbe_motif_info(scan_seq: str, target_idx: int) -> dict[str, Any]:
    """Classify flanking trinucleotide motif around a target cytosine for CGBE sequence-context rules (Yuan et al., 2021)."""
    up = scan_seq[target_idx - 1] if target_idx > 0 else "-"
    down = scan_seq[target_idx + 1] if target_idx + 1 < len(scan_seq) else "-"
    triplet = f"{up}C{down}"
    if up == "T" and down in ("A", "T"):
        motif_class = "TCW"
        favorable = True
        rec = "eOPTI-CGBE / cOPTI-CGBE / eA3A-OPTI-CGBE (favorable TCW motif)"
    elif up in ("A", "T") and down in ("A", "T"):
        motif_class = "WCW"
        favorable = True
        rec = "eOPTI-CGBE / cOPTI-CGBE (favorable WCW motif)"
    elif up == "C" and down in ("A", "C", "G", "T"):
        motif_class = "CCN"
        favorable = True
        rec = "hA3G-OPTI-CGBE (favorable CCN motif)"
    else:
        motif_class = "other"
        favorable = False
        rec = "Non-canonical CGBE motif — Prime Editing often preferred for higher C->G purity"
    return {
        "triplet": triplet,
        "motif_class": motif_class,
        "favorable": favorable,
        "recommended_editor": rec,
    }


AYBE_WINDOW_TIERS: dict[int, str] = {5: "minor", 6: "minor", 7: "primary", 8: "primary", 9: "tail"}
AYBE_CONTEXT_RANK: dict[str, int] = {"favored": 0, "intermediate": 1, "weak": 2}
AYBE_TIER_RANK: dict[str, int] = {"primary": 0, "minor": 1, "tail": 2, "off_window": 3}
AYBE_PRIORS: dict[str, tuple[float, float, float]] = {
    "dominant": (0.55, 0.50, 0.42),
    "primary": (0.50, 0.45, 0.35),
    "secondary": (0.25, 0.20, 0.15),
    "minor": (0.15, 0.12, 0.08),
    "residual_byproduct": (0.08, 0.06, 0.04),
    "weak": (0.10, 0.08, 0.05),
}


def _aybe_roles(window_pos: int | None) -> dict[str, str]:
    tier = None if window_pos is None else AYBE_WINDOW_TIERS.get(window_pos, "off_window")
    if tier == "primary":
        return {"C": "primary", "T": "secondary", "G": "residual_byproduct"}
    if tier in ("minor", "tail"):
        return {"G": "dominant", "C": "minor" if tier == "minor" else "weak", "T": "minor" if tier == "minor" else "weak"}
    return {"C": "moderate", "T": "weak", "G": "dominant_byproduct"}


def _aybe_context_info(scan_seq: str, target_idx: int, window_pos: int | None, target_product: str) -> dict[str, Any]:
    """Classify AYBE context and deterministic position priors on the scan strand."""
    up = scan_seq[target_idx - 1] if target_idx > 0 else "-"
    down = scan_seq[target_idx + 1] if target_idx + 1 < len(scan_seq) else "-"
    triplet = f"{up}A{down}"
    if triplet in ("CAA", "CAG"):
        context_class = "favored"
    elif triplet in ("CAC", "TAC", "TAG"):
        context_class = "weak"
    else:
        context_class = "intermediate"
    roles = _aybe_roles(window_pos)
    context_index = AYBE_CONTEXT_RANK[context_class]
    product_priors = {
        product: round(AYBE_PRIORS.get(role, (0.10, 0.08, 0.05))[context_index], 2)
        for product, role in sorted(roles.items())
    }
    target_role = roles.get(target_product, "unavailable")
    tier = None if window_pos is None else AYBE_WINDOW_TIERS.get(window_pos, "off_window")
    caution = target_role not in ("primary", "dominant") or context_class == "weak"
    if target_role in ("primary", "dominant"):
        if context_class == "weak":
            note = f"Target {target_product} is {target_role} but the centered context is weak; A>G byproduct remains expected."
        else:
            note = f"Target {target_product} is the dominant product at this window position; residual co-products remain possible."
    else:
        note = f"Target {target_product} is {target_role}; A>G byproduct and lower product purity are expected."
    return {
        "centered_trinucleotide": triplet,
        "window_position": window_pos,
        "window_tier": tier,
        "target_products": roles,
        "context_class": context_class,
        "purity_caution": caution,
        "purity_note": note,
        "product_priors": product_priors,
        "pam_class_weakness": False,
        "prior_note": "Deterministic in-silico priors for ranking only; not measured purity.",
    }


def _aybe_bystander_products(window_pos: int) -> dict[str, Any]:
    tier = AYBE_WINDOW_TIERS.get(window_pos, "off_window")
    if tier == "primary":
        return {"dominant": "C", "primary": "C", "secondary": "T", "byproduct": "G", "roles": {"C": "primary", "T": "secondary", "G": "residual_byproduct"}}
    if tier == "minor":
        return {"dominant": "G", "primary": "G", "secondary": "C", "byproduct": "T", "roles": {"G": "dominant", "C": "minor", "T": "minor"}}
    return {"dominant": "G", "primary": "G", "secondary": "C", "byproduct": "T", "roles": {"G": "dominant", "C": "weak", "T": "weak"}}


def _classify_edit(ref: str, alt: str) -> tuple[str, str | None, str | None, str | None, list[str]]:
    """Return (chemistry, required_strand, deaminated_base, deaminated_to, recommended_modalities)."""
    if ref == alt:
        return "no_sequence_change", None, None, None, []
    if (ref, alt) == ("A", "G"):
        return "ABE", "+", "A", "G", ["abe", "prime_editing"]
    if (ref, alt) == ("T", "C"):
        return "ABE", "-", "A", "G", ["abe", "prime_editing"]
    if (ref, alt) == ("C", "T"):
        return "CBE", "+", "C", "T", ["cbe", "prime_editing"]
    if (ref, alt) == ("G", "A"):
        return "CBE", "-", "C", "T", ["cbe", "prime_editing"]
    if (ref, alt) == ("C", "G"):
        return "CGBE", "+", "C", "G", ["cgbe", "prime_editing"]
    if (ref, alt) == ("G", "C"):
        return "CGBE", "-", "C", "G", ["cgbe", "prime_editing"]
    modalities = ["prime_editing"]
    if (ref, alt) == ("A", "C"):
        return "AYBE", "+", "A", "C", ["aybe", "prime_editing"]
    if (ref, alt) == ("A", "T"):
        return "AYBE", "+", "A", "T", ["aybe", "prime_editing"]
    if (ref, alt) == ("T", "G"):
        return "AYBE", "-", "A", "C", ["aybe", "prime_editing"]
    if (ref, alt) == ("T", "A"):
        return "AYBE", "-", "A", "T", ["aybe", "prime_editing"]
    return "transversion", None, None, None, modalities


def analyze_site(
    sequence: str,
    *,
    position: int,
    alt: str,
    editors: Sequence[str] | None = None,
    frame: int | None = None,
    coding_strand: str = "+",
) -> dict[str, Any]:
    """Scan a DNA sequence for candidate base-editor protospacers, PAMs, windows, and bystanders."""
    seq = _normalize_sequence(sequence)
    if type(position) is not int or position < 1 or position > len(seq):
        raise ValueError(f"position must be an integer between 1 and {len(seq)}")
    if not isinstance(alt, str) or alt.strip().upper() not in COMPLEMENT:
        raise ValueError("alt must be a single unambiguous DNA base (A, C, G, or T)")
    alt_base = alt.strip().upper()
    if frame is not None and (type(frame) is not int or frame not in (0, 1, 2)):
        raise ValueError("frame must be 0, 1, or 2 when specified")
    if coding_strand not in ("+", "-"):
        raise ValueError("coding_strand must be '+' or '-'")

    if editors is None:
        selected_names = list(EDITOR_PRESETS.keys())
    else:
        selected_names = list(editors)
        if not selected_names:
            raise ValueError("editors list cannot be empty when explicitly provided")
        unknown = [name for name in selected_names if name not in EDITOR_PRESETS]
        if unknown:
            raise ValueError(f"Unknown editor preset(s): {', '.join(unknown)}")

    ref_base = seq[position - 1]
    edit_class = substitution(ref_base, alt_base, coordinate_system="reference_forward_strand")
    chemistry, required_strand, deam_from, deam_to, modalities = _classify_edit(ref_base, alt_base)

    target_codon_impact = None
    if frame is not None and ref_base != alt_base:
        impacts = _codon_impact(seq, frame, {position: alt_base}, coding_strand=coding_strand)
        target_codon_impact = impacts[0] if impacts else None

    candidates: list[dict[str, Any]] = []
    editors_checked: list[str] = []
    cgbe_motif: dict[str, Any] | None = None
    aybe_context: dict[str, Any] | None = None

    if required_strand is not None and deam_from is not None and deam_to is not None:
        seq_len = len(seq)
        scan_seq = seq if required_strand == "+" else reverse_complement(seq)
        target_idx = (position - 1) if required_strand == "+" else (seq_len - position)
        if chemistry == "CGBE":
            cgbe_motif = _cgbe_motif_info(scan_seq, target_idx)
        if chemistry == "AYBE":
            aybe_context = _aybe_context_info(scan_seq, target_idx, None, deam_to)

        for name in selected_names:
            preset = EDITOR_PRESETS[name]
            if chemistry not in preset.chemistries:
                continue
            editors_checked.append(name)
            p_len = preset.protospacer_length
            pam_len = len(preset.pam)

            for win_pos in range(preset.window_start, preset.window_end + 1):
                win_context = _aybe_context_info(scan_seq, target_idx, win_pos, deam_to) if chemistry == "AYBE" else None
                p_start = target_idx - (win_pos - 1)
                p_end = p_start + p_len
                if p_start < 0 or p_end + pam_len > seq_len:
                    continue
                pam_seq = scan_seq[p_end : p_end + pam_len]
                if not _matches_iupac(pam_seq, preset.pam):
                    continue
                protospacer = scan_seq[p_start:p_end]

                if required_strand == "+":
                    proto_fwd_span = [p_start + 1, p_end]
                    pam_fwd_span = [p_end + 1, p_end + pam_len]
                else:
                    proto_fwd_span = [seq_len - p_end + 1, seq_len - p_start]
                    pam_fwd_span = [seq_len - (p_end + pam_len) + 1, seq_len - p_end]

                bystanders: list[dict[str, Any]] = []
                combined_edits: dict[int, str] = {position: alt_base}
                bystander_end = max(preset.window_end, 9) if chemistry == "AYBE" else preset.window_end
                for b_win in range(preset.window_start, bystander_end + 1):
                    if b_win == win_pos:
                        continue
                    if protospacer[b_win - 1] != deam_from:
                        continue
                    scan_b_idx = p_start + b_win - 1
                    b_products = _aybe_bystander_products(b_win) if chemistry == "AYBE" else None
                    scan_to = b_products["dominant"] if b_products is not None else deam_to
                    if required_strand == "+":
                        fwd_pos = scan_b_idx + 1
                        fwd_from, fwd_to = deam_from, scan_to
                    else:
                        fwd_pos = seq_len - scan_b_idx
                        fwd_from, fwd_to = COMPLEMENT[deam_from], COMPLEMENT[scan_to]
                    combined_edits[fwd_pos] = fwd_to
                    b_entry: dict[str, Any] = {
                        "forward_position": fwd_pos,
                        "window_position": b_win,
                        "forward_change": f"{fwd_from}>{fwd_to}",
                    }
                    if b_products is not None:
                        b_entry["aybe_products"] = b_products
                    if frame is not None:
                        b_impacts = _codon_impact(seq, frame, {fwd_pos: fwd_to}, coding_strand=coding_strand)
                        b_entry["codon_impact"] = b_impacts[0] if b_impacts else None
                    bystanders.append(b_entry)

                bystanders.sort(key=lambda item: item["forward_position"])
                cand: dict[str, Any] = {
                    "editor": preset.name,
                    "cas_scaffold": preset.cas_scaffold,
                    "strand": required_strand,
                    "protospacer": protospacer,
                    "pam": pam_seq,
                    "pam_pattern": preset.pam,
                    "editing_window": [preset.window_start, preset.window_end],
                    "target_window_position": win_pos,
                    "protospacer_forward_span": proto_fwd_span,
                    "pam_forward_span": pam_fwd_span,
                    "bystander_count": len(bystanders),
                    "bystanders": bystanders,
                }
                if frame is not None:
                    cand["combined_window_codon_impacts"] = _codon_impact(seq, frame, combined_edits, coding_strand=coding_strand)
                if cgbe_motif is not None:
                    cand["cgbe_motif"] = cgbe_motif
                if win_context is not None:
                    win_context["pam_class_weakness"] = preset.pam == "NGN"
                    cand["aybe_context"] = win_context
                    cand["pam_class_weakness"] = preset.pam == "NGN"
                candidates.append(cand)

        if chemistry == "AYBE":
            candidates.sort(
                key=lambda c: (
                    c["bystander_count"],
                    AYBE_TIER_RANK[c["aybe_context"]["window_tier"]],
                    AYBE_CONTEXT_RANK[c["aybe_context"]["context_class"]],
                    abs(c["target_window_position"] - (c["editing_window"][0] + c["editing_window"][1]) / 2.0),
                    c["editor"],
                    c["protospacer_forward_span"][0],
                )
            )
        else:
            candidates.sort(
                key=lambda c: (
                    c["bystander_count"],
                    abs(c["target_window_position"] - (c["editing_window"][0] + c["editing_window"][1]) / 2.0),
                    c["editor"],
                    c["protospacer_forward_span"][0],
                )
            )

    if chemistry == "AYBE":
        if candidates:
            aybe_context = dict(candidates[0]["aybe_context"])
        elif aybe_context is not None:
            aybe_context["purity_caution"] = True
            aybe_context["purity_note"] = "No AYBE PAM/window candidate; A>G byproduct and lower purity remain expected if a guide is found."
            aybe_context["pam_class_weakness"] = bool(editors_checked) and all(name.startswith("spg") for name in editors_checked)

    return {
        "schema_id": SCHEMA_ID,
        "in_silico_only": True,
        "coordinate_system": "reference_forward_strand_1based",
        "sequence_length": len(seq),
        "position": position,
        "ref_base": ref_base,
        "alt_base": alt_base,
        "chemistry": chemistry,
        "edit_class": edit_class,
        "required_strand": required_strand,
        "recommended_modalities": modalities,
        "frame": frame,
        "coding_strand": coding_strand,
        "cgbe_motif": cgbe_motif,
        "aybe_context": aybe_context,
        "target_codon_impact": target_codon_impact,
        "editors_checked": editors_checked,
        "candidates": candidates,
        "summary": {
            "total_candidates": len(candidates),
            "zero_bystander_candidates": sum(1 for c in candidates if c["bystander_count"] == 0),
            "primary_tier_candidates": sum(1 for c in candidates if c.get("aybe_context", {}).get("window_tier") == "primary"),
            "minor_tier_candidates": sum(1 for c in candidates if c.get("aybe_context", {}).get("window_tier") == "minor"),
        },
        "notes": [
            "In-silico geometric PAM/window/bystander analysis only; chromatin accessibility, genome-wide off-targets, delivery coverage, and functional rescue require separate evaluation.",
        ],
    }


def analyze_locus_panel(path: str | Path | None = None, *, track: str | None = None) -> dict[str, Any]:
    """Run a side-by-side in-silico summary across all curated GRCh38 loci (or a sibling-repo track)."""
    from baseevidence.prime_editing import analyze_prime_site
    from baseevidence.reversible_editors import analyze_adar_rna, analyze_promoter_crispri_a
    from baseevidence.twinpe import analyze_twinpe

    loci = load_loci(path)
    if track is not None:
        loci = [item for item in loci if track in item.get("sibling_repos", [])]

    rows: list[dict[str, Any]] = []
    for loc in loci:
        coding_strand = loc.get("coding_strand", "+")
        is_twinpe = loc.get("default_mode") == "twinpe"
        twinpe_summary = None
        if is_twinpe:
            tpe_rep = analyze_twinpe(
                loc["starting_sequence"],
                edit_start=loc["twinpe_edit_start"],
                edit_end=loc["twinpe_edit_end"],
                payload="",
                payload_preset=loc.get("twinpe_payload_preset"),
                overlap_length=20,
            )
            chemistry = "twinpe"
            target_codon_impact = None
            be_total = 0
            be_zero = 0
            best_site = None
            prime_candidates = None
            twinpe_summary = {
                "edit_span_1based": tpe_rep["edit_span_1based"],
                "payload_preset": tpe_rep["payload_preset"],
                "pairs_found": tpe_rep["summary"]["total_pairs_found"],
                "warning_free_pairs": tpe_rep["summary"]["warning_free_pairs"],
            }
        else:
            is_single_base_alt = len(loc["target_alt"]) == 1
            if is_single_base_alt:
                site_rep = analyze_site(
                    loc["starting_sequence"],
                    position=loc["position"],
                    alt=loc["target_alt"],
                    frame=loc.get("frame"),
                    coding_strand=coding_strand,
                )
                chemistry = site_rep["chemistry"]
                target_codon_impact = site_rep["target_codon_impact"]
                be_total = site_rep["summary"]["total_candidates"]
                be_zero = site_rep["summary"]["zero_bystander_candidates"]
                best_site = site_rep["candidates"][0] if site_rep["candidates"] else None
            else:
                chemistry = "indel"
                target_codon_impact = None
                be_total = 0
                be_zero = 0
                best_site = None

            prime_rep = analyze_prime_site(
                loc["starting_sequence"],
                position=loc["position"],
                alt=loc["target_alt"],
            )
            prime_candidates = prime_rep["summary"]["total_candidates"]
        crispri_count = None
        if loc.get("tss_position") is not None:
            prom_rep = analyze_promoter_crispri_a(
                loc["starting_sequence"],
                tss_position=loc["tss_position"],
                mode="crispri",
                gene_strand=loc["gene_strand"],
            )
            crispri_count = prom_rep["summary"]["total_candidates"]

        adar_summary = None
        if not is_twinpe and len(loc["target_alt"]) == 1 and (
            (coding_strand == "+" and loc["starting_base"] == "A")
            or (coding_strand == "-" and loc["starting_base"] == "T")
        ):
            adar_rep = analyze_adar_rna(
                loc["starting_sequence"],
                position=loc["position"],
                frame=loc.get("frame"),
                coding_strand=coding_strand,
            )
            adar_summary = {
                "triplet_context": adar_rep["triplet_context"],
                "preference_score": adar_rep["preference_score"],
                "preference_tier": adar_rep["preference_tier"],
            }

        row = {
            "id": loc["id"],
            "gene": loc["gene"],
            "species": loc.get("species_label", loc.get("species", "Homo sapiens")),
            "assembly": loc.get("assembly", "GRCh38"),
            "genomic_coordinate": f"chr{loc['chromosome']}:{loc['target_genomic_pos']}",
            "default_mode": loc["default_mode"],
            "chemistry": chemistry,
            "coding_strand": coding_strand,
            "target_codon_impact": target_codon_impact,
            "base_editor_candidates": be_total,
            "zero_bystander_candidates": be_zero,
            "best_base_editor": None
            if best_site is None
            else {
                "editor": best_site["editor"],
                "pam": best_site["pam"],
                "target_window_position": best_site["target_window_position"],
                "bystander_count": best_site["bystander_count"],
            },
            "prime_candidates": prime_candidates,
            "adar_rna": adar_summary,
            "crispri_candidates": crispri_count,
            "sibling_repos": loc["sibling_repos"],
        }
        if twinpe_summary is not None:
            row["twinpe"] = twinpe_summary
        rows.append(row)

    return {
        "schema_id": "baseevidence-locus-panel-comparison/1",
        "in_silico_only": True,
        "track_filter": track,
        "locus_count": len(rows),
        "rows": rows,
    }
