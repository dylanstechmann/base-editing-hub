"""Offline deterministic pairwise combination-interaction evidence accounting.

Inventories declared native animal/human records for exactly two active
components (A and B, with A, B, AB, and control contexts). It fits no effect,
pharmacokinetic, interaction, synergy, safety, risk, or clinical model and
never recommends treatment. Declared provenance is inventoried, not
authenticated.
"""

from __future__ import annotations

import json
import math
import os
import re
import stat
from collections.abc import Mapping, Sequence
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

SCHEMA_ID = "baseevidence-combination-interaction-empirical/1"
INPUT_SCHEMA_ID = "baseevidence-combination-interaction-empirical-input/1"
ANALYSIS_KIND = "offline_deterministic_combination_interaction_independent_unit_evidence_accounting"
SCOPE_KEY = "combination_interaction_empirical"
PREFIX = SCOPE_KEY
D1 = f"{PREFIX}.component_resolved_design_allocation_and_exposure_attribution"
D2 = f"{PREFIX}.component_specific_pharmacology_and_overlap_exposure"
D3 = f"{PREFIX}.genomic_instability_clonal_expansion_and_neoplasia"
D4 = f"{PREFIX}.multi_system_adverse_outcomes_and_functional_harm"
D5 = f"{PREFIX}.post_cessation_resolution_rechallenge_and_late_onset_surveillance"
EMPIRICAL_DOMAINS = (D1, D2, D3, D4, D5)
DOMAIN_CODES = {f"D{index}": domain for index, domain in enumerate(EMPIRICAL_DOMAINS, 1)}
DOMAIN_BY_CODE = dict(DOMAIN_CODES)
DOMAIN_LEDGER_KEYS = {
    D1: "component_resolved_design_allocation_and_exposure_attribution",
    D2: "component_specific_pharmacology_and_overlap_exposure",
    D3: "genomic_instability_clonal_expansion_and_neoplasia",
    D4: "multi_system_adverse_outcomes_and_functional_harm",
    D5: "post_cessation_resolution_rechallenge_and_late_onset_surveillance",
}
CORE_CODES = frozenset({"D1", "D2", "D3", "D4", "D5"})
CORE_DOMAINS = frozenset(DOMAIN_BY_CODE[code] for code in CORE_CODES)
DOMAIN_ROLES = {
    D1: ("allocation_and_terminal_conservation_audit", "component_resolved_exposure_attribution_audit"),
    D2: (
        "exposure_timeline_and_overlap", "component_systemic_exposure", "component_target_site_exposure",
        "pk_toxicokinetic_measurement", "pd_target_engagement_measurement", "cross_target_measurement",
    ),
    D3: (
        "baseline_genome_integrity", "longitudinal_genome_integrity", "clonal_emergence_and_expansion",
        "tumor_incidence_latency_multiplicity", "blinded_multi_organ_pathology_metastasis_and_cause",
    ),
    D4: (
        "cardiovascular_thrombotic", "metabolic", "hepatic", "renal", "immune_hematologic", "neurologic",
        "endocrine_gonadal_reproductive", "musculoskeletal_soft_tissue", "direct_function_mortality",
    ),
    D5: (
        "actual_cessation_and_exposure_persistence", "post_cessation_resolution_recurrence",
        "rechallenge_response", "late_onset_surveillance",
    ),
}
COMPONENT_SPECIFIC_ROLES = frozenset({"component_systemic_exposure", "component_target_site_exposure"})
ADVERSE_CATEGORIES = DOMAIN_ROLES[D4]
ROLE_ENDPOINT_KIND = {
    D1: {
        "allocation_and_terminal_conservation_audit": "design_audit",
        "component_resolved_exposure_attribution_audit": "design_audit",
    },
    D2: {
        "exposure_timeline_and_overlap": "exposure_timeline",
        "component_systemic_exposure": "systemic_exposure",
        "component_target_site_exposure": "target_site_exposure",
        "pk_toxicokinetic_measurement": "pk_toxicokinetic",
        "pd_target_engagement_measurement": "pd_target_engagement",
        "cross_target_measurement": "cross_target",
    },
    D3: {
        "baseline_genome_integrity": "genome_integrity",
        "longitudinal_genome_integrity": "genome_integrity",
        "clonal_emergence_and_expansion": "clonal_tracking",
        "tumor_incidence_latency_multiplicity": "tumor_pathology",
        "blinded_multi_organ_pathology_metastasis_and_cause": "blinded_pathology",
    },
    D4: {category: "adverse_outcome" for category in ADVERSE_CATEGORIES},
    D5: {
        "actual_cessation_and_exposure_persistence": "cessation_persistence",
        "post_cessation_resolution_recurrence": "withdrawal_outcome",
        "rechallenge_response": "rechallenge_outcome",
        "late_onset_surveillance": "late_surveillance",
    },
}
ALL_ROLES = {
    domain: frozenset(ROLE_ENDPOINT_KIND[domain])
    for domain in EMPIRICAL_DOMAINS
}
ENDPOINT_KINDS = frozenset(kind for values in ROLE_ENDPOINT_KIND.values() for kind in values.values())
QC_PROFILE_BY_ENDPOINT_KIND = {
    "design_audit": "design_audit",
    "exposure_timeline": "exposure_timeline",
    "systemic_exposure": "exposure_pk",
    "target_site_exposure": "exposure_pk",
    "pk_toxicokinetic": "exposure_pk",
    "pd_target_engagement": "exposure_pd",
    "cross_target": "exposure_cross_target",
    "genome_integrity": "genome_integrity",
    "clonal_tracking": "clonal_tracking",
    "tumor_pathology": "tumor_pathology",
    "blinded_pathology": "blinded_pathology",
    "adverse_outcome": "adverse_outcome",
    "cessation_persistence": "cessation_persistence",
    "withdrawal_outcome": "withdrawal_outcome",
    "rechallenge_outcome": "rechallenge_outcome",
    "late_surveillance": "late_surveillance",
}
QC_PROFILE_COMPONENTS = {
    "design_audit": frozenset({"provenance_chain", "design_audit_completeness"}),
    "exposure_timeline": frozenset({"provenance_chain", "schedule_adherence", "sampling_time_verification"}),
    "exposure_pk": frozenset({"provenance_chain", "matrix_blank", "calibration", "recovery", "lod_confirmed"}),
    "exposure_pd": frozenset({"provenance_chain", "target_specificity", "positive_control", "negative_control"}),
    "exposure_cross_target": frozenset({"provenance_chain", "specificity", "sensitivity", "matrix"}),
    "genome_integrity": frozenset({"provenance_chain", "sensitivity_lod", "positive_control", "negative_control", "blinded_review"}),
    "clonal_tracking": frozenset({"provenance_chain", "sensitivity_lod", "positive_control", "negative_control", "lineage_identity"}),
    "tumor_pathology": frozenset({"provenance_chain", "sensitivity_lod", "blinded_review", "multi_organ_sampling", "cause_attribution"}),
    "blinded_pathology": frozenset({"provenance_chain", "sensitivity_lod", "blinded_review", "multi_organ_sampling", "cause_attribution"}),
    "adverse_outcome": frozenset({"provenance_chain", "adverse_ascertainment", "blinded_adjudication", "itt_denominator"}),
    "cessation_persistence": frozenset({"provenance_chain", "persistence_assay", "assay_specificity"}),
    "withdrawal_outcome": frozenset({"provenance_chain", "withdrawal_chronology", "outcome_ascertainment"}),
    "rechallenge_outcome": frozenset({"provenance_chain", "rechallenge_chronology", "washout_confirmation"}),
    "late_surveillance": frozenset({"provenance_chain", "late_surveillance_completeness", "sensitivity_lod"}),
}
QC_COMPONENTS = frozenset().union(*QC_PROFILE_COMPONENTS.values())
EXPECTED_MEASUREMENT_CLASS = {
    "design_audit": "design_audit",
    "exposure_timeline": "categorical",
    "systemic_exposure": "quantitative",
    "target_site_exposure": "quantitative",
    "pk_toxicokinetic": "quantitative",
    "pd_target_engagement": "quantitative",
    "cross_target": "quantitative",
    "genome_integrity": "quantitative",
    "clonal_tracking": "quantitative",
    "tumor_pathology": "pathology",
    "blinded_pathology": "pathology",
    "adverse_outcome": "event",
    "cessation_persistence": "categorical",
    "withdrawal_outcome": "categorical",
    "rechallenge_outcome": "categorical",
    "late_surveillance": "pathology",
}
QUANTITATIVE_ENDPOINT_KINDS = frozenset({
    "systemic_exposure", "target_site_exposure", "pk_toxicokinetic", "pd_target_engagement",
    "cross_target", "genome_integrity", "clonal_tracking",
})
REQUIRES_LOD_KINDS = frozenset({
    "systemic_exposure", "target_site_exposure", "pk_toxicokinetic", "pd_target_engagement",
    "cross_target", "genome_integrity", "clonal_tracking", "tumor_pathology", "blinded_pathology",
    "late_surveillance",
})
PATHOLOGY_ENDPOINT_KINDS = frozenset({"tumor_pathology", "blinded_pathology", "late_surveillance"})
D2_ENDPOINT_KINDS = frozenset({
    "exposure_timeline", "systemic_exposure", "target_site_exposure", "pk_toxicokinetic",
    "pd_target_engagement", "cross_target",
})
D3_ENDPOINT_KINDS = frozenset({"genome_integrity", "clonal_tracking", "tumor_pathology", "blinded_pathology"})
MODEL_CLASSES = frozenset({"animal", "human", "ex_vivo", "organoid", "plant", "in_silico", "in_vitro", "other_non_native"})
NATIVE_MODEL_CLASSES = frozenset({"animal", "human"})
DESIGN_CLASSES = frozenset({
    "animal_in_vivo", "human_observational", "human_interventional",
    "ex_vivo", "organoid", "plant", "in_silico", "in_vitro", "other_non_native",
})
NATIVE_DESIGN_CLASSES = frozenset({"animal_in_vivo", "human_observational", "human_interventional"})
MODEL_DESIGN_CLASSES = {
    "animal": frozenset({"animal_in_vivo"}),
    "human": frozenset({"human_observational", "human_interventional"}),
    "ex_vivo": frozenset({"ex_vivo"}),
    "organoid": frozenset({"organoid"}),
    "plant": frozenset({"plant"}),
    "in_silico": frozenset({"in_silico"}),
    "in_vitro": frozenset({"in_vitro"}),
    "other_non_native": frozenset({"other_non_native"}),
}
DESIGN_STRUCTURES = frozenset({
    "factorial_parallel", "within_unit_crossover", "parallel_combination_only", "sequential_add_on",
    "sequential_add_on_reverse", "combination_only", "observational_exposure_groups", "other_declared",
})
ATTRIBUTING_EXPERIMENTAL_STRUCTURES = frozenset({"factorial_parallel", "within_unit_crossover"})
CLAIM_TARGETS = frozenset({"combined_use", "added_component_effect", "component_contribution", "interaction_departure"})
INTERACTION_SCALES = frozenset({"additive", "multiplicative", "not_applicable"})
CONTRAST_COMPARATOR_ROLES = frozenset({
    "single_A_direct_effect", "single_B_direct_effect", "negative_object", "active_precipitant",
    "dual_control", "shared_background", "unexposed_reference", "positive_hazard", "combined_use_comparator",
})
PK_MOIETIES = frozenset({"parent", "active_moiety", "metabolite"})
PK_OBJECT_ROLES = frozenset({"object", "precipitant", "dual_object_precipitant"})
PK_DIRECTIONS = frozenset({"A_to_B", "B_to_A", "PD"})
D2_COMPARTMENTS = frozenset({"systemic", "target_site", "multi_organ", "not_applicable"})
ASSAY_DETECTABLE_KINDS = frozenset({
    "molecular_lesion", "clonal_expansion", "pathology_confirmed_neoplasia", "direct_function_mortality",
    "protocol_system_coverage", "unexpected_adverse_occurrence", "exposure_or_pharmacology", "pd_target_engagement", "not_applicable",
})
D3_EVIDENCE_LAYERS = frozenset({"molecular_lesion", "clone", "pathology_confirmed_neoplasia", "not_applicable"})
D3_DISEASE_TEMPORALITIES = frozenset({"baseline_prevalent", "incident", "not_applicable"})
PATHOLOGY_CONFIRMATION_STATUSES = frozenset({"confirmed_positive", "confirmed_negative", "not_confirmed", "not_applicable"})
PATHOLOGY_EVALUATION_CONTEXTS = frozenset({"protocol_scheduled", "competing_terminal_event"})
ORGANISM_INCIDENCE_STATUSES = frozenset({"positive", "negative", "not_applicable"})
BASELINE_PREVALENCE_STATUSES = frozenset({"present", "absent", "not_assessed", "not_applicable"})
ADVERSE_OCCURRENCE_KINDS = frozenset({"protocol_scheduled", "unexpected_off_schedule", "additional_same_time"})
ADVERSE_ENDPOINT_ROLES = frozenset({"system_coverage", "direct_function_mortality", "unexpected_adverse_occurrence"})
SERIOUSNESS_STATUSES = frozenset({"not_serious", "serious"})
EXPECTEDNESS_STATUSES = frozenset({"expected", "unexpected", "not_applicable"})
ASCERTAINMENT_WINDOWS = frozenset({"on_study", "on_treatment", "post_discontinuation"})
RISK_CONTEXTS = frozenset({"monotherapy", "combination", "shared_background", "overlapping_risk"})
INITIATION_ORDERS = frozenset({"simultaneous", "A_first", "B_first", "A_only", "B_only", "not_applicable"})
RECHALLENGE_PERSISTENCE_STATES = frozenset({"absent", "persistent", "resolved", "unknown"})
ACTIVITY_CESSATION_STATES = frozenset({"ceased", "persistent", "not_present", "unknown"})
EXPOSURE_STATE_DEPENDENCE = frozenset({"concurrent_active", "sequential_state_dependent"})
RECHALLENGE_EVIDENCE_ROLES = frozenset({"eligible_naive_rechallenge", "context_only_persistent", "not_applicable"})
RECHALLENGE_CONTEXT_ONLY_EXCLUSION_CODE = "context_only_persistent_rechallenge_excluded"
UNIT_KINDS = frozenset({"organism", "participant", "culture", "model", "other"})
EXPOSURE_GROUPS = frozenset({"A", "B", "AB", "none"})
CONTROL_KINDS = frozenset({
    "vehicle", "sham", "untreated", "unexposed_reference", "positive_hazard", "active_comparator",
})
NEGATIVE_CONTROL_KINDS = frozenset({"vehicle", "sham", "untreated"})
ALLOCATION_BASES = frozenset({"researcher_assigned", "observed_exposure"})
COMPONENT_KINDS = frozenset({
    "cage", "litter", "housing", "site", "clinic", "cohort", "operator", "assay_batch",
    "husbandry_run", "household", "culture_vessel", "other",
})
ANIMAL_COMPONENT_KINDS = frozenset({"cage", "litter", "housing", "site", "operator", "assay_batch", "husbandry_run", "other"})
HUMAN_COMPONENT_KINDS = frozenset({"site", "clinic", "cohort", "operator", "assay_batch", "household", "other"})
NON_NATIVE_COMPONENT_KINDS = COMPONENT_KINDS
CLUSTERING_COMPONENT_KINDS = frozenset({"cage", "litter", "housing", "husbandry_run", "household", "culture_vessel"})
NON_CLUSTERING_COMPONENT_KINDS = frozenset({"site", "clinic", "operator", "assay_batch"})
OVERLAP_RELATIONS = frozenset({
    "concurrent_full", "concurrent_partial", "sequential_A_then_B", "sequential_B_then_A",
    "nonoverlapping_other", "other_declared",
})
TERMINAL_DISPOSITIONS = frozenset({
    "survived_to_horizon", "died", "euthanized_scheduled", "euthanized_morbid", "lost_to_followup",
    "withdrawn", "unknown",
})
REQUIRING_TERMINAL_TIME = frozenset({"died", "euthanized_scheduled", "euthanized_morbid", "lost_to_followup", "withdrawn"})
OBSERVATION_STATUSES = frozenset({"measured", "unknown", "not_assessed", "unevaluable", "conflicting"})
DETECTION_STATUSES = frozenset({
    "positive", "negative", "observed_zero", "below_lod", "below_loq", "assessed", "not_applicable",
})
HARM_OUTCOMES = frozenset({"no_adverse_outcome", "nonresponse", "worse_or_adverse", "other_measured", "unknown"})
EVENT_SEVERITIES = frozenset({"mild", "moderate", "severe", "life_threatening", "fatal"})
ADVERSE_OUTCOME_STATUSES = frozenset({"resolved", "ongoing", "sequelae", "fatal", "no_adverse_outcome", "unknown"})
ATTRIBUTIONS = frozenset({"not_applicable", "unrelated", "unlikely", "possible", "probable", "definite", "unknown"})
TECHNICAL_ARTIFACT_KINDS = frozenset({"none", "site", "lesion", "sample", "visit", "assay", "technical_repeat", "run"})
PHASES = frozenset({"baseline", "on_exposure", "post_cessation", "rechallenge", "late_surveillance", "terminal", "other_declared"})
STANDARD_PHASES = {
    D1: frozenset({"baseline"}),
    D2: frozenset({"baseline", "on_exposure"}),
}
OBSERVATIONAL_DESIGN_TYPES = frozenset({
    "incident_new_user_cohort", "new_user_active_comparator_cohort", "prevalent_new_user_cohort",
    "prevalent_user_cohort", "target_trial_emulation", "nested_case_control", "self_controlled_case_series",
    "other_declared_native_observational",
})
EXPLICIT_NON_INCIDENT_DESIGNS = frozenset({
    "prevalent_user_cohort", "nested_case_control", "self_controlled_case_series",
    "other_declared_native_observational",
})
EXPOSURE_PERSISTENCE_STATES = frozenset({
    "no_persistent_exposure", "persistent_editor", "persistent_vector", "persistent_depot_or_implant",
    "mixed_persistent", "unknown",
})
PERSISTENT_STATES = frozenset({"persistent_editor", "persistent_vector", "persistent_depot_or_implant", "mixed_persistent"})
IN_VIVO_MATRICES = frozenset({
    "plasma_serum_blood", "target_tissue", "multi_organ_tissue", "genomic_dna", "urine",
    "cerebrospinal_fluid", "other_in_vivo_matrix",
})
NON_NATIVE_MATRICES = frozenset({"in_vitro_matrix", "organoid_matrix", "culture_media", "in_silico_model"})
MATRICES = IN_VIVO_MATRICES | NON_NATIVE_MATRICES
SYSTEM_CONTEXTS = frozenset({"in_vivo", "ex_vivo", "in_vitro", "in_silico", "model", "not_applicable"})
MEASUREMENT_CLASSES = frozenset({"design_audit", "quantitative", "categorical", "pathology", "event"})
CLAIM_KEYS = (
    "biological_effect_established",
    "clinical_efficacy_established",
    "clinical_safety_established",
    "combination_interaction_established",
    "synergy_additivity_antagonism_established",
    "interaction_model_established",
    "safety_score_established",
    "treatment_recommendation_established",
    "human_relevance_established",
    "readiness_established",
    "intervention_authorized",
)
NONCLAIMS = {
    "not_recommendation_or_authority": "This assessor never recommends treatment and is not a safety score, interaction model, or clinical authority.",
    "no_interaction_or_synergy_estimate": "No synergy, additivity, antagonism, DDI score, AUC, half-life, clearance, or fitted PK/interaction estimate is computed.",
    "no_named_compound_claims": "Component labels/class labels are opaque declarations; no biological claim about any named compound is made.",
    "component_attribution_floor": "Claim-specific contrasts are required: AB-vs-A can support added_component_effect only; component contribution needs A/B/AB/control or a typed justified alternative; interaction departure needs factorial/crossover or explicit direct-effect/dual-control support. No effect or no-interaction declaration is emitted.",
    "negative_results_retained": "Measured adverse, nonresponse, worse, positive genotoxicity, or tumor findings are complete measured outcomes, not blockers merely for being unfavorable.",
    "negative_genotoxicity_not_safety": "Negative genotoxicity, absence of detected tumors, or zero counts never establish zero risk or offset clonal, tumor, pathology, or follow-up gaps.",
    "unknown_null_not_zero": "Missing, null, unknown, unevaluable, conflicting, 0/0, and below-LOD remain distinct from observed zero and never imply absence or safety.",
    "no_cross_context_transfer": "One report binds one species/model/population/regimen/time origin/unit; no cross-species, disease-to-healthy, animal-to-human, dose, regimen, stratum, arm, visit, assay, or source pooling is inferred.",
    "no_proxy_substitution": "Surrogates such as hormone levels, body composition, inflammatory markers, pathway markers, editing rates, in-vitro DDI, or non-native models never substitute for native domain endpoints.",
    "declared_provenance_unverified": "Every provenance and identity declaration is inventoried, not authenticated.",
    "scoped_review_only": "Complete applicable-domain research accounting permits at most eligible_for_scoped_human_review, meaning scoped human reviewer assessment and never clinical eligibility.",
    "persistent_exposure_not_cessation": "Persistent editor/vector/depot exposure states remain distinct from administration cessation and never exempt late surveillance.",
    "persistent_controls_not_na": "Populated domains or adverse categories cannot be marked not_applicable; all five ordered domains are core and noncompensating.",
    "independent_unit_floor_not_power": "Visits, sites, lesions, samples, assays, cages, litters, runs, and technical repeats never inflate independent n; two independent units/components per required arm/stratum are a completeness floor, never power.",
}
LIMITATIONS = (
    "Deterministic standard-library accounting of declared native records only; no biological, safety, interaction, PK, or efficacy model is run.",
    "Provenance, allocation, husbandry, assay, QC, exposure, genomic, pathology, adverse, and cessation declarations remain unauthenticated.",
    "Research completeness is not biological interaction, efficacy, safety, human relevance, readiness, or authorization.",
    "Synthetic, derived, model, proxy, QC-only, non-native, in-vitro, ex-vivo, organoid, plant, and in-silico records are inventoried but cannot satisfy native eligible gates.",
    "At least two genuinely independent units/components per required arm/stratum is a completeness floor, never statistical power.",
)

MAX_INPUT_BYTES = 32_000_000
MAX_OUTPUT_BYTES = 64_000_000
MAX_JSON_NESTING = 128
MAX_JSON_NODES = 1_000_000
MAX_JSON_INTEGER_DIGITS = 4000
MAX_DECIMAL_DIGITS = 4000
MAX_JSON_STRING_CHARS = 4000
MAX_JSON_KEY_CHARS = 256
READ_CHUNK_BYTES = 1_048_576
MAX_STRATA = 128
MAX_ARMS = 128
MAX_ASSIGNMENT_COMPONENTS = 4096
MAX_UNITS = 4096
MAX_REQUIREMENTS = 4096
MAX_ASSAYS = 4096
MAX_QC_RECORDS = 65_536
MAX_OBSERVATIONS = 262_144
MAX_ADVERSE_RECORDS = 65_536
MAX_OBSERVATIONS_PER_UNIT = 4096
MAX_SCHEDULE_ASSESSMENTS = 128
MAX_REQUIRED_COMBINATIONS = 1_000_000
MAX_CANDIDATE_SCOPES = 1_000_000
MAX_GRAPH_WORK = 1_000_000
MAX_BLOCKING_REASONS = 20_000
MAX_GAPS_RETAINED = 512
MAX_NATIVE_NUMBER = Decimal("1e300")


class _Issues:
    def __init__(self, budget: _WorkBudget | None = None) -> None:
        self.codes: list[str] = []
        self.reasons: list[str] = []
        self._reason_set: set[str] = set()
        self.budget = budget

    def add(self, code: str, message: str) -> None:
        if message not in self._reason_set and self.budget is not None:
            self.budget.charge_blocking(1)
        if message not in self._reason_set:
            self._reason_set.add(message)
            self.reasons.append(message)
        if code not in self.codes:
            self.codes.append(code)
        if len(self.reasons) > MAX_BLOCKING_REASONS:
            raise ValueError(f"blocking reasons exceed {MAX_BLOCKING_REASONS}")

    def extend(self, items: Sequence[tuple[str, str]]) -> None:
        for code, message in items:
            self.add(code, message)


class _Gaps:
    def __init__(self) -> None:
        self.count = 0
        self.retained: list[dict[str, Any]] = []

    def add(self, gap: dict[str, Any]) -> None:
        self.count += 1
        if len(self.retained) < MAX_GAPS_RETAINED:
            self.retained.append(gap)

    def payload(self) -> dict[str, Any]:
        return {
            "gap_count": self.count,
            "gaps": sorted(self.retained, key=_canonical_json),
            "gaps_truncated": self.count > len(self.retained),
        }


class _WorkBudget:
    def __init__(self) -> None:
        self.required = 0
        self.candidates = 0
        self.graph = 0
        self.index = 0
        self.blocking_reasons = 0
        self.by_domain = {domain: 0 for domain in EMPIRICAL_DOMAINS}
        self.candidates_by_domain = {domain: 0 for domain in EMPIRICAL_DOMAINS}

    def charge_required(self, domain: str, count: int) -> None:
        if self.required + count > MAX_REQUIRED_COMBINATIONS:
            raise ValueError(f"required observation work exceeds pre-materialization budget {MAX_REQUIRED_COMBINATIONS}")
        self.required += count
        self.by_domain[domain] += count

    def charge_candidates(self, domain: str, count: int) -> None:
        if self.candidates + count > MAX_CANDIDATE_SCOPES:
            raise ValueError(f"candidate scope work exceeds preflight budget {MAX_CANDIDATE_SCOPES}")
        self.candidates += count
        self.candidates_by_domain[domain] += count

    def charge_graph(self, count: int) -> None:
        if self.graph + count > MAX_GRAPH_WORK:
            raise ValueError(f"independence graph exceeds pre-traversal budget {MAX_GRAPH_WORK}")
        self.graph += count

    def charge_index(self, count: int) -> None:
        if self.index + count > MAX_GRAPH_WORK:
            raise ValueError(f"registry indexing exceeds pre-index budget {MAX_GRAPH_WORK}")
        self.index += count

    def charge_blocking(self, count: int) -> None:
        if self.blocking_reasons + count > MAX_BLOCKING_REASONS:
            raise ValueError(f"blocking reasons exceed {MAX_BLOCKING_REASONS}")
        self.blocking_reasons += count


def _contains_surrogate(value: str) -> bool:
    return any(0xD800 <= ord(character) <= 0xDFFF for character in value)


def _mapping(value: Any, name: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping) or any(not isinstance(key, str) or _contains_surrogate(key) for key in value):
        raise ValueError(f"{name} must be an object with string keys containing Unicode scalar values")
    return value


def _sequence(value: Any, name: str) -> Sequence[Any]:
    if isinstance(value, (str, bytes, bytearray)) or not isinstance(value, Sequence):
        raise ValueError(f"{name} must be an array")
    return value


def _keys(value: Mapping[str, Any], *, required: set[str], name: str) -> None:
    missing = sorted(required - value.keys())
    unknown = sorted(value.keys() - required)
    if missing:
        raise ValueError(f"{name} is missing required field(s): {', '.join(missing)}")
    if unknown:
        raise ValueError(f"{name} has unknown field(s): {', '.join(unknown)}")


def _text(value: Any, name: str, *, maximum: int = 200) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > maximum or _contains_surrogate(value):
        raise ValueError(f"{name} must be a nonempty Unicode-scalar string of at most {maximum} characters")
    return value


def _nullable_text(value: Any, name: str, *, maximum: int = 4000) -> str | None:
    return None if value is None else _text(value, name, maximum=maximum)


def _boolean(value: Any, name: str) -> bool:
    if type(value) is not bool:
        raise ValueError(f"{name} must be a boolean")
    return value


def _decimal(value: Any, name: str, *, nullable: bool = False, nonnegative: bool = False, positive: bool = False) -> Decimal | None:
    if value is None and nullable:
        return None
    if type(value) is bool or type(value) not in (int, float, Decimal):
        raise ValueError(f"{name} must be a finite decimal number (booleans are not numbers)")
    if type(value) is int:
        result = Decimal(value)
    elif type(value) is float:
        if not math.isfinite(value):
            raise ValueError(f"{name} must be finite")
        result = Decimal.from_float(0.0 if value == 0.0 else value)
    else:
        result = value
    if not result.is_finite() or len(result.as_tuple().digits) > MAX_DECIMAL_DIGITS or abs(result.as_tuple().exponent) > MAX_DECIMAL_DIGITS or result.copy_abs() > MAX_NATIVE_NUMBER:
        raise ValueError(f"{name} must be finite within the native decimal/digit bound")
    if result == 0:
        result = Decimal(0)
    if nonnegative and result < 0:
        raise ValueError(f"{name} must be nonnegative")
    if positive and result <= 0:
        raise ValueError(f"{name} must be positive")
    return result


def _decimal_output_width(value: int | float | Decimal) -> int:
    number = _decimal(value, "decimal output width")
    if number == 0:
        return 1
    parts = number.as_tuple()
    digits = len(parts.digits)
    exponent = parts.exponent
    if exponent >= 0:
        return parts.sign + digits + exponent
    return parts.sign + max(digits + exponent, 1) + 1 + (-exponent)


def _integer(value: Any, name: str, *, nullable: bool = False, positive: bool = False) -> int | None:
    if value is None and nullable:
        return None
    if type(value) is not int:
        raise ValueError(f"{name} must be an integer (booleans are not integers)")
    if value < 0 or positive and value == 0:
        raise ValueError(f"{name} must be {'positive' if positive else 'nonnegative'}")
    if value > MAX_NATIVE_NUMBER:
        raise ValueError(f"{name} exceeds the native integer bound")
    return value


def _exact_sum(values: Sequence[tuple[Decimal, int]]) -> tuple[int, int]:
    scaled = []
    for value, sign in values:
        if sign not in (-1, 1):
            raise ValueError("exact decimal sum coefficients must be -1 or 1")
        parts = value.as_tuple()
        coefficient = int("".join(str(digit) for digit in parts.digits)) or 0
        scaled.append(((-coefficient if parts.sign else coefficient) * sign, parts.exponent))
    exponent = min(item[1] for item in scaled)
    return sum(coefficient * 10 ** (part_exponent - exponent) for coefficient, part_exponent in scaled), exponent


def _exact_ge_gap(next_value: Decimal, previous_value: Decimal, gap: Decimal) -> bool:
    coefficient, _ = _exact_sum([(next_value, 1), (previous_value, -1), (gap, -1)])
    return coefficient >= 0


def _exact_difference_equals(left: Decimal, right: Decimal, actual: Decimal) -> bool:
    coefficient, _ = _exact_sum([(left, 1), (right, -1), (actual, -1)])
    return coefficient == 0


def _json_exact_equal(left: Any, right: Any) -> bool:
    numeric = (int, float, Decimal)
    pending = [(left, right, 1)]
    while pending:
        left_value, right_value, depth = pending.pop()
        if depth > MAX_JSON_NESTING:
            raise ValueError(f"exact JSON comparison nesting exceeds {MAX_JSON_NESTING}")
        if type(left_value) in numeric and type(right_value) in numeric and type(left_value) is not bool and type(right_value) is not bool:
            if _decimal(left_value, "left") != _decimal(right_value, "right"):
                return False
            continue
        if type(left_value) is not type(right_value):
            return False
        if isinstance(left_value, Mapping):
            if left_value.keys() != right_value.keys():
                return False
            pending.extend((left_value[key], right_value[key], depth + 1) for key in left_value)
        elif isinstance(left_value, list):
            if len(left_value) != len(right_value):
                return False
            pending.extend((a, b, depth + 1) for a, b in zip(left_value, right_value, strict=True))
        elif left_value != right_value:
            return False
    return True


def _ids(value: Any, name: str, *, maximum: int = 4096) -> list[str]:
    raw = _sequence(value, name)
    if len(raw) > maximum:
        raise ValueError(f"{name} exceeds {maximum} entries")
    if len(set(raw)) != len(raw):
        raise ValueError(f"{name} must contain unique IDs")
    items = [_text(item, f"{name}[{index}]") for index, item in enumerate(raw)]
    return sorted(items)


def _times(value: Any, name: str, *, maximum: int = MAX_SCHEDULE_ASSESSMENTS) -> list[Decimal]:
    raw = _sequence(value, name)
    if len(raw) > maximum:
        raise ValueError(f"{name} exceeds {maximum} entries")
    result = [_decimal(item, f"{name}[{index}]", nonnegative=True) for index, item in enumerate(raw)]
    if len(set(result)) != len(result):
        raise ValueError(f"{name} must contain unique exact times")
    return sorted(result)


def _provenance(value: Any, name: str) -> dict[str, Any]:
    item = _mapping(value, name)
    _keys(item, required={"record_kind", "source_description", "source_locator"}, name=name)
    if item["record_kind"] not in ("measured", "synthetic", "derived", "model", "qc_only", "proxy"):
        raise ValueError(f"{name}.record_kind must be measured, synthetic, derived, model, qc_only, or proxy")
    return {
        "record_kind": item["record_kind"],
        "source_description": _text(item["source_description"], f"{name}.source_description", maximum=4000),
        "source_locator": _text(item["source_locator"], f"{name}.source_locator", maximum=4000),
    }


def _direct_flags(item: Mapping[str, Any], name: str) -> dict[str, bool]:
    return {field: _boolean(item[field], f"{name}.{field}") for field in ("direct_empirical", "direct_measurement")}


def _registry(value: Any, name: str, id_field: str, maximum: int) -> list[Mapping[str, Any]]:
    raw = _sequence(value, name)
    if len(raw) > maximum:
        raise ValueError(f"{name} exceeds {maximum} entries")
    items = [_mapping(item, f"{name}[{index}]") for index, item in enumerate(raw)]
    ids = [_text(item.get(id_field), f"{name}[{index}].{id_field}") for index, item in enumerate(items)]
    if len(set(ids)) != len(ids):
        raise ValueError(f"{name} contains duplicate {id_field} values")
    return items


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON object key: {key}")
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise ValueError(f"non-finite JSON number is not allowed: {value}")


def _finite_int(value: str) -> int:
    negative = value.startswith("-")
    digits = value[1:] if negative else value
    if len(digits) > MAX_JSON_INTEGER_DIGITS:
        raise ValueError(f"combination-interaction input JSON integer exceeds {MAX_JSON_INTEGER_DIGITS} digits")
    result = 0
    for start in range(0, len(digits), 9):
        chunk = digits[start:start + 9]
        result = result * 10 ** len(chunk) + int(chunk)
    result = -result if negative else result
    if abs(result) > MAX_NATIVE_NUMBER:
        raise ValueError("combination-interaction input JSON integer exceeds the native bound")
    return result


def _finite_decimal(value: str) -> Decimal:
    if len(value) > MAX_DECIMAL_DIGITS + 32:
        raise ValueError("combination-interaction input JSON decimal exceeds its lexical bound")
    try:
        result = Decimal(value)
    except InvalidOperation as error:
        raise ValueError("combination-interaction input JSON decimal is invalid") from error
    if not result.is_finite():
        raise ValueError(f"non-finite JSON number is not allowed: {value}")
    return _decimal(result, "combination-interaction input JSON decimal")


_JSON_NUMBER = re.compile(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?")


def _bounded_json_string(text: str, position: int, maximum: int, label: str) -> tuple[str, int]:
    """Scan lexical/decoded bounds before scanstring can allocate the full value."""
    decoded = 0
    index = position + 1
    while index < len(text):
        char = text[index]
        if char == '"':
            try:
                decoded_value, end = json.decoder.scanstring(text, position + 1, True)
            except json.JSONDecodeError as error:
                raise ValueError(f"{label} has an invalid JSON string: {error.msg}") from error
            if _contains_surrogate(decoded_value):
                raise ValueError(f"{label} contains an unpaired escaped surrogate")
            return decoded_value, end
        if ord(char) < 0x20:
            raise ValueError(f"{label} contains an unescaped control character")
        if char == "\\":
            if index + 1 >= len(text):
                raise ValueError(f"{label} ends in an incomplete escape")
            escape = text[index + 1]
            if escape == "u":
                if index + 5 >= len(text) or any(character not in "0123456789abcdefABCDEF" for character in text[index + 2:index + 6]):
                    raise ValueError(f"{label} has an invalid Unicode escape")
                index += 6
            else:
                if escape not in '"\\/bfnrt':
                    raise ValueError(f"{label} has an invalid escape")
                index += 2
        else:
            index += 1
        decoded += 1
        if decoded > maximum:
            raise ValueError(f"{label} decoded string exceeds {maximum} characters")
    raise ValueError(f"{label} has an unterminated JSON string")


def _bounded_json_loads(raw: bytes) -> Any:
    """Parse strict JSON iteratively with depth/node/frontier caps during reading."""
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ValueError("combination-interaction empirical input must be UTF-8 JSON") from error
    length = len(text)
    nodes = 0
    stack: list[dict[str, Any]] = []
    document = _missing = object()
    pos = 0

    def whitespace(position: int) -> int:
        while position < length and text[position] in " \t\r\n":
            position += 1
        return position

    def charge() -> None:
        nonlocal nodes
        nodes += 1
        if nodes > MAX_JSON_NODES:
            raise ValueError(f"combination-interaction input JSON exceeds {MAX_JSON_NODES} nodes")

    def scalar(position: int) -> tuple[Any, int]:
        char = text[position]
        for constant in ("-Infinity", "Infinity", "NaN"):
            if text.startswith(constant, position):
                _reject_constant(constant)
        if char == '"':
            return _bounded_json_string(text, position, MAX_JSON_STRING_CHARS, "combination-interaction empirical input value")
        for literal, value in (("null", None), ("true", True), ("false", False)):
            if text.startswith(literal, position):
                return value, position + len(literal)
        match = _JSON_NUMBER.match(text, position)
        if match is None:
            raise ValueError(f"combination-interaction empirical input must be valid strict JSON near character {position}")
        token = match.group(0)
        value = _finite_decimal(token) if any(marker in token for marker in ".eE") else _finite_int(token)
        return value, match.end()

    def attach(value: Any) -> None:
        nonlocal document
        if not stack:
            document = value
            return
        frame = stack[-1]
        if frame["kind"] == "array":
            if len(frame["value"]) >= MAX_JSON_NODES:
                raise ValueError("JSON array frontier exceeds the bounded node budget")
            frame["value"].append(value)
        else:
            if len(frame["value"]) >= MAX_JSON_NODES:
                raise ValueError("JSON object frontier exceeds the bounded node budget")
            frame["value"][frame["key"]] = value
            frame["key"] = None
        frame["state"] = "comma"

    while document is _missing:
        pos = whitespace(pos)
        if pos >= length:
            raise ValueError("combination-interaction empirical input must be valid strict JSON: unexpected end of input")
        if not stack:
            if text[pos] == "[":
                if MAX_JSON_NESTING < 1:
                    raise ValueError(f"combination-interaction input JSON nesting exceeds {MAX_JSON_NESTING}")
                charge()
                pos = whitespace(pos + 1)
                if pos < length and text[pos] == "]":
                    pos += 1
                    attach([])
                else:
                    stack.append({"kind": "array", "state": "value", "value": [], "key": None})
                continue
            if text[pos] == "{":
                if MAX_JSON_NESTING < 1:
                    raise ValueError(f"combination-interaction input JSON nesting exceeds {MAX_JSON_NESTING}")
                charge()
                pos = whitespace(pos + 1)
                if pos < length and text[pos] == "}":
                    pos += 1
                    attach({})
                else:
                    stack.append({"kind": "object", "state": "key", "value": {}, "keys": set(), "key": None})
                continue
            value, pos = scalar(pos)
            charge()
            attach(value)
            continue
        frame = stack[-1]
        state = frame["state"]
        if state in ("key", "key_after_comma"):
            if state == "key" and text[pos] == "}":
                stack.pop()
                pos += 1
                attach(frame["value"])
                continue
            if text[pos] != '"':
                raise ValueError(f"combination-interaction empirical input requires a JSON object key near character {pos}")
            key, pos = _bounded_json_string(text, pos, MAX_JSON_KEY_CHARS, "combination-interaction empirical input object key")
            if key in frame["keys"]:
                raise ValueError(f"duplicate JSON object key: {key}")
            frame["keys"].add(key)
            frame["key"] = key
            pos = whitespace(pos)
            if pos >= length or text[pos] != ":":
                raise ValueError("combination-interaction empirical input object key requires a colon")
            frame["state"] = "value"
            pos += 1
            continue
        if state == "value":
            if text[pos] == "[":
                if len(stack) + 1 > MAX_JSON_NESTING:
                    raise ValueError(f"combination-interaction input JSON nesting exceeds {MAX_JSON_NESTING}")
                charge()
                pos = whitespace(pos + 1)
                if pos < length and text[pos] == "]":
                    pos += 1
                    attach([])
                else:
                    stack.append({"kind": "array", "state": "value", "value": [], "key": None})
                continue
            if text[pos] == "{":
                if len(stack) + 1 > MAX_JSON_NESTING:
                    raise ValueError(f"combination-interaction input JSON nesting exceeds {MAX_JSON_NESTING}")
                charge()
                pos = whitespace(pos + 1)
                if pos < length and text[pos] == "}":
                    pos += 1
                    attach({})
                else:
                    stack.append({"kind": "object", "state": "key", "value": {}, "keys": set(), "key": None})
                continue
            value, pos = scalar(pos)
            charge()
            attach(value)
            continue
        if text[pos] == ",":
            frame["state"] = "key_after_comma" if frame["kind"] == "object" else "value"
            pos += 1
            continue
        expected = "}" if frame["kind"] == "object" else "]"
        if text[pos] != expected:
            raise ValueError(f"combination-interaction empirical input expected comma or {expected} near character {pos}")
        stack.pop()
        pos += 1
        attach(frame["value"])
    pos = whitespace(pos)
    if pos != length:
        raise ValueError(f"combination-interaction empirical input has trailing JSON content near character {pos}")
    return document


def load_combination_interaction_empirical_input(path: str | Path) -> dict[str, Any]:
    """Load bounded strict regular-file UTF-8 JSON with exact decimals/integers."""
    input_path = Path(path)
    descriptor = None
    try:
        descriptor = os.open(input_path, os.O_RDONLY | getattr(os, "O_NONBLOCK", 0))
        if not stat.S_ISREG(os.fstat(descriptor).st_mode):
            raise ValueError("combination-interaction empirical input must be a regular file")
        with os.fdopen(descriptor, "rb") as handle:
            descriptor = None
            chunks = []
            total = 0
            while total <= MAX_INPUT_BYTES:
                chunk = handle.read(min(READ_CHUNK_BYTES, MAX_INPUT_BYTES + 1 - total))
                if not chunk:
                    break
                chunks.append(chunk)
                total += len(chunk)
    except ValueError:
        raise
    except (OSError, RuntimeError) as error:
        raise ValueError(f"cannot read combination-interaction empirical input {path}: {error}") from error
    finally:
        if descriptor is not None:
            os.close(descriptor)
    raw = b"".join(chunks)
    if len(raw) > MAX_INPUT_BYTES:
        raise ValueError(f"combination-interaction empirical input exceeds {MAX_INPUT_BYTES} bytes")
    document = _bounded_json_loads(raw)
    if not isinstance(document, dict):
        raise ValueError("combination-interaction empirical input must be a JSON object")
    return document


def _canonical_number(value: int | float | Decimal) -> str:
    if type(value) is bool:
        raise ValueError("booleans are not JSON numbers in canonical numeric fields")
    number = _decimal(value, "canonical number")
    if number == number.to_integral_value():
        return str(int(number))
    text = format(number, "f")
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


class _CanonicalSizeWriter:
    """Exact canonical byte counter; avoids materializing the report before cap checks."""

    def __init__(self, limit: int) -> None:
        self.limit = limit
        self.size = 0

    def write(self, chunk: bytes) -> None:
        self.size += len(chunk)
        if self.size > self.limit:
            raise ValueError(f"combination-interaction empirical report exceeds {self.limit} serialized bytes plus newline")

    def check_string(self, value: str, *, extra_bytes: int = 0) -> None:
        return None

    def finish(self) -> int:
        return self.size


class _CanonicalWriter:
    def __init__(self, limit: int | None) -> None:
        self.limit = limit
        self.buffer = bytearray()

    def write(self, chunk: bytes) -> None:
        if self.limit is not None and len(self.buffer) + len(chunk) > self.limit:
            remaining = max(0, self.limit - len(self.buffer))
            self.buffer.extend(chunk[:remaining])
            raise ValueError(f"combination-interaction empirical report exceeds {self.limit} serialized bytes")
        self.buffer.extend(chunk)

    def check_string(self, value: str, *, extra_bytes: int = 0) -> None:
        if self.limit is not None and len(value) + 2 + extra_bytes > self.limit - len(self.buffer):
            raise ValueError(f"combination-interaction empirical report exceeds {self.limit} serialized bytes")

    def finish(self) -> bytes:
        return bytes(self.buffer)


def _emit_canonical(value: Any, writer: _CanonicalWriter | _CanonicalSizeWriter) -> None:
    pending = [("value", value, 1)]
    exhausted = object()
    while pending:
        entry = pending.pop()
        action, current, depth = entry[0], entry[1], entry[2]
        if action == "raw":
            writer.write(current)
            continue
        if action in ("mapping_items", "sequence_items"):
            iterator, index = current, entry[3]
            item = next(iterator, exhausted)
            if item is exhausted:
                continue
            pending.append((action, iterator, depth, index + 1))
            if action == "mapping_items":
                key, child = item
                writer.check_string(key, extra_bytes=1 + (1 if index else 0))
                prefix = (b"," if index else b"") + json.dumps(key, ensure_ascii=False).encode("utf-8") + b":"
                pending.append(("value", child, depth + 1))
                pending.append(("raw", prefix, depth))
            else:
                pending.append(("value", item, depth + 1))
                if index:
                    pending.append(("raw", b",", depth))
            continue
        if depth > MAX_JSON_NESTING:
            raise ValueError(f"canonical JSON nesting exceeds {MAX_JSON_NESTING}")
        if current is None:
            writer.write(b"null")
        elif current is True:
            writer.write(b"true")
        elif current is False:
            writer.write(b"false")
        elif type(current) in (int, float, Decimal):
            writer.write(_canonical_number(current).encode("ascii"))
        elif isinstance(current, str):
            writer.check_string(current)
            writer.write(json.dumps(current, ensure_ascii=False, allow_nan=False).encode("utf-8"))
        elif isinstance(current, Mapping):
            if any(not isinstance(key, str) for key in current):
                raise ValueError("canonical JSON object keys must be strings")
            items = iter([(key, current[key]) for key in sorted(current)])
            writer.write(b"{")
            pending.append(("raw", b"}", depth))
            pending.append(("mapping_items", items, depth, 0))
        elif isinstance(current, Sequence) and not isinstance(current, (str, bytes, bytearray)):
            writer.write(b"[")
            pending.append(("raw", b"]", depth))
            pending.append(("sequence_items", iter(current), depth, 0))
        else:
            raise ValueError(f"unsupported canonical JSON value type: {type(current).__name__}")


def _canonical_json(value: Any) -> bytes:
    writer = _CanonicalWriter(None)
    _emit_canonical(value, writer)
    return writer.finish()


def _norm_component(raw: Any, name: str) -> dict[str, Any]:
    item = _mapping(raw, name)
    fields = {
        "component_id", "label", "class_label", "formulation_id", "vehicle_id", "coformulation_id",
        "background_id", "sequence_id", "dose", "dose_unit", "route", "schedule", "provenance", "description",
    }
    _keys(item, required=fields, name=name)
    schedule_raw = _mapping(item["schedule"], f"{name}.schedule")
    _keys(
        schedule_raw,
        required={"first_time", "last_time", "administration_times", "description"},
        name=f"{name}.schedule",
    )
    times = _times(schedule_raw["administration_times"], f"{name}.schedule.administration_times")
    if not times:
        raise ValueError(f"{name}.schedule.administration_times must be nonempty")
    first = _decimal(schedule_raw["first_time"], f"{name}.schedule.first_time", nonnegative=True)
    last = _decimal(schedule_raw["last_time"], f"{name}.schedule.last_time", nonnegative=True)
    if first != times[0] or last != times[-1] or first > last:
        raise ValueError(f"{name}.schedule first_time/last_time must exactly match sorted administration_times")
    return {
        "component_id": _text(item["component_id"], f"{name}.component_id"),
        "label": _text(item["label"], f"{name}.label"),
        "class_label": _text(item["class_label"], f"{name}.class_label"),
        "formulation_id": _text(item["formulation_id"], f"{name}.formulation_id"),
        "vehicle_id": _text(item["vehicle_id"], f"{name}.vehicle_id"),
        "coformulation_id": _text(item["coformulation_id"], f"{name}.coformulation_id"),
        "background_id": _text(item["background_id"], f"{name}.background_id"),
        "sequence_id": _text(item["sequence_id"], f"{name}.sequence_id"),
        "dose": _decimal(item["dose"], f"{name}.dose", positive=True),
        "dose_unit": _text(item["dose_unit"], f"{name}.dose_unit"),
        "route": _text(item["route"], f"{name}.route"),
        "schedule": {
            "first_time": first,
            "last_time": last,
            "administration_times": times,
            "description": _text(schedule_raw["description"], f"{name}.schedule.description", maximum=4000),
        },
        "provenance": _provenance(item["provenance"], f"{name}.provenance"),
        "description": _text(item["description"], f"{name}.description", maximum=4000),
    }


def _norm_regimen(value: Any) -> dict[str, Any]:
    item = _mapping(value, "regimen")
    _keys(item, required={"regimen_id", "components", "overlap", "provenance", "description"}, name="regimen")
    raw_components = _mapping(item["components"], "regimen.components")
    if set(raw_components.keys()) != {"A", "B"}:
        declared = sorted(raw_components.keys())
        raise ValueError(
            "regimen.components must declare exactly two active components A and B; "
            f"three-or-more-component regimens are outside this pairwise wave (declared keys: {declared})"
        )
    components = {key: _norm_component(raw_components[key], f"regimen.components.{key}") for key in ("A", "B")}
    if components["A"]["component_id"] == components["B"]["component_id"]:
        raise ValueError("regimen active components A and B require distinct component_id identities")
    overlap_raw = _mapping(item["overlap"], "regimen.overlap")
    _keys(
        overlap_raw,
        required={"relation", "A_start_time", "A_end_time", "B_start_time", "B_end_time", "description", "provenance"},
        name="regimen.overlap",
    )
    if overlap_raw["relation"] not in OVERLAP_RELATIONS:
        raise ValueError("regimen.overlap.relation is unsupported")
    a_start = _decimal(overlap_raw["A_start_time"], "regimen.overlap.A_start_time", nonnegative=True)
    a_end = _decimal(overlap_raw["A_end_time"], "regimen.overlap.A_end_time", nonnegative=True)
    b_start = _decimal(overlap_raw["B_start_time"], "regimen.overlap.B_start_time", nonnegative=True)
    b_end = _decimal(overlap_raw["B_end_time"], "regimen.overlap.B_end_time", nonnegative=True)
    if (
        a_start != components["A"]["schedule"]["first_time"] or a_end != components["A"]["schedule"]["last_time"]
        or b_start != components["B"]["schedule"]["first_time"] or b_end != components["B"]["schedule"]["last_time"]
    ):
        raise ValueError("regimen.overlap component interval identities must exactly match component schedules")
    relation = overlap_raw["relation"]
    full_equal = a_start == b_start and a_end == b_end
    overlap_positive = max(a_start, b_start) < min(a_end, b_end)
    if relation == "concurrent_full" and not full_equal:
        raise ValueError("regimen.overlap concurrent_full requires identical component intervals")
    if relation == "concurrent_partial" and (not overlap_positive or full_equal):
        raise ValueError("regimen.overlap concurrent_partial requires partial interval overlap")
    if relation == "sequential_A_then_B" and not a_end < b_start:
        raise ValueError("regimen.overlap sequential_A_then_B requires A_end_time < B_start_time")
    if relation == "sequential_B_then_A" and not b_end < a_start:
        raise ValueError("regimen.overlap sequential_B_then_A requires B_end_time < A_start_time")
    if relation == "nonoverlapping_other" and not (a_end < b_start or b_end < a_start):
        raise ValueError("regimen.overlap nonoverlapping_other requires disjoint component intervals")
    return {
        "regimen_id": _text(item["regimen_id"], "regimen.regimen_id"),
        "components": components,
        "overlap": {
            "relation": relation,
            "A_start_time": a_start,
            "A_end_time": a_end,
            "B_start_time": b_start,
            "B_end_time": b_end,
            "description": _text(overlap_raw["description"], "regimen.overlap.description", maximum=4000),
            "provenance": _provenance(overlap_raw["provenance"], "regimen.overlap.provenance"),
        },
        "provenance": _provenance(item["provenance"], "regimen.provenance"),
        "description": _text(item["description"], "regimen.description", maximum=4000),
    }


def _norm_comparator_bindings(value: Any, name: str) -> list[dict[str, Any]]:
    bindings = []
    for index, raw in enumerate(_sequence(value, name)):
        if index >= 32:
            raise ValueError(f"{name} exceeds 32 entries")
        entry_name = f"{name}[{index}]"
        entry = _mapping(raw, entry_name)
        _keys(entry, required={"arm_id", "role", "active_comparator_label", "rationale"}, name=entry_name)
        if entry["role"] not in CONTRAST_COMPARATOR_ROLES:
            raise ValueError(f"{entry_name}.role is unsupported")
        label = _nullable_text(entry["active_comparator_label"], f"{entry_name}.active_comparator_label")
        if (entry["role"] == "active_precipitant") != (label is not None):
            raise ValueError(f"{entry_name} active_precipitant requires a nonempty active_comparator_label and other roles require null")
        bindings.append({
            "arm_id": _text(entry["arm_id"], f"{entry_name}.arm_id"),
            "role": entry["role"],
            "active_comparator_label": label,
            "rationale": _text(entry["rationale"], f"{entry_name}.rationale", maximum=4000),
        })
    bindings.sort(key=lambda entry: (entry["arm_id"], entry["role"]))
    return bindings


def _norm_contrast_support(value: Any) -> dict[str, Any]:
    item = _mapping(value, "contrast_support")
    _keys(
        item,
        required={"stratum_contrasts", "direct_effect_rationale", "alternative_design_rationale", "pk_comparisons"},
        name="contrast_support",
    )
    contrasts = []
    for index, raw in enumerate(_sequence(item["stratum_contrasts"], "contrast_support.stratum_contrasts")):
        if index >= MAX_STRATA:
            raise ValueError(f"contrast_support.stratum_contrasts exceeds {MAX_STRATA} entries")
        name = f"contrast_support.stratum_contrasts[{index}]"
        entry = _mapping(raw, name)
        _keys(entry, required={"ab_arm_id", "comparator_bindings"}, name=name)
        contrasts.append({
            "ab_arm_id": _text(entry["ab_arm_id"], f"{name}.ab_arm_id"),
            "comparator_bindings": _norm_comparator_bindings(entry["comparator_bindings"], f"{name}.comparator_bindings"),
        })
    contrasts.sort(key=lambda entry: entry["ab_arm_id"])
    comparisons = []
    for index, raw in enumerate(_registry(item["pk_comparisons"], "contrast_support.pk_comparisons", "comparison_id", 16)):
        name = f"contrast_support.pk_comparisons[{index}]"
        _keys(
            raw,
            required={
                "comparison_id", "component_key", "monotherapy_arm_id", "combination_arm_id", "moiety",
                "object_or_precipitant", "direction", "matrix", "compartment", "sampling_times", "rationale",
            },
            name=name,
        )
        if raw["component_key"] not in ("A", "B") or raw["moiety"] not in PK_MOIETIES:
            raise ValueError(f"{name} component_key/moiety is unsupported")
        if raw["object_or_precipitant"] not in PK_OBJECT_ROLES or raw["direction"] not in PK_DIRECTIONS:
            raise ValueError(f"{name} object/precipitant/direction is unsupported")
        if raw["matrix"] not in IN_VIVO_MATRICES or raw["compartment"] not in D2_COMPARTMENTS:
            raise ValueError(f"{name} matrix/compartment is unsupported")
        comparisons.append({
            "comparison_id": _text(raw["comparison_id"], f"{name}.comparison_id"),
            "component_key": raw["component_key"],
            "monotherapy_arm_id": _text(raw["monotherapy_arm_id"], f"{name}.monotherapy_arm_id"),
            "combination_arm_id": _text(raw["combination_arm_id"], f"{name}.combination_arm_id"),
            "moiety": raw["moiety"],
            "object_or_precipitant": raw["object_or_precipitant"],
            "direction": raw["direction"],
            "matrix": raw["matrix"],
            "compartment": raw["compartment"],
            "sampling_times": _times(raw["sampling_times"], f"{name}.sampling_times"),
            "rationale": _text(raw["rationale"], f"{name}.rationale", maximum=4000),
        })
    comparisons.sort(key=lambda entry: entry["comparison_id"])
    return {
        "stratum_contrasts": contrasts,
        "direct_effect_rationale": _text(item["direct_effect_rationale"], "contrast_support.direct_effect_rationale", maximum=4000),
        "alternative_design_rationale": _text(
            item["alternative_design_rationale"], "contrast_support.alternative_design_rationale", maximum=4000
        ),
        "pk_comparisons": comparisons,
    }


def _norm_research_scope(value: Any) -> dict[str, Any]:
    item = _mapping(value, "research_scope")
    _keys(
        item,
        required={"description", "domain_applicability", "adverse_outcome_scope", "pathology_scope", "historical_component_rationale", "rationale"},
        name="research_scope",
    )
    domain_raw = _mapping(item["domain_applicability"], "research_scope.domain_applicability")
    if set(domain_raw.keys()) != set(DOMAIN_CODES):
        raise ValueError("research_scope.domain_applicability must declare exactly D1 through D5")
    domain_applicability = {}
    for code in sorted(DOMAIN_CODES):
        name = f"research_scope.domain_applicability.{code}"
        entry = _mapping(domain_raw[code], name)
        _keys(entry, required={"applicable", "rationale", "arm_ids", "stratum_ids"}, name=name)
        domain_applicability[code] = {
            "applicable": _boolean(entry["applicable"], f"{name}.applicable"),
            "rationale": _text(entry["rationale"], f"{name}.rationale", maximum=4000),
            "arm_ids": _ids(entry["arm_ids"], f"{name}.arm_ids", maximum=MAX_ARMS),
            "stratum_ids": _ids(entry["stratum_ids"], f"{name}.stratum_ids", maximum=MAX_STRATA),
        }
    adverse_raw = _mapping(item["adverse_outcome_scope"], "research_scope.adverse_outcome_scope")
    if not set(ADVERSE_CATEGORIES).issubset(adverse_raw) or len(adverse_raw) > 64:
        raise ValueError("research_scope.adverse_outcome_scope requires every fixed core category and at most 64 total categories")
    adverse_scope = {}
    for category in sorted(adverse_raw):
        name = f"research_scope.adverse_outcome_scope.{category}"
        category_name = _text(category, f"{name}.category")
        entry = _mapping(adverse_raw[category], name)
        _keys(entry, required={"applicable", "rationale"}, name=name)
        adverse_scope[category_name] = {
            "applicable": _boolean(entry["applicable"], f"{name}.applicable"),
            "rationale": _text(entry["rationale"], f"{name}.rationale", maximum=4000),
        }
    pathology_raw = _mapping(item["pathology_scope"], "research_scope.pathology_scope")
    _keys(pathology_raw, required={"organ_tissue_ids", "coverage_rationale"}, name="research_scope.pathology_scope")
    return {
        "description": _text(item["description"], "research_scope.description", maximum=4000),
        "domain_applicability": domain_applicability,
        "adverse_outcome_scope": adverse_scope,
        "pathology_scope": {
            "organ_tissue_ids": _ids(pathology_raw["organ_tissue_ids"], "research_scope.pathology_scope.organ_tissue_ids", maximum=128),
            "coverage_rationale": _text(pathology_raw["coverage_rationale"], "research_scope.pathology_scope.coverage_rationale", maximum=4000),
        },
        "historical_component_rationale": _text(
            item["historical_component_rationale"], "research_scope.historical_component_rationale", maximum=4000
        ),
        "rationale": _text(item["rationale"], "research_scope.rationale", maximum=4000),
    }


def _norm_design_reporting(value: Any) -> dict[str, Any]:
    item = _mapping(value, "design_reporting")
    fields = {
        "sample_size_rationale_status", "sample_size_rationale", "allocation_reporting_status",
        "allocation_reporting", "blinding_reporting_status", "blinding_reporting",
        "independent_unit_floor_rationale", "provenance",
    }
    _keys(item, required=fields, name="design_reporting")
    for field in ("sample_size_rationale_status", "allocation_reporting_status", "blinding_reporting_status"):
        if item[field] not in ("declared_complete", "incomplete"):
            raise ValueError(f"design_reporting.{field} must be declared_complete or incomplete")
    return {
        "sample_size_rationale_status": item["sample_size_rationale_status"],
        "sample_size_rationale": _text(item["sample_size_rationale"], "design_reporting.sample_size_rationale", maximum=4000),
        "allocation_reporting_status": item["allocation_reporting_status"],
        "allocation_reporting": _text(item["allocation_reporting"], "design_reporting.allocation_reporting", maximum=4000),
        "blinding_reporting_status": item["blinding_reporting_status"],
        "blinding_reporting": _text(item["blinding_reporting"], "design_reporting.blinding_reporting", maximum=4000),
        "independent_unit_floor_rationale": _text(item["independent_unit_floor_rationale"], "design_reporting.independent_unit_floor_rationale", maximum=4000),
        "provenance": _provenance(item["provenance"], "design_reporting.provenance"),
    }


def _norm_observational_design(value: Any) -> dict[str, Any] | None:
    if value is None:
        return None
    item = _mapping(value, "observational_design")
    fields = {
        "design_type", "new_user_or_incident", "design_rationale", "exposure_window_definition",
        "adherence_assessed", "adherence_method", "cointervention_assessed", "cointervention_method",
        "confounding_control_assessed", "confounding_method", "immortal_time_bias_handled",
        "immortal_time_method", "depletion_of_susceptibles_handled", "depletion_of_susceptibles_method",
        "target_trial_emulation_declared", "target_trial_emulation_method", "self_controlled_rationale",
        "provenance", "description",
    }
    _keys(item, required=fields, name="observational_design")
    if item["design_type"] not in OBSERVATIONAL_DESIGN_TYPES:
        raise ValueError("observational_design.design_type is unsupported")
    return {
        "design_type": item["design_type"],
        "new_user_or_incident": _boolean(item["new_user_or_incident"], "observational_design.new_user_or_incident"),
        "design_rationale": _text(item["design_rationale"], "observational_design.design_rationale", maximum=4000),
        "exposure_window_definition": _text(item["exposure_window_definition"], "observational_design.exposure_window_definition", maximum=4000),
        "adherence_assessed": _boolean(item["adherence_assessed"], "observational_design.adherence_assessed"),
        "adherence_method": _text(item["adherence_method"], "observational_design.adherence_method", maximum=4000),
        "cointervention_assessed": _boolean(item["cointervention_assessed"], "observational_design.cointervention_assessed"),
        "cointervention_method": _text(item["cointervention_method"], "observational_design.cointervention_method", maximum=4000),
        "confounding_control_assessed": _boolean(item["confounding_control_assessed"], "observational_design.confounding_control_assessed"),
        "confounding_method": _text(item["confounding_method"], "observational_design.confounding_method", maximum=4000),
        "immortal_time_bias_handled": _boolean(item["immortal_time_bias_handled"], "observational_design.immortal_time_bias_handled"),
        "immortal_time_method": _text(item["immortal_time_method"], "observational_design.immortal_time_method", maximum=4000),
        "depletion_of_susceptibles_handled": _boolean(
            item["depletion_of_susceptibles_handled"], "observational_design.depletion_of_susceptibles_handled"
        ),
        "depletion_of_susceptibles_method": _text(
            item["depletion_of_susceptibles_method"], "observational_design.depletion_of_susceptibles_method", maximum=4000
        ),
        "target_trial_emulation_declared": _boolean(
            item["target_trial_emulation_declared"], "observational_design.target_trial_emulation_declared"
        ),
        "target_trial_emulation_method": _text(
            item["target_trial_emulation_method"], "observational_design.target_trial_emulation_method", maximum=4000
        ),
        "self_controlled_rationale": _text(item["self_controlled_rationale"], "observational_design.self_controlled_rationale", maximum=4000),
        "provenance": _provenance(item["provenance"], "observational_design.provenance"),
        "description": _text(item["description"], "observational_design.description", maximum=4000),
    }


def _norm_within_unit_design(value: Any) -> dict[str, Any] | None:
    if value is None:
        return None
    item = _mapping(value, "within_unit_design")
    _keys(
        item,
        required={"period_order", "washout_time", "carryover_assessed", "carryover_method", "provenance", "description"},
        name="within_unit_design",
    )
    raw_order = _sequence(item["period_order"], "within_unit_design.period_order")
    if len(raw_order) > 16:
        raise ValueError("within_unit_design.period_order exceeds 16 entries")
    order = [_text(entry, f"within_unit_design.period_order[{index}]") for index, entry in enumerate(raw_order)]
    if not order or len(set(order)) != len(order):
        raise ValueError("within_unit_design.period_order must be nonempty and unique")
    allowed_labels = {"A", "B", "AB", "none", "positive_hazard", "active_comparator"}
    if any(label not in allowed_labels for label in order):
        raise ValueError("within_unit_design.period_order contains an unsupported period label")
    return {
        "period_order": order,
        "washout_time": _decimal(item["washout_time"], "within_unit_design.washout_time", nonnegative=True),
        "carryover_assessed": _boolean(item["carryover_assessed"], "within_unit_design.carryover_assessed"),
        "carryover_method": _text(item["carryover_method"], "within_unit_design.carryover_method", maximum=4000),
        "provenance": _provenance(item["provenance"], "within_unit_design.provenance"),
        "description": _text(item["description"], "within_unit_design.description", maximum=4000),
    }


def _norm_cessation_design(value: Any) -> dict[str, Any] | None:
    if value is None:
        return None
    item = _mapping(value, "cessation_design")
    fields = {
        "cessation_event_id", "administration_cessation_status", "administration_cessation_time",
        "component_administration_cessation", "biological_activity_cessation", "exposure_persistence",
        "edit_persistence", "downstream_persistence", "exposure_state_dependence", "washout_time",
        "treatment_discontinuation_unit_ids", "study_withdrawal_unit_ids", "all_cause_death_unit_ids",
        "post_discontinuation_event_unit_ids", "post_cessation_horizon", "late_onset_horizon",
        "post_cessation_measurement_times", "rechallenge", "provenance", "description",
    }
    _keys(item, required=fields, name="cessation_design")
    if item["administration_cessation_status"] not in ("closed", "not_closed", "unknown"):
        raise ValueError("cessation_design.administration_cessation_status is unsupported")
    if item["exposure_state_dependence"] not in EXPOSURE_STATE_DEPENDENCE:
        raise ValueError("cessation_design.exposure_state_dependence is unsupported")
    persistence_raw = _mapping(item["exposure_persistence"], "cessation_design.exposure_persistence")
    _keys(
        persistence_raw,
        required={"state", "measured", "method", "persistent_agent_ids", "description"},
        name="cessation_design.exposure_persistence",
    )
    if persistence_raw["state"] not in EXPOSURE_PERSISTENCE_STATES:
        raise ValueError("cessation_design.exposure_persistence.state is unsupported")

    component_cessation = {}
    raw_components = _mapping(item["component_administration_cessation"], "cessation_design.component_administration_cessation")
    if set(raw_components) != {"A", "B"}:
        raise ValueError("cessation_design.component_administration_cessation requires exactly A and B")
    for key in ("A", "B"):
        name = f"cessation_design.component_administration_cessation.{key}"
        entry = _mapping(raw_components[key], name)
        _keys(entry, required={"last_administration_time", "cessation_time", "status", "rationale"}, name=name)
        if entry["status"] not in ("closed", "not_closed", "unknown"):
            raise ValueError(f"{name}.status is unsupported")
        component_cessation[key] = {
            "last_administration_time": _decimal(entry["last_administration_time"], f"{name}.last_administration_time", nonnegative=True),
            "cessation_time": _decimal(entry["cessation_time"], f"{name}.cessation_time", nullable=True, nonnegative=True),
            "status": entry["status"],
            "rationale": _text(entry["rationale"], f"{name}.rationale", maximum=4000),
        }

    activity = {}
    raw_activity = _mapping(item["biological_activity_cessation"], "cessation_design.biological_activity_cessation")
    if set(raw_activity) != {"editor", "vector"}:
        raise ValueError("cessation_design.biological_activity_cessation requires exactly editor and vector")
    for key in ("editor", "vector"):
        name = f"cessation_design.biological_activity_cessation.{key}"
        entry = _mapping(raw_activity[key], name)
        _keys(entry, required={"state", "cessation_time", "method"}, name=name)
        if entry["state"] not in ACTIVITY_CESSATION_STATES:
            raise ValueError(f"{name}.state is unsupported")
        activity[key] = {
            "state": entry["state"],
            "cessation_time": _decimal(entry["cessation_time"], f"{name}.cessation_time", nullable=True, nonnegative=True),
            "method": _text(entry["method"], f"{name}.method", maximum=4000),
        }

    def persistence_state(raw: Any, name: str, *, downstream: bool = False) -> dict[str, Any]:
        entry = _mapping(raw, name)
        required = {"measured", "persistent_unit_ids", "method", "rationale"}
        required.update({"clone_state", "lesion_state"} if downstream else {"state"})
        _keys(entry, required=required, name=name)
        states = ("clone_state", "lesion_state") if downstream else ("state",)
        result = {
            "measured": _boolean(entry["measured"], f"{name}.measured"),
            "persistent_unit_ids": _ids(entry["persistent_unit_ids"], f"{name}.persistent_unit_ids", maximum=MAX_UNITS),
            "method": _text(entry["method"], f"{name}.method", maximum=4000),
            "rationale": _text(entry["rationale"], f"{name}.rationale", maximum=4000),
        }
        for field in states:
            if entry[field] not in RECHALLENGE_PERSISTENCE_STATES:
                raise ValueError(f"{name}.{field} is unsupported")
            result[field] = entry[field]
        return result

    rechallenge = None
    if item["rechallenge"] is not None:
        raw_re = _mapping(item["rechallenge"], "cessation_design.rechallenge")
        _keys(
            raw_re,
            required={
                "applicable", "rationale", "rechallenge_time", "horizon", "eligible_unit_ids", "naive_unit_ids",
                "washout_complete", "persistence_aware_validity", "description", "provenance",
            },
            name="cessation_design.rechallenge",
        )
        rechallenge = {
            "applicable": _boolean(raw_re["applicable"], "cessation_design.rechallenge.applicable"),
            "rationale": _text(raw_re["rationale"], "cessation_design.rechallenge.rationale", maximum=4000),
            "rechallenge_time": _decimal(raw_re["rechallenge_time"], "cessation_design.rechallenge.rechallenge_time", nullable=True, nonnegative=True),
            "horizon": _decimal(raw_re["horizon"], "cessation_design.rechallenge.horizon", nullable=True, nonnegative=True),
            "eligible_unit_ids": _ids(raw_re["eligible_unit_ids"], "cessation_design.rechallenge.eligible_unit_ids", maximum=MAX_UNITS),
            "naive_unit_ids": _ids(raw_re["naive_unit_ids"], "cessation_design.rechallenge.naive_unit_ids", maximum=MAX_UNITS),
            "washout_complete": _boolean(raw_re["washout_complete"], "cessation_design.rechallenge.washout_complete"),
            "persistence_aware_validity": _boolean(
                raw_re["persistence_aware_validity"], "cessation_design.rechallenge.persistence_aware_validity"
            ),
            "description": _text(raw_re["description"], "cessation_design.rechallenge.description", maximum=4000),
            "provenance": _provenance(raw_re["provenance"], "cessation_design.rechallenge.provenance"),
        }
    return {
        "cessation_event_id": _text(item["cessation_event_id"], "cessation_design.cessation_event_id"),
        "administration_cessation_status": item["administration_cessation_status"],
        "administration_cessation_time": _decimal(
            item["administration_cessation_time"], "cessation_design.administration_cessation_time", nullable=True, nonnegative=True
        ),
        "component_administration_cessation": component_cessation,
        "biological_activity_cessation": activity,
        "exposure_persistence": {
            "state": persistence_raw["state"],
            "measured": _boolean(persistence_raw["measured"], "cessation_design.exposure_persistence.measured"),
            "method": _text(persistence_raw["method"], "cessation_design.exposure_persistence.method", maximum=4000),
            "persistent_agent_ids": _ids(
                persistence_raw["persistent_agent_ids"], "cessation_design.exposure_persistence.persistent_agent_ids", maximum=256
            ),
            "description": _text(persistence_raw["description"], "cessation_design.exposure_persistence.description", maximum=4000),
        },
        "edit_persistence": persistence_state(item["edit_persistence"], "cessation_design.edit_persistence"),
        "downstream_persistence": persistence_state(
            item["downstream_persistence"], "cessation_design.downstream_persistence", downstream=True
        ),
        "exposure_state_dependence": item["exposure_state_dependence"],
        "treatment_discontinuation_unit_ids": _ids(
            item["treatment_discontinuation_unit_ids"], "cessation_design.treatment_discontinuation_unit_ids", maximum=MAX_UNITS
        ),
        "study_withdrawal_unit_ids": _ids(item["study_withdrawal_unit_ids"], "cessation_design.study_withdrawal_unit_ids", maximum=MAX_UNITS),
        "all_cause_death_unit_ids": _ids(item["all_cause_death_unit_ids"], "cessation_design.all_cause_death_unit_ids", maximum=MAX_UNITS),
        "post_discontinuation_event_unit_ids": _ids(
            item["post_discontinuation_event_unit_ids"], "cessation_design.post_discontinuation_event_unit_ids", maximum=MAX_UNITS
        ),
        "washout_time": _decimal(item["washout_time"], "cessation_design.washout_time", nullable=True, nonnegative=True),
        "post_cessation_horizon": _decimal(item["post_cessation_horizon"], "cessation_design.post_cessation_horizon", nullable=True, nonnegative=True),
        "late_onset_horizon": _decimal(item["late_onset_horizon"], "cessation_design.late_onset_horizon", nullable=True, nonnegative=True),
        "post_cessation_measurement_times": _times(
            item["post_cessation_measurement_times"], "cessation_design.post_cessation_measurement_times"
        ),
        "rechallenge": rechallenge,
        "provenance": _provenance(item["provenance"], "cessation_design.provenance"),
        "description": _text(item["description"], "cessation_design.description", maximum=4000),
    }


def _norm_strata(value: Any) -> list[dict[str, Any]]:
    records = []
    fields = {
        "stratum_id", "cohort_id", "species_id", "model_id", "population_id", "sex", "age_or_stage",
        "comorbidity", "setting", "provenance", "description",
    }
    for index, item in enumerate(_registry(value, "strata", "stratum_id", MAX_STRATA)):
        name = f"strata[{index}]"
        _keys(item, required=fields, name=name)
        records.append({
            "stratum_id": item["stratum_id"],
            "cohort_id": _text(item["cohort_id"], f"{name}.cohort_id"),
            "species_id": _text(item["species_id"], f"{name}.species_id"),
            "model_id": _text(item["model_id"], f"{name}.model_id"),
            "population_id": _text(item["population_id"], f"{name}.population_id"),
            "sex": _text(item["sex"], f"{name}.sex"),
            "age_or_stage": _text(item["age_or_stage"], f"{name}.age_or_stage"),
            "comorbidity": _text(item["comorbidity"], f"{name}.comorbidity"),
            "setting": _text(item["setting"], f"{name}.setting"),
            "provenance": _provenance(item["provenance"], f"{name}.provenance"),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        })
    records.sort(key=lambda entry: entry["stratum_id"])
    return records


def _role_slot_key(role: str, component_key: str | None = None) -> str:
    return role if component_key is None else f"{role}:{component_key}"


def _norm_role_applicability(value: Any, adverse_categories: Sequence[str], name: str) -> dict[str, Any]:
    raw = _mapping(value, name)
    if set(raw) != {"D2", "D3", "D4", "D5"}:
        raise ValueError(f"{name} requires exactly D2, D3, D4, and D5 role maps")
    allowed = {
        "D2": {_role_slot_key("exposure_timeline_and_overlap")}
        | {_role_slot_key(role, key) for role in COMPONENT_SPECIFIC_ROLES for key in ("A", "B")}
        | {"pk_toxicokinetic_measurement", "pd_target_engagement_measurement", "cross_target_measurement"},
        "D3": set(DOMAIN_ROLES[D3]),
        "D4": set(adverse_categories),
        "D5": set(DOMAIN_ROLES[D5]),
    }
    result = {}
    for code in ("D2", "D3", "D4", "D5"):
        role_raw = _mapping(raw[code], f"{name}.{code}")
        if set(role_raw) != allowed[code]:
            raise ValueError(f"{name}.{code} must declare every typed role/component slot exactly")
        result[code] = {}
        for role in sorted(allowed[code]):
            entry_name = f"{name}.{code}.{role}"
            entry = _mapping(role_raw[role], entry_name)
            _keys(entry, required={"applicable", "rationale"}, name=entry_name)
            result[code][role] = {
                "applicable": _boolean(entry["applicable"], f"{entry_name}.applicable"),
                "rationale": _text(entry["rationale"], f"{entry_name}.rationale", maximum=4000),
            }
    return result


def _norm_exposure_identity(value: Any, name: str) -> dict[str, Any]:
    raw = _mapping(value, name)
    _keys(raw, required={"components", "shared_background", "rationale"}, name=name)
    raw_components = _mapping(raw["components"], f"{name}.components")
    if set(raw_components) != {"A", "B"}:
        raise ValueError(f"{name}.components requires exactly A and B")
    components = {}
    for key in ("A", "B"):
        value = raw_components[key]
        component_name = f"{name}.components.{key}"
        if value is None:
            components[key] = None
            continue
        entry = _mapping(value, component_name)
        fields = {
            "dose", "dose_unit", "route", "formulation_id", "vehicle_id", "coformulation_id",
            "background_id", "sequence_id", "administration_times",
        }
        _keys(entry, required=fields, name=component_name)
        components[key] = {
            "dose": _decimal(entry["dose"], f"{component_name}.dose", positive=True),
            "dose_unit": _text(entry["dose_unit"], f"{component_name}.dose_unit"),
            "route": _text(entry["route"], f"{component_name}.route"),
            "formulation_id": _text(entry["formulation_id"], f"{component_name}.formulation_id"),
            "vehicle_id": _text(entry["vehicle_id"], f"{component_name}.vehicle_id"),
            "coformulation_id": _text(entry["coformulation_id"], f"{component_name}.coformulation_id"),
            "background_id": _text(entry["background_id"], f"{component_name}.background_id"),
            "sequence_id": _text(entry["sequence_id"], f"{component_name}.sequence_id"),
            "administration_times": _times(entry["administration_times"], f"{component_name}.administration_times"),
        }
    shared_raw = _mapping(raw["shared_background"], f"{name}.shared_background")
    _keys(
        shared_raw,
        required={"background_id", "vehicle_id", "coformulation_id", "sequence_id", "uniform_for_declared_contrast", "rationale"},
        name=f"{name}.shared_background",
    )
    shared = {
        field: _text(shared_raw[field], f"{name}.shared_background.{field}")
        for field in ("background_id", "vehicle_id", "coformulation_id", "sequence_id")
    }
    shared["uniform_for_declared_contrast"] = _boolean(
        shared_raw["uniform_for_declared_contrast"], f"{name}.shared_background.uniform_for_declared_contrast"
    )
    shared["rationale"] = _text(shared_raw["rationale"], f"{name}.shared_background.rationale", maximum=4000)
    return {
        "components": components,
        "shared_background": shared,
        "rationale": _text(raw["rationale"], f"{name}.rationale", maximum=4000),
    }


def _norm_arms(value: Any, adverse_categories: Sequence[str]) -> list[dict[str, Any]]:
    records = []
    fields = {
        "arm_id", "stratum_id", "cohort_id", "exposure_group", "control_kind", "component_keys",
        "allocation_basis", "randomization_declared", "allocation_blinding_declared", "exposure_identity",
        "role_applicability", "exposure_window", "period_index", "period_start", "period_end", "enrolled_unit_ids",
        "allocated_unit_ids", "exclusions", "analyzed_unit_ids", "evaluated_unit_ids", "necropsied_unit_ids",
        "unknown_analysis_unit_ids", "unknown_evaluation_unit_ids", "provenance", "description",
    }
    for index, item in enumerate(_registry(value, "arms", "arm_id", MAX_ARMS)):
        name = f"arms[{index}]"
        _keys(item, required=fields, name=name)
        if item["exposure_group"] not in EXPOSURE_GROUPS:
            raise ValueError(f"{name}.exposure_group must be A, B, AB, or none")
        if item["control_kind"] is not None and item["control_kind"] not in CONTROL_KINDS:
            raise ValueError(f"{name}.control_kind is unsupported")
        if item["allocation_basis"] not in ALLOCATION_BASES:
            raise ValueError(f"{name}.allocation_basis is unsupported")
        exposure_identity = _norm_exposure_identity(item["exposure_identity"], f"{name}.exposure_identity")
        role_applicability = _norm_role_applicability(item["role_applicability"], adverse_categories, f"{name}.role_applicability")
        window = None
        if item["exposure_window"] is not None:
            raw_window = _mapping(item["exposure_window"], f"{name}.exposure_window")
            window_fields = {
                "start", "end", "definition", "A_initiation_time", "B_initiation_time", "first_component_time",
                "first_coexposure_time", "followup_start", "contrast_anchor_time", "initiation_order", "time_since_first_component_at_start",
                "time_since_coexposure_at_start", "time_since_post_cessation_at_start", "time_varying_exposure_assessed",
                "time_varying_exposure_method", "time_varying_confounding_assessed", "time_varying_confounding_method",
                "exposure_definition_sensitivity_assessed", "exposure_definition_sensitivity_method", "timing_rationale",
            }
            _keys(raw_window, required=window_fields, name=f"{name}.exposure_window")
            start = _decimal(raw_window["start"], f"{name}.exposure_window.start", nonnegative=True)
            end = _decimal(raw_window["end"], f"{name}.exposure_window.end", nullable=True, nonnegative=True)
            if end is not None and end <= start:
                raise ValueError(f"{name}.exposure_window end must be strictly after start")
            if raw_window["initiation_order"] not in INITIATION_ORDERS:
                raise ValueError(f"{name}.exposure_window.initiation_order is unsupported")
            window = {
                "start": start,
                "end": end,
                "definition": _text(raw_window["definition"], f"{name}.exposure_window.definition", maximum=4000),
                "initiation_order": raw_window["initiation_order"],
            }
            for field in (
                "A_initiation_time", "B_initiation_time", "first_component_time", "first_coexposure_time", "followup_start", "contrast_anchor_time",
                "time_since_first_component_at_start", "time_since_coexposure_at_start", "time_since_post_cessation_at_start",
            ):
                window[field] = _decimal(raw_window[field], f"{name}.exposure_window.{field}", nullable=True, nonnegative=True)
            for field in ("time_varying_exposure_assessed", "time_varying_confounding_assessed", "exposure_definition_sensitivity_assessed"):
                window[field] = _boolean(raw_window[field], f"{name}.exposure_window.{field}")
            for field in (
                "time_varying_exposure_method", "time_varying_confounding_method", "exposure_definition_sensitivity_method",
                "timing_rationale",
            ):
                window[field] = _text(raw_window[field], f"{name}.exposure_window.{field}", maximum=4000)
        exclusions_raw = _sequence(item["exclusions"], f"{name}.exclusions")
        if len(exclusions_raw) > MAX_UNITS:
            raise ValueError(f"{name}.exclusions exceeds {MAX_UNITS} entries")
        exclusions = []
        seen_excluded = set()
        for ex_index, raw_ex in enumerate(exclusions_raw):
            ex_name = f"{name}.exclusions[{ex_index}]"
            ex = _mapping(raw_ex, ex_name)
            _keys(ex, required={"unit_id", "reason"}, name=ex_name)
            unit_id = _text(ex["unit_id"], f"{ex_name}.unit_id")
            if unit_id in seen_excluded:
                raise ValueError(f"{name}.exclusions contains duplicate unit_id {unit_id}")
            seen_excluded.add(unit_id)
            exclusions.append({"unit_id": unit_id, "reason": _text(ex["reason"], f"{ex_name}.reason", maximum=4000)})
        period_index = _integer(item["period_index"], f"{name}.period_index", nullable=True)
        records.append({
            "arm_id": item["arm_id"],
            "stratum_id": _text(item["stratum_id"], f"{name}.stratum_id"),
            "cohort_id": _text(item["cohort_id"], f"{name}.cohort_id"),
            "exposure_group": item["exposure_group"],
            "control_kind": item["control_kind"],
            "component_keys": _ids(item["component_keys"], f"{name}.component_keys", maximum=2),
            "allocation_basis": item["allocation_basis"],
            "randomization_declared": _boolean(item["randomization_declared"], f"{name}.randomization_declared"),
            "allocation_blinding_declared": _boolean(item["allocation_blinding_declared"], f"{name}.allocation_blinding_declared"),
            "exposure_identity": exposure_identity,
            "role_applicability": role_applicability,
            "exposure_window": window,
            "period_index": period_index,
            "period_start": _decimal(item["period_start"], f"{name}.period_start", nullable=True, nonnegative=True),
            "period_end": _decimal(item["period_end"], f"{name}.period_end", nullable=True, nonnegative=True),
            "enrolled_unit_ids": _ids(item["enrolled_unit_ids"], f"{name}.enrolled_unit_ids", maximum=MAX_UNITS),
            "allocated_unit_ids": _ids(item["allocated_unit_ids"], f"{name}.allocated_unit_ids", maximum=MAX_UNITS),
            "exclusions": sorted(exclusions, key=lambda entry: entry["unit_id"]),
            "analyzed_unit_ids": _ids(item["analyzed_unit_ids"], f"{name}.analyzed_unit_ids", maximum=MAX_UNITS),
            "evaluated_unit_ids": _ids(item["evaluated_unit_ids"], f"{name}.evaluated_unit_ids", maximum=MAX_UNITS),
            "necropsied_unit_ids": _ids(item["necropsied_unit_ids"], f"{name}.necropsied_unit_ids", maximum=MAX_UNITS),
            "unknown_analysis_unit_ids": _ids(item["unknown_analysis_unit_ids"], f"{name}.unknown_analysis_unit_ids", maximum=MAX_UNITS),
            "unknown_evaluation_unit_ids": _ids(item["unknown_evaluation_unit_ids"], f"{name}.unknown_evaluation_unit_ids", maximum=MAX_UNITS),
            "provenance": _provenance(item["provenance"], f"{name}.provenance"),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        })
    records.sort(key=lambda entry: entry["arm_id"])
    return records


def _norm_assignment_components(value: Any) -> list[dict[str, Any]]:
    records = []
    fields = {"component_id", "component_kind", "clusters_units", "provenance", "description"}
    for index, item in enumerate(_registry(value, "assignment_components", "component_id", MAX_ASSIGNMENT_COMPONENTS)):
        name = f"assignment_components[{index}]"
        _keys(item, required=fields, name=name)
        if item["component_kind"] not in COMPONENT_KINDS:
            raise ValueError(f"{name}.component_kind is unsupported")
        clusters = _boolean(item["clusters_units"], f"{name}.clusters_units")
        if item["component_kind"] in CLUSTERING_COMPONENT_KINDS and not clusters:
            raise ValueError(f"{name}.clusters_units must be true for {item['component_kind']}")
        if item["component_kind"] in NON_CLUSTERING_COMPONENT_KINDS and clusters:
            raise ValueError(f"{name}.clusters_units must be false for {item['component_kind']}")
        if item["component_kind"] in {"other", "cohort"} and not clusters:
            raise ValueError(f"{name}.clusters_units must fail closed as true for unknown/shared kind {item['component_kind']}")
        records.append({
            "component_id": item["component_id"],
            "component_kind": item["component_kind"],
            "clusters_units": clusters,
            "provenance": _provenance(item["provenance"], f"{name}.provenance"),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        })
    records.sort(key=lambda entry: entry["component_id"])
    return records


def _norm_units(value: Any) -> list[dict[str, Any]]:
    records = []
    fields = {
        "unit_id", "stratum_id", "cohort_id", "time_origin_id", "assignment_component_ids",
        "terminal_disposition", "terminal_time", "necropsied", "provenance", "description",
    }
    for index, item in enumerate(_registry(value, "units", "unit_id", MAX_UNITS)):
        name = f"units[{index}]"
        _keys(item, required=fields, name=name)
        if item["terminal_disposition"] not in TERMINAL_DISPOSITIONS:
            raise ValueError(f"{name}.terminal_disposition is unsupported")
        necropsied = item["necropsied"]
        if necropsied is not None:
            necropsied = _boolean(necropsied, f"{name}.necropsied")
        records.append({
            "unit_id": item["unit_id"],
            "stratum_id": _text(item["stratum_id"], f"{name}.stratum_id"),
            "cohort_id": _text(item["cohort_id"], f"{name}.cohort_id"),
            "time_origin_id": _text(item["time_origin_id"], f"{name}.time_origin_id"),
            "assignment_component_ids": _ids(
                item["assignment_component_ids"], f"{name}.assignment_component_ids", maximum=MAX_ASSIGNMENT_COMPONENTS
            ),
            "terminal_disposition": item["terminal_disposition"],
            "terminal_time": _decimal(item["terminal_time"], f"{name}.terminal_time", nullable=True, nonnegative=True),
            "necropsied": necropsied,
            "provenance": _provenance(item["provenance"], f"{name}.provenance"),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        })
    records.sort(key=lambda entry: entry["unit_id"])
    return records


def _norm_requirements(value: Any, adverse_categories: Sequence[str]) -> list[dict[str, Any]]:
    records = []
    fields = {
        "requirement_id", "domain", "role", "component_key", "arm_id", "stratum_id", "cohort_id",
        "assay_id", "native_unit", "schedule", "provenance", "description",
    }
    for index, item in enumerate(_registry(value, "requirements", "requirement_id", MAX_REQUIREMENTS)):
        name = f"requirements[{index}]"
        _keys(item, required=fields, name=name)
        if item["domain"] not in EMPIRICAL_DOMAINS:
            raise ValueError(f"{name}.domain is unsupported")
        if item["role"] not in ALL_ROLES[item["domain"]] and not (item["domain"] == D4 and item["role"] in set(adverse_categories)):
            raise ValueError(f"{name}.role is not a typed role for {item['domain']}")
        component_key = item["component_key"]
        if component_key is not None and component_key not in ("A", "B"):
            raise ValueError(f"{name}.component_key must be null, A, or B")
        raw_schedule = _sequence(item["schedule"], f"{name}.schedule")
        if not raw_schedule or len(raw_schedule) > MAX_SCHEDULE_ASSESSMENTS:
            raise ValueError(f"{name}.schedule must contain 1..{MAX_SCHEDULE_ASSESSMENTS} entries")
        schedule = []
        seen_times = set()
        for s_index, entry_raw in enumerate(raw_schedule):
            s_name = f"{name}.schedule[{s_index}]"
            entry = _mapping(entry_raw, s_name)
            _keys(entry, required={"time", "phase"}, name=s_name)
            time = _decimal(entry["time"], f"{s_name}.time", nonnegative=True)
            if time in seen_times:
                raise ValueError(f"{name}.schedule has duplicate exact time {time}")
            seen_times.add(time)
            if entry["phase"] not in PHASES:
                raise ValueError(f"{s_name}.phase is unsupported")
            schedule.append({"time": time, "phase": entry["phase"]})
        schedule.sort(key=lambda entry: entry["time"])
        records.append({
            "requirement_id": item["requirement_id"],
            "domain": item["domain"],
            "role": item["role"],
            "component_key": component_key,
            "arm_id": _text(item["arm_id"], f"{name}.arm_id"),
            "stratum_id": _text(item["stratum_id"], f"{name}.stratum_id"),
            "cohort_id": _text(item["cohort_id"], f"{name}.cohort_id"),
            "assay_id": _text(item["assay_id"], f"{name}.assay_id"),
            "native_unit": _text(item["native_unit"], f"{name}.native_unit", maximum=200),
            "schedule": schedule,
            "provenance": _provenance(item["provenance"], f"{name}.provenance"),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        })
    records.sort(key=lambda entry: entry["requirement_id"])
    return records


def _norm_assays(value: Any) -> list[dict[str, Any]]:
    records = []
    fields = {
        "assay_id", "endpoint_kind", "measurement_class", "system_context", "matrix", "compartment",
        "detectable_kinds", "measured_moieties", "resolution", "covered_organ_tissue_ids", "method", "unit", "quantitative",
        "lod", "loq", "sensitivity_declared", "qualified", "blinded", "multi_organ", "qc_profile",
        "provenance", "direct_empirical", "direct_measurement", "description",
    }
    for index, item in enumerate(_registry(value, "assays", "assay_id", MAX_ASSAYS)):
        name = f"assays[{index}]"
        _keys(item, required=fields, name=name)
        if item["endpoint_kind"] not in ENDPOINT_KINDS:
            raise ValueError(f"{name}.endpoint_kind is unsupported")
        if item["measurement_class"] not in MEASUREMENT_CLASSES:
            raise ValueError(f"{name}.measurement_class is unsupported")
        if item["system_context"] not in SYSTEM_CONTEXTS:
            raise ValueError(f"{name}.system_context is unsupported")
        if item["matrix"] not in MATRICES:
            raise ValueError(f"{name}.matrix is unsupported")
        if item["qc_profile"] not in QC_PROFILE_COMPONENTS:
            raise ValueError(f"{name}.qc_profile is unsupported")
        lod = _decimal(item["lod"], f"{name}.lod", nullable=True, positive=True)
        loq = _decimal(item["loq"], f"{name}.loq", nullable=True, positive=True)
        if lod is not None and loq is not None and loq < lod:
            raise ValueError(f"{name}.loq must not be below lod")
        if item["compartment"] not in D2_COMPARTMENTS:
            raise ValueError(f"{name}.compartment is unsupported")
        detectable = _ids(item["detectable_kinds"], f"{name}.detectable_kinds", maximum=16)
        if not detectable or any(kind not in ASSAY_DETECTABLE_KINDS for kind in detectable):
            raise ValueError(f"{name}.detectable_kinds must be nonempty typed detectable kinds")
        moieties = _ids(item["measured_moieties"], f"{name}.measured_moieties", maximum=4)
        if not moieties or any(moiety not in PK_MOIETIES | {"not_applicable"} for moiety in moieties) or ("not_applicable" in moieties and len(moieties) != 1):
            raise ValueError(f"{name}.measured_moieties must be typed parent/active_moiety/metabolite or sole not_applicable")
        records.append({
            "assay_id": item["assay_id"],
            "endpoint_kind": item["endpoint_kind"],
            "measurement_class": item["measurement_class"],
            "system_context": item["system_context"],
            "matrix": item["matrix"],
            "compartment": item["compartment"],
            "detectable_kinds": detectable,
            "measured_moieties": moieties,
            "resolution": _text(item["resolution"], f"{name}.resolution", maximum=4000),
            "covered_organ_tissue_ids": _ids(
                item["covered_organ_tissue_ids"], f"{name}.covered_organ_tissue_ids", maximum=128
            ),
            "method": _text(item["method"], f"{name}.method", maximum=4000),
            "unit": _text(item["unit"], f"{name}.unit"),
            "quantitative": _boolean(item["quantitative"], f"{name}.quantitative"),
            "lod": lod,
            "loq": loq,
            "sensitivity_declared": _boolean(item["sensitivity_declared"], f"{name}.sensitivity_declared"),
            "qualified": _boolean(item["qualified"], f"{name}.qualified"),
            "blinded": _boolean(item["blinded"], f"{name}.blinded"),
            "multi_organ": _boolean(item["multi_organ"], f"{name}.multi_organ"),
            "qc_profile": item["qc_profile"],
            "provenance": _provenance(item["provenance"], f"{name}.provenance"),
            **_direct_flags(item, name),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        })
    records.sort(key=lambda entry: entry["assay_id"])
    return records


def _norm_qc(value: Any) -> list[dict[str, Any]]:
    records = []
    fields = {
        "qc_id", "requirement_id", "assay_id", "arm_id", "stratum_id", "cohort_id", "component",
        "status", "provenance", "direct_empirical", "direct_measurement", "description",
    }
    seen = set()
    for index, item in enumerate(_registry(value, "qc_records", "qc_id", MAX_QC_RECORDS)):
        name = f"qc_records[{index}]"
        _keys(item, required=fields, name=name)
        if item["component"] not in QC_COMPONENTS:
            raise ValueError(f"{name}.component is unsupported")
        if item["status"] not in ("passed", "failed", "not_assessed", "unevaluable"):
            raise ValueError(f"{name}.status is unsupported")
        identity = (item["requirement_id"], item["component"])
        if identity in seen:
            raise ValueError(f"{name} duplicates requirement/component QC")
        seen.add(identity)
        records.append({
            "qc_id": item["qc_id"],
            "requirement_id": _text(item["requirement_id"], f"{name}.requirement_id"),
            "assay_id": _text(item["assay_id"], f"{name}.assay_id"),
            "arm_id": _text(item["arm_id"], f"{name}.arm_id"),
            "stratum_id": _text(item["stratum_id"], f"{name}.stratum_id"),
            "cohort_id": _text(item["cohort_id"], f"{name}.cohort_id"),
            "component": item["component"],
            "status": item["status"],
            "provenance": _provenance(item["provenance"], f"{name}.provenance"),
            **_direct_flags(item, name),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        })
    records.sort(key=lambda entry: entry["qc_id"])
    return records


def _norm_observations(value: Any) -> list[dict[str, Any]]:
    records = []
    per_unit: dict[str, int] = {}
    fields = {
        "observation_id", "domain", "requirement_id", "assay_id", "arm_id", "stratum_id", "cohort_id",
        "unit_id", "time_origin_id", "scheduled_time", "actual_time", "phase", "status", "status_reason",
        "detection_status", "native_value", "native_text", "native_unit", "lod", "loq", "event_count",
        "latency_time", "metastasis_present", "cause_attribution", "evidence_layer", "disease_temporality", "evaluation_context",
        "rechallenge_evidence_role", "pathology_confirmation_status", "organism_incidence_status", "baseline_prevalence_status", "organ_tissue_ids",
        "technical_artifact_kind", "technical_artifact_count", "provenance", "direct_empirical", "direct_measurement", "description",
    }
    for index, item in enumerate(_registry(value, "observations", "observation_id", MAX_OBSERVATIONS)):
        name = f"observations[{index}]"
        _keys(item, required=fields, name=name)
        if item["domain"] not in EMPIRICAL_DOMAINS or item["domain"] == D4:
            raise ValueError(f"{name}.domain must be D1, D2, D3, or D5 observation scope")
        if item["status"] not in OBSERVATION_STATUSES or item["detection_status"] not in DETECTION_STATUSES:
            raise ValueError(f"{name} has an unsupported status/detection_status")
        if item["phase"] not in PHASES:
            raise ValueError(f"{name}.phase is unsupported")
        if item["technical_artifact_kind"] not in TECHNICAL_ARTIFACT_KINDS:
            raise ValueError(f"{name}.technical_artifact_kind is unsupported")
        for field, allowed in (
            ("evidence_layer", D3_EVIDENCE_LAYERS), ("disease_temporality", D3_DISEASE_TEMPORALITIES),
            ("evaluation_context", PATHOLOGY_EVALUATION_CONTEXTS), ("rechallenge_evidence_role", RECHALLENGE_EVIDENCE_ROLES),
            ("pathology_confirmation_status", PATHOLOGY_CONFIRMATION_STATUSES),
            ("organism_incidence_status", ORGANISM_INCIDENCE_STATUSES),
            ("baseline_prevalence_status", BASELINE_PREVALENCE_STATUSES),
        ):
            if item[field] not in allowed:
                raise ValueError(f"{name}.{field} is unsupported")
        unit_id = _text(item["unit_id"], f"{name}.unit_id")
        per_unit[unit_id] = per_unit.get(unit_id, 0) + 1
        if per_unit[unit_id] > MAX_OBSERVATIONS_PER_UNIT:
            raise ValueError(f"observations for unit {unit_id} exceed {MAX_OBSERVATIONS_PER_UNIT}")
        metastasis = item["metastasis_present"]
        if metastasis is not None:
            metastasis = _boolean(metastasis, f"{name}.metastasis_present")
        records.append({
            "observation_id": item["observation_id"],
            "domain": item["domain"],
            "requirement_id": _text(item["requirement_id"], f"{name}.requirement_id"),
            "assay_id": _text(item["assay_id"], f"{name}.assay_id"),
            "arm_id": _text(item["arm_id"], f"{name}.arm_id"),
            "stratum_id": _text(item["stratum_id"], f"{name}.stratum_id"),
            "cohort_id": _text(item["cohort_id"], f"{name}.cohort_id"),
            "unit_id": unit_id,
            "time_origin_id": _text(item["time_origin_id"], f"{name}.time_origin_id"),
            "scheduled_time": _decimal(item["scheduled_time"], f"{name}.scheduled_time", nonnegative=True),
            "actual_time": _decimal(item["actual_time"], f"{name}.actual_time", nonnegative=True),
            "phase": item["phase"],
            "status": item["status"],
            "status_reason": _nullable_text(item["status_reason"], f"{name}.status_reason", maximum=4000),
            "detection_status": item["detection_status"],
            "native_value": _decimal(item["native_value"], f"{name}.native_value", nullable=True, nonnegative=True),
            "native_text": _nullable_text(item["native_text"], f"{name}.native_text", maximum=4000),
            "native_unit": _text(item["native_unit"], f"{name}.native_unit", maximum=200),
            "lod": _decimal(item["lod"], f"{name}.lod", nullable=True, positive=True),
            "loq": _decimal(item["loq"], f"{name}.loq", nullable=True, positive=True),
            "event_count": _integer(item["event_count"], f"{name}.event_count", nullable=True),
            "latency_time": _decimal(item["latency_time"], f"{name}.latency_time", nullable=True, nonnegative=True),
            "metastasis_present": metastasis,
            "cause_attribution": _nullable_text(item["cause_attribution"], f"{name}.cause_attribution", maximum=4000),
            "evidence_layer": item["evidence_layer"],
            "disease_temporality": item["disease_temporality"],
            "evaluation_context": item["evaluation_context"],
            "rechallenge_evidence_role": item["rechallenge_evidence_role"],
            "pathology_confirmation_status": item["pathology_confirmation_status"],
            "organism_incidence_status": item["organism_incidence_status"],
            "baseline_prevalence_status": item["baseline_prevalence_status"],
            "organ_tissue_ids": _ids(item["organ_tissue_ids"], f"{name}.organ_tissue_ids", maximum=128),
            "technical_artifact_kind": item["technical_artifact_kind"],
            "technical_artifact_count": _integer(item["technical_artifact_count"], f"{name}.technical_artifact_count"),
            "provenance": _provenance(item["provenance"], f"{name}.provenance"),
            **_direct_flags(item, name),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        })
    records.sort(key=lambda entry: entry["observation_id"])
    return records


def _norm_adverse_records(value: Any, adverse_categories: Sequence[str]) -> list[dict[str, Any]]:
    records = []
    fields = {
        "adverse_id", "domain", "requirement_id", "assay_id", "arm_id", "stratum_id", "cohort_id",
        "unit_id", "time_origin_id", "scheduled_time", "actual_time", "phase", "status", "status_reason",
        "category", "occurrence_kind", "endpoint_role", "harm_outcome", "severity", "onset_time", "duration",
        "outcome_status", "attribution", "seriousness", "expectedness", "at_risk_unit_ids", "exposed_unit_ids",
        "event_unit_ids", "person_time", "exposure_time", "followup_time", "ascertainment_window",
        "treatment_discontinued", "study_withdrawn", "post_discontinuation_event", "all_cause_mortality",
        "adverse_event_related_death", "terminology", "direct_clinical_event", "direct_function_measured",
        "surrogate_only", "risk_context", "blinded_adjudicated", "qualified_adjudicator", "itt_included", "native_text",
        "technical_artifact_kind", "technical_artifact_count", "provenance", "direct_empirical",
        "direct_measurement", "description",
    }
    for index, item in enumerate(_registry(value, "adverse_records", "adverse_id", MAX_ADVERSE_RECORDS)):
        name = f"adverse_records[{index}]"
        _keys(item, required=fields, name=name)
        if item["domain"] != D4 or item["category"] not in set(adverse_categories):
            raise ValueError(f"{name} must bind D4 and a declared adverse category")
        if item["occurrence_kind"] not in ADVERSE_OCCURRENCE_KINDS or item["endpoint_role"] not in ADVERSE_ENDPOINT_ROLES:
            raise ValueError(f"{name}.occurrence_kind/endpoint_role is unsupported")
        if item["seriousness"] not in SERIOUSNESS_STATUSES or item["expectedness"] not in EXPECTEDNESS_STATUSES:
            raise ValueError(f"{name}.seriousness/expectedness is unsupported")
        if item["ascertainment_window"] not in ASCERTAINMENT_WINDOWS or item["risk_context"] not in RISK_CONTEXTS:
            raise ValueError(f"{name}.ascertainment_window/risk_context is unsupported")
        terminology_raw = _mapping(item["terminology"], f"{name}.terminology")
        _keys(
            terminology_raw, required={"system", "version", "query_scope", "smq_hit", "smq_confirmed_event"},
            name=f"{name}.terminology",
        )
        terminology = {
            "system": _text(terminology_raw["system"], f"{name}.terminology.system"),
            "version": _text(terminology_raw["version"], f"{name}.terminology.version"),
            "query_scope": _text(terminology_raw["query_scope"], f"{name}.terminology.query_scope", maximum=4000),
            "smq_hit": _boolean(terminology_raw["smq_hit"], f"{name}.terminology.smq_hit"),
            "smq_confirmed_event": _boolean(terminology_raw["smq_confirmed_event"], f"{name}.terminology.smq_confirmed_event"),
        }
        if item["status"] not in OBSERVATION_STATUSES:
            raise ValueError(f"{name}.status is unsupported")
        if item["harm_outcome"] not in HARM_OUTCOMES:
            raise ValueError(f"{name}.harm_outcome is unsupported")
        if item["phase"] not in PHASES:
            raise ValueError(f"{name}.phase is unsupported")
        severity = item["severity"]
        if severity is not None and severity != "none" and severity not in EVENT_SEVERITIES:
            raise ValueError(f"{name}.severity is unsupported")
        if item["outcome_status"] not in ADVERSE_OUTCOME_STATUSES:
            raise ValueError(f"{name}.outcome_status is unsupported")
        if item["attribution"] not in ATTRIBUTIONS:
            raise ValueError(f"{name}.attribution is unsupported")
        if item["technical_artifact_kind"] not in TECHNICAL_ARTIFACT_KINDS:
            raise ValueError(f"{name}.technical_artifact_kind is unsupported")
        records.append({
            "adverse_id": item["adverse_id"],
            "domain": D4,
            "requirement_id": _text(item["requirement_id"], f"{name}.requirement_id"),
            "assay_id": _text(item["assay_id"], f"{name}.assay_id"),
            "arm_id": _text(item["arm_id"], f"{name}.arm_id"),
            "stratum_id": _text(item["stratum_id"], f"{name}.stratum_id"),
            "cohort_id": _text(item["cohort_id"], f"{name}.cohort_id"),
            "unit_id": _text(item["unit_id"], f"{name}.unit_id"),
            "time_origin_id": _text(item["time_origin_id"], f"{name}.time_origin_id"),
            "scheduled_time": _decimal(item["scheduled_time"], f"{name}.scheduled_time", nonnegative=True),
            "actual_time": _decimal(item["actual_time"], f"{name}.actual_time", nonnegative=True),
            "phase": item["phase"],
            "status": item["status"],
            "status_reason": _nullable_text(item["status_reason"], f"{name}.status_reason", maximum=4000),
            "category": item["category"],
            "occurrence_kind": item["occurrence_kind"],
            "endpoint_role": item["endpoint_role"],
            "harm_outcome": item["harm_outcome"],
            "severity": severity,
            "onset_time": _decimal(item["onset_time"], f"{name}.onset_time", nullable=True, nonnegative=True),
            "duration": _decimal(item["duration"], f"{name}.duration", nullable=True, nonnegative=True),
            "outcome_status": item["outcome_status"],
            "attribution": item["attribution"],
            "seriousness": item["seriousness"],
            "expectedness": item["expectedness"],
            "at_risk_unit_ids": _ids(item["at_risk_unit_ids"], f"{name}.at_risk_unit_ids", maximum=MAX_UNITS),
            "exposed_unit_ids": _ids(item["exposed_unit_ids"], f"{name}.exposed_unit_ids", maximum=MAX_UNITS),
            "event_unit_ids": _ids(item["event_unit_ids"], f"{name}.event_unit_ids", maximum=MAX_UNITS),
            "person_time": _decimal(item["person_time"], f"{name}.person_time", nonnegative=True),
            "exposure_time": _decimal(item["exposure_time"], f"{name}.exposure_time", nonnegative=True),
            "followup_time": _decimal(item["followup_time"], f"{name}.followup_time", nonnegative=True),
            "ascertainment_window": item["ascertainment_window"],
            "treatment_discontinued": _boolean(item["treatment_discontinued"], f"{name}.treatment_discontinued"),
            "study_withdrawn": _boolean(item["study_withdrawn"], f"{name}.study_withdrawn"),
            "post_discontinuation_event": _boolean(item["post_discontinuation_event"], f"{name}.post_discontinuation_event"),
            "all_cause_mortality": _boolean(item["all_cause_mortality"], f"{name}.all_cause_mortality"),
            "adverse_event_related_death": _boolean(item["adverse_event_related_death"], f"{name}.adverse_event_related_death"),
            "terminology": terminology,
            "direct_clinical_event": _boolean(item["direct_clinical_event"], f"{name}.direct_clinical_event"),
            "direct_function_measured": _boolean(item["direct_function_measured"], f"{name}.direct_function_measured"),
            "surrogate_only": _boolean(item["surrogate_only"], f"{name}.surrogate_only"),
            "risk_context": item["risk_context"],
            "blinded_adjudicated": _boolean(item["blinded_adjudicated"], f"{name}.blinded_adjudicated"),
            "qualified_adjudicator": _boolean(item["qualified_adjudicator"], f"{name}.qualified_adjudicator"),
            "itt_included": _boolean(item["itt_included"], f"{name}.itt_included"),
            "native_text": _nullable_text(item["native_text"], f"{name}.native_text", maximum=4000),
            "technical_artifact_kind": item["technical_artifact_kind"],
            "technical_artifact_count": _integer(item["technical_artifact_count"], f"{name}.technical_artifact_count"),
            "provenance": _provenance(item["provenance"], f"{name}.provenance"),
            **_direct_flags(item, name),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        })
    records.sort(key=lambda entry: entry["adverse_id"])
    return records


def _norm_evidence_ledger(value: Any) -> dict[str, Any]:
    raw = _mapping(value, "evidence_ledger")
    _keys(raw, required=set(DOMAIN_LEDGER_KEYS.values()), name="evidence_ledger")
    fields = {
        "status", "provenance", "requirements_prespecified", "arm_ids", "stratum_ids",
        "required_requirement_ids", "limitations",
    }
    result = {}
    for domain, key in DOMAIN_LEDGER_KEYS.items():
        name = f"evidence_ledger.{key}"
        item = _mapping(raw[key], name)
        _keys(item, required=fields, name=name)
        if item["status"] not in ("not_assessed", "insufficient", "sufficient_for_research_evidence"):
            raise ValueError(f"{name}.status is unsupported")
        result[key] = {
            "status": item["status"],
            "provenance": _provenance(item["provenance"], f"{name}.provenance"),
            "requirements_prespecified": _boolean(item["requirements_prespecified"], f"{name}.requirements_prespecified"),
            "arm_ids": _ids(item["arm_ids"], f"{name}.arm_ids", maximum=MAX_ARMS),
            "stratum_ids": _ids(item["stratum_ids"], f"{name}.stratum_ids", maximum=MAX_STRATA),
            "required_requirement_ids": _ids(
                item["required_requirement_ids"], f"{name}.required_requirement_ids", maximum=MAX_REQUIREMENTS
            ),
            "limitations": _text(item["limitations"], f"{name}.limitations", maximum=4000),
        }
    return result


def _arm_role(arm: Mapping[str, Any]) -> str:
    group = arm["exposure_group"]
    if group == "A":
        return "single_A"
    if group == "B":
        return "single_B"
    if group == "AB":
        return "combination_AB"
    kind = arm["control_kind"]
    if kind in NEGATIVE_CONTROL_KINDS:
        return "negative_control"
    if kind == "unexposed_reference":
        return "unexposed_reference"
    if kind == "positive_hazard":
        return "positive_hazard_control"
    if kind == "active_comparator":
        return "active_comparator"
    return "unknown_control"


def _arm_period_label(arm: Mapping[str, Any]) -> str:
    if arm["exposure_group"] in ("A", "B", "AB"):
        return arm["exposure_group"]
    if arm["control_kind"] == "positive_hazard":
        return "positive_hazard"
    if arm["control_kind"] == "active_comparator":
        return "active_comparator"
    return "none"


def _required_keys_for_arm(domain: str, arm: Mapping[str, Any]) -> list[tuple[str, str | None]]:
    if domain == D1:
        return [(role, None) for role in DOMAIN_ROLES[D1]]
    code = next(code for code, value in DOMAIN_CODES.items() if value == domain)
    candidates: list[tuple[str, str | None]]
    if domain == D2:
        candidates = [("exposure_timeline_and_overlap", None)]
        candidates.extend((role, key) for role in COMPONENT_SPECIFIC_ROLES for key in ("A", "B"))
        candidates.extend((role, None) for role in (
            "pk_toxicokinetic_measurement", "pd_target_engagement_measurement", "cross_target_measurement",
        ))
    else:
        candidates = [(role, None) for role in DOMAIN_ROLES[domain]] if domain != D4 else [
            (role, None) for role in arm["role_applicability"]["D4"]
        ]
    applicable = arm["role_applicability"][code]
    return sorted(
        [(role, key) for role, key in candidates if applicable[_role_slot_key(role, key)]["applicable"]],
        key=lambda item: (item[0], item[1] or ""),
    )


def _validate_global_ids(registries: Mapping[str, Any]) -> None:
    id_fields = {
        "strata": "stratum_id", "arms": "arm_id", "assignment_components": "component_id",
        "units": "unit_id", "requirements": "requirement_id", "assays": "assay_id",
        "qc_records": "qc_id", "observations": "observation_id", "adverse_records": "adverse_id",
    }
    seen: dict[str, str] = {}
    for registry, id_field in id_fields.items():
        for item in registries[registry]:
            identifier = item[id_field]
            if identifier in seen:
                raise ValueError(f"globally duplicate record ID {identifier} across {seen[identifier]} and {registry}")
            seen[identifier] = registry
    for component_key in ("A", "B"):
        identifier = registries["regimen"]["components"][component_key]["component_id"]
        if identifier in seen:
            raise ValueError(f"globally duplicate record ID {identifier} across regimen component and {seen[identifier]}")
        seen[identifier] = "regimen_component"
    for comparison in registries["contrast_support"]["pk_comparisons"]:
        identifier = comparison["comparison_id"]
        if identifier in seen:
            raise ValueError(f"globally duplicate record ID {identifier} across {seen[identifier]} and pk_comparisons")
        seen[identifier] = "pk_comparisons"


def _validate_design_identity(document: Mapping[str, Any], registries: Mapping[str, Any], budget: _WorkBudget) -> None:
    validation_work = 3 * sum(
        len(registries[name]) for name in (
            "strata", "arms", "assignment_components", "units", "requirements", "assays", "qc_records", "observations", "adverse_records",
        )
    )
    budget.charge_index(validation_work)
    units = {item["unit_id"]: item for item in registries["units"]}
    arms_by_id = {item["arm_id"]: item for item in registries["arms"]}
    assays_by_id = {item["assay_id"]: item for item in registries["assays"]}
    requirements_by_id = {item["requirement_id"]: item for item in registries["requirements"]}
    model_class = document["model_class"]
    design_class = document["design_class"]
    if model_class not in MODEL_CLASSES or design_class not in DESIGN_CLASSES:
        raise ValueError("model_class/design_class must be declared model and design identities")
    if design_class not in MODEL_DESIGN_CLASSES[model_class]:
        raise ValueError(f"model_class {model_class} and design_class {design_class} are inconsistent")
    unit_kind = document["unit_kind"]
    if unit_kind not in UNIT_KINDS:
        raise ValueError("unit_kind is unsupported")
    if model_class == "animal" and unit_kind != "organism":
        raise ValueError("animal native scope requires unit_kind=organism")
    if model_class == "human" and unit_kind != "participant":
        raise ValueError("human native scope requires unit_kind=participant")
    if document["design_structure"] not in DESIGN_STRUCTURES:
        raise ValueError("design_structure is unsupported")
    if design_class == "human_observational":
        if registries["observational_design"] is None:
            raise ValueError("human observational design requires an explicit observational_design declaration")
    elif registries["observational_design"] is not None:
        raise ValueError("observational_design belongs only to human_observational scope")
    if registries["within_unit_design"] is not None and document["design_structure"] != "within_unit_crossover":
        raise ValueError("within_unit_design requires design_structure=within_unit_crossover")
    strata = {item["stratum_id"]: item for item in registries["strata"]}
    for stratum in registries["strata"]:
        if stratum["species_id"] != document["species_id"] or stratum["model_id"] != document["model_id"] or stratum["population_id"] != document["population_id"]:
            raise ValueError(f"stratum {stratum['stratum_id']} crosses species/model/population identity; no cross-context transfer is allowed")
    for component in registries["assignment_components"]:
        kind = component["component_kind"]
        if model_class == "animal" and kind not in ANIMAL_COMPONENT_KINDS:
            raise ValueError(f"animal scope cannot declare {kind} assignment component")
        if model_class == "human" and kind not in HUMAN_COMPONENT_KINDS:
            raise ValueError(f"human {design_class} cannot declare {kind} assignment component; cages/husbandry cannot be fabricated for humans")
    for unit in registries["units"]:
        if unit["stratum_id"] not in strata:
            raise ValueError(f"unit {unit['unit_id']} has an orphan stratum")
        stratum = strata[unit["stratum_id"]]
        if unit["cohort_id"] != stratum["cohort_id"]:
            raise ValueError(f"unit {unit['unit_id']} cohort does not match its stratum")
        if unit["time_origin_id"] != document["time_origin_id"]:
            raise ValueError(f"unit {unit['unit_id']} time_origin_id does not match the report time origin")
        if unit["terminal_time"] is not None and unit["terminal_time"] > document["maximum_followup"]:
            raise ValueError(f"unit {unit['unit_id']} terminal_time exceeds maximum_followup")
        if model_class == "human" and unit["necropsied"] is True:
            raise ValueError(f"human {design_class} unit {unit['unit_id']} cannot fabricate necropsy")
    for arm in registries["arms"]:
        if arm["stratum_id"] not in strata:
            raise ValueError(f"arm {arm['arm_id']} has an orphan stratum")
        stratum = strata[arm["stratum_id"]]
        if arm["cohort_id"] != stratum["cohort_id"]:
            raise ValueError(f"arm {arm['arm_id']} cohort does not match its stratum")
        group = arm["exposure_group"]
        expected_keys = {"A": ["A"], "B": ["B"], "AB": ["A", "B"], "none": []}[group]
        if arm["component_keys"] != expected_keys:
            raise ValueError(f"arm {arm['arm_id']} component_keys contradict exposure_group {group}")
        identity = arm["exposure_identity"]
        present = sorted(key for key in ("A", "B") if identity["components"][key] is not None)
        if present != expected_keys:
            raise ValueError(f"arm {arm['arm_id']} structured component exposure identities contradict exposure_group {group}")
        for key in present:
            declared = identity["components"][key]
            component = registries["regimen"]["components"][key]
            expected_identity = {
                "dose": component["dose"], "dose_unit": component["dose_unit"], "route": component["route"],
                "formulation_id": component["formulation_id"], "vehicle_id": component["vehicle_id"],
                "coformulation_id": component["coformulation_id"], "background_id": component["background_id"],
                "sequence_id": component["sequence_id"], "administration_times": component["schedule"]["administration_times"],
            }
            if declared != expected_identity:
                raise ValueError(f"arm {arm['arm_id']} component {key} dose/route/formulation/vehicle/background/sequence/schedule identity mismatch")
        if group in ("A", "B", "AB"):
            if arm["control_kind"] is not None:
                raise ValueError(f"arm {arm['arm_id']} active exposure cannot carry a control_kind")
        elif arm["control_kind"] is None:
            raise ValueError(f"arm {arm['arm_id']} unexposed/none arm requires control_kind")
        if design_class == "human_observational":
            if arm["allocation_basis"] != "observed_exposure":
                raise ValueError(f"human observational arm {arm['arm_id']} must use observed_exposure; assigned treatment cannot be relabeled observational")
            if arm["randomization_declared"]:
                raise ValueError(f"human observational arm {arm['arm_id']} cannot invent randomization")
            if arm["control_kind"] in NEGATIVE_CONTROL_KINDS:
                raise ValueError(f"human observational arm {arm['arm_id']} cannot invent sham/vehicle/untreated procedural control")
        elif design_class in ("animal_in_vivo", "human_interventional"):
            if arm["allocation_basis"] != "researcher_assigned":
                raise ValueError(f"native experimental arm {arm['arm_id']} must use researcher_assigned allocation")
        if document["design_structure"] == "within_unit_crossover":
            if arm["period_start"] is not None or arm["period_end"] is not None:
                if arm["period_start"] is None or arm["period_end"] is None or arm["period_index"] is None:
                    raise ValueError(f"within-unit arm {arm['arm_id']} requires complete period_index/period_start/period_end")
                if arm["period_end"] <= arm["period_start"]:
                    raise ValueError(f"within-unit arm {arm['arm_id']} period_end must exceed period_start")
                if arm["period_end"] > document["maximum_followup"]:
                    raise ValueError(f"within-unit arm {arm['arm_id']} period exceeds maximum_followup")
        elif arm["period_index"] is not None or arm["period_start"] is not None or arm["period_end"] is not None:
            raise ValueError(f"non-crossover arm {arm['arm_id']} cannot carry crossover period identities")
        if len(set(arm["enrolled_unit_ids"]) & set(arm["allocated_unit_ids"])) != len(arm["allocated_unit_ids"]):
            raise ValueError(f"arm {arm['arm_id']} allocated units must be enrolled")
        for unit_id in (
            set(arm["enrolled_unit_ids"]) | set(arm["allocated_unit_ids"]) | set(arm["analyzed_unit_ids"])
            | set(arm["evaluated_unit_ids"]) | set(arm["necropsied_unit_ids"]) | set(arm["unknown_analysis_unit_ids"])
            | set(arm["unknown_evaluation_unit_ids"]) | {item["unit_id"] for item in arm["exclusions"]}
        ):
            unit = units.get(unit_id)
            if unit is None:
                raise ValueError(f"arm {arm['arm_id']} references orphan unit {unit_id}")
            if unit["stratum_id"] != arm["stratum_id"]:
                raise ValueError(f"arm {arm['arm_id']} unit {unit_id} crosses stratum scope")
    allocated_arms: dict[str, list[str]] = {}
    for arm in registries["arms"]:
        for unit_id in arm["allocated_unit_ids"]:
            allocated_arms.setdefault(unit_id, []).append(arm["arm_id"])
    if document["design_structure"] != "within_unit_crossover":
        for unit_id, arm_ids in allocated_arms.items():
            if len(arm_ids) > 1:
                raise ValueError(f"unit {unit_id} is allocated to multiple arms {sorted(arm_ids)} without within_unit_crossover")
    components = {item["component_id"]: item for item in registries["assignment_components"]}
    for unit in registries["units"]:
        if not unit["assignment_component_ids"]:
            raise ValueError(f"unit {unit['unit_id']} requires at least one assignment/husbandry component")
        for component_id in unit["assignment_component_ids"]:
            if component_id not in components:
                raise ValueError(f"unit {unit['unit_id']} references orphan assignment component {component_id}")
    for requirement in registries["requirements"]:
        arm = arms_by_id.get(requirement["arm_id"])
        if arm is None:
            raise ValueError(f"requirement {requirement['requirement_id']} has an orphan arm")
        if requirement["stratum_id"] not in strata or requirement["stratum_id"] != arm["stratum_id"]:
            raise ValueError(f"requirement {requirement['requirement_id']} stratum does not match its arm")
        if requirement["cohort_id"] != arm["cohort_id"] or requirement["cohort_id"] != strata[requirement["stratum_id"]]["cohort_id"]:
            raise ValueError(f"requirement {requirement['requirement_id']} cohort does not match arm/stratum")
        if requirement["assay_id"] not in assays_by_id:
            raise ValueError(f"requirement {requirement['requirement_id']} has an orphan assay")
    requirement_ids = {item["requirement_id"] for item in registries["requirements"]}
    assay_ids = {item["assay_id"] for item in registries["assays"]}
    arm_ids = {item["arm_id"] for item in registries["arms"]}
    stratum_ids = set(strata)
    for qc in registries["qc_records"]:
        if qc["requirement_id"] not in requirement_ids or qc["assay_id"] not in assay_ids:
            raise ValueError(f"QC {qc['qc_id']} has an orphan requirement/assay")
    for observation in registries["observations"]:
        requirement = requirements_by_id.get(observation["requirement_id"])
        assay = assays_by_id.get(observation["assay_id"])
        unit = units.get(observation["unit_id"])
        if requirement is None or assay is None or unit is None:
            raise ValueError(f"observation {observation['observation_id']} has an orphan requirement/assay/unit")
        if observation["domain"] != requirement["domain"]:
            raise ValueError(f"observation {observation['observation_id']} crosses domain scope")
        if observation["arm_id"] != requirement["arm_id"] or observation["stratum_id"] != requirement["stratum_id"] or observation["cohort_id"] != requirement["cohort_id"]:
            raise ValueError(f"observation {observation['observation_id']} crosses arm/stratum/cohort scope")
        if unit["stratum_id"] != observation["stratum_id"] or unit["cohort_id"] != observation["cohort_id"]:
            raise ValueError(f"observation {observation['observation_id']} unit crosses stratum/cohort scope")
        if observation["time_origin_id"] != document["time_origin_id"]:
            raise ValueError(f"observation {observation['observation_id']} time_origin_id does not match the report time origin")
    for record in registries["adverse_records"]:
        requirement = requirements_by_id.get(record["requirement_id"])
        assay = assays_by_id.get(record["assay_id"])
        unit = units.get(record["unit_id"])
        if requirement is None or assay is None or unit is None:
            raise ValueError(f"adverse record {record['adverse_id']} has an orphan requirement/assay/unit")
        if requirement["domain"] != D4:
            raise ValueError(f"adverse record {record['adverse_id']} does not bind a D4 requirement")
        if record["arm_id"] != requirement["arm_id"] or record["stratum_id"] != requirement["stratum_id"] or record["cohort_id"] != requirement["cohort_id"]:
            raise ValueError(f"adverse record {record['adverse_id']} crosses arm/stratum/cohort scope")
        if unit["stratum_id"] != record["stratum_id"] or unit["cohort_id"] != record["cohort_id"]:
            raise ValueError(f"adverse record {record['adverse_id']} unit crosses stratum/cohort scope")
        if record["time_origin_id"] != document["time_origin_id"]:
            raise ValueError(f"adverse record {record['adverse_id']} time_origin_id does not match the report time origin")
    applicability = document["research_scope"]["domain_applicability"]
    for code, scope in applicability.items():
        if not set(scope["arm_ids"]).issubset(arm_ids) or not set(scope["stratum_ids"]).issubset(stratum_ids):
            raise ValueError(f"research_scope.domain_applicability.{code} contains an orphan arm or stratum")
    for domain, key in DOMAIN_LEDGER_KEYS.items():
        entry = registries["evidence_ledger"][key]
        if not set(entry["arm_ids"]).issubset(arm_ids) or not set(entry["stratum_ids"]).issubset(stratum_ids):
            raise ValueError(f"evidence_ledger.{key} contains an orphan arm or stratum")
        if not set(entry["required_requirement_ids"]).issubset(requirement_ids):
            raise ValueError(f"evidence_ledger.{key} contains an orphan requirement")


def _provenance_is_measured(record: Mapping[str, Any]) -> bool:
    return record.get("provenance", {}).get("record_kind") == "measured"


def _qc_issues_for_requirement(
    requirement: Mapping[str, Any], assay: Mapping[str, Any], qc_records: Sequence[Mapping[str, Any]],
) -> list[tuple[str, str]]:
    issues: list[tuple[str, str]] = []
    label = f"Requirement {requirement['requirement_id']}"
    if assay["qc_profile"] not in QC_PROFILE_COMPONENTS:
        issues.append(("unsupported_qc_profile", f"{label} references unsupported QC profile {assay['qc_profile']}."))
        return issues
    required = sorted(QC_PROFILE_COMPONENTS[assay["qc_profile"]])
    by_component: dict[str, list[Mapping[str, Any]]] = {}
    for qc in qc_records:
        if qc["requirement_id"] != requirement["requirement_id"]:
            continue
        if (
            qc["assay_id"] != requirement["assay_id"] or qc["arm_id"] != requirement["arm_id"]
            or qc["stratum_id"] != requirement["stratum_id"] or qc["cohort_id"] != requirement["cohort_id"]
        ):
            issues.append(("qc_scope_mismatch", f"QC {qc['qc_id']} does not mirror requirement/assay/arm/stratum/cohort identity."))
        by_component.setdefault(qc["component"], []).append(qc)
    for component in sorted(set(by_component) - set(required)):
        issues.append(("unexpected_qc_component", f"{label} has QC component {component} outside its qc_profile."))
    for component in required:
        matches = by_component.get(component, [])
        if len(matches) != 1:
            code = "missing_qc" if not matches else "duplicate_qc"
            issues.append((code, f"{label} requires exactly one {component} QC record; found {len(matches)}."))
            continue
        qc = matches[0]
        if qc["status"] != "passed":
            issues.append(("invalid_qc", f"{label} component {component} QC status is {qc['status']}, not passed."))
        if not _provenance_is_measured(qc) or not qc["direct_empirical"] or not qc["direct_measurement"]:
            issues.append(("invalid_qc", f"{label} component {component} QC lacks direct measured provenance/flags."))
    return issues


def _assay_issues(assay: Mapping[str, Any]) -> list[tuple[str, str]]:
    issues: list[tuple[str, str]] = []
    label = f"Assay {assay['assay_id']}"
    kind = assay["endpoint_kind"]
    if not _provenance_is_measured(assay):
        issues.append(("nonmeasured_provenance", f"{label} provenance is not measured."))
    if not assay["direct_empirical"] or not assay["direct_measurement"]:
        issues.append(("non_direct_measurement", f"{label} lacks direct empirical/measurement flags."))
    if assay["qc_profile"] != QC_PROFILE_BY_ENDPOINT_KIND[kind]:
        issues.append(("qc_profile_mismatch", f"{label} QC profile {assay['qc_profile']} does not match endpoint kind {kind}."))
    if assay["measurement_class"] != EXPECTED_MEASUREMENT_CLASS[kind]:
        issues.append(("measurement_class_mismatch", f"{label} measurement_class {assay['measurement_class']} does not match endpoint kind {kind}."))
    if assay["quantitative"] != (kind in QUANTITATIVE_ENDPOINT_KINDS):
        issues.append(("quantitative_identity_mismatch", f"{label} quantitative flag does not match endpoint kind {kind}."))
    if kind in REQUIRES_LOD_KINDS:
        if not assay["sensitivity_declared"] or assay["lod"] is None:
            issues.append(("assay_sensitivity_lod_missing", f"{label} requires declared sensitivity and a numeric LOD."))
        if not assay["qualified"]:
            issues.append(("assay_not_qualified", f"{label} must declare a qualified method."))
    else:
        if assay["lod"] is not None or assay["loq"] is not None:
            issues.append(("unexpected_assay_lod", f"{label} non-LOD endpoint carries LOD/LOQ bounds."))
        if kind != "adverse_outcome" and not assay["qualified"]:
            issues.append(("assay_not_qualified", f"{label} must declare a qualified method."))
    if kind in D2_ENDPOINT_KINDS:
        if assay["system_context"] != "in_vivo" or assay["matrix"] not in IN_VIVO_MATRICES:
            issues.append(("d2_in_vitro_not_native_exposure", f"{label} is not native in-vivo exposure evidence; in-vitro/DDI evidence cannot substitute for D2 gates."))
        expected_compartment = {
            "exposure_timeline": "not_applicable", "systemic_exposure": "systemic", "pk_toxicokinetic": "systemic",
            "target_site_exposure": "target_site", "pd_target_engagement": "target_site", "cross_target": "multi_organ",
        }[kind]
        if assay["compartment"] != expected_compartment:
            issues.append(("d2_compartment_mismatch", f"{label} compartment does not match its exposure/PK/PD subrole."))
        expected_d2_detectable = "pd_target_engagement" if kind == "pd_target_engagement" else "exposure_or_pharmacology"
        if expected_d2_detectable not in assay["detectable_kinds"]:
            issues.append(("d2_assay_detectable_kind_mismatch", f"{label} lacks {expected_d2_detectable} detection coverage."))
        if kind == "pk_toxicokinetic" and "not_applicable" in assay["measured_moieties"]:
            issues.append(("pk_assay_moiety_not_applicable", f"{label} PK assay must declare parent/active-moiety/metabolite coverage."))
    elif assay["system_context"] != "in_vivo":
        issues.append(("non_native_system_context", f"{label} system_context {assay['system_context']} cannot satisfy native in-vivo gates."))
    if kind in {"genome_integrity", "clonal_tracking"}:
        if assay["matrix"] not in ("genomic_dna", "multi_organ_tissue", "other_in_vivo_matrix"):
            issues.append(("assay_matrix_mismatch", f"{label} matrix is incompatible with native genomic/clonal measurement."))
    if kind in {"tumor_pathology", "blinded_pathology"}:
        if not assay["qualified"] or not assay["blinded"] or not assay["multi_organ"]:
            issues.append(("pathology_qualification_missing", f"{label} requires qualified, blinded, multi-organ pathology."))
        if assay["matrix"] != "multi_organ_tissue":
            issues.append(("assay_matrix_mismatch", f"{label} pathology assay requires explicit multi-organ tissue matrix; generic other_in_vivo_matrix is insufficient."))
    expected_detectable = {
        "genome_integrity": "molecular_lesion", "clonal_tracking": "clonal_expansion",
        "tumor_pathology": "pathology_confirmed_neoplasia", "blinded_pathology": "pathology_confirmed_neoplasia",
    }.get(kind)
    if expected_detectable is not None and expected_detectable not in assay["detectable_kinds"]:
        issues.append(("assay_detectable_kind_mismatch", f"{label} cannot detect required {expected_detectable}."))
    if kind == "late_surveillance":
        if not assay["qualified"] or not assay["blinded"] or not assay["multi_organ"]:
            issues.append(("pathology_qualification_missing", f"{label} late surveillance requires qualified, blinded, multi-organ assessment."))
        if assay["matrix"] != "multi_organ_tissue":
            issues.append(("assay_matrix_mismatch", f"{label} late surveillance requires explicit multi-organ tissue matrix."))
        if "pathology_confirmed_neoplasia" not in assay["detectable_kinds"]:
            issues.append(("assay_detectable_kind_mismatch", f"{label} late surveillance requires pathology-confirmed neoplasia detection."))
    if kind == "adverse_outcome":
        if not assay["qualified"] or not assay["blinded"]:
            issues.append(("adverse_assay_qualification_missing", f"{label} adverse outcome assay requires qualified blinded adjudication context."))
    return issues


def _requirement_schedule_issues(
    requirement: Mapping[str, Any], document: Mapping[str, Any], cessation: Mapping[str, Any] | None,
) -> list[tuple[str, str]]:
    issues: list[tuple[str, str]] = []
    label = f"Requirement {requirement['requirement_id']}"
    domain, role = requirement["domain"], requirement["role"]
    schedule = requirement["schedule"]
    maximum = document["maximum_followup"]
    for entry in schedule:
        if entry["time"] > maximum:
            issues.append(("schedule_exceeds_followup", f"{label} schedule time {entry['time']} exceeds maximum_followup."))
    phases = [entry["phase"] for entry in schedule]
    times = [entry["time"] for entry in schedule]
    if domain == D1:
        if len(schedule) != 1 or phases != ["baseline"] or times != [Decimal(0)]:
            issues.append(("d1_schedule_invalid", f"{label} D1 audit requires exactly one baseline entry at exact time 0."))
    elif domain == D2:
        if any(phase not in STANDARD_PHASES[D2] for phase in phases):
            issues.append(("d2_schedule_phase_invalid", f"{label} D2 schedule phases must be baseline or on_exposure."))
    elif domain == D3:
        if role == "baseline_genome_integrity":
            if len(schedule) != 1 or phases != ["baseline"] or times != [Decimal(0)]:
                issues.append(("d3_baseline_schedule_invalid", f"{label} baseline genome integrity requires one baseline entry at time 0."))
        elif role in {"longitudinal_genome_integrity", "clonal_emergence_and_expansion"}:
            if any(phase not in {"on_exposure", "post_cessation", "late_surveillance", "other_declared"} for phase in phases):
                issues.append(("d3_schedule_phase_invalid", f"{label} longitudinal/clonal schedule phase is invalid."))
        elif role == "tumor_incidence_latency_multiplicity":
            if any(phase not in {"baseline", "on_exposure", "post_cessation", "late_surveillance", "terminal", "other_declared"} for phase in phases):
                issues.append(("d3_schedule_phase_invalid", f"{label} tumor surveillance schedule phase is invalid."))
        elif role == "blinded_multi_organ_pathology_metastasis_and_cause":
            if any(phase not in {"baseline", "terminal", "late_surveillance"} for phase in phases):
                issues.append(("d3_schedule_phase_invalid", f"{label} terminal multi-organ pathology requires terminal or late_surveillance phase."))
    elif domain == D4:
        if any(phase not in {"on_exposure", "post_cessation", "late_surveillance", "terminal"} for phase in phases):
            issues.append(("d4_schedule_phase_invalid", f"{label} adverse schedule phase is invalid."))
    elif domain == D5:
        if cessation is None:
            issues.append(("missing_cessation_design", f"{label} D5 requires an explicit cessation_design."))
        else:
            cessation_time = cessation["administration_cessation_time"]
            post_horizon = cessation["post_cessation_horizon"]
            late_horizon = cessation["late_onset_horizon"]
            rechallenge = cessation["rechallenge"]
            if role == "actual_cessation_and_exposure_persistence":
                if not schedule or any(phase != "post_cessation" for phase in phases):
                    issues.append(("d5_schedule_phase_invalid", f"{label} cessation/persistence requires post_cessation phase."))
                if cessation_time is not None and any(time < cessation_time for time in times):
                    issues.append(("d5_schedule_before_cessation", f"{label} persistence measurement precedes declared cessation."))
            elif role == "post_cessation_resolution_recurrence":
                if len(schedule) < 2 or any(phase != "post_cessation" for phase in phases):
                    issues.append(("d5_repeated_post_cessation_required", f"{label} requires at least two post-cessation measurements."))
                if cessation_time is not None and any(time <= cessation_time for time in times):
                    issues.append(("d5_schedule_not_after_cessation", f"{label} post-cessation measurement must follow cessation time."))
                if post_horizon is not None and any(time > post_horizon for time in times):
                    issues.append(("d5_post_horizon_exceeded", f"{label} post-cessation measurement exceeds declared post_cessation_horizon."))
                if times != cessation["post_cessation_measurement_times"]:
                    issues.append(("d5_post_measurement_schedule_mismatch", f"{label} post-cessation schedule does not exactly match declared measurement times."))
            elif role == "rechallenge_response":
                if not schedule or any(phase != "rechallenge" for phase in phases):
                    issues.append(("d5_schedule_phase_invalid", f"{label} rechallenge requires rechallenge phase."))
                if rechallenge is None or not rechallenge["applicable"]:
                    issues.append(("rechallenge_not_applicable", f"{label} populated rechallenge response contradicts an absent/N/A rechallenge design."))
                else:
                    if rechallenge["rechallenge_time"] is None or rechallenge["horizon"] is None:
                        issues.append(("rechallenge_not_declared", f"{label} applicable rechallenge requires exact time and horizon."))
                    elif any(time < rechallenge["rechallenge_time"] or time > rechallenge["horizon"] for time in times):
                        issues.append(("d5_rechallenge_window_mismatch", f"{label} rechallenge times fall outside declared rechallenge window."))
            elif role == "late_onset_surveillance":
                if not schedule or any(phase != "late_surveillance" for phase in phases):
                    issues.append(("d5_schedule_phase_invalid", f"{label} late surveillance requires late_surveillance phase."))
                if late_horizon is not None and any(time < late_horizon for time in times):
                    issues.append(("d5_late_horizon_not_reached", f"{label} late-onset surveillance precedes declared late_onset_horizon."))
    return issues


def _qc_issue_map(registries: Mapping[str, Any], budget: _WorkBudget) -> dict[str, list[tuple[str, str]]]:
    budget.charge_index(len(registries["requirements"]) + len(registries["qc_records"]) + len(registries["assays"]))
    assays = {item["assay_id"]: item for item in registries["assays"]}
    qc_by_requirement: dict[str, list[Mapping[str, Any]]] = {}
    for qc in registries["qc_records"]:
        qc_by_requirement.setdefault(qc["requirement_id"], []).append(qc)
    result = {}
    for requirement in registries["requirements"]:
        result[requirement["requirement_id"]] = _qc_issues_for_requirement(
            requirement, assays[requirement["assay_id"]], qc_by_requirement.get(requirement["requirement_id"], [])
        )
    return result


def _requirement_base_issues(
    requirement: Mapping[str, Any], assay: Mapping[str, Any], arm: Mapping[str, Any],
    document: Mapping[str, Any], cessation: Mapping[str, Any] | None, qc_issues: Sequence[tuple[str, str]],
) -> list[tuple[str, str]]:
    issues = list(qc_issues) + _assay_issues(assay) + _requirement_schedule_issues(requirement, document, cessation)
    label = f"Requirement {requirement['requirement_id']}"
    if not _provenance_is_measured(requirement):
        issues.append(("nonmeasured_provenance", f"{label} provenance is not measured."))
    if requirement["native_unit"] != assay["unit"]:
        issues.append(("native_unit_mismatch", f"{label} native_unit does not match assay unit."))
    domain_code = next(code for code, value in DOMAIN_CODES.items() if value == requirement["domain"])
    if requirement["domain"] != D1 and not arm["role_applicability"][domain_code][_role_slot_key(requirement["role"], requirement["component_key"])]["applicable"]:
        issues.append(("populated_role_marked_not_applicable", f"{label} populates a role declared not_applicable for arm {arm['arm_id']}."))
    if requirement["domain"] == D3 or (requirement["domain"] == D5 and requirement["role"] == "late_onset_surveillance"):
        required_organs = set(document["research_scope"]["pathology_scope"]["organ_tissue_ids"])
        if not required_organs or set(assay["covered_organ_tissue_ids"]) != required_organs:
            issues.append(("d3_organ_tissue_coverage_mismatch", f"{label} assay organ/tissue coverage does not exactly match the declared pathology scope."))
    if requirement["domain"] == D4:
        detectable = "direct_function_mortality" if requirement["role"] == "direct_function_mortality" else "protocol_system_coverage"
        if detectable not in assay["detectable_kinds"]:
            issues.append(("d4_endpoint_role_detectable_mismatch", f"{label} assay does not detect {detectable}."))
    expected_kind = "adverse_outcome" if requirement["domain"] == D4 else ROLE_ENDPOINT_KIND[requirement["domain"]][requirement["role"]]
    if assay["endpoint_kind"] != expected_kind:
        issues.append(("endpoint_identity_mismatch", f"{label} role requires {expected_kind}, not {assay['endpoint_kind']}."))
    if requirement["domain"] == D2 and arm["component_keys"] and all(entry["phase"] == "baseline" for entry in requirement["schedule"]):
        issues.append(("d2_overlap_baseline_only", f"{label} populated applicable exposure/PK/PD role cannot be satisfied by baseline-only records."))
    if requirement["role"] in COMPONENT_SPECIFIC_ROLES:
        key = requirement["component_key"]
        if key is None:
            issues.append(("component_key_required", f"{label} component-specific role requires component_key A or B."))
        elif key not in arm["component_keys"]:
            issues.append(("requirement_component_mismatch", f"{label} component_key {key} is absent from arm {arm['arm_id']}."))
    elif requirement["component_key"] is not None:
        issues.append(("component_key_not_applicable", f"{label} non-component role cannot carry component_key {requirement['component_key']}."))
    return issues


def _artifact_issues(record: Mapping[str, Any], label: str) -> list[tuple[str, str]]:
    kind = record["technical_artifact_kind"]
    count = record["technical_artifact_count"]
    if kind == "none" and count != 0:
        return [("technical_artifact_mismatch", f"{label} technical_artifact_kind=none requires count 0.")]
    if kind != "none" and count <= 0:
        return [("technical_artifact_mismatch", f"{label} nested technical artifacts require a positive count and never inflate unit n.")]
    return []


def _measurement_issues(
    observation: Mapping[str, Any], assay: Mapping[str, Any], requirement: Mapping[str, Any],
    arm: Mapping[str, Any], unit: Mapping[str, Any], model_class: str,
) -> list[tuple[str, str]]:
    issues: list[tuple[str, str]] = []
    label = f"Observation {observation['observation_id']}"
    domain, role = requirement["domain"], requirement["role"]
    status = observation["status"]
    detection = observation["detection_status"]
    value = observation["native_value"]
    text = observation["native_text"]
    lod, loq = observation["lod"], observation["loq"]
    issues.extend(_artifact_issues(observation, label))
    if observation["assay_id"] != requirement["assay_id"]:
        issues.append(("observation_assay_mismatch", f"{label} assay_id does not mirror its requirement assay."))
    if observation["native_unit"] != requirement["native_unit"]:
        issues.append(("native_unit_mismatch", f"{label} native_unit does not match requirement/assay unit."))
    if arm["exposure_window"] is not None and observation["actual_time"] < arm["exposure_window"]["followup_start"]:
        native_baseline = (
            observation["phase"] == "baseline" and observation["scheduled_time"] == 0
            and observation["disease_temporality"] != "incident"
        )
        if not native_baseline:
            issues.append(("observation_before_followup_start", f"{label} incident/on-treatment observation precedes follow-up; only native baseline/predisposition records may precede coexposure."))
    schedule_entry = {"time": observation["scheduled_time"], "phase": observation["phase"]}
    if observation["evaluation_context"] == "protocol_scheduled":
        schedule_mismatch = schedule_entry not in requirement["schedule"] or observation["actual_time"] != observation["scheduled_time"]
        if schedule_mismatch:
            issues.append(("schedule_mismatch", f"{label} actual_time/phase does not exactly match its prespecified schedule."))
    else:
        if (
            requirement["domain"] != D3
            or requirement["role"] not in {"tumor_incidence_latency_multiplicity", "blinded_multi_organ_pathology_metastasis_and_cause"}
            or schedule_entry not in requirement["schedule"]
            or unit["terminal_disposition"] not in {"died", "euthanized_morbid", "lost_to_followup", "withdrawn"}
            or unit["terminal_time"] is None or observation["actual_time"] != unit["terminal_time"]
            or observation["actual_time"] > observation["scheduled_time"]
        ):
            issues.append(("competing_terminal_evaluation_mismatch", f"{label} competing terminal evaluation must bind an actual death/loss time to a prespecified pathology slot."))
    if status != "measured":
        if not observation["status_reason"]:
            issues.append(("missing_status_reason", f"{label} missing/unknown record requires a native reason."))
        if (
            detection != "not_applicable" or value is not None or text is not None or lod is not None or loq is not None
            or observation["event_count"] is not None or observation["latency_time"] is not None
            or observation["metastasis_present"] is not None or observation["cause_attribution"] is not None
        ):
            issues.append(("nonmeasured_value_laundering", f"{label} nonmeasured/unknown record requires null measurements and not_applicable detection."))
        return issues
    if detection == "not_applicable":
        issues.append(("measured_detection_missing", f"{label} measured record requires explicit detection semantics."))
        return issues
    expected_layer = {
        "baseline_genome_integrity": "molecular_lesion", "longitudinal_genome_integrity": "molecular_lesion",
        "clonal_emergence_and_expansion": "clone", "tumor_incidence_latency_multiplicity": "pathology_confirmed_neoplasia",
        "blinded_multi_organ_pathology_metastasis_and_cause": "pathology_confirmed_neoplasia",
    }.get(role, "pathology_confirmed_neoplasia" if domain == D5 and role == "late_onset_surveillance" else "not_applicable")
    if observation["evidence_layer"] != expected_layer:
        issues.append(("d3_evidence_layer_mismatch", f"{label} evidence_layer {observation['evidence_layer']} does not match {expected_layer}."))
    if expected_layer == "not_applicable":
        if (
            observation["disease_temporality"] != "not_applicable"
            or observation["pathology_confirmation_status"] != "not_applicable"
            or observation["organism_incidence_status"] != "not_applicable"
            or observation["baseline_prevalence_status"] != "not_applicable"
            or observation["organ_tissue_ids"]
        ):
            issues.append(("d3_metadata_not_applicable_mismatch", f"{label} non-D3/non-late role must carry N/A pathology metadata and no organ list."))
    else:
        if set(observation["organ_tissue_ids"]) != set(assay["covered_organ_tissue_ids"]):
            issues.append(("d3_observation_organ_coverage_mismatch", f"{label} observation organ/tissue coverage does not match its assay."))
        if role in {"tumor_incidence_latency_multiplicity", "blinded_multi_organ_pathology_metastasis_and_cause", "late_onset_surveillance"}:
            expected_confirmation = "confirmed_positive" if detection == "positive" else "confirmed_negative" if detection == "negative" else "not_confirmed"
            if observation["pathology_confirmation_status"] != expected_confirmation:
                issues.append(("pathology_confirmation_mismatch", f"{label} detection does not match pathology confirmation status."))
            temporality = observation["disease_temporality"]
            baseline_pathology = temporality == "baseline_prevalent" and role != "late_onset_surveillance"
            if baseline_pathology:
                expected_baseline = "present" if detection == "positive" else "absent"
                if observation["baseline_prevalence_status"] != expected_baseline or observation["organism_incidence_status"] != "not_applicable":
                    issues.append(("baseline_prevalence_incident_laundering", f"{label} baseline pathology must remain prevalent and must not enter incident counts."))
            else:
                if temporality != "incident" or observation["baseline_prevalence_status"] != "absent":
                    issues.append(("incident_disease_baseline_mismatch", f"{label} incident disease must be separated from absent baseline prevalence."))
                if role != "late_onset_surveillance":
                    expected_incidence = "positive" if detection == "positive" else "negative" if detection == "negative" else "not_applicable"
                    if observation["organism_incidence_status"] != expected_incidence:
                        issues.append(("organism_incidence_multiplicity_mismatch", f"{label} organism incidence does not match pathology detection."))
        elif (
            observation["disease_temporality"] != "not_applicable"
            or observation["pathology_confirmation_status"] != "not_applicable"
            or observation["organism_incidence_status"] != "not_applicable"
            or observation["baseline_prevalence_status"] != "not_applicable"
        ):
            issues.append(("molecular_clone_pathology_laundering", f"{label} molecular/clonal evidence cannot carry neoplasia confirmation metadata."))
    if lod != assay["lod"] or loq != assay["loq"]:
        issues.append(("lod_binding_mismatch", f"{label} LOD/LOQ does not exactly match its assay binding."))
    if assay["quantitative"]:
        if detection not in ("positive", "observed_zero", "below_lod", "below_loq"):
            issues.append(("invalid_detection_status", f"{label} quantitative measured detection status {detection} is invalid."))
            return issues
        if text is not None and detection != "positive":
            issues.append(("invalid_quantitative_text", f"{label} non-positive quantitative record cannot carry qualitative text."))
        if detection == "positive":
            if value is None or value <= 0:
                issues.append(("invalid_positive", f"{label} positive detection requires a positive native value."))
            elif assay["lod"] is not None and value < assay["lod"]:
                issues.append(("positive_below_bound", f"{label} positive value is below assay LOD."))
        elif detection == "observed_zero":
            if value != 0:
                issues.append(("invalid_observed_zero", f"{label} observed_zero requires exact numeric zero."))
            if assay["lod"] is None or not assay["sensitivity_declared"]:
                issues.append(("observed_zero_unqualified", f"{label} observed_zero requires declared assay sensitivity and a numeric LOD."))
        elif detection == "below_lod":
            if value is not None or assay["lod"] is None:
                issues.append(("invalid_bound_result", f"{label} below_lod requires null value and a bound LOD."))
        elif detection == "below_loq":
            if value is not None or assay["loq"] is None:
                issues.append(("invalid_bound_result", f"{label} below_loq requires null value and a bound LOQ."))
        return issues
    if detection not in ("positive", "negative", "assessed"):
        issues.append(("invalid_detection_status", f"{label} nonquantitative measured detection status {detection} is invalid."))
        return issues
    if value is not None:
        issues.append(("invalid_qualitative_value", f"{label} nonquantitative measured record requires null native_value."))
    if not text:
        issues.append(("missing_native_text", f"{label} nonquantitative measured record requires native_text."))
    if domain == D1 or domain == D2 and role == "exposure_timeline":
        if detection != "assessed":
            issues.append(("design_audit_detection_invalid", f"{label} D1/timeline audit requires detection_status=assessed."))
    elif domain == D3 and role == "tumor_incidence_latency_multiplicity":
        if detection not in ("positive", "negative"):
            issues.append(("tumor_detection_invalid", f"{label} tumor surveillance requires positive or negative detection."))
        elif observation["event_count"] is None:
            issues.append(("tumor_count_required", f"{label} tumor surveillance requires event_count/multiplicity."))
        elif detection == "positive" and observation["event_count"] < 1:
            issues.append(("tumor_positive_incomplete", f"{label} positive tumor detection requires multiplicity >=1."))
        elif detection == "positive" and observation["disease_temporality"] == "incident" and observation["latency_time"] is None:
            issues.append(("tumor_positive_incomplete", f"{label} incident positive tumor detection requires latency_time."))
        elif detection == "positive" and observation["disease_temporality"] == "baseline_prevalent" and observation["latency_time"] is not None:
            issues.append(("baseline_prevalence_incident_laundering", f"{label} baseline prevalent tumor cannot declare incident latency."))
        elif detection == "negative" and (observation["event_count"] != 0 or observation["latency_time"] is not None):
            issues.append(("tumor_negative_incomplete", f"{label} negative tumor detection requires exact event_count=0 and null latency."))
        if observation["latency_time"] is not None and observation["latency_time"] > observation["actual_time"]:
            issues.append(("latency_exceeds_observation_horizon", f"{label} latency exceeds the actual observation horizon."))
    elif domain == D3 and role == "blinded_multi_organ_pathology_metastasis_and_cause":
        if detection not in ("positive", "negative"):
            issues.append(("pathology_detection_invalid", f"{label} pathology requires positive or negative detection."))
        if observation["metastasis_present"] is None:
            issues.append(("metastasis_status_missing", f"{label} blinded pathology requires metastasis_present boolean."))
        if not observation["cause_attribution"]:
            issues.append(("cause_attribution_missing", f"{label} blinded pathology requires cause_attribution."))
    elif domain == D5 and role == "late_onset_surveillance":
        if detection not in ("positive", "negative"):
            issues.append(("late_onset_detection_invalid", f"{label} late-onset surveillance requires positive or negative detection."))
    elif domain == D5:
        if detection != "assessed":
            issues.append(("withdrawal_detection_invalid", f"{label} D5 outcome requires detection_status=assessed."))
    return issues


def _observation_issues(
    observation: Mapping[str, Any], requirement: Mapping[str, Any], assay: Mapping[str, Any],
    arm: Mapping[str, Any], unit: Mapping[str, Any], model_class: str,
) -> list[tuple[str, str]]:
    issues: list[tuple[str, str]] = []
    label = f"Observation {observation['observation_id']}"
    if not _provenance_is_measured(observation) or not observation["direct_empirical"] or not observation["direct_measurement"]:
        issues.append(("nonmeasured_or_indirect_record", f"{label} lacks direct measured provenance/flags."))
    if observation["unit_id"] not in arm["analyzed_unit_ids"]:
        competing_evaluated = observation["unit_id"] in arm["evaluated_unit_ids"] and unit["terminal_disposition"] in {"died", "euthanized_morbid", "lost_to_followup", "withdrawn"}
        if not competing_evaluated:
            issues.append(("observation_unit_not_analyzed", f"{label} unit {observation['unit_id']} is not in arm {arm['arm_id']} analyzed set or evaluated competing-terminal set."))
    if unit["terminal_time"] is not None and unit["terminal_disposition"] != "survived_to_horizon" and observation["actual_time"] > unit["terminal_time"]:
        issues.append(("observation_after_terminal_disposition", f"{label} occurs after unit terminal disposition time."))
    issues.extend(_measurement_issues(observation, assay, requirement, arm, unit, model_class))
    if (
        requirement["domain"] == D3 and requirement["role"] == "blinded_multi_organ_pathology_metastasis_and_cause"
        and model_class == "animal" and unit["necropsied"] is not True
    ):
        issues.append(("pathology_necropsy_required", f"{label} animal terminal pathology requires declared necropsy."))
    return issues


def _adverse_issues(
    record: Mapping[str, Any], requirement: Mapping[str, Any], assay: Mapping[str, Any],
    arm: Mapping[str, Any], unit: Mapping[str, Any], model_class: str, cessation_time: Decimal | None,
) -> list[tuple[str, str]]:
    issues: list[tuple[str, str]] = []
    label = f"Adverse record {record['adverse_id']}"
    if not _provenance_is_measured(record) or not record["direct_empirical"] or not record["direct_measurement"]:
        issues.append(("nonmeasured_or_indirect_record", f"{label} lacks direct measured provenance/flags."))
    if record["unit_id"] not in arm["analyzed_unit_ids"] and not (
        record["unit_id"] in arm["evaluated_unit_ids"] and unit["terminal_disposition"] in {"died", "euthanized_morbid", "lost_to_followup", "withdrawn"}
    ):
        issues.append(("adverse_unit_not_analyzed", f"{label} unit {record['unit_id']} is not in arm {arm['arm_id']} analyzed or evaluated competing set."))
    if record["category"] != requirement["role"]:
        issues.append(("adverse_category_role_mismatch", f"{label} category does not match requirement role {requirement['role']}."))
    if record["assay_id"] != requirement["assay_id"]:
        issues.append(("adverse_assay_mismatch", f"{label} assay_id does not mirror its requirement assay."))
    if arm["exposure_window"] is not None and record["actual_time"] < arm["exposure_window"]["followup_start"]:
        issues.append(("observation_before_followup_start", f"{label} actual adverse assessment precedes the declared observational follow-up anchor."))
    schedule_entry = {"time": record["scheduled_time"], "phase": record["phase"]}
    if record["occurrence_kind"] == "protocol_scheduled" and (
        schedule_entry not in requirement["schedule"] or record["actual_time"] != record["scheduled_time"]
    ):
        issues.append(("schedule_mismatch", f"{label} actual_time/phase does not exactly match its prespecified schedule."))
    expected_endpoint_role = (
        "direct_function_mortality" if record["category"] == "direct_function_mortality"
        else "system_coverage" if record["occurrence_kind"] == "protocol_scheduled"
        else "unexpected_adverse_occurrence"
    )
    if record["endpoint_role"] != expected_endpoint_role:
        issues.append(("adverse_endpoint_role_mismatch", f"{label} endpoint_role does not match category and occurrence kind."))
    if record["occurrence_kind"] == "unexpected_off_schedule" and record["harm_outcome"] == "no_adverse_outcome":
        issues.append(("unexpected_occurrence_without_event", f"{label} unexpected off-schedule occurrence cannot be a no-event scheduled-coverage surrogate."))
    if unit["terminal_time"] is not None and unit["terminal_disposition"] != "survived_to_horizon" and record["actual_time"] > unit["terminal_time"]:
        issues.append(("adverse_after_terminal_disposition", f"{label} occurs after unit terminal disposition time."))
    issues.extend(_artifact_issues(record, label))
    if record["status"] != "measured":
        if not record["status_reason"]:
            issues.append(("missing_status_reason", f"{label} missing/unknown record requires a native reason."))
        if (
            record["harm_outcome"] != "unknown" or record["severity"] is not None or record["onset_time"] is not None
            or record["duration"] is not None or record["outcome_status"] != "unknown" or record["attribution"] != "unknown"
            or record["native_text"] is not None
        ):
            issues.append(("nonmeasured_value_laundering", f"{label} nonmeasured/unknown adverse record requires null/unknown outcome fields."))
        return issues
    if record["harm_outcome"] == "unknown":
        issues.append(("measured_harm_outcome_unknown", f"{label} measured record requires a typed harm_outcome."))
        return issues
    analyzed = set(arm["analyzed_unit_ids"])
    competing_units = set(arm["evaluated_unit_ids"]) - analyzed
    expected_at_risk = analyzed | competing_units
    if set(record["at_risk_unit_ids"]) != expected_at_risk:
        issues.append(("adverse_at_risk_denominator_mismatch", f"{label} at-risk denominator must exactly match analyzed units plus any evaluated competing event unit."))
    expected_exposed = expected_at_risk if arm["component_keys"] else set()
    if set(record["exposed_unit_ids"]) != expected_exposed:
        issues.append(("adverse_exposed_denominator_mismatch", f"{label} exposed denominator does not match actual arm exposure."))
    expected_events = set() if record["harm_outcome"] == "no_adverse_outcome" else {record["unit_id"]}
    if set(record["event_unit_ids"]) != expected_events:
        issues.append(("adverse_event_denominator_mismatch", f"{label} event denominator does not match the measured outcome."))
    if record["person_time"] != record["actual_time"] or record["followup_time"] != record["actual_time"]:
        issues.append(("adverse_person_followup_time_mismatch", f"{label} person-time/follow-up must exactly match the actual native assessment time."))
    expected_exposure_time = record["actual_time"] if arm["component_keys"] else Decimal(0)
    if record["exposure_time"] != expected_exposure_time:
        issues.append(("adverse_exposure_time_mismatch", f"{label} exposure time does not match actual component exposure."))
    post_discontinuation = cessation_time is not None and record["actual_time"] >= cessation_time
    if post_discontinuation:
        if record["ascertainment_window"] != "post_discontinuation" or not record["post_discontinuation_event"]:
            issues.append(("post_discontinuation_window_mismatch", f"{label} post-discontinuation event must use the post-discontinuation window."))
    elif record["ascertainment_window"] == "post_discontinuation" or record["post_discontinuation_event"]:
        issues.append(("post_discontinuation_window_mismatch", f"{label} on-treatment/on-study record cannot be relabeled post-discontinuation."))
    if record["study_withdrawn"] != (unit["terminal_disposition"] == "withdrawn"):
        issues.append(("adverse_withdrawal_discontinuation_mismatch", f"{label} study withdrawal is inconsistent with terminal disposition."))
    expected_risk = "combination" if arm["exposure_group"] == "AB" else "monotherapy" if arm["component_keys"] else "shared_background"
    if record["risk_context"] != expected_risk:
        issues.append(("adverse_risk_context_mismatch", f"{label} monotherapy/combination/shared-background risk context is inconsistent."))
    if not record["direct_clinical_event"] or record["surrogate_only"]:
        issues.append(("clinical_event_surrogate_substitution", f"{label} biomarkers/surrogates cannot satisfy a clinical adverse-event cell."))
    if record["category"] == "direct_function_mortality" and not record["direct_function_measured"]:
        issues.append(("function_mortality_surrogate_substitution", f"{label} direct function/mortality requires direct measurement, not a surrogate."))
    if record["harm_outcome"] == "no_adverse_outcome":
        if (
            record["seriousness"] != "not_serious" or record["expectedness"] != "not_applicable"
            or record["all_cause_mortality"] or record["adverse_event_related_death"]
            or record["terminology"]["smq_hit"] or record["terminology"]["smq_confirmed_event"]
        ):
            issues.append(("no_harm_field_mismatch", f"{label} no-adverse outcome cannot carry seriousness/expectedness/death/SMQ event flags."))
    else:
        if record["expectedness"] == "not_applicable":
            issues.append(("adverse_expectedness_missing", f"{label} measured harm requires expected/unexpected semantics."))
        if record["occurrence_kind"] == "unexpected_off_schedule" and record["expectedness"] != "unexpected":
            issues.append(("unexpected_occurrence_expectedness_mismatch", f"{label} unexpected occurrence must be unexpected."))
        if record["terminology"]["smq_confirmed_event"] and not record["terminology"]["smq_hit"]:
            issues.append(("smq_confirmation_mismatch", f"{label} confirmed SMQ event requires a hit and independent event adjudication."))
    if record["severity"] == "fatal" and (record["seriousness"] != "serious" or not record["all_cause_mortality"]):
        issues.append(("grade5_mortality_semantics_mismatch", f"{label} fatal outcome requires serious/all-cause mortality semantics; AE-related death remains separately typed."))
    if record["adverse_event_related_death"] and (
        record["severity"] != "fatal" or record["outcome_status"] != "fatal"
        or record["seriousness"] != "serious" or not record["all_cause_mortality"]
    ):
        issues.append(("grade5_mortality_semantics_mismatch", f"{label} AE-related Grade-5 death requires fatal serious/all-cause mortality semantics."))
    if record["all_cause_mortality"] and record["outcome_status"] != "fatal":
        issues.append(("all_cause_mortality_outcome_mismatch", f"{label} all-cause mortality requires a fatal outcome."))
    if unit["terminal_disposition"] in {"died", "euthanized_morbid"} and record["category"] == "direct_function_mortality" and not record["all_cause_mortality"]:
        issues.append(("all_cause_mortality_outcome_mismatch", f"{label} terminal death cannot remain a no-death direct-function/mortality record."))
    if not record["blinded_adjudicated"] or not record["qualified_adjudicator"] or not record["itt_included"]:
        issues.append(("adverse_adjudication_incomplete", f"{label} measured adverse record requires blinded qualified adjudication and ITT inclusion."))
    if not record["native_text"]:
        issues.append(("missing_native_text", f"{label} measured adverse record requires native_text."))
    if record["harm_outcome"] == "no_adverse_outcome":
        if (
            record["severity"] != "none" or record["onset_time"] is not None or record["duration"] is not None
            or record["outcome_status"] != "no_adverse_outcome" or record["attribution"] != "not_applicable"
        ):
            issues.append(("no_harm_field_mismatch", f"{label} no_adverse_outcome requires severity none, null timing, no_adverse_outcome outcome, and not_applicable attribution."))
    else:
        if record["severity"] not in EVENT_SEVERITIES:
            issues.append(("severity_required", f"{label} measured harm/nonresponse/worse outcome requires a severity."))
        if record["onset_time"] is None or record["duration"] is None:
            issues.append(("timing_required", f"{label} measured harm/nonresponse/worse outcome requires onset_time and duration."))
        if record["outcome_status"] == "no_adverse_outcome" or record["outcome_status"] == "unknown":
            issues.append(("outcome_status_required", f"{label} measured harm requires resolved/ongoing/sequelae/fatal outcome_status."))
        if record["attribution"] == "not_applicable":
            issues.append(("attribution_required", f"{label} measured harm requires an attribution disposition."))
        if record["severity"] == "fatal" and record["outcome_status"] != "fatal":
            issues.append(("fatal_outcome_mismatch", f"{label} fatal severity requires fatal outcome_status."))
    if record["onset_time"] is not None and record["onset_time"] > record["scheduled_time"]:
        issues.append(("onset_after_assessment", f"{label} onset_time occurs after scheduled assessment."))
    return issues


def _independence_accounting(registries: Mapping[str, Any], budget: _WorkBudget) -> dict[str, Any]:
    units = {item["unit_id"]: item for item in registries["units"]}
    components = {item["component_id"]: item for item in registries["assignment_components"]}
    work = 0
    for unit in registries["units"]:
        work += 1 + len(unit["assignment_component_ids"])
    for arm in registries["arms"]:
        component_incidences = sum(len(units[unit_id]["assignment_component_ids"]) for unit_id in arm["allocated_unit_ids"])
        work += 2 + 2 * len(arm["allocated_unit_ids"]) + component_incidences
    budget.charge_graph(work)
    by_arm = []
    cluster_by_arm: dict[str, dict[str, str]] = {}
    for arm in registries["arms"]:
        allocated = sorted(set(arm["allocated_unit_ids"]))
        parent = {unit_id: unit_id for unit_id in allocated}

        def find(item: str) -> str:
            while parent[item] != item:
                parent[item] = parent[parent[item]]
                item = parent[item]
            return item

        def union(left: str, right: str) -> None:
            left_root, right_root = find(left), find(right)
            if left_root != right_root:
                if left_root < right_root:
                    parent[right_root] = left_root
                else:
                    parent[left_root] = right_root

        first_by_component: dict[str, str] = {}
        for unit_id in allocated:
            unit = units[unit_id]
            for component_id in unit["assignment_component_ids"]:
                component = components[component_id]
                if not component["clusters_units"]:
                    continue
                if component_id in first_by_component:
                    union(first_by_component[component_id], unit_id)
                else:
                    first_by_component[component_id] = unit_id
        groups: dict[str, list[str]] = {}
        for unit_id in allocated:
            groups.setdefault(find(unit_id), []).append(unit_id)
        mapping = {}
        for members in groups.values():
            cluster_id = f"cluster:{min(members)}"
            for unit_id in members:
                mapping[unit_id] = cluster_id
        for unit_id in arm["analyzed_unit_ids"]:
            mapping.setdefault(unit_id, f"cluster:{unit_id}")
        cluster_by_arm[arm["arm_id"]] = mapping
        allocated_clusters = sorted({mapping[unit_id] for unit_id in allocated})
        analyzed_clusters = sorted({mapping.get(unit_id, f"cluster:{unit_id}") for unit_id in arm["analyzed_unit_ids"]})
        by_arm.append({
            "arm_id": arm["arm_id"],
            "stratum_id": arm["stratum_id"],
            "cohort_id": arm["cohort_id"],
            "allocated_unit_ids": allocated,
            "allocated_independent_component_ids": allocated_clusters,
            "allocated_independent_component_n": len(allocated_clusters),
            "analyzed_unit_ids": list(arm["analyzed_unit_ids"]),
            "analyzed_independent_component_ids": analyzed_clusters,
            "analyzed_independent_component_n": len(analyzed_clusters),
            "unit_cluster_ids": {unit_id: mapping.get(unit_id, f"cluster:{unit_id}") for unit_id in sorted(set(allocated) | set(arm["analyzed_unit_ids"]))},
            "independent_unit_floor": 2,
            "completeness_floor_is_not_power": True,
        })
    return {"by_arm": by_arm, "cluster_by_arm": cluster_by_arm, "graph_work_charged": work}


def _allocation_conservation_row(arm: Mapping[str, Any], units: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]:
    enrolled = set(arm["enrolled_unit_ids"])
    allocated = set(arm["allocated_unit_ids"])
    excluded_ids = {item["unit_id"] for item in arm["exclusions"]}
    analyzed = set(arm["analyzed_unit_ids"])
    unknown = set(arm["unknown_analysis_unit_ids"])
    evaluated = set(arm["evaluated_unit_ids"])
    necropsied = set(arm["necropsied_unit_ids"])
    unknown_evaluation = set(arm["unknown_evaluation_unit_ids"])
    not_allocated = sorted(enrolled - allocated)
    excluded_subset = excluded_ids <= allocated
    analyzed_subset = analyzed <= allocated - excluded_ids
    unknown_subset = unknown <= allocated - excluded_ids - analyzed
    disjoint = not (analyzed & excluded_ids) and not (analyzed & unknown) and not (excluded_ids & unknown)
    partition = excluded_subset and analyzed_subset and unknown_subset and disjoint and analyzed | excluded_ids | unknown == allocated
    competing_evaluated_exclusions = {
        unit_id for unit_id in evaluated & excluded_ids
        if units[unit_id]["terminal_disposition"] in {"died", "euthanized_morbid", "lost_to_followup", "withdrawn"}
    }
    evaluation_partition = (
        evaluated <= allocated and unknown_evaluation <= allocated - excluded_ids - evaluated
        and (evaluated & excluded_ids) <= competing_evaluated_exclusions
        and not (evaluated & unknown_evaluation) and not (excluded_ids & unknown_evaluation)
        and evaluated | excluded_ids | unknown_evaluation == allocated
    )
    necropsy_conservation = necropsied <= evaluated
    allocated_rows = [units[unit_id] for unit_id in sorted(allocated)]
    terminal_ids = {
        disposition: sorted(unit_id for unit_id in allocated if units[unit_id]["terminal_disposition"] == disposition)
        for disposition in sorted(TERMINAL_DISPOSITIONS)
    }
    return {
        "arm_id": arm["arm_id"],
        "stratum_id": arm["stratum_id"],
        "cohort_id": arm["cohort_id"],
        "arm_role": _arm_role(arm),
        "exposure_group": arm["exposure_group"],
        "control_kind": arm["control_kind"],
        "enrolled_unit_ids": sorted(enrolled),
        "enrolled_n": len(enrolled),
        "allocated_unit_ids": sorted(allocated),
        "allocated_n": len(allocated),
        "not_allocated_unit_ids": not_allocated,
        "not_allocated_n": len(not_allocated),
        "excluded_entries": arm["exclusions"],
        "excluded_unit_ids": sorted(excluded_ids),
        "excluded_n": len(excluded_ids),
        "analyzed_unit_ids": sorted(analyzed),
        "analyzed_n": len(analyzed),
        "evaluated_unit_ids": sorted(evaluated),
        "evaluated_n": len(evaluated),
        "necropsied_unit_ids": sorted(necropsied),
        "necropsied_n": len(necropsied),
        "unknown_evaluation_unit_ids": sorted(unknown_evaluation),
        "unknown_evaluation_n": len(unknown_evaluation),
        "evaluation_partition_conservation": evaluation_partition,
        "necropsy_subset_conservation": necropsy_conservation,
        "unknown_analysis_unit_ids": sorted(unknown),
        "unknown_analysis_n": len(unknown),
        "allocation_partition_conservation": partition,
        "enrollment_allocation_conservation": enrolled == allocated,
        "terminal_disposition_ids": terminal_ids,
        "terminal_disposition_counts": {disposition: len(terminal_ids[disposition]) for disposition in sorted(TERMINAL_DISPOSITIONS)},
        "terminal_time_missing_unit_ids": sorted(
            unit_id for unit_id in allocated
            if units[unit_id]["terminal_disposition"] in REQUIRING_TERMINAL_TIME and units[unit_id]["terminal_time"] is None
        ),
        "necropsied_true_unit_ids": sorted(unit_id for unit_id in allocated if units[unit_id]["necropsied"] is True),
        "allocated_unit_rows": len(allocated_rows),
    }


def _allocation_issues(
    arm: Mapping[str, Any], units: Mapping[str, Mapping[str, Any]], independence: Mapping[str, Any],
) -> list[tuple[str, str]]:
    issues: list[tuple[str, str]] = []
    row = _allocation_conservation_row(arm, units)
    arm_id = arm["arm_id"]
    if row["not_allocated_n"]:
        issues.append(("enrolled_not_allocated", f"Arm {arm_id} has enrolled units not allocated: {row['not_allocated_unit_ids']}."))
    if not row["allocation_partition_conservation"]:
        issues.append(("allocation_conservation", f"Arm {arm_id} allocated units do not exactly conserve into analyzed/excluded/unknown."))
    if row["unknown_analysis_n"]:
        issues.append(("unresolved_unknown_analysis_units", f"Arm {arm_id} retains unknown analysis units: {row['unknown_analysis_unit_ids']}."))
    allocated_clusters = independence["allocated_independent_component_n"]
    analyzed_clusters = independence["analyzed_independent_component_n"]
    if row["analyzed_n"] < 2 or analyzed_clusters < 2:
        issues.append((
            "analysis_independent_unit_floor",
            f"Arm {arm_id} requires at least two genuinely independent analyzed units/components; found n={row['analyzed_n']} components={analyzed_clusters}.",
        ))
    if row["allocated_n"] < 2 or allocated_clusters < 2:
        issues.append((
            "allocation_independent_unit_floor",
            f"Arm {arm_id} requires at least two genuinely independent allocated units/components; found n={row['allocated_n']} components={allocated_clusters}.",
        ))
    for unit_id in sorted(row["allocated_unit_ids"]):
        unit = units[unit_id]
        if unit["terminal_disposition"] == "unknown":
            issues.append(("unknown_terminal_disposition", f"Arm {arm_id} unit {unit_id} has unknown terminal disposition."))
        elif unit["terminal_disposition"] in REQUIRING_TERMINAL_TIME and unit["terminal_time"] is None:
            issues.append(("terminal_time_missing", f"Arm {arm_id} unit {unit_id} terminal disposition {unit['terminal_disposition']} requires terminal_time."))
        if not unit["assignment_component_ids"]:
            issues.append(("assignment_component_missing", f"Arm {arm_id} unit {unit_id} lacks assignment/husbandry components."))
    return issues


def _cross_arm_alias_issues(
    document: Mapping[str, Any], registries: Mapping[str, Any], budget: _WorkBudget,
) -> list[tuple[str, str]]:
    if document["design_structure"] == "within_unit_crossover":
        return []
    components = {item["component_id"]: item for item in registries["assignment_components"]}
    units = {item["unit_id"]: item for item in registries["units"]}
    work = len(registries["strata"]) * len(registries["arms"])
    for arm in registries["arms"]:
        work += len(arm["allocated_unit_ids"]) + sum(
            len(units[unit_id]["assignment_component_ids"]) for unit_id in arm["allocated_unit_ids"]
        )
    budget.charge_graph(work)
    issues: list[tuple[str, str]] = []
    for stratum in registries["strata"]:
        by_arm_for_component: dict[str, set[str]] = {}
        for arm in registries["arms"]:
            if arm["stratum_id"] != stratum["stratum_id"]:
                continue
            for unit_id in arm["allocated_unit_ids"]:
                for component_id in units[unit_id]["assignment_component_ids"]:
                    component = components[component_id]
                    if component["clusters_units"]:
                        by_arm_for_component.setdefault(component_id, set()).add(arm["arm_id"])
        for component_id, arm_ids in sorted(by_arm_for_component.items()):
            if len(arm_ids) > 1:
                issues.append((
                    "cross_arm_assignment_alias",
                    f"Clustering assignment component {component_id} is shared across arms {sorted(arm_ids)} in stratum {stratum['stratum_id']}.",
                ))
    return issues


def _index_records(records: Sequence[Mapping[str, Any]], id_field: str) -> dict[str, Mapping[str, Any]]:
    return {record[id_field]: record for record in records}


def _charge_work(registries: Mapping[str, Any], budget: _WorkBudget) -> None:
    for domain in EMPIRICAL_DOMAINS:
        candidate_scopes = 0
        for arm in registries["arms"]:
            candidate_scopes += len(_required_keys_for_arm(domain, arm))
        budget.charge_candidates(domain, candidate_scopes)
    arms_by_id = _index_records(registries["arms"], "arm_id")
    for requirement in registries["requirements"]:
        arm = arms_by_id[requirement["arm_id"]]
        budget.charge_required(
            requirement["domain"],
            len(requirement["schedule"]) * len(arm["analyzed_unit_ids"]),
        )


def _build_indexes(registries: Mapping[str, Any], budget: _WorkBudget) -> dict[str, Any]:
    total = sum(
        len(registries[name])
        for name in ("strata", "arms", "assignment_components", "units", "requirements", "assays", "qc_records", "observations", "adverse_records")
    )
    budget.charge_index(total)
    strata = _index_records(registries["strata"], "stratum_id")
    arms = _index_records(registries["arms"], "arm_id")
    components = _index_records(registries["assignment_components"], "component_id")
    units = _index_records(registries["units"], "unit_id")
    requirements = _index_records(registries["requirements"], "requirement_id")
    assays = _index_records(registries["assays"], "assay_id")
    observations = _index_records(registries["observations"], "observation_id")
    adverse = _index_records(registries["adverse_records"], "adverse_id")
    observations_by_key: dict[tuple[str, str, Decimal], list[Mapping[str, Any]]] = {}
    for record in registries["observations"]:
        key = (record["requirement_id"], record["unit_id"], record["scheduled_time"])
        observations_by_key.setdefault(key, []).append(record)
    adverse_by_key: dict[tuple[str, str, Decimal], list[Mapping[str, Any]]] = {}
    for record in registries["adverse_records"]:
        if record["occurrence_kind"] != "protocol_scheduled":
            continue
        key = (record["requirement_id"], record["unit_id"], record["scheduled_time"])
        adverse_by_key.setdefault(key, []).append(record)
    return {
        "strata": strata,
        "arms": arms,
        "assignment_components": components,
        "units": units,
        "requirements": requirements,
        "assays": assays,
        "observations": observations,
        "adverse_records": adverse,
        "observations_by_key": observations_by_key,
        "adverse_by_key": adverse_by_key,
    }


def _design_reporting_issues(document: Mapping[str, Any], registries: Mapping[str, Any]) -> list[tuple[str, str]]:
    report = registries["design_reporting"]
    issues: list[tuple[str, str]] = []
    if not _provenance_is_measured(report):
        issues.append(("design_reporting_provenance_not_measured", "Design/reporting inventory provenance is not measured."))
    if report["sample_size_rationale_status"] != "declared_complete":
        issues.append(("missing_sample_size_rationale", "Sample-size rationale is incomplete; independent-unit floor is never power."))
    if report["allocation_reporting_status"] != "declared_complete":
        issues.append(("missing_allocation_reporting", "Allocation/exclusion/blinding reporting is incomplete."))
    if report["blinding_reporting_status"] != "declared_complete":
        issues.append(("missing_blinding_reporting", "Outcome/pathology/clinical blinding reporting is incomplete."))
    return issues


def _claim_contrast_issues(document: Mapping[str, Any], registries: Mapping[str, Any]) -> list[tuple[str, str]]:
    issues: list[tuple[str, str]] = []
    claim = document["claim_target"]
    support = document["contrast_support"]
    arms = {arm["arm_id"]: arm for arm in registries["arms"]}
    ab_arm_ids = {arm["arm_id"] for arm in registries["arms"] if arm["exposure_group"] == "AB"}
    if {entry["ab_arm_id"] for entry in support["stratum_contrasts"]} != ab_arm_ids:
        issues.append(("contrast_stratum_scope_mismatch", "Exactly one typed contrast must bind every declared AB arm/stratum; no stratum pooling is allowed."))
    for contrast in support["stratum_contrasts"]:
        ab = arms.get(contrast["ab_arm_id"])
        if ab is None or ab["exposure_group"] != "AB":
            issues.append(("contrast_ab_arm_invalid", "Each stratum contrast ab_arm_id must identify its declared AB arm."))
            continue
        bindings = contrast["comparator_bindings"]
        by_role: dict[str, list[Mapping[str, Any]]] = {}
        for binding in bindings:
            arm = arms.get(binding["arm_id"])
            if arm is None or arm["stratum_id"] != ab["stratum_id"]:
                issues.append(("contrast_comparator_scope_mismatch", f"Comparator {binding['arm_id']} is absent or crosses the AB stratum."))
                continue
            role = binding["role"]
            by_role.setdefault(role, []).append(binding)
            if role == "single_A_direct_effect" and arm["exposure_group"] != "A":
                issues.append(("contrast_direct_effect_arm_mismatch", f"Comparator {arm['arm_id']} is not the A-alone direct-effect arm."))
            if role == "single_B_direct_effect" and arm["exposure_group"] != "B":
                issues.append(("contrast_direct_effect_arm_mismatch", f"Comparator {arm['arm_id']} is not the B-alone direct-effect arm."))
            if role in {"negative_object", "unexposed_reference"} and _arm_role(arm) not in {"negative_control", "unexposed_reference"}:
                issues.append(("contrast_negative_object_mismatch", f"Comparator {arm['arm_id']} is not a negative-object/unexposed arm."))
            if role == "dual_control" and _arm_role(arm) not in {"negative_control", "unexposed_reference", "active_comparator"}:
                issues.append(("contrast_dual_control_mismatch", f"Comparator {arm['arm_id']} is not a typed dual-control structure."))
            if role == "active_precipitant" and arm["exposure_group"] not in {"A", "B"} and arm["control_kind"] != "active_comparator":
                issues.append(("active_comparator_label_or_identity_invalid", f"Active comparator {arm['arm_id']} lacks a substantive active exposure identity."))
            shared = arm["exposure_identity"]["shared_background"]
            if not shared["uniform_for_declared_contrast"] or shared != ab["exposure_identity"]["shared_background"]:
                issues.append(("contrast_shared_background_not_uniform", f"Comparator {arm['arm_id']} does not share the exact AB background/vehicle/coformulation/sequence identity."))
        required_roles = {"shared_background"}
        if claim == "added_component_effect":
            required_roles.add("single_A_direct_effect")
        elif claim in {"component_contribution", "interaction_departure"}:
            required_roles.update({"single_A_direct_effect", "single_B_direct_effect"})
            if any(
                _arm_role(arm) in {"negative_control", "unexposed_reference"}
                for arm in registries["arms"] if arm["stratum_id"] == ab["stratum_id"]
            ):
                required_roles.add("negative_object")
            else:
                required_roles.add("dual_control")
        for role in sorted(required_roles):
            if role not in by_role:
                issues.append(("contrast_support_role_missing", f"Claim {claim} lacks exact comparator arm binding for {role} in stratum {ab['stratum_id']}."))
        if claim == "combined_use" and not bindings and not support["direct_effect_rationale"].strip():
            issues.append(("combined_use_rationale_missing", "Combined-use-only inventory requires an explicit no-direct-effect/contrast rationale."))
        if claim == "added_component_effect" and "single_B_direct_effect" in by_role and document["design_structure"] == "parallel_combination_only":
            issues.append(("added_effect_design_mislabeled", "AB-vs-A added-component design cannot claim an uncontrolled B direct-effect factorial contrast."))
    return issues


def _observational_timing_issues(document: Mapping[str, Any], registries: Mapping[str, Any]) -> list[tuple[str, str]]:
    issues: list[tuple[str, str]] = []
    observation = registries["observational_design"]
    if observation is None:
        return issues
    if not observation["depletion_of_susceptibles_handled"]:
        issues.append(("observational_depletion_not_handled", "Observational design requires explicit depletion-of-susceptibles handling."))
    if (observation["design_type"] == "target_trial_emulation") != observation["target_trial_emulation_declared"]:
        issues.append(("observational_target_trial_declaration_mismatch", "Target-trial design type and declared emulation structure disagree."))
    cessation = registries["cessation_design"]
    cessation_time = None if cessation is None else cessation["administration_cessation_time"]
    comparator_anchors = {}
    arms_by_id = {arm["arm_id"]: arm for arm in registries["arms"]}
    for contrast in document["contrast_support"]["stratum_contrasts"]:
        ab = arms_by_id.get(contrast["ab_arm_id"])
        if ab is not None and ab["exposure_window"] is not None:
            for binding in contrast["comparator_bindings"]:
                comparator_anchors[binding["arm_id"]] = ab["exposure_window"]["contrast_anchor_time"]
    for arm in registries["arms"]:
        window = arm["exposure_window"]
        if window is None:
            issues.append(("observational_exposure_window_missing", f"Observational arm {arm['arm_id']} requires an exact exposure/timing window."))
            continue
        group = arm["exposure_group"]
        start = window["start"]
        if window["contrast_anchor_time"] is None:
            issues.append(("observational_contrast_anchor_missing", f"Arm {arm['arm_id']} requires an exact contrast anchor distinct from single-component follow-up when initiation is delayed."))
        if group in {"A", "B", "AB"}:
            component_keys = arm["component_keys"]
            for key in component_keys:
                regimen = registries["regimen"]["components"][key]["schedule"]
                if window[f"{key}_initiation_time"] != regimen["first_time"]:
                    issues.append(("observational_regimen_initiation_mismatch", f"Arm {arm['arm_id']} component {key} initiation does not match exact regimen first time."))
            latest_administration = max(registries["regimen"]["components"][key]["schedule"]["last_time"] for key in component_keys)
            if window["end"] != latest_administration:
                issues.append(("observational_regimen_window_mismatch", f"Arm {arm['arm_id']} exposure-window end does not match exact regimen last administration."))
        if window["followup_start"] != start:
            issues.append(("observational_followup_anchor_mismatch", f"Arm {arm['arm_id']} followup_start must equal its declared index/start anchor."))
        for field in ("time_varying_exposure_assessed", "time_varying_confounding_assessed", "exposure_definition_sensitivity_assessed"):
            if not window[field]:
                issues.append(("observational_time_varying_or_sensitivity_gap", f"Arm {arm['arm_id']} lacks {field}."))
        post = window["time_since_post_cessation_at_start"]
        if cessation_time is not None and start >= cessation_time:
            if post is None or not _exact_difference_equals(start, cessation_time, post):
                issues.append(("observational_post_cessation_clock_mismatch", f"Arm {arm['arm_id']} post-cessation clock is inconsistent."))
        elif post is not None:
            issues.append(("observational_post_cessation_clock_mismatch", f"Arm {arm['arm_id']} declares post-cessation time before cessation."))
        if group == "AB":
            a_init, b_init = window["A_initiation_time"], window["B_initiation_time"]
            if a_init is None or b_init is None:
                issues.append(("observational_initiation_order_missing", f"AB arm {arm['arm_id']} requires both actual component initiation times."))
                continue
            first = min(a_init, b_init)
            coexposure = max(a_init, b_init)
            expected_order = "simultaneous" if a_init == b_init else "A_first" if a_init < b_init else "B_first"
            if (
                window["first_component_time"] != first or window["first_coexposure_time"] != coexposure
                or window["followup_start"] != coexposure or window["contrast_anchor_time"] != coexposure or start != coexposure
                or window["initiation_order"] != expected_order
            ):
                issues.append(("observational_ab_time_zero_invalid", f"AB arm {arm['arm_id']} follow-up must start at actual first coexposure with a consistent initiation order."))
            if (
                window["time_since_first_component_at_start"] is None
                or not _exact_difference_equals(start, first, window["time_since_first_component_at_start"])
                or window["time_since_coexposure_at_start"] != 0
            ):
                issues.append(("observational_exposure_clocks_mismatch", f"AB arm {arm['arm_id']} first-component/coexposure clocks are inconsistent."))
        elif group in {"A", "B"}:
            initiation = window[f"{group}_initiation_time"]
            other = window["B_initiation_time" if group == "A" else "A_initiation_time"]
            if (
                initiation is None or other is not None or window["first_component_time"] != initiation
                or window["first_coexposure_time"] is not None or start != initiation
                or window["initiation_order"] != f"{group}_only" or window["time_since_first_component_at_start"] != 0
                or window["time_since_coexposure_at_start"] is not None
            ):
                issues.append(("observational_single_component_anchor_invalid", f"Arm {arm['arm_id']} single-component initiation/index clocks are inconsistent."))
        else:
            if any(window[field] is not None for field in (
                "A_initiation_time", "B_initiation_time", "first_component_time", "first_coexposure_time",
                "time_since_first_component_at_start", "time_since_coexposure_at_start",
            )) or window["initiation_order"] != "not_applicable":
                issues.append(("observational_unexposed_clock_laundering", f"Unexposed arm {arm['arm_id']} cannot invent component/coexposure clocks."))
        if arm["arm_id"] in comparator_anchors and window["contrast_anchor_time"] != comparator_anchors[arm["arm_id"]]:
            issues.append(("observational_comparator_anchor_mismatch", f"Comparator {arm['arm_id']} contrast index does not align with AB first-coexposure time zero."))
    return issues


def _pk_comparison_issues(document: Mapping[str, Any], registries: Mapping[str, Any]) -> list[tuple[str, str]]:
    issues: list[tuple[str, str]] = []
    arms = {arm["arm_id"]: arm for arm in registries["arms"]}
    requirements = registries["requirements"]
    assays = {assay["assay_id"]: assay for assay in registries["assays"]}
    expected = set()
    for ab in registries["arms"]:
        if ab["exposure_group"] != "AB":
            continue
        for key in ab["component_keys"]:
            for mono in registries["arms"]:
                if mono["stratum_id"] == ab["stratum_id"] and mono["exposure_group"] == key:
                    expected.add((key, mono["arm_id"], ab["arm_id"]))
    seen = set()
    covered_pairs = set()
    for comparison in document["contrast_support"]["pk_comparisons"]:
        key = comparison["component_key"]
        mono = arms.get(comparison["monotherapy_arm_id"])
        combination = arms.get(comparison["combination_arm_id"])
        pair = (key, comparison["monotherapy_arm_id"], comparison["combination_arm_id"])
        identity = (comparison["moiety"], *pair)
        if identity in seen or pair not in expected:
            issues.append(("pk_comparison_component_scope_mismatch", f"PK comparison {comparison['comparison_id']} duplicates the same moiety/component contrast or exceeds declared scope."))
        seen.add(identity)
        covered_pairs.add(pair)
        direction = comparison["direction"]
        object_role = comparison["object_or_precipitant"]
        expected_direction = {"A": "B_to_A", "B": "A_to_B"}[key]
        if direction != expected_direction or object_role != "object":
            issues.append(("pk_direction_object_component_mismatch", f"PK comparison {comparison['comparison_id']} measured component {key} must be the object with direction {expected_direction}; the other component is the precipitant."))
        if mono is None or combination is None or mono["exposure_group"] != key or combination["exposure_group"] != "AB" or mono["stratum_id"] != combination["stratum_id"]:
            issues.append(("pk_comparison_arm_mismatch", f"PK comparison {comparison['comparison_id']} must match {key}-alone to AB in the same stratum."))
            continue
        if comparison["direction"] == "PD":
            issues.append(("pk_direction_mismatch", f"PK comparison {comparison['comparison_id']} cannot use PD direction."))
        for arm in (mono, combination):
            matches = [req for req in requirements if req["arm_id"] == arm["arm_id"] and req["role"] == "pk_toxicokinetic_measurement"]
            if len(matches) != 1:
                issues.append(("pk_comparison_requirement_missing", f"PK comparison {comparison['comparison_id']} lacks one PK requirement in arm {arm['arm_id']}."))
                continue
            requirement = matches[0]
            assay = assays[requirement["assay_id"]]
            times = [entry["time"] for entry in requirement["schedule"]]
            if times != comparison["sampling_times"] or assay["matrix"] != comparison["matrix"] or assay["compartment"] != comparison["compartment"]:
                issues.append(("pk_comparison_sampling_matrix_mismatch", f"PK comparison {comparison['comparison_id']} sampling time/matrix/compartment does not match arm {arm['arm_id']}."))
            if comparison["moiety"] not in assay["measured_moieties"]:
                issues.append(("pk_comparison_moiety_assay_mismatch", f"PK comparison {comparison['comparison_id']} moiety is not covered by arm {arm['arm_id']} assay."))
            if len(requirement["schedule"]) == 1 and requirement["schedule"][0]["phase"] == "baseline":
                issues.append(("d2_overlap_baseline_only", f"PK comparison {comparison['comparison_id']} cannot be satisfied by baseline-only records."))
    for key, mono_id, ab_id in sorted(expected - covered_pairs):
        issues.append(("pk_same_component_comparison_missing", f"AB arm {ab_id} component {key} lacks matched monotherapy arm {mono_id} exposure comparison."))
    if document["claim_target"] == "interaction_departure":
        dual_control_strata = {
            arms[contrast["ab_arm_id"]]["stratum_id"]
            for contrast in document["contrast_support"]["stratum_contrasts"]
            if contrast["ab_arm_id"] in arms and any(binding["role"] == "dual_control" for binding in contrast["comparator_bindings"])
        }
        for ab in registries["arms"]:
            if ab["exposure_group"] != "AB":
                continue
            roles = {_arm_role(arm) for arm in registries["arms"] if arm["stratum_id"] == ab["stratum_id"]}
            if not {"single_A", "single_B"}.issubset(roles) or (
                not roles.intersection({"negative_control", "unexposed_reference"}) and ab["stratum_id"] not in dual_control_strata
            ):
                issues.append(("pd_direct_effect_controls_missing", f"PD interaction in stratum {ab['stratum_id']} lacks A/B direct effects and negative/dual controls."))
    return issues


def _d1_specific_issues(
    document: Mapping[str, Any], registries: Mapping[str, Any], independence_by_arm: Mapping[str, Mapping[str, Any]],
    budget: _WorkBudget,
) -> list[tuple[str, str]]:
    issues: list[tuple[str, str]] = []
    design_class = document["design_class"]
    structure = document["design_structure"]
    arms = registries["arms"]
    strata = registries["strata"]
    units = _index_records(registries["units"], "unit_id")
    if not strata or not arms:
        issues.append(("no_declared_native_arms_or_strata", "D1 requires declared native strata and arms; empty structure cannot establish attribution."))
        return issues
    issues.extend(_design_reporting_issues(document, registries))
    claim = document["claim_target"]
    arms_by_id = {arm["arm_id"]: arm for arm in arms}
    dual_control_strata = {
        arms_by_id[contrast["ab_arm_id"]]["stratum_id"]
        for contrast in document["contrast_support"]["stratum_contrasts"]
        if contrast["ab_arm_id"] in arms_by_id and any(binding["role"] == "dual_control" for binding in contrast["comparator_bindings"])
    }
    dual_control_declared = len(dual_control_strata) == len(strata)
    if design_class in ("animal_in_vivo", "human_interventional"):
        if claim in {"component_contribution", "interaction_departure"} and structure not in ATTRIBUTING_EXPERIMENTAL_STRUCTURES and not dual_control_declared:
            issues.append((
                "design_structure_not_component_attributing",
                f"Design structure {structure} is visible but insufficient for {claim}; use full factorial/crossover or explicit direct-effect/dual-control contrast support.",
            ))
    elif design_class == "human_observational":
        if structure != "observational_exposure_groups":
            issues.append(("observational_design_structure_invalid", "Human observational claims require design_structure=observational_exposure_groups."))
    issues.extend(_claim_contrast_issues(document, registries))
    if design_class == "human_observational":
        issues.extend(_observational_timing_issues(document, registries))
    observation = registries["observational_design"]
    if design_class == "human_observational" and observation is not None:
        if not observation["new_user_or_incident"]:
            if observation["design_type"] in {"incident_new_user_cohort", "new_user_active_comparator_cohort"}:
                issues.append(("observational_new_user_design_contradiction", "Incident/new-user design type contradicts new_user_or_incident=false."))
            elif observation["design_type"] not in EXPLICIT_NON_INCIDENT_DESIGNS:
                issues.append(("observational_new_user_design_not_declared", "Human observational design must be incident/new-user or explicitly declared as a native design."))
        if not observation["adherence_assessed"]:
            issues.append(("observational_adherence_not_assessed", "Human observational design requires an adherence field/method."))
        if not observation["cointervention_assessed"]:
            issues.append(("observational_cointervention_not_assessed", "Human observational design requires a cointervention field/method."))
        if not observation["confounding_control_assessed"]:
            issues.append(("observational_confounding_not_handled", "Human observational design requires confounding-control fields/method."))
        if not observation["immortal_time_bias_handled"]:
            issues.append(("observational_immortal_time_not_handled", "Human observational design requires immortal-time-bias handling fields/method."))
    for stratum in strata:
        stratum_arms = [arm for arm in arms if arm["stratum_id"] == stratum["stratum_id"]]
        roles = {_arm_role(arm) for arm in stratum_arms}
        if claim == "combined_use":
            required_roles = {"combination_AB"}
        elif claim == "added_component_effect":
            required_roles = {"single_A", "combination_AB"}
        else:
            required_roles = {"single_A", "single_B", "combination_AB"}
            if stratum["stratum_id"] not in dual_control_strata:
                required_roles.add("unexposed_reference" if design_class == "human_observational" else "negative_control")
        for role in sorted(required_roles):
            if role not in roles:
                issues.append((
                    "required_arm_role_missing",
                    f"Stratum {stratum['stratum_id']} lacks required {role} arm for typed claim {claim}; alternative designs remain insufficient for claims they cannot support.",
                ))
        for arm in stratum_arms:
            if design_class == "human_observational" and arm["exposure_window"] is None:
                issues.append(("observational_exposure_window_missing", f"Observational arm {arm['arm_id']} requires an exact exposure window."))
            arm_ind = independence_by_arm.get(arm["arm_id"])
            if arm_ind is None:
                continue
            issues.extend(_allocation_issues(arm, units, arm_ind))
    issues.extend(_cross_arm_alias_issues(document, registries, budget))
    if structure == "within_unit_crossover":
        cessation = registries["cessation_design"]
        if cessation is not None and (
            cessation["exposure_persistence"]["state"] in PERSISTENT_STATES
            or cessation["edit_persistence"]["state"] == "persistent"
            or "persistent" in {
                cessation["downstream_persistence"]["clone_state"], cessation["downstream_persistence"]["lesion_state"]
            }
        ):
            issues.append(("persistent_subject_crossover_invalid", "Persistent edited/exposed subjects are not naive crossover units; use a valid non-crossover path."))
        crossover = registries["within_unit_design"]
        if crossover is None:
            issues.append(("within_unit_design_missing", "within_unit_crossover requires an explicit within_unit_design declaration."))
        else:
            if crossover["washout_time"] <= 0:
                issues.append(("zero_washout_declared", "Within-unit crossover requires a positive declared washout_time between periods."))
            if not crossover["carryover_assessed"]:
                issues.append(("carryover_not_assessed", "Within-unit crossover requires declared carryover assessment; period/carryover laundering is insufficient."))
            for stratum in strata:
                stratum_arms = sorted(
                    [arm for arm in arms if arm["stratum_id"] == stratum["stratum_id"]],
                    key=lambda arm: (arm["period_index"] if arm["period_index"] is not None else 10 ** 9, arm["arm_id"]),
                )
                if any(arm["period_index"] is None or arm["period_start"] is None or arm["period_end"] is None for arm in stratum_arms):
                    issues.append(("crossover_period_incomplete", f"Stratum {stratum['stratum_id']} crossover arms require complete period identities."))
                    continue
                labels = [_arm_period_label(arm) for arm in stratum_arms]
                if labels != crossover["period_order"]:
                    issues.append((
                        "crossover_period_order_mismatch",
                        f"Stratum {stratum['stratum_id']} period order {labels} does not match declared {crossover['period_order']}.",
                    ))
                for previous, current in zip(stratum_arms, stratum_arms[1:], strict=False):
                    if not _exact_ge_gap(current["period_start"], previous["period_end"], crossover["washout_time"]):
                        issues.append((
                            "crossover_washout_violation",
                            f"Stratum {stratum['stratum_id']} period {current['arm_id']} starts before prior period plus washout_time.",
                        ))
                common_allocated = None
                common_analyzed = None
                for arm in stratum_arms:
                    allocated = set(arm["allocated_unit_ids"])
                    analyzed = set(arm["analyzed_unit_ids"])
                    common_allocated = allocated if common_allocated is None else common_allocated & allocated
                    common_analyzed = analyzed if common_analyzed is None else common_analyzed & analyzed
                common_allocated = sorted(common_allocated or set())
                common_analyzed = sorted(common_analyzed or set())
                if len(common_analyzed) < 2:
                    issues.append((
                        "crossover_common_unit_floor",
                        f"Stratum {stratum['stratum_id']} within-unit design requires at least two common analyzed units across all arms; found {len(common_analyzed)}.",
                    ))
                elif stratum_arms:
                    cluster_map = independence_by_arm[stratum_arms[0]["arm_id"]]["unit_cluster_ids"]
                    clusters = {cluster_map.get(unit_id, f"cluster:{unit_id}") for unit_id in common_analyzed}
                    if len(clusters) < 2:
                        issues.append((
                            "crossover_independent_unit_floor",
                            f"Stratum {stratum['stratum_id']} crossover common units must span two independent components; found {len(clusters)}.",
                        ))
    return issues


def _d3_specific_issues(document: Mapping[str, Any], registries: Mapping[str, Any]) -> list[tuple[str, str]]:
    issues: list[tuple[str, str]] = []
    arms = registries["arms"]
    strata = registries["strata"]
    units = _index_records(registries["units"], "unit_id")
    arms_by_id = {arm["arm_id"]: arm for arm in arms}
    dual_control_strata = {
        arms_by_id[contrast["ab_arm_id"]]["stratum_id"]
        for contrast in document["contrast_support"]["stratum_contrasts"]
        if contrast["ab_arm_id"] in arms_by_id and any(binding["role"] == "dual_control" for binding in contrast["comparator_bindings"])
    }
    for stratum in strata:
        stratum_arms = [arm for arm in arms if arm["stratum_id"] == stratum["stratum_id"]]
        roles = {_arm_role(arm) for arm in stratum_arms}
        if document["model_class"] == "animal" and "positive_hazard_control" not in roles:
            issues.append((
                "positive_hazard_control_missing",
                f"Stratum {stratum['stratum_id']} animal D3 requires a declared positive-hazard control; this is not a universal human observational requirement.",
            ))
        observational_alternative = (
            document["design_class"] == "human_observational"
            and document["claim_target"] in {"combined_use", "added_component_effect"}
            and bool(roles.intersection({"single_A", "active_comparator"}))
        )
        if "negative_control" not in roles and "unexposed_reference" not in roles and not observational_alternative and stratum["stratum_id"] not in dual_control_strata:
            issues.append(("negative_control_missing", f"Stratum {stratum['stratum_id']} D3 requires a negative/unexposed control or a declared claim-appropriate active/direct-effect/dual-control alternative."))
    for arm in arms:
        arm_id = arm["arm_id"]
        allocated = set(arm["allocated_unit_ids"])
        evaluated = set(arm["evaluated_unit_ids"])
        necropsied = set(arm["necropsied_unit_ids"])
        row = _allocation_conservation_row(arm, units)
        if not row["evaluation_partition_conservation"] or not row["necropsy_subset_conservation"]:
            issues.append(("d3_evaluation_denominator_conservation", f"Arm {arm_id} allocated/evaluated/excluded/unknown/necropsied denominators are not conserved."))
        if evaluated != allocated:
            issues.append(("d3_competing_loss_excluded", f"Arm {arm_id} has allocated units absent from evaluation; competing death/loss cannot disappear through exclusions."))
        if document["model_class"] == "animal" and necropsied != evaluated:
            issues.append(("d3_necropsy_denominator_mismatch", f"Animal arm {arm_id} requires necropsy for every evaluated allocated organism."))
        if document["model_class"] == "human" and necropsied:
            issues.append(("human_necropsy_fabricated", f"Human arm {arm_id} cannot invent necropsy denominators."))
        for unit_id in sorted(allocated):
            disposition = units[unit_id]["terminal_disposition"]
            if disposition in {"died", "euthanized_morbid", "lost_to_followup", "withdrawn", "unknown"} and unit_id not in evaluated:
                issues.append(("d3_competing_loss_excluded", f"Arm {arm_id} competing loss {unit_id} is not retained in evaluated pathology accounting."))
    pathology_by_key: dict[tuple[str, str, Decimal], list[Mapping[str, Any]]] = {}
    tumor_by_key: dict[tuple[str, str, Decimal], list[Mapping[str, Any]]] = {}
    requirement_roles = {item["requirement_id"]: item["role"] for item in registries["requirements"] if item["domain"] == D3}
    for observation in registries["observations"]:
        if observation["domain"] != D3:
            continue
        role = requirement_roles[observation["requirement_id"]]
        key = (observation["arm_id"], observation["unit_id"], observation["scheduled_time"])
        if role == "tumor_incidence_latency_multiplicity":
            tumor_by_key.setdefault(key, []).append(observation)
        elif role == "blinded_multi_organ_pathology_metastasis_and_cause":
            pathology_by_key.setdefault(key, []).append(observation)
    for key, tumors in tumor_by_key.items():
        pathology = pathology_by_key.get(key, [])
        if len(tumors) != 1 or len(pathology) != 1:
            issues.append(("d3_pathology_cross_role_missing", f"Tumor/pathology cross-role confirmation is not one-to-one at {key}."))
            continue
        tumor, confirmed = tumors[0], pathology[0]
        if (
            tumor["detection_status"] != confirmed["detection_status"]
            or tumor["pathology_confirmation_status"] != confirmed["pathology_confirmation_status"]
            or tumor["organism_incidence_status"] != confirmed["organism_incidence_status"]
            or tumor["disease_temporality"] != confirmed["disease_temporality"]
            or tumor["baseline_prevalence_status"] != confirmed["baseline_prevalence_status"]
        ):
            issues.append(("d3_pathology_cross_role_inconsistent", f"Tumor incidence/multiplicity and blinded pathology disagree at {key}."))
    return issues


def _d4_specific_issues(document: Mapping[str, Any], registries: Mapping[str, Any]) -> list[tuple[str, str]]:
    issues: list[tuple[str, str]] = []
    scope = document["research_scope"]["adverse_outcome_scope"]
    populated_categories = {record["category"] for record in registries["adverse_records"]}
    for category in scope:
        if category in ADVERSE_CATEGORIES and not scope[category]["applicable"]:
            issues.append((
                "adverse_category_not_applicable",
                f"Fixed core adverse category {category} is marked not applicable; declared additions cannot weaken the core.",
            ))
        if category in populated_categories and not scope[category]["applicable"]:
            issues.append((
                "populated_domain_marked_not_applicable",
                f"Adverse category {category} has populated records while marked not applicable.",
            ))
    return issues


def _d5_cessation_issues(
    document: Mapping[str, Any], registries: Mapping[str, Any], allocation_rows: Sequence[Mapping[str, Any]],
) -> list[tuple[str, str]]:
    issues: list[tuple[str, str]] = []
    cessation = registries["cessation_design"]
    maximum = document["maximum_followup"]
    if cessation is None:
        return [("missing_cessation_design", "D5 requires an explicit cessation_design; single administration or permanent editing never exempts surveillance.")]
    if not _provenance_is_measured(cessation):
        issues.append(("nonmeasured_provenance", "Cessation design provenance is not measured."))
    if cessation["administration_cessation_status"] != "closed":
        issues.append(("cessation_not_closed", f"Administration cessation status is {cessation['administration_cessation_status']}; actual cessation is required."))
    cessation_time = cessation["administration_cessation_time"]
    if cessation_time is None or cessation_time <= 0:
        issues.append(("cessation_time_missing", "D5 requires a positive exact administration cessation time."))
    component_cessation_times = []
    for key in ("A", "B"):
        component = cessation["component_administration_cessation"][key]
        schedule = registries["regimen"]["components"][key]["schedule"]
        if component["last_administration_time"] != schedule["last_time"]:
            issues.append(("component_last_administration_mismatch", f"Component {key} last administration does not exactly match its regimen."))
        if component["cessation_time"] is None or component["cessation_time"] < schedule["last_time"]:
            issues.append(("component_cessation_before_last_administration", f"Component {key} cessation must follow its last administration."))
        else:
            component_cessation_times.append(component["cessation_time"])
        if component["status"] != "closed":
            issues.append(("component_cessation_not_closed", f"Component {key} administration cessation is not closed."))
    if component_cessation_times and (cessation_time is None or cessation_time != max(component_cessation_times)):
        issues.append(("administration_cessation_component_mismatch", "Global administration cessation must equal the latest per-component cessation."))
    for key in ("editor", "vector"):
        activity = cessation["biological_activity_cessation"][key]
        if activity["state"] == "ceased" and activity["cessation_time"] is None:
            issues.append(("biological_activity_cessation_time_missing", f"{key} ceased activity requires an exact cessation time."))
        if activity["state"] == "persistent" and activity["cessation_time"] is not None:
            issues.append(("biological_activity_persistence_contradiction", f"{key} persistent activity cannot declare activity cessation."))
        if activity["state"] == "unknown":
            issues.append(("biological_activity_cessation_unknown", f"{key} activity cessation is unknown."))
    if any(activity["state"] == "persistent" for activity in cessation["biological_activity_cessation"].values()) and cessation["exposure_persistence"]["state"] not in PERSISTENT_STATES:
        issues.append(("activity_exposure_persistence_mismatch", "Persistent editor/vector activity cannot be relabeled as no persistent exposure."))
    edit = cessation["edit_persistence"]
    downstream = cessation["downstream_persistence"]
    if not edit["measured"] or not downstream["measured"]:
        issues.append(("edit_or_downstream_persistence_not_measured", "Edit and downstream clone/lesion persistence require separate measured declarations."))
    for state, label in ((edit, "edit"), (downstream, "downstream")):
        state_values = [state["state"]] if label == "edit" else [state["clone_state"], state["lesion_state"]]
        if "unknown" in state_values:
            issues.append(("persistence_state_unknown", f"{label} persistence is unknown."))
        if any(value == "persistent" for value in state_values) and not state["persistent_unit_ids"]:
            issues.append(("persistent_unit_identity_missing", f"{label} persistent state requires exact persistent unit IDs."))
        if not any(value == "persistent" for value in state_values) and state["persistent_unit_ids"]:
            issues.append(("persistence_unit_contradiction", f"{label} nonpersistent state cannot carry persistent unit IDs."))
    expected_dependence = "concurrent_active" if registries["regimen"]["overlap"]["relation"] in {"concurrent_full", "concurrent_partial"} else "sequential_state_dependent"
    if cessation["exposure_state_dependence"] != expected_dependence:
        issues.append(("exposure_state_dependence_mismatch", "Concurrent-active versus sequential state-dependent exposure does not match regimen overlap."))
    persistence = cessation["exposure_persistence"]
    if not persistence["measured"]:
        issues.append(("persistence_not_measured", "Exposure persistence state must be measured; persistent editor/vector/depot states remain distinct from cessation."))
    if persistence["state"] == "unknown":
        issues.append(("persistence_state_unknown", "Exposure persistence state is unknown; unknown cannot be treated as cleared."))
    if persistence["state"] in PERSISTENT_STATES and not persistence["persistent_agent_ids"]:
        issues.append(("persistent_agent_identity_missing", "Persistent exposure state requires named persistent_agent_ids."))
    if persistence["state"] == "no_persistent_exposure" and persistence["persistent_agent_ids"]:
        issues.append(("persistence_state_contradiction", "no_persistent_exposure contradicts nonempty persistent_agent_ids."))
    if edit["state"] == "persistent" and persistence["state"] not in PERSISTENT_STATES:
        issues.append(("edit_exposure_persistence_mismatch", "Persistent edited subjects cannot be relabeled as having no persistent exposure."))
    if cessation["washout_time"] is None:
        issues.append(("washout_not_declared", "D5 requires declared washout_time (no universal duration is invented)."))
    post_horizon = cessation["post_cessation_horizon"]
    late_horizon = cessation["late_onset_horizon"]
    if cessation_time is not None:
        if post_horizon is None or post_horizon <= cessation_time:
            issues.append(("post_cessation_horizon_invalid", "post_cessation_horizon must be declared and strictly after cessation_time."))
        if late_horizon is None or late_horizon <= cessation_time:
            issues.append(("late_onset_horizon_invalid", "late_onset_horizon must be declared and strictly after cessation_time."))
    if post_horizon is not None and post_horizon > maximum:
        issues.append(("post_horizon_exceeds_followup", "post_cessation_horizon exceeds maximum_followup."))
    if late_horizon is not None and late_horizon > maximum:
        issues.append(("late_horizon_exceeds_followup", "late_onset_horizon exceeds maximum_followup."))
    post_times = cessation["post_cessation_measurement_times"]
    if len(post_times) < 2:
        issues.append(("repeated_post_cessation_times_missing", "D5 requires at least two declared post-cessation measurement times."))
    if cessation_time is not None:
        if any(time <= cessation_time for time in post_times):
            issues.append(("post_cessation_times_invalid", "post_cessation_measurement_times must follow cessation_time."))
    if post_horizon is not None and any(time > post_horizon for time in post_times):
        issues.append(("post_cessation_times_invalid", "post_cessation_measurement_times exceed post_cessation_horizon."))
    rechallenge = cessation["rechallenge"]
    all_analyzed = {unit_id for arm in registries["arms"] for unit_id in arm["analyzed_unit_ids"]}
    all_allocated = {unit_id for arm in registries["arms"] for unit_id in arm["allocated_unit_ids"]}
    units = _index_records(registries["units"], "unit_id")
    for field in ("treatment_discontinuation_unit_ids", "study_withdrawal_unit_ids", "all_cause_death_unit_ids", "post_discontinuation_event_unit_ids"):
        if set(cessation[field]) - all_allocated:
            issues.append(("cessation_unit_scope_mismatch", f"D5 {field} contains units outside allocated native scope."))
    withdrawn = {unit_id for unit_id, unit in units.items() if unit["terminal_disposition"] == "withdrawn"}
    if set(cessation["study_withdrawal_unit_ids"]) != withdrawn:
        issues.append(("study_withdrawal_denominator_mismatch", "Study withdrawal is separate from treatment discontinuation and must exactly mirror withdrawn units."))
    deaths = {unit_id for unit_id, unit in units.items() if unit["terminal_disposition"] in {"died", "euthanized_morbid"}}
    if set(cessation["all_cause_death_unit_ids"]) != deaths:
        issues.append(("all_cause_death_denominator_mismatch", "All-cause deaths must exactly mirror native terminal death dispositions."))
    post_event_units = {
        record["unit_id"] for record in registries["adverse_records"]
        if record["ascertainment_window"] == "post_discontinuation" and record["status"] == "measured"
    }
    if set(cessation["post_discontinuation_event_unit_ids"]) != post_event_units:
        issues.append(("post_discontinuation_event_denominator_mismatch", "D5 post-discontinuation event units must exactly mirror D4 post-discontinuation occurrences."))
    persistent_units = set(edit["persistent_unit_ids"]) | set(downstream["persistent_unit_ids"])
    if persistent_units - all_analyzed:
        issues.append(("persistent_unit_scope_mismatch", "Persistent unit IDs must remain inside analyzed native scope."))
    for arm in registries["arms"]:
        if arm["role_applicability"]["D5"]["late_onset_surveillance"]["applicable"] is not True:
            issues.append(("late_surveillance_not_applicable", f"Arm {arm['arm_id']} cannot N/A mandatory late surveillance, including for permanent editors."))
    if rechallenge is None:
        issues.append(("rechallenge_not_declared", "D5 requires a declared rechallenge design or an explicit persistent-editor N/A rationale."))
    elif not rechallenge["applicable"]:
        if not persistent_units and persistence["state"] not in PERSISTENT_STATES:
            issues.append(("rechallenge_not_applicable_without_persistence", "Rechallenge N/A requires a persistent-editor/vector rationale; it cannot erase an ordinary research package."))
        if (
            rechallenge["rechallenge_time"] is not None or rechallenge["horizon"] is not None
            or rechallenge["eligible_unit_ids"] or rechallenge["naive_unit_ids"]
            or rechallenge["washout_complete"] or rechallenge["persistence_aware_validity"]
        ):
            issues.append(("rechallenge_na_laundering", "N/A rechallenge requires null times, empty eligibility, and false washout/validity flags."))
        for arm in registries["arms"]:
            if arm["role_applicability"]["D5"]["rechallenge_response"]["applicable"]:
                issues.append(("rechallenge_applicability_mismatch", f"Arm {arm['arm_id']} requires rechallenge while the design is N/A."))
    else:
        rechallenge_time = rechallenge["rechallenge_time"]
        horizon = rechallenge["horizon"]
        if rechallenge_time is None or horizon is None:
            issues.append(("rechallenge_not_declared", "Applicable rechallenge requires exact time and horizon."))
        else:
            if cessation_time is not None and rechallenge_time <= cessation_time:
                issues.append(("rechallenge_schedule_invalid", "Rechallenge time must follow cessation_time."))
            if cessation_time is not None and cessation["washout_time"] is not None and not _exact_ge_gap(
                rechallenge_time, cessation_time, cessation["washout_time"]
            ):
                issues.append(("rechallenge_washout_incomplete", "Rechallenge begins before declared washout completion."))
            if horizon <= rechallenge_time:
                issues.append(("rechallenge_schedule_invalid", "Rechallenge horizon must exceed rechallenge_time."))
            if horizon > maximum:
                issues.append(("rechallenge_schedule_invalid", "Rechallenge horizon exceeds maximum_followup."))
        eligible = set(rechallenge["eligible_unit_ids"])
        naive = set(rechallenge["naive_unit_ids"])
        if eligible != naive or eligible != all_analyzed - persistent_units:
            issues.append(("rechallenge_naive_unit_mismatch", "Only eligible nonpersistent naive units may enter rechallenge; persistent edited subjects are not naive."))
        if not rechallenge["washout_complete"] or not rechallenge["persistence_aware_validity"]:
            issues.append(("rechallenge_persistence_validity_missing", "Applicable rechallenge requires washout completion and persistence-aware validity."))
        for arm in registries["arms"]:
            if arm["role_applicability"]["D5"]["rechallenge_response"]["applicable"] is not True:
                issues.append(("rechallenge_applicability_mismatch", f"Arm {arm['arm_id']} cannot N/A applicable rechallenge requirements."))
    for row in allocation_rows:
        if row["terminal_time_missing_unit_ids"] or row["terminal_disposition_ids"]["unknown"]:
            issues.append((
                "terminal_disposition_mirror_incomplete",
                f"D5 terminal/survival mirror for arm {row['arm_id']} has missing terminal disposition or terminal time.",
            ))
    return issues


def _context_provenance_issues(document: Mapping[str, Any], registries: Mapping[str, Any]) -> list[tuple[str, str]]:
    issues: list[tuple[str, str]] = []
    records: list[tuple[str, Any]] = [
        ("dataset", document["provenance"]),
        ("regimen", registries["regimen"]["provenance"]),
        ("regimen.overlap", registries["regimen"]["overlap"]["provenance"]),
        ("design_reporting", registries["design_reporting"]["provenance"]),
    ]
    for component_key in ("A", "B"):
        records.append((f"regimen.components.{component_key}", registries["regimen"]["components"][component_key]["provenance"]))
    if registries["observational_design"] is not None:
        records.append(("observational_design", registries["observational_design"]["provenance"]))
    if registries["within_unit_design"] is not None:
        records.append(("within_unit_design", registries["within_unit_design"]["provenance"]))
    if registries["cessation_design"] is not None:
        records.append(("cessation_design", registries["cessation_design"]["provenance"]))
        if registries["cessation_design"]["rechallenge"] is not None:
            records.append(("cessation_design.rechallenge", registries["cessation_design"]["rechallenge"]["provenance"]))
    for name, key in (
        ("strata", "stratum_id"), ("arms", "arm_id"), ("assignment_components", "component_id"), ("units", "unit_id"),
    ):
        for record in registries[name]:
            records.append((f"{name}.{record[key]}", record["provenance"]))
    for label, record in records:
        if record.get("record_kind") != "measured":
            issues.append(("nonmeasured_provenance", f"{label} provenance is not measured; declared measured evidence cannot be laundered."))
    return issues


def _requirement_identity_key(requirement: Mapping[str, Any]) -> tuple[str, str, str, str | None]:
    return (requirement["arm_id"], requirement["stratum_id"], requirement["role"], requirement["component_key"])


def _domain_gate(
    domain: str, document: Mapping[str, Any], registries: Mapping[str, Any], indexes: Mapping[str, Any],
    independence_by_arm: Mapping[str, Mapping[str, Any]], req_base_issues: Mapping[str, list[tuple[str, str]]],
    observation_issue_map: Mapping[str, list[tuple[str, str]]], adverse_issue_map: Mapping[str, list[tuple[str, str]]],
    allocation_rows: Sequence[Mapping[str, Any]], budget: _WorkBudget,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    key = DOMAIN_LEDGER_KEYS[domain]
    code = next(code for code, value in DOMAIN_CODES.items() if value == domain)
    entry = registries["evidence_ledger"][key]
    applicability = document["research_scope"]["domain_applicability"][code]
    arms = registries["arms"]
    strata = registries["strata"]
    domain_requirements = [item for item in registries["requirements"] if item["domain"] == domain]
    domain_observations = [item for item in registries["observations"] if item["domain"] == domain]
    domain_adverse = [item for item in registries["adverse_records"] if item["domain"] == domain]
    populated = bool(domain_requirements or domain_observations or domain_adverse)
    native_eligible_design = (
        document["model_class"] in NATIVE_MODEL_CLASSES
        and document["design_class"] in NATIVE_DESIGN_CLASSES
    )
    issues, gaps = _Issues(budget), _Gaps()
    if not native_eligible_design:
        issues.add(
            "non_native_model_or_design_ineligible",
            f"{domain} non-native/ex-vivo/organoid/plant/in-silico/model records are inventoried but cannot satisfy native eligible gates.",
        )
    issues.extend(_context_provenance_issues(document, registries))
    if not applicability["applicable"]:
        if code in CORE_CODES:
            issues.add("core_domain_not_applicable", f"{domain} is a core ordered domain and cannot be marked not applicable; all five domains are noncompensating.")
        if populated or entry["status"] != "not_assessed" or entry["arm_ids"] or entry["stratum_ids"] or entry["required_requirement_ids"]:
            issues.add("populated_domain_marked_not_applicable", f"{domain} has populated/declared evidence while marked not applicable; retrospective N/A cannot hide records.")
        if not native_eligible_design:
            status = "ineligible"
        elif not populated and entry["status"] == "not_assessed":
            status = "not_assessed"
        else:
            status = "insufficient"
        gate = {
            "domain": domain,
            "domain_code": code,
            "applicable": False,
            "evidence_status": status,
            "gate_passed_for_research_evidence": False,
            "blocking_codes": sorted(issues.codes),
            "blocking_reasons": sorted(issues.reasons),
            "limitations": entry["limitations"],
            "applicability": applicability,
        }
        summary = {
            "domain": domain, "domain_code": code, "applicable": False,
            "requirement_rows": [], "missing_role_slots": [], "positive_detection_record_ids": [],
            "negative_or_zero_detection_record_ids": [], "below_lod_or_loq_record_ids": [], "unknown_or_nonmeasured_record_ids": [],
            "measured_record_ids": [], "rechallenge_context_only_record_ids": [], "adverse_outcome_counts": {}, "adverse_occurrence_counts": {},
            "unexpected_or_additional_adverse_record_ids": [], "scheduled_coverage_record_ids": [], "terminal_disposition_mirror_by_arm": [],
            "required_role_slot_count": 0, "fulfilled_role_slot_count": 0,
            **gaps.payload(),
        }
        return gate, summary, {"required_combinations": 0, "candidate_scopes": 0, "blocking_reasons": len(gate["blocking_reasons"])}

    if not arms or not strata:
        issues.add("no_declared_native_arms_or_strata", f"{domain} requires declared native arms and strata; empty structure cannot pass.")
    arm_ids = {item["arm_id"] for item in arms}
    stratum_ids = {item["stratum_id"] for item in strata}
    if set(applicability["arm_ids"]) != arm_ids or set(applicability["stratum_ids"]) != stratum_ids:
        issues.add(
            "domain_scope_mismatch",
            f"{domain} applicability arm/stratum scope does not exactly cover all declared arms/strata; no arm/stratum can be omitted.",
        )
    if not _provenance_is_measured(entry):
        issues.add("nonmeasured_provenance", f"{domain} ledger provenance is not measured.")
    if not entry["requirements_prespecified"]:
        issues.add("requirements_not_prespecified", f"{domain} requirements are not prespecified.")
    if entry["status"] != "sufficient_for_research_evidence":
        issues.add("domain_not_declared_sufficient", f"{domain} declared ledger status is {entry['status']}; incomplete evidence cannot be promoted.")
    domain_requirement_ids = {item["requirement_id"] for item in domain_requirements}
    if set(entry["required_requirement_ids"]) != domain_requirement_ids:
        issues.add("ledger_requirement_scope_mismatch", f"{domain} ledger requirement IDs do not exactly match domain requirements.")
    if set(entry["arm_ids"]) != arm_ids or set(entry["stratum_ids"]) != stratum_ids:
        issues.add("ledger_arm_scope_mismatch", f"{domain} ledger arm/stratum scope does not exactly match declared scope.")

    if domain == D1:
        issues.extend(_d1_specific_issues(document, registries, independence_by_arm, budget))
    elif domain == D2:
        issues.extend(_pk_comparison_issues(document, registries))
    elif domain == D3:
        issues.extend(_d3_specific_issues(document, registries))
    elif domain == D4:
        issues.extend(_d4_specific_issues(document, registries))
    elif domain == D5:
        issues.extend(_d5_cessation_issues(document, registries, allocation_rows))

    for arm in arms:
        if domain == D1:
            continue
        applicability_by_role = arm["role_applicability"][code]
        if not any(slot["applicable"] for slot in applicability_by_role.values()):
            issues.add("domain_role_applicability_empty", f"Arm {arm['arm_id']} cannot N/A every {code} role; at least one core-domain slot must remain applicable.")
        if domain == D2 and document["claim_target"] == "interaction_departure" and arm["component_keys"] and not applicability_by_role["pd_target_engagement_measurement"]["applicable"]:
            issues.add("interaction_pd_role_not_applicable", f"Arm {arm['arm_id']} cannot N/A PD target engagement for interaction_departure.")
    expected_by_arm = {
        arm["arm_id"]: _required_keys_for_arm(domain, arm)
        for arm in arms
    }
    requirements_by_key: dict[tuple[str, str, str, str | None], list[Mapping[str, Any]]] = {}
    for requirement in domain_requirements:
        requirements_by_key.setdefault(_requirement_identity_key(requirement), []).append(requirement)

    requirement_rows: list[dict[str, Any]] = []
    missing_role_slots: list[dict[str, Any]] = []
    fulfilled_slot_count = 0
    common_completer_map: dict[str, list[str]] = {}
    used_requirement_ids: set[str] = set()
    processed_expected = set()

    def process_requirement(
        requirement: Mapping[str, Any], arm: Mapping[str, Any], duplicate_key: bool = False,
    ) -> dict[str, Any]:
        nonlocal fulfilled_slot_count
        label = f"Requirement {requirement['requirement_id']}"
        base_issues = list(req_base_issues[requirement["requirement_id"]])
        if not _provenance_is_measured(arm):
            base_issues.append(("nonmeasured_provenance", f"Arm {arm['arm_id']} provenance is not measured."))
        row_codes: set[str] = {code for code, _ in base_issues}
        row_reasons: list[str] = [message for _, message in base_issues]
        if duplicate_key:
            row_codes.add("duplicate_requirement_scope")
            row_reasons.append(f"{label} duplicates the exact domain/role/component/arm/stratum identity.")
        issues.extend(base_issues)
        for code_item in sorted(row_codes):
            gaps.add({
                "domain": domain, "code": code_item, "requirement_id": requirement["requirement_id"],
                "arm_id": arm["arm_id"], "stratum_id": arm["stratum_id"], "role": requirement["role"],
                "component_key": requirement["component_key"],
            })
        analyzed_units = sorted(arm["analyzed_unit_ids"])
        cessation = registries["cessation_design"]
        if domain == D5 and requirement["role"] == "rechallenge_response" and cessation is not None and cessation["rechallenge"] is not None and cessation["rechallenge"]["applicable"]:
            analyzed_units = sorted(set(analyzed_units).intersection(cessation["rechallenge"]["eligible_unit_ids"]))
        time_rows = []
        included_sets: list[set[str]] = []
        is_adverse = domain == D4
        record_map = adverse_issue_map if is_adverse else observation_issue_map
        lookup = indexes["adverse_by_key"] if is_adverse else indexes["observations_by_key"]
        for schedule_entry in requirement["schedule"]:
            time = schedule_entry["time"]
            phase = schedule_entry["phase"]
            record_ids: list[str] = []
            included_record_ids: list[str] = []
            included_units: list[str] = []
            missing_units: list[str] = []
            invalid_units: list[str] = []
            time_codes: set[str] = set()
            time_reasons: list[str] = []
            for unit_id in analyzed_units:
                matches = lookup.get((requirement["requirement_id"], unit_id, time), [])
                if len(matches) != 1:
                    code_item = "missing_required_record" if not matches else "duplicate_record_best_of_n"
                    message = (
                        f"{domain} requirement {requirement['requirement_id']} unit {unit_id} at time {time} "
                        f"has {len(matches)} records; exactly one bound measured record is required."
                    )
                    issues.add(code_item, message)
                    gaps.add({
                        "domain": domain, "code": code_item, "requirement_id": requirement["requirement_id"],
                        "arm_id": arm["arm_id"], "stratum_id": arm["stratum_id"], "unit_id": unit_id, "time": time,
                    })
                    time_codes.add(code_item)
                    time_reasons.append(message)
                    row_codes.add(code_item)
                    row_reasons.append(message)
                    if matches:
                        invalid_units.append(unit_id)
                        record_ids.extend(item[("adverse_id" if is_adverse else "observation_id")] for item in matches)
                    else:
                        missing_units.append(unit_id)
                    continue
                record = matches[0]
                record_id = record["adverse_id"] if is_adverse else record["observation_id"]
                record_ids.append(record_id)
                record_issues = record_map[record_id]
                codes_for_record = {code for code, _ in record_issues}
                reasons_for_record = [message for _, message in record_issues]
                if record["status"] != "measured":
                    codes_for_record.add("nonmeasured_required_record")
                    reasons_for_record.append(f"{label} record {record_id} status is {record['status']}, not measured; unknown/missing is not zero.")
                if base_issues:
                    codes_for_record.update(code for code, _ in base_issues)
                if codes_for_record:
                    invalid_units.append(unit_id)
                    issues.extend(record_issues)
                    for code_item in sorted(codes_for_record):
                        if code_item == "nonmeasured_required_record" and code_item not in {code for code, _ in record_issues}:
                            issues.add(code_item, f"{label} record {record_id} is not measured.")
                    if record["status"] != "measured" and not record_issues:
                        issues.add("nonmeasured_required_record", f"{label} record {record_id} status is {record['status']}, not measured.")
                    for code_item in sorted(codes_for_record):
                        time_codes.add(code_item)
                        row_codes.add(code_item)
                    for message in reasons_for_record:
                        time_reasons.append(message)
                        row_reasons.append(message)
                    gaps.add({
                        "domain": domain, "code": sorted(codes_for_record)[0], "requirement_id": requirement["requirement_id"],
                        "arm_id": arm["arm_id"], "stratum_id": arm["stratum_id"], "unit_id": unit_id, "time": time,
                    })
                else:
                    included_units.append(unit_id)
                    included_record_ids.append(record_id)
            cluster_map = independence_by_arm.get(arm["arm_id"], {}).get("unit_cluster_ids", {})
            included_clusters = {cluster_map.get(unit_id, f"cluster:{unit_id}") for unit_id in included_units}
            time_complete = not time_codes and len(included_units) == len(analyzed_units) and not base_issues
            time_rows.append({
                "scheduled_time": time,
                "phase": phase,
                "record_ids": sorted(record_ids),
                "included_unit_ids": sorted(included_units),
                "included_record_ids": sorted(included_record_ids),
                "missing_unit_ids": sorted(missing_units),
                "invalid_unit_ids": sorted(invalid_units),
                "included_independent_component_ids": sorted(included_clusters),
                "included_independent_component_n": len(included_clusters),
                "analysis_status": "complete" if time_complete else ("insufficient" if included_units else "missing_or_invalid"),
            })
            included_sets.append(set(included_units))
        common = sorted(set.intersection(*included_sets)) if included_sets else []
        cluster_map = independence_by_arm.get(arm["arm_id"], {}).get("unit_cluster_ids", {})
        common_clusters = {cluster_map.get(unit_id, f"cluster:{unit_id}") for unit_id in common}
        if len(common) < 2 or len(common_clusters) < 2:
            code_item = "common_completer_floor"
            message = (
                f"{label} has {len(common)} common completers across schedule visits with "
                f"{len(common_clusters)} independent components; two independent units are a completeness floor, never power."
            )
            issues.add(code_item, message)
            gaps.add({
                "domain": domain, "code": code_item, "requirement_id": requirement["requirement_id"],
                "arm_id": arm["arm_id"], "stratum_id": arm["stratum_id"],
            })
            row_codes.add(code_item)
            row_reasons.append(message)
        record_complete = not row_codes and all(row["analysis_status"] == "complete" for row in time_rows)
        if not record_complete:
            issues.add("requirement_incomplete", f"{label} is not complete across every analyzed unit/schedule visit.")
            row_codes.add("requirement_incomplete")
        if record_complete and not duplicate_key:
            fulfilled_slot_count += 1
        if common:
            common_completer_map[requirement["requirement_id"]] = common
        used_requirement_ids.add(requirement["requirement_id"])
        return {
            "requirement_id": requirement["requirement_id"],
            "role": requirement["role"],
            "component_key": requirement["component_key"],
            "arm_id": requirement["arm_id"],
            "stratum_id": requirement["stratum_id"],
            "cohort_id": requirement["cohort_id"],
            "assay_id": requirement["assay_id"],
            "schedule": requirement["schedule"],
            "expected_analyzed_unit_ids": analyzed_units,
            "time_rows": time_rows,
            "common_completer_unit_ids": common,
            "common_completer_independent_component_n": len(common_clusters),
            "blocking_codes": sorted(row_codes),
            "blocking_reasons": sorted(set(row_reasons)),
            "record_complete": record_complete,
        }

    for arm in arms:
        for role, component_key in expected_by_arm[arm["arm_id"]]:
            identity = (arm["arm_id"], arm["stratum_id"], role, component_key)
            processed_expected.add(identity)
            matches = requirements_by_key.get(identity, [])
            if not matches:
                message = (
                    f"{domain} missing mandatory role {role} component {component_key} for arm {arm['arm_id']} "
                    f"stratum {arm['stratum_id']}."
                )
                issues.add("mandatory_domain_role_missing", message)
                gaps.add({
                    "domain": domain, "code": "mandatory_domain_role_missing", "arm_id": arm["arm_id"],
                    "stratum_id": arm["stratum_id"], "role": role, "component_key": component_key,
                })
                missing_role_slots.append({
                    "role": role, "component_key": component_key, "arm_id": arm["arm_id"], "stratum_id": arm["stratum_id"],
                })
                continue
            if len(matches) > 1:
                message = f"{domain} has duplicate requirements for arm {arm['arm_id']} role {role} component {component_key}."
                issues.add("duplicate_requirement_scope", message)
                gaps.add({
                    "domain": domain, "code": "duplicate_requirement_scope", "arm_id": arm["arm_id"],
                    "stratum_id": arm["stratum_id"], "role": role, "component_key": component_key,
                })
            for requirement in matches:
                requirement_rows.append(process_requirement(requirement, arm, duplicate_key=len(matches) > 1))
    arm_map = indexes["arms"]
    for requirement in domain_requirements:
        identity = _requirement_identity_key(requirement)
        arm = arm_map[requirement["arm_id"]]
        expected_identities = {
            (arm["arm_id"], arm["stratum_id"], role, component_key)
            for role, component_key in expected_by_arm[arm["arm_id"]]
        }
        if identity not in expected_identities:
            message = (
                f"{domain} requirement {requirement['requirement_id']} role {requirement['role']} component "
                f"{requirement['component_key']} is not expected for arm {arm['arm_id']}."
            )
            issues.add("unexpected_or_misbound_requirement", message)
            gaps.add({
                "domain": domain, "code": "unexpected_or_misbound_requirement",
                "requirement_id": requirement["requirement_id"], "arm_id": arm["arm_id"],
            })
            if requirement["requirement_id"] not in used_requirement_ids:
                requirement_rows.append(process_requirement(requirement, arm))
    for observation in domain_observations:
        requirement_id = observation["requirement_id"]
        if requirement_id not in used_requirement_ids:
            issues.add("unselected_observation_record", f"{domain} observation {observation['observation_id']} is outside selected requirement scope.")
        issues.extend(observation_issue_map[observation["observation_id"]])
    for record in domain_adverse:
        if record["requirement_id"] not in used_requirement_ids:
            issues.add("unselected_adverse_record", f"{domain} adverse record {record['adverse_id']} is outside selected requirement scope.")
        issues.extend(adverse_issue_map[record["adverse_id"]])

    eligible_observations = [
        item for item in domain_observations if item["rechallenge_evidence_role"] != "context_only_persistent"
    ]
    context_only_rechallenge_ids = sorted(
        item["observation_id"] for item in domain_observations
        if item["rechallenge_evidence_role"] == "context_only_persistent"
    )
    positive_ids = sorted(
        [item["observation_id"] for item in eligible_observations if item["detection_status"] == "positive"]
        + [item["adverse_id"] for item in domain_adverse if item["harm_outcome"] == "worse_or_adverse"]
    )
    negative_zero_ids = sorted(
        item["observation_id"] for item in eligible_observations
        if item["detection_status"] in ("negative", "observed_zero")
    )
    unknown_ids = sorted(
        [item["observation_id"] for item in domain_observations if item["status"] != "measured"]
        + [item["adverse_id"] for item in domain_adverse if item["status"] != "measured"]
    )
    measured_ids = sorted(
        [item["observation_id"] for item in eligible_observations if item["status"] == "measured"]
        + [item["adverse_id"] for item in domain_adverse if item["status"] == "measured"]
    )
    adverse_counts: dict[str, int] = {}
    occurrence_counts: dict[str, int] = {}
    for record in domain_adverse:
        adverse_counts[record["harm_outcome"]] = adverse_counts.get(record["harm_outcome"], 0) + 1
        occurrence_counts[record["occurrence_kind"]] = occurrence_counts.get(record["occurrence_kind"], 0) + 1
    terminal_mirror = [
        {
            "arm_id": row["arm_id"], "stratum_id": row["stratum_id"],
            "terminal_disposition_counts": row["terminal_disposition_counts"],
            "terminal_disposition_ids": row["terminal_disposition_ids"],
            "terminal_time_missing_unit_ids": row["terminal_time_missing_unit_ids"],
            "necropsied_true_unit_ids": row["necropsied_true_unit_ids"],
        }
        for row in allocation_rows if domain == D5
    ]
    if not native_eligible_design:
        status = "ineligible"
    elif not populated and entry["status"] == "not_assessed":
        status = "not_assessed"
    elif issues.codes:
        status = "insufficient"
    else:
        status = "measured_complete_for_research_evidence"
    summary = {
        "domain": domain,
        "domain_code": code,
        "applicable": True,
        "requirement_rows": sorted(requirement_rows, key=lambda row: row["requirement_id"]),
        "missing_role_slots": sorted(missing_role_slots, key=lambda row: (row["arm_id"], row["role"], row["component_key"] or "")),
        "common_completer_unit_ids_by_requirement": {key_id: common_completer_map[key_id] for key_id in sorted(common_completer_map)},
        "positive_detection_record_ids": positive_ids,
        "negative_or_zero_detection_record_ids": negative_zero_ids,
        "below_lod_or_loq_record_ids": sorted(
            item["observation_id"] for item in eligible_observations
            if item["detection_status"] in ("below_lod", "below_loq")
        ),
        "unknown_or_nonmeasured_record_ids": unknown_ids,
        "measured_record_ids": measured_ids,
        "rechallenge_context_only_record_ids": context_only_rechallenge_ids,
        "adverse_outcome_counts": {key_id: adverse_counts[key_id] for key_id in sorted(adverse_counts)},
        "adverse_occurrence_counts": {key_id: occurrence_counts[key_id] for key_id in sorted(occurrence_counts)},
        "unexpected_or_additional_adverse_record_ids": sorted(
            record["adverse_id"] for record in domain_adverse if record["occurrence_kind"] != "protocol_scheduled"
        ),
        "scheduled_coverage_record_ids": sorted(
            record["adverse_id"] for record in domain_adverse if record["occurrence_kind"] == "protocol_scheduled"
        ),
        "terminal_disposition_mirror_by_arm": terminal_mirror,
        "required_role_slot_count": sum(len(values) for values in expected_by_arm.values()),
        "fulfilled_role_slot_count": fulfilled_slot_count,
        "independent_unit_floor": 2,
        "completeness_floor_is_not_power": True,
        **gaps.payload(),
    }
    gate = {
        "domain": domain,
        "domain_code": code,
        "applicable": True,
        "evidence_status": status,
        "gate_passed_for_research_evidence": status == "measured_complete_for_research_evidence",
        "blocking_codes": sorted(issues.codes),
        "blocking_reasons": sorted(issues.reasons),
        "limitations": entry["limitations"],
        "applicability": applicability,
    }
    return gate, summary, {
        "required_combinations": budget.by_domain[domain],
        "candidate_scopes": budget.candidates_by_domain[domain],
        "blocking_reasons": len(gate["blocking_reasons"]),
    }


def _preflight_serialized_ceiling(document: Mapping[str, Any]) -> int:
    """Conservative serialized/allocation upper bound before report construction."""
    nodes = 0
    text_bytes = 0
    decimal_bytes = 0
    max_text = 200
    pending = [(document, 1)]
    while pending:
        value, depth = pending.pop()
        nodes += 1
        if depth > MAX_JSON_NESTING:
            raise ValueError(f"report preflight nesting exceeds {MAX_JSON_NESTING}")
        if nodes > MAX_JSON_NODES:
            raise ValueError(f"report preflight exceeds {MAX_JSON_NODES} nodes")
        if isinstance(value, str):
            size = len(value.encode("utf-8"))
            text_bytes += size
            max_text = max(max_text, size)
        elif type(value) in (int, float, Decimal):
            decimal_bytes += _decimal_output_width(value)
        elif isinstance(value, Mapping):
            for key, child in value.items():
                if not isinstance(key, str):
                    raise ValueError("report preflight object keys must be strings")
                key_size = len(key.encode("utf-8"))
                text_bytes += key_size
                max_text = max(max_text, key_size)
                pending.append((child, depth + 1))
        elif isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
            pending.extend((child, depth + 1) for child in value)
    counts = {}
    for name in (
        "strata", "arms", "assignment_components", "units", "requirements", "assays", "qc_records",
        "observations", "adverse_records",
    ):
        raw = document.get(name, ())
        counts[name] = len(raw) if isinstance(raw, Sequence) and not isinstance(raw, (str, bytes, bytearray)) else 0
    estimate = 262_144 + 12 * text_bytes + 64 * nodes + 32 * decimal_bytes
    for name, count in counts.items():
        estimate += count * (16_384 + 16 * max_text)
    requirements = document.get("requirements", ())
    arms = document.get("arms", ())
    if isinstance(requirements, Sequence) and isinstance(arms, Sequence):
        arm_units = {}
        for arm in arms:
            if isinstance(arm, Mapping):
                analyzed = arm.get("analyzed_unit_ids", ())
                arm_units[arm.get("arm_id")] = len(analyzed) if isinstance(analyzed, Sequence) else 0
        for requirement in requirements:
            if isinstance(requirement, Mapping):
                schedule = requirement.get("schedule", ())
                sched_n = len(schedule) if isinstance(schedule, Sequence) else 0
                unit_n = arm_units.get(requirement.get("arm_id"), 0)
                estimate += sched_n * max(1, unit_n) * (8192 + 16 * max_text)
    if estimate > MAX_OUTPUT_BYTES:
        raise ValueError(
            f"combination-interaction empirical report preflight allocation estimate {estimate} exceeds {MAX_OUTPUT_BYTES} serialized bytes"
        )
    return estimate


def _claim_gates_dict() -> dict[str, Any]:
    return {
        key: {
            "status": "not_established_by_this_tool",
            "claim_supported": False,
            "blocking_reasons": [NONCLAIMS["scoped_review_only"], NONCLAIMS["declared_provenance_unverified"]],
        }
        for key in CLAIM_KEYS
    }


def _qc_assessment_rows(registries: Mapping[str, Any], indexes: Mapping[str, Mapping[str, Any]]) -> list[dict[str, Any]]:
    rows = []
    for qc in registries["qc_records"]:
        requirement = indexes["requirements"][qc["requirement_id"]]
        assay = indexes["assays"][qc["assay_id"]]
        codes: list[str] = []
        reasons: list[str] = []
        if (
            qc["assay_id"] != requirement["assay_id"] or qc["arm_id"] != requirement["arm_id"]
            or qc["stratum_id"] != requirement["stratum_id"] or qc["cohort_id"] != requirement["cohort_id"]
        ):
            codes.append("qc_scope_mismatch")
            reasons.append(f"QC {qc['qc_id']} does not mirror requirement/assay/arm/stratum/cohort identity.")
        if qc["component"] not in QC_PROFILE_COMPONENTS.get(assay["qc_profile"], frozenset()):
            codes.append("unexpected_qc_component")
            reasons.append(f"QC {qc['qc_id']} component is outside assay qc_profile.")
        if qc["status"] != "passed":
            codes.append("invalid_qc")
            reasons.append(f"QC {qc['qc_id']} status is {qc['status']}, not passed.")
        if not _provenance_is_measured(qc) or not qc["direct_empirical"] or not qc["direct_measurement"]:
            codes.append("invalid_qc")
            reasons.append(f"QC {qc['qc_id']} lacks direct measured provenance/flags.")
        rows.append({
            **qc,
            "declared_status": qc["status"],
            "qc_complete": not codes,
            "blocking_codes": sorted(set(codes)),
            "blocking_reasons": sorted(set(reasons)),
        })
    return rows


def _build_report(document: Mapping[str, Any]) -> dict[str, Any]:
    """Private native builder used by assessment and exact emitted-report validation."""
    document = _mapping(document, "combination-interaction empirical input")
    required_fields = {
        "schema_id", "dataset_id", "scope_id", "model_class", "design_class", "species_id", "taxonomic_class",
        "model_id", "population_id", "population_description", "unit_kind", "time_origin_id", "time_unit",
        "maximum_followup", "design_structure", "claim_target", "interaction_scale", "contrast_support",
        "regimen", "research_scope", "design_reporting", "observational_design", "within_unit_design", "cessation_design", "provenance", "strata", "arms",
        "assignment_components", "units", "requirements", "assays", "qc_records", "observations",
        "adverse_records", "evidence_ledger", "limitations",
    }
    _keys(document, required=required_fields, name="combination-interaction empirical input")
    if document["schema_id"] != INPUT_SCHEMA_ID:
        raise ValueError(f"schema_id must be {INPUT_SCHEMA_ID}")
    _preflight_serialized_ceiling(document)
    model_class = _text(document["model_class"], "model_class")
    design_class = _text(document["design_class"], "design_class")
    if model_class not in MODEL_CLASSES or design_class not in DESIGN_CLASSES:
        raise ValueError("model_class/design_class must declare supported model/design identities")
    maximum = _decimal(document["maximum_followup"], "maximum_followup", positive=True)
    claim_target = _text(document["claim_target"], "claim_target")
    interaction_scale = _text(document["interaction_scale"], "interaction_scale")
    if claim_target not in CLAIM_TARGETS or interaction_scale not in INTERACTION_SCALES:
        raise ValueError("claim_target/interaction_scale must use the typed claim vocabulary")
    if (claim_target == "interaction_departure") != (interaction_scale in {"additive", "multiplicative"}):
        raise ValueError("interaction_scale is additive/multiplicative only for interaction_departure and not_applicable otherwise")
    scoped = {
        "model_class": model_class,
        "claim_target": claim_target,
        "interaction_scale": interaction_scale,
        "contrast_support": _norm_contrast_support(document["contrast_support"]),
        "design_class": design_class,
        "species_id": _text(document["species_id"], "species_id"),
        "taxonomic_class": _text(document["taxonomic_class"], "taxonomic_class"),
        "model_id": _text(document["model_id"], "model_id"),
        "population_id": _text(document["population_id"], "population_id"),
        "population_description": _text(document["population_description"], "population_description", maximum=4000),
        "unit_kind": _text(document["unit_kind"], "unit_kind"),
        "time_origin_id": _text(document["time_origin_id"], "time_origin_id"),
        "time_unit": _text(document["time_unit"], "time_unit", maximum=100),
        "maximum_followup": maximum,
        "design_structure": _text(document["design_structure"], "design_structure"),
        "regimen": _norm_regimen(document["regimen"]),
        "research_scope": _norm_research_scope(document["research_scope"]),
        "design_reporting": _norm_design_reporting(document["design_reporting"]),
        "observational_design": _norm_observational_design(document["observational_design"]),
        "within_unit_design": _norm_within_unit_design(document["within_unit_design"]),
        "cessation_design": _norm_cessation_design(document["cessation_design"]),
        "provenance": _provenance(document["provenance"], "provenance"),
        "limitations": _text(document["limitations"], "limitations", maximum=4000),
    }
    registries = {
        "strata": _norm_strata(document["strata"]),
        "arms": _norm_arms(document["arms"], sorted(scoped["research_scope"]["adverse_outcome_scope"])),
        "assignment_components": _norm_assignment_components(document["assignment_components"]),
        "units": _norm_units(document["units"]),
        "requirements": _norm_requirements(document["requirements"], sorted(scoped["research_scope"]["adverse_outcome_scope"])),
        "assays": _norm_assays(document["assays"]),
        "qc_records": _norm_qc(document["qc_records"]),
        "observations": _norm_observations(document["observations"]),
        "adverse_records": _norm_adverse_records(document["adverse_records"], sorted(scoped["research_scope"]["adverse_outcome_scope"])),
        "evidence_ledger": _norm_evidence_ledger(document["evidence_ledger"]),
        "regimen": scoped["regimen"],
        "contrast_support": scoped["contrast_support"],
        "design_reporting": scoped["design_reporting"],
        "observational_design": scoped["observational_design"],
        "within_unit_design": scoped["within_unit_design"],
        "cessation_design": scoped["cessation_design"],
    }
    budget = _WorkBudget()
    _validate_global_ids({"regimen": scoped["regimen"], **registries})
    _validate_design_identity(scoped, {**scoped, **registries}, budget)
    _charge_work(registries, budget)
    indexes = _build_indexes(registries, budget)
    independence = _independence_accounting(registries, budget)
    independence_by_arm = {row["arm_id"]: row for row in independence["by_arm"]}
    allocation_rows = [
        _allocation_conservation_row(arm, indexes["units"])
        for arm in registries["arms"]
    ]
    qc_issue_map = _qc_issue_map(registries, budget)
    req_base_issues: dict[str, list[tuple[str, str]]] = {}
    for requirement in registries["requirements"]:
        assay = indexes["assays"][requirement["assay_id"]]
        arm = indexes["arms"][requirement["arm_id"]]
        req_base_issues[requirement["requirement_id"]] = _requirement_base_issues(
            requirement, assay, arm, scoped, registries["cessation_design"],
            qc_issue_map[requirement["requirement_id"]],
        )
    observation_issue_map: dict[str, list[tuple[str, str]]] = {}
    for observation in registries["observations"]:
        requirement = indexes["requirements"][observation["requirement_id"]]
        assay = indexes["assays"][observation["assay_id"]]
        arm = indexes["arms"][observation["arm_id"]]
        unit = indexes["units"][observation["unit_id"]]
        record_issues = _observation_issues(observation, requirement, assay, arm, unit, model_class)
        if requirement["domain"] == D5 and requirement["role"] == "rechallenge_response":
            cessation = registries["cessation_design"]
            eligible_ids = set() if cessation is None or cessation["rechallenge"] is None or not cessation["rechallenge"]["applicable"] else set(cessation["rechallenge"]["eligible_unit_ids"])
            expected_role = "eligible_naive_rechallenge" if observation["unit_id"] in eligible_ids else "context_only_persistent"
            if observation["rechallenge_evidence_role"] != expected_role:
                record_issues.append((
                    "rechallenge_context_eligibility_mismatch",
                    f"Observation {observation['observation_id']} must declare {expected_role}; persistent/context-only records cannot enter eligible naive-rechallenge evidence.",
                ))
        observation_issue_map[observation["observation_id"]] = record_issues
    adverse_issue_map: dict[str, list[tuple[str, str]]] = {}
    for record in registries["adverse_records"]:
        requirement = indexes["requirements"][record["requirement_id"]]
        assay = indexes["assays"][record["assay_id"]]
        arm = indexes["arms"][record["arm_id"]]
        unit = indexes["units"][record["unit_id"]]
        adverse_issue_map[record["adverse_id"]] = _adverse_issues(
            record, requirement, assay, arm, unit, model_class,
            None if registries["cessation_design"] is None else registries["cessation_design"]["administration_cessation_time"],
        )

    gates, summaries, domain_resources = {}, {}, {}
    for domain in EMPIRICAL_DOMAINS:
        gate, summary, resource = _domain_gate(
            domain, scoped, registries, indexes, independence_by_arm, req_base_issues,
            observation_issue_map, adverse_issue_map, allocation_rows, budget,
        )
        gates[domain], summaries[domain], domain_resources[domain] = gate, summary, resource

    observation_assessments = []
    for observation in registries["observations"]:
        record_issues = observation_issue_map[observation["observation_id"]]
        base_issues = req_base_issues[observation["requirement_id"]]
        context_only = observation["rechallenge_evidence_role"] == "context_only_persistent"
        exclusion_reason = (
            "Measured value is retained as persistent-editor context only and is ineligible for naive-rechallenge evidence."
        )
        codes = sorted(
            {code for code, _ in record_issues} | {code for code, _ in base_issues}
            | ({RECHALLENGE_CONTEXT_ONLY_EXCLUSION_CODE} if context_only else set())
        )
        reasons = sorted(
            {message for _, message in record_issues} | {message for _, message in base_issues}
            | ({exclusion_reason} if context_only else set())
        )
        if context_only:
            empirical_status = "measured_context_only_ineligible_for_naive_rechallenge"
        else:
            empirical_status = "measured_eligible" if observation["status"] == "measured" and not codes else "not_measured_or_ineligible"
        observation_assessments.append({
            **observation,
            "empirical_status": empirical_status,
            "blocking_codes": codes,
            "blocking_reasons": reasons,
        })
    adverse_assessments = []
    for record in registries["adverse_records"]:
        record_issues = adverse_issue_map[record["adverse_id"]]
        base_issues = req_base_issues[record["requirement_id"]]
        codes = sorted({code for code, _ in record_issues} | {code for code, _ in base_issues})
        reasons = sorted({message for _, message in record_issues} | {message for _, message in base_issues})
        adverse_assessments.append({
            **record,
            "empirical_status": "measured_eligible" if record["status"] == "measured" and not codes else "not_measured_or_ineligible",
            "blocking_codes": codes,
            "blocking_reasons": reasons,
        })
    qc_assessments = _qc_assessment_rows(registries, indexes)
    active_arm_ids = {arm["arm_id"] for arm in registries["arms"] if arm["component_keys"]}
    any_observation_treated = any(
        observation["status"] == "measured"
        and observation["arm_id"] in active_arm_ids
        and observation["domain"] in (D2, D3, D5)
        and not observation_issue_map[observation["observation_id"]]
        and not req_base_issues[observation["requirement_id"]]
        for observation in registries["observations"]
    )
    any_adverse_treated = any(
        record["status"] == "measured"
        and record["arm_id"] in active_arm_ids
        and record["domain"] == D4
        and not adverse_issue_map[record["adverse_id"]]
        and not req_base_issues[record["requirement_id"]]
        for record in registries["adverse_records"]
    )
    treated_scope_measured = any_observation_treated or any_adverse_treated
    native_eligible_design = model_class in NATIVE_MODEL_CLASSES and design_class in NATIVE_DESIGN_CLASSES
    core_all_applicable = all(
        scoped["research_scope"]["domain_applicability"][code]["applicable"] for code in CORE_CODES
    )
    completed_domain_codes = [
        code for code in sorted(DOMAIN_CODES) if gates[DOMAIN_CODES[code]]["gate_passed_for_research_evidence"]
    ]
    blocking_domain_codes = [
        code for code in sorted(DOMAIN_CODES) if not gates[DOMAIN_CODES[code]]["gate_passed_for_research_evidence"]
    ]
    overall_complete = (
        native_eligible_design and core_all_applicable and not blocking_domain_codes and treated_scope_measured
    )
    any_populated = bool(
        registries["strata"] or registries["arms"] or registries["assignment_components"] or registries["units"]
        or registries["requirements"] or registries["assays"] or registries["qc_records"]
        or registries["observations"] or registries["adverse_records"]
    )
    if not native_eligible_design:
        overall_status = "ineligible"
    elif overall_complete:
        overall_status = "measured_complete_for_research_evidence"
    elif not any_populated and all(gates[domain]["evidence_status"] == "not_assessed" for domain in EMPIRICAL_DOMAINS):
        overall_status = "not_assessed"
    else:
        overall_status = "insufficient"
    maximum_claim = "eligible_for_scoped_human_review" if overall_complete else "none"
    claim_flags = {key: False for key in CLAIM_KEYS}
    record_kind_counts: dict[str, int] = {}
    for record in (
        [scoped["regimen"], scoped["research_scope"], scoped["design_reporting"], scoped["provenance"]]
        + list(registries["strata"]) + list(registries["arms"]) + list(registries["assignment_components"])
        + list(registries["units"]) + list(registries["requirements"]) + list(registries["assays"])
        + list(registries["qc_records"]) + list(registries["observations"]) + list(registries["adverse_records"])
    ):
        if isinstance(record, Mapping) and isinstance(record.get("provenance"), Mapping):
            kind = record["provenance"].get("record_kind", "unknown")
            record_kind_counts[kind] = record_kind_counts.get(kind, 0) + 1
    for key, entry in registries["evidence_ledger"].items():
        kind = entry["provenance"]["record_kind"]
        record_kind_counts[kind] = record_kind_counts.get(kind, 0) + 1
    if scoped["observational_design"] is not None:
        kind = scoped["observational_design"]["provenance"]["record_kind"]
        record_kind_counts[kind] = record_kind_counts.get(kind, 0) + 1
    if scoped["within_unit_design"] is not None:
        kind = scoped["within_unit_design"]["provenance"]["record_kind"]
        record_kind_counts[kind] = record_kind_counts.get(kind, 0) + 1
    if scoped["cessation_design"] is not None:
        kind = scoped["cessation_design"]["provenance"]["record_kind"]
        record_kind_counts[kind] = record_kind_counts.get(kind, 0) + 1
    registry_counts = {
        name: len(registries[name]) for name in (
            "strata", "arms", "assignment_components", "units", "requirements", "assays", "qc_records",
            "observations", "adverse_records",
        )
    }
    resource_usage = {
        "registry_counts": registry_counts,
        "record_kind_counts": {key: record_kind_counts[key] for key in sorted(record_kind_counts)},
        "budget": {
            "required_combinations": budget.required,
            "candidate_scopes": budget.candidates,
            "graph_work": budget.graph,
            "index_work": budget.index,
            "blocking_reasons": budget.blocking_reasons,
            "required_combinations_by_domain": {DOMAIN_CODES[code]: budget.by_domain[DOMAIN_CODES[code]] for code in sorted(DOMAIN_CODES)},
            "candidate_scopes_by_domain": {DOMAIN_CODES[code]: budget.candidates_by_domain[DOMAIN_CODES[code]] for code in sorted(DOMAIN_CODES)},
        },
        "domain_resource_accounting": {DOMAIN_CODES[code]: domain_resources[DOMAIN_CODES[code]] for code in sorted(DOMAIN_CODES)},
        "limits": {
            "max_input_bytes": MAX_INPUT_BYTES,
            "max_output_bytes": MAX_OUTPUT_BYTES,
            "max_json_nesting": MAX_JSON_NESTING,
            "max_json_nodes": MAX_JSON_NODES,
            "max_required_combinations": MAX_REQUIRED_COMBINATIONS,
            "max_candidate_scopes": MAX_CANDIDATE_SCOPES,
            "max_graph_work": MAX_GRAPH_WORK,
            "max_blocking_reasons": MAX_BLOCKING_REASONS,
            "max_gaps_retained": MAX_GAPS_RETAINED,
        },
        "independent_unit_floor": 2,
        "completeness_floor_is_not_power": True,
    }
    cessation = registries["cessation_design"]
    cessation_summary = None if cessation is None else {
        "cessation_event_id": cessation["cessation_event_id"],
        "administration_cessation_status": cessation["administration_cessation_status"],
        "administration_cessation_time": cessation["administration_cessation_time"],
        "exposure_persistence_state": cessation["exposure_persistence"]["state"],
        "exposure_persistence_measured": cessation["exposure_persistence"]["measured"],
        "exposure_persistence_distinct_from_cessation": True,
        "persistent_agent_ids": cessation["exposure_persistence"]["persistent_agent_ids"],
        "component_administration_cessation": cessation["component_administration_cessation"],
        "biological_activity_cessation": cessation["biological_activity_cessation"],
        "edit_persistence": cessation["edit_persistence"],
        "downstream_persistence": cessation["downstream_persistence"],
        "exposure_state_dependence": cessation["exposure_state_dependence"],
        "treatment_discontinuation_unit_ids": cessation["treatment_discontinuation_unit_ids"],
        "study_withdrawal_unit_ids": cessation["study_withdrawal_unit_ids"],
        "all_cause_death_unit_ids": cessation["all_cause_death_unit_ids"],
        "post_discontinuation_event_unit_ids": cessation["post_discontinuation_event_unit_ids"],
        "washout_time": cessation["washout_time"],
        "post_cessation_horizon": cessation["post_cessation_horizon"],
        "late_onset_horizon": cessation["late_onset_horizon"],
        "post_cessation_measurement_times": cessation["post_cessation_measurement_times"],
        "rechallenge_declared": cessation["rechallenge"] is not None,
        "rechallenge_applicable": None if cessation["rechallenge"] is None else cessation["rechallenge"]["applicable"],
        "persistent_subjects_are_naive_rechallenge_or_crossover_units": False,
        "single_administration_or_permanent_editing_exempts_late_surveillance": False,
    }
    research_completeness = {
        "maximum_positive_claim": maximum_claim,
        "evidence_status": overall_status,
        "research_only": True,
        "scoped_human_review_only": True,
        "native_eligible_design": native_eligible_design,
        "all_core_domains_applicable": core_all_applicable,
        "applicable_domain_codes": [
            code for code in sorted(DOMAIN_CODES) if scoped["research_scope"]["domain_applicability"][code]["applicable"]
        ],
        "completed_domain_codes": completed_domain_codes,
        "blocking_domain_codes": blocking_domain_codes,
        "overall_gate_passed_for_research_evidence": overall_complete,
        "treated_scope_measured": treated_scope_measured,
        "independent_unit_floor": 2,
        "completeness_floor_is_not_power": True,
        "no_interaction_or_safety_score": True,
        "no_treatment_recommendation": True,
        "blocking_reasons": sorted(
            [reason for gate in gates.values() for reason in gate["blocking_reasons"]]
            + ([] if treated_scope_measured else ["No measured eligible treated A/B/AB scope record exists."])
        )[:MAX_BLOCKING_REASONS],
    }
    report = {
        "schema_id": SCHEMA_ID,
        "analysis_kind": ANALYSIS_KIND,
        "scope_key": SCOPE_KEY,
        "research_only": True,
        "dataset_id": _text(document["dataset_id"], "dataset_id"),
        "scope_id": _text(document["scope_id"], "scope_id"),
        "scope_provenance": "declared_unverified",
        "scope_authenticated": False,
        "species_id": scoped["species_id"],
        "taxonomic_class": scoped["taxonomic_class"],
        "model_id": scoped["model_id"],
        "population_id": scoped["population_id"],
        "population_description": scoped["population_description"],
        "model_class": model_class,
        "design_class": design_class,
        "unit_kind": scoped["unit_kind"],
        "time_origin_id": scoped["time_origin_id"],
        "time_unit": scoped["time_unit"],
        "maximum_followup": maximum,
        "design_structure": scoped["design_structure"],
        "claim_target": scoped["claim_target"],
        "interaction_scale": scoped["interaction_scale"],
        "contrast_support": scoped["contrast_support"],
        "regimen": scoped["regimen"],
        "research_scope": scoped["research_scope"],
        "design_reporting_inventory": scoped["design_reporting"],
        "observational_design": scoped["observational_design"],
        "within_unit_design": scoped["within_unit_design"],
        "cessation_design": scoped["cessation_design"],
        "cessation_summary": cessation_summary,
        "dataset_provenance": scoped["provenance"],
        "strata": registries["strata"],
        "arms": registries["arms"],
        "assignment_components": registries["assignment_components"],
        "units": registries["units"],
        "requirements": registries["requirements"],
        "assays": registries["assays"],
        "qc_records": registries["qc_records"],
        "observations": registries["observations"],
        "adverse_records": registries["adverse_records"],
        "evidence_ledger": registries["evidence_ledger"],
        "input_summary": {
            "registry_counts": registry_counts,
            "record_kind_counts": {key: record_kind_counts[key] for key in sorted(record_kind_counts)},
            "pairwise_component_limit": 2,
            "declared_active_component_keys": ["A", "B"],
            "three_or_more_component_regimens": "outside pairwise scope; never silently reduced to pairs",
            "native_eligible_design": native_eligible_design,
            "in_vitro_ddi_can_satisfy_native_d2": False,
            "non_native_records_inventoried_only": not native_eligible_design,
            "no_cross_species_model_population_regimen_time_origin_unit_transfer": True,
            "nested_artifacts_never_inflate_independent_n": True,
        },
        "independence_accounting": independence["by_arm"],
        "allocation_conservation": allocation_rows,
        "domain_summaries": {domain: summaries[domain] for domain in EMPIRICAL_DOMAINS},
        "evidence_gates": {domain: gates[domain] for domain in EMPIRICAL_DOMAINS},
        "observation_assessments": observation_assessments,
        "adverse_assessments": adverse_assessments,
        "qc_assessments": qc_assessments,
        "research_completeness": research_completeness,
        "claim_flags": claim_flags,
        "readiness": _claim_gates_dict(),
        "nonclaims": dict(NONCLAIMS),
        "resource_usage": resource_usage,
        "limitations": scoped["limitations"],
        "method_limitations": list(LIMITATIONS),
    }
    return report


def assess_combination_interaction_empirical_input(document: Mapping[str, Any]) -> dict[str, Any]:
    """Validate native records and return fail-closed pairwise accounting."""
    try:
        return _build_report(document)
    except (TypeError, AttributeError, KeyError, IndexError) as error:
        raise ValueError(f"invalid combination-interaction empirical structure: {error}") from error


def _validate_emitted_report(document: Mapping[str, Any], *, source_id: str = "native report") -> dict[str, Any]:
    """Privately reconstruct and exactly rebuild every native mirror before emission."""
    report = _mapping(document, f"source {source_id}")
    if report.get("schema_id") != SCHEMA_ID:
        raise ValueError(f"source {source_id} has unsupported combination-interaction empirical schema")
    required = {
        "dataset_id", "scope_id", "model_class", "design_class", "species_id", "taxonomic_class", "model_id",
        "population_id", "population_description", "unit_kind", "time_origin_id", "time_unit", "maximum_followup",
        "design_structure", "claim_target", "interaction_scale", "contrast_support", "regimen", "research_scope", "design_reporting_inventory", "observational_design",
        "within_unit_design", "cessation_design", "dataset_provenance", "strata", "arms", "assignment_components",
        "units", "requirements", "assays", "qc_records", "observations", "adverse_records", "evidence_ledger",
        "limitations",
    }
    missing = sorted(required - report.keys())
    if missing:
        raise ValueError(f"source {source_id} is missing native report fields: {', '.join(missing)}")
    reconstructed = {
        "schema_id": INPUT_SCHEMA_ID,
        "dataset_id": report["dataset_id"],
        "scope_id": report["scope_id"],
        "model_class": report["model_class"],
        "design_class": report["design_class"],
        "species_id": report["species_id"],
        "taxonomic_class": report["taxonomic_class"],
        "model_id": report["model_id"],
        "population_id": report["population_id"],
        "population_description": report["population_description"],
        "unit_kind": report["unit_kind"],
        "time_origin_id": report["time_origin_id"],
        "time_unit": report["time_unit"],
        "maximum_followup": report["maximum_followup"],
        "design_structure": report["design_structure"],
        "claim_target": report["claim_target"],
        "interaction_scale": report["interaction_scale"],
        "contrast_support": report["contrast_support"],
        "regimen": report["regimen"],
        "research_scope": report["research_scope"],
        "design_reporting": report["design_reporting_inventory"],
        "observational_design": report["observational_design"],
        "within_unit_design": report["within_unit_design"],
        "cessation_design": report["cessation_design"],
        "provenance": report["dataset_provenance"],
        **{name: report[name] for name in (
            "strata", "arms", "assignment_components", "units", "requirements", "assays", "qc_records",
            "observations", "adverse_records", "evidence_ledger",
        )},
        "limitations": report["limitations"],
    }
    _preflight_serialized_ceiling(reconstructed)
    try:
        expected = _build_report(reconstructed)
    except (TypeError, AttributeError, KeyError, IndexError) as error:
        raise ValueError(f"source {source_id} has invalid native reconstruction structure: {error}") from error
    if not _json_exact_equal(report, expected):
        raise ValueError(
            f"source {source_id} combination-interaction native identities, conservation, counts, gates, claims, readiness, or resource mirrors are inconsistent"
        )
    return report


def encode_combination_interaction_empirical(report: Mapping[str, Any]) -> bytes:
    """Exactly size, privately rebuild/validate, then emit canonical JSON plus newline."""
    if MAX_OUTPUT_BYTES < 1:
        raise ValueError("combination-interaction empirical report cannot fit a trailing newline")
    size_writer = _CanonicalSizeWriter(MAX_OUTPUT_BYTES - 1)
    _emit_canonical(report, size_writer)
    size_writer.finish()
    _validate_emitted_report(report)
    writer = _CanonicalWriter(MAX_OUTPUT_BYTES)
    _emit_canonical(report, writer)
    writer.write(b"\n")
    return writer.finish()
