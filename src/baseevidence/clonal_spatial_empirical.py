"""Deterministic, research-only intake of declared clonal/spatial empirical evidence.

This module performs accounting and evidence-completeness checks on explicit
independent-unit records. It never runs a simulator, converts native assay
values to cells, treats timepoints as independent units, or promotes synthetic
or inferred output to measured biological or clinical evidence.
"""

from __future__ import annotations

import copy
import json
import math
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from . import _empirical_core, _strict_json

SCHEMA_ID = "baseevidence-clonal-spatial-empirical/1"
INPUT_SCHEMA_ID = "baseevidence-clonal-spatial-empirical-input/1"
ANALYSIS_KIND = "offline_deterministic_independent_unit_empirical_evidence_accounting"  # SECRETS-GUARD-IGNORE: public analysis vocabulary

CLONE_CELL_DOMAIN = "clonal_spatial_empirical.clone_cell_counts"  # SECRETS-GUARD-IGNORE: schema vocabulary, not a credential
REGIONAL_SAMPLING_DOMAIN = "clonal_spatial_empirical.regional_sampling"  # SECRETS-GUARD-IGNORE: schema vocabulary
ONCOGENIC_DOMAIN = "clonal_spatial_empirical.oncogenic_outcomes"  # SECRETS-GUARD-IGNORE: schema vocabulary
FUNCTION_DOMAIN = "clonal_spatial_empirical.tissue_function"  # SECRETS-GUARD-IGNORE: schema vocabulary
DURABILITY_DOMAIN = "clonal_spatial_empirical.post_withdrawal_durability"  # SECRETS-GUARD-IGNORE: schema vocabulary
EMPIRICAL_DOMAINS = (
    CLONE_CELL_DOMAIN,
    REGIONAL_SAMPLING_DOMAIN,
    ONCOGENIC_DOMAIN,
    FUNCTION_DOMAIN,
    DURABILITY_DOMAIN,
)

MAX_INPUT_BYTES = 32_000_000
MAX_OUTPUT_BYTES = 64_000_000
MAX_JSON_NESTING = 128
MAX_REGIONS = 64
MAX_CLONES = 256
MAX_ASSAYS = 256
MAX_UNITS = 256
MAX_TIMEPOINTS_PER_UNIT = 128
MAX_TOTAL_OBSERVATIONS = 4096
MAX_ANIMAL_UNITS = 4096
MAX_FUNCTION_UNITS = 4096
MAX_DURABILITY_MEASUREMENTS_PER_UNIT = 128
MAX_TOTAL_DURABILITY_MEASUREMENTS = 8192
MAX_OTHER_MEASUREMENTS = 4096
MAX_CELL_COUNT = 1_000_000_000_000_000
MAX_GAPS_RETAINED = 512
MAX_BLOCKING_REASONS = 20_000
MAX_BLOCKING_REASON_BYTES = 4_000_000

READINESS_KEYS = frozenset({
    "true_spatial_extent_established",
    "oncogenic_safety_established",
    "tissue_function_restoration_established",
    "durable_tissue_function_established",
    "clinical_safety_established",
    "clinical_efficacy_established",
    "clinical_ready",
})

NONCLAIMS = {
    "sample_lod_bound_not_population_prevalence": "A regional or unit sample non-detection upper bound is cell bookkeeping for the declared sample only; it is not population prevalence, a probability, or a confidence interval.",
    "non_detection_not_absence_or_spatial_extent": "Non-detection is not absence and never establishes population absence or true spatial extent, including when a computed sample bound is zero.",
    "native_values_not_converted_to_cells": "Native assay values and units are retained as text and are never converted into clone-cell counts.",
    "timepoints_not_independent_units": "Repeated timepoints remain observations within their declared independent unit and never increase independent-unit n.",
    "simulator_not_measured_sensitivity": "Simulator output remains synthetic model inference and cannot establish measured sensitivity, surveillance, or empirical completeness.",
    "derived_or_inferred_not_direct_measurement": "Derived measurements and model inference are not direct independent-unit clone-cell measurements.",
    "research_completeness_not_biological_or_clinical_claim": "Measured-looking research completeness is declared, unverified evidence accounting only; it establishes no biological or clinical claim.",
    "cohort_completeness_not_oncogenic_safety": "Complete cohort and pathology accounting does not establish oncogenic safety.",
    "function_and_durability_not_restoration": "Functional endpoint and post-withdrawal accounting do not themselves establish tissue restoration or durable rejuvenation.",
    "no_clinical_safety_efficacy_or_readiness": "No clinical safety, clinical efficacy, clinical readiness, intervention, or human use is established or authorized.",
    "declared_scope_unverified": "Dataset, scope, source, comparator, provenance, and measured-looking declarations are not authenticated by this tool.",
}

LIMITATIONS = (
    "Deterministic standard-library evidence intake and accounting only; no simulator, calibrator, statistical estimator, or biological model is run.",
    "Independent-unit IDs, measured provenance, source locators, comparators, pathology blinding, and scope labels are declarations and remain unverified.",
    "Unknown values remain null; missing regions, clones, assays, measurements, and outcomes remain gaps and are never converted to zero.",
    "Regional and unit non-detection bounds are sample cell bookkeeping only, not prevalence, probability, confidence intervals, spatial extent, or absence.",
    "Other native measurements are retained alongside, but outside, clone-cell partitions and are never unit-converted into cells.",
    "Synthetic, simulator, derived, and model-inference records cannot satisfy measured direct empirical gates.",
    "Repeated observations do not increase independent-unit sample size; no pooled population prevalence is estimated or established.",
    "Research-completeness gates describe declared evidence completeness only and do not establish spatial extent, oncogenic safety, functional restoration, durability, clinical safety, clinical efficacy, or readiness.",
)


def _mapping(value: Any, name: str) -> Mapping[str, Any]:
    return _empirical_core.require_mapping(value, name)


def _sequence(value: Any, name: str) -> Sequence[Any]:
    return _empirical_core.require_sequence(value, name)


def _keys(value: Mapping[str, Any], *, required: set[str], name: str, optional: set[str] = frozenset()) -> None:
    _empirical_core.require_keys(value, required=required, optional=optional, name=name)


def _text(value: Any, name: str, *, maximum: int = 200) -> str:
    return _empirical_core.require_text(value, name, maximum=maximum)


def _boolean(value: Any, name: str) -> bool:
    return _empirical_core.require_boolean(value, name)


def _nullable_boolean(value: Any, name: str) -> bool | None:
    return _empirical_core.require_nullable_boolean(value, name)


def _count(value: Any, name: str, *, nullable: bool = False, positive: bool = False) -> int | None:
    if nullable and value is None:
        return None
    minimum = 1 if positive else 0
    if type(value) is not int or not minimum <= value <= MAX_CELL_COUNT:
        qualifier = "null or " if nullable else ""
        raise ValueError(f"{name} must be {qualifier}an integer from {minimum} to {MAX_CELL_COUNT}")
    return value


def _duration(value: Any, name: str) -> float | None:
    if value is None:
        return None
    if type(value) not in (int, float):
        raise ValueError(f"{name} must be null or a finite nonnegative number")
    try:
        number = float(value)
    except (OverflowError, ValueError) as error:
        raise ValueError(f"{name} must be null or a finite nonnegative number") from error
    if not math.isfinite(number) or number < 0.0:
        raise ValueError(f"{name} must be null or a finite nonnegative number")
    return number


def _provenance(value: Any, name: str) -> dict[str, Any]:
    provenance = _mapping(value, name)
    _keys(provenance, required={"record_kind", "source_description", "source_locator", "time_unit"}, name=name)
    if provenance["record_kind"] not in ("measured", "synthetic"):
        raise ValueError(f"{name}.record_kind must be measured or synthetic")
    return {
        "record_kind": provenance["record_kind"],
        "source_description": _text(provenance["source_description"], f"{name}.source_description", maximum=4000),
        "source_locator": _text(provenance["source_locator"], f"{name}.source_locator", maximum=4000),
        "time_unit": _text(provenance["time_unit"], f"{name}.time_unit", maximum=100),
    }


def _status(value: Any, name: str) -> str:
    if value not in ("not_assessed", "insufficient", "sufficient_for_research_evidence"):
        raise ValueError(f"{name} must be not_assessed, insufficient, or sufficient_for_research_evidence")
    return value


def _comparator(value: Any, name: str) -> str:
    if value not in ("not_assessed", "declared_matched"):
        raise ValueError(f"{name} must be not_assessed or declared_matched")
    return value


def _json_exact_equal(left: Any, right: Any) -> bool:
    return _strict_json.json_exact_equal(left, right, max_nesting=MAX_JSON_NESTING)


def load_clonal_spatial_empirical_input(path: str | Path) -> dict[str, Any]:
    """Read bounded strict UTF-8 JSON with depth, duplicate-key and finite-number checks."""
    raw = _strict_json.read_regular_bounded(path, MAX_INPUT_BYTES, "clonal/spatial empirical input")
    document = _strict_json.loads_strict_json(
        raw,
        "clonal/spatial empirical input",
        max_nesting=MAX_JSON_NESTING,
        parse_mode="float",
    )
    if not isinstance(document, dict):
        raise ValueError("clonal/spatial empirical input must be a JSON object")
    return document


def _validate_assays(value: Any, time_unit: str) -> list[dict[str, Any]]:
    raw_assays = _sequence(value, "assays")
    if not 1 <= len(raw_assays) <= MAX_ASSAYS:
        raise ValueError(f"assays must contain 1..{MAX_ASSAYS} entries")
    assays = []
    seen: set[str] = set()
    for index, raw in enumerate(raw_assays):
        name = f"assays[{index}]"
        assay = _mapping(raw, name)
        _keys(
            assay,
            required={"assay_id", "kind", "provenance", "measurement_kind", "source_kind", "lod_status", "lod_clone_cells", "native_lod_text", "limitations"},
            name=name,
        )
        assay_id = _text(assay["assay_id"], f"{name}.assay_id")
        if assay_id in seen:
            raise ValueError(f"duplicate assay_id: {assay_id}")
        seen.add(assay_id)
        if assay["kind"] not in ("clone_cell_counts", "regional_sampling", "other"):
            raise ValueError(f"{name}.kind is unsupported")
        provenance = _provenance(assay["provenance"], f"{name}.provenance")
        if provenance["time_unit"] != time_unit:
            raise ValueError(f"{name}.provenance.time_unit must match dataset time_unit")
        if assay["measurement_kind"] not in ("direct_measurement", "derived_measurement", "model_inference"):
            raise ValueError(f"{name}.measurement_kind is unsupported")
        if assay["source_kind"] not in ("direct_empirical", "derived_empirical", "simulator", "other_inference", "not_assessed"):
            raise ValueError(f"{name}.source_kind is unsupported")
        if assay["source_kind"] == "simulator" and (
            provenance["record_kind"] != "synthetic" or assay["measurement_kind"] != "model_inference"
        ):
            raise ValueError(f"{name} simulator output must be synthetic model_inference")
        if assay["lod_status"] not in ("declared", "not_assessed", "not_applicable"):
            raise ValueError(f"{name}.lod_status is unsupported")
        lod = assay["lod_clone_cells"]
        if assay["lod_status"] == "declared":
            lod = _count(lod, f"{name}.lod_clone_cells", positive=True)
        elif lod is not None:
            raise ValueError(f"{name}.lod_clone_cells must be null unless lod_status is declared")
        assays.append({
            "assay_id": assay_id,
            "kind": assay["kind"],
            "provenance": provenance,
            "measurement_kind": assay["measurement_kind"],
            "source_kind": assay["source_kind"],
            "lod_status": assay["lod_status"],
            "lod_clone_cells": lod,
            "native_lod_text": _text(assay["native_lod_text"], f"{name}.native_lod_text", maximum=1000),
            "limitations": _text(assay["limitations"], f"{name}.limitations", maximum=4000),
        })
    return sorted(assays, key=lambda item: item["assay_id"])


def _direct_empirical(assay: Mapping[str, Any]) -> bool:
    return (
        assay["provenance"]["record_kind"] == "measured"
        and assay["measurement_kind"] == "direct_measurement"
        and assay["source_kind"] == "direct_empirical"
    )


def _occurrence_status(assay: Mapping[str, Any], raw_status: str, count: int | None) -> str:
    if raw_status in ("not_assessed", "unevaluable"):
        return raw_status
    if count is None:
        return "insufficient"
    if assay["provenance"]["record_kind"] == "synthetic":
        return "synthetic_declared"
    if not _direct_empirical(assay):
        return "inferred_only"
    return "measured_declared"


def _validate_clonal(value: Any, assays_by_id: Mapping[str, Mapping[str, Any]], required_regions: set[str], clone_ids: set[str]) -> dict[str, Any]:
    ledger = _mapping(value, "evidence_ledger.clonal_spatial")
    _keys(ledger, required={"status", "provenance", "independent_units", "limitations"}, name="evidence_ledger.clonal_spatial")
    raw_units = _sequence(ledger["independent_units"], "evidence_ledger.clonal_spatial.independent_units")
    if len(raw_units) > MAX_UNITS:
        raise ValueError(f"clonal independent_units exceeds {MAX_UNITS}")
    units = []
    unit_ids: set[str] = set()
    measurement_ids: set[str] = set()
    total_observations = 0
    for unit_index, raw_unit in enumerate(raw_units):
        unit_name = f"clonal_spatial.independent_units[{unit_index}]"
        unit = _mapping(raw_unit, unit_name)
        _keys(unit, required={"unit_id", "observations"}, name=unit_name)
        unit_id = _text(unit["unit_id"], f"{unit_name}.unit_id")
        if unit_id in unit_ids:
            raise ValueError(f"duplicate independent unit_id: {unit_id}")
        unit_ids.add(unit_id)
        raw_observations = _sequence(unit["observations"], f"{unit_name}.observations")
        if not raw_observations or len(raw_observations) > MAX_TIMEPOINTS_PER_UNIT:
            raise ValueError(f"{unit_name}.observations must contain 1..{MAX_TIMEPOINTS_PER_UNIT} entries")
        total_observations += len(raw_observations)
        if total_observations > MAX_TOTAL_OBSERVATIONS:
            raise ValueError(f"clonal observations exceed {MAX_TOTAL_OBSERVATIONS}")
        observations = []
        times: set[float] = set()
        for observation_index, raw_observation in enumerate(raw_observations):
            observation_name = f"{unit_name}.observations[{observation_index}]"
            observation = _mapping(raw_observation, observation_name)
            _keys(
                observation,
                required={"time", "total_sampled_cells", "unresolved_cells", "resolved_other_cells", "regions"},
                name=observation_name,
            )
            time = _duration(observation["time"], f"{observation_name}.time")
            if time is None or time in times:
                raise ValueError(f"{unit_name} observation times must be nonnull and unique within the unit")
            times.add(time)
            unit_totals = {
                field: _count(observation[field], f"{observation_name}.{field}", nullable=True)
                for field in ("total_sampled_cells", "unresolved_cells", "resolved_other_cells")
            }
            raw_regions = _sequence(observation["regions"], f"{observation_name}.regions")
            if len(raw_regions) > MAX_REGIONS:
                raise ValueError(f"{observation_name}.regions exceeds {MAX_REGIONS}")
            regions = []
            region_ids: set[str] = set()
            for region_index, raw_region in enumerate(raw_regions):
                region_name = f"{observation_name}.regions[{region_index}]"
                region = _mapping(raw_region, region_name)
                _keys(
                    region,
                    required={"region_id", "total_sampled_cells", "unresolved_cells", "resolved_other_cells", "clone_cell_counts"},
                    optional={"other_measurements"},
                    name=region_name,
                )
                region_id = _text(region["region_id"], f"{region_name}.region_id")
                if region_id not in required_regions:
                    raise ValueError(f"{region_name}.region_id is not declared in required_region_ids: {region_id}")
                if region_id in region_ids:
                    raise ValueError(f"duplicate region_id within observation: {region_id}")
                region_ids.add(region_id)
                totals = {
                    field: _count(region[field], f"{region_name}.{field}", nullable=True)
                    for field in ("total_sampled_cells", "unresolved_cells", "resolved_other_cells")
                }
                raw_counts = _sequence(region["clone_cell_counts"], f"{region_name}.clone_cell_counts")
                if len(raw_counts) > MAX_CLONES:
                    raise ValueError(f"{region_name}.clone_cell_counts exceeds {MAX_CLONES}")
                counts = []
                seen_clones: set[str] = set()
                for count_index, raw_count in enumerate(raw_counts):
                    count_name = f"{region_name}.clone_cell_counts[{count_index}]"
                    count_record = _mapping(raw_count, count_name)
                    _keys(count_record, required={"clone_id", "assay_id", "status", "count"}, name=count_name)
                    clone_id = _text(count_record["clone_id"], f"{count_name}.clone_id")
                    if clone_id not in clone_ids or clone_id in seen_clones:
                        raise ValueError(f"{count_name} clone_id must be declared and unique within the region")
                    seen_clones.add(clone_id)
                    assay_id = _text(count_record["assay_id"], f"{count_name}.assay_id")
                    if assay_id not in assays_by_id or assays_by_id[assay_id]["kind"] != "clone_cell_counts":
                        raise ValueError(f"{count_name}.assay_id must reference a declared clone_cell_counts assay")
                    if count_record["status"] not in ("not_assessed", "unevaluable", "measured"):
                        raise ValueError(f"{count_name}.status must be not_assessed, unevaluable, or measured")
                    count = _count(count_record["count"], f"{count_name}.count", nullable=True)
                    if count_record["status"] != "measured" and count is not None:
                        raise ValueError(f"{count_name}.count must be null unless status is measured")
                    counts.append({"clone_id": clone_id, "assay_id": assay_id, "status": count_record["status"], "count": count})
                counts.sort(key=lambda item: item["clone_id"])
                other = []
                raw_other_measurements = _sequence(region.get("other_measurements", []), f"{region_name}.other_measurements")
                for measurement_index, raw_measurement in enumerate(raw_other_measurements):
                    measurement_name = f"{region_name}.other_measurements[{measurement_index}]"
                    measurement = _mapping(raw_measurement, measurement_name)
                    _keys(
                        measurement,
                        required={"measurement_id", "assay_id", "native_value_text", "native_unit", "limitations"},
                        name=measurement_name,
                    )
                    measurement_id = _text(measurement["measurement_id"], f"{measurement_name}.measurement_id")
                    if measurement_id in measurement_ids:
                        raise ValueError(f"duplicate other measurement_id: {measurement_id}")
                    measurement_ids.add(measurement_id)
                    assay_id = _text(measurement["assay_id"], f"{measurement_name}.assay_id")
                    if assay_id not in assays_by_id:
                        raise ValueError(f"{measurement_name}.assay_id is not declared")
                    other.append({
                        "measurement_id": measurement_id,
                        "assay_id": assay_id,
                        "native_value_text": _text(measurement["native_value_text"], f"{measurement_name}.native_value_text", maximum=1000),
                        "native_unit": _text(measurement["native_unit"], f"{measurement_name}.native_unit", maximum=100),
                        "limitations": _text(measurement["limitations"], f"{measurement_name}.limitations", maximum=4000),
                    })
                if len(measurement_ids) > MAX_OTHER_MEASUREMENTS:
                    raise ValueError(f"other_measurements exceeds {MAX_OTHER_MEASUREMENTS}")
                other.sort(key=lambda item: item["measurement_id"])
                if (
                    all(value is not None for value in totals.values())
                    and seen_clones == clone_ids
                    and all(item["status"] == "measured" and item["count"] is not None for item in counts)
                ):
                    partition = sum(item["count"] for item in counts) + totals["resolved_other_cells"] + totals["unresolved_cells"]
                    if partition != totals["total_sampled_cells"]:
                        raise ValueError(f"{region_name} clone-cell partition does not conserve total_sampled_cells")
                regions.append({"region_id": region_id, **totals, "clone_cell_counts": counts, "other_measurements": other})
            regions.sort(key=lambda item: item["region_id"])
            if region_ids == required_regions:
                for field in ("total_sampled_cells", "unresolved_cells", "resolved_other_cells"):
                    regional_values = [region[field] for region in regions]
                    if unit_totals[field] is not None and all(value is not None for value in regional_values):
                        if sum(regional_values) != unit_totals[field]:
                            raise ValueError(f"{observation_name} regional {field} does not sum to the unit observation total")
            observations.append({"time": time, **unit_totals, "regions": regions})
        observations.sort(key=lambda item: item["time"])
        units.append({"unit_id": unit_id, "observations": observations})
    units.sort(key=lambda item: item["unit_id"])
    return {
        "status": _status(ledger["status"], "evidence_ledger.clonal_spatial.status"),
        "provenance": _provenance(ledger["provenance"], "evidence_ledger.clonal_spatial.provenance"),
        "independent_units": units,
        "limitations": _text(ledger["limitations"], "evidence_ledger.clonal_spatial.limitations", maximum=4000),
    }


def _bound_for_count(region: Mapping[str, Any], count_record: Mapping[str, Any], assay: Mapping[str, Any]) -> dict[str, Any]:
    count = count_record["count"]
    total = region["total_sampled_cells"]
    unresolved = region["unresolved_cells"]
    lod = assay["lod_clone_cells"]
    if count is not None and count > 0:
        status = "detected"
    elif count_record["status"] == "not_assessed":
        status = "not_assessed"
    elif count_record["status"] == "unevaluable":
        status = "unevaluable"
    elif count is None:
        status = "clone_count_unknown"
    elif not _direct_empirical(assay):
        status = "non_direct_or_inferred"
    elif total is None:
        status = "missing_total_sampled_cells"
    elif total == 0:
        status = "zero_sample"
    elif unresolved is None:
        status = "missing_unresolved_cells"
    elif lod is None:
        status = "missing_lod"
    else:
        status = "computed_zero_direct_measurement"
    bound = min(total, unresolved + lod - 1) if status == "computed_zero_direct_measurement" else None
    return {"sample_non_detection_upper_bound_status": status, "sample_non_detection_upper_bound_cells": bound}


def _clonal_detail(clonal: Mapping[str, Any], assays_by_id: Mapping[str, Mapping[str, Any]], required_regions: set[str], clone_ids: set[str]) -> dict[str, Any]:
    unit_evidence = []
    gaps = _empirical_core.Gaps(
        max_retained=MAX_GAPS_RETAINED,
        sort_key=lambda item: (item["unit_id"], item["time"], item["region_id"], item["clone_id"] or "", item["status"]),
    )
    synthetic_occurrence = False
    inferred_only = False
    for unit in clonal["independent_units"]:
        unit_observations = []
        for observation in unit["observations"]:
            region_evidence = []
            observed_regions = {region["region_id"] for region in observation["regions"]}
            for region_id in sorted(required_regions - observed_regions):
                gaps.add({"unit_id": unit["unit_id"], "time": observation["time"], "region_id": region_id, "clone_id": None, "status": "missing_region"})
            unit_bound_status = "computed_zero_direct_measurement"
            unit_lod_excess = 0
            for region in observation["regions"]:
                by_clone = {item["clone_id"]: item for item in region["clone_cell_counts"]}
                if by_clone.keys() != clone_ids:
                    unit_bound_status = "incomplete_required_clone_set"
                for clone_id in sorted(clone_ids - by_clone.keys()):
                    gaps.add({"unit_id": unit["unit_id"], "time": observation["time"], "region_id": region["region_id"], "clone_id": clone_id, "status": "missing_clone"})
                count_evidence = []
                region_lods = set()
                for count_record in region["clone_cell_counts"]:
                    assay = assays_by_id[count_record["assay_id"]]
                    empirical_status = _occurrence_status(assay, count_record["status"], count_record["count"])
                    bound = _bound_for_count(region, count_record, assay)
                    if bound["sample_non_detection_upper_bound_status"] != "computed_zero_direct_measurement":
                        unit_bound_status = bound["sample_non_detection_upper_bound_status"] if count_record["count"] == 0 else "required_zero_direct_set_incomplete"
                    elif assay["lod_clone_cells"] is not None:
                        region_lods.add(assay["lod_clone_cells"])
                    if empirical_status != "measured_declared":
                        gaps.add({"unit_id": unit["unit_id"], "time": observation["time"], "region_id": region["region_id"], "clone_id": count_record["clone_id"], "status": empirical_status})
                    if empirical_status == "synthetic_declared":
                        synthetic_occurrence = True
                    elif empirical_status == "inferred_only":
                        inferred_only = True
                    occurrence = {
                        "unit_id": unit["unit_id"],
                        "time": observation["time"],
                        "region_id": region["region_id"],
                        "clone_id": count_record["clone_id"],
                        "assay_id": count_record["assay_id"],
                        "raw_status": count_record["status"],
                        "count": count_record["count"],
                        "empirical_status": empirical_status,
                        **bound,
                        "population_absence_established": False,
                        "non_detection_is_absence": False,
                    }
                    count_evidence.append(occurrence)
                if len(region_lods) > 1:
                    unit_bound_status = "inconsistent_regional_lod"
                elif region_lods:
                    unit_lod_excess += next(iter(region_lods)) - 1
                region_evidence.append({
                    "region_id": region["region_id"],
                    "total_sampled_cells": region["total_sampled_cells"],
                    "unresolved_cells": region["unresolved_cells"],
                    "resolved_other_cells": region["resolved_other_cells"],
                    "clone_cell_counts": count_evidence,
                    "other_measurements": copy.deepcopy(region["other_measurements"]),
                })
            missing_regions = required_regions - observed_regions
            if missing_regions:
                unit_bound_status = "missing_required_region"
            if any(region["total_sampled_cells"] == 0 for region in observation["regions"]):
                unit_bound_status = "zero_sample"
            unit_bound = None
            if unit_bound_status == "computed_zero_direct_measurement":
                if observation["total_sampled_cells"] is None:
                    unit_bound_status = "missing_total_sampled_cells"
                elif observation["unresolved_cells"] is None:
                    unit_bound_status = "missing_unresolved_cells"
                else:
                    unit_bound = min(observation["total_sampled_cells"], observation["unresolved_cells"] + unit_lod_excess)
            unit_observations.append({
                "time": observation["time"],
                "total_sampled_cells": observation["total_sampled_cells"],
                "unresolved_cells": observation["unresolved_cells"],
                "resolved_other_cells": observation["resolved_other_cells"],
                "sample_non_detection_upper_bound_status": unit_bound_status,
                "sample_non_detection_upper_bound_cells": unit_bound,
                "population_absence_established": False,
                "non_detection_is_absence": False,
                "regions": region_evidence,
            })
        unit_evidence.append({"unit_id": unit["unit_id"], "observations": unit_observations})
    gap_payload = gaps.payload()
    return {
        "unit_evidence": unit_evidence,
        "gaps": gap_payload["gaps"],
        "gap_count": gap_payload["gap_count"],
        "gaps_truncated": gap_payload["gaps_truncated"],
        "synthetic_occurrence": synthetic_occurrence,
        "inferred_only": inferred_only,
    }


def _validate_oncogenic(value: Any) -> tuple[dict[str, Any], dict[str, Any]]:
    name = "evidence_ledger.oncogenic_outcomes"
    entry = _mapping(value, name)
    _keys(
        entry,
        required={"status", "provenance", "unit_kind", "exposure_duration_time_units", "follow_up_duration_time_units", "pathology", "comparator_status", "comparator_description", "animals", "limitations"},
        name=name,
    )
    if entry["unit_kind"] not in ("not_assessed", "animals"):
        raise ValueError(f"{name}.unit_kind must be not_assessed or animals")
    pathology = _mapping(entry["pathology"], f"{name}.pathology")
    _keys(pathology, required={"site_specific", "blinded"}, name=f"{name}.pathology")
    raw_animals = _sequence(entry["animals"], f"{name}.animals")
    if len(raw_animals) > MAX_ANIMAL_UNITS:
        raise ValueError(f"{name}.animals exceeds {MAX_ANIMAL_UNITS}")
    animals = []
    seen: set[str] = set()
    outcome_names = ("neoplasia", "teratoma", "dysplasia", "tumor")
    for index, raw_animal in enumerate(raw_animals):
        row_name = f"{name}.animals[{index}]"
        animal = _mapping(raw_animal, row_name)
        _keys(animal, required={"unit_id", "dosed", "surviving", "early_death", "necropsied", "excluded", "initial", "final"}, name=row_name)
        unit_id = _text(animal["unit_id"], f"{row_name}.unit_id")
        if unit_id in seen:
            raise ValueError(f"duplicate enrolled animal unit_id: {unit_id}")
        seen.add(unit_id)
        row = {"unit_id": unit_id}
        for field in ("dosed", "surviving", "early_death", "necropsied", "excluded"):
            row[field] = _nullable_boolean(animal[field], f"{row_name}.{field}")
        for period in ("initial", "final"):
            outcomes = _mapping(animal[period], f"{row_name}.{period}")
            _keys(outcomes, required=set(outcome_names), name=f"{row_name}.{period}")
            row[period] = {outcome: _nullable_boolean(outcomes[outcome], f"{row_name}.{period}.{outcome}") for outcome in outcome_names}
        if row["dosed"] is not True and any(value is not None for value in row["initial"].values()):
            raise ValueError(f"{row_name}.initial outcomes must be null for non-dosed or unknown-dosed rows")
        if (row["excluded"] is True or row["necropsied"] is not True) and any(value is not None for value in row["final"].values()):
            raise ValueError(f"{row_name}.final outcomes must be null for excluded or non-necropsied rows")
        terminal_dispositions = (row["surviving"], row["early_death"], row["excluded"])
        terminal_count = sum(value is True for value in terminal_dispositions)
        if terminal_count > 1:
            raise ValueError(f"{row_name} must have exactly one terminal disposition among surviving, early_death, and excluded")
        if all(value is not None for value in terminal_dispositions) and terminal_count != 1:
            raise ValueError(f"{row_name} is unclassified: exactly one terminal disposition is required")
        if row["necropsied"] is True and row["excluded"] is True:
            raise ValueError(f"{row_name}.necropsied is never consistent with an excluded animal")
        if (
            row["necropsied"] is True
            and all(value is not None for value in terminal_dispositions)
            and not (row["surviving"] is True or row["early_death"] is True)
        ):
            raise ValueError(f"{row_name}.necropsied is consistent only with surviving or early_death")
        animals.append(row)
    animals.sort(key=lambda item: item["unit_id"])
    normalized = {
        "status": _status(entry["status"], f"{name}.status"),
        "provenance": _provenance(entry["provenance"], f"{name}.provenance"),
        "unit_kind": entry["unit_kind"],
        "exposure_duration_time_units": _duration(entry["exposure_duration_time_units"], f"{name}.exposure_duration_time_units"),
        "follow_up_duration_time_units": _duration(entry["follow_up_duration_time_units"], f"{name}.follow_up_duration_time_units"),
        "pathology": {"site_specific": _boolean(pathology["site_specific"], f"{name}.pathology.site_specific"), "blinded": _boolean(pathology["blinded"], f"{name}.pathology.blinded")},
        "comparator_status": _comparator(entry["comparator_status"], f"{name}.comparator_status"),
        "comparator_description": _text(entry["comparator_description"], f"{name}.comparator_description", maximum=4000),
        "animals": animals,
        "limitations": _text(entry["limitations"], f"{name}.limitations", maximum=4000),
    }
    accounting = {field: sum(row[field] is True for row in animals) for field in ("dosed", "surviving", "necropsied", "excluded")}
    accounting["early_deaths"] = sum(row["early_death"] is True for row in animals)
    accounting["enrolled"] = len(animals)
    accounting["dosed_and_necropsied"] = sum(row["dosed"] is True and row["necropsied"] is True for row in animals)
    accounting["non_excluded_dosed"] = sum(row["dosed"] is True and row["excluded"] is False for row in animals)
    accounting["non_excluded_dosed_and_necropsied"] = sum(row["dosed"] is True and row["excluded"] is False and row["necropsied"] is True for row in animals)
    accounting["unclassified_terminal_disposition_unit_count"] = sum(
        not any(row[field] is True for field in ("surviving", "early_death", "excluded"))
        for row in animals
    )
    accounting["unknown_disposition_unit_count"] = sum(any(row[field] is None for field in ("dosed", "surviving", "early_death", "necropsied", "excluded")) for row in animals)
    summary = {
        "animal_accounting": accounting,
        "initial_denominator": accounting["dosed"],
        "final_denominator": accounting["necropsied"],
        "final_dosed_denominator": accounting["non_excluded_dosed_and_necropsied"],
    }
    for period, eligible in (("initial", "dosed"), ("final", "necropsied")):
        for outcome in outcome_names:
            summary[f"{period}_{outcome}_count"] = sum(row[period][outcome] is True for row in animals if row[eligible] is True)
            summary[f"{period}_{outcome}_unknown_count"] = sum(row[period][outcome] is None for row in animals if row[eligible] is True)
    return normalized, summary


def _validate_function(value: Any) -> tuple[dict[str, Any], dict[str, Any]]:
    name = "evidence_ledger.tissue_function"
    entry = _mapping(value, name)
    _keys(
        entry,
        required={"status", "provenance", "endpoint_id", "endpoint_description", "endpoint_prespecified", "exposure_duration_time_units", "follow_up_duration_time_units", "comparator_status", "comparator_description", "units", "limitations"},
        name=name,
    )
    raw_units = _sequence(entry["units"], f"{name}.units")
    if len(raw_units) > MAX_FUNCTION_UNITS:
        raise ValueError(f"{name}.units exceeds {MAX_FUNCTION_UNITS}")
    units = []
    seen: set[str] = set()
    for index, raw_unit in enumerate(raw_units):
        row_name = f"{name}.units[{index}]"
        unit = _mapping(raw_unit, row_name)
        _keys(unit, required={"unit_id", "initial_functional", "final_functional", "attrited", "excluded"}, name=row_name)
        unit_id = _text(unit["unit_id"], f"{row_name}.unit_id")
        if unit_id in seen:
            raise ValueError(f"duplicate tissue-function unit_id: {unit_id}")
        seen.add(unit_id)
        row = {field: _nullable_boolean(unit[field], f"{row_name}.{field}") for field in ("initial_functional", "final_functional", "attrited", "excluded")}
        if (row["attrited"] is True or row["excluded"] is True) and row["final_functional"] is not None:
            raise ValueError(f"{row_name}.final_functional must be null for attrited or excluded units")
        units.append({"unit_id": unit_id, **row})
    units.sort(key=lambda item: item["unit_id"])
    normalized = {
        "status": _status(entry["status"], f"{name}.status"),
        "provenance": _provenance(entry["provenance"], f"{name}.provenance"),
        "endpoint_id": _text(entry["endpoint_id"], f"{name}.endpoint_id"),
        "endpoint_description": _text(entry["endpoint_description"], f"{name}.endpoint_description", maximum=4000),
        "endpoint_prespecified": _boolean(entry["endpoint_prespecified"], f"{name}.endpoint_prespecified"),
        "exposure_duration_time_units": _duration(entry["exposure_duration_time_units"], f"{name}.exposure_duration_time_units"),
        "follow_up_duration_time_units": _duration(entry["follow_up_duration_time_units"], f"{name}.follow_up_duration_time_units"),
        "comparator_status": _comparator(entry["comparator_status"], f"{name}.comparator_status"),
        "comparator_description": _text(entry["comparator_description"], f"{name}.comparator_description", maximum=4000),
        "units": units,
        "limitations": _text(entry["limitations"], f"{name}.limitations", maximum=4000),
    }
    summary = {
        "initial_denominator": len(units),
        "initial_assessed_unit_count": sum(row["initial_functional"] is not None for row in units),
        "initial_functional_unit_count": sum(row["initial_functional"] is True for row in units),
        "final_denominator": sum(row["final_functional"] is not None for row in units),
        "final_functional_unit_count": sum(row["final_functional"] is True for row in units),
        "attrition_count": sum(row["attrited"] is True for row in units),
        "excluded_count": sum(row["excluded"] is True for row in units),
        "terminal_category_overlap_unit_count": sum(
            (row["final_functional"] is not None) + (row["attrited"] is True) + (row["excluded"] is True) > 1
            for row in units
        ),
        "unclassified_unit_count": sum(
            (row["final_functional"] is not None) + (row["attrited"] is True) + (row["excluded"] is True) == 0
            for row in units
        ),
        "unknown_disposition_unit_count": sum(row["attrited"] is None or row["excluded"] is None for row in units),
    }
    return normalized, summary


def _validate_durability(value: Any) -> tuple[dict[str, Any], dict[str, Any]]:
    name = "evidence_ledger.post_withdrawal_durability"
    entry = _mapping(value, name)
    _keys(
        entry,
        required={"status", "provenance", "endpoint_id", "endpoint_description", "endpoint_prespecified", "rebound_definition", "exposure_duration_time_units", "post_withdrawal_duration_time_units", "comparator_status", "comparator_description", "units", "limitations"},
        name=name,
    )
    rebound = _mapping(entry["rebound_definition"], f"{name}.rebound_definition")
    _keys(rebound, required={"prespecified", "description"}, name=f"{name}.rebound_definition")
    duration = _duration(entry["post_withdrawal_duration_time_units"], f"{name}.post_withdrawal_duration_time_units")
    raw_units = _sequence(entry["units"], f"{name}.units")
    if len(raw_units) > MAX_FUNCTION_UNITS:
        raise ValueError(f"{name}.units exceeds {MAX_FUNCTION_UNITS}")
    units = []
    seen: set[str] = set()
    total_measurements = 0
    for index, raw_unit in enumerate(raw_units):
        row_name = f"{name}.units[{index}]"
        unit = _mapping(raw_unit, row_name)
        _keys(unit, required={"unit_id", "initial_functional", "attrited", "excluded", "rebound", "measurements"}, name=row_name)
        unit_id = _text(unit["unit_id"], f"{row_name}.unit_id")
        if unit_id in seen:
            raise ValueError(f"duplicate durability unit_id: {unit_id}")
        seen.add(unit_id)
        raw_measurements = _sequence(unit["measurements"], f"{row_name}.measurements")
        if len(raw_measurements) > MAX_DURABILITY_MEASUREMENTS_PER_UNIT:
            raise ValueError(f"{row_name}.measurements exceeds {MAX_DURABILITY_MEASUREMENTS_PER_UNIT}")
        total_measurements += len(raw_measurements)
        if total_measurements > MAX_TOTAL_DURABILITY_MEASUREMENTS:
            raise ValueError(f"durability measurements exceed {MAX_TOTAL_DURABILITY_MEASUREMENTS}")
        measurements = []
        times: set[float] = set()
        for measurement_index, raw_measurement in enumerate(raw_measurements):
            measurement_name = f"{row_name}.measurements[{measurement_index}]"
            measurement = _mapping(raw_measurement, measurement_name)
            _keys(measurement, required={"time", "functional"}, name=measurement_name)
            time = _duration(measurement["time"], f"{measurement_name}.time")
            if time is None or time <= 0 or time in times or (duration is not None and time > duration):
                raise ValueError(f"{measurement_name}.time must be positive, distinct, and within the post-withdrawal window")
            times.add(time)
            measurements.append({"time": time, "functional": _nullable_boolean(measurement["functional"], f"{measurement_name}.functional")})
        measurements.sort(key=lambda item: item["time"])
        row = {
            "unit_id": unit_id,
            "initial_functional": _nullable_boolean(unit["initial_functional"], f"{row_name}.initial_functional"),
            "attrited": _nullable_boolean(unit["attrited"], f"{row_name}.attrited"),
            "excluded": _nullable_boolean(unit["excluded"], f"{row_name}.excluded"),
            "rebound": _nullable_boolean(unit["rebound"], f"{row_name}.rebound"),
            "measurements": measurements,
        }
        if (row["attrited"] is True or row["excluded"] is True) and (measurements or row["rebound"] is not None):
            raise ValueError(f"{row_name} attrited/excluded units must have null rebound and no post-withdrawal measurements")
        units.append(row)
    units.sort(key=lambda item: item["unit_id"])
    normalized = {
        "status": _status(entry["status"], f"{name}.status"),
        "provenance": _provenance(entry["provenance"], f"{name}.provenance"),
        "endpoint_id": _text(entry["endpoint_id"], f"{name}.endpoint_id"),
        "endpoint_description": _text(entry["endpoint_description"], f"{name}.endpoint_description", maximum=4000),
        "endpoint_prespecified": _boolean(entry["endpoint_prespecified"], f"{name}.endpoint_prespecified"),
        "rebound_definition": {"prespecified": _boolean(rebound["prespecified"], f"{name}.rebound_definition.prespecified"), "description": _text(rebound["description"], f"{name}.rebound_definition.description", maximum=4000)},
        "exposure_duration_time_units": _duration(entry["exposure_duration_time_units"], f"{name}.exposure_duration_time_units"),
        "post_withdrawal_duration_time_units": duration,
        "comparator_status": _comparator(entry["comparator_status"], f"{name}.comparator_status"),
        "comparator_description": _text(entry["comparator_description"], f"{name}.comparator_description", maximum=4000),
        "units": units,
        "limitations": _text(entry["limitations"], f"{name}.limitations", maximum=4000),
    }
    measurement_accounting = []
    final_rows = []
    for row in units:
        timestamp_count = len(row["measurements"])
        assessed_count = sum(measurement["functional"] is not None for measurement in row["measurements"])
        unknown_count = timestamp_count - assessed_count
        final_assessed = bool(row["measurements"]) and row["measurements"][-1]["functional"] is not None
        if final_assessed:
            final_rows.append(row)
        attrited_or_excluded = row["attrited"] is True or row["excluded"] is True
        rebound_not_applicable = attrited_or_excluded and not row["measurements"] and row["rebound"] is None
        category_count = final_assessed + (row["attrited"] is True) + (row["excluded"] is True)
        unknown_disposition = (
            row["attrited"] is None
            or row["excluded"] is None
            or (not attrited_or_excluded and row["rebound"] is None)
        )
        measurement_accounting.append({
            "unit_id": row["unit_id"],
            "timestamp_count": timestamp_count,
            "assessed_measurement_count": assessed_count,
            "unknown_measurement_count": unknown_count,
            "final_assessed": final_assessed,
            "rebound_not_applicable": rebound_not_applicable,
            "unknown_rebound": final_assessed and row["rebound"] is None,
            "terminal_category_overlap": category_count > 1,
            "unclassified": category_count == 0,
            "unknown_disposition": unknown_disposition,
        })
    summary = {
        "initial_denominator": len(units),
        "initial_assessed_unit_count": sum(row["initial_functional"] is not None for row in units),
        "initial_functional_unit_count": sum(row["initial_functional"] is True for row in units),
        "final_denominator": len(final_rows),
        "final_functional_unit_count": sum(row["measurements"][-1]["functional"] is True for row in final_rows),
        "attrition_count": sum(row["attrited"] is True for row in units),
        "excluded_count": sum(row["excluded"] is True for row in units),
        "rebound_count": sum(row["rebound"] is True for row in units),
        "rebound_not_applicable_unit_count": sum(row["rebound_not_applicable"] for row in measurement_accounting),
        "minimum_post_withdrawal_measurements_per_unit": min((row["assessed_measurement_count"] for row in measurement_accounting if row["final_assessed"]), default=0),
        "units_with_fewer_than_two_measurements": [row["unit_id"] for row in measurement_accounting if row["final_assessed"] and row["assessed_measurement_count"] < 2],
        "unknown_measurement_count": sum(row["unknown_measurement_count"] for row in measurement_accounting),
        "units_with_unknown_measurements": [row["unit_id"] for row in measurement_accounting if row["unknown_measurement_count"]],
        "assessed_units_with_unknown_rebound": [row["unit_id"] for row in measurement_accounting if row["unknown_rebound"]],
        "terminal_category_overlap_unit_count": sum(row["terminal_category_overlap"] for row in measurement_accounting),
        "unclassified_unit_count": sum(row["unclassified"] for row in measurement_accounting),
        "unknown_disposition_unit_count": sum(row["unknown_disposition"] for row in measurement_accounting),
        "unit_measurement_accounting": measurement_accounting,
    }
    return normalized, summary


def _base_reasons(entry: Mapping[str, Any], label: str, root_synthetic: bool) -> tuple[list[str], str | None]:
    reasons = []
    if root_synthetic or entry["provenance"]["record_kind"] == "synthetic":
        reasons.append(f"{label} has synthetic dataset or domain provenance; it cannot satisfy a measured empirical gate.")
    if entry["status"] == "not_assessed":
        reasons.append(f"{label} is not_assessed; missing evidence is not complete.")
    elif entry["status"] == "insufficient":
        reasons.append(f"{label} is declared insufficient; attempted weak evidence is not complete.")
    if entry["status"] in ("not_assessed", "insufficient"):
        status = entry["status"]
    elif root_synthetic or entry["provenance"]["record_kind"] == "synthetic":
        status = "synthetic_only"
    else:
        status = None
    return reasons, status


def _make_gate(domain: str, entry: Mapping[str, Any], label: str, root_synthetic: bool, reasons: Sequence[str], *, inferred_only: bool = False, synthetic_occurrence: bool = False) -> dict[str, Any]:
    base_reasons, status = _base_reasons(entry, label, root_synthetic)
    collector = _empirical_core.Issues(
        max_reasons=MAX_BLOCKING_REASONS,
        max_reason_bytes=MAX_BLOCKING_REASON_BYTES,
    )
    for reason in base_reasons:
        collector.add("base_gate_issue", reason)
    for reason in reasons:
        collector.add("domain_gate_issue", reason)
    deduped_reasons = collector.reasons
    if status is None:
        if synthetic_occurrence:
            status = "synthetic_only"
        elif inferred_only:
            status = "inferred_only"
        elif deduped_reasons:
            status = "insufficient"
        else:
            status = "measured_complete_for_research_evidence"
    return {
        "domain": domain,
        "evidence_status": status,
        "gate_passed_for_research_evidence": not deduped_reasons,
        "blocking_reasons": deduped_reasons,
    }


def _claim_gates() -> dict[str, Any]:
    return {
        key: {
            "status": "not_established_by_this_tool",
            "claim_supported": False,
            "blocking_reasons": [NONCLAIMS["research_completeness_not_biological_or_clinical_claim"], NONCLAIMS["no_clinical_safety_efficacy_or_readiness"]],
        }
        for key in sorted(READINESS_KEYS)
    }


def _build_report(document: Mapping[str, Any]) -> dict[str, Any]:
    document = _mapping(document, "clonal/spatial empirical input")
    _keys(
        document,
        required={"schema_id", "dataset_id", "scope_id", "tissue_id", "provenance", "required_region_ids", "clone_definitions", "assays", "evidence_ledger", "limitations"},
        name="clonal/spatial empirical input",
    )
    if document["schema_id"] != INPUT_SCHEMA_ID:
        raise ValueError(f"schema_id must be {INPUT_SCHEMA_ID}")
    dataset_id = _text(document["dataset_id"], "dataset_id")
    scope_id = _text(document["scope_id"], "scope_id")
    tissue_id = _text(document["tissue_id"], "tissue_id")
    provenance = _provenance(document["provenance"], "provenance")
    raw_regions = _sequence(document["required_region_ids"], "required_region_ids")
    if not 1 <= len(raw_regions) <= MAX_REGIONS:
        raise ValueError(f"required_region_ids must contain 1..{MAX_REGIONS} entries")
    required_region_ids = sorted({_text(item, f"required_region_ids[{index}]") for index, item in enumerate(raw_regions)})
    if len(required_region_ids) != len(raw_regions):
        raise ValueError("required_region_ids must contain unique IDs")
    raw_clones = _sequence(document["clone_definitions"], "clone_definitions")
    if not 1 <= len(raw_clones) <= MAX_CLONES:
        raise ValueError(f"clone_definitions must contain 1..{MAX_CLONES} entries")
    clones = []
    clone_ids: set[str] = set()
    for index, raw_clone in enumerate(raw_clones):
        name = f"clone_definitions[{index}]"
        clone = _mapping(raw_clone, name)
        _keys(clone, required={"clone_id", "role", "locus_id", "description"}, name=name)
        clone_id = _text(clone["clone_id"], f"{name}.clone_id")
        if clone_id in clone_ids:
            raise ValueError(f"duplicate clone_id: {clone_id}")
        clone_ids.add(clone_id)
        clones.append({
            "clone_id": clone_id,
            "role": _text(clone["role"], f"{name}.role", maximum=1000),
            "locus_id": _text(clone["locus_id"], f"{name}.locus_id"),
            "description": _text(clone["description"], f"{name}.description", maximum=4000),
        })
    clones.sort(key=lambda item: item["clone_id"])
    assays = _validate_assays(document["assays"], provenance["time_unit"])
    assays_by_id = {assay["assay_id"]: assay for assay in assays}
    raw_ledger = _mapping(document["evidence_ledger"], "evidence_ledger")
    _keys(raw_ledger, required={"clonal_spatial", "oncogenic_outcomes", "tissue_function", "post_withdrawal_durability"}, name="evidence_ledger")
    clonal = _validate_clonal(raw_ledger["clonal_spatial"], assays_by_id, set(required_region_ids), clone_ids)
    oncogenic, oncogenic_summary = _validate_oncogenic(raw_ledger["oncogenic_outcomes"])
    function, function_summary = _validate_function(raw_ledger["tissue_function"])
    durability, durability_summary = _validate_durability(raw_ledger["post_withdrawal_durability"])
    ledger = {"clonal_spatial": clonal, "oncogenic_outcomes": oncogenic, "tissue_function": function, "post_withdrawal_durability": durability}
    detail = _clonal_detail(clonal, assays_by_id, set(required_region_ids), clone_ids)
    root_synthetic = provenance["record_kind"] == "synthetic"

    clonal_issues = _empirical_core.Issues(
        max_reasons=MAX_BLOCKING_REASONS,
        max_reason_bytes=MAX_BLOCKING_REASON_BYTES,
    )
    sampling_issues = _empirical_core.Issues(
        max_reasons=MAX_BLOCKING_REASONS,
        max_reason_bytes=MAX_BLOCKING_REASON_BYTES,
    )
    complete_units = {unit["unit_id"] for unit in clonal["independent_units"]}
    if len(complete_units) < 2:
        clonal_issues.add("insufficient_units", "Fewer than two independent units are declared; timepoints do not increase independent-unit n.")
        sampling_issues.add("insufficient_units", "Fewer than two independent units are declared; timepoints do not increase independent-unit n.")
    if not clonal["independent_units"]:
        clonal_issues.add("no_units", "No independent-unit clonal observations are declared.")
        sampling_issues.add("no_units", "No independent-unit regional sampling observations are declared.")
    for gap in detail["gaps"]:
        clonal_issues.add("clonal_gap", f"Clonal evidence gap {gap['status']} at unit {gap['unit_id']}, region {gap['region_id']}, clone {gap['clone_id']}.")
        if gap["status"] in ("missing_region", "missing_clone"):
            sampling_issues.add("sampling_id_gap", f"Regional sampling has an exact required-ID gap: {gap['status']} at {gap['region_id']}.")
        elif gap["status"] in ("synthetic_declared", "inferred_only") and not root_synthetic and clonal["provenance"]["record_kind"] == "measured":
            sampling_issues.add("sampling_nonmeasured", f"Regional sampling occurrence at unit {gap['unit_id']}, region {gap['region_id']}, clone {gap['clone_id']} is {gap['status']}, not direct measured evidence.")
    if detail["gaps_truncated"]:
        clonal_issues.add("clonal_gaps_truncated", f"Clonal evidence gaps exceeded {MAX_GAPS_RETAINED} retained entries ({detail['gap_count']} total).")
        sampling_issues.add("sampling_gaps_truncated", f"Regional sampling evidence gaps exceeded {MAX_GAPS_RETAINED} retained entries ({detail['gap_count']} total).")
    for unit in clonal["independent_units"]:
        for observation in unit["observations"]:
            for region in observation["regions"]:
                if region["total_sampled_cells"] is None or region["total_sampled_cells"] == 0:
                    reason = f"Region {region['region_id']} has missing or zero sampled cells."
                    clonal_issues.add("region_zero_or_null", reason)
                    sampling_issues.add("region_zero_or_null", reason)
                if any(region[field] is None for field in ("total_sampled_cells", "unresolved_cells", "resolved_other_cells")):
                    reason = f"Region {region['region_id']} has an incomplete null cell partition."
                    clonal_issues.add("region_incomplete_partition", reason)
                    sampling_issues.add("region_incomplete_partition", reason)
                if any(item["count"] is None or item["status"] != "measured" for item in region["clone_cell_counts"]):
                    sampling_issues.add("region_clone_incomplete", f"Region {region['region_id']} lacks a complete measured clone-cell partition.")
            if any(observation[field] is None for field in ("total_sampled_cells", "unresolved_cells", "resolved_other_cells")):
                reason = f"Unit {unit['unit_id']} has an incomplete null observation partition."
                clonal_issues.add("unit_incomplete_partition", reason)
                sampling_issues.add("unit_incomplete_partition", reason)
    synthetic_occurrence = detail["synthetic_occurrence"]
    inferred_only = detail["inferred_only"]
    clone_gate = _make_gate(CLONE_CELL_DOMAIN, clonal, "Clone-cell count evidence", root_synthetic, clonal_issues.reasons, inferred_only=inferred_only, synthetic_occurrence=synthetic_occurrence)
    sampling_gate = _make_gate(REGIONAL_SAMPLING_DOMAIN, clonal, "Regional sampling evidence", root_synthetic, sampling_issues.reasons, inferred_only=inferred_only, synthetic_occurrence=synthetic_occurrence)

    accounting = oncogenic_summary["animal_accounting"]
    oncogenic_reasons = []
    if oncogenic["unit_kind"] != "animals" or not oncogenic["animals"]:
        oncogenic_reasons.append("Complete oncogenic research evidence requires enrolled independent animal rows.")
    if not oncogenic["exposure_duration_time_units"] or oncogenic["exposure_duration_time_units"] <= 0:
        oncogenic_reasons.append("Oncogenic evidence lacks positive exposure duration.")
    if not oncogenic["follow_up_duration_time_units"] or oncogenic["follow_up_duration_time_units"] <= 0:
        oncogenic_reasons.append("Oncogenic evidence lacks positive follow-up duration.")
    if accounting["dosed"] < 2 or accounting["dosed_and_necropsied"] < 2:
        oncogenic_reasons.append("Oncogenic evidence requires at least two dosed independent units with final necropsy coverage; comparator necropsies cannot substitute.")
    if accounting["non_excluded_dosed_and_necropsied"] != accounting["non_excluded_dosed"]:
        oncogenic_reasons.append("Every non-excluded dosed animal requires final necropsy and pathology coverage.")
    if accounting["unclassified_terminal_disposition_unit_count"]:
        oncogenic_reasons.append("Animal terminal dispositions contain unclassified rows without exactly one surviving, early-death, or excluded state.")
    if accounting["dosed"] > accounting["enrolled"]:
        oncogenic_reasons.append("Dosed units exceed enrolled units.")
    if accounting["enrolled"] != accounting["surviving"] + accounting["early_deaths"] + accounting["excluded"]:
        oncogenic_reasons.append("Enrolled units do not equal surviving plus early-death plus excluded units.")
    if accounting["necropsied"] > accounting["surviving"] + accounting["early_deaths"]:
        oncogenic_reasons.append("Necropsied units exceed surviving plus early-death units.")
    if accounting["unknown_disposition_unit_count"]:
        oncogenic_reasons.append("Animal disposition fields contain unknown null values.")
    if any(oncogenic_summary[f"{period}_{outcome}_unknown_count"] for period in ("initial", "final") for outcome in ("neoplasia", "teratoma", "dysplasia", "tumor")):
        oncogenic_reasons.append("Initial or final pathology outcomes contain unknown null values in their assessed denominators.")
    if not oncogenic["pathology"]["site_specific"] or not oncogenic["pathology"]["blinded"]:
        oncogenic_reasons.append("Oncogenic research completeness requires blinded site-specific pathology.")
    if oncogenic["comparator_status"] != "declared_matched":
        oncogenic_reasons.append("Oncogenic evidence lacks a declared matched comparator.")
    oncogenic_gate = _make_gate(ONCOGENIC_DOMAIN, oncogenic, "Oncogenic outcome evidence", root_synthetic, oncogenic_reasons)

    function_reasons = []
    if not function["endpoint_prespecified"]:
        function_reasons.append("The tissue-function endpoint is not prespecified.")
    if not function["exposure_duration_time_units"] or function["exposure_duration_time_units"] <= 0 or not function["follow_up_duration_time_units"] or function["follow_up_duration_time_units"] <= 0:
        function_reasons.append("Tissue-function evidence requires positive exposure and follow-up durations.")
    if function_summary["initial_denominator"] < 2 or function_summary["initial_assessed_unit_count"] < 2 or function_summary["final_denominator"] < 2:
        function_reasons.append("Tissue-function evidence requires at least two independent units assessed initially and finally.")
    if function_summary["initial_assessed_unit_count"] != function_summary["initial_denominator"]:
        function_reasons.append("Initial functional outcomes are incomplete or null.")
    if function_summary["final_denominator"] + function_summary["attrition_count"] + function_summary["excluded_count"] != function_summary["initial_denominator"]:
        function_reasons.append("Final assessed plus attrited plus excluded units do not reconcile the initial cohort.")
    if function_summary["terminal_category_overlap_unit_count"]:
        function_reasons.append("Tissue-function rows must have disjoint final-assessed, attrited, and excluded terminal categories.")
    if function_summary["unclassified_unit_count"]:
        function_reasons.append("Tissue-function rows with null final function and neither attrition nor exclusion are unclassified missing assessments.")
    if function_summary["unknown_disposition_unit_count"]:
        function_reasons.append("Tissue-function attrition/exclusion fields contain unknown null values.")
    if function["comparator_status"] != "declared_matched":
        function_reasons.append("Tissue-function evidence lacks a declared matched comparator.")
    function_gate = _make_gate(FUNCTION_DOMAIN, function, "Tissue-function evidence", root_synthetic, function_reasons)

    durability_reasons = []
    if durability["endpoint_id"] != function["endpoint_id"] or durability["endpoint_description"] != function["endpoint_description"]:
        durability_reasons.append("Durability endpoint identity/description does not exactly match the tissue-function endpoint.")
    if not durability["endpoint_prespecified"] or not durability["rebound_definition"]["prespecified"]:
        durability_reasons.append("Durability endpoint and rebound definition must both be prespecified.")
    if not durability["exposure_duration_time_units"] or durability["exposure_duration_time_units"] <= 0 or not durability["post_withdrawal_duration_time_units"] or durability["post_withdrawal_duration_time_units"] <= 0:
        durability_reasons.append("Durability requires positive exposure and post-withdrawal durations.")
    if durability_summary["initial_denominator"] < 2 or durability_summary["initial_assessed_unit_count"] < 2 or durability_summary["final_denominator"] < 2:
        durability_reasons.append("Durability requires at least two independent units assessed initially and finally.")
    if durability_summary["initial_assessed_unit_count"] != durability_summary["initial_denominator"]:
        durability_reasons.append("Durability initial functional outcomes are incomplete or null.")
    if durability_summary["minimum_post_withdrawal_measurements_per_unit"] < 2 or durability_summary["units_with_fewer_than_two_measurements"]:
        durability_reasons.append("Every post-withdrawal assessed independent unit requires at least two distinct ordered nonnull functional measurements; timestamps alone cannot pass.")
    if durability["post_withdrawal_duration_time_units"] is not None and any(
        unit["measurements"] and unit["measurements"][-1]["functional"] is not None
        and unit["measurements"][-1]["time"] < durability["post_withdrawal_duration_time_units"]
        for unit in durability["units"]
    ):
        durability_reasons.append("Every post-withdrawal assessed independent unit requires a nonnull functional measurement at the declared final horizon; earlier measurements cannot imply durability.")
    if durability_summary["unknown_measurement_count"] or durability_summary["units_with_unknown_measurements"]:
        durability_reasons.append("Post-withdrawal functional measurements contain unknown or unevaluable null values.")
    if durability_summary["assessed_units_with_unknown_rebound"]:
        durability_reasons.append("Every post-withdrawal assessed row requires a known rebound outcome.")
    if durability_summary["final_denominator"] + durability_summary["attrition_count"] + durability_summary["excluded_count"] != durability_summary["initial_denominator"]:
        durability_reasons.append("Durability final assessed plus attrited plus excluded units do not reconcile the initial cohort.")
    if durability_summary["terminal_category_overlap_unit_count"]:
        durability_reasons.append("Durability rows must have disjoint final-assessed, attrited, and excluded terminal categories.")
    if durability_summary["unclassified_unit_count"]:
        durability_reasons.append("Durability rows without a final assessment, attrition, or exclusion are unclassified.")
    if durability_summary["unknown_disposition_unit_count"]:
        durability_reasons.append("Durability attrition, exclusion, or rebound fields contain unknown null values.")
    if durability["comparator_status"] != "declared_matched":
        durability_reasons.append("Durability evidence lacks a declared matched comparator.")
    durability_gate = _make_gate(DURABILITY_DOMAIN, durability, "Post-withdrawal durability evidence", root_synthetic, durability_reasons)

    gates = {gate["domain"]: gate for gate in (clone_gate, sampling_gate, oncogenic_gate, function_gate, durability_gate)}
    overall_reasons = [f"{domain}: {reason}" for domain, gate in gates.items() for reason in gate["blocking_reasons"]]
    overall_complete = not overall_reasons
    native_statuses = {gate["evidence_status"] for gate in gates.values()}
    if overall_complete:
        overall_status = "measured_complete_for_research_evidence"
    elif len(native_statuses) == 1:
        overall_status = next(iter(native_statuses))
    else:
        overall_status = next(
            (status for status in ("not_assessed", "insufficient", "inferred_only", "synthetic_only") if status in native_statuses),
            "insufficient",
        )
    research_completeness = {
        "evidence_status": overall_status,
        "gate_passed_for_research_evidence": overall_complete,
        "blocking_reasons": overall_reasons,
    }
    observations = sum(len(unit["observations"]) for unit in clonal["independent_units"])
    limitations = _text(document["limitations"], "limitations", maximum=4000)
    return {
        "schema_id": SCHEMA_ID,
        "analysis_kind": ANALYSIS_KIND,
        "research_only": True,
        "dataset_id": dataset_id,
        "scope_id": scope_id,
        "scope_provenance": "declared_unverified",
        "scope_authenticated": False,
        "tissue_id": tissue_id,
        "dataset_provenance": provenance,
        "biological_validation_status": "not_established_by_this_tool",
        "required_region_ids": required_region_ids,
        "clone_definitions": clones,
        "assay_registry": assays,
        "evidence_ledger": ledger,
        "clonal_spatial_empirical": {
            "unit_evidence": detail["unit_evidence"],
            "gaps": detail["gaps"],
            "bound_semantics": "Regional min(N,U+L-1); unit min(unit_total,unit_unresolved+sum(region L-1)) only for a complete all-required zero direct measured set. Sample bookkeeping only.",
        },
        "oncogenic_outcome_summary": oncogenic_summary,
        "tissue_function_summary": function_summary,
        "post_withdrawal_durability_summary": durability_summary,
        "evidence_gates": gates,
        "research_completeness": research_completeness,
        "biological_and_clinical_claim_gates": _claim_gates(),
        "readiness": {key: False for key in sorted(READINESS_KEYS)},
        "inference_boundaries": {
            "timepoints_are_independent_units": False,
            "simulator_output_promoted_to_empirical": False,
            "pooled_population_prevalence_established": False,
            "pooled_population_prevalence_estimated": False,
            "population_absence_established": False,
            "non_detection_is_absence": False,
            "simulation_models_rerun": False,
        },
        "input_summary": {
            "independent_clonal_unit_count": len(clonal["independent_units"]),
            "clonal_observation_count": observations,
            "required_region_count": len(required_region_ids),
            "required_clone_count": len(clone_ids),
            "assay_count": len(assays),
            "enrolled_oncogenic_unit_count": accounting["enrolled"],
            "tissue_function_unit_count": function_summary["initial_denominator"],
            "durability_unit_count": durability_summary["initial_denominator"],
            "timepoints_are_independent_units": False,
            "simulator_output_promoted_to_empirical": False,
            "pooled_population_prevalence_established": False,
            "pooled_population_prevalence_estimated": False,
        },
        "nonclaims": [
            {"code": code, "status": "not_established_by_this_tool", "claim_supported": False, "blocking_reasons": [NONCLAIMS[code]]}
            for code in sorted(NONCLAIMS)
        ],
        "resource_usage": {
            "input_bytes": {"limit": MAX_INPUT_BYTES, "checked_at_ingestion": True},
            "json_nesting": {"limit": MAX_JSON_NESTING, "checked_at_ingestion": True},
            "clonal_units": {"used": len(clonal["independent_units"]), "limit": MAX_UNITS},
            "clonal_observations": {"used": observations, "limit": MAX_TOTAL_OBSERVATIONS},
            "regions": {"used": len(required_region_ids), "limit": MAX_REGIONS},
            "clones": {"used": len(clone_ids), "limit": MAX_CLONES},
            "assays": {"used": len(assays), "limit": MAX_ASSAYS},
            "serialized_output_bytes": {"limit": MAX_OUTPUT_BYTES, "checked_at_encoding": True},
        },
        "limitations": limitations,
        "method_limitations": list(LIMITATIONS),
    }


def assess_clonal_spatial_empirical_input(document: Mapping[str, Any]) -> dict[str, Any]:
    """Validate declared records and return fail-closed research-completeness accounting."""
    return _build_report(document)


def _verify_clonal_spatial_mirrors(report: Mapping[str, Any]) -> None:
    label = "clonal/spatial empirical native identities"
    ledger = report["evidence_ledger"]
    assays_by_id = {a["assay_id"]: a for a in report["assay_registry"]}
    required_regions = set(report["required_region_ids"])
    clone_ids = {c["clone_id"] for c in report["clone_definitions"]}
    expected_detail = _clonal_detail(ledger["clonal_spatial"], assays_by_id, required_regions, clone_ids)
    cse = _mapping(report.get("clonal_spatial_empirical"), "clonal_spatial_empirical")
    if not _json_exact_equal(cse.get("unit_evidence"), expected_detail["unit_evidence"]):
        raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: unit_evidence mismatch")
    if not _json_exact_equal(cse.get("gaps"), expected_detail["gaps"]):
        raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: gaps mismatch")
    if "bound_semantics" not in cse or not isinstance(cse["bound_semantics"], str):
        raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: bound_semantics mismatch")
    _, exp_onco = _validate_oncogenic(ledger["oncogenic_outcomes"])
    _, exp_func = _validate_function(ledger["tissue_function"])
    _, exp_dur = _validate_durability(ledger["post_withdrawal_durability"])
    for key, exp_val in (
        ("oncogenic_outcome_summary", exp_onco),
        ("tissue_function_summary", exp_func),
        ("post_withdrawal_durability_summary", exp_dur),
    ):
        if not _json_exact_equal(report.get(key), exp_val):
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: {key} mismatch")
    gates = report["evidence_gates"]
    expected_overall_reasons = [
        f"{domain}: {reason}"
        for domain in EMPIRICAL_DOMAINS
        for reason in gates[domain]["blocking_reasons"]
    ]
    if list(report["research_completeness"].get("blocking_reasons", ())) != expected_overall_reasons:
        raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: research_completeness.blocking_reasons mismatch")
    clonal = ledger["clonal_spatial"]
    observations = sum(len(unit["observations"]) for unit in clonal["independent_units"])
    expected_summary = {
        "independent_clonal_unit_count": len(clonal["independent_units"]),
        "clonal_observation_count": observations,
        "required_region_count": len(required_regions),
        "required_clone_count": len(clone_ids),
        "assay_count": len(report["assay_registry"]),
        "enrolled_oncogenic_unit_count": exp_onco["animal_accounting"]["enrolled"],
        "tissue_function_unit_count": exp_func["initial_denominator"],
        "durability_unit_count": exp_dur["initial_denominator"],
        "timepoints_are_independent_units": False,
        "simulator_output_promoted_to_empirical": False,
        "pooled_population_prevalence_established": False,
        "pooled_population_prevalence_estimated": False,
    }
    expected_boundaries = {
        "timepoints_are_independent_units": False,
        "simulator_output_promoted_to_empirical": False,
        "pooled_population_prevalence_established": False,
        "pooled_population_prevalence_estimated": False,
        "population_absence_established": False,
        "non_detection_is_absence": False,
        "simulation_models_rerun": False,
    }
    if not _json_exact_equal(report.get("inference_boundaries"), expected_boundaries):
        raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: inference_boundaries mismatch")
    if not _json_exact_equal(report.get("input_summary"), expected_summary):
        raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: input_summary mismatch")


def _report_spec() -> _empirical_core.EmpiricalReportSpec:
    return _empirical_core.EmpiricalReportSpec(
        schema_id=SCHEMA_ID,
        label="clonal/spatial empirical native identities",
        analysis_kind=ANALYSIS_KIND,
        domains=EMPIRICAL_DOMAINS,
        required_report_keys=(
            "dataset_id",
            "scope_id",
            "tissue_id",
            "dataset_provenance",
            "required_region_ids",
            "clone_definitions",
            "assay_registry",
            "evidence_ledger",
            "limitations",
            "clonal_spatial_empirical",
            "oncogenic_outcome_summary",
            "tissue_function_summary",
            "post_withdrawal_durability_summary",
        ),
        registry_fields=("clone_definitions", "assay_registry"),
        object_fields=("dataset_provenance", "evidence_ledger", "clonal_spatial_empirical"),
        claim_keys=tuple(sorted(READINESS_KEYS)),
        expected_claim_gate_reasons=(
            NONCLAIMS["research_completeness_not_biological_or_clinical_claim"],
            NONCLAIMS["no_clinical_safety_efficacy_or_readiness"],
        ),
        limit_keys={
            "input_bytes": "MAX_INPUT_BYTES",
            "json_nesting": "MAX_JSON_NESTING",
            "clonal_units": "MAX_UNITS",
            "clonal_observations": "MAX_TOTAL_OBSERVATIONS",
            "regions": "MAX_REGIONS",
            "clones": "MAX_CLONES",
            "assays": "MAX_ASSAYS",
            "serialized_output_bytes": "MAX_OUTPUT_BYTES",
        },
        era="era_a",
        extra_verifier=_verify_clonal_spatial_mirrors,
    )


def _validate_emitted_report(document: Mapping[str, Any], *, source_id: str = "native report") -> dict[str, Any]:
    """Structurally verify an emitted clonal/spatial report without invoking ``_build_report``."""
    _empirical_core.verify_emitted_report_v1(
        document,
        _report_spec(),
        source_id=source_id,
        limits={
            "MAX_INPUT_BYTES": MAX_INPUT_BYTES,
            "MAX_JSON_NESTING": MAX_JSON_NESTING,
            "MAX_UNITS": MAX_UNITS,
            "MAX_TOTAL_OBSERVATIONS": MAX_TOTAL_OBSERVATIONS,
            "MAX_REGIONS": MAX_REGIONS,
            "MAX_CLONES": MAX_CLONES,
            "MAX_ASSAYS": MAX_ASSAYS,
            "MAX_OUTPUT_BYTES": MAX_OUTPUT_BYTES,
        },
        nonclaims=NONCLAIMS,
        limitations=LIMITATIONS,
    )
    return document


def encode_clonal_spatial_empirical(report: Mapping[str, Any], *, validate: bool = False) -> bytes:
    """Encode bounded deterministic sorted strict-finite JSON plus one newline."""
    encoder = json.JSONEncoder(indent=2, sort_keys=True, allow_nan=False)
    encoded = bytearray()
    for chunk in encoder.iterencode(report):
        chunk_bytes = chunk.encode("utf-8")
        if len(encoded) + len(chunk_bytes) + 1 > MAX_OUTPUT_BYTES:
            raise ValueError(f"clonal/spatial empirical report exceeds {MAX_OUTPUT_BYTES} serialized bytes")
        encoded.extend(chunk_bytes)
    encoded.extend(b"\n")
    if validate and isinstance(report, Mapping) and "schema_id" in report:
        _validate_emitted_report(report)
    return bytes(encoded)
