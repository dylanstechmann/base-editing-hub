"""Offline deterministic delivery and target-cell coverage empirical accounting.

Inventories declared native animal-in-vivo, human-observational,
human-interventional, and ex-vivo modified-cell-product delivery/coverage
records across six ordered noncompensating domains. It performs independent-unit
completeness and exact-denominator accounting only: no editing-efficiency,
exposure-response, safety, efficacy, clinical, translation, or commercial model
is fitted and no treatment is recommended. Declared provenance is inventoried,
not authenticated.
"""

from __future__ import annotations

import heapq
from collections.abc import Collection, Mapping, Sequence
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
from typing import Any

from . import _empirical_core as _core
from . import _strict_json

SCHEMA_ID = "baseevidence-delivery-coverage-empirical/1"
INPUT_SCHEMA_ID = "baseevidence-delivery-coverage-empirical-input/1"
ANALYSIS_KIND = "offline_deterministic_delivery_cell_coverage_independent_unit_evidence_accounting"
SCOPE_KEY = "delivery_cell_coverage_empirical"
PREFIX = SCOPE_KEY
D1 = f"{PREFIX}.target_population_sampling_frame_and_scope_binding"
D2 = f"{PREFIX}.direct_target_cell_reach_primary_time"
D3 = f"{PREFIX}.cell_resolved_intended_edit"
D4 = f"{PREFIX}.intended_only_target_partition"
D5 = f"{PREFIX}.spatial_regional_uniformity_mosaicism"
D6 = f"{PREFIX}.longitudinal_coverage_redosing_durability"
EMPIRICAL_DOMAINS = (D1, D2, D3, D4, D5, D6)
DOMAIN_CODES = {f"D{index}": domain for index, domain in enumerate(EMPIRICAL_DOMAINS, 1)}
DOMAIN_LEDGER_KEYS = {domain: domain for domain in EMPIRICAL_DOMAINS}
CORE_CODES = frozenset({"D1", "D2", "D3", "D4", "D5", "D6"})
MAXIMUM_POSITIVE_CLAIM = "eligible_for_scoped_human_review"

D1_ROLES = (
    "species_model_branch_scope",
    "target_cell_identity_ploidy_cell_cycle",
    "editor_vector_guide_product_formulation_route",
    "target_tissue_cell_compartment_region_body_site",
    "schedule_time_origin_and_nested_sampling",
)
D2_ROLES = (
    "target_cell_reach_primary_time",
    "qualified_cell_resolved_assay_and_lod_loq",
    "treated_comparator_reach_denominator",
)
D2_REACH_ROLES = (
    "target_cell_reach_primary_time",
    "treated_comparator_reach_denominator",
)
D3_ROLES = (
    "cell_resolved_intended_edit",
    "diploid_both_allele_state_separation",
    "bulk_proxy_exclusion_and_validated_equivalent",
)
D4_ROLES = (
    "mutually_exclusive_target_partition",
    "allele_state_partition_conservation",
    "detection_state_visibility",
    "no_best_of_n_repair",
)
D5_ROLES = (
    "per_region_compartment_niche_construct_coverage",
    "declared_minimum_and_quantiles",
    "sectoral_skip_heterogeneity_visibility",
    "region_scope_binding_and_no_mean_rescue",
)
D6_ROLES = (
    "primary_and_followup_coverage",
    "withdrawal_turnover_redose_transitions",
    "common_completers_attrition_loss",
    "persistence_not_cell_coverage_durability",
)
DOMAIN_ROLES = {
    D1: D1_ROLES,
    D2: D2_ROLES,
    D3: D3_ROLES,
    D4: D4_ROLES,
    D5: D5_ROLES,
    D6: D6_ROLES,
}
ALL_ROLES = {domain: frozenset(roles) for domain, roles in DOMAIN_ROLES.items()}
D4_COUNT_ROLES = frozenset({
    "mutually_exclusive_target_partition",
    "allele_state_partition_conservation",
    "detection_state_visibility",
})
D6_COVERAGE_ROLES = frozenset({
    "primary_and_followup_coverage",
    "withdrawal_turnover_redose_transitions",
})
D6_PERSISTENCE_ROLES = frozenset({"persistence_not_cell_coverage_durability"})
D6_RECIPIENT_CHAIN_ROLES = D6_COVERAGE_ROLES | D6_PERSISTENCE_ROLES
D6_PHASE_APPLICABILITY_KEYS = (
    "followup", "withdrawal", "turnover", "redose", "substrate_transition",
)
EX_VIVO_PRODUCT_DOMAINS = frozenset({D1, D2, D3, D4})
EX_VIVO_RECIPIENT_DOMAINS = frozenset({D5, D6})

ROLE_ENDPOINT_KIND = {
    D1: {
        "species_model_branch_scope": "scope_identity",
        "target_cell_identity_ploidy_cell_cycle": "scope_identity",
        "editor_vector_guide_product_formulation_route": "scope_identity",
        "target_tissue_cell_compartment_region_body_site": "scope_identity",
        "schedule_time_origin_and_nested_sampling": "scope_identity",
    },
    D2: {
        "target_cell_reach_primary_time": "cell_reach",
        "qualified_cell_resolved_assay_and_lod_loq": "assay_qualification",
        "treated_comparator_reach_denominator": "cell_reach_denominator",
    },
    D3: {
        "cell_resolved_intended_edit": "cell_intended_edit",
        "diploid_both_allele_state_separation": "allele_state",
        "bulk_proxy_exclusion_and_validated_equivalent": "proxy_exclusion",
    },
    D4: {
        "mutually_exclusive_target_partition": "cell_partition",
        "allele_state_partition_conservation": "allele_partition",
        "detection_state_visibility": "detection_visibility",
        "no_best_of_n_repair": "partition_policy",
    },
    D5: {
        "per_region_compartment_niche_construct_coverage": "regional_coverage",
        "declared_minimum_and_quantiles": "regional_quantiles",
        "sectoral_skip_heterogeneity_visibility": "heterogeneity",
        "region_scope_binding_and_no_mean_rescue": "region_binding",
    },
    D6: {
        "primary_and_followup_coverage": "longitudinal_coverage",
        "withdrawal_turnover_redose_transitions": "longitudinal_transition",
        "common_completers_attrition_loss": "completion_attrition",
        "persistence_not_cell_coverage_durability": "persistence_distinction",
    },
}
ENDPOINT_KINDS = frozenset(kind for values in ROLE_ENDPOINT_KIND.values() for kind in values.values())
ROLE_BY_ENDPOINT_KIND = {
    kind: (domain, role)
    for domain, values in ROLE_ENDPOINT_KIND.items()
    for role, kind in values.items()
}
EXPECTED_MEASUREMENT_CLASS = {
    "scope_identity": "categorical",
    "cell_reach": "cell_count",
    "assay_qualification": "categorical",
    "cell_reach_denominator": "cell_count",
    "cell_intended_edit": "cell_count",
    "allele_state": "cell_count",
    "proxy_exclusion": "cell_count",
    "cell_partition": "cell_count",
    "allele_partition": "cell_count",
    "detection_visibility": "cell_count",
    "partition_policy": "categorical",
    "regional_coverage": "cell_count",
    "regional_quantiles": "quantitative",
    "heterogeneity": "categorical",
    "region_binding": "categorical",
    "longitudinal_coverage": "cell_count",
    "longitudinal_transition": "cell_count",
    "completion_attrition": "categorical",
    "persistence_distinction": "categorical",
}
MEASUREMENT_CLASSES = frozenset(EXPECTED_MEASUREMENT_CLASS.values())
QUANTITATIVE_ENDPOINT_KINDS = frozenset(
    kind for kind, value in EXPECTED_MEASUREMENT_CLASS.items() if value == "quantitative"
)
CELL_COUNT_ENDPOINT_KINDS = frozenset(
    kind for kind, value in EXPECTED_MEASUREMENT_CLASS.items() if value == "cell_count"
)

QC_PROFILE_BY_ENDPOINT_KIND = {kind: kind for kind in ENDPOINT_KINDS}
QC_PROFILE_COMPONENTS = {
    "scope_identity": frozenset({"provenance_chain", "scope_identity_qc"}),
    "cell_reach": frozenset({
        "provenance_chain", "sensitivity_lod", "callability_batch", "cell_resolution_qc",
        "positive_control", "negative_control",
    }),
    "assay_qualification": frozenset({
        "provenance_chain", "sensitivity_lod", "callability_batch", "cell_resolution_qc",
    }),
    "cell_reach_denominator": frozenset({
        "provenance_chain", "sensitivity_lod", "callability_batch", "cell_resolution_qc",
        "positive_control", "negative_control",
    }),
    "cell_intended_edit": frozenset({
        "provenance_chain", "sensitivity_lod", "callability_batch", "cell_resolution_qc",
    }),
    "allele_state": frozenset({
        "provenance_chain", "sensitivity_lod", "callability_batch", "cell_resolution_qc",
    }),
    "proxy_exclusion": frozenset({
        "provenance_chain", "sensitivity_lod", "callability_batch", "cell_resolution_qc",
    }),
    "cell_partition": frozenset({
        "provenance_chain", "sensitivity_lod", "callability_batch", "cell_resolution_qc",
        "partition_conservation_qc",
    }),
    "allele_partition": frozenset({
        "provenance_chain", "sensitivity_lod", "callability_batch", "cell_resolution_qc",
        "partition_conservation_qc",
    }),
    "detection_visibility": frozenset({
        "provenance_chain", "sensitivity_lod", "callability_batch", "cell_resolution_qc",
        "partition_conservation_qc",
    }),
    "partition_policy": frozenset({
        "provenance_chain", "sensitivity_lod", "callability_batch", "cell_resolution_qc",
        "partition_conservation_qc",
    }),
    "regional_coverage": frozenset({
        "provenance_chain", "sensitivity_lod", "callability_batch", "spatial_sampling_qc",
    }),
    "regional_quantiles": frozenset({
        "provenance_chain", "sensitivity_lod", "callability_batch", "spatial_sampling_qc",
    }),
    "heterogeneity": frozenset({
        "provenance_chain", "sensitivity_lod", "callability_batch", "spatial_sampling_qc",
    }),
    "region_binding": frozenset({
        "provenance_chain", "sensitivity_lod", "callability_batch", "spatial_sampling_qc",
    }),
    "longitudinal_coverage": frozenset({
        "provenance_chain", "sensitivity_lod", "callability_batch", "longitudinal_completeness",
    }),
    "longitudinal_transition": frozenset({
        "provenance_chain", "sensitivity_lod", "callability_batch", "longitudinal_completeness",
    }),
    "completion_attrition": frozenset({"provenance_chain", "longitudinal_completeness"}),
    "persistence_distinction": frozenset({"provenance_chain", "persistence_distinction_qc"}),
}
QC_COMPONENTS = frozenset().union(*QC_PROFILE_COMPONENTS.values())

MODEL_CLASSES = frozenset({
    "animal", "human", "ex_vivo", "organoid", "cell_line", "in_silico", "model_only", "other_non_native",
})
NATIVE_MODEL_CLASSES = frozenset({"animal", "human", "ex_vivo"})
DESIGN_CLASSES = frozenset({
    "animal_in_vivo", "human_observational", "human_interventional", "ex_vivo_modified_cell_product",
    "organoid", "cell_line", "in_silico", "model_only", "other_non_native",
})
NATIVE_DESIGN_CLASSES = frozenset({
    "animal_in_vivo", "human_observational", "human_interventional", "ex_vivo_modified_cell_product",
})
MODEL_DESIGN_CLASSES = {
    "animal": frozenset({"animal_in_vivo"}),
    "human": frozenset({"human_observational", "human_interventional"}),
    "ex_vivo": frozenset({"ex_vivo_modified_cell_product"}),
    "organoid": frozenset({"organoid"}),
    "cell_line": frozenset({"cell_line"}),
    "in_silico": frozenset({"in_silico"}),
    "model_only": frozenset({"model_only"}),
    "other_non_native": frozenset({"other_non_native"}),
}
UNIT_KINDS = frozenset({"organism", "participant", "construct", "culture", "model", "other"})
REQUIRED_UNIT_KIND = {"animal": "organism", "human": "participant", "ex_vivo": "construct"}
PRODUCT_MODES = frozenset({
    "in_vivo_somatic_editing", "ex_vivo_modified_cell_recipient", "vector_gene_therapy", "other_somatic_exposure",
})
EDITING_MODALITIES = frozenset({
    "base_editor", "prime_editor", "nuclease", "vector_gene_therapy", "cell_product", "other_somatic_editing",
})
COMPONENT_TYPES = frozenset({
    "editor", "vector", "guide_rna", "cell_product", "formulation", "donor_template", "target_construct",
    "other_component",
})
CONTROL_KINDS = frozenset({
    "vehicle", "mock", "unmodified", "ineffective_editor", "untreated", "active_comparator",
    "unexposed_reference", "sham", "other_declared",
})
HUMAN_CONTROL_KINDS = CONTROL_KINDS - {"sham"}
OBSERVATIONAL_CONTROL_KINDS = frozenset({"unexposed_reference", "active_comparator"})
ANIMAL_CONTROL_KINDS = frozenset({
    "vehicle", "mock", "unmodified", "ineffective_editor", "untreated", "active_comparator", "sham", "other_declared",
})
EX_VIVO_CONTROL_KINDS = frozenset({
    "vehicle", "mock", "unmodified", "ineffective_editor", "untreated", "active_comparator", "other_declared",
})
ALLOCATION_BASES = frozenset({"researcher_assigned", "observed_exposure"})
COMPONENT_KINDS = frozenset({
    "cage", "litter", "housing", "site", "run", "batch", "manufacturing_batch", "household", "clinic", "cohort",
    "operator", "assay_batch", "husbandry_run", "other",
})
CLUSTERING_COMPONENT_KINDS = frozenset({
    "cage", "litter", "housing", "site", "run", "batch", "manufacturing_batch", "household", "cohort",
    "husbandry_run", "other",
})
NON_CLUSTERING_COMPONENT_KINDS = frozenset({"clinic", "operator", "assay_batch"})
ANIMAL_COMPONENT_KINDS = frozenset({
    "cage", "litter", "housing", "site", "run", "batch", "manufacturing_batch", "operator", "assay_batch",
    "husbandry_run", "other",
})
HUMAN_COMPONENT_KINDS = frozenset({
    "site", "clinic", "household", "cohort", "batch", "manufacturing_batch", "operator", "assay_batch", "other",
})
EX_VIVO_COMPONENT_KINDS = frozenset({
    "site", "batch", "manufacturing_batch", "operator", "assay_batch", "other",
})
FOLLOWUP_DISPOSITIONS = frozenset({"completed", "withdrawn", "lost_to_followup", "died", "unknown"})
FOLLOWUP_DISPOSITION_REQUIRING_EXIT = frozenset({"withdrawn", "lost_to_followup", "died", "unknown"})
PHASES = frozenset({
    "baseline", "primary", "followup", "withdrawal", "turnover", "redose", "substrate_transition",
    "terminal", "other_declared",
})
OBSERVATION_STATUSES = frozenset({"measured", "missing", "unknown", "not_assessed", "unevaluable", "conflicting"})
DETECTION_STATUSES = frozenset({
    "positive", "negative", "observed_zero", "below_lod", "below_loq", "assessed", "not_applicable", "unknown",
})
TECHNICAL_ARTIFACT_KINDS = frozenset({
    "none", "cell", "field", "section", "visit", "technical_replicate", "region", "niche", "construct", "organ",
    "timepoint",
})
TARGET_CELL_IDENTITY_BASES = frozenset({
    "direct_target_cell_marker", "direct_target_cell_genotype", "inferred", "not_applicable",
})
DIRECT_TARGET_CELL_IDENTITY_BASES = frozenset({"direct_target_cell_marker", "direct_target_cell_genotype"})
PLOIDY_CONTEXTS = frozenset({"haploid", "diploid", "polyploid", "mixed", "unknown", "not_applicable"})
INTENDED_GENOTYPE_BASES = frozenset({
    "direct_per_cell_genotype", "single_nucleus_genotype", "cell_resolved_genotype",
    "cell_resolved_validated_equivalent", "bulk_ngs_read_fraction", "bulk_vaf_proxy", "inferred",
    "not_applicable",
})
DIRECT_INTENDED_GENOTYPE_BASES = frozenset({
    "direct_per_cell_genotype", "single_nucleus_genotype", "cell_resolved_genotype",
    "cell_resolved_validated_equivalent",
})
BULK_PROXY_GENOTYPE_BASES = frozenset({"bulk_ngs_read_fraction", "bulk_vaf_proxy"})
REPAIR_POLICIES = frozenset({"all_cells_reported", "best_of_n", "not_applicable"})
REGIONAL_PATTERNS = frozenset({"uniform", "sectoral_skip", "heterogeneous", "not_applicable"})
PERSISTENCE_STATES = frozenset({"persistent", "absent", "cleared", "resolved", "present", "unknown", "not_applicable"})
COVERAGE_DURABILITY_STATES = frozenset({"durable", "lost", "partial", "unknown", "not_applicable"})
PERSISTENCE_EVIDENCE_BASES = frozenset({
    "direct_editor_persistence", "direct_vector_persistence", "direct_allele_persistence",
    "direct_cell_coverage", "inferred", "not_applicable",
})
SYSTEM_CONTEXTS = frozenset({
    "in_vivo", "ex_vivo_product", "organoid", "cell_line", "in_silico", "model_only", "other_non_native",
})
MATRICES = frozenset({
    "tissue", "organ_tissue", "blood", "clinical_record", "cell_product", "other_in_vivo", "other_ex_vivo",
    "other_non_native",
})
CELLULAR_RESOLUTIONS = frozenset({
    "bulk", "bulk_reporter", "tissue_concentration", "nominal_dose", "single_cell", "single_nucleus",
    "cell_resolved", "cell_resolved_validated_equivalent", "not_applicable",
})
CELL_RESOLVED_DIRECT = frozenset({"single_cell", "single_nucleus", "cell_resolved"})
CELL_RESOLVED_D3 = CELL_RESOLVED_DIRECT | {"cell_resolved_validated_equivalent"}
METHOD_CLASSES = frozenset({
    "cell_resolved_count", "single_cell_genotyping", "single_nucleus_genotyping", "cell_resolved_genotyping",
    "validated_equivalent_cell_assay", "imaging_cell_count", "flow_cytometry_cell_count", "bulk_ngs_amplicon",
    "bulk_reporter", "tissue_concentration", "nominal_dose", "qPCR", "other_declared", "not_applicable",
})
D2_METHODS = frozenset({
    "cell_resolved_count", "single_cell_genotyping", "single_nucleus_genotyping", "imaging_cell_count",
    "flow_cytometry_cell_count",
})
D3_METHODS = frozenset({
    "single_cell_genotyping", "single_nucleus_genotyping", "cell_resolved_genotyping",
    "validated_equivalent_cell_assay",
})
D4_METHODS = frozenset({
    "cell_resolved_count", "single_cell_genotyping", "single_nucleus_genotyping", "cell_resolved_genotyping",
    "imaging_cell_count", "flow_cytometry_cell_count",
})
D4_GENOTYPE_RESOLVING_METHODS = frozenset({
    "single_cell_genotyping", "single_nucleus_genotyping", "cell_resolved_genotyping",
})
D5_METHODS = frozenset({
    "cell_resolved_count", "single_cell_genotyping", "single_nucleus_genotyping", "cell_resolved_genotyping",
    "imaging_cell_count", "flow_cytometry_cell_count",
})
D6_METHODS = frozenset({
    "cell_resolved_count", "single_cell_genotyping", "single_nucleus_genotyping", "cell_resolved_genotyping",
    "imaging_cell_count", "flow_cytometry_cell_count",
})
MEASUREMENT_TARGETS = frozenset({
    "scope_identity", "target_cell_reach", "assay_qualification", "cell_intended_edit", "cell_partition",
    "regional_coverage", "longitudinal_coverage", "not_applicable",
})
DESIGN_REPORTING_STATUSES = frozenset({"declared_complete", "incomplete"})
OBSERVATIONAL_DESIGN_TYPES = frozenset({
    "incident_new_user_cohort", "prevalent_user_cohort", "target_trial_emulation", "nested_case_control",
    "self_controlled_case_series", "other_declared_native_observational",
})
NEW_USER_DESIGN_TYPES = frozenset({"incident_new_user_cohort"})
LEDGER_STATUSES = frozenset({"not_assessed", "insufficient", "sufficient_for_research_evidence"})
QC_STATUSES = frozenset({"passed", "failed", "not_assessed", "unevaluable"})

CLAIM_KEYS = (
    "target_cell_reach_established",
    "cell_resolved_intended_edit_established",
    "intended_only_partition_established",
    "spatial_uniformity_established",
    "longitudinal_coverage_durability_established",
    "human_translation_established",
    "wet_lab_validation_established",
    "clinical_safety_established",
    "clinical_efficacy_established",
    "clinical_readiness_established",
    "commercialization_established",
    "anti_aging_established",
)
NONCLAIMS = {
    "not_recommendation_or_authority": "This assessor never recommends treatment and is not an editing-efficiency, exposure-response, safety, efficacy, clinical, or commercial authority.",
    "no_model_or_threshold": "No delivery, editing-efficiency, mosaicism, durability, or exposure-response model is fitted and no universal editing threshold, assay, region count, cell count, or follow-up duration is imposed.",
    "positive_outcomes_are_complete": "Measured positive coverage/edit results are complete measured accounting, not efficacy, safety, editing-threshold, or clinical conclusions.",
    "negative_zero_not_safety": "Negative, absent, or observed-zero results never establish zero risk, no mosaicism, or durability; unknown denominators remain null, never zero.",
    "unknown_null_not_zero": "Missing, null, unknown, not_assessed, unevaluable, conflicting, below-LOD, and below-LOQ remain distinct from measured positive, negative, and observed zero.",
    "bulk_proxy_not_direct": "Bulk NGS read fractions, bulk reporter, tissue concentration, nominal dose, and bulk VAF are proxies or exposure inputs and never substitute for cell-resolved target-cell reach or intended-edit evidence.",
    "mean_not_region_rescue": "A spatial mean never rescues a missing or poor declared region; every declared region/compartment/niche/construct is retained and thresholded by its own declared minimum.",
    "persistence_not_coverage": "Editor/vector persistence is not cell coverage and allele persistence is not coverage durability; longitudinal coverage needs repeated measured cell coverage.",
    "no_cross_scope_pooling": "Species, model, branch, target tissue/cell/compartment/region/construct/body-site, schedule, time origin, and stratum scope are never pooled or transferred.",
    "declared_provenance_unverified": "Every provenance and identity declaration is inventoried, not authenticated.",
    "scoped_review_only": "Complete applicable-domain research accounting permits at most eligible_for_scoped_human_review, meaning scoped human reviewer assessment and never clinical eligibility or wet-lab validation.",
    "independent_unit_floor_not_power": "Cells, fields, sections, visits, regions, niches, timepoints, assays, and technical repeats nest within organisms/participants/constructs and never inflate independent n; two independent units and two connected components per required arm/stratum/requirement are a completeness floor, never power.",
    "no_wetlab_or_translation_claim": "This tool does not perform or certify wet-lab validation, efficacy, safety, anti-aging, commercialization, clinical readiness, or human translation.",
}
LIMITATIONS = (
    "Deterministic standard-library accounting of declared native records only; no delivery, editing-efficiency, mosaicism, durability, safety, efficacy, or translation model is run.",
    "Provenance, product/identity, allocation, clustering, assay, QC, cell-count, spatial, longitudinal, and follow-up declarations remain unauthenticated.",
    "Research completeness is not wet-lab validation, target-cell reach, intended edit, efficacy, safety, clinical readiness, commercialization, anti-aging, or human translation.",
    "Synthetic, derived, model, proxy, inferred, QC-only, non-native, organoid, cell-line, and in-silico records are inventoried but cannot satisfy native gates.",
    "At least two genuinely independent organisms/participants/constructs and two connected components per required arm/stratum/requirement is a completeness floor, never statistical power.",
)

MAX_INPUT_BYTES = 32_000_000
MAX_OUTPUT_BYTES = 64_000_000
MAX_PREFLIGHT_ALLOCATION_ESTIMATE = 256_000_000
MAX_JSON_NESTING = 128
MAX_JSON_NODES = 1_000_000
MAX_JSON_INTEGER_DIGITS = 4000
MAX_DECIMAL_DIGITS = 4000
MAX_JSON_STRING_CHARS = 4000
MAX_JSON_KEY_CHARS = 256
MAX_STRATA = 128
MAX_ARMS = 128
MAX_ASSIGNMENT_COMPONENTS = 4096
MAX_UNITS = 4096
MAX_REQUIREMENTS = 4096
MAX_ASSAYS = 4096
MAX_QC_RECORDS = 65_536
MAX_OBSERVATIONS = 262_144
MAX_INVENTORY_RECORDS = 65_536
MAX_OBSERVATIONS_PER_UNIT = 4096
MAX_SCHEDULE_ASSESSMENTS = 128
MAX_REGION_IDS = 64
MAX_QUANTILE_LEVELS = 32
MAX_COMPONENT_SET = 256
MAX_TARGET_LOCI = 256
MAX_REQUIRED_COMBINATIONS = 1_000_000
MAX_CANDIDATE_SCOPES = 1_000_000
MAX_INDEX_WORK = 1_000_000
MAX_GRAPH_WORK = 1_000_000
MAX_ANALYZED_UNIT_WORK = 1_000_000
MAX_COMMON_COMPLETERS = 1_000_000
MAX_SCHEDULE_WORK = 1_000_000
MAX_SPATIAL_WORK = 1_000_000
MAX_LONGITUDINAL_WORK = 1_000_000
MAX_BLOCKING_REASONS = 20_000
MAX_BLOCKING_REASON_BYTES = 4_000_000
MAX_BLOCKING_REASON_TEXT_BYTES = 1_024
DIAGNOSTIC_SAMPLE_LIMIT = 8
MAX_GAPS_RETAINED = 512
MAX_NATIVE_NUMBER = Decimal("1e300")


def _truncate_utf8_bytes(value: str) -> str:
    return _strict_json.truncate_utf8_bytes(value, max_bytes=MAX_BLOCKING_REASON_TEXT_BYTES)


class _Issues(_core.Issues):
    def __init__(self, budget: _WorkBudget | None = None) -> None:
        super().__init__(
            budget if budget is not None else _WorkBudget(),
            max_reasons=MAX_BLOCKING_REASONS,
            max_reason_bytes=MAX_BLOCKING_REASON_BYTES,
            max_reason_text_bytes=MAX_BLOCKING_REASON_TEXT_BYTES,
        )


class _Gaps(_core.Gaps):
    def __init__(self) -> None:
        super().__init__(max_retained=MAX_GAPS_RETAINED, sort_key=_canonical_json)


class _WorkBudget:
    def __init__(self) -> None:
        self.required = 0
        self.candidates = 0
        self.graph = 0
        self.index = 0
        self.analyzed_units = 0
        self.blocking_reasons = 0
        self.blocking_reason_bytes = 0
        self.common = 0
        self.schedule = 0
        self.spatial = 0
        self.longitudinal = 0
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
        if self.index + count > MAX_INDEX_WORK:
            raise ValueError(f"registry indexing exceeds pre-index budget {MAX_INDEX_WORK}")
        self.index += count

    def charge_analyzed_units(self, count: int) -> None:
        if self.analyzed_units + count > MAX_ANALYZED_UNIT_WORK:
            raise ValueError(f"analyzed-unit loop work exceeds pre-materialization budget {MAX_ANALYZED_UNIT_WORK}")
        self.analyzed_units += count

    def charge_blocking_reason(self, message_bytes: int) -> None:
        if self.blocking_reason_bytes + message_bytes > MAX_BLOCKING_REASON_BYTES:
            raise ValueError(f"blocking reason bytes exceed {MAX_BLOCKING_REASON_BYTES}")
        if self.blocking_reasons + 1 > MAX_BLOCKING_REASONS:
            raise ValueError(f"blocking reasons exceed {MAX_BLOCKING_REASONS}")
        self.blocking_reasons += 1
        self.blocking_reason_bytes += message_bytes

    def charge_common(self, count: int) -> None:
        if self.common + count > MAX_COMMON_COMPLETERS:
            raise ValueError(f"common-completer work exceeds pre-materialization budget {MAX_COMMON_COMPLETERS}")
        self.common += count

    def charge_schedule(self, count: int) -> None:
        if self.schedule + count > MAX_SCHEDULE_WORK:
            raise ValueError(f"schedule work exceeds preflight budget {MAX_SCHEDULE_WORK}")
        self.schedule += count

    def charge_spatial(self, count: int) -> None:
        if self.spatial + count > MAX_SPATIAL_WORK:
            raise ValueError(f"spatial work exceeds preflight budget {MAX_SPATIAL_WORK}")
        self.spatial += count

    def charge_longitudinal(self, count: int) -> None:
        if self.longitudinal + count > MAX_LONGITUDINAL_WORK:
            raise ValueError(f"longitudinal work exceeds preflight budget {MAX_LONGITUDINAL_WORK}")
        self.longitudinal += count


def _mapping(value: Any, name: str) -> Mapping[str, Any]:
    return _core.require_mapping(value, name)


def _sequence(value: Any, name: str) -> Sequence[Any]:
    return _core.require_sequence(value, name)


def _bounded_key_names(keys: Collection[str]) -> str:
    return _core.bounded_key_names(keys, sample_limit=DIAGNOSTIC_SAMPLE_LIMIT, token_bytes=160)


def _keys(value: Mapping[str, Any], *, required: set[str], name: str) -> None:
    missing = sorted(required - value.keys())
    if missing:
        raise ValueError(_truncate_utf8_bytes(f"{name} is missing required field(s): {', '.join(missing)}"))
    unknown = value.keys() - required
    if unknown:
        raise ValueError(_truncate_utf8_bytes(f"{name} has unknown field(s): {_bounded_key_names(unknown)}"))


def _text(value: Any, name: str, *, maximum: int = 200) -> str:
    return _core.require_text(value, name, maximum=maximum)


def _nullable_text(value: Any, name: str, *, maximum: int = 4000) -> str | None:
    return _core.require_nullable_text(value, name, maximum=maximum)


def _boolean(value: Any, name: str) -> bool:
    return _core.require_boolean(value, name)


def _nullable_boolean(value: Any, name: str) -> bool | None:
    return _core.require_nullable_boolean(value, name)


def _decimal(value: Any, name: str, *, nullable: bool = False, nonnegative: bool = False, positive: bool = False) -> Decimal | None:
    return _core.require_decimal(
        value, name, nullable=nullable, nonnegative=nonnegative, positive=positive,
        max_digits=MAX_DECIMAL_DIGITS, max_number=MAX_NATIVE_NUMBER,
    )


def _ratio(value: Any, name: str, *, nullable: bool = False) -> Decimal | None:
    return _core.require_fraction(
        value, name, nullable=nullable,
        max_digits=MAX_DECIMAL_DIGITS, max_number=MAX_NATIVE_NUMBER,
    )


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
    return _core.require_integer(
        value, name, nullable=nullable, positive=positive, max_number=MAX_NATIVE_NUMBER,
    )


def _json_exact_equal(left: Any, right: Any) -> bool:
    return _strict_json.json_exact_equal(left, right, max_nesting=MAX_JSON_NESTING)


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


def _quantile_levels(value: Any, name: str) -> list[Decimal]:
    raw = _sequence(value, name)
    if not raw or len(raw) > MAX_QUANTILE_LEVELS:
        raise ValueError(f"{name} must contain 1..{MAX_QUANTILE_LEVELS} entries")
    result = [_ratio(item, f"{name}[{index}]") for index, item in enumerate(raw)]
    if len(set(result)) != len(result):
        raise ValueError(f"{name} must contain unique exact levels")
    return sorted(result)


def _decimals(value: Any, name: str, *, maximum: int = MAX_QUANTILE_LEVELS) -> list[Decimal]:
    raw = _sequence(value, name)
    if len(raw) > maximum:
        raise ValueError(f"{name} exceeds {maximum} entries")
    return [_ratio(item, f"{name}[{index}]") for index, item in enumerate(raw)]


def _provenance(value: Any, name: str) -> dict[str, Any]:
    item = _mapping(value, name)
    _keys(item, required={"record_kind", "source_description", "source_locator"}, name=name)
    if item["record_kind"] not in ("measured", "synthetic", "derived", "model", "qc_only", "proxy", "inferred"):
        raise ValueError(f"{name}.record_kind must be measured, synthetic, derived, model, qc_only, proxy, or inferred")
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


def _bounded_json_loads(raw: bytes) -> Any:
    """Parse strict JSON iteratively via shared _strict_json bounded parser."""
    return _strict_json.parse_bounded_json(
        raw,
        label="delivery-coverage input",
        max_nesting=MAX_JSON_NESTING,
        max_nodes=MAX_JSON_NODES,
        max_key_chars=MAX_JSON_KEY_CHARS,
        max_string_chars=MAX_JSON_STRING_CHARS,
        max_int_digits=MAX_JSON_INTEGER_DIGITS,
        max_decimal_digits=MAX_DECIMAL_DIGITS,
        max_native_number=MAX_NATIVE_NUMBER,
        parse_mode="decimal",
    )


def load_delivery_cell_coverage_empirical_input(path: str | Path) -> dict[str, Any]:
    """Load bounded strict regular-file UTF-8 JSON with exact decimals/integers."""
    raw = _strict_json.read_regular_bounded(
        path,
        MAX_INPUT_BYTES,
        "delivery-coverage empirical input",
    )
    document = _bounded_json_loads(raw)
    if not isinstance(document, dict):
        raise ValueError("delivery-coverage empirical input must be a JSON object")
    return document


def _canonical_number(value: int | float | Decimal) -> str:
    if type(value) is bool:
        raise ValueError("booleans are not JSON numbers in canonical numeric fields")
    _decimal(value, "canonical number")
    return _strict_json.canonical_number(value)


class _CanonicalSizeWriter(_strict_json.CanonicalSizeWriter):
    """Exact canonical byte counter; avoids materializing the report before cap checks."""

    def __init__(self, limit: int) -> None:
        super().__init__(limit, ensure_ascii=False, label="delivery-coverage empirical report")


class _CanonicalWriter(_strict_json.CanonicalWriter):
    def __init__(self, limit: int | None) -> None:
        super().__init__(limit, ensure_ascii=False, label="delivery-coverage empirical report")


def _emit_canonical(value: Any, writer: _CanonicalWriter | _CanonicalSizeWriter) -> None:
    _strict_json.emit_canonical(value, writer, max_nesting=MAX_JSON_NESTING)


def _canonical_json(value: Any) -> bytes:
    return _strict_json.encode_canonical_json(
        value,
        max_nesting=MAX_JSON_NESTING,
        ensure_ascii=False,
        label="delivery-coverage empirical report",
    )


def _norm_component(raw: Any, name: str) -> dict[str, Any]:
    item = _mapping(raw, name)
    _keys(item, required={"component_id", "component_type", "identity", "version", "provenance", "description"}, name=name)
    if item["component_type"] not in COMPONENT_TYPES:
        raise ValueError(f"{name}.component_type is unsupported")
    return {
        "component_id": _text(item["component_id"], f"{name}.component_id"),
        "component_type": item["component_type"],
        "identity": _text(item["identity"], f"{name}.identity"),
        "version": _text(item["version"], f"{name}.version"),
        "provenance": _provenance(item["provenance"], f"{name}.provenance"),
        "description": _text(item["description"], f"{name}.description", maximum=4000),
    }


def _target_identity_fields(document: Mapping[str, Any]) -> dict[str, str]:
    return {
        "target_tissue_id": document["target_tissue_id"],
        "target_cell_type_id": document["target_cell_type_id"],
        "target_compartment_id": document["target_compartment_id"],
        "target_region_id": document["target_region_id"],
        "target_construct_id": document["target_construct_id"],
        "target_body_site_id": document["target_body_site_id"],
    }


def _species_model_branch_key(document: Mapping[str, Any]) -> str:
    return f"{document['species_id']}|{document['model_id']}|{document['branch_id']}"


def _normalized_identity_token(value: str) -> str:
    return value.strip().casefold()


def _forbidden_target_cell_identity_tokens(document: Mapping[str, Any]) -> set[str]:
    exposure = document["index_exposure"]
    raw_values: list[str] = [
        document["target_population_id"],
        exposure["exposure_id"],
        exposure["exposure_version"],
        exposure["product_mode"],
        exposure["editing_modality"],
        exposure["route"],
        exposure["dose_description"],
        exposure["description"],
        *exposure["target_locus_ids"],
    ]
    for key, component in sorted(exposure["component_set"].items()):
        raw_values.extend([
            key,
            component["component_id"],
            component["component_type"],
            component["identity"],
            component["version"],
            component["description"],
        ])
    return {
        normalized
        for value in raw_values
        if (normalized := _normalized_identity_token(value))
    }


def _norm_index_exposure(value: Any) -> dict[str, Any]:
    item = _mapping(value, "index_exposure")
    fields = {
        "exposure_id", "exposure_version", "product_mode", "editing_modality", "multiplex", "target_locus_ids",
        "component_set", "route", "dose_description", "administration_times", "primary_time", "time_origin_id",
        "provenance", "description",
    }
    _keys(item, required=fields, name="index_exposure")
    if item["product_mode"] not in PRODUCT_MODES:
        raise ValueError("index_exposure.product_mode is unsupported")
    if item["editing_modality"] not in EDITING_MODALITIES:
        raise ValueError("index_exposure.editing_modality is unsupported")
    multiplex = _boolean(item["multiplex"], "index_exposure.multiplex")
    target_loci = _ids(item["target_locus_ids"], "index_exposure.target_locus_ids", maximum=MAX_TARGET_LOCI)
    if multiplex and len(target_loci) < 2:
        raise ValueError("index_exposure multiplex requires at least two distinct target_locus_ids")
    if not multiplex and len(target_loci) != 1:
        raise ValueError("index_exposure non-multiplex scope requires exactly one target_locus_ids entry")
    raw_components = _mapping(item["component_set"], "index_exposure.component_set")
    if not raw_components or len(raw_components) > MAX_COMPONENT_SET:
        raise ValueError(f"index_exposure.component_set must contain 1..{MAX_COMPONENT_SET} components")
    component_set = {}
    for raw_key in sorted(raw_components):
        key = _text(raw_key, "index_exposure.component_set key", maximum=200)
        component_set[key] = _norm_component(raw_components[raw_key], f"index_exposure.component_set.{key}")
    component_types = {component["component_type"] for component in component_set.values()}
    if "formulation" not in component_types:
        raise ValueError("index_exposure requires a declared formulation component")
    if item["product_mode"] == "in_vivo_somatic_editing" and not component_types.intersection({"editor", "vector", "guide_rna"}):
        raise ValueError("in_vivo_somatic_editing requires editor, vector, or guide_rna component")
    if item["product_mode"] == "ex_vivo_modified_cell_recipient" and "cell_product" not in component_types:
        raise ValueError("ex_vivo_modified_cell_recipient requires a declared cell_product component")
    if item["product_mode"] == "vector_gene_therapy" and "vector" not in component_types:
        raise ValueError("vector_gene_therapy requires a declared vector component")
    administration_times = _times(item["administration_times"], "index_exposure.administration_times")
    if not administration_times:
        raise ValueError("index_exposure.administration_times must be nonempty")
    primary_time = _decimal(item["primary_time"], "index_exposure.primary_time", nonnegative=True)
    if primary_time < administration_times[0]:
        raise ValueError("index_exposure.primary_time must be at or after the first administration time")
    return {
        "exposure_id": _text(item["exposure_id"], "index_exposure.exposure_id"),
        "exposure_version": _text(item["exposure_version"], "index_exposure.exposure_version"),
        "product_mode": item["product_mode"],
        "editing_modality": item["editing_modality"],
        "multiplex": multiplex,
        "target_locus_ids": target_loci,
        "component_set": component_set,
        "component_keys": sorted(component_set),
        "route": _text(item["route"], "index_exposure.route", maximum=4000),
        "dose_description": _text(item["dose_description"], "index_exposure.dose_description", maximum=4000),
        "administration_times": administration_times,
        "primary_time": primary_time,
        "time_origin_id": _text(item["time_origin_id"], "index_exposure.time_origin_id"),
        "provenance": _provenance(item["provenance"], "index_exposure.provenance"),
        "description": _text(item["description"], "index_exposure.description", maximum=4000),
    }


def _norm_spatial_scope(value: Any) -> dict[str, Any]:
    raw = _mapping(value, "research_scope.spatial_scope")
    fields = {
        "region_ids", "minimum_region_fraction", "reported_quantile_levels", "coverage_denominator_definition",
        "rationale", "provenance",
    }
    _keys(raw, required=fields, name="research_scope.spatial_scope")
    minimum = _ratio(raw["minimum_region_fraction"], "research_scope.spatial_scope.minimum_region_fraction")
    if minimum <= 0:
        raise ValueError("research_scope.spatial_scope.minimum_region_fraction must be positive")
    return {
        "region_ids": _ids(raw["region_ids"], "research_scope.spatial_scope.region_ids", maximum=MAX_REGION_IDS),
        "minimum_region_fraction": minimum,
        "reported_quantile_levels": _quantile_levels(
            raw["reported_quantile_levels"], "research_scope.spatial_scope.reported_quantile_levels"
        ),
        "coverage_denominator_definition": _text(
            raw["coverage_denominator_definition"],
            "research_scope.spatial_scope.coverage_denominator_definition", maximum=4000,
        ),
        "rationale": _text(raw["rationale"], "research_scope.spatial_scope.rationale", maximum=4000),
        "provenance": _provenance(raw["provenance"], "research_scope.spatial_scope.provenance"),
    }


def _norm_control_scope(value: Any) -> dict[str, Any]:
    raw = _mapping(value, "research_scope.control_scope")
    if len(raw) > 64:
        raise ValueError("research_scope.control_scope exceeds 64 entries")
    result = {}
    for raw_kind in sorted(raw):
        kind = _text(raw_kind, "research_scope.control_scope key")
        if kind not in CONTROL_KINDS:
            raise ValueError(f"research_scope.control_scope.{kind} is unsupported")
        entry = _mapping(raw[raw_kind], f"research_scope.control_scope.{kind}")
        _keys(entry, required={"required", "rationale"}, name=f"research_scope.control_scope.{kind}")
        result[kind] = {
            "required": _boolean(entry["required"], f"research_scope.control_scope.{kind}.required"),
            "rationale": _text(entry["rationale"], f"research_scope.control_scope.{kind}.rationale", maximum=4000),
        }
    return result


def _norm_research_scope(value: Any) -> dict[str, Any]:
    item = _mapping(value, "research_scope")
    fields = {
        "description", "rationale", "domain_applicability", "control_scope", "spatial_scope", "provenance",
    }
    _keys(item, required=fields, name="research_scope")
    domain_raw = _mapping(item["domain_applicability"], "research_scope.domain_applicability")
    if set(domain_raw.keys()) != set(DOMAIN_CODES):
        raise ValueError("research_scope.domain_applicability must declare exactly D1 through D6")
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
    return {
        "description": _text(item["description"], "research_scope.description", maximum=4000),
        "rationale": _text(item["rationale"], "research_scope.rationale", maximum=4000),
        "domain_applicability": domain_applicability,
        "control_scope": _norm_control_scope(item["control_scope"]),
        "spatial_scope": _norm_spatial_scope(item["spatial_scope"]),
        "provenance": _provenance(item["provenance"], "research_scope.provenance"),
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
        if item[field] not in DESIGN_REPORTING_STATUSES:
            raise ValueError(f"design_reporting.{field} must be declared_complete or incomplete")
    return {
        "sample_size_rationale_status": item["sample_size_rationale_status"],
        "sample_size_rationale": _text(item["sample_size_rationale"], "design_reporting.sample_size_rationale", maximum=4000),
        "allocation_reporting_status": item["allocation_reporting_status"],
        "allocation_reporting": _text(item["allocation_reporting"], "design_reporting.allocation_reporting", maximum=4000),
        "blinding_reporting_status": item["blinding_reporting_status"],
        "blinding_reporting": _text(item["blinding_reporting"], "design_reporting.blinding_reporting", maximum=4000),
        "independent_unit_floor_rationale": _text(
            item["independent_unit_floor_rationale"], "design_reporting.independent_unit_floor_rationale", maximum=4000
        ),
        "provenance": _provenance(item["provenance"], "design_reporting.provenance"),
    }


def _norm_observational_design(value: Any) -> dict[str, Any] | None:
    if value is None:
        return None
    item = _mapping(value, "observational_design")
    fields = {
        "design_type", "exposure_observed", "time_zero_aligned", "followup_aligned", "comparator_definition",
        "index_definition", "calendar_time_handling", "confounding_control_assessed", "confounding_method",
        "provenance", "description",
    }
    _keys(item, required=fields, name="observational_design")
    if item["design_type"] not in OBSERVATIONAL_DESIGN_TYPES:
        raise ValueError("observational_design.design_type is unsupported")
    return {
        "design_type": item["design_type"],
        "exposure_observed": _boolean(item["exposure_observed"], "observational_design.exposure_observed"),
        "time_zero_aligned": _boolean(item["time_zero_aligned"], "observational_design.time_zero_aligned"),
        "followup_aligned": _boolean(item["followup_aligned"], "observational_design.followup_aligned"),
        "comparator_definition": _text(
            item["comparator_definition"], "observational_design.comparator_definition", maximum=4000
        ),
        "index_definition": _text(item["index_definition"], "observational_design.index_definition", maximum=4000),
        "calendar_time_handling": _text(
            item["calendar_time_handling"], "observational_design.calendar_time_handling", maximum=4000
        ),
        "confounding_control_assessed": _boolean(
            item["confounding_control_assessed"], "observational_design.confounding_control_assessed"
        ),
        "confounding_method": _text(item["confounding_method"], "observational_design.confounding_method", maximum=4000),
        "provenance": _provenance(item["provenance"], "observational_design.provenance"),
        "description": _text(item["description"], "observational_design.description", maximum=4000),
    }


def _norm_longitudinal_design(value: Any) -> dict[str, Any] | None:
    if value is None:
        return None
    item = _mapping(value, "longitudinal_design")
    fields = {
        "design_id", "primary_time", "followup_times", "withdrawal_time", "turnover_times", "redose_times",
        "substrate_transition_times", "common_followup_rationale", "phase_applicability", "provenance", "description",
    }
    _keys(item, required=fields, name="longitudinal_design")
    raw_applicability = _mapping(
        item["phase_applicability"], "longitudinal_design.phase_applicability"
    )
    if set(raw_applicability.keys()) != set(D6_PHASE_APPLICABILITY_KEYS):
        raise ValueError(
            "longitudinal_design.phase_applicability must declare exactly followup, withdrawal, turnover, redose, and substrate_transition"
        )
    phase_applicability = {}
    for phase in sorted(D6_PHASE_APPLICABILITY_KEYS):
        entry_name = f"longitudinal_design.phase_applicability.{phase}"
        entry = _mapping(raw_applicability[phase], entry_name)
        _keys(entry, required={"applicable", "rationale"}, name=entry_name)
        phase_applicability[phase] = {
            "applicable": _boolean(entry["applicable"], f"{entry_name}.applicable"),
            "rationale": _text(entry["rationale"], f"{entry_name}.rationale", maximum=4000),
        }
    return {
        "design_id": _text(item["design_id"], "longitudinal_design.design_id"),
        "primary_time": _decimal(item["primary_time"], "longitudinal_design.primary_time", nonnegative=True),
        "followup_times": _times(item["followup_times"], "longitudinal_design.followup_times"),
        "withdrawal_time": _decimal(
            item["withdrawal_time"], "longitudinal_design.withdrawal_time", nullable=True, nonnegative=True
        ),
        "turnover_times": _times(item["turnover_times"], "longitudinal_design.turnover_times"),
        "redose_times": _times(item["redose_times"], "longitudinal_design.redose_times"),
        "substrate_transition_times": _times(
            item["substrate_transition_times"], "longitudinal_design.substrate_transition_times"
        ),
        "common_followup_rationale": _text(
            item["common_followup_rationale"], "longitudinal_design.common_followup_rationale", maximum=4000
        ),
        "phase_applicability": phase_applicability,
        "provenance": _provenance(item["provenance"], "longitudinal_design.provenance"),
        "description": _text(item["description"], "longitudinal_design.description", maximum=4000),
    }


def _norm_strata(value: Any) -> list[dict[str, Any]]:
    records = []
    fields = {
        "stratum_id", "cohort_id", "species_id", "model_id", "branch_id", "target_tissue_id",
        "target_cell_type_id", "target_compartment_id", "target_region_id", "target_construct_id",
        "target_body_site_id", "sex", "age_or_stage", "setting", "provenance", "description",
    }
    for index, item in enumerate(_registry(value, "strata", "stratum_id", MAX_STRATA)):
        name = f"strata[{index}]"
        _keys(item, required=fields, name=name)
        records.append({
            "stratum_id": item["stratum_id"],
            "cohort_id": _text(item["cohort_id"], f"{name}.cohort_id"),
            "species_id": _text(item["species_id"], f"{name}.species_id"),
            "model_id": _text(item["model_id"], f"{name}.model_id"),
            "branch_id": _text(item["branch_id"], f"{name}.branch_id"),
            "target_tissue_id": _text(item["target_tissue_id"], f"{name}.target_tissue_id"),
            "target_cell_type_id": _text(item["target_cell_type_id"], f"{name}.target_cell_type_id"),
            "target_compartment_id": _text(item["target_compartment_id"], f"{name}.target_compartment_id"),
            "target_region_id": _text(item["target_region_id"], f"{name}.target_region_id"),
            "target_construct_id": _text(item["target_construct_id"], f"{name}.target_construct_id"),
            "target_body_site_id": _text(item["target_body_site_id"], f"{name}.target_body_site_id"),
            "sex": _text(item["sex"], f"{name}.sex"),
            "age_or_stage": _text(item["age_or_stage"], f"{name}.age_or_stage"),
            "setting": _text(item["setting"], f"{name}.setting"),
            "provenance": _provenance(item["provenance"], f"{name}.provenance"),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        })
    records.sort(key=lambda entry: entry["stratum_id"])
    return records


def _norm_exclusion_entries(value: Any, name: str) -> list[dict[str, str]]:
    raw = _sequence(value, name)
    if len(raw) > MAX_UNITS:
        raise ValueError(f"{name} exceeds {MAX_UNITS} entries")
    entries = []
    seen = set()
    for index, item_raw in enumerate(raw):
        entry_name = f"{name}[{index}]"
        item = _mapping(item_raw, entry_name)
        _keys(item, required={"unit_id", "reason"}, name=entry_name)
        unit_id = _text(item["unit_id"], f"{entry_name}.unit_id")
        if unit_id in seen:
            raise ValueError(f"{name} contains duplicate unit_id {unit_id}")
        seen.add(unit_id)
        entries.append({"unit_id": unit_id, "reason": _text(item["reason"], f"{entry_name}.reason", maximum=4000)})
    return sorted(entries, key=lambda entry: entry["unit_id"])


def _norm_arms(value: Any) -> list[dict[str, Any]]:
    records = []
    fields = {
        "arm_id", "stratum_id", "cohort_id", "exposure_group", "control_kind", "component_keys",
        "allocation_basis", "randomization_declared", "allocation_blinding_declared", "rationale",
        "enrolled_unit_ids", "allocated_unit_ids", "excluded", "unknown_analysis_unit_ids", "analyzed_unit_ids",
        "provenance", "description",
    }
    for index, item in enumerate(_registry(value, "arms", "arm_id", MAX_ARMS)):
        name = f"arms[{index}]"
        _keys(item, required=fields, name=name)
        if item["exposure_group"] not in ("treated", "control"):
            raise ValueError(f"{name}.exposure_group must be treated or control")
        control_kind = item["control_kind"]
        if control_kind is not None and control_kind not in CONTROL_KINDS:
            raise ValueError(f"{name}.control_kind is unsupported")
        if item["allocation_basis"] not in ALLOCATION_BASES:
            raise ValueError(f"{name}.allocation_basis is unsupported")
        records.append({
            "arm_id": item["arm_id"],
            "stratum_id": _text(item["stratum_id"], f"{name}.stratum_id"),
            "cohort_id": _text(item["cohort_id"], f"{name}.cohort_id"),
            "exposure_group": item["exposure_group"],
            "control_kind": control_kind,
            "component_keys": _ids(item["component_keys"], f"{name}.component_keys", maximum=MAX_COMPONENT_SET),
            "allocation_basis": item["allocation_basis"],
            "randomization_declared": _boolean(item["randomization_declared"], f"{name}.randomization_declared"),
            "allocation_blinding_declared": _boolean(
                item["allocation_blinding_declared"], f"{name}.allocation_blinding_declared"
            ),
            "rationale": _text(item["rationale"], f"{name}.rationale", maximum=4000),
            "enrolled_unit_ids": _ids(item["enrolled_unit_ids"], f"{name}.enrolled_unit_ids", maximum=MAX_UNITS),
            "allocated_unit_ids": _ids(item["allocated_unit_ids"], f"{name}.allocated_unit_ids", maximum=MAX_UNITS),
            "excluded": _norm_exclusion_entries(item["excluded"], f"{name}.excluded"),
            "unknown_analysis_unit_ids": _ids(
                item["unknown_analysis_unit_ids"], f"{name}.unknown_analysis_unit_ids", maximum=MAX_UNITS
            ),
            "analyzed_unit_ids": _ids(item["analyzed_unit_ids"], f"{name}.analyzed_unit_ids", maximum=MAX_UNITS),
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
        if item["component_kind"] == "other" and not clusters:
            raise ValueError(f"{name}.clusters_units must fail closed as true for other")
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
        "followup_disposition", "followup_exit_time", "followup_exit_reason", "provenance", "description",
    }
    for index, item in enumerate(_registry(value, "units", "unit_id", MAX_UNITS)):
        name = f"units[{index}]"
        _keys(item, required=fields, name=name)
        if item["followup_disposition"] not in FOLLOWUP_DISPOSITIONS:
            raise ValueError(f"{name}.followup_disposition is unsupported")
        records.append({
            "unit_id": item["unit_id"],
            "stratum_id": _text(item["stratum_id"], f"{name}.stratum_id"),
            "cohort_id": _text(item["cohort_id"], f"{name}.cohort_id"),
            "time_origin_id": _text(item["time_origin_id"], f"{name}.time_origin_id"),
            "assignment_component_ids": _ids(
                item["assignment_component_ids"], f"{name}.assignment_component_ids", maximum=MAX_ASSIGNMENT_COMPONENTS
            ),
            "followup_disposition": item["followup_disposition"],
            "followup_exit_time": _decimal(
                item["followup_exit_time"], f"{name}.followup_exit_time", nullable=True, nonnegative=True
            ),
            "followup_exit_reason": _nullable_text(
                item["followup_exit_reason"], f"{name}.followup_exit_reason", maximum=4000
            ),
            "provenance": _provenance(item["provenance"], f"{name}.provenance"),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        })
    records.sort(key=lambda entry: entry["unit_id"])
    return records


def _norm_requirements(value: Any) -> list[dict[str, Any]]:
    records = []
    fields = {
        "requirement_id", "domain", "role", "arm_id", "stratum_id", "cohort_id", "assay_id",
        "native_unit", "schedule", "provenance", "description",
    }
    for index, item in enumerate(_registry(value, "requirements", "requirement_id", MAX_REQUIREMENTS)):
        name = f"requirements[{index}]"
        _keys(item, required=fields, name=name)
        if item["domain"] not in EMPIRICAL_DOMAINS:
            raise ValueError(f"{name}.domain is unsupported")
        if item["role"] not in ALL_ROLES[item["domain"]]:
            raise ValueError(f"{name}.role is not a typed role for {item['domain']}")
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
                raise ValueError(
                    _truncate_utf8_bytes(
                        f"{name}.schedule has duplicate exact time {_compact_diagnostic_decimal(time)}"
                    )
                )
            seen_times.add(time)
            if entry["phase"] not in PHASES:
                raise ValueError(f"{s_name}.phase is unsupported")
            schedule.append({"time": time, "phase": entry["phase"]})
        schedule.sort(key=lambda entry: entry["time"])
        records.append({
            "requirement_id": item["requirement_id"],
            "domain": item["domain"],
            "role": item["role"],
            "arm_id": _text(item["arm_id"], f"{name}.arm_id"),
            "stratum_id": _text(item["stratum_id"], f"{name}.stratum_id"),
            "cohort_id": _text(item["cohort_id"], f"{name}.cohort_id"),
            "assay_id": _text(item["assay_id"], f"{name}.assay_id"),
            "native_unit": _text(item["native_unit"], f"{name}.native_unit"),
            "schedule": schedule,
            "provenance": _provenance(item["provenance"], f"{name}.provenance"),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        })
    records.sort(key=lambda entry: entry["requirement_id"])
    return records


def _norm_assays(value: Any) -> list[dict[str, Any]]:
    records = []
    fields = {
        "assay_id", "endpoint_kind", "measurement_class", "system_context", "post_administration_in_vivo",
        "matrix", "cellular_resolution", "method_class", "measurement_target", "callability_declared",
        "callable_fraction", "batch_id", "lod", "loq", "sensitivity_declared", "qualified",
        "validated_equivalent_declared", "validated_equivalent_justification", "unit", "quantitative",
        "qc_profile", "provenance", "direct_empirical", "direct_measurement", "description",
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
        if item["cellular_resolution"] not in CELLULAR_RESOLUTIONS:
            raise ValueError(f"{name}.cellular_resolution is unsupported")
        if item["method_class"] not in METHOD_CLASSES:
            raise ValueError(f"{name}.method_class is unsupported")
        if item["measurement_target"] not in MEASUREMENT_TARGETS:
            raise ValueError(f"{name}.measurement_target is unsupported")
        if item["qc_profile"] not in QC_PROFILE_COMPONENTS:
            raise ValueError(f"{name}.qc_profile is unsupported")
        lod = _decimal(item["lod"], f"{name}.lod", nullable=True, positive=True)
        loq = _decimal(item["loq"], f"{name}.loq", nullable=True, positive=True)
        if lod is not None and loq is not None and loq < lod:
            raise ValueError(f"{name}.loq must not be below lod")
        records.append({
            "assay_id": item["assay_id"],
            "endpoint_kind": item["endpoint_kind"],
            "measurement_class": item["measurement_class"],
            "system_context": item["system_context"],
            "post_administration_in_vivo": _boolean(
                item["post_administration_in_vivo"], f"{name}.post_administration_in_vivo"
            ),
            "matrix": item["matrix"],
            "cellular_resolution": item["cellular_resolution"],
            "method_class": item["method_class"],
            "measurement_target": item["measurement_target"],
            "callability_declared": _boolean(item["callability_declared"], f"{name}.callability_declared"),
            "callable_fraction": _ratio(item["callable_fraction"], f"{name}.callable_fraction", nullable=True),
            "batch_id": _text(item["batch_id"], f"{name}.batch_id"),
            "lod": lod,
            "loq": loq,
            "sensitivity_declared": _boolean(item["sensitivity_declared"], f"{name}.sensitivity_declared"),
            "qualified": _boolean(item["qualified"], f"{name}.qualified"),
            "validated_equivalent_declared": _boolean(
                item["validated_equivalent_declared"], f"{name}.validated_equivalent_declared"
            ),
            "validated_equivalent_justification": _nullable_text(
                item["validated_equivalent_justification"], f"{name}.validated_equivalent_justification", maximum=4000
            ),
            "unit": _text(item["unit"], f"{name}.unit"),
            "quantitative": _boolean(item["quantitative"], f"{name}.quantitative"),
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
        if item["status"] not in QC_STATUSES:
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


_OBSERVATION_FIELDS = {
    "observation_id", "domain", "role", "requirement_id", "assay_id", "arm_id", "stratum_id", "cohort_id",
    "unit_id", "time_origin_id", "scheduled_time", "actual_time", "phase", "status", "status_reason",
    "detection_status", "native_value", "native_text", "native_unit", "lod", "loq",
    "technical_artifact_kind", "technical_artifact_count",
    "species_model_branch_identity", "target_population_id", "target_cell_identity",
    "target_cell_identity_basis", "ploidy_context", "cell_cycle_context",
    "editor_component_signature", "vector_component_signature", "guide_component_signature",
    "product_component_signature", "formulation_component_signature", "route",
    "target_tissue_id", "target_cell_type_id", "target_compartment_id", "target_region_id",
    "target_construct_id", "target_body_site_id", "administration_times_mirror", "nested_sampling_declared",
    "target_count", "reached_count", "paired_comparator_arm_id",
    "intended_edited_count", "monoallelic_intended_count", "biallelic_intended_count", "allele_state_declared",
    "intended_genotype_basis",
    "partition_target_count", "partition_edited_count", "partition_reached_count", "partition_unedited_count",
    "partition_bystander_count", "partition_indel_count", "partition_ambiguous_count",
    "partition_monoallelic_intended_count", "partition_biallelic_intended_count", "partition_allele_state_declared",
    "repair_policy",
    "region_id", "region_target_count", "region_coverage_count", "region_coverage_fraction",
    "observed_minimum_fraction", "quantile_values", "scope_region_ids", "regional_pattern", "affected_region_ids",
    "coverage_target_count", "coverage_cell_count", "editor_persistence_state", "vector_persistence_state",
    "allele_persistence_state", "coverage_durability_state", "persistence_evidence_basis",
    "followup_disposition_observed", "provenance", "direct_empirical", "direct_measurement", "description",
}
_OBSERVATION_ENUMS = {
    "target_cell_identity_basis": TARGET_CELL_IDENTITY_BASES,
    "ploidy_context": PLOIDY_CONTEXTS,
    "intended_genotype_basis": INTENDED_GENOTYPE_BASES,
    "repair_policy": REPAIR_POLICIES,
    "regional_pattern": REGIONAL_PATTERNS,
    "editor_persistence_state": PERSISTENCE_STATES,
    "vector_persistence_state": PERSISTENCE_STATES,
    "allele_persistence_state": PERSISTENCE_STATES,
    "coverage_durability_state": COVERAGE_DURABILITY_STATES,
    "persistence_evidence_basis": PERSISTENCE_EVIDENCE_BASES,
    "followup_disposition_observed": FOLLOWUP_DISPOSITIONS | {"not_applicable"},
}


def _norm_observations(value: Any) -> list[dict[str, Any]]:
    records = []
    per_unit: dict[str, int] = {}
    for index, item in enumerate(_registry(value, "observations", "observation_id", MAX_OBSERVATIONS)):
        name = f"observations[{index}]"
        _keys(item, required=_OBSERVATION_FIELDS, name=name)
        if item["domain"] not in EMPIRICAL_DOMAINS:
            raise ValueError(f"{name}.domain is unsupported")
        if item["role"] not in ALL_ROLES[item["domain"]]:
            raise ValueError(f"{name}.role is not a typed role for {item['domain']}")
        if item["status"] not in OBSERVATION_STATUSES or item["detection_status"] not in DETECTION_STATUSES:
            raise ValueError(f"{name} has an unsupported status/detection_status")
        if item["phase"] not in PHASES:
            raise ValueError(f"{name}.phase is unsupported")
        if item["technical_artifact_kind"] not in TECHNICAL_ARTIFACT_KINDS:
            raise ValueError(f"{name}.technical_artifact_kind is unsupported")
        for field, allowed in _OBSERVATION_ENUMS.items():
            if item[field] not in allowed:
                raise ValueError(f"{name}.{field} is unsupported")
        unit_id = _text(item["unit_id"], f"{name}.unit_id")
        per_unit[unit_id] = per_unit.get(unit_id, 0) + 1
        if per_unit[unit_id] > MAX_OBSERVATIONS_PER_UNIT:
            raise ValueError(f"observations for unit {unit_id} exceed {MAX_OBSERVATIONS_PER_UNIT}")
        records.append({
            "observation_id": item["observation_id"],
            "domain": item["domain"],
            "role": item["role"],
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
            "native_unit": _text(item["native_unit"], f"{name}.native_unit"),
            "lod": _decimal(item["lod"], f"{name}.lod", nullable=True, positive=True),
            "loq": _decimal(item["loq"], f"{name}.loq", nullable=True, positive=True),
            "technical_artifact_kind": item["technical_artifact_kind"],
            "technical_artifact_count": _integer(
                item["technical_artifact_count"], f"{name}.technical_artifact_count"
            ),
            "species_model_branch_identity": _nullable_text(
                item["species_model_branch_identity"], f"{name}.species_model_branch_identity"
            ),
            "target_population_id": _nullable_text(item["target_population_id"], f"{name}.target_population_id"),
            "target_cell_identity": _nullable_text(item["target_cell_identity"], f"{name}.target_cell_identity"),
            "target_cell_identity_basis": item["target_cell_identity_basis"],
            "ploidy_context": item["ploidy_context"],
            "cell_cycle_context": _nullable_text(item["cell_cycle_context"], f"{name}.cell_cycle_context", maximum=4000),
            "editor_component_signature": _nullable_text(
                item["editor_component_signature"], f"{name}.editor_component_signature", maximum=4000
            ),
            "vector_component_signature": _nullable_text(
                item["vector_component_signature"], f"{name}.vector_component_signature", maximum=4000
            ),
            "guide_component_signature": _nullable_text(
                item["guide_component_signature"], f"{name}.guide_component_signature", maximum=4000
            ),
            "product_component_signature": _nullable_text(
                item["product_component_signature"], f"{name}.product_component_signature", maximum=4000
            ),
            "formulation_component_signature": _nullable_text(
                item["formulation_component_signature"], f"{name}.formulation_component_signature", maximum=4000
            ),
            "route": _nullable_text(item["route"], f"{name}.route", maximum=4000),
            "target_tissue_id": _nullable_text(item["target_tissue_id"], f"{name}.target_tissue_id"),
            "target_cell_type_id": _nullable_text(item["target_cell_type_id"], f"{name}.target_cell_type_id"),
            "target_compartment_id": _nullable_text(item["target_compartment_id"], f"{name}.target_compartment_id"),
            "target_region_id": _nullable_text(item["target_region_id"], f"{name}.target_region_id"),
            "target_construct_id": _nullable_text(item["target_construct_id"], f"{name}.target_construct_id"),
            "target_body_site_id": _nullable_text(item["target_body_site_id"], f"{name}.target_body_site_id"),
            "administration_times_mirror": _times(
                item["administration_times_mirror"], f"{name}.administration_times_mirror"
            ),
            "nested_sampling_declared": _nullable_boolean(
                item["nested_sampling_declared"], f"{name}.nested_sampling_declared"
            ),
            "target_count": _integer(item["target_count"], f"{name}.target_count", nullable=True, positive=True),
            "reached_count": _integer(item["reached_count"], f"{name}.reached_count", nullable=True),
            "paired_comparator_arm_id": _nullable_text(
                item["paired_comparator_arm_id"], f"{name}.paired_comparator_arm_id"
            ),
            "intended_edited_count": _integer(
                item["intended_edited_count"], f"{name}.intended_edited_count", nullable=True
            ),
            "monoallelic_intended_count": _integer(
                item["monoallelic_intended_count"], f"{name}.monoallelic_intended_count", nullable=True
            ),
            "biallelic_intended_count": _integer(
                item["biallelic_intended_count"], f"{name}.biallelic_intended_count", nullable=True
            ),
            "allele_state_declared": _nullable_boolean(item["allele_state_declared"], f"{name}.allele_state_declared"),
            "intended_genotype_basis": item["intended_genotype_basis"],
            "partition_target_count": _integer(
                item["partition_target_count"], f"{name}.partition_target_count", nullable=True, positive=True
            ),
            "partition_edited_count": _integer(
                item["partition_edited_count"], f"{name}.partition_edited_count", nullable=True
            ),
            "partition_reached_count": _integer(
                item["partition_reached_count"], f"{name}.partition_reached_count", nullable=True
            ),
            "partition_unedited_count": _integer(
                item["partition_unedited_count"], f"{name}.partition_unedited_count", nullable=True
            ),
            "partition_bystander_count": _integer(
                item["partition_bystander_count"], f"{name}.partition_bystander_count", nullable=True
            ),
            "partition_indel_count": _integer(
                item["partition_indel_count"], f"{name}.partition_indel_count", nullable=True
            ),
            "partition_ambiguous_count": _integer(
                item["partition_ambiguous_count"], f"{name}.partition_ambiguous_count", nullable=True
            ),
            "partition_monoallelic_intended_count": _integer(
                item["partition_monoallelic_intended_count"],
                f"{name}.partition_monoallelic_intended_count", nullable=True,
            ),
            "partition_biallelic_intended_count": _integer(
                item["partition_biallelic_intended_count"],
                f"{name}.partition_biallelic_intended_count", nullable=True,
            ),
            "partition_allele_state_declared": _nullable_boolean(
                item["partition_allele_state_declared"], f"{name}.partition_allele_state_declared"
            ),
            "repair_policy": item["repair_policy"],
            "region_id": _nullable_text(item["region_id"], f"{name}.region_id"),
            "region_target_count": _integer(
                item["region_target_count"], f"{name}.region_target_count", nullable=True, positive=True
            ),
            "region_coverage_count": _integer(
                item["region_coverage_count"], f"{name}.region_coverage_count", nullable=True
            ),
            "region_coverage_fraction": _ratio(
                item["region_coverage_fraction"], f"{name}.region_coverage_fraction", nullable=True
            ),
            "observed_minimum_fraction": _ratio(
                item["observed_minimum_fraction"], f"{name}.observed_minimum_fraction", nullable=True
            ),
            "quantile_values": sorted(_decimals(item["quantile_values"], f"{name}.quantile_values")),
            "scope_region_ids": _ids(
                item["scope_region_ids"], f"{name}.scope_region_ids", maximum=MAX_REGION_IDS
            ),
            "regional_pattern": item["regional_pattern"],
            "affected_region_ids": _ids(
                item["affected_region_ids"], f"{name}.affected_region_ids", maximum=MAX_REGION_IDS
            ),
            "coverage_target_count": _integer(
                item["coverage_target_count"], f"{name}.coverage_target_count", nullable=True, positive=True
            ),
            "coverage_cell_count": _integer(
                item["coverage_cell_count"], f"{name}.coverage_cell_count", nullable=True
            ),
            "editor_persistence_state": item["editor_persistence_state"],
            "vector_persistence_state": item["vector_persistence_state"],
            "allele_persistence_state": item["allele_persistence_state"],
            "coverage_durability_state": item["coverage_durability_state"],
            "persistence_evidence_basis": item["persistence_evidence_basis"],
            "followup_disposition_observed": item["followup_disposition_observed"],
            "provenance": _provenance(item["provenance"], f"{name}.provenance"),
            **_direct_flags(item, name),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        })
    records.sort(key=lambda entry: entry["observation_id"])
    return records


def _norm_inventory_records(value: Any) -> list[dict[str, Any]]:
    records = []
    fields = {"inventory_id", "context", "description", "provenance"}
    for index, item in enumerate(_registry(value, "inventory_records", "inventory_id", MAX_INVENTORY_RECORDS)):
        name = f"inventory_records[{index}]"
        _keys(item, required=fields, name=name)
        if item["context"] not in SYSTEM_CONTEXTS:
            raise ValueError(f"{name}.context is unsupported")
        records.append({
            "inventory_id": item["inventory_id"],
            "context": item["context"],
            "description": _text(item["description"], f"{name}.description", maximum=4000),
            "provenance": _provenance(item["provenance"], f"{name}.provenance"),
        })
    records.sort(key=lambda entry: entry["inventory_id"])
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
        if item["status"] not in LEDGER_STATUSES:
            raise ValueError(f"{name}.status is unsupported")
        result[key] = {
            "status": item["status"],
            "provenance": _provenance(item["provenance"], f"{name}.provenance"),
            "requirements_prespecified": _boolean(
                item["requirements_prespecified"], f"{name}.requirements_prespecified"
            ),
            "arm_ids": _ids(item["arm_ids"], f"{name}.arm_ids", maximum=MAX_ARMS),
            "stratum_ids": _ids(item["stratum_ids"], f"{name}.stratum_ids", maximum=MAX_STRATA),
            "required_requirement_ids": _ids(
                item["required_requirement_ids"], f"{name}.required_requirement_ids", maximum=MAX_REQUIREMENTS
            ),
            "limitations": _text(item["limitations"], f"{name}.limitations", maximum=4000),
        }
    return result


REGISTRY_NAMES = (
    "strata", "arms", "assignment_components", "units", "requirements", "assays",
    "qc_records", "observations", "inventory_records",
)
EXPECTED_MEASUREMENT_TARGET = {
    "scope_identity": "scope_identity",
    "cell_reach": "target_cell_reach",
    "assay_qualification": "assay_qualification",
    "cell_reach_denominator": "target_cell_reach",
    "cell_intended_edit": "cell_intended_edit",
    "allele_state": "cell_intended_edit",
    "proxy_exclusion": "cell_intended_edit",
    "cell_partition": "cell_partition",
    "allele_partition": "cell_partition",
    "detection_visibility": "cell_partition",
    "partition_policy": "cell_partition",
    "regional_coverage": "regional_coverage",
    "regional_quantiles": "regional_coverage",
    "heterogeneity": "regional_coverage",
    "region_binding": "regional_coverage",
    "longitudinal_coverage": "longitudinal_coverage",
    "longitudinal_transition": "longitudinal_coverage",
    "completion_attrition": "longitudinal_coverage",
    "persistence_distinction": "longitudinal_coverage",
}
CELL_COUNT_OR_QUANTITATIVE_ENDPOINT_KINDS = CELL_COUNT_ENDPOINT_KINDS | QUANTITATIVE_ENDPOINT_KINDS
ALLOWED_METHODS_BY_ENDPOINT_KIND = {
    **{kind: D2_METHODS for kind, roles in ROLE_BY_ENDPOINT_KIND.items() if roles[0] == D2},
    **{kind: D3_METHODS for kind, roles in ROLE_BY_ENDPOINT_KIND.items() if roles[0] == D3},
    **{kind: D4_METHODS for kind, roles in ROLE_BY_ENDPOINT_KIND.items() if roles[0] == D4},
    **{kind: D5_METHODS for kind, roles in ROLE_BY_ENDPOINT_KIND.items() if roles[0] == D5},
    **{kind: D6_METHODS for kind, roles in ROLE_BY_ENDPOINT_KIND.items() if roles[0] == D6},
}
DIRECT_RESOLUTION_REQUIRED_ENDPOINT_KINDS = (
    CELL_COUNT_OR_QUANTITATIVE_ENDPOINT_KINDS
    | {
        "assay_qualification", "partition_policy", "heterogeneity", "region_binding",
        "completion_attrition", "persistence_distinction",
    }
)
D1_REQUIRED_SCHEDULE = [{"time": Decimal(0), "phase": "baseline"}]


def _compact_diagnostic_token(value: str) -> str:
    return _strict_json.compact_diagnostic_token(value, max_bytes=160)


def _compact_diagnostic_decimal(value: Decimal) -> str:
    sign, digits, exponent = value.as_tuple()
    prefix = "-" if sign else ""
    digit_count = len(digits)
    adjusted = exponent + digit_count - 1
    head_digits = digits[:19]
    head_text = "".join(str(digit) for digit in head_digits)
    if digit_count > len(head_digits):
        return f"{prefix}{head_text[0]}.{head_text[1:]}...e{adjusted:+d}"
    if exponent == 0:
        return f"{prefix}{head_text}"
    if exponent < 0 and adjusted >= -6:
        fractional = -exponent
        if digit_count > fractional:
            point = digit_count - fractional
            return f"{prefix}{head_text[:point]}.{head_text[point:]}"
        return f"{prefix}0.{'0' * (fractional - digit_count)}{head_text}"
    mantissa = head_text if len(head_text) == 1 else f"{head_text[0]}.{head_text[1:]}"
    return f"{prefix}{mantissa}E{adjusted:+d}"


def _compact_diagnostic_item(
    value: Any, *, token_bytes: int = 160, split_composite: bool = False,
) -> str:
    if isinstance(value, Decimal):
        return _compact_diagnostic_decimal(value)
    if isinstance(value, str):
        return repr(_strict_json.compact_diagnostic_token(value, max_bytes=token_bytes))
    if isinstance(value, tuple):
        per_elem = (
            max(16, (token_bytes - 4 * len(value)) // max(1, len(value)))
            if split_composite
            else token_bytes
        )
        return "(" + ", ".join(_compact_diagnostic_item(item, token_bytes=per_elem, split_composite=split_composite) for item in value) + ")"
    if isinstance(value, list):
        per_elem = (
            max(16, (token_bytes - 4 * len(value)) // max(1, len(value)))
            if split_composite
            else token_bytes
        )
        return "[" + ", ".join(_compact_diagnostic_item(item, token_bytes=per_elem, split_composite=split_composite) for item in value) + "]"
    return repr(_strict_json.compact_diagnostic_token(repr(value), max_bytes=token_bytes))


def _compact_diagnostic_collection(
    values: Collection[Any], *, limit: int = DIAGNOSTIC_SAMPLE_LIMIT, max_total_bytes: int = 560,
) -> str:
    total = len(values)
    if not total:
        return "[]"
    sampled = heapq.nsmallest(limit, values)
    omitted = total - len(sampled)
    suffix = f" ({total} total, {omitted} omitted)" if omitted else ""
    rendered = f"[{', '.join(_compact_diagnostic_item(value) for value in sampled)}]{suffix}"
    if len(rendered.encode("utf-8")) > max_total_bytes:
        budget = max(24, (max_total_bytes - len(suffix.encode("utf-8")) - 4 * len(sampled)) // len(sampled))
        rendered = (
            f"[{', '.join(_compact_diagnostic_item(value, token_bytes=budget, split_composite=True) for value in sampled)}]{suffix}"
        )
    return rendered


def _index_records(records: Sequence[Mapping[str, Any]], id_field: str) -> dict[str, Mapping[str, Any]]:
    return {record[id_field]: record for record in records}


def _validate_global_ids(registries: Mapping[str, Any]) -> None:
    id_fields = {
        "strata": "stratum_id",
        "arms": "arm_id",
        "assignment_components": "component_id",
        "units": "unit_id",
        "requirements": "requirement_id",
        "assays": "assay_id",
        "qc_records": "qc_id",
        "observations": "observation_id",
        "inventory_records": "inventory_id",
    }
    seen: dict[str, str] = {}
    for registry, id_field in id_fields.items():
        for item in registries[registry]:
            identifier = item[id_field]
            if identifier in seen:
                raise ValueError(
                    f"globally duplicate record ID {identifier} across {seen[identifier]} and {registry}"
                )
            seen[identifier] = registry
    exposure_id = registries["index_exposure"]["exposure_id"]
    if exposure_id in seen:
        raise ValueError(
            f"globally duplicate record ID {exposure_id} across index_exposure and {seen[exposure_id]}"
        )
    seen[exposure_id] = "index_exposure"
    for key, component in registries["index_exposure"]["component_set"].items():
        identifier = component["component_id"]
        if identifier in seen:
            raise ValueError(
                f"globally duplicate record ID {identifier} across index_exposure.component_set.{key} and {seen[identifier]}"
            )
        seen[identifier] = f"index_exposure.component_set.{key}"


def _allowed_component_kinds(model_class: str) -> frozenset[str]:
    if model_class == "animal":
        return ANIMAL_COMPONENT_KINDS
    if model_class == "human":
        return HUMAN_COMPONENT_KINDS
    if model_class == "ex_vivo":
        return EX_VIVO_COMPONENT_KINDS
    return COMPONENT_KINDS


def _allowed_control_kinds(model_class: str, design_class: str) -> frozenset[str]:
    if design_class == "human_observational":
        return OBSERVATIONAL_CONTROL_KINDS
    if model_class == "animal":
        return ANIMAL_CONTROL_KINDS
    if model_class == "human":
        return HUMAN_CONTROL_KINDS
    if model_class == "ex_vivo":
        return EX_VIVO_CONTROL_KINDS
    return CONTROL_KINDS


def _allowed_matrices(model_class: str, design_class: str) -> frozenset[str]:
    if design_class == "human_observational" or model_class == "human":
        return frozenset({"tissue", "organ_tissue", "blood", "clinical_record", "other_in_vivo"})
    if model_class == "animal":
        return frozenset({"tissue", "organ_tissue", "blood", "other_in_vivo"})
    if model_class == "ex_vivo":
        return frozenset({"cell_product", "tissue", "organ_tissue", "blood", "other_ex_vivo"})
    return frozenset({"other_non_native"})


def _validate_design_identity(
    document: Mapping[str, Any], registries: Mapping[str, Any], budget: _WorkBudget,
) -> None:
    validation_work = 3 * sum(len(registries[name]) for name in REGISTRY_NAMES)
    budget.charge_index(validation_work)
    units = _index_records(registries["units"], "unit_id")
    arms_by_id = _index_records(registries["arms"], "arm_id")
    requirements_by_id = _index_records(registries["requirements"], "requirement_id")
    assays_by_id = _index_records(registries["assays"], "assay_id")
    model_class = document["model_class"]
    design_class = document["design_class"]
    if model_class not in MODEL_CLASSES or design_class not in DESIGN_CLASSES:
        raise ValueError("model_class/design_class must be declared model and design identities")
    if design_class not in MODEL_DESIGN_CLASSES[model_class]:
        raise ValueError(f"model_class {model_class} and design_class {design_class} are inconsistent")
    unit_kind = document["unit_kind"]
    if unit_kind not in UNIT_KINDS:
        raise ValueError("unit_kind is unsupported")
    if model_class in REQUIRED_UNIT_KIND and unit_kind != REQUIRED_UNIT_KIND[model_class]:
        raise ValueError(f"{model_class} native scope requires unit_kind={REQUIRED_UNIT_KIND[model_class]}")
    observational = registries["observational_design"]
    if design_class == "human_observational":
        if observational is None:
            raise ValueError("human observational design requires an explicit observational_design declaration")
    elif observational is not None:
        raise ValueError("observational_design belongs only to human_observational scope")
    strata = _index_records(registries["strata"], "stratum_id")
    root_target_fields = _target_identity_fields(document)
    root_branch_key = _species_model_branch_key(document)
    for stratum in registries["strata"]:
        if (
            stratum["species_id"] != document["species_id"]
            or stratum["model_id"] != document["model_id"]
            or stratum["branch_id"] != document["branch_id"]
            or any(stratum[key] != value for key, value in root_target_fields.items())
        ):
            raise ValueError(
                f"stratum {stratum['stratum_id']} crosses species/model/branch/target tissue/cell/compartment/region/construct/body-site identity; no cross-scope transfer is allowed"
            )
    allowed_components = _allowed_component_kinds(model_class)
    for component in registries["assignment_components"]:
        if component["component_kind"] not in allowed_components:
            raise ValueError(
                f"{model_class} {design_class} scope cannot declare {component['component_kind']} assignment component"
            )
    for unit in registries["units"]:
        if unit["stratum_id"] not in strata:
            raise ValueError(f"unit {unit['unit_id']} has an orphan stratum")
        stratum = strata[unit["stratum_id"]]
        if unit["cohort_id"] != stratum["cohort_id"]:
            raise ValueError(f"unit {unit['unit_id']} cohort does not match its stratum")
        if unit["time_origin_id"] != document["time_origin_id"]:
            raise ValueError(f"unit {unit['unit_id']} time_origin_id does not match the report time origin")
        if not unit["assignment_component_ids"]:
            raise ValueError(f"unit {unit['unit_id']} requires at least one assignment/cluster component")
    components = _index_records(registries["assignment_components"], "component_id")
    for unit in registries["units"]:
        for component_id in unit["assignment_component_ids"]:
            if component_id not in components:
                raise ValueError(
                    f"unit {unit['unit_id']} references orphan assignment component {component_id}"
                )
    component_keys = registries["index_exposure"]["component_keys"]
    allowed_control = _allowed_control_kinds(model_class, design_class)
    for arm in registries["arms"]:
        arm_id = arm["arm_id"]
        if arm["stratum_id"] not in strata:
            raise ValueError(f"arm {arm_id} has an orphan stratum")
        stratum = strata[arm["stratum_id"]]
        if arm["cohort_id"] != stratum["cohort_id"]:
            raise ValueError(f"arm {arm_id} cohort does not match its stratum")
        if not set(arm["component_keys"]).issubset(component_keys):
            raise ValueError(f"arm {arm_id} references an orphan index_exposure component key")
        if arm["exposure_group"] == "treated":
            if arm["component_keys"] != component_keys:
                raise ValueError(
                    f"treated arm {arm_id} component_keys must equal the declared index_exposure component set"
                )
            if arm["control_kind"] is not None:
                raise ValueError(f"treated arm {arm_id} cannot carry a control_kind")
        else:
            if arm["control_kind"] is None:
                raise ValueError(f"control arm {arm_id} requires a control_kind")
            if arm["control_kind"] not in allowed_control:
                raise ValueError(
                    f"{model_class} {design_class} arm {arm_id} cannot declare control kind {arm['control_kind']}"
                )
        if design_class == "human_observational":
            if arm["allocation_basis"] != "observed_exposure":
                raise ValueError(
                    f"human observational arm {arm_id} must use observed_exposure; assigned treatment cannot be relabeled observational"
                )
            if arm["randomization_declared"]:
                raise ValueError(f"human observational arm {arm_id} cannot invent randomization")
        elif design_class in NATIVE_DESIGN_CLASSES:
            if arm["allocation_basis"] != "researcher_assigned":
                raise ValueError(
                    f"native experimental arm {arm_id} must use researcher_assigned allocation"
                )
        arm_unit_ids = sorted(
            set(arm["enrolled_unit_ids"]) | set(arm["allocated_unit_ids"])
            | set(arm["unknown_analysis_unit_ids"]) | set(arm["analyzed_unit_ids"])
            | {entry["unit_id"] for entry in arm["excluded"]}
        )
        orphan_units = []
        for unit_id in arm_unit_ids:
            unit = units.get(unit_id)
            if unit is None:
                orphan_units.append(unit_id)
            elif unit["stratum_id"] != arm["stratum_id"]:
                raise ValueError(f"arm {arm_id} unit {unit_id} crosses stratum scope")
        if orphan_units:
            raise ValueError(
                f"arm {arm_id} references orphan unit {_compact_diagnostic_token(orphan_units[0])}"
            )
    allocated_arms: dict[str, list[str]] = {}
    for arm in registries["arms"]:
        for unit_id in arm["allocated_unit_ids"]:
            allocated_arms.setdefault(unit_id, []).append(arm["arm_id"])
    for unit_id, arm_ids in sorted(allocated_arms.items()):
        if len(arm_ids) > 1:
            raise ValueError(
                f"unit {unit_id} is allocated to multiple arms {_compact_diagnostic_collection(arm_ids)}"
            )
    for requirement in registries["requirements"]:
        arm = arms_by_id.get(requirement["arm_id"])
        if arm is None:
            raise ValueError(f"requirement {requirement['requirement_id']} has an orphan arm")
        if requirement["stratum_id"] not in strata or requirement["stratum_id"] != arm["stratum_id"]:
            raise ValueError(f"requirement {requirement['requirement_id']} stratum does not match its arm")
        if (
            requirement["cohort_id"] != arm["cohort_id"]
            or requirement["cohort_id"] != strata[requirement["stratum_id"]]["cohort_id"]
        ):
            raise ValueError(f"requirement {requirement['requirement_id']} cohort does not match arm/stratum")
        if requirement["assay_id"] not in assays_by_id:
            raise ValueError(f"requirement {requirement['requirement_id']} has an orphan assay")
    requirement_ids = set(requirements_by_id)
    assay_ids = set(assays_by_id)
    arm_ids = set(arms_by_id)
    stratum_ids = set(strata)
    for qc in registries["qc_records"]:
        if qc["requirement_id"] not in requirement_ids or qc["assay_id"] not in assay_ids:
            raise ValueError(f"QC {qc['qc_id']} has an orphan requirement/assay")
    for observation in registries["observations"]:
        requirement = requirements_by_id.get(observation["requirement_id"])
        assay = assays_by_id.get(observation["assay_id"])
        unit = units.get(observation["unit_id"])
        if requirement is None or assay is None or unit is None:
            raise ValueError(
                f"observation {observation['observation_id']} has an orphan requirement/assay/unit"
            )
        if observation["domain"] != requirement["domain"]:
            raise ValueError(f"observation {observation['observation_id']} crosses domain scope")
        if observation["role"] != requirement["role"]:
            raise ValueError(f"observation {observation['observation_id']} role does not match its requirement role")
        if (
            observation["arm_id"] != requirement["arm_id"]
            or observation["stratum_id"] != requirement["stratum_id"]
            or observation["cohort_id"] != requirement["cohort_id"]
        ):
            raise ValueError(
                f"observation {observation['observation_id']} crosses arm/stratum/cohort scope"
            )
        if unit["stratum_id"] != observation["stratum_id"] or unit["cohort_id"] != observation["cohort_id"]:
            raise ValueError(
                f"observation {observation['observation_id']} unit crosses stratum/cohort scope"
            )
        if observation["time_origin_id"] != document["time_origin_id"]:
            raise ValueError(
                f"observation {observation['observation_id']} time_origin_id does not match the report time origin"
            )
        if observation["species_model_branch_identity"] is None or observation["species_model_branch_identity"] != root_branch_key:
            # Scope identity is checked as a blocking issue in D1 and mirrored on every record.
            pass
    applicability = document["research_scope"]["domain_applicability"]
    for code, scope in applicability.items():
        if not set(scope["arm_ids"]).issubset(arm_ids) or not set(scope["stratum_ids"]).issubset(stratum_ids):
            raise ValueError(
                f"research_scope.domain_applicability.{code} contains an orphan arm or stratum"
            )
    for domain, key in DOMAIN_LEDGER_KEYS.items():
        entry = registries["evidence_ledger"][key]
        if not set(entry["arm_ids"]).issubset(arm_ids) or not set(entry["stratum_ids"]).issubset(stratum_ids):
            raise ValueError(f"evidence_ledger.{key} contains an orphan arm or stratum")
        if not set(entry["required_requirement_ids"]).issubset(requirement_ids):
            raise ValueError(f"evidence_ledger.{key} contains an orphan requirement")
    if not _provenance_is_measured(document):
        pass


def _provenance_is_measured(record: Mapping[str, Any]) -> bool:
    return record.get("provenance", {}).get("record_kind") == "measured"


def _charge_work(
    document: Mapping[str, Any], registries: Mapping[str, Any], budget: _WorkBudget,
) -> None:
    arms_by_id = _index_records(registries["arms"], "arm_id")
    region_count = len(document["research_scope"]["spatial_scope"]["region_ids"])
    for domain in EMPIRICAL_DOMAINS:
        budget.charge_candidates(domain, len(DOMAIN_ROLES[domain]) * len(registries["arms"]))
    for requirement in registries["requirements"]:
        arm = arms_by_id[requirement["arm_id"]]
        unit_count = len(arm["analyzed_unit_ids"])
        spatial_slots = (
            unit_count * max(1, region_count)
            if requirement["domain"] == D5 and requirement["role"] == "per_region_compartment_niche_construct_coverage"
            else unit_count
        )
        budget.charge_required(requirement["domain"], len(requirement["schedule"]) * spatial_slots)
        budget.charge_schedule(len(requirement["schedule"]))
        budget.charge_common(spatial_slots)
        if requirement["domain"] == D5:
            budget.charge_spatial(len(requirement["schedule"]) * spatial_slots)
        if requirement["domain"] == D6:
            budget.charge_longitudinal(len(requirement["schedule"]) * spatial_slots)
    analyzed_loop_work = sum(len(arm["analyzed_unit_ids"]) for arm in registries["arms"])
    for requirement in registries["requirements"]:
        arm = arms_by_id[requirement["arm_id"]]
        analyzed_loop_work += len(arm["analyzed_unit_ids"]) * max(1, len(requirement["schedule"]))
    budget.charge_analyzed_units(analyzed_loop_work)
    spatial_observation_work = sum(
        1 for observation in registries["observations"] if observation["domain"] == D5
    )
    budget.charge_spatial(spatial_observation_work)
    longitudinal_observation_work = sum(
        1 for observation in registries["observations"] if observation["domain"] == D6
    )
    budget.charge_longitudinal(longitudinal_observation_work)


def _build_indexes(registries: Mapping[str, Any], budget: _WorkBudget) -> dict[str, Any]:
    total = sum(len(registries[name]) for name in REGISTRY_NAMES)
    budget.charge_index(total)
    requirements_by_id = _index_records(registries["requirements"], "requirement_id")
    observations_by_key: dict[tuple[str, str, Decimal, str | None], list[Mapping[str, Any]]] = {}
    for record in registries["observations"]:
        requirement = requirements_by_id[record["requirement_id"]]
        region_key = (
            record["region_id"]
            if requirement["domain"] == D5
            and requirement["role"] == "per_region_compartment_niche_construct_coverage"
            else None
        )
        key = (record["requirement_id"], record["unit_id"], record["scheduled_time"], region_key)
        observations_by_key.setdefault(key, []).append(record)
    analyzed_unit_sets = {
        arm["arm_id"]: frozenset(arm["analyzed_unit_ids"])
        for arm in registries["arms"]
    }
    schedule_sets = {
        requirement["requirement_id"]: frozenset(
            (entry["time"], entry["phase"]) for entry in requirement["schedule"]
        )
        for requirement in registries["requirements"]
    }
    arm_component_signatures = {
        arm["arm_id"]: _component_signatures_for_keys(registries["index_exposure"], arm["component_keys"])
        for arm in registries["arms"]
    }
    return {
        "strata": _index_records(registries["strata"], "stratum_id"),
        "arms": _index_records(registries["arms"], "arm_id"),
        "assignment_components": _index_records(registries["assignment_components"], "component_id"),
        "units": _index_records(registries["units"], "unit_id"),
        "requirements": requirements_by_id,
        "assays": _index_records(registries["assays"], "assay_id"),
        "observations": _index_records(registries["observations"], "observation_id"),
        "observations_by_key": observations_by_key,
        "analyzed_unit_sets": analyzed_unit_sets,
        "schedule_sets": schedule_sets,
        "arm_component_signatures": arm_component_signatures,
    }


def _independence_accounting(registries: Mapping[str, Any], budget: _WorkBudget) -> dict[str, Any]:
    units = _index_records(registries["units"], "unit_id")
    components = _index_records(registries["assignment_components"], "component_id")
    work = 0
    for unit in registries["units"]:
        work += 1 + len(unit["assignment_component_ids"])
    for arm in registries["arms"]:
        component_incidences = sum(
            len(units[unit_id]["assignment_component_ids"]) for unit_id in arm["allocated_unit_ids"]
        )
        analyzed_component_incidences = sum(
            len(units[unit_id]["assignment_component_ids"]) for unit_id in arm["analyzed_unit_ids"]
        )
        work += (
            2 + 2 * len(arm["allocated_unit_ids"]) + 2 * len(arm["analyzed_unit_ids"])
            + component_incidences + analyzed_component_incidences
        )
    budget.charge_graph(work)
    by_arm = []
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
        allocated_clusters = sorted({mapping[unit_id] for unit_id in allocated})
        analyzed_clusters = sorted(
            {mapping.get(unit_id, f"cluster:{unit_id}") for unit_id in arm["analyzed_unit_ids"]}
        )
        by_arm.append({
            "arm_id": arm["arm_id"],
            "stratum_id": arm["stratum_id"],
            "cohort_id": arm["cohort_id"],
            "allocated_unit_ids": allocated,
            "allocated_n": len(allocated),
            "allocated_independent_component_ids": allocated_clusters,
            "allocated_independent_component_n": len(allocated_clusters),
            "analyzed_unit_ids": list(arm["analyzed_unit_ids"]),
            "analyzed_n": len(arm["analyzed_unit_ids"]),
            "analyzed_independent_component_ids": analyzed_clusters,
            "analyzed_independent_component_n": len(analyzed_clusters),
            "unit_cluster_ids": {
                unit_id: mapping.get(unit_id, f"cluster:{unit_id}")
                for unit_id in sorted(set(allocated) | set(arm["analyzed_unit_ids"]))
            },
            "independent_unit_floor": 2,
            "completeness_floor_is_not_power": True,
        })
    return {
        "by_arm": by_arm,
        "cluster_by_arm": {row["arm_id"]: row["unit_cluster_ids"] for row in by_arm},
        "graph_work_charged": work,
    }


def _allocation_conservation_row(arm: Mapping[str, Any]) -> dict[str, Any]:
    enrolled = set(arm["enrolled_unit_ids"])
    allocated = set(arm["allocated_unit_ids"])
    excluded_ids = {item["unit_id"] for item in arm["excluded"]}
    analyzed = set(arm["analyzed_unit_ids"])
    unknown = set(arm["unknown_analysis_unit_ids"])
    not_allocated = sorted(enrolled - allocated)
    excluded_subset = excluded_ids <= allocated
    analyzed_subset = analyzed <= allocated - excluded_ids
    unknown_subset = unknown <= allocated - excluded_ids - analyzed
    disjoint = (
        not (analyzed & excluded_ids) and not (analyzed & unknown) and not (excluded_ids & unknown)
    )
    partition = (
        excluded_subset and analyzed_subset and unknown_subset and disjoint
        and analyzed | excluded_ids | unknown == allocated
    )
    return {
        "arm_id": arm["arm_id"],
        "stratum_id": arm["stratum_id"],
        "cohort_id": arm["cohort_id"],
        "exposure_group": arm["exposure_group"],
        "control_kind": arm["control_kind"],
        "component_keys": arm["component_keys"],
        "enrolled_unit_ids": sorted(enrolled),
        "enrolled_n": len(enrolled),
        "allocated_unit_ids": sorted(allocated),
        "allocated_n": len(allocated),
        "not_allocated_unit_ids": not_allocated,
        "not_allocated_n": len(not_allocated),
        "excluded_entries": arm["excluded"],
        "excluded_unit_ids": sorted(excluded_ids),
        "excluded_n": len(excluded_ids),
        "unknown_analysis_unit_ids": sorted(unknown),
        "unknown_analysis_n": len(unknown),
        "analyzed_unit_ids": sorted(analyzed),
        "analyzed_n": len(analyzed),
        "allocation_partition_conservation": partition,
        "enrollment_allocation_conservation": enrolled == allocated,
        "baseline_denominator_preserved": sorted(enrolled) == sorted(allocated),
    }


def _add_context_provenance_issues(
    document: Mapping[str, Any], registries: Mapping[str, Any], issues: _Issues,
) -> None:
    def require_measured(record: Mapping[str, Any], label: str) -> None:
        if not _provenance_is_measured(record):
            issues.add(
                "nonmeasured_provenance",
                f"{label} provenance is not measured; declared measured evidence cannot be laundered.",
            )

    if not _provenance_is_measured(document):
        issues.add(
            "nonmeasured_provenance",
            "dataset provenance is not measured; declared measured evidence cannot be laundered.",
        )
    require_measured(document["index_exposure"], "index_exposure")
    require_measured(document["research_scope"], "research_scope")
    require_measured(document["research_scope"]["spatial_scope"], "research_scope.spatial_scope")
    require_measured(document["design_reporting"], "design_reporting")
    if document["observational_design"] is not None:
        require_measured(document["observational_design"], "observational_design")
    if document["longitudinal_design"] is not None:
        require_measured(document["longitudinal_design"], "longitudinal_design")
    for key, component in sorted(document["index_exposure"]["component_set"].items()):
        require_measured(component, f"index_exposure.component_set.{key}")
    for stratum in registries["strata"]:
        require_measured(stratum, f"stratum {_compact_diagnostic_token(stratum['stratum_id'])}")
    for arm in registries["arms"]:
        require_measured(arm, f"arm {_compact_diagnostic_token(arm['arm_id'])}")
    for component in registries["assignment_components"]:
        require_measured(
            component, f"assignment component {_compact_diagnostic_token(component['component_id'])}"
        )
    for unit in registries["units"]:
        require_measured(unit, f"unit {_compact_diagnostic_token(unit['unit_id'])}")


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
            issues.append(
                ("qc_scope_mismatch", f"QC {qc['qc_id']} does not mirror requirement/assay/arm/stratum/cohort identity.")
            )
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
            issues.append(
                ("invalid_qc", f"{label} component {component} QC lacks direct measured provenance/flags.")
            )
    return issues


def _qc_issue_map(registries: Mapping[str, Any], budget: _WorkBudget) -> dict[str, list[tuple[str, str]]]:
    budget.charge_index(len(registries["requirements"]) + len(registries["qc_records"]) + len(registries["assays"]))
    assays = _index_records(registries["assays"], "assay_id")
    qc_by_requirement: dict[str, list[Mapping[str, Any]]] = {}
    for qc in registries["qc_records"]:
        qc_by_requirement.setdefault(qc["requirement_id"], []).append(qc)
    result = {}
    for requirement in registries["requirements"]:
        result[requirement["requirement_id"]] = _qc_issues_for_requirement(
            requirement, assays[requirement["assay_id"]], qc_by_requirement.get(requirement["requirement_id"], [])
        )
    return result


def _assay_issues(assay: Mapping[str, Any], document: Mapping[str, Any]) -> list[tuple[str, str]]:
    issues: list[tuple[str, str]] = []
    label = f"Assay {assay['assay_id']}"
    kind = assay["endpoint_kind"]
    model_class = document["model_class"]
    design_class = document["design_class"]
    if not _provenance_is_measured(assay):
        issues.append(("nonmeasured_provenance", f"{label} provenance is not measured."))
    if not assay["direct_empirical"] or not assay["direct_measurement"]:
        issues.append(("non_direct_measurement", f"{label} lacks direct empirical/measurement flags."))
    if assay["qc_profile"] != QC_PROFILE_BY_ENDPOINT_KIND[kind]:
        issues.append(
            ("qc_profile_mismatch", f"{label} QC profile {assay['qc_profile']} does not match endpoint kind {kind}.")
        )
    if assay["measurement_class"] != EXPECTED_MEASUREMENT_CLASS[kind]:
        issues.append(
            (
                "measurement_class_mismatch",
                f"{label} measurement_class {assay['measurement_class']} does not match endpoint kind {kind}.",
            )
        )
    if assay["quantitative"] != (kind in QUANTITATIVE_ENDPOINT_KINDS):
        issues.append(
            (
                "quantitative_identity_mismatch",
                f"{label} quantitative flag does not match endpoint kind {kind}.",
            )
        )
    if model_class in NATIVE_MODEL_CLASSES and design_class in NATIVE_DESIGN_CLASSES:
        if model_class == "ex_vivo":
            if assay["system_context"] not in {"ex_vivo_product", "in_vivo"}:
                issues.append(
                    (
                        "non_native_system_context",
                        f"{label} ex-vivo native assay requires ex_vivo_product or in_vivo system_context.",
                    )
                )
            if assay["system_context"] == "in_vivo" and not assay["post_administration_in_vivo"]:
                issues.append(
                    (
                        "recipient_requires_post_administration_in_vivo",
                        f"{label} in_vivo recipient assay requires post_administration_in_vivo=true.",
                    )
                )
            if assay["system_context"] == "ex_vivo_product" and assay["post_administration_in_vivo"]:
                issues.append(
                    (
                        "ex_vivo_product_post_administration_conflict",
                        f"{label} ex_vivo_product assay cannot claim post_administration_in_vivo=true.",
                    )
                )
        else:
            if assay["system_context"] != "in_vivo":
                issues.append(
                    (
                        "non_native_system_context",
                        f"{label} system_context {assay['system_context']} cannot satisfy native eligible gates.",
                    )
                )
            if not assay["post_administration_in_vivo"]:
                issues.append(
                    (
                        "recipient_requires_post_administration_in_vivo",
                        f"{label} lacks actual post-administration in-vivo evidence.",
                    )
                )
    else:
        if assay["system_context"] not in {"organoid", "cell_line", "in_silico", "model_only", "other_non_native"}:
            issues.append(
                (
                    "non_native_system_context",
                    f"{label} non-native model/design requires a non-native system_context.",
                )
            )
    allowed_matrices = _allowed_matrices(model_class, design_class)
    if assay["matrix"] not in allowed_matrices:
        issues.append(
            (
                "matrix_model_mismatch",
                f"{label} matrix {assay['matrix']} is incompatible with {model_class} {design_class}.",
            )
        )
    if model_class == "ex_vivo" and assay["system_context"] == "ex_vivo_product":
        if assay["matrix"] not in {"cell_product", "other_ex_vivo"}:
            issues.append(
                ("ex_vivo_product_matrix_mismatch", f"{label} ex_vivo_product assay requires a cell-product/ex-vivo matrix.")
            )
    if model_class == "ex_vivo" and assay["system_context"] == "in_vivo":
        if assay["matrix"] not in {"tissue", "organ_tissue", "blood", "other_in_vivo"}:
            issues.append(
                ("ex_vivo_recipient_matrix_mismatch", f"{label} in_vivo recipient assay requires an in-vivo matrix.")
            )
    if not assay["qualified"]:
        issues.append(("assay_not_qualified", f"{label} must declare a qualified method."))
    qc_components = QC_PROFILE_COMPONENTS.get(assay["qc_profile"], frozenset())
    if "sensitivity_lod" in qc_components:
        if not assay["sensitivity_declared"] or assay["lod"] is None:
            issues.append(
                ("assay_sensitivity_lod_missing", f"{label} requires declared sensitivity and a numeric LOD.")
            )
    if kind == "assay_qualification":
        if not assay["sensitivity_declared"] or assay["lod"] is None or assay["loq"] is None:
            issues.append(
                (
                    "d2_assay_qualification_sensitivity_loq_missing",
                    f"{label} D2 assay qualification requires declared sensitivity plus numeric LOD and LOQ.",
                )
            )
    if "callability_batch" in qc_components:
        if not assay["callability_declared"] or assay["callable_fraction"] is None or assay["callable_fraction"] <= 0:
            issues.append(
                ("assay_callability_missing", f"{label} requires declared positive callable_fraction and callability_declared.")
            )
    if assay["measurement_target"] != EXPECTED_MEASUREMENT_TARGET[kind]:
        issues.append(
            (
                "measurement_target_mismatch",
                f"{label} measurement_target {assay['measurement_target']} does not match endpoint kind {kind}.",
            )
        )
    allowed_methods = ALLOWED_METHODS_BY_ENDPOINT_KIND.get(kind)
    if allowed_methods is not None and assay["method_class"] not in allowed_methods:
        issues.append(
            (
                "assay_method_incompatible",
                f"{label} method_class {assay['method_class']} is incompatible with endpoint kind {kind}.",
            )
        )
    if kind in {"scope_identity", "assay_qualification"}:
        # Scope/qualification assays are categorical and are not bulk proxies.
        if assay["cellular_resolution"] in {"bulk", "bulk_reporter", "tissue_concentration", "nominal_dose"}:
            issues.append(
                (
                    "bulk_proxy_not_direct",
                    f"{label} categorical scope/qualification assay cannot be declared as a bulk proxy.",
                )
            )
    elif kind in DIRECT_RESOLUTION_REQUIRED_ENDPOINT_KINDS or kind in CELL_COUNT_ENDPOINT_KINDS:
        allowed_resolutions = (
            CELL_RESOLVED_D3 if kind in {"cell_intended_edit", "allele_state", "proxy_exclusion"} else CELL_RESOLVED_DIRECT
        )
        if assay["cellular_resolution"] not in allowed_resolutions:
            issues.append(
                (
                    "cell_resolved_resolution_required",
                    f"{label} requires direct cell-resolved resolution {sorted(allowed_resolutions)}, not {assay['cellular_resolution']}.",
                )
            )
    if kind in {"cell_intended_edit", "allele_state", "proxy_exclusion"}:
        validated_method = assay["method_class"] == "validated_equivalent_cell_assay"
        validated_resolution = assay["cellular_resolution"] == "cell_resolved_validated_equivalent"
        if assay["validated_equivalent_declared"] != (validated_method or validated_resolution):
            issues.append(
                (
                    "validated_equivalent_declaration_mismatch",
                    f"{label} validated_equivalent_declared must match validated-equivalent method/resolution.",
                )
            )
        if assay["validated_equivalent_declared"] and not (
            assay["validated_equivalent_justification"] is not None
            and assay["validated_equivalent_justification"].strip()
        ):
            issues.append(
                (
                    "validated_equivalent_justification_missing",
                    f"{label} validated-equivalent assay requires a declared justification.",
                )
            )
    else:
        if assay["validated_equivalent_declared"] or assay["validated_equivalent_justification"] is not None:
            issues.append(
                (
                    "validated_equivalent_not_applicable",
                    f"{label} validated-equivalent declaration belongs only to D3 intended-edit assays.",
                )
            )
    if kind in {
        "cell_intended_edit", "allele_state", "proxy_exclusion",
        "cell_partition", "allele_partition", "detection_visibility",
    }:
        method = assay["method_class"]
        resolution = assay["cellular_resolution"]
        compatible_resolutions = {
            "single_nucleus_genotyping": frozenset({"single_nucleus"}),
            "single_cell_genotyping": frozenset({"single_cell", "cell_resolved"}),
            "cell_resolved_genotyping": frozenset({"single_cell", "cell_resolved"}),
            "validated_equivalent_cell_assay": frozenset({"cell_resolved_validated_equivalent"}),
        }.get(method)
        if compatible_resolutions is not None and resolution not in compatible_resolutions:
            issues.append(
                (
                    "assay_method_resolution_mismatch",
                    f"{label} method_class {method} requires compatible cellular_resolution "
                    f"{sorted(compatible_resolutions)}, not {resolution}.",
                )
            )
    return issues


def _longitudinal_clock_entries(document: Mapping[str, Any]) -> tuple[list[dict[str, Any]] | None, dict[str, Any] | None]:
    design = document["longitudinal_design"]
    if design is None:
        return None, None
    clock = [{"time": design["primary_time"], "phase": "primary"}]
    for entry in design["followup_times"]:
        clock.append({"time": entry, "phase": "followup"})
    if design["withdrawal_time"] is not None:
        clock.append({"time": design["withdrawal_time"], "phase": "withdrawal"})
    for entry in design["turnover_times"]:
        clock.append({"time": entry, "phase": "turnover"})
    for entry in design["redose_times"]:
        clock.append({"time": entry, "phase": "redose"})
    for entry in design["substrate_transition_times"]:
        clock.append({"time": entry, "phase": "substrate_transition"})
    clock.sort(key=lambda item: item["time"])
    by_phase: dict[str, list[dict[str, Any]]] = {}
    for item in clock:
        by_phase.setdefault(item["phase"], []).append(item)
    return clock, by_phase


def _d6_expected_schedule(document: Mapping[str, Any], role: str) -> list[dict[str, Any]] | None:
    design = document["longitudinal_design"]
    if design is None:
        return None
    full_clock, _ = _longitudinal_clock_entries(document)
    assert full_clock is not None
    if role == "primary_and_followup_coverage":
        allowed_phases = {"primary", "followup", "withdrawal"}
        return [entry for entry in full_clock if entry["phase"] in allowed_phases]
    if role == "withdrawal_turnover_redose_transitions":
        allowed_phases = {"withdrawal", "turnover", "redose", "substrate_transition"}
        return [entry for entry in full_clock if entry["phase"] in allowed_phases]
    return full_clock


def _requirement_schedule_issues(
    requirement: Mapping[str, Any], document: Mapping[str, Any],
) -> list[tuple[str, str]]:
    issues: list[tuple[str, str]] = []
    label = f"Requirement {requirement['requirement_id']}"
    domain = requirement["domain"]
    schedule = requirement["schedule"]
    if domain == D1:
        if schedule != D1_REQUIRED_SCHEDULE:
            issues.append(
                ("d1_baseline_schedule_invalid", f"{label} D1 baseline scope role requires exactly one baseline entry at exact time 0.")
            )
    elif domain in {D2, D3, D4, D5}:
        expected_time = document["index_exposure"]["primary_time"]
        expected = [{"time": expected_time, "phase": "primary"}]
        if schedule != expected:
            issues.append(
                (
                    "primary_schedule_invalid",
                    f"{label} requires exactly one primary entry at the declared primary_time.",
                )
            )
    elif domain == D6:
        if document["longitudinal_design"] is None:
            issues.append(
                ("missing_longitudinal_design", f"{label} D6 requires an explicit longitudinal_design.")
            )
        else:
            expected = _d6_expected_schedule(document, requirement["role"])
            if expected is not None and schedule != expected:
                issues.append(
                    (
                        "d6_schedule_invalid",
                        f"{label} D6 {requirement['role']} schedule must exactly match the declared primary/followup/withdrawal/turnover/redose/substrate-transition clock.",
                    )
                )
    return issues


def _requirement_base_issues(
    requirement: Mapping[str, Any], assay: Mapping[str, Any], document: Mapping[str, Any],
    qc_issues: Sequence[tuple[str, str]],
) -> list[tuple[str, str]]:
    issues = list(qc_issues) + _assay_issues(assay, document) + _requirement_schedule_issues(requirement, document)
    label = f"Requirement {requirement['requirement_id']}"
    if not _provenance_is_measured(requirement):
        issues.append(("nonmeasured_provenance", f"{label} provenance is not measured."))
    if requirement["native_unit"] != assay["unit"]:
        issues.append(("native_unit_mismatch", f"{label} native_unit does not match assay unit."))
    expected_kind = ROLE_ENDPOINT_KIND[requirement["domain"]][requirement["role"]]
    if assay["endpoint_kind"] != expected_kind:
        issues.append(
            ("endpoint_identity_mismatch", f"{label} role requires {expected_kind}, not {assay['endpoint_kind']}.")
        )
    domain = requirement["domain"]
    role = requirement["role"]
    if document["model_class"] == "ex_vivo":
        if domain in EX_VIVO_PRODUCT_DOMAINS:
            if assay["system_context"] != "ex_vivo_product":
                issues.append((
                    "ex_vivo_product_chain_mismatch",
                    f"{label} ex-vivo {domain.split('.')[0]} requires ex_vivo_product system_context, not {assay['system_context']}.",
                ))
        elif domain in EX_VIVO_RECIPIENT_DOMAINS:
            if assay["system_context"] != "in_vivo" or not assay["post_administration_in_vivo"]:
                issues.append((
                    "ex_vivo_recipient_chain_mismatch",
                    f"{label} ex-vivo {domain.split('.')[0]} requires in_vivo post-administration recipient evidence.",
                ))
    if domain == D1:
        if assay["endpoint_kind"] != "scope_identity":
            issues.append(("d1_endpoint_identity_mismatch", f"{label} D1 role requires scope_identity."))
    elif domain == D2 and role == "qualified_cell_resolved_assay_and_lod_loq":
        if assay["cellular_resolution"] not in CELL_RESOLVED_DIRECT:
            issues.append(
                ("d2_assay_qualification_resolution_mismatch", f"{label} D2 qualification role requires direct cell-resolved assay resolution.")
            )
        if not assay["sensitivity_declared"] or assay["lod"] is None or assay["loq"] is None:
            issues.append(
                ("d2_assay_qualification_sensitivity_loq_missing", f"{label} D2 qualification role requires declared sensitivity and numeric LOD/LOQ.")
            )
    elif domain == D3:
        if role == "bulk_proxy_exclusion_and_validated_equivalent":
            if assay["cellular_resolution"] in {"bulk", "bulk_reporter", "tissue_concentration", "nominal_dose"}:
                issues.append(("bulk_proxy_assay_rejected", f"{label} D3 proxy-exclusion role cannot use a bulk proxy assay."))
    elif domain == D4:
        if role == "no_best_of_n_repair":
            if assay["endpoint_kind"] != "partition_policy":
                issues.append(("d4_partition_policy_endpoint_mismatch", f"{label} D4 no-best-of-n role requires partition_policy."))
        elif role in D4_COUNT_ROLES:
            if assay["method_class"] not in D4_GENOTYPE_RESOLVING_METHODS:
                issues.append((
                    "d4_genotype_resolving_assay_required",
                    f"{label} D4 allele partition/conservation role requires a genotype-resolving assay, not {assay['method_class']}.",
                ))
    elif domain == D5 and role == "declared_minimum_and_quantiles":
        if not assay["quantitative"]:
            issues.append(("d5_quantiles_quantitative_required", f"{label} D5 declared quantiles role requires a quantitative assay."))
    return issues


def _required_roles_for_domain(document: Mapping[str, Any], domain: str) -> list[str]:
    return list(DOMAIN_ROLES[domain])


def _d6_expected_schedule_check(document: Mapping[str, Any], issues: _Issues) -> None:
    design = document["longitudinal_design"]
    if design is None:
        issues.add(
            "missing_longitudinal_design",
            "D6 requires an explicit longitudinal_design with primary, followup, withdrawal, turnover, redose, or substrate-transition clocks.",
        )
        return
    if not _provenance_is_measured(design):
        issues.add("nonmeasured_provenance", "longitudinal_design provenance is not measured.")
    exposure = document["index_exposure"]
    primary_time = design["primary_time"]
    latest_administration = max(exposure["administration_times"])
    if primary_time != exposure["primary_time"]:
        issues.add(
            "longitudinal_primary_time_mismatch",
            "longitudinal_design.primary_time must equal index_exposure.primary_time.",
        )
    applicability = design["phase_applicability"]
    followup_declaration = applicability["followup"]
    if followup_declaration["applicable"]:
        if not design["followup_times"]:
            issues.add(
                "longitudinal_followup_missing",
                "D6 followup is declared applicable but no followup_time is declared; no universal duration is imposed.",
            )
    elif design["followup_times"]:
        issues.add(
            "longitudinal_followup_not_applicable_with_times",
            "D6 followup is declared not_applicable but followup_times are declared.",
        )
    if any(entry <= primary_time for entry in design["followup_times"]):
        issues.add(
            "longitudinal_followup_order_invalid",
            "longitudinal_design.followup_times must be strictly after primary_time.",
        )
    withdrawal_declaration = applicability["withdrawal"]
    withdrawal_time = design["withdrawal_time"]
    if withdrawal_declaration["applicable"]:
        if withdrawal_time is None:
            issues.add("longitudinal_withdrawal_missing", "D6 withdrawal is declared applicable but no withdrawal_time is declared.")
        else:
            if withdrawal_time <= primary_time:
                issues.add(
                    "longitudinal_withdrawal_before_primary",
                    "longitudinal_design.withdrawal_time must be strictly after primary_time.",
                )
            if withdrawal_time <= latest_administration:
                issues.add(
                    "longitudinal_withdrawal_before_administration",
                    "longitudinal_design.withdrawal_time must be strictly after every declared administration time.",
                )
    else:
        if withdrawal_time is not None:
            issues.add(
                "longitudinal_withdrawal_not_applicable_with_time",
                "D6 withdrawal is declared not_applicable but withdrawal_time is declared.",
            )
    transition_fields = (
        ("turnover", "turnover_times"),
        ("redose", "redose_times"),
        ("substrate_transition", "substrate_transition_times"),
    )
    for phase, field_name in transition_fields:
        declaration = applicability[phase]
        times = design[field_name]
        if declaration["applicable"]:
            if not times:
                issues.add(
                    f"longitudinal_{phase}_times_missing",
                    f"D6 {phase} transition is declared applicable but no times are declared.",
                )
            if any(entry <= primary_time for entry in times):
                issues.add(
                    f"longitudinal_{phase}_order_invalid",
                    f"longitudinal_design.{field_name} must be strictly after primary_time.",
                )
        elif times:
            issues.add(
                f"longitudinal_{phase}_not_applicable_with_times",
                f"D6 {phase} transition is declared not_applicable but {field_name} are declared.",
            )
        if not declaration["rationale"].strip():
            issues.add(
                f"longitudinal_{phase}_rationale_missing",
                f"D6 {phase} transition requires an explicit applicability rationale.",
            )
    clock, _ = _longitudinal_clock_entries(document)
    assert clock is not None
    times = [entry["time"] for entry in clock]
    if len(set(times)) != len(times):
        issues.add(
            "longitudinal_time_collision",
            "longitudinal_design primary/followup/withdrawal/turnover/redose/substrate-transition times must be unique.",
        )
    expected_transition = _d6_expected_schedule(document, "withdrawal_turnover_redose_transitions")
    if expected_transition is not None and not expected_transition:
        issues.add(
            "longitudinal_transition_clock_missing",
            "D6 requires at least one declared applicable withdrawal/turnover/redose/substrate-transition clock entry.",
        )


def _component_signatures_for_keys(index_exposure: Mapping[str, Any], keys: Collection[str]) -> dict[str, str | None]:
    selected = set(keys)
    grouped: dict[str, list[str]] = {}
    for key, component in index_exposure["component_set"].items():
        if key not in selected:
            continue
        grouped.setdefault(component["component_type"], []).append(
            f"{component['component_id']}|{component['identity']}|{component['version']}"
        )
    return {
        component_type: " ; ".join(sorted(values)) if values else None
        for component_type, values in (
            ("editor", grouped.get("editor", [])),
            ("vector", grouped.get("vector", [])),
            ("guide_rna", grouped.get("guide_rna", [])),
            ("cell_product", grouped.get("cell_product", [])),
            ("formulation", grouped.get("formulation", [])),
        )
    }


def _artifact_issues(record: Mapping[str, Any], label: str) -> list[tuple[str, str]]:
    kind = record["technical_artifact_kind"]
    count = record["technical_artifact_count"]
    if kind == "none" and count != 0:
        return [("technical_artifact_mismatch", f"{label} technical_artifact_kind=none requires count 0.")]
    if kind != "none" and count <= 0:
        return [
            (
                "technical_artifact_mismatch",
                f"{label} nested technical artifacts require a positive count and never inflate unit n.",
            )
        ]
    return []


def _is_bound_detection(observation: Mapping[str, Any]) -> bool:
    return observation["detection_status"] in {"below_lod", "below_loq"}


def _observation_has_exact_zero_count(observation: Mapping[str, Any]) -> bool:
    if observation["status"] != "measured":
        return False
    domain = observation["domain"]
    role = observation["role"]
    if domain == D2 and role in {"target_cell_reach_primary_time", "treated_comparator_reach_denominator"}:
        return observation["reached_count"] == 0
    if domain == D3:
        return observation["intended_edited_count"] == 0
    if domain == D4 and role in D4_COUNT_ROLES:
        return observation["partition_edited_count"] == 0
    if domain == D5 and role == "per_region_compartment_niche_construct_coverage":
        return observation["region_coverage_count"] == 0
    if domain == D6 and role in D6_COVERAGE_ROLES:
        return observation["coverage_cell_count"] == 0
    return False


def _intended_genotype_basis_issues(
    observation: Mapping[str, Any], assay: Mapping[str, Any], label: str,
) -> list[tuple[str, str]]:
    issues: list[tuple[str, str]] = []
    basis = observation["intended_genotype_basis"]
    if basis in BULK_PROXY_GENOTYPE_BASES:
        issues.append((
            "bulk_proxy_intended_edit_rejected",
            f"{label} bulk NGS/VAF read fractions are proxies and cannot satisfy direct cell-resolved intended genotype.",
        ))
    elif basis not in DIRECT_INTENDED_GENOTYPE_BASES:
        issues.append((
            "direct_genotype_basis_required",
            f"{label} requires a direct cell/single-nucleus/clonal genotype basis, not {basis}.",
        ))
    else:
        validated = assay["validated_equivalent_declared"]
        if basis == "cell_resolved_validated_equivalent" and not validated:
            issues.append((
                "validated_equivalent_basis_without_assay_validation",
                f"{label} validated-equivalent genotype basis requires a validated-equivalent assay declaration.",
            ))
        if basis != "cell_resolved_validated_equivalent" and validated:
            issues.append((
                "validated_equivalent_basis_missing",
                f"{label} validated-equivalent assay requires cell_resolved_validated_equivalent genotype basis.",
            ))
        if basis == "single_nucleus_genotype" and assay["cellular_resolution"] not in {
            "single_nucleus", "cell_resolved_validated_equivalent",
        }:
            issues.append((
                "genotype_basis_resolution_mismatch",
                f"{label} single-nucleus genotype basis conflicts with assay resolution {assay['cellular_resolution']}.",
            ))
        if basis in {"direct_per_cell_genotype", "cell_resolved_genotype"} and assay["cellular_resolution"] not in {
            "single_cell", "cell_resolved",
        }:
            issues.append((
                "genotype_basis_resolution_mismatch",
                f"{label} per-cell genotype basis conflicts with assay resolution {assay['cellular_resolution']}.",
            ))
        method = assay["method_class"]
        compatible_bases = {
            "single_nucleus_genotyping": frozenset({"single_nucleus_genotype"}),
            "single_cell_genotyping": frozenset({"direct_per_cell_genotype"}),
            "cell_resolved_genotyping": frozenset({
                "direct_per_cell_genotype", "cell_resolved_genotype",
            }),
            "validated_equivalent_cell_assay": frozenset({"cell_resolved_validated_equivalent"}),
        }.get(method)
        if compatible_bases is not None and basis not in compatible_bases:
            issues.append((
                "genotype_method_basis_mismatch",
                f"{label} method_class {method} requires compatible intended_genotype_basis "
                f"{sorted(compatible_bases)}, not {basis}.",
            ))
    return issues


def _reach_count_issues(observation: Mapping[str, Any], label: str, code_prefix: str) -> list[tuple[str, str]]:
    issues: list[tuple[str, str]] = []
    target = observation["target_count"]
    reached = observation["reached_count"]
    detection = observation["detection_status"]
    if target is None or target <= 0:
        issues.append((f"{code_prefix}_target_denominator_missing", f"{label} requires a positive baseline target_count denominator."))
    if _is_bound_detection(observation):
        if reached is not None:
            issues.append((f"{code_prefix}_bound_count_not_null", f"{label} below-LOD/LOQ reach must leave reached_count null, never zero."))
        if detection == "below_lod" and observation["lod"] is None:
            issues.append((f"{code_prefix}_lod_missing", f"{label} below_lod requires an explicit LOD bound."))
        if detection == "below_loq" and observation["loq"] is None:
            issues.append((f"{code_prefix}_loq_missing", f"{label} below_loq requires an explicit LOQ bound."))
    else:
        if reached is None:
            issues.append((f"{code_prefix}_reached_count_missing", f"{label} requires a measured reached_count."))
        elif target is not None and reached > target:
            issues.append((f"{code_prefix}_reach_exceeds_target", f"{label} reached_count exceeds target_count."))
        elif reached == 0 and detection != "observed_zero":
            issues.append((f"{code_prefix}_zero_state_mismatch", f"{label} measured zero reach requires detection_status=observed_zero."))
        elif reached > 0 and detection not in {"assessed", "positive"}:
            issues.append((f"{code_prefix}_positive_state_mismatch", f"{label} positive reach requires assessed/positive detection_status."))
        if detection == "observed_zero" and reached is not None and reached != 0:
            issues.append((f"{code_prefix}_observed_zero_mismatch", f"{label} observed_zero requires reached_count == 0."))
    return issues


def _d1_observation_issues(
    observation: Mapping[str, Any], requirement: Mapping[str, Any], document: Mapping[str, Any],
    arm: Mapping[str, Any], root_branch_key: str, root_target_fields: Mapping[str, str],
) -> list[tuple[str, str]]:
    issues: list[tuple[str, str]] = []
    label = f"Observation {observation['observation_id']}"
    role = requirement["role"]
    detection = observation["detection_status"]
    if detection not in {"assessed", "positive", "negative"}:
        issues.append(("d1_categorical_detection_invalid", f"{label} D1 scope role requires measured assessed/positive/negative detection."))
    if role == "species_model_branch_scope":
        if observation["species_model_branch_identity"] != root_branch_key:
            issues.append(("d1_species_model_branch_scope_mismatch", f"{label} D1 species/model/branch identity does not match the report scope."))
        if observation["target_population_id"] != document["target_population_id"]:
            issues.append(("d1_target_population_scope_mismatch", f"{label} D1 target population identity does not match the report scope."))
    elif role == "target_cell_identity_ploidy_cell_cycle":
        if (
            observation["target_cell_identity"] is None
            or observation["target_cell_identity_basis"] not in DIRECT_TARGET_CELL_IDENTITY_BASES
        ):
            issues.append(("d1_target_cell_identity_not_direct", f"{label} D1 requires direct target-cell identity, not inferred or absent identity."))
        if observation["ploidy_context"] in {"unknown", "not_applicable"}:
            issues.append(("d1_ploidy_context_unresolved", f"{label} D1 requires declared ploidy/cell-cycle context."))
        if observation["cell_cycle_context"] is None:
            issues.append(("d1_cell_cycle_context_missing", f"{label} D1 requires declared cell-cycle context."))
    elif role == "editor_vector_guide_product_formulation_route":
        expected = _component_signatures_for_keys(document["index_exposure"], arm["component_keys"])
        actual = {
            "editor": observation["editor_component_signature"],
            "vector": observation["vector_component_signature"],
            "guide_rna": observation["guide_component_signature"],
            "cell_product": observation["product_component_signature"],
            "formulation": observation["formulation_component_signature"],
        }
        if actual != expected:
            issues.append(("d1_component_route_scope_mismatch", f"{label} D1 editor/vector/guide/product/formulation signatures do not match the arm-scoped exposure components."))
        if observation["route"] != document["index_exposure"]["route"]:
            issues.append(("d1_route_mismatch", f"{label} D1 route does not match index_exposure.route."))
        if observation["administration_times_mirror"] != document["index_exposure"]["administration_times"]:
            issues.append(("d1_administration_times_mismatch", f"{label} D1 administration_times_mirror does not match index_exposure."))
    elif role == "target_tissue_cell_compartment_region_body_site":
        if any(observation[key] != value for key, value in root_target_fields.items()):
            issues.append(("d1_target_scope_fields_mismatch", f"{label} D1 target tissue/cell/compartment/region/construct/body-site fields do not match the report scope."))
    elif role == "schedule_time_origin_and_nested_sampling":
        if observation["time_origin_id"] != document["time_origin_id"]:
            issues.append(("d1_time_origin_mismatch", f"{label} D1 time origin does not match the report scope."))
        if observation["administration_times_mirror"] != document["index_exposure"]["administration_times"]:
            issues.append(("d1_schedule_administration_mirror_mismatch", f"{label} D1 administration_times_mirror does not match index_exposure."))
        if observation["nested_sampling_declared"] is None:
            issues.append(("d1_nested_sampling_missing", f"{label} D1 requires explicit nested_sampling_declared boolean."))
    return issues


def _d2_observation_issues(
    observation: Mapping[str, Any], requirement: Mapping[str, Any], assay: Mapping[str, Any],
    document: Mapping[str, Any], arm: Mapping[str, Any],
) -> list[tuple[str, str]]:
    issues: list[tuple[str, str]] = []
    label = f"Observation {observation['observation_id']}"
    role = requirement["role"]
    if role in {"target_cell_reach_primary_time", "treated_comparator_reach_denominator"}:
        issues.extend(_reach_count_issues(observation, label, "d2"))
        if role == "treated_comparator_reach_denominator":
            paired = observation["paired_comparator_arm_id"]
            arms_by_id = _index_records(document["arms"], "arm_id")
            if arm["exposure_group"] == "treated":
                if paired is None:
                    issues.append(("d2_paired_comparator_missing", f"{label} treated reach denominator requires paired_comparator_arm_id."))
                else:
                    comparator = arms_by_id.get(paired)
                    if comparator is None:
                        issues.append(("d2_paired_comparator_missing", f"{label} paired comparator arm {_compact_diagnostic_token(paired)} is undeclared."))
                    elif (
                        comparator["exposure_group"] != "control"
                        or comparator["stratum_id"] != arm["stratum_id"]
                        or comparator["cohort_id"] != arm["cohort_id"]
                    ):
                        issues.append(("d2_paired_comparator_not_matched_control", f"{label} paired comparator must be a same-stratum/cohort contemporaneous control arm."))
            else:
                if paired is not None and paired != arm["arm_id"]:
                    issues.append(("d2_control_comparator_binding_invalid", f"{label} control arm paired_comparator_arm_id must be null or its own arm ID."))
    elif role == "qualified_cell_resolved_assay_and_lod_loq":
        if observation["detection_status"] != "assessed":
            issues.append(("d2_assay_qualification_detection_invalid", f"{label} D2 qualification record requires detection_status=assessed."))
        if observation["native_text"] is None:
            issues.append(("d2_assay_qualification_text_missing", f"{label} D2 qualification record requires measured native_text."))
        if observation["target_count"] is not None or observation["reached_count"] is not None:
            issues.append(("d2_assay_qualification_count_leak", f"{label} categorical qualification record cannot carry reach counts."))
        if assay["loq"] is None or assay["lod"] is None or not assay["sensitivity_declared"]:
            issues.append(("d2_assay_qualification_sensitivity_loq_missing", f"{label} D2 qualification assay requires declared sensitivity and numeric LOD/LOQ."))
        if observation["lod"] is None or observation["loq"] is None:
            issues.append(("d2_assay_qualification_observation_bound_missing", f"{label} D2 qualification observation requires nonnull bound binding to assay LOD/LOQ."))
        elif observation["lod"] != assay["lod"] or observation["loq"] != assay["loq"]:
            issues.append(("d2_assay_qualification_sensitivity_binding_mismatch", f"{label} D2 qualification observation LOD/LOQ does not consistently bind to its assay."))
    return issues


def _d3_observation_issues(
    observation: Mapping[str, Any], requirement: Mapping[str, Any], assay: Mapping[str, Any],
) -> list[tuple[str, str]]:
    issues: list[tuple[str, str]] = []
    label = f"Observation {observation['observation_id']}"
    detection = observation["detection_status"]
    target = observation["target_count"]
    reached = observation["reached_count"]
    edited = observation["intended_edited_count"]
    mono = observation["monoallelic_intended_count"]
    biallelic = observation["biallelic_intended_count"]
    if observation["ploidy_context"] != "diploid":
        issues.append(("d3_diploid_context_required", f"{label} D3 diploid cell-resolved intended-edit partition requires ploidy_context=diploid."))
    if target is None or target <= 0:
        issues.append(("d3_target_denominator_missing", f"{label} D3 requires a baseline positive target_count matching D2."))
    if reached is None:
        issues.append(("d3_reached_denominator_missing", f"{label} D3 requires a reached_count denominator."))
    elif target is not None and reached > target:
        issues.append(("d3_reach_exceeds_target", f"{label} D3 reached_count exceeds target_count."))
    if observation["allele_state_declared"] is not True:
        issues.append(("d3_allele_state_not_declared", f"{label} D3 requires allele_state_declared=true with both homologs resolved."))
    if detection in {"below_lod", "below_loq"}:
        if any(value is not None for value in (edited, mono, biallelic)):
            issues.append(("d3_bound_count_not_null", f"{label} below-LOD/LOQ intended edit must leave intended/monoallelic/biallelic counts null."))
        if detection == "below_lod" and observation["lod"] is None:
            issues.append(("d3_lod_missing", f"{label} below_lod requires explicit LOD."))
        if detection == "below_loq" and observation["loq"] is None:
            issues.append(("d3_loq_missing", f"{label} below_loq requires explicit LOQ."))
    else:
        for field_name, value in (
            ("intended_edited_count", edited),
            ("monoallelic_intended_count", mono),
            ("biallelic_intended_count", biallelic),
        ):
            if value is None:
                issues.append(("d3_required_count_missing", f"{label} D3 requires {field_name}."))
        if edited is not None and target is not None and edited > target:
            issues.append(("d3_intended_exceeds_target", f"{label} intended_edited_count exceeds target_count."))
        if edited is not None and reached is not None and edited > reached:
            issues.append(("d3_intended_exceeds_reached", f"{label} intended_edited_count exceeds reached_count."))
        if mono is not None and biallelic is not None and edited is not None:
            if mono + biallelic != edited:
                issues.append(("d3_allele_state_partition_conservation", f"{label} monoallelic + biallelic intended counts must exactly equal intended_edited_count."))
        if detection == "observed_zero" and edited is not None and edited != 0:
            issues.append(("d3_observed_zero_mismatch", f"{label} observed_zero requires intended_edited_count == 0."))
        if edited == 0 and detection != "observed_zero":
            issues.append(("d3_zero_state_mismatch", f"{label} exact zero intended edit requires explicit observed_zero detection."))
        if edited is not None and edited > 0 and detection not in {"assessed", "positive"}:
            issues.append(("d3_positive_state_mismatch", f"{label} positive intended edit requires assessed/positive detection."))
    issues.extend(_intended_genotype_basis_issues(observation, assay, label))
    if requirement["role"] == "bulk_proxy_exclusion_and_validated_equivalent":
        if observation["native_text"] is None:
            issues.append(("d3_proxy_exclusion_scope_missing", f"{label} D3 proxy-exclusion role requires explicit native_text scope."))
    return issues


def _validate_partition_counts(observation: Mapping[str, Any], label: str) -> list[tuple[str, str]]:
    issues: list[tuple[str, str]] = []
    target = observation["partition_target_count"]
    reached = observation["partition_reached_count"]
    edited = observation["partition_edited_count"]
    unedited = observation["partition_unedited_count"]
    bystander = observation["partition_bystander_count"]
    indel = observation["partition_indel_count"]
    ambiguous = observation["partition_ambiguous_count"]
    mono = observation["partition_monoallelic_intended_count"]
    biallelic = observation["partition_biallelic_intended_count"]
    category_counts = (
        ("partition_edited_count", edited),
        ("partition_unedited_count", unedited),
        ("partition_bystander_count", bystander),
        ("partition_indel_count", indel),
        ("partition_ambiguous_count", ambiguous),
        ("partition_monoallelic_intended_count", mono),
        ("partition_biallelic_intended_count", biallelic),
    )
    if _is_bound_detection(observation):
        if target is None or target <= 0:
            issues.append(("d4_target_denominator_missing", f"{label} D4 requires a positive partition_target_count."))
        if reached is None:
            issues.append(("d4_partition_counts_missing", f"{label} D4 below-LOD/LOQ partition requires visible partition_reached_count denominator."))
        elif target is not None and reached > target:
            issues.append(("d4_reach_exceeds_target", f"{label} partition_reached_count exceeds partition_target_count."))
        for field_name, value in category_counts:
            if value is not None:
                issues.append((
                    "d4_bound_count_not_null",
                    f"{label} D4 below-LOD/LOQ partition must leave concrete {field_name} null, never inferred.",
                ))
        if observation["detection_status"] == "below_lod" and observation["lod"] is None:
            issues.append(("d4_lod_missing", f"{label} below_lod requires explicit LOD."))
        if observation["detection_status"] == "below_loq" and observation["loq"] is None:
            issues.append(("d4_loq_missing", f"{label} below_loq requires explicit LOQ."))
        if observation["partition_allele_state_declared"] is not True:
            issues.append(("d4_partition_allele_state_not_declared", f"{label} D4 requires partition_allele_state_declared=true with both homologs and all declared loci resolved."))
        return issues
    for field_name, value in (
        ("partition_target_count", target),
        ("partition_reached_count", reached),
        *category_counts,
    ):
        if value is None:
            issues.append(("d4_partition_counts_missing", f"{label} D4 partition requires visible {field_name}; missing bystander/indel/joint scope is unknown, not intended-only."))
    if issues:
        return issues
    if target <= 0:
        issues.append(("d4_target_denominator_missing", f"{label} D4 requires a positive partition_target_count."))
        return issues
    if reached > target:
        issues.append(("d4_reach_exceeds_target", f"{label} partition_reached_count exceeds partition_target_count."))
    if edited > target or edited > reached:
        issues.append(("d4_edited_exceeds_denominator", f"{label} partition_edited_count must not exceed target or reached denominators."))
    if bystander > target or indel > target or unedited > target or ambiguous > target:
        issues.append(("d4_partition_category_exceeds_target", f"{label} a partition category exceeds partition_target_count."))
    if unedited < target - reached:
        issues.append(("d4_unedited_misses_unreached", f"{label} partition_unedited_count must include unreached target cells (>= target - reached)."))
    modified = edited + bystander + indel
    if modified > reached:
        issues.append(("d4_modified_exceeds_reached", f"{label} edited + bystander + indel cell counts cannot exceed reached_count."))
    total = edited + unedited + bystander + indel + ambiguous
    if total != target:
        issues.append(("d4_exclusive_partition_conservation", f"{label} edited + unedited + bystander + indel + ambiguous must exactly equal partition_target_count."))
    if mono + biallelic != edited:
        issues.append(("d4_allele_state_partition_conservation", f"{label} monoallelic + biallelic clean intended counts must exactly equal partition_edited_count."))
    if observation["partition_allele_state_declared"] is not True:
        issues.append(("d4_partition_allele_state_not_declared", f"{label} D4 requires partition_allele_state_declared=true with both homologs and all declared loci resolved."))
    detection = observation["detection_status"]
    if detection == "observed_zero" and edited != 0:
        issues.append(("d4_observed_zero_mismatch", f"{label} observed_zero requires partition_edited_count == 0."))
    if edited == 0 and detection != "observed_zero":
        issues.append(("d4_zero_state_mismatch", f"{label} exact zero partition edited count requires explicit observed_zero detection."))
    if edited > 0 and detection not in {"assessed", "positive"}:
        issues.append(("d4_positive_state_mismatch", f"{label} positive partition edited count requires assessed/positive detection."))
    return issues


def _d4_observation_issues(
    observation: Mapping[str, Any], requirement: Mapping[str, Any], assay: Mapping[str, Any],
) -> list[tuple[str, str]]:
    issues: list[tuple[str, str]] = []
    label = f"Observation {observation['observation_id']}"
    role = requirement["role"]
    if observation["repair_policy"] != "all_cells_reported":
        issues.append(("best_of_n_or_unresolved_repair_policy", f"{label} D4 requires repair_policy=all_cells_reported; best-of-n repair is not allowed."))
    if observation["ploidy_context"] != "diploid":
        issues.append(("d4_diploid_context_required", f"{label} D4 diploid partition requires ploidy_context=diploid."))
    if role in D4_COUNT_ROLES:
        issues.extend(_validate_partition_counts(observation, label))
        issues.extend(_intended_genotype_basis_issues(observation, assay, label))
    else:
        if role != "no_best_of_n_repair":
            issues.extend(_validate_partition_counts(observation, label))
        if observation["detection_status"] != "assessed":
            issues.append(("d4_repair_policy_detection_invalid", f"{label} D4 no-best-of-n repair policy record requires detection_status=assessed."))
        if observation["native_text"] is None:
            issues.append(("d4_repair_policy_text_missing", f"{label} D4 no-best-of-n repair policy record requires measured native_text."))
    return issues


def _d5_observation_issues(
    observation: Mapping[str, Any], requirement: Mapping[str, Any], document: Mapping[str, Any],
) -> list[tuple[str, str]]:
    issues: list[tuple[str, str]] = []
    label = f"Observation {observation['observation_id']}"
    role = requirement["role"]
    scope = document["research_scope"]["spatial_scope"]
    declared_regions = scope["region_ids"]
    if observation["scope_region_ids"] != declared_regions:
        issues.append(("d5_region_scope_binding_mismatch", f"{label} D5 scope_region_ids must exactly match the declared spatial region scope."))
    if role == "per_region_compartment_niche_construct_coverage":
        target = observation["region_target_count"]
        count = observation["region_coverage_count"]
        fraction = observation["region_coverage_fraction"]
        region_id = observation["region_id"]
        if region_id is None or region_id not in declared_regions:
            issues.append(("d5_region_scope_mismatch", f"{label} D5 regional coverage requires a declared region/compartment/niche/construct coordinate ID."))
        if target is None or target <= 0:
            issues.append(("d5_region_target_missing", f"{label} D5 regional coverage requires a positive region_target_count denominator."))
        detection = observation["detection_status"]
        if _is_bound_detection(observation):
            if count is not None:
                issues.append(("d5_bound_count_not_null", f"{label} D5 below-LOD/LOQ region coverage must leave region_coverage_count null, never zero or inferred."))
            if fraction is not None:
                issues.append(("d5_bound_fraction_not_null", f"{label} D5 below-LOD/LOQ region coverage must leave region_coverage_fraction null."))
            if detection == "below_lod" and observation["lod"] is None:
                issues.append(("d5_lod_missing", f"{label} below_lod requires explicit LOD."))
            if detection == "below_loq" and observation["loq"] is None:
                issues.append(("d5_loq_missing", f"{label} below_loq requires explicit LOQ."))
        else:
            if count is None:
                issues.append(("d5_region_coverage_count_missing", f"{label} D5 regional coverage requires measured region_coverage_count (below-LOD is not zero)."))
            elif target is not None and count > target:
                issues.append(("d5_region_coverage_exceeds_target", f"{label} region_coverage_count exceeds region_target_count."))
            if fraction is None:
                issues.append(("d5_region_coverage_fraction_missing", f"{label} D5 regional coverage requires region_coverage_fraction."))
            elif target is not None and count is not None and target > 0:
                if Fraction(count, target) != Fraction(fraction):
                    issues.append(("d5_region_coverage_fraction_mismatch", f"{label} region_coverage_fraction must exactly equal region_coverage_count / region_target_count."))
            if fraction is not None and fraction < scope["minimum_region_fraction"]:
                issues.append(("d5_region_below_declared_minimum", f"{label} declared region {_compact_diagnostic_token(region_id or '')} coverage is below the declared spatial minimum."))
            if count == 0 and detection != "observed_zero":
                issues.append(("d5_zero_state_mismatch", f"{label} zero regional coverage requires detection_status=observed_zero."))
            if count is not None and count > 0 and detection not in {"assessed", "positive"}:
                issues.append(("d5_positive_state_mismatch", f"{label} positive regional coverage requires assessed/positive detection."))
    elif role == "declared_minimum_and_quantiles":
        observed_min = observation["observed_minimum_fraction"]
        quantiles = observation["quantile_values"]
        levels = scope["reported_quantile_levels"]
        detection = observation["detection_status"]
        explicit_unresolved = (
            detection in {"below_lod", "below_loq"}
            and observed_min is None
            and not quantiles
        )
        if observed_min is None and not explicit_unresolved:
            issues.append(("d5_observed_minimum_missing", f"{label} D5 requires visible observed_minimum_fraction."))
        if not explicit_unresolved:
            if len(quantiles) != len(levels):
                issues.append(("d5_quantile_count_mismatch", f"{label} quantile_values must match the declared reported_quantile_levels."))
            if any(later < earlier for earlier, later in zip(quantiles, quantiles[1:])):
                issues.append(("d5_quantile_order_invalid", f"{label} quantile_values must be nondecreasing."))
            if observed_min is not None and any(value < observed_min for value in quantiles):
                issues.append(("d5_quantile_below_minimum", f"{label} no declared quantile can fall below observed_minimum_fraction."))
            if detection != "assessed":
                issues.append(("d5_quantile_detection_invalid", f"{label} D5 declared minimum/quantiles record requires detection_status=assessed."))
        if observed_min is not None and observed_min < scope["minimum_region_fraction"]:
            issues.append((
                "d5_declared_minimum_not_met",
                f"{label} D5 observed_minimum_fraction is below the declared minimum_region_fraction "
                f"{_compact_diagnostic_decimal(scope['minimum_region_fraction'])}.",
            ))
    elif role == "sectoral_skip_heterogeneity_visibility":
        pattern = observation["regional_pattern"]
        affected = observation["affected_region_ids"]
        if pattern not in {"uniform", "sectoral_skip", "heterogeneous"}:
            issues.append(("d5_heterogeneity_pattern_missing", f"{label} D5 requires an explicit uniform/sectoral_skip/heterogeneous pattern."))
        if not set(affected).issubset(declared_regions):
            issues.append(("d5_heterogeneity_outside_scope", f"{label} affected_region_ids must be declared spatial regions."))
        if pattern == "uniform" and affected:
            issues.append(("d5_uniform_affected_mismatch", f"{label} uniform pattern cannot declare affected sectors."))
        if pattern in {"sectoral_skip", "heterogeneous"} and not affected:
            issues.append(("d5_heterogeneity_affected_missing", f"{label} nonuniform pattern requires affected_region_ids."))
        if observation["detection_status"] != "assessed":
            issues.append(("d5_heterogeneity_detection_invalid", f"{label} D5 heterogeneity record requires detection_status=assessed."))
    elif role == "region_scope_binding_and_no_mean_rescue":
        if observation["detection_status"] != "assessed":
            issues.append(("d5_region_binding_detection_invalid", f"{label} D5 region binding record requires detection_status=assessed."))
    return issues


def _longitudinal_coverage_issues(observation: Mapping[str, Any], label: str, prefix: str) -> list[tuple[str, str]]:
    issues: list[tuple[str, str]] = []
    target = observation["coverage_target_count"]
    count = observation["coverage_cell_count"]
    detection = observation["detection_status"]
    if target is None or target <= 0:
        issues.append((f"{prefix}_target_denominator_missing", f"{label} requires a positive coverage_target_count."))
    if _is_bound_detection(observation):
        if count is not None:
            issues.append((f"{prefix}_bound_count_not_null", f"{label} below-LOD/LOQ coverage must leave coverage_cell_count null, never zero."))
        if detection == "below_lod" and observation["lod"] is None:
            issues.append((f"{prefix}_lod_missing", f"{label} below_lod requires explicit LOD."))
        if detection == "below_loq" and observation["loq"] is None:
            issues.append((f"{prefix}_loq_missing", f"{label} below_loq requires explicit LOQ."))
    else:
        if count is None:
            issues.append((f"{prefix}_coverage_count_missing", f"{label} requires measured coverage_cell_count."))
        elif target is not None and count > target:
            issues.append((f"{prefix}_coverage_exceeds_target", f"{label} coverage_cell_count exceeds coverage_target_count."))
        elif count == 0 and detection != "observed_zero":
            issues.append((f"{prefix}_zero_state_mismatch", f"{label} measured zero coverage requires detection_status=observed_zero."))
        elif count is not None and count > 0 and detection not in {"assessed", "positive"}:
            issues.append((f"{prefix}_positive_state_mismatch", f"{label} positive coverage requires assessed/positive detection."))
        if detection == "observed_zero" and count is not None and count != 0:
            issues.append((f"{prefix}_observed_zero_mismatch", f"{label} observed_zero requires coverage_cell_count == 0."))
    return issues


def _d6_observation_issues(
    observation: Mapping[str, Any], requirement: Mapping[str, Any], document: Mapping[str, Any],
    unit: Mapping[str, Any],
    coverage_by_location: Mapping[tuple[str, str, str, Decimal], Sequence[Mapping[str, Any]]] | None = None,
) -> list[tuple[str, str]]:
    issues: list[tuple[str, str]] = []
    label = f"Observation {observation['observation_id']}"
    role = requirement["role"]
    detection = observation["detection_status"]
    if role in {"primary_and_followup_coverage", "withdrawal_turnover_redose_transitions"}:
        issues.extend(_longitudinal_coverage_issues(observation, label, "d6"))
    elif role == "common_completers_attrition_loss":
        if detection != "assessed":
            issues.append(("d6_attrition_detection_invalid", f"{label} D6 common completer/attrition record requires detection_status=assessed."))
        observed = observation["followup_disposition_observed"]
        if observed == "not_applicable":
            issues.append(("d6_followup_disposition_missing", f"{label} D6 requires an explicit followup disposition; not_applicable is not attrition evidence."))
        elif observed != unit["followup_disposition"]:
            issues.append(("d6_followup_disposition_mismatch", f"{label} observed follow-up disposition does not match the declared unit disposition."))
        if observation["native_text"] is None:
            issues.append(("d6_attrition_text_missing", f"{label} D6 attrition record requires measured native_text."))
    elif role == "persistence_not_cell_coverage_durability":
        if detection != "assessed":
            issues.append(("d6_persistence_detection_invalid", f"{label} D6 persistence distinction record requires detection_status=assessed."))
        resolved = {"persistent", "absent", "cleared", "resolved", "present"}
        if observation["allele_persistence_state"] not in resolved:
            issues.append(("d6_allele_persistence_unresolved", f"{label} D6 requires resolved direct allele persistence state, not unknown/not_applicable."))
        if observation["editor_persistence_state"] == "unknown" or observation["vector_persistence_state"] == "unknown":
            issues.append(("d6_editor_vector_persistence_unresolved", f"{label} D6 editor/vector persistence states cannot be unknown."))
        if (
            observation["editor_persistence_state"] == "not_applicable"
            and observation["vector_persistence_state"] == "not_applicable"
        ):
            issues.append(("d6_editor_vector_persistence_missing", f"{label} D6 requires at least one applicable editor/vector persistence state."))
        durability_state = observation["coverage_durability_state"]
        location_key = (
            observation["arm_id"], observation["stratum_id"], observation["unit_id"],
            observation["scheduled_time"],
        )
        coverage_records = [] if coverage_by_location is None else list(coverage_by_location.get(location_key, ()))
        coverage_bound_or_null = (
            not coverage_records
            or any(
                record["status"] != "measured"
                or record["detection_status"] in {"below_lod", "below_loq"}
                or record["coverage_cell_count"] is None
                for record in coverage_records
            )
        )
        if coverage_bound_or_null:
            if durability_state != "unknown":
                issues.append((
                    "d6_coverage_durability_state_unresolved_required",
                    f"{label} D6 below-LOD/null cell coverage requires unresolved coverage_durability_state=unknown, not {durability_state}.",
                ))
        elif durability_state not in {"durable", "lost", "partial"}:
            issues.append(("d6_coverage_durability_unresolved", f"{label} D6 requires resolved direct cell coverage durability (durable/lost/partial)."))
        if observation["persistence_evidence_basis"] != "direct_cell_coverage":
            issues.append(("persistence_basis_not_direct_cell_coverage", f"{label} editor/vector/allele persistence cannot substitute for direct cell coverage durability."))
        if observation["native_text"] is None:
            issues.append(("d6_persistence_text_missing", f"{label} D6 persistence distinction record requires measured native_text."))
    return issues


def _measurement_issues(
    observation: Mapping[str, Any], assay: Mapping[str, Any], requirement: Mapping[str, Any],
    arm: Mapping[str, Any], unit: Mapping[str, Any], document: Mapping[str, Any],
    d6_coverage_by_location: Mapping[tuple[str, str, str, Decimal], Sequence[Mapping[str, Any]]] | None = None,
    schedule_set: Collection[tuple[Decimal, str]] | None = None,
) -> list[tuple[str, str]]:
    issues: list[tuple[str, str]] = []
    label = f"Observation {observation['observation_id']}"
    status = observation["status"]
    detection = observation["detection_status"]
    value = observation["native_value"]
    text = observation["native_text"]
    if observation["assay_id"] != requirement["assay_id"]:
        issues.append(("observation_assay_mismatch", f"{label} assay_id does not mirror its requirement assay."))
    if observation["native_unit"] != requirement["native_unit"]:
        issues.append(("native_unit_mismatch", f"{label} native_unit does not match requirement/assay unit."))
    if observation["lod"] != assay["lod"] or observation["loq"] != assay["loq"]:
        issues.append(("lod_binding_mismatch", f"{label} LOD/LOQ does not exactly match its assay binding."))
    issues.extend(_artifact_issues(observation, label))
    schedule_pair = (observation["scheduled_time"], observation["phase"])
    valid_schedule = (
        schedule_pair in schedule_set
        if schedule_set is not None
        else {"time": observation["scheduled_time"], "phase": observation["phase"]} in requirement["schedule"]
    )
    if not valid_schedule:
        issues.append(("schedule_mismatch", f"{label} scheduled_time/phase does not exactly match its prespecified schedule."))
    if observation["actual_time"] != observation["scheduled_time"]:
        issues.append(("schedule_mismatch", f"{label} actual_time does not exactly match its prespecified scheduled time."))
    if status != "measured":
        if observation["status_reason"] is None:
            issues.append(("missing_status_reason", f"{label} missing/unknown record requires a native reason."))
        count_fields = (
            "target_count", "reached_count", "intended_edited_count", "monoallelic_intended_count",
            "biallelic_intended_count", "partition_target_count", "partition_edited_count",
            "partition_reached_count", "partition_unedited_count", "partition_bystander_count",
            "partition_indel_count", "partition_ambiguous_count", "partition_monoallelic_intended_count",
            "partition_biallelic_intended_count", "region_target_count", "region_coverage_count",
            "coverage_target_count", "coverage_cell_count",
        )
        carried_counts = any(observation[field] is not None for field in count_fields)
        carried_other = (
            observation["region_coverage_fraction"] is not None
            or observation["observed_minimum_fraction"] is not None
            or bool(observation["quantile_values"])
        )
        if detection != "unknown" or value is not None or text is not None or carried_counts or carried_other:
            issues.append(("nonmeasured_value_laundering", f"{label} nonmeasured/unknown record requires null measurements and detection_status=unknown."))
        return issues
    measurement_class = assay["measurement_class"]
    if measurement_class == "categorical":
        if detection not in {"assessed", "positive", "negative"}:
            issues.append(("invalid_detection_status", f"{label} categorical measured detection status {detection} is invalid."))
        if value is not None:
            issues.append(("invalid_qualitative_value", f"{label} categorical measured record requires null native_value."))
        if text is None:
            issues.append(("missing_native_text", f"{label} categorical measured record requires native_text."))
    else:
        if detection not in {"assessed", "positive", "observed_zero", "below_lod", "below_loq"}:
            issues.append(("invalid_detection_status", f"{label} measured numeric detection status {detection} is invalid."))
        elif detection == "below_lod":
            if value is not None:
                issues.append(("invalid_bound_result", f"{label} below_lod requires null native_value."))
            if assay["lod"] is None or not assay["sensitivity_declared"] or observation["lod"] is None:
                issues.append(("invalid_bound_result", f"{label} below_lod requires sensitivity, assay LOD, and observation LOD."))
        elif detection == "below_loq":
            if value is not None:
                issues.append(("invalid_bound_result", f"{label} below_loq requires null native_value."))
            if assay["loq"] is None or observation["loq"] is None:
                issues.append(("invalid_bound_result", f"{label} below_loq requires an assay and observation LOQ."))
        elif detection == "observed_zero":
            if value is not None and value != 0:
                issues.append(("invalid_observed_zero", f"{label} observed_zero requires exact numeric zero."))
            if assay["lod"] is None or not assay["sensitivity_declared"]:
                issues.append(("observed_zero_unqualified", f"{label} observed_zero requires declared assay sensitivity and a numeric LOD."))
        elif detection == "positive":
            if value is not None and value <= 0:
                issues.append(("invalid_positive", f"{label} positive detection requires a positive native value."))
            if value is not None and assay["lod"] is not None and value < assay["lod"]:
                issues.append(("positive_below_bound", f"{label} positive value is below assay LOD."))
        elif detection == "assessed":
            if value is not None and value < 0:
                issues.append(("invalid_assessed_value", f"{label} assessed numeric value must be nonnegative."))
    if True:
        domain = requirement["domain"]
        if domain == D1:
            issues.extend(
                _d1_observation_issues(
                    observation, requirement, document, arm, _species_model_branch_key(document), _target_identity_fields(document)
                )
            )
        elif domain == D2:
            issues.extend(_d2_observation_issues(observation, requirement, assay, document, arm))
        elif domain == D3:
            issues.extend(_d3_observation_issues(observation, requirement, assay))
        elif domain == D4:
            issues.extend(_d4_observation_issues(observation, requirement, assay))
        elif domain == D5:
            issues.extend(_d5_observation_issues(observation, requirement, document))
        elif domain == D6:
            issues.extend(_d6_observation_issues(observation, requirement, document, unit, d6_coverage_by_location))
    return issues


def _observation_issues(
    observation: Mapping[str, Any], requirement: Mapping[str, Any], assay: Mapping[str, Any],
    arm: Mapping[str, Any], unit: Mapping[str, Any], document: Mapping[str, Any],
    d6_coverage_by_location: Mapping[tuple[str, str, str, Decimal], Sequence[Mapping[str, Any]]] | None = None,
    *,
    analyzed_unit_set: Collection[str] | None = None,
    schedule_set: Collection[tuple[Decimal, str]] | None = None,
    expected_signatures: Mapping[str, str | None] | None = None,
) -> list[tuple[str, str]]:
    issues: list[tuple[str, str]] = []
    label = f"Observation {observation['observation_id']}"
    if (
        not _provenance_is_measured(observation)
        or not observation["direct_empirical"] or not observation["direct_measurement"]
    ):
        issues.append(("nonmeasured_or_indirect_record", f"{label} lacks direct measured provenance/flags."))
    if observation["unit_id"] not in (analyzed_unit_set if analyzed_unit_set is not None else arm["analyzed_unit_ids"]):
        issues.append(
            ("observation_unit_not_analyzed", f"{label} unit {observation['unit_id']} is not in arm {arm['arm_id']} analyzed set.")
        )
    root_branch_key = _species_model_branch_key(document)
    root_target_fields = _target_identity_fields(document)
    if observation["species_model_branch_identity"] != root_branch_key:
        issues.append(("scope_identity_mismatch", f"{label} species/model/branch identity does not match the report scope."))
    if observation["target_population_id"] != document["target_population_id"]:
        issues.append(("target_population_mismatch", f"{label} target_population_id does not match the report target population."))
    if (
        observation["target_cell_identity"] is None
        or observation["target_cell_identity_basis"] not in DIRECT_TARGET_CELL_IDENTITY_BASES
    ):
        issues.append(("target_cell_identity_not_direct", f"{label} requires a direct target-cell identity marker/genotype basis."))
    if observation["ploidy_context"] in {"unknown", "not_applicable"}:
        issues.append(("ploidy_context_missing", f"{label} requires declared ploidy context."))
    if any(observation[key] != value for key, value in root_target_fields.items()):
        issues.append(("target_scope_binding_mismatch", f"{label} target tissue/cell/compartment/region/construct/body-site fields do not match the report scope."))
    if observation["route"] != document["index_exposure"]["route"]:
        issues.append(("route_mismatch", f"{label} route does not match index_exposure.route."))
    if observation["administration_times_mirror"] != document["index_exposure"]["administration_times"]:
        issues.append(("administration_times_mirror_mismatch", f"{label} administration_times_mirror does not match index_exposure."))
    resolved_signatures = (
        expected_signatures
        if expected_signatures is not None
        else _component_signatures_for_keys(document["index_exposure"], arm["component_keys"])
    )
    actual_signatures = {
        "editor": observation["editor_component_signature"],
        "vector": observation["vector_component_signature"],
        "guide_rna": observation["guide_component_signature"],
        "cell_product": observation["product_component_signature"],
        "formulation": observation["formulation_component_signature"],
    }
    if actual_signatures != resolved_signatures:
        issues.append(("component_signature_mismatch", f"{label} component signatures do not match its arm-scoped exposure components."))
    if observation["nested_sampling_declared"] is None:
        issues.append(("nested_sampling_not_declared", f"{label} requires explicit nested_sampling_declared boolean."))
    forbidden_identity = _forbidden_target_cell_identity_tokens(document)
    if (
        observation["target_cell_identity"] is not None
        and _normalized_identity_token(observation["target_cell_identity"]) in forbidden_identity
    ):
        issues.append(("target_identity_not_orthogonal", f"{label} target-cell identity must be orthogonal to treatment/edit/reporter identity."))
    if (
        unit["followup_exit_time"] is not None
        and observation["actual_time"] > unit["followup_exit_time"]
        and observation["status"] == "measured"
        and not (
            observation["domain"] == D6
            and observation["role"] == "common_completers_attrition_loss"
        )
    ):
        issues.append(("observation_after_followup_exit", f"{label} measured observation occurs after the unit follow-up exit time."))
    issues.extend(_measurement_issues(
        observation, assay, requirement, arm, unit, document, d6_coverage_by_location, schedule_set
    ))
    return issues


def _qc_assessment_rows(
    registries: Mapping[str, Any], indexes: Mapping[str, Any],
) -> list[dict[str, Any]]:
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
            reasons.append(_truncate_utf8_bytes(f"QC {qc['qc_id']} does not mirror requirement/assay/arm/stratum/cohort identity."))
        if qc["component"] not in QC_PROFILE_COMPONENTS.get(assay["qc_profile"], frozenset()):
            codes.append("unexpected_qc_component")
            reasons.append(_truncate_utf8_bytes(f"QC {qc['qc_id']} component is outside assay qc_profile."))
        if qc["status"] != "passed":
            codes.append("invalid_qc")
            reasons.append(_truncate_utf8_bytes(f"QC {qc['qc_id']} status is {qc['status']}, not passed."))
        if not _provenance_is_measured(qc) or not qc["direct_empirical"] or not qc["direct_measurement"]:
            codes.append("invalid_qc")
            reasons.append(_truncate_utf8_bytes(f"QC {qc['qc_id']} lacks direct measured provenance/flags."))
        rows.append({
            **qc,
            "declared_status": qc["status"],
            "qc_complete": not codes,
            "blocking_codes": sorted(set(codes)),
            "blocking_reasons": sorted(set(reasons)),
        })
    return rows


def _add_design_reporting_issues(registries: Mapping[str, Any], issues: _Issues) -> None:
    report = registries["design_reporting"]
    if not _provenance_is_measured(report):
        issues.add("design_reporting_provenance_not_measured", "Design/reporting inventory provenance is not measured.")
    if report["sample_size_rationale_status"] != "declared_complete":
        issues.add("missing_sample_size_rationale", "Sample-size rationale is incomplete; independent-unit floor is never power.")
    if report["allocation_reporting_status"] != "declared_complete":
        issues.add("missing_allocation_reporting", "Allocation/exclusion/follow-up reporting is incomplete.")
    if report["blinding_reporting_status"] != "declared_complete":
        issues.add("missing_blinding_reporting", "Outcome/assay review reporting is incomplete.")


def _add_observational_issues(registries: Mapping[str, Any], issues: _Issues) -> None:
    observation = registries["observational_design"]
    if observation is None:
        return
    if observation["design_type"] in NEW_USER_DESIGN_TYPES and not observation["time_zero_aligned"]:
        issues.add("observational_time_zero_not_aligned", "Incident new-user observational design requires aligned time zero for index and comparator.")
    for field_name, code, message in (
        ("time_zero_aligned", "observational_time_zero_not_aligned", "Human observational design requires aligned time zero for index and comparator."),
        ("followup_aligned", "observational_followup_not_aligned", "Human observational design requires aligned follow-up for index and comparator."),
    ):
        if not observation[field_name]:
            issues.add(code, message)
    if not observation["exposure_observed"]:
        issues.add("observational_exposure_not_observed", "Human observational design requires explicitly observed exposure.")
    if not observation["confounding_control_assessed"] or not observation["confounding_method"].strip():
        issues.add("observational_confounding_not_handled", "Human observational design requires confounding-control fields/method.")
    for field_name in ("comparator_definition", "index_definition", "calendar_time_handling", "confounding_method"):
        if not observation[field_name].strip():
            issues.add("observational_definition_missing", f"Human observational design requires nonempty {field_name}.")
    if not _provenance_is_measured(observation):
        issues.add("observational_provenance_not_measured", "Observational design provenance is not measured.")
    for arm in registries["arms"]:
        if arm["allocation_basis"] == "observed_exposure" and arm["allocation_blinding_declared"]:
            issues.add(
                "observational_allocation_blinding_declared",
                f"Arm {_compact_diagnostic_token(arm['arm_id'])} uses observed_exposure and cannot declare allocation blinding.",
            )


def _add_allocation_issues(
    arm: Mapping[str, Any], units: Mapping[str, Mapping[str, Any]], independence: Mapping[str, Any],
    issues: _Issues,
) -> None:
    row = _allocation_conservation_row(arm)
    arm_id = arm["arm_id"]
    if row["not_allocated_n"]:
        issues.add(
            "enrolled_not_allocated",
            f"Arm {_compact_diagnostic_token(arm_id)} has enrolled units not allocated: "
            f"{_compact_diagnostic_collection(row['not_allocated_unit_ids'])}.",
        )
    if not row["enrollment_allocation_conservation"]:
        allocated_not_enrolled = set(row["allocated_unit_ids"]) - set(row["enrolled_unit_ids"])
        issues.add(
            "enrollment_allocation_conservation",
            f"Arm {_compact_diagnostic_token(arm_id)} enrolled and allocated unit sets do not conserve; "
            f"enrolled_not_allocated={_compact_diagnostic_collection(row['not_allocated_unit_ids'])} "
            f"allocated_not_enrolled={_compact_diagnostic_collection(allocated_not_enrolled)}.",
        )
    if not row["allocation_partition_conservation"]:
        issues.add(
            "allocation_conservation",
            f"Arm {_compact_diagnostic_token(arm_id)} allocated units do not exactly conserve into analyzed/excluded/unknown.",
        )
    if row["unknown_analysis_n"]:
        issues.add(
            "unresolved_unknown_analysis_units",
            f"Arm {_compact_diagnostic_token(arm_id)} retains unknown analysis units: "
            f"{_compact_diagnostic_collection(row['unknown_analysis_unit_ids'])}.",
        )
    allocated_clusters = independence["allocated_independent_component_n"]
    analyzed_clusters = independence["analyzed_independent_component_n"]
    if row["analyzed_n"] < 2 or analyzed_clusters < 2:
        issues.add(
            "analysis_independent_unit_floor",
            f"Arm {_compact_diagnostic_token(arm_id)} requires at least two genuinely independent analyzed units/components; "
            f"found n={row['analyzed_n']} components={analyzed_clusters}.",
        )
    if row["allocated_n"] < 2 or allocated_clusters < 2:
        issues.add(
            "allocation_independent_unit_floor",
            f"Arm {_compact_diagnostic_token(arm_id)} requires at least two genuinely independent allocated units/components; "
            f"found n={row['allocated_n']} components={allocated_clusters}.",
        )
    for unit_id in sorted(row["allocated_unit_ids"]):
        unit = units[unit_id]
        if unit["followup_disposition"] in FOLLOWUP_DISPOSITION_REQUIRING_EXIT:
            if unit["followup_exit_time"] is None or unit["followup_exit_reason"] is None:
                issues.add(
                    "followup_exit_missing",
                    f"Arm {_compact_diagnostic_token(arm_id)} unit {_compact_diagnostic_token(unit_id)} disposition "
                    f"{unit['followup_disposition']} requires followup_exit_time and followup_exit_reason.",
                )
        elif unit["followup_disposition"] == "completed":
            if (unit["followup_exit_time"] is None) != (unit["followup_exit_reason"] is None):
                issues.add(
                    "followup_exit_pair_mismatch",
                    f"Arm {_compact_diagnostic_token(arm_id)} completed unit {_compact_diagnostic_token(unit_id)} must declare both followup exit fields or neither.",
                )


def _add_cross_arm_alias_issues(registries: Mapping[str, Any], budget: _WorkBudget, issues: _Issues) -> None:
    components = _index_records(registries["assignment_components"], "component_id")
    units = _index_records(registries["units"], "unit_id")
    work = len(registries["strata"]) * len(registries["arms"])
    for arm in registries["arms"]:
        work += len(arm["allocated_unit_ids"]) + sum(
            len(units[unit_id]["assignment_component_ids"]) for unit_id in arm["allocated_unit_ids"]
        )
    budget.charge_graph(work)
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
                issues.add(
                    "cross_arm_assignment_alias",
                    f"Clustering assignment component {_compact_diagnostic_token(component_id)} is shared across arms "
                    f"{_compact_diagnostic_collection(arm_ids)} in stratum {_compact_diagnostic_token(stratum['stratum_id'])}.",
                )


def _add_d1_specific_issues(
    document: Mapping[str, Any], registries: Mapping[str, Any], independence_by_arm: Mapping[str, Mapping[str, Any]],
    budget: _WorkBudget, issues: _Issues,
    observation_issue_map: Mapping[str, Sequence[tuple[str, str]]] | None = None,
    req_base_issues: Mapping[str, Sequence[tuple[str, str]]] | None = None,
) -> None:
    arms = registries["arms"]
    strata = registries["strata"]
    units = _index_records(registries["units"], "unit_id")
    if not strata or not arms:
        issues.add(
            "no_declared_native_arms_or_strata",
            "D1 requires declared native strata and arms; empty structure cannot establish baseline target population evidence.",
        )
        return
    _add_design_reporting_issues(registries, issues)
    if document["design_class"] == "human_observational":
        _add_observational_issues(registries, issues)
    control_scope = document["research_scope"]["control_scope"]
    if not any(entry["required"] for entry in control_scope.values()):
        issues.add(
            "control_scope_requires_control",
            "At least one control kind must be prospectively declared required by the control scope.",
        )
    for stratum in strata:
        stratum_id = stratum["stratum_id"]
        stratum_arms = [arm for arm in arms if arm["stratum_id"] == stratum_id]
        if not any(arm["exposure_group"] == "treated" for arm in stratum_arms):
            issues.add(
                "required_treated_arm_missing",
                f"Stratum {_compact_diagnostic_token(stratum_id)} lacks a treated arm.",
            )
        if not any(arm["exposure_group"] == "control" for arm in stratum_arms):
            issues.add(
                "matched_comparator_arm_missing",
                f"Stratum {_compact_diagnostic_token(stratum_id)} lacks a contemporaneous matched control arm.",
            )
        for arm in stratum_arms:
            if arm["exposure_group"] == "control":
                kind = arm["control_kind"]
                if kind not in control_scope:
                    issues.add(
                        "undeclared_control_kind",
                        f"Control arm {_compact_diagnostic_token(arm['arm_id'])} kind {kind} is not declared in research_scope.control_scope.",
                    )
        present_control_kinds = {
            arm["control_kind"] for arm in stratum_arms if arm["exposure_group"] == "control"
        }
        for kind, entry in sorted(control_scope.items()):
            if entry["required"] and kind not in present_control_kinds:
                issues.add(
                    "required_control_arm_missing",
                    f"Stratum {_compact_diagnostic_token(stratum_id)} lacks required {kind} control arm.",
                )
    for arm in arms:
        arm_ind = independence_by_arm.get(arm["arm_id"])
        if arm_ind is None:
            continue
        _add_allocation_issues(arm, units, arm_ind, issues)
    _add_cross_arm_alias_issues(registries, budget, issues)
    spatial_scope = document["research_scope"]["spatial_scope"]
    if not spatial_scope["region_ids"]:
        issues.add(
            "d5_declared_region_scope_missing",
            "Spatial scope must declare at least one region/compartment/niche/construct; region count is not universally fixed.",
        )
    if document["model_class"] == "ex_vivo":
        assays_by_id = _index_records(registries["assays"], "assay_id")
        observation_issue_map = observation_issue_map or {}
        req_base_issues = req_base_issues or {}
        eligible = [
            observation for observation in registries["observations"]
            if observation["status"] == "measured"
            and observation["assay_id"] in assays_by_id
            and not observation_issue_map.get(observation["observation_id"])
            and not req_base_issues.get(observation["requirement_id"])
        ]
        product_chain_eligible = any(
            observation["domain"] in EX_VIVO_PRODUCT_DOMAINS
            and assays_by_id[observation["assay_id"]]["system_context"] == "ex_vivo_product"
            for observation in eligible
        )
        recipient_d5_eligible = any(
            observation["domain"] == D5
            and assays_by_id[observation["assay_id"]]["system_context"] == "in_vivo"
            and assays_by_id[observation["assay_id"]]["post_administration_in_vivo"]
            for observation in eligible
        )
        recipient_d6_eligible = any(
            observation["domain"] == D6
            and observation["role"] in D6_RECIPIENT_CHAIN_ROLES
            and assays_by_id[observation["assay_id"]]["system_context"] == "in_vivo"
            and assays_by_id[observation["assay_id"]]["post_administration_in_vivo"]
            for observation in eligible
        )
        if not product_chain_eligible:
            issues.add(
                "ex_vivo_product_chain_missing",
                "Ex-vivo native scope requires fully eligible measured ex_vivo_product evidence; recipient/engraftment measurements cannot substitute for the modified product chain.",
            )
        if not (recipient_d5_eligible and recipient_d6_eligible):
            issues.add(
                "ex_vivo_recipient_chain_missing",
                "Ex-vivo native scope requires fully eligible measured in_vivo recipient/engraftment evidence for D5 and D6 coverage/persistence; modified-product measurements cannot substitute for the recipient chain.",
            )


def _observations_by_role_location(
    registries: Mapping[str, Any], domain: str, role: str,
) -> dict[tuple[str, str, str, Decimal], list[Mapping[str, Any]]]:
    result: dict[tuple[str, str, str, Decimal], list[Mapping[str, Any]]] = {}
    for observation in registries["observations"]:
        if observation["domain"] != domain or observation["role"] != role:
            continue
        key = (
            observation["arm_id"], observation["stratum_id"], observation["unit_id"],
            observation["scheduled_time"],
        )
        result.setdefault(key, []).append(observation)
    return result


def _d2_reach_state(observation: Mapping[str, Any]) -> str:
    if (
        observation["detection_status"] in {"below_lod", "below_loq"}
        or observation["reached_count"] is None
    ):
        return "bound_or_null"
    if observation["reached_count"] > 0:
        return "positive"
    return "zero"


def _reach_count_state(value: int | None) -> str:
    if value is None:
        return "bound_or_null"
    return "positive" if value > 0 else "zero"


def _intended_edit_state(observation: Mapping[str, Any], fields: tuple[str, str, str]) -> str:
    if observation["detection_status"] in {"below_lod", "below_loq"}:
        return "bound_or_null"
    values = [observation[field] for field in fields]
    if any(value is None for value in values):
        return "bound_or_null"
    if any(value > 0 for value in values):
        return "positive"
    return "zero"


def _cross_d2_d3_d4_issues(
    document: Mapping[str, Any], registries: Mapping[str, Any],
    observation_issue_map: dict[str, list[tuple[str, str]]] | None = None,
) -> dict[str, list[tuple[str, str]]]:
    result: dict[str, list[tuple[str, str]]] = {D2: [], D3: [], D4: []}

    def add_shared_issue(
        domains: tuple[str, ...], code: str, message: str,
        observations: Sequence[Mapping[str, Any]],
    ) -> None:
        for domain in domains:
            result[domain].append((code, message))
        if observation_issue_map is not None:
            for observation in observations:
                observation_issue_map.setdefault(observation["observation_id"], []).append(
                    (code, message)
                )

    d2_reach = _observations_by_role_location(registries, D2, "target_cell_reach_primary_time")
    d2_denominator = _observations_by_role_location(registries, D2, "treated_comparator_reach_denominator")
    d2_reach_role_maps = (
        (D2_REACH_ROLES[0], d2_reach),
        (D2_REACH_ROLES[1], d2_denominator),
    )
    d3_roles = (
        "cell_resolved_intended_edit",
        "diploid_both_allele_state_separation",
        "bulk_proxy_exclusion_and_validated_equivalent",
    )
    d3_maps = {role: _observations_by_role_location(registries, D3, role) for role in d3_roles}
    d4_count_roles = (
        "mutually_exclusive_target_partition",
        "allele_state_partition_conservation",
        "detection_state_visibility",
    )
    d4_maps = {role: _observations_by_role_location(registries, D4, role) for role in d4_count_roles}
    d2_primary = d2_reach
    d3_primary = d3_maps["cell_resolved_intended_edit"]
    d4_primary = d4_maps["mutually_exclusive_target_partition"]

    for key in sorted(d2_primary.keys() & d2_denominator.keys()):
        primary = d2_primary[key][0]
        denominator = d2_denominator[key][0]
        primary_state = _d2_reach_state(primary)
        denominator_state = _d2_reach_state(denominator)
        if primary_state != denominator_state:
            add_shared_issue(
                (D2,), "d2_role_denominator_mismatch",
                f"D2 reach role and comparator-denominator role have incompatible bound/null/positive states "
                f"({primary_state} vs {denominator_state}) for "
                f"arm {_compact_diagnostic_token(key[0])} unit {_compact_diagnostic_token(key[2])} "
                f"at time {_compact_diagnostic_decimal(key[3])}.",
                (primary, denominator),
            )
        else:
            for field_name in ("target_count", "reached_count"):
                left, right = primary[field_name], denominator[field_name]
                if left is not None and right is not None and left != right:
                    add_shared_issue(
                        (D2,), "d2_role_denominator_mismatch",
                        f"D2 reach role and comparator-denominator role disagree on {field_name} for "
                        f"arm {_compact_diagnostic_token(key[0])} unit {_compact_diagnostic_token(key[2])} "
                        f"at time {_compact_diagnostic_decimal(key[3])}.",
                        (primary, denominator),
                    )
                    break
    treated_arms = [arm for arm in registries["arms"] if arm["exposure_group"] == "treated"]
    for arm in treated_arms:
        matched = [
            candidate for candidate in registries["arms"]
            if candidate["exposure_group"] == "control"
            and candidate["stratum_id"] == arm["stratum_id"]
            and candidate["cohort_id"] == arm["cohort_id"]
        ]
        if not matched:
            result[D2].append((
                "matched_comparator_arm_missing",
                f"Treated arm {_compact_diagnostic_token(arm['arm_id'])} lacks a contemporaneous matched control arm in its stratum/cohort.",
            ))
    for role in d3_roles[1:]:
        for key in sorted(d3_primary.keys() & d3_maps[role].keys()):
            primary = d3_primary[key][0]
            other = d3_maps[role][key][0]
            for field_name in (
                "target_count", "reached_count", "intended_edited_count",
                "monoallelic_intended_count", "biallelic_intended_count",
                "allele_state_declared",
            ):
                if primary[field_name] != other[field_name]:
                    add_shared_issue(
                        (D3,), "d3_role_consistency_mismatch",
                        f"D3 role {role} does not match the primary cell-resolved intended-edit record on {field_name}.",
                        (primary, other),
                    )
                    break
    for d2_role, d2_role_map in d2_reach_role_maps:
        for key in sorted(d2_role_map.keys() & d3_primary.keys()):
            d2_obs = d2_role_map[key][0]
            d3_obs = d3_primary[key][0]
            for field_name, code in (
                ("target_count", "d2_d3_target_denominator_mismatch"),
                ("reached_count", "d2_d3_reached_denominator_mismatch"),
            ):
                left, right = d2_obs[field_name], d3_obs[field_name]
                if left is not None and right is not None and left != right:
                    message = (
                        f"D2 {d2_role} and D3 do not share the same exact baseline {field_name} for arm "
                        f"{_compact_diagnostic_token(key[0])} unit {_compact_diagnostic_token(key[2])} "
                        f"at time {_compact_diagnostic_decimal(key[3])}; no subtraction or pooling is allowed."
                    )
                    add_shared_issue((D2, D3), code, message, (d2_obs, d3_obs))
            if (
                d2_obs["reached_count"] is not None and d3_obs["intended_edited_count"] is not None
                and d3_obs["intended_edited_count"] > d2_obs["reached_count"]
            ):
                message = (
                    f"D3 intended_edited_count exceeds D2 {d2_role} reached_count for arm "
                    f"{_compact_diagnostic_token(key[0])} unit {_compact_diagnostic_token(key[2])} "
                    f"at time {_compact_diagnostic_decimal(key[3])}."
                )
                add_shared_issue(
                    (D2, D3), "d3_intended_exceeds_d2_reach", message, (d2_obs, d3_obs),
                )
            d2_state = _d2_reach_state(d2_obs)
            d3_reach_state = _reach_count_state(d3_obs["reached_count"])
            if d2_state != d3_reach_state:
                if d2_state == "bound_or_null" and d3_reach_state == "positive":
                    code = "d2_d3_bound_null_vs_positive_reach"
                    message = (
                        f"D2 {d2_role} below-LOD/null reached_count cannot coexist with positive D3 reached_count for arm "
                        f"{_compact_diagnostic_token(key[0])} unit {_compact_diagnostic_token(key[2])} "
                        f"at time {_compact_diagnostic_decimal(key[3])}; exact same binding is contradicted."
                    )
                else:
                    code = "d2_d3_reach_state_mismatch"
                    message = (
                        f"D2 {d2_role} reach state ({d2_state}) is incompatible with D3 reached_count state ({d3_reach_state}) for arm "
                        f"{_compact_diagnostic_token(key[0])} unit {_compact_diagnostic_token(key[2])} "
                        f"at time {_compact_diagnostic_decimal(key[3])}."
                    )
                add_shared_issue((D2, D3), code, message, (d2_obs, d3_obs))
    for role in d4_count_roles[1:]:
        for key in sorted(d4_primary.keys() & d4_maps[role].keys()):
            primary = d4_primary[key][0]
            other = d4_maps[role][key][0]
            for field_name in (
                "partition_target_count", "partition_reached_count", "partition_edited_count",
                "partition_unedited_count", "partition_bystander_count", "partition_indel_count",
                "partition_ambiguous_count", "partition_monoallelic_intended_count",
                "partition_biallelic_intended_count", "partition_allele_state_declared",
            ):
                if primary[field_name] != other[field_name]:
                    add_shared_issue(
                        (D4,), "d4_role_partition_mismatch",
                        f"D4 role {role} does not match the primary exclusive target partition on {field_name}.",
                        (primary, other),
                    )
                    break
    for d2_role, d2_role_map in d2_reach_role_maps:
        for key in sorted(d2_role_map.keys() & d4_primary.keys()):
            d2_obs = d2_role_map[key][0]
            d4_obs = d4_primary[key][0]
            for d2_field, d4_field, code in (
                ("target_count", "partition_target_count", "d2_d4_target_denominator_mismatch"),
                ("reached_count", "partition_reached_count", "d2_d4_reached_denominator_mismatch"),
            ):
                left, right = d2_obs[d2_field], d4_obs[d4_field]
                if left is not None and right is not None and left != right:
                    message = (
                        f"D2 {d2_role} and D4 do not share the same exact baseline {d2_field} for arm "
                        f"{_compact_diagnostic_token(key[0])} unit {_compact_diagnostic_token(key[2])} "
                        f"at time {_compact_diagnostic_decimal(key[3])}."
                    )
                    add_shared_issue((D2, D4), code, message, (d2_obs, d4_obs))
            d2_state = _d2_reach_state(d2_obs)
            d4_reach_state = _reach_count_state(d4_obs["partition_reached_count"])
            if d2_state != d4_reach_state:
                if d2_state == "bound_or_null" and d4_reach_state == "positive":
                    code = "d2_d4_bound_null_vs_positive_reach"
                    message = (
                        f"D2 {d2_role} below-LOD/null reached_count cannot coexist with positive D4 partition_reached_count for arm "
                        f"{_compact_diagnostic_token(key[0])} unit {_compact_diagnostic_token(key[2])} "
                        f"at time {_compact_diagnostic_decimal(key[3])}; exact same binding is contradicted."
                    )
                else:
                    code = "d2_d4_reach_state_mismatch"
                    message = (
                        f"D2 {d2_role} reach state ({d2_state}) is incompatible with D4 partition_reached_count state ({d4_reach_state}) for arm "
                        f"{_compact_diagnostic_token(key[0])} unit {_compact_diagnostic_token(key[2])} "
                        f"at time {_compact_diagnostic_decimal(key[3])}."
                    )
                add_shared_issue((D2, D4), code, message, (d2_obs, d4_obs))
    for key in sorted(d3_primary.keys() & d4_primary.keys()):
        d3_obs = d3_primary[key][0]
        d4_obs = d4_primary[key][0]
        for d3_field, d4_field, code in (
            ("target_count", "partition_target_count", "d3_d4_target_denominator_mismatch"),
            ("reached_count", "partition_reached_count", "d3_d4_reached_denominator_mismatch"),
        ):
            left, right = d3_obs[d3_field], d4_obs[d4_field]
            if left is not None and right is not None and left != right:
                message = (
                    f"D3 and D4 do not share the same exact baseline {d3_field} for arm "
                    f"{_compact_diagnostic_token(key[0])} unit {_compact_diagnostic_token(key[2])} "
                    f"at time {_compact_diagnostic_decimal(key[3])}."
                )
                add_shared_issue((D3, D4), code, message, (d3_obs, d4_obs))
        if (
            d3_obs["intended_edited_count"] is not None
            and d4_obs["partition_edited_count"] is not None
            and d4_obs["partition_edited_count"] > d3_obs["intended_edited_count"]
        ):
            message = (
                f"D4 intended-only clean partition exceeds D3 all-intended cell count for arm "
                f"{_compact_diagnostic_token(key[0])} unit {_compact_diagnostic_token(key[2])} "
                f"at time {_compact_diagnostic_decimal(key[3])}; intended_only <= intended_edited is required."
            )
            add_shared_issue((D3, D4), "intended_only_exceeds_intended_edited", message, (d3_obs, d4_obs))
        for d3_field, d4_field, label in (
            ("monoallelic_intended_count", "partition_monoallelic_intended_count", "monoallelic"),
            ("biallelic_intended_count", "partition_biallelic_intended_count", "biallelic"),
        ):
            left, right = d3_obs[d3_field], d4_obs[d4_field]
            if left is not None and right is not None and right > left:
                message = (
                    f"D4 clean {label} intended subset exceeds D3 {label} intended count for arm "
                    f"{_compact_diagnostic_token(key[0])} unit {_compact_diagnostic_token(key[2])} "
                    f"at time {_compact_diagnostic_decimal(key[3])}; clean subset cannot exceed the corresponding D3 allele state."
                )
                add_shared_issue((D3, D4), "d4_allele_state_exceeds_d3_allele_state", message, (d3_obs, d4_obs))
        if (
            d3_obs["allele_state_declared"] is not True
            or d4_obs["partition_allele_state_declared"] is not True
            or d3_obs["allele_state_declared"] != d4_obs["partition_allele_state_declared"]
        ):
            message = (
                f"D3 and D4 require compatible true allele-state declarations for arm "
                f"{_compact_diagnostic_token(key[0])} unit {_compact_diagnostic_token(key[2])} "
                f"at time {_compact_diagnostic_decimal(key[3])}."
            )
            add_shared_issue((D3, D4), "d3_d4_allele_state_declaration_incompatible", message, (d3_obs, d4_obs))
        d3_reach_state = _reach_count_state(d3_obs["reached_count"])
        d4_reach_state = _reach_count_state(d4_obs["partition_reached_count"])
        if d3_reach_state != d4_reach_state:
            add_shared_issue(
                (D3, D4), "d3_d4_reach_state_mismatch",
                f"D3 reached_count state ({d3_reach_state}) is incompatible with D4 partition_reached_count state ({d4_reach_state}) for arm "
                f"{_compact_diagnostic_token(key[0])} unit {_compact_diagnostic_token(key[2])} "
                f"at time {_compact_diagnostic_decimal(key[3])}.",
                (d3_obs, d4_obs),
            )
        d3_edit_state = _intended_edit_state(
            d3_obs, ("intended_edited_count", "monoallelic_intended_count", "biallelic_intended_count")
        )
        d4_edit_state = _intended_edit_state(
            d4_obs, (
                "partition_edited_count",
                "partition_monoallelic_intended_count",
                "partition_biallelic_intended_count",
            ),
        )
        bystander_or_indel = (
            (d4_obs["partition_bystander_count"] or 0) + (d4_obs["partition_indel_count"] or 0) > 0
        )
        if d3_edit_state != d4_edit_state and not (
            d3_edit_state == "positive" and d4_edit_state == "zero" and bystander_or_indel
        ):
            if d3_edit_state == "bound_or_null" and d4_edit_state == "positive":
                code = "d3_d4_bound_null_vs_positive_intended"
                message = (
                    f"D3 below-LOD/null intended counts cannot coexist with D4 positive intended-only counts for arm "
                    f"{_compact_diagnostic_token(key[0])} unit {_compact_diagnostic_token(key[2])} "
                    f"at time {_compact_diagnostic_decimal(key[3])}."
                )
            else:
                code = "d3_d4_edit_state_mismatch"
                message = (
                    f"D3 intended-edit state ({d3_edit_state}) is incompatible with D4 intended-only partition state ({d4_edit_state}) for arm "
                    f"{_compact_diagnostic_token(key[0])} unit {_compact_diagnostic_token(key[2])} "
                    f"at time {_compact_diagnostic_decimal(key[3])}."
                )
            add_shared_issue((D3, D4), code, message, (d3_obs, d4_obs))
    return result


def _add_d5_specific_issues(
    document: Mapping[str, Any], registries: Mapping[str, Any], issues: _Issues,
) -> None:
    scope = document["research_scope"]["spatial_scope"]
    declared_regions = scope["region_ids"]
    minimum = scope["minimum_region_fraction"]
    if not declared_regions:
        issues.add(
            "d5_declared_region_scope_missing",
            "Spatial scope must declare at least one region/compartment/niche/construct.",
        )
        return
    coverage_role = "per_region_compartment_niche_construct_coverage"
    coverage_by_key: dict[tuple[str, str, str, Decimal], dict[str, Mapping[str, Any]]] = {}
    for observation in registries["observations"]:
        if observation["domain"] != D5 or observation["role"] != coverage_role:
            continue
        key = (
            observation["arm_id"], observation["stratum_id"], observation["unit_id"],
            observation["scheduled_time"],
        )
        region_id = observation["region_id"]
        if region_id is not None:
            coverage_by_key.setdefault(key, {})[region_id] = observation
    quantiles_by_key: dict[tuple[str, str, str, Decimal], list[Mapping[str, Any]]] = {}
    heterogeneity_by_key: dict[tuple[str, str, str, Decimal], list[Mapping[str, Any]]] = {}
    for observation in registries["observations"]:
        if observation["domain"] != D5:
            continue
        key = (
            observation["arm_id"], observation["stratum_id"], observation["unit_id"],
            observation["scheduled_time"],
        )
        if observation["role"] == "declared_minimum_and_quantiles":
            quantiles_by_key.setdefault(key, []).append(observation)
        elif observation["role"] == "sectoral_skip_heterogeneity_visibility":
            heterogeneity_by_key.setdefault(key, []).append(observation)
    for key in sorted(
        set(coverage_by_key) | set(quantiles_by_key) | set(heterogeneity_by_key)
    ):
        key_label = (
            f"arm {_compact_diagnostic_token(key[0])} unit {_compact_diagnostic_token(key[2])} "
            f"at time {_compact_diagnostic_decimal(key[3])}"
        )
        regions = coverage_by_key.get(key, {})
        missing_regions = set(declared_regions) - set(regions)
        if missing_regions:
            issues.add(
                "d5_region_coverage_missing",
                f"D5 {key_label} lacks declared region/compartment/niche/construct coverage for "
                f"{_compact_diagnostic_collection(missing_regions)}; a global mean cannot rescue a missing region.",
            )
        fractions = {
            region_id: observation["region_coverage_fraction"]
            for region_id, observation in regions.items()
            if observation["region_coverage_fraction"] is not None
        }
        unresolved_regions = {
            region_id for region_id in declared_regions
            if (
                region_id not in regions
                or regions[region_id]["status"] != "measured"
                or regions[region_id]["detection_status"] in {"below_lod", "below_loq"}
                or regions[region_id]["region_coverage_fraction"] is None
                or regions[region_id]["region_coverage_count"] is None
            )
        }
        for quantile_observation in quantiles_by_key.get(key, []):
            observed_min = quantile_observation["observed_minimum_fraction"]
            quantile_values = quantile_observation["quantile_values"]
            if observed_min is None:
                if unresolved_regions and quantile_values:
                    issues.add(
                        "d5_unresolved_region_exact_summary",
                        f"D5 {key_label} has below-LOD/null or unresolved declared regions "
                        f"{_compact_diagnostic_collection(unresolved_regions)} and cannot claim exact quantiles.",
                    )
                continue
            if observed_min < minimum:
                issues.add(
                    "d5_declared_minimum_not_met",
                    f"D5 {key_label} observed minimum {_compact_diagnostic_decimal(observed_min)} is below "
                    f"the declared minimum_region_fraction {_compact_diagnostic_decimal(minimum)}.",
                )
            if any(fraction < minimum for fraction in fractions.values()):
                issues.add(
                    "d5_declared_minimum_not_met",
                    f"D5 {key_label} has at least one region below the declared minimum_region_fraction "
                    f"{_compact_diagnostic_decimal(minimum)}; no mean rescue is allowed.",
                )
            if unresolved_regions:
                issues.add(
                    "d5_unresolved_region_exact_summary",
                    f"D5 {key_label} has below-LOD/null or unresolved declared regions "
                    f"{_compact_diagnostic_collection(unresolved_regions)} and cannot claim an exact resolved "
                    "observed minimum/quantile summary.",
                )
            if len(fractions) == len(declared_regions) and not unresolved_regions:
                exact_min = min(fractions.values())
                exact_max = max(fractions.values())
                if observed_min != exact_min:
                    issues.add(
                        "d5_observed_minimum_mismatch",
                        f"D5 {key_label} observed_minimum_fraction must exactly equal the minimum declared-region coverage fraction.",
                    )
                quantile_values = quantile_observation["quantile_values"]
                levels = scope["reported_quantile_levels"]
                if len(quantile_values) == len(levels):
                    for level, value in zip(levels, quantile_values):
                        if value < exact_min or value > exact_max:
                            issues.add(
                                "d5_quantile_out_of_range",
                                f"D5 {key_label} declared quantile value lies outside the observed regional coverage range.",
                            )
                            break
                        if level == 0 and value != exact_min:
                            issues.add(
                                "d5_quantile_boundary_mismatch",
                                f"D5 {key_label} declared level-0 quantile must equal the observed regional minimum.",
                            )
                            break
                        if level == 1 and value != exact_max:
                            issues.add(
                                "d5_quantile_boundary_mismatch",
                                f"D5 {key_label} declared level-1 quantile must equal the observed regional maximum.",
                            )
                            break
        low_regions = {
            region_id for region_id, fraction in fractions.items() if fraction < minimum
        }
        for heterogeneity in heterogeneity_by_key.get(key, []):
            pattern = heterogeneity["regional_pattern"]
            affected = set(heterogeneity["affected_region_ids"])
            if unresolved_regions and pattern == "uniform":
                issues.add(
                    "d5_uniform_with_unresolved_region",
                    f"D5 {key_label} declares a uniform pattern while below-LOD/null or unresolved regions "
                    f"{_compact_diagnostic_collection(unresolved_regions)} cannot support exact uniformity.",
                )
            if unresolved_regions and pattern in {"sectoral_skip", "heterogeneous"} and not unresolved_regions.issubset(affected):
                issues.add(
                    "d5_unresolved_region_affected_missing",
                    f"D5 {key_label} affected_region_ids do not expose below-LOD/null or unresolved regions "
                    f"{_compact_diagnostic_collection(unresolved_regions - affected)}.",
                )
            if low_regions and pattern == "uniform":
                issues.add(
                    "d5_uniform_with_below_minimum_region",
                    f"D5 {key_label} declares a uniform pattern while regions {_compact_diagnostic_collection(low_regions)} fall below the declared minimum.",
                )
            if not low_regions.issubset(affected):
                issues.add(
                    "d5_heterogeneity_affected_missing_low_regions",
                    f"D5 {key_label} affected_region_ids do not expose regions below the declared minimum "
                    f"{_compact_diagnostic_collection(low_regions - affected)}.",
                )
            if pattern == "sectoral_skip":
                required_affected = low_regions | unresolved_regions
                if affected != required_affected:
                    issues.add(
                        "d5_sectoral_skip_affected_mismatch",
                        f"D5 {key_label} sectoral_skip affected_region_ids must exactly match regions below "
                        "the declared minimum plus any below-LOD/null or unresolved regions.",
                    )


def _add_d6_specific_issues(
    document: Mapping[str, Any], registries: Mapping[str, Any], issues: _Issues,
    observation_issue_map: Mapping[str, Sequence[tuple[str, str]]] | None = None,
    req_base_issues: Mapping[str, Sequence[tuple[str, str]]] | None = None,
) -> None:
    _d6_expected_schedule_check(document, issues)
    units = _index_records(registries["units"], "unit_id")
    coverage_by_key: dict[tuple[str, str, str, Decimal], list[Mapping[str, Any]]] = {}
    persistence_by_key: dict[tuple[str, str, str, Decimal], list[Mapping[str, Any]]] = {}
    targets_by_unit: dict[str, set[Decimal | None]] = {}
    for observation in registries["observations"]:
        if observation["domain"] != D6:
            continue
        key = (
            observation["arm_id"], observation["stratum_id"], observation["unit_id"],
            observation["scheduled_time"],
        )
        if observation["role"] in D6_COVERAGE_ROLES:
            coverage_by_key.setdefault(key, []).append(observation)
            target = observation["coverage_target_count"]
            if target is not None:
                targets_by_unit.setdefault(observation["unit_id"], set()).add(target)
        elif observation["role"] in D6_PERSISTENCE_ROLES:
            persistence_by_key.setdefault(key, []).append(observation)
    for unit_id, targets in sorted(targets_by_unit.items()):
        if len(targets) > 1:
            issues.add(
                "d6_target_denominator_changed",
                f"D6 unit {_compact_diagnostic_token(unit_id)} changes its coverage_target_count baseline across timepoints; no time pooling or survivor normalization is allowed.",
            )
    primary_time = document["index_exposure"]["primary_time"]
    baseline_targets: dict[tuple[str, str, str, str], dict[str, int]] = {}
    for observation in registries["observations"]:
        if observation["scheduled_time"] != primary_time:
            continue
        if observation["domain"] == D2 and observation["role"] == "target_cell_reach_primary_time":
            field_name, label = "target_count", "D2"
        elif observation["domain"] == D3 and observation["role"] == "cell_resolved_intended_edit":
            field_name, label = "target_count", "D3"
        elif observation["domain"] == D4 and observation["role"] == "mutually_exclusive_target_partition":
            field_name, label = "partition_target_count", "D4"
        else:
            continue
        value = observation[field_name]
        if value is None:
            continue
        scope_key = (
            observation["arm_id"], observation["stratum_id"], observation["cohort_id"],
            observation["unit_id"],
        )
        baseline_targets.setdefault(scope_key, {})[label] = value
    for key, observations in sorted(coverage_by_key.items()):
        for observation in observations:
            target = observation["coverage_target_count"]
            if target is None:
                continue
            scope_key = (
                observation["arm_id"], observation["stratum_id"], observation["cohort_id"],
                observation["unit_id"],
            )
            for label, baseline in sorted(baseline_targets.get(scope_key, {}).items()):
                if baseline != target:
                    issues.add(
                        "d6_baseline_target_denominator_mismatch",
                        f"D6 coverage_target_count {_compact_diagnostic_token(str(target))} for unit "
                        f"{_compact_diagnostic_token(key[2])} at time {_compact_diagnostic_decimal(key[3])} "
                        f"does not match the same-unit {label} baseline target denominator "
                        f"{_compact_diagnostic_token(str(baseline))}.",
                    )
    for key, observations in sorted(coverage_by_key.items()):
        if len(observations) > 1:
            targets = {observation["coverage_target_count"] for observation in observations}
            counts = {observation["coverage_cell_count"] for observation in observations}
            if len(targets) == 1 and len(counts) == 1:
                pass
            else:
                issues.add(
                    "d6_coverage_role_mismatch",
                    f"D6 coverage/transition roles disagree on exact target or coverage cell counts for "
                    f"arm {_compact_diagnostic_token(key[0])} unit {_compact_diagnostic_token(key[2])} "
                    f"at time {_compact_diagnostic_decimal(key[3])}.",
                )
    for key, observations in sorted(coverage_by_key.items()):
        if key not in persistence_by_key:
            continue
        coverage_obs = observations[0]
        target = coverage_obs["coverage_target_count"]
        count = coverage_obs["coverage_cell_count"]
        coverage_bound_or_null = any(
            observation["status"] != "measured"
            or observation["detection_status"] in {"below_lod", "below_loq"}
            or observation["coverage_cell_count"] is None
            for observation in observations
        )
        for persistence in persistence_by_key[key]:
            if persistence["status"] != "measured":
                continue
            state = persistence["coverage_durability_state"]
            if coverage_bound_or_null:
                if state in {"durable", "lost", "partial"}:
                    issues.add(
                        "d6_coverage_durability_state_bound_mismatch",
                        f"D6 below-LOD/null coverage for unit {_compact_diagnostic_token(key[2])} at time "
                        f"{_compact_diagnostic_decimal(key[3])} cannot claim durable/lost/partial durability; unresolved/unknown state is required.",
                    )
                continue
            if state == "unknown":
                issues.add(
                    "d6_coverage_durability_state_resolved_required",
                    f"D6 measured concrete coverage for unit {_compact_diagnostic_token(key[2])} at time "
                    f"{_compact_diagnostic_decimal(key[3])} requires resolved durable/lost/partial durability, not unknown.",
                )
                continue
            if state not in {"durable", "lost", "partial"}:
                continue
            if count is None or target is None:
                continue
            if state == "durable" and count <= 0:
                issues.add(
                    "d6_coverage_durability_state_count_mismatch",
                    f"D6 coverage_durability_state=durable requires positive cell coverage for unit {_compact_diagnostic_token(key[2])} at time {_compact_diagnostic_decimal(key[3])}.",
                )
            elif state == "lost" and count != 0:
                issues.add(
                    "d6_coverage_durability_state_count_mismatch",
                    f"D6 coverage_durability_state=lost requires coverage_cell_count == 0 for unit {_compact_diagnostic_token(key[2])} at time {_compact_diagnostic_decimal(key[3])}.",
                )
            elif state == "partial" and not (0 < count < target):
                issues.add(
                    "d6_coverage_durability_state_count_mismatch",
                    f"D6 coverage_durability_state=partial requires 0 < coverage_cell_count < coverage_target_count for unit {_compact_diagnostic_token(key[2])} at time {_compact_diagnostic_decimal(key[3])}.",
                )
    if document["model_class"] == "ex_vivo":
        assays_by_id = _index_records(registries["assays"], "assay_id")
        observation_issue_map = observation_issue_map or {}
        req_base_issues = req_base_issues or {}
        has_recipient_longitudinal = any(
            observation["domain"] == D6
            and observation["role"] in D6_RECIPIENT_CHAIN_ROLES
            and observation["status"] == "measured"
            and observation["assay_id"] in assays_by_id
            and assays_by_id[observation["assay_id"]]["system_context"] == "in_vivo"
            and assays_by_id[observation["assay_id"]]["post_administration_in_vivo"]
            and not observation_issue_map.get(observation["observation_id"])
            and not req_base_issues.get(observation["requirement_id"])
            for observation in registries["observations"]
        )
        if not has_recipient_longitudinal:
            issues.add(
                "ex_vivo_recipient_chain_missing",
                "Ex-vivo longitudinal coverage/persistence requires fully eligible measured in_vivo recipient/engraftment chain evidence.",
            )
    # Explicitly retain attrition and common-completer visibility per unit/time.
    for observation in registries["observations"]:
        if observation["domain"] != D6 or observation["role"] != "common_completers_attrition_loss":
            continue
        unit = units[observation["unit_id"]]
        if unit["followup_disposition"] in FOLLOWUP_DISPOSITION_REQUIRING_EXIT:
            if unit["followup_exit_time"] is None:
                issues.add(
                    "d6_attrition_exit_time_missing",
                    f"D6 unit {_compact_diagnostic_token(unit['unit_id'])} attrition disposition lacks a follow-up exit time.",
                )
            if unit["followup_exit_reason"] is None:
                issues.add(
                    "d6_attrition_exit_reason_missing",
                    f"D6 unit {_compact_diagnostic_token(unit['unit_id'])} attrition disposition lacks a follow-up exit reason.",
                )

def _d5_regional_summary_rows(
    document: Mapping[str, Any], registries: Mapping[str, Any],
) -> list[dict[str, Any]]:
    scope = document["research_scope"]["spatial_scope"]
    declared_regions = scope["region_ids"]
    coverage_role = "per_region_compartment_niche_construct_coverage"
    coverage: dict[tuple[str, str, str, Decimal], dict[str, list[Mapping[str, Any]]]] = {}
    quantiles: dict[tuple[str, str, str, Decimal], list[Mapping[str, Any]]] = {}
    heterogeneity: dict[tuple[str, str, str, Decimal], list[Mapping[str, Any]]] = {}
    for observation in registries["observations"]:
        if observation["domain"] != D5:
            continue
        key = (
            observation["arm_id"], observation["stratum_id"], observation["unit_id"],
            observation["scheduled_time"],
        )
        if observation["role"] == coverage_role and observation["region_id"] is not None:
            coverage.setdefault(key, {}).setdefault(observation["region_id"], []).append(observation)
        elif observation["role"] == "declared_minimum_and_quantiles":
            quantiles.setdefault(key, []).append(observation)
        elif observation["role"] == "sectoral_skip_heterogeneity_visibility":
            heterogeneity.setdefault(key, []).append(observation)
    rows = []
    for key in sorted(set(coverage) | set(quantiles) | set(heterogeneity)):
        region_rows = []
        for region_id in declared_regions:
            matches = coverage.get(key, {}).get(region_id, [])
            observation = matches[0] if matches else None
            region_rows.append({
                "region_id": region_id,
                "observation_ids": sorted(item["observation_id"] for item in matches),
                "region_target_count": None if observation is None else observation["region_target_count"],
                "region_coverage_count": None if observation is None else observation["region_coverage_count"],
                "region_coverage_fraction": None if observation is None else observation["region_coverage_fraction"],
                "detection_status": None if observation is None else observation["detection_status"],
                "status": None if observation is None else observation["status"],
            })
        quantile_obs = quantiles.get(key, [])
        hetero_obs = heterogeneity.get(key, [])
        rows.append({
            "arm_id": key[0],
            "stratum_id": key[1],
            "unit_id": key[2],
            "scheduled_time": key[3],
            "regions": region_rows,
            "observed_minimum_fraction": (
                None if not quantile_obs else quantile_obs[0]["observed_minimum_fraction"]
            ),
            "reported_quantile_levels": list(scope["reported_quantile_levels"]),
            "quantile_values": [] if not quantile_obs else list(quantile_obs[0]["quantile_values"]),
            "regional_pattern": None if not hetero_obs else hetero_obs[0]["regional_pattern"],
            "affected_region_ids": [] if not hetero_obs else list(hetero_obs[0]["affected_region_ids"]),
            "declared_minimum_region_fraction": scope["minimum_region_fraction"],
            "mean_or_global_fraction_used": False,
        })
    return rows


def _d6_longitudinal_summary_rows(
    registries: Mapping[str, Any],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, int]]:
    coverage_roles = {
        "primary_and_followup_coverage", "withdrawal_turnover_redose_transitions",
    }
    coverage_groups: dict[tuple[str, str, str, Decimal], list[Mapping[str, Any]]] = {}
    persistence_groups: dict[tuple[str, str, str, Decimal], list[Mapping[str, Any]]] = {}
    attrition_rows: list[dict[str, Any]] = []
    disposition_counts: dict[str, int] = {}
    for observation in registries["observations"]:
        if observation["domain"] != D6:
            continue
        key = (
            observation["arm_id"], observation["stratum_id"], observation["unit_id"],
            observation["scheduled_time"],
        )
        if observation["role"] in coverage_roles:
            coverage_groups.setdefault(key, []).append(observation)
        elif observation["role"] == "persistence_not_cell_coverage_durability":
            persistence_groups.setdefault(key, []).append(observation)
        elif observation["role"] == "common_completers_attrition_loss":
            observed = observation["followup_disposition_observed"]
            disposition_counts[observed] = disposition_counts.get(observed, 0) + 1
            attrition_rows.append({
                "observation_id": observation["observation_id"],
                "arm_id": observation["arm_id"],
                "stratum_id": observation["stratum_id"],
                "unit_id": observation["unit_id"],
                "scheduled_time": observation["scheduled_time"],
                "phase": observation["phase"],
                "status": observation["status"],
                "detection_status": observation["detection_status"],
                "followup_disposition_observed": observed,
            })
    coverage_rows = []
    for key in sorted(set(coverage_groups) | set(persistence_groups)):
        coverage_obs = coverage_groups.get(key, [])
        persistence_obs = persistence_groups.get(key, [])
        coverage_rows.append({
            "arm_id": key[0],
            "stratum_id": key[1],
            "unit_id": key[2],
            "scheduled_time": key[3],
            "coverage_target_counts": sorted({
                item["coverage_target_count"] for item in coverage_obs if item["coverage_target_count"] is not None
            }),
            "coverage_cell_counts": sorted({
                item["coverage_cell_count"] for item in coverage_obs if item["coverage_cell_count"] is not None
            }),
            "coverage_detection_statuses": sorted({item["detection_status"] for item in coverage_obs}),
            "coverage_statuses": sorted({item["status"] for item in coverage_obs}),
            "coverage_observation_ids": sorted(item["observation_id"] for item in coverage_obs),
            "editor_persistence_states": sorted({item["editor_persistence_state"] for item in persistence_obs}),
            "vector_persistence_states": sorted({item["vector_persistence_state"] for item in persistence_obs}),
            "allele_persistence_states": sorted({item["allele_persistence_state"] for item in persistence_obs}),
            "coverage_durability_states": sorted({item["coverage_durability_state"] for item in persistence_obs}),
            "persistence_evidence_bases": sorted({item["persistence_evidence_basis"] for item in persistence_obs}),
            "persistence_observation_ids": sorted(item["observation_id"] for item in persistence_obs),
            "shared_schedule_time_bound": True,
        })
    return coverage_rows, sorted(attrition_rows, key=lambda row: row["observation_id"]), {
        key: disposition_counts[key] for key in sorted(disposition_counts)
    }


def _domain_applicability_and_ledger_issues(
    domain: str, code: str, key: str, entry: Mapping[str, Any], applicability: Mapping[str, Any],
    document: Mapping[str, Any], registries: Mapping[str, Any],
    independence_by_arm: Mapping[str, Mapping[str, Any]],
    req_base_issues: Mapping[str, Sequence[tuple[str, str]]],
    observation_issue_map: Mapping[str, Sequence[tuple[str, str]]],
    cross_issues: Sequence[tuple[str, str]],
    requirements: Sequence[Mapping[str, Any]],
    populated: bool, native_eligible_design: bool,
    budget: _WorkBudget, issues: _Issues,
) -> None:
    arms = registries["arms"]
    strata = registries["strata"]
    if document["index_exposure"]["multiplex"]:
        issues.add(
            "multiplex_requires_per_locus_joint_observations",
            "Multiplex exposures with multiple target_locus_ids are structurally unsupported unless every locus has same-cell joint observations and conservation across D2-D4; one aggregate count cannot pass.",
        )
    if not native_eligible_design:
        issues.add(
            "non_native_model_or_design_ineligible",
            "Non-native model/design records are inventoried only and cannot satisfy native gates.",
        )
    _add_context_provenance_issues(document, registries, issues)
    if not applicability["applicable"]:
        issues.add("core_domain_not_applicable", f"Core domain {code} cannot be declared not applicable.")
        if populated or entry["status"] != "not_assessed":
            issues.add(
                "populated_domain_marked_not_applicable",
                f"Domain {code} has populated records or declared sufficient evidence while marked not applicable.",
            )
    all_arm_ids = sorted(arm["arm_id"] for arm in arms)
    all_stratum_ids = sorted(stratum["stratum_id"] for stratum in strata)
    if sorted(applicability["arm_ids"]) != all_arm_ids or sorted(applicability["stratum_ids"]) != all_stratum_ids:
        issues.add(
            "domain_scope_mismatch",
            f"Domain {code} applicability arm/stratum scope does not match the declared report scope.",
        )
    if not _provenance_is_measured(entry):
        issues.add("ledger_provenance_not_measured", f"Evidence ledger {key} provenance is not measured.")
    if not entry["requirements_prespecified"]:
        issues.add("domain_requirements_not_prespecified", f"Evidence ledger {key} must declare prespecified requirements.")
    if entry["status"] != "sufficient_for_research_evidence":
        issues.add("domain_not_declared_sufficient", f"Evidence ledger {key} status is {entry['status']}.")
    domain_requirement_ids = sorted(item["requirement_id"] for item in requirements)
    if entry["required_requirement_ids"] != domain_requirement_ids:
        issues.add(
            "ledger_requirement_scope_mismatch",
            f"Evidence ledger {key} required_requirement_ids do not exactly match domain requirements.",
        )
    if sorted(entry["arm_ids"]) != all_arm_ids or sorted(entry["stratum_ids"]) != all_stratum_ids:
        issues.add("ledger_scope_mismatch", f"Evidence ledger {key} arm/stratum scope does not match the report scope.")
    if not arms or not strata:
        issues.add(
            "no_declared_native_arms_or_strata",
            f"Domain {code} requires declared native strata and arms.",
        )
    if domain == D1:
        _add_d1_specific_issues(
            document, registries, independence_by_arm, budget, issues,
            observation_issue_map, req_base_issues,
        )
    elif domain == D5:
        _add_d5_specific_issues(document, registries, issues)
    elif domain == D6:
        _add_d6_specific_issues(
            document, registries, issues, observation_issue_map, req_base_issues,
        )
    for issue_code, issue_message in cross_issues:
        issues.add(issue_code, issue_message)


def _domain_process_requirement(
    domain: str, requirement: Mapping[str, Any], arm: Mapping[str, Any],
    cluster_map: Mapping[str, str], declared_regions: Sequence[str],
    units_by_id: Mapping[str, Mapping[str, Any]],
    observations_by_key: Mapping[tuple[str, str, Decimal, str | None], Sequence[Mapping[str, Any]]],
    req_base_issues: Mapping[str, Sequence[tuple[str, str]]],
    observation_issue_map: Mapping[str, Sequence[tuple[str, str]]],
    issues: _Issues, gaps: _Gaps, selected_observation_ids: set[str],
) -> dict[str, Any]:
    requirement_id = requirement["requirement_id"]
    expected_units = list(arm["analyzed_unit_ids"])
    base_issues = [
        (issue_code, _truncate_utf8_bytes(message))
        for issue_code, message in req_base_issues.get(requirement_id, [])
    ]
    row_codes: list[str] = [issue_code for issue_code, _ in base_issues]
    row_reasons: list[str] = [message for _, message in base_issues]
    for issue_code, message in base_issues:
        issues.add(issue_code, message)
    time_rows: list[dict[str, Any]] = []
    included_sets: list[set[str]] = []
    region_scoped = (
        domain == D5 and requirement["role"] == "per_region_compartment_niche_construct_coverage"
    )
    expected_regions: list[str | None] = list(declared_regions) if region_scoped else [None]
    for entry_schedule in requirement["schedule"]:
        scheduled_time = entry_schedule["time"]
        phase = entry_schedule["phase"]
        included: list[str] = []
        documented_exit_missing: list[str] = []
        missing_units: list[str] = []
        duplicate_units: list[str] = []
        nonmeasured_units: list[str] = []
        record_ids: list[str] = []
        row_record_codes: list[str] = []
        row_record_reasons: list[str] = []
        region_results: list[dict[str, Any]] = []
        for unit_id in expected_units:
            unit = units_by_id[unit_id]
            unit_missing = False
            unit_duplicate = False
            unit_nonmeasured = False
            unit_valid = True
            unit_measured_valid = True
            unit_documented_exit = False
            for region_id in expected_regions:
                matches = observations_by_key.get(
                    (requirement_id, unit_id, scheduled_time, region_id), ()
                )
                expected_regions_payload = region_id if region_scoped else None
                if not matches:
                    unit_missing = True
                    unit_valid = False
                    unit_measured_valid = False
                    code_value = "missing_required_record"
                    message = _truncate_utf8_bytes(
                        f"Requirement {_compact_diagnostic_token(requirement_id)} unit {_compact_diagnostic_token(unit_id)} "
                        f"lacks a scheduled record at {_compact_diagnostic_decimal(scheduled_time)}"
                        + (
                            f" for region {_compact_diagnostic_token(region_id)}"
                            if region_scoped and region_id is not None else ""
                        )
                        + "."
                    )
                    row_record_codes.append(code_value)
                    row_record_reasons.append(message)
                    issues.add(code_value, message)
                    gap_record = {
                        "code": code_value, "domain": domain, "requirement_id": requirement_id,
                        "unit_id": unit_id, "time": scheduled_time,
                    }
                    if region_scoped:
                        gap_record["region_id"] = region_id
                    gaps.add(gap_record)
                    if region_scoped:
                        region_results.append({
                            "region_id": expected_regions_payload,
                            "observation_id": None,
                            "complete": False,
                        })
                    continue
                if len(matches) > 1:
                    unit_duplicate = True
                    unit_valid = False
                    unit_measured_valid = False
                    code_value = "duplicate_record_best_of_n"
                    message = _truncate_utf8_bytes(
                        f"Requirement {_compact_diagnostic_token(requirement_id)} unit {_compact_diagnostic_token(unit_id)} "
                        f"has multiple records at {_compact_diagnostic_decimal(scheduled_time)}"
                        + (
                            f" for region {_compact_diagnostic_token(region_id)}"
                            if region_scoped and region_id is not None else ""
                        )
                        + "."
                    )
                    row_record_codes.append(code_value)
                    row_record_reasons.append(message)
                    issues.add(code_value, message)
                observation = matches[0]
                record_ids.extend(item["observation_id"] for item in matches)
                selected_observation_ids.update(item["observation_id"] for item in matches)
                record_issues = [
                    (issue_code, _truncate_utf8_bytes(message))
                    for issue_code, message in observation_issue_map.get(observation["observation_id"], ())
                ]
                combined = base_issues + record_issues
                combined_codes = {item[0] for item in combined}
                documented_exit = False
                if observation["status"] != "measured":
                    if (
                        domain == D6
                        and requirement["role"] != "common_completers_attrition_loss"
                        and unit["followup_disposition"] in FOLLOWUP_DISPOSITION_REQUIRING_EXIT
                        and unit["followup_exit_time"] is not None
                        and scheduled_time > unit["followup_exit_time"]
                    ):
                        documented_exit = True
                        unit_documented_exit = True
                        unit_measured_valid = False
                    else:
                        unit_nonmeasured = True
                        unit_valid = False
                        unit_measured_valid = False
                        nonmeasured_code = "nonmeasured_required_record"
                        nonmeasured_reason = _truncate_utf8_bytes(
                            f"Observation {observation['observation_id']} status is {observation['status']}, not measured."
                        )
                        combined_codes.add(nonmeasured_code)
                        row_record_codes.append(nonmeasured_code)
                        row_record_reasons.append(nonmeasured_reason)
                        issues.add(nonmeasured_code, nonmeasured_reason)
                for issue_code, message in combined:
                    row_record_codes.append(issue_code)
                    row_record_reasons.append(message)
                if combined:
                    unit_valid = False
                    unit_measured_valid = False
                    for issue_code, message in combined:
                        issues.add(issue_code, message)
                    gap_record = {
                        "code": sorted(combined_codes)[0],
                        "domain": domain, "requirement_id": requirement_id, "unit_id": unit_id,
                        "observation_id": observation["observation_id"],
                    }
                    if region_scoped:
                        gap_record["region_id"] = region_id
                    gaps.add(gap_record)
                if len(matches) > 1:
                    unit_valid = False
                if region_scoped:
                    region_results.append({
                        "region_id": expected_regions_payload,
                        "observation_id": observation["observation_id"],
                        "complete": len(matches) == 1 and not combined and (
                            observation["status"] == "measured" or documented_exit
                        ),
                        "detection_status": observation["detection_status"],
                        "status": observation["status"],
                        "documented_exit_missing": documented_exit,
                    })
            if unit_missing:
                missing_units.append(unit_id)
            if unit_duplicate:
                duplicate_units.append(unit_id)
            if unit_nonmeasured:
                nonmeasured_units.append(unit_id)
            if unit_valid and unit_measured_valid:
                included.append(unit_id)
            elif unit_valid and unit_documented_exit and not unit_missing:
                documented_exit_missing.append(unit_id)
        included_sets.append(set(included))
        time_codes = sorted(set(row_record_codes))
        time_reasons = sorted(set(row_record_reasons))
        complete = (
            not missing_units and not duplicate_units and not nonmeasured_units
            and not time_codes and not row_codes
        )
        time_rows.append({
            "scheduled_time": scheduled_time,
            "phase": phase,
            "expected_analyzed_unit_ids": sorted(expected_units),
            "expected_region_ids": list(declared_regions) if region_scoped else [],
            "included_unit_ids": sorted(included),
            "included_n": len(included),
            "documented_exit_missing_unit_ids": sorted(documented_exit_missing),
            "record_ids": sorted(set(record_ids)),
            "missing_unit_ids": sorted(missing_units),
            "duplicate_unit_ids": sorted(duplicate_units),
            "nonmeasured_unit_ids": sorted(nonmeasured_units),
            "complete": complete,
            "blocking_codes": time_codes,
            "blocking_reasons": time_reasons,
            **({"region_results": region_results} if region_scoped else {}),
        })
        row_codes.extend(time_codes)
        row_reasons.extend(time_reasons)
    common = set(expected_units)
    for included_set in included_sets:
        common &= included_set
    common_sorted = sorted(common)
    common_clusters = sorted({
        cluster_map.get(unit_id, f"cluster:{unit_id}") for unit_id in common_sorted
    })
    floor_ok = len(common_sorted) >= 2 and len(common_clusters) >= 2
    if not floor_ok:
        floor_message = _truncate_utf8_bytes(
            f"Requirement {requirement_id} requires at least two independent common completers across every scheduled occurrence; "
            f"found units={len(common_sorted)} components={len(common_clusters)}."
        )
        issues.add("common_completer_floor", floor_message)
        gaps.add({
            "code": "common_completer_floor", "domain": domain, "requirement_id": requirement_id,
            "arm_id": requirement["arm_id"], "role": requirement["role"],
        })
        row_codes.append("common_completer_floor")
        row_reasons.append(floor_message)
    row_complete = bool(time_rows) and all(row["complete"] for row in time_rows) and floor_ok and not row_codes
    return {
        "requirement_id": requirement_id,
        "domain": domain,
        "role": requirement["role"],
        "arm_id": requirement["arm_id"],
        "stratum_id": requirement["stratum_id"],
        "cohort_id": requirement["cohort_id"],
        "assay_id": requirement["assay_id"],
        "native_unit": requirement["native_unit"],
        "schedule": requirement["schedule"],
        "expected_analyzed_unit_ids": sorted(expected_units),
        "time_rows": time_rows,
        "common_completer_unit_ids": common_sorted,
        "common_completer_n": len(common_sorted),
        "common_completer_independent_component_ids": common_clusters,
        "common_completer_independent_component_n": len(common_clusters),
        "complete": row_complete,
        "blocking_codes": sorted(set(row_codes)),
        "blocking_reasons": sorted(set(row_reasons)),
    }


def _domain_specific_summary_fields(
    domain: str, document: Mapping[str, Any], registries: Mapping[str, Any],
    arms: Sequence[Mapping[str, Any]], observations: Sequence[Mapping[str, Any]],
    allocation_rows: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    domain_specific: dict[str, Any] = {}
    if domain == D1:
        control_kind_counts: dict[str, int] = {}
        for arm in arms:
            if arm["control_kind"] is not None:
                control_kind_counts[arm["control_kind"]] = control_kind_counts.get(arm["control_kind"], 0) + 1
        domain_specific["control_kind_counts"] = {
            key_value: control_kind_counts[key_value] for key_value in sorted(control_kind_counts)
        }
        domain_specific["allocation_conservation_mirror"] = [
            {
                "arm_id": row["arm_id"],
                "enrolled_n": row["enrolled_n"],
                "allocated_n": row["allocated_n"],
                "excluded_n": row["excluded_n"],
                "unknown_analysis_n": row["unknown_analysis_n"],
                "analyzed_n": row["analyzed_n"],
            }
            for row in allocation_rows
        ]
    elif domain == D2:
        role_counts: dict[str, int] = {}
        for observation in observations:
            role_counts[observation["role"]] = role_counts.get(observation["role"], 0) + 1
        domain_specific["role_record_counts"] = {
            key_value: role_counts[key_value] for key_value in sorted(role_counts)
        }
    elif domain == D3:
        basis_counts: dict[str, int] = {}
        for observation in observations:
            basis = observation["intended_genotype_basis"]
            basis_counts[basis] = basis_counts.get(basis, 0) + 1
        domain_specific["intended_genotype_basis_counts"] = {
            key_value: basis_counts[key_value] for key_value in sorted(basis_counts)
        }
        domain_specific["bulk_proxy_basis_record_ids"] = sorted(
            item["observation_id"] for item in observations
            if item["intended_genotype_basis"] in BULK_PROXY_GENOTYPE_BASES
        )
    elif domain == D4:
        domain_specific["partition_policy_record_ids"] = sorted(
            item["observation_id"] for item in observations
            if item["role"] == "no_best_of_n_repair"
        )
        domain_specific["repair_policy_counts"] = {
            policy: sum(1 for item in observations if item["repair_policy"] == policy)
            for policy in sorted({item["repair_policy"] for item in observations})
        }
        partition_rows = []
        for item in observations:
            if item["role"] != "mutually_exclusive_target_partition":
                continue
            target = item["partition_target_count"]
            reached = item["partition_reached_count"]
            edited = item["partition_edited_count"]
            partition_rows.append({
                "observation_id": item["observation_id"],
                "arm_id": item["arm_id"],
                "stratum_id": item["stratum_id"],
                "unit_id": item["unit_id"],
                "scheduled_time": item["scheduled_time"],
                "partition_target_count": target,
                "partition_reached_count": reached,
                "partition_edited_count": edited,
                "partition_unedited_count": item["partition_unedited_count"],
                "partition_bystander_count": item["partition_bystander_count"],
                "partition_indel_count": item["partition_indel_count"],
                "partition_ambiguous_count": item["partition_ambiguous_count"],
                "partition_monoallelic_intended_count": item["partition_monoallelic_intended_count"],
                "partition_biallelic_intended_count": item["partition_biallelic_intended_count"],
                "intended_only_over_target": (
                    None if target is None or target == 0 or edited is None
                    else {"numerator": edited, "denominator": target}
                ),
                "intended_only_among_reached": (
                    None if reached is None or reached == 0 or edited is None
                    else {"numerator": edited, "denominator": reached}
                ),
                "whole_target_and_among_reached_fractions_distinct": True,
            })
        domain_specific["partition_conservation_rows"] = sorted(
            partition_rows, key=lambda row: row["observation_id"]
        )
    elif domain == D5:
        scope = document["research_scope"]["spatial_scope"]
        domain_specific["declared_region_ids"] = list(scope["region_ids"])
        domain_specific["minimum_region_fraction"] = scope["minimum_region_fraction"]
        domain_specific["reported_quantile_levels"] = list(scope["reported_quantile_levels"])
        domain_specific["regional_coverage_rows"] = _d5_regional_summary_rows(document, registries)
        domain_specific["mean_or_global_fraction_used"] = False
    elif domain == D6:
        coverage_rows, attrition_rows, disposition_counts = _d6_longitudinal_summary_rows(registries)
        domain_specific["coverage_rows"] = coverage_rows
        domain_specific["attrition_rows"] = attrition_rows
        domain_specific["followup_disposition_counts"] = disposition_counts
        domain_specific["persistence_not_cell_coverage_durability"] = True
        domain_specific["no_locf_or_time_pooling"] = True
        domain_specific["repeated_measured_coverage_required"] = True
    return domain_specific


def _domain_gate(
    domain: str, document: Mapping[str, Any], registries: Mapping[str, Any], indexes: Mapping[str, Any],
    independence_by_arm: Mapping[str, Mapping[str, Any]], allocation_rows: Sequence[Mapping[str, Any]],
    req_base_issues: Mapping[str, Sequence[tuple[str, str]]],
    observation_issue_map: Mapping[str, Sequence[tuple[str, str]]],
    cross_issues: Sequence[tuple[str, str]], budget: _WorkBudget,
    *,
    domain_requirements: Sequence[Mapping[str, Any]] | None = None,
    domain_observations: Sequence[Mapping[str, Any]] | None = None,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    key = DOMAIN_LEDGER_KEYS[domain]
    code = next(item for item, value in DOMAIN_CODES.items() if value == domain)
    entry = registries["evidence_ledger"][key]
    applicability = document["research_scope"]["domain_applicability"][code]
    requirements = (
        list(domain_requirements)
        if domain_requirements is not None
        else [item for item in registries["requirements"] if item["domain"] == domain]
    )
    observations = (
        list(domain_observations)
        if domain_observations is not None
        else [item for item in registries["observations"] if item["domain"] == domain]
    )
    populated = bool(requirements or observations)
    arms = registries["arms"]
    arms_by_id = indexes["arms"]
    native_eligible_design = (
        document["model_class"] in NATIVE_MODEL_CLASSES and document["design_class"] in NATIVE_DESIGN_CLASSES
    )
    issues = _Issues(budget)
    gaps = _Gaps()
    _domain_applicability_and_ledger_issues(
        domain, code, key, entry, applicability, document, registries, independence_by_arm,
        req_base_issues, observation_issue_map, cross_issues, requirements,
        populated, native_eligible_design, budget, issues,
    )

    required_roles = _required_roles_for_domain(document, domain)
    expected_keys = {
        (arm["arm_id"], arm["stratum_id"], role)
        for arm in arms for role in required_roles
    }
    requirements_by_key: dict[tuple[str, str, str], list[Mapping[str, Any]]] = {}
    for requirement in requirements:
        identity = (requirement["arm_id"], requirement["stratum_id"], requirement["role"])
        requirements_by_key.setdefault(identity, []).append(requirement)
        if identity not in expected_keys:
            issues.add(
                "unexpected_or_misbound_requirement",
                f"Requirement {requirement['requirement_id']} role is outside the mandatory/exact role scope.",
            )
    for identity, matches in sorted(requirements_by_key.items()):
        if len(matches) > 1:
            issues.add(
                "duplicate_requirement_scope",
                f"Multiple requirements bind {identity}: "
                f"{_compact_diagnostic_collection([item['requirement_id'] for item in matches])}.",
            )

    observations_by_key = indexes["observations_by_key"]
    requirement_rows: list[dict[str, Any]] = []
    selected_observation_ids: set[str] = set()
    declared_regions = document["research_scope"]["spatial_scope"]["region_ids"]
    units_by_id = indexes["units"]
    for requirement in requirements:
        arm = arms_by_id[requirement["arm_id"]]
        cluster_map = independence_by_arm.get(arm["arm_id"], {}).get("unit_cluster_ids", {})
        requirement_rows.append(
            _domain_process_requirement(
                domain, requirement, arm, cluster_map, declared_regions, units_by_id,
                observations_by_key, req_base_issues, observation_issue_map,
                issues, gaps, selected_observation_ids,
            )
        )

    expected_keys_with_rows = {
        (row["arm_id"], row["stratum_id"], row["role"]) for row in requirement_rows if row["complete"]
    }
    for identity in sorted(expected_keys):
        if identity not in requirements_by_key:
            arm_id, stratum_id, role = identity
            issues.add(
                "mandatory_domain_role_missing",
                f"Arm {arm_id} stratum {stratum_id} lacks mandatory domain role {role}.",
            )
            gaps.add({
                "code": "mandatory_domain_role_missing", "domain": domain,
                "arm_id": arm_id, "stratum_id": stratum_id, "role": role,
            })
    for observation in observations:
        if observation["observation_id"] not in selected_observation_ids:
            code_value = "unselected_observation_record"
            message = f"Observation {observation['observation_id']} is not selected by any exact requirement/unit/time binding."
            issues.add(code_value, message)
            gaps.add({"code": code_value, "domain": domain, "observation_id": observation["observation_id"]})

    measured_ids = sorted(item["observation_id"] for item in observations if item["status"] == "measured")
    nonmeasured_ids = sorted(item["observation_id"] for item in observations if item["status"] != "measured")
    positive_ids = sorted(
        item["observation_id"] for item in observations
        if item["status"] == "measured"
        and item["detection_status"] == "positive"
        and not _observation_has_exact_zero_count(item)
    )
    negative_ids = sorted(
        item["observation_id"] for item in observations
        if item["status"] == "measured" and item["detection_status"] == "negative"
    )
    observed_zero_ids = sorted(
        item["observation_id"] for item in observations
        if item["status"] == "measured"
        and (item["detection_status"] == "observed_zero" or _observation_has_exact_zero_count(item))
    )
    below_lod_ids = sorted(item["observation_id"] for item in observations if item["detection_status"] == "below_lod")
    below_loq_ids = sorted(item["observation_id"] for item in observations if item["detection_status"] == "below_loq")
    assessed_ids = sorted(item["observation_id"] for item in observations if item["detection_status"] == "assessed")
    not_applicable_detection_ids = sorted(
        item["observation_id"] for item in observations if item["detection_status"] == "not_applicable"
    )
    unknown_or_nonmeasured_ids = sorted(
        set(nonmeasured_ids)
        | {item["observation_id"] for item in observations if item["detection_status"] == "unknown"}
        | set(below_lod_ids) | set(below_loq_ids)
    )
    eligible_measured_ids = sorted(
        item["observation_id"] for item in observations
        if item["status"] == "measured"
        and not observation_issue_map.get(item["observation_id"])
        and not req_base_issues.get(item["requirement_id"])
    )
    domain_specific = _domain_specific_summary_fields(
        domain, document, registries, arms, observations, allocation_rows,
    )
    summary = {
        "domain": domain,
        "domain_code": code,
        "applicability": applicability,
        "requirement_rows": requirement_rows,
        "required_role_slot_count": len(expected_keys),
        "fulfilled_role_slot_count": len(expected_keys_with_rows),
        "measured_record_ids": measured_ids,
        "eligible_measured_record_ids": eligible_measured_ids,
        "nonmeasured_record_ids": nonmeasured_ids,
        "positive_record_ids": positive_ids,
        "negative_record_ids": negative_ids,
        "observed_zero_record_ids": observed_zero_ids,
        "below_lod_record_ids": below_lod_ids,
        "below_loq_record_ids": below_loq_ids,
        "assessed_record_ids": assessed_ids,
        "not_applicable_detection_record_ids": not_applicable_detection_ids,
        "unknown_or_nonmeasured_record_ids": unknown_or_nonmeasured_ids,
        "independent_unit_floor": 2,
        "completeness_floor_is_not_power": True,
        **domain_specific,
        **gaps.payload(),
    }
    if not native_eligible_design:
        status = "ineligible"
    elif not populated and entry["status"] == "not_assessed":
        status = "not_assessed"
    elif issues.codes:
        status = "insufficient"
    else:
        status = "measured_complete_for_research_evidence"
    gate = {
        "domain": domain,
        "domain_code": code,
        "applicable": applicability["applicable"],
        "evidence_status": status,
        "gate_passed_for_research_evidence": status == "measured_complete_for_research_evidence",
        "blocking_codes": sorted(set(issues.codes)),
        "blocking_reasons": sorted(set(issues.reasons)),
        "limitations": entry["limitations"],
        "applicability": applicability,
    }
    resource = {
        "required_combinations": budget.by_domain[domain],
        "candidate_scopes": budget.candidates_by_domain[domain],
        "blocking_reasons": len(gate["blocking_reasons"]),
    }
    return gate, summary, resource


def _preflight_text_width(value: str, label: str) -> int:
    try:
        return len(value.encode("utf-8"))
    except UnicodeEncodeError as error:
        raise ValueError(
            f"delivery-coverage report preflight {label} is not encodable UTF-8 Unicode scalar text"
        ) from error


def _preflight_serialized_ceiling(document: Mapping[str, Any]) -> int:
    nodes = 0
    text_bytes = 0
    decimal_bytes = 0
    max_text = 200
    pending = [(document, 1)]
    while pending:
        value, depth = pending.pop()
        nodes += 1
        if depth > MAX_JSON_NESTING:
            raise ValueError(f"delivery-coverage report preflight nesting exceeds {MAX_JSON_NESTING}")
        if nodes > MAX_JSON_NODES:
            raise ValueError(f"delivery-coverage report preflight exceeds {MAX_JSON_NODES} nodes")
        if isinstance(value, str):
            size = _preflight_text_width(value, "string value")
            text_bytes += size
            max_text = max(max_text, size)
        elif type(value) in (int, float, Decimal):
            decimal_bytes += _decimal_output_width(value)
        elif isinstance(value, Mapping):
            for key, child in value.items():
                if not isinstance(key, str):
                    raise ValueError("delivery-coverage report preflight object keys must be strings")
                key_size = _preflight_text_width(key, "object key")
                text_bytes += key_size
                max_text = max(max_text, key_size)
                pending.append((child, depth + 1))
        elif isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
            pending.extend((child, depth + 1) for child in value)
    counts = {}
    for name in REGISTRY_NAMES:
        raw = document.get(name, ())
        counts[name] = (
            len(raw) if isinstance(raw, Sequence) and not isinstance(raw, (str, bytes, bytearray)) else 0
        )
    estimate = 262_144 + 12 * text_bytes + 64 * nodes + 32 * decimal_bytes
    for name, count in counts.items():
        estimate += count * (32_768 + 32 * max_text)
    requirements = document.get("requirements", ())
    arms = document.get("arms", ())
    scope = document.get("research_scope", {})
    region_count = 0
    if isinstance(scope, Mapping):
        spatial_scope = scope.get("spatial_scope", {})
        if isinstance(spatial_scope, Mapping):
            raw_regions = spatial_scope.get("region_ids", ())
            if isinstance(raw_regions, Sequence) and not isinstance(raw_regions, (str, bytes, bytearray)):
                region_count = len(raw_regions)
    if isinstance(requirements, Sequence) and not isinstance(requirements, (str, bytes, bytearray)) and isinstance(arms, Sequence) and not isinstance(arms, (str, bytes, bytearray)):
        arm_units: dict[Any, int] = {}
        for arm in arms:
            if isinstance(arm, Mapping):
                analyzed = arm.get("analyzed_unit_ids", ())
                arm_id = arm.get("arm_id")
                try:
                    hash(arm_id)
                except TypeError as error:
                    raise ValueError("delivery-coverage report preflight arm_id must be hashable") from error
                arm_units[arm_id] = len(analyzed) if isinstance(analyzed, Sequence) else 0
        for requirement in requirements:
            if isinstance(requirement, Mapping):
                schedule = requirement.get("schedule", ())
                sched_n = len(schedule) if isinstance(schedule, Sequence) else 0
                arm_id = requirement.get("arm_id")
                try:
                    hash(arm_id)
                except TypeError as error:
                    raise ValueError("delivery-coverage report preflight arm_id must be hashable") from error
                unit_n = arm_units.get(arm_id, 0)
                role = requirement.get("role")
                if role == "per_region_compartment_niche_construct_coverage":
                    unit_n *= max(1, region_count)
                estimate += sched_n * max(1, unit_n) * (8192 + 16 * max_text)
    if estimate > MAX_PREFLIGHT_ALLOCATION_ESTIMATE:
        raise ValueError(
            f"delivery-coverage empirical report preflight allocation estimate {estimate} exceeds "
            f"{MAX_PREFLIGHT_ALLOCATION_ESTIMATE} allocation budget"
        )
    return estimate


def estimate_delivery_cell_coverage_preflight(document: Mapping[str, Any]) -> int:
    """Return the preflight serialized-allocation byte estimate without mutating /1 JSON."""
    raw = _mapping(document, "delivery-coverage empirical input")
    return _preflight_serialized_ceiling(raw)


def _claim_gates_dict() -> dict[str, Any]:
    return {
        key: {
            "status": "not_established_by_this_tool",
            "claim_supported": False,
            "blocking_reasons": [NONCLAIMS["scoped_review_only"], NONCLAIMS["declared_provenance_unverified"]],
        }
        for key in CLAIM_KEYS
    }


def _longitudinal_summary(document: Mapping[str, Any]) -> dict[str, Any] | None:
    design = document["longitudinal_design"]
    if design is None:
        return None
    clock, _ = _longitudinal_clock_entries(document)
    assert clock is not None
    coverage_expected = _d6_expected_schedule(document, "primary_and_followup_coverage")
    transition_expected = _d6_expected_schedule(document, "withdrawal_turnover_redose_transitions")
    return {
        "design_id": design["design_id"],
        "primary_time": design["primary_time"],
        "followup_times": list(design["followup_times"]),
        "withdrawal_time": design["withdrawal_time"],
        "turnover_times": list(design["turnover_times"]),
        "redose_times": list(design["redose_times"]),
        "substrate_transition_times": list(design["substrate_transition_times"]),
        "full_clock": clock,
        "coverage_clock": [] if coverage_expected is None else coverage_expected,
        "transition_clock": [] if transition_expected is None else transition_expected,
        "common_followup_rationale": design["common_followup_rationale"],
        "phase_applicability": design["phase_applicability"],
        "primary_followup_off_treatment_late_bound": True,
        "no_locf_or_time_pooling": True,
        "separate_target_counts_coverage_retention_allele_editor_vector_persistence": True,
        "persistence_not_cell_coverage_durability": True,
        "no_universal_followup_duration": True,
    }


def _build_report(document: Mapping[str, Any]) -> dict[str, Any]:
    raw = _mapping(document, "delivery-coverage empirical input")
    required_fields = {
        "schema_id", "dataset_id", "scope_id", "model_class", "design_class",
        "species_id", "model_id", "branch_id",
        "target_tissue_id", "target_cell_type_id", "target_compartment_id", "target_region_id",
        "target_construct_id", "target_body_site_id", "target_population_id",
        "target_population_description", "unit_kind", "time_origin_id", "time_unit",
        "index_exposure", "research_scope", "design_reporting", "observational_design",
        "longitudinal_design", "provenance", "strata", "arms", "assignment_components",
        "units", "requirements", "assays", "qc_records", "observations", "inventory_records",
        "evidence_ledger", "limitations",
    }
    _keys(raw, required=required_fields, name="delivery-coverage empirical input")
    if raw["schema_id"] != INPUT_SCHEMA_ID:
        raise ValueError(f"schema_id must be {INPUT_SCHEMA_ID}")
    _preflight_serialized_ceiling(raw)
    scoped = {
        "dataset_id": _text(raw["dataset_id"], "dataset_id"),
        "scope_id": _text(raw["scope_id"], "scope_id"),
        "model_class": _text(raw["model_class"], "model_class"),
        "design_class": _text(raw["design_class"], "design_class"),
        "species_id": _text(raw["species_id"], "species_id"),
        "model_id": _text(raw["model_id"], "model_id"),
        "branch_id": _text(raw["branch_id"], "branch_id"),
        "target_tissue_id": _text(raw["target_tissue_id"], "target_tissue_id"),
        "target_cell_type_id": _text(raw["target_cell_type_id"], "target_cell_type_id"),
        "target_compartment_id": _text(raw["target_compartment_id"], "target_compartment_id"),
        "target_region_id": _text(raw["target_region_id"], "target_region_id"),
        "target_construct_id": _text(raw["target_construct_id"], "target_construct_id"),
        "target_body_site_id": _text(raw["target_body_site_id"], "target_body_site_id"),
        "target_population_id": _text(raw["target_population_id"], "target_population_id"),
        "target_population_description": _text(
            raw["target_population_description"], "target_population_description", maximum=4000
        ),
        "unit_kind": _text(raw["unit_kind"], "unit_kind"),
        "time_origin_id": _text(raw["time_origin_id"], "time_origin_id"),
        "time_unit": _text(raw["time_unit"], "time_unit", maximum=100),
        "index_exposure": _norm_index_exposure(raw["index_exposure"]),
        "research_scope": _norm_research_scope(raw["research_scope"]),
        "design_reporting": _norm_design_reporting(raw["design_reporting"]),
        "observational_design": _norm_observational_design(raw["observational_design"]),
        "longitudinal_design": _norm_longitudinal_design(raw["longitudinal_design"]),
        "provenance": _provenance(raw["provenance"], "provenance"),
        "limitations": _text(raw["limitations"], "limitations", maximum=4000),
    }
    registries = {
        "index_exposure": scoped["index_exposure"],
        "design_reporting": scoped["design_reporting"],
        "observational_design": scoped["observational_design"],
        "longitudinal_design": scoped["longitudinal_design"],
        "strata": _norm_strata(raw["strata"]),
        "arms": _norm_arms(raw["arms"]),
        "assignment_components": _norm_assignment_components(raw["assignment_components"]),
        "units": _norm_units(raw["units"]),
        "requirements": _norm_requirements(raw["requirements"]),
        "assays": _norm_assays(raw["assays"]),
        "qc_records": _norm_qc(raw["qc_records"]),
        "observations": _norm_observations(raw["observations"]),
        "inventory_records": _norm_inventory_records(raw["inventory_records"]),
        "evidence_ledger": _norm_evidence_ledger(raw["evidence_ledger"]),
    }
    normalized = {**scoped, **registries}
    budget = _WorkBudget()
    _validate_global_ids(registries)
    _validate_design_identity(normalized, {**scoped, **registries}, budget)
    _charge_work(normalized, registries, budget)
    indexes = _build_indexes(registries, budget)
    independence = _independence_accounting(registries, budget)
    independence_by_arm = {row["arm_id"]: row for row in independence["by_arm"]}
    allocation_rows = [_allocation_conservation_row(arm) for arm in registries["arms"]]
    qc_issue_map = _qc_issue_map(registries, budget)
    req_base_issues: dict[str, list[tuple[str, str]]] = {}
    for requirement in registries["requirements"]:
        assay = indexes["assays"][requirement["assay_id"]]
        req_base_issues[requirement["requirement_id"]] = _requirement_base_issues(
            requirement, assay, normalized, qc_issue_map[requirement["requirement_id"]]
        )
    d6_coverage_by_location: dict[
        tuple[str, str, str, Decimal], list[Mapping[str, Any]]
    ] = {}
    for observation in registries["observations"]:
        if observation["domain"] == D6 and observation["role"] in D6_COVERAGE_ROLES:
            location_key = (
                observation["arm_id"], observation["stratum_id"], observation["unit_id"],
                observation["scheduled_time"],
            )
            d6_coverage_by_location.setdefault(location_key, []).append(observation)
    analyzed_unit_sets = indexes["analyzed_unit_sets"]
    schedule_sets = indexes["schedule_sets"]
    arm_component_signatures = indexes["arm_component_signatures"]
    observation_issue_map: dict[str, list[tuple[str, str]]] = {}
    for observation in registries["observations"]:
        requirement = indexes["requirements"][observation["requirement_id"]]
        assay = indexes["assays"][observation["assay_id"]]
        arm = indexes["arms"][observation["arm_id"]]
        unit = indexes["units"][observation["unit_id"]]
        observation_issue_map[observation["observation_id"]] = _observation_issues(
            observation, requirement, assay, arm, unit, normalized, d6_coverage_by_location,
            analyzed_unit_set=analyzed_unit_sets[arm["arm_id"]],
            schedule_set=schedule_sets[requirement["requirement_id"]],
            expected_signatures=arm_component_signatures[arm["arm_id"]],
        )
    cross_issues_by_domain = _cross_d2_d3_d4_issues(
        normalized, registries, observation_issue_map,
    )
    requirements_by_domain: dict[str, list[Mapping[str, Any]]] = {d: [] for d in EMPIRICAL_DOMAINS}
    for req in registries["requirements"]:
        requirements_by_domain[req["domain"]].append(req)
    observations_by_domain: dict[str, list[Mapping[str, Any]]] = {d: [] for d in EMPIRICAL_DOMAINS}
    for obs in registries["observations"]:
        observations_by_domain[obs["domain"]].append(obs)
    gates, summaries, domain_resources = {}, {}, {}
    for domain in EMPIRICAL_DOMAINS:
        gate, summary, resource = _domain_gate(
            domain, normalized, registries, indexes, independence_by_arm, allocation_rows,
            req_base_issues, observation_issue_map,
            cross_issues_by_domain.get(domain, ()), budget,
            domain_requirements=requirements_by_domain[domain],
            domain_observations=observations_by_domain[domain],
        )
        gates[domain], summaries[domain], domain_resources[domain] = gate, summary, resource

    observation_assessments = []
    for observation in registries["observations"]:
        record_issues = observation_issue_map[observation["observation_id"]]
        base_issues = req_base_issues[observation["requirement_id"]]
        codes = sorted({code for code, _ in record_issues} | {code for code, _ in base_issues})
        reasons = sorted({
            _truncate_utf8_bytes(message) for _, message in record_issues
        } | {
            _truncate_utf8_bytes(message) for _, message in base_issues
        })
        observation_assessments.append({
            **observation,
            "empirical_status": (
                "measured_eligible" if observation["status"] == "measured" and not codes
                else "not_measured_or_ineligible"
            ),
            "blocking_codes": codes,
            "blocking_reasons": reasons,
        })
    qc_assessments = _qc_assessment_rows(registries, indexes)
    treated_primary_reach_measured = any(
        arm["exposure_group"] == "treated"
        and observation["domain"] == D2
        and observation["role"] == D2_REACH_ROLES[0]
        and observation["status"] == "measured"
        and not observation_issue_map.get(observation["observation_id"])
        and not req_base_issues.get(observation["requirement_id"])
        for observation in registries["observations"]
        for arm in (indexes["arms"][observation["arm_id"]],)
    )
    treated_reach_scope_clean = not any(
        arm["exposure_group"] == "treated"
        and observation["domain"] == D2
        and observation["role"] in D2_REACH_ROLES
        and (
            observation["status"] != "measured"
            or observation_issue_map.get(observation["observation_id"])
            or req_base_issues.get(observation["requirement_id"])
        )
        for observation in registries["observations"]
        for arm in (indexes["arms"][observation["arm_id"]],)
    )
    treated_scope_measured = treated_primary_reach_measured and treated_reach_scope_clean
    native_eligible_design = (
        scoped["model_class"] in NATIVE_MODEL_CLASSES and scoped["design_class"] in NATIVE_DESIGN_CLASSES
    )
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
    any_populated = bool(any(registries[name] for name in REGISTRY_NAMES))
    if not native_eligible_design:
        overall_status = "ineligible"
    elif overall_complete:
        overall_status = "measured_complete_for_research_evidence"
    elif not any_populated and all(gates[domain]["evidence_status"] == "not_assessed" for domain in EMPIRICAL_DOMAINS):
        overall_status = "not_assessed"
    else:
        overall_status = "insufficient"
    maximum_claim = MAXIMUM_POSITIVE_CLAIM if overall_complete else "none"
    claim_flags = {key: False for key in CLAIM_KEYS}
    record_kind_counts: dict[str, int] = {}
    provenance_sources: list[Mapping[str, Any]] = [
        scoped["provenance"],
        scoped["index_exposure"],
        scoped["research_scope"],
        scoped["research_scope"]["spatial_scope"],
        scoped["design_reporting"],
    ]
    if scoped["observational_design"] is not None:
        provenance_sources.append(scoped["observational_design"])
    if scoped["longitudinal_design"] is not None:
        provenance_sources.append(scoped["longitudinal_design"])
    provenance_sources.extend(scoped["index_exposure"]["component_set"].values())
    for registry_name in REGISTRY_NAMES:
        provenance_sources.extend(registries[registry_name])
    for record in provenance_sources:
        if isinstance(record, Mapping):
            if "record_kind" in record:
                kind = record.get("record_kind", "unknown")
                record_kind_counts[kind] = record_kind_counts.get(kind, 0) + 1
            elif isinstance(record.get("provenance"), Mapping):
                kind = record["provenance"].get("record_kind", "unknown")
                record_kind_counts[kind] = record_kind_counts.get(kind, 0) + 1
    for entry in registries["evidence_ledger"].values():
        kind = entry["provenance"]["record_kind"]
        record_kind_counts[kind] = record_kind_counts.get(kind, 0) + 1
    registry_counts = {name: len(registries[name]) for name in REGISTRY_NAMES}
    resource_usage = {
        "registry_counts": registry_counts,
        "record_kind_counts": {key: record_kind_counts[key] for key in sorted(record_kind_counts)},
        "budget": {
            "required_combinations": budget.required,
            "candidate_scopes": budget.candidates,
            "graph_work": budget.graph,
            "index_work": budget.index,
            "analyzed_unit_work": budget.analyzed_units,
            "blocking_reasons": budget.blocking_reasons,
            "blocking_reason_bytes": budget.blocking_reason_bytes,
            "common_completer_work": budget.common,
            "schedule_work": budget.schedule,
            "spatial_work": budget.spatial,
            "longitudinal_work": budget.longitudinal,
            "required_combinations_by_domain": {
                DOMAIN_CODES[code]: budget.by_domain[DOMAIN_CODES[code]] for code in sorted(DOMAIN_CODES)
            },
            "candidate_scopes_by_domain": {
                DOMAIN_CODES[code]: budget.candidates_by_domain[DOMAIN_CODES[code]] for code in sorted(DOMAIN_CODES)
            },
        },
        "domain_resource_accounting": {
            DOMAIN_CODES[code]: domain_resources[DOMAIN_CODES[code]] for code in sorted(DOMAIN_CODES)
        },
        "limits": {
            "max_input_bytes": MAX_INPUT_BYTES,
            "max_output_bytes": MAX_OUTPUT_BYTES,
            "max_preflight_allocation_estimate": MAX_PREFLIGHT_ALLOCATION_ESTIMATE,
            "max_json_nesting": MAX_JSON_NESTING,
            "max_json_nodes": MAX_JSON_NODES,
            "max_json_integer_digits": MAX_JSON_INTEGER_DIGITS,
            "max_decimal_digits": MAX_DECIMAL_DIGITS,
            "max_json_string_chars": MAX_JSON_STRING_CHARS,
            "max_json_key_chars": MAX_JSON_KEY_CHARS,
            "max_strata": MAX_STRATA,
            "max_arms": MAX_ARMS,
            "max_assignment_components": MAX_ASSIGNMENT_COMPONENTS,
            "max_units": MAX_UNITS,
            "max_requirements": MAX_REQUIREMENTS,
            "max_assays": MAX_ASSAYS,
            "max_qc_records": MAX_QC_RECORDS,
            "max_observations": MAX_OBSERVATIONS,
            "max_inventory_records": MAX_INVENTORY_RECORDS,
            "max_observations_per_unit": MAX_OBSERVATIONS_PER_UNIT,
            "max_schedule_assessments": MAX_SCHEDULE_ASSESSMENTS,
            "max_region_ids": MAX_REGION_IDS,
            "max_quantile_levels": MAX_QUANTILE_LEVELS,
            "max_component_set": MAX_COMPONENT_SET,
            "max_target_loci": MAX_TARGET_LOCI,
            "max_required_combinations": MAX_REQUIRED_COMBINATIONS,
            "max_candidate_scopes": MAX_CANDIDATE_SCOPES,
            "max_index_work": MAX_INDEX_WORK,
            "max_graph_work": MAX_GRAPH_WORK,
            "max_analyzed_unit_work": MAX_ANALYZED_UNIT_WORK,
            "max_common_completers": MAX_COMMON_COMPLETERS,
            "max_schedule_work": MAX_SCHEDULE_WORK,
            "max_spatial_work": MAX_SPATIAL_WORK,
            "max_longitudinal_work": MAX_LONGITUDINAL_WORK,
            "max_blocking_reasons": MAX_BLOCKING_REASONS,
            "max_blocking_reason_bytes": MAX_BLOCKING_REASON_BYTES,
            "max_blocking_reason_text_bytes": MAX_BLOCKING_REASON_TEXT_BYTES,
            "max_diagnostic_sample_limit": DIAGNOSTIC_SAMPLE_LIMIT,
            "max_gaps_retained": MAX_GAPS_RETAINED,
        },
        "independent_unit_floor": 2,
        "completeness_floor_is_not_power": True,
    }
    research_completeness = {
        "maximum_positive_claim": maximum_claim,
        "evidence_status": overall_status,
        "research_only": True,
        "scoped_human_review_only": True,
        "native_eligible_design": native_eligible_design,
        "all_core_domains_applicable": core_all_applicable,
        "applicable_domain_codes": [
            code for code in sorted(DOMAIN_CODES)
            if scoped["research_scope"]["domain_applicability"][code]["applicable"]
        ],
        "completed_domain_codes": completed_domain_codes,
        "blocking_domain_codes": blocking_domain_codes,
        "overall_gate_passed_for_research_evidence": overall_complete,
        "treated_scope_measured": treated_scope_measured,
        "independent_unit_floor": 2,
        "completeness_floor_is_not_power": True,
        "no_model_or_threshold": True,
        "no_editing_efficiency_or_exposure_response_model": True,
        "no_treatment_recommendation": True,
        "blocking_reasons": sorted(
            set(
                [reason for gate in gates.values() for reason in gate["blocking_reasons"]]
                + ([] if treated_scope_measured else ["No measured eligible treated direct target-cell reach record exists."])
            )
        )[:MAX_BLOCKING_REASONS],
    }
    index_exposure_input = {
        key: value for key, value in scoped["index_exposure"].items() if key != "component_keys"
    }
    report = {
        "schema_id": SCHEMA_ID,
        "input_schema_id": INPUT_SCHEMA_ID,
        "analysis_kind": ANALYSIS_KIND,
        "scope_key": SCOPE_KEY,
        "research_only": True,
        "dataset_id": scoped["dataset_id"],
        "scope_id": scoped["scope_id"],
        "scope_provenance": "declared_unverified",
        "scope_authenticated": False,
        "model_class": scoped["model_class"],
        "design_class": scoped["design_class"],
        "species_id": scoped["species_id"],
        "model_id": scoped["model_id"],
        "branch_id": scoped["branch_id"],
        "target_tissue_id": scoped["target_tissue_id"],
        "target_cell_type_id": scoped["target_cell_type_id"],
        "target_compartment_id": scoped["target_compartment_id"],
        "target_region_id": scoped["target_region_id"],
        "target_construct_id": scoped["target_construct_id"],
        "target_body_site_id": scoped["target_body_site_id"],
        "target_population_id": scoped["target_population_id"],
        "target_population_description": scoped["target_population_description"],
        "unit_kind": scoped["unit_kind"],
        "time_origin_id": scoped["time_origin_id"],
        "time_unit": scoped["time_unit"],
        "index_exposure": index_exposure_input,
        "research_scope": scoped["research_scope"],
        "design_reporting_inventory": scoped["design_reporting"],
        "observational_design": scoped["observational_design"],
        "longitudinal_design": scoped["longitudinal_design"],
        "longitudinal_summary": _longitudinal_summary(normalized),
        "dataset_provenance": scoped["provenance"],
        "strata": registries["strata"],
        "arms": registries["arms"],
        "assignment_components": registries["assignment_components"],
        "units": registries["units"],
        "requirements": registries["requirements"],
        "assays": registries["assays"],
        "qc_records": registries["qc_records"],
        "observations": registries["observations"],
        "inventory_records": registries["inventory_records"],
        "evidence_ledger": registries["evidence_ledger"],
        "input_summary": {
            "registry_counts": registry_counts,
            "record_kind_counts": {key: record_kind_counts[key] for key in sorted(record_kind_counts)},
            "index_exposure_id": scoped["index_exposure"]["exposure_id"],
            "index_exposure_version": scoped["index_exposure"]["exposure_version"],
            "declared_component_keys": scoped["index_exposure"]["component_keys"],
            "multiplex": scoped["index_exposure"]["multiplex"],
            "target_locus_ids": scoped["index_exposure"]["target_locus_ids"],
            "native_eligible_design": native_eligible_design,
            "non_native_or_inventory_records_inventoried_only": True,
            "inventory_only_contexts": sorted({item["context"] for item in registries["inventory_records"]}),
            "no_cross_scope_pooling": True,
            "nested_artifacts_cells_nuclei_fields_sections_rois_libraries_visits_technical_runs_never_inflate_independent_n": True,
            "independent_unit_definition": "recipients/participants or declared donors/constructs; cells/nuclei/fields/sections/ROIs/libraries/visits/technical runs never increase n",
            "d1_d6_core_domains_required": True,
            "minimum_independent_units_per_requirement": 2,
            "completeness_floor_is_not_power": True,
            "no_universal_edit_threshold_assay_region_count_cell_count_or_followup_duration": True,
            "no_model_or_threshold": True,
            "no_recommendation": True,
            "dataset_limitations": scoped["limitations"],
        },
        "independence_accounting": independence["by_arm"],
        "allocation_conservation": allocation_rows,
        "domain_summaries": {domain: summaries[domain] for domain in EMPIRICAL_DOMAINS},
        "evidence_gates": {domain: gates[domain] for domain in EMPIRICAL_DOMAINS},
        "observation_assessments": observation_assessments,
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


def _current_limits() -> dict[str, int]:
    return {
        "max_input_bytes": MAX_INPUT_BYTES,
        "max_output_bytes": MAX_OUTPUT_BYTES,
        "max_preflight_allocation_estimate": MAX_PREFLIGHT_ALLOCATION_ESTIMATE,
        "max_json_nesting": MAX_JSON_NESTING,
        "max_json_nodes": MAX_JSON_NODES,
        "max_json_integer_digits": MAX_JSON_INTEGER_DIGITS,
        "max_decimal_digits": MAX_DECIMAL_DIGITS,
        "max_json_string_chars": MAX_JSON_STRING_CHARS,
        "max_json_key_chars": MAX_JSON_KEY_CHARS,
        "max_strata": MAX_STRATA,
        "max_arms": MAX_ARMS,
        "max_assignment_components": MAX_ASSIGNMENT_COMPONENTS,
        "max_units": MAX_UNITS,
        "max_requirements": MAX_REQUIREMENTS,
        "max_assays": MAX_ASSAYS,
        "max_qc_records": MAX_QC_RECORDS,
        "max_observations": MAX_OBSERVATIONS,
        "max_inventory_records": MAX_INVENTORY_RECORDS,
        "max_observations_per_unit": MAX_OBSERVATIONS_PER_UNIT,
        "max_schedule_assessments": MAX_SCHEDULE_ASSESSMENTS,
        "max_region_ids": MAX_REGION_IDS,
        "max_quantile_levels": MAX_QUANTILE_LEVELS,
        "max_component_set": MAX_COMPONENT_SET,
        "max_target_loci": MAX_TARGET_LOCI,
        "max_required_combinations": MAX_REQUIRED_COMBINATIONS,
        "max_candidate_scopes": MAX_CANDIDATE_SCOPES,
        "max_index_work": MAX_INDEX_WORK,
        "max_graph_work": MAX_GRAPH_WORK,
        "max_analyzed_unit_work": MAX_ANALYZED_UNIT_WORK,
        "max_common_completers": MAX_COMMON_COMPLETERS,
        "max_schedule_work": MAX_SCHEDULE_WORK,
        "max_spatial_work": MAX_SPATIAL_WORK,
        "max_longitudinal_work": MAX_LONGITUDINAL_WORK,
        "max_blocking_reasons": MAX_BLOCKING_REASONS,
        "max_blocking_reason_bytes": MAX_BLOCKING_REASON_BYTES,
        "max_blocking_reason_text_bytes": MAX_BLOCKING_REASON_TEXT_BYTES,
        "max_diagnostic_sample_limit": DIAGNOSTIC_SAMPLE_LIMIT,
        "max_gaps_retained": MAX_GAPS_RETAINED,
    }


def _count_record_kinds(report: Mapping[str, Any]) -> dict[str, int]:
    counts: dict[str, int] = {}
    sources: list[Any] = [
        report.get("dataset_provenance"),
        report.get("index_exposure"),
        report.get("research_scope"),
        report.get("research_scope", {}).get("spatial_scope") if isinstance(report.get("research_scope"), Mapping) else None,
        report.get("design_reporting_inventory"),
    ]
    if report.get("observational_design") is not None:
        sources.append(report.get("observational_design"))
    if report.get("longitudinal_design") is not None:
        sources.append(report.get("longitudinal_design"))
    ie = report.get("index_exposure")
    if isinstance(ie, Mapping) and isinstance(ie.get("component_set"), Mapping):
        sources.extend(ie["component_set"].values())
    for reg_name in REGISTRY_NAMES:
        reg = report.get(reg_name)
        if isinstance(reg, Sequence) and not isinstance(reg, (str, bytes, bytearray)):
            sources.extend(reg)
    for record in sources:
        if isinstance(record, Mapping):
            if "record_kind" in record:
                kind = record.get("record_kind", "unknown")
                counts[kind] = counts.get(kind, 0) + 1
            elif isinstance(record.get("provenance"), Mapping):
                kind = record["provenance"].get("record_kind", "unknown")
                counts[kind] = counts.get(kind, 0) + 1
    ledger = report.get("evidence_ledger")
    if isinstance(ledger, Mapping):
        for entry in ledger.values():
            if isinstance(entry, Mapping) and isinstance(entry.get("provenance"), Mapping):
                kind = entry["provenance"].get("record_kind", "unknown")
                counts[kind] = counts.get(kind, 0) + 1
    return {k: counts[k] for k in sorted(counts)}


def _verify_wave29_extras(report: Mapping[str, Any]) -> None:
    label = "delivery-coverage empirical"
    ie = report["index_exposure"]
    input_summary = report["input_summary"]
    if input_summary.get("index_exposure_id") != ie.get("exposure_id"):
        raise ValueError(f"source native report {label} input_summary.index_exposure_id inconsistent")
    if input_summary.get("index_exposure_version") != ie.get("exposure_version"):
        raise ValueError(f"source native report {label} input_summary.index_exposure_version inconsistent")
    if isinstance(ie.get("component_set"), Mapping) and input_summary.get("declared_component_keys") != sorted(ie["component_set"]):
        raise ValueError(f"source native report {label} input_summary.declared_component_keys inconsistent")
    if input_summary.get("multiplex") != ie.get("multiplex"):
        raise ValueError(f"source native report {label} input_summary.multiplex inconsistent")
    if input_summary.get("target_locus_ids") != ie.get("target_locus_ids"):
        raise ValueError(f"source native report {label} input_summary.target_locus_ids inconsistent")
    if input_summary.get("dataset_limitations") != report["limitations"]:
        raise ValueError(f"source native report {label} input_summary.dataset_limitations inconsistent")
    expected_native = report["model_class"] in NATIVE_MODEL_CLASSES and report["design_class"] in NATIVE_DESIGN_CLASSES
    if input_summary.get("native_eligible_design") != expected_native:
        raise ValueError(f"source native report {label} input_summary.native_eligible_design inconsistent")
    expected_contexts = sorted({item["context"] for item in report["inventory_records"] if isinstance(item, Mapping) and "context" in item})
    if input_summary.get("inventory_only_contexts") != expected_contexts:
        raise ValueError(f"source native report {label} input_summary.inventory_only_contexts inconsistent")

    ru = report["resource_usage"]
    if ru.get("limits") != _current_limits():
        raise ValueError(f"source native report {label} resource_usage.limits inconsistent")
    if ru.get("independent_unit_floor") != 2 or ru.get("completeness_floor_is_not_power") is not True:
        raise ValueError(f"source native report {label} resource_usage floor mirrors inconsistent")
    budget = ru["budget"]
    strata = report["strata"]
    arms = report["arms"]
    units = report["units"]
    requirements = report["requirements"]
    assays = report["assays"]
    observations = report["observations"]
    qc_records = report["qc_records"]
    units_by_id = {u["unit_id"]: u for u in units if isinstance(u, Mapping) and "unit_id" in u}
    arms_by_id = {a["arm_id"]: a for a in arms if isinstance(a, Mapping) and "arm_id" in a}
    comps_by_id = {
        c["component_id"]: c for c in report["assignment_components"]
        if isinstance(c, Mapping) and "component_id" in c
    }

    total_reg = sum(len(report[name]) for name in REGISTRY_NAMES)
    expected_index = 4 * total_reg + len(requirements) + len(qc_records) + len(assays)
    if budget.get("index_work") != expected_index:
        raise ValueError(f"source native report {label} budget.index_work inconsistent")

    expected_graph = sum(1 + len(u.get("assignment_component_ids", ())) for u in units)
    for arm in arms:
        alloc_ids = arm.get("allocated_unit_ids", ())
        anal_ids = arm.get("analyzed_unit_ids", ())
        alloc_inc = sum(len(units_by_id[uid]["assignment_component_ids"]) for uid in alloc_ids if uid in units_by_id)
        anal_inc = sum(len(units_by_id[uid]["assignment_component_ids"]) for uid in anal_ids if uid in units_by_id)
        expected_graph += 2 + 2 * len(alloc_ids) + 2 * len(anal_ids) + alloc_inc + anal_inc
    if strata and arms:
        expected_graph += len(strata) * len(arms)
        for arm in arms:
            alloc_ids = arm.get("allocated_unit_ids", ())
            alloc_inc = sum(len(units_by_id[uid]["assignment_component_ids"]) for uid in alloc_ids if uid in units_by_id)
            expected_graph += len(alloc_ids) + alloc_inc
    if budget.get("graph_work") != expected_graph:
        raise ValueError(f"source native report {label} budget.graph_work inconsistent")

    region_count = 0
    spatial_scope = report["research_scope"].get("spatial_scope")
    if isinstance(spatial_scope, Mapping):
        region_count = len(spatial_scope.get("region_ids", ()))
    expected_req_by_domain = {d: 0 for d in EMPIRICAL_DOMAINS}
    expected_cand_by_domain = {d: len(DOMAIN_ROLES[d]) * len(arms) for d in EMPIRICAL_DOMAINS}
    expected_sched = 0
    expected_common = 0
    expected_spatial = 0
    expected_long = 0
    expected_analyzed = sum(len(a.get("analyzed_unit_ids", ())) for a in arms)
    for req in requirements:
        arm = arms_by_id.get(req.get("arm_id"))
        if arm is None:
            continue
        uc = len(arm.get("analyzed_unit_ids", ()))
        sched_n = len(req.get("schedule", ()))
        slots = (
            uc * max(1, region_count)
            if req.get("domain") == D5 and req.get("role") == "per_region_compartment_niche_construct_coverage"
            else uc
        )
        dom = req.get("domain")
        if dom in expected_req_by_domain:
            expected_req_by_domain[dom] += sched_n * slots
        expected_sched += sched_n
        expected_common += slots
        if dom == D5:
            expected_spatial += sched_n * slots
        elif dom == D6:
            expected_long += sched_n * slots
        expected_analyzed += uc * max(1, sched_n)
    expected_spatial += sum(1 for o in observations if o.get("domain") == D5)
    expected_long += sum(1 for o in observations if o.get("domain") == D6)

    gates = report["evidence_gates"]
    expected_blocking_reasons = sum(len(gates[d].get("blocking_reasons", ())) for d in EMPIRICAL_DOMAINS)
    expected_blocking_bytes = sum(
        len(r.encode("utf-8")) for d in EMPIRICAL_DOMAINS for r in gates[d].get("blocking_reasons", ()) if isinstance(r, str)
    )
    for key, exp in (
        ("required_combinations", sum(expected_req_by_domain.values())),
        ("candidate_scopes", sum(expected_cand_by_domain.values())),
        ("schedule_work", expected_sched),
        ("common_completer_work", expected_common),
        ("analyzed_unit_work", expected_analyzed),
        ("spatial_work", expected_spatial),
        ("longitudinal_work", expected_long),
        ("blocking_reasons", expected_blocking_reasons),
        ("blocking_reason_bytes", expected_blocking_bytes),
    ):
        if budget.get(key) != exp:
            raise ValueError(f"source native report {label} budget.{key} inconsistent")
    if budget.get("required_combinations_by_domain") != expected_req_by_domain:
        raise ValueError(f"source native report {label} budget.required_combinations_by_domain inconsistent")
    if budget.get("candidate_scopes_by_domain") != expected_cand_by_domain:
        raise ValueError(f"source native report {label} budget.candidate_scopes_by_domain inconsistent")

    dom_res = ru.get("domain_resource_accounting", {})
    for d in EMPIRICAL_DOMAINS:
        dr = dom_res.get(d, {})
        if (
            dr.get("required_combinations") != expected_req_by_domain[d]
            or dr.get("candidate_scopes") != expected_cand_by_domain[d]
            or dr.get("blocking_reasons") != len(gates[d].get("blocking_reasons", ()))
        ):
            raise ValueError(f"source native report {label} domain_resource_accounting[{d}] inconsistent")

    for alloc_row in report["allocation_conservation"]:
        arm = arms_by_id.get(alloc_row.get("arm_id"))
        if arm is None:
            raise ValueError(f"source native report {label} allocation_conservation arm_id inconsistent")
        if alloc_row != _allocation_conservation_row(arm):
            raise ValueError(f"source native report {label} allocation_conservation inconsistent")

    for ind_row in report["independence_accounting"]:
        arm = arms_by_id.get(ind_row.get("arm_id"))
        if arm is None:
            raise ValueError(f"source native report {label} independence_accounting arm_id inconsistent")
        for field_ids, field_n in (
            ("allocated_unit_ids", "allocated_independent_component_n"),
            ("analyzed_unit_ids", "analyzed_independent_component_n"),
        ):
            unit_ids = sorted(set(arm.get(field_ids, ())))
            parent = {u: u for u in unit_ids}

            def _find(x: str) -> str:
                while parent[x] != x:
                    parent[x] = parent[parent[x]]
                    x = parent[x]
                return x

            first_by_comp: dict[str, str] = {}
            for uid in unit_ids:
                for cid in units_by_id.get(uid, {}).get("assignment_component_ids", ()):
                    if comps_by_id.get(cid, {}).get("clusters_units"):
                        if cid in first_by_comp:
                            r1, r2 = _find(first_by_comp[cid]), _find(uid)
                            if r1 != r2:
                                parent[max(r1, r2)] = min(r1, r2)
                        else:
                            first_by_comp[cid] = uid
            if ind_row.get(field_n) != len({_find(u) for u in unit_ids}):
                raise ValueError(f"source native report {label} independence_accounting.{field_n} inconsistent")

    obs_by_id = {
        o["observation_id"]: o
        for o in observations
        if isinstance(o, Mapping) and "observation_id" in o
    }
    obs_assess_by_id: dict[str, Mapping[str, Any]] = {}
    for row in report["observation_assessments"]:
        oid = row.get("observation_id")
        if isinstance(oid, str):
            obs_assess_by_id[oid] = row
        orig = obs_by_id.get(oid)
        if orig is not None:
            for k, v in orig.items():
                if not _strict_json.json_exact_equal(row.get(k), v):
                    raise ValueError(f"source native report {label} observation_assessments.{k} inconsistent")
        expected_status = (
            "measured_eligible"
            if row.get("status") == "measured" and not row.get("blocking_codes")
            else "not_measured_or_ineligible"
        )
        if row.get("empirical_status") != expected_status:
            raise ValueError(f"source native report {label} observation_assessments.empirical_status inconsistent")

    qc_rows = report["qc_assessments"]
    if len(qc_rows) != len(qc_records):
        raise ValueError(f"source native report {label} qc_assessments count inconsistent")
    for qc_row, qc in zip(qc_rows, qc_records):
        expected_complete = (qc.get("status") == "passed") and not qc_row.get("blocking_codes")
        if (
            qc_row.get("qc_id") != qc.get("qc_id")
            or qc_row.get("declared_status") != qc.get("status")
            or qc_row.get("qc_complete") != expected_complete
        ):
            raise ValueError(f"source native report {label} qc_assessments inconsistent")

    if gates[D1].get("gate_passed_for_research_evidence"):
        ctl_scope = report["research_scope"].get("control_scope", {})
        for arm in arms:
            ck = arm.get("control_kind")
            if ck and ck in ctl_scope and ctl_scope[ck].get("required") is not True:
                raise ValueError(f"source native report {label} research_scope.control_scope inconsistent")

    ls = report.get("longitudinal_summary")
    ld = report.get("longitudinal_design")
    if ld is not None:
        if (
            not isinstance(ls, Mapping)
            or ls.get("design_id") != ld.get("design_id")
            or ls.get("primary_time") != ld.get("primary_time")
            or ls.get("withdrawal_time") != ld.get("withdrawal_time")
            or ls.get("no_locf_or_time_pooling") is not True
            or ls.get("persistence_not_cell_coverage_durability") is not True
        ):
            raise ValueError(f"source native report {label} longitudinal_summary inconsistent")

    summaries = report["domain_summaries"]
    for d in EMPIRICAL_DOMAINS:
        s = summaries[d]
        rows = s.get("requirement_rows", [])
        if s.get("fulfilled_role_slot_count") != sum(1 for r in rows if isinstance(r, Mapping) and r.get("complete")):
            raise ValueError(f"source native report {label} domain_summaries[{d}].fulfilled_role_slot_count inconsistent")

    d4_part_expected = []
    for item in observations:
        if item.get("domain") == D4 and item.get("role") == "mutually_exclusive_target_partition":
            target = item.get("partition_target_count")
            reached = item.get("partition_reached_count")
            edited = item.get("partition_edited_count")
            d4_part_expected.append({
                "observation_id": item["observation_id"],
                "arm_id": item["arm_id"],
                "stratum_id": item["stratum_id"],
                "unit_id": item["unit_id"],
                "scheduled_time": item["scheduled_time"],
                "partition_target_count": target,
                "partition_reached_count": reached,
                "partition_edited_count": edited,
                "partition_unedited_count": item["partition_unedited_count"],
                "partition_bystander_count": item["partition_bystander_count"],
                "partition_indel_count": item["partition_indel_count"],
                "partition_ambiguous_count": item["partition_ambiguous_count"],
                "partition_monoallelic_intended_count": item["partition_monoallelic_intended_count"],
                "partition_biallelic_intended_count": item["partition_biallelic_intended_count"],
                "intended_only_over_target": (
                    None if target is None or target == 0 or edited is None
                    else {"numerator": edited, "denominator": target}
                ),
                "intended_only_among_reached": (
                    None if reached is None or reached == 0 or edited is None
                    else {"numerator": edited, "denominator": reached}
                ),
                "whole_target_and_among_reached_fractions_distinct": True,
            })
    d4_part_expected.sort(key=lambda r: r["observation_id"])
    if summaries[D4].get("partition_conservation_rows") != d4_part_expected:
        raise ValueError(f"source native report {label} domain_summaries[D4].partition_conservation_rows inconsistent")

    if summaries[D5].get("regional_coverage_rows") != _d5_regional_summary_rows(report, report):
        raise ValueError(f"source native report {label} domain_summaries[D5].regional_coverage_rows inconsistent")

    cov_rows, att_rows, disp_counts = _d6_longitudinal_summary_rows(report)
    if (
        summaries[D6].get("coverage_rows") != cov_rows
        or summaries[D6].get("attrition_rows") != att_rows
        or summaries[D6].get("followup_disposition_counts") != disp_counts
        or summaries[D6].get("persistence_not_cell_coverage_durability") is not True
        or summaries[D6].get("no_locf_or_time_pooling") is not True
        or summaries[D6].get("repeated_measured_coverage_required") is not True
    ):
        raise ValueError(f"source native report {label} domain_summaries[D6] inconsistent")

    rc = report["research_completeness"]
    if rc.get("overall_gate_passed_for_research_evidence") is True and rc.get("treated_scope_measured") is not True:
        raise ValueError(f"source native report {label} research_completeness.treated_scope_measured inconsistent")
    if rc.get("treated_scope_measured") is True:
        has_primary = any(
            arms_by_id.get(obs.get("arm_id"), {}).get("exposure_group") == "treated"
            and obs.get("domain") == D2
            and obs.get("role") == D2_REACH_ROLES[0]
            and obs_assess_by_id.get(obs.get("observation_id", ""), {}).get("empirical_status") == "measured_eligible"
            for obs in observations
        )
        if not has_primary:
            raise ValueError(f"source native report {label} treated_scope_measured=true without eligible treated D2 reach")


_REPORT_SPEC = _core.EmpiricalReportSpec(
    schema_id=SCHEMA_ID,
    label="delivery-coverage native identities",
    analysis_kind=ANALYSIS_KIND,
    domains=EMPIRICAL_DOMAINS,
    domain_codes=DOMAIN_CODES,
    domain_ledger_keys=DOMAIN_LEDGER_KEYS,
    core_domain_codes=CORE_CODES,
    reject_unexpected_report_keys=True,
    required_report_keys=(
        "schema_id", "input_schema_id", "analysis_kind", "scope_key", "research_only",
        "dataset_id", "scope_id", "scope_provenance", "scope_authenticated", "model_class", "design_class",
        "species_id", "model_id", "branch_id", "target_tissue_id", "target_cell_type_id",
        "target_compartment_id", "target_region_id", "target_construct_id", "target_body_site_id",
        "target_population_id", "target_population_description", "unit_kind", "time_origin_id", "time_unit",
        "index_exposure", "research_scope", "design_reporting_inventory", "observational_design",
        "longitudinal_design", "longitudinal_summary", "dataset_provenance", "strata", "arms",
        "assignment_components", "units", "requirements", "assays", "qc_records", "observations",
        "inventory_records", "evidence_ledger", "input_summary", "independence_accounting",
        "allocation_conservation", "domain_summaries", "evidence_gates", "observation_assessments",
        "qc_assessments", "research_completeness", "claim_flags", "readiness", "nonclaims",
        "resource_usage", "limitations", "method_limitations",
    ),
    registry_fields=REGISTRY_NAMES,
    object_fields=("index_exposure", "research_scope", "design_reporting_inventory", "dataset_provenance"),
    input_schema_id=INPUT_SCHEMA_ID,
    input_schema_id_in_report=True,
    scope_key=SCOPE_KEY,
    claim_keys=CLAIM_KEYS,
    nonclaims=NONCLAIMS,
    method_limitations=LIMITATIONS,
    expected_readiness_reasons=(NONCLAIMS["scoped_review_only"], NONCLAIMS["declared_provenance_unverified"]),
    native_model_classes=NATIVE_MODEL_CLASSES,
    native_design_classes=NATIVE_DESIGN_CLASSES,
    registry_count_fields=REGISTRY_NAMES,
    limit_keys={"max_diagnostic_sample_limit": "DIAGNOSTIC_SAMPLE_LIMIT"},
    record_kind_extractor=_count_record_kinds,
    extra_verifier=_verify_wave29_extras,
)


def assess_delivery_cell_coverage_empirical_input(document: Mapping[str, Any]) -> dict[str, Any]:
    """Validate declared native records and return fail-closed scoped evidence accounting.

    Decimal contract: accepts exact ``Decimal`` or finite numeric inputs for exact-scale
    fields, preserves arbitrary-precision finite ``Decimal`` arithmetic throughout, and
    returns normalized ``Decimal`` values without active-context precision rounding.
    """
    return _build_report(document)


def _validate_emitted_report(document: Mapping[str, Any], *, source_id: str = "native report") -> dict[str, Any]:
    """Structurally verify emitted delivery-coverage report without re-running _build_report."""
    report = _mapping(document, f"source {source_id}")
    if "arms" in report and isinstance(report["arms"], Sequence) and not isinstance(report["arms"], (str, bytes, bytearray)):
        for index, arm in enumerate(report["arms"]):
            if isinstance(arm, Mapping) and not isinstance(arm.get("arm_id"), str):
                raise ValueError(f"source {source_id} arms[{index}].arm_id must be a string")
    _core.verify_emitted_report_v1(
        report,
        _REPORT_SPEC,
        source_id=source_id,
        limits=_current_limits(),
    )
    return report


def encode_delivery_cell_coverage_empirical(
    report: Mapping[str, Any], *, validate: bool = True,
) -> bytes:
    """Stream canonical JSON plus newline in one pass, validating mirrors when requested."""
    if MAX_OUTPUT_BYTES < 1:
        raise ValueError("delivery-coverage empirical report cannot fit a trailing newline")
    writer = _CanonicalWriter(MAX_OUTPUT_BYTES - 1)
    try:
        _emit_canonical(report, writer)
    except ValueError as error:
        if "serialized bytes" in str(error):
            raise ValueError(f"{error} plus newline") from error
        raise
    data = writer.finish() + b"\n"
    if validate:
        _validate_emitted_report(report)
    return data
