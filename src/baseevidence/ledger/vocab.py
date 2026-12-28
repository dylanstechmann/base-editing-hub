"""Shared domain, selector, nonclaim, and blocking vocabularies for the safety ledger."""

from __future__ import annotations

import re

from baseevidence.chromatin_multiomic_empirical import (
    CHROMATIN_STATE_DOMAIN as EMPIRICAL_CHROMATIN_STATE_DOMAIN,
)
from baseevidence.chromatin_multiomic_empirical import (
    DURABILITY_DOMAIN as EMPIRICAL_CHROMATIN_DURABILITY_DOMAIN,
)
from baseevidence.chromatin_multiomic_empirical import (
    FUNCTION_DOMAIN as EMPIRICAL_CHROMATIN_FUNCTION_DOMAIN,
)
from baseevidence.chromatin_multiomic_empirical import (
    LINEAGE_DOMAIN as EMPIRICAL_LINEAGE_DOMAIN,
)
from baseevidence.chromatin_multiomic_empirical import (
    OFF_TARGET_DOMAIN as EMPIRICAL_OFF_TARGET_DOMAIN,
)
from baseevidence.chromatin_multiomic_empirical import (
    ONCOGENIC_DOMAIN as EMPIRICAL_CHROMATIN_ONCOGENIC_DOMAIN,
)
from baseevidence.chromatin_multiomic_empirical import (
    SCHEMA_ID as CHROMATIN_MULTIOMIC_EMPIRICAL_SCHEMA,
)
from baseevidence.chromatin_multiomic_empirical import (
    TRANSCRIPTION_DOMAIN as EMPIRICAL_TRANSCRIPTION_DOMAIN,
)
from baseevidence.clonal_dynamics import SCHEMA_ID as CLONAL_SCHEMA
from baseevidence.clonal_spatial_empirical import (
    CLONE_CELL_DOMAIN as EMPIRICAL_CLONE_CELL_DOMAIN,
)
from baseevidence.clonal_spatial_empirical import (
    DURABILITY_DOMAIN as EMPIRICAL_DURABILITY_DOMAIN,
)
from baseevidence.clonal_spatial_empirical import (
    FUNCTION_DOMAIN as EMPIRICAL_FUNCTION_DOMAIN,
)
from baseevidence.clonal_spatial_empirical import (
    ONCOGENIC_DOMAIN as EMPIRICAL_ONCOGENIC_DOMAIN,
)
from baseevidence.clonal_spatial_empirical import (
    REGIONAL_SAMPLING_DOMAIN as EMPIRICAL_REGIONAL_SAMPLING_DOMAIN,
)
from baseevidence.clonal_spatial_empirical import (
    SCHEMA_ID as CLONAL_SPATIAL_EMPIRICAL_SCHEMA,
)
from baseevidence.combination_interaction_empirical import (
    ANALYSIS_KIND as COMBINATION_INTERACTION_EMPIRICAL_ANALYSIS_KIND,
)
from baseevidence.combination_interaction_empirical import D1 as EMPIRICAL_COMBINATION_D1
from baseevidence.combination_interaction_empirical import D2 as EMPIRICAL_COMBINATION_D2
from baseevidence.combination_interaction_empirical import D3 as EMPIRICAL_COMBINATION_D3
from baseevidence.combination_interaction_empirical import D4 as EMPIRICAL_COMBINATION_D4
from baseevidence.combination_interaction_empirical import D5 as EMPIRICAL_COMBINATION_D5
from baseevidence.combination_interaction_empirical import (
    DOMAIN_LEDGER_KEYS as COMBINATION_INTERACTION_DOMAIN_LEDGER_KEYS,
)
from baseevidence.combination_interaction_empirical import (
    LIMITATIONS as COMBINATION_INTERACTION_NATIVE_LIMITATIONS,
)
from baseevidence.combination_interaction_empirical import (
    NONCLAIMS as COMBINATION_INTERACTION_EMPIRICAL_NONCLAIMS,
)
from baseevidence.combination_interaction_empirical import (
    SCHEMA_ID as COMBINATION_INTERACTION_EMPIRICAL_SCHEMA,
)
from baseevidence.combination_interaction_empirical import (
    SCOPE_KEY as COMBINATION_INTERACTION_SCOPE_KEY,
)
from baseevidence.delivery_cell_coverage_empirical import (
    ANALYSIS_KIND as DELIVERY_CELL_COVERAGE_EMPIRICAL_ANALYSIS_KIND,
)
from baseevidence.delivery_cell_coverage_empirical import D1 as EMPIRICAL_DELIVERY_D1
from baseevidence.delivery_cell_coverage_empirical import D2 as EMPIRICAL_DELIVERY_D2
from baseevidence.delivery_cell_coverage_empirical import D3 as EMPIRICAL_DELIVERY_D3
from baseevidence.delivery_cell_coverage_empirical import D4 as EMPIRICAL_DELIVERY_D4
from baseevidence.delivery_cell_coverage_empirical import D5 as EMPIRICAL_DELIVERY_D5
from baseevidence.delivery_cell_coverage_empirical import D6 as EMPIRICAL_DELIVERY_D6
from baseevidence.delivery_cell_coverage_empirical import (
    DOMAIN_LEDGER_KEYS as DELIVERY_CELL_COVERAGE_DOMAIN_LEDGER_KEYS,
)
from baseevidence.delivery_cell_coverage_empirical import (
    EMPIRICAL_DOMAINS as DELIVERY_CELL_COVERAGE_NATIVE_DOMAINS,
)
from baseevidence.delivery_cell_coverage_empirical import (
    LIMITATIONS as DELIVERY_CELL_COVERAGE_NATIVE_LIMITATIONS,
)
from baseevidence.delivery_cell_coverage_empirical import (
    MAXIMUM_POSITIVE_CLAIM as DELIVERY_CELL_COVERAGE_MAXIMUM_POSITIVE_CLAIM,
)
from baseevidence.delivery_cell_coverage_empirical import (
    NONCLAIMS as DELIVERY_CELL_COVERAGE_EMPIRICAL_NONCLAIMS,
)
from baseevidence.delivery_cell_coverage_empirical import (
    SCHEMA_ID as DELIVERY_CELL_COVERAGE_EMPIRICAL_SCHEMA,
)
from baseevidence.delivery_cell_coverage_empirical import (
    SCOPE_KEY as DELIVERY_CELL_COVERAGE_SCOPE_KEY,
)
from baseevidence.epigenetic_calibration import SCHEMA_ID as CALIBRATION_SCHEMA
from baseevidence.epigenetic_dynamics import SCHEMA_ID as EPIGENETIC_SCHEMA
from baseevidence.genomic_instability_oncogenic_empirical import (
    ANALYSIS_KIND as GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_ANALYSIS_KIND,
)
from baseevidence.genomic_instability_oncogenic_empirical import D1 as EMPIRICAL_GENOMIC_D1
from baseevidence.genomic_instability_oncogenic_empirical import D2 as EMPIRICAL_GENOMIC_D2
from baseevidence.genomic_instability_oncogenic_empirical import D3 as EMPIRICAL_GENOMIC_D3
from baseevidence.genomic_instability_oncogenic_empirical import D4 as EMPIRICAL_GENOMIC_D4
from baseevidence.genomic_instability_oncogenic_empirical import D5 as EMPIRICAL_GENOMIC_D5
from baseevidence.genomic_instability_oncogenic_empirical import D6 as EMPIRICAL_GENOMIC_D6
from baseevidence.genomic_instability_oncogenic_empirical import (
    EMPIRICAL_DOMAINS as GENOMIC_INSTABILITY_ONCOGENIC_NATIVE_DOMAINS,
)
from baseevidence.genomic_instability_oncogenic_empirical import (
    LIMITATIONS as GENOMIC_INSTABILITY_ONCOGENIC_NATIVE_LIMITATIONS,
)
from baseevidence.genomic_instability_oncogenic_empirical import (
    MAXIMUM_POSITIVE_CLAIM as GENOMIC_INSTABILITY_ONCOGENIC_MAXIMUM_POSITIVE_CLAIM,
)
from baseevidence.genomic_instability_oncogenic_empirical import (
    NONCLAIMS as GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_NONCLAIMS,
)
from baseevidence.genomic_instability_oncogenic_empirical import (
    SCHEMA_ID as GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA,
)
from baseevidence.genomic_instability_oncogenic_empirical import (
    SCOPE_KEY as GENOMIC_INSTABILITY_ONCOGENIC_SCOPE_KEY,
)
from baseevidence.immune_pathology_empirical import (
    ANALYSIS_KIND as IMMUNE_PATHOLOGY_EMPIRICAL_ANALYSIS_KIND,
)
from baseevidence.immune_pathology_empirical import D1 as EMPIRICAL_IMMUNE_D1
from baseevidence.immune_pathology_empirical import D2 as EMPIRICAL_IMMUNE_D2
from baseevidence.immune_pathology_empirical import D3 as EMPIRICAL_IMMUNE_D3
from baseevidence.immune_pathology_empirical import D4 as EMPIRICAL_IMMUNE_D4
from baseevidence.immune_pathology_empirical import D5 as EMPIRICAL_IMMUNE_D5
from baseevidence.immune_pathology_empirical import D6 as EMPIRICAL_IMMUNE_D6
from baseevidence.immune_pathology_empirical import (
    LIMITATIONS as IMMUNE_PATHOLOGY_NATIVE_LIMITATIONS,
)
from baseevidence.immune_pathology_empirical import (
    NONCLAIMS as IMMUNE_PATHOLOGY_EMPIRICAL_NONCLAIMS,
)
from baseevidence.immune_pathology_empirical import (
    SCHEMA_ID as IMMUNE_PATHOLOGY_EMPIRICAL_SCHEMA,
)
from baseevidence.longevity_aging_empirical import (
    ANALYSIS_KIND as LONGEVITY_AGING_EMPIRICAL_ANALYSIS_KIND,
)
from baseevidence.longevity_aging_empirical import D1 as EMPIRICAL_LONGEVITY_D1
from baseevidence.longevity_aging_empirical import D2 as EMPIRICAL_LONGEVITY_D2
from baseevidence.longevity_aging_empirical import D3 as EMPIRICAL_LONGEVITY_D3
from baseevidence.longevity_aging_empirical import D4 as EMPIRICAL_LONGEVITY_D4
from baseevidence.longevity_aging_empirical import D5 as EMPIRICAL_LONGEVITY_D5
from baseevidence.longevity_aging_empirical import (
    DOMAIN_LEDGER_KEYS as LONGEVITY_AGING_DOMAIN_LEDGER_KEYS,
)
from baseevidence.longevity_aging_empirical import (
    LIMITATIONS as LONGEVITY_AGING_NATIVE_LIMITATIONS,
)
from baseevidence.longevity_aging_empirical import (
    NONCLAIMS as LONGEVITY_AGING_EMPIRICAL_NONCLAIMS,
)
from baseevidence.longevity_aging_empirical import (
    SCHEMA_ID as LONGEVITY_AGING_EMPIRICAL_SCHEMA,
)
from baseevidence.organismal_exposure_empirical import (
    ANALYSIS_KIND as ORGANISMAL_EXPOSURE_EMPIRICAL_ANALYSIS_KIND,
)
from baseevidence.organismal_exposure_empirical import D1 as EMPIRICAL_EXPOSURE_D1
from baseevidence.organismal_exposure_empirical import D2 as EMPIRICAL_EXPOSURE_D2
from baseevidence.organismal_exposure_empirical import D3 as EMPIRICAL_EXPOSURE_D3
from baseevidence.organismal_exposure_empirical import D4 as EMPIRICAL_EXPOSURE_D4
from baseevidence.organismal_exposure_empirical import D5 as EMPIRICAL_EXPOSURE_D5
from baseevidence.organismal_exposure_empirical import D6 as EMPIRICAL_EXPOSURE_D6
from baseevidence.organismal_exposure_empirical import (
    LIMITATIONS as ORGANISMAL_EXPOSURE_NATIVE_LIMITATIONS,
)
from baseevidence.organismal_exposure_empirical import (
    NONCLAIMS as ORGANISMAL_EXPOSURE_EMPIRICAL_NONCLAIMS,
)
from baseevidence.organismal_exposure_empirical import (
    SCHEMA_ID as ORGANISMAL_EXPOSURE_EMPIRICAL_SCHEMA,
)
from baseevidence.organismal_function_empirical import (
    ADVERSE_DOMAIN as EMPIRICAL_ORGANISMAL_ADVERSE_DOMAIN,
)
from baseevidence.organismal_function_empirical import (
    CARDIOPULMONARY_DOMAIN as EMPIRICAL_ORGANISMAL_CARDIOPULMONARY_DOMAIN,
)
from baseevidence.organismal_function_empirical import (
    DURABILITY_DOMAIN as EMPIRICAL_ORGANISMAL_DURABILITY_DOMAIN,
)
from baseevidence.organismal_function_empirical import (
    IMMUNE_DOMAIN as EMPIRICAL_ORGANISMAL_IMMUNE_DOMAIN,
)
from baseevidence.organismal_function_empirical import (
    METABOLIC_DOMAIN as EMPIRICAL_ORGANISMAL_METABOLIC_DOMAIN,
)
from baseevidence.organismal_function_empirical import (
    NEUROCOGNITIVE_DOMAIN as EMPIRICAL_ORGANISMAL_NEUROCOGNITIVE_DOMAIN,
)
from baseevidence.organismal_function_empirical import (
    NEUROMUSCULAR_DOMAIN as EMPIRICAL_ORGANISMAL_NEUROMUSCULAR_DOMAIN,
)
from baseevidence.organismal_function_empirical import (
    SCHEMA_ID as ORGANISMAL_FUNCTION_EMPIRICAL_SCHEMA,
)
from baseevidence.pigmentation_dynamics import SCHEMA_ID as PIGMENTATION_SCHEMA
from baseevidence.pigmentation_empirical import (
    BASELINE_GENERIC as EMPIRICAL_PIGMENTATION_BASELINE_MEASUREMENT,
)
from baseevidence.pigmentation_empirical import (
    CLONAL_DOMAIN as EMPIRICAL_PIGMENTATION_CLONAL_DOMAIN,
)
from baseevidence.pigmentation_empirical import (
    D3_CLONE_PARTITION_ROLE as EMPIRICAL_PIGMENTATION_CLONE_PARTITION_ROLE,
)
from baseevidence.pigmentation_empirical import (
    D3_SPATIAL_COVERAGE_ROLE as EMPIRICAL_PIGMENTATION_SPATIAL_COVERAGE_ROLE,
)
from baseevidence.pigmentation_empirical import (
    DURABILITY_DOMAIN as EMPIRICAL_PIGMENTATION_DURABILITY_DOMAIN,
)
from baseevidence.pigmentation_empirical import (
    FINAL_GENERIC as EMPIRICAL_PIGMENTATION_FINAL_MEASUREMENT,
)
from baseevidence.pigmentation_empirical import (
    GENOMIC_DOMAIN as EMPIRICAL_PIGMENTATION_GENOMIC_DOMAIN,
)
from baseevidence.pigmentation_empirical import (
    MELANOCYTE_DOMAIN as EMPIRICAL_PIGMENTATION_MELANOCYTE_DOMAIN,
)
from baseevidence.pigmentation_empirical import (
    ONCOGENIC_DOMAIN as EMPIRICAL_PIGMENTATION_ONCOGENIC_DOMAIN,
)
from baseevidence.pigmentation_empirical import (
    POST_WITHDRAWAL_MEASUREMENT as EMPIRICAL_PIGMENTATION_POST_WITHDRAWAL_MEASUREMENT,
)
from baseevidence.pigmentation_empirical import (
    SCHEMA_ID as PIGMENTATION_EMPIRICAL_SCHEMA,
)
from baseevidence.pigmentation_empirical import (
    TISSUE_FUNCTION_DOMAIN as EMPIRICAL_PIGMENTATION_TISSUE_FUNCTION_DOMAIN,
)
from baseevidence.pigmentation_empirical import (
    VISIBLE_COLOR_DOMAIN as EMPIRICAL_PIGMENTATION_VISIBLE_COLOR_DOMAIN,
)
from baseevidence.plant_regeneration_generational_empirical import (
    ANALYSIS_KIND as PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_ANALYSIS_KIND,
)
from baseevidence.plant_regeneration_generational_empirical import D1 as EMPIRICAL_PLANT_D1
from baseevidence.plant_regeneration_generational_empirical import D2 as EMPIRICAL_PLANT_D2
from baseevidence.plant_regeneration_generational_empirical import D3 as EMPIRICAL_PLANT_D3
from baseevidence.plant_regeneration_generational_empirical import D4 as EMPIRICAL_PLANT_D4
from baseevidence.plant_regeneration_generational_empirical import D5 as EMPIRICAL_PLANT_D5
from baseevidence.plant_regeneration_generational_empirical import D6 as EMPIRICAL_PLANT_D6
from baseevidence.plant_regeneration_generational_empirical import D7 as EMPIRICAL_PLANT_D7
from baseevidence.plant_regeneration_generational_empirical import (
    DOMAIN_LEDGER_KEYS as PLANT_REGENERATION_GENERATIONAL_DOMAIN_LEDGER_KEYS,
)
from baseevidence.plant_regeneration_generational_empirical import (
    LIMITATIONS as PLANT_REGENERATION_GENERATIONAL_NATIVE_LIMITATIONS,
)
from baseevidence.plant_regeneration_generational_empirical import (
    NONCLAIMS as PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_NONCLAIMS,
)
from baseevidence.plant_regeneration_generational_empirical import (
    SCHEMA_ID as PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_SCHEMA,
)
from baseevidence.regenerative_repair_empirical import (
    ANALYSIS_KIND as REGENERATIVE_REPAIR_EMPIRICAL_ANALYSIS_KIND,
)
from baseevidence.regenerative_repair_empirical import D1 as EMPIRICAL_REGENERATIVE_D1
from baseevidence.regenerative_repair_empirical import D2 as EMPIRICAL_REGENERATIVE_D2
from baseevidence.regenerative_repair_empirical import D3 as EMPIRICAL_REGENERATIVE_D3
from baseevidence.regenerative_repair_empirical import D4 as EMPIRICAL_REGENERATIVE_D4
from baseevidence.regenerative_repair_empirical import D5 as EMPIRICAL_REGENERATIVE_D5
from baseevidence.regenerative_repair_empirical import D6 as EMPIRICAL_REGENERATIVE_D6
from baseevidence.regenerative_repair_empirical import D7 as EMPIRICAL_REGENERATIVE_D7
from baseevidence.regenerative_repair_empirical import (
    DOMAIN_LEDGER_KEYS as REGENERATIVE_REPAIR_DOMAIN_LEDGER_KEYS,
)
from baseevidence.regenerative_repair_empirical import (
    LIMITATIONS as REGENERATIVE_REPAIR_NATIVE_LIMITATIONS,
)
from baseevidence.regenerative_repair_empirical import (
    NONCLAIMS as REGENERATIVE_REPAIR_EMPIRICAL_NONCLAIMS,
)
from baseevidence.regenerative_repair_empirical import (
    SCHEMA_ID as REGENERATIVE_REPAIR_EMPIRICAL_SCHEMA,
)
from baseevidence.regenerative_repair_empirical import (
    SCOPE_KEY as REGENERATIVE_REPAIR_SCOPE_KEY,
)
from baseevidence.reproductive_developmental_empirical import (
    ANALYSIS_KIND as REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_ANALYSIS_KIND,
)
from baseevidence.reproductive_developmental_empirical import D1 as EMPIRICAL_REPRODUCTIVE_D1
from baseevidence.reproductive_developmental_empirical import D2 as EMPIRICAL_REPRODUCTIVE_D2
from baseevidence.reproductive_developmental_empirical import D3 as EMPIRICAL_REPRODUCTIVE_D3
from baseevidence.reproductive_developmental_empirical import D4 as EMPIRICAL_REPRODUCTIVE_D4
from baseevidence.reproductive_developmental_empirical import D5 as EMPIRICAL_REPRODUCTIVE_D5
from baseevidence.reproductive_developmental_empirical import D6 as EMPIRICAL_REPRODUCTIVE_D6
from baseevidence.reproductive_developmental_empirical import D7 as EMPIRICAL_REPRODUCTIVE_D7
from baseevidence.reproductive_developmental_empirical import D8 as EMPIRICAL_REPRODUCTIVE_D8
from baseevidence.reproductive_developmental_empirical import (
    DOMAIN_LEDGER_KEYS as REPRODUCTIVE_DEVELOPMENTAL_DOMAIN_LEDGER_KEYS,
)
from baseevidence.reproductive_developmental_empirical import (
    LIMITATIONS as REPRODUCTIVE_DEVELOPMENTAL_NATIVE_LIMITATIONS,
)
from baseevidence.reproductive_developmental_empirical import (
    NONCLAIMS as REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_NONCLAIMS,
)
from baseevidence.reproductive_developmental_empirical import (
    SCHEMA_ID as REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_SCHEMA,
)
from baseevidence.spatial_clonal_dynamics import SCHEMA_ID as SPATIAL_SCHEMA

SHA256_RE = re.compile(r"[0-9a-f]{64}\Z")
DELIVERY_PLAN_BINDING_FIELD = "_delivery_plan_binding"

CLONAL_DOMAIN = "clonal_dynamics.model_output"  # SECRETS-GUARD-IGNORE: schema vocabulary
SPATIAL_DOMAIN = "spatial_clonal_dynamics.model_output"  # SECRETS-GUARD-IGNORE: schema vocabulary
EPIGENETIC_DOMAIN = "epigenetic_dynamics.model_output"  # SECRETS-GUARD-IGNORE: schema vocabulary
CALIBRATION_DOMAINS = {
    "chromatin_longitudinal": "epigenetic_calibration.chromatin_longitudinal",
    "lineage_identity": "epigenetic_calibration.lineage_identity",
    "oncogenic_safety": "epigenetic_calibration.oncogenic_safety",
    "tissue_function": "epigenetic_calibration.tissue_function",
    "post_withdrawal_durability": "epigenetic_calibration.post_withdrawal_durability",
}
PIGMENTATION_DOMAINS = {
    "editing_spatial_coverage": "pigmentation_dynamics.editing_spatial_coverage",
    "exposure_phenotype_measurement": "pigmentation_dynamics.exposure_phenotype_measurement",
    "oncogenic_outcomes": "pigmentation_dynamics.oncogenic_outcomes",
}
CLONAL_SPATIAL_EMPIRICAL_DOMAINS = {
    "clone_cell_counts": EMPIRICAL_CLONE_CELL_DOMAIN,
    "regional_sampling": EMPIRICAL_REGIONAL_SAMPLING_DOMAIN,
    "oncogenic_outcomes": EMPIRICAL_ONCOGENIC_DOMAIN,
    "tissue_function": EMPIRICAL_FUNCTION_DOMAIN,
    "post_withdrawal_durability": EMPIRICAL_DURABILITY_DOMAIN,
}
CHROMATIN_MULTIOMIC_EMPIRICAL_DOMAINS = {
    "chromatin_state": EMPIRICAL_CHROMATIN_STATE_DOMAIN,
    "off_target_chromatin_changes": EMPIRICAL_OFF_TARGET_DOMAIN,
    "transcriptional_translational_effects": EMPIRICAL_TRANSCRIPTION_DOMAIN,
    "lineage_specificity": EMPIRICAL_LINEAGE_DOMAIN,
    "oncogenic_outcomes": EMPIRICAL_CHROMATIN_ONCOGENIC_DOMAIN,
    "tissue_function": EMPIRICAL_CHROMATIN_FUNCTION_DOMAIN,
    "post_withdrawal_durability": EMPIRICAL_CHROMATIN_DURABILITY_DOMAIN,
}
ORGANISMAL_FUNCTION_EMPIRICAL_DOMAINS = {
    "neuromuscular_function": EMPIRICAL_ORGANISMAL_NEUROMUSCULAR_DOMAIN,
    "cardiopulmonary_reserve": EMPIRICAL_ORGANISMAL_CARDIOPULMONARY_DOMAIN,
    "metabolic_homeostasis": EMPIRICAL_ORGANISMAL_METABOLIC_DOMAIN,
    "immune_competence": EMPIRICAL_ORGANISMAL_IMMUNE_DOMAIN,
    "neurocognitive_function": EMPIRICAL_ORGANISMAL_NEUROCOGNITIVE_DOMAIN,
    "adverse_outcomes": EMPIRICAL_ORGANISMAL_ADVERSE_DOMAIN,
    "post_withdrawal_durability": EMPIRICAL_ORGANISMAL_DURABILITY_DOMAIN,
}
ORGANISMAL_EXPOSURE_EMPIRICAL_DOMAINS = {
    "administered_dose_accounting": EMPIRICAL_EXPOSURE_D1,
    "whole_organism_exposure": EMPIRICAL_EXPOSURE_D2,
    "target_site_exposure": EMPIRICAL_EXPOSURE_D3,
    "off_target_biodistribution": EMPIRICAL_EXPOSURE_D4,
    "persistence_and_clearance": EMPIRICAL_EXPOSURE_D5,
    "excretion_shedding_and_environmental_release": EMPIRICAL_EXPOSURE_D6,
}
IMMUNE_PATHOLOGY_EMPIRICAL_DOMAINS = {
    "acute_systemic_and_local_reactogenicity": EMPIRICAL_IMMUNE_D1,
    "antigen_specific_humoral_immunogenicity": EMPIRICAL_IMMUNE_D2,
    "antigen_specific_cellular_and_graft_immunity": EMPIRICAL_IMMUNE_D3,
    "hematologic_and_lymphoid_injury": EMPIRICAL_IMMUNE_D4,
    "immune_mediated_organ_pathology": EMPIRICAL_IMMUNE_D5,
    "post_cessation_resolution_and_rechallenge": EMPIRICAL_IMMUNE_D6,
}
PIGMENTATION_EMPIRICAL_DOMAINS = {
    "visible_color_phenotype": EMPIRICAL_PIGMENTATION_VISIBLE_COLOR_DOMAIN,
    "melanocyte_and_melanin_state": EMPIRICAL_PIGMENTATION_MELANOCYTE_DOMAIN,
    "clonal_spatial_distribution": EMPIRICAL_PIGMENTATION_CLONAL_DOMAIN,
    "genomic_chromatin_safety": EMPIRICAL_PIGMENTATION_GENOMIC_DOMAIN,
    "tissue_specific_function": EMPIRICAL_PIGMENTATION_TISSUE_FUNCTION_DOMAIN,
    "oncogenic_outcomes": EMPIRICAL_PIGMENTATION_ONCOGENIC_DOMAIN,
    "post_withdrawal_durability": EMPIRICAL_PIGMENTATION_DURABILITY_DOMAIN,
}
REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_DOMAINS = {
    "parental_fertility_and_reproductive_function": EMPIRICAL_REPRODUCTIVE_D1,
    "germline_editing_and_reproductive_lineage": EMPIRICAL_REPRODUCTIVE_D2,
    "mating_conception_and_in_utero_pregnancy": EMPIRICAL_REPRODUCTIVE_D3,
    "ex_utero_embryo_and_fetal_support": EMPIRICAL_REPRODUCTIVE_D4,
    "pregnancy_loss_and_developmental_attrition": EMPIRICAL_REPRODUCTIVE_D5,
    "birth_and_litter_outcomes": EMPIRICAL_REPRODUCTIVE_D6,
    "offspring_growth_and_development": EMPIRICAL_REPRODUCTIVE_D7,
    "offspring_fertility_and_multigenerational_reproduction": EMPIRICAL_REPRODUCTIVE_D8,
}
if REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_DOMAINS != {
    ledger_key: domain for domain, ledger_key in REPRODUCTIVE_DEVELOPMENTAL_DOMAIN_LEDGER_KEYS.items()
}:
    raise RuntimeError("reproductive/developmental native domain ledger keys are inconsistent")
REPRODUCTIVE_SELECTOR_KINDS = (
    "parent_ids", "mating_ids", "pregnancy_ids", "birth_cohort_ids", "conceptus_ids",
    "offspring_ids", "generation_ids", "support_episode_ids", "endpoint_ids", "unit_ids", "assay_ids",
)
PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_DOMAINS = {
    "explant_callus_and_regeneration": EMPIRICAL_PLANT_D1,
    "plantlet_rooting_acclimatization_and_establishment": EMPIRICAL_PLANT_D2,
    "somaclonal_genomic_and_epigenomic_instability": EMPIRICAL_PLANT_D3,
    "regenerated_plant_phenotype_and_function": EMPIRICAL_PLANT_D4,
    "reproductive_development_and_fertility": EMPIRICAL_PLANT_D5,
    "clonal_propagation_and_cycle_stability": EMPIRICAL_PLANT_D6,
    "sexual_transmission_and_generational_outcomes": EMPIRICAL_PLANT_D7,
}
if PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_DOMAINS != {
    ledger_key: domain for domain, ledger_key in PLANT_REGENERATION_GENERATIONAL_DOMAIN_LEDGER_KEYS.items()
}:
    raise RuntimeError("plant regeneration/generational native domain ledger keys are inconsistent")
PLANT_SELECTOR_KINDS = (
    "donor_ids", "founder_ids", "culture_ids", "assignment_cluster_ids", "lineage_ids",
    "generation_ids", "clonal_cycle_ids", "explant_ids", "propagule_ids", "cross_ids",
    "seed_ids", "endpoint_ids", "assay_ids", "unit_ids", "qc_ids",
)
LONGEVITY_AGING_EMPIRICAL_DOMAINS = {
    "full_survival_and_lifespan": EMPIRICAL_LONGEVITY_D1,
    "longitudinal_healthspan_and_frailty": EMPIRICAL_LONGEVITY_D2,
    "challenge_specific_resilience_and_recovery": EMPIRICAL_LONGEVITY_D3,
    "late_life_pathology_and_cause_of_death": EMPIRICAL_LONGEVITY_D4,
    "post_withdrawal_durability_with_survival_and_pathology": EMPIRICAL_LONGEVITY_D5,
}
if LONGEVITY_AGING_EMPIRICAL_DOMAINS != {
    ledger_key: domain for domain, ledger_key in LONGEVITY_AGING_DOMAIN_LEDGER_KEYS.items()
}:
    raise RuntimeError("longevity/aging native domain map is inconsistent")
LONGEVITY_SELECTOR_KINDS = (
    "unit_ids", "arm_ids", "stratum_ids", "site_ids", "assignment_component_ids",
    "cage_ids", "litter_ids", "husbandry_ids", "challenge_run_ids",
    "risk_interval_ids", "source_aggregate_ids", "terminal_disposition_unit_ids",
    "requirement_ids", "assay_ids", "qc_ids", "observation_ids", "challenge_ids",
    "pathology_ids", "organ_ids", "disease_ids", "cause_pathology_ids", "frailty_item_ids",
    "assay_batch_ids", "necropsy_batch_ids", "mirrors_requirement_ids", "mirrors_assay_ids",
    "mirrors_qc_ids", "mirrors_observation_ids", "mirrors_pathology_ids", "mirrors_interval_ids",
)
REGENERATIVE_REPAIR_EMPIRICAL_DOMAINS = {
    "macroscopic_wound_closure_and_epithelial_coverage": EMPIRICAL_REGENERATIVE_D1,
    "reepithelialization_and_tissue_architecture": EMPIRICAL_REGENERATIVE_D2,
    "appendage_neogenesis_and_patterning": EMPIRICAL_REGENERATIVE_D3,
    "vascular_and_neural_integration": EMPIRICAL_REGENERATIVE_D4,
    "tissue_specific_function_and_mechanical_competence": EMPIRICAL_REGENERATIVE_D5,
    "scar_fibrosis_contracture_and_adverse_remodeling": EMPIRICAL_REGENERATIVE_D6,
    "post_withdrawal_repair_durability_and_reinjury_response": EMPIRICAL_REGENERATIVE_D7,
}
if REGENERATIVE_REPAIR_EMPIRICAL_DOMAINS != {
    ledger_key: domain for domain, ledger_key in REGENERATIVE_REPAIR_DOMAIN_LEDGER_KEYS.items()
}:
    raise RuntimeError("regenerative-repair native domain map is inconsistent")
REGENERATIVE_SELECTOR_KINDS = (
    "model_class_ids", "design_class_ids", "species_ids", "taxonomic_class_ids",
    "target_tissue_ids", "target_region_ids",
    "intervention_ids", "formulation_ids", "implant_state_ids", "implant_ids", "implant_removal_event_ids",
    "stratum_ids", "sex_ids", "age_or_stage_ids", "anatomical_site_ids",
    "arm_ids", "arm_role_ids", "control_kind_ids", "design_mode_ids",
    "assignment_component_ids", "injury_component_ids", "parent_allocation_ids",
    "cohort_kind_ids", "exposure_allocation_class_ids",
    "cage_ids", "litter_ids", "housing_ids", "operator_ids", "injury_run_ids",
    "unit_ids", "site_ids", "pair_ids", "spatial_target_ids", "wound_boundary_ids",
    "technical_artifact_kind_ids", "organism_disposition_ids", "wound_disposition_ids",
    "disposition_category_ids", "disposition_event_time_ids", "requirement_ids", "role_ids", "collection_mode_ids",
    "mechanical_endpoint_kind_ids", "assay_ids", "assay_kind_ids", "measurement_target_ids",
    "assay_spatial_target_ids", "qc_profile_ids", "qc_ids",
    "assay_batch_ids", "imaging_batch_ids", "pathology_batch_ids", "mechanics_batch_ids",
    "observation_ids", "adverse_ids", "adverse_outcome_ids",
    "phase_ids", "timepoint_ids", "durability_status_ids", "challenge_kind_ids",
    "withdrawal_event_ids", "support_ids", "persistent_phase_ids", "reinjury_challenge_ids",
    "mirrors_requirement_ids", "mirrors_assay_ids", "mirrors_qc_ids",
    "mirrors_observation_ids", "mirrors_adverse_ids",
    "provenance_kind_ids", "flag_ids", "analysis_inclusion_status_ids", "analysis_status_ids",
)
REGENERATIVE_SOURCE_LEVEL_SELECTOR_KINDS = (
    "model_class_ids", "design_class_ids", "species_ids", "taxonomic_class_ids",
    "target_tissue_ids", "target_region_ids", "intervention_ids", "formulation_ids",
    "implant_state_ids", "implant_ids", "implant_removal_event_ids",
)
COMBINATION_INTERACTION_EMPIRICAL_DOMAINS = {
    "component_resolved_design_allocation_and_exposure_attribution": EMPIRICAL_COMBINATION_D1,
    "component_specific_pharmacology_and_overlap_exposure": EMPIRICAL_COMBINATION_D2,
    "genomic_instability_clonal_expansion_and_neoplasia": EMPIRICAL_COMBINATION_D3,
    "multi_system_adverse_outcomes_and_functional_harm": EMPIRICAL_COMBINATION_D4,
    "post_cessation_resolution_rechallenge_and_late_onset_surveillance": EMPIRICAL_COMBINATION_D5,
}
if COMBINATION_INTERACTION_EMPIRICAL_DOMAINS != {
    ledger_key: domain for domain, ledger_key in COMBINATION_INTERACTION_DOMAIN_LEDGER_KEYS.items()
}:
    raise RuntimeError("combination-interaction native domain map is inconsistent")
COMBINATION_SELECTOR_KINDS = (
    "model_class_ids", "design_class_ids", "species_ids", "taxonomic_class_ids", "model_ids", "population_ids",
    "regimen_ids", "component_ids", "component_set_ids", "control_kind_ids", "arm_role_ids",
    "arm_ids", "stratum_ids", "cohort_ids", "assignment_component_ids", "unit_ids",
    "requirement_ids", "role_ids", "component_key_ids", "assay_ids", "endpoint_kind_ids",
    "measurement_class_ids", "matrix_ids", "compartment_ids", "qc_profile_ids", "qc_ids", "qc_component_ids",
    "observation_ids", "observation_status_ids", "detection_status_ids", "adverse_ids", "adverse_category_ids",
    "adverse_occurrence_kind_ids", "adverse_endpoint_role_ids", "harm_outcome_ids", "adverse_outcome_status_ids",
    "risk_context_ids", "ascertainment_window_ids", "phase_ids", "timepoint_ids", "terminal_timepoint_ids", "exposure_interval_ids",
    "dose_ids", "dose_unit_ids", "route_ids", "native_unit_ids", "organ_tissue_ids", "technical_artifact_kind_ids",
    "provenance_kind_ids", "cessation_event_ids", "persistence_state_ids", "rechallenge_evidence_role_ids",
    "cessation_timepoint_ids", "rechallenge_timepoint_ids", "exposure_state_ids", "activity_cessation_state_ids",
    "edit_persistence_state_ids", "downstream_persistence_state_ids",
    "terminal_disposition_ids", "terminal_disposition_mirror_ids", "post_discontinuation_mirror_ids",
)
COMBINATION_SOURCE_LEVEL_SELECTOR_KINDS = (
    "model_class_ids", "design_class_ids", "species_ids", "taxonomic_class_ids", "model_ids", "population_ids",
    "regimen_ids",
)
GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_DOMAINS = {
    "exposure_persistence_baseline_and_independent_unit_denominator": EMPIRICAL_GENOMIC_D1,
    "chromosomal_structural_instability": EMPIRICAL_GENOMIC_D2,
    "somatic_sequence_mutation_and_off_target_editing": EMPIRICAL_GENOMIC_D3,
    "clonal_selection_and_expansion": EMPIRICAL_GENOMIC_D4,
    "pathology_confirmed_neoplasia_and_tissue_incidence": EMPIRICAL_GENOMIC_D5,
    "post_cessation_latency_and_late_surveillance_denominator": EMPIRICAL_GENOMIC_D6,
}
if tuple(GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_DOMAINS.values()) != tuple(GENOMIC_INSTABILITY_ONCOGENIC_NATIVE_DOMAINS):
    raise RuntimeError("genomic-instability oncogenic native domain map is inconsistent")
GENOMIC_SELECTOR_KINDS = (
    "model_class_ids", "design_class_ids", "species_ids", "taxonomic_class_ids", "model_ids",
    "branch_ids", "population_ids", "unit_kind_ids", "tissue_or_organ_ids",
    "exposure_ids", "exposure_version_ids", "product_mode_ids", "editing_modality_ids",
    "target_locus_ids", "exposure_component_ids", "exposure_component_type_ids",
    "arm_ids", "arm_role_ids", "control_kind_ids", "allocation_basis_ids",
    "stratum_ids", "cohort_ids", "site_ids", "assignment_component_ids",
    "assignment_component_kind_ids", "unit_ids", "organ_tissue_ids", "time_origin_ids",
    "requirement_ids", "role_ids", "domain_ids", "assay_ids", "endpoint_kind_ids",
    "measurement_class_ids", "measurement_kind_ids", "matrix_ids", "method_class_ids",
    "measurement_target_ids", "assay_scope_ids", "cellular_resolution_ids",
    "taxonomy_system_ids", "qc_profile_ids", "qc_ids", "qc_component_ids", "qc_status_ids",
    "native_unit_ids", "technical_artifact_kind_ids", "provenance_kind_ids",
    "observation_ids", "observation_status_ids", "detection_status_ids", "phase_ids",
    "timepoint_ids", "cessation_event_ids", "cessation_status_ids", "persistence_state_ids",
    "activity_state_ids", "clone_persistence_state_ids", "lesion_persistence_state_ids",
    "cessation_timepoint_ids", "late_surveillance_timepoint_ids", "post_discontinuation_timepoint_ids",
    "structural_event_class_ids", "structural_measurement_basis_ids", "event_ids",
    "lesion_class_ids", "mutation_class_ids", "lesion_origin_ids", "measurement_basis_ids",
    "nomination_level_ids", "confirmation_status_ids", "locus_ids", "off_target_locus_ids",
    "off_target_observation_ids", "region_ids",
    "clone_ids", "lineage_ids", "clone_identity_basis_ids", "clone_edited_state_ids",
    "clone_role_ids", "selection_scope_ids",
    "lesion_behaviour_ids", "lesion_relation_ids", "pathology_confirmation_status_ids",
    "organism_incidence_status_ids", "disease_temporality_ids", "baseline_prevalence_status_ids",
    "baseline_origin_status_ids", "persistence_evidence_basis_ids", "ascertainment_source_ids",
    "genome_build_ids", "reference_accession_ids",
    "late_event_type_ids", "late_unit_risk_status_ids", "late_unit_risk_bucket_status_ids",
    "index_linkage_status_ids", "terminal_disposition_ids", "terminal_disposition_mirror_ids",
    "post_discontinuation_mirror_ids", "late_risk_set_ids",
)
GENOMIC_SOURCE_LEVEL_SELECTOR_KINDS = (
    "model_class_ids", "design_class_ids", "species_ids", "taxonomic_class_ids", "model_ids",
    "branch_ids", "population_ids", "unit_kind_ids", "tissue_or_organ_ids", "exposure_ids",
    "exposure_version_ids", "product_mode_ids", "editing_modality_ids", "target_locus_ids",
    "exposure_component_ids", "exposure_component_type_ids",
)
DELIVERY_CELL_COVERAGE_EMPIRICAL_DOMAINS = {
    "target_population_sampling_frame_and_scope_binding": EMPIRICAL_DELIVERY_D1,
    "direct_target_cell_reach_primary_time": EMPIRICAL_DELIVERY_D2,
    "cell_resolved_intended_edit": EMPIRICAL_DELIVERY_D3,
    "intended_only_target_partition": EMPIRICAL_DELIVERY_D4,
    "spatial_regional_uniformity_mosaicism": EMPIRICAL_DELIVERY_D5,
    "longitudinal_coverage_redosing_durability": EMPIRICAL_DELIVERY_D6,
}
if tuple(DELIVERY_CELL_COVERAGE_EMPIRICAL_DOMAINS.values()) != tuple(DELIVERY_CELL_COVERAGE_NATIVE_DOMAINS):
    raise RuntimeError("delivery-cell coverage native domain map is inconsistent")
DELIVERY_SELECTOR_KINDS = (
    "model_class_ids", "design_class_ids", "species_ids", "model_ids", "branch_ids",
    "target_population_ids", "target_tissue_ids", "target_cell_type_ids", "target_compartment_ids",
    "compartment_ids", "target_region_ids", "target_construct_ids", "target_body_site_ids",
    "unit_kind_ids", "time_origin_ids",
    "exposure_ids", "exposure_version_ids", "product_mode_ids", "editing_modality_ids",
    "route_ids", "target_locus_ids", "locus_ids", "component_key_ids",
    "exposure_component_ids", "exposure_component_type_ids", "observational_design_type_ids",
    "longitudinal_design_ids",
    "stratum_ids", "cohort_ids", "sex_ids", "age_or_stage_ids", "setting_ids",
    "arm_ids", "arm_role_ids", "control_kind_ids", "allocation_basis_ids",
    "assignment_component_ids", "assignment_component_kind_ids",
    "unit_ids", "followup_disposition_ids",
    "requirement_ids", "role_ids", "domain_ids",
    "assay_ids", "endpoint_kind_ids", "measurement_class_ids", "system_context_ids",
    "matrix_ids", "cellular_resolution_ids", "method_class_ids", "measurement_target_ids",
    "assay_batch_ids", "qc_profile_ids", "native_unit_ids",
    "qc_ids", "qc_component_ids", "qc_status_ids",
    "observation_ids", "observation_status_ids", "coverage_state_ids", "detection_status_ids",
    "phase_ids", "timepoint_ids", "technical_artifact_kind_ids",
    "target_cell_identity_ids", "target_cell_identity_basis_ids", "ploidy_context_ids",
    "cell_cycle_context_ids", "intended_genotype_basis_ids", "repair_policy_ids",
    "region_ids", "scope_region_ids", "affected_region_ids",
    "regional_pattern_ids", "coverage_fraction_ids", "region_coverage_fraction_ids",
    "observed_minimum_fraction_ids", "minimum_region_fraction_ids",
    "quantile_level_ids", "quantile_value_ids",
    "paired_comparator_arm_ids",
    "administration_timepoint_ids", "primary_timepoint_ids", "followup_timepoint_ids",
    "withdrawal_timepoint_ids", "turnover_timepoint_ids", "redose_timepoint_ids",
    "substrate_transition_timepoint_ids",
    "persistence_state_ids", "editor_persistence_state_ids", "vector_persistence_state_ids",
    "allele_persistence_state_ids", "coverage_durability_state_ids",
    "persistence_evidence_basis_ids",
    "editor_component_signature_ids", "vector_component_signature_ids",
    "guide_component_signature_ids", "product_component_signature_ids",
    "formulation_component_signature_ids", "species_model_branch_identity_ids",
    "provenance_kind_ids", "inventory_ids", "inventory_context_ids",
)
DELIVERY_SOURCE_LEVEL_SELECTOR_KINDS = (
    "model_class_ids", "design_class_ids", "species_ids", "model_ids", "branch_ids",
    "target_population_ids", "target_tissue_ids", "target_cell_type_ids", "target_compartment_ids",
    "compartment_ids", "target_region_ids", "target_construct_ids", "target_body_site_ids",
    "unit_kind_ids", "time_origin_ids", "exposure_ids", "exposure_version_ids",
    "product_mode_ids", "editing_modality_ids", "route_ids", "target_locus_ids", "locus_ids",
    "component_key_ids", "exposure_component_ids", "exposure_component_type_ids",
    "observational_design_type_ids", "longitudinal_design_ids", "administration_timepoint_ids",
)

CALIBRATION_GATE_NAMES = {
    "chromatin_longitudinal": "measured_longitudinal_chromatin",
    "lineage_identity": "lineage_identity_fidelity",
    "oncogenic_safety": "oncogenic_safety_evidence",
    "tissue_function": "tissue_function_evidence",
    "post_withdrawal_durability": "post_withdrawal_functional_durability",
}
PIGMENTATION_GATE_NAMES = {
    "editing_spatial_coverage": "editing_spatial_coverage_evidence",
    "exposure_phenotype_measurement": "exposure_phenotype_measurement_evidence",
    "oncogenic_outcomes": "oncogenic_outcome_evidence",
}
MEASURED_COMPLETE_STATUSES = frozenset({
    "measured_complete_for_research_parameterization",
    "measured_complete_for_research_evidence",
})

STATUS_PRECEDENCE = {
    "blocked_contradictory": 0,
    "blocked_ambiguous": 1,
    "blocked_scope_mismatch": 2,
    "blocked_incompatible_models": 3,
    "blocked_unevaluable": 4,
    "blocked_insufficient": 5,
    "blocked_synthetic": 6,
    "blocked_missing": 7,
    "blocked_biological_or_clinical_nonclaim": 8,
    "satisfied_measured_complete": 9,
    "eligible_for_scoped_human_review": 10,
}

LIMITATIONS = (
    "This is read-only evidence juxtaposition, not a coupled biological model, simulation, calibration, or new observation.",
    "Raw report bytes are pinned and parsed, but scope_id links and measured-looking provenance are declarations, never authentication.",
    "Model trajectories are present_model_only synthetic evidence and cannot satisfy empirical biological or clinical gates.",
    "No numerical values are pooled, averaged, ranked, converted, or compared across report schemas as if they shared an estimand.",
    "No donors, biological units, regions, observations, or denominators are summed across sources.",
    "Matching labels, IDs, units, time strings, or scope_id values do not authorize parameter transfer or numerical composition.",
    "Research evidence completeness is not safety, efficacy, oncogenic safety, functional rejuvenation, or clinical readiness.",
    "A complete measured-looking oncogenic evidence gate is at most eligible for scoped human review; it never establishes oncogenic safety.",
    "Missing, unknown, unevaluable, insufficient, synthetic, mismatched, contradictory, and ambiguous evidence remain blocking states, never zero.",
    "Non-detection is not absence; surveillance is not assay sensitivity; detected or unresolved bounds are not true spatial extent or metastasis.",
    "Effective fitted relaxation parameters are not simulator intervention/drift parameters, and raw model withdrawal is not measured functional durability.",
    "Pigment pool indices are not shade or appearance; UV input is not DNA damage, mutation, or cancer; skin evidence does not transfer to iris.",
    "Animal or monogenic rescue does not establish human efficacy or ordinary-aging efficacy.",
    "Empirical intake reports retain declared independent-unit directness, regional sampling, cohort, function, and durability accounting; the private builder recomputes native validation without invoking public assessment entrypoints or authenticating declarations.",
    "Sample non-detection bounds are not prevalence, probability, confidence intervals, absence, or spatial extent; repeated timepoints are not independent units.",
    "No intervention, clinical use, human administration, or owner/adjudicator authorization is emitted.",
)

NONCLAIMS = {
    "vaf_not_corrected_cells_or_clone_elimination": "Variant allele fraction is not a corrected-cell count, direct cell fraction, or clone-elimination demonstration.",
    "clone_elimination_not_function_or_safety": "A modeled clone decrease or elimination is not tissue-function rescue, malignant-conversion suppression, or safety.",
    "bulk_af_not_direct_cell_fraction": "Bulk allele fractions and direct cell fractions remain distinct and are not converted without validated native evidence.",
    "regional_vaf_not_global_vaf": "Regional and global VAF have different denominators and are not pooled or treated as conflicts.",
    "surveillance_not_assay_sensitivity_or_pigment_coverage": "Surveillance coverage, assay sensitivity, and pigment spatial coverage are different native quantities.",
    "non_detection_not_absence_or_true_spatial_extent": "Non-detection is not absence and detection bounds do not establish true spatial extent.",
    "spatial_movement_not_metastasis": "Directed movement and regional bounds are not metastasis or clinical spread.",
    "epigenetic_markers_not_chromatin_fidelity": "Marker or scalar shifts do not establish locus-specific chromatin or heterochromatin fidelity.",
    "surrogate_or_clock_not_functional_rejuvenation": "Surrogate markers and epigenetic clocks do not establish functional rejuvenation.",
    "raw_withdrawal_not_physiological_durability": "Raw state-shift or pigment persistence is not post-withdrawal physiological or cosmetic durability.",
    "effective_fit_not_simulator_parameters": "Effective single-segment fitted parameters are not simulator intervention, drift, or durability parameters.",
    "synthetic_recovery_not_biological_validation": "Exact synthetic recovery and deterministic replay are software checks, not biological validation.",
    "measured_completeness_not_safety_or_efficacy": "Measured-complete research evidence status is a completeness declaration, not safety or efficacy.",
    "complete_oncogenic_evidence_not_oncogenic_safety": "Even a complete measured-looking oncogenic evidence gate cannot establish oncogenic safety.",
    "animal_or_monogenic_rescue_not_human_or_ordinary_aging_efficacy": "Animal or monogenic rescue does not establish human or ordinary-aging efficacy.",
    "pigment_pool_not_shade_or_appearance": "Normalized pigment pools and their sums are not shade, visible appearance, or tissue function.",
    "no_spf_or_photoprotection": "No SPF, photoprotection, shade, tan-onset, or fading-time claim is computed.",
    "uv_input_not_damage_mutation_or_cancer": "UV input arithmetic is not wavelength-resolved damage, CPDs, mutation, melanoma, or cancer risk.",
    "pool_persistence_not_cosmetic_durability": "Post-withdrawal normalized pool persistence is not washout-validated cosmetic durability.",
    "skin_not_iris_transfer": "Skin-region evidence and parameters do not establish iris-stromal appearance, function, washout, efficacy, or safety.",
    "no_clinical_safety_efficacy_or_readiness": "No clinical safety, human efficacy, or clinical readiness is established by the supported schemas.",
    "no_intervention_authorization": "This ledger does not authorize any intervention, human use, or clinical protocol.",
    "sample_lod_bound_not_prevalence_absence_or_extent": "Empirical sample non-detection bounds are cell bookkeeping only, never population prevalence, probability, confidence intervals, absence, or true spatial extent.",
    "timepoints_not_independent_units_or_population_estimates": "Repeated timepoints do not increase independent-unit n and no pooled population prevalence is estimated or established.",
    "empirical_research_completeness_not_biological_or_clinical_claim": "Complete declared measured-looking empirical research evidence is unverified completeness only and establishes no biological or clinical claim or readiness.",
}
ORGANISMAL_NONCLAIMS = {
    "organismal_functional_endpoint_not_proxy_or_molecular_marker": "Organismal functional endpoints are not interchangeable with muscle mass, resting biomarkers, gene expression, epigenetic age, molecular/pathway measurements, cell counts, cytokines, or histology.",
    "functional_effect_direction_threshold_declared_not_clinical": "Declared effect direction and any research relevance threshold are inputs; a measured change or threshold crossing is not clinical efficacy or readiness.",
    "durability_requires_horizon_not_molecular_persistence_or_early_peak": "Post-withdrawal functional durability requires direct measurements at every declared time and the final horizon; molecular persistence, continued exposure, or an earlier peak cannot substitute.",
    "adverse_outcome_accounting_not_safety": "Complete allocated-unit mortality, tumor, organ-toxicity, and pathology/cause accounting is not adverse-outcome freedom or safety.",
}
ORGANISMAL_LIMITATIONS = (
    "Organismal-function empirical intake retains declared independent-unit functional endpoints, prespecified schedule and cohort accounting, pathology/cause status, and post-withdrawal horizon coverage; proxies or molecular surrogates cannot satisfy functional domains, and private native validation does not authenticate declarations.",
)
PIGMENTATION_EMPIRICAL_NONCLAIMS = {
    "empirical_pigmentation_not_simulator_or_proxy_substitute": "Declared empirical pigmentation intake and direct measurements are not simulator outputs, proxy endpoints, or model predictions; neither can substitute for the other.",
    "visible_color_not_melanin_content": "Calibrated multi-channel visible color and direct melanocyte/eumelanin/pheomelanin measurements have distinct native semantics and are not interchangeable.",
    "skin_hair_iris_and_human_animal_not_transferable": "Skin, hair-follicle, and iris/eye evidence and human versus animal evidence remain separate scopes and do not transfer across tissue or species/model class.",
    "genomic_chromatin_not_oncogenic_outcome": "Direct genomic/chromatin safety measurements are not oncogenic lesion outcomes, and negative surveillance is not oncogenic safety.",
    "post_withdrawal_measurement_not_normalized_pigment_pool_persistence": "Direct repeated post-withdrawal measurements are not normalized pigment-pool persistence or simulator withdrawal behavior.",
    "independent_units_only_no_cross_scope_pooling": "Only declared independent units contribute n; timepoints, technical repeats, sections, images, clones, and lesions do not increase n, and no cross-scope pooling occurs.",
    "no_composite_or_cross_domain_offset": "No composite score, cross-domain offset, pooled effect, or cross-scope impact averaging is computed.",
    "unverified_provenance_declared_only": "Measured-looking provenance, scope IDs, pins, and directness flags are declared records, not authenticated evidence.",
    "pigmentation_completeness_not_cosmetic_efficacy_safety_clinical_readiness_or_rejuvenation": "Complete measured-looking pigmentation evidence is at most eligible for scoped human review; it is not cosmetic efficacy, safety, clinical readiness, or rejuvenation.",
}
PIGMENTATION_EMPIRICAL_LIMITATIONS = (
    "Pigmentation empirical intake preserves declared direct visible-color, melanocyte/melanin, clonal/spatial, genomic/chromatin, target-tissue function, oncogenic-outcome, and post-withdrawal durability evidence per independent unit; private native validation does not authenticate declarations, and completeness is not cosmetic efficacy, safety, clinical readiness, or rejuvenation.",
    "Pigmentation empirical evidence from skin, hair-follicle, or iris/eye targets and from human or animal model scopes remains non-transferable; direct post-withdrawal measurements are not normalized pigment-pool persistence or simulator outputs.",
)
ORGANISMAL_EXPOSURE_EMPIRICAL_LIMITATIONS = (
    *ORGANISMAL_EXPOSURE_NATIVE_LIMITATIONS,
    "Organismal-exposure empirical intake retains exact native dose/time arithmetic and per-occurrence accounting without PK fitting, exposure-response, cross-scope pooling, biological-state coupling, or safety/readiness inference; positive findings and measured bounds remain visible without becoming harm, zero, absence, or clearance.",
)
IMMUNE_PATHOLOGY_EMPIRICAL_LIMITATIONS = (
    *IMMUNE_PATHOLOGY_NATIVE_LIMITATIONS,
    "Immune-pathology empirical intake privately revalidates exact native observations, QC, pathology/adjudication, cohort/common-completer maps, D6 schedules, nonclaims, readiness, inference boundaries, and resource usage without invoking the public assessor; selector coverage uses whole native occurrences only and never stitches antigen, matrix, cell, endpoint, outcome, organ, unit, or assay records across occurrences.",
)
REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_LIMITATIONS = (
    *REPRODUCTIVE_DEVELOPMENTAL_NATIVE_LIMITATIONS,
    "Reproductive/developmental empirical intake privately revalidates exact native typed subjects, generations, lineage, transitions, support, observations, assays, QC, requirements, schedules, readiness, nonclaims, inference boundaries, and resource usage without invoking the public assessor; selector coverage uses whole native occurrences and requirement-time gate selection only, never assignment, litter, device, or cross-generation identifier stitching.",
)
PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_LIMITATIONS = (
    *PLANT_REGENERATION_GENERATIONAL_NATIVE_LIMITATIONS,
    "Plant regeneration/generational empirical intake privately revalidates exact native registries, lineage and cycle links, transitions, observations, assays, QC, requirements, gates, readiness, nonclaims, inference boundaries, and resource usage without invoking the public assessor; selector coverage uses only whole native observation-assessment occurrences and never stitches ancestors, founders, lines, cycles, generations, crosses, seeds, assays, or QC into measured evidence.",
)
LONGEVITY_AGING_EMPIRICAL_LIMITATIONS = (
    *LONGEVITY_AGING_NATIVE_LIMITATIONS,
    "Longevity/aging empirical intake privately revalidates exact native independent-organism allocation, survival/risk, terminal, challenge, pathology/cause, withdrawal mirror, observation, assay/QC, gate, readiness, nonclaim, inference, and resource records without invoking the public assessor; selector coverage uses whole native occurrences only and never stitches units, arms, strata, sites, challenges, phases, times, mirrors, survivors, comparators, sources, or QC-only records into evidence.",
)
REGENERATIVE_REPAIR_EMPIRICAL_LIMITATIONS = (
    *REGENERATIVE_REPAIR_NATIVE_LIMITATIONS,
    "Regenerative-repair empirical intake privately revalidates exact native identity, strata, arm/component/organism allocation, wound sites, dispositions, withdrawal/reinjury/implant lifecycle, requirements, assays, QC, observations, adverse records, assessments, gates, readiness, nonclaims, inference boundaries, and resource usage without invoking the public assessor; selector coverage uses whole native observation, adverse, and terminal-disposition occurrences only and never stitches independent units, wounds, arms, strata, sex, age, stratum, time, cohorts, terminal cohorts, controls, supports, withdrawal/durability mirrors, records, or sources into evidence.",
)
COMBINATION_INTERACTION_EMPIRICAL_LIMITATIONS = (
    *COMBINATION_INTERACTION_NATIVE_LIMITATIONS,
    "Combination-interaction empirical intake privately revalidates exact native pairwise regimen/component-set, arm, stratum, independent-unit, allocation, exposure interval, requirement, assay/QC, observation, adverse, cessation/rechallenge/late mirror, gate, readiness, nonclaim, and resource records without invoking the public assessor; selector coverage uses whole native occurrences only and never stitches components, arms, regimens, units, strata, times, assays, QC, mirrors, or sources into evidence or an interaction/safety/composite score.",
)
GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_LIMITATIONS = (
    *GENOMIC_INSTABILITY_ONCOGENIC_NATIVE_LIMITATIONS,
    "Genomic-instability/oncogenic empirical intake privately revalidates exact native strata, arms, assignment components, units, requirements, assays, QC, observations, assessments, evidence gates, readiness, nonclaims, claim flags, and resource records without invoking the public assessor; selector coverage uses whole native observation occurrences only and never stitches source, model, design, species, population, exposure, arm, role, control, stratum, cohort, site, assignment, unit, tissue/organ, requirement, assay, QC, time, clone, lineage, lesion, pathology, terminal, or post-discontinuation records; D6 terminal/post-discontinuation mirrors are context only and never eligible coverage.",
)
DELIVERY_CELL_COVERAGE_EMPIRICAL_LIMITATIONS = (
    *DELIVERY_CELL_COVERAGE_NATIVE_LIMITATIONS,
    "Delivery-cell coverage empirical intake privately revalidates exact native identity, strata, arms, assignment components, units, requirements, assays, QC, observations, assessments, evidence gates, readiness, nonclaims, claim flags, and resource records without invoking the public assessor; selector coverage uses whole native observation occurrences only and never stitches target population/cell identity, region/compartment, assay, coverage, comparator, time/redose/withdrawal, persistence, registry, or source records into evidence; complete measured-looking accounting permits at most scoped human review and never establishes biological or clinical validation, delivery, efficacy, safety, anti-aging, or human translation.",
)

__all__ = [
    "CALIBRATION_SCHEMA",
    "CHROMATIN_MULTIOMIC_EMPIRICAL_SCHEMA",
    "CLONAL_SCHEMA",
    "CLONAL_SPATIAL_EMPIRICAL_SCHEMA",
    "COMBINATION_INTERACTION_DOMAIN_LEDGER_KEYS",
    "COMBINATION_INTERACTION_EMPIRICAL_ANALYSIS_KIND",
    "COMBINATION_INTERACTION_EMPIRICAL_NONCLAIMS",
    "COMBINATION_INTERACTION_EMPIRICAL_SCHEMA",
    "COMBINATION_INTERACTION_NATIVE_LIMITATIONS",
    "COMBINATION_INTERACTION_SCOPE_KEY",
    "DELIVERY_CELL_COVERAGE_DOMAIN_LEDGER_KEYS",
    "DELIVERY_CELL_COVERAGE_EMPIRICAL_ANALYSIS_KIND",
    "DELIVERY_CELL_COVERAGE_EMPIRICAL_NONCLAIMS",
    "DELIVERY_CELL_COVERAGE_EMPIRICAL_SCHEMA",
    "DELIVERY_CELL_COVERAGE_MAXIMUM_POSITIVE_CLAIM",
    "DELIVERY_CELL_COVERAGE_NATIVE_DOMAINS",
    "DELIVERY_CELL_COVERAGE_NATIVE_LIMITATIONS",
    "DELIVERY_CELL_COVERAGE_SCOPE_KEY",
    "EMPIRICAL_CHROMATIN_DURABILITY_DOMAIN",
    "EMPIRICAL_CHROMATIN_FUNCTION_DOMAIN",
    "EMPIRICAL_CHROMATIN_ONCOGENIC_DOMAIN",
    "EMPIRICAL_CHROMATIN_STATE_DOMAIN",
    "EMPIRICAL_CLONE_CELL_DOMAIN",
    "EMPIRICAL_COMBINATION_D1",
    "EMPIRICAL_COMBINATION_D2",
    "EMPIRICAL_COMBINATION_D3",
    "EMPIRICAL_COMBINATION_D4",
    "EMPIRICAL_COMBINATION_D5",
    "EMPIRICAL_DELIVERY_D1",
    "EMPIRICAL_DELIVERY_D2",
    "EMPIRICAL_DELIVERY_D3",
    "EMPIRICAL_DELIVERY_D4",
    "EMPIRICAL_DELIVERY_D5",
    "EMPIRICAL_DELIVERY_D6",
    "EMPIRICAL_DURABILITY_DOMAIN",
    "EMPIRICAL_EXPOSURE_D1",
    "EMPIRICAL_EXPOSURE_D2",
    "EMPIRICAL_EXPOSURE_D3",
    "EMPIRICAL_EXPOSURE_D4",
    "EMPIRICAL_EXPOSURE_D5",
    "EMPIRICAL_EXPOSURE_D6",
    "EMPIRICAL_FUNCTION_DOMAIN",
    "EMPIRICAL_GENOMIC_D1",
    "EMPIRICAL_GENOMIC_D2",
    "EMPIRICAL_GENOMIC_D3",
    "EMPIRICAL_GENOMIC_D4",
    "EMPIRICAL_GENOMIC_D5",
    "EMPIRICAL_GENOMIC_D6",
    "EMPIRICAL_IMMUNE_D1",
    "EMPIRICAL_IMMUNE_D2",
    "EMPIRICAL_IMMUNE_D3",
    "EMPIRICAL_IMMUNE_D4",
    "EMPIRICAL_IMMUNE_D5",
    "EMPIRICAL_IMMUNE_D6",
    "EMPIRICAL_LINEAGE_DOMAIN",
    "EMPIRICAL_LONGEVITY_D1",
    "EMPIRICAL_LONGEVITY_D2",
    "EMPIRICAL_LONGEVITY_D3",
    "EMPIRICAL_LONGEVITY_D4",
    "EMPIRICAL_LONGEVITY_D5",
    "EMPIRICAL_OFF_TARGET_DOMAIN",
    "EMPIRICAL_ONCOGENIC_DOMAIN",
    "EMPIRICAL_ORGANISMAL_ADVERSE_DOMAIN",
    "EMPIRICAL_ORGANISMAL_CARDIOPULMONARY_DOMAIN",
    "EMPIRICAL_ORGANISMAL_DURABILITY_DOMAIN",
    "EMPIRICAL_ORGANISMAL_IMMUNE_DOMAIN",
    "EMPIRICAL_ORGANISMAL_METABOLIC_DOMAIN",
    "EMPIRICAL_ORGANISMAL_NEUROCOGNITIVE_DOMAIN",
    "EMPIRICAL_ORGANISMAL_NEUROMUSCULAR_DOMAIN",
    "EMPIRICAL_PIGMENTATION_BASELINE_MEASUREMENT",
    "EMPIRICAL_PIGMENTATION_CLONAL_DOMAIN",
    "EMPIRICAL_PIGMENTATION_CLONE_PARTITION_ROLE",
    "EMPIRICAL_PIGMENTATION_DURABILITY_DOMAIN",
    "EMPIRICAL_PIGMENTATION_FINAL_MEASUREMENT",
    "EMPIRICAL_PIGMENTATION_GENOMIC_DOMAIN",
    "EMPIRICAL_PIGMENTATION_MELANOCYTE_DOMAIN",
    "EMPIRICAL_PIGMENTATION_ONCOGENIC_DOMAIN",
    "EMPIRICAL_PIGMENTATION_POST_WITHDRAWAL_MEASUREMENT",
    "EMPIRICAL_PIGMENTATION_SPATIAL_COVERAGE_ROLE",
    "EMPIRICAL_PIGMENTATION_TISSUE_FUNCTION_DOMAIN",
    "EMPIRICAL_PIGMENTATION_VISIBLE_COLOR_DOMAIN",
    "EMPIRICAL_PLANT_D1",
    "EMPIRICAL_PLANT_D2",
    "EMPIRICAL_PLANT_D3",
    "EMPIRICAL_PLANT_D4",
    "EMPIRICAL_PLANT_D5",
    "EMPIRICAL_PLANT_D6",
    "EMPIRICAL_PLANT_D7",
    "EMPIRICAL_REGENERATIVE_D1",
    "EMPIRICAL_REGENERATIVE_D2",
    "EMPIRICAL_REGENERATIVE_D3",
    "EMPIRICAL_REGENERATIVE_D4",
    "EMPIRICAL_REGENERATIVE_D5",
    "EMPIRICAL_REGENERATIVE_D6",
    "EMPIRICAL_REGENERATIVE_D7",
    "EMPIRICAL_REGIONAL_SAMPLING_DOMAIN",
    "EMPIRICAL_REPRODUCTIVE_D1",
    "EMPIRICAL_REPRODUCTIVE_D2",
    "EMPIRICAL_REPRODUCTIVE_D3",
    "EMPIRICAL_REPRODUCTIVE_D4",
    "EMPIRICAL_REPRODUCTIVE_D5",
    "EMPIRICAL_REPRODUCTIVE_D6",
    "EMPIRICAL_REPRODUCTIVE_D7",
    "EMPIRICAL_REPRODUCTIVE_D8",
    "EMPIRICAL_TRANSCRIPTION_DOMAIN",
    "EPIGENETIC_SCHEMA",
    "GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_ANALYSIS_KIND",
    "GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_NONCLAIMS",
    "GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA",
    "GENOMIC_INSTABILITY_ONCOGENIC_MAXIMUM_POSITIVE_CLAIM",
    "GENOMIC_INSTABILITY_ONCOGENIC_NATIVE_DOMAINS",
    "GENOMIC_INSTABILITY_ONCOGENIC_NATIVE_LIMITATIONS",
    "GENOMIC_INSTABILITY_ONCOGENIC_SCOPE_KEY",
    "IMMUNE_PATHOLOGY_EMPIRICAL_ANALYSIS_KIND",
    "IMMUNE_PATHOLOGY_EMPIRICAL_NONCLAIMS",
    "IMMUNE_PATHOLOGY_EMPIRICAL_SCHEMA",
    "IMMUNE_PATHOLOGY_NATIVE_LIMITATIONS",
    "LONGEVITY_AGING_DOMAIN_LEDGER_KEYS",
    "LONGEVITY_AGING_EMPIRICAL_ANALYSIS_KIND",
    "LONGEVITY_AGING_EMPIRICAL_NONCLAIMS",
    "LONGEVITY_AGING_EMPIRICAL_SCHEMA",
    "LONGEVITY_AGING_NATIVE_LIMITATIONS",
    "ORGANISMAL_EXPOSURE_EMPIRICAL_ANALYSIS_KIND",
    "ORGANISMAL_EXPOSURE_EMPIRICAL_NONCLAIMS",
    "ORGANISMAL_EXPOSURE_EMPIRICAL_SCHEMA",
    "ORGANISMAL_EXPOSURE_NATIVE_LIMITATIONS",
    "ORGANISMAL_FUNCTION_EMPIRICAL_SCHEMA",
    "PIGMENTATION_EMPIRICAL_SCHEMA",
    "PIGMENTATION_SCHEMA",
    "PLANT_REGENERATION_GENERATIONAL_DOMAIN_LEDGER_KEYS",
    "PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_ANALYSIS_KIND",
    "PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_NONCLAIMS",
    "PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_SCHEMA",
    "PLANT_REGENERATION_GENERATIONAL_NATIVE_LIMITATIONS",
    "REGENERATIVE_REPAIR_DOMAIN_LEDGER_KEYS",
    "REGENERATIVE_REPAIR_EMPIRICAL_ANALYSIS_KIND",
    "REGENERATIVE_REPAIR_EMPIRICAL_NONCLAIMS",
    "REGENERATIVE_REPAIR_EMPIRICAL_SCHEMA",
    "REGENERATIVE_REPAIR_NATIVE_LIMITATIONS",
    "REGENERATIVE_REPAIR_SCOPE_KEY",
    "REPRODUCTIVE_DEVELOPMENTAL_DOMAIN_LEDGER_KEYS",
    "REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_ANALYSIS_KIND",
    "REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_NONCLAIMS",
    "REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_SCHEMA",
    "REPRODUCTIVE_DEVELOPMENTAL_NATIVE_LIMITATIONS",
    "SPATIAL_SCHEMA",
    "re",
]
