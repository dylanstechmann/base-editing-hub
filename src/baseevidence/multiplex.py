"""Analytical multiplexed genome-editing yield and DSB chromosomal-translocation comparator."""

from __future__ import annotations

import math
from typing import Any, Sequence

from baseevidence.mosaicism import _validate_prob

SCHEMA_ID = "baseevidence-multiplex-simulation/1"


def simulate_multiplex(
    *,
    loci_count: int,
    per_locus_cell_efficiency: float | Sequence[float],
    purity_per_locus: float = 1.0,
    confidence: float = 0.95,
    ploidy: int = 2,
) -> dict[str, Any]:
    """Compute joint multi-locus cell yield, clonal screening effort, and DSB translocation risk."""
    if type(loci_count) is not int or not (1 <= loci_count <= 10):
        raise ValueError("loci_count must be an integer between 1 and 10")
    q = _validate_prob(purity_per_locus, "purity_per_locus")
    c = _validate_prob(confidence, "confidence")
    if not (0.0 < c < 1.0):
        raise ValueError("confidence must be strictly between 0 and 1 (e.g., 0.95)")
    if type(ploidy) is not int or ploidy not in (1, 2):
        raise ValueError("ploidy must be 1 or 2")

    if isinstance(per_locus_cell_efficiency, (int, float)) and not isinstance(per_locus_cell_efficiency, bool):
        efficiencies = [_validate_prob(per_locus_cell_efficiency, "per_locus_cell_efficiency")] * loci_count
    elif isinstance(per_locus_cell_efficiency, Sequence) and not isinstance(per_locus_cell_efficiency, (str, bytes)):
        if len(per_locus_cell_efficiency) != loci_count:
            raise ValueError(f"per_locus_cell_efficiency length ({len(per_locus_cell_efficiency)}) must match loci_count ({loci_count})")
        efficiencies = [_validate_prob(val, f"per_locus_cell_efficiency[{i}]") for i, val in enumerate(per_locus_cell_efficiency)]
    else:
        raise ValueError("per_locus_cell_efficiency must be a probability or sequence of probabilities")

    joint_edited = 1.0
    joint_clean = 1.0
    for eff in efficiencies:
        joint_edited *= eff
        joint_clean *= eff * q

    if joint_clean <= 0.0:
        expected_clones = None
        clones_for_conf = None
    elif joint_clean >= 1.0:
        expected_clones = 1.0
        clones_for_conf = 1
    else:
        expected_clones = round(1.0 / joint_clean, 2)
        clones_for_conf = int(math.ceil(math.log(1.0 - c) / math.log(1.0 - joint_clean)))

    n_dsbs = ploidy * loci_count
    pairwise_pairs = (n_dsbs * (n_dsbs - 1)) // 2

    if loci_count == 1:
        strategy_note = "Single-locus edit: no inter-locus translocation pairs; focus on on-target bystander purity and delivery."
    elif clones_for_conf is not None and clones_for_conf <= 24:
        strategy_note = "Simultaneous pooled base/prime editing is feasible within routine clonal screening while avoiding Cas9 DSB translocation pairs."
    else:
        strategy_note = "Joint clean yield drops exponentially with k; consider sequential editing rounds with clonal QC or enriching edited cells."

    return {
        "schema_id": SCHEMA_ID,
        "in_silico_only": True,
        "assumptions": "Assumes independent per-locus editing probabilities across target sites; does not model guide-competition saturation, Cas protein loading limits, or cell-fitness selection.",
        "inputs": {
            "loci_count": loci_count,
            "per_locus_cell_efficiencies": [round(e, 6) for e in efficiencies],
            "purity_per_locus": q,
            "confidence": c,
            "ploidy": ploidy,
        },
        "yield_metrics": {
            "joint_all_loci_edited_fraction": round(joint_edited, 6),
            "joint_all_loci_clean_fraction": round(joint_clean, 6),
            "expected_clones_for_1_clean_hit": expected_clones,
            "clones_needed_for_confidence": clones_for_conf,
        },
        "dsb_translocation_comparison": {
            "cas9_nuclease_simultaneous_dsbs": n_dsbs,
            "cas9_nuclease_pairwise_rearrangement_pairs": pairwise_pairs,
            "base_editor_deliberate_dsbs": 0,
            "summary": f"At k={loci_count} ({ploidy}n), active Cas9 nucleases create {n_dsbs} simultaneous DSBs ({pairwise_pairs} distinct break-end pairings capable of translocations/deletions), whereas nickase base editors introduce 0 deliberate DSBs.",
        },
        "strategy_note": strategy_note,
    }
