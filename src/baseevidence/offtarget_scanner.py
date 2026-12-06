"""Local Cas-dependent off-target mismatch scanner (reference sequence / FASTA)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from baseevidence.site_analysis import (
    IUPAC_MAP,
    _matches_iupac,
    _normalize_sequence,
    reverse_complement,
)

SCHEMA_ID = "baseevidence-offtarget-scan/1"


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
    return "low_risk_seed_disrupted"


def scan_offtargets(
    protospacer: str,
    *,
    references: dict[str, str] | str,
    pam: str = "NGG",
    max_mismatches: int = 4,
    seed_length: int = 8,
) -> dict[str, Any]:
    """Scan local reference sequences for PAM-matched sites within `max_mismatches` of `protospacer`."""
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

    if isinstance(references, str):
        ref_map = {"reference": _normalize_sequence(references)}
    else:
        if not references:
            raise ValueError("references cannot be empty")
        ref_map = {str(k): _normalize_sequence(v) for k, v in references.items()}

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
                site_seq = scan_seq[p_start:p_end]
                mm_positions = [i + 1 for i, (a, b) in enumerate(zip(spacer, site_seq)) if a != b]
                total_mm = len(mm_positions)
                if total_mm > max_mismatches:
                    continue
                seed_mm = sum(1 for pos in mm_positions if pos >= seed_start_1based)
                distal_mm = total_mm - seed_mm
                if strand == "+":
                    fwd_span = [p_start + 1, p_end]
                    pam_span = [p_end + 1, p_end + pam_len]
                else:
                    fwd_span = [ref_len - p_end + 1, ref_len - p_start]
                    pam_span = [ref_len - (p_end + pam_len) + 1, ref_len - p_end]

                alignment = "".join("." if a == b else b for a, b in zip(spacer, site_seq))
                hits.append(
                    {
                        "reference": ref_name,
                        "strand": strand,
                        "site_sequence": site_seq,
                        "alignment_vs_spacer": alignment,
                        "pam": pam_seq,
                        "forward_span": fwd_span,
                        "pam_forward_span": pam_span,
                        "total_mismatches": total_mm,
                        "seed_mismatches": seed_mm,
                        "distal_mismatches": distal_mm,
                        "mismatch_positions": mm_positions,
                        "risk_tier": _classify_risk(total_mm, seed_mm),
                    }
                )

    hits.sort(key=lambda h: (h["total_mismatches"], h["seed_mismatches"], h["reference"], h["forward_span"][0], h["strand"]))

    tier_counts: dict[str, int] = {}
    for hit in hits:
        tier_counts[hit["risk_tier"]] = tier_counts.get(hit["risk_tier"], 0) + 1

    return {
        "schema_id": SCHEMA_ID,
        "in_silico_only": True,
        "scope": "local_reference_scan_not_whole_genome",
        "protospacer": spacer,
        "pam_pattern": pam_clean,
        "max_mismatches": max_mismatches,
        "seed_length": seed_length,
        "references_scanned": {name: len(seq) for name, seq in ref_map.items()},
        "hits": hits,
        "summary": {
            "total_hits": len(hits),
            "counts_by_risk_tier": dict(sorted(tier_counts.items())),
        },
        "notes": [
            "Scans only the supplied reference sequences for PAM-matched ungapped mismatches; does not replace whole-genome Cas-OFFinder, CHANGE-seq, or Cas-independent DNA/RNA off-target assays.",
        ],
    }
