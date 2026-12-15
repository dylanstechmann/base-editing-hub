"""Deterministic fixed-population clonal-dynamics scenario arithmetic.

This module compares explicitly supplied hypothetical scenarios. It is not a
calibrated biological model and does not infer malignant conversion or clinical
cancer risk.
"""

from __future__ import annotations

import json
import math
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

SCHEMA_ID = "baseevidence-clonal-dynamics-simulation/1"
INPUT_SCHEMA_ID = "baseevidence-clonal-dynamics-input/1"

CLONE_ROLES = (
    "resident",
    "preexisting_somatic",
    "intended_clean",
    "unintended_bystander",
    "unintended_off_target",
    "other_engineered",
)

MAX_SCENARIOS = 16
MAX_CLONES_PER_SCENARIO = 128
MAX_EXPOSURE_WINDOWS_PER_SCENARIO = 64
MAX_STEPS = 10_000
MAX_CLONE_SAMPLES = 250_000
MAX_HORIZON_YEARS = 1_000.0
MAX_INPUT_BYTES = 10_000_000
_INITIAL_SUM_TOLERANCE = 1e-12
_GRID_TOLERANCE = 1e-9

LIMITATIONS = (
    "Fixed total population: all values are normalized fractions, never absolute cell counts.",
    "No mutation acquisition: a clone with zero initial fraction remains zero; no spontaneous clones are generated.",
    "No spatial structure, tissue architecture, spatial extent, or delivery model.",
    "No immune surveillance or immune-mediated clearance.",
    "No differentiation, dedifferentiation, or lineage transitions.",
    "No epigenetic state model; epigenetic reprogramming requires a separate state model.",
    "No malignant-conversion model, cancer probability, or clinical cancer-risk inference.",
    "No tissue-function model and no inference from clone expansion to neoplasia.",
    "Growth rates and exposure multipliers are hypothetical unless externally calibrated; no compound-specific numerical defaults are supplied.",
    "Assay non-detection is not absence: thresholds hide observable values only and never erase underlying fractions.",
    "Permanent DNA clone dynamics are distinct from reversible epigenetic/transcriptional editing and cosmetic pigmentation models.",
    "Outputs are deterministic scenario arithmetic and arithmetic scenario deltas, not safe/unsafe rankings.",
)


def _reject_constant(value: str) -> None:
    raise ValueError(f"non-finite JSON number is not allowed: {value}")


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON object key: {key}")
        result[key] = value
    return result


def load_clonal_dynamics_input(path: str | Path) -> dict[str, Any]:
    """Load a bounded UTF-8 JSON input, rejecting duplicates and NaN/Infinity."""
    source = Path(path)
    raw = source.read_bytes()
    if len(raw) > MAX_INPUT_BYTES:
        raise ValueError(f"clonal-dynamics input exceeds {MAX_INPUT_BYTES} bytes")
    try:
        document = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=_unique_object,
            parse_constant=_reject_constant,
        )
    except UnicodeDecodeError as error:
        raise ValueError("clonal-dynamics input must be UTF-8 JSON") from error
    if not isinstance(document, dict):
        raise ValueError("clonal-dynamics input must be a JSON object")
    return document


def _mapping(value: Any, name: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping) or any(not isinstance(key, str) for key in value):
        raise ValueError(f"{name} must be an object with string keys")
    return value


def _sequence(value: Any, name: str) -> Sequence[Any]:
    if isinstance(value, (str, bytes, bytearray)) or not isinstance(value, Sequence):
        raise ValueError(f"{name} must be a sequence")
    return value


def _keys(
    value: Mapping[str, Any],
    *,
    required: set[str],
    optional: set[str] = frozenset(),
    name: str,
) -> None:
    missing = sorted(required - value.keys())
    unknown = sorted(value.keys() - required - optional)
    if missing:
        raise ValueError(f"{name} is missing required field(s): {', '.join(missing)}")
    if unknown:
        raise ValueError(f"{name} has unknown field(s): {', '.join(unknown)}")


def _text(value: Any, name: str, *, maximum: int = 200, allow_empty: bool = False) -> str:
    if not isinstance(value, str) or (not allow_empty and not value.strip()):
        raise ValueError(f"{name} must be a {'string' if allow_empty else 'nonempty string'}")
    if len(value) > maximum:
        raise ValueError(f"{name} exceeds {maximum} characters")
    return value


def _number(value: Any, name: str) -> float:
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError(f"{name} must be a finite number (booleans are not numbers)")
    return float(value)


def _fraction(value: Any, name: str) -> float:
    number = _number(value, name)
    if not 0.0 <= number <= 1.0:
        raise ValueError(f"{name} must be between 0 and 1")
    return number


def _grid_index(value: float, step: float, name: str) -> int:
    quotient = value / step
    nearest = round(quotient)
    if not math.isclose(quotient, nearest, rel_tol=0.0, abs_tol=_GRID_TOLERANCE):
        raise ValueError(f"{name} must align with the step_years grid")
    return int(nearest)


def _validate_time(horizon_years: Any, step_years: Any) -> tuple[float, float, int]:
    horizon = _number(horizon_years, "horizon_years")
    step = _number(step_years, "step_years")
    if not 0.0 < horizon <= MAX_HORIZON_YEARS:
        raise ValueError(f"horizon_years must be greater than 0 and at most {MAX_HORIZON_YEARS}")
    if not 0.0 < step <= horizon:
        raise ValueError("step_years must be greater than 0 and no greater than horizon_years")
    step_count = _grid_index(horizon, step, "horizon_years")
    if step_count < 1 or step_count > MAX_STEPS:
        raise ValueError(f"horizon_years / step_years must produce 1..{MAX_STEPS} steps")
    return horizon, step, step_count


def _validate_clone(value: Any, ploidy: int, name: str) -> dict[str, Any]:
    clone = _mapping(value, name)
    _keys(
        clone,
        required={
            "id",
            "role",
            "locus",
            "initial_cell_fraction",
            "altered_alleles_per_cell",
            "baseline_net_growth_per_year",
        },
        optional={"notes"},
        name=name,
    )
    clone_id = _text(clone["id"], f"{name}.id")
    role = clone["role"]
    if role not in CLONE_ROLES:
        raise ValueError(f"{name}.role must be one of {', '.join(CLONE_ROLES)}")
    locus = _text(clone["locus"], f"{name}.locus")
    initial = _fraction(clone["initial_cell_fraction"], f"{name}.initial_cell_fraction")
    altered = clone["altered_alleles_per_cell"]
    if type(altered) is not int or not 0 <= altered <= ploidy:
        raise ValueError(f"{name}.altered_alleles_per_cell must be an integer from 0 to ploidy")
    growth = _number(clone["baseline_net_growth_per_year"], f"{name}.baseline_net_growth_per_year")
    notes = _text(clone.get("notes", ""), f"{name}.notes", maximum=4000, allow_empty=True)
    return {
        "id": clone_id,
        "role": role,
        "locus": locus,
        "initial_cell_fraction": initial,
        "altered_alleles_per_cell": altered,
        "baseline_net_growth_per_year": growth,
        "notes": notes,
    }


def _validate_exposure(
    value: Any,
    clone_ids: set[str],
    *,
    horizon: float,
    step: float,
    step_count: int,
    name: str,
) -> dict[str, Any]:
    exposure = _mapping(value, name)
    _keys(
        exposure,
        required={"id", "start_year", "end_year", "clone_net_growth_multipliers"},
        optional={"notes"},
        name=name,
    )
    exposure_id = _text(exposure["id"], f"{name}.id")
    start = _number(exposure["start_year"], f"{name}.start_year")
    end = _number(exposure["end_year"], f"{name}.end_year")
    if start < 0.0 or end > horizon or not start < end:
        raise ValueError(f"{name} requires 0 <= start_year < end_year <= horizon_years")
    start_step = _grid_index(start, step, f"{name}.start_year")
    end_step = _grid_index(end, step, f"{name}.end_year")
    if not 0 <= start_step < end_step <= step_count:
        raise ValueError(f"{name} exposure boundaries must describe a nonempty aligned interval")
    raw_multipliers = _mapping(exposure["clone_net_growth_multipliers"], f"{name}.clone_net_growth_multipliers")
    if set(raw_multipliers) != clone_ids:
        missing = sorted(clone_ids - raw_multipliers.keys())
        extra = sorted(raw_multipliers.keys() - clone_ids)
        raise ValueError(f"{name} multipliers must cover every clone exactly (missing={missing}, unknown={extra})")
    multipliers: dict[str, float] = {}
    for clone_id in sorted(clone_ids):
        multiplier = _number(raw_multipliers[clone_id], f"{name}.clone_net_growth_multipliers.{clone_id}")
        if multiplier < 0.0:
            raise ValueError(f"{name} multiplier for {clone_id} must be nonnegative")
        multipliers[clone_id] = multiplier
    notes = _text(exposure.get("notes", ""), f"{name}.notes", maximum=4000, allow_empty=True)
    return {
        "id": exposure_id,
        "start_year": start,
        "end_year": end,
        "start_step": start_step,
        "end_step": end_step,
        "clone_net_growth_multipliers": multipliers,
        "notes": notes,
    }


def _validate_scenarios(
    scenarios: Sequence[Mapping[str, Any]],
    *,
    ploidy: int,
    horizon: float,
    step: float,
    step_count: int,
) -> list[dict[str, Any]]:
    if not scenarios:
        raise ValueError("scenarios must be nonempty")
    if len(scenarios) > MAX_SCENARIOS:
        raise ValueError(f"at most {MAX_SCENARIOS} scenarios are allowed")
    validated: list[dict[str, Any]] = []
    scenario_ids: set[str] = set()
    total_clone_samples = 0
    for scenario_index, raw_scenario in enumerate(scenarios):
        name = f"scenarios[{scenario_index}]"
        scenario = _mapping(raw_scenario, name)
        _keys(scenario, required={"id", "description", "clones"}, optional={"exposure_windows"}, name=name)
        scenario_id = _text(scenario["id"], f"{name}.id")
        if scenario_id in scenario_ids:
            raise ValueError(f"duplicate scenario id: {scenario_id}")
        scenario_ids.add(scenario_id)
        description = _text(scenario["description"], f"{name}.description", maximum=4000)
        raw_clones = _sequence(scenario["clones"], f"{name}.clones")
        if not raw_clones:
            raise ValueError(f"{name}.clones must be nonempty")
        if len(raw_clones) > MAX_CLONES_PER_SCENARIO:
            raise ValueError(f"{name} exceeds {MAX_CLONES_PER_SCENARIO} clones")
        clones: list[dict[str, Any]] = []
        clone_ids: set[str] = set()
        for clone_index, raw_clone in enumerate(raw_clones):
            clone = _validate_clone(raw_clone, ploidy, f"{name}.clones[{clone_index}]")
            if clone["id"] in clone_ids:
                raise ValueError(f"{name} has duplicate clone id: {clone['id']}")
            clone_ids.add(clone["id"])
            clones.append(clone)
        initial_total = math.fsum(clone["initial_cell_fraction"] for clone in clones)
        if not math.isfinite(initial_total) or not math.isclose(
            initial_total, 1.0, rel_tol=0.0, abs_tol=_INITIAL_SUM_TOLERANCE
        ):
            raise ValueError(f"{name} initial_cell_fraction values must sum to 1 within {_INITIAL_SUM_TOLERANCE}")
        for clone in clones:
            clone["initial_cell_fraction"] /= initial_total
        raw_exposures = _sequence(scenario.get("exposure_windows", []), f"{name}.exposure_windows")
        if len(raw_exposures) > MAX_EXPOSURE_WINDOWS_PER_SCENARIO:
            raise ValueError(f"{name} exceeds {MAX_EXPOSURE_WINDOWS_PER_SCENARIO} exposure windows")
        exposures: list[dict[str, Any]] = []
        exposure_ids: set[str] = set()
        for exposure_index, raw_exposure in enumerate(raw_exposures):
            exposure = _validate_exposure(
                raw_exposure,
                clone_ids,
                horizon=horizon,
                step=step,
                step_count=step_count,
                name=f"{name}.exposure_windows[{exposure_index}]",
            )
            if exposure["id"] in exposure_ids:
                raise ValueError(f"{name} has duplicate exposure id: {exposure['id']}")
            exposure_ids.add(exposure["id"])
            exposures.append(exposure)
        total_clone_samples += (step_count + 1) * len(clones)
        if total_clone_samples > MAX_CLONE_SAMPLES:
            raise ValueError(f"simulation would exceed {MAX_CLONE_SAMPLES} clone samples; reduce scenarios, clones, or steps")
        validated.append(
            {
                "id": scenario_id,
                "description": description,
                "clones": clones,
                "exposure_windows": exposures,
            }
        )
    return validated


def _role_totals(clones: Sequence[Mapping[str, Any]], fractions: Sequence[float]) -> dict[str, float]:
    totals = {role: 0.0 for role in CLONE_ROLES}
    for clone, fraction in zip(clones, fractions, strict=True):
        totals[clone["role"]] += fraction
    return totals


def _sample(
    clones: Sequence[Mapping[str, Any]],
    fractions: Sequence[float],
    thresholds: Mapping[str, float],
    ploidy: int,
    time_years: float,
    active_exposure_ids: list[str],
) -> dict[str, Any]:
    clone_samples: dict[str, Any] = {}
    for clone, fraction in zip(clones, fractions, strict=True):
        variant_allele_fraction = fraction * clone["altered_alleles_per_cell"] / ploidy
        detected = fraction > 0.0 and fraction >= thresholds[clone["locus"]]
        clone_samples[clone["id"]] = {
            "cell_fraction": fraction,
            "locus_variant_allele_fraction": variant_allele_fraction,
            "assay_detected": detected,
            "assay_observable_cell_fraction": fraction if detected else None,
            "assay_observable_locus_variant_allele_fraction": variant_allele_fraction if detected else None,
        }
    roles = _role_totals(clones, fractions)
    return {
        "time_years": time_years,
        "active_exposure_window_ids": active_exposure_ids,
        "clones": clone_samples,
        "role_cell_fractions": roles,
        "intended_clean_cell_fraction": roles["intended_clean"],
        "unintended_edit_cell_fraction": roles["unintended_bystander"] + roles["unintended_off_target"],
    }


def _advance(
    clones: Sequence[Mapping[str, Any]],
    exposures: Sequence[Mapping[str, Any]],
    fractions: Sequence[float],
    step: float,
    step_index: int,
) -> tuple[list[float], list[str]]:
    active_ids: list[str] = []
    multipliers = {clone["id"]: 1.0 for clone in clones}
    for exposure in exposures:
        if exposure["start_step"] <= step_index < exposure["end_step"]:
            active_ids.append(exposure["id"])
            for clone in clones:
                clone_id = clone["id"]
                multipliers[clone_id] *= exposure["clone_net_growth_multipliers"][clone_id]
    exponents: list[float] = []
    for clone in clones:
        clone_id = clone["id"]
        multiplier = multipliers[clone_id]
        exponent = clone["baseline_net_growth_per_year"] * step * multiplier
        if not math.isfinite(exponent):
            raise ValueError(f"non-finite effective growth exponent for clone {clone_id} at step {step_index}")
        exponents.append(exponent)
    max_exponent = max(exponents)
    weights = [
        fraction * math.exp(exponent - max_exponent) if fraction > 0.0 else 0.0
        for fraction, exponent in zip(fractions, exponents, strict=True)
    ]
    total = math.fsum(weights)
    if not math.isfinite(total) or total <= 0.0:
        raise ValueError(f"normalization failed at step {step_index}; check extreme growth values")
    return [weight / total for weight in weights], active_ids


def _fold_change(final: float, initial: float) -> float | None:
    return final / initial if initial > 0.0 else None


def _clone_summary(samples: Sequence[Mapping[str, Any]], clone_id: str) -> dict[str, Any]:
    values = [sample["clones"][clone_id] for sample in samples]
    initial = values[0]["cell_fraction"]
    final = values[-1]["cell_fraction"]
    initial_vaf = values[0]["locus_variant_allele_fraction"]
    final_vaf = values[-1]["locus_variant_allele_fraction"]
    first_detection = next((sample["time_years"] for sample, value in zip(samples, values, strict=True) if value["assay_detected"]), None)
    return {
        "initial_cell_fraction": initial,
        "final_cell_fraction": final,
        "max_cell_fraction": max(value["cell_fraction"] for value in values),
        "cell_fraction_fold_change": _fold_change(final, initial),
        "initial_locus_variant_allele_fraction": initial_vaf,
        "final_locus_variant_allele_fraction": final_vaf,
        "max_locus_variant_allele_fraction": max(value["locus_variant_allele_fraction"] for value in values),
        "locus_variant_allele_fraction_fold_change": _fold_change(final_vaf, initial_vaf),
        "first_assay_detection_year": first_detection,
    }


def _role_summary(samples: Sequence[Mapping[str, Any]], role: str) -> dict[str, Any]:
    values = [sample["role_cell_fractions"][role] for sample in samples]
    return {
        "initial_cell_fraction": values[0],
        "final_cell_fraction": values[-1],
        "max_cell_fraction": max(values),
        "cell_fraction_fold_change": _fold_change(values[-1], values[0]),
    }


def _scenario_summaries(scenario: Mapping[str, Any], samples: Sequence[Mapping[str, Any]]) -> tuple[dict[str, Any], dict[str, Any]]:
    clone_summary = {clone["id"]: _clone_summary(samples, clone["id"]) for clone in scenario["clones"]}
    role_summary = {role: _role_summary(samples, role) for role in CLONE_ROLES}
    return clone_summary, role_summary


def _comparison(scenario: Mapping[str, Any], baseline: Mapping[str, Any]) -> dict[str, Any]:
    clone_deltas: dict[str, Any] = {}
    clone_ids = list(baseline["clone_summary"])
    clone_ids.extend(clone_id for clone_id in scenario["clone_summary"] if clone_id not in baseline["clone_summary"])
    for clone_id in clone_ids:
        current = scenario["clone_summary"].get(clone_id)
        reference = baseline["clone_summary"].get(clone_id)
        if current is None or reference is None:
            clone_deltas[clone_id] = None
            continue
        clone_deltas[clone_id] = {
            "initial_cell_fraction": current["initial_cell_fraction"] - reference["initial_cell_fraction"],
            "final_cell_fraction": current["final_cell_fraction"] - reference["final_cell_fraction"],
            "max_cell_fraction": current["max_cell_fraction"] - reference["max_cell_fraction"],
            "initial_locus_variant_allele_fraction": current["initial_locus_variant_allele_fraction"] - reference["initial_locus_variant_allele_fraction"],
            "final_locus_variant_allele_fraction": current["final_locus_variant_allele_fraction"] - reference["final_locus_variant_allele_fraction"],
            "max_locus_variant_allele_fraction": current["max_locus_variant_allele_fraction"] - reference["max_locus_variant_allele_fraction"],
        }
    role_deltas: dict[str, Any] = {}
    for role in CLONE_ROLES:
        current = scenario["role_summary"][role]
        reference = baseline["role_summary"][role]
        role_deltas[role] = {
            "initial_cell_fraction": current["initial_cell_fraction"] - reference["initial_cell_fraction"],
            "final_cell_fraction": current["final_cell_fraction"] - reference["final_cell_fraction"],
            "max_cell_fraction": current["max_cell_fraction"] - reference["max_cell_fraction"],
        }
    current_final = scenario["samples"][-1]
    baseline_final = baseline["samples"][-1]
    return {
        "scenario_id": scenario["id"],
        "baseline_scenario_id": baseline["id"],
        "clone_deltas": clone_deltas,
        "role_cell_fraction_deltas": role_deltas,
        "final_intended_clean_cell_fraction_delta": current_final["intended_clean_cell_fraction"] - baseline_final["intended_clean_cell_fraction"],
        "final_unintended_edit_cell_fraction_delta": current_final["unintended_edit_cell_fraction"] - baseline_final["unintended_edit_cell_fraction"],
    }


def simulate_clonal_dynamics(
    scenarios: Sequence[Mapping[str, Any]],
    *,
    horizon_years: float,
    step_years: float,
    ploidy: int,
    detection_threshold_cell_fraction: Mapping[str, float],
) -> dict[str, Any]:
    """Simulate normalized clone fractions on an aligned piecewise-constant grid.

    The exact update for one interval is
    ``f_i' = f_i exp(r_i dt m_i) / sum_j(f_j exp(r_j dt m_j))``.
    """
    if type(ploidy) is not int or ploidy not in (1, 2):
        raise ValueError("ploidy must be integer 1 (haploid) or 2 (diploid)")
    horizon, step, step_count = _validate_time(horizon_years, step_years)
    raw_scenarios = _sequence(scenarios, "scenarios")
    validated = _validate_scenarios(
        raw_scenarios,
        ploidy=ploidy,
        horizon=horizon,
        step=step,
        step_count=step_count,
    )
    raw_thresholds = _mapping(detection_threshold_cell_fraction, "detection_threshold_cell_fraction")
    loci = {clone["locus"] for scenario in validated for clone in scenario["clones"]}
    if set(raw_thresholds) != loci:
        missing = sorted(loci - raw_thresholds.keys())
        extra = sorted(raw_thresholds.keys() - loci)
        raise ValueError(f"detection thresholds must cover every tracked locus exactly (missing={missing}, unknown={extra})")
    thresholds = {
        locus: _fraction(raw_thresholds[locus], f"detection_threshold_cell_fraction.{locus}")
        for locus in sorted(loci)
    }

    scenario_reports: list[dict[str, Any]] = []
    for scenario in validated:
        clones = scenario["clones"]
        exposures = scenario["exposure_windows"]
        fractions = [clone["initial_cell_fraction"] for clone in clones]
        initial_active_ids = [
            exposure["id"] for exposure in exposures if exposure["start_step"] == 0
        ]
        samples = [
            _sample(
                clones,
                fractions,
                thresholds,
                ploidy,
                0.0,
                initial_active_ids,
            )
        ]
        for step_index in range(step_count):
            fractions, _ = _advance(clones, exposures, fractions, step, step_index)
            next_step = step_index + 1
            active_ids = [
                exposure["id"]
                for exposure in exposures
                if next_step < step_count and exposure["start_step"] <= next_step < exposure["end_step"]
            ]
            samples.append(
                _sample(
                    clones,
                    fractions,
                    thresholds,
                    ploidy,
                    horizon if next_step == step_count else next_step * step,
                    active_ids,
                )
            )
        clone_summary, role_summary = _scenario_summaries(scenario, samples)
        public_exposures = [
            {
                "id": exposure["id"],
                "start_year": exposure["start_year"],
                "end_year": exposure["end_year"],
                "clone_net_growth_multipliers": exposure["clone_net_growth_multipliers"],
                "notes": exposure["notes"],
            }
            for exposure in exposures
        ]
        scenario_reports.append(
            {
                "id": scenario["id"],
                "description": scenario["description"],
                "clones": clones,
                "exposure_windows": public_exposures,
                "samples": samples,
                "clone_summary": clone_summary,
                "role_summary": role_summary,
            }
        )

    comparisons = [_comparison(scenario, scenario_reports[0]) for scenario in scenario_reports[1:]]
    return {
        "schema_id": SCHEMA_ID,
        "in_silico_only": True,
        "model_kind": "deterministic_fixed_population_clonal_dynamics_scenario_arithmetic",
        "inputs": {
            "horizon_years": horizon,
            "step_years": step,
            "step_count": step_count,
            "ploidy": ploidy,
            "detection_threshold_cell_fraction": thresholds,
        },
        "scenarios": scenario_reports,
        "scenario_comparisons": comparisons,
        "comparison_basis": "Arithmetic deltas versus the first scenario; unmatched clone IDs have null deltas; no safety or clinical ranking.",
        "limitations": list(LIMITATIONS),
    }


def simulate_clonal_dynamics_input(document: Mapping[str, Any]) -> dict[str, Any]:
    """Validate a schemaed input object and run the clonal-dynamics simulator."""
    document = _mapping(document, "clonal-dynamics input")
    _keys(
        document,
        required={
            "schema_id",
            "horizon_years",
            "step_years",
            "ploidy",
            "detection_threshold_cell_fraction",
            "scenarios",
        },
        name="clonal-dynamics input",
    )
    if document["schema_id"] != INPUT_SCHEMA_ID:
        raise ValueError(f"schema_id must be {INPUT_SCHEMA_ID}")
    return simulate_clonal_dynamics(
        document["scenarios"],
        horizon_years=document["horizon_years"],
        step_years=document["step_years"],
        ploidy=document["ploidy"],
        detection_threshold_cell_fraction=document["detection_threshold_cell_fraction"],
    )


def encode_clonal_dynamics(report: Mapping[str, Any]) -> bytes:
    """Encode one deterministic finite JSON report with a trailing newline."""
    return (json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")
