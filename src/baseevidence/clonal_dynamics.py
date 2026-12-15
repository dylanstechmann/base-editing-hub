"""Deterministic fixed-population clonal-dynamics scenario arithmetic.

This module compares explicitly supplied hypothetical scenarios. It is not a
calibrated biological model and does not infer malignant conversion or clinical
cancer risk.
"""

from __future__ import annotations

import json
import math
from collections.abc import Mapping, Sequence
from decimal import Decimal, localcontext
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
_LN2 = math.log(2.0)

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
    "Clone-cell thresholds are not variant-assay or bulk-sequencing sensitivity; non-detection is not absence.",
    "Linear floats can underflow positive fractions to display zero; finite logs preserve state, flags mark underflow, and affected comparison deltas are null with log2 ratios instead of misleading numeric zeros.",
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
    if type(value) not in (int, float):
        raise ValueError(f"{name} must be a finite number (booleans are not numbers)")
    try:
        number = float(value)
    except (OverflowError, ValueError) as error:
        raise ValueError(f"{name} must be a finite number") from error
    if not math.isfinite(number):
        raise ValueError(f"{name} must be a finite number (booleans are not numbers)")
    return number


def _fraction(value: Any, name: str) -> float:
    number = _number(value, name)
    if not 0.0 <= number <= 1.0:
        raise ValueError(f"{name} must be between 0 and 1")
    return number


def _grid_index(value: float, step: float, name: str) -> int:
    quotient = value / step
    if not math.isfinite(quotient):
        raise ValueError(f"{name} / step_years must be a finite grid index")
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


def _log_sum_exp(values: Sequence[float | None]) -> float | None:
    """Return a finite log sum, or None only when every input is structural zero."""
    present = [value for value in values if value is not None]
    if not present:
        return None
    maximum = max(present)
    total = math.fsum(math.exp(value - maximum) for value in present)
    result = maximum + math.log(total)
    if not math.isfinite(result):
        raise ValueError("log-sum-exp normalization produced a non-finite value")
    return result


def _linear_from_log(log_fraction: float | None) -> tuple[float, bool]:
    """Return linear display value and whether a positive state underflowed to zero."""
    if log_fraction is None:
        return 0.0, False
    linear = math.exp(log_fraction)
    return linear, linear == 0.0


def _role_log_totals(
    clones: Sequence[Mapping[str, Any]],
    log_fractions: Sequence[float | None],
) -> dict[str, float | None]:
    return {
        role: _log_sum_exp([
            log_fraction
            for clone, log_fraction in zip(clones, log_fractions, strict=True)
            if clone["role"] == role
        ])
        for role in CLONE_ROLES
    }


def _sample(
    clones: Sequence[Mapping[str, Any]],
    log_fractions: Sequence[float | None],
    thresholds: Mapping[str, float],
    ploidy: int,
    time_years: float,
    active_exposure_ids: list[str],
) -> dict[str, Any]:
    clone_samples: dict[str, Any] = {}
    for clone, log_cell_fraction in zip(clones, log_fractions, strict=True):
        cell_fraction, cell_underflow = _linear_from_log(log_cell_fraction)
        altered = clone["altered_alleles_per_cell"]
        if altered > 0 and log_cell_fraction is not None:
            log_vaf = log_cell_fraction + math.log(altered / ploidy)
            vaf, vaf_underflow = _linear_from_log(log_vaf)
        else:
            log_vaf = None
            vaf = 0.0
            vaf_underflow = False
        threshold = thresholds[clone["locus"]]
        threshold_met = log_cell_fraction is not None and (
            threshold == 0.0 or log_cell_fraction >= math.log(threshold)
        )
        clone_samples[clone["id"]] = {
            "cell_fraction": cell_fraction,
            "log_cell_fraction": log_cell_fraction,
            "cell_fraction_float_underflow": cell_underflow,
            "locus_variant_allele_fraction": vaf,
            "log_locus_variant_allele_fraction": log_vaf,
            "locus_variant_allele_fraction_float_underflow": vaf_underflow,
            "clone_threshold_met": threshold_met,
            "clone_threshold_observable_cell_fraction": cell_fraction if threshold_met else None,
            "clone_threshold_observable_locus_variant_allele_fraction": vaf if threshold_met else None,
        }
    role_logs = _role_log_totals(clones, log_fractions)
    role_values: dict[str, float] = {}
    role_underflow: dict[str, bool] = {}
    for role, log_total in role_logs.items():
        role_values[role], role_underflow[role] = _linear_from_log(log_total)
    unintended_log = _log_sum_exp([
        role_logs["unintended_bystander"],
        role_logs["unintended_off_target"],
    ])
    unintended_linear, unintended_underflow = _linear_from_log(unintended_log)
    intended_log = role_logs["intended_clean"]
    intended_linear, intended_underflow = _linear_from_log(intended_log)
    return {
        "time_years": time_years,
        "active_exposure_window_ids": active_exposure_ids,
        "clones": clone_samples,
        "role_cell_fractions": role_values,
        "log_role_cell_fractions": role_logs,
        "role_cell_fraction_float_underflow": role_underflow,
        "intended_clean_cell_fraction": intended_linear,
        "log_intended_clean_cell_fraction": intended_log,
        "intended_clean_cell_fraction_float_underflow": intended_underflow,
        "unintended_edit_cell_fraction": unintended_linear,
        "log_unintended_edit_cell_fraction": unintended_log,
        "unintended_edit_cell_fraction_float_underflow": unintended_underflow,
    }


def _advance(
    clones: Sequence[Mapping[str, Any]],
    exposures: Sequence[Mapping[str, Any]],
    log_fractions: Sequence[float | None],
    step: float,
    step_index: int,
) -> tuple[list[float | None], list[str]]:
    active_ids: list[str] = []
    multipliers = {clone["id"]: 1.0 for clone in clones}
    for exposure in exposures:
        if exposure["start_step"] <= step_index < exposure["end_step"]:
            active_ids.append(exposure["id"])
            for clone in clones:
                clone_id = clone["id"]
                multipliers[clone_id] *= exposure["clone_net_growth_multipliers"][clone_id]
    log_weights: list[float | None] = []
    for clone, log_fraction in zip(clones, log_fractions, strict=True):
        clone_id = clone["id"]
        if log_fraction is None:
            log_weights.append(None)
            continue
        exponent = clone["baseline_net_growth_per_year"] * step * multipliers[clone_id]
        log_weight = log_fraction + exponent
        if not math.isfinite(exponent) or not math.isfinite(log_weight):
            raise ValueError(f"non-finite effective log weight for clone {clone_id} at step {step_index}")
        log_weights.append(log_weight)
    normalizer = _log_sum_exp(log_weights)
    if normalizer is None:
        raise ValueError(f"normalization failed at step {step_index}; every clone is a structural zero")
    normalized: list[float | None] = []
    for clone, log_weight in zip(clones, log_weights, strict=True):
        if log_weight is None:
            normalized.append(None)
            continue
        log_fraction = log_weight - normalizer
        if not math.isfinite(log_fraction):
            raise ValueError(f"non-finite normalized log fraction for clone {clone['id']} at step {step_index}")
        normalized.append(log_fraction)
    return normalized, active_ids


def _log2_difference(final: float, initial: float) -> float | int:
    """Compute a finite base-2 log ratio without requiring a linear ratio."""
    log_ratio = final - initial
    if math.isfinite(log_ratio):
        result = log_ratio / _LN2
        if math.isfinite(result):
            return result
    scale = max(1.0, abs(final), abs(initial))
    result = ((final / scale) / _LN2 - (initial / scale) / _LN2) * scale
    if math.isfinite(result):
        return result
    # Extreme finite floats can have a log2 difference beyond float range.
    # JSON integers remain finite strict-JSON numbers, so retain that magnitude.
    with localcontext() as context:
        context.prec = 80
        exact = (Decimal.from_float(final) - Decimal.from_float(initial)) / Decimal.from_float(_LN2)
        as_float = float(exact)
        return as_float if math.isfinite(as_float) else int(exact)


def _fold_metrics(log_values: Sequence[float | None], prefix: str) -> dict[str, Any]:
    initial = log_values[0]
    final = log_values[-1]
    log2_key = f"log2_{prefix}_fold_change"
    linear_key = f"{prefix}_fold_change"
    status_key = f"{prefix}_fold_change_status"
    if initial is None or final is None:
        return {
            linear_key: None,
            log2_key: None,
            status_key: "undefined_zero_denominator",
        }
    log2_fold_change = _log2_difference(final, initial)
    log_ratio = final - initial
    try:
        linear = math.exp(log_ratio)
    except OverflowError:
        linear = math.inf
    if math.isinf(linear):
        return {linear_key: None, log2_key: log2_fold_change, status_key: "overflow"}
    if linear == 0.0:
        return {linear_key: None, log2_key: log2_fold_change, status_key: "underflow"}
    return {linear_key: linear, log2_key: log2_fold_change, status_key: "defined"}


def _state_summary(log_values: Sequence[float | None], prefix: str) -> dict[str, Any]:
    initial_log = log_values[0]
    final_log = log_values[-1]
    max_log = max((value for value in log_values if value is not None), default=None)
    initial, initial_underflow = _linear_from_log(initial_log)
    final, final_underflow = _linear_from_log(final_log)
    maximum, max_underflow = _linear_from_log(max_log)
    return {
        f"initial_{prefix}": initial,
        f"initial_log_{prefix}": initial_log,
        f"initial_{prefix}_float_underflow": initial_underflow,
        f"final_{prefix}": final,
        f"final_log_{prefix}": final_log,
        f"final_{prefix}_float_underflow": final_underflow,
        f"max_{prefix}": maximum,
        f"max_log_{prefix}": max_log,
        f"max_{prefix}_float_underflow": max_underflow,
        **_fold_metrics(log_values, prefix),
    }


def _clone_summary(samples: Sequence[Mapping[str, Any]], clone_id: str) -> dict[str, Any]:
    values = [sample["clones"][clone_id] for sample in samples]
    cell_logs = [value["log_cell_fraction"] for value in values]
    vaf_logs = [value["log_locus_variant_allele_fraction"] for value in values]
    first_sampled_threshold = next(
        (
            sample["time_years"]
            for sample, value in zip(samples, values, strict=True)
            if value["clone_threshold_met"]
        ),
        None,
    )
    return {
        **_state_summary(cell_logs, "cell_fraction"),
        **_state_summary(vaf_logs, "locus_variant_allele_fraction"),
        "first_sampled_clone_threshold_year": first_sampled_threshold,
    }


def _role_summary(samples: Sequence[Mapping[str, Any]], role: str) -> dict[str, Any]:
    log_values = [sample["log_role_cell_fractions"][role] for sample in samples]
    return _state_summary(log_values, "cell_fraction")


def _scenario_summaries(scenario: Mapping[str, Any], samples: Sequence[Mapping[str, Any]]) -> tuple[dict[str, Any], dict[str, Any]]:
    clone_summary = {clone["id"]: _clone_summary(samples, clone["id"]) for clone in scenario["clones"]}
    role_summary = {role: _role_summary(samples, role) for role in CLONE_ROLES}
    return clone_summary, role_summary


def _identity(clone: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "role": clone["role"],
        "locus": clone["locus"],
        "altered_alleles_per_cell": clone["altered_alleles_per_cell"],
    }


def _comparison_delta(
    current_linear: float,
    reference_linear: float,
    current_log: float | None,
    reference_log: float | None,
    current_underflow: bool,
    reference_underflow: bool,
) -> dict[str, Any]:
    """Compare display fractions without hiding underflowed log-state changes."""
    underflowed = current_underflow or reference_underflow
    return {
        "linear_delta": None if underflowed else current_linear - reference_linear,
        "status": "underflowed_operand" if underflowed else "defined",
        "log2_ratio": (
            _log2_difference(current_log, reference_log)
            if current_log is not None and reference_log is not None
            else None
        ),
    }


def _summary_comparison_deltas(
    current: Mapping[str, Any],
    reference: Mapping[str, Any],
    prefixes: Sequence[str],
) -> dict[str, Any]:
    deltas: dict[str, Any] = {}
    for prefix in prefixes:
        for period in ("initial", "final", "max"):
            metric = f"{period}_{prefix}"
            deltas[metric] = _comparison_delta(
                current[metric],
                reference[metric],
                current[f"{period}_log_{prefix}"],
                reference[f"{period}_log_{prefix}"],
                current[f"{period}_{prefix}_float_underflow"],
                reference[f"{period}_{prefix}_float_underflow"],
            )
    return deltas


def _comparison(scenario: Mapping[str, Any], baseline: Mapping[str, Any]) -> dict[str, Any]:
    clone_deltas: dict[str, Any] = {}
    baseline_identities = {clone["id"]: clone for clone in baseline["clones"]}
    scenario_identities = {clone["id"]: clone for clone in scenario["clones"]}
    clone_ids = list(baseline["clone_summary"])
    clone_ids.extend(clone_id for clone_id in scenario["clone_summary"] if clone_id not in baseline["clone_summary"])
    for clone_id in clone_ids:
        current = scenario["clone_summary"].get(clone_id)
        reference = baseline["clone_summary"].get(clone_id)
        current_identity = scenario_identities.get(clone_id)
        reference_identity = baseline_identities.get(clone_id)
        if current is None or reference is None or current_identity is None or reference_identity is None:
            clone_deltas[clone_id] = {
                "status": "unmatched",
                "baseline_clone_present": reference is not None,
                "scenario_clone_present": current is not None,
                "deltas": None,
            }
            continue
        current_identity_fields = _identity(current_identity)
        reference_identity_fields = _identity(reference_identity)
        mismatched = sorted(
            field
            for field in current_identity_fields
            if current_identity_fields[field] != reference_identity_fields[field]
        )
        if mismatched:
            clone_deltas[clone_id] = {
                "status": "incompatible_identity",
                "mismatched_identity_fields": mismatched,
                "baseline_identity": reference_identity_fields,
                "scenario_identity": current_identity_fields,
                "deltas": None,
            }
            continue
        clone_deltas[clone_id] = {
            "status": "comparable",
            "identity": current_identity_fields,
            "deltas": _summary_comparison_deltas(
                current,
                reference,
                ("cell_fraction", "locus_variant_allele_fraction"),
            ),
        }
    role_deltas: dict[str, Any] = {}
    for role in CLONE_ROLES:
        current = scenario["role_summary"][role]
        reference = baseline["role_summary"][role]
        role_deltas[role] = _summary_comparison_deltas(current, reference, ("cell_fraction",))
    current_final = scenario["samples"][-1]
    baseline_final = baseline["samples"][-1]
    return {
        "scenario_id": scenario["id"],
        "baseline_scenario_id": baseline["id"],
        "clone_deltas": clone_deltas,
        "role_cell_fraction_deltas": role_deltas,
        "final_intended_clean_cell_fraction_delta": _comparison_delta(
            current_final["intended_clean_cell_fraction"],
            baseline_final["intended_clean_cell_fraction"],
            current_final["log_intended_clean_cell_fraction"],
            baseline_final["log_intended_clean_cell_fraction"],
            current_final["intended_clean_cell_fraction_float_underflow"],
            baseline_final["intended_clean_cell_fraction_float_underflow"],
        ),
        "final_unintended_edit_cell_fraction_delta": _comparison_delta(
            current_final["unintended_edit_cell_fraction"],
            baseline_final["unintended_edit_cell_fraction"],
            current_final["log_unintended_edit_cell_fraction"],
            baseline_final["log_unintended_edit_cell_fraction"],
            current_final["unintended_edit_cell_fraction_float_underflow"],
            baseline_final["unintended_edit_cell_fraction_float_underflow"],
        ),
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
    Internally, positive states are log-fractions normalized with log-sum-exp;
    only an initially zero clone has a null log state.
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
        log_fractions = [
            None if clone["initial_cell_fraction"] == 0.0 else math.log(clone["initial_cell_fraction"])
            for clone in clones
        ]
        initial_active_ids = [
            exposure["id"] for exposure in exposures if exposure["start_step"] == 0
        ]
        samples = [
            _sample(
                clones,
                log_fractions,
                thresholds,
                ploidy,
                0.0,
                initial_active_ids,
            )
        ]
        for step_index in range(step_count):
            log_fractions, _ = _advance(clones, exposures, log_fractions, step, step_index)
            next_step = step_index + 1
            active_ids = [
                exposure["id"]
                for exposure in exposures
                if next_step < step_count and exposure["start_step"] <= next_step < exposure["end_step"]
            ]
            samples.append(
                _sample(
                    clones,
                    log_fractions,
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
        "comparison_basis": "Compatible identities report linear deltas only when neither operand underflowed; otherwise linear_delta is null with underflowed_operand status. Each initial/final/max clone, role, and aggregate metric also reports a log2_ratio for non-null log operands. Unmatched or incompatible identities have explicit metadata and null deltas; no safety or clinical ranking.",
        "state_representation": "Internal log-fractions and log-sum-exp normalization preserve every positive initial clone; linear float underflow is flagged and is not structural extinction.",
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
