"""Offline deterministic genomic-instability oncogenic empirical evidence accounting.

Inventories declared native animal-in-vivo, human-observational, and
human-interventional somatic editing/vector/cell-product records across six
ordered noncompensating domains. It performs independent-unit completeness and
denominator accounting only: no mutation-rate, clonal-selection, neoplasia,
risk, survival, safety, efficacy, or clinical model is fitted and no treatment
is recommended. Declared provenance is inventoried, not authenticated.
"""

from __future__ import annotations

import heapq
from collections.abc import Collection, Mapping, Sequence
from decimal import Decimal, localcontext
from pathlib import Path
from typing import Any

from . import _empirical_core as _core
from . import _strict_json as _strict_json

SCHEMA_ID = "baseevidence-genomic-instability-oncogenic-empirical/1"
INPUT_SCHEMA_ID = "baseevidence-genomic-instability-oncogenic-empirical-input/1"
ANALYSIS_KIND = "offline_deterministic_genomic_instability_somatic_mutation_oncogenic_independent_unit_evidence_accounting"  # SECRETS-GUARD-IGNORE: schema vocabulary
SCOPE_KEY = "genomic_instability_oncogenic_empirical"  # SECRETS-GUARD-IGNORE: schema vocabulary
PREFIX = SCOPE_KEY
D1 = f"{PREFIX}.exposure_persistence_baseline_and_independent_unit_denominator"
D2 = f"{PREFIX}.chromosomal_structural_instability"
D3 = f"{PREFIX}.somatic_sequence_mutation_and_off_target_editing"
D4 = f"{PREFIX}.clonal_selection_and_expansion"
D5 = f"{PREFIX}.pathology_confirmed_neoplasia_and_tissue_incidence"
D6 = f"{PREFIX}.post_cessation_latency_and_late_surveillance_denominator"
EMPIRICAL_DOMAINS = (D1, D2, D3, D4, D5, D6)
DOMAIN_CODES = {f"D{index}": domain for index, domain in enumerate(EMPIRICAL_DOMAINS, 1)}
DOMAIN_LEDGER_KEYS = {domain: domain for domain in EMPIRICAL_DOMAINS}
CORE_CODES = frozenset({"D1", "D2", "D3", "D4", "D5", "D6"})
MAXIMUM_POSITIVE_CLAIM = "eligible_for_scoped_human_review"  # SECRETS-GUARD-IGNORE: public claim ceiling

D1_ROLES = (
    "administration_and_index_exposure",
    "editor_biological_activity",
    "vector_biological_activity",
    "vector_genome_presence",
    "integration_presence",
    "edit_persistence",
    "downstream_clone_lesion_persistence",
    "baseline_somatic_mutation",
    "baseline_clonal_mosaicism_chip",
    "baseline_pre_existing_lesions",
)
D1_BASELINE_ROLES = frozenset({
    "baseline_somatic_mutation", "baseline_clonal_mosaicism_chip", "baseline_pre_existing_lesions",
})
D1_MEASUREMENT_KIND_BY_ROLE = {
    "administration_and_index_exposure": "administration",
    "editor_biological_activity": "editor_activity",
    "vector_biological_activity": "vector_activity",
    "vector_genome_presence": "vector_genome",
    "integration_presence": "integration",
    "edit_persistence": "edit_persistence",
    "downstream_clone_lesion_persistence": "downstream_clone_lesion_persistence",
    "baseline_somatic_mutation": "baseline_somatic_mutation",
    "baseline_clonal_mosaicism_chip": "baseline_mosaicism_chip",
    "baseline_pre_existing_lesions": "baseline_pre_existing_lesion",
}
D1_MEASUREMENT_KINDS = frozenset(D1_MEASUREMENT_KIND_BY_ROLE.values())
D1_EVIDENCE_BASIS_BY_ROLE = {
    "administration_and_index_exposure": "direct_administration",
    "editor_biological_activity": "direct_activity",
    "vector_biological_activity": "direct_activity",
    "vector_genome_presence": "direct_vector_genome",
    "integration_presence": "direct_integration",
    "edit_persistence": "direct_edit",
    "downstream_clone_lesion_persistence": "direct_clone_lesion_persistence",
    "baseline_somatic_mutation": "direct_baseline_measurement",
    "baseline_clonal_mosaicism_chip": "direct_baseline_measurement",
    "baseline_pre_existing_lesions": "direct_baseline_measurement",
}

D2_STRUCTURAL_CLASSES = (
    "large_deletion",
    "cnv_gain_loss",
    "aneuploidy",
    "ploidy",
    "duplication",
    "inversion",
    "intrachromosomal_translocation",
    "interchromosomal_translocation",
    "complex_rearrangement",
    "vector_integration_host_deletion_vector_rearrangement",
)
D2_DAMAGE_MARKER_ROLE = "damage_marker_supporting_only"  # SECRETS-GUARD-IGNORE: schema vocabulary
D2_ROLES = D2_STRUCTURAL_CLASSES + (D2_DAMAGE_MARKER_ROLE,)

D1_GENOMIC_ROLES = frozenset({
    "integration_presence", "vector_genome_presence", "edit_persistence",
    "downstream_clone_lesion_persistence", "baseline_somatic_mutation", "baseline_clonal_mosaicism_chip",
})
SEQUENCE_METHODS = frozenset({"targeted_capture", "whole_genome_sequencing", "long_read_sequencing", "short_amplicon"})
GENOME_WIDE_METHODS = frozenset({"whole_genome_sequencing", "long_read_sequencing", "microarray", "karyotype", "optical_mapping"})
SV_METHODS = frozenset({
    "targeted_capture", "whole_genome_sequencing", "long_read_sequencing", "optical_mapping",
    "microarray", "karyotype", "fish",
})
INTEGRATION_METHODS = frozenset({
    "targeted_capture", "long_read_sequencing", "whole_genome_sequencing", "optical_mapping",
})
VECTOR_GENOME_METHODS = frozenset({
    "qpcr", "targeted_capture", "long_read_sequencing", "whole_genome_sequencing",
})
DAMAGE_MARKER_METHODS = frozenset({"immunohistochemistry", "flow_cytometry", "other_declared"})
D1_ROLE_METHOD_CLASSES = {
    "administration_and_index_exposure": frozenset({"other_declared"}),
    "editor_biological_activity": frozenset({"other_declared", "flow_cytometry", "qpcr", "immunohistochemistry"}),
    "vector_biological_activity": frozenset({"other_declared", "flow_cytometry", "qpcr", "immunohistochemistry"}),
    "integration_presence": INTEGRATION_METHODS,
    "vector_genome_presence": VECTOR_GENOME_METHODS,
    "edit_persistence": SEQUENCE_METHODS,
    "downstream_clone_lesion_persistence": SEQUENCE_METHODS,
    "baseline_somatic_mutation": SEQUENCE_METHODS,
    "baseline_clonal_mosaicism_chip": SEQUENCE_METHODS,
    "baseline_pre_existing_lesions": frozenset({"pathology_review", "other_declared"}),
}
D1_ROLE_MEASUREMENT_TARGETS = {
    "administration_and_index_exposure": frozenset({"exposure_state"}),
    "editor_biological_activity": frozenset({"exposure_state"}),
    "vector_biological_activity": frozenset({"exposure_state"}),
    "integration_presence": frozenset({"integration_junction"}),
    "vector_genome_presence": frozenset({"vector_genome", "copy_number"}),
    "edit_persistence": frozenset({"editing_outcome", "mutation"}),
    "downstream_clone_lesion_persistence": frozenset({"clone"}),
    "baseline_somatic_mutation": frozenset({"mutation"}),
    "baseline_clonal_mosaicism_chip": frozenset({"mutation"}),
    "baseline_pre_existing_lesions": frozenset({"pathology"}),
}
D2_GENOME_WIDE_ROLES = frozenset({"aneuploidy", "ploidy"})
D2_ROLE_METHOD_CLASSES = {
    "large_deletion": SV_METHODS,
    "cnv_gain_loss": SV_METHODS | {"qpcr"},
    "aneuploidy": GENOME_WIDE_METHODS,
    "ploidy": GENOME_WIDE_METHODS,
    "duplication": SV_METHODS | {"qpcr"},
    "inversion": SV_METHODS,
    "intrachromosomal_translocation": SV_METHODS,
    "interchromosomal_translocation": SV_METHODS,
    "complex_rearrangement": SV_METHODS,
    "vector_integration_host_deletion_vector_rearrangement": INTEGRATION_METHODS,
    D2_DAMAGE_MARKER_ROLE: DAMAGE_MARKER_METHODS,
}

D3_LESION_ROLE_TO_CLASS = {
    "intended_on_target_edit": "intended_on_target",
    "on_target_bystander_edit": "on_target_bystander",
    "unintended_on_target_indel": "unintended_on_target_indel",
    "off_target_snv_indel": "off_target_snv_indel",
    "spontaneous_or_de_novo_mutation": "spontaneous_de_novo",
    "pre_existing_germline_or_somatic": "pre_existing",
    "technical_artifact": "technical_artifact",
    "unknown_origin": "unknown",
}
D3_SPECIAL_ROLES = (
    "baseline_germline_exclusion",
    "variant_nomination_scope",
    "direct_relevant_cell_confirmation",
)
D3_ROLES = tuple(D3_LESION_ROLE_TO_CLASS) + D3_SPECIAL_ROLES
D3_LESION_CLASSES = frozenset(D3_LESION_ROLE_TO_CLASS.values())

D4_ROLES = (
    "clone_identity_and_edited_state",
    "variant_allele_fraction",
    "cancer_cell_fraction_and_purity",
    "driver_and_selection_scope",
    "longitudinal_clone_expansion",
    "tissue_region_clone_distribution",
    "edited_unmodified_population_separation",
)
D4_ROLE_PRIMARY_METRIC = {
    "variant_allele_fraction": "vaf",
    "cancer_cell_fraction_and_purity": "ccf",
    "longitudinal_clone_expansion": "vaf",
    "tissue_region_clone_distribution": "vaf",
}
D5_ROLES = (
    "pathology_taxonomy_and_review",
    "baseline_prevalent_neoplasia",
    "incident_neoplasia_incidence",
    "organ_examined_incidence",
    "multiplicity_latency",
    "metastasis_and_cause",
    "terminal_disposition_ascertainment",
)
D5_PATHOLOGY_ROLES = frozenset(D5_ROLES) - {"terminal_disposition_ascertainment"}
D5_ORGAN_SPECIFIC_ROLES = frozenset({"organ_examined_incidence"})
PATHOLOGY_ASSAY_METHODS = frozenset({"pathology_review"})
PATHOLOGY_ASSAY_TARGETS = frozenset({"pathology"})
D5_NEOPLASTIC_BEHAVIOURS = frozenset({"benign", "borderline", "malignant"})
D5_NON_NEOPLASTIC_OR_UNCLASSIFIED = frozenset({"hyperplasia", "unclassified"})
D5_NEGATIVE_BEHAVIOURS = frozenset({"not_applicable", "hyperplasia", "unclassified"})
PATHOLOGY_CAPABLE_SOURCES = frozenset({
    "biopsy", "resection", "autopsy", "scheduled_necropsy", "morbid_necropsy", "other_animal_pathology", "registry",
})
D5_TERMINAL_SOURCES = frozenset({"scheduled_necropsy", "morbid_necropsy", "autopsy"})
D6_LATE_NEOPLASTIC_EVENTS = frozenset({"new_primary", "recurrence", "metastasis", "persistence", "progression"})
D6_INDEX_LINKED_EVENTS = frozenset({"recurrence", "metastasis", "persistence", "progression"})
D6_EVENT_D5_RELATIONS = {
    "new_primary": frozenset({"primary", "new_primary"}),
    "recurrence": frozenset({"recurrence"}),
    "metastasis": frozenset({"metastasis"}),
    "persistence": frozenset({"persistence"}),
    "progression": frozenset({"primary", "new_primary", "recurrence", "metastasis", "persistence"}),
}
D6_ROLES = (
    "administration_cessation",
    "editor_and_vector_activity_clearance",
    "vector_genome_persistence",
    "edit_persistence",
    "lesion_clone_persistence",
    "late_surveillance_ascertainment",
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

ROLE_ENDPOINT_KIND = {
    D1: {
        "administration_and_index_exposure": "exposure_state",
        "editor_biological_activity": "exposure_state",
        "vector_biological_activity": "exposure_state",
        "vector_genome_presence": "exposure_state",
        "integration_presence": "exposure_state",
        "edit_persistence": "persistence_state",
        "downstream_clone_lesion_persistence": "persistence_state",
        "baseline_somatic_mutation": "baseline_state",
        "baseline_clonal_mosaicism_chip": "baseline_state",
        "baseline_pre_existing_lesions": "baseline_state",
    },
    D2: {role: "structural_instability" for role in D2_STRUCTURAL_CLASSES} | {
        D2_DAMAGE_MARKER_ROLE: "damage_marker",
    },
    D3: {role: "sequence_lesion" for role in D3_LESION_ROLE_TO_CLASS} | {
        "baseline_germline_exclusion": "germline_exclusion",
        "variant_nomination_scope": "variant_nomination",
        "direct_relevant_cell_confirmation": "direct_confirmation",
    },
    D4: {
        "clone_identity_and_edited_state": "clone_identity",
        "variant_allele_fraction": "vaf_quantification",
        "cancer_cell_fraction_and_purity": "ccf_quantification",
        "driver_and_selection_scope": "clone_identity",
        "longitudinal_clone_expansion": "clone_expansion",
        "tissue_region_clone_distribution": "clone_distribution",
        "edited_unmodified_population_separation": "clone_distribution",
    },
    D5: {
        "pathology_taxonomy_and_review": "pathology",
        "baseline_prevalent_neoplasia": "pathology",
        "incident_neoplasia_incidence": "incidence",
        "organ_examined_incidence": "incidence",
        "multiplicity_latency": "incidence",
        "metastasis_and_cause": "pathology",
        "terminal_disposition_ascertainment": "incidence",
    },
    D6: {
        "administration_cessation": "cessation_state",
        "editor_and_vector_activity_clearance": "cessation_state",
        "vector_genome_persistence": "cessation_state",
        "edit_persistence": "cessation_state",
        "lesion_clone_persistence": "cessation_state",
        "late_surveillance_ascertainment": "late_surveillance",
    },
}
ENDPOINT_KINDS = frozenset(kind for values in ROLE_ENDPOINT_KIND.values() for kind in values.values())

EXPECTED_MEASUREMENT_CLASS = {
    "exposure_state": "categorical",
    "persistence_state": "categorical",
    "baseline_state": "categorical",
    "structural_instability": "quantitative",
    "damage_marker": "quantitative",
    "sequence_lesion": "quantitative",
    "germline_exclusion": "categorical",
    "variant_nomination": "categorical",
    "direct_confirmation": "categorical",
    "clone_identity": "categorical",
    "vaf_quantification": "quantitative",
    "ccf_quantification": "quantitative",
    "clone_expansion": "quantitative",
    "clone_distribution": "quantitative",
    "pathology": "pathology",
    "incidence": "pathology",
    "cessation_state": "categorical",
    "late_surveillance": "pathology",
}
MEASUREMENT_CLASSES = frozenset(EXPECTED_MEASUREMENT_CLASS.values())
QUANTITATIVE_ENDPOINT_KINDS = frozenset({
    "structural_instability", "damage_marker", "sequence_lesion", "vaf_quantification",
    "ccf_quantification", "clone_expansion", "clone_distribution",
})
REQUIRES_LOD_KINDS = frozenset({
    "exposure_state", "baseline_state", "persistence_state", "structural_instability", "damage_marker",
    "sequence_lesion", "vaf_quantification", "ccf_quantification", "clone_expansion", "clone_distribution",
    "pathology", "incidence", "late_surveillance",
})
GENOMIC_ASSAY_KINDS = frozenset({
    "structural_instability", "damage_marker", "sequence_lesion", "germline_exclusion",
    "variant_nomination", "direct_confirmation",
})
D5_ENDPOINT_KINDS = frozenset({"pathology", "incidence"})
QC_PROFILE_BY_ENDPOINT_KIND = {kind: kind for kind in ENDPOINT_KINDS}
QC_PROFILE_COMPONENTS = {
    "exposure_state": frozenset({"provenance_chain", "exposure_timeline", "sensitivity_lod"}),
    "persistence_state": frozenset({"provenance_chain", "persistence_assay", "sensitivity_lod"}),
    "baseline_state": frozenset({"provenance_chain", "baseline_assay", "sensitivity_lod"}),
    "structural_instability": frozenset({
        "provenance_chain", "sensitivity_lod", "positive_control", "negative_control", "structural_call_qc",
    }),
    "damage_marker": frozenset({"provenance_chain", "sensitivity_lod", "positive_control"}),
    "sequence_lesion": frozenset({
        "provenance_chain", "sensitivity_lod", "positive_control", "negative_control", "nomination_qc",
    }),
    "germline_exclusion": frozenset({"provenance_chain", "germline_control"}),
    "variant_nomination": frozenset({"provenance_chain", "variant_database_version"}),
    "direct_confirmation": frozenset({"provenance_chain", "sensitivity_lod", "direct_cell_confirmation_qc"}),
    "clone_identity": frozenset({"provenance_chain", "lineage_identity"}),
    "vaf_quantification": frozenset({"provenance_chain", "sensitivity_lod", "depth_qc"}),
    "ccf_quantification": frozenset({"provenance_chain", "purity_qc", "allele_cn_qc"}),
    "clone_expansion": frozenset({"provenance_chain", "sensitivity_lod", "comparability_qc"}),
    "clone_distribution": frozenset({"provenance_chain", "regional_sampling_qc"}),
    "pathology": frozenset({"provenance_chain", "pathology_review_qc", "taxonomy_version_qc"}),
    "incidence": frozenset({"provenance_chain", "denominator_qc", "pathology_review_qc"}),
    "cessation_state": frozenset({"provenance_chain", "cessation_chronology_qc"}),
    "late_surveillance": frozenset({"provenance_chain", "late_surveillance_completeness", "sensitivity_lod"}),
}
QC_COMPONENTS = frozenset().union(*QC_PROFILE_COMPONENTS.values())

MODEL_CLASSES = frozenset({
    "animal", "human", "ex_vivo", "organoid", "cell_line", "in_silico", "model_only", "other_non_native",
})
NATIVE_MODEL_CLASSES = frozenset({"animal", "human"})
DESIGN_CLASSES = frozenset({
    "animal_in_vivo", "human_observational", "human_interventional",
    "ex_vivo", "organoid", "cell_line", "in_silico", "model_only", "other_non_native",
})
NATIVE_DESIGN_CLASSES = frozenset({"animal_in_vivo", "human_observational", "human_interventional"})
MODEL_DESIGN_CLASSES = {
    "animal": frozenset({"animal_in_vivo"}),
    "human": frozenset({"human_observational", "human_interventional"}),
    "ex_vivo": frozenset({"ex_vivo"}),
    "organoid": frozenset({"organoid"}),
    "cell_line": frozenset({"cell_line"}),
    "in_silico": frozenset({"in_silico"}),
    "model_only": frozenset({"model_only"}),
    "other_non_native": frozenset({"other_non_native"}),
}
UNIT_KINDS = frozenset({"organism", "participant", "culture", "model", "other"})
PRODUCT_MODES = frozenset({
    "in_vivo_somatic_editing", "ex_vivo_modified_cell_recipient", "vector_gene_therapy", "other_somatic_exposure",
})
EDITING_MODALITIES = frozenset({
    "base_editor", "prime_editor", "nuclease", "vector_gene_therapy", "cell_product", "other_somatic_editing",
})
COMPONENT_TYPES = frozenset({
    "editor", "vector", "guide_rna", "cell_product", "donor_template", "other_component",
})
CONTROL_KINDS = frozenset({
    "vehicle", "mock", "editor_null", "vector_only", "untreated", "active_comparator",
    "positive_hazard", "unexposed_reference", "sham", "other_declared",
})
HUMAN_CONTROL_KINDS = CONTROL_KINDS - {"sham"}
OBSERVATIONAL_CONTROL_KINDS = frozenset({"unexposed_reference", "active_comparator"})
ALLOCATION_BASES = frozenset({"researcher_assigned", "observed_exposure"})
COMPONENT_KINDS = frozenset({
    "cage", "litter", "housing", "site", "run", "household", "clinic", "cohort",
    "operator", "assay_batch", "husbandry_run", "other",
})
CLUSTERING_COMPONENT_KINDS = frozenset({
    "cage", "litter", "housing", "site", "run", "household", "husbandry_run", "cohort", "other",
})
NON_CLUSTERING_COMPONENT_KINDS = frozenset({"clinic", "operator", "assay_batch"})
ANIMAL_COMPONENT_KINDS = frozenset({
    "cage", "litter", "housing", "site", "run", "operator", "assay_batch", "husbandry_run", "other",
})
HUMAN_COMPONENT_KINDS = frozenset({"site", "clinic", "household", "cohort", "operator", "assay_batch", "other"})
TERMINAL_DISPOSITIONS = frozenset({
    "survived_to_horizon", "died", "euthanized_scheduled", "euthanized_morbid", "lost_to_followup",
    "withdrawn", "unknown",
})
HUMAN_TERMINAL_DISPOSITIONS = frozenset({"survived_to_horizon", "died", "lost_to_followup", "withdrawn", "unknown"})
REQUIRING_TERMINAL_TIME = frozenset({"died", "euthanized_scheduled", "euthanized_morbid", "lost_to_followup", "withdrawn"})
DEATH_DISPOSITIONS = frozenset({"died", "euthanized_scheduled", "euthanized_morbid"})
PHASES = frozenset({"baseline", "on_exposure", "post_cessation", "late_surveillance", "terminal", "other_declared"})
OBSERVATION_STATUSES = frozenset({"measured", "missing", "unknown", "not_assessed", "unevaluable", "conflicting"})
DETECTION_STATUSES = frozenset({
    "positive", "negative", "observed_zero", "below_lod", "below_loq", "assessed", "not_applicable", "unknown",
})
TECHNICAL_ARTIFACT_KINDS = frozenset({
    "none", "cell", "section", "library", "assay", "technical_repeat", "visit", "organ", "lesion",
    "clone", "timepoint",
})
SYSTEM_CONTEXTS = frozenset({"in_vivo", "ex_vivo", "organoid", "cell_line", "in_silico", "model_only", "other_non_native"})
MATRICES = frozenset({
    "blood", "plasma_serum_blood", "tissue", "organ_tissue", "multi_tissue", "genomic_dna",
    "clinical_record", "registry", "pathology_record", "reference_sequence", "other_in_vivo",
    "other_non_native",
})
ASSAY_SCOPES = frozenset({"targeted", "genome_wide", "multi_organ", "organism", "registry", "clinical", "not_applicable"})
CELLULAR_RESOLUTIONS = frozenset({"bulk", "single_cell", "tissue_section", "organ", "organism", "not_applicable"})
METHOD_CLASSES = frozenset({
    "targeted_capture", "whole_genome_sequencing", "long_read_sequencing", "optical_mapping",
    "microarray", "karyotype", "fish", "qpcr", "short_amplicon", "flow_cytometry",
    "immunohistochemistry", "pathology_review", "other_declared", "not_applicable",
})
MEASUREMENT_TARGETS = frozenset({
    "structural_variant", "copy_number", "integration_junction", "vector_genome", "mutation",
    "editing_outcome", "clone", "pathology", "exposure_state", "baseline_state", "not_applicable",
})
REVIEW_MODES = frozenset({"masked", "informed_independent_multi_level_peer", "not_applicable"})
BASELINE_OR_POST = frozenset({"baseline", "post", "both", "not_applicable"})
PATHOLOGY_TAXONOMY_SYSTEMS = frozenset({"WHO_ICD-O", "INHAND"})
TAXONOMY_SYSTEMS = PATHOLOGY_TAXONOMY_SYSTEMS | {"not_applicable"}  # SECRETS-GUARD-IGNORE: schema vocabulary

PERSISTENCE_STATES = frozenset({"absent", "persistent", "cleared", "resolved", "present", "unknown", "not_applicable"})
ACTIVITY_STATES = frozenset({"ceased", "persistent", "unknown", "not_applicable"})
PERSISTENCE_EVIDENCE_BASES = frozenset({
    "direct_administration", "direct_activity", "direct_vector_genome", "direct_integration", "direct_edit",
    "direct_clone_persistence", "direct_lesion_persistence", "direct_clone_lesion_persistence",
    "direct_baseline_measurement", "edit_presence_only", "inferred", "not_applicable",
})
BASELINE_PREVALENCE_STATUSES = frozenset({"present", "absent", "not_assessed", "unknown", "not_applicable"})
DISEASE_TEMPORALITIES = frozenset({
    "baseline_prevalent", "incident", "terminal_detected_unknown_onset", "unknown", "not_applicable",
})
D3_LESION_ORIGINS = frozenset({"germline", "somatic", "technical", "unknown", "not_applicable"})
D3_MEASUREMENT_BASES = frozenset({
    "direct_sequence_edit", "direct_sequence_mutation", "editing_efficiency_surrogate", "damage_marker",
    "inferred", "not_applicable",
})
BASELINE_ORIGIN_STATUSES = frozenset({"pre_existing", "incident", "unknown", "not_applicable"})
NOMINATION_LEVELS = frozenset({"in_silico", "in_vitro", "cellular", "direct_relevant_cell", "not_applicable"})
CONFIRMATION_STATUSES = frozenset({
    "nominated_only", "direct_relevant_cell_confirmed", "not_confirmed", "inferred", "not_applicable",
})
CONFIRMATION_SCOPES = frozenset({"targeted_nominated_loci_only", "genome_wide", "not_applicable"})
D4_CLONE_IDENTITY_BASES = frozenset({"direct", "inferred", "not_applicable"})
D4_EDITED_STATES = frozenset({"edited", "unmodified", "mixed", "unknown", "not_applicable"})
D4_CLONE_ROLES = frozenset({"driver", "putative_driver", "passenger", "unknown", "not_applicable"})
D4_SELECTION_SCOPES = frozenset({"TP53", "oncogene", "other_declared", "not_applicable"})
PATHOLOGY_CONFIRMATION_STATUSES = frozenset({
    "confirmed_positive", "confirmed_negative", "not_confirmed", "not_assessed", "not_applicable",
})
LESION_BEHAVIOURS = frozenset({"hyperplasia", "benign", "malignant", "borderline", "unclassified", "not_applicable"})
LESION_RELATIONS = frozenset({
    "primary", "metastasis", "recurrence", "new_primary", "persistence", "not_applicable",
})
ORGANISM_INCIDENCE_STATUSES = frozenset({"positive", "negative", "unknown", "not_assessed", "not_applicable"})
ASCERTAINMENT_SOURCES = frozenset({
    "clinical", "registry", "biopsy", "resection", "autopsy", "scheduled_necropsy", "morbid_necropsy",
    "other_animal_pathology", "imaging", "cytology", "not_applicable",
})
HUMAN_ASCERTAINMENT_SOURCES = frozenset({"clinical", "registry", "biopsy", "resection", "autopsy"})
ANIMAL_ASCERTAINMENT_SOURCES = frozenset({
    "clinical", "biopsy", "scheduled_necropsy", "morbid_necropsy", "autopsy", "other_animal_pathology",
})
CESSATION_STATUSES = frozenset({"closed", "not_closed", "unknown", "not_applicable"})
D6_PERSISTENCE_STATES = frozenset({"persistent", "absent", "cleared", "resolved", "unknown", "not_applicable"})
LATE_EVENT_TYPES = frozenset({
    "new_primary", "recurrence", "metastasis", "persistence", "progression", "none", "unknown", "not_applicable",
})
INDEX_LINKAGE_STATUSES = frozenset({"linked", "indeterminate", "not_applicable"})
LATE_UNIT_RISK_STATUSES = frozenset({
    "at_risk", "death_before_late", "death_during_late", "lost_to_followup", "withdrawn",
    "competing_event", "unknown", "not_applicable",
})
LATE_RISK_BUCKETS = (
    "at_risk_through_final_unit_ids",
    "death_before_late_unit_ids",
    "death_during_late_unit_ids",
    "lost_to_followup_unit_ids",
    "withdrawn_unit_ids",
    "competing_event_unit_ids",
    "unknown_late_status_unit_ids",
)
LATE_RISK_BUCKET_TO_STATUS = {
    "at_risk_through_final_unit_ids": "at_risk",
    "death_before_late_unit_ids": "death_before_late",
    "death_during_late_unit_ids": "death_during_late",
    "lost_to_followup_unit_ids": "lost_to_followup",
    "withdrawn_unit_ids": "withdrawn",
    "competing_event_unit_ids": "competing_event",
    "unknown_late_status_unit_ids": "unknown",
}
ACTUAL_COVERAGE_SOURCES = frozenset({"actual_registry", "actual_vital_status", "actual_registry_and_vital"})
STRUCTURAL_TRIGGERS = frozenset({"mechanism", "vector", "multiplex", "tissue", "not_applicable"})
REQUIRED_STRUCTURAL_TRIGGERS = frozenset({"mechanism", "vector", "multiplex", "tissue"})
DESIGN_REPORTING_STATUSES = frozenset({"declared_complete", "incomplete"})
OBSERVATIONAL_DESIGN_TYPES = frozenset({
    "incident_new_user_cohort", "new_user_active_comparator_cohort", "prevalent_new_user_cohort",
    "prevalent_user_cohort", "target_trial_emulation", "nested_case_control", "self_controlled_case_series",
    "other_declared_native_observational",
})
NEW_USER_DESIGN_TYPES = frozenset({"incident_new_user_cohort", "new_user_active_comparator_cohort"})
EXPOSURE_USER_STATUSES = frozenset({"new_user", "prevalent_user", "mixed", "not_applicable"})
INCIDENT_EXPLICIT_NON_INCIDENT_DESIGNS = frozenset({
    "prevalent_user_cohort", "prevalent_new_user_cohort", "nested_case_control", "self_controlled_case_series",
    "other_declared_native_observational",
})

CLAIM_KEYS = (
    "genomic_instability_established",
    "mutation_excess_established",
    "off_target_attribution_established",
    "clonal_selection_established",
    "neoplasia_causality_established",
    "neoplasia_risk_established",
    "neoplasia_safety_established",
    "human_relevance_established",
    "clinical_safety_established",
    "clinical_efficacy_established",
    "readiness_established",
    "treatment_authorization_established",
)
NONCLAIMS = {
    "not_recommendation_or_authority": "This assessor never recommends treatment and is not a safety score, risk model, or clinical authority.",
    "no_mutation_rate_or_burden_model": "No mutation rate, mutation burden, exposure-response, clonal-selection, or editing-efficiency model is fitted.",
    "no_survival_risk_or_latency_model": "No Kaplan-Meier, cumulative-incidence, hazard, risk, latency-effect, or neoplasia-prediction model is fitted.",
    "no_pairwise_interaction_claims": "One versioned index exposure with an explicit component set is inventoried; multiplex is representable but no A/B/AB or component-interaction claim is made.",
    "positive_outcomes_are_complete": "Measured positive mutation, clone, or tumor outcomes are complete measured evidence, not gate failures and not causal or risk conclusions.",
    "negative_zero_not_safety": "Negative, absent, or observed-zero results never establish zero risk, no instability, or safety; unknown denominators remain null, never zero.",
    "unknown_null_not_zero": "Missing, null, unknown, not_assessed, unevaluable, conflicting, below-LOD, and below-LOQ remain distinct from measured positive, negative, and observed zero.",
    "size_convention_no_double_count": "Deterministic convention: small sequence changes <=50 bp are D3 and >50 bp or breakpoint-resolved structural events are D2; one event identity is never double-counted across D2 and D3.",
    "damage_marker_supporting_only": "Gamma-H2AX, comet, p53, and other damage markers are supporting only and never fixed structural lesions.",
    "bystander_not_off_target": "On-target bystander editing is distinct from off-target SNV/indel attribution; editing efficiency is not mutation burden.",
    "vaf_not_ccf": "VAF is distinct from cancer cell fraction and clone identity; CCF requires purity/composition, allele-specific copy number/ploidy, and multiplicity or stays null.",
    "expansion_not_neoplasia": "Clone expansion requires the same clone at least twice with comparable assay/tissue/resolution/LOD and never by itself establishes neoplasia.",
    "baseline_prevalent_not_incident": "Baseline-positive somatic mutation, mosaicism/CHIP, and lesions are prevalent and never incident.",
    "persistent_not_cessation": "Persistent vector/editor activity, permanent edits, single administration, and persistent lesions never make cessation or late surveillance not applicable.",
    "pathology_review_dual_mode": "Qualified pathology review permits actual masked review or prespecified informed independent multi-level peer review; the latter is never labeled blinded.",
    "declared_provenance_unverified": "Every provenance and identity declaration is inventoried, not authenticated.",
    "scoped_review_only": "Complete applicable-domain research accounting permits at most eligible_for_scoped_human_review, meaning scoped human reviewer assessment and never clinical eligibility.",
    "independent_unit_floor_not_power": "Visits, organs, lesions, clones, cells, sections, libraries, assays, and technical repeats nest within participants/animals and never inflate independent n; two independent units per required arm/stratum are a completeness floor, never power.",
}
LIMITATIONS = (
    "Deterministic standard-library accounting of declared native records only; no biological, mutation-burden, clonal-selection, neoplasia, risk, survival, or efficacy model is run.",
    "Provenance, index-exposure identity, allocation, clustering, assay, QC, genomic, pathology, cessation, and late-surveillance declarations remain unauthenticated.",
    "Research completeness is not genomic instability, mutation excess, off-target attribution, clonal selection, neoplasia causality/risk/safety, human relevance, readiness, or authorization.",
    "Synthetic, derived, model, proxy, inferred, QC-only, non-native, ex-vivo, organoid, cell-line, and in-silico records are inventoried but cannot satisfy native recipient outcome gates.",
    "At least two genuinely independent participants/animals per required arm/stratum is a completeness floor, never statistical power.",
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
MAX_ORGAN_TISSUE_IDS = 128
MAX_COMPONENT_SET = 256
MAX_NOMINATED_LOCI = 128
MAX_LATE_RISK_SETS = MAX_ARMS
MAX_REQUIRED_COMBINATIONS = 1_000_000
MAX_CANDIDATE_SCOPES = 1_000_000
MAX_INDEX_WORK = 1_000_000
MAX_GRAPH_WORK = 1_000_000
MAX_ANALYZED_UNIT_WORK = 1_000_000
MAX_COMMON_COMPLETERS = 1_000_000
MAX_SCHEDULE_WORK = 1_000_000
MAX_CLONE_WORK = 1_000_000
MAX_LESION_WORK = 1_000_000
MAX_PATHOLOGY_WORK = 1_000_000
MAX_TERMINAL_WORK = 1_000_000
MAX_ORGAN_TISSUE_WORK = 1_000_000
MAX_BLOCKING_REASONS = 20_000
MAX_BLOCKING_REASON_BYTES = 4_000_000
MAX_BLOCKING_REASON_TEXT_BYTES = 1_024
DIAGNOSTIC_SAMPLE_LIMIT = 8
MAX_GAPS_RETAINED = 512
MAX_NATIVE_NUMBER = Decimal("1e300")


def _truncate_utf8_bytes(value: str) -> str:
    return _strict_json.truncate_utf8_bytes(value, MAX_BLOCKING_REASON_TEXT_BYTES)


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
        self.clones = 0
        self.lesions = 0
        self.pathology = 0
        self.terminal = 0
        self.organ_tissues = 0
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

    def charge_clones(self, count: int) -> None:
        if self.clones + count > MAX_CLONE_WORK:
            raise ValueError(f"clone/lesion work exceeds preflight budget {MAX_CLONE_WORK}")
        self.clones += count

    def charge_lesions(self, count: int) -> None:
        if self.lesions + count > MAX_LESION_WORK:
            raise ValueError(f"structural/sequence lesion work exceeds preflight budget {MAX_LESION_WORK}")
        self.lesions += count

    def charge_pathology(self, count: int) -> None:
        if self.pathology + count > MAX_PATHOLOGY_WORK:
            raise ValueError(f"pathology work exceeds preflight budget {MAX_PATHOLOGY_WORK}")
        self.pathology += count

    def charge_terminal(self, count: int) -> None:
        if self.terminal + count > MAX_TERMINAL_WORK:
            raise ValueError(f"terminal disposition work exceeds preflight budget {MAX_TERMINAL_WORK}")
        self.terminal += count

    def charge_organ_tissues(self, count: int) -> None:
        if self.organ_tissues + count > MAX_ORGAN_TISSUE_WORK:
            raise ValueError(f"organ/tissue work exceeds preflight budget {MAX_ORGAN_TISSUE_WORK}")
        self.organ_tissues += count


def _contains_surrogate(value: str) -> bool:
    return _strict_json.contains_surrogate(value)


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
    result = _decimal(value, name, nullable=nullable, nonnegative=True)
    if result is not None and result > 1:
        raise ValueError(f"{name} must be between 0 and 1")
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
    return _core.require_integer(value, name, nullable=nullable, positive=positive, max_number=MAX_NATIVE_NUMBER)


def _exact_equals(left: Decimal, right: Decimal) -> bool:
    return _core.to_exact_decimal(left, "left") == _core.to_exact_decimal(right, "right")


def _exact_difference_equals(left: Decimal, right: Decimal, actual: Decimal) -> bool:
    with localcontext() as ctx:
        ctx.prec = max(28, MAX_DECIMAL_DIGITS * 2)
        return (_core.to_exact_decimal(left, "left") - _core.to_exact_decimal(right, "right")) == _core.to_exact_decimal(actual, "actual")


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
    """Parse strict JSON with depth/node/frontier caps during reading."""
    return _strict_json.parse_bounded_json(
        raw,
        label="genomic-instability oncogenic empirical input",
        max_nesting=MAX_JSON_NESTING,
        max_nodes=MAX_JSON_NODES,
        max_key_chars=MAX_JSON_KEY_CHARS,
        max_string_chars=MAX_JSON_STRING_CHARS,
        max_int_digits=MAX_JSON_INTEGER_DIGITS,
        max_decimal_digits=MAX_DECIMAL_DIGITS,
        max_native_number=MAX_NATIVE_NUMBER,
    )


def load_genomic_instability_oncogenic_empirical_input(path: str | Path) -> dict[str, Any]:
    """Load bounded strict regular-file UTF-8 JSON with exact decimals/integers."""
    raw = _strict_json.read_regular_bounded(
        path, MAX_INPUT_BYTES, "genomic-instability oncogenic empirical input"
    )
    document = _bounded_json_loads(raw)
    if not isinstance(document, dict):
        raise ValueError("genomic-instability oncogenic empirical input must be a JSON object")
    return document


def _canonical_number(value: int | float | Decimal) -> str:
    return _strict_json.canonical_number(value)


class _CanonicalSizeWriter(_strict_json.CanonicalSizeWriter):
    """Exact canonical byte counter; avoids materializing the report before cap checks."""

    def __init__(self, limit: int) -> None:
        super().__init__(limit, ensure_ascii=False, indent=None, label="genomic-instability empirical report")


class _CanonicalWriter(_strict_json.CanonicalWriter):
    def __init__(self, limit: int | None) -> None:
        super().__init__(limit, ensure_ascii=False, indent=None, label="genomic-instability empirical report")


def _emit_canonical(value: Any, writer: _CanonicalWriter | _CanonicalSizeWriter) -> None:
    _strict_json.emit_canonical(value, writer, max_nesting=MAX_JSON_NESTING)


def _canonical_json(value: Any) -> bytes:
    return _strict_json.encode_canonical_json(
        value,
        max_bytes=None,
        ensure_ascii=False,
        indent=None,
        max_nesting=MAX_JSON_NESTING,
        trailing_newline=False,
        label="genomic-instability empirical report",
    )


def _norm_component(raw: Any, name: str) -> dict[str, Any]:
    item = _mapping(raw, name)
    _keys(item, required={"component_id", "component_type", "identity", "version", "provenance", "description"}, name=name)
    if item["component_type"] not in COMPONENT_TYPES:
        raise ValueError(f"{name}.component_type is unsupported")
    return {
        "component_id": _text(item["component_id"], f"{name}.component_id"),
        "component_type": item["component_type"],
        "identity": _text(item["identity"], f"{name}.identity", maximum=4000),
        "version": _text(item["version"], f"{name}.version"),
        "provenance": _provenance(item["provenance"], f"{name}.provenance"),
        "description": _text(item["description"], f"{name}.description", maximum=4000),
    }


def _norm_index_exposure(value: Any) -> dict[str, Any]:
    item = _mapping(value, "index_exposure")
    _keys(
        item,
        required={
            "exposure_id", "exposure_version", "product_mode", "editing_modality", "multiplex", "target_loci",
            "component_set", "route", "dose_description", "administration_times", "provenance", "description",
        },
        name="index_exposure",
    )
    if item["product_mode"] not in PRODUCT_MODES:
        raise ValueError("index_exposure.product_mode is unsupported")
    if item["editing_modality"] not in EDITING_MODALITIES:
        raise ValueError("index_exposure.editing_modality is unsupported")
    multiplex = _boolean(item["multiplex"], "index_exposure.multiplex")
    target_loci = _ids(item["target_loci"], "index_exposure.target_loci", maximum=256)
    if multiplex and len(target_loci) < 2:
        raise ValueError("index_exposure multiplex requires at least two distinct target_loci")
    if not multiplex and len(target_loci) != 1:
        raise ValueError("index_exposure non-multiplex scope requires exactly one target_loci entry")
    raw_components = _mapping(item["component_set"], "index_exposure.component_set")
    if not raw_components or len(raw_components) > MAX_COMPONENT_SET:
        raise ValueError(f"index_exposure.component_set must contain 1..{MAX_COMPONENT_SET} components")
    component_set = {}
    for raw_key in sorted(raw_components):
        key = _text(raw_key, "index_exposure.component_set key", maximum=200)
        component_set[key] = _norm_component(raw_components[raw_key], f"index_exposure.component_set.{key}")
    component_types = {component["component_type"] for component in component_set.values()}
    if item["product_mode"] == "ex_vivo_modified_cell_recipient" and "cell_product" not in component_types:
        raise ValueError("ex_vivo_modified_cell_recipient requires a declared cell_product component")
    if item["product_mode"] == "vector_gene_therapy" and "vector" not in component_types:
        raise ValueError("vector_gene_therapy requires a declared vector component")
    if item["product_mode"] == "in_vivo_somatic_editing" and not component_types.intersection({"editor", "vector", "guide_rna"}):
        raise ValueError("in_vivo_somatic_editing requires editor, vector, or guide_rna component")
    administration_times = _times(item["administration_times"], "index_exposure.administration_times")
    if not administration_times:
        raise ValueError("index_exposure.administration_times must be nonempty")
    return {
        "exposure_id": _text(item["exposure_id"], "index_exposure.exposure_id"),
        "exposure_version": _text(item["exposure_version"], "index_exposure.exposure_version"),
        "product_mode": item["product_mode"],
        "editing_modality": item["editing_modality"],
        "multiplex": multiplex,
        "target_loci": target_loci,
        "component_set": component_set,
        "component_keys": sorted(component_set),
        "route": _text(item["route"], "index_exposure.route", maximum=4000),
        "dose_description": _text(item["dose_description"], "index_exposure.dose_description", maximum=4000),
        "administration_times": administration_times,
        "provenance": _provenance(item["provenance"], "index_exposure.provenance"),
        "description": _text(item["description"], "index_exposure.description", maximum=4000),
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
        "design_type", "new_user_or_incident", "exposure_user_status", "time_zero_aligned", "followup_aligned",
        "comparator_definition", "index_definition", "calendar_time_handling", "confounding_control_assessed",
        "confounding_method", "immortal_time_bias_handled", "immortal_time_method", "design_rationale",
        "provenance", "description",
    }
    _keys(item, required=fields, name="observational_design")
    if item["design_type"] not in OBSERVATIONAL_DESIGN_TYPES:
        raise ValueError("observational_design.design_type is unsupported")
    if item["exposure_user_status"] not in EXPOSURE_USER_STATUSES:
        raise ValueError("observational_design.exposure_user_status is unsupported")
    return {
        "design_type": item["design_type"],
        "new_user_or_incident": _boolean(item["new_user_or_incident"], "observational_design.new_user_or_incident"),
        "exposure_user_status": item["exposure_user_status"],
        "time_zero_aligned": _boolean(item["time_zero_aligned"], "observational_design.time_zero_aligned"),
        "followup_aligned": _boolean(item["followup_aligned"], "observational_design.followup_aligned"),
        "comparator_definition": _text(item["comparator_definition"], "observational_design.comparator_definition", maximum=4000),
        "index_definition": _text(item["index_definition"], "observational_design.index_definition", maximum=4000),
        "calendar_time_handling": _text(item["calendar_time_handling"], "observational_design.calendar_time_handling", maximum=4000),
        "confounding_control_assessed": _boolean(
            item["confounding_control_assessed"], "observational_design.confounding_control_assessed"
        ),
        "confounding_method": _text(item["confounding_method"], "observational_design.confounding_method", maximum=4000),
        "immortal_time_bias_handled": _boolean(
            item["immortal_time_bias_handled"], "observational_design.immortal_time_bias_handled"
        ),
        "immortal_time_method": _text(item["immortal_time_method"], "observational_design.immortal_time_method", maximum=4000),
        "design_rationale": _text(item["design_rationale"], "observational_design.design_rationale", maximum=4000),
        "provenance": _provenance(item["provenance"], "observational_design.provenance"),
        "description": _text(item["description"], "observational_design.description", maximum=4000),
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


def _norm_d2_structural_classes(value: Any) -> dict[str, Any]:
    raw = _mapping(value, "research_scope.d2_structural_classes")
    if set(raw) != set(D2_STRUCTURAL_CLASSES):
        raise ValueError("research_scope.d2_structural_classes must declare exactly the typed structural classes")
    result = {}
    for class_name in sorted(D2_STRUCTURAL_CLASSES):
        name = f"research_scope.d2_structural_classes.{class_name}"
        entry = _mapping(raw[class_name], name)
        _keys(entry, required={"required", "trigger", "rationale"}, name=name)
        required = _boolean(entry["required"], f"{name}.required")
        if entry["trigger"] not in STRUCTURAL_TRIGGERS:
            raise ValueError(f"{name}.trigger is unsupported")
        if required and entry["trigger"] not in REQUIRED_STRUCTURAL_TRIGGERS:
            raise ValueError(f"{name} required structural class needs a mechanism/vector/multiplex/tissue trigger")
        if not required and entry["trigger"] != "not_applicable":
            raise ValueError(f"{name} prospective N/A structural class requires trigger=not_applicable")
        result[class_name] = {
            "required": required,
            "trigger": entry["trigger"],
            "rationale": _text(entry["rationale"], f"{name}.rationale", maximum=4000),
        }
    return result


def _norm_variant_nomination_scope(value: Any) -> dict[str, Any]:
    raw = _mapping(value, "research_scope.variant_nomination_scope")
    fields = {
        "human_variant_aware", "reference_build", "reference_accession", "coordinate_scope",
        "nomination_database_version", "nominated_loci", "confirmation_scope", "rationale",
    }
    _keys(raw, required=fields, name="research_scope.variant_nomination_scope")
    if raw["confirmation_scope"] not in CONFIRMATION_SCOPES:
        raise ValueError("research_scope.variant_nomination_scope.confirmation_scope is unsupported")
    database_version = _nullable_text(
        raw["nomination_database_version"], "research_scope.variant_nomination_scope.nomination_database_version"
    )
    human_variant_aware = _boolean(
        raw["human_variant_aware"], "research_scope.variant_nomination_scope.human_variant_aware"
    )
    if human_variant_aware and database_version is None:
        raise ValueError("human_variant_aware nomination requires nomination_database_version")
    return {
        "human_variant_aware": human_variant_aware,
        "reference_build": _text(raw["reference_build"], "research_scope.variant_nomination_scope.reference_build"),
        "reference_accession": _text(
            raw["reference_accession"], "research_scope.variant_nomination_scope.reference_accession"
        ),
        "coordinate_scope": _text(
            raw["coordinate_scope"], "research_scope.variant_nomination_scope.coordinate_scope", maximum=4000
        ),
        "nomination_database_version": database_version,
        "nominated_loci": _ids(
            raw["nominated_loci"], "research_scope.variant_nomination_scope.nominated_loci", maximum=MAX_NOMINATED_LOCI
        ),
        "confirmation_scope": raw["confirmation_scope"],
        "rationale": _text(raw["rationale"], "research_scope.variant_nomination_scope.rationale", maximum=4000),
    }


def _norm_pathology_scope(value: Any) -> dict[str, Any]:
    raw = _mapping(value, "research_scope.pathology_scope")
    required_fields = {"taxonomy_system", "taxonomy_version", "organ_tissue_ids", "coverage_rationale"}
    allowed_fields = required_fields | {"organ_tissue_exclusions"}
    missing = sorted(required_fields - raw.keys())
    unknown = sorted(raw.keys() - allowed_fields)
    if missing:
        raise ValueError(f"research_scope.pathology_scope is missing required field(s): {', '.join(missing)}")
    if unknown:
        raise ValueError(_truncate_utf8_bytes(f"research_scope.pathology_scope has unknown field(s): {_bounded_key_names(unknown)}"))
    if raw["taxonomy_system"] not in PATHOLOGY_TAXONOMY_SYSTEMS:
        raise ValueError("research_scope.pathology_scope.taxonomy_system is unsupported")
    organ_ids = _ids(
        raw["organ_tissue_ids"], "research_scope.pathology_scope.organ_tissue_ids", maximum=MAX_ORGAN_TISSUE_IDS
    )
    raw_exclusions = raw.get("organ_tissue_exclusions", {})
    exclusions_raw = _mapping(raw_exclusions, "research_scope.pathology_scope.organ_tissue_exclusions")
    if len(exclusions_raw) > MAX_ORGAN_TISSUE_IDS:
        raise ValueError(f"research_scope.pathology_scope.organ_tissue_exclusions exceeds {MAX_ORGAN_TISSUE_IDS} entries")
    exclusions = {}
    for raw_organ in sorted(exclusions_raw):
        organ = _text(raw_organ, "research_scope.pathology_scope.organ_tissue_exclusions key")
        if organ not in organ_ids:
            raise ValueError(f"research_scope.pathology_scope.organ_tissue_exclusions references undeclared organ {organ}")
        exclusions[organ] = _text(
            exclusions_raw[raw_organ], f"research_scope.pathology_scope.organ_tissue_exclusions.{organ}", maximum=4000
        )
    return {
        "taxonomy_system": raw["taxonomy_system"],
        "taxonomy_version": _text(raw["taxonomy_version"], "research_scope.pathology_scope.taxonomy_version"),
        "organ_tissue_ids": organ_ids,
        "organ_tissue_exclusions": exclusions,
        "coverage_rationale": _text(
            raw["coverage_rationale"], "research_scope.pathology_scope.coverage_rationale", maximum=4000
        ),
    }


def _norm_research_scope(value: Any) -> dict[str, Any]:
    item = _mapping(value, "research_scope")
    fields = {
        "description", "rationale", "domain_applicability", "control_scope", "d2_structural_classes",
        "variant_nomination_scope", "pathology_scope",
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
        "d2_structural_classes": _norm_d2_structural_classes(item["d2_structural_classes"]),
        "variant_nomination_scope": _norm_variant_nomination_scope(item["variant_nomination_scope"]),
        "pathology_scope": _norm_pathology_scope(item["pathology_scope"]),
    }


def _norm_late_risk_set(value: Any, name: str) -> dict[str, Any]:
    item = _mapping(value, name)
    fields = {"arm_id", "allocated_unit_ids", *LATE_RISK_BUCKETS, "per_organ_covered_unit_ids"}
    _keys(item, required=fields, name=name)
    raw_organs = _mapping(item["per_organ_covered_unit_ids"], f"{name}.per_organ_covered_unit_ids")
    if len(raw_organs) > MAX_ORGAN_TISSUE_IDS:
        raise ValueError(f"{name}.per_organ_covered_unit_ids exceeds {MAX_ORGAN_TISSUE_IDS} entries")
    per_organ = {}
    for raw_organ in sorted(raw_organs):
        organ = _text(raw_organ, f"{name}.per_organ_covered_unit_ids key")
        per_organ[organ] = _ids(
            raw_organs[raw_organ], f"{name}.per_organ_covered_unit_ids.{organ}", maximum=MAX_UNITS
        )
    result = {
        "arm_id": _text(item["arm_id"], f"{name}.arm_id"),
        "allocated_unit_ids": _ids(item["allocated_unit_ids"], f"{name}.allocated_unit_ids", maximum=MAX_UNITS),
        "per_organ_covered_unit_ids": per_organ,
    }
    for bucket in LATE_RISK_BUCKETS:
        result[bucket] = _ids(item[bucket], f"{name}.{bucket}", maximum=MAX_UNITS)
    return result


def _norm_cessation_design(value: Any) -> dict[str, Any] | None:
    if value is None:
        return None
    item = _mapping(value, "cessation_design")
    fields = {
        "cessation_event_id", "administration_cessation_status", "administration_cessation_time",
        "activity_clearance", "vector_persistence", "edit_persistence", "lesion_clone_persistence",
        "late_surveillance", "provenance", "description",
    }
    _keys(item, required=fields, name="cessation_design")
    if item["administration_cessation_status"] not in CESSATION_STATUSES:
        raise ValueError("cessation_design.administration_cessation_status is unsupported")

    activity_raw = _mapping(item["activity_clearance"], "cessation_design.activity_clearance")
    _keys(
        activity_raw,
        required={
            "editor_state", "editor_clearance_time", "vector_state", "vector_clearance_time", "method", "rationale",
        },
        name="cessation_design.activity_clearance",
    )
    for key in ("editor", "vector"):
        if activity_raw[f"{key}_state"] not in ACTIVITY_STATES:
            raise ValueError(f"cessation_design.activity_clearance.{key}_state is unsupported")
    activity = {
        "editor_state": activity_raw["editor_state"],
        "editor_clearance_time": _decimal(
            activity_raw["editor_clearance_time"], "cessation_design.activity_clearance.editor_clearance_time",
            nullable=True, nonnegative=True,
        ),
        "vector_state": activity_raw["vector_state"],
        "vector_clearance_time": _decimal(
            activity_raw["vector_clearance_time"], "cessation_design.activity_clearance.vector_clearance_time",
            nullable=True, nonnegative=True,
        ),
        "method": _text(activity_raw["method"], "cessation_design.activity_clearance.method", maximum=4000),
        "rationale": _text(activity_raw["rationale"], "cessation_design.activity_clearance.rationale", maximum=4000),
    }

    def persistence_state(raw: Any, name: str, *, lesion_clone: bool = False) -> dict[str, Any]:
        entry = _mapping(raw, name)
        required = {"measured", "persistent_unit_ids", "method", "rationale"}
        required.update({"clone_state", "lesion_state"} if lesion_clone else {"state"})
        _keys(entry, required=required, name=name)
        states = ("clone_state", "lesion_state") if lesion_clone else ("state",)
        result = {
            "measured": _boolean(entry["measured"], f"{name}.measured"),
            "persistent_unit_ids": _ids(entry["persistent_unit_ids"], f"{name}.persistent_unit_ids", maximum=MAX_UNITS),
            "method": _text(entry["method"], f"{name}.method", maximum=4000),
            "rationale": _text(entry["rationale"], f"{name}.rationale", maximum=4000),
        }
        for field in states:
            if entry[field] not in D6_PERSISTENCE_STATES:
                raise ValueError(f"{name}.{field} is unsupported")
            result[field] = entry[field]
        return result

    late_raw = _mapping(item["late_surveillance"], "cessation_design.late_surveillance")
    _keys(
        late_raw,
        required={
            "risk_based_late_horizon", "late_horizon_rationale", "late_period_start_time", "final_ascertainment_time",
            "post_cessation_ascertainment_times", "continuous_registry_or_vital_coverage", "continuous_coverage_start",
            "continuous_coverage_end", "continuous_coverage_source", "late_risk_sets",
        },
        name="cessation_design.late_surveillance",
    )
    raw_risk_sets = _sequence(late_raw["late_risk_sets"], "cessation_design.late_surveillance.late_risk_sets")
    if len(raw_risk_sets) > MAX_LATE_RISK_SETS:
        raise ValueError(f"cessation_design.late_surveillance.late_risk_sets exceeds {MAX_LATE_RISK_SETS} entries")
    risk_sets = [
        _norm_late_risk_set(entry, f"cessation_design.late_surveillance.late_risk_sets[{index}]")
        for index, entry in enumerate(raw_risk_sets)
    ]
    risk_sets.sort(key=lambda entry: entry["arm_id"])
    if len({entry["arm_id"] for entry in risk_sets}) != len(risk_sets):
        raise ValueError("cessation_design.late_surveillance.late_risk_sets contains duplicate arm_id values")
    late = {
        "risk_based_late_horizon": _decimal(
            late_raw["risk_based_late_horizon"], "cessation_design.late_surveillance.risk_based_late_horizon", positive=True
        ),
        "late_horizon_rationale": _text(
            late_raw["late_horizon_rationale"], "cessation_design.late_surveillance.late_horizon_rationale", maximum=4000
        ),
        "late_period_start_time": _decimal(
            late_raw["late_period_start_time"], "cessation_design.late_surveillance.late_period_start_time",
            nullable=True, nonnegative=True,
        ),
        "final_ascertainment_time": _decimal(
            late_raw["final_ascertainment_time"], "cessation_design.late_surveillance.final_ascertainment_time",
            nullable=True, nonnegative=True,
        ),
        "post_cessation_ascertainment_times": _times(
            late_raw["post_cessation_ascertainment_times"],
            "cessation_design.late_surveillance.post_cessation_ascertainment_times",
        ),
        "continuous_registry_or_vital_coverage": _boolean(
            late_raw["continuous_registry_or_vital_coverage"],
            "cessation_design.late_surveillance.continuous_registry_or_vital_coverage",
        ),
        "continuous_coverage_start": _decimal(
            late_raw["continuous_coverage_start"], "cessation_design.late_surveillance.continuous_coverage_start",
            nullable=True, nonnegative=True,
        ),
        "continuous_coverage_end": _decimal(
            late_raw["continuous_coverage_end"], "cessation_design.late_surveillance.continuous_coverage_end",
            nullable=True, nonnegative=True,
        ),
        "continuous_coverage_source": _nullable_text(
            late_raw["continuous_coverage_source"], "cessation_design.late_surveillance.continuous_coverage_source"
        ),
        "late_risk_sets": risk_sets,
    }
    return {
        "cessation_event_id": _text(item["cessation_event_id"], "cessation_design.cessation_event_id"),
        "administration_cessation_status": item["administration_cessation_status"],
        "administration_cessation_time": _decimal(
            item["administration_cessation_time"], "cessation_design.administration_cessation_time",
            nullable=True, nonnegative=True,
        ),
        "activity_clearance": activity,
        "vector_persistence": persistence_state(item["vector_persistence"], "cessation_design.vector_persistence"),
        "edit_persistence": persistence_state(item["edit_persistence"], "cessation_design.edit_persistence"),
        "lesion_clone_persistence": persistence_state(
            item["lesion_clone_persistence"], "cessation_design.lesion_clone_persistence", lesion_clone=True
        ),
        "late_surveillance": late,
        "provenance": _provenance(item["provenance"], "cessation_design.provenance"),
        "description": _text(item["description"], "cessation_design.description", maximum=4000),
    }


def _norm_strata(value: Any) -> list[dict[str, Any]]:
    records = []
    fields = {
        "stratum_id", "cohort_id", "species_id", "model_id", "branch_id", "tissue_or_organ_id", "sex",
        "age_or_stage", "comorbidity", "setting", "provenance", "description",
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
            "tissue_or_organ_id": _text(item["tissue_or_organ_id"], f"{name}.tissue_or_organ_id"),
            "sex": _text(item["sex"], f"{name}.sex"),
            "age_or_stage": _text(item["age_or_stage"], f"{name}.age_or_stage"),
            "comorbidity": _text(item["comorbidity"], f"{name}.comorbidity"),
            "setting": _text(item["setting"], f"{name}.setting"),
            "provenance": _provenance(item["provenance"], f"{name}.provenance"),
            "description": _text(item["description"], f"{name}.description", maximum=4000),
        })
    records.sort(key=lambda entry: entry["stratum_id"])
    return records


def _norm_arms(value: Any) -> list[dict[str, Any]]:
    records = []
    fields = {
        "arm_id", "stratum_id", "cohort_id", "exposure_group", "control_kind", "component_keys",
        "allocation_basis", "randomization_declared", "allocation_blinding_declared", "rationale",
        "enrolled_unit_ids", "allocated_unit_ids", "dosed_unit_ids", "examined_unit_ids", "necropsied_unit_ids",
        "exclusions", "analyzed_unit_ids", "unknown_analysis_unit_ids", "provenance", "description",
    }
    for index, item in enumerate(_registry(value, "arms", "arm_id", MAX_ARMS)):
        name = f"arms[{index}]"
        _keys(item, required=fields, name=name)
        if item["exposure_group"] not in ("index_exposure", "control"):
            raise ValueError(f"{name}.exposure_group must be index_exposure or control")
        control_kind = item["control_kind"]
        if control_kind is not None and control_kind not in CONTROL_KINDS:
            raise ValueError(f"{name}.control_kind is unsupported")
        if item["allocation_basis"] not in ALLOCATION_BASES:
            raise ValueError(f"{name}.allocation_basis is unsupported")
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
        records.append({
            "arm_id": item["arm_id"],
            "stratum_id": _text(item["stratum_id"], f"{name}.stratum_id"),
            "cohort_id": _text(item["cohort_id"], f"{name}.cohort_id"),
            "exposure_group": item["exposure_group"],
            "control_kind": control_kind,
            "component_keys": _ids(item["component_keys"], f"{name}.component_keys", maximum=MAX_COMPONENT_SET),
            "allocation_basis": item["allocation_basis"],
            "randomization_declared": _boolean(item["randomization_declared"], f"{name}.randomization_declared"),
            "allocation_blinding_declared": _boolean(item["allocation_blinding_declared"], f"{name}.allocation_blinding_declared"),
            "rationale": _text(item["rationale"], f"{name}.rationale", maximum=4000),
            "enrolled_unit_ids": _ids(item["enrolled_unit_ids"], f"{name}.enrolled_unit_ids", maximum=MAX_UNITS),
            "allocated_unit_ids": _ids(item["allocated_unit_ids"], f"{name}.allocated_unit_ids", maximum=MAX_UNITS),
            "dosed_unit_ids": _ids(item["dosed_unit_ids"], f"{name}.dosed_unit_ids", maximum=MAX_UNITS),
            "examined_unit_ids": _ids(item["examined_unit_ids"], f"{name}.examined_unit_ids", maximum=MAX_UNITS),
            "necropsied_unit_ids": _ids(item["necropsied_unit_ids"], f"{name}.necropsied_unit_ids", maximum=MAX_UNITS),
            "exclusions": sorted(exclusions, key=lambda entry: entry["unit_id"]),
            "analyzed_unit_ids": _ids(item["analyzed_unit_ids"], f"{name}.analyzed_unit_ids", maximum=MAX_UNITS),
            "unknown_analysis_unit_ids": _ids(
                item["unknown_analysis_unit_ids"], f"{name}.unknown_analysis_unit_ids", maximum=MAX_UNITS
            ),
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
        "matrix", "assay_scope", "cellular_resolution", "genome_wide_coverage", "callable_scope",
        "callable_quantity", "depth", "lod", "loq", "sensitivity_declared", "qualified", "blinded",
        "review_mode", "review_protocol_prespecified", "taxonomy_system", "taxonomy_version", "mechanism",
        "method_class", "measurement_target", "tissue_or_cell_type", "baseline_or_post", "genome_build",
        "reference_accession", "coordinate_scope", "covered_organ_tissue_ids", "amplicon_length_bp",
        "unit", "quantitative", "qc_profile", "provenance", "direct_empirical", "direct_measurement",
        "description",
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
        if item["assay_scope"] not in ASSAY_SCOPES:
            raise ValueError(f"{name}.assay_scope is unsupported")
        if item["cellular_resolution"] not in CELLULAR_RESOLUTIONS:
            raise ValueError(f"{name}.cellular_resolution is unsupported")
        if item["method_class"] not in METHOD_CLASSES:
            raise ValueError(f"{name}.method_class is unsupported")
        if item["measurement_target"] not in MEASUREMENT_TARGETS:
            raise ValueError(f"{name}.measurement_target is unsupported")
        if item["review_mode"] not in REVIEW_MODES:
            raise ValueError(f"{name}.review_mode is unsupported")
        if item["taxonomy_system"] not in TAXONOMY_SYSTEMS:
            raise ValueError(f"{name}.taxonomy_system is unsupported")
        if item["baseline_or_post"] not in BASELINE_OR_POST:
            raise ValueError(f"{name}.baseline_or_post is unsupported")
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
            "assay_scope": item["assay_scope"],
            "cellular_resolution": item["cellular_resolution"],
            "genome_wide_coverage": _boolean(item["genome_wide_coverage"], f"{name}.genome_wide_coverage"),
            "callable_scope": _nullable_text(item["callable_scope"], f"{name}.callable_scope", maximum=4000),
            "callable_quantity": _decimal(
                item["callable_quantity"], f"{name}.callable_quantity", nullable=True, positive=True
            ),
            "depth": _decimal(item["depth"], f"{name}.depth", nullable=True, positive=True),
            "lod": lod,
            "loq": loq,
            "sensitivity_declared": _boolean(item["sensitivity_declared"], f"{name}.sensitivity_declared"),
            "qualified": _boolean(item["qualified"], f"{name}.qualified"),
            "blinded": _boolean(item["blinded"], f"{name}.blinded"),
            "review_mode": item["review_mode"],
            "review_protocol_prespecified": _boolean(
                item["review_protocol_prespecified"], f"{name}.review_protocol_prespecified"
            ),
            "taxonomy_system": item["taxonomy_system"],
            "taxonomy_version": _nullable_text(item["taxonomy_version"], f"{name}.taxonomy_version"),
            "mechanism": _nullable_text(item["mechanism"], f"{name}.mechanism", maximum=4000),
            "method_class": item["method_class"],
            "measurement_target": item["measurement_target"],
            "tissue_or_cell_type": _nullable_text(item["tissue_or_cell_type"], f"{name}.tissue_or_cell_type"),
            "baseline_or_post": item["baseline_or_post"],
            "genome_build": _nullable_text(item["genome_build"], f"{name}.genome_build"),
            "reference_accession": _nullable_text(item["reference_accession"], f"{name}.reference_accession"),
            "coordinate_scope": _nullable_text(item["coordinate_scope"], f"{name}.coordinate_scope", maximum=4000),
            "covered_organ_tissue_ids": _ids(
                item["covered_organ_tissue_ids"], f"{name}.covered_organ_tissue_ids", maximum=MAX_ORGAN_TISSUE_IDS
            ),
            "amplicon_length_bp": _integer(
                item["amplicon_length_bp"], f"{name}.amplicon_length_bp", nullable=True, positive=True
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


_OBSERVATION_FIELDS = {
    "observation_id", "domain", "role", "requirement_id", "assay_id", "arm_id", "stratum_id", "cohort_id",
    "unit_id", "time_origin_id", "scheduled_time", "actual_time", "phase", "status", "status_reason",
    "detection_status", "native_value", "native_text", "native_unit", "lod", "loq",
    "technical_artifact_kind", "technical_artifact_count",
    "measurement_kind", "baseline_prevalence_status", "persistence_state", "persistence_evidence_basis",
    "baseline_time_before_exposure", "disease_temporality",
    "structural_event_class", "structural_measurement_basis", "event_id", "sequence_size_bp",
    "breakpoint_resolved", "genome_build", "reference_accession", "coordinate_scope",
    "lesion_class", "lesion_origin", "measurement_basis", "germline_excluded", "baseline_origin_status",
    "nomination_level", "confirmation_status", "confirmed_loci", "single_cell_wga_dropout",
    "single_cell_coverage_uniformity", "bulk_limitation",
    "clone_id", "clone_identity_basis", "clone_edited_state", "clone_role", "selection_scope",
    "selection_evidence", "vaf", "ccf", "purity", "allele_specific_cn_ploidy", "mutant_allele_multiplicity",
    "tissue_region_id", "edited_population_fraction", "unmodified_population_fraction",
    "pathology_confirmation_status", "lesion_behaviour", "lesion_relation", "organism_incidence_status",
    "organ_tissue_id", "organ_examined", "lesion_multiplicity", "latency_time", "metastasis_present",
    "cause_attribution", "ascertainment_source", "terminal_disposition_confirmed",
    "terminal_disposition_observed", "cessation_status_observed", "editor_activity_state",
    "vector_activity_state", "clone_persistence_state", "lesion_persistence_state",
    "late_event_type", "index_linkage_status", "index_linkage_id", "late_unit_risk_status",
    "provenance", "direct_empirical", "direct_measurement", "description",
}
_OBSERVATION_ENUMS = {
    "measurement_kind": D1_MEASUREMENT_KINDS | {"not_applicable"},
    "baseline_prevalence_status": BASELINE_PREVALENCE_STATUSES,
    "persistence_state": PERSISTENCE_STATES,
    "persistence_evidence_basis": PERSISTENCE_EVIDENCE_BASES,
    "disease_temporality": DISEASE_TEMPORALITIES,
    "structural_event_class": frozenset(D2_STRUCTURAL_CLASSES) | {"not_applicable"},
    "structural_measurement_basis": frozenset({"fixed_structural_lesion", "damage_marker", "inferred", "not_applicable"}),
    "lesion_class": D3_LESION_CLASSES | {"not_applicable"},
    "lesion_origin": D3_LESION_ORIGINS,
    "measurement_basis": D3_MEASUREMENT_BASES,
    "baseline_origin_status": BASELINE_ORIGIN_STATUSES,
    "nomination_level": NOMINATION_LEVELS,
    "confirmation_status": CONFIRMATION_STATUSES,
    "clone_identity_basis": D4_CLONE_IDENTITY_BASES,
    "clone_edited_state": D4_EDITED_STATES,
    "clone_role": D4_CLONE_ROLES,
    "selection_scope": D4_SELECTION_SCOPES,
    "pathology_confirmation_status": PATHOLOGY_CONFIRMATION_STATUSES,
    "lesion_behaviour": LESION_BEHAVIOURS,
    "lesion_relation": LESION_RELATIONS,
    "organism_incidence_status": ORGANISM_INCIDENCE_STATUSES,
    "ascertainment_source": ASCERTAINMENT_SOURCES,
    "terminal_disposition_observed": TERMINAL_DISPOSITIONS | {"not_applicable"},
    "cessation_status_observed": CESSATION_STATUSES,
    "editor_activity_state": ACTIVITY_STATES,
    "vector_activity_state": ACTIVITY_STATES,
    "clone_persistence_state": D6_PERSISTENCE_STATES,
    "lesion_persistence_state": D6_PERSISTENCE_STATES,
    "late_event_type": LATE_EVENT_TYPES,
    "index_linkage_status": INDEX_LINKAGE_STATUSES,
    "late_unit_risk_status": LATE_UNIT_RISK_STATUSES,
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
            "measurement_kind": item["measurement_kind"],
            "baseline_prevalence_status": item["baseline_prevalence_status"],
            "persistence_state": item["persistence_state"],
            "persistence_evidence_basis": item["persistence_evidence_basis"],
            "baseline_time_before_exposure": _nullable_boolean(
                item["baseline_time_before_exposure"], f"{name}.baseline_time_before_exposure"
            ),
            "disease_temporality": item["disease_temporality"],
            "structural_event_class": item["structural_event_class"],
            "structural_measurement_basis": item["structural_measurement_basis"],
            "event_id": _nullable_text(item["event_id"], f"{name}.event_id"),
            "sequence_size_bp": _integer(item["sequence_size_bp"], f"{name}.sequence_size_bp", nullable=True),
            "breakpoint_resolved": _nullable_boolean(item["breakpoint_resolved"], f"{name}.breakpoint_resolved"),
            "genome_build": _nullable_text(item["genome_build"], f"{name}.genome_build"),
            "reference_accession": _nullable_text(item["reference_accession"], f"{name}.reference_accession"),
            "coordinate_scope": _nullable_text(item["coordinate_scope"], f"{name}.coordinate_scope", maximum=4000),
            "lesion_class": item["lesion_class"],
            "lesion_origin": item["lesion_origin"],
            "measurement_basis": item["measurement_basis"],
            "germline_excluded": _boolean(item["germline_excluded"], f"{name}.germline_excluded"),
            "baseline_origin_status": item["baseline_origin_status"],
            "nomination_level": item["nomination_level"],
            "confirmation_status": item["confirmation_status"],
            "confirmed_loci": _ids(item["confirmed_loci"], f"{name}.confirmed_loci", maximum=MAX_NOMINATED_LOCI),
            "single_cell_wga_dropout": _ratio(item["single_cell_wga_dropout"], f"{name}.single_cell_wga_dropout", nullable=True),
            "single_cell_coverage_uniformity": _decimal(
                item["single_cell_coverage_uniformity"], f"{name}.single_cell_coverage_uniformity",
                nullable=True, nonnegative=True,
            ),
            "bulk_limitation": _nullable_text(item["bulk_limitation"], f"{name}.bulk_limitation", maximum=4000),
            "clone_id": _nullable_text(item["clone_id"], f"{name}.clone_id"),
            "clone_identity_basis": item["clone_identity_basis"],
            "clone_edited_state": item["clone_edited_state"],
            "clone_role": item["clone_role"],
            "selection_scope": item["selection_scope"],
            "selection_evidence": _nullable_text(item["selection_evidence"], f"{name}.selection_evidence", maximum=4000),
            "vaf": _ratio(item["vaf"], f"{name}.vaf", nullable=True),
            "ccf": _ratio(item["ccf"], f"{name}.ccf", nullable=True),
            "purity": _ratio(item["purity"], f"{name}.purity", nullable=True),
            "allele_specific_cn_ploidy": _nullable_text(
                item["allele_specific_cn_ploidy"], f"{name}.allele_specific_cn_ploidy", maximum=4000
            ),
            "mutant_allele_multiplicity": _integer(
                item["mutant_allele_multiplicity"], f"{name}.mutant_allele_multiplicity", nullable=True, positive=True
            ),
            "tissue_region_id": _nullable_text(item["tissue_region_id"], f"{name}.tissue_region_id"),
            "edited_population_fraction": _ratio(
                item["edited_population_fraction"], f"{name}.edited_population_fraction", nullable=True
            ),
            "unmodified_population_fraction": _ratio(
                item["unmodified_population_fraction"], f"{name}.unmodified_population_fraction", nullable=True
            ),
            "pathology_confirmation_status": item["pathology_confirmation_status"],
            "lesion_behaviour": item["lesion_behaviour"],
            "lesion_relation": item["lesion_relation"],
            "organism_incidence_status": item["organism_incidence_status"],
            "organ_tissue_id": _nullable_text(item["organ_tissue_id"], f"{name}.organ_tissue_id"),
            "organ_examined": _nullable_boolean(item["organ_examined"], f"{name}.organ_examined"),
            "lesion_multiplicity": _integer(item["lesion_multiplicity"], f"{name}.lesion_multiplicity", nullable=True),
            "latency_time": _decimal(item["latency_time"], f"{name}.latency_time", nullable=True, nonnegative=True),
            "metastasis_present": _nullable_boolean(item["metastasis_present"], f"{name}.metastasis_present"),
            "cause_attribution": _nullable_text(item["cause_attribution"], f"{name}.cause_attribution", maximum=4000),
            "ascertainment_source": item["ascertainment_source"],
            "terminal_disposition_confirmed": _nullable_boolean(
                item["terminal_disposition_confirmed"], f"{name}.terminal_disposition_confirmed"
            ),
            "terminal_disposition_observed": item["terminal_disposition_observed"],
            "cessation_status_observed": item["cessation_status_observed"],
            "editor_activity_state": item["editor_activity_state"],
            "vector_activity_state": item["vector_activity_state"],
            "clone_persistence_state": item["clone_persistence_state"],
            "lesion_persistence_state": item["lesion_persistence_state"],
            "late_event_type": item["late_event_type"],
            "index_linkage_status": item["index_linkage_status"],
            "index_linkage_id": _nullable_text(item["index_linkage_id"], f"{name}.index_linkage_id"),
            "late_unit_risk_status": item["late_unit_risk_status"],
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
        if item["status"] not in ("not_assessed", "insufficient", "sufficient_for_research_evidence"):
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


def _index_records(records: Sequence[Mapping[str, Any]], id_field: str) -> dict[str, Mapping[str, Any]]:
    return {record[id_field]: record for record in records}


def _validate_global_ids(registries: Mapping[str, Any]) -> None:
    id_fields = {
        "strata": "stratum_id", "arms": "arm_id", "assignment_components": "component_id",
        "units": "unit_id", "requirements": "requirement_id", "assays": "assay_id",
        "qc_records": "qc_id", "observations": "observation_id", "inventory_records": "inventory_id",
    }
    seen: dict[str, str] = {}
    for registry, id_field in id_fields.items():
        for item in registries[registry]:
            identifier = item[id_field]
            if identifier in seen:
                raise ValueError(f"globally duplicate record ID {identifier} across {seen[identifier]} and {registry}")
            seen[identifier] = registry
    exposure_id = registries["index_exposure"]["exposure_id"]
    if exposure_id in seen:
        raise ValueError(f"globally duplicate record ID {exposure_id} across index_exposure and {seen[exposure_id]}")
    seen[exposure_id] = "index_exposure"
    for key, component in registries["index_exposure"]["component_set"].items():
        identifier = component["component_id"]
        if identifier in seen:
            raise ValueError(f"globally duplicate record ID {identifier} across index_exposure.component_set.{key} and {seen[identifier]}")
        seen[identifier] = f"index_exposure.component_set.{key}"


def _validate_design_identity(document: Mapping[str, Any], registries: Mapping[str, Any], budget: _WorkBudget) -> None:
    validation_work = 3 * sum(
        len(registries[name]) for name in (
            "strata", "arms", "assignment_components", "units", "requirements", "assays",
            "qc_records", "observations", "inventory_records",
        )
    )
    budget.charge_index(validation_work)
    units = _index_records(registries["units"], "unit_id")
    arms_by_id = _index_records(registries["arms"], "arm_id")
    assays_by_id = _index_records(registries["assays"], "assay_id")
    requirements_by_id = _index_records(registries["requirements"], "requirement_id")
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
    observational = registries["observational_design"]
    if design_class == "human_observational":
        if observational is None:
            raise ValueError("human observational design requires an explicit observational_design declaration")
    elif observational is not None:
        raise ValueError("observational_design belongs only to human_observational scope")
    strata = _index_records(registries["strata"], "stratum_id")
    for stratum in registries["strata"]:
        if (
            stratum["species_id"] != document["species_id"]
            or stratum["model_id"] != document["model_id"]
            or stratum["branch_id"] != document["branch_id"]
            or stratum["tissue_or_organ_id"] != document["tissue_or_organ_id"]
        ):
            raise ValueError(
                f"stratum {stratum['stratum_id']} crosses species/model/branch/tissue-or-organ identity; no cross-context transfer is allowed"
            )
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
        if model_class == "human":
            if unit["necropsied"] is True:
                raise ValueError(f"human {design_class} unit {unit['unit_id']} cannot fabricate necropsy")
            if unit["terminal_disposition"] not in HUMAN_TERMINAL_DISPOSITIONS:
                raise ValueError(f"human {design_class} unit {unit['unit_id']} cannot fabricate animal terminal disposition {unit['terminal_disposition']}")
    component_keys = registries["index_exposure"]["component_keys"]
    for arm in registries["arms"]:
        if arm["stratum_id"] not in strata:
            raise ValueError(f"arm {arm['arm_id']} has an orphan stratum")
        stratum = strata[arm["stratum_id"]]
        if arm["cohort_id"] != stratum["cohort_id"]:
            raise ValueError(f"arm {arm['arm_id']} cohort does not match its stratum")
        if arm["exposure_group"] == "index_exposure":
            if arm["component_keys"] != component_keys:
                raise ValueError(f"arm {arm['arm_id']} index_exposure component_keys must equal the declared index_exposure component set")
            if arm["control_kind"] is not None:
                raise ValueError(f"arm {arm['arm_id']} index_exposure arm cannot carry a control_kind")
        else:
            if arm["component_keys"]:
                raise ValueError(f"control arm {arm['arm_id']} cannot carry index_exposure component_keys")
            if arm["control_kind"] is None:
                raise ValueError(f"control arm {arm['arm_id']} requires a control_kind")
            if model_class == "human" and arm["control_kind"] not in HUMAN_CONTROL_KINDS:
                raise ValueError(f"human {design_class} arm {arm['arm_id']} cannot fabricate animal control kind {arm['control_kind']}")
            if design_class == "human_observational" and arm["control_kind"] not in OBSERVATIONAL_CONTROL_KINDS:
                raise ValueError(f"human observational arm {arm['arm_id']} cannot invent procedural control kind {arm['control_kind']}")
        if design_class == "human_observational":
            if arm["allocation_basis"] != "observed_exposure":
                raise ValueError(f"human observational arm {arm['arm_id']} must use observed_exposure; assigned treatment cannot be relabeled observational")
            if arm["randomization_declared"]:
                raise ValueError(f"human observational arm {arm['arm_id']} cannot invent randomization")
        elif design_class in ("animal_in_vivo", "human_interventional"):
            if arm["allocation_basis"] != "researcher_assigned":
                raise ValueError(f"native experimental arm {arm['arm_id']} must use researcher_assigned allocation")
        for unit_id in sorted(
            set(arm["enrolled_unit_ids"]) | set(arm["allocated_unit_ids"]) | set(arm["dosed_unit_ids"])
            | set(arm["examined_unit_ids"]) | set(arm["necropsied_unit_ids"]) | set(arm["analyzed_unit_ids"])
            | set(arm["unknown_analysis_unit_ids"]) | {item["unit_id"] for item in arm["exclusions"]}
        ):
            unit = units.get(unit_id)
            if unit is None:
                raise ValueError(f"arm {arm['arm_id']} references orphan unit {unit_id}")
            if unit["stratum_id"] != arm["stratum_id"]:
                raise ValueError(f"arm {arm['arm_id']} unit {unit_id} crosses stratum scope")
        for unit_id in arm["necropsied_unit_ids"]:
            if model_class == "human":
                raise ValueError(f"human {design_class} arm {arm['arm_id']} cannot fabricate necropsy")
    allocated_arms: dict[str, list[str]] = {}
    for arm in registries["arms"]:
        for unit_id in arm["allocated_unit_ids"]:
            allocated_arms.setdefault(unit_id, []).append(arm["arm_id"])
    for unit_id, arm_ids in allocated_arms.items():
        if len(arm_ids) > 1:
            raise ValueError(
                f"unit {_strict_json.bounded_repr(unit_id)} is allocated to multiple arms "
                f"{_compact_diagnostic_collection(arm_ids)}"
            )
    components = _index_records(registries["assignment_components"], "component_id")
    for unit in registries["units"]:
        if not unit["assignment_component_ids"]:
            raise ValueError(f"unit {unit['unit_id']} requires at least one assignment/cluster component")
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
        if observation["role"] != requirement["role"]:
            raise ValueError(f"observation {observation['observation_id']} role does not match its requirement role")
        if observation["arm_id"] != requirement["arm_id"] or observation["stratum_id"] != requirement["stratum_id"] or observation["cohort_id"] != requirement["cohort_id"]:
            raise ValueError(f"observation {observation['observation_id']} crosses arm/stratum/cohort scope")
        if unit["stratum_id"] != observation["stratum_id"] or unit["cohort_id"] != observation["cohort_id"]:
            raise ValueError(f"observation {observation['observation_id']} unit crosses stratum/cohort scope")
        if observation["time_origin_id"] != document["time_origin_id"]:
            raise ValueError(f"observation {observation['observation_id']} time_origin_id does not match the report time origin")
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


def _required_roles_for_domain(document: Mapping[str, Any], domain: str) -> list[str]:
    if domain == D2:
        scope = document["research_scope"]["d2_structural_classes"]
        fixed = [class_name for class_name in D2_STRUCTURAL_CLASSES if scope[class_name]["required"]]
        return sorted(fixed + [D2_DAMAGE_MARKER_ROLE])
    return list(DOMAIN_ROLES[domain])


def _charge_work(document: Mapping[str, Any], registries: Mapping[str, Any], budget: _WorkBudget) -> None:
    arms_by_id = _index_records(registries["arms"], "arm_id")
    for domain in EMPIRICAL_DOMAINS:
        required_roles = _required_roles_for_domain(document, domain)
        budget.charge_candidates(domain, len(required_roles) * len(registries["arms"]))
    for requirement in registries["requirements"]:
        arm = arms_by_id[requirement["arm_id"]]
        unit_count = len(arm["analyzed_unit_ids"])
        budget.charge_required(requirement["domain"], len(requirement["schedule"]) * unit_count)
        budget.charge_schedule(len(requirement["schedule"]))
        budget.charge_common(unit_count)
    clone_ids = {
        observation["clone_id"] for observation in registries["observations"]
        if observation["domain"] == D4 and observation["clone_id"] is not None
    }
    budget.charge_clones(len(clone_ids) + sum(1 for observation in registries["observations"] if observation["domain"] == D4))
    budget.charge_lesions(sum(1 for observation in registries["observations"] if observation["domain"] in {D2, D3}))
    budget.charge_pathology(sum(1 for observation in registries["observations"] if observation["domain"] == D5))
    budget.charge_terminal(
        len(registries["units"]) + sum(
            1 for observation in registries["observations"]
            if observation["domain"] == D5 and observation["role"] == "terminal_disposition_ascertainment"
        )
    )
    budget.charge_organ_tissues(
        len(document["research_scope"]["pathology_scope"]["organ_tissue_ids"])
        + sum(len(assay["covered_organ_tissue_ids"]) for assay in registries["assays"])
        + sum(1 for observation in registries["observations"] if observation["organ_tissue_id"] is not None)
    )
    analyzed_loop_work = sum(len(arm["analyzed_unit_ids"]) for arm in registries["arms"])
    for requirement in registries["requirements"]:
        arm = arms_by_id[requirement["arm_id"]]
        if requirement["domain"] == D4 and requirement["role"] == "longitudinal_clone_expansion":
            analyzed_loop_work += len(arm["analyzed_unit_ids"])
        elif requirement["domain"] == D5 and requirement["role"] == "organ_examined_incidence":
            analyzed_loop_work += len(arm["analyzed_unit_ids"]) * len(requirement["schedule"])
    budget.charge_analyzed_units(analyzed_loop_work)


def _build_indexes(registries: Mapping[str, Any], budget: _WorkBudget) -> dict[str, Any]:
    total = sum(
        len(registries[name])
        for name in (
            "strata", "arms", "assignment_components", "units", "requirements", "assays",
            "qc_records", "observations", "inventory_records",
        )
    )
    budget.charge_index(total)
    requirements_by_id = _index_records(registries["requirements"], "requirement_id")
    observations_by_key: dict[tuple[str, str, Decimal, str | None], list[Mapping[str, Any]]] = {}
    for record in registries["observations"]:
        requirement = requirements_by_id[record["requirement_id"]]
        organ_key = (
            record["organ_tissue_id"]
            if requirement["domain"] == D5 and requirement["role"] in D5_ORGAN_SPECIFIC_ROLES
            else None
        )
        key = (record["requirement_id"], record["unit_id"], record["scheduled_time"], organ_key)
        observations_by_key.setdefault(key, []).append(record)
    analyzed_unit_sets = {arm["arm_id"]: frozenset(arm["analyzed_unit_ids"]) for arm in registries["arms"]}
    evaluated_unit_sets = {arm["arm_id"]: frozenset(arm["allocated_unit_ids"]) for arm in registries["arms"]}
    schedule_sets = {
        req["requirement_id"]: frozenset((entry["time"], entry["phase"]) for entry in req["schedule"])
        for req in registries["requirements"]
    }
    component_signatures = {arm["arm_id"]: tuple(arm["component_keys"]) for arm in registries["arms"]}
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
        "evaluated_unit_sets": evaluated_unit_sets,
        "schedule_sets": schedule_sets,
        "component_signatures": component_signatures,
    }


def _provenance_is_measured(record: Mapping[str, Any]) -> bool:
    return record.get("provenance", {}).get("record_kind") == "measured"


def _required_pathology_organs(document: Mapping[str, Any]) -> list[str]:
    scope = document["research_scope"]["pathology_scope"]
    exclusions = scope.get("organ_tissue_exclusions", {})
    return sorted(organ for organ in scope["organ_tissue_ids"] if organ not in exclusions)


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
    scope = document["research_scope"]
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
    if assay["system_context"] != "in_vivo":
        issues.append(("non_native_system_context", f"{label} system_context {assay['system_context']} cannot satisfy native eligible gates."))
    if (
        document["index_exposure"]["product_mode"] == "ex_vivo_modified_cell_recipient"
        and not assay["post_administration_in_vivo"]
    ):
        issues.append((
            "recipient_requires_post_administration_in_vivo",
            f"{label} lacks actual post-administration in-vivo evidence for an ex-vivo modified-cell recipient.",
        ))
    if not assay["qualified"]:
        issues.append(("assay_not_qualified", f"{label} must declare a qualified method."))
    if kind in REQUIRES_LOD_KINDS:
        if not assay["sensitivity_declared"] or assay["lod"] is None:
            issues.append(("assay_sensitivity_lod_missing", f"{label} requires declared sensitivity and a numeric LOD."))
    else:
        if assay["lod"] is not None or assay["loq"] is not None:
            issues.append(("unexpected_assay_lod", f"{label} non-LOD endpoint carries LOD/LOQ bounds."))
    if assay["assay_scope"] == "genome_wide" and not assay["genome_wide_coverage"]:
        issues.append(("targeted_scope_genome_wide_mismatch", f"{label} declares genome-wide scope without genome_wide_coverage."))
    if assay["assay_scope"] == "targeted" and assay["genome_wide_coverage"]:
        issues.append(("targeted_scope_genome_wide_mismatch", f"{label} targeted scope cannot be labeled genome-wide."))
    if assay["assay_scope"] == "genome_wide" and assay["method_class"] not in GENOME_WIDE_METHODS:
        issues.append(("genome_wide_method_mismatch", f"{label} method_class {assay['method_class']} cannot declare genome-wide scope."))
    if assay["method_class"] in GENOME_WIDE_METHODS and assay["assay_scope"] != "genome_wide":
        issues.append(("genome_wide_method_mismatch", f"{label} genome-wide method_class {assay['method_class']} requires genome_wide assay scope."))
    if assay["assay_scope"] not in {"targeted", "genome_wide"} and assay["genome_wide_coverage"]:
        issues.append(("targeted_scope_genome_wide_mismatch", f"{label} non-genomic scope cannot claim genome-wide coverage."))
    if kind in GENOMIC_ASSAY_KINDS:
        if assay["assay_scope"] not in {"targeted", "genome_wide"}:
            issues.append(("genomic_assay_scope_invalid", f"{label} genomic assay requires targeted or genome_wide scope."))
        if assay["cellular_resolution"] not in {"bulk", "single_cell"}:
            issues.append(("genomic_resolution_invalid", f"{label} genomic assay requires bulk or single_cell resolution."))
        if assay["method_class"] == "not_applicable":
            issues.append(("genomic_assay_method_missing", f"{label} genomic assay requires a method_class."))
        for field in ("mechanism", "callable_scope", "tissue_or_cell_type", "genome_build", "reference_accession", "coordinate_scope"):
            if assay[field] is None:
                issues.append(("genomic_assay_field_missing", f"{label} genomic assay requires nonempty {field}."))
        if assay["callable_quantity"] is None or assay["depth"] is None:
            issues.append(("genomic_assay_field_missing", f"{label} genomic assay requires callable_quantity and depth."))
        variant_scope = scope["variant_nomination_scope"]
        if (
            assay["genome_build"] != variant_scope["reference_build"]
            or assay["reference_accession"] != variant_scope["reference_accession"]
            or assay["coordinate_scope"] != variant_scope["coordinate_scope"]
        ):
            issues.append(("genomic_reference_scope_mismatch", f"{label} genome build/accession/coordinate scope does not match the report variant nomination scope."))
        if assay["baseline_or_post"] == "not_applicable":
            issues.append(("genomic_baseline_post_missing", f"{label} genomic assay requires baseline/post declaration."))
        if kind in {"structural_instability", "damage_marker"}:
            if assay["baseline_or_post"] != "both":
                issues.append(("genomic_baseline_post_mismatch", f"{label} D2 assay must bind both baseline and post measurement."))
            if assay["method_class"] == "short_amplicon":
                issues.append(("short_amplicon_not_large_sv", f"{label} short amplicon cannot satisfy D2 structural-instability evidence."))
        if kind == "structural_instability" and assay["measurement_target"] not in {"structural_variant", "integration_junction"}:
            issues.append(("d2_measurement_target_mismatch", f"{label} D2 structural assay requires structural_variant or integration_junction target."))
        if kind == "damage_marker" and assay["measurement_target"] not in {"structural_variant", "not_applicable"}:
            issues.append(("d2_measurement_target_mismatch", f"{label} damage marker assay measurement target is inconsistent."))
        if kind in {"sequence_lesion", "germline_exclusion", "variant_nomination", "direct_confirmation"}:
            if assay["measurement_target"] not in {"mutation", "editing_outcome"}:
                issues.append(("d3_measurement_target_mismatch", f"{label} D3 assay requires mutation or editing_outcome target."))
    if kind in D5_ENDPOINT_KINDS:
        if assay["method_class"] not in PATHOLOGY_ASSAY_METHODS:
            issues.append(("d5_pathology_method_required", f"{label} D5 pathology/incidence assay requires method_class in {sorted(PATHOLOGY_ASSAY_METHODS)}."))
        if assay["measurement_target"] not in PATHOLOGY_ASSAY_TARGETS:
            issues.append(("d5_pathology_target_required", f"{label} D5 pathology/incidence assay requires measurement_target in {sorted(PATHOLOGY_ASSAY_TARGETS)}."))
        pathology_scope = scope["pathology_scope"]
        if (
            assay["taxonomy_system"] != pathology_scope["taxonomy_system"]
            or assay["taxonomy_version"] != pathology_scope["taxonomy_version"]
            or assay["taxonomy_version"] is None
        ):
            issues.append(("d5_taxonomy_mismatch", f"{label} taxonomy system/version does not match the declared pathology scope."))
        if assay["review_mode"] not in {"masked", "informed_independent_multi_level_peer"}:
            issues.append(("d5_review_mode_required", f"{label} requires a qualified masked or informed peer pathology review mode."))
        if assay["review_mode"] == "masked" and not assay["blinded"]:
            issues.append(("pathology_masked_review_not_blinded", f"{label} masked pathology review must truthfully declare blinded."))
        if assay["review_mode"] == "informed_independent_multi_level_peer":
            if assay["blinded"]:
                issues.append(("informed_peer_review_labeled_blinded", f"{label} informed independent peer review is never labeled blinded."))
            if not assay["review_protocol_prespecified"]:
                issues.append(("informed_peer_review_not_prespecified", f"{label} informed independent peer review requires a prespecified protocol."))
        required_organs = sorted(
            organ for organ in pathology_scope["organ_tissue_ids"]
            if organ not in pathology_scope.get("organ_tissue_exclusions", {})
        )
        if assay["covered_organ_tissue_ids"] != required_organs:
            issues.append(("d5_organ_tissue_coverage_mismatch", f"{label} assay organ/tissue coverage does not exactly match the required non-excluded pathology scope."))
        if assay["matrix"] not in {"organ_tissue", "multi_tissue", "pathology_record"}:
            issues.append(("d5_matrix_mismatch", f"{label} D5 pathology/incidence assay requires an organ/tissue or pathology-record matrix."))
    if kind == "late_surveillance":
        if assay["method_class"] not in PATHOLOGY_ASSAY_METHODS:
            issues.append(("d6_pathology_method_required", f"{label} D6 late surveillance assay requires method_class in {sorted(PATHOLOGY_ASSAY_METHODS)}."))
        if assay["measurement_target"] not in PATHOLOGY_ASSAY_TARGETS:
            issues.append(("d6_pathology_target_required", f"{label} D6 late surveillance assay requires measurement_target in {sorted(PATHOLOGY_ASSAY_TARGETS)}."))
        if not assay["qualified"] or not assay["sensitivity_declared"] or assay["lod"] is None:
            issues.append(("late_surveillance_qualification_missing", f"{label} late surveillance requires a qualified sensitivity-and-LOD-declared assay."))
    return issues


def _requirement_schedule_issues(
    requirement: Mapping[str, Any], document: Mapping[str, Any], cessation: Mapping[str, Any] | None,
) -> list[tuple[str, str]]:
    issues: list[tuple[str, str]] = []
    label = f"Requirement {requirement['requirement_id']}"
    domain, role = requirement["domain"], requirement["role"]
    schedule = requirement["schedule"]
    times = [entry["time"] for entry in schedule]
    phases = [entry["phase"] for entry in schedule]
    maximum = document["maximum_followup"]
    for time in times:
        if time > maximum:
            issues.append((
                "schedule_exceeds_followup",
                f"{label} schedule time {_compact_diagnostic_decimal(time)} exceeds maximum_followup.",
            ))
    administration_times = document["index_exposure"]["administration_times"]
    first_admin = administration_times[0]
    last_admin = administration_times[-1]
    if domain == D1:
        if role in D1_BASELINE_ROLES:
            if len(schedule) != 1 or times != [Decimal(0)] or phases != ["baseline"]:
                issues.append(("d1_baseline_schedule_invalid", f"{label} D1 baseline role requires exactly one baseline entry at exact time 0."))
        elif role == "downstream_clone_lesion_persistence":
            if len(schedule) != 1 or phases != ["post_cessation"] or times[0] <= last_admin:
                issues.append(("d1_schedule_invalid", f"{label} D1 downstream persistence requires one post-cessation entry after last administration."))
        else:
            if len(schedule) != 1 or phases != ["on_exposure"] or times[0] < first_admin:
                issues.append(("d1_schedule_invalid", f"{label} D1 on-exposure role requires one on_exposure entry at/after first administration."))
    elif domain == D2:
        if (
            len(schedule) != 2 or times[0] != Decimal(0) or phases[0] != "baseline"
            or phases[1] != "on_exposure" or times[1] < first_admin
        ):
            issues.append(("d2_schedule_invalid", f"{label} D2 role requires baseline at time 0 and on_exposure post-exposure measurement."))
    elif domain == D3:
        if role in {"baseline_germline_exclusion", "pre_existing_germline_or_somatic"}:
            if len(schedule) != 1 or times != [Decimal(0)] or phases != ["baseline"]:
                issues.append(("d3_baseline_schedule_invalid", f"{label} D3 baseline role requires exactly one baseline entry at exact time 0."))
        else:
            if (
                not schedule
                or any(phase not in {"on_exposure", "post_cessation", "late_surveillance"} for phase in phases)
                or any(time < first_admin for time in times)
            ):
                issues.append(("d3_schedule_invalid", f"{label} D3 role requires ordered on-exposure/post-exposure sequence entries at/after first administration."))
    elif domain == D4:
        if role == "longitudinal_clone_expansion":
            if (
                len(schedule) != 2 or phases[0] != "on_exposure"
                or phases[1] not in {"post_cessation", "late_surveillance"}
                or times[0] < first_admin or times[1] <= times[0]
            ):
                issues.append(("d4_expansion_schedule_invalid", f"{label} longitudinal clone expansion requires two comparable ordered timepoints."))
        else:
            if len(schedule) != 1 or phases != ["on_exposure"] or times[0] < first_admin:
                issues.append(("d4_schedule_invalid", f"{label} D4 role requires one on_exposure entry at/after first administration."))
    elif domain == D5:
        if role == "baseline_prevalent_neoplasia":
            if len(schedule) != 1 or times != [Decimal(0)] or phases != ["baseline"]:
                issues.append(("d5_baseline_schedule_invalid", f"{label} D5 baseline prevalence requires exactly one baseline entry at exact time 0."))
        elif (
            not schedule
            or any(phase not in {"terminal", "late_surveillance"} for phase in phases)
            or any(time <= last_admin for time in times)
        ):
            issues.append(("d5_schedule_invalid", f"{label} D5 role requires terminal/late pathology entries after exposure."))
    elif domain == D6:
        if cessation is None:
            issues.append(("missing_cessation_design", f"{label} D6 requires an explicit cessation_design."))
        else:
            cessation_time = cessation["administration_cessation_time"]
            late = cessation["late_surveillance"]
            final = late["final_ascertainment_time"]
            if cessation_time is None:
                issues.append(("cessation_time_missing", f"{label} D6 requires an exact administration cessation time."))
            if role == "administration_cessation":
                if len(schedule) != 1 or phases != ["post_cessation"] or cessation_time is None or times[0] != cessation_time:
                    issues.append(("d6_cessation_schedule_invalid", f"{label} administration cessation requires one post_cessation entry at the exact cessation time."))
            elif role == "late_surveillance_ascertainment":
                if (
                    not schedule or any(phase not in {"post_cessation", "late_surveillance"} for phase in phases)
                    or any(cessation_time is not None and time <= cessation_time for time in times)
                    or final is None or times[-1] != final or phases[-1] != "late_surveillance"
                ):
                    issues.append(("d6_late_schedule_invalid", f"{label} late surveillance requires ordered post-cessation entries ending at the final late horizon with late_surveillance phase."))
                elif len(schedule) < 2 and not late["continuous_registry_or_vital_coverage"]:
                    issues.append(("repeated_post_cessation_times_missing", f"{label} D6 requires at least two post-cessation ascertainments including final or continuous actual coverage."))
            else:
                if (
                    len(schedule) != 1 or phases != ["post_cessation"]
                    or (cessation_time is not None and times[0] < cessation_time)
                ):
                    issues.append(("d6_schedule_invalid", f"{label} D6 persistence/clearance role requires one post-cessation entry at/after cessation."))
    return issues


def _genomic_assay_field_issues(
    assay: Mapping[str, Any], document: Mapping[str, Any], label: str,
) -> list[tuple[str, str]]:
    issues: list[tuple[str, str]] = []
    if assay["assay_scope"] not in {"targeted", "genome_wide"}:
        issues.append(("genomic_assay_scope_invalid", f"{label} genomic assay requires targeted or genome_wide scope."))
    if assay["cellular_resolution"] not in {"bulk", "single_cell"}:
        issues.append(("genomic_resolution_invalid", f"{label} genomic assay requires bulk or single_cell resolution."))
    for field in ("mechanism", "callable_scope", "tissue_or_cell_type", "genome_build", "reference_accession", "coordinate_scope"):
        if assay[field] is None:
            issues.append(("genomic_assay_field_missing", f"{label} genomic assay requires nonempty {field}."))
    if assay["callable_quantity"] is None or assay["depth"] is None:
        issues.append(("genomic_assay_field_missing", f"{label} genomic assay requires callable_quantity and depth."))
    variant_scope = document["research_scope"]["variant_nomination_scope"]
    if (
        assay["genome_build"] != variant_scope["reference_build"]
        or assay["reference_accession"] != variant_scope["reference_accession"]
        or assay["coordinate_scope"] != variant_scope["coordinate_scope"]
    ):
        issues.append(("genomic_reference_scope_mismatch", f"{label} genome build/accession/coordinate scope does not match the report variant nomination scope."))
    if assay["baseline_or_post"] == "not_applicable":
        issues.append(("genomic_baseline_post_missing", f"{label} genomic assay requires baseline/post declaration."))
    return issues


def _requirement_base_issues(
    requirement: Mapping[str, Any], assay: Mapping[str, Any],
    document: Mapping[str, Any], cessation: Mapping[str, Any] | None, qc_issues: Sequence[tuple[str, str]],
) -> list[tuple[str, str]]:
    issues = list(qc_issues) + _assay_issues(assay, document) + _requirement_schedule_issues(requirement, document, cessation)
    label = f"Requirement {requirement['requirement_id']}"
    if not _provenance_is_measured(requirement):
        issues.append(("nonmeasured_provenance", f"{label} provenance is not measured."))
    if requirement["native_unit"] != assay["unit"]:
        issues.append(("native_unit_mismatch", f"{label} native_unit does not match assay unit."))
    expected_kind = ROLE_ENDPOINT_KIND[requirement["domain"]][requirement["role"]]
    if assay["endpoint_kind"] != expected_kind:
        issues.append(("endpoint_identity_mismatch", f"{label} role requires {expected_kind}, not {assay['endpoint_kind']}."))
    domain, role = requirement["domain"], requirement["role"]
    if domain == D1:
        allowed_methods = D1_ROLE_METHOD_CLASSES[role]
        if assay["method_class"] not in allowed_methods:
            code = "d1_genomic_method_incompatible" if role in D1_GENOMIC_ROLES else "d1_assay_method_incompatible"
            issues.append((code, f"{label} D1 role {role} requires method_class in {sorted(allowed_methods)}."))
        allowed_targets = D1_ROLE_MEASUREMENT_TARGETS[role]
        if role == "integration_presence" and assay["measurement_target"] != "integration_junction":
            issues.append(("integration_requires_integration_junction", f"{label} vector copy number is not integration; integration requires an integration-junction measurement."))
        elif role == "vector_genome_presence" and assay["measurement_target"] not in {"vector_genome", "copy_number"}:
            issues.append(("vector_genome_measurement_target_mismatch", f"{label} vector genome presence requires vector_genome or copy_number target."))
        elif assay["measurement_target"] not in allowed_targets:
            issues.append(("d1_measurement_target_mismatch", f"{label} D1 role {role} requires measurement_target in {sorted(allowed_targets)}."))
        if role in D1_GENOMIC_ROLES:
            issues.extend(_genomic_assay_field_issues(assay, document, label))
    elif domain == D2:
        if role != D2_DAMAGE_MARKER_ROLE:
            allowed_targets = {"structural_variant"}
            if role == "vector_integration_host_deletion_vector_rearrangement":
                allowed_targets.add("integration_junction")
            if assay["measurement_target"] not in allowed_targets:
                issues.append(("d2_measurement_target_mismatch", f"{label} role requires structural_variant or integration_junction assay target."))
        allowed_methods = D2_ROLE_METHOD_CLASSES.get(role)
        if allowed_methods is not None and assay["method_class"] not in allowed_methods:
            issues.append(("d2_genomic_method_incompatible", f"{label} D2 role {role} requires method_class in {sorted(allowed_methods)}."))
        if role in D2_GENOME_WIDE_ROLES and (
            assay["assay_scope"] != "genome_wide" or not assay["genome_wide_coverage"]
        ):
            issues.append(("d2_genome_wide_coverage_required", f"{label} D2 role {role} requires genome-wide coverage; a targeted panel cannot establish {role}."))
    elif domain == D3:
        if assay["method_class"] not in SEQUENCE_METHODS:
            issues.append(("d3_sequence_method_incompatible", f"{label} D3 sequence endpoint requires a sequence-resolving method_class in {sorted(SEQUENCE_METHODS)}."))
        if role in D3_LESION_ROLE_TO_CLASS:
            if assay["measurement_target"] not in {"mutation", "editing_outcome"}:
                issues.append(("d3_measurement_target_mismatch", f"{label} D3 lesion role requires mutation or editing_outcome target."))
        elif assay["measurement_target"] != "mutation":
            issues.append(("d3_measurement_target_mismatch", f"{label} D3 special role requires mutation assay target."))
        if role == "direct_relevant_cell_confirmation":
            declared_scope = document["research_scope"]["variant_nomination_scope"]["confirmation_scope"]
            if declared_scope == "targeted_nominated_loci_only":
                if assay["assay_scope"] != "targeted" or assay["genome_wide_coverage"]:
                    issues.append(("d3_confirmation_scope_mismatch", f"{label} declared targeted confirmation scope conflicts with assay scope {assay['assay_scope']}."))
            elif declared_scope == "genome_wide":
                if assay["assay_scope"] != "genome_wide" or not assay["genome_wide_coverage"]:
                    issues.append(("d3_confirmation_scope_mismatch", f"{label} declared genome-wide confirmation scope conflicts with assay scope {assay['assay_scope']}."))
            else:
                issues.append(("d3_confirmation_scope_mismatch", f"{label} confirmation_scope=not_applicable conflicts with a populated direct confirmation requirement."))
    return issues


def _artifact_issues(record: Mapping[str, Any], label: str) -> list[tuple[str, str]]:
    kind = record["technical_artifact_kind"]
    count = record["technical_artifact_count"]
    if kind == "none" and count != 0:
        return [("technical_artifact_mismatch", f"{label} technical_artifact_kind=none requires count 0.")]
    if kind != "none" and count <= 0:
        return [("technical_artifact_mismatch", f"{label} nested technical artifacts require a positive count and never inflate unit n.")]
    return []


def _d1_measurement_issues(
    observation: Mapping[str, Any], requirement: Mapping[str, Any],
    arm: Mapping[str, Any], document: Mapping[str, Any],
) -> list[tuple[str, str]]:
    issues: list[tuple[str, str]] = []
    label = f"Observation {observation['observation_id']}"
    role = requirement["role"]
    detection = observation["detection_status"]
    if observation["measurement_kind"] != D1_MEASUREMENT_KIND_BY_ROLE[role]:
        issues.append(("d1_measurement_kind_mismatch", f"{label} measurement_kind does not match role {role}."))
    first_admin = document["index_exposure"]["administration_times"][0]
    if role in D1_BASELINE_ROLES:
        if observation["phase"] != "baseline" or observation["scheduled_time"] != 0 or observation["actual_time"] >= first_admin:
            issues.append(("d1_baseline_before_exposure_missing", f"{label} baseline role must be measured before the first index exposure."))
        if observation["baseline_time_before_exposure"] is not True:
            issues.append(("d1_baseline_time_flag_missing", f"{label} baseline role requires baseline_time_before_exposure=true."))
        if observation["disease_temporality"] != "baseline_prevalent":
            issues.append(("d1_baseline_temporality_invalid", f"{label} baseline-positive findings are prevalent and never incident."))
        if observation["baseline_prevalence_status"] not in {"present", "absent"}:
            issues.append(("d1_baseline_prevalence_invalid", f"{label} measured baseline role requires present/absent prevalence."))
        else:
            expected_prevalence = (
                "present" if detection == "positive"
                else "absent" if detection in {"negative", "observed_zero"}
                else None
            )
            if expected_prevalence is None or observation["baseline_prevalence_status"] != expected_prevalence:
                issues.append((
                    "baseline_prevalence_mismatch",
                    f"{label} baseline prevalence present/absent must be bidirectionally consistent with positive or negative/observed_zero detection; assessed/unknown cannot imply present or absent.",
                ))
    else:
        if observation["baseline_prevalence_status"] != "not_applicable":
            issues.append(("d1_nonbaseline_prevalence_mislabel", f"{label} nonbaseline D1 role cannot carry baseline prevalence status."))
        if observation["disease_temporality"] != "not_applicable":
            issues.append(("d1_nonbaseline_temporality_mislabel", f"{label} nonbaseline D1 role cannot carry disease temporality."))
        expected_basis = D1_EVIDENCE_BASIS_BY_ROLE[role]
        if role == "downstream_clone_lesion_persistence":
            if observation["persistence_evidence_basis"] not in {
                "direct_clone_persistence", "direct_lesion_persistence", "direct_clone_lesion_persistence",
            }:
                issues.append((
                    "permanent_edit_not_clone_persistence",
                    f"{label} downstream clone/lesion persistence requires direct clone/lesion persistence, not edit presence alone.",
                ))
        elif observation["persistence_evidence_basis"] != expected_basis:
            issues.append(("d1_persistence_basis_mismatch", f"{label} persistence evidence basis does not match role {role}."))
        if observation["persistence_state"] in {"present", "persistent"} and detection != "positive":
            issues.append(("d1_persistence_state_detection_mismatch", f"{label} present/persistent state requires positive detection."))
        if observation["persistence_state"] in {"absent", "cleared", "resolved"} and detection not in {"negative", "observed_zero"}:
            issues.append(("d1_persistence_state_detection_mismatch", f"{label} absent/cleared/resolved state requires negative or observed_zero detection."))
        if role == "administration_and_index_exposure":
            if arm["exposure_group"] == "index_exposure":
                if detection != "positive" or observation["persistence_state"] != "present":
                    issues.append(("d1_index_exposure_not_measured", f"{label} index-exposure arm requires measured positive present administration/exposure."))
            elif detection not in {"negative", "observed_zero"} or observation["persistence_state"] != "absent":
                issues.append(("d1_control_exposure_mislabeled", f"{label} control arm administration/index exposure must remain absent."))
    return issues


def _d2_measurement_issues(
    observation: Mapping[str, Any], assay: Mapping[str, Any], requirement: Mapping[str, Any],
) -> list[tuple[str, str]]:
    issues: list[tuple[str, str]] = []
    label = f"Observation {observation['observation_id']}"
    role = requirement["role"]
    if role == D2_DAMAGE_MARKER_ROLE:
        if observation["structural_event_class"] != "not_applicable" or observation["structural_measurement_basis"] != "damage_marker":
            issues.append(("d2_damage_marker_basis_mismatch", f"{label} damage marker role requires not_applicable event class and damage_marker basis."))
        if observation["sequence_size_bp"] is not None or observation["breakpoint_resolved"] is True:
            issues.append(("d2_damage_marker_not_fixed_lesion", f"{label} damage markers are supporting only and never fixed structural lesions."))
        return issues
    if observation["structural_event_class"] != role:
        issues.append(("d2_structural_class_role_mismatch", f"{label} structural event class {observation['structural_event_class']} does not match role {role}."))
    if observation["structural_measurement_basis"] != "fixed_structural_lesion":
        issues.append(("d2_damage_marker_not_fixed_lesion", f"{label} fixed structural class requires fixed_structural_lesion measurement basis."))
    if not observation["event_id"]:
        issues.append(("d2_event_id_missing", f"{label} D2 structural event requires a stable event_id."))
    size = observation["sequence_size_bp"]
    breakpoint_resolved = observation["breakpoint_resolved"]
    valid_event = (size is not None and size > 50) or breakpoint_resolved is True
    if not valid_event:
        issues.append(("d2_event_size_or_breakpoint_invalid", f"{label} D2 structural event requires >50 bp or a breakpoint-resolved event."))
    if size is not None and size <= 50 and breakpoint_resolved is not True:
        issues.append(("d2_event_size_or_breakpoint_invalid", f"{label} <=50 bp event without breakpoint resolution belongs to D3."))
    for field in ("genome_build", "reference_accession", "coordinate_scope"):
        if observation[field] != assay[field] or observation[field] is None:
            issues.append(("d2_observation_reference_scope_mismatch", f"{label} {field} does not exactly match its assay reference scope."))
    if observation["scheduled_time"] == 0:
        if observation["phase"] != "baseline":
            issues.append(("d2_baseline_phase_invalid", f"{label} time-0 D2 baseline record requires phase=baseline."))
    elif observation["phase"] != "on_exposure":
        issues.append(("d2_post_phase_invalid", f"{label} post-baseline D2 record requires phase=on_exposure."))
    return issues


def _d3_measurement_issues(
    observation: Mapping[str, Any], assay: Mapping[str, Any], requirement: Mapping[str, Any],
    document: Mapping[str, Any],
) -> list[tuple[str, str]]:
    issues: list[tuple[str, str]] = []
    label = f"Observation {observation['observation_id']}"
    role = requirement["role"]
    if role in D3_LESION_ROLE_TO_CLASS:
        expected_class = D3_LESION_ROLE_TO_CLASS[role]
        if observation["lesion_class"] != expected_class:
            issues.append(("d3_lesion_class_role_mismatch", f"{label} lesion_class {observation['lesion_class']} does not match role {role}."))
        expected_basis = (
            "direct_sequence_edit"
            if role in {"intended_on_target_edit", "on_target_bystander_edit"}
            else "direct_sequence_mutation"
        )
        if observation["measurement_basis"] == "editing_efficiency_surrogate":
            issues.append(("editing_efficiency_not_mutation_burden", f"{label} editing efficiency is not mutation burden/sequence lesion evidence."))
        if observation["measurement_basis"] != expected_basis:
            issues.append(("d3_measurement_basis_mismatch", f"{label} D3 lesion role requires {expected_basis} measurement basis."))
        if role in {
            "intended_on_target_edit", "on_target_bystander_edit", "unintended_on_target_indel",
            "off_target_snv_indel", "spontaneous_or_de_novo_mutation",
        }:
            if observation["lesion_origin"] != "somatic":
                issues.append(("d3_somatic_origin_required", f"{label} {role} requires somatic lesion origin; germline is excluded."))
            if not observation["germline_excluded"]:
                issues.append(("d3_germline_exclusion_required", f"{label} {role} requires baseline/germline exclusion."))
            if observation["baseline_origin_status"] != "incident":
                issues.append(("d3_incident_origin_required", f"{label} {role} is incident and cannot be relabeled pre-existing."))
        elif role == "pre_existing_germline_or_somatic":
            if observation["lesion_origin"] not in {"germline", "somatic"}:
                issues.append(("d3_preexisting_origin_invalid", f"{label} pre-existing lesion requires germline or somatic origin."))
            if observation["baseline_origin_status"] != "pre_existing":
                issues.append(("d3_preexisting_origin_required", f"{label} pre-existing role requires baseline_origin_status=pre_existing."))
        elif role == "technical_artifact":
            if observation["lesion_origin"] != "technical":
                issues.append(("d3_technical_artifact_origin_invalid", f"{label} technical_artifact role requires technical lesion_origin."))
            if observation["baseline_origin_status"] not in {"incident", "pre_existing"}:
                issues.append(("d3_technical_artifact_origin_invalid", f"{label} technical artifact requires incident/pre_existing baseline status semantics."))
        elif role == "unknown_origin":
            if observation["lesion_origin"] != "unknown":
                issues.append(("d3_unknown_origin_origin_invalid", f"{label} unknown_origin role requires lesion_origin=unknown."))
            if observation["baseline_origin_status"] not in {"incident", "pre_existing", "unknown"}:
                issues.append(("d3_unknown_origin_status_invalid", f"{label} unknown origin requires incident/pre_existing/unknown baseline status."))
        size = observation["sequence_size_bp"]
        if size is None or not (0 < size <= 50) or observation["breakpoint_resolved"] is not False:
            issues.append(("d3_event_size_or_breakpoint_invalid", f"{label} D3 small sequence change requires 1..50 bp and breakpoint_resolved=false."))
        if not observation["event_id"]:
            issues.append(("d3_event_id_missing", f"{label} D3 sequence event requires a stable event_id."))
        for field in ("genome_build", "reference_accession", "coordinate_scope"):
            if observation[field] != assay[field] or observation[field] is None:
                issues.append(("d3_observation_reference_scope_mismatch", f"{label} {field} does not exactly match its assay reference scope."))
        if assay["cellular_resolution"] == "single_cell":
            if observation["single_cell_wga_dropout"] is None or observation["single_cell_coverage_uniformity"] is None:
                issues.append(("single_cell_wga_dropout_missing", f"{label} single-cell WGA dropout/coverage metrics are missing."))
        elif assay["cellular_resolution"] == "bulk":
            if observation["bulk_limitation"] is None:
                issues.append(("bulk_limitation_missing", f"{label} bulk sequencing limitation must remain explicit."))
    elif role == "baseline_germline_exclusion":
        if not observation["germline_excluded"]:
            issues.append(("d3_germline_exclusion_required", f"{label} baseline germline exclusion requires germline_excluded=true."))
        if observation["lesion_class"] != "not_applicable":
            issues.append(("d3_special_role_lesion_class_mismatch", f"{label} baseline germline exclusion role requires lesion_class=not_applicable."))
        if observation["baseline_origin_status"] not in {"not_applicable", "pre_existing"}:
            issues.append(("d3_special_role_baseline_status_invalid", f"{label} baseline germline exclusion role carries invalid baseline origin status."))
    elif role == "variant_nomination_scope":
        if observation["lesion_class"] != "not_applicable":
            issues.append(("d3_special_role_lesion_class_mismatch", f"{label} nomination role requires lesion_class=not_applicable."))
        if observation["confirmation_status"] not in {"nominated_only", "not_confirmed"}:
            issues.append(("d3_nomination_confirmation_mixed", f"{label} nomination role cannot claim direct relevant-cell confirmation."))
        if observation["nomination_level"] not in {"in_silico", "in_vitro", "cellular"}:
            issues.append(("d3_nomination_level_invalid", f"{label} nomination role requires in_silico/in_vitro/cellular nomination."))
    elif role == "direct_relevant_cell_confirmation":
        if observation["lesion_class"] != "not_applicable":
            issues.append(("d3_special_role_lesion_class_mismatch", f"{label} direct confirmation role requires lesion_class=not_applicable."))
        if observation["nomination_level"] != "direct_relevant_cell":
            issues.append(("d3_direct_confirmation_level_required", f"{label} direct confirmation requires direct_relevant_cell nomination level."))
        if observation["confirmation_status"] != "direct_relevant_cell_confirmed":
            issues.append(("d3_direct_confirmation_required", f"{label} direct confirmation role requires direct_relevant_cell_confirmed status."))
        if not observation["confirmed_loci"]:
            issues.append(("d3_confirmed_loci_missing", f"{label} direct confirmation requires confirmed_loci."))
        elif assay["assay_scope"] == "targeted":
            nominated = set(document["research_scope"]["variant_nomination_scope"]["nominated_loci"])
            if not set(observation["confirmed_loci"]).issubset(nominated):
                issues.append(("confirmation_outside_nominated_loci", f"{label} targeted confirmation covers only nominated loci."))
    return issues


def _d4_measurement_issues(
    observation: Mapping[str, Any], assay: Mapping[str, Any], requirement: Mapping[str, Any],
) -> list[tuple[str, str]]:
    issues: list[tuple[str, str]] = []
    label = f"Observation {observation['observation_id']}"
    role = requirement["role"]
    if not observation["clone_id"]:
        issues.append(("d4_clone_id_missing", f"{label} D4 record requires a stable clone_id."))
    if observation["clone_identity_basis"] != "direct":
        issues.append(("d4_inferred_clone_identity", f"{label} clone identity/lineage must be direct for eligible gates."))
    if observation["clone_edited_state"] in {"unknown", "not_applicable"}:
        issues.append(("d4_clone_edited_state_unresolved", f"{label} clone edited/unmodified/mixed state must be resolved."))
    ccf_prerequisites = (
        observation["purity"] is not None
        and observation["allele_specific_cn_ploidy"] is not None
        and observation["mutant_allele_multiplicity"] is not None
    )
    if observation["ccf"] is not None and not ccf_prerequisites:
        issues.append(("ccf_requirements_missing", f"{label} CCF requires purity/composition, allele-specific CN/ploidy, and multiplicity."))
    detection_status = observation["detection_status"]
    edited_fraction = observation["edited_population_fraction"]
    unmodified_fraction = observation["unmodified_population_fraction"]
    if (
        edited_fraction is not None
        and unmodified_fraction is not None
        and not _exact_difference_equals(Decimal(1), edited_fraction, unmodified_fraction)
    ):
        issues.append((
            "d4_edited_unmodified_sum_invalid",
            f"{label} edited and unmodified populations must exactly sum to 1.",
        ))

    primary_metric = D4_ROLE_PRIMARY_METRIC.get(role)

    def metric_issues(metric_name: str, value: Decimal | None, *, is_primary: bool) -> None:
        if value is None:
            return
        if detection_status == "positive":
            if value <= 0:
                issues.append((f"{metric_name}_positive_requires_positive_value", f"{label} {metric_name.upper()} positive record requires {metric_name} > 0."))
            if assay["lod"] is not None and value < assay["lod"]:
                issues.append((f"{metric_name}_below_lod", f"{label} {metric_name.upper()} positive record requires {metric_name} >= assay LOD."))
            if is_primary and (
                observation["native_value"] is None or not _exact_equals(value, observation["native_value"])
            ):
                issues.append((f"{metric_name}_native_value_mismatch", f"{label} primary {metric_name.upper()} must exactly equal native_value."))
        elif detection_status == "observed_zero":
            if value != 0:
                issues.append((f"{metric_name}_observed_zero_requires_zero", f"{label} {metric_name.upper()} observed_zero record requires {metric_name} == 0."))
        else:
            issues.append((
                f"{metric_name}_nonpositive_value_present",
                f"{label} {metric_name.upper()} non-positive detection cannot carry numeric {metric_name} {_compact_diagnostic_decimal(value)}.",
            ))

    metric_issues("vaf", observation["vaf"], is_primary=primary_metric == "vaf")
    metric_issues("ccf", observation["ccf"], is_primary=primary_metric == "ccf")
    if role == "clone_identity_and_edited_state":
        if observation["clone_edited_state"] not in {"edited", "unmodified", "mixed"}:
            issues.append(("d4_clone_edited_state_unresolved", f"{label} clone identity role requires edited/unmodified/mixed state."))
    elif role == "variant_allele_fraction":
        if detection_status == "positive" and observation["vaf"] is None:
            issues.append(("vaf_missing", f"{label} VAF-positive role requires a measured VAF."))
        elif detection_status == "observed_zero" and observation["vaf"] != 0:
            issues.append(("vaf_observed_zero_requires_zero", f"{label} VAF observed_zero role requires vaf == 0."))
    elif role == "cancer_cell_fraction_and_purity":
        if detection_status == "positive" and (observation["ccf"] is None or not ccf_prerequisites):
            issues.append(("ccf_requirements_missing", f"{label} CCF-positive role requires CCF, purity, allele-specific CN/ploidy, and multiplicity."))
        elif detection_status == "observed_zero" and observation["ccf"] != 0:
            issues.append(("ccf_observed_zero_requires_zero", f"{label} CCF observed_zero role requires ccf == 0."))
    elif role == "driver_and_selection_scope":
        if observation["clone_role"] not in {"driver", "putative_driver", "passenger"}:
            issues.append(("d4_clone_role_unknown", f"{label} driver/selection role requires driver/putative/passenger clone_role."))
        if observation["selection_scope"] == "not_applicable":
            issues.append(("d4_selection_scope_missing", f"{label} requires declared TP53/oncogene/other selection scope."))
        if observation["selection_evidence"] is None:
            issues.append(("d4_selection_evidence_missing", f"{label} driver/selection role requires selection evidence."))
    elif role == "longitudinal_clone_expansion":
        if observation["tissue_region_id"] is None:
            issues.append(("d4_expansion_tissue_missing", f"{label} clone expansion requires a declared tissue/region."))
        if detection_status == "positive" and observation["vaf"] is None:
            issues.append(("vaf_missing", f"{label} clone expansion requires measured VAF at every comparable timepoint."))
    elif role == "tissue_region_clone_distribution":
        if observation["tissue_region_id"] is None:
            issues.append(("d4_distribution_tissue_missing", f"{label} tissue/region clone distribution requires tissue_region_id."))
        if detection_status == "positive" and observation["vaf"] is None:
            issues.append(("vaf_missing", f"{label} tissue/region clone distribution requires measured VAF."))
    elif role == "edited_unmodified_population_separation":
        if edited_fraction is None or unmodified_fraction is None:
            issues.append(("d4_edited_unmodified_missing", f"{label} edited/unmodified population separation requires both fractions."))
        elif _exact_difference_equals(Decimal(1), edited_fraction, unmodified_fraction):
            if edited_fraction > 0 and unmodified_fraction > 0 and observation["clone_edited_state"] != "mixed":
                issues.append(("d4_edited_unmodified_state_mismatch", f"{label} mixed edited/unmodified populations require clone_edited_state=mixed."))
            elif edited_fraction == 1 and unmodified_fraction == 0 and observation["clone_edited_state"] != "edited":
                issues.append(("d4_edited_unmodified_state_mismatch", f"{label} wholly edited population requires clone_edited_state=edited."))
            elif edited_fraction == 0 and unmodified_fraction == 1 and observation["clone_edited_state"] != "unmodified":
                issues.append(("d4_edited_unmodified_state_mismatch", f"{label} wholly unmodified population requires clone_edited_state=unmodified."))
    return issues


def _d5_measurement_issues(
    observation: Mapping[str, Any], requirement: Mapping[str, Any],
    unit: Mapping[str, Any], document: Mapping[str, Any], arm: Mapping[str, Any],
) -> list[tuple[str, str]]:
    issues: list[tuple[str, str]] = []
    label = f"Observation {observation['observation_id']}"
    role = requirement["role"]
    model_class = document["model_class"]
    source = observation["ascertainment_source"]
    if model_class == "human":
        if source not in HUMAN_ASCERTAINMENT_SOURCES:
            issues.append(("d5_ascertainment_source_mismatch", f"{label} human D5 requires actual clinical/registry/biopsy/resection/autopsy ascertainment."))
            if source in {"scheduled_necropsy", "morbid_necropsy", "other_animal_pathology"}:
                issues.append(("human_animal_procedure_fabricated", f"{label} human D5 record cannot fabricate animal necropsy diagnostics."))
    elif model_class == "animal":
        if source not in ANIMAL_ASCERTAINMENT_SOURCES:
            issues.append(("d5_ascertainment_source_mismatch", f"{label} animal D5 requires actual animal pathology/clinical ascertainment."))
    elif source == "not_applicable":
        issues.append(("d5_ascertainment_source_mismatch", f"{label} D5 requires an actual ascertainment source."))
    required_organs = _required_pathology_organs(document)
    if role in D5_PATHOLOGY_ROLES:
        if observation["organ_tissue_id"] not in required_organs:
            issues.append(("d5_organ_tissue_scope_mismatch", f"{label} organ/tissue is outside required non-excluded pathology scope."))
    elif observation["organ_tissue_id"] is not None and observation["organ_tissue_id"] not in required_organs:
        issues.append(("d5_organ_tissue_scope_mismatch", f"{label} organ/tissue is outside required non-excluded pathology scope."))
    detection = observation["detection_status"]
    confirmation = observation["pathology_confirmation_status"]
    if role in D5_PATHOLOGY_ROLES and source not in PATHOLOGY_CAPABLE_SOURCES:
        issues.append(("d5_pathology_source_required", f"{label} D5 pathology role requires a pathology-capable source, not clinical/imaging/cytology alone."))
    elif confirmation in {"confirmed_positive", "confirmed_negative"} and source not in PATHOLOGY_CAPABLE_SOURCES:
        issues.append(("d5_pathology_source_required", f"{label} confirmed pathology (positive or negative) requires a pathology-capable source, not clinical/imaging/cytology alone."))
    if source in D5_TERMINAL_SOURCES:
        terminal_time = unit["terminal_time"]
        if terminal_time is None or not _exact_equals(observation["actual_time"], terminal_time):
            issues.append(("d5_terminal_binding_mismatch", f"{label} necropsy/autopsy source requires observation actual_time to match unit terminal_time."))
        elif source in {"autopsy", "morbid_necropsy"} and unit["terminal_disposition"] not in DEATH_DISPOSITIONS:
            issues.append(("d5_terminal_binding_mismatch", f"{label} {source} requires a death terminal disposition, not {unit['terminal_disposition']}."))
    if source in {"scheduled_necropsy", "morbid_necropsy"}:
        if unit["necropsied"] is not True or observation["unit_id"] not in arm["necropsied_unit_ids"]:
            issues.append(("d5_necropsy_binding_mismatch", f"{label} {source} requires unit necropsied=true and membership in the arm necropsied set."))
    if role == "pathology_taxonomy_and_review":
        if detection != "assessed":
            issues.append(("d5_review_detection_invalid", f"{label} pathology taxonomy/review role requires detection_status=assessed."))
        if (
            confirmation != "not_applicable" or observation["lesion_behaviour"] != "not_applicable"
            or observation["lesion_relation"] != "not_applicable"
            or observation["organism_incidence_status"] != "not_applicable"
            or observation["disease_temporality"] != "not_applicable"
            or observation["baseline_prevalence_status"] != "not_applicable"
        ):
            issues.append(("d5_review_metadata_mismatch", f"{label} pathology review role cannot carry lesion/incidence metadata."))
    elif role == "baseline_prevalent_neoplasia":
        if observation["disease_temporality"] != "baseline_prevalent":
            issues.append(("baseline_prevalence_incident_laundering", f"{label} baseline neoplasia must remain prevalent and never incident."))
        if observation["baseline_prevalence_status"] not in {"present", "absent"}:
            issues.append(("baseline_prevalence_incident_laundering", f"{label} baseline neoplasia requires present/absent prevalence."))
        if detection not in {"positive", "negative"}:
            issues.append(("d5_baseline_detection_invalid", f"{label} baseline neoplasia requires positive or negative detection."))
        expected_confirmation = "confirmed_positive" if detection == "positive" else "confirmed_negative"
        if confirmation != expected_confirmation:
            issues.append(("pathology_confirmation_mismatch", f"{label} baseline detection does not match pathology confirmation."))
        if detection == "positive":
            if observation["lesion_behaviour"] in D5_NON_NEOPLASTIC_OR_UNCLASSIFIED:
                issues.append(("d5_non_neoplastic_or_unclassified_not_neoplasia_positive", f"{label} hyperplasia/unclassified lesion cannot count as baseline neoplasia-positive."))
            if observation["baseline_prevalence_status"] != "present" or observation["lesion_behaviour"] not in D5_NEOPLASTIC_BEHAVIOURS or observation["lesion_relation"] not in {"primary", "new_primary"}:
                issues.append(("baseline_prevalence_incident_laundering", f"{label} baseline-positive neoplasia must remain prevalent with benign/borderline/malignant primary/new-primary lesion semantics."))
        elif observation["baseline_prevalence_status"] != "absent" or observation["lesion_behaviour"] not in D5_NEGATIVE_BEHAVIOURS or observation["lesion_relation"] != "not_applicable":
            issues.append(("baseline_prevalence_incident_laundering", f"{label} negative baseline neoplasia requires absent prevalence and not_applicable/hyperplasia/unclassified negative lesion fields."))
        if observation["organism_incidence_status"] != "not_applicable":
            issues.append(("baseline_prevalence_incident_laundering", f"{label} baseline prevalent neoplasia is not incident and cannot enter organism incidence."))
    elif role in {"incident_neoplasia_incidence", "organ_examined_incidence", "multiplicity_latency", "metastasis_and_cause"}:
        if role != "baseline_prevalent_neoplasia":
            temporality = observation["disease_temporality"]
            if temporality == "baseline_prevalent":
                issues.append(("baseline_prevalence_incident_laundering", f"{label} incident role cannot relabel baseline prevalent disease as incident."))
            elif temporality not in {"incident", "terminal_detected_unknown_onset"}:
                issues.append(("incident_temporality_invalid", f"{label} incident D5 role requires incident or terminal_detected_unknown_onset temporality."))
            if observation["baseline_prevalence_status"] != "absent":
                issues.append(("incident_disease_baseline_mismatch", f"{label} incident disease requires absent baseline prevalence."))
        if detection == "positive":
            if observation["lesion_behaviour"] in D5_NON_NEOPLASTIC_OR_UNCLASSIFIED:
                issues.append(("d5_non_neoplastic_or_unclassified_not_neoplasia_positive", f"{label} hyperplasia/unclassified lesion cannot count as pathology-confirmed neoplasia-positive incidence."))
            elif observation["lesion_behaviour"] == "not_applicable":
                issues.append(("d5_lesion_classification_missing", f"{label} positive lesion requires benign/borderline/malignant behaviour."))
        elif detection == "negative" and observation["lesion_behaviour"] not in D5_NEGATIVE_BEHAVIOURS:
            issues.append(("d5_lesion_classification_mismatch", f"{label} negative neoplasia allows only not_applicable/hyperplasia/unclassified behaviour."))
        expected_incidence = "positive" if detection == "positive" else "negative" if detection == "negative" else None
        if expected_incidence is not None and observation["organism_incidence_status"] != expected_incidence:
            issues.append(("organism_incidence_multiplicity_mismatch", f"{label} organism_incidence_status must agree with detection/incidence for every incident role."))
        if role == "organ_examined_incidence":
            if observation["organ_examined"] is None:
                issues.append(("missing_organ_not_negative", f"{label} organ_examined must be declared; a missing organ is not negative."))
            elif observation["organ_examined"] is False:
                if detection in {"positive", "negative", "observed_zero"} or confirmation == "confirmed_negative":
                    issues.append(("missing_organ_not_negative", f"{label} missing organ cannot be recorded as negative/positive or confirmed negative."))
                if observation["organism_incidence_status"] not in {"unknown", "not_assessed", "not_applicable"}:
                    issues.append(("missing_organ_not_negative", f"{label} missing organ cannot carry positive/negative organism incidence."))
            else:
                if detection not in {"positive", "negative"}:
                    issues.append(("d5_incidence_detection_invalid", f"{label} examined organ incidence requires positive or negative detection."))
                expected_confirmation = "confirmed_positive" if detection == "positive" else "confirmed_negative"
                if confirmation != expected_confirmation:
                    issues.append(("pathology_confirmation_mismatch", f"{label} organ incidence detection does not match pathology confirmation."))
                expected_incidence = "positive" if detection == "positive" else "negative"
                if observation["organism_incidence_status"] != expected_incidence:
                    issues.append(("organism_incidence_multiplicity_mismatch", f"{label} organism/organ incidence status does not match detection."))
                if detection == "positive" and (
                    observation["lesion_behaviour"] not in D5_NEOPLASTIC_BEHAVIOURS
                    or observation["lesion_relation"] == "not_applicable"
                ):
                    issues.append(("d5_lesion_classification_missing", f"{label} positive neoplasia requires benign/borderline/malignant behaviour and relation."))
                if detection == "negative" and (
                    observation["lesion_behaviour"] not in D5_NEGATIVE_BEHAVIOURS
                    or observation["lesion_relation"] != "not_applicable"
                ):
                    issues.append(("d5_lesion_classification_mismatch", f"{label} negative pathology requires non-neoplastic/unclassified/no-lesion fields."))
        elif role == "multiplicity_latency":
            if detection not in {"positive", "negative"}:
                issues.append(("d5_multiplicity_detection_invalid", f"{label} multiplicity/latency requires positive or negative detection."))
            multiplicity = observation["lesion_multiplicity"]
            if multiplicity is None:
                issues.append(("incidence_multiplicity_mismatch", f"{label} multiplicity/latency requires lesion_multiplicity."))
            elif detection == "positive" and multiplicity < 1:
                issues.append(("incidence_multiplicity_mismatch", f"{label} positive neoplasm requires multiplicity >= 1."))
            elif detection == "negative" and multiplicity != 0:
                issues.append(("incidence_multiplicity_mismatch", f"{label} negative neoplasm requires multiplicity 0."))
            latency = observation["latency_time"]
            if detection == "positive" and observation["disease_temporality"] == "incident":
                if latency is None:
                    issues.append(("multiplicity_latency_mismatch", f"{label} incident positive neoplasm requires latency_time."))
                elif latency > observation["actual_time"]:
                    issues.append(("latency_exceeds_observation_horizon", f"{label} latency exceeds the observation horizon."))
            elif detection == "positive" and observation["disease_temporality"] == "terminal_detected_unknown_onset":
                if latency is not None:
                    issues.append(("terminal_unknown_onset_latency_present", f"{label} terminal-detected unknown-onset neoplasm cannot claim incident latency."))
            elif detection == "negative" and latency is not None:
                issues.append(("multiplicity_latency_mismatch", f"{label} negative neoplasm requires null latency."))
        elif role == "metastasis_and_cause":
            if detection not in {"positive", "negative"}:
                issues.append(("d5_metastasis_detection_invalid", f"{label} metastasis/cause role requires positive or negative detection."))
            if observation["metastasis_present"] is None:
                issues.append(("d5_metastasis_status_missing", f"{label} metastasis/cause role requires metastasis_present boolean."))
            if observation["cause_attribution"] is None:
                issues.append(("d5_cause_attribution_missing", f"{label} metastasis/cause role requires cause_attribution."))
            relation = observation["lesion_relation"]
            if detection == "positive":
                if observation["metastasis_present"] is True and relation != "metastasis":
                    issues.append(("metastasis_relation_mismatch", f"{label} metastasis_present=true requires lesion_relation=metastasis."))
                if relation == "metastasis" and observation["metastasis_present"] is not True:
                    issues.append(("metastasis_relation_mismatch", f"{label} lesion_relation=metastasis requires metastasis_present=true."))
                if relation not in {"primary", "new_primary", "recurrence", "metastasis", "persistence"}:
                    issues.append(("d5_lesion_relation_missing", f"{label} positive neoplasm requires a typed primary/metastasis/recurrence/new-primary/persistence relation."))
            elif relation != "not_applicable" or observation["metastasis_present"] is not False:
                issues.append(("d5_metastasis_negative_mismatch", f"{label} negative neoplasm requires not_applicable relation and metastasis_present=false."))
        elif role == "incident_neoplasia_incidence":
            if detection not in {"positive", "negative"}:
                issues.append(("d5_incidence_detection_invalid", f"{label} incident neoplasia requires positive or negative detection."))
            expected_confirmation = "confirmed_positive" if detection == "positive" else "confirmed_negative"
            if confirmation != expected_confirmation:
                issues.append(("pathology_confirmation_mismatch", f"{label} incident detection does not match pathology confirmation."))
            expected_incidence = "positive" if detection == "positive" else "negative"
            if observation["organism_incidence_status"] != expected_incidence:
                issues.append(("organism_incidence_multiplicity_mismatch", f"{label} organism incidence does not match pathology detection."))
            if detection == "positive":
                if observation["lesion_behaviour"] not in D5_NEOPLASTIC_BEHAVIOURS or observation["lesion_relation"] not in {"primary", "new_primary", "recurrence", "metastasis", "persistence"}:
                    issues.append(("d5_lesion_classification_missing", f"{label} positive neoplasm requires benign/borderline/malignant behaviour and relation."))
            elif observation["lesion_behaviour"] not in D5_NEGATIVE_BEHAVIOURS or observation["lesion_relation"] != "not_applicable":
                issues.append(("d5_lesion_classification_mismatch", f"{label} negative neoplasm requires non-neoplastic/unclassified/no-lesion fields."))
    elif role == "terminal_disposition_ascertainment":
        if detection != "assessed":
            issues.append(("d5_terminal_detection_invalid", f"{label} terminal disposition ascertainment requires detection_status=assessed."))
        if observation["terminal_disposition_confirmed"] is not True:
            issues.append(("terminal_disposition_observation_mismatch", f"{label} terminal disposition must be confirmed."))
        if observation["terminal_disposition_observed"] != unit["terminal_disposition"]:
            issues.append(("terminal_disposition_observation_mismatch", f"{label} observed terminal disposition does not match unit disposition."))
    return issues


def _d6_persistence_unit_sets(
    cessation: Mapping[str, Any] | None,
) -> dict[str, frozenset[str]]:
    if cessation is None:
        return {}
    return {
        "vector": frozenset(cessation["vector_persistence"]["persistent_unit_ids"]),
        "edit": frozenset(cessation["edit_persistence"]["persistent_unit_ids"]),
        "lesion_clone": frozenset(cessation["lesion_clone_persistence"]["persistent_unit_ids"]),
    }


def _d6_expected_persistence_state(
    design_state: str, unit_id: str, persistent_unit_ids: frozenset[str], is_control: bool,
) -> str:
    if is_control:
        return "absent" if design_state in {"persistent", "absent", "cleared", "resolved"} else design_state
    if design_state == "persistent":
        return "persistent" if unit_id in persistent_unit_ids else "absent"
    return design_state


def _d6_measurement_issues(
    observation: Mapping[str, Any], requirement: Mapping[str, Any],
    cessation: Mapping[str, Any] | None, arm: Mapping[str, Any],
    persistent_unit_sets: Mapping[str, frozenset[str]],
) -> list[tuple[str, str]]:
    issues: list[tuple[str, str]] = []
    label = f"Observation {observation['observation_id']}"
    role = requirement["role"]
    if cessation is None:
        issues.append(("missing_cessation_design", f"{label} D6 observation requires a termination/cessation design."))
        return issues
    detection = observation["detection_status"]
    is_control = arm["exposure_group"] == "control"
    unit_id = observation["unit_id"]
    if role == "administration_cessation":
        if detection != "assessed":
            issues.append(("d6_cessation_detection_invalid", f"{label} administration cessation requires detection_status=assessed."))
        if observation["cessation_status_observed"] != "closed":
            issues.append(("d6_cessation_observation_mismatch", f"{label} administration cessation observation must record closed cessation."))
    elif role == "editor_and_vector_activity_clearance":
        if detection != "assessed":
            issues.append(("d6_clearance_detection_invalid", f"{label} activity clearance requires detection_status=assessed."))
        activity = cessation["activity_clearance"]
        expected_editor = "not_applicable" if is_control else activity["editor_state"]
        expected_vector = "not_applicable" if is_control else activity["vector_state"]
        if (
            observation["editor_activity_state"] != expected_editor
            or observation["vector_activity_state"] != expected_vector
        ):
            issues.append(("d6_activity_clearance_observation_mismatch", f"{label} editor/vector activity state does not match the cessation design for this arm."))
    elif role == "vector_genome_persistence":
        if detection != "assessed":
            issues.append(("d6_vector_persistence_detection_invalid", f"{label} vector persistence requires detection_status=assessed."))
        persistence = cessation["vector_persistence"]
        expected = _d6_expected_persistence_state(
            persistence["state"], unit_id, persistent_unit_sets["vector"], is_control
        )
        if observation["persistence_state"] != expected:
            issues.append(("d6_vector_persistence_observation_mismatch", f"{label} vector persistence state does not match the unit-specific cessation design."))
    elif role == "edit_persistence":
        if detection != "assessed":
            issues.append(("d6_edit_persistence_detection_invalid", f"{label} edit persistence requires detection_status=assessed."))
        persistence = cessation["edit_persistence"]
        expected = _d6_expected_persistence_state(
            persistence["state"], unit_id, persistent_unit_sets["edit"], is_control
        )
        if observation["persistence_state"] != expected:
            issues.append(("d6_edit_persistence_observation_mismatch", f"{label} edit persistence state does not match the unit-specific cessation design."))
        if observation["persistence_evidence_basis"] != "direct_edit":
            issues.append(("d6_edit_persistence_basis_mismatch", f"{label} edit persistence requires direct_edit evidence."))
    elif role == "lesion_clone_persistence":
        if detection != "assessed":
            issues.append(("d6_lesion_clone_persistence_detection_invalid", f"{label} lesion/clone persistence requires detection_status=assessed."))
        persistence = cessation["lesion_clone_persistence"]
        expected_clone = _d6_expected_persistence_state(
            persistence["clone_state"], unit_id, persistent_unit_sets["lesion_clone"], is_control
        )
        expected_lesion = _d6_expected_persistence_state(
            persistence["lesion_state"], unit_id, persistent_unit_sets["lesion_clone"], is_control
        )
        if (
            observation["clone_persistence_state"] != expected_clone
            or observation["lesion_persistence_state"] != expected_lesion
        ):
            issues.append(("d6_lesion_clone_persistence_observation_mismatch", f"{label} clone/lesion persistence state does not match the unit-specific cessation design."))
        clone_persistent = observation["clone_persistence_state"] == "persistent"
        lesion_persistent = observation["lesion_persistence_state"] == "persistent"
        if clone_persistent and lesion_persistent:
            required_basis = "direct_clone_lesion_persistence"
        elif clone_persistent:
            required_basis = "direct_clone_persistence"
        elif lesion_persistent:
            required_basis = "direct_lesion_persistence"
        else:
            required_basis = "direct_clone_lesion_persistence"
        if observation["persistence_evidence_basis"] != required_basis:
            issues.append((
                "d6_lesion_clone_persistence_basis_mismatch",
                f"{label} lesion/clone persistence evidence basis must match the persistent clone/lesion states ({required_basis}).",
            ))
    elif role == "late_surveillance_ascertainment":
        risk_status = observation["late_unit_risk_status"]
        event_type = observation["late_event_type"]
        if risk_status == "not_applicable":
            issues.append(("d6_late_risk_status_not_applicable", f"{label} late surveillance requires an explicit unit risk status."))
        elif risk_status == "at_risk":
            if event_type in {"new_primary", "recurrence", "metastasis", "persistence", "progression"}:
                if detection != "positive":
                    issues.append(("late_event_detection_mismatch", f"{label} positive late event requires positive detection."))
            elif event_type == "none":
                if detection not in {"negative", "observed_zero"}:
                    issues.append(("late_event_detection_mismatch", f"{label} no late event requires negative or observed_zero detection."))
            else:
                issues.append(("late_event_detection_mismatch", f"{label} at-risk late surveillance requires a typed event or none."))
        else:
            if detection not in {"not_applicable", "negative", "observed_zero"}:
                issues.append(("late_event_detection_mismatch", f"{label} non-at-risk late status cannot claim a positive late event."))
            if event_type not in {"none", "not_applicable", "unknown"}:
                issues.append(("late_event_detection_mismatch", f"{label} non-at-risk late status cannot claim an incident late event."))
        linkage = observation["index_linkage_status"]
        linkage_id = observation["index_linkage_id"]
        if event_type in D6_INDEX_LINKED_EVENTS and linkage not in {"linked", "indeterminate"}:
            issues.append(("late_event_index_linkage_missing", f"{label} recurrence/metastasis/persistence/progression requires index linkage or indeterminate status."))
        if linkage == "linked" and linkage_id is None:
            issues.append(("late_event_index_linkage_missing", f"{label} linked late event requires an index_linkage_id."))
    return issues


def _measurement_issues(
    observation: Mapping[str, Any], assay: Mapping[str, Any], requirement: Mapping[str, Any],
    arm: Mapping[str, Any], unit: Mapping[str, Any], document: Mapping[str, Any],
    persistence_unit_sets: Mapping[str, frozenset[str]],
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
    schedule_entry = {"time": observation["scheduled_time"], "phase": observation["phase"]}
    schedule_match = schedule_entry in requirement["schedule"]
    if not schedule_match:
        issues.append(("schedule_mismatch", f"{label} scheduled_time/phase does not exactly match its prespecified schedule."))
    allowed_early_terminal = (
        observation["actual_time"] == unit["terminal_time"]
        and unit["terminal_disposition"] != "survived_to_horizon"
        and observation["actual_time"] <= observation["scheduled_time"]
        and (
            (requirement["domain"] == D6 and requirement["role"] == "late_surveillance_ascertainment"
             and observation["late_unit_risk_status"] not in {"at_risk", "not_applicable"})
            or (requirement["domain"] == D5 and requirement["role"] == "terminal_disposition_ascertainment")
        )
    )
    if schedule_match and not allowed_early_terminal and observation["actual_time"] != observation["scheduled_time"]:
        issues.append(("schedule_mismatch", f"{label} actual_time does not exactly match its prespecified schedule."))
    if status != "measured":
        if not observation["status_reason"]:
            issues.append(("missing_status_reason", f"{label} missing/unknown record requires a native reason."))
        if detection != "unknown" or value is not None or text is not None:
            issues.append(("nonmeasured_value_laundering", f"{label} nonmeasured/unknown record requires null measurements and detection_status=unknown."))
        return issues
    if detection == "unknown":
        issues.append(("measured_detection_unknown", f"{label} measured record requires explicit detection semantics."))
        return issues
    if assay["quantitative"]:
        if detection not in {"positive", "negative", "observed_zero", "below_lod", "below_loq"}:
            issues.append(("invalid_detection_status", f"{label} quantitative measured detection status {detection} is invalid."))
            return issues
        if detection == "positive":
            if value is None or value <= 0:
                issues.append(("invalid_positive", f"{label} positive detection requires a positive native value."))
            elif assay["lod"] is not None and value < assay["lod"]:
                issues.append(("positive_below_bound", f"{label} positive value is below assay LOD."))
        elif detection == "negative":
            if value is not None:
                issues.append(("invalid_qualitative_value", f"{label} quantitative negative detection requires null native_value."))
            if not text:
                issues.append(("missing_native_text", f"{label} measured negative record requires native_text."))
        elif detection == "observed_zero":
            if value != 0:
                issues.append(("invalid_observed_zero", f"{label} observed_zero requires exact numeric zero."))
            if assay["lod"] is None or not assay["sensitivity_declared"]:
                issues.append(("observed_zero_unqualified", f"{label} observed_zero requires declared assay sensitivity and a numeric LOD."))
        elif detection == "below_lod":
            if value is not None or assay["lod"] is None or not assay["sensitivity_declared"]:
                issues.append(("invalid_bound_result", f"{label} below_lod requires null value, sensitivity, and a bound LOD."))
        elif detection == "below_loq":
            if value is not None or assay["loq"] is None:
                issues.append(("invalid_bound_result", f"{label} below_loq requires null value and a bound LOQ."))
    else:
        if detection not in {"positive", "negative", "assessed", "not_applicable"}:
            issues.append(("invalid_detection_status", f"{label} nonquantitative measured detection status {detection} is invalid."))
            return issues
        if value is not None:
            issues.append(("invalid_qualitative_value", f"{label} nonquantitative measured record requires null native_value."))
        if not text:
            issues.append(("missing_native_text", f"{label} nonquantitative measured record requires native_text."))
    domain = requirement["domain"]
    if domain == D1:
        issues.extend(_d1_measurement_issues(observation, requirement, arm, document))
    elif domain == D2:
        issues.extend(_d2_measurement_issues(observation, assay, requirement))
    elif domain == D3:
        issues.extend(_d3_measurement_issues(observation, assay, requirement, document))
    elif domain == D4:
        issues.extend(_d4_measurement_issues(observation, assay, requirement))
    elif domain == D5:
        issues.extend(_d5_measurement_issues(observation, requirement, unit, document, arm))
    elif domain == D6:
        issues.extend(_d6_measurement_issues(
            observation, requirement, document["cessation_design"], arm, persistence_unit_sets
        ))
    return issues


def _observation_issues(
    observation: Mapping[str, Any], requirement: Mapping[str, Any], assay: Mapping[str, Any],
    arm: Mapping[str, Any], unit: Mapping[str, Any], document: Mapping[str, Any],
    persistence_unit_sets: Mapping[str, frozenset[str]],
) -> list[tuple[str, str]]:
    issues: list[tuple[str, str]] = []
    label = f"Observation {observation['observation_id']}"
    if not _provenance_is_measured(observation) or not observation["direct_empirical"] or not observation["direct_measurement"]:
        issues.append(("nonmeasured_or_indirect_record", f"{label} lacks direct measured provenance/flags."))
    if observation["unit_id"] not in arm["analyzed_unit_ids"]:
        issues.append(("observation_unit_not_analyzed", f"{label} unit {observation['unit_id']} is not in arm {arm['arm_id']} analyzed set."))
    if unit["terminal_time"] is not None and unit["terminal_disposition"] != "survived_to_horizon" and observation["actual_time"] > unit["terminal_time"]:
        issues.append(("observation_after_terminal_disposition", f"{label} occurs after unit terminal disposition time."))
    issues.extend(_measurement_issues(
        observation, assay, requirement, arm, unit, document, persistence_unit_sets
    ))
    return issues


def _add_context_provenance_issues(
    document: Mapping[str, Any], registries: Mapping[str, Any], issues: _Issues,
) -> None:
    records: list[tuple[str, Any]] = [
        ("dataset", document["provenance"]),
        ("index_exposure", registries["index_exposure"]["provenance"]),
        ("design_reporting", registries["design_reporting"]["provenance"]),
    ]
    for key, component in registries["index_exposure"]["component_set"].items():
        records.append((f"index_exposure.component_set.{key}", component["provenance"]))
    if registries["observational_design"] is not None:
        records.append(("observational_design", registries["observational_design"]["provenance"]))
    if registries["cessation_design"] is not None:
        records.append(("cessation_design", registries["cessation_design"]["provenance"]))
    for name, key in (
        ("strata", "stratum_id"), ("arms", "arm_id"), ("assignment_components", "component_id"), ("units", "unit_id"),
    ):
        for record in registries[name]:
            records.append((f"{name}.{record[key]}", record["provenance"]))
    for label, record in records:
        if record.get("record_kind") != "measured":
            issues.add(
                "nonmeasured_provenance",
                f"{label} provenance is not measured; declared measured evidence cannot be laundered.",
            )


def _add_design_reporting_issues(registries: Mapping[str, Any], issues: _Issues) -> None:
    report = registries["design_reporting"]
    if not _provenance_is_measured(report):
        issues.add("design_reporting_provenance_not_measured", "Design/reporting inventory provenance is not measured.")
    if report["sample_size_rationale_status"] != "declared_complete":
        issues.add("missing_sample_size_rationale", "Sample-size rationale is incomplete; independent-unit floor is never power.")
    if report["allocation_reporting_status"] != "declared_complete":
        issues.add("missing_allocation_reporting", "Allocation/exclusion/terminal reporting is incomplete.")
    if report["blinding_reporting_status"] != "declared_complete":
        issues.add("missing_blinding_reporting", "Pathology/outcome review reporting is incomplete.")


def _add_observational_issues(registries: Mapping[str, Any], issues: _Issues) -> None:
    observation = registries["observational_design"]
    if observation is None:
        return
    if observation["new_user_or_incident"]:
        if observation["exposure_user_status"] != "new_user":
            issues.add("observational_user_status_mismatch", "Incident/new-user design requires exposure_user_status=new_user.")
        if observation["design_type"] in INCIDENT_EXPLICIT_NON_INCIDENT_DESIGNS:
            issues.add(
                "observational_new_user_design_contradiction",
                f"Observational design_type {observation['design_type']} is explicitly non-incident and cannot claim new_user_or_incident=true.",
            )
    else:
        if observation["design_type"] in NEW_USER_DESIGN_TYPES:
            issues.add("observational_new_user_design_contradiction", "Incident/new-user design type contradicts new_user_or_incident=false.")
        if observation["exposure_user_status"] == "new_user":
            issues.add("observational_user_status_mismatch", "new_user_or_incident=false contradicts exposure_user_status=new_user.")
        if observation["exposure_user_status"] not in {"prevalent_user", "mixed"}:
            issues.add("observational_user_status_mismatch", "Non-incident observational design requires explicit prevalent_user or mixed status.")
    if not observation["time_zero_aligned"]:
        issues.add("observational_time_zero_not_aligned", "Human observational design requires aligned time zero for index and comparator.")
    if not observation["followup_aligned"]:
        issues.add("observational_followup_not_aligned", "Human observational design requires aligned follow-up for index and comparator.")
    if not observation["confounding_control_assessed"] or not observation["confounding_method"].strip():
        issues.add("observational_confounding_not_handled", "Human observational design requires confounding-control fields/method.")
    if not observation["immortal_time_bias_handled"] or not observation["immortal_time_method"].strip():
        issues.add("observational_immortal_time_not_handled", "Human observational design requires immortal-time-bias handling fields/method.")
    if not observation["comparator_definition"].strip() or not observation["index_definition"].strip():
        issues.add("observational_comparator_index_missing", "Human observational design requires comparator and index definitions.")
    if not observation["calendar_time_handling"].strip():
        issues.add("observational_calendar_time_missing", "Human observational design requires calendar-time handling.")
    for arm in registries["arms"]:
        if arm["allocation_basis"] == "observed_exposure" and arm["allocation_blinding_declared"]:
            issues.add(
                "observational_allocation_blinding_declared",
                f"Arm {_compact_diagnostic_token(arm['arm_id'])} uses observed_exposure and cannot declare allocation blinding.",
            )
        if (
            arm["exposure_group"] == "control"
            and arm["control_kind"] == "unexposed_reference"
            and arm["dosed_unit_ids"]
        ):
            issues.add(
                "observational_unexposed_reference_dosed",
                f"Unexposed reference arm {_compact_diagnostic_token(arm['arm_id'])} cannot list dosed units "
                f"{_compact_diagnostic_collection(arm['dosed_unit_ids'])}.",
            )


def _independence_accounting(registries: Mapping[str, Any], budget: _WorkBudget) -> dict[str, Any]:
    units = _index_records(registries["units"], "unit_id")
    components = _index_records(registries["assignment_components"], "component_id")
    work = 0
    for unit in registries["units"]:
        work += 1 + len(unit["assignment_component_ids"])
    for arm in registries["arms"]:
        component_incidences = sum(len(units[unit_id]["assignment_component_ids"]) for unit_id in arm["allocated_unit_ids"])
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
            "unit_cluster_ids": {
                unit_id: mapping.get(unit_id, f"cluster:{unit_id}")
                for unit_id in sorted(set(allocated) | set(arm["analyzed_unit_ids"]))
            },
            "independent_unit_floor": 2,
            "completeness_floor_is_not_power": True,
        })
    return {"by_arm": by_arm, "cluster_by_arm": {row["arm_id"]: row["unit_cluster_ids"] for row in by_arm}, "graph_work_charged": work}


def _allocation_conservation_row(
    arm: Mapping[str, Any], units: Mapping[str, Mapping[str, Any]], cessation: Mapping[str, Any] | None,
) -> dict[str, Any]:
    enrolled = set(arm["enrolled_unit_ids"])
    allocated = set(arm["allocated_unit_ids"])
    dosed = set(arm["dosed_unit_ids"])
    examined = set(arm["examined_unit_ids"])
    necropsied = set(arm["necropsied_unit_ids"])
    excluded_ids = {item["unit_id"] for item in arm["exclusions"]}
    analyzed = set(arm["analyzed_unit_ids"])
    unknown = set(arm["unknown_analysis_unit_ids"])
    not_allocated = sorted(enrolled - allocated)
    excluded_subset = excluded_ids <= allocated
    analyzed_subset = analyzed <= allocated - excluded_ids
    unknown_subset = unknown <= allocated - excluded_ids - analyzed
    disjoint = not (analyzed & excluded_ids) and not (analyzed & unknown) and not (excluded_ids & unknown)
    partition = excluded_subset and analyzed_subset and unknown_subset and disjoint and analyzed | excluded_ids | unknown == allocated
    dosed_subset = dosed <= allocated
    examined_subset = examined <= allocated
    analyzed_examined = analyzed <= examined
    necropsy_subset = necropsied <= examined
    index_dosed = arm["exposure_group"] != "index_exposure" or analyzed <= dosed
    terminal_ids = {
        disposition: sorted(unit_id for unit_id in allocated if units[unit_id]["terminal_disposition"] == disposition)
        for disposition in sorted(TERMINAL_DISPOSITIONS)
    }
    cessation_time = None if cessation is None else cessation["administration_cessation_time"]
    death_ids = sorted(
        unit_id for unit_id in allocated if units[unit_id]["terminal_disposition"] in DEATH_DISPOSITIONS
    )
    pre_cessation_deaths = sorted(
        unit_id for unit_id in death_ids
        if cessation_time is not None and units[unit_id]["terminal_time"] is not None
        and units[unit_id]["terminal_time"] < cessation_time
    )
    post_cessation_deaths = sorted(
        unit_id for unit_id in death_ids
        if cessation_time is not None and units[unit_id]["terminal_time"] is not None
        and units[unit_id]["terminal_time"] >= cessation_time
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
        "dosed_unit_ids": sorted(dosed),
        "dosed_n": len(dosed),
        "examined_unit_ids": sorted(examined),
        "examined_n": len(examined),
        "necropsied_unit_ids": sorted(necropsied),
        "necropsied_n": len(necropsied),
        "excluded_entries": arm["exclusions"],
        "excluded_unit_ids": sorted(excluded_ids),
        "excluded_n": len(excluded_ids),
        "analyzed_unit_ids": sorted(analyzed),
        "analyzed_n": len(analyzed),
        "unknown_analysis_unit_ids": sorted(unknown),
        "unknown_analysis_n": len(unknown),
        "allocation_partition_conservation": partition,
        "dosed_subset_conservation": dosed_subset,
        "examined_subset_conservation": examined_subset,
        "analyzed_examined_conservation": analyzed_examined,
        "necropsy_subset_conservation": necropsy_subset,
        "index_analyzed_dosed_conservation": index_dosed,
        "enrollment_allocation_conservation": enrolled == allocated,
        "terminal_disposition_ids": terminal_ids,
        "terminal_disposition_counts": {disposition: len(terminal_ids[disposition]) for disposition in sorted(TERMINAL_DISPOSITIONS)},
        "death_unit_ids": death_ids,
        "pre_cessation_death_unit_ids": pre_cessation_deaths,
        "post_cessation_death_unit_ids": post_cessation_deaths,
        "lost_to_followup_unit_ids": terminal_ids["lost_to_followup"],
        "withdrawn_unit_ids": terminal_ids["withdrawn"],
        "unknown_terminal_unit_ids": terminal_ids["unknown"],
        "terminal_time_missing_unit_ids": sorted(
            unit_id for unit_id in allocated
            if units[unit_id]["terminal_disposition"] in REQUIRING_TERMINAL_TIME and units[unit_id]["terminal_time"] is None
        ),
        "necropsied_true_unit_ids": sorted(unit_id for unit_id in allocated if units[unit_id]["necropsied"] is True),
    }


def _add_allocation_issues(
    arm: Mapping[str, Any], units: Mapping[str, Mapping[str, Any]], independence: Mapping[str, Any],
    cessation: Mapping[str, Any] | None, issues: _Issues,
) -> None:
    row = _allocation_conservation_row(arm, units, cessation)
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
    if not row["dosed_subset_conservation"] or not row["examined_subset_conservation"] or not row["analyzed_examined_conservation"]:
        issues.add("dosed_examined_conservation", f"Arm {_compact_diagnostic_token(arm_id)} dosed/examined/analyzed sets are not conserved.")
    if not row["necropsy_subset_conservation"]:
        issues.add("necropsy_conservation", f"Arm {_compact_diagnostic_token(arm_id)} necropsied set is not a subset of examined units.")
    if not row["index_analyzed_dosed_conservation"]:
        issues.add(
            "index_analyzed_dosed_conservation",
            f"Index arm {_compact_diagnostic_token(arm_id)} analyzed units must be dosed; controls retain explicit exposure/dosing semantics.",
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
        if unit["terminal_disposition"] == "unknown":
            issues.add(
                "unknown_terminal_disposition",
                f"Arm {_compact_diagnostic_token(arm_id)} unit {_compact_diagnostic_token(unit_id)} has unknown terminal disposition.",
            )
        elif unit["terminal_disposition"] in REQUIRING_TERMINAL_TIME and unit["terminal_time"] is None:
            issues.add(
                "terminal_time_missing",
                f"Arm {_compact_diagnostic_token(arm_id)} unit {_compact_diagnostic_token(unit_id)} terminal disposition "
                f"{unit['terminal_disposition']} requires terminal_time.",
            )
        if not unit["assignment_component_ids"]:
            issues.add(
                "assignment_component_missing",
                f"Arm {_compact_diagnostic_token(arm_id)} unit {_compact_diagnostic_token(unit_id)} lacks assignment/cluster components.",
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


def _add_d1_d6_consistency_issues(registries: Mapping[str, Any], issues: _Issues) -> None:
    observations = registries["observations"]

    def persistent_d1(record: Mapping[str, Any]) -> bool:
        return record["detection_status"] == "positive" and record["persistence_state"] in {"present", "persistent"}

    grouped_observations: dict[tuple[str, str], dict[str, list[Mapping[str, Any]]]] = {
        key: {}
        for key in (
            (D1, "downstream_clone_lesion_persistence"),
            (D6, "lesion_clone_persistence"),
            (D1, "edit_persistence"),
            (D6, "edit_persistence"),
            (D1, "vector_genome_presence"),
            (D6, "vector_genome_persistence"),
            (D1, "editor_biological_activity"),
            (D1, "vector_biological_activity"),
            (D6, "editor_and_vector_activity_clearance"),
        )
    }
    for record in observations:
        grouped = grouped_observations.get((record["domain"], record["role"]))
        if grouped is not None:
            grouped.setdefault(record["unit_id"], []).append(record)

    def earliest_persistent_time(records: Sequence[Mapping[str, Any]]) -> Decimal | None:
        earliest: Decimal | None = None
        for record in records:
            if persistent_d1(record):
                time = record["scheduled_time"]
                if earliest is None or time < earliest:
                    earliest = time
        return earliest

    d1_downstream = grouped_observations[(D1, "downstream_clone_lesion_persistence")]
    d6_lesion = grouped_observations[(D6, "lesion_clone_persistence")]
    for unit_id, d6_list in sorted(d6_lesion.items()):
        d1_by_time: dict[Decimal, set[bool]] = {}
        earliest_downstream: Decimal | None = None
        for record in d1_downstream.get(unit_id, ()):
            time = record["scheduled_time"]
            persistent = persistent_d1(record)
            d1_by_time.setdefault(time, set()).add(persistent)
            if persistent and (earliest_downstream is None or time < earliest_downstream):
                earliest_downstream = time
        d6_records = sorted(d6_list, key=lambda record: record["scheduled_time"])
        for d6_record in d6_records:
            d6_time = d6_record["scheduled_time"]
            d6_persistent = (
                d6_record["clone_persistence_state"] == "persistent"
                or d6_record["lesion_persistence_state"] == "persistent"
            )
            same_time_states = d1_by_time.get(d6_time)
            if same_time_states is not None:
                if any(state != d6_persistent for state in same_time_states):
                    issues.add(
                        "d1_d6_persistence_mismatch",
                        f"D1 downstream clone/lesion persistence and D6 lesion/clone persistence disagree for unit "
                        f"{_compact_diagnostic_token(unit_id)} at time {_compact_diagnostic_decimal(d6_time)}.",
                    )
            elif d6_persistent and (earliest_downstream is None or earliest_downstream > d6_time):
                issues.add(
                    "d1_d6_persistence_mismatch",
                    f"D6 lesion/clone persistence is persistent for unit {_compact_diagnostic_token(unit_id)} at time "
                    f"{_compact_diagnostic_decimal(d6_time)} without prior/equal D1 downstream persistence.",
                )

    d1_edit = grouped_observations[(D1, "edit_persistence")]
    d6_edit = grouped_observations[(D6, "edit_persistence")]
    for unit_id, d6_records in sorted(d6_edit.items()):
        earliest_edit = earliest_persistent_time(d1_edit.get(unit_id, ()))
        for d6_record in d6_records:
            d6_time = d6_record["scheduled_time"]
            if d6_record["persistence_state"] == "persistent" and (
                earliest_edit is None or earliest_edit > d6_time
            ):
                issues.add(
                    "d1_d6_edit_persistence_mismatch",
                    f"D6 edit persistence is persistent for unit {_compact_diagnostic_token(unit_id)} at time "
                    f"{_compact_diagnostic_decimal(d6_time)} without prior/equal D1 edit persistence.",
                )

    d1_vector_genome = grouped_observations[(D1, "vector_genome_presence")]
    d6_vector_persist = grouped_observations[(D6, "vector_genome_persistence")]
    for unit_id, d6_records in sorted(d6_vector_persist.items()):
        earliest_vector = earliest_persistent_time(d1_vector_genome.get(unit_id, ()))
        for d6_record in d6_records:
            d6_time = d6_record["scheduled_time"]
            if d6_record["persistence_state"] == "persistent" and (
                earliest_vector is None or earliest_vector > d6_time
            ):
                issues.add(
                    "d1_d6_vector_persistence_mismatch",
                    f"D6 vector persistence is persistent for unit {_compact_diagnostic_token(unit_id)} at time "
                    f"{_compact_diagnostic_decimal(d6_time)} while D1 vector genome presence was not positive/present at or before it.",
                )

    d1_editor_activity = grouped_observations[(D1, "editor_biological_activity")]
    d1_vector_activity = grouped_observations[(D1, "vector_biological_activity")]
    d6_activity = grouped_observations[(D6, "editor_and_vector_activity_clearance")]
    for unit_id, records in sorted(d6_activity.items()):
        editor_earliest = earliest_persistent_time(d1_editor_activity.get(unit_id, ()))
        vector_earliest = earliest_persistent_time(d1_vector_activity.get(unit_id, ()))
        for record in records:
            record_time = record["scheduled_time"]
            if record["editor_activity_state"] in {"persistent", "ceased"}:
                if editor_earliest is None or editor_earliest > record_time:
                    issues.add(
                        "d1_d6_activity_state_mismatch",
                        f"D6 editor activity is {record['editor_activity_state']} for unit "
                        f"{_compact_diagnostic_token(unit_id)} without prior/equal D1 editor biological activity presence.",
                    )
            if record["vector_activity_state"] in {"persistent", "ceased"}:
                if vector_earliest is None or vector_earliest > record_time:
                    issues.add(
                        "d1_d6_activity_state_mismatch",
                        f"D6 vector activity is {record['vector_activity_state']} for unit "
                        f"{_compact_diagnostic_token(unit_id)} without prior/equal D1 vector biological activity presence.",
                    )


def _add_d1_specific_issues(
    document: Mapping[str, Any], registries: Mapping[str, Any], independence_by_arm: Mapping[str, Mapping[str, Any]],
    budget: _WorkBudget, issues: _Issues,
) -> None:
    arms = registries["arms"]
    strata = registries["strata"]
    units = _index_records(registries["units"], "unit_id")
    if not strata or not arms:
        issues.add("no_declared_native_arms_or_strata", "D1 requires declared native strata and arms; empty structure cannot establish exposure evidence.")
        return
    _add_design_reporting_issues(registries, issues)
    control_scope = document["research_scope"]["control_scope"]
    if not any(entry["required"] for entry in control_scope.values()):
        issues.add("control_scope_requires_control", "At least one control kind must be prospectively declared required by the component/control scope.")
    for stratum in strata:
        stratum_id = stratum["stratum_id"]
        stratum_arms = [arm for arm in arms if arm["stratum_id"] == stratum_id]
        if not any(arm["exposure_group"] == "index_exposure" for arm in stratum_arms):
            issues.add(
                "required_index_exposure_arm_missing",
                f"Stratum {_compact_diagnostic_token(stratum_id)} lacks an index_exposure arm.",
            )
        for arm in stratum_arms:
            if arm["exposure_group"] == "control":
                kind = arm["control_kind"]
                if kind not in control_scope:
                    issues.add(
                        "undeclared_control_kind",
                        f"Control arm {_compact_diagnostic_token(arm['arm_id'])} kind {kind} is not declared in research_scope.control_scope.",
                    )
        present_control_kinds = {arm["control_kind"] for arm in stratum_arms if arm["exposure_group"] == "control"}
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
        _add_allocation_issues(arm, units, arm_ind, registries["cessation_design"], issues)
    _add_cross_arm_alias_issues(registries, budget, issues)
    _add_d1_d6_consistency_issues(registries, issues)
    if document["design_class"] == "human_observational":
        _add_observational_issues(registries, issues)


def _add_d2_specific_issues(
    document: Mapping[str, Any], registries: Mapping[str, Any], issues: _Issues,
) -> None:
    classes = document["research_scope"]["d2_structural_classes"]
    required_fixed = [name for name in D2_STRUCTURAL_CLASSES if classes[name]["required"]]
    if not required_fixed:
        issues.add("d2_fixed_structural_class_missing", "D2 requires at least one mechanism/vector/multiplex/tissue-triggered fixed structural class; the core domain cannot be erased globally.")
    component_types = {component["component_type"] for component in document["index_exposure"]["component_set"].values()}
    for class_name in required_fixed:
        trigger = classes[class_name]["trigger"]
        if trigger == "multiplex" and not document["index_exposure"]["multiplex"]:
            issues.add("d2_multiplex_trigger_mismatch", f"D2 class {class_name} is multiplex-triggered but index_exposure.multiplex is false.")
        if trigger == "vector" and "vector" not in component_types:
            issues.add("d2_vector_trigger_mismatch", f"D2 class {class_name} is vector-triggered but no vector component is declared.")
    event_locations: dict[str, set[tuple[str, str, str]]] = {}
    event_unit_classes: dict[tuple[str, str, str, str], set[str]] = {}
    event_slots: dict[tuple[str, str, str, str, Decimal], set[tuple[str, str]]] = {}
    for observation in registries["observations"]:
        if observation["domain"] != D2 or observation["event_id"] is None:
            continue
        location = (observation["arm_id"], observation["stratum_id"], observation["unit_id"])
        event_locations.setdefault(observation["event_id"], set()).add(location)
        event_unit_classes.setdefault((observation["event_id"], *location), set()).add(
            observation["structural_event_class"]
        )
        event_slots.setdefault(
            (observation["event_id"], *location, observation["scheduled_time"]), set()
        ).add((observation["structural_event_class"], observation["role"]))
    for event_id, locations in sorted(event_locations.items()):
        if len(locations) > 1:
            issues.add(
                "d2_event_identity_reused_across_units",
                f"D2 event identity {_compact_diagnostic_token(event_id)} is reused across independent units/arms "
                f"{_compact_diagnostic_collection(locations)}; only same-unit longitudinal semantics may share it.",
            )
    for key, classes_at_unit in sorted(event_unit_classes.items()):
        if len(classes_at_unit) > 1:
            issues.add(
                "d2_event_identity_class_role_conflict",
                f"D2 event identity {_compact_diagnostic_token(key[0])} changes structural class "
                f"{_compact_diagnostic_collection(classes_at_unit)} within unit {_compact_diagnostic_token(key[3])}.",
            )
    for key, slots in sorted(event_slots.items()):
        if len(slots) > 1:
            issues.add(
                "d2_event_identity_class_role_conflict",
                f"D2 event identity {_compact_diagnostic_token(key[0])} represents multiple classes/roles "
                f"{_compact_diagnostic_collection(slots)} at unit/time "
                f"{_compact_diagnostic_token(key[3])}/{_compact_diagnostic_decimal(key[4])}.",
            )


def _add_d3_specific_issues(
    document: Mapping[str, Any], registries: Mapping[str, Any], issues: _Issues,
) -> None:
    if document["model_class"] == "human" and not document["research_scope"]["variant_nomination_scope"]["human_variant_aware"]:
        issues.add("human_variant_aware_nomination_missing", "Human D3 records require human variant-aware nomination with a versioned database.")
    d2_events = {
        observation["event_id"] for observation in registries["observations"]
        if observation["domain"] == D2 and observation["role"] != D2_DAMAGE_MARKER_ROLE and observation["event_id"] is not None
    }
    d3_events = {
        observation["event_id"] for observation in registries["observations"]
        if observation["domain"] == D3 and observation["event_id"] is not None
    }
    double_counted = d2_events & d3_events
    if double_counted:
        issues.add(
            "d2_d3_event_double_count",
            f"Event identities {_compact_diagnostic_collection(double_counted)} are double-counted across D2 and D3.",
        )
    event_locations: dict[str, set[tuple[str, str, str]]] = {}
    event_unit_classes: dict[tuple[str, str, str, str], set[str]] = {}
    event_slots: dict[tuple[str, str, str, str, Decimal], set[tuple[str, str]]] = {}
    for observation in registries["observations"]:
        if observation["domain"] != D3 or observation["event_id"] is None:
            continue
        location = (observation["arm_id"], observation["stratum_id"], observation["unit_id"])
        event_locations.setdefault(observation["event_id"], set()).add(location)
        event_unit_classes.setdefault((observation["event_id"], *location), set()).add(observation["lesion_class"])
        event_slots.setdefault(
            (observation["event_id"], *location, observation["scheduled_time"]), set()
        ).add((observation["lesion_class"], observation["role"]))
    for event_id, locations in sorted(event_locations.items()):
        if len(locations) > 1:
            issues.add(
                "d3_event_identity_reused_across_units",
                f"D3 event identity {_compact_diagnostic_token(event_id)} is reused across independent units/arms "
                f"{_compact_diagnostic_collection(locations)}; only same-unit longitudinal semantics may share it.",
            )
    for key, classes_at_unit in sorted(event_unit_classes.items()):
        if len(classes_at_unit) > 1:
            issues.add(
                "d3_event_identity_class_role_conflict",
                f"D3 event identity {_compact_diagnostic_token(key[0])} changes lesion class "
                f"{_compact_diagnostic_collection(classes_at_unit)} within unit {_compact_diagnostic_token(key[3])}.",
            )
    for key, slots in sorted(event_slots.items()):
        if len(slots) > 1:
            issues.add(
                "d3_event_identity_class_role_conflict",
                f"D3 event identity {_compact_diagnostic_token(key[0])} represents multiple classes/roles "
                f"{_compact_diagnostic_collection(slots)} at unit/time "
                f"{_compact_diagnostic_token(key[3])}/{_compact_diagnostic_decimal(key[4])}.",
            )


def _add_d4_specific_issues(registries: Mapping[str, Any], issues: _Issues) -> None:
    observations_by_requirement: dict[str, list[Mapping[str, Any]]] = {}
    clone_locations: dict[str, set[tuple[str, str, str]]] = {}
    for observation in registries["observations"]:
        if observation["domain"] == D4:
            observations_by_requirement.setdefault(observation["requirement_id"], []).append(observation)
            if observation["clone_id"] is not None:
                clone_locations.setdefault(observation["clone_id"], set()).add(
                    (observation["arm_id"], observation["stratum_id"], observation["unit_id"])
                )
    for clone_id, locations in sorted(clone_locations.items()):
        if len(locations) > 1:
            issues.add(
                "d4_clone_identity_reused_across_units",
                f"D4 clone identity {_compact_diagnostic_token(clone_id)} is reused across independent units/arms "
                f"{_compact_diagnostic_collection(locations)}; only intentional same-unit longitudinal semantics may share it.",
            )
    for requirement in registries["requirements"]:
        if requirement["domain"] != D4 or requirement["role"] != "longitudinal_clone_expansion":
            continue
        arm = next(item for item in registries["arms"] if item["arm_id"] == requirement["arm_id"])
        records = observations_by_requirement.get(requirement["requirement_id"], [])
        requirement_id = requirement["requirement_id"]
        for unit_id in arm["analyzed_unit_ids"]:
            unit_records = sorted(
                (record for record in records if record["unit_id"] == unit_id),
                key=lambda record: record["scheduled_time"],
            )
            times = {record["scheduled_time"] for record in unit_records}
            if len(times) < 2:
                issues.add(
                    "expansion_requires_two_timepoints",
                    f"Requirement {_compact_diagnostic_token(requirement_id)} unit {_compact_diagnostic_token(unit_id)} clone expansion requires at least two comparable timepoints.",
                )
            if len(unit_records) < 2 or any(record["detection_status"] != "positive" for record in unit_records):
                issues.add(
                    "expansion_requires_two_positive_timepoints",
                    f"Requirement {_compact_diagnostic_token(requirement_id)} unit {_compact_diagnostic_token(unit_id)} expansion requires the same clone measured positive "
                    "at both comparable timepoints; threshold crossing/below-LOD baseline is insufficient.",
                )
            if len({record["clone_id"] for record in unit_records}) != 1:
                issues.add(
                    "expansion_clone_identity_mismatch",
                    f"Requirement {_compact_diagnostic_token(requirement_id)} unit {_compact_diagnostic_token(unit_id)} expansion timepoints do not share one stable clone identity.",
                )
            if len({record["tissue_region_id"] for record in unit_records}) != 1:
                issues.add(
                    "expansion_tissue_mismatch",
                    f"Requirement {_compact_diagnostic_token(requirement_id)} unit {_compact_diagnostic_token(unit_id)} expansion timepoints do not share one comparable tissue/region.",
                )
            if any(record["vaf"] is None or record["vaf"] <= 0 for record in unit_records):
                issues.add(
                    "expansion_vaf_missing",
                    f"Requirement {_compact_diagnostic_token(requirement_id)} unit {_compact_diagnostic_token(unit_id)} expansion requires positive measured VAF at both timepoints.",
                )
            elif len(unit_records) >= 2:
                vafs = [record["vaf"] for record in unit_records]
                if any(later <= earlier for earlier, later in zip(vafs, vafs[1:])):
                    issues.add(
                        "expansion_vaf_not_increasing",
                        f"Requirement {_compact_diagnostic_token(requirement_id)} unit {_compact_diagnostic_token(unit_id)} "
                        "expansion requires strictly increasing later VAF; equal/declining VAF is persistence/nonexpansion.",
                    )
            if len({record["clone_edited_state"] for record in unit_records}) > 1:
                issues.add(
                    "expansion_clone_edited_state_changed",
                    f"Requirement {_compact_diagnostic_token(requirement_id)} unit {_compact_diagnostic_token(unit_id)} expansion clone edited state changes across timepoints.",
                )
            if any(record["clone_identity_basis"] != "direct" for record in unit_records) or len(
                {record["clone_identity_basis"] for record in unit_records}
            ) > 1:
                issues.add(
                    "expansion_clone_identity_changed",
                    f"Requirement {_compact_diagnostic_token(requirement_id)} unit {_compact_diagnostic_token(unit_id)} expansion clone lineage identity is not direct/consistent across timepoints.",
                )


def _add_d5_d6_neoplasia_consistency_issues(
    registries: Mapping[str, Any], issues: _Issues,
) -> None:
    roles_by_requirement = {item["requirement_id"]: item["role"] for item in registries["requirements"]}
    d5_incident_roles = {"incident_neoplasia_incidence"}
    d5_positive_keys: dict[tuple[str, Decimal], set[str]] = {}
    for observation in registries["observations"]:
        if observation["domain"] != D5:
            continue
        role = roles_by_requirement[observation["requirement_id"]]
        if (
            role in d5_incident_roles
            and observation["detection_status"] == "positive"
            and observation["pathology_confirmation_status"] == "confirmed_positive"
            and observation["lesion_behaviour"] in D5_NEOPLASTIC_BEHAVIOURS
            and observation["organism_incidence_status"] == "positive"
            and observation["ascertainment_source"] in PATHOLOGY_CAPABLE_SOURCES
        ):
            key = (observation["unit_id"], observation["scheduled_time"])
            d5_positive_keys.setdefault(key, set()).add(observation["lesion_relation"])
    for observation in registries["observations"]:
        if observation["domain"] != D6 or observation["role"] != "late_surveillance_ascertainment":
            continue
        key = (observation["unit_id"], observation["scheduled_time"])
        event_type = observation["late_event_type"]
        if observation["detection_status"] == "positive" and event_type in D6_LATE_NEOPLASTIC_EVENTS:
            if key not in d5_positive_keys:
                issues.add(
                    "d6_late_neoplasm_confirmation_missing",
                    f"D6 late {event_type} positive event for unit {_compact_diagnostic_token(key[0])} "
                    f"at time {_compact_diagnostic_decimal(key[1])} lacks same-unit/time pathology-confirmed D5 neoplasia.",
                )
            else:
                allowed_relations = D6_EVENT_D5_RELATIONS.get(event_type, frozenset())
                if not d5_positive_keys[key].issubset(allowed_relations):
                    issues.add(
                        "d5_d6_neoplasia_mismatch",
                        f"D5 lesion_relation {_compact_diagnostic_collection(d5_positive_keys[key])} conflicts with D6 late event_type {event_type} "
                        f"for unit {_compact_diagnostic_token(key[0])} at time {_compact_diagnostic_decimal(key[1])}.",
                    )
        if key in d5_positive_keys and (
            observation["detection_status"] != "positive" or event_type not in D6_LATE_NEOPLASTIC_EVENTS
        ):
            issues.add(
                "d5_d6_neoplasia_mismatch",
                f"D5 pathology-confirmed neoplasia for unit {_compact_diagnostic_token(key[0])} "
                f"at time {_compact_diagnostic_decimal(key[1])} conflicts with D6 late {event_type} detection {observation['detection_status']}.",
            )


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
    if len(head_text) == 1:
        mantissa = head_text
    else:
        mantissa = f"{head_text[0]}.{head_text[1:]}"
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


def _d5_reason_key(key: tuple[str, str, Decimal]) -> str:
    arm_id, unit_id, scheduled_time = key
    return (
        f"({_compact_diagnostic_token(arm_id)}, "
        f"{_compact_diagnostic_token(unit_id)}, "
        f"{_compact_diagnostic_decimal(scheduled_time)})"
    )


def _add_d5_specific_issues(document: Mapping[str, Any], registries: Mapping[str, Any], issues: _Issues) -> None:
    scope = document["research_scope"]["pathology_scope"]
    if document["model_class"] == "human" and scope["taxonomy_system"] != "WHO_ICD-O":
        issues.add("d5_taxonomy_model_mismatch", "Human neoplasia pathology requires versioned WHO/ICD-O taxonomy.")
    if document["model_class"] == "animal" and scope["taxonomy_system"] != "INHAND":
        issues.add("d5_taxonomy_model_mismatch", "Animal neoplasia pathology requires versioned INHAND organ taxonomy.")
    if registries["observations"] and any(item["domain"] == D5 for item in registries["observations"]) and not scope["organ_tissue_ids"]:
        issues.add("d5_pathology_scope_empty", "Populated D5 pathology requires a declared nonempty organ/tissue scope.")
    required_organs = _required_pathology_organs(document)
    required_organ_set = frozenset(required_organs)
    if not required_organs:
        issues.add("d5_required_organ_scope_empty", "Pathology scope requires at least one non-excluded organ/tissue.")
    roles_by_requirement = {item["requirement_id"]: item["role"] for item in registries["requirements"]}
    arms_by_id = _index_records(registries["arms"], "arm_id")
    observed_organs_by_occurrence: dict[tuple[str, str, Decimal], set[str]] = {}
    organ_status_by_occurrence: dict[tuple[str, str, Decimal], dict[str, str]] = {}
    global_observations_by_occurrence: dict[tuple[str, str, Decimal], list[Mapping[str, Any]]] = {}
    for observation in registries["observations"]:
        if observation["domain"] != D5:
            continue
        role = roles_by_requirement[observation["requirement_id"]]
        key = (observation["arm_id"], observation["unit_id"], observation["scheduled_time"])
        if role == "organ_examined_incidence":
            observed_organs_by_occurrence.setdefault(key, set()).add(observation["organ_tissue_id"])
            organ_status_by_occurrence.setdefault(key, {})[observation["organ_tissue_id"]] = observation["detection_status"]
        elif role in {
            "incident_neoplasia_incidence", "multiplicity_latency", "metastasis_and_cause",
        }:
            global_observations_by_occurrence.setdefault(key, []).append(observation)
    sample_limit = DIAGNOSTIC_SAMPLE_LIMIT
    for requirement in registries["requirements"]:
        if requirement["domain"] != D5 or requirement["role"] != "organ_examined_incidence":
            continue
        arm = arms_by_id[requirement["arm_id"]]
        for unit_id in arm["analyzed_unit_ids"]:
            for entry in requirement["schedule"]:
                key = (requirement["arm_id"], unit_id, entry["time"])
                observed = observed_organs_by_occurrence.get(key, frozenset())
                missing = required_organ_set - observed
                extra = observed - required_organ_set
                if missing or extra:
                    missing_sample = [
                        _compact_diagnostic_token(organ)
                        for organ in heapq.nsmallest(sample_limit, missing)
                    ]
                    extra_sample = [
                        _compact_diagnostic_token(organ)
                        for organ in heapq.nsmallest(sample_limit, extra)
                    ]
                    issues.add(
                        "d5_organ_coverage_missing",
                        f"D5 organ_examined_incidence coverage at {_d5_reason_key(key)} must conserve every required organ ({len(required_organs)}); "
                        f"missing_n={len(missing)} missing_sample={missing_sample} "
                        f"extra_n={len(extra)} extra_sample={extra_sample}.",
                    )
    for key in sorted(organ_status_by_occurrence.keys() & global_observations_by_occurrence.keys(), key=lambda item: (item[0], item[1], item[2])):
        organ_statuses = organ_status_by_occurrence[key]
        has_positive_organ = any(status == "positive" for status in organ_statuses.values())
        all_organs_negative = all(
            organ_statuses.get(organ) == "negative" for organ in required_organs
        )
        for observation in global_observations_by_occurrence[key]:
            status = observation["detection_status"]
            if status == "positive" and not has_positive_organ:
                issues.add(
                    "d5_organ_aggregate_mismatch",
                    f"Global D5 role {observation['role']} is positive at {_d5_reason_key(key)} but no required examined organ is positive "
                    f"(organs={_compact_diagnostic_collection(organ_statuses.items())}).",
                )
            elif status == "negative" and not all_organs_negative:
                issues.add(
                    "d5_organ_aggregate_mismatch",
                    f"Global D5 role {observation['role']} is negative at {_d5_reason_key(key)} but not every required examined organ is negative "
                    f"(organs={_compact_diagnostic_collection(organ_statuses.items())}).",
                )
    grouped: dict[tuple[str, str, Decimal], list[Mapping[str, Any]]] = {}
    for observation in registries["observations"]:
        if observation["domain"] != D5:
            continue
        role = roles_by_requirement[observation["requirement_id"]]
        if role in {
            "pathology_taxonomy_and_review", "terminal_disposition_ascertainment",
            "baseline_prevalent_neoplasia", *D5_ORGAN_SPECIFIC_ROLES,
        }:
            continue
        grouped.setdefault((observation["arm_id"], observation["unit_id"], observation["scheduled_time"]), []).append(observation)
    for key, records in grouped.items():
        signatures = {
            (
                record["detection_status"], record["disease_temporality"], record["pathology_confirmation_status"],
                record["lesion_behaviour"], record["lesion_relation"],
            )
            for record in records
        }
        if len(signatures) > 1:
            issues.add("d5_cross_role_inconsistent", f"D5 pathology/incidence roles disagree at {_d5_reason_key(key)}.")
    _add_d5_d6_neoplasia_consistency_issues(registries, issues)


def _add_d6_specific_issues(
    document: Mapping[str, Any], registries: Mapping[str, Any], issues: _Issues,
) -> None:
    _add_d5_d6_neoplasia_consistency_issues(registries, issues)
    cessation = registries["cessation_design"]
    if cessation is None:
        issues.add(
            "missing_cessation_design",
            "D6 requires an explicit cessation_design; single administration or permanent editing never exempts late surveillance.",
        )
        return
    units = _index_records(registries["units"], "unit_id")
    maximum = document["maximum_followup"]
    last_admin = document["index_exposure"]["administration_times"][-1]
    if not _provenance_is_measured(cessation):
        issues.add("nonmeasured_provenance", "Cessation design provenance is not measured.")
    if cessation["administration_cessation_status"] != "closed":
        issues.add("cessation_not_closed", f"Administration cessation status is {cessation['administration_cessation_status']}; actual cessation is required.")
    cessation_time = cessation["administration_cessation_time"]
    if cessation_time is None or cessation_time <= last_admin:
        issues.add("cessation_time_invalid", "D6 requires an exact administration cessation time after the last administration.")
    activity = cessation["activity_clearance"]
    for key in ("editor", "vector"):
        state = activity[f"{key}_state"]
        when = activity[f"{key}_clearance_time"]
        if state == "ceased":
            if when is None or when <= last_admin or when > maximum:
                issues.add("activity_clearance_time_invalid", f"{key} ceased activity requires a clearance time after last administration and within follow-up.")
        elif state == "persistent":
            if when is not None:
                issues.add("activity_clearance_persistence_contradiction", f"{key} persistent activity cannot declare clearance time.")
        else:
            issues.add("activity_clearance_incomplete", f"{key} activity clearance state {state} is not a measured ceased/persistent state.")
    pen = cessation["vector_persistence"]
    if not pen["measured"]:
        issues.add("persistence_not_measured", "Vector persistence must be measured; persistent vector is distinct from cessation.")
    if pen["state"] in {"unknown", "not_applicable"}:
        issues.add("persistence_state_unknown", "Vector persistence state must be resolved.")
    if pen["state"] == "persistent" and not pen["persistent_unit_ids"]:
        issues.add("persistent_unit_identity_missing", "Persistent vector state requires exact persistent unit IDs.")
    if pen["state"] != "persistent" and pen["persistent_unit_ids"]:
        issues.add("persistence_state_contradiction", "Nonpersistent vector state cannot carry persistent unit IDs.")
    if activity["vector_state"] == "persistent" and pen["state"] != "persistent":
        issues.add("activity_exposure_persistence_mismatch", "Persistent vector activity cannot be relabeled as nonpersistent vector genome state.")
    edit = cessation["edit_persistence"]
    if not edit["measured"]:
        issues.add("persistence_not_measured", "Edit persistence must be measured separately from vector/activity persistence.")
    if edit["state"] in {"unknown", "not_applicable"}:
        issues.add("persistence_state_unknown", "Edit persistence state must be resolved.")
    if edit["state"] == "persistent" and not edit["persistent_unit_ids"]:
        issues.add("persistent_unit_identity_missing", "Persistent edit state requires exact persistent unit IDs.")
    if edit["state"] != "persistent" and edit["persistent_unit_ids"]:
        issues.add("persistence_state_contradiction", "Nonpersistent edit state cannot carry persistent unit IDs.")
    downstream = cessation["lesion_clone_persistence"]
    if not downstream["measured"]:
        issues.add("persistence_not_measured", "Lesion/clone persistence must be measured separately from edit persistence.")
    if downstream["clone_state"] in {"unknown", "not_applicable"} or downstream["lesion_state"] in {"unknown", "not_applicable"}:
        issues.add("persistence_state_unknown", "Lesion/clone persistence states must be resolved.")
    persistent_downstream = downstream["clone_state"] == "persistent" or downstream["lesion_state"] == "persistent"
    if persistent_downstream and not downstream["persistent_unit_ids"]:
        issues.add("persistent_unit_identity_missing", "Persistent lesion/clone state requires exact persistent unit IDs.")
    if not persistent_downstream and downstream["persistent_unit_ids"]:
        issues.add("persistence_state_contradiction", "Nonpersistent lesion/clone state cannot carry persistent unit IDs.")
    allocated_unit_ids = {unit_id for arm in registries["arms"] for unit_id in arm["allocated_unit_ids"]}
    index_allocated_unit_ids = {
        unit_id
        for arm in registries["arms"]
        if arm["exposure_group"] != "control"
        for unit_id in arm["allocated_unit_ids"]
    }
    declared_unit_ids = set(units)
    for label, entry in (("Vector", pen), ("Edit", edit), ("Lesion/clone", downstream)):
        persistent_ids = set(entry["persistent_unit_ids"])
        undeclared = persistent_ids - declared_unit_ids
        unallocated = (persistent_ids & declared_unit_ids) - allocated_unit_ids
        control_allocated = (persistent_ids & declared_unit_ids) & (allocated_unit_ids - index_allocated_unit_ids)
        if undeclared or unallocated or control_allocated:
            issues.add(
                "persistent_unit_identity_invalid",
                f"{label} persistent_unit_ids must reference declared, allocated index-exposure units; "
                f"undeclared={_compact_diagnostic_collection(undeclared)} "
                f"unallocated={_compact_diagnostic_collection(unallocated)} "
                f"control_allocated={_compact_diagnostic_collection(control_allocated)}.",
            )
    late = cessation["late_surveillance"]
    final = late["final_ascertainment_time"]
    horizon = late["risk_based_late_horizon"]
    late_start = late["late_period_start_time"]
    if horizon <= last_admin or horizon > maximum or (cessation_time is not None and horizon <= cessation_time):
        issues.add("late_horizon_invalid", "Risk-based late horizon must be declared strictly after cessation and within maximum_followup.")
    if final is None or not _exact_equals(final, horizon):
        issues.add("late_horizon_final_mismatch", "Final ascertainment time must equal the declared late horizon.")
    if late_start is None or (cessation_time is not None and late_start < cessation_time) or (final is not None and late_start >= final):
        issues.add("late_period_start_invalid", "Late period start must be at/after cessation and before the final late horizon.")
    post_times = late["post_cessation_ascertainment_times"]
    if any((cessation_time is not None and time <= cessation_time) or (final is not None and time > final) for time in post_times):
        issues.add("post_cessation_times_invalid", "Post-cessation ascertainment times must follow cessation and not exceed the final late horizon.")
    times_complete = len(post_times) >= 2 and final is not None and final in post_times
    coverage = late["continuous_registry_or_vital_coverage"]
    coverage_ok = (
        coverage
        and late["continuous_coverage_source"] in ACTUAL_COVERAGE_SOURCES
        and late["continuous_coverage_start"] is not None and cessation_time is not None
        and late["continuous_coverage_start"] <= cessation_time
        and late["continuous_coverage_end"] is not None and final is not None
        and late["continuous_coverage_end"] >= final
    )
    if coverage and not coverage_ok:
        issues.add("continuous_coverage_invalid", "Continuous late coverage requires actual registry/vital source covering cessation through final.")
    if not times_complete and not coverage_ok:
        issues.add("repeated_post_cessation_times_missing", "D6 requires at least two post-cessation ascertainments including final or continuous actual coverage through final.")
    risk_sets = {item["arm_id"]: item for item in late["late_risk_sets"]}
    arm_ids = {arm["arm_id"] for arm in registries["arms"]}
    all_unit_ids = set(units)
    scope = document["research_scope"]["pathology_scope"]
    required_organs = sorted(
        organ for organ in scope["organ_tissue_ids"]
        if organ not in scope.get("organ_tissue_exclusions", {})
    )
    late_observations = [
        observation for observation in registries["observations"]
        if observation["domain"] == D6 and observation["role"] == "late_surveillance_ascertainment"
    ]
    for risk_set in late["late_risk_sets"]:
        risk_arm_id = risk_set["arm_id"]
        if risk_arm_id not in arm_ids:
            issues.add("late_risk_set_ghost_arm", f"Late risk set references undeclared/ghost arm {_compact_diagnostic_token(risk_arm_id)}.")
        risk_allocated = set(risk_set["allocated_unit_ids"])
        if not risk_allocated.issubset(all_unit_ids):
            issues.add("late_risk_set_conservation", f"Late risk set for {_compact_diagnostic_token(risk_arm_id)} references unknown unit IDs.")
        bucket_sets = {bucket: set(risk_set[bucket]) for bucket in LATE_RISK_BUCKETS}
        union = set().union(*bucket_sets.values()) if bucket_sets else set()
        total = sum(len(values) for values in bucket_sets.values())
        disjoint = all(
            not bucket_sets[left] & bucket_sets[right]
            for index, left in enumerate(LATE_RISK_BUCKETS) for right in LATE_RISK_BUCKETS[index + 1:]
        )
        if union != risk_allocated or total != len(risk_allocated) or not disjoint:
            issues.add("late_risk_set_conservation", f"Late risk set for {_compact_diagnostic_token(risk_arm_id)} buckets do not exactly partition its allocated units.")
        per_organ = risk_set["per_organ_covered_unit_ids"]
        if set(per_organ) != set(required_organs):
            issues.add(
                "late_per_organ_coverage_conservation",
                f"Late risk set for {_compact_diagnostic_token(risk_arm_id)} per-organ keys do not exactly match required pathology organs "
                f"{_compact_diagnostic_collection(required_organs)}.",
            )
        at_risk_ids = set(risk_set["at_risk_through_final_unit_ids"])
        for organ, covered in per_organ.items():
            covered_set = set(covered)
            if not covered_set:
                issues.add("late_per_organ_coverage_empty", f"Late risk set for {_compact_diagnostic_token(risk_arm_id)} organ {_compact_diagnostic_token(organ)} coverage is empty.")
            if not covered_set.issubset(risk_allocated):
                issues.add(
                    "late_per_organ_coverage_conservation",
                    f"Late risk set for {_compact_diagnostic_token(risk_arm_id)} organ {_compact_diagnostic_token(organ)} coverage includes units outside its allocated set.",
                )
            if not at_risk_ids.issubset(covered_set):
                issues.add(
                    "late_per_organ_at_risk_erased",
                    f"Late risk set for {_compact_diagnostic_token(risk_arm_id)} organ {_compact_diagnostic_token(organ)} erases at-risk units "
                    f"{_compact_diagnostic_collection(at_risk_ids - covered_set)}.",
                )
    for arm in registries["arms"]:
        arm_id = arm["arm_id"]
        risk_set = risk_sets.get(arm_id)
        if risk_set is None:
            issues.add("late_risk_set_missing", f"Arm {_compact_diagnostic_token(arm_id)} lacks a late risk set.")
            continue
        allocated = set(arm["allocated_unit_ids"])
        if set(risk_set["allocated_unit_ids"]) != allocated:
            issues.add("late_risk_set_conservation", f"Arm {_compact_diagnostic_token(arm_id)} late risk set allocated IDs do not match the arm allocated set.")
        bucket_sets = {bucket: set(risk_set[bucket]) for bucket in LATE_RISK_BUCKETS}
        union = set().union(*bucket_sets.values()) if bucket_sets else set()
        total = sum(len(values) for values in bucket_sets.values())
        disjoint = all(
            not bucket_sets[left] & bucket_sets[right]
            for index, left in enumerate(LATE_RISK_BUCKETS) for right in LATE_RISK_BUCKETS[index + 1:]
        )
        if union != allocated or total != len(allocated) or not disjoint:
            issues.add("late_risk_set_conservation", f"Arm {_compact_diagnostic_token(arm_id)} late risk buckets do not exactly partition allocated units.")
        for organ, covered in risk_set["per_organ_covered_unit_ids"].items():
            if not set(covered).issubset(allocated):
                issues.add(
                    "late_per_organ_coverage_conservation",
                    f"Arm {_compact_diagnostic_token(arm_id)} organ {_compact_diagnostic_token(organ)} coverage includes units outside the arm.",
                )
        unit_bucket: dict[str, str] = {}
        for bucket in LATE_RISK_BUCKETS:
            for unit_id in risk_set[bucket]:
                unit_bucket[unit_id] = LATE_RISK_BUCKET_TO_STATUS[bucket]
        for unit_id, bucket_status in sorted(unit_bucket.items()):
            unit = units.get(unit_id)
            if unit is None:
                issues.add("late_risk_set_conservation", f"Arm {_compact_diagnostic_token(arm_id)} late risk set references orphan unit {_compact_diagnostic_token(unit_id)}.")
                continue
            disposition = unit["terminal_disposition"]
            terminal_time = unit["terminal_time"]
            if bucket_status == "at_risk":
                if disposition != "survived_to_horizon":
                    issues.add("late_risk_status_terminal_mismatch", f"Unit {_compact_diagnostic_token(unit_id)} at-risk late status requires survived_to_horizon terminal disposition.")
            elif bucket_status == "death_before_late":
                if disposition not in DEATH_DISPOSITIONS or terminal_time is None or late_start is None or terminal_time >= late_start:
                    issues.add("late_risk_status_terminal_mismatch", f"Unit {_compact_diagnostic_token(unit_id)} death-before-late status does not match an actual pre-late death time.")
            elif bucket_status == "death_during_late":
                if disposition not in DEATH_DISPOSITIONS or terminal_time is None or late_start is None or final is None or not (late_start <= terminal_time <= final):
                    issues.add("late_risk_status_terminal_mismatch", f"Unit {_compact_diagnostic_token(unit_id)} death-during-late status does not match an actual in-window death time.")
            elif bucket_status == "lost_to_followup" and disposition != "lost_to_followup":
                issues.add("late_risk_status_terminal_mismatch", f"Unit {_compact_diagnostic_token(unit_id)} lost-to-followup bucket requires lost_to_followup disposition.")
            elif bucket_status == "withdrawn" and disposition != "withdrawn":
                issues.add("late_risk_status_terminal_mismatch", f"Unit {_compact_diagnostic_token(unit_id)} withdrawn bucket requires withdrawn disposition.")
            elif bucket_status == "competing_event" and disposition == "survived_to_horizon":
                issues.add("late_risk_status_terminal_mismatch", f"Unit {_compact_diagnostic_token(unit_id)} competing-event bucket cannot hold a survived-to-horizon unit.")
        for observation in late_observations:
            if observation["arm_id"] != arm["arm_id"] or observation["unit_id"] not in allocated:
                continue
            expected_status = unit_bucket.get(observation["unit_id"])
            if expected_status is not None and observation["late_unit_risk_status"] != expected_status:
                issues.add(
                    "late_risk_status_observation_mismatch",
                    f"Observation {_compact_diagnostic_token(observation['observation_id'])} late risk status does not match its arm late risk-set bucket.",
                )


def _domain_process_requirement(
    domain: str,
    document: Mapping[str, Any],
    requirement: Mapping[str, Any],
    arm: Mapping[str, Any],
    indexes: Mapping[str, Any],
    independence_by_arm: Mapping[str, Mapping[str, Any]],
    req_base_issues: Mapping[str, Sequence[tuple[str, str]]],
    observation_issue_map: Mapping[str, Sequence[tuple[str, str]]],
    issues: _Issues,
    gaps: _Gaps,
    selected_observation_ids: set[str],
    target_organs: list[str] | list[None],
    *,
    organ_specific: bool,
) -> dict[str, Any]:
    requirement_id = requirement["requirement_id"]
    expected_units = list(arm["analyzed_unit_ids"])
    cluster_map = independence_by_arm.get(arm["arm_id"], {}).get("unit_cluster_ids", {})
    base_issues = [
        (code_value, _truncate_utf8_bytes(message))
        for code_value, message in req_base_issues.get(requirement_id, [])
    ]
    row_codes: list[str] = [code_value for code_value, _ in base_issues]
    row_reasons: list[str] = [message for _, message in base_issues]
    time_rows: list[dict[str, Any]] = []
    included_sets: list[set[str]] = []
    observations_by_key = indexes["observations_by_key"]
    for entry_schedule in requirement["schedule"]:
        scheduled_time = entry_schedule["time"]
        phase = entry_schedule["phase"]
        included: list[str] = []
        missing_units: list[str] = []
        duplicate_units: list[str] = []
        nonmeasured_units: list[str] = []
        record_ids: list[str] = []
        row_record_codes: list[str] = []
        row_record_reasons: list[str] = []
        for unit_id in expected_units:
            unit_missing = False
            unit_duplicate = False
            unit_nonmeasured = False
            unit_valid = True
            for organ_target in target_organs:
                matches = observations_by_key.get((requirement_id, unit_id, scheduled_time, organ_target), [])
                if not matches:
                    unit_missing = True
                    unit_valid = False
                    code_value = "missing_required_record"
                    target_suffix = (
                        f" organ_tissue_id {_compact_diagnostic_token(organ_target)}" if organ_specific else ""
                    )
                    message = _truncate_utf8_bytes(
                        f"Requirement {_compact_diagnostic_token(requirement_id)} unit {_compact_diagnostic_token(unit_id)} "
                        f"lacks a scheduled record at {_compact_diagnostic_decimal(scheduled_time)}{target_suffix}."
                    )
                    row_record_codes.append(code_value)
                    row_record_reasons.append(message)
                    issues.add(code_value, message)
                    gap_record = {
                        "code": code_value, "domain": domain, "requirement_id": requirement_id,
                        "unit_id": unit_id, "time": scheduled_time,
                    }
                    if organ_specific:
                        gap_record["organ_tissue_id"] = organ_target
                    gaps.add(gap_record)
                    continue
                if len(matches) > 1:
                    unit_duplicate = True
                    unit_valid = False
                    code_value = "duplicate_record_best_of_n"
                    target_suffix = (
                        f" organ_tissue_id {_compact_diagnostic_token(organ_target)}" if organ_specific else ""
                    )
                    message = _truncate_utf8_bytes(
                        f"Requirement {_compact_diagnostic_token(requirement_id)} unit {_compact_diagnostic_token(unit_id)} "
                        f"has multiple records at {_compact_diagnostic_decimal(scheduled_time)}{target_suffix}."
                    )
                    row_record_codes.append(code_value)
                    row_record_reasons.append(message)
                    issues.add(code_value, message)
                observation = matches[0]
                record_ids.extend(item["observation_id"] for item in matches)
                selected_observation_ids.update(item["observation_id"] for item in matches)
                record_issues = [
                    (code_value, _truncate_utf8_bytes(message))
                    for code_value, message in observation_issue_map.get(observation["observation_id"], [])
                ]
                combined = base_issues + record_issues
                combined_codes = {item[0] for item in combined}
                combined_reasons = {item[1] for item in combined}
                if observation["status"] != "measured":
                    unit_nonmeasured = True
                    unit_valid = False
                    nonmeasured_code = "nonmeasured_required_record"
                    nonmeasured_reason = _truncate_utf8_bytes(
                        f"Observation {observation['observation_id']} status is {observation['status']}, not measured."
                    )
                    combined_codes.add(nonmeasured_code)
                    combined_reasons.add(nonmeasured_reason)
                    row_record_codes.append(nonmeasured_code)
                    row_record_reasons.append(nonmeasured_reason)
                    issues.add(nonmeasured_code, nonmeasured_reason)
                for code_value, message in combined:
                    row_record_codes.append(code_value)
                    row_record_reasons.append(message)
                if len(matches) == 1 and observation["status"] == "measured" and not combined:
                    pass
                elif len(matches) == 1 and combined:
                    unit_valid = False
                    for code_value, message in combined:
                        issues.add(code_value, message)
                    gap_record = {
                        "code": sorted(combined_codes)[0] if combined_codes else "nonmeasured_required_record",
                        "domain": domain, "requirement_id": requirement_id, "unit_id": unit_id,
                        "observation_id": observation["observation_id"],
                    }
                    if organ_specific:
                        gap_record["organ_tissue_id"] = organ_target
                    gaps.add(gap_record)
                else:
                    unit_valid = False
            if unit_missing:
                missing_units.append(unit_id)
            if unit_duplicate:
                duplicate_units.append(unit_id)
            if unit_nonmeasured:
                nonmeasured_units.append(unit_id)
            if unit_valid:
                included.append(unit_id)
        included_set = set(included)
        included_sets.append(included_set)
        time_codes = sorted(set(row_record_codes))
        time_reasons = sorted(set(row_record_reasons))
        complete = not missing_units and not duplicate_units and not nonmeasured_units and not time_codes and not row_codes
        time_rows.append({
            "scheduled_time": scheduled_time,
            "phase": phase,
            "expected_analyzed_unit_ids": sorted(expected_units),
            "expected_organ_tissue_ids": target_organs if organ_specific else [],
            "included_unit_ids": sorted(included),
            "included_n": len(included),
            "record_ids": sorted(set(record_ids)),
            "missing_unit_ids": sorted(missing_units),
            "duplicate_unit_ids": sorted(duplicate_units),
            "nonmeasured_unit_ids": sorted(nonmeasured_units),
            "complete": complete,
            "blocking_codes": time_codes,
            "blocking_reasons": time_reasons,
        })
        row_codes.extend(time_codes)
        row_reasons.extend(time_reasons)
    common = set(expected_units)
    for included_set in included_sets:
        common &= included_set
    common_sorted = sorted(common)
    common_clusters = sorted({cluster_map.get(unit_id, f"cluster:{unit_id}") for unit_id in common_sorted})
    floor_ok = len(common_sorted) >= 2 and len(common_clusters) >= 2
    if not floor_ok:
        floor_message = _truncate_utf8_bytes(
            f"Requirement {requirement_id} requires at least two independent common completers across every scheduled occurrence; found units={len(common_sorted)} components={len(common_clusters)}."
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
    domain: str,
    requirements: Sequence[Mapping[str, Any]],
    observations: Sequence[Mapping[str, Any]],
    allocation_rows: Sequence[Mapping[str, Any]],
    registries: Mapping[str, Any],
) -> dict[str, Any]:
    domain_specific: dict[str, Any] = {}
    if domain == D2:
        counts: dict[str, int] = {}
        for item in observations:
            counts[item["structural_event_class"]] = counts.get(item["structural_event_class"], 0) + 1
        domain_specific["structural_event_class_counts"] = {key_value: counts[key_value] for key_value in sorted(counts)}
    elif domain == D3:
        class_counts: dict[str, int] = {}
        origin_counts: dict[str, int] = {}
        for item in observations:
            class_counts[item["lesion_class"]] = class_counts.get(item["lesion_class"], 0) + 1
            origin_counts[item["lesion_origin"]] = origin_counts.get(item["lesion_origin"], 0) + 1
        domain_specific["lesion_class_counts"] = {key_value: class_counts[key_value] for key_value in sorted(class_counts)}
        domain_specific["lesion_origin_counts"] = {key_value: origin_counts[key_value] for key_value in sorted(origin_counts)}
    elif domain == D4:
        clone_ids = sorted({item["clone_id"] for item in observations if item["clone_id"] is not None})
        domain_specific["clone_ids"] = clone_ids
        domain_specific["distinct_clone_n"] = len(clone_ids)
        domain_specific["clone_record_n"] = len(observations)
    elif domain == D5:
        confirmation_counts: dict[str, int] = {}
        behaviour_counts: dict[str, int] = {}
        relation_counts: dict[str, int] = {}
        incidence_counts: dict[str, int] = {}
        roles_by_requirement = {item["requirement_id"]: item["role"] for item in requirements}
        neoplasia_positive_ids: list[str] = []
        non_neoplastic_ids: list[str] = []
        unclassified_ids: list[str] = []
        for item in observations:
            for field, target in (
                ("pathology_confirmation_status", confirmation_counts),
                ("lesion_behaviour", behaviour_counts),
                ("lesion_relation", relation_counts),
                ("organism_incidence_status", incidence_counts),
            ):
                value = item[field]
                target[value] = target.get(value, 0) + 1
            if item["lesion_behaviour"] == "hyperplasia":
                non_neoplastic_ids.append(item["observation_id"])
            if item["lesion_behaviour"] == "unclassified":
                unclassified_ids.append(item["observation_id"])
            if (
                roles_by_requirement.get(item["requirement_id"]) in {
                    "incident_neoplasia_incidence", "organ_examined_incidence",
                    "multiplicity_latency", "metastasis_and_cause",
                }
                and item["detection_status"] == "positive"
                and item["pathology_confirmation_status"] == "confirmed_positive"
                and item["lesion_behaviour"] in D5_NEOPLASTIC_BEHAVIOURS
                and item["organism_incidence_status"] == "positive"
                and item["ascertainment_source"] in PATHOLOGY_CAPABLE_SOURCES
            ):
                neoplasia_positive_ids.append(item["observation_id"])
        domain_specific["pathology_confirmation_counts"] = {k: confirmation_counts[k] for k in sorted(confirmation_counts)}
        domain_specific["lesion_behaviour_counts"] = {k: behaviour_counts[k] for k in sorted(behaviour_counts)}
        domain_specific["lesion_relation_counts"] = {k: relation_counts[k] for k in sorted(relation_counts)}
        domain_specific["organism_incidence_counts"] = {k: incidence_counts[k] for k in sorted(incidence_counts)}
        domain_specific["neoplasia_positive_record_ids"] = sorted(neoplasia_positive_ids)
        domain_specific["non_neoplastic_record_ids"] = sorted(non_neoplastic_ids)
        domain_specific["unclassified_record_ids"] = sorted(unclassified_ids)
        domain_specific["terminal_disposition_mirror_by_arm"] = {
            row["arm_id"]: row["terminal_disposition_ids"] for row in allocation_rows
        }
    elif domain == D6:
        event_counts: dict[str, int] = {}
        risk_counts: dict[str, int] = {}
        for item in observations:
            event_counts[item["late_event_type"]] = event_counts.get(item["late_event_type"], 0) + 1
            risk_counts[item["late_unit_risk_status"]] = risk_counts.get(item["late_unit_risk_status"], 0) + 1
        domain_specific["late_event_type_counts"] = {k: event_counts[k] for k in sorted(event_counts)}
        domain_specific["late_risk_status_counts"] = {k: risk_counts[k] for k in sorted(risk_counts)}
        cessation = registries["cessation_design"]
        domain_specific["late_risk_set_mirror"] = (
            None if cessation is None else cessation["late_surveillance"]["late_risk_sets"]
        )
    return domain_specific


def _domain_gate(
    domain: str, document: Mapping[str, Any], registries: Mapping[str, Any], indexes: Mapping[str, Any],
    independence_by_arm: Mapping[str, Mapping[str, Any]], allocation_rows: Sequence[Mapping[str, Any]],
    req_base_issues: Mapping[str, Sequence[tuple[str, str]]],
    observation_issue_map: Mapping[str, Sequence[tuple[str, str]]], budget: _WorkBudget,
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
    strata = registries["strata"]
    arms_by_id = indexes["arms"]
    native_eligible_design = (
        document["model_class"] in NATIVE_MODEL_CLASSES and document["design_class"] in NATIVE_DESIGN_CLASSES
    )
    issues = _Issues(budget)
    gaps = _Gaps()
    if not native_eligible_design:
        issues.add("non_native_model_or_design_ineligible", "Non-native model/design records are inventoried only and cannot satisfy native gates.")
    _add_context_provenance_issues(document, registries, issues)
    if not applicability["applicable"]:
        issues.add("core_domain_not_applicable", f"Core domain {code} cannot be declared not applicable.")
        if populated or entry["status"] != "not_assessed":
            issues.add("populated_domain_marked_not_applicable", f"Domain {code} has populated records or declared sufficient evidence while marked not applicable.")
    all_arm_ids = sorted(arm["arm_id"] for arm in arms)
    all_stratum_ids = sorted(stratum["stratum_id"] for stratum in strata)
    if sorted(applicability["arm_ids"]) != all_arm_ids or sorted(applicability["stratum_ids"]) != all_stratum_ids:
        issues.add("domain_scope_mismatch", f"Domain {code} applicability arm/stratum scope does not match the declared report scope.")
    if not _provenance_is_measured(entry):
        issues.add("ledger_provenance_not_measured", f"Evidence ledger {key} provenance is not measured.")
    if not entry["requirements_prespecified"]:
        issues.add("domain_requirements_not_prespecified", f"Evidence ledger {key} must declare prespecified requirements.")
    if entry["status"] != "sufficient_for_research_evidence":
        issues.add("domain_not_declared_sufficient", f"Evidence ledger {key} status is {entry['status']}.")
    domain_requirement_ids = sorted(item["requirement_id"] for item in requirements)
    if entry["required_requirement_ids"] != domain_requirement_ids:
        issues.add("ledger_requirement_scope_mismatch", f"Evidence ledger {key} required_requirement_ids do not exactly match domain requirements.")
    if sorted(entry["arm_ids"]) != all_arm_ids or sorted(entry["stratum_ids"]) != all_stratum_ids:
        issues.add("ledger_scope_mismatch", f"Evidence ledger {key} arm/stratum scope does not match the report scope.")
    if not arms or not strata:
        issues.add("no_declared_native_arms_or_strata", f"Domain {code} requires declared native strata and arms.")

    if domain == D1:
        _add_d1_specific_issues(document, registries, independence_by_arm, budget, issues)
    elif domain == D2:
        _add_d2_specific_issues(document, registries, issues)
    elif domain == D3:
        _add_d3_specific_issues(document, registries, issues)
    elif domain == D4:
        _add_d4_specific_issues(registries, issues)
    elif domain == D5:
        _add_d5_specific_issues(document, registries, issues)
    elif domain == D6:
        _add_d6_specific_issues(document, registries, issues)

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
            issues.add("unexpected_or_misbound_requirement", f"Requirement {requirement['requirement_id']} role is outside the mandatory/exact role scope.")
    for identity, matches in sorted(requirements_by_key.items()):
        if len(matches) > 1:
            issues.add(
                "duplicate_requirement_scope",
                f"Multiple requirements bind {identity}: "
                f"{_compact_diagnostic_collection([item['requirement_id'] for item in matches])}.",
            )

    requirement_rows: list[dict[str, Any]] = []
    selected_observation_ids: set[str] = set()
    pathology_organs = _required_pathology_organs(document) if domain == D5 else []
    for requirement in requirements:
        arm = arms_by_id[requirement["arm_id"]]
        organ_specific = domain == D5 and requirement["role"] in D5_ORGAN_SPECIFIC_ROLES
        target_organs = pathology_organs if organ_specific else [None]
        if organ_specific and not target_organs:
            target_organs = [None]
        requirement_rows.append(_domain_process_requirement(
            domain, document, requirement, arm, indexes, independence_by_arm,
            req_base_issues, observation_issue_map, issues, gaps, selected_observation_ids,
            target_organs, organ_specific=organ_specific,
        ))

    expected_keys_with_rows = {
        (row["arm_id"], row["stratum_id"], row["role"]) for row in requirement_rows if row["complete"]
    }
    for identity in sorted(expected_keys):
        if identity not in requirements_by_key:
            arm_id, stratum_id, role = identity
            issues.add("mandatory_domain_role_missing", f"Arm {arm_id} stratum {stratum_id} lacks mandatory domain role {role}.")
            gaps.add({"code": "mandatory_domain_role_missing", "domain": domain, "arm_id": arm_id, "stratum_id": stratum_id, "role": role})
    for observation in observations:
        if observation["observation_id"] not in selected_observation_ids:
            code_value, message = "unselected_observation_record", f"Observation {observation['observation_id']} is not selected by any exact requirement/unit/time binding."
            issues.add(code_value, message)
            gaps.add({"code": code_value, "domain": domain, "observation_id": observation["observation_id"]})

    measured_ids = sorted(item["observation_id"] for item in observations if item["status"] == "measured")
    nonmeasured_ids = sorted(item["observation_id"] for item in observations if item["status"] != "measured")
    positive_ids = sorted(item["observation_id"] for item in observations if item["status"] == "measured" and item["detection_status"] == "positive")
    negative_ids = sorted(item["observation_id"] for item in observations if item["status"] == "measured" and item["detection_status"] == "negative")
    observed_zero_ids = sorted(item["observation_id"] for item in observations if item["status"] == "measured" and item["detection_status"] == "observed_zero")
    below_lod_ids = sorted(item["observation_id"] for item in observations if item["detection_status"] == "below_lod")
    below_loq_ids = sorted(item["observation_id"] for item in observations if item["detection_status"] == "below_loq")
    assessed_ids = sorted(item["observation_id"] for item in observations if item["detection_status"] == "assessed")
    not_applicable_detection_ids = sorted(item["observation_id"] for item in observations if item["detection_status"] == "not_applicable")
    unknown_or_nonmeasured_ids = sorted(
        set(nonmeasured_ids)
        | {item["observation_id"] for item in observations if item["detection_status"] in {"unknown"}}
        | set(below_lod_ids) | set(below_loq_ids)
    )
    domain_specific = _domain_specific_summary_fields(domain, requirements, observations, allocation_rows, registries)
    summary = {
        "domain": domain,
        "domain_code": code,
        "applicability": applicability,
        "requirement_rows": requirement_rows,
        "required_role_slot_count": len(expected_keys),
        "fulfilled_role_slot_count": len(expected_keys_with_rows),
        "measured_record_ids": measured_ids,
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
        "blocking_codes": sorted(issues.codes),
        "blocking_reasons": sorted(issues.reasons),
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
    if _contains_surrogate(value):
        raise ValueError(f"genomic-instability report preflight {label} contains an unpaired surrogate")
    try:
        return len(value.encode("utf-8"))
    except UnicodeEncodeError as error:
        raise ValueError(f"genomic-instability report preflight {label} is not encodable UTF-8 Unicode scalar text") from error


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
            raise ValueError(f"genomic-instability report preflight nesting exceeds {MAX_JSON_NESTING}")
        if nodes > MAX_JSON_NODES:
            raise ValueError(f"genomic-instability report preflight exceeds {MAX_JSON_NODES} nodes")
        if isinstance(value, str):
            size = _preflight_text_width(value, "string value")
            text_bytes += size
            max_text = max(max_text, size)
        elif type(value) in (int, float, Decimal):
            decimal_bytes += _decimal_output_width(value)
        elif isinstance(value, Mapping):
            for key, child in value.items():
                if not isinstance(key, str):
                    raise ValueError("genomic-instability report preflight object keys must be strings")
                key_size = _preflight_text_width(key, "object key")
                text_bytes += key_size
                max_text = max(max_text, key_size)
                pending.append((child, depth + 1))
        elif isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
            pending.extend((child, depth + 1) for child in value)
    counts = {}
    for name in (
        "strata", "arms", "assignment_components", "units", "requirements", "assays", "qc_records",
        "observations", "inventory_records",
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
                arm_id = arm.get("arm_id")
                try:
                    hash(arm_id)
                except TypeError as error:
                    raise ValueError("genomic-instability report preflight arm_id must be hashable") from error
                arm_units[arm_id] = len(analyzed) if isinstance(analyzed, Sequence) else 0
        for requirement in requirements:
            if isinstance(requirement, Mapping):
                schedule = requirement.get("schedule", ())
                sched_n = len(schedule) if isinstance(schedule, Sequence) else 0
                arm_id = requirement.get("arm_id")
                try:
                    hash(arm_id)
                except TypeError as error:
                    raise ValueError("genomic-instability report preflight arm_id must be hashable") from error
                unit_n = arm_units.get(arm_id, 0)
                estimate += sched_n * max(1, unit_n) * (8192 + 16 * max_text)
    if estimate > MAX_PREFLIGHT_ALLOCATION_ESTIMATE:
        raise ValueError(
            f"genomic-instability oncogenic empirical report preflight allocation estimate {estimate} exceeds {MAX_PREFLIGHT_ALLOCATION_ESTIMATE} allocation budget"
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


def _qc_assessment_rows(
    registries: Mapping[str, Any],
    indexes: Mapping[str, Any],
    assessment_issues: _Issues | None = None,
    already_charged: set[str] | None = None,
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
        if assessment_issues is not None and reasons:
            primary_code = codes[0]
            for reason_item in reasons:
                if already_charged is None or reason_item not in already_charged:
                    assessment_issues.add(primary_code, reason_item)
        rows.append({
            **qc,
            "declared_status": qc["status"],
            "qc_complete": not codes,
            "blocking_codes": sorted(set(codes)),
            "blocking_reasons": sorted(set(reasons)),
        })
    return rows


def _count_record_kinds(report_or_parts: Mapping[str, Any]) -> dict[str, int]:
    counts: dict[str, int] = {}
    records: list[Any] = [
        report_or_parts.get("dataset_provenance", report_or_parts.get("provenance")),
        report_or_parts.get("index_exposure"),
        report_or_parts.get("research_scope"),
        report_or_parts.get("design_reporting_inventory", report_or_parts.get("design_reporting")),
    ]
    for opt_key in ("observational_design", "cessation_design"):
        opt = report_or_parts.get(opt_key)
        if isinstance(opt, Mapping):
            records.append(opt)
    index_exposure = report_or_parts.get("index_exposure")
    if isinstance(index_exposure, Mapping) and isinstance(index_exposure.get("component_set"), Mapping):
        records.extend(index_exposure["component_set"].values())
    for registry_name in (
        "strata", "arms", "assignment_components", "units", "requirements", "assays", "qc_records",
        "observations", "inventory_records",
    ):
        seq = report_or_parts.get(registry_name)
        if isinstance(seq, Sequence) and not isinstance(seq, (str, bytes, bytearray)):
            records.extend(seq)
    evidence_ledger = report_or_parts.get("evidence_ledger")
    if isinstance(evidence_ledger, Mapping):
        records.extend(evidence_ledger.values())
    for record in records:
        if not isinstance(record, Mapping):
            continue
        if "record_kind" in record:
            kind = record.get("record_kind", "unknown")
        elif isinstance(record.get("provenance"), Mapping):
            kind = record["provenance"].get("record_kind", "unknown")
        else:
            continue
        counts[kind] = counts.get(kind, 0) + 1
    return {key: counts[key] for key in sorted(counts)}


def _build_report(document: Mapping[str, Any]) -> dict[str, Any]:
    raw = _mapping(document, "genomic-instability oncogenic empirical input")
    required_fields = {
        "schema_id", "dataset_id", "scope_id", "model_class", "design_class", "species_id", "taxonomic_class",
        "model_id", "branch_id", "tissue_or_organ_id", "population_id", "population_description", "unit_kind",
        "time_origin_id", "time_unit", "maximum_followup", "index_exposure", "research_scope", "design_reporting",
        "observational_design", "cessation_design", "provenance", "strata", "arms", "assignment_components",
        "units", "requirements", "assays", "qc_records", "observations", "inventory_records", "evidence_ledger",
        "limitations",
    }
    _keys(raw, required=required_fields, name="genomic-instability oncogenic empirical input")
    if raw["schema_id"] != INPUT_SCHEMA_ID:
        raise ValueError(f"schema_id must be {INPUT_SCHEMA_ID}")
    _preflight_serialized_ceiling(raw)
    scoped = {
        "model_class": _text(raw["model_class"], "model_class"),
        "design_class": _text(raw["design_class"], "design_class"),
        "species_id": _text(raw["species_id"], "species_id"),
        "taxonomic_class": _text(raw["taxonomic_class"], "taxonomic_class"),
        "model_id": _text(raw["model_id"], "model_id"),
        "branch_id": _text(raw["branch_id"], "branch_id"),
        "tissue_or_organ_id": _text(raw["tissue_or_organ_id"], "tissue_or_organ_id"),
        "population_id": _text(raw["population_id"], "population_id"),
        "population_description": _text(raw["population_description"], "population_description", maximum=4000),
        "unit_kind": _text(raw["unit_kind"], "unit_kind"),
        "time_origin_id": _text(raw["time_origin_id"], "time_origin_id"),
        "time_unit": _text(raw["time_unit"], "time_unit", maximum=100),
        "maximum_followup": _decimal(raw["maximum_followup"], "maximum_followup", positive=True),
        "index_exposure": _norm_index_exposure(raw["index_exposure"]),
        "research_scope": _norm_research_scope(raw["research_scope"]),
        "design_reporting": _norm_design_reporting(raw["design_reporting"]),
        "observational_design": _norm_observational_design(raw["observational_design"]),
        "cessation_design": _norm_cessation_design(raw["cessation_design"]),
        "provenance": _provenance(raw["provenance"], "provenance"),
        "limitations": _text(raw["limitations"], "limitations", maximum=4000),
    }
    registries = {
        "index_exposure": scoped["index_exposure"],
        "design_reporting": scoped["design_reporting"],
        "observational_design": scoped["observational_design"],
        "cessation_design": scoped["cessation_design"],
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
    allocation_rows = [
        _allocation_conservation_row(arm, indexes["units"], registries["cessation_design"])
        for arm in registries["arms"]
    ]
    qc_issue_map = _qc_issue_map(registries, budget)
    req_base_issues: dict[str, list[tuple[str, str]]] = {}
    for requirement in registries["requirements"]:
        assay = indexes["assays"][requirement["assay_id"]]
        req_base_issues[requirement["requirement_id"]] = _requirement_base_issues(
            requirement, assay, normalized, registries["cessation_design"], qc_issue_map[requirement["requirement_id"]]
        )
    persistence_unit_sets = _d6_persistence_unit_sets(registries["cessation_design"])
    observation_issue_map: dict[str, list[tuple[str, str]]] = {}
    for observation in registries["observations"]:
        requirement = indexes["requirements"][observation["requirement_id"]]
        assay = indexes["assays"][observation["assay_id"]]
        arm = indexes["arms"][observation["arm_id"]]
        unit = indexes["units"][observation["unit_id"]]
        observation_issue_map[observation["observation_id"]] = _observation_issues(
            observation, requirement, assay, arm, unit, normalized, persistence_unit_sets
        )
    requirements_by_domain = {domain: [] for domain in EMPIRICAL_DOMAINS}
    for req in registries["requirements"]:
        requirements_by_domain[req["domain"]].append(req)
    observations_by_domain = {domain: [] for domain in EMPIRICAL_DOMAINS}
    for obs in registries["observations"]:
        observations_by_domain[obs["domain"]].append(obs)
    gates, summaries, domain_resources = {}, {}, {}
    for domain in EMPIRICAL_DOMAINS:
        gate, summary, resource = _domain_gate(
            domain, normalized, registries, indexes, independence_by_arm, allocation_rows,
            req_base_issues, observation_issue_map, budget,
            domain_requirements=requirements_by_domain[domain],
            domain_observations=observations_by_domain[domain],
        )
        gates[domain], summaries[domain], domain_resources[domain] = gate, summary, resource

    gate_reason_set = {
        reason for gate in gates.values() for reason in gate["blocking_reasons"]
    }
    assessment_issues = _Issues(budget)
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
        if reasons:
            primary_code = codes[0] if codes else "observation_blocked"
            for reason in reasons:
                if reason not in gate_reason_set:
                    assessment_issues.add(primary_code, reason)
        observation_assessments.append({
            **observation,
            "empirical_status": "measured_eligible" if observation["status"] == "measured" and not codes else "not_measured_or_ineligible",
            "blocking_codes": codes,
            "blocking_reasons": reasons,
        })
    qc_assessments = _qc_assessment_rows(registries, indexes, assessment_issues, gate_reason_set)
    treated_index_exposure_measured = any(
        arm["exposure_group"] == "index_exposure"
        and observation["domain"] == D1
        and observation["role"] == "administration_and_index_exposure"
        and observation["status"] == "measured"
        and observation["detection_status"] == "positive"
        and observation["persistence_state"] == "present"
        and not observation_issue_map.get(observation["observation_id"])
        and not req_base_issues.get(observation["requirement_id"])
        for observation in registries["observations"]
        for arm in (indexes["arms"][observation["arm_id"]],)
    )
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
        native_eligible_design and core_all_applicable and not blocking_domain_codes and treated_index_exposure_measured
    )
    any_populated = bool(
        registries["strata"] or registries["arms"] or registries["assignment_components"] or registries["units"]
        or registries["requirements"] or registries["assays"] or registries["qc_records"]
        or registries["observations"] or registries["inventory_records"]
    )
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
    record_kind_counts = _count_record_kinds({**scoped, **registries})
    registry_counts = {
        name: len(registries[name]) for name in (
            "strata", "arms", "assignment_components", "units", "requirements", "assays", "qc_records",
            "observations", "inventory_records",
        )
    }
    resource_usage = {
        "registry_counts": registry_counts,
        "record_kind_counts": record_kind_counts,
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
            "clone_work": budget.clones,
            "lesion_work": budget.lesions,
            "pathology_work": budget.pathology,
            "terminal_work": budget.terminal,
            "organ_tissue_work": budget.organ_tissues,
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
            "max_organ_tissue_ids": MAX_ORGAN_TISSUE_IDS,
            "max_component_set": MAX_COMPONENT_SET,
            "max_nominated_loci": MAX_NOMINATED_LOCI,
            "max_late_risk_sets": MAX_LATE_RISK_SETS,
            "max_required_combinations": MAX_REQUIRED_COMBINATIONS,
            "max_candidate_scopes": MAX_CANDIDATE_SCOPES,
            "max_index_work": MAX_INDEX_WORK,
            "max_graph_work": MAX_GRAPH_WORK,
            "max_analyzed_unit_work": MAX_ANALYZED_UNIT_WORK,
            "max_common_completers": MAX_COMMON_COMPLETERS,
            "max_schedule_work": MAX_SCHEDULE_WORK,
            "max_clone_work": MAX_CLONE_WORK,
            "max_lesion_work": MAX_LESION_WORK,
            "max_pathology_work": MAX_PATHOLOGY_WORK,
            "max_terminal_work": MAX_TERMINAL_WORK,
            "max_organ_tissue_work": MAX_ORGAN_TISSUE_WORK,
            "max_blocking_reasons": MAX_BLOCKING_REASONS,
            "max_blocking_reason_bytes": MAX_BLOCKING_REASON_BYTES,
            "max_blocking_reason_text_bytes": MAX_BLOCKING_REASON_TEXT_BYTES,
            "max_diagnostic_sample_limit": DIAGNOSTIC_SAMPLE_LIMIT,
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
        "activity_clearance": dict(cessation["activity_clearance"]),
        "vector_persistence": dict(cessation["vector_persistence"]),
        "edit_persistence": dict(cessation["edit_persistence"]),
        "lesion_clone_persistence": dict(cessation["lesion_clone_persistence"]),
        "late_surveillance": {
            **cessation["late_surveillance"],
            "late_risk_sets": [dict(item) for item in cessation["late_surveillance"]["late_risk_sets"]],
        },
        "administration_cessation_distinct_from_activity_vector_edit_lesion_persistence": True,
        "persistent_vector_or_activity_is_not_cessation": True,
        "permanent_edit_is_not_clone_persistence": True,
        "single_administration_or_permanent_edit_exempts_late_surveillance": False,
        "no_kaplan_meier_cif_hazard_or_latency_effect_model": True,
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
        "treated_index_exposure_measured": treated_index_exposure_measured,
        "independent_unit_floor": 2,
        "completeness_floor_is_not_power": True,
        "no_interaction_or_risk_score": True,
        "no_treatment_recommendation": True,
        "no_survival_or_risk_model": True,
        "blocking_reasons": sorted(
            {reason for gate in gates.values() for reason in gate["blocking_reasons"]}
            | (set() if treated_index_exposure_measured else {"No measured eligible treated index-exposure administration record exists."})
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
        "dataset_id": _text(raw["dataset_id"], "dataset_id"),
        "scope_id": _text(raw["scope_id"], "scope_id"),
        "scope_provenance": "declared_unverified",
        "scope_authenticated": False,
        "species_id": scoped["species_id"],
        "taxonomic_class": scoped["taxonomic_class"],
        "model_id": scoped["model_id"],
        "branch_id": scoped["branch_id"],
        "tissue_or_organ_id": scoped["tissue_or_organ_id"],
        "population_id": scoped["population_id"],
        "population_description": scoped["population_description"],
        "model_class": scoped["model_class"],
        "design_class": scoped["design_class"],
        "unit_kind": scoped["unit_kind"],
        "time_origin_id": scoped["time_origin_id"],
        "time_unit": scoped["time_unit"],
        "maximum_followup": scoped["maximum_followup"],
        "index_exposure": index_exposure_input,
        "research_scope": scoped["research_scope"],
        "design_reporting_inventory": scoped["design_reporting"],
        "observational_design": scoped["observational_design"],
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
        "inventory_records": registries["inventory_records"],
        "evidence_ledger": registries["evidence_ledger"],
        "input_summary": {
            "registry_counts": registry_counts,
            "record_kind_counts": {key: record_kind_counts[key] for key in sorted(record_kind_counts)},
            "index_exposure_id": scoped["index_exposure"]["exposure_id"],
            "index_exposure_version": scoped["index_exposure"]["exposure_version"],
            "declared_component_keys": scoped["index_exposure"]["component_keys"],
            "multiplex": scoped["index_exposure"]["multiplex"],
            "pairwise_interaction_claims": False,
            "native_eligible_design": native_eligible_design,
            "non_native_or_inventory_records_inventoried_only": True,
            "inventory_only_contexts": sorted({item["context"] for item in registries["inventory_records"]}),
            "no_cross_species_model_branch_tissue_origin_time_unit_transfer": True,
            "nested_artifacts_and_clones_never_inflate_independent_n": True,
            "d2_d3_size_convention": "<=50 bp small sequence changes are D3; >50 bp or breakpoint-resolved structural events are D2; one event_id is never double-counted",
            "dataset_limitations": scoped["limitations"],
            "no_survival_or_risk_model": True,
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


def assess_genomic_instability_oncogenic_empirical_input(document: Mapping[str, Any]) -> dict[str, Any]:
    """Validate native records and return fail-closed scoped evidence accounting.

    Numeric contract: inputs should provide finite ``int``, ``float``, or
    ``Decimal`` values (never ``bool``); ``Decimal`` is preserved natively on
    parsed inputs and emitted output reports until canonical JSON encoding.
    """
    return _build_report(document)


def _verify_wave28_extras(report: Mapping[str, Any]) -> None:
    label = "genomic-instability oncogenic empirical"
    input_summary = _mapping(report.get("input_summary"), "input_summary")
    index_exposure = _mapping(report.get("index_exposure"), "index_exposure")
    if (
        input_summary.get("index_exposure_id") != index_exposure.get("exposure_id")
        or input_summary.get("index_exposure_version") != index_exposure.get("exposure_version")
    ):
        raise ValueError(f"source native report {label} input_summary index_exposure mirror inconsistent")

    resource_usage = _mapping(report.get("resource_usage"), "resource_usage")
    for key in (
        "registry_counts", "record_kind_counts", "budget", "domain_resource_accounting",
        "limits", "independent_unit_floor", "completeness_floor_is_not_power",
    ):
        if key not in resource_usage:
            raise ValueError(f"source native report {label} resource_usage.{key} missing/inconsistent")

    budget = _mapping(resource_usage["budget"], "resource_usage.budget")
    units = report["units"]
    arms = report["arms"]
    strata = report["strata"]
    requirements = report["requirements"]
    assays = report["assays"]
    observations = report["observations"]
    units_by_id = {u["unit_id"]: u for u in units if isinstance(u, Mapping) and "unit_id" in u}
    arms_by_id = {a["arm_id"]: a for a in arms if isinstance(a, Mapping) and "arm_id" in a}
    comps_by_id = {
        c["component_id"]: c for c in report["assignment_components"]
        if isinstance(c, Mapping) and "component_id" in c
    }

    total_reg = sum(
        len(report[name]) for name in (
            "strata", "arms", "assignment_components", "units", "requirements", "assays", "qc_records",
            "observations", "inventory_records",
        )
    )
    expected_index = 4 * total_reg + len(requirements) + len(report["qc_records"]) + len(assays)
    if budget.get("index_work") != expected_index:
        raise ValueError(f"source native report {label} budget.index_work inconsistent")

    expected_graph = sum(1 + len(u.get("assignment_component_ids", ())) for u in units) + len(strata) * len(arms)
    for arm in arms:
        alloc_ids = arm.get("allocated_unit_ids", ())
        anal_ids = arm.get("analyzed_unit_ids", ())
        alloc_inc = sum(len(units_by_id[uid]["assignment_component_ids"]) for uid in alloc_ids if uid in units_by_id)
        anal_inc = sum(len(units_by_id[uid]["assignment_component_ids"]) for uid in anal_ids if uid in units_by_id)
        expected_graph += 2 + 3 * len(alloc_ids) + 2 * len(anal_ids) + 2 * alloc_inc + anal_inc
    if budget.get("graph_work") != expected_graph:
        raise ValueError(f"source native report {label} budget.graph_work inconsistent")

    expected_req_by_domain = {d: 0 for d in EMPIRICAL_DOMAINS}
    expected_cand_by_domain = {
        d: len(_required_roles_for_domain(report, d)) * len(arms)
        for d in EMPIRICAL_DOMAINS
    }
    expected_sched = sum(len(r.get("schedule", ())) for r in requirements)
    expected_common = sum(len(arms_by_id[r["arm_id"]].get("analyzed_unit_ids", ())) for r in requirements if r.get("arm_id") in arms_by_id)
    expected_analyzed = sum(len(a.get("analyzed_unit_ids", ())) for a in arms)
    for r in requirements:
        arm = arms_by_id.get(r.get("arm_id"))
        if arm is None:
            continue
        uc = len(arm.get("analyzed_unit_ids", ()))
        sched_n = len(r.get("schedule", ()))
        dom = r.get("domain")
        if dom in expected_req_by_domain:
            expected_req_by_domain[dom] += sched_n * uc
        if dom == D4 and r.get("role") == "longitudinal_clone_expansion":
            expected_analyzed += uc
        elif dom == D5 and r.get("role") == "organ_examined_incidence":
            expected_analyzed += uc * sched_n
    gates = report["evidence_gates"]
    if budget.get("required_combinations_by_domain") != expected_req_by_domain:
        raise ValueError(f"source native report {label} budget.required_combinations_by_domain inconsistent")
    if budget.get("candidate_scopes_by_domain") != expected_cand_by_domain:
        raise ValueError(f"source native report {label} budget.candidate_scopes_by_domain inconsistent")
    dom_res = report["resource_usage"].get("domain_resource_accounting", {})
    for d in EMPIRICAL_DOMAINS:
        dr = dom_res.get(d, {})
        if (
            dr.get("required_combinations") != expected_req_by_domain[d]
            or dr.get("candidate_scopes") != expected_cand_by_domain[d]
            or dr.get("blocking_reasons") != len(gates[d].get("blocking_reasons", ()))
        ):
            raise ValueError(f"source native report {label} domain_resource_accounting[{d}] inconsistent")
    d4_clones = {o.get("clone_id") for o in observations if o.get("domain") == D4 and o.get("clone_id") is not None}
    expected_clones = len(d4_clones) + sum(1 for o in observations if o.get("domain") == D4)
    expected_lesions = sum(1 for o in observations if o.get("domain") in {D2, D3})
    expected_pathology = sum(1 for o in observations if o.get("domain") == D5)
    expected_terminal = len(units) + sum(
        1 for o in observations if o.get("domain") == D5 and o.get("role") == "terminal_disposition_ascertainment"
    )
    path_organs = report["research_scope"].get("pathology_scope", {}).get("organ_tissue_ids", ())
    expected_organ = (
        len(path_organs)
        + sum(len(a.get("covered_organ_tissue_ids", ())) for a in assays)
        + sum(1 for o in observations if o.get("organ_tissue_id") is not None)
    )
    for key, exp in (
        ("schedule_work", expected_sched),
        ("common_completer_work", expected_common),
        ("analyzed_unit_work", expected_analyzed),
        ("clone_work", expected_clones),
        ("lesion_work", expected_lesions),
        ("pathology_work", expected_pathology),
        ("terminal_work", expected_terminal),
        ("organ_tissue_work", expected_organ),
    ):
        if budget.get(key) != exp:
            raise ValueError(f"source native report {label} budget.{key} inconsistent")

    for ind_row in report["independence_accounting"]:
        arm = arms_by_id.get(ind_row.get("arm_id"))
        if arm is None:
            raise ValueError(f"source native report {label} independence_accounting arm_id inconsistent")
        for field_ids, field_n in (("allocated_unit_ids", "allocated_independent_component_n"), ("analyzed_unit_ids", "analyzed_independent_component_n")):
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
    for row in report["observation_assessments"]:
        orig = obs_by_id.get(row.get("observation_id"))
        if orig is not None:
            for k, v in orig.items():
                if not _strict_json.json_exact_equal(row.get(k), v):
                    raise ValueError(f"source native report {label} observation_assessments.{k} inconsistent")
        expected_status = "measured_eligible" if row.get("status") == "measured" and not row.get("blocking_codes") else "not_measured_or_ineligible"
        if row.get("empirical_status") != expected_status:
            raise ValueError(f"source native report {label} observation_assessments.empirical_status inconsistent")

    cd = report.get("cessation_design")
    cs = report.get("cessation_summary")
    if cd is not None and cs is not None:
        for field in ("activity_clearance", "vector_persistence", "edit_persistence", "lesion_clone_persistence", "late_surveillance"):
            if cs.get(field) != cd.get(field):
                raise ValueError(f"source native report {label} cessation_summary.{field} inconsistent")

    gates = report["evidence_gates"]
    summaries = report["domain_summaries"]
    if gates[D1].get("gate_passed_for_research_evidence"):
        ctl_scope = report["research_scope"].get("control_scope", {})
        for arm in arms:
            ck = arm.get("control_kind")
            if ck and ck in ctl_scope and ctl_scope[ck].get("required") is not True:
                raise ValueError(f"source native report {label} research_scope.control_scope inconsistent")

    obs_by_domain: dict[str, list[Mapping[str, Any]]] = {d: [] for d in EMPIRICAL_DOMAINS}
    for o in observations:
        if o.get("domain") in obs_by_domain:
            obs_by_domain[o["domain"]].append(o)
    for domain in EMPIRICAL_DOMAINS:
        s = summaries[domain]
        gc = s.get("gap_count")
        gaps_list = s.get("gaps")
        if type(gc) is not int or not isinstance(gaps_list, list) or s.get("gaps_truncated") is not (gc > len(gaps_list)):
            raise ValueError(f"source native report {label} domain_summaries.{domain} gap mirror inconsistent")
        if gates[domain].get("gate_passed_for_research_evidence"):
            if gc != 0 or s.get("fulfilled_role_slot_count") != s.get("required_role_slot_count"):
                raise ValueError(f"source native report {label} domain_summaries.{domain} passing slot/gap mirror inconsistent")
    d2_counts: dict[str, int] = {}
    for o in obs_by_domain[D2]:
        d2_counts[o["structural_event_class"]] = d2_counts.get(o["structural_event_class"], 0) + 1
    if summaries[D2].get("structural_event_class_counts") != d2_counts:
        raise ValueError(f"source native report {label} domain_summaries.{D2}.structural_event_class_counts inconsistent")
    d3_origins: dict[str, int] = {}
    for o in obs_by_domain[D3]:
        d3_origins[o["lesion_origin"]] = d3_origins.get(o["lesion_origin"], 0) + 1
    if summaries[D3].get("lesion_origin_counts") != d3_origins:
        raise ValueError(f"source native report {label} domain_summaries.{D3}.lesion_origin_counts inconsistent")
    d4_clone_n = len({o.get("clone_id") for o in obs_by_domain[D4] if o.get("clone_id") is not None})
    if summaries[D4].get("distinct_clone_n") != d4_clone_n:
        raise ValueError(f"source native report {label} domain_summaries.{D4}.distinct_clone_n inconsistent")
    d5_conf: dict[str, int] = {}
    for o in obs_by_domain[D5]:
        d5_conf[o["pathology_confirmation_status"]] = d5_conf.get(o["pathology_confirmation_status"], 0) + 1
    if summaries[D5].get("pathology_confirmation_counts") != d5_conf:
        raise ValueError(f"source native report {label} domain_summaries.{D5}.pathology_confirmation_counts inconsistent")
    expected_late_mirror = None if cd is None else cd["late_surveillance"]["late_risk_sets"]
    if summaries[D6].get("late_risk_set_mirror") != expected_late_mirror:
        raise ValueError(f"source native report {label} domain_summaries.{D6}.late_risk_set_mirror inconsistent")

    rc = report["research_completeness"]
    for flag in (
        "research_only", "scoped_human_review_only", "completeness_floor_is_not_power",
        "no_interaction_or_risk_score", "no_treatment_recommendation", "no_survival_or_risk_model",
    ):
        if rc.get(flag) is not True:
            raise ValueError(f"source native report {label} research_completeness.{flag} inconsistent")
    if rc.get("independent_unit_floor") != 2:
        raise ValueError(f"source native report {label} research_completeness.independent_unit_floor inconsistent")


_REPORT_SPEC = _core.EmpiricalReportSpec(
    schema_id=SCHEMA_ID,
    label="genomic-instability oncogenic empirical",
    analysis_kind=ANALYSIS_KIND,
    domains=EMPIRICAL_DOMAINS,
    domain_codes=DOMAIN_CODES,
    domain_ledger_keys=DOMAIN_LEDGER_KEYS,
    core_domain_codes=CORE_CODES,
    reject_unexpected_report_keys=True,
    required_report_keys=(
        "schema_id", "input_schema_id", "analysis_kind", "scope_key", "research_only",
        "dataset_id", "scope_id", "scope_provenance", "scope_authenticated", "species_id",
        "taxonomic_class", "model_id", "branch_id", "tissue_or_organ_id", "population_id",
        "population_description", "model_class", "design_class", "unit_kind", "time_origin_id",
        "time_unit", "maximum_followup", "index_exposure", "research_scope",
        "design_reporting_inventory", "observational_design", "cessation_design",
        "cessation_summary", "dataset_provenance", "strata", "arms", "assignment_components",
        "units", "requirements", "assays", "qc_records", "observations", "inventory_records",
        "evidence_ledger", "input_summary", "independence_accounting",
        "allocation_conservation", "domain_summaries", "evidence_gates",
        "observation_assessments", "qc_assessments", "research_completeness", "claim_flags",
        "readiness", "nonclaims", "resource_usage", "limitations", "method_limitations",
    ),
    registry_fields=(
        "strata", "arms", "assignment_components", "units", "requirements", "assays", "qc_records",
        "observations", "inventory_records",
    ),
    object_fields=(
        "index_exposure", "research_scope", "design_reporting_inventory", "dataset_provenance",
    ),
    input_schema_id=INPUT_SCHEMA_ID,
    input_schema_id_in_report=True,
    scope_key=SCOPE_KEY,
    claim_keys=CLAIM_KEYS,
    nonclaims=NONCLAIMS,
    method_limitations=LIMITATIONS,
    expected_readiness_reasons=(NONCLAIMS["scoped_review_only"], NONCLAIMS["declared_provenance_unverified"]),
    native_model_classes=NATIVE_MODEL_CLASSES,
    native_design_classes=NATIVE_DESIGN_CLASSES,
    registry_count_fields=(
        "strata", "arms", "assignment_components", "units", "requirements", "assays", "qc_records",
        "observations", "inventory_records",
    ),
    limit_keys={"max_diagnostic_sample_limit": "DIAGNOSTIC_SAMPLE_LIMIT"},
    record_kind_extractor=_count_record_kinds,
    extra_verifier=_verify_wave28_extras,
)


def _validate_emitted_report(document: Mapping[str, Any], *, source_id: str = "native report") -> dict[str, Any]:
    """Structurally verify emitted genomic-instability report without re-running _build_report."""
    report = _mapping(document, f"source {source_id}")
    if "arms" in report and isinstance(report["arms"], Sequence) and not isinstance(report["arms"], (str, bytes, bytearray)):
        for index, arm in enumerate(report["arms"]):
            if isinstance(arm, Mapping) and not isinstance(arm.get("arm_id"), str):
                raise ValueError(f"source {source_id} arms[{index}].arm_id must be a string")
    if "requirements" in report and isinstance(report["requirements"], Sequence) and not isinstance(report["requirements"], (str, bytes, bytearray)):
        for index, req in enumerate(report["requirements"]):
            if isinstance(req, Mapping) and not isinstance(req.get("arm_id"), str):
                raise ValueError(f"source {source_id} requirements[{index}].arm_id must be a string")
    _core.verify_emitted_report_v1(
        document,
        _REPORT_SPEC,
        source_id=source_id,
        limits={
            "MAX_INPUT_BYTES": MAX_INPUT_BYTES,
            "MAX_OUTPUT_BYTES": MAX_OUTPUT_BYTES,
            "MAX_PREFLIGHT_ALLOCATION_ESTIMATE": MAX_PREFLIGHT_ALLOCATION_ESTIMATE,
            "MAX_JSON_NESTING": MAX_JSON_NESTING,
            "MAX_JSON_NODES": MAX_JSON_NODES,
            "MAX_JSON_INTEGER_DIGITS": MAX_JSON_INTEGER_DIGITS,
            "MAX_DECIMAL_DIGITS": MAX_DECIMAL_DIGITS,
            "MAX_JSON_STRING_CHARS": MAX_JSON_STRING_CHARS,
            "MAX_JSON_KEY_CHARS": MAX_JSON_KEY_CHARS,
            "MAX_STRATA": MAX_STRATA,
            "MAX_ARMS": MAX_ARMS,
            "MAX_ASSIGNMENT_COMPONENTS": MAX_ASSIGNMENT_COMPONENTS,
            "MAX_UNITS": MAX_UNITS,
            "MAX_REQUIREMENTS": MAX_REQUIREMENTS,
            "MAX_ASSAYS": MAX_ASSAYS,
            "MAX_QC_RECORDS": MAX_QC_RECORDS,
            "MAX_OBSERVATIONS": MAX_OBSERVATIONS,
            "MAX_INVENTORY_RECORDS": MAX_INVENTORY_RECORDS,
            "MAX_OBSERVATIONS_PER_UNIT": MAX_OBSERVATIONS_PER_UNIT,
            "MAX_SCHEDULE_ASSESSMENTS": MAX_SCHEDULE_ASSESSMENTS,
            "MAX_ORGAN_TISSUE_IDS": MAX_ORGAN_TISSUE_IDS,
            "MAX_COMPONENT_SET": MAX_COMPONENT_SET,
            "MAX_NOMINATED_LOCI": MAX_NOMINATED_LOCI,
            "MAX_LATE_RISK_SETS": MAX_LATE_RISK_SETS,
            "MAX_REQUIRED_COMBINATIONS": MAX_REQUIRED_COMBINATIONS,
            "MAX_CANDIDATE_SCOPES": MAX_CANDIDATE_SCOPES,
            "MAX_INDEX_WORK": MAX_INDEX_WORK,
            "MAX_GRAPH_WORK": MAX_GRAPH_WORK,
            "MAX_ANALYZED_UNIT_WORK": MAX_ANALYZED_UNIT_WORK,
            "MAX_COMMON_COMPLETERS": MAX_COMMON_COMPLETERS,
            "MAX_SCHEDULE_WORK": MAX_SCHEDULE_WORK,
            "MAX_CLONE_WORK": MAX_CLONE_WORK,
            "MAX_LESION_WORK": MAX_LESION_WORK,
            "MAX_PATHOLOGY_WORK": MAX_PATHOLOGY_WORK,
            "MAX_TERMINAL_WORK": MAX_TERMINAL_WORK,
            "MAX_ORGAN_TISSUE_WORK": MAX_ORGAN_TISSUE_WORK,
            "MAX_BLOCKING_REASONS": MAX_BLOCKING_REASONS,
            "MAX_BLOCKING_REASON_BYTES": MAX_BLOCKING_REASON_BYTES,
            "MAX_BLOCKING_REASON_TEXT_BYTES": MAX_BLOCKING_REASON_TEXT_BYTES,
            "DIAGNOSTIC_SAMPLE_LIMIT": DIAGNOSTIC_SAMPLE_LIMIT,
            "MAX_GAPS_RETAINED": MAX_GAPS_RETAINED,
        },
        nonclaims=NONCLAIMS,
        limitations=LIMITATIONS,
    )
    return document


def encode_genomic_instability_oncogenic_empirical(report: Mapping[str, Any], *, validate: bool = True) -> bytes:
    """Single-pass bounded canonical encode plus newline, structurally validating emitted output when enabled."""
    if MAX_OUTPUT_BYTES < 1:
        raise ValueError("genomic-instability oncogenic empirical report cannot fit a trailing newline")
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







