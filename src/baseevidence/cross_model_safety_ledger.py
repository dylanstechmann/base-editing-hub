"""Read-only composition of byte-pinned cross-model research evidence reports.

The composer inventories native report semantics and juxtaposes their evidence
claims. It never invokes a simulator or calibrator, transfers parameters,
couples biological states, pools numerical metrics, or computes a safety score.
"""

from __future__ import annotations

import copy
import hashlib
import json
import math
import os
import re
import stat
import tempfile
from collections.abc import Mapping, MutableMapping, Sequence
from decimal import Decimal
from pathlib import Path
from typing import Any

from baseevidence.chromatin_multiomic_empirical import CHROMATIN_STATE_DOMAIN as EMPIRICAL_CHROMATIN_STATE_DOMAIN
from baseevidence.chromatin_multiomic_empirical import DURABILITY_DOMAIN as EMPIRICAL_CHROMATIN_DURABILITY_DOMAIN
from baseevidence.chromatin_multiomic_empirical import FUNCTION_DOMAIN as EMPIRICAL_CHROMATIN_FUNCTION_DOMAIN
from baseevidence.chromatin_multiomic_empirical import LINEAGE_DOMAIN as EMPIRICAL_LINEAGE_DOMAIN
from baseevidence.chromatin_multiomic_empirical import OFF_TARGET_DOMAIN as EMPIRICAL_OFF_TARGET_DOMAIN
from baseevidence.chromatin_multiomic_empirical import ONCOGENIC_DOMAIN as EMPIRICAL_CHROMATIN_ONCOGENIC_DOMAIN
from baseevidence.chromatin_multiomic_empirical import (
    SCHEMA_ID as CHROMATIN_MULTIOMIC_EMPIRICAL_SCHEMA,
)
from baseevidence.chromatin_multiomic_empirical import TRANSCRIPTION_DOMAIN as EMPIRICAL_TRANSCRIPTION_DOMAIN
from baseevidence.chromatin_multiomic_empirical import (
    _validate_emitted_report as _validate_chromatin_multiomic_empirical_report,
)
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
from baseevidence.clonal_spatial_empirical import (
    _validate_emitted_report as _validate_clonal_spatial_empirical_report,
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
from baseevidence.combination_interaction_empirical import SCOPE_KEY as COMBINATION_INTERACTION_SCOPE_KEY
from baseevidence.combination_interaction_empirical import _canonical_json as _canonical_combination_json
from baseevidence.combination_interaction_empirical import _canonical_number as _canonical_combination_number
from baseevidence.combination_interaction_empirical import _finite_decimal as _finite_combination_decimal
from baseevidence.combination_interaction_empirical import _finite_int as _finite_combination_int
from baseevidence.combination_interaction_empirical import (
    _validate_emitted_report as _validate_combination_interaction_empirical_report,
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
from baseevidence.delivery_cell_coverage_empirical import (
    _bounded_json_loads as _parse_delivery_raw_json,
)
from baseevidence.delivery_cell_coverage_empirical import (
    _canonical_json as _canonical_delivery_json,
)
from baseevidence.delivery_cell_coverage_empirical import (
    _canonical_number as _canonical_delivery_number,
)
from baseevidence.delivery_cell_coverage_empirical import (
    _emit_canonical as _emit_delivery_canonical,
)
from baseevidence.delivery_cell_coverage_empirical import (
    _finite_decimal as _finite_delivery_decimal,
)
from baseevidence.delivery_cell_coverage_empirical import (
    _finite_int as _finite_delivery_int,
)
from baseevidence.delivery_cell_coverage_empirical import (
    _validate_emitted_report as _validate_delivery_cell_coverage_empirical_report,
)
from baseevidence.epigenetic_calibration import (
    _biological_claim_gates as _expected_calibration_claim_gates,
)
from baseevidence.epigenetic_calibration import (
    _evidence_gates as _expected_calibration_evidence_gates,
)
from baseevidence.epigenetic_calibration import (
    _provenance as _validate_calibration_provenance,
)
from baseevidence.epigenetic_calibration import (
    _validate_axes as _validate_calibration_axes,
)
from baseevidence.epigenetic_calibration import (
    _validate_evidence_ledger as _validate_calibration_ledger,
)
from baseevidence.genomic_instability_oncogenic_empirical import (
    ANALYSIS_KIND as GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_ANALYSIS_KIND,
)
from baseevidence.genomic_instability_oncogenic_empirical import (
    D1 as EMPIRICAL_GENOMIC_D1,
)
from baseevidence.genomic_instability_oncogenic_empirical import (
    D2 as EMPIRICAL_GENOMIC_D2,
)
from baseevidence.genomic_instability_oncogenic_empirical import (
    D3 as EMPIRICAL_GENOMIC_D3,
)
from baseevidence.genomic_instability_oncogenic_empirical import (
    D4 as EMPIRICAL_GENOMIC_D4,
)
from baseevidence.genomic_instability_oncogenic_empirical import (
    D5 as EMPIRICAL_GENOMIC_D5,
)
from baseevidence.genomic_instability_oncogenic_empirical import (
    D6 as EMPIRICAL_GENOMIC_D6,
)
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
from baseevidence.genomic_instability_oncogenic_empirical import (
    _canonical_json as _canonical_genomic_json,
)
from baseevidence.genomic_instability_oncogenic_empirical import (
    _canonical_number as _canonical_genomic_number,
)
from baseevidence.genomic_instability_oncogenic_empirical import (
    _emit_canonical as _emit_genomic_canonical,
)
from baseevidence.genomic_instability_oncogenic_empirical import (
    _finite_decimal as _finite_genomic_decimal,
)
from baseevidence.genomic_instability_oncogenic_empirical import (
    _finite_int as _finite_genomic_int,
)
from baseevidence.genomic_instability_oncogenic_empirical import (
    _validate_emitted_report as _validate_genomic_instability_oncogenic_empirical_report,
)
from baseevidence.immune_pathology_empirical import (
    ANALYSIS_KIND as IMMUNE_PATHOLOGY_EMPIRICAL_ANALYSIS_KIND,
)
from baseevidence.immune_pathology_empirical import (
    D1 as EMPIRICAL_IMMUNE_D1,
)
from baseevidence.immune_pathology_empirical import (
    D2 as EMPIRICAL_IMMUNE_D2,
)
from baseevidence.immune_pathology_empirical import (
    D3 as EMPIRICAL_IMMUNE_D3,
)
from baseevidence.immune_pathology_empirical import (
    D4 as EMPIRICAL_IMMUNE_D4,
)
from baseevidence.immune_pathology_empirical import (
    D5 as EMPIRICAL_IMMUNE_D5,
)
from baseevidence.immune_pathology_empirical import (
    D6 as EMPIRICAL_IMMUNE_D6,
)
from baseevidence.immune_pathology_empirical import (
    LIMITATIONS as IMMUNE_PATHOLOGY_NATIVE_LIMITATIONS,
)
from baseevidence.immune_pathology_empirical import (
    NONCLAIMS as IMMUNE_PATHOLOGY_EMPIRICAL_NONCLAIMS,
)
from baseevidence.immune_pathology_empirical import (
    SCHEMA_ID as IMMUNE_PATHOLOGY_EMPIRICAL_SCHEMA,
)
from baseevidence.immune_pathology_empirical import (
    _canonical_number as _canonical_immune_number,
)
from baseevidence.immune_pathology_empirical import (
    _finite_decimal as _finite_immune_decimal,
)
from baseevidence.immune_pathology_empirical import (
    _finite_int as _finite_immune_int,
)
from baseevidence.immune_pathology_empirical import (
    _validate_emitted_report as _validate_immune_pathology_empirical_report,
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
from baseevidence.longevity_aging_empirical import LIMITATIONS as LONGEVITY_AGING_NATIVE_LIMITATIONS
from baseevidence.longevity_aging_empirical import NONCLAIMS as LONGEVITY_AGING_EMPIRICAL_NONCLAIMS
from baseevidence.longevity_aging_empirical import SCHEMA_ID as LONGEVITY_AGING_EMPIRICAL_SCHEMA
from baseevidence.longevity_aging_empirical import _canonical_json as _canonical_longevity_json
from baseevidence.longevity_aging_empirical import _canonical_number as _canonical_longevity_number
from baseevidence.longevity_aging_empirical import _finite_decimal as _finite_longevity_decimal
from baseevidence.longevity_aging_empirical import _finite_int as _finite_longevity_int
from baseevidence.longevity_aging_empirical import (
    _validate_emitted_report as _validate_longevity_aging_empirical_report,
)
from baseevidence.organismal_exposure_empirical import (
    ANALYSIS_KIND as ORGANISMAL_EXPOSURE_EMPIRICAL_ANALYSIS_KIND,
)
from baseevidence.organismal_exposure_empirical import (
    D1 as EMPIRICAL_EXPOSURE_D1,
)
from baseevidence.organismal_exposure_empirical import (
    D2 as EMPIRICAL_EXPOSURE_D2,
)
from baseevidence.organismal_exposure_empirical import (
    D3 as EMPIRICAL_EXPOSURE_D3,
)
from baseevidence.organismal_exposure_empirical import (
    D4 as EMPIRICAL_EXPOSURE_D4,
)
from baseevidence.organismal_exposure_empirical import (
    D5 as EMPIRICAL_EXPOSURE_D5,
)
from baseevidence.organismal_exposure_empirical import (
    D6 as EMPIRICAL_EXPOSURE_D6,
)
from baseevidence.organismal_exposure_empirical import (
    LIMITATIONS as ORGANISMAL_EXPOSURE_NATIVE_LIMITATIONS,
)
from baseevidence.organismal_exposure_empirical import (
    NONCLAIMS as ORGANISMAL_EXPOSURE_EMPIRICAL_NONCLAIMS,
)
from baseevidence.organismal_exposure_empirical import (
    SCHEMA_ID as ORGANISMAL_EXPOSURE_EMPIRICAL_SCHEMA,
)
from baseevidence.organismal_exposure_empirical import (
    _canonical_number as _canonical_exposure_number,
)
from baseevidence.organismal_exposure_empirical import (
    _finite_decimal as _finite_exposure_decimal,
)
from baseevidence.organismal_exposure_empirical import (
    _finite_int as _finite_exposure_int,
)
from baseevidence.organismal_exposure_empirical import (
    _validate_emitted_report as _validate_organismal_exposure_empirical_report,
)
from baseevidence.organismal_function_empirical import ADVERSE_DOMAIN as EMPIRICAL_ORGANISMAL_ADVERSE_DOMAIN
from baseevidence.organismal_function_empirical import (
    CARDIOPULMONARY_DOMAIN as EMPIRICAL_ORGANISMAL_CARDIOPULMONARY_DOMAIN,
)
from baseevidence.organismal_function_empirical import (
    DURABILITY_DOMAIN as EMPIRICAL_ORGANISMAL_DURABILITY_DOMAIN,
)
from baseevidence.organismal_function_empirical import IMMUNE_DOMAIN as EMPIRICAL_ORGANISMAL_IMMUNE_DOMAIN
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
from baseevidence.organismal_function_empirical import (
    _validate_emitted_report as _validate_organismal_function_empirical_report,
)
from baseevidence.pigmentation_dynamics import (
    _claim_gates as _expected_pigmentation_claim_gates,
)
from baseevidence.pigmentation_dynamics import (
    _evidence_gates as _expected_pigmentation_evidence_gates,
)
from baseevidence.pigmentation_dynamics import (
    _provenance as _validate_pigmentation_provenance,
)
from baseevidence.pigmentation_dynamics import (
    _validate_evidence_ledger as _validate_pigmentation_ledger,
)
from baseevidence.pigmentation_dynamics import (
    _validate_scenarios as _validate_pigmentation_scenarios,
)
from baseevidence.pigmentation_dynamics import (
    _validate_time as _validate_pigmentation_time,
)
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
from baseevidence.pigmentation_empirical import (
    _validate_emitted_report as _validate_pigmentation_empirical_report,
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
from baseevidence.plant_regeneration_generational_empirical import (
    _canonical_number as _canonical_plant_number,
)
from baseevidence.plant_regeneration_generational_empirical import (
    _finite_decimal as _finite_plant_decimal,
)
from baseevidence.plant_regeneration_generational_empirical import (
    _finite_int as _finite_plant_int,
)
from baseevidence.plant_regeneration_generational_empirical import (
    _validate_emitted_report as _validate_plant_regeneration_generational_empirical_report,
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
from baseevidence.regenerative_repair_empirical import LIMITATIONS as REGENERATIVE_REPAIR_NATIVE_LIMITATIONS
from baseevidence.regenerative_repair_empirical import NONCLAIMS as REGENERATIVE_REPAIR_EMPIRICAL_NONCLAIMS
from baseevidence.regenerative_repair_empirical import SCHEMA_ID as REGENERATIVE_REPAIR_EMPIRICAL_SCHEMA
from baseevidence.regenerative_repair_empirical import SCOPE_KEY as REGENERATIVE_REPAIR_SCOPE_KEY
from baseevidence.regenerative_repair_empirical import _canonical_json as _canonical_regenerative_json
from baseevidence.regenerative_repair_empirical import _canonical_number as _canonical_regenerative_number
from baseevidence.regenerative_repair_empirical import _finite_decimal as _finite_regenerative_decimal
from baseevidence.regenerative_repair_empirical import _finite_int as _finite_regenerative_int
from baseevidence.regenerative_repair_empirical import (
    _validate_emitted_report as _validate_regenerative_repair_empirical_report,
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
from baseevidence.reproductive_developmental_empirical import (
    _canonical_number as _canonical_reproductive_number,
)
from baseevidence.reproductive_developmental_empirical import (
    _finite_decimal as _finite_reproductive_decimal,
)
from baseevidence.reproductive_developmental_empirical import (
    _finite_int as _finite_reproductive_int,
)
from baseevidence.reproductive_developmental_empirical import (
    _validate_emitted_report as _validate_reproductive_developmental_empirical_report,
)

SCHEMA_ID = "baseevidence-cross-model-safety-ledger/1"
INPUT_SCHEMA_ID = "baseevidence-cross-model-safety-ledger-input/1"

CLONAL_SCHEMA = "baseevidence-clonal-dynamics-simulation/1"
SPATIAL_SCHEMA = "baseevidence-spatial-clonal-simulation/1"
EPIGENETIC_SCHEMA = "baseevidence-epigenetic-dynamics-simulation/1"
CALIBRATION_SCHEMA = "baseevidence-epigenetic-calibration/1"
PIGMENTATION_SCHEMA = "baseevidence-pigmentation-dynamics-simulation/1"
SUPPORTED_SCHEMAS = frozenset({
    CLONAL_SCHEMA,
    SPATIAL_SCHEMA,
    EPIGENETIC_SCHEMA,
    CALIBRATION_SCHEMA,
    PIGMENTATION_SCHEMA,
    CLONAL_SPATIAL_EMPIRICAL_SCHEMA,
    CHROMATIN_MULTIOMIC_EMPIRICAL_SCHEMA,
    ORGANISMAL_FUNCTION_EMPIRICAL_SCHEMA,
    ORGANISMAL_EXPOSURE_EMPIRICAL_SCHEMA,
    IMMUNE_PATHOLOGY_EMPIRICAL_SCHEMA,
    PIGMENTATION_EMPIRICAL_SCHEMA,
    REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_SCHEMA,
    PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_SCHEMA,
    LONGEVITY_AGING_EMPIRICAL_SCHEMA,
    REGENERATIVE_REPAIR_EMPIRICAL_SCHEMA,
    COMBINATION_INTERACTION_EMPIRICAL_SCHEMA,
    GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA,
    DELIVERY_CELL_COVERAGE_EMPIRICAL_SCHEMA,
})

CLONAL_DOMAIN = "clonal_dynamics.model_output"  # SECRETS-GUARD-IGNORE: schema vocabulary, not a credential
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
} or LONGEVITY_AGING_DOMAIN_LEDGER_KEYS != {
    domain: ledger_key for ledger_key, domain in LONGEVITY_AGING_EMPIRICAL_DOMAINS.items()
}:
    raise RuntimeError("longevity/aging native domain map and inverse are inconsistent")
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
} or REGENERATIVE_REPAIR_DOMAIN_LEDGER_KEYS != {
    domain: ledger_key for ledger_key, domain in REGENERATIVE_REPAIR_EMPIRICAL_DOMAINS.items()
}:
    raise RuntimeError("regenerative-repair native domain map and inverse are inconsistent")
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
} or COMBINATION_INTERACTION_DOMAIN_LEDGER_KEYS != {
    domain: ledger_key for ledger_key, domain in COMBINATION_INTERACTION_EMPIRICAL_DOMAINS.items()
}:
    raise RuntimeError("combination-interaction native domain map and inverse are inconsistent")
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
if (
    tuple(GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_DOMAINS.values())
    != tuple(GENOMIC_INSTABILITY_ONCOGENIC_NATIVE_DOMAINS)
    or set(GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_DOMAINS.values())
    != set(GENOMIC_INSTABILITY_ONCOGENIC_NATIVE_DOMAINS)
    or len(GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_DOMAINS) != 6
    or any(not ledger_key for ledger_key in GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_DOMAINS)
):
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
if (
    tuple(DELIVERY_CELL_COVERAGE_EMPIRICAL_DOMAINS.values())
    != tuple(DELIVERY_CELL_COVERAGE_NATIVE_DOMAINS)
    or set(DELIVERY_CELL_COVERAGE_EMPIRICAL_DOMAINS.values())
    != set(DELIVERY_CELL_COVERAGE_NATIVE_DOMAINS)
    or len(DELIVERY_CELL_COVERAGE_EMPIRICAL_DOMAINS) != 6
    or any(not ledger_key for ledger_key in DELIVERY_CELL_COVERAGE_EMPIRICAL_DOMAINS)
    or DELIVERY_CELL_COVERAGE_DOMAIN_LEDGER_KEYS != {
        domain: domain for domain in DELIVERY_CELL_COVERAGE_EMPIRICAL_DOMAINS.values()
    }
):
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

DELIVERY_CELL_COVERAGE_SELECTOR_KINDS = DELIVERY_SELECTOR_KINDS
DELIVERY_CELL_COVERAGE_EMPIRICAL_SELECTOR_KINDS = DELIVERY_SELECTOR_KINDS
DELIVERY_CELL_COVERAGE_EMPIRICAL_SCOPE_KEY = DELIVERY_CELL_COVERAGE_SCOPE_KEY
DELIVERY_CELL_COVERAGE_EMPIRICAL_MAXIMUM_POSITIVE_CLAIM = DELIVERY_CELL_COVERAGE_MAXIMUM_POSITIVE_CLAIM

NATIVE_DOMAINS = frozenset({
    CLONAL_DOMAIN,
    SPATIAL_DOMAIN,
    EPIGENETIC_DOMAIN,
    *CALIBRATION_DOMAINS.values(),
    *PIGMENTATION_DOMAINS.values(),
    *CLONAL_SPATIAL_EMPIRICAL_DOMAINS.values(),
    *CHROMATIN_MULTIOMIC_EMPIRICAL_DOMAINS.values(),
    *ORGANISMAL_FUNCTION_EMPIRICAL_DOMAINS.values(),
    *ORGANISMAL_EXPOSURE_EMPIRICAL_DOMAINS.values(),
    *IMMUNE_PATHOLOGY_EMPIRICAL_DOMAINS.values(),
    *PIGMENTATION_EMPIRICAL_DOMAINS.values(),
    *REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_DOMAINS.values(),
    *PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_DOMAINS.values(),
    *LONGEVITY_AGING_EMPIRICAL_DOMAINS.values(),
    *REGENERATIVE_REPAIR_EMPIRICAL_DOMAINS.values(),
    *COMBINATION_INTERACTION_EMPIRICAL_DOMAINS.values(),
    *GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_DOMAINS.values(),
    *DELIVERY_CELL_COVERAGE_EMPIRICAL_DOMAINS.values(),
})
_SHARED_SELECTOR_KINDS = (
    "region_ids", "locus_ids", "axis_ids", "feature_ids", "cell_type_ids", "perturbation_ids",
    "endpoint_ids", "outcome_ids", "unit_ids", "assay_ids", "organ_ids", "analyte_ids", "antigen_ids",
    "matrix_ids", "parent_ids", "mating_ids", "pregnancy_ids", "birth_cohort_ids", "conceptus_ids",
    "offspring_ids", "generation_ids", "support_episode_ids", "donor_ids", "founder_ids", "culture_ids",
    "assignment_cluster_ids", "lineage_ids", "clonal_cycle_ids", "explant_ids", "propagule_ids",
    "cross_ids", "seed_ids", "qc_ids",
)
_SCHEMA_SELECTOR_KINDS = {
    "reproductive": REPRODUCTIVE_SELECTOR_KINDS,
    "plant": PLANT_SELECTOR_KINDS,
    "longevity": LONGEVITY_SELECTOR_KINDS,
    "regenerative": REGENERATIVE_SELECTOR_KINDS,
    "combination": COMBINATION_SELECTOR_KINDS,
    "genomic": GENOMIC_SELECTOR_KINDS,
    "delivery": DELIVERY_SELECTOR_KINDS,
}
_OPTIONAL_REQUIREMENT_SELECTOR_KINDS = frozenset({
    *_SHARED_SELECTOR_KINDS,
    *(kind for kinds in _SCHEMA_SELECTOR_KINDS.values() for kind in kinds),
})
_PLANT_DOMAINS = frozenset(PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_DOMAINS.values())
_LONGEVITY_DOMAINS = frozenset(LONGEVITY_AGING_EMPIRICAL_DOMAINS.values())
_REGENERATIVE_DOMAINS = frozenset(REGENERATIVE_REPAIR_EMPIRICAL_DOMAINS.values())
_COMBINATION_DOMAINS = frozenset(COMBINATION_INTERACTION_EMPIRICAL_DOMAINS.values())
_GENOMIC_DOMAINS = frozenset(GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_DOMAINS.values())
_DELIVERY_DOMAINS = frozenset(DELIVERY_CELL_COVERAGE_EMPIRICAL_DOMAINS.values())
_REPRODUCTIVE_DOMAINS = frozenset(REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_DOMAINS.values())
_CHROMATIN_DOMAINS = frozenset(CHROMATIN_MULTIOMIC_EMPIRICAL_DOMAINS.values())
_IMMUNE_DOMAINS = frozenset(IMMUNE_PATHOLOGY_EMPIRICAL_DOMAINS.values())
_EXPOSURE_DOMAINS = frozenset(ORGANISMAL_EXPOSURE_EMPIRICAL_DOMAINS.values())
_PIGMENTATION_EMPIRICAL_DOMAINS = frozenset(PIGMENTATION_EMPIRICAL_DOMAINS.values())
_ORGANISMAL_FUNCTION_DOMAINS = frozenset(ORGANISMAL_FUNCTION_EMPIRICAL_DOMAINS.values())
_PLANT_UNIQUE_SELECTORS = tuple(
    kind for kind in PLANT_SELECTOR_KINDS
    if kind not in {"generation_ids", "endpoint_ids", "assay_ids", "unit_ids"}
)
_LONGEVITY_UNIQUE_SELECTORS = tuple(
    kind for kind in LONGEVITY_SELECTOR_KINDS
    if kind not in {"unit_ids", "assay_ids", "organ_ids", "qc_ids"}
)
_REGENERATIVE_UNIQUE_SELECTORS = tuple(
    kind for kind in REGENERATIVE_SELECTOR_KINDS
    if kind not in {"unit_ids", "assay_ids", "organ_ids", "qc_ids"}
)
_COMBINATION_SHARED_SELECTORS = frozenset({
    "unit_ids", "assay_ids", "matrix_ids", "qc_ids",
    *PLANT_SELECTOR_KINDS, *LONGEVITY_SELECTOR_KINDS, *REGENERATIVE_SELECTOR_KINDS,
})
_COMBINATION_UNIQUE_SELECTORS = tuple(
    kind for kind in COMBINATION_SELECTOR_KINDS if kind not in _COMBINATION_SHARED_SELECTORS
)
_GENOMIC_SHARED_SELECTORS = frozenset({
    *_SHARED_SELECTOR_KINDS,
    *PLANT_SELECTOR_KINDS, *LONGEVITY_SELECTOR_KINDS, *REGENERATIVE_SELECTOR_KINDS,
    *COMBINATION_SELECTOR_KINDS, *REPRODUCTIVE_SELECTOR_KINDS,
})
_GENOMIC_UNIQUE_SELECTORS = tuple(
    kind for kind in GENOMIC_SELECTOR_KINDS if kind not in _GENOMIC_SHARED_SELECTORS
)
_DELIVERY_SHARED_SELECTORS = frozenset({
    *_SHARED_SELECTOR_KINDS,
    *PLANT_SELECTOR_KINDS, *LONGEVITY_SELECTOR_KINDS, *REGENERATIVE_SELECTOR_KINDS,
    *COMBINATION_SELECTOR_KINDS, *REPRODUCTIVE_SELECTOR_KINDS, *GENOMIC_SELECTOR_KINDS,
})
_DELIVERY_UNIQUE_SELECTORS = tuple(
    kind for kind in DELIVERY_SELECTOR_KINDS if kind not in _DELIVERY_SHARED_SELECTORS
)
_REPRODUCTIVE_TYPED_SELECTORS = (
    "parent_ids", "mating_ids", "pregnancy_ids", "birth_cohort_ids", "conceptus_ids",
    "offspring_ids", "generation_ids", "support_episode_ids",
)
_RESTRICTED_SELECTOR_RULE_SPECS = (
    {
        "domains": _PLANT_DOMAINS,
        "selectors": frozenset(PLANT_SELECTOR_KINDS),
        "empty_shared": ("region_ids", "locus_ids", "axis_ids"),
        "message": "plant regeneration/generational requirements accept only their fifteen typed lifecycle/endpoint/assay/unit/QC selectors",
    },
    {
        "domains": _LONGEVITY_DOMAINS,
        "selectors": frozenset(LONGEVITY_SELECTOR_KINDS),
        "empty_shared": ("region_ids", "locus_ids", "axis_ids"),
        "message": "longevity/aging requirements accept only their native occurrence and post-withdrawal mirror selectors",
    },
    {
        "domains": _REGENERATIVE_DOMAINS,
        "selectors": frozenset(REGENERATIVE_SELECTOR_KINDS),
        "empty_shared": ("region_ids", "locus_ids", "axis_ids"),
        "message": "regenerative-repair requirements accept only their native occurrence and post-withdrawal mirror selectors",
    },
    {
        "domains": _COMBINATION_DOMAINS,
        "selectors": frozenset(COMBINATION_SELECTOR_KINDS),
        "empty_shared": ("region_ids", "locus_ids", "axis_ids"),
        "message": "combination-interaction requirements accept only their native whole-occurrence and D5 mirror selectors",
    },
    {
        "domains": _REPRODUCTIVE_DOMAINS,
        "selectors": frozenset(REPRODUCTIVE_SELECTOR_KINDS),
        "empty_shared": ("region_ids", "locus_ids", "axis_ids"),
        "message": "reproductive/developmental requirements accept only their eleven typed subject/generation/endpoint/unit/assay selectors",
    },
    {
        "domains": _GENOMIC_DOMAINS,
        "selectors": frozenset(GENOMIC_SELECTOR_KINDS),
        "empty_shared": ("axis_ids",),
        "message": "genomic-instability/oncogenic requirements accept only their native whole-occurrence and D6 terminal/post-discontinuation mirror selectors",
        "empty_message": "genomic-instability/oncogenic requirements support only an empty {kind} list",
    },
    {
        "domains": _DELIVERY_DOMAINS,
        "selectors": frozenset(DELIVERY_SELECTOR_KINDS),
        "empty_shared": ("axis_ids",),
        "message": "delivery-coverage requirements accept only their native whole-occurrence target population/cell identity, region/compartment, assay, coverage, comparator, time/redose/withdrawal, and persistence selectors",
        "empty_message": "delivery-coverage requirements support only an empty {kind} list",
    },
)
_RESTRICTED_SELECTOR_RULE_BY_DOMAIN = {
    domain: rule for rule in _RESTRICTED_SELECTOR_RULE_SPECS for domain in rule["domains"]
}
_FALLBACK_DOMAIN_BRANCH_HANDLED = frozenset({
    *_ORGANISMAL_FUNCTION_DOMAINS, *_PIGMENTATION_EMPIRICAL_DOMAINS, *_EXPOSURE_DOMAINS,
    *_IMMUNE_DOMAINS, *_REPRODUCTIVE_DOMAINS, *_PLANT_DOMAINS, *_LONGEVITY_DOMAINS,
    *_REGENERATIVE_DOMAINS, *_COMBINATION_DOMAINS, *_GENOMIC_DOMAINS, *_DELIVERY_DOMAINS,
})
_SELECTOR_ADMISSION_RULES = (
    {
        "mode": "allowed_domains",
        "selectors": _PLANT_UNIQUE_SELECTORS,
        "allowed_domains": frozenset({*_PLANT_DOMAINS, *_LONGEVITY_DOMAINS, *_REGENERATIVE_DOMAINS, *_COMBINATION_DOMAINS, *_GENOMIC_DOMAINS, *_DELIVERY_DOMAINS}),
        "message": "plant donor/founder/culture/assignment-cluster/lineage/cycle/explant/propagule/cross/seed/QC IDs are supported only for plant regeneration/generational or longevity/aging empirical domains",
    },
    {
        "mode": "allowed_domains",
        "selectors": _LONGEVITY_UNIQUE_SELECTORS,
        "allowed_domains": frozenset({*_LONGEVITY_DOMAINS, *_REGENERATIVE_DOMAINS, *_COMBINATION_DOMAINS, *_GENOMIC_DOMAINS, *_DELIVERY_DOMAINS}),
        "message": "longevity/aging typed unit/scope/survival/terminal/requirement/observation/challenge/pathology/mirror IDs are supported only for longevity/aging empirical domains",
    },
    {
        "mode": "allowed_domains",
        "selectors": _REGENERATIVE_UNIQUE_SELECTORS,
        "allowed_domains": frozenset({*_REGENERATIVE_DOMAINS, *_LONGEVITY_DOMAINS, *_PLANT_DOMAINS, *_COMBINATION_DOMAINS, *_GENOMIC_DOMAINS, *_DELIVERY_DOMAINS}),
        "message": "regenerative-repair typed population/design/tissue/intervention/stratum/unit/wound/region/endpoint/modality/batch/QC/lifecycle/mirror IDs are supported only for regenerative-repair empirical domains",
    },
    {
        "mode": "allowed_domains",
        "selectors": _COMBINATION_UNIQUE_SELECTORS,
        "allowed_domains": frozenset({*_COMBINATION_DOMAINS, *_GENOMIC_DOMAINS, *_DELIVERY_DOMAINS}),
        "message": "combination-interaction typed regimen/component-set/unit/requirement/assay/QC/observation/adverse/time/mirror IDs are supported only for combination-interaction empirical domains",
    },
    {
        "mode": "allowed_domains",
        "selectors": _GENOMIC_UNIQUE_SELECTORS,
        "allowed_domains": frozenset({*_GENOMIC_DOMAINS, *_DELIVERY_DOMAINS}),
        "message": "genomic-instability/oncogenic typed source/model/design/species/population/exposure/stratum/cohort/site/assignment/unit/tissue/organ/requirement/assay/QC/time/cessation/structural/mutation/off-target/locus/region/clone/lineage/selection/lesion/pathology/incidence/terminal/mirror IDs are supported only for genomic-instability/oncogenic empirical domains",
    },
    {
        "mode": "allowed_domains",
        "selectors": _DELIVERY_UNIQUE_SELECTORS,
        "allowed_domains": _DELIVERY_DOMAINS,
        "message": "delivery-coverage typed target population/cell identity, region/compartment, assay, coverage, comparator, time/redose/withdrawal, and persistence IDs are supported only for delivery-coverage empirical domains",
    },
    {
        "mode": "allowed_domains",
        "selectors": _REPRODUCTIVE_TYPED_SELECTORS,
        "allowed_domains": frozenset({*_REPRODUCTIVE_DOMAINS, *_PLANT_DOMAINS, *_DELIVERY_DOMAINS}),
        "message": "parent/mating/pregnancy/birth-cohort/conceptus/offspring/generation/support-episode IDs are supported only for reproductive/developmental or plant regeneration/generational empirical domains",
    },
    {"mode": "restricted"},
    {
        "mode": "allowed_domains",
        "selectors": ("feature_ids", "perturbation_ids"),
        "allowed_domains": _CHROMATIN_DOMAINS,
        "message": "feature/cell_type/perturbation IDs are supported only for chromatin/multi-omic empirical domains",
    },
    {
        "mode": "allowed_domains",
        "selectors": ("cell_type_ids",),
        "allowed_domains": frozenset({*_CHROMATIN_DOMAINS, *_IMMUNE_DOMAINS}),
        "message": "feature/cell_type/perturbation IDs are supported only for chromatin/multi-omic or immune-pathology empirical domains",
    },
    {
        "mode": "allowed_domains",
        "selectors": ("analyte_ids",),
        "allowed_domains": _EXPOSURE_DOMAINS,
        "message": "analyte IDs are supported only for organismal-exposure empirical domains",
    },
    {
        "mode": "allowed_domains",
        "selectors": ("matrix_ids",),
        "allowed_domains": frozenset({*_EXPOSURE_DOMAINS, *_IMMUNE_DOMAINS, *_COMBINATION_DOMAINS, *_GENOMIC_DOMAINS, *_DELIVERY_DOMAINS}),
        "message": "analyte/matrix IDs are supported only for organismal-exposure or immune-pathology empirical domains",
    },
    {
        "mode": "allowed_domains",
        "selectors": ("antigen_ids",),
        "allowed_domains": _IMMUNE_DOMAINS,
        "message": "antigen IDs are supported only for immune-pathology empirical domains",
    },
    {
        "mode": "forbidden_domains",
        "selectors": ("endpoint_ids", "outcome_ids", "organ_ids"),
        "forbidden_domains": _EXPOSURE_DOMAINS,
        "message": "endpoint/outcome/organ IDs are not supported for organismal-exposure empirical domains",
    },
    {
        "mode": "forbidden_domains",
        "selectors": ("outcome_ids", "organ_ids"),
        "forbidden_domains": _PIGMENTATION_EMPIRICAL_DOMAINS,
        "message": "outcome/organ IDs are supported only for organismal-function empirical domains",
    },
    {
        "mode": "forbidden_domains",
        "selectors": ("endpoint_ids", "outcome_ids", "unit_ids", "assay_ids", "organ_ids"),
        "forbidden_domains": NATIVE_DOMAINS - _FALLBACK_DOMAIN_BRANCH_HANDLED,
        "message": "endpoint/outcome/unit/assay/organ IDs are supported only for organismal-function and pigmentation empirical domains",
    },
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

MAX_REQUEST_BYTES = 4_000_000
MAX_REPORT_BYTES = 64_000_000
MAX_AGGREGATE_REPORT_BYTES = 128_000_000
MAX_OUTPUT_BYTES = 32_000_000
# Regenerative-repair and combination-interaction projection/reporting intentionally share this universal declared cap.
DECLARED_MAX_OUTPUT_BYTES = MAX_OUTPUT_BYTES
MAX_JSON_NESTING = 128
MAX_PROVISIONAL_JSON_NODES = 2_000_000
MAX_PROVISIONAL_JSON_STRING_BYTES = 32_000_000
MAX_REPORTS = 16
MAX_CLAIMS = 32
MAX_REQUIREMENTS_PER_CLAIM = 64
MAX_TOTAL_REQUIREMENTS = 256
MAX_IDS_PER_KIND = 256
MAX_IMMUNE_CANDIDATE_SCOPES = 1_000_000
MAX_IMMUNE_SELECTOR_OCCURRENCES = 1_000_000
MAX_IMMUNE_GAP_WORK = 8_000_000
MAX_REPRODUCTIVE_CANDIDATE_SCOPES = 1_000_000
MAX_REPRODUCTIVE_SELECTOR_OCCURRENCES = 1_000_000
MAX_REPRODUCTIVE_SELECTOR_GAP_WORK = 8_000_000
MAX_PLANT_CANDIDATE_SCOPES = 1_000_000
MAX_PLANT_SELECTOR_OCCURRENCES = 1_000_000
MAX_PLANT_SELECTOR_GAP_WORK = 8_000_000
MAX_LONGEVITY_CANDIDATE_SCOPES = 1_000_000
MAX_LONGEVITY_SELECTOR_OCCURRENCES = 1_000_000
MAX_LONGEVITY_SELECTOR_GAP_WORK = 8_000_000
MAX_LONGEVITY_ADAPTER_STATUS_RECORDS = 1_000_000
MAX_LONGEVITY_ADAPTER_STATUS_WORK = 8_000_000
MAX_LONGEVITY_ADAPTER_SERIALIZED_BYTES = MAX_OUTPUT_BYTES
_LONGEVITY_ADAPTER_MIN_STATUS_BYTES = 256
MAX_REGENERATIVE_CANDIDATE_SCOPES = 1_000_000
MAX_REGENERATIVE_SELECTOR_OCCURRENCES = 1_000_000
MAX_REGENERATIVE_SELECTOR_GAP_WORK = 8_000_000
MAX_REGENERATIVE_ADAPTER_STATUS_RECORDS = 1_000_000
MAX_REGENERATIVE_ADAPTER_STATUS_WORK = 8_000_000
MAX_REGENERATIVE_ADAPTER_SERIALIZED_BYTES = MAX_OUTPUT_BYTES
_REGENERATIVE_ADAPTER_MIN_STATUS_BYTES = 256
MAX_REGENERATIVE_SOURCE_BYTES = MAX_REPORT_BYTES
MAX_REGENERATIVE_JSON_NODES = 2_000_000
MAX_REGENERATIVE_JSON_NESTING = MAX_JSON_NESTING
MAX_REGENERATIVE_JSON_STRING_BYTES = 32_000_000
MAX_REGENERATIVE_OCCURRENCES = 1_000_000
MAX_REGENERATIVE_COMPARISONS = 4_000_000
MAX_REGENERATIVE_UNIT_COMPONENTS = 1_000_000
MAX_REGENERATIVE_SITES_WOUNDS = 1_000_000
MAX_REGENERATIVE_COHORTS_STRATA = 1_000_000
MAX_REGENERATIVE_MODALITY_BATCH_QC = 2_000_000
MAX_REGENERATIVE_SCHEDULE_TERMINAL = 2_000_000
MAX_REGENERATIVE_SUPPORT_EPISODES = 1_000_000
MAX_REGENERATIVE_MIRRORS = 1_000_000
MAX_REGENERATIVE_ANALYSIS_DENOMINATORS = 2_000_000
MAX_REGENERATIVE_RAW_LIFECYCLE_ITEMS = 512
MAX_REGENERATIVE_RAW_LIFECYCLE_REPLICATION_WORK = 200_000
MAX_REGENERATIVE_SERIALIZED_MARGIN_BYTES = 512_000
MAX_COMBINATION_CANDIDATE_SCOPES = 1_000_000
MAX_COMBINATION_SELECTOR_OCCURRENCES = 1_000_000
MAX_COMBINATION_SELECTOR_GAP_WORK = 8_000_000
MAX_COMBINATION_ADAPTER_STATUS_RECORDS = 1_000_000
MAX_COMBINATION_ADAPTER_STATUS_WORK = 8_000_000
MAX_COMBINATION_ADAPTER_SERIALIZED_BYTES = MAX_OUTPUT_BYTES
MAX_COMBINATION_SOURCE_BYTES = MAX_REPORT_BYTES
MAX_COMBINATION_JSON_NODES = 1_000_000
MAX_COMBINATION_JSON_NESTING = MAX_JSON_NESTING
MAX_COMBINATION_JSON_STRING_BYTES = 32_000_000
MAX_COMBINATION_OCCURRENCES = 1_000_000
MAX_COMBINATION_COMPARISONS = 4_000_000
MAX_COMBINATION_UNIT_COMPONENTS = 1_000_000
MAX_COMBINATION_ARMS_STRATA = 1_000_000
MAX_COMBINATION_REQUIREMENTS_SCHEDULES = 2_000_000
MAX_COMBINATION_ASSAY_QC = 2_000_000
MAX_COMBINATION_OBSERVATIONS_ADVERSE = 2_000_000
MAX_COMBINATION_MIRRORS = 1_000_000
MAX_COMBINATION_RAW_REGISTRY_ITEMS = 600_000
MAX_COMBINATION_RAW_STRUCTURE_WORK = 8_000_000
MAX_COMBINATION_SERIALIZED_MARGIN_BYTES = 512_000
MAX_GENOMIC_CANDIDATE_SCOPES = 1_000_000
MAX_GENOMIC_SELECTOR_OCCURRENCES = 1_000_000
MAX_GENOMIC_SELECTOR_GAP_WORK = 8_000_000
MAX_GENOMIC_ADAPTER_STATUS_RECORDS = 1_000_000
MAX_GENOMIC_ADAPTER_STATUS_WORK = 8_000_000
MAX_GENOMIC_ADAPTER_SERIALIZED_BYTES = MAX_OUTPUT_BYTES
MAX_GENOMIC_OUTPUT_BYTES = MAX_OUTPUT_BYTES
MAX_GENOMIC_SOURCE_BYTES = MAX_REPORT_BYTES
MAX_GENOMIC_JSON_NODES = 1_000_000
MAX_GENOMIC_JSON_NESTING = MAX_JSON_NESTING
MAX_GENOMIC_JSON_STRING_BYTES = 32_000_000
MAX_GENOMIC_OCCURRENCES = 1_000_000
MAX_GENOMIC_COMPARISONS = 4_000_000
MAX_GENOMIC_CLONE_WORK = 2_000_000
MAX_GENOMIC_LESION_WORK = 2_000_000
MAX_GENOMIC_UNITS_ASSIGNMENTS = 1_000_000
MAX_GENOMIC_ARMS_STRATA = 1_000_000
MAX_GENOMIC_REQUIREMENTS_SCHEDULES = 2_000_000
MAX_GENOMIC_ASSAY_QC = 2_000_000
MAX_GENOMIC_OBSERVATIONS = 2_000_000
MAX_GENOMIC_MIRRORS = 1_000_000
MAX_GENOMIC_RAW_REGISTRY_ITEMS = 600_000
MAX_GENOMIC_RAW_STRUCTURE_WORK = 8_000_000
MAX_GENOMIC_SERIALIZED_MARGIN_BYTES = 512_000
MAX_DELIVERY_CANDIDATE_SCOPES = 1_000_000
MAX_DELIVERY_SELECTOR_OCCURRENCES = 1_000_000
MAX_DELIVERY_SELECTOR_GAP_WORK = 8_000_000
MAX_DELIVERY_ADAPTER_STATUS_RECORDS = 1_000_000
MAX_DELIVERY_ADAPTER_STATUS_WORK = 8_000_000
MAX_DELIVERY_ADAPTER_SERIALIZED_BYTES = MAX_OUTPUT_BYTES
MAX_DELIVERY_OUTPUT_BYTES = MAX_OUTPUT_BYTES
MAX_DELIVERY_SOURCE_BYTES = MAX_REPORT_BYTES
MAX_DELIVERY_JSON_NODES = 1_000_000
MAX_DELIVERY_JSON_NESTING = MAX_JSON_NESTING
MAX_DELIVERY_JSON_STRING_BYTES = 32_000_000
MAX_DELIVERY_OCCURRENCES = 1_000_000
MAX_DELIVERY_COMPARISONS = 4_000_000
MAX_DELIVERY_UNITS_ASSIGNMENTS = 1_000_000
MAX_DELIVERY_ARMS_STRATA = 1_000_000
MAX_DELIVERY_REQUIREMENTS_SCHEDULES = 2_000_000
MAX_DELIVERY_ASSAY_QC = 2_000_000
MAX_DELIVERY_OBSERVATIONS = 2_000_000
MAX_DELIVERY_INVENTORY_RECORDS = 1_000_000
MAX_DELIVERY_RAW_REGISTRY_ITEMS = 600_000
MAX_DELIVERY_RAW_STRUCTURE_WORK = 8_000_000
MAX_DELIVERY_SERIALIZED_MARGIN_BYTES = 512_000
MAX_SOURCE_PAIRS = MAX_REPORTS * (MAX_REPORTS - 1) // 2
READ_CHUNK_BYTES = 1_048_576
SHA256_RE = re.compile(r"[0-9a-f]{64}\Z")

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


_MAX_ERROR_TEXT_BYTES = 160
_MAX_ERROR_SAMPLE_KEYS = 8


def _truncate_utf8(value: str, maximum_bytes: int = _MAX_ERROR_TEXT_BYTES) -> str:
    if maximum_bytes <= 0:
        return ""
    pieces: list[str] = []
    prefix_bytes = [0]
    total = 0
    truncated = False
    for char in value:
        encoded = char.encode("utf-8", "backslashreplace")
        if total + len(encoded) > maximum_bytes:
            truncated = True
            break
        pieces.append(encoded.decode("utf-8"))
        total += len(encoded)
        prefix_bytes.append(total)
    if not truncated:
        return "".join(pieces)
    length = len(value)
    suffix_builders = (
        lambda omitted: f"... ({omitted} chars omitted)",
        lambda omitted: f"... ({omitted} omitted)",
        lambda omitted: f"...{omitted}",
        lambda omitted: "...",
    )
    for suffix_builder in suffix_builders:
        for prefix_length in range(len(pieces), -1, -1):
            omitted = length - prefix_length
            suffix = suffix_builder(omitted)
            if prefix_bytes[prefix_length] + len(suffix.encode("utf-8")) <= maximum_bytes:
                return "".join(pieces[:prefix_length]) + suffix
    return "".join(pieces)


def _json_exact_equal(left: Any, right: Any) -> bool:
    try:
        stack: list[tuple[Any, Any, int]] = [(left, right, 1)]
        nodes = 0
        while stack:
            current_left, current_right, depth = stack.pop()
            if depth > MAX_JSON_NESTING:
                return False
            nodes += 1
            if nodes > MAX_PROVISIONAL_JSON_NODES:
                return False
            if isinstance(current_left, Mapping):
                if not isinstance(current_right, Mapping) or len(current_left) != len(current_right):
                    return False
                for key, value in current_left.items():
                    if not isinstance(key, str) or key not in current_right:
                        return False
                    stack.append((value, current_right[key], depth + 1))
                continue
            if isinstance(current_left, (list, tuple)):
                if (
                    not isinstance(current_right, (list, tuple))
                    or len(current_left) != len(current_right)
                ):
                    return False
                for left_item, right_item in zip(current_left, current_right):
                    stack.append((left_item, right_item, depth + 1))
                continue
            if current_left is None or current_right is None:
                if current_left is not None or current_right is not None:
                    return False
                continue
            if isinstance(current_left, bool) or isinstance(current_right, bool):
                if not (
                    isinstance(current_left, bool)
                    and isinstance(current_right, bool)
                    and current_left is current_right
                ):
                    return False
                continue
            if isinstance(current_left, str):
                if not isinstance(current_right, str) or current_left != current_right:
                    return False
                continue
            if isinstance(current_left, (int, float, Decimal)):
                if type(current_left) is not type(current_right) or current_left != current_right:
                    return False
                continue
            return False
        return True
    except (TypeError, ValueError, KeyError, OverflowError, RecursionError, ArithmeticError):
        return False


def _cached_plan_current_report(
    document: Any,
    cached_plan: Mapping[str, Any],
    source_id: str,
    scope_id: str,
    pin: Any,
    label: str,
) -> Mapping[str, Any]:
    if not isinstance(document, Mapping):
        raise ValueError(f"source {source_id} {label} report must be a JSON object")
    if not isinstance(cached_plan, Mapping):
        raise ValueError(f"source {source_id} {label} cached plan must be an object")
    if not isinstance(scope_id, str):
        raise ValueError(f"source {source_id} {label} scope_id must be a string")
    if cached_plan.get("source_id") != source_id or not isinstance(cached_plan.get("source_id"), str):
        raise ValueError(f"source {source_id} {label} cached plan source_id does not match current source")
    if cached_plan.get("scope_id") != scope_id or not isinstance(cached_plan.get("scope_id"), str):
        raise ValueError(f"source {source_id} {label} cached plan scope_id does not match current scope")
    if document.get("scope_id") != scope_id:
        raise ValueError(f"source {source_id} {label} document scope_id does not match current scope")
    if not isinstance(pin, Mapping):
        raise ValueError(f"source {source_id} {label} current pin must be an object")
    cached_pin = cached_plan.get("pin")
    if not isinstance(cached_pin, Mapping):
        raise ValueError(f"source {source_id} {label} cached plan pin must be an object")
    for pin_name, pin_value in (("current pin", pin), ("cached plan pin", cached_pin)):
        bytes_value = pin_value.get("bytes")
        sha_value = pin_value.get("sha256")
        path_value = pin_value.get("path")
        if type(bytes_value) is not int or bytes_value < 0:
            raise ValueError(
                f"source {source_id} {label} {pin_name} bytes must be a nonnegative integer"
            )
        if not isinstance(sha_value, str) or SHA256_RE.fullmatch(sha_value) is None:
            raise ValueError(
                f"source {source_id} {label} {pin_name} sha256 must be 64 lowercase hexadecimal characters"
            )
        if path_value is not None and not isinstance(path_value, str):
            raise ValueError(f"source {source_id} {label} {pin_name} path must be a string")
    if not _json_exact_equal(pin, cached_pin):
        raise ValueError(f"source {source_id} {label} cached plan pin does not match current pin")
    if "native_report" not in cached_plan:
        raise ValueError(f"source {source_id} {label} cached plan is missing native_report")
    cached_report = cached_plan["native_report"]
    if cached_report is document:
        return document
    if not isinstance(cached_report, Mapping):
        raise ValueError(
            f"source {source_id} {label} cached plan native_report must be an object"
        )
    if not _json_exact_equal(cached_report, document):
        raise ValueError(
            f"source {source_id} {label} cached plan native_report does not match current document"
        )
    return document


def _bounded_repr(value: Any, maximum_bytes: int = _MAX_ERROR_TEXT_BYTES) -> str:
    if isinstance(value, str):
        if len(value) <= maximum_bytes:
            return _truncate_utf8(repr(value), maximum_bytes)
        clipped = _truncate_utf8(value, max(1, maximum_bytes - 32))
        return _truncate_utf8(repr(clipped), maximum_bytes)
    if value is None or isinstance(value, (bool, int, float)):
        return _truncate_utf8(repr(value), maximum_bytes)
    if isinstance(value, Mapping):
        if not value:
            return "{}"
        parts: list[str] = []
        for index, (key, child) in enumerate(value.items()):
            if index >= 4:
                parts.append(f"... ({len(value) - index} items omitted)")
                break
            parts.append(
                f"{_bounded_repr(key, max(16, maximum_bytes // 4))}: "
                f"{_bounded_repr(child, max(16, maximum_bytes // 4))}"
            )
        return _truncate_utf8("{" + ", ".join(parts) + "}", maximum_bytes)
    if isinstance(value, (list, tuple)):
        if not value:
            return "[]" if isinstance(value, list) else "()"
        parts = []
        for index, child in enumerate(value):
            if index >= 4:
                parts.append(f"... ({len(value) - index} items omitted)")
                break
            parts.append(_bounded_repr(child, max(16, maximum_bytes // 4)))
        open_bracket, close_bracket = ("[", "]") if isinstance(value, list) else ("(", ")")
        return _truncate_utf8(open_bracket + ", ".join(parts) + close_bracket, maximum_bytes)
    try:
        return _truncate_utf8(repr(value), maximum_bytes)
    except Exception:
        return f"<{type(value).__name__}>"


def _bounded_key_sample(keys: Sequence[str], *, limit: int = _MAX_ERROR_SAMPLE_KEYS) -> str:
    ordered = sorted(keys)
    shown = [_bounded_repr(key, 32) for key in ordered[:limit]]
    omitted = len(ordered) - len(shown)
    if omitted:
        shown.append(f"... ({omitted} more omitted)")
    return _truncate_utf8(", ".join(shown), _MAX_ERROR_TEXT_BYTES * 2)


def _mapping(value: Any, name: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping) or any(not isinstance(key, str) for key in value):
        raise ValueError(f"{name} must be an object with string keys")
    return value


def _sequence(value: Any, name: str) -> Sequence[Any]:
    if isinstance(value, (str, bytes, bytearray)) or not isinstance(value, Sequence):
        raise ValueError(f"{name} must be an array")
    return value


def _keys(value: Mapping[str, Any], *, required: set[str], name: str, optional: set[str] = frozenset()) -> None:
    missing = sorted(required - value.keys())
    unknown = sorted(value.keys() - required - optional)
    if missing:
        raise ValueError(f"{name} is missing required field(s): {_bounded_key_sample(missing)}")
    if unknown:
        raise ValueError(f"{name} has unknown field(s): {_bounded_key_sample(unknown)}")


def _text(value: Any, name: str, *, maximum: int = 200) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{name} must be a nonempty string")
    if len(value) > maximum:
        raise ValueError(f"{name} exceeds {maximum} characters")
    return value


def _boolean(value: Any, name: str) -> bool:
    if type(value) is not bool:
        raise ValueError(f"{name} must be a boolean")
    return value


def _count(value: Any, name: str, *, minimum: int, maximum: int) -> int:
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError(f"{name} must be an integer from {minimum} to {maximum}")
    return value


def _string_array(value: Any, name: str, *, maximum_items: int = 256, maximum_text: int = 4000) -> list[str]:
    items = _sequence(value, name)
    if len(items) > maximum_items:
        raise ValueError(f"{name} exceeds {maximum_items} entries")
    return [_text(item, f"{name}[{index}]", maximum=maximum_text) for index, item in enumerate(items)]


def _id_list(value: Any, name: str) -> list[str]:
    items = _string_array(value, name, maximum_items=MAX_IDS_PER_KIND, maximum_text=200)
    if len(set(items)) != len(items):
        raise ValueError(f"{name} must contain exact unique IDs")
    return sorted(items)


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON object key: {_bounded_repr(key)}")
        result[key] = value
    return result


def _reject_constant(value: str) -> None:
    raise ValueError(f"non-finite JSON number is not allowed: {_truncate_utf8(value)}")


def _finite_float(value: str) -> float:
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"non-finite JSON number is not allowed: {_truncate_utf8(value)}")
    return number


def _build_schema_config(
    *,
    raw_label: str,
    aggregate_label: str,
    limit_specs: Sequence[tuple[str, str, bool, bool]],
    raw_registry_keys: Sequence[str] = (),
    raw_occurrence_keys: Sequence[str] = (),
    raw_validate_arm_ids: bool = False,
) -> dict[str, Any]:
    resource_limits: dict[str, str] = {}
    adapter_limits: list[tuple[str, str]] = []
    aggregate_limits: dict[str, str] = {}
    for key, limit_name, adapter, aggregate in limit_specs:
        resource_limits[key] = limit_name
        if adapter:
            adapter_limits.append((key, limit_name))
        if aggregate:
            aggregate_limits[key] = limit_name
    config: dict[str, Any] = {
        "raw_label": raw_label,
        "aggregate_label": aggregate_label,
        "resource_limits": resource_limits,
        "adapter_limits": tuple(adapter_limits),
        "aggregate_resource_limits": aggregate_limits,
        "json_nodes": resource_limits.get("json_nodes"),
        "json_nesting": resource_limits.get("json_nesting"),
        "json_string_bytes": resource_limits.get("json_string_bytes"),
        "raw_registry_items": resource_limits.get("raw_registry_items"),
        "raw_structure_work": resource_limits.get("raw_structure_work"),
        "status_records": resource_limits.get("preflight_status_records"),
        "status_work": resource_limits.get("preflight_status_work"),
        "serialized_bound": resource_limits.get("serialized_lower_bound_bytes"),
        "raw_validate_arm_ids": raw_validate_arm_ids,
    }
    if raw_registry_keys:
        config["raw_registry_keys"] = tuple(raw_registry_keys)
    if raw_occurrence_keys:
        config["raw_occurrence_keys"] = tuple(raw_occurrence_keys)
    return config


_LONGEVITY_SCHEMA_CONFIG = _build_schema_config(
    raw_label="longevity/aging",
    aggregate_label="longevity/aging",
    limit_specs=(
        ("candidate_scopes", "MAX_LONGEVITY_CANDIDATE_SCOPES", False, False),
        ("selector_occurrences", "MAX_LONGEVITY_SELECTOR_OCCURRENCES", False, False),
        ("selector_gap_work", "MAX_LONGEVITY_SELECTOR_GAP_WORK", False, False),
        ("preflight_status_records", "MAX_LONGEVITY_ADAPTER_STATUS_RECORDS", True, False),
        ("preflight_status_work", "MAX_LONGEVITY_ADAPTER_STATUS_WORK", True, False),
        ("serialized_lower_bound_bytes", "MAX_LONGEVITY_ADAPTER_SERIALIZED_BYTES", True, False),
    ),
)
_REGENERATIVE_SCHEMA_CONFIG = _build_schema_config(
    raw_label="regenerative-repair",
    aggregate_label="regenerative-repair",
    limit_specs=(
        ("source_bytes", "MAX_REGENERATIVE_SOURCE_BYTES", True, True),
        ("json_nodes", "MAX_REGENERATIVE_JSON_NODES", True, True),
        ("json_nesting", "MAX_REGENERATIVE_JSON_NESTING", True, False),
        ("json_string_bytes", "MAX_REGENERATIVE_JSON_STRING_BYTES", True, True),
        ("candidate_scopes", "MAX_REGENERATIVE_CANDIDATE_SCOPES", True, True),
        ("selector_occurrences", "MAX_REGENERATIVE_SELECTOR_OCCURRENCES", False, False),
        ("selector_gap_work", "MAX_REGENERATIVE_SELECTOR_GAP_WORK", False, False),
        ("occurrences", "MAX_REGENERATIVE_OCCURRENCES", True, True),
        ("comparisons", "MAX_REGENERATIVE_COMPARISONS", True, True),
        ("unit_components", "MAX_REGENERATIVE_UNIT_COMPONENTS", True, True),
        ("sites_wounds", "MAX_REGENERATIVE_SITES_WOUNDS", True, True),
        ("cohorts_strata", "MAX_REGENERATIVE_COHORTS_STRATA", True, True),
        ("modality_batch_qc", "MAX_REGENERATIVE_MODALITY_BATCH_QC", True, True),
        ("schedules_terminal", "MAX_REGENERATIVE_SCHEDULE_TERMINAL", True, True),
        ("support_withdrawal_episodes", "MAX_REGENERATIVE_SUPPORT_EPISODES", True, True),
        ("mirrors", "MAX_REGENERATIVE_MIRRORS", True, True),
        ("analysis_denominators", "MAX_REGENERATIVE_ANALYSIS_DENOMINATORS", True, True),
        ("preflight_status_records", "MAX_REGENERATIVE_ADAPTER_STATUS_RECORDS", True, False),
        ("preflight_status_work", "MAX_REGENERATIVE_ADAPTER_STATUS_WORK", True, False),
        ("serialized_lower_bound_bytes", "MAX_REGENERATIVE_ADAPTER_SERIALIZED_BYTES", True, False),
    ),
)
_COMBINATION_SCHEMA_CONFIG = _build_schema_config(
    raw_label="combination-interaction",
    aggregate_label="combination-interaction",
    limit_specs=(
        ("source_bytes", "MAX_COMBINATION_SOURCE_BYTES", True, True),
        ("raw_registry_items", "MAX_COMBINATION_RAW_REGISTRY_ITEMS", False, False),
        ("raw_structure_work", "MAX_COMBINATION_RAW_STRUCTURE_WORK", False, False),
        ("json_nodes", "MAX_COMBINATION_JSON_NODES", True, True),
        ("json_nesting", "MAX_COMBINATION_JSON_NESTING", True, False),
        ("json_string_bytes", "MAX_COMBINATION_JSON_STRING_BYTES", True, True),
        ("candidate_scopes", "MAX_COMBINATION_CANDIDATE_SCOPES", True, True),
        ("selector_occurrences", "MAX_COMBINATION_SELECTOR_OCCURRENCES", False, False),
        ("selector_gap_work", "MAX_COMBINATION_SELECTOR_GAP_WORK", False, False),
        ("occurrences", "MAX_COMBINATION_OCCURRENCES", True, True),
        ("comparisons", "MAX_COMBINATION_COMPARISONS", True, True),
        ("unit_components", "MAX_COMBINATION_UNIT_COMPONENTS", True, True),
        ("arms_strata", "MAX_COMBINATION_ARMS_STRATA", True, True),
        ("requirements_schedules", "MAX_COMBINATION_REQUIREMENTS_SCHEDULES", True, True),
        ("assay_qc", "MAX_COMBINATION_ASSAY_QC", True, True),
        ("observations_adverse", "MAX_COMBINATION_OBSERVATIONS_ADVERSE", True, True),
        ("mirrors", "MAX_COMBINATION_MIRRORS", True, True),
        ("preflight_status_records", "MAX_COMBINATION_ADAPTER_STATUS_RECORDS", True, False),
        ("preflight_status_work", "MAX_COMBINATION_ADAPTER_STATUS_WORK", True, False),
        ("serialized_lower_bound_bytes", "MAX_COMBINATION_ADAPTER_SERIALIZED_BYTES", True, False),
    ),
    raw_registry_keys=(
        "strata", "arms", "assignment_components", "units", "requirements", "assays",
        "qc_records", "observations", "adverse_records",
    ),
    raw_occurrence_keys=("observations", "adverse_records"),
    raw_validate_arm_ids=False,
)
_GENOMIC_SCHEMA_CONFIG = _build_schema_config(
    raw_label="genomic-instability",
    aggregate_label="genomic-instability/oncogenic",
    limit_specs=(
        ("source_bytes", "MAX_GENOMIC_SOURCE_BYTES", True, True),
        ("json_nodes", "MAX_GENOMIC_JSON_NODES", True, True),
        ("json_nesting", "MAX_GENOMIC_JSON_NESTING", True, False),
        ("json_string_bytes", "MAX_GENOMIC_JSON_STRING_BYTES", True, True),
        ("raw_registry_items", "MAX_GENOMIC_RAW_REGISTRY_ITEMS", True, True),
        ("raw_structure_work", "MAX_GENOMIC_RAW_STRUCTURE_WORK", True, True),
        ("candidate_scopes", "MAX_GENOMIC_CANDIDATE_SCOPES", True, True),
        ("selector_occurrences", "MAX_GENOMIC_SELECTOR_OCCURRENCES", False, False),
        ("selector_gap_work", "MAX_GENOMIC_SELECTOR_GAP_WORK", False, False),
        ("occurrences", "MAX_GENOMIC_OCCURRENCES", True, True),
        ("comparisons", "MAX_GENOMIC_COMPARISONS", True, True),
        ("clone_work", "MAX_GENOMIC_CLONE_WORK", True, True),
        ("lesion_work", "MAX_GENOMIC_LESION_WORK", True, True),
        ("units_assignments", "MAX_GENOMIC_UNITS_ASSIGNMENTS", True, True),
        ("arms_strata", "MAX_GENOMIC_ARMS_STRATA", True, True),
        ("requirements_schedules", "MAX_GENOMIC_REQUIREMENTS_SCHEDULES", True, True),
        ("assay_qc", "MAX_GENOMIC_ASSAY_QC", True, True),
        ("observations", "MAX_GENOMIC_OBSERVATIONS", True, True),
        ("mirrors", "MAX_GENOMIC_MIRRORS", True, True),
        ("preflight_status_records", "MAX_GENOMIC_ADAPTER_STATUS_RECORDS", True, False),
        ("preflight_status_work", "MAX_GENOMIC_ADAPTER_STATUS_WORK", True, False),
        ("serialized_lower_bound_bytes", "MAX_GENOMIC_ADAPTER_SERIALIZED_BYTES", True, False),
        ("projected_output_bytes", "MAX_GENOMIC_OUTPUT_BYTES", False, False),
    ),
    raw_registry_keys=(
        "strata", "arms", "assignment_components", "units", "requirements", "assays",
        "qc_records", "observations", "inventory_records",
    ),
    raw_occurrence_keys=("observations", "inventory_records"),
    raw_validate_arm_ids=True,
)
_DELIVERY_SCHEMA_CONFIG = _build_schema_config(
    raw_label="delivery-coverage",
    aggregate_label="delivery-coverage",
    limit_specs=(
        ("source_bytes", "MAX_DELIVERY_SOURCE_BYTES", True, True),
        ("json_nodes", "MAX_DELIVERY_JSON_NODES", True, True),
        ("json_nesting", "MAX_DELIVERY_JSON_NESTING", True, False),
        ("json_string_bytes", "MAX_DELIVERY_JSON_STRING_BYTES", True, True),
        ("raw_registry_items", "MAX_DELIVERY_RAW_REGISTRY_ITEMS", True, True),
        ("raw_structure_work", "MAX_DELIVERY_RAW_STRUCTURE_WORK", True, True),
        ("candidate_scopes", "MAX_DELIVERY_CANDIDATE_SCOPES", True, True),
        ("selector_occurrences", "MAX_DELIVERY_SELECTOR_OCCURRENCES", False, False),
        ("selector_gap_work", "MAX_DELIVERY_SELECTOR_GAP_WORK", False, False),
        ("occurrences", "MAX_DELIVERY_OCCURRENCES", True, True),
        ("comparisons", "MAX_DELIVERY_COMPARISONS", True, True),
        ("units_assignments", "MAX_DELIVERY_UNITS_ASSIGNMENTS", True, True),
        ("arms_strata", "MAX_DELIVERY_ARMS_STRATA", True, True),
        ("requirements_schedules", "MAX_DELIVERY_REQUIREMENTS_SCHEDULES", True, True),
        ("assay_qc", "MAX_DELIVERY_ASSAY_QC", True, True),
        ("observations", "MAX_DELIVERY_OBSERVATIONS", True, True),
        ("preflight_status_records", "MAX_DELIVERY_ADAPTER_STATUS_RECORDS", True, False),
        ("preflight_status_work", "MAX_DELIVERY_ADAPTER_STATUS_WORK", True, False),
        ("serialized_lower_bound_bytes", "MAX_DELIVERY_ADAPTER_SERIALIZED_BYTES", True, False),
        ("projected_output_bytes", "MAX_DELIVERY_OUTPUT_BYTES", False, False),
    ),
    raw_registry_keys=(
        "strata", "arms", "assignment_components", "units", "requirements", "assays",
        "qc_records", "observations", "inventory_records",
    ),
    raw_occurrence_keys=("observations", "inventory_records"),
    raw_validate_arm_ids=True,
)


def _limit_value(name: str) -> int:
    return globals()[name]


def _schema_limit_name(config: Mapping[str, Any], key: str) -> str:
    return config["resource_limits"][key]


def _schema_limit_value(config: Mapping[str, Any], key: str) -> int:
    return _limit_value(_schema_limit_name(config, key))


def _exact_schema_parser_config(
    raw_label: str, decimal_parser, integer_parser,
) -> dict[str, Any]:
    return {
        "raw_label": raw_label,
        "json_nodes": "MAX_PROVISIONAL_JSON_NODES",
        "json_nesting": "MAX_JSON_NESTING",
        "json_string_bytes": "MAX_PROVISIONAL_JSON_STRING_BYTES",
        "decimal_parser": decimal_parser,
        "integer_parser": integer_parser,
    }


def _schema_parser_config(base: Mapping[str, Any], decimal_parser, integer_parser) -> dict[str, Any]:
    config = dict(base)
    config["decimal_parser"] = decimal_parser
    config["integer_parser"] = integer_parser
    return config


_REPORT_SCHEMA_REGISTRY = {
    ORGANISMAL_EXPOSURE_EMPIRICAL_SCHEMA: _exact_schema_parser_config(
        "organismal-exposure", _finite_exposure_decimal, _finite_exposure_int,
    ),
    IMMUNE_PATHOLOGY_EMPIRICAL_SCHEMA: _exact_schema_parser_config(
        "immune-pathology", _finite_immune_decimal, _finite_immune_int,
    ),
    REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_SCHEMA: _exact_schema_parser_config(
        "reproductive/developmental", _finite_reproductive_decimal, _finite_reproductive_int,
    ),
    PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_SCHEMA: _exact_schema_parser_config(
        "plant regeneration/generational", _finite_plant_decimal, _finite_plant_int,
    ),
    LONGEVITY_AGING_EMPIRICAL_SCHEMA: _schema_parser_config(
        {
            **_LONGEVITY_SCHEMA_CONFIG,
            "json_nodes": "MAX_PROVISIONAL_JSON_NODES",
            "json_nesting": "MAX_JSON_NESTING",
            "json_string_bytes": "MAX_PROVISIONAL_JSON_STRING_BYTES",
        },
        _finite_longevity_decimal,
        _finite_longevity_int,
    ),
    REGENERATIVE_REPAIR_EMPIRICAL_SCHEMA: _schema_parser_config(
        _REGENERATIVE_SCHEMA_CONFIG, _finite_regenerative_decimal, _finite_regenerative_int,
    ),
    COMBINATION_INTERACTION_EMPIRICAL_SCHEMA: _schema_parser_config(
        _COMBINATION_SCHEMA_CONFIG, _finite_combination_decimal, _finite_combination_int,
    ),
    GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA: _schema_parser_config(
        _GENOMIC_SCHEMA_CONFIG, _finite_genomic_decimal, _finite_genomic_int,
    ),
    DELIVERY_CELL_COVERAGE_EMPIRICAL_SCHEMA: _schema_parser_config(
        _DELIVERY_SCHEMA_CONFIG, _finite_delivery_decimal, _finite_delivery_int,
    ),
}


def _loads_strict_json(
    raw: bytes,
    name: str,
    *,
    parse_float,
    parse_int=None,
) -> Any:
    try:
        return json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=_unique_object,
            parse_constant=_reject_constant,
            parse_float=parse_float,
            parse_int=parse_int,
        )
    except UnicodeDecodeError as error:
        raise ValueError(f"{name} must be UTF-8 JSON") from error
    except json.JSONDecodeError as error:
        raise ValueError(f"{name} must be valid strict JSON: {error.msg}") from error
    except RecursionError as error:
        raise ValueError(f"{name} JSON nesting is too deep") from error


def _check_json_nesting(document: Any, name: str) -> None:
    pending = [(document, 1)]
    while pending:
        value, depth = pending.pop()
        if depth > MAX_JSON_NESTING:
            raise ValueError(f"{name} JSON nesting exceeds {MAX_JSON_NESTING}")
        if isinstance(value, dict):
            pending.extend((child, depth + 1) for child in value.values())
        elif isinstance(value, list):
            pending.extend((child, depth + 1) for child in value)


def _parse_json(raw: bytes, name: str) -> Any:
    document = _loads_strict_json(raw, name, parse_float=_finite_float)
    _check_json_nesting(document, name)
    return document


def _report_raw_json_stats(raw: bytes, name: str = "report") -> tuple[int, int, int, str | None]:
    """Lexically identify schema and account strict JSON before exact or generic parsing."""
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ValueError(f"{name} must be UTF-8 JSON") from error
    scanstring = json.decoder.scanstring
    number_pattern = re.compile(r"-?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?")
    index = 0
    nodes = 0
    maximum_depth = 0
    string_bytes = 0
    schema_id: str | None = None
    state_key_or_end = "key_or_end"
    state_key_required = "key_required"
    state_colon = "colon"
    state_value = "value"
    state_comma_or_end = "comma_or_end"
    state_first_or_end = "first_or_end"

    def current_config() -> Mapping[str, Any] | None:
        if isinstance(schema_id, str):
            return _REPORT_SCHEMA_REGISTRY.get(schema_id)
        return None

    def enforce_limits() -> None:
        config = current_config()
        if config is not None:
            label = config["raw_label"]
            nodes_limit = _limit_value(config["json_nodes"])
            if nodes > nodes_limit:
                raise ValueError(f"{label} raw JSON nodes exceed {nodes_limit}")
            nesting_limit = _limit_value(config["json_nesting"])
            if maximum_depth > nesting_limit:
                raise ValueError(f"{label} raw JSON nesting exceeds {nesting_limit}")
            string_limit = _limit_value(config["json_string_bytes"])
            if string_bytes > string_limit:
                raise ValueError(f"{label} raw JSON string bytes exceed {string_limit}")
        if nodes > MAX_PROVISIONAL_JSON_NODES:
            raise ValueError(f"{name} raw JSON nodes exceed {MAX_PROVISIONAL_JSON_NODES}")
        if maximum_depth > MAX_JSON_NESTING:
            raise ValueError(f"{name} raw JSON nesting exceeds {MAX_JSON_NESTING}")
        if string_bytes > MAX_PROVISIONAL_JSON_STRING_BYTES:
            raise ValueError(f"{name} raw JSON string bytes exceed {MAX_PROVISIONAL_JSON_STRING_BYTES}")

    def whitespace() -> None:
        nonlocal index
        while index < len(text) and text[index] in " \t\r\n":
            index += 1

    def read_string() -> str:
        nonlocal index, string_bytes
        whitespace()
        value, index = scanstring(text, index + 1)
        string_bytes += len(value.encode("utf-8"))
        enforce_limits()
        return value

    stack: list[dict[str, Any]] = []
    expect_value = True
    try:
        while True:
            if expect_value:
                whitespace()
                depth = stack[-1]["depth"] + 1 if stack else 1
                nodes += 1
                maximum_depth = max(maximum_depth, depth)
                enforce_limits()
                if index >= len(text):
                    raise ValueError(f"{name} must be valid strict JSON")
                token = text[index]
                parent = stack[-1] if stack else None
                root_schema_value = (
                    parent is not None
                    and parent["kind"] == "object"
                    and parent["depth"] == 1
                    and parent["key"] == "schema_id"
                )
                if token == '"':
                    parsed_string = read_string()
                    if root_schema_value:
                        schema_id = parsed_string
                        if schema_id not in SUPPORTED_SCHEMAS:
                            raise ValueError(
                                f"{name} has unsupported report schema_id: {_bounded_repr(schema_id)}"
                            )
                        enforce_limits()
                    if stack:
                        stack[-1]["state"] = state_comma_or_end
                        expect_value = False
                        continue
                    break
                if token == "{":
                    if root_schema_value:
                        raise ValueError(
                            f"{name} has unsupported report schema_id: {_bounded_repr(token)}"
                        )
                    index += 1
                    stack.append({"kind": "object", "depth": depth, "state": state_key_or_end, "key": None})
                    expect_value = False
                    continue
                if token == "[":
                    if root_schema_value:
                        raise ValueError(
                            f"{name} has unsupported report schema_id: {_bounded_repr(token)}"
                        )
                    index += 1
                    stack.append({"kind": "array", "depth": depth, "state": state_first_or_end, "key": None})
                    expect_value = False
                    continue
                match = number_pattern.match(text, index)
                if match is not None:
                    if root_schema_value:
                        raise ValueError(
                            f"{name} has unsupported report schema_id: {_bounded_repr(match.group(0))}"
                        )
                    index = match.end()
                else:
                    matched_literal = False
                    for literal in ("true", "false", "null"):
                        if text.startswith(literal, index):
                            if root_schema_value:
                                raise ValueError(
                                    f"{name} has unsupported report schema_id: {_bounded_repr(literal)}"
                                )
                            index += len(literal)
                            matched_literal = True
                            break
                    if not matched_literal:
                        raise ValueError(f"{name} contains an unsupported JSON token")
                if stack:
                    stack[-1]["state"] = state_comma_or_end
                    expect_value = False
                    continue
                break
            if not stack:
                break
            frame = stack[-1]
            if frame["kind"] == "object":
                if frame["state"] in (state_key_or_end, state_key_required):
                    whitespace()
                    if (
                        frame["state"] == state_key_or_end
                        and index < len(text)
                        and text[index] == "}"
                    ):
                        index += 1
                        stack.pop()
                        if stack:
                            stack[-1]["state"] = state_comma_or_end
                            continue
                        break
                    if index >= len(text) or text[index] != '"':
                        raise ValueError(f"{name} object keys must be strings")
                    frame["key"] = read_string()
                    frame["state"] = state_colon
                    continue
                if frame["state"] == state_colon:
                    whitespace()
                    if index >= len(text) or text[index] != ":":
                        raise ValueError(f"{name} object entry requires a colon")
                    index += 1
                    frame["state"] = state_value
                    expect_value = True
                    continue
                if frame["state"] == state_comma_or_end:
                    whitespace()
                    if index < len(text) and text[index] == ",":
                        index += 1
                        frame["state"] = state_key_required
                        continue
                    if index < len(text) and text[index] == "}":
                        index += 1
                        stack.pop()
                        if stack:
                            stack[-1]["state"] = state_comma_or_end
                            continue
                        break
                    raise ValueError(f"{name} object must end with a brace")
            else:
                if frame["state"] == state_first_or_end:
                    whitespace()
                    if index < len(text) and text[index] == "]":
                        index += 1
                        stack.pop()
                        if stack:
                            stack[-1]["state"] = state_comma_or_end
                            continue
                        break
                    frame["state"] = state_value
                    expect_value = True
                    continue
                if frame["state"] == state_comma_or_end:
                    whitespace()
                    if index < len(text) and text[index] == ",":
                        index += 1
                        frame["state"] = state_value
                        expect_value = True
                        continue
                    if index < len(text) and text[index] == "]":
                        index += 1
                        stack.pop()
                        if stack:
                            stack[-1]["state"] = state_comma_or_end
                            continue
                        break
                    raise ValueError(f"{name} array must end with a bracket")
        whitespace()
        if index != len(text):
            raise ValueError(f"{name} has trailing non-whitespace JSON content")
    except (json.JSONDecodeError, UnicodeEncodeError) as error:
        raise ValueError(f"{name} must be valid strict Unicode JSON: {error}") from error
    enforce_limits()
    return nodes, maximum_depth, string_bytes, schema_id


def _parse_report_json(raw: bytes, name: str) -> Any:
    """Lexically identify schema and parse exact schemas directly without a generic tree."""
    _nodes, _depth, _string_bytes, schema_id = _report_raw_json_stats(raw, name)
    if schema_id is None:
        return _parse_json(raw, name)
    if schema_id not in SUPPORTED_SCHEMAS:
        raise ValueError(f"{name} has unsupported report schema_id: {_bounded_repr(schema_id)}")
    config = _REPORT_SCHEMA_REGISTRY.get(schema_id)
    if config is None:
        return _parse_json(raw, name)
    document = _loads_strict_json(
        raw,
        name,
        parse_float=config["decimal_parser"],
        parse_int=config["integer_parser"],
    )
    _check_json_nesting(document, name)
    return document


def _read_regular_bounded(path: Path, limit: int, name: str) -> bytes:
    try:
        resolved = path.resolve(strict=True)
        if not stat.S_ISREG(resolved.stat().st_mode):
            raise ValueError(f"{name} must be a regular file")
        with resolved.open("rb") as handle:
            if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):
                raise ValueError(f"{name} must be a regular file")
            chunks: list[bytes] = []
            total = 0
            while total <= limit:
                chunk = handle.read(min(READ_CHUNK_BYTES, limit + 1 - total))
                if not chunk:
                    break
                chunks.append(chunk)
                total += len(chunk)
    except (OSError, RuntimeError) as error:
        raise ValueError(f"cannot read {name}: {error}") from error
    raw = b"".join(chunks)
    if len(raw) > limit:
        raise ValueError(f"{name} exceeds {limit} bytes")
    return raw


def _pointer_token(value: str) -> str:
    return value.replace("~", "~0").replace("/", "~1")


def _source_ref(source: Mapping[str, Any], pointer: str) -> dict[str, str]:
    return {
        "source_id": source["source_id"],
        "sha256": source["sha256"],
        "json_pointer": pointer,
    }


def _domain_ref(source: Mapping[str, Any], domain: Mapping[str, Any]) -> dict[str, str]:
    return _source_ref(source, domain["json_pointer"])


def _native_declaration(source: Mapping[str, Any], domain: Mapping[str, Any]) -> dict[str, Any]:
    gate = domain["native_gate"]
    return {
        "source_ref": _domain_ref(source, domain),
        "native_status": domain["evidence_status"],
        "native_statuses": copy.deepcopy(domain["native_statuses"]),
        "native_gate_name": None if gate is None else gate["name"],
        "native_gate_pointer": None if gate is None else gate["json_pointer"],
        "native_gate_passed": None if gate is None else gate["gate_passed"],
    }


def _validate_claim_gate_map(value: Any, name: str, *, expected_status: str) -> dict[str, Any]:
    gates = _mapping(value, name)
    validated: dict[str, Any] = {}
    for gate_name in sorted(gates):
        gate = _mapping(gates[gate_name], f"{name}.{gate_name}")
        _keys(gate, required={"status", "claim_supported", "blocking_reasons"}, name=f"{name}.{gate_name}")
        if gate["status"] != expected_status:
            raise ValueError(f"{name}.{gate_name}.status must be {expected_status}")
        if _boolean(gate["claim_supported"], f"{name}.{gate_name}.claim_supported") is not False:
            raise ValueError(f"{name}.{gate_name}.claim_supported must remain false")
        reasons = _string_array(gate["blocking_reasons"], f"{name}.{gate_name}.blocking_reasons")
        if not reasons:
            raise ValueError(f"{name}.{gate_name}.blocking_reasons must be nonempty")
        validated[gate_name] = {
            "status": gate["status"],
            "claim_supported": False,
            "blocking_reasons": reasons,
        }
    return validated


def _validate_false_readiness(value: Any, name: str, expected_keys: set[str]) -> dict[str, bool]:
    readiness = _mapping(value, name)
    _keys(readiness, required=expected_keys, name=name)
    return {key: _boolean(readiness[key], f"{name}.{key}") for key in sorted(readiness)}


def _model_domain(domain: str, pointer: str, identifiers: dict[str, list[str]], id_statuses: list[dict[str, str]]) -> dict[str, Any]:
    return {
        "domain": domain,
        "json_pointer": pointer,
        "evidence_status": "present_model_only",
        "native_statuses": ["present_model_only"],
        "identifier_inventory": identifiers,
        "native_identifier_statuses": id_statuses,
        "native_gate": None,
        "native_evidence_snapshot": {"in_silico_only": True, "evidence_status": "present_model_only"},
        "native_gate_snapshot": None,
    }


def _base_source(source_id: str, schema_id: str, kind_field: str, kind: str, pin: Mapping[str, Any], scope_id: str) -> dict[str, Any]:
    return {
        "source_id": source_id,
        "schema_id": schema_id,
        kind_field: kind,
        "bytes": pin["bytes"],
        "sha256": pin["sha256"],
        "scope_id": scope_id,
        "scope_provenance": "declared_unverified",
        "scope_authenticated": False,
    }


def _adapt_clonal(source_id: str, document: Mapping[str, Any], pin: Mapping[str, Any], scope_id: str) -> dict[str, Any]:
    kind = "deterministic_fixed_population_clonal_dynamics_scenario_arithmetic"
    if document.get("model_kind") != kind or document.get("in_silico_only") is not True:
        raise ValueError(f"source {source_id} has inconsistent clonal model identity")
    scenarios = _sequence(document.get("scenarios"), f"source {source_id}.scenarios")
    if not scenarios:
        raise ValueError(f"source {source_id}.scenarios must be nonempty")
    scenario_ids: list[str] = []
    clone_ids: set[str] = set()
    locus_ids: set[str] = set()
    id_statuses: list[dict[str, str]] = []
    for scenario_index, raw_scenario in enumerate(scenarios):
        scenario = _mapping(raw_scenario, f"source {source_id}.scenarios[{scenario_index}]")
        scenario_ids.append(_text(scenario.get("id"), f"source {source_id} scenario id"))
        clones = _sequence(scenario.get("clones"), f"source {source_id}.scenarios[{scenario_index}].clones")
        if not clones:
            raise ValueError(f"source {source_id}.scenarios[{scenario_index}].clones must be nonempty")
        for clone_index, raw_clone in enumerate(clones):
            clone = _mapping(raw_clone, f"source {source_id} clone[{clone_index}]")
            _text(clone.get("id"), f"source {source_id} clone id")
            clone_ids.add(clone["id"])
            locus = _text(clone.get("locus"), f"source {source_id} clone locus")
            locus_ids.add(locus)
            id_statuses.append({
                "id_kind": "locus_id",
                "id": locus,
                "status": "present_model_only",
                "json_pointer": f"/scenarios/{scenario_index}/clones/{clone_index}/locus",
            })
    if len(set(scenario_ids)) != len(scenario_ids):
        raise ValueError(f"source {source_id} has duplicate scenario IDs")
    result = _base_source(source_id, CLONAL_SCHEMA, "model_kind", kind, pin, scope_id)
    result.update({
        "native_identifier_inventory": {
            "scenario_ids": sorted(scenario_ids),
            "clone_ids": sorted(clone_ids),
            "region_ids": [],
            "locus_ids": sorted(locus_ids),
            "axis_ids": [],
            "series_ids": [],
        },
        "native_comparison_direction": "scenario_minus_first_baseline",
        "native_comparison_basis": _text(document.get("comparison_basis"), f"source {source_id}.comparison_basis", maximum=4000),
        "native_state_semantics": _text(document.get("state_representation"), f"source {source_id}.state_representation", maximum=4000),
        "native_domains": [_model_domain(
            CLONAL_DOMAIN,
            "/scenarios",
            {"region_ids": [], "locus_ids": sorted(locus_ids), "axis_ids": []},
            id_statuses,
        )],
        "native_claim_gates": {},
        "native_readiness": {},
        "native_limitations": _string_array(document.get("limitations"), f"source {source_id}.limitations"),
    })
    return result


def _adapt_spatial(source_id: str, document: Mapping[str, Any], pin: Mapping[str, Any], scope_id: str) -> dict[str, Any]:
    kind = "normalized_global_mass_replicator_then_synchronous_directed_movement"
    if document.get("model_kind") != kind or document.get("in_silico_only") is not True:
        raise ValueError(f"source {source_id} has inconsistent spatial-clonal model identity")
    expected_claims = {
        "spatial_delivery_editing",
        "clone_movement",
        "tissue_function",
        "oncogenic_outcomes",
        "clinical_readiness",
    }
    raw_claims = _mapping(document.get("claim_assessment"), f"source {source_id}.claim_assessment")
    if set(raw_claims) != expected_claims:
        raise ValueError(f"source {source_id} claim_assessment has an unsupported inventory")
    claims = _validate_claim_gate_map(raw_claims, f"source {source_id}.claim_assessment", expected_status="not_assessed")
    scenarios = _sequence(document.get("scenarios"), f"source {source_id}.scenarios")
    if not scenarios:
        raise ValueError(f"source {source_id}.scenarios must be nonempty")
    scenario_ids: list[str] = []
    clone_ids: set[str] = set()
    region_ids: set[str] = set()
    locus_ids: set[str] = set()
    id_statuses: list[dict[str, str]] = []
    for scenario_index, raw_scenario in enumerate(scenarios):
        scenario = _mapping(raw_scenario, f"source {source_id}.scenarios[{scenario_index}]")
        scenario_ids.append(_text(scenario.get("id"), f"source {source_id} scenario id"))
        regions = _sequence(scenario.get("regions"), f"source {source_id}.scenarios[{scenario_index}].regions")
        if not regions:
            raise ValueError(f"source {source_id}.scenarios[{scenario_index}].regions must be nonempty")
        for region_index, raw_region in enumerate(regions):
            region = _mapping(raw_region, f"source {source_id} region[{region_index}]")
            region_id = _text(region.get("id"), f"source {source_id} region id")
            region_ids.add(region_id)
            id_statuses.append({
                "id_kind": "region_id",
                "id": region_id,
                "status": "present_model_only",
                "json_pointer": f"/scenarios/{scenario_index}/regions/{region_index}/id",
            })
            clones = _sequence(region.get("clones"), f"source {source_id} region clones")
            if not clones:
                raise ValueError(f"source {source_id} region clones must be nonempty")
            for clone_index, raw_clone in enumerate(clones):
                clone = _mapping(raw_clone, f"source {source_id} spatial clone[{clone_index}]")
                clone_ids.add(_text(clone.get("id"), f"source {source_id} clone id"))
                locus = _text(clone.get("locus"), f"source {source_id} clone locus")
                locus_ids.add(locus)
                id_statuses.append({
                    "id_kind": "locus_id",
                    "id": locus,
                    "status": "present_model_only",
                    "json_pointer": f"/scenarios/{scenario_index}/regions/{region_index}/clones/{clone_index}/locus",
                })
    if len(set(scenario_ids)) != len(scenario_ids):
        raise ValueError(f"source {source_id} has duplicate scenario IDs")
    result = _base_source(source_id, SPATIAL_SCHEMA, "model_kind", kind, pin, scope_id)
    result.update({
        "native_identifier_inventory": {
            "scenario_ids": sorted(scenario_ids),
            "clone_ids": sorted(clone_ids),
            "region_ids": sorted(region_ids),
            "locus_ids": sorted(locus_ids),
            "axis_ids": [],
            "series_ids": [],
        },
        "native_comparison_direction": "scenario_minus_first_baseline",
        "native_comparison_basis": _text(document.get("comparison_basis"), f"source {source_id}.comparison_basis", maximum=4000),
        "native_state_semantics": _text(document.get("state_representation"), f"source {source_id}.state_representation", maximum=4000),
        "native_surveillance_semantics": _text(document.get("surveillance_semantics"), f"source {source_id}.surveillance_semantics", maximum=4000),
        "native_domains": [_model_domain(
            SPATIAL_DOMAIN,
            "/scenarios",
            {"region_ids": sorted(region_ids), "locus_ids": sorted(locus_ids), "axis_ids": []},
            id_statuses,
        )],
        "native_claim_gates": claims,
        "native_readiness": {},
        "native_limitations": _string_array(document.get("limitations"), f"source {source_id}.limitations"),
    })
    return result


def _adapt_epigenetic(source_id: str, document: Mapping[str, Any], pin: Mapping[str, Any], scope_id: str) -> dict[str, Any]:
    kind = "deterministic_independent_normalized_epigenetic_state_scenario_arithmetic"
    if document.get("model_kind") != kind or document.get("in_silico_only") is not True:
        raise ValueError(f"source {source_id} has inconsistent epigenetic model identity")
    scenarios = _sequence(document.get("scenarios"), f"source {source_id}.scenarios")
    if not scenarios:
        raise ValueError(f"source {source_id}.scenarios must be nonempty")
    scenario_ids: list[str] = []
    axis_ids: set[str] = set()
    id_statuses: list[dict[str, str]] = []
    for scenario_index, raw_scenario in enumerate(scenarios):
        scenario = _mapping(raw_scenario, f"source {source_id}.scenarios[{scenario_index}]")
        scenario_ids.append(_text(scenario.get("id"), f"source {source_id} scenario id"))
        states = _sequence(scenario.get("states"), f"source {source_id}.scenarios[{scenario_index}].states")
        if not states:
            raise ValueError(f"source {source_id}.scenarios[{scenario_index}].states must be nonempty")
        for state_index, raw_state in enumerate(states):
            state = _mapping(raw_state, f"source {source_id} state[{state_index}]")
            axis_id = _text(state.get("id"), f"source {source_id} state id")
            axis_ids.add(axis_id)
            id_statuses.append({
                "id_kind": "axis_id",
                "id": axis_id,
                "status": "present_model_only",
                "json_pointer": f"/scenarios/{scenario_index}/states/{state_index}/id",
            })
    if len(set(scenario_ids)) != len(scenario_ids):
        raise ValueError(f"source {source_id} has duplicate scenario IDs")
    result = _base_source(source_id, EPIGENETIC_SCHEMA, "model_kind", kind, pin, scope_id)
    result.update({
        "native_identifier_inventory": {
            "scenario_ids": sorted(scenario_ids),
            "clone_ids": [],
            "region_ids": [],
            "locus_ids": [],
            "axis_ids": sorted(axis_ids),
            "series_ids": [],
        },
        "native_comparison_direction": "scenario_minus_first_baseline",
        "native_comparison_basis": _text(document.get("comparison_basis"), f"source {source_id}.comparison_basis", maximum=4000),
        "native_state_semantics": _text(document.get("post_withdrawal_basis"), f"source {source_id}.post_withdrawal_basis", maximum=4000),
        "native_surrogate_semantics": _text(document.get("surrogate_marker_interpretation"), f"source {source_id}.surrogate_marker_interpretation", maximum=4000),
        "native_domains": [_model_domain(
            EPIGENETIC_DOMAIN,
            "/scenarios",
            {"region_ids": [], "locus_ids": [], "axis_ids": sorted(axis_ids)},
            id_statuses,
        )],
        "native_claim_gates": {},
        "native_readiness": {},
        "native_limitations": _string_array(document.get("limitations"), f"source {source_id}.limitations"),
    })
    return result


def _entry_native_status(entry: Mapping[str, Any]) -> str:
    status = entry["status"]
    if status in ("not_assessed", "insufficient"):
        return status
    if entry["provenance"]["record_kind"] == "synthetic":
        return "synthetic_only"
    return status


def _measured_domain(ledger_key: str, domain: str, gate_name: str, ledger: Mapping[str, Any], gates: Mapping[str, Any], identifiers: dict[str, list[str]], id_statuses: list[dict[str, Any]]) -> dict[str, Any]:
    native_entry = ledger[ledger_key]
    gate = gates[gate_name]
    entries = native_entry if isinstance(native_entry, list) else [native_entry]
    native_statuses = sorted({
        f"{_entry_native_status(entry)}|record_kind={entry['provenance']['record_kind']}"
        for entry in entries
    })
    return {
        "domain": domain,
        "json_pointer": f"/evidence_ledger/{ledger_key}",
        "evidence_status": gate["evidence_status"],
        "native_statuses": native_statuses,
        "identifier_inventory": identifiers,
        "native_identifier_statuses": id_statuses,
        "native_gate": {
            "name": gate_name,
            "json_pointer": f"/evidence_gates/{gate_name}",
            "gate_passed": gate["gate_passed_for_research_parameterization" if gate_name in CALIBRATION_GATE_NAMES.values() else "gate_passed_for_research_evidence"],
        },
        "native_evidence_snapshot": copy.deepcopy(native_entry),
        "native_gate_snapshot": copy.deepcopy(gate),
    }


def _validate_calibration_fit_inventory(document: Mapping[str, Any], raw_axes: Sequence[Any], source_id: str) -> tuple[int, list[bool]]:
    """Validate native fit counts, donor support, and their report mirrors without fitting."""
    total_series = 0
    total_fitted = 0
    total_observations = 0
    all_donors: set[str] = set()
    fitted_donors: set[str] = set()
    all_series_ids: list[str] = []
    axis_adequacy: list[bool] = []
    for axis_index, raw_axis in enumerate(raw_axes):
        axis = _mapping(raw_axis, f"source {source_id}.axes[{axis_index}]")
        fits = _sequence(axis.get("series_fits"), f"source {source_id}.axes[{axis_index}].series_fits")
        axis_name = f"source {source_id}.axes[{axis_index}]"
        _count(axis.get("declared_series_count"), f"{axis_name}.declared_series_count", minimum=0, maximum=256)
        if axis["declared_series_count"] != len(fits):
            raise ValueError(f"{axis_name} declared_series_count disagrees with its fit inventory")
        donor_ids = sorted({
            _text(_mapping(fit, f"{axis_name} series fit").get("donor_id"), f"{axis_name} donor id")
            for fit in fits
        })
        fitted_ids: list[str] = []
        fitted_donor_ids: list[str] = []
        inadequate_series: list[str] = []
        fits_by_donor: dict[str, list[Mapping[str, Any]]] = {}
        for fit_index, raw_fit in enumerate(fits):
            fit = _mapping(raw_fit, f"{axis_name}.series_fits[{fit_index}]")
            series_id = _text(fit.get("series_id"), f"{axis_name} series id")
            donor_id = _text(fit.get("donor_id"), f"{axis_name} donor id")
            parameter_fit = fit.get("parameter_fit")
            if parameter_fit is not None:
                _mapping(parameter_fit, f"{axis_name}.series_fits[{fit_index}].parameter_fit")
                fitted_ids.append(series_id)
                fitted_donor_ids.append(donor_id)
                fits_by_donor.setdefault(donor_id, []).append(fit)
                if fit.get("fit_status") != "exploratory_fit":
                    raise ValueError(f"{axis_name} fitted series must retain exploratory_fit status")
            elif fit.get("fit_status") not in ("insufficient_data", "not_identifiable"):
                raise ValueError(f"{axis_name} null parameter fit has inconsistent fit_status")
            adequate = _boolean(
                fit.get("adequate_for_research_parameterization"),
                f"{axis_name}.series_fits[{fit_index}].adequate_for_research_parameterization",
            )
            if adequate and parameter_fit is None:
                raise ValueError(f"{axis_name} null parameter fit cannot be adequate")
            if not adequate:
                inadequate_series.append(series_id)
            total_observations += _count(fit.get("observed_n"), f"{axis_name}.series_fits[{fit_index}].observed_n", minimum=0, maximum=512)
            all_series_ids.append(series_id)
            fits_by_donor.setdefault(donor_id, [])
        if len(set(all_series_ids)) != len(all_series_ids):
            raise ValueError(f"source {source_id} has duplicate series IDs")
        unique_fitted_donors = sorted(set(fitted_donor_ids))
        _count(axis.get("declared_independent_donor_count"), f"{axis_name}.declared_independent_donor_count", minimum=0, maximum=256)
        _count(axis.get("fitted_series_count"), f"{axis_name}.fitted_series_count", minimum=0, maximum=256)
        _count(axis.get("fitted_independent_donor_count"), f"{axis_name}.fitted_independent_donor_count", minimum=0, maximum=256)
        if (
            axis["declared_independent_donor_count"] != len(donor_ids)
            or axis["fitted_series_count"] != len(fitted_ids)
            or axis["fitted_independent_donor_count"] != len(unique_fitted_donors)
        ):
            raise ValueError(f"{axis_name} fit or donor counts disagree with its fit inventory")
        support_reasons: list[str] = []
        if len(unique_fitted_donors) < 2:
            support_reasons.append("Fewer than 2 independent donors produced a longitudinal fit.")
        if inadequate_series:
            support_reasons.append(
                "One or more series are sparse, non-identifiable, boundary-limited, or below descriptive fit-quality thresholds: "
                + ", ".join(inadequate_series)
            )
        if _string_array(axis.get("support_blocking_reasons"), f"{axis_name}.support_blocking_reasons") != support_reasons:
            raise ValueError(f"{axis_name}.support_blocking_reasons disagree with native fit support")
        adequate_axis = _boolean(axis.get("adequate_multi_donor_support_and_quality"), f"{axis_name}.adequate_multi_donor_support_and_quality")
        if adequate_axis is not (not support_reasons):
            raise ValueError(f"{axis_name} adequate support flag disagrees with its blocking reasons")
        axis_adequacy.append(adequate_axis)
        raw_donor_summaries = _sequence(axis.get("donor_summaries"), f"{axis_name}.donor_summaries")
        donor_summaries = [_mapping(item, f"{axis_name} donor summary") for item in raw_donor_summaries]
        summary_donor_ids = sorted(_text(item.get("donor_id"), f"{axis_name} donor summary donor id") for item in donor_summaries)
        if summary_donor_ids != unique_fitted_donors:
            raise ValueError(f"{axis_name} donor summaries disagree with fitted donors")
        for donor_id in unique_fitted_donors:
            summary = next(item for item in donor_summaries if item.get("donor_id") == donor_id)
            donor_fits = fits_by_donor[donor_id]
            expected_series = [fit["series_id"] for fit in donor_fits]
            if _string_array(summary.get("series_ids"), f"{axis_name} donor summary series_ids") != expected_series:
                raise ValueError(f"{axis_name} donor summary series inventory disagrees")
            _count(summary.get("fitted_series_count"), f"{axis_name} donor summary fitted_series_count", minimum=0, maximum=256)
            _count(summary.get("adequate_series_count"), f"{axis_name} donor summary adequate_series_count", minimum=0, maximum=256)
            if (
                summary["fitted_series_count"] != len(donor_fits)
                or summary["adequate_series_count"] != sum(fit["adequate_for_research_parameterization"] for fit in donor_fits)
            ):
                raise ValueError(f"{axis_name} donor summary fit counts disagree")
        total_series += len(fits)
        total_fitted += len(fitted_ids)
        all_donors.update(donor_ids)
        fitted_donors.update(unique_fitted_donors)
    summary = _mapping(document.get("input_summary"), f"source {source_id}.input_summary")
    count_mirrors = {
        "axis_count": len(raw_axes),
        "series_count": total_series,
        "observed_timepoint_count": total_observations,
        "declared_independent_donor_count": len(all_donors),
        "independent_donors_with_any_fit_count": len(fitted_donors),
        "fitted_series_count": total_fitted,
    }
    for field, expected in count_mirrors.items():
        actual = _count(summary.get(field), f"source {source_id}.input_summary.{field}", minimum=0, maximum=max(expected, 4096))
        if actual != expected:
            raise ValueError(f"source {source_id}.input_summary.{field} disagrees with native fit inventory")
    for field in ("timepoints_are_independent_donors", "pooled_population_rate_estimated"):
        if _boolean(summary.get(field), f"source {source_id}.input_summary.{field}") is not False:
            raise ValueError(f"source {source_id}.input_summary.{field} must remain false")
    return total_fitted, axis_adequacy


def _adapt_calibration(source_id: str, document: Mapping[str, Any], pin: Mapping[str, Any], scope_id: str) -> dict[str, Any]:
    kind = "offline_deterministic_donor_aware_research_parameterization"
    if document.get("analysis_kind") != kind or document.get("research_only") is not True:
        raise ValueError(f"source {source_id} has inconsistent epigenetic-calibration identity")
    if document.get("biological_validation_status") != "not_established_by_this_tool":
        raise ValueError(f"source {source_id} biological_validation_status is unsupported")
    dataset_provenance = _validate_calibration_provenance(document.get("dataset_provenance"), f"source {source_id}.dataset_provenance")
    raw_axes = _sequence(document.get("axes"), f"source {source_id}.axes")
    minimal_axes = []
    series_ids: set[str] = set()
    for axis_index, raw_axis in enumerate(raw_axes):
        axis = _mapping(raw_axis, f"source {source_id}.axes[{axis_index}]")
        minimal_axes.append({"axis_id": axis.get("axis_id"), "kind": axis.get("kind"), "provenance": axis.get("provenance")})
        fits = _sequence(axis.get("series_fits"), f"source {source_id}.axes[{axis_index}].series_fits")
        for fit in fits:
            series_ids.add(_text(_mapping(fit, f"source {source_id} series fit").get("series_id"), f"source {source_id} series id"))
    axes = _validate_calibration_axes(minimal_axes, dataset_provenance)
    total_fitted, axis_adequacy = _validate_calibration_fit_inventory(document, raw_axes, source_id)
    ledger = _validate_calibration_ledger(document.get("evidence_ledger"), axes)
    synthetic = dataset_provenance["record_kind"] == "synthetic" or any(axis["provenance"]["record_kind"] == "synthetic" for axis in axes)
    expected_gates = _expected_calibration_evidence_gates(ledger, synthetic)
    if not _json_exact_equal(document.get("evidence_gates"), expected_gates):
        raise ValueError(f"source {source_id} evidence_gates are inconsistent with its native evidence ledger")
    expected_claims = _expected_calibration_claim_gates()
    if not _json_exact_equal(document.get("biological_claim_gates"), expected_claims):
        raise ValueError(f"source {source_id} biological_claim_gates are inconsistent with the native schema")
    expected_status = "synthetic_only" if synthetic else "insufficient_data" if total_fitted == 0 else "exploratory_fit"
    parameterization_status = document.get("parameterization_status")
    if parameterization_status != expected_status:
        raise ValueError(f"source {source_id}.parameterization_status disagrees with native provenance and fit inventory")
    biological_reasons: list[str] = []
    if synthetic:
        biological_reasons.append("Dataset or axis provenance is synthetic; synthetic equations cannot establish measured biological calibration.")
    for axis, adequate in zip(axes, axis_adequacy, strict=True):
        if not adequate:
            biological_reasons.append(f"Axis {axis['axis_id']} lacks adequate multi-donor support and fit quality.")
    for gate_name, gate in expected_gates.items():
        if not gate["gate_passed_for_research_parameterization"]:
            biological_reasons.append(f"Evidence gate {gate_name} is blocked.")
    expected_biologically_calibrated = not biological_reasons
    if _string_array(
        document.get("biological_calibration_blocking_reasons"),
        f"source {source_id}.biological_calibration_blocking_reasons",
    ) != biological_reasons:
        raise ValueError(f"source {source_id} biological_calibration_blocking_reasons disagree with native gates")
    biologically_calibrated = _boolean(document.get("biologically_calibrated"), f"source {source_id}.biologically_calibrated")
    if biologically_calibrated is not expected_biologically_calibrated:
        raise ValueError(f"source {source_id}.biologically_calibrated disagrees with native support and evidence gates")
    expected_interpretation = (
        "Measured research parameterization gates passed; this is not biological validation, clinical efficacy, clinical safety, or readiness for human use."
        if expected_biologically_calibrated
        else "Not biologically calibrated; see every blocking reason. A fit alone is not biological validation."
    )
    if document.get("biological_calibration_interpretation") != expected_interpretation:
        raise ValueError(f"source {source_id} biological_calibration_interpretation disagrees with native gates")
    readiness_keys = {
        "biological_parameterization_gate_passed",
        "chromatin_fidelity_established",
        "functional_rejuvenation_established",
        "physiological_durability_established",
        "oncogenic_safety_established",
        "clinical_safety_established",
        "clinical_efficacy_established",
        "clinical_ready",
    }
    readiness = _validate_false_readiness(document.get("readiness"), f"source {source_id}.readiness", readiness_keys)
    if readiness["biological_parameterization_gate_passed"] is not biologically_calibrated:
        raise ValueError(f"source {source_id} biological calibration flags disagree")
    if any(readiness[key] for key in readiness_keys - {"biological_parameterization_gate_passed"}):
        raise ValueError(f"source {source_id} native biological or clinical readiness must remain false")
    domains = []
    axis_statuses: list[dict[str, Any]] = []
    for entry_index, entry in enumerate(ledger["chromatin_longitudinal"]):
        axis_statuses.append({
            "id_kind": "axis_id",
            "id": entry["axis_id"],
            "status": _entry_native_status(entry),
            "record_kind": entry["provenance"]["record_kind"],
            "json_pointer": f"/evidence_ledger/chromatin_longitudinal/{entry_index}/status",
        })
    for ledger_key, domain in CALIBRATION_DOMAINS.items():
        identifiers = {"region_ids": [], "locus_ids": [], "axis_ids": []}
        statuses = []
        if ledger_key == "chromatin_longitudinal":
            identifiers["axis_ids"] = sorted({axis["axis_id"] for axis in axes})
            statuses = axis_statuses
        domains.append(_measured_domain(
            ledger_key,
            domain,
            CALIBRATION_GATE_NAMES[ledger_key],
            ledger,
            expected_gates,
            identifiers,
            statuses,
        ))
    domains.sort(key=lambda item: item["domain"])
    model = _mapping(document.get("model"), f"source {source_id}.model")
    result = _base_source(source_id, CALIBRATION_SCHEMA, "analysis_kind", kind, pin, scope_id)
    result.update({
        "dataset_id": _text(document.get("dataset_id"), f"source {source_id}.dataset_id"),
        "dataset_provenance": copy.deepcopy(dataset_provenance),
        "parameterization_status": parameterization_status,
        "native_identifier_inventory": {
            "scenario_ids": [],
            "clone_ids": [],
            "region_ids": [],
            "locus_ids": [],
            "axis_ids": sorted({axis["axis_id"] for axis in axes}),
            "series_ids": sorted(series_ids),
        },
        "native_comparison_direction": "per_series_effective_fit_no_scenario_delta",
        "native_comparison_basis": _text(model.get("parameter_interpretation"), f"source {source_id} parameter interpretation", maximum=4000),
        "native_state_semantics": _text(document.get("biological_calibration_interpretation"), f"source {source_id}.biological_calibration_interpretation", maximum=4000),
        "native_domains": domains,
        "native_claim_gates": copy.deepcopy(expected_claims),
        "native_readiness": readiness,
        "native_limitations": _string_array(document.get("limitations"), f"source {source_id}.limitations"),
    })
    return result


def _adapt_pigmentation(source_id: str, document: Mapping[str, Any], pin: Mapping[str, Any], scope_id: str) -> dict[str, Any]:
    kind = "regional_normalized_skin_pigmentation_state_dynamics_with_static_edit_metadata"
    if document.get("model_kind") != kind or document.get("in_silico_only") is not True or document.get("research_only") is not True:
        raise ValueError(f"source {source_id} has inconsistent pigmentation model identity")
    inputs = _mapping(document.get("inputs"), f"source {source_id}.inputs")
    horizon, step, step_count = _validate_pigmentation_time(inputs.get("horizon_time_units"), inputs.get("step_time_units"))
    if not _json_exact_equal(inputs.get("step_count"), step_count):
        raise ValueError(f"source {source_id} step_count is inconsistent")
    del horizon, step
    provenance = _validate_pigmentation_provenance(inputs.get("provenance"), f"source {source_id}.inputs.provenance")
    raw_scenarios = _sequence(document.get("scenarios"), f"source {source_id}.scenarios")
    scenario_inputs = []
    for scenario_index, raw_scenario in enumerate(raw_scenarios):
        scenario = _mapping(raw_scenario, f"source {source_id}.scenarios[{scenario_index}]")
        regions = []
        raw_regions = _sequence(scenario.get("regions"), f"source {source_id}.scenarios[{scenario_index}].regions")
        for region_index, raw_region in enumerate(raw_regions):
            region = _mapping(raw_region, f"source {source_id}.scenarios[{scenario_index}].regions[{region_index}]")
            region_input = {key: value for key, value in region.items() if key != "static_genotype_to_signaling_coupling"}
            region_input["static_edit_coverage"] = [
                {
                    key: value
                    for key, value in locus.items()
                    if key not in ("bulk_allele_fraction_semantics", "cell_fraction_semantics")
                }
                for locus in region_input["static_edit_coverage"]
            ]
            regions.append(region_input)
        scenario_inputs.append({"id": scenario.get("id"), "description": scenario.get("description"), "regions": regions})
    scenarios = _validate_pigmentation_scenarios(
        scenario_inputs,
        horizon=inputs["horizon_time_units"],
        step=inputs["step_time_units"],
        step_count=step_count,
    )
    raw_ledger = _mapping(document.get("evidence_ledger"), f"source {source_id}.evidence_ledger")
    ledger_input = {
        key: value
        for key, value in raw_ledger.items()
        if key not in ("required_locus_ids_for_coverage", "required_region_ids_for_coverage")
    }
    ledger = _validate_pigmentation_ledger(ledger_input, scenarios)
    synthetic = provenance["record_kind"] == "synthetic"
    expected_gates = _expected_pigmentation_evidence_gates(ledger, synthetic)
    if not _json_exact_equal(document.get("evidence_gates"), expected_gates):
        raise ValueError(f"source {source_id} evidence_gates are inconsistent with its native evidence ledger")
    expected_claims = _expected_pigmentation_claim_gates()
    if not _json_exact_equal(document.get("biological_and_clinical_claim_gates"), expected_claims):
        raise ValueError(f"source {source_id} biological_and_clinical_claim_gates are inconsistent with the native schema")
    readiness_keys = {
        "shade_or_fading_calibrated",
        "spf_or_photoprotection_established",
        "uv_dna_damage_or_mutation_established",
        "oncogenic_safety_established",
        "human_cosmetic_efficacy_established",
        "clinical_ready",
        "genotype_to_signaling_coupling_established",
        "spatial_uniformity_established",
        "post_withdrawal_cosmetic_durability_established",
    }
    readiness = _validate_false_readiness(document.get("readiness"), f"source {source_id}.readiness", readiness_keys)
    if any(readiness.values()):
        raise ValueError(f"source {source_id} native readiness must remain false")
    scenario_ids: list[str] = []
    region_ids: set[str] = set()
    locus_ids: set[str] = set()
    editing_statuses: list[dict[str, Any]] = []
    raw_scenarios = document["scenarios"]
    for scenario_index, scenario in enumerate(raw_scenarios):
        scenario_ids.append(_text(scenario.get("id"), f"source {source_id} scenario id"))
        for region_index, region in enumerate(scenario.get("regions", [])):
            region_id = _text(region.get("id"), f"source {source_id} region id")
            region_ids.add(region_id)
            coverage = region["spatial_coverage"]
            editing_statuses.append({
                "id_kind": "region_id",
                "id": region_id,
                "status": coverage["cell_fraction_status"],
                "record_kind": provenance["record_kind"],
                "json_pointer": f"/scenarios/{scenario_index}/regions/{region_index}/spatial_coverage/cell_fraction_status",
            })
            for locus_index, locus in enumerate(region["static_edit_coverage"]):
                locus_id = _text(locus.get("locus_id"), f"source {source_id} locus id")
                locus_ids.add(locus_id)
                editing_statuses.append({
                    "id_kind": "locus_id",
                    "id": locus_id,
                    "status": locus["evaluation_status"],
                    "record_kind": provenance["record_kind"],
                    "json_pointer": f"/scenarios/{scenario_index}/regions/{region_index}/static_edit_coverage/{locus_index}/evaluation_status",
                })
    domains = []
    for ledger_key, domain in PIGMENTATION_DOMAINS.items():
        identifiers = {"region_ids": [], "locus_ids": [], "axis_ids": []}
        statuses: list[dict[str, Any]] = []
        if ledger_key == "editing_spatial_coverage":
            identifiers["region_ids"] = sorted(region_ids | set(ledger[ledger_key]["covered_region_ids"]))
            identifiers["locus_ids"] = sorted(locus_ids | set(ledger[ledger_key]["covered_locus_ids"]))
            statuses = editing_statuses
        elif ledger_key == "exposure_phenotype_measurement":
            identifiers["region_ids"] = sorted(region_ids | set(ledger[ledger_key]["covered_region_ids"]))
        domains.append(_measured_domain(
            ledger_key,
            domain,
            PIGMENTATION_GATE_NAMES[ledger_key],
            ledger,
            expected_gates,
            identifiers,
            statuses,
        ))
    domains.sort(key=lambda item: item["domain"])
    result = _base_source(source_id, PIGMENTATION_SCHEMA, "model_kind", kind, pin, scope_id)
    result.update({
        "dataset_provenance": copy.deepcopy(provenance),
        "parameterization_status": "present_model_only",
        "native_identifier_inventory": {
            "scenario_ids": sorted(scenario_ids),
            "clone_ids": [],
            "region_ids": sorted(region_ids),
            "locus_ids": sorted(locus_ids),
            "axis_ids": [],
            "series_ids": [],
        },
        "native_comparison_direction": "first_baseline_minus_scenario",
        "native_comparison_basis": _text(document.get("comparison_basis"), f"source {source_id}.comparison_basis", maximum=4000),
        "native_state_semantics": _text(document.get("static_genotype_semantics"), f"source {source_id}.static_genotype_semantics", maximum=4000),
        "native_domains": domains,
        "native_claim_gates": copy.deepcopy(expected_claims),
        "native_readiness": readiness,
        "native_limitations": _string_array(document.get("limitations"), f"source {source_id}.limitations"),
    })
    return result


def _empirical_domain(
    domain: str,
    gate: Mapping[str, Any],
    identifiers: dict[str, list[str]],
    id_statuses: list[dict[str, Any]],
    evidence_snapshot: Mapping[str, Any],
) -> dict[str, Any]:
    pointer = f"/evidence_gates/{_pointer_token(domain)}"
    occurrence_statuses = sorted({
        f"{item['status']}|record_kind={item['record_kind']}"
        for item in id_statuses
    })
    if not occurrence_statuses:
        occurrence_statuses = [f"{gate['evidence_status']}|record_kind=unavailable"]
    return {
        "domain": domain,
        "json_pointer": pointer,
        "evidence_status": gate["evidence_status"],
        "native_statuses": occurrence_statuses,
        "identifier_inventory": identifiers,
        "native_identifier_statuses": id_statuses,
        "native_gate": {
            "name": domain,
            "json_pointer": pointer,
            "gate_passed": gate["gate_passed_for_research_evidence"],
        },
        "native_evidence_snapshot": copy.deepcopy(evidence_snapshot),
        "native_gate_snapshot": copy.deepcopy(gate),
    }


def _empirical_unit_statuses(entry: Mapping[str, Any], key: str, pointer: str) -> list[dict[str, Any]]:
    record_kind = entry["provenance"]["record_kind"]
    if entry["status"] in ("not_assessed", "insufficient"):
        status = entry["status"]
    else:
        status = "measured_declared" if record_kind == "measured" else "synthetic_declared"
    return [
        {
            "id_kind": "unit_id",
            "id": row["unit_id"],
            "status": status,
            "record_kind": record_kind,
            "json_pointer": f"/evidence_ledger/{pointer}/{key}/{index}/unit_id",
        }
        for index, row in enumerate(entry[key])
    ]


def _adapt_clonal_spatial_empirical(source_id: str, document: Mapping[str, Any], pin: Mapping[str, Any], scope_id: str) -> dict[str, Any]:
    """Recompute empirical validation via the private builder; invoke no public assessor or simulator."""
    if document.get("scope_id") != scope_id:
        raise ValueError(f"source {source_id} scope_id does not match its declared request scope label")
    kind = "offline_deterministic_independent_unit_empirical_evidence_accounting"
    if (
        document.get("analysis_kind") != kind
        or document.get("research_only") is not True
        or document.get("scope_provenance") != "declared_unverified"
        or document.get("scope_authenticated") is not False
        or document.get("biological_validation_status") != "not_established_by_this_tool"
    ):
        raise ValueError(f"source {source_id} has inconsistent clonal/spatial empirical identity")
    report = _validate_clonal_spatial_empirical_report(document, source_id=source_id)
    provenance = _mapping(report["dataset_provenance"], f"source {source_id}.dataset_provenance")
    ledger = report["evidence_ledger"]
    clonal = ledger["clonal_spatial"]
    detail = report["clonal_spatial_empirical"]
    clone_loci = {clone["clone_id"]: clone["locus_id"] for clone in report["clone_definitions"]}
    assay_kinds = {assay["assay_id"]: assay["provenance"]["record_kind"] for assay in report["assay_registry"]}
    clonal_statuses: list[dict[str, Any]] = []
    for unit_index, unit in enumerate(detail["unit_evidence"]):
        for observation_index, observation in enumerate(unit["observations"]):
            for region_index, region in enumerate(observation["regions"]):
                for count_index, occurrence in enumerate(region["clone_cell_counts"]):
                    pointer = (
                        f"/clonal_spatial_empirical/unit_evidence/{unit_index}/observations/{observation_index}"
                        f"/regions/{region_index}/clone_cell_counts/{count_index}/empirical_status"
                    )
                    record_kind = assay_kinds[occurrence["assay_id"]]
                    for id_kind, identifier in (
                        ("region_id", occurrence["region_id"]),
                        ("clone_id", occurrence["clone_id"]),
                        ("locus_id", clone_loci[occurrence["clone_id"]]),
                        ("unit_id", occurrence["unit_id"]),
                    ):
                        clonal_statuses.append({
                            "id_kind": id_kind,
                            "id": identifier,
                            "status": occurrence["empirical_status"],
                            "record_kind": record_kind,
                            "json_pointer": pointer,
                        })
    oncogenic_statuses = _empirical_unit_statuses(ledger["oncogenic_outcomes"], "animals", "oncogenic_outcomes")
    function_statuses = _empirical_unit_statuses(ledger["tissue_function"], "units", "tissue_function")
    durability_statuses = _empirical_unit_statuses(ledger["post_withdrawal_durability"], "units", "post_withdrawal_durability")
    clonal_units = [unit["unit_id"] for unit in clonal["independent_units"]]
    oncogenic_units = [row["unit_id"] for row in ledger["oncogenic_outcomes"]["animals"]]
    function_units = [row["unit_id"] for row in ledger["tissue_function"]["units"]]
    durability_units = [row["unit_id"] for row in ledger["post_withdrawal_durability"]["units"]]
    all_units = sorted(set(clonal_units + oncogenic_units + function_units + durability_units))
    clone_ids = sorted(clone_loci)
    locus_ids = sorted(set(clone_loci.values()))
    required_region_ids = sorted(report["required_region_ids"])
    region_ids = sorted({item["id"] for item in clonal_statuses if item["id_kind"] == "region_id"})
    assay_ids = sorted(assay_kinds)
    common_identifiers = {
        "region_ids": region_ids,
        "locus_ids": locus_ids,
        "axis_ids": [],
        "clone_ids": clone_ids,
        "unit_ids": clonal_units,
        "assay_ids": assay_ids,
    }
    domains = [
        _empirical_domain(
            EMPIRICAL_CLONE_CELL_DOMAIN,
            report["evidence_gates"][EMPIRICAL_CLONE_CELL_DOMAIN],
            common_identifiers,
            clonal_statuses,
            {"unit_evidence": detail["unit_evidence"], "gaps": detail["gaps"], "bound_semantics": detail["bound_semantics"]},
        ),
        _empirical_domain(
            EMPIRICAL_REGIONAL_SAMPLING_DOMAIN,
            report["evidence_gates"][EMPIRICAL_REGIONAL_SAMPLING_DOMAIN],
            common_identifiers,
            [item for item in clonal_statuses if item["id_kind"] in ("region_id", "unit_id")],
            {"unit_evidence": detail["unit_evidence"], "gaps": detail["gaps"], "regional_sampling": clonal},
        ),
        _empirical_domain(
            EMPIRICAL_ONCOGENIC_DOMAIN,
            report["evidence_gates"][EMPIRICAL_ONCOGENIC_DOMAIN],
            {"region_ids": [], "locus_ids": [], "axis_ids": [], "clone_ids": [], "unit_ids": oncogenic_units, "assay_ids": []},
            oncogenic_statuses,
            {"evidence": ledger["oncogenic_outcomes"], "summary": report["oncogenic_outcome_summary"]},
        ),
        _empirical_domain(
            EMPIRICAL_FUNCTION_DOMAIN,
            report["evidence_gates"][EMPIRICAL_FUNCTION_DOMAIN],
            {"region_ids": [], "locus_ids": [], "axis_ids": [], "clone_ids": [], "unit_ids": function_units, "assay_ids": []},
            function_statuses,
            {"evidence": ledger["tissue_function"], "summary": report["tissue_function_summary"]},
        ),
        _empirical_domain(
            EMPIRICAL_DURABILITY_DOMAIN,
            report["evidence_gates"][EMPIRICAL_DURABILITY_DOMAIN],
            {"region_ids": [], "locus_ids": [], "axis_ids": [], "clone_ids": [], "unit_ids": durability_units, "assay_ids": []},
            durability_statuses,
            {"evidence": ledger["post_withdrawal_durability"], "summary": report["post_withdrawal_durability_summary"]},
        ),
    ]
    domains.sort(key=lambda item: item["domain"])
    result = _base_source(source_id, CLONAL_SPATIAL_EMPIRICAL_SCHEMA, "analysis_kind", kind, pin, scope_id)
    result.update({
        "dataset_id": report["dataset_id"],
        "tissue_id": report["tissue_id"],
        "dataset_provenance": copy.deepcopy(provenance),
        "parameterization_status": report["research_completeness"]["evidence_status"],
        "native_identifier_inventory": {
            "scenario_ids": [],
            "clone_ids": clone_ids,
            "region_ids": region_ids,
            "required_region_ids": required_region_ids,
            "locus_ids": locus_ids,
            "axis_ids": [],
            "series_ids": [],
            "unit_ids": all_units,
            "assay_ids": assay_ids,
        },
        "native_comparison_direction": "independent_unit_native_accounting_no_cross_source_pooling",
        "native_comparison_basis": "Per-unit, per-timepoint, per-region declared records; no timepoint promotion, denominator pooling, prevalence estimation, or population-absence inference.",
        "native_state_semantics": report["clonal_spatial_empirical"]["bound_semantics"],
        "native_domains": domains,
        "native_claim_gates": copy.deepcopy(report["biological_and_clinical_claim_gates"]),
        "native_readiness": {
            **copy.deepcopy(report["readiness"]),
            **copy.deepcopy(report["inference_boundaries"]),
        },
        "native_limitations": _string_array(
            [report["limitations"], *report["method_limitations"]],
            f"source {source_id}.limitations",
            maximum_items=64,
        ),
    })
    return result


def _chromatin_pathology_status(record: Mapping[str, Any]) -> tuple[str, str]:
    kind = record["provenance"]["record_kind"]
    if record["status"] in ("not_assessed", "unevaluable"):
        return record["status"], kind
    if kind == "synthetic":
        return "synthetic_declared", kind
    if kind in ("derived", "model") or not record["direct_empirical"] or not record["direct_measurement"]:
        return "inferred_only", kind
    return "measured_declared", kind


def _adapt_chromatin_multiomic_empirical(source_id: str, document: Mapping[str, Any], pin: Mapping[str, Any], scope_id: str) -> dict[str, Any]:
    """Revalidate native chromatin accounting privately and retain compact native snapshots."""
    if document.get("scope_id") != scope_id:
        raise ValueError(f"source {source_id} scope_id does not match its declared request scope label")
    kind = "offline_deterministic_chromatin_multiomic_independent_unit_evidence_accounting"
    if (
        document.get("analysis_kind") != kind
        or document.get("research_only") is not True
        or document.get("scope_provenance") != "declared_unverified"
        or document.get("scope_authenticated") is not False
        or document.get("biological_validation_status") != "not_established_by_this_tool"
    ):
        raise ValueError(f"source {source_id} has inconsistent chromatin/multi-omic empirical identity")
    report = _validate_chromatin_multiomic_empirical_report(document, source_id=source_id)
    provenance = _mapping(report["dataset_provenance"], f"source {source_id}.dataset_provenance")
    features = report["feature_registry"]
    assessments = report["observation_assessments"]
    unit_assessments = report["independent_unit_assessments"]
    observations = {item["observation_id"]: item for item in report["observations"]}
    units = {item["unit_id"]: item for item in report["independent_units"]}
    perturbation_units = {item["perturbation_unit_id"]: item for item in report["perturbation_units"]}
    arms = {item["arm_id"]: item for item in report["arms"]}
    ledger_keys = CHROMATIN_MULTIOMIC_EMPIRICAL_DOMAINS
    domains = []
    all_unit_ids = set()
    all_assay_ids = set()
    for ledger_key, domain in ledger_keys.items():
        entry = report["evidence_ledger"][ledger_key]
        arm_ids = sorted(entry["treated_arm_ids"] + entry["comparator_arm_ids"])
        domain_pu_ids = sorted({pu_id for arm_id in arm_ids for pu_id in arms[arm_id]["perturbation_unit_ids"]})
        perturbation_ids = sorted({perturbation_units[pu_id]["perturbation_id"] for pu_id in domain_pu_ids})
        domain_unit_ids = sorted({perturbation_units[pu_id]["unit_id"] for pu_id in domain_pu_ids})
        all_unit_ids.update(domain_unit_ids)
        domain_observations = [item for item in report["observations"] if item["domain"] == domain]
        assay_ids = sorted({item["assay_id"] for item in domain_observations})
        all_assay_ids.update(assay_ids)
        feature_ids = sorted({
            item["feature_id"] for item in features
            if item["domain"] == domain or (item["role"] == "physiology_endpoint" and domain in (EMPIRICAL_CHROMATIN_FUNCTION_DOMAIN, EMPIRICAL_CHROMATIN_DURABILITY_DOMAIN))
        })
        cell_type_ids = sorted({units[unit_id]["cell_type_id"] for unit_id in domain_unit_ids} | {item["cell_type_id"] for item in domain_observations})
        id_statuses = []
        covered_status_ids = set()
        for index, assessment in enumerate(unit_assessments):
            if assessment["domain"] != domain:
                continue
            unit_id = assessment["unit_id"]
            arm_pu_ids = [pu_id for pu_id in arms[assessment["arm_id"]]["perturbation_unit_ids"] if perturbation_units[pu_id]["unit_id"] == unit_id]
            identifiers_for_unit = [("unit_id", unit_id), ("cell_type_id", units[unit_id]["cell_type_id"])]
            identifiers_for_unit.extend(("perturbation_id", perturbation_units[pu_id]["perturbation_id"]) for pu_id in arm_pu_ids)
            for id_kind, identifier in identifiers_for_unit:
                id_statuses.append({
                    "id_kind": id_kind, "id": identifier, "status": assessment["empirical_status"],
                    "record_kind": assessment["record_kind"], "json_pointer": f"/independent_unit_assessments/{index}/empirical_status",
                })
                covered_status_ids.add((id_kind, identifier))
        for index, assessment in enumerate(assessments):
            if assessment["domain"] != domain:
                continue
            observation = observations[assessment["observation_id"]]
            pointer = f"/observation_assessments/{index}/empirical_status"
            for id_kind, identifier in (
                ("feature_id", observation["feature_id"]),
                ("cell_type_id", observation["cell_type_id"]),
                ("perturbation_id", perturbation_units[observation["perturbation_unit_id"]]["perturbation_id"]),
                ("unit_id", observation["unit_id"]),
                ("assay_id", observation["assay_id"]),
            ):
                id_statuses.append({
                    "id_kind": id_kind, "id": identifier, "status": assessment["empirical_status"],
                    "record_kind": assessment["record_kind"], "json_pointer": pointer,
                })
                covered_status_ids.add((id_kind, identifier))
        if domain == EMPIRICAL_CHROMATIN_ONCOGENIC_DOMAIN:
            for index, animal in enumerate(entry["animals"]):
                if animal["excluded"] is True:
                    continue
                status, record_kind = _chromatin_pathology_status(animal["final"])
                cell_type_id = units[animal["unit_id"]]["cell_type_id"]
                animal_pu_ids = [pu_id for pu_id in arms[animal["arm_id"]]["perturbation_unit_ids"] if perturbation_units[pu_id]["unit_id"] == animal["unit_id"]]
                for id_kind, identifier in (
                    ("cell_type_id", cell_type_id),
                    ("perturbation_id", perturbation_units[animal_pu_ids[0]]["perturbation_id"]),
                    ("unit_id", animal["unit_id"]),
                ):
                    id_statuses.append({
                        "id_kind": id_kind, "id": identifier, "status": status, "record_kind": record_kind,
                        "json_pointer": f"/evidence_ledger/oncogenic_outcomes/animals/{index}/final",
                    })
                    covered_status_ids.add((id_kind, identifier))
        for id_kind, identifiers in (("feature_id", feature_ids), ("cell_type_id", cell_type_ids), ("perturbation_id", perturbation_ids)):
            for identifier in identifiers:
                if (id_kind, identifier) not in covered_status_ids:
                    id_statuses.append({
                        "id_kind": id_kind, "id": identifier, "status": "not_assessed",
                        "record_kind": entry["provenance"]["record_kind"], "json_pointer": f"/evidence_ledger/{ledger_key}",
                    })
        id_statuses.sort(key=lambda item: (item["id_kind"], item["id"], item["json_pointer"]))
        identifiers = {
            "region_ids": [], "locus_ids": [], "axis_ids": [], "feature_ids": feature_ids,
            "cell_type_ids": cell_type_ids, "perturbation_ids": perturbation_ids,
            "unit_ids": domain_unit_ids, "assay_ids": assay_ids,
        }
        snapshot = {
            "summary": report["domain_summaries"][domain],
            "native_observation_assessments": [item for item in assessments if item["domain"] == domain],
            "native_independent_unit_assessments": [item for item in unit_assessments if item["domain"] == domain],
        }
        domains.append(_empirical_domain(domain, report["evidence_gates"][domain], identifiers, id_statuses, snapshot))
    domains.sort(key=lambda item: item["domain"])
    result = _base_source(source_id, CHROMATIN_MULTIOMIC_EMPIRICAL_SCHEMA, "analysis_kind", kind, pin, scope_id)
    result.update({
        "dataset_id": report["dataset_id"], "tissue_id": report["tissue_id"], "dataset_provenance": copy.deepcopy(provenance),
        "parameterization_status": report["research_completeness"]["evidence_status"],
        "native_identifier_inventory": {
            "scenario_ids": [], "clone_ids": [], "region_ids": [], "required_region_ids": [], "locus_ids": [], "axis_ids": [], "series_ids": [],
            "feature_ids": sorted(item["feature_id"] for item in features),
            "cell_type_ids": sorted({item["cell_type_id"] for item in report["independent_units"]}),
            "perturbation_ids": sorted(item["perturbation_id"] for item in report["perturbations"]),
            "unit_ids": sorted(all_unit_ids), "assay_ids": sorted(all_assay_ids),
        },
        "native_comparison_direction": "independent_unit_native_chromatin_multiomic_accounting_no_cross_assay_comparison",
        "native_comparison_basis": "Per-domain, per-arm, per-independent-unit native occurrence accounting; no technical-replicate n, cross-assay normalization, pooled effects, or state coupling.",
        "native_state_semantics": "Native chromatin, off-target, RNA, translation/protein, lineage, pathology, and physiology values remain separate and numerically incomparable.",
        "native_domains": domains, "native_claim_gates": copy.deepcopy(report["biological_and_clinical_claim_gates"]),
        "native_readiness": {**copy.deepcopy(report["readiness"]), **copy.deepcopy(report["inference_boundaries"])},
        "native_limitations": _string_array([report["limitations"], *report["method_limitations"]], f"source {source_id}.limitations", maximum_items=64),
    })
    return result


def _adapt_organismal_function_empirical(source_id: str, document: Mapping[str, Any], pin: Mapping[str, Any], scope_id: str) -> dict[str, Any]:
    """Revalidate native organismal-function accounting privately and retain compact native snapshots."""
    if document.get("scope_id") != scope_id:
        raise ValueError(f"source {source_id} scope_id does not match its declared request scope label")
    kind = "offline_deterministic_organismal_function_independent_unit_evidence_accounting"
    if (
        document.get("analysis_kind") != kind
        or document.get("research_only") is not True
        or document.get("scope_provenance") != "declared_unverified"
        or document.get("scope_authenticated") is not False
        or document.get("biological_validation_status") != "not_established_by_this_tool"
    ):
        raise ValueError(f"source {source_id} has inconsistent organismal-function empirical identity")
    report = _validate_organismal_function_empirical_report(document, source_id=source_id)
    provenance = _mapping(report["dataset_provenance"], f"source {source_id}.dataset_provenance")
    observations = {item["observation_id"]: item for item in report["observations"]}
    observation_assessments = report["observation_assessments"]
    unit_assessments = report["independent_unit_assessments"]
    qc_assessments = report["qc_assessments"]
    adverse_assessments = report["adverse_outcome_assessments"]
    arms = {item["arm_id"]: item for item in report["arms"]}
    units_by_id = {item["unit_id"]: item for item in report["independent_units"]}
    assay_domains = {item["assay_id"]: item["domain"] for item in report["assays"]}
    organ_ids = sorted(item["organ_id"] for item in report["pathology_organs"])
    outcome_definitions = {item["outcome_id"]: item for item in report["adverse_outcome_definitions"]}
    if len(outcome_definitions) != len(report["adverse_outcome_definitions"]):
        raise ValueError(f"source {source_id} has duplicate organismal adverse outcome definition IDs")
    adverse_domain = EMPIRICAL_ORGANISMAL_ADVERSE_DOMAIN
    domains = []
    all_unit_ids: set[str] = set()
    all_assay_ids: set[str] = set()
    all_endpoint_ids: set[str] = set()
    all_outcome_ids: set[str] = set()
    all_organ_ids: set[str] = set(organ_ids)
    for ledger_key, domain in ORGANISMAL_FUNCTION_EMPIRICAL_DOMAINS.items():
        entry = report["evidence_ledger"][ledger_key]
        arm_ids = sorted(entry["treated_arm_ids"] + entry["comparator_arm_ids"])
        domain_units = sorted({unit_id for arm_id in arm_ids for unit_id in arms[arm_id]["unit_ids"]})
        all_unit_ids.update(domain_units)
        domain_observations = [item for item in report["observations"] if item["domain"] == domain]
        domain_observation_ids = {item["observation_id"] for item in domain_observations}
        assay_ids = sorted({item["assay_id"] for item in domain_observations})
        all_assay_ids.update(assay_ids)
        endpoint_ids = sorted(set(entry.get("required_endpoint_ids", [])) | {item["endpoint_id"] for item in domain_observations})
        all_endpoint_ids.update(endpoint_ids)
        if domain == adverse_domain:
            for outcome_id in entry["required_outcome_ids"]:
                if outcome_id not in outcome_definitions:
                    raise ValueError(f"source {source_id} requires undeclared adverse outcome {outcome_id}")
            observed_outcome_ids: set[str] = set()
            for row in entry["units"]:
                row_outcome_ids = [outcome["outcome_id"] for outcome in row["outcomes"]]
                if len(row_outcome_ids) != len(set(row_outcome_ids)):
                    raise ValueError(f"source {source_id} has duplicate outcome records in one adverse ITT row")
                for outcome_id in row_outcome_ids:
                    if outcome_id not in outcome_definitions:
                        raise ValueError(f"source {source_id} row references undeclared adverse outcome {outcome_id}")
                observed_outcome_ids.update(row_outcome_ids)
            outcome_ids = sorted(set(entry["required_outcome_ids"]) | set(outcome_definitions) | observed_outcome_ids)
        else:
            outcome_ids = []
        all_outcome_ids.update(outcome_ids)
        domain_organ_ids = organ_ids if domain == adverse_domain else []
        id_statuses: list[dict[str, Any]] = []
        covered: set[tuple[str, str]] = set()
        for index, assessment in enumerate(unit_assessments):
            if assessment["domain"] != domain:
                continue
            id_statuses.append({
                "id_kind": "unit_id",
                "id": assessment["unit_id"],
                "status": assessment["empirical_status"],
                "record_kind": assessment["record_kind"],
                "json_pointer": f"/independent_unit_assessments/{index}/empirical_status",
            })
            covered.add(("unit_id", assessment["unit_id"]))
        for index, assessment in enumerate(observation_assessments):
            if assessment["domain"] != domain:
                continue
            observation = observations[assessment["observation_id"]]
            pointer = f"/observation_assessments/{index}/empirical_status"
            for id_kind, identifier in (
                ("endpoint_id", observation["endpoint_id"]),
                ("assay_id", observation["assay_id"]),
                ("unit_id", observation["unit_id"]),
            ):
                id_statuses.append({
                    "id_kind": id_kind,
                    "id": identifier,
                    "status": assessment["empirical_status"],
                    "record_kind": assessment["record_kind"],
                    "json_pointer": pointer,
                })
                covered.add((id_kind, identifier))
        for index, assessment in enumerate(qc_assessments):
            if assessment["assay_id"] not in assay_ids and assay_domains.get(assessment["assay_id"]) != domain:
                continue
            id_statuses.append({
                "id_kind": "assay_id",
                "id": assessment["assay_id"],
                "status": assessment["empirical_status"],
                "record_kind": assessment["record_kind"],
                "json_pointer": f"/qc_assessments/{index}/empirical_status",
            })
            covered.add(("assay_id", assessment["assay_id"]))
        outcome_reconciliation: list[dict[str, Any]] = []
        if domain == adverse_domain:
            if len(adverse_assessments) != len(entry["units"]):
                raise ValueError(f"source {source_id} adverse outcome assessments do not match ITT rows")
            recon_by_outcome = {
                outcome_id: {
                    "outcome_id": outcome_id,
                    "declared": outcome_id in outcome_definitions,
                    "required": outcome_id in entry["required_outcome_ids"],
                    "applicable_nonexcluded_rows": 0,
                    "measured_present": 0,
                    "measured_absent": 0,
                    "unknown": 0,
                    "missing": 0,
                    "strata": {},
                }
                for outcome_id in outcome_ids
            }
            for index, assessment in enumerate(adverse_assessments):
                row = entry["units"][index]
                if row["unit_id"] != assessment["unit_id"] or row["arm_id"] != assessment["arm_id"]:
                    raise ValueError(f"source {source_id} adverse assessment row/unit order does not match ITT row {index}")
                pointer = f"/adverse_outcome_assessments/{index}/empirical_status"
                id_statuses.append({
                    "id_kind": "unit_id",
                    "id": assessment["unit_id"],
                    "status": assessment["empirical_status"],
                    "record_kind": assessment["record_kind"],
                    "json_pointer": pointer,
                })
                covered.add(("unit_id", assessment["unit_id"]))
                outcomes_map: dict[str, bool | None] = {}
                for outcome in assessment["outcomes"]:
                    outcome_id = outcome["outcome_id"]
                    if outcome_id in outcomes_map:
                        raise ValueError(f"source {source_id} has duplicate adverse outcome assessment {outcome_id}")
                    if outcome_id not in outcome_ids:
                        raise ValueError(f"source {source_id} has undeclared adverse outcome assessment {outcome_id}")
                    outcomes_map[outcome_id] = outcome["present"]
                if row["excluded"] is True:
                    pass
                else:
                    unit = units_by_id[row["unit_id"]]
                    stratum_key = (
                        unit["sex"], unit["strain_id"], unit["model_class"], unit["age_cohort_class"],
                    )
                    for outcome_id in outcome_ids:
                        if outcome_id in outcomes_map:
                            present = outcomes_map[outcome_id]
                            if present is None:
                                outcome_status = "insufficient"
                                presence_state = "unknown"
                                record_pointer = pointer
                            else:
                                presence_state = "measured_present" if present is True else "measured_absent"
                                if assessment["empirical_status"] == "measured_declared":
                                    outcome_status = "measured_declared"
                                elif assessment["empirical_status"] in (
                                    "synthetic_declared", "inferred_only", "not_assessed", "unevaluable",
                                ):
                                    outcome_status = assessment["empirical_status"]
                                elif (
                                    assessment["record_kind"] == "measured"
                                    and assessment["pathology_status"] == "measured"
                                    and assessment["cause_assessment_status"] == "adjudicated"
                                ):
                                    outcome_status = "measured_declared"
                                else:
                                    outcome_status = "insufficient"
                                record_pointer = pointer
                        else:
                            outcome_status = "missing"
                            presence_state = "missing"
                            record_pointer = f"/evidence_ledger/adverse_outcomes/units/{index}/outcomes"
                        id_statuses.append({
                            "id_kind": "outcome_id",
                            "id": outcome_id,
                            "status": outcome_status,
                            "record_kind": assessment["record_kind"],
                            "json_pointer": record_pointer,
                        })
                        covered.add(("outcome_id", outcome_id))
                        reconciliation = recon_by_outcome[outcome_id]
                        reconciliation["applicable_nonexcluded_rows"] += 1
                        reconciliation[presence_state] += 1
                        stratum = reconciliation["strata"].setdefault(
                            stratum_key,
                            {
                                "sex": stratum_key[0],
                                "strain_id": stratum_key[1],
                                "model_class": stratum_key[2],
                                "age_cohort_class": stratum_key[3],
                                "applicable_nonexcluded_rows": 0,
                                "measured_present": 0,
                                "measured_absent": 0,
                                "unknown": 0,
                                "missing": 0,
                            },
                        )
                        stratum["applicable_nonexcluded_rows"] += 1
                        stratum[presence_state] += 1
                for organ in assessment.get("organ_assessments", []):
                    if organ["organ_id"] not in domain_organ_ids:
                        continue
                    organ_status = assessment["empirical_status"] if organ["status"] == "measured" else organ["status"]
                    id_statuses.append({
                        "id_kind": "organ_id",
                        "id": organ["organ_id"],
                        "status": organ_status,
                        "record_kind": assessment["record_kind"],
                        "json_pointer": pointer,
                    })
                    covered.add(("organ_id", organ["organ_id"]))
            for outcome_id in outcome_ids:
                reconciliation = recon_by_outcome[outcome_id]
                reconciliation["strata"] = [
                    reconciliation["strata"][key] for key in sorted(reconciliation["strata"])
                ]
                outcome_reconciliation.append(reconciliation)
        for id_kind, identifiers in (
            ("endpoint_id", endpoint_ids),
            ("outcome_id", outcome_ids),
            ("organ_id", domain_organ_ids),
            ("unit_id", domain_units),
            ("assay_id", assay_ids),
        ):
            for identifier in identifiers:
                if (id_kind, identifier) not in covered:
                    id_statuses.append({
                        "id_kind": id_kind,
                        "id": identifier,
                        "status": "not_assessed",
                        "record_kind": entry["provenance"]["record_kind"],
                        "json_pointer": f"/evidence_ledger/{ledger_key}",
                    })
        id_statuses.sort(key=lambda item: (item["id_kind"], item["id"], item["json_pointer"]))
        identifiers = {
            "region_ids": [],
            "locus_ids": [],
            "axis_ids": [],
            "feature_ids": [],
            "cell_type_ids": [],
            "perturbation_ids": [],
            "endpoint_ids": endpoint_ids,
            "outcome_ids": outcome_ids,
            "organ_ids": domain_organ_ids,
            "unit_ids": domain_units,
            "assay_ids": assay_ids,
        }
        snapshot = {
            "summary": report["domain_summaries"][domain],
            "native_observation_assessments": [
                item for item in observation_assessments if item["observation_id"] in domain_observation_ids
            ],
            "native_independent_unit_assessments": [
                item for item in unit_assessments if item["domain"] == domain
            ],
        }
        if domain == adverse_domain:
            snapshot["native_adverse_outcome_assessments"] = copy.deepcopy(adverse_assessments)
            snapshot["native_outcome_reconciliation"] = copy.deepcopy(outcome_reconciliation)
        domains.append(_empirical_domain(domain, report["evidence_gates"][domain], identifiers, id_statuses, snapshot))
    domains.sort(key=lambda item: item["domain"])
    result = _base_source(source_id, ORGANISMAL_FUNCTION_EMPIRICAL_SCHEMA, "analysis_kind", kind, pin, scope_id)
    result.update({
        "dataset_id": report["dataset_id"],
        "species_id": report["species_id"],
        "dataset_provenance": copy.deepcopy(provenance),
        "native_intervention_metadata": copy.deepcopy(report["intervention_metadata"]),
        "parameterization_status": report["research_completeness"]["evidence_status"],
        "native_identifier_inventory": {
            "scenario_ids": [],
            "clone_ids": [],
            "region_ids": [],
            "required_region_ids": [],
            "locus_ids": [],
            "axis_ids": [],
            "series_ids": [],
            "feature_ids": [],
            "cell_type_ids": [],
            "perturbation_ids": [],
            "endpoint_ids": sorted(all_endpoint_ids),
            "outcome_ids": sorted(all_outcome_ids),
            "organ_ids": sorted(all_organ_ids),
            "unit_ids": sorted(all_unit_ids),
            "assay_ids": sorted(all_assay_ids),
        },
        "native_comparison_direction": "independent_unit_native_organismal_function_accounting_no_proxy_or_cross_model_substitution",
        "native_comparison_basis": "Per-domain, per-arm, per-independent-unit declared functional endpoint, schedule, cohort, adverse-outcome, and post-withdrawal horizon accounting; no proxy substitution, technical-replicate n, cross-assay normalization, or pooled effects.",
        "native_state_semantics": "Declared organism-level functional endpoints, native units, adverse-outcome pathology/cause status, and post-withdrawal functional values remain separate from molecular markers, surrogates, and model outputs.",
        "native_domains": domains,
        "native_claim_gates": copy.deepcopy(report["biological_and_clinical_claim_gates"]),
        "native_readiness": {**copy.deepcopy(report["readiness"]), **copy.deepcopy(report["inference_boundaries"])},
        "native_limitations": _string_array([report["limitations"], *report["method_limitations"]], f"source {source_id}.limitations", maximum_items=64),
    })
    return result


def _adapt_pigmentation_empirical(source_id: str, document: Mapping[str, Any], pin: Mapping[str, Any], scope_id: str) -> dict[str, Any]:
    """Revalidate native pigmentation empirical accounting privately and retain compact native snapshots."""
    if document.get("scope_id") != scope_id:
        raise ValueError(f"source {source_id} scope_id does not match its declared request scope label")
    kind = "offline_deterministic_pigmentation_independent_unit_evidence_accounting"
    if (
        document.get("analysis_kind") != kind
        or document.get("research_only") is not True
        or document.get("scope_provenance") != "declared_unverified"
        or document.get("scope_authenticated") is not False
        or document.get("biological_validation_status") != "not_established_by_this_tool"
    ):
        raise ValueError(f"source {source_id} has inconsistent pigmentation empirical identity")
    report = _validate_pigmentation_empirical_report(document, source_id=source_id)
    provenance = _mapping(report["dataset_provenance"], f"source {source_id}.dataset_provenance")
    observations = {item["observation_id"]: item for item in report["observations"]}
    observation_assessments = report["observation_assessments"]
    unit_assessments = report["independent_unit_assessments"]
    qc_assessments = report["qc_assessments"]
    arms = {item["arm_id"]: item for item in report["arms"]}
    assay_domains = {item["assay_id"]: item["domain"] for item in report["assays"]}
    native_clone_ids = sorted(item["clone_id"] for item in report["clones"])
    domains = []
    all_unit_ids: set[str] = set()
    all_endpoint_ids: set[str] = set()
    all_assay_ids: set[str] = set()
    all_region_ids: set[str] = set()
    all_compartment_ids: set[str] = set()
    endpoints_by_id = {item["endpoint_id"]: item for item in report["endpoints"]}
    assays_by_id = {item["assay_id"]: item for item in report["assays"]}
    qc_by_assay: dict[str, list[Mapping[str, Any]]] = {}
    for assessment in qc_assessments:
        qc_by_assay.setdefault(assessment["assay_id"], []).append(assessment)

    def identifier_fields(
        native_status: str,
        eligible: bool,
        codes: Sequence[str],
        *,
        ineligible_status: str = "insufficient",
    ) -> dict[str, Any]:
        if not eligible:
            coverage_status = ineligible_status if ineligible_status in ("not_assessed", "insufficient") else "insufficient"
        elif native_status in _NATIVE_MEASURED_IDENTIFIER_STATUSES:
            coverage_status = "measured_complete"
        elif native_status in ("synthetic_declared", "synthetic_only", "present_model_only"):
            coverage_status = "synthetic"
        elif native_status == "inferred_only":
            coverage_status = "inferred"
        elif native_status == "not_assessed":
            coverage_status = "not_assessed"
        else:
            coverage_status = "insufficient"
        return _coverage_eligibility_fields(native_status, eligible, codes, coverage_status)

    for ledger_key, domain in PIGMENTATION_EMPIRICAL_DOMAINS.items():
        entry = report["evidence_ledger"][ledger_key]
        summary = report["domain_summaries"][domain]
        arm_ids = sorted(entry["treated_arm_ids"] + entry["comparator_arm_ids"])
        selected_unit_ids = {unit_id for arm_id in arm_ids for unit_id in arms[arm_id]["unit_ids"]}
        domain_observations = [item for item in report["observations"] if item["domain"] == domain]
        domain_unit_assessments = [item for item in unit_assessments if item["domain"] == domain]
        observed_unit_ids = {item["unit_id"] for item in domain_observations}
        observed_unit_ids.update(item["unit_id"] for item in domain_unit_assessments)
        domain_units = sorted(selected_unit_ids | observed_unit_ids)
        all_unit_ids.update(domain_units)
        observation_assay_ids = {item["assay_id"] for item in domain_observations}
        registered_domain_assay_ids = {
            assay_id for assay_id, assay in assays_by_id.items() if assay["domain"] == domain
        }
        initial_assay_ids = observation_assay_ids | registered_domain_assay_ids
        linked_assay_ids = {
            assay_id
            for assay_id in qc_by_assay
            if assay_id in initial_assay_ids or assay_domains.get(assay_id) == domain
        }
        assay_ids = sorted(initial_assay_ids | linked_assay_ids)
        all_assay_ids.update(assay_ids)
        endpoint_ids = sorted(set(entry.get("required_endpoint_ids", [])) | {item["endpoint_id"] for item in domain_observations})
        all_endpoint_ids.update(endpoint_ids)
        compartment_ids = sorted(
            {item["compartment_id"] for item in domain_observations if item["compartment_id"] is not None}
            | {
                item["compartment_id"] for item in report["endpoints"]
                if item["domain"] == domain and item["compartment_id"] is not None
            }
            | set(summary.get("required_compartment_ids", []))
        )
        region_ids = sorted(
            {item["region_id"] for item in domain_observations if item["region_id"] is not None}
            | {
                item["region_id"] for item in summary.get("spatial_region_observations", [])
                if item.get("region_id") is not None
            }
        )
        domain_clone_ids = sorted(
            set(summary.get("declared_clone_ids", []))
            | {
                clone_id
                for item in domain_observations
                for clone_id in ((item.get("clone_partition") or {}).get("clone_counts", {}) or {}).keys()
            }
        )
        all_region_ids.update(region_ids)
        all_compartment_ids.update(compartment_ids)
        required_endpoint_ids = set(entry.get("required_endpoint_ids", []))
        if domain == EMPIRICAL_PIGMENTATION_VISIBLE_COLOR_DOMAIN:
            required_roles = {summary.get("expected_direct_visible_color_role")}
            required_roles.discard(None)
        elif domain == EMPIRICAL_PIGMENTATION_TISSUE_FUNCTION_DOMAIN:
            required_roles = set(summary.get("selected_role_ids", summary.get("required_role_ids", [])))
        else:
            required_roles = set(summary.get("required_role_ids", []))
        eligible_endpoint_ids = {
            endpoint_id for endpoint_id in required_endpoint_ids
            if endpoint_id in endpoints_by_id and endpoints_by_id[endpoint_id]["role"] in required_roles
        }

        def assay_qc_ok(assay_id: str) -> bool:
            records = qc_by_assay.get(assay_id, [])
            if domain == EMPIRICAL_PIGMENTATION_VISIBLE_COLOR_DOMAIN:
                required_components = ["color_calibration"]
            elif domain == EMPIRICAL_PIGMENTATION_DURABILITY_DOMAIN:
                required_components = list(
                    summary.get("required_qc_components_by_primary_domain", {}).get(
                        assay_domains.get(assay_id), []
                    )
                )
            else:
                required_components = list(summary.get("required_qc_components", []))
            if not required_components:
                return False
            for component in required_components:
                component_records = [item for item in records if item.get("component") == component]
                if not component_records:
                    return False
                if any(
                    item["declared_status"] != "passed" or item["empirical_status"] != "measured_declared"
                    for item in component_records
                ):
                    return False
            return True

        assay_eligibility: dict[str, dict[str, Any]] = {}
        for assay_id in assay_ids:
            assay_observations = [item for item in domain_observations if item["assay_id"] == assay_id]
            has_measurement = bool(assay_observations)
            has_eligible_measurement = any(
                item["endpoint_id"] in eligible_endpoint_ids and item["arm_id"] in arm_ids
                for item in assay_observations
            )
            qc_records_for_assay = qc_by_assay.get(assay_id, [])
            qc_ok = assay_qc_ok(assay_id)
            codes: list[str] = []
            if not has_measurement:
                if qc_records_for_assay:
                    codes.append("assay_qc_only_not_measurement")
                    if not qc_ok:
                        codes.append("assay_required_qc_not_passed")
                else:
                    codes.append("assay_no_measurement_observation")
                eligible = False
                coverage_status = "not_assessed"
            elif not has_eligible_measurement:
                codes.append("assay_role_not_gate_required")
                if not qc_ok:
                    codes.append("assay_required_qc_not_passed")
                eligible = False
                coverage_status = "insufficient"
            elif not qc_ok:
                codes.append("assay_required_qc_not_passed")
                eligible = False
                coverage_status = "insufficient"
            else:
                eligible = True
                coverage_status = "measured_complete"
            assay_eligibility[assay_id] = {
                "eligible": eligible,
                "codes": sorted(set(codes)),
                "coverage_status": coverage_status,
            }

        def observation_gate_eligible(observation: Mapping[str, Any], native_status: str) -> bool:
            assay_info = assay_eligibility[observation["assay_id"]]
            return (
                observation["endpoint_id"] in eligible_endpoint_ids
                and observation["arm_id"] in arm_ids
                and observation["unit_id"] in selected_unit_ids
                and assay_info["eligible"]
                and native_status in _NATIVE_MEASURED_IDENTIFIER_STATUSES
            )

        eligible_measured_unit_ids: set[str] = set()
        for assessment in observation_assessments:
            if assessment["domain"] != domain:
                continue
            observation = observations[assessment["observation_id"]]
            if (
                observation["unit_id"] in selected_unit_ids
                and observation_gate_eligible(observation, assessment["empirical_status"])
            ):
                eligible_measured_unit_ids.add(observation["unit_id"])

        def endpoint_coverage_fields(observation: Mapping[str, Any], native_status: str) -> dict[str, Any]:
            endpoint_eligible = observation["endpoint_id"] in eligible_endpoint_ids
            codes: list[str] = []
            if not endpoint_eligible:
                codes.append("endpoint_role_not_gate_required")
            if observation["arm_id"] not in arm_ids:
                codes.append("endpoint_arm_not_gate_selected")
            if observation["unit_id"] not in selected_unit_ids:
                codes.append("endpoint_unit_not_gate_selected")
            if not assay_eligibility[observation["assay_id"]]["eligible"]:
                codes.append("endpoint_assay_not_gate_eligible")
            if native_status not in _NATIVE_MEASURED_IDENTIFIER_STATUSES:
                codes.append("endpoint_observation_not_measured")
            eligible = observation_gate_eligible(observation, native_status)
            ineligible_status = "not_assessed" if native_status == "not_assessed" and not eligible else "insufficient"
            return identifier_fields(
                native_status,
                eligible,
                codes,
                ineligible_status=ineligible_status,
            )

        def unit_coverage_fields(unit_id: str, native_status: str) -> dict[str, Any]:
            if unit_id not in selected_unit_ids:
                return identifier_fields(native_status, False, ["unit_or_arm_not_gate_selected"])
            if unit_id not in eligible_measured_unit_ids:
                return identifier_fields(
                    native_status,
                    False,
                    ["unit_no_gate_eligible_measured_observation"],
                    ineligible_status="not_assessed",
                )
            return identifier_fields(native_status, True, [])

        def region_coverage_fields(observation: Mapping[str, Any], native_status: str) -> dict[str, Any]:
            role = endpoints_by_id[observation["endpoint_id"]]["role"]
            codes: list[str] = []
            if domain not in (
                EMPIRICAL_PIGMENTATION_CLONAL_DOMAIN,
                EMPIRICAL_PIGMENTATION_DURABILITY_DOMAIN,
            ) or role not in (
                EMPIRICAL_PIGMENTATION_SPATIAL_COVERAGE_ROLE,
                EMPIRICAL_PIGMENTATION_CLONE_PARTITION_ROLE,
            ):
                codes.append("region_role_not_gate_required")
            if observation["endpoint_id"] not in eligible_endpoint_ids:
                codes.append("region_endpoint_not_gate_required")
            if observation["arm_id"] not in arm_ids:
                codes.append("region_arm_not_gate_selected")
            if native_status not in _NATIVE_MEASURED_IDENTIFIER_STATUSES:
                codes.append("region_observation_not_measured")
            if not assay_eligibility[observation["assay_id"]]["eligible"]:
                codes.append("region_assay_not_gate_eligible")
            kind = observation["measurement_kind"]
            if domain == EMPIRICAL_PIGMENTATION_CLONAL_DOMAIN:
                kind_ok = kind in (
                    EMPIRICAL_PIGMENTATION_BASELINE_MEASUREMENT,
                    EMPIRICAL_PIGMENTATION_FINAL_MEASUREMENT,
                )
            elif domain == EMPIRICAL_PIGMENTATION_DURABILITY_DOMAIN:
                kind_ok = kind == EMPIRICAL_PIGMENTATION_POST_WITHDRAWAL_MEASUREMENT
            else:
                kind_ok = False
            if not kind_ok:
                codes.append("region_measurement_not_gate_required")
            ineligible_status = "not_assessed" if native_status == "not_assessed" and not codes else "insufficient"
            return identifier_fields(
                native_status,
                not codes,
                codes,
                ineligible_status=ineligible_status,
            )

        id_statuses: list[dict[str, Any]] = []
        covered: set[tuple[str, str]] = set()
        for index, assessment in enumerate(unit_assessments):
            if assessment["domain"] != domain:
                continue
            native_status = assessment["empirical_status"]
            id_statuses.append({
                "id_kind": "unit_id",
                "id": assessment["unit_id"],
                "status": native_status,
                "record_kind": assessment["record_kind"],
                "json_pointer": f"/independent_unit_assessments/{index}/empirical_status",
                **unit_coverage_fields(assessment["unit_id"], native_status),
            })
            covered.add(("unit_id", assessment["unit_id"]))
        for index, assessment in enumerate(observation_assessments):
            if assessment["domain"] != domain:
                continue
            observation = observations[assessment["observation_id"]]
            pointer = f"/observation_assessments/{index}/empirical_status"
            native_status = assessment["empirical_status"]
            assay_info = assay_eligibility[observation["assay_id"]]
            for id_kind, identifier, eligibility_fields in (
                (
                    "endpoint_id",
                    observation["endpoint_id"],
                    endpoint_coverage_fields(observation, native_status),
                ),
                (
                    "assay_id",
                    observation["assay_id"],
                    identifier_fields(
                        native_status,
                        assay_info["eligible"],
                        assay_info["codes"],
                        ineligible_status=assay_info["coverage_status"],
                    ),
                ),
                (
                    "unit_id",
                    observation["unit_id"],
                    unit_coverage_fields(observation["unit_id"], native_status),
                ),
            ):
                id_statuses.append({
                    "id_kind": id_kind,
                    "id": identifier,
                    "status": native_status,
                    "record_kind": assessment["record_kind"],
                    "json_pointer": pointer,
                    **eligibility_fields,
                })
                covered.add((id_kind, identifier))
            if observation["compartment_id"] is not None:
                id_statuses.append({
                    "id_kind": "compartment_id",
                    "id": observation["compartment_id"],
                    "status": native_status,
                    "record_kind": assessment["record_kind"],
                    "json_pointer": pointer,
                    **identifier_fields(native_status, True, []),
                })
                covered.add(("compartment_id", observation["compartment_id"]))
            if observation["region_id"] is not None:
                id_statuses.append({
                    "id_kind": "region_id",
                    "id": observation["region_id"],
                    "status": native_status,
                    "record_kind": assessment["record_kind"],
                    "json_pointer": pointer,
                    **region_coverage_fields(observation, native_status),
                })
                covered.add(("region_id", observation["region_id"]))
            partition = observation.get("clone_partition")
            if isinstance(partition, Mapping):
                for clone_id in sorted(partition.get("clone_counts", {})):
                    id_statuses.append({
                        "id_kind": "clone_id",
                        "id": clone_id,
                        "status": native_status,
                        "record_kind": assessment["record_kind"],
                        "json_pointer": pointer,
                        **identifier_fields(native_status, True, []),
                    })
                    covered.add(("clone_id", clone_id))
        for index, assessment in enumerate(qc_assessments):
            if assessment["assay_id"] not in assay_ids and assay_domains.get(assessment["assay_id"]) != domain:
                continue
            native_status = assessment["empirical_status"]
            assay_info = assay_eligibility[assessment["assay_id"]]
            id_statuses.append({
                "id_kind": "assay_id",
                "id": assessment["assay_id"],
                "status": native_status,
                "record_kind": assessment["record_kind"],
                "json_pointer": f"/qc_assessments/{index}/empirical_status",
                **identifier_fields(
                    native_status,
                    assay_info["eligible"],
                    assay_info["codes"],
                    ineligible_status=assay_info["coverage_status"],
                ),
            })
            covered.add(("assay_id", assessment["assay_id"]))
        for id_kind, identifiers in (
            ("endpoint_id", endpoint_ids),
            ("unit_id", domain_units),
            ("assay_id", assay_ids),
            ("compartment_id", compartment_ids),
            ("region_id", region_ids),
            ("clone_id", domain_clone_ids),
        ):
            for identifier in identifiers:
                if (id_kind, identifier) in covered:
                    continue
                if id_kind == "endpoint_id":
                    eligible = identifier in eligible_endpoint_ids
                    codes = [] if eligible else ["endpoint_role_not_gate_required"]
                    fields = identifier_fields("not_assessed", eligible, codes)
                elif id_kind == "unit_id":
                    fields = unit_coverage_fields(identifier, "not_assessed")
                elif id_kind == "region_id":
                    fields = identifier_fields(
                        "not_assessed",
                        False,
                        ["region_not_observed"],
                        ineligible_status="not_assessed",
                    )
                elif id_kind == "assay_id":
                    info = assay_eligibility[identifier]
                    fields = identifier_fields(
                        "not_assessed",
                        info["eligible"],
                        info["codes"],
                        ineligible_status=info["coverage_status"] if info["coverage_status"] != "measured_complete" else "not_assessed",
                    )
                else:
                    fields = identifier_fields("not_assessed", True, [])
                id_statuses.append({
                    "id_kind": id_kind,
                    "id": identifier,
                    "status": "not_assessed",
                    "record_kind": entry["provenance"]["record_kind"],
                    "json_pointer": f"/evidence_ledger/{ledger_key}",
                    **fields,
                })
        id_statuses.sort(key=lambda item: (item["id_kind"], item["id"], item["json_pointer"]))
        identifiers = {
            "region_ids": region_ids,
            "locus_ids": [],
            "axis_ids": [],
            "feature_ids": [],
            "cell_type_ids": [],
            "perturbation_ids": [],
            "endpoint_ids": endpoint_ids,
            "outcome_ids": [],
            "organ_ids": [],
            "unit_ids": domain_units,
            "assay_ids": assay_ids,
            "compartment_ids": compartment_ids,
            "clone_ids": domain_clone_ids,
        }
        snapshot = {
            "summary": copy.deepcopy(summary),
            "native_observation_assessments": [
                copy.deepcopy(item) for item in observation_assessments if item["domain"] == domain
            ],
            "native_independent_unit_assessments": [
                copy.deepcopy(item) for item in unit_assessments if item["domain"] == domain
            ],
            "native_qc_assessments": [
                copy.deepcopy(item) for item in qc_assessments
                if item["assay_id"] in assay_ids or assay_domains.get(item["assay_id"]) == domain
            ],
            "native_observations": copy.deepcopy(domain_observations),
            "native_evidence_ledger": copy.deepcopy(entry),
        }
        if domain == EMPIRICAL_PIGMENTATION_TISSUE_FUNCTION_DOMAIN:
            snapshot["native_tissue_specific_function_subgates"] = copy.deepcopy(
                report["tissue_specific_function_subgates"]
            )
        domains.append(_empirical_domain(domain, report["evidence_gates"][domain], identifiers, id_statuses, snapshot))
    domains.sort(key=lambda item: item["domain"])
    result = _base_source(source_id, PIGMENTATION_EMPIRICAL_SCHEMA, "analysis_kind", kind, pin, scope_id)
    result.update({
        "dataset_id": report["dataset_id"],
        "species_id": report["species_id"],
        "model_class": report["model_class"],
        "time_unit": report["time_unit"],
        "target_tissue": copy.deepcopy(report["target_tissue"]),
        "target_site": copy.deepcopy(report["target_site"]),
        "native_scope": copy.deepcopy(report["scope"]),
        "dataset_provenance": copy.deepcopy(provenance),
        "native_intervention_metadata": copy.deepcopy(report["intervention_metadata"]),
        "parameterization_status": report["research_completeness"]["evidence_status"],
        "native_research_completeness": copy.deepcopy(report["research_completeness"]),
        "native_resource_usage": copy.deepcopy(report["resource_usage"]),
        "native_cross_domain_consistency": copy.deepcopy(report["cross_domain_consistency"]),
        "native_identifier_inventory": {
            "scenario_ids": [],
            "clone_ids": copy.deepcopy(native_clone_ids),
            "region_ids": sorted(all_region_ids),
            "required_region_ids": [],
            "locus_ids": [],
            "axis_ids": [],
            "series_ids": [],
            "feature_ids": [],
            "cell_type_ids": [],
            "perturbation_ids": [],
            "endpoint_ids": sorted(all_endpoint_ids),
            "outcome_ids": [],
            "organ_ids": [],
            "unit_ids": sorted(all_unit_ids),
            "assay_ids": sorted(all_assay_ids),
            "compartment_ids": sorted(all_compartment_ids),
        },
        "native_comparison_direction": "independent_unit_native_pigmentation_evidence_accounting_no_simulator_proxy_or_cross_scope_substitution",
        "native_comparison_basis": "Per-domain, per-arm, per-independent-unit native endpoint, compartment, clone, region, assay, QC, schedule, and follow-up accounting; no technical-replicate n, proxy substitution, cross-assay normalization, or pooled effects.",
        "native_state_semantics": "Calibrated visible color, melanocyte/melanin chemistry, clonal/spatial distribution, genomic/chromatin safety, target-tissue function, oncogenic outcomes, and post-withdrawal measurements remain separate native states and are not numerically interchangeable.",
        "native_domains": domains,
        "native_claim_gates": copy.deepcopy(report["biological_and_clinical_claim_gates"]),
        "native_readiness": {**copy.deepcopy(report["readiness"]), **copy.deepcopy(report["inference_boundaries"])},
        "native_inference_boundaries": copy.deepcopy(report["inference_boundaries"]),
        "native_nonclaims": copy.deepcopy(report["nonclaims"]),
        "native_tissue_specific_function_subgates": copy.deepcopy(report["tissue_specific_function_subgates"]),
        "native_limitations": _string_array(
            [report["limitations"], *report["method_limitations"]], f"source {source_id}.limitations", maximum_items=64
        ),
    })
    return result


def _adapt_organismal_exposure_empirical(source_id: str, document: Mapping[str, Any], pin: Mapping[str, Any], scope_id: str) -> dict[str, Any]:
    """Privately revalidate and retain exact native exposure occurrence accounting."""
    if document.get("scope_id") != scope_id:
        raise ValueError(f"source {source_id} scope_id does not match its declared request scope label")
    if (
        document.get("analysis_kind") != ORGANISMAL_EXPOSURE_EMPIRICAL_ANALYSIS_KIND
        or document.get("research_only") is not True
        or document.get("scope_provenance") != "declared_unverified"
        or document.get("scope_authenticated") is not False
        or document.get("biological_validation_status") != "not_established_by_this_tool"
    ):
        raise ValueError(f"source {source_id} has inconsistent organismal-exposure empirical identity")
    report = _validate_organismal_exposure_empirical_report(document, source_id=source_id)
    provenance = _mapping(report["dataset_provenance"], f"source {source_id}.dataset_provenance")
    observations = {item["observation_id"]: item for item in report["observations"]}
    administrations = {item["administration_id"]: item for item in report["administration_records"]}
    arms = {item["arm_id"]: item for item in report["arms"]}
    assays = {item["assay_id"]: item for item in report["assays"]}
    observation_assessments = report["observation_assessments"]
    administration_assessments = report["administration_assessments"]
    qc_assessments = report["qc_assessments"]

    def coverage_fields(native_status: str, eligible: bool, codes: Sequence[str], coverage_status: str | None = None) -> dict[str, Any]:
        if coverage_status is None:
            if eligible and native_status in _NATIVE_MEASURED_IDENTIFIER_STATUSES:
                coverage_status = "measured_complete"
            elif native_status in ("synthetic_declared", "synthetic_only"):
                coverage_status = "synthetic"
            elif native_status == "inferred_only":
                coverage_status = "inferred"
            elif native_status == "not_assessed":
                coverage_status = "not_assessed"
            else:
                coverage_status = "insufficient"
        return _coverage_eligibility_fields(native_status, eligible, codes, coverage_status)

    domains = []
    all_unit_ids: set[str] = set()
    all_assay_ids: set[str] = set()
    all_analyte_ids: set[str] = set()
    all_matrix_ids: set[str] = set()
    for ledger_key, domain in ORGANISMAL_EXPOSURE_EMPIRICAL_DOMAINS.items():
        entry = report["evidence_ledger"][ledger_key]
        arm_ids = sorted(entry["treated_arm_ids"] + entry["comparator_arm_ids"])
        selected_unit_ids = {unit_id for arm_id in arm_ids for unit_id in arms[arm_id]["unit_ids"]}
        domain_qc_assessments = [
            item for item in qc_assessments if assays[item["assay_id"]]["domain"] == domain
        ]
        qc_only_assay_ids = {item["assay_id"] for item in domain_qc_assessments}
        id_statuses: list[dict[str, Any]] = []
        covered: set[tuple[str, str]] = set()

        def add_occurrence_statuses(
            assessment: Mapping[str, Any],
            record: Mapping[str, Any],
            identifiers_for_occurrence: Sequence[tuple[str, str]],
            pointer: str,
        ) -> None:
            native_status = assessment["empirical_status"]
            if native_status == "not_selected":
                codes = ["exposure_occurrence_not_selected"]
            elif native_status in _NATIVE_MEASURED_IDENTIFIER_STATUSES:
                codes = []
            elif native_status == "not_assessed":
                codes = ["exposure_occurrence_not_assessed"]
            else:
                codes = ["exposure_occurrence_not_measured"]
            eligible = native_status in _NATIVE_MEASURED_IDENTIFIER_STATUSES
            for id_kind, identifier in identifiers_for_occurrence:
                id_statuses.append({
                    "id_kind": id_kind,
                    "id": identifier,
                    "status": native_status,
                    "record_kind": assessment["record_kind"],
                    "json_pointer": pointer,
                    "native_blocking_codes": copy.deepcopy(assessment["blocking_codes"]),
                    "native_blocking_reasons": copy.deepcopy(assessment["blocking_reasons"]),
                    "native_status_reason": record.get("status_reason"),
                    **coverage_fields(native_status, eligible, codes),
                })
                covered.add((id_kind, identifier))

        if domain == EMPIRICAL_EXPOSURE_D1:
            domain_records = report["administration_records"]
            domain_assessments = administration_assessments
            domain_requirements: list[Mapping[str, Any]] = []
            analyte_ids: list[str] = []
            matrix_ids: list[str] = []
            unit_ids = sorted(selected_unit_ids | {item["unit_id"] for item in domain_assessments})
            assay_ids = sorted({
                item["assay_id"] for item in report["assays"] if item["domain"] == domain
            } | {item["assay_id"] for item in domain_records})
            for index, assessment in enumerate(domain_assessments):
                record = administrations[assessment["administration_id"]]
                add_occurrence_statuses(
                    assessment,
                    record,
                    (("unit_id", assessment["unit_id"]), ("assay_id", record["assay_id"])),
                    f"/administration_assessments/{index}/empirical_status",
                )
            snapshot = {
                "summary": copy.deepcopy(report["domain_summaries"][domain]),
                "native_administration_records": copy.deepcopy(domain_records),
                "native_administration_assessments": copy.deepcopy(domain_assessments),
                "native_qc_assessments": copy.deepcopy(domain_qc_assessments),
                "native_requirements": [],
                "native_evidence_ledger": copy.deepcopy(entry),
            }
        else:
            domain_records = [item for item in report["observations"] if item["domain"] == domain]
            domain_assessments = [item for item in observation_assessments if item["domain"] == domain]
            domain_requirements = [item for item in report["requirements"] if item["domain"] == domain]
            analyte_ids = sorted(
                {item["analyte_id"] for item in domain_requirements}
                | {item["analyte_id"] for item in domain_assessments}
            )
            matrix_ids = sorted(
                {item["matrix_id"] for item in domain_requirements}
                | {item["matrix_id"] for item in domain_assessments}
            )
            unit_ids = sorted(selected_unit_ids | {item["unit_id"] for item in domain_assessments})
            assay_ids = sorted({
                item["assay_id"] for item in report["assays"] if item["domain"] == domain
            } | {item["assay_id"] for item in domain_records})
            for index, assessment in enumerate(report["observation_assessments"]):
                if assessment["domain"] != domain:
                    continue
                record = observations[assessment["observation_id"]]
                add_occurrence_statuses(
                    assessment,
                    record,
                    (
                        ("analyte_id", assessment["analyte_id"]),
                        ("matrix_id", assessment["matrix_id"]),
                        ("unit_id", assessment["unit_id"]),
                        ("assay_id", assessment["assay_id"]),
                    ),
                    f"/observation_assessments/{index}/empirical_status",
                )
            snapshot = {
                "summary": copy.deepcopy(report["domain_summaries"][domain]),
                "native_observations": copy.deepcopy(domain_records),
                "native_observation_assessments": copy.deepcopy(domain_assessments),
                "native_qc_assessments": copy.deepcopy(domain_qc_assessments),
                "native_requirements": copy.deepcopy(domain_requirements),
                "native_evidence_ledger": copy.deepcopy(entry),
            }
        for id_kind, identifiers in (
            ("analyte_id", analyte_ids),
            ("matrix_id", matrix_ids),
            ("unit_id", unit_ids),
            ("assay_id", assay_ids),
        ):
            for identifier in identifiers:
                if (id_kind, identifier) in covered:
                    continue
                if id_kind == "assay_id":
                    codes = [
                        "assay_qc_only_not_measurement" if identifier in qc_only_assay_ids
                        else "assay_no_measurement_observation"
                    ]
                elif id_kind == "unit_id":
                    codes = ["unit_no_gate_eligible_measured_observation"]
                else:
                    codes = [f"exposure_{id_kind[:-3]}_not_observed"]
                id_statuses.append({
                    "id_kind": id_kind,
                    "id": identifier,
                    "status": "not_assessed",
                    "record_kind": entry["provenance"]["record_kind"],
                    "json_pointer": f"/evidence_ledger/{ledger_key}",
                    "native_blocking_codes": [],
                    "native_blocking_reasons": [],
                    "native_status_reason": None,
                    **coverage_fields("not_assessed", False, codes, "not_assessed"),
                })
        id_statuses.sort(key=lambda item: (item["id_kind"], item["id"], item["json_pointer"]))
        all_unit_ids.update(unit_ids)
        all_assay_ids.update(assay_ids)
        all_analyte_ids.update(analyte_ids)
        all_matrix_ids.update(matrix_ids)
        identifiers = {
            "region_ids": [], "locus_ids": [], "axis_ids": [], "feature_ids": [],
            "cell_type_ids": [], "perturbation_ids": [], "endpoint_ids": [],
            "outcome_ids": [], "organ_ids": [], "analyte_ids": analyte_ids,
            "matrix_ids": matrix_ids, "unit_ids": unit_ids, "assay_ids": assay_ids,
        }
        domains.append(_empirical_domain(domain, report["evidence_gates"][domain], identifiers, id_statuses, snapshot))
    domains.sort(key=lambda item: item["domain"])
    result = _base_source(
        source_id,
        ORGANISMAL_EXPOSURE_EMPIRICAL_SCHEMA,
        "analysis_kind",
        ORGANISMAL_EXPOSURE_EMPIRICAL_ANALYSIS_KIND,
        pin,
        scope_id,
    )
    result.update({
        "dataset_id": report["dataset_id"],
        "species_id": report["species_id"],
        "model_class": report["model_class"],
        "time_unit": report["time_unit"],
        "native_scope": copy.deepcopy(report["scope"]),
        "native_intervention": copy.deepcopy(report["intervention"]),
        "native_administration_route": copy.deepcopy(report["administration_route"]),
        "target_site": copy.deepcopy(report["target_site"]),
        "dataset_provenance": copy.deepcopy(provenance),
        "parameterization_status": report["research_completeness"]["evidence_status"],
        "native_research_completeness": copy.deepcopy(report["research_completeness"]),
        "native_input_summary": copy.deepcopy(report["input_summary"]),
        "native_resource_usage": copy.deepcopy(report["resource_usage"]),
        "native_source_pk_summaries": copy.deepcopy(report["source_pk_summaries"]),
        "native_independent_units": copy.deepcopy(report["independent_units"]),
        "native_arms": copy.deepcopy(report["arms"]),
        "native_analytes": copy.deepcopy(report["analytes"]),
        "native_matrices": copy.deepcopy(report["matrices"]),
        "native_requirements": copy.deepcopy(report["requirements"]),
        "native_assays": copy.deepcopy(report["assays"]),
        "native_qc_records": copy.deepcopy(report["qc_records"]),
        "native_identifier_inventory": {
            "scenario_ids": [], "clone_ids": [], "region_ids": [], "required_region_ids": [],
            "locus_ids": [], "axis_ids": [], "series_ids": [], "feature_ids": [],
            "cell_type_ids": [], "perturbation_ids": [], "endpoint_ids": [],
            "outcome_ids": [], "organ_ids": [],
            "analyte_ids": sorted(item["analyte_id"] for item in report["analytes"]),
            "matrix_ids": sorted(item["matrix_id"] for item in report["matrices"]), "unit_ids": sorted(all_unit_ids),
            "assay_ids": sorted(all_assay_ids),
        },
        "native_comparison_direction": "independent_unit_native_organismal_exposure_accounting_no_pk_or_cross_scope_inference",
        "native_comparison_basis": "Per-domain, per-arm, per-independent-unit exact native dose/time, analyte, matrix, assay, QC, schedule, recovery, persistence, and release accounting; source PK summaries are inventory only and no numerical pooling or exposure-response inference occurs.",
        "native_state_semantics": "Administered dose, whole-organism exposure, target-site exposure, off-target biodistribution, persistence/clearance observations, and excretion/shedding/environmental release remain separate native states; positive findings imply neither safety nor harm and bounds are not zero or absence.",
        "native_domains": domains,
        "native_claim_gates": copy.deepcopy(report["biological_and_clinical_claim_gates"]),
        "native_readiness": {**copy.deepcopy(report["readiness"]), **copy.deepcopy(report["inference_boundaries"])},
        "native_inference_boundaries": copy.deepcopy(report["inference_boundaries"]),
        "native_nonclaims": copy.deepcopy(report["nonclaims"]),
        "native_limitations": _string_array(
            [report["limitations"], *report["method_limitations"]],
            f"source {source_id}.limitations",
            maximum_items=64,
        ),
    })
    return result


def _adapt_immune_pathology_empirical(source_id: str, document: Mapping[str, Any], pin: Mapping[str, Any], scope_id: str) -> dict[str, Any]:
    """Privately revalidate and retain exact native immune-pathology occurrences."""
    if document.get("scope_id") != scope_id:
        raise ValueError(f"source {source_id} scope_id does not match its declared request scope label")
    if (
        document.get("analysis_kind") != IMMUNE_PATHOLOGY_EMPIRICAL_ANALYSIS_KIND
        or document.get("research_only") is not True
        or document.get("scope_provenance") != "declared_unverified"
        or document.get("scope_authenticated") is not False
        or document.get("biological_validation_status") != "not_established_by_this_tool"
    ):
        raise ValueError(f"source {source_id} has inconsistent immune-pathology empirical identity")
    report = _validate_immune_pathology_empirical_report(document, source_id=source_id)
    arms = {item["arm_id"]: item for item in report["arms"]}
    assays = {item["assay_id"]: item for item in report["assays"]}
    requirements_by_id = {item["requirement_id"]: item for item in report["requirements"]}
    inventory_by_domain: dict[str, dict[str, set[str]]] = {}
    domains = []

    def coverage_fields(native_status: str, eligible: bool, codes: Sequence[str]) -> dict[str, Any]:
        if eligible and native_status in _NATIVE_MEASURED_IDENTIFIER_STATUSES:
            coverage_status = "measured_complete"
        elif native_status == "synthetic_declared":
            coverage_status = "synthetic"
        elif native_status == "inferred_only":
            coverage_status = "inferred"
        elif native_status == "not_assessed":
            coverage_status = "not_assessed"
        else:
            coverage_status = "insufficient"
        return _coverage_eligibility_fields(native_status, eligible, codes, coverage_status)

    for ledger_key, domain in IMMUNE_PATHOLOGY_EMPIRICAL_DOMAINS.items():
        entry = report["evidence_ledger"][ledger_key]
        domain_requirements = [item for item in report["requirements"] if item["domain"] == domain]
        domain_observations = [item for item in report["observations"] if item["domain"] == domain]
        domain_assessments = [item for item in report["observation_assessments"] if item["domain"] == domain]
        domain_qc_assessments = [
            item for item in report["qc_assessments"] if assays[item["assay_id"]]["domain"] == domain
        ]
        qc_only_assay_ids = {item["assay_id"] for item in domain_qc_assessments}
        selected_arm_ids = entry["treated_arm_ids"] + entry["comparator_arm_ids"]
        identifiers: dict[str, set[str]] = {
            "region_ids": set(),
            "locus_ids": set(),
            "axis_ids": set(),
            "antigen_ids": set(),
            "matrix_ids": set(),
            "cell_type_ids": set(),
            "endpoint_ids": set(),
            "outcome_ids": set(),
            "organ_ids": set(),
            "unit_ids": {
                unit_id for arm_id in selected_arm_ids for unit_id in arms[arm_id]["unit_ids"]
            },
            "assay_ids": {item["assay_id"] for item in report["assays"] if item["domain"] == domain},
        }
        requirement_fields = {
            "antigen_ids": "antigen_id",
            "matrix_ids": "matrix_id",
            "cell_type_ids": "cell_type",
            "endpoint_ids": "requirement_id",
            "outcome_ids": "outcome_kind",
            "organ_ids": "organ_id",
        }
        for requirement in domain_requirements:
            for kind, field in requirement_fields.items():
                if requirement[field] is not None:
                    identifiers[kind].add(requirement[field])
        identifiers["unit_ids"].update(item["unit_id"] for item in domain_assessments)
        identifiers["assay_ids"].update(item["assay_id"] for item in domain_observations)
        inventory_by_domain[domain] = identifiers
        id_statuses: list[dict[str, Any]] = []
        covered: set[tuple[str, str]] = set()
        for index, assessment in enumerate(report["observation_assessments"]):
            if assessment["domain"] != domain:
                continue
            requirement = requirements_by_id[assessment["requirement_id"]]
            occurrence_identifiers = (
                ("antigen_id", assessment["antigen_id"]),
                ("matrix_id", assessment["matrix_id"]),
                ("cell_type_id", assessment["cell_type"]),
                ("endpoint_id", assessment["requirement_id"]),
                ("outcome_id", requirement["outcome_kind"]),
                ("organ_id", assessment["organ_id"]),
                ("unit_id", assessment["unit_id"]),
                ("assay_id", assessment["assay_id"]),
            )
            native_status = assessment["empirical_status"]
            eligible = native_status in _NATIVE_MEASURED_IDENTIFIER_STATUSES
            if native_status == "not_selected":
                codes = ["immune_occurrence_not_selected"]
            elif native_status == "not_assessed":
                codes = ["immune_occurrence_not_assessed"]
            elif eligible:
                codes = []
            else:
                codes = ["immune_occurrence_not_measured"]
            for id_kind, identifier in occurrence_identifiers:
                if identifier is None:
                    continue
                id_statuses.append({
                    "id_kind": id_kind,
                    "id": identifier,
                    "status": native_status,
                    "record_kind": assessment["record_kind"],
                    "json_pointer": f"/observation_assessments/{index}/empirical_status",
                    "native_blocking_codes": copy.deepcopy(assessment["blocking_codes"]),
                    "native_blocking_reasons": copy.deepcopy(assessment["blocking_reasons"]),
                    "native_status_reason": assessment["status_reason"],
                    **coverage_fields(native_status, eligible, codes),
                })
                covered.add((id_kind, identifier))
        for id_kind, values in identifiers.items():
            singular = id_kind[:-1]
            for identifier in sorted(values):
                if (singular, identifier) in covered:
                    continue
                if id_kind == "assay_ids":
                    codes = [
                        "assay_qc_only_not_measurement" if identifier in qc_only_assay_ids
                        else "assay_no_measurement_observation"
                    ]
                elif id_kind == "unit_ids":
                    codes = ["unit_no_gate_eligible_measured_observation"]
                else:
                    codes = [f"immune_{singular}_not_observed"]
                id_statuses.append({
                    "id_kind": singular,
                    "id": identifier,
                    "status": "not_assessed",
                    "record_kind": entry["provenance"]["record_kind"],
                    "json_pointer": f"/evidence_ledger/{ledger_key}",
                    "native_blocking_codes": [],
                    "native_blocking_reasons": [],
                    "native_status_reason": None,
                    **coverage_fields("not_assessed", False, codes),
                })
        id_statuses.sort(key=lambda item: (item["id_kind"], item["id"], item["json_pointer"]))
        snapshot = {
            "summary": copy.deepcopy(report["domain_summaries"][domain]),
            "native_observations": copy.deepcopy(domain_observations),
            "native_observation_assessments": copy.deepcopy(domain_assessments),
            "native_qc_assessments": copy.deepcopy(domain_qc_assessments),
            "native_requirements": copy.deepcopy(domain_requirements),
            "native_evidence_ledger": copy.deepcopy(entry),
        }
        domains.append(_empirical_domain(
            domain,
            report["evidence_gates"][domain],
            {kind: sorted(values) for kind, values in identifiers.items()},
            id_statuses,
            snapshot,
        ))
    domains.sort(key=lambda item: item["domain"])
    native_inventory = {
        kind: sorted(set().union(*(values[kind] for values in inventory_by_domain.values())))
        for kind in (
            "antigen_ids", "matrix_ids", "cell_type_ids", "endpoint_ids", "outcome_ids",
            "organ_ids", "unit_ids", "assay_ids",
        )
    }
    result = _base_source(
        source_id,
        IMMUNE_PATHOLOGY_EMPIRICAL_SCHEMA,
        "analysis_kind",
        IMMUNE_PATHOLOGY_EMPIRICAL_ANALYSIS_KIND,
        pin,
        scope_id,
    )
    result.update({
        "dataset_id": report["dataset_id"],
        "species_id": report["species_id"],
        "model_class": report["model_class"],
        "time_unit": report["time_unit"],
        "native_scope": copy.deepcopy(report["scope"]),
        "native_research_scope": copy.deepcopy(report["research_scope"]),
        "native_regimen": copy.deepcopy(report["regimen"]),
        "native_intervention": copy.deepcopy(report["intervention"]),
        "native_administration_route": copy.deepcopy(report["administration_route"]),
        "target_site": copy.deepcopy(report["target_site"]),
        "dataset_provenance": copy.deepcopy(report["dataset_provenance"]),
        "parameterization_status": report["research_completeness"]["evidence_status"],
        "native_research_completeness": copy.deepcopy(report["research_completeness"]),
        "native_input_summary": copy.deepcopy(report["input_summary"]),
        "native_resource_usage": copy.deepcopy(report["resource_usage"]),
        "native_strata": copy.deepcopy(report["strata"]),
        "native_independent_units": copy.deepcopy(report["independent_units"]),
        "native_arms": copy.deepcopy(report["arms"]),
        "native_antigens": copy.deepcopy(report["antigens"]),
        "native_matrices": copy.deepcopy(report["matrices"]),
        "native_requirements": copy.deepcopy(report["requirements"]),
        "native_assays": copy.deepcopy(report["assays"]),
        "native_qc_records": copy.deepcopy(report["qc_records"]),
        "native_administration_records": copy.deepcopy(report["administration_records"]),
        "native_administration_assessments": copy.deepcopy(report["administration_assessments"]),
        "native_identifier_inventory": native_inventory,
        "native_comparison_direction": "independent_unit_native_immune_pathology_occurrence_accounting_no_cross_scope_or_survivor_stitching",
        "native_comparison_basis": "Per-domain, per-arm, per-stratum, per-independent-unit exact native antigen/matrix/cell/endpoint/outcome/organ/assay/QC/schedule, pathology/adjudication, cohort/common-completer, resolution, and rechallenge accounting; no technical-artifact n or cross-occurrence assembly.",
        "native_state_semantics": "Acute reactogenicity, humoral and cellular/graft immunity, hematologic/lymphoid injury, immune-mediated organ pathology, and post-cessation resolution/rechallenge remain separate native states; positive and negative findings imply neither safety nor harm.",
        "native_domains": domains,
        "native_claim_gates": copy.deepcopy(report["biological_and_clinical_claim_gates"]),
        "native_readiness": {**copy.deepcopy(report["readiness"]), **copy.deepcopy(report["inference_boundaries"])},
        "native_inference_boundaries": copy.deepcopy(report["inference_boundaries"]),
        "native_nonclaims": copy.deepcopy(report["nonclaims"]),
        "native_limitations": _string_array(
            [report["limitations"], *report["method_limitations"]],
            f"source {source_id}.limitations",
            maximum_items=64,
        ),
    })
    return result


def _adapt_reproductive_developmental_empirical(source_id: str, document: Mapping[str, Any], pin: Mapping[str, Any], scope_id: str) -> dict[str, Any]:
    """Privately revalidate exact native reproductive occurrences and typed registries."""
    if document.get("scope_id") != scope_id:
        raise ValueError(f"source {source_id} scope_id does not match its declared request scope label")
    if (
        document.get("analysis_kind") != REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_ANALYSIS_KIND
        or document.get("research_only") is not True
        or document.get("scope_provenance") != "declared_unverified"
        or document.get("scope_authenticated") is not False
        or document.get("biological_validation_status") != "not_established_by_this_tool"
    ):
        raise ValueError(f"source {source_id} has inconsistent reproductive/developmental empirical identity")
    report = _validate_reproductive_developmental_empirical_report(document, source_id=source_id)
    assays = {item["assay_id"]: item for item in report["assays"]}
    subject_specs = {
        "parent": ("parents", "parent_id", "parent_ids"),
        "mating": ("matings", "mating_id", "mating_ids"),
        "pregnancy": ("pregnancies", "pregnancy_id", "pregnancy_ids"),
        "birth_cohort": ("birth_cohorts", "birth_cohort_id", "birth_cohort_ids"),
        "conceptus": ("conceptuses", "conceptus_id", "conceptus_ids"),
        "support_episode": ("support_episodes", "support_episode_id", "support_episode_ids"),
        "offspring": ("offspring", "offspring_id", "offspring_ids"),
        "stage_transition": ("stage_transitions", "transition_id", None),
    }
    domain_subject_kinds = {
        EMPIRICAL_REPRODUCTIVE_D1: ("parent",),
        EMPIRICAL_REPRODUCTIVE_D2: ("conceptus",),
        EMPIRICAL_REPRODUCTIVE_D3: ("mating", "pregnancy"),
        EMPIRICAL_REPRODUCTIVE_D4: ("support_episode",),
        EMPIRICAL_REPRODUCTIVE_D5: ("stage_transition",),
        EMPIRICAL_REPRODUCTIVE_D6: ("birth_cohort", "conceptus"),
        EMPIRICAL_REPRODUCTIVE_D7: ("offspring",),
        EMPIRICAL_REPRODUCTIVE_D8: ("mating", "pregnancy", "birth_cohort", "offspring"),
    }
    subject_pointers = {
        kind: {
            item[id_field]: f"/{registry}/{index}/{id_field}"
            for index, item in enumerate(report[registry])
        }
        for kind, (registry, id_field, _selector) in subject_specs.items()
    }
    subject_unit_pointers = {
        kind: {
            item[id_field]: f"/{registry}/{index}"
            for index, item in enumerate(report[registry])
        }
        for kind, (registry, id_field, _selector) in subject_specs.items()
    }
    generation_pointers = {
        item["generation_id"]: f"/generations/{index}/generation_id"
        for index, item in enumerate(report["generations"])
    }
    requirement_pointers = {
        item["requirement_id"]: f"/requirements/{index}/requirement_id"
        for index, item in enumerate(report["requirements"])
    }
    assay_pointers = {
        item["assay_id"]: f"/assays/{index}/assay_id"
        for index, item in enumerate(report["assays"])
    }
    inventory_by_domain: dict[str, dict[str, set[str]]] = {}
    domains = []

    def coverage_fields(native_status: str, eligible: bool, codes: Sequence[str]) -> dict[str, Any]:
        if eligible and native_status in _NATIVE_MEASURED_IDENTIFIER_STATUSES:
            coverage_status = "measured_complete"
        elif native_status == "synthetic_declared":
            coverage_status = "synthetic"
        elif native_status == "inferred_only":
            coverage_status = "inferred"
        elif native_status == "not_assessed":
            coverage_status = "not_assessed"
        else:
            coverage_status = "insufficient"
        return _coverage_eligibility_fields(native_status, eligible, codes, coverage_status)

    for ledger_key, domain in REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_DOMAINS.items():
        entry = report["evidence_ledger"][ledger_key]
        summary = report["domain_summaries"][domain]
        domain_requirements = [item for item in report["requirements"] if item["domain"] == domain]
        domain_observations = [item for item in report["observations"] if item["domain"] == domain]
        domain_assessments = [item for item in report["observation_assessments"] if item["domain"] == domain]
        domain_qc_assessments = [
            item for item in report["qc_assessments"] if assays[item["assay_id"]]["domain"] == domain
        ]
        qc_only_assay_ids = {item["assay_id"] for item in domain_qc_assessments}
        identifiers: dict[str, set[str]] = {
            "region_ids": set(), "locus_ids": set(), "axis_ids": set(),
            **{kind: set() for kind in REPRODUCTIVE_SELECTOR_KINDS},
        }
        identifiers["generation_ids"].update(generation_pointers)
        identifiers["endpoint_ids"].update(item["requirement_id"] for item in domain_requirements)
        identifiers["assay_ids"].update(item["assay_id"] for item in report["assays"] if item["domain"] == domain)
        for subject_kind in domain_subject_kinds[domain]:
            registry, id_field, selector = subject_specs[subject_kind]
            subject_ids = {item[id_field] for item in report[registry]}
            if selector is not None:
                identifiers[selector].update(subject_ids)
            identifiers["unit_ids"].update(subject_ids)
        inventory_by_domain[domain] = identifiers
        requirement_time_rows = {
            (row["requirement_id"], row["subject_id"], row["time"]): row
            for row in summary["requirement_time_accounting"]
        }
        id_statuses: list[dict[str, Any]] = []
        covered: set[tuple[str, str]] = set()
        for index, assessment in enumerate(report["observation_assessments"]):
            if assessment["domain"] != domain:
                continue
            subject_kind = assessment["subject_kind"]
            selector = subject_specs[subject_kind][2]
            occurrence_identifiers = [
                ("generation_id", assessment["generation_id"]),
                ("endpoint_id", assessment["requirement_id"]),
                ("unit_id", assessment["subject_id"]),
                ("assay_id", assessment["assay_id"]),
            ]
            if selector is not None:
                occurrence_identifiers.insert(0, (selector[:-1], assessment["subject_id"]))
            native_status = assessment["empirical_status"]
            requirement_time = requirement_time_rows.get((
                assessment["requirement_id"], assessment["subject_id"], assessment["scheduled_time"],
            ))
            gate_selected = requirement_time is not None
            native_eligible = gate_selected and assessment["subject_id"] in requirement_time["measured_provenance_eligible_subject_ids"]
            eligible = native_status in _NATIVE_MEASURED_IDENTIFIER_STATUSES and native_eligible
            if not gate_selected:
                codes = ["reproductive_requirement_time_not_gate_selected"]
                if native_status not in _NATIVE_MEASURED_IDENTIFIER_STATUSES:
                    codes.append("reproductive_occurrence_not_measured")
            elif native_status == "not_assessed":
                codes = ["reproductive_occurrence_not_assessed"]
            elif native_status not in _NATIVE_MEASURED_IDENTIFIER_STATUSES or not native_eligible:
                codes = ["reproductive_occurrence_not_measured"]
            else:
                codes = []
            for id_kind, identifier in occurrence_identifiers:
                id_statuses.append({
                    "id_kind": id_kind,
                    "id": identifier,
                    "status": native_status,
                    "record_kind": assessment["record_kind"],
                    "json_pointer": f"/observation_assessments/{index}/empirical_status",
                    "native_blocking_codes": copy.deepcopy(assessment["blocking_codes"]),
                    "native_blocking_reasons": copy.deepcopy(assessment["blocking_reasons"]),
                    "native_status_reason": assessment["status_reason"],
                    **coverage_fields(native_status, eligible, codes),
                })
                covered.add((id_kind, identifier))
        backfill_pointers = {
            "generation_id": generation_pointers,
            "endpoint_id": requirement_pointers,
            "assay_id": assay_pointers,
        }
        for subject_kind, (_registry, _id_field, selector) in subject_specs.items():
            if selector is not None:
                backfill_pointers[selector[:-1]] = subject_pointers[subject_kind]
            backfill_pointers[f"unit_id:{subject_kind}"] = subject_unit_pointers[subject_kind]
        for id_kind in REPRODUCTIVE_SELECTOR_KINDS:
            singular = id_kind[:-1]
            for identifier in sorted(identifiers[id_kind]):
                if (singular, identifier) in covered:
                    continue
                if singular == "assay_id":
                    pointer = assay_pointers[identifier]
                    codes = [
                        "assay_qc_only_not_measurement" if identifier in qc_only_assay_ids
                        else "assay_no_measurement_observation"
                    ]
                elif singular == "unit_id":
                    pointer = next(
                        pointers[identifier]
                        for kind, pointers in backfill_pointers.items()
                        if kind.startswith("unit_id:") and identifier in pointers
                    )
                    codes = ["reproductive_unit_id_not_observed"]
                else:
                    pointer = backfill_pointers[singular][identifier]
                    codes = [f"reproductive_{singular}_not_observed"]
                id_statuses.append({
                    "id_kind": singular,
                    "id": identifier,
                    "status": "not_assessed",
                    "record_kind": entry["provenance"]["record_kind"],
                    "json_pointer": pointer,
                    "native_blocking_codes": [],
                    "native_blocking_reasons": [],
                    "native_status_reason": None,
                    **coverage_fields("not_assessed", False, codes),
                })
        id_statuses.sort(key=lambda item: (item["id_kind"], item["id"], item["json_pointer"]))
        snapshot = {
            "summary": copy.deepcopy(summary),
            "native_observations": copy.deepcopy(domain_observations),
            "native_observation_assessments": copy.deepcopy(domain_assessments),
            "native_qc_assessments": copy.deepcopy(domain_qc_assessments),
            "native_requirements": copy.deepcopy(domain_requirements),
            "native_evidence_ledger": copy.deepcopy(entry),
            "native_stage_transitions": copy.deepcopy(report["stage_transitions"]) if domain == EMPIRICAL_REPRODUCTIVE_D5 else [],
            "native_stage_transition_accounting": copy.deepcopy(report["stage_transition_accounting"]) if domain == EMPIRICAL_REPRODUCTIVE_D5 else [],
        }
        domain_record = _empirical_domain(
            domain,
            report["evidence_gates"][domain],
            {kind: sorted(values) for kind, values in identifiers.items()},
            id_statuses,
            snapshot,
        )
        domain_record["native_selector_occurrence_count"] = len(domain_assessments)
        domain_record["native_selector_status_count"] = len(id_statuses)
        domains.append(domain_record)
    domains.sort(key=lambda item: item["domain"])
    native_inventory = {
        kind: sorted(set().union(*(values[kind] for values in inventory_by_domain.values())))
        for kind in REPRODUCTIVE_SELECTOR_KINDS
    }
    result = _base_source(
        source_id,
        REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_SCHEMA,
        "analysis_kind",
        REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_ANALYSIS_KIND,
        pin,
        scope_id,
    )
    result.update({
        "dataset_id": report["dataset_id"],
        "species_id": report["species_id"],
        "model_class": report["model_class"],
        "time_unit": report["time_unit"],
        "native_scope": copy.deepcopy(report["scope"]),
        "native_support_context": copy.deepcopy(report["support_context"]),
        "native_research_scope": copy.deepcopy(report["research_scope"]),
        "native_intervention": copy.deepcopy(report["intervention"]),
        "native_administration_route": copy.deepcopy(report["administration_route"]),
        "native_target": copy.deepcopy(report["target"]),
        "dataset_provenance": copy.deepcopy(report["dataset_provenance"]),
        "parameterization_status": report["research_completeness"]["evidence_status"],
        "native_research_completeness": copy.deepcopy(report["research_completeness"]),
        "native_input_summary": copy.deepcopy(report["input_summary"]),
        "native_resource_usage": copy.deepcopy(report["resource_usage"]),
        "native_strata": copy.deepcopy(report["strata"]),
        "native_arms": copy.deepcopy(report["arms"]),
        "native_formulations": copy.deepcopy(report["formulations"]),
        "native_assignment_clusters": copy.deepcopy(report["assignment_clusters"]),
        "native_parents": copy.deepcopy(report["parents"]),
        "native_matings": copy.deepcopy(report["matings"]),
        "native_pregnancies": copy.deepcopy(report["pregnancies"]),
        "native_birth_cohorts": copy.deepcopy(report["birth_cohorts"]),
        "native_conceptuses": copy.deepcopy(report["conceptuses"]),
        "native_support_episodes": copy.deepcopy(report["support_episodes"]),
        "native_offspring": copy.deepcopy(report["offspring"]),
        "native_generations": copy.deepcopy(report["generations"]),
        "native_lineage_links": copy.deepcopy(report["lineage_links"]),
        "native_stage_transitions": copy.deepcopy(report["stage_transitions"]),
        "native_stage_transition_accounting": copy.deepcopy(report["stage_transition_accounting"]),
        "native_requirements": copy.deepcopy(report["requirements"]),
        "native_assays": copy.deepcopy(report["assays"]),
        "native_qc_records": copy.deepcopy(report["qc_records"]),
        "native_observations": copy.deepcopy(report["observations"]),
        "native_observation_assessments": copy.deepcopy(report["observation_assessments"]),
        "native_qc_assessments": copy.deepcopy(report["qc_assessments"]),
        "native_identifier_inventory": native_inventory,
        "native_comparison_direction": "typed_native_reproductive_developmental_occurrence_accounting_no_cross_generation_or_support_stitching",
        "native_comparison_basis": "Per-domain, per-arm, per-stratum, per-generation, per-support-context, per-typed-subject exact native requirement/time, assay/QC, lineage, transition, birth, development, and multigenerational accounting; assignment, litter, device, and culture clusters are never selector units.",
        "native_state_semantics": "Parental fertility, germline lineage, mating/pregnancy, ex-utero support, developmental attrition, birth/litter outcomes, offspring development, and multigenerational reproduction remain separate native states; positive, negative, zero, and bounded findings imply neither safety nor harm.",
        "native_domains": domains,
        "native_claim_gates": copy.deepcopy(report["biological_and_clinical_claim_gates"]),
        "native_readiness": {**copy.deepcopy(report["readiness"]), **copy.deepcopy(report["inference_boundaries"])},
        "native_inference_boundaries": copy.deepcopy(report["inference_boundaries"]),
        "native_nonclaims": copy.deepcopy(report["nonclaims"]),
        "native_limitations": _string_array(
            [report["limitations"], *report["method_limitations"]],
            f"source {source_id}.limitations",
            maximum_items=64,
        ),
    })
    return result


def _adapt_plant_regeneration_generational_empirical(
    source_id: str,
    document: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
) -> dict[str, Any]:
    """Privately revalidate and retain exact native plant observation occurrences."""
    if document.get("scope_id") != scope_id:
        raise ValueError(f"source {source_id} scope_id does not match its declared request scope label")
    if (
        document.get("analysis_kind") != PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_ANALYSIS_KIND
        or document.get("research_only") is not True
        or document.get("scope_provenance") != "declared_unverified"
        or document.get("scope_authenticated") is not False
        or document.get("biological_validation_status") != "not_established_by_this_tool"
    ):
        raise ValueError(f"source {source_id} has inconsistent plant regeneration/generational empirical identity")
    report = _validate_plant_regeneration_generational_empirical_report(document, source_id=source_id)
    scope_fields = (
        "arm_id", "species_id", "genotype_id", "environment_id", "protocol_id",
        "sexual_generation_index", "clonal_cycle_index", "apomictic_cycle_index", "reproductive_mode",
    )
    subject_specs = {
        "donor": ("donors", "donor_id", "donor_ids"),
        "explant": ("explants", "explant_id", "explant_ids"),
        "culture": ("cultures", "culture_id", "culture_ids"),
        "vessel_run": ("vessel_runs", "vessel_run_id", None),
        "regeneration_event": ("regeneration_events", "regeneration_event_id", None),
        "mosaic_sector": ("mosaic_sectors", "mosaic_sector_id", None),
        "t0_plant": ("t0_plants", "t0_plant_id", None),
        "founding_line": ("founding_lines", "founding_line_id", "founder_ids"),
        "ramet": ("ramets", "ramet_id", "propagule_ids"),
        "propagation_cycle": ("propagation_cycles", "propagation_cycle_id", None),
        "cross": ("crosses", "cross_id", "cross_ids"),
        "seed_lot": ("seed_lots", "seed_lot_id", "seed_ids"),
        "progeny_line": ("progeny_lines", "progeny_line_id", "lineage_ids"),
    }
    subjects: dict[str, tuple[str, Mapping[str, Any], str, str]] = {}
    for kind, (registry, id_field, _selector) in subject_specs.items():
        for index, item in enumerate(report[registry]):
            subjects[item[id_field]] = (
                kind,
                item,
                f"/{registry}/{index}",
                f"/{registry}/{index}/{id_field}",
            )
    for index, item in enumerate(report["transitions"]):
        subjects[item["transition_id"]] = (
            "transition",
            item,
            f"/transitions/{index}",
            f"/transitions/{index}/transition_id",
        )
    observations = {item["observation_id"]: item for item in report["observations"]}
    observation_pointers = {
        item["observation_id"]: f"/observations/{index}/observation_id"
        for index, item in enumerate(report["observations"])
    }
    requirements = {item["requirement_id"]: item for item in report["requirements"]}
    requirement_pointers = {
        item["requirement_id"]: f"/requirements/{index}/requirement_id"
        for index, item in enumerate(report["requirements"])
    }
    requirement_scope_pointers = {
        item["requirement_id"]: {
            field: f"/requirements/{index}/{field}"
            for field in ("sexual_generation_index", "clonal_cycle_index", "apomictic_cycle_index")
        }
        for index, item in enumerate(report["requirements"])
    }
    assays = {item["assay_id"]: item for item in report["assays"]}
    assay_pointers = {
        item["assay_id"]: f"/assays/{index}/assay_id"
        for index, item in enumerate(report["assays"])
    }
    qc_pointers = {
        item["qc_id"]: f"/qc_records/{index}/qc_id"
        for index, item in enumerate(report["qc_records"])
    }
    qc_by_assay: dict[str, list[Mapping[str, Any]]] = {}
    for item in report["qc_assessments"]:
        qc_by_assay.setdefault(item["assay_id"], []).append(item)
    cluster_pointers = {
        item["cluster_id"]: f"/assignment_clusters/{index}/cluster_id"
        for index, item in enumerate(report["assignment_clusters"])
    }
    inventory_by_domain: dict[str, dict[str, set[str]]] = {}
    domains = []

    def generation_identity(item: Mapping[str, Any]) -> str:
        index = item["sexual_generation_index"] if item["reproductive_mode"] == "sexual" else item["apomictic_cycle_index"]
        return str(index)

    def coverage_fields(native_status: str, eligible: bool, codes: Sequence[str]) -> dict[str, Any]:
        if eligible and native_status in _NATIVE_MEASURED_IDENTIFIER_STATUSES:
            coverage_status = "measured_complete"
        elif native_status == "synthetic_declared":
            coverage_status = "synthetic"
        elif native_status == "inferred_only":
            coverage_status = "inferred"
        elif native_status == "not_assessed":
            coverage_status = "not_assessed"
        else:
            coverage_status = "insufficient"
        return _coverage_eligibility_fields(native_status, eligible, codes, coverage_status)

    for ledger_key, domain in PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_DOMAINS.items():
        entry = report["evidence_ledger"][ledger_key]
        summary = report["domain_summaries"][domain]
        domain_requirements = [item for item in report["requirements"] if item["domain"] == domain]
        domain_observations = [item for item in report["observations"] if item["domain"] == domain]
        domain_assessments = [item for item in report["observation_assessments"] if item["domain"] == domain]
        domain_qc_assessments = [item for item in report["qc_assessments"] if assays[item["assay_id"]]["domain"] == domain]
        qc_only_assay_ids = {item["assay_id"] for item in domain_qc_assessments}
        identifiers: dict[str, set[str]] = {
            "region_ids": set(), "locus_ids": set(), "axis_ids": set(),
            **{kind: set() for kind in PLANT_SELECTOR_KINDS},
        }
        backfill_pointers: dict[str, dict[str, str]] = {kind: {} for kind in PLANT_SELECTOR_KINDS}
        requirement_scopes = {
            (item["subject_kind"], tuple(item[field] for field in scope_fields))
            for item in domain_requirements
        }
        for requirement in domain_requirements:
            requirement_id = requirement["requirement_id"]
            identifiers["endpoint_ids"].add(requirement_id)
            backfill_pointers["endpoint_ids"][requirement_id] = requirement_pointers[requirement_id]
            generation = generation_identity(requirement)
            identifiers["generation_ids"].add(generation)
            generation_field = (
                "sexual_generation_index" if requirement["reproductive_mode"] == "sexual" else "apomictic_cycle_index"
            )
            generation_pointer = requirement_scope_pointers[requirement_id][generation_field]
            backfill_pointers["generation_ids"].setdefault(generation, generation_pointer)
            cycle = str(requirement["clonal_cycle_index"])
            identifiers["clonal_cycle_ids"].add(cycle)
            cycle_pointer = requirement_scope_pointers[requirement_id]["clonal_cycle_index"]
            backfill_pointers["clonal_cycle_ids"].setdefault(cycle, cycle_pointer)
        for assay in report["assays"]:
            if assay["domain"] != domain:
                continue
            identifiers["assay_ids"].add(assay["assay_id"])
            backfill_pointers["assay_ids"][assay["assay_id"]] = assay_pointers[assay["assay_id"]]
        for qc in domain_qc_assessments:
            identifiers["qc_ids"].add(qc["qc_id"])
            backfill_pointers["qc_ids"][qc["qc_id"]] = qc_pointers[qc["qc_id"]]
        for subject_id, (kind, _subject, _pointer, id_pointer) in subjects.items():
            if kind == "transition":
                continue
            subject = subjects[subject_id][1]
            if (kind, tuple(subject[field] for field in scope_fields)) not in requirement_scopes:
                continue
            identifiers["unit_ids"].add(subject_id)
            backfill_pointers["unit_ids"].setdefault(subject_id, id_pointer)
            selector = subject_specs[kind][2]
            if selector is not None:
                identifiers[selector].add(subject_id)
                backfill_pointers[selector].setdefault(subject_id, id_pointer)
            cluster_id = subject["assignment_cluster_id"]
            identifiers["assignment_cluster_ids"].add(cluster_id)
            backfill_pointers["assignment_cluster_ids"].setdefault(cluster_id, cluster_pointers[cluster_id])
        inventory_by_domain[domain] = identifiers
        requirement_time_rows = {
            (row["requirement_id"], row["subject_id"], row["time"]): row
            for row in summary["requirement_time_accounting"]
        }
        id_statuses: list[dict[str, Any]] = []
        covered: set[tuple[str, str]] = set()
        for index, assessment in enumerate(report["observation_assessments"]):
            if assessment["domain"] != domain:
                continue
            observation = observations[assessment["observation_id"]]
            requirement = requirements[assessment["requirement_id"]]
            assay = assays[assessment["assay_id"]]
            kind, subject, subject_pointer, _id_pointer = subjects[assessment["subject_id"]]
            occurrence_identifiers = [
                ("assignment_cluster_id", assessment["assignment_cluster_id"]),
                ("generation_id", generation_identity(assessment)),
                ("clonal_cycle_id", str(assessment["clonal_cycle_index"])),
                ("endpoint_id", assessment["requirement_id"]),
                ("assay_id", assessment["assay_id"]),
            ]
            selector = subject_specs.get(kind, (None, None, None))[2]
            if selector is not None:
                occurrence_identifiers.append((selector[:-1], assessment["subject_id"]))
            if kind != "transition":
                occurrence_identifiers.append(("unit_id", assessment["subject_id"]))
            occurrence_identifiers.extend(("qc_id", qc["qc_id"]) for qc in qc_by_assay.get(assessment["assay_id"], ()))
            detection = assessment["detection_status"]
            if observation["status"] != "measured":
                native_status = observation["status"]
            elif detection in ("below_lod", "below_loq"):
                native_status = "measured_bound_declared"
            elif detection == "observed_zero":
                native_status = "measured_observed_zero_declared"
            elif detection == "negative":
                native_status = "measured_negative_declared"
            elif assessment["record_kind"] == "synthetic":
                native_status = "synthetic_declared"
            elif assessment["record_kind"] in ("derived", "model", "qc_only"):
                native_status = "inferred_only"
            elif assessment["empirical_status"] == "eligible_direct_measured":
                native_status = "measured_declared"
            else:
                native_status = "insufficient"
            requirement_time = requirement_time_rows.get((
                assessment["requirement_id"], assessment["subject_id"], assessment["scheduled_time"],
            ))
            gate_selected = requirement_time is not None
            native_eligible = gate_selected and assessment["subject_id"] in requirement_time["measured_provenance_eligible_subject_ids"]
            eligible = assessment["empirical_status"] == "eligible_direct_measured" and native_eligible
            if not gate_selected:
                codes = ["plant_requirement_time_not_gate_selected"]
                if assessment["empirical_status"] != "eligible_direct_measured":
                    codes.append("plant_occurrence_not_measured")
            elif observation["status"] == "not_assessed":
                codes = ["plant_occurrence_not_assessed"]
            elif not eligible:
                codes = ["plant_occurrence_not_measured"]
            else:
                codes = []
            context = {
                "observation_id": assessment["observation_id"],
                "observation_pointer": observation_pointers[assessment["observation_id"]],
                "observation_assessment_pointer": f"/observation_assessments/{index}",
                "subject_pointer": subject_pointer,
                "subject_kind": kind,
                "scope": {field: assessment[field] for field in scope_fields},
                "assignment_cluster_id": assessment["assignment_cluster_id"],
                "independent_component_id": assessment["independent_component_id"],
                "native_subject": {
                    "identifiers": {
                        key: value for key, value in subject.items()
                        if key.endswith("_id") and value is not None
                    },
                    "pathway": subject.get("pathway"),
                    "sector_kind": subject.get("sector_kind"),
                    "mosaicism_state": subject.get("mosaicism_state"),
                    "chimerism_state": subject.get("chimerism_state"),
                    "allele_dosage_state": subject.get("allele_dosage_state"),
                    "homeolog_resolution_state": subject.get("homeolog_resolution_state"),
                    "haplotype_resolution_state": subject.get("haplotype_resolution_state"),
                    "mosaic_resolution_state": subject.get("mosaic_resolution_state"),
                    "outcome_status": subject.get("outcome_status"),
                },
                "native_requirement": {
                    "requirement_id": requirement["requirement_id"],
                    "json_pointer": requirement_pointers[requirement["requirement_id"]],
                    "role": requirement["role"],
                    "stage": requirement["stage"],
                    "native_unit": requirement["native_unit"],
                    "resolution_scope": requirement["resolution_scope"],
                    "collection_mode": requirement["collection_mode"],
                    "schedule": copy.deepcopy(requirement["schedule"]),
                    "prespecified": requirement["prespecified"],
                },
                "native_measurement": {
                    "status": observation["status"],
                    "detection_status": detection,
                    "native_value": observation["native_value"],
                    "native_unit": observation["native_unit"],
                    "lod": observation["lod"],
                    "loq": observation["loq"],
                    "denominator_n": observation["denominator_n"],
                    "denominator_unit": observation["denominator_unit"],
                    "fully_ascertained": observation["fully_ascertained"],
                    "source_context": observation["source_context"],
                    "scheduled_time": observation["scheduled_time"],
                    "actual_time": observation["actual_time"],
                    "technical_artifact_kind": observation["technical_artifact_kind"],
                    "technical_artifact_count": observation["technical_artifact_count"],
                },
                "native_assay": {
                    "assay_id": assay["assay_id"],
                    "json_pointer": assay_pointers[assay["assay_id"]],
                    "kind": assay["kind"],
                    "quantitative": assay["quantitative"],
                    "species_id": assay["species_id"],
                    "reagent_id": assay["reagent_id"],
                    "reagent_species_id": assay["reagent_species_id"],
                    "matrix_appropriate": assay["matrix_appropriate"],
                    "stage_appropriate": assay["stage_appropriate"],
                    "library_batch_id": assay["library_batch_id"],
                    "sequencing_batch_id": assay["sequencing_batch_id"],
                    "direct_empirical": assay["direct_empirical"],
                    "direct_measurement": assay["direct_measurement"],
                },
                "native_qc_assessments": copy.deepcopy(qc_by_assay.get(assessment["assay_id"], [])),
                "native_intervention": copy.deepcopy(report["intervention"]),
                "delivery_route": report["intervention"]["delivery_route"],
            }
            for id_kind, identifier in occurrence_identifiers:
                status_record = {
                    "id_kind": id_kind,
                    "id": identifier,
                    "status": native_status,
                    "record_kind": assessment["record_kind"],
                    "json_pointer": f"/observation_assessments/{index}/empirical_status",
                    "occurrence_origin": "native_observation_assessment",
                    "native_observation_id": assessment["observation_id"],
                    "native_evaluation_status": assessment["empirical_status"],
                    "native_detection_status": detection,
                    "native_observation_status": observation["status"],
                    "native_blocking_codes": copy.deepcopy(assessment["blocking_codes"]),
                    "native_blocking_reasons": copy.deepcopy(assessment["blocking_reasons"]),
                    "native_status_reason": assessment["status_reason"],
                    **coverage_fields(native_status, eligible, codes),
                }
                if id_kind == "unit_id" or kind == "transition" and id_kind == "assignment_cluster_id":
                    status_record["native_occurrence_context"] = context
                else:
                    status_record["native_occurrence_context_pointer"] = context["observation_assessment_pointer"]
                id_statuses.append(status_record)
                covered.add((id_kind, identifier))
        for id_kind in PLANT_SELECTOR_KINDS:
            singular = id_kind[:-1]
            for identifier in sorted(identifiers[id_kind]):
                if (singular, identifier) in covered:
                    continue
                pointer = backfill_pointers[id_kind].get(identifier)
                if pointer is None:
                    raise ValueError(f"source {source_id} lacks a deterministic native backfill pointer for {singular} {identifier}")
                if singular == "assay_id":
                    codes = [
                        "assay_qc_only_not_measurement" if identifier in qc_only_assay_ids
                        else "assay_no_measurement_observation"
                    ]
                elif singular == "qc_id":
                    codes = ["plant_qc_only_not_measurement"]
                elif singular == "unit_id":
                    codes = ["plant_unit_id_not_observed"]
                else:
                    codes = [f"plant_{singular}_not_observed"]
                id_statuses.append({
                    "id_kind": singular,
                    "id": identifier,
                    "status": "not_assessed",
                    "record_kind": entry["provenance"]["record_kind"],
                    "json_pointer": pointer,
                    "occurrence_origin": "native_registry_backfill",
                    "native_blocking_codes": [],
                    "native_blocking_reasons": [],
                    "native_status_reason": None,
                    **coverage_fields("not_assessed", False, codes),
                })
        id_statuses.sort(key=lambda item: (item["id_kind"], item["id"], item["json_pointer"]))
        snapshot = {
            "summary": copy.deepcopy(summary),
            "native_observations": copy.deepcopy(domain_observations),
            "native_observation_assessments": copy.deepcopy(domain_assessments),
            "native_qc_assessments": copy.deepcopy(domain_qc_assessments),
            "native_requirements": copy.deepcopy(domain_requirements),
            "native_evidence_ledger": copy.deepcopy(entry),
            "native_transition_accounting": copy.deepcopy(summary["stage_transition_accounting"]),
        }
        domain_record = _empirical_domain(
            domain,
            report["evidence_gates"][domain],
            {kind: sorted(values) for kind, values in identifiers.items()},
            id_statuses,
            snapshot,
        )
        domain_record["native_selector_occurrence_count"] = len(domain_assessments)
        domain_record["native_selector_status_count"] = len(id_statuses)
        domains.append(domain_record)
    domains.sort(key=lambda item: item["domain"])
    native_inventory = {
        kind: sorted(set().union(*(values[kind] for values in inventory_by_domain.values())))
        for kind in PLANT_SELECTOR_KINDS
    }
    result = _base_source(
        source_id,
        PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_SCHEMA,
        "analysis_kind",
        PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_ANALYSIS_KIND,
        pin,
        scope_id,
    )
    result.update({
        "dataset_id": report["dataset_id"],
        "species_id": report["species_id"],
        "genotype_id": report["genotype_id"],
        "environment_id": report["environment_id"],
        "protocol_id": report["protocol_id"],
        "native_scope": copy.deepcopy(report["scope"]),
        "native_research_scope": copy.deepcopy(report["research_scope"]),
        "native_intervention": copy.deepcopy(report["intervention"]),
        "native_delivery_route": report["intervention"]["delivery_route"],
        "dataset_provenance": copy.deepcopy(report["dataset_provenance"]),
        "parameterization_status": report["research_completeness"]["evidence_status"],
        "native_research_completeness": copy.deepcopy(report["research_completeness"]),
        "native_input_summary": copy.deepcopy(report["input_summary"]),
        "native_resource_usage": copy.deepcopy(report["resource_usage"]),
        "native_arms": copy.deepcopy(report["arms"]),
        "native_assignment_clusters": copy.deepcopy(report["assignment_clusters"]),
        "native_process_batches": copy.deepcopy(report["process_batches"]),
        "native_biological_registries": {
            registry: copy.deepcopy(report[registry])
            for registry, _id_field, _selector in subject_specs.values()
        },
        "native_transitions": copy.deepcopy(report["transitions"]),
        "native_lineage_links": copy.deepcopy(report["lineage_links"]),
        "native_transition_accounting": copy.deepcopy(report["native_transition_accounting"]),
        "native_requirements": copy.deepcopy(report["requirements"]),
        "native_assays": copy.deepcopy(report["assays"]),
        "native_qc_records": copy.deepcopy(report["qc_records"]),
        "native_observations": copy.deepcopy(report["observations"]),
        "native_observation_assessments": copy.deepcopy(report["observation_assessments"]),
        "native_qc_assessments": copy.deepcopy(report["qc_assessments"]),
        "native_identifier_inventory": native_inventory,
        "native_comparison_direction": "typed_native_plant_regeneration_generational_occurrence_accounting_no_ancestor_cycle_generation_or_cross_seed_stitching",
        "native_comparison_basis": "Per-domain, per-arm, per-species, per-genotype, per-environment, per-protocol, per-generation, per-cycle, per-reproductive-mode, per-typed-subject exact native requirement/time, sector/homeolog/haplotype/dosage/resolution, intervention/route, assay/QC, lineage, transition, and independent-component accounting; no process definitions become measured events.",
        "native_state_semantics": "Explant/callus/regeneration, rooting/acclimatization/establishment, somaclonal instability, whole-plant phenotype/function, reproduction/fertility, clonal-cycle stability, and sexual/apomictic generational outcomes remain separate native states; negative, observed-zero, bounded, missing, insufficient, and not-assessed states remain distinct.",
        "native_domains": domains,
        "native_claim_gates": copy.deepcopy(report["biological_and_clinical_claim_gates"]),
        "native_readiness": {**copy.deepcopy(report["readiness"]), **copy.deepcopy(report["inference_boundaries"])},
        "native_inference_boundaries": copy.deepcopy(report["inference_boundaries"]),
        "native_nonclaims": copy.deepcopy(report["nonclaims"]),
        "native_limitations": _string_array(
            [report["limitations"], *report["method_limitations"]],
            f"source {source_id}.limitations",
            maximum_items=64,
        ),
    })
    return result


def _adapt_longevity_aging_empirical(
    source_id: str,
    document: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    _preflight_only: bool = False,
    _cached_plan: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Validate and plan once, then materialize only after aggregate acceptance."""
    if not _preflight_only and _cached_plan is None:
        plan = _adapt_longevity_aging_empirical(
            source_id, document, pin, scope_id, _preflight_only=True,
        )
        return _adapt_longevity_aging_empirical(
            source_id, document, pin, scope_id, _cached_plan=plan,
        )
    if _cached_plan is not None:
        report = _cached_plan_current_report(document, _cached_plan, source_id, scope_id, pin, "longevity/aging")
    else:
        if document.get("scope_id") != scope_id:
            raise ValueError(f"source {source_id} scope_id does not match its declared request scope label")
        if (
            document.get("analysis_kind") != LONGEVITY_AGING_EMPIRICAL_ANALYSIS_KIND
            or document.get("research_only") is not True
            or document.get("scope_provenance") != "declared_unverified"
            or document.get("scope_authenticated") is not False
            or document.get("biological_validation_status") != "not_established_by_this_tool"
        ):
            raise ValueError(f"source {source_id} has inconsistent longevity/aging empirical identity")
        report = _validate_longevity_aging_empirical_report(document, source_id=source_id)

    def pointers(registry: str, id_field: str) -> dict[str, str]:
        return {
            item[id_field]: f"/{registry}/{index}/{id_field}"
            for index, item in enumerate(report[registry])
        }

    def indexes(registry: str, id_field: str) -> dict[str, int]:
        return {item[id_field]: index for index, item in enumerate(report[registry])}

    units = {item["unit_id"]: item for item in report["independent_units"]}
    unit_indexes = indexes("independent_units", "unit_id")
    arms = {item["arm_id"]: item for item in report["arms"]}
    arm_pointers = pointers("arms", "arm_id")
    strata = {item["stratum_id"]: item for item in report["strata"]}
    stratum_indexes = indexes("strata", "stratum_id")
    stratum_pointers = pointers("strata", "stratum_id")
    challenges = {item["challenge_id"]: item for item in report["challenges"]}
    challenge_pointers = pointers("challenges", "challenge_id")
    requirements = {item["requirement_id"]: item for item in report["requirements"]}
    requirement_indexes = indexes("requirements", "requirement_id")
    requirement_pointers = pointers("requirements", "requirement_id")
    assays = {item["assay_id"]: item for item in report["assays"]}
    assay_indexes = indexes("assays", "assay_id")
    assay_pointers = pointers("assays", "assay_id")
    qc_indexes = indexes("qc_records", "qc_id")
    qc_pointers = pointers("qc_records", "qc_id")
    observation_indexes = indexes("observations", "observation_id")
    observation_pointers = pointers("observations", "observation_id")
    pathology_indexes = indexes("pathology_records", "pathology_id")
    pathology_pointers = pointers("pathology_records", "pathology_id")
    risk_indexes = indexes("risk_intervals", "interval_id")
    risk_pointers = pointers("risk_intervals", "interval_id")
    aggregate_indexes = indexes("source_aggregates", "aggregate_id")
    aggregate_pointers = pointers("source_aggregates", "aggregate_id")
    dispositions = {item["unit_id"]: item for item in report["terminal_dispositions"]}
    disposition_indexes = indexes("terminal_dispositions", "unit_id")
    disposition_pointers = pointers("terminal_dispositions", "unit_id")
    observation_assessments = {
        item["observation_id"]: (index, item)
        for index, item in enumerate(report["observation_assessments"])
    }
    qc_by_assay: dict[str, list[Mapping[str, Any]]] = {}
    qc_assessments_by_assay: dict[str, list[Mapping[str, Any]]] = {}
    for item in report["qc_records"]:
        qc_by_assay.setdefault(item["assay_id"], []).append(item)
    for item in report["qc_assessments"]:
        qc_assessments_by_assay.setdefault(item["assay_id"], []).append(item)

    def record_sizes(registry: str, id_field: str) -> dict[str, int]:
        return {
            item[id_field]: len(_canonical_longevity_json(item))
            for item in report[registry]
        }

    unit_sizes = record_sizes("independent_units", "unit_id")
    arm_sizes = record_sizes("arms", "arm_id")
    stratum_sizes = record_sizes("strata", "stratum_id")
    challenge_sizes = record_sizes("challenges", "challenge_id")
    requirement_sizes = record_sizes("requirements", "requirement_id")
    assay_sizes = record_sizes("assays", "assay_id")
    observation_sizes = record_sizes("observations", "observation_id")
    pathology_sizes = record_sizes("pathology_records", "pathology_id")
    risk_sizes = record_sizes("risk_intervals", "interval_id")
    aggregate_sizes = record_sizes("source_aggregates", "aggregate_id")
    disposition_sizes = record_sizes("terminal_dispositions", "unit_id")
    observation_assessment_sizes = {
        item["observation_id"]: len(_canonical_longevity_json(item))
        for item in report["observation_assessments"]
    }
    qc_assessment_sizes_by_assay = {
        assay_id: sum(len(_canonical_longevity_json(item)) for item in items)
        for assay_id, items in qc_assessments_by_assay.items()
    }
    risk_accounting_sizes = {
        row["interval_id"]: len(_canonical_longevity_json(row))
        for domain in LONGEVITY_AGING_EMPIRICAL_DOMAINS.values()
        for cohort in report["domain_summaries"][domain]["cohort_accounting"]
        for row in cohort.get("risk_interval_accounting", [])
    }
    intervention_size = len(_canonical_longevity_json(report["intervention"]))
    withdrawal_size = len(_canonical_longevity_json(report["withdrawal_design"]))
    total_occurrences = 0
    serialized_lower_bound = int(pin["bytes"])
    for domain in LONGEVITY_AGING_EMPIRICAL_DOMAINS.values():
        summary = report["domain_summaries"][domain]
        selected_units = {
            unit_id
            for row in summary["cohort_accounting"]
            for unit_id in row["unit_ids"]
        }
        selected_scopes = {(row["arm_id"], row["stratum_id"]) for row in summary["cohort_accounting"]}
        domain_observations = [item for item in report["observations"] if item["domain"] == domain]
        domain_pathology = [item for item in report["pathology_records"] if item["domain"] == domain]
        domain_risk = [item for item in report["risk_intervals"] if item["domain"] == domain]
        domain_aggregates = [
            item for item in report["source_aggregates"]
            if domain in (EMPIRICAL_LONGEVITY_D1, EMPIRICAL_LONGEVITY_D5)
            and (item["arm_id"], item["stratum_id"]) in selected_scopes
        ]
        total_occurrences += (
            len(domain_observations) + len(domain_pathology) + len(domain_risk)
            + len(selected_units) + len(domain_aggregates)
        )
        for observation in domain_observations:
            observation_id = observation["observation_id"]
            serialized_lower_bound += (
                observation_sizes[observation_id]
                + observation_assessment_sizes[observation_id]
                + unit_sizes[observation["unit_id"]]
                + arm_sizes[units[observation["unit_id"]]["arm_id"]]
                + stratum_sizes[units[observation["unit_id"]]["stratum_id"]]
                + requirement_sizes[observation["requirement_id"]]
                + assay_sizes[observation["assay_id"]]
                + qc_assessment_sizes_by_assay.get(observation["assay_id"], 0)
                + intervention_size + withdrawal_size
            )
        for pathology in domain_pathology:
            pathology_assay_ids = {
                pathology["assay_id"], *(item["assay_id"] for item in pathology["disease_findings"])
            }
            unit = units[pathology["unit_id"]]
            serialized_lower_bound += (
                pathology_sizes[pathology["pathology_id"]]
                + unit_sizes[pathology["unit_id"]]
                + arm_sizes[unit["arm_id"]] + stratum_sizes[unit["stratum_id"]]
                + challenge_sizes.get(pathology["challenge_id"], 0)
                + sum(assay_sizes[assay_id] for assay_id in pathology_assay_ids)
                + sum(qc_assessment_sizes_by_assay.get(assay_id, 0) for assay_id in pathology_assay_ids)
                + withdrawal_size
            )
        for risk in domain_risk:
            interval_id = risk["interval_id"]
            risk_unit_ids = {
                unit_id
                for field in (
                    "prior_risk_unit_ids", "new_entrant_unit_ids", "death_unit_ids", "censor_unit_ids",
                    "destructive_sampling_unit_ids", "valid_exclusion_unit_ids", "loss_unit_ids",
                    "unknown_unit_ids", "next_risk_unit_ids",
                )
                for unit_id in risk[field]
            }
            context_size = (
                risk_sizes[interval_id] + risk_accounting_sizes.get(interval_id, 0)
                + sum(unit_sizes[unit_id] for unit_id in risk_unit_ids)
                + arm_sizes[risk["arm_id"]] + stratum_sizes[risk["stratum_id"]] + withdrawal_size
            )
            serialized_lower_bound += context_size * max(1, len(risk_unit_ids))
        for unit_id in sorted(selected_units):
            unit = units[unit_id]
            serialized_lower_bound += (
                disposition_sizes[unit_id] + unit_sizes[unit_id]
                + arm_sizes[unit["arm_id"]] + stratum_sizes[unit["stratum_id"]]
            )
        for aggregate in domain_aggregates:
            serialized_lower_bound += (
                aggregate_sizes[aggregate["aggregate_id"]]
                + arm_sizes[aggregate["arm_id"]] + stratum_sizes[aggregate["stratum_id"]]
            )
    domain_preflight_plans = {} if _cached_plan is None else _cached_plan["domains"]
    adapter_resource_usage = None if _cached_plan is None else _cached_plan["resource_usage"]
    planned_status_records = 0

    def unit_identifiers(unit_id: str, *, include_challenge: bool) -> list[tuple[str, str, str]]:
        unit = units[unit_id]
        index = unit_indexes[unit_id]
        fields = (
            ("unit_ids", "unit_id"),
            ("arm_ids", "arm_id"),
            ("stratum_ids", "stratum_id"),
            ("site_ids", "site_id"),
            ("assignment_component_ids", "assignment_component_id"),
            ("cage_ids", "cage_id"),
            ("litter_ids", "litter_id"),
            ("husbandry_ids", "husbandry_id"),
            ("challenge_run_ids", "challenge_run_id"),
        )
        result = [
            (kind, unit[field], f"/independent_units/{index}/{field}")
            for kind, field in fields
            if unit[field] is not None
        ]
        if include_challenge and unit["challenge_id"] is not None:
            result.append(("challenge_ids", unit["challenge_id"], f"/independent_units/{index}/challenge_id"))
        return result

    def provenance_status(record_kind: str, *, measured: bool) -> str:
        if not measured:
            return "insufficient"
        if record_kind == "synthetic":
            return "synthetic_declared"
        if record_kind in ("derived", "model", "qc_only"):
            return "inferred_only"
        return "measured_declared" if record_kind == "measured" else "insufficient"

    def coverage_fields(native_status: str, eligible: bool, codes: Sequence[str]) -> dict[str, Any]:
        if eligible and native_status in _NATIVE_MEASURED_IDENTIFIER_STATUSES:
            coverage_status = "measured_complete"
        elif native_status == "synthetic_declared":
            coverage_status = "synthetic"
        elif native_status == "inferred_only":
            coverage_status = "inferred"
        elif native_status == "not_assessed":
            coverage_status = "not_assessed"
        else:
            coverage_status = "insufficient"
        return _coverage_eligibility_fields(native_status, eligible, codes, coverage_status)

    inventory_by_domain: dict[str, dict[str, set[str]]] = {}
    domains = []
    for ledger_key, domain in LONGEVITY_AGING_EMPIRICAL_DOMAINS.items():
        entry = report["evidence_ledger"][ledger_key]
        gate = report["evidence_gates"][domain]
        summary = report["domain_summaries"][domain]
        domain_requirements = [item for item in report["requirements"] if item["domain"] == domain]
        domain_observations = [item for item in report["observations"] if item["domain"] == domain]
        domain_pathology = [item for item in report["pathology_records"] if item["domain"] == domain]
        domain_risk = [item for item in report["risk_intervals"] if item["domain"] == domain]
        domain_assays = [item for item in report["assays"] if item["domain"] == domain]
        domain_qc = [item for item in report["qc_records"] if assays[item["assay_id"]]["domain"] == domain]
        identifiers: dict[str, set[str]] = {
            "region_ids": set(), "locus_ids": set(), "axis_ids": set(),
            **{kind: set() for kind in LONGEVITY_SELECTOR_KINDS},
        }
        backfill_pointers: dict[str, dict[str, str]] = {kind: {} for kind in LONGEVITY_SELECTOR_KINDS}
        covered: set[tuple[str, str]] = set()
        domain_occurrence_plans = []
        planned_backfill_statuses = 0

        def inventory_add(kind: str, identifier: str | None, pointer: str | None) -> None:
            if identifier is None or pointer is None:
                return
            identifiers[kind].add(identifier)
            backfill_pointers[kind].setdefault(identifier, pointer)

        selected_units = {
            unit_id
            for row in summary["cohort_accounting"]
            for unit_id in row["unit_ids"]
        }
        selected_scopes = {(row["arm_id"], row["stratum_id"]) for row in summary["cohort_accounting"]}
        for requirement in domain_requirements:
            requirement_id = requirement["requirement_id"]
            index = requirement_indexes[requirement["requirement_id"]]
            inventory_add("requirement_ids", requirement_id, requirement_pointers[requirement_id])
            inventory_add("arm_ids", requirement["arm_id"], arm_pointers[requirement["arm_id"]])
            inventory_add("stratum_ids", requirement["stratum_id"], stratum_pointers[requirement["stratum_id"]])
            inventory_add("site_ids", strata[requirement["stratum_id"]]["site_id"], f"/strata/{stratum_indexes[requirement['stratum_id']]}/site_id")
            inventory_add("challenge_ids", requirement["challenge_id"], None if requirement["challenge_id"] is None else challenge_pointers[requirement["challenge_id"]])
            inventory_add("organ_ids", requirement["organ_id"], None if requirement["organ_id"] is None else f"/requirements/{index}/organ_id")
            inventory_add("mirrors_requirement_ids", requirement["mirrors_requirement_id"], f"/requirements/{index}/mirrors_requirement_id")
            for item_index, item_id in enumerate(requirement["frailty_item_ids"]):
                inventory_add("frailty_item_ids", item_id, f"/requirements/{index}/frailty_item_ids/{item_index}")
        for assay in domain_assays:
            assay_id = assay["assay_id"]
            index = assay_indexes[assay["assay_id"]]
            inventory_add("assay_ids", assay_id, assay_pointers[assay_id])
            inventory_add("mirrors_assay_ids", assay["mirrors_assay_id"], f"/assays/{index}/mirrors_assay_id")
        for qc in domain_qc:
            qc_id = qc["qc_id"]
            index = qc_indexes[qc["qc_id"]]
            inventory_add("qc_ids", qc_id, qc_pointers[qc_id])
            inventory_add("mirrors_qc_ids", qc["mirrors_qc_id"], f"/qc_records/{index}/mirrors_qc_id")
        for observation in domain_observations:
            observation_id = observation["observation_id"]
            index = observation_indexes[observation_id]
            inventory_add("observation_ids", observation_id, observation_pointers[observation_id])
            inventory_add("mirrors_observation_ids", observation["mirrors_observation_id"], f"/observations/{index}/mirrors_observation_id")
            for item_index, item in enumerate(observation["frailty_item_results"]):
                inventory_add("frailty_item_ids", item["item_id"], f"/observations/{index}/frailty_item_results/{item_index}/item_id")
            for item_index, item_id in enumerate(observation["frailty_missing_item_ids"]):
                inventory_add("frailty_item_ids", item_id, f"/observations/{index}/frailty_missing_item_ids/{item_index}")
            for field, kind in (("assay_batch_ids", "assay_batch_ids"), ("necropsy_batch_ids", "necropsy_batch_ids")):
                for item_index, identifier in enumerate(observation[field]):
                    inventory_add(kind, identifier, f"/observations/{index}/{field}/{item_index}")
        for pathology in domain_pathology:
            pathology_id = pathology["pathology_id"]
            index = pathology_indexes[pathology_id]
            inventory_add("pathology_ids", pathology_id, pathology_pointers[pathology_id])
            inventory_add("cause_pathology_ids", pathology_id, f"/pathology_records/{index}/cause")
            inventory_add("mirrors_pathology_ids", pathology["mirrors_pathology_id"], f"/pathology_records/{index}/mirrors_pathology_id")
            for organ_index, organ in enumerate(pathology["organs"]):
                inventory_add("organ_ids", organ["organ_id"], f"/pathology_records/{index}/organs/{organ_index}/organ_id")
            for disease_index, disease in enumerate(pathology["disease_findings"]):
                inventory_add("disease_ids", disease["disease_id"], f"/pathology_records/{index}/disease_findings/{disease_index}/disease_id")
            for item_index, identifier in enumerate(pathology["necropsy_batch_ids"]):
                inventory_add("necropsy_batch_ids", identifier, f"/pathology_records/{index}/necropsy_batch_ids/{item_index}")
        for risk in domain_risk:
            interval_id = risk["interval_id"]
            index = risk_indexes[interval_id]
            inventory_add("risk_interval_ids", interval_id, risk_pointers[interval_id])
            inventory_add("mirrors_interval_ids", risk["mirrors_interval_id"], f"/risk_intervals/{index}/mirrors_interval_id")
            inventory_add("arm_ids", risk["arm_id"], arm_pointers[risk["arm_id"]])
            inventory_add("stratum_ids", risk["stratum_id"], stratum_pointers[risk["stratum_id"]])
        for unit_id in sorted(selected_units):
            for kind, identifier, pointer in unit_identifiers(unit_id, include_challenge=True):
                inventory_add(kind, identifier, pointer)
            inventory_add("terminal_disposition_unit_ids", unit_id, disposition_pointers[unit_id])
        for arm_id, stratum_id in sorted(selected_scopes):
            inventory_add("arm_ids", arm_id, arm_pointers[arm_id])
            inventory_add("stratum_ids", stratum_id, stratum_pointers[stratum_id])
            inventory_add("site_ids", strata[stratum_id]["site_id"], f"/strata/{stratum_indexes[stratum_id]}/site_id")
            if domain not in (EMPIRICAL_LONGEVITY_D1, EMPIRICAL_LONGEVITY_D5):
                continue
            for aggregate in report["source_aggregates"]:
                if (aggregate["arm_id"], aggregate["stratum_id"]) == (arm_id, stratum_id):
                    inventory_add("source_aggregate_ids", aggregate["aggregate_id"], aggregate_pointers[aggregate["aggregate_id"]])
        inventory_by_domain[domain] = identifiers

        requirement_time_rows = {
            (row["requirement_id"], row["unit_id"], row["time"]): row
            for row in summary["requirement_time_accounting"]
        }
        pathology_rows = {
            row["pathology_id"]: row
            for cohort in summary["cohort_accounting"]
            for row in cohort.get("pathology_accounting", [])
        }
        risk_rows = {
            row["interval_id"]: row
            for cohort in summary["cohort_accounting"]
            for row in cohort.get("risk_interval_accounting", [])
        }
        id_statuses: list[dict[str, Any]] = []
        selector_occurrence_count = 0

        def emit_occurrence(
            occurrence_id: str,
            origin: str,
            native_status: str,
            record_kind: str,
            eligible: bool,
            codes: Sequence[str],
            context: Any,
            occurrence_identifiers: Sequence[tuple[str, str, str]],
        ) -> None:
            nonlocal selector_occurrence_count
            unique_identifiers = sorted(set(occurrence_identifiers))
            if _preflight_only:
                domain_occurrence_plans.append({
                    "occurrence_id": occurrence_id,
                    "identifiers": unique_identifiers,
                })
                covered.update((kind[:-1], identifier) for kind, identifier, _pointer in unique_identifiers)
                selector_occurrence_count += 1
                return
            expected_plan = domain_preflight_plans[domain]["occurrences"][selector_occurrence_count]
            if (
                expected_plan["occurrence_id"] != occurrence_id
                or expected_plan["identifiers"] != unique_identifiers
            ):
                raise RuntimeError(f"longevity/aging occurrence plan drift for {occurrence_id}")
            selector_occurrence_count += 1
            context = context()
            has_unit_context = any(item[0] == "unit_ids" for item in unique_identifiers)
            blocking_codes = copy.deepcopy(context.get("native_blocking_codes", []))
            blocking_reasons = copy.deepcopy(context.get("native_blocking_reasons", []))
            for kind, identifier, pointer in unique_identifiers:
                status_record = {
                    "id_kind": kind[:-1],
                    "id": identifier,
                    "status": native_status,
                    "record_kind": record_kind,
                    "json_pointer": pointer,
                    "occurrence_origin": origin,
                    "native_occurrence_id": occurrence_id,
                    "native_empirical_status": native_status,
                    "native_blocking_codes": blocking_codes,
                    "native_blocking_reasons": blocking_reasons,
                    "native_status_reason": context.get("native_status_reason"),
                    **coverage_fields(native_status, eligible, codes),
                }
                if kind == "unit_ids" or not has_unit_context:
                    status_record["native_occurrence_context"] = context
                else:
                    status_record["native_occurrence_context_pointer"] = context["native_occurrence_pointer"]
                id_statuses.append(status_record)
                covered.add((kind[:-1], identifier))

        gate_passed = gate["gate_passed_for_research_evidence"] is True
        for observation in domain_observations:
            observation_id = observation["observation_id"]
            assessment_index, assessment = observation_assessments[observation_id]
            requirement = requirements[observation["requirement_id"]]
            assay = assays[observation["assay_id"]]
            unit = units[observation["unit_id"]]
            index = observation_indexes[observation_id]
            requirement_time = requirement_time_rows.get((
                observation["requirement_id"], observation["unit_id"], observation["scheduled_time"],
            ))
            native_eligible = (
                requirement_time is not None
                and observation["unit_id"] in requirement_time["measured_eligible_unit_ids"]
            )
            eligible = assessment["empirical_status"] == "measured_eligible" and native_eligible
            detection = observation["detection_status"]
            if observation["status"] != "measured":
                native_status = observation["status"]
            elif assessment["record_kind"] == "synthetic":
                native_status = "synthetic_declared"
            elif assessment["record_kind"] in ("derived", "model", "qc_only"):
                native_status = "inferred_only"
            elif not eligible:
                native_status = "insufficient"
            elif detection in ("below_lod", "below_loq"):
                native_status = "measured_bound_declared"
            elif detection == "observed_zero":
                native_status = "measured_observed_zero_declared"
            elif detection == "negative":
                native_status = "measured_negative_declared"
            else:
                native_status = provenance_status(assessment["record_kind"], measured=True)
            if requirement_time is None:
                codes = ["longevity_occurrence_not_selected"]
                if assessment["empirical_status"] != "measured_eligible":
                    codes.append("longevity_occurrence_not_measured")
            elif observation["status"] == "not_assessed":
                codes = ["longevity_occurrence_not_assessed"]
            elif not eligible:
                codes = ["longevity_occurrence_not_measured"]
            else:
                codes = []
            occurrence_identifiers = unit_identifiers(unit["unit_id"], include_challenge=requirement["challenge_id"] is not None)
            occurrence_identifiers.extend([
                ("requirement_ids", requirement["requirement_id"], requirement_pointers[requirement["requirement_id"]]),
                ("assay_ids", assay["assay_id"], assay_pointers[assay["assay_id"]]),
                ("observation_ids", observation_id, observation_pointers[observation_id]),
            ])
            occurrence_identifiers.extend(
                ("qc_ids", qc["qc_id"], qc_pointers[qc["qc_id"]])
                for qc in qc_by_assay.get(assay["assay_id"], [])
            )
            for field, kind in (
                ("mirrors_requirement_id", "mirrors_requirement_ids"),
                ("mirrors_assay_id", "mirrors_assay_ids"),
                ("mirrors_observation_id", "mirrors_observation_ids"),
            ):
                source_record = requirement if field == "mirrors_requirement_id" else assay if field == "mirrors_assay_id" else observation
                source_index = (
                    requirement_indexes[requirement["requirement_id"]]
                    if field == "mirrors_requirement_id"
                    else assay_indexes[assay["assay_id"]]
                    if field == "mirrors_assay_id"
                    else observation_indexes[observation_id]
                )
                if source_record[field] is not None:
                    registry = "requirements" if field == "mirrors_requirement_id" else "assays" if field == "mirrors_assay_id" else "observations"
                    occurrence_identifiers.append((kind, source_record[field], f"/{registry}/{source_index}/{field}"))
            occurrence_identifiers.extend(
                ("mirrors_qc_ids", qc["mirrors_qc_id"], f"/qc_records/{qc_indexes[qc['qc_id']]}/mirrors_qc_id")
                for qc in qc_by_assay.get(assay["assay_id"], [])
                if qc["mirrors_qc_id"] is not None
            )
            for item_index, item in enumerate(observation["frailty_item_results"]):
                occurrence_identifiers.append(("frailty_item_ids", item["item_id"], f"/observations/{index}/frailty_item_results/{item_index}/item_id"))
            occurrence_identifiers.extend(
                ("frailty_item_ids", item_id, f"/observations/{index}/frailty_missing_item_ids/{item_index}")
                for item_index, item_id in enumerate(observation["frailty_missing_item_ids"])
            )
            for field, kind in (("assay_batch_ids", "assay_batch_ids"), ("necropsy_batch_ids", "necropsy_batch_ids")):
                occurrence_identifiers.extend(
                    (kind, identifier, f"/observations/{index}/{field}/{item_index}")
                    for item_index, identifier in enumerate(observation[field])
                )
            context = lambda: {  # noqa: E731 - evaluated only after aggregate preflight acceptance
                "native_occurrence_pointer": f"/observation_assessments/{assessment_index}",
                "native_observation": copy.deepcopy(observation),
                "native_observation_assessment": copy.deepcopy(assessment),
                "native_unit": copy.deepcopy(unit),
                "native_arm": copy.deepcopy(arms[unit["arm_id"]]),
                "native_stratum": copy.deepcopy(strata[unit["stratum_id"]]),
                "native_requirement": copy.deepcopy(requirement),
                "native_assay": copy.deepcopy(assay),
                "native_qc_assessments": copy.deepcopy(qc_assessments_by_assay.get(assay["assay_id"], [])),
                "native_intervention": copy.deepcopy(report["intervention"]),
                "native_withdrawal_design": copy.deepcopy(report["withdrawal_design"]),
                "scope": {
                    "arm_id": unit["arm_id"], "stratum_id": unit["stratum_id"], "site_id": unit["site_id"],
                    "challenge_id": unit["challenge_id"] if requirement["challenge_id"] is not None else None,
                    "challenge_run_id": unit["challenge_run_id"] if requirement["challenge_id"] is not None else None,
                    "phase": observation["phase"], "scheduled_time": observation["scheduled_time"],
                    "actual_time": observation["actual_time"], "native_unit": observation["native_unit"],
                    "time_origin": report["time_origin"], "time_unit": report["time_unit"],
                },
                "native_blocking_codes": copy.deepcopy(assessment["blocking_codes"]),
                "native_blocking_reasons": copy.deepcopy(assessment["blocking_reasons"]),
                "native_status_reason": observation["status_reason"],
            }
            emit_occurrence(
                f"observation:{observation_id}", "native_observation_assessment", native_status,
                assessment["record_kind"], eligible, codes, context, occurrence_identifiers,
            )

        for pathology in domain_pathology:
            pathology_id = pathology["pathology_id"]
            index = pathology_indexes[pathology_id]
            native_row = pathology_rows.get(pathology_id)
            eligible = native_row is not None and native_row["eligible"] is True
            measured = pathology["status"] == "measured"
            native_status = pathology["status"] if not measured else provenance_status(
                pathology["provenance"]["record_kind"], measured=eligible,
            )
            codes = [] if eligible else ["longevity_occurrence_not_measured"]
            if native_row is None:
                codes.append("longevity_occurrence_not_selected")
            elif pathology["status"] == "not_assessed":
                codes.append("longevity_occurrence_not_assessed")
            occurrence_identifiers = unit_identifiers(pathology["unit_id"], include_challenge=pathology["challenge_id"] is not None)
            occurrence_identifiers.extend([
                ("pathology_ids", pathology_id, pathology_pointers[pathology_id]),
                ("cause_pathology_ids", pathology_id, f"/pathology_records/{index}/cause"),
            ])
            pathology_assay_ids = {pathology["assay_id"], *(item["assay_id"] for item in pathology["disease_findings"])}
            for assay_id in sorted(pathology_assay_ids):
                occurrence_identifiers.append(("assay_ids", assay_id, assay_pointers[assay_id]))
                occurrence_identifiers.extend(
                    ("qc_ids", qc["qc_id"], qc_pointers[qc["qc_id"]])
                    for qc in qc_by_assay.get(assay_id, [])
                )
                occurrence_identifiers.extend(
                    ("mirrors_qc_ids", qc["mirrors_qc_id"], f"/qc_records/{qc_indexes[qc['qc_id']]}/mirrors_qc_id")
                    for qc in qc_by_assay.get(assay_id, [])
                    if qc["mirrors_qc_id"] is not None
                )
                assay = assays[assay_id]
                if assay["mirrors_assay_id"] is not None:
                    occurrence_identifiers.append(("mirrors_assay_ids", assay["mirrors_assay_id"], f"/assays/{assay_indexes[assay['assay_id']]}/mirrors_assay_id"))
            if pathology["mirrors_pathology_id"] is not None:
                occurrence_identifiers.append(("mirrors_pathology_ids", pathology["mirrors_pathology_id"], f"/pathology_records/{index}/mirrors_pathology_id"))
            for organ_index, organ in enumerate(pathology["organs"]):
                occurrence_identifiers.append(("organ_ids", organ["organ_id"], f"/pathology_records/{index}/organs/{organ_index}/organ_id"))
            for disease_index, disease in enumerate(pathology["disease_findings"]):
                occurrence_identifiers.append(("disease_ids", disease["disease_id"], f"/pathology_records/{index}/disease_findings/{disease_index}/disease_id"))
            occurrence_identifiers.extend(
                ("necropsy_batch_ids", identifier, f"/pathology_records/{index}/necropsy_batch_ids/{item_index}")
                for item_index, identifier in enumerate(pathology["necropsy_batch_ids"])
            )
            context = lambda: {  # noqa: E731 - evaluated only after aggregate preflight acceptance
                "native_occurrence_pointer": f"/pathology_records/{index}",
                "native_pathology_record": copy.deepcopy(pathology),
                "native_unit": copy.deepcopy(units[pathology["unit_id"]]),
                "native_arm": copy.deepcopy(arms[pathology["arm_id"]]),
                "native_stratum": copy.deepcopy(strata[pathology["stratum_id"]]),
                "native_challenge": copy.deepcopy(challenges.get(pathology["challenge_id"])),
                "native_assays": [copy.deepcopy(assays[assay_id]) for assay_id in sorted(pathology_assay_ids)],
                "native_qc_assessments": [
                    copy.deepcopy(item)
                    for assay_id in sorted(pathology_assay_ids)
                    for item in qc_assessments_by_assay.get(assay_id, [])
                ],
                "native_withdrawal_design": copy.deepcopy(report["withdrawal_design"]),
                "scope": {
                    "arm_id": pathology["arm_id"], "stratum_id": pathology["stratum_id"],
                    "site_id": units[pathology["unit_id"]]["site_id"], "challenge_id": pathology["challenge_id"],
                    "phase": "pathology_record" if domain == EMPIRICAL_LONGEVITY_D4 else "post_withdrawal",
                    "scheduled_time": pathology["scheduled_time"], "actual_time": pathology["actual_time"],
                    "attained_age": pathology["attained_age"], "collection_mode": pathology["collection_mode"],
                    "time_origin": report["time_origin"], "time_unit": report["time_unit"],
                },
                "native_blocking_codes": copy.deepcopy([] if native_row is None else native_row["blocking_codes"]),
                "native_blocking_reasons": copy.deepcopy(gate["blocking_reasons"]),
                "native_status_reason": pathology["status_reason"],
            }
            emit_occurrence(
                f"pathology:{pathology_id}", "native_pathology_record", native_status,
                pathology["provenance"]["record_kind"], eligible, codes, context, occurrence_identifiers,
            )

        for risk in domain_risk:
            interval_id = risk["interval_id"]
            index = risk_indexes[interval_id]
            native_row = risk_rows.get(interval_id)
            conserved = native_row is not None and native_row["conserved"] is True
            eligible = gate_passed and conserved and risk["provenance"]["record_kind"] == "measured"
            native_status = provenance_status(risk["provenance"]["record_kind"], measured=conserved)
            codes = [] if eligible else ["longevity_occurrence_not_measured"]
            if native_row is None:
                codes.append("longevity_occurrence_not_selected")
            occurrence_identifiers = [
                ("risk_interval_ids", interval_id, risk_pointers[interval_id]),
                ("arm_ids", risk["arm_id"], arm_pointers[risk["arm_id"]]),
                ("stratum_ids", risk["stratum_id"], stratum_pointers[risk["stratum_id"]]),
            ]
            if risk["mirrors_interval_id"] is not None:
                occurrence_identifiers.append(("mirrors_interval_ids", risk["mirrors_interval_id"], f"/risk_intervals/{index}/mirrors_interval_id"))
            risk_unit_ids = {
                unit_id
                for field in (
                    "prior_risk_unit_ids", "new_entrant_unit_ids", "death_unit_ids", "censor_unit_ids",
                    "destructive_sampling_unit_ids", "valid_exclusion_unit_ids", "loss_unit_ids",
                    "unknown_unit_ids", "next_risk_unit_ids",
                )
                for unit_id in risk[field]
            }
            for unit_id in sorted(risk_unit_ids):
                occurrence_identifiers.extend(unit_identifiers(unit_id, include_challenge=False))
            context = lambda: {  # noqa: E731 - evaluated only after aggregate preflight acceptance
                "native_occurrence_pointer": f"/risk_intervals/{index}",
                "native_risk_interval": copy.deepcopy(risk),
                "native_risk_accounting": copy.deepcopy(native_row),
                "native_units": [copy.deepcopy(units[unit_id]) for unit_id in sorted(risk_unit_ids)],
                "native_arm": copy.deepcopy(arms[risk["arm_id"]]),
                "native_stratum": copy.deepcopy(strata[risk["stratum_id"]]),
                "native_withdrawal_design": copy.deepcopy(report["withdrawal_design"]),
                "scope": {
                    "arm_id": risk["arm_id"], "stratum_id": risk["stratum_id"],
                    "site_id": strata[risk["stratum_id"]]["site_id"],
                    "phase": "survival_record" if domain == EMPIRICAL_LONGEVITY_D1 else "post_withdrawal",
                    "start_time": risk["start_time"], "end_time": risk["end_time"],
                    "time_origin": report["time_origin"], "time_unit": report["time_unit"],
                },
                "native_blocking_codes": copy.deepcopy(gate["blocking_codes"]),
                "native_blocking_reasons": copy.deepcopy(gate["blocking_reasons"]),
                "native_status_reason": None,
            }
            emit_occurrence(
                f"risk:{interval_id}", "native_risk_interval", native_status,
                risk["provenance"]["record_kind"], eligible, codes, context, occurrence_identifiers,
            )

        for unit_id in sorted(selected_units):
            disposition = dispositions[unit_id]
            index = disposition_indexes[unit_id]
            unit = units[unit_id]
            measured = disposition["terminal_category"] != "unknown" and disposition["provenance"]["record_kind"] == "measured"
            eligible = gate_passed and measured
            native_status = "unknown" if disposition["terminal_category"] == "unknown" else provenance_status(
                disposition["provenance"]["record_kind"], measured=disposition["terminal_category"] != "unknown",
            )
            codes = [] if eligible else ["longevity_occurrence_not_measured"]
            occurrence_identifiers = unit_identifiers(
                unit_id,
                include_challenge=domain in (EMPIRICAL_LONGEVITY_D3, EMPIRICAL_LONGEVITY_D4, EMPIRICAL_LONGEVITY_D5),
            )
            occurrence_identifiers.append(("terminal_disposition_unit_ids", unit_id, disposition_pointers[unit_id]))
            context = lambda: {  # noqa: E731 - evaluated only after aggregate preflight acceptance
                "native_occurrence_pointer": f"/terminal_dispositions/{index}",
                "native_terminal_disposition": copy.deepcopy(disposition),
                "native_unit": copy.deepcopy(unit),
                "native_arm": copy.deepcopy(arms[unit["arm_id"]]),
                "native_stratum": copy.deepcopy(strata[unit["stratum_id"]]),
                "scope": {
                    "arm_id": unit["arm_id"], "stratum_id": unit["stratum_id"], "site_id": unit["site_id"],
                    "challenge_id": unit["challenge_id"], "phase": "terminal_disposition",
                    "event_time": disposition["event_time"], "event_age": disposition["event_age"],
                    "time_origin": report["time_origin"], "time_unit": report["time_unit"],
                },
                "native_blocking_codes": copy.deepcopy(gate["blocking_codes"]),
                "native_blocking_reasons": copy.deepcopy(gate["blocking_reasons"]),
                "native_status_reason": disposition["reason"],
            }
            emit_occurrence(
                f"terminal:{domain}:{unit_id}", "native_terminal_disposition", native_status,
                disposition["provenance"]["record_kind"], eligible, codes, context, occurrence_identifiers,
            )

        if domain in (EMPIRICAL_LONGEVITY_D1, EMPIRICAL_LONGEVITY_D5):
            for aggregate in report["source_aggregates"]:
                if (aggregate["arm_id"], aggregate["stratum_id"]) not in selected_scopes:
                    continue
                aggregate_id = aggregate["aggregate_id"]
                index = aggregate_indexes[aggregate_id]
                context = lambda: {  # noqa: E731 - evaluated only after aggregate preflight acceptance
                    "native_occurrence_pointer": f"/source_aggregates/{index}",
                    "native_source_aggregate": copy.deepcopy(aggregate),
                    "native_arm": copy.deepcopy(arms[aggregate["arm_id"]]),
                    "native_stratum": copy.deepcopy(strata[aggregate["stratum_id"]]),
                    "scope": {
                        "arm_id": aggregate["arm_id"], "stratum_id": aggregate["stratum_id"],
                        "site_id": strata[aggregate["stratum_id"]]["site_id"],
                        "phase": "survival_record" if domain == EMPIRICAL_LONGEVITY_D1 else "post_withdrawal",
                        "time_origin": report["time_origin"], "time_unit": report["time_unit"],
                    },
                    "native_blocking_codes": ["source_aggregate_not_unit_complete"],
                    "native_blocking_reasons": ["Source aggregates cannot replace unit-complete survival and risk records."],
                    "native_status_reason": None,
                }
                occurrence_identifiers = [
                    ("source_aggregate_ids", aggregate_id, aggregate_pointers[aggregate_id]),
                    ("arm_ids", aggregate["arm_id"], arm_pointers[aggregate["arm_id"]]),
                    ("stratum_ids", aggregate["stratum_id"], stratum_pointers[aggregate["stratum_id"]]),
                    ("site_ids", strata[aggregate["stratum_id"]]["site_id"], f"/strata/{stratum_indexes[aggregate['stratum_id']]}/site_id"),
                ]
                emit_occurrence(
                    f"aggregate:{domain}:{aggregate_id}", "native_source_aggregate", "insufficient",
                    aggregate["provenance"]["record_kind"], False, ["longevity_source_aggregate_not_unit_complete"],
                    context, occurrence_identifiers,
                )

        qc_only_assay_ids = {qc["assay_id"] for qc in domain_qc}
        for kind in LONGEVITY_SELECTOR_KINDS:
            singular = kind[:-1]
            for identifier in sorted(identifiers[kind]):
                if (singular, identifier) in covered:
                    continue
                pointer = backfill_pointers[kind].get(identifier)
                if pointer is None:
                    raise ValueError(f"source {source_id} lacks a deterministic native backfill pointer for {singular} {identifier}")
                if singular == "assay_id":
                    codes = [
                        "assay_qc_only_not_measurement" if identifier in qc_only_assay_ids
                        else "assay_no_measurement_observation"
                    ]
                elif singular == "qc_id":
                    codes = ["longevity_qc_only_not_measurement"]
                elif singular == "unit_id":
                    codes = ["longevity_unit_id_not_observed"]
                else:
                    codes = [f"longevity_{singular}_not_observed"]
                if _preflight_only:
                    planned_backfill_statuses += 1
                    continue
                id_statuses.append({
                    "id_kind": singular,
                    "id": identifier,
                    "status": "not_assessed",
                    "record_kind": entry["provenance"]["record_kind"],
                    "json_pointer": pointer,
                    "occurrence_origin": "native_registry_backfill",
                    "native_blocking_codes": [],
                    "native_blocking_reasons": [],
                    "native_status_reason": None,
                    **coverage_fields("not_assessed", False, codes),
                })
        if _preflight_only:
            occurrence_status_count = sum(
                len(plan["identifiers"]) for plan in domain_occurrence_plans
            )
            domain_preflight_plans[domain] = {
                "occurrences": domain_occurrence_plans,
                "backfill_status_count": planned_backfill_statuses,
                "status_record_count": occurrence_status_count + planned_backfill_statuses,
            }
            planned_status_records += occurrence_status_count + planned_backfill_statuses
            continue
        expected_domain_plan = domain_preflight_plans[domain]
        if (
            selector_occurrence_count != len(expected_domain_plan["occurrences"])
            or len(id_statuses) != expected_domain_plan["status_record_count"]
        ):
            raise RuntimeError(f"longevity/aging status plan drift for {domain}")
        id_statuses.sort(key=lambda item: (item["id_kind"], item["id"], item["json_pointer"]))
        snapshot = {
            "summary": copy.deepcopy(summary),
            "native_observations": copy.deepcopy(domain_observations),
            "native_observation_assessments": [
                copy.deepcopy(item) for item in report["observation_assessments"] if item["domain"] == domain
            ],
            "native_pathology_records": copy.deepcopy(domain_pathology),
            "native_risk_intervals": copy.deepcopy(domain_risk),
            "native_source_aggregates": [
                copy.deepcopy(item) for item in report["source_aggregates"]
                if domain in (EMPIRICAL_LONGEVITY_D1, EMPIRICAL_LONGEVITY_D5)
                and (item["arm_id"], item["stratum_id"]) in selected_scopes
            ],
            "native_terminal_dispositions": [
                copy.deepcopy(dispositions[unit_id]) for unit_id in sorted(selected_units)
            ],
            "native_qc_assessments": [
                copy.deepcopy(item) for item in report["qc_assessments"]
                if assays[item["assay_id"]]["domain"] == domain
            ],
            "native_requirements": copy.deepcopy(domain_requirements),
            "native_evidence_ledger": copy.deepcopy(entry),
        }
        domain_record = _empirical_domain(
            domain,
            gate,
            {kind: sorted(values) for kind, values in identifiers.items()},
            id_statuses,
            snapshot,
        )
        domain_record["native_selector_occurrence_count"] = selector_occurrence_count
        domain_record["native_selector_status_count"] = len(id_statuses)
        domains.append(domain_record)
    if _preflight_only:
        preflight_status_work = planned_status_records + total_occurrences
        serialized_lower_bound += planned_status_records * _LONGEVITY_ADAPTER_MIN_STATUS_BYTES
        if planned_status_records > _schema_limit_value(_LONGEVITY_SCHEMA_CONFIG, 'preflight_status_records'):
            raise ValueError(
                f"longevity/aging adapter preflight status records exceed {_schema_limit_value(_LONGEVITY_SCHEMA_CONFIG, 'preflight_status_records')}"
            )
        if preflight_status_work > _schema_limit_value(_LONGEVITY_SCHEMA_CONFIG, 'preflight_status_work'):
            raise ValueError(
                f"longevity/aging adapter preflight status work exceeds {_schema_limit_value(_LONGEVITY_SCHEMA_CONFIG, 'preflight_status_work')}"
            )
        if serialized_lower_bound > _schema_limit_value(_LONGEVITY_SCHEMA_CONFIG, 'serialized_lower_bound_bytes'):
            raise ValueError(
                "longevity/aging adapter serialized lower bound exceeds "
                f"{_schema_limit_value(_LONGEVITY_SCHEMA_CONFIG, 'serialized_lower_bound_bytes')} before occurrence/status materialization"
            )
        adapter_resource_usage = {
            "preflight_status_records": {
                "used": planned_status_records,
                "limit": _schema_limit_value(_LONGEVITY_SCHEMA_CONFIG, 'preflight_status_records'),
                "charged_before_status_materialization": True,
            },
            "preflight_status_work": {
                "used": preflight_status_work,
                "limit": _schema_limit_value(_LONGEVITY_SCHEMA_CONFIG, 'preflight_status_work'),
                "charged_before_occurrence_materialization": True,
            },
            "serialized_lower_bound_bytes": {
                "used": serialized_lower_bound,
                "limit": _schema_limit_value(_LONGEVITY_SCHEMA_CONFIG, 'serialized_lower_bound_bytes'),
                "charged_before_occurrence_materialization": True,
                "conservative_lower_bound": True,
            },
        }
        return {
            "_longevity_plan": True,
            "native_report": report,
            "source_id": source_id,
            "pin": pin,
            "scope_id": scope_id,
            "domains": domain_preflight_plans,
            "resource_usage": adapter_resource_usage,
        }
    domains.sort(key=lambda item: item["domain"])
    native_inventory = {
        kind: sorted(set().union(*(values[kind] for values in inventory_by_domain.values())))
        for kind in LONGEVITY_SELECTOR_KINDS
    }
    result = _base_source(
        source_id,
        LONGEVITY_AGING_EMPIRICAL_SCHEMA,
        "analysis_kind",
        LONGEVITY_AGING_EMPIRICAL_ANALYSIS_KIND,
        pin,
        scope_id,
    )
    result.update({
        "dataset_id": report["dataset_id"],
        "species_id": report["species_id"],
        "taxonomic_class": report["taxonomic_class"],
        "model_class": report["model_class"],
        "time_origin": report["time_origin"],
        "time_unit": report["time_unit"],
        "maximum_primary_followup": report["maximum_primary_followup"],
        "native_scope": copy.deepcopy(report["scope"]),
        "native_research_scope": copy.deepcopy(report["research_scope"]),
        "native_intervention": copy.deepcopy(report["intervention"]),
        "dataset_provenance": copy.deepcopy(report["dataset_provenance"]),
        "parameterization_status": report["research_completeness"]["evidence_status"],
        "native_research_completeness": copy.deepcopy(report["research_completeness"]),
        "native_input_summary": copy.deepcopy(report["input_summary"]),
        "native_resource_usage": copy.deepcopy(report["resource_usage"]),
        "longevity_adapter_resource_usage": adapter_resource_usage,
        "native_allocation_conservation": copy.deepcopy(report["allocation_conservation"]),
        "native_strata": copy.deepcopy(report["strata"]),
        "native_arms": copy.deepcopy(report["arms"]),
        "native_assignment_components": copy.deepcopy(report["assignment_components"]),
        "native_independent_units": copy.deepcopy(report["independent_units"]),
        "native_terminal_dispositions": copy.deepcopy(report["terminal_dispositions"]),
        "native_risk_intervals": copy.deepcopy(report["risk_intervals"]),
        "native_source_aggregates": copy.deepcopy(report["source_aggregates"]),
        "native_challenges": copy.deepcopy(report["challenges"]),
        "native_pathology_protocol": copy.deepcopy(report["pathology_protocol"]),
        "native_pathology_records": copy.deepcopy(report["pathology_records"]),
        "native_withdrawal_design": copy.deepcopy(report["withdrawal_design"]),
        "native_requirements": copy.deepcopy(report["requirements"]),
        "native_assays": copy.deepcopy(report["assays"]),
        "native_qc_records": copy.deepcopy(report["qc_records"]),
        "native_observations": copy.deepcopy(report["observations"]),
        "native_observation_assessments": copy.deepcopy(report["observation_assessments"]),
        "native_qc_assessments": copy.deepcopy(report["qc_assessments"]),
        "native_identifier_inventory": native_inventory,
        "native_comparison_direction": "typed_native_longevity_aging_whole_occurrence_accounting_no_cross_record_arm_stratum_phase_time_survivor_comparator_or_mirror_stitching",
        "native_comparison_basis": "Per-domain exact independent-organism, arm, stratum, site, assignment/husbandry, survival/risk, terminal, challenge, observation, pathology/disease/cause, assay/QC, withdrawal and post-withdrawal mirror occurrence accounting; no source aggregate, registry, cross-occurrence, cross-phase, or cross-source substitution.",
        "native_state_semantics": "Full survival/lifespan, longitudinal healthspan/frailty, challenge-specific resilience/recovery, late-life pathology/cause-of-death, and post-withdrawal durability with survival/pathology remain separate native states; measured negative/harm, observed-zero, bounded, unknown, insufficient, competing, N/A, and not-assessed states remain distinct.",
        "native_domains": domains,
        "native_claim_gates": copy.deepcopy(report["biological_and_clinical_claim_gates"]),
        "native_readiness": {**copy.deepcopy(report["readiness"]), **copy.deepcopy(report["inference_boundaries"])},
        "native_inference_boundaries": copy.deepcopy(report["inference_boundaries"]),
        "native_nonclaims": copy.deepcopy(report["nonclaims"]),
        "native_limitations": _string_array(
            [report["limitations"], *report["method_limitations"]],
            f"source {source_id}.limitations",
            maximum_items=64,
        ),
    })
    return result


def _regenerative_source_result(
    source_id: str,
    report: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    domains: Sequence[Mapping[str, Any]],
    adapter_resource_usage: Mapping[str, Any],
    native_inventory: Mapping[str, Any],
    clone,
) -> dict[str, Any]:
    result = _base_source(
        source_id,
        REGENERATIVE_REPAIR_EMPIRICAL_SCHEMA,
        "analysis_kind",
        REGENERATIVE_REPAIR_EMPIRICAL_ANALYSIS_KIND,
        pin,
        scope_id,
    )
    result.update({
        "dataset_id": report["dataset_id"],
        "scope_key": report["scope_key"],
        "native_scope_key": report["scope_key"],
        "species_id": report["species_id"],
        "taxonomic_class": report["taxonomic_class"],
        "model_class": report["model_class"],
        "design_class": report["design_class"],
        "time_unit": report["time_unit"],
        "maximum_primary_followup": report["maximum_primary_followup"],
        "target_scope": clone(report["target_scope"]),
        "native_scope": clone(report["scope"]),
        "native_research_scope": clone(report["research_scope"]),
        "native_target_scope": clone(report["target_scope"]),
        "native_intervention": clone(report["intervention"]),
        "native_dataset_provenance": clone(report["dataset_provenance"]),
        "dataset_provenance": clone(report["dataset_provenance"]),
        "parameterization_status": report["research_completeness"]["evidence_status"],
        "native_research_completeness": clone(report["research_completeness"]),
        "native_input_summary": clone(report["input_summary"]),
        "native_resource_usage": clone(report["resource_usage"]),
        "regenerative_adapter_resource_usage": adapter_resource_usage,
        "native_durability_origins": clone(report["durability_origins"]),
        "native_analysis_denominator_semantics": report["analysis_denominator_semantics"],
        "native_design_reporting_inventory": clone(report["design_reporting_inventory"]),
        "native_allocation_conservation": clone(report["allocation_conservation"]),
        "native_strata": clone(report["strata"]),
        "native_arms": clone(report["arms"]),
        "native_assignment_components": clone(report["assignment_components"]),
        "native_organisms": clone(report["organisms"]),
        "native_wound_sites": clone(report["wound_sites"]),
        "native_organism_dispositions": clone(report["organism_dispositions"]),
        "native_wound_dispositions": clone(report["wound_dispositions"]),
        "native_withdrawal_design": clone(report["withdrawal_design"]),
        "native_reinjury_design": clone(report["reinjury_design"]),
        "native_requirements": clone(report["requirements"]),
        "native_assays": clone(report["assays"]),
        "native_qc_records": clone(report["qc_records"]),
        "native_observations": clone(report["observations"]),
        "native_observation_assessments": clone(report["observation_assessments"]),
        "native_adverse_records": clone(report["adverse_records"]),
        "native_adverse_assessments": clone(report["adverse_assessments"]),
        "native_qc_assessments": clone(report["qc_assessments"]),
        "native_identifier_inventory": native_inventory,
        "native_comparison_direction": "typed_native_regenerative_repair_whole_occurrence_accounting_no_cross_record_unit_wound_arm_sex_age_stratum_time_cohort_terminal_control_support_withdrawal_or_mirror_stitching",
        "native_comparison_basis": "Per-domain exact independent-organism, wound-site, stratum, arm, allocation/component, requirement/time, assay/modality/batch/QC, observation, adverse-outcome, terminal disposition, support/withdrawal/implant lifecycle, and post-withdrawal mirror occurrence accounting; no registry, cross-occurrence, cross-phase, cross-cohort, or cross-source substitution.",
        "native_state_semantics": "Macroscopic closure/coverage, reepithelialization/architecture, appendage neogenesis, vascular/neural integration, function/mechanics, scar/fibrosis/adverse remodeling, and post-withdrawal durability/reinjury remain separate native states; measured negative, observed-zero, bounded, adverse-present, unknown, conflicting, unevaluable, insufficient, competing, not-assessed, and N/A states remain distinct without benefit or harm inference.",
        "native_domains": domains,
        "native_claim_gates": clone(report["biological_and_clinical_claim_gates"]),
        "native_readiness": {**clone(report["readiness"]), **clone(report["inference_boundaries"])},
        "native_inference_boundaries": clone(report["inference_boundaries"]),
        "native_nonclaims": clone(report["nonclaims"]),
        "native_limitations": _string_array(
            [report["limitations"], *report["method_limitations"]],
            f"source {source_id}.limitations",
            maximum_items=64,
        ),
    })
    return result


def _sequence_length(document: Mapping[str, Any], key: str) -> int:
    items = document.get(key)
    if isinstance(items, Sequence) and not isinstance(items, (str, bytes, bytearray)):
        return len(items)
    return 0


def _regenerative_raw_structural_lifecycle_count(document: Mapping[str, Any]) -> int:
    count = 0
    withdrawal = document.get("withdrawal_design")
    if isinstance(withdrawal, Mapping):
        count += 1
        supports = withdrawal.get("temporary_supports")
        if isinstance(supports, Sequence) and not isinstance(supports, (str, bytes, bytearray)):
            count += len(supports)
        if isinstance(withdrawal.get("persistent_support_durability"), Mapping):
            count += 1
        if isinstance(withdrawal.get("implant_removal_event"), Mapping):
            count += 1
    if isinstance(document.get("reinjury_design"), Mapping):
        count += 1
    intervention = document.get("intervention")
    if isinstance(intervention, Mapping) and intervention.get("implant_id") is not None:
        count += 1
    return count


def _regenerative_raw_occurrence_work(document: Mapping[str, Any]) -> int:
    base_work = sum(
        _sequence_length(document, key)
        for key in ("observations", "adverse_records", "organism_dispositions", "wound_dispositions", "requirements")
    )
    organism_slots = max(
        _sequence_length(document, "organisms"),
        _sequence_length(document, "organism_dispositions"),
    )
    site_slots = max(
        _sequence_length(document, "wound_sites"),
        _sequence_length(document, "wound_dispositions"),
    )
    terminal_replication = 7 * (organism_slots + site_slots)
    return base_work + terminal_replication


def _adapt_regenerative_repair_empirical(
    source_id: str,
    document: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    _preflight_only: bool = False,
    _cached_plan: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """Validate and plan once, then materialize only after aggregate acceptance."""
    if not _preflight_only and _cached_plan is None:
        plan = _adapt_regenerative_repair_empirical(
            source_id, document, pin, scope_id, _preflight_only=True,
        )
        return _adapt_regenerative_repair_empirical(
            source_id, document, pin, scope_id, _cached_plan=plan,
        )
    clone = (lambda value: value) if _preflight_only else copy.deepcopy
    if _cached_plan is not None:
        report = _cached_plan_current_report(document, _cached_plan, source_id, scope_id, pin, "regenerative-repair")
    else:
        if not isinstance(document, Mapping):
            raise ValueError(f"source {source_id} report must be a JSON object")
        raw_lifecycle_count = _regenerative_raw_lifecycle_item_count(
            document, MAX_REGENERATIVE_RAW_LIFECYCLE_ITEMS,
        )
        if raw_lifecycle_count > MAX_REGENERATIVE_RAW_LIFECYCLE_ITEMS:
            raise ValueError(
                f"source {source_id} raw regenerative-repair support/withdrawal/implant lifecycle items "
                f"exceed {MAX_REGENERATIVE_RAW_LIFECYCLE_ITEMS} before native validation"
            )
        raw_occurrence_work = _regenerative_raw_occurrence_work(document)
        raw_structural_count = _regenerative_raw_structural_lifecycle_count(document)
        if raw_structural_count * raw_occurrence_work > MAX_REGENERATIVE_RAW_LIFECYCLE_REPLICATION_WORK:
            raise ValueError(
                f"source {source_id} raw regenerative-repair lifecycle replication work "
                f"({raw_structural_count} x {raw_occurrence_work}) exceeds "
                f"{MAX_REGENERATIVE_RAW_LIFECYCLE_REPLICATION_WORK} before native validation"
            )
        if document.get("scope_id") != scope_id:
            raise ValueError(f"source {source_id} scope_id does not match its declared request scope label")
        if (
            document.get("analysis_kind") != REGENERATIVE_REPAIR_EMPIRICAL_ANALYSIS_KIND
            or document.get("scope_key") != REGENERATIVE_REPAIR_SCOPE_KEY
            or document.get("research_only") is not True
            or document.get("scope_provenance") != "declared_unverified"
            or document.get("scope_authenticated") is not False
            or document.get("biological_validation_status") != "not_established_by_this_tool"
        ):
            raise ValueError(f"source {source_id} has inconsistent regenerative-repair empirical identity")
        try:
            report = _validate_regenerative_repair_empirical_report(document, source_id=source_id)
        except (TypeError, AttributeError, KeyError, IndexError, OverflowError) as error:
            raise ValueError(f"source {source_id} regenerative-repair report is malformed: {error}") from error

    def pointers(registry: str, id_field: str) -> dict[str, str]:
        return {
            item[id_field]: f"/{registry}/{index}/{id_field}"
            for index, item in enumerate(report[registry])
        }

    def indexes(registry: str, id_field: str) -> dict[str, int]:
        return {item[id_field]: index for index, item in enumerate(report[registry])}

    strata = {item["stratum_id"]: item for item in report["strata"]}
    stratum_indexes = indexes("strata", "stratum_id")
    arms = {item["arm_id"]: item for item in report["arms"]}
    arm_indexes = indexes("arms", "arm_id")
    components = {item["component_id"]: item for item in report["assignment_components"]}
    component_indexes = {item["component_id"]: index for index, item in enumerate(report["assignment_components"])}
    organisms = {item["organism_id"]: item for item in report["organisms"]}
    organism_indexes = indexes("organisms", "organism_id")
    sites = {item["site_id"]: item for item in report["wound_sites"]}
    site_indexes = indexes("wound_sites", "site_id")
    organism_sites: dict[str, list[str]] = {}
    for site in report["wound_sites"]:
        organism_sites.setdefault(site["organism_id"], []).append(site["site_id"])
    for values in organism_sites.values():
        values.sort()
    organism_dispositions = {item["organism_id"]: item for item in report["organism_dispositions"]}
    organism_disposition_indexes = indexes("organism_dispositions", "organism_id")
    wound_dispositions = {item["site_id"]: item for item in report["wound_dispositions"]}
    wound_disposition_indexes = indexes("wound_dispositions", "site_id")
    requirements = {item["requirement_id"]: item for item in report["requirements"]}
    requirement_indexes = indexes("requirements", "requirement_id")
    assays = {item["assay_id"]: item for item in report["assays"]}
    assay_indexes = indexes("assays", "assay_id")
    qc_indexes = indexes("qc_records", "qc_id")
    qc_pointers = pointers("qc_records", "qc_id")
    observation_indexes = indexes("observations", "observation_id")
    observation_pointers = pointers("observations", "observation_id")
    observation_assessments = {
        item["observation_id"]: (index, item)
        for index, item in enumerate(report["observation_assessments"])
    }
    adverse_indexes = indexes("adverse_records", "adverse_id")
    adverse_pointers = pointers("adverse_records", "adverse_id")
    adverse_assessments = {
        item["adverse_id"]: (index, item)
        for index, item in enumerate(report["adverse_assessments"])
    }
    qc_by_assay: dict[str, list[Mapping[str, Any]]] = {}
    qc_assessments_by_assay: dict[str, list[Mapping[str, Any]]] = {}
    for item in report["qc_records"]:
        qc_by_assay.setdefault(item["assay_id"], []).append(item)
    for item in report["qc_assessments"]:
        qc_assessments_by_assay.setdefault(item["assay_id"], []).append(item)
    withdrawal_design = report["withdrawal_design"]
    reinjury_design = report["reinjury_design"]
    intervention = report["intervention"]
    target_scope = report["target_scope"]
    temporary_supports = [] if withdrawal_design is None else withdrawal_design["temporary_supports"]
    support_by_id = {item["support_id"]: item for item in temporary_supports}
    support_index_by_id = {item["support_id"]: index for index, item in enumerate(temporary_supports)}
    unassisted_supports = [item for item in temporary_supports if not item["persistent"]] or temporary_supports

    size_cache: dict[int, int] = {}

    def csize(value: Any) -> int:
        key = id(value)
        cached = size_cache.get(key)
        if cached is None:
            cached = len(_canonical_regenerative_json(value))
            size_cache[key] = cached
        return cached

    source_identifiers: list[tuple[str, Any, str | None]] = [
        ("model_class_ids", report["model_class"], "/model_class"),
        ("design_class_ids", report["design_class"], "/design_class"),
        ("species_ids", report["species_id"], "/species_id"),
        ("taxonomic_class_ids", report["taxonomic_class"], "/taxonomic_class"),
        ("target_tissue_ids", target_scope["target_tissue"], "/target_scope/target_tissue"),
        ("target_region_ids", target_scope["target_region"], "/target_scope/target_region"),
        ("intervention_ids", intervention["intervention_id"], "/intervention/intervention_id"),
        ("formulation_ids", intervention["formulation_id"], "/intervention/formulation_id"),
        ("implant_state_ids", intervention["implant_state"], "/intervention/implant_state"),
        ("implant_ids", intervention["implant_id"], "/intervention/implant_id"),
    ]
    if withdrawal_design is not None and withdrawal_design["implant_removal_event"] is not None:
        source_identifiers.append((
            "implant_removal_event_ids",
            withdrawal_design["implant_removal_event"]["event_id"],
            "/withdrawal_design/implant_removal_event/event_id",
        ))

    def stratum_identifiers(stratum_id: str) -> list[tuple[str, Any, str | None]]:
        index = stratum_indexes[stratum_id]
        stratum = strata[stratum_id]
        return [
            ("stratum_ids", stratum_id, f"/strata/{index}/stratum_id"),
            ("sex_ids", stratum["sex"], f"/strata/{index}/sex"),
            ("age_or_stage_ids", stratum["developmental_stage_or_age"], f"/strata/{index}/developmental_stage_or_age"),
        ]

    def arm_identifiers(arm_id: str) -> list[tuple[str, Any, str | None]]:
        index = arm_indexes[arm_id]
        arm = arms[arm_id]
        return [
            ("arm_ids", arm_id, f"/arms/{index}/arm_id"),
            ("arm_role_ids", arm["role"], f"/arms/{index}/role"),
            ("control_kind_ids", arm["control_kind"], f"/arms/{index}/control_kind"),
            ("design_mode_ids", arm["design_mode"], f"/arms/{index}/design_mode"),
        ]

    def site_identifiers(site_id: str) -> list[tuple[str, Any, str | None]]:
        index = site_indexes[site_id]
        site = sites[site_id]
        result: list[tuple[str, Any, str | None]] = [
            ("site_ids", site_id, f"/wound_sites/{index}/site_id"),
            ("anatomical_site_ids", site["anatomical_site"], f"/wound_sites/{index}/anatomical_site"),
        ]
        if site["pair_id"] is not None:
            result.append(("pair_ids", site["pair_id"], f"/wound_sites/{index}/pair_id"))
        geography = site["geography"]
        for target_index, target in enumerate(geography["spatial_targets"]):
            result.append((
                "spatial_target_ids", target,
                f"/wound_sites/{index}/geography/spatial_targets/{target_index}",
            ))
        for field, kind in (
            ("original_wound_boundary_id", "wound_boundary_ids"),
            ("current_wound_boundary_id", "wound_boundary_ids"),
            ("final_wound_boundary_id", "wound_boundary_ids"),
        ):
            result.append((kind, geography[field], f"/wound_sites/{index}/geography/{field}"))
        return result

    def mirror_pointer(kind: str, identifier: str | None, fallback: str) -> str | None:
        if identifier is None:
            return None
        if kind == "mirrors_requirement_ids" and identifier in requirement_indexes:
            return f"/requirements/{requirement_indexes[identifier]}/requirement_id"
        if kind == "mirrors_assay_ids" and identifier in assay_indexes:
            return f"/assays/{assay_indexes[identifier]}/assay_id"
        if kind == "mirrors_qc_ids" and identifier in qc_indexes:
            return f"/qc_records/{qc_indexes[identifier]}/qc_id"
        if kind == "mirrors_observation_ids" and identifier in observation_indexes:
            return f"/observations/{observation_indexes[identifier]}/observation_id"
        if kind == "mirrors_adverse_ids" and identifier in adverse_indexes:
            return f"/adverse_records/{adverse_indexes[identifier]}/adverse_id"
        return fallback

    def organism_identifiers(
        organism_id: str, cohort_kind: str, cohort_pointer: str,
    ) -> list[tuple[str, Any, str | None]]:
        index = organism_indexes[organism_id]
        organism = organisms[organism_id]
        result = [
            *stratum_identifiers(organism["stratum_id"]),
            *arm_identifiers(organism["arm_id"]),
            ("unit_ids", organism_id, f"/organisms/{index}/organism_id"),
            ("assignment_component_ids", organism["assignment_component_id"], f"/assignment_components/{component_indexes[organism['assignment_component_id']]}/component_id"),
            ("parent_allocation_ids", organism["parent_allocation_id"], (
                f"/organisms/{organism_indexes[organism['parent_allocation_id']]}/organism_id"
                if organism["parent_allocation_id"] in organism_indexes
                else f"/organisms/{index}/parent_allocation_id"
            )),
            ("exposure_allocation_class_ids", organism["exposure_allocation_class"], f"/organisms/{index}/exposure_allocation_class"),
            ("cohort_kind_ids", cohort_kind, cohort_pointer),
        ]
        if organism["injury_component_id"] is not None:
            result.append((
                "injury_component_ids", organism["injury_component_id"],
                f"/assignment_components/{component_indexes[organism['injury_component_id']]}/component_id",
            ))
        for field, kind in (
            ("cage_id", "cage_ids"), ("litter_id", "litter_ids"), ("housing_id", "housing_ids"),
            ("operator_id", "operator_ids"), ("injury_run_id", "injury_run_ids"),
        ):
            if organism[field] is not None:
                result.append((kind, organism[field], f"/organisms/{index}/{field}"))
        return result

    def disposition_identifiers(
        organism_disposition: Mapping[str, Any] | None,
        wound_disposition: Mapping[str, Any] | None,
    ) -> list[tuple[str, Any, str | None]]:
        result: list[tuple[str, Any, str | None]] = []
        if organism_disposition is not None:
            organism_id = organism_disposition["organism_id"]
            index = organism_disposition_indexes[organism_id]
            result.extend([
                ("organism_disposition_ids", organism_id, f"/organism_dispositions/{index}/organism_id"),
                ("disposition_category_ids", organism_disposition["category"], f"/organism_dispositions/{index}/category"),
            ])
            if organism_disposition["event_time"] is not None:
                event_time = _canonical_regenerative_number(organism_disposition["event_time"])
                result.extend([
                    ("disposition_event_time_ids", event_time, f"/organism_dispositions/{index}/event_time"),
                    ("timepoint_ids", event_time, f"/organism_dispositions/{index}/event_time"),
                ])
        if wound_disposition is not None:
            site_id = wound_disposition["site_id"]
            index = wound_disposition_indexes[site_id]
            result.extend([
                ("wound_disposition_ids", site_id, f"/wound_dispositions/{index}/site_id"),
                ("disposition_category_ids", wound_disposition["category"], f"/wound_dispositions/{index}/category"),
            ])
            if wound_disposition["event_time"] is not None:
                event_time = _canonical_regenerative_number(wound_disposition["event_time"])
                result.extend([
                    ("disposition_event_time_ids", event_time, f"/wound_dispositions/{index}/event_time"),
                    ("timepoint_ids", event_time, f"/wound_dispositions/{index}/event_time"),
                ])
        return result

    def terminal_lifecycle_identifiers() -> list[tuple[str, Any, str | None]]:
        result: list[tuple[str, Any, str | None]] = []
        if withdrawal_design is not None:
            result.append((
                "withdrawal_event_ids", withdrawal_design["withdrawal_event_id"],
                "/withdrawal_design/withdrawal_event_id",
            ))
            for index, support in enumerate(temporary_supports):
                result.append((
                    "support_ids", support["support_id"],
                    f"/withdrawal_design/temporary_supports/{index}/support_id",
                ))
                if support["implant_id"] is not None:
                    result.append((
                        "implant_ids", support["implant_id"],
                        f"/withdrawal_design/temporary_supports/{index}/implant_id",
                    ))
            persistent = withdrawal_design["persistent_support_durability"]
            if persistent is not None:
                result.append((
                    "persistent_phase_ids", persistent["persistent_phase_id"],
                    "/withdrawal_design/persistent_support_durability/persistent_phase_id",
                ))
            removal = withdrawal_design["implant_removal_event"]
            if removal is not None:
                result.append((
                    "implant_removal_event_ids", removal["event_id"],
                    "/withdrawal_design/implant_removal_event/event_id",
                ))
            time_values = [
                withdrawal_design["actual_final_administration_time"],
                withdrawal_design["administration_withdrawal_time"],
                withdrawal_design["temporary_support_removal_time"],
                withdrawal_design["final_horizon"],
                *withdrawal_design["post_withdrawal_times"],
                *withdrawal_design["post_withdrawal_elapsed_times"],
            ]
            for timestamp in time_values:
                if timestamp is not None:
                    result.append((
                        "timepoint_ids", _canonical_regenerative_number(timestamp),
                        "/withdrawal_design",
                    ))
        if reinjury_design is not None:
            result.append((
                "reinjury_challenge_ids", reinjury_design["challenge_id"],
                "/reinjury_design/challenge_id",
            ))
            for timestamp in reinjury_design["post_reinjury_times"]:
                result.append((
                    "timepoint_ids", _canonical_regenerative_number(timestamp),
                    "/reinjury_design/post_reinjury_times",
                ))
        return result

    def requirement_identifiers(requirement: Mapping[str, Any]) -> list[tuple[str, Any, str | None]]:
        index = requirement_indexes[requirement["requirement_id"]]
        result: list[tuple[str, Any, str | None]] = [
            ("requirement_ids", requirement["requirement_id"], f"/requirements/{index}/requirement_id"),
            ("role_ids", requirement["role"], f"/requirements/{index}/role"),
            ("collection_mode_ids", requirement["collection_mode"], f"/requirements/{index}/collection_mode"),
            ("mechanical_endpoint_kind_ids", requirement["mechanical_endpoint_kind"], f"/requirements/{index}/mechanical_endpoint_kind"),
            ("challenge_kind_ids", requirement["challenge_kind"], f"/requirements/{index}/challenge_kind"),
        ]
        if requirement["mirrors_requirement_id"] is not None:
            result.append((
                "mirrors_requirement_ids", requirement["mirrors_requirement_id"],
                mirror_pointer(
                    "mirrors_requirement_ids", requirement["mirrors_requirement_id"],
                    f"/requirements/{index}/mirrors_requirement_id",
                ),
            ))
        if requirement["withdrawal_event_id"] is not None:
            result.append((
                "withdrawal_event_ids", requirement["withdrawal_event_id"],
                f"/requirements/{index}/withdrawal_event_id",
            ))
        if requirement["persistent_phase_id"] is not None:
            result.append((
                "persistent_phase_ids", requirement["persistent_phase_id"],
                f"/requirements/{index}/persistent_phase_id",
            ))
        return result

    def assay_identifiers(assay: Mapping[str, Any]) -> list[tuple[str, Any, str | None]]:
        index = assay_indexes[assay["assay_id"]]
        result: list[tuple[str, Any, str | None]] = [
            ("assay_ids", assay["assay_id"], f"/assays/{index}/assay_id"),
            ("assay_kind_ids", assay["kind"], f"/assays/{index}/kind"),
            ("measurement_target_ids", assay["measurement_target"], f"/assays/{index}/measurement_target"),
            ("assay_spatial_target_ids", assay["spatial_target"], f"/assays/{index}/spatial_target"),
            ("qc_profile_ids", assay["qc_profile"], f"/assays/{index}/qc_profile"),
        ]
        if assay["mirrors_assay_id"] is not None:
            result.append((
                "mirrors_assay_ids", assay["mirrors_assay_id"],
                mirror_pointer("mirrors_assay_ids", assay["mirrors_assay_id"], f"/assays/{index}/mirrors_assay_id"),
            ))
        return result

    def qc_identifiers(assay_id: str) -> list[tuple[str, Any, str | None]]:
        result: list[tuple[str, Any, str | None]] = []
        for qc in qc_by_assay.get(assay_id, ()):
            index = qc_indexes[qc["qc_id"]]
            result.append(("qc_ids", qc["qc_id"], f"/qc_records/{index}/qc_id"))
            if qc["mirrors_qc_id"] is not None:
                result.append((
                    "mirrors_qc_ids", qc["mirrors_qc_id"],
                    mirror_pointer("mirrors_qc_ids", qc["mirrors_qc_id"], f"/qc_records/{index}/mirrors_qc_id"),
                ))
        return result

    def batch_identifiers(registry: str, index: int, record: Mapping[str, Any]) -> list[tuple[str, Any, str | None]]:
        result: list[tuple[str, Any, str | None]] = []
        for field in ("assay_batch_ids", "imaging_batch_ids", "pathology_batch_ids", "mechanics_batch_ids"):
            for batch_index, identifier in enumerate(record[field]):
                result.append((field, identifier, f"/{registry}/{index}/{field}/{batch_index}"))
        return result

    def lifecycle_identifiers(
        registry: str, index: int, record: Mapping[str, Any], requirement: Mapping[str, Any],
    ) -> list[tuple[str, Any, str | None]]:
        result: list[tuple[str, Any, str | None]] = []
        withdrawal_id = record.get("withdrawal_event_id") or requirement["withdrawal_event_id"]
        if withdrawal_id is not None:
            result.append(("withdrawal_event_ids", withdrawal_id, "/withdrawal_design/withdrawal_event_id"))
            if withdrawal_design is not None:
                if record.get("persistent_phase_id") is not None or requirement["persistent_phase_id"] is not None:
                    persistent_ids = set(record.get("persistent_support_ids", ()))
                    if persistent_ids:
                        supports = [support_by_id[support_id] for support_id in sorted(persistent_ids) if support_id in support_by_id]
                    else:
                        supports = [item for item in temporary_supports if item["persistent"]]
                else:
                    supports = unassisted_supports
                for support in supports:
                    support_index = support_index_by_id[support["support_id"]]
                    result.append((
                        "support_ids", support["support_id"],
                        f"/withdrawal_design/temporary_supports/{support_index}/support_id",
                    ))
                    if support["implant_id"] is not None:
                        result.append((
                            "implant_ids", support["implant_id"],
                            f"/withdrawal_design/temporary_supports/{support_index}/implant_id",
                        ))
                removal_event = withdrawal_design["implant_removal_event"]
                if removal_event is not None and record.get("persistent_phase_id") is None:
                    result.append((
                        "implant_removal_event_ids", removal_event["event_id"],
                        "/withdrawal_design/implant_removal_event/event_id",
                    ))
        persistent_phase = record.get("persistent_phase_id") or requirement["persistent_phase_id"]
        if persistent_phase is not None:
            result.append((
                "persistent_phase_ids", persistent_phase,
                "/withdrawal_design/persistent_support_durability/persistent_phase_id",
            ))
        if requirement["challenge_kind"] == "reinjury" and reinjury_design is not None:
            result.append((
                "reinjury_challenge_ids", reinjury_design["challenge_id"],
                "/reinjury_design/challenge_id",
            ))
        return result

    def compact_arm(arm: Mapping[str, Any]) -> dict[str, Any]:
        return {
            "arm_id": arm["arm_id"], "role": arm["role"], "control_kind": arm["control_kind"],
            "design_mode": arm["design_mode"], "provenance_kind": provenance_kind(arm),
        }

    def compact_stratum(stratum: Mapping[str, Any]) -> dict[str, Any]:
        return {
            "stratum_id": stratum["stratum_id"], "species_id": stratum["species_id"],
            "taxonomic_class": stratum["taxonomic_class"], "strain_or_model": stratum["strain_or_model"],
            "sex": stratum["sex"], "developmental_stage_or_age": stratum["developmental_stage_or_age"],
            "comorbidity": stratum["comorbidity"], "injury_type": stratum["injury_type"],
            "injury_depth": stratum["injury_depth"], "injury_size": stratum["injury_size"],
            "anatomical_site": stratum["anatomical_site"], "regenerative_stage": stratum["regenerative_stage"],
            "follow_up_context": stratum["follow_up_context"], "provenance_kind": provenance_kind(stratum),
        }

    def compact_organism(organism: Mapping[str, Any]) -> dict[str, Any]:
        return {
            "organism_id": organism["organism_id"], "stratum_id": organism["stratum_id"],
            "arm_id": organism["arm_id"], "cohort_kind": organism["cohort_kind"],
            "exposure_allocation_class": organism["exposure_allocation_class"],
            "design_record_id": organism["design_record_id"],
            "parent_allocation_id": organism["parent_allocation_id"],
            "selected_for_terminal_cohort": organism["selected_for_terminal_cohort"],
            "assignment_component_id": organism["assignment_component_id"],
            "injury_component_id": organism["injury_component_id"],
            "cage_id": organism["cage_id"], "litter_id": organism["litter_id"],
            "housing_id": organism["housing_id"], "operator_id": organism["operator_id"],
            "injury_run_id": organism["injury_run_id"], "enrolled": organism["enrolled"],
            "allocated": organism["allocated"], "treated": organism["treated"],
            "randomized": organism["randomized"], "sham_procedure": organism["sham_procedure"],
            "research_biopsy": organism["research_biopsy"], "necropsy": organism["necropsy"],
            "provenance_kind": provenance_kind(organism),
        }

    def compact_site(site: Mapping[str, Any]) -> dict[str, Any]:
        return {
            "site_id": site["site_id"], "organism_id": site["organism_id"],
            "stratum_id": site["stratum_id"], "arm_id": site["arm_id"],
            "site_role": site["site_role"], "anatomical_site": site["anatomical_site"],
            "injury_type": site["injury_type"], "injury_depth": site["injury_depth"],
            "injury_size": site["injury_size"], "injury_run_id": site["injury_run_id"],
            "pair_id": site["pair_id"], "paired_site_id": site["paired_site_id"],
            "geography": clone(site["geography"]), "provenance_kind": provenance_kind(site),
        }

    def compact_requirement(requirement: Mapping[str, Any]) -> dict[str, Any]:
        return {
            "requirement_id": requirement["requirement_id"], "domain": requirement["domain"],
            "role": requirement["role"], "arm_id": requirement["arm_id"],
            "stratum_id": requirement["stratum_id"], "cohort_kind": requirement["cohort_kind"],
            "native_unit": requirement["native_unit"], "collection_mode": requirement["collection_mode"],
            "mechanical_endpoint_kind": requirement["mechanical_endpoint_kind"],
            "schedule": clone(requirement["schedule"]),
            "challenge_kind": requirement["challenge_kind"],
            "withdrawal_event_id": requirement["withdrawal_event_id"],
            "persistent_phase_id": requirement["persistent_phase_id"],
            "mirrors_requirement_id": requirement["mirrors_requirement_id"],
            "provenance_kind": provenance_kind(requirement),
        }

    def compact_assay(assay: Mapping[str, Any]) -> dict[str, Any]:
        return {
            "assay_id": assay["assay_id"], "domain": assay["domain"], "kind": assay["kind"],
            "quantitative": assay["quantitative"], "matrix_appropriate": assay["matrix_appropriate"],
            "measurement_target": assay["measurement_target"], "assay_principle": assay["assay_principle"],
            "spatial_target": assay["spatial_target"],
            "host_target_connection": assay["host_target_connection"],
            "response_or_challenge": assay["response_or_challenge"],
            "mechanical_endpoint_kind": assay["mechanical_endpoint_kind"],
            "signal_to_claimed_endpoint_relation": assay["signal_to_claimed_endpoint_relation"],
            "origin_evidence_modality": assay["origin_evidence_modality"],
            "qc_profile": assay["qc_profile"], "mirrors_assay_id": assay["mirrors_assay_id"],
            "provenance_kind": provenance_kind(assay),
        }

    def provenance_kind(value: Mapping[str, Any] | None) -> str | None:
        return None if value is None else value["provenance"]["record_kind"]

    def compact_assignment_component(component: Mapping[str, Any] | None) -> dict[str, Any] | None:
        if component is None:
            return None
        return {
            "component_id": component["component_id"], "arm_id": component["arm_id"],
            "stratum_id": component["stratum_id"], "component_kind": component["component_kind"],
            "provenance_kind": provenance_kind(component),
        }

    def compact_disposition(record: Mapping[str, Any] | None) -> dict[str, Any] | None:
        if record is None:
            return None
        result = {
            "category": record["category"], "event_time": record["event_time"],
            "terminal_prescheduled": record["terminal_prescheduled"], "reason": record["reason"],
            "provenance_kind": provenance_kind(record),
        }
        if "organism_id" in record:
            result["organism_id"] = record["organism_id"]
        if "site_id" in record:
            result["site_id"] = record["site_id"]
        return result

    def compact_withdrawal(design: Mapping[str, Any] | None) -> dict[str, Any] | None:
        if design is None:
            return None
        persistent = design["persistent_support_durability"]
        removal = design["implant_removal_event"]
        return {
            "withdrawal_event_id": design["withdrawal_event_id"],
            "actual_final_administration_time": design["actual_final_administration_time"],
            "administration_withdrawal_time": design["administration_withdrawal_time"],
            "administration_cessation_status": design["administration_cessation_status"],
            "temporary_support_used": design["temporary_support_used"],
            "temporary_support_removal_time": design["temporary_support_removal_time"],
            "persistent_implant": design["persistent_implant"],
            "temporary_supports": [
                {
                    "support_id": item["support_id"], "support_kind": item["support_kind"],
                    "implant_id": item["implant_id"],
                    "removal_or_completion_time": item["removal_or_completion_time"],
                    "persistent": item["persistent"], "provenance_kind": provenance_kind(item),
                }
                for item in design["temporary_supports"]
            ],
            "persistent_support_durability": None if persistent is None else {
                "persistent_phase_id": persistent["persistent_phase_id"],
                "origin_time": persistent["origin_time"],
                "post_withdrawal_times": persistent["post_withdrawal_times"],
                "post_withdrawal_elapsed_times": persistent["post_withdrawal_elapsed_times"],
                "final_horizon": persistent["final_horizon"],
                "persistent_support_ids": persistent["persistent_support_ids"],
                "control_scope_ids": persistent["control_scope_ids"],
                "provenance_kind": provenance_kind(persistent),
            },
            "implant_removal_event": None if removal is None else {
                "event_id": removal["event_id"], "implant_id": removal["implant_id"],
                "removal_time": removal["removal_time"], "provenance_kind": provenance_kind(removal),
            },
            "post_withdrawal_times": design["post_withdrawal_times"],
            "post_withdrawal_elapsed_times": design["post_withdrawal_elapsed_times"],
            "final_horizon": design["final_horizon"],
            "control_scope_ids": design["control_scope_ids"],
            "provenance_kind": provenance_kind(design),
        }

    def compact_reinjury(design: Mapping[str, Any] | None) -> dict[str, Any] | None:
        if design is None:
            return None
        return {
            "challenge_id": design["challenge_id"], "challenge_time": design["challenge_time"],
            "post_reinjury_times": design["post_reinjury_times"],
            "control_scope_ids": design["control_scope_ids"],
            "provenance_kind": provenance_kind(design),
        }

    def compact_analysis(row: Mapping[str, Any] | None) -> dict[str, Any] | None:
        if row is None:
            return None
        return {
            "requirement_id": row["requirement_id"], "role": row["role"], "arm_id": row["arm_id"],
            "stratum_id": row["stratum_id"], "cohort_kind": row["cohort_kind"], "time": row["time"],
            "allocation_n": row["allocation_n"], "analysis_n": row["analysis_n"],
            "analysis_independent_component_n": row["analysis_independent_component_n"],
            "explicitly_excluded_organism_ids": row["explicitly_excluded_organism_ids"],
            "missing_or_unknown_organism_ids": row["missing_or_unknown_organism_ids"],
            "support_incompatible_organism_ids": row["support_incompatible_organism_ids"],
            "analysis_status": row["analysis_status"], "null_semantics": row["null_semantics"],
        }

    def compact_occurrence_binding(
        organism: Mapping[str, Any],
        site: Mapping[str, Any] | None,
        requirement: Mapping[str, Any],
        observation: Mapping[str, Any] | None,
        record: Mapping[str, Any] | None,
        assessment: Mapping[str, Any] | None,
        component: Mapping[str, Any] | None,
        injury_component: Mapping[str, Any] | None,
        organism_disposition: Mapping[str, Any] | None,
        wound_disposition: Mapping[str, Any] | None,
        assay: Mapping[str, Any] | None,
        qc_assessments: Sequence[Mapping[str, Any]],
        requirement_time: Mapping[str, Any] | None,
        analysis_row: Mapping[str, Any] | None,
    ) -> dict[str, Any]:
        subject = observation if observation is not None else record
        assert subject is not None and assessment is not None
        return {
            "population_and_design": {
                "model_class": report["model_class"], "design_class": report["design_class"],
                "species_id": report["species_id"], "taxonomic_class": report["taxonomic_class"],
                "target_tissue": target_scope["target_tissue"], "target_region": target_scope["target_region"],
            },
            "arm": compact_arm(arms[organism["arm_id"]]),
            "stratum": compact_stratum(strata[organism["stratum_id"]]),
            "organism": compact_organism(organism),
            "wound_site": None if site is None else compact_site(site),
            "intervention": clone(intervention),
            "requirement": compact_requirement(requirement),
            "assay": None if assay is None else compact_assay(assay),
            "qc_assessments": [
                {
                    "qc_id": item["qc_id"], "assay_id": item["assay_id"], "component": item["component"],
                    "declared_status": item["declared_status"], "record_kind": item["record_kind"],
                    "direct_empirical": item["direct_empirical"], "direct_measurement": item["direct_measurement"],
                }
                for item in qc_assessments
            ],
            "requirement_time_accounting": clone(requirement_time),
            "analysis_denominator": compact_analysis(analysis_row),
            "assignment_component": compact_assignment_component(component),
            "injury_component": compact_assignment_component(injury_component),
            "organism_disposition": compact_disposition(organism_disposition),
            "wound_disposition": compact_disposition(wound_disposition),
            "withdrawal_design": compact_withdrawal(withdrawal_design),
            "reinjury_design": compact_reinjury(reinjury_design),
            "provenance_kind": provenance_kind(subject),
            "observation_or_adverse_record": clone(subject),
            "observation_or_adverse_assessment": clone(assessment),
        }

    def phase_and_time_identifiers(
        registry: str, index: int, record: Mapping[str, Any], requirement: Mapping[str, Any],
    ) -> list[tuple[str, Any, str | None]]:
        result: list[tuple[str, Any, str | None]] = []
        if "phase" in record:
            result.append(("phase_ids", record["phase"], f"/{registry}/{index}/phase"))
        else:
            phase = record.get("record_timing")
            for entry in requirement["schedule"]:
                if entry["time"] == record["scheduled_time"]:
                    phase = entry["phase"]
                    break
            if phase is not None:
                result.append(("phase_ids", phase, f"/{registry}/{index}/record_timing"))
        result.append((
            "timepoint_ids", _canonical_regenerative_number(record["scheduled_time"]),
            f"/{registry}/{index}/scheduled_time",
        ))
        result.append((
            "durability_status_ids", record["durability_status"],
            f"/{registry}/{index}/durability_status",
        ))
        result.append((
            "provenance_kind_ids", record["provenance"]["record_kind"],
            f"/{registry}/{index}/provenance/record_kind",
        ))
        return result

    def domain_inventory_add(
        identifiers: dict[str, set[str]],
        backfill_pointers: dict[str, dict[str, str]],
        kind: str,
        identifier: Any,
        pointer: str | None,
    ) -> None:
        if identifier is None or pointer is None:
            return
        identifiers[kind].add(identifier)
        backfill_pointers[kind].setdefault(identifier, pointer)

    def provenance_status(record_kind: str, *, measured: bool) -> str:
        if not measured:
            return "insufficient"
        if record_kind == "synthetic":
            return "synthetic_declared"
        if record_kind in ("derived", "model", "qc_only"):
            return "inferred_only"
        return "measured_declared" if record_kind == "measured" else "insufficient"

    def coverage_fields(native_status: str, eligible: bool, codes: Sequence[str]) -> dict[str, Any]:
        if eligible and native_status in _NATIVE_MEASURED_IDENTIFIER_STATUSES:
            coverage_status = "measured_complete"
        elif native_status == "synthetic_declared":
            coverage_status = "synthetic"
        elif native_status == "inferred_only":
            coverage_status = "inferred"
        elif native_status == "not_assessed":
            coverage_status = "not_assessed"
        else:
            coverage_status = "insufficient"
        return _coverage_eligibility_fields(native_status, eligible, codes, coverage_status)

    def json_stats(value: Any) -> tuple[int, int, int]:
        nodes = 0
        max_depth = 0
        string_bytes = 0
        pending = [(value, 1)]
        while pending:
            current, depth = pending.pop()
            nodes += 1
            max_depth = max(max_depth, depth)
            if isinstance(current, str):
                string_bytes += len(current.encode("utf-8"))
            elif isinstance(current, Mapping):
                for key, child in current.items():
                    if isinstance(key, str):
                        string_bytes += len(key.encode("utf-8"))
                    pending.append((child, depth + 1))
            elif isinstance(current, Sequence) and not isinstance(current, (str, bytes, bytearray)):
                pending.extend((child, depth + 1) for child in current)
        return nodes, max_depth, string_bytes

    batch_reference_count = sum(
        len(record[field])
        for record in (*report["observations"], *report["adverse_records"])
        for field in ("assay_batch_ids", "imaging_batch_ids", "pathology_batch_ids", "mechanics_batch_ids")
    )
    schedule_entry_count = sum(len(requirement["schedule"]) for requirement in report["requirements"])
    support_count = 0 if withdrawal_design is None else len(withdrawal_design["temporary_supports"])
    support_episode_count = support_count + (0 if withdrawal_design is None else 1) + (
        0 if withdrawal_design is None or withdrawal_design["persistent_support_durability"] is None else 1
    ) + (0 if withdrawal_design is None or withdrawal_design["implant_removal_event"] is None else 1) + (
        0 if reinjury_design is None else 1
    )
    mirror_count = 0
    for requirement in report["requirements"]:
        mirror_count += requirement["mirrors_requirement_id"] is not None
    for assay in report["assays"]:
        mirror_count += assay["mirrors_assay_id"] is not None
    for qc in report["qc_records"]:
        mirror_count += qc["mirrors_qc_id"] is not None
    for observation in report["observations"]:
        mirror_count += observation["mirrors_observation_id"] is not None
    for adverse in report["adverse_records"]:
        mirror_count += adverse["mirrors_adverse_id"] is not None
    comparison_count = sum(
        len(report["domain_summaries"][domain]["requirement_time_accounting"])
        for domain in REGENERATIVE_REPAIR_EMPIRICAL_DOMAINS.values()
    )
    analysis_denominator_count = sum(
        len(report["domain_summaries"][domain]["analysis_denominators"])
        for domain in REGENERATIVE_REPAIR_EMPIRICAL_DOMAINS.values()
    )
    json_nodes, json_nesting, json_string_bytes = json_stats(report)

    domain_preflight_plans: dict[str, Any] = {} if _cached_plan is None else _cached_plan["domains"]
    adapter_resource_usage = None if _cached_plan is None else _cached_plan["resource_usage"]
    planned_status_records = 0
    planned_occurrence_total = 0
    inventory_by_domain: dict[str, dict[str, set[str]]] = {}
    preview_domains: list[dict[str, Any]] = []
    domains = []

    for ledger_key, domain in REGENERATIVE_REPAIR_EMPIRICAL_DOMAINS.items():
        entry = report["evidence_ledger"][ledger_key]
        gate = report["evidence_gates"][domain]
        summary = report["domain_summaries"][domain]
        domain_requirements = [item for item in report["requirements"] if item["domain"] == domain]
        domain_assays = [item for item in report["assays"] if item["domain"] == domain]
        domain_observations = [item for item in report["observations"] if item["domain"] == domain]
        domain_adverse_records = [item for item in report["adverse_records"] if item["domain"] == domain]
        domain_qc_records = [item for item in report["qc_records"] if assays[item["assay_id"]]["domain"] == domain]
        domain_qc_assessments = [item for item in report["qc_assessments"] if assays[item["assay_id"]]["domain"] == domain]
        selected_organism_ids = sorted({
            organism_id
            for row in summary["cohort_accounting"]
            for organism_id in row["organism_ids"]
        })
        selected_scopes = sorted({(row["arm_id"], row["stratum_id"]) for row in summary["cohort_accounting"]})
        identifiers: dict[str, set[str]] = {
            "region_ids": set(), "locus_ids": set(), "axis_ids": set(),
            **{kind: set() for kind in REGENERATIVE_SELECTOR_KINDS},
        }
        backfill_pointers: dict[str, dict[str, str]] = {kind: {} for kind in REGENERATIVE_SELECTOR_KINDS}

        def inventory_add(kind: str, identifier: Any, pointer: str | None) -> None:
            domain_inventory_add(identifiers, backfill_pointers, kind, identifier, pointer)

        for kind, identifier, pointer in source_identifiers:
            inventory_add(kind, identifier, pointer)
        for requirement in domain_requirements:
            for kind, identifier, pointer in requirement_identifiers(requirement):
                inventory_add(kind, identifier, pointer)
            requirement_index = requirement_indexes[requirement["requirement_id"]]
            inventory_add("stratum_ids", requirement["stratum_id"], f"/requirements/{requirement_index}/stratum_id")
            inventory_add("arm_ids", requirement["arm_id"], f"/requirements/{requirement_index}/arm_id")
            for schedule_index, schedule_entry in enumerate(requirement["schedule"]):
                inventory_add("phase_ids", schedule_entry["phase"], f"/requirements/{requirement_index}/schedule/{schedule_index}/phase")
                inventory_add(
                    "timepoint_ids", _canonical_regenerative_number(schedule_entry["time"]),
                    f"/requirements/{requirement_index}/schedule/{schedule_index}/time",
                )
        for assay in domain_assays:
            for kind, identifier, pointer in assay_identifiers(assay):
                inventory_add(kind, identifier, pointer)
        for qc in domain_qc_records:
            inventory_add("qc_ids", qc["qc_id"], qc_pointers[qc["qc_id"]])
            if qc["mirrors_qc_id"] is not None:
                inventory_add("mirrors_qc_ids", qc["mirrors_qc_id"], f"/qc_records/{qc_indexes[qc['qc_id']]}/mirrors_qc_id")
        for organism_id in selected_organism_ids:
            organism = organisms[organism_id]
            for kind, identifier, pointer in organism_identifiers(
                organism_id, organism["cohort_kind"], f"/organisms/{organism_indexes[organism_id]}/cohort_kind",
            ):
                inventory_add(kind, identifier, pointer)
            inventory_add(
                "organism_disposition_ids", organism_id,
                f"/organism_dispositions/{organism_disposition_indexes[organism_id]}/organism_id",
            )
            if organism_id in organism_dispositions:
                disposition = organism_dispositions[organism_id]
                inventory_add(
                    "disposition_category_ids", disposition["category"],
                    f"/organism_dispositions/{organism_disposition_indexes[organism_id]}/category",
                )
            for site_id in organism_sites.get(organism_id, ()):
                for kind, identifier, pointer in site_identifiers(site_id):
                    inventory_add(kind, identifier, pointer)
                if site_id in wound_dispositions:
                    disposition = wound_dispositions[site_id]
                    inventory_add(
                        "wound_disposition_ids", site_id,
                        f"/wound_dispositions/{wound_disposition_indexes[site_id]}/site_id",
                    )
                    inventory_add(
                        "disposition_category_ids", disposition["category"],
                        f"/wound_dispositions/{wound_disposition_indexes[site_id]}/category",
                    )
        for arm_id, stratum_id in selected_scopes:
            for kind, identifier, pointer in arm_identifiers(arm_id):
                inventory_add(kind, identifier, pointer)
            for kind, identifier, pointer in stratum_identifiers(stratum_id):
                inventory_add(kind, identifier, pointer)
        for observation in domain_observations:
            index = observation_indexes[observation["observation_id"]]
            requirement = requirements[observation["requirement_id"]]
            assay = assays[observation["assay_id"]]
            for kind, identifier, pointer in requirement_identifiers(requirement):
                inventory_add(kind, identifier, pointer)
            for kind, identifier, pointer in assay_identifiers(assay):
                inventory_add(kind, identifier, pointer)
            for kind, identifier, pointer in qc_identifiers(assay["assay_id"]):
                inventory_add(kind, identifier, pointer)
            for kind, identifier, pointer in batch_identifiers("observations", index, observation):
                inventory_add(kind, identifier, pointer)
            inventory_add("observation_ids", observation["observation_id"], observation_pointers[observation["observation_id"]])
            if observation["mirrors_observation_id"] is not None:
                inventory_add("mirrors_observation_ids", observation["mirrors_observation_id"], f"/observations/{index}/mirrors_observation_id")
            for kind, identifier, pointer in phase_and_time_identifiers("observations", index, observation, requirement):
                inventory_add(kind, identifier, pointer)
            inventory_add("technical_artifact_kind_ids", observation["technical_artifact_kind"], f"/observations/{index}/technical_artifact_kind")
            for flag_name in sorted(observation["flags"]):
                if observation["flags"][flag_name]:
                    inventory_add("flag_ids", flag_name, f"/observations/{index}/flags/{flag_name}")
        for record in domain_adverse_records:
            index = adverse_indexes[record["adverse_id"]]
            requirement = requirements[record["requirement_id"]]
            assay = assays[record["assay_id"]]
            for kind, identifier, pointer in requirement_identifiers(requirement):
                inventory_add(kind, identifier, pointer)
            for kind, identifier, pointer in assay_identifiers(assay):
                inventory_add(kind, identifier, pointer)
            for kind, identifier, pointer in qc_identifiers(assay["assay_id"]):
                inventory_add(kind, identifier, pointer)
            for kind, identifier, pointer in batch_identifiers("adverse_records", index, record):
                inventory_add(kind, identifier, pointer)
            inventory_add("adverse_ids", record["adverse_id"], adverse_pointers[record["adverse_id"]])
            if record["mirrors_adverse_id"] is not None:
                inventory_add("mirrors_adverse_ids", record["mirrors_adverse_id"], f"/adverse_records/{index}/mirrors_adverse_id")
            for kind, identifier, pointer in phase_and_time_identifiers("adverse_records", index, record, requirement):
                inventory_add(kind, identifier, pointer)
            for outcome_index, outcome in enumerate(record["outcomes"]):
                inventory_add("adverse_outcome_ids", outcome["outcome"], f"/adverse_records/{index}/outcomes/{outcome_index}/outcome")
        summary_pointer = _pointer_token(domain)
        for row_index, row in enumerate(summary["requirement_time_accounting"]):
            if "analysis_inclusion_status" in row:
                inventory_add(
                    "analysis_inclusion_status_ids", row["analysis_inclusion_status"],
                    f"/domain_summaries/{summary_pointer}/requirement_time_accounting/{row_index}/analysis_inclusion_status",
                )
        for row_index, row in enumerate(summary["analysis_denominators"]):
            inventory_add(
                "analysis_status_ids", row["analysis_status"],
                f"/domain_summaries/{summary_pointer}/analysis_denominators/{row_index}/analysis_status",
            )
        if domain == EMPIRICAL_REGENERATIVE_D7:
            if withdrawal_design is not None:
                inventory_add("withdrawal_event_ids", withdrawal_design["withdrawal_event_id"], "/withdrawal_design/withdrawal_event_id")
                for support_index, support in enumerate(withdrawal_design["temporary_supports"]):
                    inventory_add("support_ids", support["support_id"], f"/withdrawal_design/temporary_supports/{support_index}/support_id")
                persistent = withdrawal_design["persistent_support_durability"]
                if persistent is not None:
                    inventory_add("persistent_phase_ids", persistent["persistent_phase_id"], "/withdrawal_design/persistent_support_durability/persistent_phase_id")
                removal = withdrawal_design["implant_removal_event"]
                if removal is not None:
                    inventory_add("implant_removal_event_ids", removal["event_id"], "/withdrawal_design/implant_removal_event/event_id")
            if reinjury_design is not None:
                inventory_add("reinjury_challenge_ids", reinjury_design["challenge_id"], "/reinjury_design/challenge_id")
        inventory_by_domain[domain] = identifiers

        for kind, identifiers_map, prefix, id_field in (
            ("mirrors_requirement_ids", requirement_indexes, "requirements", "requirement_id"),
            ("mirrors_assay_ids", assay_indexes, "assays", "assay_id"),
            ("mirrors_qc_ids", qc_indexes, "qc_records", "qc_id"),
            ("mirrors_observation_ids", observation_indexes, "observations", "observation_id"),
            ("mirrors_adverse_ids", adverse_indexes, "adverse_records", "adverse_id"),
            ("arm_ids", arm_indexes, "arms", "arm_id"),
            ("stratum_ids", stratum_indexes, "strata", "stratum_id"),
        ):
            for identifier in list(backfill_pointers[kind]):
                target_index = identifiers_map.get(identifier)
                if target_index is not None:
                    backfill_pointers[kind][identifier] = f"/{prefix}/{target_index}/{id_field}"
        for identifier in list(backfill_pointers["parent_allocation_ids"]):
            target_index = organism_indexes.get(identifier)
            if target_index is not None:
                backfill_pointers["parent_allocation_ids"][identifier] = f"/organisms/{target_index}/organism_id"
        if withdrawal_design is not None:
            withdrawal_pointer = "/withdrawal_design/withdrawal_event_id"
            for identifier in list(backfill_pointers["withdrawal_event_ids"]):
                backfill_pointers["withdrawal_event_ids"][identifier] = withdrawal_pointer
            if withdrawal_design["persistent_support_durability"] is not None:
                persistent_pointer = "/withdrawal_design/persistent_support_durability/persistent_phase_id"
                for identifier in list(backfill_pointers["persistent_phase_ids"]):
                    backfill_pointers["persistent_phase_ids"][identifier] = persistent_pointer
            if withdrawal_design["implant_removal_event"] is not None:
                removal_pointer = "/withdrawal_design/implant_removal_event/event_id"
                for identifier in list(backfill_pointers["implant_removal_event_ids"]):
                    backfill_pointers["implant_removal_event_ids"][identifier] = removal_pointer
        if reinjury_design is not None:
            for identifier in list(backfill_pointers["reinjury_challenge_ids"]):
                backfill_pointers["reinjury_challenge_ids"][identifier] = "/reinjury_design/challenge_id"

        requirement_time_rows = summary["requirement_time_accounting"]
        requirement_time_lookup: dict[tuple[str, str, str, Any], tuple[int, Mapping[str, Any]]] = {}
        for row_index, row in enumerate(requirement_time_rows):
            requirement_time_lookup[(
                row["requirement_id"], row["organism_id"], row["site_id"], row["time"],
            )] = (row_index, row)
        analysis_lookup: dict[tuple[str, str, str, Any], tuple[int, Mapping[str, Any]]] = {}
        for row_index, row in enumerate(summary["analysis_denominators"]):
            analysis_lookup[(
                row["requirement_id"], row["arm_id"], row["stratum_id"], row["time"],
            )] = (row_index, row)

        domain_occurrence_plans: list[dict[str, Any]] = []
        planned_backfill_statuses = 0
        covered: set[tuple[str, str]] = set()
        id_statuses: list[dict[str, Any]] = []
        selector_occurrence_count = 0

        def emit_occurrence(
            occurrence_id: str,
            origin: str,
            native_status: str,
            record_kind: str,
            eligible: bool,
            codes: Sequence[str],
            context: Any,
            occurrence_identifiers: Sequence[tuple[str, Any, str | None]],
            lower_bound: int = 0,
        ) -> None:
            nonlocal selector_occurrence_count
            unique_identifiers = sorted(
                {
                    (kind, identifier, pointer)
                    for kind, identifier, pointer in occurrence_identifiers
                    if identifier is not None and pointer is not None
                }
            )
            for kind, identifier, pointer in unique_identifiers:
                inventory_add(kind, identifier, pointer)
                covered.add((kind[:-1], identifier))
            if _preflight_only:
                domain_occurrence_plans.append({
                    "occurrence_id": occurrence_id,
                    "identifiers": unique_identifiers,
                })
            else:
                expected_plan = domain_preflight_plans[domain]["occurrences"][selector_occurrence_count]
                if (
                    expected_plan["occurrence_id"] != occurrence_id
                    or expected_plan["identifiers"] != unique_identifiers
                ):
                    raise RuntimeError(f"regenerative-repair occurrence plan drift for {occurrence_id}")
            selector_occurrence_count += 1
            context_value = context()
            identifier_ids: dict[str, list[str]] = {}
            pointer_overrides: dict[str, dict[str, str]] = {}
            for kind, identifier, pointer in unique_identifiers:
                identifier_ids.setdefault(kind, [])
                if identifier not in identifier_ids[kind]:
                    identifier_ids[kind].append(identifier)
                canonical_pointer = backfill_pointers[kind].get(identifier)
                if canonical_pointer is not None and pointer != canonical_pointer:
                    pointer_overrides.setdefault(kind, {}).setdefault(identifier, pointer)
            occurrence_record = {
                "id_kind": "occurrence",
                "id": occurrence_id,
                "json_pointer": context_value["native_occurrence_pointer"],
                "native_occurrence_id": occurrence_id,
                "occurrence_origin": origin,
                "status": native_status,
                "record_kind": record_kind,
                "native_empirical_status": native_status,
                "native_blocking_codes": clone(context_value.get("native_blocking_codes", [])),
                "native_blocking_reasons": clone(context_value.get("native_blocking_reasons", [])),
                "native_status_reason": context_value.get("native_status_reason"),
                "native_identifier_ids": {
                    kind: sorted(identifier_ids[kind])
                    for kind in sorted(identifier_ids)
                },
                "native_occurrence_context": context_value,
                **coverage_fields(native_status, eligible, codes),
            }
            if pointer_overrides:
                occurrence_record["native_identifier_pointer_overrides"] = {
                    kind: dict(sorted(pointer_overrides[kind].items()))
                    for kind in sorted(pointer_overrides)
                }
            occurrence_record["native_identifier_status_count"] = len(unique_identifiers)
            id_statuses.append(occurrence_record)

        for observation in domain_observations:
            observation_id = observation["observation_id"]
            index = observation_indexes[observation_id]
            assessment_index, assessment = observation_assessments[observation_id]
            requirement = requirements[observation["requirement_id"]]
            assay = assays[observation["assay_id"]]
            organism = organisms[observation["organism_id"]]
            site = sites[observation["site_id"]]
            stratum = strata[organism["stratum_id"]]
            arm = arms[organism["arm_id"]]
            component = components.get(organism["assignment_component_id"])
            injury_component = components.get(organism["injury_component_id"]) if organism["injury_component_id"] is not None else None
            organism_disposition = organism_dispositions.get(organism["organism_id"])
            wound_disposition = wound_dispositions.get(observation["site_id"])
            key = (
                observation["requirement_id"], observation["organism_id"],
                observation["site_id"], observation["scheduled_time"],
            )
            row_entry = requirement_time_lookup.get(key)
            requirement_time = row_entry[1] if row_entry is not None and observation_id in row_entry[1]["record_ids"] else None
            analysis_entry = analysis_lookup.get((
                observation["requirement_id"], organism["arm_id"], organism["stratum_id"], observation["scheduled_time"],
            ))
            analysis_row = analysis_entry[1] if analysis_entry is not None else None
            included = (
                requirement_time is not None
                and requirement_time["measured"] is True
                and requirement_time["record_complete"] is True
                and requirement_time["analysis_inclusion_status"] == "included"
            )
            eligible = assessment["empirical_status"] == "measured_eligible" and included
            detection = observation["detection_status"]
            if observation["status"] != "measured":
                native_status = observation["status"]
            elif assessment["record_kind"] == "synthetic":
                native_status = "synthetic_declared"
            elif assessment["record_kind"] in ("derived", "model", "qc_only"):
                native_status = "inferred_only"
            elif not eligible:
                native_status = "insufficient"
            elif detection in ("below_lod", "below_loq"):
                native_status = "measured_bound_declared"
            elif detection == "observed_zero":
                native_status = "measured_observed_zero_declared"
            elif detection == "negative":
                native_status = "measured_negative_declared"
            else:
                native_status = provenance_status(assessment["record_kind"], measured=True)
            if requirement_time is None:
                codes = ["regenerative_occurrence_not_selected"]
                if assessment["empirical_status"] != "measured_eligible":
                    codes.append("regenerative_occurrence_not_measured")
            elif observation["status"] == "not_assessed":
                codes = ["regenerative_occurrence_not_assessed"]
            elif not eligible:
                codes = ["regenerative_occurrence_not_measured"]
            else:
                codes = []
            occurrence_identifiers: list[tuple[str, Any, str | None]] = [
                *organism_identifiers(
                    organism["organism_id"], requirement["cohort_kind"],
                    f"/requirements/{requirement_indexes[requirement['requirement_id']]}/cohort_kind",
                ),
                *site_identifiers(site["site_id"]),
                *requirement_identifiers(requirement),
                *assay_identifiers(assay),
                *qc_identifiers(assay["assay_id"]),
            ]
            occurrence_identifiers.extend([
                ("observation_ids", observation_id, f"/observations/{index}/observation_id"),
                ("technical_artifact_kind_ids", observation["technical_artifact_kind"], f"/observations/{index}/technical_artifact_kind"),
            ])
            occurrence_identifiers.extend(batch_identifiers("observations", index, observation))
            occurrence_identifiers.extend(phase_and_time_identifiers("observations", index, observation, requirement))
            occurrence_identifiers.extend(disposition_identifiers(organism_disposition, wound_disposition))
            occurrence_identifiers.extend(lifecycle_identifiers("observations", index, observation, requirement))
            if observation["mirrors_observation_id"] is not None:
                occurrence_identifiers.append((
                    "mirrors_observation_ids", observation["mirrors_observation_id"],
                    mirror_pointer(
                        "mirrors_observation_ids", observation["mirrors_observation_id"],
                        f"/observations/{index}/mirrors_observation_id",
                    ),
                ))
            for flag_name in sorted(observation["flags"]):
                if observation["flags"][flag_name]:
                    occurrence_identifiers.append(("flag_ids", flag_name, f"/observations/{index}/flags/{flag_name}"))
            if requirement_time is not None and "analysis_inclusion_status" in requirement_time:
                occurrence_identifiers.append((
                    "analysis_inclusion_status_ids", requirement_time["analysis_inclusion_status"],
                    f"/domain_summaries/{summary_pointer}/requirement_time_accounting/{row_entry[0]}/analysis_inclusion_status",
                ))
            if analysis_row is not None:
                occurrence_identifiers.append((
                    "analysis_status_ids", analysis_row["analysis_status"],
                    f"/domain_summaries/{summary_pointer}/analysis_denominators/{analysis_entry[0]}/analysis_status",
                ))
            def context():
                binding = compact_occurrence_binding(
                    organism, site, requirement, observation, None, assessment, component, injury_component,
                    organism_disposition, wound_disposition, assay,
                    qc_assessments_by_assay.get(assay["assay_id"], []), requirement_time, analysis_row,
                )
                record_value = binding.pop("observation_or_adverse_record")
                assessment_value = binding.pop("observation_or_adverse_assessment")
                return {
                "native_occurrence_pointer": f"/observation_assessments/{assessment_index}",
                "native_observation": record_value,
                "native_observation_assessment": assessment_value,
                "native_organism": binding.pop("organism"),
                "native_stratum": binding.pop("stratum"),
                "native_arm": binding.pop("arm"),
                "native_wound_site": binding.pop("wound_site"),
                "native_requirement": binding.pop("requirement"),
                "native_assay": binding.pop("assay"),
                "native_qc_assessments": binding.pop("qc_assessments"),
                "native_requirement_time_accounting": binding.pop("requirement_time_accounting"),
                "native_analysis_denominator": binding.pop("analysis_denominator"),
                "native_assignment_component": binding.pop("assignment_component"),
                "native_injury_component": binding.pop("injury_component"),
                "native_organism_disposition": binding.pop("organism_disposition"),
                "native_wound_disposition": binding.pop("wound_disposition"),
                "native_intervention": binding.pop("intervention"),
                "native_withdrawal_design": binding.pop("withdrawal_design"),
                "native_reinjury_design": binding.pop("reinjury_design"),
                "native_occurrence_binding": binding,
                "scope": {
                    "model_class": report["model_class"], "design_class": report["design_class"],
                    "species_id": report["species_id"], "taxonomic_class": report["taxonomic_class"],
                    "target_tissue": target_scope["target_tissue"], "target_region": target_scope["target_region"],
                    "arm_id": organism["arm_id"], "stratum_id": organism["stratum_id"],
                    "organism_id": organism["organism_id"], "site_id": site["site_id"],
                    "cohort_kind": requirement["cohort_kind"], "phase": observation["phase"],
                    "scheduled_time": observation["scheduled_time"], "actual_time": observation["actual_time"],
                    "native_unit": observation["native_unit"], "time_unit": report["time_unit"],
                    "maximum_primary_followup": report["maximum_primary_followup"],
                },
                "native_blocking_codes": clone(assessment["blocking_codes"]),
                "native_blocking_reasons": clone(assessment["blocking_reasons"]),
                "native_status_reason": observation["status_reason"],
                }
            lower_bound = (
                csize(observation) + csize(assessment) + csize(organism) + csize(stratum) + csize(arm)
                + csize(site) + csize(requirement) + csize(assay)
                + sum(csize(item) for item in qc_assessments_by_assay.get(assay["assay_id"], ()))
                + csize(intervention) + (0 if withdrawal_design is None else csize(withdrawal_design))
                + (0 if requirement_time is None else csize(requirement_time))
                + (0 if analysis_row is None else csize(analysis_row))
            )
            emit_occurrence(
                f"observation:{observation_id}", "native_observation_assessment", native_status,
                assessment["record_kind"], eligible, codes, context, occurrence_identifiers, lower_bound,
            )

        for record in domain_adverse_records:
            adverse_id = record["adverse_id"]
            index = adverse_indexes[adverse_id]
            assessment_index, assessment = adverse_assessments[adverse_id]
            requirement = requirements[record["requirement_id"]]
            assay = assays[record["assay_id"]]
            organism = organisms[record["organism_id"]]
            site = sites[record["site_id"]]
            stratum = strata[organism["stratum_id"]]
            arm = arms[organism["arm_id"]]
            component = components.get(organism["assignment_component_id"])
            injury_component = components.get(organism["injury_component_id"]) if organism["injury_component_id"] is not None else None
            organism_disposition = organism_dispositions.get(organism["organism_id"])
            wound_disposition = wound_dispositions.get(record["site_id"])
            key = (
                record["requirement_id"], record["organism_id"],
                record["site_id"], record["scheduled_time"],
            )
            row_entry = requirement_time_lookup.get(key)
            requirement_time = row_entry[1] if row_entry is not None and adverse_id in row_entry[1]["record_ids"] else None
            analysis_entry = analysis_lookup.get((
                record["requirement_id"], organism["arm_id"], organism["stratum_id"], record["scheduled_time"],
            ))
            analysis_row = analysis_entry[1] if analysis_entry is not None else None
            included = (
                requirement_time is not None
                and requirement_time["measured"] is True
                and requirement_time["record_complete"] is True
                and (
                    requirement_time.get("analysis_inclusion_status") == "included"
                    or requirement_time.get("record_timing") == "unscheduled_event"
                )
            )
            eligible = assessment["empirical_status"] == "measured_eligible" and included
            if record["status"] != "measured":
                native_status = record["status"]
            elif assessment["record_kind"] == "synthetic":
                native_status = "synthetic_declared"
            elif assessment["record_kind"] in ("derived", "model", "qc_only"):
                native_status = "inferred_only"
            elif not eligible:
                native_status = "insufficient"
            elif any(outcome["status"] == "measured_present" for outcome in record["outcomes"]):
                native_status = "measured_adverse_present_declared"
            else:
                native_status = provenance_status(assessment["record_kind"], measured=True)
            if requirement_time is None:
                codes = ["regenerative_occurrence_not_selected"]
                if assessment["empirical_status"] != "measured_eligible":
                    codes.append("regenerative_occurrence_not_measured")
            elif record["status"] == "not_assessed":
                codes = ["regenerative_occurrence_not_assessed"]
            elif not eligible:
                codes = ["regenerative_occurrence_not_measured"]
            else:
                codes = []
            occurrence_identifiers = [
                *organism_identifiers(
                    organism["organism_id"], requirement["cohort_kind"],
                    f"/requirements/{requirement_indexes[requirement['requirement_id']]}/cohort_kind",
                ),
                *site_identifiers(site["site_id"]),
                *requirement_identifiers(requirement),
                *assay_identifiers(assay),
                *qc_identifiers(assay["assay_id"]),
                ("adverse_ids", adverse_id, f"/adverse_records/{index}/adverse_id"),
            ]
            occurrence_identifiers.extend(batch_identifiers("adverse_records", index, record))
            occurrence_identifiers.extend(phase_and_time_identifiers("adverse_records", index, record, requirement))
            occurrence_identifiers.extend(disposition_identifiers(organism_disposition, wound_disposition))
            occurrence_identifiers.extend(lifecycle_identifiers("adverse_records", index, record, requirement))
            if record["mirrors_adverse_id"] is not None:
                occurrence_identifiers.append((
                    "mirrors_adverse_ids", record["mirrors_adverse_id"],
                    mirror_pointer(
                        "mirrors_adverse_ids", record["mirrors_adverse_id"],
                        f"/adverse_records/{index}/mirrors_adverse_id",
                    ),
                ))
            for outcome_index, outcome in enumerate(record["outcomes"]):
                occurrence_identifiers.append((
                    "adverse_outcome_ids", outcome["outcome"],
                    f"/adverse_records/{index}/outcomes/{outcome_index}/outcome",
                ))
            if requirement_time is not None and "analysis_inclusion_status" in requirement_time:
                occurrence_identifiers.append((
                    "analysis_inclusion_status_ids", requirement_time["analysis_inclusion_status"],
                    f"/domain_summaries/{summary_pointer}/requirement_time_accounting/{row_entry[0]}/analysis_inclusion_status",
                ))
            if analysis_row is not None:
                occurrence_identifiers.append((
                    "analysis_status_ids", analysis_row["analysis_status"],
                    f"/domain_summaries/{summary_pointer}/analysis_denominators/{analysis_entry[0]}/analysis_status",
                ))
            def context():
                binding = compact_occurrence_binding(
                    organism, site, requirement, None, record, assessment, component, injury_component,
                    organism_disposition, wound_disposition, assay,
                    qc_assessments_by_assay.get(assay["assay_id"], []), requirement_time, analysis_row,
                )
                record_value = binding.pop("observation_or_adverse_record")
                assessment_value = binding.pop("observation_or_adverse_assessment")
                return {
                "native_occurrence_pointer": f"/adverse_assessments/{assessment_index}",
                "native_adverse_record": record_value,
                "native_adverse_assessment": assessment_value,
                "native_organism": binding.pop("organism"),
                "native_stratum": binding.pop("stratum"),
                "native_arm": binding.pop("arm"),
                "native_wound_site": binding.pop("wound_site"),
                "native_requirement": binding.pop("requirement"),
                "native_assay": binding.pop("assay"),
                "native_qc_assessments": binding.pop("qc_assessments"),
                "native_requirement_time_accounting": binding.pop("requirement_time_accounting"),
                "native_analysis_denominator": binding.pop("analysis_denominator"),
                "native_assignment_component": binding.pop("assignment_component"),
                "native_injury_component": binding.pop("injury_component"),
                "native_organism_disposition": binding.pop("organism_disposition"),
                "native_wound_disposition": binding.pop("wound_disposition"),
                "native_intervention": binding.pop("intervention"),
                "native_withdrawal_design": binding.pop("withdrawal_design"),
                "native_reinjury_design": binding.pop("reinjury_design"),
                "native_occurrence_binding": binding,
                "scope": {
                    "model_class": report["model_class"], "design_class": report["design_class"],
                    "species_id": report["species_id"], "taxonomic_class": report["taxonomic_class"],
                    "target_tissue": target_scope["target_tissue"], "target_region": target_scope["target_region"],
                    "arm_id": organism["arm_id"], "stratum_id": organism["stratum_id"],
                    "organism_id": organism["organism_id"], "site_id": site["site_id"],
                    "cohort_kind": requirement["cohort_kind"], "record_timing": record["record_timing"],
                    "scheduled_time": record["scheduled_time"], "actual_time": record["actual_time"],
                    "collection_mode": record["collection_mode"], "time_unit": report["time_unit"],
                    "maximum_primary_followup": report["maximum_primary_followup"],
                },
                "native_blocking_codes": clone(assessment["blocking_codes"]),
                "native_blocking_reasons": clone(assessment["blocking_reasons"]),
                "native_status_reason": record["status_reason"],
                }
            lower_bound = (
                csize(record) + csize(assessment) + csize(organism) + csize(stratum) + csize(arm)
                + csize(site) + csize(requirement) + csize(assay)
                + sum(csize(item) for item in qc_assessments_by_assay.get(assay["assay_id"], ()))
                + csize(intervention) + (0 if withdrawal_design is None else csize(withdrawal_design))
                + (0 if requirement_time is None else csize(requirement_time))
                + (0 if analysis_row is None else csize(analysis_row))
            )
            emit_occurrence(
                f"adverse:{adverse_id}", "native_adverse_assessment", native_status,
                assessment["record_kind"], eligible, codes, context, occurrence_identifiers, lower_bound,
            )

        def terminal_mirror_identifiers(
            organism: Mapping[str, Any], site_id: str | None, horizon: Any,
        ) -> list[tuple[str, Any, str | None]]:
            result: list[tuple[str, Any, str | None]] = []
            linked_assay_ids: set[str] = set()
            linked_observations: list[tuple[Mapping[str, Any], int]] = []
            linked_adverse: list[tuple[Mapping[str, Any], int]] = []
            for observation_item in domain_observations:
                if observation_item["organism_id"] != organism["organism_id"]:
                    continue
                if site_id is None or observation_item["site_id"] != site_id:
                    continue
                if horizon is not None and observation_item["scheduled_time"] is not None and observation_item["scheduled_time"] > horizon:
                    continue
                linked_observations.append((observation_item, observation_indexes[observation_item["observation_id"]]))
                linked_assay_ids.add(observation_item["assay_id"])
            for adverse_item in domain_adverse_records:
                if adverse_item["organism_id"] != organism["organism_id"]:
                    continue
                if site_id is None or adverse_item["site_id"] != site_id:
                    continue
                if horizon is not None and adverse_item["scheduled_time"] is not None and adverse_item["scheduled_time"] > horizon:
                    continue
                linked_adverse.append((adverse_item, adverse_indexes[adverse_item["adverse_id"]]))
                linked_assay_ids.add(adverse_item["assay_id"])
            for requirement_item in domain_requirements:
                if requirement_item["mirrors_requirement_id"] is None:
                    continue
                if requirement_item["arm_id"] != organism["arm_id"]:
                    continue
                if requirement_item["stratum_id"] != organism["stratum_id"]:
                    continue
                if requirement_item["cohort_kind"] not in (organism["cohort_kind"], "all_allocated"):
                    continue
                if horizon is not None and any(
                    schedule_entry["time"] > horizon for schedule_entry in requirement_item["schedule"]
                ):
                    continue
                index = requirement_indexes[requirement_item["requirement_id"]]
                result.append((
                    "mirrors_requirement_ids", requirement_item["mirrors_requirement_id"],
                    mirror_pointer(
                        "mirrors_requirement_ids", requirement_item["mirrors_requirement_id"],
                        f"/requirements/{index}/mirrors_requirement_id",
                    ),
                ))
            linked_assays = [
                assay_item for assay_item in domain_assays
                if assay_item["assay_id"] in linked_assay_ids and assay_item["mirrors_assay_id"] is not None
            ]
            for assay_item in linked_assays:
                index = assay_indexes[assay_item["assay_id"]]
                result.append((
                    "mirrors_assay_ids", assay_item["mirrors_assay_id"],
                    mirror_pointer(
                        "mirrors_assay_ids", assay_item["mirrors_assay_id"],
                        f"/assays/{index}/mirrors_assay_id",
                    ),
                ))
            for qc_item in domain_qc_records:
                if qc_item["assay_id"] not in linked_assay_ids or qc_item["mirrors_qc_id"] is None:
                    continue
                index = qc_indexes[qc_item["qc_id"]]
                result.append((
                    "mirrors_qc_ids", qc_item["mirrors_qc_id"],
                    mirror_pointer(
                        "mirrors_qc_ids", qc_item["mirrors_qc_id"],
                        f"/qc_records/{index}/mirrors_qc_id",
                    ),
                ))
            for observation_item, index in linked_observations:
                if observation_item["mirrors_observation_id"] is None:
                    continue
                result.append((
                    "mirrors_observation_ids", observation_item["mirrors_observation_id"],
                    mirror_pointer(
                        "mirrors_observation_ids", observation_item["mirrors_observation_id"],
                        f"/observations/{index}/mirrors_observation_id",
                    ),
                ))
            for adverse_item, index in linked_adverse:
                if adverse_item["mirrors_adverse_id"] is None:
                    continue
                result.append((
                    "mirrors_adverse_ids", adverse_item["mirrors_adverse_id"],
                    mirror_pointer(
                        "mirrors_adverse_ids", adverse_item["mirrors_adverse_id"],
                        f"/adverse_records/{index}/mirrors_adverse_id",
                    ),
                ))
            return result

        gate_passed = gate["gate_passed_for_research_evidence"] is True
        for organism_id in selected_organism_ids:
            organism = organisms[organism_id]
            stratum = strata[organism["stratum_id"]]
            arm = arms[organism["arm_id"]]
            component = components.get(organism["assignment_component_id"])
            injury_component = components.get(organism["injury_component_id"]) if organism["injury_component_id"] is not None else None
            organism_disposition = organism_dispositions.get(organism_id)
            site_ids = organism_sites.get(organism_id, []) or [None]
            for site_id in site_ids:
                site = None if site_id is None else sites[site_id]
                wound_disposition = None if site_id is None else wound_dispositions.get(site_id)
                disposition_records = [
                    item for item in (organism_disposition, wound_disposition) if item is not None
                ]
                if any(item["category"] == "unknown" for item in disposition_records):
                    native_status = "unknown"
                    record_kind = "unknown"
                else:
                    kinds = {item["provenance"]["record_kind"] for item in disposition_records}
                    if "synthetic" in kinds:
                        native_status, record_kind = "synthetic_declared", "synthetic"
                    elif kinds & {"derived", "model", "qc_only"}:
                        native_status = "inferred_only"
                        record_kind = sorted(kinds & {"derived", "model", "qc_only"})[0]
                    elif kinds == {"measured"} and disposition_records:
                        native_status, record_kind = "measured_declared", "measured"
                    else:
                        record_kind = sorted(kinds)[0] if kinds else "unavailable"
                        native_status = provenance_status(record_kind, measured=False)
                measured = bool(disposition_records) and all(
                    item["category"] != "unknown" and item["provenance"]["record_kind"] == "measured"
                    for item in disposition_records
                )
                eligible = gate_passed and measured
                codes = [] if eligible else ["regenerative_occurrence_not_measured"]
                disposition_times = [
                    item["event_time"] for item in (organism_disposition, wound_disposition)
                    if item is not None and item["event_time"] is not None
                ]
                horizon_candidates = list(disposition_times)
                if withdrawal_design is not None and withdrawal_design["final_horizon"] is not None:
                    horizon_candidates.append(withdrawal_design["final_horizon"])
                if reinjury_design is not None and reinjury_design.get("final_horizon") is not None:
                    horizon_candidates.append(reinjury_design["final_horizon"])
                horizon = max(horizon_candidates) if horizon_candidates else report["maximum_primary_followup"]
                occurrence_identifiers = [
                    *organism_identifiers(
                        organism_id, organism["cohort_kind"],
                        f"/organisms/{organism_indexes[organism_id]}/cohort_kind",
                    ),
                ]
                if site is not None:
                    occurrence_identifiers.extend(site_identifiers(site["site_id"]))
                occurrence_identifiers.extend(disposition_identifiers(organism_disposition, wound_disposition))
                occurrence_identifiers.extend(terminal_lifecycle_identifiers())
                occurrence_identifiers.extend(terminal_mirror_identifiers(organism, site_id, horizon))
                if organism_disposition is not None:
                    occurrence_identifiers.append((
                        "provenance_kind_ids", organism_disposition["provenance"]["record_kind"],
                        f"/organism_dispositions/{organism_disposition_indexes[organism_id]}/provenance/record_kind",
                    ))
                context = lambda: {  # noqa: E731 - evaluated only after aggregate preflight acceptance
                    "native_occurrence_pointer": (
                        f"/organism_dispositions/{organism_disposition_indexes[organism_id]}"
                        if organism_id in organism_dispositions
                        else f"/wound_dispositions/{wound_disposition_indexes[site_id]}"
                    ),
                    "native_organism": clone(organism),
                    "native_stratum": clone(stratum),
                    "native_arm": clone(arm),
                    "native_wound_site": clone(site),
                    "native_assignment_component": clone(component),
                    "native_injury_component": clone(injury_component),
                    "native_organism_disposition": clone(organism_disposition),
                    "native_wound_disposition": clone(wound_disposition),
                    "native_intervention": clone(intervention),
                    "native_withdrawal_design": clone(withdrawal_design),
                    "native_reinjury_design": clone(reinjury_design),
                    "scope": {
                        "model_class": report["model_class"], "design_class": report["design_class"],
                        "species_id": report["species_id"], "taxonomic_class": report["taxonomic_class"],
                        "arm_id": organism["arm_id"], "stratum_id": organism["stratum_id"],
                        "organism_id": organism_id, "site_id": site_id,
                        "cohort_kind": organism["cohort_kind"], "time_unit": report["time_unit"],
                        "maximum_primary_followup": report["maximum_primary_followup"],
                    },
                    "native_blocking_codes": clone(gate["blocking_codes"]),
                    "native_blocking_reasons": clone(gate["blocking_reasons"]),
                    "native_status_reason": None,
                }
                lower_bound = (
                    csize(organism) + csize(stratum) + csize(arm)
                    + (0 if site is None else csize(site))
                    + (0 if organism_disposition is None else csize(organism_disposition))
                    + (0 if wound_disposition is None else csize(wound_disposition))
                    + csize(intervention) + (0 if withdrawal_design is None else csize(withdrawal_design))
                )
                emit_occurrence(
                    f"terminal:{domain}:{organism_id}:{site_id if site_id is not None else 'no_site'}",
                    "native_terminal_disposition", native_status, record_kind, eligible, codes,
                    context, occurrence_identifiers, lower_bound,
                )

        qc_only_assay_ids = {qc["assay_id"] for qc in domain_qc_records}
        backfill_entries: list[tuple[str, str, str, list[str]]] = []
        for kind in REGENERATIVE_SELECTOR_KINDS:
            if kind in REGENERATIVE_SOURCE_LEVEL_SELECTOR_KINDS:
                continue
            singular = kind[:-1]
            for identifier in sorted(identifiers[kind]):
                if (singular, identifier) in covered:
                    continue
                pointer = backfill_pointers[kind].get(identifier)
                if pointer is None:
                    raise ValueError(f"source {source_id} lacks a deterministic native backfill pointer for {singular} {identifier}")
                if singular == "assay_id":
                    codes = [
                        "assay_qc_only_not_measurement" if identifier in qc_only_assay_ids
                        else "assay_no_measurement_observation"
                    ]
                elif singular == "qc_id":
                    codes = ["regenerative_qc_only_not_measurement"]
                elif singular == "unit_id":
                    codes = ["regenerative_unit_id_not_observed"]
                else:
                    codes = [f"regenerative_{singular}_not_observed"]
                backfill_entries.append((singular, identifier, pointer, codes))
        planned_backfill_statuses = len(backfill_entries)
        for singular, identifier, pointer, codes in backfill_entries:
            id_statuses.append({
                "id_kind": singular,
                "id": identifier,
                "status": "not_assessed",
                "record_kind": entry["provenance"]["record_kind"],
                "json_pointer": pointer,
                "occurrence_origin": "native_registry_backfill",
                "native_blocking_codes": [],
                "native_blocking_reasons": [],
                "native_status_reason": None,
                **coverage_fields("not_assessed", False, codes),
            })
        total_identifier_statuses = sum(
            item.get("native_identifier_status_count", 1) for item in id_statuses
        )
        snapshot = {
            "summary": summary,
            "native_observations": domain_observations,
            "native_observation_assessments": [
                item for item in report["observation_assessments"] if item["domain"] == domain
            ],
            "native_adverse_records": domain_adverse_records,
            "native_adverse_assessments": [
                item for item in report["adverse_assessments"] if item["domain"] == domain
            ],
            "native_qc_assessments": domain_qc_assessments,
            "native_requirements": domain_requirements,
            "native_evidence_ledger": entry,
        }
        pointer_table = {
            kind: dict(sorted(backfill_pointers[kind].items()))
            for kind in REGENERATIVE_SELECTOR_KINDS
        }
        if _preflight_only:
            occurrence_status_count = sum(len(plan["identifiers"]) for plan in domain_occurrence_plans)
            planned_domain_plan = {
                "occurrences": domain_occurrence_plans,
                "backfill_status_count": planned_backfill_statuses,
                "status_record_count": occurrence_status_count + planned_backfill_statuses,
            }
            domain_preflight_plans[domain] = planned_domain_plan
            if (
                selector_occurrence_count != len(planned_domain_plan["occurrences"])
                or total_identifier_statuses != planned_domain_plan["status_record_count"]
            ):
                raise RuntimeError(f"regenerative-repair status plan drift for {domain}")
            planned_status_records += occurrence_status_count + planned_backfill_statuses
            planned_occurrence_total += len(domain_occurrence_plans)
            native_statuses = sorted({
                f"{item['status']}|record_kind={item['record_kind']}"
                for item in id_statuses
            })
            if not native_statuses:
                native_statuses = [f"{gate['evidence_status']}|record_kind=unavailable"]
            preview_domains.append({
                "domain": domain,
                "json_pointer": f"/evidence_gates/{_pointer_token(domain)}",
                "evidence_status": gate["evidence_status"],
                "native_statuses": native_statuses,
                "identifier_inventory": {kind: sorted(values) for kind, values in identifiers.items()},
                "native_identifier_statuses": id_statuses,
                "native_gate": {
                    "name": domain,
                    "json_pointer": f"/evidence_gates/{_pointer_token(domain)}",
                    "gate_passed": gate["gate_passed_for_research_evidence"],
                },
                "native_evidence_snapshot": snapshot,
                "native_gate_snapshot": gate,
                "native_selector_occurrence_count": selector_occurrence_count,
                "native_selector_status_count": total_identifier_statuses,
                "native_identifier_record_count": len(id_statuses),
                "native_identifier_pointers": pointer_table,
            })
            continue

        expected_domain_plan = domain_preflight_plans[domain]
        if (
            selector_occurrence_count != len(expected_domain_plan["occurrences"])
            or total_identifier_statuses != expected_domain_plan["status_record_count"]
        ):
            raise RuntimeError(f"regenerative-repair status plan drift for {domain}")
        id_statuses.sort(key=lambda item: (item["id_kind"], item["id"], item.get("json_pointer") or ""))
        domain_record = _empirical_domain(
            domain,
            gate,
            {kind: sorted(values) for kind, values in identifiers.items()},
            id_statuses,
            snapshot,
        )
        domain_record["native_selector_occurrence_count"] = selector_occurrence_count
        domain_record["native_selector_status_count"] = total_identifier_statuses
        domain_record["native_identifier_record_count"] = len(id_statuses)
        domain_record["native_identifier_pointers"] = pointer_table
        domains.append(domain_record)

    if _preflight_only:
        preflight_status_work = planned_status_records + planned_occurrence_total
        preflight_usage = {
            "source_bytes": {
                "used": int(pin["bytes"]),
                "charged_before_occurrence_materialization": True,
            },
            "json_nodes": {
                "used": json_nodes,
                "charged_before_occurrence_materialization": True,
            },
            "json_nesting": {
                "used": json_nesting,
                "charged_before_occurrence_materialization": True,
            },
            "json_string_bytes": {
                "used": json_string_bytes,
                "charged_before_occurrence_materialization": True,
            },
            "candidate_scopes": {
                "used": report["resource_usage"]["candidate_scopes"]["used"],
                "charged_before_occurrence_materialization": True,
            },
            "occurrences": {
                "used": planned_occurrence_total,
                "charged_before_occurrence_materialization": True,
            },
            "comparisons": {
                "used": comparison_count,
                "charged_before_occurrence_materialization": True,
            },
            "unit_components": {
                "used": len(report["organisms"]) + len(report["assignment_components"]),
                "charged_before_occurrence_materialization": True,
            },
            "sites_wounds": {
                "used": len(report["wound_sites"]),
                "charged_before_occurrence_materialization": True,
            },
            "cohorts_strata": {
                "used": len(report["strata"]) + len(report["arms"]),
                "charged_before_occurrence_materialization": True,
            },
            "modality_batch_qc": {
                "used": len(report["assays"]) + len(report["qc_records"]) + batch_reference_count,
                "charged_before_occurrence_materialization": True,
            },
            "schedules_terminal": {
                "used": schedule_entry_count + sum(
                    1 for item in report["organisms"] if item["selected_for_terminal_cohort"]
                ) + len(report["organism_dispositions"]) + len(report["wound_dispositions"]),
                "charged_before_occurrence_materialization": True,
            },
            "support_withdrawal_episodes": {
                "used": support_episode_count,
                "charged_before_occurrence_materialization": True,
            },
            "mirrors": {
                "used": mirror_count,
                "charged_before_occurrence_materialization": True,
            },
            "analysis_denominators": {
                "used": analysis_denominator_count,
                "charged_before_occurrence_materialization": True,
            },
            "preflight_status_records": {
                "used": planned_status_records,
                "charged_before_status_materialization": True,
            },
            "preflight_status_work": {
                "used": preflight_status_work,
                "charged_before_occurrence_materialization": True,
            },
            "serialized_lower_bound_bytes": {
                "used": 99_999_999,
                "charged_before_occurrence_materialization": True,
                "conservative_lower_bound": True,
                "strict_non_underestimating": True,
            },
        }
        for usage_key, limit_name in _REGENERATIVE_SCHEMA_CONFIG["adapter_limits"]:
            limit = _limit_value(limit_name)
            preflight_usage[usage_key]["limit"] = limit
            if usage_key == "serialized_lower_bound_bytes":
                continue
            if preflight_usage[usage_key]["used"] > limit:
                raise ValueError(
                    f"regenerative-repair adapter {usage_key} exceeds {limit} before occurrence/status materialization"
                )
        native_inventory_preview = {
            kind: sorted(set().union(*(values[kind] for values in inventory_by_domain.values())))
            for kind in REGENERATIVE_SELECTOR_KINDS
        }
        preview_result = _regenerative_source_result(
            source_id, report, pin, scope_id, preview_domains, preflight_usage,
            native_inventory_preview, lambda value: value,
        )
        exact_preview_bytes = _strict_json_serialized_size(preview_result, 2)
        strict_bound = exact_preview_bytes + MAX_REGENERATIVE_SERIALIZED_MARGIN_BYTES
        preflight_usage["serialized_lower_bound_bytes"]["used"] = strict_bound
        serialized_limit = _schema_limit_value(_REGENERATIVE_SCHEMA_CONFIG, 'serialized_lower_bound_bytes')
        if strict_bound > serialized_limit:
            raise ValueError(
                "regenerative-repair adapter serialized lower bound exceeds "
                f"{serialized_limit} before occurrence/status materialization"
            )
        adapter_resource_usage = preflight_usage
        return {
            "_regenerative_plan": True,
            "native_report": report,
            "source_id": source_id,
            "pin": pin,
            "scope_id": scope_id,
            "domains": domain_preflight_plans,
            "resource_usage": adapter_resource_usage,
        }

    native_inventory = {
        kind: sorted(set().union(*(values[kind] for values in inventory_by_domain.values())))
        for kind in REGENERATIVE_SELECTOR_KINDS
    }
    return _regenerative_source_result(
        source_id, report, pin, scope_id, domains, adapter_resource_usage, native_inventory, clone,
    )


def _combination_source_fields(
    source_id: str,
    report: Mapping[str, Any],
    domains: Sequence[Mapping[str, Any]],
    adapter_resource_usage: Mapping[str, Any],
    native_inventory: Mapping[str, Any],
    clone,
) -> dict[str, Any]:
    return {
        "dataset_id": report["dataset_id"],
        "scope_key": report["scope_key"],
        "native_scope_key": report["scope_key"],
        "species_id": report["species_id"],
        "taxonomic_class": report["taxonomic_class"],
        "model_id": report["model_id"],
        "population_id": report["population_id"],
        "model_class": report["model_class"],
        "design_class": report["design_class"],
        "unit_kind": report["unit_kind"],
        "time_origin_id": report["time_origin_id"],
        "time_unit": report["time_unit"],
        "maximum_followup": report["maximum_followup"],
        "design_structure": report["design_structure"],
        "claim_target": report["claim_target"],
        "interaction_scale": report["interaction_scale"],
        "native_scope": clone(report["research_scope"]),
        "native_research_scope": clone(report["research_scope"]),
        "native_regimen": clone(report["regimen"]),
        "native_contrast_support": clone(report["contrast_support"]),
        "native_design_reporting_inventory": clone(report["design_reporting_inventory"]),
        "native_observational_design": clone(report["observational_design"]),
        "native_within_unit_design": clone(report["within_unit_design"]),
        "native_cessation_design": clone(report["cessation_design"]),
        "native_cessation_summary": clone(report["cessation_summary"]),
        "dataset_provenance": clone(report["dataset_provenance"]),
        "native_dataset_provenance": clone(report["dataset_provenance"]),
        "parameterization_status": report["research_completeness"]["evidence_status"],
        "native_research_completeness": clone(report["research_completeness"]),
        "native_input_summary": clone(report["input_summary"]),
        "native_resource_usage": clone(report["resource_usage"]),
        "combination_adapter_resource_usage": adapter_resource_usage,
        "native_independence_accounting": clone(report["independence_accounting"]),
        "native_allocation_conservation": clone(report["allocation_conservation"]),
        "native_strata": clone(report["strata"]),
        "native_arms": clone(report["arms"]),
        "native_assignment_components": clone(report["assignment_components"]),
        "native_units": clone(report["units"]),
        "native_requirements": clone(report["requirements"]),
        "native_assays": clone(report["assays"]),
        "native_qc_records": clone(report["qc_records"]),
        "native_observations": clone(report["observations"]),
        "native_observation_assessments": clone(report["observation_assessments"]),
        "native_adverse_records": clone(report["adverse_records"]),
        "native_adverse_assessments": clone(report["adverse_assessments"]),
        "native_qc_assessments": clone(report["qc_assessments"]),
        "native_identifier_inventory": native_inventory,
        "native_comparison_direction": "typed_native_combination_interaction_whole_occurrence_accounting_no_cross_component_regimen_arm_unit_stratum_time_assay_qc_mirror_or_source_stitching",
        "native_comparison_basis": "Per-domain exact A/B/AB/control regimen and component-set, dose/exposure interval, arm/stratum/unit, requirement/time, assay/QC, observation/adverse, cessation/rechallenge/late and terminal-disposition mirror occurrence accounting; no registry or cross-occurrence substitution and no interaction, safety, or composite score.",
        "native_state_semantics": "D1 design/allocation/exposure attribution, D2 component pharmacology/overlap, D3 genomic/clonal/neoplasia, D4 multi-system harm, and D5 cessation/rechallenge/late surveillance remain separate; negative, observed-zero, bounded, adverse, unknown, conflicting, unevaluable, persistent context-only, and not-assessed states remain distinct.",
        "native_domains": domains,
        "native_claim_gates": clone(report["readiness"]),
        "native_claim_flags": clone(report["claim_flags"]),
        "native_readiness": clone(report["readiness"]),
        "native_inference_boundaries": {key: False for key in report["claim_flags"]},
        "native_nonclaims": clone(report["nonclaims"]),
        "native_limitations": _string_array(
            [report["limitations"], *report["method_limitations"]],
            f"source {source_id}.limitations",
            maximum_items=64,
        ),
    }


def _schema_source_parts(
    source_id: str,
    schema_id: str,
    analysis_kind_field: str,
    analysis_kind: str,
    pin: Mapping[str, Any],
    scope_id: str,
    fields: Mapping[str, Any],
) -> tuple[dict[str, Any], Mapping[str, Any]]:
    base = _base_source(
        source_id, schema_id, analysis_kind_field, analysis_kind, pin, scope_id,
    )
    return base, fields


def _schema_source_result(
    base: Mapping[str, Any], fields: Mapping[str, Any],
) -> dict[str, Any]:
    result = dict(base)
    result.update(fields)
    return result


def _schema_symbolic_object_size(
    entries: Sequence[tuple[str, Any]], level: int, canonical_number,
) -> int:
    """Exact pretty canonical object size without constructing the nested result."""
    if not entries:
        return 2
    total = 2
    for index, (key, value) in enumerate(sorted(entries, key=lambda item: item[0])):
        if index:
            total += 2
        total += 2 * (level + 1)
        total += _strict_json_serialized_size(key, 0, canonical_number)
        total += 2
        total += _strict_json_serialized_size(value, level + 1, canonical_number)
    return total + 1 + 2 * level + 1


def _schema_json_stats(value: Any, config: Mapping[str, Any]) -> tuple[int, int, int]:
    label = config["raw_label"]
    node_limit = _limit_value(config["json_nodes"])
    nesting_limit = _limit_value(config["json_nesting"])
    string_limit = _limit_value(config["json_string_bytes"])
    nodes = 0
    max_depth = 0
    string_bytes = 0
    pending = [(value, 1)]
    while pending:
        current, depth = pending.pop()
        nodes += 1
        if nodes > node_limit:
            raise ValueError(f"{label} raw JSON nodes exceed {node_limit}")
        max_depth = max(max_depth, depth)
        if depth > nesting_limit:
            raise ValueError(f"{label} raw JSON nesting exceeds {nesting_limit}")
        if isinstance(current, str):
            string_bytes += len(current.encode("utf-8"))
            if string_bytes > string_limit:
                raise ValueError(f"{label} raw JSON string bytes exceed {string_limit}")
        elif isinstance(current, Mapping):
            for key, child in current.items():
                if isinstance(key, str):
                    string_bytes += len(key.encode("utf-8"))
                    if string_bytes > string_limit:
                        raise ValueError(f"{label} raw JSON string bytes exceed {string_limit}")
                pending.append((child, depth + 1))
        elif isinstance(current, Sequence) and not isinstance(current, (str, bytes, bytearray)):
            pending.extend((child, depth + 1) for child in current)
    return nodes, max_depth, string_bytes


def _raw_structural_work(document: Mapping[str, Any], config: Mapping[str, Any]) -> tuple[int, int]:
    label = config["raw_label"]
    registry_items = sum(
        _sequence_length(document, key) for key in config["raw_registry_keys"]
    )
    registry_limit = _limit_value(config["raw_registry_items"])
    if registry_items > registry_limit:
        raise ValueError(
            f"{label} raw registry items exceed {registry_limit} before native validation"
        )
    arms = document.get("arms", ())
    arm_units: dict[Any, int] = {}
    if isinstance(arms, Sequence) and not isinstance(arms, (str, bytes, bytearray)):
        for arm in arms:
            if not isinstance(arm, Mapping):
                continue
            arm_id = arm.get("arm_id")
            if config["raw_validate_arm_ids"] and arm_id is not None and not isinstance(arm_id, str):
                raise ValueError(f"{label} raw arm_id must be a string")
            arm_units[arm_id] = _sequence_length(arm, "analyzed_unit_ids")
    schedule_work = 0
    requirements = document.get("requirements", ())
    if isinstance(requirements, Sequence) and not isinstance(requirements, (str, bytes, bytearray)):
        for requirement in requirements:
            if isinstance(requirement, Mapping):
                requirement_arm_id = requirement.get("arm_id")
                if (
                    config["raw_validate_arm_ids"]
                    and requirement_arm_id is not None
                    and not isinstance(requirement_arm_id, str)
                ):
                    raise ValueError(f"{label} raw requirement arm_id must be a string")
                schedule_work += _sequence_length(requirement, "schedule") * max(
                    1, arm_units.get(requirement_arm_id, 0),
                )
    occurrence_work = sum(
        _sequence_length(document, key) for key in config["raw_occurrence_keys"]
    ) * (
        1 + _sequence_length(document, "assays") + _sequence_length(document, "qc_records")
    ) + schedule_work
    structure_limit = _limit_value(config["raw_structure_work"])
    if occurrence_work > structure_limit:
        raise ValueError(
            f"{label} raw structural/work bound exceeds {structure_limit} before native validation"
        )
    return registry_items, occurrence_work


def _schema_context_id(
    prefix: str, value: Any, source_sha256: str, canonical_json,
) -> str:
    preimage = {"source_sha256": source_sha256, "context": value}
    return f"{prefix}:{hashlib.sha256(canonical_json(preimage)).hexdigest()}"


def _combination_source_parts(
    source_id: str,
    report: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    domains: Sequence[Mapping[str, Any]],
    adapter_resource_usage: Mapping[str, Any],
    native_inventory: Mapping[str, Any],
    clone,
) -> tuple[dict[str, Any], Mapping[str, Any]]:
    return _schema_source_parts(
        source_id,
        COMBINATION_INTERACTION_EMPIRICAL_SCHEMA,
        "analysis_kind",
        COMBINATION_INTERACTION_EMPIRICAL_ANALYSIS_KIND,
        pin,
        scope_id,
        _combination_source_fields(
            source_id, report, domains, adapter_resource_usage, native_inventory, clone,
        ),
    )


def _combination_source_sizing_result(
    source_id: str,
    report: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    domains: Sequence[Mapping[str, Any]],
    adapter_resource_usage: Mapping[str, Any],
    native_inventory: Mapping[str, Any],
    clone,
) -> dict[str, Any]:
    base, fields = _combination_source_parts(
        source_id, report, pin, scope_id, domains, adapter_resource_usage, native_inventory, clone,
    )
    return _schema_source_result(base, fields)


def _combination_symbolic_object_size(
    entries: Sequence[tuple[str, Any]], level: int,
) -> int:
    return _schema_symbolic_object_size(entries, level, _canonical_combination_number)


def _combination_source_symbolic_size(
    source_id: str,
    report: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    domains: Sequence[Mapping[str, Any]],
    adapter_resource_usage: Mapping[str, Any],
    native_inventory: Mapping[str, Any],
    level: int,
) -> int:
    base, fields = _combination_source_parts(
        source_id, report, pin, scope_id, domains, adapter_resource_usage,
        native_inventory, lambda value: value,
    )
    return _combination_symbolic_object_size([*base.items(), *fields.items()], level)


def _combination_source_result(
    source_id: str,
    report: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    domains: Sequence[Mapping[str, Any]],
    adapter_resource_usage: Mapping[str, Any],
    native_inventory: Mapping[str, Any],
    clone,
) -> dict[str, Any]:
    """Materialize a source only after its sizing-only payload has passed all caps."""
    return _combination_source_sizing_result(
        source_id, report, pin, scope_id, domains, adapter_resource_usage, native_inventory, clone,
    )


def _combination_json_stats(value: Any) -> tuple[int, int, int]:
    return _schema_json_stats(value, _COMBINATION_SCHEMA_CONFIG)


def _combination_raw_structural_work(document: Mapping[str, Any]) -> tuple[int, int]:
    return _raw_structural_work(document, _COMBINATION_SCHEMA_CONFIG)


def _combination_context_id(prefix: str, value: Any, source_sha256: str) -> str:
    return _schema_context_id(prefix, value, source_sha256, _canonical_combination_json)


def _adapt_combination_interaction_empirical(
    source_id: str,
    document: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    _preflight_only: bool = False,
    _cached_plan: Mapping[str, Any] | None = None,
    _accounting_only: bool = False,
) -> dict[str, Any]:
    """Account all sources first, then exact-plan, then materialize after aggregate acceptance."""
    if not _preflight_only and _cached_plan is None:
        plan = _adapt_combination_interaction_empirical(
            source_id, document, pin, scope_id, _preflight_only=True,
        )
        return _adapt_combination_interaction_empirical(
            source_id, document, pin, scope_id, _cached_plan=plan,
        )
    clone = (lambda value: value) if _preflight_only else copy.deepcopy
    if _cached_plan is not None:
        report = _cached_plan_current_report(document, _cached_plan, source_id, scope_id, pin, "combination-interaction")
    else:
        if not isinstance(document, Mapping):
            raise ValueError(f"source {source_id} report must be a JSON object")
        if int(pin["bytes"]) > _schema_limit_value(_COMBINATION_SCHEMA_CONFIG, 'source_bytes'):
            raise ValueError(f"combination-interaction adapter source_bytes exceeds {_schema_limit_value(_COMBINATION_SCHEMA_CONFIG, 'source_bytes')} before native validation")
        _combination_json_stats(document)
        _combination_raw_structural_work(document)
        if document.get("schema_id") != COMBINATION_INTERACTION_EMPIRICAL_SCHEMA:
            raise ValueError(f"source {source_id} has unsupported combination-interaction empirical schema")
        if document.get("scope_id") != scope_id:
            raise ValueError(f"source {source_id} scope_id does not match its declared request scope label")
        if (
            document.get("analysis_kind") != COMBINATION_INTERACTION_EMPIRICAL_ANALYSIS_KIND
            or document.get("scope_key") != COMBINATION_INTERACTION_SCOPE_KEY
            or document.get("research_only") is not True
            or document.get("scope_provenance") != "declared_unverified"
            or document.get("scope_authenticated") is not False
            or document.get("nonclaims") != COMBINATION_INTERACTION_EMPIRICAL_NONCLAIMS
        ):
            raise ValueError(f"source {source_id} has inconsistent combination-interaction empirical identity/nonclaims")
        completeness = document.get("research_completeness")
        claim_flags = document.get("claim_flags")
        if (
            not isinstance(completeness, Mapping)
            or completeness.get("maximum_positive_claim") not in ("none", "eligible_for_scoped_human_review")
            or not isinstance(claim_flags, Mapping)
            or not claim_flags
            or any(value is not False for value in claim_flags.values())
        ):
            raise ValueError(f"source {source_id} has inconsistent combination-interaction readiness or claim ceilings")
        try:
            report = _validate_combination_interaction_empirical_report(document, source_id=source_id)
        except (TypeError, AttributeError, KeyError, IndexError, OverflowError) as error:
            raise ValueError(f"source {source_id} combination-interaction report is malformed: {error}") from error

    def indexes(registry: str, id_field: str) -> dict[str, int]:
        return {item[id_field]: index for index, item in enumerate(report[registry])}

    strata = {item["stratum_id"]: item for item in report["strata"]}
    stratum_indexes = indexes("strata", "stratum_id")
    arms = {item["arm_id"]: item for item in report["arms"]}
    arm_indexes = indexes("arms", "arm_id")
    units = {item["unit_id"]: item for item in report["units"]}
    unit_indexes = indexes("units", "unit_id")
    requirements = {item["requirement_id"]: item for item in report["requirements"]}
    requirement_indexes = indexes("requirements", "requirement_id")
    assays = {item["assay_id"]: item for item in report["assays"]}
    assay_indexes = indexes("assays", "assay_id")
    qc_indexes = indexes("qc_records", "qc_id")
    observation_indexes = indexes("observations", "observation_id")
    adverse_indexes = indexes("adverse_records", "adverse_id")
    observation_assessments = {
        item["observation_id"]: (index, item) for index, item in enumerate(report["observation_assessments"])
    }
    adverse_assessments = {
        item["adverse_id"]: (index, item) for index, item in enumerate(report["adverse_assessments"])
    }
    qc_by_requirement: dict[str, list[Mapping[str, Any]]] = {}
    qc_assessments_by_requirement: dict[str, list[Mapping[str, Any]]] = {}
    for item in report["qc_records"]:
        qc_by_requirement.setdefault(item["requirement_id"], []).append(item)
    for item in report["qc_assessments"]:
        qc_assessments_by_requirement.setdefault(item["requirement_id"], []).append(item)
    allocation_by_arm = {item["arm_id"]: item for item in report["allocation_conservation"]}
    independence_by_arm = {item["arm_id"]: item for item in report["independence_accounting"]}
    regimen = report["regimen"]
    cessation = report["cessation_design"]

    source_identifiers: list[tuple[str, Any, str | None]] = [
        ("model_class_ids", report["model_class"], "/model_class"),
        ("design_class_ids", report["design_class"], "/design_class"),
        ("species_ids", report["species_id"], "/species_id"),
        ("taxonomic_class_ids", report["taxonomic_class"], "/taxonomic_class"),
        ("model_ids", report["model_id"], "/model_id"),
        ("population_ids", report["population_id"], "/population_id"),
        ("regimen_ids", regimen["regimen_id"], "/regimen/regimen_id"),
        ("provenance_kind_ids", report["dataset_provenance"]["record_kind"], "/dataset_provenance/record_kind"),
    ]

    def compact_arm(arm: Mapping[str, Any]) -> dict[str, Any]:
        return {
            "arm_id": arm["arm_id"], "stratum_id": arm["stratum_id"], "cohort_id": arm["cohort_id"],
            "exposure_group": arm["exposure_group"], "control_kind": arm["control_kind"],
            "component_keys": clone(arm["component_keys"]), "allocation_basis": arm["allocation_basis"],
            "randomization_declared": arm["randomization_declared"],
            "allocation_blinding_declared": arm["allocation_blinding_declared"],
            "exposure_identity": clone(arm["exposure_identity"]), "exposure_window": clone(arm["exposure_window"]),
            "period_index": arm["period_index"], "period_start": arm["period_start"], "period_end": arm["period_end"],
            "provenance": clone(arm["provenance"]), "description": arm["description"],
        }

    def compact_qc_assessment(item: Mapping[str, Any]) -> dict[str, Any]:
        return {
            "qc_id": item["qc_id"], "requirement_id": item["requirement_id"], "assay_id": item["assay_id"],
            "arm_id": item["arm_id"], "stratum_id": item["stratum_id"], "cohort_id": item["cohort_id"],
            "component": item["component"], "declared_status": item["declared_status"],
            "qc_complete": item["qc_complete"], "direct_empirical": item["direct_empirical"],
            "direct_measurement": item["direct_measurement"], "record_kind": item["provenance"]["record_kind"],
            "blocking_codes": clone(item["blocking_codes"]), "blocking_reasons": clone(item["blocking_reasons"]),
        }

    def arm_identifiers(arm_id: str) -> list[tuple[str, Any, str | None]]:
        arm = arms[arm_id]
        index = arm_indexes[arm_id]
        allocation = allocation_by_arm[arm_id]
        result: list[tuple[str, Any, str | None]] = [
            ("arm_ids", arm_id, f"/arms/{index}/arm_id"),
            ("stratum_ids", arm["stratum_id"], f"/strata/{stratum_indexes[arm['stratum_id']]}/stratum_id"),
            ("cohort_ids", arm["cohort_id"], f"/arms/{index}/cohort_id"),
            ("component_set_ids", arm["exposure_group"], f"/arms/{index}/exposure_group"),
            ("control_kind_ids", arm["control_kind"], f"/arms/{index}/control_kind"),
            ("arm_role_ids", allocation["arm_role"], f"/allocation_conservation/{index}/arm_role"),
        ]
        group = arm["exposure_group"]
        if group in ("A", "B"):
            result.append(("component_ids", regimen["components"][group]["component_id"], f"/regimen/components/{group}/component_id"))
        result.extend(("component_key_ids", key, f"/arms/{index}/component_keys") for key in arm["component_keys"])
        for key, component in arm["exposure_identity"]["components"].items():
            if component is None:
                continue
            dose_identity = {
                "component_key": key,
                "dose": component["dose"],
                "dose_unit": component["dose_unit"],
                "route": component["route"],
                "administration_times": component["administration_times"],
                "formulation_id": component["formulation_id"],
                "vehicle_id": component["vehicle_id"],
                "coformulation_id": component["coformulation_id"],
                "background_id": component["background_id"],
                "sequence_id": component["sequence_id"],
            }
            result.extend([
                ("dose_ids", _combination_context_id("dose", dose_identity, pin["sha256"]), f"/arms/{index}/exposure_identity/components/{key}"),
                ("dose_unit_ids", component["dose_unit"], f"/arms/{index}/exposure_identity/components/{key}/dose_unit"),
                ("route_ids", component["route"], f"/arms/{index}/exposure_identity/components/{key}/route"),
            ])
            result.extend(
                ("timepoint_ids", _canonical_combination_number(timestamp), f"/arms/{index}/exposure_identity/components/{key}/administration_times")
                for timestamp in component["administration_times"]
            )
        interval_identity = {
            "exposure_group": group,
            "exposure_window": arm["exposure_window"],
            "period_start": arm["period_start"],
            "period_end": arm["period_end"],
            "component_schedules": {
                key: None if component is None else component["administration_times"]
                for key, component in arm["exposure_identity"]["components"].items()
            },
            "regimen_overlap": regimen["overlap"],
        }
        if group != "none" or arm["exposure_window"] is not None or arm["period_start"] is not None:
            result.append((
                "exposure_interval_ids", _combination_context_id("exposure_interval", interval_identity, pin["sha256"]),
                f"/arms/{index}/exposure_window",
            ))
        if arm["exposure_window"] is not None:
            for field in ("start", "end", "A_initiation_time", "B_initiation_time", "first_component_time", "first_coexposure_time", "followup_start", "contrast_anchor_time"):
                timestamp = arm["exposure_window"][field]
                if timestamp is not None:
                    result.append(("timepoint_ids", _canonical_combination_number(timestamp), f"/arms/{index}/exposure_window/{field}"))
        for field in ("period_start", "period_end"):
            if arm[field] is not None:
                result.append(("timepoint_ids", _canonical_combination_number(arm[field]), f"/arms/{index}/{field}"))
        return result

    def unit_identifiers(unit_id: str, *, include_terminal: bool = False) -> list[tuple[str, Any, str | None]]:
        unit = units[unit_id]
        index = unit_indexes[unit_id]
        result: list[tuple[str, Any, str | None]] = [
            ("unit_ids", unit_id, f"/units/{index}/unit_id"),
            ("cohort_ids", unit["cohort_id"], f"/units/{index}/cohort_id"),
        ]
        result.extend(
            ("assignment_component_ids", component_id, f"/units/{index}/assignment_component_ids")
            for component_id in unit["assignment_component_ids"]
        )
        if include_terminal:
            result.append(("terminal_disposition_ids", unit_id, f"/units/{index}/terminal_disposition"))
            if unit["terminal_time"] is not None:
                result.extend([
                    ("timepoint_ids", _canonical_combination_number(unit["terminal_time"]), f"/units/{index}/terminal_time"),
                    ("terminal_timepoint_ids", _canonical_combination_number(unit["terminal_time"]), f"/units/{index}/terminal_time"),
                ])
        return result

    def requirement_identifiers(requirement: Mapping[str, Any]) -> list[tuple[str, Any, str | None]]:
        requirement_id = requirement["requirement_id"]
        index = requirement_indexes[requirement_id]
        result: list[tuple[str, Any, str | None]] = [
            ("requirement_ids", requirement_id, f"/requirements/{index}/requirement_id"),
            ("role_ids", requirement["role"], f"/requirements/{index}/role"),
            ("component_key_ids", requirement["component_key"], f"/requirements/{index}/component_key"),
            ("native_unit_ids", requirement["native_unit"], f"/requirements/{index}/native_unit"),
            ("provenance_kind_ids", requirement["provenance"]["record_kind"], f"/requirements/{index}/provenance/record_kind"),
        ]
        for schedule_index, schedule_entry in enumerate(requirement["schedule"]):
            result.extend([
                ("phase_ids", schedule_entry["phase"], f"/requirements/{index}/schedule/{schedule_index}/phase"),
                ("timepoint_ids", _canonical_combination_number(schedule_entry["time"]), f"/requirements/{index}/schedule/{schedule_index}/time"),
            ])
        return result

    def assay_identifiers(assay: Mapping[str, Any]) -> list[tuple[str, Any, str | None]]:
        assay_id = assay["assay_id"]
        index = assay_indexes[assay_id]
        result: list[tuple[str, Any, str | None]] = [
            ("assay_ids", assay_id, f"/assays/{index}/assay_id"),
            ("endpoint_kind_ids", assay["endpoint_kind"], f"/assays/{index}/endpoint_kind"),
            ("measurement_class_ids", assay["measurement_class"], f"/assays/{index}/measurement_class"),
            ("matrix_ids", assay["matrix"], f"/assays/{index}/matrix"),
            ("compartment_ids", assay["compartment"], f"/assays/{index}/compartment"),
            ("qc_profile_ids", assay["qc_profile"], f"/assays/{index}/qc_profile"),
            ("native_unit_ids", assay["unit"], f"/assays/{index}/unit"),
            ("provenance_kind_ids", assay["provenance"]["record_kind"], f"/assays/{index}/provenance/record_kind"),
        ]
        result.extend(
            ("organ_tissue_ids", organ_id, f"/assays/{index}/covered_organ_tissue_ids")
            for organ_id in assay["covered_organ_tissue_ids"]
        )
        return result

    def qc_identifiers(requirement_id: str) -> list[tuple[str, Any, str | None]]:
        result: list[tuple[str, Any, str | None]] = []
        for qc in qc_by_requirement.get(requirement_id, ()):
            index = qc_indexes[qc["qc_id"]]
            result.extend([
                ("qc_ids", qc["qc_id"], f"/qc_records/{index}/qc_id"),
                ("qc_component_ids", qc["component"], f"/qc_records/{index}/component"),
                ("provenance_kind_ids", qc["provenance"]["record_kind"], f"/qc_records/{index}/provenance/record_kind"),
            ])
        return result

    def cessation_identifiers(domain: str) -> list[tuple[str, Any, str | None]]:
        if domain != EMPIRICAL_COMBINATION_D5 or cessation is None:
            return []
        result: list[tuple[str, Any, str | None]] = [
            ("cessation_event_ids", cessation["cessation_event_id"], "/cessation_design/cessation_event_id"),
            ("persistence_state_ids", cessation["exposure_persistence"]["state"], "/cessation_design/exposure_persistence/state"),
            ("provenance_kind_ids", cessation["provenance"]["record_kind"], "/cessation_design/provenance/record_kind"),
        ]
        result.append(("exposure_state_ids", cessation["exposure_state_dependence"], "/cessation_design/exposure_state_dependence"))
        for field in ("administration_cessation_time", "washout_time", "post_cessation_horizon", "late_onset_horizon"):
            if cessation[field] is not None:
                result.extend([
                    ("timepoint_ids", _canonical_combination_number(cessation[field]), f"/cessation_design/{field}"),
                    ("cessation_timepoint_ids", _canonical_combination_number(cessation[field]), f"/cessation_design/{field}"),
                ])
        for timestamp in cessation["post_cessation_measurement_times"]:
            result.extend([
                ("timepoint_ids", _canonical_combination_number(timestamp), "/cessation_design/post_cessation_measurement_times"),
                ("cessation_timepoint_ids", _canonical_combination_number(timestamp), "/cessation_design/post_cessation_measurement_times"),
            ])
        for component_key, component in cessation["component_administration_cessation"].items():
            for field in ("last_administration_time", "cessation_time"):
                if component[field] is not None:
                    result.extend([
                        ("timepoint_ids", _canonical_combination_number(component[field]), f"/cessation_design/component_administration_cessation/{component_key}/{field}"),
                        ("cessation_timepoint_ids", _canonical_combination_number(component[field]), f"/cessation_design/component_administration_cessation/{component_key}/{field}"),
                    ])
        for activity_key, activity in cessation["biological_activity_cessation"].items():
            result.append(("activity_cessation_state_ids", activity["state"], f"/cessation_design/biological_activity_cessation/{activity_key}/state"))
            if activity["cessation_time"] is not None:
                result.extend([
                    ("timepoint_ids", _canonical_combination_number(activity["cessation_time"]), f"/cessation_design/biological_activity_cessation/{activity_key}/cessation_time"),
                    ("cessation_timepoint_ids", _canonical_combination_number(activity["cessation_time"]), f"/cessation_design/biological_activity_cessation/{activity_key}/cessation_time"),
                ])
        result.extend([
            ("edit_persistence_state_ids", cessation["edit_persistence"]["state"], "/cessation_design/edit_persistence/state"),
            ("downstream_persistence_state_ids", cessation["downstream_persistence"]["clone_state"], "/cessation_design/downstream_persistence/clone_state"),
            ("downstream_persistence_state_ids", cessation["downstream_persistence"]["lesion_state"], "/cessation_design/downstream_persistence/lesion_state"),
        ])
        rechallenge = cessation["rechallenge"]
        if rechallenge is not None:
            for field in ("rechallenge_time", "horizon"):
                if rechallenge[field] is not None:
                    result.extend([
                        ("timepoint_ids", _canonical_combination_number(rechallenge[field]), f"/cessation_design/rechallenge/{field}"),
                        ("rechallenge_timepoint_ids", _canonical_combination_number(rechallenge[field]), f"/cessation_design/rechallenge/{field}"),
                    ])
        return result

    def occurrence_identifiers(record: Mapping[str, Any], registry: str, index: int) -> list[tuple[str, Any, str | None]]:
        observation = registry == "observations"
        identifier_field = "observation_id" if observation else "adverse_id"
        identifier_kind = "observation_ids" if observation else "adverse_ids"
        record_id = record[identifier_field]
        requirement = requirements[record["requirement_id"]]
        assay = assays[record["assay_id"]]
        result = [
            *source_identifiers,
            *arm_identifiers(record["arm_id"]),
            *unit_identifiers(record["unit_id"], include_terminal=record["domain"] == EMPIRICAL_COMBINATION_D1),
            *requirement_identifiers(requirement),
            *assay_identifiers(assay),
            *qc_identifiers(requirement["requirement_id"]),
            *cessation_identifiers(record["domain"]),
            (identifier_kind, record_id, f"/{registry}/{index}/{identifier_field}"),
            ("phase_ids", record["phase"], f"/{registry}/{index}/phase"),
            ("timepoint_ids", _canonical_combination_number(record["scheduled_time"]), f"/{registry}/{index}/scheduled_time"),
            ("timepoint_ids", _canonical_combination_number(record["actual_time"]), f"/{registry}/{index}/actual_time"),
            ("technical_artifact_kind_ids", record["technical_artifact_kind"], f"/{registry}/{index}/technical_artifact_kind"),
            ("provenance_kind_ids", record["provenance"]["record_kind"], f"/{registry}/{index}/provenance/record_kind"),
        ]
        group = arms[record["arm_id"]]["exposure_group"]
        if group == "AB" and requirement["component_key"] in ("A", "B"):
            key = requirement["component_key"]
            result.append(("component_ids", regimen["components"][key]["component_id"], f"/regimen/components/{key}/component_id"))
        if observation:
            result.extend([
                ("observation_status_ids", record["status"], f"/{registry}/{index}/status"),
                ("detection_status_ids", record["detection_status"], f"/{registry}/{index}/detection_status"),
                ("native_unit_ids", record["native_unit"], f"/{registry}/{index}/native_unit"),
                ("rechallenge_evidence_role_ids", record["rechallenge_evidence_role"], f"/{registry}/{index}/rechallenge_evidence_role"),
            ])
            result.extend(
                ("organ_tissue_ids", organ_id, f"/{registry}/{index}/organ_tissue_ids")
                for organ_id in record["organ_tissue_ids"]
            )
        else:
            result.extend([
                ("observation_status_ids", record["status"], f"/{registry}/{index}/status"),
                ("adverse_category_ids", record["category"], f"/{registry}/{index}/category"),
                ("adverse_occurrence_kind_ids", record["occurrence_kind"], f"/{registry}/{index}/occurrence_kind"),
                ("adverse_endpoint_role_ids", record["endpoint_role"], f"/{registry}/{index}/endpoint_role"),
                ("harm_outcome_ids", record["harm_outcome"], f"/{registry}/{index}/harm_outcome"),
                ("adverse_outcome_status_ids", record["outcome_status"], f"/{registry}/{index}/outcome_status"),
                ("risk_context_ids", record["risk_context"], f"/{registry}/{index}/risk_context"),
                ("ascertainment_window_ids", record["ascertainment_window"], f"/{registry}/{index}/ascertainment_window"),
            ])
        return result

    def mirror_occurrence_identifiers(allocation: Mapping[str, Any], unit_id: str) -> list[tuple[str, Any, str | None]]:
        arm_id = allocation["arm_id"]
        result = [
            *source_identifiers,
            *arm_identifiers(arm_id),
            *unit_identifiers(unit_id, include_terminal=True),
            *cessation_identifiers(EMPIRICAL_COMBINATION_D5),
            ("terminal_disposition_mirror_ids", unit_id, f"/units/{unit_indexes[unit_id]}/terminal_disposition"),
        ]
        if cessation is not None and unit_id in set(cessation["post_discontinuation_event_unit_ids"]):
            result.append(("post_discontinuation_mirror_ids", unit_id, "/cessation_design/post_discontinuation_event_unit_ids"))
        return result

    def coverage_fields(native_status: str, eligible: bool, codes: Sequence[str]) -> dict[str, Any]:
        if eligible and native_status in _NATIVE_MEASURED_IDENTIFIER_STATUSES:
            coverage_status = "measured_complete"
        elif native_status == "synthetic_declared":
            coverage_status = "synthetic"
        elif native_status == "inferred_only":
            coverage_status = "inferred"
        elif native_status == "not_assessed":
            coverage_status = "not_assessed"
        else:
            coverage_status = "insufficient"
        if _preflight_only:
            return {
                "native_empirical_status": native_status,
                "coverage_eligible": bool(eligible),
                "coverage_status": coverage_status,
                "coverage_ineligibility_codes": sorted(set(codes)),
            }
        return _coverage_eligibility_fields(native_status, eligible, codes, coverage_status)

    json_nodes, json_nesting, json_string_bytes = _combination_json_stats(report)
    early_status_records = 0
    early_occurrence_total = 0
    native_serialized_floor = 0
    native_mirror_active = (
        report["evidence_gates"][EMPIRICAL_COMBINATION_D5]["evidence_status"] != "not_applicable"
        and bool(report["domain_summaries"][EMPIRICAL_COMBINATION_D5]["terminal_disposition_mirror_by_arm"])
    )
    if _cached_plan is None or _cached_plan.get("accounting_only"):
        native_serialized_floor = _strict_json_serialized_size(
            report, 1, _canonical_combination_number,
        ) + MAX_COMBINATION_SERIALIZED_MARGIN_BYTES
        if native_serialized_floor > _schema_limit_value(_COMBINATION_SCHEMA_CONFIG, 'serialized_lower_bound_bytes'):
            raise ValueError(
                f"combination-interaction adapter serialized lower bound exceeds {_schema_limit_value(_COMBINATION_SCHEMA_CONFIG, 'serialized_lower_bound_bytes')} before occurrence/status materialization"
            )
        mirror_occurrence_count = sum(
            len({unit_id for values in allocation["terminal_disposition_ids"].values() for unit_id in values})
            for allocation in report["allocation_conservation"]
        ) if native_mirror_active else 0
        early_occurrence_total = len(report["observations"]) + len(report["adverse_records"]) + mirror_occurrence_count
        early_native_usage = {
            "candidate_scopes": (report["resource_usage"]["budget"]["candidate_scopes"], _schema_limit_value(_COMBINATION_SCHEMA_CONFIG, 'candidate_scopes')),
            "occurrences": (early_occurrence_total, _schema_limit_value(_COMBINATION_SCHEMA_CONFIG, 'occurrences')),
            "comparisons": (report["resource_usage"]["budget"]["required_combinations"], _schema_limit_value(_COMBINATION_SCHEMA_CONFIG, 'comparisons')),
            "unit_components": (len(report["units"]) + len(report["assignment_components"]), _schema_limit_value(_COMBINATION_SCHEMA_CONFIG, 'unit_components')),
            "arms_strata": (len(report["arms"]) + len(report["strata"]), _schema_limit_value(_COMBINATION_SCHEMA_CONFIG, 'arms_strata')),
            "requirements_schedules": (len(report["requirements"]) + sum(len(item["schedule"]) for item in report["requirements"]), _schema_limit_value(_COMBINATION_SCHEMA_CONFIG, 'requirements_schedules')),
            "assay_qc": (len(report["assays"]) + len(report["qc_records"]), _schema_limit_value(_COMBINATION_SCHEMA_CONFIG, 'assay_qc')),
            "observations_adverse": (len(report["observations"]) + len(report["adverse_records"]), _schema_limit_value(_COMBINATION_SCHEMA_CONFIG, 'observations_adverse')),
            "mirrors": (mirror_occurrence_count, _schema_limit_value(_COMBINATION_SCHEMA_CONFIG, 'mirrors')),
        }
        for usage_key, (used, limit) in early_native_usage.items():
            if used > limit:
                raise ValueError(f"combination-interaction adapter {usage_key} exceeds {limit} before occurrence/status materialization")
        if _cached_plan is None:
            for domain in COMBINATION_INTERACTION_EMPIRICAL_DOMAINS.values():
                all_identifiers = {kind: set() for kind in COMBINATION_SELECTOR_KINDS}
                covered_identifiers = {kind: set() for kind in COMBINATION_SELECTOR_KINDS}

                def account_early(values: Sequence[tuple[str, Any, str | None]]) -> int:
                    unique = {
                        (kind, identifier, pointer)
                        for kind, identifier, pointer in values
                        if identifier is not None and pointer is not None
                    }
                    for kind, identifier, _pointer in unique:
                        all_identifiers[kind].add(identifier)
                        covered_identifiers[kind].add(identifier)
                    return len(unique)

                def inventory_early(kind: str, identifier: Any, pointer: str | None) -> None:
                    if identifier is not None and pointer is not None:
                        all_identifiers[kind].add(identifier)

                domain_requirements = [item for item in report["requirements"] if item["domain"] == domain]
                for kind, identifier, pointer in source_identifiers:
                    inventory_early(kind, identifier, pointer)
                for requirement in domain_requirements:
                    for kind, identifier, pointer in requirement_identifiers(requirement):
                        inventory_early(kind, identifier, pointer)
                    for kind, identifier, pointer in arm_identifiers(requirement["arm_id"]):
                        inventory_early(kind, identifier, pointer)
                    for kind, identifier, pointer in assay_identifiers(assays[requirement["assay_id"]]):
                        inventory_early(kind, identifier, pointer)
                    for kind, identifier, pointer in qc_identifiers(requirement["requirement_id"]):
                        inventory_early(kind, identifier, pointer)
                    for unit_id in arms[requirement["arm_id"]]["analyzed_unit_ids"]:
                        for kind, identifier, pointer in unit_identifiers(unit_id, include_terminal=domain == EMPIRICAL_COMBINATION_D1):
                            inventory_early(kind, identifier, pointer)
                for record in report["observations"]:
                    if record["domain"] == domain:
                        early_status_records += account_early(occurrence_identifiers(record, "observations", observation_indexes[record["observation_id"]]))
                for record in report["adverse_records"]:
                    if record["domain"] == domain:
                        early_status_records += account_early(occurrence_identifiers(record, "adverse_records", adverse_indexes[record["adverse_id"]]))
                if domain == EMPIRICAL_COMBINATION_D5 and native_mirror_active:
                    for allocation in report["allocation_conservation"]:
                        for unit_id in sorted({unit_id for values in allocation["terminal_disposition_ids"].values() for unit_id in values}):
                            early_status_records += account_early(mirror_occurrence_identifiers(allocation, unit_id))
                early_status_records += sum(
                    len(all_identifiers[kind] - covered_identifiers[kind])
                    for kind in COMBINATION_SELECTOR_KINDS
                    if kind not in COMBINATION_SOURCE_LEVEL_SELECTOR_KINDS
                )
            early_status_work = early_status_records + early_occurrence_total
            if early_status_records > _schema_limit_value(_COMBINATION_SCHEMA_CONFIG, 'preflight_status_records'):
                raise ValueError(f"combination-interaction adapter preflight_status_records exceeds {_schema_limit_value(_COMBINATION_SCHEMA_CONFIG, 'preflight_status_records')} before occurrence/status materialization")
            if early_status_work > _schema_limit_value(_COMBINATION_SCHEMA_CONFIG, 'preflight_status_work'):
                raise ValueError(f"combination-interaction adapter preflight_status_work exceeds {_schema_limit_value(_COMBINATION_SCHEMA_CONFIG, 'preflight_status_work')} before occurrence/status materialization")
        else:
            early_status_records = _cached_plan["resource_usage"]["preflight_status_records"]["used"]
            early_status_work = _cached_plan["resource_usage"]["preflight_status_work"]["used"]
        if _accounting_only:
            early_usage = {
                "source_bytes": {"used": int(pin["bytes"]), "limit": _schema_limit_value(_COMBINATION_SCHEMA_CONFIG, 'source_bytes'), "charged_before_occurrence_materialization": True},
                "json_nodes": {"used": json_nodes, "limit": _schema_limit_value(_COMBINATION_SCHEMA_CONFIG, 'json_nodes'), "charged_before_occurrence_materialization": True},
                "json_nesting": {"used": json_nesting, "limit": _schema_limit_value(_COMBINATION_SCHEMA_CONFIG, 'json_nesting'), "charged_before_occurrence_materialization": True},
                "json_string_bytes": {"used": json_string_bytes, "limit": _schema_limit_value(_COMBINATION_SCHEMA_CONFIG, 'json_string_bytes'), "charged_before_occurrence_materialization": True},
                **{
                    key: {"used": used, "limit": limit, "charged_before_occurrence_materialization": True}
                    for key, (used, limit) in early_native_usage.items()
                },
                "preflight_status_records": {"used": early_status_records, "limit": _schema_limit_value(_COMBINATION_SCHEMA_CONFIG, 'preflight_status_records'), "charged_before_status_materialization": True},
                "preflight_status_work": {"used": early_status_work, "limit": _schema_limit_value(_COMBINATION_SCHEMA_CONFIG, 'preflight_status_work'), "charged_before_occurrence_materialization": True},
                "serialized_lower_bound_bytes": {"used": native_serialized_floor, "limit": _schema_limit_value(_COMBINATION_SCHEMA_CONFIG, 'serialized_lower_bound_bytes'), "charged_before_occurrence_materialization": True, "conservative_lower_bound": True, "strict_non_underestimating": True},
            }
            return {
                "_combination_plan": True, "accounting_only": True, "native_report": report,
                "source_id": source_id, "pin": pin, "scope_id": scope_id, "resource_usage": early_usage,
            }
    domain_preflight_plans: dict[str, Any] = {} if _cached_plan is None or _cached_plan.get("accounting_only") else _cached_plan["domains"]
    adapter_resource_usage = None if _cached_plan is None or _cached_plan.get("accounting_only") else _cached_plan["resource_usage"]
    planned_status_records = 0
    planned_occurrence_total = 0
    inventory_by_domain: dict[str, dict[str, set[str]]] = {}
    preview_domains: list[dict[str, Any]] = []
    domains = []

    for ledger_key, domain in COMBINATION_INTERACTION_EMPIRICAL_DOMAINS.items():
        entry = report["evidence_ledger"][ledger_key]
        gate = report["evidence_gates"][domain]
        summary = report["domain_summaries"][domain]
        domain_requirements = [item for item in report["requirements"] if item["domain"] == domain]
        domain_observations = [item for item in report["observations"] if item["domain"] == domain]
        domain_adverse = [item for item in report["adverse_records"] if item["domain"] == domain]
        domain_qc = [item for item in report["qc_records"] if requirements[item["requirement_id"]]["domain"] == domain]
        identifiers: dict[str, set[str]] = {
            "region_ids": set(), "locus_ids": set(), "axis_ids": set(),
            **{kind: set() for kind in COMBINATION_SELECTOR_KINDS},
        }
        backfill_pointers: dict[str, dict[str, str]] = {kind: {} for kind in COMBINATION_SELECTOR_KINDS}

        def inventory_add(kind: str, identifier: Any, pointer: str | None) -> None:
            if identifier is None or pointer is None:
                return
            identifiers[kind].add(identifier)
            backfill_pointers[kind].setdefault(identifier, pointer)

        for kind, identifier, pointer in source_identifiers:
            inventory_add(kind, identifier, pointer)
        for requirement in domain_requirements:
            for kind, identifier, pointer in requirement_identifiers(requirement):
                inventory_add(kind, identifier, pointer)
            for kind, identifier, pointer in arm_identifiers(requirement["arm_id"]):
                inventory_add(kind, identifier, pointer)
            for kind, identifier, pointer in assay_identifiers(assays[requirement["assay_id"]]):
                inventory_add(kind, identifier, pointer)
            for kind, identifier, pointer in qc_identifiers(requirement["requirement_id"]):
                inventory_add(kind, identifier, pointer)
            arm = arms[requirement["arm_id"]]
            for unit_id in arm["analyzed_unit_ids"]:
                for kind, identifier, pointer in unit_identifiers(unit_id, include_terminal=domain == EMPIRICAL_COMBINATION_D1):
                    inventory_add(kind, identifier, pointer)
        for observation in domain_observations:
            index = observation_indexes[observation["observation_id"]]
            for kind, identifier, pointer in occurrence_identifiers(observation, "observations", index):
                inventory_add(kind, identifier, pointer)
        for adverse in domain_adverse:
            index = adverse_indexes[adverse["adverse_id"]]
            for kind, identifier, pointer in occurrence_identifiers(adverse, "adverse_records", index):
                inventory_add(kind, identifier, pointer)
        inventory_by_domain[domain] = identifiers

        requirement_rows = {row["requirement_id"]: row for row in summary["requirement_rows"]}
        domain_occurrence_plans: list[dict[str, Any]] = []
        covered: set[tuple[str, str]] = set()
        id_statuses: list[dict[str, Any]] = []
        selector_occurrence_count = 0

        def emit_occurrence(
            occurrence_id: str,
            origin: str,
            native_status: str,
            record_kind: str,
            eligible: bool,
            codes: Sequence[str],
            context: Any,
            occurrence_identifiers_value: Sequence[tuple[str, Any, str | None]],
        ) -> None:
            nonlocal selector_occurrence_count
            unique_identifiers = sorted({
                (kind, identifier, pointer)
                for kind, identifier, pointer in occurrence_identifiers_value
                if identifier is not None and pointer is not None
            })
            for kind, identifier, pointer in unique_identifiers:
                inventory_add(kind, identifier, pointer)
                covered.add((kind[:-1], identifier))
            if _preflight_only:
                domain_occurrence_plans.append({"occurrence_id": occurrence_id, "identifiers": unique_identifiers})
            else:
                expected_plan = domain_preflight_plans[domain]["occurrences"][selector_occurrence_count]
                if expected_plan["occurrence_id"] != occurrence_id or expected_plan["identifiers"] != unique_identifiers:
                    raise RuntimeError(f"combination-interaction occurrence plan drift for {occurrence_id}")
            selector_occurrence_count += 1
            context_value = context()
            identifier_ids: dict[str, list[str]] = {}
            pointer_overrides: dict[str, dict[str, str]] = {}
            for kind, identifier, pointer in unique_identifiers:
                identifier_ids.setdefault(kind, [])
                if identifier not in identifier_ids[kind]:
                    identifier_ids[kind].append(identifier)
                canonical_pointer = backfill_pointers[kind].get(identifier)
                if canonical_pointer is not None and pointer != canonical_pointer:
                    pointer_overrides.setdefault(kind, {}).setdefault(identifier, pointer)
            occurrence_record = {
                "id_kind": "occurrence",
                "id": occurrence_id,
                "json_pointer": context_value["native_occurrence_pointer"],
                "native_occurrence_id": occurrence_id,
                "occurrence_origin": origin,
                "status": native_status,
                "record_kind": record_kind,
                "native_empirical_status": native_status,
                "native_blocking_codes": clone(context_value.get("native_blocking_codes", [])),
                "native_blocking_reasons": clone(context_value.get("native_blocking_reasons", [])),
                "native_status_reason": context_value.get("native_status_reason"),
                "native_scheduled_coverage_eligible": bool(context_value["scope"].get("scheduled_coverage_eligible", False)),
                "native_identifier_ids": {kind: sorted(identifier_ids[kind]) for kind in sorted(identifier_ids)},
                "native_occurrence_context": context_value,
                **coverage_fields(native_status, eligible, codes),
            }
            if pointer_overrides:
                occurrence_record["native_identifier_pointer_overrides"] = {
                    kind: dict(sorted(pointer_overrides[kind].items())) for kind in sorted(pointer_overrides)
                }
            occurrence_record["native_identifier_status_count"] = len(unique_identifiers)
            id_statuses.append(occurrence_record)

        def emit_measurement(record: Mapping[str, Any], registry: str, index: int) -> None:
            observation = registry == "observations"
            record_id = record["observation_id" if observation else "adverse_id"]
            assessment_index, assessment = (
                observation_assessments[record_id] if observation else adverse_assessments[record_id]
            )
            requirement = requirements[record["requirement_id"]]
            requirement_row = requirement_rows.get(requirement["requirement_id"])
            time_row = None
            if requirement_row is not None:
                time_row = next((
                    row for row in requirement_row["time_rows"]
                    if row["scheduled_time"] == record["scheduled_time"]
                    and record_id in row["included_record_ids"]
                    and record["unit_id"] in row["included_unit_ids"]
                ), None)
            included = (
                requirement_row is not None and requirement_row["record_complete"] is True
                and time_row is not None and time_row["analysis_status"] == "complete"
            )
            context_only = assessment["empirical_status"] == "measured_context_only_ineligible_for_naive_rechallenge"
            retained_unscheduled = (
                not observation and record["occurrence_kind"] in ("unexpected_off_schedule", "additional_same_time")
            ) or (
                observation and record["evaluation_context"] == "competing_terminal_event"
            )
            scheduled_eligible = assessment["empirical_status"] == "measured_eligible" and included and not context_only
            retained_eligible = (
                assessment["empirical_status"] == "measured_eligible" and retained_unscheduled
                and record["status"] == "measured" and not context_only
            )
            eligible = scheduled_eligible or retained_eligible
            if context_only:
                native_status = assessment["empirical_status"]
            elif record["status"] != "measured":
                native_status = record["status"]
            elif record["provenance"]["record_kind"] == "synthetic":
                native_status = "synthetic_declared"
            elif record["provenance"]["record_kind"] in ("derived", "model", "qc_only"):
                native_status = "inferred_only"
            elif not eligible:
                native_status = "insufficient"
            elif observation and record["detection_status"] in ("below_lod", "below_loq"):
                native_status = "measured_bound_declared"
            elif observation and record["detection_status"] == "observed_zero":
                native_status = "measured_observed_zero_declared"
            elif observation and record["detection_status"] == "negative":
                native_status = "measured_negative_declared"
            elif not observation and record["harm_outcome"] in ("worse_or_adverse", "nonresponse"):
                native_status = "measured_adverse_present_declared"
            else:
                native_status = "measured_declared"
            if record["status"] == "not_assessed":
                codes = ["combination_occurrence_not_assessed"]
            elif retained_eligible:
                codes = []
            elif not included:
                codes = ["combination_occurrence_not_selected"]
                if assessment["empirical_status"] != "measured_eligible":
                    codes.append("combination_occurrence_not_measured")
            elif not eligible:
                codes = ["combination_occurrence_not_measured"]
            else:
                codes = []
            if context_only:
                codes.append("combination_persistent_context_only_not_eligible")
            unit = units[record["unit_id"]]
            arm = arms[record["arm_id"]]
            stratum = strata[record["stratum_id"]]
            assay = assays[record["assay_id"]]
            qc_assessments = qc_assessments_by_requirement.get(requirement["requirement_id"], [])
            allocation = allocation_by_arm[arm["arm_id"]]

            def context():
                return {
                    "native_occurrence_pointer": f"/{'observation' if observation else 'adverse'}_assessments/{assessment_index}",
                    "native_observation" if observation else "native_adverse_record": clone(record),
                    "native_observation_assessment" if observation else "native_adverse_assessment": clone(assessment),
                    "native_unit": clone(unit),
                    "native_arm": compact_arm(arm),
                    "native_stratum": clone(stratum),
                    "native_requirement": clone(requirement),
                    "native_requirement_row": clone(requirement_row),
                    "native_requirement_time_row": clone(time_row),
                    "native_assay": clone(assay),
                    "native_qc_assessments": [compact_qc_assessment(item) for item in qc_assessments],
                    "native_regimen": clone(regimen),
                    "native_cessation_design": clone(cessation) if domain == EMPIRICAL_COMBINATION_D5 else None,
                    "native_allocation_conservation": clone(allocation) if domain in (EMPIRICAL_COMBINATION_D1, EMPIRICAL_COMBINATION_D5) else None,
                    "native_independence_accounting": clone(independence_by_arm[arm["arm_id"]]) if domain == EMPIRICAL_COMBINATION_D1 else None,
                    "native_terminal_disposition_mirror": clone(next(
                        (row for row in summary["terminal_disposition_mirror_by_arm"] if row["arm_id"] == arm["arm_id"]),
                        None,
                    )) if domain == EMPIRICAL_COMBINATION_D5 else None,
                    "scope": {
                        "scope_key": report["scope_key"], "model_class": report["model_class"], "design_class": report["design_class"],
                        "species_id": report["species_id"], "taxonomic_class": report["taxonomic_class"], "model_id": report["model_id"],
                        "population_id": report["population_id"], "arm_id": arm["arm_id"], "arm_role": allocation["arm_role"],
                        "regimen_id": regimen["regimen_id"], "component_set_id": arm["exposure_group"], "component_keys": clone(arm["component_keys"]),
                        "control_kind": arm["control_kind"], "unit_id": unit["unit_id"], "stratum_id": stratum["stratum_id"],
                        "cohort_id": record["cohort_id"], "dose_exposure_identity": clone(arm["exposure_identity"]),
                        "exposure_window": clone(arm["exposure_window"]), "period_start": arm["period_start"], "period_end": arm["period_end"],
                        "requirement_id": requirement["requirement_id"], "role": requirement["role"], "component_key": requirement["component_key"],
                        "assay_id": assay["assay_id"], "qc_ids": [qc["qc_id"] for qc in qc_assessments],
                        "observation_id" if observation else "adverse_id": record_id, "phase": record["phase"],
                        "scheduled_time": record["scheduled_time"], "actual_time": record["actual_time"], "native_unit": record.get("native_unit", requirement["native_unit"]),
                        "time_origin_id": record["time_origin_id"], "time_unit": report["time_unit"],
                        "persistent_context_only": context_only,
                        "retained_unscheduled_occurrence": retained_unscheduled,
                        "scheduled_coverage_eligible": scheduled_eligible,
                    },
                    "native_blocking_codes": clone(assessment["blocking_codes"]),
                    "native_blocking_reasons": clone(assessment["blocking_reasons"]),
                    "native_status_reason": record["status_reason"],
                }

            emit_occurrence(
                f"{'observation' if observation else 'adverse'}:{record_id}",
                "native_observation_assessment" if observation else "native_adverse_assessment",
                native_status, record["provenance"]["record_kind"], eligible, codes, context,
                occurrence_identifiers(record, registry, index),
            )

        for observation in domain_observations:
            emit_measurement(observation, "observations", observation_indexes[observation["observation_id"]])
        for adverse in domain_adverse:
            emit_measurement(adverse, "adverse_records", adverse_indexes[adverse["adverse_id"]])

        if domain == EMPIRICAL_COMBINATION_D5 and native_mirror_active:
            for allocation in report["allocation_conservation"]:
                arm_id = allocation["arm_id"]
                for unit_id in sorted({unit_id for values in allocation["terminal_disposition_ids"].values() for unit_id in values}):
                    unit = units[unit_id]
                    arm = arms[arm_id]
                    mirror_identifiers = mirror_occurrence_identifiers(allocation, unit_id)

                    def mirror_context():
                        return {
                            "native_occurrence_pointer": f"/units/{unit_indexes[unit_id]}/terminal_disposition",
                            "native_unit": clone(unit), "native_arm": clone(arm), "native_stratum": clone(strata[arm["stratum_id"]]),
                            "native_allocation_conservation": clone(allocation),
                            "native_terminal_disposition_mirror": clone(next(
                                (row for row in summary["terminal_disposition_mirror_by_arm"] if row["arm_id"] == arm_id),
                                None,
                            )),
                            "native_cessation_design": clone(cessation),
                            "scope": {
                                "scope_key": report["scope_key"], "arm_id": arm_id, "regimen_id": regimen["regimen_id"],
                                "component_set_id": arm["exposure_group"], "unit_id": unit_id, "stratum_id": arm["stratum_id"],
                                "cohort_id": arm["cohort_id"], "terminal_disposition": unit["terminal_disposition"],
                                "terminal_time": unit["terminal_time"], "post_discontinuation_mirror": cessation is not None and unit_id in set(cessation["post_discontinuation_event_unit_ids"]),
                                "persistent_context_only": True,
                            },
                            "native_blocking_codes": clone(gate["blocking_codes"]),
                            "native_blocking_reasons": clone(gate["blocking_reasons"]),
                            "native_status_reason": "Terminal and post-discontinuation mirrors are occurrence-local context and cannot replace eligible measured D5 records.",
                        }

                    emit_occurrence(
                        f"terminal_mirror:{arm_id}:{unit_id}", "native_terminal_disposition_mirror",
                        "unknown" if unit["terminal_disposition"] == "unknown" else "measured_context_only",
                        unit["provenance"]["record_kind"], False, ["combination_mirror_context_only_not_eligible"],
                        mirror_context, mirror_identifiers,
                    )

        backfill_entries: list[tuple[str, str, str, list[str]]] = []
        for kind in COMBINATION_SELECTOR_KINDS:
            if kind in COMBINATION_SOURCE_LEVEL_SELECTOR_KINDS:
                continue
            singular = kind[:-1]
            for identifier in sorted(identifiers[kind]):
                if (singular, identifier) in covered:
                    continue
                pointer = backfill_pointers[kind].get(identifier)
                if pointer is None:
                    raise ValueError(f"source {source_id} lacks a deterministic native backfill pointer for {singular} {identifier}")
                if singular == "assay_id":
                    codes = ["assay_qc_only_not_measurement" if any(qc["assay_id"] == identifier for qc in domain_qc) else "assay_no_measurement_observation"]
                elif singular == "qc_id":
                    codes = ["combination_qc_only_not_measurement"]
                elif singular == "unit_id":
                    codes = ["combination_unit_id_not_observed"]
                else:
                    codes = [f"combination_{singular}_not_observed"]
                backfill_entries.append((singular, identifier, pointer, codes))
        for singular, identifier, pointer, codes in backfill_entries:
            id_statuses.append({
                "id_kind": singular, "id": identifier, "status": "not_assessed",
                "record_kind": entry["provenance"]["record_kind"], "json_pointer": pointer,
                "occurrence_origin": "native_registry_backfill", "native_blocking_codes": [],
                "native_blocking_reasons": [], "native_status_reason": None,
                **coverage_fields("not_assessed", False, codes),
            })
        total_identifier_statuses = sum(item.get("native_identifier_status_count", 1) for item in id_statuses)
        snapshot = {
            "summary": summary,
            "native_observations": domain_observations,
            "native_observation_assessments": [
                item for item in report["observation_assessments"] if item["domain"] == domain
            ],
            "native_adverse_records": domain_adverse,
            "native_adverse_assessments": [
                item for item in report["adverse_assessments"] if item["domain"] == domain
            ],
            "native_qc_assessments": [
                item for item in report["qc_assessments"]
                if requirements[item["requirement_id"]]["domain"] == domain
            ],
            "native_requirements": domain_requirements,
            "native_evidence_ledger": entry,
        }
        pointer_table = {kind: dict(sorted(backfill_pointers[kind].items())) for kind in COMBINATION_SELECTOR_KINDS}
        if _preflight_only:
            occurrence_status_count = sum(len(plan["identifiers"]) for plan in domain_occurrence_plans)
            domain_preflight_plans[domain] = {
                "occurrences": domain_occurrence_plans,
                "backfill_status_count": len(backfill_entries),
                "status_record_count": occurrence_status_count + len(backfill_entries),
            }
            if total_identifier_statuses != occurrence_status_count + len(backfill_entries):
                raise RuntimeError(f"combination-interaction status plan drift for {domain}")
            planned_status_records += total_identifier_statuses
            planned_occurrence_total += len(domain_occurrence_plans)
            native_statuses = sorted({f"{item['status']}|record_kind={item['record_kind']}" for item in id_statuses})
            if not native_statuses:
                native_statuses = [f"{gate['evidence_status']}|record_kind=unavailable"]
            preview_domains.append({
                "domain": domain, "json_pointer": f"/evidence_gates/{_pointer_token(domain)}",
                "evidence_status": gate["evidence_status"], "native_statuses": native_statuses,
                "identifier_inventory": {kind: sorted(values) for kind, values in identifiers.items()},
                "native_identifier_statuses": id_statuses,
                "native_gate": {"name": domain, "json_pointer": f"/evidence_gates/{_pointer_token(domain)}", "gate_passed": gate["gate_passed_for_research_evidence"]},
                "native_evidence_snapshot": snapshot, "native_gate_snapshot": gate,
                "native_selector_occurrence_count": selector_occurrence_count,
                "native_selector_status_count": total_identifier_statuses,
                "native_identifier_record_count": len(id_statuses),
                "native_identifier_pointers": pointer_table,
            })
            continue
        expected_domain_plan = domain_preflight_plans[domain]
        if selector_occurrence_count != len(expected_domain_plan["occurrences"]) or total_identifier_statuses != expected_domain_plan["status_record_count"]:
            raise RuntimeError(f"combination-interaction status plan drift for {domain}")
        id_statuses.sort(key=lambda item: (item["id_kind"], item["id"], item.get("json_pointer") or ""))
        domain_record = _empirical_domain(
            domain, gate, {kind: sorted(values) for kind, values in identifiers.items()}, id_statuses, snapshot,
        )
        domain_record["native_selector_occurrence_count"] = selector_occurrence_count
        domain_record["native_selector_status_count"] = total_identifier_statuses
        domain_record["native_identifier_record_count"] = len(id_statuses)
        domain_record["native_identifier_pointers"] = pointer_table
        domains.append(domain_record)

    if _preflight_only:
        if planned_status_records != early_status_records or planned_occurrence_total != early_occurrence_total:
            raise RuntimeError("combination-interaction early status/work accounting drift")
        preflight_status_work = planned_status_records + planned_occurrence_total
        preflight_usage = {
            "source_bytes": {"used": int(pin["bytes"]), "charged_before_occurrence_materialization": True},
            "json_nodes": {"used": json_nodes, "charged_before_occurrence_materialization": True},
            "json_nesting": {"used": json_nesting, "charged_before_occurrence_materialization": True},
            "json_string_bytes": {"used": json_string_bytes, "charged_before_occurrence_materialization": True},
            "candidate_scopes": {"used": report["resource_usage"]["budget"]["candidate_scopes"], "charged_before_occurrence_materialization": True},
            "occurrences": {"used": planned_occurrence_total, "charged_before_occurrence_materialization": True},
            "comparisons": {"used": report["resource_usage"]["budget"]["required_combinations"], "charged_before_occurrence_materialization": True},
            "unit_components": {"used": len(report["units"]) + len(report["assignment_components"]), "charged_before_occurrence_materialization": True},
            "arms_strata": {"used": len(report["arms"]) + len(report["strata"]), "charged_before_occurrence_materialization": True},
            "requirements_schedules": {"used": len(report["requirements"]) + sum(len(item["schedule"]) for item in report["requirements"]), "charged_before_occurrence_materialization": True},
            "assay_qc": {"used": len(report["assays"]) + len(report["qc_records"]), "charged_before_occurrence_materialization": True},
            "observations_adverse": {"used": len(report["observations"]) + len(report["adverse_records"]), "charged_before_occurrence_materialization": True},
            "mirrors": {"used": mirror_occurrence_count, "charged_before_occurrence_materialization": True},
            "preflight_status_records": {"used": planned_status_records, "charged_before_status_materialization": True},
            "preflight_status_work": {"used": preflight_status_work, "charged_before_occurrence_materialization": True},
            "serialized_lower_bound_bytes": {"used": 0, "charged_before_occurrence_materialization": True, "conservative_lower_bound": True, "strict_non_underestimating": True},
        }
        for usage_key, limit_name in _COMBINATION_SCHEMA_CONFIG["adapter_limits"]:
            limit = _limit_value(limit_name)
            preflight_usage[usage_key]["limit"] = limit
            if usage_key != "serialized_lower_bound_bytes" and preflight_usage[usage_key]["used"] > limit:
                raise ValueError(f"combination-interaction adapter {usage_key} exceeds {limit} before occurrence/status materialization")
        native_inventory_preview = {
            kind: sorted(set().union(*(values[kind] for values in inventory_by_domain.values())))
            for kind in COMBINATION_SELECTOR_KINDS
        }
        strict_bound = 0
        for _iteration in range(8):
            candidate = _combination_source_symbolic_size(
                source_id, report, pin, scope_id, preview_domains, preflight_usage, native_inventory_preview, 2,
            ) + MAX_COMBINATION_SERIALIZED_MARGIN_BYTES
            preflight_usage["serialized_lower_bound_bytes"]["used"] = candidate
            if candidate == strict_bound:
                break
            strict_bound = candidate
        else:
            raise RuntimeError("combination-interaction serialized bound did not converge")
        if strict_bound > _schema_limit_value(_COMBINATION_SCHEMA_CONFIG, 'serialized_lower_bound_bytes'):
            raise ValueError(
                f"combination-interaction adapter serialized lower bound exceeds {_schema_limit_value(_COMBINATION_SCHEMA_CONFIG, 'serialized_lower_bound_bytes')} before occurrence/status materialization"
            )
        final_plan = {
            "_combination_plan": True, "native_report": report, "source_id": source_id, "pin": pin,
            "scope_id": scope_id, "domains": domain_preflight_plans, "resource_usage": preflight_usage,
        }
        if _cached_plan is not None and _cached_plan.get("accounting_only"):
            _cached_plan.clear()
            _cached_plan.update(final_plan)
            return _cached_plan
        return final_plan
    native_inventory = {
        kind: sorted(set().union(*(values[kind] for values in inventory_by_domain.values())))
        for kind in COMBINATION_SELECTOR_KINDS
    }
    return _combination_source_result(
        source_id, report, pin, scope_id, domains, adapter_resource_usage, native_inventory, clone,
    )


def _genomic_json_stats(value: Any) -> tuple[int, int, int]:
    return _schema_json_stats(value, _GENOMIC_SCHEMA_CONFIG)


def _genomic_occurrence_identifier_digest(
    identifiers: Sequence[tuple[str, Any, str | None]],
) -> str:
    digest = hashlib.sha256()
    for kind, identifier, pointer in identifiers:
        for part in (kind, identifier, pointer):
            type_tag = type(part).__name__.encode("ascii")
            encoded = str(part).encode("utf-8")
            digest.update(len(type_tag).to_bytes(4, "big"))
            digest.update(type_tag)
            digest.update(len(encoded).to_bytes(8, "big"))
            digest.update(encoded)
    return digest.hexdigest()


_GENOMIC_IDENTIFIER_CACHE_REQUIRED_KEYS = (
    "component_identifiers",
    "unit_base_identifiers",
    "unit_terminal_identifiers",
    "unallocated_inventory",
    "arm_analyzed_units",
)
_GENOMIC_IDENTIFIER_CACHE_OBJECT_KEYS = (
    "component_identifiers",
    "unit_base_identifiers",
    "unit_terminal_identifiers",
    "arm_analyzed_units",
)


def _empty_genomic_identifier_cache() -> dict[str, Any]:
    cache: dict[str, Any] = {}
    for key in _GENOMIC_IDENTIFIER_CACHE_REQUIRED_KEYS:
        cache[key] = None if key == "unallocated_inventory" else {}
    return cache


def _validate_genomic_identifier_entries(value: Any, name: str) -> Sequence[Any]:
    entries = _sequence(value, name)
    for index, entry in enumerate(entries):
        if isinstance(entry, (str, bytes, bytearray)) or not isinstance(entry, Sequence):
            raise ValueError(f"{name}[{index}] must be a 3-entry array")
        if len(entry) != 3:
            raise ValueError(f"{name}[{index}] must contain exactly 3 entries")
        kind, identifier, pointer = entry
        if (
            not isinstance(kind, str)
            or not isinstance(identifier, str)
            or (pointer is not None and not isinstance(pointer, str))
        ):
            raise ValueError(f"{name}[{index}] has malformed identifier entries")
    return entries


def _validate_genomic_identifier_cache(
    identifier_cache: Any, source_id: str,
) -> MutableMapping[str, Any]:
    if not isinstance(identifier_cache, Mapping):
        raise ValueError(
            f"source {source_id} genomic-instability cached plan identifier_cache must be an object"
        )
    if not isinstance(identifier_cache, MutableMapping):
        raise ValueError(
            f"source {source_id} genomic-instability cached plan identifier_cache must be a mutable object"
        )
    if any(not isinstance(key, str) for key in identifier_cache):
        raise ValueError(
            f"source {source_id} genomic-instability cached plan identifier_cache keys must be strings"
        )
    missing = [key for key in _GENOMIC_IDENTIFIER_CACHE_REQUIRED_KEYS if key not in identifier_cache]
    if missing:
        raise ValueError(
            f"source {source_id} genomic-instability cached plan identifier_cache is missing required field(s): "
            f"{', '.join(missing)}"
        )
    unknown = [key for key in identifier_cache if key not in _GENOMIC_IDENTIFIER_CACHE_REQUIRED_KEYS]
    if unknown:
        raise ValueError(
            f"source {source_id} genomic-instability cached plan identifier_cache has unknown field(s): "
            f"{_bounded_key_sample(unknown)}"
        )
    non_object = [
        key for key in _GENOMIC_IDENTIFIER_CACHE_OBJECT_KEYS
        if not isinstance(identifier_cache[key], Mapping)
    ]
    if non_object:
        raise ValueError(
            f"source {source_id} genomic-instability cached plan identifier_cache field(s) must be objects: "
            f"{', '.join(non_object)}"
        )
    non_mutable = [
        key for key in _GENOMIC_IDENTIFIER_CACHE_OBJECT_KEYS
        if not isinstance(identifier_cache[key], MutableMapping)
    ]
    if non_mutable:
        raise ValueError(
            f"source {source_id} genomic-instability cached plan identifier_cache field(s) must be mutable objects: "
            f"{', '.join(non_mutable)}"
        )
    for key in _GENOMIC_IDENTIFIER_CACHE_OBJECT_KEYS:
        entries_by_id = identifier_cache[key]
        for map_key, value in entries_by_id.items():
            if not isinstance(map_key, str):
                raise ValueError(
                    f"source {source_id} genomic-instability cached plan identifier_cache {key} keys must be strings"
                )
            entry_name = (
                f"source {source_id} genomic-instability cached plan identifier_cache "
                f"{key}[{_bounded_repr(map_key)}]"
            )
            if key == "arm_analyzed_units":
                items = _sequence(value, entry_name)
                for index, item in enumerate(items):
                    if not isinstance(item, str):
                        raise ValueError(f"{entry_name}[{index}] must be a string")
            else:
                _validate_genomic_identifier_entries(value, entry_name)
    inventory = identifier_cache["unallocated_inventory"]
    if inventory is not None:
        inventory_name = (
            f"source {source_id} genomic-instability cached plan identifier_cache unallocated_inventory"
        )
        items = _sequence(inventory, inventory_name)
        for index, item in enumerate(items):
            if isinstance(item, (str, bytes, bytearray)) or not isinstance(item, Sequence):
                raise ValueError(f"{inventory_name}[{index}] must be a 3-entry array")
            if len(item) != 3:
                raise ValueError(f"{inventory_name}[{index}] must contain exactly 3 entries")
            unit_id, base_entries, terminal_entries = item
            if not isinstance(unit_id, str):
                raise ValueError(f"{inventory_name}[{index}][0] must be a string")
            _validate_genomic_identifier_entries(base_entries, f"{inventory_name}[{index}][1]")
            _validate_genomic_identifier_entries(terminal_entries, f"{inventory_name}[{index}][2]")
    return identifier_cache


class _Sha256StreamingWriter:
    __slots__ = ("_hasher",)

    def __init__(self) -> None:
        self._hasher = hashlib.sha256()

    def write(self, chunk: bytes) -> None:
        self._hasher.update(chunk)

    def check_string(self, value: str, *, extra_bytes: int = 0) -> None:
        return None

    def hexdigest(self) -> str:
        return self._hasher.hexdigest()


def _genomic_identifier_cache_digest(identifier_cache: Mapping[str, Any], source_sha256: str) -> str:
    normalized: dict[str, Any] = {}
    for key in _GENOMIC_IDENTIFIER_CACHE_REQUIRED_KEYS:
        value = identifier_cache[key]
        if key == "unallocated_inventory" and value is None:
            value = ()
        normalized[key] = value
    writer = _Sha256StreamingWriter()
    try:
        _emit_genomic_canonical({
            "source_sha256": source_sha256,
            "identifier_cache": normalized,
        }, writer)
    except (TypeError, ValueError, KeyError, OverflowError, RecursionError) as error:
        raise ValueError(
            f"genomic-instability cached plan identifier_cache cannot be canonicalized: {error}"
        ) from error
    return writer.hexdigest()


def _genomic_raw_structural_work(document: Mapping[str, Any]) -> tuple[int, int]:
    return _raw_structural_work(document, _GENOMIC_SCHEMA_CONFIG)


def _genomic_context_id(prefix: str, value: Any, source_sha256: str) -> str:
    return _schema_context_id(prefix, value, source_sha256, _canonical_genomic_json)


def _genomic_source_fields(
    source_id: str,
    report: Mapping[str, Any],
    domains: Sequence[Mapping[str, Any]],
    adapter_resource_usage: Mapping[str, Any],
    native_inventory: Mapping[str, Any],
    clone,
) -> dict[str, Any]:
    return {
        "dataset_id": report["dataset_id"],
        "scope_key": report["scope_key"],
        "native_scope_key": report["scope_key"],
        "species_id": report["species_id"],
        "taxonomic_class": report["taxonomic_class"],
        "model_id": report["model_id"],
        "branch_id": report["branch_id"],
        "tissue_or_organ_id": report["tissue_or_organ_id"],
        "population_id": report["population_id"],
        "population_description": report["population_description"],
        "model_class": report["model_class"],
        "design_class": report["design_class"],
        "unit_kind": report["unit_kind"],
        "time_origin_id": report["time_origin_id"],
        "time_unit": report["time_unit"],
        "maximum_followup": report["maximum_followup"],
        "native_scope": clone(report["research_scope"]),
        "native_index_exposure": clone(report["index_exposure"]),
        "native_research_scope": clone(report["research_scope"]),
        "native_design_reporting_inventory": clone(report["design_reporting_inventory"]),
        "native_observational_design": clone(report["observational_design"]),
        "native_cessation_design": clone(report["cessation_design"]),
        "native_cessation_summary": clone(report["cessation_summary"]),
        "dataset_provenance": clone(report["dataset_provenance"]),
        "native_dataset_provenance": clone(report["dataset_provenance"]),
        "parameterization_status": report["research_completeness"]["evidence_status"],
        "native_research_completeness": clone(report["research_completeness"]),
        "native_input_summary": clone(report["input_summary"]),
        "native_resource_usage": clone(report["resource_usage"]),
        "genomic_adapter_resource_usage": adapter_resource_usage,
        "native_independence_accounting": clone(report["independence_accounting"]),
        "native_allocation_conservation": clone(report["allocation_conservation"]),
        "native_strata": clone(report["strata"]),
        "native_arms": clone(report["arms"]),
        "native_assignment_components": clone(report["assignment_components"]),
        "native_units": clone(report["units"]),
        "native_requirements": clone(report["requirements"]),
        "native_assays": clone(report["assays"]),
        "native_qc_records": clone(report["qc_records"]),
        "native_qc_assessments": clone(report["qc_assessments"]),
        "native_observations": clone(report["observations"]),
        "native_observation_assessments": clone(report["observation_assessments"]),
        "native_inventory_records": clone(report["inventory_records"]),
        "native_evidence_ledger": clone(report["evidence_ledger"]),
        "native_domain_summaries": clone(report["domain_summaries"]),
        "native_evidence_gates": clone(report["evidence_gates"]),
        "native_identifier_inventory": native_inventory,
        "native_comparison_direction": "typed_native_genomic_instability_oncogenic_whole_occurrence_accounting_no_cross_source_model_design_species_population_exposure_arm_role_control_stratum_cohort_site_assignment_unit_tissue_organ_requirement_assay_qc_time_clone_lineage_lesion_pathology_terminal_or_source_stitching",
        "native_comparison_basis": "Per-domain exact native observation occurrence and D6 terminal/post-discontinuation context mirror accounting; no registry, cross-occurrence, cross-unit, cross-arm, cross-stratum, cross-assay, cross-time, cross-clone, cross-lesion, cross-pathology, cross-terminal, or source substitution and no biological, clinical, risk, safety, or composite score.",
        "native_state_semantics": "D1 exposure/persistence/baseline/denominator, D2 chromosomal/structural instability, D3 somatic sequence mutation/off-target editing, D4 clonal selection/expansion, D5 pathology-confirmed neoplasia/tissue incidence, and D6 post-cessation latency/late surveillance remain separate; positive, negative, observed-zero, below-LOD, below-LOQ, assessed, unknown, unevaluable, conflicting, missing, not-assessed, synthetic, derived, model, proxy, QC-only, inferred, context-only, and insufficient states remain distinct.",
        "native_domains": domains,
        "native_claim_gates": clone(report["readiness"]),
        "native_claim_flags": clone(report["claim_flags"]),
        "native_readiness": clone(report["readiness"]),
        "native_inference_boundaries": {key: False for key in report["claim_flags"]},
        "native_nonclaims": clone(report["nonclaims"]),
        "native_limitations": _string_array(
            [report["limitations"], *report["method_limitations"]],
            f"source {source_id}.limitations",
            maximum_items=64,
        ),
    }


def _genomic_source_parts(
    source_id: str,
    report: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    domains: Sequence[Mapping[str, Any]],
    adapter_resource_usage: Mapping[str, Any],
    native_inventory: Mapping[str, Any],
    clone,
) -> tuple[dict[str, Any], Mapping[str, Any]]:
    return _schema_source_parts(
        source_id,
        GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA,
        "analysis_kind",
        GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_ANALYSIS_KIND,
        pin,
        scope_id,
        _genomic_source_fields(
            source_id, report, domains, adapter_resource_usage, native_inventory, clone,
        ),
    )


def _genomic_symbolic_object_size(entries: Sequence[tuple[str, Any]], level: int) -> int:
    return _schema_symbolic_object_size(entries, level, _canonical_genomic_number)


def _genomic_source_symbolic_size(
    source_id: str,
    report: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    domains: Sequence[Mapping[str, Any]],
    adapter_resource_usage: Mapping[str, Any],
    native_inventory: Mapping[str, Any],
    level: int,
) -> int:
    base, fields = _genomic_source_parts(
        source_id, report, pin, scope_id, domains, adapter_resource_usage,
        native_inventory, lambda value: value,
    )
    return _genomic_symbolic_object_size([*base.items(), *fields.items()], level)


def _genomic_source_result(
    source_id: str,
    report: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    domains: Sequence[Mapping[str, Any]],
    adapter_resource_usage: Mapping[str, Any],
    native_inventory: Mapping[str, Any],
    clone,
) -> dict[str, Any]:
    base, fields = _genomic_source_parts(
        source_id, report, pin, scope_id, domains, adapter_resource_usage, native_inventory, clone,
    )
    return _schema_source_result(base, fields)

def _adapt_genomic_instability_oncogenic_empirical(
    source_id: str,
    document: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    _preflight_only: bool = False,
    _cached_plan: Mapping[str, Any] | None = None,
    _accounting_only: bool = False,
) -> dict[str, Any]:
    """Account raw bytes first, exact-plan, then materialize after aggregate acceptance."""
    if not _preflight_only and _cached_plan is None:
        plan = _adapt_genomic_instability_oncogenic_empirical(
            source_id, document, pin, scope_id, _preflight_only=True,
        )
        return _adapt_genomic_instability_oncogenic_empirical(
            source_id, document, pin, scope_id, _cached_plan=plan,
        )
    clone = (lambda value: value) if _preflight_only else copy.deepcopy
    raw_accounting: dict[str, int] | None = None
    if _cached_plan is not None:
        report = _cached_plan_current_report(document, _cached_plan, source_id, scope_id, pin, "genomic-instability")
        raw_accounting = _cached_plan.get("raw_accounting")
    else:
        if not isinstance(document, Mapping):
            raise ValueError(f"source {source_id} report must be a JSON object")
        if int(pin["bytes"]) > _schema_limit_value(_GENOMIC_SCHEMA_CONFIG, 'source_bytes'):
            raise ValueError(
                f"genomic-instability adapter source_bytes exceeds {_schema_limit_value(_GENOMIC_SCHEMA_CONFIG, 'source_bytes')} before native validation"
            )
        try:
            json_nodes, json_nesting, json_string_bytes = _genomic_json_stats(document)
            raw_registry_items, raw_structure_work = _genomic_raw_structural_work(document)
        except (TypeError, KeyError, AttributeError, IndexError, OverflowError, RecursionError) as error:
            raise ValueError(
                f"source {source_id} genomic-instability raw accounting is malformed: {error}"
            ) from error
        raw_accounting = {
            "json_nodes": json_nodes,
            "json_nesting": json_nesting,
            "json_string_bytes": json_string_bytes,
            "raw_registry_items": raw_registry_items,
            "raw_structure_work": raw_structure_work,
        }
        if document.get("schema_id") != GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA:
            raise ValueError(f"source {source_id} has unsupported genomic-instability oncogenic empirical schema")
        if document.get("scope_id") != scope_id:
            raise ValueError(f"source {source_id} scope_id does not match its declared request scope label")
        if (
            document.get("analysis_kind") != GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_ANALYSIS_KIND
            or document.get("scope_key") != GENOMIC_INSTABILITY_ONCOGENIC_SCOPE_KEY
            or document.get("research_only") is not True
            or document.get("scope_provenance") != "declared_unverified"
            or document.get("scope_authenticated") is not False
            or document.get("nonclaims") != GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_NONCLAIMS
        ):
            raise ValueError(
                f"source {source_id} has inconsistent genomic-instability oncogenic empirical identity/nonclaims"
            )
        completeness = document.get("research_completeness")
        claim_flags = document.get("claim_flags")
        if (
            not isinstance(completeness, Mapping)
            or completeness.get("maximum_positive_claim")
            not in ("none", GENOMIC_INSTABILITY_ONCOGENIC_MAXIMUM_POSITIVE_CLAIM)
            or not isinstance(claim_flags, Mapping)
            or not claim_flags
            or any(value is not False for value in claim_flags.values())
        ):
            raise ValueError(
                f"source {source_id} has inconsistent genomic-instability readiness or claim ceilings"
            )
        try:
            report = _validate_genomic_instability_oncogenic_empirical_report(document, source_id=source_id)
        except (TypeError, AttributeError, KeyError, IndexError, OverflowError, RecursionError, ArithmeticError) as error:
            raise ValueError(
                f"source {source_id} genomic-instability oncogenic report is malformed: {error}"
            ) from error

    def indexes(registry: str, id_field: str) -> dict[str, int]:
        return {item[id_field]: index for index, item in enumerate(report[registry])}

    strata = {item["stratum_id"]: item for item in report["strata"]}
    stratum_indexes = indexes("strata", "stratum_id")
    arms = {item["arm_id"]: item for item in report["arms"]}
    arm_indexes = indexes("arms", "arm_id")
    assignment_components = {
        item["component_id"]: item for item in report["assignment_components"]
    }
    assignment_component_indexes = indexes("assignment_components", "component_id")
    units = {item["unit_id"]: item for item in report["units"]}
    unit_indexes = indexes("units", "unit_id")
    requirements = {item["requirement_id"]: item for item in report["requirements"]}
    requirement_indexes = indexes("requirements", "requirement_id")
    assays = {item["assay_id"]: item for item in report["assays"]}
    assay_indexes = indexes("assays", "assay_id")
    qc_indexes = indexes("qc_records", "qc_id")
    observation_indexes = indexes("observations", "observation_id")
    observation_assessments = {
        item["observation_id"]: (index, item)
        for index, item in enumerate(report["observation_assessments"])
    }
    qc_by_requirement: dict[str, list[Mapping[str, Any]]] = {}
    qc_assessments_by_requirement: dict[str, list[Mapping[str, Any]]] = {}
    for item in report["qc_records"]:
        qc_by_requirement.setdefault(item["requirement_id"], []).append(item)
    for item in report["qc_assessments"]:
        qc_assessments_by_requirement.setdefault(item["requirement_id"], []).append(item)
    allocation_by_arm = {item["arm_id"]: item for item in report["allocation_conservation"]}
    independence_by_arm = {item["arm_id"]: item for item in report["independence_accounting"]}
    unit_arm: dict[str, str] = {}
    for arm in report["arms"]:
        for unit_id in arm["allocated_unit_ids"]:
            unit_arm[unit_id] = arm["arm_id"]
    unallocated_unit_ids = tuple(sorted(unit_id for unit_id in units if unit_id not in unit_arm))
    mirror_unit_ids = tuple(sorted(unit_id for unit_id in units if unit_id in unit_arm))
    cessation = report["cessation_design"]
    cessation_summary = report["cessation_summary"]
    risk_sets_by_arm: dict[str, tuple[int, Mapping[str, Any]]] = {}
    if cessation is not None and isinstance(cessation.get("late_surveillance"), Mapping):
        for index, risk_set in enumerate(cessation["late_surveillance"]["late_risk_sets"]):
            risk_sets_by_arm[risk_set["arm_id"]] = (index, risk_set)
    index_exposure = report["index_exposure"]
    late_risk_bucket_statuses = (
        ("at_risk_through_final_unit_ids", "at_risk"),
        ("death_before_late_unit_ids", "death_before_late"),
        ("death_during_late_unit_ids", "death_during_late"),
        ("lost_to_followup_unit_ids", "lost_to_followup"),
        ("withdrawn_unit_ids", "withdrawn"),
        ("competing_event_unit_ids", "competing_event"),
        ("unknown_late_status_unit_ids", "unknown"),
    )
    risk_status_by_arm: dict[str, dict[str, str]] = {}
    for arm_id, (_risk_index, risk_set) in risk_sets_by_arm.items():
        statuses: dict[str, str] = {}
        for bucket, status in late_risk_bucket_statuses:
            for unit_id in risk_set.get(bucket, ()):
                statuses.setdefault(unit_id, status)
        risk_status_by_arm[arm_id] = statuses

    late_risk_set_id_cache: dict[str, str] = {}

    def late_risk_set_id(arm_id: str) -> str | None:
        if arm_id not in risk_sets_by_arm:
            return None
        cached = late_risk_set_id_cache.get(arm_id)
        if cached is None:
            cached = _genomic_context_id(
                "late_risk_set",
                {"arm_id": arm_id, "risk_set": risk_sets_by_arm[arm_id][1]},
                pin["sha256"],
            )
            late_risk_set_id_cache[arm_id] = cached
        return cached

    def late_unit_risk_status(arm_id: str, unit_id: str) -> str | None:
        return risk_status_by_arm.get(arm_id, {}).get(unit_id)

    source_identifiers: list[tuple[str, Any, str | None]] = [
        ("model_class_ids", report["model_class"], "/model_class"),
        ("design_class_ids", report["design_class"], "/design_class"),
        ("species_ids", report["species_id"], "/species_id"),
        ("taxonomic_class_ids", report["taxonomic_class"], "/taxonomic_class"),
        ("model_ids", report["model_id"], "/model_id"),
        ("branch_ids", report["branch_id"], "/branch_id"),
        ("tissue_or_organ_ids", report["tissue_or_organ_id"], "/tissue_or_organ_id"),
        ("population_ids", report["population_id"], "/population_id"),
        ("unit_kind_ids", report["unit_kind"], "/unit_kind"),
        ("exposure_ids", index_exposure["exposure_id"], "/index_exposure/exposure_id"),
        ("exposure_version_ids", index_exposure["exposure_version"], "/index_exposure/exposure_version"),
        ("product_mode_ids", index_exposure["product_mode"], "/index_exposure/product_mode"),
        ("editing_modality_ids", index_exposure["editing_modality"], "/index_exposure/editing_modality"),
        ("provenance_kind_ids", report["dataset_provenance"]["record_kind"], "/dataset_provenance/record_kind"),
        ("provenance_kind_ids", index_exposure["provenance"]["record_kind"], "/index_exposure/provenance/record_kind"),
        ("provenance_kind_ids", report["design_reporting_inventory"]["provenance"]["record_kind"], "/design_reporting_inventory/provenance/record_kind"),
    ]
    if report["observational_design"] is not None:
        source_identifiers.append((
            "provenance_kind_ids", report["observational_design"]["provenance"]["record_kind"],
            "/observational_design/provenance/record_kind",
        ))
    if cessation is not None:
        source_identifiers.append((
            "provenance_kind_ids", cessation["provenance"]["record_kind"],
            "/cessation_design/provenance/record_kind",
        ))
    for locus_index, locus in enumerate(index_exposure["target_loci"]):
        source_identifiers.append((
            "target_locus_ids", locus, f"/index_exposure/target_loci/{locus_index}",
        ))
    for component_key, component in sorted(index_exposure["component_set"].items()):
        component_pointer = f"/index_exposure/component_set/{_pointer_token(component_key)}"
        source_identifiers.extend([
            ("exposure_component_ids", component["component_id"], f"{component_pointer}/component_id"),
            ("exposure_component_type_ids", component["component_type"], f"{component_pointer}/component_type"),
            ("provenance_kind_ids", component["provenance"]["record_kind"], f"{component_pointer}/provenance/record_kind"),
        ])

    if _cached_plan is None:
        identifier_cache = _empty_genomic_identifier_cache()
    else:
        identifier_cache = _validate_genomic_identifier_cache(
            _cached_plan.get("identifier_cache"), source_id,
        )
        if not _cached_plan.get("accounting_only"):
            cached_domains = _cached_plan.get("domains")
            if not isinstance(cached_domains, Mapping):
                raise ValueError(
                    f"source {source_id} genomic-instability cached plan domains must be an object"
                )
            for cached_domain in GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_DOMAINS.values():
                cached_domain_plan = cached_domains.get(cached_domain)
                if not isinstance(cached_domain_plan, Mapping):
                    raise ValueError(
                        f"source {source_id} genomic-instability cached plan is missing domain plan for {cached_domain}"
                    )
                cached_occurrences = cached_domain_plan.get("occurrences")
                if (
                    isinstance(cached_occurrences, (str, bytes, bytearray))
                    or not isinstance(cached_occurrences, Sequence)
                ):
                    raise ValueError(
                        f"source {source_id} genomic-instability cached occurrence plans for {cached_domain} must be an array"
                    )
                for occurrence_index, cached_occurrence in enumerate(cached_occurrences):
                    if not isinstance(cached_occurrence, Mapping):
                        raise ValueError(
                            f"source {source_id} genomic-instability cached occurrence plan "
                            f"{cached_domain}[{occurrence_index}] must be an object"
                        )
                    missing_occurrence_keys = [
                        key for key in ("occurrence_id", "identifier_count", "identifier_digest")
                        if key not in cached_occurrence
                    ]
                    if missing_occurrence_keys:
                        raise ValueError(
                            f"source {source_id} genomic-instability cached occurrence plan "
                            f"{cached_domain}[{occurrence_index}] is missing required field(s): "
                            f"{', '.join(missing_occurrence_keys)}"
                        )
                    if (
                        type(cached_occurrence["identifier_count"]) is not int
                        or not isinstance(cached_occurrence["identifier_digest"], str)
                    ):
                        raise ValueError(
                            f"source {source_id} genomic-instability cached occurrence plan "
                            f"{cached_domain}[{occurrence_index}] has malformed identifier metadata"
                        )

    stratum_identifier_cache: dict[str, list[tuple[str, Any, str | None]]] = {}
    arm_identifier_cache: dict[str, list[tuple[str, Any, str | None]]] = {}
    requirement_identifier_cache: dict[tuple[str, bool], list[tuple[str, Any, str | None]]] = {}
    assay_identifier_cache: dict[str, list[tuple[str, Any, str | None]]] = {}
    qc_identifier_cache: dict[str, list[tuple[str, Any, str | None]]] = {}
    cessation_identifier_cache: dict[tuple[str, str | None, str | None], list[tuple[str, Any, str | None]]] = {}
    mirror_identifier_cache: dict[tuple[str, str], list[tuple[str, Any, str | None]]] = {}

    def stratum_identifiers(stratum_id: str) -> list[tuple[str, Any, str | None]]:
        cached = stratum_identifier_cache.get(stratum_id)
        if cached is not None:
            return cached
        index = stratum_indexes[stratum_id]
        stratum = strata[stratum_id]
        cached = [
            ("stratum_ids", stratum_id, f"/strata/{index}/stratum_id"),
            ("cohort_ids", stratum["cohort_id"], f"/strata/{index}/cohort_id"),
            ("species_ids", stratum["species_id"], f"/strata/{index}/species_id"),
            ("model_ids", stratum["model_id"], f"/strata/{index}/model_id"),
            ("branch_ids", stratum["branch_id"], f"/strata/{index}/branch_id"),
            ("tissue_or_organ_ids", stratum["tissue_or_organ_id"], f"/strata/{index}/tissue_or_organ_id"),
        ]
        stratum_identifier_cache[stratum_id] = cached
        return cached

    def arm_identifiers(arm_id: str) -> list[tuple[str, Any, str | None]]:
        cached = arm_identifier_cache.get(arm_id)
        if cached is not None:
            return cached
        index = arm_indexes[arm_id]
        arm = arms[arm_id]
        result: list[tuple[str, Any, str | None]] = [
            ("arm_ids", arm_id, f"/arms/{index}/arm_id"),
            ("arm_role_ids", arm["exposure_group"], f"/arms/{index}/exposure_group"),
            ("allocation_basis_ids", arm["allocation_basis"], f"/arms/{index}/allocation_basis"),
            ("stratum_ids", arm["stratum_id"], f"/arms/{index}/stratum_id"),
            ("cohort_ids", arm["cohort_id"], f"/arms/{index}/cohort_id"),
        ]
        if arm["control_kind"] is not None:
            result.append(("control_kind_ids", arm["control_kind"], f"/arms/{index}/control_kind"))
        arm_identifier_cache[arm_id] = result
        return result

    def component_identifiers(
        component_id: str, cache: MutableMapping[str, Any] = identifier_cache,
    ) -> tuple[tuple[str, Any, str | None], ...]:
        target = cache["component_identifiers"]
        cached = target.get(component_id)
        if cached is not None:
            return cached
        component_index = assignment_component_indexes[component_id]
        component = assignment_components[component_id]
        entries = [(
            "assignment_component_kind_ids", component["component_kind"],
            f"/assignment_components/{component_index}/component_kind",
        )]
        if component["component_kind"] == "site":
            entries.append((
                "site_ids", component_id,
                f"/assignment_components/{component_index}/component_id",
            ))
        cached = tuple(entries)
        target[component_id] = cached
        return cached

    def unit_base_identifiers(
        unit_id: str, cache: MutableMapping[str, Any] = identifier_cache,
    ) -> tuple[tuple[str, Any, str | None], ...]:
        target = cache["unit_base_identifiers"]
        cached = target.get(unit_id)
        if cached is not None:
            return cached
        index = unit_indexes[unit_id]
        unit = units[unit_id]
        component_pointer = f"/units/{index}/assignment_component_ids"
        result: list[tuple[str, Any, str | None]] = [
            ("unit_ids", unit_id, f"/units/{index}/unit_id"),
            ("stratum_ids", unit["stratum_id"], f"/units/{index}/stratum_id"),
            ("cohort_ids", unit["cohort_id"], f"/units/{index}/cohort_id"),
            ("time_origin_ids", unit["time_origin_id"], f"/units/{index}/time_origin_id"),
        ]
        for component_id in unit["assignment_component_ids"]:
            result.append(("assignment_component_ids", component_id, component_pointer))
            result.extend(component_identifiers(component_id, cache))
        cached = tuple(result)
        target[unit_id] = cached
        return cached

    def unit_terminal_identifiers(
        unit_id: str, cache: MutableMapping[str, Any] = identifier_cache,
    ) -> tuple[tuple[str, Any, str | None], ...]:
        target = cache["unit_terminal_identifiers"]
        cached = target.get(unit_id)
        if cached is not None:
            return cached
        index = unit_indexes[unit_id]
        unit = units[unit_id]
        result: list[tuple[str, Any, str | None]] = [(
            "terminal_disposition_ids", unit["terminal_disposition"],
            f"/units/{index}/terminal_disposition",
        )]
        if unit["terminal_time"] is not None:
            result.append((
                "timepoint_ids", _canonical_genomic_number(unit["terminal_time"]),
                f"/units/{index}/terminal_time",
            ))
        cached = tuple(result)
        target[unit_id] = cached
        return cached

    def add_unit_identifiers(unit_id: str, include_terminal: bool, add) -> None:
        for kind, identifier, pointer in unit_base_identifiers(unit_id):
            add(kind, identifier, pointer)
        if include_terminal:
            for kind, identifier, pointer in unit_terminal_identifiers(unit_id):
                add(kind, identifier, pointer)

    def requirement_identifiers(
        requirement: Mapping[str, Any], *, include_schedule: bool = False,
    ) -> list[tuple[str, Any, str | None]]:
        requirement_id = requirement["requirement_id"]
        cache_key = (requirement_id, include_schedule)
        cached = requirement_identifier_cache.get(cache_key)
        if cached is not None:
            return cached
        index = requirement_indexes[requirement_id]
        result: list[tuple[str, Any, str | None]] = [
            ("requirement_ids", requirement_id, f"/requirements/{index}/requirement_id"),
            ("role_ids", requirement["role"], f"/requirements/{index}/role"),
            ("domain_ids", requirement["domain"], f"/requirements/{index}/domain"),
            ("arm_ids", requirement["arm_id"], f"/requirements/{index}/arm_id"),
            ("stratum_ids", requirement["stratum_id"], f"/requirements/{index}/stratum_id"),
            ("cohort_ids", requirement["cohort_id"], f"/requirements/{index}/cohort_id"),
            ("assay_ids", requirement["assay_id"], f"/requirements/{index}/assay_id"),
            ("native_unit_ids", requirement["native_unit"], f"/requirements/{index}/native_unit"),
            ("provenance_kind_ids", requirement["provenance"]["record_kind"], f"/requirements/{index}/provenance/record_kind"),
        ]
        if include_schedule:
            for schedule_index, schedule_entry in enumerate(requirement["schedule"]):
                timestamp = _canonical_genomic_number(schedule_entry["time"])
                result.extend([
                    ("phase_ids", schedule_entry["phase"], f"/requirements/{index}/schedule/{schedule_index}/phase"),
                    ("timepoint_ids", timestamp, f"/requirements/{index}/schedule/{schedule_index}/time"),
                ])
                if requirement["domain"] == EMPIRICAL_GENOMIC_D6 and schedule_entry["phase"] in (
                    "post_cessation", "late_surveillance",
                ):
                    result.append((
                        "post_discontinuation_timepoint_ids", timestamp,
                        f"/requirements/{index}/schedule/{schedule_index}/time",
                    ))
                    if schedule_entry["phase"] == "late_surveillance":
                        result.append((
                            "late_surveillance_timepoint_ids", timestamp,
                            f"/requirements/{index}/schedule/{schedule_index}/time",
                        ))
        requirement_identifier_cache[cache_key] = result
        return result

    def assay_identifiers(assay: Mapping[str, Any]) -> list[tuple[str, Any, str | None]]:
        assay_id = assay["assay_id"]
        cached = assay_identifier_cache.get(assay_id)
        if cached is not None:
            return cached
        index = assay_indexes[assay_id]
        result: list[tuple[str, Any, str | None]] = [
            ("assay_ids", assay_id, f"/assays/{index}/assay_id"),
            ("endpoint_kind_ids", assay["endpoint_kind"], f"/assays/{index}/endpoint_kind"),
            ("measurement_class_ids", assay["measurement_class"], f"/assays/{index}/measurement_class"),
            ("matrix_ids", assay["matrix"], f"/assays/{index}/matrix"),
            ("qc_profile_ids", assay["qc_profile"], f"/assays/{index}/qc_profile"),
            ("native_unit_ids", assay["unit"], f"/assays/{index}/unit"),
            ("provenance_kind_ids", assay["provenance"]["record_kind"], f"/assays/{index}/provenance/record_kind"),
        ]
        for field, kind in (
            ("method_class", "method_class_ids"),
            ("measurement_target", "measurement_target_ids"),
            ("assay_scope", "assay_scope_ids"),
            ("cellular_resolution", "cellular_resolution_ids"),
            ("taxonomy_system", "taxonomy_system_ids"),
        ):
            value = assay[field]
            if value not in (None, "not_applicable"):
                result.append((kind, value, f"/assays/{index}/{field}"))
        assay_identifier_cache[assay_id] = result
        return result

    def qc_identifiers(requirement_id: str) -> list[tuple[str, Any, str | None]]:
        cached = qc_identifier_cache.get(requirement_id)
        if cached is not None:
            return cached
        result: list[tuple[str, Any, str | None]] = []
        for qc in qc_by_requirement.get(requirement_id, ()):
            index = qc_indexes[qc["qc_id"]]
            result.extend([
                ("qc_ids", qc["qc_id"], f"/qc_records/{index}/qc_id"),
                ("qc_component_ids", qc["component"], f"/qc_records/{index}/component"),
                ("qc_status_ids", qc["status"], f"/qc_records/{index}/status"),
                ("provenance_kind_ids", qc["provenance"]["record_kind"], f"/qc_records/{index}/provenance/record_kind"),
            ])
        qc_identifier_cache[requirement_id] = result
        return result

    def cessation_identifiers(
        domain: str, arm_id: str | None = None, unit_id: str | None = None,
    ) -> list[tuple[str, Any, str | None]]:
        cache_key = (domain, arm_id, unit_id)
        cached = cessation_identifier_cache.get(cache_key)
        if cached is not None:
            return cached
        if domain != EMPIRICAL_GENOMIC_D6 or cessation is None:
            cessation_identifier_cache[cache_key] = []
            return []
        result: list[tuple[str, Any, str | None]] = [
            ("cessation_event_ids", cessation["cessation_event_id"], "/cessation_design/cessation_event_id"),
            ("cessation_status_ids", cessation["administration_cessation_status"], "/cessation_design/administration_cessation_status"),
            ("provenance_kind_ids", cessation["provenance"]["record_kind"], "/cessation_design/provenance/record_kind"),
        ]
        activity = cessation["activity_clearance"]
        result.extend([
            ("activity_state_ids", activity["editor_state"], "/cessation_design/activity_clearance/editor_state"),
            ("activity_state_ids", activity["vector_state"], "/cessation_design/activity_clearance/vector_state"),
        ])
        value = cessation["administration_cessation_time"]
        if value is not None:
            timestamp = _canonical_genomic_number(value)
            result.extend([
                ("timepoint_ids", timestamp, "/cessation_design/administration_cessation_time"),
                ("cessation_timepoint_ids", timestamp, "/cessation_design/administration_cessation_time"),
            ])
        for field in ("editor_clearance_time", "vector_clearance_time"):
            value = activity[field]
            if value is not None:
                timestamp = _canonical_genomic_number(value)
                result.extend([
                    ("timepoint_ids", timestamp, f"/cessation_design/activity_clearance/{field}"),
                    ("cessation_timepoint_ids", timestamp, f"/cessation_design/activity_clearance/{field}"),
                ])
        for key in ("vector_persistence", "edit_persistence"):
            state = cessation[key]["state"]
            result.append(("persistence_state_ids", state, f"/cessation_design/{key}/state"))
        lesion_clone = cessation["lesion_clone_persistence"]
        result.extend([
            ("persistence_state_ids", lesion_clone["clone_state"], "/cessation_design/lesion_clone_persistence/clone_state"),
            ("persistence_state_ids", lesion_clone["lesion_state"], "/cessation_design/lesion_clone_persistence/lesion_state"),
            ("clone_persistence_state_ids", lesion_clone["clone_state"], "/cessation_design/lesion_clone_persistence/clone_state"),
            ("lesion_persistence_state_ids", lesion_clone["lesion_state"], "/cessation_design/lesion_clone_persistence/lesion_state"),
        ])
        late = cessation["late_surveillance"]
        for field in ("risk_based_late_horizon", "late_period_start_time", "final_ascertainment_time"):
            value = late[field]
            if value is not None:
                timestamp = _canonical_genomic_number(value)
                result.extend([
                    ("timepoint_ids", timestamp, f"/cessation_design/late_surveillance/{field}"),
                    ("late_surveillance_timepoint_ids", timestamp, f"/cessation_design/late_surveillance/{field}"),
                ])
        for time_index, value in enumerate(late["post_cessation_ascertainment_times"]):
            timestamp = _canonical_genomic_number(value)
            pointer = f"/cessation_design/late_surveillance/post_cessation_ascertainment_times/{time_index}"
            result.extend([
                ("timepoint_ids", timestamp, pointer),
                ("late_surveillance_timepoint_ids", timestamp, pointer),
                ("post_discontinuation_timepoint_ids", timestamp, pointer),
            ])
        if arm_id is not None:
            risk_id = late_risk_set_id(arm_id)
            if risk_id is not None:
                risk_index = risk_sets_by_arm[arm_id][0]
                result.append((
                    "late_risk_set_ids", risk_id,
                    f"/cessation_design/late_surveillance/late_risk_sets/{risk_index}/arm_id",
                ))
            if unit_id is not None:
                status = late_unit_risk_status(arm_id, unit_id)
                if status is not None:
                    risk_index = risk_sets_by_arm[arm_id][0]
                    result.append((
                        "late_unit_risk_bucket_status_ids", status,
                        f"/cessation_design/late_surveillance/late_risk_sets/{risk_index}",
                    ))
        cessation_identifier_cache[cache_key] = result
        return result

    def synthetic_lineage_id(record: Mapping[str, Any]) -> str | None:
        clone_id = record["clone_id"]
        if clone_id is None:
            return None
        context = {
            "clone_id": clone_id,
            "unit_id": record["unit_id"],
            "tissue_region_id": record["tissue_region_id"],
            "event_id": record["event_id"],
        }
        return _genomic_context_id("lineage", context, pin["sha256"])

    def observation_identifiers(
        record: Mapping[str, Any],
    ) -> list[tuple[str, Any, str | None]]:
        record_id = record["observation_id"]
        record_index = observation_indexes[record_id]
        pointer = f"/observations/{record_index}"
        requirement = requirements[record["requirement_id"]]
        assay = assays[record["assay_id"]]
        result: list[tuple[str, Any, str | None]] = [
            *source_identifiers,
            *stratum_identifiers(record["stratum_id"]),
            *arm_identifiers(record["arm_id"]),
            *unit_base_identifiers(record["unit_id"]),
            *(
                unit_terminal_identifiers(record["unit_id"])
                if record["domain"] in (EMPIRICAL_GENOMIC_D5, EMPIRICAL_GENOMIC_D6)
                else ()
            ),
            *requirement_identifiers(requirement),
            *assay_identifiers(assay),
            *qc_identifiers(record["requirement_id"]),
            *cessation_identifiers(record["domain"], record["arm_id"], record["unit_id"]),
            ("observation_ids", record_id, f"{pointer}/observation_id"),
            ("domain_ids", record["domain"], f"{pointer}/domain"),
            ("role_ids", record["role"], f"{pointer}/role"),
            ("observation_status_ids", record["status"], f"{pointer}/status"),
            ("detection_status_ids", record["detection_status"], f"{pointer}/detection_status"),
            ("phase_ids", record["phase"], f"{pointer}/phase"),
            ("timepoint_ids", _canonical_genomic_number(record["scheduled_time"]), f"{pointer}/scheduled_time"),
            ("timepoint_ids", _canonical_genomic_number(record["actual_time"]), f"{pointer}/actual_time"),
            ("technical_artifact_kind_ids", record["technical_artifact_kind"], f"{pointer}/technical_artifact_kind"),
            ("native_unit_ids", record["native_unit"], f"{pointer}/native_unit"),
            ("provenance_kind_ids", record["provenance"]["record_kind"], f"{pointer}/provenance/record_kind"),
        ]
        if record["domain"] == EMPIRICAL_GENOMIC_D6 and record["phase"] in ("post_cessation", "late_surveillance"):
            result.extend([
                ("post_discontinuation_timepoint_ids", _canonical_genomic_number(record["scheduled_time"]), f"{pointer}/scheduled_time"),
                ("post_discontinuation_timepoint_ids", _canonical_genomic_number(record["actual_time"]), f"{pointer}/actual_time"),
            ])
            if record["phase"] == "late_surveillance":
                result.extend([
                    ("late_surveillance_timepoint_ids", _canonical_genomic_number(record["scheduled_time"]), f"{pointer}/scheduled_time"),
                    ("late_surveillance_timepoint_ids", _canonical_genomic_number(record["actual_time"]), f"{pointer}/actual_time"),
                ])
        for field, kind in (
            ("measurement_kind", "measurement_kind_ids"),
            ("disease_temporality", "disease_temporality_ids"),
            ("baseline_prevalence_status", "baseline_prevalence_status_ids"),
            ("baseline_origin_status", "baseline_origin_status_ids"),
            ("structural_event_class", "structural_event_class_ids"),
            ("structural_measurement_basis", "structural_measurement_basis_ids"),
            ("lesion_origin", "lesion_origin_ids"),
            ("measurement_basis", "measurement_basis_ids"),
            ("nomination_level", "nomination_level_ids"),
            ("confirmation_status", "confirmation_status_ids"),
            ("clone_identity_basis", "clone_identity_basis_ids"),
            ("clone_edited_state", "clone_edited_state_ids"),
            ("clone_role", "clone_role_ids"),
            ("selection_scope", "selection_scope_ids"),
            ("persistence_state", "persistence_state_ids"),
            ("persistence_evidence_basis", "persistence_evidence_basis_ids"),
            ("clone_persistence_state", "clone_persistence_state_ids"),
            ("lesion_persistence_state", "lesion_persistence_state_ids"),
            ("editor_activity_state", "activity_state_ids"),
            ("vector_activity_state", "activity_state_ids"),
            ("cessation_status_observed", "cessation_status_ids"),
            ("lesion_behaviour", "lesion_behaviour_ids"),
            ("lesion_relation", "lesion_relation_ids"),
            ("pathology_confirmation_status", "pathology_confirmation_status_ids"),
            ("organism_incidence_status", "organism_incidence_status_ids"),
            ("ascertainment_source", "ascertainment_source_ids"),
            ("late_event_type", "late_event_type_ids"),
            ("index_linkage_status", "index_linkage_status_ids"),
            ("late_unit_risk_status", "late_unit_risk_status_ids"),
        ):
            value = record[field]
            if value not in (None, "not_applicable"):
                result.append((kind, value, f"{pointer}/{field}"))
        if record["lesion_class"] not in (None, "not_applicable"):
            result.extend([
                ("lesion_class_ids", record["lesion_class"], f"{pointer}/lesion_class"),
                ("mutation_class_ids", record["lesion_class"], f"{pointer}/lesion_class"),
            ])
        if record["terminal_disposition_observed"] not in (None, "not_applicable"):
            result.append((
                "terminal_disposition_ids", record["terminal_disposition_observed"],
                f"{pointer}/terminal_disposition_observed",
            ))
        if record["event_id"] is not None:
            result.append(("event_ids", record["event_id"], f"{pointer}/event_id"))
        for locus_index, locus in enumerate(record["confirmed_loci"]):
            result.extend([
                ("locus_ids", locus, f"{pointer}/confirmed_loci/{locus_index}"),
                ("off_target_locus_ids", locus, f"{pointer}/confirmed_loci/{locus_index}"),
            ])
        if (
            "off_target" in record["role"]
            or "off_target" in record["lesion_class"]
            or record["confirmation_status"] == "direct_relevant_cell_confirmed"
        ):
            result.append(("off_target_observation_ids", record_id, f"{pointer}/observation_id"))
        if record["tissue_region_id"] is not None:
            result.append(("region_ids", record["tissue_region_id"], f"{pointer}/tissue_region_id"))
        if record["clone_id"] is not None:
            result.append(("clone_ids", record["clone_id"], f"{pointer}/clone_id"))
            lineage_id = synthetic_lineage_id(record)
            if lineage_id is not None:
                result.append(("lineage_ids", lineage_id, f"{pointer}/clone_id"))
        if record["organ_tissue_id"] is not None:
            result.append(("organ_tissue_ids", record["organ_tissue_id"], f"{pointer}/organ_tissue_id"))
        if record["genome_build"] is not None:
            result.append(("genome_build_ids", record["genome_build"], f"{pointer}/genome_build"))
        if record["reference_accession"] is not None:
            result.append(("reference_accession_ids", record["reference_accession"], f"{pointer}/reference_accession"))
        return result

    def mirror_occurrence_identifiers(arm_id: str, unit_id: str) -> list[tuple[str, Any, str | None]]:
        cache_key = (arm_id, unit_id)
        cached = mirror_identifier_cache.get(cache_key)
        if cached is not None:
            return cached
        unit_index = unit_indexes[unit_id]
        unit = units[unit_id]
        risk_id = late_risk_set_id(arm_id)
        terminal_context = {
            "arm_id": arm_id,
            "unit_id": unit_id,
            "terminal_disposition": unit["terminal_disposition"],
            "terminal_time": _canonical_genomic_number(unit["terminal_time"]) if unit["terminal_time"] is not None else None,
        }
        post_context = {
            "arm_id": arm_id,
            "unit_id": unit_id,
            "cessation_event_id": cessation["cessation_event_id"] if cessation is not None else None,
            "late_risk_set_id": risk_id,
        }
        terminal_mirror_id = _genomic_context_id("terminal_mirror", terminal_context, pin["sha256"])
        post_mirror_id = _genomic_context_id("post_discontinuation_mirror", post_context, pin["sha256"])
        cached = [
            *source_identifiers,
            *arm_identifiers(arm_id),
            *unit_base_identifiers(unit_id),
            *unit_terminal_identifiers(unit_id),
            *cessation_identifiers(EMPIRICAL_GENOMIC_D6, arm_id, unit_id),
            ("terminal_disposition_mirror_ids", terminal_mirror_id, f"/units/{unit_index}/terminal_disposition"),
            ("post_discontinuation_mirror_ids", post_mirror_id, f"/units/{unit_index}/terminal_disposition"),
        ]
        mirror_identifier_cache[cache_key] = cached
        return cached

    def compact_arm(arm: Mapping[str, Any]) -> dict[str, Any]:
        return {
            "arm_id": arm["arm_id"], "stratum_id": arm["stratum_id"], "cohort_id": arm["cohort_id"],
            "exposure_group": arm["exposure_group"], "control_kind": arm["control_kind"],
            "component_keys": clone(arm["component_keys"]), "allocation_basis": arm["allocation_basis"],
            "randomization_declared": arm["randomization_declared"],
            "allocation_blinding_declared": arm["allocation_blinding_declared"],
            "analyzed_unit_ids": clone(arm["analyzed_unit_ids"]), "provenance": clone(arm["provenance"]),
            "description": arm["description"],
        }

    def compact_qc_assessment(item: Mapping[str, Any]) -> dict[str, Any]:
        return {
            "qc_id": item["qc_id"], "requirement_id": item["requirement_id"],
            "assay_id": item["assay_id"], "arm_id": item["arm_id"],
            "stratum_id": item["stratum_id"], "cohort_id": item["cohort_id"],
            "component": item["component"], "declared_status": item["declared_status"],
            "qc_complete": item["qc_complete"], "direct_empirical": item["direct_empirical"],
            "direct_measurement": item["direct_measurement"],
            "record_kind": item["provenance"]["record_kind"],
            "blocking_codes": clone(item["blocking_codes"]),
            "blocking_reasons": clone(item["blocking_reasons"]),
        }

    native_mirror_active = cessation is not None and bool(mirror_unit_ids)
    mirror_occurrence_count = len(mirror_unit_ids) if native_mirror_active else 0

    def arm_analyzed_units(
        arm_id: str, cache: MutableMapping[str, Any] = identifier_cache,
    ) -> tuple[str, ...]:
        target = cache["arm_analyzed_units"]
        cached = target.get(arm_id)
        if cached is not None:
            return cached
        ordered: list[str] = []
        seen: set[str] = set()
        for unit_id in arms[arm_id]["analyzed_unit_ids"]:
            if unit_id not in seen:
                seen.add(unit_id)
                ordered.append(unit_id)
        cached = tuple(ordered)
        target[arm_id] = cached
        return cached

    def unallocated_unit_inventory(
        cache: MutableMapping[str, Any] = identifier_cache,
    ) -> tuple[tuple[str, tuple[Any, ...], tuple[Any, ...]], ...]:
        cached = cache["unallocated_inventory"]
        if cached is None:
            cached = tuple(
                (unit_id, unit_base_identifiers(unit_id, cache), unit_terminal_identifiers(unit_id, cache))
                for unit_id in unallocated_unit_ids
            )
            cache["unallocated_inventory"] = cached
        return cached

    def populate_identifier_cache(cache: MutableMapping[str, Any]) -> MutableMapping[str, Any]:
        for component_id in sorted(assignment_components):
            component_identifiers(component_id, cache)
        for unit_id in sorted(units):
            unit_base_identifiers(unit_id, cache)
            unit_terminal_identifiers(unit_id, cache)
        for arm_id in sorted(arms):
            arm_analyzed_units(arm_id, cache)
        unallocated_unit_inventory(cache)
        return cache

    if _cached_plan is None:
        populate_identifier_cache(identifier_cache)
    elif not _preflight_only and not _accounting_only:
        expected_identifier_cache = populate_identifier_cache(_empty_genomic_identifier_cache())
        expected_identifier_cache_digest = _genomic_identifier_cache_digest(
            expected_identifier_cache, pin["sha256"],
        )
        actual_identifier_cache_digest = _genomic_identifier_cache_digest(
            identifier_cache, pin["sha256"],
        )
        if expected_identifier_cache_digest != actual_identifier_cache_digest:
            raise ValueError(
                f"source {source_id} genomic-instability cached plan identifier_cache digest mismatch"
            )

    def inventory_domain_identifiers(domain: str, add) -> None:
        for kind, identifier, pointer in source_identifiers:
            add(kind, identifier, pointer)
        domain_requirements = [item for item in report["requirements"] if item["domain"] == domain]
        include_terminal = domain in (EMPIRICAL_GENOMIC_D5, EMPIRICAL_GENOMIC_D6)
        inventoried_arms: set[str] = set()
        inventoried_units: set[str] = set()
        for requirement in domain_requirements:
            for kind, identifier, pointer in requirement_identifiers(requirement, include_schedule=True):
                add(kind, identifier, pointer)
            arm_id = requirement["arm_id"]
            first_arm = arm_id not in inventoried_arms
            if first_arm:
                inventoried_arms.add(arm_id)
                for kind, identifier, pointer in arm_identifiers(arm_id):
                    add(kind, identifier, pointer)
            for kind, identifier, pointer in assay_identifiers(assays[requirement["assay_id"]]):
                add(kind, identifier, pointer)
            for kind, identifier, pointer in qc_identifiers(requirement["requirement_id"]):
                add(kind, identifier, pointer)
            if first_arm:
                for unit_id in arm_analyzed_units(arm_id):
                    if unit_id in inventoried_units:
                        continue
                    inventoried_units.add(unit_id)
                    add_unit_identifiers(unit_id, include_terminal, add)
        for unit_id, base_entries, terminal_entries in unallocated_unit_inventory():
            if unit_id in inventoried_units:
                continue
            inventoried_units.add(unit_id)
            for kind, identifier, pointer in base_entries:
                add(kind, identifier, pointer)
            if include_terminal:
                for kind, identifier, pointer in terminal_entries:
                    add(kind, identifier, pointer)
        if domain == EMPIRICAL_GENOMIC_D6:
            if cessation is not None:
                for kind, identifier, pointer in cessation_identifiers(EMPIRICAL_GENOMIC_D6):
                    add(kind, identifier, pointer)
            if native_mirror_active:
                for unit_id in mirror_unit_ids:
                    arm_id = unit_arm[unit_id]
                    if arm_id not in inventoried_arms:
                        inventoried_arms.add(arm_id)
                        for kind, identifier, pointer in arm_identifiers(arm_id):
                            add(kind, identifier, pointer)
                    if unit_id in inventoried_units:
                        continue
                    inventoried_units.add(unit_id)
                    add_unit_identifiers(unit_id, True, add)
        if domain == EMPIRICAL_GENOMIC_D5:
            pathology_scope = report["research_scope"]["pathology_scope"]
            for organ_index, organ_id in enumerate(pathology_scope["organ_tissue_ids"]):
                add(
                    "organ_tissue_ids", organ_id,
                    f"/research_scope/pathology_scope/organ_tissue_ids/{organ_index}",
                )
        if domain == EMPIRICAL_GENOMIC_D3:
            variant_scope = report["research_scope"]["variant_nomination_scope"]
            for locus_index, locus in enumerate(variant_scope["nominated_loci"]):
                add(
                    "locus_ids", locus,
                    f"/research_scope/variant_nomination_scope/nominated_loci/{locus_index}",
                )

    def coverage_fields(native_status: str, eligible: bool, codes: Sequence[str]) -> dict[str, Any]:
        if eligible and native_status in _NATIVE_MEASURED_IDENTIFIER_STATUSES:
            coverage_status = "measured_complete"
        elif native_status in ("synthetic_declared", "model_only_declared"):
            coverage_status = "synthetic"
        elif native_status in ("inferred_only", "derived_only_declared", "proxy_only_declared", "qc_only_declared"):
            coverage_status = "inferred"
        elif native_status in ("not_assessed", "missing"):
            coverage_status = "not_assessed"
        else:
            coverage_status = "insufficient"
        if _preflight_only:
            return {
                "native_empirical_status": native_status,
                "coverage_eligible": bool(eligible),
                "coverage_status": coverage_status,
                "coverage_ineligibility_codes": sorted(set(codes)),
            }
        return _coverage_eligibility_fields(native_status, eligible, codes, coverage_status)

    early_status_records = 0
    early_occurrence_total = 0
    native_serialized_floor = 0
    early_native_usage: dict[str, tuple[int, int]] = {}
    if _cached_plan is None or _cached_plan.get("accounting_only"):
        native_serialized_floor = _strict_json_serialized_size(
            report, 1, _canonical_genomic_number,
        ) + MAX_GENOMIC_SERIALIZED_MARGIN_BYTES
        if native_serialized_floor > _schema_limit_value(_GENOMIC_SCHEMA_CONFIG, 'serialized_lower_bound_bytes'):
            raise ValueError(
                f"genomic-instability adapter serialized lower bound exceeds {_schema_limit_value(_GENOMIC_SCHEMA_CONFIG, 'serialized_lower_bound_bytes')} before occurrence/status materialization"
            )
        early_occurrence_total = len(report["observations"]) + mirror_occurrence_count
        early_native_usage = {
            "raw_registry_items": (raw_accounting["raw_registry_items"], _schema_limit_value(_GENOMIC_SCHEMA_CONFIG, 'raw_registry_items')),
            "raw_structure_work": (raw_accounting["raw_structure_work"], _schema_limit_value(_GENOMIC_SCHEMA_CONFIG, 'raw_structure_work')),
            "candidate_scopes": (report["resource_usage"]["budget"]["candidate_scopes"], _schema_limit_value(_GENOMIC_SCHEMA_CONFIG, 'candidate_scopes')),
            "occurrences": (early_occurrence_total, _schema_limit_value(_GENOMIC_SCHEMA_CONFIG, 'occurrences')),
            "comparisons": (report["resource_usage"]["budget"]["required_combinations"], _schema_limit_value(_GENOMIC_SCHEMA_CONFIG, 'comparisons')),
            "clone_work": (report["resource_usage"]["budget"]["clone_work"], _schema_limit_value(_GENOMIC_SCHEMA_CONFIG, 'clone_work')),
            "lesion_work": (report["resource_usage"]["budget"]["lesion_work"], _schema_limit_value(_GENOMIC_SCHEMA_CONFIG, 'lesion_work')),
            "units_assignments": (
                len(report["units"]) + len(report["assignment_components"]), _schema_limit_value(_GENOMIC_SCHEMA_CONFIG, 'units_assignments'),
            ),
            "arms_strata": (len(report["arms"]) + len(report["strata"]), _schema_limit_value(_GENOMIC_SCHEMA_CONFIG, 'arms_strata')),
            "requirements_schedules": (
                len(report["requirements"]) + sum(len(item["schedule"]) for item in report["requirements"]),
                _schema_limit_value(_GENOMIC_SCHEMA_CONFIG, 'requirements_schedules'),
            ),
            "assay_qc": (len(report["assays"]) + len(report["qc_records"]), _schema_limit_value(_GENOMIC_SCHEMA_CONFIG, 'assay_qc')),
            "observations": (len(report["observations"]), _schema_limit_value(_GENOMIC_SCHEMA_CONFIG, 'observations')),
            "mirrors": (mirror_occurrence_count, _schema_limit_value(_GENOMIC_SCHEMA_CONFIG, 'mirrors')),
        }
        for usage_key, (used, limit) in early_native_usage.items():
            if used > limit:
                raise ValueError(
                    f"genomic-instability adapter {usage_key} exceeds {limit} before occurrence/status materialization"
                )
        if _cached_plan is None:
            for domain in GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_DOMAINS.values():
                all_identifiers = {kind: set() for kind in GENOMIC_SELECTOR_KINDS}
                covered_identifiers = {kind: set() for kind in GENOMIC_SELECTOR_KINDS}

                def inventory_early(kind: str, identifier: Any, pointer: str | None) -> None:
                    if identifier is not None and pointer is not None:
                        all_identifiers[kind].add(identifier)

                def account_early(values: Sequence[tuple[str, Any, str | None]]) -> int:
                    unique = {
                        (kind, identifier, pointer)
                        for kind, identifier, pointer in values
                        if identifier is not None and pointer is not None
                    }
                    for kind, identifier, _pointer in unique:
                        all_identifiers[kind].add(identifier)
                        covered_identifiers[kind].add(identifier)
                    return len(unique)

                inventory_domain_identifiers(domain, inventory_early)
                for record in report["observations"]:
                    if record["domain"] == domain:
                        early_status_records += account_early(
                            observation_identifiers(record)
                        )
                if domain == EMPIRICAL_GENOMIC_D6 and native_mirror_active:
                    for unit_id in mirror_unit_ids:
                        early_status_records += account_early(
                            mirror_occurrence_identifiers(unit_arm[unit_id], unit_id)
                        )
                early_status_records += sum(
                    len(all_identifiers[kind] - covered_identifiers[kind])
                    for kind in GENOMIC_SELECTOR_KINDS
                    if kind not in GENOMIC_SOURCE_LEVEL_SELECTOR_KINDS
                )
            early_status_work = early_status_records + early_occurrence_total
            if early_status_records > _schema_limit_value(_GENOMIC_SCHEMA_CONFIG, 'preflight_status_records'):
                raise ValueError(
                    f"genomic-instability adapter preflight_status_records exceeds {_schema_limit_value(_GENOMIC_SCHEMA_CONFIG, 'preflight_status_records')} before occurrence/status materialization"
                )
            if early_status_work > _schema_limit_value(_GENOMIC_SCHEMA_CONFIG, 'preflight_status_work'):
                raise ValueError(
                    f"genomic-instability adapter preflight_status_work exceeds {_schema_limit_value(_GENOMIC_SCHEMA_CONFIG, 'preflight_status_work')} before occurrence/status materialization"
                )
        else:
            early_status_records = _cached_plan["resource_usage"]["preflight_status_records"]["used"]
            early_status_work = _cached_plan["resource_usage"]["preflight_status_work"]["used"]
        if _accounting_only:
            early_usage = {
                "source_bytes": {"used": int(pin["bytes"]), "limit": _schema_limit_value(_GENOMIC_SCHEMA_CONFIG, 'source_bytes'), "charged_before_occurrence_materialization": True},
                "json_nodes": {"used": raw_accounting["json_nodes"], "limit": _schema_limit_value(_GENOMIC_SCHEMA_CONFIG, 'json_nodes'), "charged_before_occurrence_materialization": True},
                "json_nesting": {"used": raw_accounting["json_nesting"], "limit": _schema_limit_value(_GENOMIC_SCHEMA_CONFIG, 'json_nesting'), "charged_before_occurrence_materialization": True},
                "json_string_bytes": {"used": raw_accounting["json_string_bytes"], "limit": _schema_limit_value(_GENOMIC_SCHEMA_CONFIG, 'json_string_bytes'), "charged_before_occurrence_materialization": True},
                **{
                    key: {"used": used, "limit": limit, "charged_before_occurrence_materialization": True}
                    for key, (used, limit) in early_native_usage.items()
                },
                "preflight_status_records": {"used": early_status_records, "limit": _schema_limit_value(_GENOMIC_SCHEMA_CONFIG, 'preflight_status_records'), "charged_before_status_materialization": True},
                "preflight_status_work": {"used": early_status_work, "limit": _schema_limit_value(_GENOMIC_SCHEMA_CONFIG, 'preflight_status_work'), "charged_before_occurrence_materialization": True},
                "serialized_lower_bound_bytes": {"used": native_serialized_floor, "limit": _schema_limit_value(_GENOMIC_SCHEMA_CONFIG, 'serialized_lower_bound_bytes'), "charged_before_occurrence_materialization": True, "conservative_lower_bound": True, "strict_non_underestimating": True},
            }
            return {
                "_genomic_plan": True, "accounting_only": True, "native_report": report,
                "source_id": source_id, "pin": pin, "scope_id": scope_id,
                "resource_usage": early_usage, "raw_accounting": raw_accounting,
                "identifier_cache": identifier_cache,
            }
    domain_preflight_plans: dict[str, Any] = (
        {} if _cached_plan is None or _cached_plan.get("accounting_only") else _cached_plan["domains"]
    )
    adapter_resource_usage = (
        None if _cached_plan is None or _cached_plan.get("accounting_only") else _cached_plan["resource_usage"]
    )
    planned_status_records = 0
    planned_occurrence_total = 0
    inventory_by_domain: dict[str, dict[str, set[str]]] = {}
    preview_domains: list[dict[str, Any]] = []
    domains: list[dict[str, Any]] = []

    for domain in GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_DOMAINS.values():
        entry = report["evidence_ledger"][domain]
        gate = report["evidence_gates"][domain]
        summary = report["domain_summaries"][domain]
        domain_requirements = [item for item in report["requirements"] if item["domain"] == domain]
        domain_observations = [item for item in report["observations"] if item["domain"] == domain]
        domain_qc = [
            item for item in report["qc_records"]
            if requirements[item["requirement_id"]]["domain"] == domain
        ]
        domain_assays = [assays[assay_id] for assay_id in sorted({
            item["assay_id"] for item in domain_requirements
        })]
        domain_qc_assessments = [
            item for item in report["qc_assessments"]
            if requirements[item["requirement_id"]]["domain"] == domain
        ]
        domain_observation_assessments = [
            item for item in report["observation_assessments"] if item["domain"] == domain
        ]
        identifiers: dict[str, set[str]] = {kind: set() for kind in GENOMIC_SELECTOR_KINDS}
        backfill_pointers: dict[str, dict[str, str]] = {kind: {} for kind in GENOMIC_SELECTOR_KINDS}

        def inventory_add(kind: str, identifier: Any, pointer: str | None) -> None:
            if identifier is None or pointer is None:
                return
            identifiers[kind].add(identifier)
            backfill_pointers[kind].setdefault(identifier, pointer)

        inventory_domain_identifiers(domain, inventory_add)
        inventory_by_domain[domain] = identifiers
        requirement_rows = {row["requirement_id"]: row for row in summary["requirement_rows"]}
        domain_occurrence_plans: list[dict[str, Any]] = []
        covered: set[tuple[str, str]] = set()
        id_statuses: list[dict[str, Any]] = []
        selector_occurrence_count = 0

        def emit_occurrence(
            occurrence_id: str,
            origin: str,
            native_status: str,
            record_kind: str,
            eligible: bool,
            codes: Sequence[str],
            context,
            occurrence_identifiers_value: Sequence[tuple[str, Any, str | None]],
        ) -> None:
            nonlocal selector_occurrence_count
            unique_identifiers = sorted({
                (kind, identifier, pointer)
                for kind, identifier, pointer in occurrence_identifiers_value
                if identifier is not None and pointer is not None
            })
            for kind, identifier, pointer in unique_identifiers:
                inventory_add(kind, identifier, pointer)
                covered.add((kind[:-1], identifier))
            if _preflight_only:
                domain_occurrence_plans.append({
                    "occurrence_id": occurrence_id,
                    "identifier_count": len(unique_identifiers),
                    "identifier_digest": _genomic_occurrence_identifier_digest(unique_identifiers),
                })
            else:
                domain_plan = domain_preflight_plans.get(domain)
                cached_occurrences = (
                    domain_plan.get("occurrences") if isinstance(domain_plan, Mapping) else None
                )
                if (
                    isinstance(cached_occurrences, (str, bytes, bytearray))
                    or not isinstance(cached_occurrences, Sequence)
                    or selector_occurrence_count >= len(cached_occurrences)
                ):
                    raise ValueError(
                        f"source {source_id} genomic-instability cached occurrence plan for {occurrence_id} is missing"
                    )
                expected_plan = cached_occurrences[selector_occurrence_count]
                if not isinstance(expected_plan, Mapping):
                    raise ValueError(
                        f"source {source_id} genomic-instability cached occurrence plan for {occurrence_id} must be an object"
                    )
                missing_occurrence_keys = [
                    key for key in ("occurrence_id", "identifier_count", "identifier_digest")
                    if key not in expected_plan
                ]
                if missing_occurrence_keys:
                    raise ValueError(
                        f"source {source_id} genomic-instability cached occurrence plan for {occurrence_id} "
                        f"is missing required field(s): {', '.join(missing_occurrence_keys)}"
                    )
                if (
                    expected_plan["occurrence_id"] != occurrence_id
                    or expected_plan["identifier_count"] != len(unique_identifiers)
                    or expected_plan["identifier_digest"]
                    != _genomic_occurrence_identifier_digest(unique_identifiers)
                ):
                    raise RuntimeError(f"genomic-instability occurrence plan drift for {occurrence_id}")
            selector_occurrence_count += 1
            context_value = context()
            identifier_ids: dict[str, list[str]] = {}
            pointer_overrides: dict[str, dict[str, str]] = {}
            for kind, identifier, pointer in unique_identifiers:
                identifier_ids.setdefault(kind, [])
                if identifier not in identifier_ids[kind]:
                    identifier_ids[kind].append(identifier)
                canonical_pointer = backfill_pointers[kind].get(identifier)
                if canonical_pointer is not None and pointer != canonical_pointer:
                    pointer_overrides.setdefault(kind, {}).setdefault(identifier, pointer)
            occurrence_record = {
                "id_kind": "occurrence",
                "id": occurrence_id,
                "json_pointer": context_value["native_occurrence_pointer"],
                "native_occurrence_id": occurrence_id,
                "occurrence_origin": origin,
                "status": native_status,
                "record_kind": record_kind,
                "native_empirical_status": native_status,
                "native_blocking_codes": clone(context_value.get("native_blocking_codes", [])),
                "native_blocking_reasons": clone(context_value.get("native_blocking_reasons", [])),
                "native_status_reason": context_value.get("native_status_reason"),
                "native_scheduled_coverage_eligible": bool(context_value["scope"].get("scheduled_coverage_eligible", False)),
                "native_identifier_ids": {kind: sorted(identifier_ids[kind]) for kind in sorted(identifier_ids)},
                "native_occurrence_context": context_value,
                **coverage_fields(native_status, eligible, codes),
            }
            if pointer_overrides:
                occurrence_record["native_identifier_pointer_overrides"] = {
                    kind: dict(sorted(pointer_overrides[kind].items())) for kind in sorted(pointer_overrides)
                }
            occurrence_record["native_identifier_status_count"] = len(unique_identifiers)
            id_statuses.append(occurrence_record)

        def emit_observation(record: Mapping[str, Any], assessment_index: int) -> None:
            record_id = record["observation_id"]
            assessment = observation_assessments[record_id][1]
            requirement = requirements[record["requirement_id"]]
            requirement_row = requirement_rows.get(record["requirement_id"])
            time_row = None
            if requirement_row is not None:
                for row in requirement_row.get("time_rows", ()):
                    if record_id in row.get("record_ids", ()):
                        time_row = row
                        break
            included = bool(
                requirement_row is not None and requirement_row.get("complete") is True
                and time_row is not None and time_row.get("complete") is True
            )
            assessment_eligible = assessment.get("empirical_status") == "measured_eligible"
            eligible = assessment_eligible and included
            record_kind = record["provenance"]["record_kind"]
            detection = record["detection_status"]
            if record["status"] != "measured":
                native_status = record["status"]
            elif record_kind == "synthetic":
                native_status = "synthetic_declared"
            elif record_kind == "derived":
                native_status = "derived_only_declared"
            elif record_kind == "model":
                native_status = "model_only_declared"
            elif record_kind == "qc_only":
                native_status = "qc_only_declared"
            elif record_kind == "proxy":
                native_status = "proxy_only_declared"
            elif record_kind == "inferred":
                native_status = "inferred_only"
            elif not eligible:
                native_status = "insufficient"
            elif detection in ("below_lod", "below_loq"):
                native_status = "measured_bound_declared"
            elif detection == "observed_zero":
                native_status = "measured_observed_zero_declared"
            elif detection == "negative":
                native_status = "measured_negative_declared"
            elif detection == "positive":
                native_status = "measured_positive_declared"
            elif detection in ("assessed", "not_applicable"):
                native_status = "measured_assessed_declared"
            else:
                native_status = "measured_declared"
            if record["status"] == "not_assessed":
                codes = ["genomic_occurrence_not_assessed"]
            elif not included:
                codes = ["genomic_occurrence_not_selected"]
                if not assessment_eligible:
                    codes.append("genomic_occurrence_not_measured")
            elif not assessment_eligible:
                codes = ["genomic_occurrence_not_measured"]
            else:
                codes = []

            def context() -> dict[str, Any]:
                unit = units[record["unit_id"]]
                arm = arms[record["arm_id"]]
                qc_rows = [
                    compact_qc_assessment(item)
                    for item in qc_assessments_by_requirement.get(record["requirement_id"], ())
                ]
                risk_entry = risk_sets_by_arm.get(record["arm_id"]) if record["domain"] == EMPIRICAL_GENOMIC_D6 else None
                site_ids = [
                    component_id for component_id in unit["assignment_component_ids"]
                    if assignment_components[component_id]["component_kind"] == "site"
                ]
                risk_status = late_unit_risk_status(record["arm_id"], record["unit_id"]) if record["domain"] == EMPIRICAL_GENOMIC_D6 else None
                return {
                    "native_occurrence_pointer": f"/observation_assessments/{assessment_index}",
                    "native_observation": clone(record),
                    "native_observation_assessment": clone(assessment),
                    "native_unit": clone(unit),
                    "native_arm": compact_arm(arm),
                    "native_stratum": clone(strata[record["stratum_id"]]),
                    "native_assignment_components": [
                        clone(assignment_components[component_id])
                        for component_id in unit["assignment_component_ids"]
                    ],
                    "native_requirement": clone(requirement),
                    "native_requirement_row": clone(requirement_row),
                    "native_requirement_time_row": clone(time_row),
                    "native_assay": clone(assays[record["assay_id"]]),
                    "native_qc_assessments": clone(qc_rows),
                    "native_allocation_conservation": clone(allocation_by_arm.get(record["arm_id"])),
                    "native_independence_accounting": clone(independence_by_arm.get(record["arm_id"])),
                    "native_cessation_design": clone(cessation) if record["domain"] == EMPIRICAL_GENOMIC_D6 else None,
                    "native_cessation_summary": clone(cessation_summary) if record["domain"] == EMPIRICAL_GENOMIC_D6 else None,
                    "native_late_risk_set": clone(risk_entry[1]) if risk_entry is not None else None,
                    "native_domain_gate": clone(gate),
                    "native_dataset_provenance": clone(report["dataset_provenance"]),
                    "native_research_scope": clone(report["research_scope"]),
                    "native_index_exposure": clone(index_exposure),
                    "scope": {
                        "scope_key": report["scope_key"],
                        "domain": record["domain"],
                        "dataset_id": report["dataset_id"],
                        "model_class": report["model_class"],
                        "design_class": report["design_class"],
                        "species_id": report["species_id"],
                        "taxonomic_class": report["taxonomic_class"],
                        "model_id": report["model_id"],
                        "branch_id": report["branch_id"],
                        "tissue_or_organ_id": report["tissue_or_organ_id"],
                        "population_id": report["population_id"],
                        "unit_kind": report["unit_kind"],
                        "time_origin_id": record["time_origin_id"],
                        "exposure_id": index_exposure["exposure_id"],
                        "exposure_version": index_exposure["exposure_version"],
                        "product_mode": index_exposure["product_mode"],
                        "editing_modality": index_exposure["editing_modality"],
                        "multiplex": index_exposure["multiplex"],
                        "arm_id": record["arm_id"],
                        "arm_role": arm["exposure_group"],
                        "control_kind": arm["control_kind"],
                        "allocation_basis": arm["allocation_basis"],
                        "stratum_id": record["stratum_id"],
                        "cohort_id": record["cohort_id"],
                        "assignment_component_ids": clone(unit["assignment_component_ids"]),
                        "site_ids": sorted(site_ids),
                        "unit_id": record["unit_id"],
                        "requirement_id": record["requirement_id"],
                        "role": record["role"],
                        "assay_id": record["assay_id"],
                        "qc_ids": sorted(item["qc_id"] for item in qc_by_requirement.get(record["requirement_id"], ())),
                        "observation_id": record_id,
                        "status": record["status"],
                        "detection_status": detection,
                        "phase": record["phase"],
                        "scheduled_time": record["scheduled_time"],
                        "actual_time": record["actual_time"],
                        "native_unit": record["native_unit"],
                        "technical_artifact_kind": record["technical_artifact_kind"],
                        "technical_artifact_count": record["technical_artifact_count"],
                        "structural_event_class": record["structural_event_class"],
                        "structural_measurement_basis": record["structural_measurement_basis"],
                        "event_id": record["event_id"],
                        "lesion_class": record["lesion_class"],
                        "lesion_origin": record["lesion_origin"],
                        "measurement_basis": record["measurement_basis"],
                        "nomination_level": record["nomination_level"],
                        "confirmation_status": record["confirmation_status"],
                        "confirmed_loci": clone(record["confirmed_loci"]),
                        "clone_id": record["clone_id"],
                        "clone_identity_basis": record["clone_identity_basis"],
                        "clone_edited_state": record["clone_edited_state"],
                        "clone_role": record["clone_role"],
                        "selection_scope": record["selection_scope"],
                        "selection_evidence": clone(record["selection_evidence"]),
                        "tissue_region_id": record["tissue_region_id"],
                        "organ_tissue_id": record["organ_tissue_id"],
                        "lesion_behaviour": record["lesion_behaviour"],
                        "lesion_relation": record["lesion_relation"],
                        "pathology_confirmation_status": record["pathology_confirmation_status"],
                        "organism_incidence_status": record["organism_incidence_status"],
                        "disease_temporality": record["disease_temporality"],
                        "ascertainment_source": record["ascertainment_source"],
                        "terminal_disposition": unit["terminal_disposition"],
                        "terminal_disposition_observed": record["terminal_disposition_observed"],
                        "terminal_time": unit["terminal_time"],
                        "cessation_event_id": cessation["cessation_event_id"] if cessation is not None else None,
                        "persistence_state": record["persistence_state"],
                        "editor_activity_state": record["editor_activity_state"],
                        "vector_activity_state": record["vector_activity_state"],
                        "late_event_type": record["late_event_type"],
                        "index_linkage_status": record["index_linkage_status"],
                        "late_unit_risk_status": record["late_unit_risk_status"],
                        "late_unit_risk_bucket_status": risk_status,
                        "late_risk_set_id": late_risk_set_id(record["arm_id"]) if record["domain"] == EMPIRICAL_GENOMIC_D6 else None,
                        "scheduled_coverage_eligible": eligible,
                    },
                    "native_blocking_codes": clone(assessment.get("blocking_codes", [])),
                    "native_blocking_reasons": clone(assessment.get("blocking_reasons", [])),
                    "native_status_reason": record["status_reason"],
                }

            emit_occurrence(
                f"observation:{record_id}",
                "native_observation_assessment",
                native_status,
                record_kind,
                eligible,
                codes,
                context,
                observation_identifiers(record),
            )

        for record in domain_observations:
            assessment_index = observation_assessments[record["observation_id"]][0]
            emit_observation(record, assessment_index)

        if domain == EMPIRICAL_GENOMIC_D6 and native_mirror_active:
            for unit_id in mirror_unit_ids:
                arm_id = unit_arm[unit_id]
                unit = units[unit_id]
                risk_entry = risk_sets_by_arm.get(arm_id)
                risk_status = risk_status_by_arm.get(arm_id, {}).get(unit_id)
                mirror_occurrence_id = f"d6_mirror:{_genomic_context_id('mirror_occurrence', {'arm_id': arm_id, 'unit_id': unit_id}, pin['sha256'])}"
                mirror_identifiers = mirror_occurrence_identifiers(arm_id, unit_id)
                terminal_mirror_id = next(
                    identifier for kind, identifier, _pointer in mirror_identifiers
                    if kind == "terminal_disposition_mirror_ids"
                )
                post_mirror_id = next(
                    identifier for kind, identifier, _pointer in mirror_identifiers
                    if kind == "post_discontinuation_mirror_ids"
                )

                def mirror_context(
                    arm_id=arm_id, unit_id=unit_id, unit=unit, risk_entry=risk_entry,
                    risk_status=risk_status, terminal_mirror_id=terminal_mirror_id,
                    post_mirror_id=post_mirror_id,
                ) -> dict[str, Any]:
                    return {
                        "native_occurrence_pointer": f"/units/{unit_indexes[unit_id]}/terminal_disposition",
                        "native_unit": clone(unit),
                        "native_arm": compact_arm(arms[arm_id]),
                        "native_stratum": clone(strata[unit["stratum_id"]]),
                        "native_assignment_components": [
                            clone(assignment_components[component_id])
                            for component_id in unit["assignment_component_ids"]
                        ],
                        "native_allocation_conservation": clone(allocation_by_arm.get(arm_id)),
                        "native_independence_accounting": clone(independence_by_arm.get(arm_id)),
                        "native_cessation_design": clone(cessation),
                        "native_cessation_summary": clone(cessation_summary),
                        "native_late_risk_set": clone(risk_entry[1]) if risk_entry is not None else None,
                        "native_terminal_disposition_mirror": clone(
                            report["domain_summaries"][EMPIRICAL_GENOMIC_D5].get("terminal_disposition_mirror_by_arm", {}).get(arm_id)
                        ),
                        "native_domain_gate": clone(gate),
                        "scope": {
                            "scope_key": report["scope_key"],
                            "domain": EMPIRICAL_GENOMIC_D6,
                            "dataset_id": report["dataset_id"],
                            "arm_id": arm_id,
                            "unit_id": unit_id,
                            "stratum_id": unit["stratum_id"],
                            "cohort_id": unit["cohort_id"],
                            "terminal_disposition": unit["terminal_disposition"],
                            "terminal_time": unit["terminal_time"],
                            "late_unit_risk_bucket_status": risk_status,
                            "late_risk_set_id": late_risk_set_id(arm_id),
                            "terminal_disposition_mirror_id": terminal_mirror_id,
                            "post_discontinuation_mirror_id": post_mirror_id,
                            "cessation_event_id": cessation["cessation_event_id"] if cessation is not None else None,
                            "context_only": True,
                            "scheduled_coverage_eligible": False,
                        },
                        "native_blocking_codes": clone(gate.get("blocking_codes", [])),
                        "native_blocking_reasons": clone(gate.get("blocking_reasons", [])),
                        "native_status_reason": "D6 terminal and post-discontinuation mirror records are occurrence-local context only and never eligible measured coverage.",
                    }

                emit_occurrence(
                    mirror_occurrence_id,
                    "native_genomic_d6_mirror",
                    "measured_context_only_genomic_mirror",
                    unit["provenance"]["record_kind"],
                    False,
                    ["genomic_mirror_context_only_not_eligible"],
                    mirror_context,
                    mirror_identifiers,
                )

        backfill_entries: list[dict[str, Any]] = []
        for kind in GENOMIC_SELECTOR_KINDS:
            if kind in GENOMIC_SOURCE_LEVEL_SELECTOR_KINDS:
                continue
            singular = kind[:-1]
            for identifier in sorted(identifiers[kind]):
                if (singular, identifier) in covered:
                    continue
                if singular == "assay_id":
                    in_qc = any(item["assay_id"] == identifier for item in domain_qc)
                    codes = [
                        "genomic_assay_qc_only_not_measurement"
                        if in_qc else "genomic_assay_no_measurement_observation"
                    ]
                elif singular == "qc_id":
                    codes = ["genomic_qc_only_not_measurement"]
                elif singular == "unit_id":
                    codes = ["genomic_unit_id_not_observed"]
                else:
                    codes = [f"genomic_{singular}_not_observed"]
                pointer = backfill_pointers[kind].get(identifier)
                if pointer is None:
                    raise RuntimeError(f"missing genomic-instability backfill pointer for {kind}:{identifier}")
                backfill_entries.append({
                    "id_kind": singular,
                    "id": identifier,
                    "json_pointer": pointer,
                    "native_occurrence_id": None,
                    "occurrence_origin": "native_registry_backfill",
                    "status": "not_assessed",
                    "record_kind": entry["provenance"]["record_kind"],
                    "native_empirical_status": "not_assessed",
                    "native_blocking_codes": [],
                    "native_blocking_reasons": [],
                    "native_status_reason": f"Declared genomic-instability {singular} {identifier} has no eligible native occurrence in this domain; registry declaration is not measurement.",
                    "native_scheduled_coverage_eligible": False,
                    "native_identifier_ids": {kind: [identifier]},
                    "native_occurrence_context": None,
                    **coverage_fields("not_assessed", False, codes),
                })
        id_statuses.extend(backfill_entries)
        id_statuses.sort(key=lambda item: (item["id_kind"], item["id"], item.get("json_pointer") or ""))
        pointers_sorted = {kind: dict(sorted(backfill_pointers[kind].items())) for kind in GENOMIC_SELECTOR_KINDS}
        identifiers_sorted = {kind: sorted(identifiers[kind]) for kind in GENOMIC_SELECTOR_KINDS}
        total_identifier_statuses = sum(item.get("native_identifier_status_count", 1) for item in id_statuses)
        snapshot = {
            "summary": summary,
            "native_requirements": domain_requirements,
            "native_assays": domain_assays,
            "native_qc_records": domain_qc,
            "native_qc_assessments": domain_qc_assessments,
            "native_observations": domain_observations,
            "native_observation_assessments": domain_observation_assessments,
            "native_evidence_ledger": entry,
            "native_cessation_design": cessation if domain == EMPIRICAL_GENOMIC_D6 else None,
            "native_cessation_summary": cessation_summary if domain == EMPIRICAL_GENOMIC_D6 else None,
        }
        native_statuses = sorted({f"{item['status']}|record_kind={item['record_kind']}" for item in id_statuses})
        if not native_statuses:
            native_statuses = [f"{gate['evidence_status']}|record_kind=unavailable"]
        if _preflight_only:
            occurrence_status_count = sum(
                item["identifier_count"] for item in domain_occurrence_plans
            )
            domain_preflight_plans[domain] = {
                "occurrences": domain_occurrence_plans,
                "backfill_status_count": len(backfill_entries),
                "status_record_count": occurrence_status_count + len(backfill_entries),
                "total_identifier_statuses": total_identifier_statuses,
            }
            if total_identifier_statuses != occurrence_status_count + len(backfill_entries):
                raise RuntimeError(f"genomic-instability status plan drift for {domain}")
            planned_status_records += total_identifier_statuses
            planned_occurrence_total += len(domain_occurrence_plans)
            preview_domains.append({
                "domain": domain,
                "json_pointer": f"/evidence_gates/{_pointer_token(domain)}",
                "evidence_status": gate["evidence_status"],
                "native_statuses": native_statuses,
                "identifier_inventory": identifiers_sorted,
                "native_identifier_statuses": id_statuses,
                "native_gate": {
                    "name": domain,
                    "json_pointer": f"/evidence_gates/{_pointer_token(domain)}",
                    "gate_passed": gate["gate_passed_for_research_evidence"],
                },
                "native_evidence_snapshot": snapshot,
                "native_gate_snapshot": gate,
                "native_selector_occurrence_count": selector_occurrence_count,
                "native_selector_status_count": total_identifier_statuses,
                "native_identifier_record_count": len(id_statuses),
                "native_identifier_pointers": pointers_sorted,
            })
            continue
        expected_domain_plan = domain_preflight_plans[domain]
        if (
            selector_occurrence_count != len(expected_domain_plan["occurrences"])
            or total_identifier_statuses != expected_domain_plan["status_record_count"]
        ):
            raise RuntimeError(f"genomic-instability status plan drift for {domain}")
        domain_record = _empirical_domain(domain, gate, identifiers_sorted, id_statuses, snapshot)
        domain_record["native_selector_occurrence_count"] = selector_occurrence_count
        domain_record["native_selector_status_count"] = total_identifier_statuses
        domain_record["native_identifier_record_count"] = len(id_statuses)
        domain_record["native_identifier_pointers"] = pointers_sorted
        domains.append(domain_record)

    if _preflight_only:
        if planned_status_records != early_status_records or planned_occurrence_total != early_occurrence_total:
            raise RuntimeError("genomic-instability early status/work accounting drift")
        preflight_status_work = planned_status_records + planned_occurrence_total
        preflight_usage = {
            "source_bytes": {"used": int(pin["bytes"]), "charged_before_occurrence_materialization": True},
            "json_nodes": {"used": raw_accounting["json_nodes"], "charged_before_occurrence_materialization": True},
            "json_nesting": {"used": raw_accounting["json_nesting"], "charged_before_occurrence_materialization": True},
            "json_string_bytes": {"used": raw_accounting["json_string_bytes"], "charged_before_occurrence_materialization": True},
            "raw_registry_items": {"used": raw_accounting["raw_registry_items"], "charged_before_occurrence_materialization": True},
            "raw_structure_work": {"used": raw_accounting["raw_structure_work"], "charged_before_occurrence_materialization": True},
            "candidate_scopes": {"used": report["resource_usage"]["budget"]["candidate_scopes"], "charged_before_occurrence_materialization": True},
            "occurrences": {"used": planned_occurrence_total, "charged_before_occurrence_materialization": True},
            "comparisons": {"used": report["resource_usage"]["budget"]["required_combinations"], "charged_before_occurrence_materialization": True},
            "clone_work": {"used": report["resource_usage"]["budget"]["clone_work"], "charged_before_occurrence_materialization": True},
            "lesion_work": {"used": report["resource_usage"]["budget"]["lesion_work"], "charged_before_occurrence_materialization": True},
            "units_assignments": {"used": len(report["units"]) + len(report["assignment_components"]), "charged_before_occurrence_materialization": True},
            "arms_strata": {"used": len(report["arms"]) + len(report["strata"]), "charged_before_occurrence_materialization": True},
            "requirements_schedules": {"used": len(report["requirements"]) + sum(len(item["schedule"]) for item in report["requirements"]), "charged_before_occurrence_materialization": True},
            "assay_qc": {"used": len(report["assays"]) + len(report["qc_records"]), "charged_before_occurrence_materialization": True},
            "observations": {"used": len(report["observations"]), "charged_before_occurrence_materialization": True},
            "mirrors": {"used": mirror_occurrence_count, "charged_before_occurrence_materialization": True},
            "preflight_status_records": {"used": planned_status_records, "charged_before_status_materialization": True},
            "preflight_status_work": {"used": preflight_status_work, "charged_before_occurrence_materialization": True},
            "serialized_lower_bound_bytes": {"used": 0, "charged_before_occurrence_materialization": True, "conservative_lower_bound": True, "strict_non_underestimating": True},
        }
        for usage_key, limit_name in _GENOMIC_SCHEMA_CONFIG["adapter_limits"]:
            limit = _limit_value(limit_name)
            preflight_usage[usage_key]["limit"] = limit
            if usage_key != "serialized_lower_bound_bytes" and preflight_usage[usage_key]["used"] > limit:
                raise ValueError(
                    f"genomic-instability adapter {usage_key} exceeds {limit} before occurrence/status materialization"
                )
        native_inventory_preview = {
            kind: sorted(set().union(*(values[kind] for values in inventory_by_domain.values())))
            for kind in GENOMIC_SELECTOR_KINDS
        }
        def sizing_adapter_usage(usage: Mapping[str, Any]) -> dict[str, Any]:
            result = {key: dict(value) for key, value in usage.items()}
            for value in result.values():
                if "limit" in value:
                    value["limit"] = 10 ** 18
            return result

        strict_bound = 0
        for _iteration in range(8):
            candidate = _genomic_source_symbolic_size(
                source_id, report, pin, scope_id, preview_domains,
                sizing_adapter_usage(preflight_usage), native_inventory_preview, 2,
            ) + MAX_GENOMIC_SERIALIZED_MARGIN_BYTES
            preflight_usage["serialized_lower_bound_bytes"]["used"] = candidate
            if candidate == strict_bound:
                break
            strict_bound = candidate
        else:
            raise RuntimeError("genomic-instability serialized bound did not converge")
        if strict_bound > _schema_limit_value(_GENOMIC_SCHEMA_CONFIG, 'serialized_lower_bound_bytes'):
            raise ValueError(
                f"genomic-instability adapter serialized lower bound exceeds {_schema_limit_value(_GENOMIC_SCHEMA_CONFIG, 'serialized_lower_bound_bytes')} before occurrence/status materialization"
            )
        final_plan = {
            "_genomic_plan": True,
            "accounting_only": False,
            "native_report": report,
            "source_id": source_id,
            "pin": pin,
            "scope_id": scope_id,
            "domains": domain_preflight_plans,
            "resource_usage": preflight_usage,
            "raw_accounting": raw_accounting,
            "identifier_cache": identifier_cache,
        }
        if _cached_plan is not None and _cached_plan.get("accounting_only"):
            _cached_plan.clear()
            _cached_plan.update(final_plan)
            return _cached_plan
        return final_plan
    native_inventory = {
        kind: sorted(set().union(*(values[kind] for values in inventory_by_domain.values())))
        for kind in GENOMIC_SELECTOR_KINDS
    }
    return _genomic_source_result(
        source_id, report, pin, scope_id, domains, adapter_resource_usage, native_inventory, clone,
    )


def _delivery_json_stats(value: Any) -> tuple[int, int, int]:
    return _schema_json_stats(value, _DELIVERY_SCHEMA_CONFIG)


def _delivery_occurrence_identifier_digest(
    identifiers: Sequence[tuple[str, Any, str | None]],
) -> str:
    digest = hashlib.sha256()
    for kind, identifier, pointer in identifiers:
        for part in (kind, identifier, pointer):
            type_tag = type(part).__name__.encode("ascii")
            encoded = str(part).encode("utf-8")
            digest.update(len(type_tag).to_bytes(4, "big"))
            digest.update(type_tag)
            digest.update(len(encoded).to_bytes(8, "big"))
            digest.update(encoded)
    return digest.hexdigest()


_DELIVERY_IDENTIFIER_CACHE_REQUIRED_KEYS = (
    "component_identifiers",
    "unit_base_identifiers",
    "unit_terminal_identifiers",
    "unallocated_inventory",
    "arm_analyzed_units",
)
_DELIVERY_IDENTIFIER_CACHE_OBJECT_KEYS = tuple(
    key for key in _DELIVERY_IDENTIFIER_CACHE_REQUIRED_KEYS if key != "unallocated_inventory"
)


def _empty_delivery_identifier_cache() -> dict[str, Any]:
    cache: dict[str, Any] = {}
    for key in _DELIVERY_IDENTIFIER_CACHE_REQUIRED_KEYS:
        cache[key] = None if key == "unallocated_inventory" else {}
    return cache


def _validate_delivery_identifier_entries(value: Any, name: str) -> Sequence[Any]:
    entries = _sequence(value, name)
    for index, entry in enumerate(entries):
        if isinstance(entry, (str, bytes, bytearray)) or not isinstance(entry, Sequence):
            raise ValueError(f"{name}[{index}] must be a 3-entry array")
        if len(entry) != 3:
            raise ValueError(f"{name}[{index}] must contain exactly 3 entries")
        kind, identifier, pointer = entry
        if (
            not isinstance(kind, str)
            or not isinstance(identifier, str)
            or (pointer is not None and not isinstance(pointer, str))
        ):
            raise ValueError(f"{name}[{index}] has malformed identifier entries")
    return entries


def _validate_delivery_identifier_cache(
    identifier_cache: Any, source_id: str,
) -> MutableMapping[str, Any]:
    if not isinstance(identifier_cache, Mapping):
        raise ValueError(
            f"source {source_id} delivery-coverage cached plan identifier_cache must be an object"
        )
    if not isinstance(identifier_cache, MutableMapping):
        raise ValueError(
            f"source {source_id} delivery-coverage cached plan identifier_cache must be a mutable object"
        )
    if any(not isinstance(key, str) for key in identifier_cache):
        raise ValueError(
            f"source {source_id} delivery-coverage cached plan identifier_cache keys must be strings"
        )
    missing = [key for key in _DELIVERY_IDENTIFIER_CACHE_REQUIRED_KEYS if key not in identifier_cache]
    if missing:
        raise ValueError(
            f"source {source_id} delivery-coverage cached plan identifier_cache is missing required field(s): "
            f"{', '.join(missing)}"
        )
    unknown = [key for key in identifier_cache if key not in _DELIVERY_IDENTIFIER_CACHE_REQUIRED_KEYS]
    if unknown:
        raise ValueError(
            f"source {source_id} delivery-coverage cached plan identifier_cache has unknown field(s): "
            f"{_bounded_key_sample(unknown)}"
        )
    non_object = [
        key for key in _DELIVERY_IDENTIFIER_CACHE_OBJECT_KEYS
        if not isinstance(identifier_cache[key], Mapping)
    ]
    if non_object:
        raise ValueError(
            f"source {source_id} delivery-coverage cached plan identifier_cache field(s) must be objects: "
            f"{', '.join(non_object)}"
        )
    non_mutable = [
        key for key in _DELIVERY_IDENTIFIER_CACHE_OBJECT_KEYS
        if not isinstance(identifier_cache[key], MutableMapping)
    ]
    if non_mutable:
        raise ValueError(
            f"source {source_id} delivery-coverage cached plan identifier_cache field(s) must be mutable objects: "
            f"{', '.join(non_mutable)}"
        )
    for key in _DELIVERY_IDENTIFIER_CACHE_OBJECT_KEYS:
        entries_by_id = identifier_cache[key]
        for map_key, value in entries_by_id.items():
            if not isinstance(map_key, str):
                raise ValueError(
                    f"source {source_id} delivery-coverage cached plan identifier_cache {key} keys must be strings"
                )
            entry_name = (
                f"source {source_id} delivery-coverage cached plan identifier_cache "
                f"{key}[{_bounded_repr(map_key)}]"
            )
            if key == "arm_analyzed_units":
                items = _sequence(value, entry_name)
                for index, item in enumerate(items):
                    if not isinstance(item, str):
                        raise ValueError(f"{entry_name}[{index}] must be a string")
            else:
                _validate_delivery_identifier_entries(value, entry_name)
    inventory = identifier_cache["unallocated_inventory"]
    if inventory is not None:
        inventory_name = (
            f"source {source_id} delivery-coverage cached plan identifier_cache unallocated_inventory"
        )
        items = _sequence(inventory, inventory_name)
        for index, item in enumerate(items):
            if isinstance(item, (str, bytes, bytearray)) or not isinstance(item, Sequence):
                raise ValueError(f"{inventory_name}[{index}] must be a 3-entry array")
            if len(item) != 3:
                raise ValueError(f"{inventory_name}[{index}] must contain exactly 3 entries")
            unit_id, base_entries, followup_entries = item
            if not isinstance(unit_id, str):
                raise ValueError(f"{inventory_name}[{index}][0] must be a string")
            _validate_delivery_identifier_entries(base_entries, f"{inventory_name}[{index}][1]")
            _validate_delivery_identifier_entries(followup_entries, f"{inventory_name}[{index}][2]")
    return identifier_cache


def _delivery_identifier_cache_digest(identifier_cache: Mapping[str, Any], source_sha256: str) -> str:
    normalized: dict[str, Any] = {}
    for key in _DELIVERY_IDENTIFIER_CACHE_REQUIRED_KEYS:
        value = identifier_cache[key]
        if key == "unallocated_inventory" and value is None:
            value = ()
        normalized[key] = value
    writer = _Sha256StreamingWriter()
    try:
        _emit_delivery_canonical({
            "source_sha256": source_sha256,
            "identifier_cache": normalized,
        }, writer)
    except (TypeError, ValueError, KeyError, OverflowError, RecursionError) as error:
        raise ValueError(
            f"delivery-coverage cached plan identifier_cache cannot be canonicalized: {error}"
        ) from error
    return writer.hexdigest()


def _delivery_raw_structural_work(document: Mapping[str, Any]) -> tuple[int, int]:
    return _raw_structural_work(document, _DELIVERY_SCHEMA_CONFIG)


def _delivery_context_id(prefix: str, value: Any, source_sha256: str) -> str:
    return _schema_context_id(prefix, value, source_sha256, _canonical_delivery_json)


DELIVERY_PLAN_BINDING_FIELD = "_delivery_plan_binding"


def _delivery_raw_accounting(report: Mapping[str, Any], source_id: str) -> dict[str, int]:
    try:
        json_nodes, json_nesting, json_string_bytes = _delivery_json_stats(report)
        raw_registry_items, raw_structure_work = _delivery_raw_structural_work(report)
    except (TypeError, KeyError, AttributeError, IndexError, OverflowError, RecursionError) as error:
        raise ValueError(
            f"source {source_id} delivery-coverage raw accounting is malformed: {error}"
        ) from error
    return {
        "json_nodes": json_nodes,
        "json_nesting": json_nesting,
        "json_string_bytes": json_string_bytes,
        "raw_registry_items": raw_registry_items,
        "raw_structure_work": raw_structure_work,
    }


def _delivery_pin_copy(pin: Any, source_id: str, label: str) -> dict[str, Any]:
    if not isinstance(pin, Mapping):
        raise ValueError(f"source {source_id} {label} pin must be an object")
    try:
        copied = copy.deepcopy(dict(pin))
    except Exception as error:
        raise ValueError(f"source {source_id} {label} pin cannot be copied: {error}") from error
    bytes_value = copied.get("bytes")
    sha_value = copied.get("sha256")
    path_value = copied.get("path")
    if type(bytes_value) is not int or bytes_value < 0:
        raise ValueError(
            f"source {source_id} {label} pin bytes must be a nonnegative integer"
        )
    if not isinstance(sha_value, str) or SHA256_RE.fullmatch(sha_value) is None:
        raise ValueError(
            f"source {source_id} {label} pin sha256 must be 64 lowercase hexadecimal characters"
        )
    if path_value is not None and not isinstance(path_value, str):
        raise ValueError(f"source {source_id} {label} pin path must be a string")
    return copied


def _delivery_validate_report_header(
    report: Any, source_id: str, scope_id: str,
) -> None:
    if not isinstance(report, Mapping):
        raise ValueError(f"source {source_id} report must be a JSON object")
    if report.get("schema_id") != DELIVERY_CELL_COVERAGE_EMPIRICAL_SCHEMA:
        raise ValueError(f"source {source_id} has unsupported delivery-coverage empirical schema")
    if report.get("scope_id") != scope_id:
        raise ValueError(
            f"source {source_id} scope_id does not match its declared request scope label"
        )
    if (
        report.get("analysis_kind") != DELIVERY_CELL_COVERAGE_EMPIRICAL_ANALYSIS_KIND
        or report.get("scope_key") != DELIVERY_CELL_COVERAGE_SCOPE_KEY
        or report.get("research_only") is not True
        or report.get("scope_provenance") != "declared_unverified"
        or report.get("scope_authenticated") is not False
        or report.get("nonclaims") != DELIVERY_CELL_COVERAGE_EMPIRICAL_NONCLAIMS
    ):
        raise ValueError(
            f"source {source_id} has inconsistent delivery-coverage empirical identity/nonclaims"
        )
    completeness = report.get("research_completeness")
    claim_flags = report.get("claim_flags")
    if (
        not isinstance(completeness, Mapping)
        or completeness.get("maximum_positive_claim")
        not in ("none", DELIVERY_CELL_COVERAGE_MAXIMUM_POSITIVE_CLAIM)
        or not isinstance(claim_flags, Mapping)
        or not claim_flags
        or any(value is not False for value in claim_flags.values())
    ):
        raise ValueError(
            f"source {source_id} has inconsistent delivery-coverage readiness or claim ceilings"
        )


def _delivery_validate_native_report(
    report: Mapping[str, Any], source_id: str,
) -> dict[str, Any]:
    try:
        return _validate_delivery_cell_coverage_empirical_report(report, source_id=source_id)
    except (
        TypeError, AttributeError, KeyError, IndexError,
        OverflowError, RecursionError, ArithmeticError,
    ) as error:
        raise ValueError(
            f"source {source_id} delivery-coverage report is malformed: {error}"
        ) from error


def _delivery_plan_snapshot(
    source_id: str, scope_id: str, report: Mapping[str, Any], pin: Mapping[str, Any],
) -> dict[str, Any]:
    return {
        "source_id": source_id,
        "scope_id": scope_id,
        "native_report": copy.deepcopy(report),
        "pin": copy.deepcopy(dict(pin)),
    }


def _delivery_raw_source_bytes(raw_bytes: Any, source_id: str) -> bytes:
    if not isinstance(raw_bytes, (bytes, bytearray)):
        raise ValueError(
            f"source {source_id} delivery-coverage raw report source bytes must be bytes"
        )
    return bytes(raw_bytes)


def _delivery_validate_raw_source(
    document: Mapping[str, Any],
    raw_bytes: bytes,
    pin: Mapping[str, Any],
    source_id: str,
) -> None:
    limit = _schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'source_bytes')
    if len(raw_bytes) > limit:
        raise ValueError(
            f"delivery-coverage adapter source_bytes exceeds {limit} before raw source verification"
        )
    try:
        parsed_raw = _parse_delivery_raw_json(raw_bytes)
    except (
        TypeError, ValueError, KeyError, IndexError,
        OverflowError, RecursionError, ArithmeticError, UnicodeError,
    ) as error:
        raise ValueError(
            f"source {source_id} delivery-coverage raw report source is not valid strict bounded JSON: {error}"
        ) from error
    if not isinstance(parsed_raw, Mapping):
        raise ValueError(
            f"source {source_id} delivery-coverage raw report source must be a JSON object"
        )
    if not _json_exact_equal(parsed_raw, document):
        raise ValueError(
            f"source {source_id} delivery-coverage current document does not match "
            f"parsed raw report source bytes"
        )
    actual_bytes = len(raw_bytes)
    actual_sha256 = hashlib.sha256(raw_bytes).hexdigest()
    if pin["bytes"] != actual_bytes or pin["sha256"] != actual_sha256:
        raise ValueError(
            f"source {source_id} delivery-coverage current pin does not match raw report source bytes: "
            f"pin bytes {pin['bytes']} sha256 {pin['sha256']} != "
            f"raw bytes {actual_bytes} sha256 {actual_sha256}"
        )


def _delivery_cached_plan_state(
    document: Any,
    cached_plan: Mapping[str, Any],
    source_id: str,
    scope_id: str,
    pin: Any,
    raw_bytes: bytes,
    *,
    _internal_validated: bool = False,
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
    if not isinstance(document, Mapping):
        raise ValueError(f"source {source_id} report must be a JSON object")
    if not isinstance(cached_plan, Mapping):
        raise ValueError(f"source {source_id} delivery-coverage cached plan must be an object")
    if not isinstance(source_id, str):
        raise ValueError(f"source {source_id} delivery-coverage source_id must be a string")
    if not isinstance(scope_id, str):
        raise ValueError(f"source {source_id} delivery-coverage scope_id must be a string")
    if cached_plan.get("source_id") != source_id or not isinstance(cached_plan.get("source_id"), str):
        raise ValueError(
            f"source {source_id} delivery-coverage cached plan source_id does not match current source"
        )
    if cached_plan.get("scope_id") != scope_id or not isinstance(cached_plan.get("scope_id"), str):
        raise ValueError(
            f"source {source_id} delivery-coverage cached plan scope_id does not match current scope"
        )
    if document.get("scope_id") != scope_id:
        raise ValueError(
            f"source {source_id} delivery-coverage document scope_id does not match current scope"
        )
    current_pin = _delivery_pin_copy(pin, source_id, "current")
    if "pin" not in cached_plan:
        raise ValueError(f"source {source_id} delivery-coverage cached plan pin must be an object")
    cached_pin = _delivery_pin_copy(cached_plan.get("pin"), source_id, "cached plan")
    if not _json_exact_equal(current_pin, cached_pin):
        raise ValueError(
            f"source {source_id} delivery-coverage cached plan pin does not match current pin"
        )
    binding = cached_plan.get(DELIVERY_PLAN_BINDING_FIELD)
    binding_report: Mapping[str, Any] | None = None
    binding_pin: dict[str, Any] | None = None
    if binding is not None:
        if not isinstance(binding, Mapping):
            raise ValueError(
                f"source {source_id} delivery-coverage cached plan immutable binding must be an object"
            )
        if (
            not isinstance(binding.get("source_id"), str)
            or binding.get("scope_id") != scope_id
            or not isinstance(binding.get("scope_id"), str)
        ):
            raise ValueError(
                f"source {source_id} delivery-coverage cached plan immutable binding metadata mismatch"
            )
        if binding.get("source_id") != source_id and not (
            cached_plan.get("accounting_only") is True
            and cached_plan.get("source_id") == source_id
        ):
            raise ValueError(
                f"source {source_id} delivery-coverage cached plan immutable binding metadata mismatch"
            )
        if "native_report" not in binding or not isinstance(binding.get("native_report"), Mapping):
            raise ValueError(
                f"source {source_id} delivery-coverage cached plan immutable native_report must be an object"
            )
        binding_report = binding["native_report"]
        binding_pin = _delivery_pin_copy(binding.get("pin"), source_id, "immutable snapshot")
        if not _json_exact_equal(current_pin, binding_pin):
            raise ValueError(
                f"source {source_id} delivery-coverage cached plan pin does not match immutable snapshot"
            )
        if not _json_exact_equal(cached_pin, binding_pin):
            raise ValueError(
                f"source {source_id} delivery-coverage cached plan pin does not match immutable snapshot"
            )
    if "native_report" not in cached_plan:
        raise ValueError(f"source {source_id} delivery-coverage cached plan is missing native_report")
    cached_report = cached_plan["native_report"]
    if not isinstance(cached_report, Mapping):
        raise ValueError(
            f"source {source_id} delivery-coverage cached plan native_report must be an object"
        )
    _delivery_validate_report_header(cached_report, source_id, scope_id)
    report_matches_document = _json_exact_equal(cached_report, document)
    if binding_report is not None:
        report_matches_binding = _json_exact_equal(cached_report, binding_report)
        document_matches_binding = _json_exact_equal(document, binding_report)
        if not (report_matches_document and report_matches_binding and document_matches_binding):
            native_detail = ""
            try:
                _delivery_validate_native_report(cached_report, source_id)
            except ValueError as error:
                native_detail = f" ({error})"
            if not report_matches_binding:
                raise ValueError(
                    f"source {source_id} delivery-coverage cached plan native_report does not match "
                    f"immutable snapshot; inconsistent or forged native report{native_detail}"
                )
            raise ValueError(
                f"source {source_id} delivery-coverage cached plan native_report does not match "
                f"current document{native_detail}"
            )
    elif not report_matches_document:
        native_detail = ""
        try:
            _delivery_validate_native_report(cached_report, source_id)
        except ValueError as error:
            native_detail = f" ({error})"
        raise ValueError(
            f"source {source_id} delivery-coverage cached plan native_report does not match "
            f"current document{native_detail}"
        )
    if _internal_validated:
        validated_report = document
    else:
        _delivery_validate_report_header(document, source_id, scope_id)
        validated_report = _delivery_validate_native_report(document, source_id)
    _delivery_validate_raw_source(document, raw_bytes, current_pin, source_id)
    resolved_report = copy.deepcopy(validated_report)
    resolved_pin = copy.deepcopy(current_pin)
    resolved_binding = _delivery_plan_snapshot(source_id, scope_id, resolved_report, resolved_pin)
    return resolved_report, resolved_pin, resolved_binding


def _delivery_usage_record(
    pin: Mapping[str, Any],
    raw_accounting: Mapping[str, int],
    report: Mapping[str, Any],
    planned_status_records: int,
    planned_occurrence_total: int,
) -> dict[str, Any]:
    preflight_status_work = planned_status_records + planned_occurrence_total
    usage = {
        "source_bytes": {"used": int(pin["bytes"]), "charged_before_occurrence_materialization": True},
        "json_nodes": {"used": raw_accounting["json_nodes"], "charged_before_occurrence_materialization": True},
        "json_nesting": {"used": raw_accounting["json_nesting"], "charged_before_occurrence_materialization": True},
        "json_string_bytes": {"used": raw_accounting["json_string_bytes"], "charged_before_occurrence_materialization": True},
        "raw_registry_items": {"used": raw_accounting["raw_registry_items"], "charged_before_occurrence_materialization": True},
        "raw_structure_work": {"used": raw_accounting["raw_structure_work"], "charged_before_occurrence_materialization": True},
        "candidate_scopes": {"used": report["resource_usage"]["budget"]["candidate_scopes"], "charged_before_occurrence_materialization": True},
        "occurrences": {"used": planned_occurrence_total + len(report["inventory_records"]), "charged_before_occurrence_materialization": True},
        "comparisons": {"used": report["resource_usage"]["budget"]["required_combinations"], "charged_before_occurrence_materialization": True},
        "units_assignments": {"used": len(report["units"]) + len(report["assignment_components"]), "charged_before_occurrence_materialization": True},
        "arms_strata": {"used": len(report["arms"]) + len(report["strata"]), "charged_before_occurrence_materialization": True},
        "requirements_schedules": {"used": len(report["requirements"]) + sum(len(item["schedule"]) for item in report["requirements"]), "charged_before_occurrence_materialization": True},
        "assay_qc": {"used": len(report["assays"]) + len(report["qc_records"]), "charged_before_occurrence_materialization": True},
        "observations": {"used": len(report["observations"]), "charged_before_occurrence_materialization": True},
        "preflight_status_records": {"used": planned_status_records, "charged_before_status_materialization": True},
        "preflight_status_work": {"used": preflight_status_work, "charged_before_occurrence_materialization": True},
        "serialized_lower_bound_bytes": {"used": 0, "charged_before_occurrence_materialization": True, "conservative_lower_bound": True, "strict_non_underestimating": True},
    }
    for usage_key, limit_name in _DELIVERY_SCHEMA_CONFIG["adapter_limits"]:
        usage[usage_key]["limit"] = _limit_value(limit_name)
        if usage_key != "serialized_lower_bound_bytes" and usage[usage_key]["used"] > usage[usage_key]["limit"]:
            raise ValueError(
                f"delivery-coverage adapter {usage_key} exceeds {usage[usage_key]['limit']} before occurrence/status materialization"
            )
    return usage


def _delivery_source_fields(
    source_id: str,
    report: Mapping[str, Any],
    domains: Sequence[Mapping[str, Any]],
    adapter_resource_usage: Mapping[str, Any],
    native_inventory: Mapping[str, Any],
    clone,
) -> dict[str, Any]:
    return {
        "dataset_id": report["dataset_id"],
        "scope_key": report["scope_key"],
        "native_scope_key": report["scope_key"],
        "model_class": report["model_class"],
        "design_class": report["design_class"],
        "species_id": report["species_id"],
        "model_id": report["model_id"],
        "branch_id": report["branch_id"],
        "target_tissue_id": report["target_tissue_id"],
        "target_cell_type_id": report["target_cell_type_id"],
        "target_compartment_id": report["target_compartment_id"],
        "target_region_id": report["target_region_id"],
        "target_construct_id": report["target_construct_id"],
        "target_body_site_id": report["target_body_site_id"],
        "target_population_id": report["target_population_id"],
        "target_population_description": report["target_population_description"],
        "unit_kind": report["unit_kind"],
        "time_origin_id": report["time_origin_id"],
        "time_unit": report["time_unit"],
        "native_index_exposure": clone(report["index_exposure"]),
        "native_research_scope": clone(report["research_scope"]),
        "native_design_reporting_inventory": clone(report["design_reporting_inventory"]),
        "native_observational_design": clone(report["observational_design"]),
        "native_longitudinal_design": clone(report["longitudinal_design"]),
        "native_longitudinal_summary": clone(report["longitudinal_summary"]),
        "dataset_provenance": clone(report["dataset_provenance"]),
        "native_dataset_provenance": clone(report["dataset_provenance"]),
        "parameterization_status": report["research_completeness"]["evidence_status"],
        "native_research_completeness": clone(report["research_completeness"]),
        "native_input_summary": clone(report["input_summary"]),
        "native_resource_usage": clone(report["resource_usage"]),
        "delivery_adapter_resource_usage": adapter_resource_usage,
        "native_independence_accounting": clone(report["independence_accounting"]),
        "native_allocation_conservation": clone(report["allocation_conservation"]),
        "native_strata": clone(report["strata"]),
        "native_arms": clone(report["arms"]),
        "native_assignment_components": clone(report["assignment_components"]),
        "native_units": clone(report["units"]),
        "native_requirements": clone(report["requirements"]),
        "native_assays": clone(report["assays"]),
        "native_qc_records": clone(report["qc_records"]),
        "native_qc_assessments": clone(report["qc_assessments"]),
        "native_observations": clone(report["observations"]),
        "native_observation_assessments": clone(report["observation_assessments"]),
        "native_inventory_records": clone(report["inventory_records"]),
        "native_evidence_ledger": clone(report["evidence_ledger"]),
        "native_domain_summaries": clone(report["domain_summaries"]),
        "native_evidence_gates": clone(report["evidence_gates"]),
        "native_identifier_inventory": native_inventory,
        "native_comparison_direction": "typed_native_delivery_cell_coverage_whole_occurrence_accounting_no_cross_source_model_design_species_population_arm_unit_stratum_time_assay_qc_region_or_source_stitching",
        "native_comparison_basis": "Per-domain exact native observation occurrence accounting; no registry, cross-occurrence, cross-unit, cross-arm, cross-stratum, cross-assay, cross-time, cross-region, cross-comparator, or source substitution and no delivery, efficacy, safety, anti-aging, translation, or composite score.",
        "native_state_semantics": "D1 target population/sampling/scope binding, D2 direct target-cell reach at primary time, D3 cell-resolved intended edit, D4 intended-only target partition, D5 spatial regional uniformity/mosaicism, and D6 longitudinal coverage/redosing/durability remain separate; positive, negative, observed-zero, below-LOD, below-LOQ, assessed, unknown, unevaluable, conflicting, missing, not-assessed, synthetic, derived, model, proxy, QC-only, inferred, and insufficient states remain distinct.",
        "native_domains": domains,
        "native_claim_gates": clone(report["readiness"]),
        "native_claim_flags": clone(report["claim_flags"]),
        "native_readiness": clone(report["readiness"]),
        "native_inference_boundaries": {key: False for key in report["claim_flags"]},
        "native_nonclaims": clone(report["nonclaims"]),
        "native_limitations": _string_array(
            [report["limitations"], *report["method_limitations"]],
            f"source {source_id}.limitations",
            maximum_items=64,
        ),
    }


def _delivery_source_parts(
    source_id: str,
    report: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    domains: Sequence[Mapping[str, Any]],
    adapter_resource_usage: Mapping[str, Any],
    native_inventory: Mapping[str, Any],
    clone,
) -> tuple[dict[str, Any], Mapping[str, Any]]:
    return _schema_source_parts(
        source_id,
        DELIVERY_CELL_COVERAGE_EMPIRICAL_SCHEMA,
        "analysis_kind",
        DELIVERY_CELL_COVERAGE_EMPIRICAL_ANALYSIS_KIND,
        pin,
        scope_id,
        _delivery_source_fields(
            source_id, report, domains, adapter_resource_usage, native_inventory, clone,
        ),
    )


def _delivery_symbolic_object_size(entries: Sequence[tuple[str, Any]], level: int) -> int:
    return _schema_symbolic_object_size(entries, level, _canonical_delivery_number)


def _delivery_source_symbolic_size(
    source_id: str,
    report: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    domains: Sequence[Mapping[str, Any]],
    adapter_resource_usage: Mapping[str, Any],
    native_inventory: Mapping[str, Any],
    level: int,
) -> int:
    base, fields = _delivery_source_parts(
        source_id, report, pin, scope_id, domains, adapter_resource_usage,
        native_inventory, lambda value: value,
    )
    return _delivery_symbolic_object_size([*base.items(), *fields.items()], level)


def _delivery_source_result(
    source_id: str,
    report: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    domains: Sequence[Mapping[str, Any]],
    adapter_resource_usage: Mapping[str, Any],
    native_inventory: Mapping[str, Any],
    clone,
) -> dict[str, Any]:
    base, fields = _delivery_source_parts(
        source_id, report, pin, scope_id, domains, adapter_resource_usage, native_inventory, clone,
    )
    return _schema_source_result(base, fields)


def _adapt_delivery_cell_coverage_empirical(
    source_id: str,
    document: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    _preflight_only: bool = False,
    _cached_plan: Mapping[str, Any] | None = None,
    _accounting_only: bool = False,
    _internal_validated_plan: bool = False,
    _raw_bytes: bytes | None = None,
) -> dict[str, Any]:
    """Account raw bytes first, exact-plan, then materialize after aggregate acceptance."""
    raw_source_bytes = _delivery_raw_source_bytes(_raw_bytes, source_id)
    if not _preflight_only and _cached_plan is None:
        plan = _adapt_delivery_cell_coverage_empirical(
            source_id, document, pin, scope_id, _preflight_only=True,
            _raw_bytes=raw_source_bytes,
        )
        return _adapt_delivery_cell_coverage_empirical(
            source_id, document, pin, scope_id, _cached_plan=plan,
            _internal_validated_plan=True, _raw_bytes=raw_source_bytes,
        )
    clone = (lambda value: value) if _preflight_only else copy.deepcopy
    raw_accounting: dict[str, int] | None = None
    plan_binding: dict[str, Any] | None = None
    if _cached_plan is not None:
        report, verified_pin, plan_binding = _delivery_cached_plan_state(
            document, _cached_plan, source_id, scope_id, pin, raw_source_bytes,
            _internal_validated=_internal_validated_plan,
        )
        pin = verified_pin
        raw_accounting = _delivery_raw_accounting(report, source_id)
    else:
        if not isinstance(document, Mapping):
            raise ValueError(f"source {source_id} report must be a JSON object")
        if int(pin["bytes"]) > _schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'source_bytes'):
            raise ValueError(
                f"delivery-coverage adapter source_bytes exceeds {_schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'source_bytes')} before native validation"
            )
        raw_accounting = _delivery_raw_accounting(document, source_id)
        if document.get("schema_id") != DELIVERY_CELL_COVERAGE_EMPIRICAL_SCHEMA:
            raise ValueError(f"source {source_id} has unsupported delivery-coverage empirical schema")
        _delivery_validate_report_header(document, source_id, scope_id)
        report = _delivery_validate_native_report(document, source_id)
        verified_pin = _delivery_pin_copy(pin, source_id, "current")
        _delivery_validate_raw_source(document, raw_source_bytes, verified_pin, source_id)
        plan_binding = _delivery_plan_snapshot(source_id, scope_id, report, verified_pin)

    def indexes(registry: str, id_field: str) -> dict[str, int]:
        return {item[id_field]: index for index, item in enumerate(report[registry])}

    strata = {item["stratum_id"]: item for item in report["strata"]}
    stratum_indexes = indexes("strata", "stratum_id")
    arms = {item["arm_id"]: item for item in report["arms"]}
    arm_indexes = indexes("arms", "arm_id")
    assignment_components = {
        item["component_id"]: item for item in report["assignment_components"]
    }
    assignment_component_indexes = indexes("assignment_components", "component_id")
    units = {item["unit_id"]: item for item in report["units"]}
    unit_indexes = indexes("units", "unit_id")
    requirements = {item["requirement_id"]: item for item in report["requirements"]}
    requirement_indexes = indexes("requirements", "requirement_id")
    assays = {item["assay_id"]: item for item in report["assays"]}
    assay_indexes = indexes("assays", "assay_id")
    qc_indexes = indexes("qc_records", "qc_id")
    observation_indexes = indexes("observations", "observation_id")
    observation_assessments = {
        item["observation_id"]: (index, item)
        for index, item in enumerate(report["observation_assessments"])
    }
    qc_by_requirement: dict[str, list[Mapping[str, Any]]] = {}
    qc_assessments_by_requirement: dict[str, list[Mapping[str, Any]]] = {}
    for item in report["qc_records"]:
        qc_by_requirement.setdefault(item["requirement_id"], []).append(item)
    for item in report["qc_assessments"]:
        qc_assessments_by_requirement.setdefault(item["requirement_id"], []).append(item)
    allocation_by_arm = {item["arm_id"]: item for item in report["allocation_conservation"]}
    independence_by_arm = {item["arm_id"]: item for item in report["independence_accounting"]}
    analyzed_unit_ids_all = {
        unit_id for arm in report["arms"] for unit_id in arm["analyzed_unit_ids"]
    }
    unallocated_unit_ids = tuple(
        sorted(unit_id for unit_id in units if unit_id not in analyzed_unit_ids_all)
    )
    index_exposure = report["index_exposure"]
    observational_design = report["observational_design"]
    longitudinal_design = report["longitudinal_design"]
    spatial_scope = report["research_scope"].get("spatial_scope")

    source_identifiers: list[tuple[str, Any, str | None]] = [
        ("model_class_ids", report["model_class"], "/model_class"),
        ("design_class_ids", report["design_class"], "/design_class"),
        ("species_ids", report["species_id"], "/species_id"),
        ("model_ids", report["model_id"], "/model_id"),
        ("branch_ids", report["branch_id"], "/branch_id"),
        ("target_population_ids", report["target_population_id"], "/target_population_id"),
        ("target_tissue_ids", report["target_tissue_id"], "/target_tissue_id"),
        ("target_cell_type_ids", report["target_cell_type_id"], "/target_cell_type_id"),
        ("target_compartment_ids", report["target_compartment_id"], "/target_compartment_id"),
        ("compartment_ids", report["target_compartment_id"], "/target_compartment_id"),
        ("target_region_ids", report["target_region_id"], "/target_region_id"),
        ("region_ids", report["target_region_id"], "/target_region_id"),
        ("target_construct_ids", report["target_construct_id"], "/target_construct_id"),
        ("target_body_site_ids", report["target_body_site_id"], "/target_body_site_id"),
        ("unit_kind_ids", report["unit_kind"], "/unit_kind"),
        ("time_origin_ids", report["time_origin_id"], "/time_origin_id"),
        ("exposure_ids", index_exposure["exposure_id"], "/index_exposure/exposure_id"),
        ("exposure_version_ids", index_exposure["exposure_version"], "/index_exposure/exposure_version"),
        ("product_mode_ids", index_exposure["product_mode"], "/index_exposure/product_mode"),
        ("editing_modality_ids", index_exposure["editing_modality"], "/index_exposure/editing_modality"),
        ("route_ids", index_exposure["route"], "/index_exposure/route"),
        ("provenance_kind_ids", report["dataset_provenance"]["record_kind"], "/dataset_provenance/record_kind"),
        ("provenance_kind_ids", index_exposure["provenance"]["record_kind"], "/index_exposure/provenance/record_kind"),
        ("provenance_kind_ids", report["research_scope"]["provenance"]["record_kind"], "/research_scope/provenance/record_kind"),
        ("provenance_kind_ids", report["design_reporting_inventory"]["provenance"]["record_kind"], "/design_reporting_inventory/provenance/record_kind"),
    ]
    if observational_design is not None:
        source_identifiers.extend([
            ("observational_design_type_ids", observational_design["design_type"], "/observational_design/design_type"),
            ("provenance_kind_ids", observational_design["provenance"]["record_kind"], "/observational_design/provenance/record_kind"),
        ])
    if longitudinal_design is not None:
        source_identifiers.extend([
            ("longitudinal_design_ids", longitudinal_design["design_id"], "/longitudinal_design/design_id"),
            ("provenance_kind_ids", longitudinal_design["provenance"]["record_kind"], "/longitudinal_design/provenance/record_kind"),
        ])
    if spatial_scope is not None:
        source_identifiers.append((
            "provenance_kind_ids", spatial_scope["provenance"]["record_kind"],
            "/research_scope/spatial_scope/provenance/record_kind",
        ))
    for locus_index, locus in enumerate(index_exposure["target_locus_ids"]):
        source_identifiers.extend([
            ("target_locus_ids", locus, f"/index_exposure/target_locus_ids/{locus_index}"),
            ("locus_ids", locus, f"/index_exposure/target_locus_ids/{locus_index}"),
        ])
    component_keys_pointer = next(
        (
            f"/arms/{arm_index}/component_keys"
            for arm_index, arm in enumerate(report["arms"])
            if sorted(arm["component_keys"]) == sorted(index_exposure["component_set"])
        ),
        None,
    )
    for component_key, component in sorted(index_exposure["component_set"].items()):
        component_pointer = f"/index_exposure/component_set/{_pointer_token(component_key)}"
        if component_keys_pointer is not None:
            source_identifiers.append(("component_key_ids", component_key, component_keys_pointer))
        source_identifiers.extend([
            ("exposure_component_ids", component["component_id"], f"{component_pointer}/component_id"),
            ("exposure_component_type_ids", component["component_type"], f"{component_pointer}/component_type"),
            ("provenance_kind_ids", component["provenance"]["record_kind"], f"{component_pointer}/provenance/record_kind"),
        ])
    for time_index, value in enumerate(index_exposure["administration_times"]):
        timestamp = _canonical_delivery_number(value)
        source_identifiers.append((
            "administration_timepoint_ids", timestamp,
            f"/index_exposure/administration_times/{time_index}",
        ))
    for inventory_index, inventory_record in enumerate(report["inventory_records"]):
        source_identifiers.extend([
            ("inventory_ids", inventory_record["inventory_id"], f"/inventory_records/{inventory_index}/inventory_id"),
            ("inventory_context_ids", inventory_record["context"], f"/inventory_records/{inventory_index}/context"),
            ("provenance_kind_ids", inventory_record["provenance"]["record_kind"], f"/inventory_records/{inventory_index}/provenance/record_kind"),
        ])

    if _cached_plan is None:
        identifier_cache = _empty_delivery_identifier_cache()
    else:
        identifier_cache = _validate_delivery_identifier_cache(
            _cached_plan.get("identifier_cache"), source_id,
        )
        if not _cached_plan.get("accounting_only"):
            cached_domains = _cached_plan.get("domains")
            if not isinstance(cached_domains, Mapping):
                raise ValueError(
                    f"source {source_id} delivery-coverage cached plan domains must be an object"
                )
            for cached_domain in DELIVERY_CELL_COVERAGE_EMPIRICAL_DOMAINS.values():
                cached_domain_plan = cached_domains.get(cached_domain)
                if not isinstance(cached_domain_plan, Mapping):
                    raise ValueError(
                        f"source {source_id} delivery-coverage cached plan is missing domain plan for {cached_domain}"
                    )
                cached_occurrences = cached_domain_plan.get("occurrences")
                if (
                    isinstance(cached_occurrences, (str, bytes, bytearray))
                    or not isinstance(cached_occurrences, Sequence)
                ):
                    raise ValueError(
                        f"source {source_id} delivery-coverage cached occurrence plans for {cached_domain} must be an array"
                    )
                for occurrence_index, cached_occurrence in enumerate(cached_occurrences):
                    if not isinstance(cached_occurrence, Mapping):
                        raise ValueError(
                            f"source {source_id} delivery-coverage cached occurrence plan "
                            f"{cached_domain}[{occurrence_index}] must be an object"
                        )
                    missing_occurrence_keys = [
                        key for key in ("occurrence_id", "identifier_count", "identifier_digest")
                        if key not in cached_occurrence
                    ]
                    if missing_occurrence_keys:
                        raise ValueError(
                            f"source {source_id} delivery-coverage cached occurrence plan "
                            f"{cached_domain}[{occurrence_index}] is missing required field(s): "
                            f"{', '.join(missing_occurrence_keys)}"
                        )
                    if (
                        type(cached_occurrence["identifier_count"]) is not int
                        or not isinstance(cached_occurrence["identifier_digest"], str)
                    ):
                        raise ValueError(
                            f"source {source_id} delivery-coverage cached occurrence plan "
                            f"{cached_domain}[{occurrence_index}] has malformed identifier metadata"
                        )

    requirement_identifier_cache: dict[tuple[str, bool], list[tuple[str, Any, str | None]]] = {}
    stratum_identifier_cache: dict[str, tuple[tuple[str, Any, str | None], ...]] = {}
    arm_identifier_cache: dict[str, tuple[tuple[str, Any, str | None], ...]] = {}
    assay_identifier_cache: dict[str, tuple[tuple[str, Any, str | None], ...]] = {}
    qc_identifier_cache: dict[str, tuple[tuple[str, Any, str | None], ...]] = {}

    def stratum_identifiers(
        stratum_id: str,
    ) -> tuple[tuple[str, Any, str | None], ...]:
        target = stratum_identifier_cache
        cached = target.get(stratum_id)
        if cached is not None:
            return cached
        index = stratum_indexes[stratum_id]
        stratum = strata[stratum_id]
        cached = (
            ("stratum_ids", stratum_id, f"/strata/{index}/stratum_id"),
            ("cohort_ids", stratum["cohort_id"], f"/strata/{index}/cohort_id"),
            ("species_ids", stratum["species_id"], f"/strata/{index}/species_id"),
            ("model_ids", stratum["model_id"], f"/strata/{index}/model_id"),
            ("branch_ids", stratum["branch_id"], f"/strata/{index}/branch_id"),
            ("target_tissue_ids", stratum["target_tissue_id"], f"/strata/{index}/target_tissue_id"),
            ("target_cell_type_ids", stratum["target_cell_type_id"], f"/strata/{index}/target_cell_type_id"),
            ("target_compartment_ids", stratum["target_compartment_id"], f"/strata/{index}/target_compartment_id"),
            ("compartment_ids", stratum["target_compartment_id"], f"/strata/{index}/target_compartment_id"),
            ("target_region_ids", stratum["target_region_id"], f"/strata/{index}/target_region_id"),
            ("region_ids", stratum["target_region_id"], f"/strata/{index}/target_region_id"),
            ("target_construct_ids", stratum["target_construct_id"], f"/strata/{index}/target_construct_id"),
            ("target_body_site_ids", stratum["target_body_site_id"], f"/strata/{index}/target_body_site_id"),
            ("sex_ids", stratum["sex"], f"/strata/{index}/sex"),
            ("age_or_stage_ids", stratum["age_or_stage"], f"/strata/{index}/age_or_stage"),
            ("setting_ids", stratum["setting"], f"/strata/{index}/setting"),
            ("provenance_kind_ids", stratum["provenance"]["record_kind"], f"/strata/{index}/provenance/record_kind"),
        )
        target[stratum_id] = cached
        return cached

    def arm_identifiers(
        arm_id: str,
    ) -> tuple[tuple[str, Any, str | None], ...]:
        target = arm_identifier_cache
        cached = target.get(arm_id)
        if cached is not None:
            return cached
        index = arm_indexes[arm_id]
        arm = arms[arm_id]
        result: list[tuple[str, Any, str | None]] = [
            ("arm_ids", arm_id, f"/arms/{index}/arm_id"),
            ("arm_role_ids", arm["exposure_group"], f"/arms/{index}/exposure_group"),
            ("allocation_basis_ids", arm["allocation_basis"], f"/arms/{index}/allocation_basis"),
            ("stratum_ids", arm["stratum_id"], f"/arms/{index}/stratum_id"),
            ("cohort_ids", arm["cohort_id"], f"/arms/{index}/cohort_id"),
            ("provenance_kind_ids", arm["provenance"]["record_kind"], f"/arms/{index}/provenance/record_kind"),
        ]
        if arm["control_kind"] is not None:
            result.append(("control_kind_ids", arm["control_kind"], f"/arms/{index}/control_kind"))
        for key in arm["component_keys"]:
            result.append(("component_key_ids", key, f"/arms/{index}/component_keys"))
        cached = tuple(result)
        target[arm_id] = cached
        return cached

    def arm_analyzed_units(
        arm_id: str, cache: MutableMapping[str, Any] = identifier_cache,
    ) -> tuple[str, ...]:
        target = cache["arm_analyzed_units"]
        cached = target.get(arm_id)
        if cached is not None:
            return cached
        ordered: list[str] = []
        seen: set[str] = set()
        for unit_id in arms[arm_id]["analyzed_unit_ids"]:
            if unit_id not in seen:
                seen.add(unit_id)
                ordered.append(unit_id)
        cached = tuple(ordered)
        target[arm_id] = cached
        return cached

    def component_identifiers(
        component_id: str, cache: MutableMapping[str, Any] = identifier_cache,
    ) -> tuple[tuple[str, Any, str | None], ...]:
        target = cache["component_identifiers"]
        cached = target.get(component_id)
        if cached is not None:
            return cached
        component_index = assignment_component_indexes[component_id]
        component = assignment_components[component_id]
        cached = (
            ("assignment_component_ids", component_id, f"/assignment_components/{component_index}/component_id"),
            ("assignment_component_kind_ids", component["component_kind"], f"/assignment_components/{component_index}/component_kind"),
            ("provenance_kind_ids", component["provenance"]["record_kind"], f"/assignment_components/{component_index}/provenance/record_kind"),
        )
        target[component_id] = cached
        return cached

    def unit_base_identifiers(
        unit_id: str, cache: MutableMapping[str, Any] = identifier_cache,
    ) -> tuple[tuple[str, Any, str | None], ...]:
        target = cache["unit_base_identifiers"]
        cached = target.get(unit_id)
        if cached is not None:
            return cached
        index = unit_indexes[unit_id]
        unit = units[unit_id]
        component_pointer = f"/units/{index}/assignment_component_ids"
        result: list[tuple[str, Any, str | None]] = [
            ("unit_ids", unit_id, f"/units/{index}/unit_id"),
            ("stratum_ids", unit["stratum_id"], f"/units/{index}/stratum_id"),
            ("cohort_ids", unit["cohort_id"], f"/units/{index}/cohort_id"),
            ("time_origin_ids", unit["time_origin_id"], f"/units/{index}/time_origin_id"),
            ("provenance_kind_ids", unit["provenance"]["record_kind"], f"/units/{index}/provenance/record_kind"),
        ]
        for component_id in unit["assignment_component_ids"]:
            result.append(("assignment_component_ids", component_id, component_pointer))
            result.extend(component_identifiers(component_id, cache))
        cached = tuple(result)
        target[unit_id] = cached
        return cached

    def unit_terminal_identifiers(
        unit_id: str, cache: MutableMapping[str, Any] = identifier_cache,
    ) -> tuple[tuple[str, Any, str | None], ...]:
        target = cache["unit_terminal_identifiers"]
        cached = target.get(unit_id)
        if cached is not None:
            return cached
        index = unit_indexes[unit_id]
        unit = units[unit_id]
        result: list[tuple[str, Any, str | None]] = [
            ("followup_disposition_ids", unit["followup_disposition"], f"/units/{index}/followup_disposition"),
        ]
        if unit["followup_exit_time"] is not None:
            result.append((
                "timepoint_ids", _canonical_delivery_number(unit["followup_exit_time"]),
                f"/units/{index}/followup_exit_time",
            ))
        cached = tuple(result)
        target[unit_id] = cached
        return cached

    def unallocated_unit_inventory(
        cache: MutableMapping[str, Any] = identifier_cache,
    ) -> tuple[tuple[str, tuple[Any, ...], tuple[Any, ...]], ...]:
        cached = cache["unallocated_inventory"]
        if cached is None:
            cached = tuple(
                (unit_id, unit_base_identifiers(unit_id, cache), unit_terminal_identifiers(unit_id, cache))
                for unit_id in unallocated_unit_ids
            )
            cache["unallocated_inventory"] = cached
        return cached

    def populate_identifier_cache(cache: MutableMapping[str, Any]) -> MutableMapping[str, Any]:
        for component_id in sorted(assignment_components):
            component_identifiers(component_id, cache)
        for unit_id in sorted(units):
            unit_base_identifiers(unit_id, cache)
            unit_terminal_identifiers(unit_id, cache)
        for arm_id in sorted(arms):
            arm_analyzed_units(arm_id, cache)
        unallocated_unit_inventory(cache)
        return cache

    def requirement_identifiers(
        requirement: Mapping[str, Any], *, include_schedule: bool = True,
    ) -> tuple[tuple[str, Any, str | None], ...]:
        requirement_id = requirement["requirement_id"]
        cache_key = (requirement_id, include_schedule)
        cached = requirement_identifier_cache.get(cache_key)
        if cached is not None:
            return tuple(cached)
        index = requirement_indexes[requirement_id]
        result: list[tuple[str, Any, str | None]] = [
            ("requirement_ids", requirement_id, f"/requirements/{index}/requirement_id"),
            ("role_ids", requirement["role"], f"/requirements/{index}/role"),
            ("domain_ids", requirement["domain"], f"/requirements/{index}/domain"),
            ("arm_ids", requirement["arm_id"], f"/requirements/{index}/arm_id"),
            ("stratum_ids", requirement["stratum_id"], f"/requirements/{index}/stratum_id"),
            ("cohort_ids", requirement["cohort_id"], f"/requirements/{index}/cohort_id"),
            ("assay_ids", requirement["assay_id"], f"/requirements/{index}/assay_id"),
            ("native_unit_ids", requirement["native_unit"], f"/requirements/{index}/native_unit"),
            ("provenance_kind_ids", requirement["provenance"]["record_kind"], f"/requirements/{index}/provenance/record_kind"),
        ]
        if include_schedule:
            for schedule_index, schedule_entry in enumerate(requirement["schedule"]):
                timestamp = _canonical_delivery_number(schedule_entry["time"])
                phase = schedule_entry["phase"]
                time_pointer = f"/requirements/{index}/schedule/{schedule_index}/time"
                phase_pointer = f"/requirements/{index}/schedule/{schedule_index}/phase"
                result.extend([
                    ("phase_ids", phase, phase_pointer),
                    ("timepoint_ids", timestamp, time_pointer),
                ])
                phase_time_kind = {
                    "primary": "primary_timepoint_ids",
                    "followup": "followup_timepoint_ids",
                    "withdrawal": "withdrawal_timepoint_ids",
                    "turnover": "turnover_timepoint_ids",
                    "redose": "redose_timepoint_ids",
                    "substrate_transition": "substrate_transition_timepoint_ids",
                }.get(phase)
                if phase_time_kind is not None:
                    result.append((phase_time_kind, timestamp, time_pointer))
        requirement_identifier_cache[cache_key] = result
        return tuple(result)

    def assay_identifiers(
        assay: Mapping[str, Any],
    ) -> tuple[tuple[str, Any, str | None], ...]:
        assay_id = assay["assay_id"]
        target = assay_identifier_cache
        cached = target.get(assay_id)
        if cached is not None:
            return cached
        index = assay_indexes[assay_id]
        result: list[tuple[str, Any, str | None]] = [
            ("assay_ids", assay_id, f"/assays/{index}/assay_id"),
            ("endpoint_kind_ids", assay["endpoint_kind"], f"/assays/{index}/endpoint_kind"),
            ("measurement_class_ids", assay["measurement_class"], f"/assays/{index}/measurement_class"),
            ("system_context_ids", assay["system_context"], f"/assays/{index}/system_context"),
            ("matrix_ids", assay["matrix"], f"/assays/{index}/matrix"),
            ("qc_profile_ids", assay["qc_profile"], f"/assays/{index}/qc_profile"),
            ("native_unit_ids", assay["unit"], f"/assays/{index}/unit"),
            ("provenance_kind_ids", assay["provenance"]["record_kind"], f"/assays/{index}/provenance/record_kind"),
        ]
        if assay["batch_id"] is not None:
            result.append(("assay_batch_ids", assay["batch_id"], f"/assays/{index}/batch_id"))
        for field, kind in (
            ("cellular_resolution", "cellular_resolution_ids"),
            ("method_class", "method_class_ids"),
            ("measurement_target", "measurement_target_ids"),
        ):
            value = assay[field]
            if value not in (None, "not_applicable"):
                result.append((kind, value, f"/assays/{index}/{field}"))
        cached = tuple(result)
        target[assay_id] = cached
        return cached

    def qc_identifiers(
        requirement_id: str,
    ) -> tuple[tuple[str, Any, str | None], ...]:
        target = qc_identifier_cache
        cached = target.get(requirement_id)
        if cached is not None:
            return cached
        result: list[tuple[str, Any, str | None]] = []
        for qc in qc_by_requirement.get(requirement_id, ()):
            index = qc_indexes[qc["qc_id"]]
            result.extend([
                ("qc_ids", qc["qc_id"], f"/qc_records/{index}/qc_id"),
                ("qc_component_ids", qc["component"], f"/qc_records/{index}/component"),
                ("qc_status_ids", qc["status"], f"/qc_records/{index}/status"),
                ("provenance_kind_ids", qc["provenance"]["record_kind"], f"/qc_records/{index}/provenance/record_kind"),
            ])
        cached = tuple(result)
        target[requirement_id] = cached
        return cached

    if _cached_plan is None:
        populate_identifier_cache(identifier_cache)
    elif not _preflight_only and not _accounting_only:
        expected_identifier_cache = populate_identifier_cache(_empty_delivery_identifier_cache())
        expected_identifier_cache_digest = _delivery_identifier_cache_digest(
            expected_identifier_cache, pin["sha256"],
        )
        actual_identifier_cache_digest = _delivery_identifier_cache_digest(
            identifier_cache, pin["sha256"],
        )
        if expected_identifier_cache_digest != actual_identifier_cache_digest:
            raise ValueError(
                f"source {source_id} delivery-coverage cached plan identifier_cache digest mismatch"
            )

    def spatial_scope_identifiers() -> list[tuple[str, Any, str | None]]:
        if spatial_scope is None:
            return []
        result: list[tuple[str, Any, str | None]] = []
        for region_index, region_id in enumerate(spatial_scope["region_ids"]):
            result.append((
                "region_ids", region_id,
                f"/research_scope/spatial_scope/region_ids/{region_index}",
            ))
        minimum = _canonical_delivery_number(spatial_scope["minimum_region_fraction"])
        result.extend([
            ("minimum_region_fraction_ids", minimum, "/research_scope/spatial_scope/minimum_region_fraction"),
            ("coverage_fraction_ids", minimum, "/research_scope/spatial_scope/minimum_region_fraction"),
        ])
        for level_index, level in enumerate(spatial_scope["reported_quantile_levels"]):
            result.append((
                "quantile_level_ids", _canonical_delivery_number(level),
                f"/research_scope/spatial_scope/reported_quantile_levels/{level_index}",
            ))
        return result

    def longitudinal_identifiers() -> list[tuple[str, Any, str | None]]:
        if longitudinal_design is None:
            return []
        result: list[tuple[str, Any, str | None]] = [
            ("longitudinal_design_ids", longitudinal_design["design_id"], "/longitudinal_design/design_id"),
            ("provenance_kind_ids", longitudinal_design["provenance"]["record_kind"], "/longitudinal_design/provenance/record_kind"),
        ]
        primary = _canonical_delivery_number(longitudinal_design["primary_time"])
        result.extend([
            ("timepoint_ids", primary, "/longitudinal_design/primary_time"),
            ("primary_timepoint_ids", primary, "/longitudinal_design/primary_time"),
        ])
        for field, kind in (
            ("followup_times", "followup_timepoint_ids"),
            ("turnover_times", "turnover_timepoint_ids"),
            ("redose_times", "redose_timepoint_ids"),
            ("substrate_transition_times", "substrate_transition_timepoint_ids"),
        ):
            for time_index, value in enumerate(longitudinal_design[field]):
                timestamp = _canonical_delivery_number(value)
                pointer = f"/longitudinal_design/{field}/{time_index}"
                result.extend([
                    ("timepoint_ids", timestamp, pointer),
                    (kind, timestamp, pointer),
                ])
        withdrawal = longitudinal_design["withdrawal_time"]
        if withdrawal is not None:
            timestamp = _canonical_delivery_number(withdrawal)
            result.extend([
                ("timepoint_ids", timestamp, "/longitudinal_design/withdrawal_time"),
                ("withdrawal_timepoint_ids", timestamp, "/longitudinal_design/withdrawal_time"),
            ])
        return result

    def observation_identifiers(
        record: Mapping[str, Any],
    ) -> list[tuple[str, Any, str | None]]:
        record_id = record["observation_id"]
        record_index = observation_indexes[record_id]
        pointer = f"/observations/{record_index}"
        requirement = requirements[record["requirement_id"]]
        assay = assays[record["assay_id"]]
        result: list[tuple[str, Any, str | None]] = [
            *source_identifiers,
            *stratum_identifiers(record["stratum_id"]),
            *arm_identifiers(record["arm_id"]),
            *unit_base_identifiers(record["unit_id"]),
            *unit_terminal_identifiers(record["unit_id"]),
            *requirement_identifiers(requirement, include_schedule=False),
            *assay_identifiers(assay),
            *qc_identifiers(record["requirement_id"]),
            ("observation_ids", record_id, f"{pointer}/observation_id"),
            ("domain_ids", record["domain"], f"{pointer}/domain"),
            ("role_ids", record["role"], f"{pointer}/role"),
            ("observation_status_ids", record["status"], f"{pointer}/status"),
            ("coverage_state_ids", record["status"], f"{pointer}/status"),
            ("detection_status_ids", record["detection_status"], f"{pointer}/detection_status"),
            ("phase_ids", record["phase"], f"{pointer}/phase"),
            ("timepoint_ids", _canonical_delivery_number(record["scheduled_time"]), f"{pointer}/scheduled_time"),
            ("timepoint_ids", _canonical_delivery_number(record["actual_time"]), f"{pointer}/actual_time"),
            ("technical_artifact_kind_ids", record["technical_artifact_kind"], f"{pointer}/technical_artifact_kind"),
            ("native_unit_ids", record["native_unit"], f"{pointer}/native_unit"),
            ("provenance_kind_ids", record["provenance"]["record_kind"], f"{pointer}/provenance/record_kind"),
        ]
        phase_time_kind = {
            "primary": "primary_timepoint_ids",
            "followup": "followup_timepoint_ids",
            "withdrawal": "withdrawal_timepoint_ids",
            "turnover": "turnover_timepoint_ids",
            "redose": "redose_timepoint_ids",
            "substrate_transition": "substrate_transition_timepoint_ids",
        }.get(record["phase"])
        if phase_time_kind is not None:
            result.extend([
                (phase_time_kind, _canonical_delivery_number(record["scheduled_time"]), f"{pointer}/scheduled_time"),
                (phase_time_kind, _canonical_delivery_number(record["actual_time"]), f"{pointer}/actual_time"),
            ])
        if record["species_model_branch_identity"] is not None:
            result.append((
                "species_model_branch_identity_ids", record["species_model_branch_identity"],
                f"{pointer}/species_model_branch_identity",
            ))
        if record["target_population_id"] is not None:
            result.append(("target_population_ids", record["target_population_id"], f"{pointer}/target_population_id"))
        for field, kind in (
            ("target_tissue_id", "target_tissue_ids"),
            ("target_cell_type_id", "target_cell_type_ids"),
            ("target_compartment_id", "target_compartment_ids"),
            ("target_region_id", "target_region_ids"),
            ("target_construct_id", "target_construct_ids"),
            ("target_body_site_id", "target_body_site_ids"),
            ("route", "route_ids"),
        ):
            value = record[field]
            if value is not None:
                result.append((kind, value, f"{pointer}/{field}"))
                if kind == "target_compartment_ids":
                    result.append(("compartment_ids", value, f"{pointer}/{field}"))
                elif kind == "target_region_ids":
                    result.append(("region_ids", value, f"{pointer}/{field}"))
        for field, kind in (
            ("target_cell_identity", "target_cell_identity_ids"),
            ("target_cell_identity_basis", "target_cell_identity_basis_ids"),
            ("ploidy_context", "ploidy_context_ids"),
            ("cell_cycle_context", "cell_cycle_context_ids"),
            ("intended_genotype_basis", "intended_genotype_basis_ids"),
            ("repair_policy", "repair_policy_ids"),
            ("paired_comparator_arm_id", "paired_comparator_arm_ids"),
            ("followup_disposition_observed", "followup_disposition_ids"),
            ("regional_pattern", "regional_pattern_ids"),
        ):
            value = record[field]
            if value not in (None, "not_applicable"):
                result.append((kind, value, f"{pointer}/{field}"))
        if record["region_id"] is not None:
            result.append(("region_ids", record["region_id"], f"{pointer}/region_id"))
        for region_index, region_id in enumerate(record["scope_region_ids"]):
            region_pointer = f"{pointer}/scope_region_ids/{region_index}"
            result.extend([
                ("region_ids", region_id, region_pointer),
                ("scope_region_ids", region_id, region_pointer),
            ])
        for region_index, region_id in enumerate(record["affected_region_ids"]):
            region_pointer = f"{pointer}/affected_region_ids/{region_index}"
            result.extend([
                ("region_ids", region_id, region_pointer),
                ("affected_region_ids", region_id, region_pointer),
            ])
        if record["region_coverage_fraction"] is not None:
            fraction = _canonical_delivery_number(record["region_coverage_fraction"])
            result.extend([
                ("coverage_fraction_ids", fraction, f"{pointer}/region_coverage_fraction"),
                ("region_coverage_fraction_ids", fraction, f"{pointer}/region_coverage_fraction"),
            ])
        if record["observed_minimum_fraction"] is not None:
            fraction = _canonical_delivery_number(record["observed_minimum_fraction"])
            result.extend([
                ("coverage_fraction_ids", fraction, f"{pointer}/observed_minimum_fraction"),
                ("observed_minimum_fraction_ids", fraction, f"{pointer}/observed_minimum_fraction"),
            ])
        for quantile_index, value in enumerate(record["quantile_values"]):
            result.append((
                "quantile_value_ids", _canonical_delivery_number(value),
                f"{pointer}/quantile_values/{quantile_index}",
            ))
        for time_index, value in enumerate(record["administration_times_mirror"]):
            timestamp = _canonical_delivery_number(value)
            time_pointer = f"{pointer}/administration_times_mirror/{time_index}"
            result.extend([
                ("timepoint_ids", timestamp, time_pointer),
                ("administration_timepoint_ids", timestamp, time_pointer),
            ])
        for field, kind in (
            ("editor_persistence_state", "persistence_state_ids"),
            ("editor_persistence_state", "editor_persistence_state_ids"),
            ("vector_persistence_state", "persistence_state_ids"),
            ("vector_persistence_state", "vector_persistence_state_ids"),
            ("allele_persistence_state", "persistence_state_ids"),
            ("allele_persistence_state", "allele_persistence_state_ids"),
            ("coverage_durability_state", "coverage_durability_state_ids"),
            ("persistence_evidence_basis", "persistence_evidence_basis_ids"),
        ):
            value = record[field]
            if value not in (None, "not_applicable"):
                result.append((kind, value, f"{pointer}/{field}"))
        for field, kind in (
            ("editor_component_signature", "editor_component_signature_ids"),
            ("vector_component_signature", "vector_component_signature_ids"),
            ("guide_component_signature", "guide_component_signature_ids"),
            ("product_component_signature", "product_component_signature_ids"),
            ("formulation_component_signature", "formulation_component_signature_ids"),
        ):
            value = record[field]
            if value is not None:
                result.append((kind, value, f"{pointer}/{field}"))
        if record["domain"] == EMPIRICAL_DELIVERY_D5 and spatial_scope is not None:
            for kind, identifier, scope_pointer in spatial_scope_identifiers():
                result.append((kind, identifier, scope_pointer))
        return result

    def inventory_domain_identifiers(domain: str, add) -> None:
        for kind, identifier, pointer in source_identifiers:
            add(kind, identifier, pointer)
        domain_requirements = [item for item in report["requirements"] if item["domain"] == domain]
        inventoried_arms: set[str] = set()
        inventoried_units: set[str] = set()
        for requirement in domain_requirements:
            for kind, identifier, pointer in requirement_identifiers(requirement, include_schedule=True):
                add(kind, identifier, pointer)
            arm_id = requirement["arm_id"]
            first_arm = arm_id not in inventoried_arms
            if first_arm:
                inventoried_arms.add(arm_id)
                for kind, identifier, pointer in arm_identifiers(arm_id):
                    add(kind, identifier, pointer)
            for kind, identifier, pointer in assay_identifiers(assays[requirement["assay_id"]]):
                add(kind, identifier, pointer)
            for kind, identifier, pointer in qc_identifiers(requirement["requirement_id"]):
                add(kind, identifier, pointer)
            if first_arm:
                for unit_id in arm_analyzed_units(arm_id):
                    if unit_id in inventoried_units:
                        continue
                    inventoried_units.add(unit_id)
                    for kind, identifier, pointer in unit_base_identifiers(unit_id):
                        add(kind, identifier, pointer)
                    for kind, identifier, pointer in unit_terminal_identifiers(unit_id):
                        add(kind, identifier, pointer)
        for unit_id, base_entries, followup_entries in unallocated_unit_inventory():
            if unit_id in inventoried_units:
                continue
            inventoried_units.add(unit_id)
            for kind, identifier, pointer in base_entries:
                add(kind, identifier, pointer)
            for kind, identifier, pointer in followup_entries:
                add(kind, identifier, pointer)
        if domain == EMPIRICAL_DELIVERY_D5:
            for kind, identifier, pointer in spatial_scope_identifiers():
                add(kind, identifier, pointer)
        if domain == EMPIRICAL_DELIVERY_D6:
            for kind, identifier, pointer in longitudinal_identifiers():
                add(kind, identifier, pointer)

    def coverage_fields(native_status: str, eligible: bool, codes: Sequence[str]) -> dict[str, Any]:
        if eligible and native_status in _NATIVE_MEASURED_IDENTIFIER_STATUSES:
            coverage_status = "measured_complete"
        elif native_status in ("synthetic_declared", "model_only_declared"):
            coverage_status = "synthetic"
        elif native_status in ("inferred_only", "derived_only_declared", "proxy_only_declared", "qc_only_declared"):
            coverage_status = "inferred"
        elif native_status in ("not_assessed", "missing"):
            coverage_status = "not_assessed"
        else:
            coverage_status = "insufficient"
        if _preflight_only:
            return {
                "native_empirical_status": native_status,
                "coverage_eligible": bool(eligible),
                "coverage_status": coverage_status,
                "coverage_ineligibility_codes": sorted(set(codes)),
            }
        return _coverage_eligibility_fields(native_status, eligible, codes, coverage_status)

    early_status_records = 0
    early_status_work = 0
    early_occurrence_total = 0
    native_serialized_floor = 0
    early_native_usage: dict[str, tuple[int, int]] = {}
    if _cached_plan is None or _cached_plan.get("accounting_only") or _preflight_only:
        native_serialized_floor = _strict_json_serialized_size(
            report, 1, _canonical_delivery_number,
        ) + MAX_DELIVERY_SERIALIZED_MARGIN_BYTES
        if native_serialized_floor > _schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'serialized_lower_bound_bytes'):
            raise ValueError(
                f"delivery-coverage adapter serialized lower bound exceeds {_schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'serialized_lower_bound_bytes')} before occurrence/status materialization"
            )
        early_occurrence_total = len(report["observations"])
        early_native_usage = {
            "raw_registry_items": (raw_accounting["raw_registry_items"], _schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'raw_registry_items')),
            "raw_structure_work": (raw_accounting["raw_structure_work"], _schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'raw_structure_work')),
            "candidate_scopes": (report["resource_usage"]["budget"]["candidate_scopes"], _schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'candidate_scopes')),
            "occurrences": (early_occurrence_total + len(report["inventory_records"]), _schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'occurrences')),
            "comparisons": (report["resource_usage"]["budget"]["required_combinations"], _schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'comparisons')),
            "units_assignments": (
                len(report["units"]) + len(report["assignment_components"]), _schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'units_assignments'),
            ),
            "arms_strata": (len(report["arms"]) + len(report["strata"]), _schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'arms_strata')),
            "requirements_schedules": (
                len(report["requirements"]) + sum(len(item["schedule"]) for item in report["requirements"]),
                _schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'requirements_schedules'),
            ),
            "assay_qc": (len(report["assays"]) + len(report["qc_records"]), _schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'assay_qc')),
            "observations": (len(report["observations"]), _schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'observations')),
        }
        for usage_key, (used, limit) in early_native_usage.items():
            if used > limit:
                raise ValueError(
                    f"delivery-coverage adapter {usage_key} exceeds {limit} before occurrence/status materialization"
                )
        for domain in DELIVERY_CELL_COVERAGE_EMPIRICAL_DOMAINS.values():
            all_identifiers = {kind: set() for kind in DELIVERY_SELECTOR_KINDS}
            covered_identifiers = {kind: set() for kind in DELIVERY_SELECTOR_KINDS}

            def inventory_early(kind: str, identifier: Any, pointer: str | None) -> None:
                if identifier is not None and pointer is not None:
                    all_identifiers[kind].add(identifier)

            def account_early(values: Sequence[tuple[str, Any, str | None]]) -> int:
                unique = {
                    (kind, identifier, pointer)
                    for kind, identifier, pointer in values
                    if identifier is not None and pointer is not None
                }
                for kind, identifier, _pointer in unique:
                    all_identifiers[kind].add(identifier)
                    covered_identifiers[kind].add(identifier)
                return len(unique)

            inventory_domain_identifiers(domain, inventory_early)
            for record in report["observations"]:
                if record["domain"] == domain:
                    early_status_records += account_early(observation_identifiers(record))
            early_status_records += sum(
                len(all_identifiers[kind] - covered_identifiers[kind])
                for kind in DELIVERY_SELECTOR_KINDS
                if kind not in DELIVERY_SOURCE_LEVEL_SELECTOR_KINDS
            )
        early_status_work = early_status_records + len(report["observations"])
        if early_status_records > _schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'preflight_status_records'):
            raise ValueError(
                f"delivery-coverage adapter preflight_status_records exceeds {_schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'preflight_status_records')} before occurrence/status materialization"
            )
        if early_status_work > _schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'preflight_status_work'):
            raise ValueError(
                f"delivery-coverage adapter preflight_status_work exceeds {_schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'preflight_status_work')} before occurrence/status materialization"
            )
        if _accounting_only:
            early_usage = {
                "source_bytes": {"used": int(pin["bytes"]), "limit": _schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'source_bytes'), "charged_before_occurrence_materialization": True},
                "json_nodes": {"used": raw_accounting["json_nodes"], "limit": _schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'json_nodes'), "charged_before_occurrence_materialization": True},
                "json_nesting": {"used": raw_accounting["json_nesting"], "limit": _schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'json_nesting'), "charged_before_occurrence_materialization": True},
                "json_string_bytes": {"used": raw_accounting["json_string_bytes"], "limit": _schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'json_string_bytes'), "charged_before_occurrence_materialization": True},
                **{
                    key: {"used": used, "limit": limit, "charged_before_occurrence_materialization": True}
                    for key, (used, limit) in early_native_usage.items()
                },
                "preflight_status_records": {"used": early_status_records, "limit": _schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'preflight_status_records'), "charged_before_status_materialization": True},
                "preflight_status_work": {"used": early_status_work, "limit": _schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'preflight_status_work'), "charged_before_occurrence_materialization": True},
                "serialized_lower_bound_bytes": {"used": native_serialized_floor, "limit": _schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'serialized_lower_bound_bytes'), "charged_before_occurrence_materialization": True, "conservative_lower_bound": True, "strict_non_underestimating": True},
            }
            return {
                "_delivery_plan": True, "accounting_only": True,
                "native_report": copy.deepcopy(report),
                "source_id": source_id, "pin": copy.deepcopy(pin), "scope_id": scope_id,
                "resource_usage": early_usage, "raw_accounting": copy.deepcopy(raw_accounting),
                "identifier_cache": identifier_cache,
                DELIVERY_PLAN_BINDING_FIELD: copy.deepcopy(plan_binding),
            }
    domain_preflight_plans: dict[str, Any] = (
        {} if _cached_plan is None or _cached_plan.get("accounting_only") else _cached_plan["domains"]
    )
    adapter_resource_usage = None
    planned_status_records = 0
    planned_occurrence_total = 0
    inventory_by_domain: dict[str, dict[str, set[str]]] = {}
    preview_domains: list[dict[str, Any]] = []
    domains: list[dict[str, Any]] = []

    for domain in DELIVERY_CELL_COVERAGE_EMPIRICAL_DOMAINS.values():
        entry = report["evidence_ledger"][domain]
        gate = report["evidence_gates"][domain]
        summary = report["domain_summaries"][domain]
        domain_requirements = [item for item in report["requirements"] if item["domain"] == domain]
        domain_observations = [item for item in report["observations"] if item["domain"] == domain]
        domain_qc = [
            item for item in report["qc_records"]
            if requirements[item["requirement_id"]]["domain"] == domain
        ]
        domain_assays = [assays[assay_id] for assay_id in sorted({
            item["assay_id"] for item in domain_requirements
        })]
        domain_qc_assessments = [
            item for item in report["qc_assessments"]
            if requirements[item["requirement_id"]]["domain"] == domain
        ]
        domain_observation_assessments = [
            item for item in report["observation_assessments"] if item["domain"] == domain
        ]
        identifiers: dict[str, set[str]] = {kind: set() for kind in DELIVERY_SELECTOR_KINDS}
        backfill_pointers: dict[str, dict[str, str]] = {kind: {} for kind in DELIVERY_SELECTOR_KINDS}

        def inventory_add(kind: str, identifier: Any, pointer: str | None) -> None:
            if identifier is None or pointer is None:
                return
            identifiers[kind].add(identifier)
            backfill_pointers[kind].setdefault(identifier, pointer)

        inventory_domain_identifiers(domain, inventory_add)
        inventory_by_domain[domain] = identifiers
        requirement_rows = {row["requirement_id"]: row for row in summary["requirement_rows"]}
        domain_occurrence_plans: list[dict[str, Any]] = []
        covered: set[tuple[str, str]] = set()
        id_statuses: list[dict[str, Any]] = []
        selector_occurrence_count = 0

        def emit_occurrence(
            occurrence_id: str,
            origin: str,
            native_status: str,
            record_kind: str,
            eligible: bool,
            codes: Sequence[str],
            context,
            occurrence_identifiers_value: Sequence[tuple[str, Any, str | None]],
        ) -> None:
            nonlocal selector_occurrence_count
            unique_identifiers = sorted({
                (kind, identifier, pointer)
                for kind, identifier, pointer in occurrence_identifiers_value
                if identifier is not None and pointer is not None
            })
            for kind, identifier, pointer in unique_identifiers:
                inventory_add(kind, identifier, pointer)
                covered.add((kind[:-1], identifier))
            if _preflight_only:
                domain_occurrence_plans.append({
                    "occurrence_id": occurrence_id,
                    "identifier_count": len(unique_identifiers),
                    "identifier_digest": _delivery_occurrence_identifier_digest(unique_identifiers),
                })
            else:
                domain_plan = domain_preflight_plans.get(domain)
                cached_occurrences = (
                    domain_plan.get("occurrences") if isinstance(domain_plan, Mapping) else None
                )
                if (
                    isinstance(cached_occurrences, (str, bytes, bytearray))
                    or not isinstance(cached_occurrences, Sequence)
                    or selector_occurrence_count >= len(cached_occurrences)
                ):
                    raise ValueError(
                        f"source {source_id} delivery-coverage cached occurrence plan for {occurrence_id} is missing"
                    )
                expected_plan = cached_occurrences[selector_occurrence_count]
                if not isinstance(expected_plan, Mapping):
                    raise ValueError(
                        f"source {source_id} delivery-coverage cached occurrence plan for {occurrence_id} must be an object"
                    )
                missing_occurrence_keys = [
                    key for key in ("occurrence_id", "identifier_count", "identifier_digest")
                    if key not in expected_plan
                ]
                if missing_occurrence_keys:
                    raise ValueError(
                        f"source {source_id} delivery-coverage cached occurrence plan for {occurrence_id} "
                        f"is missing required field(s): {', '.join(missing_occurrence_keys)}"
                    )
                if (
                    expected_plan["occurrence_id"] != occurrence_id
                    or expected_plan["identifier_count"] != len(unique_identifiers)
                    or expected_plan["identifier_digest"]
                    != _delivery_occurrence_identifier_digest(unique_identifiers)
                ):
                    raise RuntimeError(f"delivery-coverage occurrence plan drift for {occurrence_id}")
            selector_occurrence_count += 1
            context_value = context()
            identifier_ids: dict[str, list[str]] = {}
            pointer_overrides: dict[str, dict[str, str]] = {}
            for kind, identifier, pointer in unique_identifiers:
                identifier_ids.setdefault(kind, [])
                if identifier not in identifier_ids[kind]:
                    identifier_ids[kind].append(identifier)
                canonical_pointer = backfill_pointers[kind].get(identifier)
                if canonical_pointer is not None and pointer != canonical_pointer:
                    pointer_overrides.setdefault(kind, {}).setdefault(identifier, pointer)
            occurrence_record = {
                "id_kind": "occurrence",
                "id": occurrence_id,
                "json_pointer": context_value["native_occurrence_pointer"],
                "native_occurrence_id": occurrence_id,
                "occurrence_origin": origin,
                "status": native_status,
                "record_kind": record_kind,
                "native_empirical_status": native_status,
                "native_blocking_codes": clone(context_value.get("native_blocking_codes", [])),
                "native_blocking_reasons": clone(context_value.get("native_blocking_reasons", [])),
                "native_status_reason": context_value.get("native_status_reason"),
                "native_scheduled_coverage_eligible": bool(context_value["scope"].get("scheduled_coverage_eligible", False)),
                "native_identifier_ids": {kind: sorted(identifier_ids[kind]) for kind in sorted(identifier_ids)},
                "native_occurrence_context": context_value,
                **coverage_fields(native_status, eligible, codes),
            }
            if pointer_overrides:
                occurrence_record["native_identifier_pointer_overrides"] = {
                    kind: dict(sorted(pointer_overrides[kind].items())) for kind in sorted(pointer_overrides)
                }
            occurrence_record["native_identifier_status_count"] = len(unique_identifiers)
            id_statuses.append(occurrence_record)

        def emit_observation(record: Mapping[str, Any], assessment_index: int) -> None:
            record_id = record["observation_id"]
            assessment = observation_assessments[record_id][1]
            requirement = requirements[record["requirement_id"]]
            requirement_row = requirement_rows.get(record["requirement_id"])
            time_row = None
            if requirement_row is not None:
                for row in requirement_row.get("time_rows", ()):
                    if record_id in row.get("record_ids", ()):
                        time_row = row
                        break
            included = bool(
                requirement_row is not None and requirement_row.get("complete") is True
                and time_row is not None and time_row.get("complete") is True
            )
            assessment_eligible = assessment.get("empirical_status") == "measured_eligible"
            eligible = assessment_eligible and included
            record_kind = record["provenance"]["record_kind"]
            detection = record["detection_status"]
            if record["status"] != "measured":
                native_status = record["status"]
            elif record_kind == "synthetic":
                native_status = "synthetic_declared"
            elif record_kind == "derived":
                native_status = "derived_only_declared"
            elif record_kind == "model":
                native_status = "model_only_declared"
            elif record_kind == "qc_only":
                native_status = "qc_only_declared"
            elif record_kind == "proxy":
                native_status = "proxy_only_declared"
            elif record_kind == "inferred":
                native_status = "inferred_only"
            elif not eligible:
                native_status = "insufficient"
            elif detection in ("below_lod", "below_loq"):
                native_status = "measured_bound_declared"
            elif detection == "observed_zero":
                native_status = "measured_observed_zero_declared"
            elif detection == "negative":
                native_status = "measured_negative_declared"
            elif detection == "positive":
                native_status = "measured_positive_declared"
            elif detection in ("assessed", "not_applicable"):
                native_status = "measured_assessed_declared"
            else:
                native_status = "measured_declared"
            if record["status"] == "not_assessed":
                codes = ["delivery_occurrence_not_assessed"]
            elif not included:
                codes = ["delivery_occurrence_not_selected"]
                if not assessment_eligible:
                    codes.append("delivery_occurrence_not_measured")
            elif not assessment_eligible:
                codes = ["delivery_occurrence_not_measured"]
            else:
                codes = []

            def context() -> dict[str, Any]:
                unit = units[record["unit_id"]]
                arm = arms[record["arm_id"]]
                qc_rows = qc_assessments_by_requirement.get(record["requirement_id"], ())
                return {
                    "native_occurrence_pointer": f"/observation_assessments/{assessment_index}",
                    "native_observation": clone(record),
                    "native_observation_assessment": clone(assessment),
                    "native_unit": clone(unit),
                    "native_arm": clone(arm),
                    "native_stratum": clone(strata[record["stratum_id"]]),
                    "native_assignment_components": [
                        clone(assignment_components[component_id])
                        for component_id in unit["assignment_component_ids"]
                    ],
                    "native_requirement": clone(requirement),
                    "native_requirement_row": clone(requirement_row),
                    "native_requirement_time_row": clone(time_row),
                    "native_assay": clone(assays[record["assay_id"]]),
                    "native_qc_assessments": clone(qc_rows),
                    "native_allocation_conservation": clone(allocation_by_arm.get(record["arm_id"])),
                    "native_independence_accounting": clone(independence_by_arm.get(record["arm_id"])),
                    "native_longitudinal_design": clone(longitudinal_design) if record["domain"] == EMPIRICAL_DELIVERY_D6 else None,
                    "native_longitudinal_summary": clone(report["longitudinal_summary"]) if record["domain"] == EMPIRICAL_DELIVERY_D6 else None,
                    "native_spatial_scope": clone(spatial_scope) if record["domain"] == EMPIRICAL_DELIVERY_D5 else None,
                    "native_domain_gate": clone(gate),
                    "native_dataset_provenance": clone(report["dataset_provenance"]),
                    "native_research_scope": clone(report["research_scope"]),
                    "native_index_exposure": clone(index_exposure),
                    "native_derived_occurrence_context_id": _delivery_context_id(
                        "observation_context",
                        {"domain": record["domain"], "observation_id": record_id},
                        pin["sha256"],
                    ),
                    "scope": {
                        "scope_key": report["scope_key"],
                        "domain": record["domain"],
                        "dataset_id": report["dataset_id"],
                        "model_class": report["model_class"],
                        "design_class": report["design_class"],
                        "species_id": report["species_id"],
                        "model_id": report["model_id"],
                        "branch_id": report["branch_id"],
                        "target_population_id": report["target_population_id"],
                        "target_tissue_id": record["target_tissue_id"],
                        "target_cell_type_id": record["target_cell_type_id"],
                        "target_compartment_id": record["target_compartment_id"],
                        "target_region_id": record["target_region_id"],
                        "target_construct_id": record["target_construct_id"],
                        "target_body_site_id": record["target_body_site_id"],
                        "unit_kind": report["unit_kind"],
                        "time_origin_id": record["time_origin_id"],
                        "exposure_id": index_exposure["exposure_id"],
                        "exposure_version": index_exposure["exposure_version"],
                        "product_mode": index_exposure["product_mode"],
                        "editing_modality": index_exposure["editing_modality"],
                        "multiplex": index_exposure["multiplex"],
                        "arm_id": record["arm_id"],
                        "arm_role": arm["exposure_group"],
                        "control_kind": arm["control_kind"],
                        "allocation_basis": arm["allocation_basis"],
                        "stratum_id": record["stratum_id"],
                        "cohort_id": record["cohort_id"],
                        "assignment_component_ids": clone(unit["assignment_component_ids"]),
                        "unit_id": record["unit_id"],
                        "requirement_id": record["requirement_id"],
                        "role": record["role"],
                        "assay_id": record["assay_id"],
                        "qc_ids": sorted(item["qc_id"] for item in qc_by_requirement.get(record["requirement_id"], ())),
                        "observation_id": record_id,
                        "status": record["status"],
                        "detection_status": detection,
                        "phase": record["phase"],
                        "scheduled_time": record["scheduled_time"],
                        "actual_time": record["actual_time"],
                        "native_unit": record["native_unit"],
                        "technical_artifact_kind": record["technical_artifact_kind"],
                        "technical_artifact_count": record["technical_artifact_count"],
                        "target_cell_identity": record["target_cell_identity"],
                        "target_cell_identity_basis": record["target_cell_identity_basis"],
                        "ploidy_context": record["ploidy_context"],
                        "cell_cycle_context": record["cell_cycle_context"],
                        "intended_genotype_basis": record["intended_genotype_basis"],
                        "repair_policy": record["repair_policy"],
                        "region_id": record["region_id"],
                        "scope_region_ids": clone(record["scope_region_ids"]),
                        "affected_region_ids": clone(record["affected_region_ids"]),
                        "region_coverage_fraction": record["region_coverage_fraction"],
                        "observed_minimum_fraction": record["observed_minimum_fraction"],
                        "regional_pattern": record["regional_pattern"],
                        "paired_comparator_arm_id": record["paired_comparator_arm_id"],
                        "editor_persistence_state": record["editor_persistence_state"],
                        "vector_persistence_state": record["vector_persistence_state"],
                        "allele_persistence_state": record["allele_persistence_state"],
                        "coverage_durability_state": record["coverage_durability_state"],
                        "persistence_evidence_basis": record["persistence_evidence_basis"],
                        "followup_disposition_observed": record["followup_disposition_observed"],
                        "scheduled_coverage_eligible": eligible,
                    },
                    "native_blocking_codes": clone(assessment.get("blocking_codes", [])),
                    "native_blocking_reasons": clone(assessment.get("blocking_reasons", [])),
                    "native_status_reason": record["status_reason"],
                }

            emit_occurrence(
                f"observation:{record_id}",
                "native_observation_assessment",
                native_status,
                record_kind,
                eligible,
                codes,
                context,
                observation_identifiers(record),
            )

        for record in domain_observations:
            assessment_index = observation_assessments[record["observation_id"]][0]
            emit_observation(record, assessment_index)

        backfill_entries: list[dict[str, Any]] = []
        for kind in DELIVERY_SELECTOR_KINDS:
            if kind in DELIVERY_SOURCE_LEVEL_SELECTOR_KINDS:
                continue
            singular = kind[:-1]
            for identifier in sorted(identifiers[kind]):
                if (singular, identifier) in covered:
                    continue
                if singular == "assay_id":
                    in_qc = any(item["assay_id"] == identifier for item in domain_qc)
                    codes = [
                        "delivery_assay_qc_only_not_measurement"
                        if in_qc else "delivery_assay_no_measurement_observation"
                    ]
                elif singular == "qc_id":
                    codes = ["delivery_qc_only_not_measurement"]
                elif singular == "unit_id":
                    codes = ["delivery_unit_id_not_observed"]
                else:
                    codes = [f"delivery_{singular}_not_observed"]
                pointer = backfill_pointers[kind].get(identifier)
                if pointer is None:
                    raise RuntimeError(f"missing delivery-coverage backfill pointer for {kind}:{identifier}")
                backfill_entries.append({
                    "id_kind": singular,
                    "id": identifier,
                    "json_pointer": pointer,
                    "native_occurrence_id": None,
                    "occurrence_origin": "native_registry_backfill",
                    "status": "not_assessed",
                    "record_kind": entry["provenance"]["record_kind"],
                    "native_empirical_status": "not_assessed",
                    "native_blocking_codes": [],
                    "native_blocking_reasons": [],
                    "native_status_reason": f"Declared delivery-coverage {singular} {identifier} has no eligible native occurrence in this domain; registry declaration is not measurement.",
                    "native_scheduled_coverage_eligible": False,
                    "native_identifier_ids": {kind: [identifier]},
                    "native_occurrence_context": None,
                    **coverage_fields("not_assessed", False, codes),
                })
        id_statuses.extend(backfill_entries)
        id_statuses.sort(key=lambda item: (item["id_kind"], item["id"], item.get("json_pointer") or ""))
        pointers_sorted = {kind: dict(sorted(backfill_pointers[kind].items())) for kind in DELIVERY_SELECTOR_KINDS}
        identifiers_sorted = {kind: sorted(identifiers[kind]) for kind in DELIVERY_SELECTOR_KINDS}
        total_identifier_statuses = sum(item.get("native_identifier_status_count", 1) for item in id_statuses)
        snapshot = {
            "summary": summary,
            "native_requirements": domain_requirements,
            "native_assays": domain_assays,
            "native_qc_records": domain_qc,
            "native_qc_assessments": domain_qc_assessments,
            "native_observations": domain_observations,
            "native_observation_assessments": domain_observation_assessments,
            "native_inventory_records": report["inventory_records"],
            "native_evidence_ledger": entry,
            "native_longitudinal_design": longitudinal_design if domain == EMPIRICAL_DELIVERY_D6 else None,
            "native_longitudinal_summary": report["longitudinal_summary"] if domain == EMPIRICAL_DELIVERY_D6 else None,
            "native_spatial_scope": spatial_scope if domain == EMPIRICAL_DELIVERY_D5 else None,
        }
        native_statuses = sorted({f"{item['status']}|record_kind={item['record_kind']}" for item in id_statuses})
        if not native_statuses:
            native_statuses = [f"{gate['evidence_status']}|record_kind=unavailable"]
        if _preflight_only:
            occurrence_status_count = sum(
                item["identifier_count"] for item in domain_occurrence_plans
            )
            domain_preflight_plans[domain] = {
                "occurrences": domain_occurrence_plans,
                "backfill_status_count": len(backfill_entries),
                "status_record_count": occurrence_status_count + len(backfill_entries),
                "total_identifier_statuses": total_identifier_statuses,
            }
            if total_identifier_statuses != occurrence_status_count + len(backfill_entries):
                raise RuntimeError(f"delivery-coverage status plan drift for {domain}")
            planned_status_records += total_identifier_statuses
            planned_occurrence_total += len(domain_occurrence_plans)
            preview_domains.append({
                "domain": domain,
                "json_pointer": f"/evidence_gates/{_pointer_token(domain)}",
                "evidence_status": gate["evidence_status"],
                "native_statuses": native_statuses,
                "identifier_inventory": identifiers_sorted,
                "native_identifier_statuses": id_statuses,
                "native_gate": {
                    "name": domain,
                    "json_pointer": f"/evidence_gates/{_pointer_token(domain)}",
                    "gate_passed": gate["gate_passed_for_research_evidence"],
                },
                "native_evidence_snapshot": snapshot,
                "native_gate_snapshot": gate,
                "native_selector_occurrence_count": selector_occurrence_count,
                "native_selector_status_count": total_identifier_statuses,
                "native_identifier_record_count": len(id_statuses),
                "native_identifier_pointers": pointers_sorted,
            })
            continue
        expected_domain_plan = domain_preflight_plans[domain]
        if (
            selector_occurrence_count != len(expected_domain_plan["occurrences"])
            or total_identifier_statuses != expected_domain_plan["status_record_count"]
        ):
            raise RuntimeError(f"delivery-coverage status plan drift for {domain}")
        domain_record = _empirical_domain(domain, gate, identifiers_sorted, id_statuses, snapshot)
        domain_record["native_selector_occurrence_count"] = selector_occurrence_count
        domain_record["native_selector_status_count"] = total_identifier_statuses
        domain_record["native_identifier_record_count"] = len(id_statuses)
        domain_record["native_identifier_pointers"] = pointers_sorted
        domains.append(domain_record)

    native_inventory = {
        kind: sorted(set().union(*(values[kind] for values in inventory_by_domain.values())))
        for kind in DELIVERY_SELECTOR_KINDS
    }

    def sizing_adapter_usage(usage: Mapping[str, Any]) -> dict[str, Any]:
        result = {key: dict(value) for key, value in usage.items()}
        for value in result.values():
            if "limit" in value:
                value["limit"] = 10 ** 18
        return result

    if _preflight_only:
        if planned_status_records != early_status_records or planned_occurrence_total != early_occurrence_total:
            raise RuntimeError("delivery-coverage early status/work accounting drift")
        preflight_usage = _delivery_usage_record(
            pin, raw_accounting, report, planned_status_records, planned_occurrence_total,
        )
        strict_bound = 0
        for _iteration in range(8):
            candidate = _delivery_source_symbolic_size(
                source_id, report, pin, scope_id, preview_domains,
                sizing_adapter_usage(preflight_usage), native_inventory, 2,
            ) + MAX_DELIVERY_SERIALIZED_MARGIN_BYTES
            preflight_usage["serialized_lower_bound_bytes"]["used"] = candidate
            if candidate == strict_bound:
                break
            strict_bound = candidate
        else:
            raise RuntimeError("delivery-coverage serialized bound did not converge")
        if strict_bound > _schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'serialized_lower_bound_bytes'):
            raise ValueError(
                f"delivery-coverage adapter serialized lower bound exceeds {_schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'serialized_lower_bound_bytes')} before occurrence/status materialization"
            )
        final_plan = {
            "_delivery_plan": True,
            "accounting_only": False,
            "native_report": copy.deepcopy(report),
            "source_id": source_id,
            "pin": copy.deepcopy(pin),
            "scope_id": scope_id,
            "domains": domain_preflight_plans,
            "resource_usage": preflight_usage,
            "raw_accounting": copy.deepcopy(raw_accounting),
            "identifier_cache": identifier_cache,
            DELIVERY_PLAN_BINDING_FIELD: copy.deepcopy(plan_binding),
        }
        if _cached_plan is not None and _cached_plan.get("accounting_only"):
            _cached_plan.clear()
            _cached_plan.update(final_plan)
            return _cached_plan
        return final_plan
    planned_status_records = sum(
        domain["native_selector_status_count"] for domain in domains
    )
    planned_occurrence_total = sum(
        domain["native_selector_occurrence_count"] for domain in domains
    )
    adapter_resource_usage = _delivery_usage_record(
        pin, raw_accounting, report, planned_status_records, planned_occurrence_total,
    )
    strict_bound = 0
    for _iteration in range(8):
        candidate = _delivery_source_symbolic_size(
            source_id, report, pin, scope_id, domains,
            sizing_adapter_usage(adapter_resource_usage), native_inventory, 2,
        ) + MAX_DELIVERY_SERIALIZED_MARGIN_BYTES
        adapter_resource_usage["serialized_lower_bound_bytes"]["used"] = candidate
        if candidate == strict_bound:
            break
        strict_bound = candidate
    else:
        raise RuntimeError("delivery-coverage serialized bound did not converge")
    if strict_bound > _schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'serialized_lower_bound_bytes'):
        raise ValueError(
            f"delivery-coverage adapter serialized lower bound exceeds {_schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'serialized_lower_bound_bytes')} before occurrence/status materialization"
        )
    return _delivery_source_result(
        source_id, report, pin, scope_id, domains, adapter_resource_usage, native_inventory, clone,
    )


def _adapt_source(
    source_id: str, document: Any, pin: Mapping[str, Any], scope_id: str,
    *, _raw_bytes: bytes | None = None,
) -> dict[str, Any]:
    report = _mapping(document, f"source {source_id}")
    schema_id = report.get("schema_id")
    if not isinstance(schema_id, str) or schema_id not in SUPPORTED_SCHEMAS:
        raise ValueError(f"source {source_id} has unsupported report schema_id: {_bounded_repr(schema_id)}")
    if schema_id == CLONAL_SCHEMA:
        return _adapt_clonal(source_id, report, pin, scope_id)
    if schema_id == SPATIAL_SCHEMA:
        return _adapt_spatial(source_id, report, pin, scope_id)
    if schema_id == EPIGENETIC_SCHEMA:
        return _adapt_epigenetic(source_id, report, pin, scope_id)
    if schema_id == CALIBRATION_SCHEMA:
        return _adapt_calibration(source_id, report, pin, scope_id)
    if schema_id == CLONAL_SPATIAL_EMPIRICAL_SCHEMA:
        return _adapt_clonal_spatial_empirical(source_id, report, pin, scope_id)
    if schema_id == CHROMATIN_MULTIOMIC_EMPIRICAL_SCHEMA:
        return _adapt_chromatin_multiomic_empirical(source_id, report, pin, scope_id)
    if schema_id == ORGANISMAL_FUNCTION_EMPIRICAL_SCHEMA:
        return _adapt_organismal_function_empirical(source_id, report, pin, scope_id)
    if schema_id == ORGANISMAL_EXPOSURE_EMPIRICAL_SCHEMA:
        return _adapt_organismal_exposure_empirical(source_id, report, pin, scope_id)
    if schema_id == IMMUNE_PATHOLOGY_EMPIRICAL_SCHEMA:
        return _adapt_immune_pathology_empirical(source_id, report, pin, scope_id)
    if schema_id == REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_SCHEMA:
        return _adapt_reproductive_developmental_empirical(source_id, report, pin, scope_id)
    if schema_id == PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_SCHEMA:
        return _adapt_plant_regeneration_generational_empirical(source_id, report, pin, scope_id)
    if schema_id == LONGEVITY_AGING_EMPIRICAL_SCHEMA:
        return _adapt_longevity_aging_empirical(source_id, report, pin, scope_id)
    if schema_id == REGENERATIVE_REPAIR_EMPIRICAL_SCHEMA:
        return _adapt_regenerative_repair_empirical(source_id, report, pin, scope_id)
    if schema_id == COMBINATION_INTERACTION_EMPIRICAL_SCHEMA:
        return _adapt_combination_interaction_empirical(source_id, report, pin, scope_id)
    if schema_id == GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA:
        return _adapt_genomic_instability_oncogenic_empirical(source_id, report, pin, scope_id)
    if schema_id == DELIVERY_CELL_COVERAGE_EMPIRICAL_SCHEMA:
        return _adapt_delivery_cell_coverage_empirical(
            source_id, report, pin, scope_id, _raw_bytes=_raw_bytes,
        )
    if schema_id == PIGMENTATION_EMPIRICAL_SCHEMA:
        return _adapt_pigmentation_empirical(source_id, report, pin, scope_id)
    return _adapt_pigmentation(source_id, report, pin, scope_id)


def _resolve_report(root: Path, entry: Mapping[str, Any]) -> tuple[bytes, dict[str, Any]]:
    source_id = entry["source_id"]
    declared_bytes = _count(entry["bytes"], f"report {source_id}.bytes", minimum=1, maximum=MAX_REPORT_BYTES)
    digest = entry["sha256"]
    if not isinstance(digest, str) or SHA256_RE.fullmatch(digest) is None:
        raise ValueError(f"report {source_id}.sha256 must be 64 lowercase hexadecimal characters")
    raw_path = _text(entry["path"], f"report {source_id}.path", maximum=4096)
    try:
        candidate = Path(raw_path)
        resolved = (candidate if candidate.is_absolute() else root / candidate).resolve(strict=True)
    except (OSError, RuntimeError) as error:
        raise ValueError(f"report {source_id} path cannot be resolved: {error}") from error
    if resolved == root:
        raise ValueError(f"report {source_id} path is a directory, not a regular report file")
    if root not in resolved.parents:
        raise ValueError(f"report {source_id} path resolves outside the request directory")
    try:
        pre_open_stat = resolved.stat()
    except OSError as error:
        raise ValueError(f"report {source_id} path cannot be inspected: {error}") from error
    if stat.S_ISDIR(pre_open_stat.st_mode):
        raise ValueError(f"report {source_id} path is a directory, not a regular report file")
    if not stat.S_ISREG(pre_open_stat.st_mode):
        raise ValueError(f"report {source_id} path must resolve to a regular file, not a special file")
    with resolved.open("rb") as handle:
        opened_stat = os.fstat(handle.fileno())
        if (opened_stat.st_dev, opened_stat.st_ino) != (pre_open_stat.st_dev, pre_open_stat.st_ino):
            raise ValueError(f"report {source_id} changed between validation and open")
        if not stat.S_ISREG(opened_stat.st_mode):
            raise ValueError(f"report {source_id} did not remain a regular file")
        chunks: list[bytes] = []
        total = 0
        while total <= declared_bytes:
            chunk = handle.read(min(READ_CHUNK_BYTES, declared_bytes + 1 - total))
            if not chunk:
                break
            chunks.append(chunk)
            total += len(chunk)
    raw = b"".join(chunks)
    if len(raw) != declared_bytes:
        raise ValueError(f"report {source_id} raw byte count mismatch: declared {declared_bytes}, read {len(raw)}")
    actual_digest = hashlib.sha256(raw).hexdigest()
    if actual_digest != digest:
        raise ValueError(f"report {source_id} SHA-256 mismatch")
    return raw, {"bytes": declared_bytes, "sha256": actual_digest}


def _canonical_request(document: Any) -> tuple[str, list[dict[str, Any]], list[dict[str, Any]], int]:
    request = _mapping(document, "cross-model safety ledger request")
    _keys(request, required={"schema_id", "ledger_id", "reports", "claims"}, name="cross-model safety ledger request")
    if request["schema_id"] != INPUT_SCHEMA_ID:
        raise ValueError(f"schema_id must be {INPUT_SCHEMA_ID}")
    ledger_id = _text(request["ledger_id"], "ledger_id")
    raw_reports = _sequence(request["reports"], "reports")
    raw_claims = _sequence(request["claims"], "claims")
    if not 1 <= len(raw_reports) <= MAX_REPORTS:
        raise ValueError(f"reports must contain 1..{MAX_REPORTS} entries")
    if not 1 <= len(raw_claims) <= MAX_CLAIMS:
        raise ValueError(f"claims must contain 1..{MAX_CLAIMS} entries")
    reports = []
    source_ids: set[str] = set()
    aggregate_bytes = 0
    for index, raw_report in enumerate(raw_reports):
        report = _mapping(raw_report, f"reports[{index}]")
        _keys(report, required={"source_id", "path", "bytes", "sha256", "scope_id"}, name=f"reports[{index}]")
        source_id = _text(report["source_id"], f"reports[{index}].source_id")
        if source_id in source_ids:
            raise ValueError(f"duplicate source_id: {source_id}")
        source_ids.add(source_id)
        scope_id = _text(report["scope_id"], f"reports[{index}].scope_id")
        byte_count = _count(report["bytes"], f"reports[{index}].bytes", minimum=1, maximum=MAX_REPORT_BYTES)
        aggregate_bytes += byte_count
        if aggregate_bytes > MAX_AGGREGATE_REPORT_BYTES:
            raise ValueError(f"aggregate report bytes exceed {MAX_AGGREGATE_REPORT_BYTES}")
        reports.append({
            "source_id": source_id,
            "path": report["path"],
            "bytes": byte_count,
            "sha256": report["sha256"],
            "scope_id": scope_id,
        })
    reports.sort(key=lambda item: item["source_id"])
    claims = []
    claim_ids: set[str] = set()
    total_requirements = 0
    for claim_index, raw_claim in enumerate(raw_claims):
        claim = _mapping(raw_claim, f"claims[{claim_index}]")
        _keys(claim, required={"claim_id", "claim_kind", "scope_id", "requirements"}, name=f"claims[{claim_index}]")
        claim_id = _text(claim["claim_id"], f"claims[{claim_index}].claim_id")
        if claim_id in claim_ids:
            raise ValueError(f"duplicate claim_id: {claim_id}")
        claim_ids.add(claim_id)
        if claim["claim_kind"] not in ("research_evidence_completeness", "biological_or_clinical"):
            raise ValueError(f"claims[{claim_index}].claim_kind is unsupported")
        scope_id = _text(claim["scope_id"], f"claims[{claim_index}].scope_id")
        raw_requirements = _sequence(claim["requirements"], f"claims[{claim_index}].requirements")
        if not 1 <= len(raw_requirements) <= MAX_REQUIREMENTS_PER_CLAIM:
            raise ValueError(f"claims[{claim_index}].requirements must contain 1..{MAX_REQUIREMENTS_PER_CLAIM} entries")
        total_requirements += len(raw_requirements)
        if total_requirements > MAX_TOTAL_REQUIREMENTS:
            raise ValueError(f"total requirements exceed {MAX_TOTAL_REQUIREMENTS}")
        requirements = []
        canonical_requirements: set[str] = set()
        for requirement_index, raw_requirement in enumerate(raw_requirements):
            requirement = _mapping(raw_requirement, f"claims[{claim_index}].requirements[{requirement_index}]")
            _keys(
                requirement,
                required={"domain"},
                optional={*_OPTIONAL_REQUIREMENT_SELECTOR_KINDS, "scope_id"},
                name=f"claims[{claim_index}].requirements[{requirement_index}]",
            )
            domain = requirement["domain"]
            if not isinstance(domain, str) or domain not in NATIVE_DOMAINS:
                raise ValueError(f"unsupported native domain: {_bounded_repr(domain)}")
            if "scope_id" in requirement:
                requirement_scope_id = _text(
                    requirement["scope_id"],
                    f"claims[{claim_index}].requirements[{requirement_index}].scope_id",
                )
                if requirement_scope_id != scope_id:
                    raise ValueError(
                        f"claims[{claim_index}].requirements[{requirement_index}].scope_id does not match claim scope_id"
                    )
            for selector_rule in _SELECTOR_ADMISSION_RULES:
                mode = selector_rule["mode"]
                if mode == "restricted":
                    restricted_rule = _RESTRICTED_SELECTOR_RULE_BY_DOMAIN.get(domain)
                    if restricted_rule is not None:
                        allowed_keys = {
                            "domain", "scope_id",
                            *restricted_rule["selectors"],
                            *restricted_rule["empty_shared"],
                        }
                        if any(key not in allowed_keys for key in requirement):
                            raise ValueError(restricted_rule["message"])
                        for kind in restricted_rule["empty_shared"]:
                            if kind not in requirement:
                                continue
                            values = _id_list(
                                requirement[kind],
                                f"claims[{claim_index}].requirements[{requirement_index}].{kind}",
                            )
                            if values:
                                template = restricted_rule.get(
                                    "empty_message",
                                    restricted_rule["message"] + "; nonempty {kind} unsupported",
                                )
                                raise ValueError(template.format(kind=kind))
                    continue
                selectors = selector_rule["selectors"]
                if not any(key in requirement for key in selectors):
                    continue
                if mode == "allowed_domains":
                    if domain not in selector_rule["allowed_domains"]:
                        raise ValueError(selector_rule["message"])
                else:
                    if domain in selector_rule["forbidden_domains"]:
                        raise ValueError(selector_rule["message"])
            canonical = {
                "domain": domain,
                "scope_id": scope_id,
                "region_ids": _id_list(requirement.get("region_ids", []), f"claims[{claim_index}].requirements[{requirement_index}].region_ids"),
                "locus_ids": _id_list(requirement.get("locus_ids", []), f"claims[{claim_index}].requirements[{requirement_index}].locus_ids"),
                "axis_ids": _id_list(requirement.get("axis_ids", []), f"claims[{claim_index}].requirements[{requirement_index}].axis_ids"),
            }
            if domain in CHROMATIN_MULTIOMIC_EMPIRICAL_DOMAINS.values():
                for kind in ("feature_ids", "cell_type_ids", "perturbation_ids"):
                    canonical[kind] = _id_list(requirement.get(kind, []), f"claims[{claim_index}].requirements[{requirement_index}].{kind}")
            if domain in ORGANISMAL_FUNCTION_EMPIRICAL_DOMAINS.values():
                for kind in ("endpoint_ids", "outcome_ids", "unit_ids", "assay_ids", "organ_ids"):
                    canonical[kind] = _id_list(requirement.get(kind, []), f"claims[{claim_index}].requirements[{requirement_index}].{kind}")
            if domain in ORGANISMAL_EXPOSURE_EMPIRICAL_DOMAINS.values():
                for kind in ("analyte_ids", "matrix_ids", "unit_ids", "assay_ids"):
                    canonical[kind] = _id_list(requirement.get(kind, []), f"claims[{claim_index}].requirements[{requirement_index}].{kind}")
            if domain in IMMUNE_PATHOLOGY_EMPIRICAL_DOMAINS.values():
                for kind in (
                    "antigen_ids", "matrix_ids", "cell_type_ids", "endpoint_ids", "outcome_ids",
                    "organ_ids", "unit_ids", "assay_ids",
                ):
                    canonical[kind] = _id_list(requirement.get(kind, []), f"claims[{claim_index}].requirements[{requirement_index}].{kind}")
            if domain in PIGMENTATION_EMPIRICAL_DOMAINS.values():
                for kind in ("endpoint_ids", "unit_ids", "assay_ids"):
                    canonical[kind] = _id_list(requirement.get(kind, []), f"claims[{claim_index}].requirements[{requirement_index}].{kind}")
            if domain in REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_DOMAINS.values():
                for kind in REPRODUCTIVE_SELECTOR_KINDS:
                    canonical[kind] = _id_list(requirement.get(kind, []), f"claims[{claim_index}].requirements[{requirement_index}].{kind}")
            if domain in PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_DOMAINS.values():
                for kind in PLANT_SELECTOR_KINDS:
                    canonical[kind] = _id_list(requirement.get(kind, []), f"claims[{claim_index}].requirements[{requirement_index}].{kind}")
            if domain in LONGEVITY_AGING_EMPIRICAL_DOMAINS.values():
                for kind in LONGEVITY_SELECTOR_KINDS:
                    canonical[kind] = _id_list(requirement.get(kind, []), f"claims[{claim_index}].requirements[{requirement_index}].{kind}")
            if domain in REGENERATIVE_REPAIR_EMPIRICAL_DOMAINS.values():
                for kind in REGENERATIVE_SELECTOR_KINDS:
                    canonical[kind] = _id_list(requirement.get(kind, []), f"claims[{claim_index}].requirements[{requirement_index}].{kind}")
            if domain in COMBINATION_INTERACTION_EMPIRICAL_DOMAINS.values():
                for kind in COMBINATION_SELECTOR_KINDS:
                    canonical[kind] = _id_list(requirement.get(kind, []), f"claims[{claim_index}].requirements[{requirement_index}].{kind}")
            if domain in GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_DOMAINS.values():
                for kind in GENOMIC_SELECTOR_KINDS:
                    canonical[kind] = _id_list(requirement.get(kind, []), f"claims[{claim_index}].requirements[{requirement_index}].{kind}")
            if domain in DELIVERY_CELL_COVERAGE_EMPIRICAL_DOMAINS.values():
                for kind in DELIVERY_SELECTOR_KINDS:
                    canonical[kind] = _id_list(requirement.get(kind, []), f"claims[{claim_index}].requirements[{requirement_index}].{kind}")
            fingerprint = json.dumps(canonical, sort_keys=True, separators=(",", ":"))
            if fingerprint in canonical_requirements:
                raise ValueError(f"claims[{claim_index}] contains a duplicate requirement")
            canonical_requirements.add(fingerprint)
            requirements.append(canonical)
        requirements.sort(key=lambda item: json.dumps(item, sort_keys=True, separators=(",", ":")))
        claims.append({
            "claim_id": claim_id,
            "claim_kind": claim["claim_kind"],
            "scope_id": scope_id,
            "requirements": requirements,
        })
    claims.sort(key=lambda item: item["claim_id"])
    return ledger_id, reports, claims, total_requirements


def _compatibility(left: Mapping[str, Any], right: Mapping[str, Any]) -> dict[str, Any]:
    left_kind = left.get("model_kind", left.get("analysis_kind"))
    right_kind = right.get("model_kind", right.get("analysis_kind"))
    schemas = {left["schema_id"], right["schema_id"]}
    codes: list[str] = []
    reasons: list[str] = []
    if left["scope_id"] == right["scope_id"]:
        codes.append("scope_id_match_declared_unverified_not_authorization")
        reasons.append("Matching scope_id is only a declared label match; it does not authenticate a link or authorize pooling.")
    else:
        codes.append("scope_id_mismatch")
        reasons.append("The declared scope IDs differ; neither source can satisfy the other scope's requirement.")
    if left["schema_id"] == right["schema_id"]:
        codes.append("same_schema_does_not_establish_identity_or_comparability")
        reasons.append("Same-schema reports remain separate declarations; identical schema or IDs do not compose their states or evidence.")
    else:
        codes.extend(("cross_schema_numeric_values_are_distinct_semantics_not_conflicts", "no_parameter_transfer_or_numerical_pooling"))
        reasons.append("Cross-schema numeric endpoints have distinct native semantics and are not biological conflicts or poolable measurements.")
    if CLONAL_SCHEMA in schemas and SPATIAL_SCHEMA in schemas:
        codes.extend(("clonal_fixed_population_vs_spatial_global_masses", "regional_vs_global_vaf", "surveillance_vs_clone_threshold_or_assay_sensitivity"))
        reasons.append("Fixed-population clonal fractions, spatial normalized global masses, regional/global VAF, surveillance, and clone thresholds are distinct.")
    if PIGMENTATION_SCHEMA in schemas and schemas & {CLONAL_SCHEMA, SPATIAL_SCHEMA}:
        codes.extend(("bulk_af_vs_direct_cell_fractions", "regional_vs_global_vaf", "surveillance_vs_assay_sensitivity_or_pigment_coverage", "uv_input_vs_damage_or_cancer"))
        reasons.append("Bulk AF, direct cell fractions, regional/global VAF, surveillance, pigment coverage, and UV input are not interchangeable.")
    if PIGMENTATION_SCHEMA in schemas:
        codes.extend(("pigment_pools_vs_appearance_or_function", "uv_input_vs_damage_or_cancer", "skin_vs_iris_transfer_not_authorized"))
        reasons.append("Pigment pools are not appearance/function, UV input is not damage/cancer, and skin evidence does not transfer to iris.")
    if CALIBRATION_SCHEMA in schemas and schemas & {CLONAL_SCHEMA, SPATIAL_SCHEMA, EPIGENETIC_SCHEMA}:
        codes.append("effective_fitted_parameters_vs_simulator_parameters")
        reasons.append("Effective fitted single-segment parameters cannot be inserted as simulator intervention, drift, movement, or durability parameters.")
    if CLONAL_SPATIAL_EMPIRICAL_SCHEMA in schemas and schemas & {CLONAL_SCHEMA, SPATIAL_SCHEMA, EPIGENETIC_SCHEMA, PIGMENTATION_SCHEMA}:
        codes.extend(("direct_empirical_counts_vs_simulator_surveillance", "sample_lod_bookkeeping_vs_population_prevalence_or_extent"))
        reasons.append("Declared direct empirical counts and sample-LOD bookkeeping remain distinct from simulator surveillance, prevalence, probability, absence, and true spatial extent.")
    if CHROMATIN_MULTIOMIC_EMPIRICAL_SCHEMA in schemas and len(schemas) > 1:
        codes.extend(("native_chromatin_assays_not_cross_assay_normalization", "empirical_multiomic_linkage_not_state_coupling"))
        reasons.append("Native chromatin/multi-omic values and within-unit links remain distinct from every other schema; no cross-assay normalization, parameter transfer, pooled effect, or biological-state coupling is authorized.")
    if ORGANISMAL_FUNCTION_EMPIRICAL_SCHEMA in schemas and len(schemas) > 1:
        codes.extend(("organismal_functional_endpoints_not_surrogates_or_cross_model_outputs", "declared_effect_threshold_not_clinical_efficacy"))
        reasons.append("Declared organism-level functional endpoints remain distinct from every other schema; proxy or molecular surrogates, cross-model outputs, parameter transfer, pooled effect, clinical efficacy, and biological-state coupling are not authorized.")
    if ORGANISMAL_EXPOSURE_EMPIRICAL_SCHEMA in schemas:
        exposure_codes = (
            "no_pk_or_composite_inference",
            "positive_findings_not_safety_or_harm",
            "bounds_are_not_zero_or_absence",
            "no_cross_scope_pooling",
        )
        codes.extend(exposure_codes)
        reasons.extend(ORGANISMAL_EXPOSURE_EMPIRICAL_NONCLAIMS[code] for code in exposure_codes)
    if IMMUNE_PATHOLOGY_EMPIRICAL_SCHEMA in schemas:
        immune_codes = tuple(sorted(IMMUNE_PATHOLOGY_EMPIRICAL_NONCLAIMS))
        codes.extend(immune_codes)
        reasons.extend(IMMUNE_PATHOLOGY_EMPIRICAL_NONCLAIMS[code] for code in immune_codes)
    if REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_SCHEMA in schemas:
        reproductive_codes = tuple(sorted(REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_NONCLAIMS))
        codes.extend(reproductive_codes)
        reasons.extend(REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_NONCLAIMS[code] for code in reproductive_codes)
    if PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_SCHEMA in schemas:
        plant_codes = tuple(sorted(PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_NONCLAIMS))
        codes.extend(plant_codes)
        reasons.extend(PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_NONCLAIMS[code] for code in plant_codes)
    if LONGEVITY_AGING_EMPIRICAL_SCHEMA in schemas:
        longevity_codes = tuple(sorted(LONGEVITY_AGING_EMPIRICAL_NONCLAIMS))
        codes.extend(longevity_codes)
        reasons.extend(LONGEVITY_AGING_EMPIRICAL_NONCLAIMS[code] for code in longevity_codes)
    if REGENERATIVE_REPAIR_EMPIRICAL_SCHEMA in schemas:
        regenerative_codes = tuple(sorted(REGENERATIVE_REPAIR_EMPIRICAL_NONCLAIMS))
        codes.extend(regenerative_codes)
        reasons.extend(REGENERATIVE_REPAIR_EMPIRICAL_NONCLAIMS[code] for code in regenerative_codes)
    if COMBINATION_INTERACTION_EMPIRICAL_SCHEMA in schemas:
        combination_codes = tuple(sorted(COMBINATION_INTERACTION_EMPIRICAL_NONCLAIMS))
        codes.extend(combination_codes)
        reasons.extend(COMBINATION_INTERACTION_EMPIRICAL_NONCLAIMS[code] for code in combination_codes)
    if GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA in schemas:
        genomic_codes = tuple(sorted(GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_NONCLAIMS))
        codes.extend(genomic_codes)
        reasons.extend(GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_NONCLAIMS[code] for code in genomic_codes)
    if DELIVERY_CELL_COVERAGE_EMPIRICAL_SCHEMA in schemas:
        delivery_codes = tuple(sorted(DELIVERY_CELL_COVERAGE_EMPIRICAL_NONCLAIMS))
        codes.extend(delivery_codes)
        reasons.extend(DELIVERY_CELL_COVERAGE_EMPIRICAL_NONCLAIMS[code] for code in delivery_codes)
    if PIGMENTATION_EMPIRICAL_SCHEMA in schemas and len(schemas) > 1:
        codes.extend((
            "empirical_pigmentation_not_simulator_or_proxy_substitute",
            "visible_color_vs_melanin_non_substitution",
            "skin_hair_iris_and_human_animal_non_transfer",
            "genomic_chromatin_vs_oncogenic_outcome_non_substitution",
            "post_withdrawal_measurement_vs_normalized_pigment_pool_persistence",
        ))
        reasons.append("Declared empirical pigmentation measurements remain distinct from simulator/proxy outputs and every other schema; visible color, melanin chemistry, tissue/scope, genomic/chromatin, oncogenic-outcome, and post-withdrawal measurement semantics are not interchangeable or poolable.")
    withdrawal_schemas = schemas & {EPIGENETIC_SCHEMA, CALIBRATION_SCHEMA, PIGMENTATION_SCHEMA}
    if len(withdrawal_schemas) > 1 or (CALIBRATION_SCHEMA in schemas and schemas & {CLONAL_SCHEMA, SPATIAL_SCHEMA}):
        codes.append("distinct_withdrawal_semantics_not_comparable")
        reasons.append("Raw epigenetic state-shift retention, measured post-withdrawal functional durability, and raw pigment-pool persistence are three different semantics.")
    if CALIBRATION_SCHEMA in schemas and PIGMENTATION_SCHEMA in schemas:
        codes.append("measured_functional_durability_vs_cosmetic_pool_withdrawal")
    if EPIGENETIC_SCHEMA in schemas and PIGMENTATION_SCHEMA in schemas:
        codes.append("raw_epigenetic_withdrawal_vs_cosmetic_pool_withdrawal")
    directions = [left["native_comparison_direction"], right["native_comparison_direction"]]
    if directions[0] != directions[1]:
        codes.append("native_comparison_direction_difference")
        reasons.append("Native comparison directions differ; signs and baselines must not be aligned or averaged by this composer.")
    pair_json = json.dumps([left["source_id"], right["source_id"]], ensure_ascii=True, separators=(",", ":")).encode("utf-8")
    compatibility_id = f"compatibility:{hashlib.sha256(pair_json).hexdigest()}"
    return {
        "compatibility_id": compatibility_id,
        "source_ids": [left["source_id"], right["source_id"]],
        "source_refs": [_source_ref(left, "/schema_id"), _source_ref(right, "/schema_id")],
        "schema_ids": [left["schema_id"], right["schema_id"]],
        "model_or_analysis_kinds": [left_kind, right_kind],
        "scope_ids": [left["scope_id"], right["scope_id"]],
        "scope_ids_match": left["scope_id"] == right["scope_id"],
        "native_comparison_directions": directions,
        "status": "incompatible_for_numerical_composition",
        "numerical_pooling_authorized": False,
        "parameter_transfer_authorized": False,
        "biological_state_coupling_performed": False,
        "incompatibility_codes": sorted(set(codes)),
        "reasons": sorted(set(reasons)),
    }


def _id_gap_strings(requirement: Mapping[str, Any], missing: Mapping[str, list[str]], kinds: Sequence[str]) -> list[str]:
    labels = {
        "region_ids": "region_id", "locus_ids": "locus_id", "axis_ids": "axis_id",
        "feature_ids": "feature_id", "cell_type_ids": "cell_type_id", "perturbation_ids": "perturbation_id",
        "endpoint_ids": "endpoint_id", "outcome_ids": "outcome_id", "unit_ids": "unit_id", "assay_ids": "assay_id",
        "organ_ids": "organ_id", "analyte_ids": "analyte_id", "antigen_ids": "antigen_id", "matrix_ids": "matrix_id",
        "parent_ids": "parent_id", "mating_ids": "mating_id", "pregnancy_ids": "pregnancy_id",
        "birth_cohort_ids": "birth_cohort_id", "conceptus_ids": "conceptus_id", "offspring_ids": "offspring_id",
        "generation_ids": "generation_id", "support_episode_ids": "support_episode_id",
        "donor_ids": "donor_id", "founder_ids": "founder_id", "culture_ids": "culture_id",
        "assignment_cluster_ids": "assignment_cluster_id", "lineage_ids": "lineage_id",
        "clonal_cycle_ids": "clonal_cycle_id", "explant_ids": "explant_id", "propagule_ids": "propagule_id",
        "cross_ids": "cross_id", "seed_ids": "seed_id", "qc_ids": "qc_id",
    }
    return sorted({
        f"{labels.get(kind, kind[:-1])}:{identifier}"
        for kind in kinds
        for identifier in missing[kind]
        if identifier in requirement[kind]
    })


_NATIVE_MEASURED_IDENTIFIER_STATUSES = frozenset({
    "measured_declared",
    "measured_bound_declared",
    "measured_negative_declared",
    "measured_observed_zero_declared",
    "measured_adverse_present_declared",
    "measured_positive_declared",
    "measured_assessed_declared",
    "sufficient_for_research_parameterization",
})
_NATIVE_IDENTIFIER_BLOCKS = {
    "measured_context_only_ineligible_for_naive_rechallenge": (
        "blocked_insufficient", "native_persistent_context_only",
        "The matching native record is persistent context only and cannot substitute for eligible measured rechallenge evidence.",
    ),
    "measured_context_only": (
        "blocked_insufficient", "native_terminal_mirror_context_only",
        "The matching D5 terminal or post-discontinuation mirror is context only and cannot substitute for eligible measured evidence.",
    ),
    "not_assessed": ("blocked_missing", "native_identifier_not_assessed", "A requested native identifier is not_assessed or missing; it is not measured-complete evidence."),
    "missing": ("blocked_missing", "native_identifier_not_assessed", "A requested native identifier is not_assessed or missing; it is not measured-complete evidence."),
    "unevaluable": ("blocked_unevaluable", "native_identifier_unevaluable", "A requested native identifier is explicitly unevaluable; it is not measured-complete evidence."),
    "insufficient": ("blocked_insufficient", "native_identifier_insufficient", "A requested native identifier is insufficient; present but weak evidence is not complete."),
    "not_selected": ("blocked_insufficient", "native_identifier_not_selected", "A requested native occurrence is not_selected by the native domain allocation; unselected evidence cannot satisfy measured coverage."),
    "inferred_only": ("blocked_unevaluable", "native_identifier_inferred_only", "A requested native identifier is inferred_only; derived or model inference is not direct measured evidence."),
    "synthetic_declared": ("blocked_synthetic", "native_identifier_synthetic", "A requested native identifier is synthetic_declared; model or synthetic metadata cannot pass an empirical gate."),
    "synthetic_only": ("blocked_synthetic", "native_identifier_synthetic", "A requested native identifier is synthetic_only; model or synthetic metadata cannot pass an empirical gate."),
    "present_model_only": ("blocked_synthetic", "native_identifier_synthetic", "A requested native identifier is present_model_only; model or synthetic metadata cannot pass an empirical gate."),
    "measured_context_only_genomic_mirror": ("blocked_insufficient", "native_genomic_mirror_context_only", "The matching genomic D6 terminal or post-discontinuation mirror is context only and cannot substitute for eligible measured evidence."),
    "derived_only_declared": ("blocked_unevaluable", "native_identifier_derived_only", "A requested native identifier is derived_only_declared; derived inference cannot satisfy direct measured coverage."),
    "model_only_declared": ("blocked_synthetic", "native_identifier_model_only", "A requested native identifier is model_only_declared; model metadata cannot pass an empirical gate."),
    "qc_only_declared": ("blocked_insufficient", "native_identifier_qc_only", "A requested native identifier is qc_only_declared; QC-only metadata is not a measured observation."),
    "proxy_only_declared": ("blocked_unevaluable", "native_identifier_proxy_only", "A requested native identifier is proxy_only_declared; proxy evidence is not direct measured evidence."),
}


_NATIVE_COVERAGE_ELIGIBILITY_REASONS = {
    "endpoint_role_not_gate_required": "A requested endpoint has a proxy role, wrong-target/unselected D5 subgate role, or is not a role required by this native gate; its native measured status is preserved but cannot satisfy selected-domain measured coverage.",
    "endpoint_arm_not_gate_selected": "An endpoint occurrence is on an arm not selected by this domain evidence ledger; hazard or other unselected-arm observations cannot satisfy endpoint coverage.",
    "endpoint_unit_not_gate_selected": "An endpoint occurrence is on an independent unit not selected by this domain evidence ledger; unselected-unit observations cannot satisfy endpoint coverage.",
    "endpoint_assay_not_gate_eligible": "An endpoint occurrence uses an assay/QC not gate-eligible for this domain; it cannot satisfy measured endpoint coverage.",
    "endpoint_observation_not_measured": "An endpoint occurrence is not measured_declared; its native status is preserved but it cannot satisfy measured endpoint coverage.",
    "unit_or_arm_not_gate_selected": "A requested independent unit is observed only on arms not selected by this domain evidence ledger; its native measured status is preserved but cannot satisfy selected-domain measured coverage.",
    "assay_role_not_gate_required": "A requested assay has no direct native observation on a gate-required endpoint and selected arm; proxy, unselected-role, or unselected-arm measurements cannot satisfy measured coverage.",
    "assay_required_qc_not_passed": "A requested assay lacks a complete set of direct passing required native QC components.",
    "assay_qc_only_not_measurement": "A requested assay is QC-only/registered without a native measurement observation; its native QC status is preserved but coverage is not_assessed for measurement.",
    "assay_no_measurement_observation": "A requested assay has no native measurement observation; coverage is not_assessed for measurement.",
    "unit_no_gate_eligible_measured_observation": "A requested independent unit has no gate-eligible measured domain observation on a required direct endpoint, selected arm, and eligible assay/QC; unit provenance alone or zero measurements are not measured-complete coverage.",
    "region_role_not_gate_required": "A requested region occurrence has a proxy, other_measurement, or non-spatial/non-clone endpoint role rather than a direct D3 spatial/clone role; its native status is preserved but it cannot satisfy selected-domain region coverage.",
    "region_endpoint_not_gate_required": "A requested region occurrence is on an endpoint not required by this native gate.",
    "region_arm_not_gate_selected": "A requested region occurrence is on an arm not selected by this domain evidence ledger; hazard or other unselected arms cannot satisfy region coverage.",
    "region_observation_not_measured": "A requested region occurrence is not measured_declared; its native status is preserved but it cannot satisfy measured region coverage.",
    "region_assay_not_gate_eligible": "A requested region occurrence uses an assay/QC not gate-eligible for this domain; it cannot satisfy measured region coverage.",
    "region_measurement_not_gate_required": "A requested region occurrence uses a measurement kind not required by its native gate; it cannot satisfy measured region coverage.",
    "region_not_observed": "A requested region is inventoried but has no observed native occurrence; its coverage is not_assessed rather than measured-complete.",
    "exposure_occurrence_not_selected": "A requested organismal-exposure occurrence is not_selected by the native domain allocation; its native status and reasons are retained and cannot satisfy coverage.",
    "exposure_occurrence_not_assessed": "A requested organismal-exposure occurrence is not_assessed; missing evidence is not measured coverage.",
    "exposure_occurrence_not_measured": "A requested organismal-exposure occurrence is proxy, synthetic, inferred, insufficient, or otherwise not direct measured evidence; its native status and reasons are retained.",
    "exposure_analyte_not_observed": "A declared organismal-exposure analyte has no measured native occurrence in this domain; declaration is not measured coverage.",
    "exposure_matrix_not_observed": "A declared organismal-exposure matrix has no measured native occurrence in this domain; declaration is not measured coverage.",
    "immune_occurrence_not_selected": "A requested immune-pathology occurrence is outside the native domain allocation; its native status remains visible but cannot satisfy coverage.",
    "immune_occurrence_not_assessed": "A requested immune-pathology occurrence is not_assessed; missing evidence is not measured coverage.",
    "immune_occurrence_not_measured": "A requested immune-pathology occurrence is synthetic, inferred, proxy, QC-failing, or otherwise not direct measured evidence; its native status and reasons are retained.",
    "immune_antigen_id_not_observed": "A declared immune-pathology antigen has no native observation occurrence in this domain.",
    "immune_matrix_id_not_observed": "A declared immune-pathology matrix has no native observation occurrence in this domain.",
    "immune_cell_type_id_not_observed": "A declared immune-pathology cell type has no native observation occurrence in this domain.",
    "immune_endpoint_id_not_observed": "A declared immune-pathology endpoint requirement has no native observation occurrence in this domain.",
    "immune_outcome_id_not_observed": "A declared immune-pathology outcome has no native observation occurrence in this domain.",
    "immune_organ_id_not_observed": "A declared immune-pathology organ has no native observation occurrence in this domain.",
    "reproductive_requirement_time_not_gate_selected": "A measured-looking reproductive/developmental occurrence is absent from native requirement_time_accounting or is not selected for this domain gate; it cannot satisfy selected gate coverage.",
    "reproductive_occurrence_not_assessed": "A requested reproductive/developmental occurrence is not_assessed; missing evidence is not measured coverage.",
    "reproductive_occurrence_not_measured": "A requested reproductive/developmental occurrence is synthetic, inferred, proxy, QC-failing, unselected, or otherwise not direct measured evidence eligible in native requirement_time_accounting.",
    "reproductive_parent_id_not_observed": "An inventoried parent has no native observation occurrence in this domain.",
    "reproductive_mating_id_not_observed": "An inventoried mating has no native observation occurrence in this domain.",
    "reproductive_pregnancy_id_not_observed": "An inventoried pregnancy has no native observation occurrence in this domain.",
    "reproductive_birth_cohort_id_not_observed": "An inventoried birth cohort has no native observation occurrence in this domain.",
    "reproductive_conceptus_id_not_observed": "An inventoried conceptus has no native observation occurrence in this domain.",
    "reproductive_offspring_id_not_observed": "An inventoried offspring has no native observation occurrence in this domain.",
    "reproductive_generation_id_not_observed": "An inventoried generation has no native observation occurrence in this domain.",
    "reproductive_support_episode_id_not_observed": "An inventoried support episode has no native observation occurrence in this domain.",
    "reproductive_endpoint_id_not_observed": "An inventoried reproductive/developmental requirement endpoint has no native observation occurrence in this domain.",
    "reproductive_unit_id_not_observed": "An inventoried typed reproductive/developmental subject or D5 transition has no native observation occurrence; assignment, litter, and device clusters are not unit IDs.",
    "plant_requirement_time_not_gate_selected": "A plant occurrence is absent from native requirement_time_accounting or is not gate-selected; declarations, process definitions, ancestors, comparators, and other scopes cannot satisfy selected coverage.",
    "plant_occurrence_not_assessed": "A requested plant occurrence is not_assessed; missing evidence is not measured coverage or observed zero.",
    "plant_occurrence_not_measured": "A requested plant occurrence is synthetic, inferred, unresolved, bounded, QC-failing, unselected, or otherwise not direct measured evidence eligible in native requirement_time_accounting; its detection state remains distinct.",
    "plant_qc_only_not_measurement": "A requested plant QC record is not an observation assessment and cannot supply measured coverage; QC-only, failed, sibling, ancestor, or protocol QC never substitutes for measurement.",
    "plant_unit_id_not_observed": "An inventoried typed plant subject has no native observation occurrence in this domain; transitions and process definitions are not measured unit events.",
    "plant_donor_id_not_observed": "An inventoried donor has no native observation occurrence in this domain; founder, lineage, explant, or culture IDs cannot substitute for a donor.",
    "plant_founder_id_not_observed": "An inventoried founding line has no native observation occurrence in this domain; descendants or ancestors cannot substitute for the founder.",
    "plant_culture_id_not_observed": "An inventoried culture has no native observation occurrence in this domain; an explant or vessel is not a culture measurement.",
    "plant_assignment_cluster_id_not_observed": "An inventoried assignment cluster has no native observation occurrence in this domain; cluster membership alone is not measured coverage.",
    "plant_lineage_id_not_observed": "An inventoried progeny line has no native observation occurrence in this domain; founders, siblings, ancestors, and lineage links cannot substitute for the line.",
    "plant_generation_id_not_observed": "An inventoried sexual or apomictic generation index has no native observation occurrence in this domain; clonal cycles and source labels cannot substitute for it.",
    "plant_clonal_cycle_id_not_observed": "An inventoried clonal-cycle index has no native observation occurrence in this domain; sexual generations and apomictic cycles cannot substitute for it.",
    "plant_explant_id_not_observed": "An inventoried explant has no native observation occurrence in this domain; a culture is not an explant measurement.",
    "plant_propagule_id_not_observed": "An inventoried ramet/propagule has no native observation occurrence in this domain; another cycle or founding line cannot substitute for it.",
    "plant_cross_id_not_observed": "An inventoried cross has no native observation occurrence in this domain; seed lots and other crosses cannot substitute for it.",
    "plant_seed_id_not_observed": "An inventoried seed lot has no native observation occurrence in this domain; a cross or progeny line cannot substitute for the seed lot.",
    "plant_endpoint_id_not_observed": "An inventoried plant requirement endpoint has no native observation occurrence in this domain.",
}
_LONGEVITY_NOT_ASSESSED_COVERAGE_CODES = frozenset({
    "longevity_occurrence_not_assessed",
    "longevity_qc_only_not_measurement",
    *(f"longevity_{kind[:-1]}_not_observed" for kind in LONGEVITY_SELECTOR_KINDS),
})
_NATIVE_COVERAGE_ELIGIBILITY_REASONS.update({
    "longevity_occurrence_not_selected": "A longevity/aging occurrence is outside its native selected requirement/time, pathology, survival/risk, or terminal scope; another record or registry cannot substitute.",
    "longevity_occurrence_not_assessed": "A requested longevity/aging occurrence is not_assessed; missing evidence is not measured coverage or observed zero.",
    "longevity_occurrence_not_measured": "A requested longevity/aging occurrence is synthetic, inferred, unknown, conflicting, QC-failing, unselected, competing, or otherwise not eligible direct measured native evidence; its native state remains distinct.",
    "longevity_qc_only_not_measurement": "A requested longevity/aging QC record is not an observation, pathology, survival/risk, or terminal measurement occurrence and cannot supply measured coverage.",
    "longevity_unit_id_not_observed": "An inventoried independent organism has no native occurrence in this domain; another arm, stratum, site, phase, survivor, comparator, or source cannot substitute.",
    "longevity_source_aggregate_not_unit_complete": "A source aggregate is inventory only and cannot replace unit-complete survival distribution, terminal disposition, and conserved risk records.",
    **{
        f"longevity_{kind[:-1]}_not_observed": (
            f"An inventoried longevity/aging {kind[:-1]} has no native occurrence in this domain; independent registries, other occurrences, arms, strata, sites, challenges, phases, mirrors, survivors, comparators, and sources cannot be stitched into coverage."
        )
        for kind in LONGEVITY_SELECTOR_KINDS
        if kind not in {"unit_ids", "qc_ids"}
    },
})


_REGENERATIVE_NOT_ASSESSED_COVERAGE_CODES = frozenset({
    "regenerative_occurrence_not_assessed",
    "regenerative_qc_only_not_measurement",
    *(f"regenerative_{kind[:-1]}_not_observed" for kind in REGENERATIVE_SELECTOR_KINDS),
})
_NATIVE_COVERAGE_ELIGIBILITY_REASONS.update({
    "regenerative_occurrence_not_selected": "A regenerative-repair occurrence is outside its native selected requirement/time, analysis set, or domain scope; another record, registry, or source cannot substitute.",
    "regenerative_occurrence_not_assessed": "A requested regenerative-repair occurrence is not_assessed; missing evidence is not measured coverage or an observed zero.",
    "regenerative_occurrence_not_measured": "A requested regenerative-repair occurrence is synthetic, inferred, unknown, conflicting, QC-failing, unselected, analysis-incomplete, or otherwise not eligible direct measured native evidence; its native state remains distinct.",
    "regenerative_qc_only_not_measurement": "A requested regenerative-repair QC record is not an observation, adverse-outcome, or terminal-disposition measurement occurrence and cannot supply measured coverage.",
    "regenerative_unit_id_not_observed": "An inventoried independent organism has no native occurrence in this domain; another unit, wound, arm, stratum, cohort, time, terminal cohort, control, support, withdrawal/durability mirror, or source cannot substitute.",
    **{
        f"regenerative_{kind[:-1]}_not_observed": (
            f"An inventoried regenerative-repair {kind[:-1]} has no native occurrence in this domain; independent registries, other occurrences, units, wounds, arms, strata, cohorts, endpoints, modalities, batches, QC, references, times, terminal dispositions, supports, withdrawals, mirrors, and sources cannot be stitched into coverage."
        )
        for kind in REGENERATIVE_SELECTOR_KINDS
        if kind not in {"unit_ids", "qc_ids"}
    },
})


_COMBINATION_NOT_ASSESSED_COVERAGE_CODES = frozenset({
    "combination_occurrence_not_assessed",
    "combination_qc_only_not_measurement",
    *(f"combination_{kind[:-1]}_not_observed" for kind in COMBINATION_SELECTOR_KINDS),
})
_NATIVE_COVERAGE_ELIGIBILITY_REASONS.update({
    "combination_occurrence_not_selected": "A combination-interaction occurrence is outside its exact selected requirement/unit/time analysis set; another component, regimen, arm, unit, stratum, assay, QC record, mirror, or source cannot substitute.",
    "combination_occurrence_not_assessed": "A requested combination-interaction occurrence is not_assessed; missing evidence is not measured coverage or observed zero.",
    "combination_occurrence_not_measured": "A requested combination-interaction occurrence is synthetic, inferred, unknown, conflicting, QC-failing, unselected, or otherwise not direct measured eligible evidence.",
    "combination_persistent_context_only_not_eligible": "A persistent context-only rechallenge record remains occurrence-local and cannot replace eligible naive-rechallenge or other measured evidence.",
    "combination_mirror_context_only_not_eligible": "D5 terminal and post-discontinuation mirrors are context only and cannot substitute for eligible measured domain occurrences.",
    "combination_qc_only_not_measurement": "A combination-interaction QC record without a whole measured occurrence is inventory only and cannot supply measured coverage.",
    "combination_unit_id_not_observed": "An inventoried independent unit has no eligible native occurrence in this domain; another arm, regimen, component set, stratum, time, assay, mirror, or source cannot substitute.",
    **{
        f"combination_{kind[:-1]}_not_observed": (
            f"An inventoried combination-interaction {kind[:-1]} has no whole native occurrence in this domain; component members, exact A/B/AB/control component sets, registries, occurrences, arms, units, strata, times, assays, QC, mirrors, and sources cannot be stitched into coverage."
        )
        for kind in COMBINATION_SELECTOR_KINDS
        if kind not in {"unit_ids", "qc_ids"}
    },
})

_GENOMIC_NOT_ASSESSED_COVERAGE_CODES = frozenset({
    "genomic_occurrence_not_assessed",
    "genomic_qc_only_not_measurement",
    "genomic_assay_qc_only_not_measurement",
    "genomic_assay_no_measurement_observation",
    "genomic_unit_id_not_observed",
    *(f"genomic_{kind[:-1]}_not_observed" for kind in GENOMIC_SELECTOR_KINDS),
})
_DELIVERY_NOT_ASSESSED_COVERAGE_CODES = frozenset({
    "delivery_occurrence_not_assessed",
    "delivery_occurrence_not_selected",
    "delivery_occurrence_not_measured",
    "delivery_qc_only_not_measurement",
    "delivery_assay_qc_only_not_measurement",
    "delivery_assay_no_measurement_observation",
    "delivery_unit_id_not_observed",
    *(f"delivery_{kind[:-1]}_not_observed" for kind in DELIVERY_SELECTOR_KINDS),
})
_NATIVE_COVERAGE_ELIGIBILITY_REASONS.update({
    "delivery_occurrence_not_selected": "A requested delivery-cell coverage occurrence is outside its exact selected requirement/unit/time analysis set; another occurrence, registry, unit, arm, stratum, region, assay, time, comparator, persistence record, or source cannot substitute.",
    "delivery_occurrence_not_assessed": "A requested delivery-cell coverage occurrence is not_assessed; missing evidence is not measured coverage or observed zero.",
    "delivery_occurrence_not_measured": "A requested delivery-cell coverage occurrence is synthetic, derived, model, proxy, QC-only, inferred, insufficient, or otherwise not direct measured evidence; its native status remains visible but cannot satisfy measured coverage.",
    "delivery_qc_only_not_measurement": "A requested delivery-cell coverage QC record is not a native measurement observation; QC-only metadata cannot substitute for measured coverage.",
    "delivery_assay_qc_only_not_measurement": "A requested delivery-cell coverage assay has QC records but no native measurement observation; QC-only metadata cannot substitute for measured coverage.",
    "delivery_assay_no_measurement_observation": "A requested delivery-cell coverage assay has no native measurement observation; coverage is not_assessed for measurement.",
    "delivery_unit_id_not_observed": "A requested delivery-cell coverage independent unit has no native observation occurrence in this domain; allocation or cluster metadata alone is not measured coverage.",
    **{
        f"delivery_{kind[:-1]}_not_observed": (
            f"A declared delivery-cell coverage {kind[:-1]} identifier has no native observation occurrence in this domain; "
            "declaration or registry backfill is not measured coverage."
        )
        for kind in DELIVERY_SELECTOR_KINDS
    },
})
_NATIVE_COVERAGE_ELIGIBILITY_REASONS.update({
    "genomic_occurrence_not_selected": "A requested genomic-instability/oncogenic occurrence is outside its exact selected requirement/unit/time analysis set; another occurrence, registry, unit, arm, stratum, tissue, assay, time, clone, lesion, pathology, terminal, mirror, or source cannot substitute.",
    "genomic_occurrence_not_assessed": "A requested genomic-instability/oncogenic occurrence is not_assessed; missing evidence is not measured coverage or observed zero.",
    "genomic_occurrence_not_measured": "A requested genomic-instability/oncogenic occurrence is synthetic, derived, model, proxy, QC-only, inferred, unknown, conflicting, unevaluable, unselected, or otherwise not direct measured eligible evidence.",
    "genomic_mirror_context_only_not_eligible": "D6 terminal and post-discontinuation mirrors are occurrence-local context only and never eligible measured coverage.",
    "genomic_qc_only_not_measurement": "A requested genomic-instability QC record without a whole measured occurrence is inventory only and cannot supply measured coverage.",
    "genomic_assay_qc_only_not_measurement": "A requested genomic-instability assay has QC records but no native measurement observation; QC-only is not measurement.",
    "genomic_assay_no_measurement_observation": "A requested genomic-instability assay has no native measurement observation; assay registration is not measurement.",
    "genomic_unit_id_not_observed": "An inventoried genomic-instability unit has no eligible native occurrence in this domain; arm, stratum, site, assignment, tissue, assay, time, clone, lesion, pathology, terminal, mirror, or source context cannot substitute.",
    **{
        f"genomic_{kind[:-1]}_not_observed": (
            f"An inventoried genomic-instability/oncogenic {kind[:-1]} has no whole native occurrence in this domain; source, model, design, species, population, exposure, arm, role, control, stratum, cohort, site, assignment, unit, tissue, organ, requirement, assay, QC, observation, time, clone, lineage, lesion, pathology, terminal, mirror, and other records cannot be stitched into coverage."
        )
        for kind in GENOMIC_SELECTOR_KINDS
        if kind not in {"unit_ids", "qc_ids", "assay_ids"}
    },
})



def _coverage_eligibility_fields(
    native_status: str,
    eligible: bool,
    codes: Sequence[str],
    coverage_status: str,
) -> dict[str, Any]:
    return {
        "native_empirical_status": native_status,
        "coverage_eligible": bool(eligible),
        "coverage_status": coverage_status,
        "coverage_ineligibility_codes": sorted(set(codes)),
    }


def _native_coverage_eligibility_blocks(items: Sequence[Mapping[str, Any]]) -> list[tuple[str, str, str]]:
    """Return fail-closed blocks for requested IDs that are ineligible for gate coverage."""
    groups: dict[tuple[str, str], list[Mapping[str, Any]]] = {}
    for item in items:
        groups.setdefault((item["id_kind"], item["id"]), []).append(item)
    blocks: dict[str, tuple[str, str, str]] = {}
    for (_id_kind, _identifier), entries in groups.items():
        if any(
            item.get("coverage_eligible") is True
            and item["status"] in _NATIVE_MEASURED_IDENTIFIER_STATUSES
            for item in entries
        ):
            continue
        codes = sorted({
            code
            for item in entries
            for code in item.get("coverage_ineligibility_codes", ())
        })
        for code in codes:
            reason = _NATIVE_COVERAGE_ELIGIBILITY_REASONS.get(
                code, f"Requested native identifier is coverage-ineligible: {code}."
            )
            blocks[code] = ("blocked_insufficient", code, reason)
    return sorted(blocks.values(), key=lambda block: (STATUS_PRECEDENCE[block[0]], block[1]))


def _native_identifier_blocks(
    items: Sequence[Mapping[str, Any]], *, eligible_over_context: bool = False,
) -> list[tuple[str, str, str]]:
    """Return fail-closed blocks without letting context-only mirrors poison an eligible occurrence."""
    blocks: dict[str, tuple[str, str, str]] = {}
    eligible_ids = {
        (item["id_kind"], item["id"])
        for item in items
        if eligible_over_context
        and item.get("coverage_eligible") is True
        and item.get("native_empirical_status") in _NATIVE_MEASURED_IDENTIFIER_STATUSES
    }
    for item in items:
        native_status = item["status"]
        if native_status in _NATIVE_MEASURED_IDENTIFIER_STATUSES:
            continue
        if eligible_over_context and (item["id_kind"], item["id"]) in eligible_ids:
            continue
        block = _NATIVE_IDENTIFIER_BLOCKS.get(native_status)
        if block is None:
            block = (
                "blocked_unevaluable",
                "native_identifier_status_not_measured",
                f"Requested native identifier status {native_status!r} is not an accepted measured status.",
            )
        blocks[block[1]] = block
    return sorted(blocks.values(), key=lambda block: (STATUS_PRECEDENCE[block[0]], block[1]))


def _analyze_coverage_for_requirement(
    claim: Mapping[str, Any],
    requirement: Mapping[str, Any],
    requirement_id: str,
    sources: list[dict[str, Any]],
    immune_work: dict[str, int],
    reproductive_work: dict[str, int],
    plant_work: dict[str, int] | None = None,
    longevity_work: dict[str, int] | None = None,
    regenerative_work: dict[str, int] | None = None,
    combination_work: dict[str, int] | None = None,
    genomic_work: dict[str, int] | None = None,
    delivery_work: dict[str, int] | None = None,
    *,
    lightweight: bool = False,
    context_size_cache: dict[int, int] | None = None,
    status_account: dict[str, int] | None = None,
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    has_reproductive_selectors = requirement["domain"] in REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_DOMAINS.values()
    has_plant_selectors = requirement["domain"] in PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_DOMAINS.values()
    has_longevity_selectors = requirement["domain"] in LONGEVITY_AGING_EMPIRICAL_DOMAINS.values()
    has_regenerative_selectors = requirement["domain"] in REGENERATIVE_REPAIR_EMPIRICAL_DOMAINS.values()
    has_combination_selectors = requirement["domain"] in COMBINATION_INTERACTION_EMPIRICAL_DOMAINS.values()
    has_genomic_selectors = requirement["domain"] in GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_DOMAINS.values()
    has_delivery_selectors = requirement["domain"] in DELIVERY_CELL_COVERAGE_EMPIRICAL_DOMAINS.values()
    if plant_work is None:
        plant_work = {"selector_occurrences": 0, "selector_gap_work": 0}
    if longevity_work is None:
        longevity_work = {"selector_occurrences": 0, "selector_gap_work": 0}
    if regenerative_work is None:
        regenerative_work = {"selector_occurrences": 0, "selector_gap_work": 0}
    if combination_work is None:
        combination_work = {"selector_occurrences": 0, "selector_gap_work": 0}
    if genomic_work is None:
        genomic_work = {"selector_occurrences": 0, "selector_gap_work": 0}
    if delivery_work is None:
        delivery_work = {"selector_occurrences": 0, "selector_gap_work": 0}
    if context_size_cache is None:
        context_size_cache = {}
    if status_account is None:
        status_account = {"bytes": 0, "count": 0}
    if has_reproductive_selectors and MAX_REPRODUCTIVE_SELECTOR_OCCURRENCES < 1:
        raise ValueError(f"reproductive/developmental selector occurrence work exceeds {MAX_REPRODUCTIVE_SELECTOR_OCCURRENCES}")
    if has_reproductive_selectors and MAX_REPRODUCTIVE_SELECTOR_GAP_WORK < 1:
        raise ValueError(f"reproductive/developmental selector/gap work exceeds {MAX_REPRODUCTIVE_SELECTOR_GAP_WORK}")
    if has_delivery_selectors and _schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'selector_occurrences') < 1:
        raise ValueError(f"delivery-coverage selector occurrence work exceeds {_schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'selector_occurrences')}")
    if has_delivery_selectors and _schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'selector_gap_work') < 1:
        raise ValueError(f"delivery-coverage selector/gap work exceeds {_schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'selector_gap_work')}")
    domain_matches = []
    for source in sources:
        for domain in source["native_domains"]:
            if domain["domain"] == requirement["domain"]:
                domain_matches.append((source, domain))
    candidates = [item for item in domain_matches if item[0]["scope_id"] == requirement["scope_id"]]
    mismatches = [item for item in domain_matches if item[0]["scope_id"] != requirement["scope_id"]]
    id_kinds = tuple(dict.fromkeys(
        kind
        for kind in (
            "region_ids", "locus_ids", "axis_ids", "feature_ids", "cell_type_ids", "perturbation_ids",
            "endpoint_ids", "outcome_ids", "unit_ids", "assay_ids", "organ_ids",
            "analyte_ids", "antigen_ids", "matrix_ids", "parent_ids", "mating_ids",
            "pregnancy_ids", "birth_cohort_ids", "conceptus_ids", "offspring_ids",
            "generation_ids", "support_episode_ids", "donor_ids", "founder_ids", "culture_ids",
            "assignment_cluster_ids", "lineage_ids", "clonal_cycle_ids", "explant_ids", "propagule_ids",
            "cross_ids", "seed_ids", "qc_ids",
            *(kind for kind in LONGEVITY_SELECTOR_KINDS if kind not in {"unit_ids", "assay_ids", "organ_ids", "qc_ids"}),
            *(kind for kind in REGENERATIVE_SELECTOR_KINDS if kind not in {"unit_ids", "assay_ids", "organ_ids", "qc_ids"}),
            *(kind for kind in COMBINATION_SELECTOR_KINDS if kind not in {"unit_ids", "assay_ids", "qc_ids", "matrix_ids"}),
            *(kind for kind in GENOMIC_SELECTOR_KINDS if kind not in {"unit_ids", "assay_ids", "organ_ids", "qc_ids", "matrix_ids", "region_ids", "locus_ids"}),
            *(kind for kind in DELIVERY_SELECTOR_KINDS if kind not in {"unit_ids", "assay_ids", "qc_ids", "matrix_ids", "region_ids", "locus_ids", "compartment_ids"}),
        )
        if kind in requirement
    ))
    scan_id_kinds = tuple(
        kind for kind in REPRODUCTIVE_SELECTOR_KINDS if requirement[kind]
    ) if has_reproductive_selectors else tuple(
        kind for kind in PLANT_SELECTOR_KINDS if requirement[kind]
    ) if has_plant_selectors else tuple(
        kind for kind in LONGEVITY_SELECTOR_KINDS if requirement[kind]
    ) if has_longevity_selectors else tuple(
        kind for kind in REGENERATIVE_SELECTOR_KINDS if requirement[kind]
    ) if has_regenerative_selectors else tuple(
        kind for kind in COMBINATION_SELECTOR_KINDS if requirement[kind]
    ) if has_combination_selectors else tuple(
        kind for kind in GENOMIC_SELECTOR_KINDS if requirement[kind]
    ) if has_genomic_selectors else tuple(
        kind for kind in DELIVERY_SELECTOR_KINDS if requirement[kind]
    ) if has_delivery_selectors else id_kinds
    selected_kind_count = len(scan_id_kinds) if has_reproductive_selectors else 0
    if selected_kind_count:
        occurrences_per_kind = sum(domain["native_selector_occurrence_count"] for _, domain in candidates)
        status_work = sum(domain["native_selector_status_count"] for _, domain in candidates)
        occurrence_work = selected_kind_count * occurrences_per_kind
        gap_work = selected_kind_count * (status_work + occurrences_per_kind)
        if reproductive_work["selector_occurrences"] + occurrence_work > MAX_REPRODUCTIVE_SELECTOR_OCCURRENCES:
            raise ValueError(f"reproductive/developmental selector occurrence work exceeds {MAX_REPRODUCTIVE_SELECTOR_OCCURRENCES}")
        if reproductive_work["selector_gap_work"] + gap_work > MAX_REPRODUCTIVE_SELECTOR_GAP_WORK:
            raise ValueError(f"reproductive/developmental selector/gap work exceeds {MAX_REPRODUCTIVE_SELECTOR_GAP_WORK}")
        reproductive_work["selector_occurrences"] += occurrence_work
        reproductive_work["selector_gap_work"] += gap_work
    if has_plant_selectors and scan_id_kinds:
        selected_kind_count = len(scan_id_kinds)
        occurrences_per_kind = sum(domain["native_selector_occurrence_count"] for _, domain in candidates)
        status_work = sum(domain["native_selector_status_count"] for _, domain in candidates)
        inventory_work = sum(
            len(domain["identifier_inventory"][kind])
            for _, domain in candidates
            for kind in scan_id_kinds
        )
        requested_id_work = sum(len(requirement[kind]) for kind in scan_id_kinds)
        occurrence_work = selected_kind_count * occurrences_per_kind
        gap_work = selected_kind_count * (status_work + occurrences_per_kind + inventory_work) + requested_id_work
        if plant_work["selector_occurrences"] + occurrence_work > MAX_PLANT_SELECTOR_OCCURRENCES:
            raise ValueError(f"plant regeneration/generational selector occurrence work exceeds {MAX_PLANT_SELECTOR_OCCURRENCES}")
        if plant_work["selector_gap_work"] + gap_work > MAX_PLANT_SELECTOR_GAP_WORK:
            raise ValueError(f"plant regeneration/generational selector/gap work exceeds {MAX_PLANT_SELECTOR_GAP_WORK}")
        plant_work["selector_occurrences"] += occurrence_work
        plant_work["selector_gap_work"] += gap_work
    if has_longevity_selectors and scan_id_kinds:
        selected_kind_count = len(scan_id_kinds)
        occurrences_per_kind = sum(domain["native_selector_occurrence_count"] for _, domain in candidates)
        status_work = sum(domain["native_selector_status_count"] for _, domain in candidates)
        inventory_work = sum(
            len(domain["identifier_inventory"][kind])
            for _, domain in candidates
            for kind in scan_id_kinds
        )
        requested_id_work = sum(len(requirement[kind]) for kind in scan_id_kinds)
        occurrence_work = selected_kind_count * occurrences_per_kind
        gap_work = selected_kind_count * (status_work + occurrences_per_kind + inventory_work) + requested_id_work
        if longevity_work["selector_occurrences"] + occurrence_work > _schema_limit_value(_LONGEVITY_SCHEMA_CONFIG, 'selector_occurrences'):
            raise ValueError(f"longevity/aging selector occurrence work exceeds {_schema_limit_value(_LONGEVITY_SCHEMA_CONFIG, 'selector_occurrences')}")
        if longevity_work["selector_gap_work"] + gap_work > _schema_limit_value(_LONGEVITY_SCHEMA_CONFIG, 'selector_gap_work'):
            raise ValueError(f"longevity/aging selector/gap work exceeds {_schema_limit_value(_LONGEVITY_SCHEMA_CONFIG, 'selector_gap_work')}")
        longevity_work["selector_occurrences"] += occurrence_work
        longevity_work["selector_gap_work"] += gap_work
    if has_regenerative_selectors and scan_id_kinds:
        selected_kind_count = len(scan_id_kinds)
        occurrences_per_kind = sum(domain["native_selector_occurrence_count"] for _, domain in candidates)
        status_work = sum(domain["native_selector_status_count"] for _, domain in candidates)
        inventory_work = sum(
            len(domain["identifier_inventory"][kind])
            for _, domain in candidates
            for kind in scan_id_kinds
        )
        requested_id_work = sum(len(requirement[kind]) for kind in scan_id_kinds)
        occurrence_work = selected_kind_count * occurrences_per_kind
        gap_work = selected_kind_count * (status_work + occurrences_per_kind + inventory_work) + requested_id_work
        if regenerative_work["selector_occurrences"] + occurrence_work > _schema_limit_value(_REGENERATIVE_SCHEMA_CONFIG, 'selector_occurrences'):
            raise ValueError(f"regenerative-repair selector occurrence work exceeds {_schema_limit_value(_REGENERATIVE_SCHEMA_CONFIG, 'selector_occurrences')}")
        if regenerative_work["selector_gap_work"] + gap_work > _schema_limit_value(_REGENERATIVE_SCHEMA_CONFIG, 'selector_gap_work'):
            raise ValueError(f"regenerative-repair selector/gap work exceeds {_schema_limit_value(_REGENERATIVE_SCHEMA_CONFIG, 'selector_gap_work')}")
        regenerative_work["selector_occurrences"] += occurrence_work
        regenerative_work["selector_gap_work"] += gap_work
    if has_combination_selectors and scan_id_kinds:
        selected_kind_count = len(scan_id_kinds)
        occurrences_per_kind = sum(domain["native_selector_occurrence_count"] for _, domain in candidates)
        status_work = sum(domain["native_selector_status_count"] for _, domain in candidates)
        inventory_work = sum(
            len(domain["identifier_inventory"][kind])
            for _, domain in candidates
            for kind in scan_id_kinds
        )
        requested_id_work = sum(len(requirement[kind]) for kind in scan_id_kinds)
        occurrence_work = selected_kind_count * occurrences_per_kind
        gap_work = selected_kind_count * (status_work + occurrences_per_kind + inventory_work) + requested_id_work
        if combination_work["selector_occurrences"] + occurrence_work > _schema_limit_value(_COMBINATION_SCHEMA_CONFIG, 'selector_occurrences'):
            raise ValueError(f"combination-interaction selector occurrence work exceeds {_schema_limit_value(_COMBINATION_SCHEMA_CONFIG, 'selector_occurrences')}")
        if combination_work["selector_gap_work"] + gap_work > _schema_limit_value(_COMBINATION_SCHEMA_CONFIG, 'selector_gap_work'):
            raise ValueError(f"combination-interaction selector/gap work exceeds {_schema_limit_value(_COMBINATION_SCHEMA_CONFIG, 'selector_gap_work')}")
        combination_work["selector_occurrences"] += occurrence_work
        combination_work["selector_gap_work"] += gap_work
    if has_genomic_selectors and scan_id_kinds:
        selected_kind_count = len(scan_id_kinds)
        occurrences_per_kind = sum(domain["native_selector_occurrence_count"] for _, domain in candidates)
        status_work = sum(domain["native_selector_status_count"] for _, domain in candidates)
        inventory_work = sum(
            len(domain["identifier_inventory"][kind])
            for _, domain in candidates
            for kind in scan_id_kinds
        )
        requested_id_work = sum(len(requirement[kind]) for kind in scan_id_kinds)
        occurrence_work = selected_kind_count * occurrences_per_kind
        gap_work = selected_kind_count * (status_work + occurrences_per_kind + inventory_work) + requested_id_work
        if genomic_work["selector_occurrences"] + occurrence_work > _schema_limit_value(_GENOMIC_SCHEMA_CONFIG, 'selector_occurrences'):
            raise ValueError(f"genomic-instability selector occurrence work exceeds {_schema_limit_value(_GENOMIC_SCHEMA_CONFIG, 'selector_occurrences')}")
        if genomic_work["selector_gap_work"] + gap_work > _schema_limit_value(_GENOMIC_SCHEMA_CONFIG, 'selector_gap_work'):
            raise ValueError(f"genomic-instability selector/gap work exceeds {_schema_limit_value(_GENOMIC_SCHEMA_CONFIG, 'selector_gap_work')}")
        genomic_work["selector_occurrences"] += occurrence_work
        genomic_work["selector_gap_work"] += gap_work
    if has_delivery_selectors and scan_id_kinds:
        selected_kind_count = len(scan_id_kinds)
        occurrences_per_kind = sum(domain["native_selector_occurrence_count"] for _, domain in candidates)
        status_work = sum(domain["native_selector_status_count"] for _, domain in candidates)
        inventory_work = sum(
            len(domain["identifier_inventory"][kind])
            for _, domain in candidates
            for kind in scan_id_kinds
        )
        requested_id_work = sum(len(requirement[kind]) for kind in scan_id_kinds)
        occurrence_work = selected_kind_count * occurrences_per_kind
        gap_work = selected_kind_count * (status_work + occurrences_per_kind + inventory_work) + requested_id_work
        if delivery_work["selector_occurrences"] + occurrence_work > _schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'selector_occurrences'):
            raise ValueError(f"delivery-coverage selector occurrence work exceeds {_schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'selector_occurrences')}")
        if delivery_work["selector_gap_work"] + gap_work > _schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'selector_gap_work'):
            raise ValueError(f"delivery-coverage selector/gap work exceeds {_schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'selector_gap_work')}")
        delivery_work["selector_occurrences"] += occurrence_work
        delivery_work["selector_gap_work"] += gap_work
    missing = {kind: [] for kind in id_kinds}
    for kind in scan_id_kinds:
        available = set().union(*(set(domain["identifier_inventory"][kind]) for _, domain in candidates)) if candidates else set()
        missing[kind] = sorted(set(requirement[kind]) - available)
    gap_ids = _id_gap_strings(requirement, missing, scan_id_kinds)
    refs = [_domain_ref(source, domain) for source, domain in candidates]
    declarations = [_native_declaration(source, domain) for source, domain in candidates]
    refs.sort(key=lambda item: item["source_id"])
    declarations.sort(key=lambda item: item["source_ref"]["source_id"])
    native_statuses = sorted({domain["evidence_status"] for _, domain in candidates})
    relevant_id_statuses = []

    def account_and_append_status(
        expanded: dict[str, Any],
        singular: str,
        identifier: str,
        item: Mapping[str, Any],
        context_value: Mapping[str, Any] | None,
        *,
        with_context: bool = False,
    ) -> None:
        if lightweight:
            if with_context and context_value is not None:
                cache_key = id(context_value)
                context_size = context_size_cache.get(cache_key)
                if context_size is None:
                    context_size = _strict_json_serialized_size(
                        context_value, 5, _canonical_regenerative_number,
                    )
                    context_size_cache[cache_key] = context_size
                expanded_without_context = {
                    key: value for key, value in expanded.items()
                    if key != "native_occurrence_context"
                }
                expanded_without_context["native_occurrence_context"] = None
                size = (
                    _strict_json_serialized_size(
                        expanded_without_context, 4, _canonical_regenerative_number,
                    ) - 4 + context_size
                )
            else:
                size = _strict_json_serialized_size(
                    expanded, 4, _canonical_regenerative_number,
                )
            status_account["bytes"] += size
            status_account["count"] += 1
        relevant_id_statuses.append(expanded)

    for source, domain in candidates:
        for kind in scan_id_kinds:
            singular = kind[:-1]
            requested = set(requirement[kind])
            if not requested:
                continue
            if has_regenerative_selectors and kind in REGENERATIVE_SOURCE_LEVEL_SELECTOR_KINDS:
                available = set(domain.get("identifier_inventory", {}).get(kind, ()))
                matched_global_ids = sorted(requested & available)
                if matched_global_ids:
                    pointer_map = domain.get("native_identifier_pointers", {}).get(kind, {})
                    for item in domain["native_identifier_statuses"]:
                        if "native_identifier_ids" not in item:
                            continue
                        existing_ids = set(item["native_identifier_ids"].get(kind, ()))
                        occurrence_overrides = item.get("native_identifier_pointer_overrides", {}).get(kind, {})
                        context_value = item.get("native_occurrence_context")
                        for identifier in matched_global_ids:
                            if identifier in existing_ids:
                                continue
                            expanded = {
                                key: (value if lightweight else copy.deepcopy(value))
                                for key, value in item.items()
                                if key not in {
                                    "id_kind", "id", "native_identifier_ids",
                                    "native_identifier_pointer_overrides",
                                    "native_identifier_status_count", "native_occurrence_context",
                                }
                            }
                            expanded.update({
                                "id_kind": singular,
                                "id": identifier,
                                "json_pointer": occurrence_overrides.get(
                                    identifier, pointer_map.get(identifier, item.get("json_pointer")),
                                ),
                                "source_id": source["source_id"],
                                "sha256": source["sha256"],
                            })
                            if context_value is not None:
                                expanded["native_occurrence_context_pointer"] = context_value.get("native_occurrence_pointer")
                            account_and_append_status(
                                expanded, singular, identifier, item, context_value,
                            )
            for item in domain["native_identifier_statuses"]:
                if "native_identifier_ids" in item:
                    identifier_ids = item["native_identifier_ids"].get(kind)
                    if not identifier_ids:
                        continue
                    pointer_map = domain.get("native_identifier_pointers", {}).get(kind, {})
                    for identifier in sorted(requested & set(identifier_ids)):
                        expanded = {
                            key: (value if lightweight else copy.deepcopy(value))
                            for key, value in item.items()
                            if key not in {
                                "id_kind", "id", "native_identifier_ids",
                                "native_identifier_pointer_overrides",
                                "native_identifier_status_count", "native_occurrence_context",
                            }
                        }
                        override_map = item.get("native_identifier_pointer_overrides", {}).get(kind, {})
                        expanded.update({
                            "id_kind": singular,
                            "id": identifier,
                            "json_pointer": override_map.get(
                                identifier, pointer_map.get(identifier, item.get("json_pointer")),
                            ),
                            "source_id": source["source_id"],
                            "sha256": source["sha256"],
                        })
                        context_value = item.get("native_occurrence_context")
                        if singular == "unit_id" and context_value is not None:
                            expanded["native_occurrence_context"] = (
                                None if lightweight else copy.deepcopy(context_value)
                            )
                            expanded.pop("native_occurrence_context_pointer", None)
                        elif context_value is not None:
                            expanded["native_occurrence_context_pointer"] = context_value.get("native_occurrence_pointer")
                        account_and_append_status(
                            expanded, singular, identifier, item, context_value,
                            with_context=singular == "unit_id",
                        )
                elif item["id_kind"] == singular and item["id"] in requested:
                    expanded_backfill = {
                        **(item if lightweight else copy.deepcopy(item)),
                        "source_id": source["source_id"],
                        "sha256": source["sha256"],
                    }
                    account_and_append_status(
                        expanded_backfill, singular, item["id"], item, None,
                    )
    has_exposure_selectors = requirement["domain"] in ORGANISMAL_EXPOSURE_EMPIRICAL_DOMAINS.values()
    has_immune_selectors = requirement["domain"] in IMMUNE_PATHOLOGY_EMPIRICAL_DOMAINS.values()
    genomic_joint_kinds = (
        tuple(
            kind for kind in GENOMIC_SELECTOR_KINDS
            if kind not in {"unit_ids", "assay_ids", "organ_ids", "qc_ids", "matrix_ids"}
        )
        if has_genomic_selectors else ()
    )
    delivery_joint_kinds = (
        tuple(
            kind for kind in DELIVERY_SELECTOR_KINDS
            if kind not in {"unit_ids", "assay_ids", "qc_ids", "matrix_ids"}
        )
        if has_delivery_selectors else ()
    )
    joint_selector_kinds = tuple(dict.fromkeys(
        kind
        for kind in (
            "analyte_ids", "antigen_ids", "matrix_ids", "cell_type_ids", "endpoint_ids",
            "outcome_ids", "organ_ids", "unit_ids", "assay_ids", "parent_ids", "mating_ids",
            "pregnancy_ids", "birth_cohort_ids", "conceptus_ids", "offspring_ids",
            "generation_ids", "support_episode_ids", "donor_ids", "founder_ids", "culture_ids",
            "assignment_cluster_ids", "lineage_ids", "clonal_cycle_ids", "explant_ids", "propagule_ids",
            "cross_ids", "seed_ids", "qc_ids",
            *(kind for kind in LONGEVITY_SELECTOR_KINDS if kind not in {"unit_ids", "assay_ids", "organ_ids", "qc_ids"}),
            *(kind for kind in REGENERATIVE_SELECTOR_KINDS if kind not in {"unit_ids", "assay_ids", "organ_ids", "qc_ids"}),
            *(kind for kind in COMBINATION_SELECTOR_KINDS if kind not in {"unit_ids", "assay_ids", "qc_ids", "matrix_ids"}),
            *genomic_joint_kinds,
            *delivery_joint_kinds,
        )
        if kind in requirement
    ))
    has_joint_selectors = (
        has_exposure_selectors or has_immune_selectors or has_reproductive_selectors
        or has_plant_selectors or has_longevity_selectors or has_regenerative_selectors
        or has_combination_selectors or has_genomic_selectors or has_delivery_selectors
    ) and any(requirement[kind] for kind in joint_selector_kinds)
    joint_occurrence_gap_ids: list[str] = []
    if has_joint_selectors:
        occurrence_groups: dict[tuple[str, str], list[dict[str, Any]]] = {}
        registry_backfills = []
        for item in relevant_id_statuses:
            if (has_plant_selectors or has_longevity_selectors or has_regenerative_selectors or has_combination_selectors or has_genomic_selectors or has_delivery_selectors) and item.get("occurrence_origin") == "native_registry_backfill":
                registry_backfills.append(item)
                continue
            if has_plant_selectors:
                occurrence_identity = item.get("native_observation_id")
            elif has_longevity_selectors or has_regenerative_selectors or has_combination_selectors or has_genomic_selectors or has_delivery_selectors:
                occurrence_identity = item.get("native_occurrence_id")
            else:
                occurrence_identity = item["json_pointer"]
            occurrence_groups.setdefault((item["source_id"], occurrence_identity), []).append(item)
        if has_immune_selectors:
            occurrence_work = len(occurrence_groups)
            gap_work = len(relevant_id_statuses) + occurrence_work * sum(
                bool(requirement[kind]) for kind in joint_selector_kinds
            )
            if immune_work["selector_occurrences"] + occurrence_work > MAX_IMMUNE_SELECTOR_OCCURRENCES:
                raise ValueError(f"immune-pathology selector occurrence work exceeds {MAX_IMMUNE_SELECTOR_OCCURRENCES}")
            if immune_work["selector_gap_work"] + gap_work > MAX_IMMUNE_GAP_WORK:
                raise ValueError(f"immune-pathology selector/gap work exceeds {MAX_IMMUNE_GAP_WORK}")
            immune_work["selector_occurrences"] += occurrence_work
            immune_work["selector_gap_work"] += gap_work
        filtered_id_statuses = []
        for entries in occurrence_groups.values():
            if has_combination_selectors or has_genomic_selectors or has_delivery_selectors:
                complete_occurrence = all(
                    not requirement[kind]
                    or set(requirement[kind]) <= {
                        item["id"] for item in entries if item["id_kind"] == kind[:-1]
                    }
                    for kind in joint_selector_kinds
                )
                if has_combination_selectors and any(requirement[kind] for kind in ("requirement_ids", "role_ids")) and any(
                    item.get("native_scheduled_coverage_eligible") is not True for item in entries
                ):
                    complete_occurrence = False
            else:
                complete_occurrence = all(
                    not requirement[kind]
                    or any(item["id_kind"] == kind[:-1] and item["id"] in requirement[kind] for item in entries)
                    for kind in joint_selector_kinds
                )
            if complete_occurrence:
                filtered_id_statuses.extend(entries)
        joint_missing = {
            kind: sorted(
                set(requirement[kind]) - {
                    item["id"] for item in filtered_id_statuses if item["id_kind"] == kind[:-1]
                }
            )
            for kind in joint_selector_kinds
        }
        joint_occurrence_gap_ids = _id_gap_strings(requirement, joint_missing, joint_selector_kinds)
        relevant_id_statuses = (
            filtered_id_statuses + registry_backfills
            if has_plant_selectors or has_longevity_selectors or has_regenerative_selectors or has_combination_selectors or has_genomic_selectors or has_delivery_selectors
            else filtered_id_statuses
        )
    if "region_ids" in requirement and any(
        source["schema_id"] == PIGMENTATION_EMPIRICAL_SCHEMA
        for source, _domain in candidates
    ):
        observed_region_ids = {
            item["id"] for item in relevant_id_statuses if item["id_kind"] == "region_id"
        }
        for source, _domain in sorted(candidates, key=lambda pair: pair[0]["source_id"]):
            for region_id in requirement["region_ids"]:
                if region_id in observed_region_ids:
                    continue
                relevant_id_statuses.append({
                    "id_kind": "region_id",
                    "id": region_id,
                    "status": "not_assessed",
                    "record_kind": "not_observed",
                    "json_pointer": "/requested/region_ids",
                    "source_id": source["source_id"],
                    "sha256": source["sha256"],
                    **_coverage_eligibility_fields(
                        "not_assessed",
                        False,
                        ["region_not_observed"],
                        "not_assessed",
                    ),
                })
    relevant_id_statuses.sort(key=lambda item: (item["source_id"], item["id_kind"], item["id"], item["json_pointer"]))
    identifier_blocks = _native_identifier_blocks(
        relevant_id_statuses, eligible_over_context=has_combination_selectors or has_genomic_selectors or has_delivery_selectors,
    )
    coverage_eligibility_blocks = _native_coverage_eligibility_blocks(relevant_id_statuses)
    blocking_codes: list[str] = [block[1] for block in identifier_blocks + coverage_eligibility_blocks]
    blocking_reasons: list[str] = [block[2] for block in identifier_blocks + coverage_eligibility_blocks]
    if joint_occurrence_gap_ids:
        if has_delivery_selectors:
            blocking_codes.append("delivery_cell_coverage_joint_occurrence_gap")
            blocking_reasons.append(
                "No native delivery-cell coverage observation occurrence satisfies the full requested target population/cell identity, region/compartment, assay, "
                "coverage state/fraction, comparator, time/redose/withdrawal, persistence, registry, and source selector conjunction and represents every requested ID; "
                "registries, other occurrences, units, arms, strata, assays, times, regions, comparators, and sources cannot be stitched into coverage. "
                "Missing joint tuple members: " + ", ".join(joint_occurrence_gap_ids)
            )
        elif has_genomic_selectors:
            blocking_codes.append("genomic_instability_oncogenic_joint_occurrence_gap")
            blocking_reasons.append(
                "No native genomic-instability/oncogenic observation occurrence or D6 terminal/post-discontinuation context mirror satisfies the full requested "
                "source/model/design/species/population/exposure/arm/role/control/stratum/cohort/site/assignment/unit/tissue/organ/requirement/assay/QC/observation/"
                "time/cessation/structural/mutation/off-target/locus/region/clone/lineage/selection/lesion/pathology/incidence/terminal/mirror selector conjunction "
                "and represents every requested ID; registries, other occurrences, units, arms, strata, assays, times, clones, lesions, pathology, mirrors, and sources "
                "cannot be stitched into coverage. Missing joint tuple members: " + ", ".join(joint_occurrence_gap_ids)
            )
        elif has_combination_selectors:
            blocking_codes.append("combination_interaction_joint_occurrence_gap")
            blocking_reasons.append(
                "No native combination-interaction observation, adverse, or D5 mirror occurrence satisfies the full requested scope/regimen/component/component-set/arm/unit/stratum/dose/exposure-interval/time/requirement/assay/QC/observation/adverse/mirror selector conjunction and represents every requested ID; registries, other occurrences, component members, controls, mirrors, and sources cannot be stitched into coverage. Requesting both component member IDs does not select AB; the exact AB component-set selector is required. Missing joint tuple members: " + ", ".join(joint_occurrence_gap_ids)
            )
        elif has_regenerative_selectors:
            blocking_codes.append("regenerative_repair_joint_occurrence_gap")
            blocking_reasons.append(
                "No native regenerative-repair observation, adverse, or terminal-disposition occurrence satisfies the full requested population/design/"
                "tissue/site/wound/region/intervention/control/comparison/unit/component/allocation/stratum/endpoint/modality/batch/QC/reference/time/terminal/"
                "support/withdrawal/implant-lifecycle/provenance/scope-flag selector conjunction and represents every requested ID; registries, other occurrences, "
                "organisms, wounds, arms, strata, cohorts, terminal cohorts, controls, supports, mirrors, and sources cannot be stitched into coverage. "
                "Missing joint tuple members: " + ", ".join(joint_occurrence_gap_ids)
            )
        elif has_longevity_selectors:
            blocking_codes.append("longevity_joint_occurrence_gap")
            blocking_reasons.append(
                "No native longevity/aging occurrence satisfies the full requested independent-unit/scope/survival/terminal/requirement/assay/QC/"
                "observation/challenge/pathology/withdrawal-mirror selector conjunction and represents every requested ID; registries, other occurrences, "
                "arms, strata, sites, challenges, phases, survivors, comparators, mirrors, and sources cannot be stitched into measured coverage. "
                "Missing joint tuple members: " + ", ".join(joint_occurrence_gap_ids)
            )
        elif has_plant_selectors:
            blocking_codes.append("plant_regeneration_joint_occurrence_gap")
            blocking_reasons.append(
                "No native plant regeneration/generational observation-assessment occurrence satisfies the full requested lifecycle/scope/endpoint/assay/unit/QC "
                "selector conjunction and represents every requested ID; registries, ancestors, founders, lines, cycles, generations, crosses, seeds, assays, "
                "and QC cannot be stitched into measured coverage. Missing joint tuple members: " + ", ".join(joint_occurrence_gap_ids)
            )
        elif has_reproductive_selectors:
            blocking_codes.append("reproductive_joint_occurrence_gap")
            blocking_reasons.append(
                "No native reproductive/developmental occurrence satisfies the full requested typed-subject/generation/endpoint/unit/assay "
                "selector conjunction and represents every requested ID; registries, assignment/litter/device clusters, and other generations "
                "cannot be stitched into coverage. Missing joint tuple members: " + ", ".join(joint_occurrence_gap_ids)
            )
        elif has_immune_selectors:
            blocking_codes.append("immune_joint_occurrence_gap")
            blocking_reasons.append(
                "No native immune-pathology occurrence set satisfies the full requested antigen/matrix/cell/endpoint/outcome/organ/unit/assay "
                "selector conjunction and represents every requested ID; unrelated registries or occurrence tuples cannot satisfy coverage. "
                "Missing joint tuple members: " + ", ".join(joint_occurrence_gap_ids)
            )
        else:
            blocking_codes.append("exposure_joint_occurrence_gap")
            blocking_reasons.append(
                "No native organismal-exposure occurrence set satisfies the full requested analyte/matrix/unit/assay selector conjunction "
                "and represents every requested ID; independent registries or other occurrence tuples cannot satisfy coverage. Joint-gap IDs: "
                + ", ".join(joint_occurrence_gap_ids)
            )
    conflict = None
    if not candidates:
        if mismatches:
            status = "blocked_scope_mismatch"
            native_status = "scope_mismatch"
            refs = [_domain_ref(source, domain) for source, domain in mismatches]
            refs.sort(key=lambda item: item["source_id"])
            declarations = [_native_declaration(source, domain) for source, domain in mismatches]
            declarations.sort(key=lambda item: item["source_ref"]["source_id"])
            native_statuses = sorted({domain["evidence_status"] for _, domain in mismatches})
            blocking_codes.append("scope_mismatch")
            blocking_reasons.append("The required native domain exists only under different declared scope IDs; scope labels are not interchangeable.")
            conflict = {
                "conflict_id": f"conflict:{claim['claim_id']}:{requirement_id}:scope_mismatch",
                "claim_id": claim["claim_id"],
                "requirement_id": requirement_id,
                "kind": "scope_mismatch",
                "domain": requirement["domain"],
                "scope_id": requirement["scope_id"],
                "source_refs": refs,
                "native_declarations": declarations,
                "blocking_reason": blocking_reasons[0],
            }
        else:
            status = "blocked_missing"
            native_status = "missing"
            blocking_codes.append("required_domain_missing")
            blocking_reasons.append("No byte-pinned source supplies this native domain under the exact required scope ID.")
    elif len(candidates) > 1:
        signatures = {
            (
                domain["evidence_status"],
                domain["native_gate"] is not None and domain["native_gate"]["gate_passed"],
                tuple(domain["native_statuses"]),
                tuple(
                    (item["id_kind"], item["id"], item["status"], item.get("record_kind"))
                    for item in relevant_id_statuses
                    if item["source_id"] == source["source_id"]
                ),
            )
            for source, domain in candidates
        }
        contradictory = len(signatures) > 1
        kind = "unresolved_evidence_status_conflict" if contradictory else "ambiguous_duplicate_source_coverage"
        if identifier_blocks:
            status = identifier_blocks[0][0]
            native_status = "non_measured_native_identifier_occurrence"
        elif coverage_eligibility_blocks:
            status = coverage_eligibility_blocks[0][0]
            native_status = "ineligible_native_identifier_occurrence"
        else:
            status = "blocked_contradictory" if contradictory else "blocked_ambiguous"
            native_status = "conflicting_native_statuses" if contradictory else "ambiguous_duplicate_native_status"
        blocking_codes.append(kind)
        blocking_reasons.append(
            "Multiple same-scope sources declare different native evidence, gate, or requested-ID statuses; the conflict is unresolved and no winner is selected."
            if contradictory
            else "Multiple same-scope sources supply the required domain with indistinguishable native status; duplicate coverage is ambiguous and blocks."
        )
        conflict = {
            "conflict_id": f"conflict:{claim['claim_id']}:{requirement_id}:{kind}",
            "claim_id": claim["claim_id"],
            "requirement_id": requirement_id,
            "kind": kind,
            "domain": requirement["domain"],
            "scope_id": requirement["scope_id"],
            "source_refs": refs,
            "native_declarations": declarations,
            "native_identifier_statuses": relevant_id_statuses,
            "blocking_reason": "Requested-ID occurrences include non-measured native statuses; every occurrence blocks coverage." if identifier_blocks else blocking_reasons[-1],
        }
    else:
        source, domain = candidates[0]
        del source
        native_status = domain["evidence_status"]
        gate_passed = domain["native_gate"] is not None and domain["native_gate"]["gate_passed"]
        if gap_ids:
            status = "blocked_missing"
            blocking_codes.append("requested_identifier_gap")
            if requirement["domain"] in CHROMATIN_MULTIOMIC_EMPIRICAL_DOMAINS.values():
                blocking_reasons.append("One or more exact requested native IDs are missing or unknown; missing IDs are gaps, not zero.")
            elif requirement["domain"] in PIGMENTATION_EMPIRICAL_DOMAINS.values():
                blocking_reasons.append("One or more exact requested endpoint/unit/assay or native IDs are missing or unknown; missing IDs are gaps, not zero.")
            elif requirement["domain"] in ORGANISMAL_EXPOSURE_EMPIRICAL_DOMAINS.values():
                blocking_reasons.append("One or more exact requested organismal-exposure analyte/matrix/unit/assay IDs are missing or unknown in this native domain; missing IDs are gaps, not zero or measured exposure.")
            elif requirement["domain"] in IMMUNE_PATHOLOGY_EMPIRICAL_DOMAINS.values():
                blocking_reasons.append("One or more exact requested immune-pathology antigen/matrix/cell/endpoint/outcome/organ/unit/assay IDs are missing or unknown in this native domain; missing IDs are gaps, not zero or measured evidence.")
            elif requirement["domain"] in REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_DOMAINS.values():
                blocking_reasons.append("One or more exact requested reproductive/developmental typed-subject/generation/endpoint/unit/assay IDs are missing or unknown in this native domain; missing IDs are gaps, not zero or measured evidence.")
            elif requirement["domain"] in LONGEVITY_AGING_EMPIRICAL_DOMAINS.values():
                blocking_reasons.append("One or more exact requested longevity/aging native occurrence or mirror IDs are missing or unknown in this native domain; missing IDs are gaps, not zero, survival, absence, or measured evidence.")
            elif requirement["domain"] in GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_DOMAINS.values():
                blocking_reasons.append("One or more exact requested genomic-instability/oncogenic source/model/design/species/population/exposure/arm/role/control/stratum/cohort/site/assignment/unit/tissue/organ/requirement/assay/QC/observation/time/cessation/structural/mutation/off-target/locus/region/clone/lineage/selection/lesion/pathology/incidence/terminal/mirror IDs are missing or unknown; missing IDs are gaps, not zero, absence, or measured evidence.")
            elif requirement["domain"] in DELIVERY_CELL_COVERAGE_EMPIRICAL_DOMAINS.values():
                blocking_reasons.append("One or more exact requested delivery-coverage target population/cell identity, region/compartment, assay, coverage state/fraction, comparator, time/redose/withdrawal, persistence, registry, observation, or source IDs are missing or unknown; missing IDs are gaps, not zero, absence, delivery, efficacy, or safety.")
            elif requirement["domain"] in COMBINATION_INTERACTION_EMPIRICAL_DOMAINS.values():
                blocking_reasons.append("One or more exact requested combination-interaction regimen/component/component-set/arm/unit/stratum/dose/exposure-interval/time/requirement/assay/QC/observation/adverse/mirror IDs are missing or unknown; missing IDs are gaps, not zero, absence, interaction, safety, or measured evidence.")
            elif requirement["domain"] in REGENERATIVE_REPAIR_EMPIRICAL_DOMAINS.values():
                blocking_reasons.append("One or more exact requested regenerative-repair population/design/tissue/site/wound/region/intervention/arm/stratum/component/unit/endpoint/modality/batch/QC/time/lifecycle/terminal/mirror IDs are missing or unknown in this native domain; missing IDs are gaps, not zero, absence, benefit, harm, or measured evidence.")
            elif requirement["domain"] in PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_DOMAINS.values():
                blocking_reasons.append("One or more exact requested plant lifecycle/scope/endpoint/assay/unit/QC IDs are missing or unknown in this native domain; missing IDs are gaps, not zero or measured evidence.")
            else:
                blocking_reasons.append("One or more exact requested region/locus/axis IDs are missing or unknown; missing IDs are gaps, not zero.")
        elif joint_occurrence_gap_ids:
            status = "blocked_missing"
        elif identifier_blocks:
            status = identifier_blocks[0][0]
        elif coverage_eligibility_blocks:
            status = coverage_eligibility_blocks[0][0]
        elif native_status == "present_model_only":
            status = "blocked_synthetic"
            blocking_codes.append("present_model_only")
            blocking_reasons.append("The matching source is a model trajectory; present_model_only synthetic evidence cannot satisfy an empirical gate.")
        elif has_longevity_selectors and native_status == "not_applicable":
            status = "blocked_missing"
            blocking_codes.append("native_not_applicable")
            blocking_reasons.append("Native longevity/aging evidence is prospectively not_applicable with no selected measured occurrence; N/A is not measured evidence, zero, benefit, or safety.")
        elif has_regenerative_selectors and native_status == "not_applicable":
            status = "blocked_missing"
            blocking_codes.append("native_not_applicable")
            blocking_reasons.append("Native regenerative-repair evidence is prospectively not_applicable with no selected measured occurrence; N/A is not measured evidence, zero, benefit, harm, or safety.")
        elif has_combination_selectors and native_status == "not_applicable":
            status = "blocked_missing"
            blocking_codes.append("native_not_applicable")
            blocking_reasons.append("Native combination-interaction evidence is not_applicable with no selected measured occurrence; N/A is not measured evidence, zero, interaction, or safety.")
        elif has_genomic_selectors and native_status == "not_applicable":
            status = "blocked_missing"
            blocking_codes.append("native_not_applicable")
            blocking_reasons.append("Native genomic-instability/oncogenic evidence is not_applicable with no selected measured occurrence; N/A is not measured evidence, zero, or absence.")
        elif has_delivery_selectors and native_status == "not_applicable":
            status = "blocked_missing"
            blocking_codes.append("native_not_applicable")
            blocking_reasons.append("Native delivery-cell coverage evidence is not_applicable with no selected measured occurrence; N/A is not measured evidence, zero, delivery, or safety.")
        elif native_status == "not_assessed":
            status = "blocked_missing"
            blocking_codes.append("native_not_assessed")
            blocking_reasons.append("Native evidence is not_assessed; missing evidence is not a pass.")
        elif native_status == "insufficient":
            status = "blocked_insufficient"
            blocking_codes.append("native_insufficient")
            blocking_reasons.append("Native evidence is insufficient; present but weak evidence is not complete.")
        elif native_status == "inferred_only":
            status = "blocked_unevaluable"
            blocking_codes.append("native_inferred_only")
            blocking_reasons.append("Native evidence is inferred_only; derived or model inference cannot satisfy a direct measured empirical gate.")
        elif native_status == "synthetic_only":
            status = "blocked_synthetic"
            blocking_codes.append("native_synthetic_only")
            blocking_reasons.append("Native evidence is synthetic_only and cannot satisfy an empirical gate.")
        elif native_status in MEASURED_COMPLETE_STATUSES and gate_passed:
            status = "satisfied_measured_complete"
        else:
            status = "blocked_insufficient"
            blocking_codes.append("native_gate_not_measured_complete")
            blocking_reasons.append("The native measured-complete research status and native gate boolean are not both affirmative.")
    eligibility_codes = {block[1] for block in coverage_eligibility_blocks}
    if status == "satisfied_measured_complete":
        coverage_status = "measured_complete"
    elif (
        (has_plant_selectors or has_longevity_selectors or has_regenerative_selectors or has_combination_selectors or has_genomic_selectors or has_delivery_selectors) and not gap_ids and relevant_id_statuses
        and all(
            item.get("occurrence_origin") == "native_registry_backfill" and item["status"] == "not_assessed"
            for item in relevant_id_statuses
        )
    ):
        coverage_status = "not_assessed"
    elif gap_ids or joint_occurrence_gap_ids:
        coverage_status = "missing"
    elif coverage_eligibility_blocks and eligibility_codes <= {
        "assay_qc_only_not_measurement",
        "assay_no_measurement_observation",
        "unit_no_gate_eligible_measured_observation",
        "region_observation_not_measured",
        "region_not_observed",
        "exposure_occurrence_not_assessed",
        "exposure_analyte_not_observed",
        "exposure_matrix_not_observed",
        "immune_occurrence_not_assessed",
        "immune_antigen_id_not_observed",
        "immune_matrix_id_not_observed",
        "immune_cell_type_id_not_observed",
        "immune_endpoint_id_not_observed",
        "immune_outcome_id_not_observed",
        "immune_organ_id_not_observed",
        "reproductive_occurrence_not_assessed",
        "reproductive_parent_id_not_observed",
        "reproductive_mating_id_not_observed",
        "reproductive_pregnancy_id_not_observed",
        "reproductive_birth_cohort_id_not_observed",
        "reproductive_conceptus_id_not_observed",
        "reproductive_offspring_id_not_observed",
        "reproductive_generation_id_not_observed",
        "reproductive_support_episode_id_not_observed",
        "reproductive_endpoint_id_not_observed",
        "reproductive_unit_id_not_observed",
        "plant_occurrence_not_assessed",
        "plant_qc_only_not_measurement",
        "plant_unit_id_not_observed",
        "plant_donor_id_not_observed",
        "plant_founder_id_not_observed",
        "plant_culture_id_not_observed",
        "plant_assignment_cluster_id_not_observed",
        "plant_lineage_id_not_observed",
        "plant_generation_id_not_observed",
        "plant_clonal_cycle_id_not_observed",
        "plant_explant_id_not_observed",
        "plant_propagule_id_not_observed",
        "plant_cross_id_not_observed",
        "plant_seed_id_not_observed",
        "plant_endpoint_id_not_observed",
        *_LONGEVITY_NOT_ASSESSED_COVERAGE_CODES,
        *_REGENERATIVE_NOT_ASSESSED_COVERAGE_CODES,
        *_COMBINATION_NOT_ASSESSED_COVERAGE_CODES,
        *_GENOMIC_NOT_ASSESSED_COVERAGE_CODES,
        *_DELIVERY_NOT_ASSESSED_COVERAGE_CODES,
    } and (
        not identifier_blocks
        or all(block[1] == "native_identifier_not_assessed" for block in identifier_blocks)
    ):
        coverage_status = "not_assessed"
    elif (has_genomic_selectors or has_delivery_selectors) and any(
        item.get("coverage_status") == "synthetic" for item in relevant_id_statuses
    ):
        coverage_status = "synthetic"
    elif (has_genomic_selectors or has_delivery_selectors) and any(
        item.get("coverage_status") == "inferred" for item in relevant_id_statuses
    ):
        coverage_status = "inferred"
    elif coverage_eligibility_blocks:
        coverage_status = "insufficient"
    elif native_status == "not_assessed" or (has_longevity_selectors or has_regenerative_selectors or has_combination_selectors or has_genomic_selectors or has_delivery_selectors) and native_status == "not_applicable":
        coverage_status = "not_assessed"
    elif status == "blocked_synthetic":
        coverage_status = "synthetic"
    elif status in ("blocked_ambiguous", "blocked_contradictory"):
        coverage_status = "conflicting"
    elif status == "blocked_scope_mismatch":
        coverage_status = "scope_mismatch"
    elif status == "blocked_missing":
        coverage_status = "missing"
    else:
        coverage_status = "insufficient"
    if has_longevity_selectors and status == "blocked_scope_mismatch" and (gap_ids or joint_occurrence_gap_ids):
        missing = {kind: [] for kind in id_kinds}
        gap_ids = []
        joint_occurrence_gap_ids = []
        blocking_codes = ["scope_mismatch"]
        blocking_reasons = [
            "The required native longevity/aging domain exists only under different declared scope IDs; scope mismatch takes precedence over selector and joint-occurrence gaps."
        ]
        coverage_status = "scope_mismatch"
    if has_regenerative_selectors and status == "blocked_scope_mismatch" and (gap_ids or joint_occurrence_gap_ids):
        missing = {kind: [] for kind in id_kinds}
        gap_ids = []
        joint_occurrence_gap_ids = []
        blocking_codes = ["scope_mismatch"]
        blocking_reasons = [
            "The required native regenerative-repair domain exists only under different declared scope IDs; scope mismatch takes precedence over selector and joint-occurrence gaps."
        ]
        coverage_status = "scope_mismatch"
    if has_combination_selectors and status == "blocked_scope_mismatch" and (gap_ids or joint_occurrence_gap_ids):
        missing = {kind: [] for kind in id_kinds}
        gap_ids = []
        joint_occurrence_gap_ids = []
        blocking_codes = ["scope_mismatch"]
        blocking_reasons = [
            "The required native combination-interaction domain exists only under different declared scope IDs; scope mismatch takes precedence over selector and joint-occurrence gaps."
        ]
        coverage_status = "scope_mismatch"
    if has_genomic_selectors and status == "blocked_scope_mismatch" and (gap_ids or joint_occurrence_gap_ids):
        missing = {kind: [] for kind in id_kinds}
        gap_ids = []
        joint_occurrence_gap_ids = []
        blocking_codes = ["scope_mismatch"]
        blocking_reasons = [
            "The required native genomic-instability/oncogenic domain exists only under different declared scope IDs; scope mismatch takes precedence over selector and joint-occurrence gaps."
        ]
        coverage_status = "scope_mismatch"
    if has_delivery_selectors and status == "blocked_scope_mismatch" and (gap_ids or joint_occurrence_gap_ids):
        missing = {kind: [] for kind in id_kinds}
        gap_ids = []
        joint_occurrence_gap_ids = []
        blocking_codes = ["scope_mismatch"]
        blocking_reasons = [
            "The required native delivery-coverage domain exists only under different declared scope IDs; scope mismatch takes precedence over selector and joint-occurrence gaps."
        ]
        coverage_status = "scope_mismatch"
    coverage = {
        "coverage_id": f"coverage:{claim['claim_id']}:{requirement_id}",
        "claim_id": claim["claim_id"],
        "requirement_id": requirement_id,
        "requirement": requirement if lightweight else copy.deepcopy(requirement),
        "status": status,
        "native_status": native_status,
        "native_statuses": native_statuses,
        "source_refs": refs,
        "native_declarations": declarations,
        "native_identifier_statuses": relevant_id_statuses,
        **{f"missing_{kind}": missing[kind] for kind in id_kinds},
        "gap_ids": gap_ids,
        "blocking_codes": sorted(set(blocking_codes)),
        "blocking_reasons": sorted(set(blocking_reasons)),
        "conflict_ids": [] if conflict is None else [conflict["conflict_id"]],
    }
    if requirement["domain"] in (
        *PIGMENTATION_EMPIRICAL_DOMAINS.values(),
        *ORGANISMAL_EXPOSURE_EMPIRICAL_DOMAINS.values(),
        *IMMUNE_PATHOLOGY_EMPIRICAL_DOMAINS.values(),
        *REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_DOMAINS.values(),
        *PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_DOMAINS.values(),
        *LONGEVITY_AGING_EMPIRICAL_DOMAINS.values(),
        *REGENERATIVE_REPAIR_EMPIRICAL_DOMAINS.values(),
        *COMBINATION_INTERACTION_EMPIRICAL_DOMAINS.values(),
        *GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_DOMAINS.values(),
        *DELIVERY_CELL_COVERAGE_EMPIRICAL_DOMAINS.values(),
    ):
        coverage["coverage_status"] = coverage_status
    if has_joint_selectors:
        coverage["joint_occurrence_gap_ids"] = joint_occurrence_gap_ids
    if has_longevity_selectors or has_regenerative_selectors or has_combination_selectors or has_genomic_selectors or has_delivery_selectors:
        coverage["gap_accounting"] = {
            "requested_identifier_gap_count": len(gap_ids),
            "retained_requested_identifier_gap_count": len(gap_ids),
            "joint_occurrence_gap_count": len(joint_occurrence_gap_ids),
            "retained_joint_occurrence_gap_count": len(joint_occurrence_gap_ids),
            "gaps_truncated": False,
        }
    return coverage, conflict


def _coverage_for_requirement(
    claim: Mapping[str, Any],
    requirement: Mapping[str, Any],
    requirement_id: str,
    sources: list[dict[str, Any]],
    immune_work: dict[str, int],
    reproductive_work: dict[str, int],
    plant_work: dict[str, int] | None = None,
    longevity_work: dict[str, int] | None = None,
    regenerative_work: dict[str, int] | None = None,
    combination_work: dict[str, int] | None = None,
    genomic_work: dict[str, int] | None = None,
    delivery_work: dict[str, int] | None = None,
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    return _analyze_coverage_for_requirement(
        claim, requirement, requirement_id, sources, immune_work, reproductive_work,
        plant_work, longevity_work, regenerative_work, combination_work, genomic_work,
        delivery_work,
    )


def _nonclaim_records(nonclaims: Mapping[str, str] | None = None) -> list[dict[str, Any]]:
    source = NONCLAIMS if nonclaims is None else nonclaims
    return [
        {
            "code": code,
            "status": "not_established_by_supported_source_schemas",
            "claim_supported": False,
            "blocking_reasons": [source[code]],
        }
        for code in sorted(source)
    ]


def _composition_record() -> dict[str, Any]:
    return {
        "read_only_evidence_juxtaposition": True,
        "simulations_rerun": False,
        "simulation_models_rerun": False,
        "calibration_rerun": False,
        "public_assessment_entrypoints_invoked": False,
        "empirical_assessments_recomputed_for_native_validation": True,
        "parameters_transferred": False,
        "biological_states_coupled": False,
        "numerical_metrics_pooled": False,
        "conflicts_averaged_or_majority_voted": False,
        "scope_links_authenticated": False,
        "safety_or_readiness_score_computed": False,
        "native_vocabularies_preserved": True,
    }


def _readiness_record(active_nonclaims: Mapping[str, str]) -> dict[str, Any]:
    return {
        "confirmatory_biological_or_clinical_claim_allowed": False,
        "clinical_ready": False,
        "oncogenic_safety_established": False,
        "human_efficacy_established": False,
        "nonclaim_codes": sorted(active_nonclaims),
        "nonclaims": _nonclaim_records(active_nonclaims),
    }


def _list_serialized_size(item_sizes: Sequence[int], level: int) -> int:
    if not item_sizes:
        return 2
    total = 2
    for index, item_size in enumerate(item_sizes):
        if index:
            total += 2
        total += 2 * (level + 1)
        total += item_size
    total += 1 + 2 * level + 1
    return total


def _finalize_claim_record(
    claim: Mapping[str, Any],
    claim_coverage: Sequence[Mapping[str, Any]],
    claim_conflicts: Sequence[Mapping[str, Any]],
    compatibilities: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    involved_sources: set[str] = set()
    for coverage in claim_coverage:
        involved_sources.update(ref["source_id"] for ref in coverage["source_refs"])
    relevant_compatibilities = [
        item
        for item in compatibilities
        if len(set(item["source_ids"]) & involved_sources) == 2
    ]
    blocking_codes = sorted({
        code
        for coverage in claim_coverage
        for code in coverage["blocking_codes"]
    } | {
        code
        for compatibility in relevant_compatibilities
        for code in compatibility["incompatibility_codes"]
    })
    blocking_reasons = sorted({
        reason
        for coverage in claim_coverage
        for reason in coverage["blocking_reasons"]
    } | {
        reason
        for compatibility in relevant_compatibilities
        for reason in compatibility["reasons"]
    })
    all_complete = all(coverage["status"] == "satisfied_measured_complete" for coverage in claim_coverage)
    if claim["claim_kind"] == "biological_or_clinical":
        status = "blocked_biological_or_clinical_nonclaim"
        supported = False
        blocking_codes.extend(("biological_or_clinical_claim_not_supported_by_source_schemas", "complete_oncogenic_evidence_is_not_oncogenic_safety"))
        blocking_reasons.extend((
            "None of the supported source schemas supplies positive empirical biological or clinical support for this claim kind.",
            "Even complete measured oncogenic evidence is evidence completeness only and cannot establish oncogenic safety.",
        ))
    elif all_complete and not claim_conflicts:
        status = "eligible_for_scoped_human_review"
        supported = True
        blocking_codes = []
        blocking_reasons = []
    else:
        supported = False
        statuses = {coverage["status"] for coverage in claim_coverage}
        if claim_conflicts:
            identifier_statuses = {
                coverage["status"]
                for coverage in claim_coverage
                if any(code.startswith("native_identifier_") for code in coverage["blocking_codes"])
            }
            if identifier_statuses:
                status = min(identifier_statuses, key=lambda item: STATUS_PRECEDENCE[item])
            else:
                status = "blocked_contradictory" if any(item["kind"] == "unresolved_evidence_status_conflict" for item in claim_conflicts) else "blocked_ambiguous"
            if any(item["kind"] == "scope_mismatch" for item in claim_conflicts):
                status = "blocked_scope_mismatch"
        else:
            status = min(statuses, key=lambda item: STATUS_PRECEDENCE[item])
    return {
        "claim_id": claim["claim_id"],
        "claim_kind": claim["claim_kind"],
        "scope_id": claim["scope_id"],
        "scope_provenance": "declared_unverified",
        "status": status,
        "claim_supported": supported,
        "human_review_authorization": "eligible_for_scoped_human_review_only" if supported else "not_eligible",
        "intervention_authorized": False,
        "requirement_coverage_ids": [item["coverage_id"] for item in claim_coverage],
        "conflict_ids": sorted(item["conflict_id"] for item in claim_conflicts),
        "incompatibility_ids": sorted(item["compatibility_id"] for item in relevant_compatibilities),
        "blocking_codes": sorted(set(blocking_codes)),
        "blocking_reasons": sorted(set(blocking_reasons)),
    }


def _status_list_serialized_size_from_account(status_bytes_sum: int, status_count: int, list_level: int) -> int:
    if not status_count:
        return 2
    return status_bytes_sum + (2 * list_level + 4) * status_count + (2 * list_level + 2)


def _record_with_shared_status_list_size(
    record: Mapping[str, Any],
    level: int,
    status_bytes_sum: int,
    status_count: int,
    canonical_number=_canonical_regenerative_number,
) -> int:
    if "native_identifier_statuses" not in record:
        return _strict_json_serialized_size(record, level, canonical_number)
    skeleton = dict(record)
    skeleton["native_identifier_statuses"] = []
    empty_size = _strict_json_serialized_size(skeleton, level, canonical_number)
    status_list_size = _status_list_serialized_size_from_account(
        status_bytes_sum, status_count, level + 1,
    )
    return empty_size - 2 + status_list_size


def _project_composed_report_bytes(
    claims: Sequence[Mapping[str, Any]],
    sources: Sequence[Mapping[str, Any]],
    ledger_id: str,
    request_bytes: int,
    aggregate_report_bytes: int,
    total_requirements: int,
    active_nonclaims: Mapping[str, str],
    limitations: Sequence[str],
    compatibilities: Sequence[Mapping[str, Any]],
    resource_usage_builder,
    max_bytes: int,
) -> tuple[int, int, dict[str, dict[str, int]]]:
    work = {
        "immune": {"selector_occurrences": 0, "selector_gap_work": 0},
        "reproductive": {"selector_occurrences": 0, "selector_gap_work": 0},
        "plant": {"selector_occurrences": 0, "selector_gap_work": 0},
        "longevity": {"selector_occurrences": 0, "selector_gap_work": 0},
        "regenerative": {"selector_occurrences": 0, "selector_gap_work": 0},
        "combination": {"selector_occurrences": 0, "selector_gap_work": 0},
        "genomic": {"selector_occurrences": 0, "selector_gap_work": 0},
        "delivery": {"selector_occurrences": 0, "selector_gap_work": 0},
    }
    report_scaffold = {
        "schema_id": SCHEMA_ID,
        "ledger_id": ledger_id,
        "composition": _composition_record(),
        "sources": sources,
        "compatibilities": list(compatibilities),
        "coverage": [],
        "conflicts": [],
        "claims": [],
        "readiness": _readiness_record(active_nonclaims),
        "resource_usage": {},
        "limitations": list(limitations),
    }
    fixed_base_size = _strict_json_serialized_size(report_scaffold, 0, _canonical_regenerative_number) + 1
    if fixed_base_size > max_bytes:
        raise ValueError(
            f"projected serialized output exceeds {MAX_OUTPUT_BYTES} bytes before coverage expansion"
        )
    context_size_cache: dict[int, int] = {}
    coverage_sizes_sum = 0
    coverage_count = 0
    conflict_sizes_sum = 0
    conflict_count = 0
    claim_sizes_sum = 0
    claim_count = 0
    for claim in claims:
        claim_coverage = []
        claim_conflicts = []
        for requirement_index, requirement in enumerate(claim["requirements"], start=1):
            requirement_echo_size = _strict_json_serialized_size(
                requirement, 3, _canonical_regenerative_number,
            )
            if fixed_base_size + requirement_echo_size > max_bytes:
                raise ValueError(
                    f"projected serialized output exceeds {MAX_OUTPUT_BYTES} bytes "
                    "before coverage expansion"
                )
            account = {"bytes": 0, "count": 0}
            coverage, conflict = _analyze_coverage_for_requirement(
                claim, requirement, f"requirement_{requirement_index:04d}", sources,
                work["immune"], work["reproductive"], work["plant"], work["longevity"], work["regenerative"], work["combination"], work["genomic"], work["delivery"],
                lightweight=True, context_size_cache=context_size_cache, status_account=account,
            )
            full_record_size = _record_with_shared_status_list_size(
                coverage, 2, account["bytes"], account["count"],
            )
            coverage_sizes_sum += full_record_size
            coverage_count += 1
            projected_coverage_size = (
                coverage_sizes_sum + 6 * coverage_count + 4 if coverage_count else 2
            )
            if fixed_base_size + (projected_coverage_size - 2) > max_bytes:
                raise ValueError(
                    f"projected serialized output exceeds {MAX_OUTPUT_BYTES} bytes "
                    "before coverage expansion"
                )
            claim_coverage.append(coverage)
            if conflict is not None:
                claim_conflicts.append(conflict)
                conflict_sizes_sum += _record_with_shared_status_list_size(
                    conflict, 2, account["bytes"], account["count"],
                )
                conflict_count += 1
        claim_record = _finalize_claim_record(claim, claim_coverage, claim_conflicts, compatibilities)
        claim_sizes_sum += _strict_json_serialized_size(
            claim_record, 2, _canonical_regenerative_number,
        )
        claim_count += 1
    coverage_list_size = (
        coverage_sizes_sum + 6 * coverage_count + 4 if coverage_count else 2
    )
    conflict_list_size = (
        conflict_sizes_sum + 6 * conflict_count + 4 if conflict_count else 2
    )
    claim_list_size = (
        claim_sizes_sum + 6 * claim_count + 4 if claim_count else 2
    )
    fixed_with_lists = (
        fixed_base_size
        + (coverage_list_size - 2)
        + (conflict_list_size - 2)
        + (claim_list_size - 2)
    )
    projected_total = 0
    for _ in range(12):
        usage = resource_usage_builder(coverage_list_size, projected_total, work)
        usage_size = _strict_json_serialized_size(
            usage, 1, _canonical_regenerative_number,
        )
        new_total = fixed_with_lists + (usage_size - 2)
        if new_total == projected_total:
            break
        projected_total = new_total
    else:
        raise ValueError("projected serialized output size did not converge before coverage expansion")
    if projected_total > max_bytes:
        raise ValueError(
            f"projected serialized output exceeds {MAX_OUTPUT_BYTES} bytes "
            "before coverage expansion"
        )
    return coverage_list_size, projected_total, work


def _compose(ledger_id: str, sources: list[dict[str, Any]], claims: list[dict[str, Any]], request_bytes: int, aggregate_report_bytes: int, total_requirements: int) -> dict[str, Any]:
    sources = sorted(sources, key=lambda item: item["source_id"])
    has_organismal = any(source["schema_id"] == ORGANISMAL_FUNCTION_EMPIRICAL_SCHEMA for source in sources)
    has_exposure = any(source["schema_id"] == ORGANISMAL_EXPOSURE_EMPIRICAL_SCHEMA for source in sources)
    has_immune = any(source["schema_id"] == IMMUNE_PATHOLOGY_EMPIRICAL_SCHEMA for source in sources)
    has_reproductive = any(source["schema_id"] == REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_SCHEMA for source in sources)
    has_plant = any(source["schema_id"] == PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_SCHEMA for source in sources)
    has_longevity = any(source["schema_id"] == LONGEVITY_AGING_EMPIRICAL_SCHEMA for source in sources)
    has_regenerative = any(source["schema_id"] == REGENERATIVE_REPAIR_EMPIRICAL_SCHEMA for source in sources)
    has_combination = any(source["schema_id"] == COMBINATION_INTERACTION_EMPIRICAL_SCHEMA for source in sources)
    has_genomic = any(source["schema_id"] == GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA for source in sources)
    has_delivery = any(source["schema_id"] == DELIVERY_CELL_COVERAGE_EMPIRICAL_SCHEMA for source in sources)
    has_pigmentation_empirical = any(source["schema_id"] == PIGMENTATION_EMPIRICAL_SCHEMA for source in sources)
    immune_work = {"selector_occurrences": 0, "selector_gap_work": 0}
    reproductive_work = {"selector_occurrences": 0, "selector_gap_work": 0}
    plant_work = {"selector_occurrences": 0, "selector_gap_work": 0}
    longevity_work = {"selector_occurrences": 0, "selector_gap_work": 0}
    regenerative_work = {"selector_occurrences": 0, "selector_gap_work": 0}
    combination_work = {"selector_occurrences": 0, "selector_gap_work": 0}
    genomic_work = {"selector_occurrences": 0, "selector_gap_work": 0}
    delivery_work = {"selector_occurrences": 0, "selector_gap_work": 0}
    immune_candidate_scopes = sum(
        source["native_resource_usage"]["candidate_scopes"]["used"]
        for source in sources
        if source["schema_id"] == IMMUNE_PATHOLOGY_EMPIRICAL_SCHEMA
    )
    if immune_candidate_scopes > MAX_IMMUNE_CANDIDATE_SCOPES:
        raise ValueError(f"aggregate immune-pathology candidate scopes exceed {MAX_IMMUNE_CANDIDATE_SCOPES}")
    reproductive_candidate_scopes = sum(
        source["native_resource_usage"]["candidate_scopes"]["used"]
        for source in sources
        if source["schema_id"] == REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_SCHEMA
    )
    if reproductive_candidate_scopes > MAX_REPRODUCTIVE_CANDIDATE_SCOPES:
        raise ValueError(f"aggregate reproductive/developmental candidate scopes exceed {MAX_REPRODUCTIVE_CANDIDATE_SCOPES}")
    plant_candidate_scopes = sum(
        source["native_resource_usage"]["candidate_scopes"]["used"]
        for source in sources
        if source["schema_id"] == PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_SCHEMA
    )
    if plant_candidate_scopes > MAX_PLANT_CANDIDATE_SCOPES:
        raise ValueError(f"aggregate plant regeneration/generational candidate scopes exceed {MAX_PLANT_CANDIDATE_SCOPES}")
    longevity_candidate_scopes = sum(
        source["native_resource_usage"]["candidate_scopes"]["used"]
        for source in sources
        if source["schema_id"] == LONGEVITY_AGING_EMPIRICAL_SCHEMA
    )
    if longevity_candidate_scopes > _schema_limit_value(_LONGEVITY_SCHEMA_CONFIG, 'candidate_scopes'):
        raise ValueError(f"aggregate longevity/aging candidate scopes exceed {_schema_limit_value(_LONGEVITY_SCHEMA_CONFIG, 'candidate_scopes')}")
    longevity_adapter_resources = [
        source["longevity_adapter_resource_usage"] for source in sources
        if source["schema_id"] == LONGEVITY_AGING_EMPIRICAL_SCHEMA
    ]
    longevity_adapter_status_records = sum(
        item["preflight_status_records"]["used"] for item in longevity_adapter_resources
    )
    longevity_adapter_status_work = sum(
        item["preflight_status_work"]["used"] for item in longevity_adapter_resources
    )
    longevity_adapter_serialized_lower_bound = sum(
        item["serialized_lower_bound_bytes"]["used"] for item in longevity_adapter_resources
    )
    if longevity_adapter_status_records > _schema_limit_value(_LONGEVITY_SCHEMA_CONFIG, 'preflight_status_records'):
        raise ValueError(f"aggregate longevity/aging adapter status records exceed {_schema_limit_value(_LONGEVITY_SCHEMA_CONFIG, 'preflight_status_records')}")
    if longevity_adapter_status_work > _schema_limit_value(_LONGEVITY_SCHEMA_CONFIG, 'preflight_status_work'):
        raise ValueError(f"aggregate longevity/aging adapter status work exceeds {_schema_limit_value(_LONGEVITY_SCHEMA_CONFIG, 'preflight_status_work')}")
    if longevity_adapter_serialized_lower_bound > _schema_limit_value(_LONGEVITY_SCHEMA_CONFIG, 'serialized_lower_bound_bytes'):
        raise ValueError(f"aggregate longevity/aging adapter serialized lower bound exceeds {_schema_limit_value(_LONGEVITY_SCHEMA_CONFIG, 'serialized_lower_bound_bytes')}")
    regenerative_candidate_scopes = sum(
        source["native_resource_usage"]["candidate_scopes"]["used"]
        for source in sources
        if source["schema_id"] == REGENERATIVE_REPAIR_EMPIRICAL_SCHEMA
    )
    if regenerative_candidate_scopes > _schema_limit_value(_REGENERATIVE_SCHEMA_CONFIG, 'candidate_scopes'):
        raise ValueError(f"aggregate regenerative-repair candidate scopes exceed {_schema_limit_value(_REGENERATIVE_SCHEMA_CONFIG, 'candidate_scopes')}")
    regenerative_adapter_resources = [
        source["regenerative_adapter_resource_usage"] for source in sources
        if source["schema_id"] == REGENERATIVE_REPAIR_EMPIRICAL_SCHEMA
    ]
    regenerative_adapter_status_records = sum(
        item["preflight_status_records"]["used"] for item in regenerative_adapter_resources
    )
    regenerative_adapter_status_work = sum(
        item["preflight_status_work"]["used"] for item in regenerative_adapter_resources
    )
    regenerative_adapter_serialized_lower_bound = sum(
        item["serialized_lower_bound_bytes"]["used"] for item in regenerative_adapter_resources
    )
    if regenerative_adapter_status_records > _schema_limit_value(_REGENERATIVE_SCHEMA_CONFIG, 'preflight_status_records'):
        raise ValueError(f"aggregate regenerative-repair adapter status records exceed {_schema_limit_value(_REGENERATIVE_SCHEMA_CONFIG, 'preflight_status_records')}")
    if regenerative_adapter_status_work > _schema_limit_value(_REGENERATIVE_SCHEMA_CONFIG, 'preflight_status_work'):
        raise ValueError(f"aggregate regenerative-repair adapter status work exceeds {_schema_limit_value(_REGENERATIVE_SCHEMA_CONFIG, 'preflight_status_work')}")
    if regenerative_adapter_serialized_lower_bound > _schema_limit_value(_REGENERATIVE_SCHEMA_CONFIG, 'serialized_lower_bound_bytes'):
        raise ValueError(f"aggregate regenerative-repair adapter serialized lower bound exceeds {_schema_limit_value(_REGENERATIVE_SCHEMA_CONFIG, 'serialized_lower_bound_bytes')}")
    combination_candidate_scopes = sum(
        source["native_resource_usage"]["budget"]["candidate_scopes"]
        for source in sources
        if source["schema_id"] == COMBINATION_INTERACTION_EMPIRICAL_SCHEMA
    )
    if combination_candidate_scopes > _schema_limit_value(_COMBINATION_SCHEMA_CONFIG, 'candidate_scopes'):
        raise ValueError(f"aggregate combination-interaction candidate scopes exceed {_schema_limit_value(_COMBINATION_SCHEMA_CONFIG, 'candidate_scopes')}")
    combination_adapter_resources = [
        source["combination_adapter_resource_usage"] for source in sources
        if source["schema_id"] == COMBINATION_INTERACTION_EMPIRICAL_SCHEMA
    ]
    combination_adapter_status_records = sum(
        item["preflight_status_records"]["used"] for item in combination_adapter_resources
    )
    combination_adapter_status_work = sum(
        item["preflight_status_work"]["used"] for item in combination_adapter_resources
    )
    combination_adapter_serialized_lower_bound = sum(
        item["serialized_lower_bound_bytes"]["used"] for item in combination_adapter_resources
    )
    if combination_adapter_status_records > _schema_limit_value(_COMBINATION_SCHEMA_CONFIG, 'preflight_status_records'):
        raise ValueError(f"aggregate combination-interaction adapter status records exceed {_schema_limit_value(_COMBINATION_SCHEMA_CONFIG, 'preflight_status_records')}")
    if combination_adapter_status_work > _schema_limit_value(_COMBINATION_SCHEMA_CONFIG, 'preflight_status_work'):
        raise ValueError(f"aggregate combination-interaction adapter status work exceeds {_schema_limit_value(_COMBINATION_SCHEMA_CONFIG, 'preflight_status_work')}")
    if combination_adapter_serialized_lower_bound > _schema_limit_value(_COMBINATION_SCHEMA_CONFIG, 'serialized_lower_bound_bytes'):
        raise ValueError(f"aggregate combination-interaction adapter serialized lower bound exceeds {_schema_limit_value(_COMBINATION_SCHEMA_CONFIG, 'serialized_lower_bound_bytes')}")
    genomic_candidate_scopes = sum(
        source["native_resource_usage"]["budget"]["candidate_scopes"]
        for source in sources
        if source["schema_id"] == GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA
    )
    if genomic_candidate_scopes > _schema_limit_value(_GENOMIC_SCHEMA_CONFIG, 'candidate_scopes'):
        raise ValueError(f"aggregate genomic-instability/oncogenic candidate scopes exceed {_schema_limit_value(_GENOMIC_SCHEMA_CONFIG, 'candidate_scopes')}")
    genomic_adapter_resources = [
        source["genomic_adapter_resource_usage"] for source in sources
        if source["schema_id"] == GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA
    ]
    genomic_adapter_status_records = sum(
        item["preflight_status_records"]["used"] for item in genomic_adapter_resources
    )
    genomic_adapter_status_work = sum(
        item["preflight_status_work"]["used"] for item in genomic_adapter_resources
    )
    genomic_adapter_serialized_lower_bound = sum(
        item["serialized_lower_bound_bytes"]["used"] for item in genomic_adapter_resources
    )
    if genomic_adapter_status_records > _schema_limit_value(_GENOMIC_SCHEMA_CONFIG, 'preflight_status_records'):
        raise ValueError(f"aggregate genomic-instability/oncogenic adapter status records exceed {_schema_limit_value(_GENOMIC_SCHEMA_CONFIG, 'preflight_status_records')}")
    if genomic_adapter_status_work > _schema_limit_value(_GENOMIC_SCHEMA_CONFIG, 'preflight_status_work'):
        raise ValueError(f"aggregate genomic-instability/oncogenic adapter status work exceeds {_schema_limit_value(_GENOMIC_SCHEMA_CONFIG, 'preflight_status_work')}")
    if genomic_adapter_serialized_lower_bound > _schema_limit_value(_GENOMIC_SCHEMA_CONFIG, 'serialized_lower_bound_bytes'):
        raise ValueError(f"aggregate genomic-instability/oncogenic adapter serialized lower bound exceeds {_schema_limit_value(_GENOMIC_SCHEMA_CONFIG, 'serialized_lower_bound_bytes')}")
    delivery_candidate_scopes = sum(
        source["native_resource_usage"]["budget"]["candidate_scopes"]
        for source in sources
        if source["schema_id"] == DELIVERY_CELL_COVERAGE_EMPIRICAL_SCHEMA
    )
    if delivery_candidate_scopes > _schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'candidate_scopes'):
        raise ValueError(f"aggregate delivery-coverage candidate scopes exceed {_schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'candidate_scopes')}")
    delivery_adapter_resources = [
        source["delivery_adapter_resource_usage"] for source in sources
        if source["schema_id"] == DELIVERY_CELL_COVERAGE_EMPIRICAL_SCHEMA
    ]
    delivery_adapter_status_records = sum(
        item["preflight_status_records"]["used"] for item in delivery_adapter_resources
    )
    delivery_adapter_status_work = sum(
        item["preflight_status_work"]["used"] for item in delivery_adapter_resources
    )
    delivery_adapter_serialized_lower_bound = sum(
        item["serialized_lower_bound_bytes"]["used"] for item in delivery_adapter_resources
    )
    if delivery_adapter_status_records > _schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'preflight_status_records'):
        raise ValueError(f"aggregate delivery-coverage adapter status records exceed {_schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'preflight_status_records')}")
    if delivery_adapter_status_work > _schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'preflight_status_work'):
        raise ValueError(f"aggregate delivery-coverage adapter status work exceeds {_schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'preflight_status_work')}")
    if delivery_adapter_serialized_lower_bound > _schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'serialized_lower_bound_bytes'):
        raise ValueError(f"aggregate delivery-coverage adapter serialized lower bound exceeds {_schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'serialized_lower_bound_bytes')}")
    active_nonclaims = dict(NONCLAIMS)
    if has_organismal:
        active_nonclaims.update(ORGANISMAL_NONCLAIMS)
    if has_exposure:
        active_nonclaims.update(ORGANISMAL_EXPOSURE_EMPIRICAL_NONCLAIMS)
    if has_immune:
        active_nonclaims.update(IMMUNE_PATHOLOGY_EMPIRICAL_NONCLAIMS)
    if has_reproductive:
        active_nonclaims.update(REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_NONCLAIMS)
    if has_plant:
        active_nonclaims.update(PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_NONCLAIMS)
    if has_longevity:
        active_nonclaims.update(LONGEVITY_AGING_EMPIRICAL_NONCLAIMS)
    if has_regenerative:
        active_nonclaims.update(REGENERATIVE_REPAIR_EMPIRICAL_NONCLAIMS)
    if has_combination:
        active_nonclaims.update(COMBINATION_INTERACTION_EMPIRICAL_NONCLAIMS)
    if has_genomic:
        active_nonclaims.update(GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_NONCLAIMS)
    if has_delivery:
        active_nonclaims.update(DELIVERY_CELL_COVERAGE_EMPIRICAL_NONCLAIMS)
    if has_pigmentation_empirical:
        active_nonclaims.update(PIGMENTATION_EMPIRICAL_NONCLAIMS)
    limitations = list(LIMITATIONS)
    if has_organismal:
        limitations.extend(ORGANISMAL_LIMITATIONS)
    if has_exposure:
        limitations.extend(ORGANISMAL_EXPOSURE_EMPIRICAL_LIMITATIONS)
    if has_immune:
        limitations.extend(IMMUNE_PATHOLOGY_EMPIRICAL_LIMITATIONS)
    if has_reproductive:
        limitations.extend(REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_LIMITATIONS)
    if has_plant:
        limitations.extend(PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_LIMITATIONS)
    if has_longevity:
        limitations.extend(LONGEVITY_AGING_EMPIRICAL_LIMITATIONS)
    if has_regenerative:
        limitations.extend(REGENERATIVE_REPAIR_EMPIRICAL_LIMITATIONS)
    if has_combination:
        limitations.extend(COMBINATION_INTERACTION_EMPIRICAL_LIMITATIONS)
    if has_genomic:
        limitations.extend(GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_LIMITATIONS)
    if has_delivery:
        limitations.extend(DELIVERY_CELL_COVERAGE_EMPIRICAL_LIMITATIONS)
    if has_pigmentation_empirical:
        limitations.extend(PIGMENTATION_EMPIRICAL_LIMITATIONS)
    compatibilities = [
        _compatibility(sources[left], sources[right])
        for left in range(len(sources))
        for right in range(left + 1, len(sources))
    ]
    compatibility_ids = [item["compatibility_id"] for item in compatibilities]
    if len(set(compatibility_ids)) != len(compatibility_ids):
        raise ValueError("compatibility ID collision across canonical source pairs")
    compatibilities.sort(key=lambda item: item["compatibility_id"])
    def build_resource_usage(projected_cov_count, projected_total_count, work):
        resource_usage = {
            "request_bytes": {"used": request_bytes, "limit": MAX_REQUEST_BYTES},
            "source_reports": {"used": len(sources), "limit": MAX_REPORTS},
            "aggregate_source_bytes": {"used": aggregate_report_bytes, "limit": MAX_AGGREGATE_REPORT_BYTES},
            "claims": {"used": len(claims), "limit": MAX_CLAIMS},
            "requirements": {"used": total_requirements, "limit": MAX_TOTAL_REQUIREMENTS},
            "coverage_records": {"used": total_requirements, "limit": MAX_TOTAL_REQUIREMENTS},
            "source_pairs": {"used": len(compatibilities), "limit": MAX_SOURCE_PAIRS},
            "serialized_output_bytes": {"limit": DECLARED_MAX_OUTPUT_BYTES, "checked_at_encoding": True},
            "json_nesting": {"limit": MAX_JSON_NESTING, "checked_at_ingestion": True},
        }
        if has_immune:
            resource_usage.update({
                "candidate_scopes": {
                    "used": immune_candidate_scopes,
                    "limit": MAX_IMMUNE_CANDIDATE_SCOPES,
                    "native_usage_mirrored_per_source": True,
                },
                "immune_selector_occurrences": {
                    "used": work["immune"]["selector_occurrences"],
                    "limit": MAX_IMMUNE_SELECTOR_OCCURRENCES,
                    "charged_before_occurrence_filtering": True,
                },
                "immune_selector_gap_work": {
                    "used": work["immune"]["selector_gap_work"],
                    "limit": MAX_IMMUNE_GAP_WORK,
                    "charged_before_occurrence_filtering": True,
                },
            })
        if has_reproductive:
            resource_usage.update({
                "reproductive_candidate_scopes": {
                    "used": reproductive_candidate_scopes,
                    "limit": MAX_REPRODUCTIVE_CANDIDATE_SCOPES,
                    "native_usage_mirrored_per_source": True,
                },
                "reproductive_selector_occurrences": {
                    "used": work["reproductive"]["selector_occurrences"],
                    "limit": MAX_REPRODUCTIVE_SELECTOR_OCCURRENCES,
                    "charged_before_occurrence_filtering": True,
                },
                "reproductive_selector_gap_work": {
                    "used": work["reproductive"]["selector_gap_work"],
                    "limit": MAX_REPRODUCTIVE_SELECTOR_GAP_WORK,
                    "charged_before_occurrence_filtering": True,
                },
            })
        if has_plant:
            resource_usage.update({
                "plant_candidate_scopes": {
                    "used": plant_candidate_scopes,
                    "limit": MAX_PLANT_CANDIDATE_SCOPES,
                    "native_usage_mirrored_per_source": True,
                },
                "plant_selector_occurrences": {
                    "used": work["plant"]["selector_occurrences"],
                    "limit": MAX_PLANT_SELECTOR_OCCURRENCES,
                    "charged_before_occurrence_filtering": True,
                },
                "plant_selector_gap_work": {
                    "used": work["plant"]["selector_gap_work"],
                    "limit": MAX_PLANT_SELECTOR_GAP_WORK,
                    "charged_before_occurrence_filtering": True,
                },
            })
        if has_longevity:
            resource_usage.update({
                "longevity_candidate_scopes": {
                    "used": longevity_candidate_scopes,
                    "limit": _schema_limit_value(_LONGEVITY_SCHEMA_CONFIG, 'candidate_scopes'),
                    "native_usage_mirrored_per_source": True,
                },
                "longevity_selector_occurrences": {
                    "used": work["longevity"]["selector_occurrences"],
                    "limit": _schema_limit_value(_LONGEVITY_SCHEMA_CONFIG, 'selector_occurrences'),
                    "charged_before_occurrence_filtering": True,
                },
                "longevity_selector_gap_work": {
                    "used": work["longevity"]["selector_gap_work"],
                    "limit": _schema_limit_value(_LONGEVITY_SCHEMA_CONFIG, 'selector_gap_work'),
                    "charged_before_occurrence_filtering": True,
                },
                "longevity_adapter_status_records": {
                    "used": longevity_adapter_status_records,
                    "limit": _schema_limit_value(_LONGEVITY_SCHEMA_CONFIG, 'preflight_status_records'),
                    "source_preflight_mirrored": True,
                },
                "longevity_adapter_status_work": {
                    "used": longevity_adapter_status_work,
                    "limit": _schema_limit_value(_LONGEVITY_SCHEMA_CONFIG, 'preflight_status_work'),
                    "source_preflight_mirrored": True,
                },
                "longevity_adapter_serialized_lower_bound_bytes": {
                    "used": longevity_adapter_serialized_lower_bound,
                    "limit": _schema_limit_value(_LONGEVITY_SCHEMA_CONFIG, 'serialized_lower_bound_bytes'),
                    "source_preflight_mirrored": True,
                    "conservative_lower_bound": True,
                },
            })
        if has_regenerative:
            resource_usage.update({
                "regenerative_candidate_scopes": {
                    "used": regenerative_candidate_scopes,
                    "limit": _schema_limit_value(_REGENERATIVE_SCHEMA_CONFIG, 'candidate_scopes'),
                    "native_usage_mirrored_per_source": True,
                },
                "regenerative_selector_occurrences": {
                    "used": work["regenerative"]["selector_occurrences"],
                    "limit": _schema_limit_value(_REGENERATIVE_SCHEMA_CONFIG, 'selector_occurrences'),
                    "charged_before_occurrence_filtering": True,
                },
                "regenerative_selector_gap_work": {
                    "used": work["regenerative"]["selector_gap_work"],
                    "limit": _schema_limit_value(_REGENERATIVE_SCHEMA_CONFIG, 'selector_gap_work'),
                    "charged_before_occurrence_filtering": True,
                },
                "regenerative_adapter_status_records": {
                    "used": regenerative_adapter_status_records,
                    "limit": _schema_limit_value(_REGENERATIVE_SCHEMA_CONFIG, 'preflight_status_records'),
                    "source_preflight_mirrored": True,
                },
                "regenerative_adapter_status_work": {
                    "used": regenerative_adapter_status_work,
                    "limit": _schema_limit_value(_REGENERATIVE_SCHEMA_CONFIG, 'preflight_status_work'),
                    "source_preflight_mirrored": True,
                },
                "regenerative_adapter_serialized_lower_bound_bytes": {
                    "used": regenerative_adapter_serialized_lower_bound,
                    "limit": _schema_limit_value(_REGENERATIVE_SCHEMA_CONFIG, 'serialized_lower_bound_bytes'),
                    "source_preflight_mirrored": True,
                    "conservative_lower_bound": True,
                },
                "regenerative_adapter_categories": {
                    "source_preflight_mirrored": True,
                    "resource_bound_keys": sorted({
                        key for item in regenerative_adapter_resources for key in item
                    }),
                },
                "regenerative_projected_coverage_bytes": {
                    "used": projected_cov_count,
                    "limit": DECLARED_MAX_OUTPUT_BYTES,
                    "charged_before_coverage_expansion": True,
                    "conservative_upper_bound": True,
                },
                "regenerative_projected_serialized_output_bytes": {
                    "used": projected_total_count,
                    "limit": DECLARED_MAX_OUTPUT_BYTES,
                    "charged_before_coverage_expansion": True,
                    "conservative_upper_bound": True,
                },
            })
        if has_combination:
            resource_usage.update({
                "combination_candidate_scopes": {
                    "used": combination_candidate_scopes,
                    "limit": _schema_limit_value(_COMBINATION_SCHEMA_CONFIG, 'candidate_scopes'),
                    "native_usage_mirrored_per_source": True,
                },
                "combination_selector_occurrences": {
                    "used": work["combination"]["selector_occurrences"],
                    "limit": _schema_limit_value(_COMBINATION_SCHEMA_CONFIG, 'selector_occurrences'),
                    "charged_before_occurrence_filtering": True,
                },
                "combination_selector_gap_work": {
                    "used": work["combination"]["selector_gap_work"],
                    "limit": _schema_limit_value(_COMBINATION_SCHEMA_CONFIG, 'selector_gap_work'),
                    "charged_before_occurrence_filtering": True,
                },
                "combination_adapter_status_records": {
                    "used": combination_adapter_status_records,
                    "limit": _schema_limit_value(_COMBINATION_SCHEMA_CONFIG, 'preflight_status_records'),
                    "source_preflight_mirrored": True,
                },
                "combination_adapter_status_work": {
                    "used": combination_adapter_status_work,
                    "limit": _schema_limit_value(_COMBINATION_SCHEMA_CONFIG, 'preflight_status_work'),
                    "source_preflight_mirrored": True,
                },
                "combination_adapter_serialized_lower_bound_bytes": {
                    "used": combination_adapter_serialized_lower_bound,
                    "limit": _schema_limit_value(_COMBINATION_SCHEMA_CONFIG, 'serialized_lower_bound_bytes'),
                    "source_preflight_mirrored": True,
                    "conservative_lower_bound": True,
                },
                "combination_adapter_categories": {
                    "source_preflight_mirrored": True,
                    "resource_bound_keys": sorted({
                        key for item in combination_adapter_resources for key in item
                    }),
                },
                "combination_projected_coverage_bytes": {
                    "used": projected_cov_count,
                    "limit": DECLARED_MAX_OUTPUT_BYTES,
                    "charged_before_coverage_expansion": True,
                    "conservative_upper_bound": True,
                },
                "combination_projected_serialized_output_bytes": {
                    "used": projected_total_count,
                    "limit": DECLARED_MAX_OUTPUT_BYTES,
                    "charged_before_coverage_expansion": True,
                    "conservative_upper_bound": True,
                },
            })
        if has_genomic:
            resource_usage.update({
                "genomic_candidate_scopes": {
                    "used": genomic_candidate_scopes,
                    "limit": _schema_limit_value(_GENOMIC_SCHEMA_CONFIG, 'candidate_scopes'),
                    "native_usage_mirrored_per_source": True,
                },
                "genomic_selector_occurrences": {
                    "used": work["genomic"]["selector_occurrences"],
                    "limit": _schema_limit_value(_GENOMIC_SCHEMA_CONFIG, 'selector_occurrences'),
                    "charged_before_occurrence_filtering": True,
                },
                "genomic_selector_gap_work": {
                    "used": work["genomic"]["selector_gap_work"],
                    "limit": _schema_limit_value(_GENOMIC_SCHEMA_CONFIG, 'selector_gap_work'),
                    "charged_before_occurrence_filtering": True,
                },
                "genomic_adapter_status_records": {
                    "used": genomic_adapter_status_records,
                    "limit": _schema_limit_value(_GENOMIC_SCHEMA_CONFIG, 'preflight_status_records'),
                    "source_preflight_mirrored": True,
                },
                "genomic_adapter_status_work": {
                    "used": genomic_adapter_status_work,
                    "limit": _schema_limit_value(_GENOMIC_SCHEMA_CONFIG, 'preflight_status_work'),
                    "source_preflight_mirrored": True,
                },
                "genomic_adapter_serialized_lower_bound_bytes": {
                    "used": genomic_adapter_serialized_lower_bound,
                    "limit": _schema_limit_value(_GENOMIC_SCHEMA_CONFIG, 'serialized_lower_bound_bytes'),
                    "source_preflight_mirrored": True,
                    "conservative_lower_bound": True,
                },
                "genomic_adapter_categories": {
                    "source_preflight_mirrored": True,
                    "resource_bound_keys": sorted({
                        key for item in genomic_adapter_resources for key in item
                    }),
                },
                "genomic_projected_coverage_bytes": {
                    "used": projected_cov_count,
                    "limit": _schema_limit_value(_GENOMIC_SCHEMA_CONFIG, 'projected_output_bytes'),
                    "charged_before_coverage_expansion": True,
                    "conservative_upper_bound": True,
                },
                "genomic_projected_serialized_output_bytes": {
                    "used": projected_total_count,
                    "limit": _schema_limit_value(_GENOMIC_SCHEMA_CONFIG, 'projected_output_bytes'),
                    "charged_before_coverage_expansion": True,
                    "conservative_upper_bound": True,
                },
            })
        if has_delivery:
            resource_usage.update({
                "delivery_candidate_scopes": {
                    "used": delivery_candidate_scopes,
                    "limit": _schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'candidate_scopes'),
                    "native_usage_mirrored_per_source": True,
                },
                "delivery_selector_occurrences": {
                    "used": work["delivery"]["selector_occurrences"],
                    "limit": _schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'selector_occurrences'),
                    "charged_before_occurrence_filtering": True,
                },
                "delivery_selector_gap_work": {
                    "used": work["delivery"]["selector_gap_work"],
                    "limit": _schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'selector_gap_work'),
                    "charged_before_occurrence_filtering": True,
                },
                "delivery_adapter_status_records": {
                    "used": delivery_adapter_status_records,
                    "limit": _schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'preflight_status_records'),
                    "source_preflight_mirrored": True,
                },
                "delivery_adapter_status_work": {
                    "used": delivery_adapter_status_work,
                    "limit": _schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'preflight_status_work'),
                    "source_preflight_mirrored": True,
                },
                "delivery_adapter_serialized_lower_bound_bytes": {
                    "used": delivery_adapter_serialized_lower_bound,
                    "limit": _schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'serialized_lower_bound_bytes'),
                    "source_preflight_mirrored": True,
                    "conservative_lower_bound": True,
                },
                "delivery_adapter_categories": {
                    "source_preflight_mirrored": True,
                    "resource_bound_keys": sorted({
                        key for item in delivery_adapter_resources for key in item
                    }),
                },
                "delivery_projected_coverage_bytes": {
                    "used": projected_cov_count,
                    "limit": _schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'projected_output_bytes'),
                    "charged_before_coverage_expansion": True,
                    "conservative_upper_bound": True,
                },
                "delivery_projected_serialized_output_bytes": {
                    "used": projected_total_count,
                    "limit": _schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'projected_output_bytes'),
                    "charged_before_coverage_expansion": True,
                    "conservative_upper_bound": True,
                },
            })
        return resource_usage

    regenerative_projected_coverage_bytes = 0
    regenerative_projected_serialized_output_bytes = 0
    combination_projected_coverage_bytes = 0
    combination_projected_serialized_output_bytes = 0
    genomic_projected_coverage_bytes = 0
    genomic_projected_serialized_output_bytes = 0
    delivery_projected_coverage_bytes = 0
    delivery_projected_serialized_output_bytes = 0
    if has_regenerative or has_combination or has_genomic or has_delivery:
        projected_coverage_bytes, projected_serialized_output_bytes, _ = (
            _project_composed_report_bytes(
                claims,
                sources,
                ledger_id,
                request_bytes,
                aggregate_report_bytes,
                total_requirements,
                active_nonclaims,
                limitations,
                compatibilities,
                build_resource_usage,
                _schema_limit_value(_DELIVERY_SCHEMA_CONFIG, 'projected_output_bytes') if has_delivery else (
                    _schema_limit_value(_GENOMIC_SCHEMA_CONFIG, 'projected_output_bytes') if has_genomic else MAX_OUTPUT_BYTES
                ),
            )
        )
        if has_regenerative:
            regenerative_projected_coverage_bytes = projected_coverage_bytes
            regenerative_projected_serialized_output_bytes = projected_serialized_output_bytes
        if has_combination:
            combination_projected_coverage_bytes = projected_coverage_bytes
            combination_projected_serialized_output_bytes = projected_serialized_output_bytes
        if has_genomic:
            genomic_projected_coverage_bytes = projected_coverage_bytes
            genomic_projected_serialized_output_bytes = projected_serialized_output_bytes
        if has_delivery:
            delivery_projected_coverage_bytes = projected_coverage_bytes
            delivery_projected_serialized_output_bytes = projected_serialized_output_bytes
    coverage_records: list[dict[str, Any]] = []
    conflicts: list[dict[str, Any]] = []
    claim_records: list[dict[str, Any]] = []
    for claim in claims:
        claim_coverage: list[dict[str, Any]] = []
        claim_conflicts: list[dict[str, Any]] = []
        involved_sources: set[str] = set()
        for requirement_index, requirement in enumerate(claim["requirements"], start=1):
            requirement_id = f"requirement_{requirement_index:04d}"
            coverage, conflict = _coverage_for_requirement(
                claim, requirement, requirement_id, sources, immune_work, reproductive_work, plant_work, longevity_work, regenerative_work, combination_work, genomic_work, delivery_work,
            )
            claim_coverage.append(coverage)
            if conflict is not None:
                claim_conflicts.append(conflict)
            involved_sources.update(ref["source_id"] for ref in coverage["source_refs"])
        claim_records.append(_finalize_claim_record(claim, claim_coverage, claim_conflicts, compatibilities))
        coverage_records.extend(claim_coverage)
        conflicts.extend(claim_conflicts)
    coverage_records.sort(key=lambda item: item["coverage_id"])
    conflicts.sort(key=lambda item: item["conflict_id"])
    resource_usage = build_resource_usage(
        delivery_projected_coverage_bytes if has_delivery else (
            combination_projected_coverage_bytes if has_combination else (
                regenerative_projected_coverage_bytes if has_regenerative else genomic_projected_coverage_bytes
            )
        ),
        delivery_projected_serialized_output_bytes if has_delivery else (
            combination_projected_serialized_output_bytes if has_combination else (
                regenerative_projected_serialized_output_bytes if has_regenerative else genomic_projected_serialized_output_bytes
            )
        ),
        {
            "immune": immune_work,
            "reproductive": reproductive_work,
            "plant": plant_work,
            "longevity": longevity_work,
            "regenerative": regenerative_work,
            "combination": combination_work,
            "genomic": genomic_work,
            "delivery": delivery_work,
        },
    )
    return {
        "schema_id": SCHEMA_ID,
        "ledger_id": ledger_id,
        "composition": _composition_record(),
        "sources": sources,
        "compatibilities": compatibilities,
        "coverage": coverage_records,
        "conflicts": conflicts,
        "claims": claim_records,
        "readiness": _readiness_record(active_nonclaims),
        "resource_usage": resource_usage,
        "limitations": limitations,
    }


def _enforce_schema_aggregate_preflight(
    resources: Sequence[Mapping[str, Any]], config: Mapping[str, Any],
) -> None:
    label = config["aggregate_label"]
    status_limit = _limit_value(config["status_records"])
    status_records = sum(item["preflight_status_records"]["used"] for item in resources)
    if status_records > status_limit:
        raise ValueError(f"aggregate {label} adapter status records exceed {status_limit}")
    work_limit = _limit_value(config["status_work"])
    status_work = sum(item["preflight_status_work"]["used"] for item in resources)
    if status_work > work_limit:
        raise ValueError(f"aggregate {label} adapter status work exceeds {work_limit}")
    serialized_limit = _limit_value(config["serialized_bound"])
    serialized_lower_bound = sum(item["serialized_lower_bound_bytes"]["used"] for item in resources)
    if serialized_lower_bound > serialized_limit:
        raise ValueError(f"aggregate {label} adapter serialized lower bound exceeds {serialized_limit}")
    for key, limit_name in config.get("aggregate_resource_limits", {}).items():
        used = sum(item[key]["used"] for item in resources)
        limit = _limit_value(limit_name)
        if used > limit:
            raise ValueError(f"aggregate {label} adapter {key} exceeds {limit}")
    nesting_name = config.get("json_nesting")
    if nesting_name is not None:
        nesting_limit = _limit_value(nesting_name)
        max_nesting = max((item["json_nesting"]["used"] for item in resources), default=0)
        if max_nesting > nesting_limit:
            raise ValueError(f"aggregate {label} adapter json_nesting exceeds {nesting_limit}")


def _enforce_longevity_aggregate_preflight(resources: Sequence[Mapping[str, Any]]) -> None:
    _enforce_schema_aggregate_preflight(resources, _LONGEVITY_SCHEMA_CONFIG)


def _enforce_regenerative_aggregate_preflight(resources: Sequence[Mapping[str, Any]]) -> None:
    _enforce_schema_aggregate_preflight(resources, _REGENERATIVE_SCHEMA_CONFIG)


def _enforce_combination_aggregate_preflight(resources: Sequence[Mapping[str, Any]]) -> None:
    _enforce_schema_aggregate_preflight(resources, _COMBINATION_SCHEMA_CONFIG)


def _enforce_genomic_aggregate_preflight(resources: Sequence[Mapping[str, Any]]) -> None:
    _enforce_schema_aggregate_preflight(resources, _GENOMIC_SCHEMA_CONFIG)


def _enforce_delivery_aggregate_preflight(resources: Sequence[Mapping[str, Any]]) -> None:
    _enforce_schema_aggregate_preflight(resources, _DELIVERY_SCHEMA_CONFIG)


def compose_safety_evidence_ledger(request_path: str | Path) -> dict[str, Any]:
    """Load one request and compose a deterministic report without side effects."""
    resolved_request = Path(request_path).resolve(strict=True)
    request_raw = _read_regular_bounded(resolved_request, MAX_REQUEST_BYTES, "cross-model safety ledger request")
    request_document = _parse_json(request_raw, "cross-model safety ledger request")
    ledger_id, report_entries, claims, total_requirements = _canonical_request(request_document)
    request_root = resolved_request.parent
    source_items = []
    longevity_plans = []
    regenerative_plans = []
    combination_plans = []
    genomic_plans = []
    delivery_plans = []
    aggregate_bytes = 0
    for entry in report_entries:
        raw, pin = _resolve_report(request_root, entry)
        aggregate_bytes += len(raw)
        report_document = _parse_report_json(raw, f"report {entry['source_id']}")
        if not isinstance(report_document, Mapping):
            raise ValueError(f"report {entry['source_id']} must be a JSON object")
        if report_document.get("schema_id") == LONGEVITY_AGING_EMPIRICAL_SCHEMA:
            plan = _adapt_longevity_aging_empirical(
                entry["source_id"], report_document, pin, entry["scope_id"], _preflight_only=True,
            )
            source_items.append((entry, plan, report_document, raw))
            longevity_plans.append((plan, report_document))
        elif report_document.get("schema_id") == REGENERATIVE_REPAIR_EMPIRICAL_SCHEMA:
            plan = _adapt_regenerative_repair_empirical(
                entry["source_id"], report_document, pin, entry["scope_id"], _preflight_only=True,
            )
            source_items.append((entry, plan, report_document, raw))
            regenerative_plans.append((plan, report_document))
        elif report_document.get("schema_id") == COMBINATION_INTERACTION_EMPIRICAL_SCHEMA:
            plan = _adapt_combination_interaction_empirical(
                entry["source_id"], report_document, pin, entry["scope_id"],
                _preflight_only=True, _accounting_only=True,
            )
            source_items.append((entry, plan, report_document, raw))
            combination_plans.append((plan, report_document))
        elif report_document.get("schema_id") == GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA:
            plan = _adapt_genomic_instability_oncogenic_empirical(
                entry["source_id"], report_document, pin, entry["scope_id"],
                _preflight_only=True, _accounting_only=True,
            )
            source_items.append((entry, plan, report_document, raw))
            genomic_plans.append((plan, report_document))
        elif report_document.get("schema_id") == DELIVERY_CELL_COVERAGE_EMPIRICAL_SCHEMA:
            plan = _adapt_delivery_cell_coverage_empirical(
                entry["source_id"], report_document, pin, entry["scope_id"],
                _preflight_only=True, _accounting_only=True, _raw_bytes=raw,
            )
            source_items.append((entry, plan, report_document, raw))
            delivery_plans.append((plan, report_document, raw))
        else:
            source_items.append((
                entry,
                _adapt_source(
                    entry["source_id"], report_document, pin, entry["scope_id"], _raw_bytes=raw,
                ),
                report_document,
                raw,
            ))
    _enforce_longevity_aggregate_preflight([
        plan["resource_usage"] for plan, _report_document in longevity_plans
    ])
    _enforce_regenerative_aggregate_preflight([
        plan["resource_usage"] for plan, _report_document in regenerative_plans
    ])
    _enforce_combination_aggregate_preflight([
        plan["resource_usage"] for plan, _report_document in combination_plans
    ])
    _enforce_genomic_aggregate_preflight([
        plan["resource_usage"] for plan, _report_document in genomic_plans
    ])
    _enforce_delivery_aggregate_preflight([
        plan["resource_usage"] for plan, _report_document, _raw in delivery_plans
    ])
    for plan, report_document in combination_plans:
        _adapt_combination_interaction_empirical(
            plan["source_id"], report_document, pin=plan["pin"],
            scope_id=plan["scope_id"], _preflight_only=True, _cached_plan=plan,
        )
    for plan, report_document in genomic_plans:
        _adapt_genomic_instability_oncogenic_empirical(
            plan["source_id"], report_document, pin=plan["pin"],
            scope_id=plan["scope_id"], _preflight_only=True, _cached_plan=plan,
        )
    for plan, report_document, raw in delivery_plans:
        _adapt_delivery_cell_coverage_empirical(
            plan["source_id"], report_document, pin=plan["pin"],
            scope_id=plan["scope_id"], _preflight_only=True, _cached_plan=plan,
            _raw_bytes=raw,
        )
    _enforce_combination_aggregate_preflight([
        plan["resource_usage"] for plan, _report_document in combination_plans
    ])
    _enforce_genomic_aggregate_preflight([
        plan["resource_usage"] for plan, _report_document in genomic_plans
    ])
    _enforce_delivery_aggregate_preflight([
        plan["resource_usage"] for plan, _report_document, _raw in delivery_plans
    ])
    sources = [
        _adapt_delivery_cell_coverage_empirical(
            entry["source_id"], report_document, pin=item["pin"], scope_id=entry["scope_id"],
            _cached_plan=item, _raw_bytes=raw,
        ) if item.get("_delivery_plan") else _adapt_genomic_instability_oncogenic_empirical(
            entry["source_id"], report_document, pin=item["pin"], scope_id=entry["scope_id"],
            _cached_plan=item,
        ) if item.get("_genomic_plan") else _adapt_combination_interaction_empirical(
            entry["source_id"], report_document, pin=item["pin"], scope_id=entry["scope_id"],
            _cached_plan=item,
        ) if item.get("_combination_plan") else _adapt_regenerative_repair_empirical(
            entry["source_id"], report_document, pin=item["pin"], scope_id=entry["scope_id"],
            _cached_plan=item,
        ) if item.get("_regenerative_plan") else _adapt_longevity_aging_empirical(
            entry["source_id"], report_document, pin=item["pin"], scope_id=entry["scope_id"],
            _cached_plan=item,
        ) if item.get("_longevity_plan") else item
        for entry, item, report_document, raw in source_items
    ]
    return _compose(
        ledger_id,
        sources,
        claims,
        len(request_raw),
        aggregate_bytes,
        total_requirements,
    )


def _strict_json_serialized_size(
    value: Any,
    level: int = 0,
    canonical_number=_canonical_regenerative_number,
) -> int:
    """Exact UTF-8 byte size of _encode_exposure_aware(value) without the trailing newline."""
    token_cache: dict[str, int] = {}
    container_cache: dict[tuple[int, int], int] = {}

    def token_size(text: str) -> int:
        cached = token_cache.get(text)
        if cached is None:
            cached = len(json.dumps(text, allow_nan=False).encode("utf-8"))
            if len(text) <= 512:
                token_cache[text] = cached
        return cached

    def emit_size(item: Any, depth: int) -> int:
        if item is None:
            return 4
        if item is True:
            return 4
        if item is False:
            return 5
        if isinstance(item, Decimal):
            return len(canonical_number(item).encode("utf-8"))
        if type(item) is int:
            return len(str(item))
        if type(item) is float:
            return len(json.dumps(item, allow_nan=False).encode("utf-8"))
        if isinstance(item, str):
            return token_size(item)
        if isinstance(item, Mapping):
            cache_key = (id(item), depth)
            cached = container_cache.get(cache_key)
            if cached is not None:
                return cached
            if any(not isinstance(key, str) for key in item):
                raise ValueError("cross-model safety ledger object keys must be strings")
            if not item:
                return 2
            total = 2
            for index, key in enumerate(sorted(item)):
                if index:
                    total += 2
                total += 2 * (depth + 1)
                total += token_size(key)
                total += 2
                total += emit_size(item[key], depth + 1)
            total += 1 + 2 * depth + 1
            container_cache[cache_key] = total
            return total
        if isinstance(item, Sequence) and not isinstance(item, (str, bytes, bytearray)):
            cache_key = (id(item), depth)
            cached = container_cache.get(cache_key)
            if cached is not None:
                return cached
            if not item:
                return 2
            total = 2
            for index, child in enumerate(item):
                if index:
                    total += 2
                total += 2 * (depth + 1)
                total += emit_size(child, depth + 1)
            total += 1 + 2 * depth + 1
            container_cache[cache_key] = total
            return total
        raise ValueError(f"unsupported cross-model safety ledger value type: {type(item).__name__}")

    return emit_size(value, level)


def _regenerative_raw_lifecycle_item_count(document: Mapping[str, Any], limit: int) -> int:
    count = 0
    withdrawal = document.get("withdrawal_design")
    if isinstance(withdrawal, Mapping):
        count += 1
        supports = withdrawal.get("temporary_supports")
        if isinstance(supports, Sequence) and not isinstance(supports, (str, bytes, bytearray)):
            count += len(supports)
            if count > limit:
                return count
        persistent = withdrawal.get("persistent_support_durability")
        if isinstance(persistent, Mapping):
            count += 1
            support_ids = persistent.get("persistent_support_ids")
            if isinstance(support_ids, Sequence) and not isinstance(support_ids, (str, bytes, bytearray)):
                count += len(support_ids)
                if count > limit:
                    return count
        if isinstance(withdrawal.get("implant_removal_event"), Mapping):
            count += 1
    if isinstance(document.get("reinjury_design"), Mapping):
        count += 1
    intervention = document.get("intervention")
    if isinstance(intervention, Mapping) and intervention.get("implant_id") is not None:
        count += 1
    for registry in ("observations", "adverse_records"):
        records = document.get(registry)
        if isinstance(records, Sequence) and not isinstance(records, (str, bytes, bytearray)):
            for record in records:
                if isinstance(record, Mapping):
                    support_ids = record.get("persistent_support_ids")
                    if isinstance(support_ids, Sequence) and not isinstance(support_ids, (str, bytes, bytearray)):
                        count += len(support_ids)
                        if count > limit:
                            return count
    return count


def _encode_exposure_aware(report: Mapping[str, Any], canonical_number=_canonical_exposure_number) -> bytes:
    """Encode participating native decimals exactly while retaining legacy float lexemes."""
    encoded = bytearray()

    def append(chunk: str | bytes) -> None:
        raw = chunk.encode("utf-8") if isinstance(chunk, str) else chunk
        if len(encoded) + len(raw) > MAX_OUTPUT_BYTES:
            raise ValueError(f"cross-model safety ledger exceeds {MAX_OUTPUT_BYTES} serialized bytes")
        encoded.extend(raw)

    def emit(value: Any, level: int) -> None:
        if value is None:
            append("null")
        elif value is True:
            append("true")
        elif value is False:
            append("false")
        elif isinstance(value, Decimal):
            append(canonical_number(value))
        elif type(value) is int:
            append(str(value))
        elif type(value) is float:
            append(json.dumps(value, allow_nan=False))
        elif isinstance(value, str):
            append(json.dumps(value, allow_nan=False))
        elif isinstance(value, Mapping):
            if any(not isinstance(key, str) for key in value):
                raise ValueError("cross-model safety ledger object keys must be strings")
            if not value:
                append("{}")
                return
            append("{\n")
            for index, key in enumerate(sorted(value)):
                if index:
                    append(",\n")
                append(" " * (2 * (level + 1)))
                append(json.dumps(key))
                append(": ")
                emit(value[key], level + 1)
            append("\n" + " " * (2 * level) + "}")
        elif isinstance(value, Sequence) and not isinstance(value, (str, bytes, bytearray)):
            if not value:
                append("[]")
                return
            append("[\n")
            for index, item in enumerate(value):
                if index:
                    append(",\n")
                append(" " * (2 * (level + 1)))
                emit(item, level + 1)
            append("\n" + " " * (2 * level) + "]")
        else:
            raise ValueError(f"unsupported cross-model safety ledger value type: {type(value).__name__}")

    emit(report, 0)
    append("\n")
    return bytes(encoded)


def encode_safety_evidence_ledger(report: Mapping[str, Any]) -> bytes:
    """Encode bounded deterministic sorted strict-finite JSON plus one newline."""
    sources = report.get("sources", ())
    has_exposure = isinstance(sources, Sequence) and any(
        isinstance(source, Mapping) and source.get("schema_id") == ORGANISMAL_EXPOSURE_EMPIRICAL_SCHEMA
        for source in sources
    )
    has_immune = isinstance(sources, Sequence) and any(
        isinstance(source, Mapping) and source.get("schema_id") == IMMUNE_PATHOLOGY_EMPIRICAL_SCHEMA
        for source in sources
    )
    has_reproductive = isinstance(sources, Sequence) and any(
        isinstance(source, Mapping) and source.get("schema_id") == REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_SCHEMA
        for source in sources
    )
    has_plant = isinstance(sources, Sequence) and any(
        isinstance(source, Mapping) and source.get("schema_id") == PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_SCHEMA
        for source in sources
    )
    has_longevity = isinstance(sources, Sequence) and any(
        isinstance(source, Mapping) and source.get("schema_id") == LONGEVITY_AGING_EMPIRICAL_SCHEMA
        for source in sources
    )
    has_regenerative = isinstance(sources, Sequence) and any(
        isinstance(source, Mapping) and source.get("schema_id") == REGENERATIVE_REPAIR_EMPIRICAL_SCHEMA
        for source in sources
    )
    has_combination = isinstance(sources, Sequence) and any(
        isinstance(source, Mapping) and source.get("schema_id") == COMBINATION_INTERACTION_EMPIRICAL_SCHEMA
        for source in sources
    )
    has_genomic = isinstance(sources, Sequence) and any(
        isinstance(source, Mapping) and source.get("schema_id") == GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA
        for source in sources
    )
    has_delivery = isinstance(sources, Sequence) and any(
        isinstance(source, Mapping) and source.get("schema_id") == DELIVERY_CELL_COVERAGE_EMPIRICAL_SCHEMA
        for source in sources
    )
    if has_delivery:
        return _encode_exposure_aware(report, _canonical_delivery_number)
    if has_genomic:
        return _encode_exposure_aware(report, _canonical_genomic_number)
    if has_combination:
        return _encode_exposure_aware(report, _canonical_combination_number)
    if has_regenerative:
        return _encode_exposure_aware(report, _canonical_regenerative_number)
    if has_longevity:
        return _encode_exposure_aware(report, _canonical_longevity_number)
    if has_plant:
        return _encode_exposure_aware(report, _canonical_plant_number)
    if has_reproductive:
        return _encode_exposure_aware(report, _canonical_reproductive_number)
    if has_immune:
        return _encode_exposure_aware(report, _canonical_immune_number)
    if has_exposure:
        return _encode_exposure_aware(report)
    encoder = json.JSONEncoder(indent=2, sort_keys=True, allow_nan=False)
    encoded = bytearray()
    for chunk in encoder.iterencode(report):
        chunk_bytes = chunk.encode("utf-8")
        if len(encoded) + len(chunk_bytes) + 1 > MAX_OUTPUT_BYTES:
            raise ValueError(f"cross-model safety ledger exceeds {MAX_OUTPUT_BYTES} serialized bytes")
        encoded.extend(chunk_bytes)
    encoded.extend(b"\n")
    return bytes(encoded)


def write_safety_evidence_ledger_exclusive(path: str | Path, encoded: bytes) -> None:
    """Write through a same-directory temporary file and exclusive hard link."""
    target = Path(path)
    if target.exists():
        raise ValueError(f"Output path already exists; cross-model safety ledgers are append-only: {target}")
    target.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(dir=target.parent, prefix=f".{target.name}.", suffix=".tmp")
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(encoded)
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(temporary_name, 0o644)
        try:
            os.link(temporary_name, target)
        except FileExistsError as error:
            raise ValueError(f"Output path already exists; cross-model safety ledgers are append-only: {target}") from error
    finally:
        Path(temporary_name).unlink(missing_ok=True)
