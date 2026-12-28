"""Deterministic, offline, research-only pigmentation evidence intake.

Only declared independent biological units contribute n. A report is scoped to
one species/model, one target tissue (skin, hair follicle, or iris/eye), and one
anatomical site; species, tissues, and sites are never pooled. All seven native
pigmentation evidence domains are implemented with declared, unverified direct
records; measured-looking declarations remain unauthenticated.
"""

from __future__ import annotations

import copy
import json
import math
from collections.abc import Mapping, Sequence
from decimal import Decimal, localcontext
from pathlib import Path
from typing import Any

from . import _empirical_core, _strict_json

SCHEMA_ID = "baseevidence-pigmentation-evidence/1"
INPUT_SCHEMA_ID = "baseevidence-pigmentation-evidence-input/1"

VISIBLE_COLOR_DOMAIN = "pigmentation_evidence.visible_color_phenotype"  # SECRETS-GUARD-IGNORE: schema vocabulary
MELANOCYTE_DOMAIN = "pigmentation_evidence.melanocyte_and_melanin_state"  # SECRETS-GUARD-IGNORE: schema vocabulary
CLONAL_DOMAIN = "pigmentation_evidence.clonal_spatial_distribution"  # SECRETS-GUARD-IGNORE: schema vocabulary
GENOMIC_DOMAIN = "pigmentation_evidence.genomic_chromatin_safety"  # SECRETS-GUARD-IGNORE: schema vocabulary
TISSUE_FUNCTION_DOMAIN = "pigmentation_evidence.tissue_specific_function"  # SECRETS-GUARD-IGNORE: schema vocabulary
ONCOGENIC_DOMAIN = "pigmentation_evidence.oncogenic_outcomes"  # SECRETS-GUARD-IGNORE: schema vocabulary
DURABILITY_DOMAIN = "pigmentation_evidence.post_withdrawal_durability"  # SECRETS-GUARD-IGNORE: schema vocabulary

VISIBLE_COLOR_ROLE_BY_TISSUE = {
    "skin": "direct_visible_color_skin",
    "hair_follicle": "direct_visible_color_hair_shaft",
    "iris_eye": "direct_visible_color_iris",
}
VISIBLE_COLOR_ROLES = frozenset(VISIBLE_COLOR_ROLE_BY_TISSUE.values())

DOMAIN_DIRECT_ROLES = {
    VISIBLE_COLOR_DOMAIN: VISIBLE_COLOR_ROLES,
    MELANOCYTE_DOMAIN: frozenset({
        "direct_melanocyte_density_or_fraction",
        "direct_eumelanin_content",
        "direct_pheomelanin_content",
        "direct_old_new_melanin_fraction",
        "direct_lineage_identity_retention",
    }),
    CLONAL_DOMAIN: frozenset({
        "direct_melanocyte_compartment_distribution",
        "direct_pigment_compartment_distribution",
        "direct_spatial_coverage",
        "direct_labeled_clone_partition",
    }),
    GENOMIC_DOMAIN: frozenset({
        "direct_dna_damage",
        "direct_mutation_burden",
        "direct_copy_number_or_karyotype",
        "direct_chromatin_accessibility",
        "direct_heterochromatin_integrity",
        "direct_on_target_sequence_outcome",
        "direct_off_target_sequence_outcome",
        "direct_tp53_or_oncogene_clonal_selection",
        "direct_integration_site_profile",
        "direct_locus_specific_chromatin_off_target",
        "direct_repeat_heterochromatin_off_target",
        "direct_uv_photoproduct_or_mutation",
    }),
    TISSUE_FUNCTION_DOMAIN: frozenset({
        "direct_tewl",
        "direct_barrier_recovery_challenge",
        "direct_uv_erythema_response",
        "direct_hair_fiber_growth_rate",
        "direct_follicle_cycle_anagen_telogen",
        "direct_quantitative_pupillometry",
        "direct_visual_function",
        "direct_ocular_structural_safety",
    }),
    ONCOGENIC_DOMAIN: frozenset({
        "direct_organ_histopathology",
        "direct_lesion_histopathology",
        "direct_standardized_target_organ_surveillance",
        "direct_cause_adjudication",
    }),
}
DOMAIN_DIRECT_ROLES[DURABILITY_DOMAIN] = frozenset().union(
    DOMAIN_DIRECT_ROLES[VISIBLE_COLOR_DOMAIN],
    DOMAIN_DIRECT_ROLES[MELANOCYTE_DOMAIN],
    DOMAIN_DIRECT_ROLES[CLONAL_DOMAIN],
    DOMAIN_DIRECT_ROLES[GENOMIC_DOMAIN],
    DOMAIN_DIRECT_ROLES[TISSUE_FUNCTION_DOMAIN],
)
ROLE_PRIMARY_DOMAIN = {
    role: domain
    for domain in (
        VISIBLE_COLOR_DOMAIN,
        MELANOCYTE_DOMAIN,
        CLONAL_DOMAIN,
        GENOMIC_DOMAIN,
        TISSUE_FUNCTION_DOMAIN,
    )
    for role in DOMAIN_DIRECT_ROLES[domain]
}
PROXY_ENDPOINT_ROLES = frozenset({
    "melanin_index",
    "erythema_index",
    "fitzpatrick_baseline_class",
    "visual_shade_grade",
    "uncalibrated_consumer_photograph",
    "hair_dye_or_coating",
    "iris_color_description",
    "chromophore_map",
    "model_color_output",
    "single_scalar_luminance",
    "tyrosinase_activity_or_inhibition",
    "l_dopa_oxidase_activity",
    "gene_expression_marker",
    "melanosome_count",
    "whole_tissue_unpurified_pigment",
    "uv_dose_only",
    "editing_efficiency",
    "in_silico_offtarget_prediction",
    "p53_immunohistochemistry_only",
    "hair_count_or_density",
    "dermal_papilla_marker_expression",
    "anterior_segment_oct_thickness",
    "intraocular_pressure_only",
    "visual_acuity_only",
    "patient_reported_outcome",
    "simulator_output",
    "bulk_variant_allele_fraction",
    "single_region_coverage",
    "old_hair_shaft_total_pigment",
    "total_melanin_only_for_composition",
    "subject_report",
    "bulk_rna_expression",
    "single_cell_expression_cluster",
    "inferred_phylogeny",
    "uncalibrated_image_segmentation",
    "whole_tissue_average",
    "region_mean_average",
    "no_tumor_observation",
    "uv_exposure_scalar_only",
    "other_measurement",
})
DOMAIN_ALLOWED_ENDPOINT_ROLES = {
    domain: DOMAIN_DIRECT_ROLES[domain] | PROXY_ENDPOINT_ROLES for domain in DOMAIN_DIRECT_ROLES
}

EMPIRICAL_DOMAINS = (
    VISIBLE_COLOR_DOMAIN,
    MELANOCYTE_DOMAIN,
    CLONAL_DOMAIN,
    GENOMIC_DOMAIN,
    TISSUE_FUNCTION_DOMAIN,
    ONCOGENIC_DOMAIN,
    DURABILITY_DOMAIN,
)
DOMAIN_LEDGER_KEYS = {
    VISIBLE_COLOR_DOMAIN: "visible_color_phenotype",  # SECRETS-GUARD-IGNORE: schema vocabulary
    MELANOCYTE_DOMAIN: "melanocyte_and_melanin_state",
    CLONAL_DOMAIN: "clonal_spatial_distribution",  # SECRETS-GUARD-IGNORE: schema vocabulary
    GENOMIC_DOMAIN: "genomic_chromatin_safety",  # SECRETS-GUARD-IGNORE: schema vocabulary
    TISSUE_FUNCTION_DOMAIN: "tissue_specific_function",
    ONCOGENIC_DOMAIN: "oncogenic_outcomes",
    DURABILITY_DOMAIN: "post_withdrawal_durability",  # SECRETS-GUARD-IGNORE: schema vocabulary
}

D5_SUBGATE_BY_TISSUE = {
    "skin": "pigmentation_evidence.tissue_specific_function.skin_barrier_photoprotection",  # SECRETS-GUARD-IGNORE: schema vocabulary
    "hair_follicle": "pigmentation_evidence.tissue_specific_function.hair_follicle_function",  # SECRETS-GUARD-IGNORE: schema vocabulary
    "iris_eye": "pigmentation_evidence.tissue_specific_function.iris_visual_function",  # SECRETS-GUARD-IGNORE: schema vocabulary
}

TISSUE_KINDS = frozenset(VISIBLE_COLOR_ROLE_BY_TISSUE)
MODEL_CLASSES = frozenset({"human", "animal"})
INTENDED_USES = frozenset({"cosmetic_pigmentation"})

COMPARTMENT_KINDS_BY_TISSUE = {
    "skin": frozenset({"epidermal_melanocyte_compartment", "epidermal_basal_layer"}),
    "hair_follicle": frozenset({"hair_bulb_matrix", "hair_shaft", "hair_bulge"}),
    "iris_eye": frozenset({"anterior_iris_stroma", "posterior_iris_pigment_epithelium"}),
}
ALL_COMPARTMENT_KINDS = frozenset().union(*COMPARTMENT_KINDS_BY_TISSUE.values())

UNIT_SEX_VALUES = frozenset({"female", "male", "mixed", "unknown"})
UNIT_AGE_COHORT_CLASSES = frozenset({"pediatric", "adult", "older_adult", "other", "mixed", "unknown"})
BASELINE_PIGMENTATION_CLASSES = frozenset({"light", "medium", "dark", "other", "mixed", "unknown"})
UNKNOWN_METADATA_TOKENS = frozenset({"unknown", "unspecified", "mixed", "n/a", "na", "none"})

COMPARATOR_CONTROL_CLASSES = frozenset({
    "negative_control",
    "active_comparator",
    "positive_hazard_reference",
    "young_reference",
})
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
    "active_comparator": frozenset({"active_comparator"}),
    "positive_hazard_reference": frozenset({"hazard_control", "positive_reference"}),
    "young_reference": frozenset({"young_reference"}),
}

BASELINE_VISIBLE_COLOR = "baseline_visible_color"
FINAL_VISIBLE_COLOR = "final_visible_color"
D1_MEASUREMENT_KINDS = frozenset({BASELINE_VISIBLE_COLOR, FINAL_VISIBLE_COLOR})
D1_PHASES = {
    BASELINE_VISIBLE_COLOR: ("baseline", True),
    FINAL_VISIBLE_COLOR: ("final", False),
}
BASELINE_GENERIC = "baseline_measurement"
FINAL_GENERIC = "final_measurement"
GENERIC_MEASUREMENT_KINDS = frozenset({BASELINE_GENERIC, FINAL_GENERIC})
GENERIC_PHASES = {
    BASELINE_GENERIC: ("baseline", True),
    FINAL_GENERIC: ("final", False),
}

D1_ASSAY_KIND = "calibrated_multi_channel_visible_color_assay"  # SECRETS-GUARD-IGNORE: schema vocabulary
D1_QC_KIND = "visible_color_calibration_qc"  # SECRETS-GUARD-IGNORE: schema vocabulary
DOMAIN_ASSAY_KIND = {
    VISIBLE_COLOR_DOMAIN: D1_ASSAY_KIND,
    MELANOCYTE_DOMAIN: "direct_melanocyte_melanin_assay",  # SECRETS-GUARD-IGNORE: schema vocabulary
    CLONAL_DOMAIN: "direct_compartment_spatial_clone_assay",  # SECRETS-GUARD-IGNORE: schema vocabulary
    GENOMIC_DOMAIN: "direct_genomic_chromatin_safety_assay",  # SECRETS-GUARD-IGNORE: schema vocabulary
    TISSUE_FUNCTION_DOMAIN: "direct_tissue_specific_function_assay",  # SECRETS-GUARD-IGNORE: schema vocabulary
    ONCOGENIC_DOMAIN: "direct_oncogenic_surveillance_pathology_assay",  # SECRETS-GUARD-IGNORE: schema vocabulary
    DURABILITY_DOMAIN: "direct_post_withdrawal_durability_assay",  # SECRETS-GUARD-IGNORE: schema vocabulary
}
DOMAIN_QC_KIND = {
    VISIBLE_COLOR_DOMAIN: D1_QC_KIND,
    MELANOCYTE_DOMAIN: "direct_melanocyte_melanin_assay_qc",  # SECRETS-GUARD-IGNORE: schema vocabulary
    CLONAL_DOMAIN: "direct_compartment_spatial_clone_assay_qc",  # SECRETS-GUARD-IGNORE: schema vocabulary
    GENOMIC_DOMAIN: "direct_genomic_chromatin_safety_assay_qc",  # SECRETS-GUARD-IGNORE: schema vocabulary
    TISSUE_FUNCTION_DOMAIN: "direct_tissue_specific_function_assay_qc",  # SECRETS-GUARD-IGNORE: schema vocabulary
    ONCOGENIC_DOMAIN: "direct_oncogenic_surveillance_pathology_assay_qc",  # SECRETS-GUARD-IGNORE: schema vocabulary
    DURABILITY_DOMAIN: "direct_post_withdrawal_durability_assay_qc",  # SECRETS-GUARD-IGNORE: schema vocabulary
}
D1_EXTRA_ASSAY_FIELDS = {
    "method_id",
    "color_space",
    "illuminant",
    "observer_geometry",
    "device",
    "calibration_reference",
    "color_channels",
    "native_unit",
}

D2_DENSITY_ROLE = "direct_melanocyte_density_or_fraction"  # SECRETS-GUARD-IGNORE: schema vocabulary
D2_EUMELANIN_ROLE = "direct_eumelanin_content"
D2_PHEOMELANIN_ROLE = "direct_pheomelanin_content"
D2_OLD_NEW_ROLE = "direct_old_new_melanin_fraction"  # SECRETS-GUARD-IGNORE: schema vocabulary
D2_LINEAGE_ROLE = "direct_lineage_identity_retention"
D2_CORE_ROLES = frozenset({D2_DENSITY_ROLE, D2_EUMELANIN_ROLE, D2_PHEOMELANIN_ROLE})
D2_FRACTION_ROLES = frozenset({D2_OLD_NEW_ROLE, D2_LINEAGE_ROLE})

D3_MELANOCYTE_DISTRIBUTION_ROLE = "direct_melanocyte_compartment_distribution"  # SECRETS-GUARD-IGNORE: schema vocabulary
D3_PIGMENT_DISTRIBUTION_ROLE = "direct_pigment_compartment_distribution"  # SECRETS-GUARD-IGNORE: schema vocabulary
D3_SPATIAL_COVERAGE_ROLE = "direct_spatial_coverage"  # SECRETS-GUARD-IGNORE: schema vocabulary
D3_CLONE_PARTITION_ROLE = "direct_labeled_clone_partition"  # SECRETS-GUARD-IGNORE: schema vocabulary
D3_CORE_ROLES = frozenset({
    D3_MELANOCYTE_DISTRIBUTION_ROLE,
    D3_PIGMENT_DISTRIBUTION_ROLE,
    D3_SPATIAL_COVERAGE_ROLE,
})
D3_FRACTION_ROLES = frozenset({
    D3_MELANOCYTE_DISTRIBUTION_ROLE,
    D3_PIGMENT_DISTRIBUTION_ROLE,
    D3_SPATIAL_COVERAGE_ROLE,
})

D4_DNA_DAMAGE_ROLE = "direct_dna_damage"
D4_MUTATION_ROLE = "direct_mutation_burden"  # SECRETS-GUARD-IGNORE: schema vocabulary
D4_CNV_ROLE = "direct_copy_number_or_karyotype"  # SECRETS-GUARD-IGNORE: schema vocabulary
D4_ACCESSIBILITY_ROLE = "direct_chromatin_accessibility"  # SECRETS-GUARD-IGNORE: schema vocabulary
D4_HETEROCHROMATIN_ROLE = "direct_heterochromatin_integrity"
D4_ON_TARGET_ROLE = "direct_on_target_sequence_outcome"  # SECRETS-GUARD-IGNORE: schema vocabulary
D4_OFF_TARGET_ROLE = "direct_off_target_sequence_outcome"  # SECRETS-GUARD-IGNORE: schema vocabulary
D4_TP53_ROLE = "direct_tp53_or_oncogene_clonal_selection"  # SECRETS-GUARD-IGNORE: schema vocabulary
D4_INTEGRATION_ROLE = "direct_integration_site_profile"  # SECRETS-GUARD-IGNORE: schema vocabulary
D4_LOCUS_OFF_TARGET_ROLE = "direct_locus_specific_chromatin_off_target"  # SECRETS-GUARD-IGNORE: schema vocabulary
D4_REPEAT_OFF_TARGET_ROLE = "direct_repeat_heterochromatin_off_target"  # SECRETS-GUARD-IGNORE: schema vocabulary
D4_UV_ROLE = "direct_uv_photoproduct_or_mutation"  # SECRETS-GUARD-IGNORE: schema vocabulary
D4_CORE_ROLES = frozenset({
    D4_DNA_DAMAGE_ROLE,
    D4_MUTATION_ROLE,
    D4_CNV_ROLE,
    D4_ACCESSIBILITY_ROLE,
    D4_HETEROCHROMATIN_ROLE,
})

D2_QC_COMPONENTS = (
    "blank",
    "cell_composition",
    "observer_agreement",
    "recovery",
    "sampling",
    "standard_curve",
)
D3_QC_COMPONENTS = ("compartment_completeness", "sampled_area_or_cells")
D3_CLONAL_QC_COMPONENTS = ("false_positive_false_negative", "label_efficiency")
D4_QC_COMPONENTS = (
    "accessibility_quality",
    "cell_composition",
    "heterochromatin_repeat_control",
    "same_batch_control",
)

D5_REQUIRED_ROLES_BY_TISSUE = {
    "skin": frozenset({
        "direct_tewl",
        "direct_barrier_recovery_challenge",
        "direct_uv_erythema_response",
    }),
    "hair_follicle": frozenset({
        "direct_hair_fiber_growth_rate",
        "direct_follicle_cycle_anagen_telogen",
    }),
    "iris_eye": frozenset({
        "direct_quantitative_pupillometry",
        "direct_visual_function",
        "direct_ocular_structural_safety",
    }),
}
D5_QC_COMPONENTS_BY_TISSUE = {
    "skin": ("barrier_function_qc", "blinded_assessment_qc", "uv_challenge_qc"),
    "hair_follicle": ("blinded_staging_qc", "clipped_area_qc"),
    "iris_eye": ("ocular_exam_blinding_qc", "pupillometry_qc", "visual_function_qc"),
}
D5_IRIS_REQUIRED_STRUCTURAL_COMPONENTS = (
    "slit_lamp_anterior_segment_exam",
    "intraocular_pressure",
    "dilated_fundus_uveal_exam",
)
D1_VISIBLE_COLOR_SPECIMEN_CONTEXT_BY_TISSUE = {
    "skin": "in_vivo_target_site",
    "hair_follicle": "newly_grown_hair",
    "iris_eye": "in_vivo_target_site",
}
D1_VISIBLE_COLOR_COMPARTMENT_KINDS_BY_TISSUE = {
    "skin": frozenset({"epidermal_melanocyte_compartment", "epidermal_basal_layer"}),
    "hair_follicle": frozenset({"hair_shaft"}),
    "iris_eye": frozenset({"anterior_iris_stroma"}),
}
TISSUE_COMPATIBLE_DIRECT_SPECIMEN_CONTEXTS = {
    "skin": frozenset({"in_vivo_target_site", "fresh_tissue_from_target_site"}),
    "hair_follicle": frozenset({
        "in_vivo_target_site",
        "fresh_tissue_from_target_site",
        "newly_grown_hair",
    }),
    "iris_eye": frozenset({"in_vivo_target_site", "fresh_tissue_from_target_site"}),
}
D4_OFF_TARGET_ROLES = frozenset({
    D4_OFF_TARGET_ROLE,
    D4_LOCUS_OFF_TARGET_ROLE,
    D4_REPEAT_OFF_TARGET_ROLE,
})
D5_SKIN_ACTION_ALLOWED = frozenset({"tewl", "barrier_recovery", "tewl_and_barrier_recovery"})
D5_SKIN_SUBGATE_DETAIL_KEYS = frozenset({
    "barrier_challenge_protocol",
    "barrier_methods",
    "blinded_assessment",
    "device_description",
    "protocol_description",
    "tewl_conditions",
    "uv_challenge",
})
D5_HAIR_SUBGATE_DETAIL_KEYS = frozenset({
    "blinded_assessment",
    "clipped_area_definition",
    "device_description",
    "magnification_device",
    "protocol_description",
})
D5_IRIS_SUBGATE_DETAIL_KEYS = frozenset({
    "blinded_or_central_review",
    "ocular_structural_components",
    "protocol_description",
    "pupillometry_conditions",
    "visual_function_method",
})

D6_SKIN_HAIR_LESION_KINDS = (
    "invasive_melanoma",
    "melanocytic_atypia_or_dysplasia",
    "melanocytic_hyperplasia",
    "melanoma_in_situ",
    "non_melanoma_skin_cancer",
    "other_malignancy",
)
D6_IRIS_LESION_KINDS = (
    "melanocytic_hyperplasia_atypia_or_dysplasia",
    "other_malignancy",
    "other_ocular_malignancy",
    "uveal_or_iris_melanoma",
)
D6_ALLOWED_LESION_KINDS = frozenset(D6_SKIN_HAIR_LESION_KINDS) | frozenset(D6_IRIS_LESION_KINDS) | frozenset({"teratoma", "other_lesion"})
D6_ORGAN_GRID = (
    "brain",
    "eye_uvea",
    "gut",
    "hematopoietic",
    "kidney",
    "liver",
    "lung",
    "pancreas",
    "skin",
)
D6_HUMAN_QC_COMPONENTS = (
    "disposition_reconciliation_qc",
    "examination_coverage_qc",
    "histopathology_review_qc",
)
D6_ANIMAL_QC_COMPONENTS = (
    "cause_adjudication_qc",
    "histopathology_blinding_qc",
    "necropsy_completeness_qc",
)
D6_HUMAN_ARM_FIELDS = {
    "arm_id",
    "enrolled",
    "randomized",
    "dosed",
    "completers",
    "withdrawn_or_lost",
    "died",
    "excluded",
}
D6_HUMAN_ARM_COUNTS = ("enrolled", "randomized", "dosed", "completers", "withdrawn_or_lost", "died", "excluded")
D6_ANIMAL_ARM_FIELDS = {"arm_id", "enrolled", "dosed", "surviving", "early_death", "necropsied", "excluded"}
D6_ANIMAL_ARM_COUNTS = ("enrolled", "dosed", "surviving", "early_death", "necropsied", "excluded")
D6_HUMAN_UNIT_FIELDS = {
    "unit_id",
    "arm_id",
    "enrolled",
    "randomized",
    "dosed",
    "completer",
    "withdrawn_or_lost",
    "died",
    "excluded",
    "disposition",
    "serious_adverse_event",
    "target_relevant_neoplasia",
}
D6_HUMAN_UNIT_FLAGS = ("enrolled", "randomized", "dosed", "completer", "withdrawn_or_lost", "died", "excluded", "serious_adverse_event", "target_relevant_neoplasia")
D6_HUMAN_DISPOSITIONS = frozenset({"completer", "withdrawn_or_lost", "died", "excluded"})
D6_ANIMAL_UNIT_FIELDS = {
    "unit_id",
    "arm_id",
    "enrolled",
    "dosed",
    "surviving",
    "early_death",
    "necropsied",
    "excluded",
    "terminal_disposition",
    "cause_adjudicated",
    "serious_adverse_event",
    "target_relevant_neoplasia",
}
D6_ANIMAL_UNIT_FLAGS = ("enrolled", "dosed", "surviving", "early_death", "necropsied", "excluded", "cause_adjudicated", "serious_adverse_event", "target_relevant_neoplasia")
D6_ANIMAL_DISPOSITIONS = frozenset({"surviving_necropsied", "early_death_necropsied", "excluded"})
D6_HAZARD_TRIGGER_MODALITIES = (
    "pluripotent_or_reprogramming_derived",
    "dna_editing",
    "integrating_vector",
    "cell_delivery",
    "uv_exposure",
)
D6_ALLOWED_HAZARD_KINDS = frozenset({"hazard_control", "positive_reference"})
D6_HAZARD_REFERENCE_STATUSES = frozenset({"informative_positive", "hollow", "noninformative", "unknown"})

POST_WITHDRAWAL_MEASUREMENT = "post_withdrawal_measurement"  # SECRETS-GUARD-IGNORE: schema vocabulary
POST_WITHDRAWAL_PHASES = {POST_WITHDRAWAL_MEASUREMENT: ("post_withdrawal", False)}
WITHDRAWAL_CONTROL_KINDS = frozenset({
    "mock_withdrawal",
    "vehicle_withdrawal",
    "sham_withdrawal",
    "delivery_vector_withdrawal",
})
D7_ARM_FIELDS = {
    "arm_id",
    "enrolled",
    "withdrawn",
    "excluded",
    "terminal_events",
    "nonresponse",
    "rebound",
    "loss_of_effect",
    "completers",
}
D7_ARM_COUNTS = ("enrolled", "withdrawn", "excluded", "terminal_events", "nonresponse", "rebound", "loss_of_effect", "completers")
D7_UNIT_FIELDS = {
    "unit_id",
    "arm_id",
    "enrolled",
    "withdrawn",
    "excluded",
    "terminal_event",
    "nonresponse",
    "rebound",
    "loss_of_effect",
    "completer",
    "disposition",
}
D7_UNIT_FLAGS = ("enrolled", "withdrawn", "excluded", "terminal_event", "nonresponse", "rebound", "loss_of_effect", "completer")
D7_DISPOSITIONS = frozenset({"completer", "withdrawn", "excluded", "terminal_event"})
WITHDRAWAL_METADATA_FIELDS = {
    "applicable",
    "withdrawal_start_time",
    "last_administration_time",
    "maintenance_after_withdrawal",
    "description",
}

SPECIMEN_CONTEXTS = frozenset({
    "in_vivo_target_site",
    "fresh_tissue_from_target_site",
    "newly_grown_hair",
    "retained_old_hair",
    "cultured_cells",
    "organoid",
    "ex_vivo",
    "other",
})
DIRECT_SPECIMEN_CONTEXTS = frozenset({
    "in_vivo_target_site",
    "fresh_tissue_from_target_site",
    "newly_grown_hair",
})

INTERVENTION_METADATA_FIELDS = {
    "description",
    "cell_delivery",
    "pluripotent_or_reprogramming_derived",
    "dna_editing",
    "epigenetic_or_transcriptional_editing",
    "sequence_modifying_editor_used",
    "integrating_vector",
    "uv_exposure",
    "systemic_exposure",
    "withdrawal",
}

MAX_INPUT_BYTES = 32_000_000
MAX_OUTPUT_BYTES = 64_000_000
MAX_JSON_NESTING = 128
MAX_JSON_NODES = 1_000_000
MAX_JSON_INTEGER_DIGITS = 4000
MAX_SITES = 16
MAX_COMPARTMENTS = 64
MAX_UNITS = 128
MAX_ARMS = 128
MAX_ENDPOINTS = 128
MAX_ASSAYS = 128
MAX_QC_RECORDS = 1024
MAX_OBSERVATIONS = 8192
MAX_OBSERVATIONS_PER_UNIT = 256
MAX_COLOR_CHANNELS = 16
MAX_CLONES = 64
MAX_UV_WAVELENGTHS = 64
MAX_LEDGER_ROWS = 1024
MAX_LESION_DEFINITIONS = 128
MAX_SCHEDULE_ASSESSMENTS = 128
MAX_GAPS_RETAINED = 512
MAX_REQUIRED_COMBINATIONS = 200_000
MAX_OBSERVATION_LOOKUPS = 500_000
MAX_BLOCKING_REASONS = 20_000
MAX_NATIVE_NUMBER = 1e300
_EXACT_NATIVE_DECIMAL_PRECISION = 4096

NONCLAIMS = {
    "visible_color_not_melanin_content": "Calibrated multi-channel visible color is a phenotype measurement and cannot substitute for direct melanocyte/melanin state; melanin content cannot substitute for visible color.",
    "melanin_content_not_visible_color": "Direct eumelanin/pheomelanin content and melanocyte counts cannot stand in for calibrated visible color.",
    "skin_hair_iris_not_transferable": "Skin, hair-follicle, and iris/eye evidence are separate tissue-scoped reports and cannot be combined or substituted.",
    "human_animal_not_transferable": "Human and animal evidence are separate species/model-scoped reports, and a human claim requires human evidence.",
    "genomic_chromatin_not_oncogenic_outcome": "Genomic/chromatin measurements cannot substitute for direct oncogenic lesion outcomes.",
    "post_withdrawal_assessment_not_pool_persistence": "Post-withdrawal evidence requires direct repeat measurements, not normalized simulator pool persistence.",
    "pigmentation_evidence_completeness_not_cosmetic_efficacy_or_clinical_readiness": "Complete measured evidence permits at most scoped human review; it is not cosmetic efficacy, safety, durability, clinical readiness, or intervention authorization.",
    "direct_measured_provenance_unverified": "Measured, direct, source, comparator, schedule, calibration, and scope declarations are inventoried, not authenticated.",
    "independent_units_are_only_n": "Only independent biological units contribute n; timepoints, technical repeats, sections, images, and multiple lesions never increase n.",
    "single_scalar_or_proxy_not_visible_color": "Melanin index, erythema index, visual shade grading, uncalibrated photographs, single-scalar luminance, and proxy endpoints cannot satisfy the visible-color phenotype gate.",
    "no_composite_score_or_cross_scope_pooling": "No composite score, cross-tissue/site/species pooling, or aggregate readiness estimate is computed.",
}

LIMITATIONS = (
    "Deterministic standard-library evidence intake and accounting only; no statistical estimator, biological model, simulator, or calibrator is run.",
    "All seven native pigmentation domains are implemented as declared direct-evidence gates; tissue-specific, oncogenic, and post-withdrawal durability findings remain unverified evidence completeness, not safety, efficacy, or clinical claims.",
    "Independent-unit identities, direct measured provenance, source locators, comparators, schedules, calibration, and scope declarations remain unverified.",
    "Only calibrated multi-channel visible color at the declared target tissue and site is evaluated; melanin index, erythema index, uncalibrated photographs, single-scalar luminance, visual shade grades, chromophore maps, and other proxy roles cannot satisfy a visible-color domain.",
    "Native color vectors and units are preserved per endpoint; only within-endpoint per-channel baseline-to-final arithmetic may appear, with no cross-assay normalization, unit conversion, pooled arm effect, or parameter transfer.",
    "Missing, null, unknown, unevaluable, synthetic, derived, and model records fail closed and are never converted to zero or measured evidence.",
    "Visible-color completeness requires direct measured occurrences and at least two measured-provenance independent units per treated and matched negative-comparator arm in every matched cohort stratum; repeated assessments never increase n.",
    "Research completeness enables at most scoped human review and establishes no visible-color benefit, melanin change, durability, oncogenic safety, cosmetic efficacy, clinical claim, or intervention authorization.",
)

READINESS_KEYS = frozenset({
    "visible_color_change_established",
    "melanocyte_melanin_state_established",
    "clonal_spatial_distribution_established",
    "genomic_chromatin_safety_established",
    "tissue_specific_function_established",
    "oncogenic_safety_established",
    "post_withdrawal_durability_established",
    "human_cosmetic_efficacy_established",
    "clinical_ready",
    "intervention_authorized",
})

D1_COMMON_LEDGER_FIELDS = {
    "status",
    "provenance",
    "design",
    "treated_arm_ids",
    "comparator_arm_ids",
    "required_endpoint_ids",
    "endpoint_prespecified",
    "limitations",
}
D1_EXTRA_LEDGER_FIELDS = {"follow_up_duration_time_units", "schedule", "color_claim"}
D2_EXTRA_LEDGER_FIELDS = {"follow_up_duration_time_units", "schedule", "old_new_claim_made"}
D3_EXTRA_LEDGER_FIELDS = {"follow_up_duration_time_units", "schedule", "clonal_applicability", "clonal_applicability_rationale"}
D4_EXTRA_LEDGER_FIELDS = {"follow_up_duration_time_units", "schedule", "uv_exposure_details"}
D5_EXTRA_LEDGER_FIELDS = {"follow_up_duration_time_units", "schedule", "subgate_details"}
D6_EXTRA_LEDGER_FIELDS = {
    "follow_up_duration_time_units",
    "exposure_duration_time_units",
    "schedule",
    "lesion_definitions",
    "surveillance_details",
    "arm_accounting",
    "units",
}
D7_EXTRA_LEDGER_FIELDS = {
    "follow_up_duration_time_units",
    "schedule",
    "washout_duration_time_units",
    "genomic_chromatin_persistence_claim_made",
    "withdrawal_control",
    "outcome_definitions",
    "attrition_accounting",
}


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


_OBSERVATION_ANY = object()


class _ObservationLookupBudget:
    def __init__(self, limit: int | None = None) -> None:
        self.limit = MAX_OBSERVATION_LOOKUPS if limit is None else limit
        self.used = 0
        self.by_domain = {domain: 0 for domain in EMPIRICAL_DOMAINS}

    def charge(self, domain: str) -> None:
        if self.used >= self.limit:
            raise ValueError(
                f"{domain} observation lookup exceeds the graph-wide observation-lookup budget of {self.limit}"
            )
        self.used += 1
        self.by_domain[domain] = self.by_domain.get(domain, 0) + 1


class _ObservationIndex:
    """Ordered per-domain observation buckets keyed by (arm, unit, kind, time)."""

    def __init__(
        self,
        observations: Sequence[Mapping[str, Any]],
        lookup_budget: _ObservationLookupBudget | None = None,
        *,
        lookup_limit: int | None = None,
    ) -> None:
        if lookup_budget is not None and lookup_limit is not None:
            raise ValueError("declare lookup_budget or lookup_limit, not both")
        self.lookup_budget = (
            lookup_budget if lookup_budget is not None else _ObservationLookupBudget(limit=lookup_limit)
        )
        self._ordered: dict[str, list[Mapping[str, Any]]] = {}
        self._buckets: dict[tuple[str, str, str, str, Any], list[Mapping[str, Any]]] = {}
        self.indexed_observations = 0
        self.match_calls = 0
        self.bucket_observations_inspected = 0
        self.matched_observations = 0
        for observation in observations:
            domain = observation["domain"]
            self._ordered.setdefault(domain, []).append(observation)
            key = (
                domain,
                observation["arm_id"],
                observation["unit_id"],
                observation["measurement_kind"],
                observation["time"],
            )
            bucket = self._buckets.setdefault(key, [])
            bucket.append(observation)
            if len(bucket) > MAX_OBSERVATIONS_PER_UNIT:
                raise ValueError("observation index bucket exceeds MAX_OBSERVATIONS_PER_UNIT")
            self.indexed_observations += 1

    def ordered(self, domain: str) -> list[Mapping[str, Any]]:
        return self._ordered.get(domain, [])

    def bucket_size(self, domain: str, arm_id: str, unit_id: str, measurement_kind: str, time: Any) -> int:
        return len(self._buckets.get((domain, arm_id, unit_id, measurement_kind, time), ()))

    def max_bucket_size(self) -> int:
        return max((len(bucket) for bucket in self._buckets.values()), default=0)

    def match(
        self,
        domain: str,
        endpoint_ids: str | Sequence[str] | set[str],
        arm_id: str,
        unit_id: str,
        measurement_kind: str,
        time: Any,
        *,
        compartment_id: Any = _OBSERVATION_ANY,
    ) -> list[Mapping[str, Any]]:
        self.match_calls += 1
        self.lookup_budget.charge(domain)
        endpoint_set = {endpoint_ids} if isinstance(endpoint_ids, str) else set(endpoint_ids)
        bucket = self._buckets.get((domain, arm_id, unit_id, measurement_kind, time))
        if not bucket:
            return []
        matched = []
        for item in bucket:
            self.bucket_observations_inspected += 1
            if item["endpoint_id"] not in endpoint_set:
                continue
            if compartment_id is not _OBSERVATION_ANY and item["compartment_id"] != compartment_id:
                continue
            matched.append(item)
        self.matched_observations += len(matched)
        return matched


class _RequiredCombinationBudget:
    """Single graph-wide pre-materialization required-combination budget."""

    def __init__(self, limit: int | None = None) -> None:
        self.limit = MAX_REQUIRED_COMBINATIONS if limit is None else limit
        self.used = 0
        self.by_domain = {domain: 0 for domain in EMPIRICAL_DOMAINS}

    def charge(self, domain: str, label: str) -> None:
        if self.used >= self.limit:
            raise ValueError(
                f"{label} required-combination graph exceeds the graph-wide pre-materialization budget of {self.limit}"
            )
        self.used += 1
        self.by_domain[domain] = self.by_domain.get(domain, 0) + 1


def _charge_required_combination(
    budget: _RequiredCombinationBudget,
    counts: dict[str, int],
    domain: str,
    label: str,
) -> None:
    budget.charge(domain, label)
    counts["required_combinations"] += 1


def _mapping(value: Any, name: str) -> Mapping[str, Any]:
    return _empirical_core.require_mapping(value, name)


def _sequence(value: Any, name: str) -> Sequence[Any]:
    return _empirical_core.require_sequence(value, name)


def _keys(value: Mapping[str, Any], *, required: set[str], name: str, optional: set[str] = frozenset()) -> None:
    _empirical_core.require_keys(value, required=required, optional=optional, name=name)


def _text(value: Any, name: str, *, maximum: int = 200) -> str:
    try:
        return _empirical_core.require_text(value, name, maximum=maximum)
    except ValueError as error:
        message = str(error)
        if "Unicode-scalar string" in message:
            raise ValueError(message.replace("Unicode-scalar string", "string")) from error
        raise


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
) -> float | int | None:
    if nullable and value is None:
        return None
    if type(value) not in (int, float):
        raise ValueError(f"{name} must be a finite number")
    if type(value) is int:
        if abs(value) > MAX_NATIVE_NUMBER:
            raise ValueError(f"{name} must be a finite number within the native bound")
        if abs(value) > (1 << 53):
            converted = float(value)
            if int(converted) != value:
                if positive and value <= 0:
                    raise ValueError(f"{name} must be a positive finite number")
                if nonnegative and value < 0:
                    raise ValueError(f"{name} must be a nonnegative finite number")
                return value
        number: float | int = float(value)
    else:
        number = value
    if not math.isfinite(number) or abs(number) > MAX_NATIVE_NUMBER:
        raise ValueError(f"{name} must be a finite number within the native bound")
    if number == 0.0:
        number = 0.0
    if positive and number <= 0:
        raise ValueError(f"{name} must be a positive finite number")
    if nonnegative and number < 0:
        raise ValueError(f"{name} must be a nonnegative finite number")
    return number


def _exact_native_decimal(value: int | float) -> Decimal:
    if type(value) is int:
        return Decimal(value)
    if type(value) is float and math.isfinite(value):
        return Decimal.from_float(value)
    raise ValueError("exact native arithmetic requires finite int or float values")


def _exact_native_difference(final_value: int | float | None, baseline_value: int | float | None) -> int | float | None:
    if final_value is None or baseline_value is None:
        return None
    with localcontext() as context:
        context.prec = _EXACT_NATIVE_DECIMAL_PRECISION
        difference = _exact_native_decimal(final_value) - _exact_native_decimal(baseline_value)
    result, exact = _exact_native_json_number(difference)
    if not exact:
        return None
    return result


def _exact_native_decimal_sum(*values: int | float) -> Decimal:
    with localcontext() as context:
        context.prec = _EXACT_NATIVE_DECIMAL_PRECISION
        total = Decimal(0)
        for value in values:
            total += _exact_native_decimal(value)
    return total


def _exact_native_json_number(value: Decimal) -> tuple[int | float, bool]:
    float_value = float(value)
    if math.isfinite(float_value) and _exact_native_decimal(float_value) == value:
        return (0.0 if float_value == 0.0 else float_value), True
    integral = value.to_integral_value()
    if value == integral:
        return int(integral), True
    return (0.0 if float_value == 0.0 else float_value), False


def _exact_native_sum(*values: int | float) -> int | float:
    total = _exact_native_decimal_sum(*values)
    result, exact = _exact_native_json_number(total)
    if not exact:
        raise ValueError(
            f"exact native sum {total} is nonintegral and cannot be represented exactly as a JSON numeric value"
        )
    return result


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


def _finite_float(value: str) -> float:
    return _strict_json._make_float_parser("pigmentation-evidence input JSON number")(value)


def _finite_int(value: str) -> int:
    return _strict_json._make_int_parser(
        "pigmentation-evidence input JSON integer",
        MAX_JSON_INTEGER_DIGITS,
        None,
    )(value)


def _json_exact_equal(left: Any, right: Any) -> bool:
    return _strict_json.json_exact_equal(left, right, max_nesting=MAX_JSON_NESTING)


def _color_vector(value: Any, channels: Sequence[str], name: str) -> dict[str, float] | None:
    if value is None:
        return None
    item = _mapping(value, name)
    expected = set(channels)
    missing = sorted(expected - item.keys())
    unknown = sorted(item.keys() - expected)
    if missing:
        raise ValueError(f"{name} is missing required color channel(s): {', '.join(missing)}")
    if unknown:
        rendered = ", ".join(_strict_json.bounded_repr(_strict_json.compact_diagnostic_token(key)) for key in sorted(unknown)[:8])
        omitted = len(unknown) - min(8, len(unknown))
        suffix = f" ({omitted} omitted; {len(unknown)} total)" if omitted else ""
        raise ValueError(
            _strict_json.truncate_utf8_bytes(f"{name} has unknown color channel(s): {rendered}{suffix}", 1024)
        )
    normalized: dict[str, float] = {}
    for channel in sorted(expected):
        normalized[channel] = _number(item[channel], f"{name}.{channel}")
    return normalized


def _finite_value_mapping(value: Any, name: str) -> dict[str, float] | None:
    if value is None:
        return None
    item = _mapping(value, name)
    normalized: dict[str, float] = {}
    for key in sorted(item):
        _text(key, f"{name} key")
        normalized[key] = _number(item[key], f"{name}.{key}")
    return normalized


def load_pigmentation_evidence_input(path: str | Path) -> dict[str, Any]:
    """Read a regular file in bounded chunks as strict finite UTF-8 JSON."""
    raw = _strict_json.read_regular_bounded(path, MAX_INPUT_BYTES, "pigmentation-evidence input")
    try:
        document = _strict_json.loads_strict_json(
            raw,
            "pigmentation-evidence input",
            max_nesting=MAX_JSON_NESTING,
            max_nodes=MAX_JSON_NODES,
            max_int_digits=MAX_JSON_INTEGER_DIGITS,
            parse_mode="float",
            count_leaf_depth=True,
        )
    except ValueError as error:
        message = str(error)
        if "non-finite float is not allowed" in message:
            raise ValueError(message.replace("non-finite float is not allowed", "non-finite JSON number is not allowed")) from error
        if "raw JSON nodes exceed " in message:
            raise ValueError(f"pigmentation-evidence input JSON exceeds {MAX_JSON_NODES} nodes") from error
        raise
    if not isinstance(document, dict):
        raise ValueError("pigmentation-evidence input must be a JSON object")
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
    target_tissue_raw = _mapping(document["target_tissue"], "target_tissue")
    _keys(
        target_tissue_raw,
        required={"tissue_id", "tissue_kind", "description"},
        name="target_tissue",
    )
    tissue_kind = _text(target_tissue_raw["tissue_kind"], "target_tissue.tissue_kind")
    if tissue_kind not in TISSUE_KINDS:
        raise ValueError("target_tissue.tissue_kind must be skin, hair_follicle, or iris_eye")
    target_tissue = {
        "tissue_id": _text(target_tissue_raw["tissue_id"], "target_tissue.tissue_id"),
        "tissue_kind": tissue_kind,
        "description": _text(target_tissue_raw["description"], "target_tissue.description", maximum=4000),
    }

    target_site_raw = _mapping(document["target_site"], "target_site")
    _keys(
        target_site_raw,
        required={"site_id", "anatomical_location", "description"},
        name="target_site",
    )
    target_site = {
        "site_id": _text(target_site_raw["site_id"], "target_site.site_id"),
        "anatomical_location": _text(target_site_raw["anatomical_location"], "target_site.anatomical_location", maximum=400),
        "description": _text(target_site_raw["description"], "target_site.description", maximum=4000),
    }

    sites = []
    for index, site in enumerate(_registry(document["sites"], "sites", "site_id", MAX_SITES)):
        name = f"sites[{index}]"
        _keys(site, required={"site_id", "anatomical_location", "description"}, name=name)
        sites.append({
            "site_id": site["site_id"],
            "anatomical_location": _text(site["anatomical_location"], f"{name}.anatomical_location", maximum=400),
            "description": _text(site["description"], f"{name}.description", maximum=4000),
        })
    sites.sort(key=lambda item: item["site_id"])
    if len(sites) != 1:
        raise ValueError("sites must declare exactly one target site; multi-site pooling is not allowed")
    if sites[0] != target_site:
        raise ValueError("target_site must exactly match the sole declared site entry")
    site_ids = {sites[0]["site_id"]}

    compartments = []
    for index, compartment in enumerate(_registry(document["compartments"], "compartments", "compartment_id", MAX_COMPARTMENTS)):
        name = f"compartments[{index}]"
        _keys(compartment, required={"compartment_id", "site_id", "compartment_kind", "description"}, name=name)
        site_id = _text(compartment["site_id"], f"{name}.site_id")
        if site_id not in site_ids:
            raise ValueError(f"{name}.site_id is not the declared target site")
        compartment_kind = _text(compartment["compartment_kind"], f"{name}.compartment_kind")
        if compartment_kind not in ALL_COMPARTMENT_KINDS:
            raise ValueError(f"{name}.compartment_kind is unsupported")
        if compartment_kind not in COMPARTMENT_KINDS_BY_TISSUE[tissue_kind]:
            raise ValueError(f"{name}.compartment_kind is incompatible with target tissue {tissue_kind}")
        compartments.append({
            "compartment_id": compartment["compartment_id"],
            "site_id": site_id,
            "compartment_kind": compartment_kind,
            "description": _text(compartment["description"], f"{name}.description", maximum=4000),
        })
    compartments.sort(key=lambda item: item["compartment_id"])
    compartment_ids = {item["compartment_id"] for item in compartments}

    units = []
    for index, unit in enumerate(_registry(document["independent_units"], "independent_units", "unit_id", MAX_UNITS)):
        name = f"independent_units[{index}]"
        _keys(
            unit,
            required={
                "unit_id",
                "provenance",
                "description",
                "site_id",
                "sex",
                "genetic_background_id",
                "age_cohort_class",
                "baseline_pigmentation_class",
            },
            name=name,
        )
        site_id = _text(unit["site_id"], f"{name}.site_id")
        if site_id not in site_ids:
            raise ValueError(f"{name}.site_id is not the declared target site")
        sex = _text(unit["sex"], f"{name}.sex")
        if sex not in UNIT_SEX_VALUES:
            raise ValueError(f"{name}.sex is unsupported")
        age_cohort_class = _text(unit["age_cohort_class"], f"{name}.age_cohort_class")
        if age_cohort_class not in UNIT_AGE_COHORT_CLASSES:
            raise ValueError(f"{name}.age_cohort_class is unsupported")
        pigmentation_class = _text(unit["baseline_pigmentation_class"], f"{name}.baseline_pigmentation_class")
        if pigmentation_class not in BASELINE_PIGMENTATION_CLASSES:
            raise ValueError(f"{name}.baseline_pigmentation_class is unsupported")
        units.append({
            "unit_id": unit["unit_id"],
            "provenance": _provenance(unit["provenance"], f"{name}.provenance"),
            "description": _text(unit["description"], f"{name}.description", maximum=4000),
            "site_id": site_id,
            "sex": sex,
            "genetic_background_id": _text(unit["genetic_background_id"], f"{name}.genetic_background_id", maximum=200),
            "age_cohort_class": age_cohort_class,
            "baseline_pigmentation_class": pigmentation_class,
        })
    units.sort(key=lambda item: item["unit_id"])
    unit_ids = {item["unit_id"] for item in units}

    arms = []
    owners: dict[str, str] = {}
    allocated: set[str] = set()
    for index, arm in enumerate(_registry(document["arms"], "arms", "arm_id", MAX_ARMS)):
        name = f"arms[{index}]"
        _keys(
            arm,
            required={
                "arm_id",
                "role",
                "comparator_kind",
                "control_class",
                "matched_to_treated",
                "unit_ids",
                "description",
            },
            name=name,
        )
        role = _text(arm["role"], f"{name}.role")
        if role not in ("treated", "comparator"):
            raise ValueError(f"{name}.role must be treated or comparator")
        if role == "treated":
            if any(arm[field] is not None for field in ("comparator_kind", "control_class", "matched_to_treated")):
                raise ValueError(f"{name} treated arm must have null comparator_kind, control_class, and matched_to_treated")
            comparator_kind = None
            control_class = None
            matched = None
        else:
            comparator_kind = _text(arm["comparator_kind"], f"{name}.comparator_kind")
            control_class = _text(arm["control_class"], f"{name}.control_class")
            if control_class not in COMPARATOR_CONTROL_CLASSES:
                raise ValueError(f"{name}.control_class is unsupported")
            if comparator_kind not in COMPARATOR_KINDS_BY_CLASS[control_class]:
                raise ValueError(f"{name}.comparator_kind is incompatible with its control_class")
            matched = _boolean(arm["matched_to_treated"], f"{name}.matched_to_treated")
        arm_unit_ids = _ids(arm["unit_ids"], f"{name}.unit_ids", maximum=MAX_UNITS)
        if not arm_unit_ids or any(unit_id not in unit_ids for unit_id in arm_unit_ids):
            raise ValueError(f"{name} must reference declared independent units")
        for unit_id in arm_unit_ids:
            owner_key = f"{role}:{unit_id}"
            if owner_key in owners:
                raise ValueError(f"independent unit {unit_id} is assigned to more than one {role} arm")
            owners[owner_key] = arm["arm_id"]
        allocated.update(arm_unit_ids)
        arms.append({
            "arm_id": arm["arm_id"],
            "role": role,
            "comparator_kind": comparator_kind,
            "control_class": control_class,
            "matched_to_treated": matched,
            "unit_ids": arm_unit_ids,
            "description": _text(arm["description"], f"{name}.description", maximum=4000),
        })
    if allocated != unit_ids:
        raise ValueError("every declared independent unit must be assigned to at least one structured arm; unallocated units are not allowed")
    arms.sort(key=lambda item: item["arm_id"])

    endpoints = []
    for index, endpoint in enumerate(_registry(document["endpoints"], "endpoints", "endpoint_id", MAX_ENDPOINTS)):
        name = f"endpoints[{index}]"
        raw_domain = endpoint.get("domain")
        endpoint_required = {"endpoint_id", "domain", "role", "site_id", "compartment_id", "description"}
        if raw_domain == DURABILITY_DOMAIN:
            endpoint_required = endpoint_required | {"primary_endpoint_id"}
        _keys(endpoint, required=endpoint_required, name=name)
        domain = _text(endpoint["domain"], f"{name}.domain")
        if domain not in EMPIRICAL_DOMAINS:
            raise ValueError(f"{name}.domain is not a native pigmentation evidence domain")
        role = _text(endpoint["role"], f"{name}.role")
        if role not in DOMAIN_ALLOWED_ENDPOINT_ROLES[domain]:
            raise ValueError(f"{name}.role is unsupported for its native pigmentation domain")
        site_id = _text(endpoint["site_id"], f"{name}.site_id")
        if site_id not in site_ids:
            raise ValueError(f"{name}.site_id is not the declared target site")
        compartment_id = endpoint["compartment_id"]
        if compartment_id is not None:
            _text(compartment_id, f"{name}.compartment_id")
            if compartment_id not in compartment_ids:
                raise ValueError(f"{name}.compartment_id is not declared")
        normalized_endpoint = {
            "endpoint_id": endpoint["endpoint_id"],
            "domain": domain,
            "role": role,
            "site_id": site_id,
            "compartment_id": compartment_id,
            "description": _text(endpoint["description"], f"{name}.description", maximum=4000),
        }
        if domain == DURABILITY_DOMAIN:
            normalized_endpoint["primary_endpoint_id"] = _text(
                endpoint["primary_endpoint_id"], f"{name}.primary_endpoint_id"
            )
        endpoints.append(normalized_endpoint)
    endpoints.sort(key=lambda item: item["endpoint_id"])

    assays = []
    clones = []
    for index, clone in enumerate(_registry(document["clones"], "clones", "clone_id", MAX_CLONES)):
        name = f"clones[{index}]"
        _keys(
            clone,
            required={"clone_id", "provenance", "description", "direct_empirical", "direct_measurement"},
            name=name,
        )
        clones.append({
            "clone_id": clone["clone_id"],
            "provenance": _provenance(clone["provenance"], f"{name}.provenance"),
            "description": _text(clone["description"], f"{name}.description", maximum=4000),
            "direct_empirical": _boolean(clone["direct_empirical"], f"{name}.direct_empirical"),
            "direct_measurement": _boolean(clone["direct_measurement"], f"{name}.direct_measurement"),
        })
    clones.sort(key=lambda item: item["clone_id"])
    clone_ids = {item["clone_id"] for item in clones}

    assay_common = {
        "assay_id",
        "domain",
        "kind",
        "provenance",
        "direct_empirical",
        "direct_measurement",
        "description",
    }
    for index, assay in enumerate(_registry(document["assays"], "assays", "assay_id", MAX_ASSAYS)):
        name = f"assays[{index}]"
        _mapping(assay, name)
        domain = _text(assay.get("domain"), f"{name}.domain")
        if domain not in EMPIRICAL_DOMAINS:
            raise ValueError(f"{name}.domain is not a native pigmentation evidence domain")
        if domain == VISIBLE_COLOR_DOMAIN:
            _keys(assay, required=assay_common | D1_EXTRA_ASSAY_FIELDS, name=name)
            channels = _ids(assay["color_channels"], f"{name}.color_channels", maximum=MAX_COLOR_CHANNELS)
            if len(channels) < 2:
                raise ValueError(f"{name}.color_channels must declare at least two calibrated color channels; single-scalar luminance is not allowed")
            normalized_assay = {
                "assay_id": assay["assay_id"],
                "domain": domain,
                "kind": _text(assay["kind"], f"{name}.kind"),
                "provenance": _provenance(assay["provenance"], f"{name}.provenance"),
                **_direct_flags(assay, name),
                "description": _text(assay["description"], f"{name}.description", maximum=4000),
                "method_id": _text(assay["method_id"], f"{name}.method_id"),
                "color_space": _text(assay["color_space"], f"{name}.color_space"),
                "illuminant": _text(assay["illuminant"], f"{name}.illuminant"),
                "observer_geometry": _text(assay["observer_geometry"], f"{name}.observer_geometry"),
                "device": _text(assay["device"], f"{name}.device"),
                "calibration_reference": _text(assay["calibration_reference"], f"{name}.calibration_reference"),
                "color_channels": channels,
                "native_unit": _text(assay["native_unit"], f"{name}.native_unit", maximum=100),
            }
        else:
            _keys(assay, required=assay_common, name=name)
            normalized_assay = {
                "assay_id": assay["assay_id"],
                "domain": domain,
                "kind": _text(assay["kind"], f"{name}.kind"),
                "provenance": _provenance(assay["provenance"], f"{name}.provenance"),
                **_direct_flags(assay, name),
                "description": _text(assay["description"], f"{name}.description", maximum=4000),
            }
        if normalized_assay["kind"] != DOMAIN_ASSAY_KIND[domain]:
            raise ValueError(f"{name}.kind is incompatible with its native assay domain")
        assays.append(normalized_assay)
    assays.sort(key=lambda item: item["assay_id"])

    return {
        "target_tissue": target_tissue,
        "target_site": target_site,
        "sites": sites,
        "compartments": compartments,
        "independent_units": units,
        "arms": arms,
        "endpoints": endpoints,
        "assays": assays,
        "clones": clones,
        "clone_ids": clone_ids,
        "site_ids": site_ids,
        "compartment_ids": compartment_ids,
    }


def _validate_withdrawal_metadata(value: Any, name: str) -> dict[str, Any]:
    item = _mapping(value, name)
    _keys(item, required=WITHDRAWAL_METADATA_FIELDS, name=name)
    applicable = _boolean(item["applicable"], f"{name}.applicable")
    withdrawal_start = _number(item["withdrawal_start_time"], f"{name}.withdrawal_start_time", nullable=True, nonnegative=True)
    last_administration = _number(item["last_administration_time"], f"{name}.last_administration_time", nullable=True, nonnegative=True)
    maintenance = _boolean(item["maintenance_after_withdrawal"], f"{name}.maintenance_after_withdrawal")
    if not applicable and (
        withdrawal_start is not None or last_administration is not None or maintenance
    ):
        raise ValueError(f"{name} not applicable must declare null withdrawal/last-administration times and maintenance_after_withdrawal false")
    return {
        "applicable": applicable,
        "withdrawal_start_time": withdrawal_start,
        "last_administration_time": last_administration,
        "maintenance_after_withdrawal": maintenance,
        "description": _text(item["description"], f"{name}.description", maximum=2000),
    }


def _validate_intervention_metadata(value: Any) -> dict[str, Any]:
    name = "intervention_metadata"
    item = _mapping(value, name)
    _keys(item, required=INTERVENTION_METADATA_FIELDS, name=name)
    normalized: dict[str, Any] = {"description": _text(item["description"], f"{name}.description", maximum=4000)}
    bool_fields = sorted(INTERVENTION_METADATA_FIELDS - {"description", "withdrawal"})
    for field in bool_fields:
        normalized[field] = _boolean(item[field], f"{name}.{field}")
    normalized["withdrawal"] = _validate_withdrawal_metadata(item["withdrawal"], f"{name}.withdrawal")
    if normalized["sequence_modifying_editor_used"] and not (
        normalized["dna_editing"] or normalized["epigenetic_or_transcriptional_editing"]
    ):
        raise ValueError(
            f"{name}.sequence_modifying_editor_used requires dna_editing or epigenetic_or_transcriptional_editing to be true"
        )
    return normalized


def _validate_qc(value: Any, registries: Mapping[str, Any]) -> list[dict[str, Any]]:
    assays = {item["assay_id"]: item for item in registries["assays"]}
    records = []
    required = {
        "qc_id",
        "assay_id",
        "kind",
        "component",
        "status",
        "provenance",
        "direct_empirical",
        "direct_measurement",
        "description",
    }
    for index, qc in enumerate(_registry(value, "qc_records", "qc_id", MAX_QC_RECORDS)):
        name = f"qc_records[{index}]"
        _keys(qc, required=required, name=name)
        assay_id = _text(qc["assay_id"], f"{name}.assay_id")
        assay = assays.get(assay_id)
        if assay is None:
            raise ValueError(f"{name}.assay_id is not declared")
        kind = _text(qc["kind"], f"{name}.kind")
        if kind != DOMAIN_QC_KIND[assay["domain"]]:
            raise ValueError(f"{name}.kind {kind} is incompatible with its assay domain; expected {DOMAIN_QC_KIND[assay['domain']]}")
        status = _text(qc["status"], f"{name}.status")
        if status not in ("passed", "failed", "not_assessed", "unevaluable"):
            raise ValueError(f"{name}.status is unsupported")
        records.append({
            "qc_id": qc["qc_id"],
            "assay_id": assay_id,
            "kind": kind,
            "component": _text(qc["component"], f"{name}.component", maximum=100),
            "status": status,
            "provenance": _provenance(qc["provenance"], f"{name}.provenance"),
            **_direct_flags(qc, name),
            "description": _text(qc["description"], f"{name}.description", maximum=4000),
        })
    records.sort(key=lambda item: item["qc_id"])
    return records


def _integer(value: Any, name: str, *, nonnegative: bool = True) -> int:
    if type(value) is not int:
        raise ValueError(f"{name} must be an integer (booleans are not integers)")
    if nonnegative and value < 0:
        raise ValueError(f"{name} must be a nonnegative integer")
    if abs(value) > MAX_NATIVE_NUMBER:
        raise ValueError(f"{name} must be an integer within the native bound")
    return value


def _clone_partition(value: Any, clone_ids: set[str], name: str) -> dict[str, Any] | None:
    if value is None:
        return None
    item = _mapping(value, name)
    _keys(
        item,
        required={
            "clone_counts",
            "resolved_other_cells",
            "unresolved_cells",
            "total_sampled_cells",
            "lod_bound",
            "lod_unit",
        },
        name=name,
    )
    raw_counts = _mapping(item["clone_counts"], f"{name}.clone_counts")
    counts: dict[str, int] = {}
    for clone_id in sorted(raw_counts):
        _text(clone_id, f"{name}.clone_counts key")
        if clone_id not in clone_ids:
            raise ValueError(f"{name}.clone_counts references undeclared clone {clone_id}")
        counts[clone_id] = _integer(raw_counts[clone_id], f"{name}.clone_counts.{clone_id}")
    return {
        "clone_counts": counts,
        "resolved_other_cells": _integer(item["resolved_other_cells"], f"{name}.resolved_other_cells"),
        "unresolved_cells": _integer(item["unresolved_cells"], f"{name}.unresolved_cells"),
        "total_sampled_cells": _integer(item["total_sampled_cells"], f"{name}.total_sampled_cells"),
        "lod_bound": _number(item["lod_bound"], f"{name}.lod_bound"),
        "lod_unit": _text(item["lod_unit"], f"{name}.lod_unit", maximum=100),
    }


def _surveillance_findings(value: Any, name: str) -> dict[str, Any] | None:
    if value is None:
        return None
    item = _mapping(value, name)
    normalized: dict[str, Any] = {}
    for lesion_id in sorted(item):
        _text(lesion_id, f"{name} key")
        finding_name = f"{name}.{lesion_id}"
        finding = _mapping(item[lesion_id], finding_name)
        _keys(
            finding,
            required={"present", "change_status", "histopathologic_confirmation", "blinded_central_review"},
            name=finding_name,
        )
        change_status = _text(finding["change_status"], f"{finding_name}.change_status")
        if change_status not in ("absent", "pre_existing", "new_or_changed", "unknown"):
            raise ValueError(f"{finding_name}.change_status is unsupported")
        confirmation = _text(finding["histopathologic_confirmation"], f"{finding_name}.histopathologic_confirmation")
        if confirmation not in ("confirmed", "not_applicable", "pending", "unknown"):
            raise ValueError(f"{finding_name}.histopathologic_confirmation is unsupported")
        normalized[lesion_id] = {
            "present": _nullable_boolean(finding["present"], f"{finding_name}.present"),
            "change_status": change_status,
            "histopathologic_confirmation": confirmation,
            "blinded_central_review": _nullable_boolean(finding["blinded_central_review"], f"{finding_name}.blinded_central_review"),
        }
    return normalized


def _validate_observations(value: Any, registries: Mapping[str, Any], target_site_id: str) -> list[dict[str, Any]]:
    endpoints = {item["endpoint_id"]: item for item in registries["endpoints"]}
    assays = {item["assay_id"]: item for item in registries["assays"]}
    units = {item["unit_id"]: item for item in registries["independent_units"]}
    arms = {item["arm_id"]: item for item in registries["arms"]}
    compartment_ids = registries["compartment_ids"]
    clone_ids = registries["clone_ids"]
    observations = []
    per_unit: dict[str, int] = {}
    common = {
        "observation_id",
        "domain",
        "endpoint_id",
        "assay_id",
        "unit_id",
        "arm_id",
        "site_id",
        "compartment_id",
        "phase",
        "measurement_kind",
        "time",
        "status",
        "provenance",
        "direct_empirical",
        "direct_measurement",
    }
    optional_common = {
        "color_values",
        "native_value",
        "clone_partition",
        "surveillance_findings",
        "native_unit",
        "specimen_context",
        "region_id",
        "callable_fraction",
        "lod",
        "lod_unit",
        "batch_id",
    }
    for index, observation in enumerate(_registry(value, "observations", "observation_id", MAX_OBSERVATIONS)):
        name = f"observations[{index}]"
        _mapping(observation, name)
        _keys(observation, required=common, optional=optional_common, name=name)
        domain = _text(observation["domain"], f"{name}.domain")
        if domain not in EMPIRICAL_DOMAINS:
            raise ValueError(f"{name}.domain is not a native pigmentation evidence domain")
        endpoint_id = _text(observation["endpoint_id"], f"{name}.endpoint_id")
        endpoint = endpoints.get(endpoint_id)
        if endpoint is None:
            raise ValueError(f"{name}.endpoint_id is not declared")
        role = endpoint["role"]
        optional_extra = {"specimen_context", "region_id", "callable_fraction", "lod", "lod_unit", "batch_id"}
        if domain == DURABILITY_DOMAIN and role not in VISIBLE_COLOR_ROLES and "color_values" in observation:
            raise ValueError(
                f"{name}.color_values is only valid for visible-color D7 roles; role {role} requires native_value"
            )
        if domain == VISIBLE_COLOR_DOMAIN or (domain == DURABILITY_DOMAIN and role in VISIBLE_COLOR_ROLES):
            value_kind = "color"
        elif role == D3_CLONE_PARTITION_ROLE:
            value_kind = "clone_partition"
        elif domain == ONCOGENIC_DOMAIN:
            value_kind = "surveillance"
        else:
            value_kind = "scalar"
        if value_kind == "color":
            _keys(observation, required=common | {"color_values", "native_unit"}, optional=optional_extra, name=name)
        elif value_kind == "clone_partition":
            _keys(observation, required=common | {"clone_partition", "native_unit"}, optional=optional_extra, name=name)
        elif value_kind == "surveillance":
            _keys(observation, required=common | {"surveillance_findings", "native_unit"}, optional=optional_extra, name=name)
        else:
            _keys(observation, required=common | {"native_value", "native_unit"}, optional=optional_extra, name=name)
        for field in ("assay_id", "unit_id", "arm_id", "phase", "measurement_kind", "status"):
            _text(observation[field], f"{name}.{field}")
        assay = assays.get(observation["assay_id"])
        unit = units.get(observation["unit_id"])
        arm = arms.get(observation["arm_id"])
        if assay is None or unit is None or arm is None:
            raise ValueError(f"{name} references an undeclared assay, independent unit, or arm")
        if endpoint["domain"] != domain:
            raise ValueError(f"{name}.endpoint_id belongs to a different native pigmentation domain")
        if domain == DURABILITY_DOMAIN:
            role_domain = ROLE_PRIMARY_DOMAIN.get(role)
            if role_domain is None:
                if assay["domain"] not in (
                    VISIBLE_COLOR_DOMAIN, MELANOCYTE_DOMAIN, CLONAL_DOMAIN, GENOMIC_DOMAIN, TISSUE_FUNCTION_DOMAIN
                ):
                    raise ValueError(f"{name} endpoint and assay domain/kind are incompatible")
            elif assay["domain"] != role_domain or assay["kind"] != DOMAIN_ASSAY_KIND[role_domain]:
                raise ValueError(f"{name} endpoint and assay domain/kind are incompatible")
        elif assay["domain"] != domain or assay["kind"] != DOMAIN_ASSAY_KIND[domain]:
            raise ValueError(f"{name} endpoint and assay domain/kind are incompatible")
        if observation["unit_id"] not in arm["unit_ids"]:
            raise ValueError(f"{name}.unit_id is not allocated to its declared arm")
        site_id = _text(observation["site_id"], f"{name}.site_id")
        if site_id != target_site_id:
            raise ValueError(f"{name}.site_id is not the declared target site")
        compartment_id = observation["compartment_id"]
        if compartment_id is not None:
            _text(compartment_id, f"{name}.compartment_id")
            if compartment_id not in compartment_ids:
                raise ValueError(f"{name}.compartment_id is not declared")
        if endpoint["compartment_id"] is not None and compartment_id != endpoint["compartment_id"]:
            raise ValueError(f"{name}.compartment_id must match the compartment declared by its endpoint")
        phase = observation["phase"]
        measurement_kind = observation["measurement_kind"]
        time = _number(observation["time"], f"{name}.time", nonnegative=True)
        if domain == VISIBLE_COLOR_DOMAIN:
            phase_map = D1_PHASES
        elif domain == DURABILITY_DOMAIN:
            phase_map = POST_WITHDRAWAL_PHASES
        else:
            phase_map = GENERIC_PHASES
        if measurement_kind not in phase_map:
            raise ValueError(f"{name}.measurement_kind is invalid for its native domain")
        expected_phase, baseline = phase_map[measurement_kind]
        if phase != expected_phase:
            raise ValueError(f"{name}.phase does not match its measurement_kind")
        if (baseline and time != 0) or (not baseline and time <= 0):
            raise ValueError(f"{name}.time must be zero at baseline and positive otherwise")
        if observation["status"] not in ("measured", "not_assessed", "unevaluable"):
            raise ValueError(f"{name}.status is unsupported")
        native_unit = _text(observation["native_unit"], f"{name}.native_unit", maximum=100)
        specimen_context = observation.get("specimen_context")
        if specimen_context is not None:
            specimen_context = _text(specimen_context, f"{name}.specimen_context")
            if specimen_context not in SPECIMEN_CONTEXTS:
                raise ValueError(f"{name}.specimen_context is unsupported")
        region_id = observation.get("region_id")
        if region_id is not None:
            region_id = _text(region_id, f"{name}.region_id")
        callable_fraction = _number(observation.get("callable_fraction"), f"{name}.callable_fraction", nullable=True)
        if callable_fraction is not None and not 0 <= callable_fraction <= 1:
            raise ValueError(f"{name}.callable_fraction must be between 0 and 1")
        lod = _number(observation.get("lod"), f"{name}.lod", nullable=True)
        lod_unit = observation.get("lod_unit")
        if lod_unit is not None:
            lod_unit = _text(lod_unit, f"{name}.lod_unit", maximum=100)
        if lod is not None and lod_unit is None:
            raise ValueError(f"{name}.lod_unit is required when lod is declared")
        if lod is None and lod_unit is not None:
            raise ValueError(f"{name}.lod_unit must be null when lod is absent")
        batch_id = observation.get("batch_id")
        if batch_id is not None:
            batch_id = _text(batch_id, f"{name}.batch_id")
        record: dict[str, Any] = {
            "observation_id": observation["observation_id"],
            "domain": domain,
            "endpoint_id": endpoint_id,
            "assay_id": observation["assay_id"],
            "unit_id": observation["unit_id"],
            "arm_id": observation["arm_id"],
            "site_id": site_id,
            "compartment_id": compartment_id,
            "phase": phase,
            "measurement_kind": measurement_kind,
            "time": time,
            "status": observation["status"],
            "provenance": _provenance(observation["provenance"], f"{name}.provenance"),
            **_direct_flags(observation, name),
            "native_unit": native_unit,
            "specimen_context": specimen_context,
            "region_id": region_id,
            "callable_fraction": callable_fraction,
            "lod": lod,
            "lod_unit": lod_unit,
            "batch_id": batch_id,
        }
        if value_kind == "color":
            if "native_unit" in assay and native_unit != assay["native_unit"]:
                raise ValueError(f"{name}.native_unit must match its calibrated assay native_unit")
            color_values = _color_vector(observation["color_values"], assay["color_channels"], f"{name}.color_values")
            if observation["status"] == "measured" and color_values is None:
                raise ValueError(f"{name}.color_values is required when status is measured")
            if observation["status"] != "measured" and color_values is not None:
                raise ValueError(f"{name}.color_values must be null unless status is measured")
            record["color_values"] = color_values
        elif value_kind == "clone_partition":
            clone_partition = _clone_partition(observation["clone_partition"], clone_ids, f"{name}.clone_partition")
            if observation["status"] == "measured" and clone_partition is None:
                raise ValueError(f"{name}.clone_partition is required when status is measured")
            if observation["status"] != "measured" and clone_partition is not None:
                raise ValueError(f"{name}.clone_partition must be null unless status is measured")
            record["clone_partition"] = clone_partition
        elif value_kind == "surveillance":
            findings = _surveillance_findings(observation["surveillance_findings"], f"{name}.surveillance_findings")
            if observation["status"] == "measured" and findings is None:
                raise ValueError(f"{name}.surveillance_findings is required when status is measured")
            if observation["status"] != "measured" and findings is not None:
                raise ValueError(f"{name}.surveillance_findings must be null unless status is measured")
            record["surveillance_findings"] = findings
        else:
            native_value = _number(observation["native_value"], f"{name}.native_value", nullable=True)
            if observation["status"] != "measured" and native_value is not None:
                raise ValueError(f"{name}.native_value must be null unless status is measured")
            record["native_value"] = native_value
        per_unit[observation["unit_id"]] = per_unit.get(observation["unit_id"], 0) + 1
        if per_unit[observation["unit_id"]] > MAX_OBSERVATIONS_PER_UNIT:
            raise ValueError(f"observations for independent unit {observation['unit_id']} exceed {MAX_OBSERVATIONS_PER_UNIT}")
        observations.append(record)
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


def _validate_schedule(
    value: Any,
    name: str,
    *,
    allowed_kinds: frozenset[str] = D1_MEASUREMENT_KINDS,
    phases: Mapping[str, tuple[str, bool]] = D1_PHASES,
    label: str = "visible-color",
) -> dict[str, Any]:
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
            raise ValueError(f"{assessment_name}.measurement_kind is unsupported for the {label} schedule")
        time = _number(assessment["time"], f"{assessment_name}.time", nonnegative=True)
        _, baseline = phases[kind]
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


def _validate_color_claim(value: Any, name: str) -> dict[str, Any]:
    item = _mapping(value, name)
    _keys(
        item,
        required={
            "claim_made",
            "claim_kind",
            "primary_color_channels",
            "direction",
            "research_relevance_threshold",
            "target_color_values",
            "description",
        },
        name=name,
    )
    claim_made = _boolean(item["claim_made"], f"{name}.claim_made")
    claim_kind = _text(item["claim_kind"], f"{name}.claim_kind")
    if claim_kind not in ("none", "directional", "target_color"):
        raise ValueError(f"{name}.claim_kind is unsupported")
    primary_channels = _ids(item["primary_color_channels"], f"{name}.primary_color_channels", maximum=MAX_COLOR_CHANNELS)
    direction = _text(item["direction"], f"{name}.direction")
    if direction not in ("none", "increase", "decrease", "toward_target"):
        raise ValueError(f"{name}.direction is unsupported")
    threshold = _number(item["research_relevance_threshold"], f"{name}.research_relevance_threshold", nullable=True, positive=True)
    target_values = _finite_value_mapping(item["target_color_values"], f"{name}.target_color_values")
    if target_values is not None and not target_values:
        raise ValueError(f"{name}.target_color_values must not be empty")
    if not claim_made:
        if claim_kind != "none" or primary_channels or direction != "none" or threshold is not None or target_values is not None:
            raise ValueError(f"{name} declares no claim; claim_kind must be none with empty channels, direction none, and null threshold/target values")
    elif claim_kind == "directional":
        if not primary_channels:
            raise ValueError(f"{name}.primary_color_channels are required when a directional claim is made")
        if direction not in ("increase", "decrease"):
            raise ValueError(f"{name}.direction must be increase or decrease for a directional claim")
        if target_values is not None:
            raise ValueError(f"{name}.target_color_values must be null for a directional claim")
    elif claim_kind == "target_color":
        if not primary_channels:
            raise ValueError(f"{name}.primary_color_channels are required when a target-color claim is made")
        if direction != "toward_target":
            raise ValueError(f"{name}.direction must be toward_target for a target-color claim")
        if target_values is None or set(target_values) != set(primary_channels):
            raise ValueError(f"{name}.target_color_values must declare exactly the primary color channels for a target-color claim")
    else:
        raise ValueError(f"{name} makes a claim but claim_kind is none")
    return {
        "claim_made": claim_made,
        "claim_kind": claim_kind,
        "primary_color_channels": primary_channels,
        "direction": direction,
        "research_relevance_threshold": threshold,
        "target_color_values": target_values,
        "description": _text(item["description"], f"{name}.description", maximum=2000),
    }


def _validate_uv_exposure_details(value: Any, name: str) -> dict[str, Any]:
    item = _mapping(value, name)
    _keys(
        item,
        required={
            "applicable",
            "wavelength_resolved",
            "wavelengths_nm",
            "dose_schedule",
            "exposed_area",
            "duration_time_units",
            "description",
        },
        name=name,
    )
    applicable = _boolean(item["applicable"], f"{name}.applicable")
    wavelength_resolved = _boolean(item["wavelength_resolved"], f"{name}.wavelength_resolved")
    raw_wavelengths = _sequence(item["wavelengths_nm"], f"{name}.wavelengths_nm")
    if len(raw_wavelengths) > MAX_UV_WAVELENGTHS:
        raise ValueError(f"{name}.wavelengths_nm exceeds {MAX_UV_WAVELENGTHS} entries")
    wavelengths = [_number(value, f"{name}.wavelengths_nm[{index}]", positive=True) for index, value in enumerate(raw_wavelengths)]
    if len(set(wavelengths)) != len(wavelengths):
        raise ValueError(f"{name}.wavelengths_nm must contain unique wavelengths")
    wavelengths.sort()
    dose_schedule = item["dose_schedule"]
    if dose_schedule is not None:
        dose_schedule = _text(dose_schedule, f"{name}.dose_schedule", maximum=2000)
    exposed_area = item["exposed_area"]
    if exposed_area is not None:
        exposed_area = _text(exposed_area, f"{name}.exposed_area", maximum=2000)
    duration = _number(item["duration_time_units"], f"{name}.duration_time_units", nullable=True, positive=True)
    if not applicable and (
        wavelength_resolved or wavelengths or dose_schedule is not None or exposed_area is not None or duration is not None
    ):
        raise ValueError(f"{name} not applicable must declare wavelength_resolved false, empty wavelengths, and null schedule/area/duration")
    return {
        "applicable": applicable,
        "wavelength_resolved": wavelength_resolved,
        "wavelengths_nm": wavelengths,
        "dose_schedule": dose_schedule,
        "exposed_area": exposed_area,
        "duration_time_units": duration,
        "description": _text(item["description"], f"{name}.description", maximum=2000),
    }


def _nullable_count(value: Any, name: str) -> int | None:
    if value is None:
        return None
    return _integer(value, name)


def _nullable_text(value: Any, name: str, *, maximum: int = 200) -> str | None:
    if value is None:
        return None
    return _text(value, name, maximum=maximum)


def _validate_d5_subgate_details(value: Any, tissue_kind: str, name: str) -> dict[str, Any]:
    item = _mapping(value, name)
    if tissue_kind == "skin":
        _keys(item, required=D5_SKIN_SUBGATE_DETAIL_KEYS, name=name)
        barrier_methods = _text(item["barrier_methods"], f"{name}.barrier_methods")
        if barrier_methods not in D5_SKIN_ACTION_ALLOWED:
            raise ValueError(f"{name}.barrier_methods must be tewl, barrier_recovery, or tewl_and_barrier_recovery")
        uv_raw = _mapping(item["uv_challenge"], f"{name}.uv_challenge")
        _keys(
            uv_raw,
            required={
                "applicable",
                "wavelength_resolved",
                "wavelengths_nm",
                "uv_source",
                "dose",
                "schedule",
                "exposed_area",
                "blinded_erythema_or_med_assessment",
                "description",
            },
            name=f"{name}.uv_challenge",
        )
        raw_wavelengths = _sequence(uv_raw["wavelengths_nm"], f"{name}.uv_challenge.wavelengths_nm")
        if len(raw_wavelengths) > MAX_UV_WAVELENGTHS:
            raise ValueError(f"{name}.uv_challenge.wavelengths_nm exceeds {MAX_UV_WAVELENGTHS} entries")
        wavelengths = [
            _number(wavelength, f"{name}.uv_challenge.wavelengths_nm[{index}]", positive=True)
            for index, wavelength in enumerate(raw_wavelengths)
        ]
        if len(set(wavelengths)) != len(wavelengths):
            raise ValueError(f"{name}.uv_challenge.wavelengths_nm must contain unique wavelengths")
        return {
            "barrier_methods": barrier_methods,
            "tewl_conditions": _text(item["tewl_conditions"], f"{name}.tewl_conditions", maximum=2000),
            "barrier_challenge_protocol": _text(
                item["barrier_challenge_protocol"], f"{name}.barrier_challenge_protocol", maximum=2000
            ),
            "blinded_assessment": _boolean(item["blinded_assessment"], f"{name}.blinded_assessment"),
            "device_description": _text(item["device_description"], f"{name}.device_description", maximum=2000),
            "protocol_description": _text(item["protocol_description"], f"{name}.protocol_description", maximum=2000),
            "uv_challenge": {
                "applicable": _boolean(uv_raw["applicable"], f"{name}.uv_challenge.applicable"),
                "wavelength_resolved": _boolean(
                    uv_raw["wavelength_resolved"], f"{name}.uv_challenge.wavelength_resolved"
                ),
                "wavelengths_nm": sorted(wavelengths),
                "uv_source": _nullable_text(uv_raw["uv_source"], f"{name}.uv_challenge.uv_source", maximum=2000),
                "dose": _nullable_text(uv_raw["dose"], f"{name}.uv_challenge.dose", maximum=2000),
                "schedule": _nullable_text(uv_raw["schedule"], f"{name}.uv_challenge.schedule", maximum=2000),
                "exposed_area": _nullable_text(uv_raw["exposed_area"], f"{name}.uv_challenge.exposed_area", maximum=2000),
                "blinded_erythema_or_med_assessment": _boolean(
                    uv_raw["blinded_erythema_or_med_assessment"],
                    f"{name}.uv_challenge.blinded_erythema_or_med_assessment",
                ),
                "description": _text(uv_raw["description"], f"{name}.uv_challenge.description", maximum=2000),
            },
        }
    if tissue_kind == "hair_follicle":
        _keys(item, required=D5_HAIR_SUBGATE_DETAIL_KEYS, name=name)
        return {
            "clipped_area_definition": _text(item["clipped_area_definition"], f"{name}.clipped_area_definition", maximum=2000),
            "device_description": _text(item["device_description"], f"{name}.device_description", maximum=2000),
            "magnification_device": _text(item["magnification_device"], f"{name}.magnification_device", maximum=2000),
            "blinded_assessment": _boolean(item["blinded_assessment"], f"{name}.blinded_assessment"),
            "protocol_description": _text(item["protocol_description"], f"{name}.protocol_description", maximum=2000),
        }
    _keys(item, required=D5_IRIS_SUBGATE_DETAIL_KEYS, name=name)
    return {
        "pupillometry_conditions": _text(item["pupillometry_conditions"], f"{name}.pupillometry_conditions", maximum=2000),
        "visual_function_method": _text(item["visual_function_method"], f"{name}.visual_function_method", maximum=2000),
        "ocular_structural_components": _ids(item["ocular_structural_components"], f"{name}.ocular_structural_components", maximum=16),
        "blinded_or_central_review": _boolean(item["blinded_or_central_review"], f"{name}.blinded_or_central_review"),
        "protocol_description": _text(item["protocol_description"], f"{name}.protocol_description", maximum=2000),
    }


def _validate_d6_lesion_definitions(value: Any, name: str) -> list[dict[str, Any]]:
    raw = _sequence(value, name)
    if len(raw) > MAX_LESION_DEFINITIONS:
        raise ValueError(f"{name} exceeds {MAX_LESION_DEFINITIONS} entries")
    rows = []
    seen: set[str] = set()
    for index, item_raw in enumerate(raw):
        item_name = f"{name}[{index}]"
        item = _mapping(item_raw, item_name)
        _keys(item, required={"lesion_id", "lesion_kind", "definition", "core_required"}, name=item_name)
        lesion_id = _text(item["lesion_id"], f"{item_name}.lesion_id")
        if lesion_id in seen:
            raise ValueError(f"{name} contains duplicate lesion_id {lesion_id}")
        seen.add(lesion_id)
        lesion_kind = _text(item["lesion_kind"], f"{item_name}.lesion_kind")
        if lesion_kind not in D6_ALLOWED_LESION_KINDS:
            raise ValueError(f"{item_name}.lesion_kind is unsupported")
        rows.append({
            "lesion_id": lesion_id,
            "lesion_kind": lesion_kind,
            "definition": _text(item["definition"], f"{item_name}.definition", maximum=2000),
            "core_required": _boolean(item["core_required"], f"{item_name}.core_required"),
        })
    return sorted(rows, key=lambda row: row["lesion_id"])


def _validate_d6_surveillance_details(value: Any, model_class: str, name: str) -> dict[str, Any]:
    item = _mapping(value, name)
    if model_class == "human":
        _keys(
            item,
            required={
                "modality",
                "target_organ_exam_method",
                "regional_lymph_node_assessment",
                "systemic_surveillance_performed",
                "histopathology_protocol",
                "blinded_central_review",
                "baseline_lesion_inventory_separated",
                "description",
            },
            name=name,
        )
        modality = _text(item["modality"], f"{name}.modality")
        if modality != "human_clinical_surveillance":
            raise ValueError(f"{name}.modality must be human_clinical_surveillance for human evidence")
        return {
            "modality": modality,
            "target_organ_exam_method": _text(item["target_organ_exam_method"], f"{name}.target_organ_exam_method", maximum=2000),
            "regional_lymph_node_assessment": _boolean(item["regional_lymph_node_assessment"], f"{name}.regional_lymph_node_assessment"),
            "systemic_surveillance_performed": _boolean(item["systemic_surveillance_performed"], f"{name}.systemic_surveillance_performed"),
            "histopathology_protocol": _text(item["histopathology_protocol"], f"{name}.histopathology_protocol", maximum=2000),
            "blinded_central_review": _boolean(item["blinded_central_review"], f"{name}.blinded_central_review"),
            "baseline_lesion_inventory_separated": _boolean(
                item["baseline_lesion_inventory_separated"], f"{name}.baseline_lesion_inventory_separated"
            ),
            "description": _text(item["description"], f"{name}.description", maximum=2000),
        }
    _keys(
        item,
        required={
            "modality",
            "organ_grid",
            "blinded_review",
            "cause_adjudication_performed",
            "target_tissue_pathology_included",
            "description",
        },
        name=name,
    )
    modality = _text(item["modality"], f"{name}.modality")
    if modality != "animal_necroscopy_pathology":
        raise ValueError(f"{name}.modality must be animal_necroscopy_pathology for animal evidence")
    organ_grid = _ids(item["organ_grid"], f"{name}.organ_grid", maximum=32)
    if any(organ not in D6_ORGAN_GRID for organ in organ_grid):
        raise ValueError(f"{name}.organ_grid contains an unsupported organ name")
    return {
        "modality": modality,
        "organ_grid": organ_grid,
        "blinded_review": _boolean(item["blinded_review"], f"{name}.blinded_review"),
        "cause_adjudication_performed": _boolean(item["cause_adjudication_performed"], f"{name}.cause_adjudication_performed"),
        "target_tissue_pathology_included": _boolean(
            item["target_tissue_pathology_included"], f"{name}.target_tissue_pathology_included"
        ),
        "description": _text(item["description"], f"{name}.description", maximum=2000),
    }


def _validate_d6_arm_accounting(value: Any, model_class: str, name: str) -> list[dict[str, Any]]:
    raw = _sequence(value, name)
    if len(raw) > MAX_ARMS:
        raise ValueError(f"{name} exceeds {MAX_ARMS} entries")
    fields = D6_HUMAN_ARM_FIELDS if model_class == "human" else D6_ANIMAL_ARM_FIELDS
    counts = D6_HUMAN_ARM_COUNTS if model_class == "human" else D6_ANIMAL_ARM_COUNTS
    rows = []
    seen: set[str] = set()
    for index, item_raw in enumerate(raw):
        item_name = f"{name}[{index}]"
        item = _mapping(item_raw, item_name)
        _keys(item, required=fields, name=item_name)
        arm_id = _text(item["arm_id"], f"{item_name}.arm_id")
        if arm_id in seen:
            raise ValueError(f"{name} contains duplicate arm_id {arm_id}")
        seen.add(arm_id)
        row = {"arm_id": arm_id}
        for field in counts:
            row[field] = _nullable_count(item[field], f"{item_name}.{field}")
        rows.append(row)
    return sorted(rows, key=lambda row: row["arm_id"])


def _validate_d6_units(value: Any, model_class: str, name: str) -> list[dict[str, Any]]:
    raw = _sequence(value, name)
    if len(raw) > MAX_LEDGER_ROWS:
        raise ValueError(f"{name} exceeds {MAX_LEDGER_ROWS} entries")
    rows = []
    seen: set[tuple[str, str]] = set()
    if model_class == "human":
        fields = D6_HUMAN_UNIT_FIELDS
        flags = D6_HUMAN_UNIT_FLAGS
        disposition_field = "disposition"
        dispositions = D6_HUMAN_DISPOSITIONS
    else:
        fields = D6_ANIMAL_UNIT_FIELDS
        flags = D6_ANIMAL_UNIT_FLAGS
        disposition_field = "terminal_disposition"
        dispositions = D6_ANIMAL_DISPOSITIONS
    for index, item_raw in enumerate(raw):
        item_name = f"{name}[{index}]"
        item = _mapping(item_raw, item_name)
        _keys(item, required=fields, name=item_name)
        unit_id = _text(item["unit_id"], f"{item_name}.unit_id")
        arm_id = _text(item["arm_id"], f"{item_name}.arm_id")
        key = (unit_id, arm_id)
        if key in seen:
            raise ValueError(f"{name} contains duplicate (unit_id, arm_id) row")
        seen.add(key)
        disposition = _nullable_text(item[disposition_field], f"{item_name}.{disposition_field}")
        if disposition is not None and disposition not in dispositions:
            raise ValueError(f"{item_name}.{disposition_field} is unsupported")
        row: dict[str, Any] = {
            "unit_id": unit_id,
            "arm_id": arm_id,
            disposition_field: disposition,
        }
        for field in flags:
            row[field] = _nullable_boolean(item[field], f"{item_name}.{field}")
        rows.append(row)
    return sorted(rows, key=lambda row: (row["unit_id"], row["arm_id"]))


def _validate_d6_hazard_assessments(value: Any, name: str) -> list[dict[str, Any]]:
    raw = _sequence(value, name)
    if len(raw) > MAX_ARMS:
        raise ValueError(f"{name} exceeds {MAX_ARMS} entries")
    rows = []
    seen: set[str] = set()
    for index, item_raw in enumerate(raw):
        item_name = f"{name}[{index}]"
        item = _mapping(item_raw, item_name)
        _keys(
            item,
            required={
                "arm_id",
                "hazard_kind",
                "applicable_modalities",
                "reference_status",
                "expected_lesion_kinds",
                "expected_lesion_confirmed",
                "description",
            },
            name=item_name,
        )
        arm_id = _text(item["arm_id"], f"{item_name}.arm_id")
        if arm_id in seen:
            raise ValueError(f"{name} contains duplicate arm_id {arm_id}")
        seen.add(arm_id)
        hazard_kind = _text(item["hazard_kind"], f"{item_name}.hazard_kind")
        if hazard_kind not in D6_ALLOWED_HAZARD_KINDS:
            raise ValueError(f"{item_name}.hazard_kind is unsupported")
        modalities = _ids(item["applicable_modalities"], f"{item_name}.applicable_modalities", maximum=8)
        if any(modality not in D6_HAZARD_TRIGGER_MODALITIES for modality in modalities):
            raise ValueError(f"{item_name}.applicable_modalities contains an unsupported modality")
        reference_status = _text(item["reference_status"], f"{item_name}.reference_status")
        if reference_status not in D6_HAZARD_REFERENCE_STATUSES:
            raise ValueError(f"{item_name}.reference_status is unsupported")
        expected_lesions = _ids(item["expected_lesion_kinds"], f"{item_name}.expected_lesion_kinds", maximum=len(D6_ALLOWED_LESION_KINDS))
        if any(lesion_kind not in D6_ALLOWED_LESION_KINDS for lesion_kind in expected_lesions):
            raise ValueError(f"{item_name}.expected_lesion_kinds contains an unsupported lesion kind")
        rows.append({
            "arm_id": arm_id,
            "hazard_kind": hazard_kind,
            "applicable_modalities": modalities,
            "reference_status": reference_status,
            "expected_lesion_kinds": expected_lesions,
            "expected_lesion_confirmed": _nullable_boolean(
                item["expected_lesion_confirmed"], f"{item_name}.expected_lesion_confirmed"
            ),
            "description": _text(item["description"], f"{item_name}.description", maximum=2000),
        })
    return sorted(rows, key=lambda row: row["arm_id"])


def _validate_withdrawal_control(value: Any, name: str) -> dict[str, Any]:
    item = _mapping(value, name)
    _keys(
        item,
        required={
            "off_active_treatment_during_durability",
            "same_schedule_as_treated",
            "control_matches_intervention",
            "applicability_rationale",
            "description",
        },
        name=name,
    )
    return {
        "off_active_treatment_during_durability": _boolean(
            item["off_active_treatment_during_durability"], f"{name}.off_active_treatment_during_durability"
        ),
        "same_schedule_as_treated": _boolean(item["same_schedule_as_treated"], f"{name}.same_schedule_as_treated"),
        "control_matches_intervention": _boolean(
            item["control_matches_intervention"], f"{name}.control_matches_intervention"
        ),
        "applicability_rationale": _text(
            item["applicability_rationale"], f"{name}.applicability_rationale", maximum=2000
        ),
        "description": _text(item["description"], f"{name}.description", maximum=2000),
    }


def _validate_d7_outcome_definitions(value: Any, name: str) -> dict[str, Any]:
    item = _mapping(value, name)
    _keys(
        item,
        required={
            "prespecified",
            "nonresponse_definition",
            "rebound_definition",
            "loss_of_effect_definition",
            "description",
        },
        name=name,
    )
    return {
        "prespecified": _boolean(item["prespecified"], f"{name}.prespecified"),
        "nonresponse_definition": _text(
            item["nonresponse_definition"], f"{name}.nonresponse_definition", maximum=2000
        ),
        "rebound_definition": _text(item["rebound_definition"], f"{name}.rebound_definition", maximum=2000),
        "loss_of_effect_definition": _text(
            item["loss_of_effect_definition"], f"{name}.loss_of_effect_definition", maximum=2000
        ),
        "description": _text(item["description"], f"{name}.description", maximum=2000),
    }


def _validate_d7_attrition_accounting(value: Any, name: str) -> dict[str, Any]:
    item = _mapping(value, name)
    _keys(item, required={"arms", "units"}, name=name)
    raw_arms = _sequence(item["arms"], f"{name}.arms")
    if len(raw_arms) > MAX_ARMS:
        raise ValueError(f"{name}.arms exceeds {MAX_ARMS} entries")
    arms = []
    seen_arms: set[str] = set()
    for index, row_raw in enumerate(raw_arms):
        row_name = f"{name}.arms[{index}]"
        row = _mapping(row_raw, row_name)
        _keys(row, required=D7_ARM_FIELDS, name=row_name)
        arm_id = _text(row["arm_id"], f"{row_name}.arm_id")
        if arm_id in seen_arms:
            raise ValueError(f"{name}.arms contains duplicate arm_id {arm_id}")
        seen_arms.add(arm_id)
        normalized_row = {"arm_id": arm_id}
        for field in D7_ARM_COUNTS:
            normalized_row[field] = _nullable_count(row[field], f"{row_name}.{field}")
        arms.append(normalized_row)
    raw_units = _sequence(item["units"], f"{name}.units")
    if len(raw_units) > MAX_LEDGER_ROWS:
        raise ValueError(f"{name}.units exceeds {MAX_LEDGER_ROWS} entries")
    units = []
    seen_units: set[tuple[str, str]] = set()
    for index, row_raw in enumerate(raw_units):
        row_name = f"{name}.units[{index}]"
        row = _mapping(row_raw, row_name)
        _keys(row, required=D7_UNIT_FIELDS, name=row_name)
        unit_id = _text(row["unit_id"], f"{row_name}.unit_id")
        arm_id = _text(row["arm_id"], f"{row_name}.arm_id")
        key = (unit_id, arm_id)
        if key in seen_units:
            raise ValueError(f"{name}.units contains duplicate (unit_id, arm_id) row")
        seen_units.add(key)
        disposition = _nullable_text(row["disposition"], f"{row_name}.disposition")
        if disposition is not None and disposition not in D7_DISPOSITIONS:
            raise ValueError(f"{row_name}.disposition is unsupported")
        normalized_row = {"unit_id": unit_id, "arm_id": arm_id, "disposition": disposition}
        for field in D7_UNIT_FLAGS:
            normalized_row[field] = _nullable_boolean(row[field], f"{row_name}.{field}")
        units.append(normalized_row)
    return {
        "arms": sorted(arms, key=lambda row: row["arm_id"]),
        "units": sorted(units, key=lambda row: (row["unit_id"], row["arm_id"])),
    }


def _validate_evidence_ledger(value: Any, registries: Mapping[str, Any], model_class: str, tissue_kind: str) -> dict[str, Any]:
    raw = _mapping(value, "evidence_ledger")
    expected = set(DOMAIN_LEDGER_KEYS.values())
    _keys(raw, required=expected, name="evidence_ledger")
    arms = {item["arm_id"]: item for item in registries["arms"]}
    endpoints = {item["endpoint_id"]: item for item in registries["endpoints"]}
    ledger: dict[str, Any] = {}
    for domain in EMPIRICAL_DOMAINS:
        key = DOMAIN_LEDGER_KEYS[domain]
        name = f"evidence_ledger.{key}"
        entry = _mapping(raw[key], name)
        required_fields = set(D1_COMMON_LEDGER_FIELDS)
        if domain == VISIBLE_COLOR_DOMAIN:
            required_fields |= D1_EXTRA_LEDGER_FIELDS
        elif domain == MELANOCYTE_DOMAIN:
            required_fields |= D2_EXTRA_LEDGER_FIELDS
        elif domain == CLONAL_DOMAIN:
            required_fields |= D3_EXTRA_LEDGER_FIELDS
        elif domain == GENOMIC_DOMAIN:
            required_fields |= D4_EXTRA_LEDGER_FIELDS
        elif domain == TISSUE_FUNCTION_DOMAIN:
            required_fields |= D5_EXTRA_LEDGER_FIELDS
        elif domain == ONCOGENIC_DOMAIN:
            required_fields |= D6_EXTRA_LEDGER_FIELDS
        elif domain == DURABILITY_DOMAIN:
            required_fields |= D7_EXTRA_LEDGER_FIELDS
        optional_fields = {"hazard_control_assessments"} if domain == ONCOGENIC_DOMAIN else set()
        _keys(entry, required=required_fields, optional=optional_fields, name=name)
        normalized: dict[str, Any] = {
            "status": _status(entry["status"], f"{name}.status"),
            "provenance": _provenance(entry["provenance"], f"{name}.provenance"),
            "design": _design(entry["design"], f"{name}.design"),
            "limitations": _text(entry["limitations"], f"{name}.limitations", maximum=4000),
        }
        normalized["treated_arm_ids"] = _arm_identifier_list(entry, "treated_arm_ids", "treated", arms, name)
        normalized["comparator_arm_ids"] = _arm_identifier_list(entry, "comparator_arm_ids", "comparator", arms, name)
        endpoint_ids = _ids(entry["required_endpoint_ids"], f"{name}.required_endpoint_ids", maximum=MAX_ENDPOINTS)
        if any(endpoint_id not in endpoints or endpoints[endpoint_id]["domain"] != domain for endpoint_id in endpoint_ids):
            raise ValueError(f"{name}.required_endpoint_ids must reference endpoints from its own native pigmentation domain")
        normalized["required_endpoint_ids"] = endpoint_ids
        normalized["endpoint_prespecified"] = _boolean(entry["endpoint_prespecified"], f"{name}.endpoint_prespecified")
        if domain == VISIBLE_COLOR_DOMAIN:
            normalized.update({
                "follow_up_duration_time_units": _number(
                    entry["follow_up_duration_time_units"],
                    f"{name}.follow_up_duration_time_units",
                    nullable=True,
                    positive=True,
                ),
                "schedule": _validate_schedule(entry["schedule"], f"{name}.schedule"),
                "color_claim": _validate_color_claim(entry["color_claim"], f"{name}.color_claim"),
            })
        elif domain in (MELANOCYTE_DOMAIN, CLONAL_DOMAIN, GENOMIC_DOMAIN):
            normalized.update({
                "follow_up_duration_time_units": _number(
                    entry["follow_up_duration_time_units"],
                    f"{name}.follow_up_duration_time_units",
                    nullable=True,
                    positive=True,
                ),
                "schedule": _validate_schedule(
                    entry["schedule"],
                    f"{name}.schedule",
                    allowed_kinds=GENERIC_MEASUREMENT_KINDS,
                    phases=GENERIC_PHASES,
                    label="baseline/final",
                ),
            })
            if domain == MELANOCYTE_DOMAIN:
                normalized["old_new_claim_made"] = _boolean(entry["old_new_claim_made"], f"{name}.old_new_claim_made")
            elif domain == CLONAL_DOMAIN:
                normalized["clonal_applicability"] = _boolean(entry["clonal_applicability"], f"{name}.clonal_applicability")
                normalized["clonal_applicability_rationale"] = _text(
                    entry["clonal_applicability_rationale"], f"{name}.clonal_applicability_rationale", maximum=2000
                )
            else:
                normalized["uv_exposure_details"] = _validate_uv_exposure_details(
                    entry["uv_exposure_details"], f"{name}.uv_exposure_details"
                )
        elif domain == TISSUE_FUNCTION_DOMAIN:
            normalized.update({
                "follow_up_duration_time_units": _number(
                    entry["follow_up_duration_time_units"],
                    f"{name}.follow_up_duration_time_units",
                    nullable=True,
                    positive=True,
                ),
                "schedule": _validate_schedule(
                    entry["schedule"],
                    f"{name}.schedule",
                    allowed_kinds=GENERIC_MEASUREMENT_KINDS,
                    phases=GENERIC_PHASES,
                    label="baseline/final",
                ),
                "subgate_details": _validate_d5_subgate_details(
                    entry["subgate_details"], tissue_kind, f"{name}.subgate_details"
                ),
            })
        elif domain == ONCOGENIC_DOMAIN:
            normalized.update({
                "follow_up_duration_time_units": _number(
                    entry["follow_up_duration_time_units"],
                    f"{name}.follow_up_duration_time_units",
                    nullable=True,
                    positive=True,
                ),
                "exposure_duration_time_units": _number(
                    entry["exposure_duration_time_units"],
                    f"{name}.exposure_duration_time_units",
                    nullable=True,
                    positive=True,
                ),
                "schedule": _validate_schedule(
                    entry["schedule"],
                    f"{name}.schedule",
                    allowed_kinds=GENERIC_MEASUREMENT_KINDS,
                    phases=GENERIC_PHASES,
                    label="baseline/final",
                ),
                "lesion_definitions": _validate_d6_lesion_definitions(
                    entry["lesion_definitions"], f"{name}.lesion_definitions"
                ),
                "surveillance_details": _validate_d6_surveillance_details(
                    entry["surveillance_details"], model_class, f"{name}.surveillance_details"
                ),
                "arm_accounting": _validate_d6_arm_accounting(
                    entry["arm_accounting"], model_class, f"{name}.arm_accounting"
                ),
                "units": _validate_d6_units(entry["units"], model_class, f"{name}.units"),
            })
            if "hazard_control_assessments" in entry:
                normalized["hazard_control_assessments"] = _validate_d6_hazard_assessments(
                    entry["hazard_control_assessments"], f"{name}.hazard_control_assessments"
                )
        elif domain == DURABILITY_DOMAIN:
            normalized.update({
                "follow_up_duration_time_units": _number(
                    entry["follow_up_duration_time_units"],
                    f"{name}.follow_up_duration_time_units",
                    nullable=True,
                    positive=True,
                ),
                "schedule": _validate_schedule(
                    entry["schedule"],
                    f"{name}.schedule",
                    allowed_kinds=frozenset({POST_WITHDRAWAL_MEASUREMENT}),
                    phases=POST_WITHDRAWAL_PHASES,
                    label="post-withdrawal",
                ),
                "washout_duration_time_units": _number(
                    entry["washout_duration_time_units"],
                    f"{name}.washout_duration_time_units",
                    nullable=True,
                ),
                "genomic_chromatin_persistence_claim_made": _boolean(
                    entry["genomic_chromatin_persistence_claim_made"],
                    f"{name}.genomic_chromatin_persistence_claim_made",
                ),
                "withdrawal_control": _validate_withdrawal_control(
                    entry["withdrawal_control"], f"{name}.withdrawal_control"
                ),
                "outcome_definitions": _validate_d7_outcome_definitions(
                    entry["outcome_definitions"], f"{name}.outcome_definitions"
                ),
                "attrition_accounting": _validate_d7_attrition_accounting(
                    entry["attrition_accounting"], f"{name}.attrition_accounting"
                ),
            })
        ledger[key] = normalized
    return ledger


def _observation_status(record: Mapping[str, Any], assay: Mapping[str, Any]) -> str:
    if record["status"] in ("not_assessed", "unevaluable"):
        return record["status"]
    kind = record["provenance"]["record_kind"]
    if kind == "synthetic":
        return "synthetic_declared"
    if kind in ("derived", "model"):
        return "inferred_only"
    if not record["direct_empirical"] or not record["direct_measurement"]:
        return "inferred_only"
    if assay["provenance"]["record_kind"] != "measured" or not assay["direct_empirical"] or not assay["direct_measurement"]:
        return "inferred_only"
    if "color_values" in record:
        if record["color_values"] is None:
            return "insufficient"
    elif "native_value" in record:
        if record["native_value"] is None:
            return "insufficient"
    elif "clone_partition" in record:
        if record["clone_partition"] is None:
            return "insufficient"
    elif "surveillance_findings" in record:
        if record["surveillance_findings"] is None:
            return "insufficient"
    else:
        return "insufficient"
    return "measured_declared"


def _qc_occurrence_status(record: Mapping[str, Any], assay: Mapping[str, Any]) -> str:
    if record["status"] in ("not_assessed", "unevaluable"):
        return record["status"]
    if record["status"] == "failed":
        return "failed"
    kind = record["provenance"]["record_kind"]
    if kind == "synthetic":
        return "synthetic_declared"
    if kind in ("derived", "model") or not record["direct_empirical"] or not record["direct_measurement"]:
        return "inferred_only"
    if assay["provenance"]["record_kind"] != "measured" or not assay["direct_empirical"] or not assay["direct_measurement"]:
        return "inferred_only"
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
    if unit["genetic_background_id"].strip().lower() in UNKNOWN_METADATA_TOKENS:
        unknown_or_mixed.append(f"genetic_background_id={unit['genetic_background_id']}")
    if unit["age_cohort_class"] not in ("pediatric", "adult", "older_adult", "other"):
        unknown_or_mixed.append(f"age_cohort_class={unit['age_cohort_class']}")
    if unit["baseline_pigmentation_class"] not in ("light", "medium", "dark", "other"):
        unknown_or_mixed.append(f"baseline_pigmentation_class={unit['baseline_pigmentation_class']}")
    return unknown_or_mixed, inconsistent


def _unit_metadata_problems(unit: Mapping[str, Any]) -> list[str]:
    unknown_or_mixed, inconsistent = _unit_metadata_analysis(unit)
    return [*unknown_or_mixed, *inconsistent]


def _stratum_key(unit: Mapping[str, Any]) -> tuple[str, str, str, str, str]:
    return (
        unit["sex"],
        unit["genetic_background_id"],
        unit["age_cohort_class"],
        unit["baseline_pigmentation_class"],
        unit["site_id"],
    )


def _stratum_label(key: tuple[str, str, str, str, str]) -> str:
    return f"sex={key[0]},genetic_background_id={key[1]},age_cohort_class={key[2]},baseline_pigmentation_class={key[3]},site_id={key[4]}"


def _unit_provenance_accounting(domain: str, entry: Mapping[str, Any], registries: Mapping[str, Any]) -> dict[str, Any]:
    units = {item["unit_id"]: item for item in registries["independent_units"]}
    _, arm_units = _arm_maps(registries)
    issues: list[tuple[str, str]] = []
    statuses: list[str] = []
    assessments: list[dict[str, Any]] = []
    for arm_id in sorted(set(entry["treated_arm_ids"] + entry["comparator_arm_ids"])):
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
                "genetic_background_id": unit["genetic_background_id"],
                "age_cohort_class": unit["age_cohort_class"],
                "baseline_pigmentation_class": unit["baseline_pigmentation_class"],
                "site_id": unit["site_id"],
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


def _design_issues(issues: _Issues, entry: Mapping[str, Any], arm_units: Mapping[str, set[str]], label: str) -> None:
    treated = entry["treated_arm_ids"]
    comparators = entry["comparator_arm_ids"]
    if not treated or not comparators:
        issues.add("missing_structured_arms", f"{label} requires structured treated and comparator arms; a comparator text label alone cannot pass.")
    for arm_id in sorted(set(treated + comparators)):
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


def _negative_comparator_issues(issues: _Issues, entry: Mapping[str, Any], registries: Mapping[str, Any], label: str) -> None:
    arms, arm_units = _arm_maps(registries)
    units = {item["unit_id"]: item for item in registries["independent_units"]}
    selected_arms = sorted(set(entry["treated_arm_ids"] + entry["comparator_arm_ids"]))
    for arm_id in selected_arms:
        all_strata: dict[tuple[str, str, str, str, str], int] = {}
        measured_strata: dict[tuple[str, str, str, str, str], int] = {}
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
        if arms[arm_id]["control_class"] == "negative_control" and arms[arm_id]["matched_to_treated"] is True
    ]
    if not negative_arms:
        issues.add(
            "missing_matched_negative_comparator",
            f"{label} requires a stratum-matched negative comparator arm; an active comparator, positive hazard/reference, or unmatched arm cannot substitute.",
        )
    else:
        negative_strata = {
            _stratum_key(units[unit_id])
            for arm_id in negative_arms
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
                    f"{label} treated arm {treated_id} strata do not exactly match matched negative comparator strata on (sex, genetic_background_id, age_cohort_class, baseline_pigmentation_class, site_id); treated strata missing in negative comparator: [{missing_text}]; unmatched negative-comparator strata: [{extra_text}].",
                )
    treated_strata_union = {
        _stratum_key(units[unit_id])
        for arm_id in entry["treated_arm_ids"]
        for unit_id in arm_units[arm_id]
    }
    for arm_id in sorted(entry["comparator_arm_ids"]):
        if arm_id in negative_arms:
            continue
        comparator_strata = {_stratum_key(units[unit_id]) for unit_id in arm_units[arm_id]}
        unmatched = sorted(comparator_strata - treated_strata_union)
        if unmatched:
            code = "hazard_reference_unmatched_stratum" if arms[arm_id]["control_class"] == "positive_hazard_reference" else "comparator_unmatched_stratum"
            issues.add(
                code,
                f"{label} comparator arm {arm_id} strata are not matched to treated strata and must not be silently pooled; unmatched strata: [{'; '.join(_stratum_label(key) for key in unmatched)}].",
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
            "control_class": arms[arm_id]["control_class"],
            "matched_to_treated": arms[arm_id]["matched_to_treated"],
            "independent_unit_count": len(units),
            "measured_independent_unit_count": sum(unit_kinds[unit_id] == "measured" for unit_id in units),
        })
    return records, len(union_units)


def _clone_registry_provenance(clones: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    return [
        {
            "clone_id": clone["clone_id"],
            "record_kind": clone["provenance"]["record_kind"],
            "direct_empirical": clone["direct_empirical"],
            "direct_measurement": clone["direct_measurement"],
            "source_description": clone["provenance"]["source_description"],
            "source_locator": clone["provenance"]["source_locator"],
        }
        for clone in clones
    ]


def _clonal_evidence_present(
    registries: Mapping[str, Any],
    observations: Sequence[Mapping[str, Any]],
) -> bool:
    endpoints = {item["endpoint_id"]: item for item in registries["endpoints"]}
    return any(
        item["role"] == D3_CLONE_PARTITION_ROLE for item in registries["endpoints"]
    ) or any(
        endpoints[observation["endpoint_id"]]["role"] == D3_CLONE_PARTITION_ROLE
        for observation in observations
    )


def _clone_provenance_gate_statuses(
    issues: _Issues,
    clones: Sequence[Mapping[str, Any]],
    label: str,
) -> list[str]:
    statuses: list[str] = []
    for clone in clones:
        kind = clone["provenance"]["record_kind"]
        if kind == "synthetic":
            issues.add(
                "synthetic_clone_provenance",
                f"{label} clone {clone['clone_id']} has synthetic provenance; declared clone labels must be measured and direct.",
            )
            statuses.append("synthetic_declared")
        elif kind in ("derived", "model"):
            issues.add(
                "inferred_clone_provenance",
                f"{label} clone {clone['clone_id']} has {kind} provenance; declared clone labels must be measured and direct.",
            )
            statuses.append("inferred_only")
        elif not clone["direct_empirical"] or not clone["direct_measurement"]:
            issues.add(
                "non_direct_clone_provenance",
                f"{label} clone {clone['clone_id']} lacks direct_empirical/direct_measurement declaration; declared clone labels must be measured and direct.",
            )
            statuses.append("inferred_only")
        else:
            statuses.append("measured_declared")
    return statuses


def _clone_provenance_statuses_for_clonal_gate(
    issues: _Issues,
    registries: Mapping[str, Any],
    clonal_applicability: bool,
    clonal_evidence: bool,
    label: str,
) -> list[str]:
    statuses: list[str] = []
    if clonal_applicability or registries["clones"] or clonal_evidence:
        statuses = _clone_provenance_gate_statuses(issues, registries["clones"], label)
    if not clonal_applicability and clonal_evidence:
        issues.add(
            "clonal_applicability_false_with_clone_evidence",
            f"{label} declares clonal_applicability false but clonal endpoint or observation evidence is present; this closed flag/evidence contradiction requires reconciliation.",
        )
    return statuses


def _tissue_context_issues(
    issues: _Issues,
    label: str,
    observation: Mapping[str, Any],
    tissue_kind: str,
    *,
    role: str | None = None,
    visible_exact: bool = False,
) -> None:
    specimen_context = observation["specimen_context"]
    if specimen_context not in DIRECT_SPECIMEN_CONTEXTS:
        return
    if visible_exact and role in VISIBLE_COLOR_ROLES:
        expected = D1_VISIBLE_COLOR_SPECIMEN_CONTEXT_BY_TISSUE[tissue_kind]
        if specimen_context != expected:
            issues.add(
                "ineligible_visible_color_specimen_context",
                f"{label} observation {observation['observation_id']} visible-color role {role} target tissue {tissue_kind} requires exact D1 specimen_context {expected}; declared {specimen_context} is not eligible.",
            )
        return
    allowed = TISSUE_COMPATIBLE_DIRECT_SPECIMEN_CONTEXTS[tissue_kind]
    if specimen_context not in allowed:
        issues.add(
            "ineligible_tissue_specimen_context",
            f"{label} observation {observation['observation_id']} specimen_context {specimen_context} is not tissue-compatible for target tissue {tissue_kind}; allowed direct contexts are {sorted(allowed)}.",
        )


def _cross_domain_consistency(
    ledger: Mapping[str, Any],
    arms: Mapping[str, Mapping[str, Any]],
) -> tuple[dict[str, Any], list[tuple[str, str]]]:
    issues: list[tuple[str, str]] = []
    treated_by_domain = {
        domain: list(ledger[DOMAIN_LEDGER_KEYS[domain]]["treated_arm_ids"])
        for domain in EMPIRICAL_DOMAINS
    }
    treated_consistent = len({tuple(value) for value in treated_by_domain.values()}) <= 1
    if not treated_consistent:
        issues.append((
            "cross_domain_treated_arm_mismatch",
            f"All D1-D7 treated_arm_ids must describe the same selected treated cohort for this single-scope report; declared {treated_by_domain}.",
        ))
    core_domains = (
        VISIBLE_COLOR_DOMAIN,
        MELANOCYTE_DOMAIN,
        CLONAL_DOMAIN,
        GENOMIC_DOMAIN,
        TISSUE_FUNCTION_DOMAIN,
        DURABILITY_DOMAIN,
    )
    core_comparator_by_domain = {
        domain: list(ledger[DOMAIN_LEDGER_KEYS[domain]]["comparator_arm_ids"])
        for domain in core_domains
    }
    core_comparator_consistent = len({tuple(value) for value in core_comparator_by_domain.values()}) <= 1
    if not core_comparator_consistent:
        issues.append((
            "cross_domain_core_comparator_arm_mismatch",
            f"D1-D5 and D7 core comparator_arm_ids must match; declared {core_comparator_by_domain}.",
        ))
    core_comparator_union = sorted({
        arm_id for value in core_comparator_by_domain.values() for arm_id in value
    })
    d6_comparators = sorted(ledger["oncogenic_outcomes"]["comparator_arm_ids"])
    missing_core = sorted(set(core_comparator_union) - set(d6_comparators))
    if missing_core:
        issues.append((
            "cross_domain_d6_core_comparator_mismatch",
            f"D6 comparator_arm_ids must retain every core negative/comparator arm {core_comparator_union}; missing {missing_core}.",
        ))
    extra_d6 = sorted(set(d6_comparators) - set(core_comparator_union))
    non_hazard_extra = [
        arm_id for arm_id in extra_d6 if arms[arm_id]["control_class"] != "positive_hazard_reference"
    ]
    if non_hazard_extra:
        issues.append((
            "cross_domain_d6_nonhazard_comparator",
            f"D6 may add only declared positive_hazard_reference comparators beyond core comparator arms; non-hazard extras: {non_hazard_extra}.",
        ))
    summary = {
        "treated_arm_ids_by_domain": treated_by_domain,
        "treated_cohort_consistent": treated_consistent,
        "core_comparator_arm_ids_by_domain": core_comparator_by_domain,
        "core_comparator_cohort_consistent": core_comparator_consistent,
        "d6_comparator_arm_ids": d6_comparators,
        "d6_missing_core_comparator_arm_ids": missing_core,
        "d6_extra_comparator_arm_ids": extra_d6,
        "d6_extra_comparator_hazard_only": not non_hazard_extra,
        "d7_primary_final_selection": "mapped_primary_selected_arms_and_units_only",
        "blocking_codes": sorted({code for code, _reason in issues}),
        "blocking_reasons": [reason for _code, reason in issues],
    }
    return summary, issues


def _visible_color_stratification(entry: Mapping[str, Any], registries: Mapping[str, Any]) -> tuple[list[dict[str, Any]], bool]:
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
            arm_denominators.append({
                "arm_id": arm_id,
                "role": arms[arm_id]["role"],
                "control_class": arms[arm_id]["control_class"],
                "comparator_kind": arms[arm_id]["comparator_kind"],
                "matched_to_treated": arms[arm_id]["matched_to_treated"],
                "independent_unit_count": len(arm_stratum_units),
                "measured_independent_unit_count": sum(
                    units[unit_id]["provenance"]["record_kind"] == "measured" for unit_id in arm_stratum_units
                ),
                "unit_ids": arm_stratum_units,
            })
        stratum_unit_ids = sorted({
            unit_id for arm_id in selected_arms for unit_id in arm_units[arm_id]
            if _stratum_key(units[unit_id]) == key
        })
        strata.append({
            "sex": key[0],
            "genetic_background_id": key[1],
            "age_cohort_class": key[2],
            "baseline_pigmentation_class": key[3],
            "site_id": key[4],
            "unit_ids": stratum_unit_ids,
            "arm_ids": sorted({
                item["arm_id"] for item in arm_denominators if item["independent_unit_count"] > 0
            }),
            "initial_allocated_unit_count": len(stratum_unit_ids),
            "initial_arm_allocation_count": sum(item["independent_unit_count"] for item in arm_denominators),
            "measured_initial_arm_allocation_count": sum(
                item["measured_independent_unit_count"] for item in arm_denominators
            ),
            "arm_denominators": arm_denominators,
        })
    metadata_complete = all(
        not _unit_metadata_problems(units[unit_id])
        for arm_id in selected_arms
        for unit_id in arm_units[arm_id]
    )
    return strata, metadata_complete


def _color_signature(observation: Mapping[str, Any]) -> tuple[Any, ...]:
    values = observation["color_values"]
    value_key = tuple(sorted(values.items())) if values is not None else None
    return (
        observation["assay_id"],
        observation["site_id"],
        observation["compartment_id"],
        observation["native_unit"],
        value_key,
    )


def _matching_color_assessments(
    observation_index: _ObservationIndex,
    assessments: Mapping[str, str],
    endpoint_id: str,
    arm_id: str,
    unit_id: str,
    kind: str,
    time: float,
) -> tuple[list[Mapping[str, Any]], list[Mapping[str, Any]], list[str]]:
    matching = observation_index.match(
        VISIBLE_COLOR_DOMAIN, (endpoint_id,), arm_id, unit_id, kind, time
    )
    direct = [item for item in matching if assessments[item["observation_id"]] == "measured_declared"]
    nonmeasured = sorted(item["observation_id"] for item in matching if assessments[item["observation_id"]] != "measured_declared")
    return matching, direct, nonmeasured


def _require_color_assessment(
    issues: _Issues,
    gaps: _Gaps,
    counts: dict[str, int],
    observation_index: _ObservationIndex,
    assessments: Mapping[str, str],
    domain: str,
    endpoint_id: str,
    arm_id: str,
    unit_id: str,
    kind: str,
    time: float,
    budget: _RequiredCombinationBudget,
) -> list[Mapping[str, Any]]:
    _charge_required_combination(budget, counts, domain, domain)
    matching, direct, nonmeasured = _matching_color_assessments(
        observation_index, assessments, endpoint_id, arm_id, unit_id, kind, time
    )
    conflict = len({_color_signature(item) for item in direct}) > 1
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
            f"{domain} endpoint {endpoint_id}, arm {arm_id}, unit {unit_id} has contradictory repeated direct color values or methods at {kind} time {time}.",
        )
    return direct


def _visible_color_qc_issues(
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
        records = [
            item for item in qc_records
            if item["assay_id"] == assay_id and item["kind"] == required_kind and item["component"] == "color_calibration"
        ]
        if not records:
            issues.add(
                "missing_visible_color_calibration_qc",
                f"{label} lacks required {required_kind} color_calibration QC for calibrated assay {assay_id}.",
            )
            statuses.append("not_assessed")
            continue
        for record in sorted(records, key=lambda item: item["qc_id"]):
            status = _qc_occurrence_status(record, assay)
            statuses.append(status)
            if record["status"] != "passed":
                issues.add("calibration_qc_not_passed", f"{label} calibration QC {record['qc_id']} for assay {assay_id} has status {record['status']}; a passing direct calibration QC is required.")
            if status != "measured_declared":
                issues.add("nonmeasured_calibration_qc", f"{label} calibration QC {record['qc_id']} for assay {assay_id} is {status}, not a direct measured occurrence.")


def _domain_component_qc_issues(
    issues: _Issues,
    label: str,
    domain: str,
    prefix: str,
    assay_ids: Sequence[str],
    qc_records: Sequence[Mapping[str, Any]],
    assays: Mapping[str, Mapping[str, Any]],
    statuses: list[str],
    required_components: Sequence[str],
) -> None:
    for assay_id in sorted(set(assay_ids)):
        assay = assays[assay_id]
        required_kind = DOMAIN_QC_KIND[domain]
        for component in required_components:
            records = [
                item for item in qc_records
                if item["assay_id"] == assay_id and item["kind"] == required_kind and item["component"] == component
            ]
            if not records:
                issues.add(
                    f"missing_{prefix}_qc_component",
                    f"{label} assay {assay_id} lacks required {required_kind} QC component {component}.",
                )
                statuses.append("not_assessed")
                continue
            for record in sorted(records, key=lambda item: item["qc_id"]):
                status = _qc_occurrence_status(record, assay)
                statuses.append(status)
                if record["status"] != "passed":
                    issues.add(
                        f"{prefix}_qc_not_passed",
                        f"{label} {component} QC {record['qc_id']} for assay {assay_id} has status {record['status']}; a passing direct QC component is required.",
                    )
                if status != "measured_declared":
                    issues.add(
                        f"nonmeasured_{prefix}_qc",
                        f"{label} {component} QC {record['qc_id']} for assay {assay_id} is {status}, not a direct measured occurrence.",
                    )


def _pick_direct_color(direct: Sequence[Mapping[str, Any]]) -> tuple[Mapping[str, Any] | None, dict[str, float] | None, str | None]:
    if not direct:
        return None, None, None
    first = sorted(direct, key=lambda item: item["observation_id"])[0]
    if len({_color_signature(item) for item in direct}) != 1:
        return first, None, None
    return first, first["color_values"], first["native_unit"]


def _visible_color_gate(
    root_kind: str,
    document: Mapping[str, Any],
    registries: Mapping[str, Any],
    observations: Sequence[Mapping[str, Any]],
    assessments: Mapping[str, str],
    qc_records: Sequence[Mapping[str, Any]],
    unit_accounting: Mapping[str, Any],
    observation_index: _ObservationIndex,
    budget: _RequiredCombinationBudget,
) -> tuple[dict[str, Any], dict[str, Any]]:
    domain = VISIBLE_COLOR_DOMAIN
    label = domain
    entry = document["evidence_ledger"]["visible_color_phenotype"]
    tissue_kind = document["target_tissue"]["tissue_kind"]
    target_site_id = document["target_site"]["site_id"]
    expected_role = VISIBLE_COLOR_ROLE_BY_TISSUE[tissue_kind]
    issues = _Issues()
    gaps = _Gaps()
    _add_base_issues(issues, entry, label, root_kind)
    arms, arm_units = _arm_maps(registries)
    endpoints = {item["endpoint_id"]: item for item in registries["endpoints"]}
    assays = {item["assay_id"]: item for item in registries["assays"]}
    _design_issues(issues, entry, arm_units, label)
    _negative_comparator_issues(issues, entry, registries, label)
    issues.extend(unit_accounting["issues"])
    required_endpoints = list(entry["required_endpoint_ids"])
    if not required_endpoints:
        issues.add("missing_required_endpoints", f"{label} has no required native visible-color endpoint identities.")
    for endpoint_id in required_endpoints:
        endpoint = endpoints[endpoint_id]
        if endpoint["role"] != expected_role:
            issues.add(
                "proxy_or_incompatible_endpoint_role",
                f"{label} endpoint {endpoint_id} role {endpoint['role']} is not the target-tissue direct visible-color role {expected_role}; melanin index, uncalibrated photographs, single-scalar luminance, and proxy endpoints cannot substitute.",
            )
    if not entry["endpoint_prespecified"]:
        issues.add("endpoint_not_prespecified", f"{label} endpoint identity is not prespecified.")
    follow_up = entry["follow_up_duration_time_units"]
    schedule = entry["schedule"]
    schedule_assessments = schedule["required_assessments"]
    horizon = schedule["final_required_horizon"]
    if follow_up is None or follow_up <= 0:
        issues.add("missing_follow_up_duration", f"{label} requires a positive declared final follow-up duration.")
    if not schedule["prespecified"]:
        issues.add("schedule_not_prespecified", f"{label} color assessment schedule is not prespecified.")
    if not schedule_assessments:
        issues.add("empty_required_schedule", f"{label} has no prespecified required baseline/final color assessments.")
    if not any(item["measurement_kind"] == BASELINE_VISIBLE_COLOR and item["time"] == 0 for item in schedule_assessments):
        issues.add("missing_baseline_required_assessment", f"{label} schedule lacks a baseline_visible_color assessment at time zero.")
    if not any(item["measurement_kind"] == FINAL_VISIBLE_COLOR and item["time"] == horizon for item in schedule_assessments):
        issues.add("missing_final_required_assessment_at_horizon", f"{label} schedule lacks a final_visible_color assessment at the declared final required horizon.")
    if follow_up is not None and horizon != follow_up:
        issues.add(
            "final_horizon_follow_up_mismatch",
            f"{label} final_required_horizon must equal follow_up_duration_time_units; declared horizon {horizon} and follow-up {follow_up} must reconcile exactly.",
        )
    if any(item["time"] > horizon for item in schedule_assessments):
        issues.add("required_assessment_after_final_horizon", f"{label} one or more required assessments occur after the declared final horizon.")
    if follow_up is not None and any(item["time"] > follow_up for item in schedule_assessments):
        issues.add("required_assessment_exceeds_follow_up", f"{label} one or more required assessments exceed declared follow-up.")
    canonical_required = {(0.0, BASELINE_VISIBLE_COLOR), (horizon, FINAL_VISIBLE_COLOR)}
    for item in schedule_assessments:
        if (item["time"], item["measurement_kind"]) not in canonical_required:
            issues.add(
                "unexpected_visible_color_required_assessment",
                f"{label} schedule declares an unexpected visible-color assessment at {item['measurement_kind']} time {item['time']}; only baseline at zero and final at the exact follow-up horizon are allowed.",
            )
    selected_arms = sorted(set(entry["treated_arm_ids"] + entry["comparator_arm_ids"]))
    compartment_kinds = {item["compartment_id"]: item["compartment_kind"] for item in registries["compartments"]}
    required_specimen_context = D1_VISIBLE_COLOR_SPECIMEN_CONTEXT_BY_TISSUE[tissue_kind]
    allowed_compartment_kinds = D1_VISIBLE_COLOR_COMPARTMENT_KINDS_BY_TISSUE[tissue_kind]
    domain_observations = observation_index.ordered(domain)
    for observation in domain_observations:
        status = assessments[observation["observation_id"]]
        if status != "measured_declared":
            issues.add(
                "nonmeasured_observation",
                f"{label} observation {observation['observation_id']} is {status}; a measured assay/root cannot launder nonmeasured observations.",
            )
        if follow_up is not None and observation["time"] > follow_up:
            issues.add(
                "observation_after_declared_follow_up",
                f"{label} observation {observation['observation_id']} occurs after the declared follow-up horizon and cannot fill gaps.",
            )
        if observation["measurement_kind"] == FINAL_VISIBLE_COLOR and follow_up is not None and observation["time"] != follow_up:
            issues.add(
                "final_assessment_not_at_declared_follow_up",
                f"{label} final observation {observation['observation_id']} occurs at time {observation['time']} rather than the declared follow-up boundary {follow_up}.",
            )
        specimen_context = observation["specimen_context"]
        if specimen_context is None:
            issues.add(
                "missing_visible_color_specimen_context",
                f"{label} observation {observation['observation_id']} must declare a direct target-appropriate specimen_context for target tissue {tissue_kind}.",
            )
        elif specimen_context != required_specimen_context:
            issues.add(
                "ineligible_visible_color_specimen_context",
                f"{label} observation {observation['observation_id']} target tissue {tissue_kind} requires direct visible-color specimen_context {required_specimen_context}; declared {specimen_context} is not eligible.",
            )
        compartment_id = observation["compartment_id"]
        if compartment_id is None:
            issues.add(
                "missing_visible_color_compartment",
                f"{label} observation {observation['observation_id']} must declare a target-appropriate visible-color compartment for target tissue {tissue_kind}.",
            )
        else:
            compartment_kind = compartment_kinds.get(compartment_id)
            if compartment_kind not in allowed_compartment_kinds:
                issues.add(
                    "ineligible_visible_color_compartment",
                    f"{label} observation {observation['observation_id']} target tissue {tissue_kind} requires visible-color compartment kind in {sorted(allowed_compartment_kinds)}; declared compartment {compartment_id} kind {compartment_kind} is not eligible.",
                )
    counts = {"required_combinations": 0, "complete_combinations": 0}
    required_time_kinds = set(canonical_required)
    for item in schedule_assessments:
        required_time_kinds.add((item["time"], item["measurement_kind"]))
    for endpoint_id in sorted(required_endpoints):
        for arm_id in selected_arms:
            for unit_id in sorted(arm_units[arm_id]):
                for assessment_time, assessment_kind in sorted(required_time_kinds):
                    _require_color_assessment(
                        issues, gaps, counts, observation_index, assessments, label, endpoint_id,
                        arm_id, unit_id, assessment_kind, assessment_time, budget,
                    )
    color_claim = entry["color_claim"]
    relevant_endpoint_set = set(required_endpoints)
    relevant_assays = sorted({
        observation["assay_id"] for observation in domain_observations
        if observation["endpoint_id"] in relevant_endpoint_set
    })
    if not relevant_assays:
        issues.add("no_required_assay_linked_observations", f"{label} has no observations linked to its required endpoints and calibrated color assays.")
    if color_claim["claim_made"]:
        claim_channels = set(color_claim["primary_color_channels"])
        for assay_id in relevant_assays:
            missing = sorted(claim_channels - set(assays[assay_id]["color_channels"]))
            if missing:
                issues.add(
                    "primary_color_channel_not_declared",
                    f"{label} color claim primary channel(s) {', '.join(missing)} are not declared by calibrated assay {assay_id}; post-hoc component selection is not allowed.",
                )
    observed_outcomes = []
    for endpoint_id in sorted(required_endpoints):
        for arm_id in selected_arms:
            for unit_id in sorted(arm_units[arm_id]):
                _, baseline_direct, _ = _matching_color_assessments(
                    observation_index, assessments, endpoint_id, arm_id, unit_id, BASELINE_VISIBLE_COLOR, 0.0
                )
                _, final_direct, _ = _matching_color_assessments(
                    observation_index, assessments, endpoint_id, arm_id, unit_id, FINAL_VISIBLE_COLOR, horizon
                )
                baseline_obs, baseline_values, baseline_unit = _pick_direct_color(baseline_direct)
                final_obs, final_values, final_unit = _pick_direct_color(final_direct)
                if baseline_obs is not None and final_obs is not None:
                    if baseline_obs["site_id"] != final_obs["site_id"]:
                        issues.add(
                            "visible_color_site_mismatch",
                            f"{label} endpoint {endpoint_id}, arm {arm_id}, unit {unit_id} baseline/final observations use different sites.",
                        )
                    if baseline_obs["compartment_id"] != final_obs["compartment_id"]:
                        issues.add(
                            "visible_color_compartment_mismatch",
                            f"{label} endpoint {endpoint_id}, arm {arm_id}, unit {unit_id} baseline/final observations use different compartments.",
                        )
                    if baseline_obs["assay_id"] != final_obs["assay_id"]:
                        issues.add(
                            "visible_color_method_mismatch",
                            f"{label} endpoint {endpoint_id}, arm {arm_id}, unit {unit_id} baseline/final observations use different calibrated assays; no validated cross-walk was declared.",
                        )
                if baseline_values is not None and final_values is not None and baseline_unit != final_unit:
                    issues.add(
                        "native_unit_mismatch",
                        f"{label} endpoint {endpoint_id}, arm {arm_id}, unit {unit_id} baseline/final native units differ; no unit conversion is performed.",
                    )
                observed_change = None
                channel_changes = None
                if baseline_values is not None and final_values is not None and set(baseline_values) == set(final_values):
                    computed_changes = {}
                    for channel in sorted(baseline_values):
                        change = _exact_native_difference(final_values[channel], baseline_values[channel])
                        if change is not None:
                            computed_changes[channel] = change
                    if len(computed_changes) == len(baseline_values):
                        channel_changes = computed_changes
                        observed_change = dict(channel_changes)
                observed_outcomes.append({
                    "endpoint_id": endpoint_id,
                    "arm_id": arm_id,
                    "unit_id": unit_id,
                    "baseline_time": 0.0,
                    "final_time": horizon,
                    "baseline_observation_id": baseline_obs["observation_id"] if baseline_obs is not None else None,
                    "final_observation_id": final_obs["observation_id"] if final_obs is not None else None,
                    "baseline_values": copy.deepcopy(baseline_values),
                    "final_values": copy.deepcopy(final_values),
                    "native_unit": baseline_unit,
                    "observed_change": observed_change,
                    "color_channels": sorted(baseline_values) if baseline_values is not None else [],
                    "observed_change_is_descriptive_only": True,
                    "threshold_crossing_is_not_efficacy": True,
                })
    qc_statuses: list[str] = []
    _visible_color_qc_issues(issues, label, relevant_assays, qc_records, assays, qc_statuses)
    statuses = [assessments[item["observation_id"]] for item in domain_observations]
    statuses.extend(unit_accounting["statuses"])
    statuses.extend(qc_statuses)
    arm_records, unique_unit_count = _arm_accounting(entry, registries)
    strata, metadata_complete = _visible_color_stratification(entry, registries)
    summary = {
        "domain": domain,
        "implementation_status": "visible_color_phenotype_native_gate_implemented",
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
        "expected_direct_visible_color_role": expected_role,
        "target_tissue_kind": tissue_kind,
        "target_site_id": target_site_id,
        "endpoint_prespecified": entry["endpoint_prespecified"],
        "follow_up_duration_time_units": follow_up,
        "schedule": copy.deepcopy(schedule),
        "color_claim": copy.deepcopy(color_claim),
        "observed_outcomes": observed_outcomes,
        "global_totals_descriptive_only": True,
        "cohort_stratification": {
            "unit_metadata_complete": metadata_complete,
            "global_totals_are_descriptive_only": True,
            "gate_basis": "per_stratum_matched_measured_visible_color_baseline_final_denominators",
            "matched_fields": ["sex", "genetic_background_id", "age_cohort_class", "baseline_pigmentation_class", "site_id"],
            "fixed_scope_fields": ["species_id", "model_class", "target_tissue_kind", "target_site_id"],
            "stratum_count": len(strata),
            "strata": strata,
        },
        "required_assay_ids": relevant_assays,
        "qc_record_count": len(qc_records),
        "native_vectors_not_collapsed_to_scalar": True,
        "same_site_same_method_required": True,
        "cross_assay_values_normalized_or_compared": False,
        "model_fitting_or_simulation_performed": False,
        **gaps.payload(),
    }
    gate = _make_gate(domain, entry, label, root_kind, issues, statuses)
    return gate, summary


def _primary_domain_issues(
    issues: _Issues,
    label: str,
    entry: Mapping[str, Any],
    domain: str,
    observation_index: _ObservationIndex,
    assessments: Mapping[str, str],
) -> tuple[float | None, Mapping[str, Any], float, list[tuple[float, str]], list[Mapping[str, Any]], list[str]]:
    follow_up = entry["follow_up_duration_time_units"]
    schedule = entry["schedule"]
    schedule_assessments = schedule["required_assessments"]
    horizon = schedule["final_required_horizon"]
    if follow_up is None or follow_up <= 0:
        issues.add("missing_follow_up_duration", f"{label} requires a positive declared final follow-up duration.")
    if not schedule["prespecified"]:
        issues.add("schedule_not_prespecified", f"{label} assessment schedule is not prespecified.")
    if not schedule_assessments:
        issues.add("empty_required_schedule", f"{label} has no prespecified required baseline/final assessments.")
    if not any(item["measurement_kind"] == BASELINE_GENERIC and item["time"] == 0 for item in schedule_assessments):
        issues.add("missing_baseline_required_assessment", f"{label} schedule lacks a baseline_measurement assessment at time zero.")
    if not any(item["measurement_kind"] == FINAL_GENERIC and item["time"] == horizon for item in schedule_assessments):
        issues.add("missing_final_required_assessment_at_horizon", f"{label} schedule lacks a final_measurement assessment at the declared final required horizon.")
    if follow_up is not None and horizon != follow_up:
        issues.add(
            "final_horizon_follow_up_mismatch",
            f"{label} final_required_horizon must equal follow_up_duration_time_units; declared horizon {horizon} and follow-up {follow_up} must reconcile exactly.",
        )
    if any(item["time"] > horizon for item in schedule_assessments):
        issues.add("required_assessment_after_final_horizon", f"{label} one or more required assessments occur after the declared final horizon.")
    if follow_up is not None and any(item["time"] > follow_up for item in schedule_assessments):
        issues.add("required_assessment_exceeds_follow_up", f"{label} one or more required assessments exceed declared follow-up.")
    canonical_required = {(0.0, BASELINE_GENERIC), (horizon, FINAL_GENERIC)}
    for item in schedule_assessments:
        if (item["time"], item["measurement_kind"]) not in canonical_required:
            issues.add(
                "unexpected_primary_required_assessment",
                f"{label} schedule declares an unexpected assessment at {item['measurement_kind']} time {item['time']}; only baseline at zero and final at the exact follow-up horizon are allowed.",
            )
    required_time_kinds = set(canonical_required)
    for item in schedule_assessments:
        required_time_kinds.add((item["time"], item["measurement_kind"]))
    domain_observations = observation_index.ordered(domain)
    observation_statuses = []
    for observation in domain_observations:
        status = assessments[observation["observation_id"]]
        observation_statuses.append(status)
        if status != "measured_declared":
            issues.add(
                "nonmeasured_observation",
                f"{label} observation {observation['observation_id']} is {status}; a measured assay/root cannot launder nonmeasured observations.",
            )
        if follow_up is not None and observation["time"] > follow_up:
            issues.add(
                "observation_after_declared_follow_up",
                f"{label} observation {observation['observation_id']} occurs after the declared follow-up horizon and cannot fill gaps.",
            )
        if observation["measurement_kind"] == FINAL_GENERIC and follow_up is not None and observation["time"] != follow_up:
            issues.add(
                "final_assessment_not_at_declared_follow_up",
                f"{label} final observation {observation['observation_id']} occurs at time {observation['time']} rather than the declared follow-up boundary {follow_up}.",
            )
    return follow_up, schedule, horizon, sorted(required_time_kinds), domain_observations, observation_statuses


def _role_endpoint_map(
    required_endpoints: Sequence[str],
    endpoints: Mapping[str, Mapping[str, Any]],
    domain: str,
    required_roles: set[str],
    label: str,
    issues: _Issues,
) -> tuple[dict[str, list[str]], list[str]]:
    role_map: dict[str, list[str]] = {}
    for endpoint_id in required_endpoints:
        endpoint = endpoints[endpoint_id]
        role = endpoint["role"]
        if role not in DOMAIN_DIRECT_ROLES[domain]:
            issues.add(
                "proxy_or_incompatible_endpoint_role",
                f"{label} endpoint {endpoint_id} role {role} is not a direct {domain} endpoint; proxy or incompatible roles cannot substitute.",
            )
            continue
        role_map.setdefault(role, []).append(endpoint_id)
    for role in sorted(required_roles - set(role_map)):
        issues.add(
            "missing_required_domain_role",
            f"{label} requires at least one direct endpoint with role {role}; the role is missing or substituted.",
        )
    effective_roles = sorted(set(required_roles) | set(role_map))
    return role_map, effective_roles


def _domain_signature(observation: Mapping[str, Any], kind: str = "scalar") -> tuple[Any, ...]:
    if kind == "clone_partition":
        partition = observation.get("clone_partition")
        if partition is None:
            partition_key = None
        else:
            partition_key = (
                tuple(sorted(partition["clone_counts"].items())),
                partition["resolved_other_cells"],
                partition["unresolved_cells"],
                partition["total_sampled_cells"],
                partition["lod_bound"],
                partition["lod_unit"],
            )
        return (
            observation["assay_id"],
            observation["site_id"],
            observation["compartment_id"],
            observation["native_unit"],
            partition_key,
        )
    if kind == "surveillance":
        findings = observation.get("surveillance_findings")
        findings_key = None if findings is None else tuple(
            (lesion_id, tuple(sorted(finding.items()))) for lesion_id, finding in sorted(findings.items())
        )
        return (
            observation["assay_id"],
            observation["site_id"],
            observation["compartment_id"],
            observation["native_unit"],
            findings_key,
        )
    if kind == "color":
        return _color_signature(observation)
    return (
        observation["assay_id"],
        observation["site_id"],
        observation["compartment_id"],
        observation["native_unit"],
        observation["native_value"],
        observation.get("callable_fraction"),
        observation.get("lod"),
        observation.get("lod_unit"),
    )


def _require_domain_assessment(
    issues: _Issues,
    gaps: _Gaps,
    counts: dict[str, int],
    direct: Sequence[Mapping[str, Any]],
    nonmeasured: Sequence[str],
    conflict: bool,
    label: str,
    detail: Mapping[str, Any],
    arm_id: str,
    unit_id: str,
    kind: str,
    time: float,
    descriptor: str,
) -> list[Mapping[str, Any]]:
    if direct and not nonmeasured and not conflict:
        counts["complete_combinations"] += 1
        return direct
    if not direct:
        reason = "missing_required_assessment"
    elif nonmeasured:
        reason = "nonmeasured_required_assessment"
    else:
        reason = "conflicting_required_assessment"
    gap = {
        **detail,
        "arm_id": arm_id,
        "unit_id": unit_id,
        "measurement_kind": kind,
        "time": time,
        "reason": reason,
        "matching_observation_ids": sorted(item["observation_id"] for item in direct),
        "nonmeasured_observation_ids": list(nonmeasured),
    }
    gaps.add(gap)
    if not direct:
        issues.add(
            "missing_or_nonmeasured_required_assessment",
            f"{label} requires a direct measured {kind} assessment at time {time} for {descriptor}, arm {arm_id}, unit {unit_id}.",
        )
    elif nonmeasured:
        issues.add(
            "missing_or_nonmeasured_required_assessment",
            f"{label} required {kind} assessment at time {time} for {descriptor}, arm {arm_id}, unit {unit_id} includes nonmeasured records.",
        )
    if conflict:
        issues.add(
            "contradictory_repeated_required_assessment",
            f"{label} {descriptor}, arm {arm_id}, unit {unit_id} has contradictory repeated direct values or methods at {kind} time {time}.",
        )
    return list(direct)


def _pick_direct_scalar(direct: Sequence[Mapping[str, Any]], kind: str = "scalar") -> tuple[Mapping[str, Any] | None, float | None, str | None]:
    if not direct:
        return None, None, None
    first = sorted(direct, key=lambda item: item["observation_id"])[0]
    if len({_domain_signature(item, kind) for item in direct}) != 1:
        return first, None, None
    return first, first.get("native_value"), first["native_unit"]


def _d2_required_compartments(
    tissue_kind: str,
    registries: Mapping[str, Any],
    label: str,
    issues: _Issues,
) -> list[Mapping[str, Any]]:
    compartments = registries["compartments"]
    if tissue_kind == "skin":
        required = [item for item in compartments if item["compartment_kind"] == "epidermal_melanocyte_compartment"]
        if not required:
            issues.add(
                "missing_required_d2_compartment",
                f"{label} skin evidence requires a declared epidermal_melanocyte_compartment compartment.",
            )
    elif tissue_kind == "hair_follicle":
        required = [item for item in compartments if item["compartment_kind"] in ("hair_bulb_matrix", "hair_shaft")]
        if not required:
            issues.add(
                "missing_required_d2_compartment",
                f"{label} hair-follicle evidence requires a declared hair_bulb_matrix or hair_shaft compartment; retained old shaft cannot substitute.",
            )
    else:
        anterior = [item for item in compartments if item["compartment_kind"] == "anterior_iris_stroma"]
        posterior = [item for item in compartments if item["compartment_kind"] == "posterior_iris_pigment_epithelium"]
        if not anterior or not posterior:
            issues.add(
                "missing_required_d2_compartment",
                f"{label} iris evidence requires separately declared anterior_iris_stroma and posterior_iris_pigment_epithelium compartments; pooling them is not allowed.",
            )
        required = anterior + posterior
    return sorted(required, key=lambda item: item["compartment_id"])


def _d2_required_roles(document: Mapping[str, Any], entry: Mapping[str, Any]) -> set[str]:
    roles = set(D2_CORE_ROLES)
    if document["target_tissue"]["tissue_kind"] == "iris_eye" or entry["old_new_claim_made"]:
        roles.add(D2_OLD_NEW_ROLE)
    metadata = document["intervention_metadata"]
    if metadata["cell_delivery"] or metadata["pluripotent_or_reprogramming_derived"]:
        roles.add(D2_LINEAGE_ROLE)
    return roles


def _d2_native_bounds_issues(
    issues: _Issues,
    label: str,
    observation_id: str,
    role: str,
    value: Any,
    native_unit: str,
    *,
    prefix: str = "d2",
) -> None:
    unit_lower = native_unit.strip().lower()
    if role in D2_FRACTION_ROLES:
        if value is None or not 0 <= value <= 1:
            issues.add(
                f"{prefix}_fraction_out_of_range",
                f"{label} observation {observation_id} role {role} value {value} is not a fraction between 0 and 1.",
            )
        if unit_lower not in ("fraction", "proportion"):
            issues.add(
                f"{prefix}_fraction_unit_unsupported",
                f"{label} observation {observation_id} role {role} must use a fraction/proportion native unit; declared {native_unit}.",
            )
    else:
        if value is None or value < 0:
            issues.add(
                f"{prefix}_value_negative_or_missing",
                f"{label} observation {observation_id} role {role} requires a nonnegative finite value.",
            )
        if "index" in unit_lower or "color" in unit_lower:
            issues.add(
                f"{prefix}_unit_proxy_not_allowed",
                f"{label} observation {observation_id} uses proxy-like unit {native_unit}; melanin index or color cannot substitute for direct melanocyte/melanin chemistry.",
            )
        if role in (D2_EUMELANIN_ROLE, D2_PHEOMELANIN_ROLE) and "/" not in unit_lower and "per" not in unit_lower:
            issues.add(
                f"{prefix}_content_unit_not_mass_per_area_or_cell",
                f"{label} observation {observation_id} role {role} requires a mass/area or mass/cell native unit; declared {native_unit}.",
            )
        if role == D2_DENSITY_ROLE and not (
            "/" in unit_lower or "per" in unit_lower or unit_lower in ("fraction", "proportion", "percent", "%")
        ):
            issues.add(
                f"{prefix}_density_unit_unsupported",
                f"{label} observation {observation_id} role {role} requires a per-area, per-cell, or fraction native unit; declared {native_unit}.",
            )
        if role == D2_DENSITY_ROLE:
            if unit_lower in ("fraction", "proportion") and (value is None or not 0 <= value <= 1):
                issues.add(
                    f"{prefix}_density_fraction_out_of_range",
                    f"{label} observation {observation_id} role {role} with native unit {native_unit} requires 0 <= value <= 1; declared {value}.",
                )
            elif unit_lower in ("percent", "%") and (value is None or not 0 <= value <= 100):
                issues.add(
                    f"{prefix}_density_percent_out_of_range",
                    f"{label} observation {observation_id} role {role} with native unit {native_unit} requires 0 <= value <= 100; declared {value}.",
                )


def _d3_native_bounds_issues(
    issues: _Issues,
    label: str,
    observation_id: str,
    role: str,
    value: Any,
    *,
    prefix: str = "d3",
) -> None:
    if role in D3_FRACTION_ROLES and (value is None or not 0 <= value <= 1):
        issues.add(
            f"{prefix}_fraction_out_of_range",
            f"{label} observation {observation_id} role {role} value {value} is not a fraction between 0 and 1.",
        )


def _melanocyte_gate(
    root_kind: str,
    document: Mapping[str, Any],
    registries: Mapping[str, Any],
    observations: Sequence[Mapping[str, Any]],
    assessments: Mapping[str, str],
    qc_records: Sequence[Mapping[str, Any]],
    unit_accounting: Mapping[str, Any],
    observation_index: _ObservationIndex,
    budget: _RequiredCombinationBudget,
) -> tuple[dict[str, Any], dict[str, Any]]:
    domain = MELANOCYTE_DOMAIN
    label = domain
    entry = document["evidence_ledger"]["melanocyte_and_melanin_state"]
    tissue_kind = document["target_tissue"]["tissue_kind"]
    issues = _Issues()
    gaps = _Gaps()
    _add_base_issues(issues, entry, label, root_kind)
    arms, arm_units = _arm_maps(registries)
    endpoints = {item["endpoint_id"]: item for item in registries["endpoints"]}
    assays = {item["assay_id"]: item for item in registries["assays"]}
    _design_issues(issues, entry, arm_units, label)
    _negative_comparator_issues(issues, entry, registries, label)
    issues.extend(unit_accounting["issues"])
    required_roles = _d2_required_roles(document, entry)
    required_endpoints = list(entry["required_endpoint_ids"])
    role_map, effective_roles = _role_endpoint_map(required_endpoints, endpoints, domain, required_roles, label, issues)
    if not required_endpoints:
        issues.add("missing_required_endpoints", f"{label} has no required native melanocyte/melanin endpoint identities.")
    if not entry["endpoint_prespecified"]:
        issues.add("endpoint_not_prespecified", f"{label} endpoint identity is not prespecified.")
    required_compartments = _d2_required_compartments(tissue_kind, registries, label, issues)
    required_compartment_ids = {item["compartment_id"] for item in required_compartments}
    compartment_kinds = {item["compartment_id"]: item["compartment_kind"] for item in registries["compartments"]}
    for endpoint_id in required_endpoints:
        endpoint = endpoints[endpoint_id]
        compartment_id = endpoint["compartment_id"]
        if endpoint["role"] in DOMAIN_DIRECT_ROLES[domain] and compartment_id is not None and compartment_id not in required_compartment_ids:
            issues.add(
                "d2_endpoint_compartment_ineligible",
                f"{label} endpoint {endpoint_id} declares compartment {compartment_id}, which is not an eligible D2 compartment for target tissue {tissue_kind}.",
            )
    follow_up, schedule, horizon, required_time_kinds, domain_observations, observation_statuses = _primary_domain_issues(
        issues, label, entry, domain, observation_index, assessments
    )
    selected_arms = sorted(set(entry["treated_arm_ids"] + entry["comparator_arm_ids"]))
    counts = {"required_combinations": 0, "complete_combinations": 0}
    for role in effective_roles:
        role_endpoints = role_map.get(role)
        if not role_endpoints:
            continue
        for compartment in required_compartments:
            compartment_id = compartment["compartment_id"]
            for arm_id in selected_arms:
                for unit_id in sorted(arm_units[arm_id]):
                    for assessment_time, assessment_kind in required_time_kinds:
                        _charge_required_combination(budget, counts, domain, label)
                        matching = observation_index.match(
                            domain, role_endpoints, arm_id, unit_id, assessment_kind, assessment_time,
                            compartment_id=compartment_id,
                        )
                        direct = [item for item in matching if assessments[item["observation_id"]] == "measured_declared"]
                        nonmeasured = sorted(
                            item["observation_id"] for item in matching
                            if assessments[item["observation_id"]] != "measured_declared"
                        )
                        conflict = len({_domain_signature(item) for item in direct}) > 1
                        _require_domain_assessment(
                            issues, gaps, counts, direct, nonmeasured, conflict, label,
                            {"domain": domain, "role": role, "compartment_id": compartment_id},
                            arm_id, unit_id, assessment_kind, assessment_time,
                            f"{label} role {role} in compartment {compartment_id}",
                        )
    for observation in domain_observations:
        if assessments[observation["observation_id"]] != "measured_declared":
            continue
        role = endpoints[observation["endpoint_id"]]["role"]
        if role not in DOMAIN_DIRECT_ROLES[domain]:
            continue
        compartment_id = observation["compartment_id"]
        if compartment_id is None:
            issues.add(
                "d2_missing_compartment",
                f"{label} direct observation {observation['observation_id']} lacks a declared compartment; D2 measurements must be compartment-specific.",
            )
        elif compartment_id not in required_compartment_ids:
            issues.add(
                "d2_observation_compartment_ineligible",
                f"{label} direct observation {observation['observation_id']} uses compartment {compartment_id}, which is not eligible for target tissue {tissue_kind}.",
            )
        specimen_context = observation["specimen_context"]
        if specimen_context is None:
            issues.add(
                "missing_specimen_context",
                f"{label} direct observation {observation['observation_id']} must declare a direct specimen_context.",
            )
        elif specimen_context not in DIRECT_SPECIMEN_CONTEXTS:
            issues.add(
                "non_direct_specimen_context",
                f"{label} direct observation {observation['observation_id']} uses specimen_context {specimen_context}; cultured, organoid, ex-vivo, or retained-old-hair context cannot satisfy direct D2 evidence.",
            )
        _tissue_context_issues(issues, label, observation, tissue_kind, role=role)
        if tissue_kind == "hair_follicle":
            if specimen_context == "retained_old_hair":
                issues.add(
                    "retained_old_hair_not_allowed",
                    f"{label} direct hair observation {observation['observation_id']} uses retained_old_hair; D2 requires hair bulb/matrix or newly grown hair shaft.",
                )
            if compartment_kinds.get(compartment_id) == "hair_shaft" and specimen_context != "newly_grown_hair":
                issues.add(
                    "hair_shaft_not_newly_grown",
                    f"{label} direct hair-shaft observation {observation['observation_id']} must declare specimen_context newly_grown_hair.",
                )
        value = observation["native_value"]
        native_unit = observation["native_unit"]
        _d2_native_bounds_issues(
            issues, label, observation["observation_id"], role, value, native_unit
        )
    observed_outcomes = []
    for role in effective_roles:
        role_endpoints = role_map.get(role)
        if not role_endpoints:
            continue
        for compartment in required_compartments:
            compartment_id = compartment["compartment_id"]
            for arm_id in selected_arms:
                for unit_id in sorted(arm_units[arm_id]):
                    baseline_matching = observation_index.match(
                        domain, role_endpoints, arm_id, unit_id, BASELINE_GENERIC, 0.0,
                        compartment_id=compartment_id,
                    )
                    final_matching = observation_index.match(
                        domain, role_endpoints, arm_id, unit_id, FINAL_GENERIC, horizon,
                        compartment_id=compartment_id,
                    )
                    baseline_direct = [item for item in baseline_matching if assessments[item["observation_id"]] == "measured_declared"]
                    final_direct = [item for item in final_matching if assessments[item["observation_id"]] == "measured_declared"]
                    baseline_obs, baseline_value, baseline_unit = _pick_direct_scalar(baseline_direct)
                    final_obs, final_value, final_unit = _pick_direct_scalar(final_direct)
                    if baseline_obs is not None and final_obs is not None:
                        if baseline_obs["site_id"] != final_obs["site_id"]:
                            issues.add("d2_site_mismatch", f"{label} role {role}, arm {arm_id}, unit {unit_id} baseline/final observations use different sites.")
                        if baseline_obs["compartment_id"] != final_obs["compartment_id"]:
                            issues.add("d2_compartment_mismatch", f"{label} role {role}, arm {arm_id}, unit {unit_id} baseline/final observations use different compartments.")
                        if baseline_obs["assay_id"] != final_obs["assay_id"]:
                            issues.add("d2_method_mismatch", f"{label} role {role}, arm {arm_id}, unit {unit_id} baseline/final observations use different assays; same assay/method is required.")
                    if baseline_value is not None and final_value is not None and baseline_unit != final_unit:
                        issues.add("native_unit_mismatch", f"{label} role {role}, arm {arm_id}, unit {unit_id} baseline/final native units differ; no unit conversion is performed.")
                    observed_change = _exact_native_difference(final_value, baseline_value)
                    observed_outcomes.append({
                        "role": role,
                        "compartment_id": compartment_id,
                        "arm_id": arm_id,
                        "unit_id": unit_id,
                        "baseline_time": 0.0,
                        "final_time": horizon,
                        "baseline_observation_id": baseline_obs["observation_id"] if baseline_obs is not None else None,
                        "final_observation_id": final_obs["observation_id"] if final_obs is not None else None,
                        "baseline_value": baseline_value,
                        "final_value": final_value,
                        "native_unit": baseline_unit,
                        "observed_change": observed_change,
                        "observed_change_is_descriptive_only": True,
                    })
    relevant_endpoint_set = set(required_endpoints)
    relevant_assays = sorted({
        observation["assay_id"] for observation in domain_observations
        if observation["endpoint_id"] in relevant_endpoint_set
    })
    if not relevant_assays:
        issues.add("no_required_assay_linked_observations", f"{label} has no observations linked to its required endpoints and assays.")
    qc_statuses: list[str] = []
    _domain_component_qc_issues(
        issues, label, domain, "d2", relevant_assays, qc_records, assays, qc_statuses, D2_QC_COMPONENTS
    )
    statuses = list(observation_statuses)
    statuses.extend(unit_accounting["statuses"])
    statuses.extend(qc_statuses)
    arm_records, unique_unit_count = _arm_accounting(entry, registries)
    strata, metadata_complete = _visible_color_stratification(entry, registries)
    metadata = document["intervention_metadata"]
    lineage_required = metadata["cell_delivery"] or metadata["pluripotent_or_reprogramming_derived"]
    summary = {
        "domain": domain,
        "implementation_status": "melanocyte_melanin_state_native_gate_implemented",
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
        "required_role_ids": sorted(required_roles),
        "effective_role_ids": effective_roles,
        "endpoint_roles": {endpoint_id: endpoints[endpoint_id]["role"] for endpoint_id in sorted(required_endpoints)},
        "endpoint_prespecified": entry["endpoint_prespecified"],
        "old_new_claim_made": entry["old_new_claim_made"],
        "old_new_fraction_required": tissue_kind == "iris_eye" or entry["old_new_claim_made"],
        "lineage_identity_retention_required": lineage_required,
        "target_tissue_kind": tissue_kind,
        "required_compartments": [copy.deepcopy(item) for item in required_compartments],
        "required_compartment_ids": sorted(required_compartment_ids),
        "follow_up_duration_time_units": follow_up,
        "schedule": copy.deepcopy(schedule),
        "observed_outcomes": observed_outcomes,
        "global_totals_descriptive_only": True,
        "cohort_stratification": {
            "unit_metadata_complete": metadata_complete,
            "global_totals_are_descriptive_only": True,
            "gate_basis": "per_stratum_matched_measured_melanocyte_melanin_denominators",
            "matched_fields": ["sex", "genetic_background_id", "age_cohort_class", "baseline_pigmentation_class", "site_id"],
            "fixed_scope_fields": ["species_id", "model_class", "target_tissue_kind", "target_site_id"],
            "stratum_count": len(strata),
            "strata": strata,
        },
        "required_assay_ids": relevant_assays,
        "required_qc_components": list(D2_QC_COMPONENTS),
        "qc_record_count": len(qc_records),
        "separate_eumelanin_pheomelanin_required": True,
        "old_new_total_melanin_substitution_allowed": False,
        "native_values_preserved_without_normalization": True,
        "model_fitting_or_simulation_performed": False,
        **gaps.payload(),
    }
    gate = _make_gate(domain, entry, label, root_kind, issues, statuses)
    return gate, summary


def _d3_required_compartments(
    tissue_kind: str,
    registries: Mapping[str, Any],
    label: str,
    issues: _Issues,
) -> list[Mapping[str, Any]]:
    compartments = registries["compartments"]
    if tissue_kind == "skin":
        required = [
            item for item in compartments
            if item["compartment_kind"] in ("epidermal_melanocyte_compartment", "epidermal_basal_layer")
        ]
        if not required:
            issues.add(
                "missing_required_d3_compartment",
                f"{label} skin evidence requires a declared epidermal basal or epidermal melanocyte compartment.",
            )
    elif tissue_kind == "hair_follicle":
        has_bulb = any(item["compartment_kind"] == "hair_bulb_matrix" for item in compartments)
        if not has_bulb:
            issues.add(
                "missing_required_d3_compartment",
                f"{label} hair-follicle evidence requires a declared hair_bulb_matrix compartment.",
            )
        required = [
            item for item in compartments
            if item["compartment_kind"] in ("hair_bulb_matrix", "hair_shaft", "hair_bulge")
        ]
    else:
        anterior = [item for item in compartments if item["compartment_kind"] == "anterior_iris_stroma"]
        posterior = [item for item in compartments if item["compartment_kind"] == "posterior_iris_pigment_epithelium"]
        if not anterior or not posterior:
            issues.add(
                "missing_required_d3_compartment",
                f"{label} iris evidence requires separately declared anterior_iris_stroma and posterior_iris_pigment_epithelium compartments.",
            )
        required = anterior + posterior
    return sorted(required, key=lambda item: item["compartment_id"])


def _d3_required_roles(entry: Mapping[str, Any]) -> set[str]:
    roles = set(D3_CORE_ROLES)
    if entry["clonal_applicability"]:
        roles.add(D3_CLONE_PARTITION_ROLE)
    return roles


def _clonal_spatial_gate(
    root_kind: str,
    document: Mapping[str, Any],
    registries: Mapping[str, Any],
    observations: Sequence[Mapping[str, Any]],
    assessments: Mapping[str, str],
    qc_records: Sequence[Mapping[str, Any]],
    unit_accounting: Mapping[str, Any],
    observation_index: _ObservationIndex,
    budget: _RequiredCombinationBudget,
) -> tuple[dict[str, Any], dict[str, Any]]:
    domain = CLONAL_DOMAIN
    label = domain
    entry = document["evidence_ledger"]["clonal_spatial_distribution"]
    tissue_kind = document["target_tissue"]["tissue_kind"]
    issues = _Issues()
    gaps = _Gaps()
    _add_base_issues(issues, entry, label, root_kind)
    arms, arm_units = _arm_maps(registries)
    endpoints = {item["endpoint_id"]: item for item in registries["endpoints"]}
    assays = {item["assay_id"]: item for item in registries["assays"]}
    _design_issues(issues, entry, arm_units, label)
    _negative_comparator_issues(issues, entry, registries, label)
    issues.extend(unit_accounting["issues"])
    required_roles = _d3_required_roles(entry)
    required_endpoints = list(entry["required_endpoint_ids"])
    role_map, effective_roles = _role_endpoint_map(required_endpoints, endpoints, domain, required_roles, label, issues)
    if not required_endpoints:
        issues.add("missing_required_endpoints", f"{label} has no required native clonal/spatial endpoint identities.")
    if not entry["endpoint_prespecified"]:
        issues.add("endpoint_not_prespecified", f"{label} endpoint identity is not prespecified.")
    required_compartments = _d3_required_compartments(tissue_kind, registries, label, issues)
    required_compartment_ids = {item["compartment_id"] for item in required_compartments}
    compartment_kinds = {item["compartment_id"]: item["compartment_kind"] for item in registries["compartments"]}
    clonal_evidence = _clonal_evidence_present(registries, observations)
    declared_clones = sorted(registries["clone_ids"])
    if entry["clonal_applicability"] and not declared_clones:
        issues.add("missing_declared_clones", f"{label} declares clonal_applicability true but no directly labeled clones are declared.")
    follow_up, schedule, horizon, required_time_kinds, domain_observations, observation_statuses = _primary_domain_issues(
        issues, label, entry, domain, observation_index, assessments
    )
    selected_arms = sorted(set(entry["treated_arm_ids"] + entry["comparator_arm_ids"]))
    counts = {"required_combinations": 0, "complete_combinations": 0}
    for role in effective_roles:
        role_endpoints = role_map.get(role)
        if not role_endpoints:
            continue
        for compartment in required_compartments:
            compartment_id = compartment["compartment_id"]
            for arm_id in selected_arms:
                for unit_id in sorted(arm_units[arm_id]):
                    for assessment_time, assessment_kind in required_time_kinds:
                        _charge_required_combination(budget, counts, domain, label)
                        matching = observation_index.match(
                            domain, role_endpoints, arm_id, unit_id, assessment_kind, assessment_time,
                            compartment_id=compartment_id,
                        )
                        direct = [item for item in matching if assessments[item["observation_id"]] == "measured_declared"]
                        nonmeasured = sorted(
                            item["observation_id"] for item in matching
                            if assessments[item["observation_id"]] != "measured_declared"
                        )
                        if role == D3_SPATIAL_COVERAGE_ROLE:
                            conflict = False
                        elif role == D3_CLONE_PARTITION_ROLE:
                            conflict = len({_domain_signature(item, "clone_partition") for item in direct}) > 1
                        else:
                            conflict = len({_domain_signature(item) for item in direct}) > 1
                        _require_domain_assessment(
                            issues, gaps, counts, direct, nonmeasured, conflict, label,
                            {"domain": domain, "role": role, "compartment_id": compartment_id},
                            arm_id, unit_id, assessment_kind, assessment_time,
                            f"{label} role {role} in compartment {compartment_id}",
                        )
                        if role == D3_SPATIAL_COVERAGE_ROLE and direct and not nonmeasured:
                            region_ids = sorted({
                                item["region_id"] for item in direct if item["region_id"] is not None
                            })
                            if len(region_ids) < 2:
                                issues.add(
                                    "single_region_spatial_coverage",
                                    f"{label} role {role}, compartment {compartment_id}, arm {arm_id}, unit {unit_id} at {assessment_kind} time {assessment_time} declares {len(region_ids)} region(s); at least two regions are required and one-region coverage cannot stand for spatial distribution.",
                                )
    clone_partition_summary = []
    spatial_region_observations = []
    for observation in domain_observations:
        if assessments[observation["observation_id"]] != "measured_declared":
            continue
        role = endpoints[observation["endpoint_id"]]["role"]
        if role not in DOMAIN_DIRECT_ROLES[domain]:
            continue
        compartment_id = observation["compartment_id"]
        if compartment_id is None:
            issues.add(
                "d3_missing_compartment",
                f"{label} direct observation {observation['observation_id']} lacks a declared compartment; D3 measurements must be compartment-specific.",
            )
        elif compartment_id not in required_compartment_ids:
            issues.add(
                "d3_observation_compartment_ineligible",
                f"{label} direct observation {observation['observation_id']} uses compartment {compartment_id}, which is not required for target tissue {tissue_kind}.",
            )
        specimen_context = observation["specimen_context"]
        if specimen_context is None:
            issues.add(
                "missing_specimen_context",
                f"{label} direct observation {observation['observation_id']} must declare a direct specimen_context.",
            )
        elif specimen_context not in DIRECT_SPECIMEN_CONTEXTS:
            issues.add(
                "non_direct_specimen_context",
                f"{label} direct observation {observation['observation_id']} uses specimen_context {specimen_context}; cultured, organoid, ex-vivo, or retained-old-hair context cannot satisfy direct D3 evidence.",
            )
        _tissue_context_issues(issues, label, observation, tissue_kind, role=role)
        if tissue_kind == "hair_follicle":
            if specimen_context == "retained_old_hair":
                issues.add(
                    "retained_old_hair_not_allowed",
                    f"{label} direct hair observation {observation['observation_id']} uses retained_old_hair.",
                )
            if compartment_kinds.get(compartment_id) == "hair_shaft" and specimen_context != "newly_grown_hair":
                issues.add(
                    "hair_shaft_not_newly_grown",
                    f"{label} direct hair-shaft observation {observation['observation_id']} must declare specimen_context newly_grown_hair.",
                )
        _d3_native_bounds_issues(
            issues, label, observation["observation_id"], role, observation.get("native_value")
        )
        if role == D3_SPATIAL_COVERAGE_ROLE:
            if observation["region_id"] is None:
                issues.add(
                    "missing_spatial_region_declaration",
                    f"{label} direct spatial coverage observation {observation['observation_id']} must declare region_id; undeclared region coverage fails closed.",
                )
            spatial_region_observations.append({
                "observation_id": observation["observation_id"],
                "endpoint_id": observation["endpoint_id"],
                "arm_id": observation["arm_id"],
                "unit_id": observation["unit_id"],
                "compartment_id": compartment_id,
                "region_id": observation["region_id"],
                "phase": observation["phase"],
                "time": observation["time"],
                "native_value": observation["native_value"],
                "native_unit": observation["native_unit"],
                "region_mean_uniformity_claim": False,
            })
        if role == D3_CLONE_PARTITION_ROLE:
            partition = observation.get("clone_partition")
            if partition is None:
                issues.add(
                    "missing_clone_partition",
                    f"{label} direct clone partition observation {observation['observation_id']} lacks clone_partition counts.",
                )
                continue
            clone_counts = partition["clone_counts"]
            expected_clone_ids = set(declared_clones)
            if set(clone_counts) != expected_clone_ids:
                issues.add(
                    "clone_partition_clone_set_mismatch",
                    f"{label} clone partition observation {observation['observation_id']} must declare exactly every declared clone ({', '.join(declared_clones) or 'none'}); declared counts use {', '.join(sorted(clone_counts)) or 'none'}.",
                )
            resolved_other = partition["resolved_other_cells"]
            unresolved = partition["unresolved_cells"]
            total = partition["total_sampled_cells"]
            count_sum = sum(clone_counts.values())
            if total <= 0:
                issues.add(
                    "clone_partition_nonpositive_total",
                    f"{label} clone partition observation {observation['observation_id']} total_sampled_cells must be a positive integer; zero counts require positive direct sampling.",
                )
            if count_sum + resolved_other + unresolved != total:
                issues.add(
                    "clone_partition_arithmetic_mismatch",
                    f"{label} clone partition observation {observation['observation_id']} has sum(clone counts) {count_sum} + resolved_other_cells {resolved_other} + unresolved_cells {unresolved} != total_sampled_cells {total}.",
                )
            if partition["lod_bound"] is None or partition["lod_bound"] <= 0:
                issues.add(
                    "invalid_clone_lod_bound",
                    f"{label} clone partition observation {observation['observation_id']} requires a positive sample-level lod_bound; LOD bounds are retained as bounds only.",
                )
            clone_partition_summary.append({
                "observation_id": observation["observation_id"],
                "endpoint_id": observation["endpoint_id"],
                "arm_id": observation["arm_id"],
                "unit_id": observation["unit_id"],
                "compartment_id": compartment_id,
                "phase": observation["phase"],
                "time": observation["time"],
                "clone_counts": copy.deepcopy(clone_counts),
                "resolved_other_cells": resolved_other,
                "unresolved_cells": unresolved,
                "total_sampled_cells": total,
                "lod_bound": partition["lod_bound"],
                "lod_unit": partition["lod_unit"],
                "lod_bound_only": True,
                "lod_used_as_prevalence_absence_or_spatial_extent": False,
            })
    relevant_endpoint_set = set(required_endpoints)
    relevant_assays = sorted({
        observation["assay_id"] for observation in domain_observations
        if observation["endpoint_id"] in relevant_endpoint_set
    })
    if not relevant_assays:
        issues.add("no_required_assay_linked_observations", f"{label} has no observations linked to its required endpoints and assays.")
    qc_components = list(D3_QC_COMPONENTS)
    if entry["clonal_applicability"] or clonal_evidence:
        qc_components.extend(D3_CLONAL_QC_COMPONENTS)
    qc_components = sorted(qc_components)
    qc_statuses: list[str] = []
    _domain_component_qc_issues(
        issues, label, domain, "d3", relevant_assays, qc_records, assays, qc_statuses, qc_components
    )
    clone_statuses = _clone_provenance_statuses_for_clonal_gate(
        issues, registries, entry["clonal_applicability"], clonal_evidence, label
    )
    statuses = list(observation_statuses)
    statuses.extend(unit_accounting["statuses"])
    statuses.extend(qc_statuses)
    statuses.extend(clone_statuses)
    arm_records, unique_unit_count = _arm_accounting(entry, registries)
    strata, metadata_complete = _visible_color_stratification(entry, registries)
    summary = {
        "domain": domain,
        "implementation_status": "clonal_spatial_distribution_native_gate_implemented",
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
        "required_role_ids": sorted(required_roles),
        "effective_role_ids": effective_roles,
        "endpoint_roles": {endpoint_id: endpoints[endpoint_id]["role"] for endpoint_id in sorted(required_endpoints)},
        "endpoint_prespecified": entry["endpoint_prespecified"],
        "clonal_applicability": entry["clonal_applicability"],
        "clonal_applicability_rationale": entry["clonal_applicability_rationale"],
        "declared_clone_ids": declared_clones,
        "clone_registry_provenance": _clone_registry_provenance(registries["clones"]),
        "target_tissue_kind": tissue_kind,
        "required_compartments": [copy.deepcopy(item) for item in required_compartments],
        "required_compartment_ids": sorted(required_compartment_ids),
        "follow_up_duration_time_units": follow_up,
        "schedule": copy.deepcopy(schedule),
        "clone_partition_observations": clone_partition_summary,
        "spatial_region_observations": spatial_region_observations,
        "region_means_or_uniformity_claims_computed": False,
        "global_totals_descriptive_only": True,
        "cohort_stratification": {
            "unit_metadata_complete": metadata_complete,
            "global_totals_are_descriptive_only": True,
            "gate_basis": "per_stratum_matched_measured_compartment_spatial_denominators",
            "matched_fields": ["sex", "genetic_background_id", "age_cohort_class", "baseline_pigmentation_class", "site_id"],
            "fixed_scope_fields": ["species_id", "model_class", "target_tissue_kind", "target_site_id"],
            "stratum_count": len(strata),
            "strata": strata,
        },
        "required_assay_ids": relevant_assays,
        "required_qc_components": qc_components,
        "qc_record_count": len(qc_records),
        "simulator_output_used": False,
        "model_fitting_or_simulation_performed": False,
        **gaps.payload(),
    }
    gate = _make_gate(domain, entry, label, root_kind, issues, statuses)
    return gate, summary


def _d4_required_roles(document: Mapping[str, Any], entry: Mapping[str, Any]) -> tuple[set[str], list[str]]:
    metadata = document["intervention_metadata"]
    roles = set(D4_CORE_ROLES)
    triggered: set[str] = set()
    sequence_modality = metadata["dna_editing"] or (
        metadata["epigenetic_or_transcriptional_editing"] and metadata["sequence_modifying_editor_used"]
    )
    if sequence_modality:
        triggered.update({D4_ON_TARGET_ROLE, D4_OFF_TARGET_ROLE, D4_TP53_ROLE})
    if metadata["integrating_vector"]:
        triggered.add(D4_INTEGRATION_ROLE)
    if metadata["cell_delivery"]:
        triggered.add(D4_TP53_ROLE)
    if metadata["epigenetic_or_transcriptional_editing"]:
        triggered.update({D4_LOCUS_OFF_TARGET_ROLE, D4_REPEAT_OFF_TARGET_ROLE})
    uv_required = metadata["uv_exposure"] or entry["uv_exposure_details"]["applicable"]
    if uv_required:
        triggered.add(D4_UV_ROLE)
    roles.update(triggered)
    all_roles = sorted(roles)
    core_roles = sorted(D4_CORE_ROLES)
    return set(all_roles), sorted(set(all_roles) - set(core_roles))


def _genomic_gate(
    root_kind: str,
    document: Mapping[str, Any],
    registries: Mapping[str, Any],
    observations: Sequence[Mapping[str, Any]],
    assessments: Mapping[str, str],
    qc_records: Sequence[Mapping[str, Any]],
    unit_accounting: Mapping[str, Any],
    observation_index: _ObservationIndex,
    budget: _RequiredCombinationBudget,
) -> tuple[dict[str, Any], dict[str, Any]]:
    domain = GENOMIC_DOMAIN
    label = domain
    entry = document["evidence_ledger"]["genomic_chromatin_safety"]
    tissue_kind = document["target_tissue"]["tissue_kind"]
    issues = _Issues()
    gaps = _Gaps()
    _add_base_issues(issues, entry, label, root_kind)
    arms, arm_units = _arm_maps(registries)
    units_by_id = {item["unit_id"]: item for item in registries["independent_units"]}
    endpoints = {item["endpoint_id"]: item for item in registries["endpoints"]}
    assays = {item["assay_id"]: item for item in registries["assays"]}
    _design_issues(issues, entry, arm_units, label)
    _negative_comparator_issues(issues, entry, registries, label)
    issues.extend(unit_accounting["issues"])
    required_roles, triggered_roles = _d4_required_roles(document, entry)
    required_endpoints = list(entry["required_endpoint_ids"])
    role_map, effective_roles = _role_endpoint_map(required_endpoints, endpoints, domain, required_roles, label, issues)
    if not required_endpoints:
        issues.add("missing_required_endpoints", f"{label} has no required native genomic/chromatin endpoint identities.")
    if not entry["endpoint_prespecified"]:
        issues.add("endpoint_not_prespecified", f"{label} endpoint identity is not prespecified.")
    metadata = document["intervention_metadata"]
    uv_details = entry["uv_exposure_details"]
    uv_required = metadata["uv_exposure"] or uv_details["applicable"]
    if metadata["uv_exposure"] != uv_details["applicable"]:
        issues.add(
            "uv_exposure_flag_mismatch",
            f"{label} intervention_metadata.uv_exposure={metadata['uv_exposure']} does not match uv_exposure_details.applicable={uv_details['applicable']}.",
        )
    if uv_required:
        if not uv_details["applicable"]:
            issues.add("uv_exposure_details_not_applicable", f"{label} UV exposure applies but uv_exposure_details.applicable is false.")
        if not uv_details["wavelength_resolved"]:
            issues.add("uv_not_wavelength_resolved", f"{label} UV exposure requires wavelength-resolved dose/schedule/area/duration; a scalar UV dose cannot substitute.")
        if not uv_details["wavelengths_nm"]:
            issues.add("uv_wavelengths_missing", f"{label} UV exposure requires at least one declared wavelength_nm.")
        if uv_details["dose_schedule"] is None:
            issues.add("uv_dose_schedule_missing", f"{label} UV exposure requires a declared dose_schedule.")
        if uv_details["exposed_area"] is None:
            issues.add("uv_exposed_area_missing", f"{label} UV exposure requires a declared exposed_area.")
        if uv_details["duration_time_units"] is None or uv_details["duration_time_units"] <= 0:
            issues.add("uv_duration_missing", f"{label} UV exposure requires a positive declared duration_time_units.")
        if not metadata["uv_exposure"]:
            issues.add("uv_details_without_uv_flag", f"{label} uv_exposure_details.applicable is true but intervention_metadata.uv_exposure is false.")
    follow_up, schedule, horizon, required_time_kinds, domain_observations, observation_statuses = _primary_domain_issues(
        issues, label, entry, domain, observation_index, assessments
    )
    selected_arms = sorted(set(entry["treated_arm_ids"] + entry["comparator_arm_ids"]))
    counts = {"required_combinations": 0, "complete_combinations": 0}
    required_batch_groups: dict[tuple[Any, ...], dict[str, dict[tuple[Any, ...], set[str]]]] = {}
    required_compartment_groups: dict[tuple[Any, ...], dict[str, set[str]]] = {}
    for role in effective_roles:
        role_endpoints = role_map.get(role)
        if not role_endpoints:
            continue
        for arm_id in selected_arms:
            for unit_id in sorted(arm_units[arm_id]):
                for assessment_time, assessment_kind in required_time_kinds:
                    _charge_required_combination(budget, counts, domain, label)
                    matching = observation_index.match(
                        domain, role_endpoints, arm_id, unit_id, assessment_kind, assessment_time
                    )
                    direct = [item for item in matching if assessments[item["observation_id"]] == "measured_declared"]
                    nonmeasured = sorted(
                        item["observation_id"] for item in matching
                        if assessments[item["observation_id"]] != "measured_declared"
                    )
                    conflict = len({_domain_signature(item) for item in direct}) > 1
                    _require_domain_assessment(
                        issues, gaps, counts, direct, nonmeasured, conflict, label,
                        {"domain": domain, "role": role},
                        arm_id, unit_id, assessment_kind, assessment_time,
                        f"{label} role {role}",
                    )
                    for observation in direct:
                        stratum_key = _stratum_key(units_by_id[unit_id])
                        if observation["compartment_id"] is not None:
                            compartment_group_key = (
                                role,
                                assessment_kind,
                                assessment_time,
                                stratum_key,
                            )
                            required_compartment_groups.setdefault(compartment_group_key, {}).setdefault(
                                arm_id, set()
                            ).add(observation["compartment_id"])
                        if observation["batch_id"] is None:
                            continue
                        group_key = (
                            role,
                            assessment_kind,
                            assessment_time,
                            observation["compartment_id"],
                            stratum_key,
                        )
                        cell_key = (
                            observation["endpoint_id"],
                            observation["arm_id"],
                            observation["unit_id"],
                            observation["measurement_kind"],
                            observation["time"],
                            observation["compartment_id"],
                        )
                        cell_batches = (
                            required_batch_groups.setdefault(group_key, {})
                            .setdefault(arm_id, {})
                            .setdefault(cell_key, set())
                        )
                        cell_batches.add(observation["batch_id"])
    observed_outcomes = []
    off_target_bounds = []
    direct_domain_observations = [
        item for item in domain_observations if assessments[item["observation_id"]] == "measured_declared"
    ]
    for observation in direct_domain_observations:
        role = endpoints[observation["endpoint_id"]]["role"]
        if role not in DOMAIN_DIRECT_ROLES[domain]:
            continue
        if observation["compartment_id"] is None:
            issues.add(
                "missing_genomic_compartment",
                f"{label} direct observation {observation['observation_id']} must declare a target-tissue compartment.",
            )
        specimen_context = observation["specimen_context"]
        if specimen_context is None:
            issues.add(
                "missing_specimen_context",
                f"{label} direct observation {observation['observation_id']} must declare a direct specimen_context.",
            )
        elif specimen_context not in DIRECT_SPECIMEN_CONTEXTS:
            issues.add(
                "non_direct_specimen_context",
                f"{label} direct observation {observation['observation_id']} uses specimen_context {specimen_context}; cultured, organoid, or ex-vivo context cannot satisfy direct D4 evidence.",
            )
        _tissue_context_issues(issues, label, observation, tissue_kind, role=role)
        if observation["batch_id"] is None:
            issues.add(
                "missing_genomic_batch_id",
                f"{label} direct observation {observation['observation_id']} must declare a batch_id for batch-confounding checks.",
            )
        if role in D4_OFF_TARGET_ROLES:
            callable_fraction = observation["callable_fraction"]
            lod_value = observation["lod"]
            lod_unit = observation["lod_unit"]
            if callable_fraction is None or lod_value is None or lod_unit is None:
                issues.add(
                    "off_target_callable_fraction_or_lod_missing",
                    f"{label} direct off-target observation {observation['observation_id']} role {role} must declare callable_fraction, lod, and lod_unit; absence within an undeclared LOD cannot be off-target free.",
                )
            if callable_fraction is None or not 0 < callable_fraction <= 1:
                issues.add(
                    "invalid_off_target_callable_fraction",
                    f"{label} direct off-target observation {observation['observation_id']} role {role} requires positive callable_fraction (0, 1].",
                )
            if lod_value is None or lod_value <= 0:
                issues.add(
                    "invalid_off_target_lod_bound",
                    f"{label} direct off-target observation {observation['observation_id']} role {role} requires a positive declared lod bound.",
                )
            off_target_bounds.append({
                "role": role,
                "observation_id": observation["observation_id"],
                "arm_id": observation["arm_id"],
                "unit_id": observation["unit_id"],
                "phase": observation["phase"],
                "time": observation["time"],
                "callable_fraction": callable_fraction,
                "lod": lod_value,
                "lod_unit": lod_unit,
                "native_value": observation["native_value"],
                "native_unit": observation["native_unit"],
                "off_target_free_claim_supported": False,
            })
    for role in effective_roles:
        role_endpoints = role_map.get(role)
        if not role_endpoints:
            continue
        for arm_id in selected_arms:
            for unit_id in sorted(arm_units[arm_id]):
                baseline_matching = observation_index.match(
                    domain, role_endpoints, arm_id, unit_id, BASELINE_GENERIC, 0.0
                )
                final_matching = observation_index.match(
                    domain, role_endpoints, arm_id, unit_id, FINAL_GENERIC, horizon
                )
                baseline_direct = [item for item in baseline_matching if assessments[item["observation_id"]] == "measured_declared"]
                final_direct = [item for item in final_matching if assessments[item["observation_id"]] == "measured_declared"]
                baseline_obs, baseline_value, baseline_unit = _pick_direct_scalar(baseline_direct)
                final_obs, final_value, final_unit = _pick_direct_scalar(final_direct)
                if baseline_obs is not None and final_obs is not None:
                    if baseline_obs["site_id"] != final_obs["site_id"]:
                        issues.add("genomic_site_mismatch", f"{label} role {role}, arm {arm_id}, unit {unit_id} baseline/final observations use different sites.")
                    if baseline_obs["compartment_id"] != final_obs["compartment_id"]:
                        issues.add("genomic_compartment_mismatch", f"{label} role {role}, arm {arm_id}, unit {unit_id} baseline/final observations use different compartments.")
                    if baseline_obs["assay_id"] != final_obs["assay_id"]:
                        issues.add("genomic_method_mismatch", f"{label} role {role}, arm {arm_id}, unit {unit_id} baseline/final observations use different assays; same assay/method is required.")
                if baseline_value is not None and final_value is not None and baseline_unit != final_unit:
                    issues.add("native_unit_mismatch", f"{label} role {role}, arm {arm_id}, unit {unit_id} baseline/final native units differ; no unit conversion is performed.")
                observed_change = _exact_native_difference(final_value, baseline_value)
                observed_outcomes.append({
                    "role": role,
                    "arm_id": arm_id,
                    "unit_id": unit_id,
                    "compartment_id": baseline_obs["compartment_id"] if baseline_obs is not None else None,
                    "baseline_time": 0.0,
                    "final_time": horizon,
                    "baseline_observation_id": baseline_obs["observation_id"] if baseline_obs is not None else None,
                    "final_observation_id": final_obs["observation_id"] if final_obs is not None else None,
                    "baseline_value": baseline_value,
                    "final_value": final_value,
                    "native_unit": baseline_unit,
                    "observed_change": observed_change,
                    "observed_change_is_descriptive_only": True,
                })
    arms_by_stratum: dict[tuple[Any, ...], set[str]] = {}
    for arm_id in selected_arms:
        for unit_id in sorted(arm_units[arm_id]):
            arms_by_stratum.setdefault(_stratum_key(units_by_id[unit_id]), set()).add(arm_id)
    for (role, assessment_kind, assessment_time, stratum_key), compartments_by_arm in sorted(
        required_compartment_groups.items(), key=lambda item: (str(item[0]))
    ):
        stratum_arms = arms_by_stratum.get(stratum_key, set())
        for treated_id in sorted(set(entry["treated_arm_ids"]) & stratum_arms):
            left_compartments = compartments_by_arm.get(treated_id, set())
            for comparator_id in sorted(set(entry["comparator_arm_ids"]) & stratum_arms):
                right_compartments = compartments_by_arm.get(comparator_id, set())
                if not left_compartments and not right_compartments:
                    continue
                if left_compartments != right_compartments:
                    stratum_text = _stratum_label(stratum_key)
                    issues.add(
                        "unbalanced_required_compartment_coverage",
                        f"{label} required observations for role {role}, {assessment_kind} at time {assessment_time}, matched stratum ({stratum_text}) have missing/unbalanced compartment coverage: treated arm {treated_id} compartments {sorted(left_compartments)} versus comparator arm {comparator_id} compartments {sorted(right_compartments)}; one-sided or mismatched compartments cannot pass.",
                    )
    for (role, assessment_kind, assessment_time, compartment_id, stratum_key), by_arm in sorted(
        required_batch_groups.items(), key=lambda item: (str(item[0]))
    ):
        counts_by_arm: dict[str, dict[str, int]] = {}
        for arm_id, cells in sorted(by_arm.items()):
            arm_counts: dict[str, int] = {}
            for cell_key, batches in sorted(cells.items()):
                if len(batches) > 1:
                    issues.add(
                        "contradictory_required_batch_records",
                        f"{label} required observation cell endpoint {cell_key[0]}, arm {cell_key[1]}, unit {cell_key[2]}, {cell_key[3]} at time {cell_key[4]}, compartment {cell_key[5]} has conflicting batch_id values {sorted(batches)}; duplicate records in one required observation cell must agree on batch.",
                    )
                for batch_id in sorted(batches):
                    arm_counts[batch_id] = arm_counts.get(batch_id, 0) + 1
            counts_by_arm[arm_id] = arm_counts
        for treated_id in sorted(entry["treated_arm_ids"]):
            left_counts = counts_by_arm.get(treated_id, {})
            left = set(left_counts)
            for comparator_id in sorted(entry["comparator_arm_ids"]):
                right_counts = counts_by_arm.get(comparator_id, {})
                right = set(right_counts)
                if not left or not right:
                    continue
                stratum_text = _stratum_label(stratum_key)
                if left.isdisjoint(right):
                    issues.add(
                        "perfect_batch_confounding",
                        f"{label} required observations for role {role}, {assessment_kind} at time {assessment_time}, compartment {compartment_id}, matched stratum ({stratum_text}) have disjoint treated arm {treated_id} batches {sorted(left)} and comparator arm {comparator_id} batches {sorted(right)}; same-batch balanced control is required.",
                    )
                elif left != right or left_counts != right_counts:
                    issues.add(
                        "unbalanced_batch_coverage",
                        f"{label} required observations for role {role}, {assessment_kind} at time {assessment_time}, compartment {compartment_id}, matched stratum ({stratum_text}) have unbalanced/shared batch coverage: treated arm {treated_id} batches {left_counts}, comparator arm {comparator_id} batches {right_counts}; split or partial overlap cannot pass.",
                    )
    relevant_endpoint_set = set(required_endpoints)
    relevant_assays = sorted({
        observation["assay_id"] for observation in domain_observations
        if observation["endpoint_id"] in relevant_endpoint_set
    })
    if not relevant_assays:
        issues.add("no_required_assay_linked_observations", f"{label} has no observations linked to its required endpoints and assays.")
    qc_statuses: list[str] = []
    _domain_component_qc_issues(
        issues, label, domain, "d4", relevant_assays, qc_records, assays, qc_statuses, D4_QC_COMPONENTS
    )
    statuses = list(observation_statuses)
    statuses.extend(unit_accounting["statuses"])
    statuses.extend(qc_statuses)
    arm_records, unique_unit_count = _arm_accounting(entry, registries)
    strata, metadata_complete = _visible_color_stratification(entry, registries)
    summary = {
        "domain": domain,
        "implementation_status": "genomic_chromatin_safety_native_gate_implemented",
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
        "required_role_ids": sorted(required_roles),
        "triggered_role_ids": triggered_roles,
        "effective_role_ids": effective_roles,
        "endpoint_roles": {endpoint_id: endpoints[endpoint_id]["role"] for endpoint_id in sorted(required_endpoints)},
        "endpoint_prespecified": entry["endpoint_prespecified"],
        "intervention_metadata": copy.deepcopy(metadata),
        "uv_exposure_required": uv_required,
        "uv_exposure_details": copy.deepcopy(uv_details),
        "follow_up_duration_time_units": follow_up,
        "schedule": copy.deepcopy(schedule),
        "observed_outcomes": observed_outcomes,
        "off_target_bounds": off_target_bounds,
        "global_totals_descriptive_only": True,
        "cohort_stratification": {
            "unit_metadata_complete": metadata_complete,
            "global_totals_are_descriptive_only": True,
            "gate_basis": "per_stratum_matched_measured_genomic_chromatin_denominators",
            "matched_fields": ["sex", "genetic_background_id", "age_cohort_class", "baseline_pigmentation_class", "site_id"],
            "fixed_scope_fields": ["species_id", "model_class", "target_tissue_kind", "target_site_id"],
            "stratum_count": len(strata),
            "strata": strata,
        },
        "required_assay_ids": relevant_assays,
        "required_qc_components": list(D4_QC_COMPONENTS),
        "qc_record_count": len(qc_records),
        "off_target_free_claim_supported": False,
        "genomic_safety_proof_claimed": False,
        "model_fitting_or_simulation_performed": False,
        **gaps.payload(),
    }
    gate = _make_gate(domain, entry, label, root_kind, issues, statuses)
    return gate, summary


def _d5_selected_roles(tissue_kind: str, subgate_details: Mapping[str, Any]) -> set[str]:
    if tissue_kind == "skin":
        barrier_methods = subgate_details["barrier_methods"]
        roles = {"direct_uv_erythema_response"}
        if barrier_methods in ("tewl", "tewl_and_barrier_recovery"):
            roles.add("direct_tewl")
        if barrier_methods in ("barrier_recovery", "tewl_and_barrier_recovery"):
            roles.add("direct_barrier_recovery_challenge")
        return roles
    return set(D5_REQUIRED_ROLES_BY_TISSUE[tissue_kind])


def _tissue_function_gate(
    root_kind: str,
    document: Mapping[str, Any],
    registries: Mapping[str, Any],
    observations: Sequence[Mapping[str, Any]],
    assessments: Mapping[str, str],
    qc_records: Sequence[Mapping[str, Any]],
    unit_accounting: Mapping[str, Any],
    observation_index: _ObservationIndex,
    budget: _RequiredCombinationBudget,
) -> tuple[dict[str, Any], dict[str, Any]]:
    domain = TISSUE_FUNCTION_DOMAIN
    label = domain
    entry = document["evidence_ledger"]["tissue_specific_function"]
    tissue_kind = document["target_tissue"]["tissue_kind"]
    selected_subgate_id = D5_SUBGATE_BY_TISSUE[tissue_kind]
    issues = _Issues()
    gaps = _Gaps()
    _add_base_issues(issues, entry, label, root_kind)
    arms, arm_units = _arm_maps(registries)
    endpoints = {item["endpoint_id"]: item for item in registries["endpoints"]}
    assays = {item["assay_id"]: item for item in registries["assays"]}
    _design_issues(issues, entry, arm_units, label)
    _negative_comparator_issues(issues, entry, registries, label)
    issues.extend(unit_accounting["issues"])
    details = entry["subgate_details"]
    required_roles = _d5_selected_roles(tissue_kind, details)
    required_endpoints = list(entry["required_endpoint_ids"])
    role_map, effective_roles = _role_endpoint_map(required_endpoints, endpoints, domain, required_roles, label, issues)
    if not required_endpoints:
        issues.add("missing_required_endpoints", f"{label} has no required native tissue-function endpoint identities.")
    if not entry["endpoint_prespecified"]:
        issues.add("endpoint_not_prespecified", f"{label} endpoint identity is not prespecified.")
    for endpoint_id in required_endpoints:
        endpoint = endpoints[endpoint_id]
        role = endpoint["role"]
        if role in DOMAIN_DIRECT_ROLES[domain] and role not in required_roles:
            issues.add(
                "wrong_target_subgate_role",
                f"{label} endpoint {endpoint_id} role {role} belongs to an unselected D5 target subgate; selected {selected_subgate_id} roles are {', '.join(sorted(required_roles))}.",
            )
    if tissue_kind == "skin":
        if not details["blinded_assessment"]:
            issues.add("d5_blinded_assessment_not_declared", f"{label} skin subgate requires blinded assessment.")
        uv_challenge = details["uv_challenge"]
        if not uv_challenge["applicable"]:
            issues.add("d5_uv_challenge_not_applicable", f"{label} skin subgate requires an applicable UV challenge.")
        if not uv_challenge["wavelength_resolved"]:
            issues.add("d5_uv_not_wavelength_resolved", f"{label} skin subgate requires a wavelength-resolved UV challenge.")
        if not uv_challenge["wavelengths_nm"]:
            issues.add("d5_uv_wavelengths_missing", f"{label} skin subgate requires declared UV wavelengths.")
        if uv_challenge["uv_source"] is None:
            issues.add("d5_uv_source_missing", f"{label} skin subgate requires a declared UV source.")
        if uv_challenge["dose"] is None:
            issues.add("d5_uv_dose_missing", f"{label} skin subgate requires a declared UV dose.")
        if uv_challenge["schedule"] is None:
            issues.add("d5_uv_schedule_missing", f"{label} skin subgate requires a declared UV schedule.")
        if uv_challenge["exposed_area"] is None:
            issues.add("d5_uv_exposed_area_missing", f"{label} skin subgate requires a declared exposed area.")
        if not uv_challenge["blinded_erythema_or_med_assessment"]:
            issues.add("d5_uv_blinded_assessment_not_declared", f"{label} skin subgate requires blinded erythema/MED assessment.")
    elif tissue_kind == "hair_follicle":
        if not details["blinded_assessment"]:
            issues.add("d5_blinded_assessment_not_declared", f"{label} hair subgate requires blinded assessment.")
    else:
        if not details["blinded_or_central_review"]:
            issues.add("d5_blinded_assessment_not_declared", f"{label} iris subgate requires blinded or central review.")
        missing_components = sorted(
            set(D5_IRIS_REQUIRED_STRUCTURAL_COMPONENTS) - set(details["ocular_structural_components"])
        )
        if missing_components:
            issues.add(
                "d5_ocular_structural_components_incomplete",
                f"{label} iris subgate requires canonical structural components {', '.join(D5_IRIS_REQUIRED_STRUCTURAL_COMPONENTS)}; missing {', '.join(missing_components)}; extra declared components cannot substitute.",
            )
    follow_up, schedule, horizon, required_time_kinds, domain_observations, observation_statuses = _primary_domain_issues(
        issues, label, entry, domain, observation_index, assessments
    )
    selected_arms = sorted(set(entry["treated_arm_ids"] + entry["comparator_arm_ids"]))
    counts = {"required_combinations": 0, "complete_combinations": 0}
    for role in effective_roles:
        role_endpoints = role_map.get(role)
        if not role_endpoints:
            continue
        for arm_id in selected_arms:
            for unit_id in sorted(arm_units[arm_id]):
                for assessment_time, assessment_kind in required_time_kinds:
                    _charge_required_combination(budget, counts, domain, label)
                    matching = observation_index.match(
                        domain, role_endpoints, arm_id, unit_id, assessment_kind, assessment_time
                    )
                    direct = [item for item in matching if assessments[item["observation_id"]] == "measured_declared"]
                    nonmeasured = sorted(
                        item["observation_id"] for item in matching
                        if assessments[item["observation_id"]] != "measured_declared"
                    )
                    conflict = len({_domain_signature(item) for item in direct}) > 1
                    _require_domain_assessment(
                        issues, gaps, counts, direct, nonmeasured, conflict, label,
                        {"domain": domain, "role": role},
                        arm_id, unit_id, assessment_kind, assessment_time,
                        f"{label} role {role}",
                    )
    for observation in domain_observations:
        if assessments[observation["observation_id"]] != "measured_declared":
            continue
        specimen_context = observation["specimen_context"]
        if specimen_context is None:
            issues.add(
                "missing_specimen_context",
                f"{label} direct observation {observation['observation_id']} must declare a direct specimen_context.",
            )
        elif specimen_context not in DIRECT_SPECIMEN_CONTEXTS:
            issues.add(
                "non_direct_specimen_context",
                f"{label} direct observation {observation['observation_id']} uses specimen_context {specimen_context}; cultured, organoid, ex-vivo, or retained-old-hair context cannot satisfy direct D5 evidence.",
            )
        _tissue_context_issues(issues, label, observation, tissue_kind, role=endpoints[observation["endpoint_id"]]["role"])
        if tissue_kind == "hair_follicle" and specimen_context == "retained_old_hair":
            issues.add(
                "retained_old_hair_not_allowed",
                f"{label} direct hair observation {observation['observation_id']} uses retained_old_hair.",
            )
    observed_outcomes = []
    for role in effective_roles:
        role_endpoints = role_map.get(role)
        if not role_endpoints:
            continue
        for arm_id in selected_arms:
            for unit_id in sorted(arm_units[arm_id]):
                baseline_matching = observation_index.match(
                    domain, role_endpoints, arm_id, unit_id, BASELINE_GENERIC, 0.0
                )
                final_matching = observation_index.match(
                    domain, role_endpoints, arm_id, unit_id, FINAL_GENERIC, horizon
                )
                baseline_direct = [item for item in baseline_matching if assessments[item["observation_id"]] == "measured_declared"]
                final_direct = [item for item in final_matching if assessments[item["observation_id"]] == "measured_declared"]
                baseline_obs, baseline_value, baseline_unit = _pick_direct_scalar(baseline_direct)
                final_obs, final_value, final_unit = _pick_direct_scalar(final_direct)
                if baseline_obs is not None and final_obs is not None:
                    if baseline_obs["site_id"] != final_obs["site_id"]:
                        issues.add("d5_site_mismatch", f"{label} role {role}, arm {arm_id}, unit {unit_id} baseline/final observations use different sites.")
                    if baseline_obs["compartment_id"] != final_obs["compartment_id"]:
                        issues.add("d5_compartment_mismatch", f"{label} role {role}, arm {arm_id}, unit {unit_id} baseline/final observations use different compartments.")
                    if baseline_obs["assay_id"] != final_obs["assay_id"]:
                        issues.add("d5_method_mismatch", f"{label} role {role}, arm {arm_id}, unit {unit_id} baseline/final observations use different assays; same assay/method is required.")
                if baseline_value is not None and final_value is not None and baseline_unit != final_unit:
                    issues.add("native_unit_mismatch", f"{label} role {role}, arm {arm_id}, unit {unit_id} baseline/final native units differ; no unit conversion is performed.")
                observed_change = _exact_native_difference(final_value, baseline_value)
                observed_outcomes.append({
                    "role": role,
                    "arm_id": arm_id,
                    "unit_id": unit_id,
                    "baseline_time": 0.0,
                    "final_time": horizon,
                    "baseline_observation_id": baseline_obs["observation_id"] if baseline_obs is not None else None,
                    "final_observation_id": final_obs["observation_id"] if final_obs is not None else None,
                    "baseline_value": baseline_value,
                    "final_value": final_value,
                    "native_unit": baseline_unit,
                    "observed_change": observed_change,
                    "observed_change_is_descriptive_only": True,
                })
    relevant_endpoint_set = set(required_endpoints)
    relevant_assays = sorted({
        observation["assay_id"] for observation in domain_observations
        if observation["endpoint_id"] in relevant_endpoint_set
    })
    if not relevant_assays:
        issues.add("no_required_assay_linked_observations", f"{label} has no observations linked to its required endpoints and assays.")
    qc_components = D5_QC_COMPONENTS_BY_TISSUE[tissue_kind]
    qc_statuses: list[str] = []
    _domain_component_qc_issues(
        issues, label, domain, "d5", relevant_assays, qc_records, assays, qc_statuses, qc_components
    )
    statuses = list(observation_statuses)
    statuses.extend(unit_accounting["statuses"])
    statuses.extend(qc_statuses)
    arm_records, unique_unit_count = _arm_accounting(entry, registries)
    strata, metadata_complete = _visible_color_stratification(entry, registries)
    summary = {
        "domain": domain,
        "implementation_status": "tissue_specific_function_native_gate_implemented",
        "selected_subgate_id": selected_subgate_id,
        "target_tissue_kind": tissue_kind,
        "selected_role_ids": sorted(required_roles),
        "unselected_subgate_ids": sorted(
            subgate_id for subgate_tissue, subgate_id in D5_SUBGATE_BY_TISSUE.items() if subgate_tissue != tissue_kind
        ),
        "subgate_details": copy.deepcopy(details),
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
        "effective_role_ids": effective_roles,
        "endpoint_roles": {endpoint_id: endpoints[endpoint_id]["role"] for endpoint_id in sorted(required_endpoints)},
        "endpoint_prespecified": entry["endpoint_prespecified"],
        "follow_up_duration_time_units": follow_up,
        "schedule": copy.deepcopy(schedule),
        "observed_outcomes": observed_outcomes,
        "global_totals_descriptive_only": True,
        "cohort_stratification": {
            "unit_metadata_complete": metadata_complete,
            "global_totals_are_descriptive_only": True,
            "gate_basis": "per_stratum_matched_measured_target_tissue_function_denominators",
            "matched_fields": ["sex", "genetic_background_id", "age_cohort_class", "baseline_pigmentation_class", "site_id"],
            "fixed_scope_fields": ["species_id", "model_class", "target_tissue_kind", "target_site_id"],
            "stratum_count": len(strata),
            "strata": strata,
        },
        "required_assay_ids": relevant_assays,
        "required_qc_components": list(qc_components),
        "qc_record_count": len(qc_records),
        "proxy_function_or_marker_substitution_allowed": False,
        "cross_domain_offset_or_composite_score_computed": False,
        "model_fitting_or_simulation_performed": False,
        **gaps.payload(),
    }
    gate = _make_gate(domain, entry, label, root_kind, issues, statuses)
    return gate, summary


def _d6_required_lesion_kinds(document: Mapping[str, Any]) -> set[str]:
    tissue_kind = document["target_tissue"]["tissue_kind"]
    if tissue_kind in ("skin", "hair_follicle"):
        kinds = set(D6_SKIN_HAIR_LESION_KINDS)
    else:
        kinds = set(D6_IRIS_LESION_KINDS)
    if document["intervention_metadata"]["pluripotent_or_reprogramming_derived"]:
        kinds.add("teratoma")
    return kinds


def _oncogenic_setup_and_schedule_checks(
    document: Mapping[str, Any],
    registries: Mapping[str, Any],
    entry: Mapping[str, Any],
    domain: str,
    label: str,
    human: bool,
    arms: Mapping[str, Any],
    arm_units: Mapping[str, list[str]],
    units: Mapping[str, Mapping[str, Any]],
    endpoints: Mapping[str, Any],
    unit_accounting: Mapping[str, Any],
    observation_index: _ObservationIndex,
    assessments: Mapping[str, str],
    issues: _Issues,
) -> dict[str, Any]:
    _design_issues(issues, entry, arm_units, label)
    _negative_comparator_issues(issues, entry, registries, label)
    issues.extend(unit_accounting["issues"])
    required_roles = {"direct_standardized_target_organ_surveillance"} if human else {"direct_organ_histopathology"}
    required_endpoints = list(entry["required_endpoint_ids"])
    role_map, effective_roles = _role_endpoint_map(required_endpoints, endpoints, domain, required_roles, label, issues)
    if not required_endpoints:
        issues.add("missing_required_endpoints", f"{label} has no required native oncogenic endpoint identities.")
    if not entry["endpoint_prespecified"]:
        issues.add("endpoint_not_prespecified", f"{label} endpoint identity is not prespecified.")
    follow_up, schedule, horizon, required_time_kinds, domain_observations, observation_statuses = _primary_domain_issues(
        issues, label, entry, domain, observation_index, assessments
    )
    exposure = entry["exposure_duration_time_units"]
    if exposure is None or exposure <= 0:
        issues.add("missing_exposure_duration", f"{label} requires a positive declared exposure_duration_time_units.")
    required_lesion_kinds = _d6_required_lesion_kinds(document)
    definitions = entry["lesion_definitions"]
    declared_lesion_ids = sorted(item["lesion_id"] for item in definitions)
    declared_lesion_set = set(declared_lesion_ids)
    core_kinds = {item["lesion_kind"] for item in definitions if item["core_required"]}
    missing_lesion_definitions = sorted(required_lesion_kinds - core_kinds)
    if missing_lesion_definitions or not definitions:
        issues.add(
            "missing_required_lesion_definition",
            f"{label} requires core_required lesion definitions for {', '.join(sorted(required_lesion_kinds))}; missing core-required kinds: {', '.join(missing_lesion_definitions) or 'none declared'}.",
        )
    details = entry["surveillance_details"]
    if human:
        if not details["regional_lymph_node_assessment"]:
            issues.add("missing_regional_lymph_node_assessment", f"{label} human surveillance requires regional lymph-node assessment.")
        if document["intervention_metadata"]["systemic_exposure"] and not details["systemic_surveillance_performed"]:
            issues.add("missing_systemic_surveillance", f"{label} systemic exposure requires protocol-specified systemic surveillance.")
        if not details["blinded_central_review"]:
            issues.add("unblinded_central_review", f"{label} human evidence requires blinded central review.")
        if not details["baseline_lesion_inventory_separated"]:
            issues.add("baseline_lesions_not_separated", f"{label} human evidence must separate baseline pre-existing lesions from new/changed lesions.")
    else:
        missing_organs = sorted(set(D6_ORGAN_GRID) - set(details["organ_grid"]))
        if missing_organs:
            issues.add(
                "incomplete_organ_grid",
                f"{label} animal evidence requires the complete 9-organ histopathology grid; missing organs: {', '.join(missing_organs)}.",
            )
        if not details["blinded_review"]:
            issues.add("unblinded_histopathology_review", f"{label} animal pathology requires blinded review.")
        if not details["cause_adjudication_performed"]:
            issues.add("cause_adjudication_not_declared", f"{label} animal evidence requires direct cause adjudication for early deaths.")
        if not details["target_tissue_pathology_included"]:
            issues.add("target_tissue_pathology_missing", f"{label} animal pathology grid must include target tissue.")
        target_organ = "eye_uvea" if document["target_tissue"]["tissue_kind"] == "iris_eye" else "skin"
        if target_organ not in details["organ_grid"]:
            issues.add(
                "missing_target_specific_pathology",
                f"{label} animal pathology grid must include target-specific organ {target_organ} for {document['target_tissue']['tissue_kind']}.",
            )
    selected_arms = sorted(set(entry["treated_arm_ids"] + entry["comparator_arm_ids"]))
    unit_rows = {(row["unit_id"], row["arm_id"]): row for row in entry["units"]}
    allocated_pairs = {(unit_id, arm_id) for arm_id in selected_arms for unit_id in arm_units[arm_id]}
    for unit_id, arm_id in sorted(allocated_pairs - set(unit_rows)):
        issues.add("missing_domain_unit_row", f"{label} lacks dispositions for allocated unit {unit_id} in arm {arm_id}.")
    for unit_id, arm_id in sorted(set(unit_rows) - allocated_pairs):
        issues.add("unexpected_domain_unit_row", f"{label} has dispositions for non-allocated unit {unit_id} in arm {arm_id}.")
    if not human:
        unit_arm_map: dict[str, str] = {}
        for unit_id, arm_id in sorted(unit_rows):
            if unit_id in unit_arm_map and unit_arm_map[unit_id] != arm_id:
                issues.add(
                    "duplicate_animal_unit_row",
                    f"{label} animal unit {unit_id} appears in multiple arms ({unit_arm_map[unit_id]}, {arm_id}); animal ITT units must be unique.",
                )
            unit_arm_map[unit_id] = arm_id
    arm_rows = {row["arm_id"]: row for row in entry["arm_accounting"]}
    for arm_id in sorted(set(selected_arms) - set(arm_rows)):
        issues.add("missing_arm_accounting_row", f"{label} lacks disposition accounting for arm {arm_id}.")
    for arm_id in sorted(set(arm_rows) - set(selected_arms)):
        issues.add("unexpected_arm_accounting_row", f"{label} has disposition accounting for unselected arm {arm_id}.")
    negative_matched_arms = [
        arm_id for arm_id in entry["comparator_arm_ids"]
        if arms[arm_id]["control_class"] == "negative_control" and arms[arm_id]["matched_to_treated"] is True
    ]
    non_dosed_negative_arms = []
    for arm_id in negative_matched_arms:
        arm_row = arm_rows.get(arm_id)
        arm_unit_rows = [unit_rows.get((unit_id, arm_id)) for unit_id in sorted(arm_units[arm_id])]
        if (
            arm_row is not None
            and arm_row["dosed"] == 0
            and arm_unit_rows
            and all(row is not None and row["dosed"] is False for row in arm_unit_rows)
        ):
            non_dosed_negative_arms.append(arm_id)
    if not non_dosed_negative_arms:
        issues.add(
            "missing_matched_non_dosed_control",
            f"{label} requires a stratum-matched non-dosed negative comparator arm; dosed active or hazard comparators cannot substitute.",
        )
    selected_arm_strata = sorted({
        _stratum_key(units[unit_id])
        for arm_id in selected_arms
        for unit_id in arm_units[arm_id]
    })
    for stratum in selected_arm_strata:
        covering = [
            arm_id for arm_id in non_dosed_negative_arms
            if any(_stratum_key(units[unit_id]) == stratum for unit_id in arm_units[arm_id])
        ]
        if not covering:
            issues.add(
                "missing_matched_non_dosed_control_for_stratum",
                f"{label} stratum ({_stratum_label(stratum)}) lacks a matched non-dosed negative comparator arm; dosed vehicle arms or union coverage across other strata cannot substitute.",
            )
    scheduled_time_set = {time for time, _kind in required_time_kinds}
    observed_times_by_arm: dict[str, list[float]] = {}
    for arm_id in selected_arms:
        times = sorted({
            observation["time"] for observation in domain_observations
            if observation["arm_id"] == arm_id and assessments[observation["observation_id"]] == "measured_declared"
        })
        observed_times_by_arm[arm_id] = times
        for time in times:
            if time not in scheduled_time_set:
                issues.add(
                    "d6_unscheduled_surveillance_time",
                    f"{label} arm {arm_id} has measured surveillance at unscheduled time {time}; equal prespecified baseline/final surveillance times are required.",
                )
    if len({tuple(times) for times in observed_times_by_arm.values()}) > 1:
        issues.add(
            "unequal_surveillance_schedule",
            f"{label} arms do not have equal observed baseline/final surveillance times: {observed_times_by_arm}.",
        )
    return {
        "required_roles": required_roles,
        "required_endpoints": required_endpoints,
        "role_map": role_map,
        "effective_roles": effective_roles,
        "follow_up": follow_up,
        "schedule": schedule,
        "horizon": horizon,
        "required_time_kinds": required_time_kinds,
        "domain_observations": domain_observations,
        "observation_statuses": observation_statuses,
        "exposure": exposure,
        "required_lesion_kinds": required_lesion_kinds,
        "definitions": definitions,
        "declared_lesion_ids": declared_lesion_ids,
        "declared_lesion_set": declared_lesion_set,
        "details": details,
        "selected_arms": selected_arms,
        "unit_rows": unit_rows,
        "allocated_pairs": allocated_pairs,
        "arm_rows": arm_rows,
    }


def _oncogenic_unit_surveillance_checks(
    human: bool,
    label: str,
    selected_arms: Sequence[str],
    arm_units: Mapping[str, list[str]],
    unit_rows: Mapping[tuple[str, str], Mapping[str, Any]],
    arm_rows: Mapping[str, Mapping[str, Any]],
    allocated_pairs: set[tuple[str, str]],
    units: Mapping[str, Mapping[str, Any]],
    issues: _Issues,
) -> dict[str, list[str]]:
    if human:
        for arm_id in selected_arms:
            rows = [unit_rows[pair] for pair in sorted(allocated_pairs) if pair[1] == arm_id and pair in unit_rows]
            for row in rows:
                if any(row[field] is None for field in D6_HUMAN_UNIT_FLAGS) or row["disposition"] is None:
                    issues.add(
                        "unknown_unit_disposition",
                        f"{label} human unit {row['unit_id']} in arm {arm_id} has null disposition flags; unknown is not zero or false.",
                    )
                    continue
                if row["enrolled"] is not True:
                    issues.add("unit_not_enrolled", f"{label} human unit {row['unit_id']} in arm {arm_id} is not enrolled in the ITT cohort.")
                flags = [row["completer"], row["withdrawn_or_lost"], row["died"], row["excluded"]]
                expected_disposition = {
                    "completer": row["completer"],
                    "withdrawn_or_lost": row["withdrawn_or_lost"],
                    "died": row["died"],
                    "excluded": row["excluded"],
                }
                if sum(1 for flag in flags if flag is True) != 1 or expected_disposition.get(row["disposition"]) is not True:
                    issues.add(
                        "human_disposition_mismatch",
                        f"{label} human unit {row['unit_id']} in arm {arm_id} disposition {row['disposition']} does not match exactly one end-of-surveillance outcome flag.",
                    )
                if row["randomized"] is True and row["enrolled"] is not True:
                    issues.add("human_disposition_mismatch", f"{label} human unit {row['unit_id']} is randomized without enrollment.")
                if row["dosed"] is True and row["randomized"] is not True:
                    issues.add("human_disposition_mismatch", f"{label} human unit {row['unit_id']} is dosed without randomization.")
            arm_row = arm_rows.get(arm_id)
            if arm_row is None:
                continue
            if any(arm_row[field] is None for field in D6_HUMAN_ARM_COUNTS):
                issues.add(
                    "unknown_disposition_count",
                    f"{label} human arm {arm_id} has null disposition counts; unknown is not zero or false.",
                )
            tallies = {
                "enrolled": sum(row["enrolled"] is True for row in rows),
                "randomized": sum(row["randomized"] is True for row in rows),
                "dosed": sum(row["dosed"] is True for row in rows),
                "completers": sum(row["completer"] is True for row in rows),
                "withdrawn_or_lost": sum(row["withdrawn_or_lost"] is True for row in rows),
                "died": sum(row["died"] is True for row in rows),
                "excluded": sum(row["excluded"] is True for row in rows),
            }
            if any(arm_row[field] is not None and arm_row[field] != tallies[field] for field in D6_HUMAN_ARM_COUNTS):
                issues.add(
                    "human_itt_accounting_mismatch",
                    f"{label} human arm {arm_id} declared counts do not reconcile with ITT unit rows; declared { {field: arm_row[field] for field in D6_HUMAN_ARM_COUNTS} } versus tallies {tallies}.",
                )
            if not any(arm_row[field] is None for field in D6_HUMAN_ARM_COUNTS):
                if arm_row["enrolled"] != (
                    arm_row["completers"] + arm_row["withdrawn_or_lost"] + arm_row["died"] + arm_row["excluded"]
                ):
                    issues.add(
                        "human_itt_accounting_mismatch",
                        f"{label} human arm {arm_id} enrolled must equal completers + withdrawn_or_lost + died + excluded.",
                    )
                if arm_row["randomized"] > arm_row["enrolled"] or arm_row["dosed"] > arm_row["randomized"]:
                    issues.add(
                        "human_itt_accounting_mismatch",
                        f"{label} human arm {arm_id} requires randomized <= enrolled and dosed <= randomized.",
                    )
        for arm_id in selected_arms:
            stratum_totals: dict[tuple[str, str, str, str, str], int] = {}
            stratum_completers: dict[tuple[str, str, str, str, str], int] = {}
            for unit_id in sorted(arm_units[arm_id]):
                key = _stratum_key(units[unit_id])
                stratum_totals[key] = stratum_totals.get(key, 0) + 1
                row = unit_rows.get((unit_id, arm_id))
                if row is not None and row["completer"] is True and units[unit_id]["provenance"]["record_kind"] == "measured":
                    stratum_completers[key] = stratum_completers.get(key, 0) + 1
            for key in sorted(stratum_totals):
                if stratum_completers.get(key, 0) < 2:
                    issues.add(
                        "fewer_than_two_completers_per_stratum",
                        f"{label} human arm {arm_id} stratum ({_stratum_label(key)}) has {stratum_completers.get(key, 0)} measured completer(s); at least two are required.",
                    )
        required_units_by_arm = {
            arm_id: sorted(
                unit_id for unit_id in arm_units[arm_id]
                if (unit_id, arm_id) in unit_rows and unit_rows[(unit_id, arm_id)]["completer"] is True
            )
            for arm_id in selected_arms
        }
    else:
        for arm_id in selected_arms:
            rows = [unit_rows[pair] for pair in sorted(allocated_pairs) if pair[1] == arm_id and pair in unit_rows]
            for row in rows:
                if any(row[field] is None for field in D6_ANIMAL_UNIT_FLAGS) or row["terminal_disposition"] is None:
                    issues.add(
                        "unknown_unit_disposition",
                        f"{label} animal unit {row['unit_id']} in arm {arm_id} has null disposition, cause, or outcome flags; unknown is not zero or false.",
                    )
                    continue
                if row["enrolled"] is not True:
                    issues.add("unit_not_enrolled", f"{label} animal unit {row['unit_id']} in arm {arm_id} is not enrolled in the ITT cohort.")
                disposition = row["terminal_disposition"]
                expected_flags = {
                    "surviving_necropsied": (True, False, True, False),
                    "early_death_necropsied": (False, True, True, False),
                    "excluded": (False, False, False, True),
                }[disposition]
                actual_flags = (row["surviving"], row["early_death"], row["necropsied"], row["excluded"])
                if actual_flags != expected_flags:
                    issues.add(
                        "animal_disposition_mismatch",
                        f"{label} animal unit {row['unit_id']} in arm {arm_id} terminal_disposition {disposition} contradicts its disposition flags.",
                    )
                if row["dosed"] is True and row["excluded"] is not True and row["necropsied"] is not True:
                    issues.add(
                        "non_excluded_dosed_not_necropsied",
                        f"{label} animal unit {row['unit_id']} in arm {arm_id} is dosed and non-excluded but not necropsied; final ITT denominator retained.",
                    )
                if row["early_death"] is True and row["necropsied"] is not True:
                    issues.add(
                        "early_death_not_necropsied",
                        f"{label} animal unit {row['unit_id']} in arm {arm_id} early death must be retained and necropsied.",
                    )
                if row["early_death"] is True and row["cause_adjudicated"] is not True:
                    issues.add(
                        "early_death_cause_not_adjudicated",
                        f"{label} animal unit {row['unit_id']} in arm {arm_id} early death lacks direct cause adjudication.",
                    )
            arm_row = arm_rows.get(arm_id)
            if arm_row is None:
                continue
            if any(arm_row[field] is None for field in D6_ANIMAL_ARM_COUNTS):
                issues.add(
                    "unknown_disposition_count",
                    f"{label} animal arm {arm_id} has null ITT counts; unknown is not zero or false.",
                )
            tallies = {
                "enrolled": sum(row["enrolled"] is True for row in rows),
                "dosed": sum(row["dosed"] is True for row in rows),
                "surviving": sum(row["surviving"] is True for row in rows),
                "early_death": sum(row["early_death"] is True for row in rows),
                "necropsied": sum(row["necropsied"] is True for row in rows),
                "excluded": sum(row["excluded"] is True for row in rows),
            }
            if any(arm_row[field] is not None and arm_row[field] != tallies[field] for field in D6_ANIMAL_ARM_COUNTS):
                issues.add(
                    "animal_itt_accounting_mismatch",
                    f"{label} animal arm {arm_id} declared ITT counts do not reconcile with unit rows; declared { {field: arm_row[field] for field in D6_ANIMAL_ARM_COUNTS} } versus tallies {tallies}.",
                )
            if not any(arm_row[field] is None for field in D6_ANIMAL_ARM_COUNTS):
                if arm_row["enrolled"] != arm_row["surviving"] + arm_row["early_death"] + arm_row["excluded"]:
                    issues.add(
                        "animal_itt_accounting_mismatch",
                        f"{label} animal arm {arm_id} requires enrolled = surviving + early_death + excluded; one terminal disposition per animal.",
                    )
                if arm_row["dosed"] > arm_row["enrolled"]:
                    issues.add("animal_itt_accounting_mismatch", f"{label} animal arm {arm_id} requires dosed <= enrolled.")
        for arm_id in selected_arms:
            stratum_totals = {}
            stratum_pathology: dict[tuple[str, str, str, str, str], int] = {}
            for unit_id in sorted(arm_units[arm_id]):
                key = _stratum_key(units[unit_id])
                stratum_totals[key] = stratum_totals.get(key, 0) + 1
                row = unit_rows.get((unit_id, arm_id))
                if (
                    row is not None
                    and row["excluded"] is False
                    and row["necropsied"] is True
                    and units[unit_id]["provenance"]["record_kind"] == "measured"
                ):
                    stratum_pathology[key] = stratum_pathology.get(key, 0) + 1
            for key in sorted(stratum_totals):
                if stratum_pathology.get(key, 0) < 2:
                    issues.add(
                        "fewer_than_two_complete_pathology_per_stratum",
                        f"{label} animal arm {arm_id} stratum ({_stratum_label(key)}) has {stratum_pathology.get(key, 0)} non-excluded necropsied measured unit(s); at least two complete final pathology units are required.",
                    )
        required_units_by_arm = {
            arm_id: sorted(
                unit_id for unit_id in arm_units[arm_id]
                if (unit_id, arm_id) in unit_rows and unit_rows[(unit_id, arm_id)]["excluded"] is False
            )
            for arm_id in selected_arms
        }
    return required_units_by_arm


def _oncogenic_combination_and_lesion_checks(
    domain: str,
    label: str,
    document: Mapping[str, Any],
    entry: Mapping[str, Any],
    endpoints: Mapping[str, Mapping[str, Any]],
    selected_arms: Sequence[str],
    effective_roles: Sequence[str],
    role_map: Mapping[str, list[str]],
    required_units_by_arm: Mapping[str, list[str]],
    required_time_kinds: Sequence[tuple[Any, str]],
    domain_observations: Sequence[Mapping[str, Any]],
    assessments: Mapping[str, str],
    unit_rows: Mapping[tuple[str, str], Mapping[str, Any]],
    declared_lesion_ids: Sequence[str],
    declared_lesion_set: set[str],
    observation_index: _ObservationIndex,
    budget: _RequiredCombinationBudget,
    issues: _Issues,
    gaps: _Gaps,
) -> tuple[dict[str, int], dict[str, dict[str, int]]]:
    counts = {"required_combinations": 0, "complete_combinations": 0}
    for role in effective_roles:
        role_endpoints = role_map.get(role)
        if not role_endpoints:
            continue
        for arm_id in selected_arms:
            for unit_id in required_units_by_arm[arm_id]:
                for assessment_time, assessment_kind in required_time_kinds:
                    _charge_required_combination(budget, counts, domain, label)
                    matching = observation_index.match(
                        domain, role_endpoints, arm_id, unit_id, assessment_kind, assessment_time
                    )
                    direct = [item for item in matching if assessments[item["observation_id"]] == "measured_declared"]
                    nonmeasured = sorted(
                        item["observation_id"] for item in matching
                        if assessments[item["observation_id"]] != "measured_declared"
                    )
                    conflict = len({_domain_signature(item, "surveillance") for item in direct}) > 1
                    _require_domain_assessment(
                        issues, gaps, counts, direct, nonmeasured, conflict, label,
                        {"domain": domain, "role": role},
                        arm_id, unit_id, assessment_kind, assessment_time,
                        f"{label} role {role}",
                    )
    final_present_by_lesion: dict[str, dict[str, int]] = {
        lesion_id: {"present_true": 0, "present_false": 0, "unknown": 0} for lesion_id in declared_lesion_ids
    }
    for observation in domain_observations:
        if assessments[observation["observation_id"]] != "measured_declared":
            continue
        specimen_context = observation["specimen_context"]
        if specimen_context is None:
            issues.add(
                "missing_specimen_context",
                f"{label} direct observation {observation['observation_id']} must declare a direct specimen_context.",
            )
        elif specimen_context not in DIRECT_SPECIMEN_CONTEXTS:
            issues.add(
                "non_direct_specimen_context",
                f"{label} direct observation {observation['observation_id']} uses specimen_context {specimen_context}; cultured, organoid, ex-vivo, or retained-old-hair context cannot satisfy direct D6 evidence.",
            )
        else:
            _tissue_context_issues(
                issues, label, observation, document["target_tissue"]["tissue_kind"],
                role=endpoints[observation["endpoint_id"]]["role"],
            )
        findings = observation.get("surveillance_findings")
        if findings is None:
            issues.add("missing_lesion_assessment", f"{label} direct observation {observation['observation_id']} lacks surveillance findings.")
            continue
        observed_ids = set(findings)
        if observed_ids != declared_lesion_set:
            missing = sorted(declared_lesion_set - observed_ids)
            extra = sorted(observed_ids - declared_lesion_set)
            issues.add(
                "missing_lesion_assessment",
                f"{label} direct observation {observation['observation_id']} must reconcile every declared lesion definition; missing: {', '.join(missing) or 'none'}; unknown: {', '.join(extra) or 'none'}.",
            )
        for lesion_id in sorted(observed_ids & declared_lesion_set):
            finding = findings[lesion_id]
            present = finding["present"]
            change_status = finding["change_status"]
            confirmation = finding["histopathologic_confirmation"]
            blinded = finding["blinded_central_review"]
            if observation["phase"] == "final":
                if blinded is not True:
                    issues.add(
                        "unblinded_histopathologic_review",
                        f"{label} final observation {observation['observation_id']} lesion {lesion_id} requires blinded/central histopathologic review regardless of whether it is called present, negative, or unknown.",
                    )
            elif confirmation == "confirmed" and blinded is not True:
                issues.add(
                    "unblinded_histopathologic_review",
                    f"{label} non-final observation {observation['observation_id']} lesion {lesion_id} with confirmed histopathology requires blinded/central review.",
                )
            if present is None or change_status == "unknown":
                issues.add(
                    "unknown_lesion_outcome",
                    f"{label} observation {observation['observation_id']} lesion {lesion_id} has unknown present/change status; unknown blocks.",
                )
                if observation["phase"] == "final":
                    final_present_by_lesion[lesion_id]["unknown"] += 1
                continue
            if observation["phase"] == "baseline":
                expected_change = "pre_existing" if present else "absent"
                if change_status != expected_change:
                    issues.add(
                        "baseline_lesion_status_invalid",
                        f"{label} baseline observation {observation['observation_id']} lesion {lesion_id} present={present} requires change_status {expected_change}.",
                    )
                if present and confirmation != "confirmed":
                    issues.add(
                        "histopathologic_confirmation_missing_or_unknown",
                        f"{label} baseline observation {observation['observation_id']} lesion {lesion_id} present=true requires confirmed direct histopathology; declared {confirmation}.",
                    )
                if not present and confirmation != "not_applicable":
                    issues.add(
                        "histopath_confirmation_inconsistent",
                        f"{label} baseline observation {observation['observation_id']} lesion {lesion_id} present=false requires histopathologic_confirmation not_applicable.",
                    )
            else:
                if present:
                    final_present_by_lesion[lesion_id]["present_true"] += 1
                else:
                    final_present_by_lesion[lesion_id]["present_false"] += 1
                if present:
                    if change_status not in ("pre_existing", "new_or_changed"):
                        issues.add(
                            "final_lesion_change_status_invalid",
                            f"{label} final observation {observation['observation_id']} lesion {lesion_id} present=true requires pre_existing or new_or_changed change_status.",
                        )
                    if confirmation != "confirmed":
                        issues.add(
                            "histopathologic_confirmation_missing_or_unknown",
                            f"{label} final observation {observation['observation_id']} lesion {lesion_id} present=true requires confirmed direct histopathology; declared {confirmation}.",
                        )
                else:
                    if change_status == "absent":
                        pass
                    elif change_status in ("pre_existing", "new_or_changed"):
                        issues.add(
                            "suspicious_lesion_treated_as_negative",
                            f"{label} final observation {observation['observation_id']} lesion {lesion_id} is suspicious/changed ({change_status}) but was called present=false; histopathologic confirmation is required.",
                        )
                        issues.add(
                            "final_lesion_change_status_invalid",
                            f"{label} final observation {observation['observation_id']} lesion {lesion_id} present=false requires change_status absent.",
                        )
                    else:
                        issues.add(
                            "final_lesion_change_status_invalid",
                            f"{label} final observation {observation['observation_id']} lesion {lesion_id} present=false requires change_status absent.",
                        )
                    if confirmation != "not_applicable":
                        issues.add(
                            "histopath_confirmation_inconsistent",
                            f"{label} final observation {observation['observation_id']} lesion {lesion_id} present=false requires histopathologic_confirmation not_applicable.",
                        )
            row = unit_rows.get((observation["unit_id"], observation["arm_id"]))
            if row is not None and observation["phase"] == "final" and row["target_relevant_neoplasia"] is not None:
                any_present = any(finding_item["present"] is True for finding_item in findings.values())
                if row["target_relevant_neoplasia"] != any_present:
                    issues.add(
                        "target_neoplasia_accounting_mismatch",
                        f"{label} final observation {observation['observation_id']} target_relevant_neoplasia must reconcile with observed lesion presence for unit {observation['unit_id']}.",
                    )
    return counts, final_present_by_lesion


def _oncogenic_hazard_control_checks(
    label: str,
    entry: Mapping[str, Any],
    human: bool,
    metadata: Mapping[str, Any],
    arms: Mapping[str, Mapping[str, Any]],
    arm_units: Mapping[str, list[str]],
    arm_rows: Mapping[str, Mapping[str, Any]],
    unit_rows: Mapping[tuple[str, str], Mapping[str, Any]],
    units: Mapping[str, Mapping[str, Any]],
    definitions: Sequence[Mapping[str, Any]],
    role_map: Mapping[str, list[str]],
    domain_observations: Sequence[Mapping[str, Any]],
    assessments: Mapping[str, str],
    issues: _Issues,
) -> tuple[list[str], list[dict[str, Any]]]:
    hazard_control_arm_ids = sorted([
        arm_id for arm_id in entry["comparator_arm_ids"]
        if arms[arm_id]["control_class"] == "positive_hazard_reference"
    ])
    hazard_assessments = {
        item["arm_id"]: item for item in entry.get("hazard_control_assessments", [])
    }
    hazard_outcome_summary: list[dict[str, Any]] = []
    proper_hazard_endpoint_ids = set(role_map.get("direct_organ_histopathology", []))
    proper_hazard_assay_ids = {
        observation["assay_id"]
        for observation in domain_observations
        if observation["endpoint_id"] in proper_hazard_endpoint_ids
    }
    if not human:
        triggered_hazard_modalities = [
            modality for modality in D6_HAZARD_TRIGGER_MODALITIES if metadata[modality] is True
        ]
        for arm_id in sorted(set(hazard_assessments) - set(hazard_control_arm_ids)):
            issues.add(
                "unexpected_hazard_control_assessment",
                f"{label} hazard control assessment references arm {arm_id}, which is not a selected positive_hazard_reference comparator.",
            )
        lesion_kind_by_id = {definition["lesion_id"]: definition["lesion_kind"] for definition in definitions}
        for arm_id in hazard_control_arm_ids:
            arm = arms[arm_id]
            assessment = hazard_assessments.get(arm_id)
            if assessment is None:
                issues.add(
                    "missing_hazard_control_assessment",
                    f"{label} selected positive_hazard_reference arm {arm_id} requires an explicit hazard kind/modality/status assessment.",
                )
                continue
            if (
                assessment["hazard_kind"] != arm["comparator_kind"]
                or assessment["hazard_kind"] not in D6_ALLOWED_HAZARD_KINDS
            ):
                issues.add(
                    "hazard_kind_mismatch",
                    f"{label} hazard arm {arm_id} comparator_kind {arm['comparator_kind']} disagrees with declared hazard_kind {assessment['hazard_kind']}.",
                )
            if arm["matched_to_treated"] is not True:
                issues.add(
                    "hazard_control_not_matched",
                    f"{label} positive_hazard_reference arm {arm_id} must be matched_to_treated true for matched stratum coverage.",
                )
            declared_modalities = set(assessment["applicable_modalities"])
            if triggered_hazard_modalities:
                if not declared_modalities or not declared_modalities <= set(triggered_hazard_modalities):
                    issues.add(
                        "hazard_modality_mismatch",
                        f"{label} hazard arm {arm_id} applicable_modalities {sorted(declared_modalities)} must be a nonempty subset of triggered intervention modalities {sorted(triggered_hazard_modalities)}.",
                    )
            if assessment["reference_status"] != "informative_positive":
                issues.add(
                    "hazard_reference_not_informative",
                    f"{label} hazard arm {arm_id} reference_status {assessment['reference_status']} is not an informative positive sensitivity reference.",
                )
            expected_kinds = set(assessment["expected_lesion_kinds"])
            if not expected_kinds:
                issues.add(
                    "hazard_expected_lesion_not_declared",
                    f"{label} hazard arm {arm_id} must declare expected_lesion_kinds for sensitivity confirmation.",
                )
            if assessment["expected_lesion_confirmed"] is not True:
                issues.add(
                    "hazard_expected_lesion_not_confirmed",
                    f"{label} hazard arm {arm_id} expected_lesion_confirmed must be true; hollow or informative-false hazard labels cannot pass.",
                )
            hazard_unit_ids = sorted(
                unit_id for unit_id in arm_units[arm_id]
                if (unit_id, arm_id) in unit_rows and unit_rows[(unit_id, arm_id)]["excluded"] is False
            )
            if assessment["hazard_kind"] == "hazard_control":
                arm_row = arm_rows.get(arm_id)
                non_excluded_rows = [unit_rows[(unit_id, arm_id)] for unit_id in hazard_unit_ids]
                if (
                    arm_row is None
                    or arm_row["dosed"] is None
                    or arm_row["dosed"] <= 0
                    or not non_excluded_rows
                    or any(row["dosed"] is not True for row in non_excluded_rows)
                ):
                    issues.add(
                        "hazard_control_not_dosed",
                        f"{label} hazard_control arm {arm_id} requires a positive arm dosed count and dosed=true for every non-excluded hazard unit consistent with ITT; zero-dosed or undosed hazard controls cannot substitute for a positive hazard reference.",
                    )
            if not hazard_unit_ids:
                issues.add(
                    "hazard_final_pathology_missing",
                    f"{label} hazard arm {arm_id} has no non-excluded units with final pathology.",
                )
            hazard_final_observations = [
                observation for observation in domain_observations
                if observation["arm_id"] == arm_id
                and observation["unit_id"] in hazard_unit_ids
                and observation["phase"] == "final"
                and assessments[observation["observation_id"]] == "measured_declared"
                and observation["endpoint_id"] in proper_hazard_endpoint_ids
                and observation["assay_id"] in proper_hazard_assay_ids
            ]
            final_units = {observation["unit_id"] for observation in hazard_final_observations}
            missing_final_units = sorted(set(hazard_unit_ids) - final_units)
            if missing_final_units:
                issues.add(
                    "hazard_final_pathology_missing",
                    f"{label} hazard arm {arm_id} lacks direct final pathology observations for non-excluded hazard units {', '.join(missing_final_units)}.",
                )
            confirmed_expected_in_pathology = False
            hazard_findings: list[dict[str, Any]] = []
            for observation in hazard_final_observations:
                findings = observation.get("surveillance_findings") or {}
                for lesion_id in sorted(findings):
                    finding = findings[lesion_id]
                    lesion_kind = lesion_kind_by_id.get(lesion_id)
                    hazard_findings.append({
                        "unit_id": observation["unit_id"],
                        "lesion_id": lesion_id,
                        "lesion_kind": lesion_kind,
                        "present": finding["present"],
                        "change_status": finding["change_status"],
                        "histopathologic_confirmation": finding["histopathologic_confirmation"],
                        "blinded_central_review": finding["blinded_central_review"],
                    })
                    if (
                        finding["present"] is True
                        and finding["histopathologic_confirmation"] == "confirmed"
                        and finding["blinded_central_review"] is True
                        and lesion_kind in expected_kinds
                    ):
                        confirmed_expected_in_pathology = True
            if expected_kinds and not confirmed_expected_in_pathology:
                issues.add(
                    "hazard_expected_lesion_not_confirmed",
                    f"{label} hazard arm {arm_id} expected lesion kinds {sorted(expected_kinds)} are not confirmed present in direct blinded final pathology.",
                )
            hazard_outcome_summary.append({
                "arm_id": arm_id,
                "hazard_kind": assessment["hazard_kind"],
                "applicable_modalities": sorted(declared_modalities),
                "reference_status": assessment["reference_status"],
                "expected_lesion_kinds": sorted(expected_kinds),
                "expected_lesion_confirmed_flag": assessment["expected_lesion_confirmed"],
                "expected_lesion_confirmed_in_pathology": confirmed_expected_in_pathology,
                "hazard_final_pathology_unit_ids": sorted(final_units),
                "hazard_final_findings": hazard_findings,
            })
        treated_strata = sorted({
            _stratum_key(units[unit_id])
            for arm_id in entry["treated_arm_ids"]
            for unit_id in arm_units[arm_id]
        })
        for modality in triggered_hazard_modalities:
            for stratum in treated_strata:
                covering = []
                for arm_id in hazard_control_arm_ids:
                    assessment = hazard_assessments.get(arm_id)
                    if assessment is None or modality not in assessment["applicable_modalities"]:
                        continue
                    if arms[arm_id]["matched_to_treated"] is not True:
                        continue
                    if any(_stratum_key(units[unit_id]) == stratum for unit_id in arm_units[arm_id]):
                        covering.append(arm_id)
                if not covering:
                    issues.add(
                        "missing_required_hazard_control",
                        f"{label} triggered modality {modality} treated stratum ({_stratum_label(stratum)}) lacks a matched positive_hazard_reference/hazard-control arm; non-dosed comparator and hazard arms cannot substitute for each other.",
                    )
    return hazard_control_arm_ids, hazard_outcome_summary


def _oncogenic_gate(
    root_kind: str,
    document: Mapping[str, Any],
    registries: Mapping[str, Any],
    observations: Sequence[Mapping[str, Any]],
    assessments: Mapping[str, str],
    qc_records: Sequence[Mapping[str, Any]],
    unit_accounting: Mapping[str, Any],
    observation_index: _ObservationIndex,
    budget: _RequiredCombinationBudget,
) -> tuple[dict[str, Any], dict[str, Any]]:
    domain = ONCOGENIC_DOMAIN
    label = domain
    entry = document["evidence_ledger"]["oncogenic_outcomes"]
    model_class = document["model_class"]
    human = model_class == "human"
    metadata = document["intervention_metadata"]
    issues = _Issues()
    gaps = _Gaps()
    _add_base_issues(issues, entry, label, root_kind)
    arms, arm_units = _arm_maps(registries)
    units = {item["unit_id"]: item for item in registries["independent_units"]}
    endpoints = {item["endpoint_id"]: item for item in registries["endpoints"]}
    assays = {item["assay_id"]: item for item in registries["assays"]}
    setup = _oncogenic_setup_and_schedule_checks(
        document, registries, entry, domain, label, human, arms, arm_units, units, endpoints,
        unit_accounting, observation_index, assessments, issues,
    )
    required_roles = setup["required_roles"]
    required_endpoints = setup["required_endpoints"]
    role_map = setup["role_map"]
    effective_roles = setup["effective_roles"]
    follow_up = setup["follow_up"]
    schedule = setup["schedule"]
    required_time_kinds = setup["required_time_kinds"]
    domain_observations = setup["domain_observations"]
    observation_statuses = setup["observation_statuses"]
    exposure = setup["exposure"]
    required_lesion_kinds = setup["required_lesion_kinds"]
    definitions = setup["definitions"]
    declared_lesion_ids = setup["declared_lesion_ids"]
    declared_lesion_set = setup["declared_lesion_set"]
    details = setup["details"]
    selected_arms = setup["selected_arms"]
    unit_rows = setup["unit_rows"]
    allocated_pairs = setup["allocated_pairs"]
    arm_rows = setup["arm_rows"]
    required_units_by_arm = _oncogenic_unit_surveillance_checks(
        human, label, selected_arms, arm_units, unit_rows, arm_rows, allocated_pairs, units, issues,
    )
    counts, final_present_by_lesion = _oncogenic_combination_and_lesion_checks(
        domain, label, document, entry, endpoints, selected_arms, effective_roles, role_map, required_units_by_arm,
        required_time_kinds, domain_observations, assessments, unit_rows, declared_lesion_ids,
        declared_lesion_set, observation_index, budget, issues, gaps,
    )
    hazard_control_arm_ids, hazard_outcome_summary = _oncogenic_hazard_control_checks(
        label, entry, human, metadata, arms, arm_units, arm_rows, unit_rows, units, definitions,
        role_map, domain_observations, assessments, issues,
    )
    for arm_id in selected_arms:
        for unit_id in sorted(arm_units[arm_id]):
            row = unit_rows.get((unit_id, arm_id))
            if row is None:
                continue
            for field in ("serious_adverse_event", "target_relevant_neoplasia"):
                if row[field] is None:
                    issues.add(
                        "unknown_serious_adverse_event",
                        f"{label} unit {unit_id} in arm {arm_id} has unknown {field}; unknown blocks.",
                    )
    relevant_endpoint_set = set(required_endpoints)
    relevant_assays = sorted({
        observation["assay_id"] for observation in domain_observations
        if observation["endpoint_id"] in relevant_endpoint_set
    })
    if not relevant_assays:
        issues.add("no_required_assay_linked_observations", f"{label} has no observations linked to its required endpoints and assays.")
    qc_components = list(D6_HUMAN_QC_COMPONENTS if human else D6_ANIMAL_QC_COMPONENTS)
    qc_statuses: list[str] = []
    _domain_component_qc_issues(
        issues, label, domain, "d6", relevant_assays, qc_records, assays, qc_statuses, qc_components
    )
    statuses = list(observation_statuses)
    statuses.extend(unit_accounting["statuses"])
    statuses.extend(qc_statuses)
    arm_records, unique_unit_count = _arm_accounting(entry, registries)
    strata, metadata_complete = _visible_color_stratification(entry, registries)
    summary = {
        "domain": domain,
        "implementation_status": "oncogenic_outcomes_native_gate_implemented",
        "design_branch": "human_cohort_or_paired" if human else "animal_itt_pathology",
        "model_class": model_class,
        "required_role_ids": sorted(required_roles),
        "effective_role_ids": effective_roles,
        "required_lesion_kinds": sorted(required_lesion_kinds),
        "lesion_definitions": copy.deepcopy(definitions),
        "surveillance_details": copy.deepcopy(details),
        "arm_accounting": copy.deepcopy(entry["arm_accounting"]),
        "unit_disposition_rows": copy.deepcopy(entry["units"]),
        "final_lesion_presence_counts": final_present_by_lesion,
        "exposure_duration_time_units": exposure,
        "follow_up_duration_time_units": follow_up,
        "schedule": copy.deepcopy(schedule),
        "independent_unit_count": unique_unit_count,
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
        "global_totals_descriptive_only": True,
        "cohort_stratification": {
            "unit_metadata_complete": metadata_complete,
            "global_totals_are_descriptive_only": True,
            "gate_basis": "per_stratum_matched_measured_oncogenic_outcome_denominators",
            "matched_fields": ["sex", "genetic_background_id", "age_cohort_class", "baseline_pigmentation_class", "site_id"],
            "fixed_scope_fields": ["species_id", "model_class", "target_tissue_kind", "target_site_id"],
            "stratum_count": len(strata),
            "strata": strata,
        },
        "required_assay_ids": relevant_assays,
        "required_qc_components": qc_components,
        "qc_record_count": len(qc_records),
        "exam_negativity_is_not_oncogenic_safety": True,
        "oncogenic_safety_proof_claimed": False,
        "synthetic_complete_fixture_implies_real_safety": False,
        **gaps.payload(),
    }
    if hazard_control_arm_ids or "hazard_control_assessments" in entry:
        summary["hazard_control_arm_ids"] = hazard_control_arm_ids
        summary["hazard_control_assessments"] = copy.deepcopy(entry.get("hazard_control_assessments", []))
        summary["hazard_control_outcomes"] = hazard_outcome_summary
    gate = _make_gate(domain, entry, label, root_kind, issues, statuses)
    return gate, summary


def _d7_required_roles(document: Mapping[str, Any], registries: Mapping[str, Any], ledger: Mapping[str, Any]) -> tuple[set[str], bool]:
    endpoints = {item["endpoint_id"]: item for item in registries["endpoints"]}
    tissue_kind = document["target_tissue"]["tissue_kind"]
    metadata = document["intervention_metadata"]
    roles = {VISIBLE_COLOR_ROLE_BY_TISSUE[tissue_kind], *D2_CORE_ROLES}
    if tissue_kind == "iris_eye" or ledger["melanocyte_and_melanin_state"]["old_new_claim_made"]:
        roles.add(D2_OLD_NEW_ROLE)
    if metadata["cell_delivery"] or metadata["pluripotent_or_reprogramming_derived"]:
        roles.add(D2_LINEAGE_ROLE)
    for endpoint_id in ledger["tissue_specific_function"]["required_endpoint_ids"]:
        role = endpoints[endpoint_id]["role"]
        if role in DOMAIN_DIRECT_ROLES[TISSUE_FUNCTION_DOMAIN]:
            roles.add(role)
    roles.update(_d5_selected_roles(tissue_kind, ledger["tissue_specific_function"]["subgate_details"]))
    roles.update(D3_CORE_ROLES)
    if ledger["clonal_spatial_distribution"]["clonal_applicability"]:
        roles.add(D3_CLONE_PARTITION_ROLE)
    for endpoint_id in ledger["clonal_spatial_distribution"]["required_endpoint_ids"]:
        role = endpoints[endpoint_id]["role"]
        if role in DOMAIN_DIRECT_ROLES[CLONAL_DOMAIN]:
            roles.add(role)
    d4_required, _triggered = _d4_required_roles(document, ledger["genomic_chromatin_safety"])
    roles.update(d4_required)
    for endpoint_id in ledger["genomic_chromatin_safety"]["required_endpoint_ids"]:
        role = endpoints[endpoint_id]["role"]
        if role in DOMAIN_DIRECT_ROLES[GENOMIC_DOMAIN]:
            roles.add(role)
    return roles, True


def _d7_primary_horizon(ledger: Mapping[str, Any]) -> float:
    return max(
        ledger[DOMAIN_LEDGER_KEYS[domain]]["schedule"]["final_required_horizon"]
        for domain in (
            VISIBLE_COLOR_DOMAIN,
            MELANOCYTE_DOMAIN,
            CLONAL_DOMAIN,
            GENOMIC_DOMAIN,
            TISSUE_FUNCTION_DOMAIN,
        )
    )


def _durability_withdrawal_and_schedule_checks(
    domain: str,
    label: str,
    document: Mapping[str, Any],
    registries: Mapping[str, Any],
    observations: Sequence[Mapping[str, Any]],
    assessments: Mapping[str, str],
    unit_accounting: Mapping[str, Any],
    observation_index: _ObservationIndex,
    ledger: Mapping[str, Any],
    entry: Mapping[str, Any],
    withdrawal: Mapping[str, Any],
    arms: Mapping[str, Mapping[str, Any]],
    arm_units: Mapping[str, list[str]],
    units: Mapping[str, Mapping[str, Any]],
    endpoints: Mapping[str, Mapping[str, Any]],
    issues: _Issues,
) -> dict[str, Any]:
    _design_issues(issues, entry, arm_units, label)
    _negative_comparator_issues(issues, entry, registries, label)
    issues.extend(unit_accounting["issues"])
    if not withdrawal["applicable"]:
        issues.add("withdrawal_not_applicable", f"{label} requires intervention_metadata.withdrawal.applicable true.")
    withdrawal_start = withdrawal["withdrawal_start_time"]
    last_administration = withdrawal["last_administration_time"]
    if withdrawal_start is None:
        issues.add("withdrawal_start_missing", f"{label} requires intervention_metadata.withdrawal.withdrawal_start_time.")
    if last_administration is None:
        issues.add("last_administration_missing", f"{label} requires intervention_metadata.withdrawal.last_administration_time.")
    if withdrawal_start is not None and last_administration is not None and withdrawal_start != last_administration:
        issues.add(
            "withdrawal_start_not_last_administration",
            f"{label} withdrawal_start_time {withdrawal_start} must equal last_administration_time {last_administration}.",
        )
    if withdrawal["maintenance_after_withdrawal"]:
        issues.add(
            "maintenance_after_withdrawal",
            f"{label} declares active maintenance after withdrawal; continuous treatment cannot pass as durability.",
        )
    clonal_evidence = _clonal_evidence_present(registries, observations)
    selected_arms = sorted(set(entry["treated_arm_ids"] + entry["comparator_arm_ids"]))
    withdrawal_controls = [
        arm_id for arm_id in entry["comparator_arm_ids"]
        if arms[arm_id]["control_class"] == "negative_control"
        and arms[arm_id]["matched_to_treated"] is True
        and arms[arm_id]["comparator_kind"] in WITHDRAWAL_CONTROL_KINDS
    ]
    if not withdrawal_controls:
        issues.add(
            "missing_matched_withdrawal_control",
            f"{label} requires a stratum-matched negative withdrawal/mock-withdrawal/vehicle-withdrawal/sham-withdrawal control; an active comparator or hazard reference cannot substitute.",
        )
    selected_arm_strata = sorted({
        _stratum_key(units[unit_id])
        for arm_id in selected_arms
        for unit_id in arm_units[arm_id]
    })
    for stratum in selected_arm_strata:
        covering = [
            arm_id for arm_id in withdrawal_controls
            if any(_stratum_key(units[unit_id]) == stratum for unit_id in arm_units[arm_id])
        ]
        if not covering:
            issues.add(
                "missing_matched_withdrawal_control_for_stratum",
                f"{label} stratum ({_stratum_label(stratum)}) lacks a matched negative withdrawal/mock-withdrawal/vehicle/vector control arm; union coverage from another stratum cannot substitute.",
            )
    control_details = entry["withdrawal_control"]
    if not control_details["off_active_treatment_during_durability"]:
        issues.add(
            "withdrawal_control_not_off_active_treatment",
            f"{label} matched withdrawal control must also be off active treatment during durability.",
        )
    if not control_details["same_schedule_as_treated"]:
        issues.add(
            "withdrawal_control_schedule_mismatch",
            f"{label} matched withdrawal control must use the same post-withdrawal schedule as treated arms.",
        )
    if not control_details["control_matches_intervention"]:
        issues.add(
            "withdrawal_control_does_not_match_intervention",
            f"{label} matched withdrawal control must explicitly match the declared intervention modality with an applicability rationale.",
        )
    required_roles, d4_needed = _d7_required_roles(document, registries, ledger)
    required_endpoints = list(entry["required_endpoint_ids"])
    role_map, effective_roles = _role_endpoint_map(required_endpoints, endpoints, domain, required_roles, label, issues)
    if not required_endpoints:
        issues.add("missing_required_endpoints", f"{label} has no required native durability endpoint identities.")
    if not entry["endpoint_prespecified"]:
        issues.add("endpoint_not_prespecified", f"{label} endpoint identity is not prespecified.")
    family_codes = {
        VISIBLE_COLOR_DOMAIN: "d1_visible_color",
        MELANOCYTE_DOMAIN: "d2_melanocyte_melanin",
        CLONAL_DOMAIN: "d3_clonal_spatial",
        GENOMIC_DOMAIN: "d4_genomic_chromatin",  # SECRETS-GUARD-IGNORE: schema vocabulary
        TISSUE_FUNCTION_DOMAIN: "d5_tissue_function",
    }
    for role in sorted(required_roles - set(role_map)):
        primary_domain = ROLE_PRIMARY_DOMAIN.get(role)
        if primary_domain in family_codes:
            issues.add(
                f"missing_{family_codes[primary_domain]}_durability_role",
                f"{label} lacks a required post-withdrawal endpoint for {primary_domain} role {role}.",
            )
    required_primary_endpoints: list[str] = []
    for primary_domain in (VISIBLE_COLOR_DOMAIN, MELANOCYTE_DOMAIN, TISSUE_FUNCTION_DOMAIN):
        for endpoint_id in ledger[DOMAIN_LEDGER_KEYS[primary_domain]]["required_endpoint_ids"]:
            if endpoints[endpoint_id]["role"] in DOMAIN_DIRECT_ROLES[primary_domain]:
                required_primary_endpoints.append(endpoint_id)
    for endpoint_id in ledger["clonal_spatial_distribution"]["required_endpoint_ids"]:
        if endpoints[endpoint_id]["role"] in DOMAIN_DIRECT_ROLES[CLONAL_DOMAIN]:
            required_primary_endpoints.append(endpoint_id)
    for endpoint_id in ledger["genomic_chromatin_safety"]["required_endpoint_ids"]:
        if endpoints[endpoint_id]["role"] in DOMAIN_DIRECT_ROLES[GENOMIC_DOMAIN]:
            required_primary_endpoints.append(endpoint_id)
    d7_endpoint_by_primary: dict[str, str] = {}
    for endpoint_id in required_endpoints:
        endpoint = endpoints[endpoint_id]
        primary_endpoint_id = endpoint.get("primary_endpoint_id")
        if (
            primary_endpoint_id is None
            or primary_endpoint_id not in endpoints
            or endpoints[primary_endpoint_id]["domain"] == DURABILITY_DOMAIN
            or endpoints[primary_endpoint_id]["role"] != endpoint["role"]
        ):
            issues.add(
                "durability_primary_endpoint_mismatch",
                f"{label} post-withdrawal endpoint {endpoint_id} must reference a primary D1-D5 endpoint {primary_endpoint_id} with the same role {endpoint['role']}.",
            )
            continue
        primary_endpoint = endpoints[primary_endpoint_id]
        if primary_endpoint["site_id"] != endpoint["site_id"]:
            issues.add(
                "d7_site_mismatch",
                f"{label} post-withdrawal endpoint {endpoint_id} site differs from primary endpoint {primary_endpoint_id} site.",
            )
        if primary_endpoint_id in d7_endpoint_by_primary:
            issues.add(
                "duplicate_durability_primary_endpoint",
                f"{label} multiple post-withdrawal endpoints reference primary endpoint {primary_endpoint_id}.",
            )
        else:
            d7_endpoint_by_primary[primary_endpoint_id] = endpoint_id
    for primary_endpoint_id in sorted(set(required_primary_endpoints)):
        if primary_endpoint_id not in d7_endpoint_by_primary:
            issues.add(
                "durability_primary_endpoint_missing",
                f"{label} lacks a post-withdrawal endpoint repeating primary endpoint {primary_endpoint_id}.",
            )
    primary_horizon = _d7_primary_horizon(ledger)
    primary_horizon_decimal = _exact_native_decimal(primary_horizon)
    withdrawal_start_decimal = (
        _exact_native_decimal(withdrawal_start) if withdrawal_start is not None else None
    )
    schedule = entry["schedule"]
    schedule_assessments = schedule["required_assessments"]
    horizon = schedule["final_required_horizon"]
    horizon_decimal = _exact_native_decimal(horizon)
    follow_up = entry["follow_up_duration_time_units"]
    washout = entry["washout_duration_time_units"]
    scheduled_times = sorted({item["time"] for item in schedule_assessments})
    if follow_up is None or follow_up <= 0:
        issues.add("missing_follow_up_duration", f"{label} requires a positive declared follow-up horizon.")
    if not schedule["prespecified"]:
        issues.add("schedule_not_prespecified", f"{label} post-withdrawal schedule is not prespecified.")
    if not schedule_assessments:
        issues.add("empty_required_schedule", f"{label} has no prespecified post-withdrawal assessments.")
    if len(scheduled_times) < 2:
        issues.add(
            "fewer_than_two_post_withdrawal_times",
            f"{label} requires at least two distinct post-withdrawal assessment times; a single final time cannot stand for durability.",
        )
    if not scheduled_times or horizon != max(scheduled_times):
        issues.add(
            "d7_final_horizon_not_max_scheduled",
            f"{label} durability final horizon {horizon} must equal the maximum scheduled post-withdrawal time {max(scheduled_times) if scheduled_times else 'none'}.",
        )
    if follow_up is not None and horizon != follow_up:
        issues.add(
            "d7_final_horizon_follow_up_mismatch",
            f"{label} follow_up_duration_time_units {follow_up} must equal the D7 final required horizon {horizon}.",
        )
    if any(_exact_native_decimal(item["time"]) > horizon_decimal for item in schedule_assessments):
        issues.add("d7_schedule_after_final_horizon", f"{label} one or more post-withdrawal assessments occur after the final horizon.")
    if washout is None:
        issues.add("missing_washout_duration", f"{label} requires a declared positive washout_duration_time_units.")
    if washout is not None and washout <= 0:
        issues.add("nonpositive_washout_duration", f"{label} washout_duration_time_units must be positive; declared {washout}.")
    washout_start_decimal = _exact_native_decimal_sum(
        primary_horizon, washout if washout is not None else 0.0
    )
    washout_start, washout_start_exact = _exact_native_json_number(washout_start_decimal)
    if washout is not None and not washout_start_exact:
        issues.add(
            "washout_time_not_exactly_representable",
            f"{label} exact nonintegral washout completion {washout_start_decimal} cannot be represented exactly by the JSON numeric value used for scheduling; refusing a rounded ordering.",
        )
    if washout is not None and washout_start_decimal <= primary_horizon_decimal:
        issues.add(
            "washout_not_after_primary_followup",
            f"{label} washout must complete strictly after the maximum applicable primary final follow-up {primary_horizon}.",
        )
    if (
        withdrawal_start_decimal is not None
        and washout is not None
        and washout_start_decimal <= withdrawal_start_decimal
    ):
        issues.add(
            "washout_not_after_withdrawal_start",
            f"{label} washout must complete strictly after withdrawal_start_time/last_administration_time {withdrawal_start}; declared completion is {washout_start_decimal}.",
        )
    for time in scheduled_times:
        time_decimal = _exact_native_decimal(time)
        if time_decimal <= primary_horizon_decimal:
            issues.add(
                "post_withdrawal_reuses_primary_final_time",
                f"{label} post-withdrawal time {time} is not after the maximum primary final follow-up {primary_horizon}; primary final observations cannot be reused.",
            )
        if washout is not None and time_decimal < washout_start_decimal:
            issues.add(
                "post_withdrawal_before_washout",
                f"{label} post-withdrawal assessment time {time} precedes washout completion {washout_start_decimal}.",
            )
        if withdrawal_start_decimal is not None and time_decimal <= withdrawal_start_decimal:
            issues.add(
                "post_withdrawal_before_withdrawal_start",
                f"{label} post-withdrawal time {time} is not after withdrawal_start_time {withdrawal_start}.",
            )
    domain_observations = observation_index.ordered(domain)
    observation_statuses = []
    for observation in domain_observations:
        status = assessments[observation["observation_id"]]
        observation_statuses.append(status)
        if status != "measured_declared":
            issues.add(
                "nonmeasured_observation",
                f"{label} observation {observation['observation_id']} is {status}; post-withdrawal evidence must be direct measured.",
            )
        observation_time_decimal = _exact_native_decimal(observation["time"])
        if washout is not None and observation_time_decimal < washout_start_decimal:
            issues.add(
                "post_withdrawal_before_washout",
                f"{label} observation {observation['observation_id']} occurs before washout completion {washout_start_decimal}.",
            )
        if observation_time_decimal <= primary_horizon_decimal:
            issues.add(
                "post_withdrawal_reuses_primary_final_time",
                f"{label} observation {observation['observation_id']} occurs at or before the maximum primary final follow-up {primary_horizon}.",
            )
        if observation_time_decimal > horizon_decimal:
            issues.add(
                "d7_observation_after_final_horizon",
                f"{label} observation {observation['observation_id']} occurs after the D7 final horizon {horizon}.",
            )
        if observation["time"] not in scheduled_times:
            issues.add(
                "d7_unscheduled_observation_time",
                f"{label} observation {observation['observation_id']} at time {observation['time']} is not declared in the post-withdrawal schedule.",
            )
    return {
        "clonal_evidence": clonal_evidence,
        "selected_arms": selected_arms,
        "withdrawal_controls": withdrawal_controls,
        "control_details": control_details,
        "required_roles": required_roles,
        "d4_needed": d4_needed,
        "required_endpoints": required_endpoints,
        "effective_roles": effective_roles,
        "primary_horizon": primary_horizon,
        "schedule": schedule,
        "horizon": horizon,
        "follow_up": follow_up,
        "washout": washout,
        "washout_start": washout_start,
        "scheduled_times": scheduled_times,
        "domain_observations": domain_observations,
        "observation_statuses": observation_statuses,
    }


def _durability_primary_final_conflict(primary_observations: Sequence[Mapping[str, Any]], role: str) -> bool:
    if len(primary_observations) <= 1:
        return False
    method_signatures = {
        (
            item["assay_id"],
            item["site_id"],
            item["compartment_id"],
            item["native_unit"],
            (item.get("clone_partition") or {}).get("lod_unit") if item.get("clone_partition") else None,
        )
        for item in primary_observations
    }
    if len(method_signatures) > 1:
        return True
    if role in VISIBLE_COLOR_ROLES:
        return len({_color_signature(item) for item in primary_observations}) > 1
    if role == D3_CLONE_PARTITION_ROLE:
        return len({_domain_signature(item, "clone_partition") for item in primary_observations}) > 1
    if role == D3_SPATIAL_COVERAGE_ROLE:
        by_region: dict[str | None, set[tuple[Any, ...]]] = {}
        for item in primary_observations:
            by_region.setdefault(item["region_id"], set()).add(_domain_signature(item))
        return any(len(signatures) > 1 for signatures in by_region.values())
    return len({_domain_signature(item) for item in primary_observations}) > 1


def _durability_attrition_and_pairing_checks(
    domain: str,
    label: str,
    entry: Mapping[str, Any],
    ledger: Mapping[str, Any],
    selected_arms: Sequence[str],
    arm_units: Mapping[str, list[str]],
    units: Mapping[str, Mapping[str, Any]],
    endpoints: Mapping[str, Mapping[str, Any]],
    observations: Sequence[Mapping[str, Any]],
    domain_observations: Sequence[Mapping[str, Any]],
    assessments: Mapping[str, str],
    required_endpoints: Sequence[str],
    issues: _Issues,
) -> dict[str, Any]:
    attrition = entry["attrition_accounting"]
    outcome_definitions = entry["outcome_definitions"]
    if not outcome_definitions["prespecified"]:
        issues.add(
            "outcome_definitions_not_prespecified",
            f"{label} requires prespecified nonresponse, rebound, and loss-of-effect definitions.",
        )
    arm_rows = {row["arm_id"]: row for row in attrition["arms"]}
    unit_rows = {(row["unit_id"], row["arm_id"]): row for row in attrition["units"]}
    allocated_pairs = {(unit_id, arm_id) for arm_id in selected_arms for unit_id in arm_units[arm_id]}
    for unit_id, arm_id in sorted(allocated_pairs - set(unit_rows)):
        issues.add("missing_d7_unit_row", f"{label} lacks attrition accounting for allocated unit {unit_id} in arm {arm_id}.")
    for unit_id, arm_id in sorted(set(unit_rows) - allocated_pairs):
        issues.add("unexpected_d7_unit_row", f"{label} has attrition accounting for non-allocated unit {unit_id} in arm {arm_id}.")
    for arm_id in sorted(set(selected_arms) - set(arm_rows)):
        issues.add("missing_d7_arm_accounting", f"{label} lacks attrition accounting for arm {arm_id}.")
    for arm_id in sorted(set(arm_rows) - set(selected_arms)):
        issues.add("unexpected_d7_arm_accounting", f"{label} has attrition accounting for unselected arm {arm_id}.")
    for arm_id in selected_arms:
        rows = [unit_rows[pair] for pair in sorted(allocated_pairs) if pair[1] == arm_id and pair in unit_rows]
        for row in rows:
            if any(row[field] is None for field in D7_UNIT_FLAGS) or row["disposition"] is None:
                issues.add(
                    "unknown_d7_accounting",
                    f"{label} unit {row['unit_id']} in arm {arm_id} has null attrition or outcome flags; unknown is not zero or false.",
                )
                continue
            if row["enrolled"] is not True:
                issues.add("d7_disposition_mismatch", f"{label} unit {row['unit_id']} in arm {arm_id} is not enrolled.")
            expected_disposition = {
                "completer": row["completer"],
                "withdrawn": row["withdrawn"],
                "excluded": row["excluded"],
                "terminal_event": row["terminal_event"],
            }
            if sum(1 for flag in (row["completer"], row["withdrawn"], row["excluded"], row["terminal_event"]) if flag is True) != 1 or expected_disposition.get(row["disposition"]) is not True:
                issues.add(
                    "d7_disposition_mismatch",
                    f"{label} unit {row['unit_id']} in arm {arm_id} disposition {row['disposition']} does not match exactly one end-of-durability outcome flag.",
                )
            if row["nonresponse"] is True and row["rebound"] is True:
                issues.add(
                    "contradictory_nonresponse_and_rebound",
                    f"{label} unit {row['unit_id']} in arm {arm_id} cannot be both nonresponse and rebound under prespecified definitions.",
                )
            if row["nonresponse"] is True and row["loss_of_effect"] is True:
                issues.add(
                    "contradictory_nonresponse_and_loss_of_effect",
                    f"{label} unit {row['unit_id']} in arm {arm_id} cannot be both nonresponse and loss_of_effect under prespecified definitions.",
                )
        arm_row = arm_rows.get(arm_id)
        if arm_row is None:
            continue
        if any(arm_row[field] is None for field in D7_ARM_COUNTS):
            issues.add(
                "unknown_d7_accounting",
                f"{label} arm {arm_id} has null attrition counts; unknown is not zero or false.",
            )
        tallies = {
            "enrolled": sum(row["enrolled"] is True for row in rows),
            "withdrawn": sum(row["withdrawn"] is True for row in rows),
            "excluded": sum(row["excluded"] is True for row in rows),
            "terminal_events": sum(row["terminal_event"] is True for row in rows),
            "nonresponse": sum(row["nonresponse"] is True for row in rows),
            "rebound": sum(row["rebound"] is True for row in rows),
            "loss_of_effect": sum(row["loss_of_effect"] is True for row in rows),
            "completers": sum(row["completer"] is True for row in rows),
        }
        if any(arm_row[field] is not None and arm_row[field] != tallies[field] for field in D7_ARM_COUNTS):
            issues.add(
                "d7_attrition_accounting_mismatch",
                f"{label} arm {arm_id} declared attrition counts do not reconcile with unit rows; declared { {field: arm_row[field] for field in D7_ARM_COUNTS} } versus tallies {tallies}.",
            )
        if not any(arm_row[field] is None for field in D7_ARM_COUNTS):
            if arm_row["enrolled"] != arm_row["completers"] + arm_row["withdrawn"] + arm_row["excluded"] + arm_row["terminal_events"]:
                issues.add(
                    "d7_attrition_accounting_mismatch",
                    f"{label} arm {arm_id} requires enrolled = completers + withdrawn + excluded + terminal_events.",
                )
            for field in ("nonresponse", "rebound", "loss_of_effect"):
                if arm_row[field] > arm_row["completers"]:
                    issues.add(
                        "d7_attrition_accounting_mismatch",
                        f"{label} arm {arm_id} {field} cannot exceed completers.",
                    )
    for arm_id in selected_arms:
        stratum_totals: dict[tuple[str, str, str, str, str], int] = {}
        stratum_completers: dict[tuple[str, str, str, str, str], int] = {}
        for unit_id in sorted(arm_units[arm_id]):
            key = _stratum_key(units[unit_id])
            stratum_totals[key] = stratum_totals.get(key, 0) + 1
            row = unit_rows.get((unit_id, arm_id))
            if row is not None and row["completer"] is True and units[unit_id]["provenance"]["record_kind"] == "measured":
                stratum_completers[key] = stratum_completers.get(key, 0) + 1
        for key in sorted(stratum_totals):
            if stratum_completers.get(key, 0) < 2:
                issues.add(
                    "fewer_than_two_post_withdrawal_completers",
                    f"{label} arm {arm_id} stratum ({_stratum_label(key)}) has {stratum_completers.get(key, 0)} measured post-withdrawal completer(s); at least two are required at every time and the final horizon.",
                )
    required_units_by_arm = {
        arm_id: sorted(
            unit_id for unit_id in arm_units[arm_id]
            if (unit_id, arm_id) in unit_rows and unit_rows[(unit_id, arm_id)]["completer"] is True
        )
        for arm_id in selected_arms
    }
    target_endpoint_pairs: list[dict[str, str]] = []
    for endpoint_id in sorted(required_endpoints):
        endpoint = endpoints[endpoint_id]
        role = endpoint["role"]
        if role not in DOMAIN_DIRECT_ROLES[domain]:
            continue
        primary_endpoint_id = endpoint.get("primary_endpoint_id")
        if (
            primary_endpoint_id in endpoints
            and endpoints[primary_endpoint_id]["domain"] != domain
            and endpoints[primary_endpoint_id]["role"] == role
        ):
            target_endpoint_pairs.append({
                "d7_endpoint_id": endpoint_id,
                "primary_endpoint_id": primary_endpoint_id,
                "role": role,
            })

    primary_selected_pairs_by_domain: dict[str, set[tuple[str, str]]] = {}
    for primary_domain in (
        VISIBLE_COLOR_DOMAIN, MELANOCYTE_DOMAIN, CLONAL_DOMAIN, GENOMIC_DOMAIN, TISSUE_FUNCTION_DOMAIN
    ):
        primary_entry = ledger[DOMAIN_LEDGER_KEYS[primary_domain]]
        primary_arm_ids = sorted(set(primary_entry["treated_arm_ids"] + primary_entry["comparator_arm_ids"]))
        primary_selected_pairs_by_domain[primary_domain] = {
            (arm_id, unit_id)
            for arm_id in primary_arm_ids
            for unit_id in arm_units[arm_id]
        }
    primary_finals: dict[tuple[str, str, str], list[Mapping[str, Any]]] = {}
    for observation in observations:
        if observation["domain"] not in (
            VISIBLE_COLOR_DOMAIN, MELANOCYTE_DOMAIN, CLONAL_DOMAIN, GENOMIC_DOMAIN, TISSUE_FUNCTION_DOMAIN
        ):
            continue
        if assessments[observation["observation_id"]] != "measured_declared":
            continue
        if observation["phase"] != "final":
            continue
        if (observation["arm_id"], observation["unit_id"]) not in primary_selected_pairs_by_domain[observation["domain"]]:
            continue
        role = endpoints[observation["endpoint_id"]]["role"]
        if role not in ROLE_PRIMARY_DOMAIN:
            continue
        primary_finals.setdefault(
            (observation["endpoint_id"], observation["arm_id"], observation["unit_id"]), []
        ).append(observation)
    d7_endpoint_unit_observations: dict[tuple[str, str, str], list[Mapping[str, Any]]] = {}
    for observation in domain_observations:
        if observation["measurement_kind"] == POST_WITHDRAWAL_MEASUREMENT:
            d7_endpoint_unit_observations.setdefault(
                (observation["endpoint_id"], observation["arm_id"], observation["unit_id"]), []
            ).append(observation)
    return {
        "attrition": attrition,
        "outcome_definitions": outcome_definitions,
        "arm_rows": arm_rows,
        "unit_rows": unit_rows,
        "required_units_by_arm": required_units_by_arm,
        "target_endpoint_pairs": target_endpoint_pairs,
        "primary_finals": primary_finals,
        "d7_endpoint_unit_observations": d7_endpoint_unit_observations,
    }


def _durability_combination_coverage(
    domain: str,
    label: str,
    selected_arms: Sequence[str],
    arm_units: Mapping[str, list[str]],
    units: Mapping[str, Mapping[str, Any]],
    required_units_by_arm: Mapping[str, list[str]],
    target_endpoint_pairs: Sequence[Mapping[str, str]],
    horizon: Any,
    scheduled_times: Sequence[Any],
    assessments: Mapping[str, str],
    observation_index: _ObservationIndex,
    primary_finals: Mapping[tuple[str, str, str], list[Mapping[str, Any]]],
    d7_endpoint_unit_observations: Mapping[tuple[str, str, str], list[Mapping[str, Any]]],
    budget: _RequiredCombinationBudget,
    issues: _Issues,
    gaps: _Gaps,
) -> tuple[dict[str, int], dict[tuple[str, str], set[str]], dict[tuple[str, str], set[str]]]:
    counts = {"required_combinations": 0, "complete_combinations": 0}
    endpoint_final_units: dict[tuple[str, str], set[str]] = {}
    for pair in target_endpoint_pairs:
        d7_endpoint_id = pair["d7_endpoint_id"]
        primary_endpoint_id = pair["primary_endpoint_id"]
        role = pair["role"]
        for arm_id in selected_arms:
            final_units = set()
            for unit_id in sorted(arm_units[arm_id]):
                matching = observation_index.match(
                    domain, (d7_endpoint_id,), arm_id, unit_id, POST_WITHDRAWAL_MEASUREMENT, horizon
                )
                if any(assessments[item["observation_id"]] == "measured_declared" for item in matching):
                    final_units.add(unit_id)
            endpoint_final_units[(arm_id, d7_endpoint_id)] = final_units
            if not endpoint_final_units[(arm_id, d7_endpoint_id)]:
                issues.add(
                    "missing_mapped_durability_endpoint_observations",
                    f"{label} D7 endpoint {d7_endpoint_id} mapped to primary endpoint {primary_endpoint_id} has no direct measured final-horizon observations in arm {arm_id}.",
                )
            for unit_id in required_units_by_arm[arm_id]:
                primary_obs = primary_finals.get((primary_endpoint_id, arm_id, unit_id), [])
                if not primary_obs:
                    issues.add(
                        "missing_primary_final_for_durability_role",
                        f"{label} endpoint {d7_endpoint_id} mapped primary endpoint {primary_endpoint_id} (role {role}), arm {arm_id}, unit {unit_id} lacks a direct primary final observation to repeat.",
                    )
                    expected_compartments: list[str | None] = [None]
                else:
                    expected_compartments = sorted(
                        {item["compartment_id"] for item in primary_obs},
                        key=lambda value: (value is not None, value or ""),
                    )
                for compartment_id in expected_compartments:
                    primary_for_compartment = sorted(
                        (item for item in primary_obs if item["compartment_id"] == compartment_id),
                        key=lambda item: item["observation_id"],
                    )
                    if primary_for_compartment and _durability_primary_final_conflict(primary_for_compartment, role):
                        issues.add(
                            "d7_conflicting_primary_final",
                            f"{label} endpoint {d7_endpoint_id} mapped primary endpoint {primary_endpoint_id} (role {role}), arm {arm_id}, unit {unit_id}, compartment {compartment_id} has conflicting direct primary final observations.",
                        )
                    expected_primary = primary_for_compartment[0] if primary_for_compartment else None
                    for assessment_time in scheduled_times:
                        _charge_required_combination(budget, counts, domain, label)
                        matching = observation_index.match(
                            domain, (d7_endpoint_id,), arm_id, unit_id, POST_WITHDRAWAL_MEASUREMENT, assessment_time,
                            compartment_id=compartment_id,
                        )
                        direct = [item for item in matching if assessments[item["observation_id"]] == "measured_declared"]
                        nonmeasured = sorted(
                            item["observation_id"] for item in matching
                            if assessments[item["observation_id"]] != "measured_declared"
                        )
                        if role in VISIBLE_COLOR_ROLES:
                            conflict = len({_color_signature(item) for item in direct}) > 1
                        elif role == D3_CLONE_PARTITION_ROLE:
                            conflict = len({_domain_signature(item, "clone_partition") for item in direct}) > 1
                        elif role == D3_SPATIAL_COVERAGE_ROLE:
                            conflict = False
                        else:
                            conflict = len({_domain_signature(item) for item in direct}) > 1
                        _require_domain_assessment(
                            issues, gaps, counts, direct, nonmeasured, conflict, label,
                            {
                                "domain": domain,
                                "role": role,
                                "d7_endpoint_id": d7_endpoint_id,
                                "primary_endpoint_id": primary_endpoint_id,
                                "compartment_id": compartment_id,
                            },
                            arm_id, unit_id, POST_WITHDRAWAL_MEASUREMENT, assessment_time,
                            f"{label} endpoint {d7_endpoint_id} (primary endpoint {primary_endpoint_id}, role {role}) in compartment {compartment_id}",
                        )
                        if role == D3_SPATIAL_COVERAGE_ROLE and direct and not nonmeasured:
                            region_ids = sorted({
                                item["region_id"] for item in direct if item["region_id"] is not None
                            })
                            if len(region_ids) < 2:
                                issues.add(
                                    "d7_single_region_spatial_coverage",
                                    f"{label} endpoint {d7_endpoint_id} role {role}, compartment {compartment_id}, arm {arm_id}, unit {unit_id} at time {assessment_time} declares {len(region_ids)} region(s); at least two regions are required for post-withdrawal spatial repetition.",
                                )
                        if role in D4_OFF_TARGET_ROLES:
                            for item in direct:
                                d7_callable = item["callable_fraction"]
                                d7_lod = item["lod"]
                                d7_lod_unit = item["lod_unit"]
                                if d7_callable is None or d7_lod is None or d7_lod_unit is None:
                                    issues.add(
                                        "d7_off_target_callable_fraction_or_lod_missing",
                                        f"{label} endpoint {d7_endpoint_id} role {role} post-withdrawal observation {item['observation_id']} must declare callable_fraction, lod, and lod_unit.",
                                    )
                                if d7_callable is None or not 0 < d7_callable <= 1:
                                    issues.add(
                                        "d7_invalid_off_target_callable_fraction",
                                        f"{label} endpoint {d7_endpoint_id} role {role} post-withdrawal observation {item['observation_id']} requires positive callable_fraction (0, 1].",
                                    )
                                if d7_lod is None or d7_lod <= 0:
                                    issues.add(
                                        "d7_invalid_off_target_lod_bound",
                                        f"{label} endpoint {d7_endpoint_id} role {role} post-withdrawal observation {item['observation_id']} requires a positive lod bound.",
                                    )
                                if expected_primary is not None:
                                    primary_callable = expected_primary["callable_fraction"]
                                    primary_lod = expected_primary["lod"]
                                    primary_lod_unit = expected_primary["lod_unit"]
                                    if primary_callable is None or primary_lod is None or primary_lod_unit is None:
                                        issues.add(
                                            "d7_primary_off_target_callable_fraction_or_lod_missing",
                                            f"{label} mapped primary endpoint {primary_endpoint_id} role {role} final observation must declare callable_fraction, lod, and lod_unit to match post-withdrawal repetition.",
                                        )
                                    else:
                                        if d7_callable != primary_callable:
                                            issues.add(
                                                "d7_off_target_callable_fraction_mismatch",
                                                f"{label} endpoint {d7_endpoint_id} role {role} post-withdrawal callable_fraction {d7_callable} differs from mapped primary endpoint {primary_endpoint_id} callable_fraction {primary_callable}.",
                                            )
                                        if d7_lod != primary_lod:
                                            issues.add(
                                                "d7_off_target_lod_mismatch",
                                                f"{label} endpoint {d7_endpoint_id} role {role} post-withdrawal lod {d7_lod} differs from mapped primary endpoint {primary_endpoint_id} lod {primary_lod}.",
                                            )
                                        if d7_lod_unit != primary_lod_unit:
                                            issues.add(
                                                "d7_off_target_lod_unit_mismatch",
                                                f"{label} endpoint {d7_endpoint_id} role {role} post-withdrawal lod_unit {d7_lod_unit} differs from mapped primary endpoint {primary_endpoint_id} lod_unit {primary_lod_unit}.",
                                            )
                        if expected_primary is not None:
                            for item in direct:
                                if item["site_id"] != expected_primary["site_id"]:
                                    issues.add(
                                        "d7_site_mismatch",
                                        f"{label} endpoint {d7_endpoint_id} role {role}, arm {arm_id}, unit {unit_id} post-withdrawal observation uses a different site than mapped primary endpoint {primary_endpoint_id} final observation.",
                                    )
                                if item["assay_id"] != expected_primary["assay_id"]:
                                    issues.add(
                                        "d7_assay_or_method_mismatch",
                                        f"{label} endpoint {d7_endpoint_id} role {role}, arm {arm_id}, unit {unit_id} post-withdrawal observation uses assay {item['assay_id']} instead of mapped primary final assay {expected_primary['assay_id']}; no cross-walk was declared.",
                                    )
                                if item["native_unit"] != expected_primary["native_unit"]:
                                    issues.add(
                                        "native_unit_mismatch",
                                        f"{label} endpoint {d7_endpoint_id} role {role}, arm {arm_id}, unit {unit_id} post-withdrawal observation uses a different native unit than mapped primary endpoint {primary_endpoint_id} final observation.",
                                    )
                                if role == D3_CLONE_PARTITION_ROLE:
                                    primary_partition = expected_primary.get("clone_partition")
                                    if (
                                        primary_partition is not None
                                        and item.get("clone_partition") is not None
                                        and item["clone_partition"]["lod_unit"] != primary_partition["lod_unit"]
                                    ):
                                        issues.add(
                                            "d7_clone_lod_unit_mismatch",
                                            f"{label} endpoint {d7_endpoint_id} role {role}, arm {arm_id}, unit {unit_id} post-withdrawal clone LOD unit differs from mapped primary endpoint {primary_endpoint_id} final observation.",
                                        )
                            if role == D3_SPATIAL_COVERAGE_ROLE:
                                expected_regions = sorted({
                                    candidate["region_id"] for candidate in primary_for_compartment
                                    if candidate["region_id"] is not None
                                })
                                observed_regions = sorted({
                                    item["region_id"] for item in direct if item["region_id"] is not None
                                })
                                if observed_regions != expected_regions:
                                    issues.add(
                                        "d7_region_mismatch",
                                        f"{label} endpoint {d7_endpoint_id} role {role}, compartment {compartment_id}, arm {arm_id}, unit {unit_id} at time {assessment_time} uses regions {observed_regions} instead of mapped primary regions {expected_regions}.",
                                    )
        for arm_id in selected_arms:
            for unit_id in required_units_by_arm[arm_id]:
                primary_obs = primary_finals.get((primary_endpoint_id, arm_id, unit_id), [])
                if not primary_obs:
                    continue
                expected_compartments = {item["compartment_id"] for item in primary_obs}
                for observation in d7_endpoint_unit_observations.get((d7_endpoint_id, arm_id, unit_id), ()):
                    if (
                        assessments[observation["observation_id"]] == "measured_declared"
                        and observation["compartment_id"] not in expected_compartments
                    ):
                        issues.add(
                            "d7_compartment_mismatch",
                            f"{label} endpoint {d7_endpoint_id} observation {observation['observation_id']} implies compartment {observation['compartment_id']}, which is not a mapped primary endpoint {primary_endpoint_id} final compartment for arm {arm_id}, unit {unit_id}.",
                        )
    role_final_units: dict[tuple[str, str], set[str]] = {}
    for arm_id in selected_arms:
        for pair in target_endpoint_pairs:
            role_final_units.setdefault((arm_id, pair["role"]), set()).update(
                endpoint_final_units.get((arm_id, pair["d7_endpoint_id"]), set())
            )
        declared_completers = set(required_units_by_arm[arm_id])
        per_endpoint_sets = [
            endpoint_final_units.get((arm_id, pair["d7_endpoint_id"]), set()) for pair in target_endpoint_pairs
        ]
        if target_endpoint_pairs and (
            len({frozenset(item) for item in per_endpoint_sets}) > 1
            or any(item != declared_completers for item in per_endpoint_sets)
        ):
            issues.add(
                "discordant_endpoint_survivor_subsets",
                f"{label} arm {arm_id} final-horizon survivor subsets by D7 endpoint { {pair['d7_endpoint_id']: sorted(endpoint_final_units.get((arm_id, pair['d7_endpoint_id']), set())) for pair in target_endpoint_pairs} } do not share one common completer set {sorted(declared_completers)}; different survivor subsets cannot combine into a joint pass.",
            )
        for key in sorted({_stratum_key(units[unit_id]) for unit_id in arm_units[arm_id]}):
            stratum_units = {unit_id for unit_id in arm_units[arm_id] if _stratum_key(units[unit_id]) == key}
            declared_stratum = {unit_id for unit_id in required_units_by_arm[arm_id] if unit_id in stratum_units}
            endpoint_sets = [
                endpoint_final_units.get((arm_id, pair["d7_endpoint_id"]), set()) & stratum_units
                for pair in target_endpoint_pairs
            ]
            if not endpoint_sets:
                continue
            common_units = set.intersection(*endpoint_sets) if endpoint_sets else set()
            common_units &= declared_stratum
            common_measured = {
                unit_id for unit_id in common_units if units[unit_id]["provenance"]["record_kind"] == "measured"
            }
            if len(common_measured) < 2:
                issues.add(
                    "fewer_than_two_common_completers_per_stratum",
                    f"{label} arm {arm_id} stratum ({_stratum_label(key)}) has {len(common_measured)} common measured completer(s) across all required mapped D7 endpoints; at least two common completers are required.",
                )
    return counts, endpoint_final_units, role_final_units


def _durability_domain_summaries_and_qc(
    label: str,
    registries: Mapping[str, Any],
    entry: Mapping[str, Any],
    ledger: Mapping[str, Any],
    tissue_kind: str,
    clonal_evidence: bool,
    required_roles: set[str],
    required_endpoints: Sequence[str],
    endpoints: Mapping[str, Mapping[str, Any]],
    assays: Mapping[str, Mapping[str, Any]],
    qc_records: Sequence[Mapping[str, Any]],
    domain_observations: Sequence[Mapping[str, Any]],
    assessments: Mapping[str, str],
    observation_statuses: Sequence[str],
    unit_accounting: Mapping[str, Any],
    issues: _Issues,
) -> tuple[list[dict[str, Any]], dict[str, list[str]], list[str], list[dict[str, Any]], int, list[dict[str, Any]], bool]:
    d7_clone_partition_summary = []
    for observation in domain_observations:
        if assessments[observation["observation_id"]] != "measured_declared":
            continue
        specimen_context = observation["specimen_context"]
        if specimen_context is None:
            issues.add(
                "missing_specimen_context",
                f"{label} direct observation {observation['observation_id']} must declare a direct specimen_context.",
            )
        elif specimen_context not in DIRECT_SPECIMEN_CONTEXTS:
            issues.add(
                "non_direct_specimen_context",
                f"{label} direct observation {observation['observation_id']} uses specimen_context {specimen_context}; cultured, organoid, ex-vivo, or retained-old-hair context cannot satisfy durability.",
            )
        role = endpoints[observation["endpoint_id"]]["role"]
        if role in DOMAIN_DIRECT_ROLES[MELANOCYTE_DOMAIN]:
            _d2_native_bounds_issues(
                issues,
                label,
                observation["observation_id"],
                role,
                observation.get("native_value"),
                observation["native_unit"],
                prefix="d7_d2",
            )
        elif role in DOMAIN_DIRECT_ROLES[CLONAL_DOMAIN]:
            _d3_native_bounds_issues(
                issues,
                label,
                observation["observation_id"],
                role,
                observation.get("native_value"),
                prefix="d7_d3",
            )
        _tissue_context_issues(issues, label, observation, tissue_kind, role=role, visible_exact=True)
        if tissue_kind == "hair_follicle":
            if specimen_context == "retained_old_hair":
                issues.add(
                    "retained_old_hair_not_allowed",
                    f"{label} post-withdrawal hair observation {observation['observation_id']} uses retained_old_hair; hair grown after withdrawal is required.",
                )
            elif specimen_context != "newly_grown_hair":
                issues.add(
                    "post_withdrawal_hair_not_newly_grown",
                    f"{label} post-withdrawal hair observation {observation['observation_id']} must declare specimen_context newly_grown_hair.",
                )
        role = endpoints[observation["endpoint_id"]]["role"]
        if role == D3_CLONE_PARTITION_ROLE:
            partition = observation.get("clone_partition")
            if partition is None:
                issues.add(
                    "missing_clone_partition",
                    f"{label} post-withdrawal clone observation {observation['observation_id']} lacks clone_partition counts.",
                )
                continue
            clone_counts = partition["clone_counts"]
            if set(clone_counts) != set(registries["clone_ids"]):
                issues.add(
                    "clone_partition_clone_set_mismatch",
                    f"{label} post-withdrawal clone observation {observation['observation_id']} must declare exactly every declared clone.",
                )
            count_sum = sum(clone_counts.values())
            if partition["total_sampled_cells"] <= 0:
                issues.add(
                    "clone_partition_nonpositive_total",
                    f"{label} post-withdrawal clone observation {observation['observation_id']} total_sampled_cells must be positive.",
                )
            if count_sum + partition["resolved_other_cells"] + partition["unresolved_cells"] != partition["total_sampled_cells"]:
                issues.add(
                    "clone_partition_arithmetic_mismatch",
                    f"{label} post-withdrawal clone observation {observation['observation_id']} partition arithmetic does not reconcile to total_sampled_cells.",
                )
            if partition["lod_bound"] is None or partition["lod_bound"] <= 0:
                issues.add(
                    "invalid_clone_lod_bound",
                    f"{label} post-withdrawal clone observation {observation['observation_id']} requires a positive sample-level lod_bound.",
                )
            d7_clone_partition_summary.append({
                "observation_id": observation["observation_id"],
                "endpoint_id": observation["endpoint_id"],
                "arm_id": observation["arm_id"],
                "unit_id": observation["unit_id"],
                "compartment_id": observation["compartment_id"],
                "phase": observation["phase"],
                "time": observation["time"],
                "clone_counts": copy.deepcopy(clone_counts),
                "resolved_other_cells": partition["resolved_other_cells"],
                "unresolved_cells": partition["unresolved_cells"],
                "total_sampled_cells": partition["total_sampled_cells"],
                "lod_bound": partition["lod_bound"],
                "lod_unit": partition["lod_unit"],
                "lod_bound_only": True,
                "lod_used_as_prevalence_absence_or_spatial_extent": False,
            })
    relevant_endpoint_set = set(required_endpoints)
    required_domains = sorted({ROLE_PRIMARY_DOMAIN[role] for role in required_roles if role in ROLE_PRIMARY_DOMAIN})
    qc_components_by_domain: dict[str, list[str]] = {}
    qc_statuses: list[str] = []
    for primary_domain in required_domains:
        role_set = {role for role in required_roles if ROLE_PRIMARY_DOMAIN.get(role) == primary_domain}
        relevant_assays = sorted({
            observation["assay_id"] for observation in domain_observations
            if observation["endpoint_id"] in relevant_endpoint_set
            and endpoints[observation["endpoint_id"]]["role"] in role_set
        })
        if primary_domain == VISIBLE_COLOR_DOMAIN:
            components = ["color_calibration"]
        elif primary_domain == MELANOCYTE_DOMAIN:
            components = list(D2_QC_COMPONENTS)
        elif primary_domain == CLONAL_DOMAIN:
            components = list(D3_QC_COMPONENTS)
            if ledger["clonal_spatial_distribution"]["clonal_applicability"] or clonal_evidence:
                components.extend(D3_CLONAL_QC_COMPONENTS)
        elif primary_domain == GENOMIC_DOMAIN:
            components = list(D4_QC_COMPONENTS)
        else:
            components = list(D5_QC_COMPONENTS_BY_TISSUE[tissue_kind])
        components = sorted(components)
        qc_components_by_domain[primary_domain] = components
        prefix = {
            VISIBLE_COLOR_DOMAIN: "d7_primary_d1",
            MELANOCYTE_DOMAIN: "d7_primary_d2",
            CLONAL_DOMAIN: "d7_primary_d3",
            GENOMIC_DOMAIN: "d7_primary_d4",
            TISSUE_FUNCTION_DOMAIN: "d7_primary_d5",
        }[primary_domain]
        _domain_component_qc_issues(
            issues, label, primary_domain, prefix, relevant_assays, qc_records, assays, qc_statuses, components
        )
    if not any(
        observation["endpoint_id"] in relevant_endpoint_set for observation in domain_observations
    ):
        issues.add("no_required_assay_linked_observations", f"{label} has no observations linked to its required endpoints and assays.")
    clone_statuses = _clone_provenance_statuses_for_clonal_gate(
        issues,
        registries,
        ledger["clonal_spatial_distribution"]["clonal_applicability"],
        clonal_evidence,
        label,
    )
    statuses = list(observation_statuses)
    statuses.extend(unit_accounting["statuses"])
    statuses.extend(qc_statuses)
    statuses.extend(clone_statuses)
    arm_records, unique_unit_count = _arm_accounting(entry, registries)
    strata, metadata_complete = _visible_color_stratification(entry, registries)
    return d7_clone_partition_summary, qc_components_by_domain, statuses, arm_records, unique_unit_count, strata, metadata_complete


def _durability_gate(
    root_kind: str,
    document: Mapping[str, Any],
    registries: Mapping[str, Any],
    observations: Sequence[Mapping[str, Any]],
    assessments: Mapping[str, str],
    qc_records: Sequence[Mapping[str, Any]],
    unit_accounting: Mapping[str, Any],
    observation_index: _ObservationIndex,
    budget: _RequiredCombinationBudget,
) -> tuple[dict[str, Any], dict[str, Any]]:
    domain = DURABILITY_DOMAIN
    label = domain
    ledger = document["evidence_ledger"]
    entry = ledger["post_withdrawal_durability"]
    metadata = document["intervention_metadata"]
    withdrawal = metadata["withdrawal"]
    tissue_kind = document["target_tissue"]["tissue_kind"]
    issues = _Issues()
    gaps = _Gaps()
    _add_base_issues(issues, entry, label, root_kind)
    arms, arm_units = _arm_maps(registries)
    units = {item["unit_id"]: item for item in registries["independent_units"]}
    endpoints = {item["endpoint_id"]: item for item in registries["endpoints"]}
    assays = {item["assay_id"]: item for item in registries["assays"]}
    setup = _durability_withdrawal_and_schedule_checks(
        domain, label, document, registries, observations, assessments, unit_accounting,
        observation_index, ledger, entry, withdrawal, arms, arm_units, units, endpoints, issues,
    )
    clonal_evidence = setup["clonal_evidence"]
    selected_arms = setup["selected_arms"]
    withdrawal_controls = setup["withdrawal_controls"]
    control_details = setup["control_details"]
    required_roles = setup["required_roles"]
    d4_needed = setup["d4_needed"]
    required_endpoints = setup["required_endpoints"]
    effective_roles = setup["effective_roles"]
    primary_horizon = setup["primary_horizon"]
    schedule = setup["schedule"]
    horizon = setup["horizon"]
    follow_up = setup["follow_up"]
    washout = setup["washout"]
    washout_start = setup["washout_start"]
    scheduled_times = setup["scheduled_times"]
    domain_observations = setup["domain_observations"]
    observation_statuses = setup["observation_statuses"]
    pairing = _durability_attrition_and_pairing_checks(
        domain, label, entry, ledger, selected_arms, arm_units, units, endpoints,
        observations, domain_observations, assessments, required_endpoints, issues,
    )
    attrition = pairing["attrition"]
    outcome_definitions = pairing["outcome_definitions"]
    arm_rows = pairing["arm_rows"]
    unit_rows = pairing["unit_rows"]
    required_units_by_arm = pairing["required_units_by_arm"]
    target_endpoint_pairs = pairing["target_endpoint_pairs"]
    primary_finals = pairing["primary_finals"]
    d7_endpoint_unit_observations = pairing["d7_endpoint_unit_observations"]
    counts, endpoint_final_units, role_final_units = _durability_combination_coverage(
        domain, label, selected_arms, arm_units, units, required_units_by_arm, target_endpoint_pairs,
        horizon, scheduled_times, assessments, observation_index, primary_finals,
        d7_endpoint_unit_observations, budget, issues, gaps,
    )
    d7_clone_partition_summary, qc_components_by_domain, statuses, _arm_records, unique_unit_count, strata, metadata_complete = (
        _durability_domain_summaries_and_qc(
            label, registries, entry, ledger, tissue_kind, clonal_evidence, required_roles,
            required_endpoints, endpoints, assays, qc_records, domain_observations,
            assessments, observation_statuses, unit_accounting, issues,
        )
    )
    stratum_accounting = []
    for arm_id in selected_arms:
        stratum_keys = sorted({_stratum_key(units[unit_id]) for unit_id in arm_units[arm_id]})
        for key in stratum_keys:
            unit_ids = sorted(unit_id for unit_id in arm_units[arm_id] if _stratum_key(units[unit_id]) == key)
            rows = [unit_rows.get((unit_id, arm_id)) for unit_id in unit_ids]
            common_completer_ids = sorted(
                unit_id for unit_id in required_units_by_arm[arm_id]
                if unit_id in unit_ids and units[unit_id]["provenance"]["record_kind"] == "measured"
            )
            stratum_accounting.append({
                "arm_id": arm_id,
                "sex": key[0],
                "genetic_background_id": key[1],
                "age_cohort_class": key[2],
                "baseline_pigmentation_class": key[3],
                "site_id": key[4],
                "initial_unit_count": len(unit_ids),
                "final_assessed_completer_count": len(common_completer_ids),
                "attrited_count": sum(
                    row is not None and (row["withdrawn"] is True or row["terminal_event"] is True) for row in rows
                ),
                "excluded_count": sum(row is not None and row["excluded"] is True for row in rows),
                "withdrawn_count": sum(row is not None and row["withdrawn"] is True for row in rows),
                "terminal_event_count": sum(row is not None and row["terminal_event"] is True for row in rows),
                "nonresponse_count": sum(row is not None and row["nonresponse"] is True for row in rows),
                "rebound_count": sum(row is not None and row["rebound"] is True for row in rows),
                "loss_of_effect_count": sum(row is not None and row["loss_of_effect"] is True for row in rows),
                "initial_unit_ids": unit_ids,
                "common_completer_unit_ids": common_completer_ids,
            })
    visible_outcome_summary = {
        "arm_counts": [
            {
                "arm_id": arm_id,
                "nonresponse": (arm_rows.get(arm_id) or {}).get("nonresponse"),
                "rebound": (arm_rows.get(arm_id) or {}).get("rebound"),
                "loss_of_effect": (arm_rows.get(arm_id) or {}).get("loss_of_effect"),
            }
            for arm_id in selected_arms
        ],
        "unit_outcomes": [
            {
                "arm_id": arm_id,
                "unit_id": unit_id,
                "nonresponse": row["nonresponse"],
                "rebound": row["rebound"],
                "loss_of_effect": row["loss_of_effect"],
            }
            for (unit_id, arm_id), row in sorted(unit_rows.items())
            if any(row.get(flag) is True for flag in ("nonresponse", "rebound", "loss_of_effect"))
        ],
        "valid_outcomes_are_visible_not_blocking": True,
    }
    summary = {
        "domain": domain,
        "implementation_status": "post_withdrawal_durability_native_gate_implemented",
        "target_tissue_kind": tissue_kind,
        "d5_selected_subgate_id": D5_SUBGATE_BY_TISSUE[tissue_kind],
        "clone_registry_provenance": _clone_registry_provenance(registries["clones"]),
        "required_role_ids": sorted(required_roles),
        "effective_role_ids": effective_roles,
        "primary_endpoint_map": {
            endpoint_id: endpoints[endpoint_id].get("primary_endpoint_id") for endpoint_id in sorted(required_endpoints)
        },
        "required_mapped_endpoint_pairs": copy.deepcopy(target_endpoint_pairs),
        "genomic_chromatin_persistence_required": d4_needed,
        "primary_persistence_horizon_time_units": primary_horizon,
        "washout_duration_time_units": washout,
        "washout_completion_time_units": washout_start,
        "scheduled_post_withdrawal_times": scheduled_times,
        "follow_up_duration_time_units": follow_up,
        "final_required_horizon": horizon,
        "schedule": copy.deepcopy(schedule),
        "withdrawal_metadata": copy.deepcopy(withdrawal),
        "withdrawal_control": copy.deepcopy(control_details),
        "outcome_definitions": copy.deepcopy(outcome_definitions),
        "matched_withdrawal_control_arm_ids": sorted(withdrawal_controls),
        "attrition_accounting": copy.deepcopy(attrition),
        "visible_outcome_summary": visible_outcome_summary,
        "stratum_accounting": stratum_accounting,
        "common_completer_rule": "identical_measured_completer_subsets_required_across_all_endpoints",
        "survivor_subsets_by_arm_role": {
            f"{arm_id}|{role}": sorted(role_final_units.get((arm_id, role), set()))
            for arm_id in selected_arms for role in effective_roles
        },
        "survivor_subsets_by_arm_endpoint": {
            f"{arm_id}|{pair['d7_endpoint_id']}": sorted(endpoint_final_units.get((arm_id, pair["d7_endpoint_id"]), set()))
            for arm_id in selected_arms for pair in target_endpoint_pairs
        },
        "clone_partition_observations": d7_clone_partition_summary,
        "clone_lod_bounds_only": True,
        "independent_unit_count": unique_unit_count,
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
        "required_qc_components_by_primary_domain": qc_components_by_domain,
        "qc_record_count": len(qc_records),
        "global_totals_descriptive_only": True,
        "cohort_stratification": {
            "unit_metadata_complete": metadata_complete,
            "global_totals_are_descriptive_only": True,
            "gate_basis": "per_stratum_matched_measured_post_withdrawal_repetition_denominators",
            "matched_fields": ["sex", "genetic_background_id", "age_cohort_class", "baseline_pigmentation_class", "site_id"],
            "fixed_scope_fields": ["species_id", "model_class", "target_tissue_kind", "target_site_id"],
            "stratum_count": len(strata),
            "strata": strata,
        },
        "peak_or_single_time_substitution_allowed": False,
        "simulator_or_pool_persistence_used": False,
        **gaps.payload(),
    }
    gate = _make_gate(domain, entry, label, root_kind, issues, statuses)
    return gate, summary


def _d5_subgate_declarations(document: Mapping[str, Any], d5_gate: Mapping[str, Any]) -> dict[str, Any]:
    tissue_kind = document["target_tissue"]["tissue_kind"]
    active_id = D5_SUBGATE_BY_TISSUE[tissue_kind]
    subgates: dict[str, Any] = {}
    for subgate_tissue, subgate_id in sorted(D5_SUBGATE_BY_TISSUE.items(), key=lambda item: item[1]):
        active = subgate_tissue == tissue_kind
        if active:
            subgates[subgate_id] = {
                "subgate_id": subgate_id,
                "target_tissue_kind": subgate_tissue,
                "applicable_to_target_tissue": True,
                "implementation_status": "native_subgate_gate_implemented",
                "evidence_status": d5_gate["evidence_status"],
                "gate_passed_for_research_evidence": d5_gate["gate_passed_for_research_evidence"],
                "blocking_codes": list(d5_gate["blocking_codes"]),
                "blocking_reasons": list(d5_gate["blocking_reasons"]),
            }
        else:
            subgates[subgate_id] = {
                "subgate_id": subgate_id,
                "target_tissue_kind": subgate_tissue,
                "applicable_to_target_tissue": False,
                "implementation_status": "not_applicable_target_tissue",
                "evidence_status": "not_applicable_target_tissue",
                "gate_passed_for_research_evidence": False,
                "blocking_codes": [],
                "blocking_reasons": [
                    f"{subgate_id} is not selected by declared target_tissue_kind {tissue_kind}; it is not applicable and cannot substitute for the active subgate."
                ],
            }
    return {
        "active_subgate_id": active_id,
        "subgate_ids": sorted(D5_SUBGATE_BY_TISSUE.values()),
        "not_applicable_subgate_ids": sorted(
            subgate_id for subgate_tissue, subgate_id in D5_SUBGATE_BY_TISSUE.items() if subgate_tissue != tissue_kind
        ),
        "subgates": subgates,
    }


def _claim_gates() -> dict[str, Any]:
    return {
        key: {
            "status": "not_established_by_this_tool",
            "claim_supported": False,
            "blocking_reasons": [
                NONCLAIMS["pigmentation_evidence_completeness_not_cosmetic_efficacy_or_clinical_readiness"],
                NONCLAIMS["direct_measured_provenance_unverified"],
            ],
        }
        for key in sorted(READINESS_KEYS)
    }


def _build_report(document: Mapping[str, Any]) -> dict[str, Any]:
    document = _mapping(document, "pigmentation-evidence input")
    required = {
        "schema_id",
        "dataset_id",
        "scope_id",
        "species_id",
        "model_class",
        "intended_use",
        "time_unit",
        "provenance",
        "intervention_metadata",
        "target_tissue",
        "target_site",
        "sites",
        "compartments",
        "independent_units",
        "arms",
        "endpoints",
        "assays",
        "clones",
        "qc_records",
        "observations",
        "evidence_ledger",
        "limitations",
    }
    _keys(document, required=required, name="pigmentation-evidence input")
    if document["schema_id"] != INPUT_SCHEMA_ID:
        raise ValueError(f"schema_id must be {INPUT_SCHEMA_ID}")
    dataset_id = _text(document["dataset_id"], "dataset_id")
    scope_id = _text(document["scope_id"], "scope_id")
    species_id = _text(document["species_id"], "species_id")
    model_class = _text(document["model_class"], "model_class")
    if model_class not in MODEL_CLASSES:
        raise ValueError("model_class must be human or animal")
    intended_use = _text(document["intended_use"], "intended_use")
    if intended_use not in INTENDED_USES:
        raise ValueError("intended_use must be cosmetic_pigmentation")
    time_unit = _text(document["time_unit"], "time_unit", maximum=100)
    provenance = _provenance(document["provenance"], "provenance")
    root_kind = provenance["record_kind"]
    intervention_metadata = _validate_intervention_metadata(document["intervention_metadata"])
    registries = _validate_registries(document)
    qc_records = _validate_qc(document["qc_records"], registries)
    observations = _validate_observations(document["observations"], registries, registries["target_site"]["site_id"])
    ledger = _validate_evidence_ledger(
        document["evidence_ledger"], registries, model_class, registries["target_tissue"]["tissue_kind"]
    )
    normalized_document = {
        **document,
        "evidence_ledger": ledger,
        "intervention_metadata": intervention_metadata,
        "target_tissue": registries["target_tissue"],
        "target_site": registries["target_site"],
        "sites": registries["sites"],
        "compartments": registries["compartments"],
        "independent_units": registries["independent_units"],
        "arms": registries["arms"],
        "endpoints": registries["endpoints"],
        "assays": registries["assays"],
        "clones": registries["clones"],
    }
    assays = {item["assay_id"]: item for item in registries["assays"]}
    assessments = {
        observation["observation_id"]: _observation_status(observation, assays[observation["assay_id"]])
        for observation in observations
    }
    observation_lookup_budget = _ObservationLookupBudget()
    observation_index = _ObservationIndex(observations, lookup_budget=observation_lookup_budget)
    required_combination_budget = _RequiredCombinationBudget()
    unit_accounting_by_domain: dict[str, dict[str, Any]] = {}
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
            "phase": observation["phase"],
            "time": observation["time"],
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
            "component": record["component"],
            "declared_status": record["status"],
            "empirical_status": _qc_occurrence_status(record, assays[record["assay_id"]]),
            "record_kind": record["provenance"]["record_kind"],
        }
        for record in qc_records
    ]
    cross_domain_summary, cross_domain_issues = _cross_domain_consistency(
        ledger, {item["arm_id"]: item for item in registries["arms"]}
    )
    gates: dict[str, Any] = {}
    summaries: dict[str, Any] = {}
    blocking_reason_total = 0
    for domain in EMPIRICAL_DOMAINS:
        if domain == VISIBLE_COLOR_DOMAIN:
            gate, summary = _visible_color_gate(
                root_kind,
                normalized_document,
                registries,
                observations,
                assessments,
                qc_records,
                unit_accounting_by_domain[domain],
                observation_index,
                required_combination_budget,
            )
        elif domain == MELANOCYTE_DOMAIN:
            gate, summary = _melanocyte_gate(
                root_kind,
                normalized_document,
                registries,
                observations,
                assessments,
                qc_records,
                unit_accounting_by_domain[domain],
                observation_index,
                required_combination_budget,
            )
        elif domain == CLONAL_DOMAIN:
            gate, summary = _clonal_spatial_gate(
                root_kind,
                normalized_document,
                registries,
                observations,
                assessments,
                qc_records,
                unit_accounting_by_domain[domain],
                observation_index,
                required_combination_budget,
            )
        elif domain == GENOMIC_DOMAIN:
            gate, summary = _genomic_gate(
                root_kind,
                normalized_document,
                registries,
                observations,
                assessments,
                qc_records,
                unit_accounting_by_domain[domain],
                observation_index,
                required_combination_budget,
            )
        elif domain == TISSUE_FUNCTION_DOMAIN:
            gate, summary = _tissue_function_gate(
                root_kind,
                normalized_document,
                registries,
                observations,
                assessments,
                qc_records,
                unit_accounting_by_domain[domain],
                observation_index,
                required_combination_budget,
            )
        elif domain == ONCOGENIC_DOMAIN:
            gate, summary = _oncogenic_gate(
                root_kind,
                normalized_document,
                registries,
                observations,
                assessments,
                qc_records,
                unit_accounting_by_domain[domain],
                observation_index,
                required_combination_budget,
            )
        else:
            gate, summary = _durability_gate(
                root_kind,
                normalized_document,
                registries,
                observations,
                assessments,
                qc_records,
                unit_accounting_by_domain[domain],
                observation_index,
                required_combination_budget,
            )
        if cross_domain_issues:
            seen_codes = set(gate["blocking_codes"])
            seen_reasons = set(gate["blocking_reasons"])
            for code, reason in cross_domain_issues:
                if code not in seen_codes:
                    seen_codes.add(code)
                    gate["blocking_codes"].append(code)
                if reason not in seen_reasons:
                    seen_reasons.add(reason)
                    gate["blocking_reasons"].append(reason)
            gate["blocking_codes"].sort()
            if gate["evidence_status"] == "measured_complete_for_research_evidence":
                gate["evidence_status"] = "insufficient"
            gate["gate_passed_for_research_evidence"] = False
        gates[domain] = gate
        summaries[domain] = summary
        blocking_reason_total += len(gate["blocking_reasons"])
        if blocking_reason_total > MAX_BLOCKING_REASONS:
            raise ValueError(f"graph-wide blocking-reason total exceeds {MAX_BLOCKING_REASONS}")
    d5_subgates = _d5_subgate_declarations(normalized_document, gates[TISSUE_FUNCTION_DOMAIN])
    summaries[TISSUE_FUNCTION_DOMAIN]["target_selected_subgate_id"] = d5_subgates["active_subgate_id"]
    summaries[TISSUE_FUNCTION_DOMAIN]["subgates"] = copy.deepcopy(d5_subgates["subgates"])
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
    target_tissue = registries["target_tissue"]
    target_site = registries["target_site"]
    return {
        "schema_id": SCHEMA_ID,
        "analysis_kind": "offline_deterministic_pigmentation_independent_unit_evidence_accounting",
        "research_only": True,
        "dataset_id": dataset_id,
        "scope_id": scope_id,
        "scope_provenance": "declared_unverified",
        "scope_authenticated": False,
        "species_id": species_id,
        "model_class": model_class,
        "intended_use": intended_use,
        "time_unit": time_unit,
        "dataset_provenance": provenance,
        "scope": {
            "single_species_model_only": True,
            "species_id": species_id,
            "model_class": model_class,
            "single_target_tissue_only": True,
            "target_tissue_id": target_tissue["tissue_id"],
            "target_tissue_kind": target_tissue["tissue_kind"],
            "single_site_only": True,
            "target_site_id": target_site["site_id"],
            "intended_use": intended_use,
            "cross_species_model_pooling_performed": False,
            "cross_tissue_pooling_performed": False,
            "cross_site_pooling_performed": False,
            "cross_compartment_pooling_performed": False,
        },
        "biology_metadata": {
            "model_class": model_class,
            "target_tissue_kind": target_tissue["tissue_kind"],
            "target_site_id": target_site["site_id"],
            "intervention_metadata": copy.deepcopy(intervention_metadata),
            "unit_metadata_fields": [
                "sex",
                "genetic_background_id",
                "age_cohort_class",
                "baseline_pigmentation_class",
                "site_id",
            ],
            "fixed_scope_matching_fields": ["species_id", "model_class", "target_tissue_kind", "target_site_id"],
        },
        "biological_validation_status": "not_established_by_this_tool",
        "intervention_metadata": copy.deepcopy(intervention_metadata),
        "target_tissue": target_tissue,
        "target_site": target_site,
        "sites": registries["sites"],
        "compartments": registries["compartments"],
        "independent_units": registries["independent_units"],
        "arms": registries["arms"],
        "endpoints": registries["endpoints"],
        "assays": registries["assays"],
        "clones": registries["clones"],
        "qc_records": qc_records,
        "observations": observations,
        "observation_assessments": observation_assessments,
        "independent_unit_assessments": independent_unit_assessments,
        "qc_assessments": qc_assessments,
        "evidence_ledger": ledger,
        "cross_domain_consistency": cross_domain_summary,
        "domain_summaries": summaries,
        "evidence_gates": gates,
        "tissue_specific_function_subgates": d5_subgates,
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
            "calibration_fit_rerun": False,
            "models_fit": False,
            "proxy_or_molecular_endpoint_roles_accepted_for_native_gates": False,
            "cross_assay_values_normalized_or_compared": False,
            "cross_species_tissue_or_site_pooling_performed": False,
            "single_scalar_color_collapse_performed": False,
            "clone_lod_used_as_prevalence_absence_or_spatial_extent": False,
            "region_means_used_for_spatial_uniformity": False,
            "off_target_absence_claimed_as_off_target_free": False,
            "population_effects_inferred": False,
            "composite_safety_or_readiness_score_computed": False,
            "simulators_or_calibrators_invoked": False,
            "clinical_effect_or_efficacy_inferred": False,
            "threshold_crossing_is_clinical_efficacy": False,
            "simulator_pool_persistence_used_for_durability": False,
            "declared_source_provenance_authenticated": False,
        },
        "input_summary": {
            "site_count": len(registries["sites"]),
            "compartment_count": len(registries["compartments"]),
            "independent_unit_count": len(registries["independent_units"]),
            "arm_count": len(registries["arms"]),
            "endpoint_count": len(registries["endpoints"]),
            "assay_count": len(registries["assays"]),
            "clone_count": len(registries["clones"]),
            "observation_count": len(observations),
            "qc_record_count": len(qc_records),
            "target_tissue_kind": target_tissue["tissue_kind"],
            "target_site_id": target_site["site_id"],
            "intervention_metadata": copy.deepcopy(intervention_metadata),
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
            "sites": {"used": len(registries["sites"]), "limit": MAX_SITES},
            "compartments": {"used": len(registries["compartments"]), "limit": MAX_COMPARTMENTS},
            "independent_units": {"used": len(registries["independent_units"]), "limit": MAX_UNITS},
            "arms": {"used": len(registries["arms"]), "limit": MAX_ARMS},
            "endpoints": {"used": len(registries["endpoints"]), "limit": MAX_ENDPOINTS},
            "assays": {"used": len(registries["assays"]), "limit": MAX_ASSAYS},
            "clones": {"used": len(registries["clones"]), "limit": MAX_CLONES},
            "qc_records": {"used": len(qc_records), "limit": MAX_QC_RECORDS},
            "observations": {"used": len(observations), "limit": MAX_OBSERVATIONS},
            "observations_per_unit": {"limit": MAX_OBSERVATIONS_PER_UNIT},
            "color_channels": {"limit": MAX_COLOR_CHANNELS},
            "schedule_assessments": {"limit": MAX_SCHEDULE_ASSESSMENTS},
            "required_combinations": {
                "limit": MAX_REQUIRED_COMBINATIONS,
                "used": required_combination_budget.used,
                "by_domain": {
                    domain: required_combination_budget.by_domain.get(domain, 0)
                    for domain in EMPIRICAL_DOMAINS
                },
                "charged_before_required_combination_match": True,
                "charge_scope": "required-combination loops only; observation lookups are budgeted separately",
            },
            "observation_lookups": {
                "limit": observation_lookup_budget.limit,
                "used": observation_lookup_budget.used,
                "by_domain": {
                    domain: observation_lookup_budget.by_domain.get(domain, 0)
                    for domain in EMPIRICAL_DOMAINS
                },
                "charged_before_bucket_materialization": True,
                "charge_scope": "all _ObservationIndex.match calls before bucket access",
                "indexed_observations": observation_index.indexed_observations,
                "match_calls": observation_index.match_calls,
                "bucket_observations_inspected": observation_index.bucket_observations_inspected,
                "matched_observations": observation_index.matched_observations,
                "max_bucket_size": observation_index.max_bucket_size(),
                "bucket_limit": MAX_OBSERVATIONS_PER_UNIT,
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


def assess_pigmentation_evidence_input(document: Mapping[str, Any]) -> dict[str, Any]:
    """Validate declared pigmentation records and return fail-closed research accounting."""
    return _build_report(document)


def _check_canonical_float(value: Any, field: str, label: str) -> None:
    if type(value) is float and value == 0.0 and math.copysign(1.0, value) == -1.0:
        raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: negative zero in {field}")
    if type(value) is int and abs(value) <= (1 << 53):
        raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: unnormalized int in {field}")


def _verify_pigmentation_mirrors(report: Mapping[str, Any]) -> None:
    label = "pigmentation-evidence native identities"
    obs_by_id: dict[str, Mapping[str, Any]] = {}
    for index, obs in enumerate(report["observations"]):
        for field in ("observation_id", "domain", "endpoint_id", "assay_id", "unit_id", "arm_id"):
            _text(obs.get(field), f"observations[{index}].{field}")
        obs_by_id[obs["observation_id"]] = obs
        obs_time = obs.get("time")
        if "native_value" in obs and obs["native_value"] is not None:
            _check_canonical_float(obs["native_value"], f"observations[{index}].native_value", label)
        domain = obs.get("domain")
        phase_map = (
            D1_PHASES if domain == VISIBLE_COLOR_DOMAIN
            else POST_WITHDRAWAL_PHASES if domain == DURABILITY_DOMAIN
            else GENERIC_PHASES
        )
        mk = obs.get("measurement_kind")
        if mk not in phase_map:
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: invalid measurement_kind")
        expected_phase, baseline = phase_map[mk]
        if obs.get("phase") != expected_phase:
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: phase mismatch")
        if (baseline and obs_time != 0) or (not baseline and obs_time <= 0):
            raise ValueError(f"observations[{index}].time must be zero at baseline and positive otherwise")
        _check_canonical_float(obs_time, f"observations[{index}].time", label)
    obs_assess = report["observation_assessments"]
    if len(obs_assess) != len(obs_by_id):
        raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: observation_assessments count mismatch")
    assays_by_id = {rec["assay_id"]: rec for rec in report["assays"]}
    for row in obs_assess:
        orig = obs_by_id.get(row.get("observation_id"))
        if orig is None:
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: unknown observation_id")
        for field in ("domain", "endpoint_id", "assay_id", "unit_id", "arm_id", "measurement_kind", "phase", "time"):
            if not _json_exact_equal(row.get(field), orig.get(field)):
                raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: observation_assessments.{field} mismatch")
        if row.get("record_kind") != orig.get("provenance", {}).get("record_kind"):
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: observation_assessments.record_kind mismatch")
        assay = assays_by_id.get(orig.get("assay_id"))
        if assay is None or row.get("empirical_status") != _observation_status(orig, assay):
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: observation_assessments.empirical_status mismatch")
    qc_by_id = {rec["qc_id"]: rec for rec in report["qc_records"]}
    qc_assess = report["qc_assessments"]
    if len(qc_assess) != len(qc_by_id):
        raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: qc_assessments count mismatch")
    for row in qc_assess:
        orig = qc_by_id.get(row.get("qc_id"))
        if orig is None:
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: unknown qc_id")
        for field in ("assay_id", "kind", "component"):
            if not _json_exact_equal(row.get(field), orig.get(field)):
                raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: qc_assessments.{field} mismatch")
        assay = assays_by_id.get(orig.get("assay_id"))
        if (
            row.get("declared_status") != orig.get("status")
            or row.get("record_kind") != orig.get("provenance", {}).get("record_kind")
            or assay is None
            or row.get("empirical_status") != _qc_occurrence_status(orig, assay)
        ):
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: qc_assessments status/record_kind mismatch")
    summaries = report["domain_summaries"]
    ledger = report["evidence_ledger"]
    for idx, outcome in enumerate(summaries[VISIBLE_COLOR_DOMAIN].get("observed_outcomes", ())):
        _check_canonical_float(outcome.get("baseline_time"), f"D1.observed_outcomes[{idx}].baseline_time", label)
        _check_canonical_float(outcome.get("final_time"), f"D1.observed_outcomes[{idx}].final_time", label)
    d7_expected_times = sorted(
        {item["time"] for item in ledger["post_withdrawal_durability"]["schedule"]["required_assessments"]}
    )
    if not _json_exact_equal(summaries[DURABILITY_DOMAIN].get("scheduled_post_withdrawal_times"), d7_expected_times):
        raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: scheduled_post_withdrawal_times mismatch")
    gates = report["evidence_gates"]
    expected_reasons = [f"{domain}: {reason}" for domain in EMPIRICAL_DOMAINS for reason in gates[domain]["blocking_reasons"]]
    if list(report["research_completeness"].get("blocking_reasons", ())) != expected_reasons:
        raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: research_completeness.blocking_reasons mismatch")
    for domain in EMPIRICAL_DOMAINS:
        entry = ledger[DOMAIN_LEDGER_KEYS[domain]]
        _, exp_unit_count = _arm_accounting(entry, report)
        if summaries[domain].get("independent_unit_count") != exp_unit_count:
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: domain_summaries.{domain}.independent_unit_count mismatch")
    # D6 hazard control mirrors
    d6_entry = ledger["oncogenic_outcomes"]
    d6_summary = summaries[ONCOGENIC_DOMAIN]
    arms_by_id = {item["arm_id"]: item for item in report["arms"]}
    expected_hazard_arms = sorted(
        arm_id for arm_id in d6_entry["comparator_arm_ids"]
        if arms_by_id.get(arm_id, {}).get("control_class") == "positive_hazard_reference"
    )
    if expected_hazard_arms or "hazard_control_assessments" in d6_entry:
        if d6_summary.get("hazard_control_arm_ids") != expected_hazard_arms:
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: hazard_control_arm_ids mismatch")
        if not _json_exact_equal(d6_summary.get("hazard_control_assessments"), d6_entry.get("hazard_control_assessments", [])):
            raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: hazard_control_assessments mismatch")
        if report.get("model_class") != "human":
            assess_by_arm = {item["arm_id"]: item for item in d6_entry.get("hazard_control_assessments", ())}
            outcomes = d6_summary.get("hazard_control_outcomes")
            if not isinstance(outcomes, Sequence) or isinstance(outcomes, (str, bytes)):
                raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: hazard_control_outcomes invalid")
            expected_arms_with_assess = [arm_id for arm_id in expected_hazard_arms if arm_id in assess_by_arm]
            if [row.get("arm_id") for row in outcomes] != expected_arms_with_assess:
                raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: hazard_control_outcomes arms mismatch")
            for row in outcomes:
                assessment = assess_by_arm[row["arm_id"]]
                if (
                    row.get("hazard_kind") != assessment.get("hazard_kind")
                    or row.get("applicable_modalities") != sorted(assessment.get("applicable_modalities", ()))
                    or row.get("reference_status") != assessment.get("reference_status")
                    or row.get("expected_lesion_kinds") != sorted(assessment.get("expected_lesion_kinds", ()))
                    or row.get("expected_lesion_confirmed_flag") != assessment.get("expected_lesion_confirmed")
                ):
                    raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: hazard_control_outcomes mismatch")
    # D7 durability outcome & survivor mirrors
    d7_entry = ledger["post_withdrawal_durability"]
    d7_summary = summaries[DURABILITY_DOMAIN]
    d7_selected_arms = sorted(d7_entry["treated_arm_ids"] + d7_entry["comparator_arm_ids"])
    d7_attrition = d7_entry["attrition_accounting"]
    d7_arm_rows = {row["arm_id"]: row for row in d7_attrition["arms"]}
    d7_unit_rows = {(row["unit_id"], row["arm_id"]): row for row in d7_attrition["units"]}
    expected_vis = {
        "arm_counts": [
            {
                "arm_id": arm_id,
                "nonresponse": (d7_arm_rows.get(arm_id) or {}).get("nonresponse"),
                "rebound": (d7_arm_rows.get(arm_id) or {}).get("rebound"),
                "loss_of_effect": (d7_arm_rows.get(arm_id) or {}).get("loss_of_effect"),
            }
            for arm_id in d7_selected_arms
        ],
        "unit_outcomes": [
            {
                "arm_id": arm_id,
                "unit_id": unit_id,
                "nonresponse": row["nonresponse"],
                "rebound": row["rebound"],
                "loss_of_effect": row["loss_of_effect"],
            }
            for (unit_id, arm_id), row in sorted(d7_unit_rows.items())
            if any(row.get(flag) is True for flag in ("nonresponse", "rebound", "loss_of_effect"))
        ],
        "valid_outcomes_are_visible_not_blocking": True,
    }
    if not _json_exact_equal(d7_summary.get("visible_outcome_summary"), expected_vis):
        raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: visible_outcome_summary mismatch")
    endpoints_by_id = {ep["endpoint_id"]: ep for ep in report["endpoints"]}
    surv_role = d7_summary.get("survivor_subsets_by_arm_role", {})
    surv_ep = d7_summary.get("survivor_subsets_by_arm_endpoint", {})
    for pair in d7_summary.get("required_mapped_endpoint_pairs", ()):
        ep_id = pair["d7_endpoint_id"]
        role = endpoints_by_id[ep_id]["role"]
        for arm_id in d7_selected_arms:
            ep_units = surv_ep.get(f"{arm_id}|{ep_id}")
            role_units = surv_role.get(f"{arm_id}|{role}")
            if ep_units != role_units:
                raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: survivor_subsets_by_arm_role mismatch")
    # Resource usage mirrors
    ru = report["resource_usage"]
    rc_ru = ru.get("required_combinations", {})
    if rc_ru.get("charged_before_required_combination_match") is not True or rc_ru.get("charge_scope") != "required-combination loops only; observation lookups are budgeted separately":
        raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: resource_usage.required_combinations metadata mismatch")
    if rc_ru.get("used") != sum(rc_ru.get("by_domain", {}).values()):
        raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: resource_usage.required_combinations sum mismatch")
    ol_ru = ru.get("observation_lookups", {})
    if (
        ol_ru.get("charged_before_bucket_materialization") is not True
        or "charged_before_match_materialization" in ol_ru
        or ol_ru.get("charge_scope") != "all _ObservationIndex.match calls before bucket access"
        or ol_ru.get("used") != sum(ol_ru.get("by_domain", {}).values())
        or ol_ru.get("used") != ol_ru.get("match_calls")
        or ol_ru.get("indexed_observations") != len(report["observations"])
    ):
        raise ValueError(f"source native report {label} structural/mirror invariants are inconsistent: resource_usage.observation_lookups mismatch")


def _report_spec() -> _empirical_core.EmpiricalReportSpec:
    return _empirical_core.EmpiricalReportSpec(
        schema_id=SCHEMA_ID,
        label="pigmentation-evidence native identities",
        analysis_kind="offline_deterministic_pigmentation_independent_unit_evidence_accounting",
        domains=EMPIRICAL_DOMAINS,
        domain_ledger_keys=DOMAIN_LEDGER_KEYS,
        required_report_keys=(
            "dataset_id", "scope_id", "species_id", "model_class", "intended_use", "time_unit",
            "dataset_provenance", "intervention_metadata", "target_tissue", "target_site",
            "sites", "compartments", "independent_units", "arms", "endpoints", "assays",
            "clones", "qc_records", "observations", "evidence_ledger", "limitations",
        ),
        registry_fields=(
            "sites", "compartments", "independent_units", "arms", "endpoints", "assays",
            "clones", "qc_records", "observations",
        ),
        object_fields=(
            "dataset_provenance", "intervention_metadata", "target_tissue", "target_site", "evidence_ledger",
        ),
        claim_keys=tuple(sorted(READINESS_KEYS)),
        expected_claim_gate_reasons=(
            NONCLAIMS["pigmentation_evidence_completeness_not_cosmetic_efficacy_or_clinical_readiness"],
            NONCLAIMS["direct_measured_provenance_unverified"],
        ),
        input_summary_count_keys={
            "site_count": "sites",
            "compartment_count": "compartments",
            "independent_unit_count": "independent_units",
            "arm_count": "arms",
            "endpoint_count": "endpoints",
            "assay_count": "assays",
            "clone_count": "clones",
            "observation_count": "observations",
            "qc_record_count": "qc_records",
        },
        resource_usage_count_keys={
            "sites": "sites",
            "compartments": "compartments",
            "independent_units": "independent_units",
            "arms": "arms",
            "endpoints": "endpoints",
            "assays": "assays",
            "clones": "clones",
            "qc_records": "qc_records",
            "observations": "observations",
        },
        limit_keys={
            "input_bytes": "MAX_INPUT_BYTES",
            "json_nesting": "MAX_JSON_NESTING",
            "sites": "MAX_SITES",
            "compartments": "MAX_COMPARTMENTS",
            "independent_units": "MAX_UNITS",
            "arms": "MAX_ARMS",
            "endpoints": "MAX_ENDPOINTS",
            "assays": "MAX_ASSAYS",
            "clones": "MAX_CLONES",
            "qc_records": "MAX_QC_RECORDS",
            "observations": "MAX_OBSERVATIONS",
            "observations_per_unit": "MAX_OBSERVATIONS_PER_UNIT",
            "color_channels": "MAX_COLOR_CHANNELS",
            "schedule_assessments": "MAX_SCHEDULE_ASSESSMENTS",
            "required_combinations": "MAX_REQUIRED_COMBINATIONS",
            "observation_lookups": "MAX_OBSERVATION_LOOKUPS",
            "blocking_reasons": "MAX_BLOCKING_REASONS",
            "gaps_retained": "MAX_GAPS_RETAINED",
            "serialized_output_bytes": "MAX_OUTPUT_BYTES",
        },
        era="era_a",
        extra_verifier=_verify_pigmentation_mirrors,
    )


def _validate_emitted_report(document: Mapping[str, Any], *, source_id: str = "native report") -> dict[str, Any]:
    """Structurally verify an emitted pigmentation-evidence report without invoking ``_build_report``."""
    _empirical_core.verify_emitted_report_v1(
        document,
        _report_spec(),
        source_id=source_id,
        limits={
            "MAX_INPUT_BYTES": MAX_INPUT_BYTES,
            "MAX_JSON_NESTING": MAX_JSON_NESTING,
            "MAX_SITES": MAX_SITES,
            "MAX_COMPARTMENTS": MAX_COMPARTMENTS,
            "MAX_UNITS": MAX_UNITS,
            "MAX_ARMS": MAX_ARMS,
            "MAX_ENDPOINTS": MAX_ENDPOINTS,
            "MAX_ASSAYS": MAX_ASSAYS,
            "MAX_CLONES": MAX_CLONES,
            "MAX_QC_RECORDS": MAX_QC_RECORDS,
            "MAX_OBSERVATIONS": MAX_OBSERVATIONS,
            "MAX_OBSERVATIONS_PER_UNIT": MAX_OBSERVATIONS_PER_UNIT,
            "MAX_COLOR_CHANNELS": MAX_COLOR_CHANNELS,
            "MAX_SCHEDULE_ASSESSMENTS": MAX_SCHEDULE_ASSESSMENTS,
            "MAX_REQUIRED_COMBINATIONS": MAX_REQUIRED_COMBINATIONS,
            "MAX_OBSERVATION_LOOKUPS": MAX_OBSERVATION_LOOKUPS,
            "MAX_BLOCKING_REASONS": MAX_BLOCKING_REASONS,
            "MAX_GAPS_RETAINED": MAX_GAPS_RETAINED,
            "MAX_OUTPUT_BYTES": MAX_OUTPUT_BYTES,
        },
        nonclaims=NONCLAIMS,
        limitations=LIMITATIONS,
    )
    return document


def encode_pigmentation_evidence(report: Mapping[str, Any], *, validate: bool = False) -> bytes:
    """Encode bounded deterministic sorted strict-finite JSON plus one newline."""
    encoder = json.JSONEncoder(indent=2, sort_keys=True, allow_nan=False)
    encoded = bytearray()
    for chunk in encoder.iterencode(report):
        chunk_bytes = chunk.encode("utf-8")
        if len(encoded) + len(chunk_bytes) + 1 > MAX_OUTPUT_BYTES:
            raise ValueError(f"pigmentation-evidence report exceeds {MAX_OUTPUT_BYTES} serialized bytes")
        encoded.extend(chunk_bytes)
    encoded.extend(b"\n")
    if validate and isinstance(report, Mapping) and "schema_id" in report:
        _validate_emitted_report(report)
    return bytes(encoded)
