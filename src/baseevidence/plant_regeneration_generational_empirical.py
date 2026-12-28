"""Offline deterministic native plant regeneration and generational evidence accounting.

Declared records are inventoried without simulation, protocol generation, phenotype
prediction, cross-species conversion, pooled efficacy, or safety inference. Exact
decimal values, typed lineage graphs, native-unit transitions, independent process
components, and canonical JSON are used throughout. Provenance is never authenticated.
"""

from __future__ import annotations

import heapq
import math
from collections.abc import Mapping, Sequence
from decimal import Decimal
from pathlib import Path
from typing import Any

from . import _empirical_core, _strict_json

SCHEMA_ID = "baseevidence-plant-regeneration-generational-empirical/1"
INPUT_SCHEMA_ID = "baseevidence-plant-regeneration-generational-empirical-input/1"
ANALYSIS_KIND = "offline_deterministic_plant_regeneration_generational_independent_unit_evidence_accounting"

PREFIX = "plant_regeneration_generational_empirical"
D1 = f"{PREFIX}.explant_callus_and_regeneration"
D2 = f"{PREFIX}.plantlet_rooting_acclimatization_and_establishment"
D3 = f"{PREFIX}.somaclonal_genomic_and_epigenomic_instability"
D4 = f"{PREFIX}.regenerated_plant_phenotype_and_function"
D5 = f"{PREFIX}.reproductive_development_and_fertility"
D6 = f"{PREFIX}.clonal_propagation_and_cycle_stability"
D7 = f"{PREFIX}.sexual_transmission_and_generational_outcomes"
EMPIRICAL_DOMAINS = (D1, D2, D3, D4, D5, D6, D7)
DOMAIN_CODES = {f"D{index}": domain for index, domain in enumerate(EMPIRICAL_DOMAINS, 1)}
DOMAIN_LEDGER_KEYS = {
    D1: "explant_callus_and_regeneration",
    D2: "plantlet_rooting_acclimatization_and_establishment",
    D3: "somaclonal_genomic_and_epigenomic_instability",
    D4: "regenerated_plant_phenotype_and_function",
    D5: "reproductive_development_and_fertility",
    D6: "clonal_propagation_and_cycle_stability",
    D7: "sexual_transmission_and_generational_outcomes",
}

PATHWAYS = (
    "direct_organogenesis", "direct_somatic_embryogenesis",
    "callus_mediated_organogenesis", "callus_mediated_embryogenesis",
)
PATHWAY_ROLES = {pathway: f"{pathway}_regeneration" for pathway in PATHWAYS}
D1_BASE_ROLES = frozenset({
    "initiated_explant_accounting", "callus_accounting", "vessel_run_accounting",
    "regeneration_unit_accounting", "nonresponse_necrosis_contamination_abortion_selection_failure",
    "independent_edited_regeneration_events",
})
D2_ROLES = frozenset({
    "rooting", "viable_plantlets", "acclimatization_transfer", "established_survival",
    "physiological_establishment", "viable_off_type_retention",
})
D3_ROLES = frozenset({
    "donor_baseline_separability", "culture_separability", "delivery_separability", "editor_separability",
    "intended_edit", "bystander_edit", "indels", "off_target_edit", "de_novo_snv", "cnv",
    "aneuploidy", "ploidy", "vector_integration", "ongoing_vector_integration", "ongoing_vector_expression", "mosaicism", "chimerism", "direct_epigenomic_measurement", "ongoing_editor_expression",
})
D4_ROLES = frozenset({
    "t0_survival", "morphology", "development", "growth", "physiology", "off_types", "declared_stress_outcomes",
})
REPRODUCTIVE_CONTROL_ROLES = frozenset({"self_cross_control", "reciprocal_cross_control", "fertile_tester_cross_control"})
D5_ROLES = frozenset({
    "flowering", "reproductive_organs", "male_gametes", "female_gametes", "pollination", "fertilization",
    "fruit_set", "seed_set", "seed_viability", "germination", "native_plant_cross_flower_fruit_seed_denominators",
    "independent_line_clusters", *REPRODUCTIVE_CONTROL_ROLES,
})
D6_ROLES = frozenset({
    "propagule_initiation", "multiplication", "rooting_cycle", "acclimatization_cycle", "cycle_survival",
    "cycle_off_types", "genomic_fidelity", "epigenomic_fidelity", "phenotypic_fidelity", "ongoing_editor_expression", "ongoing_vector_integration", "ongoing_vector_expression",
    "ramet_founding_nesting", "multicycle_stability",
})
D7_ROLES = frozenset({
    "allele_transmission", "zygosity", "segregation", "mosaic_resolution", "descendant_establishment",
    "descendant_phenotype", "descendant_fertility", "descendant_instability", "descendant_own_reproduction", "ongoing_editor_expression", "ongoing_vector_integration", "ongoing_vector_expression",
    *REPRODUCTIVE_CONTROL_ROLES,
})
ROLES_BY_DOMAIN = {
    D1: D1_BASE_ROLES | frozenset(PATHWAY_ROLES.values()), D2: D2_ROLES, D3: D3_ROLES | {"wgs_nondetection_proxy"},
    D4: D4_ROLES | {"genotype_proxy", "transcriptome_proxy", "editor_expression_proxy", "single_visible_trait_proxy"},
    D5: D5_ROLES, D6: D6_ROLES, D7: D7_ROLES | {"t1_detection_only_proxy"},
}
REQUIRED_ROLES = {D1: D1_BASE_ROLES, D2: D2_ROLES, D3: D3_ROLES, D4: D4_ROLES, D5: D5_ROLES, D6: D6_ROLES, D7: D7_ROLES}
PERSISTENCE_ROLES = frozenset({"ongoing_editor_expression", "ongoing_vector_expression", "ongoing_vector_integration"})
PROXY_ROLES = frozenset({
    "wgs_nondetection_proxy", "genotype_proxy", "transcriptome_proxy", "editor_expression_proxy",
    "single_visible_trait_proxy", "t1_detection_only_proxy",
})
QUANTITATIVE_ROLES = frozenset({
    "intended_edit", "bystander_edit", "indels", "off_target_edit", "de_novo_snv", "cnv", "aneuploidy",
    "ploidy", "vector_integration", "mosaicism", "chimerism", "allele_transmission", "zygosity", "segregation",
    "wgs_nondetection_proxy", "genotype_proxy", "transcriptome_proxy", "editor_expression_proxy", "t1_detection_only_proxy", "ongoing_editor_expression", "ongoing_vector_integration", "ongoing_vector_expression",
})

CONTROL_KINDS = frozenset({
    "uncultured_donor_baseline", "tissue_culture_only_regeneration", "mock", "delivery", "route", "vector",
    "editor_null", "non_targeting_guide", "fertile_tester", "reciprocal_cross", "conventional_clonal_reference",
    "null_segregant",
})
BATCH_KINDS = frozenset({"culture", "media", "hormone", "vessel", "delivery", "library", "sequencing"})
ARTIFACT_KINDS = frozenset({
    "none", "plate", "image", "library", "assay", "technical_replicate", "sibling", "seed", "ramet", "cross",
})
LOSS_REASONS = frozenset({
    "nonresponse", "contamination", "necrosis", "rooting_failure", "acclimatization_failure", "infertility",
    "non_germination", "death", "destructive_sampling", "abortion", "selection_failure", "loss_to_followup",
    "valid_exclusion", "unknown",
})

MAX_INPUT_BYTES = 32_000_000
MAX_OUTPUT_BYTES = 64_000_000
MAX_JSON_NESTING = 128
MAX_JSON_NODES = 1_000_000
MAX_JSON_INTEGER_DIGITS = 4000
MAX_DECIMAL_DIGITS = 4000
MAX_ARMS = 128
MAX_TYPED_RECORDS = 4096
MAX_LINEAGE_LINKS = 65_536
MAX_BATCHES = 4096
MAX_REQUIREMENTS = 4096
MAX_ASSAYS = 4096
MAX_QC_RECORDS = 65_536
MAX_OBSERVATIONS = 65_536
MAX_OBSERVATIONS_PER_SUBJECT = 4096
MAX_SCHEDULE_ASSESSMENTS = 128
MAX_SCOPE_SCOPES = 128
MAX_REQUIRED_COMBINATIONS = 1_000_000
MAX_CANDIDATE_SCOPES = 1_000_000
MAX_GRAPH_WORK = 1_000_000
MAX_BLOCKING_REASONS = 20_000
MAX_GAPS_RETAINED = 512
MAX_NATIVE_NUMBER = Decimal("1e300")

READINESS_KEYS = frozenset({
    "biological_validation_established", "agronomic_efficacy_established", "field_efficacy_established",
    "ecological_safety_established", "heritable_safety_established", "environmental_release_ready",
    "clinical_efficacy_established", "clinical_safety_established", "clinical_ready", "human_relevance_established",
    "lifespan_extension_established", "rejuvenation_established", "intervention_authorized",
})
NONCLAIMS = {
    "direct_path_not_callus": "Direct organogenesis and direct somatic embryogenesis are not routed through fictitious callus; each pathway remains native.",
    "roots_not_establishment": "Roots or a rooted shoot alone are not a viable plantlet, acclimatization, physiological establishment, or field performance.",
    "off_types_retained": "Viable off-types and null segregants remain in native denominators and are not silently deleted.",
    "wgs_nondetection_not_stability": "WGS non-detection is not genomic or epigenomic stability; direct epigenomic measurements remain separate.",
    "whole_plant_not_proxy": "Genotype, transcriptome, editor expression, or one visible trait never substitutes for whole-plant phenotype and function.",
    "vegetative_cycle_not_generation": "A clonal propagation cycle is not a sexual generation; source T0/T1 labels never override machine indices.",
    "t1_not_multigenerational": "T1 detection or transmission alone is not multigenerational evidence; descendants' own T2+ reproduction is required.",
    "independence_floor_not_power": "Two independent connected components per exact arm/species/genotype/environment/protocol/generation or cycle scope are a completeness floor, not power.",
    "technical_replicates_not_n": "Explants, shoots, calli, ramets, crosses, seeds, siblings, plates, images, libraries, and assays do not independently inflate n.",
    "unknown_null_not_zero": "Missing, null, unknown, below-LOD/LOQ, destructive sampling, and 0/0 are never observed zero, absence, survival, or stability.",
    "declared_provenance_unverified": "Dataset, lineage, subject, assay, observation, batch, and QC declarations are inventoried, not authenticated.",
    "scoped_review_only": "Research-record completeness permits at most eligible_for_scoped_human_review and no biological, agronomic, ecological, clinical, or readiness claim.",
    "no_pooling_or_conversion": "No cross-species, generation, clonal-cycle, arm, unit, efficacy, agronomic, ecological, or safety pooling or conversion is performed.",
}
LIMITATIONS = (
    "Deterministic standard-library accounting of declared native records only; no plant regeneration, segregation, or protocol simulation is run.",
    "All provenance, identity, donor, culture, assignment, founding, seed-family, assay, batch, disposition, and QC declarations remain unauthenticated.",
    "Measured positive and negative findings remain observations; research completeness is not biological validation, efficacy, safety, or release readiness.",
    "Missing, null, unknown, conflicting, unevaluable, synthetic, derived, model, and QC-only records fail closed and never become zero or measured evidence.",
    "Independent components preserve shared donor, culture, process batch, assignment, founding-line, cross, and seed-family dependence; two components are not power.",
    "The maximum positive claim is scoped human-review eligibility only; clinical, human, lifespan, rejuvenation, environmental, and authorization claims remain false.",
)

SCOPE_FIELDS = ("arm_id", "species_id", "genotype_id", "environment_id", "protocol_id", "sexual_generation_index", "clonal_cycle_index", "apomictic_cycle_index", "reproductive_mode")
SCOPE_TEXT_FIELDS = ("arm_id", "species_id", "genotype_id", "environment_id", "protocol_id")
BIOLOGICAL_REGISTRIES = (
    "donors", "explants", "cultures", "vessel_runs", "regeneration_events", "mosaic_sectors", "t0_plants",
    "founding_lines", "ramets", "propagation_cycles", "crosses", "seed_lots", "progeny_lines",
)


class _Issues(_empirical_core.Issues):
    def __init__(self, budget: _WorkBudget | None = None) -> None:
        super().__init__(
            budget,
            max_reasons=MAX_BLOCKING_REASONS,
            max_reason_bytes=1 << 60,
            max_reason_text_bytes=1 << 30,
        )

    def add(self, code: str, message: str) -> None:
        if message not in self._reason_set:
            if self.budget is not None:
                self.budget.charge_blocking(1)
            elif len(self.reasons) + 1 > MAX_BLOCKING_REASONS:
                raise ValueError(f"blocking reasons exceed the graph-wide budget of {MAX_BLOCKING_REASONS}")
            self._reason_set.add(message)
            self.reasons.append(message)
        if code not in self._code_set:
            self._code_set.add(code)
            self.codes.append(code)


class _Gaps(_empirical_core.Gaps):
    def __init__(self) -> None:
        super().__init__(max_retained=MAX_GAPS_RETAINED, sort_key=_canonical_json)

    def add(self, gap: dict[str, Any]) -> None:
        self.max_retained = MAX_GAPS_RETAINED
        super().add(gap)


class _WorkBudget:
    def __init__(self) -> None:
        self.required = 0
        self.candidates = 0
        self.graph = 0
        self.blocking_reasons = 0
        self.by_domain = {domain: 0 for domain in EMPIRICAL_DOMAINS}
        self.candidates_by_domain = {domain: 0 for domain in EMPIRICAL_DOMAINS}

    def charge_required(self, domain: str, count: int) -> None:
        if self.required + count > MAX_REQUIRED_COMBINATIONS:
            raise ValueError(f"required observation work exceeds the pre-materialization budget of {MAX_REQUIRED_COMBINATIONS}")
        self.required += count
        self.by_domain[domain] += count

    def charge_candidates(self, domain: str, count: int) -> None:
        if self.candidates + count > MAX_CANDIDATE_SCOPES:
            raise ValueError(f"candidate scope graph exceeds the pre-probe work budget of {MAX_CANDIDATE_SCOPES}")
        self.candidates += count
        self.candidates_by_domain[domain] += count

    def charge_graph(self, count: int) -> None:
        if self.graph + count > MAX_GRAPH_WORK:
            raise ValueError(f"typed lineage graph exceeds the pre-traversal work budget of {MAX_GRAPH_WORK}")
        self.graph += count

    def charge_blocking(self, count: int) -> None:
        if self.blocking_reasons + count > MAX_BLOCKING_REASONS:
            raise ValueError(f"blocking reasons exceed the graph-wide budget of {MAX_BLOCKING_REASONS}")
        self.blocking_reasons += count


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


def _nullable_boolean(value: Any, name: str) -> bool | None:
    return _empirical_core.require_nullable_boolean(value, name)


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


def _integer(value: Any, name: str, *, positive: bool = False, nullable: bool = False) -> int | None:
    return _empirical_core.require_integer(
        value,
        name,
        nullable=nullable,
        positive=positive,
        max_number=MAX_NATIVE_NUMBER,
    )


def _ids(value: Any, name: str, *, maximum: int = 4096, nullable: bool = False) -> list[str] | None:
    if value is None and nullable:
        return None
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
    if item["record_kind"] not in ("measured", "synthetic", "derived", "model", "qc_only"):
        raise ValueError(f"{name}.record_kind must be measured, synthetic, derived, model, or qc_only")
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


def _disposition(value: Any, name: str) -> dict[str, Any]:
    item = _mapping(value, name)
    fields = {
        "early_death", "withdrawn_or_lost", "validly_excluded", "unknown_disposition",
        "destructive_sampling", "loss_to_followup", "terminal_time", "terminal_prescheduled", "reason",
    }
    _keys(item, required=fields, name=name)
    return {
        **{field: _nullable_boolean(item[field], f"{name}.{field}") for field in fields - {"terminal_time", "terminal_prescheduled", "reason"}},
        "terminal_time": _decimal(item["terminal_time"], f"{name}.terminal_time", nullable=True, nonnegative=True),
        "terminal_prescheduled": _nullable_boolean(item["terminal_prescheduled"], f"{name}.terminal_prescheduled"),
        "reason": _nullable_text(item["reason"], f"{name}.reason"),
    }


def load_plant_regeneration_generational_empirical_input(path: str | Path) -> dict[str, Any]:
    """Load bounded strict UTF-8 JSON while retaining exact JSON decimal values."""
    raw = _strict_json.read_regular_bounded(path, MAX_INPUT_BYTES, "plant empirical input")
    document = _strict_json.parse_bounded_json(
        raw,
        "plant empirical input",
        max_nesting=MAX_JSON_NESTING,
        max_nodes=MAX_JSON_NODES,
        max_int_digits=MAX_JSON_INTEGER_DIGITS,
        max_decimal_digits=MAX_DECIMAL_DIGITS,
        max_native_number=MAX_NATIVE_NUMBER,
        parse_mode="decimal",
        count_leaf_depth=True,
    )
    if not isinstance(document, dict):
        raise ValueError("plant empirical input must be a JSON object")
    return document


def _canonical_number(value: int | float | Decimal) -> str:
    return _strict_json.canonical_number(value)


class _CanonicalWriter(_strict_json.CanonicalWriter):
    """Counting canonical sink; overflow retains at most the configured byte ceiling."""

    def __init__(self, limit: int | None = None) -> None:
        super().__init__(limit, ensure_ascii=False, indent=None, label="plant empirical report")


def _emit_canonical(value: Any, writer: _CanonicalWriter) -> None:
    """Iterator-frame canonical streaming with bounded depth and pending work."""
    _strict_json.emit_canonical(value, writer, max_nesting=MAX_JSON_NESTING)


def _canonical_json(value: Any) -> bytes:
    return _strict_json.encode_canonical_json(
        value,
        ensure_ascii=False,
        indent=None,
        max_nesting=MAX_JSON_NESTING,
        label="plant empirical report",
    )


def _json_exact_equal(left: Any, right: Any) -> bool:
    return _strict_json.json_exact_equal(left, right, max_nesting=MAX_JSON_NESTING)


def _registry(value: Any, name: str, id_field: str, maximum: int = MAX_TYPED_RECORDS) -> list[Mapping[str, Any]]:
    raw = _sequence(value, name)
    if len(raw) > maximum:
        raise ValueError(f"{name} exceeds {maximum} entries")
    items = [_mapping(item, f"{name}[{index}]") for index, item in enumerate(raw)]
    ids = [_text(item.get(id_field), f"{name}[{index}].{id_field}") for index, item in enumerate(items)]
    if len(set(ids)) != len(ids):
        raise ValueError(f"{name} contains duplicate {id_field} values")
    return items


ID_FIELD_BY_KIND = {
    "donor": "donor_id", "explant": "explant_id", "culture": "culture_id", "vessel_run": "vessel_run_id",
    "regeneration_event": "regeneration_event_id", "mosaic_sector": "mosaic_sector_id", "t0_plant": "t0_plant_id",
    "founding_line": "founding_line_id", "ramet": "ramet_id", "propagation_cycle": "propagation_cycle_id",
    "cross": "cross_id", "seed_lot": "seed_lot_id", "progeny_line": "progeny_line_id",
}
REGISTRY_BY_KIND = {kind: f"{kind}s" for kind in ID_FIELD_BY_KIND}
# The two irregular plurals are explicit; no identifier is inferred from a display label.
REGISTRY_BY_KIND.update({"culture": "cultures", "cross": "crosses", "progeny_line": "progeny_lines"})

COMMON_SUBJECT_FIELDS = {
    *SCOPE_FIELDS, "assignment_cluster_id", "founding_line_id", "source_sexual_generation_label",
    "source_clonal_cycle_label", "provenance", "disposition", "description",
}
MOSAICISM_STATES = frozenset({"mosaic", "non_mosaic", "resolved", "unknown", "not_assessed"})
CHIMERISM_STATES = frozenset({"chimeric", "non_chimeric", "resolved", "unknown", "not_assessed"})
ALLELE_DOSAGE_STATES = frozenset({"zero", "hemizygous", "heterozygous", "homozygous", "mixed", "unknown", "not_assessed"})
MOSAIC_RESOLUTION_STATES = frozenset({"resolved", "unresolved", "unknown", "not_assessed"})
ALLELE_IDENTITY_STATES = frozenset({"present", "absent", "mixed", "unresolved", "not_assessed"})
ZYGOSITY_MACHINE_STATES = frozenset({"homozygous", "hemizygous", "heterozygous", "mixed", "unresolved", "not_assessed"})
HOMELOG_HAPLOTYPE_RESOLUTION_STATES = frozenset({"resolved", "unresolved", "mixed", "not_assessed"})
REGISTRY_SPECS = {
    "donor": (
        {"donor_id": "text", "uncultured_baseline_assessed": "nullable_bool", "outcome_status": "text"},
        {"viable", "off_type", "dead", "lost", "unknown", "not_assessed"},
    ),
    "explant": (
        {"explant_id": "text", "explant_kind": "text", "outcome_status": "text"},
        {"initiated", "regenerated", "nonresponse", "necrosis", "contamination", "abortion", "selection_failed", "dead", "destructive_sampling", "unknown", "not_assessed"},
    ),
    "culture": (
        {"culture_id": "text", "culture_kind": "text", "culture_batch_id": "nullable_text", "media_batch_id": "nullable_text", "hormone_batch_id": "nullable_text", "outcome_status": "text"},
        {"active", "regenerated", "nonresponse", "necrosis", "contamination", "abortion", "selection_failed", "dead", "destructive_sampling", "unknown", "not_assessed"},
    ),
    "vessel_run": (
        {"vessel_run_id": "text", "vessel_kind": "text", "vessel_batch_id": "nullable_text", "outcome_status": "text"},
        {"completed", "contamination", "abortion", "unknown", "not_assessed"},
    ),
    "regeneration_event": (
        {"regeneration_event_id": "text", "pathway": "text", "edited": "bool", "independently_founded": "bool", "vessel_run_id": "nullable_text", "delivery_batch_id": "nullable_text", "outcome_status": "text"},
        {"regenerated", "nonresponse", "necrosis", "contamination", "abortion", "selection_failed", "destructive_sampling", "unknown", "not_assessed"},
    ),
    "mosaic_sector": (
        {"mosaic_sector_id": "text", "sector_kind": "text", "mosaicism_state": "text", "chimerism_state": "text", "allele_dosage_state": "text", "homeolog_resolution_state": "text", "haplotype_resolution_state": "text", "mosaic_resolution_state": "text", "outcome_status": "text"},
        {"viable", "off_type", "resolved", "destructive_sampling", "unknown", "not_assessed"},
    ),
    "t0_plant": (
        {"t0_plant_id": "text", "regeneration_event_id": "nullable_text", "rooted": "nullable_bool", "viable_plantlet": "nullable_bool", "acclimatized": "nullable_bool", "established": "nullable_bool", "viable_off_type": "nullable_bool", "mosaicism_state": "text", "chimerism_state": "text", "allele_dosage_state": "text", "homeolog_resolution_state": "text", "haplotype_resolution_state": "text", "outcome_status": "text"},
        {"rooted", "viable", "acclimatized", "established", "off_type", "rooting_failed", "acclimatization_failed", "dead", "destructive_sampling", "unknown", "not_assessed"},
    ),
    "founding_line": (
        {"founding_line_id": "text", "source_t0_plant_id": "text", "line_kind": "text", "outcome_status": "text"},
        {"active", "off_type", "null_segregant", "lost", "unknown", "not_assessed"},
    ),
    "ramet": (
        {"ramet_id": "text", "rooted": "nullable_bool", "acclimatized": "nullable_bool", "survived": "nullable_bool", "off_type": "nullable_bool", "fidelity_status": "text", "mosaicism_state": "text", "chimerism_state": "text", "allele_dosage_state": "text", "homeolog_resolution_state": "text", "haplotype_resolution_state": "text", "outcome_status": "text"},
        {"initiated", "multiplied", "rooted", "acclimatized", "surviving", "off_type", "rooting_failed", "acclimatization_failed", "dead", "destructive_sampling", "unknown", "not_assessed"},
    ),
    "propagation_cycle": (
        {"propagation_cycle_id": "text", "conventional_reference": "bool", "outcome_status": "text"},
        {"completed", "failed", "contamination", "unknown", "not_assessed"},
    ),
    "cross": (
        {"cross_id": "text", "cross_kind": "text", "male_parent_id": "text", "female_parent_id": "text", "reciprocal_cross_id": "nullable_text", "fertile_tester_used": "bool", "outcome_status": "text"},
        {"fertilized", "fruit_set", "seed_set", "no_pollination", "no_fertilization", "no_fruit", "no_seed", "unknown", "not_assessed"},
    ),
    "seed_lot": (
        {"seed_lot_id": "text", "cross_id": "nullable_text", "seed_family_id": "text", "outcome_status": "text"},
        {"viable", "nonviable", "non_germinating", "germinated", "lost", "destructive_sampling", "unknown", "not_assessed"},
    ),
    "progeny_line": (
        {"progeny_line_id": "text", "seed_lot_id": "text", "seed_family_id": "text", "allele_state": "text", "zygosity_state": "text", "homeolog_resolution_state": "text", "haplotype_resolution_state": "text", "mosaicism_state": "text", "chimerism_state": "text", "allele_dosage_state": "text", "mosaic_resolution_state": "text", "mosaic_resolved": "nullable_bool", "established": "nullable_bool", "fertile": "nullable_bool", "own_reproduction_assessed": "nullable_bool", "outcome_status": "text"},
        {"established", "off_type", "null_segregant", "non_germinating", "dead", "infertile", "fertile", "destructive_sampling", "unknown", "not_assessed"},
    ),
}


def _scope_values(item: Mapping[str, Any], name: str) -> dict[str, Any]:
    reproductive_mode = _text(item["reproductive_mode"], f"{name}.reproductive_mode")
    apomictic_cycle = _integer(item["apomictic_cycle_index"], f"{name}.apomictic_cycle_index")
    if reproductive_mode not in ("sexual", "apomictic"):
        raise ValueError(f"{name}.reproductive_mode must be sexual or apomictic")
    if reproductive_mode == "sexual" and apomictic_cycle != 0:
        raise ValueError(f"{name} sexual scope cannot advance an apomictic cycle")
    return {
        **{field: _text(item[field], f"{name}.{field}") for field in SCOPE_TEXT_FIELDS},
        "sexual_generation_index": _integer(item["sexual_generation_index"], f"{name}.sexual_generation_index"),
        "clonal_cycle_index": _integer(item["clonal_cycle_index"], f"{name}.clonal_cycle_index"),
        "apomictic_cycle_index": apomictic_cycle,
        "reproductive_mode": reproductive_mode,
    }


def _normalize_arms(value: Any) -> list[dict[str, Any]]:
    records = []
    for index, item in enumerate(_registry(value, "arms", "arm_id", MAX_ARMS)):
        name = f"arms[{index}]"
        _keys(item, required={"arm_id", "role", "control_kind", "provenance", "description"}, name=name)
        if item["role"] not in ("treated", "comparator"):
            raise ValueError(f"{name}.role must be treated or comparator")
        control = _nullable_text(item["control_kind"], f"{name}.control_kind")
        if item["role"] == "treated" and control is not None:
            raise ValueError(f"{name}.control_kind must be null for treated arms")
        if item["role"] == "comparator" and control not in CONTROL_KINDS:
            raise ValueError(f"{name}.control_kind is unsupported")
        records.append({
            "arm_id": item["arm_id"], "role": item["role"], "control_kind": control,
            "provenance": _provenance(item["provenance"], f"{name}.provenance"),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        })
    return sorted(records, key=lambda item: item["arm_id"])


def _normalize_clusters(value: Any, arm_ids: set[str]) -> list[dict[str, Any]]:
    records = []
    for index, item in enumerate(_registry(value, "assignment_clusters", "cluster_id", MAX_TYPED_RECORDS)):
        name = f"assignment_clusters[{index}]"
        _keys(item, required={"cluster_id", *SCOPE_FIELDS, "cluster_kind", "provenance", "description"}, name=name)
        scope = _scope_values(item, name)
        if scope["arm_id"] not in arm_ids:
            raise ValueError(f"{name} references an undeclared arm")
        records.append({
            "cluster_id": item["cluster_id"], **scope,
            "cluster_kind": _text(item["cluster_kind"], f"{name}.cluster_kind"),
            "provenance": _provenance(item["provenance"], f"{name}.provenance"),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        })
    return sorted(records, key=lambda item: item["cluster_id"])


def _normalize_batches(value: Any) -> list[dict[str, Any]]:
    records = []
    for index, item in enumerate(_registry(value, "process_batches", "batch_id", MAX_BATCHES)):
        name = f"process_batches[{index}]"
        _keys(item, required={"batch_id", "batch_kind", "provenance", "description"}, name=name)
        if item["batch_kind"] not in BATCH_KINDS:
            raise ValueError(f"{name}.batch_kind is unsupported")
        records.append({
            "batch_id": item["batch_id"], "batch_kind": item["batch_kind"],
            "provenance": _provenance(item["provenance"], f"{name}.provenance"),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        })
    return sorted(records, key=lambda item: item["batch_id"])


def _common_subject(item: Mapping[str, Any], name: str, cluster_map: Mapping[str, Any]) -> dict[str, Any]:
    scope = _scope_values(item, name)
    cluster_id = _text(item["assignment_cluster_id"], f"{name}.assignment_cluster_id")
    cluster = cluster_map.get(cluster_id)
    if cluster is None or any(cluster[field] != scope[field] for field in SCOPE_FIELDS):
        raise ValueError(f"{name} has an orphan cluster or cross-scope assignment relabeling")
    return {
        **scope, "assignment_cluster_id": cluster_id,
        "founding_line_id": _nullable_text(item["founding_line_id"], f"{name}.founding_line_id"),
        "source_sexual_generation_label": _nullable_text(item["source_sexual_generation_label"], f"{name}.source_sexual_generation_label", maximum=200),
        "source_clonal_cycle_label": _nullable_text(item["source_clonal_cycle_label"], f"{name}.source_clonal_cycle_label", maximum=200),
        "provenance": _provenance(item["provenance"], f"{name}.provenance"),
        "disposition": _disposition(item["disposition"], f"{name}.disposition"),
        "description": _text(item["description"], f"{name}.description", maximum=4000),
    }


def _normalize_biological(document: Mapping[str, Any], cluster_map: Mapping[str, Any]) -> dict[str, list[dict[str, Any]]]:
    result: dict[str, list[dict[str, Any]]] = {}
    global_ids: dict[str, str] = {}
    for kind, registry_name in REGISTRY_BY_KIND.items():
        id_field = ID_FIELD_BY_KIND[kind]
        extra_fields, statuses = REGISTRY_SPECS[kind]
        records = []
        for index, item in enumerate(_registry(document[registry_name], registry_name, id_field)):
            name = f"{registry_name}[{index}]"
            _keys(item, required=COMMON_SUBJECT_FIELDS | set(extra_fields), name=name)
            if item["outcome_status"] not in statuses:
                raise ValueError(f"{name}.outcome_status is unsupported")
            normalized = _common_subject(item, name, cluster_map)
            for field, field_type in extra_fields.items():
                value = item[field]
                if field_type == "text":
                    normalized[field] = _text(value, f"{name}.{field}")
                elif field_type == "nullable_text":
                    normalized[field] = _nullable_text(value, f"{name}.{field}")
                elif field_type == "bool":
                    normalized[field] = _boolean(value, f"{name}.{field}")
                elif field_type == "nullable_bool":
                    normalized[field] = _nullable_boolean(value, f"{name}.{field}")
                else:  # Registry declarations are closed and programmer-checked.
                    raise ValueError(f"unsupported registry field type {field_type}")
            subject_id = normalized[id_field]
            if subject_id in global_ids:
                raise ValueError(f"globally duplicate subject ID {subject_id} across {global_ids[subject_id]} and {registry_name}")
            global_ids[subject_id] = registry_name
            records.append(normalized)
        result[registry_name] = sorted(records, key=lambda item: item[id_field])
    return result


def _subject_index(registries: Mapping[str, Any], *, include_transitions: bool = False) -> dict[str, tuple[str, Mapping[str, Any]]]:
    result = {}
    for kind, registry_name in REGISTRY_BY_KIND.items():
        for item in registries[registry_name]:
            result[item[ID_FIELD_BY_KIND[kind]]] = (kind, item)
    if include_transitions:
        for item in registries["transitions"]:
            result[item["transition_id"]] = ("transition", item)
    return result


def _scope_key(item: Mapping[str, Any]) -> tuple[Any, ...]:
    return tuple(item[field] for field in SCOPE_FIELDS)


def _same_native_scope(source: Mapping[str, Any], target: Mapping[str, Any]) -> bool:
    return all(source[field] == target[field] for field in SCOPE_TEXT_FIELDS) and source["reproductive_mode"] == target["reproductive_mode"]


# (source kind, target kind, sexual-generation delta, clonal-cycle delta, apomictic-cycle delta).
_LINK_SPECS_WITHOUT_APOMIXIS = {
    "donor_explant": ("donor", "explant", 0, 0),
    "explant_culture": ("explant", "culture", 0, 0),
    "culture_vessel": ("culture", "vessel_run", 0, 0),
    "direct_regeneration": ("explant", "regeneration_event", 0, 0),
    "culture_regeneration": ("culture", "regeneration_event", 0, 0),
    "vessel_regeneration": ("vessel_run", "regeneration_event", 0, 0),
    "regeneration_sector": ("regeneration_event", "mosaic_sector", 0, 0),
    "regeneration_t0": ("regeneration_event", "t0_plant", 0, 0),
    "sector_t0": ("mosaic_sector", "t0_plant", 0, 0),
    "t0_founding": ("t0_plant", "founding_line", 0, 0),
    "founding_ramet": ("founding_line", "ramet", 0, 0),
    "ramet_cycle": ("ramet", "propagation_cycle", 0, 1),
    "cycle_ramet": ("propagation_cycle", "ramet", 0, 0),
    "t0_cross": ("t0_plant", "cross", 0, 0),
    "progeny_cross": ("progeny_line", "cross", 0, 0),
    "cross_seed": ("cross", "seed_lot", 1, 0),
    "seed_progeny": ("seed_lot", "progeny_line", 0, 0),
}
LINK_SPECS = {kind: (*spec, 0) for kind, spec in _LINK_SPECS_WITHOUT_APOMIXIS.items()}
LINK_SPECS.update({
    "apomictic_t0_seed": ("t0_plant", "seed_lot", 0, 0, 1),
    "apomictic_progeny_seed": ("progeny_line", "seed_lot", 0, 0, 1),
})
CROSS_PARENT_LINKS = frozenset({"t0_cross", "progeny_cross"})


def _validate_lineage_links(value: Any, subjects: Mapping[str, tuple[str, Mapping[str, Any]]], budget: _WorkBudget) -> list[dict[str, Any]]:
    records = []
    adjacency = {subject_id: [] for subject_id in subjects}
    indegree = {subject_id: 0 for subject_id in subjects}
    for index, item in enumerate(_registry(value, "lineage_links", "link_id", MAX_LINEAGE_LINKS)):
        name = f"lineage_links[{index}]"
        _keys(item, required={"link_id", "link_kind", "from_id", "to_id", "provenance", "description"}, name=name)
        spec = LINK_SPECS.get(item["link_kind"])
        if spec is None:
            raise ValueError(f"{name}.link_kind is unsupported")
        source_entry, target_entry = subjects.get(item["from_id"]), subjects.get(item["to_id"])
        if source_entry is None or target_entry is None:
            raise ValueError(f"{name} has an orphan from_id or to_id")
        source_kind, source = source_entry
        target_kind, target = target_entry
        expected = (source_kind, target_kind)
        if expected != spec[:2]:
            raise ValueError(f"{name} typed edge {expected} does not match {spec[:2]}")
        if not _same_native_scope(source, target):
            cross_arm_only = item["link_kind"] in CROSS_PARENT_LINKS and source["reproductive_mode"] == target["reproductive_mode"] and all(source[field] == target[field] for field in SCOPE_TEXT_FIELDS[1:])
            if not cross_arm_only:
                raise ValueError(f"{name} crosses arm/species/genotype/environment/protocol scope")
        sexual_delta = target["sexual_generation_index"] - source["sexual_generation_index"]
        clonal_delta = target["clonal_cycle_index"] - source["clonal_cycle_index"]
        apomictic_delta = target["apomictic_cycle_index"] - source["apomictic_cycle_index"]
        if (sexual_delta, clonal_delta, apomictic_delta) != spec[2:]:
            raise ValueError(f"{name} skips or relabels a sexual generation, clonal cycle, or apomictic cycle")
        records.append({
            "link_id": item["link_id"], "link_kind": item["link_kind"], "from_id": item["from_id"], "to_id": item["to_id"],
            "provenance": _provenance(item["provenance"], f"{name}.provenance"),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        })
        adjacency[item["from_id"]].append(item["to_id"])
        indegree[item["to_id"]] += 1
    records.sort(key=lambda item: item["link_id"])
    budget.charge_graph(len(subjects) + len(records))
    ready = [node for node, degree in indegree.items() if degree == 0]
    heapq.heapify(ready)
    visited = 0
    while ready:
        node = heapq.heappop(ready)
        visited += 1
        for child in sorted(adjacency[node], reverse=True):
            indegree[child] -= 1
            if indegree[child] == 0:
                heapq.heappush(ready, child)
    if visited != len(subjects):
        raise ValueError("typed lineage graph contains a cycle; survivor stitching and cyclic identity laundering are not allowed")
    return records


def _in_out(links: Sequence[Mapping[str, Any]], subjects: Mapping[str, tuple[str, Mapping[str, Any]]]) -> tuple[dict[str, list[Mapping[str, Any]]], dict[str, list[Mapping[str, Any]]]]:
    incoming = {subject_id: [] for subject_id in subjects}
    outgoing = {subject_id: [] for subject_id in subjects}
    for link in links:
        incoming[link["to_id"]].append(link)
        outgoing[link["from_id"]].append(link)
    return incoming, outgoing


def _validate_batch_reference(item: Mapping[str, Any], field: str, kind: str, batch_map: Mapping[str, Any], name: str) -> None:
    batch_id = item[field]
    if batch_id is not None and (batch_id not in batch_map or batch_map[batch_id]["batch_kind"] != kind):
        raise ValueError(f"{name}.{field} references an undeclared or wrong-kind {kind} batch")


def _validate_relationships(registries: Mapping[str, Any], links: Sequence[Mapping[str, Any]]) -> None:
    subjects = _subject_index(registries)
    incoming, outgoing = _in_out(links, subjects)
    seeded_crosses = {link["from_id"] for link in links if link["link_kind"] == "cross_seed"}
    apomictic_seed_lots = {link["to_id"] for link in links if link["link_kind"] in ("apomictic_t0_seed", "apomictic_progeny_seed")}
    batch_map = {item["batch_id"]: item for item in registries["process_batches"]}
    for kind, registry_name in REGISTRY_BY_KIND.items():
        for item in registries[registry_name]:
            subject_id = item[ID_FIELD_BY_KIND[kind]]
            name = f"{registry_name} {subject_id}"
            if kind in {"donor", "explant", "culture", "vessel_run", "regeneration_event", "mosaic_sector", "t0_plant", "founding_line"}:
                if item["sexual_generation_index"] != 0 or item["clonal_cycle_index"] != 0 or item["apomictic_cycle_index"] != 0:
                    raise ValueError(f"{name} must remain T0/clonal/apomictic cycle zero; source labels cannot relabel indices")
            if kind == "cross" and (item["reproductive_mode"] != "sexual" or item["apomictic_cycle_index"] != 0):
                raise ValueError(f"{name} sexual crosses cannot acquire an apomictic mode/cycle")
            if kind in {"cross", "seed_lot", "progeny_line"} and item["clonal_cycle_index"] != 0:
                raise ValueError(f"{name} reproductive records cannot acquire a clonal-cycle index")
            if kind in {"seed_lot", "progeny_line"} and (item["reproductive_mode"] == "sexual" and item["sexual_generation_index"] < 1 or item["reproductive_mode"] == "apomictic" and item["apomictic_cycle_index"] < 1):
                raise ValueError(f"{name} descendants must advance exactly their declared sexual or apomictic index")
            if kind == "propagation_cycle" and item["clonal_cycle_index"] < 1:
                raise ValueError(f"{name} propagation cycles start at one and cannot skip a cycle")
            for field, batch_kind in (
                ("culture_batch_id", "culture"), ("media_batch_id", "media"), ("hormone_batch_id", "hormone"),
                ("vessel_batch_id", "vessel"), ("delivery_batch_id", "delivery"),
            ):
                if field in item:
                    _validate_batch_reference(item, field, batch_kind, batch_map, name)
            if kind in ("mosaic_sector", "t0_plant", "ramet", "progeny_line"):
                if item["mosaicism_state"] not in MOSAICISM_STATES or item["chimerism_state"] not in CHIMERISM_STATES or item["allele_dosage_state"] not in ALLELE_DOSAGE_STATES:
                    raise ValueError(f"{name} has unsupported mosaicism/chimerism/allele-dosage state")
            if kind in ("mosaic_sector", "progeny_line") and item["mosaic_resolution_state"] not in MOSAIC_RESOLUTION_STATES:
                raise ValueError(f"{name} has unsupported mosaic-resolution state")
            if kind in ("mosaic_sector", "t0_plant", "ramet", "progeny_line") and (
                item["homeolog_resolution_state"] not in HOMELOG_HAPLOTYPE_RESOLUTION_STATES
                or item["haplotype_resolution_state"] not in HOMELOG_HAPLOTYPE_RESOLUTION_STATES
            ):
                raise ValueError(f"{name} has unsupported homeolog/haplotype resolution state")
            if kind in ("mosaic_sector", "t0_plant", "ramet", "progeny_line") and item["mosaicism_state"] == "non_mosaic" and item["allele_dosage_state"] == "mixed":
                raise ValueError(f"{name} non_mosaic subject cannot carry mixed allele dosage")
            if kind == "progeny_line" and (item["mosaic_resolved"] is True) != (item["mosaic_resolution_state"] == "resolved"):
                raise ValueError(f"{name} mosaic_resolved and mosaic_resolution_state disagree")
            if kind == "progeny_line" and (
                item["allele_state"] not in ALLELE_IDENTITY_STATES or item["zygosity_state"] not in ZYGOSITY_MACHINE_STATES
                or item["homeolog_resolution_state"] not in HOMELOG_HAPLOTYPE_RESOLUTION_STATES
                or item["haplotype_resolution_state"] not in HOMELOG_HAPLOTYPE_RESOLUTION_STATES
            ):
                raise ValueError(f"{name} has unsupported allele/homeolog/haplotype resolution state")
            parents = incoming[subject_id]
            children = outgoing[subject_id]
            if kind in {"donor", "explant", "culture", "vessel_run", "regeneration_event", "mosaic_sector", "t0_plant"} and item["founding_line_id"] is not None:
                raise ValueError(f"{name} cannot predeclare a descendant founding identity")
            if kind == "donor":
                if parents:
                    raise ValueError(f"{name} donor cannot have an upstream parent or cyclic identity")
            elif kind == "explant":
                if [link["link_kind"] for link in parents] != ["donor_explant"]:
                    raise ValueError(f"{name} requires exactly one donor_explant parent")
            elif kind == "culture":
                if [link["link_kind"] for link in parents] != ["explant_culture"]:
                    raise ValueError(f"{name} requires exactly one explant_culture parent")
                if item["culture_kind"] not in ("callus", "embryogenic"):
                    raise ValueError(f"{name}.culture_kind must be callus or embryogenic")
            elif kind == "vessel_run":
                if [link["link_kind"] for link in parents] != ["culture_vessel"]:
                    raise ValueError(f"{name} requires exactly one culture_vessel parent")
            elif kind == "regeneration_event":
                pathway_parents = [link for link in parents if link["link_kind"] in ("direct_regeneration", "culture_regeneration")]
                vessel_parents = [link for link in parents if link["link_kind"] == "vessel_regeneration"]
                if item["pathway"] not in PATHWAYS or len(pathway_parents) != 1 or len(parents) != len(pathway_parents) + len(vessel_parents) or len(vessel_parents) > 1:
                    raise ValueError(f"{name} requires exactly one native pathway parent and at most one vessel parent")
                pathway_kind = pathway_parents[0]["link_kind"]
                if item["pathway"].startswith("direct_") and (pathway_kind != "direct_regeneration" or vessel_parents):
                    raise ValueError(f"{name} direct pathway cannot have actual culture/callus/vessel ancestry or a fictitious callus parent")
                if item["pathway"].startswith("callus_mediated_") and pathway_kind != "culture_regeneration":
                    raise ValueError(f"{name} callus-mediated pathway requires an actual culture parent")
                if pathway_kind == "culture_regeneration":
                    culture = subjects[pathway_parents[0]["from_id"]][1]
                    required_culture = "embryogenic" if item["pathway"].endswith("embryogenesis") else "callus"
                    if culture["culture_kind"] != required_culture:
                        raise ValueError(f"{name} pathway and culture kind are inconsistent")
                if item["pathway"] == "direct_somatic_embryogenesis" and pathway_kind != "direct_regeneration":
                    raise ValueError(f"{name} direct embryogenesis must originate at the explant")
                if (item["vessel_run_id"] is None) != (not vessel_parents):
                    raise ValueError(f"{name} vessel_run_id and vessel_regeneration edge must agree")
                if vessel_parents and item["vessel_run_id"] != vessel_parents[0]["from_id"]:
                    raise ValueError(f"{name} vessel identity is inconsistent")
            elif kind == "mosaic_sector":
                if [link["link_kind"] for link in parents] != ["regeneration_sector"]:
                    raise ValueError(f"{name} requires one regeneration_sector parent")
            elif kind == "t0_plant":
                if len(parents) != 1 or parents[0]["link_kind"] not in ("regeneration_t0", "sector_t0"):
                    raise ValueError(f"{name} requires exactly one regeneration or mosaic-sector parent")
                source_regeneration = parents[0]["from_id"]
                if parents[0]["link_kind"] == "sector_t0":
                    sector_parents = incoming[source_regeneration]
                    source_regeneration = sector_parents[0]["from_id"]
                if item["regeneration_event_id"] != source_regeneration:
                    raise ValueError(f"{name} regeneration_event_id does not match its typed parent")
                if item["established"] is True and not all(item[field] is True for field in ("rooted", "viable_plantlet", "acclimatized")):
                    raise ValueError(f"{name} establishment requires rooting, viable plantlet, and acclimatization")
                if item["acclimatized"] is True and item["viable_plantlet"] is not True:
                    raise ValueError(f"{name} acclimatization requires a viable plantlet")
                if item["viable_plantlet"] is True and item["rooted"] is not True:
                    raise ValueError(f"{name} viable plantlet requires rooting")
                if item["outcome_status"] == "established" and item["established"] is not True:
                    raise ValueError(f"{name} established outcome lacks establishment flags")
                if item["founding_line_id"] is not None:
                    raise ValueError(f"{name} cannot predeclare its founding line; the founding record carries the typed link")
            elif kind == "founding_line":
                if [link["link_kind"] for link in parents] != ["t0_founding"]:
                    raise ValueError(f"{name} requires exactly one T0 founding parent")
                if item["source_t0_plant_id"] != parents[0]["from_id"] or item["founding_line_id"] != subject_id:
                    raise ValueError(f"{name} founding identity/source mismatch")
                if item["line_kind"] not in ("edited", "unedited", "control", "off_type", "null_segregant"):
                    raise ValueError(f"{name}.line_kind is unsupported")
            elif kind == "propagation_cycle":
                if [link["link_kind"] for link in parents] != ["ramet_cycle"]:
                    raise ValueError(f"{name} requires exactly one prior-cycle ramet")
                if item["founding_line_id"] != subjects[parents[0]["from_id"]][1]["founding_line_id"]:
                    raise ValueError(f"{name} founding-line identity laundering detected")
            elif kind == "ramet":
                if len(parents) != 1 or parents[0]["link_kind"] not in ("founding_ramet", "cycle_ramet"):
                    raise ValueError(f"{name} requires exactly one founding-line or prior-cycle parent")
                expected = "founding_ramet" if item["clonal_cycle_index"] == 0 else "cycle_ramet"
                if parents[0]["link_kind"] != expected:
                    raise ValueError(f"{name} clonal cycle does not match its parent edge")
                expected_founding = parents[0]["from_id"] if expected == "founding_ramet" else subjects[parents[0]["from_id"]][1]["founding_line_id"]
                if item["founding_line_id"] != expected_founding:
                    raise ValueError(f"{name} founding-line identity laundering detected")
                if item["survived"] is True and item["clonal_cycle_index"] > 0 and not all(item[field] is True for field in ("rooted", "acclimatized")):
                    raise ValueError(f"{name} cycle survival requires rooting and acclimatization")
            elif kind == "cross":
                parent_links = [link for link in parents if link["link_kind"] in CROSS_PARENT_LINKS]
                if len(parents) != len(parent_links) or not 1 <= len(parent_links) <= 2:
                    raise ValueError(f"{name} requires one self parent or two sexual parents")
                parent_ids = {link["from_id"] for link in parent_links}
                if parent_ids != {item["male_parent_id"], item["female_parent_id"]}:
                    raise ValueError(f"{name} male/female identities do not match typed sexual parent edges")
                male = subjects[item["male_parent_id"]][1]
                if male["sexual_generation_index"] == 0:
                    male_foundings = {link["to_id"] for link in outgoing[item["male_parent_id"]] if link["link_kind"] == "t0_founding"}
                else:
                    male_foundings = {male["founding_line_id"]}
                if item["founding_line_id"] not in male_foundings:
                    raise ValueError(f"{name} cross does not retain its male parent's exact founding line")
                if item["cross_kind"] not in ("self", "outcross", "reciprocal_cross", "fertile_tester"):
                    raise ValueError(f"{name}.cross_kind is unsupported")
                if item["cross_kind"] == "self" and (len(parent_ids) != 1 or item["male_parent_id"] != item["female_parent_id"]):
                    raise ValueError(f"{name} self cross requires the same male/female parent")
                if item["cross_kind"] != "self" and len(parent_ids) != 2:
                    raise ValueError(f"{name} non-self cross requires two parents")
                if item["fertile_tester_used"] != (item["cross_kind"] == "fertile_tester"):
                    raise ValueError(f"{name} fertile-tester flag and kind disagree")
                if item["reciprocal_cross_id"] is not None:
                    reciprocal = subjects.get(item["reciprocal_cross_id"])
                    if reciprocal is None or reciprocal[0] != "cross":
                        raise ValueError(f"{name} reciprocal cross is an orphan")
                    other = reciprocal[1]
                    if other["reciprocal_cross_id"] != subject_id or other["male_parent_id"] != item["female_parent_id"] or other["female_parent_id"] != item["male_parent_id"]:
                        raise ValueError(f"{name} reciprocal cross does not reverse male/female parents exactly")
                if item["cross_kind"] == "reciprocal_cross" and item["reciprocal_cross_id"] is None:
                    raise ValueError(f"{name} reciprocal_cross kind requires a reciprocal record")
            elif kind == "seed_lot":
                if len(parents) != 1:
                    raise ValueError(f"{name} requires exactly one sexual-cross or apomictic parent; orphan/multiple-parent seed lots are invalid")
                expected_parent = "cross_seed" if item["reproductive_mode"] == "sexual" else "apomictic_t0_seed" if subjects[parents[0]["from_id"]][0] == "t0_plant" else "apomictic_progeny_seed"
                if [link["link_kind"] for link in parents] != [expected_parent]:
                    raise ValueError(f"{name} requires its exact {expected_parent} parent")
                if item["reproductive_mode"] == "sexual" and item["cross_id"] != parents[0]["from_id"] or item["reproductive_mode"] == "apomictic" and item["cross_id"] is not None:
                    raise ValueError(f"{name} cross identity and reproductive mode disagree")
                parent = subjects[parents[0]["from_id"]][1]
                if subjects[parents[0]["from_id"]][0] == "t0_plant":
                    expected_foundings = {link["to_id"] for link in outgoing[parents[0]["from_id"]] if link["link_kind"] == "t0_founding"}
                else:
                    expected_foundings = {parent["founding_line_id"]}
                if item["founding_line_id"] not in expected_foundings:
                    raise ValueError(f"{name} founding-line identity laundering detected")
            elif kind == "progeny_line":
                if [link["link_kind"] for link in parents] != ["seed_progeny"] or item["seed_lot_id"] != parents[0]["from_id"]:
                    raise ValueError(f"{name} requires its exact seed_lot parent")
                seed = subjects[parents[0]["from_id"]][1]
                if item["seed_family_id"] != seed["seed_family_id"] or item["founding_line_id"] != seed["founding_line_id"]:
                    raise ValueError(f"{name} seed-family/founding identity laundering detected")
                if item["own_reproduction_assessed"] is True and not (item["established"] is True and item["fertile"] is True):
                    raise ValueError(f"{name} own reproduction requires established fertile descendants")
                if item["own_reproduction_assessed"] is True and not any(
                    link["link_kind"] == "progeny_cross" and link["to_id"] in seeded_crosses
                    or link["link_kind"] == "apomictic_progeny_seed" and link["to_id"] in apomictic_seed_lots
                    for link in children
                ):
                    raise ValueError(f"{name} own reproduction requires actual descendant crosses/apomictic seed lots, not a fertility flag")
            if kind not in {"donor", "explant", "culture", "vessel_run", "regeneration_event", "mosaic_sector", "t0_plant"} and item["founding_line_id"] is None:
                raise ValueError(f"{name} lacks founding-line nesting")
            if item["founding_line_id"] is not None and item["founding_line_id"] not in subjects:
                raise ValueError(f"{name} has an orphan founding_line_id")
            if kind == "regeneration_event" and item["outcome_status"] == "regenerated" and not any(link["link_kind"] in ("regeneration_t0", "regeneration_sector") for link in children):
                raise ValueError(f"{name} declares regeneration without a native T0/mosaic descendant")
            if kind == "t0_plant" and (item["established"] is True or item["viable_off_type"] is True) and not any(link["link_kind"] == "t0_founding" for link in children):
                raise ValueError(f"{name} viable established/off-type record cannot be deleted before founding-line accounting")


def _independence_components(registries: Mapping[str, Any], links: Sequence[Mapping[str, Any]], budget: _WorkBudget) -> dict[str, str]:
    """Return stable connected-component roots preserving process and family dependence."""
    subjects = _subject_index(registries)
    parent: dict[str, str] = {}

    def find(node: str) -> str:
        parent.setdefault(node, node)
        root = node
        while parent[root] != root:
            root = parent[root]
        while parent[node] != node:
            next_node = parent[node]
            parent[node] = root
            node = next_node
        return root

    def union(left: str, right: str) -> None:
        left_root, right_root = find(left), find(right)
        if left_root == right_root:
            return
        if right_root < left_root:
            left_root, right_root = right_root, left_root
        parent[right_root] = left_root

    for subject_id, (kind, item) in subjects.items():
        find(subject_id)
        union(subject_id, f"assignment:{item['assignment_cluster_id']}")
        if item.get("founding_line_id") is not None:
            union(subject_id, f"founding:{item['founding_line_id']}")
        if item.get("seed_family_id") is not None:
            union(subject_id, f"seed-family:{item['seed_family_id']}")
        for field, batch_kind in (
            ("culture_batch_id", "culture"), ("media_batch_id", "media"), ("hormone_batch_id", "hormone"),
            ("vessel_batch_id", "vessel"), ("delivery_batch_id", "delivery"),
        ):
            if item.get(field) is not None:
                union(subject_id, f"batch:{batch_kind}:{item[field]}")
    assay_map = {item["assay_id"]: item for item in registries.get("assays", [])}
    for observation in registries.get("observations", []):
        assay = assay_map[observation["assay_id"]]
        for field, batch_kind in (("library_batch_id", "library"), ("sequencing_batch_id", "sequencing")):
            if assay[field] is not None:
                union(observation["subject_id"], f"batch:{batch_kind}:{assay[field]}")
    for link in links:
        union(link["from_id"], link["to_id"])
    budget.charge_graph(len(parent) + len(links))
    return {subject_id: find(subject_id) for subject_id in subjects}


TRANSITION_TOPOLOGY = {
    "donor": {("uncultured_donor", "explant_initiation"), ("uncultured_donor", "donor_baseline")},
    "explant": {
        ("explant_initiation", "regeneration_event"), ("explant_initiation", "callus_initiation"),
        ("explant_initiation", "embryogenic_culture"),
    },
    "culture": {
        ("callus_initiation", "regeneration_event"), ("embryogenic_culture", "regeneration_event"),
        ("callus_initiation", "vessel_run"), ("embryogenic_culture", "vessel_run"),
    },
    "vessel_run": {("vessel_run", "regeneration_event")},
    "regeneration_event": {("regeneration_event", "t0_plant")},
    "mosaic_sector": {("mosaic_sector", "t0_plant")},
    "t0_plant": {
        ("t0_plant", "rooted_plantlet"), ("rooted_plantlet", "acclimatized_plant"),
        ("acclimatized_plant", "established_t0"), ("established_t0", "founding_line"), ("established_t0", "sexual_cross"),
        ("apomictic_reproduction", "seed_lot"),
    },
    "founding_line": {("founding_line", "clonal_cycle"), ("founding_line", "founding_line_accounting")},
    "ramet": {
        ("propagule_initiation", "multiplication"), ("multiplication", "rooting"),
        ("rooting", "acclimatization"), ("acclimatization", "cycle_survival"),
        ("cycle_survival", "clonal_cycle"),
    },
    "propagation_cycle": {("clonal_cycle", "propagule_initiation")},
    "progeny_line": {
        ("descendant_establishment", "sexual_cross"), ("descendant_fertility", "descendant_reproduction"),
        ("apomictic_reproduction", "seed_lot"),
    },
    "cross": {("sexual_cross", "seed_lot")},
    "seed_lot": {("seed_lot", "progeny_establishment")},
}
TRANSITION_CATEGORY_FIELDS = ("advanced_subject_ids", "resolved_loss_subject_ids", "validly_excluded_subject_ids", "unknown_subject_ids")


def _normalize_transitions(value: Any, registries: Mapping[str, Any], cluster_map: Mapping[str, Any], links: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    subjects = _subject_index(registries)
    typed_edges = {(link["from_id"], link["to_id"]): link["link_kind"] for link in links}
    records = []
    allocation_seen = set()
    for index, item in enumerate(_registry(value, "transitions", "transition_id", MAX_TYPED_RECORDS)):
        name = f"transitions[{index}]"
        array_fields = {"allocated_subject_ids", *TRANSITION_CATEGORY_FIELDS, "advanced_child_ids"}
        fields = COMMON_SUBJECT_FIELDS | array_fields | {
            "transition_id", "accounting_role", "from_stage", "to_stage", "allocated_native_unit", "advanced_native_unit",
            "parent_child_links", "loss_reasons",
        }
        _keys(item, required=fields, name=name)
        normalized = _common_subject(item, name, cluster_map)
        normalized.update({
            "transition_id": item["transition_id"],
            "accounting_role": _text(item["accounting_role"], f"{name}.accounting_role"),
            "from_stage": _text(item["from_stage"], f"{name}.from_stage"),
            "to_stage": _text(item["to_stage"], f"{name}.to_stage"),
            "allocated_native_unit": _text(item["allocated_native_unit"], f"{name}.allocated_native_unit", maximum=100),
            "advanced_native_unit": _nullable_text(item["advanced_native_unit"], f"{name}.advanced_native_unit", maximum=100),
        })
        for field in array_fields:
            normalized[field] = _ids(item[field], f"{name}.{field}", maximum=MAX_TYPED_RECORDS)
        parent_child = []
        for link_index, raw in enumerate(_sequence(item["parent_child_links"], f"{name}.parent_child_links")):
            link_name = f"{name}.parent_child_links[{link_index}]"
            link_item = _mapping(raw, link_name)
            _keys(link_item, required={"parent_id", "child_ids"}, name=link_name)
            parent_child.append({
                "parent_id": _text(link_item["parent_id"], f"{link_name}.parent_id"),
                "child_ids": _ids(link_item["child_ids"], f"{link_name}.child_ids", maximum=MAX_TYPED_RECORDS),
            })
        if len(parent_child) > MAX_TYPED_RECORDS:
            raise ValueError(f"{name}.parent_child_links exceeds {MAX_TYPED_RECORDS}")
        normalized["parent_child_links"] = sorted(parent_child, key=lambda row: row["parent_id"])
        reasons = []
        for reason_index, raw in enumerate(_sequence(item["loss_reasons"], f"{name}.loss_reasons")):
            reason_name = f"{name}.loss_reasons[{reason_index}]"
            reason_item = _mapping(raw, reason_name)
            _keys(reason_item, required={"subject_id", "reason"}, name=reason_name)
            if reason_item["reason"] not in LOSS_REASONS:
                raise ValueError(f"{reason_name}.reason is unsupported")
            reasons.append({"subject_id": _text(reason_item["subject_id"], f"{reason_name}.subject_id"), "reason": reason_item["reason"]})
        normalized["loss_reasons"] = sorted(reasons, key=lambda row: (row["subject_id"], row["reason"]))
        allocated = normalized["allocated_subject_ids"]
        allocated_set = set(allocated)
        categories = [normalized[field] for field in TRANSITION_CATEGORY_FIELDS]
        combined = [subject_id for category in categories for subject_id in category]
        if len(combined) != len(set(combined)) or set(combined) != allocated_set:
            raise ValueError(f"{name} must conserve allocated = advanced + resolved_loss + validly_excluded + unknown exactly once")
        if any(subject_id not in subjects for subject_id in combined + normalized["advanced_child_ids"]):
            raise ValueError(f"{name} has an orphan allocated/category/child subject")
        if allocated:
            allocated_kinds = {subjects[subject_id][0] for subject_id in allocated}
            if len(allocated_kinds) != 1:
                raise ValueError(f"{name} pools different allocated native subject kinds")
            allocated_kind = next(iter(allocated_kinds))
            direction = (normalized["from_stage"], normalized["to_stage"])
            if direction not in TRANSITION_TOPOLOGY.get(allocated_kind, set()):
                raise ValueError(f"{name} has invalid native stage topology {direction} for {allocated_kind}")
        for subject_id in combined:
            subject = subjects[subject_id][1]
            if _scope_key(subject) != _scope_key(normalized) or subject["assignment_cluster_id"] != normalized["assignment_cluster_id"]:
                raise ValueError(f"{name} switches denominator, assignment, or native scope")
            if normalized["founding_line_id"] is not None and subject.get("founding_line_id") != normalized["founding_line_id"]:
                raise ValueError(f"{name} pools founding identities")
        for child in normalized["advanced_child_ids"]:
            if child not in subjects:
                raise ValueError(f"{name} has an orphan advanced child")
        child_ids = normalized["advanced_child_ids"]
        if (normalized["advanced_native_unit"] is not None) != bool(child_ids):
            raise ValueError(f"{name} advanced_native_unit is required exactly for one-to-many child accounting")
        parent_rows = normalized["parent_child_links"]
        if child_ids:
            if {row["parent_id"] for row in parent_rows} != set(normalized["advanced_subject_ids"]):
                raise ValueError(f"{name} every advanced parent requires exact parent-child links")
            flattened = [child for row in parent_rows for child in row["child_ids"]]
            if len(flattened) != len(set(flattened)) or set(flattened) != set(child_ids):
                raise ValueError(f"{name} split/pool child counts do not equal advanced_child_ids")
            for row in parent_rows:
                if row["parent_id"] not in allocated_set:
                    raise ValueError(f"{name} parent-child parent is outside allocated denominator")
                for child in row["child_ids"]:
                    edge_kind = typed_edges.get((row["parent_id"], child))
                    if edge_kind is None:
                        raise ValueError(f"{name} child {child} lacks an exact typed lineage edge from {row['parent_id']}")
                    child_subject = subjects[child][1]
                    compared_fields = SCOPE_TEXT_FIELDS[1:] if edge_kind in CROSS_PARENT_LINKS else SCOPE_TEXT_FIELDS
                    if child_subject["reproductive_mode"] != normalized["reproductive_mode"] or any(child_subject[field] != normalized[field] for field in compared_fields):
                        raise ValueError(f"{name} child crosses an undeclared native scope, reproductive mode, or control-parent direction")
                    if edge_kind not in CROSS_PARENT_LINKS and normalized["founding_line_id"] is not None and child_subject.get("founding_line_id") != normalized["founding_line_id"]:
                        raise ValueError(f"{name} child pools or launders founding identity")
        elif parent_rows:
            raise ValueError(f"{name} parent_child_links require advanced children")
        if {row["subject_id"] for row in normalized["loss_reasons"]} != set(normalized["resolved_loss_subject_ids"]):
            raise ValueError(f"{name} every resolved loss requires exactly one declared native loss reason")
        if len({row["subject_id"] for row in normalized["loss_reasons"]}) != len(normalized["loss_reasons"]):
            raise ValueError(f"{name} duplicate loss reasons launder identity")
        for subject_id in allocated:
            identity = (normalized["allocated_native_unit"], normalized["from_stage"], normalized["to_stage"], _scope_key(normalized), subject_id)
            if identity in allocation_seen:
                raise ValueError(f"{name} allocates {subject_id} more than once on the same native unit basis")
            allocation_seen.add(identity)
        records.append(normalized)
    return sorted(records, key=lambda item: item["transition_id"])


def _validate_required_stage_chains(registries: Mapping[str, Any], links: Sequence[Mapping[str, Any]], budget: _WorkBudget | None = None) -> None:
    """Require every lineage edge and every declared same-unit stage exactly once."""
    transitions = registries["transitions"]
    subject_count = sum(len(registries[name]) for name in BIOLOGICAL_REGISTRIES)
    allocated_edges = sum(len(row["child_ids"]) for transition in transitions for row in transition["parent_child_links"])
    if budget is not None:
        budget.charge_graph(subject_count + len(links) + len(transitions) + allocated_edges)
    edge_counts: dict[tuple[str, str], int] = {}
    stage_counts: dict[tuple[str, str, str], int] = {}
    expected_edges = set()
    outgoing_by_subject: dict[str, set[str]] = {}
    for link in links:
        expected_edges.add((link["from_id"], link["to_id"]))
        outgoing_by_subject.setdefault(link["from_id"], set()).add(link["link_kind"])
    for transition in transitions:
        for row in transition["parent_child_links"]:
            for child in row["child_ids"]:
                key = (row["parent_id"], child)
                edge_counts[key] = edge_counts.get(key, 0) + 1
        for allocated in transition["allocated_subject_ids"]:
            key = (allocated, transition["from_stage"], transition["to_stage"])
            stage_counts[key] = stage_counts.get(key, 0) + 1
    missing = sorted(expected_edges - edge_counts.keys())
    repeated = sorted(edge for edge, count in edge_counts.items() if count != 1)
    if missing or repeated or set(edge_counts) != expected_edges:
        raise ValueError(f"exact required-stage-chain conservation failed: missing edges={missing[:8]}, repeated edges={repeated[:8]}")
    subjects = _subject_index(registries)
    required_stages: dict[str, set[tuple[str, str]]] = {}
    for kind, registry_name in REGISTRY_BY_KIND.items():
        for item in registries[registry_name]:
            subject_id = item[ID_FIELD_BY_KIND[kind]]
            required: set[tuple[str, str]] = set()
            outgoing_kinds = outgoing_by_subject.get(subject_id, set())
            if kind == "donor" and "donor_explant" not in outgoing_kinds:
                required.add(("uncultured_donor", "donor_baseline"))
            elif kind == "founding_line" and "founding_ramet" not in outgoing_kinds:
                required.add(("founding_line", "founding_line_accounting"))
            elif kind == "cross":
                required.add(("sexual_cross", "seed_lot"))
            elif kind == "seed_lot":
                required.add(("seed_lot", "progeny_establishment"))
            if kind == "t0_plant":
                required.add(("t0_plant", "rooted_plantlet"))
                if item["rooted"] is True:
                    required.add(("rooted_plantlet", "acclimatized_plant"))
                if item["acclimatized"] is True:
                    required.add(("acclimatized_plant", "established_t0"))
            elif kind == "ramet":
                required.update({
                    ("propagule_initiation", "multiplication"), ("multiplication", "rooting"),
                    ("rooting", "acclimatization"), ("acclimatization", "cycle_survival"),
                })
            elif kind == "progeny_line" and item["own_reproduction_assessed"] is True:
                required.add(("descendant_fertility", "descendant_reproduction"))
            required_stages[subject_id] = required
    for subject_id, stages in required_stages.items():
        for from_stage, to_stage in stages:
            key = (subject_id, from_stage, to_stage)
            if stage_counts.get(key) != 1:
                kind = subjects[subject_id][0]
                raise ValueError(f"exact required-stage-chain conservation failed for {kind} {subject_id}: {from_stage}->{to_stage} count={stage_counts.get(key, 0)}")


ROLE_SUBJECT_KINDS = {
    "initiated_explant_accounting": {"explant"}, "callus_accounting": {"culture"}, "vessel_run_accounting": {"vessel_run"},
    "regeneration_unit_accounting": {"regeneration_event"}, "nonresponse_necrosis_contamination_abortion_selection_failure": {"transition"},
    "independent_edited_regeneration_events": {"regeneration_event"},
    **{PATHWAY_ROLES[pathway]: {"regeneration_event"} for pathway in PATHWAYS},
    **{role: {"t0_plant"} for role in D2_ROLES},
    "donor_baseline_separability": {"donor"}, "culture_separability": {"culture"}, "delivery_separability": {"regeneration_event"},
    "editor_separability": {"regeneration_event"},
    **{role: {"t0_plant", "mosaic_sector", "ramet", "progeny_line"} for role in D3_ROLES - {"donor_baseline_separability", "culture_separability", "delivery_separability", "editor_separability"}},
    "wgs_nondetection_proxy": {"t0_plant", "ramet", "progeny_line"},
    **{role: {"donor", "t0_plant", "ramet", "progeny_line"} for role in ROLES_BY_DOMAIN[D4]},
    "flowering": {"donor", "t0_plant", "progeny_line"}, "reproductive_organs": {"donor", "t0_plant", "progeny_line"},
    "male_gametes": {"donor", "t0_plant", "progeny_line", "cross"}, "female_gametes": {"donor", "t0_plant", "progeny_line", "cross"},
    "pollination": {"cross"}, "fertilization": {"cross"}, "fruit_set": {"cross", "seed_lot"}, "seed_set": {"cross", "seed_lot"},
    "seed_viability": {"seed_lot"}, "germination": {"seed_lot", "progeny_line"},
    "native_plant_cross_flower_fruit_seed_denominators": {"transition"}, "independent_line_clusters": {"founding_line", "progeny_line"},
    **{role: {"cross"} for role in REPRODUCTIVE_CONTROL_ROLES},
    **{role: {"ramet", "propagation_cycle"} for role in D6_ROLES - {"ramet_founding_nesting"} - PERSISTENCE_ROLES},
    "ramet_founding_nesting": {"founding_line", "ramet"},
    **{role: {"progeny_line"} for role in ROLES_BY_DOMAIN[D7] - REPRODUCTIVE_CONTROL_ROLES - PERSISTENCE_ROLES},
}
COLLECTION_MODES = frozenset({"in_vitro", "greenhouse", "growth_chamber", "field", "laboratory", "longitudinal", "molecular"})
QC_BY_DOMAIN = {
    D1: {"native_unit_accounting", "pathway_identity"},
    D2: {"establishment_horizon", "plantlet_identity"},
    D3: {"genomic_epigenomic_separability", "ploidy_calibration", "mosaic_detection"},
    D4: {"whole_plant_longitudinal_identity", "off_type_retention"},
    D5: {"flower_fruit_seed_identity", "gamete_control_validity"},
    D6: {"cycle_fidelity", "founding_nesting"},
    D7: {"allele_specificity", "segregation_accounting", "generation_accuracy"},
}
QC_COMPONENTS = frozenset().union(*QC_BY_DOMAIN.values(), {
    "specificity", "sensitivity", "assay_positive_controls", "assay_negative_controls", "stage_matrix_qc",
    "provenance_chain", "precision", "lod", "loq", "matrix", "stability",
})


def _expected_assay(requirement: Mapping[str, Any]) -> tuple[str, bool]:
    role = requirement["role"]
    return f"{role}_native_assay", role in QUANTITATIVE_ROLES


def _required_qc_components(assay: Mapping[str, Any], requirement: Mapping[str, Any]) -> tuple[str, ...]:
    components = {
        "specificity", "sensitivity", "assay_positive_controls", "assay_negative_controls", "stage_matrix_qc",
        "provenance_chain", *QC_BY_DOMAIN[requirement["domain"]],
    }
    if assay["quantitative"]:
        components.update(("precision", "lod", "loq", "matrix", "stability"))
    return tuple(sorted(components))


def _normalize_applicability(value: Any) -> dict[str, Any]:
    raw = _mapping(value, "research_scope.domain_applicability")
    _keys(raw, required=set(DOMAIN_CODES), name="research_scope.domain_applicability")
    result = {}
    for code, domain in DOMAIN_CODES.items():
        name = f"research_scope.domain_applicability.{code}"
        item = _mapping(raw[name.split(".")[-1]], name)
        fields = {
            "applicable", "rationale", "arm_ids", "species_ids", "genotype_ids", "environment_ids", "protocol_ids",
            "scopes", "required_control_kinds", "required_roles_by_arm",
        }
        _keys(item, required=fields, name=name)
        applicable = _boolean(item["applicable"], f"{name}.applicable")
        normalized = {
            "applicable": applicable, "rationale": _text(item["rationale"], f"{name}.rationale", maximum=4000),
            "arm_ids": _ids(item["arm_ids"], f"{name}.arm_ids", maximum=MAX_ARMS),
            "species_ids": _ids(item["species_ids"], f"{name}.species_ids", maximum=16),
            "genotype_ids": _ids(item["genotype_ids"], f"{name}.genotype_ids", maximum=MAX_ARMS),
            "environment_ids": _ids(item["environment_ids"], f"{name}.environment_ids", maximum=MAX_ARMS),
            "protocol_ids": _ids(item["protocol_ids"], f"{name}.protocol_ids", maximum=MAX_ARMS),
            "required_control_kinds": _ids(item["required_control_kinds"], f"{name}.required_control_kinds", maximum=len(CONTROL_KINDS)),
        }
        if any(kind not in CONTROL_KINDS for kind in normalized["required_control_kinds"]):
            raise ValueError(f"{name}.required_control_kinds contains an unsupported control")
        scopes = []
        seen_scopes = set()
        for scope_index, scope_raw in enumerate(_sequence(item["scopes"], f"{name}.scopes")):
            scope_name = f"{name}.scopes[{scope_index}]"
            scope_item = _mapping(scope_raw, scope_name)
            _keys(scope_item, required={"sexual_generation_index", "clonal_cycle_index", "apomictic_cycle_index", "reproductive_mode"}, name=scope_name)
            pair = (
                _integer(scope_item["sexual_generation_index"], f"{scope_name}.sexual_generation_index"),
                _integer(scope_item["clonal_cycle_index"], f"{scope_name}.clonal_cycle_index"),
                _integer(scope_item["apomictic_cycle_index"], f"{scope_name}.apomictic_cycle_index"),
                _text(scope_item["reproductive_mode"], f"{scope_name}.reproductive_mode"),
            )
            if pair[3] not in ("sexual", "apomictic") or pair[3] == "sexual" and pair[2] != 0:
                raise ValueError(f"{scope_name} has inconsistent reproductive mode/apomictic cycle")
            if pair in seen_scopes:
                raise ValueError(f"{name}.scopes contains duplicate generation/cycle scopes")
            seen_scopes.add(pair)
            scopes.append({"sexual_generation_index": pair[0], "clonal_cycle_index": pair[1], "apomictic_cycle_index": pair[2], "reproductive_mode": pair[3]})
        if len(scopes) > MAX_SCOPE_SCOPES:
            raise ValueError(f"{name}.scopes exceeds {MAX_SCOPE_SCOPES}")
        normalized["scopes"] = sorted(scopes, key=lambda row: (row["sexual_generation_index"], row["clonal_cycle_index"], row["apomictic_cycle_index"], row["reproductive_mode"]))
        roles_raw = _mapping(item["required_roles_by_arm"], f"{name}.required_roles_by_arm")
        if set(roles_raw) != set(normalized["arm_ids"]):
            raise ValueError(f"{name}.required_roles_by_arm keys must exactly match arm_ids")
        roles_by_arm = {}
        for arm_id, roles_value in roles_raw.items():
            roles = _ids(roles_value, f"{name}.required_roles_by_arm.{arm_id}", maximum=len(ROLES_BY_DOMAIN[domain]))
            if any(role not in ROLES_BY_DOMAIN[domain] for role in roles):
                raise ValueError(f"{name} has a role outside {domain}")
            roles_by_arm[arm_id] = roles
        normalized["required_roles_by_arm"] = roles_by_arm
        list_fields = ("arm_ids", "species_ids", "genotype_ids", "environment_ids", "protocol_ids", "required_control_kinds")
        if applicable and (any(not normalized[field] for field in list_fields[:-1]) or not scopes):
            raise ValueError(f"{name} applicable scope requires exact nonempty native scope lists")
        if not applicable and (any(normalized[field] for field in list_fields) or scopes or any(roles_by_arm.values())):
            raise ValueError(f"{name} not-applicable scope must have empty native scope and role lists")
        result[code] = normalized
    return result


def _scope_product(applicability: Mapping[str, Any]) -> set[tuple[Any, ...]]:
    return {
        (arm_id, species_id, genotype_id, environment_id, protocol_id, scope["sexual_generation_index"], scope["clonal_cycle_index"], scope["apomictic_cycle_index"], scope["reproductive_mode"])
        for arm_id in applicability["arm_ids"] for species_id in applicability["species_ids"]
        for genotype_id in applicability["genotype_ids"] for environment_id in applicability["environment_ids"]
        for protocol_id in applicability["protocol_ids"] for scope in applicability["scopes"]
    }


def _validate_requirements(value: Any) -> list[dict[str, Any]]:
    records = []
    for index, item in enumerate(_registry(value, "requirements", "requirement_id", MAX_REQUIREMENTS)):
        name = f"requirements[{index}]"
        fields = {
            "requirement_id", "domain", "role", "subject_kind", *SCOPE_FIELDS, "stage", "native_unit", "resolution_scope",
            "collection_mode", "schedule", "prespecified", "description",
        }
        _keys(item, required=fields, name=name)
        domain, role, kind = item["domain"], item["role"], item["subject_kind"]
        if domain not in EMPIRICAL_DOMAINS or role not in ROLES_BY_DOMAIN[domain] or kind not in ROLE_SUBJECT_KINDS.get(role, set()):
            raise ValueError(f"{name} has an unsupported domain/role/native subject-kind combination")
        if item["collection_mode"] not in COLLECTION_MODES:
            raise ValueError(f"{name}.collection_mode is unsupported")
        resolution_scope = _text(item["resolution_scope"], f"{name}.resolution_scope")
        if resolution_scope not in ("whole_line_resolved", "sector_specific", "not_applicable"):
            raise ValueError(f"{name}.resolution_scope is unsupported")
        if domain != D3 and resolution_scope != "not_applicable":
            raise ValueError(f"{name}.resolution_scope is only meaningful as whole_line_resolved/sector_specific within D3")
        scope = _scope_values(item, name)
        if domain == D3 and resolution_scope == "whole_line_resolved" and role not in {"donor_baseline_separability", "culture_separability", "delivery_separability", "editor_separability"}:
            expected_kind = "ramet" if scope["clonal_cycle_index"] > 0 else "progeny_line" if scope["sexual_generation_index"] > 0 else "t0_plant"
            if kind != expected_kind:
                raise ValueError(f"{name} whole-line resolved D3 role requires {expected_kind} in its exact generation/cycle scope, not {kind}")
        schedule = _times(item["schedule"], f"{name}.schedule")
        records.append({
            "requirement_id": item["requirement_id"], "domain": domain, "role": role, "subject_kind": kind,
            **scope, "stage": _text(item["stage"], f"{name}.stage"),
            "native_unit": _text(item["native_unit"], f"{name}.native_unit", maximum=100), "resolution_scope": resolution_scope,
            "collection_mode": item["collection_mode"], "schedule": schedule,
            "prespecified": _boolean(item["prespecified"], f"{name}.prespecified"),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        })
    return sorted(records, key=lambda item: item["requirement_id"])


def _validate_assays(value: Any, batch_map: Mapping[str, Any]) -> list[dict[str, Any]]:
    records = []
    for index, item in enumerate(_registry(value, "assays", "assay_id", MAX_ASSAYS)):
        name = f"assays[{index}]"
        fields = {
            "assay_id", "domain", "kind", "quantitative", "species_id", "reagent_id", "reagent_species_id",
            "matrix_appropriate", "stage_appropriate", "library_batch_id", "sequencing_batch_id",
            "library_sequencing_not_applicable", "provenance", "direct_empirical", "direct_measurement", "description",
        }
        _keys(item, required=fields, name=name)
        if item["domain"] not in EMPIRICAL_DOMAINS:
            raise ValueError(f"{name}.domain is unsupported")
        record = {
            "assay_id": item["assay_id"], "domain": item["domain"], "kind": _text(item["kind"], f"{name}.kind"),
            "quantitative": _boolean(item["quantitative"], f"{name}.quantitative"),
            "species_id": _text(item["species_id"], f"{name}.species_id"),
            "reagent_id": _text(item["reagent_id"], f"{name}.reagent_id"),
            "reagent_species_id": _text(item["reagent_species_id"], f"{name}.reagent_species_id"),
            "matrix_appropriate": _boolean(item["matrix_appropriate"], f"{name}.matrix_appropriate"),
            "stage_appropriate": _boolean(item["stage_appropriate"], f"{name}.stage_appropriate"),
            "library_batch_id": _nullable_text(item["library_batch_id"], f"{name}.library_batch_id"),
            "sequencing_batch_id": _nullable_text(item["sequencing_batch_id"], f"{name}.sequencing_batch_id"),
            "library_sequencing_not_applicable": _boolean(item["library_sequencing_not_applicable"], f"{name}.library_sequencing_not_applicable"),
            "provenance": _provenance(item["provenance"], f"{name}.provenance"), **_direct_flags(item, name),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        }
        _validate_batch_reference(record, "library_batch_id", "library", batch_map, name)
        _validate_batch_reference(record, "sequencing_batch_id", "sequencing", batch_map, name)
        batched = record["library_batch_id"] is not None or record["sequencing_batch_id"] is not None
        if record["library_sequencing_not_applicable"] == batched:
            raise ValueError(f"{name} library/sequencing applicability and batch IDs disagree")
        if not record["library_sequencing_not_applicable"] and (record["library_batch_id"] is None or record["sequencing_batch_id"] is None):
            raise ValueError(f"{name} sequencing-backed assays require both library and sequencing batch identities")
        records.append(record)
    return sorted(records, key=lambda item: item["assay_id"])


def _validate_qc(value: Any, assays: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    assay_ids = {item["assay_id"] for item in assays}
    records, seen = [], set()
    for index, item in enumerate(_registry(value, "qc_records", "qc_id", MAX_QC_RECORDS)):
        name = f"qc_records[{index}]"
        fields = {"qc_id", "assay_id", "component", "status", "provenance", "direct_empirical", "direct_measurement", "description"}
        _keys(item, required=fields, name=name)
        if item["assay_id"] not in assay_ids or item["component"] not in QC_COMPONENTS:
            raise ValueError(f"{name} references an undeclared assay or unsupported component")
        identity = (item["assay_id"], item["component"])
        if identity in seen:
            raise ValueError(f"{name} duplicates an assay/component QC identity")
        seen.add(identity)
        if item["status"] not in ("passed", "failed", "not_assessed", "unevaluable"):
            raise ValueError(f"{name}.status is unsupported")
        records.append({
            "qc_id": item["qc_id"], "assay_id": item["assay_id"], "component": item["component"], "status": item["status"],
            "provenance": _provenance(item["provenance"], f"{name}.provenance"), **_direct_flags(item, name),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        })
    return sorted(records, key=lambda item: item["qc_id"])


def _native_value(value: Any, name: str, quantitative: bool) -> Decimal | str | None:
    if value is None:
        return None
    return _decimal(value, name, nonnegative=True) if quantitative else _text(value, name, maximum=4000)


def _validate_observations(value: Any, registries: Mapping[str, Any], requirements: Sequence[Mapping[str, Any]], assays: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    subjects = _subject_index(registries, include_transitions=True)
    requirement_map = {item["requirement_id"]: item for item in requirements}
    assay_map = {item["assay_id"]: item for item in assays}
    records, per_subject = [], {}
    for index, item in enumerate(_registry(value, "observations", "observation_id", MAX_OBSERVATIONS)):
        name = f"observations[{index}]"
        fields = {
            "observation_id", "domain", "requirement_id", "assay_id", "subject_id", "subject_kind", *SCOPE_FIELDS,
            "scheduled_time", "actual_time", "status", "status_reason", "detection_status", "provenance",
            "direct_empirical", "direct_measurement", "native_value", "native_unit", "lod", "loq", "denominator_n",
            "denominator_unit", "fully_ascertained", "source_context", "technical_artifact_kind", "technical_artifact_count", "description",
        }
        _keys(item, required=fields, name=name)
        requirement, assay = requirement_map.get(item["requirement_id"]), assay_map.get(item["assay_id"])
        subject_entry = subjects.get(item["subject_id"])
        if requirement is None or assay is None or subject_entry is None:
            raise ValueError(f"{name} references an undeclared requirement, assay, or subject")
        kind, subject = subject_entry
        if (
            item["domain"] != requirement["domain"] or assay["domain"] != requirement["domain"]
            or kind != requirement["subject_kind"] or item["subject_kind"] != kind
            or any(item[field] != requirement[field] or item[field] != subject[field] for field in SCOPE_FIELDS)
        ):
            raise ValueError(f"{name} domain, typed subject, or exact native scope is inconsistent")
        if item["status"] not in ("measured", "not_assessed", "unevaluable", "conflicting", "unknown"):
            raise ValueError(f"{name}.status is unsupported")
        detection = item["detection_status"]
        if detection not in ("positive", "negative", "below_lod", "below_loq", "observed_zero", "not_applicable"):
            raise ValueError(f"{name}.detection_status is unsupported")
        quantitative = assay["quantitative"]
        native_value = _native_value(item["native_value"], f"{name}.native_value", quantitative)
        lod = _decimal(item["lod"], f"{name}.lod", nullable=True, positive=True)
        loq = _decimal(item["loq"], f"{name}.loq", nullable=True, positive=True)
        denominator_n = _integer(item["denominator_n"], f"{name}.denominator_n", positive=True, nullable=True)
        denominator_unit = _nullable_text(item["denominator_unit"], f"{name}.denominator_unit", maximum=100)
        fully_ascertained = _nullable_boolean(item["fully_ascertained"], f"{name}.fully_ascertained")
        if lod is not None and loq is not None and lod > loq:
            raise ValueError(f"{name}.lod cannot exceed loq")
        if not quantitative and (lod is not None or loq is not None):
            raise ValueError(f"{name} qualitative observation cannot carry numeric LOD/LOQ")
        if item["status"] == "measured":
            if detection == "positive" and (native_value is None or quantitative and native_value <= 0):
                raise ValueError(f"{name} positive detection requires a positive native value or qualitative finding")
            if detection == "negative" and native_value is None:
                raise ValueError(f"{name} negative measured finding requires a native result, not null")
            if detection == "observed_zero" and (not quantitative or native_value != 0):
                raise ValueError(f"{name} observed_zero requires an exact numeric zero")
            if detection == "negative" and quantitative and native_value == 0:
                raise ValueError(f"{name} numeric zero must use observed_zero with a fully ascertained nonzero denominator")
            if detection in ("below_lod", "below_loq") and native_value is not None:
                raise ValueError(f"{name} below-LOD/LOQ native_value must be null")
            if detection == "below_lod" and lod is None or detection == "below_loq" and loq is None:
                raise ValueError(f"{name} bounded detection requires its native bound")
            if detection == "not_applicable":
                raise ValueError(f"{name} measured status requires explicit detection")
        elif native_value is not None or detection != "not_applicable" or lod is not None or loq is not None:
            raise ValueError(f"{name} nonmeasured status requires null value/bounds and not_applicable detection")
        if detection == "observed_zero":
            if denominator_n is None or denominator_unit != item["native_unit"] or fully_ascertained is not True or lod is not None or loq is not None:
                raise ValueError(f"{name} observed_zero requires full ascertainment of a nonzero native denominator without LOD/LOQ")
        elif denominator_n is not None and (denominator_unit != item["native_unit"] or fully_ascertained is not True):
            raise ValueError(f"{name} a declared denominator requires its exact native unit and full ascertainment")
        if item["status"] != "measured" and (denominator_n is not None or denominator_unit is not None or fully_ascertained is not None):
            raise ValueError(f"{name} nonmeasured status requires null denominator and ascertainment")
        scheduled = _decimal(item["scheduled_time"], f"{name}.scheduled_time", nonnegative=True)
        actual = _decimal(item["actual_time"], f"{name}.actual_time", nonnegative=True)
        if scheduled not in requirement["schedule"]:
            raise ValueError(f"{name}.scheduled_time is outside its requirement schedule")
        if item["source_context"] != requirement["collection_mode"]:
            raise ValueError(f"{name}.source_context must exactly match its requirement collection mode")
        artifact_kind = item["technical_artifact_kind"]
        if artifact_kind not in ARTIFACT_KINDS:
            raise ValueError(f"{name}.technical_artifact_kind is unsupported")
        artifact_count = _integer(item["technical_artifact_count"], f"{name}.technical_artifact_count")
        if (artifact_kind == "none") != (artifact_count == 0):
            raise ValueError(f"{name} technical artifact kind/count are inconsistent")
        record = {
            "observation_id": item["observation_id"], "domain": item["domain"], "requirement_id": item["requirement_id"],
            "assay_id": item["assay_id"], "subject_id": item["subject_id"], "subject_kind": kind, **_scope_values(item, name),
            "scheduled_time": scheduled, "actual_time": actual, "status": item["status"],
            "status_reason": _nullable_text(item["status_reason"], f"{name}.status_reason"), "detection_status": detection,
            "provenance": _provenance(item["provenance"], f"{name}.provenance"), **_direct_flags(item, name),
            "native_value": native_value, "native_unit": _text(item["native_unit"], f"{name}.native_unit", maximum=100),
            "lod": lod, "loq": loq, "denominator_n": denominator_n, "denominator_unit": denominator_unit,
            "fully_ascertained": fully_ascertained, "source_context": item["source_context"],
            "technical_artifact_kind": artifact_kind, "technical_artifact_count": artifact_count,
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        }
        if record["native_unit"] != requirement["native_unit"]:
            raise ValueError(f"{name}.native_unit must exactly match its requirement; no conversion is performed")
        per_subject[item["subject_id"]] = per_subject.get(item["subject_id"], 0) + 1
        if per_subject[item["subject_id"]] > MAX_OBSERVATIONS_PER_SUBJECT:
            raise ValueError(f"observations for subject {item['subject_id']} exceed {MAX_OBSERVATIONS_PER_SUBJECT}")
        records.append(record)
    return sorted(records, key=lambda item: item["observation_id"])


def _validate_ledger(value: Any, arms: Sequence[Mapping[str, Any]], requirements: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    raw = _mapping(value, "evidence_ledger")
    _keys(raw, required=set(DOMAIN_LEDGER_KEYS.values()), name="evidence_ledger")
    arm_map = {item["arm_id"]: item for item in arms}
    requirement_map = {item["requirement_id"]: item for item in requirements}
    result = {}
    for domain, key in DOMAIN_LEDGER_KEYS.items():
        name = f"evidence_ledger.{key}"
        item = _mapping(raw[key], name)
        fields = {"status", "provenance", "treated_arm_ids", "comparator_arm_ids", "required_requirement_ids", "requirements_prespecified", "limitations"}
        _keys(item, required=fields, name=name)
        treated = _ids(item["treated_arm_ids"], f"{name}.treated_arm_ids", maximum=MAX_ARMS)
        comparators = _ids(item["comparator_arm_ids"], f"{name}.comparator_arm_ids", maximum=MAX_ARMS)
        if any(arm_id not in arm_map or arm_map[arm_id]["role"] != "treated" for arm_id in treated):
            raise ValueError(f"{name} has an invalid treated arm")
        if any(arm_id not in arm_map or arm_map[arm_id]["role"] != "comparator" for arm_id in comparators):
            raise ValueError(f"{name} has an invalid comparator arm")
        required = _ids(item["required_requirement_ids"], f"{name}.required_requirement_ids", maximum=MAX_REQUIREMENTS)
        if any(requirement_id not in requirement_map or requirement_map[requirement_id]["domain"] != domain for requirement_id in required):
            raise ValueError(f"{name} requirements must remain within their own domain")
        if item["status"] not in ("not_assessed", "insufficient", "sufficient_for_research_evidence"):
            raise ValueError(f"{name}.status is unsupported")
        result[key] = {
            "status": item["status"], "provenance": _provenance(item["provenance"], f"{name}.provenance"),
            "treated_arm_ids": treated, "comparator_arm_ids": comparators, "required_requirement_ids": required,
            "requirements_prespecified": _boolean(item["requirements_prespecified"], f"{name}.requirements_prespecified"),
            "limitations": _text(item["limitations"], f"{name}.limitations", maximum=4000),
        }
    return result


def _qc_issues(assay: Mapping[str, Any], requirement: Mapping[str, Any], qc_by_identity: Mapping[tuple[str, str], Mapping[str, Any]]) -> list[tuple[str, str]]:
    issues = []
    label = f"assay {assay['assay_id']} / requirement {requirement['requirement_id']}"
    for component in _required_qc_components(assay, requirement):
        record = qc_by_identity.get((assay["assay_id"], component))
        if record is None:
            issues.append(("missing_assay_qc", f"{label} lacks required {component} QC."))
            continue
        if record["status"] != "passed":
            issues.append(("qc_not_passed", f"{label} has {record['status']} {component} QC."))
        if record["provenance"]["record_kind"] != "measured" or not record["direct_empirical"] or not record["direct_measurement"]:
            issues.append(("nonmeasured_qc", f"{label} {component} QC is not direct measured-provenance evidence."))
    return issues


def _whole_line_resolution_issues(
    observation: Mapping[str, Any], requirement: Mapping[str, Any], kind: str, subject: Mapping[str, Any],
) -> list[tuple[str, str]]:
    if kind not in ("t0_plant", "ramet", "mosaic_sector", "progeny_line") or requirement["domain"] != D3 or requirement["resolution_scope"] != "whole_line_resolved":
        return []
    label = f"Observation {observation['observation_id']}"
    issues = []
    if subject.get("homeolog_resolution_state") != "resolved" or subject.get("haplotype_resolution_state") != "resolved":
        issues.append(("unresolved_whole_line_homeolog_haplotype", f"positive D3 observation {observation['observation_id']} has unresolved {kind} homeolog/haplotype state; {label} cannot complete a whole-line scope."))
    if subject.get("chimerism_state") == "chimeric":
        issues.append(("chimeric_whole_line_subject", f"positive D3 observation {observation['observation_id']} uses a chimeric {kind}, not a resolved whole-line completer"))
    if subject.get("mosaicism_state") not in ("non_mosaic", "resolved"):
        issues.append(("unresolved_mosaic_whole_line_subject", f"positive D3 observation {observation['observation_id']} uses unresolved/mosaic {kind} evidence"))
    if subject.get("allele_dosage_state") in (None, "mixed", "unknown", "not_assessed"):
        issues.append(("mixed_or_unknown_whole_line_dosage", f"positive D3 observation {observation['observation_id']} has mixed/unknown {kind} allele dosage"))
    return issues


def _evaluate_observation(
    observation: Mapping[str, Any], subjects: Mapping[str, tuple[str, Mapping[str, Any]]], requirement: Mapping[str, Any],
    assay: Mapping[str, Any], qc_by_identity: Mapping[tuple[str, str], Mapping[str, Any]],
) -> tuple[str, list[tuple[str, str]]]:
    label = f"Observation {observation['observation_id']}"
    kind, subject = subjects[observation["subject_id"]]
    issues = []
    for record_kind, item in (("record", observation), ("subject", subject), ("assay", assay)):
        if item["provenance"]["record_kind"] != "measured":
            issues.append(("nonmeasured_provenance", f"{label} {record_kind} provenance is {item['provenance']['record_kind']}, not measured."))
    if not observation["direct_empirical"] or not observation["direct_measurement"]:
        issues.append(("not_direct_measurement", f"{label} is inferred/proxy-only, not a direct empirical measurement."))
    if not assay["direct_empirical"] or not assay["direct_measurement"]:
        issues.append(("assay_not_direct", f"{label} assay is not direct empirical measurement."))
    issues.extend(_qc_issues(assay, requirement, qc_by_identity))
    if observation["status"] != "measured":
        issues.append(("observation_not_measured", f"{label} remains {observation['status']}: {observation['status_reason'] or 'no reason declared'}."))
    expected_kind, expected_quantitative = _expected_assay(requirement)
    if assay["kind"] != expected_kind or assay["quantitative"] is not expected_quantitative:
        issues.append(("assay_role_mismatch", f"{label} assay kind/quantitation does not match its native role."))
    if (
        assay["species_id"] != requirement["species_id"] or assay["reagent_species_id"] != requirement["species_id"]
        or not assay["matrix_appropriate"] or not assay["stage_appropriate"]
    ):
        issues.append(("species_reagent_matrix_or_stage_mismatch", f"{label} species/reagent/matrix/stage does not match exact native scope."))
    if observation["scheduled_time"] != observation["actual_time"]:
        issues.append(("actual_observation_time_mismatch", f"{label} actual time differs from the prespecified native time."))
    detection, value = observation["detection_status"], observation["native_value"]
    if detection in ("below_lod", "below_loq"):
        issues.append(("bounded_observation_not_zero_or_stability", f"{label} is {detection}; a bound is not zero, absence, or genomic/epigenomic stability."))
    if detection == "positive" and isinstance(value, Decimal):
        if observation["lod"] is not None and value < observation["lod"]:
            issues.append(("positive_below_lod", f"{label} positive value is below its exact LOD."))
        if observation["loq"] is not None and value < observation["loq"]:
            issues.append(("positive_below_loq", f"{label} positive value is below its exact LOQ."))
    if requirement["role"] in PROXY_ROLES:
        issues.append(("proxy_cannot_substitute_native_role", f"{label} is {requirement['role']}; proxy evidence cannot satisfy a native functional, genomic, epigenomic, or generational role."))
    if requirement["domain"] == D3 and requirement["resolution_scope"] != "whole_line_resolved":
        issues.append(("sector_specific_not_whole_line_completer", f"{label} is sector-specific or undeclared resolution evidence, not a whole-line resolved D3 completer."))
    if observation["status"] == "measured":
        issues.extend(_whole_line_resolution_issues(observation, requirement, kind, subject))
    disposition = subject.get("disposition", {})
    if any(disposition.get(field) is not False for field in ("early_death", "withdrawn_or_lost", "validly_excluded", "unknown_disposition", "destructive_sampling", "loss_to_followup")):
        if requirement["domain"] in (D2, D4, D5, D6, D7) or requirement["domain"] == D3 and requirement["role"] in PERSISTENCE_ROLES:
            issues.append(("terminal_or_unknown_not_longitudinal_completer", f"{label} subject has terminal, destructive, excluded, or unknown disposition and cannot become a longitudinal completer."))
    role = requirement["role"]
    if role == "donor_baseline_separability" and subject.get("uncultured_baseline_assessed") is not True:
        issues.append(("uncultured_donor_baseline_missing", f"{label} does not have a directly assessed uncultured donor baseline."))
    if role == "direct_epigenomic_measurement" and assay["kind"] != "direct_epigenomic_measurement_native_assay":
        issues.append(("wgs_nondetection_not_epigenomic_stability", f"{label} cannot substitute WGS non-detection for direct epigenomic measurement."))
    return ("eligible_direct_measured" if not issues else "not_eligible", issues)


def _validate_observation_outcome_semantics(requirements: Sequence[Mapping[str, Any]], observations: Sequence[Mapping[str, Any]], registries: Mapping[str, Any]) -> None:
    requirement_map = {item["requirement_id"]: item for item in requirements}
    subjects = _subject_index(registries, include_transitions=True)
    for observation in observations:
        if observation["status"] != "measured":
            continue
        requirement = requirement_map[observation["requirement_id"]]
        role = requirement["role"]
        kind, subject = subjects[observation["subject_id"]]
        if observation["detection_status"] == "negative":
            if kind == "cross" and role in ("pollination", "fertilization", "fruit_set", "seed_set", "self_cross_control"):
                declared_positive = {
                    "fertilized": {"pollination", "fertilization"},
                    "fruit_set": {"pollination", "fertilization", "fruit_set"},
                    "seed_set": {"pollination", "fertilization", "fruit_set", "seed_set", "self_cross_control"},
                    "no_pollination": set(), "no_fertilization": {"pollination"},
                    "no_fruit": {"pollination", "fertilization"},
                    "no_seed": {"pollination", "fertilization", "fruit_set"},
                    "unknown": set(), "not_assessed": set(),
                }[subject["outcome_status"]]
                if role in declared_positive:
                    raise ValueError(f"negative {role} observation {observation['observation_id']} contradicts cross outcome {subject['outcome_status']}")
            if kind == "seed_lot" and role in ("seed_viability", "germination"):
                declared_viable = subject["outcome_status"] in ("viable", "non_germinating", "germinated")
                declared_germinated = subject["outcome_status"] == "germinated"
                if role == "seed_viability" and declared_viable or role == "germination" and declared_germinated:
                    raise ValueError(f"negative {role} observation {observation['observation_id']} contradicts seed-lot outcome {subject['outcome_status']}")
            if role == "allele_transmission" and subject.get("allele_state") == "present":
                raise ValueError(f"negative allele-transmission observation {observation['observation_id']} contradicts declared present allele")
            continue
        if observation["detection_status"] != "positive":
            continue
        resolution_issues = _whole_line_resolution_issues(observation, requirement, kind, subject)
        if resolution_issues:
            raise ValueError(resolution_issues[0][1])
        if role in PATHWAY_ROLES.values() and subject["outcome_status"] != "regenerated":
            raise ValueError(f"positive regeneration observation {observation['observation_id']} contradicts event outcome {subject['outcome_status']}")
        expected_flags = {
            "rooting": "rooted", "viable_plantlets": "viable_plantlet", "acclimatization_transfer": "acclimatized",
            "established_survival": "established", "physiological_establishment": "established",
            "descendant_establishment": "established", "descendant_fertility": "fertile", "descendant_own_reproduction": "own_reproduction_assessed",
        }
        flag = expected_flags.get(role)
        if flag is not None and kind != "transition" and subject.get(flag) is not True:
            raise ValueError(f"positive {role} observation {observation['observation_id']} contradicts native {flag} state")
        if role == "t0_survival" and subject["outcome_status"] in ("dead", "destructive_sampling", "unknown", "not_assessed"):
            raise ValueError(f"positive T0 survival observation contradicts outcome {subject['outcome_status']}")
        if role == "germination" and subject["outcome_status"] in ("non_germinating", "unknown", "not_assessed"):
            raise ValueError(f"positive germination observation contradicts outcome {subject['outcome_status']}")
        if role == "seed_viability" and subject["outcome_status"] in ("nonviable", "unknown", "not_assessed"):
            raise ValueError(f"positive seed-viability observation contradicts outcome {subject['outcome_status']}")
        if role == "cycle_survival" and subject["outcome_status"] in ("dead", "destructive_sampling", "unknown", "not_assessed"):
            raise ValueError(f"positive cycle-survival observation contradicts outcome {subject['outcome_status']}")
        if role == "mosaicism" and subject.get("mosaicism_state") != "mosaic":
            raise ValueError(f"positive mosaicism observation contradicts declared state {subject.get('mosaicism_state')}")
        if role == "chimerism" and subject.get("chimerism_state") != "chimeric":
            raise ValueError(f"positive chimerism observation contradicts declared state {subject.get('chimerism_state')}")
        if role == "mosaic_resolution" and (subject.get("mosaic_resolution_state") != "resolved" or subject.get("mosaic_resolved") is not True):
            raise ValueError("positive mosaic-resolution observation contradicts unresolved/unknown sector state")
        if role in ("allele_transmission", "zygosity", "segregation") and (
            subject.get("homeolog_resolution_state") != "resolved" or subject.get("haplotype_resolution_state") != "resolved"
            or subject.get("allele_dosage_state") in (None, "mixed", "unknown", "not_assessed")
            or subject.get("allele_state") in (None, "mixed", "unresolved", "not_assessed")
            or subject.get("zygosity_state") in (None, "mixed", "unresolved", "not_assessed")
        ):
            raise ValueError(f"positive {role} observation has unresolved homeolog/haplotype or mixed/unknown allele-dosage state")
        if role == "allele_transmission" and subject.get("allele_state") != "present":
            raise ValueError(f"positive allele-transmission observation {observation['observation_id']} contradicts declared {subject.get('allele_state')} allele")
        if kind == "cross" and role in ("pollination", "fertilization", "fruit_set", "seed_set", "self_cross_control"):
            allowed = {
                "fertilized": {"pollination", "fertilization"},
                "fruit_set": {"pollination", "fertilization", "fruit_set"},
                "seed_set": {"pollination", "fertilization", "fruit_set", "seed_set", "self_cross_control"},
                "no_pollination": set(), "no_fertilization": {"pollination"},
                "no_fruit": {"pollination", "fertilization"}, "no_seed": {"pollination", "fertilization", "fruit_set"},
                "unknown": set(), "not_assessed": set(),
            }[subject["outcome_status"]]
            if role not in allowed:
                raise ValueError(f"positive {role} observation {observation['observation_id']} contradicts cross outcome {subject['outcome_status']}")
        if kind == "seed_lot" and role in ("seed_viability", "germination"):
            viable = subject["outcome_status"] in ("viable", "germinated")
            germinated = subject["outcome_status"] == "germinated"
            if role == "seed_viability" and not viable or role == "germination" and not germinated:
                raise ValueError(f"positive {role} observation {observation['observation_id']} contradicts seed-lot outcome {subject['outcome_status']}")
        if kind in ("t0_plant", "progeny_line") and role in ("flowering", "reproductive_organs", "male_gametes", "female_gametes", "descendant_fertility", "descendant_own_reproduction"):
            if subject["outcome_status"] in ("dead", "infertile", "non_germinating", "unknown", "not_assessed"):
                raise ValueError(f"positive {role} observation {observation['observation_id']} contradicts reproductive outcome {subject['outcome_status']}")


def _validate_fertile_tester_evidence(requirements: Sequence[Mapping[str, Any]], observations: Sequence[Mapping[str, Any]], registries: Mapping[str, Any]) -> None:
    """Bind each fertile-tester parent to a fertile control and positive self-fertility."""
    requirement_map = {item["requirement_id"]: item for item in requirements}
    subjects = _subject_index(registries)
    arm_map = {item["arm_id"]: item for item in registries["arms"]}
    positive = {
        (item["subject_id"], requirement_map[item["requirement_id"]]["role"])
        for item in observations
        if item["status"] == "measured" and item["detection_status"] == "positive"
        and item["direct_empirical"] and item["direct_measurement"] and item["provenance"]["record_kind"] == "measured"
    }
    functional_stages = {"pollination", "fertilization", "fruit_set", "seed_set", "self_cross_control"}
    fertile_self_parents = set()
    reproductive_scopes = {_scope_key(item) for item in requirements if item["domain"] == D5}
    if not reproductive_scopes:
        return
    for cross in registries["crosses"]:
        if cross["cross_kind"] == "self" and cross["outcome_status"] == "seed_set" and all((cross["cross_id"], role) in positive for role in functional_stages):
            fertile_self_parents.add(cross["male_parent_id"])
    for cross in registries["crosses"]:
        if cross["cross_kind"] != "fertile_tester" or _scope_key(cross) not in reproductive_scopes:
            continue
        parents = (cross["male_parent_id"], cross["female_parent_id"])
        testers = [
            parent for parent in parents
            if arm_map.get(subjects[parent][1]["arm_id"], {}).get("control_kind") == "fertile_tester"
        ]
        if not testers:
            raise ValueError(f"cross {cross['cross_id']} lacks a declared fertile reference/control parent")
        for tester in testers:
            gamete_role = "male_gametes" if tester == cross["male_parent_id"] else "female_gametes"
            required_positive = {"flowering", "reproductive_organs", gamete_role}
            if any((tester, role) not in positive for role in required_positive) or tester not in fertile_self_parents:
                raise ValueError(f"cross {cross['cross_id']} tester {tester} lacks direct positive functional-fertility evidence, including a successful self cross")


def _subject_ids_for_requirement(requirement: Mapping[str, Any], registries: Mapping[str, Any]) -> list[str]:
    kind, role = requirement["subject_kind"], requirement["role"]
    if kind == "transition":
        return sorted(item["transition_id"] for item in registries["transitions"] if _scope_key(item) == _scope_key(requirement) and item["accounting_role"] == role)
    registry_name = REGISTRY_BY_KIND[kind]
    id_field = ID_FIELD_BY_KIND[kind]
    result = []
    for item in registries[registry_name]:
        if _scope_key(item) != _scope_key(requirement):
            continue
        if role in PATHWAY_ROLES.values() and item["pathway"] != requirement["stage"]:
            continue
        if role == "independent_edited_regeneration_events" and not (item["edited"] and item["independently_founded"]):
            continue
        if role in REPRODUCTIVE_CONTROL_ROLES:
            expected_cross = {
                "self_cross_control": "self", "reciprocal_cross_control": "reciprocal_cross", "fertile_tester_cross_control": "fertile_tester",
            }[role]
            if item["cross_kind"] != expected_cross:
                continue
            if role == "self_cross_control" and (item["male_parent_id"] != item["female_parent_id"] or item["fertile_tester_used"]):
                continue
            if role == "reciprocal_cross_control" and (item["reciprocal_cross_id"] is None or item["male_parent_id"] == item["female_parent_id"]):
                continue
            if role == "fertile_tester_cross_control" and (not item["fertile_tester_used"] or item["male_parent_id"] == item["female_parent_id"]):
                continue
        result.append(item[id_field])
    return sorted(result)


def _disposition_counts(subject_ids: Sequence[str], subjects: Mapping[str, tuple[str, Mapping[str, Any]]]) -> dict[str, Any]:
    ids = sorted(set(subject_ids))
    result = {"native_subject_ids": ids, "native_subject_n": len(ids)}
    fields = ("early_death", "withdrawn_or_lost", "validly_excluded", "unknown_disposition", "destructive_sampling", "loss_to_followup")
    for field in fields:
        selected = sorted(subject_id for subject_id in ids if subjects[subject_id][1].get("disposition", {}).get(field) is True)
        result[f"{field}_subject_ids"] = selected
        result[f"{field}_n"] = len(selected)
    return result


def _transition_accounting(transitions: Sequence[Mapping[str, Any]], issues: _Issues | None = None) -> list[dict[str, Any]]:
    rows = []
    for transition in transitions:
        allocated = transition["allocated_subject_ids"]
        conserved = set().union(*(set(transition[field]) for field in TRANSITION_CATEGORY_FIELDS)) == set(allocated) if allocated else not any(transition[field] for field in TRANSITION_CATEGORY_FIELDS)
        if issues is not None:
            if not allocated:
                issues.add("empty_allocation_denominator", f"transition {transition['transition_id']} has a 0/0 undefined denominator, not 0%.")
            if not conserved:
                issues.add("transition_not_conserved", f"transition {transition['transition_id']} is not conserved on its declared allocated-unit basis.")
            if transition["unknown_subject_ids"]:
                issues.add("unknown_loss_not_absence", f"transition {transition['transition_id']} has unknown dispositions; unknown is not zero loss.")
            if transition["provenance"]["record_kind"] != "measured":
                issues.add("nonmeasured_transition_provenance", f"transition {transition['transition_id']} is not measured-provenance evidence.")
        reason_counts = {}
        for row in transition["loss_reasons"]:
            reason_counts[row["reason"]] = reason_counts.get(row["reason"], 0) + 1
        counts = {"allocated_n": len(allocated)}
        for field in TRANSITION_CATEGORY_FIELDS:
            counts[field.removesuffix("_subject_ids") + "_n"] = len(transition[field])
        rows.append({
            "transition_id": transition["transition_id"], "accounting_role": transition["accounting_role"],
            **{field: transition[field] for field in SCOPE_FIELDS}, "from_stage": transition["from_stage"], "to_stage": transition["to_stage"],
            "allocated_native_unit": transition["allocated_native_unit"], "advanced_native_unit": transition["advanced_native_unit"],
            "allocated_subject_ids": list(allocated), **{field: list(transition[field]) for field in TRANSITION_CATEGORY_FIELDS},
            "advanced_child_ids": list(transition["advanced_child_ids"]), "advanced_child_n": len(transition["advanced_child_ids"]),
            **counts, "loss_reason_counts": dict(sorted(reason_counts.items())), "conservation_valid": conserved,
            "advanced_over_allocated": None, "resolved_loss_over_allocated": None,
            "rate_status": "undefined_zero_denominator" if not allocated else "not_computed_native_counts_only",
            "observed_zero_resolved_loss": bool(allocated) and conserved and not transition["unknown_subject_ids"] and not transition["resolved_loss_subject_ids"],
            "unit_conversion_performed": False, "unknown_is_not_zero": True,
        })
    return rows


def _mandatory_roles(domain: str, arm: Mapping[str, Any], registries: Mapping[str, Any]) -> set[str]:
    if arm["role"] == "treated":
        roles = set(REQUIRED_ROLES[domain])
    elif arm["control_kind"] == "uncultured_donor_baseline":
        roles = {
            D3: {"donor_baseline_separability"}, D4: set(D4_ROLES),
            D5: {"flowering", "reproductive_organs", "male_gametes", "female_gametes"},
        }.get(domain, set())
    elif arm["control_kind"] == "null_segregant":
        roles = {
            D3: {"intended_edit", "bystander_edit", "indels", "off_target_edit", "mosaicism", "chimerism"},
            D7: {"allele_transmission", "zygosity", "segregation", "mosaic_resolution"},
        }.get(domain, set())
    else:
        roles = set(REQUIRED_ROLES[domain])
        roles.discard("independent_edited_regeneration_events")
    if not registries["intervention"]["vector_used"]:
        roles.difference_update(("ongoing_vector_integration", "ongoing_vector_expression"))
    if domain == D1:
        arm_id = arm["arm_id"]
        pathways = {item["pathway"] for item in registries["regeneration_events"] if item["arm_id"] == arm_id}
        roles.update(PATHWAY_ROLES[pathway] for pathway in pathways)
        if any(item["arm_id"] == arm_id for item in registries["cultures"]):
            roles.add("callus_accounting")
        else:
            roles.discard("callus_accounting")
        if any(item["arm_id"] == arm_id for item in registries["vessel_runs"]):
            roles.add("vessel_run_accounting")
        else:
            roles.discard("vessel_run_accounting")
    return roles


def _empty_summary() -> dict[str, Any]:
    return {
        "cohort_accounting": [], "requirement_time_accounting": [], "common_completer_map": [],
        "stage_transition_accounting": [], "positive_detection_observation_ids": [], "negative_detection_observation_ids": [],
        "bound_only_observation_ids": [], "unknown_missing_conflicting_observation_ids": [],
        "final_common_completer_component_ids": [], "required_combinations": 0,
        "gap_count": 0, "gaps": [], "gaps_truncated": False,
        "independent_connected_component_floor": 2, "completeness_floor_is_not_power": True,
    }


def _base_issues(entry: Mapping[str, Any], domain: str, root_kind: str, issues: _Issues) -> None:
    kind = root_kind if root_kind != "measured" else entry["provenance"]["record_kind"]
    if kind != "measured":
        issues.add("nonmeasured_domain_provenance", f"{domain} has {kind} dataset/domain provenance, not measured provenance.")
    if entry["status"] == "not_assessed":
        issues.add("not_assessed", f"{domain} is not_assessed; missing evidence remains unknown.")
    elif entry["status"] == "insufficient":
        issues.add("declared_insufficient", f"{domain} is declared insufficient; attempted weak evidence is not complete.")
    if not entry["requirements_prespecified"]:
        issues.add("not_prespecified", f"{domain} requirements/schedules are not prespecified.")


def _gate_status(entry: Mapping[str, Any], root_kind: str, issues: _Issues) -> str:
    if entry["status"] == "not_assessed":
        return "not_assessed"
    if entry["status"] == "insufficient":
        return "insufficient"
    kind = root_kind if root_kind != "measured" else entry["provenance"]["record_kind"]
    if kind == "synthetic":
        return "synthetic_only"
    if kind in ("derived", "model", "qc_only"):
        return "inferred_only"
    return "measured_complete_for_research_evidence" if not issues.reasons else "insufficient"


def _applicable_control_kinds(domain: str, intervention: Mapping[str, Any]) -> set[str]:
    controls = {"tissue_culture_only_regeneration", "mock"} if domain in (D1, D2, D3, D4, D5, D6, D7) else set()
    if domain in (D3, D4):
        controls.add("uncultured_donor_baseline")
    if domain in (D5, D7):
        controls.update(("fertile_tester", "reciprocal_cross"))
    if domain == D6:
        controls.add("conventional_clonal_reference")
    if intervention["delivery_used"]:
        controls.update(("delivery", "route"))
    if intervention["vector_used"]:
        controls.add("vector")
    if intervention["editor_used"]:
        controls.add("editor_null")
    if intervention["guide_used"]:
        controls.add("non_targeting_guide")
    return controls


def _domain_requirement_issues(
    document: Mapping[str, Any], domain: str, entry: Mapping[str, Any], required: Sequence[Mapping[str, Any]],
    scope_product: set[tuple[Any, ...]], issues: _Issues,
) -> None:
    code = next(code for code, value in DOMAIN_CODES.items() if value == domain)
    applicability = document["research_scope"]["domain_applicability"][code]
    declared = [item for item in document["requirements"] if item["domain"] == domain]
    if {item["requirement_id"] for item in required} != {item["requirement_id"] for item in declared}:
        issues.add("unselected_declared_requirement", f"{domain} must select every declared requirement without erasing native scope.")
    if not required:
        issues.add("missing_required_requirements", f"{domain} declares no native requirements.")
    if {tuple(item[field] for field in SCOPE_FIELDS) for item in required} != scope_product:
        issues.add("applicability_scope_mismatch", f"{domain} requirement scopes do not exactly match its structured native applicability.")
    selected_arms = set(entry["treated_arm_ids"] + entry["comparator_arm_ids"])
    if selected_arms != set(applicability["arm_ids"]):
        issues.add("applicability_arm_mismatch", f"{domain} selected arms differ from its exact per-domain scope.")
    arm_map = {item["arm_id"]: item for item in document["arms"]}
    treated = {arm_id for arm_id, arm in arm_map.items() if arm["role"] == "treated"}
    if not treated or not treated.issubset(applicability["arm_ids"]) or set(entry["treated_arm_ids"]) != treated:
        issues.add("treated_arm_scope_missing", f"{domain} must include every treated arm independently; comparator-only evidence cannot complete treated scope.")
    comparators = {arm_id for arm_id in applicability["arm_ids"] if arm_id in arm_map and arm_map[arm_id]["role"] == "comparator"}
    if set(entry["comparator_arm_ids"]) != comparators:
        issues.add("comparator_arm_scope_mismatch", f"{domain} comparator selection differs from its exact native applicability.")
    if "null_segregant" in applicability["required_control_kinds"]:
        issues.add("null_segregant_supplemental_only", f"{domain} cannot use null segregants as a required baseline/control substitute; they are supplemental only.")
    selected_controls = {arm_map[arm_id]["control_kind"] for arm_id in comparators}
    expected_controls = _applicable_control_kinds(domain, document["intervention"])
    missing_controls = expected_controls - selected_controls
    if set(applicability["required_control_kinds"]) != expected_controls or missing_controls:
        issues.add("per_scope_control_role_missing", f"{domain} required controls {sorted(expected_controls)} differ from declarations or matched comparators {sorted(missing_controls)}; no cross-scope substitution is allowed.")
    for arm_id in applicability["arm_ids"]:
        arm = arm_map.get(arm_id)
        declared_roles = set(applicability["required_roles_by_arm"].get(arm_id, []))
        if arm is None:
            issues.add("undeclared_scope_arm", f"{domain} applicability references undeclared arm {arm_id}.")
            mandatory = set(REQUIRED_ROLES[domain])
        else:
            mandatory = _mandatory_roles(domain, arm, document)
        if not mandatory.issubset(declared_roles):
            issues.add("native_arm_role_missing", f"{domain} arm {arm_id} lacks mandatory roles {sorted(mandatory - declared_roles)}; per-arm control and treated requirements are not a domain-global union.")
        for scope in sorted(scope for scope in scope_product if scope[0] == arm_id):
            actual_roles = {item["role"] for item in required if tuple(item[field] for field in SCOPE_FIELDS) == scope}
            expected_roles = declared_roles
            if domain == D5 and scope[5] == 0 and scope[8] == "sexual":
                expected_roles = declared_roles - {"seed_viability", "germination"}
            if domain == D5 and scope[8] == "apomictic":
                expected_roles = expected_roles - {"pollination", "fertilization", *REPRODUCTIVE_CONTROL_ROLES}
                if scope[7] == 0:
                    expected_roles = expected_roles - {"fruit_set", "seed_set", "seed_viability", "germination"}
            if actual_roles != expected_roles:
                issues.add("native_scope_role_missing", f"{domain} arm/scope {scope} roles differ from its declared per-arm requirements; no comparator or proxy substitution is allowed.")
    for item in required:
        if not item["prespecified"]:
            issues.add("not_prespecified", f"{domain} requirement {item['requirement_id']} is not prespecified.")
        if not item["schedule"]:
            issues.add("empty_requirement_schedule", f"{domain} requirement {item['requirement_id']} has an empty schedule.")
        if item["role"] in PROXY_ROLES:
            issues.add("proxy_scope_not_completion", f"{domain} requirement {item['requirement_id']} is proxy-only and cannot establish native completeness.")
        if domain == D3 and item["resolution_scope"] != "whole_line_resolved":
            issues.add("whole_line_resolution_scope_missing", f"D3 requirement {item['requirement_id']} is {item['resolution_scope']}; sector-specific evidence cannot satisfy a whole-line resolved role or common completer.")
        if item["role"] in PERSISTENCE_ROLES and len(item["schedule"]) < 2:
            code = "ongoing_editor_expression_longitudinal_missing" if item["role"] == "ongoing_editor_expression" else "ongoing_vector_persistence_longitudinal_missing"
            issues.add(code, f"{domain} requirement {item['requirement_id']} requires repeated direct persistence measurements for {item['role']}.")
        if item["domain"] == D4:
            if len(item["schedule"]) < 2:
                issues.add("longitudinal_t0_schedule_required", f"D4 requirement {item['requirement_id']} requires longitudinal whole-plant observations, not one visible timepoint.")
            if item["role"] in ("established_survival", "physiological_establishment") and item["schedule"][-1] != document["research_scope"]["establishment_horizon"]:
                issues.add("declared_establishment_horizon_missing", f"D4 requirement {item['requirement_id']} does not end at the declared establishment horizon.")
        if item["domain"] == D7 and item["role"] in ("descendant_phenotype", "descendant_fertility") and len(item["schedule"]) < 2:
            issues.add("longitudinal_descendant_schedule_required", f"D7 requirement {item['requirement_id']} needs longitudinal native observations.")
    if domain == D6:
        cycles = {scope["clonal_cycle_index"] for scope in applicability["scopes"]}
        if not {1, 2}.issubset(cycles):
            issues.add("one_cycle_not_multicycle_stability", "D6 requires at least two exact post-founding propagation cycles; one cycle is not multi-cycle stability.")
    if domain == D7:
        generations = {scope["sexual_generation_index"] for scope in applicability["scopes"]}
        if any(scope["clonal_cycle_index"] != 0 for scope in applicability["scopes"]):
            issues.add("vegetative_cycle_not_sexual_generation", "D7 sexual-generation scopes cannot substitute clonal cycles.")
        if any(scope["reproductive_mode"] != "sexual" or scope["apomictic_cycle_index"] != 0 for scope in applicability["scopes"]):
            issues.add("apomictic_cycle_not_sexual_generation", "D7 sexual transmission cannot be completed by apomictic seed cycles.")
        if not document["research_scope"]["multigenerational_scope"] or not {1, 2}.issubset(generations):
            issues.add("t1_transmission_not_multigenerational", "D7 requires independently nested T1 and T2+ scopes with descendants' own reproduction; T1 detection/transmission alone is insufficient.")
        for scope in applicability["scopes"]:
            if scope["sexual_generation_index"] >= 2:
                roles = set(applicability["required_roles_by_arm"].get(next(iter(treated), ""), []))
                if "descendant_own_reproduction" not in roles:
                    issues.add("descendant_own_t2_reproduction_missing", "D7 T2+ scope lacks descendants' own reproductive outcome requirements.")


def _batch_confounding_issues(
    usage: Mapping[tuple[Any, ...], dict[str, set[str]]], domain: str, issues: _Issues,
) -> None:
    for (role, scope_without_arm, batch_kind), by_arm in usage.items():
        if len(by_arm) < 2:
            continue
        all_counts = {batch_id: sum(batch_id in ids for ids in by_arm.values()) for batch_id in set().union(*by_arm.values())}
        for arm_id, ids in by_arm.items():
            if len(ids) == 1:
                batch_id = next(iter(ids))
                if all_counts[batch_id] == 1:
                    issues.add(
                        "arm_process_or_assay_batch_confounding",
                        f"{domain} role {role} arm {arm_id} scope {scope_without_arm} is perfectly confounded with unique {batch_kind} batch {batch_id}; batch and arm effects are inseparable.",
                    )


def _component_for(subject_id: str, subjects: Mapping[str, tuple[str, Mapping[str, Any]]], components: Mapping[str, str]) -> str:
    if subject_id in components:
        return components[subject_id]
    item = subjects[subject_id][1]
    if item["allocated_subject_ids"]:
        return components[item["allocated_subject_ids"][0]]
    return f"assignment:{item['assignment_cluster_id']}"


def _domain_gate(
    domain: str, root_kind: str, document: Mapping[str, Any], registries: Mapping[str, Any], ledger: Mapping[str, Any],
    observation_eligibility: Mapping[str, tuple[str, list[tuple[str, str]]]], components: Mapping[str, str], budget: _WorkBudget,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    key = DOMAIN_LEDGER_KEYS[domain]
    entry = ledger[key]
    code = next(code for code, value in DOMAIN_CODES.items() if value == domain)
    applicability = document["research_scope"]["domain_applicability"][code]
    if not applicability["applicable"]:
        populated = any(item["domain"] == domain for item in registries["requirements"]) or any(item["domain"] == domain for item in registries["observations"])
        conflict = "Populated requirements/observations conflict with applicable=False; N/A cannot erase native evidence or scopes."
        gate = {
            "domain": domain, "applicable": False, "evidence_status": "insufficient" if populated else "not_applicable",
            "gate_passed_for_research_evidence": False,
            "blocking_codes": ["populated_domain_marked_not_applicable"] if populated else [],
            "blocking_reasons": [conflict] if populated else [],
            "applicability": applicability, "limitations": entry["limitations"],
        }
        if populated:
            budget.charge_blocking(1)
        return gate, _empty_summary(), {"required_combinations": 0, "candidate_scopes": 0, "blocking_reasons": len(gate["blocking_reasons"])}
    cardinality = math.prod(len(applicability[field]) for field in ("arm_ids", "species_ids", "genotype_ids", "environment_ids", "protocol_ids")) * len(applicability["scopes"])
    budget.charge_candidates(domain, cardinality)
    scope_product = _scope_product(applicability)
    ordered_scopes = sorted(scope_product)
    issues, gaps = _Issues(budget), _Gaps()
    _base_issues(entry, domain, root_kind, issues)
    for link in registries["lineage_links"]:
        if link["provenance"]["record_kind"] != "measured":
            issues.add("nonmeasured_lineage_provenance", f"{domain} lineage link {link['link_id']} is not measured provenance.")
    for cluster in registries["assignment_clusters"]:
        if cluster["provenance"]["record_kind"] != "measured":
            issues.add("nonmeasured_assignment_provenance", f"{domain} assignment cluster {cluster['cluster_id']} is not measured provenance.")
    for batch in registries["process_batches"]:
        if batch["provenance"]["record_kind"] != "measured":
            issues.add("nonmeasured_batch_provenance", f"{domain} process batch {batch['batch_id']} is not measured provenance.")
    requirement_map = {item["requirement_id"]: item for item in registries["requirements"]}
    assay_map = {item["assay_id"]: item for item in registries["assays"]}
    required = [requirement_map[item] for item in entry["required_requirement_ids"]]
    _domain_requirement_issues(document, domain, entry, required, scope_product, issues)
    subjects = _subject_index(registries, include_transitions=True)
    expected_by_requirement = {}
    for item in required:
        expected = _subject_ids_for_requirement(item, registries)
        expected_by_requirement[item["requirement_id"]] = expected
        budget.charge_candidates(domain, max(1, len(expected) * len(item["schedule"])))
    observations_by_key = {}
    for observation in document["observations"]:
        if observation["domain"] == domain:
            observations_by_key.setdefault((observation["requirement_id"], observation["subject_id"], observation["scheduled_time"]), []).append(observation)
    requirement_rows, common_map, cohort_rows = [], [], []
    required_combinations = 0
    eligible_by_requirement = {}
    batch_usage = {}
    covered_subjects = {subject_id for transition in registries["transitions"] for subject_id in transition["allocated_subject_ids"] + transition["advanced_child_ids"]}
    for item in required:
        requirement_id = item["requirement_id"]
        expected = expected_by_requirement[requirement_id]
        if not expected:
            issues.add("missing_native_subjects", f"{domain} requirement {requirement_id} has no native typed subjects in its exact scope.")
        combination_count = len(expected) * len(item["schedule"])
        required_combinations += combination_count
        budget.charge_required(domain, combination_count)
        eligible_components = set()
        expected_components = {_component_for(subject_id, subjects, components) for subject_id in expected}
        scope_without_arm = tuple(item[field] for field in SCOPE_FIELDS[1:])
        for subject_id in expected:
            kind, subject = subjects[subject_id]
            for field, batch_kind in (
                ("culture_batch_id", "culture"), ("media_batch_id", "media"), ("hormone_batch_id", "hormone"),
                ("vessel_batch_id", "vessel"), ("delivery_batch_id", "delivery"),
            ):
                if field in subject and subject[field] is not None:
                    batch_usage.setdefault((item["role"], scope_without_arm, batch_kind), {}).setdefault(item["arm_id"], set()).add(subject[field])
            if domain == D1 and (
                kind == "culture" and any(subject[field] is None for field in ("culture_batch_id", "media_batch_id", "hormone_batch_id"))
                or kind == "vessel_run" and subject["vessel_batch_id"] is None
                or kind == "regeneration_event" and subject["edited"] and subject["delivery_batch_id"] is None
            ):
                issues.add("missing_process_batch_identity", f"{domain} subject {subject_id} lacks required culture/media/hormone/vessel/delivery batch dimensions; confounding remains unknown.")
            subject_ok = True
            for occurrence_time in item["schedule"]:
                matches = observations_by_key.get((requirement_id, subject_id, occurrence_time), [])
                present, absent, bounds, unknown, eligible_at_time = set(), set(), set(), set(), set()
                if len(matches) != 1:
                    subject_ok = False
                    unknown.add(subject_id)
                    issue_code = "missing_required_observation" if not matches else "duplicate_conflicting_or_technical_repeat"
                    issues.add(issue_code, f"{domain} requirement {requirement_id} subject {subject_id} has {len(matches)} observations at exact native time {occurrence_time}; technical artifacts never increase independent n.")
                    gaps.add({"requirement_id": requirement_id, "subject_id": subject_id, "time": occurrence_time, "code": issue_code})
                else:
                    observation = matches[0]
                    _, record_issues = observation_eligibility[observation["observation_id"]]
                    issues.extend(record_issues)
                    if record_issues:
                        subject_ok = False
                    for batch_kind, field in (("library", "library_batch_id"), ("sequencing", "sequencing_batch_id")):
                        batch_id = assay_map[observation["assay_id"]][field]
                        if batch_id is not None:
                            batch_usage.setdefault((item["role"], scope_without_arm, batch_kind), {}).setdefault(item["arm_id"], set()).add(batch_id)
                    if observation["status"] != "measured":
                        unknown.add(subject_id)
                    elif observation["detection_status"] == "positive":
                        present.add(subject_id)
                    elif observation["detection_status"] in ("negative", "observed_zero"):
                        absent.add(subject_id)
                    elif observation["detection_status"] in ("below_lod", "below_loq"):
                        bounds.add(subject_id)
                    if not record_issues:
                        eligible_at_time.add(subject_id)
                component_id = _component_for(subject_id, subjects, components)
                requirement_rows.append({
                    "requirement_id": requirement_id, "role": item["role"], "subject_kind": item["subject_kind"],
                    **{field: item[field] for field in SCOPE_FIELDS}, "time": occurrence_time,
                    "independent_component_id": component_id, "subject_id": subject_id,
                    **_disposition_counts([subject_id], subjects), "independent_component_n": 1,
                    "minimum_required_independent_components": 2,
                    "measured_present_subject_ids": sorted(present), "measured_present_n": len(present),
                    "measured_absent_subject_ids": sorted(absent), "measured_absent_n": len(absent),
                    "below_lod_loq_subject_ids": sorted(bounds), "below_lod_loq_n": len(bounds),
                    "unknown_missing_conflicting_subject_ids": sorted(unknown), "unknown_missing_conflicting_n": len(unknown),
                    "measured_provenance_eligible_subject_ids": sorted(eligible_at_time), "measured_provenance_eligible_n": len(eligible_at_time),
                    "independent_component_floor_is_not_power": True,
                })
            if kind != "transition" and subject_id not in covered_subjects:
                subject_ok = False
                issues.add("post_allocation_subject_omitted", f"{domain} native subject {subject_id} is omitted from transition allocation; losses, destructive samples, off-types, and null segregants cannot be erased.")
            if subject_ok:
                eligible_components.add(_component_for(subject_id, subjects, components))
        eligible_by_requirement[requirement_id] = eligible_components
        if len(eligible_components) < 2 or eligible_components != expected_components:
            issues.add("insufficient_independent_connected_components", f"{domain} requirement {requirement_id} has {len(eligible_components)} complete independent components out of {len(expected_components)}; two per exact arm/scope are a completeness floor, not power.")
    _batch_confounding_issues(batch_usage, domain, issues)
    common_by_scope = {}
    for scope in ordered_scopes:
        scoped_requirements = [item for item in required if tuple(item[field] for field in SCOPE_FIELDS) == scope and item["role"] not in PROXY_ROLES]
        if scoped_requirements:
            common_by_scope[scope] = set.intersection(*(eligible_by_requirement[item["requirement_id"]] for item in scoped_requirements))
        else:
            common_by_scope[scope] = set()
        if len(common_by_scope[scope]) < 2:
            issues.add("scope_common_completer_floor", f"{domain} scope {scope} has {len(common_by_scope[scope])} common independent completer components; shared donor/culture/founding/seed-family processes cannot inflate n.")
        scoped_ids = sorted({subject_id for requirement_id in expected_by_requirement for subject_id in expected_by_requirement[requirement_id] if subject_id in subjects and _scope_key(subjects[subject_id][1]) == scope and subjects[subject_id][0] != "transition"})
        common_ids = sorted(common_by_scope[scope])
        cohort_rows.append({
            **dict(zip(SCOPE_FIELDS, scope, strict=True)), **_disposition_counts(scoped_ids, subjects),
            "common_completer_component_ids": common_ids, "common_completer_component_n": len(common_ids),
            "minimum_required_independent_components": 2, "completeness_floor_is_not_power": True,
        })
        for component_id in common_ids:
            common_map.append({**dict(zip(SCOPE_FIELDS, scope, strict=True)), "independent_component_id": component_id, "minimum_required_independent_components": 2})
    scoped_transitions = [item for item in registries["transitions"] if _scope_key(item) in scope_product]
    transition_rows = _transition_accounting(scoped_transitions, issues)
    domain_observations = [item for item in document["observations"] if item["domain"] == domain]
    final_common = sorted(f"{_canonical_json(list(scope)).decode('utf-8')}|{component}" for scope, ids in common_by_scope.items() for component in ids)
    summary = {
        "cohort_accounting": cohort_rows, "requirement_time_accounting": requirement_rows,
        "common_completer_map": common_map, "stage_transition_accounting": transition_rows,
        "positive_detection_observation_ids": sorted(item["observation_id"] for item in domain_observations if item["detection_status"] == "positive"),
        "negative_detection_observation_ids": sorted(item["observation_id"] for item in domain_observations if item["detection_status"] in ("negative", "observed_zero")),
        "bound_only_observation_ids": sorted(item["observation_id"] for item in domain_observations if item["detection_status"] in ("below_lod", "below_loq")),
        "unknown_missing_conflicting_observation_ids": sorted(item["observation_id"] for item in domain_observations if item["status"] != "measured"),
        "final_common_completer_component_ids": final_common, "required_combinations": required_combinations,
        "independent_connected_component_floor": 2, "completeness_floor_is_not_power": True, **gaps.payload(),
    }
    status = _gate_status(entry, root_kind, issues)
    gate = {
        "domain": domain, "applicable": True, "evidence_status": status,
        "gate_passed_for_research_evidence": status == "measured_complete_for_research_evidence",
        "blocking_codes": sorted(issues.codes), "blocking_reasons": issues.reasons,
        "applicability": applicability, "limitations": entry["limitations"],
    }
    return gate, summary, {
        "required_combinations": required_combinations, "candidate_scopes": budget.candidates_by_domain[domain],
        "blocking_reasons": len(gate["blocking_reasons"]),
    }


def _claim_gates() -> dict[str, Any]:
    return {
        key: {
            "status": "not_established_by_this_tool", "claim_supported": False,
            "blocking_reasons": [NONCLAIMS["scoped_review_only"], NONCLAIMS["declared_provenance_unverified"]],
        }
        for key in sorted(READINESS_KEYS)
    }


def _build_report(document: Mapping[str, Any]) -> dict[str, Any]:
    """Private native builder used by assessment and byte-exact revalidation."""
    document = _mapping(document, "plant regeneration/generational empirical input")
    required_fields = {
        "schema_id", "dataset_id", "scope_id", "species_id", "genotype_id", "environment_id", "protocol_id",
        "intervention", "research_scope", "provenance", "arms", "assignment_clusters", "process_batches",
        *BIOLOGICAL_REGISTRIES, "lineage_links", "transitions", "requirements", "assays", "qc_records", "observations",
        "evidence_ledger", "limitations",
    }
    _keys(document, required=required_fields, name="plant regeneration/generational empirical input")
    if document["schema_id"] != INPUT_SCHEMA_ID:
        raise ValueError(f"schema_id must be {INPUT_SCHEMA_ID}")
    provenance = _provenance(document["provenance"], "provenance")
    limitations = _text(document["limitations"], "limitations", maximum=4000)
    species_id = _text(document["species_id"], "species_id")
    genotype_id = _text(document["genotype_id"], "genotype_id")
    environment_id = _text(document["environment_id"], "environment_id")
    protocol_id = _text(document["protocol_id"], "protocol_id")
    intervention_raw = _mapping(document["intervention"], "intervention")
    intervention_fields = {
        "editor_used", "vector_used", "guide_used", "delivery_used", "delivery_route",
        "direct_exposure_sexual_generation_index", "direct_exposure_clonal_cycle_index", "description",
    }
    _keys(intervention_raw, required=intervention_fields, name="intervention")
    intervention = {
        **{field: _boolean(intervention_raw[field], f"intervention.{field}") for field in ("editor_used", "vector_used", "guide_used", "delivery_used")},
        "delivery_route": _text(intervention_raw["delivery_route"], "intervention.delivery_route"),
        "direct_exposure_sexual_generation_index": _integer(intervention_raw["direct_exposure_sexual_generation_index"], "intervention.direct_exposure_sexual_generation_index"),
        "direct_exposure_clonal_cycle_index": _integer(intervention_raw["direct_exposure_clonal_cycle_index"], "intervention.direct_exposure_clonal_cycle_index"),
        "description": _text(intervention_raw["description"], "intervention.description", maximum=4000),
    }
    if intervention["delivery_route"] not in ("in_planta", "in_vitro", "ex_vitro", "not_applicable"):
        raise ValueError("intervention.delivery_route must explicitly be in_planta, in_vitro, ex_vitro, or not_applicable")
    if intervention["delivery_used"] == (intervention["delivery_route"] == "not_applicable"):
        raise ValueError("delivery_used and the explicit in-planta/in-vitro/ex-vitro route declaration must agree")
    if intervention["direct_exposure_sexual_generation_index"] != 0 or intervention["direct_exposure_clonal_cycle_index"] != 0:
        raise ValueError("direct edited exposure must anchor native T0/clonal cycle zero; source labels cannot move this anchor")
    scope_raw = _mapping(document["research_scope"], "research_scope")
    _keys(scope_raw, required={"description", "multigenerational_scope", "establishment_horizon", "domain_applicability", "rationale"}, name="research_scope")
    research_scope = {
        "description": _text(scope_raw["description"], "research_scope.description", maximum=4000),
        "multigenerational_scope": _boolean(scope_raw["multigenerational_scope"], "research_scope.multigenerational_scope"),
        "establishment_horizon": _decimal(scope_raw["establishment_horizon"], "research_scope.establishment_horizon", positive=True),
        "domain_applicability": _normalize_applicability(scope_raw["domain_applicability"]),
        "rationale": _text(scope_raw["rationale"], "research_scope.rationale", maximum=4000),
    }
    scoped = dict(document)
    scoped.update(intervention=intervention, research_scope=research_scope)
    arms = _normalize_arms(document["arms"])
    clusters = _normalize_clusters(document["assignment_clusters"], {item["arm_id"] for item in arms})
    batches = _normalize_batches(document["process_batches"])
    cluster_map = {item["cluster_id"]: item for item in clusters}
    registries = {
        "arms": arms, "assignment_clusters": clusters, "process_batches": batches,
        **_normalize_biological(scoped, cluster_map),
    }
    budget = _WorkBudget()
    subjects = _subject_index(registries)
    links = _validate_lineage_links(document["lineage_links"], subjects, budget)
    registries["lineage_links"] = links
    _validate_relationships(registries, links)
    transitions = _normalize_transitions(document["transitions"], registries, cluster_map, links)
    registries["transitions"] = transitions
    _validate_required_stage_chains(registries, links, budget)
    requirements = _validate_requirements(document["requirements"])
    batch_map = {item["batch_id"]: item for item in batches}
    assays = _validate_assays(document["assays"], batch_map)
    qc_records = _validate_qc(document["qc_records"], assays)
    observations = _validate_observations(document["observations"], registries, requirements, assays)
    _validate_observation_outcome_semantics(requirements, observations, registries)
    _validate_fertile_tester_evidence(requirements, observations, registries)
    ledger = _validate_ledger(document["evidence_ledger"], arms, requirements)
    registries.update(requirements=requirements, assays=assays, qc_records=qc_records, observations=observations, evidence_ledger=ledger)
    components = _independence_components(registries, links, budget)
    normalized_document = {
        **scoped, **{name: registries[name] for name in (
            "arms", "assignment_clusters", "process_batches", *BIOLOGICAL_REGISTRIES, "lineage_links", "transitions",
            "requirements", "assays", "qc_records", "observations",
        )}, "evidence_ledger": ledger,
    }
    all_subjects = _subject_index(registries, include_transitions=True)
    global_transition_accounting = _transition_accounting(transitions)
    qc_by_identity = {(item["assay_id"], item["component"]): item for item in qc_records}
    requirement_map = {item["requirement_id"]: item for item in requirements}
    assay_map = {item["assay_id"]: item for item in assays}
    observation_eligibility = {}
    for item in observations:
        empirical_status, record_issues = _evaluate_observation(
            item, all_subjects, requirement_map[item["requirement_id"]], assay_map[item["assay_id"]], qc_by_identity,
        )
        for _code, _message in record_issues:
            budget.charge_blocking(1)
        observation_eligibility[item["observation_id"]] = (empirical_status, record_issues)
    gates, summaries, domain_resources = {}, {}, {}
    for domain in EMPIRICAL_DOMAINS:
        gate, summary, resource = _domain_gate(
            domain, provenance["record_kind"], normalized_document, registries, ledger,
            observation_eligibility, components, budget,
        )
        gates[domain], summaries[domain], domain_resources[domain] = gate, summary, resource
    treated_arm_ids = {item["arm_id"] for item in arms if item["role"] == "treated"}
    treated_subject_ids = {subject_id for subject_id, (_kind, subject) in all_subjects.items() if subject.get("arm_id") in treated_arm_ids}
    treated_evidence_present = any(
        item["arm_id"] in treated_arm_ids and item["subject_id"] in treated_subject_ids and item["status"] == "measured"
        and item["provenance"]["record_kind"] == "measured" and item["direct_empirical"] and item["direct_measurement"]
        for item in observations
    )
    applicable_domains = [
        domain for domain in EMPIRICAL_DOMAINS
        if research_scope["domain_applicability"][next(code for code, value in DOMAIN_CODES.items() if value == domain)]["applicable"]
    ]
    overall_complete, blocking_domains, overall_status = _empirical_core.resolve_overall_completeness(
        EMPIRICAL_DOMAINS,
        applicable_domains,
        gates,
        treated_evidence_present=treated_evidence_present,
    )
    count_limits = {
        "arms": MAX_ARMS, "assignment_clusters": MAX_TYPED_RECORDS, "process_batches": MAX_BATCHES,
        **{name: MAX_TYPED_RECORDS for name in BIOLOGICAL_REGISTRIES}, "lineage_links": MAX_LINEAGE_LINKS,
        "transitions": MAX_TYPED_RECORDS, "requirements": MAX_REQUIREMENTS, "assays": MAX_ASSAYS,
        "qc_records": MAX_QC_RECORDS, "observations": MAX_OBSERVATIONS,
    }
    registry_counts = {name: len(registries[name]) for name in count_limits}
    observation_assessments = []
    for item in observations:
        requirement = requirement_map[item["requirement_id"]]
        empirical_status, record_issues = observation_eligibility[item["observation_id"]]
        subject = all_subjects[item["subject_id"]][1]
        observation_assessments.append({
            "observation_id": item["observation_id"], "domain": item["domain"], "requirement_id": item["requirement_id"],
            "role": requirement["role"], "assay_id": item["assay_id"], "subject_id": item["subject_id"], "subject_kind": item["subject_kind"],
            **{field: item[field] for field in SCOPE_FIELDS}, "assignment_cluster_id": subject["assignment_cluster_id"],
            "independent_component_id": _component_for(item["subject_id"], all_subjects, components),
            "scheduled_time": item["scheduled_time"], "actual_time": item["actual_time"], "native_value": item["native_value"],
            "native_unit": item["native_unit"], "lod": item["lod"], "loq": item["loq"], "denominator_n": item["denominator_n"],
            "detection_status": item["detection_status"], "status_reason": item["status_reason"],
            "technical_artifact_kind": item["technical_artifact_kind"], "technical_artifact_count": item["technical_artifact_count"],
            "empirical_status": empirical_status, "record_kind": item["provenance"]["record_kind"],
            "blocking_codes": sorted({code for code, _message in record_issues}),
            "blocking_reasons": [message for _code, message in record_issues],
        })
    qc_assessments = [{
        "qc_id": item["qc_id"], "assay_id": item["assay_id"], "component": item["component"], "declared_status": item["status"],
        "record_kind": item["provenance"]["record_kind"], "direct_empirical": item["direct_empirical"], "direct_measurement": item["direct_measurement"],
    } for item in qc_records]
    return {
        "schema_id": SCHEMA_ID, "analysis_kind": ANALYSIS_KIND, "research_only": True,
        "dataset_id": _text(document["dataset_id"], "dataset_id"), "scope_id": _text(document["scope_id"], "scope_id"),
        "scope_provenance": "declared_unverified", "scope_authenticated": False,
        "species_id": species_id, "genotype_id": genotype_id, "environment_id": environment_id, "protocol_id": protocol_id,
        "intervention": intervention, "research_scope": research_scope, "dataset_provenance": provenance,
        "scope": {
            "single_species_genotype_environment_protocol_per_scope": True,
            "declared_research_scope": research_scope["description"],
            "cross_species_generation_cycle_or_unit_pooling_performed": False,
            "protocol_or_regeneration_simulation_performed": False,
        },
        "biological_validation_status": "not_established_by_this_tool",
        **{name: registries[name] for name in (
            "arms", "assignment_clusters", "process_batches", *BIOLOGICAL_REGISTRIES, "lineage_links", "transitions",
            "requirements", "assays", "qc_records", "observations", "evidence_ledger",
        )},
        "observation_assessments": observation_assessments, "qc_assessments": qc_assessments,
        "native_transition_accounting": global_transition_accounting, "domain_summaries": summaries, "evidence_gates": gates,
        "research_completeness": {
            "evidence_status": overall_status, "gate_passed_for_research_evidence": overall_complete,
            "all_applicable_native_domains_measured_complete": overall_complete,
            "applicable_domains": applicable_domains, "blocking_domains": blocking_domains,
            "blocking_gate_ids": blocking_domains + ([] if treated_evidence_present else ["research_completeness.treated_experimental_evidence"]),
            "blocking_reasons": [f"{domain}: {reason}" for domain in EMPIRICAL_DOMAINS for reason in gates[domain]["blocking_reasons"]] + (
                [] if treated_evidence_present else ["research_completeness: comparator-only evidence cannot create treated empirical completeness."]
            ),
            "genuine_treated_subjects_and_evidence_present": treated_evidence_present,
            "maximum_positive_claim": "eligible_for_scoped_human_review" if overall_complete else "none",
            "human_review_status": "eligible_for_scoped_human_review" if overall_complete else "not_eligible",
        },
        "biological_and_clinical_claim_gates": _claim_gates(), "readiness": {key: False for key in sorted(READINESS_KEYS)},
        "inference_boundaries": {
            "pooled_efficacy_agronomic_or_ecological_score_computed": False, "biological_or_heritable_safety_inferred": False,
            "surrogate_substitution_performed": False, "cross_species_generation_cycle_or_unit_conversion_performed": False,
            "unknown_null_lod_or_loq_treated_as_zero_absence_or_stability": False, "zero_denominator_treated_as_zero_percent": False,
            "technical_replicates_or_shared_processes_inflate_independent_n": False,
            "t1_transmission_equated_with_multigenerational_outcomes": False, "environmental_release_or_clinical_readiness_inferred": False,
            "human_relevance_lifespan_rejuvenation_or_intervention_authorization_inferred": False,
            "declared_provenance_authenticated": False,
        },
        "input_summary": {
            **{f"{name}_count": count for name, count in registry_counts.items()},
            "plants_are_native_scope": True, "technical_records_are_independent_units": False,
            "source_labels_override_machine_indices": False,
        },
        "nonclaims": [
            {"code": code, "status": "not_established_by_this_tool", "claim_supported": False, "blocking_reasons": [NONCLAIMS[code]]}
            for code in sorted(NONCLAIMS)
        ],
        "resource_usage": {
            "input_bytes": {"limit": MAX_INPUT_BYTES, "checked_at_ingestion": True},
            "json_nesting": {"limit": MAX_JSON_NESTING, "checked_at_ingestion": True},
            "json_nodes": {"limit": MAX_JSON_NODES, "checked_at_ingestion": True},
            **{name: {"used": registry_counts[name], "limit": limit} for name, limit in count_limits.items()},
            "observations_per_subject": {"limit": MAX_OBSERVATIONS_PER_SUBJECT}, "schedule_assessments": {"limit": MAX_SCHEDULE_ASSESSMENTS},
            "required_combinations": {
                "used": budget.required, "limit": MAX_REQUIRED_COMBINATIONS, "by_domain": budget.by_domain,
                "charged_before_required_combination_materialization": True,
            },
            "candidate_scopes": {
                "used": budget.candidates, "limit": MAX_CANDIDATE_SCOPES, "by_domain": budget.candidates_by_domain,
                "charged_before_per_subject_schedule_probes": True,
            },
            "typed_graph_work": {"used": budget.graph, "limit": MAX_GRAPH_WORK, "charged_before_acyclicity_traversal": True},
            "blocking_reasons": {"used": budget.blocking_reasons, "limit": MAX_BLOCKING_REASONS},
            "gaps_retained": {"limit": MAX_GAPS_RETAINED, "per_domain_truncation": True},
            "serialized_output_bytes": {"limit": MAX_OUTPUT_BYTES, "checked_at_encoding": True}, "by_domain": domain_resources,
        },
        "limitations": limitations, "method_limitations": list(LIMITATIONS),
    }


def _verify_wave24_extras(report: Mapping[str, Any]) -> None:
    source_id = "native report"
    ru = report.get("resource_usage")
    if not isinstance(ru, Mapping) or not {
        "input_bytes", "json_nesting", "json_nodes", "observations_per_subject", "schedule_assessments",
        "required_combinations", "candidate_scopes", "typed_graph_work",
        "blocking_reasons", "gaps_retained", "serialized_output_bytes", "by_domain",
        *_REPORT_SPEC.registry_fields,
    }.issubset(ru.keys()):
        raise ValueError(f"source {source_id} resource_usage mirrors are inconsistent")
    for reg_name in ("mosaic_sectors", "t0_plants", "ramets", "progeny_lines"):
        for index, item in enumerate(report.get(reg_name, ())):
            if (
                item.get("homeolog_resolution_state") not in HOMELOG_HAPLOTYPE_RESOLUTION_STATES
                or item.get("haplotype_resolution_state") not in HOMELOG_HAPLOTYPE_RESOLUTION_STATES
            ):
                raise ValueError(f"{reg_name}[{index}] has unsupported homeolog/haplotype resolution state")
            if (
                item.get("mosaicism_state") not in MOSAICISM_STATES
                or item.get("chimerism_state") not in CHIMERISM_STATES
                or item.get("allele_dosage_state") not in ALLELE_DOSAGE_STATES
            ):
                raise ValueError(f"{reg_name}[{index}] has unsupported mosaicism/chimerism/allele-dosage state")
    subjects = _subject_index(report, include_transitions=True)
    req_map = {
        r["requirement_id"]: r
        for r in report.get("requirements", ())
        if isinstance(r, Mapping) and "requirement_id" in r
    }
    obs_by_id = {
        o["observation_id"]: o
        for o in report.get("observations", ())
        if isinstance(o, Mapping) and "observation_id" in o
    }
    for obs in obs_by_id.values():
        if obs.get("status") == "measured" and obs.get("detection_status") == "positive":
            req = req_map.get(obs.get("requirement_id"))
            sub_entry = subjects.get(obs.get("subject_id"))
            if req is not None and sub_entry is not None:
                res_issues = _whole_line_resolution_issues(obs, req, sub_entry[0], sub_entry[1])
                if res_issues:
                    raise ValueError(f"source {source_id} inconsistent: {res_issues[0][1]}")
    for row in report.get("observation_assessments", ()):
        oid = row.get("observation_id")
        orig = obs_by_id.get(oid)
        if row.get("empirical_status") == "eligible_direct_measured":
            if orig is None or orig.get("status") != "measured" or row.get("blocking_codes") or row.get("blocking_reasons"):
                raise ValueError(f"source {source_id} observation_assessments inconsistent")
            req = req_map.get(orig.get("requirement_id"))
            if req is not None:
                if not any(_strict_json.json_exact_equal(orig.get("scheduled_time"), t) for t in req.get("schedule", ())):
                    raise ValueError(f"source {source_id} observation_assessments scheduled_time vs requirement schedule inconsistent")
                if not _strict_json.json_exact_equal(orig.get("actual_time"), orig.get("scheduled_time")):
                    raise ValueError(f"source {source_id} observation_assessments actual_time vs scheduled_time inconsistent")
        elif orig is not None and (orig.get("status") != "measured" or row.get("blocking_codes") or row.get("blocking_reasons")):
            if row.get("empirical_status") != "not_eligible":
                raise ValueError(f"source {source_id} observation_assessments inconsistent")

    try:
        expected_transitions = _transition_accounting(report.get("transitions", ()))
    except (KeyError, TypeError, AttributeError) as error:
        raise ValueError(f"source {source_id} native_transition_accounting inconsistent: {error}") from error
    if report.get("native_transition_accounting") != expected_transitions:
        raise ValueError(f"source {source_id} native_transition_accounting inconsistent")

    rc = report.get("research_completeness", {})
    gates = report.get("evidence_gates", {})
    summaries = report.get("domain_summaries", {})
    ledger = report.get("evidence_ledger", {})
    domain_app = report["research_scope"]["domain_applicability"]
    by_domain_ru = ru.get("by_domain", {})
    cand_by_domain_ru = ru.get("candidate_scopes", {}).get("by_domain", {}) if isinstance(ru.get("candidate_scopes"), Mapping) else {}
    req_by_domain_ru = ru.get("required_combinations", {}).get("by_domain", {}) if isinstance(ru.get("required_combinations"), Mapping) else {}

    for domain in EMPIRICAL_DOMAINS:
        code = next(c for c, v in DOMAIN_CODES.items() if v == domain)
        app = domain_app[code]
        entry = ledger.get(DOMAIN_LEDGER_KEYS[domain], {})
        gate = gates.get(domain, {})
        summary = summaries.get(domain)
        if not isinstance(summary, Mapping):
            raise ValueError(f"source {source_id} domain_summaries.{domain} inconsistent")
        try:
            if not app["applicable"]:
                expected_cand = 0
                expected_req = 0
                expected_scopes: list[tuple[Any, ...]] = []
                required_reqs: list[Mapping[str, Any]] = []
                expected_by_req: dict[str, list[str]] = {}
            else:
                cardinality = math.prod(
                    len(app[f]) for f in ("arm_ids", "species_ids", "genotype_ids", "environment_ids", "protocol_ids")
                ) * len(app["scopes"])
                required_reqs = [req_map[rid] for rid in entry.get("required_requirement_ids", ()) if rid in req_map]
                if len(required_reqs) != len(entry.get("required_requirement_ids", ())):
                    raise ValueError(f"source {source_id} {domain} required_requirement_ids inconsistent")
                expected_by_req = {
                    r["requirement_id"]: _subject_ids_for_requirement(r, report) for r in required_reqs
                }
                expected_cand = cardinality + sum(
                    max(1, len(expected_by_req[r["requirement_id"]]) * len(r["schedule"])) for r in required_reqs
                )
                expected_req = sum(
                    len(expected_by_req[r["requirement_id"]]) * len(r["schedule"]) for r in required_reqs
                )
                expected_scopes = sorted(_scope_product(app))
        except (KeyError, TypeError, AttributeError) as error:
            raise ValueError(f"source {source_id} {domain} scope/summary invariants inconsistent: {error}") from error

        d_ru = by_domain_ru.get(domain, {})
        if (
            not isinstance(d_ru, Mapping)
            or d_ru.get("candidate_scopes") != expected_cand
            or cand_by_domain_ru.get(domain) != expected_cand
            or d_ru.get("required_combinations") != expected_req
            or req_by_domain_ru.get(domain) != expected_req
            or d_ru.get("blocking_reasons") != len(gate.get("blocking_reasons", ()))
        ):
            raise ValueError(f"source {source_id} resource_usage {domain} mirrors inconsistent")

        if summary.get("required_combinations") != expected_req:
            raise ValueError(f"source {source_id} domain_summaries.{domain}.required_combinations inconsistent")

        cohort_rows = summary.get("cohort_accounting")
        if not isinstance(cohort_rows, list) or len(cohort_rows) != len(expected_scopes):
            raise ValueError(f"source {source_id} domain_summaries.{domain}.cohort_accounting inconsistent")
        for cr, exp_scope in zip(cohort_rows, expected_scopes):
            if not isinstance(cr, Mapping) or tuple(cr.get(f) for f in SCOPE_FIELDS) != exp_scope:
                raise ValueError(f"source {source_id} domain_summaries.{domain}.cohort_accounting scope inconsistent")
            cc_ids = cr.get("common_completer_component_ids")
            if not isinstance(cc_ids, list) or cr.get("common_completer_component_n") != len(cc_ids):
                raise ValueError(f"source {source_id} domain_summaries.{domain}.cohort_accounting completer count inconsistent")
            if gate.get("gate_passed_for_research_evidence") and len(cc_ids) < 2:
                raise ValueError(f"source {source_id} domain_summaries.{domain}.cohort_accounting passing completers inconsistent")

        cmap = summary.get("common_completer_map")
        expected_cmap = [
            {
                **{f: cr[f] for f in SCOPE_FIELDS},
                "independent_component_id": cid,
                "minimum_required_independent_components": 2,
            }
            for cr in cohort_rows
            for cid in cr["common_completer_component_ids"]
        ]
        if cmap != expected_cmap:
            raise ValueError(f"source {source_id} domain_summaries.{domain}.common_completer_map inconsistent")
        if gate.get("gate_passed_for_research_evidence") and not cmap:
            raise ValueError(f"source {source_id} domain_summaries.{domain}.common_completer_map empty on passing gate")
        expected_final = sorted(
            f"{_canonical_json([cr[f] for f in SCOPE_FIELDS]).decode('utf-8')}|{cid}"
            for cr in cohort_rows
            for cid in cr["common_completer_component_ids"]
        )
        if summary.get("final_common_completer_component_ids") != expected_final:
            raise ValueError(f"source {source_id} domain_summaries.{domain}.final_common_completer_component_ids inconsistent")

        rta = summary.get("requirement_time_accounting")
        if not isinstance(rta, list) or len(rta) != expected_req:
            raise ValueError(f"source {source_id} domain_summaries.{domain}.requirement_time_accounting inconsistent")
        rta_by_req: dict[str, list[Mapping[str, Any]]] = {}
        for rta_row in rta:
            if not isinstance(rta_row, Mapping) or not isinstance(rta_row.get("requirement_id"), str):
                raise ValueError(f"source {source_id} domain_summaries.{domain}.requirement_time_accounting row inconsistent")
            rta_by_req.setdefault(rta_row["requirement_id"], []).append(rta_row)
        for req in required_reqs:
            rid = req["requirement_id"]
            exp_subjects = expected_by_req[rid]
            sched = req.get("schedule", ())
            req_rows = rta_by_req.get(rid, [])
            if len(req_rows) != len(exp_subjects) * len(sched):
                raise ValueError(f"source {source_id} domain_summaries.{domain}.requirement_time_accounting {rid} count inconsistent")
            if exp_subjects:
                for t in sched:
                    matched = sum(1 for row in req_rows if _strict_json.json_exact_equal(row.get("time"), t))
                    if matched != len(exp_subjects):
                        raise ValueError(f"source {source_id} domain_summaries.{domain}.requirement_time_accounting {rid} schedule inconsistent")

        if not app["applicable"]:
            expected_stage_trans: list[dict[str, Any]] = []
        else:
            scope_set = set(expected_scopes)
            scoped_transitions = [t for t in report.get("transitions", ()) if _scope_key(t) in scope_set]
            expected_stage_trans = _transition_accounting(scoped_transitions)
        if summary.get("stage_transition_accounting") != expected_stage_trans:
            raise ValueError(f"source {source_id} domain_summaries.{domain}.stage_transition_accounting inconsistent")

    applicable_domains = [
        domain
        for domain in EMPIRICAL_DOMAINS
        if domain_app[next(c for c, v in DOMAIN_CODES.items() if v == domain)]["applicable"]
    ]
    if list(rc.get("applicable_domains", ())) != applicable_domains:
        raise ValueError(f"source {source_id} research_completeness.applicable_domains inconsistent")
    blocking_domains = [
        domain
        for domain in EMPIRICAL_DOMAINS
        if gates[domain].get("blocking_reasons")
        or (domain in applicable_domains and not gates[domain].get("gate_passed_for_research_evidence"))
    ]
    if list(rc.get("blocking_domains", ())) != blocking_domains:
        raise ValueError(f"source {source_id} research_completeness.blocking_domains inconsistent")


_REPORT_SPEC = _empirical_core.EmpiricalReportSpec(
    schema_id=SCHEMA_ID,
    label="plant regeneration/generational empirical",
    analysis_kind=ANALYSIS_KIND,
    domains=EMPIRICAL_DOMAINS,
    domain_codes=DOMAIN_CODES,
    domain_ledger_keys=DOMAIN_LEDGER_KEYS,
    required_report_keys={
        "dataset_id", "scope_id", "species_id", "genotype_id", "environment_id", "protocol_id", "intervention",
        "research_scope", "dataset_provenance", "arms", "assignment_clusters", "process_batches", *BIOLOGICAL_REGISTRIES,
        "lineage_links", "transitions", "requirements", "assays", "qc_records", "observations", "evidence_ledger",
        "limitations", "observation_assessments", "qc_assessments", "domain_summaries", "evidence_gates",
        "research_completeness", "biological_and_clinical_claim_gates", "readiness", "nonclaims", "resource_usage",
        "method_limitations",
    },
    registry_fields=(
        "arms", "assignment_clusters", "process_batches", *BIOLOGICAL_REGISTRIES, "lineage_links", "transitions",
        "requirements", "assays", "qc_records", "observations",
    ),
    object_fields=("intervention", "research_scope", "dataset_provenance", "evidence_ledger"),
    input_schema_id=INPUT_SCHEMA_ID,
    input_schema_id_in_report=False,
    claim_keys=tuple(sorted(READINESS_KEYS)),
    nonclaims=NONCLAIMS,
    method_limitations=LIMITATIONS,
    expected_claim_gate_reasons=(NONCLAIMS["scoped_review_only"], NONCLAIMS["declared_provenance_unverified"]),
    era="era_a",
    input_summary_count_keys={
        f"{name}_count": name
        for name in (
            "arms", "assignment_clusters", "process_batches", *BIOLOGICAL_REGISTRIES, "lineage_links", "transitions",
            "requirements", "assays", "qc_records", "observations",
        )
    },
    resource_usage_count_keys={
        name: name
        for name in (
            "arms", "assignment_clusters", "process_batches", *BIOLOGICAL_REGISTRIES, "lineage_links", "transitions",
            "requirements", "assays", "qc_records", "observations",
        )
    },
    limit_keys={
        "arms": "MAX_ARMS",
        "assignment_clusters": "MAX_TYPED_RECORDS",
        "process_batches": "MAX_BATCHES",
        **{name: "MAX_TYPED_RECORDS" for name in BIOLOGICAL_REGISTRIES},
        "lineage_links": "MAX_LINEAGE_LINKS",
        "transitions": "MAX_TYPED_RECORDS",
        "requirements": "MAX_REQUIREMENTS",
        "assays": "MAX_ASSAYS",
        "qc_records": "MAX_QC_RECORDS",
        "observations": "MAX_OBSERVATIONS",
        "observations_per_subject": "MAX_OBSERVATIONS_PER_SUBJECT",
        "schedule_assessments": "MAX_SCHEDULE_ASSESSMENTS",
        "required_combinations": "MAX_REQUIRED_COMBINATIONS",
        "candidate_scopes": "MAX_CANDIDATE_SCOPES",
        "typed_graph_work": "MAX_GRAPH_WORK",
        "blocking_reasons": "MAX_BLOCKING_REASONS",
        "gaps_retained": "MAX_GAPS_RETAINED",
        "serialized_output_bytes": "MAX_OUTPUT_BYTES",
        "input_bytes": "MAX_INPUT_BYTES",
        "json_nesting": "MAX_JSON_NESTING",
        "json_nodes": "MAX_JSON_NODES",
    },
    extra_verifier=_verify_wave24_extras,
)


def assess_plant_regeneration_generational_empirical_input(document: Mapping[str, Any]) -> dict[str, Any]:
    """Validate declared native records and return fail-closed evidence accounting.

    Numeric inputs accept ``int``, finite ``float``, or finite ``Decimal`` (never ``bool``);
    all exact quantities are preserved as ``Decimal`` values in the returned report and
    serialized canonically without rounding or float coercion by ``encode_*``.
    """
    return _build_report(document)


def _validate_emitted_report(document: Mapping[str, Any], *, source_id: str = "native report") -> Mapping[str, Any]:
    """Verify structural and mirror invariants of an emitted Wave 24 report without re-running _build_report."""
    live_limits = {
        "MAX_INPUT_BYTES": MAX_INPUT_BYTES,
        "MAX_OUTPUT_BYTES": MAX_OUTPUT_BYTES,
        "MAX_JSON_NESTING": MAX_JSON_NESTING,
        "MAX_JSON_NODES": MAX_JSON_NODES,
        "MAX_ARMS": MAX_ARMS,
        "MAX_TYPED_RECORDS": MAX_TYPED_RECORDS,
        "MAX_LINEAGE_LINKS": MAX_LINEAGE_LINKS,
        "MAX_BATCHES": MAX_BATCHES,
        "MAX_REQUIREMENTS": MAX_REQUIREMENTS,
        "MAX_ASSAYS": MAX_ASSAYS,
        "MAX_QC_RECORDS": MAX_QC_RECORDS,
        "MAX_OBSERVATIONS": MAX_OBSERVATIONS,
        "MAX_OBSERVATIONS_PER_SUBJECT": MAX_OBSERVATIONS_PER_SUBJECT,
        "MAX_SCHEDULE_ASSESSMENTS": MAX_SCHEDULE_ASSESSMENTS,
        "MAX_REQUIRED_COMBINATIONS": MAX_REQUIRED_COMBINATIONS,
        "MAX_CANDIDATE_SCOPES": MAX_CANDIDATE_SCOPES,
        "MAX_GRAPH_WORK": MAX_GRAPH_WORK,
        "MAX_BLOCKING_REASONS": MAX_BLOCKING_REASONS,
        "MAX_GAPS_RETAINED": MAX_GAPS_RETAINED,
    }
    _empirical_core.verify_emitted_report_v1(
        document,
        _REPORT_SPEC,
        source_id=source_id,
        limits=live_limits,
        nonclaims=NONCLAIMS,
        limitations=LIMITATIONS,
    )
    return document


def encode_plant_regeneration_generational_empirical(
    report: Mapping[str, Any], *, validate: bool = True,
) -> bytes:
    """Validate a native report (when ``validate=True``), then stream exact canonical JSON plus one newline."""
    if validate:
        _validate_emitted_report(report)
    return _strict_json.encode_canonical_json(
        report,
        max_bytes=MAX_OUTPUT_BYTES,
        ensure_ascii=False,
        indent=None,
        max_nesting=MAX_JSON_NESTING,
        trailing_newline=True,
        label="plant empirical report",
    )
