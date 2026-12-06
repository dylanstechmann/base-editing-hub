"""Diploid allele-to-cell coverage and tissue-mosaicism analytical simulator."""

from __future__ import annotations

import math
from typing import Any

SCHEMA_ID = "baseevidence-mosaicism-simulation/1"

CELL_STATES = (
    "homozygous_intended_only",
    "heterozygous_intended_only",
    "edited_with_bystander",
    "unedited",
)


def _validate_prob(value: float, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number between 0 and 1")
    num = float(value)
    if not (0.0 <= num <= 1.0):
        raise ValueError(f"{name} must be between 0 and 1 (got {value})")
    return num


def _allocate_largest_remainder(fractions: dict[str, float], total: int) -> dict[str, int]:
    """Deterministically allocate `total` integer cells summing identically to `total`."""
    raw = {k: fractions[k] * total for k in CELL_STATES}
    floors = {k: int(math.floor(raw[k])) for k in CELL_STATES}
    remainder = total - sum(floors.values())
    order = sorted(CELL_STATES, key=lambda k: (-(raw[k] - floors[k]), CELL_STATES.index(k)))
    for k in order[:remainder]:
        floors[k] += 1
    return floors


def simulate_mosaicism(
    *,
    delivery_fraction: float,
    per_allele_edit_prob: float,
    bystander_free_prob: float = 1.0,
    ploidy: int = 2,
    total_cells: int = 1000,
) -> dict[str, Any]:
    """Compute exact allele-to-cell genotype fractions and 100-cell tissue patch composition."""
    d = _validate_prob(delivery_fraction, "delivery_fraction")
    p = _validate_prob(per_allele_edit_prob, "per_allele_edit_prob")
    q = _validate_prob(bystander_free_prob, "bystander_free_prob")
    if type(ploidy) is not int or ploidy not in (1, 2):
        raise ValueError("ploidy must be integer 1 (haploid) or 2 (diploid)")
    if type(total_cells) is not int or total_cells <= 0:
        raise ValueError("total_cells must be a positive integer")

    p_clean = p * q
    p_bys = p * (1.0 - q)
    p0 = 1.0 - p

    if ploidy == 2:
        hom_clean = d * (p_clean ** 2)
        het_clean = d * 2.0 * p_clean * p0
        with_bys = d * (p_bys ** 2 + 2.0 * p_bys * (p_clean + p0))
        unedited = (1.0 - d) + d * (p0 ** 2)
        any_edited_cell = d * (1.0 - p0 ** 2)
        hom_any = d * (p ** 2)
        het_any = d * 2.0 * p * p0
    else:
        hom_clean = d * p_clean
        het_clean = 0.0
        with_bys = d * p_bys
        unedited = (1.0 - d) + d * p0
        any_edited_cell = d * p
        hom_any = d * p
        het_any = 0.0

    # Clamp microscopic floating-point drift while preserving sum == 1
    raw_fracs = {
        "homozygous_intended_only": max(0.0, hom_clean),
        "heterozygous_intended_only": max(0.0, het_clean),
        "edited_with_bystander": max(0.0, with_bys),
        "unedited": max(0.0, unedited),
    }

    bulk_ngs_allele = d * p
    bulk_clean_allele = d * p_clean
    ratio = round(any_edited_cell / bulk_ngs_allele, 6) if bulk_ngs_allele > 0.0 else None

    grid_counts = _allocate_largest_remainder(raw_fracs, 100)
    grid_cells: list[str] = []
    for state in CELL_STATES:
        grid_cells.extend([state] * grid_counts[state])

    expected_counts = _allocate_largest_remainder(raw_fracs, total_cells)

    # Qualitative uniformity readout (illustrative mosaicism risk for visible/uniform tissues)
    clean_any_cell = hom_clean + het_clean
    if unedited >= 0.99:
        uniformity = "virtually_unedited"
    elif hom_clean >= 0.85:
        uniformity = "high_biallelic_uniformity"
    elif clean_any_cell >= 0.80:
        uniformity = "high_dominant_coverage_mixed_zygosity"
    else:
        uniformity = "mosaic_patchwork"

    return {
        "schema_id": SCHEMA_ID,
        "in_silico_only": True,
        "assumptions": "Independent per-allele editing within reached cells; does not model cell-cycle selection, clonal expansion, or non-uniform spatial delivery gradients.",
        "inputs": {
            "delivery_fraction": d,
            "per_allele_edit_prob": p,
            "bystander_free_prob": q,
            "ploidy": ploidy,
            "total_cells": total_cells,
        },
        "cell_fractions": {k: round(v, 6) for k, v in raw_fracs.items()},
        "expected_cell_counts": expected_counts,
        "bulk_metrics": {
            "bulk_ngs_allele_fraction": round(bulk_ngs_allele, 6),
            "bulk_intended_only_allele_fraction": round(bulk_clean_allele, 6),
            "any_edited_cell_fraction": round(any_edited_cell, 6),
            "any_intended_only_clean_cell_fraction": round(clean_any_cell, 6),
            "homozygous_any_edited_cell_fraction": round(hom_any, 6),
            "heterozygous_any_edited_cell_fraction": round(het_any, 6),
            "allele_to_cell_ratio": ratio,
        },
        "mosaicism_profile": uniformity,
        "grid_100_counts": grid_counts,
        "grid_100_cells": grid_cells,
    }
