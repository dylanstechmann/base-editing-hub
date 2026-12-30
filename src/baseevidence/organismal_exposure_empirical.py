"""Offline deterministic organismal-exposure measured-evidence accounting.

The module inventories declared native records without fitting PK models or
making biological, clinical, agronomic, ecological, or authorization claims.
Only independent units contribute n. Decimal scheduling and concentration
arithmetic are exact; canonical JSON preserves decimal values without binary
float horizon decisions.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from decimal import Decimal, localcontext
from pathlib import Path
from typing import Any

from . import _empirical_core, _strict_json

SCHEMA_ID = "baseevidence-organismal-exposure-empirical/1"
INPUT_SCHEMA_ID = "baseevidence-organismal-exposure-empirical-input/1"
ANALYSIS_KIND = "offline_deterministic_organismal_exposure_independent_unit_evidence_accounting"  # SECRETS-GUARD-IGNORE: public analysis vocabulary

D1 = "organismal_exposure_empirical.administered_dose_accounting"
D2 = "organismal_exposure_empirical.whole_organism_exposure"
D3 = "organismal_exposure_empirical.target_site_exposure"
D4 = "organismal_exposure_empirical.off_target_biodistribution"
D5 = "organismal_exposure_empirical.persistence_and_clearance"
D6 = "organismal_exposure_empirical.excretion_shedding_and_environmental_release"
EMPIRICAL_DOMAINS = (D1, D2, D3, D4, D5, D6)
DOMAIN_LEDGER_KEYS = {
    D1: "administered_dose_accounting",
    D2: "whole_organism_exposure",
    D3: "target_site_exposure",
    D4: "off_target_biodistribution",
    D5: "persistence_and_clearance",
    D6: "excretion_shedding_and_environmental_release",
}
MODEL_CLASSES = frozenset({"human", "animal", "plant"})
MEASUREMENT_DOMAINS = frozenset({D2, D3, D4, D5, D6})

D2_DIRECT_ROLES = frozenset({
    "systemic_parent", "systemic_metabolite", "systemic_vector", "systemic_payload",
    "plant_whole_organism_burden",
})
D3_DIRECT_ROLES = frozenset({
    "target_tissue_concentration", "target_compartment_vector_burden", "target_compartment_payload_burden",
})
D4_DIRECT_ROLES = frozenset({"off_target_matrix_burden"})
D5_DIRECT_ROLES = frozenset({"persistence_concentration_or_burden"})
D6_DIRECT_ROLES = frozenset({
    "urine_excretion", "fecal_excretion", "other_excreta", "vector_shedding",
    "soil_release", "water_release", "pollen_release", "other_environmental_release",
})
PROXY_ROLES = frozenset({
    "expression_product_or_reporter", "bulk_tissue_concentration", "reporter_expression",
    "editing_efficiency", "delivered_dose", "nominal_dose_or_model_output",
})
DIRECT_ROLES_BY_DOMAIN = {
    D2: D2_DIRECT_ROLES,
    D3: D3_DIRECT_ROLES,
    D4: D4_DIRECT_ROLES,
    D5: D5_DIRECT_ROLES,
    D6: D6_DIRECT_ROLES,
}
ALL_REQUIREMENT_ROLES = frozenset().union(*DIRECT_ROLES_BY_DOMAIN.values()) | PROXY_ROLES
ANALYTE_ROLES = frozenset({"parent", "metabolite", "vector", "payload", "expression_product", "reporter", "other"})
EXPOSURE_ANALYTE_ROLES = frozenset({"parent", "metabolite", "vector", "payload"})
MODEL_D6_ROLES = {
    "human": frozenset({
        "urine_excretion", "fecal_excretion", "other_excreta", "vector_shedding",
        "soil_release", "water_release", "other_environmental_release",
    }),
    "animal": frozenset({
        "urine_excretion", "fecal_excretion", "other_excreta", "vector_shedding",
        "soil_release", "water_release", "other_environmental_release",
    }),
    "plant": frozenset({"soil_release", "water_release", "pollen_release", "other_environmental_release"}),
}
MATRIX_KINDS = frozenset({
    "blood", "plasma", "serum", "whole_organism", "target_tissue", "target_compartment",
    "off_target_tissue", "accessible_matrix", "non_target_tissue", "urine", "feces",
    "other_excreta", "shedding", "soil", "water", "pollen", "other_environmental",
})
ASSAY_KINDS = frozenset({
    "direct_formulation_quantitative", "direct_quantitative_exposure", "reporter_expression",
    "editing_efficiency", "nominal_dose", "model_output",
})
QC_COMPONENTS = frozenset({
    "calibration", "recovery", "blank_carryover", "accuracy_precision", "stability", "matrix_effect",
    "lot_preparation", "formulation_identity", "blood_contamination", "perfusion_washing",
    "tissue_recovery", "environmental_background",
})
BASE_QC_COMPONENTS = ("accuracy_precision", "blank_carryover", "calibration", "matrix_effect", "recovery", "stability")

MAX_INPUT_BYTES = 32_000_000
MAX_OUTPUT_BYTES = 64_000_000
MAX_JSON_NESTING = 128
MAX_JSON_NODES = 1_000_000
MAX_JSON_INTEGER_DIGITS = 4000
MAX_DECIMAL_DIGITS = 4000
MAX_UNITS = 128
MAX_ARMS = 128
MAX_ANALYTES = 128
MAX_MATRICES = 128
MAX_REQUIREMENTS = 256
MAX_ASSAYS = 128
MAX_QC_RECORDS = 1024
MAX_OBSERVATIONS = 8192
MAX_DOSE_RECORDS = 4096
MAX_PK_SUMMARIES = 128
MAX_LEDGER_ROWS = 4096
MAX_SCHEDULE_ASSESSMENTS = 128
MAX_OBSERVATIONS_PER_UNIT = 512
MAX_REQUIRED_COMBINATIONS = 200_000
MAX_BLOCKING_REASONS = 20_000
MAX_GAPS_RETAINED = 512
MAX_NATIVE_NUMBER = Decimal("1e300")
_EXACT_PRECISION = 16384

READINESS_KEYS = frozenset({
    "target_delivery_established", "target_cell_coverage_established", "editing_efficacy_established",
    "cosmetic_efficacy_established", "functional_rejuvenation_established", "durable_function_established",
    "clinical_safety_established", "clinical_efficacy_established", "clinical_ready",
    "intervention_authorized", "agronomic_field_efficacy_established", "ecological_safety_established",
    "environmental_release_authorized",
})
NONCLAIMS = {
    "scoped_review_only": "Measured-record completeness permits at most scoped human review; it is not delivery, cell coverage, efficacy, safety, durability, readiness, or authorization.",
    "declared_provenance_unverified": "Measured, source, identity, allocation, assay, observation, schedule, and QC declarations are inventoried, not authenticated.",
    "independent_units_only": "Serial samples, aliquots, technical repeats, images, generations, and propagules from one declared unit never increase independent-unit n.",
    "positive_findings_not_safety_or_harm": "Positive exposure, accumulation, persistence, and shedding remain visible and imply neither safety nor harm.",
    "no_pk_or_composite_inference": "No AUC, half-life, clearance rate, exposure response, risk, population prevalence, composite safety, or readiness is fitted or inferred.",
    "bounds_are_not_zero_or_absence": "Below-LOD/LOQ results are bounds, never zero, absence, clearance, or population prevalence; unknown denominators remain null.",
    "no_cross_scope_pooling": "Species, routes, analytes, matrices, organs, compartments, generations, arms, and strata are retained separately and never pooled.",
}
LIMITATIONS = (
    "Deterministic standard-library accounting of declared records only; no biological, clinical, agronomic, ecological, or PK model is run.",
    "Source-reported native PK summaries are inventoried but never replace required serial direct observations.",
    "All provenance and QC declarations remain unauthenticated; measured-looking synthetic fixtures are not biological evidence.",
    "Completeness enables at most eligible_for_scoped_human_review and never establishes efficacy, safety, readiness, or authorization.",
)


class _Issues(_empirical_core.Issues):
    def __init__(self) -> None:
        super().__init__(max_reasons=MAX_BLOCKING_REASONS)

    def add(self, code: str, message: str) -> None:
        try:
            super().add(code, message)
        except ValueError as error:
            if "exceed" in str(error):
                raise ValueError(f"blocking reasons exceed the graph-wide budget of {MAX_BLOCKING_REASONS}") from error
            raise


class _Gaps(_empirical_core.Gaps):
    def __init__(self) -> None:
        super().__init__(max_retained=MAX_GAPS_RETAINED)


class _CombinationBudget:
    def __init__(self) -> None:
        self.used = 0
        self.by_domain = {domain: 0 for domain in EMPIRICAL_DOMAINS}

    def charge(self, domain: str, count: int) -> None:
        if self.used + count > MAX_REQUIRED_COMBINATIONS:
            raise ValueError(f"required-combination graph exceeds the pre-materialization budget of {MAX_REQUIRED_COMBINATIONS}")
        self.used += count
        self.by_domain[domain] += count


def _mapping(value: Any, name: str) -> Mapping[str, Any]:
    return _empirical_core.require_mapping(value, name)


def _sequence(value: Any, name: str) -> Sequence[Any]:
    return _empirical_core.require_sequence(value, name)


def _keys(value: Mapping[str, Any], *, required: set[str], name: str) -> None:
    _empirical_core.require_keys(value, required=required, name=name)


def _text(value: Any, name: str, *, maximum: int = 200) -> str:
    return _empirical_core.require_text(value, name, maximum=maximum)


def _nullable_text(value: Any, name: str, *, maximum: int = 4000) -> str | None:
    return _empirical_core.require_nullable_text(value, name, maximum=maximum)


def _boolean(value: Any, name: str) -> bool:
    return _empirical_core.require_boolean(value, name)


def _decimal(value: Any, name: str, *, nullable: bool = False, nonnegative: bool = False, positive: bool = False) -> Decimal | None:
    return _empirical_core.require_decimal(
        value,
        name,
        nullable=nullable,
        nonnegative=nonnegative,
        positive=positive,
        max_digits=MAX_DECIMAL_DIGITS,
        max_number=MAX_NATIVE_NUMBER,
    )


def _integer(value: Any, name: str, *, nullable: bool = False, positive: bool = False) -> int | None:
    return _empirical_core.require_integer(value, name, nullable=nullable, positive=positive, max_number=MAX_NATIVE_NUMBER)


def _ids(value: Any, name: str, *, maximum: int = 512) -> list[str]:
    items = [_text(item, f"{name}[{index}]") for index, item in enumerate(_sequence(value, name))]
    if len(items) > maximum:
        raise ValueError(f"{name} exceeds {maximum} entries")
    if len(set(items)) != len(items):
        raise ValueError(f"{name} must contain unique IDs")
    return sorted(items)


def _times(value: Any, name: str) -> list[Decimal]:
    raw = _sequence(value, name)
    if len(raw) > MAX_SCHEDULE_ASSESSMENTS:
        raise ValueError(f"{name} exceeds {MAX_SCHEDULE_ASSESSMENTS} entries")
    result = [_decimal(item, f"{name}[{index}]", nonnegative=True) for index, item in enumerate(raw)]
    if len(set(result)) != len(result):
        raise ValueError(f"{name} must contain unique exact times")
    return sorted(result)


def _provenance(value: Any, name: str) -> dict[str, Any]:
    item = _mapping(value, name)
    _keys(item, required={"record_kind", "source_description", "source_locator"}, name=name)
    if item["record_kind"] not in ("measured", "synthetic", "derived", "model"):
        raise ValueError(f"{name}.record_kind must be measured, synthetic, derived, or model")
    return {
        "record_kind": item["record_kind"],
        "source_description": _text(item["source_description"], f"{name}.source_description", maximum=4000),
        "source_locator": _text(item["source_locator"], f"{name}.source_locator", maximum=4000),
    }


def _direct_flags(item: Mapping[str, Any], name: str) -> dict[str, bool]:
    return {
        "direct_empirical": _boolean(item["direct_empirical"], f"{name}.direct_empirical"),
        "direct_measurement": _boolean(item["direct_measurement"], f"{name}.direct_measurement"),
    }


def _status(value: Any, name: str) -> str:
    if value not in ("not_assessed", "insufficient", "sufficient_for_research_evidence"):
        raise ValueError(f"{name} must be not_assessed, insufficient, or sufficient_for_research_evidence")
    return value


def _design(value: Any, name: str) -> dict[str, str]:
    item = _mapping(value, name)
    _keys(item, required={"mode", "description"}, name=name)
    if item["mode"] not in ("parallel_independent", "paired_within_unit"):
        raise ValueError(f"{name}.mode must be parallel_independent or paired_within_unit")
    return {"mode": item["mode"], "description": _text(item["description"], f"{name}.description", maximum=4000)}


def load_organismal_exposure_empirical_input(path: str | Path) -> dict[str, Any]:
    """Load bounded strict UTF-8 JSON, retaining exact JSON decimal values."""
    raw = _strict_json.read_regular_bounded(path, MAX_INPUT_BYTES, "organismal-exposure empirical input")
    document = _strict_json.loads_strict_json(
        raw,
        "organismal-exposure empirical input",
        max_nesting=MAX_JSON_NESTING,
        max_nodes=MAX_JSON_NODES,
        max_int_digits=MAX_JSON_INTEGER_DIGITS,
        max_decimal_digits=MAX_DECIMAL_DIGITS,
        max_native_number=MAX_NATIVE_NUMBER,
        parse_mode="decimal",
        count_leaf_depth=True,
    )
    if not isinstance(document, dict):
        raise ValueError("organismal-exposure empirical input must be a JSON object")
    return document


def _canonical_number(value: int | float | Decimal) -> str:
    return _strict_json.canonical_number(value)


def _canonical_json(value: Any) -> bytes:
    return _strict_json.encode_canonical_json(
        value,
        ensure_ascii=False,
        indent=None,
        max_nesting=MAX_JSON_NESTING,
        label="organismal-exposure empirical report",
    )


def _json_exact_equal(left: Any, right: Any) -> bool:
    return _strict_json.json_exact_equal(left, right, max_nesting=MAX_JSON_NESTING)


def _registry(value: Any, name: str, id_field: str, maximum: int) -> list[Mapping[str, Any]]:
    raw = _sequence(value, name)
    if len(raw) > maximum:
        raise ValueError(f"{name} exceeds {maximum} entries")
    items = [_mapping(item, f"{name}[{index}]") for index, item in enumerate(raw)]
    ids = [_text(item.get(id_field), f"{name}[{index}].{id_field}") for index, item in enumerate(items)]
    if len(set(ids)) != len(ids):
        raise ValueError(f"{name} contains duplicate {id_field} values")
    return items


def _validate_registries(document: Mapping[str, Any]) -> dict[str, Any]:
    route_id = document["administration_route"]["route_id"]
    site_id = document["target_site"]["site_id"]
    units = []
    for index, unit in enumerate(_registry(document["independent_units"], "independent_units", "unit_id", MAX_UNITS)):
        name = f"independent_units[{index}]"
        _keys(unit, required={"unit_id", "stratum_id", "generation_id", "provenance", "description"}, name=name)
        units.append({
            "unit_id": unit["unit_id"], "stratum_id": _text(unit["stratum_id"], f"{name}.stratum_id"),
            "generation_id": _text(unit["generation_id"], f"{name}.generation_id"),
            "provenance": _provenance(unit["provenance"], f"{name}.provenance"),
            "description": _text(unit["description"], f"{name}.description", maximum=4000),
        })
    units.sort(key=lambda item: item["unit_id"])
    unit_ids = {item["unit_id"] for item in units}
    arms = []
    allocated = set()
    for index, arm in enumerate(_registry(document["arms"], "arms", "arm_id", MAX_ARMS)):
        name = f"arms[{index}]"
        _keys(arm, required={"arm_id", "role", "control_kind", "formulation_id", "route_id", "site_id", "unit_ids", "description"}, name=name)
        if arm["role"] not in ("treated", "comparator"):
            raise ValueError(f"{name}.role must be treated or comparator")
        if arm["route_id"] != route_id or arm["site_id"] != site_id:
            raise ValueError(f"{name} route/site must exactly match the report scope")
        if arm["role"] == "treated" and arm["control_kind"] is not None:
            raise ValueError(f"{name}.control_kind must be null for a treated arm")
        if arm["role"] == "comparator" and arm["control_kind"] not in ("matched_vehicle_route", "active_comparator"):
            raise ValueError(f"{name}.control_kind must be matched_vehicle_route or active_comparator")
        members = _ids(arm["unit_ids"], f"{name}.unit_ids", maximum=MAX_UNITS)
        if not members or any(unit_id not in unit_ids for unit_id in members):
            raise ValueError(f"{name} must reference declared independent units")
        allocated.update(members)
        arms.append({
            "arm_id": arm["arm_id"], "role": arm["role"], "control_kind": arm["control_kind"],
            "formulation_id": _text(arm["formulation_id"], f"{name}.formulation_id"),
            "route_id": arm["route_id"], "site_id": arm["site_id"], "unit_ids": members,
            "description": _text(arm["description"], f"{name}.description", maximum=4000),
        })
    if allocated != unit_ids:
        raise ValueError("every declared independent unit must be allocated to a structured arm")
    arms.sort(key=lambda item: item["arm_id"])
    analytes = []
    for index, analyte in enumerate(_registry(document["analytes"], "analytes", "analyte_id", MAX_ANALYTES)):
        name = f"analytes[{index}]"
        _keys(analyte, required={"analyte_id", "role", "systemic_required", "description"}, name=name)
        if analyte["role"] not in ANALYTE_ROLES:
            raise ValueError(f"{name}.role is unsupported")
        analytes.append({
            "analyte_id": analyte["analyte_id"], "role": analyte["role"],
            "systemic_required": _boolean(analyte["systemic_required"], f"{name}.systemic_required"),
            "description": _text(analyte["description"], f"{name}.description", maximum=4000),
        })
    analytes.sort(key=lambda item: item["analyte_id"])
    matrices = []
    for index, matrix in enumerate(_registry(document["matrices"], "matrices", "matrix_id", MAX_MATRICES)):
        name = f"matrices[{index}]"
        _keys(matrix, required={"matrix_id", "kind", "site_id", "compartment_id", "description"}, name=name)
        if matrix["kind"] not in MATRIX_KINDS:
            raise ValueError(f"{name}.kind is unsupported")
        matrices.append({
            "matrix_id": matrix["matrix_id"], "kind": matrix["kind"],
            "site_id": _nullable_text(matrix["site_id"], f"{name}.site_id", maximum=200),
            "compartment_id": _nullable_text(matrix["compartment_id"], f"{name}.compartment_id", maximum=200),
            "description": _text(matrix["description"], f"{name}.description", maximum=4000),
        })
    matrices.sort(key=lambda item: item["matrix_id"])
    requirements = []
    analyte_map = {item["analyte_id"]: item for item in analytes}
    matrix_map = {item["matrix_id"]: item for item in matrices}
    for index, requirement in enumerate(_registry(document["requirements"], "requirements", "requirement_id", MAX_REQUIREMENTS)):
        name = f"requirements[{index}]"
        _keys(requirement, required={
            "requirement_id", "domain", "role", "analyte_id", "matrix_id", "native_unit", "schedule",
            "critical", "prespecified", "recovery_required", "description",
        }, name=name)
        domain = requirement["domain"]
        if domain not in MEASUREMENT_DOMAINS or requirement["role"] not in ALL_REQUIREMENT_ROLES:
            raise ValueError(f"{name} has an unsupported native domain or role")
        if requirement["analyte_id"] not in analyte_map or requirement["matrix_id"] not in matrix_map:
            raise ValueError(f"{name} references an undeclared analyte or matrix")
        requirements.append({
            "requirement_id": requirement["requirement_id"], "domain": domain, "role": requirement["role"],
            "analyte_id": requirement["analyte_id"], "matrix_id": requirement["matrix_id"],
            "native_unit": _text(requirement["native_unit"], f"{name}.native_unit", maximum=100),
            "schedule": _times(requirement["schedule"], f"{name}.schedule"),
            "critical": _boolean(requirement["critical"], f"{name}.critical"),
            "prespecified": _boolean(requirement["prespecified"], f"{name}.prespecified"),
            "recovery_required": _boolean(requirement["recovery_required"], f"{name}.recovery_required"),
            "description": _text(requirement["description"], f"{name}.description", maximum=4000),
        })
    requirements.sort(key=lambda item: item["requirement_id"])
    assays = []
    for index, assay in enumerate(_registry(document["assays"], "assays", "assay_id", MAX_ASSAYS)):
        name = f"assays[{index}]"
        _keys(assay, required={
            "assay_id", "domain", "kind", "lot_id", "matrix_appropriate", "quantitative", "provenance",
            "direct_empirical", "direct_measurement", "description",
        }, name=name)
        if assay["domain"] not in EMPIRICAL_DOMAINS or assay["kind"] not in ASSAY_KINDS:
            raise ValueError(f"{name} has an unsupported domain or assay kind")
        lot_id = _nullable_text(assay["lot_id"], f"{name}.lot_id")
        if (assay["domain"] == D1) != (lot_id is not None):
            raise ValueError(f"{name}.lot_id is required exactly for administered-dose assays")
        assays.append({
            "assay_id": assay["assay_id"], "domain": assay["domain"], "kind": assay["kind"], "lot_id": lot_id,
            "matrix_appropriate": _boolean(assay["matrix_appropriate"], f"{name}.matrix_appropriate"),
            "quantitative": _boolean(assay["quantitative"], f"{name}.quantitative"),
            "provenance": _provenance(assay["provenance"], f"{name}.provenance"), **_direct_flags(assay, name),
            "description": _text(assay["description"], f"{name}.description", maximum=4000),
        })
    assays.sort(key=lambda item: item["assay_id"])
    return {
        "independent_units": units, "arms": arms, "analytes": analytes, "matrices": matrices,
        "requirements": requirements, "assays": assays, "unit_ids": unit_ids, "target_site_id": site_id,
        "intervention_formulation_id": document["intervention"]["formulation_id"],
    }


def _validate_qc(value: Any, registries: Mapping[str, Any]) -> list[dict[str, Any]]:
    assays = {item["assay_id"]: item for item in registries["assays"]}
    matrices = {item["matrix_id"] for item in registries["matrices"]}
    records = []
    seen = set()
    for index, qc in enumerate(_registry(value, "qc_records", "qc_id", MAX_QC_RECORDS)):
        name = f"qc_records[{index}]"
        _keys(qc, required={
            "qc_id", "assay_id", "matrix_id", "component", "status", "provenance",
            "direct_empirical", "direct_measurement", "description",
        }, name=name)
        if qc["assay_id"] not in assays or qc["component"] not in QC_COMPONENTS:
            raise ValueError(f"{name} references an undeclared assay or unsupported component")
        assay = assays[qc["assay_id"]]
        matrix_id = _nullable_text(qc["matrix_id"], f"{name}.matrix_id")
        if (assay["domain"] == D1) != (matrix_id is None):
            raise ValueError(f"{name}.matrix_id is null exactly for administered-dose QC")
        if matrix_id is not None and matrix_id not in matrices:
            raise ValueError(f"{name} references an undeclared QC matrix")
        identity = (qc["assay_id"], matrix_id, qc["component"])
        if identity in seen:
            raise ValueError(f"{name} duplicates an assay/matrix/component QC identity")
        seen.add(identity)
        if qc["status"] not in ("passed", "failed", "not_assessed", "unevaluable"):
            raise ValueError(f"{name}.status is unsupported")
        records.append({
            "qc_id": qc["qc_id"], "assay_id": qc["assay_id"], "matrix_id": matrix_id,
            "component": qc["component"], "status": qc["status"],
            "provenance": _provenance(qc["provenance"], f"{name}.provenance"), **_direct_flags(qc, name),
            "description": _text(qc["description"], f"{name}.description", maximum=4000),
        })
    records.sort(key=lambda item: item["qc_id"])
    return records


def _validate_observations(value: Any, registries: Mapping[str, Any]) -> list[dict[str, Any]]:
    units = {item["unit_id"]: item for item in registries["independent_units"]}
    arms = {item["arm_id"]: item for item in registries["arms"]}
    requirements = {item["requirement_id"]: item for item in registries["requirements"]}
    assays = {item["assay_id"]: item for item in registries["assays"]}
    records = []
    per_unit: dict[str, int] = {}
    fields = {
        "observation_id", "domain", "requirement_id", "assay_id", "unit_id", "arm_id", "generation_id",
        "measurement_kind", "scheduled_time", "actual_time", "status", "status_reason", "detection_status",
        "provenance", "direct_empirical", "direct_measurement", "native_value", "native_unit", "lod", "loq",
        "assessed_sample_count", "sampled_amount", "callable_amount", "amount_unit", "recovery_fraction",
        "mass_balance_status", "description",
    }
    for index, observation in enumerate(_registry(value, "observations", "observation_id", MAX_OBSERVATIONS)):
        name = f"observations[{index}]"
        _keys(observation, required=fields, name=name)
        requirement = requirements.get(observation["requirement_id"])
        assay = assays.get(observation["assay_id"])
        unit = units.get(observation["unit_id"])
        arm = arms.get(observation["arm_id"])
        if requirement is None or assay is None or unit is None or arm is None:
            raise ValueError(f"{name} references an undeclared requirement, assay, unit, or arm")
        if observation["domain"] != requirement["domain"] or assay["domain"] != requirement["domain"] or observation["unit_id"] not in arm["unit_ids"]:
            raise ValueError(f"{name} observation/assay domain or unit/arm allocation is inconsistent")
        if observation["generation_id"] != unit["generation_id"]:
            raise ValueError(f"{name}.generation_id must match its independent unit")
        if observation["measurement_kind"] not in ("serial_direct", "single_direct", "proxy"):
            raise ValueError(f"{name}.measurement_kind is unsupported")
        if observation["status"] not in ("measured", "not_assessed", "unevaluable", "conflicting", "unknown"):
            raise ValueError(f"{name}.status is unsupported")
        if observation["detection_status"] not in ("positive", "below_lod", "below_loq", "observed_zero", "not_applicable"):
            raise ValueError(f"{name}.detection_status is unsupported")
        native_value = _decimal(observation["native_value"], f"{name}.native_value", nullable=True, nonnegative=True)
        lod = _decimal(observation["lod"], f"{name}.lod", nullable=True, positive=True)
        loq = _decimal(observation["loq"], f"{name}.loq", nullable=True, positive=True)
        if lod is not None and loq is not None and lod > loq:
            raise ValueError(f"{name}.lod cannot exceed loq")
        detection = observation["detection_status"]
        if observation["status"] == "measured":
            if detection == "positive" and (native_value is None or native_value <= 0):
                raise ValueError(f"{name} positive detection requires a positive native value")
            if detection == "observed_zero" and native_value != 0:
                raise ValueError(f"{name} observed_zero requires an exact zero native value")
            if detection in ("below_lod", "below_loq") and native_value is not None:
                raise ValueError(f"{name} below-LOD/LOQ native_value must be null")
            if detection == "below_lod" and lod is None:
                raise ValueError(f"{name} below_lod requires a native LOD bound")
            if detection == "below_loq" and loq is None:
                raise ValueError(f"{name} below_loq requires a native LOQ bound")
            if detection == "not_applicable":
                raise ValueError(f"{name} measured status requires an explicit detection status")
        elif native_value is not None or detection != "not_applicable":
            raise ValueError(f"{name} nonmeasured status requires null value and not_applicable detection")
        sampled = _decimal(observation["sampled_amount"], f"{name}.sampled_amount", nullable=True, positive=True)
        callable_amount = _decimal(observation["callable_amount"], f"{name}.callable_amount", nullable=True, nonnegative=True)
        recovery = _decimal(observation["recovery_fraction"], f"{name}.recovery_fraction", nullable=True, nonnegative=True)
        if recovery is not None and recovery > 1:
            raise ValueError(f"{name}.recovery_fraction must be between zero and one")
        if observation["mass_balance_status"] not in ("complete", "incomplete", "not_assessed", "not_applicable"):
            raise ValueError(f"{name}.mass_balance_status is unsupported")
        native_unit = _text(observation["native_unit"], f"{name}.native_unit", maximum=100)
        if native_unit != requirement["native_unit"]:
            raise ValueError(f"{name}.native_unit must exactly match its requirement; conversion is not performed")
        amount_unit = _nullable_text(observation["amount_unit"], f"{name}.amount_unit", maximum=100)
        if (sampled is not None or callable_amount is not None) and amount_unit is None:
            raise ValueError(f"{name}.amount_unit is required with sampled/callable amounts")
        if sampled is not None and callable_amount is not None and callable_amount > sampled:
            raise ValueError(f"{name}.callable_amount cannot exceed sampled_amount in the same amount_unit")
        record = {
            "observation_id": observation["observation_id"], "domain": requirement["domain"],
            "requirement_id": observation["requirement_id"], "assay_id": observation["assay_id"],
            "unit_id": observation["unit_id"], "arm_id": observation["arm_id"], "generation_id": observation["generation_id"],
            "measurement_kind": observation["measurement_kind"],
            "scheduled_time": _decimal(observation["scheduled_time"], f"{name}.scheduled_time", nonnegative=True),
            "actual_time": _decimal(observation["actual_time"], f"{name}.actual_time", nonnegative=True),
            "status": observation["status"], "status_reason": _nullable_text(observation["status_reason"], f"{name}.status_reason"),
            "detection_status": detection, "provenance": _provenance(observation["provenance"], f"{name}.provenance"),
            **_direct_flags(observation, name), "native_value": native_value, "native_unit": native_unit,
            "lod": lod, "loq": loq,
            "assessed_sample_count": _integer(observation["assessed_sample_count"], f"{name}.assessed_sample_count", nullable=True, positive=True),
            "sampled_amount": sampled, "callable_amount": callable_amount, "amount_unit": amount_unit,
            "recovery_fraction": recovery, "mass_balance_status": observation["mass_balance_status"],
            "description": _text(observation["description"], f"{name}.description", maximum=4000),
        }
        per_unit[observation["unit_id"]] = per_unit.get(observation["unit_id"], 0) + 1
        if per_unit[observation["unit_id"]] > MAX_OBSERVATIONS_PER_UNIT:
            raise ValueError(f"observations for independent unit {observation['unit_id']} exceed {MAX_OBSERVATIONS_PER_UNIT}")
        records.append(record)
    records.sort(key=lambda item: item["observation_id"])
    return records


def _validate_dose_records(value: Any, registries: Mapping[str, Any], route_id: str, site_id: str) -> list[dict[str, Any]]:
    units = {item["unit_id"]: item for item in registries["independent_units"]}
    arms = {item["arm_id"]: item for item in registries["arms"]}
    assays = {item["assay_id"]: item for item in registries["assays"]}
    records = []
    fields = {
        "administration_id", "unit_id", "arm_id", "assay_id", "formulation_id", "lot_id", "formulation_role",
        "formulation_identity_verified", "scheduled_time", "actual_time", "route_id", "site_id", "status",
        "status_reason", "provenance", "direct_empirical", "direct_measurement", "measured_concentration",
        "concentration_unit", "administered_volume", "volume_unit", "actual_delivered_dose", "dose_unit",
        "nominal_concentration", "dose_reconciled", "description",
    }
    for index, dose in enumerate(_registry(value, "administration_records", "administration_id", MAX_DOSE_RECORDS)):
        name = f"administration_records[{index}]"
        _keys(dose, required=fields, name=name)
        assay = assays.get(dose["assay_id"])
        arm = arms.get(dose["arm_id"])
        if dose["unit_id"] not in units or arm is None or assay is None or assay["domain"] != D1:
            raise ValueError(f"{name} references an invalid unit, arm, or D1 assay")
        if dose["unit_id"] not in arm["unit_ids"] or dose["route_id"] != route_id or dose["site_id"] != site_id:
            raise ValueError(f"{name} unit allocation or route/site identity is inconsistent")
        expected_role = "intervention" if arm["role"] == "treated" else {
            "matched_vehicle_route": "matched_vehicle", "active_comparator": "active_comparator",
        }[arm["control_kind"]]
        if dose["formulation_role"] != expected_role or dose["lot_id"] != assay["lot_id"]:
            raise ValueError(f"{name} formulation role or lot identity is inconsistent")
        if dose["status"] not in ("measured", "not_assessed", "unevaluable", "conflicting", "unknown"):
            raise ValueError(f"{name}.status is unsupported")
        concentration = _decimal(dose["measured_concentration"], f"{name}.measured_concentration", nullable=True, nonnegative=True)
        volume = _decimal(dose["administered_volume"], f"{name}.administered_volume", nullable=True, positive=True)
        delivered = _decimal(dose["actual_delivered_dose"], f"{name}.actual_delivered_dose", nullable=True, nonnegative=True)
        nominal = _decimal(dose["nominal_concentration"], f"{name}.nominal_concentration", nullable=True, nonnegative=True)
        record = {
            "administration_id": dose["administration_id"], "unit_id": dose["unit_id"], "arm_id": dose["arm_id"],
            "assay_id": dose["assay_id"], "formulation_id": _text(dose["formulation_id"], f"{name}.formulation_id"),
            "lot_id": dose["lot_id"], "formulation_role": dose["formulation_role"],
            "formulation_identity_verified": _boolean(dose["formulation_identity_verified"], f"{name}.formulation_identity_verified"),
            "scheduled_time": _decimal(dose["scheduled_time"], f"{name}.scheduled_time", nonnegative=True),
            "actual_time": _decimal(dose["actual_time"], f"{name}.actual_time", nonnegative=True),
            "route_id": dose["route_id"], "site_id": dose["site_id"], "status": dose["status"],
            "status_reason": _nullable_text(dose["status_reason"], f"{name}.status_reason"),
            "provenance": _provenance(dose["provenance"], f"{name}.provenance"), **_direct_flags(dose, name),
            "measured_concentration": concentration,
            "concentration_unit": _text(dose["concentration_unit"], f"{name}.concentration_unit", maximum=100),
            "administered_volume": volume, "volume_unit": _text(dose["volume_unit"], f"{name}.volume_unit", maximum=100),
            "actual_delivered_dose": delivered, "dose_unit": _text(dose["dose_unit"], f"{name}.dose_unit", maximum=100),
            "nominal_concentration": nominal,
            "dose_reconciled": _boolean(dose["dose_reconciled"], f"{name}.dose_reconciled"),
            "description": _text(dose["description"], f"{name}.description", maximum=4000),
        }
        records.append(record)
    records.sort(key=lambda item: item["administration_id"])
    return records


def _validate_pk_summaries(value: Any, registries: Mapping[str, Any]) -> list[dict[str, Any]]:
    analytes = {item["analyte_id"] for item in registries["analytes"]}
    matrices = {item["matrix_id"] for item in registries["matrices"]}
    records = []
    for index, summary in enumerate(_registry(value, "source_pk_summaries", "summary_id", MAX_PK_SUMMARIES)):
        name = f"source_pk_summaries[{index}]"
        _keys(summary, required={
            "summary_id", "summary_kind", "analyte_id", "matrix_id", "native_value", "native_unit", "provenance", "description",
        }, name=name)
        if summary["summary_kind"] not in ("auc", "half_life", "clearance_rate", "other"):
            raise ValueError(f"{name}.summary_kind is unsupported")
        if summary["analyte_id"] not in analytes or summary["matrix_id"] not in matrices:
            raise ValueError(f"{name} references an undeclared analyte or matrix")
        records.append({
            "summary_id": summary["summary_id"], "summary_kind": summary["summary_kind"],
            "analyte_id": summary["analyte_id"], "matrix_id": summary["matrix_id"],
            "native_value": _decimal(summary["native_value"], f"{name}.native_value", nullable=True, nonnegative=True),
            "native_unit": _text(summary["native_unit"], f"{name}.native_unit", maximum=100),
            "provenance": _provenance(summary["provenance"], f"{name}.provenance"),
            "description": _text(summary["description"], f"{name}.description", maximum=4000),
        })
    records.sort(key=lambda item: item["summary_id"])
    return records


def _validate_unit_rows(value: Any, expected: set[tuple[str, str]], name: str) -> list[dict[str, Any]]:
    rows = []
    seen = set()
    raw = _sequence(value, f"{name}.units")
    if len(raw) > MAX_LEDGER_ROWS:
        raise ValueError(f"{name}.units exceeds {MAX_LEDGER_ROWS} entries")
    for index, item in enumerate(raw):
        row_name = f"{name}.units[{index}]"
        row = _mapping(item, row_name)
        _keys(row, required={"unit_id", "arm_id", "dosed", "completed", "excluded", "reason"}, name=row_name)
        pair = (row["unit_id"], row["arm_id"])
        if pair in seen:
            raise ValueError(f"{row_name} duplicates a unit/arm row")
        seen.add(pair)
        rows.append({
            "unit_id": _text(row["unit_id"], f"{row_name}.unit_id"), "arm_id": _text(row["arm_id"], f"{row_name}.arm_id"),
            "dosed": _boolean(row["dosed"], f"{row_name}.dosed"),
            "completed": _boolean(row["completed"], f"{row_name}.completed"),
            "excluded": _boolean(row["excluded"], f"{row_name}.excluded"),
            "reason": _nullable_text(row["reason"], f"{row_name}.reason"),
        })
    if seen != expected:
        raise ValueError(f"{name}.units must exactly reconcile every selected unit/arm allocation")
    rows.sort(key=lambda item: (item["arm_id"], item["unit_id"]))
    return rows


def _validate_ledger(value: Any, registries: Mapping[str, Any]) -> dict[str, Any]:
    raw = _mapping(value, "evidence_ledger")
    expected_keys = set(DOMAIN_LEDGER_KEYS.values())
    _keys(raw, required=expected_keys, name="evidence_ledger")
    arms = {item["arm_id"]: item for item in registries["arms"]}
    requirements = {item["requirement_id"]: item for item in registries["requirements"]}
    ledger = {}
    for domain in EMPIRICAL_DOMAINS:
        key = DOMAIN_LEDGER_KEYS[domain]
        name = f"evidence_ledger.{key}"
        entry = _mapping(raw[key], name)
        common = {"status", "provenance", "design", "treated_arm_ids", "comparator_arm_ids", "units", "limitations"}
        extras = {
            D1: {"required_administration_times", "nominal_regimen_text"},
            D2: {"required_requirement_ids", "requirements_prespecified"},
            D3: {"required_requirement_ids", "requirements_prespecified"},
            D4: {"required_requirement_ids", "requirements_prespecified"},
            D5: {"required_requirement_ids", "requirements_prespecified", "withdrawal_start_time", "last_administration_time", "final_horizon", "declared_common_completer_unit_ids"},
            D6: {"required_requirement_ids", "requirements_prespecified", "applicability"},
        }[domain]
        _keys(entry, required=common | extras, name=name)
        treated = _ids(entry["treated_arm_ids"], f"{name}.treated_arm_ids", maximum=MAX_ARMS)
        comparators = _ids(entry["comparator_arm_ids"], f"{name}.comparator_arm_ids", maximum=MAX_ARMS)
        selected = treated + comparators
        if any(arm_id not in arms or arms[arm_id]["role"] != "treated" for arm_id in treated):
            raise ValueError(f"{name}.treated_arm_ids references an invalid treated arm")
        if any(arm_id not in arms or arms[arm_id]["role"] != "comparator" for arm_id in comparators):
            raise ValueError(f"{name}.comparator_arm_ids references an invalid comparator arm")
        expected = {(unit_id, arm_id) for arm_id in selected for unit_id in arms[arm_id]["unit_ids"]}
        normalized = {
            "status": _status(entry["status"], f"{name}.status"),
            "provenance": _provenance(entry["provenance"], f"{name}.provenance"),
            "design": _design(entry["design"], f"{name}.design"),
            "treated_arm_ids": treated, "comparator_arm_ids": comparators,
            "units": _validate_unit_rows(entry["units"], expected, name),
            "limitations": _text(entry["limitations"], f"{name}.limitations", maximum=4000),
        }
        if domain == D1:
            normalized.update({
                "required_administration_times": _times(entry["required_administration_times"], f"{name}.required_administration_times"),
                "nominal_regimen_text": _text(entry["nominal_regimen_text"], f"{name}.nominal_regimen_text", maximum=4000),
            })
        else:
            required = _ids(entry["required_requirement_ids"], f"{name}.required_requirement_ids", maximum=MAX_REQUIREMENTS)
            if any(item not in requirements or requirements[item]["domain"] != domain for item in required):
                raise ValueError(f"{name}.required_requirement_ids must reference requirements from its own domain")
            normalized.update({
                "required_requirement_ids": required,
                "requirements_prespecified": _boolean(entry["requirements_prespecified"], f"{name}.requirements_prespecified"),
            })
        if domain == D5:
            normalized.update({
                "withdrawal_start_time": _decimal(entry["withdrawal_start_time"], f"{name}.withdrawal_start_time", nullable=True, nonnegative=True),
                "last_administration_time": _decimal(entry["last_administration_time"], f"{name}.last_administration_time", nullable=True, nonnegative=True),
                "final_horizon": _decimal(entry["final_horizon"], f"{name}.final_horizon", nullable=True, positive=True),
                "declared_common_completer_unit_ids": _ids(entry["declared_common_completer_unit_ids"], f"{name}.declared_common_completer_unit_ids", maximum=MAX_UNITS),
            })
        if domain == D6:
            applicability = _mapping(entry["applicability"], f"{name}.applicability")
            _keys(applicability, required={"excreta", "shedding", "environmental_release", "rationale"}, name=f"{name}.applicability")
            normalized["applicability"] = {
                "excreta": _boolean(applicability["excreta"], f"{name}.applicability.excreta"),
                "shedding": _boolean(applicability["shedding"], f"{name}.applicability.shedding"),
                "environmental_release": _boolean(applicability["environmental_release"], f"{name}.applicability.environmental_release"),
                "rationale": _text(applicability["rationale"], f"{name}.applicability.rationale", maximum=4000),
            }
        ledger[key] = normalized
    return ledger


def _selected_groups(entry: Mapping[str, Any], registries: Mapping[str, Any]) -> list[dict[str, Any]]:
    arms = {item["arm_id"]: item for item in registries["arms"]}
    units = {item["unit_id"]: item for item in registries["independent_units"]}
    groups = []
    for arm_id in entry["treated_arm_ids"] + entry["comparator_arm_ids"]:
        by_cohort: dict[tuple[str, str], list[str]] = {}
        for unit_id in arms[arm_id]["unit_ids"]:
            unit = units[unit_id]
            by_cohort.setdefault((unit["stratum_id"], unit["generation_id"]), []).append(unit_id)
        for (stratum_id, generation_id), unit_ids in by_cohort.items():
            groups.append({
                "arm_id": arm_id, "stratum_id": stratum_id, "generation_id": generation_id,
                "unit_ids": sorted(unit_ids),
            })
    return sorted(groups, key=lambda item: (item["arm_id"], item["stratum_id"], item["generation_id"]))


def _unit_row_map(entry: Mapping[str, Any]) -> dict[tuple[str, str], Mapping[str, Any]]:
    return {(row["unit_id"], row["arm_id"]): row for row in entry["units"]}


def _required_qc_components(assay: Mapping[str, Any], matrix: Mapping[str, Any] | None = None) -> tuple[str, ...]:
    components = list(BASE_QC_COMPONENTS)
    if assay["domain"] == D1:
        components.extend(("formulation_identity", "lot_preparation"))
    if matrix is not None and assay["domain"] in (D3, D4, D5) and matrix["kind"] in (
        "target_tissue", "target_compartment", "off_target_tissue", "non_target_tissue",
    ):
        components.extend(("blood_contamination", "perfusion_washing", "tissue_recovery"))
    if matrix is not None and assay["domain"] == D6 and matrix["kind"] in ("soil", "water", "pollen", "other_environmental"):
        components.append("environmental_background")
    return tuple(sorted(components))


def _qc_issues(
    assay: Mapping[str, Any],
    matrix: Mapping[str, Any] | None,
    qc_by_assay: Mapping[tuple[str, str | None], list[Mapping[str, Any]]],
) -> list[tuple[str, str]]:
    issues = []
    matrix_id = matrix["matrix_id"] if matrix is not None else None
    scope = f"assay {assay['assay_id']} / matrix {matrix_id}"
    records = {item["component"]: item for item in qc_by_assay.get((assay["assay_id"], matrix_id), [])}
    for component in _required_qc_components(assay, matrix):
        record = records.get(component)
        if record is None:
            issues.append(("missing_assay_qc", f"{scope} lacks required {component} QC."))
            continue
        if record["status"] != "passed":
            issues.append(("qc_not_passed", f"{scope} has {record['status']} {component} QC."))
        if record["provenance"]["record_kind"] != "measured" or not record["direct_empirical"] or not record["direct_measurement"]:
            issues.append(("nonmeasured_qc", f"{scope} {component} QC is not direct measured-provenance evidence."))
    return issues


def _record_provenance_issues(record: Mapping[str, Any], unit: Mapping[str, Any], assay: Mapping[str, Any], label: str) -> list[tuple[str, str]]:
    issues = []
    for kind, item in (("record", record), ("independent unit", unit), ("assay", assay)):
        if item["provenance"]["record_kind"] != "measured":
            issues.append(("nonmeasured_provenance", f"{label} {kind} provenance is {item['provenance']['record_kind']}, not measured."))
    if not record["direct_empirical"] or not record["direct_measurement"]:
        issues.append(("not_direct_measurement", f"{label} is proxy/inferred rather than direct empirical measurement."))
    if not assay["direct_empirical"] or not assay["direct_measurement"]:
        issues.append(("assay_not_direct", f"{label} assay is not a direct empirical measurement assay."))
    return issues


def _evaluate_dose(
    dose: Mapping[str, Any],
    registries: Mapping[str, Any],
    qc_by_assay: Mapping[tuple[str, str | None], list[Mapping[str, Any]]],
    unit_row: Mapping[str, Any],
) -> tuple[str, list[tuple[str, str]]]:
    label = f"Administration {dose['administration_id']}"
    units = {item["unit_id"]: item for item in registries["independent_units"]}
    assays = {item["assay_id"]: item for item in registries["assays"]}
    arms = {item["arm_id"]: item for item in registries["arms"]}
    assay = assays[dose["assay_id"]]
    arm = arms[dose["arm_id"]]
    issues = _record_provenance_issues(dose, units[dose["unit_id"]], assay, label)
    scoped_formulation = registries["intervention_formulation_id"]
    if (
        dose["formulation_id"] != arm["formulation_id"]
        or (arm["role"] == "treated" and arm["formulation_id"] != scoped_formulation)
        or (arm["role"] == "comparator" and arm["formulation_id"] == scoped_formulation)
    ):
        issues.append(("formulation_scope_mismatch", f"{label} formulation identity is not bound consistently to its scoped arm and intervention."))
    issues.extend(_qc_issues(assay, None, qc_by_assay))
    if dose["status"] != "measured":
        issues.append(("dose_not_measured", f"{label} status is {dose['status']}."))
    if not assay["quantitative"] or assay["kind"] != "direct_formulation_quantitative":
        issues.append(("nominal_or_proxy_dose", f"{label} lacks a direct quantitative formulation assay."))
    if not dose["formulation_identity_verified"]:
        issues.append(("formulation_identity_unverified", f"{label} formulation identity is not directly verified."))
    if dose["scheduled_time"] != dose["actual_time"]:
        issues.append(("actual_dosing_time_mismatch", f"{label} actual dosing time differs from its prescribed time."))
    if not unit_row["dosed"] or not unit_row["completed"] or unit_row["excluded"]:
        issues.append(("treated_unit_accounting", f"{label} unit is not a dosed, nonexcluded completer."))
    delivered = dose["actual_delivered_dose"]
    if arm["role"] == "treated" and delivered is not None and delivered <= 0:
        issues.append(("nonpositive_intervention_dose", f"{label} treated intervention administration lacks a positive actual delivered active dose."))
    if arm["control_kind"] == "active_comparator" and delivered is not None and delivered <= 0:
        issues.append(("nonpositive_active_comparator_dose", f"{label} active comparator administration lacks a positive actual delivered active dose."))
    if arm["control_kind"] == "matched_vehicle_route" and (
        (delivered is not None and delivered != 0)
        or (dose["measured_concentration"] is not None and dose["measured_concentration"] != 0)
    ):
        issues.append(("vehicle_contains_active_intervention", f"{label} matched vehicle/route control contains a nonzero active intervention dose."))
    values = (dose["measured_concentration"], dose["administered_volume"], dose["actual_delivered_dose"])
    if any(value is None for value in values):
        issues.append(("actual_dose_unavailable", f"{label} lacks measured concentration, volume, or actual delivered dose."))
    else:
        expected_unit = f"{dose['dose_unit']}/{dose['volume_unit']}"
        if dose["concentration_unit"] != expected_unit:
            issues.append(("dose_unit_mismatch", f"{label} concentration unit is incompatible with native dose/volume units."))
        with localcontext() as context:
            context.prec = _EXACT_PRECISION
            context.Emin = -100000
            context.Emax = 100000
            expected = dose["measured_concentration"] * dose["administered_volume"]
        if not expected.is_finite() or len(expected.as_tuple().digits) > MAX_DECIMAL_DIGITS or expected.copy_abs() > MAX_NATIVE_NUMBER:
            issues.append(("unrepresentable_dose_arithmetic", f"{label} exact delivered-dose product exceeds the native digit bound."))
        elif expected != dose["actual_delivered_dose"] or not dose["dose_reconciled"]:
            issues.append(("delivered_dose_reconciliation", f"{label} actual delivered dose does not exactly equal concentration times volume."))
    if not issues:
        return "measured_declared", []
    if dose["provenance"]["record_kind"] == "synthetic":
        return "synthetic_declared", issues
    if dose["provenance"]["record_kind"] in ("derived", "model"):
        return "inferred_only", issues
    return "insufficient", issues


def _evaluate_observation(
    observation: Mapping[str, Any],
    registries: Mapping[str, Any],
    qc_by_assay: Mapping[tuple[str, str | None], list[Mapping[str, Any]]],
    unit_row: Mapping[str, Any],
    model_class: str,
) -> tuple[str, list[tuple[str, str]]]:
    label = f"Observation {observation['observation_id']}"
    requirement = next(item for item in registries["requirements"] if item["requirement_id"] == observation["requirement_id"])
    matrix = next(item for item in registries["matrices"] if item["matrix_id"] == requirement["matrix_id"])
    analyte = next(item for item in registries["analytes"] if item["analyte_id"] == requirement["analyte_id"])
    unit = next(item for item in registries["independent_units"] if item["unit_id"] == observation["unit_id"])
    assay = next(item for item in registries["assays"] if item["assay_id"] == observation["assay_id"])
    domain = requirement["domain"]
    role = requirement["role"]
    issues = _record_provenance_issues(observation, unit, assay, label)
    issues.extend(_qc_issues(assay, matrix, qc_by_assay))
    if observation["status"] != "measured":
        issues.append(("observation_not_measured", f"{label} remains {observation['status']}: {observation['status_reason'] or 'no reason declared'}."))
    if observation["measurement_kind"] == "proxy" or not assay["quantitative"] or not assay["matrix_appropriate"]:
        issues.append(("proxy_or_matrix_inappropriate", f"{label} is proxy, nonquantitative, or matrix-inappropriate."))
    if assay["kind"] not in ("direct_quantitative_exposure", "direct_formulation_quantitative"):
        issues.append(("proxy_assay_cannot_substitute", f"{label} uses {assay['kind']}, which cannot satisfy direct exposure."))
    if role not in DIRECT_ROLES_BY_DOMAIN[domain]:
        issues.append(("proxy_role_cannot_substitute", f"{label} role {role} cannot substitute for the native direct domain role."))
    elif analyte["role"] not in EXPOSURE_ANALYTE_ROLES:
        issues.append(("incompatible_exposure_analyte", f"{label} uses {analyte['role']}; a protocol-declared parent, metabolite, vector, or payload analyte is required."))
    detection = observation["detection_status"]
    value = observation["native_value"]
    if detection == "observed_zero" and (observation["lod"] is not None or observation["loq"] is not None):
        issues.append(("observed_zero_with_detection_bound", f"{label} cannot be an unbounded observed zero while LOD/LOQ bounds are declared."))
    if detection == "positive" and value is not None:
        if observation["lod"] is not None and value < observation["lod"]:
            issues.append(("positive_below_lod", f"{label} positive value is below its exact LOD and cannot satisfy direct quantitative exposure."))
        if observation["loq"] is not None and value < observation["loq"]:
            issues.append(("positive_below_loq", f"{label} positive value is below its exact LOQ and cannot satisfy direct quantitative exposure."))
    if observation["scheduled_time"] != observation["actual_time"]:
        issues.append(("actual_sampling_time_mismatch", f"{label} actual sampling time differs from the exact prespecified time."))
    if not unit_row["dosed"] or not unit_row["completed"] or unit_row["excluded"]:
        issues.append(("unit_not_common_completer", f"{label} unit is not a dosed, nonexcluded declared completer."))
    if observation["assessed_sample_count"] is None or observation["sampled_amount"] is None or observation["callable_amount"] is None:
        issues.append(("unknown_or_inadequate_denominator", f"{label} has unknown assessed, sampled, or callable denominators; null is not zero."))
    if domain == D2:
        if model_class == "plant":
            if role != "plant_whole_organism_burden" or matrix["kind"] != "whole_organism":
                issues.append(("plant_whole_organism_subgate", f"{label} does not use the separate plant whole-organism burden branch."))
        else:
            expected_role = {
                "parent": "systemic_parent", "metabolite": "systemic_metabolite", "vector": "systemic_vector", "payload": "systemic_payload",
            }.get(analyte["role"])
            if matrix["kind"] not in ("blood", "plasma", "serum") or role != expected_role:
                issues.append(("systemic_matrix_or_analyte_mismatch", f"{label} does not match the protocol-declared systemic matrix and explicit analyte role."))
    elif domain == D3:
        if matrix["site_id"] is None or matrix["site_id"] != registries["target_site_id"]:
            issues.append(("target_site_identity", f"{label} lacks coherent target-site identity."))
        if role == "target_tissue_concentration":
            valid = matrix["kind"] == "target_tissue"
        elif role == "target_compartment_vector_burden":
            valid = matrix["kind"] == "target_compartment" and analyte["role"] == "vector"
        else:
            valid = matrix["kind"] == "target_compartment" and analyte["role"] == "payload"
        if not valid or matrix["compartment_id"] is None and matrix["kind"] == "target_compartment":
            issues.append(("target_matrix_or_analyte_mismatch", f"{label} cannot establish target-tissue/compartment exposure with this matrix/analyte role."))
    elif domain == D4:
        expected = {"animal": "off_target_tissue", "human": "accessible_matrix", "plant": "non_target_tissue"}[model_class]
        if role != "off_target_matrix_burden" or matrix["kind"] != expected:
            issues.append(("model_specific_off_target_matrix", f"{label} does not use the {model_class} off-target surveillance branch."))
    elif domain == D5:
        matrix_kind = matrix["kind"]
        if matrix_kind in ("target_tissue", "target_compartment"):
            valid_matrix = (
                matrix["site_id"] == registries["target_site_id"]
                and (matrix_kind == "target_tissue" or matrix["compartment_id"] is not None)
            )
        else:
            allowed_matrices = {
                "human": {"blood", "plasma", "serum", "accessible_matrix"},
                "animal": {"blood", "plasma", "serum", "off_target_tissue"},
                "plant": {"whole_organism", "non_target_tissue"},
            }[model_class]
            valid_matrix = matrix_kind in allowed_matrices
        if not valid_matrix:
            issues.append((
                "model_specific_persistence_matrix",
                f"{label} does not use a {model_class}-compatible systemic, whole-organism, declared-target, or off-target persistence matrix.",
            ))
    elif domain == D6:
        expected_matrix = {
            "urine_excretion": "urine", "fecal_excretion": "feces", "other_excreta": "other_excreta",
            "vector_shedding": "shedding", "soil_release": "soil", "water_release": "water",
            "pollen_release": "pollen", "other_environmental_release": "other_environmental",
        }.get(role)
        if matrix["kind"] != expected_matrix:
            issues.append(("release_matrix_mismatch", f"{label} excreta/shedding/environmental matrix does not match its role."))
        if role not in MODEL_D6_ROLES[model_class]:
            issues.append(("model_specific_release_matrix", f"{label} role/matrix is not compatible with the {model_class} release model."))
        if observation["recovery_fraction"] is None:
            issues.append(("recovery_unknown", f"{label} recovery/mass balance is unknown; recovery_required cannot waive native recovery."))
            if observation["mass_balance_status"] == "complete":
                issues.append(("complete_mass_balance_without_recovery", f"{label} declares complete mass balance with null recovery."))
        if observation["mass_balance_status"] not in ("complete", "incomplete"):
            issues.append(("mass_balance_not_measured", f"{label} lacks measured native recovery/mass-balance accounting."))
    if not issues:
        if observation["detection_status"] in ("below_lod", "below_loq"):
            return "measured_bound_declared", []
        return "measured_declared", []
    if observation["provenance"]["record_kind"] == "synthetic":
        return "synthetic_declared", issues
    if observation["provenance"]["record_kind"] in ("derived", "model"):
        return "inferred_only", issues
    return "insufficient", issues


def _group_label(group: Mapping[str, Any]) -> str:
    return f"arm {group['arm_id']} / stratum {group['stratum_id']} / generation {group['generation_id']}"


def _design_issues(entry: Mapping[str, Any], groups: Sequence[Mapping[str, Any]], label: str, issues: _Issues) -> None:
    if not entry["treated_arm_ids"] or not entry["comparator_arm_ids"]:
        issues.add("missing_selected_arms", f"{label} must select treated and matched vehicle/route comparator arms.")
        return
    if entry["design"]["mode"] == "parallel_independent":
        allocated = set()
        for group in groups:
            overlap = allocated.intersection(group["unit_ids"])
            if overlap:
                issues.add("parallel_allocation_not_disjoint", f"{label} parallel arms share independent units: {sorted(overlap)}.")
            allocated.update(group["unit_ids"])
    treated_strata = sorted({(group["stratum_id"], group["generation_id"]) for group in groups if group["arm_id"] in entry["treated_arm_ids"]})
    comparator_strata = sorted({(group["stratum_id"], group["generation_id"]) for group in groups if group["arm_id"] in entry["comparator_arm_ids"]})
    if treated_strata != comparator_strata:
        issues.add("unmatched_arm_strata", f"{label} treated and comparator arms do not have matched stratum/generation cohorts.")
    if entry["design"]["mode"] == "paired_within_unit":
        treated_allocations = [unit_id for group in groups if group["arm_id"] in entry["treated_arm_ids"] for unit_id in group["unit_ids"]]
        comparator_allocations = [unit_id for group in groups if group["arm_id"] in entry["comparator_arm_ids"] for unit_id in group["unit_ids"]]
        treated_units = sorted(set(treated_allocations))
        comparator_units = sorted(set(comparator_allocations))
        if (
            treated_units != comparator_units
            or len(treated_allocations) != len(treated_units)
            or len(comparator_allocations) != len(comparator_units)
        ):
            issues.add("paired_allocation_mismatch", f"{label} paired design requires exactly one identical within-unit treated/comparator allocation.")


def _gate_status(entry: Mapping[str, Any], root_kind: str, issues: _Issues) -> str:
    if entry["status"] == "not_assessed":
        return "not_assessed"
    if entry["status"] == "insufficient":
        return "insufficient"
    kind = root_kind if root_kind != "measured" else entry["provenance"]["record_kind"]
    if kind == "synthetic":
        return "synthetic_only"
    if kind in ("derived", "model"):
        return "inferred_only"
    return "measured_complete_for_research_evidence" if not issues.reasons else "insufficient"


def _base_issues(entry: Mapping[str, Any], label: str, root_kind: str, issues: _Issues) -> None:
    kind = root_kind if root_kind != "measured" else entry["provenance"]["record_kind"]
    if kind != "measured":
        issues.add("nonmeasured_domain_provenance", f"{label} has {kind} root/domain provenance, not measured provenance.")
    if entry["status"] == "not_assessed":
        issues.add("not_assessed", f"{label} is not_assessed; missing evidence remains unknown.")
    elif entry["status"] == "insufficient":
        issues.add("declared_insufficient", f"{label} is declared insufficient; attempted weak evidence is not complete.")
    if _domain_prespecified(entry) is False:
        issues.add("not_prespecified", f"{label} requirements/schedule are not prespecified.")


def _domain_prespecified(entry: Mapping[str, Any]) -> bool:
    return entry.get("requirements_prespecified", True)


def _domain_gate(
    domain: str,
    root_kind: str,
    document: Mapping[str, Any],
    registries: Mapping[str, Any],
    ledger: Mapping[str, Any],
    observation_eligibility: Mapping[str, tuple[str, list[tuple[str, str]]]],
    dose_eligibility: Mapping[str, tuple[str, list[tuple[str, str]]]],
    budget: _CombinationBudget,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    key = DOMAIN_LEDGER_KEYS[domain]
    entry = ledger[key]
    label = domain
    issues = _Issues()
    gaps = _Gaps()
    _base_issues(entry, label, root_kind, issues)
    groups = _selected_groups(entry, registries)
    _design_issues(entry, groups, label, issues)
    declared_treated = {item["arm_id"] for item in registries["arms"] if item["role"] == "treated"}
    if set(entry["treated_arm_ids"]) != declared_treated:
        issues.add("unselected_treated_arm", f"{label} must include every declared treated arm in its validated scope.")
    observations_by_key: dict[tuple[str, str, str, Decimal], list[Mapping[str, Any]]] = {}
    for observation in document["observations"]:
        if observation["domain"] == domain:
            observations_by_key.setdefault(
                (observation["requirement_id"], observation["arm_id"], observation["unit_id"], observation["scheduled_time"]), []
            ).append(observation)
    doses_by_key: dict[tuple[str, str, Decimal], list[Mapping[str, Any]]] = {}
    for dose in document["administration_records"]:
        doses_by_key.setdefault((dose["arm_id"], dose["unit_id"], dose["scheduled_time"]), []).append(dose)
    requirements = {item["requirement_id"]: item for item in registries["requirements"]}
    required_ids = entry.get("required_requirement_ids", [])
    required = [requirements[item] for item in required_ids]
    if domain in MEASUREMENT_DOMAINS:
        analytes = {item["analyte_id"]: item for item in registries["analytes"]}
        for item in registries["requirements"]:
            if item["domain"] == domain and item["role"] in DIRECT_ROLES_BY_DOMAIN[domain]:
                analyte = analytes[item["analyte_id"]]
                if analyte["role"] not in EXPOSURE_ANALYTE_ROLES:
                    issues.add("incompatible_exposure_analyte", f"{label} requirement {item['requirement_id']} uses incompatible {analyte['role']} analyte {analyte['analyte_id']}.")
    cohort_rows = []
    common_map = []
    required_combinations = 0
    if domain == D1:
        if not entry["required_administration_times"]:
            issues.add("missing_administration_schedule", f"{label} has no actual-dosing schedule to reconcile.")
        for arm in registries["arms"]:
            if (
                (arm["role"] == "treated" and arm["formulation_id"] != registries["intervention_formulation_id"])
                or (arm["role"] == "comparator" and arm["formulation_id"] == registries["intervention_formulation_id"])
            ):
                issues.add("formulation_scope_mismatch", f"{label} arm {arm['arm_id']} formulation is not structurally bound to the scoped intervention/comparator role.")
        selected_arms = set(entry["treated_arm_ids"] + entry["comparator_arm_ids"])
        required_times = set(entry["required_administration_times"])
        dose_arms = {item["arm_id"]: item for item in registries["arms"]}
        for dose in document["administration_records"]:
            arm = dose_arms[dose["arm_id"]]
            if dose["formulation_id"] != arm["formulation_id"]:
                issues.add("formulation_scope_mismatch", f"{label} administration {dose['administration_id']} formulation differs from its scoped arm.")
            delivered = dose["actual_delivered_dose"]
            if arm["role"] == "treated" and delivered is not None and delivered <= 0:
                issues.add("nonpositive_intervention_dose", f"{label} administration {dose['administration_id']} has no positive delivered active dose.")
            if arm["control_kind"] == "active_comparator" and delivered is not None and delivered <= 0:
                issues.add("nonpositive_active_comparator_dose", f"{label} administration {dose['administration_id']} has no positive active comparator dose.")
            if arm["control_kind"] == "matched_vehicle_route" and (
                (delivered is not None and delivered != 0)
                or (dose["measured_concentration"] is not None and dose["measured_concentration"] != 0)
            ):
                issues.add("vehicle_contains_active_intervention", f"{label} matched vehicle administration {dose['administration_id']} has an active intervention dose.")
            if (dose["arm_id"] in declared_treated or dose["arm_id"] in selected_arms) and (
                dose["scheduled_time"] not in required_times or dose["actual_time"] not in required_times
            ):
                issues.add("unscheduled_administration_record", f"{label} administration {dose['administration_id']} is outside the exact prespecified dosing schedule.")
    elif not required and not (domain == D6 and not any(entry["applicability"][key] for key in ("excreta", "shedding", "environmental_release"))):
        issues.add("missing_required_measurements", f"{label} declares no required direct measurements.")
    if domain != D1:
        for observation in document["observations"]:
            if observation["domain"] != domain:
                continue
            requirement = requirements[observation["requirement_id"]]
            detection = observation["detection_status"]
            value = observation["native_value"]
            if detection == "observed_zero" and (observation["lod"] is not None or observation["loq"] is not None):
                issues.add("observed_zero_with_detection_bound", f"{label} observation {observation['observation_id']} combines observed zero with LOD/LOQ bounds.")
            if detection == "positive" and value is not None:
                if observation["lod"] is not None and value < observation["lod"]:
                    issues.add("positive_below_lod", f"{label} observation {observation['observation_id']} is positive below its exact LOD.")
                if observation["loq"] is not None and value < observation["loq"]:
                    issues.add("positive_below_loq", f"{label} observation {observation['observation_id']} is positive below its exact LOQ.")
            observed_times = (observation["scheduled_time"], observation["actual_time"])
            if any(time not in requirement["schedule"] for time in observed_times):
                issues.add("unscheduled_observation", f"{label} observation {observation['observation_id']} is outside its requirement's exact prespecified schedule.")
            final_horizon = entry.get("final_horizon")
            if domain == D5 and final_horizon is not None and any(time > final_horizon for time in observed_times):
                issues.add("post_final_observation", f"{label} observation {observation['observation_id']} occurs after the exact final horizon.")
    for item in required:
        if not item["schedule"]:
            issues.add("empty_requirement_schedule", f"{label} requirement {item['requirement_id']} has an empty schedule and cannot create evidence.")
        if domain in (D2, D3) and len(item["schedule"]) < 2:
            issues.add("serial_measurements_required", f"{label} requirement {item['requirement_id']} needs serial direct concentration/burden observations.")
    if domain in (D2, D3, D4, D5):
        if any(not item["prespecified"] for item in required):
            issues.add("not_prespecified", f"{label} contains a non-prespecified requirement.")
    if domain == D2:
        if document["model_class"] == "plant":
            if not any(item["role"] == "plant_whole_organism_burden" for item in required):
                issues.add("missing_plant_whole_organism_burden", f"{label} lacks the separate plant whole-organism burden subgate.")
        else:
            systemic_analytes = {item["analyte_id"]: item for item in registries["analytes"] if item["systemic_required"]}
            for analyte_id, analyte in systemic_analytes.items():
                role = f"systemic_{analyte['role']}"
                if not any(item["analyte_id"] == analyte_id and item["role"] == role for item in required):
                    issues.add("missing_required_systemic_analyte", f"{label} lacks required serial systemic measurement for {analyte_id} ({role}).")
    if domain == D3 and not any(item["role"] in D3_DIRECT_ROLES for item in required):
        issues.add("missing_direct_target_exposure", f"{label} has no direct target-tissue/compartment exposure requirement.")
    if domain == D4:
        declared_critical = [item for item in registries["requirements"] if item["domain"] == D4 and item["critical"]]
        if not declared_critical:
            issues.add("missing_critical_off_target_matrix", f"{label} omits every critical non-target compartment/matrix.")
        for item in declared_critical:
            if item["requirement_id"] not in required_ids:
                issues.add("critical_off_target_not_selected", f"{label} declared critical requirement {item['requirement_id']} is not selected.")
            if not item["prespecified"]:
                issues.add("critical_off_target_not_prespecified", f"{label} declared critical requirement {item['requirement_id']} is not prespecified.")
    if domain == D5:
        primary_pairs = {
            (item["analyte_id"], item["matrix_id"])
            for primary_domain in (D2, D3) for item in registries["requirements"]
            if item["domain"] == primary_domain and item["role"] in DIRECT_ROLES_BY_DOMAIN[primary_domain]
        }
        persistence_pairs = {
            (item["analyte_id"], item["matrix_id"]) for item in required
            if item["role"] in D5_DIRECT_ROLES
        }
        for analyte_id, matrix_id in sorted(primary_pairs - persistence_pairs):
            issues.add("missing_persistence_scope", f"{label} lacks persistence for primary exposure analyte {analyte_id} and matrix {matrix_id}.")
        treated_actual_times = [
            dose["actual_time"] for dose in document["administration_records"]
            if dose["arm_id"] in declared_treated
        ]
        actual_first = min(treated_actual_times) if treated_actual_times else None
        actual_last = max(treated_actual_times) if treated_actual_times else None
        withdrawal = entry["withdrawal_start_time"]
        if withdrawal is None or actual_last is None or withdrawal != actual_last or entry["last_administration_time"] != actual_last:
            issues.add("withdrawal_not_exact_last_administration", f"{label} withdrawal_start and declared last administration must exactly equal the actual final dose time.")
        final = entry["final_horizon"]
        if final is None or withdrawal is None or final <= withdrawal:
            issues.add("invalid_final_horizon", f"{label} final horizon must be after exact withdrawal/last administration.")
        for item in required:
            schedule = item["schedule"]
            post = [time for time in schedule if withdrawal is not None and time > withdrawal]
            declining = [
                time for time in schedule
                if actual_first is not None and withdrawal is not None
                and actual_first < time < withdrawal and time not in treated_actual_times
            ]
            if not declining:
                issues.add("missing_declining_phase", f"{label} requirement {item['requirement_id']} lacks a prespecified declining-phase measurement.")
            if len(post) < 2 or final is None or final not in post or max(schedule, default=None) != final:
                issues.add("post_cessation_schedule", f"{label} requirement {item['requirement_id']} needs at least two post-cessation measurements including the exact final horizon.")
    if domain == D6:
        matrices = {item["matrix_id"]: item for item in registries["matrices"]}
        for item in registries["requirements"]:
            if item["domain"] != D6:
                continue
            expected_matrix = {
                "urine_excretion": "urine", "fecal_excretion": "feces", "other_excreta": "other_excreta",
                "vector_shedding": "shedding", "soil_release": "soil", "water_release": "water",
                "pollen_release": "pollen", "other_environmental_release": "other_environmental",
            }.get(item["role"])
            if matrices[item["matrix_id"]]["kind"] != expected_matrix:
                issues.add("release_matrix_mismatch", f"{label} requirement {item['requirement_id']} role and matrix are incompatible.")
            if item["role"] not in MODEL_D6_ROLES[document["model_class"]]:
                issues.add("model_specific_release_matrix", f"{label} requirement {item['requirement_id']} is incompatible with the {document['model_class']} model.")
        for observation in document["observations"]:
            if observation["domain"] == D6 and observation["recovery_fraction"] is None:
                issues.add("recovery_unknown", f"{label} observation {observation['observation_id']} lacks numeric recovery.")
                if observation["mass_balance_status"] == "complete":
                    issues.add("complete_mass_balance_without_recovery", f"{label} observation {observation['observation_id']} declares complete mass balance with null recovery.")
        triggers = document["administration_route"]["release_triggers"]
        applicability = entry["applicability"]
        for trigger in ("excreta", "shedding", "environmental_release"):
            if applicability[trigger] != triggers[trigger]:
                issues.add("applicability_mismatch", f"{label} {trigger} applicability does not match route/model triggers.")
            if triggers[trigger]:
                roles = {
                    "excreta": {"urine_excretion", "fecal_excretion", "other_excreta"},
                    "shedding": {"vector_shedding"},
                    "environmental_release": {"soil_release", "water_release", "pollen_release", "other_environmental_release"},
                }[trigger]
                if not any(item["role"] in roles for item in required):
                    issues.add("applicable_measurements_missing", f"{label} is applicable for {trigger}; rationale cannot replace required measurements.")
        release_occurrences = [item for item in document["observations"] if item["domain"] == D6]
        if not any(applicability[key] for key in ("excreta", "shedding", "environmental_release")) and (required or release_occurrences):
            issues.add(
                "applicability_occurrence_mismatch",
                f"{label} declares every release scope inapplicable but retains {len(required)} selected requirement(s) and "
                f"{len(release_occurrences)} observation occurrence(s); an all-inapplicable rationale contradicts selected release evidence.",
            )
    for group in groups:
        eligible_by_requirement = (
            {"administered_dose": set()} if domain == D1
            else {item["requirement_id"]: set() for item in required}
        )
        if domain == D1:
            combinations = len(group["unit_ids"]) * len(entry["required_administration_times"])
        else:
            combinations = sum(len(item["schedule"]) for item in required) * len(group["unit_ids"])
        budget.charge(domain, combinations)
        required_combinations += combinations
        for unit_id in group["unit_ids"]:
            if domain == D1:
                unit_ok = True
                for time in entry["required_administration_times"]:
                    matches = doses_by_key.get((group["arm_id"], unit_id, time), [])
                    if len(matches) != 1:
                        unit_ok = False
                        code = "missing_actual_dose_record" if not matches else "duplicate_or_conflicting_dose_record"
                        issues.add(code, f"{label} {_group_label(group)} unit {unit_id} has {len(matches)} records at exact time {time}.")
                        gaps.add({"arm_id": group["arm_id"], "unit_id": unit_id, "time": time, "code": code})
                        continue
                    _, record_issues = dose_eligibility[matches[0]["administration_id"]]
                    for code, message in record_issues:
                        issues.add(code, message)
                    if record_issues:
                        unit_ok = False
                if unit_ok:
                    eligible_by_requirement["administered_dose"].add(unit_id)
            else:
                for item in required:
                    unit_ok = True
                    for time in item["schedule"]:
                        matches = observations_by_key.get((item["requirement_id"], group["arm_id"], unit_id, time), [])
                        if len(matches) != 1:
                            unit_ok = False
                            code = "missing_required_observation" if not matches else "duplicate_serial_or_technical_repeat"
                            issues.add(code, f"{label} {_group_label(group)} unit {unit_id} requirement {item['requirement_id']} has {len(matches)} observations at exact time {time}; repeats do not increase n.")
                            gaps.add({
                                "arm_id": group["arm_id"], "stratum_id": group["stratum_id"], "generation_id": group["generation_id"],
                                "unit_id": unit_id, "requirement_id": item["requirement_id"], "time": time, "code": code,
                            })
                            continue
                        _, record_issues = observation_eligibility[matches[0]["observation_id"]]
                        for code, message in record_issues:
                            issues.add(code, message)
                        if record_issues:
                            unit_ok = False
                    if unit_ok:
                        eligible_by_requirement[item["requirement_id"]].add(unit_id)
        keys = list(eligible_by_requirement)
        common = set(group["unit_ids"]) if not keys else set.intersection(*(eligible_by_requirement[item] for item in keys))
        if domain == D1:
            common = eligible_by_requirement.get("administered_dose", set())
        if len(common) < 2:
            issues.add("insufficient_independent_units", f"{label} {_group_label(group)} has {len(common)} measured-provenance common independent completers; at least two are required.")
        cohort_rows.append({
            **{field: group[field] for field in ("arm_id", "stratum_id", "generation_id")},
            "declared_unit_ids": group["unit_ids"], "eligible_unit_ids": sorted(common),
            "eligible_independent_unit_n": len(common), "minimum_required_n": 2,
        })
        common_map.append({
            **{field: group[field] for field in ("arm_id", "stratum_id", "generation_id")},
            "unit_ids": sorted(common), "independent_unit_n": len(common),
        })
    if domain == D5:
        derived_common = sorted({unit_id for row in common_map for unit_id in row["unit_ids"]})
        if derived_common != entry["declared_common_completer_unit_ids"]:
            issues.add("common_completer_mismatch", f"{label} declared common completers do not match the exact cross-requirement survivor set; endpoint sets cannot be stitched.")
    domain_observations = [item for item in document["observations"] if item["domain"] == domain]
    positive_ids = sorted(item["observation_id"] for item in domain_observations if item["detection_status"] == "positive")
    bound_ids = sorted(item["observation_id"] for item in domain_observations if item["detection_status"] in ("below_lod", "below_loq"))
    dose_totals = []
    if domain == D1:
        for group in groups:
            for unit_id in group["unit_ids"]:
                records = [item for item in document["administration_records"] if item["arm_id"] == group["arm_id"] and item["unit_id"] == unit_id]
                values = [item["actual_delivered_dose"] for item in records if item["actual_delivered_dose"] is not None]
                total = None
                if len({item["dose_unit"] for item in records}) > 1:
                    issues.add("incompatible_dose_units", f"{label} repeated doses for {unit_id} use different native dose units; null is returned rather than pooled.")
                elif len(values) == len(records) and values:
                    with localcontext() as context:
                        context.prec = _EXACT_PRECISION
                        context.Emin = -100000
                        context.Emax = 100000
                        total = sum(values, Decimal(0))
                    if not total.is_finite() or len(total.as_tuple().digits) > MAX_DECIMAL_DIGITS or total.copy_abs() > MAX_NATIVE_NUMBER:
                        total = None
                        issues.add("unrepresentable_dose_total", f"{label} exact delivered-dose total for {unit_id} exceeds the native bound; null is returned rather than rounded.")
                dose_totals.append({"arm_id": group["arm_id"], "unit_id": unit_id, "actual_delivered_dose_total": total, "dose_unit": records[0]["dose_unit"] if records else None})
    summary = {
        "cohort_accounting": cohort_rows, "common_completer_map": common_map,
        "positive_detection_observation_ids": positive_ids, "bound_only_observation_ids": bound_ids,
        "required_combinations": required_combinations, "actual_delivered_dose_totals": dose_totals,
        "source_pk_summary_ids_used_as_serial_observations": [],
        "positive_findings_are_visible_not_safety_or_harm": True,
        **gaps.payload(),
    }
    status = _gate_status(entry, root_kind, issues)
    not_applicable = domain == D6 and not any(entry["applicability"][key] for key in ("excreta", "shedding", "environmental_release"))
    if not_applicable and not issues.reasons:
        status = "not_applicable_with_declared_rationale"
    gate = {
        "domain": domain, "evidence_status": status,
        "gate_passed_for_research_evidence": status in ("measured_complete_for_research_evidence", "not_applicable_with_declared_rationale"),
        "blocking_codes": sorted(issues.codes), "blocking_reasons": issues.reasons,
        "limitations": entry["limitations"],
    }
    resource = {"required_combinations": required_combinations, "blocking_reasons": len(gate["blocking_reasons"])}
    return gate, summary, resource


def _claim_gates() -> dict[str, Any]:
    return {
        key: {
            "status": "not_established_by_this_tool", "claim_supported": False,
            "blocking_reasons": [NONCLAIMS["scoped_review_only"], NONCLAIMS["declared_provenance_unverified"]],
        }
        for key in sorted(READINESS_KEYS)
    }


def _cross_domain_issues(ledger: Mapping[str, Any], summaries: Mapping[str, Any]) -> dict[str, list[tuple[str, str]]]:
    core_arms = {
        domain: (ledger[DOMAIN_LEDGER_KEYS[domain]]["treated_arm_ids"], ledger[DOMAIN_LEDGER_KEYS[domain]]["comparator_arm_ids"])
        for domain in EMPIRICAL_DOMAINS
    }
    result = _empirical_core.check_symmetric_cross_domain_consistency(
        core_arms,
        "cross_domain_arm_mismatch",
        "Core treated/comparator allocation differs across native domains.",
    )
    completer_maps = {domain: summaries[domain]["common_completer_map"] for domain in EMPIRICAL_DOMAINS}
    for domain, additions in _empirical_core.check_symmetric_cross_domain_consistency(
        completer_maps,
        "cross_domain_common_completer_mismatch",
        "Core D1-D6 common-completer maps do not reconcile; survivor subsets cannot be stitched across domains.",
    ).items():
        result[domain].extend(additions)
    return result


def _build_report(document: Mapping[str, Any]) -> dict[str, Any]:
    """Private native builder used by assessment and byte-exact revalidation."""
    document = _mapping(document, "organismal-exposure empirical input")
    required_fields = {
        "schema_id", "dataset_id", "scope_id", "species_id", "model_class", "intervention",
        "administration_route", "target_site", "time_unit", "provenance", "independent_units", "arms",
        "analytes", "matrices", "requirements", "assays", "qc_records", "administration_records",
        "observations", "source_pk_summaries", "evidence_ledger", "limitations",
    }
    _keys(document, required=required_fields, name="organismal-exposure empirical input")
    if document["schema_id"] != INPUT_SCHEMA_ID:
        raise ValueError(f"schema_id must be {INPUT_SCHEMA_ID}")
    model_class = _text(document["model_class"], "model_class")
    if model_class not in MODEL_CLASSES:
        raise ValueError("model_class must be human, animal, or plant")
    intervention = _mapping(document["intervention"], "intervention")
    _keys(intervention, required={"intervention_id", "formulation_id", "description"}, name="intervention")
    route = _mapping(document["administration_route"], "administration_route")
    _keys(route, required={"route_id", "release_triggers", "description"}, name="administration_route")
    triggers = _mapping(route["release_triggers"], "administration_route.release_triggers")
    _keys(triggers, required={"excreta", "shedding", "environmental_release"}, name="administration_route.release_triggers")
    normalized_route = {
        "route_id": _text(route["route_id"], "administration_route.route_id"),
        "release_triggers": {key: _boolean(triggers[key], f"administration_route.release_triggers.{key}") for key in sorted(triggers)},
        "description": _text(route["description"], "administration_route.description", maximum=4000),
    }
    target = _mapping(document["target_site"], "target_site")
    _keys(target, required={"site_id", "description"}, name="target_site")
    normalized_target = {
        "site_id": _text(target["site_id"], "target_site.site_id"),
        "description": _text(target["description"], "target_site.description", maximum=4000),
    }
    normalized_intervention = {
        "intervention_id": _text(intervention["intervention_id"], "intervention.intervention_id"),
        "formulation_id": _text(intervention["formulation_id"], "intervention.formulation_id"),
        "description": _text(intervention["description"], "intervention.description", maximum=4000),
    }
    scoped = dict(document)
    scoped["administration_route"] = normalized_route
    scoped["target_site"] = normalized_target
    scoped["intervention"] = normalized_intervention
    registries = _validate_registries(scoped)
    qc_records = _validate_qc(document["qc_records"], registries)
    observations = _validate_observations(document["observations"], registries)
    dose_records = _validate_dose_records(document["administration_records"], registries, normalized_route["route_id"], normalized_target["site_id"])
    pk_summaries = _validate_pk_summaries(document["source_pk_summaries"], registries)
    ledger = _validate_ledger(document["evidence_ledger"], registries)
    normalized_document = {
        **scoped, "independent_units": registries["independent_units"], "arms": registries["arms"],
        "analytes": registries["analytes"], "matrices": registries["matrices"], "requirements": registries["requirements"],
        "assays": registries["assays"], "qc_records": qc_records, "observations": observations,
        "administration_records": dose_records, "source_pk_summaries": pk_summaries, "evidence_ledger": ledger,
        "intervention": normalized_intervention,
    }
    for domain in EMPIRICAL_DOMAINS:
        entry = ledger[DOMAIN_LEDGER_KEYS[domain]]
        arms = {item["arm_id"]: item for item in registries["arms"]}
        if entry["design"]["mode"] == "parallel_independent":
            # Registry allocation is already disjoint; repeated domains share the same allocation declaration.
            if any(arm_id not in arms for arm_id in entry["treated_arm_ids"] + entry["comparator_arm_ids"]):
                raise ValueError(f"{domain} references an undeclared arm")
    qc_by_assay: dict[tuple[str, str | None], list[Mapping[str, Any]]] = {}
    for record in qc_records:
        qc_by_assay.setdefault((record["assay_id"], record["matrix_id"]), []).append(record)
    observation_eligibility = {}
    dose_eligibility = {}
    for domain in EMPIRICAL_DOMAINS:
        rows = _unit_row_map(ledger[DOMAIN_LEDGER_KEYS[domain]])
        if domain == D1:
            for dose in dose_records:
                row = rows.get((dose["unit_id"], dose["arm_id"]))
                if row is not None:
                    dose_eligibility[dose["administration_id"]] = _evaluate_dose(dose, registries, qc_by_assay, row)
        else:
            for observation in observations:
                if observation["domain"] != domain:
                    continue
                row = rows.get((observation["unit_id"], observation["arm_id"]))
                if row is not None:
                    observation_eligibility[observation["observation_id"]] = _evaluate_observation(
                        observation, registries, qc_by_assay, row, model_class,
                    )
    budget = _CombinationBudget()
    gates = {}
    summaries = {}
    domain_resources = {}
    for domain in EMPIRICAL_DOMAINS:
        gate, summary, resource = _domain_gate(
            domain, document["provenance"]["record_kind"], normalized_document, registries, ledger,
            observation_eligibility, dose_eligibility, budget,
        )
        gates[domain] = gate
        summaries[domain] = summary
        domain_resources[domain] = resource
    cross_issues = _cross_domain_issues(ledger, summaries)
    for domain, additions in cross_issues.items():
        if additions:
            gate = gates[domain]
            code_set = set(gate["blocking_codes"])
            reason_set = set(gate["blocking_reasons"])
            for code, reason in additions:
                if code not in code_set:
                    code_set.add(code)
                    gate["blocking_codes"].append(code)
                if reason not in reason_set:
                    reason_set.add(reason)
                    gate["blocking_reasons"].append(reason)
            gate["blocking_codes"].sort()
            if gate["evidence_status"] == "measured_complete_for_research_evidence":
                gate["evidence_status"] = "insufficient"
                gate["gate_passed_for_research_evidence"] = False
    observation_assessments = []
    requirements_by_id = {item["requirement_id"]: item for item in registries["requirements"]}
    units_by_id = {item["unit_id"]: item for item in registries["independent_units"]}
    for observation in observations:
        status, issues = observation_eligibility.get(observation["observation_id"], ("not_selected", [("unselected_observation", "Observation is outside the selected domain allocation.")]))
        requirement = requirements_by_id[observation["requirement_id"]]
        unit = units_by_id[observation["unit_id"]]
        observation_assessments.append({
            "observation_id": observation["observation_id"], "domain": observation["domain"],
            "requirement_id": observation["requirement_id"], "matrix_id": requirement["matrix_id"],
            "analyte_id": requirement["analyte_id"], "assay_id": observation["assay_id"],
            "unit_id": observation["unit_id"], "arm_id": observation["arm_id"], "stratum_id": unit["stratum_id"],
            "generation_id": observation["generation_id"], "native_value": observation["native_value"],
            "native_unit": observation["native_unit"], "status_reason": observation["status_reason"],
            "scheduled_time": observation["scheduled_time"], "actual_time": observation["actual_time"],
            "detection_status": observation["detection_status"], "empirical_status": status,
            "record_kind": observation["provenance"]["record_kind"],
            "blocking_codes": sorted({code for code, _ in issues}), "blocking_reasons": [message for _, message in issues],
        })
    dose_assessments = []
    for dose in dose_records:
        status, issues = dose_eligibility.get(dose["administration_id"], ("not_selected", [("unselected_dose_record", "Administration is outside the selected allocation.")]))
        dose_assessments.append({
            "administration_id": dose["administration_id"], "unit_id": dose["unit_id"], "arm_id": dose["arm_id"],
            "stratum_id": units_by_id[dose["unit_id"]]["stratum_id"], "generation_id": units_by_id[dose["unit_id"]]["generation_id"],
            "scheduled_time": dose["scheduled_time"], "actual_time": dose["actual_time"], "empirical_status": status,
            "record_kind": dose["provenance"]["record_kind"],
            "blocking_codes": sorted({code for code, _ in issues}), "blocking_reasons": [message for _, message in issues],
        })
    qc_assessments = [{
        "qc_id": record["qc_id"], "assay_id": record["assay_id"], "matrix_id": record["matrix_id"],
        "component": record["component"],
        "declared_status": record["status"], "record_kind": record["provenance"]["record_kind"],
        "direct_empirical": record["direct_empirical"], "direct_measurement": record["direct_measurement"],
    } for record in qc_records]
    blocking_reason_total = sum(len(gate["blocking_reasons"]) for gate in gates.values())
    if blocking_reason_total > MAX_BLOCKING_REASONS:
        raise ValueError(f"graph-wide blocking-reason total exceeds {MAX_BLOCKING_REASONS}")
    blocking_domains = [
        domain for domain in EMPIRICAL_DOMAINS
        if not gates[domain]["gate_passed_for_research_evidence"] or gates[domain]["blocking_reasons"]
    ]
    overall_complete = not blocking_domains
    statuses = {gate["evidence_status"] for gate in gates.values()}
    all_six_measured = all(gate["evidence_status"] == "measured_complete_for_research_evidence" for gate in gates.values())
    if overall_complete:
        overall_status = (
            "measured_complete_for_research_evidence" if all_six_measured
            else "scoped_evidence_accounting_complete_with_not_applicable_domains"
        )
    elif len(statuses) == 1:
        overall_status = next(iter(statuses))
    else:
        overall_status = next((status for status in ("not_assessed", "insufficient", "inferred_only", "synthetic_only") if status in statuses), "insufficient")
    provenance = _provenance(document["provenance"], "provenance")
    limitations = _text(document["limitations"], "limitations", maximum=4000)
    return {
        "schema_id": SCHEMA_ID, "analysis_kind": ANALYSIS_KIND, "research_only": True,
        "dataset_id": _text(document["dataset_id"], "dataset_id"), "scope_id": _text(document["scope_id"], "scope_id"),
        "scope_provenance": "declared_unverified", "scope_authenticated": False,
        "species_id": _text(document["species_id"], "species_id"), "model_class": model_class,
        "intervention": normalized_intervention, "administration_route": normalized_route, "target_site": normalized_target,
        "time_unit": _text(document["time_unit"], "time_unit", maximum=100), "dataset_provenance": provenance,
        "scope": {
            "single_species_model_class": True, "single_intervention": True, "single_administration_route": True,
            "single_target_site": True, "native_time_unit": normalized_document["time_unit"],
            "cross_species_route_analyte_matrix_organ_compartment_generation_arm_or_stratum_pooling_performed": False,
        },
        "biological_validation_status": "not_established_by_this_tool",
        "independent_units": registries["independent_units"], "arms": registries["arms"],
        "analytes": registries["analytes"], "matrices": registries["matrices"], "requirements": registries["requirements"],
        "assays": registries["assays"], "qc_records": qc_records, "administration_records": dose_records,
        "observations": observations, "source_pk_summaries": pk_summaries, "evidence_ledger": ledger,
        "observation_assessments": observation_assessments, "administration_assessments": dose_assessments,
        "qc_assessments": qc_assessments, "domain_summaries": summaries, "evidence_gates": gates,
        "research_completeness": {
            "evidence_status": overall_status, "gate_passed_for_research_evidence": overall_complete,
            "all_six_native_domains_measured_complete": all_six_measured,
            "all_six_native_domains_satisfied": overall_complete, "blocking_domains": blocking_domains,
            "blocking_gate_ids": blocking_domains,
            "blocking_reasons": [f"{domain}: {reason}" for domain in EMPIRICAL_DOMAINS for reason in gates[domain]["blocking_reasons"]],
            "maximum_positive_claim": "eligible_for_scoped_human_review" if overall_complete else "none",
            "human_review_status": "eligible_for_scoped_human_review" if overall_complete else "not_eligible",
        },
        "biological_and_clinical_claim_gates": _claim_gates(), "readiness": {key: False for key in sorted(READINESS_KEYS)},
        "inference_boundaries": {
            "pk_models_fit": False, "auc_calculated": False, "half_life_calculated": False, "clearance_rate_calculated": False,
            "source_pk_summaries_replace_serial_observations": False, "below_lod_or_loq_treated_as_zero_absence_or_clearance": False,
            "unknown_denominators_treated_as_zero": False, "technical_repeats_inflate_independent_n": False,
            "target_delivery_or_cell_coverage_inferred": False, "editing_or_expression_used_as_exposure": False,
            "exposure_response_or_risk_inferred": False, "population_prevalence_inferred": False,
            "composite_safety_or_readiness_computed": False, "positive_detection_implies_safety_or_harm": False,
            "clinical_or_biological_validity_established": False, "declared_provenance_authenticated": False,
        },
        "input_summary": {
            "independent_unit_count": len(registries["independent_units"]), "arm_count": len(registries["arms"]),
            "analyte_count": len(registries["analytes"]), "matrix_count": len(registries["matrices"]),
            "requirement_count": len(registries["requirements"]), "assay_count": len(registries["assays"]),
            "qc_record_count": len(qc_records), "administration_record_count": len(dose_records),
            "observation_count": len(observations), "source_pk_summary_count": len(pk_summaries),
            "technical_observations_are_independent_units": False, "population_effects_estimated": False,
        },
        "nonclaims": [
            {"code": code, "status": "not_established_by_this_tool", "claim_supported": False, "blocking_reasons": [NONCLAIMS[code]]}
            for code in sorted(NONCLAIMS)
        ],
        "resource_usage": {
            "input_bytes": {"limit": MAX_INPUT_BYTES, "checked_at_ingestion": True},
            "json_nesting": {"limit": MAX_JSON_NESTING, "checked_at_ingestion": True},
            "json_nodes": {"limit": MAX_JSON_NODES, "checked_at_ingestion": True},
            "independent_units": {"used": len(registries["independent_units"]), "limit": MAX_UNITS},
            "arms": {"used": len(registries["arms"]), "limit": MAX_ARMS},
            "analytes": {"used": len(registries["analytes"]), "limit": MAX_ANALYTES},
            "matrices": {"used": len(registries["matrices"]), "limit": MAX_MATRICES},
            "requirements": {"used": len(registries["requirements"]), "limit": MAX_REQUIREMENTS},
            "assays": {"used": len(registries["assays"]), "limit": MAX_ASSAYS},
            "qc_records": {"used": len(qc_records), "limit": MAX_QC_RECORDS},
            "administration_records": {"used": len(dose_records), "limit": MAX_DOSE_RECORDS},
            "observations": {"used": len(observations), "limit": MAX_OBSERVATIONS},
            "observations_per_unit": {"limit": MAX_OBSERVATIONS_PER_UNIT},
            "source_pk_summaries": {"used": len(pk_summaries), "limit": MAX_PK_SUMMARIES},
            "schedule_assessments": {"limit": MAX_SCHEDULE_ASSESSMENTS},
            "required_combinations": {
                "used": budget.used, "limit": MAX_REQUIRED_COMBINATIONS, "by_domain": budget.by_domain,
                "charged_before_required_combination_materialization": True,
            },
            "blocking_reasons": {"used": blocking_reason_total, "limit": MAX_BLOCKING_REASONS},
            "gaps_retained": {"limit": MAX_GAPS_RETAINED, "per_domain_truncation": True},
            "serialized_output_bytes": {"limit": MAX_OUTPUT_BYTES, "checked_at_encoding": True},
            "by_domain": domain_resources,
        },
        "limitations": limitations, "method_limitations": list(LIMITATIONS),
    }


def assess_organismal_exposure_empirical_input(document: Mapping[str, Any]) -> dict[str, Any]:
    """Validate native records and return fail-closed evidence accounting.

    Numeric contract (M3.2): caller-supplied numeric inputs may be ``int``,
    finite ``float``, or finite ``Decimal`` within ``MAX_DECIMAL_DIGITS`` and
    ``MAX_NATIVE_NUMBER`` (exact ``Decimal`` inputs are recommended for exact
    dosing, LOD/LOQ, recovery, and schedule boundaries). Normalized report
    numeric fields are emitted as exact ``Decimal``/``int`` values, and
    ``encode_organismal_exposure_empirical`` serializes exact canonical JSON
    decimal lexemes via ``Decimal.as_tuple()``.
    """
    return _build_report(document)


def _verify_organismal_exposure_mirrors(report: Mapping[str, Any]) -> None:
    label = "organismal-exposure native identities"
    obs_by_id = {obs["observation_id"]: obs for obs in report["observations"]}
    obs_assess = report["observation_assessments"]
    if len(obs_assess) != len(obs_by_id):
        raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: observation_assessments count mismatch")
    for row in obs_assess:
        orig = obs_by_id.get(row.get("observation_id"))
        if orig is None:
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: unknown observation_id")
        for field in ("scheduled_time", "actual_time", "native_value", "native_unit", "detection_status", "status_reason"):
            if not _json_exact_equal(row.get(field), orig.get(field)):
                raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: observation_assessments.{field} mismatch")
    dose_by_id = {d["administration_id"]: d for d in report["administration_records"]}
    dose_assess = report["administration_assessments"]
    if len(dose_assess) != len(dose_by_id):
        raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: administration_assessments count mismatch")
    for row in dose_assess:
        orig = dose_by_id.get(row.get("administration_id"))
        if orig is None:
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: unknown administration_id")
        for field in ("unit_id", "arm_id", "scheduled_time", "actual_time"):
            if not _json_exact_equal(row.get(field), orig.get(field)):
                raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: administration_assessments.{field} mismatch")
    summaries = report["domain_summaries"]
    for domain in EMPIRICAL_DOMAINS:
        if summaries[domain].get("source_pk_summary_ids_used_as_serial_observations") != []:
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: source_pk_summary_ids_used_as_serial_observations must be empty")
    gates = report["evidence_gates"]
    rc = report["research_completeness"]
    all_six_measured = all(
        gates[domain].get("evidence_status") == "measured_complete_for_research_evidence"
        for domain in EMPIRICAL_DOMAINS
    )
    if rc.get("all_six_native_domains_measured_complete") is not all_six_measured:
        raise ValueError(
            f"source native report {label} structural/mirror invariants are inconsistent: "
            "all_six_native_domains_measured_complete mismatch"
        )
    if rc.get("gate_passed_for_research_evidence") is True:
        expected_rc_status = (
            "measured_complete_for_research_evidence"
            if all_six_measured
            else "scoped_evidence_accounting_complete_with_not_applicable_domains"
        )
        if rc.get("evidence_status") != expected_rc_status:
            raise ValueError(
                f"source native report {label} structural/mirror invariants are inconsistent: "
                "research_completeness.evidence_status mismatch"
            )
    expected_reasons = [f"{domain}: {reason}" for domain in EMPIRICAL_DOMAINS for reason in gates[domain]["blocking_reasons"]]
    if list(rc.get("blocking_reasons", ())) != expected_reasons:
        raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: research_completeness.blocking_reasons mismatch")
    ledger = report["evidence_ledger"]
    req_by_id = {item["requirement_id"]: item for item in report["requirements"]}
    ru = report["resource_usage"]
    rc_by_domain = ru.get("required_combinations", {}).get("by_domain", {})
    for domain in EMPIRICAL_DOMAINS:
        entry = ledger[DOMAIN_LEDGER_KEYS[domain]]
        summary = summaries[domain]
        groups = _selected_groups(entry, report)
        required_ids = entry.get("required_requirement_ids", ())
        if domain == D1:
            expected_rc = sum(len(g["unit_ids"]) * len(entry["required_administration_times"]) for g in groups)
        else:
            expected_rc = sum(sum(len(req_by_id[rid]["schedule"]) for rid in required_ids) * len(g["unit_ids"]) for g in groups)
        if summary.get("required_combinations") != expected_rc:
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: domain_summaries.{domain}.required_combinations mismatch")
        if rc_by_domain.get(domain) != expected_rc:
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: resource_usage.required_combinations.by_domain.{domain} mismatch")
        cohort_rows = summary.get("cohort_accounting", ())
        common_map = summary.get("common_completer_map", ())
        if len(cohort_rows) != len(groups) or len(common_map) != len(groups):
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: cohort_accounting/common_completer_map count mismatch in {domain}")
        expected_common_from_cohorts = [
            {
                "arm_id": row["arm_id"],
                "stratum_id": row["stratum_id"],
                "generation_id": row["generation_id"],
                "unit_ids": row["eligible_unit_ids"],
                "independent_unit_n": row["eligible_independent_unit_n"],
            }
            for row in cohort_rows
        ]
        if not _json_exact_equal(common_map, expected_common_from_cohorts):
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: common_completer_map vs cohort_accounting mismatch in {domain}")
        for grp, crow in zip(groups, cohort_rows, strict=True):
            if (crow.get("arm_id"), crow.get("stratum_id"), crow.get("generation_id")) != (grp["arm_id"], grp["stratum_id"], grp["generation_id"]) or crow.get("declared_unit_ids") != grp["unit_ids"]:
                raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: cohort_accounting group mismatch in {domain}")
        if gates[domain].get("gate_passed_for_research_evidence") and domain != D1:
            for rid in required_ids:
                sched = req_by_id[rid]["schedule"]
                if not sched or (domain in (D2, D3) and len(sched) < 2):
                    raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: invalid schedule on passing gate in {domain}")
            for obs in report["observations"]:
                if obs["domain"] == domain and obs["requirement_id"] in required_ids:
                    sched = req_by_id[obs["requirement_id"]]["schedule"]
                    if obs["scheduled_time"] not in sched or obs["actual_time"] not in sched:
                        raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: unscheduled observation on passing gate in {domain}")
        if domain == D1:
            expected_dose_totals = []
            for grp in groups:
                for unit_id in grp["unit_ids"]:
                    records = [item for item in report["administration_records"] if item["arm_id"] == grp["arm_id"] and item["unit_id"] == unit_id]
                    values = [item["actual_delivered_dose"] for item in records if item["actual_delivered_dose"] is not None]
                    total = None
                    if len({item["dose_unit"] for item in records}) <= 1 and len(values) == len(records) and values:
                        with localcontext() as context:
                            context.prec = _EXACT_PRECISION
                            context.Emin = -100000
                            context.Emax = 100000
                            total = sum(values, Decimal(0))
                        if not total.is_finite() or len(total.as_tuple().digits) > MAX_DECIMAL_DIGITS or total.copy_abs() > MAX_NATIVE_NUMBER:
                            total = None
                    expected_dose_totals.append({
                        "arm_id": grp["arm_id"],
                        "unit_id": unit_id,
                        "actual_delivered_dose_total": total,
                        "dose_unit": records[0]["dose_unit"] if records else None,
                    })
            if not _json_exact_equal(summary.get("actual_delivered_dose_totals"), expected_dose_totals):
                raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: actual_delivered_dose_totals mismatch")
    d5_entry = ledger[DOMAIN_LEDGER_KEYS[D5]]
    d5_derived_common = sorted({uid for row in summaries[D5]["common_completer_map"] for uid in row["unit_ids"]})
    if "common_completer_mismatch" not in gates[D5].get("blocking_codes", ()) and d5_derived_common != d5_entry.get("declared_common_completer_unit_ids"):
        raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: D5 declared_common_completer_unit_ids mismatch")
    if all("cross_domain_common_completer_mismatch" not in gates[d].get("blocking_codes", ()) for d in EMPIRICAL_DOMAINS):
        first_cmap = summaries[EMPIRICAL_DOMAINS[0]]["common_completer_map"]
        if any(not _json_exact_equal(summaries[d]["common_completer_map"], first_cmap) for d in EMPIRICAL_DOMAINS[1:]):
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: cross-domain common_completer_map mismatch")


def _report_spec() -> _empirical_core.EmpiricalReportSpec:
    return _empirical_core.EmpiricalReportSpec(
        schema_id=SCHEMA_ID,
        label="organismal-exposure native identities",
        analysis_kind=ANALYSIS_KIND,
        domains=EMPIRICAL_DOMAINS,
        domain_ledger_keys=DOMAIN_LEDGER_KEYS,
        required_report_keys=(
            "dataset_id",
            "scope_id",
            "species_id",
            "model_class",
            "intervention",
            "administration_route",
            "target_site",
            "time_unit",
            "dataset_provenance",
            "independent_units",
            "arms",
            "analytes",
            "matrices",
            "requirements",
            "assays",
            "qc_records",
            "administration_records",
            "observations",
            "source_pk_summaries",
            "evidence_ledger",
            "limitations",
        ),
        registry_fields=(
            "independent_units",
            "arms",
            "analytes",
            "matrices",
            "requirements",
            "assays",
            "qc_records",
            "administration_records",
            "observations",
            "source_pk_summaries",
        ),
        object_fields=("dataset_provenance", "intervention", "administration_route", "target_site", "evidence_ledger"),
        claim_keys=tuple(sorted(READINESS_KEYS)),
        expected_claim_gate_reasons=(
            NONCLAIMS["scoped_review_only"],
            NONCLAIMS["declared_provenance_unverified"],
        ),
        input_summary_count_keys={
            "independent_unit_count": "independent_units",
            "arm_count": "arms",
            "analyte_count": "analytes",
            "matrix_count": "matrices",
            "requirement_count": "requirements",
            "assay_count": "assays",
            "qc_record_count": "qc_records",
            "administration_record_count": "administration_records",
            "observation_count": "observations",
            "source_pk_summary_count": "source_pk_summaries",
        },
        resource_usage_count_keys={
            "independent_units": "independent_units",
            "arms": "arms",
            "analytes": "analytes",
            "matrices": "matrices",
            "requirements": "requirements",
            "assays": "assays",
            "qc_records": "qc_records",
            "administration_records": "administration_records",
            "observations": "observations",
            "source_pk_summaries": "source_pk_summaries",
        },
        limit_keys={
            "input_bytes": "MAX_INPUT_BYTES",
            "json_nesting": "MAX_JSON_NESTING",
            "json_nodes": "MAX_JSON_NODES",
            "independent_units": "MAX_UNITS",
            "arms": "MAX_ARMS",
            "analytes": "MAX_ANALYTES",
            "matrices": "MAX_MATRICES",
            "requirements": "MAX_REQUIREMENTS",
            "assays": "MAX_ASSAYS",
            "qc_records": "MAX_QC_RECORDS",
            "administration_records": "MAX_DOSE_RECORDS",
            "observations": "MAX_OBSERVATIONS",
            "observations_per_unit": "MAX_OBSERVATIONS_PER_UNIT",
            "source_pk_summaries": "MAX_PK_SUMMARIES",
            "schedule_assessments": "MAX_SCHEDULE_ASSESSMENTS",
            "required_combinations": "MAX_REQUIRED_COMBINATIONS",
            "blocking_reasons": "MAX_BLOCKING_REASONS",
            "gaps_retained": "MAX_GAPS_RETAINED",
            "serialized_output_bytes": "MAX_OUTPUT_BYTES",
        },
        era="era_a",
        passed_gate_statuses=frozenset({
            "measured_complete_for_research_evidence",
            "not_applicable_with_declared_rationale",
        }),
        passed_overall_statuses=frozenset({
            "measured_complete_for_research_evidence",
            "scoped_evidence_accounting_complete_with_not_applicable_domains",
        }),
        extra_verifier=_verify_organismal_exposure_mirrors,
    )


def _validate_emitted_report(document: Mapping[str, Any], *, source_id: str = "native report") -> dict[str, Any]:
    """Structurally verify an emitted organismal-exposure report without invoking ``_build_report``."""
    _empirical_core.verify_emitted_report_v1(
        document,
        _report_spec(),
        source_id=source_id,
        limits={
            "MAX_INPUT_BYTES": MAX_INPUT_BYTES,
            "MAX_JSON_NESTING": MAX_JSON_NESTING,
            "MAX_JSON_NODES": MAX_JSON_NODES,
            "MAX_UNITS": MAX_UNITS,
            "MAX_ARMS": MAX_ARMS,
            "MAX_ANALYTES": MAX_ANALYTES,
            "MAX_MATRICES": MAX_MATRICES,
            "MAX_REQUIREMENTS": MAX_REQUIREMENTS,
            "MAX_ASSAYS": MAX_ASSAYS,
            "MAX_QC_RECORDS": MAX_QC_RECORDS,
            "MAX_DOSE_RECORDS": MAX_DOSE_RECORDS,
            "MAX_OBSERVATIONS": MAX_OBSERVATIONS,
            "MAX_OBSERVATIONS_PER_UNIT": MAX_OBSERVATIONS_PER_UNIT,
            "MAX_PK_SUMMARIES": MAX_PK_SUMMARIES,
            "MAX_SCHEDULE_ASSESSMENTS": MAX_SCHEDULE_ASSESSMENTS,
            "MAX_REQUIRED_COMBINATIONS": MAX_REQUIRED_COMBINATIONS,
            "MAX_BLOCKING_REASONS": MAX_BLOCKING_REASONS,
            "MAX_GAPS_RETAINED": MAX_GAPS_RETAINED,
            "MAX_OUTPUT_BYTES": MAX_OUTPUT_BYTES,
        },
        nonclaims=NONCLAIMS,
        limitations=LIMITATIONS,
    )
    return document


def encode_organismal_exposure_empirical(report: Mapping[str, Any], *, validate: bool = False) -> bytes:
    """Stream deterministic exact-decimal canonical JSON plus one newline."""
    writer = _strict_json.CanonicalWriter(
        MAX_OUTPUT_BYTES,
        ensure_ascii=False,
        indent=None,
        label="organismal-exposure empirical report",
    )
    _strict_json.emit_canonical(report, writer, max_nesting=MAX_JSON_NESTING)
    writer.write(b"\n")
    encoded = writer.finish()
    if validate and isinstance(report, Mapping) and "schema_id" in report:
        _validate_emitted_report(report)
    return encoded
