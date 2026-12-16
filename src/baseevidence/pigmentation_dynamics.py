"""Regional normalized skin-pigmentation scenario arithmetic.

States are synthetic normalized indices, never shade, color, SPF, mutation,
melanoma, cancer probability, cosmetic efficacy, or clinical readiness. Old and
new pool indices remain separate. Static edit/genotype metadata has no implicit
edge to signaling or pigment.
"""

from __future__ import annotations

import json
import math
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

SCHEMA_ID = "baseevidence-pigmentation-dynamics-simulation/1"
INPUT_SCHEMA_ID = "baseevidence-pigmentation-dynamics-input/1"

MAX_INPUT_BYTES = 10_000_000
MAX_OUTPUT_BYTES = 20_000_000
MAX_SCENARIOS = 8
MAX_REGIONS_PER_SCENARIO = 8
MAX_LOCI_PER_REGION = 16
MAX_WINDOWS_PER_REGION = 32
MAX_STEPS = 10_000
MAX_REGION_SAMPLES = 50_000
MAX_POST_WITHDRAWAL_RECORDS = 20_000
MAX_SAMPLED_ACTIVE_ID_REFERENCES = 100_000
MAX_SAMPLED_ACTIVE_ID_JSON_BYTES = 10_000_000
MAX_HORIZON_TIME_UNITS = 1_000_000.0
MAX_EVIDENCE_IDS = 256
_GRID_TOLERANCE = 1e-9
_ACTIVE_ID_JSON_DELIMITER_BYTES = 4

RECORD_KINDS = ("synthetic", "measured")
EVIDENCE_STATUSES = ("not_assessed", "insufficient", "sufficient_for_research_evidence")
COVERAGE_STATUSES = ("not_assessed", "unevaluable", "synthetic_declared", "measured_declared")
COMPARATOR_STATUSES = ("not_assessed", "declared_matched", "declared_unmatched")

LIMITATIONS = (
    "Regional normalized scenario arithmetic only: signaling and old/new pigment values are abstract indices, not shade, color, physical pigment concentration, or an appearance score.",
    "pool_index_sum is an arithmetic sum of two normalized indices in [0,2], not a fraction, shade, visible-color estimate, or validated optical response.",
    "Old pigment clears independently of signaling and new production; new production cannot instantly erase the old pool.",
    "Within each integration interval, new production uses the exact mean signaling for that interval as a declared constant driver. This is a bounded constant-segment coupling, not a continuously coupled time-varying ODE solution.",
    "UV input is a declared arbitrary/synthetic exposure scalar with exact input AUC only; it is not wavelength-resolved dosimetry, DNA damage, cyclobutane pyrimidine dimers, mutation, malignant conversion, melanoma, or cancer probability.",
    "Static intended-clean, bystander, off-target, and pre-existing-clone direct cell fractions are independent marginal metadata and are not summed as mutually exclusive categories; bulk allele fractions remain separate and are never converted to cell fractions.",
    "Static genotype/edit coverage has no automatic edge to signaling or pigment. Any signaling response is an independent explicit hypothetical intervention parameter.",
    "Sequence edit -> expression -> melanogenesis -> appearance coupling is unassessed without separate measured evidence; the simulator supplies no such coupling.",
    "Eumelanin and pheomelanin subtypes are not modeled or validated; the two pools are old and new normalized labels, not chemical subtypes.",
    "Regional trajectories, ranges, and explicit missing/unevaluable coverage are retained without area-weighted or cell-weighted means; no spatial uniformity is inferred from a regional average or from mosaic arithmetic.",
    "Post-withdrawal persistence of a normalized pool index is not measured compound washout, old-polymer fate, fading time, cosmetic durability, or a return-to-baseline demonstration.",
    "No shade/tan-onset/fading-time calibration, SPF or photoprotection estimate, human cosmetic efficacy, clinical readiness, or computed cancer-risk multiplier is produced.",
    "Synthetic/model output can never satisfy empirical editing/spatial, exposure/phenotype, or oncogenic-outcome evidence gates. Independent measured evidence is required and evidence completeness is not itself safety or efficacy.",
    "Oncogenic safety requires independent full-cohort accounting, matched controls, wavelength-resolved UV exposure details, follow-up, blinded site-specific pathology, and positive initial/final denominators; low or high pool/signaling states and absent detected off-targets never establish safety.",
)

CLAIM_SPECIFICATIONS = {
    "shade_tan_onset_and_fading_time_calibration": "Normalized pool trajectories are not calibrated shade, tan onset, fading time, or visible-color trajectories.",
    "spf_and_photoprotection": "No SPF, photoprotection, DNA-photoproduct shielding, or photoprotective efficacy is computed.",
    "uv_to_cpd_and_mutation": "The UV scalar drives only declared signaling arithmetic; it does not model CPDs, other DNA lesions, or mutation acquisition.",
    "malignant_conversion_melanoma_and_clinical_risk": "No malignant conversion, melanoma, cancer incidence, cancer multiplier, or individual clinical risk is computed.",
    "oncogenic_safety": "Neither low/high pigment, low signaling, absent detected off-targets, withdrawal, nor pool persistence can establish oncogenic safety without independent complete outcome evidence.",
    "human_cosmetic_efficacy": "No living-person cosmetic intervention, appearance endpoint, or efficacy denominator is modeled.",
    "clinical_readiness": "The research-only simulator provides no delivery, toxicity, clinical protocol, or human readiness assessment.",
    "genotype_to_signaling_coupling": "Static edit/genotype fractions do not determine signaling; only independent explicit intervention windows change signaling.",
    "sequence_edit_expression_melanogenesis_appearance_coupling": "The sequence edit -> expression -> melanogenesis -> appearance chain is unassessed without separate measured evidence.",
    "spatial_uniformity": "Regional ranges and retained trajectories do not establish spatial uniformity or whole-skin coverage.",
    "post_withdrawal_cosmetic_durability": "Raw post-withdrawal pool persistence is not washout-validated cosmetic durability or a durable appearance benefit.",
}


def _reject_constant(value: str) -> None:
    raise ValueError(f"non-finite JSON number is not allowed: {value}")


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON object key: {key}")
        result[key] = value
    return result


def load_pigmentation_dynamics_input(path: str | Path) -> dict[str, Any]:
    """Load bounded UTF-8 JSON, rejecting duplicate keys and NaN/Infinity."""
    raw = Path(path).read_bytes()
    if len(raw) > MAX_INPUT_BYTES:
        raise ValueError(f"pigmentation-dynamics input exceeds {MAX_INPUT_BYTES} bytes")
    try:
        document = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=_unique_object,
            parse_constant=_reject_constant,
        )
    except UnicodeDecodeError as error:
        raise ValueError("pigmentation-dynamics input must be UTF-8 JSON") from error
    except RecursionError as error:
        raise ValueError("pigmentation-dynamics input JSON nesting is too deep") from error
    if not isinstance(document, dict):
        raise ValueError("pigmentation-dynamics input must be a JSON object")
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


def _nullable_fraction(value: Any, name: str) -> float | None:
    return None if value is None else _fraction(value, name)


def _nonnegative(value: Any, name: str) -> float:
    number = _number(value, name)
    if number < 0.0:
        raise ValueError(f"{name} must be nonnegative")
    return number


def _nullable_nonnegative(value: Any, name: str) -> float | None:
    return None if value is None else _nonnegative(value, name)


def _count(value: Any, name: str) -> int | None:
    if value is None:
        return None
    if type(value) is not int or not 0 <= value <= 1_000_000_000_000_000:
        raise ValueError(f"{name} must be null or an integer from 0 to 1000000000000000")
    return value


def _boolean(value: Any, name: str) -> bool:
    if type(value) is not bool:
        raise ValueError(f"{name} must be a boolean")
    return value


def _provenance(value: Any, name: str) -> dict[str, Any]:
    provenance = _mapping(value, name)
    _keys(provenance, required={"record_kind", "source_description"}, name=name)
    record_kind = provenance["record_kind"]
    if record_kind not in RECORD_KINDS:
        raise ValueError(f"{name}.record_kind must be synthetic or measured")
    return {
        "record_kind": record_kind,
        "source_description": _text(
            provenance["source_description"], f"{name}.source_description", maximum=4000
        ),
    }


def _evidence_status(value: Any, name: str) -> str:
    if value not in EVIDENCE_STATUSES:
        raise ValueError(f"{name} must be one of {', '.join(EVIDENCE_STATUSES)}")
    return value


def _comparator(value: Any, name: str) -> str:
    if value not in COMPARATOR_STATUSES:
        raise ValueError(f"{name} must be one of {', '.join(COMPARATOR_STATUSES)}")
    return value


def _id_list(value: Any, name: str) -> list[str]:
    items = _sequence(value, name)
    if len(items) > MAX_EVIDENCE_IDS:
        raise ValueError(f"{name} exceeds {MAX_EVIDENCE_IDS} IDs")
    result = [_text(item, f"{name}[{index}]") for index, item in enumerate(items)]
    if len(set(result)) != len(result):
        raise ValueError(f"{name} must contain unique IDs")
    return result


def _grid_index(value: float, step: float, name: str) -> int:
    quotient = value / step
    if not math.isfinite(quotient):
        raise ValueError(f"{name} / step_time_units must be a finite grid index")
    nearest = round(quotient)
    if not math.isclose(quotient, nearest, rel_tol=0.0, abs_tol=_GRID_TOLERANCE):
        raise ValueError(f"{name} must align with the step_time_units grid")
    return int(nearest)


def _validate_time(horizon: Any, step: Any) -> tuple[float, float, int]:
    horizon_value = _number(horizon, "horizon_time_units")
    step_value = _number(step, "step_time_units")
    if not 0.0 < horizon_value <= MAX_HORIZON_TIME_UNITS:
        raise ValueError(f"horizon_time_units must be greater than 0 and at most {MAX_HORIZON_TIME_UNITS}")
    if not 0.0 < step_value <= horizon_value:
        raise ValueError("step_time_units must be greater than 0 and no greater than horizon_time_units")
    step_count = _grid_index(horizon_value, step_value, "horizon_time_units")
    if not 1 <= step_count <= MAX_STEPS:
        raise ValueError(f"horizon_time_units / step_time_units must produce 1..{MAX_STEPS} steps")
    return horizon_value, step_value, step_count


def _window_bounds(
    window: Mapping[str, Any], *, horizon: float, step: float, step_count: int, name: str
) -> tuple[str, float, float, int, int, str]:
    window_id = _text(window["id"], f"{name}.id")
    start = _number(window["start_time"], f"{name}.start_time")
    end = _number(window["end_time"], f"{name}.end_time")
    if start < 0.0 or end > horizon or not start < end:
        raise ValueError(f"{name} requires 0 <= start_time < end_time <= horizon_time_units")
    start_step = _grid_index(start, step, f"{name}.start_time")
    end_step = _grid_index(end, step, f"{name}.end_time")
    if not 0 <= start_step < end_step <= step_count:
        raise ValueError(f"{name} boundaries must describe a nonempty aligned interval")
    notes = _text(window.get("notes", ""), f"{name}.notes", maximum=4000, allow_empty=True)
    return window_id, start, end, start_step, end_step, notes


def _validate_uv_window(
    value: Any, *, horizon: float, step: float, step_count: int, name: str
) -> dict[str, Any]:
    window = _mapping(value, name)
    _keys(
        window,
        required={
            "id",
            "start_time",
            "end_time",
            "uv_input_rate_per_time",
            "signaling_rate_per_uv_input_unit",
            "signaling_target",
        },
        optional={"notes"},
        name=name,
    )
    window_id, start, end, start_step, end_step, notes = _window_bounds(
        window, horizon=horizon, step=step, step_count=step_count, name=name
    )
    return {
        "id": window_id,
        "start_time": start,
        "end_time": end,
        "start_step": start_step,
        "end_step": end_step,
        "uv_input_rate_per_time": _nonnegative(
            window["uv_input_rate_per_time"], f"{name}.uv_input_rate_per_time"
        ),
        "signaling_rate_per_uv_input_unit": _nonnegative(
            window["signaling_rate_per_uv_input_unit"], f"{name}.signaling_rate_per_uv_input_unit"
        ),
        "signaling_target": _fraction(window["signaling_target"], f"{name}.signaling_target"),
        "notes": notes,
    }


def _validate_intervention(
    value: Any, *, horizon: float, step: float, step_count: int, name: str
) -> dict[str, Any]:
    window = _mapping(value, name)
    _keys(
        window,
        required={"id", "start_time", "end_time", "rate_per_time_unit", "target"},
        optional={"notes"},
        name=name,
    )
    window_id, start, end, start_step, end_step, notes = _window_bounds(
        window, horizon=horizon, step=step, step_count=step_count, name=name
    )
    return {
        "id": window_id,
        "start_time": start,
        "end_time": end,
        "start_step": start_step,
        "end_step": end_step,
        "rate_per_time_unit": _nonnegative(window["rate_per_time_unit"], f"{name}.rate_per_time_unit"),
        "target": _fraction(window["target"], f"{name}.target"),
        "notes": notes,
    }


def _validate_spatial_coverage(value: Any, name: str) -> dict[str, Any]:
    coverage = _mapping(value, name)
    _keys(coverage, required={"area", "cell_fraction", "cell_fraction_status", "notes"}, name=name)
    raw_area = coverage["area"]
    area: dict[str, Any] | None
    if raw_area is None:
        area = None
    else:
        area_name = f"{name}.area"
        area_value = _mapping(raw_area, area_name)
        _keys(area_value, required={"value", "unit", "record_kind"}, name=area_name)
        record_kind = area_value["record_kind"]
        if record_kind not in RECORD_KINDS:
            raise ValueError(f"{area_name}.record_kind must be synthetic or measured")
        area = {
            "value": _nonnegative(area_value["value"], f"{area_name}.value"),
            "unit": _text(area_value["unit"], f"{area_name}.unit", maximum=100),
            "record_kind": record_kind,
        }
    cell_fraction = _nullable_fraction(coverage["cell_fraction"], f"{name}.cell_fraction")
    status = coverage["cell_fraction_status"]
    if status not in COVERAGE_STATUSES:
        raise ValueError(f"{name}.cell_fraction_status must be one of {', '.join(COVERAGE_STATUSES)}")
    if cell_fraction is None and status not in ("not_assessed", "unevaluable"):
        raise ValueError(f"{name} null cell_fraction requires not_assessed or unevaluable status")
    if cell_fraction is not None and status not in ("synthetic_declared", "measured_declared"):
        raise ValueError(f"{name} numeric cell_fraction requires synthetic_declared or measured_declared status")
    return {
        "area": area,
        "cell_fraction": cell_fraction,
        "cell_fraction_status": status,
        "notes": _text(coverage["notes"], f"{name}.notes", maximum=4000, allow_empty=True),
    }


def _validate_static_locus(value: Any, name: str) -> dict[str, Any]:
    locus = _mapping(value, name)
    fraction_fields = (
        "intended_clean_cell_fraction",
        "bystander_cell_fraction",
        "off_target_cell_fraction",
        "pre_existing_clone_cell_fraction",
        "bulk_intended_allele_fraction",
        "bulk_off_target_allele_fraction",
    )
    _keys(locus, required={"locus_id", "evaluation_status", *fraction_fields, "notes"}, name=name)
    status = locus["evaluation_status"]
    if status not in COVERAGE_STATUSES:
        raise ValueError(f"{name}.evaluation_status must be one of {', '.join(COVERAGE_STATUSES)}")
    fractions = {field: _nullable_fraction(locus[field], f"{name}.{field}") for field in fraction_fields}
    any_supplied = any(value is not None for value in fractions.values())
    if any_supplied and status not in ("synthetic_declared", "measured_declared"):
        raise ValueError(f"{name} supplied fractions require a declared evaluation_status")
    if not any_supplied and status not in ("not_assessed", "unevaluable"):
        raise ValueError(f"{name} all-null fractions require not_assessed or unevaluable status")
    return {
        "locus_id": _text(locus["locus_id"], f"{name}.locus_id"),
        "evaluation_status": status,
        **fractions,
        "cell_fraction_semantics": "independent_marginal_direct_cell_fractions_not_mutually_exclusive_not_bulk_allele_fractions",
        "bulk_allele_fraction_semantics": "separate_bulk_measurements_not_convertible_to_direct_cell_fractions",
        "notes": _text(locus["notes"], f"{name}.notes", maximum=4000, allow_empty=True),
    }


def _validate_region(
    value: Any, *, horizon: float, step: float, step_count: int, name: str
) -> dict[str, Any]:
    region = _mapping(value, name)
    _keys(
        region,
        required={
            "id",
            "description",
            "initial_signaling",
            "baseline_return_rate_per_time_unit",
            "initial_old_pigment_pool_index",
            "clearance_old_per_time_unit",
            "initial_new_pigment_pool_index",
            "new_production_rate_per_time_unit",
            "clearance_new_per_time_unit",
            "spatial_coverage",
            "static_edit_coverage",
        },
        optional={"uv_windows", "signaling_intervention_windows"},
        name=name,
    )
    raw_loci = _sequence(region["static_edit_coverage"], f"{name}.static_edit_coverage")
    if not raw_loci:
        raise ValueError(f"{name}.static_edit_coverage must be nonempty")
    if len(raw_loci) > MAX_LOCI_PER_REGION:
        raise ValueError(f"{name} exceeds {MAX_LOCI_PER_REGION} static loci")
    loci: list[dict[str, Any]] = []
    locus_ids: set[str] = set()
    for index, raw_locus in enumerate(raw_loci):
        locus = _validate_static_locus(raw_locus, f"{name}.static_edit_coverage[{index}]")
        if locus["locus_id"] in locus_ids:
            raise ValueError(f"{name} has duplicate locus id: {locus['locus_id']}")
        locus_ids.add(locus["locus_id"])
        loci.append(locus)

    raw_uv = _sequence(region.get("uv_windows", []), f"{name}.uv_windows")
    raw_interventions = _sequence(
        region.get("signaling_intervention_windows", []), f"{name}.signaling_intervention_windows"
    )
    if len(raw_uv) > MAX_WINDOWS_PER_REGION or len(raw_interventions) > MAX_WINDOWS_PER_REGION:
        raise ValueError(f"{name} exceeds {MAX_WINDOWS_PER_REGION} windows of one kind")
    uv_windows = [
        _validate_uv_window(
            raw, horizon=horizon, step=step, step_count=step_count, name=f"{name}.uv_windows[{index}]"
        )
        for index, raw in enumerate(raw_uv)
    ]
    interventions = [
        _validate_intervention(
            raw,
            horizon=horizon,
            step=step,
            step_count=step_count,
            name=f"{name}.signaling_intervention_windows[{index}]",
        )
        for index, raw in enumerate(raw_interventions)
    ]
    uv_windows.sort(key=lambda item: (item["start_step"], item["end_step"], item["id"]))
    interventions.sort(key=lambda item: (item["start_step"], item["end_step"], item["id"]))
    return {
        "id": _text(region["id"], f"{name}.id"),
        "description": _text(region["description"], f"{name}.description", maximum=4000),
        "initial_signaling": _fraction(region["initial_signaling"], f"{name}.initial_signaling"),
        "baseline_return_rate_per_time_unit": _nonnegative(
            region["baseline_return_rate_per_time_unit"], f"{name}.baseline_return_rate_per_time_unit"
        ),
        "initial_old_pigment_pool_index": _fraction(
            region["initial_old_pigment_pool_index"], f"{name}.initial_old_pigment_pool_index"
        ),
        "clearance_old_per_time_unit": _nonnegative(
            region["clearance_old_per_time_unit"], f"{name}.clearance_old_per_time_unit"
        ),
        "initial_new_pigment_pool_index": _fraction(
            region["initial_new_pigment_pool_index"], f"{name}.initial_new_pigment_pool_index"
        ),
        "new_production_rate_per_time_unit": _nonnegative(
            region["new_production_rate_per_time_unit"], f"{name}.new_production_rate_per_time_unit"
        ),
        "clearance_new_per_time_unit": _nonnegative(
            region["clearance_new_per_time_unit"], f"{name}.clearance_new_per_time_unit"
        ),
        "spatial_coverage": _validate_spatial_coverage(region["spatial_coverage"], f"{name}.spatial_coverage"),
        "static_edit_coverage": loci,
        "static_genotype_to_signaling_coupling": "none_independent_hypothetical_interventions_only",
        "uv_windows": uv_windows,
        "signaling_intervention_windows": interventions,
    }


def _validate_scenarios(
    scenarios: Sequence[Any], *, horizon: float, step: float, step_count: int
) -> list[dict[str, Any]]:
    if not scenarios:
        raise ValueError("scenarios must be nonempty")
    if len(scenarios) > MAX_SCENARIOS:
        raise ValueError(f"at most {MAX_SCENARIOS} scenarios are allowed")
    validated: list[dict[str, Any]] = []
    scenario_ids: set[str] = set()
    for scenario_index, raw_scenario in enumerate(scenarios):
        name = f"scenarios[{scenario_index}]"
        scenario = _mapping(raw_scenario, name)
        _keys(scenario, required={"id", "description", "regions"}, name=name)
        scenario_id = _text(scenario["id"], f"{name}.id")
        if scenario_id in scenario_ids:
            raise ValueError(f"duplicate scenario id: {scenario_id}")
        scenario_ids.add(scenario_id)
        raw_regions = _sequence(scenario["regions"], f"{name}.regions")
        if not raw_regions:
            raise ValueError(f"{name}.regions must be nonempty")
        if len(raw_regions) > MAX_REGIONS_PER_SCENARIO:
            raise ValueError(f"{name} exceeds {MAX_REGIONS_PER_SCENARIO} regions")
        regions: list[dict[str, Any]] = []
        region_ids: set[str] = set()
        window_ids: set[str] = set()
        for region_index, raw_region in enumerate(raw_regions):
            region = _validate_region(
                raw_region,
                horizon=horizon,
                step=step,
                step_count=step_count,
                name=f"{name}.regions[{region_index}]",
            )
            if region["id"] in region_ids:
                raise ValueError(f"{name} has duplicate region id: {region['id']}")
            region_ids.add(region["id"])
            for window in (*region["uv_windows"], *region["signaling_intervention_windows"]):
                if window["id"] in window_ids:
                    raise ValueError(f"{name} has duplicate window id: {window['id']}")
                window_ids.add(window["id"])
            regions.append(region)
        validated.append(
            {
                "id": scenario_id,
                "description": _text(scenario["description"], f"{name}.description", maximum=4000),
                "regions": regions,
            }
        )
    return validated


def _animal_accounting(value: Any, name: str) -> dict[str, Any]:
    accounting = _mapping(value, name)
    fields = ("enrolled", "dosed", "surviving", "early_deaths", "necropsied", "excluded")
    _keys(accounting, required=set(fields), name=name)
    return {field: _count(accounting[field], f"{name}.{field}") for field in fields}


def _validate_evidence_ledger(value: Any, scenarios: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    ledger = _mapping(value, "evidence_ledger")
    _keys(
        ledger,
        required={"editing_spatial_coverage", "exposure_phenotype_measurement", "oncogenic_outcomes"},
        name="evidence_ledger",
    )
    region_ids = sorted({region["id"] for scenario in scenarios for region in scenario["regions"]})
    locus_ids = sorted(
        {
            locus["locus_id"]
            for scenario in scenarios
            for region in scenario["regions"]
            for locus in region["static_edit_coverage"]
        }
    )

    coverage_name = "evidence_ledger.editing_spatial_coverage"
    coverage = _mapping(ledger["editing_spatial_coverage"], coverage_name)
    _keys(
        coverage,
        required={
            "status",
            "provenance",
            "covered_region_ids",
            "covered_locus_ids",
            "direct_cell_fraction_measurement_complete",
            "spatial_area_cell_coverage_complete",
            "bulk_to_cell_conversion_validated",
            "matched_comparator_status",
            "limitations",
        },
        name=coverage_name,
    )
    validated_coverage = {
        "status": _evidence_status(coverage["status"], f"{coverage_name}.status"),
        "provenance": _provenance(coverage["provenance"], f"{coverage_name}.provenance"),
        "covered_region_ids": _id_list(coverage["covered_region_ids"], f"{coverage_name}.covered_region_ids"),
        "covered_locus_ids": _id_list(coverage["covered_locus_ids"], f"{coverage_name}.covered_locus_ids"),
        "direct_cell_fraction_measurement_complete": _boolean(
            coverage["direct_cell_fraction_measurement_complete"],
            f"{coverage_name}.direct_cell_fraction_measurement_complete",
        ),
        "spatial_area_cell_coverage_complete": _boolean(
            coverage["spatial_area_cell_coverage_complete"], f"{coverage_name}.spatial_area_cell_coverage_complete"
        ),
        "bulk_to_cell_conversion_validated": _boolean(
            coverage["bulk_to_cell_conversion_validated"], f"{coverage_name}.bulk_to_cell_conversion_validated"
        ),
        "matched_comparator_status": _comparator(
            coverage["matched_comparator_status"], f"{coverage_name}.matched_comparator_status"
        ),
        "limitations": _text(coverage["limitations"], f"{coverage_name}.limitations", maximum=4000),
    }

    exposure_name = "evidence_ledger.exposure_phenotype_measurement"
    exposure = _mapping(ledger["exposure_phenotype_measurement"], exposure_name)
    _keys(
        exposure,
        required={
            "status",
            "provenance",
            "covered_region_ids",
            "wavelength_resolved_uv_dose_schedule_area_duration_complete",
            "signaling_measurement_complete",
            "old_new_pigment_measurement_complete",
            "appearance_measurement_complete",
            "matched_comparator_status",
            "follow_up_duration_time_units",
            "initial_denominator",
            "final_denominator",
            "limitations",
        },
        name=exposure_name,
    )
    validated_exposure = {
        "status": _evidence_status(exposure["status"], f"{exposure_name}.status"),
        "provenance": _provenance(exposure["provenance"], f"{exposure_name}.provenance"),
        "covered_region_ids": _id_list(exposure["covered_region_ids"], f"{exposure_name}.covered_region_ids"),
        "wavelength_resolved_uv_dose_schedule_area_duration_complete": _boolean(
            exposure["wavelength_resolved_uv_dose_schedule_area_duration_complete"],
            f"{exposure_name}.wavelength_resolved_uv_dose_schedule_area_duration_complete",
        ),
        "signaling_measurement_complete": _boolean(
            exposure["signaling_measurement_complete"], f"{exposure_name}.signaling_measurement_complete"
        ),
        "old_new_pigment_measurement_complete": _boolean(
            exposure["old_new_pigment_measurement_complete"], f"{exposure_name}.old_new_pigment_measurement_complete"
        ),
        "appearance_measurement_complete": _boolean(
            exposure["appearance_measurement_complete"], f"{exposure_name}.appearance_measurement_complete"
        ),
        "matched_comparator_status": _comparator(
            exposure["matched_comparator_status"], f"{exposure_name}.matched_comparator_status"
        ),
        "follow_up_duration_time_units": _nullable_nonnegative(
            exposure["follow_up_duration_time_units"], f"{exposure_name}.follow_up_duration_time_units"
        ),
        "initial_denominator": _count(exposure["initial_denominator"], f"{exposure_name}.initial_denominator"),
        "final_denominator": _count(exposure["final_denominator"], f"{exposure_name}.final_denominator"),
        "limitations": _text(exposure["limitations"], f"{exposure_name}.limitations", maximum=4000),
    }

    oncogenic_name = "evidence_ledger.oncogenic_outcomes"
    oncogenic = _mapping(ledger["oncogenic_outcomes"], oncogenic_name)
    _keys(
        oncogenic,
        required={
            "status",
            "provenance",
            "unit_kind",
            "independent_biological_unit_count",
            "uv_exposure_duration_time_units",
            "follow_up_duration_time_units",
            "wavelength_resolved_uv_dose_schedule_area_duration_complete",
            "blinded_site_specific_pathology",
            "initial_positive_count",
            "final_positive_count",
            "initial_denominator",
            "final_denominator",
            "animal_accounting",
            "matched_control_status",
            "limitations",
        },
        name=oncogenic_name,
    )
    if oncogenic["unit_kind"] not in ("not_assessed", "cells", "animals"):
        raise ValueError(f"{oncogenic_name}.unit_kind must be not_assessed, cells, or animals")
    validated_oncogenic = {
        "status": _evidence_status(oncogenic["status"], f"{oncogenic_name}.status"),
        "provenance": _provenance(oncogenic["provenance"], f"{oncogenic_name}.provenance"),
        "unit_kind": oncogenic["unit_kind"],
        "independent_biological_unit_count": _count(
            oncogenic["independent_biological_unit_count"], f"{oncogenic_name}.independent_biological_unit_count"
        ),
        "uv_exposure_duration_time_units": _nullable_nonnegative(
            oncogenic["uv_exposure_duration_time_units"], f"{oncogenic_name}.uv_exposure_duration_time_units"
        ),
        "follow_up_duration_time_units": _nullable_nonnegative(
            oncogenic["follow_up_duration_time_units"], f"{oncogenic_name}.follow_up_duration_time_units"
        ),
        "wavelength_resolved_uv_dose_schedule_area_duration_complete": _boolean(
            oncogenic["wavelength_resolved_uv_dose_schedule_area_duration_complete"],
            f"{oncogenic_name}.wavelength_resolved_uv_dose_schedule_area_duration_complete",
        ),
        "blinded_site_specific_pathology": _boolean(
            oncogenic["blinded_site_specific_pathology"], f"{oncogenic_name}.blinded_site_specific_pathology"
        ),
        "initial_positive_count": _count(
            oncogenic["initial_positive_count"], f"{oncogenic_name}.initial_positive_count"
        ),
        "final_positive_count": _count(oncogenic["final_positive_count"], f"{oncogenic_name}.final_positive_count"),
        "initial_denominator": _count(oncogenic["initial_denominator"], f"{oncogenic_name}.initial_denominator"),
        "final_denominator": _count(oncogenic["final_denominator"], f"{oncogenic_name}.final_denominator"),
        "animal_accounting": _animal_accounting(
            oncogenic["animal_accounting"], f"{oncogenic_name}.animal_accounting"
        ),
        "matched_control_status": _comparator(
            oncogenic["matched_control_status"], f"{oncogenic_name}.matched_control_status"
        ),
        "limitations": _text(oncogenic["limitations"], f"{oncogenic_name}.limitations", maximum=4000),
    }
    return {
        "editing_spatial_coverage": validated_coverage,
        "exposure_phenotype_measurement": validated_exposure,
        "oncogenic_outcomes": validated_oncogenic,
        "required_region_ids_for_coverage": region_ids,
        "required_locus_ids_for_coverage": locus_ids,
    }


def _output_budget(scenarios: Sequence[Mapping[str, Any]], step_count: int) -> dict[str, Any]:
    region_samples = 0
    withdrawal_records = 0
    active_references = 0
    active_bytes = 0
    for scenario in scenarios:
        region_samples += (step_count + 1) * len(scenario["regions"])
        for region in scenario["regions"]:
            withdrawal_records += len(region["uv_windows"]) + len(region["signaling_intervention_windows"])
            for window in (*region["uv_windows"], *region["signaling_intervention_windows"]):
                duration = window["end_step"] - window["start_step"]
                active_references += duration
                active_bytes += duration * (
                    len(json.dumps(window["id"], ensure_ascii=True)) + _ACTIVE_ID_JSON_DELIMITER_BYTES
                )
    if region_samples > MAX_REGION_SAMPLES:
        raise ValueError(f"simulation would exceed {MAX_REGION_SAMPLES} regional samples")
    if withdrawal_records > MAX_POST_WITHDRAWAL_RECORDS:
        raise ValueError(f"simulation would exceed {MAX_POST_WITHDRAWAL_RECORDS} post-withdrawal records")
    if active_references > MAX_SAMPLED_ACTIVE_ID_REFERENCES:
        raise ValueError(f"simulation would exceed {MAX_SAMPLED_ACTIVE_ID_REFERENCES} sampled active-ID references")
    if active_bytes > MAX_SAMPLED_ACTIVE_ID_JSON_BYTES:
        raise ValueError(f"simulation would exceed {MAX_SAMPLED_ACTIVE_ID_JSON_BYTES} approximate active-ID JSON bytes")
    return {
        "regional_samples": {"used": region_samples, "limit": MAX_REGION_SAMPLES},
        "post_withdrawal_records": {"used": withdrawal_records, "limit": MAX_POST_WITHDRAWAL_RECORDS},
        "sampled_active_id_references": {
            "used": active_references,
            "limit": MAX_SAMPLED_ACTIVE_ID_REFERENCES,
        },
        "sampled_active_id_approximate_json_bytes": {
            "used": active_bytes,
            "limit": MAX_SAMPLED_ACTIVE_ID_JSON_BYTES,
            "delimiter_allowance_per_reference": _ACTIVE_ID_JSON_DELIMITER_BYTES,
        },
        "serialized_report_bytes": {"limit": MAX_OUTPUT_BYTES, "checked_at_encoding": True},
    }


def _compensated_add(total: float, compensation: float, value: float) -> tuple[float, float]:
    updated = total + value
    if abs(total) >= abs(value):
        compensation += (total - updated) + value
    else:
        compensation += (value - updated) + total
    return updated, compensation


def _decay_and_integrated_fraction(exponent: float) -> tuple[float, float]:
    """Return exp(-exponent) and (1-exp(-exponent))/exponent without forming lambda."""
    if math.isinf(exponent):
        return 0.0, 0.0
    if exponent == 0.0:
        return 1.0, 1.0
    relaxation = -math.expm1(-exponent)
    return math.exp(-exponent), relaxation / exponent


def _advance_signaling(
    region: Mapping[str, Any],
    uv_windows: Sequence[Mapping[str, Any]],
    interventions: Sequence[Mapping[str, Any]],
    value: float,
    duration: float,
    step_index: int,
) -> tuple[float, float]:
    rates_and_targets: list[tuple[float, float]] = [
        (region["baseline_return_rate_per_time_unit"], 0.0)
    ]
    for window in uv_windows:
        effective_rate = window["uv_input_rate_per_time"] * window["signaling_rate_per_uv_input_unit"]
        if not math.isfinite(effective_rate):
            raise ValueError(f"non-finite UV signaling rate for region {region['id']} at step {step_index}")
        rates_and_targets.append((effective_rate, window["signaling_target"]))
    rates_and_targets.extend(
        (window["rate_per_time_unit"], window["target"]) for window in interventions
    )
    maximum = max(rate for rate, _ in rates_and_targets)
    if maximum == 0.0:
        return value, value * duration
    normalized_rates = [rate / maximum for rate, _ in rates_and_targets]
    scaled_rate = math.fsum(normalized_rates)
    equilibrium = math.fsum(
        normalized_rate * target
        for normalized_rate, (_, target) in zip(normalized_rates, rates_and_targets, strict=True)
    ) / scaled_rate
    # Form lambda*duration without materializing a potentially infinite lambda.
    exponent = (maximum * duration) * scaled_rate
    _, integrated_fraction = _decay_and_integrated_fraction(exponent)
    relaxation = 1.0 if math.isinf(exponent) else -math.expm1(-exponent)
    next_value = value + (equilibrium - value) * relaxation
    area = duration * (equilibrium + (value - equilibrium) * integrated_fraction)
    next_value = min(1.0, max(0.0, next_value))
    area = min(duration, max(0.0, area))
    if not math.isfinite(next_value) or not math.isfinite(area):
        raise ValueError(f"non-finite signaling result for region {region['id']} at step {step_index}")
    return next_value, area


def _advance_old(value: float, clearance: float, duration: float) -> tuple[float, float]:
    decay, integrated_fraction = _decay_and_integrated_fraction(clearance * duration)
    next_value = value * decay
    area = duration * value * integrated_fraction
    next_value = min(1.0, max(0.0, next_value))
    area = min(duration, max(0.0, area))
    return next_value, area


def _advance_new(value: float, production: float, clearance: float, mean_signaling: float, duration: float) -> tuple[float, float]:
    driven_production = production * mean_signaling
    maximum = max(driven_production, clearance)
    if maximum == 0.0:
        return value, value * duration
    scaled_driven_production = driven_production / maximum
    scaled_clearance = clearance / maximum
    scaled_rate = scaled_driven_production + scaled_clearance
    equilibrium = scaled_driven_production / scaled_rate
    # Form lambda*duration without materializing a potentially infinite lambda.
    exponent = (maximum * duration) * scaled_rate
    _, integrated_fraction = _decay_and_integrated_fraction(exponent)
    relaxation = 1.0 if math.isinf(exponent) else -math.expm1(-exponent)
    next_value = value + (equilibrium - value) * relaxation
    area = duration * (equilibrium + (value - equilibrium) * integrated_fraction)
    next_value = min(1.0, max(0.0, next_value))
    area = min(duration, max(0.0, area))
    if not math.isfinite(next_value) or not math.isfinite(area):
        raise ValueError("non-finite new-pigment equation result")
    return next_value, area


def _uv_area(uv_windows: Sequence[Mapping[str, Any]], duration: float, region_id: str, step_index: int) -> float:
    if not uv_windows:
        return 0.0
    maximum = max(window["uv_input_rate_per_time"] for window in uv_windows)
    if maximum == 0.0:
        return 0.0
    scaled_sum = math.fsum(window["uv_input_rate_per_time"] / maximum for window in uv_windows)
    area = maximum * duration * scaled_sum
    if not math.isfinite(area) or area < 0.0:
        raise ValueError(f"non-finite cumulative UV input AUC for region {region_id} at step {step_index}")
    return area


def _old_fraction(old: float, new: float) -> float | None:
    denominator = old + new
    return None if denominator == 0.0 else old / denominator


def _state_values(state: Mapping[str, Any]) -> dict[str, Any]:
    old = state["old_pigment_pool_index"]
    new = state["new_pigment_pool_index"]
    return {
        "signaling": state["signaling"],
        "old_pigment_pool_index": old,
        "new_pigment_pool_index": new,
        "pool_index_sum": old + new,
        "old_fraction": _old_fraction(old, new),
    }


def _sample_region(
    values: Mapping[str, float], areas: Mapping[str, float], uv_ids: list[str], intervention_ids: list[str]
) -> dict[str, Any]:
    return {
        **_state_values(values),
        "cumulative_signaling_auc": areas["signaling"],
        "cumulative_old_pigment_pool_index_auc": areas["old_pigment_pool_index"],
        "cumulative_new_pigment_pool_index_auc": areas["new_pigment_pool_index"],
        "cumulative_pool_index_sum_auc": areas["old_pigment_pool_index"] + areas["new_pigment_pool_index"],
        "cumulative_uv_input_auc": areas["uv_input"],
        "active_uv_window_ids": uv_ids,
        "active_signaling_intervention_window_ids": intervention_ids,
    }


def _active_windows(windows: Sequence[Mapping[str, Any]], step_index: int) -> list[Mapping[str, Any]]:
    return [window for window in windows if window["start_step"] <= step_index < window["end_step"]]


def _active_ids(windows: Sequence[Mapping[str, Any]], sample_step: int, step_count: int) -> list[str]:
    if sample_step >= step_count:
        return []
    return [window["id"] for window in _active_windows(windows, sample_step)]


def _region_summary(samples: Sequence[Mapping[str, Any]], horizon: float) -> dict[str, Any]:
    summaries: dict[str, Any] = {}
    for metric in ("signaling", "old_pigment_pool_index", "new_pigment_pool_index", "pool_index_sum"):
        values = [sample[metric] for sample in samples]
        if metric == "signaling":
            integrated = samples[-1]["cumulative_signaling_auc"]
        elif metric == "old_pigment_pool_index":
            integrated = samples[-1]["cumulative_old_pigment_pool_index_auc"]
        elif metric == "new_pigment_pool_index":
            integrated = samples[-1]["cumulative_new_pigment_pool_index_auc"]
        else:
            integrated = samples[-1]["cumulative_pool_index_sum_auc"]
        summaries[metric] = {
            "initial_value": values[0],
            "final_value": values[-1],
            "min_value": min(values),
            "max_value": max(values),
            "integrated_auc": integrated,
            "time_averaged_value": integrated / horizon,
            "raw_final_minus_initial": values[-1] - values[0],
        }
    summaries["uv_input"] = {
        "integrated_uv_input_auc": samples[-1]["cumulative_uv_input_auc"],
        "time_averaged_uv_input_rate": samples[-1]["cumulative_uv_input_auc"] / horizon,
    }
    summaries["final_old_fraction"] = samples[-1]["old_fraction"]
    return summaries


def _regional_spread(samples: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for metric in ("signaling", "old_pigment_pool_index", "new_pigment_pool_index", "pool_index_sum"):
        initial_values = [sample[metric] for sample in samples[0].values()]
        final_values = [sample[metric] for sample in samples[-1].values()]
        ranges = []
        for sample in samples:
            values = [region_sample[metric] for region_sample in sample.values()]
            ranges.append(max(values) - min(values))
        maximum_range = max(ranges)
        result[metric] = {
            "initial_min": min(initial_values),
            "initial_max": max(initial_values),
            "initial_range": max(initial_values) - min(initial_values),
            "final_min": min(final_values),
            "final_max": max(final_values),
            "final_range": max(final_values) - min(final_values),
            "maximum_sample_range": maximum_range,
            "first_sample_index_at_maximum_sample_range": ranges.index(maximum_range),
            "mean_or_area_weighted_average_computed": False,
        }
    return result


def _coverage_summary(regions: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    records = []
    missing_cell = []
    missing_area = []
    for region in regions:
        coverage = region["spatial_coverage"]
        if coverage["cell_fraction"] is None:
            missing_cell.append(region["id"])
        if coverage["area"] is None:
            missing_area.append(region["id"])
        records.append(
            {
                "region_id": region["id"],
                "area": coverage["area"],
                "cell_fraction": coverage["cell_fraction"],
                "cell_fraction_status": coverage["cell_fraction_status"],
                "coverage_complete": coverage["area"] is not None and coverage["cell_fraction"] is not None,
                "notes": coverage["notes"],
            }
        )
    return {
        "regions": records,
        "missing_or_unevaluable_cell_coverage_region_ids": missing_cell,
        "missing_area_region_ids": missing_area,
        "unknown_coverage_values_are_null_not_zero": True,
        "spatial_uniformity_inferred": False,
    }


def _public_window(window: Mapping[str, Any]) -> dict[str, Any]:
    return {key: value for key, value in window.items() if key not in ("start_step", "end_step")}


def _public_region(region: Mapping[str, Any]) -> dict[str, Any]:
    return {
        **{key: value for key, value in region.items() if key not in ("uv_windows", "signaling_intervention_windows")},
        "uv_windows": [_public_window(window) for window in region["uv_windows"]],
        "signaling_intervention_windows": [
            _public_window(window) for window in region["signaling_intervention_windows"]
        ],
    }


def _post_withdrawal_record(
    region_id: str, kind: str, window: Mapping[str, Any], samples: Sequence[Mapping[str, Any]], horizon: float
) -> dict[str, Any]:
    at_start = _state_values(samples[window["start_step"]])
    at_end = _state_values(samples[window["end_step"]])
    at_horizon = _state_values(samples[-1])
    metrics = ("signaling", "old_pigment_pool_index", "new_pigment_pool_index", "pool_index_sum")
    return {
        "region_id": region_id,
        "window_id": window["id"],
        "window_kind": kind,
        "window_start_time": window["start_time"],
        "window_end_time": window["end_time"],
        "post_withdrawal_duration_time_units": horizon - window["end_time"],
        "window_start_states": at_start,
        "window_end_states": at_end,
        "horizon_states": at_horizon,
        "raw_horizon_minus_window_end": {metric: at_horizon[metric] - at_end[metric] for metric in metrics},
        "washout_validated_cosmetic_durability": False,
        "interpretation": "Raw normalized-state persistence after withdrawal only; not compound washout, pigment-fate validation, fading, or cosmetic durability.",
    }


def _finite_uv_delta(baseline: float, scenario: float) -> dict[str, Any]:
    candidate = baseline - scenario
    if math.isfinite(candidate):
        return {"value": candidate, "status": "defined"}
    return {"value": None, "status": "overflow"}


def _identity_region(region: Mapping[str, Any]) -> dict[str, Any]:
    return {
        key: value
        for key, value in region.items()
        if key not in ("uv_windows", "signaling_intervention_windows")
    }


def _comparison(scenario: Mapping[str, Any], baseline: Mapping[str, Any]) -> dict[str, Any]:
    baseline_regions = baseline["regions"]
    scenario_regions = scenario["regions"]
    baseline_by_id = {region["id"]: _identity_region(region) for region in baseline_regions}
    scenario_by_id = {region["id"]: _identity_region(region) for region in scenario_regions}
    differences = sorted(
        region_id
        for region_id in set(baseline_by_id) | set(scenario_by_id)
        if baseline_by_id.get(region_id) != scenario_by_id.get(region_id)
    )
    result: dict[str, Any] = {
        "scenario_id": scenario["id"],
        "baseline_scenario_id": baseline["id"],
        "comparison_direction": "baseline_minus_scenario",
        "identity_status": "identical_static_region_definitions" if not differences else "incompatible_region_definitions",
        "different_or_unmatched_region_ids": differences,
        "region_deltas": None,
    }
    if differences:
        result["identity_note"] = "No numeric delta is emitted when initial pools, regional parameters, static genotype/coverage, or region IDs differ."
        return result
    deltas: dict[str, Any] = {}
    for region_id in sorted(baseline_by_id):
        reference = baseline["regional_summaries"][region_id]
        current = scenario["regional_summaries"][region_id]
        metric_deltas: dict[str, Any] = {}
        for metric in ("signaling", "old_pigment_pool_index", "new_pigment_pool_index", "pool_index_sum"):
            metric_deltas[metric] = {
                key: reference[metric][key] - current[metric][key]
                for key in (
                    "final_value",
                    "min_value",
                    "max_value",
                    "integrated_auc",
                    "time_averaged_value",
                    "raw_final_minus_initial",
                )
            }
        metric_deltas["final_old_fraction"] = (
            None
            if reference["final_old_fraction"] is None or current["final_old_fraction"] is None
            else reference["final_old_fraction"] - current["final_old_fraction"]
        )
        metric_deltas["integrated_uv_input_auc_baseline_minus_scenario"] = _finite_uv_delta(
            reference["uv_input"]["integrated_uv_input_auc"], current["uv_input"]["integrated_uv_input_auc"]
        )
        deltas[region_id] = metric_deltas
    result["region_deltas"] = deltas
    return result


def _base_gate(entry: Mapping[str, Any], name: str, synthetic_root: bool) -> tuple[dict[str, Any], list[str]]:
    reasons: list[str] = []
    provenance = entry["provenance"]
    status = entry["status"]
    if synthetic_root:
        reasons.append("Scenario provenance is synthetic; model output cannot pass an empirical evidence gate.")
    if provenance["record_kind"] != "measured":
        reasons.append(f"{name} provenance is synthetic, not an independent measured record.")
    if status == "not_assessed":
        reasons.append(f"{name} is not_assessed; missing evidence is not a pass.")
    elif status == "insufficient":
        reasons.append(f"{name} is declared insufficient; weak evidence is not a pass.")
    if status in ("not_assessed", "insufficient"):
        evidence_status = status
    elif synthetic_root or provenance["record_kind"] == "synthetic":
        evidence_status = "synthetic_only"
    else:
        evidence_status = "insufficient"
    return {
        "evidence_status": evidence_status,
        "source_provenance": provenance,
        "gate_passed_for_research_evidence": False,
        "blocking_reasons": reasons,
    }, reasons


def _finish_gate(gate: dict[str, Any], reasons: list[str]) -> dict[str, Any]:
    gate["gate_passed_for_research_evidence"] = not reasons
    if not reasons:
        gate["evidence_status"] = "measured_complete_for_research_evidence"
    return gate


def _positive(value: Any) -> bool:
    return value is not None and value > 0


def _nonnegative_count(value: Any) -> bool:
    return value is not None and value >= 0


def _evidence_gates(ledger: Mapping[str, Any], synthetic_root: bool) -> dict[str, Any]:
    gates: dict[str, Any] = {}
    coverage = ledger["editing_spatial_coverage"]
    gate, reasons = _base_gate(coverage, "editing and spatial coverage evidence", synthetic_root)
    if sorted(coverage["covered_region_ids"]) != ledger["required_region_ids_for_coverage"]:
        reasons.append("Editing/spatial evidence does not cover every declared region exactly.")
    if sorted(coverage["covered_locus_ids"]) != ledger["required_locus_ids_for_coverage"]:
        reasons.append("Editing evidence does not cover every declared locus exactly.")
    for field, message in (
        ("direct_cell_fraction_measurement_complete", "Direct region/locus cell-fraction measurement is incomplete."),
        ("spatial_area_cell_coverage_complete", "Spatial area/cell coverage measurement is incomplete."),
        ("bulk_to_cell_conversion_validated", "Bulk allele fractions have no validated conversion to direct cell fractions."),
    ):
        if not coverage[field]:
            reasons.append(message)
    if coverage["matched_comparator_status"] != "declared_matched":
        reasons.append("Editing/spatial evidence lacks a declared matched comparator.")
    gates["editing_spatial_coverage_evidence"] = _finish_gate(gate, reasons)

    exposure = ledger["exposure_phenotype_measurement"]
    gate, reasons = _base_gate(exposure, "exposure and phenotype measurement evidence", synthetic_root)
    if sorted(exposure["covered_region_ids"]) != ledger["required_region_ids_for_coverage"]:
        reasons.append("Exposure/phenotype evidence does not cover every declared region exactly.")
    for field, message in (
        ("wavelength_resolved_uv_dose_schedule_area_duration_complete", "Wavelength-resolved UV dose, schedule, area, and duration are incomplete."),
        ("signaling_measurement_complete", "Direct signaling measurement is incomplete."),
        ("old_new_pigment_measurement_complete", "Separate old/new pigment measurement is incomplete."),
        ("appearance_measurement_complete", "Independent appearance measurement is incomplete."),
    ):
        if not exposure[field]:
            reasons.append(message)
    if exposure["matched_comparator_status"] != "declared_matched":
        reasons.append("Exposure/phenotype evidence lacks a declared matched comparator.")
    if not _positive(exposure["follow_up_duration_time_units"]):
        reasons.append("Exposure/phenotype evidence lacks positive follow-up.")
    if not _positive(exposure["initial_denominator"]) or not _positive(exposure["final_denominator"]):
        reasons.append("Exposure/phenotype evidence lacks positive initial and final denominators.")
    gates["exposure_phenotype_measurement_evidence"] = _finish_gate(gate, reasons)

    oncogenic = ledger["oncogenic_outcomes"]
    gate, reasons = _base_gate(oncogenic, "oncogenic outcome evidence", synthetic_root)
    if oncogenic["unit_kind"] != "animals":
        reasons.append("Complete oncogenic outcome evidence requires animals with full cohort accounting, not cell-only or unassessed evidence.")
    if oncogenic["independent_biological_unit_count"] is None or oncogenic["independent_biological_unit_count"] < 2:
        reasons.append("Oncogenic evidence lacks at least two independent biological units.")
    if not _positive(oncogenic["uv_exposure_duration_time_units"]):
        reasons.append("Oncogenic evidence lacks a positive UV exposure duration.")
    if not _positive(oncogenic["follow_up_duration_time_units"]):
        reasons.append("Oncogenic evidence lacks positive outcome follow-up.")
    if not oncogenic["wavelength_resolved_uv_dose_schedule_area_duration_complete"]:
        reasons.append("Oncogenic evidence lacks wavelength-resolved UV dose, schedule, exposed area, and duration accounting.")
    if not oncogenic["blinded_site_specific_pathology"]:
        reasons.append("Oncogenic evidence lacks blinded site-specific pathology.")
    if not _positive(oncogenic["initial_denominator"]) or not _positive(oncogenic["final_denominator"]):
        reasons.append("Oncogenic evidence lacks positive initial and final assessed denominators.")
    for period in ("initial", "final"):
        count = oncogenic[f"{period}_positive_count"]
        denominator = oncogenic[f"{period}_denominator"]
        if not _nonnegative_count(count) or not _positive(denominator) or count > denominator:
            reasons.append(f"Oncogenic {period} positive count is null or exceeds its denominator.")
    accounting = oncogenic["animal_accounting"]
    if any(value is None for value in accounting.values()):
        reasons.append("Animal enrolled, dosed, surviving, early-death, necropsied, and excluded accounting is incomplete.")
    else:
        if accounting["enrolled"] <= 0 or accounting["dosed"] <= 0 or accounting["necropsied"] <= 0:
            reasons.append("Animal enrolled, dosed, and necropsied counts must be positive.")
        if accounting["dosed"] > accounting["enrolled"]:
            reasons.append("Dosed animals exceed enrolled animals.")
        if accounting["enrolled"] != accounting["surviving"] + accounting["early_deaths"] + accounting["excluded"]:
            reasons.append("Animal accounting does not reconcile enrolled with surviving plus early deaths plus excluded.")
        if accounting["necropsied"] > accounting["surviving"] + accounting["early_deaths"]:
            reasons.append("Necropsied animals exceed surviving plus early-death animals.")
        if oncogenic["initial_denominator"] != accounting["dosed"]:
            reasons.append("Initial oncogenic denominator must equal dosed animals.")
        if oncogenic["final_denominator"] != accounting["necropsied"]:
            reasons.append("Final oncogenic denominator must equal necropsied animals.")
    if oncogenic["matched_control_status"] != "declared_matched":
        reasons.append("Oncogenic evidence lacks declared matched controls.")
    gates["oncogenic_outcome_evidence"] = _finish_gate(gate, reasons)
    return gates


def _claim_gates() -> dict[str, Any]:
    return {
        name: {
            "status": "not_established_by_this_simulator",
            "claim_supported": False,
            "blocking_reasons": [reason],
        }
        for name, reason in CLAIM_SPECIFICATIONS.items()
    }


def simulate_pigmentation_dynamics(
    scenarios: Sequence[Any],
    *,
    horizon_time_units: Any,
    step_time_units: Any,
    time_unit: Any,
    uv_input_unit: Any,
    provenance: Any,
    evidence_ledger: Any,
) -> dict[str, Any]:
    """Run exact regional signaling/old/new-pool constant-segment arithmetic."""
    horizon, step, step_count = _validate_time(horizon_time_units, step_time_units)
    validated_time_unit = _text(time_unit, "time_unit", maximum=100)
    validated_uv_unit = _text(uv_input_unit, "uv_input_unit", maximum=100)
    validated_provenance = _provenance(provenance, "provenance")
    validated = _validate_scenarios(
        _sequence(scenarios, "scenarios"), horizon=horizon, step=step, step_count=step_count
    )
    ledger = _validate_evidence_ledger(evidence_ledger, validated)
    budget = _output_budget(validated, step_count)
    scenario_reports: list[dict[str, Any]] = []
    for scenario in validated:
        regional_samples: dict[str, list[dict[str, Any]]] = {}
        regional_summaries: dict[str, Any] = {}
        withdrawal_records: list[dict[str, Any]] = []
        for region in scenario["regions"]:
            region_id = region["id"]
            values = {
                "signaling": region["initial_signaling"],
                "old_pigment_pool_index": region["initial_old_pigment_pool_index"],
                "new_pigment_pool_index": region["initial_new_pigment_pool_index"],
            }
            metrics = ("signaling", "old_pigment_pool_index", "new_pigment_pool_index", "uv_input")
            totals = {metric: 0.0 for metric in metrics}
            compensations = {metric: 0.0 for metric in metrics}
            areas = {metric: 0.0 for metric in metrics}
            samples = [
                _sample_region(
                    values,
                    areas,
                    _active_ids(region["uv_windows"], 0, step_count),
                    _active_ids(region["signaling_intervention_windows"], 0, step_count),
                )
            ]
            for step_index in range(step_count):
                active_uv = _active_windows(region["uv_windows"], step_index)
                active_interventions = _active_windows(region["signaling_intervention_windows"], step_index)
                next_signaling, signaling_area = _advance_signaling(
                    region, active_uv, active_interventions, values["signaling"], step, step_index
                )
                mean_signaling = min(1.0, max(0.0, signaling_area / step))
                next_old, old_area = _advance_old(
                    values["old_pigment_pool_index"], region["clearance_old_per_time_unit"], step
                )
                next_new, new_area = _advance_new(
                    values["new_pigment_pool_index"],
                    region["new_production_rate_per_time_unit"],
                    region["clearance_new_per_time_unit"],
                    mean_signaling,
                    step,
                )
                uv_area = _uv_area(active_uv, step, region_id, step_index)
                interval_areas = {
                    "signaling": signaling_area,
                    "old_pigment_pool_index": old_area,
                    "new_pigment_pool_index": new_area,
                    "uv_input": uv_area,
                }
                for metric, interval_area in interval_areas.items():
                    totals[metric], compensations[metric] = _compensated_add(
                        totals[metric], compensations[metric], interval_area
                    )
                values = {
                    "signaling": next_signaling,
                    "old_pigment_pool_index": next_old,
                    "new_pigment_pool_index": next_new,
                }
                next_step = step_index + 1
                elapsed = horizon if next_step == step_count else next_step * step
                for metric in ("signaling", "old_pigment_pool_index", "new_pigment_pool_index"):
                    areas[metric] = min(elapsed, max(0.0, totals[metric] + compensations[metric]))
                areas["uv_input"] = totals["uv_input"] + compensations["uv_input"]
                if not math.isfinite(areas["uv_input"]):
                    raise ValueError(f"non-finite cumulative UV input AUC for region {region_id}")
                samples.append(
                    _sample_region(
                        values,
                        areas,
                        _active_ids(region["uv_windows"], step_index + 1, step_count),
                        _active_ids(region["signaling_intervention_windows"], step_index + 1, step_count),
                    )
                )
            regional_samples[region_id] = samples
            regional_summaries[region_id] = _region_summary(samples, horizon)
            for kind, windows in (
                ("uv", region["uv_windows"]),
                ("signaling_intervention", region["signaling_intervention_windows"]),
            ):
                withdrawal_records.extend(
                    _post_withdrawal_record(region_id, kind, window, samples, horizon) for window in windows
                )

        sample_times = [index * step for index in range(step_count)] + [horizon]
        spread_samples = [
            {region_id: regional_samples[region_id][index] for region_id in regional_samples}
            for index in range(step_count + 1)
        ]
        public_regions = [_public_region(region) for region in scenario["regions"]]
        scenario_report = {
            "id": scenario["id"],
            "description": scenario["description"],
            "regions": public_regions,
            "sample_times_time_units": sample_times,
            "regional_trajectories": {
                region_id: [
                    {"time_time_units": sample_times[index], **sample}
                    for index, sample in enumerate(samples)
                ]
                for region_id, samples in regional_samples.items()
            },
            "regional_summaries": regional_summaries,
            "final_regional_states": {
                region_id: _state_values(samples[-1]) for region_id, samples in regional_samples.items()
            },
            "regional_spread": _regional_spread(spread_samples),
            "coverage_summary": _coverage_summary(scenario["regions"]),
            "post_withdrawal_records": withdrawal_records,
        }
        scenario_reports.append(scenario_report)

    comparisons = [
        _comparison(scenario, scenario_reports[0]) for scenario in scenario_reports[1:]
    ]
    synthetic_root = validated_provenance["record_kind"] == "synthetic"
    return {
        "schema_id": SCHEMA_ID,
        "in_silico_only": True,
        "research_only": True,
        "model_kind": "regional_normalized_skin_pigmentation_state_dynamics_with_static_edit_metadata",
        "inputs": {
            "time_unit": validated_time_unit,
            "horizon_time_units": horizon,
            "step_time_units": step,
            "step_count": step_count,
            "uv_input_unit": validated_uv_unit,
            "provenance": validated_provenance,
        },
        "state_units": {
            "signaling": "normalized_index_[0,1]",
            "old_pigment_pool_index": "normalized_old_pool_index_[0,1]_not_concentration_or_appearance",
            "new_pigment_pool_index": "normalized_new_pool_index_[0,1]_not_concentration_or_appearance",
            "pool_index_sum": "arithmetic_index_sum_[0,2]_not_fraction_or_shade",
            "old_fraction": "old_pool_index_divided_by_old_plus_new_null_when_denominator_zero",
            "pigment_subtype_model": "not_modeled_eumelanin_and_pheomelanin_are_not_validated_pool_labels",
        },
        "new_production_coupling": "For each aligned interval, S_bar = exact_signaling_AUC / interval_duration; dN/dt = production*S_bar*(1-N) - clearance_new*N with S_bar held constant on that interval.",
        "static_genotype_semantics": "Static direct cell fractions and separate bulk allele fractions have no automatic signaling or pigment edge; independent hypothetical intervention parameters are required for any response.",
        "sequence_edit_expression_melanogenesis_appearance_coupling": "unassessed_without_separate_measured_evidence",
        "output_budget": budget,
        "scenarios": scenario_reports,
        "scenario_comparisons": comparisons,
        "comparison_basis": "Only equivalent validated static region definitions receive numeric baseline-minus-scenario deltas; altered initial states, regional parameters, static genotype/coverage, or region IDs yield incompatible_region_definitions and null deltas. UV and intervention windows may differ by design.",
        "evidence_ledger": ledger,
        "evidence_gates": _evidence_gates(ledger, synthetic_root),
        "biological_and_clinical_claim_gates": _claim_gates(),
        "readiness": {
            "shade_or_fading_calibrated": False,
            "spf_or_photoprotection_established": False,
            "uv_dna_damage_or_mutation_established": False,
            "oncogenic_safety_established": False,
            "human_cosmetic_efficacy_established": False,
            "clinical_ready": False,
            "genotype_to_signaling_coupling_established": False,
            "spatial_uniformity_established": False,
            "post_withdrawal_cosmetic_durability_established": False,
        },
        "computed_cancer_risk_multiplier": None,
        "limitations": list(LIMITATIONS),
    }


def simulate_pigmentation_dynamics_input(document: Mapping[str, Any]) -> dict[str, Any]:
    """Validate one schemaed scenario document and run the regional simulator."""
    document = _mapping(document, "pigmentation-dynamics input")
    _keys(
        document,
        required={
            "schema_id",
            "time_unit",
            "horizon_time_units",
            "step_time_units",
            "uv_input_unit",
            "provenance",
            "scenarios",
            "evidence_ledger",
        },
        name="pigmentation-dynamics input",
    )
    if document["schema_id"] != INPUT_SCHEMA_ID:
        raise ValueError(f"schema_id must be {INPUT_SCHEMA_ID}")
    return simulate_pigmentation_dynamics(
        document["scenarios"],
        horizon_time_units=document["horizon_time_units"],
        step_time_units=document["step_time_units"],
        time_unit=document["time_unit"],
        uv_input_unit=document["uv_input_unit"],
        provenance=document["provenance"],
        evidence_ledger=document["evidence_ledger"],
    )


def encode_pigmentation_dynamics(report: Mapping[str, Any]) -> bytes:
    """Encode deterministic strict-finite JSON with an actual output-byte cap."""
    encoded = (json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")
    if len(encoded) > MAX_OUTPUT_BYTES:
        raise ValueError(f"pigmentation-dynamics report exceeds {MAX_OUTPUT_BYTES} bytes")
    return encoded
