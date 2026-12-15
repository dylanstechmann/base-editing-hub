"""Deterministic independent-axis epigenetic-state scenario arithmetic.

The normalized scalars in this module are abstract sensitivity inputs, not
methylation clocks, inferred cell states, functional rejuvenation measures, or
clinical predictions.
"""

from __future__ import annotations

import json
import math
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

SCHEMA_ID = "baseevidence-epigenetic-dynamics-simulation/1"
INPUT_SCHEMA_ID = "baseevidence-epigenetic-dynamics-input/1"

STATE_KINDS = (
    "chromatin_accessibility",
    "lineage_identity",
    "heterochromatin_homeostasis",
    "repeat_derepression",
    "surrogate_marker",
    "other_epigenetic",
)

MAX_SCENARIOS = 16
MAX_STATES_PER_SCENARIO = 128
MAX_INTERVENTION_WINDOWS_PER_SCENARIO = 64
MAX_EXPOSURE_WINDOWS_PER_SCENARIO = 64
MAX_STEPS = 10_000
MAX_STATE_SAMPLES = 250_000
MAX_POST_WITHDRAWAL_RECORDS = 100_000
MAX_SAMPLED_ACTIVE_ID_REFERENCES = 250_000
MAX_SAMPLED_ACTIVE_ID_JSON_BYTES = 20_000_000
MAX_HORIZON_YEARS = 1_000.0
MAX_INPUT_BYTES = 10_000_000
_GRID_TOLERANCE = 1e-9
_ACTIVE_ID_JSON_DELIMITER_BYTES = 4

LIMITATIONS = (
    "Abstract independent normalized scalar axes only; states are not aggregated into a youth, rejuvenation, efficacy, or safety score.",
    "A surrogate_marker axis is only the declared scalar surrogate and must never be relabeled as functional benefit.",
    "No actual chromatin-state or lineage-state inference, methylation-clock calibration, epigenetic-age estimate, or cell-state simulation.",
    "No delivery, cell heterogeneity, DNA mutation, clonal dynamics, immune response, oncogenic transformation, teratoma, or dysplasia model.",
    "No spatial structure, tissue-function model, post-withdrawal physiological-function measurement, functional rejuvenation claim, or clinical claim.",
    "Drift rates, intervention rates and targets, and environmental effects are hypothetical unless externally calibrated; no compound-specific numerical defaults are supplied.",
    "Raw state-shift retention is not causal efficacy and may be negative or exceed one because of drift, exposures, and other intervention windows.",
    "Baseline-adjusted integrated-area deltas are arithmetic scenario comparisons and are distinct from raw post-withdrawal retention; neither is a safe/effective ranking.",
    "Model outputs cannot satisfy the regen desk's donor, necropsy, teratoma/dysplasia/tumor, or functional-durability denominators.",
    "Permanent DNA clone dynamics and these reversible-looking scalar state dynamics are separate composable scenario models; neither supplies the other's empirical parameters or outcomes.",
)

_RAW_RETENTION_NOTE = (
    "RAW state-shift retention only, not causal efficacy or functional durability. "
    "It includes drift, environmental exposures, and all other intervention windows."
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


def load_epigenetic_dynamics_input(path: str | Path) -> dict[str, Any]:
    """Load bounded UTF-8 JSON, rejecting duplicate keys and NaN/Infinity."""
    source = Path(path)
    raw = source.read_bytes()
    if len(raw) > MAX_INPUT_BYTES:
        raise ValueError(f"epigenetic-dynamics input exceeds {MAX_INPUT_BYTES} bytes")
    try:
        document = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=_unique_object,
            parse_constant=_reject_constant,
        )
    except UnicodeDecodeError as error:
        raise ValueError("epigenetic-dynamics input must be UTF-8 JSON") from error
    except RecursionError as error:
        raise ValueError("epigenetic-dynamics input JSON nesting is too deep") from error
    if not isinstance(document, dict):
        raise ValueError("epigenetic-dynamics input must be a JSON object")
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


def _nonnegative(value: Any, name: str) -> float:
    number = _number(value, name)
    if number < 0.0:
        raise ValueError(f"{name} must be nonnegative")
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


def _validate_state(value: Any, name: str) -> dict[str, Any]:
    state = _mapping(value, name)
    _keys(
        state,
        required={
            "id",
            "kind",
            "initial_value",
            "drift_setpoint",
            "baseline_drift_rate_per_year",
            "notes",
        },
        name=name,
    )
    state_id = _text(state["id"], f"{name}.id")
    kind = state["kind"]
    if kind not in STATE_KINDS:
        raise ValueError(f"{name}.kind must be one of {', '.join(STATE_KINDS)}")
    return {
        "id": state_id,
        "kind": kind,
        "initial_value": _fraction(state["initial_value"], f"{name}.initial_value"),
        "drift_setpoint": _fraction(state["drift_setpoint"], f"{name}.drift_setpoint"),
        "baseline_drift_rate_per_year": _nonnegative(
            state["baseline_drift_rate_per_year"], f"{name}.baseline_drift_rate_per_year"
        ),
        "notes": _text(state["notes"], f"{name}.notes", maximum=4000, allow_empty=True),
    }


def _window_bounds(
    window: Mapping[str, Any],
    *,
    horizon: float,
    step: float,
    step_count: int,
    name: str,
) -> tuple[str, float, float, int, int, str]:
    window_id = _text(window["id"], f"{name}.id")
    start = _number(window["start_year"], f"{name}.start_year")
    end = _number(window["end_year"], f"{name}.end_year")
    if start < 0.0 or end > horizon or not start < end:
        raise ValueError(f"{name} requires 0 <= start_year < end_year <= horizon_years")
    start_step = _grid_index(start, step, f"{name}.start_year")
    end_step = _grid_index(end, step, f"{name}.end_year")
    if not 0 <= start_step < end_step <= step_count:
        raise ValueError(f"{name} boundaries must describe a nonempty aligned interval")
    notes = _text(window.get("notes", ""), f"{name}.notes", maximum=4000, allow_empty=True)
    return window_id, start, end, start_step, end_step, notes


def _validate_intervention(
    value: Any,
    state_ids: set[str],
    *,
    horizon: float,
    step: float,
    step_count: int,
    name: str,
) -> dict[str, Any]:
    intervention = _mapping(value, name)
    _keys(
        intervention,
        required={"id", "start_year", "end_year", "state_targets"},
        optional={"notes"},
        name=name,
    )
    intervention_id, start, end, start_step, end_step, notes = _window_bounds(
        intervention, horizon=horizon, step=step, step_count=step_count, name=name
    )
    raw_targets = _mapping(intervention["state_targets"], f"{name}.state_targets")
    if set(raw_targets) != state_ids:
        missing = sorted(state_ids - raw_targets.keys())
        extra = sorted(raw_targets.keys() - state_ids)
        raise ValueError(f"{name}.state_targets must cover every state exactly (missing={missing}, unknown={extra})")
    targets: dict[str, Any] = {}
    for state_id in sorted(state_ids):
        target_name = f"{name}.state_targets.{state_id}"
        target = _mapping(raw_targets[state_id], target_name)
        _keys(target, required={"target_value", "rate_per_year"}, name=target_name)
        targets[state_id] = {
            "target_value": _fraction(target["target_value"], f"{target_name}.target_value"),
            "rate_per_year": _nonnegative(target["rate_per_year"], f"{target_name}.rate_per_year"),
        }
    return {
        "id": intervention_id,
        "start_year": start,
        "end_year": end,
        "start_step": start_step,
        "end_step": end_step,
        "state_targets": targets,
        "notes": notes,
    }


def _validate_exposure(
    value: Any,
    state_ids: set[str],
    *,
    horizon: float,
    step: float,
    step_count: int,
    name: str,
) -> dict[str, Any]:
    exposure = _mapping(value, name)
    _keys(
        exposure,
        required={"id", "start_year", "end_year", "state_effects"},
        optional={"notes"},
        name=name,
    )
    exposure_id, start, end, start_step, end_step, notes = _window_bounds(
        exposure, horizon=horizon, step=step, step_count=step_count, name=name
    )
    raw_effects = _mapping(exposure["state_effects"], f"{name}.state_effects")
    if set(raw_effects) != state_ids:
        missing = sorted(state_ids - raw_effects.keys())
        extra = sorted(raw_effects.keys() - state_ids)
        raise ValueError(f"{name}.state_effects must cover every state exactly (missing={missing}, unknown={extra})")
    effects: dict[str, Any] = {}
    for state_id in sorted(state_ids):
        effect_name = f"{name}.state_effects.{state_id}"
        effect = _mapping(raw_effects[state_id], effect_name)
        _keys(effect, required={"drift_rate_multiplier", "drift_setpoint"}, name=effect_name)
        effects[state_id] = {
            "drift_rate_multiplier": _nonnegative(
                effect["drift_rate_multiplier"], f"{effect_name}.drift_rate_multiplier"
            ),
            "drift_setpoint": _fraction(effect["drift_setpoint"], f"{effect_name}.drift_setpoint"),
        }
    return {
        "id": exposure_id,
        "start_year": start,
        "end_year": end,
        "start_step": start_step,
        "end_step": end_step,
        "state_effects": effects,
        "notes": notes,
    }


def _validate_exposure_setpoint_overlaps(
    exposures: Sequence[Mapping[str, Any]], state_ids: set[str], scenario_name: str
) -> None:
    """Allow overlap only when every simultaneously active setpoint is identical."""
    for state_id in sorted(state_ids):
        for left_index, left in enumerate(exposures):
            for right in exposures[left_index + 1 :]:
                overlaps = left["start_step"] < right["end_step"] and right["start_step"] < left["end_step"]
                if not overlaps:
                    continue
                left_setpoint = left["state_effects"][state_id]["drift_setpoint"]
                right_setpoint = right["state_effects"][state_id]["drift_setpoint"]
                if left_setpoint != right_setpoint:
                    raise ValueError(
                        f"{scenario_name} exposures {left['id']} and {right['id']} overlap with different "
                        f"drift_setpoint values for state {state_id}; overlapping overrides must be identical"
                    )


def _validate_scenarios(
    scenarios: Sequence[Mapping[str, Any]], *, horizon: float, step: float, step_count: int
) -> list[dict[str, Any]]:
    if not scenarios:
        raise ValueError("scenarios must be nonempty")
    if len(scenarios) > MAX_SCENARIOS:
        raise ValueError(f"at most {MAX_SCENARIOS} scenarios are allowed")
    validated: list[dict[str, Any]] = []
    scenario_ids: set[str] = set()
    reference_states: list[dict[str, Any]] | None = None
    for scenario_index, raw_scenario in enumerate(scenarios):
        name = f"scenarios[{scenario_index}]"
        scenario = _mapping(raw_scenario, name)
        _keys(
            scenario,
            required={"id", "description", "states"},
            optional={"intervention_windows", "environmental_exposure_windows"},
            name=name,
        )
        scenario_id = _text(scenario["id"], f"{name}.id")
        if scenario_id in scenario_ids:
            raise ValueError(f"duplicate scenario id: {scenario_id}")
        scenario_ids.add(scenario_id)
        description = _text(scenario["description"], f"{name}.description", maximum=4000)
        raw_states = _sequence(scenario["states"], f"{name}.states")
        if not raw_states:
            raise ValueError(f"{name}.states must be nonempty")
        if len(raw_states) > MAX_STATES_PER_SCENARIO:
            raise ValueError(f"{name} exceeds {MAX_STATES_PER_SCENARIO} states")
        states: list[dict[str, Any]] = []
        state_ids: set[str] = set()
        for state_index, raw_state in enumerate(raw_states):
            state = _validate_state(raw_state, f"{name}.states[{state_index}]")
            if state["id"] in state_ids:
                raise ValueError(f"{name} has duplicate state id: {state['id']}")
            state_ids.add(state["id"])
            states.append(state)
        if reference_states is None:
            reference_states = states
        elif states != reference_states:
            raise ValueError(
                f"{name}.states must be identical to the first scenario's ordered state definitions "
                "(IDs, kinds, initial values, drift parameters, and notes); only windows may differ"
            )

        raw_interventions = _sequence(
            scenario.get("intervention_windows", []), f"{name}.intervention_windows"
        )
        if len(raw_interventions) > MAX_INTERVENTION_WINDOWS_PER_SCENARIO:
            raise ValueError(f"{name} exceeds {MAX_INTERVENTION_WINDOWS_PER_SCENARIO} intervention windows")
        interventions: list[dict[str, Any]] = []
        intervention_ids: set[str] = set()
        for intervention_index, raw_intervention in enumerate(raw_interventions):
            intervention = _validate_intervention(
                raw_intervention,
                state_ids,
                horizon=horizon,
                step=step,
                step_count=step_count,
                name=f"{name}.intervention_windows[{intervention_index}]",
            )
            if intervention["id"] in intervention_ids:
                raise ValueError(f"{name} has duplicate intervention id: {intervention['id']}")
            intervention_ids.add(intervention["id"])
            interventions.append(intervention)

        raw_exposures = _sequence(
            scenario.get("environmental_exposure_windows", []),
            f"{name}.environmental_exposure_windows",
        )
        if len(raw_exposures) > MAX_EXPOSURE_WINDOWS_PER_SCENARIO:
            raise ValueError(f"{name} exceeds {MAX_EXPOSURE_WINDOWS_PER_SCENARIO} exposure windows")
        exposures: list[dict[str, Any]] = []
        exposure_ids: set[str] = set()
        for exposure_index, raw_exposure in enumerate(raw_exposures):
            exposure = _validate_exposure(
                raw_exposure,
                state_ids,
                horizon=horizon,
                step=step,
                step_count=step_count,
                name=f"{name}.environmental_exposure_windows[{exposure_index}]",
            )
            if exposure["id"] in exposure_ids:
                raise ValueError(f"{name} has duplicate exposure id: {exposure['id']}")
            exposure_ids.add(exposure["id"])
            exposures.append(exposure)
        _validate_exposure_setpoint_overlaps(exposures, state_ids, name)

        validated.append(
            {
                "id": scenario_id,
                "description": description,
                "states": states,
                "intervention_windows": interventions,
                "environmental_exposure_windows": exposures,
            }
        )
    return validated


def _output_budget(scenarios: Sequence[Mapping[str, Any]], step_count: int) -> dict[str, Any]:
    """Preflight all repeated sample IDs and other bounded output collections."""
    state_samples = 0
    post_withdrawal_records = 0
    active_id_references = 0
    active_id_json_bytes = 0
    for scenario in scenarios:
        state_samples += (step_count + 1) * len(scenario["states"])
        post_withdrawal_records += len(scenario["intervention_windows"]) * len(scenario["states"])
        for windows in (scenario["intervention_windows"], scenario["environmental_exposure_windows"]):
            for window in windows:
                duration = window["end_step"] - window["start_step"]
                active_id_references += duration
                encoded_id_bytes = len(json.dumps(window["id"], ensure_ascii=True))
                active_id_json_bytes += duration * (encoded_id_bytes + _ACTIVE_ID_JSON_DELIMITER_BYTES)
    if state_samples > MAX_STATE_SAMPLES:
        raise ValueError(
            f"simulation would exceed {MAX_STATE_SAMPLES} state samples; reduce scenarios, states, or steps"
        )
    if post_withdrawal_records > MAX_POST_WITHDRAWAL_RECORDS:
        raise ValueError(
            f"simulation would exceed {MAX_POST_WITHDRAWAL_RECORDS} post-withdrawal records; "
            "reduce scenarios, states, or intervention windows"
        )
    if active_id_references > MAX_SAMPLED_ACTIVE_ID_REFERENCES:
        raise ValueError(
            f"simulation would exceed {MAX_SAMPLED_ACTIVE_ID_REFERENCES} sampled active-ID references; "
            "reduce window durations, overlaps, scenarios, or steps"
        )
    if active_id_json_bytes > MAX_SAMPLED_ACTIVE_ID_JSON_BYTES:
        raise ValueError(
            f"simulation would exceed {MAX_SAMPLED_ACTIVE_ID_JSON_BYTES} approximate JSON bytes for "
            "sampled active IDs; use shorter IDs or reduce window durations, overlaps, scenarios, or steps"
        )
    return {
        "state_samples": {"used": state_samples, "limit": MAX_STATE_SAMPLES},
        "post_withdrawal_records": {
            "used": post_withdrawal_records,
            "limit": MAX_POST_WITHDRAWAL_RECORDS,
        },
        "sampled_active_id_references": {
            "used": active_id_references,
            "limit": MAX_SAMPLED_ACTIVE_ID_REFERENCES,
        },
        "sampled_active_id_approximate_json_bytes": {
            "used": active_id_json_bytes,
            "limit": MAX_SAMPLED_ACTIVE_ID_JSON_BYTES,
            "delimiter_allowance_per_reference": _ACTIVE_ID_JSON_DELIMITER_BYTES,
        },
    }


def _active_windows(windows: Sequence[Mapping[str, Any]], step_index: int) -> list[Mapping[str, Any]]:
    return [window for window in windows if window["start_step"] <= step_index < window["end_step"]]


def _active_ids_at_sample(
    windows: Sequence[Mapping[str, Any]], sample_step: int, step_count: int
) -> list[str]:
    if sample_step >= step_count:
        return []
    return [window["id"] for window in _active_windows(windows, sample_step)]


def _advance_state(
    state: Mapping[str, Any],
    interventions: Sequence[Mapping[str, Any]],
    exposures: Sequence[Mapping[str, Any]],
    value: float,
    step: float,
    step_index: int,
) -> tuple[float, float]:
    """Return exact-relaxation value and exact-integral area for one interval."""
    state_id = state["id"]
    multiplier = 1.0
    setpoint = state["drift_setpoint"]
    for exposure in exposures:
        effect = exposure["state_effects"][state_id]
        multiplier *= effect["drift_rate_multiplier"]
        if not math.isfinite(multiplier):
            raise ValueError(f"non-finite environmental multiplier product for state {state_id} at step {step_index}")
        setpoint = effect["drift_setpoint"]
    drift_rate = state["baseline_drift_rate_per_year"] * multiplier
    if not math.isfinite(drift_rate):
        raise ValueError(f"non-finite effective drift rate for state {state_id} at step {step_index}")
    rates_and_targets = [(drift_rate, setpoint)]
    rates_and_targets.extend(
        (intervention["state_targets"][state_id]["rate_per_year"],
         intervention["state_targets"][state_id]["target_value"])
        for intervention in interventions
    )
    maximum_rate = max(rate for rate, _ in rates_and_targets)
    if maximum_rate == 0.0:
        return value, value * step

    # Normalized weights avoid overflow in lambda and in sum(rate * target).
    normalized_rates = [rate / maximum_rate for rate, _ in rates_and_targets]
    scaled_lambda = math.fsum(normalized_rates)
    equilibrium = math.fsum(
        normalized_rate * target
        for normalized_rate, (_, target) in zip(normalized_rates, rates_and_targets, strict=True)
    ) / scaled_lambda
    if not math.isfinite(scaled_lambda) or not math.isfinite(equilibrium):
        raise ValueError(f"non-finite equilibrium for state {state_id} at step {step_index}")

    # The decay exponent may overflow to +inf for extreme finite rates. That is
    # the limiting zero decay factor, not an output Infinity or NaN.
    decay_exponent = maximum_rate * step * scaled_lambda
    if math.isinf(decay_exponent):
        relaxation = 1.0
        integrated_fraction = 0.0
    else:
        relaxation = -math.expm1(-decay_exponent)
        # If positive-rate multiplication underflowed to zero, use the exact
        # small-exponent limit for the integral rather than dividing 0 by 0.
        integrated_fraction = 1.0 if decay_exponent == 0.0 else relaxation / decay_exponent
    next_value = value + (equilibrium - value) * relaxation
    area = step * (equilibrium + (value - equilibrium) * integrated_fraction)
    # These are convex combinations; clamp only possible last-bit excursions.
    next_value = min(1.0, max(0.0, next_value))
    area = min(step, max(0.0, area))
    if not math.isfinite(next_value) or not math.isfinite(area):
        raise ValueError(f"non-finite state equation result for state {state_id} at step {step_index}")
    return next_value, area


def _compensated_add(total: float, compensation: float, value: float) -> tuple[float, float]:
    """Neumaier accumulation; retain the raw total and compensation separately."""
    updated = total + value
    if abs(total) >= abs(value):
        compensation += (total - updated) + value
    else:
        compensation += (value - updated) + total
    return updated, compensation


def _sample(
    states: Sequence[Mapping[str, Any]],
    values: Mapping[str, float],
    cumulative_areas: Mapping[str, float],
    time_years: float,
    active_intervention_ids: list[str],
    active_exposure_ids: list[str],
) -> dict[str, Any]:
    return {
        "time_years": time_years,
        "active_intervention_window_ids": active_intervention_ids,
        "active_environmental_exposure_window_ids": active_exposure_ids,
        "states": {
            state["id"]: {
                "value": values[state["id"]],
                "cumulative_integrated_state_value_years": cumulative_areas[state["id"]],
            }
            for state in states
        },
    }


def _state_summary(samples: Sequence[Mapping[str, Any]], state_id: str, horizon: float) -> dict[str, Any]:
    state_samples = [sample["states"][state_id] for sample in samples]
    values = [sample["value"] for sample in state_samples]
    initial = values[0]
    final = values[-1]
    minimum = min(values)
    maximum = max(values)
    integrated = state_samples[-1]["cumulative_integrated_state_value_years"]
    return {
        "initial_value": initial,
        "final_value": final,
        "min_value": minimum,
        "max_value": maximum,
        "integrated_state_value_years": integrated,
        "time_averaged_state_value": min(1.0, max(0.0, integrated / horizon)),
        "raw_final_minus_initial_value": final - initial,
        "raw_min_minus_initial_value": minimum - initial,
        "raw_max_minus_initial_value": maximum - initial,
    }


def _public_intervention(intervention: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "id": intervention["id"],
        "start_year": intervention["start_year"],
        "end_year": intervention["end_year"],
        "state_targets": intervention["state_targets"],
        "notes": intervention["notes"],
    }


def _public_exposure(exposure: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "id": exposure["id"],
        "start_year": exposure["start_year"],
        "end_year": exposure["end_year"],
        "state_effects": exposure["state_effects"],
        "notes": exposure["notes"],
    }


def _post_withdrawal_record(
    intervention: Mapping[str, Any],
    state_id: str,
    samples: Sequence[Mapping[str, Any]],
    horizon: float,
) -> dict[str, Any]:
    start = samples[intervention["start_step"]]["states"][state_id]["value"]
    end = samples[intervention["end_step"]]["states"][state_id]["value"]
    final = samples[-1]["states"][state_id]["value"]
    during_shift = end - start
    final_shift = final - start
    if during_shift == 0.0:
        retention = None
        status = "undefined_zero_window_shift"
    else:
        candidate = final_shift / during_shift
        if math.isfinite(candidate):
            retention = candidate
            status = "defined"
        else:
            # Do not leak Infinity into strict JSON for a subnormal denominator.
            retention = None
            status = "overflow"
    return {
        "intervention_id": intervention["id"],
        "state_id": state_id,
        "window_start_year": intervention["start_year"],
        "window_end_year": intervention["end_year"],
        "window_start_value": start,
        "window_end_value": end,
        "raw_shift_during_window": during_shift,
        "post_withdrawal_years": horizon - intervention["end_year"],
        "final_value_at_horizon": final,
        "raw_final_shift_relative_to_window_start": final_shift,
        "raw_shift_retention_fraction_at_horizon": retention,
        "raw_shift_retention_status": status,
        "interpretation": _RAW_RETENTION_NOTE,
    }


def _comparison(scenario: Mapping[str, Any], baseline: Mapping[str, Any]) -> dict[str, Any]:
    state_deltas: dict[str, Any] = {}
    for state_id in scenario["state_summary"]:
        current = scenario["state_summary"][state_id]
        reference = baseline["state_summary"][state_id]
        state_deltas[state_id] = {
            "final_value_delta": current["final_value"] - reference["final_value"],
            "min_value_delta": current["min_value"] - reference["min_value"],
            "max_value_delta": current["max_value"] - reference["max_value"],
            "integrated_state_value_years_delta": (
                current["integrated_state_value_years"] - reference["integrated_state_value_years"]
            ),
            "time_averaged_state_value_delta": (
                current["time_averaged_state_value"] - reference["time_averaged_state_value"]
            ),
        }
    return {
        "scenario_id": scenario["id"],
        "baseline_scenario_id": baseline["id"],
        "state_deltas": state_deltas,
    }


def simulate_epigenetic_dynamics(
    scenarios: Sequence[Mapping[str, Any]], *, horizon_years: float, step_years: float
) -> dict[str, Any]:
    """Simulate independent bounded scalar axes on an aligned constant-window grid.

    Each axis follows ``dx/dt = D*(S-x) + sum_k R_k*(T_k-x)``. The
    implementation uses the exact exponential relaxation and matching exact
    integral on each piecewise-constant interval, never trapezoidal AUC.
    """
    horizon, step, step_count = _validate_time(horizon_years, step_years)
    validated = _validate_scenarios(
        _sequence(scenarios, "scenarios"), horizon=horizon, step=step, step_count=step_count
    )
    output_budget = _output_budget(validated, step_count)
    scenario_reports: list[dict[str, Any]] = []
    for scenario in validated:
        states = scenario["states"]
        interventions = scenario["intervention_windows"]
        exposures = scenario["environmental_exposure_windows"]
        values = {state["id"]: state["initial_value"] for state in states}
        area_totals = {state["id"]: 0.0 for state in states}
        area_compensations = {state["id"]: 0.0 for state in states}
        cumulative_areas = {state["id"]: 0.0 for state in states}
        samples = [
            _sample(
                states,
                values,
                cumulative_areas,
                0.0,
                _active_ids_at_sample(interventions, 0, step_count),
                _active_ids_at_sample(exposures, 0, step_count),
            )
        ]
        for step_index in range(step_count):
            active_interventions = _active_windows(interventions, step_index)
            active_exposures = _active_windows(exposures, step_index)
            for state in states:
                state_id = state["id"]
                next_value, area = _advance_state(
                    state, active_interventions, active_exposures, values[state_id], step, step_index
                )
                area_totals[state_id], area_compensations[state_id] = _compensated_add(
                    area_totals[state_id], area_compensations[state_id], area
                )
                values[state_id] = next_value
            next_step = step_index + 1
            elapsed_time = horizon if next_step == step_count else next_step * step
            cumulative_areas = {
                state["id"]: min(
                    elapsed_time,
                    max(0.0, area_totals[state["id"]] + area_compensations[state["id"]]),
                )
                for state in states
            }
            samples.append(
                _sample(
                    states,
                    values,
                    cumulative_areas,
                    elapsed_time,
                    _active_ids_at_sample(interventions, next_step, step_count),
                    _active_ids_at_sample(exposures, next_step, step_count),
                )
            )
        state_summary = {
            state["id"]: _state_summary(samples, state["id"], horizon) for state in states
        }
        post_withdrawal = [
            _post_withdrawal_record(intervention, state["id"], samples, horizon)
            for intervention in interventions
            for state in states
        ]
        scenario_reports.append(
            {
                "id": scenario["id"],
                "description": scenario["description"],
                "states": states,
                "intervention_windows": [_public_intervention(item) for item in interventions],
                "environmental_exposure_windows": [_public_exposure(item) for item in exposures],
                "samples": samples,
                "state_summary": state_summary,
                "post_withdrawal_state_shift_records": post_withdrawal,
            }
        )

    comparisons = [_comparison(scenario, scenario_reports[0]) for scenario in scenario_reports[1:]]
    return {
        "schema_id": SCHEMA_ID,
        "in_silico_only": True,
        "model_kind": "deterministic_independent_normalized_epigenetic_state_scenario_arithmetic",
        "inputs": {
            "horizon_years": horizon,
            "step_years": step,
            "step_count": step_count,
        },
        "output_budget": output_budget,
        "scenarios": scenario_reports,
        "scenario_comparisons": comparisons,
        "comparison_basis": (
            "Every non-first scenario is compared arithmetically with the first scenario using identical state "
            "definitions. Final/min/max value and integrated/time-averaged deltas are baseline-adjusted AUC/value "
            "comparisons, distinct from raw post-withdrawal retention and not safe/effective rankings."
        ),
        "post_withdrawal_basis": _RAW_RETENTION_NOTE,
        "surrogate_marker_interpretation": (
            "surrogate_marker remains an independent declared scalar and is never pooled or interpreted as "
            "functional benefit, physiological durability, or rejuvenation."
        ),
        "limitations": list(LIMITATIONS),
    }


def simulate_epigenetic_dynamics_input(document: Mapping[str, Any]) -> dict[str, Any]:
    """Validate a schemaed input object and run the epigenetic-state simulator."""
    document = _mapping(document, "epigenetic-dynamics input")
    _keys(
        document,
        required={"schema_id", "horizon_years", "step_years", "scenarios"},
        name="epigenetic-dynamics input",
    )
    if document["schema_id"] != INPUT_SCHEMA_ID:
        raise ValueError(f"schema_id must be {INPUT_SCHEMA_ID}")
    return simulate_epigenetic_dynamics(
        document["scenarios"], horizon_years=document["horizon_years"], step_years=document["step_years"]
    )


def encode_epigenetic_dynamics(report: Mapping[str, Any]) -> bytes:
    """Encode one deterministic strict-finite JSON report with a trailing newline."""
    return (json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")
