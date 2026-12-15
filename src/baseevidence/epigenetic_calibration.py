"""Donor-aware, research-only calibration of independent relaxation axes.

The command fits a declared single-axis, constant-segment equation to explicit
longitudinal records. It does not infer biological fidelity, function,
oncogenic safety, physiological durability, or clinical readiness from a fit.
"""

from __future__ import annotations

import json
import math
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

SCHEMA_ID = "baseevidence-epigenetic-calibration/1"
INPUT_SCHEMA_ID = "baseevidence-epigenetic-calibration-input/1"

STATE_KINDS = (
    "chromatin_accessibility",
    "lineage_identity",
    "heterochromatin_homeostasis",
    "repeat_derepression",
    "surrogate_marker",
    "other_epigenetic",
)
RECORD_KINDS = ("synthetic", "measured")
EVIDENCE_STATUSES = ("not_assessed", "insufficient", "sufficient_for_research_parameterization")

MAX_INPUT_BYTES = 10_000_000
MAX_OUTPUT_BYTES = 20_000_000
MAX_AXES = 16
MAX_SERIES = 256
MAX_OBSERVATIONS_PER_SERIES = 512
MAX_TOTAL_OBSERVATIONS = 4096
MAX_METHOD_LIMITATIONS = 32
MIN_FIT_OBSERVATIONS = 4
MIN_INDEPENDENT_DONORS = 2
MAX_RATE_GRID_POINTS = 40
MAX_RATE_REFINEMENTS = 4
MAX_REFINEMENT_ITERATIONS = 72
LOG_RATE_TOLERANCE = 1e-11
MIN_RATE_BOUND = 1e-12
MAX_RATE_BOUND = 1e6
ADEQUATE_MAX_RMSE = 0.02
ADEQUATE_MAX_RELATIVE_RMSE = 0.1
ADEQUATE_MIN_OBSERVED_RANGE = 0.05
ADEQUATE_MIN_RELAXATION_SPAN = 0.25

_optimizer_name = "deterministic_bounded_log_rate_grid_and_golden_section_with_bounded_linear_target_solve"
_objective = "uniform_unweighted_sum_of_squared_residuals_for_observed_minus_exact_relaxation_prediction"

LIMITATIONS = (
    "Research-only deterministic exploratory fitting of independent normalized scalar axes; no coupled multi-axis, population, clinical-efficacy, or clinical-safety inference.",
    "The equation is x(t)=T+(x0-T)*exp(-r*t) on one declared constant-condition interval per series; observations outside that interval or from changing conditions are not modeled.",
    "Uniform least squares and RMSE are descriptive fit diagnostics, not a noise model, p-value, confidence interval, posterior, significance test, or causal estimate.",
    "The bounded log-rate grid and local golden-section refinement can retain a local rather than global optimum; iteration limits and boundary-limited parameters are reported explicitly.",
    "Sparse, constant, two-level, weakly relaxing, or boundary-limited records can be non-identifiable or inadequate; no parameters are invented for records that are not fitted.",
    "Each timepoint is an observation within one series, never an independent donor. Per-series fits and per-donor descriptive spreads are retained; no pooled donor rate is a population estimate.",
    "Synthetic records demonstrate software recovery only. Exact synthetic recovery is not biological calibration, biological validation, or evidence of a measured intervention effect.",
    "Parameter fitting supplies no chromatin-fidelity, retained-lineage, tissue-function, post-withdrawal physiological-durability, neoplasia, teratoma, dysplasia, tumor, or clinical-safety evidence.",
    "Evidence-ledger completeness gates are independent from curve-fit quality and do not themselves establish safety, rejuvenation, efficacy, durability, or clinical readiness.",
    "Permanent DNA sequence, clone fitness, chromatin state, lineage identity, oncogenic outcomes, and tissue function remain separate evidence domains and are never aggregated into a rejuvenation score.",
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


def load_epigenetic_calibration_input(path: str | Path) -> dict[str, Any]:
    """Load bounded UTF-8 JSON, rejecting duplicate keys and NaN/Infinity."""
    raw = Path(path).read_bytes()
    if len(raw) > MAX_INPUT_BYTES:
        raise ValueError(f"epigenetic-calibration input exceeds {MAX_INPUT_BYTES} bytes")
    try:
        document = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=_unique_object,
            parse_constant=_reject_constant,
        )
    except UnicodeDecodeError as error:
        raise ValueError("epigenetic-calibration input must be UTF-8 JSON") from error
    except RecursionError as error:
        raise ValueError("epigenetic-calibration input JSON nesting is too deep") from error
    if not isinstance(document, dict):
        raise ValueError("epigenetic-calibration input must be a JSON object")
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


def _count(value: Any, name: str, *, nullable: bool = False) -> int | None:
    if nullable and value is None:
        return None
    if type(value) is not int or not 0 <= value <= 1_000_000_000_000_000:
        qualifier = "null or " if nullable else ""
        raise ValueError(f"{name} must be {qualifier}an integer from 0 to 1000000000000000")
    return value


def _duration(value: Any, name: str) -> float | None:
    if value is None:
        return None
    number = _number(value, name)
    if number < 0.0:
        raise ValueError(f"{name} must be null or nonnegative")
    return number


def _boolean(value: Any, name: str) -> bool:
    if type(value) is not bool:
        raise ValueError(f"{name} must be a boolean")
    return value


def _provenance(value: Any, name: str) -> dict[str, Any]:
    provenance = _mapping(value, name)
    _keys(
        provenance,
        required={"record_kind", "source_description", "assay", "value_unit", "time_unit"},
        name=name,
    )
    record_kind = provenance["record_kind"]
    if record_kind not in RECORD_KINDS:
        raise ValueError(f"{name}.record_kind must be one of {', '.join(RECORD_KINDS)}")
    return {
        "record_kind": record_kind,
        "source_description": _text(provenance["source_description"], f"{name}.source_description", maximum=4000),
        "assay": _text(provenance["assay"], f"{name}.assay", maximum=1000),
        "value_unit": _text(provenance["value_unit"], f"{name}.value_unit", maximum=100),
        "time_unit": _text(provenance["time_unit"], f"{name}.time_unit", maximum=100),
    }


def _evidence_status(value: Any, name: str) -> str:
    if value not in EVIDENCE_STATUSES:
        raise ValueError(f"{name} must be one of {', '.join(EVIDENCE_STATUSES)}")
    return value


def _comparator_status(value: Any, name: str) -> str:
    if value not in ("not_assessed", "declared"):
        raise ValueError(f"{name} must be not_assessed or declared")
    return value


def _parameter_bounds(value: Any) -> dict[str, float]:
    bounds = _mapping(value, "parameter_bounds")
    _keys(
        bounds,
        required={"target_min", "target_max", "min_rate_per_time_unit", "max_rate_per_time_unit"},
        name="parameter_bounds",
    )
    target_min = _fraction(bounds["target_min"], "parameter_bounds.target_min")
    target_max = _fraction(bounds["target_max"], "parameter_bounds.target_max")
    rate_min = _number(bounds["min_rate_per_time_unit"], "parameter_bounds.min_rate_per_time_unit")
    rate_max = _number(bounds["max_rate_per_time_unit"], "parameter_bounds.max_rate_per_time_unit")
    if not target_min < target_max:
        raise ValueError("parameter_bounds requires target_min < target_max")
    if not MIN_RATE_BOUND <= rate_min < rate_max <= MAX_RATE_BOUND:
        raise ValueError(
            f"parameter_bounds requires {MIN_RATE_BOUND} <= min_rate_per_time_unit < "
            f"max_rate_per_time_unit <= {MAX_RATE_BOUND}"
        )
    return {
        "target_min": target_min,
        "target_max": target_max,
        "min_rate_per_time_unit": rate_min,
        "max_rate_per_time_unit": rate_max,
    }


def _validate_axes(value: Any, dataset_provenance: Mapping[str, Any]) -> list[dict[str, Any]]:
    raw_axes = _sequence(value, "axes")
    if not raw_axes:
        raise ValueError("axes must be nonempty")
    if len(raw_axes) > MAX_AXES:
        raise ValueError(f"at most {MAX_AXES} axes are allowed")
    axes: list[dict[str, Any]] = []
    axis_ids: set[str] = set()
    for index, raw_axis in enumerate(raw_axes):
        name = f"axes[{index}]"
        axis = _mapping(raw_axis, name)
        _keys(axis, required={"axis_id", "kind", "provenance"}, name=name)
        axis_id = _text(axis["axis_id"], f"{name}.axis_id")
        if axis_id in axis_ids:
            raise ValueError(f"duplicate axis id: {axis_id}")
        axis_ids.add(axis_id)
        kind = axis["kind"]
        if kind not in STATE_KINDS:
            raise ValueError(f"{name}.kind must be one of {', '.join(STATE_KINDS)}")
        provenance = _provenance(axis["provenance"], f"{name}.provenance")
        if provenance["value_unit"] != "normalized_fraction":
            raise ValueError(f"{name}.provenance.value_unit must be normalized_fraction")
        if provenance["time_unit"] != dataset_provenance["time_unit"]:
            raise ValueError(f"{name}.provenance.time_unit must match the dataset time_unit")
        axes.append({"axis_id": axis_id, "kind": kind, "provenance": provenance})
    return axes


def _validate_series(value: Any, axes: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    raw_series = _sequence(value, "series")
    if not raw_series:
        raise ValueError("series must be nonempty")
    if len(raw_series) > MAX_SERIES:
        raise ValueError(f"at most {MAX_SERIES} longitudinal series are allowed")
    axes_by_id = {axis["axis_id"]: axis for axis in axes}
    series_reports: list[dict[str, Any]] = []
    series_ids: set[str] = set()
    total_observations = 0
    for index, raw_item in enumerate(raw_series):
        name = f"series[{index}]"
        item = _mapping(raw_item, name)
        _keys(
            item,
            required={"donor_id", "series_id", "axis_id", "initial_conditions", "window", "observations"},
            name=name,
        )
        donor_id = _text(item["donor_id"], f"{name}.donor_id")
        series_id = _text(item["series_id"], f"{name}.series_id")
        if series_id in series_ids:
            raise ValueError(f"duplicate series id: {series_id}")
        series_ids.add(series_id)
        axis_id = item["axis_id"]
        if axis_id not in axes_by_id:
            raise ValueError(f"{name}.axis_id does not reference a declared axis: {axis_id}")
        axis = axes_by_id[axis_id]
        time_unit = axis["provenance"]["time_unit"]

        initial = _mapping(item["initial_conditions"], f"{name}.initial_conditions")
        _keys(initial, required={"reference_value", "description"}, name=f"{name}.initial_conditions")
        reference_value = _fraction(initial["reference_value"], f"{name}.initial_conditions.reference_value")
        validated_initial = {
            "reference_value": reference_value,
            "description": _text(initial["description"], f"{name}.initial_conditions.description", maximum=4000),
        }

        window = _mapping(item["window"], f"{name}.window")
        _keys(
            window,
            required={"window_id", "kind", "start_time", "end_time", "time_unit", "constant_single_axis_conditions", "description"},
            name=f"{name}.window",
        )
        start = _number(window["start_time"], f"{name}.window.start_time")
        end = _number(window["end_time"], f"{name}.window.end_time")
        if start < 0.0 or not start < end:
            raise ValueError(f"{name}.window requires 0 <= start_time < end_time")
        if window["time_unit"] != time_unit:
            raise ValueError(f"{name}.window.time_unit must match the axis time_unit")
        if window["kind"] not in ("intervention", "exposure"):
            raise ValueError(f"{name}.window.kind must be intervention or exposure")
        if window["constant_single_axis_conditions"] is not True:
            raise ValueError(f"{name}.window.constant_single_axis_conditions must be true")
        validated_window = {
            "window_id": _text(window["window_id"], f"{name}.window.window_id"),
            "kind": window["kind"],
            "start_time": start,
            "end_time": end,
            "time_unit": time_unit,
            "constant_single_axis_conditions": True,
            "description": _text(window["description"], f"{name}.window.description", maximum=4000),
        }

        observations = _sequence(item["observations"], f"{name}.observations")
        if not observations:
            raise ValueError(f"{name}.observations must be nonempty")
        if len(observations) > MAX_OBSERVATIONS_PER_SERIES:
            raise ValueError(f"{name} exceeds {MAX_OBSERVATIONS_PER_SERIES} observations")
        total_observations += len(observations)
        if total_observations > MAX_TOTAL_OBSERVATIONS:
            raise ValueError(f"dataset exceeds {MAX_TOTAL_OBSERVATIONS} total observations")
        validated_observations: list[dict[str, float]] = []
        previous_time: float | None = None
        for observation_index, raw_observation in enumerate(observations):
            observation_name = f"{name}.observations[{observation_index}]"
            observation = _mapping(raw_observation, observation_name)
            _keys(observation, required={"time", "value"}, name=observation_name)
            time = _number(observation["time"], f"{observation_name}.time")
            value = _fraction(observation["value"], f"{observation_name}.value")
            if time < start or time > end:
                raise ValueError(f"{observation_name}.time must lie within the declared window")
            if previous_time is not None and time <= previous_time:
                raise ValueError(f"{name}.observations must have strictly increasing, distinct, deduplicated times")
            if observation_index == 0:
                if time != start:
                    raise ValueError(f"{name}.observations must begin at window.start_time")
                if value != reference_value:
                    raise ValueError(f"{name} initial observation must equal initial_conditions.reference_value")
            validated_observations.append({"time": time, "value": value})
            previous_time = time
        series_reports.append(
            {
                "donor_id": donor_id,
                "series_id": series_id,
                "axis_id": axis_id,
                "initial_conditions": validated_initial,
                "window": validated_window,
                "observations": validated_observations,
            }
        )
    return series_reports


def _limitations(value: Any, name: str) -> list[str]:
    limitations = _sequence(value, name)
    if not limitations:
        raise ValueError(f"{name} must be nonempty")
    if len(limitations) > MAX_METHOD_LIMITATIONS:
        raise ValueError(f"{name} exceeds {MAX_METHOD_LIMITATIONS} entries")
    return [_text(item, f"{name}[{index}]", maximum=4000) for index, item in enumerate(limitations)]


def _count_fields(value: Mapping[str, Any], fields: Sequence[str], name: str) -> dict[str, Any]:
    return {field: _count(value[field], f"{name}.{field}", nullable=True) for field in fields}


def _validate_evidence_ledger(value: Any, axes: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    ledger = _mapping(value, "evidence_ledger")
    _keys(
        ledger,
        required={
            "chromatin_longitudinal",
            "lineage_identity",
            "oncogenic_safety",
            "tissue_function",
            "post_withdrawal_durability",
            "method_limitations",
        },
        name="evidence_ledger",
    )
    axis_ids = {axis["axis_id"] for axis in axes}
    raw_chromatin = _sequence(ledger["chromatin_longitudinal"], "evidence_ledger.chromatin_longitudinal")
    if len(raw_chromatin) != len(axis_ids) or len(raw_chromatin) > MAX_AXES:
        raise ValueError("evidence_ledger.chromatin_longitudinal must contain exactly one entry per declared axis")
    chromatin_entries: list[dict[str, Any]] = []
    seen_axes: set[str] = set()
    chromatin_fields = (
        "independent_donor_count",
        "minimum_longitudinal_timepoints_per_donor",
        "initial_denominator",
        "final_denominator",
    )
    for index, raw_entry in enumerate(raw_chromatin):
        name = f"evidence_ledger.chromatin_longitudinal[{index}]"
        entry = _mapping(raw_entry, name)
        _keys(
            entry,
            required={"axis_id", "status", "provenance", *chromatin_fields, "limitations"},
            name=name,
        )
        axis_id = entry["axis_id"]
        if axis_id not in axis_ids or axis_id in seen_axes:
            raise ValueError("chromatin_longitudinal axis IDs must cover every declared axis exactly once")
        seen_axes.add(axis_id)
        validated = _mapping(entry, name)
        chromatin_entries.append(
            {
                "axis_id": axis_id,
                "status": _evidence_status(entry["status"], f"{name}.status"),
                "provenance": _provenance(entry["provenance"], f"{name}.provenance"),
                **_count_fields(validated, chromatin_fields, name),
                "limitations": _text(entry["limitations"], f"{name}.limitations", maximum=4000),
            }
        )

    lineage_name = "evidence_ledger.lineage_identity"
    lineage = _mapping(ledger["lineage_identity"], lineage_name)
    lineage_counts = (
        "independent_donor_count",
        "initial_identity_cells",
        "initial_identity_denominator",
        "retained_identity_cells",
        "retained_identity_denominator",
    )
    _keys(
        lineage,
        required={"status", "provenance", *lineage_counts, "comparator_status", "comparator_description", "limitations"},
        name=lineage_name,
    )
    validated_lineage = {
        "status": _evidence_status(lineage["status"], f"{lineage_name}.status"),
        "provenance": _provenance(lineage["provenance"], f"{lineage_name}.provenance"),
        **_count_fields(lineage, lineage_counts, lineage_name),
        "comparator_status": _comparator_status(lineage["comparator_status"], f"{lineage_name}.comparator_status"),
        "comparator_description": _text(lineage["comparator_description"], f"{lineage_name}.comparator_description", maximum=4000),
        "limitations": _text(lineage["limitations"], f"{lineage_name}.limitations", maximum=4000),
    }

    oncogenic_name = "evidence_ledger.oncogenic_safety"
    oncogenic = _mapping(ledger["oncogenic_safety"], oncogenic_name)
    oncogenic_counts = (
        "independent_biological_unit_count",
        "initial_denominator",
        "final_denominator",
        "initial_neoplasia_count",
        "initial_teratoma_count",
        "initial_dysplasia_count",
        "initial_tumor_count",
        "final_neoplasia_count",
        "final_teratoma_count",
        "final_dysplasia_count",
        "final_tumor_count",
    )
    _keys(
        oncogenic,
        required={
            "status", "provenance", "unit_kind", "exposure_duration_time_units", "follow_up_duration_time_units",
            *oncogenic_counts, "animal_accounting", "comparator_status", "comparator_description", "limitations",
        },
        name=oncogenic_name,
    )
    if oncogenic["unit_kind"] not in ("not_assessed", "animals", "cells"):
        raise ValueError(f"{oncogenic_name}.unit_kind must be not_assessed, animals, or cells")
    accounting_name = f"{oncogenic_name}.animal_accounting"
    accounting = _mapping(oncogenic["animal_accounting"], accounting_name)
    accounting_fields = ("enrolled", "dosed", "surviving", "early_deaths", "necropsied", "excluded")
    _keys(accounting, required=set(accounting_fields), name=accounting_name)
    validated_oncogenic = {
        "status": _evidence_status(oncogenic["status"], f"{oncogenic_name}.status"),
        "provenance": _provenance(oncogenic["provenance"], f"{oncogenic_name}.provenance"),
        "unit_kind": oncogenic["unit_kind"],
        "exposure_duration_time_units": _duration(
            oncogenic["exposure_duration_time_units"], f"{oncogenic_name}.exposure_duration_time_units"
        ),
        "follow_up_duration_time_units": _duration(
            oncogenic["follow_up_duration_time_units"], f"{oncogenic_name}.follow_up_duration_time_units"
        ),
        **_count_fields(oncogenic, oncogenic_counts, oncogenic_name),
        "animal_accounting": _count_fields(accounting, accounting_fields, accounting_name),
        "comparator_status": _comparator_status(oncogenic["comparator_status"], f"{oncogenic_name}.comparator_status"),
        "comparator_description": _text(oncogenic["comparator_description"], f"{oncogenic_name}.comparator_description", maximum=4000),
        "limitations": _text(oncogenic["limitations"], f"{oncogenic_name}.limitations", maximum=4000),
    }

    function_name = "evidence_ledger.tissue_function"
    function = _mapping(ledger["tissue_function"], function_name)
    function_counts = (
        "independent_biological_unit_count",
        "initial_functional_unit_count",
        "initial_denominator",
        "final_functional_unit_count",
        "final_denominator",
    )
    _keys(
        function,
        required={
            "status", "provenance", "endpoint_description", "endpoint_prespecified", "exposure_duration_time_units",
            *function_counts, "comparator_status", "comparator_description", "limitations",
        },
        name=function_name,
    )
    validated_function = {
        "status": _evidence_status(function["status"], f"{function_name}.status"),
        "provenance": _provenance(function["provenance"], f"{function_name}.provenance"),
        "endpoint_description": _text(function["endpoint_description"], f"{function_name}.endpoint_description", maximum=4000),
        "endpoint_prespecified": _boolean(function["endpoint_prespecified"], f"{function_name}.endpoint_prespecified"),
        "exposure_duration_time_units": _duration(
            function["exposure_duration_time_units"], f"{function_name}.exposure_duration_time_units"
        ),
        **_count_fields(function, function_counts, function_name),
        "comparator_status": _comparator_status(function["comparator_status"], f"{function_name}.comparator_status"),
        "comparator_description": _text(function["comparator_description"], f"{function_name}.comparator_description", maximum=4000),
        "limitations": _text(function["limitations"], f"{function_name}.limitations", maximum=4000),
    }

    durability_name = "evidence_ledger.post_withdrawal_durability"
    durability = _mapping(ledger["post_withdrawal_durability"], durability_name)
    durability_counts = (
        "independent_biological_unit_count",
        "minimum_post_withdrawal_measurements_per_unit",
        "initial_functional_unit_count",
        "initial_denominator",
        "final_functional_unit_count",
        "final_denominator",
        "attrition_count",
        "rebound_count",
    )
    _keys(
        durability,
        required={
            "status", "provenance", "endpoint_description", "endpoint_prespecified", "exposure_duration_time_units",
            "post_withdrawal_duration_time_units", *durability_counts, "comparator_status", "comparator_description", "limitations",
        },
        name=durability_name,
    )
    validated_durability = {
        "status": _evidence_status(durability["status"], f"{durability_name}.status"),
        "provenance": _provenance(durability["provenance"], f"{durability_name}.provenance"),
        "endpoint_description": _text(durability["endpoint_description"], f"{durability_name}.endpoint_description", maximum=4000),
        "endpoint_prespecified": _boolean(durability["endpoint_prespecified"], f"{durability_name}.endpoint_prespecified"),
        "exposure_duration_time_units": _duration(
            durability["exposure_duration_time_units"], f"{durability_name}.exposure_duration_time_units"
        ),
        "post_withdrawal_duration_time_units": _duration(
            durability["post_withdrawal_duration_time_units"], f"{durability_name}.post_withdrawal_duration_time_units"
        ),
        **_count_fields(durability, durability_counts, durability_name),
        "comparator_status": _comparator_status(durability["comparator_status"], f"{durability_name}.comparator_status"),
        "comparator_description": _text(durability["comparator_description"], f"{durability_name}.comparator_description", maximum=4000),
        "limitations": _text(durability["limitations"], f"{durability_name}.limitations", maximum=4000),
    }
    return {
        "chromatin_longitudinal": chromatin_entries,
        "lineage_identity": validated_lineage,
        "oncogenic_safety": validated_oncogenic,
        "tissue_function": validated_function,
        "post_withdrawal_durability": validated_durability,
        "method_limitations": _limitations(ledger["method_limitations"], "evidence_ledger.method_limitations"),
    }


def _prediction_components(rate: float, elapsed: Sequence[float], values: Sequence[float], x0: float):
    bases: list[float] = []
    target_coefficients: list[float] = []
    for time in elapsed:
        exponent = -rate * time
        decay = math.exp(exponent) if exponent > -745.0 else 0.0
        bases.append(x0 * decay)
        target_coefficients.append(-math.expm1(exponent))
    denominator = math.fsum(coefficient * coefficient for coefficient in target_coefficients)
    numerator = math.fsum(
        coefficient * (value - base)
        for coefficient, base, value in zip(target_coefficients, bases, values, strict=True)
    )
    return bases, target_coefficients, denominator, numerator


def _target_and_sse(
    rate: float,
    elapsed: Sequence[float],
    values: Sequence[float],
    x0: float,
    bounds: Mapping[str, float],
) -> tuple[float, float]:
    bases, coefficients, denominator, numerator = _prediction_components(rate, elapsed, values, x0)
    if denominator <= 0.0:
        return math.fsum(value * value for value in values), bounds["target_min"]
    target = numerator / denominator
    target = min(bounds["target_max"], max(bounds["target_min"], target))
    sse = math.fsum(
        (base + coefficient * target - value) ** 2
        for base, coefficient, value in zip(bases, coefficients, values, strict=True)
    )
    return sse, target


def _fit_relaxation(series: Mapping[str, Any], bounds: Mapping[str, float]) -> dict[str, Any]:
    observations = series["observations"]
    observed_n = len(observations)
    x0 = series["initial_conditions"]["reference_value"]
    start = series["window"]["start_time"]
    elapsed = [observation["time"] - start for observation in observations]
    values = [observation["value"] for observation in observations]
    observed_min = min(values)
    observed_max = max(values)
    observed_range = observed_max - observed_min
    informative_count = sum(value != x0 for value in values[1:])
    base = {
        "donor_id": series["donor_id"],
        "series_id": series["series_id"],
        "axis_id": series["axis_id"],
        "initial_conditions": series["initial_conditions"],
        "window": series["window"],
        "observed_n": observed_n,
        "informative_nonreference_observation_count": informative_count,
        "distinct_observed_value_count": len(set(values)),
        "independent_donor_count": 1,
        "observed_time_min": observations[0]["time"],
        "observed_time_max": observations[-1]["time"],
        "observed_value_min": observed_min,
        "observed_value_max": observed_max,
        "parameter_fit": None,
        "residual_summary": None,
        "adequate_for_research_parameterization": False,
    }
    if observed_n < MIN_FIT_OBSERVATIONS:
        return {
            **base,
            "fit_status": "insufficient_data",
            "identifiability_status": "insufficient_data",
            "optimizer": {
                "algorithm": _optimizer_name,
                "objective": _objective,
                "termination_status": "not_run_insufficient_data",
                "objective_evaluations": 0,
                "rate_grid_points": 0,
                "maximum_refinement_iterations": 0,
            },
            "limitations": [f"At least {MIN_FIT_OBSERVATIONS} observations including the reference are required; no target or rate was invented."],
        }
    if len(set(values)) < 3 or observed_range == 0.0 or informative_count < 2:
        return {
            **base,
            "fit_status": "not_identifiable",
            "identifiability_status": "degenerate_constant_two_level_or_single_informative_point",
            "optimizer": {
                "algorithm": _optimizer_name,
                "objective": _objective,
                "termination_status": "not_run_degenerate_observations",
                "objective_evaluations": 0,
                "rate_grid_points": 0,
                "maximum_refinement_iterations": 0,
            },
            "limitations": [
                "Constant, two-level, plateau-like, or single-informative-point records can alias infinitely many exact target/rate pairs; "
                "zero residual would not establish identifiability, so no parameter values are emitted."
            ],
        }

    log_min = math.log(bounds["min_rate_per_time_unit"])
    log_max = math.log(bounds["max_rate_per_time_unit"])
    grid_logs = [log_min + (log_max - log_min) * index / (MAX_RATE_GRID_POINTS - 1) for index in range(MAX_RATE_GRID_POINTS)]
    evaluations = 0

    def evaluate(log_rate: float) -> tuple[float, float, float]:
        nonlocal evaluations
        evaluations += 1
        rate = math.exp(log_rate)
        sse, target = _target_and_sse(rate, elapsed, values, x0, bounds)
        return sse, rate, target

    grid_results = [evaluate(log_rate) for log_rate in grid_logs]
    candidate_indices = sorted(range(len(grid_logs)), key=lambda index: (grid_results[index][0], grid_logs[index]))[:MAX_RATE_REFINEMENTS]
    best = min(grid_results, key=lambda result: (result[0], result[1], result[2]))
    termination = "iteration_limit"
    maximum_iterations = 0
    golden_ratio = (math.sqrt(5.0) - 1.0) / 2.0
    refined_intervals: set[tuple[int, int]] = set()
    for index in candidate_indices:
        interval = (max(0, index - 1), min(len(grid_logs) - 1, index + 1))
        if interval in refined_intervals or interval[0] == interval[1]:
            continue
        refined_intervals.add(interval)
        left_index, right_index = interval
        left = grid_logs[left_index]
        right = grid_logs[right_index]
        first = right - golden_ratio * (right - left)
        second = left + golden_ratio * (right - left)
        first_result = evaluate(first)
        second_result = evaluate(second)
        iterations = 0
        for iterations in range(1, MAX_REFINEMENT_ITERATIONS + 1):
            if right - left <= LOG_RATE_TOLERANCE:
                termination = "converged_log_rate_tolerance"
                break
            if first_result[0] <= second_result[0]:
                right = second
                second = first
                second_result = first_result
                first = right - golden_ratio * (right - left)
                first_result = evaluate(first)
            else:
                left = first
                first = second
                first_result = second_result
                second = left + golden_ratio * (right - left)
                second_result = evaluate(second)
            candidate = min((first_result, second_result), key=lambda result: (result[0], result[1], result[2]))
            if candidate[0] < best[0]:
                best = candidate
        maximum_iterations = max(maximum_iterations, iterations)

    sse, rate, target = best
    bases, coefficients, _, _ = _prediction_components(rate, elapsed, values, x0)
    residuals = [
        value - (base_value + coefficient * target)
        for base_value, coefficient, value in zip(bases, coefficients, values, strict=True)
    ]
    rmse = math.sqrt(sse / observed_n)
    max_abs_residual = max(abs(residual) for residual in residuals)
    relative_rmse_value = rmse / observed_range
    relative_rmse_is_finite = math.isfinite(relative_rmse_value)
    relative_rmse = relative_rmse_value if relative_rmse_is_finite else None
    relaxation_span_value = rate * elapsed[-1]
    relaxation_span_is_finite = math.isfinite(relaxation_span_value)
    relaxation_span = relaxation_span_value if relaxation_span_is_finite else None
    rate_boundary = (
        abs(math.log(rate) - log_min) <= 10 * LOG_RATE_TOLERANCE
        or abs(math.log(rate) - log_max) <= 10 * LOG_RATE_TOLERANCE
    )
    target_boundary = (
        abs(target - bounds["target_min"]) <= 1e-9
        or abs(target - bounds["target_max"]) <= 1e-9
    )
    quality_limitations: list[str] = []
    direction = 1.0 if values[-1] >= x0 else -1.0
    monotonicity_tolerance = max(1e-12, observed_range * 1e-6)
    nonmonotone = any(
        direction * (current - previous) < -monotonicity_tolerance
        for previous, current in zip(values, values[1:], strict=False)
    )
    late_values = values[-2:]
    late_range = max(late_values) - min(late_values)
    plateau_like = late_range <= max(1e-9, observed_range * 1e-2)
    if nonmonotone:
        quality_limitations.append(
            "Observations are nonmonotone beyond numerical tolerance, while the declared single-segment relaxation is monotone; "
            "this is a model-mismatch warning, not evidence of a validated noise model."
        )
    if plateau_like:
        quality_limitations.append(
            "The final observations are plateau-like within the observed-range tolerance; early-slope/plateau-only aliasing limits identifiability even if RMSE is zero."
        )
    if rate_boundary:
        quality_limitations.append("Rate is at or numerically adjacent to a declared bound; the interval does not identify an unconstrained interior rate.")
    if target_boundary:
        quality_limitations.append("Target is at or numerically adjacent to a declared bound; target and rate can be poorly separated.")
    if rmse > ADEQUATE_MAX_RMSE:
        quality_limitations.append(f"RMSE exceeds the descriptive adequacy threshold {ADEQUATE_MAX_RMSE} normalized-state units.")
    if not relative_rmse_is_finite:
        quality_limitations.append(
            "Relative RMSE overflowed a finite float and is reported as null; adequacy is conservatively false."
        )
    elif relative_rmse_value > ADEQUATE_MAX_RELATIVE_RMSE:
        quality_limitations.append(f"RMSE exceeds {ADEQUATE_MAX_RELATIVE_RMSE} of the observed range.")
    if max_abs_residual > max(ADEQUATE_MAX_RMSE, ADEQUATE_MAX_RELATIVE_RMSE * observed_range):
        quality_limitations.append("Maximum absolute residual indicates localized or structured model mismatch despite the aggregate RMSE.")
    residual_tolerance = max(1e-10, observed_range * 1e-3)
    residual_run_sign = 0
    residual_run_length = 0
    structured_residual_run = False
    for residual in residuals:
        sign = 1 if residual > residual_tolerance else -1 if residual < -residual_tolerance else 0
        if sign == 0:
            residual_run_sign = 0
            residual_run_length = 0
        elif sign == residual_run_sign:
            residual_run_length += 1
        else:
            residual_run_sign = sign
            residual_run_length = 1
        if residual_run_length >= 2:
            structured_residual_run = True
    if structured_residual_run:
        quality_limitations.append(
            "Consecutive residuals exceed the residual tolerance with the same sign, indicating structured wrong-model lack of fit rather than independent noise."
        )
    if observed_range < ADEQUATE_MIN_OBSERVED_RANGE:
        quality_limitations.append(f"Observed range is below the descriptive adequacy threshold {ADEQUATE_MIN_OBSERVED_RANGE}.")
    if not relaxation_span_is_finite:
        quality_limitations.append(
            "rate times final elapsed time overflowed a finite float and is reported as null; parameter identifiability remains limited."
        )
    elif relaxation_span_value < ADEQUATE_MIN_RELAXATION_SPAN:
        quality_limitations.append(
            f"rate times final elapsed time is below {ADEQUATE_MIN_RELAXATION_SPAN}; the segment shows too little relaxation for robust rate/target separation."
        )
    if termination != "converged_log_rate_tolerance":
        quality_limitations.append("At least one local refinement reached the bounded iteration limit; a global optimum is not certified.")
    adequate = not quality_limitations
    identifiability = "adequate_for_exploratory_fit" if adequate else "limited_identifiability_or_fit_quality"
    return {
        **base,
        "fit_status": "exploratory_fit",
        "identifiability_status": identifiability,
        "parameter_fit": {
            "parameter_scope": "effective_single_segment_relaxation_only_not_intervention_drift_decomposition_or_durability",
            "effective_target": target,
            "effective_target_unit": "normalized_fraction",
            "effective_rate": rate,
            "effective_rate_unit": f"1/{series['window']['time_unit']}",
            "bounds": dict(bounds),
        },
        "residual_summary": {
            "weighting": "uniform_unweighted",
            "sum_squared_residuals": sse,
            "rmse": rmse,
            "rmse_unit": "normalized_fraction",
            "max_abs_residual": max_abs_residual,
            "relative_rmse_to_observed_range": relative_rmse,
            "relative_rmse_status": "defined" if relative_rmse_is_finite else "overflow",
            "observed_range": observed_range,
            "rate_times_final_elapsed_time": relaxation_span,
            "rate_times_final_elapsed_time_status": "defined" if relaxation_span_is_finite else "overflow",
        },
        "optimizer": {
            "algorithm": _optimizer_name,
            "objective": _objective,
            "termination_status": termination,
            "objective_evaluations": evaluations,
            "rate_grid_points": MAX_RATE_GRID_POINTS,
            "refined_interval_count": len(refined_intervals),
            "maximum_refinement_iterations": maximum_iterations,
            "iteration_limit_per_interval": MAX_REFINEMENT_ITERATIONS,
            "log_rate_tolerance": LOG_RATE_TOLERANCE,
        },
        "adequate_for_research_parameterization": adequate,
        "limitations": quality_limitations or [
            "Deterministic exploratory fit only; adequate numerical recovery does not establish biological validity or evidence for any clinical claim."
        ],
    }


def _mean(values: Sequence[float]) -> float:
    return math.fsum(values) / len(values)


def _median(values: Sequence[float]) -> float:
    ordered = sorted(values)
    midpoint = len(ordered) // 2
    if len(ordered) % 2:
        return ordered[midpoint]
    return (ordered[midpoint - 1] + ordered[midpoint]) / 2.0


def _spread(values: Sequence[float], prefix: str, unit: str) -> dict[str, Any]:
    return {
        f"{prefix}_unit": unit,
        f"mean_of_{prefix}": _mean(values),
        f"median_of_{prefix}": _median(values),
        f"min_{prefix}": min(values),
        f"max_{prefix}": max(values),
        f"range_{prefix}": max(values) - min(values),
    }


def _axis_report(axis: Mapping[str, Any], fits: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    donor_ids = sorted({fit["donor_id"] for fit in fits})
    fitted_donor_ids = sorted({fit["donor_id"] for fit in fits if fit["parameter_fit"] is not None})
    donor_summaries: list[dict[str, Any]] = []
    for donor_id in fitted_donor_ids:
        donor_fits = [fit for fit in fits if fit["donor_id"] == donor_id and fit["parameter_fit"] is not None]
        rates = [fit["parameter_fit"]["effective_rate"] for fit in donor_fits]
        targets = [fit["parameter_fit"]["effective_target"] for fit in donor_fits]
        donor_summaries.append(
            {
                "donor_id": donor_id,
                "series_ids": [fit["series_id"] for fit in donor_fits],
                "fitted_series_count": len(donor_fits),
                "adequate_series_count": sum(fit["adequate_for_research_parameterization"] for fit in donor_fits),
                **_spread(rates, "series_effective_rates", donor_fits[0]["parameter_fit"]["effective_rate_unit"]),
                **_spread(targets, "series_effective_targets", "normalized_fraction"),
                "interpretation": "Descriptive summary of independently fitted series for this donor only; not a population estimate.",
            }
        )
    rate_unit = f"1/{axis['provenance']['time_unit']}"
    if donor_summaries:
        donor_rates = [summary["mean_of_series_effective_rates"] for summary in donor_summaries]
        donor_targets = [summary["mean_of_series_effective_targets"] for summary in donor_summaries]
        donor_spread: dict[str, Any] = {
            "effective_rate_unit": rate_unit,
            "effective_target_unit": "normalized_fraction",
            "median_of_donor_mean_effective_rates": _median(donor_rates),
            "min_donor_mean_effective_rate": min(donor_rates),
            "max_donor_mean_effective_rate": max(donor_rates),
            "range_donor_mean_effective_rates": max(donor_rates) - min(donor_rates),
            "median_of_donor_mean_effective_targets": _median(donor_targets),
            "min_donor_mean_effective_target": min(donor_targets),
            "max_donor_mean_effective_target": max(donor_targets),
            "range_donor_mean_effective_targets": max(donor_targets) - min(donor_targets),
        }
    else:
        donor_spread = {
            "effective_rate_unit": rate_unit,
            "effective_target_unit": "normalized_fraction",
            "median_of_donor_mean_effective_rates": None,
            "min_donor_mean_effective_rate": None,
            "max_donor_mean_effective_rate": None,
            "range_donor_mean_effective_rates": None,
            "median_of_donor_mean_effective_targets": None,
            "min_donor_mean_effective_target": None,
            "max_donor_mean_effective_target": None,
            "range_donor_mean_effective_targets": None,
        }
    support_reasons: list[str] = []
    if len(fitted_donor_ids) < MIN_INDEPENDENT_DONORS:
        support_reasons.append(f"Fewer than {MIN_INDEPENDENT_DONORS} independent donors produced a longitudinal fit.")
    inadequate_series = [fit["series_id"] for fit in fits if not fit["adequate_for_research_parameterization"]]
    if inadequate_series:
        support_reasons.append(
            "One or more series are sparse, non-identifiable, boundary-limited, or below descriptive fit-quality thresholds: "
            + ", ".join(inadequate_series)
        )
    return {
        **axis,
        "declared_series_count": len(fits),
        "declared_independent_donor_count": len(donor_ids),
        "fitted_series_count": sum(summary["fitted_series_count"] for summary in donor_summaries),
        "fitted_independent_donor_count": len(fitted_donor_ids),
        "series_fits": list(fits),
        "donor_summaries": donor_summaries,
        "donor_spread_summary": donor_spread,
        "adequate_multi_donor_support_and_quality": not support_reasons,
        "support_blocking_reasons": support_reasons,
        "aggregation_basis": (
            "Per-series fits are summarized within each donor, then across donor means with median/range spread. "
            "Timepoints are not independent donors; no pooled rate or target is a population estimate."
        ),
    }


def _base_gate(
    entry: Mapping[str, Any], name: str, synthetic_dataset_or_axis: bool
) -> tuple[dict[str, Any], list[str]]:
    provenance = entry["provenance"]
    status = entry["status"]
    reasons: list[str] = []
    if synthetic_dataset_or_axis:
        reasons.append(
            "Dataset root or at least one calibrated axis is synthetic; every empirical research-parameterization evidence gate must remain false."
        )
    if provenance["record_kind"] != "measured":
        reasons.append(f"{name} provenance is synthetic, not a direct measured biological record.")
    if status == "not_assessed":
        reasons.append(f"{name} is not_assessed; missing evidence is not a pass.")
    elif status == "insufficient":
        reasons.append(f"{name} is declared insufficient; present but weak evidence is not a pass.")
    elif status != "sufficient_for_research_parameterization":
        reasons.append(f"{name} does not declare sufficient research evidence.")
    if status in ("not_assessed", "insufficient"):
        evidence_status = status
    elif synthetic_dataset_or_axis or provenance["record_kind"] == "synthetic":
        evidence_status = "synthetic_only"
    else:
        evidence_status = "insufficient"
    gate = {
        "evidence_status": evidence_status,
        "source_provenance": provenance,
        "gate_passed_for_research_parameterization": False,
        "blocking_reasons": reasons,
    }
    return gate, reasons


def _finish_gate(gate: dict[str, Any], reasons: list[str]) -> dict[str, Any]:
    gate["gate_passed_for_research_parameterization"] = not reasons
    if not reasons:
        gate["evidence_status"] = "measured_complete_for_research_parameterization"
    return gate


def _positive(value: Any) -> bool:
    return value is not None and value > 0


def _at_least_two(value: Any) -> bool:
    return value is not None and value >= MIN_INDEPENDENT_DONORS


def _nonnegative(value: Any) -> bool:
    return value is not None and value >= 0


def _evidence_gates(ledger: Mapping[str, Any], synthetic_dataset_or_axis: bool) -> dict[str, Any]:
    gates: dict[str, Any] = {}
    chromatin_gate, chromatin_reasons = _base_gate(
        {
            "status": (
                "sufficient_for_research_parameterization"
                if all(entry["status"] == "sufficient_for_research_parameterization" for entry in ledger["chromatin_longitudinal"])
                else "not_assessed"
                if any(entry["status"] == "not_assessed" for entry in ledger["chromatin_longitudinal"])
                else "insufficient"
            ),
            "provenance": {
                "record_kind": "measured" if all(entry["provenance"]["record_kind"] == "measured" for entry in ledger["chromatin_longitudinal"]) else "synthetic"
            },
        },
        "measured longitudinal chromatin for every calibrated axis",
        synthetic_dataset_or_axis,
    )
    for entry in ledger["chromatin_longitudinal"]:
        axis_id = entry["axis_id"]
        if entry["provenance"]["record_kind"] != "measured":
            chromatin_reasons.append(f"Axis {axis_id} lacks direct measured longitudinal chromatin provenance.")
        if not _at_least_two(entry["independent_donor_count"]):
            chromatin_reasons.append(f"Axis {axis_id} lacks at least two independent measured donors.")
        if not _at_least_two(entry["minimum_longitudinal_timepoints_per_donor"]):
            chromatin_reasons.append(f"Axis {axis_id} lacks at least two longitudinal measurements per donor.")
        if not _positive(entry["initial_denominator"]) or not _positive(entry["final_denominator"]):
            chromatin_reasons.append(f"Axis {axis_id} lacks declared initial and final measured denominators.")
    gates["measured_longitudinal_chromatin"] = _finish_gate(chromatin_gate, chromatin_reasons)

    lineage = ledger["lineage_identity"]
    lineage_gate, lineage_reasons = _base_gate(lineage, "lineage identity fidelity", synthetic_dataset_or_axis)
    if not _at_least_two(lineage["independent_donor_count"]):
        lineage_reasons.append("Lineage evidence lacks at least two independent donors.")
    for initial, retained in (
        (lineage["initial_identity_cells"], lineage["initial_identity_denominator"]),
        (lineage["retained_identity_cells"], lineage["retained_identity_denominator"]),
    ):
        if not _nonnegative(initial) or not _positive(retained) or initial > retained:
            lineage_reasons.append("Lineage evidence requires non-null initial and retained identity counts with positive denominators and counts not exceeding denominators.")
    if lineage["comparator_status"] != "declared":
        lineage_reasons.append("Lineage evidence lacks a declared matched comparator.")
    gates["lineage_identity_fidelity"] = _finish_gate(lineage_gate, lineage_reasons)

    oncogenic = ledger["oncogenic_safety"]
    oncogenic_gate, oncogenic_reasons = _base_gate(oncogenic, "oncogenic safety evidence", synthetic_dataset_or_axis)
    if not _at_least_two(oncogenic["independent_biological_unit_count"]):
        oncogenic_reasons.append("Oncogenic evidence lacks at least two independent biological units.")
    if not _positive(oncogenic["exposure_duration_time_units"]):
        oncogenic_reasons.append("Oncogenic evidence lacks a positive declared exposure duration.")
    if not _positive(oncogenic["follow_up_duration_time_units"]):
        oncogenic_reasons.append("Oncogenic evidence lacks a positive declared follow-up duration.")
    if not _positive(oncogenic["initial_denominator"]) or not _positive(oncogenic["final_denominator"]):
        oncogenic_reasons.append("Oncogenic evidence lacks positive initial and final assessed denominators.")
    for period in ("initial", "final"):
        denominator = oncogenic[f"{period}_denominator"]
        for outcome in ("neoplasia", "teratoma", "dysplasia", "tumor"):
            count = oncogenic[f"{period}_{outcome}_count"]
            if not _nonnegative(count) or not _positive(denominator) or count > denominator:
                oncogenic_reasons.append(f"Oncogenic {period} {outcome} count is null, negative, or exceeds its denominator.")
    accounting = oncogenic["animal_accounting"]
    if any(accounting[field] is None for field in accounting):
        oncogenic_reasons.append("Animal enrolled, dosed, surviving, early-death, necropsied, and excluded accounting is incomplete.")
    else:
        if accounting["enrolled"] <= 0 or accounting["dosed"] <= 0 or accounting["necropsied"] <= 0:
            oncogenic_reasons.append("Animal enrolled, dosed, and necropsied counts must be positive for a complete measured gate.")
        if accounting["dosed"] > accounting["enrolled"]:
            oncogenic_reasons.append("Dosed animals exceed enrolled animals.")
        if accounting["enrolled"] != accounting["surviving"] + accounting["early_deaths"] + accounting["excluded"]:
            oncogenic_reasons.append("Animal accounting does not reconcile enrolled with surviving plus early deaths plus excluded.")
        if accounting["necropsied"] > accounting["surviving"] + accounting["early_deaths"]:
            oncogenic_reasons.append("Necropsied animals exceed surviving plus early-death animals.")
        if oncogenic["initial_denominator"] != accounting["dosed"]:
            oncogenic_reasons.append("For animal evidence, the initial oncogenic denominator must equal dosed animals.")
        if oncogenic["final_denominator"] != accounting["necropsied"]:
            oncogenic_reasons.append("For animal evidence, the final oncogenic denominator must equal necropsied animals.")
    if oncogenic["unit_kind"] != "animals":
        oncogenic_reasons.append("Research readiness requires full animal safety accounting; cell-only or unassessed oncogenic evidence is insufficient for this gate.")
    if oncogenic["comparator_status"] != "declared":
        oncogenic_reasons.append("Oncogenic evidence lacks a declared matched comparator.")
    gates["oncogenic_safety_evidence"] = _finish_gate(oncogenic_gate, oncogenic_reasons)

    function = ledger["tissue_function"]
    function_gate, function_reasons = _base_gate(function, "tissue function evidence", synthetic_dataset_or_axis)
    if not function["endpoint_prespecified"]:
        function_reasons.append("The tissue-function endpoint was not declared prespecified.")
    if not _at_least_two(function["independent_biological_unit_count"]):
        function_reasons.append("Tissue-function evidence lacks at least two independent biological units.")
    if not _positive(function["exposure_duration_time_units"]):
        function_reasons.append("Tissue-function evidence lacks a positive exposure duration.")
    for count_field, denominator_field in (
        ("initial_functional_unit_count", "initial_denominator"),
        ("final_functional_unit_count", "final_denominator"),
    ):
        count = function[count_field]
        denominator = function[denominator_field]
        if not _nonnegative(count) or not _positive(denominator) or count > denominator:
            function_reasons.append(f"Tissue-function {count_field} and {denominator_field} are incomplete or inconsistent.")
    if function["comparator_status"] != "declared":
        function_reasons.append("Tissue-function evidence lacks a declared matched comparator.")
    gates["tissue_function_evidence"] = _finish_gate(function_gate, function_reasons)

    durability = ledger["post_withdrawal_durability"]
    durability_gate, durability_reasons = _base_gate(
        durability, "post-withdrawal functional durability", synthetic_dataset_or_axis
    )
    if not durability["endpoint_prespecified"]:
        durability_reasons.append("The durability endpoint was not declared prespecified.")
    if not _at_least_two(durability["independent_biological_unit_count"]):
        durability_reasons.append("Durability evidence lacks at least two independent biological units.")
    if not _at_least_two(durability["minimum_post_withdrawal_measurements_per_unit"]):
        durability_reasons.append("Durability requires at least two post-withdrawal measurements per independent unit.")
    if not _positive(durability["exposure_duration_time_units"]):
        durability_reasons.append("Durability evidence lacks a positive exposure duration.")
    if not _positive(durability["post_withdrawal_duration_time_units"]):
        durability_reasons.append("Durability evidence lacks a positive post-withdrawal washout/follow-up duration.")
    for count_field, denominator_field in (
        ("initial_functional_unit_count", "initial_denominator"),
        ("final_functional_unit_count", "final_denominator"),
    ):
        count = durability[count_field]
        denominator = durability[denominator_field]
        if not _nonnegative(count) or not _positive(denominator) or count > denominator:
            durability_reasons.append(f"Durability {count_field} and {denominator_field} are incomplete or inconsistent.")
    if not _nonnegative(durability["attrition_count"]) or not _nonnegative(durability["rebound_count"]):
        durability_reasons.append("Durability attrition and rebound counts are not declared.")
    attrition_count = durability["attrition_count"]
    rebound_count = durability["rebound_count"]
    initial_denominator = durability["initial_denominator"]
    final_denominator = durability["final_denominator"]
    if attrition_count is not None and initial_denominator is not None and attrition_count > initial_denominator:
        durability_reasons.append("Durability attrition_count exceeds initial_denominator.")
    if rebound_count is not None and final_denominator is not None and rebound_count > final_denominator:
        durability_reasons.append("Durability rebound_count exceeds final_denominator.")
    if (
        attrition_count is not None
        and initial_denominator is not None
        and final_denominator is not None
        and final_denominator + attrition_count > initial_denominator
    ):
        durability_reasons.append(
            "Durability final_denominator plus attrition_count exceeds initial_denominator; declared cohort accounting is inconsistent."
        )
    if durability["comparator_status"] != "declared":
        durability_reasons.append("Durability evidence lacks a declared matched comparator.")
    gates["post_withdrawal_functional_durability"] = _finish_gate(durability_gate, durability_reasons)
    return gates


def _biological_claim_gates() -> dict[str, Any]:
    specifications = {
        "chromatin_fidelity": "Curve fitting and a chromatin ledger do not themselves demonstrate preserved locus-specific chromatin or heterochromatin fidelity.",
        "functional_rejuvenation": "Normalized axis fits and functional ledgers do not themselves demonstrate functional rejuvenation or clinical efficacy.",
        "physiological_durability": "Raw relaxation parameters do not demonstrate durable post-withdrawal physiological function.",
        "oncogenic_safety": "No fit establishes absence of neoplasia, teratoma, dysplasia, tumor formation, clonal selection, or long-term oncogenic risk.",
        "clinical_safety": "This research-only command has no clinical trial, delivery, toxicity, or long-term human safety basis.",
        "clinical_efficacy": "This research-only command has no clinical endpoint or therapeutic-efficacy basis.",
    }
    return {
        name: {
            "status": "not_established_by_this_tool",
            "claim_supported": False,
            "blocking_reasons": [reason],
        }
        for name, reason in specifications.items()
    }


def calibrate_epigenetic_dynamics_input(document: Mapping[str, Any]) -> dict[str, Any]:
    """Validate and calibrate all declared independent axes without pooling donors."""
    document = _mapping(document, "epigenetic-calibration input")
    _keys(
        document,
        required={"schema_id", "dataset_id", "provenance", "parameter_bounds", "axes", "series", "evidence_ledger"},
        name="epigenetic-calibration input",
    )
    if document["schema_id"] != INPUT_SCHEMA_ID:
        raise ValueError(f"schema_id must be {INPUT_SCHEMA_ID}")
    dataset_id = _text(document["dataset_id"], "dataset_id")
    dataset_provenance = _provenance(document["provenance"], "provenance")
    if dataset_provenance["value_unit"] != "normalized_fraction":
        raise ValueError("provenance.value_unit must be normalized_fraction")
    bounds = _parameter_bounds(document["parameter_bounds"])
    axes = _validate_axes(document["axes"], dataset_provenance)
    series = _validate_series(document["series"], axes)
    ledger = _validate_evidence_ledger(document["evidence_ledger"], axes)
    synthetic_provenance = dataset_provenance["record_kind"] == "synthetic" or any(
        axis["provenance"]["record_kind"] == "synthetic" for axis in axes
    )

    axis_reports: list[dict[str, Any]] = []
    for axis in axes:
        axis_series = [item for item in series if item["axis_id"] == axis["axis_id"]]
        if not axis_series:
            raise ValueError(f"declared axis has no longitudinal series: {axis['axis_id']}")
        fits = [_fit_relaxation(item, bounds) for item in axis_series]
        axis_reports.append(_axis_report(axis, fits))
    evidence_gates = _evidence_gates(ledger, synthetic_provenance)
    claim_gates = _biological_claim_gates()
    total_observations = sum(len(item["observations"]) for item in series)
    fitted_series_count = sum(axis["fitted_series_count"] for axis in axis_reports)
    if synthetic_provenance:
        parameterization_status = "synthetic_only"
    elif fitted_series_count == 0:
        parameterization_status = "insufficient_data"
    else:
        parameterization_status = "exploratory_fit"

    biological_reasons: list[str] = []
    if synthetic_provenance:
        biological_reasons.append("Dataset or axis provenance is synthetic; synthetic equations cannot establish measured biological calibration.")
    for axis in axis_reports:
        if not axis["adequate_multi_donor_support_and_quality"]:
            biological_reasons.append(f"Axis {axis['axis_id']} lacks adequate multi-donor support and fit quality.")
    for gate_name, gate in evidence_gates.items():
        if not gate["gate_passed_for_research_parameterization"]:
            biological_reasons.append(f"Evidence gate {gate_name} is blocked.")
    biologically_calibrated = not biological_reasons
    return {
        "schema_id": SCHEMA_ID,
        "analysis_kind": "offline_deterministic_donor_aware_research_parameterization",
        "research_only": True,
        "dataset_id": dataset_id,
        "dataset_provenance": dataset_provenance,
        "parameterization_status": parameterization_status,
        "biologically_calibrated": biologically_calibrated,
        "biological_calibration_blocking_reasons": biological_reasons,
        "biological_calibration_interpretation": (
            "Measured research parameterization gates passed; this is not biological validation, clinical efficacy, clinical safety, or readiness for human use."
            if biologically_calibrated
            else "Not biologically calibrated; see every blocking reason. A fit alone is not biological validation."
        ),
        "biological_validation_status": "not_established_by_this_tool",
        "model": {
            "equation": "x(t)=T+(x0-T)*exp(-r*t)",
            "time_origin": "each series window.start_time",
            "scope": "one independent normalized axis and one constant-condition interval per donor/series",
            "parameter_interpretation": "Effective single-segment T and r only; never decomposed into intervention/drift parameters and never called durability.",
            "objective": _objective,
            "optimizer": _optimizer_name,
            "bounds": bounds,
            "rate_grid_points": MAX_RATE_GRID_POINTS,
            "maximum_refinements_per_series": MAX_RATE_REFINEMENTS,
            "iteration_limit_per_refinement": MAX_REFINEMENT_ITERATIONS,
            "log_rate_tolerance": LOG_RATE_TOLERANCE,
        },
        "input_summary": {
            "axis_count": len(axes),
            "series_count": len(series),
            "observed_timepoint_count": total_observations,
            "declared_independent_donor_count": len({item["donor_id"] for item in series}),
            "independent_donors_with_any_fit_count": len({
                fit["donor_id"] for axis in axis_reports for fit in axis["series_fits"] if fit["parameter_fit"] is not None
            }),
            "fitted_series_count": fitted_series_count,
            "timepoints_are_independent_donors": False,
            "pooled_population_rate_estimated": False,
        },
        "output_budget": {
            "observations_read": {"used": total_observations, "limit": MAX_TOTAL_OBSERVATIONS},
            "series_fit_records": {"used": len(series), "limit": MAX_SERIES},
            "axis_records": {"used": len(axis_reports), "limit": MAX_AXES},
            "maximum_rate_grid_points_per_series": MAX_RATE_GRID_POINTS,
            "maximum_refinement_iterations_per_interval": MAX_REFINEMENT_ITERATIONS,
            "maximum_serialized_report_bytes": MAX_OUTPUT_BYTES,
        },
        "axes": axis_reports,
        "evidence_ledger": ledger,
        "evidence_gates": evidence_gates,
        "biological_claim_gates": claim_gates,
        "readiness": {
            "biological_parameterization_gate_passed": biologically_calibrated,
            "chromatin_fidelity_established": False,
            "functional_rejuvenation_established": False,
            "physiological_durability_established": False,
            "oncogenic_safety_established": False,
            "clinical_safety_established": False,
            "clinical_efficacy_established": False,
            "clinical_ready": False,
        },
        "limitations": list(LIMITATIONS),
    }


def encode_epigenetic_calibration(report: Mapping[str, Any]) -> bytes:
    """Encode deterministic bounded strict-finite JSON with a trailing newline."""
    encoded = (json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")
    if len(encoded) > MAX_OUTPUT_BYTES:
        raise ValueError(f"epigenetic-calibration report exceeds {MAX_OUTPUT_BYTES} bytes")
    return encoded
