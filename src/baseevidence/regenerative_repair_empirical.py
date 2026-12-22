"""Offline deterministic cutaneous regenerative-repair evidence accounting.

Only declared native cutaneous in-vivo animal/human records are inventoried. The
assessor fits no effect, regeneration, safety, or cross-species model. Connected
independence components, typed endpoint identity, conserved organism/site and
terminal-cohort dispositions, exact decimals, bounded iterative JSON parsing,
canonical JSON, and fail-closed domain requirements are used. Declared provenance
and reporting completeness are inventoried, never authenticated or certified as
ARRIVE 2.0 or WRAHPS compliance.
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

SCHEMA_ID = "baseevidence-regenerative-repair-empirical/1"
INPUT_SCHEMA_ID = "baseevidence-regenerative-repair-empirical-input/1"
ANALYSIS_KIND = "offline_deterministic_regenerative_repair_independent_unit_evidence_accounting"
SCOPE_KEY = "regenerative_repair_empirical"
PREFIX = SCOPE_KEY
D1 = f"{PREFIX}.macroscopic_wound_closure_and_epithelial_coverage"
D2 = f"{PREFIX}.reepithelialization_and_tissue_architecture"
D3 = f"{PREFIX}.appendage_neogenesis_and_patterning"
D4 = f"{PREFIX}.vascular_and_neural_integration"
D5 = f"{PREFIX}.tissue_specific_function_and_mechanical_competence"
D6 = f"{PREFIX}.scar_fibrosis_contracture_and_adverse_remodeling"
D7 = f"{PREFIX}.post_withdrawal_repair_durability_and_reinjury_response"
EMPIRICAL_DOMAINS = (D1, D2, D3, D4, D5, D6, D7)
DOMAIN_CODES = {f"D{index}": domain for index, domain in enumerate(EMPIRICAL_DOMAINS, 1)}
DOMAIN_BY_CODE = dict(DOMAIN_CODES)
DOMAIN_LEDGER_KEYS = {
    D1: "macroscopic_wound_closure_and_epithelial_coverage",
    D2: "reepithelialization_and_tissue_architecture",
    D3: "appendage_neogenesis_and_patterning",
    D4: "vascular_and_neural_integration",
    D5: "tissue_specific_function_and_mechanical_competence",
    D6: "scar_fibrosis_contracture_and_adverse_remodeling",
    D7: "post_withdrawal_repair_durability_and_reinjury_response",
}
CORE_CODES = frozenset({"D1", "D2", "D5", "D6"})
CORE_DOMAINS = frozenset(DOMAIN_BY_CODE[code] for code in CORE_CODES)
MECHANICAL_ENDPOINT_BY_ROLE = {
    "mechanical_force_deformation_recovery": "force_deformation_recovery",
    "mechanical_stiffness_elasticity": "stiffness_elasticity",
    "mechanical_max_load_deformation": "max_load_deformation",
    "mechanical_failure_energy_toughness": "failure_energy_toughness",
    "mechanical_hysteresis_dissipation": "hysteresis_dissipation",
    "mechanical_creep_fatigue": "creep_fatigue",
    "mechanical_interface_failure": "interface_failure",
}
MECHANICAL_ENDPOINT_KINDS = frozenset(MECHANICAL_ENDPOINT_BY_ROLE.values())
BARRIER_FUNCTION_ROLES = frozenset({
    "epithelial_water_transport", "epithelial_tracer_transport", "epithelial_electrical_resistance",
    "epithelial_microbial_exclusion", "other_cutaneous_physiological_function",
})
VASCULAR_ROLES = frozenset({"host_vascular_continuity", "direct_perfusion", "oxygen_delivery"})
NEURAL_ROLES = frozenset({"host_neural_continuity", "target_reinnervation", "sensory_response", "autonomic_response", "motor_response"})
REQUIRED_ROLES = {
    D1: frozenset({"calibrated_area_volume_depth", "epithelial_coverage_and_actual_closure"}),
    D2: frozenset({
        "wound_center_epithelial_continuity", "native_margin_epithelial_continuity", "stratification_and_differentiation",
        "dermal_epidermal_junction", "organized_dermal_matrix", "host_repair_interface",
    }),
    D3: frozenset({
        "wound_center_origin_and_developmental_morphology", "whole_mount_wound_center_geography",
        "boundary_and_preexisting_appendage_exclusion", "appendage_maturation_and_patterning",
    }),
    D4: VASCULAR_ROLES | NEURAL_ROLES,
    D5: frozenset(MECHANICAL_ENDPOINT_BY_ROLE) | BARRIER_FUNCTION_ROLES | frozenset({"native_mechanical_reference"}),
    D6: frozenset({"adverse_outcome_surveillance"}),
    D7: frozenset(),
}
PROXY_ROLES = frozenset({
    "area_reduction_or_contraction_proxy", "graft_take_or_photograph_proxy",
    "representative_image_or_marker_proxy", "hair_pigment_or_marker_proxy",
    "cd31_vegf_or_axon_marker_proxy", "acute_patency_proxy", "histology_mass_or_expression_proxy",
    "single_stiffness_scalar_proxy", "perfusion_or_cross_domain_proxy", "ex_vivo_construct_proxy",
})
ADVERSE_OUTCOMES = frozenset({
    "scar", "fibrosis", "collagen_architecture", "contracture", "dehiscence", "reulceration", "necrosis",
    "infection", "chronic_inflammation", "ectopic_growth", "dysplastic_growth", "uncontrolled_growth",
    "graft_loss", "graft_revision", "local_pain",
})
MODEL_CLASSES = frozenset({"animal", "human"})
DESIGN_CLASSES = frozenset({"animal_in_vivo", "human_observational", "human_interventional", "ex_vivo_construct"})
ARM_ROLES = frozenset({"treated", "injured_control", "native_reference", "paired_treated_injured_control"})
SITE_ROLES = frozenset({"treated", "injured_control", "native_reference"})
SPATIAL_TARGETS = frozenset({"original_wound_center", "contracted_wound_edge", "hairless_scar_band", "native_margin", "uninjured_reference"})
CUTANEOUS_ANATOMICAL_SITES = frozenset({
    "scalp", "forehead", "cheek", "neck", "chest", "abdomen", "back", "trunk", "perineum", "ear", "nose", "lip",
    "upper_arm", "forearm", "hand", "digit", "thigh", "lower_leg", "foot", "other_cutaneous",
})
DISPOSITION_CATEGORIES = frozenset({"completed", "early_death", "destructive_sampling", "excluded", "lost", "unknown"})
OBSERVATION_STATUSES = frozenset({
    "measured", "not_assessed", "unknown", "unevaluable", "conflicting", "competing_early_death",
    "competing_destructive_sampling", "competing_excluded", "competing_lost", "competing_unknown",
})
DETECTION_STATUSES = frozenset({"positive", "negative", "observed_zero", "below_lod", "below_loq", "not_applicable"})
ARTIFACT_KINDS = frozenset({"none", "section", "field", "image", "construct", "assay", "technical_replicate", "visit"})
TERMINAL_COHORT_KINDS = frozenset({"terminal_mechanics", "terminal_histology", "terminal_appendage", "terminal_vascular_neural", "terminal_other"})
COHORT_KINDS = TERMINAL_COHORT_KINDS | frozenset({"longitudinal", "all_allocated"})
TERMINAL_COHORT_DOMAINS = {
    "terminal_mechanics": frozenset({D5}), "terminal_histology": frozenset({D2, D6}),
    "terminal_appendage": frozenset({D3}), "terminal_vascular_neural": frozenset({D4}),
    "terminal_other": frozenset({D1, D2, D3, D4, D5, D6}),
}
DURABILITY_STATUSES = frozenset({"primary", "post_administration_durability_under_persistent_support", "unassisted_post_support_durability", "reinjury"})
HUMAN_COLLECTION_MODES = frozenset({"clinical_longitudinal", "clinical_function", "clinical_surveillance", "clinical_tissue"})
ANIMAL_COLLECTION_MODES = frozenset({"in_vivo_longitudinal", "terminal_histology", "terminal_mechanics", "terminal_appendage", "terminal_vascular_neural", "terminal_other", "veterinary_clinical_surveillance"})
BATCH_FIELDS = ("assay_batch_ids", "imaging_batch_ids", "pathology_batch_ids", "mechanics_batch_ids")
CONFOUND_FIELDS = ("cage_id", "litter_id", "housing_id", "operator_id", "injury_run_id")
FLAG_FIELDS = frozenset({
    "calibrated_longitudinal_geometry", "actual_epithelial_closure", "confirmed_open_post_injury", "closure_confirmation", "no_drainage", "no_dressing",
    "blinded_spatial_site_assessment", "lineage_origin_resolved", "wound_center_origin", "developmental_morphology", "de_novo_injured_field",
    "whole_mount_boundary_geography", "preexisting_displaced_excluded", "appendage_maturation_patterning",
    "host_vascular_connection", "host_vascular_continuity", "direct_perfusion_oxygen_delivery", "direct_oxygen_delivery",
    "host_neural_connection", "target_reinnervation", "physiological_neural_response", "force_deformation_failure_energy_elasticity_or_fatigue",
    "water_transport", "tracer_transport", "electrical_barrier_resistance", "microbial_exclusion",
    "site_appropriate_physiological_function", "native_mechanical_reference", "prespecified_terminal_cohort",
    "temporary_support_withdrawn", "reinjury_challenge",
})

MAX_INPUT_BYTES = 32_000_000
MAX_OUTPUT_BYTES = 64_000_000
MAX_JSON_NESTING = 128
MAX_JSON_NODES = 1_000_000
MAX_JSON_INTEGER_DIGITS = 4000
MAX_DECIMAL_DIGITS = 4000
MAX_JSON_STRING_CHARS = 4000
MAX_JSON_KEY_CHARS = 256
READ_CHUNK_BYTES = 1_048_576
MAX_ARMS = 128
MAX_STRATA = 128
MAX_COMPONENTS = 4096
MAX_ORGANISMS = 4096
MAX_SITES = 16_384
MAX_DISPOSITIONS = 16_384
MAX_REQUIREMENTS = 4096
MAX_ASSAYS = 4096
MAX_QC_RECORDS = 65_536
MAX_OBSERVATIONS = 262_144
MAX_ADVERSE_RECORDS = 65_536
MAX_OBSERVATIONS_PER_ORGANISM = 4096
MAX_SCHEDULE_ASSESSMENTS = 128
MAX_REQUIRED_COMBINATIONS = 1_000_000
MAX_CANDIDATE_SCOPES = 1_000_000
MAX_GRAPH_WORK = 1_000_000
MAX_BLOCKING_REASONS = 20_000
MAX_GAPS_RETAINED = 512
MAX_NATIVE_NUMBER = Decimal("1e300")

READINESS_KEYS = frozenset({
    "regeneration_established", "closure_establishing_regeneration", "coverage_establishing_function",
    "appendage_presence_establishing_function", "ex_vivo_architecture_establishing_in_vivo_repair",
    "native_structure_establishing_mechanics", "pigmentation_or_existing_hair_establishing_neogenesis",
    "graft_persistence_establishing_immune_acceptance", "graft_persistence_establishing_durable_function",
    "animal_to_human_transfer_established", "species_or_developmental_stage_transfer_established",
    "clinical_efficacy_established", "clinical_safety_established", "clinical_ready",
    "cosmetic_efficacy_established", "rejuvenation_established", "intervention_authorized",
    "arrive_2_0_compliance_certified", "wrahps_compliance_certified",
})
NONCLAIMS = {
    "closure_not_regeneration": "Area reduction, contraction, graft take, photographs, coverage, or closure alone do not establish regeneration.",
    "coverage_not_function": "Epithelial coverage and histologic structure never substitute for tissue-specific physiological function or mechanics.",
    "appendage_presence_not_function": "Appendage structure, hair, pigment, or markers do not establish appendage function.",
    "ex_vivo_not_in_vivo": "Ex-vivo constructs and architecture are outside this native in-vivo scope and cannot satisfy organism gates.",
    "native_structure_not_mechanics": "Native or repaired structure alone does not establish mechanical competence.",
    "pigmentation_or_existing_hair_not_neogenesis": "Pigment, pre-existing follicles, displaced follicles, and markers do not establish de novo appendage neogenesis.",
    "graft_persistence_not_acceptance_or_durability": "Graft persistence does not establish immune acceptance, durable function, or post-withdrawal repair.",
    "no_cross_organism_transfer": "No animal-to-human, cross-species, developmental-stage, strain, comorbidity, site, or injury transfer is inferred.",
    "no_clinical_or_cosmetic_claim": "No clinical safety, efficacy, readiness, cosmetic efficacy, rejuvenation, or intervention authorization is established.",
    "independent_organism_floor_not_power": "Wounds, sites, sections, fields, images, constructs, assays, and visits are nested; two organisms/components are a completeness floor, never power.",
    "paired_controls_not_bonus_n": "Within-organism contralateral/paired injured controls remain paired and the organism is counted once; parallel arms require disjoint organisms.",
    "unknown_null_not_zero_or_absence": "Unknown, null, unevaluable, conflicting, missing pathology, 0/0, and loss are never observed zero, absence, or safety.",
    "adverse_outcomes_not_offset": "Favorable domains never offset scar, fibrosis, contracture, recurrence, adverse remodeling, or other measured harms.",
    "withdrawal_and_reinjury_are_distinct": "Durability requires actual administration/support cessation and post-withdrawal observations; reinjury is a separate challenge mirror.",
    "persistent_implant_not_removed": "A persistent implant does not vanish at withdrawal; only administration or temporary support cessation is declared.",
    "declared_provenance_unverified": "Every provenance and direct-measurement declaration is inventoried, not authenticated.",
    "no_effect_or_benefit_inference": "No pooled effect, composite regeneration score, cross-species ranking, benefit, or safety inference is produced.",
    "scoped_review_only": "Complete applicable-domain research accounting permits at most eligible_for_scoped_human_review, meaning scoped human reviewer assessment and never clinical eligibility.",
    "reporting_guidelines_not_certified": "Design/reporting inventory is separate from endpoint completeness and does not certify ARRIVE 2.0 or WRAHPS compliance.",
}
LIMITATIONS = (
    "Deterministic standard-library accounting of declared native in-vivo records only; no regeneration, effect, safety, or composite model is run.",
    "Provenance, identity, allocation, injury, housing, assay, imaging, pathology, mechanics, clinical surveillance, and QC declarations remain unauthenticated.",
    "Research completeness is not regeneration, function, durability, efficacy, safety, cosmetic benefit, rejuvenation, readiness, or authorization.",
    "Missing, unknown, synthetic, derived, model, proxy, ex-vivo, QC-only, conflicting, and unevaluable records fail closed and never promote gates.",
    "Two independent organisms and actual assignment/injury components per exact arm/stratum are a completeness floor, never statistical power.",
)
BASE_QC_COMPONENTS = frozenset({"provenance_chain"})
QC_PROFILE_COMPONENTS = {
    "clinical_closure": frozenset({"provenance_chain", "closure_operational_definition", "clinical_ascertainment", "geometry_calibration"}),
    "spatial_pathology_origin": frozenset({"provenance_chain", "spatial_review", "pathology_review", "origin_review", "blinding_knowledge"}),
    "mechanical": frozenset({"provenance_chain", "force_calibration", "displacement_calibration", "fixture_compliance", "synchronization", "drift"}),
    "transport": frozenset({"provenance_chain", "transport_validity", "probe_matrix", "recovery"}),
    "electrical": frozenset({"provenance_chain", "electrical_validity", "electrode_calibration", "blank_correction"}),
    "microbial": frozenset({"provenance_chain", "microbial_validity", "strain_viability", "positive_controls", "negative_controls"}),
    "vascular_neural": frozenset({"provenance_chain", "host_connection_validity", "physiological_response_validity", "specificity"}),
    "appendage": frozenset({"provenance_chain", "origin_review", "spatial_review", "morphology_validity"}),
    "clinical_adverse": frozenset({"provenance_chain", "adverse_ascertainment", "pathology_or_clinical_review"}),
    "other": frozenset({"provenance_chain", "specificity", "sensitivity", "positive_controls", "negative_controls", "precision", "matrix", "stability"}),
}
QC_BY_DOMAIN = {
    D1: frozenset(), D2: frozenset(), D3: frozenset(), D4: frozenset(), D5: frozenset(), D6: frozenset(),
    D7: frozenset({"withdrawal_chronology", "mirror_identity", "durability_outcome_validity", "reinjury_separation"}),
}
QC_COMPONENTS = frozenset().union(BASE_QC_COMPONENTS, *QC_PROFILE_COMPONENTS.values(), QC_BY_DOMAIN[D7])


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
        return {"gap_count": self.count, "gaps": sorted(self.retained, key=_canonical_json), "gaps_truncated": self.count > len(self.retained)}


class _WorkBudget:
    def __init__(self) -> None:
        self.required = 0
        self.candidates = 0
        self.graph = 0
        self.alias_references = 0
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

    def charge_graph(self, count: int, alias_references: int = 0) -> None:
        if self.graph + count > MAX_GRAPH_WORK:
            raise ValueError(f"independence graph exceeds pre-traversal budget {MAX_GRAPH_WORK}")
        self.graph += count
        self.alias_references += alias_references

    def charge_index(self, count: int) -> None:
        if self.index + count > MAX_GRAPH_WORK:
            raise ValueError(f"registry indexing exceeds pre-index budget {MAX_GRAPH_WORK}")
        self.index += count

    def charge_blocking(self, count: int) -> None:
        if self.blocking_reasons + count > MAX_BLOCKING_REASONS:
            raise ValueError(f"blocking reasons exceed {MAX_BLOCKING_REASONS}")
        self.blocking_reasons += count


def _mapping(value: Any, name: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping) or any(not isinstance(key, str) for key in value):
        raise ValueError(f"{name} must be an object with string keys")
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
    if not isinstance(value, str) or not value.strip() or len(value) > maximum:
        raise ValueError(f"{name} must be a nonempty string of at most {maximum} characters")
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
    return sum(coefficient * 10 ** (item_exponent - exponent) for coefficient, item_exponent in scaled), exponent


def _exact_sum_equal(left: Sequence[tuple[Decimal, int]], right: Sequence[tuple[Decimal, int]]) -> bool:
    left_coefficient, left_exponent = _exact_sum(left)
    right_coefficient, right_exponent = _exact_sum(right)
    exponent = min(left_exponent, right_exponent)
    return left_coefficient * 10 ** (left_exponent - exponent) == right_coefficient * 10 ** (right_exponent - exponent)


def _ids(value: Any, name: str, *, maximum: int = 4096) -> list[str]:
    raw = _sequence(value, name)
    if len(raw) > maximum:
        raise ValueError(f"{name} exceeds {maximum} entries")
    if len(set(raw)) != len(raw):
        raise ValueError(f"{name} must contain unique IDs")
    items = [_text(item, f"{name}[{index}]") for index, item in enumerate(raw)]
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
    if item["record_kind"] not in ("measured", "synthetic", "derived", "model", "qc_only", "proxy"):
        raise ValueError(f"{name}.record_kind must be measured, synthetic, derived, model, qc_only, or proxy")
    return {
        "record_kind": item["record_kind"],
        "source_description": _text(item["source_description"], f"{name}.source_description", maximum=4000),
        "source_locator": _text(item["source_locator"], f"{name}.source_locator", maximum=4000),
    }


def _direct_flags(item: Mapping[str, Any], name: str) -> dict[str, bool]:
    return {field: _boolean(item[field], f"{name}.{field}") for field in ("direct_empirical", "direct_measurement")}


def _flags(value: Any, name: str) -> dict[str, bool]:
    item = _mapping(value, name)
    _keys(item, required=set(FLAG_FIELDS), name=name)
    return {field: _boolean(item[field], f"{name}.{field}") for field in sorted(FLAG_FIELDS)}


def _status(value: Any, name: str) -> str:
    if value not in ("not_assessed", "insufficient", "sufficient_for_research_evidence"):
        raise ValueError(f"{name} must be not_assessed, insufficient, or sufficient_for_research_evidence")
    return value


def _design(value: Any, name: str) -> dict[str, str]:
    item = _mapping(value, name)
    _keys(item, required={"mode", "description"}, name=name)
    if item["mode"] not in ("parallel_independent", "paired_within_organism"):
        raise ValueError(f"{name}.mode must be parallel_independent or paired_within_organism")
    return {"mode": item["mode"], "description": _text(item["description"], f"{name}.description", maximum=4000)}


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
        raise ValueError(f"regenerative-repair input JSON integer exceeds {MAX_JSON_INTEGER_DIGITS} digits")
    result = 0
    for start in range(0, len(digits), 9):
        chunk = digits[start:start + 9]
        result = result * 10 ** len(chunk) + int(chunk)
    result = -result if negative else result
    if abs(result) > MAX_NATIVE_NUMBER:
        raise ValueError("regenerative-repair input JSON integer exceeds the native bound")
    return result


def _finite_decimal(value: str) -> Decimal:
    if len(value) > MAX_DECIMAL_DIGITS + 32:
        raise ValueError("regenerative-repair input JSON decimal exceeds its lexical bound")
    try:
        result = Decimal(value)
    except InvalidOperation as error:
        raise ValueError("regenerative-repair input JSON decimal is invalid") from error
    if not result.is_finite():
        raise ValueError(f"non-finite JSON number is not allowed: {value}")
    return _decimal(result, "regenerative-repair input JSON decimal")


_JSON_NUMBER = re.compile(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?")


def _bounded_json_string(text: str, position: int, maximum: int, label: str) -> tuple[str, int]:
    """Scan lexical/decoded bounds before scanstring can allocate the full value."""
    decoded = 0
    index = position + 1
    while index < len(text):
        char = text[index]
        if char == '"':
            try:
                return json.decoder.scanstring(text, position + 1, True)
            except json.JSONDecodeError as error:
                raise ValueError(f"{label} has an invalid JSON string: {error.msg}") from error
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
        raise ValueError("regenerative-repair empirical input must be UTF-8 JSON") from error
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
            raise ValueError(f"regenerative-repair input JSON exceeds {MAX_JSON_NODES} nodes")

    def scalar(position: int) -> tuple[Any, int]:
        char = text[position]
        for constant in ("-Infinity", "Infinity", "NaN"):
            if text.startswith(constant, position):
                _reject_constant(constant)
        if char == '"':
            return _bounded_json_string(text, position, MAX_JSON_STRING_CHARS, "regenerative-repair empirical input value")
        for literal, value in (("null", None), ("true", True), ("false", False)):
            if text.startswith(literal, position):
                return value, position + len(literal)
        match = _JSON_NUMBER.match(text, position)
        if match is None:
            raise ValueError(f"regenerative-repair empirical input must be valid strict JSON near character {position}")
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
            raise ValueError("regenerative-repair empirical input must be valid strict JSON: unexpected end of input")
        if not stack:
            if text[pos] == "[":
                if MAX_JSON_NESTING < 1:
                    raise ValueError(f"regenerative-repair input JSON nesting exceeds {MAX_JSON_NESTING}")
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
                    raise ValueError(f"regenerative-repair input JSON nesting exceeds {MAX_JSON_NESTING}")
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
                raise ValueError(f"regenerative-repair empirical input requires a JSON object key near character {pos}")
            key, pos = _bounded_json_string(text, pos, MAX_JSON_KEY_CHARS, "regenerative-repair empirical input object key")
            if key in frame["keys"]:
                raise ValueError(f"duplicate JSON object key: {key}")
            frame["keys"].add(key)
            frame["key"] = key
            pos = whitespace(pos)
            if pos >= length or text[pos] != ":":
                raise ValueError("regenerative-repair empirical input object key requires a colon")
            frame["state"] = "value"
            pos += 1
            continue
        if state == "value":
            if text[pos] == "[":
                if len(stack) + 1 > MAX_JSON_NESTING:
                    raise ValueError(f"regenerative-repair input JSON nesting exceeds {MAX_JSON_NESTING}")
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
                    raise ValueError(f"regenerative-repair input JSON nesting exceeds {MAX_JSON_NESTING}")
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
            raise ValueError(f"regenerative-repair empirical input expected comma or {expected} near character {pos}")
        stack.pop()
        pos += 1
        attach(frame["value"])
    pos = whitespace(pos)
    if pos != length:
        raise ValueError(f"regenerative-repair empirical input has trailing JSON content near character {pos}")
    return document


def load_regenerative_repair_empirical_input(path: str | Path) -> dict[str, Any]:
    """Load bounded strict regular-file UTF-8 JSON with exact decimals/integers."""
    input_path = Path(path)
    descriptor = None
    try:
        descriptor = os.open(input_path, os.O_RDONLY | getattr(os, "O_NONBLOCK", 0))
        if not stat.S_ISREG(os.fstat(descriptor).st_mode):
            raise ValueError("regenerative-repair empirical input must be a regular file")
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
        raise ValueError(f"cannot read regenerative-repair empirical input {path}: {error}") from error
    finally:
        if descriptor is not None:
            os.close(descriptor)
    raw = b"".join(chunks)
    if len(raw) > MAX_INPUT_BYTES:
        raise ValueError(f"regenerative-repair empirical input exceeds {MAX_INPUT_BYTES} bytes")
    document = _bounded_json_loads(raw)
    if not isinstance(document, dict):
        raise ValueError("regenerative-repair empirical input must be a JSON object")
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


class _CanonicalWriter:
    def __init__(self, limit: int | None) -> None:
        self.limit = limit
        self.buffer = bytearray()

    def write(self, chunk: bytes) -> None:
        if self.limit is not None and len(self.buffer) + len(chunk) > self.limit:
            remaining = max(0, self.limit - len(self.buffer))
            self.buffer.extend(chunk[:remaining])
            raise ValueError(f"regenerative-repair empirical report exceeds {self.limit} serialized bytes")
        self.buffer.extend(chunk)

    def check_string(self, value: str, *, extra_bytes: int = 0) -> None:
        if self.limit is not None and len(value) + 2 + extra_bytes > self.limit - len(self.buffer):
            raise ValueError(f"regenerative-repair empirical report exceeds {self.limit} serialized bytes")

    def finish(self) -> bytes:
        return bytes(self.buffer)


def _emit_canonical(value: Any, writer: _CanonicalWriter) -> None:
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


def _schedule(value: Any, name: str) -> list[dict[str, Any]]:
    raw = _sequence(value, name)
    if len(raw) > MAX_SCHEDULE_ASSESSMENTS:
        raise ValueError(f"{name} exceeds {MAX_SCHEDULE_ASSESSMENTS} entries")
    result = []
    seen = set()
    for index, entry in enumerate(raw):
        item_name = f"{name}[{index}]"
        item = _mapping(entry, item_name)
        _keys(item, required={"time", "phase"}, name=item_name)
        time = _decimal(item["time"], f"{item_name}.time", nonnegative=True)
        phase = _text(item["phase"], f"{item_name}.phase")
        if phase not in ("baseline", "post_injury_confirmation", "longitudinal", "final", "terminal_primary", "post_withdrawal", "reinjury"):
            raise ValueError(f"{item_name}.phase is unsupported")
        if time in seen:
            raise ValueError(f"{name} contains a duplicate exact assessment time")
        seen.add(time)
        result.append({"time": time, "phase": phase})
    return sorted(result, key=lambda item: (item["time"], item["phase"]))


def _validate_primary_schedule(code: str, role: str, schedule: list[dict[str, Any]], maximum: Decimal, name: str) -> None:
    phases = [entry["phase"] for entry in schedule]
    times = [entry["time"] for entry in schedule]
    valid = False
    if code == "D1":
        valid = (
            len(schedule) >= 4 and phases[0] == "baseline" and phases[1] == "post_injury_confirmation"
            and phases[-1] == "final" and all(phase == "longitudinal" for phase in phases[2:-1])
            and times[0] == 0 and 0 < times[1] < maximum
        )
    elif code == "D2":
        valid = phases in (["baseline", "final"], ["final"], ["terminal_primary"]) and (phases != ["baseline", "final"] or times[0] == 0)
    elif code in ("D3", "D4", "D6"):
        valid = phases in (["final"], ["terminal_primary"])
    elif code == "D5":
        if role in BARRIER_FUNCTION_ROLES:
            valid = phases == ["baseline", "final"] and times[0] == 0
        else:
            valid = len(phases) == 1 and phases[0] in ("terminal_primary", "final")
    if not valid or not times or times[-1] != maximum or any(time > maximum for time in times):
        raise ValueError(f"{name} has an invalid {code}/{role} prespecified primary schedule or final horizon")


def _normalize_scoped_outcomes(value: Any, allowed: set[str] | frozenset[str], name: str) -> dict[str, Any]:
    raw = _mapping(value, name)
    _keys(raw, required=set(allowed), name=name)
    result = {}
    for outcome in sorted(allowed):
        item = _mapping(raw[outcome], f"{name}.{outcome}")
        _keys(item, required={"applicable", "rationale"}, name=f"{name}.{outcome}")
        result[outcome] = {
            "applicable": _boolean(item["applicable"], f"{name}.{outcome}.applicable"),
            "rationale": _text(item["rationale"], f"{name}.{outcome}.rationale", maximum=4000),
        }
    return result


def _normalize_research_scope(value: Any, maximum: Decimal) -> dict[str, Any]:
    raw = _mapping(value, "research_scope")
    _keys(raw, required={
        "description", "domain_applicability", "schedules", "vascular_neural_subscopes", "mechanical_endpoint_scope",
        "barrier_function_scope", "adverse_outcome_scope", "rationale",
    }, name="research_scope")
    app_raw = _mapping(raw["domain_applicability"], "research_scope.domain_applicability")
    _keys(app_raw, required=set(DOMAIN_CODES), name="research_scope.domain_applicability")
    applicability = {}
    for code, domain in DOMAIN_CODES.items():
        name = f"research_scope.domain_applicability.{code}"
        item = _mapping(app_raw[code], name)
        fields = {"applicable", "rationale", "arm_ids", "stratum_ids", "mirrored_domain_codes"}
        _keys(item, required=fields, name=name)
        applicable = _boolean(item["applicable"], f"{name}.applicable")
        mirrors = _ids(item["mirrored_domain_codes"], f"{name}.mirrored_domain_codes", maximum=6)
        if code != "D7" and mirrors:
            raise ValueError(f"{name} only D7 declares primary mirrors")
        if code == "D7" and any(member not in DOMAIN_CODES or member == "D7" for member in mirrors):
            raise ValueError(f"{name}.mirrored_domain_codes may contain only D1 through D6")
        normalized = {
            "applicable": applicable,
            "rationale": _text(item["rationale"], f"{name}.rationale", maximum=4000),
            "arm_ids": _ids(item["arm_ids"], f"{name}.arm_ids", maximum=MAX_ARMS),
            "stratum_ids": _ids(item["stratum_ids"], f"{name}.stratum_ids", maximum=MAX_STRATA),
            "mirrored_domain_codes": mirrors,
        }
        if not applicable and any(normalized[field] for field in ("arm_ids", "stratum_ids", "mirrored_domain_codes")):
            raise ValueError(f"{name} not-applicable scope requires empty arm/stratum/mirror lists")
        if applicable and code != "D7" and code in ("D3", "D4") and not normalized["arm_ids"]:
            # Empty scoped conditional records remain not_assessed, but a declared
            # positive applicability with no arms is retained for gate failure.
            pass
        applicability[code] = normalized
    if any(not applicability[code]["applicable"] for code in CORE_CODES):
        raise ValueError("D1, D2, D5, and D6 core applicability is mandatory")
    if applicability["D7"]["applicable"]:
        expected = sorted(code for code in DOMAIN_CODES if code != "D7" and applicability[code]["applicable"])
        if applicability["D7"]["mirrored_domain_codes"] != expected or not set(CORE_CODES).issubset(expected):
            raise ValueError("D7 must exactly mirror every applicable primary domain and at least D1,D2,D5,D6")
    schedules_raw = _mapping(raw["schedules"], "research_scope.schedules")
    _keys(schedules_raw, required={code for code in DOMAIN_CODES if code != "D7"}, name="research_scope.schedules")
    schedules = {}
    for code in DOMAIN_CODES:
        if code == "D7":
            continue
        domain = DOMAIN_CODES[code]
        role_map = _mapping(schedules_raw[code], f"research_scope.schedules.{code}")
        allowed_roles = set(REQUIRED_ROLES[domain]) | set(PROXY_ROLES)
        if any(role not in allowed_roles for role in role_map):
            raise ValueError(f"research_scope.schedules.{code} contains an incompatible role")
        schedules[code] = {}
        for role, schedule_raw in role_map.items():
            name = f"research_scope.schedules.{code}.{role}"
            schedule = _schedule(schedule_raw, name)
            _validate_primary_schedule(code, role, schedule, maximum, name)
            schedules[code][role] = schedule
    vascular_neural_raw = _mapping(raw["vascular_neural_subscopes"], "research_scope.vascular_neural_subscopes")
    _keys(vascular_neural_raw, required={"vascular", "neural"}, name="research_scope.vascular_neural_subscopes")
    vascular_neural = {}
    for subscope in ("vascular", "neural"):
        item = _mapping(vascular_neural_raw[subscope], f"research_scope.vascular_neural_subscopes.{subscope}")
        fields = {"applicable", "rationale"} | ({"response_kinds"} if subscope == "neural" else set())
        _keys(item, required=fields, name=f"research_scope.vascular_neural_subscopes.{subscope}")
        response_kinds = _ids(item["response_kinds"], "research_scope.vascular_neural_subscopes.neural.response_kinds", maximum=3) if subscope == "neural" else []
        if any(kind not in ("sensory", "autonomic", "motor") for kind in response_kinds):
            raise ValueError("neural response kinds must be sensory, autonomic, or declared-relevant motor")
        vascular_neural[subscope] = {
            "applicable": _boolean(item["applicable"], f"research_scope.vascular_neural_subscopes.{subscope}.applicable"),
            "rationale": _text(item["rationale"], f"research_scope.vascular_neural_subscopes.{subscope}.rationale", maximum=4000),
            **({"response_kinds": response_kinds} if subscope == "neural" else {}),
        }
    if applicability["D4"]["applicable"] and not any(vascular_neural[subscope]["applicable"] for subscope in ("vascular", "neural")):
        raise ValueError("D4 applicability requires a prospective vascular and/or neural subscope")
    if not applicability["D4"]["applicable"] and any(vascular_neural[subscope]["applicable"] for subscope in ("vascular", "neural")):
        raise ValueError("D4 N/A requires vascular and neural prospective N/A scopes")
    if vascular_neural["neural"]["applicable"] and not vascular_neural["neural"]["response_kinds"]:
        raise ValueError("applicable neural scope requires declared sensory/autonomic/motor response relevance")
    mechanical_scope = _normalize_scoped_outcomes(raw["mechanical_endpoint_scope"], MECHANICAL_ENDPOINT_KINDS, "research_scope.mechanical_endpoint_scope")
    barrier_scope = _normalize_scoped_outcomes(raw["barrier_function_scope"], BARRIER_FUNCTION_ROLES, "research_scope.barrier_function_scope")
    adverse_scope = _normalize_scoped_outcomes(raw["adverse_outcome_scope"], ADVERSE_OUTCOMES, "research_scope.adverse_outcome_scope")
    return {
        "description": _text(raw["description"], "research_scope.description", maximum=4000),
        "domain_applicability": applicability, "schedules": schedules, "vascular_neural_subscopes": vascular_neural,
        "mechanical_endpoint_scope": mechanical_scope, "barrier_function_scope": barrier_scope, "adverse_outcome_scope": adverse_scope,
        "rationale": _text(raw["rationale"], "research_scope.rationale", maximum=4000),
    }


def _normalize_persistent_durability(value: Any) -> dict[str, Any] | None:
    if value is None:
        return None
    item = _mapping(value, "withdrawal_design.persistent_support_durability")
    fields = {"persistent_phase_id", "origin_time", "post_withdrawal_times", "post_withdrawal_elapsed_times", "final_horizon", "persistent_support_ids", "control_scope_ids", "provenance", "rationale"}
    _keys(item, required=fields, name="withdrawal_design.persistent_support_durability")
    origin = _decimal(item["origin_time"], "withdrawal_design.persistent_support_durability.origin_time", nonnegative=True)
    times = _times(item["post_withdrawal_times"], "withdrawal_design.persistent_support_durability.post_withdrawal_times")
    elapsed = _times(item["post_withdrawal_elapsed_times"], "withdrawal_design.persistent_support_durability.post_withdrawal_elapsed_times")
    final = _decimal(item["final_horizon"], "withdrawal_design.persistent_support_durability.final_horizon", positive=True)
    if len(times) < 2 or len(times) != len(elapsed) or times[-1] != final or any(time <= origin for time in times):
        raise ValueError("persistent-support durability requires its own origin and later observations without a universal duration threshold")
    for absolute, relative in zip(times, elapsed, strict=True):
        if relative <= 0 or not _exact_sum_equal([(absolute, 1), (origin, -1)], [(relative, 1)]):
            raise ValueError("persistent-support durability absolute/elapsed chronology is not exact decimal arithmetic")
    return {
        "persistent_phase_id": _text(item["persistent_phase_id"], "withdrawal_design.persistent_support_durability.persistent_phase_id"),
        "origin_time": origin, "post_withdrawal_times": times, "post_withdrawal_elapsed_times": elapsed, "final_horizon": final,
        "persistent_support_ids": _ids(item["persistent_support_ids"], "withdrawal_design.persistent_support_durability.persistent_support_ids", maximum=64),
        "control_scope_ids": _ids(item["control_scope_ids"], "withdrawal_design.persistent_support_durability.control_scope_ids", maximum=MAX_ARMS),
        "provenance": _provenance(item["provenance"], "withdrawal_design.persistent_support_durability.provenance"),
        "rationale": _text(item["rationale"], "withdrawal_design.persistent_support_durability.rationale", maximum=4000),
    }


def _normalize_implant_removal(value: Any) -> dict[str, Any] | None:
    if value is None:
        return None
    item = _mapping(value, "withdrawal_design.implant_removal_event")
    _keys(item, required={"event_id", "implant_id", "removal_time", "provenance", "rationale"}, name="withdrawal_design.implant_removal_event")
    return {
        "event_id": _text(item["event_id"], "withdrawal_design.implant_removal_event.event_id"),
        "implant_id": _text(item["implant_id"], "withdrawal_design.implant_removal_event.implant_id"),
        "removal_time": _decimal(item["removal_time"], "withdrawal_design.implant_removal_event.removal_time", nonnegative=True),
        "provenance": _provenance(item["provenance"], "withdrawal_design.implant_removal_event.provenance"),
        "rationale": _text(item["rationale"], "withdrawal_design.implant_removal_event.rationale", maximum=4000),
    }


def _normalize_withdrawal(value: Any, maximum: Decimal, intervention: Mapping[str, Any]) -> dict[str, Any] | None:
    if value is None:
        return None
    item = _mapping(value, "withdrawal_design")
    fields = {
        "actual_final_administration_time", "administration_withdrawal_time", "withdrawal_event_id", "administration_cessation_status", "temporary_support_used",
        "temporary_support_removal_time", "persistent_implant", "post_withdrawal_times",
        "post_withdrawal_elapsed_times", "final_horizon", "control_scope_ids", "temporary_supports", "persistent_support_durability", "implant_removal_event", "provenance", "rationale",
    }
    _keys(item, required=fields, name="withdrawal_design")
    withdrawal_event_id = _text(item["withdrawal_event_id"], "withdrawal_design.withdrawal_event_id")
    administration_cessation_status = _text(item["administration_cessation_status"], "withdrawal_design.administration_cessation_status")
    if administration_cessation_status not in ("closed", "ongoing", "unknown"):
        raise ValueError("withdrawal_design.administration_cessation_status must be closed, ongoing, or unknown")
    final_administration = _decimal(item["actual_final_administration_time"], "withdrawal_design.actual_final_administration_time", nonnegative=True)
    cessation = _decimal(item["administration_withdrawal_time"], "withdrawal_design.administration_withdrawal_time", nullable=True, nonnegative=True)
    support_used = _boolean(item["temporary_support_used"], "withdrawal_design.temporary_support_used")
    support_removal = _decimal(item["temporary_support_removal_time"], "withdrawal_design.temporary_support_removal_time", nullable=True, nonnegative=True)
    times = _times(item["post_withdrawal_times"], "withdrawal_design.post_withdrawal_times")
    elapsed = _times(item["post_withdrawal_elapsed_times"], "withdrawal_design.post_withdrawal_elapsed_times")
    final = _decimal(item["final_horizon"], "withdrawal_design.final_horizon", positive=True)
    support_records = []
    for index, entry in enumerate(_sequence(item["temporary_supports"], "withdrawal_design.temporary_supports")):
        name = f"withdrawal_design.temporary_supports[{index}]"
        support = _mapping(entry, name)
        _keys(support, required={"support_id", "support_kind", "implant_id", "removal_or_completion_time", "persistent", "provenance", "rationale"}, name=name)
        support_records.append({
            "support_id": _text(support["support_id"], f"{name}.support_id"), "support_kind": _text(support["support_kind"], f"{name}.support_kind"),
            "implant_id": _nullable_text(support["implant_id"], f"{name}.implant_id"),
            "removal_or_completion_time": _decimal(support["removal_or_completion_time"], f"{name}.removal_or_completion_time", nullable=True, nonnegative=True),
            "persistent": _boolean(support["persistent"], f"{name}.persistent"), "provenance": _provenance(support["provenance"], f"{name}.provenance"),
            "rationale": _text(support["rationale"], f"{name}.rationale", maximum=4000),
        })
    support_records.sort(key=lambda entry: entry["support_id"])
    if len({entry["support_id"] for entry in support_records}) != len(support_records):
        raise ValueError("temporary support IDs must be unique and independently modeled")
    removed_supports = [entry for entry in support_records if not entry["persistent"]]
    persistent_supports = [entry for entry in support_records if entry["persistent"]]
    if any(entry["removal_or_completion_time"] is not None for entry in persistent_supports):
        raise ValueError("persistent support cannot acquire a fabricated removal/completion time")
    persistent_phase = _normalize_persistent_durability(item["persistent_support_durability"])
    implant_removal = _normalize_implant_removal(item["implant_removal_event"])
    persistent_implant = _boolean(item["persistent_implant"], "withdrawal_design.persistent_implant")
    if intervention["implant_state"] == "absent" and persistent_implant:
        raise ValueError("implant absent cannot coexist with persistent_implant=true")
    closed_support_times = [entry["removal_or_completion_time"] for entry in removed_supports if entry["removal_or_completion_time"] is not None]
    origin_candidates = closed_support_times + ([cessation] if cessation is not None else []) + ([implant_removal["removal_time"]] if implant_removal is not None else [])
    unassisted_origin = max(origin_candidates) if origin_candidates else None
    if cessation is not None and (final_administration > cessation or cessation > maximum):
        raise ValueError("withdrawal actual final administration/cessation must be ordered within the primary horizon")
    expected_support_removal = max(closed_support_times) if closed_support_times else None
    if support_used != bool(removed_supports) or support_removal != expected_support_removal or persistent_implant != bool(persistent_supports):
        raise ValueError("administration cessation and each temporary support removal/persistent status must independently agree")
    if len(times) < 2 or len(elapsed) != len(times) or times[-1] != final or any(time <= maximum for time in times) or unassisted_origin is not None and any(time <= unassisted_origin for time in times):
        raise ValueError("D7 requires at least two post-withdrawal observations after the primary boundary, including the exact final horizon")
    for absolute, relative in zip(times, elapsed, strict=True):
        if relative <= 0 or unassisted_origin is not None and not _exact_sum_equal([(absolute, 1), (unassisted_origin, -1)], [(relative, 1)]):
            raise ValueError("post-withdrawal absolute/elapsed chronology is not exact decimal arithmetic from the declared unassisted durability origin")
    if persistent_phase is not None and (persistent_phase["origin_time"] != cessation or any(time <= maximum for time in persistent_phase["post_withdrawal_times"])):
        raise ValueError("persistent-support durability must originate at administration cessation and occur after the primary boundary")
    implant_state = intervention["implant_state"]
    if implant_state == "absent" and (persistent_implant or implant_removal is not None):
        raise ValueError("implant absent cannot coexist with persistent_implant=true or an implant-removal event")
    if implant_state in ("present", "persistent") and implant_removal is not None:
        raise ValueError("present/persistent implant cannot declare an implant-removal event; implant_state must be removed")
    if implant_state in ("present", "persistent") and (
        not persistent_implant or persistent_phase is None or not persistent_supports
        or not any(item["persistent"] and item["implant_id"] == intervention["implant_id"] for item in support_records)
    ):
        raise ValueError("present/persistent implant requires persistent_implant=true, a measured nonempty implant support registry with exact implant identity, and matching persistent durability phase")
    if implant_state == "removed" and (
        persistent_implant or implant_removal is None or implant_removal["implant_id"] != intervention["implant_id"]
    ):
        raise ValueError("removed implant requires persistent_implant=false and an explicit measured implant-removal event with exact implant identity")
    if implant_removal is not None and implant_removal["provenance"]["record_kind"] != "measured":
        raise ValueError("implant-removal event provenance must be measured")
    return {
        "actual_final_administration_time": final_administration, "administration_withdrawal_time": cessation,
        "withdrawal_event_id": withdrawal_event_id, "administration_cessation_status": administration_cessation_status,
        "temporary_support_used": support_used, "temporary_support_removal_time": support_removal,
        "persistent_implant": persistent_implant, "temporary_supports": support_records, "persistent_support_durability": persistent_phase,
        "implant_removal_event": implant_removal,
        "post_withdrawal_times": times, "post_withdrawal_elapsed_times": elapsed, "final_horizon": final,
        "control_scope_ids": _ids(item["control_scope_ids"], "withdrawal_design.control_scope_ids", maximum=MAX_ARMS),
        "provenance": _provenance(item["provenance"], "withdrawal_design.provenance"),
        "rationale": _text(item["rationale"], "withdrawal_design.rationale", maximum=4000),
    }


def _normalize_reinjury(value: Any, maximum: Decimal, latest_durability: Decimal | None) -> dict[str, Any] | None:
    if value is None:
        return None
    item = _mapping(value, "reinjury_design")
    fields = {"challenge_id", "challenge_time", "post_reinjury_times", "final_horizon", "control_scope_ids", "provenance", "rationale"}
    _keys(item, required=fields, name="reinjury_design")
    times = _times(item["post_reinjury_times"], "reinjury_design.post_reinjury_times")
    challenge_time = _decimal(item["challenge_time"], "reinjury_design.challenge_time", nonnegative=True)
    final = _decimal(item["final_horizon"], "reinjury_design.final_horizon", positive=True)
    if challenge_time <= maximum or latest_durability is not None and challenge_time <= latest_durability:
        raise ValueError("reinjury challenge must occur after primary completion and after the declared durability origin/final phase")
    if len(times) < 2 or times[-1] != final or any(time <= challenge_time for time in times):
        raise ValueError("reinjury requires a separate later challenge and at least two later observations including its final horizon")
    return {
        "challenge_id": _text(item["challenge_id"], "reinjury_design.challenge_id"), "challenge_time": challenge_time,
        "post_reinjury_times": times, "final_horizon": final,
        "control_scope_ids": _ids(item["control_scope_ids"], "reinjury_design.control_scope_ids", maximum=MAX_ARMS),
        "provenance": _provenance(item["provenance"], "reinjury_design.provenance"),
        "rationale": _text(item["rationale"], "reinjury_design.rationale", maximum=4000),
    }


def _normalize_disposition(value: Any, name: str, id_field: str) -> dict[str, Any]:
    item = _mapping(value, name)
    fields = {id_field, "category", "event_time", "terminal_prescheduled", "reason", "provenance", "description"}
    _keys(item, required=fields, name=name)
    if item["category"] not in DISPOSITION_CATEGORIES:
        raise ValueError(f"{name}.category is unsupported")
    return {
        id_field: _text(item[id_field], f"{name}.{id_field}"), "category": item["category"],
        "event_time": _decimal(item["event_time"], f"{name}.event_time", nullable=True, nonnegative=True),
        "terminal_prescheduled": None if item["terminal_prescheduled"] is None else _boolean(item["terminal_prescheduled"], f"{name}.terminal_prescheduled"),
        "reason": _nullable_text(item["reason"], f"{name}.reason"),
        "provenance": _provenance(item["provenance"], f"{name}.provenance"),
        "description": _text(item["description"], f"{name}.description", maximum=4000),
    }


def _normalize_target_scope(value: Any) -> dict[str, Any]:
    item = _mapping(value, "target_scope")
    _keys(item, required={"target_tissue", "target_region", "in_vivo", "description"}, name="target_scope")
    target_tissue = _text(item["target_tissue"], "target_scope.target_tissue")
    target_region = _text(item["target_region"], "target_scope.target_region")
    if target_tissue != "cutaneous" or target_region not in CUTANEOUS_ANATOMICAL_SITES or not _boolean(item["in_vivo"], "target_scope.in_vivo"):
        raise ValueError("native v1 target scope is restricted to CUTANEOUS in-vivo wound repair/regeneration with an explicit cutaneous anatomical-site vocabulary; noncutaneous and ex-vivo targets are outside scope")
    return {
        "target_tissue": target_tissue, "target_region": target_region,
        "in_vivo": True, "description": _text(item["description"], "target_scope.description", maximum=4000),
    }


def _normalize_design_reporting(value: Any) -> dict[str, Any]:
    item = _mapping(value, "design_reporting")
    fields = {
        "sample_size_rationale_status", "sample_size_rationale", "allocation_selection_reporting_status",
        "allocation_selection_reporting", "stage_blinding_knowledge", "allocation_independent_counts", "provenance",
    }
    _keys(item, required=fields, name="design_reporting")
    result = {
        "sample_size_rationale_status": _text(item["sample_size_rationale_status"], "design_reporting.sample_size_rationale_status"),
        "sample_size_rationale": _text(item["sample_size_rationale"], "design_reporting.sample_size_rationale", maximum=4000),
        "allocation_selection_reporting_status": _text(item["allocation_selection_reporting_status"], "design_reporting.allocation_selection_reporting_status"),
        "allocation_selection_reporting": _text(item["allocation_selection_reporting"], "design_reporting.allocation_selection_reporting", maximum=4000),
        "provenance": _provenance(item["provenance"], "design_reporting.provenance"),
    }
    for field in ("sample_size_rationale_status", "allocation_selection_reporting_status"):
        if result[field] not in ("declared_complete", "incomplete"):
            raise ValueError(f"design_reporting.{field} must be declared_complete or incomplete")
    stages = _mapping(item["stage_blinding_knowledge"], "design_reporting.stage_blinding_knowledge")
    stage_names = {"allocation", "injury", "assay", "pathology", "mechanics", "clinical", "durability"}
    _keys(stages, required=stage_names, name="design_reporting.stage_blinding_knowledge")
    result["stage_blinding_knowledge"] = {}
    for stage in sorted(stage_names):
        entry = _mapping(stages[stage], f"design_reporting.stage_blinding_knowledge.{stage}")
        _keys(entry, required={"reporting_status", "knowledge_reporting"}, name=f"design_reporting.stage_blinding_knowledge.{stage}")
        if entry["reporting_status"] not in ("declared_complete", "incomplete"):
            raise ValueError(f"design_reporting.stage_blinding_knowledge.{stage}.reporting_status is unsupported")
        result["stage_blinding_knowledge"][stage] = {
            "reporting_status": entry["reporting_status"],
            "knowledge_reporting": _text(entry["knowledge_reporting"], f"design_reporting.stage_blinding_knowledge.{stage}.knowledge_reporting", maximum=4000),
        }
    counts = _mapping(item["allocation_independent_counts"], "design_reporting.allocation_independent_counts")
    _keys(counts, required=set(DOMAIN_CODES), name="design_reporting.allocation_independent_counts")
    result["allocation_independent_counts"] = {}
    for code in DOMAIN_CODES:
        entry = _mapping(counts[code], f"design_reporting.allocation_independent_counts.{code}")
        _keys(entry, required={"independent_organism_n", "independent_component_n", "nested_site_n", "rationale"}, name=f"design_reporting.allocation_independent_counts.{code}")
        result["allocation_independent_counts"][code] = {
            "independent_organism_n": _integer(entry["independent_organism_n"], f"design_reporting.allocation_independent_counts.{code}.independent_organism_n"),
            "independent_component_n": _integer(entry["independent_component_n"], f"design_reporting.allocation_independent_counts.{code}.independent_component_n"),
            "nested_site_n": _integer(entry["nested_site_n"], f"design_reporting.allocation_independent_counts.{code}.nested_site_n"),
            "rationale": _text(entry["rationale"], f"design_reporting.allocation_independent_counts.{code}.rationale", maximum=4000),
        }
    return result


def _normalize_geography(value: Any, name: str) -> dict[str, Any]:
    item = _mapping(value, name)
    _keys(item, required={"spatial_targets", "original_wound_boundary_id", "current_wound_boundary_id", "final_wound_boundary_id"}, name=name)
    targets = _ids(item["spatial_targets"], f"{name}.spatial_targets", maximum=len(SPATIAL_TARGETS))
    if not targets or any(target not in SPATIAL_TARGETS for target in targets):
        raise ValueError(f"{name}.spatial_targets must use structured cutaneous wound geography")
    return {
        "spatial_targets": targets,
        "original_wound_boundary_id": _text(item["original_wound_boundary_id"], f"{name}.original_wound_boundary_id"),
        "current_wound_boundary_id": _text(item["current_wound_boundary_id"], f"{name}.current_wound_boundary_id"),
        "final_wound_boundary_id": _text(item["final_wound_boundary_id"], f"{name}.final_wound_boundary_id"),
    }


def _normalize_base_registries(document: Mapping[str, Any]) -> dict[str, Any]:
    species_id = document["species_id"]
    taxonomic_class = document["taxonomic_class"]
    design_class = document["design_class"]
    model_class = document["model_class"]
    strata = []
    stratum_fields = {
        "stratum_id", "species_id", "taxonomic_class", "strain_or_model", "sex", "developmental_stage_or_age",
        "comorbidity", "injury_type", "injury_depth", "injury_size", "anatomical_site", "regenerative_stage",
        "follow_up_context", "provenance", "description",
    }
    for index, item in enumerate(_registry(document["strata"], "strata", "stratum_id", MAX_STRATA)):
        name = f"strata[{index}]"
        _keys(item, required=stratum_fields, name=name)
        if item["species_id"] != species_id or item["taxonomic_class"] != taxonomic_class:
            raise ValueError(f"{name} cannot pool or convert species/taxonomic class")
        record = {field: _text(item[field], f"{name}.{field}") for field in sorted(stratum_fields - {"provenance", "description"})}
        if record["anatomical_site"] not in CUTANEOUS_ANATOMICAL_SITES:
            raise ValueError(f"{name}.anatomical_site must be an explicit cutaneous site, not a noncutaneous target such as periodontal or limb-organ tissue")
        record.update(
            provenance=_provenance(item["provenance"], f"{name}.provenance"),
            description=_text(item["description"], f"{name}.description", maximum=4000),
        )
        strata.append(record)
    strata.sort(key=lambda item: item["stratum_id"])
    stratum_map = {item["stratum_id"]: item for item in strata}

    arms = []
    enrolled_owner: dict[str, str] = {}
    allocated_owner: dict[str, str] = {}
    arm_fields = {"arm_id", "role", "control_kind", "design_mode", "enrolled_organism_ids", "allocated_organism_ids", "provenance", "description"}
    for index, item in enumerate(_registry(document["arms"], "arms", "arm_id", MAX_ARMS)):
        name = f"arms[{index}]"
        _keys(item, required=arm_fields, name=name)
        if item["role"] not in ARM_ROLES or item["design_mode"] not in ("parallel_independent", "paired_within_organism"):
            raise ValueError(f"{name} role/design mode is unsupported")
        paired = item["role"] == "paired_treated_injured_control"
        if paired != (item["design_mode"] == "paired_within_organism"):
            raise ValueError(f"{name} paired role and paired design mode must agree")
        expected_control = "paired_injured" if paired else "matched_injured" if item["role"] == "injured_control" else "native_uninjured" if item["role"] == "native_reference" else None
        if item["control_kind"] != expected_control:
            raise ValueError(f"{name}.control_kind does not exactly match its arm role")
        enrolled = _ids(item["enrolled_organism_ids"], f"{name}.enrolled_organism_ids", maximum=MAX_ORGANISMS)
        allocated = _ids(item["allocated_organism_ids"], f"{name}.allocated_organism_ids", maximum=MAX_ORGANISMS)
        if not set(allocated).issubset(enrolled):
            raise ValueError(f"{name} allocated organisms must be a subset of enrollment")
        for organism_id in enrolled:
            if organism_id in enrolled_owner:
                raise ValueError(f"organism {organism_id} is enrolled in multiple arms; paired designs cannot double-count n")
            enrolled_owner[organism_id] = item["arm_id"]
        for organism_id in allocated:
            if organism_id in allocated_owner:
                raise ValueError(f"organism {organism_id} is allocated in multiple arms")
            allocated_owner[organism_id] = item["arm_id"]
        arms.append({
            "arm_id": item["arm_id"], "role": item["role"], "control_kind": item["control_kind"], "design_mode": item["design_mode"],
            "enrolled_organism_ids": enrolled, "allocated_organism_ids": allocated,
            "provenance": _provenance(item["provenance"], f"{name}.provenance"),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        })
    arms.sort(key=lambda item: item["arm_id"])

    components = []
    component_fields = {"component_id", "arm_id", "stratum_id", "component_kind", "provenance", "description"}
    for index, item in enumerate(_registry(document["assignment_components"], "assignment_components", "component_id", MAX_COMPONENTS)):
        name = f"assignment_components[{index}]"
        _keys(item, required=component_fields, name=name)
        if item["stratum_id"] not in stratum_map or item["component_kind"] not in ("assignment", "injury_process", "native_reference"):
            raise ValueError(f"{name} has an orphan stratum or unsupported component kind")
        components.append({
            "component_id": item["component_id"], "arm_id": _text(item["arm_id"], f"{name}.arm_id"), "stratum_id": item["stratum_id"],
            "component_kind": item["component_kind"], "provenance": _provenance(item["provenance"], f"{name}.provenance"),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        })
    components.sort(key=lambda item: item["component_id"])

    organisms = []
    organism_fields = {
        "organism_id", "stratum_id", "arm_id", "cohort_kind", "assignment_component_id", "injury_component_id",
        "exposure_allocation_class", "design_record_id", "terminal_selection_time", "terminal_selection_rule", "parent_allocation_id",
        "selected_for_terminal_cohort", "nonselected_reason", "cage_id", "litter_id", "housing_id", "operator_id", "injury_run_id", "enrolled", "allocated", "treated",
        "randomized", "sham_procedure", "research_biopsy", "necropsy", "provenance", "description",
    }
    for index, item in enumerate(_registry(document["organisms"], "organisms", "organism_id", MAX_ORGANISMS)):
        name = f"organisms[{index}]"
        _keys(item, required=organism_fields, name=name)
        if item["stratum_id"] not in stratum_map or item["cohort_kind"] not in COHORT_KINDS - {"all_allocated"}:
            raise ValueError(f"{name} has an orphan stratum or unsupported cohort")
        record = {
            "organism_id": item["organism_id"], "stratum_id": item["stratum_id"],
            "arm_id": _text(item["arm_id"], f"{name}.arm_id"), "cohort_kind": item["cohort_kind"],
            "exposure_allocation_class": _text(item["exposure_allocation_class"], f"{name}.exposure_allocation_class"),
            "design_record_id": _text(item["design_record_id"], f"{name}.design_record_id"),
            "terminal_selection_time": _decimal(item["terminal_selection_time"], f"{name}.terminal_selection_time", nullable=True, nonnegative=True),
            "terminal_selection_rule": _nullable_text(item["terminal_selection_rule"], f"{name}.terminal_selection_rule"),
            "parent_allocation_id": _text(item["parent_allocation_id"], f"{name}.parent_allocation_id"),
            "selected_for_terminal_cohort": _boolean(item["selected_for_terminal_cohort"], f"{name}.selected_for_terminal_cohort"),
            "nonselected_reason": _nullable_text(item["nonselected_reason"], f"{name}.nonselected_reason"),
            "assignment_component_id": _text(item["assignment_component_id"], f"{name}.assignment_component_id"),
            "injury_component_id": _nullable_text(item["injury_component_id"], f"{name}.injury_component_id"),
            **{field: _nullable_text(item[field], f"{name}.{field}") for field in CONFOUND_FIELDS},
            **{field: _boolean(item[field], f"{name}.{field}") for field in ("enrolled", "allocated", "treated", "randomized", "sham_procedure", "research_biopsy", "necropsy")},
            "provenance": _provenance(item["provenance"], f"{name}.provenance"),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        }
        if model_class == "human":
            if any(record[field] is not None for field in ("cage_id", "litter_id", "housing_id", "injury_run_id")):
                raise ValueError(f"{name} human records cannot fabricate cage/litter/housing/injury-run metadata")
            if design_class == "human_observational" and any(record[field] for field in ("randomized", "sham_procedure", "research_biopsy", "necropsy")):
                raise ValueError(f"{name} human observational records cannot invent randomization, sham, research biopsy, or necropsy")
        else:
            if any(record[field] is None for field in ("cage_id", "litter_id", "housing_id", "operator_id")):
                raise ValueError(f"{name} animal cage/litter/housing/operator identities are mandatory")
        organisms.append(record)
    organisms.sort(key=lambda item: item["organism_id"])
    organism_map = {item["organism_id"]: item for item in organisms}
    if set(enrolled_owner) != set(organism_map) or any(not item["enrolled"] for item in organisms):
        raise ValueError("every organism must have exactly one structured enrolled arm")
    if set(allocated_owner) != {item["organism_id"] for item in organisms if item["allocated"]}:
        raise ValueError("global allocation ownership must exactly match allocated=true organisms")

    sites = []
    site_fields = {
        "site_id", "organism_id", "stratum_id", "arm_id", "site_role", "anatomical_site", "injury_type", "injury_depth",
        "injury_size", "injury_run_id", "pair_id", "paired_site_id", "geography", "provenance", "description",
    }
    for index, item in enumerate(_registry(document["wound_sites"], "wound_sites", "site_id", MAX_SITES)):
        name = f"wound_sites[{index}]"
        _keys(item, required=site_fields, name=name)
        if item["site_role"] not in SITE_ROLES:
            raise ValueError(f"{name}.site_role is unsupported")
        record = {
            "site_id": item["site_id"], "organism_id": _text(item["organism_id"], f"{name}.organism_id"),
            "stratum_id": _text(item["stratum_id"], f"{name}.stratum_id"), "arm_id": _text(item["arm_id"], f"{name}.arm_id"),
            "site_role": item["site_role"],
            **{field: _text(item[field], f"{name}.{field}") for field in ("anatomical_site", "injury_type", "injury_depth", "injury_size")},
            "injury_run_id": _nullable_text(item["injury_run_id"], f"{name}.injury_run_id"),
            "pair_id": _nullable_text(item["pair_id"], f"{name}.pair_id"), "paired_site_id": _nullable_text(item["paired_site_id"], f"{name}.paired_site_id"),
            "geography": _normalize_geography(item["geography"], f"{name}.geography"),
            "provenance": _provenance(item["provenance"], f"{name}.provenance"),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        }
        sites.append(record)
    sites.sort(key=lambda item: item["site_id"])

    organism_dispositions = []
    for index, item in enumerate(_registry(document["organism_dispositions"], "organism_dispositions", "organism_id", MAX_DISPOSITIONS)):
        record = _normalize_disposition(item, f"organism_dispositions[{index}]", "organism_id")
        organism_dispositions.append(record)
    organism_dispositions.sort(key=lambda item: item["organism_id"])
    wound_dispositions = []
    for index, item in enumerate(_registry(document["wound_dispositions"], "wound_dispositions", "site_id", MAX_DISPOSITIONS)):
        wound_dispositions.append(_normalize_disposition(item, f"wound_dispositions[{index}]", "site_id"))
    wound_dispositions.sort(key=lambda item: item["site_id"])
    return {
        "strata": strata, "arms": arms, "assignment_components": components, "organisms": organisms,
        "wound_sites": sites, "organism_dispositions": organism_dispositions, "wound_dispositions": wound_dispositions,
    }


def _all_native_roles() -> set[str]:
    return set().union(*REQUIRED_ROLES.values()) | set(PROXY_ROLES)


def _normalize_requirements(value: Any, research_scope: Mapping[str, Any]) -> list[dict[str, Any]]:
    records = []
    fields = {
        "requirement_id", "domain", "role", "arm_id", "stratum_id", "cohort_kind", "native_unit", "collection_mode", "mechanical_endpoint_kind",
        "schedule", "prespecified", "human_chronic_closure_definition", "mirrors_requirement_id", "challenge_kind",
        "withdrawal_event_id", "persistent_phase_id", "provenance", "description",
    }
    for index, item in enumerate(_registry(value, "requirements", "requirement_id", MAX_REQUIREMENTS)):
        name = f"requirements[{index}]"
        _keys(item, required=fields, name=name)
        domain = item["domain"]
        if domain not in EMPIRICAL_DOMAINS or item["role"] not in _all_native_roles() or item["cohort_kind"] not in COHORT_KINDS:
            raise ValueError(f"{name} has an unsupported domain, role, or cohort")
        if item["challenge_kind"] not in ("primary", "durability", "persistent_durability", "reinjury"):
            raise ValueError(f"{name}.challenge_kind is unsupported")
        record = {
            "requirement_id": item["requirement_id"], "domain": domain, "role": item["role"],
            "arm_id": _text(item["arm_id"], f"{name}.arm_id"), "stratum_id": _text(item["stratum_id"], f"{name}.stratum_id"),
            "cohort_kind": item["cohort_kind"], "native_unit": _text(item["native_unit"], f"{name}.native_unit", maximum=100),
            "collection_mode": _text(item["collection_mode"], f"{name}.collection_mode"),
            "mechanical_endpoint_kind": _text(item["mechanical_endpoint_kind"], f"{name}.mechanical_endpoint_kind"),
            "schedule": _schedule(item["schedule"], f"{name}.schedule"),
            "prespecified": _boolean(item["prespecified"], f"{name}.prespecified"),
            "human_chronic_closure_definition": _boolean(item["human_chronic_closure_definition"], f"{name}.human_chronic_closure_definition"),
            "mirrors_requirement_id": _nullable_text(item["mirrors_requirement_id"], f"{name}.mirrors_requirement_id"),
            "challenge_kind": item["challenge_kind"],
            "withdrawal_event_id": _nullable_text(item["withdrawal_event_id"], f"{name}.withdrawal_event_id"),
            "persistent_phase_id": _nullable_text(item["persistent_phase_id"], f"{name}.persistent_phase_id"),
            "provenance": _provenance(item["provenance"], f"{name}.provenance"),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        }
        expected_endpoint = MECHANICAL_ENDPOINT_BY_ROLE.get(record["role"], "none")
        if record["role"] == "native_mechanical_reference":
            if record["mechanical_endpoint_kind"] not in MECHANICAL_ENDPOINT_KINDS:
                raise ValueError(f"{name} native mechanical reference requires its own typed endpoint")
        elif record["mechanical_endpoint_kind"] != expected_endpoint:
            raise ValueError(f"{name} mechanical endpoint identity does not match its native role")
        primary = domain != D7
        if primary != (record["challenge_kind"] == "primary") or primary == (record["mirrors_requirement_id"] is not None):
            raise ValueError(f"{name} primary and D7 mirror/challenge identities are inconsistent")
        if primary:
            code = next(code for code, value in DOMAIN_CODES.items() if value == domain)
            declared = research_scope["schedules"][code].get(record["role"])
            if declared is None or record["schedule"] != declared:
                raise ValueError(f"{name} schedule must exactly equal its prespecified research-scope role schedule")
        else:
            expected_phase = "reinjury" if record["challenge_kind"] == "reinjury" else "post_withdrawal"
            if not record["schedule"] or any(entry["phase"] != expected_phase for entry in record["schedule"]):
                raise ValueError(f"{name} D7 schedule must be exclusively {expected_phase}")
        if primary and (record["withdrawal_event_id"] is not None or record["persistent_phase_id"] is not None):
            raise ValueError(f"{name} primary requirement cannot bind a withdrawal event or persistent phase")
        if not primary:
            if record["challenge_kind"] == "durability" and (record["withdrawal_event_id"] is None or record["persistent_phase_id"] is not None):
                raise ValueError(f"{name} unassisted durability requires a bound withdrawal event and no persistent phase")
            if record["challenge_kind"] == "persistent_durability" and (record["withdrawal_event_id"] is None or record["persistent_phase_id"] is None):
                raise ValueError(f"{name} persistent durability requires both withdrawal event and persistent phase IDs")
            if record["challenge_kind"] == "reinjury" and (record["withdrawal_event_id"] is not None or record["persistent_phase_id"] is not None):
                raise ValueError(f"{name} reinjury must remain separate from withdrawal/persistent phase IDs")
        if record["human_chronic_closure_definition"] and not (domain in (D1, D7) and record["role"] == "epithelial_coverage_and_actual_closure"):
            raise ValueError(f"{name} chronic human closure definition is exclusive to D1 closure and its mirror")
        if record["cohort_kind"] == "all_allocated" and not (domain in (D6, D7) and record["role"] == "adverse_outcome_surveillance"):
            raise ValueError(f"{name} all_allocated is exclusive to full-denominator adverse surveillance")
        if record["cohort_kind"] in TERMINAL_COHORT_KINDS and domain != D7 and domain not in TERMINAL_COHORT_DOMAINS[record["cohort_kind"]]:
            raise ValueError(f"{name} {record['cohort_kind']} is incompatible with its domain")
        records.append(record)
    records.sort(key=lambda item: item["requirement_id"])
    return records


def _normalize_assays(value: Any, species_id: str) -> list[dict[str, Any]]:
    records = []
    fields = {
        "assay_id", "domain", "kind", "quantitative", "species_id", "matrix_appropriate", "measurement_target", "assay_principle",
        "spatial_target", "host_target_connection", "response_or_challenge", "mechanical_endpoint_kind", "signal_to_claimed_endpoint_relation",
        "origin_evidence_modality", "qc_profile", "provenance", "direct_empirical", "direct_measurement", "mirrors_assay_id", "description",
    }
    for index, item in enumerate(_registry(value, "assays", "assay_id", MAX_ASSAYS)):
        name = f"assays[{index}]"
        _keys(item, required=fields, name=name)
        if item["domain"] not in EMPIRICAL_DOMAINS or item["species_id"] != species_id:
            raise ValueError(f"{name} has an unsupported domain or cross-species assay")
        record = {
            "assay_id": item["assay_id"], "domain": item["domain"], "kind": _text(item["kind"], f"{name}.kind"),
            "quantitative": _boolean(item["quantitative"], f"{name}.quantitative"), "species_id": species_id,
            "matrix_appropriate": _boolean(item["matrix_appropriate"], f"{name}.matrix_appropriate"),
            **{field: _text(item[field], f"{name}.{field}") for field in (
                "measurement_target", "assay_principle", "spatial_target", "host_target_connection", "response_or_challenge",
                "mechanical_endpoint_kind", "signal_to_claimed_endpoint_relation", "origin_evidence_modality", "qc_profile",
            )},
            "provenance": _provenance(item["provenance"], f"{name}.provenance"), **_direct_flags(item, name),
            "mirrors_assay_id": _nullable_text(item["mirrors_assay_id"], f"{name}.mirrors_assay_id"),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        }
        if (item["domain"] == D7) != (record["mirrors_assay_id"] is not None):
            raise ValueError(f"{name} D7 assay mirrors and primary nonmirrors are mandatory")
        if record["spatial_target"] not in SPATIAL_TARGETS | {"not_applicable"} or record["mechanical_endpoint_kind"] not in MECHANICAL_ENDPOINT_KINDS | {"none"} or record["qc_profile"] not in QC_PROFILE_COMPONENTS:
            raise ValueError(f"{name} has an unsupported spatial/mechanical/QC profile")
        if record["origin_evidence_modality"] not in ("lineage_tracing", "human_clinical_origin_evidence", "not_applicable"):
            raise ValueError(f"{name}.origin_evidence_modality is unsupported")
        records.append(record)
    records.sort(key=lambda item: item["assay_id"])
    return records


def _required_qc_components(assay: Mapping[str, Any]) -> tuple[str, ...]:
    return tuple(sorted(BASE_QC_COMPONENTS | QC_BY_DOMAIN[assay["domain"]]))


def _normalize_qc(value: Any) -> list[dict[str, Any]]:
    records = []
    seen = set()
    fields = {"qc_id", "assay_id", "component", "status", "provenance", "direct_empirical", "direct_measurement", "mirrors_qc_id", "description"}
    for index, item in enumerate(_registry(value, "qc_records", "qc_id", MAX_QC_RECORDS)):
        name = f"qc_records[{index}]"
        _keys(item, required=fields, name=name)
        if item["component"] not in QC_COMPONENTS or item["status"] not in ("passed", "failed", "not_assessed", "unevaluable"):
            raise ValueError(f"{name} has an unsupported component or status")
        identity = (item["assay_id"], item["component"])
        if identity in seen:
            raise ValueError(f"{name} duplicates assay/component QC")
        seen.add(identity)
        records.append({
            "qc_id": item["qc_id"], "assay_id": _text(item["assay_id"], f"{name}.assay_id"), "component": item["component"],
            "status": item["status"], "provenance": _provenance(item["provenance"], f"{name}.provenance"), **_direct_flags(item, name),
            "mirrors_qc_id": _nullable_text(item["mirrors_qc_id"], f"{name}.mirrors_qc_id"),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        })
    records.sort(key=lambda item: item["qc_id"])
    return records


def _native_value(value: Any, name: str, quantitative: bool) -> Decimal | str | None:
    if value is None:
        return None
    return _decimal(value, name, nonnegative=True) if quantitative else _text(value, name, maximum=4000)


def _normalize_observations(value: Any) -> list[dict[str, Any]]:
    records = []
    per_organism: dict[str, int] = {}
    fields = {
        "observation_id", "domain", "requirement_id", "assay_id", "organism_id", "site_id", "scheduled_time", "actual_time",
        "phase", "status", "status_reason", "detection_status", "provenance", "direct_empirical", "direct_measurement",
        "native_value", "native_unit", "lod", "loq", "flags", "technical_artifact_kind", "technical_artifact_count",
        "assay_batch_ids", "imaging_batch_ids", "pathology_batch_ids", "mechanics_batch_ids", "nonresponse", "rebound",
        "recurrence", "graft_loss", "loss_to_follow_up", "durability_status", "withdrawal_event_id", "persistent_phase_id", "persistent_support_present", "persistent_support_ids", "mirrors_observation_id", "description",
    }
    for index, item in enumerate(_registry(value, "observations", "observation_id", MAX_OBSERVATIONS)):
        name = f"observations[{index}]"
        _keys(item, required=fields, name=name)
        if item["domain"] not in EMPIRICAL_DOMAINS or item["domain"] in (D6,) or item["status"] not in OBSERVATION_STATUSES or item["detection_status"] not in DETECTION_STATUSES or item["technical_artifact_kind"] not in ARTIFACT_KINDS:
            raise ValueError(f"{name} has an unsupported domain/status/detection/artifact")
        organism_id = _text(item["organism_id"], f"{name}.organism_id")
        per_organism[organism_id] = per_organism.get(organism_id, 0) + 1
        if per_organism[organism_id] > MAX_OBSERVATIONS_PER_ORGANISM:
            raise ValueError(f"observations for organism {organism_id} exceed {MAX_OBSERVATIONS_PER_ORGANISM}")
        record = {
            "observation_id": item["observation_id"], "domain": item["domain"],
            "requirement_id": _text(item["requirement_id"], f"{name}.requirement_id"), "assay_id": _text(item["assay_id"], f"{name}.assay_id"),
            "organism_id": organism_id, "site_id": _text(item["site_id"], f"{name}.site_id"),
            "scheduled_time": _decimal(item["scheduled_time"], f"{name}.scheduled_time", nonnegative=True),
            "actual_time": _decimal(item["actual_time"], f"{name}.actual_time", nonnegative=True),
            "phase": _text(item["phase"], f"{name}.phase"), "status": item["status"],
            "status_reason": _nullable_text(item["status_reason"], f"{name}.status_reason"), "detection_status": item["detection_status"],
            "provenance": _provenance(item["provenance"], f"{name}.provenance"), **_direct_flags(item, name),
            "native_value": item["native_value"], "native_unit": _text(item["native_unit"], f"{name}.native_unit", maximum=100),
            "lod": _decimal(item["lod"], f"{name}.lod", nullable=True, positive=True),
            "loq": _decimal(item["loq"], f"{name}.loq", nullable=True, positive=True), "flags": _flags(item["flags"], f"{name}.flags"),
            "technical_artifact_kind": item["technical_artifact_kind"],
            "technical_artifact_count": _integer(item["technical_artifact_count"], f"{name}.technical_artifact_count"),
            **{field: _ids(item[field], f"{name}.{field}", maximum=MAX_ASSAYS) for field in BATCH_FIELDS},
            **{field: _boolean(item[field], f"{name}.{field}") for field in ("nonresponse", "rebound", "recurrence", "graft_loss", "loss_to_follow_up")},
            "durability_status": _text(item["durability_status"], f"{name}.durability_status"),
            "withdrawal_event_id": _nullable_text(item["withdrawal_event_id"], f"{name}.withdrawal_event_id"),
            "persistent_phase_id": _nullable_text(item["persistent_phase_id"], f"{name}.persistent_phase_id"),
            "persistent_support_present": _boolean(item["persistent_support_present"], f"{name}.persistent_support_present"),
            "persistent_support_ids": _ids(item["persistent_support_ids"], f"{name}.persistent_support_ids", maximum=64),
            "mirrors_observation_id": _nullable_text(item["mirrors_observation_id"], f"{name}.mirrors_observation_id"),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        }
        if item["domain"] != D7 and record["mirrors_observation_id"] is not None:
            raise ValueError(f"{name} primary observations cannot mirror")

        if record["durability_status"] not in DURABILITY_STATUSES:
            raise ValueError(f"{name}.durability_status is unsupported")
        if item["domain"] != D7 and (record["durability_status"] != "primary" or record["withdrawal_event_id"] is not None or record["persistent_phase_id"] is not None or record["persistent_support_present"] or record["persistent_support_ids"]):
            raise ValueError(f"{name} primary observation cannot acquire durability/persistent-support status")
        records.append(record)
    records.sort(key=lambda item: item["observation_id"])
    return records


def _normalize_adverse_outcomes(value: Any, name: str) -> list[dict[str, Any]]:
    raw = _sequence(value, name)
    if len(raw) > len(ADVERSE_OUTCOMES):
        raise ValueError(f"{name} exceeds the adverse-outcome registry")
    records = []
    seen = set()
    for index, entry in enumerate(raw):
        item_name = f"{name}[{index}]"
        item = _mapping(entry, item_name)
        _keys(item, required={"outcome", "status", "finding"}, name=item_name)
        if item["outcome"] not in ADVERSE_OUTCOMES or item["outcome"] in seen or item["status"] not in ("measured_present", "measured_absent", "not_assessed", "unknown", "unevaluable", "conflicting"):
            raise ValueError(f"{item_name} has an unsupported/duplicate outcome or status")
        seen.add(item["outcome"])
        measured = item["status"] in ("measured_present", "measured_absent")
        finding = _nullable_text(item["finding"], f"{item_name}.finding", maximum=4000)
        if measured != (finding is not None):
            raise ValueError(f"{item_name} measured presence/absence requires finding text; unknown remains null")
        records.append({"outcome": item["outcome"], "status": item["status"], "finding": finding})
    return sorted(records, key=lambda item: item["outcome"])


def _normalize_adverse_records(value: Any) -> list[dict[str, Any]]:
    records = []
    fields = {
        "adverse_id", "domain", "requirement_id", "assay_id", "organism_id", "site_id", "scheduled_time", "actual_time",
        "status", "status_reason", "native_ascertainment_denominator", "record_timing", "durability_status", "withdrawal_event_id", "persistent_phase_id", "persistent_support_present", "persistent_support_ids",
        "collection_mode", "animal_review", "human_review", "outcomes", "provenance", "direct_empirical", "direct_measurement", "assay_batch_ids", "imaging_batch_ids",
        "pathology_batch_ids", "mechanics_batch_ids", "mirrors_adverse_id", "description",
    }
    for index, item in enumerate(_registry(value, "adverse_records", "adverse_id", MAX_ADVERSE_RECORDS)):
        name = f"adverse_records[{index}]"
        _keys(item, required=fields, name=name)
        if item["domain"] not in (D6, D7) or item["status"] not in OBSERVATION_STATUSES:
            raise ValueError(f"{name} has an unsupported domain/status")
        animal_raw, human_raw = item["animal_review"], item["human_review"]
        if (animal_raw is None) == (human_raw is None):
            raise ValueError(f"{name} exactly one animal_review or human_review is required")
        animal_review = human_review = None
        if animal_raw is not None:
            review = _mapping(animal_raw, f"{name}.animal_review")
            review_fields = {"blinded", "qualified", "site_specific", "early_death_retained"}
            _keys(review, required=review_fields, name=f"{name}.animal_review")
            animal_review = {field: _boolean(review[field], f"{name}.animal_review.{field}") for field in review_fields}
        else:
            review = _mapping(human_raw, f"{name}.human_review")
            review_fields = {"standardized_clinical_surveillance", "clinically_obtained_tissue_only", "research_biopsy_or_necropsy_fabricated"}
            _keys(review, required=review_fields, name=f"{name}.human_review")
            human_review = {field: _boolean(review[field], f"{name}.human_review.{field}") for field in review_fields}
        record = {
            "adverse_id": item["adverse_id"], "domain": item["domain"],
            "requirement_id": _text(item["requirement_id"], f"{name}.requirement_id"), "assay_id": _text(item["assay_id"], f"{name}.assay_id"),
            "organism_id": _text(item["organism_id"], f"{name}.organism_id"), "site_id": _text(item["site_id"], f"{name}.site_id"),
            "scheduled_time": _decimal(item["scheduled_time"], f"{name}.scheduled_time", nonnegative=True),
            "actual_time": _decimal(item["actual_time"], f"{name}.actual_time", nonnegative=True), "status": item["status"],
            "status_reason": _nullable_text(item["status_reason"], f"{name}.status_reason"),
            "native_ascertainment_denominator": _integer(item["native_ascertainment_denominator"], f"{name}.native_ascertainment_denominator", nullable=True),
            "record_timing": _text(item["record_timing"], f"{name}.record_timing"),
            "durability_status": _text(item["durability_status"], f"{name}.durability_status"),
            "withdrawal_event_id": _nullable_text(item["withdrawal_event_id"], f"{name}.withdrawal_event_id"),
            "persistent_phase_id": _nullable_text(item["persistent_phase_id"], f"{name}.persistent_phase_id"),
            "persistent_support_present": _boolean(item["persistent_support_present"], f"{name}.persistent_support_present"),
            "persistent_support_ids": _ids(item["persistent_support_ids"], f"{name}.persistent_support_ids", maximum=64),
            "collection_mode": _text(item["collection_mode"], f"{name}.collection_mode"), "animal_review": animal_review, "human_review": human_review,
            "outcomes": _normalize_adverse_outcomes(item["outcomes"], f"{name}.outcomes"),
            "provenance": _provenance(item["provenance"], f"{name}.provenance"), **_direct_flags(item, name),
            **{field: _ids(item[field], f"{name}.{field}", maximum=MAX_ADVERSE_RECORDS) for field in BATCH_FIELDS},
            "mirrors_adverse_id": _nullable_text(item["mirrors_adverse_id"], f"{name}.mirrors_adverse_id"),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        }
        if (item["domain"] == D7) != (record["mirrors_adverse_id"] is not None):
            raise ValueError(f"{name} D7 adverse mirrors and primary nonmirrors are mandatory")
        if record["record_timing"] not in ("scheduled", "unscheduled_event") or record["durability_status"] not in DURABILITY_STATUSES:
            raise ValueError(f"{name} has unsupported adverse timing/durability status")
        if record["record_timing"] == "unscheduled_event" and item["domain"] != D6:
            raise ValueError(f"{name} unscheduled event-driven ascertainment belongs to primary D6 with scheduled denominator retention")
        if item["domain"] == D6 and (record["durability_status"] != "primary" or record["withdrawal_event_id"] is not None or record["persistent_phase_id"] is not None or record["persistent_support_present"] or record["persistent_support_ids"]):
            raise ValueError(f"{name} primary adverse record cannot acquire durability/persistent-support status")
        records.append(record)
    records.sort(key=lambda item: item["adverse_id"])
    return records


def _normalize_ledger(value: Any) -> dict[str, Any]:
    raw = _mapping(value, "evidence_ledger")
    _keys(raw, required=set(DOMAIN_LEDGER_KEYS.values()), name="evidence_ledger")
    result = {}
    fields = {
        "status", "provenance", "design", "treated_arm_ids", "comparator_arm_ids", "native_reference_arm_ids",
        "required_requirement_ids", "requirements_prespecified", "declared_common_completer_organism_ids", "limitations",
    }
    for domain, key in DOMAIN_LEDGER_KEYS.items():
        name = f"evidence_ledger.{key}"
        item = _mapping(raw[key], name)
        _keys(item, required=fields, name=name)
        result[key] = {
            "status": _status(item["status"], f"{name}.status"), "provenance": _provenance(item["provenance"], f"{name}.provenance"),
            "design": _design(item["design"], f"{name}.design"),
            "treated_arm_ids": _ids(item["treated_arm_ids"], f"{name}.treated_arm_ids", maximum=MAX_ARMS),
            "comparator_arm_ids": _ids(item["comparator_arm_ids"], f"{name}.comparator_arm_ids", maximum=MAX_ARMS),
            "native_reference_arm_ids": _ids(item["native_reference_arm_ids"], f"{name}.native_reference_arm_ids", maximum=MAX_ARMS),
            "required_requirement_ids": _ids(item["required_requirement_ids"], f"{name}.required_requirement_ids", maximum=MAX_REQUIREMENTS),
            "requirements_prespecified": _boolean(item["requirements_prespecified"], f"{name}.requirements_prespecified"),
            "declared_common_completer_organism_ids": _ids(item["declared_common_completer_organism_ids"], f"{name}.declared_common_completer_organism_ids", maximum=MAX_ORGANISMS),
            "limitations": _text(item["limitations"], f"{name}.limitations", maximum=4000),
        }
    return result


def _validate_global_ids(registries: Mapping[str, Any]) -> None:
    id_fields = {
        "strata": "stratum_id", "arms": "arm_id", "assignment_components": "component_id", "organisms": "organism_id",
        "wound_sites": "site_id",
        "requirements": "requirement_id", "assays": "assay_id", "qc_records": "qc_id", "observations": "observation_id",
        "adverse_records": "adverse_id",
    }
    seen: dict[str, str] = {}
    for registry, id_field in id_fields.items():
        for item in registries[registry]:
            identifier = item[id_field]
            if identifier in seen:
                raise ValueError(f"globally duplicate record ID {identifier} across {seen[identifier]} and {registry}")
            seen[identifier] = registry


def _validate_scope_links(document: Mapping[str, Any], registries: Mapping[str, Any]) -> None:
    arm_ids = {item["arm_id"] for item in registries["arms"]}
    stratum_ids = {item["stratum_id"] for item in registries["strata"]}
    requirement_ids = {item["requirement_id"] for item in registries["requirements"]}
    organism_ids = {item["organism_id"] for item in registries["organisms"]}
    applicability = document["research_scope"]["domain_applicability"]
    for code, scope in applicability.items():
        if not set(scope["arm_ids"]).issubset(arm_ids) or not set(scope["stratum_ids"]).issubset(stratum_ids):
            raise ValueError(f"research_scope.domain_applicability.{code} contains an orphan arm or stratum")
    if applicability["D7"]["applicable"]:
        primary_scopes = [applicability[code] for code in DOMAIN_CODES if code != "D7" and applicability[code]["applicable"]]
        expected_arms = sorted(set().union(*(set(scope["arm_ids"]) for scope in primary_scopes)))
        expected_strata = sorted(set().union(*(set(scope["stratum_ids"]) for scope in primary_scopes)))
        if applicability["D7"]["arm_ids"] != expected_arms or applicability["D7"]["stratum_ids"] != expected_strata:
            raise ValueError("D7 arm/stratum scope must exactly union every mirrored primary scope")
    for domain, key in DOMAIN_LEDGER_KEYS.items():
        entry = registries["evidence_ledger"][key]
        if set(entry["required_requirement_ids"]) - requirement_ids or set(entry["declared_common_completer_organism_ids"]) - organism_ids:
            raise ValueError(f"evidence_ledger.{key} contains an orphan requirement or completer organism")
        if any(arm_id not in arm_ids for field in ("treated_arm_ids", "comparator_arm_ids", "native_reference_arm_ids") for arm_id in entry[field]):
            raise ValueError(f"evidence_ledger.{key} contains an orphan arm")


def _validate_cross_references(registries: Mapping[str, Any], document: Mapping[str, Any]) -> None:
    strata = {item["stratum_id"]: item for item in registries["strata"]}
    arms = {item["arm_id"]: item for item in registries["arms"]}
    components = {item["component_id"]: item for item in registries["assignment_components"]}
    organisms = {item["organism_id"]: item for item in registries["organisms"]}
    sites = {item["site_id"]: item for item in registries["wound_sites"]}
    organism_dispositions = {item["organism_id"]: item for item in registries["organism_dispositions"]}
    wound_dispositions = {item["site_id"]: item for item in registries["wound_dispositions"]}
    requirements = {item["requirement_id"]: item for item in registries["requirements"]}
    assays = {item["assay_id"]: item for item in registries["assays"]}
    qc_records = {item["qc_id"]: item for item in registries["qc_records"]}
    observations = {item["observation_id"]: item for item in registries["observations"]}
    adverse_records = {item["adverse_id"]: item for item in registries["adverse_records"]}
    model_class = document["model_class"]
    design_class = document["design_class"]
    withdrawal = registries["withdrawal_design"]
    reinjury = registries["reinjury_design"]
    maximum = document["maximum_primary_followup"]
    persistent_final = withdrawal and withdrawal["persistent_support_durability"] and withdrawal["persistent_support_durability"]["final_horizon"]
    final_allowed = max(filter(None, [maximum, withdrawal and withdrawal["final_horizon"], persistent_final, reinjury and reinjury["final_horizon"]]))

    if design_class == "ex_vivo_construct" or model_class == "animal" and design_class != "animal_in_vivo" or model_class == "human" and design_class not in ("human_observational", "human_interventional"):
        if design_class != "ex_vivo_construct":
            raise ValueError("model_class and native design_class are inconsistent")
    for arm in arms.values():
        exact_enrolled = {item["organism_id"] for item in organisms.values() if item["arm_id"] == arm["arm_id"] and item["enrolled"]}
        exact_allocated = {item["organism_id"] for item in organisms.values() if item["arm_id"] == arm["arm_id"] and item["allocated"]}
        if set(arm["enrolled_organism_ids"]) != exact_enrolled or set(arm["allocated_organism_ids"]) != exact_allocated:
            raise ValueError(f"arm {arm['arm_id']} enrollment/allocation must exactly equal organism registry membership")
    design_record_ids = set()
    for organism in organisms.values():
        organism_id = organism["organism_id"]
        if organism["design_record_id"] in design_record_ids:
            raise ValueError(f"organism {organism_id} duplicates a structural design record identity")
        design_record_ids.add(organism["design_record_id"])
        arm = arms.get(organism["arm_id"])
        assignment = components.get(organism["assignment_component_id"])
        injury = components.get(organism["injury_component_id"])
        if arm is None or assignment is None or injury is None:
            raise ValueError(f"organism {organism_id} has an orphan arm/assignment/injury component")
        if model_class == "animal":
            expected_exposure = "animal_research_allocation"
        elif arm["role"] == "native_reference":
            expected_exposure = "native_uninjured_reference"
        elif design_class == "human_observational":
            expected_exposure = "observed_injured_clinical_comparator" if arm["role"] == "injured_control" else "observed_clinical_exposure"
        else:
            expected_exposure = "researcher_assigned_injured_control" if arm["role"] == "injured_control" else "researcher_assigned_intervention"
        if organism["exposure_allocation_class"] != expected_exposure:
            raise ValueError(f"organism {organism_id} exposure/allocation/design identity is incompatible with {design_class}; observed exposure cannot masquerade as assigned intervention or vice versa")
        terminal_cohort = organism["cohort_kind"] in TERMINAL_COHORT_KINDS
        if organism["parent_allocation_id"] != organism["arm_id"]:
            raise ValueError(f"organism {organism_id} terminal/nonselected accounting does not preserve parent allocation")
        if terminal_cohort and (
            not organism["selected_for_terminal_cohort"] or organism["terminal_selection_time"] is None
            or organism["terminal_selection_time"] > maximum or not organism["terminal_selection_rule"] or organism["nonselected_reason"] is not None
        ):
            raise ValueError(f"organism {organism_id} lacks prespecified terminal selection time/rule/parent allocation")
        if not terminal_cohort and (
            organism["selected_for_terminal_cohort"] or organism["terminal_selection_time"] is not None
            or organism["terminal_selection_rule"] is not None or not organism["nonselected_reason"]
        ):
            raise ValueError(f"organism {organism_id} nonselected terminal accounting is missing or inconsistent")
        if assignment["arm_id"] != organism["arm_id"] or assignment["stratum_id"] != organism["stratum_id"] or assignment["component_kind"] != "assignment":
            raise ValueError(f"organism {organism_id} assignment component crosses native scope")
        expected_injury_kind = "native_reference" if arm["role"] == "native_reference" else "injury_process"
        if injury["arm_id"] != organism["arm_id"] or injury["stratum_id"] != organism["stratum_id"] or injury["component_kind"] != expected_injury_kind:
            raise ValueError(f"organism {organism_id} injury/native component crosses native scope")
        if organism["treated"] != (arm["role"] in ("treated", "paired_treated_injured_control")):
            raise ValueError(f"organism {organism_id} treated flag contradicts arm role")
        if organism["operator_id"] is None:
            raise ValueError(f"organism {organism_id} requires an actual operator/injury-process identity")
        if model_class == "animal" and arm["role"] != "native_reference" and organism["injury_run_id"] is None:
            raise ValueError(f"organism {organism_id} animal injured scope requires injury_run_id")
        if arm["role"] == "native_reference" and organism["injury_run_id"] is not None:
            raise ValueError(f"organism {organism_id} native reference cannot acquire an injury run")
    if set(organism_dispositions) != set(organisms) or set(wound_dispositions) != set(sites):
        raise ValueError("exactly one authoritative disposition is required for every organism and wound/site")
    for organism_id, disposition in organism_dispositions.items():
        category = disposition["category"]
        event = disposition["event_time"]
        if organisms[organism_id]["cohort_kind"] in TERMINAL_COHORT_KINDS and (
            organisms[organism_id]["terminal_selection_time"] is None or event is None or organisms[organism_id]["terminal_selection_time"] >= event
        ):
            raise ValueError(f"organism {organism_id} terminal selection must be strictly before its terminal/destructive event, never at the event time")
        if category == "completed" and event != final_allowed or category != "unknown" and event is None:
            raise ValueError(f"organism {organism_id} completed/nonunknown disposition has an invalid event/final horizon")
        if event is not None and event > final_allowed or category == "unknown" and event is not None:
            raise ValueError(f"organism {organism_id} event is outside the final native horizon or unknown is laundered")
        if category == "destructive_sampling" and disposition["terminal_prescheduled"] is not True:
            raise ValueError(f"organism {organism_id} destructive sampling must be prespecified")
        if category == "destructive_sampling" and organisms[organism_id]["cohort_kind"] not in TERMINAL_COHORT_KINDS:
            raise ValueError(f"organism {organism_id} destructive sampling lacks a typed selected terminal cohort")
        if organisms[organism_id]["cohort_kind"] in TERMINAL_COHORT_KINDS and category == "completed":
            raise ValueError(f"organism {organism_id} selected terminal cohort cannot become a longitudinal completer")
        if category in ("excluded", "lost", "unknown") and not disposition["reason"]:
            raise ValueError(f"organism {organism_id} exclusion/loss/unknown requires a native reason")
    for site in sites.values():
        site_id = site["site_id"]
        organism = organisms.get(site["organism_id"])
        if organism is None or site["arm_id"] != organism["arm_id"] or site["stratum_id"] != organism["stratum_id"]:
            raise ValueError(f"wound/site {site_id} has an orphan or cross-scope organism/arm/stratum link")
        arm = arms[organism["arm_id"]]
        stratum = strata[site["stratum_id"]]
        expected_role = "native_reference" if arm["role"] == "native_reference" else "treated" if arm["role"] == "treated" else "injured_control" if arm["role"] == "injured_control" else site["site_role"]
        if site["site_role"] != expected_role or arm["role"] == "paired_treated_injured_control" and site["site_role"] == "native_reference":
            raise ValueError(f"wound/site {site_id} role contradicts its arm")
        if site["anatomical_site"] not in CUTANEOUS_ANATOMICAL_SITES:
            raise ValueError(f"wound/site {site_id} anatomical_site must be an explicit cutaneous site")
        if site["anatomical_site"] != stratum["anatomical_site"]:
            raise ValueError(f"wound/site {site_id} anatomical site contradicts its exact stratum")
        native = site["site_role"] == "native_reference"
        if native:
            if any(site[field] != "none" for field in ("injury_type", "injury_depth", "injury_size")) or site["injury_run_id"] is not None:
                raise ValueError(f"native reference site {site_id} cannot be relabeled as injured or preinjury baseline")
            if site["geography"]["spatial_targets"] != ["uninjured_reference"]:
                raise ValueError(f"native reference site {site_id} geography must remain uninjured_reference")
        elif any(site[field] != stratum[field] for field in ("injury_type", "injury_depth", "injury_size")) or site["injury_run_id"] != organism["injury_run_id"]:
            raise ValueError(f"wound/site {site_id} injury identity/run contradicts its exact organism/stratum")
        if not native and "uninjured_reference" in site["geography"]["spatial_targets"]:
            raise ValueError(f"injured site {site_id} cannot relabel itself as an uninjured reference")
        paired = arm["design_mode"] == "paired_within_organism"
        if paired:
            partner = sites.get(site["paired_site_id"])
            if site["pair_id"] is None or partner is None or partner["pair_id"] != site["pair_id"] or partner["paired_site_id"] != site_id or partner["organism_id"] != organism["organism_id"] or partner["site_role"] == site["site_role"]:
                raise ValueError(f"paired site {site_id} lacks an explicit reciprocal within-organism contralateral injured control")
        elif site["pair_id"] is not None or site["paired_site_id"] is not None:
            raise ValueError(f"parallel site {site_id} cannot acquire paired-control identities")
        site_disposition = wound_dispositions[site_id]
        organism_disposition = organism_dispositions[organism["organism_id"]]
        if site_disposition["category"] != organism_disposition["category"] or site_disposition["event_time"] != organism_disposition["event_time"]:
            raise ValueError(f"wound/site {site_id} disposition does not conserve its organism disposition")
    for requirement in requirements.values():
        requirement_id = requirement["requirement_id"]
        arm = arms.get(requirement["arm_id"])
        if arm is None or requirement["stratum_id"] not in strata:
            raise ValueError(f"requirement {requirement_id} has an orphan arm/stratum")
        if model_class == "human" and requirement["collection_mode"] not in HUMAN_COLLECTION_MODES or model_class == "animal" and requirement["collection_mode"] not in ANIMAL_COLLECTION_MODES:
            raise ValueError(f"requirement {requirement_id} collection mode is not native to its human/animal design")
        if requirement["human_chronic_closure_definition"] and model_class != "human":
            raise ValueError(f"requirement {requirement_id} animal records cannot acquire the scoped human chronic closure definition")
        if requirement["domain"] != D7:
            if requirement["role"] not in REQUIRED_ROLES[requirement["domain"]] | PROXY_ROLES:
                raise ValueError(f"requirement {requirement_id} role is incompatible with its domain")
            if arm["role"] == "native_reference" and requirement["role"] != "native_mechanical_reference" or arm["role"] != "native_reference" and requirement["role"] == "native_mechanical_reference":
                raise ValueError(f"requirement {requirement_id} native mechanical reference and arm role disagree")
            if requirement["cohort_kind"] in TERMINAL_COHORT_KINDS and requirement["collection_mode"] != requirement["cohort_kind"] and not (model_class == "human" and requirement["collection_mode"] == "clinical_tissue"):
                raise ValueError(f"requirement {requirement_id} terminal cohort requires matching destructive collection or declared clinical tissue")
            if requirement["collection_mode"] in TERMINAL_COHORT_KINDS and requirement["cohort_kind"] != requirement["collection_mode"]:
                raise ValueError(f"requirement {requirement_id} destructive collection requires the same typed terminal cohort")
            if requirement["cohort_kind"] in TERMINAL_COHORT_KINDS and [entry["phase"] for entry in requirement["schedule"]] != ["terminal_primary"]:
                raise ValueError(f"requirement {requirement_id} typed terminal assays require one prespecified terminal_primary observation")
            if requirement["domain"] == D6 and [entry["phase"] for entry in requirement["schedule"]] != ["final"]:
                raise ValueError(f"requirement {requirement_id} scheduled adverse denominator surveillance requires the final phase")
            if requirement["role"] in set(MECHANICAL_ENDPOINT_BY_ROLE) | {"native_mechanical_reference"}:
                expected_phase = "terminal_primary" if requirement["collection_mode"] == "terminal_mechanics" else "final"
                if [entry["phase"] for entry in requirement["schedule"]] != [expected_phase]:
                    raise ValueError(f"requirement {requirement_id} mechanical collection and terminal/final phase disagree")
            continue
        source = requirements.get(requirement["mirrors_requirement_id"])
        if source is None or source["domain"] == D7:
            raise ValueError(f"requirement {requirement_id} has an orphan or nonprimary mirror")
        for field in ("role", "arm_id", "stratum_id", "cohort_kind", "native_unit", "collection_mode", "mechanical_endpoint_kind", "prespecified", "human_chronic_closure_definition"):
            if requirement[field] != source[field]:
                raise ValueError(f"requirement {requirement_id} does not preserve primary {field}")
        if requirement["challenge_kind"] == "durability":
            design = withdrawal
        elif requirement["challenge_kind"] == "persistent_durability":
            design = withdrawal and withdrawal["persistent_support_durability"]
        else:
            design = reinjury
        if design is None:
            raise ValueError(f"requirement {requirement_id} lacks its exact withdrawal/persistent-durability/reinjury design")
        times = design["post_reinjury_times"] if requirement["challenge_kind"] == "reinjury" else design["post_withdrawal_times"]
        if [entry["time"] for entry in requirement["schedule"]] != times:
            raise ValueError(f"requirement {requirement_id} D7 schedule does not exactly match its declared phase design")
        if requirement["challenge_kind"] in ("durability", "persistent_durability") and requirement["withdrawal_event_id"] != withdrawal["withdrawal_event_id"]:
            raise ValueError(f"requirement {requirement_id} withdrawal event is not bound to the declared cessation definition")
        if requirement["challenge_kind"] == "persistent_durability" and requirement["persistent_phase_id"] != design["persistent_phase_id"]:
            raise ValueError(f"requirement {requirement_id} persistent phase ID does not match the explicit phase definition")
    for assay in assays.values():
        if assay["domain"] == D7:
            source = assays.get(assay["mirrors_assay_id"])
            if source is None or source["domain"] == D7:
                raise ValueError(f"assay {assay['assay_id']} has an orphan/nonprimary mirror")
            for field in (
                "kind", "quantitative", "species_id", "matrix_appropriate", "measurement_target", "assay_principle", "spatial_target",
                "host_target_connection", "response_or_challenge", "mechanical_endpoint_kind", "signal_to_claimed_endpoint_relation",
                "origin_evidence_modality", "qc_profile",
            ):
                if assay[field] != source[field]:
                    raise ValueError(f"assay {assay['assay_id']} does not preserve primary {field}")
        elif assay["mirrors_assay_id"] is not None:
            raise ValueError(f"assay {assay['assay_id']} primary assay cannot mirror")
    for qc in registries["qc_records"]:
        assay = assays.get(qc["assay_id"])
        if assay is None:
            raise ValueError(f"QC {qc['qc_id']} has an orphan assay")
        if assay["domain"] == D7:
            if qc["mirrors_qc_id"] is None and qc["component"] in QC_BY_DOMAIN[D7]:
                continue
            source = qc_records.get(qc["mirrors_qc_id"])
            if source is None or source["component"] != qc["component"] or source["assay_id"] != assay["mirrors_assay_id"]:
                raise ValueError(f"QC {qc['qc_id']} does not exactly mirror primary assay QC")
        elif qc["mirrors_qc_id"] is not None:
            raise ValueError(f"QC {qc['qc_id']} primary record cannot mirror")
    for observation in observations.values():
        observation_id = observation["observation_id"]
        requirement = requirements.get(observation["requirement_id"])
        assay = assays.get(observation["assay_id"])
        organism = organisms.get(observation["organism_id"])
        site = sites.get(observation["site_id"])
        if requirement is None or assay is None or organism is None or site is None:
            raise ValueError(f"observation {observation_id} has an orphan requirement/assay/organism/site")
        if observation["domain"] != requirement["domain"] or assay["domain"] != observation["domain"] or requirement["arm_id"] != organism["arm_id"] or requirement["stratum_id"] != organism["stratum_id"] or site["organism_id"] != organism["organism_id"]:
            raise ValueError(f"observation {observation_id} crosses domain/arm/stratum/organism/site scope")
        if assay["kind"] != f"{requirement['role']}_native_assay":
            raise ValueError(f"observation {observation_id} assay kind does not match native role")
        observation["native_value"] = _native_value(observation["native_value"], f"observation {observation_id}.native_value", assay["quantitative"])
        if observation["domain"] == D7:
            source = observations.get(observation["mirrors_observation_id"])
            if source is None and requirement["cohort_kind"] not in TERMINAL_COHORT_KINDS:
                raise ValueError(f"observation {observation_id} has an orphan/nonprimary mirror or replaces organism/site")
            if source is not None:
                if source["domain"] == D7 or source["organism_id"] != organism["organism_id"] or source["site_id"] != site["site_id"]:
                    raise ValueError(f"observation {observation_id} has an orphan/nonprimary mirror or replaces organism/site")
                if source["requirement_id"] != requirement["mirrors_requirement_id"] or source["assay_id"] != assay["mirrors_assay_id"]:
                    raise ValueError(f"observation {observation_id} mirror does not preserve requirement/assay identity")
                for field in ("native_unit", "technical_artifact_kind", "technical_artifact_count", *BATCH_FIELDS):
                    if observation[field] != source[field]:
                        raise ValueError(f"observation {observation_id} mirror does not preserve {field}")
        elif observation["mirrors_observation_id"] is not None:
            raise ValueError(f"observation {observation_id} primary observation cannot mirror")
    for record in adverse_records.values():
        adverse_id = record["adverse_id"]
        requirement = requirements.get(record["requirement_id"])
        assay = assays.get(record["assay_id"])
        organism = organisms.get(record["organism_id"])
        site = sites.get(record["site_id"])
        if requirement is None or assay is None or organism is None or site is None:
            raise ValueError(f"adverse record {adverse_id} has an orphan requirement/assay/organism/site")
        if record["domain"] != requirement["domain"] or assay["domain"] != record["domain"] or requirement["arm_id"] != organism["arm_id"] or requirement["stratum_id"] != organism["stratum_id"] or site["organism_id"] != organism["organism_id"]:
            raise ValueError(f"adverse record {adverse_id} crosses native scope")
        if assay["kind"] != "adverse_outcome_surveillance_native_assay" or record["collection_mode"] != requirement["collection_mode"]:
            raise ValueError(f"adverse record {adverse_id} assay/collection role mismatch")
        if model_class == "animal" and record["animal_review"] is None or model_class == "human" and record["human_review"] is None:
            raise ValueError(f"adverse record {adverse_id} human/animal review identity mismatch")
        if record["domain"] == D7:
            source = adverse_records.get(record["mirrors_adverse_id"])
            if source is None or source["domain"] != D6 or source["organism_id"] != organism["organism_id"] or source["site_id"] != site["site_id"]:
                raise ValueError(f"adverse record {adverse_id} has an orphan/nonprimary mirror or replaces organism/site")
            if source["requirement_id"] != requirement["mirrors_requirement_id"] or source["assay_id"] != assay["mirrors_assay_id"]:
                raise ValueError(f"adverse record {adverse_id} mirror does not preserve requirement/assay identity")
            for field in ("collection_mode", "animal_review", "human_review", *BATCH_FIELDS):
                if record[field] != source[field]:
                    raise ValueError(f"adverse record {adverse_id} mirror does not preserve {field}")
            if [item["outcome"] for item in record["outcomes"]] != [item["outcome"] for item in source["outcomes"]]:
                raise ValueError(f"adverse record {adverse_id} does not preserve every adverse outcome identity")


def _expected_flags(requirement: Mapping[str, Any], source: Mapping[str, Any] | None, model_class: str = "animal") -> set[str]:
    role = source["role"] if source is not None else requirement["role"]
    expected: set[str] = set()
    if role in ("calibrated_area_volume_depth", "epithelial_coverage_and_actual_closure"):
        expected.add("calibrated_longitudinal_geometry")
    elif role in REQUIRED_ROLES[D2]:
        expected.add("blinded_spatial_site_assessment")
    elif role == "wound_center_origin_and_developmental_morphology":
        expected.update({"wound_center_origin", "developmental_morphology", "de_novo_injured_field", "preexisting_displaced_excluded"})
        if model_class == "animal":
            expected.add("lineage_origin_resolved")
    elif role == "whole_mount_wound_center_geography":
        expected.update({"whole_mount_boundary_geography", "de_novo_injured_field"})
    elif role == "boundary_and_preexisting_appendage_exclusion":
        expected.update({"whole_mount_boundary_geography", "preexisting_displaced_excluded"})
    elif role == "appendage_maturation_and_patterning":
        expected.update({"de_novo_injured_field", "appendage_maturation_patterning"})
    elif role == "host_vascular_continuity":
        expected.add("host_vascular_continuity")
    elif role == "direct_perfusion":
        expected.add("direct_perfusion_oxygen_delivery")
    elif role == "oxygen_delivery":
        expected.add("direct_oxygen_delivery")
    elif role == "host_neural_continuity":
        expected.add("host_neural_connection")
    elif role == "target_reinnervation":
        expected.add("target_reinnervation")
    elif role in ("sensory_response", "autonomic_response", "motor_response"):
        expected.add("physiological_neural_response")
    elif role in set(MECHANICAL_ENDPOINT_BY_ROLE) | {"native_mechanical_reference"}:
        expected.add("force_deformation_failure_energy_elasticity_or_fatigue")
        if requirement["cohort_kind"] in TERMINAL_COHORT_KINDS:
            expected.add("prespecified_terminal_cohort")
        if role == "native_mechanical_reference":
            expected.add("native_mechanical_reference")
    elif role in BARRIER_FUNCTION_ROLES:
        if role == "epithelial_water_transport":
            expected.add("water_transport")
        elif role == "epithelial_tracer_transport":
            expected.add("tracer_transport")
        elif role == "epithelial_electrical_resistance":
            expected.add("electrical_barrier_resistance")
        elif role == "epithelial_microbial_exclusion":
            expected.add("microbial_exclusion")
        else:
            expected.add("site_appropriate_physiological_function")
    if requirement["domain"] == D7:
        if requirement["challenge_kind"] == "durability":
            expected.add("temporary_support_withdrawn")
        elif requirement["challenge_kind"] == "reinjury":
            expected.add("reinjury_challenge")
    return expected


def _expected_assay_endpoint(requirement: Mapping[str, Any], model_class: str) -> dict[str, str]:
    role = requirement["role"]
    expected = {
        "measurement_target": role, "assay_principle": "direct_native_measurement", "spatial_target": "original_wound_center",
        "host_target_connection": "not_applicable", "response_or_challenge": "not_applicable",
        "mechanical_endpoint_kind": "none", "signal_to_claimed_endpoint_relation": "direct_endpoint",
        "origin_evidence_modality": "not_applicable", "qc_profile": "other",
    }
    if role == "calibrated_area_volume_depth":
        expected.update(measurement_target="macroscopic_area_volume_depth", assay_principle="calibrated_longitudinal_geometry", qc_profile="clinical_closure")
    elif role == "epithelial_coverage_and_actual_closure":
        expected.update(measurement_target="epithelial_coverage_closure", assay_principle="calibrated_closure_assessment", qc_profile="clinical_closure")
    elif role == "wound_center_epithelial_continuity":
        expected.update(assay_principle="spatial_histomorphometry", qc_profile="spatial_pathology_origin")
    elif role == "native_margin_epithelial_continuity":
        expected.update(measurement_target="margin_epithelial_continuity", spatial_target="native_margin", assay_principle="spatial_histomorphometry", qc_profile="spatial_pathology_origin")
    elif role in REQUIRED_ROLES[D2]:
        expected.update(assay_principle="spatial_histopathology", qc_profile="spatial_pathology_origin", spatial_target="contracted_wound_edge" if role == "host_repair_interface" else "original_wound_center")
    elif role == "wound_center_origin_and_developmental_morphology":
        expected.update(
            measurement_target="de_novo_appendage_origin", assay_principle="developmental_morphology_origin_assessment",
            origin_evidence_modality="lineage_tracing" if model_class == "animal" else "human_clinical_origin_evidence", qc_profile="appendage",
        )
    elif role == "whole_mount_wound_center_geography":
        expected.update(measurement_target="whole_mount_appendage_geography", assay_principle="whole_mount_spatial_mapping", qc_profile="appendage")
    elif role == "boundary_and_preexisting_appendage_exclusion":
        expected.update(measurement_target="preexisting_displaced_appendage_exclusion", spatial_target="contracted_wound_edge", assay_principle="boundary_lineage_exclusion", qc_profile="appendage")
    elif role == "appendage_maturation_and_patterning":
        expected.update(assay_principle="developmental_morphology_patterning", qc_profile="appendage")
    elif role in VASCULAR_ROLES | NEURAL_ROLES:
        expected.update(assay_principle="host_vascular_or_neural_physiology", qc_profile="vascular_neural")
        if role == "host_vascular_continuity":
            expected.update(host_target_connection="host_vascular_continuous", signal_to_claimed_endpoint_relation="direct_host_connection")
        elif role == "direct_perfusion":
            expected.update(host_target_connection="host_vascular_continuous", response_or_challenge="perfusion")
        elif role == "oxygen_delivery":
            expected.update(host_target_connection="host_vascular_continuous", response_or_challenge="oxygen_delivery")
        elif role == "host_neural_continuity":
            expected.update(host_target_connection="host_neural_continuous", signal_to_claimed_endpoint_relation="direct_host_connection")
        elif role == "target_reinnervation":
            expected.update(host_target_connection="target_reinnervated", signal_to_claimed_endpoint_relation="direct_host_connection")
        else:
            expected.update(host_target_connection="target_reinnervated", response_or_challenge=role.removesuffix("_response"))
    elif role in set(MECHANICAL_ENDPOINT_BY_ROLE) | {"native_mechanical_reference"}:
        expected.update(
            measurement_target="native_mechanical_reference" if role == "native_mechanical_reference" else "mechanical_endpoint",
            assay_principle="mechanical_testing", spatial_target="uninjured_reference" if role == "native_mechanical_reference" else "original_wound_center",
            mechanical_endpoint_kind=requirement["mechanical_endpoint_kind"],
            signal_to_claimed_endpoint_relation="direct_native_reference" if role == "native_mechanical_reference" else "direct_endpoint", qc_profile="mechanical",
        )
    elif role in BARRIER_FUNCTION_ROLES:
        expected.update(assay_principle="cutaneous_barrier_function", qc_profile="transport" if role in ("epithelial_water_transport", "epithelial_tracer_transport") else "electrical" if role == "epithelial_electrical_resistance" else "microbial" if role == "epithelial_microbial_exclusion" else "other")
        expected["response_or_challenge"] = role.removeprefix("epithelial_")
    elif role == "adverse_outcome_surveillance":
        expected.update(measurement_target="adverse_surveillance", assay_principle="clinical_pathology_surveillance", qc_profile="clinical_adverse")
    return expected


def _endpoint_issues(assay: Mapping[str, Any], requirement: Mapping[str, Any], site: Mapping[str, Any], model_class: str) -> list[tuple[str, str]]:
    expected = _expected_assay_endpoint(requirement, model_class)
    if requirement["role"] != "adverse_outcome_surveillance":
        mismatches = {field: (assay[field], value) for field, value in expected.items() if assay[field] != value}
        if mismatches:
            return [("endpoint_identity_mismatch", f"Assay {assay['assay_id']} endpoint identity does not match {requirement['role']}: {sorted(mismatches)}; direct booleans cannot relabel a proxy as the claimed endpoint.")]
    else:
        for field in ("measurement_target", "assay_principle", "qc_profile"):
            if assay[field] != expected[field]:
                return [("endpoint_identity_mismatch", f"Assay {assay['assay_id']} adverse endpoint/QC identity mismatch.")]
    if assay["spatial_target"] not in site["geography"]["spatial_targets"]:
        return [("endpoint_geography_mismatch", f"Assay {assay['assay_id']} spatial target {assay['spatial_target']} is absent from site {site['site_id']} structured geography/boundaries.")]
    return []


def _qc_issues(assay: Mapping[str, Any], assays: Mapping[str, Mapping[str, Any]], qc_by_identity: Mapping[tuple[str, str], Mapping[str, Any]]) -> list[tuple[str, str]]:
    components = set(QC_PROFILE_COMPONENTS[assay["qc_profile"]])
    if assay["domain"] == D7:
        source = assays[assay["mirrors_assay_id"]]
        components.update(QC_PROFILE_COMPONENTS[source["qc_profile"]] | QC_BY_DOMAIN[D7])
    issues = []
    for component in sorted(components):
        qc = qc_by_identity.get((assay["assay_id"], component))
        if qc is None:
            issues.append(("missing_qc", f"Assay {assay['assay_id']} lacks required {component} QC."))
        elif qc["status"] != "passed" or qc["provenance"]["record_kind"] != "measured" or not qc["direct_empirical"] or not qc["direct_measurement"]:
            issues.append(("invalid_qc", f"Assay {assay['assay_id']} component {component} lacks direct measured passing QC."))
    return issues


DURABILITY_INCLUSION_BLOCKERS = frozenset({
    "unresolved_persistent_support_episode", "persistent_phase_identity_mismatch", "persistent_support_identity_mismatch",
    "persistent_support_definition_mismatch", "unassisted_withdrawal_not_closed", "persistent_withdrawal_not_closed",
    "unassisted_support_not_closed", "unassisted_withdrawal_event_unbound", "persistent_withdrawal_event_unbound",
    "durability_episode_identity_mismatch", "reinjury_withdrawal_phase_conflict", "implant_lifecycle_observation_after_removal",
})


def _durability_episode_issues(record: Mapping[str, Any], requirement: Mapping[str, Any], withdrawal: Mapping[str, Any] | None, label: str) -> list[tuple[str, str]]:
    if record["domain"] != D7:
        return []
    issues = []
    expected_status = {
        "durability": "unassisted_post_support_durability",
        "persistent_durability": "post_administration_durability_under_persistent_support",
        "reinjury": "reinjury",
    }[requirement["challenge_kind"]]
    if record["durability_status"] != expected_status:
        issues.append(("durability_episode_identity_mismatch", f"{label} declared durability status does not match its bound requirement."))
    if withdrawal is None:
        issues.append(("unassisted_withdrawal_not_closed", f"{label} has no explicit withdrawal definition."))
        return issues
    implant_removal = withdrawal["implant_removal_event"]
    if (
        implant_removal is not None
        and record["durability_status"] == "post_administration_durability_under_persistent_support"
        and record["actual_time"] >= implant_removal["removal_time"]
    ):
        issues.append(("implant_lifecycle_observation_after_removal", f"{label} is a persistent-support observation/adverse record at or after implant removal {implant_removal['removal_time']}; it cannot remain measured_eligible."))
    administration_closed = withdrawal["administration_cessation_status"] == "closed" and withdrawal["administration_withdrawal_time"] is not None
    persistent_supports = {item["support_id"] for item in withdrawal["temporary_supports"] if item["persistent"]}
    unresolved_supports = {item["support_id"] for item in withdrawal["temporary_supports"] if not item["persistent"] and item["removal_or_completion_time"] is None}
    if requirement["challenge_kind"] == "reinjury":
        if record["withdrawal_event_id"] is not None or record["persistent_phase_id"] is not None:
            issues.append(("reinjury_withdrawal_phase_conflict", f"{label} reinjury must not reuse withdrawal or persistent-phase identities."))
        return issues
    if record["withdrawal_event_id"] != withdrawal["withdrawal_event_id"]:
        code = "persistent_withdrawal_event_unbound" if requirement["challenge_kind"] == "persistent_durability" else "unassisted_withdrawal_event_unbound"
        issues.append((code, f"{label} is not bound to the explicit withdrawal event after administration cessation."))
    if requirement["challenge_kind"] == "durability":
        if not administration_closed:
            issues.append(("unassisted_withdrawal_not_closed", f"{label} administration has not independently stopped; elapsed-unassisted is unknown, not withdrawal time."))
        if record["persistent_phase_id"] is not None or record["persistent_support_present"] or record["persistent_support_ids"]:
            issues.append(("unassisted_support_not_closed", f"{label} carries persistent/unresolved support into an unassisted observation."))
        if persistent_supports or unresolved_supports:
            issues.append(("unassisted_support_not_closed", f"{label} declared support registry contains persistent or non-closed support: {sorted(persistent_supports | unresolved_supports)}."))
        return issues
    phase = withdrawal["persistent_support_durability"]
    if record["persistent_phase_id"] is None:
        issues.append(("unresolved_persistent_support_episode", f"{label} omits persistent_phase_id; support IDs {record['persistent_support_ids']} remain unresolved/unknown, never proof of withdrawal."))
    if not administration_closed:
        issues.append(("persistent_withdrawal_not_closed", f"{label} persistent-support durability lacks an independently closed administration cessation."))
    if phase is None or record["persistent_phase_id"] != phase["persistent_phase_id"]:
        issues.append(("persistent_phase_identity_mismatch", f"{label} persistent phase does not match an explicit phase definition."))
        return issues
    expected_ids = phase["persistent_support_ids"]
    if record["persistent_support_ids"] != expected_ids or not record["persistent_support_present"]:
        issues.append(("persistent_support_identity_mismatch", f"{label} support IDs/presence do not exactly match persistent phase {phase['persistent_phase_id']}."))
    if not expected_ids or not persistent_supports or set(expected_ids) != persistent_supports:
        issues.append(("persistent_support_definition_mismatch", f"{label} persistent phase and registry must each contain a nonempty exactly matching support set; empty/empty cannot pass vacuously."))
    return issues


def _observation_issues(
    observation: Mapping[str, Any], requirement: Mapping[str, Any], assay: Mapping[str, Any], organism: Mapping[str, Any], site: Mapping[str, Any],
    disposition: Mapping[str, Any], assays: Mapping[str, Mapping[str, Any]], requirements: Mapping[str, Mapping[str, Any]],
    qc_by_identity: Mapping[tuple[str, str], Mapping[str, Any]], model_class: str,
    withdrawal_design: Mapping[str, Any] | None, adverse_outcome_scope: Mapping[str, Mapping[str, Any]],
) -> list[tuple[str, str]]:
    label = f"Observation {observation['observation_id']}"
    issues = _qc_issues(assay, assays, qc_by_identity) + _endpoint_issues(assay, requirement, site, model_class) + _durability_episode_issues(observation, requirement, withdrawal_design, label)
    if any(item["provenance"]["record_kind"] != "measured" for item in (observation, requirement, assay, organism)) or not assay["direct_empirical"] or not assay["direct_measurement"] or not assay["matrix_appropriate"] or not observation["direct_empirical"] or not observation["direct_measurement"]:
        issues.append(("nonmeasured_or_indirect_record", f"{label} lacks independent direct measured provenance at requirement/assay/observation/organism level."))
    schedule_entry = {"time": observation["scheduled_time"], "phase": observation["phase"]}
    if schedule_entry not in requirement["schedule"] or observation["actual_time"] != observation["scheduled_time"]:
        issues.append(("schedule_mismatch", f"{label} actual time/phase does not exactly match its prespecified schedule."))
    if observation["native_unit"] != requirement["native_unit"]:
        issues.append(("native_unit_mismatch", f"{label} native unit differs from requirement; no conversion is performed."))
    measured = observation["status"] == "measured"
    detection, value = observation["detection_status"], observation["native_value"]
    lod, loq = observation["lod"], observation["loq"]
    if lod is not None and loq is not None and lod > loq:
        issues.append(("invalid_bounds", f"{label} LOD exceeds LOQ."))
    if not assay["quantitative"] and (lod is not None or loq is not None):
        issues.append(("invalid_qualitative_bounds", f"{label} qualitative record cannot carry numeric LOD/LOQ."))
    if measured:
        if detection == "positive" and (value is None or assay["quantitative"] and value <= 0):
            issues.append(("invalid_positive", f"{label} positive detection lacks a positive native result."))
        if detection == "negative" and value is None:
            issues.append(("null_negative", f"{label} measured negative cannot be null."))
        if detection == "observed_zero" and (not assay["quantitative"] or value != 0 or lod is not None or loq is not None):
            issues.append(("invalid_observed_zero", f"{label} observed_zero requires exact unbounded numeric zero."))
        if detection in ("below_lod", "below_loq") and (value is not None or lod is None and detection == "below_lod" or loq is None and detection == "below_loq"):
            issues.append(("invalid_bound_result", f"{label} below-bound result requires null value and exact bound."))
        if detection == "not_applicable":
            issues.append(("measured_detection_missing", f"{label} measured record lacks detection semantics."))
        if assay["quantitative"] and value is not None and ((lod is not None and value < lod) or (loq is not None and value < loq)) and detection == "positive":
            issues.append(("positive_below_bound", f"{label} positive native value is below LOD/LOQ."))
    elif value is not None or lod is not None or loq is not None or detection != "not_applicable":
        issues.append(("nonmeasured_value_laundering", f"{label} nonmeasured/competing record requires null value/bounds and not_applicable detection."))
    category = disposition["category"]
    event_time = disposition["event_time"]
    if event_time is not None and observation["actual_time"] > event_time:
        expected = f"competing_{category}"
        if category == "completed" or observation["status"] != expected:
            issues.append(("terminal_competing_outcome_required", f"{label} occurs after terminal disposition and requires matching explicit competing status."))
    if observation["status"].startswith("competing_"):
        if observation["status"] != f"competing_{category}" or event_time is None or observation["scheduled_time"] < event_time or not observation["status_reason"]:
            issues.append(("invalid_competing_outcome", f"{label} competing status does not match terminal disposition/horizon."))
    elif not measured and not observation["status_reason"]:
        issues.append(("missing_status_reason", f"{label} missing/unknown record requires a native reason."))
    if observation["technical_artifact_kind"] == "none" and observation["technical_artifact_count"] != 0 or observation["technical_artifact_kind"] != "none" and observation["technical_artifact_count"] <= 0:
        issues.append(("technical_artifact_mismatch", f"{label} nested technical artifacts require explicit count and never increase organism n."))
    source_requirement = requirements.get(requirement["mirrors_requirement_id"]) if requirement["domain"] == D7 else None
    if requirement["role"] in PROXY_ROLES:
        issues.append(("proxy_cannot_promote_gate", f"{label} is a proxy/model/construct record and cannot satisfy a mandatory native role."))
    else:
        expected_flags = _expected_flags(requirement, source_requirement, model_class)
        actual_flags = {field for field, enabled in observation["flags"].items() if enabled}
        role = source_requirement["role"] if source_requirement is not None else requirement["role"]
        if role == "epithelial_coverage_and_actual_closure":
            optional_flags = set()
            if observation["phase"] == "post_injury_confirmation":
                expected_flags.add("confirmed_open_post_injury")
            elif observation["phase"] in ("longitudinal", "final", "post_withdrawal", "reinjury"):
                optional_flags.add("actual_epithelial_closure")
                if requirement["human_chronic_closure_definition"]:
                    optional_flags.update({"closure_confirmation", "no_drainage", "no_dressing"})
            invalid_closure = not actual_flags.issubset(expected_flags | optional_flags) or not expected_flags.issubset(actual_flags)
            if observation["phase"] == "post_injury_confirmation" and "actual_epithelial_closure" in actual_flags:
                invalid_closure = True
            if "actual_epithelial_closure" in actual_flags and requirement["human_chronic_closure_definition"] and not {"closure_confirmation", "no_drainage", "no_dressing"}.issubset(actual_flags):
                invalid_closure = True
            if invalid_closure:
                issues.append(("phase_specific_closure_semantics", f"{label} does not preserve baseline/confirmed-open-post-injury/longitudinal/final closure semantics and any declared human confirmation/no-drainage/no-dressing definition."))
        elif actual_flags != expected_flags:
            issues.append(("domain_proxy_or_semantic_mismatch", f"{label} semantic flags {sorted(actual_flags)} do not exactly establish native role requirements {sorted(expected_flags)}; proxies cannot substitute."))
    durability_fields = ("nonresponse", "rebound", "recurrence", "graft_loss", "loss_to_follow_up")
    for field, outcome in (("graft_loss", "graft_loss"), ("recurrence", "reulceration")):
        if observation[field] and not adverse_outcome_scope[outcome]["applicable"]:
            issues.append(("populated_subscope_marked_not_applicable", f"{label} populates {field} while its prospective scope declares {outcome} not applicable; the state remains visible but cannot complete D7."))
    if observation["domain"] != D7 and any(observation[field] for field in durability_fields):
        issues.append(("durability_state_outside_withdrawal", f"{label} primary observation cannot acquire post-withdrawal states."))
    if observation["loss_to_follow_up"] and observation["status"] != "competing_lost":
        issues.append(("loss_to_follow_up_laundering", f"{label} loss-to-follow-up requires explicit competing_lost, not a measured/completer state."))
    return issues


def _adverse_issues(
    record: Mapping[str, Any], requirement: Mapping[str, Any], assay: Mapping[str, Any], organism: Mapping[str, Any], site: Mapping[str, Any],
    disposition: Mapping[str, Any], assays: Mapping[str, Mapping[str, Any]], qc_by_identity: Mapping[tuple[str, str], Mapping[str, Any]],
    model_class: str, withdrawal_design: Mapping[str, Any] | None, applicable_outcomes: frozenset[str],
) -> list[tuple[str, str]]:
    label = f"Adverse record {record['adverse_id']}"
    issues = _qc_issues(assay, assays, qc_by_identity) + _endpoint_issues(assay, requirement, site, model_class) + _durability_episode_issues(record, requirement, withdrawal_design, label)
    if any(item["provenance"]["record_kind"] != "measured" for item in (record, requirement, assay, organism)) or not record["direct_empirical"] or not record["direct_measurement"] or not assay["direct_empirical"] or not assay["direct_measurement"] or not assay["matrix_appropriate"]:
        issues.append(("nonmeasured_adverse_provenance", f"{label} lacks direct measured provenance at every contributing level."))
    measured = record["status"] == "measured"
    competing = record["status"].startswith("competing_")
    scheduled_times = [entry["time"] for entry in requirement["schedule"]]
    if record["actual_time"] != record["scheduled_time"] or record["record_timing"] == "scheduled" and record["scheduled_time"] not in scheduled_times:
        issues.append(("adverse_time_mismatch", f"{label} scheduled actual collection/surveillance differs from exact schedule."))
    if record["record_timing"] == "unscheduled_event" and (record["scheduled_time"] in scheduled_times or not record["status_reason"]):
        issues.append(("invalid_unscheduled_adverse_event", f"{label} unscheduled adverse evidence requires a distinct actual event time and explicit event reason."))
    if measured:
        if record["native_ascertainment_denominator"] != 1:
            issues.append(("adverse_full_denominator_required", f"{label} lacks site-native full denominator=1 ascertainment."))
        if any(item["status"] not in ("measured_present", "measured_absent") for item in record["outcomes"]):
            issues.append(("unknown_pathology_is_not_absence", f"{label} has unknown/not-assessed adverse outcomes; missing pathology is not absence or safety."))
    elif competing:
        if record["native_ascertainment_denominator"] is not None or any(item["status"] != "not_assessed" or item["finding"] is not None for item in record["outcomes"]):
            issues.append(("competing_adverse_laundering", f"{label} competing outcome requires null denominator and not_assessed/null outcomes."))
    else:
        issues.append(("adverse_ascertainment_incomplete", f"{label} is neither measured nor an explicit valid competing outcome."))
    if not measured and not record["status_reason"]:
        issues.append(("missing_adverse_status_reason", f"{label} nonmeasured/competing ascertainment requires a native reason."))
    category, event_time = disposition["category"], disposition["event_time"]
    if competing and (record["status"] != f"competing_{category}" or event_time is None or record["scheduled_time"] < event_time):
        issues.append(("invalid_competing_adverse_outcome", f"{label} competing status does not match terminal disposition."))
    if measured and event_time is not None and record["actual_time"] > event_time:
        issues.append(("adverse_after_terminal_disposition", f"{label} measured surveillance occurs after terminal disposition."))
    if not record["outcomes"]:
        issues.append(("empty_adverse_ascertainment", f"{label} has an empty outcome set; applicable D6 requires nonempty per-record ascertainment."))
    if {item["outcome"] for item in record["outcomes"]} != applicable_outcomes:
        issues.append(("adverse_outcome_coverage_mismatch", f"{label} must independently ascertain every prospectively applicable adverse outcome exactly once; genuine N/A outcomes stay out of the measured denominator."))
    if model_class == "animal":
        review = record["animal_review"]
        if any(not review[field] for field in ("blinded", "qualified", "site_specific", "early_death_retained")):
            issues.append(("incomplete_animal_pathology_review", f"{label} lacks blinded qualified site-specific pathology with early-death retention."))
    else:
        review = record["human_review"]
        if not review["standardized_clinical_surveillance"] or not review["clinically_obtained_tissue_only"] or review["research_biopsy_or_necropsy_fabricated"]:
            issues.append(("missing_human_clinical_ascertainment", f"{label} lacks standardized clinical surveillance/clinically obtained tissue only; research biopsy/necropsy cannot be fabricated."))
    return issues


def _build_indexes(registries: Mapping[str, Any], budget: _WorkBudget) -> dict[str, Any]:
    registry_names = (
        "arms", "organisms", "wound_sites", "organism_dispositions", "wound_dispositions", "requirements", "assays",
        "qc_records", "observations", "adverse_records",
    )
    work = 4 * sum(len(registries[name]) for name in registry_names)
    work += sum(len(item["enrolled_organism_ids"]) + len(item["allocated_organism_ids"]) for item in registries["arms"])
    work += sum(7 + (item["mirrors_requirement_id"] is not None) + len(item["schedule"]) for item in registries["requirements"])
    work += sum(2 + (item["mirrors_assay_id"] is not None) for item in registries["assays"])
    work += sum(2 + (item["mirrors_qc_id"] is not None) for item in registries["qc_records"])
    work += sum(7 + sum(item[field] is not None for field in CONFOUND_FIELDS) for item in registries["organisms"])
    work += sum(5 + (item["paired_site_id"] is not None) for item in registries["wound_sites"])
    work += sum(
        6 + (item["mirrors_observation_id"] is not None) + sum(len(item[field]) for field in BATCH_FIELDS)
        for item in registries["observations"]
    )
    work += sum(
        6 + (item["mirrors_adverse_id"] is not None) + sum(len(item[field]) for field in BATCH_FIELDS) + len(item["outcomes"])
        for item in registries["adverse_records"]
    )
    budget.charge_index(work)
    indexes = {
        "arms": {item["arm_id"]: item for item in registries["arms"]},
        "organisms": {item["organism_id"]: item for item in registries["organisms"]},
        "sites": {item["site_id"]: item for item in registries["wound_sites"]},
        "dispositions": {item["organism_id"]: item for item in registries["organism_dispositions"]},
        "requirements": {item["requirement_id"]: item for item in registries["requirements"]},
        "assays": {item["assay_id"]: item for item in registries["assays"]},
        "qc": {(item["assay_id"], item["component"]): item for item in registries["qc_records"]},
        "units_by_scope": {}, "sites_by_organism": {}, "requirements_by_scope": {}, "observations_by_key": {},
        "adverse_by_key": {}, "domain_requirements": {domain: [] for domain in EMPIRICAL_DOMAINS},
        "domain_observations": {domain: [] for domain in EMPIRICAL_DOMAINS},
        "domain_adverse": {domain: [] for domain in EMPIRICAL_DOMAINS},
        "domain_assays": {domain: [] for domain in EMPIRICAL_DOMAINS},
        "domain_qc": {domain: [] for domain in EMPIRICAL_DOMAINS},
        "unit_batches": {item["organism_id"]: {field: set() for field in BATCH_FIELDS} for item in registries["organisms"]},
        "assessed_organisms_by_arm": {item["arm_id"]: set() for item in registries["arms"]},
        "assessed_sites_by_arm": {item["arm_id"]: set() for item in registries["arms"]},
    }
    for organism in registries["organisms"]:
        key = (organism["arm_id"], organism["stratum_id"])
        indexes["units_by_scope"].setdefault(key, []).append(organism)
        indexes["sites_by_organism"][organism["organism_id"]] = []
    for site in registries["wound_sites"]:
        indexes["sites_by_organism"][site["organism_id"]].append(site)
    for requirement in registries["requirements"]:
        indexes["domain_requirements"][requirement["domain"]].append(requirement)
        key = (requirement["domain"], requirement["arm_id"], requirement["stratum_id"])
        indexes["requirements_by_scope"].setdefault(key, []).append(requirement)
    for assay in registries["assays"]:
        indexes["domain_assays"][assay["domain"]].append(assay)
    for qc in registries["qc_records"]:
        indexes["domain_qc"][indexes["assays"][qc["assay_id"]]["domain"]].append(qc)
    for observation in registries["observations"]:
        indexes["domain_observations"][observation["domain"]].append(observation)
        if observation["status"] == "measured":
            arm_id = indexes["organisms"][observation["organism_id"]]["arm_id"]
            indexes["assessed_organisms_by_arm"][arm_id].add(observation["organism_id"])
            indexes["assessed_sites_by_arm"][arm_id].add(observation["site_id"])
        key = (observation["domain"], observation["requirement_id"], observation["site_id"], observation["scheduled_time"])
        indexes["observations_by_key"].setdefault(key, []).append(observation)
        for field in BATCH_FIELDS:
            indexes["unit_batches"][observation["organism_id"]][field].update(observation[field])
    for record in registries["adverse_records"]:
        indexes["domain_adverse"][record["domain"]].append(record)
        if record["status"] == "measured":
            arm_id = indexes["organisms"][record["organism_id"]]["arm_id"]
            indexes["assessed_organisms_by_arm"][arm_id].add(record["organism_id"])
            indexes["assessed_sites_by_arm"][arm_id].add(record["site_id"])
        key = (record["domain"], record["requirement_id"], record["site_id"], record["scheduled_time"])
        indexes["adverse_by_key"].setdefault(key, []).append(record)
        for field in BATCH_FIELDS:
            indexes["unit_batches"][record["organism_id"]][field].update(record[field])
    return indexes


def _independence_accounting(registries: Mapping[str, Any], indexes: Mapping[str, Any], budget: _WorkBudget) -> dict[tuple[str, str], dict[str, Any]]:
    """Union every assignment/injury/process/batch alias before counting components."""
    units = registries["organisms"]
    alias_references = sum(2 + sum(organism[field] is not None for field in CONFOUND_FIELDS) for organism in units)
    alias_references += sum(
        len(item[field]) for registry in ("observations", "adverse_records") for item in registries[registry] for field in BATCH_FIELDS
    )
    budget.charge_graph(max(1, 2 * len(units) + 2 * alias_references), alias_references=alias_references)
    aliases_by_unit = {}
    for organism in units:
        organism_id = organism["organism_id"]
        aliases = {
            "assignment_component_id": {organism["assignment_component_id"]},
            "injury_component_id": {organism["injury_component_id"]},
        }
        for field in CONFOUND_FIELDS:
            aliases[field] = {organism[field]} if organism[field] is not None else set()
        for field in BATCH_FIELDS:
            aliases[field] = indexes["unit_batches"][organism_id][field]
        aliases_by_unit[organism_id] = aliases
    parent = {item["organism_id"]: item["organism_id"] for item in units}
    owners: dict[tuple[str, str, str], str] = {}
    owner_members: dict[tuple[str, str, str], set[str]] = {}

    def find(organism_id: str) -> str:
        root = organism_id
        while parent[root] != root:
            root = parent[root]
        while parent[organism_id] != organism_id:
            next_id = parent[organism_id]
            parent[organism_id] = root
            organism_id = next_id
        return root

    def union(left: str, right: str) -> None:
        left_root, right_root = find(left), find(right)
        if left_root != right_root:
            if left_root < right_root:
                parent[right_root] = left_root
            else:
                parent[left_root] = right_root

    for organism in units:
        organism_id = organism["organism_id"]
        for field, aliases in aliases_by_unit[organism_id].items():
            for alias in sorted(aliases):
                key = (organism["stratum_id"], field, alias)
                owner_members.setdefault(key, set()).add(organism_id)
                if key in owners:
                    union(owners[key], organism_id)
                else:
                    owners[key] = organism_id
    component_by_organism = {item["organism_id"]: find(item["organism_id"]) for item in units}
    result = {}
    for key, scope_units in indexes["units_by_scope"].items():
        allocated = [item for item in scope_units if item["allocated"]]
        assignment_n = len({item["assignment_component_id"] for item in allocated})
        injury_n = len({item["injury_component_id"] for item in allocated})
        components = {component_by_organism[item["organism_id"]] for item in allocated}
        codes = set()
        if len(allocated) < 2 or len(components) < 2:
            codes.add("insufficient_independent_organisms_or_components")
        for field in CONFOUND_FIELDS:
            values = {item[field] for item in allocated if item[field] is not None}
            if values and len(values) < 2:
                codes.add("arm_specific_confounding")
        result[key] = {
            "organism_n": len(allocated), "assignment_component_n": assignment_n, "injury_component_n": injury_n,
            "independent_component_n": len(components), "blocking_codes": codes,
            "component_by_organism": {item["organism_id"]: component_by_organism[item["organism_id"]] for item in allocated},
        }
    for (stratum_id, field, _alias), organism_ids in owner_members.items():
        if len(organism_ids) < 2:
            continue
        arms = {indexes["organisms"][organism_id]["arm_id"] for organism_id in organism_ids}
        code = "cross_arm_shared_independence_component" if field in CONFOUND_FIELDS else "assay_imaging_pathology_or_mechanics_batch_aliasing"
        if len(arms) > 1 or field in BATCH_FIELDS:
            for organism_id in organism_ids:
                organism = indexes["organisms"][organism_id]
                result[(organism["arm_id"], stratum_id)]["blocking_codes"].add(code)
    return result


def _empty_summary() -> dict[str, Any]:
    return {
        "cohort_accounting": [], "requirement_time_accounting": [], "analysis_denominators": [], "common_completer_map": [],
        "positive_detection_observation_ids": [], "negative_or_zero_detection_observation_ids": [],
        "unknown_missing_conflicting_observation_ids": [], "measured_present_adverse_record_ids": [],
        "common_completer_organism_ids_by_cohort": {}, "record_complete_organism_ids_union": [], "durability_status_inventory": {}, "durability_state_observation_ids": {}, "unresolved_persistent_support_episode_observation_ids": [], "unassisted_withdrawal_blocking_observation_ids": [], "required_combinations": 0, "independent_component_floor": 2,
        "completeness_floor_is_not_power": True, "gap_count": 0, "gaps": [], "gaps_truncated": False,
    }


def _applicability(document: Mapping[str, Any], domain: str) -> Mapping[str, Any]:
    code = next(code for code, value in DOMAIN_CODES.items() if value == domain)
    return document["research_scope"]["domain_applicability"][code]


def _disposition_counts(organism_ids: Sequence[str], dispositions: Mapping[str, Mapping[str, Any]]) -> dict[str, Any]:
    rows = [dispositions[organism_id] for organism_id in organism_ids]
    return {
        "organism_ids": sorted(organism_ids), "organism_n": len(organism_ids),
        **{f"{category}_organism_ids": sorted(item["organism_id"] for item in rows if item["category"] == category) for category in sorted(DISPOSITION_CATEGORIES)},
    }


def _base_issues(entry: Mapping[str, Any], domain: str, root_kind: str, issues: _Issues) -> None:
    if root_kind != "measured" or entry["provenance"]["record_kind"] != "measured":
        issues.add("nonmeasured_provenance", f"{domain} dataset/domain provenance is not independently measured.")
    if not entry["requirements_prespecified"]:
        issues.add("requirements_not_prespecified", f"{domain} requirements are not prespecified.")
    if entry["status"] != "sufficient_for_research_evidence":
        issues.add("domain_not_declared_sufficient", f"{domain} declared status is {entry['status']}; incomplete evidence cannot be promoted.")


def _design_reporting_gate_issues(
    domain: str, document: Mapping[str, Any], scopes: Sequence[tuple[str, str]], indexes: Mapping[str, Any],
    independence: Mapping[tuple[str, str], Mapping[str, Any]], issues: _Issues,
) -> None:
    reporting = document["design_reporting"]
    if reporting["provenance"]["record_kind"] != "measured":
        issues.add("design_reporting_provenance_not_measured", f"{domain} design/reporting provenance is not independently measured.")
    if reporting["sample_size_rationale_status"] != "declared_complete":
        issues.add("missing_sample_size_rationale", f"{domain} sample-size rationale reporting is incomplete; this is not a power calculation.")
    if reporting["allocation_selection_reporting_status"] != "declared_complete":
        issues.add("missing_allocation_selection_reporting", f"{domain} allocation/terminal-selection reporting is incomplete.")
    if any(entry["reporting_status"] != "declared_complete" for entry in reporting["stage_blinding_knowledge"].values()):
        issues.add("missing_stage_blinding_knowledge", f"{domain} stage-specific blinding knowledge reporting is incomplete; ARRIVE/WRAHPS compliance is not certified.")
    code = next(code for code, value in DOMAIN_CODES.items() if value == domain)
    declared = reporting["allocation_independent_counts"][code]
    organism_ids = {item["organism_id"] for arm_id, stratum_id in scopes for item in indexes["units_by_scope"].get((arm_id, stratum_id), []) if item["allocated"]}
    component_ids = {
        component for arm_id, stratum_id in scopes for component in independence.get((arm_id, stratum_id), {"component_by_organism": {}})["component_by_organism"].values()
    }
    site_ids = {site["site_id"] for organism_id in organism_ids for site in indexes["sites_by_organism"].get(organism_id, [])}
    actual = {"independent_organism_n": len(organism_ids), "independent_component_n": len(component_ids), "nested_site_n": len(site_ids)}
    if any(declared[field] != actual[field] for field in actual):
        issues.add("design_reporting_count_mismatch", f"{domain} per-analysis declared independent counts {declared} do not match derived {actual}.")


def _domain_gate(
    domain: str, document: Mapping[str, Any], registries: Mapping[str, Any], indexes: Mapping[str, Any],
    independence: Mapping[tuple[str, str], Mapping[str, Any]], observation_issue_map: Mapping[str, list[tuple[str, str]]],
    adverse_issue_map: Mapping[str, list[tuple[str, str]]], budget: _WorkBudget,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    key = DOMAIN_LEDGER_KEYS[domain]
    entry = registries["evidence_ledger"][key]
    applicability = _applicability(document, domain)
    domain_requirements = indexes["domain_requirements"][domain]
    domain_observations = indexes["domain_observations"][domain]
    domain_adverse = indexes["domain_adverse"][domain]
    domain_assays = indexes["domain_assays"][domain]
    domain_qc = indexes["domain_qc"][domain]
    mechanical_reference_applicable = any(item["applicable"] for item in document["research_scope"]["mechanical_endpoint_scope"].values())
    native_function_applicable = mechanical_reference_applicable or any(item["applicable"] for item in document["research_scope"]["barrier_function_scope"].values())
    populated = bool(domain_requirements or domain_observations or domain_adverse or domain_assays or domain_qc)
    if not applicability["applicable"]:
        extra = domain == D7 and (registries["withdrawal_design"] is not None or registries["reinjury_design"] is not None)
        reporting_issues = _Issues()
        _design_reporting_gate_issues(domain, document, [], indexes, independence, reporting_issues)
        reporting_conflict = "design_reporting_count_mismatch" in reporting_issues.codes
        conflict = populated or extra or reporting_conflict
        reasons = []
        codes = []
        if populated or extra:
            codes.append("populated_domain_marked_not_applicable")
            reasons.append("Populated requirements/assays/QC/observations/adverse/mirrors/withdrawal/reinjury records conflict with prospective N/A; populated records cannot be hidden by retrospective N/A.")
        if reporting_conflict:
            codes.append("design_reporting_count_mismatch")
            reasons.append(f"{domain} prospective N/A per-analysis independent counts do not match derived zero-scope counts.")
        gate = {
            "domain": domain, "applicable": False, "evidence_status": "insufficient" if conflict else "not_assessed",
            "gate_passed_for_research_evidence": False, "blocking_codes": codes,
            "blocking_reasons": reasons, "applicability": applicability, "limitations": entry["limitations"],
        }
        if conflict:
            budget.charge_blocking(len(reasons))
        return gate, _empty_summary(), {"required_combinations": 0, "candidate_scopes": 0, "blocking_reasons": len(gate["blocking_reasons"])}

    scopes = sorted((arm_id, stratum_id) for arm_id in applicability["arm_ids"] for stratum_id in applicability["stratum_ids"])
    budget.charge_candidates(domain, len(scopes))
    issues, gaps = _Issues(budget), _Gaps()
    if domain == D5 and not native_function_applicable:
        issues.add("missing_applicable_native_function_scope", "D5 is applicable but every mechanical, barrier, and other native function scope is N/A; at least one typed function scope and its records are required.")
    if domain == D6 and not any(item["applicable"] for item in document["research_scope"]["adverse_outcome_scope"].values()):
        issues.add("empty_applicable_adverse_outcome_scope", "D6 is applicable but has zero applicable adverse outcomes; empty per-record outcome sets cannot complete adverse ascertainment.")
    if domain in (D6, D7):
        graft_design = document["intervention"]["graft_or_flap_present"] or document["intervention"]["implant_present"]
        if any(document["research_scope"]["adverse_outcome_scope"][outcome]["applicable"] != graft_design for outcome in ("graft_loss", "graft_revision")):
            issues.add("graft_scope_design_state_mismatch", "Graft/flap/implant design state and prospective graft-loss/revision applicability must agree; populated N/A and vacuous absence are not allowed.")
    _design_reporting_gate_issues(domain, document, scopes, indexes, independence, issues)
    _base_issues(entry, domain, document["provenance"]["record_kind"], issues)
    if document["design_class"] == "ex_vivo_construct":
        issues.add("ex_vivo_construct_ineligible", f"{domain} ex-vivo constructs are outside native in-vivo animal/human gates.")
    arm_map = indexes["arms"]
    organism_map = indexes["organisms"]
    disposition_map = indexes["dispositions"]
    selected_arms = set(applicability["arm_ids"])
    treated = {arm_id for arm_id in selected_arms if arm_id in arm_map and arm_map[arm_id]["role"] in ("treated", "paired_treated_injured_control")}
    comparators = {arm_id for arm_id in selected_arms if arm_id in arm_map and arm_map[arm_id]["role"] in ("injured_control", "paired_treated_injured_control")}
    native = {arm_id for arm_id in selected_arms if arm_id in arm_map and arm_map[arm_id]["role"] == "native_reference"}
    if set(entry["treated_arm_ids"]) != treated or set(entry["comparator_arm_ids"]) != comparators or set(entry["native_reference_arm_ids"]) != native:
        issues.add("ledger_arm_scope_mismatch", f"{domain} ledger treated/injured-control/native arms do not exactly preserve declared scope.")
    if any(arm_map[arm_id]["design_mode"] == "paired_within_organism" for arm_id in selected_arms if arm_id in arm_map) and entry["design"]["mode"] != "paired_within_organism":
        issues.add("paired_design_not_explicit", f"{domain} paired assignments must remain explicit and cannot inflate organism n.")
    if not any(arm_map[arm_id]["design_mode"] == "paired_within_organism" for arm_id in selected_arms if arm_id in arm_map) and entry["design"]["mode"] != "parallel_independent":
        issues.add("parallel_design_mismatch", f"{domain} parallel arms require disjoint organisms and an explicit parallel design.")
    if set(entry["required_requirement_ids"]) != {item["requirement_id"] for item in domain_requirements}:
        issues.add("unselected_or_missing_requirement", f"{domain} every declared requirement must remain gate-selected.")
    for registry_name in ("strata", "arms", "assignment_components", "organisms", "wound_sites", "organism_dispositions", "wound_dispositions"):
        for item in registries[registry_name]:
            if item["provenance"]["record_kind"] != "measured":
                issues.add("nonmeasured_contributing_registry", f"{domain} {registry_name} provenance is not measured at its contributing level.")
    for requirement in domain_requirements:
        if requirement["provenance"]["record_kind"] != "measured" or not requirement["prespecified"]:
            issues.add("invalid_requirement_provenance_or_prespecification", f"{domain} requirement {requirement['requirement_id']} lacks direct measured provenance/prespecification.")
    for assay in domain_assays:
        issues.extend(_qc_issues(assay, indexes["assays"], indexes["qc"]))
        if assay["provenance"]["record_kind"] != "measured" or not assay["direct_empirical"] or not assay["direct_measurement"] or not assay["matrix_appropriate"]:
            issues.add("invalid_native_assay", f"{domain} assay {assay['assay_id']} lacks direct measured matrix-appropriate provenance.")
    for design in (registries["withdrawal_design"], registries["reinjury_design"]):
        if domain == D7 and design is not None and design["provenance"]["record_kind"] != "measured":
            issues.add("nonmeasured_phase_design_provenance", "D7 withdrawal/reinjury design provenance is not measured.")
    if domain == D7 and registries["withdrawal_design"] is not None:
        for support in registries["withdrawal_design"]["temporary_supports"]:
            if support["provenance"]["record_kind"] != "measured":
                issues.add("nonmeasured_support_provenance", f"D7 support {support['support_id']} provenance is {support['provenance']['record_kind']}; support identity, cessation/removal, and durability origins must be measured declarations.")
        implant_removal = registries["withdrawal_design"]["implant_removal_event"]
        if implant_removal is not None and implant_removal["provenance"]["record_kind"] != "measured":
            issues.add("nonmeasured_support_provenance", "D7 implant-removal event provenance is not measured.")
    persistent_phase = registries["withdrawal_design"] and registries["withdrawal_design"]["persistent_support_durability"]
    if domain == D7 and persistent_phase is not None and persistent_phase["provenance"]["record_kind"] != "measured":
        issues.add("nonmeasured_phase_design_provenance", "D7 persistent-support durability design provenance is not measured.")
    if domain == D7:
        if registries["withdrawal_design"] is None:
            issues.add("missing_withdrawal_design", "D7 requires actual final administration and administration/temporary-support withdrawal.")
        else:
            comparators = {item["arm_id"] for item in registries["arms"] if item["role"] in ("injured_control", "paired_treated_injured_control") and item["arm_id"] in selected_arms}
            if set(registries["withdrawal_design"]["control_scope_ids"]) != comparators:
                issues.add("withdrawal_control_scope_mismatch", "D7 withdrawal controls must exactly mirror every applicable injured-control scope.")
            if persistent_phase is not None and set(persistent_phase["control_scope_ids"]) != comparators:
                issues.add("persistent_durability_control_scope_mismatch", "Persistent-support durability controls must exactly mirror its declared scope.")
        if registries["reinjury_design"] is not None:
            comparators = {item["arm_id"] for item in registries["arms"] if item["role"] in ("injured_control", "paired_treated_injured_control") and item["arm_id"] in selected_arms}
            if set(registries["reinjury_design"]["control_scope_ids"]) != comparators:
                issues.add("reinjury_control_scope_mismatch", "Reinjury controls must exactly mirror the separate challenge scope.")
    allocated_scopes = {
        (arm_id, stratum_id) for (arm_id, stratum_id), scope_units in indexes["units_by_scope"].items()
        if arm_map[arm_id]["role"] != "native_reference" and any(item["allocated"] for item in scope_units)
    }
    if allocated_scopes - set(scopes):
        issues.add("allocated_unit_scope_omitted", f"{domain} omits allocated treated/injured-control scopes; retrospective domain selection cannot delete organisms.")
    for stratum_id in applicability["stratum_ids"]:
        arms_here = [
            arm_map[arm_id] for arm_id in selected_arms if arm_id in arm_map
            and any(item["allocated"] for item in indexes["units_by_scope"].get((arm_id, stratum_id), []))
        ]
        if not any(item["role"] in ("treated", "paired_treated_injured_control") for item in arms_here) or not any(item["role"] in ("injured_control", "paired_treated_injured_control") for item in arms_here):
            issues.add("missing_within_stratum_injured_control", f"{domain} stratum {stratum_id} lacks treated and matched injured controls within the exact stratum.")
        if domain in (D5, D7) and mechanical_reference_applicable and not any(item["role"] == "native_reference" for item in arms_here):
            issues.add("missing_native_mechanical_reference", f"{domain} stratum {stratum_id} lacks native/uninjured mechanical references; injured controls/preinjury baselines cannot substitute.")

    requirement_rows, common_map, cohort_rows, analysis_rows = [], [], [], []
    used_observation_ids, used_adverse_ids = set(), set()
    derived_completers = set()
    derived_common_by_cohort: dict[str, set[str]] = {}
    required_combinations = 0
    for arm_id, stratum_id in scopes:
        scope_units = [item for item in indexes["units_by_scope"].get((arm_id, stratum_id), []) if item["allocated"]]
        scope_ids = {item["organism_id"] for item in scope_units}
        zero_site_ids = sorted(organism_id for organism_id in scope_ids if not indexes["sites_by_organism"].get(organism_id))
        if zero_site_ids:
            issues.add("allocated_organism_missing_site_accounting", f"{domain} allocated organisms lack exact wound/site/disposition/evidence accounting: {zero_site_ids}; zero-site organisms cannot become completers.")
            for organism_id in zero_site_ids:
                gaps.add({"arm_id": arm_id, "stratum_id": stratum_id, "organism_id": organism_id, "code": "allocated_organism_missing_site_accounting"})
        independence_row = independence.get((arm_id, stratum_id), {"organism_n": 0, "assignment_component_n": 0, "injury_component_n": 0, "independent_component_n": 0, "blocking_codes": {"insufficient_independent_organisms_or_components"}})
        for code in sorted(independence_row["blocking_codes"]):
            issues.add(code, f"{domain} scope {arm_id}/{stratum_id} fails independent organism/component or confounding/batch requirements; the two-organism floor is not power.")
        cohort_rows.append({
            "arm_id": arm_id, "stratum_id": stratum_id, **_disposition_counts(sorted(scope_ids), disposition_map),
            "assignment_component_n": independence_row["assignment_component_n"], "injury_process_component_n": independence_row["injury_component_n"],
            "independent_component_n": independence_row["independent_component_n"], "minimum_required_independent_components": 2, "completeness_floor_is_not_power": True,
        })
        scoped_requirements = indexes["requirements_by_scope"].get((domain, arm_id, stratum_id), [])
        if domain == D4:
            vascular_na = not document["research_scope"]["vascular_neural_subscopes"]["vascular"]["applicable"]
            neural_na = not document["research_scope"]["vascular_neural_subscopes"]["neural"]["applicable"]
            if vascular_na and any(item["role"] in VASCULAR_ROLES for item in scoped_requirements) or neural_na and any(item["role"] in NEURAL_ROLES for item in scoped_requirements):
                issues.add("populated_subscope_marked_not_applicable", f"{domain} populated vascular/neural records conflict with prospective subscope N/A.")
        if domain == D5 and any(
            item["role"] in BARRIER_FUNCTION_ROLES and not document["research_scope"]["barrier_function_scope"][item["role"]]["applicable"]
            or item["role"] in MECHANICAL_ENDPOINT_BY_ROLE and not document["research_scope"]["mechanical_endpoint_scope"][item["mechanical_endpoint_kind"]]["applicable"]
            for item in scoped_requirements
        ):
            issues.add("populated_subscope_marked_not_applicable", f"{domain} populated mechanical/barrier records conflict with prospective endpoint N/A.")
        arm_role = arm_map[arm_id]["role"] if arm_id in arm_map else None
        if domain == D7:
            primary_requirements = [
                item for item in registries["requirements"] if item["domain"] != D7 and item["arm_id"] == arm_id
                and item["stratum_id"] == stratum_id and item["role"] not in PROXY_ROLES
                and next(code for code, value in DOMAIN_CODES.items() if value == item["domain"]) in applicability["mirrored_domain_codes"]
            ]
            expected_sources = {item["requirement_id"] for item in primary_requirements}
            for challenge_kind in ("durability", "persistent_durability", "reinjury"):
                actual_sources = {item["mirrors_requirement_id"] for item in scoped_requirements if item["challenge_kind"] == challenge_kind and item["role"] not in PROXY_ROLES}
                if challenge_kind == "durability" and actual_sources != expected_sources:
                    issues.add("withdrawal_requirement_mirror_missing", f"{domain} scope {arm_id}/{stratum_id} must exactly mirror every applicable primary requirement.")
                if challenge_kind == "persistent_durability" and registries["withdrawal_design"] is not None and registries["withdrawal_design"]["persistent_support_durability"] is not None and actual_sources != expected_sources:
                    issues.add("persistent_durability_mirror_mismatch", f"{domain} persistent-support durability must mirror every applicable primary requirement without satisfying unassisted durability.")
                if challenge_kind == "reinjury" and registries["reinjury_design"] is not None and actual_sources != expected_sources:
                    issues.add("reinjury_requirement_mirror_mismatch", f"{domain} separate reinjury mirror must preserve every applicable primary requirement, never substitute for durability.")
        else:
            if arm_role == "native_reference":
                required_roles = {"native_mechanical_reference"} if mechanical_reference_applicable else set()
            elif domain == D4:
                required_roles = set()
                if document["research_scope"]["vascular_neural_subscopes"]["vascular"]["applicable"]:
                    required_roles.update(VASCULAR_ROLES)
                if document["research_scope"]["vascular_neural_subscopes"]["neural"]["applicable"]:
                    required_roles.update({"host_neural_continuity", "target_reinnervation"})
                    required_roles.update(f"{kind}_response" for kind in document["research_scope"]["vascular_neural_subscopes"]["neural"]["response_kinds"])
            elif domain == D5:
                required_roles = {
                    role for role, endpoint in MECHANICAL_ENDPOINT_BY_ROLE.items()
                    if document["research_scope"]["mechanical_endpoint_scope"][endpoint]["applicable"]
                }
                required_roles.update(
                    role for role in BARRIER_FUNCTION_ROLES if document["research_scope"]["barrier_function_scope"][role]["applicable"]
                )
            else:
                required_roles = set(REQUIRED_ROLES[domain]) - {"native_mechanical_reference"}
            actual_roles = {item["role"] for item in scoped_requirements}
            if domain == D5:
                declared_endpoints = {endpoint for endpoint, scope in document["research_scope"]["mechanical_endpoint_scope"].items() if scope["applicable"]}
                if arm_role == "native_reference":
                    actual_endpoints = {item["mechanical_endpoint_kind"] for item in scoped_requirements if item["role"] == "native_mechanical_reference"}
                else:
                    actual_endpoints = {item["mechanical_endpoint_kind"] for item in scoped_requirements if item["role"] in MECHANICAL_ENDPOINT_BY_ROLE}
                if actual_endpoints != declared_endpoints:
                    issues.add("mechanical_endpoint_or_native_reference_mismatch", f"{domain} scope {arm_id}/{stratum_id} declared mechanical endpoints and own direct native references are not exactly mirrored; one scalar cannot satisfy another endpoint.")
            if required_roles - actual_roles:
                issues.add("mandatory_native_role_missing", f"{domain} scope {arm_id}/{stratum_id} lacks roles {sorted(required_roles - actual_roles)}; proxies cannot substitute.")
        eligible_by_cohort: dict[str, list[set[str]]] = {}
        for requirement in scoped_requirements:
            proxy = requirement["role"] in PROXY_ROLES
            schedule_times = [entry["time"] for entry in requirement["schedule"]]
            if requirement["cohort_kind"] == "all_allocated":
                expected_units = scope_units
            elif requirement["cohort_kind"] == "longitudinal":
                expected_units = [item for item in scope_units if item["cohort_kind"] == "longitudinal"]
            else:
                expected_units = [
                    item for item in scope_units if item["cohort_kind"] == requirement["cohort_kind"]
                    and disposition_map[item["organism_id"]]["event_time"] in schedule_times
                ]
            eligible = set()
            measured_by_time = {time: set() for time in schedule_times}
            analysis_groups: dict[Any, dict[str, list[dict[str, Any]]]] = {time: {} for time in schedule_times}
            for organism in sorted(expected_units, key=lambda item: item["organism_id"]):
                organism_id = organism["organism_id"]
                organism_ok = True
                unit_sites = indexes["sites_by_organism"][organism_id]
                if not unit_sites:
                    organism_ok = False
                unit_times = [disposition_map[organism_id]["event_time"]] if requirement["cohort_kind"] in TERMINAL_COHORT_KINDS and domain == D7 else schedule_times
                for site in sorted(unit_sites, key=lambda item: item["site_id"]):
                    for time in unit_times:
                        required_combinations += 1
                        budget.charge_required(domain, 1)
                        adverse = requirement["role"] == "adverse_outcome_surveillance"
                        lookup = indexes["adverse_by_key"] if adverse else indexes["observations_by_key"]
                        matches = lookup.get((domain, requirement["requirement_id"], site["site_id"], time), [])
                        row = {
                            "requirement_id": requirement["requirement_id"], "role": requirement["role"], "arm_id": arm_id,
                            "stratum_id": stratum_id, "cohort_kind": requirement["cohort_kind"], "organism_id": organism_id,
                            "site_id": site["site_id"], "time": time, "record_ids": [], "measured": False,
                            "record_complete": False, "blocking_codes": [], "analysis_inclusion_status": "missing_or_unknown",
                        }
                        if len(matches) != 1:
                            organism_ok = False
                            code = "missing_required_record" if not matches else "duplicate_or_nested_pseudoreplication"
                            row["blocking_codes"] = [code]
                            issues.add(code, f"{domain} requirement {requirement['requirement_id']} site {site['site_id']} has {len(matches)} records at {time}; nested records never inflate organism n.")
                            gaps.add({"requirement_id": requirement["requirement_id"], "site_id": site["site_id"], "time": time, "code": code})
                        else:
                            record = matches[0]
                            record_id = record["adverse_id"] if adverse else record["observation_id"]
                            row["record_ids"] = [record_id]
                            if adverse:
                                used_adverse_ids.add(record_id)
                                record_issues = adverse_issue_map[record_id]
                            else:
                                used_observation_ids.add(record_id)
                                record_issues = observation_issue_map[record_id]
                            row["blocking_codes"] = sorted({code for code, _ in record_issues})
                            row["record_complete"] = not record_issues
                            row["measured"] = record["status"] == "measured" and not record_issues
                            record_codes = {code for code, _ in record_issues}
                            if row["measured"]:
                                row["analysis_inclusion_status"] = "included"
                            elif record_codes & DURABILITY_INCLUSION_BLOCKERS:
                                row["analysis_inclusion_status"] = "support_incompatible"
                            elif not record_issues and record["status"] in ("competing_excluded", "competing_lost", "competing_early_death", "competing_destructive_sampling"):
                                row["analysis_inclusion_status"] = "explicit_exclusion"
                            else:
                                row["analysis_inclusion_status"] = "missing_or_unknown"
                            if record_issues and not proxy:
                                issues.extend(record_issues)
                                organism_ok = False
                            if record["status"] != "measured" or record_issues:
                                organism_ok = False
                            elif not proxy:
                                measured_by_time[time].add(organism_id)
                        requirement_rows.append(row)
                        analysis_groups[time].setdefault(organism_id, []).append(row)
                if organism_ok and not proxy:
                    eligible.add(organism_id)
            if not proxy:
                for time in schedule_times:
                    organism_rows = analysis_groups[time]
                    allocated_ids = set(organism_rows)
                    included_ids = {
                        organism_id for organism_id in allocated_ids
                        if organism_rows[organism_id] and all(item["analysis_inclusion_status"] == "included" for item in organism_rows[organism_id])
                    }
                    excluded_ids = {item["organism_id"] for rows in organism_rows.values() for item in rows if item["analysis_inclusion_status"] == "explicit_exclusion"} - included_ids
                    missing_ids = {item["organism_id"] for rows in organism_rows.values() for item in rows if item["analysis_inclusion_status"] == "missing_or_unknown"} - included_ids
                    support_ids = {item["organism_id"] for rows in organism_rows.values() for item in rows if item["analysis_inclusion_status"] == "support_incompatible"} - included_ids
                    analysis_component_n = len({independence_row["component_by_organism"][organism_id] for organism_id in included_ids})
                    if not allocated_ids:
                        analysis_status = "unknown_no_analysis_set"
                    elif len(included_ids) < 2 or analysis_component_n < 2:
                        analysis_status = "insufficient"
                    elif missing_ids or support_ids:
                        analysis_status = "insufficient"
                    elif excluded_ids:
                        analysis_status = "complete_with_declared_exclusions"
                    else:
                        analysis_status = "complete"
                    budget.charge_required(domain, 1)
                    analysis_rows.append({
                        "requirement_id": requirement["requirement_id"], "role": requirement["role"], "arm_id": arm_id,
                        "stratum_id": stratum_id, "cohort_kind": requirement["cohort_kind"], "time": time,
                        "allocation_organism_ids": sorted(allocated_ids), "allocation_n": len(allocated_ids),
                        "included_organism_ids": sorted(included_ids), "analysis_n": len(included_ids),
                        "analysis_independent_component_n": analysis_component_n,
                        "explicitly_excluded_organism_ids": sorted(excluded_ids), "missing_or_unknown_organism_ids": sorted(missing_ids),
                        "support_incompatible_organism_ids": sorted(support_ids), "analysis_status": analysis_status,
                        "null_semantics": "missing_null_unknown_is_not_zero_or_exclusion_from_sight",
                    })
                    if analysis_status == "insufficient":
                        issues.add("analysis_denominator_insufficient", f"{domain} requirement {requirement['requirement_id']} at {time} has insufficient actual independent-unit/component inclusion; allocation is not analysis inclusion.")
                    elif analysis_status == "unknown_no_analysis_set":
                        issues.add("analysis_denominator_unknown", f"{domain} requirement {requirement['requirement_id']} at {time} has no representable analysis set; unknown is not zero or complete.")
                eligible_by_cohort.setdefault(requirement["cohort_kind"], []).append(eligible)
                if len(eligible) < 2 or len({independence_row["component_by_organism"][organism_id] for organism_id in eligible}) < 2:
                    issues.add("requirement_independent_completer_floor", f"{domain} requirement {requirement['requirement_id']} has {len(eligible)} complete organisms; at least two independent organisms/components are required, never power.")
                for time, measured_ids in measured_by_time.items():
                    if len(measured_ids) < 2 or len({independence_row["component_by_organism"][organism_id] for organism_id in measured_ids}) < 2:
                        issues.add("prespecified_time_completer_floor", f"{domain} requirement {requirement['requirement_id']} has {len(measured_ids)} measured organisms at {time}; terminal cohorts cannot become later survivors or replacements.")
        for cohort_kind, eligible_sets in sorted(eligible_by_cohort.items()):
            if not eligible_sets:
                continue
            common = set.intersection(*eligible_sets)
            if len(common) < 2 or len({independence_row["component_by_organism"][organism_id] for organism_id in common}) < 2:
                issues.add("scope_common_completer_floor", f"{domain} scope {arm_id}/{stratum_id} cohort {cohort_kind} lacks two full common completers; survivor stitching cannot manufacture completeness.")
            for organism_id in sorted(common):
                common_map.append({
                    "arm_id": arm_id, "stratum_id": stratum_id, "cohort_kind": cohort_kind, "organism_id": organism_id,
                    "assignment_component_id": organism_map[organism_id]["assignment_component_id"],
                    "independence_component_id": independence_row["component_by_organism"][organism_id], "minimum_required_independent_components": 2,
                })
            derived_completers.update(common)
            derived_common_by_cohort[f"{arm_id}|{stratum_id}|{cohort_kind}"] = set(common)
            cohort_rows[-1].setdefault("common_completer_organism_ids_by_cohort", {})[cohort_kind] = sorted(common)
    if set(entry["declared_common_completer_organism_ids"]) != derived_completers:
        issues.add("declared_common_completer_mismatch", f"{domain} declared common completers do not equal derived exact-scope/cohort common completers.")
    for observation in domain_observations:
        if observation["observation_id"] not in used_observation_ids:
            issues.add("unselected_observation", f"{domain} observation {observation['observation_id']} is outside selected native requirement/site/time scope and cannot be hidden or substituted.")
            if observation["requirement_id"] in indexes["requirements"] and indexes["requirements"][observation["requirement_id"]]["role"] not in PROXY_ROLES:
                issues.extend(observation_issue_map[observation["observation_id"]])
    for record in domain_adverse:
        if record["record_timing"] == "unscheduled_event":
            used_adverse_ids.add(record["adverse_id"])
            issues.extend(adverse_issue_map[record["adverse_id"]])
            adverse_requirement = indexes["requirements"][record["requirement_id"]]
            requirement_rows.append({
                "requirement_id": record["requirement_id"], "role": "adverse_outcome_surveillance", "arm_id": adverse_requirement["arm_id"],
                "stratum_id": adverse_requirement["stratum_id"], "cohort_kind": "event_driven", "organism_id": record["organism_id"],
                "site_id": record["site_id"], "time": record["actual_time"], "record_ids": [record["adverse_id"]],
                "measured": record["status"] == "measured" and not adverse_issue_map[record["adverse_id"]],
                "record_complete": not adverse_issue_map[record["adverse_id"]], "blocking_codes": sorted({code for code, _ in adverse_issue_map[record["adverse_id"]]}),
                "record_timing": "unscheduled_event",
            })
    if used_adverse_ids != {item["adverse_id"] for item in domain_adverse}:
        issues.add("unselected_adverse_record", f"{domain} contains adverse records outside the exact selected full-denominator scope.")
    status = "ineligible" if document["design_class"] == "ex_vivo_construct" else "insufficient"
    if not populated and entry["status"] == "not_assessed":
        status = "not_assessed"
    if not issues.reasons:
        status = "measured_complete_for_research_evidence"
    summary = {
        "cohort_accounting": cohort_rows, "requirement_time_accounting": requirement_rows, "analysis_denominators": analysis_rows, "common_completer_map": common_map,
        "positive_detection_observation_ids": sorted(item["observation_id"] for item in domain_observations if item["detection_status"] == "positive"),
        "negative_or_zero_detection_observation_ids": sorted(item["observation_id"] for item in domain_observations if item["detection_status"] in ("negative", "observed_zero")),
        "unknown_missing_conflicting_observation_ids": sorted(item["observation_id"] for item in domain_observations if item["status"] != "measured"),
        "measured_present_adverse_record_ids": sorted(item["adverse_id"] for item in domain_adverse if any(outcome["status"] == "measured_present" for outcome in item["outcomes"])),
        "unresolved_persistent_support_episode_observation_ids": sorted(
            item["observation_id"] for item in domain_observations
            if any(code == "unresolved_persistent_support_episode" for code, _ in observation_issue_map[item["observation_id"]])
        ),
        "unassisted_withdrawal_blocking_observation_ids": sorted(
            item["observation_id"] for item in domain_observations
            if item["durability_status"] == "unassisted_post_support_durability"
            and any(code in DURABILITY_INCLUSION_BLOCKERS for code, _ in observation_issue_map[item["observation_id"]])
        ),
        "durability_state_observation_ids": {
            field: sorted(item["observation_id"] for item in domain_observations if item[field])
            for field in ("nonresponse", "rebound", "recurrence", "graft_loss", "loss_to_follow_up")
        },
        "durability_status_inventory": {
            status: {
                "observation_ids": sorted(item["observation_id"] for item in domain_observations if item["durability_status"] == status),
                "adverse_record_ids": sorted(item["adverse_id"] for item in domain_adverse if item["durability_status"] == status),
            } for status in sorted(DURABILITY_STATUSES)
        },
        "common_completer_organism_ids_by_cohort": {key: sorted(derived_common_by_cohort[key]) for key in sorted(derived_common_by_cohort)},
        "record_complete_organism_ids_union": sorted(derived_completers), "required_combinations": required_combinations,
        "independent_component_floor": 2, "completeness_floor_is_not_power": True, **gaps.payload(),
    }
    gate = {
        "domain": domain, "applicable": True, "evidence_status": status, "gate_passed_for_research_evidence": status == "measured_complete_for_research_evidence",
        "blocking_codes": sorted(issues.codes), "blocking_reasons": sorted(issues.reasons), "applicability": applicability,
        "limitations": entry["limitations"],
    }
    return gate, summary, {"required_combinations": required_combinations, "candidate_scopes": budget.candidates_by_domain[domain], "blocking_reasons": len(gate["blocking_reasons"])}


def _claim_gates() -> dict[str, Any]:
    return {
        key: {"status": "not_established_by_this_tool", "claim_supported": False, "blocking_reasons": [NONCLAIMS["scoped_review_only"], NONCLAIMS["declared_provenance_unverified"]]}
        for key in sorted(READINESS_KEYS)
    }


def _preflight_serialized_ceiling(document: Mapping[str, Any]) -> int:
    """Conservative serialized/allocation upper bound before report construction."""
    nodes = 0
    text_bytes = 0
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
    counts = {name: len(document.get(name, ())) for name in ("observations", "adverse_records", "qc_records", "requirements", "organisms", "wound_sites")}
    organisms = list(document.get("organisms", ()))
    sites_by_organism: dict[str, int] = {}
    for site in document.get("wound_sites", ()):
        organism_id = site["organism_id"]
        sites_by_organism[organism_id] = sites_by_organism.get(organism_id, 0) + 1
    dispositions = {item["organism_id"]: item.get("event_time") for item in document.get("organism_dispositions", ())}
    required_rows = 0
    analysis_rows = 0
    analysis_units = 0
    for requirement in document.get("requirements", ()):
        units = [
            item for item in organisms if item["arm_id"] == requirement["arm_id"] and item["stratum_id"] == requirement["stratum_id"]
            and (requirement["cohort_kind"] == "all_allocated" or item["cohort_kind"] == requirement["cohort_kind"])
        ]
        if requirement["cohort_kind"] in TERMINAL_COHORT_KINDS:
            scheduled_times = {entry["time"] for entry in requirement["schedule"]}
            units = [item for item in units if dispositions.get(item["organism_id"]) in scheduled_times]
        schedule_n = len(requirement["schedule"])
        site_n = sum(sites_by_organism.get(item["organism_id"], 0) for item in units)
        required_rows += site_n * schedule_n
        analysis_rows += schedule_n
        analysis_units += len(units)
    max_id = max(200, max_text)
    estimate = 262_144 + 6 * text_bytes + 64 * nodes
    estimate += required_rows * (8192 + 16 * max_id)
    estimate += analysis_rows * (4096 + 16 * max_id) + analysis_units * 6 * (max_id + 64)
    estimate += (counts["observations"] + counts["adverse_records"]) * (8192 + 16 * max_id + max_text)
    estimate += counts["qc_records"] * (2048 + 4 * max_id) + counts["requirements"] * 8192
    estimate += counts["organisms"] * (4096 + 8 * max_id) + counts["wound_sites"] * 1024
    return estimate


def _build_report(document: Mapping[str, Any]) -> dict[str, Any]:
    """Private native builder used by assessment and exact emitted-report validation."""
    document = _mapping(document, "regenerative-repair empirical input")
    required_fields = {
        "schema_id", "dataset_id", "scope_id", "model_class", "design_class", "species_id", "taxonomic_class", "target_scope", "intervention",
        "time_unit", "maximum_primary_followup", "research_scope", "provenance", "design_reporting", "strata", "arms", "assignment_components",
        "organisms", "wound_sites", "organism_dispositions", "wound_dispositions", "withdrawal_design", "reinjury_design",
        "requirements", "assays", "qc_records", "observations", "adverse_records", "evidence_ledger", "limitations",
    }
    _keys(document, required=required_fields, name="regenerative-repair empirical input")
    if document["schema_id"] != INPUT_SCHEMA_ID:
        raise ValueError(f"schema_id must be {INPUT_SCHEMA_ID}")
    preflight_estimate = _preflight_serialized_ceiling(document)
    if preflight_estimate > MAX_OUTPUT_BYTES:
        raise ValueError(f"regenerative-repair empirical report preflight allocation estimate {preflight_estimate} exceeds {MAX_OUTPUT_BYTES} serialized bytes")
    model_class = _text(document["model_class"], "model_class")
    design_class = _text(document["design_class"], "design_class")
    if model_class not in MODEL_CLASSES or design_class not in DESIGN_CLASSES:
        raise ValueError("model_class/design_class must declare animal/human in-vivo or explicit ex_vivo_construct scope")
    species_id = _text(document["species_id"], "species_id")
    taxonomic_class = _text(document["taxonomic_class"], "taxonomic_class")
    time_unit = _text(document["time_unit"], "time_unit", maximum=100)
    maximum = _decimal(document["maximum_primary_followup"], "maximum_primary_followup", positive=True)
    target_scope = _normalize_target_scope(document["target_scope"])
    intervention_raw = _mapping(document["intervention"], "intervention")
    _keys(intervention_raw, required={"intervention_id", "formulation_id", "graft_or_flap_present", "implant_present", "implant_state", "implant_id", "description"}, name="intervention")
    intervention = {
        "intervention_id": _text(intervention_raw["intervention_id"], "intervention.intervention_id"),
        "formulation_id": _text(intervention_raw["formulation_id"], "intervention.formulation_id"),
        "graft_or_flap_present": _boolean(intervention_raw["graft_or_flap_present"], "intervention.graft_or_flap_present"),
        "implant_present": _boolean(intervention_raw["implant_present"], "intervention.implant_present"),
        "implant_state": _text(intervention_raw["implant_state"], "intervention.implant_state"),
        "implant_id": _nullable_text(intervention_raw["implant_id"], "intervention.implant_id"),
        "description": _text(intervention_raw["description"], "intervention.description", maximum=4000),
    }
    if intervention["implant_state"] not in ("absent", "present", "removed", "persistent"):
        raise ValueError("intervention.implant_state must be absent, present, removed, or persistent")
    if intervention["implant_state"] == "absent" and (intervention["implant_present"] or intervention["implant_id"] is not None):
        raise ValueError("intervention.implant_state is absent but implant_present or implant_id is contradictory")
    if intervention["implant_state"] in ("present", "removed", "persistent") and (not intervention["implant_present"] or intervention["implant_id"] is None):
        raise ValueError("intervention.implant_state and implant_present/implant_id are contradictory")
    research_scope = _normalize_research_scope(document["research_scope"], maximum)
    design_reporting = _normalize_design_reporting(document["design_reporting"])
    scoped = dict(document)
    scoped.update(target_scope=target_scope, intervention=intervention, research_scope=research_scope, design_reporting=design_reporting)
    registries = _normalize_base_registries(scoped)
    withdrawal_design = _normalize_withdrawal(document["withdrawal_design"], maximum, intervention)
    durability_finals = [] if withdrawal_design is None else [withdrawal_design["final_horizon"]] + [
        phase["final_horizon"] for phase in [withdrawal_design["persistent_support_durability"]] if phase is not None
    ]
    reinjury_design = _normalize_reinjury(document["reinjury_design"], maximum, max(durability_finals) if durability_finals else None)
    registries.update(
        withdrawal_design=withdrawal_design,
        reinjury_design=reinjury_design,
        requirements=_normalize_requirements(document["requirements"], research_scope),
        assays=_normalize_assays(document["assays"], species_id), qc_records=_normalize_qc(document["qc_records"]),
        observations=_normalize_observations(document["observations"]), adverse_records=_normalize_adverse_records(document["adverse_records"]),
        evidence_ledger=_normalize_ledger(document["evidence_ledger"]), maximum_primary_followup=maximum,
        model_class=model_class, design_class=design_class,
    )
    if research_scope["domain_applicability"]["D7"]["applicable"] and registries["withdrawal_design"] is None:
        raise ValueError("D7 applicability requires an actual withdrawal/support-cessation design")
    if not research_scope["domain_applicability"]["D7"]["applicable"] and (registries["withdrawal_design"] is not None or registries["reinjury_design"] is not None):
        # Retained as a gate conflict rather than a parser error so N/A laundering
        # is visible in the emitted failing report.
        pass
    _validate_global_ids(registries)
    _validate_cross_references(registries, scoped)
    _validate_scope_links(scoped, registries)

    budget = _WorkBudget()
    indexes = _build_indexes(registries, budget)
    independence = _independence_accounting(registries, indexes, budget)
    observation_issue_map = {}
    for observation in registries["observations"]:
        observation_issue_map[observation["observation_id"]] = _observation_issues(
            observation, indexes["requirements"][observation["requirement_id"]], indexes["assays"][observation["assay_id"]],
            indexes["organisms"][observation["organism_id"]], indexes["sites"][observation["site_id"]], indexes["dispositions"][observation["organism_id"]],
            indexes["assays"], indexes["requirements"], indexes["qc"], model_class,
            withdrawal_design, scoped["research_scope"]["adverse_outcome_scope"],
        )
    adverse_issue_map = {}
    for record in registries["adverse_records"]:
        adverse_issue_map[record["adverse_id"]] = _adverse_issues(
            record, indexes["requirements"][record["requirement_id"]], indexes["assays"][record["assay_id"]],
            indexes["organisms"][record["organism_id"]], indexes["sites"][record["site_id"]], indexes["dispositions"][record["organism_id"]],
            indexes["assays"], indexes["qc"], model_class, withdrawal_design,
            frozenset(outcome for outcome, scope in scoped["research_scope"]["adverse_outcome_scope"].items() if scope["applicable"]),
        )
    gates, summaries, domain_resources = {}, {}, {}
    for domain in EMPIRICAL_DOMAINS:
        gate, summary, resource = _domain_gate(domain, scoped, registries, indexes, independence, observation_issue_map, adverse_issue_map, budget)
        gates[domain], summaries[domain], domain_resources[domain] = gate, summary, resource

    treated_arm_ids = {item["arm_id"] for item in registries["arms"] if item["role"] in ("treated", "paired_treated_injured_control")}
    treated_evidence_present = any(
        indexes["organisms"][item["organism_id"]]["arm_id"] in treated_arm_ids and item["status"] == "measured"
        and not observation_issue_map[item["observation_id"]] for item in registries["observations"]
    ) or any(
        indexes["organisms"][item["organism_id"]]["arm_id"] in treated_arm_ids and item["status"] == "measured"
        and not adverse_issue_map[item["adverse_id"]] for item in registries["adverse_records"]
    )
    applicable_domains = [domain for domain in EMPIRICAL_DOMAINS if _applicability(scoped, domain)["applicable"]]
    blocking_domains = [domain for domain in EMPIRICAL_DOMAINS if gates[domain]["blocking_reasons"] or domain in applicable_domains and not gates[domain]["gate_passed_for_research_evidence"]]
    overall_complete = not blocking_domains and treated_evidence_present and all(gates[domain]["gate_passed_for_research_evidence"] for domain in applicable_domains)
    any_populated = any(registries[name] for name in ("requirements", "assays", "qc_records", "observations", "adverse_records"))
    if design_class == "ex_vivo_construct":
        overall_status = "ineligible"
    elif overall_complete:
        overall_status = "measured_complete_for_research_evidence"
    elif not any_populated and all(gates[domain]["evidence_status"] == "not_assessed" for domain in applicable_domains):
        overall_status = "not_assessed"
    else:
        overall_status = "insufficient"

    observation_assessments = []
    for item in registries["observations"]:
        record_issues = observation_issue_map[item["observation_id"]]
        observation_assessments.append({
            "observation_id": item["observation_id"], "domain": item["domain"], "requirement_id": item["requirement_id"],
            "assay_id": item["assay_id"], "organism_id": item["organism_id"], "site_id": item["site_id"],
            "scheduled_time": item["scheduled_time"], "actual_time": item["actual_time"], "phase": item["phase"],
            "native_value": item["native_value"], "native_unit": item["native_unit"], "lod": item["lod"], "loq": item["loq"],
            "detection_status": item["detection_status"], "status": item["status"], "status_reason": item["status_reason"],
            "technical_artifact_kind": item["technical_artifact_kind"], "technical_artifact_count": item["technical_artifact_count"],
            "empirical_status": "measured_eligible" if item["status"] == "measured" and not record_issues else "explicit_competing_outcome" if item["status"].startswith("competing_") and not record_issues else "not_measured_or_ineligible",
            "record_kind": item["provenance"]["record_kind"], "blocking_codes": sorted({code for code, _ in record_issues}),
            "blocking_reasons": sorted(message for _, message in record_issues),
        })
    adverse_assessments = [{
        "adverse_id": item["adverse_id"], "domain": item["domain"], "organism_id": item["organism_id"], "site_id": item["site_id"],
        "scheduled_time": item["scheduled_time"], "status": item["status"], "record_kind": item["provenance"]["record_kind"],
        "empirical_status": "measured_eligible" if item["status"] == "measured" and not adverse_issue_map[item["adverse_id"]] else "explicit_competing_outcome" if item["status"].startswith("competing_") and not adverse_issue_map[item["adverse_id"]] else "not_measured_or_ineligible",
        "blocking_codes": sorted({code for code, _ in adverse_issue_map[item["adverse_id"]]}),
        "blocking_reasons": sorted(message for _, message in adverse_issue_map[item["adverse_id"]]),
    } for item in registries["adverse_records"]]
    qc_assessments = [{
        "qc_id": item["qc_id"], "assay_id": item["assay_id"], "component": item["component"], "declared_status": item["status"],
        "record_kind": item["provenance"]["record_kind"], "direct_empirical": item["direct_empirical"], "direct_measurement": item["direct_measurement"],
    } for item in registries["qc_records"]]
    allocation_conservation = []
    wound_dispositions = {item["site_id"]: item for item in registries["wound_dispositions"]}
    for arm in registries["arms"]:
        site_ids = [item["site_id"] for item in registries["wound_sites"] if item["arm_id"] == arm["arm_id"]]
        treated_ids = sorted(item["organism_id"] for item in registries["organisms"] if item["arm_id"] == arm["arm_id"] and item["treated"])
        assessed_organism_ids = sorted(indexes["assessed_organisms_by_arm"][arm["arm_id"]])
        assessed_site_ids = sorted(indexes["assessed_sites_by_arm"][arm["arm_id"]])
        allocation_conservation.append({
            "arm_id": arm["arm_id"], "enrolled_organism_ids": arm["enrolled_organism_ids"], "enrolled_n": len(arm["enrolled_organism_ids"]),
            "allocated_organism_ids": arm["allocated_organism_ids"], "allocated_n": len(arm["allocated_organism_ids"]),
            "treated_organism_ids": treated_ids, "treated_n": len(treated_ids),
            "terminal_selected_organism_ids": sorted(item["organism_id"] for item in registries["organisms"] if item["arm_id"] == arm["arm_id"] and item["selected_for_terminal_cohort"]),
            "terminal_nonselected_organism_ids": sorted(item["organism_id"] for item in registries["organisms"] if item["arm_id"] == arm["arm_id"] and not item["selected_for_terminal_cohort"]),
            "assessed_organism_ids": assessed_organism_ids, "assessed_organism_n": len(assessed_organism_ids),
            "assessed_wound_site_ids": assessed_site_ids, "assessed_wound_site_n": len(assessed_site_ids),
            "wound_site_ids": sorted(site_ids), "wound_site_n": len(site_ids),
            "wound_site_dispositions": {
                category: sorted(site_id for site_id in site_ids if wound_dispositions[site_id]["category"] == category)
                for category in sorted(DISPOSITION_CATEGORIES)
            },
            **_disposition_counts(arm["enrolled_organism_ids"], indexes["dispositions"]),
        })
    normalized_names = (
        "strata", "arms", "assignment_components", "organisms", "wound_sites", "organism_dispositions", "wound_dispositions",
        "withdrawal_design", "reinjury_design", "requirements", "assays", "qc_records", "observations", "adverse_records", "evidence_ledger",
    )
    normalized_document = {**scoped, **{name: registries[name] for name in normalized_names}}
    provenance = _provenance(document["provenance"], "provenance")
    limitations = _text(document["limitations"], "limitations", maximum=4000)
    count_limits = {
        "strata": MAX_STRATA, "arms": MAX_ARMS, "assignment_components": MAX_COMPONENTS, "organisms": MAX_ORGANISMS,
        "wound_sites": MAX_SITES, "organism_dispositions": MAX_DISPOSITIONS, "wound_dispositions": MAX_DISPOSITIONS,
        "requirements": MAX_REQUIREMENTS, "assays": MAX_ASSAYS, "qc_records": MAX_QC_RECORDS, "observations": MAX_OBSERVATIONS,
        "adverse_records": MAX_ADVERSE_RECORDS,
    }
    registry_counts = {name: len(registries[name]) for name in count_limits}
    support_open = withdrawal_design is not None and (
        withdrawal_design["administration_cessation_status"] != "closed"
        or any(item["persistent"] or item["removal_or_completion_time"] is None for item in withdrawal_design["temporary_supports"])
    )
    unassisted_origin = None if withdrawal_design is None or support_open else max(
        [withdrawal_design["administration_withdrawal_time"]] + [
            item["removal_or_completion_time"] for item in withdrawal_design["temporary_supports"]
            if not item["persistent"] and item["removal_or_completion_time"] is not None
        ] + ([withdrawal_design["implant_removal_event"]["removal_time"]] if withdrawal_design["implant_removal_event"] is not None else [])
    )
    persistent_origin = None if withdrawal_design is None or withdrawal_design["persistent_support_durability"] is None else withdrawal_design["persistent_support_durability"]["origin_time"]
    return {
        "schema_id": SCHEMA_ID, "analysis_kind": ANALYSIS_KIND, "scope_key": SCOPE_KEY, "research_only": True,
        "dataset_id": _text(document["dataset_id"], "dataset_id"), "scope_id": _text(document["scope_id"], "scope_id"),
        "scope_provenance": "declared_unverified", "scope_authenticated": False, "species_id": species_id,
        "taxonomic_class": taxonomic_class, "model_class": model_class, "design_class": design_class, "target_scope": target_scope, "intervention": intervention,
        "time_unit": time_unit, "maximum_primary_followup": maximum, "research_scope": research_scope,
        "durability_origins": {
            "unassisted_post_support_durability": unassisted_origin,
            "post_administration_durability_under_persistent_support": persistent_origin,
            "reinjury_challenge": None if reinjury_design is None else reinjury_design["challenge_time"],
        },
        "design_reporting_inventory": design_reporting,
        "analysis_denominator_semantics": "actual_valid_measured_independent_units_per_endpoint_time_control; allocation_is_not_analysis_inclusion; missing_null_attrition_exclusion_and_support_incompatibility_remain_visible",
        "dataset_provenance": provenance,
        "scope": {
            "cutaneous_in_vivo_wound_repair_regeneration_only": (
                target_scope["target_tissue"] == "cutaneous" and target_scope["target_region"] in CUTANEOUS_ANATOMICAL_SITES
                and all(item["anatomical_site"] in CUTANEOUS_ANATOMICAL_SITES for item in registries["strata"] + registries["wound_sites"])
            ),
            "single_species_taxonomic_exact_strain_sex_stage_comorbidity_injury_site_stage_and_followup_scope": True,
            "declared_research_scope": research_scope["description"], "ex_vivo_records_promote_native_gates": False,
            "pooled_effect_composite_regeneration_score_or_cross_species_ranking_performed": False,
        },
        "biological_validation_status": "not_established_by_this_tool",
        **{name: normalized_document[name] for name in normalized_names},
        "allocation_conservation": allocation_conservation, "observation_assessments": observation_assessments,
        "adverse_assessments": adverse_assessments, "qc_assessments": qc_assessments,
        "domain_summaries": summaries, "evidence_gates": gates,
        "research_completeness": {
            "evidence_status": overall_status, "gate_passed_for_research_evidence": overall_complete,
            "all_applicable_native_domains_measured_complete": overall_complete, "applicable_domains": applicable_domains,
            "blocking_domains": blocking_domains,
            "blocking_gate_ids": blocking_domains + ([] if treated_evidence_present else ["research_completeness.treated_scope"]),
            "blocking_reasons": [f"{domain}: {reason}" for domain in EMPIRICAL_DOMAINS for reason in gates[domain]["blocking_reasons"]] + ([] if treated_evidence_present else ["research_completeness: no genuine treated in-vivo scope has direct measured native evidence."]),
            "genuine_treated_organisms_and_evidence_present": treated_evidence_present,
            "maximum_positive_claim": "eligible_for_scoped_human_review" if overall_complete else "none",
            "human_review_status": "eligible_for_scoped_human_review" if overall_complete else "not_eligible",
            "human_review_meaning": "scoped_human_reviewer_assessment_only_never_clinical_eligibility",
            "arrive_2_0_or_wrahps_compliance_certified": False,
        },
        "biological_and_clinical_claim_gates": _claim_gates(), "readiness": {key: False for key in sorted(READINESS_KEYS)},
        "inference_boundaries": {
            "pooled_effect_composite_regeneration_score_or_cross_species_ranking_performed": False,
            "wounds_sites_sections_fields_images_constructs_assays_or_visits_inflate_organism_n": False,
            "paired_organisms_counted_twice_or_parallel_arms_share_organisms": False,
            "unknown_null_or_missing_pathology_treated_as_zero_absence_or_safety": False,
            "zero_denominator_treated_as_zero_percent": False, "terminal_cohorts_relabeled_as_later_longitudinal_survivors": False,
            "native_or_preinjury_reference_relabeled_as_independent_injured_control": False,
            "animal_human_species_or_developmental_stage_transfer_performed": False,
            "favorable_domains_offset_adverse_outcomes": False, "reinjury_substituted_for_post_withdrawal_durability": False,
            "clinical_safety_efficacy_cosmetic_rejuvenation_readiness_or_authorization_inferred": False,
            "declared_provenance_authenticated": False,
        },
        "input_summary": {
            **{f"{name}_count": count for name, count in registry_counts.items()},
            "nested_wound_site_records_are_independent_organisms": False, "minimum_independent_components_per_arm_stratum": 2,
            "independence_floor_is_power": False, "ex_vivo_constructs_satisfy_native_gates": False,
        },
        "nonclaims": [{"code": code, "status": "not_established_by_this_tool", "claim_supported": False, "blocking_reasons": [NONCLAIMS[code]]} for code in sorted(NONCLAIMS)],
        "resource_usage": {
            "input_bytes": {"limit": MAX_INPUT_BYTES, "checked_at_ingestion": True}, "json_nesting": {"limit": MAX_JSON_NESTING, "checked_at_ingestion": True},
            "json_nodes": {"limit": MAX_JSON_NODES, "checked_at_ingestion": True},
            **{name: {"used": count, "limit": limit} for (name, count), limit in zip(registry_counts.items(), count_limits.values(), strict=True)},
            "observations_per_organism": {"limit": MAX_OBSERVATIONS_PER_ORGANISM}, "schedule_assessments": {"limit": MAX_SCHEDULE_ASSESSMENTS},
            "required_combinations": {"used": budget.required, "limit": MAX_REQUIRED_COMBINATIONS, "by_domain": budget.by_domain, "charged_before_required_combination_materialization": True},
            "candidate_scopes": {"used": budget.candidates, "limit": MAX_CANDIDATE_SCOPES, "by_domain": budget.candidates_by_domain, "charged_before_per_site_schedule_probes": True},
            "index_work": {"used": budget.index, "limit": MAX_GRAPH_WORK, "charged_before_registry_indexing": True},
            "independence_graph_work": {"used": budget.graph, "limit": MAX_GRAPH_WORK, "charged_before_component_traversal": True},
            "independence_alias_references": {"used": budget.alias_references, "charged_before_owner_and_union_expansion": True},
            "blocking_reasons": {"used": budget.blocking_reasons, "limit": MAX_BLOCKING_REASONS}, "gaps_retained": {"limit": MAX_GAPS_RETAINED, "per_domain_truncation": True},
            "serialized_output_bytes": {"limit": MAX_OUTPUT_BYTES, "preflight_allocation_estimate": preflight_estimate, "preflight_checked_before_report_construction": True, "checked_at_encoding": True}, "by_domain": domain_resources,
        },
        "limitations": limitations, "method_limitations": list(LIMITATIONS),
    }


def assess_regenerative_repair_empirical_input(document: Mapping[str, Any]) -> dict[str, Any]:
    """Validate native records and return fail-closed independent-unit accounting."""
    try:
        return _build_report(document)
    except (TypeError, AttributeError, KeyError, IndexError) as error:
        raise ValueError(f"invalid regenerative-repair empirical structure: {error}") from error


def _validate_emitted_report(document: Mapping[str, Any], *, source_id: str = "native report") -> dict[str, Any]:
    """Privately reconstruct and exactly rebuild every native mirror before emission."""
    report = _mapping(document, f"source {source_id}")
    if report.get("schema_id") != SCHEMA_ID:
        raise ValueError(f"source {source_id} has unsupported regenerative-repair empirical schema")
    required = {
        "dataset_id", "scope_id", "model_class", "design_class", "species_id", "taxonomic_class", "target_scope", "intervention", "time_unit",
        "maximum_primary_followup", "research_scope", "design_reporting_inventory", "dataset_provenance", "strata", "arms", "assignment_components", "organisms",
        "wound_sites", "organism_dispositions", "wound_dispositions", "withdrawal_design", "reinjury_design", "requirements",
        "assays", "qc_records", "observations", "adverse_records", "evidence_ledger", "limitations",
    }
    missing = sorted(required - report.keys())
    if missing:
        raise ValueError(f"source {source_id} is missing native report fields: {', '.join(missing)}")
    reconstructed = {
        "schema_id": INPUT_SCHEMA_ID, "dataset_id": report["dataset_id"], "scope_id": report["scope_id"], "model_class": report["model_class"],
        "design_class": report["design_class"], "species_id": report["species_id"], "taxonomic_class": report["taxonomic_class"], "target_scope": report["target_scope"],
        "intervention": report["intervention"], "time_unit": report["time_unit"], "maximum_primary_followup": report["maximum_primary_followup"],
        "research_scope": report["research_scope"], "design_reporting": report["design_reporting_inventory"], "provenance": report["dataset_provenance"],
        **{name: report[name] for name in (
            "strata", "arms", "assignment_components", "organisms", "wound_sites", "organism_dispositions", "wound_dispositions",
            "withdrawal_design", "reinjury_design", "requirements", "assays", "qc_records", "observations", "adverse_records", "evidence_ledger",
        )}, "limitations": report["limitations"],
    }
    preflight_estimate = _preflight_serialized_ceiling(reconstructed)
    if preflight_estimate > MAX_OUTPUT_BYTES:
        raise ValueError(f"regenerative-repair empirical report preflight allocation estimate {preflight_estimate} exceeds {MAX_OUTPUT_BYTES} serialized bytes")
    try:
        expected = _build_report(reconstructed)
    except (TypeError, AttributeError, KeyError, IndexError) as error:
        raise ValueError(f"source {source_id} has invalid native reconstruction structure: {error}") from error
    if not _json_exact_equal(report, expected):
        raise ValueError(f"source {source_id} regenerative-repair native identities, conservation, counts, gates, claims, readiness, or resource mirrors are inconsistent")
    return report


def encode_regenerative_repair_empirical(report: Mapping[str, Any]) -> bytes:
    """Privately rebuild/validate, then emit exact iterative canonical JSON plus newline."""
    _validate_emitted_report(report)
    writer = _CanonicalWriter(MAX_OUTPUT_BYTES)
    _emit_canonical(report, writer)
    writer.write(b"\n")
    return writer.finish()

