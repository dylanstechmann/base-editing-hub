"""Deterministic, offline, research-only organismal-function evidence intake.

Only declared independent biological units contribute n. The module inventories
native organism-level functional records, reconciles prespecified schedules and
cohorts, and recomputes completeness accounting. It never fits a model, converts
units, substitutes proxies or molecular markers, or runs a simulator/calibrator.
Measured-looking declarations remain unauthenticated.
"""

from __future__ import annotations

import copy
import json
import math
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from . import _empirical_core, _strict_json

SCHEMA_ID = "baseevidence-organismal-function-empirical/1"
INPUT_SCHEMA_ID = "baseevidence-organismal-function-empirical-input/1"
ANALYSIS_KIND = "offline_deterministic_organismal_function_independent_unit_evidence_accounting"  # SECRETS-GUARD-IGNORE: public analysis vocabulary

NEUROMUSCULAR_DOMAIN = "organismal_function_empirical.neuromuscular_function"  # SECRETS-GUARD-IGNORE: schema vocabulary
CARDIOPULMONARY_DOMAIN = "organismal_function_empirical.cardiopulmonary_reserve"  # SECRETS-GUARD-IGNORE: schema vocabulary
METABOLIC_DOMAIN = "organismal_function_empirical.metabolic_homeostasis"  # SECRETS-GUARD-IGNORE: schema vocabulary
IMMUNE_DOMAIN = "organismal_function_empirical.immune_competence"  # SECRETS-GUARD-IGNORE: schema vocabulary
NEUROCOGNITIVE_DOMAIN = "organismal_function_empirical.neurocognitive_function"  # SECRETS-GUARD-IGNORE: schema vocabulary
ADVERSE_DOMAIN = "organismal_function_empirical.adverse_outcomes"  # SECRETS-GUARD-IGNORE: schema vocabulary
DURABILITY_DOMAIN = "organismal_function_empirical.post_withdrawal_durability"  # SECRETS-GUARD-IGNORE: schema vocabulary

FUNCTIONAL_DOMAINS = (
    NEUROMUSCULAR_DOMAIN,
    CARDIOPULMONARY_DOMAIN,
    METABOLIC_DOMAIN,
    IMMUNE_DOMAIN,
    NEUROCOGNITIVE_DOMAIN,
)
EMPIRICAL_DOMAINS = (*FUNCTIONAL_DOMAINS, ADVERSE_DOMAIN, DURABILITY_DOMAIN)

DOMAIN_LEDGER_KEYS = {
    NEUROMUSCULAR_DOMAIN: "neuromuscular_function",
    CARDIOPULMONARY_DOMAIN: "cardiopulmonary_reserve",
    METABOLIC_DOMAIN: "metabolic_homeostasis",
    IMMUNE_DOMAIN: "immune_competence",
    NEUROCOGNITIVE_DOMAIN: "neurocognitive_function",
    ADVERSE_DOMAIN: "adverse_outcomes",
    DURABILITY_DOMAIN: "post_withdrawal_durability",
}

FUNCTIONAL_ENDPOINT_ROLES = {
    NEUROMUSCULAR_DOMAIN: frozenset({"strength_function", "endurance_function", "mobility_function"}),
    CARDIOPULMONARY_DOMAIN: frozenset({"exertional_functional_reserve"}),
    METABOLIC_DOMAIN: frozenset({"physiological_challenge_homeostasis"}),
    IMMUNE_DOMAIN: frozenset({"functional_immune_challenge_response"}),
    NEUROCOGNITIVE_DOMAIN: frozenset({"prespecified_functional_behavioral_cognitive_assessment"}),
}
PROXY_ENDPOINT_ROLES = frozenset({
    "muscle_mass",
    "resting_biomarker",
    "gene_expression",
    "epigenetic_age",
    "molecular_pathway",
    "cell_count",
    "cytokine_level",
    "histology",
    "molecular_marker",
    "pathway_measurement",
    "resting_marker",
    "surrogate_marker",
    "perfusion",
    "patency",
    "editing_efficiency",
    "clock_shift",
    "ex_vivo_cytolysis",
    "delivery_marker",
    "exploratory_behavior",
    "analyte_level",
    "signaling_marker",
})
ALL_ENDPOINT_ROLES = frozenset().union(*FUNCTIONAL_ENDPOINT_ROLES.values()) | PROXY_ENDPOINT_ROLES

DOMAIN_ASSAY_KIND = {
    NEUROMUSCULAR_DOMAIN: "neuromuscular_functional_assay",
    CARDIOPULMONARY_DOMAIN: "cardiopulmonary_exertional_assay",
    METABOLIC_DOMAIN: "metabolic_challenge_assay",
    IMMUNE_DOMAIN: "immune_functional_challenge_assay",
    NEUROCOGNITIVE_DOMAIN: "neurocognitive_functional_assessment",
}
DOMAIN_QC_KIND = {
    NEUROMUSCULAR_DOMAIN: "neuromuscular_functional_assay_qc",
    CARDIOPULMONARY_DOMAIN: "cardiopulmonary_exertional_qc",
    METABOLIC_DOMAIN: "metabolic_challenge_qc",
    IMMUNE_DOMAIN: "immune_functional_challenge_qc",
    NEUROCOGNITIVE_DOMAIN: "neurocognitive_functional_assessment_qc",
}
QC_ASSAY_KINDS = {qc_kind: {DOMAIN_ASSAY_KIND[domain]} for domain, qc_kind in DOMAIN_QC_KIND.items()}
ALL_ASSAY_KINDS = frozenset(DOMAIN_ASSAY_KIND.values())
BATCH_ROLES = frozenset({"husbandry", "assay_run", "assessment_batch"})
COMPARATOR_CONTROL_CLASSES = frozenset({"negative_control", "positive_hazard_reference", "young_reference"})
COMPARATOR_KINDS_BY_CLASS = {
    "negative_control": frozenset({
        "untreated",
        "mock",
        "vehicle",
        "sham",
        "mock_withdrawal",
        "vehicle_withdrawal",
        "sham_withdrawal",
        "delivery_vector",
        "delivery_vector_withdrawal",
    }),
    "positive_hazard_reference": frozenset({"hazard_control", "positive_reference"}),
    "young_reference": frozenset({"young_reference"}),
}
DURABILITY_CONTROL_REQUIREMENTS = {
    "mock_withdrawal": frozenset({"mock", "mock_withdrawal"}),
    "vehicle": frozenset({"vehicle", "vehicle_withdrawal"}),
    "delivery_vector": frozenset({"delivery_vector", "delivery_vector_withdrawal"}),
    "young_reference": frozenset({"young_reference"}),
}
UNIT_SEX_VALUES = frozenset({"female", "male", "mixed", "unknown"})
UNIT_MODEL_CLASSES = frozenset({"wild_type_aged", "wild_type_young", "progeroid", "other_model", "mixed", "unknown"})
UNIT_AGE_COHORT_CLASSES = frozenset({"young_adult", "aged_adult", "progeroid_aged", "other", "mixed", "unknown"})
UNKNOWN_METADATA_TOKENS = frozenset({"unknown", "unspecified", "mixed", "n/a", "na", "none"})
INTERVENTION_CLASSES = frozenset({"pharmacological", "genetic_reprogramming", "cell_delivery", "non_delivery_non_reprogramming", "other"})
INTERVENTION_CLASS_RULES = {
    "pharmacological": {
        "delivery_vector_used": False,
        "reprogramming_intervention": False,
        "induction_required": False,
        "required_controls": frozenset({"vehicle", "mock_withdrawal"}),
    },
    "genetic_reprogramming": {
        "delivery_vector_used": True,
        "reprogramming_intervention": True,
        "induction_required": True,
        "required_controls": frozenset({"vehicle", "mock_withdrawal", "delivery_vector", "young_reference"}),
    },
    "cell_delivery": {
        "delivery_vector_used": False,
        "reprogramming_intervention": False,
        "induction_required": False,
        "required_controls": frozenset({"vehicle", "mock_withdrawal"}),
    },
    "non_delivery_non_reprogramming": {
        "delivery_vector_used": False,
        "reprogramming_intervention": False,
        "induction_required": False,
        "required_controls": frozenset(),
    },
    "other": {
        "delivery_vector_used": None,
        "reprogramming_intervention": None,
        "induction_required": False,
        "required_controls": frozenset(),
    },
}
TERMINAL_EVENT_KINDS = frozenset({"death", "morbidity_sacrifice", "other_terminal_event"})
ADVERSE_TERMINAL_DISPOSITIONS = frozenset({"surviving", "early_death", "excluded"})
TERMINAL_DISPOSITIONS = ADVERSE_TERMINAL_DISPOSITIONS
TERMINAL_DISPOSITION_FLAGS = {
    "surviving": (True, False, False),
    "early_death": (False, True, False),
    "excluded": (False, False, True),
}
ADVERSE_OUTCOME_KINDS = frozenset({
    "mortality",
    "tumor",
    "organ_toxicity",
    "teratoma",
    "dysplasia",
    "metaplasia",
    "hyperplasia",
    "malignancy",
    "other_prespecified_adverse_outcome",
})
CORE_ADVERSE_OUTCOME_KINDS = (
    "mortality",
    "organ_toxicity",
    "teratoma",
    "dysplasia",
    "metaplasia",
    "hyperplasia",
    "malignancy",
)
REQUIRED_PATHOLOGY_ORGAN_KINDS = ("liver", "kidney", "pancreas", "gut", "lung", "skin", "brain", "hematopoietic")
EFFECT_DIRECTIONS = frozenset({"higher_is_better", "lower_is_better"})
FUNCTIONAL_MEASUREMENT_KINDS = frozenset({
    "baseline_functional",
    "intervention_functional",
    "withdrawal_functional",
    "final_functional",
})
DURABILITY_MEASUREMENT_KINDS = frozenset({"post_withdrawal_functional"})
MEASUREMENT_PHASES = {
    "baseline_functional": ("baseline", True),
    "intervention_functional": ("intervention", False),
    "withdrawal_functional": ("withdrawal", False),
    "final_functional": ("final", False),
    "post_withdrawal_functional": ("post_withdrawal", False),
}

MAX_INPUT_BYTES = 32_000_000
MAX_OUTPUT_BYTES = 64_000_000
MAX_JSON_NESTING = 128
MAX_UNITS = 128
MAX_ARMS = 128
MAX_ENDPOINTS = 128
MAX_ASSAYS = 128
MAX_BATCHES = 128
MAX_QC_RECORDS = 1024
MAX_OBSERVATIONS = 8192
MAX_OBSERVATIONS_PER_UNIT = 256
MAX_ADVERSE_OUTCOME_DEFINITIONS = 128
MAX_PATHOLOGY_ORGANS = 64
MAX_LEDGER_UNITS = 4096
MAX_SCHEDULE_ASSESSMENTS = 128
MAX_GAPS_RETAINED = 512
MAX_REQUIRED_COMBINATIONS_PER_DOMAIN = 100_000
MAX_REQUIRED_COMBINATIONS_TOTAL = 200_000
MAX_BLOCKING_REASONS = 20_000
MAX_NATIVE_NUMBER = 1e300

READINESS_KEYS = frozenset({
    "organismal_function_established",
    "durable_function_established",
    "adverse_outcome_safety_established",
    "rejuvenation_established",
    "clinical_safety_established",
    "clinical_efficacy_established",
    "clinical_ready",
    "intervention_authorized",
})

NONCLAIMS = {
    "organismal_functional_endpoint_not_proxy_or_molecular_substitute": "Muscle mass, resting biomarkers, gene expression, epigenetic age, molecular/pathway, cell-count, cytokine, histology, and surrogate measurements cannot substitute for a declared organism-level functional endpoint.",
    "declared_direction_and_threshold_are_inputs_not_defaults": "Functional effect direction is a required declared input and any research relevance threshold is declared or explicitly null; no hidden assay effect size or clinical cutoff is built in.",
    "measured_effect_or_threshold_crossing_not_efficacy_or_readiness": "A measured native change or declared research-threshold crossing is not clinical efficacy, organismal rejuvenation, safety, functional restoration, or readiness.",
    "independent_units_are_only_n": "Only independent biological units contribute n; repeat assessments, timepoints, technical replicates, and longitudinal series never increase independent-unit n.",
    "direct_measured_provenance_is_unverified": "Measured, direct-empirical, direct-measurement, source, comparator, schedule, pathology, blinding, and scope declarations are inventoried, not authenticated.",
    "schedule_reconciliation_is_not_benefit": "Exact prespecified schedule reconciliation, baseline/final completeness, and favorable single measurements are accounting only and never establish benefit, safety, or durability.",
    "adverse_outcome_accrual_is_not_safety": "Complete ITT enrolled/dosed/surviving/early-death/necropsied/excluded, multi-organ pathology/cause, mortality, tumor, organ-toxicity, and other prespecified adverse-outcome accounting does not establish adverse-outcome freedom or safety.",
    "no_cross_domain_offset_or_composite_score": "No cross-domain offset, surrogate substitution, pooled arm effect, composite organismal-function score, or aggregate readiness estimate is computed.",
    "post_withdrawal_durability_not_molecular_persistence_or_early_peak": "Post-withdrawal functional durability requires direct functional measurements at every declared post-withdrawal time and the final horizon; molecular persistence, continued exposure, or an earlier peak response cannot substitute.",
    "no_population_effect_or_composite_score": "No population effect, cross-assay composite score, pooled arm metric, or aggregate readiness estimate is fitted or inferred.",
    "no_clinical_safety_efficacy_or_readiness": "No clinical safety, clinical efficacy, functional restoration, rejuvenation, clinical readiness, intervention, or human use is established or authorized.",
}

LIMITATIONS = (
    "Deterministic standard-library evidence intake and accounting only; no statistical estimator, biological model, simulator, or calibrator is run.",
    "Independent-unit identities, direct measured provenance, source locators, comparators, schedules, pathology, blinding, cause adjudication, and scope declarations remain unverified.",
    "Only declared organism-level functional endpoints are evaluated; muscle mass, perfusion, patency, editing efficiency, clock shifts, resting biomarkers, molecular/pathway/signaling/analyte markers, histology, cell counts, cytokines, ex vivo cytolysis, delivery markers, exploratory behavior, and epigenetic markers cannot satisfy a functional domain.",
    "Native values and units are preserved per endpoint; only within-endpoint baseline-to-final arithmetic appears, with no cross-assay normalization, unit conversion, pooled arm effect, or parameter transfer.",
    "Missing, null, unknown, unevaluable, synthetic, derived, and model records fail closed and are never converted to zero or measured evidence.",
    "Complete research-accounting gates require direct measured occurrences and at least two measured-provenance independent units per required treated/comparator arm; repeated assessments never increase n.",
    "Research completeness enables at most scoped human review and establishes no functional benefit, durability, adverse-outcome freedom or safety, rejuvenation, clinical claim, or intervention authorization.",
)

FUNCTIONAL_EXTRA_FIELDS = {
    "required_endpoint_ids",
    "endpoint_prespecified",
    "effect_direction",
    "research_relevance_threshold",
    "exposure_duration_time_units",
    "follow_up_duration_time_units",
    "schedule",
    "units",
}
DURABILITY_EXTRA_FIELDS = {
    "required_endpoint_ids",
    "endpoint_prespecified",
    "washout_declared",
    "washout_duration_time_units",
    "follow_up_duration_time_units",
    "schedule",
    "rebound_definition",
    "control_applicability",
    "units",
}
ADVERSE_EXTRA_FIELDS = {"required_outcome_ids", "hazard_reference_arm_ids", "units"}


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
        super().__init__(
            max_retained=MAX_GAPS_RETAINED,
            sort_key=lambda item: json.dumps(item, sort_keys=True, separators=(",", ":")),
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


def _number(
    value: Any,
    name: str,
    *,
    nullable: bool = False,
    positive: bool = False,
    nonnegative: bool = False,
) -> float | None:
    if nullable and value is None:
        return None
    if type(value) not in (int, float):
        raise ValueError(f"{name} must be a finite number")
    try:
        number = float(value)
    except (OverflowError, ValueError) as error:
        raise ValueError(f"{name} must be a finite number") from error
    if not math.isfinite(number) or abs(number) > MAX_NATIVE_NUMBER:
        raise ValueError(f"{name} must be a finite number within the native bound")
    if positive and number <= 0:
        raise ValueError(f"{name} must be a positive finite number")
    if nonnegative and number < 0:
        raise ValueError(f"{name} must be a nonnegative finite number")
    return number


def _ids(value: Any, name: str, *, maximum: int = 512) -> list[str]:
    raw = _sequence(value, name)
    if len(raw) > maximum:
        raise ValueError(f"{name} exceeds {maximum} entries")
    items = [_text(item, f"{name}[{index}]") for index, item in enumerate(raw)]
    if len(set(items)) != len(items):
        raise ValueError(f"{name} must contain unique IDs")
    return sorted(items)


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


def _native_value(value: Any, name: str) -> Any:
    if value is None or type(value) is bool:
        return value
    if type(value) in (int, float):
        _number(value, name)
        return float(value)
    return _text(value, name, maximum=4000)


def _json_exact_equal(left: Any, right: Any) -> bool:
    return _strict_json.json_exact_equal(left, right, max_nesting=MAX_JSON_NESTING)


def load_organismal_function_empirical_input(path: str | Path) -> dict[str, Any]:
    """Read a regular file in bounded chunks as strict finite UTF-8 JSON."""
    raw = _strict_json.read_regular_bounded(path, MAX_INPUT_BYTES, "organismal-function empirical input")
    document = _strict_json.loads_strict_json(
        raw,
        "organismal-function empirical input",
        max_nesting=MAX_JSON_NESTING,
        parse_mode="float",
    )
    if not isinstance(document, dict):
        raise ValueError("organismal-function empirical input must be a JSON object")
    return document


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
    units = []
    for index, unit in enumerate(_registry(document["independent_units"], "independent_units", "unit_id", MAX_UNITS)):
        name = f"independent_units[{index}]"
        _keys(
            unit,
            required={"unit_id", "provenance", "description", "sex", "strain_id", "model_class", "age_cohort_class"},
            name=name,
        )
        sex = _text(unit["sex"], f"{name}.sex")
        if sex not in UNIT_SEX_VALUES:
            raise ValueError(f"{name}.sex is unsupported")
        model_class = _text(unit["model_class"], f"{name}.model_class")
        if model_class not in UNIT_MODEL_CLASSES:
            raise ValueError(f"{name}.model_class is unsupported")
        age_cohort_class = _text(unit["age_cohort_class"], f"{name}.age_cohort_class")
        if age_cohort_class not in UNIT_AGE_COHORT_CLASSES:
            raise ValueError(f"{name}.age_cohort_class is unsupported")
        units.append({
            "unit_id": unit["unit_id"],
            "provenance": _provenance(unit["provenance"], f"{name}.provenance"),
            "description": _text(unit["description"], f"{name}.description", maximum=4000),
            "sex": sex,
            "strain_id": _text(unit["strain_id"], f"{name}.strain_id", maximum=120),
            "model_class": model_class,
            "age_cohort_class": age_cohort_class,
        })
    units.sort(key=lambda item: item["unit_id"])
    unit_ids = {item["unit_id"] for item in units}

    endpoints = []
    for index, endpoint in enumerate(_registry(document["endpoints"], "endpoints", "endpoint_id", MAX_ENDPOINTS)):
        name = f"endpoints[{index}]"
        _keys(endpoint, required={"endpoint_id", "domain", "role", "description"}, name=name)
        _text(endpoint["domain"], f"{name}.domain")
        _text(endpoint["role"], f"{name}.role")
        if endpoint["domain"] not in FUNCTIONAL_DOMAINS:
            raise ValueError(f"{name}.domain is not a functional organismal domain")
        if endpoint["role"] not in ALL_ENDPOINT_ROLES:
            raise ValueError(f"{name}.role is unsupported")
        endpoints.append({
            "endpoint_id": endpoint["endpoint_id"],
            "domain": endpoint["domain"],
            "role": endpoint["role"],
            "description": _text(endpoint["description"], f"{name}.description", maximum=4000),
        })
    endpoints.sort(key=lambda item: item["endpoint_id"])

    assays = []
    for index, assay in enumerate(_registry(document["assays"], "assays", "assay_id", MAX_ASSAYS)):
        name = f"assays[{index}]"
        _keys(
            assay,
            required={"assay_id", "domain", "kind", "provenance", "direct_empirical", "direct_measurement", "description"},
            name=name,
        )
        _text(assay["domain"], f"{name}.domain")
        _text(assay["kind"], f"{name}.kind")
        if assay["domain"] not in FUNCTIONAL_DOMAINS:
            raise ValueError(f"{name}.domain is not a functional organismal domain")
        if assay["kind"] not in ALL_ASSAY_KINDS or assay["kind"] != DOMAIN_ASSAY_KIND[assay["domain"]]:
            raise ValueError(f"{name}.kind is incompatible with its native assay domain")
        assays.append({
            "assay_id": assay["assay_id"],
            "domain": assay["domain"],
            "kind": assay["kind"],
            "provenance": _provenance(assay["provenance"], f"{name}.provenance"),
            **_direct_flags(assay, name),
            "description": _text(assay["description"], f"{name}.description", maximum=4000),
        })
    assays.sort(key=lambda item: item["assay_id"])

    batches = []
    for index, batch in enumerate(_registry(document["batches"], "batches", "batch_id", MAX_BATCHES)):
        name = f"batches[{index}]"
        _keys(batch, required={"batch_id", "role", "description"}, name=name)
        _text(batch["role"], f"{name}.role")
        if batch["role"] not in BATCH_ROLES:
            raise ValueError(f"{name}.role is unsupported")
        batches.append({
            "batch_id": batch["batch_id"],
            "role": batch["role"],
            "description": _text(batch["description"], f"{name}.description", maximum=4000),
        })
    batches.sort(key=lambda item: item["batch_id"])

    arms = []
    owners: dict[str, str] = {}
    allocated: set[str] = set()
    for index, arm in enumerate(_registry(document["arms"], "arms", "arm_id", MAX_ARMS)):
        name = f"arms[{index}]"
        _keys(
            arm,
            required={
                "arm_id", "role", "comparator_kind", "control_class", "age_matched_to_treated",
                "unit_ids", "description",
            },
            name=name,
        )
        _text(arm["role"], f"{name}.role")
        if arm["role"] not in ("treated", "comparator"):
            raise ValueError(f"{name}.role must be treated or comparator")
        if arm["role"] == "treated":
            if any(arm[field] is not None for field in ("comparator_kind", "control_class", "age_matched_to_treated")):
                raise ValueError(f"{name} treated arm must have null comparator_kind, control_class, and age_matched_to_treated")
            comparator_kind = None
            control_class = None
            age_matched = None
        else:
            comparator_kind = _text(arm["comparator_kind"], f"{name}.comparator_kind")
            control_class = _text(arm["control_class"], f"{name}.control_class")
            if control_class not in COMPARATOR_CONTROL_CLASSES:
                raise ValueError(f"{name}.control_class is unsupported")
            if comparator_kind not in COMPARATOR_KINDS_BY_CLASS[control_class]:
                raise ValueError(f"{name}.comparator_kind is incompatible with its control_class")
            age_matched = _boolean(arm["age_matched_to_treated"], f"{name}.age_matched_to_treated")
        arm_unit_ids = _ids(arm["unit_ids"], f"{name}.unit_ids", maximum=MAX_UNITS)
        if not arm_unit_ids or any(unit_id not in unit_ids for unit_id in arm_unit_ids):
            raise ValueError(f"{name} must reference declared independent units")
        for unit_id in arm_unit_ids:
            owner_key = f"{arm['role']}:{unit_id}"
            if owner_key in owners:
                raise ValueError(f"independent unit {unit_id} is assigned to more than one {arm['role']} arm")
            owners[owner_key] = arm["arm_id"]
        allocated.update(arm_unit_ids)
        arms.append({
            "arm_id": arm["arm_id"],
            "role": arm["role"],
            "comparator_kind": comparator_kind,
            "control_class": control_class,
            "age_matched_to_treated": age_matched,
            "unit_ids": arm_unit_ids,
            "description": _text(arm["description"], f"{name}.description", maximum=4000),
        })
    if allocated != unit_ids:
        raise ValueError("every declared independent unit must be assigned to at least one structured arm; unallocated units are not allowed")
    arms.sort(key=lambda item: item["arm_id"])

    adverse_definitions = []
    for index, definition in enumerate(
        _registry(document["adverse_outcome_definitions"], "adverse_outcome_definitions", "outcome_id", MAX_ADVERSE_OUTCOME_DEFINITIONS)
    ):
        name = f"adverse_outcome_definitions[{index}]"
        _keys(definition, required={"outcome_id", "kind", "description"}, name=name)
        _text(definition["kind"], f"{name}.kind")
        if definition["kind"] not in ADVERSE_OUTCOME_KINDS:
            raise ValueError(f"{name}.kind is unsupported")
        adverse_definitions.append({
            "outcome_id": definition["outcome_id"],
            "kind": definition["kind"],
            "description": _text(definition["description"], f"{name}.description", maximum=4000),
        })
    adverse_definitions.sort(key=lambda item: item["outcome_id"])

    pathology_organs = []
    for index, organ in enumerate(_registry(document["pathology_organs"], "pathology_organs", "organ_id", MAX_PATHOLOGY_ORGANS)):
        name = f"pathology_organs[{index}]"
        _keys(organ, required={"organ_id", "organ_kind", "description"}, name=name)
        organ_kind = _text(organ["organ_kind"], f"{name}.organ_kind")
        if organ_kind not in REQUIRED_PATHOLOGY_ORGAN_KINDS:
            raise ValueError(f"{name}.organ_kind is unsupported")
        pathology_organs.append({
            "organ_id": organ["organ_id"],
            "organ_kind": organ_kind,
            "description": _text(organ["description"], f"{name}.description", maximum=4000),
        })
    pathology_organs.sort(key=lambda item: item["organ_id"])

    return {
        "independent_units": units,
        "arms": arms,
        "endpoints": endpoints,
        "assays": assays,
        "batches": batches,
        "qc_records": [],
        "adverse_outcome_definitions": adverse_definitions,
        "pathology_organs": pathology_organs,
        "unit_ids": unit_ids,
    }


def _validate_qc(value: Any, registries: Mapping[str, Any]) -> list[dict[str, Any]]:
    assays = {item["assay_id"]: item for item in registries["assays"]}
    records = []
    required = {
        "qc_id", "assay_id", "kind", "status", "provenance", "direct_empirical", "direct_measurement", "native_value", "native_unit",
    }
    for index, qc in enumerate(_registry(value, "qc_records", "qc_id", MAX_QC_RECORDS)):
        name = f"qc_records[{index}]"
        _keys(qc, required=required, name=name)
        _text(qc["assay_id"], f"{name}.assay_id")
        _text(qc["kind"], f"{name}.kind")
        assay = assays.get(qc["assay_id"])
        if assay is None:
            raise ValueError(f"{name}.assay_id is not declared")
        if qc["kind"] not in QC_ASSAY_KINDS:
            raise ValueError(f"{name}.kind is unsupported")
        if qc["kind"] not in QC_ASSAY_KINDS or assay["kind"] not in QC_ASSAY_KINDS[qc["kind"]]:
            raise ValueError(f"{name}.kind {qc['kind']} is incompatible with native assay kind {assay['kind']}")
        expected_kind = DOMAIN_QC_KIND[assay["domain"]]
        if qc["kind"] != expected_kind:
            raise ValueError(f"{name}.kind {qc['kind']} is incompatible with its assay domain; expected {expected_kind}")
        if qc["status"] not in ("measured", "not_assessed", "unevaluable"):
            raise ValueError(f"{name}.status is unsupported")
        native_value = _native_value(qc["native_value"], f"{name}.native_value")
        if qc["status"] != "measured" and native_value is not None:
            raise ValueError(f"{name}.native_value must be null unless status is measured")
        records.append({
            "qc_id": qc["qc_id"],
            "assay_id": qc["assay_id"],
            "kind": qc["kind"],
            "status": qc["status"],
            "provenance": _provenance(qc["provenance"], f"{name}.provenance"),
            **_direct_flags(qc, name),
            "native_value": native_value,
            "native_unit": _text(qc["native_unit"], f"{name}.native_unit", maximum=100),
        })
    records.sort(key=lambda item: item["qc_id"])
    return records


def _validate_observations(value: Any, registries: Mapping[str, Any]) -> list[dict[str, Any]]:
    endpoints = {item["endpoint_id"]: item for item in registries["endpoints"]}
    assays = {item["assay_id"]: item for item in registries["assays"]}
    units = {item["unit_id"]: item for item in registries["independent_units"]}
    arms = {item["arm_id"]: item for item in registries["arms"]}
    batches = {item["batch_id"]: item for item in registries["batches"]}
    observations = []
    per_unit: dict[str, int] = {}
    required_fields = {
        "observation_id", "domain", "endpoint_id", "assay_id", "unit_id", "arm_id", "phase", "measurement_kind", "time",
        "status", "provenance", "direct_empirical", "direct_measurement", "native_value", "native_unit", "batch_ids",
    }
    for index, observation in enumerate(_registry(value, "observations", "observation_id", MAX_OBSERVATIONS)):
        name = f"observations[{index}]"
        _keys(observation, required=required_fields, name=name)
        domain = _text(observation["domain"], f"{name}.domain")
        for field in (
            "endpoint_id", "assay_id", "unit_id", "arm_id", "phase", "measurement_kind", "status",
        ):
            _text(observation[field], f"{name}.{field}")
        if domain not in (*FUNCTIONAL_DOMAINS, DURABILITY_DOMAIN):
            raise ValueError(f"{name}.domain is unsupported for observations")
        endpoint = endpoints.get(observation["endpoint_id"])
        assay = assays.get(observation["assay_id"])
        unit = units.get(observation["unit_id"])
        arm = arms.get(observation["arm_id"])
        if endpoint is None or assay is None or unit is None or arm is None:
            raise ValueError(f"{name} references an undeclared endpoint, assay, independent unit, or arm")
        if domain in FUNCTIONAL_DOMAINS:
            if endpoint["domain"] != domain:
                raise ValueError(f"{name}.endpoint_id belongs to a different functional domain")
            if observation["measurement_kind"] not in FUNCTIONAL_MEASUREMENT_KINDS:
                raise ValueError(f"{name}.measurement_kind is invalid for a functional domain")
        elif endpoint["domain"] not in FUNCTIONAL_DOMAINS or observation["measurement_kind"] not in DURABILITY_MEASUREMENT_KINDS:
            raise ValueError(f"{name} durability observation must reference a functional endpoint and post_withdrawal_functional kind")
        if assay["domain"] != endpoint["domain"] or assay["kind"] != DOMAIN_ASSAY_KIND[endpoint["domain"]]:
            raise ValueError(f"{name} endpoint and assay domain/kind are incompatible")
        if observation["unit_id"] not in arm["unit_ids"]:
            raise ValueError(f"{name}.unit_id is not allocated to its declared arm")
        expected_phase, baseline = MEASUREMENT_PHASES[observation["measurement_kind"]]
        if observation["phase"] != expected_phase:
            raise ValueError(f"{name}.phase does not match its measurement_kind")
        time = _number(observation["time"], f"{name}.time", nonnegative=True)
        if (baseline and time != 0) or (not baseline and time <= 0):
            raise ValueError(f"{name}.time must be zero at baseline and positive otherwise")
        if observation["status"] not in ("measured", "not_assessed", "unevaluable"):
            raise ValueError(f"{name}.status is unsupported")
        native_value = _number(observation["native_value"], f"{name}.native_value", nullable=True)
        if observation["status"] != "measured" and native_value is not None:
            raise ValueError(f"{name}.native_value must be null unless status is measured")
        batch_ids = _ids(observation["batch_ids"], f"{name}.batch_ids", maximum=MAX_BATCHES)
        if any(batch_id not in batches for batch_id in batch_ids):
            raise ValueError(f"{name} references an undeclared batch")
        per_unit[observation["unit_id"]] = per_unit.get(observation["unit_id"], 0) + 1
        if per_unit[observation["unit_id"]] > MAX_OBSERVATIONS_PER_UNIT:
            raise ValueError(f"observations for independent unit {observation['unit_id']} exceed {MAX_OBSERVATIONS_PER_UNIT}")
        observations.append({
            "observation_id": observation["observation_id"],
            "domain": domain,
            "endpoint_id": observation["endpoint_id"],
            "assay_id": observation["assay_id"],
            "unit_id": observation["unit_id"],
            "arm_id": observation["arm_id"],
            "phase": observation["phase"],
            "measurement_kind": observation["measurement_kind"],
            "time": time,
            "status": observation["status"],
            "provenance": _provenance(observation["provenance"], f"{name}.provenance"),
            **_direct_flags(observation, name),
            "native_value": native_value,
            "native_unit": _text(observation["native_unit"], f"{name}.native_unit", maximum=100),
            "batch_ids": batch_ids,
        })
    observations.sort(key=lambda item: item["observation_id"])
    return observations


def _design(value: Any, name: str) -> dict[str, str]:
    item = _mapping(value, name)
    _keys(item, required={"mode", "description"}, name=name)
    if item["mode"] not in ("parallel_independent", "paired_within_unit"):
        raise ValueError(f"{name}.mode must be parallel_independent or paired_within_unit")
    return {"mode": item["mode"], "description": _text(item["description"], f"{name}.description", maximum=4000)}


def _arm_identifier_list(entry: Mapping[str, Any], field: str, role: str, arms: Mapping[str, Any], name: str) -> list[str]:
    ids = _ids(entry[field], f"{name}.{field}", maximum=MAX_ARMS)
    if any(arm_id not in arms or arms[arm_id]["role"] != role for arm_id in ids):
        raise ValueError(f"{name}.{field} references an invalid {role} arm")
    return ids


def _validate_schedule(value: Any, name: str, allowed_kinds: frozenset[str]) -> dict[str, Any]:
    schedule = _mapping(value, name)
    _keys(schedule, required={"prespecified", "required_assessments", "final_required_horizon", "description"}, name=name)
    raw_assessments = _sequence(schedule["required_assessments"], f"{name}.required_assessments")
    if len(raw_assessments) > MAX_SCHEDULE_ASSESSMENTS:
        raise ValueError(f"{name}.required_assessments exceeds {MAX_SCHEDULE_ASSESSMENTS} entries")
    assessments = []
    seen: set[tuple[float, str]] = set()
    for index, raw in enumerate(raw_assessments):
        assessment_name = f"{name}.required_assessments[{index}]"
        assessment = _mapping(raw, assessment_name)
        _keys(assessment, required={"time", "measurement_kind"}, name=assessment_name)
        kind = _text(assessment["measurement_kind"], f"{assessment_name}.measurement_kind")
        if kind not in allowed_kinds:
            raise ValueError(f"{assessment_name}.measurement_kind is unsupported for this schedule")
        time = _number(assessment["time"], f"{assessment_name}.time", nonnegative=True)
        _, baseline = MEASUREMENT_PHASES[kind]
        if (baseline and time != 0) or (not baseline and time <= 0):
            raise ValueError(f"{assessment_name}.time must be zero at baseline and positive otherwise")
        key = (time, kind)
        if key in seen:
            raise ValueError(f"{name}.required_assessments contains a duplicate time/measurement_kind")
        seen.add(key)
        assessments.append({"time": time, "measurement_kind": kind})
    assessments.sort(key=lambda item: (item["time"], item["measurement_kind"]))
    return {
        "prespecified": _boolean(schedule["prespecified"], f"{name}.prespecified"),
        "required_assessments": assessments,
        "final_required_horizon": _number(schedule["final_required_horizon"], f"{name}.final_required_horizon", positive=True),
        "description": _text(schedule["description"], f"{name}.description", maximum=4000),
    }


def _terminal_event_kind(value: Any, terminal_event: bool | None, name: str) -> str | None:
    if value is None:
        kind = None
    else:
        kind = _text(value, name)
        if kind not in TERMINAL_EVENT_KINDS:
            raise ValueError(f"{name} is unsupported")
    if terminal_event is True and kind is None:
        raise ValueError(f"{name} is required when terminal_event is true")
    if terminal_event is not True and kind is not None:
        raise ValueError(f"{name} must be null unless terminal_event is true")
    return kind


def _validate_functional_rows(value: Any, units: Mapping[str, Any], arms: Mapping[str, Any], name: str) -> list[dict[str, Any]]:
    raw_rows = _sequence(value, f"{name}.units")
    if len(raw_rows) > MAX_LEDGER_UNITS:
        raise ValueError(f"{name}.units exceeds {MAX_LEDGER_UNITS}")
    rows = []
    seen: set[tuple[str, str]] = set()
    required = {"unit_id", "arm_id", "attrited", "excluded", "terminal_event", "terminal_event_kind"}
    for index, raw in enumerate(raw_rows):
        row_name = f"{name}.units[{index}]"
        row = _mapping(raw, row_name)
        _keys(row, required=required, name=row_name)
        unit_id = _text(row["unit_id"], f"{row_name}.unit_id")
        arm_id = _text(row["arm_id"], f"{row_name}.arm_id")
        if unit_id not in units or arm_id not in arms:
            raise ValueError(f"{row_name} references an undeclared unit or arm")
        identity = (unit_id, arm_id)
        if identity in seen:
            raise ValueError(f"{name} contains duplicate unit/arm row: {unit_id}, {arm_id}")
        seen.add(identity)
        terminal_event = _nullable_boolean(row["terminal_event"], f"{row_name}.terminal_event")
        rows.append({
            "unit_id": unit_id,
            "arm_id": arm_id,
            "attrited": _nullable_boolean(row["attrited"], f"{row_name}.attrited"),
            "excluded": _nullable_boolean(row["excluded"], f"{row_name}.excluded"),
            "terminal_event": terminal_event,
            "terminal_event_kind": _terminal_event_kind(row["terminal_event_kind"], terminal_event, f"{row_name}.terminal_event_kind"),
        })
    rows.sort(key=lambda item: (item["unit_id"], item["arm_id"]))
    return rows


def _validate_durability_rows(value: Any, units: Mapping[str, Any], arms: Mapping[str, Any], name: str) -> list[dict[str, Any]]:
    raw_rows = _sequence(value, f"{name}.units")
    if len(raw_rows) > MAX_LEDGER_UNITS:
        raise ValueError(f"{name}.units exceeds {MAX_LEDGER_UNITS}")
    rows = []
    seen: set[tuple[str, str]] = set()
    required = {
        "unit_id", "arm_id", "attrited", "excluded", "terminal_event", "terminal_event_kind",
        "nonresponse", "rebound", "loss_of_function", "outcomes_inapplicable",
    }
    for index, raw in enumerate(raw_rows):
        row_name = f"{name}.units[{index}]"
        row = _mapping(raw, row_name)
        _keys(row, required=required, name=row_name)
        unit_id = _text(row["unit_id"], f"{row_name}.unit_id")
        arm_id = _text(row["arm_id"], f"{row_name}.arm_id")
        if unit_id not in units or arm_id not in arms:
            raise ValueError(f"{row_name} references an undeclared unit or arm")
        identity = (unit_id, arm_id)
        if identity in seen:
            raise ValueError(f"{name} contains duplicate unit/arm row: {unit_id}, {arm_id}")
        seen.add(identity)
        terminal_event = _nullable_boolean(row["terminal_event"], f"{row_name}.terminal_event")
        rows.append({
            "unit_id": unit_id,
            "arm_id": arm_id,
            "attrited": _nullable_boolean(row["attrited"], f"{row_name}.attrited"),
            "excluded": _nullable_boolean(row["excluded"], f"{row_name}.excluded"),
            "terminal_event": terminal_event,
            "terminal_event_kind": _terminal_event_kind(row["terminal_event_kind"], terminal_event, f"{row_name}.terminal_event_kind"),
            "nonresponse": _nullable_boolean(row["nonresponse"], f"{row_name}.nonresponse"),
            "rebound": _nullable_boolean(row["rebound"], f"{row_name}.rebound"),
            "loss_of_function": _nullable_boolean(row["loss_of_function"], f"{row_name}.loss_of_function"),
            "outcomes_inapplicable": _nullable_boolean(row["outcomes_inapplicable"], f"{row_name}.outcomes_inapplicable"),
        })
    rows.sort(key=lambda item: (item["unit_id"], item["arm_id"]))
    return rows


def _pathology_record(value: Any, name: str, organ_ids: set[str]) -> dict[str, Any]:
    item = _mapping(value, name)
    _keys(
        item,
        required={"status", "site_specific", "blinded", "organ_assessments", "provenance", "direct_empirical", "direct_measurement"},
        name=name,
    )
    if item["status"] not in ("measured", "not_assessed", "unevaluable"):
        raise ValueError(f"{name}.status is unsupported")
    raw_organs = _sequence(item["organ_assessments"], f"{name}.organ_assessments")
    if len(raw_organs) > MAX_PATHOLOGY_ORGANS:
        raise ValueError(f"{name}.organ_assessments exceeds {MAX_PATHOLOGY_ORGANS} entries")
    organ_assessments = []
    seen: set[str] = set()
    for index, raw in enumerate(raw_organs):
        organ_name = f"{name}.organ_assessments[{index}]"
        organ = _mapping(raw, organ_name)
        _keys(organ, required={"organ_id", "status", "finding"}, name=organ_name)
        organ_id = _text(organ["organ_id"], f"{organ_name}.organ_id")
        if organ_id not in organ_ids or organ_id in seen:
            raise ValueError(f"{organ_name}.organ_id must be declared and unique within pathology")
        seen.add(organ_id)
        if organ["status"] not in ("measured", "not_assessed", "unevaluable"):
            raise ValueError(f"{organ_name}.status is unsupported")
        if organ["finding"] is None:
            finding = None
        else:
            finding = _text(organ["finding"], f"{organ_name}.finding", maximum=2000)
        if organ["status"] == "measured" and finding is None:
            raise ValueError(f"{organ_name}.finding is required when organ status is measured")
        if organ["status"] != "measured" and finding is not None:
            raise ValueError(f"{organ_name}.finding must be null unless organ status is measured")
        organ_assessments.append({"organ_id": organ_id, "status": organ["status"], "finding": finding})
    organ_assessments.sort(key=lambda entry: entry["organ_id"])
    return {
        "status": item["status"],
        "site_specific": _boolean(item["site_specific"], f"{name}.site_specific"),
        "blinded": _boolean(item["blinded"], f"{name}.blinded"),
        "organ_assessments": organ_assessments,
        "provenance": _provenance(item["provenance"], f"{name}.provenance"),
        **_direct_flags(item, name),
    }


def _cause_assessment(value: Any, name: str) -> dict[str, Any]:
    item = _mapping(value, name)
    _keys(item, required={"status", "provenance", "direct_empirical", "direct_measurement"}, name=name)
    if item["status"] not in ("adjudicated", "not_assessed", "unevaluable"):
        raise ValueError(f"{name}.status is unsupported")
    return {
        "status": item["status"],
        "provenance": _provenance(item["provenance"], f"{name}.provenance"),
        **_direct_flags(item, name),
    }


def _validate_adverse_rows(
    value: Any,
    units: Mapping[str, Any],
    arms: Mapping[str, Any],
    definitions: Mapping[str, Any],
    organ_ids: set[str],
    name: str,
) -> list[dict[str, Any]]:
    raw_rows = _sequence(value, f"{name}.units")
    if len(raw_rows) > MAX_LEDGER_UNITS:
        raise ValueError(f"{name}.units exceeds {MAX_LEDGER_UNITS}")
    rows = []
    seen: set[tuple[str, str]] = set()
    required_fields = {
        "unit_id", "arm_id", "enrolled", "dosed", "surviving", "early_death", "necropsied", "excluded",
        "terminal_disposition", "pathology", "cause_assessment", "outcomes",
    }
    for index, raw in enumerate(raw_rows):
        row_name = f"{name}.units[{index}]"
        row = _mapping(raw, row_name)
        _keys(row, required=required_fields, name=row_name)
        unit_id = _text(row["unit_id"], f"{row_name}.unit_id")
        arm_id = _text(row["arm_id"], f"{row_name}.arm_id")
        if unit_id not in units or arm_id not in arms:
            raise ValueError(f"{row_name} references an undeclared unit or arm")
        identity = (unit_id, arm_id)
        if identity in seen:
            raise ValueError(f"{name} contains duplicate unit/arm row: {unit_id}, {arm_id}")
        seen.add(identity)
        disposition = row["terminal_disposition"]
        if disposition is None:
            normalized_disposition = None
        else:
            normalized_disposition = _text(disposition, f"{row_name}.terminal_disposition")
            if normalized_disposition not in TERMINAL_DISPOSITIONS:
                raise ValueError(f"{row_name}.terminal_disposition is unsupported")
        pathology = _pathology_record(row["pathology"], f"{row_name}.pathology", organ_ids)
        cause = _cause_assessment(row["cause_assessment"], f"{row_name}.cause_assessment")
        raw_outcomes = _sequence(row["outcomes"], f"{row_name}.outcomes")
        if len(raw_outcomes) > MAX_ADVERSE_OUTCOME_DEFINITIONS:
            raise ValueError(f"{row_name}.outcomes exceeds {MAX_ADVERSE_OUTCOME_DEFINITIONS}")
        outcomes = []
        seen_outcomes: set[str] = set()
        for outcome_index, raw_outcome in enumerate(raw_outcomes):
            outcome_name = f"{row_name}.outcomes[{outcome_index}]"
            outcome = _mapping(raw_outcome, outcome_name)
            _keys(outcome, required={"outcome_id", "present"}, name=outcome_name)
            outcome_id = _text(outcome["outcome_id"], f"{outcome_name}.outcome_id")
            if outcome_id not in definitions or outcome_id in seen_outcomes:
                raise ValueError(f"{outcome_name}.outcome_id must be declared and unique within the row")
            seen_outcomes.add(outcome_id)
            present = _nullable_boolean(outcome["present"], f"{outcome_name}.present")
            if pathology["status"] != "measured" and present is not None:
                raise ValueError(f"{outcome_name}.present must be null unless pathology status is measured")
            outcomes.append({"outcome_id": outcome_id, "present": present})
        outcomes.sort(key=lambda item: item["outcome_id"])
        rows.append({
            "unit_id": unit_id,
            "arm_id": arm_id,
            "enrolled": _nullable_boolean(row["enrolled"], f"{row_name}.enrolled"),
            "dosed": _nullable_boolean(row["dosed"], f"{row_name}.dosed"),
            "surviving": _nullable_boolean(row["surviving"], f"{row_name}.surviving"),
            "early_death": _nullable_boolean(row["early_death"], f"{row_name}.early_death"),
            "necropsied": _nullable_boolean(row["necropsied"], f"{row_name}.necropsied"),
            "excluded": _nullable_boolean(row["excluded"], f"{row_name}.excluded"),
            "terminal_disposition": normalized_disposition,
            "pathology": pathology,
            "cause_assessment": cause,
            "outcomes": outcomes,
        })
    rows.sort(key=lambda item: (item["unit_id"], item["arm_id"]))
    return rows


def _validate_evidence_ledger(value: Any, registries: Mapping[str, Any]) -> dict[str, Any]:
    raw = _mapping(value, "evidence_ledger")
    expected = set(DOMAIN_LEDGER_KEYS.values())
    _keys(raw, required=expected, name="evidence_ledger")
    arms = {item["arm_id"]: item for item in registries["arms"]}
    units = {item["unit_id"]: item for item in registries["independent_units"]}
    endpoints = {item["endpoint_id"]: item for item in registries["endpoints"]}
    definitions = {item["outcome_id"]: item for item in registries["adverse_outcome_definitions"]}
    organ_ids = {item["organ_id"] for item in registries["pathology_organs"]}
    ledger: dict[str, Any] = {}
    common = {"status", "provenance", "design", "treated_arm_ids", "comparator_arm_ids", "limitations"}
    for domain in EMPIRICAL_DOMAINS:
        key = DOMAIN_LEDGER_KEYS[domain]
        name = f"evidence_ledger.{key}"
        entry = _mapping(raw[key], name)
        if domain in FUNCTIONAL_DOMAINS:
            expected_fields = common | FUNCTIONAL_EXTRA_FIELDS
        elif domain == DURABILITY_DOMAIN:
            expected_fields = common | DURABILITY_EXTRA_FIELDS
        else:
            expected_fields = common | ADVERSE_EXTRA_FIELDS
        _keys(entry, required=expected_fields, name=name)
        normalized: dict[str, Any] = {
            "status": _status(entry["status"], f"{name}.status"),
            "provenance": _provenance(entry["provenance"], f"{name}.provenance"),
            "design": _design(entry["design"], f"{name}.design"),
            "limitations": _text(entry["limitations"], f"{name}.limitations", maximum=4000),
        }
        normalized["treated_arm_ids"] = _arm_identifier_list(entry, "treated_arm_ids", "treated", arms, name)
        normalized["comparator_arm_ids"] = _arm_identifier_list(entry, "comparator_arm_ids", "comparator", arms, name)
        if domain in FUNCTIONAL_DOMAINS:
            endpoint_ids = _ids(entry["required_endpoint_ids"], f"{name}.required_endpoint_ids", maximum=MAX_ENDPOINTS)
            if any(endpoint_id not in endpoints or endpoints[endpoint_id]["domain"] != domain for endpoint_id in endpoint_ids):
                raise ValueError(f"{name}.required_endpoint_ids must reference endpoints from its own functional domain")
            normalized.update({
                "required_endpoint_ids": endpoint_ids,
                "endpoint_prespecified": _boolean(entry["endpoint_prespecified"], f"{name}.endpoint_prespecified"),
                "effect_direction": _validate_effect_direction(entry["effect_direction"], f"{name}.effect_direction"),
                "research_relevance_threshold": _number(entry["research_relevance_threshold"], f"{name}.research_relevance_threshold", nullable=True, positive=True),
                "exposure_duration_time_units": _number(entry["exposure_duration_time_units"], f"{name}.exposure_duration_time_units", nullable=True, nonnegative=True),
                "follow_up_duration_time_units": _number(entry["follow_up_duration_time_units"], f"{name}.follow_up_duration_time_units", nullable=True, nonnegative=True),
                "schedule": _validate_schedule(entry["schedule"], f"{name}.schedule", FUNCTIONAL_MEASUREMENT_KINDS),
                "units": _validate_functional_rows(entry["units"], units, arms, name),
            })
        elif domain == DURABILITY_DOMAIN:
            endpoint_ids = _ids(entry["required_endpoint_ids"], f"{name}.required_endpoint_ids", maximum=MAX_ENDPOINTS)
            if any(endpoint_id not in endpoints or endpoints[endpoint_id]["domain"] not in FUNCTIONAL_DOMAINS for endpoint_id in endpoint_ids):
                raise ValueError(f"{name}.required_endpoint_ids must reference declared functional endpoints")
            rebound = _mapping(entry["rebound_definition"], f"{name}.rebound_definition")
            _keys(rebound, required={"prespecified", "description"}, name=f"{name}.rebound_definition")
            normalized.update({
                "required_endpoint_ids": endpoint_ids,
                "endpoint_prespecified": _boolean(entry["endpoint_prespecified"], f"{name}.endpoint_prespecified"),
                "washout_declared": _boolean(entry["washout_declared"], f"{name}.washout_declared"),
                "washout_duration_time_units": _number(entry["washout_duration_time_units"], f"{name}.washout_duration_time_units", nullable=True, nonnegative=True),
                "follow_up_duration_time_units": _number(entry["follow_up_duration_time_units"], f"{name}.follow_up_duration_time_units", nullable=True, nonnegative=True),
                "schedule": _validate_schedule(entry["schedule"], f"{name}.schedule", DURABILITY_MEASUREMENT_KINDS),
                "rebound_definition": {
                    "prespecified": _boolean(rebound["prespecified"], f"{name}.rebound_definition.prespecified"),
                    "description": _text(rebound["description"], f"{name}.rebound_definition.description", maximum=4000),
                },
                "control_applicability": _validate_control_applicability(entry["control_applicability"], f"{name}.control_applicability"),
                "units": _validate_durability_rows(entry["units"], units, arms, name),
            })
        else:
            required_outcomes = _ids(entry["required_outcome_ids"], f"{name}.required_outcome_ids", maximum=MAX_ADVERSE_OUTCOME_DEFINITIONS)
            if any(outcome_id not in definitions for outcome_id in required_outcomes):
                raise ValueError(f"{name}.required_outcome_ids must reference declared adverse outcomes")
            hazard_reference_arm_ids = _ids(entry["hazard_reference_arm_ids"], f"{name}.hazard_reference_arm_ids", maximum=MAX_ARMS)
            if any(
                arm_id not in arms
                or arms[arm_id]["role"] != "comparator"
                or arms[arm_id]["control_class"] != "positive_hazard_reference"
                for arm_id in hazard_reference_arm_ids
            ):
                raise ValueError(f"{name}.hazard_reference_arm_ids must reference positive_hazard_reference comparator arms")
            normalized.update({
                "required_outcome_ids": required_outcomes,
                "hazard_reference_arm_ids": hazard_reference_arm_ids,
                "units": _validate_adverse_rows(entry["units"], units, arms, definitions, organ_ids, name),
            })
        ledger[key] = normalized
    return ledger


def _validate_effect_direction(value: Any, name: str) -> str:
    if value not in EFFECT_DIRECTIONS:
        raise ValueError(f"{name} must be higher_is_better or lower_is_better")
    return value


def _validate_control_applicability(value: Any, name: str) -> dict[str, dict[str, Any]]:
    item = _mapping(value, name)
    _keys(item, required=set(DURABILITY_CONTROL_REQUIREMENTS), name=name)
    normalized: dict[str, dict[str, Any]] = {}
    for key in sorted(DURABILITY_CONTROL_REQUIREMENTS):
        declaration = _mapping(item[key], f"{name}.{key}")
        _keys(declaration, required={"applicable", "rationale"}, name=f"{name}.{key}")
        normalized[key] = {
            "applicable": _boolean(declaration["applicable"], f"{name}.{key}.applicable"),
            "rationale": _text(declaration["rationale"], f"{name}.{key}.rationale", maximum=2000),
        }
    return normalized


def _validate_intervention_metadata(value: Any) -> dict[str, Any]:
    name = "intervention_metadata"
    item = _mapping(value, name)
    _keys(
        item,
        required={
            "intervention_class", "delivery_vector_used", "reprogramming_intervention",
            "induction_window", "regimen", "post_induction_follow_up",
        },
        name=name,
    )
    intervention_class = _text(item["intervention_class"], f"{name}.intervention_class")
    if intervention_class not in INTERVENTION_CLASSES:
        raise ValueError(f"{name}.intervention_class is unsupported")
    induction = _mapping(item["induction_window"], f"{name}.induction_window")
    _keys(
        induction,
        required={"applicable", "start_time_units", "end_time_units", "rationale"},
        name=f"{name}.induction_window",
    )
    induction_applicable = _boolean(induction["applicable"], f"{name}.induction_window.applicable")
    start = _number(induction["start_time_units"], f"{name}.induction_window.start_time_units", nullable=True, nonnegative=True)
    end = _number(induction["end_time_units"], f"{name}.induction_window.end_time_units", nullable=True, nonnegative=True)
    if induction_applicable:
        if start is None or end is None or end <= start:
            raise ValueError(f"{name}.induction_window requires start < end times when applicable")
    elif start is not None or end is not None:
        raise ValueError(f"{name}.induction_window times must be null when not applicable")
    regimen = _mapping(item["regimen"], f"{name}.regimen")
    _keys(regimen, required={"applicable", "description", "rationale"}, name=f"{name}.regimen")
    regimen_applicable = _boolean(regimen["applicable"], f"{name}.regimen.applicable")
    if regimen["description"] is None:
        description = None
    else:
        description = _text(regimen["description"], f"{name}.regimen.description", maximum=4000)
    if regimen_applicable and description is None:
        raise ValueError(f"{name}.regimen.description is required when applicable")
    if not regimen_applicable and description is not None:
        raise ValueError(f"{name}.regimen.description must be null when not applicable")
    post = _mapping(item["post_induction_follow_up"], f"{name}.post_induction_follow_up")
    _keys(post, required={"applicable", "minimum_time_units", "rationale"}, name=f"{name}.post_induction_follow_up")
    post_applicable = _boolean(post["applicable"], f"{name}.post_induction_follow_up.applicable")
    minimum = _number(post["minimum_time_units"], f"{name}.post_induction_follow_up.minimum_time_units", nullable=True, positive=True)
    if post_applicable and minimum is None:
        raise ValueError(f"{name}.post_induction_follow_up.minimum_time_units is required when applicable")
    if not post_applicable and minimum is not None:
        raise ValueError(f"{name}.post_induction_follow_up.minimum_time_units must be null when not applicable")
    return {
        "intervention_class": intervention_class,
        "delivery_vector_used": _boolean(item["delivery_vector_used"], f"{name}.delivery_vector_used"),
        "reprogramming_intervention": _boolean(item["reprogramming_intervention"], f"{name}.reprogramming_intervention"),
        "induction_window": {
            "applicable": induction_applicable,
            "start_time_units": start,
            "end_time_units": end,
            "rationale": _text(induction["rationale"], f"{name}.induction_window.rationale", maximum=2000),
        },
        "regimen": {
            "applicable": regimen_applicable,
            "description": description,
            "rationale": _text(regimen["rationale"], f"{name}.regimen.rationale", maximum=2000),
        },
        "post_induction_follow_up": {
            "applicable": post_applicable,
            "minimum_time_units": minimum,
            "rationale": _text(post["rationale"], f"{name}.post_induction_follow_up.rationale", maximum=2000),
        },
    }


def _occurrence_status(record: Mapping[str, Any], assay: Mapping[str, Any] | None = None) -> str:
    if record["status"] in ("not_assessed", "unevaluable"):
        return record["status"]
    kind = record["provenance"]["record_kind"]
    if kind == "synthetic":
        return "synthetic_declared"
    if kind in ("derived", "model"):
        return "inferred_only"
    if not record["direct_empirical"] or not record["direct_measurement"]:
        return "inferred_only"
    if assay is not None and (
        assay["provenance"]["record_kind"] != "measured" or not assay["direct_empirical"] or not assay["direct_measurement"]
    ):
        return "inferred_only"
    if "native_value" in record and record["native_value"] is None:
        return "insufficient"
    return "measured_declared"


def _arm_maps(registries: Mapping[str, Any]) -> tuple[dict[str, Mapping[str, Any]], dict[str, set[str]]]:
    arms = {item["arm_id"]: item for item in registries["arms"]}
    arm_units = {item["arm_id"]: set(item["unit_ids"]) for item in registries["arms"]}
    return arms, arm_units


def _add_base_issues(issues: _Issues, entry: Mapping[str, Any], label: str, root_kind: str) -> str:
    kind = root_kind if root_kind != "measured" else entry["provenance"]["record_kind"]
    if kind != "measured":
        issues.add("non_measured_domain_provenance", f"{label} has {kind} dataset or domain provenance; it cannot satisfy a direct measured empirical gate.")
    if entry["status"] == "not_assessed":
        issues.add("not_assessed", f"{label} is not_assessed; missing evidence is not complete.")
    elif entry["status"] == "insufficient":
        issues.add("declared_insufficient", f"{label} is declared insufficient; attempted weak evidence is not complete.")
    return kind


def _make_gate(domain: str, entry: Mapping[str, Any], label: str, root_kind: str, issues: _Issues, occurrence_statuses: Sequence[str]) -> dict[str, Any]:
    kind = root_kind if root_kind != "measured" else entry["provenance"]["record_kind"]
    if entry["status"] in ("not_assessed", "insufficient"):
        status: str | None = entry["status"]
    elif kind == "synthetic":
        status = "synthetic_only"
    elif kind in ("derived", "model"):
        status = "inferred_only"
    else:
        status = None
    if not issues.reasons and not occurrence_statuses:
        issues.add("no_required_occurrences", f"{label} has no direct measured required occurrences.")
    if not issues.reasons and any(item != "measured_declared" for item in occurrence_statuses):
        issues.add("nonmeasured_required_occurrences", f"{label} contains nonmeasured required occurrences; every contributing occurrence must be direct measured.")
    if status is None:
        if any(item == "synthetic_declared" for item in occurrence_statuses):
            status = "synthetic_only"
        elif any(item == "inferred_only" for item in occurrence_statuses):
            status = "inferred_only"
        elif issues.reasons or any(item != "measured_declared" for item in occurrence_statuses):
            status = "insufficient"
        else:
            status = "measured_complete_for_research_evidence"
    gate_passed = (
        not issues.reasons
        and status == "measured_complete_for_research_evidence"
        and bool(occurrence_statuses)
        and all(item == "measured_declared" for item in occurrence_statuses)
    )
    if len(issues.reasons) > MAX_BLOCKING_REASONS:
        raise ValueError(f"{label} exceeds the graph-wide blocking-reason budget of {MAX_BLOCKING_REASONS}")
    return {
        "gate_id": domain,
        "domain": domain,
        "evidence_status": status,
        "gate_passed_for_research_evidence": gate_passed,
        "blocking_codes": sorted(set(issues.codes)),
        "blocking_reasons": list(issues.reasons),
    }


def _unit_metadata_analysis(unit: Mapping[str, Any]) -> tuple[list[str], list[str]]:
    unknown_or_mixed = []
    inconsistent = []
    if unit["sex"] not in ("female", "male"):
        unknown_or_mixed.append(f"sex={unit['sex']}")
    if unit["strain_id"].strip().lower() in UNKNOWN_METADATA_TOKENS:
        unknown_or_mixed.append(f"strain_id={unit['strain_id']}")
    if unit["model_class"] not in ("wild_type_aged", "wild_type_young", "progeroid", "other_model"):
        unknown_or_mixed.append(f"model_class={unit['model_class']}")
    if unit["age_cohort_class"] not in ("young_adult", "aged_adult", "progeroid_aged", "other"):
        unknown_or_mixed.append(f"age_cohort_class={unit['age_cohort_class']}")
    if unit["model_class"] == "wild_type_aged" and unit["age_cohort_class"] == "young_adult":
        inconsistent.append("wild_type_aged model cannot declare young_adult age/cohort class")
    if unit["model_class"] == "wild_type_young" and unit["age_cohort_class"] in ("aged_adult", "progeroid_aged"):
        inconsistent.append("wild_type_young model cannot declare an aged/progeroid age/cohort class")
    return unknown_or_mixed, inconsistent


def _unit_metadata_problems(unit: Mapping[str, Any]) -> list[str]:
    unknown_or_mixed, inconsistent = _unit_metadata_analysis(unit)
    return [*unknown_or_mixed, *inconsistent]


def _unit_provenance_accounting(domain: str, entry: Mapping[str, Any], registries: Mapping[str, Any]) -> dict[str, Any]:
    units = {item["unit_id"]: item for item in registries["independent_units"]}
    _, arm_units = _arm_maps(registries)
    issues: list[tuple[str, str]] = []
    statuses: list[str] = []
    assessments: list[dict[str, Any]] = []
    for arm_id in sorted(entry["treated_arm_ids"] + entry["comparator_arm_ids"]):
        measured_units = set()
        for unit_id in sorted(arm_units[arm_id]):
            unit = units[unit_id]
            kind = unit["provenance"]["record_kind"]
            status = "measured_declared" if kind == "measured" else "synthetic_declared" if kind == "synthetic" else "inferred_only"
            statuses.append(status)
            assessments.append({
                "domain": domain,
                "unit_id": unit_id,
                "arm_id": arm_id,
                "empirical_status": status,
                "record_kind": kind,
                "sex": unit["sex"],
                "strain_id": unit["strain_id"],
                "model_class": unit["model_class"],
                "age_cohort_class": unit["age_cohort_class"],
            })
            if kind == "measured":
                measured_units.add(unit_id)
            else:
                issues.append((
                    "nonmeasured_independent_unit_provenance",
                    f"{domain} independent unit {unit_id} in arm {arm_id} has {kind} provenance; contributing units must be measured and observation-direct.",
                ))
            unknown_or_mixed, inconsistent = _unit_metadata_analysis(unit)
            if unknown_or_mixed:
                issues.append((
                    "unknown_or_mixed_unit_metadata",
                    f"{domain} independent unit {unit_id} has unknown or mixed unstratified metadata: {', '.join(unknown_or_mixed)}.",
                ))
            if inconsistent:
                issues.append((
                    "inconsistent_unit_metadata",
                    f"{domain} independent unit {unit_id} has logically inconsistent metadata: {'; '.join(inconsistent)}.",
                ))
        if len(measured_units) < 2:
            issues.append((
                "fewer_than_two_measured_units",
                f"{domain} arm {arm_id} has fewer than two measured-provenance independent units; observations cannot launder unit provenance.",
            ))
    return {"issues": issues, "statuses": statuses, "assessments": assessments}


def _stratum_key(unit: Mapping[str, Any]) -> tuple[str, str, str, str]:
    return (
        unit["sex"],
        unit["strain_id"],
        unit["model_class"],
        unit["age_cohort_class"],
    )


def _stratum_label(key: tuple[str, str, str, str]) -> str:
    return f"sex={key[0]},strain_id={key[1]},model_class={key[2]},age_cohort_class={key[3]}"


def _negative_comparator_issues(
    issues: _Issues,
    entry: Mapping[str, Any],
    registries: Mapping[str, Any],
    label: str,
) -> None:
    arms, arm_units = _arm_maps(registries)
    units = {item["unit_id"]: item for item in registries["independent_units"]}
    selected_arms = sorted(set(entry["treated_arm_ids"] + entry["comparator_arm_ids"]))
    for arm_id in selected_arms:
        all_strata: dict[tuple[str, str, str, str], int] = {}
        measured_strata: dict[tuple[str, str, str, str], int] = {}
        for unit_id in sorted(arm_units[arm_id]):
            unit = units[unit_id]
            key = _stratum_key(unit)
            all_strata[key] = all_strata.get(key, 0) + 1
            if unit["provenance"]["record_kind"] == "measured":
                measured_strata[key] = measured_strata.get(key, 0) + 1
        for key in sorted(all_strata):
            if measured_strata.get(key, 0) < 2:
                issues.add(
                    "insufficient_measured_units_per_stratum",
                    f"{label} arm {arm_id} stratum ({_stratum_label(key)}) has {measured_strata.get(key, 0)} measured independent unit(s); at least two measured independent units are required in each arm/stratum.",
                )
    negative_arms = [
        arm_id for arm_id in entry["comparator_arm_ids"]
        if arms[arm_id]["control_class"] == "negative_control"
    ]
    age_matched_negative = [
        arm_id for arm_id in negative_arms if arms[arm_id]["age_matched_to_treated"] is True
    ]
    if not age_matched_negative:
        issues.add(
            "missing_age_matched_negative_comparator",
            f"{label} requires an age-matched negative comparator arm; a positive hazard/reference or young-reference arm is supplemental and cannot substitute.",
        )
    else:
        negative_strata = {
            _stratum_key(units[unit_id])
            for arm_id in age_matched_negative
            for unit_id in arm_units[arm_id]
        }
        for treated_id in sorted(entry["treated_arm_ids"]):
            treated_strata = {_stratum_key(units[unit_id]) for unit_id in arm_units[treated_id]}
            missing_in_negative = sorted(treated_strata - negative_strata)
            unmatched_in_negative = sorted(negative_strata - treated_strata)
            if missing_in_negative or unmatched_in_negative:
                missing_text = "; ".join(_stratum_label(key) for key in missing_in_negative) or "none"
                extra_text = "; ".join(_stratum_label(key) for key in unmatched_in_negative) or "none"
                issues.add(
                    "matched_cohort_stratum_mismatch",
                    f"{label} treated arm {treated_id} strata do not exactly match age-matched negative comparator strata on (sex, strain_id, model_class, age_cohort_class); treated strata missing in negative comparator: [{missing_text}]; unmatched negative-comparator strata: [{extra_text}].",
                )
    treated_strata_union = {
        _stratum_key(units[unit_id])
        for arm_id in entry["treated_arm_ids"]
        for unit_id in arm_units[arm_id]
    }
    hazard_arms = [
        arm_id for arm_id in entry["comparator_arm_ids"]
        if arms[arm_id]["control_class"] == "positive_hazard_reference"
    ]
    hazard_strata = {
        _stratum_key(units[unit_id])
        for arm_id in hazard_arms
        for unit_id in arm_units[arm_id]
    }
    unmatched_hazard = sorted(hazard_strata - treated_strata_union)
    if unmatched_hazard:
        issues.add(
            "hazard_reference_unmatched_stratum",
            f"{label} hazard/reference arm strata are not matched to treated strata and must not be silently pooled; unmatched strata: [{'; '.join(_stratum_label(key) for key in unmatched_hazard)}].",
        )


def _required_controls_for_intervention(document: Mapping[str, Any]) -> list[str]:
    metadata = document["intervention_metadata"]
    rule = INTERVENTION_CLASS_RULES[metadata["intervention_class"]]
    required = set(rule["required_controls"])
    if metadata["delivery_vector_used"] is True or metadata["intervention_class"] == "genetic_reprogramming":
        required.add("delivery_vector")
    if metadata["reprogramming_intervention"] is True or metadata["intervention_class"] == "genetic_reprogramming":
        required.add("young_reference")
    return sorted(required)


def _intervention_metadata_issues(
    document: Mapping[str, Any],
    label: str,
    follow_ups: Sequence[tuple[str, float | None]],
) -> list[tuple[str, str]]:
    metadata = document["intervention_metadata"]
    induction = metadata["induction_window"]
    regimen = metadata["regimen"]
    post = metadata["post_induction_follow_up"]
    class_rule = INTERVENTION_CLASS_RULES[metadata["intervention_class"]]
    controls = document["evidence_ledger"]["post_withdrawal_durability"]["control_applicability"]
    issues: list[tuple[str, str]] = []
    for flag_name in ("delivery_vector_used", "reprogramming_intervention"):
        expected = class_rule[flag_name]
        if expected is not None and metadata[flag_name] is not expected:
            issues.append((
                "intervention_class_flag_mismatch",
                f"{label} intervention_class {metadata['intervention_class']} requires {flag_name}={expected}; declared {metadata[flag_name]}.",
            ))
    induction_required = (
        metadata["delivery_vector_used"] is True
        or metadata["reprogramming_intervention"] is True
        or class_rule["induction_required"] is True
    )
    if induction_required and induction["applicable"] is not True:
        issues.append((
            "induction_window_required_for_intervention",
            f"{label} delivery-vector, reprogramming, or class-declared intervention requires an applicable declared induction window.",
        ))
    if (induction_required or induction["applicable"] is True) and regimen["applicable"] is not True:
        issues.append((
            "regimen_required_for_intervention",
            f"{label} intervention requires an applicable declared structured regimen.",
        ))
    if induction["applicable"] is True and post["applicable"] is not True:
        issues.append((
            "post_induction_follow_up_required_after_induction",
            f"{label} declared induction window requires an applicable positive post-induction follow-up safety margin.",
        ))
    if post["applicable"] is True and induction["applicable"] is not True:
        issues.append((
            "post_induction_follow_up_without_induction_window",
            f"{label} post-induction follow-up is applicable but no induction window is applicable.",
        ))
    if post["applicable"] is True and induction["applicable"] is True:
        end_time = induction["end_time_units"]
        minimum = post["minimum_time_units"]
        for name, follow_up in follow_ups:
            if (
                follow_up is None
                or end_time is None
                or minimum is None
                or not _empirical_core.decimal_ge_gap(follow_up, end_time, minimum)
            ):
                issues.append((
                    "post_induction_follow_up_safety_margin_insufficient",
                    f"{label} {name} follow-up {follow_up} does not provide the declared positive post-induction safety margin after induction end {end_time} with minimum {minimum}.",
                ))
    arms = {item["arm_id"]: item for item in document["arms"]}
    selected_comparators = document["evidence_ledger"]["post_withdrawal_durability"]["comparator_arm_ids"]
    for control_name in _required_controls_for_intervention(document):
        if controls[control_name]["applicable"] is not True:
            code = {
                "delivery_vector": "delivery_vector_control_not_applicable",
                "young_reference": "young_reference_control_not_applicable",
            }.get(control_name, "required_durability_control_not_applicable")
            issues.append((
                code,
                f"{label} intervention class/flags require {control_name} control applicability true; non-applicable rationale cannot launder a required control.",
            ))
        else:
            allowed_kinds = DURABILITY_CONTROL_REQUIREMENTS[control_name]
            represented = []
            for arm_id in selected_comparators:
                arm = arms[arm_id]
                if arm["comparator_kind"] not in allowed_kinds:
                    continue
                if control_name == "young_reference":
                    if arm["control_class"] == "young_reference":
                        represented.append(arm_id)
                elif arm["control_class"] == "negative_control":
                    represented.append(arm_id)
            if not represented:
                issues.append((
                    "intervention_required_control_missing_arm",
                    f"{label} requires applicable {control_name} control but no selected durability comparator arm represents it.",
                ))
    if induction["applicable"] is True:
        start_time = induction["start_time_units"]
        end_time = induction["end_time_units"]
        for functional_domain in FUNCTIONAL_DOMAINS:
            entry = document["evidence_ledger"][DOMAIN_LEDGER_KEYS[functional_domain]]
            exposure = entry["exposure_duration_time_units"]
            if (
                start_time is not None
                and end_time is not None
                and exposure is not None
                and (end_time > exposure or start_time >= exposure)
            ):
                issues.append((
                    "induction_window_outside_exposure",
                    f"{label} induction window {start_time}-{end_time} lies outside {functional_domain} exposure duration {exposure}.",
                ))
            horizon = entry["schedule"]["final_required_horizon"]
            if end_time is not None and horizon < end_time:
                issues.append((
                    "final_horizon_before_induction_end",
                    f"{label} {functional_domain} final horizon {horizon} precedes induction end {end_time}.",
                ))
            for assessment in entry["schedule"]["required_assessments"]:
                if assessment["measurement_kind"] == "withdrawal_functional" and end_time is not None and assessment["time"] < end_time:
                    issues.append((
                        "withdrawal_before_induction_end",
                        f"{label} {functional_domain} withdrawal assessment at {assessment['time']} precedes induction end {end_time}.",
                    ))
    return issues


def _adverse_hazard_reference_issues(
    issues: _Issues,
    entry: Mapping[str, Any],
    label: str,
) -> None:
    hazard_ids = entry["hazard_reference_arm_ids"]
    if not hazard_ids:
        issues.add(
            "missing_hazard_reference_control",
            f"{label} must separately represent the required positive hazard/reference control arm.",
        )
    selected = set(entry["comparator_arm_ids"])
    for arm_id in hazard_ids:
        if arm_id not in selected:
            issues.add(
                "hazard_reference_arm_not_selected",
                f"{label} hazard/reference control arm {arm_id} must be selected as a comparator arm and included in adverse ITT rows.",
            )


def _durability_control_issues(
    issues: _Issues,
    entry: Mapping[str, Any],
    registries: Mapping[str, Any],
    document: Mapping[str, Any],
    label: str,
) -> None:
    arms, _ = _arm_maps(registries)
    selected_comparators = entry["comparator_arm_ids"]
    controls = entry["control_applicability"]
    for control_name in sorted(DURABILITY_CONTROL_REQUIREMENTS):
        if controls[control_name]["applicable"] is not True:
            continue
        allowed_kinds = DURABILITY_CONTROL_REQUIREMENTS[control_name]
        matches = []
        for arm_id in selected_comparators:
            arm = arms[arm_id]
            if arm["comparator_kind"] not in allowed_kinds:
                continue
            if control_name == "young_reference":
                if arm["control_class"] == "young_reference":
                    matches.append(arm_id)
            elif arm["control_class"] == "negative_control":
                matches.append(arm_id)
        if not matches:
            issues.add(
                "applicable_durability_control_missing_arm",
                f"{label} declares {control_name} control applicable but no selected comparator arm represents it with the expected control class and modality.",
            )
    metadata = document["intervention_metadata"]
    if metadata["delivery_vector_used"] is True and controls["delivery_vector"]["applicable"] is not True:
        issues.add(
            "delivery_vector_control_not_applicable",
            f"{label} delivery-vector intervention requires delivery_vector control applicability true and a represented comparator.",
        )
    if metadata["reprogramming_intervention"] is True and controls["young_reference"]["applicable"] is not True:
        issues.add(
            "young_reference_control_not_applicable",
            f"{label} reprogramming intervention requires young_reference control applicability true and a represented comparator.",
        )


def _design_issues(issues: _Issues, entry: Mapping[str, Any], arm_units: Mapping[str, set[str]], label: str) -> None:
    treated = entry["treated_arm_ids"]
    comparators = entry["comparator_arm_ids"]
    if not treated or not comparators:
        issues.add("missing_structured_arms", f"{label} requires structured treated and comparator arms; a comparator text label alone cannot pass.")
    for arm_id in treated + comparators:
        if len(arm_units[arm_id]) < 2:
            issues.add("fewer_than_two_independent_units", f"{label} arm {arm_id} has fewer than two independent units; technical replicates do not increase n.")
    for treated_id in treated:
        for comparator_id in comparators:
            treated_units = arm_units[treated_id]
            comparator_units = arm_units[comparator_id]
            if entry["design"]["mode"] == "parallel_independent" and treated_units & comparator_units:
                issues.add("parallel_disjoint_allocation_overlap", f"{label} parallel arms {treated_id} and {comparator_id} overlap independent-unit allocation.")
            if entry["design"]["mode"] == "paired_within_unit" and treated_units != comparator_units:
                issues.add("paired_within_unit_allocation_mismatch", f"{label} paired arms {treated_id} and {comparator_id} do not have identical within-unit allocation.")


def _matching_assessments(
    domain_observations: Sequence[Mapping[str, Any]],
    assessments: Mapping[str, str],
    endpoint_id: str,
    arm_id: str,
    unit_id: str,
    kind: str,
    time: float,
) -> tuple[list[Mapping[str, Any]], list[Mapping[str, Any]], list[str]]:
    matching = [
        item for item in domain_observations
        if item["endpoint_id"] == endpoint_id
        and item["arm_id"] == arm_id
        and item["unit_id"] == unit_id
        and item["measurement_kind"] == kind
        and item["time"] == time
    ]
    direct = [item for item in matching if assessments[item["observation_id"]] == "measured_declared"]
    nonmeasured = sorted(item["observation_id"] for item in matching if assessments[item["observation_id"]] != "measured_declared")
    return matching, direct, nonmeasured


def _require_assessment(
    issues: _Issues,
    gaps: _Gaps,
    counts: dict[str, int],
    domain_observations: Sequence[Mapping[str, Any]],
    assessments: Mapping[str, str],
    domain: str,
    endpoint_id: str,
    arm_id: str,
    unit_id: str,
    kind: str,
    time: float,
) -> list[Mapping[str, Any]]:
    counts["required_combinations"] += 1
    matching, direct, nonmeasured = _matching_assessments(
        domain_observations, assessments, endpoint_id, arm_id, unit_id, kind, time
    )
    conflict = len({(item["native_value"], item["native_unit"]) for item in direct}) > 1
    if direct and not nonmeasured and not conflict:
        counts["complete_combinations"] += 1
        return direct
    if not direct:
        reason = "missing_required_assessment"
    elif nonmeasured:
        reason = "nonmeasured_required_assessment"
    else:
        reason = "conflicting_required_assessment"
    gaps.add({
        "endpoint_id": endpoint_id,
        "arm_id": arm_id,
        "unit_id": unit_id,
        "measurement_kind": kind,
        "time": time,
        "reason": reason,
        "matching_observation_ids": sorted(item["observation_id"] for item in matching),
        "nonmeasured_observation_ids": nonmeasured,
    })
    if not direct:
        issues.add(
            "missing_or_nonmeasured_required_assessment",
            f"{domain} requires a direct measured {kind} assessment at time {time} for endpoint {endpoint_id}, arm {arm_id}, unit {unit_id}.",
        )
    elif nonmeasured:
        issues.add(
            "missing_or_nonmeasured_required_assessment",
            f"{domain} required {kind} assessment at time {time} for endpoint {endpoint_id}, arm {arm_id}, unit {unit_id} includes nonmeasured records.",
        )
    if conflict:
        issues.add(
            "contradictory_repeated_required_assessment",
            f"{domain} endpoint {endpoint_id}, arm {arm_id}, unit {unit_id} has contradictory repeated direct values at {kind} time {time}.",
        )
    return direct


def _unique_direct_pair(direct: Sequence[Mapping[str, Any]]) -> tuple[float | None, str | None, str | None]:
    if not direct:
        return None, None, None
    pairs = {(item["native_value"], item["native_unit"]) for item in direct}
    if len(pairs) != 1:
        return None, None, None
    value, unit = next(iter(pairs))
    observation_id = sorted(item["observation_id"] for item in direct)[0]
    return value, unit, observation_id


def _qc_issues(
    issues: _Issues,
    label: str,
    assay_ids: Sequence[str],
    qc_records: Sequence[Mapping[str, Any]],
    assays: Mapping[str, Mapping[str, Any]],
    statuses: list[str],
) -> None:
    for assay_id in sorted(set(assay_ids)):
        assay = assays[assay_id]
        required_kind = DOMAIN_QC_KIND[assay["domain"]]
        records = [item for item in qc_records if item["assay_id"] == assay_id and item["kind"] == required_kind]
        if not records:
            issues.add("missing_domain_qc", f"{label} lacks required {required_kind} QC for assay {assay_id}.")
            statuses.append("not_assessed")
            continue
        for record in records:
            status = _occurrence_status(record, assay)
            statuses.append(status)
            if status != "measured_declared":
                issues.add("nonmeasured_domain_qc", f"{label} QC {record['qc_id']} ({required_kind}, {assay_id}) is {status}, not a direct measured occurrence.")


def _batch_issues(
    issues: _Issues,
    domain: str,
    domain_observations: Sequence[Mapping[str, Any]],
    assessments: Mapping[str, str],
    registries: Mapping[str, Any],
    entry: Mapping[str, Any],
) -> None:
    batches = {item["batch_id"]: item for item in registries["batches"]}
    direct = [item for item in domain_observations if assessments[item["observation_id"]] == "measured_declared"]
    for observation in direct:
        if not any(batches[batch_id]["role"] == "assessment_batch" for batch_id in observation["batch_ids"]):
            issues.add(
                "missing_assessment_batch",
                f"{domain} direct observation {observation['observation_id']} lacks an assessment_batch batch assignment.",
            )
    for treated_id in sorted(entry["treated_arm_ids"]):
        treated = [item for item in direct if item["arm_id"] == treated_id]
        for comparator_id in sorted(entry["comparator_arm_ids"]):
            comparators = [item for item in direct if item["arm_id"] == comparator_id]
            roles = sorted({batches[batch_id]["role"] for item in treated + comparators for batch_id in item["batch_ids"]})
            for role in roles:
                left = {batch_id for item in treated for batch_id in item["batch_ids"] if batches[batch_id]["role"] == role}
                right = {batch_id for item in comparators for batch_id in item["batch_ids"] if batches[batch_id]["role"] == role}
                if left and right and left.isdisjoint(right):
                    issues.add(
                        "perfect_batch_confounding",
                        f"{domain} treated arm {treated_id} versus comparator arm {comparator_id} has perfectly confounded {role} batches; another treated arm or matched batch cannot cancel this role.",
                    )


def _arm_accounting(entry: Mapping[str, Any], registries: Mapping[str, Any]) -> tuple[list[dict[str, Any]], int]:
    arms, arm_units = _arm_maps(registries)
    unit_kinds = {item["unit_id"]: item["provenance"]["record_kind"] for item in registries["independent_units"]}
    seen_arms = sorted(set(entry["treated_arm_ids"] + entry["comparator_arm_ids"]))
    records = []
    union_units: set[str] = set()
    for arm_id in seen_arms:
        units = arm_units[arm_id]
        union_units.update(units)
        records.append({
            "arm_id": arm_id,
            "role": arms[arm_id]["role"],
            "comparator_kind": arms[arm_id]["comparator_kind"],
            "independent_unit_count": len(units),
            "measured_independent_unit_count": sum(unit_kinds[unit_id] == "measured" for unit_id in units),
        })
    return records, len(union_units)


def _required_completer_arms(entry: Mapping[str, Any], registries: Mapping[str, Any]) -> list[str]:
    arms, _ = _arm_maps(registries)
    treated = set(entry["treated_arm_ids"])
    matched_negative = {
        arm_id for arm_id in entry["comparator_arm_ids"]
        if arms[arm_id]["control_class"] == "negative_control" and arms[arm_id]["age_matched_to_treated"] is True
    }
    return sorted(treated | matched_negative)


def _build_domain_cohort_stratification(
    entry: Mapping[str, Any],
    registries: Mapping[str, Any],
    row_by_pair: Mapping[tuple[str, str], Mapping[str, Any]],
    completer_pairs: set[tuple[str, str]],
    final_assessed_pairs: set[tuple[str, str]],
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    arms, arm_units = _arm_maps(registries)
    units = {item["unit_id"]: item for item in registries["independent_units"]}
    selected_arms = sorted(set(entry["treated_arm_ids"] + entry["comparator_arm_ids"]))
    strata_keys = sorted({
        _stratum_key(units[unit_id])
        for arm_id in selected_arms
        for unit_id in arm_units[arm_id]
    })
    strata = []
    for key in strata_keys:
        arm_denominators = []
        for arm_id in selected_arms:
            arm_stratum_units = sorted(
                unit_id for unit_id in arm_units[arm_id] if _stratum_key(units[unit_id]) == key
            )
            rows = [
                row_by_pair[(unit_id, arm_id)]
                for unit_id in arm_stratum_units
                if (unit_id, arm_id) in row_by_pair
            ]
            completers = sorted(
                unit_id for unit_id in arm_stratum_units if (unit_id, arm_id) in completer_pairs
            )
            final_assessed = sorted(
                unit_id for unit_id in arm_stratum_units if (unit_id, arm_id) in final_assessed_pairs
            )
            arm_denominators.append({
                "arm_id": arm_id,
                "role": arms[arm_id]["role"],
                "control_class": arms[arm_id]["control_class"],
                "comparator_kind": arms[arm_id]["comparator_kind"],
                "initial_denominator": len(arm_stratum_units),
                "measured_initial_denominator": sum(
                    units[unit_id]["provenance"]["record_kind"] == "measured" for unit_id in arm_stratum_units
                ),
                "final_completer_denominator": len(completers),
                "final_assessed_denominator": len(final_assessed),
                "completer_unit_ids": completers,
                "attrited_count": sum(row["attrited"] is True for row in rows),
                "excluded_count": sum(row["excluded"] is True for row in rows),
                "terminal_event_count": sum(row["terminal_event"] is True for row in rows),
            })
        stratum_unit_ids = sorted({
            unit_id for arm_id in selected_arms for unit_id in arm_units[arm_id]
            if _stratum_key(units[unit_id]) == key
        })
        strata.append({
            "sex": key[0],
            "strain_id": key[1],
            "model_class": key[2],
            "age_cohort_class": key[3],
            "unit_ids": stratum_unit_ids,
            "arm_ids": sorted({
                item["arm_id"] for item in arm_denominators if item["initial_denominator"] > 0
            }),
            "initial_allocated_unit_count": len(stratum_unit_ids),
            "initial_arm_allocation_count": sum(item["initial_denominator"] for item in arm_denominators),
            "measured_initial_arm_allocation_count": sum(
                item["measured_initial_denominator"] for item in arm_denominators
            ),
            "final_completer_arm_row_count": sum(
                item["final_completer_denominator"] for item in arm_denominators
            ),
            "final_assessed_arm_row_count": sum(
                item["final_assessed_denominator"] for item in arm_denominators
            ),
            "arm_denominators": arm_denominators,
        })
    metadata_complete = all(
        not _unit_metadata_problems(units[unit_id])
        for arm_id in selected_arms
        for unit_id in arm_units[arm_id]
    )
    return strata, metadata_complete


def _per_stratum_completer_issues(
    issues: _Issues,
    entry: Mapping[str, Any],
    registries: Mapping[str, Any],
    completer_pairs: set[tuple[str, str]],
    label: str,
    code: str,
    kind_label: str,
) -> None:
    arms, arm_units = _arm_maps(registries)
    units = {item["unit_id"]: item for item in registries["independent_units"]}
    required_arms = _required_completer_arms(entry, registries)
    treated_strata = sorted({
        _stratum_key(units[unit_id])
        for arm_id in entry["treated_arm_ids"]
        for unit_id in arm_units[arm_id]
    })
    for arm_id in required_arms:
        for key in treated_strata:
            count = sum(
                1
                for unit_id in arm_units[arm_id]
                if _stratum_key(units[unit_id]) == key and (unit_id, arm_id) in completer_pairs
            )
            if count < 2:
                issues.add(
                    code,
                    f"{label} arm {arm_id} stratum ({_stratum_label(key)}) has {count} eligible {kind_label} completer(s); at least two eligible completers are required per treated and matched negative-comparator arm in every required cohort stratum; baseline-only terminal units do not count.",
                )


def _functional_gate(
    domain: str,
    key: str,
    root_kind: str,
    document: Mapping[str, Any],
    registries: Mapping[str, Any],
    observations: Sequence[Mapping[str, Any]],
    assessments: Mapping[str, str],
    qc_records: Sequence[Mapping[str, Any]],
    unit_accounting: Mapping[str, Any],
) -> tuple[dict[str, Any], dict[str, Any]]:
    issues = _Issues()
    gaps = _Gaps()
    entry = document["evidence_ledger"][key]
    _add_base_issues(issues, entry, domain, root_kind)
    _, arm_units = _arm_maps(registries)
    endpoints = {item["endpoint_id"]: item for item in registries["endpoints"]}
    assays = {item["assay_id"]: item for item in registries["assays"]}
    _design_issues(issues, entry, arm_units, domain)
    _negative_comparator_issues(issues, entry, registries, domain)
    issues.extend(unit_accounting["issues"])
    issues.extend(_intervention_metadata_issues(document, domain, [(domain, entry["follow_up_duration_time_units"])]))
    statuses: list[str] = []
    required_endpoints = entry["required_endpoint_ids"]
    if not required_endpoints:
        issues.add("missing_required_endpoints", f"{domain} has no required native functional endpoint identities.")
    for endpoint_id in required_endpoints:
        endpoint = endpoints[endpoint_id]
        if endpoint["role"] not in FUNCTIONAL_ENDPOINT_ROLES[domain]:
            issues.add(
                "proxy_or_incompatible_endpoint_role",
                f"{domain} endpoint {endpoint_id} role {endpoint['role']} is not an allowed {domain} functional endpoint; proxies and molecular or resting biomarkers cannot substitute.",
            )
    if not entry["endpoint_prespecified"]:
        issues.add("endpoint_not_prespecified", f"{domain} endpoint identity is not prespecified.")
    exposure = entry["exposure_duration_time_units"]
    follow_up = entry["follow_up_duration_time_units"]
    if exposure is None or exposure <= 0:
        issues.add("missing_exposure_duration", f"{domain} requires a positive declared exposure duration.")
    if follow_up is None or follow_up <= 0:
        issues.add("missing_follow_up_duration", f"{domain} requires a positive declared final follow-up duration.")
    if exposure is not None and follow_up is not None and exposure > follow_up:
        issues.add("exposure_exceeds_follow_up", f"{domain} exposure duration cannot exceed the declared final follow-up horizon.")
    schedule = entry["schedule"]
    schedule_assessments = schedule["required_assessments"]
    horizon = schedule["final_required_horizon"]
    if not schedule["prespecified"]:
        issues.add("schedule_not_prespecified", f"{domain} assessment schedule is not prespecified.")
    if not schedule_assessments:
        issues.add("empty_required_schedule", f"{domain} has no prespecified required assessments.")
    if not any(item["measurement_kind"] == "baseline_functional" and item["time"] == 0 for item in schedule_assessments):
        issues.add("missing_baseline_required_assessment", f"{domain} schedule lacks a baseline_functional assessment at time zero.")
    intervention_items = [item for item in schedule_assessments if item["measurement_kind"] == "intervention_functional"]
    withdrawal_items = [item for item in schedule_assessments if item["measurement_kind"] == "withdrawal_functional"]
    if not intervention_items:
        issues.add("missing_intervention_required_assessment", f"{domain} schedule lacks an intervention_functional assessment during the declared intervention period.")
    if not withdrawal_items:
        issues.add("missing_withdrawal_required_assessment", f"{domain} schedule lacks a withdrawal_functional assessment before the final horizon.")
    if not any(item["measurement_kind"] == "final_functional" and item["time"] == horizon for item in schedule_assessments):
        issues.add("missing_final_required_assessment_at_horizon", f"{domain} schedule lacks a final_functional assessment at the declared final required horizon.")
    if follow_up is not None and horizon != follow_up:
        issues.add(
            "final_horizon_follow_up_mismatch",
            f"{domain} final_required_horizon must equal follow_up_duration_time_units; declared horizon {horizon} and follow-up {follow_up} must reconcile exactly.",
        )
    if any(item["time"] > horizon for item in schedule_assessments):
        issues.add("required_assessment_after_final_horizon", f"{domain} one or more required assessments occur after the declared final horizon.")
    if follow_up is not None and any(item["time"] > follow_up for item in schedule_assessments):
        issues.add("required_assessment_exceeds_follow_up", f"{domain} one or more required assessments exceed declared follow-up.")
    if exposure is not None and exposure > 0:
        if any(item["time"] > exposure for item in intervention_items):
            issues.add("intervention_assessment_after_exposure_end", f"{domain} intervention_functional assessments must occur within the declared exposure duration.")
        if any(item["time"] < exposure for item in withdrawal_items):
            issues.add("withdrawal_assessment_before_exposure_end", f"{domain} withdrawal_functional assessments must occur at or after the declared exposure duration.")
    if exposure is not None and horizon < exposure:
        issues.add("final_horizon_before_exposure_end", f"{domain} final required horizon precedes the declared exposure duration.")
    selected_arms = entry["treated_arm_ids"] + entry["comparator_arm_ids"]
    declared_pairs = {(unit_id, arm_id) for arm_id in selected_arms for unit_id in arm_units[arm_id]}
    row_by_pair = {(row["unit_id"], row["arm_id"]): row for row in entry["units"]}
    if set(row_by_pair) != declared_pairs:
        issues.add(
            "itt_allocation_mismatch",
            f"{domain} row-derived ITT unit/arm accounting does not reconcile the structured arm allocation; paired units still count once per arm.",
        )
    for unit_id, arm_id in sorted(set(row_by_pair) - declared_pairs):
        issues.add(
            "row_outside_structured_allocation",
            f"{domain} unit/arm row {unit_id}/{arm_id} lies outside its structured arm allocation.",
        )
    if entry["design"]["mode"] == "paired_within_unit":
        by_unit: dict[str, list[tuple[Any, ...]]] = {}
        for row in entry["units"]:
            if row["arm_id"] in set(selected_arms):
                by_unit.setdefault(row["unit_id"], []).append((
                    row["attrited"], row["excluded"], row["terminal_event"], row["terminal_event_kind"],
                ))
        for unit_id, dispositions in sorted(by_unit.items()):
            if len(dispositions) > 1 and len(set(dispositions)) > 1:
                issues.add("paired_disposition_mismatch", f"{domain} paired unit {unit_id} has inconsistent terminal dispositions across arms.")
    domain_observations = [item for item in observations if item["domain"] == domain]
    for observation in domain_observations:
        status = assessments[observation["observation_id"]]
        if status != "measured_declared":
            issues.add(
                "nonmeasured_observation",
                f"{domain} observation {observation['observation_id']} is {status}; a measured assay/root cannot launder nonmeasured observations.",
            )
        if follow_up is not None and observation["time"] > follow_up:
            issues.add(
                "observation_after_declared_follow_up",
                f"{domain} observation {observation['observation_id']} occurs after the declared follow-up horizon and cannot fill gaps.",
            )
        if (
            observation["measurement_kind"] == "final_functional"
            and follow_up is not None
            and observation["time"] != follow_up
        ):
            issues.add(
                "final_assessment_not_at_declared_follow_up",
                f"{domain} final observation {observation['observation_id']} occurs at time {observation['time']} rather than the declared follow-up boundary {follow_up}.",
            )
    counts = {"required_combinations": 0, "complete_combinations": 0}
    terminal_fields = ("attrited", "excluded", "terminal_event")
    unit_registry = {item["unit_id"]: item for item in registries["independent_units"]}
    nonterminal_pairs = set()
    for arm_id in selected_arms:
        for unit_id in sorted(arm_units[arm_id]):
            row = row_by_pair.get((unit_id, arm_id))
            if row is None or not any(row[field] is True for field in terminal_fields):
                nonterminal_pairs.add((unit_id, arm_id))
    baseline_assessment = {"time": 0.0, "measurement_kind": "baseline_functional"}
    for endpoint_id in sorted(required_endpoints):
        for arm_id in sorted(selected_arms):
            for unit_id in sorted(arm_units[arm_id]):
                required_map: dict[tuple[float, str], Mapping[str, Any]] = {}
                if (unit_id, arm_id) in nonterminal_pairs:
                    for item in schedule_assessments:
                        required_map[(item["time"], item["measurement_kind"])] = item
                required_map.setdefault((0.0, "baseline_functional"), baseline_assessment)
                for assessment_time, assessment_kind in sorted(required_map):
                    assessment_item = required_map[(assessment_time, assessment_kind)]
                    _require_assessment(
                        issues, gaps, counts, domain_observations, assessments, domain, endpoint_id,
                        arm_id, unit_id, assessment_item["measurement_kind"], assessment_item["time"],
                    )
    observed_outcomes = []
    for endpoint_id in sorted(required_endpoints):
        for arm_id in sorted(selected_arms):
            for unit_id in sorted(arm_units[arm_id]):
                _, baseline_direct, _ = _matching_assessments(
                    domain_observations, assessments, endpoint_id, arm_id, unit_id, "baseline_functional", 0.0
                )
                _, final_direct, _ = _matching_assessments(
                    domain_observations, assessments, endpoint_id, arm_id, unit_id, "final_functional", horizon
                )
                outcome_row = row_by_pair.get((unit_id, arm_id))
                terminal_outcome_unit = outcome_row is not None and any(
                    outcome_row[field] is True for field in terminal_fields
                )
                if terminal_outcome_unit:
                    final_direct = []
                baseline_value, baseline_unit, baseline_id = _unique_direct_pair(baseline_direct)
                final_value, final_unit, final_id = _unique_direct_pair(final_direct)
                threshold = entry["research_relevance_threshold"]
                record = {
                    "endpoint_id": endpoint_id,
                    "arm_id": arm_id,
                    "unit_id": unit_id,
                    "baseline_time": 0.0,
                    "final_time": horizon,
                    "baseline_observation_id": baseline_id,
                    "final_observation_id": final_id,
                    "baseline_value": baseline_value,
                    "final_value": final_value,
                    "native_unit": None,
                    "observed_change": None,
                    "observed_direction": "unknown",
                    "effect_direction": entry["effect_direction"],
                    "threshold_status": "not_declared" if threshold is None else "declared",
                    "threshold_met": None,
                }
                if baseline_value is not None and final_value is not None:
                    if baseline_unit != final_unit:
                        issues.add(
                            "native_unit_mismatch",
                            f"{domain} endpoint {endpoint_id}, arm {arm_id}, unit {unit_id} baseline/final native units differ; no unit conversion is performed.",
                        )
                    else:
                        change_dec = (
                            _empirical_core.to_exact_decimal(final_value)
                            - _empirical_core.to_exact_decimal(baseline_value)
                        )
                        change = float(change_dec)
                        if not math.isfinite(change):
                            issues.add(
                                "nonfinite_observed_change",
                                f"{domain} endpoint {endpoint_id}, arm {arm_id}, unit {unit_id} observed change is not finite.",
                            )
                        else:
                            record["native_unit"] = baseline_unit
                            record["observed_change"] = change
                            direction = entry["effect_direction"]
                            if change_dec > 0:
                                record["observed_direction"] = "improved" if direction == "higher_is_better" else "worsened"
                            elif change_dec < 0:
                                record["observed_direction"] = "improved" if direction == "lower_is_better" else "worsened"
                            else:
                                record["observed_direction"] = "unchanged"
                            if threshold is not None:
                                record["threshold_met"] = (
                                    _empirical_core.decimal_ge_gap(final_value, baseline_value, threshold)
                                    if direction == "higher_is_better"
                                    else _empirical_core.decimal_ge_gap(baseline_value, final_value, threshold)
                                )
                observed_outcomes.append(record)
    final_direct_pairs = {
        (item["unit_id"], item["arm_id"])
        for item in domain_observations
        if item["endpoint_id"] in set(required_endpoints)
        and item["measurement_kind"] == "final_functional"
        and item["time"] == horizon
        and assessments[item["observation_id"]] == "measured_declared"
    }
    final_complete_pairs: set[tuple[str, str]] = set()
    for arm_id in selected_arms:
        for unit_id in sorted(arm_units[arm_id]):
            all_final_direct = True
            for endpoint_id in required_endpoints:
                _, direct_final, _ = _matching_assessments(
                    domain_observations, assessments, endpoint_id, arm_id, unit_id, "final_functional", horizon
                )
                if not direct_final:
                    all_final_direct = False
                    break
            if all_final_direct:
                final_complete_pairs.add((unit_id, arm_id))
    row_accounting = []
    for row in entry["units"]:
        pair = (row["unit_id"], row["arm_id"])
        final_direct = pair in final_direct_pairs
        final_complete = pair in final_complete_pairs
        terminal_true = sum(row[field] is True for field in terminal_fields)
        terminal_any_true = terminal_true > 0
        overlap = terminal_true > 1 or (final_direct and terminal_any_true)
        final_assessed = final_direct and not terminal_any_true
        explicit_completer = all(row[field] is False for field in terminal_fields)
        eligible_final_completer = (
            explicit_completer
            and final_complete
            and unit_registry[row["unit_id"]]["provenance"]["record_kind"] == "measured"
        )
        unclassified = not final_assessed and terminal_true == 0
        unknown_disposition = any(row[field] is None for field in terminal_fields)
        nonbaseline_ids = sorted(
            item["observation_id"]
            for item in domain_observations
            if item["unit_id"] == row["unit_id"]
            and item["arm_id"] == row["arm_id"]
            and item["measurement_kind"] != "baseline_functional"
        )
        if overlap:
            issues.add(
                "terminal_category_overlap",
                f"{domain} unit {row['unit_id']} arm {row['arm_id']} has overlapping final-assessment and terminal categories; final assessment and all attrited/excluded/terminal categories must be disjoint.",
            )
        if terminal_any_true and nonbaseline_ids:
            issues.add(
                "terminal_unit_has_nonbaseline_measurement",
                f"{domain} attrited/excluded/terminal unit {row['unit_id']} arm {row['arm_id']} must not contribute nonbaseline or final measurements: {', '.join(nonbaseline_ids)}.",
            )
        if unclassified:
            issues.add("unclassified_unit", f"{domain} unit {row['unit_id']} arm {row['arm_id']} has no final assessment and no declared terminal disposition.")
        if unknown_disposition:
            issues.add("unknown_disposition", f"{domain} unit {row['unit_id']} arm {row['arm_id']} has unknown null disposition fields.")
        row_accounting.append({
            "unit_id": row["unit_id"],
            "arm_id": row["arm_id"],
            "final_direct_observation_present": final_direct,
            "final_complete": final_complete,
            "final_assessed": final_assessed,
            "explicit_completer": explicit_completer,
            "eligible_final_completer": eligible_final_completer,
            "attrited": row["attrited"],
            "excluded": row["excluded"],
            "terminal_event": row["terminal_event"],
            "terminal_event_kind": row["terminal_event_kind"],
            "terminal_any_true": terminal_any_true,
            "terminal_nonbaseline_observation_count": len(nonbaseline_ids),
            "terminal_category_overlap": overlap,
            "unclassified": unclassified,
            "unknown_disposition": unknown_disposition,
        })
    completer_pairs = {
        (item["unit_id"], item["arm_id"]) for item in row_accounting if item["eligible_final_completer"]
    }
    final_assessed_pairs = {
        (item["unit_id"], item["arm_id"]) for item in row_accounting if item["final_assessed"]
    }
    functional_strata, functional_metadata_complete = _build_domain_cohort_stratification(
        entry, registries, row_by_pair, completer_pairs, final_assessed_pairs
    )
    _per_stratum_completer_issues(
        issues, entry, registries, completer_pairs, domain,
        "fewer_than_two_final_completers_per_stratum", "final",
    )
    required_assay_ids = sorted({item["assay_id"] for item in domain_observations if item["endpoint_id"] in set(required_endpoints)})
    if not required_assay_ids:
        issues.add("no_required_assay_linked_observations", f"{domain} has no observations linked to its required endpoints and assays.")
    qc_statuses: list[str] = []
    _qc_issues(issues, domain, required_assay_ids, qc_records, assays, qc_statuses)
    _batch_issues(issues, domain, domain_observations, assessments, registries, entry)
    statuses.extend(assessments[item["observation_id"]] for item in domain_observations)
    statuses.extend(unit_accounting["statuses"])
    statuses.extend(qc_statuses)
    arm_records, unique_unit_count = _arm_accounting(entry, registries)
    observed_direction_counts = {
        label: sum(item["observed_direction"] == label for item in observed_outcomes)
        for label in ("improved", "worsened", "unchanged", "unknown")
    }
    threshold_counts = {
        "declared": sum(item["threshold_status"] == "declared" for item in observed_outcomes),
        "not_declared": sum(item["threshold_status"] == "not_declared" for item in observed_outcomes),
        "met": sum(item["threshold_met"] is True for item in observed_outcomes),
        "not_met": sum(item["threshold_met"] is False for item in observed_outcomes),
    }
    summary = {
        "domain": domain,
        "independent_unit_count": unique_unit_count,
        "arm_accounting": arm_records,
        "observation_count": len(domain_observations),
        "occurrence_status_counts": {
            status: sum(assessments[item["observation_id"]] == status for item in domain_observations)
            for status in ("measured_declared", "synthetic_declared", "inferred_only", "not_assessed", "unevaluable", "insufficient")
        },
        "required_combination_count": counts["required_combinations"],
        "complete_combination_count": counts["complete_combinations"],
        "required_endpoint_ids": list(required_endpoints),
        "endpoint_roles": {endpoint_id: endpoints[endpoint_id]["role"] for endpoint_id in sorted(required_endpoints)},
        "endpoint_prespecified": entry["endpoint_prespecified"],
        "effect_direction": entry["effect_direction"],
        "research_relevance_threshold": entry["research_relevance_threshold"],
        "exposure_duration_time_units": exposure,
        "follow_up_duration_time_units": follow_up,
        "schedule": copy.deepcopy(schedule),
        "observed_outcomes": observed_outcomes,
        "observed_direction_counts": observed_direction_counts,
        "threshold_counts": threshold_counts,
        "global_totals_descriptive_only": True,
        "initial_denominator": unique_unit_count,
        "final_denominator": len({item["unit_id"] for item in row_accounting if item["final_assessed"]}),
        "baseline_denominator": len(declared_pairs),
        "final_assessed_row_count": sum(item["final_assessed"] for item in row_accounting),
        "eligible_final_completer_row_count": sum(item["eligible_final_completer"] for item in row_accounting),
        "cohort_stratification": {
            "unit_metadata_complete": functional_metadata_complete,
            "global_totals_are_descriptive_only": True,
            "gate_basis": "per_stratum_matched_final_completer_denominators",
            "matched_fields": ["sex", "strain_id", "model_class", "age_cohort_class"],
            "stratum_count": len(functional_strata),
            "strata": functional_strata,
        },
        "attrition_count": len({row["unit_id"] for row in entry["units"] if row["attrited"] is True}),
        "excluded_count": len({row["unit_id"] for row in entry["units"] if row["excluded"] is True}),
        "terminal_event_count": len({row["unit_id"] for row in entry["units"] if row["terminal_event"] is True}),
        "terminal_category_overlap_unit_count": len({item["unit_id"] for item in row_accounting if item["terminal_category_overlap"]}),
        "terminal_unit_nonbaseline_measurement_count": sum(
            1 for item in row_accounting
            if item["terminal_any_true"] and item["terminal_nonbaseline_observation_count"] > 0
        ),
        "unclassified_unit_count": len({item["unit_id"] for item in row_accounting if item["unclassified"]}),
        "unknown_disposition_unit_count": sum(item["unknown_disposition"] for item in row_accounting),
        "unit_accounting": row_accounting,
        **gaps.payload(),
    }
    gate = _make_gate(domain, entry, domain, root_kind, issues, statuses)
    return gate, summary


def _durability_gate(
    root_kind: str,
    document: Mapping[str, Any],
    registries: Mapping[str, Any],
    observations: Sequence[Mapping[str, Any]],
    assessments: Mapping[str, str],
    qc_records: Sequence[Mapping[str, Any]],
    unit_accounting: Mapping[str, Any],
) -> tuple[dict[str, Any], dict[str, Any]]:
    domain = DURABILITY_DOMAIN
    entry = document["evidence_ledger"]["post_withdrawal_durability"]
    issues = _Issues()
    gaps = _Gaps()
    _add_base_issues(issues, entry, domain, root_kind)
    arms, arm_units = _arm_maps(registries)
    endpoints = {item["endpoint_id"]: item for item in registries["endpoints"]}
    assays = {item["assay_id"]: item for item in registries["assays"]}
    units = {item["unit_id"]: item for item in registries["independent_units"]}
    _design_issues(issues, entry, arm_units, domain)
    _negative_comparator_issues(issues, entry, registries, domain)
    _durability_control_issues(issues, entry, registries, document, domain)
    issues.extend(unit_accounting["issues"])
    functional_followups = [
        (functional_domain, document["evidence_ledger"][DOMAIN_LEDGER_KEYS[functional_domain]]["follow_up_duration_time_units"])
        for functional_domain in FUNCTIONAL_DOMAINS
    ]
    issues.extend(_intervention_metadata_issues(document, domain, functional_followups))
    required_endpoints = entry["required_endpoint_ids"]
    functional_required = sorted({
        endpoint_id
        for functional_domain in FUNCTIONAL_DOMAINS
        for endpoint_id in document["evidence_ledger"][DOMAIN_LEDGER_KEYS[functional_domain]]["required_endpoint_ids"]
    })
    if not required_endpoints:
        issues.add("missing_required_endpoints", f"{domain} has no required functional endpoints.")
    if set(required_endpoints) != set(functional_required):
        issues.add(
            "durability_endpoint_set_mismatch",
            f"{domain} required endpoint set must exactly reconcile every functional domain endpoint; endpoint identity cannot be omitted or substituted.",
        )
    if not entry["endpoint_prespecified"]:
        issues.add("endpoint_not_prespecified", f"{domain} endpoint identity is not prespecified.")
    for endpoint_id in required_endpoints:
        endpoint = endpoints[endpoint_id]
        if endpoint["domain"] not in FUNCTIONAL_DOMAINS or endpoint["role"] not in FUNCTIONAL_ENDPOINT_ROLES[endpoint["domain"]]:
            issues.add(
                "proxy_or_incompatible_endpoint_role",
                f"{domain} endpoint {endpoint_id} role {endpoint['role']} is not an allowed {endpoint['domain']} functional endpoint; proxies and molecular or resting biomarkers cannot establish durability.",
            )
    if not entry["washout_declared"]:
        issues.add("washout_not_declared", f"{domain} requires a declared washout interval.")
    washout = entry["washout_duration_time_units"]
    follow_up = entry["follow_up_duration_time_units"]
    if washout is None or washout <= 0:
        issues.add("missing_positive_washout", f"{domain} requires a positive washout duration.")
    if follow_up is None or follow_up <= 0:
        issues.add("missing_follow_up_duration", f"{domain} requires a positive durability follow-up duration.")
    functional_followup_values = [value for _, value in functional_followups]
    washout_boundary: float | None = None
    washout_boundary_dec = None
    if any(value is None or value <= 0 for value in functional_followup_values):
        issues.add(
            "functional_followup_missing",
            f"{domain} requires positive functional follow-up boundaries for every functional domain to establish the washout boundary.",
        )
    elif washout is not None and washout > 0:
        washout_boundary_dec = (
            _empirical_core.to_exact_decimal(max(functional_followup_values))
            + _empirical_core.to_exact_decimal(washout)
        )
        washout_boundary = float(washout_boundary_dec)
        if follow_up is not None and _empirical_core.to_exact_decimal(follow_up) < washout_boundary_dec:
            issues.add(
                "durability_followup_before_washout_end",
                f"{domain} follow-up must extend to or beyond every declared functional follow-up boundary plus the declared positive washout duration.",
            )
    schedule = entry["schedule"]
    required_assessments = schedule["required_assessments"]
    horizon = schedule["final_required_horizon"]
    if not schedule["prespecified"]:
        issues.add("schedule_not_prespecified", f"{domain} assessment schedule is not prespecified.")
    if not required_assessments:
        issues.add("empty_required_schedule", f"{domain} has no prespecified post-withdrawal assessments.")
    required_times = sorted({item["time"] for item in required_assessments})
    if len(required_times) < 2:
        issues.add(
            "fewer_than_two_required_durability_times",
            f"{domain} schedule requires at least two distinct post-withdrawal assessment times; a single favorable timepoint is insufficient.",
        )
    if not any(item["measurement_kind"] == "post_withdrawal_functional" and item["time"] == horizon for item in required_assessments):
        issues.add(
            "missing_final_required_assessment_at_horizon",
            f"{domain} schedule lacks a post_withdrawal_functional assessment at the declared final required horizon.",
        )
    if follow_up is not None and horizon != follow_up:
        issues.add(
            "final_horizon_follow_up_mismatch",
            f"{domain} final_required_horizon must equal follow_up_duration_time_units; declared horizon {horizon} and follow-up {follow_up} must reconcile exactly.",
        )
    if follow_up is not None and horizon > follow_up:
        issues.add("required_horizon_exceeds_follow_up", f"{domain} final required horizon exceeds declared durability follow-up.")
    if any(item["time"] > horizon for item in required_assessments):
        issues.add("required_assessment_after_final_horizon", f"{domain} one or more durability assessments occur after the declared final horizon.")
    if follow_up is not None and any(item["time"] > follow_up for item in required_assessments):
        issues.add("required_assessment_exceeds_follow_up", f"{domain} one or more required assessments exceed declared durability follow-up.")
    if washout_boundary_dec is not None and any(_empirical_core.to_exact_decimal(item["time"]) < washout_boundary_dec for item in required_assessments):
        issues.add(
            "durability_assessment_before_washout_boundary",
            f"{domain} every prespecified post-withdrawal time must be at or after the maximum declared functional follow-up boundary plus declared washout duration.",
        )
    if not entry["rebound_definition"]["prespecified"]:
        issues.add("rebound_definition_not_prespecified", f"{domain} rebound definition is not prespecified.")
    selected_arms = entry["treated_arm_ids"] + entry["comparator_arm_ids"]
    declared_pairs = {(unit_id, arm_id) for arm_id in selected_arms for unit_id in arm_units[arm_id]}
    row_by_pair = {(row["unit_id"], row["arm_id"]): row for row in entry["units"]}
    if set(row_by_pair) != declared_pairs:
        issues.add(
            "itt_allocation_mismatch",
            f"{domain} row-derived ITT unit/arm accounting does not reconcile the structured arm allocation; paired units still count once per arm.",
        )
    for unit_id, arm_id in sorted(set(row_by_pair) - declared_pairs):
        issues.add(
            "row_outside_structured_allocation",
            f"{domain} unit/arm row {unit_id}/{arm_id} lies outside its structured arm allocation.",
        )
    if entry["design"]["mode"] == "paired_within_unit":
        by_unit: dict[str, list[tuple[Any, ...]]] = {}
        for row in entry["units"]:
            if row["arm_id"] in set(selected_arms):
                by_unit.setdefault(row["unit_id"], []).append((
                    row["attrited"], row["excluded"], row["terminal_event"], row["terminal_event_kind"],
                ))
        for unit_id, dispositions in sorted(by_unit.items()):
            if len(dispositions) > 1 and len(set(dispositions)) > 1:
                issues.add("paired_disposition_mismatch", f"{domain} paired unit {unit_id} has inconsistent terminal dispositions across arms.")
    terminal_fields = ("attrited", "excluded", "terminal_event")
    domain_observations = [item for item in observations if item["domain"] == domain]
    for observation in domain_observations:
        status = assessments[observation["observation_id"]]
        if status != "measured_declared":
            issues.add(
                "nonmeasured_observation",
                f"{domain} observation {observation['observation_id']} is {status}; a measured assay/root cannot launder nonmeasured observations.",
            )
        if follow_up is not None and observation["time"] > follow_up:
            issues.add(
                "observation_after_declared_follow_up",
                f"{domain} observation {observation['observation_id']} occurs after declared durability follow-up and cannot fill gaps.",
            )
        if washout_boundary_dec is not None and _empirical_core.to_exact_decimal(observation["time"]) < washout_boundary_dec:
            issues.add(
                "observation_before_washout_boundary",
                f"{domain} observation {observation['observation_id']} occurs before the functional-final-plus-washout boundary.",
            )
    counts = {"required_combinations": 0, "complete_combinations": 0}
    coverage_units_by_arm: dict[str, set[str]] = {}
    for arm_id in selected_arms:
        coverage_units = set()
        for unit_id in arm_units[arm_id]:
            row = row_by_pair.get((unit_id, arm_id))
            if row is None or not any(row[field] is True for field in terminal_fields):
                coverage_units.add(unit_id)
        coverage_units_by_arm[arm_id] = coverage_units
    for endpoint_id in sorted(required_endpoints):
        for arm_id in sorted(selected_arms):
            for unit_id in sorted(coverage_units_by_arm[arm_id]):
                for assessment_item in required_assessments:
                    _require_assessment(
                        issues, gaps, counts, domain_observations, assessments, domain, endpoint_id,
                        arm_id, unit_id, assessment_item["measurement_kind"], assessment_item["time"],
                    )
    row_accounting = []
    observed_horizon_values = []
    for row in entry["units"]:
        unit_id = row["unit_id"]
        arm_id = row["arm_id"]
        terminal_true = sum(row[field] is True for field in terminal_fields)
        overlap = terminal_true > 1
        unknown_disposition = any(row[field] is None for field in terminal_fields)
        explicitly_completer = all(row[field] is False for field in terminal_fields)
        terminal_any_true = any(row[field] is True for field in terminal_fields)
        unit_records = [
            item for item in domain_observations if item["unit_id"] == unit_id and item["arm_id"] == arm_id
        ]
        if overlap:
            issues.add("terminal_category_overlap", f"{domain} unit {unit_id} arm {arm_id} has overlapping attrited/excluded/terminal categories.")
        if unknown_disposition:
            issues.add("unknown_disposition", f"{domain} unit {unit_id} arm {arm_id} has unknown null disposition fields.")
        if explicitly_completer:
            for endpoint_id in required_endpoints:
                direct_times = {
                    item["time"]
                    for item in unit_records
                    if assessments[item["observation_id"]] == "measured_declared"
                    and item["endpoint_id"] == endpoint_id
                    and item["measurement_kind"] == "post_withdrawal_functional"
                }
                if len(direct_times) < 2:
                    issues.add(
                        "fewer_than_two_post_withdrawal_measurements_per_completer",
                        f"{domain} completer unit {unit_id} arm {arm_id} endpoint {endpoint_id} has fewer than two distinct direct measured post-withdrawal times.",
                    )
            if row["outcomes_inapplicable"] is not False:
                issues.add(
                    "durability_outcome_disposition_mismatch",
                    f"{domain} completer unit {unit_id} arm {arm_id} must declare outcomes_inapplicable false.",
                )
            if any(row[field] is None for field in ("nonresponse", "rebound", "loss_of_function")):
                issues.add(
                    "unknown_durability_outcomes",
                    f"{domain} completer unit {unit_id} arm {arm_id} has unknown nonresponse/rebound/loss outcomes.",
                )
            if row["nonresponse"] is True and (row["rebound"] is True or row["loss_of_function"] is True):
                issues.add(
                    "contradictory_durability_outcomes",
                    f"{domain} completer unit {unit_id} arm {arm_id} has contradictory nonresponse plus rebound/loss outcomes; no initial response cannot rebound or be lost.",
                )
            if row["rebound"] is True and row["loss_of_function"] is True:
                issues.add(
                    "contradictory_durability_outcomes",
                    f"{domain} completer unit {unit_id} arm {arm_id} declares both rebound and loss_of_function as true.",
                )
        elif terminal_any_true:
            if row["outcomes_inapplicable"] is not True:
                issues.add(
                    "durability_outcome_disposition_mismatch",
                    f"{domain} attrited/excluded/terminal unit {unit_id} arm {arm_id} must declare outcomes_inapplicable true.",
                )
            if any(row[field] is not None for field in ("nonresponse", "rebound", "loss_of_function")):
                issues.add(
                    "terminal_durability_outcomes_not_null",
                    f"{domain} attrited/excluded/terminal unit {unit_id} arm {arm_id} must have null nonresponse/rebound/loss outcomes.",
                )
            if unit_records:
                issues.add(
                    "terminal_unit_has_durability_measurement",
                    f"{domain} attrited/excluded/terminal unit {unit_id} arm {arm_id} must not have post-withdrawal measurements.",
                )
        horizon_covered = False
        missing_required_times: list[float] = []
        if explicitly_completer or not terminal_any_true:
            for assessment_time in required_times:
                if not all(
                    any(
                        assessments[item["observation_id"]] == "measured_declared"
                        and item["endpoint_id"] == endpoint_id
                        and item["measurement_kind"] == "post_withdrawal_functional"
                        and item["time"] == assessment_time
                        for item in unit_records
                    )
                    for endpoint_id in required_endpoints
                ):
                    missing_required_times.append(assessment_time)
            horizon_covered = all(
                any(
                    assessments[item["observation_id"]] == "measured_declared"
                    and item["endpoint_id"] == endpoint_id
                    and item["measurement_kind"] == "post_withdrawal_functional"
                    and item["time"] == horizon
                    for item in unit_records
                )
                for endpoint_id in required_endpoints
            ) and bool(required_endpoints)
            if explicitly_completer and not horizon_covered:
                issues.add(
                    "durability_horizon_not_covered",
                    f"{domain} completer unit {unit_id} arm {arm_id} lacks a direct measured functional assessment at the declared final horizon; early or peak measurements cannot imply durability.",
                )
        observed_horizon_for_row = []
        for endpoint_id in sorted(required_endpoints):
            _, direct, _ = _matching_assessments(
                domain_observations, assessments, endpoint_id, arm_id, unit_id, "post_withdrawal_functional", horizon
            )
            value, unit_text, observation_id = _unique_direct_pair(direct)
            observed_horizon_for_row.append({
                "endpoint_id": endpoint_id,
                "meta_time": horizon,
                "native_value": value,
                "native_unit": unit_text,
                "observation_id": observation_id,
                "status": "measured_declared" if value is not None else "missing_or_contradictory",
            })
            observed_horizon_values.append({
                "endpoint_id": endpoint_id,
                "unit_id": unit_id,
                "arm_id": arm_id,
                "time": horizon,
                "native_value": value,
                "native_unit": unit_text,
                "observation_id": observation_id,
                "status": "measured_declared" if value is not None else "missing_or_contradictory",
            })
        post_withdrawal_complete = explicitly_completer and horizon_covered and not missing_required_times
        eligible_post_withdrawal_completer = (
            post_withdrawal_complete
            and units[unit_id]["provenance"]["record_kind"] == "measured"
        )
        row_accounting.append({
            "unit_id": unit_id,
            "arm_id": arm_id,
            "completer": explicitly_completer,
            "post_withdrawal_complete": post_withdrawal_complete,
            "eligible_post_withdrawal_completer": eligible_post_withdrawal_completer,
            "final_assessed": explicitly_completer and horizon_covered,
            "attrited": row["attrited"],
            "excluded": row["excluded"],
            "terminal_event": row["terminal_event"],
            "terminal_event_kind": row["terminal_event_kind"],
            "nonresponse": row["nonresponse"],
            "rebound": row["rebound"],
            "loss_of_function": row["loss_of_function"],
            "outcomes_inapplicable": row["outcomes_inapplicable"],
            "terminal_category_overlap": overlap,
            "unknown_disposition": unknown_disposition,
            "direct_measurement_count": sum(assessments[item["observation_id"]] == "measured_declared" for item in unit_records),
            "horizon_covered": horizon_covered,
            "missing_required_times": missing_required_times,
            "observed_horizon_outcomes": observed_horizon_for_row,
        })
    durability_completer_pairs = {
        (item["unit_id"], item["arm_id"]) for item in row_accounting if item["eligible_post_withdrawal_completer"]
    }
    durability_final_assessed_pairs = {
        (item["unit_id"], item["arm_id"]) for item in row_accounting if item["final_assessed"]
    }
    durability_strata, durability_metadata_complete = _build_domain_cohort_stratification(
        entry, registries, row_by_pair, durability_completer_pairs, durability_final_assessed_pairs
    )
    _per_stratum_completer_issues(
        issues, entry, registries, durability_completer_pairs, domain,
        "fewer_than_two_post_withdrawal_completers_per_stratum", "post-withdrawal",
    )
    required_assay_ids = sorted({item["assay_id"] for item in domain_observations if item["endpoint_id"] in set(required_endpoints)})
    if not required_assay_ids:
        issues.add("no_required_assay_linked_observations", f"{domain} has no observations linked to its required endpoints and assays.")
    qc_statuses: list[str] = []
    _qc_issues(issues, domain, required_assay_ids, qc_records, assays, qc_statuses)
    _batch_issues(issues, domain, domain_observations, assessments, registries, entry)
    statuses = [assessments[item["observation_id"]] for item in domain_observations]
    statuses.extend(unit_accounting["statuses"])
    statuses.extend(qc_statuses)
    arm_records, unique_unit_count = _arm_accounting(entry, registries)
    final_unit_ids = sorted({item["unit_id"] for item in row_accounting if item["completer"] and item["horizon_covered"]})
    summary = {
        "domain": domain,
        "independent_unit_count": unique_unit_count,
        "arm_accounting": arm_records,
        "observation_count": len(domain_observations),
        "occurrence_status_counts": {
            status: sum(assessments[item["observation_id"]] == status for item in domain_observations)
            for status in ("measured_declared", "synthetic_declared", "inferred_only", "not_assessed", "unevaluable", "insufficient")
        },
        "required_combination_count": counts["required_combinations"],
        "complete_combination_count": counts["complete_combinations"],
        "required_endpoint_ids": list(required_endpoints),
        "endpoint_roles": {endpoint_id: endpoints[endpoint_id]["role"] for endpoint_id in sorted(required_endpoints)},
        "endpoint_prespecified": entry["endpoint_prespecified"],
        "washout_declared": entry["washout_declared"],
        "washout_duration_time_units": washout,
        "follow_up_duration_time_units": follow_up,
        "washout_boundary_time_units": washout_boundary,
        "schedule": copy.deepcopy(schedule),
        "rebound_definition": copy.deepcopy(entry["rebound_definition"]),
        "control_applicability": copy.deepcopy(entry["control_applicability"]),
        "global_totals_descriptive_only": True,
        "initial_denominator": unique_unit_count,
        "final_denominator": len(final_unit_ids),
        "final_covered_unit_ids": final_unit_ids,
        "completer_row_count": sum(item["completer"] for item in row_accounting),
        "eligible_post_withdrawal_completer_row_count": sum(
            item["eligible_post_withdrawal_completer"] for item in row_accounting
        ),
        "cohort_stratification": {
            "unit_metadata_complete": durability_metadata_complete,
            "global_totals_are_descriptive_only": True,
            "gate_basis": "per_stratum_matched_post_withdrawal_completer_denominators",
            "matched_fields": ["sex", "strain_id", "model_class", "age_cohort_class"],
            "stratum_count": len(durability_strata),
            "strata": durability_strata,
        },
        "attrition_count": len({row["unit_id"] for row in entry["units"] if row["attrited"] is True}),
        "excluded_count": len({row["unit_id"] for row in entry["units"] if row["excluded"] is True}),
        "terminal_event_count": len({row["unit_id"] for row in entry["units"] if row["terminal_event"] is True}),
        "nonresponse_count": len({row["unit_id"] for row in entry["units"] if row["nonresponse"] is True}),
        "rebound_count": len({row["unit_id"] for row in entry["units"] if row["rebound"] is True}),
        "loss_of_function_count": len({row["unit_id"] for row in entry["units"] if row["loss_of_function"] is True}),
        "rebound_not_applicable_unit_count": len({
            row["unit_id"] for row in entry["units"]
            if any(row[field] is True for field in terminal_fields) and row["outcomes_inapplicable"] is True
        }),
        "terminal_category_overlap_unit_count": sum(item["terminal_category_overlap"] for item in row_accounting),
        "unknown_disposition_unit_count": sum(item["unknown_disposition"] for item in row_accounting),
        "horizon_covered_row_count": sum(item["horizon_covered"] for item in row_accounting),
        "unit_measurement_accounting": row_accounting,
        "observed_horizon_values": observed_horizon_values,
        **gaps.payload(),
    }
    gate = _make_gate(domain, entry, domain, root_kind, issues, statuses)
    return gate, summary


def _adverse_row_status(row: Mapping[str, Any], required_outcomes: Sequence[str], organ_ids: set[str]) -> str:
    def record_status(record: Mapping[str, Any]) -> str:
        if record["status"] in ("not_assessed", "unevaluable"):
            return record["status"]
        kind = record["provenance"]["record_kind"]
        if kind == "synthetic":
            return "synthetic_declared"
        if kind in ("derived", "model") or not record["direct_empirical"] or not record["direct_measurement"]:
            return "inferred_only"
        return "measured_declared"

    itt_fields = ("enrolled", "dosed", "surviving", "early_death", "necropsied", "excluded")
    if any(row[field] is None for field in itt_fields) or row["terminal_disposition"] is None:
        return "insufficient"
    if row["enrolled"] is not True or row["necropsied"] is not True:
        return "insufficient"
    expected = TERMINAL_DISPOSITION_FLAGS[row["terminal_disposition"]]
    if (row["surviving"], row["early_death"], row["excluded"]) != expected:
        return "insufficient"
    pathology_status = record_status(row["pathology"])
    if pathology_status != "measured_declared":
        return pathology_status
    if not organ_ids:
        return "insufficient"
    organ_assessments = {item["organ_id"]: item for item in row["pathology"]["organ_assessments"]}
    if any(organ_id not in organ_assessments for organ_id in organ_ids):
        return "insufficient"
    for organ_id in sorted(organ_ids):
        organ_status = organ_assessments[organ_id]["status"]
        if organ_status in ("not_assessed", "unevaluable"):
            return organ_status
        if organ_status != "measured":
            return "insufficient"
    cause = row["cause_assessment"]
    if cause["status"] in ("not_assessed", "unevaluable"):
        return cause["status"]
    cause_kind = cause["provenance"]["record_kind"]
    if cause_kind == "synthetic":
        return "synthetic_declared"
    if cause_kind in ("derived", "model") or not cause["direct_empirical"] or not cause["direct_measurement"]:
        return "inferred_only"
    if cause["status"] != "adjudicated":
        return "insufficient"
    outcomes = {item["outcome_id"]: item["present"] for item in row["outcomes"]}
    if any(outcome_id not in outcomes or outcomes[outcome_id] is None for outcome_id in required_outcomes):
        return "insufficient"
    return "measured_declared"


def _adverse_gate(
    root_kind: str,
    document: Mapping[str, Any],
    registries: Mapping[str, Any],
    unit_accounting: Mapping[str, Any],
) -> tuple[dict[str, Any], dict[str, Any], list[dict[str, Any]]]:
    domain = ADVERSE_DOMAIN
    entry = document["evidence_ledger"]["adverse_outcomes"]
    issues = _Issues()
    gaps = _Gaps()
    _add_base_issues(issues, entry, domain, root_kind)
    _, arm_units = _arm_maps(registries)
    units_by_id = {item["unit_id"]: item for item in registries["independent_units"]}
    definitions = {item["outcome_id"]: item for item in registries["adverse_outcome_definitions"]}
    organ_registry = {item["organ_id"]: item for item in registries["pathology_organs"]}
    organ_ids = set(organ_registry)
    organ_kinds = [item["organ_kind"] for item in registries["pathology_organs"]]
    missing_organ_kinds = [kind for kind in REQUIRED_PATHOLOGY_ORGAN_KINDS if kind not in organ_kinds]
    duplicate_organ_kinds = sorted(kind for kind in set(organ_kinds) if organ_kinds.count(kind) > 1)
    if missing_organ_kinds:
        issues.add(
            "missing_pathology_organ_kinds",
            f"{domain} pathology grid lacks required canonical organ kind(s): {', '.join(missing_organ_kinds)}.",
        )
    if duplicate_organ_kinds or len(organ_kinds) != len(REQUIRED_PATHOLOGY_ORGAN_KINDS):
        issues.add(
            "duplicate_pathology_organ_kinds",
            f"{domain} pathology grid must map exactly one study-local organ_id per canonical required organ kind; duplicate kind(s): {', '.join(duplicate_organ_kinds)}.",
        )
    _design_issues(issues, entry, arm_units, domain)
    _negative_comparator_issues(issues, entry, registries, domain)
    _adverse_hazard_reference_issues(issues, entry, domain)
    issues.extend(_intervention_metadata_issues(
        document,
        domain,
        [
            (functional_domain, document["evidence_ledger"][DOMAIN_LEDGER_KEYS[functional_domain]]["follow_up_duration_time_units"])
            for functional_domain in FUNCTIONAL_DOMAINS
        ],
    ))
    if entry["design"]["mode"] != "parallel_independent":
        issues.add(
            "adverse_requires_disjoint_parallel_design",
            f"{domain} adverse ITT must use disjoint parallel_independent allocation; paired_within_unit duplicates one organism across arm rows and is not allowed.",
        )
    issues.extend(unit_accounting["issues"])
    required_outcomes = entry["required_outcome_ids"]
    mortality_outcome_ids = sorted(
        outcome_id for outcome_id in required_outcomes if definitions[outcome_id]["kind"] == "mortality"
    )
    if not required_outcomes:
        issues.add("missing_required_adverse_outcomes", f"{domain} has no required prespecified adverse outcomes.")
    selected_kinds = {definitions[outcome_id]["kind"] for outcome_id in required_outcomes}
    for core_kind in CORE_ADVERSE_OUTCOME_KINDS:
        if core_kind not in selected_kinds:
            issues.add(
                "missing_core_adverse_outcome_kind",
                f"{domain} required outcomes must include the canonical {core_kind} outcome; mortality, organ toxicity, and every required lesion class cannot be omitted.",
            )
    selected_arms = entry["treated_arm_ids"] + entry["comparator_arm_ids"]
    declared_pairs = {(unit_id, arm_id) for arm_id in selected_arms for unit_id in arm_units[arm_id]}
    row_by_pair = {(row["unit_id"], row["arm_id"]): row for row in entry["units"]}
    if set(row_by_pair) != declared_pairs:
        issues.add(
            "itt_allocation_mismatch",
            f"{domain} adverse-outcome rows must exactly equal structured arm allocation for every allocated independent unit; omitted or substituted units are blockers.",
        )
    for unit_id, arm_id in sorted(set(row_by_pair) - declared_pairs):
        issues.add(
            "row_outside_structured_allocation",
            f"{domain} unit/arm row {unit_id}/{arm_id} lies outside its structured arm allocation.",
        )
    unit_row_counts: dict[str, int] = {}
    for row in entry["units"]:
        unit_row_counts[row["unit_id"]] = unit_row_counts.get(row["unit_id"], 0) + 1
    duplicate_unit_ids = sorted(unit_id for unit_id, count in unit_row_counts.items() if count > 1)
    if duplicate_unit_ids:
        issues.add(
            "adverse_duplicate_independent_unit_rows",
            f"{domain} adverse ITT requires globally unique independent-unit rows; duplicated unit(s): {', '.join(duplicate_unit_ids)}.",
        )
    row_assessments = []
    statuses: list[str] = list(unit_accounting["statuses"])
    outcome_counts = {
        outcome_id: {"present": 0, "absent": 0, "unknown": 0, "missing": 0}
        for outcome_id in sorted(required_outcomes)
    }
    organ_status_counts = {"measured": 0, "not_assessed": 0, "unevaluable": 0}
    pathology_status_counts = {"measured": 0, "not_assessed": 0, "unevaluable": 0}
    cause_status_counts = {"adjudicated": 0, "not_assessed": 0, "unevaluable": 0}
    terminal_disposition_counts = {name: 0 for name in sorted(TERMINAL_DISPOSITIONS)}
    itt_fields = ("enrolled", "dosed", "surviving", "early_death", "necropsied", "excluded")
    for row in entry["units"]:
        unit_id = row["unit_id"]
        arm_id = row["arm_id"]
        outcomes_by_id = {item["outcome_id"]: item["present"] for item in row["outcomes"]}
        row_status = _adverse_row_status(row, required_outcomes, organ_ids)
        statuses.append(row_status)
        unknown_itt_fields = [field for field in itt_fields if row[field] is None]
        if unknown_itt_fields:
            issues.add(
                "unknown_adverse_itt_status",
                f"{domain} unit {unit_id} arm {arm_id} has unknown null ITT status field(s): {', '.join(unknown_itt_fields)}; unknown is not false.",
            )
        if row["enrolled"] is not True:
            issues.add(
                "adverse_unit_not_enrolled",
                f"{domain} unit {unit_id} arm {arm_id} must be enrolled in exact ITT adverse accounting.",
            )
        disposition = row["terminal_disposition"]
        if disposition is None:
            issues.add(
                "unknown_terminal_disposition",
                f"{domain} unit {unit_id} arm {arm_id} has null terminal disposition.",
            )
        else:
            terminal_disposition_counts[disposition] += 1
            expected_flags = TERMINAL_DISPOSITION_FLAGS[disposition]
            actual_flags = (row["surviving"], row["early_death"], row["excluded"])
            if actual_flags != expected_flags:
                issues.add(
                    "inconsistent_terminal_disposition",
                    f"{domain} unit {unit_id} arm {arm_id} terminal_disposition {disposition} contradicts surviving/early_death/excluded flags; exactly one terminal disposition is allowed.",
                )
        if all(row[field] is not None for field in ("enrolled", "surviving", "early_death", "excluded")):
            terminal_category_count = (
                int(row["surviving"] is True)
                + int(row["early_death"] is True)
                + int(row["excluded"] is True)
            )
            if terminal_category_count != 1:
                issues.add(
                    "adverse_terminal_category_count",
                    f"{domain} unit {unit_id} arm {arm_id} must declare exactly one terminal category among surviving/early_death/excluded; silent censoring is not allowed.",
                )
            if int(row["enrolled"] is True) != terminal_category_count:
                issues.add(
                    "adverse_itt_disposition_nonconservation",
                    f"{domain} unit {unit_id} arm {arm_id} enrolled must equal surviving + early_death + excluded for exact ITT conservation.",
                )
            if row["dosed"] is True and row["enrolled"] is not True:
                issues.add(
                    "adverse_dosed_without_enrollment",
                    f"{domain} unit {unit_id} arm {arm_id} declares dosed true without enrolled true.",
                )
        if row["necropsied"] is not True:
            issues.add(
                "unit_not_necropsied",
                f"{domain} unit {unit_id} arm {arm_id} must be necropsied for complete adverse-outcome pathology accounting.",
            )
        pathology = row["pathology"]
        pathology_status_counts[pathology["status"]] += 1
        cause_status_counts[row["cause_assessment"]["status"]] += 1
        if pathology["status"] != "measured":
            issues.add("pathology_not_measured", f"{domain} unit {unit_id} arm {arm_id} pathology status is {pathology['status']}.")
        if row["necropsied"] is False and pathology["status"] == "measured":
            issues.add(
                "necropsied_status_inconsistent",
                f"{domain} unit {unit_id} arm {arm_id} declares necropsied false but pathology measured.",
            )
        if pathology["status"] != "measured" and row["necropsied"] is True:
            issues.add(
                "necropsied_status_inconsistent",
                f"{domain} unit {unit_id} arm {arm_id} declares necropsied true but pathology is not measured.",
            )
        if not pathology["site_specific"] or not pathology["blinded"]:
            issues.add(
                "pathology_not_blinded_or_site_specific",
                f"{domain} unit {unit_id} arm {arm_id} requires blinded site-specific pathology.",
            )
        organ_by_id = {item["organ_id"]: item for item in pathology["organ_assessments"]}
        if set(organ_by_id) != organ_ids:
            issues.add(
                "multi_organ_pathology_incomplete",
                f"{domain} unit {unit_id} arm {arm_id} must assess every prespecified pathology organ exactly; missing or extra organs are blockers.",
            )
            gaps.add({
                "unit_id": unit_id, "arm_id": arm_id, "reason": "multi_organ_pathology_incomplete",
                "missing_organ_ids": sorted(organ_ids - set(organ_by_id)),
                "extra_organ_ids": sorted(set(organ_by_id) - organ_ids),
            })
        for organ_id in sorted(organ_by_id):
            organ_status = organ_by_id[organ_id]["status"]
            organ_status_counts[organ_status] += 1
            if organ_status != "measured":
                issues.add(
                    "nonmeasured_organ_pathology",
                    f"{domain} unit {unit_id} arm {arm_id} organ {organ_id} pathology status is {organ_status}; all prespecified organs must be measured.",
                )
        if row["cause_assessment"]["status"] != "adjudicated":
            issues.add(
                "cause_assessment_not_adjudicated",
                f"{domain} unit {unit_id} arm {arm_id} cause assessment status is {row['cause_assessment']['status']}; adjudication is required.",
            )
        if row_status != "measured_declared":
            issues.add(
                "nonmeasured_adverse_row",
                f"{domain} unit {unit_id} arm {arm_id} adverse row is {row_status}; direct measured pathology, multi-organ assessment, cause adjudication, ITT status, and known outcomes are required.",
            )
        missing_outcomes = sorted(outcome_id for outcome_id in required_outcomes if outcome_id not in outcomes_by_id)
        unknown_outcomes = sorted(
            outcome_id
            for outcome_id in required_outcomes
            if outcome_id in outcomes_by_id and outcomes_by_id[outcome_id] is None
        )
        if missing_outcomes:
            issues.add(
                "missing_required_outcome_assessment",
                f"{domain} unit {unit_id} arm {arm_id} lacks prespecified adverse outcome(s): {', '.join(missing_outcomes)}.",
            )
            for outcome_id in missing_outcomes:
                outcome_counts[outcome_id]["missing"] += 1
                gaps.add({
                    "unit_id": unit_id, "arm_id": arm_id, "outcome_id": outcome_id,
                    "reason": "missing_required_outcome_assessment",
                })
        if unknown_outcomes:
            issues.add(
                "unknown_adverse_outcome",
                f"{domain} unit {unit_id} arm {arm_id} has unknown null adverse outcome(s): {', '.join(unknown_outcomes)}; unknown is not false.",
            )
            for outcome_id in unknown_outcomes:
                outcome_counts[outcome_id]["unknown"] += 1
                gaps.add({
                    "unit_id": unit_id, "arm_id": arm_id, "outcome_id": outcome_id,
                    "reason": "unknown_adverse_outcome",
                })
        if row["excluded"] is not True:
            for outcome_id in mortality_outcome_ids:
                present = outcomes_by_id.get(outcome_id)
                if row["early_death"] is True and present is not True:
                    issues.add(
                        "early_death_mortality_contradiction",
                        f"{domain} unit {unit_id} arm {arm_id} early_death requires mortality outcome {outcome_id} present true; false, missing, or unknown null contradicts early death.",
                    )
                if row["surviving"] is True and present is not False:
                    issues.add(
                        "surviving_mortality_contradiction",
                        f"{domain} unit {unit_id} arm {arm_id} surviving requires mortality outcome {outcome_id} absent false; true, missing, or unknown null contradicts survival.",
                    )
        for outcome_id in sorted(required_outcomes):
            if outcome_id in outcomes_by_id:
                present = outcomes_by_id[outcome_id]
                if present is True:
                    outcome_counts[outcome_id]["present"] += 1
                elif present is False:
                    outcome_counts[outcome_id]["absent"] += 1
        row_assessments.append({
            "unit_id": unit_id,
            "arm_id": arm_id,
            "empirical_status": row_status,
            "record_kind": pathology["provenance"]["record_kind"],
            "enrolled": row["enrolled"],
            "dosed": row["dosed"],
            "surviving": row["surviving"],
            "early_death": row["early_death"],
            "necropsied": row["necropsied"],
            "excluded": row["excluded"],
            "terminal_disposition": row["terminal_disposition"],
            "pathology_status": pathology["status"],
            "organ_assessments": copy.deepcopy(pathology["organ_assessments"]),
            "cause_assessment_status": row["cause_assessment"]["status"],
            "outcomes": copy.deepcopy(row["outcomes"]),
        })
    arm_records, unique_unit_count = _arm_accounting(entry, registries)
    comparator_arms = set(entry["comparator_arm_ids"])
    by_arm_rows = []
    for arm_id in sorted(set(selected_arms)):
        rows = [row for row in entry["units"] if row["arm_id"] == arm_id]
        by_arm_rows.append({
            "arm_id": arm_id,
            "role": _arms_role(registries, arm_id),
            "allocated_independent_units": len(arm_units[arm_id]),
            "row_count": len(rows),
            "enrolled_count": sum(row["enrolled"] is True for row in rows),
            "dosed_count": sum(row["dosed"] is True for row in rows),
            "surviving_count": sum(row["surviving"] is True for row in rows),
            "early_death_count": sum(row["early_death"] is True for row in rows),
            "necropsied_count": sum(row["necropsied"] is True for row in rows),
            "excluded_count": sum(row["excluded"] is True for row in rows),
            "terminal_disposition_counts": {
                name: sum(row["terminal_disposition"] == name for row in rows)
                for name in sorted(TERMINAL_DISPOSITIONS)
            },
        })
    missing_pairs = sorted(declared_pairs - set(row_by_pair))
    strata_map: dict[tuple[str, str, str, str], list[Mapping[str, Any]]] = {}
    for row in entry["units"]:
        unit = units_by_id[row["unit_id"]]
        stratum_key = (unit["sex"], unit["strain_id"], unit["model_class"], unit["age_cohort_class"])
        strata_map.setdefault(stratum_key, []).append(row)
    cohort_strata = []
    for stratum_key in sorted(strata_map):
        sex, strain_id, model_class, age_cohort_class = stratum_key
        rows = strata_map[stratum_key]
        stratum_outcome_counts = {
            outcome_id: {"present": 0, "absent": 0, "unknown": 0, "missing": 0}
            for outcome_id in sorted(required_outcomes)
        }
        for row in rows:
            outcomes_by_id = {item["outcome_id"]: item["present"] for item in row["outcomes"]}
            for outcome_id in sorted(required_outcomes):
                if outcome_id not in outcomes_by_id:
                    stratum_outcome_counts[outcome_id]["missing"] += 1
                elif outcomes_by_id[outcome_id] is True:
                    stratum_outcome_counts[outcome_id]["present"] += 1
                elif outcomes_by_id[outcome_id] is False:
                    stratum_outcome_counts[outcome_id]["absent"] += 1
                else:
                    stratum_outcome_counts[outcome_id]["unknown"] += 1
        stratum_arm_accounting = []
        for arm_id in sorted({row["arm_id"] for row in rows}):
            arm_rows = [row for row in rows if row["arm_id"] == arm_id]
            stratum_arm_accounting.append({
                "arm_id": arm_id,
                "allocated_rows": len(arm_rows),
                "enrolled_count": sum(row["enrolled"] is True for row in arm_rows),
                "dosed_count": sum(row["dosed"] is True for row in arm_rows),
                "surviving_count": sum(row["surviving"] is True for row in arm_rows),
                "early_death_count": sum(row["early_death"] is True for row in arm_rows),
                "necropsied_count": sum(row["necropsied"] is True for row in arm_rows),
                "excluded_count": sum(row["excluded"] is True for row in arm_rows),
            })
        stratum_enrolled = sum(row["enrolled"] is True for row in rows)
        stratum_outcome_denominators = {
            outcome_id: {
                "enrolled_denominator": stratum_enrolled,
                "known_denominator": stratum_outcome_counts[outcome_id]["present"] + stratum_outcome_counts[outcome_id]["absent"],
                "unknown": stratum_outcome_counts[outcome_id]["unknown"],
                "missing": stratum_outcome_counts[outcome_id]["missing"],
            }
            for outcome_id in sorted(required_outcomes)
        }
        if any(
            stratum_outcome_denominators[outcome_id]["unknown"] > 0
            or stratum_outcome_denominators[outcome_id]["missing"] > 0
            for outcome_id in required_outcomes
        ):
            issues.add(
                "cohort_stratum_outcome_incomplete",
                f"{domain} stratum ({_stratum_label(stratum_key)}) has missing or unknown outcome denominators; descriptive global totals cannot gate eligibility.",
            )
        cohort_strata.append({
            "sex": sex,
            "strain_id": strain_id,
            "model_class": model_class,
            "age_cohort_class": age_cohort_class,
            "unit_ids": sorted({row["unit_id"] for row in rows}),
            "arm_ids": sorted({row["arm_id"] for row in rows}),
            "row_count": len(rows),
            "arm_accounting": stratum_arm_accounting,
            "itt_accounting": {
                "enrolled_count": sum(row["enrolled"] is True for row in rows),
                "dosed_count": sum(row["dosed"] is True for row in rows),
                "surviving_count": sum(row["surviving"] is True for row in rows),
                "early_death_count": sum(row["early_death"] is True for row in rows),
                "necropsied_count": sum(row["necropsied"] is True for row in rows),
                "excluded_count": sum(row["excluded"] is True for row in rows),
            },
            "itt_denominator": {
                "allocated_rows": len(rows),
                "enrolled": stratum_enrolled,
                "known_terminal_dispositions": sum(
                    row["terminal_disposition"] in TERMINAL_DISPOSITIONS for row in rows
                ),
            },
            "terminal_disposition_counts": {
                name: sum(row["terminal_disposition"] == name for row in rows)
                for name in sorted(TERMINAL_DISPOSITIONS)
            },
            "outcome_counts": stratum_outcome_counts,
            "outcome_denominators": stratum_outcome_denominators,
            "gate_complete": all(
                stratum_outcome_denominators[outcome_id]["unknown"] == 0
                and stratum_outcome_denominators[outcome_id]["missing"] == 0
                for outcome_id in required_outcomes
            ),
        })
    adverse_units_metadata_complete = all(
        not _unit_metadata_problems(units_by_id[row["unit_id"]]) for row in entry["units"]
    )
    unique_unit_row_count = len(unit_row_counts)
    duplicate_unit_row_count = len(entry["units"]) - unique_unit_row_count
    itt_disposition_conserved = all(
        all(row[field] is not None for field in ("enrolled", "surviving", "early_death", "excluded"))
        and row["enrolled"] is True
        and int(row["surviving"] is True) + int(row["early_death"] is True) + int(row["excluded"] is True) == 1
        and row["terminal_disposition"] in TERMINAL_DISPOSITION_FLAGS
        and (row["surviving"], row["early_death"], row["excluded"]) == TERMINAL_DISPOSITION_FLAGS[row["terminal_disposition"]]
        for row in entry["units"]
    )
    dosed_subset_of_enrolled = all(
        row["dosed"] is not True or row["enrolled"] is True for row in entry["units"]
    )
    summary = {
        "domain": domain,
        "independent_unit_count": unique_unit_count,
        "arm_accounting": arm_records,
        "row_count": len(entry["units"]),
        "required_outcome_ids": list(required_outcomes),
        "outcome_definitions": {
            outcome_id: definitions[outcome_id] for outcome_id in sorted(required_outcomes)
        },
        "outcome_counts": outcome_counts,
        "outcome_kind_by_id": {outcome_id: definitions[outcome_id]["kind"] for outcome_id in sorted(required_outcomes)},
        "required_adverse_outcome_kinds": list(CORE_ADVERSE_OUTCOME_KINDS),
        "missing_core_adverse_outcome_kinds": sorted(core_kind for core_kind in CORE_ADVERSE_OUTCOME_KINDS if core_kind not in selected_kinds),
        "pathology_organ_ids": sorted(organ_ids),
        "pathology_organ_kinds": {organ_id: organ_registry[organ_id]["organ_kind"] for organ_id in sorted(organ_ids)},
        "required_pathology_organ_kinds": list(REQUIRED_PATHOLOGY_ORGAN_KINDS),
        "missing_pathology_organ_kinds": missing_organ_kinds,
        "duplicate_pathology_organ_kinds": duplicate_organ_kinds,
        "pathology_organs": [copy.deepcopy(organ_registry[organ_id]) for organ_id in sorted(organ_ids)],
        "pathology_status_counts": pathology_status_counts,
        "organ_status_counts": organ_status_counts,
        "cause_assessment_status_counts": cause_status_counts,
        "terminal_disposition_counts": terminal_disposition_counts,
        "itt_accounting": {
            "structured_arm_allocation_count": len(declared_pairs),
            "row_count": len(entry["units"]),
            "unique_independent_unit_row_count": unique_unit_row_count,
            "duplicate_unit_row_count": duplicate_unit_row_count,
            "duplicate_independent_unit_ids": duplicate_unit_ids,
            "valid_terminal_dispositions": sorted(TERMINAL_DISPOSITIONS),
            "itt_disposition_conserved": itt_disposition_conserved,
            "dosed_subset_of_enrolled": dosed_subset_of_enrolled,
            "missing_itt_unit_arm_rows": [{"unit_id": unit_id, "arm_id": arm_id} for unit_id, arm_id in missing_pairs],
            "extra_itt_unit_arm_row_count": len(set(row_by_pair) - declared_pairs),
            "enrolled_count": sum(row["enrolled"] is True for row in entry["units"]),
            "dosed_count": sum(row["dosed"] is True for row in entry["units"]),
            "surviving_count": sum(row["surviving"] is True for row in entry["units"]),
            "early_death_count": sum(row["early_death"] is True for row in entry["units"]),
            "necropsied_count": sum(row["necropsied"] is True for row in entry["units"]),
            "excluded_count": sum(row["excluded"] is True for row in entry["units"]),
            "treated_dosed_count": sum(row["dosed"] is True for row in entry["units"] if row["arm_id"] not in comparator_arms),
            "comparator_dosed_count": sum(row["dosed"] is True for row in entry["units"] if row["arm_id"] in comparator_arms),
            "non_dosed_comparator_count": sum(row["dosed"] is False for row in entry["units"] if row["arm_id"] in comparator_arms),
            "unknown_status_counts": {
                field: sum(row[field] is None for row in entry["units"]) for field in itt_fields
            },
            "by_arm": by_arm_rows,
        },
        "global_totals_descriptive_only": True,
        "cohort_stratification": {
            "unit_metadata_complete": adverse_units_metadata_complete,
            "global_totals_are_descriptive_only": True,
            "gate_basis": "per_stratum_matched_itt_and_outcome_denominators",
            "matched_fields": ["sex", "strain_id", "model_class", "age_cohort_class"],
            "stratum_count": len(cohort_strata),
            "strata": cohort_strata,
        },
        "row_assessment_statuses": {
            status: sum(item["empirical_status"] == status for item in row_assessments)
            for status in ("measured_declared", "synthetic_declared", "inferred_only", "not_assessed", "unevaluable", "insufficient")
        },
        "unit_outcome_rows": copy.deepcopy(entry["units"]),
        "adverse_row_assessments": row_assessments,
        "required_combination_count": len(required_outcomes) * len(declared_pairs),
        "complete_combination_count": sum(
            1
            for row in entry["units"]
            for outcome_id in required_outcomes
            if any(item["outcome_id"] == outcome_id and item["present"] is not None for item in row["outcomes"])
        ),
        **gaps.payload(),
    }
    gate = _make_gate(domain, entry, domain, root_kind, issues, statuses)
    return gate, summary, row_assessments


def _arms_role(registries: Mapping[str, Any], arm_id: str) -> str:
    return next(item["role"] for item in registries["arms"] if item["arm_id"] == arm_id)


def _validate_graph_budgets(ledger: Mapping[str, Any], registries: Mapping[str, Any]) -> tuple[int, dict[str, int]]:
    _, arm_units = _arm_maps(registries)
    per_domain: dict[str, int] = {}
    total = 0
    for domain in FUNCTIONAL_DOMAINS:
        entry = ledger[DOMAIN_LEDGER_KEYS[domain]]
        arms = entry["treated_arm_ids"] + entry["comparator_arm_ids"]
        arm_count = len(arms)
        max_units = max((len(arm_units[arm_id]) for arm_id in arms), default=0)
        endpoint_count = len(entry["required_endpoint_ids"])
        schedule_count = max(1, len(entry["schedule"]["required_assessments"]))
        combinations = endpoint_count * arm_count * schedule_count * max(1, max_units)
        per_domain[domain] = combinations
        if combinations > MAX_REQUIRED_COMBINATIONS_PER_DOMAIN:
            raise ValueError(
                f"{domain} required-combination graph has {combinations} entries, exceeding the pre-materialization budget of {MAX_REQUIRED_COMBINATIONS_PER_DOMAIN}"
            )
        total += combinations
    durability = ledger["post_withdrawal_durability"]
    durability_arms = durability["treated_arm_ids"] + durability["comparator_arm_ids"]
    durability_arm_count = len(durability_arms)
    durability_max_units = max((len(arm_units[arm_id]) for arm_id in durability_arms), default=0)
    durability_combinations = (
        len(durability["required_endpoint_ids"])
        * durability_arm_count
        * max(1, len(durability["schedule"]["required_assessments"]))
        * max(1, durability_max_units)
    )
    per_domain[DURABILITY_DOMAIN] = durability_combinations
    if durability_combinations > MAX_REQUIRED_COMBINATIONS_PER_DOMAIN:
        raise ValueError(
            f"{DURABILITY_DOMAIN} required-combination graph has {durability_combinations} entries, exceeding the pre-materialization budget of {MAX_REQUIRED_COMBINATIONS_PER_DOMAIN}"
        )
    total += durability_combinations
    adverse = ledger["adverse_outcomes"]
    adverse_arms = adverse["treated_arm_ids"] + adverse["comparator_arm_ids"]
    adverse_arm_count = len(adverse_arms)
    adverse_max_units = max((len(arm_units[arm_id]) for arm_id in adverse_arms), default=0)
    adverse_combinations = max(1, len(adverse["required_outcome_ids"])) * adverse_arm_count * max(1, adverse_max_units)
    per_domain[ADVERSE_DOMAIN] = adverse_combinations
    if adverse_combinations > MAX_REQUIRED_COMBINATIONS_PER_DOMAIN:
        raise ValueError(
            f"{ADVERSE_DOMAIN} required-combination graph has {adverse_combinations} entries, exceeding the pre-materialization budget of {MAX_REQUIRED_COMBINATIONS_PER_DOMAIN}"
        )
    total += adverse_combinations
    if total > MAX_REQUIRED_COMBINATIONS_TOTAL:
        raise ValueError(
            f"graph-wide required-combination total {total} exceeds the pre-materialization budget of {MAX_REQUIRED_COMBINATIONS_TOTAL}"
        )
    return total, per_domain


def _claim_gates() -> dict[str, Any]:
    return {
        key: {
            "status": "not_established_by_this_tool",
            "claim_supported": False,
            "blocking_reasons": [
                NONCLAIMS["direct_measured_provenance_is_unverified"],
                NONCLAIMS["no_clinical_safety_efficacy_or_readiness"],
            ],
        }
        for key in sorted(READINESS_KEYS)
    }


def _build_report(document: Mapping[str, Any]) -> dict[str, Any]:
    document = _mapping(document, "organismal-function empirical input")
    required = {
        "schema_id", "dataset_id", "scope_id", "species_id", "time_unit", "provenance", "intervention_metadata",
        "independent_units", "arms", "endpoints", "assays", "batches", "qc_records", "adverse_outcome_definitions",
        "pathology_organs", "observations", "evidence_ledger", "limitations",
    }
    _keys(document, required=required, name="organismal-function empirical input")
    if document["schema_id"] != INPUT_SCHEMA_ID:
        raise ValueError(f"schema_id must be {INPUT_SCHEMA_ID}")
    dataset_id = _text(document["dataset_id"], "dataset_id")
    scope_id = _text(document["scope_id"], "scope_id")
    species_id = _text(document["species_id"], "species_id")
    time_unit = _text(document["time_unit"], "time_unit", maximum=100)
    provenance = _provenance(document["provenance"], "provenance")
    root_kind = provenance["record_kind"]
    intervention_metadata = _validate_intervention_metadata(document["intervention_metadata"])
    registries = _validate_registries(document)
    qc_records = _validate_qc(document["qc_records"], registries)
    registries["qc_records"] = qc_records
    observations = _validate_observations(document["observations"], registries)
    ledger = _validate_evidence_ledger(document["evidence_ledger"], registries)
    required_combination_total, required_combinations_by_domain = _validate_graph_budgets(ledger, registries)
    normalized_document = {**document, "evidence_ledger": ledger, "intervention_metadata": intervention_metadata}
    assays = {item["assay_id"]: item for item in registries["assays"]}
    assessments = {
        observation["observation_id"]: _occurrence_status(observation, assays[observation["assay_id"]])
        for observation in observations
    }
    unit_accounting_by_domain = {}
    independent_unit_assessments = []
    for domain in EMPIRICAL_DOMAINS:
        accounting = _unit_provenance_accounting(domain, ledger[DOMAIN_LEDGER_KEYS[domain]], registries)
        unit_accounting_by_domain[domain] = accounting
        independent_unit_assessments.extend(accounting["assessments"])
    independent_unit_assessments.sort(key=lambda item: (item["domain"], item["unit_id"], item["arm_id"]))
    observation_assessments = [
        {
            "observation_id": observation["observation_id"],
            "domain": observation["domain"],
            "endpoint_id": observation["endpoint_id"],
            "assay_id": observation["assay_id"],
            "unit_id": observation["unit_id"],
            "arm_id": observation["arm_id"],
            "measurement_kind": observation["measurement_kind"],
            "empirical_status": assessments[observation["observation_id"]],
            "record_kind": observation["provenance"]["record_kind"],
        }
        for observation in observations
    ]
    qc_assessments = [
        {
            "qc_id": record["qc_id"],
            "assay_id": record["assay_id"],
            "kind": record["kind"],
            "empirical_status": _occurrence_status(record, assays[record["assay_id"]]),
            "record_kind": record["provenance"]["record_kind"],
        }
        for record in qc_records
    ]
    gates: dict[str, Any] = {}
    summaries: dict[str, Any] = {}
    blocking_reason_total = 0
    for domain in FUNCTIONAL_DOMAINS:
        gate, summary = _functional_gate(
            domain, DOMAIN_LEDGER_KEYS[domain], root_kind, normalized_document, registries,
            observations, assessments, qc_records, unit_accounting_by_domain[domain],
        )
        gates[domain] = gate
        summaries[domain] = summary
        blocking_reason_total += len(gate["blocking_reasons"])
        if blocking_reason_total > MAX_BLOCKING_REASONS:
            raise ValueError(f"graph-wide blocking-reason total exceeds {MAX_BLOCKING_REASONS}")
    adverse_gate, adverse_summary, adverse_row_assessments = _adverse_gate(
        root_kind, normalized_document, registries, unit_accounting_by_domain[ADVERSE_DOMAIN],
    )
    gates[ADVERSE_DOMAIN] = adverse_gate
    summaries[ADVERSE_DOMAIN] = adverse_summary
    blocking_reason_total += len(adverse_gate["blocking_reasons"])
    if blocking_reason_total > MAX_BLOCKING_REASONS:
        raise ValueError(f"graph-wide blocking-reason total exceeds {MAX_BLOCKING_REASONS}")
    durability_gate, durability_summary = _durability_gate(
        root_kind, normalized_document, registries, observations, assessments, qc_records, unit_accounting_by_domain[DURABILITY_DOMAIN],
    )
    gates[DURABILITY_DOMAIN] = durability_gate
    summaries[DURABILITY_DOMAIN] = durability_summary
    blocking_reason_total += len(durability_gate["blocking_reasons"])
    if blocking_reason_total > MAX_BLOCKING_REASONS:
        raise ValueError(f"graph-wide blocking-reason total exceeds {MAX_BLOCKING_REASONS}")
    overall_reasons = [
        f"{domain}: {reason}" for domain in EMPIRICAL_DOMAINS for reason in gates[domain]["blocking_reasons"]
    ]
    blocking_domains = [
        domain
        for domain in EMPIRICAL_DOMAINS
        if gates[domain]["evidence_status"] != "measured_complete_for_research_evidence"
        or not gates[domain]["gate_passed_for_research_evidence"]
        or gates[domain]["blocking_reasons"]
    ]
    overall_complete = not blocking_domains and not overall_reasons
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
    limitations = _text(document["limitations"], "limitations", maximum=4000)
    return {
        "schema_id": SCHEMA_ID,
        "analysis_kind": ANALYSIS_KIND,
        "research_only": True,
        "dataset_id": dataset_id,
        "scope_id": scope_id,
        "scope_provenance": "declared_unverified",
        "scope_authenticated": False,
        "species_id": species_id,
        "time_unit": time_unit,
        "dataset_provenance": provenance,
        "biology_metadata": {
            "intervention": copy.deepcopy(intervention_metadata),
            "unit_metadata_fields": ["sex", "strain_id", "model_class", "age_cohort_class"],
        },
        "intervention_metadata": copy.deepcopy(intervention_metadata),
        "biological_validation_status": "not_established_by_this_tool",
        "independent_units": registries["independent_units"],
        "arms": registries["arms"],
        "endpoints": registries["endpoints"],
        "assays": registries["assays"],
        "batches": registries["batches"],
        "qc_records": qc_records,
        "adverse_outcome_definitions": registries["adverse_outcome_definitions"],
        "pathology_organs": registries["pathology_organs"],
        "observations": observations,
        "observation_assessments": observation_assessments,
        "independent_unit_assessments": independent_unit_assessments,
        "qc_assessments": qc_assessments,
        "adverse_outcome_assessments": adverse_row_assessments,
        "evidence_ledger": ledger,
        "domain_summaries": summaries,
        "evidence_gates": gates,
        "research_completeness": {
            "evidence_status": overall_status,
            "gate_passed_for_research_evidence": overall_complete,
            "all_seven_native_domains_measured_complete": overall_complete,
            "blocking_domains": blocking_domains,
            "blocking_gate_ids": blocking_domains,
            "blocking_reasons": overall_reasons,
            "maximum_positive_claim": "eligible_for_scoped_human_review" if overall_complete else "none",
            "human_review_status": "eligible_for_scoped_human_review" if overall_complete else "not_eligible",
        },
        "biological_and_clinical_claim_gates": _claim_gates(),
        "readiness": {key: False for key in sorted(READINESS_KEYS)},
        "inference_boundaries": {
            "timepoints_replicates_or_assessments_are_independent_units": False,
            "simulation_models_rerun": False,
            "calibration_rerun": False,
            "models_fit": False,
            "proxy_or_molecular_endpoint_roles_accepted_for_gate": False,
            "cross_assay_values_normalized_or_compared": False,
            "population_effects_inferred": False,
            "composite_safety_or_readiness_score_computed": False,
            "cross_domain_offset_or_composite_function_score_computed": False,
            "simulators_or_calibrators_invoked": False,
            "clinical_effect_or_efficacy_inferred": False,
            "threshold_crossing_is_clinical_efficacy": False,
            "molecular_persistence_or_early_peak_used_for_durability": False,
            "declared_source_provenance_authenticated": False,
        },
        "input_summary": {
            "independent_unit_count": len(registries["independent_units"]),
            "arm_count": len(registries["arms"]),
            "endpoint_count": len(registries["endpoints"]),
            "assay_count": len(registries["assays"]),
            "batch_count": len(registries["batches"]),
            "observation_count": len(observations),
            "qc_record_count": len(qc_records),
            "adverse_outcome_definition_count": len(registries["adverse_outcome_definitions"]),
            "pathology_organ_count": len(registries["pathology_organs"]),
            "adverse_outcome_row_count": len(ledger["adverse_outcomes"]["units"]),
            "durability_row_count": len(ledger["post_withdrawal_durability"]["units"]),
            "intervention_class": intervention_metadata["intervention_class"],
            "cohort_stratum_count": len(summaries[ADVERSE_DOMAIN]["cohort_stratification"]["strata"]),
            "technical_observations_are_independent_units": False,
            "population_effects_estimated": False,
        },
        "nonclaims": [
            {
                "code": code,
                "status": "not_established_by_this_tool",
                "claim_supported": False,
                "blocking_reasons": [NONCLAIMS[code]],
            }
            for code in sorted(NONCLAIMS)
        ],
        "resource_usage": {
            "input_bytes": {"limit": MAX_INPUT_BYTES, "checked_at_ingestion": True},
            "json_nesting": {"limit": MAX_JSON_NESTING, "checked_at_ingestion": True},
            "independent_units": {"used": len(registries["independent_units"]), "limit": MAX_UNITS},
            "arms": {"used": len(registries["arms"]), "limit": MAX_ARMS},
            "endpoints": {"used": len(registries["endpoints"]), "limit": MAX_ENDPOINTS},
            "assays": {"used": len(registries["assays"]), "limit": MAX_ASSAYS},
            "batches": {"used": len(registries["batches"]), "limit": MAX_BATCHES},
            "qc_records": {"used": len(qc_records), "limit": MAX_QC_RECORDS},
            "observations": {"used": len(observations), "limit": MAX_OBSERVATIONS},
            "observations_per_unit": {"limit": MAX_OBSERVATIONS_PER_UNIT},
            "adverse_outcome_definitions": {"used": len(registries["adverse_outcome_definitions"]), "limit": MAX_ADVERSE_OUTCOME_DEFINITIONS},
            "pathology_organs": {"used": len(registries["pathology_organs"]), "limit": MAX_PATHOLOGY_ORGANS},
            "ledger_unit_rows": {"limit": MAX_LEDGER_UNITS},
            "schedule_assessments": {"limit": MAX_SCHEDULE_ASSESSMENTS},
            "required_combinations": {
                "used": required_combination_total,
                "limit": MAX_REQUIRED_COMBINATIONS_TOTAL,
                "per_domain_limit": MAX_REQUIRED_COMBINATIONS_PER_DOMAIN,
                "by_domain": required_combinations_by_domain,
            },
            "blocking_reasons": {
                "used": blocking_reason_total,
                "limit": MAX_BLOCKING_REASONS,
                "checked_during_and_after_gate_materialization": True,
            },
            "gaps_retained": {"limit": MAX_GAPS_RETAINED, "per_domain_truncation": True},
            "serialized_output_bytes": {"limit": MAX_OUTPUT_BYTES, "checked_at_encoding": True},
        },
        "limitations": limitations,
        "method_limitations": list(LIMITATIONS),
    }


def assess_organismal_function_empirical_input(document: Mapping[str, Any]) -> dict[str, Any]:
    """Validate declared organism-level records and return fail-closed research accounting."""
    return _build_report(document)


def _verify_organismal_function_mirrors(report: Mapping[str, Any]) -> None:
    label = "organismal-function native identities"
    assays = {item["assay_id"]: item for item in report["assays"]}
    endpoints = {item["endpoint_id"]: item for item in report["endpoints"]}
    arms_by_id = {item["arm_id"]: item for item in report["arms"]}
    root_kind = report["dataset_provenance"].get("record_kind")
    gates = report["evidence_gates"]
    ledger = report["evidence_ledger"]
    if root_kind != "measured":
        for domain in EMPIRICAL_DOMAINS:
            if gates[domain].get("gate_passed_for_research_evidence"):
                raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: nonmeasured root_kind cannot pass gate")
            if ledger[DOMAIN_LEDGER_KEYS[domain]]["status"] == "sufficient_for_research_evidence":
                expected_st = "synthetic_only" if root_kind == "synthetic" else "inferred_only"
                if gates[domain].get("evidence_status") != expected_st:
                    raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: root_kind vs gate status mismatch")
    obs_assess_by_id = {row["observation_id"]: row for row in report["observation_assessments"]}
    for idx, obs in enumerate(report["observations"]):
        _text(obs.get("endpoint_id"), f"observations[{idx}].endpoint_id")
        _text(obs.get("assay_id"), f"observations[{idx}].assay_id")
        if obs["endpoint_id"] not in endpoints or obs["assay_id"] not in assays or obs.get("arm_id") not in arms_by_id:
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: observation reference invalid")
        exp_status = _occurrence_status(obs, assays[obs["assay_id"]])
        row = obs_assess_by_id.get(obs["observation_id"])
        if row is None or row.get("empirical_status") != exp_status or row.get("record_kind") != obs["provenance"]["record_kind"]:
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: observation_assessments mismatch")
    qc_assess_by_id = {row["qc_id"]: row for row in report["qc_assessments"]}
    for qc in report["qc_records"]:
        row = qc_assess_by_id.get(qc["qc_id"])
        exp_status = _occurrence_status(qc, assays[qc["assay_id"]])
        if row is None or row.get("empirical_status") != exp_status or row.get("record_kind") != qc["provenance"]["record_kind"]:
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: qc_assessments mismatch")
    adv_units = ledger["adverse_outcomes"]["units"]
    adv_assess = report["adverse_outcome_assessments"]
    if len(adv_assess) != len(adv_units):
        raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: adverse_outcome_assessments count mismatch")
    adv_by_pair = {(r["unit_id"], r["arm_id"]): r for r in adv_units}
    for row in adv_assess:
        orig = adv_by_pair.get((row.get("unit_id"), row.get("arm_id")))
        if orig is None or any(row.get(f) != orig.get(f) for f in ("enrolled", "dosed", "surviving", "early_death", "necropsied", "excluded", "terminal_disposition")):
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: adverse_outcome_assessments mismatch")
        if orig.get("terminal_disposition") in TERMINAL_DISPOSITION_FLAGS:
            if (orig.get("surviving"), orig.get("early_death"), orig.get("excluded")) != TERMINAL_DISPOSITION_FLAGS[orig["terminal_disposition"]]:
                if gates[ADVERSE_DOMAIN].get("gate_passed_for_research_evidence"):
                    raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: inconsistent adverse terminal_disposition passed gate")
    registries = {"arms": report["arms"], "independent_units": report["independent_units"]}
    summaries = report["domain_summaries"]
    for domain in EMPIRICAL_DOMAINS:
        entry = ledger[DOMAIN_LEDGER_KEYS[domain]]
        _, exp_unit_count = _arm_accounting(entry, registries)
        if summaries[domain].get("independent_unit_count") != exp_unit_count:
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: domain_summaries[{domain}].independent_unit_count mismatch")
    expected_reasons = [f"{domain}: {reason}" for domain in EMPIRICAL_DOMAINS for reason in gates[domain]["blocking_reasons"]]
    if list(report["research_completeness"].get("blocking_reasons", ())) != expected_reasons:
        raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: research_completeness.blocking_reasons mismatch")


def _report_spec() -> _empirical_core.EmpiricalReportSpec:
    return _empirical_core.EmpiricalReportSpec(
        schema_id=SCHEMA_ID,
        label="organismal-function native identities",
        analysis_kind=ANALYSIS_KIND,
        domains=EMPIRICAL_DOMAINS,
        domain_ledger_keys=DOMAIN_LEDGER_KEYS,
        required_report_keys=(
            "dataset_id",
            "scope_id",
            "species_id",
            "time_unit",
            "dataset_provenance",
            "intervention_metadata",
            "independent_units",
            "arms",
            "endpoints",
            "assays",
            "batches",
            "qc_records",
            "adverse_outcome_definitions",
            "pathology_organs",
            "observations",
            "evidence_ledger",
            "limitations",
        ),
        registry_fields=(
            "independent_units",
            "arms",
            "endpoints",
            "assays",
            "batches",
            "qc_records",
            "adverse_outcome_definitions",
            "pathology_organs",
            "observations",
        ),
        object_fields=("dataset_provenance", "intervention_metadata", "evidence_ledger"),
        claim_keys=tuple(sorted(READINESS_KEYS)),
        expected_claim_gate_reasons=(
            NONCLAIMS["direct_measured_provenance_is_unverified"],
            NONCLAIMS["no_clinical_safety_efficacy_or_readiness"],
        ),
        input_summary_count_keys={
            "independent_unit_count": "independent_units",
            "arm_count": "arms",
            "endpoint_count": "endpoints",
            "assay_count": "assays",
            "batch_count": "batches",
            "observation_count": "observations",
            "qc_record_count": "qc_records",
            "adverse_outcome_definition_count": "adverse_outcome_definitions",
            "pathology_organ_count": "pathology_organs",
        },
        resource_usage_count_keys={
            "independent_units": "independent_units",
            "arms": "arms",
            "endpoints": "endpoints",
            "assays": "assays",
            "batches": "batches",
            "qc_records": "qc_records",
            "observations": "observations",
            "adverse_outcome_definitions": "adverse_outcome_definitions",
            "pathology_organs": "pathology_organs",
        },
        limit_keys={
            "input_bytes": "MAX_INPUT_BYTES",
            "json_nesting": "MAX_JSON_NESTING",
            "independent_units": "MAX_UNITS",
            "arms": "MAX_ARMS",
            "endpoints": "MAX_ENDPOINTS",
            "assays": "MAX_ASSAYS",
            "batches": "MAX_BATCHES",
            "qc_records": "MAX_QC_RECORDS",
            "observations": "MAX_OBSERVATIONS",
            "observations_per_unit": "MAX_OBSERVATIONS_PER_UNIT",
            "adverse_outcome_definitions": "MAX_ADVERSE_OUTCOME_DEFINITIONS",
            "pathology_organs": "MAX_PATHOLOGY_ORGANS",
            "ledger_unit_rows": "MAX_LEDGER_UNITS",
            "schedule_assessments": "MAX_SCHEDULE_ASSESSMENTS",
            "blocking_reasons": "MAX_BLOCKING_REASONS",
            "gaps_retained": "MAX_GAPS_RETAINED",
            "serialized_output_bytes": "MAX_OUTPUT_BYTES",
        },
        era="era_a",
        extra_verifier=_verify_organismal_function_mirrors,
    )


def _validate_emitted_report(document: Mapping[str, Any], *, source_id: str = "native report") -> dict[str, Any]:
    """Structurally verify an emitted organismal-function report without invoking ``_build_report``."""
    _empirical_core.verify_emitted_report_v1(
        document,
        _report_spec(),
        source_id=source_id,
        limits={
            "MAX_INPUT_BYTES": MAX_INPUT_BYTES,
            "MAX_JSON_NESTING": MAX_JSON_NESTING,
            "MAX_UNITS": MAX_UNITS,
            "MAX_ARMS": MAX_ARMS,
            "MAX_ENDPOINTS": MAX_ENDPOINTS,
            "MAX_ASSAYS": MAX_ASSAYS,
            "MAX_BATCHES": MAX_BATCHES,
            "MAX_QC_RECORDS": MAX_QC_RECORDS,
            "MAX_OBSERVATIONS": MAX_OBSERVATIONS,
            "MAX_OBSERVATIONS_PER_UNIT": MAX_OBSERVATIONS_PER_UNIT,
            "MAX_ADVERSE_OUTCOME_DEFINITIONS": MAX_ADVERSE_OUTCOME_DEFINITIONS,
            "MAX_PATHOLOGY_ORGANS": MAX_PATHOLOGY_ORGANS,
            "MAX_LEDGER_UNITS": MAX_LEDGER_UNITS,
            "MAX_SCHEDULE_ASSESSMENTS": MAX_SCHEDULE_ASSESSMENTS,
            "MAX_BLOCKING_REASONS": MAX_BLOCKING_REASONS,
            "MAX_GAPS_RETAINED": MAX_GAPS_RETAINED,
            "MAX_OUTPUT_BYTES": MAX_OUTPUT_BYTES,
        },
        nonclaims=NONCLAIMS,
        limitations=LIMITATIONS,
    )
    return document


def encode_organismal_function_empirical(report: Mapping[str, Any], *, validate: bool = False) -> bytes:
    """Encode bounded deterministic sorted strict-finite JSON plus one newline."""
    encoder = json.JSONEncoder(indent=2, sort_keys=True, allow_nan=False)
    encoded = bytearray()
    for chunk in encoder.iterencode(report):
        chunk_bytes = chunk.encode("utf-8")
        if len(encoded) + len(chunk_bytes) + 1 > MAX_OUTPUT_BYTES:
            raise ValueError(f"organismal-function empirical report exceeds {MAX_OUTPUT_BYTES} serialized bytes")
        encoded.extend(chunk_bytes)
    encoded.extend(b"\n")
    if validate and isinstance(report, Mapping) and "schema_id" in report:
        _validate_emitted_report(report)
    return bytes(encoded)
