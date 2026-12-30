"""Compatibility facade over the modular ``baseevidence.ledger`` package."""

from __future__ import annotations

import json
import os
import sys
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path
from typing import Any

from . import (
    _strict_json,
    combination_interaction_empirical,
    delivery_cell_coverage_empirical,
    genomic_instability_oncogenic_empirical,
    immune_pathology_empirical,
    longevity_aging_empirical,
    organismal_exposure_empirical,
    pigmentation_empirical,
    plant_regeneration_generational_empirical,
    regenerative_repair_empirical,
    reproductive_developmental_empirical,
)
from .ledger.adapters.empirical_early import (
    adapt_chromatin_multiomic_empirical,
    adapt_clonal_spatial_empirical,
    adapt_immune_pathology_empirical,
    adapt_organismal_exposure_empirical,
    adapt_organismal_function_empirical,
    adapt_pigmentation_empirical,
)
from .ledger.adapters.empirical_genomic_delivery import (
    _DELIVERY_IDENTIFIER_CACHE_REQUIRED_KEYS,
    _GENOMIC_IDENTIFIER_CACHE_REQUIRED_KEYS,
    _canonical_delivery_json,
    _canonical_delivery_number,
    _canonical_genomic_json,
    _canonical_genomic_number,
    _delivery_context_id,
    _delivery_identifier_cache_digest,
    _delivery_occurrence_identifier_digest,
    _delivery_raw_structural_work,
    _delivery_source_fields,
    _delivery_source_parts,
    _delivery_source_result,
    _delivery_source_symbolic_size,
    _delivery_symbolic_object_size,
    _empty_delivery_identifier_cache,
    _empty_genomic_identifier_cache,
    _genomic_context_id,
    _genomic_identifier_cache_digest,
    _genomic_occurrence_identifier_digest,
    _genomic_raw_structural_work,
    _genomic_source_fields,
    _genomic_source_parts,
    _genomic_source_result,
    _genomic_source_symbolic_size,
    _genomic_symbolic_object_size,
    adapt_delivery_cell_coverage_empirical,
    adapt_genomic_instability_oncogenic_empirical,
    enforce_delivery_aggregate_preflight,
    enforce_genomic_aggregate_preflight,
)
from .ledger.adapters.empirical_genomic_delivery import (
    DELIVERY_SCHEMA_CONFIG as _DELIVERY_SCHEMA_CONFIG,
)
from .ledger.adapters.empirical_genomic_delivery import (
    GENOMIC_SCHEMA_CONFIG as _GENOMIC_SCHEMA_CONFIG,
)
from .ledger.adapters.empirical_genomic_delivery import _parse_delivery_raw_json as _pkg_parse_delivery_raw_json
from .ledger.adapters.empirical_lifecycle import (
    adapt_longevity_aging_empirical,
    adapt_plant_regeneration_generational_empirical,
    adapt_reproductive_developmental_empirical,
    enforce_longevity_aggregate_preflight,
)
from .ledger.adapters.empirical_regen_combo import (
    COMBINATION_SCHEMA_CONFIG as _COMBINATION_SCHEMA_CONFIG,
)
from .ledger.adapters.empirical_regen_combo import (
    REGENERATIVE_SCHEMA_CONFIG as _REGENERATIVE_SCHEMA_CONFIG,
)
from .ledger.adapters.empirical_regen_combo import (
    _canonical_combination_json,
    _canonical_combination_number,
    _canonical_regenerative_number,
    _combination_context_id,
    _combination_source_fields,
    _combination_source_parts,
    _combination_source_result,
    _combination_source_sizing_result,
    _combination_source_symbolic_size,
    _combination_symbolic_object_size,
    _regenerative_raw_lifecycle_item_count,
    _regenerative_raw_occurrence_work,
    _regenerative_source_result,
    adapt_combination_interaction_empirical,
    adapt_regenerative_repair_empirical,
    enforce_combination_aggregate_preflight,
    enforce_regenerative_aggregate_preflight,
)
from .ledger.adapters.empirical_regen_combo import _record_with_shared_status_list_size as _pkg_record_with_shared_status_list_size
from .ledger.adapters.simulators import (
    adapt_calibration,
    adapt_clonal,
    adapt_epigenetic,
    adapt_pigmentation,
    adapt_spatial,
)
from .ledger.composer import (
    _analyze_coverage_for_requirement as _pkg_analyze_coverage_for_requirement,
)
from .ledger.composer import (
    _compose as _pkg_compose,
)
from .ledger.composer import (
    _finalize_claim_record,
)
from .ledger.composer import (
    compose_safety_evidence_ledger as _pkg_compose_safety_evidence_ledger,
)
from .ledger.composer import (
    encode_safety_evidence_ledger as _pkg_encode_safety_evidence_ledger,
)
from .ledger.composer import (
    write_safety_evidence_ledger_exclusive as _pkg_write_safety_evidence_ledger_exclusive,
)
from .ledger.config import (
    DEFAULT_MAX_OUTPUT_BYTES,
    INPUT_SCHEMA_ID,
    INPUT_SCHEMA_ID_V2,
    SCHEMA_ID,
    SCHEMA_ID_V2,
    LedgerConfig,
)
from .ledger.helpers import (
    _bounded_repr,
    _coverage_eligibility_fields,
    _empirical_domain,
    _finite_float,
    _id_gap_strings,
    _keys,
    _mapping,
    _truncate_utf8,
    _unique_object,
)
from .ledger.helpers import _encode_exposure_aware as _pkg_encode_exposure_aware
from .ledger.helpers import _strict_json_serialized_size as _pkg_strict_json_serialized_size
from .ledger.registry import (
    _SELECTOR_ADMISSION_RULES,
    ADAPTER_REGISTRY,
    DOMAIN_TO_ADAPTER,
    NATIVE_DOMAINS,
    SUPPORTED_SCHEMAS,
)
from .ledger.registry import OPTIONAL_REQUIREMENT_SELECTOR_KINDS as _OPTIONAL_REQUIREMENT_SELECTOR_KINDS
from .ledger.request import (
    _canonical_request as _pkg_canonical_request,
)
from .ledger.request import (
    _default_loads_strict_json,
    _default_parse_json,
    _schema_scan_limits,
    parse_report_json_with_stats,
)
from .ledger.request import _resolve_report as _pkg_resolve_report
from .ledger.vocab import (
    CALIBRATION_DOMAINS,
    CALIBRATION_GATE_NAMES,
    CALIBRATION_SCHEMA,
    CHROMATIN_MULTIOMIC_EMPIRICAL_DOMAINS,
    CHROMATIN_MULTIOMIC_EMPIRICAL_SCHEMA,
    CLONAL_DOMAIN,
    CLONAL_SCHEMA,
    CLONAL_SPATIAL_EMPIRICAL_DOMAINS,
    CLONAL_SPATIAL_EMPIRICAL_SCHEMA,
    COMBINATION_INTERACTION_DOMAIN_LEDGER_KEYS,
    COMBINATION_INTERACTION_EMPIRICAL_ANALYSIS_KIND,
    COMBINATION_INTERACTION_EMPIRICAL_DOMAINS,
    COMBINATION_INTERACTION_EMPIRICAL_LIMITATIONS,
    COMBINATION_INTERACTION_EMPIRICAL_NONCLAIMS,
    COMBINATION_INTERACTION_EMPIRICAL_SCHEMA,
    COMBINATION_INTERACTION_SCOPE_KEY,
    COMBINATION_SELECTOR_KINDS,
    COMBINATION_SOURCE_LEVEL_SELECTOR_KINDS,
    DELIVERY_CELL_COVERAGE_DOMAIN_LEDGER_KEYS,
    DELIVERY_CELL_COVERAGE_EMPIRICAL_ANALYSIS_KIND,
    DELIVERY_CELL_COVERAGE_EMPIRICAL_DOMAINS,
    DELIVERY_CELL_COVERAGE_EMPIRICAL_LIMITATIONS,
    DELIVERY_CELL_COVERAGE_EMPIRICAL_NONCLAIMS,
    DELIVERY_CELL_COVERAGE_EMPIRICAL_SCHEMA,
    DELIVERY_CELL_COVERAGE_MAXIMUM_POSITIVE_CLAIM,
    DELIVERY_CELL_COVERAGE_SCOPE_KEY,
    DELIVERY_PLAN_BINDING_FIELD,
    DELIVERY_SELECTOR_KINDS,
    DELIVERY_SOURCE_LEVEL_SELECTOR_KINDS,
    EPIGENETIC_DOMAIN,
    EPIGENETIC_SCHEMA,
    GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_ANALYSIS_KIND,
    GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_DOMAINS,
    GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_LIMITATIONS,
    GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_NONCLAIMS,
    GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA,
    GENOMIC_INSTABILITY_ONCOGENIC_MAXIMUM_POSITIVE_CLAIM,
    GENOMIC_INSTABILITY_ONCOGENIC_SCOPE_KEY,
    GENOMIC_SELECTOR_KINDS,
    GENOMIC_SOURCE_LEVEL_SELECTOR_KINDS,
    IMMUNE_PATHOLOGY_EMPIRICAL_ANALYSIS_KIND,
    IMMUNE_PATHOLOGY_EMPIRICAL_DOMAINS,
    IMMUNE_PATHOLOGY_EMPIRICAL_LIMITATIONS,
    IMMUNE_PATHOLOGY_EMPIRICAL_NONCLAIMS,
    IMMUNE_PATHOLOGY_EMPIRICAL_SCHEMA,
    LIMITATIONS,
    LONGEVITY_AGING_DOMAIN_LEDGER_KEYS,
    LONGEVITY_AGING_EMPIRICAL_ANALYSIS_KIND,
    LONGEVITY_AGING_EMPIRICAL_DOMAINS,
    LONGEVITY_AGING_EMPIRICAL_LIMITATIONS,
    LONGEVITY_AGING_EMPIRICAL_NONCLAIMS,
    LONGEVITY_AGING_EMPIRICAL_SCHEMA,
    LONGEVITY_SELECTOR_KINDS,
    MEASURED_COMPLETE_STATUSES,
    NONCLAIMS,
    ORGANISMAL_EXPOSURE_EMPIRICAL_ANALYSIS_KIND,
    ORGANISMAL_EXPOSURE_EMPIRICAL_DOMAINS,
    ORGANISMAL_EXPOSURE_EMPIRICAL_LIMITATIONS,
    ORGANISMAL_EXPOSURE_EMPIRICAL_NONCLAIMS,
    ORGANISMAL_EXPOSURE_EMPIRICAL_SCHEMA,
    ORGANISMAL_FUNCTION_EMPIRICAL_DOMAINS,
    ORGANISMAL_FUNCTION_EMPIRICAL_SCHEMA,
    ORGANISMAL_LIMITATIONS,
    ORGANISMAL_NONCLAIMS,
    PIGMENTATION_DOMAINS,
    PIGMENTATION_EMPIRICAL_DOMAINS,
    PIGMENTATION_EMPIRICAL_LIMITATIONS,
    PIGMENTATION_EMPIRICAL_NONCLAIMS,
    PIGMENTATION_EMPIRICAL_SCHEMA,
    PIGMENTATION_GATE_NAMES,
    PIGMENTATION_SCHEMA,
    PLANT_REGENERATION_GENERATIONAL_DOMAIN_LEDGER_KEYS,
    PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_ANALYSIS_KIND,
    PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_DOMAINS,
    PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_LIMITATIONS,
    PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_NONCLAIMS,
    PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_SCHEMA,
    PLANT_SELECTOR_KINDS,
    REGENERATIVE_REPAIR_DOMAIN_LEDGER_KEYS,
    REGENERATIVE_REPAIR_EMPIRICAL_ANALYSIS_KIND,
    REGENERATIVE_REPAIR_EMPIRICAL_DOMAINS,
    REGENERATIVE_REPAIR_EMPIRICAL_LIMITATIONS,
    REGENERATIVE_REPAIR_EMPIRICAL_NONCLAIMS,
    REGENERATIVE_REPAIR_EMPIRICAL_SCHEMA,
    REGENERATIVE_REPAIR_SCOPE_KEY,
    REGENERATIVE_SELECTOR_KINDS,
    REGENERATIVE_SOURCE_LEVEL_SELECTOR_KINDS,
    REPRODUCTIVE_DEVELOPMENTAL_DOMAIN_LEDGER_KEYS,
    REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_ANALYSIS_KIND,
    REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_DOMAINS,
    REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_LIMITATIONS,
    REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_NONCLAIMS,
    REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_SCHEMA,
    REPRODUCTIVE_SELECTOR_KINDS,
    SHA256_RE,
    SPATIAL_DOMAIN,
    SPATIAL_SCHEMA,
    STATUS_PRECEDENCE,
)

_DEFAULT_CFG = LedgerConfig()

# Core bounds (kept at module scope so tests can mock.patch.object(ledger_module, "MAX_*", ...))
MAX_REQUEST_BYTES = _DEFAULT_CFG.max_request_bytes
MAX_REPORT_BYTES = _DEFAULT_CFG.max_report_bytes
MAX_AGGREGATE_REPORT_BYTES = _DEFAULT_CFG.max_aggregate_report_bytes
MAX_OUTPUT_BYTES = _DEFAULT_CFG.max_output_bytes
DECLARED_MAX_OUTPUT_BYTES = _DEFAULT_CFG.declared_max_output_bytes
MAX_JSON_NESTING = _DEFAULT_CFG.max_json_nesting
MAX_PROVISIONAL_JSON_NODES = _DEFAULT_CFG.max_provisional_json_nodes
MAX_PROVISIONAL_JSON_STRING_BYTES = _DEFAULT_CFG.max_provisional_json_string_bytes
MAX_REPORTS = _DEFAULT_CFG.max_reports
MAX_REPORTS_V2 = _DEFAULT_CFG.max_reports_v2
MAX_CLAIMS = _DEFAULT_CFG.max_claims
MAX_REQUIREMENTS_PER_CLAIM = _DEFAULT_CFG.max_requirements_per_claim
MAX_TOTAL_REQUIREMENTS = _DEFAULT_CFG.max_total_requirements
MAX_IDS_PER_KIND = _DEFAULT_CFG.max_ids_per_kind
MAX_SOURCE_PAIRS = _DEFAULT_CFG.max_source_pairs
MAX_GAPS_RETAINED = _DEFAULT_CFG.max_gaps_retained
READ_CHUNK_BYTES = _DEFAULT_CFG.read_chunk_bytes

MAX_IMMUNE_CANDIDATE_SCOPES = _DEFAULT_CFG.max_immune_candidate_scopes
MAX_IMMUNE_SELECTOR_OCCURRENCES = _DEFAULT_CFG.max_immune_selector_occurrences
MAX_IMMUNE_GAP_WORK = _DEFAULT_CFG.max_immune_gap_work

MAX_REPRODUCTIVE_CANDIDATE_SCOPES = _DEFAULT_CFG.max_reproductive_candidate_scopes
MAX_REPRODUCTIVE_SELECTOR_OCCURRENCES = _DEFAULT_CFG.max_reproductive_selector_occurrences
MAX_REPRODUCTIVE_SELECTOR_GAP_WORK = _DEFAULT_CFG.max_reproductive_selector_gap_work

MAX_PLANT_CANDIDATE_SCOPES = _DEFAULT_CFG.max_plant_candidate_scopes
MAX_PLANT_SELECTOR_OCCURRENCES = _DEFAULT_CFG.max_plant_selector_occurrences
MAX_PLANT_SELECTOR_GAP_WORK = _DEFAULT_CFG.max_plant_selector_gap_work

MAX_LONGEVITY_CANDIDATE_SCOPES = _DEFAULT_CFG.max_longevity_candidate_scopes
MAX_LONGEVITY_SELECTOR_OCCURRENCES = _DEFAULT_CFG.max_longevity_selector_occurrences
MAX_LONGEVITY_SELECTOR_GAP_WORK = _DEFAULT_CFG.max_longevity_selector_gap_work
MAX_LONGEVITY_ADAPTER_STATUS_RECORDS = _DEFAULT_CFG.max_longevity_adapter_status_records
MAX_LONGEVITY_ADAPTER_STATUS_WORK = _DEFAULT_CFG.max_longevity_adapter_status_work
MAX_LONGEVITY_ADAPTER_SERIALIZED_BYTES = _DEFAULT_CFG.max_longevity_adapter_serialized_bytes
_LONGEVITY_ADAPTER_MIN_STATUS_BYTES = _DEFAULT_CFG.longevity_adapter_min_status_bytes

MAX_REGENERATIVE_CANDIDATE_SCOPES = _DEFAULT_CFG.max_regenerative_candidate_scopes
MAX_REGENERATIVE_SELECTOR_OCCURRENCES = _DEFAULT_CFG.max_regenerative_selector_occurrences
MAX_REGENERATIVE_SELECTOR_GAP_WORK = _DEFAULT_CFG.max_regenerative_selector_gap_work
MAX_REGENERATIVE_ADAPTER_STATUS_RECORDS = _DEFAULT_CFG.max_regenerative_adapter_status_records
MAX_REGENERATIVE_ADAPTER_STATUS_WORK = _DEFAULT_CFG.max_regenerative_adapter_status_work
MAX_REGENERATIVE_ADAPTER_SERIALIZED_BYTES = _DEFAULT_CFG.max_regenerative_adapter_serialized_bytes
_REGENERATIVE_ADAPTER_MIN_STATUS_BYTES = _DEFAULT_CFG.regenerative_adapter_min_status_bytes
MAX_REGENERATIVE_SOURCE_BYTES = _DEFAULT_CFG.max_regenerative_source_bytes
MAX_REGENERATIVE_JSON_NODES = _DEFAULT_CFG.max_regenerative_json_nodes
MAX_REGENERATIVE_JSON_NESTING = _DEFAULT_CFG.max_regenerative_json_nesting
MAX_REGENERATIVE_JSON_STRING_BYTES = _DEFAULT_CFG.max_regenerative_json_string_bytes
MAX_REGENERATIVE_OCCURRENCES = _DEFAULT_CFG.max_regenerative_occurrences
MAX_REGENERATIVE_COMPARISONS = _DEFAULT_CFG.max_regenerative_comparisons
MAX_REGENERATIVE_UNIT_COMPONENTS = _DEFAULT_CFG.max_regenerative_unit_components
MAX_REGENERATIVE_SITES_WOUNDS = _DEFAULT_CFG.max_regenerative_sites_wounds
MAX_REGENERATIVE_COHORTS_STRATA = _DEFAULT_CFG.max_regenerative_cohorts_strata
MAX_REGENERATIVE_MODALITY_BATCH_QC = _DEFAULT_CFG.max_regenerative_modality_batch_qc
MAX_REGENERATIVE_SCHEDULE_TERMINAL = _DEFAULT_CFG.max_regenerative_schedule_terminal
MAX_REGENERATIVE_SUPPORT_EPISODES = _DEFAULT_CFG.max_regenerative_support_episodes
MAX_REGENERATIVE_MIRRORS = _DEFAULT_CFG.max_regenerative_mirrors
MAX_REGENERATIVE_ANALYSIS_DENOMINATORS = _DEFAULT_CFG.max_regenerative_analysis_denominators
MAX_REGENERATIVE_RAW_LIFECYCLE_ITEMS = _DEFAULT_CFG.max_regenerative_raw_lifecycle_items
MAX_REGENERATIVE_RAW_LIFECYCLE_REPLICATION_WORK = _DEFAULT_CFG.max_regenerative_raw_lifecycle_replication_work
MAX_REGENERATIVE_SERIALIZED_MARGIN_BYTES = _DEFAULT_CFG.max_regenerative_serialized_margin_bytes

MAX_COMBINATION_CANDIDATE_SCOPES = _DEFAULT_CFG.max_combination_candidate_scopes
MAX_COMBINATION_SELECTOR_OCCURRENCES = _DEFAULT_CFG.max_combination_selector_occurrences
MAX_COMBINATION_SELECTOR_GAP_WORK = _DEFAULT_CFG.max_combination_selector_gap_work
MAX_COMBINATION_ADAPTER_STATUS_RECORDS = _DEFAULT_CFG.max_combination_adapter_status_records
MAX_COMBINATION_ADAPTER_STATUS_WORK = _DEFAULT_CFG.max_combination_adapter_status_work
MAX_COMBINATION_ADAPTER_SERIALIZED_BYTES = _DEFAULT_CFG.max_combination_adapter_serialized_bytes
MAX_COMBINATION_SOURCE_BYTES = _DEFAULT_CFG.max_combination_source_bytes
MAX_COMBINATION_JSON_NODES = _DEFAULT_CFG.max_combination_json_nodes
MAX_COMBINATION_JSON_NESTING = _DEFAULT_CFG.max_combination_json_nesting
MAX_COMBINATION_JSON_STRING_BYTES = _DEFAULT_CFG.max_combination_json_string_bytes
MAX_COMBINATION_OCCURRENCES = _DEFAULT_CFG.max_combination_occurrences
MAX_COMBINATION_COMPARISONS = _DEFAULT_CFG.max_combination_comparisons
MAX_COMBINATION_UNIT_COMPONENTS = _DEFAULT_CFG.max_combination_unit_components
MAX_COMBINATION_ARMS_STRATA = _DEFAULT_CFG.max_combination_arms_strata
MAX_COMBINATION_REQUIREMENTS_SCHEDULES = _DEFAULT_CFG.max_combination_requirements_schedules
MAX_COMBINATION_ASSAY_QC = _DEFAULT_CFG.max_combination_assay_qc
MAX_COMBINATION_OBSERVATIONS_ADVERSE = _DEFAULT_CFG.max_combination_observations_adverse
MAX_COMBINATION_MIRRORS = _DEFAULT_CFG.max_combination_mirrors
MAX_COMBINATION_RAW_REGISTRY_ITEMS = _DEFAULT_CFG.max_combination_raw_registry_items
MAX_COMBINATION_RAW_STRUCTURE_WORK = _DEFAULT_CFG.max_combination_raw_structure_work
MAX_COMBINATION_SERIALIZED_MARGIN_BYTES = _DEFAULT_CFG.max_combination_serialized_margin_bytes

MAX_GENOMIC_CANDIDATE_SCOPES = _DEFAULT_CFG.max_genomic_candidate_scopes
MAX_GENOMIC_SELECTOR_OCCURRENCES = _DEFAULT_CFG.max_genomic_selector_occurrences
MAX_GENOMIC_SELECTOR_GAP_WORK = _DEFAULT_CFG.max_genomic_selector_gap_work
MAX_GENOMIC_ADAPTER_STATUS_RECORDS = _DEFAULT_CFG.max_genomic_adapter_status_records
MAX_GENOMIC_ADAPTER_STATUS_WORK = _DEFAULT_CFG.max_genomic_adapter_status_work
MAX_GENOMIC_ADAPTER_SERIALIZED_BYTES = _DEFAULT_CFG.max_genomic_adapter_serialized_bytes
MAX_GENOMIC_OUTPUT_BYTES = _DEFAULT_CFG.max_genomic_output_bytes
MAX_GENOMIC_SOURCE_BYTES = _DEFAULT_CFG.max_genomic_source_bytes
MAX_GENOMIC_JSON_NODES = _DEFAULT_CFG.max_genomic_json_nodes
MAX_GENOMIC_JSON_NESTING = _DEFAULT_CFG.max_genomic_json_nesting
MAX_GENOMIC_JSON_STRING_BYTES = _DEFAULT_CFG.max_genomic_json_string_bytes
MAX_GENOMIC_OCCURRENCES = _DEFAULT_CFG.max_genomic_occurrences
MAX_GENOMIC_COMPARISONS = _DEFAULT_CFG.max_genomic_comparisons
MAX_GENOMIC_CLONE_WORK = _DEFAULT_CFG.max_genomic_clone_work
MAX_GENOMIC_LESION_WORK = _DEFAULT_CFG.max_genomic_lesion_work
MAX_GENOMIC_UNITS_ASSIGNMENTS = _DEFAULT_CFG.max_genomic_units_assignments
MAX_GENOMIC_ARMS_STRATA = _DEFAULT_CFG.max_genomic_arms_strata
MAX_GENOMIC_REQUIREMENTS_SCHEDULES = _DEFAULT_CFG.max_genomic_requirements_schedules
MAX_GENOMIC_ASSAY_QC = _DEFAULT_CFG.max_genomic_assay_qc
MAX_GENOMIC_OBSERVATIONS = _DEFAULT_CFG.max_genomic_observations
MAX_GENOMIC_MIRRORS = _DEFAULT_CFG.max_genomic_mirrors
MAX_GENOMIC_RAW_REGISTRY_ITEMS = _DEFAULT_CFG.max_genomic_raw_registry_items
MAX_GENOMIC_RAW_STRUCTURE_WORK = _DEFAULT_CFG.max_genomic_raw_structure_work
MAX_GENOMIC_SERIALIZED_MARGIN_BYTES = _DEFAULT_CFG.max_genomic_serialized_margin_bytes

MAX_DELIVERY_CANDIDATE_SCOPES = _DEFAULT_CFG.max_delivery_candidate_scopes
MAX_DELIVERY_SELECTOR_OCCURRENCES = _DEFAULT_CFG.max_delivery_selector_occurrences
MAX_DELIVERY_SELECTOR_GAP_WORK = _DEFAULT_CFG.max_delivery_selector_gap_work
MAX_DELIVERY_ADAPTER_STATUS_RECORDS = _DEFAULT_CFG.max_delivery_adapter_status_records
MAX_DELIVERY_ADAPTER_STATUS_WORK = _DEFAULT_CFG.max_delivery_adapter_status_work
MAX_DELIVERY_ADAPTER_SERIALIZED_BYTES = _DEFAULT_CFG.max_delivery_adapter_serialized_bytes
MAX_DELIVERY_OUTPUT_BYTES = _DEFAULT_CFG.max_delivery_output_bytes
MAX_DELIVERY_SOURCE_BYTES = _DEFAULT_CFG.max_delivery_source_bytes
MAX_DELIVERY_JSON_NODES = _DEFAULT_CFG.max_delivery_json_nodes
MAX_DELIVERY_JSON_NESTING = _DEFAULT_CFG.max_delivery_json_nesting
MAX_DELIVERY_JSON_STRING_BYTES = _DEFAULT_CFG.max_delivery_json_string_bytes
MAX_DELIVERY_OCCURRENCES = _DEFAULT_CFG.max_delivery_occurrences
MAX_DELIVERY_COMPARISONS = _DEFAULT_CFG.max_delivery_comparisons
MAX_DELIVERY_UNITS_ASSIGNMENTS = _DEFAULT_CFG.max_delivery_units_assignments
MAX_DELIVERY_ARMS_STRATA = _DEFAULT_CFG.max_delivery_arms_strata
MAX_DELIVERY_REQUIREMENTS_SCHEDULES = _DEFAULT_CFG.max_delivery_requirements_schedules
MAX_DELIVERY_ASSAY_QC = _DEFAULT_CFG.max_delivery_assay_qc
MAX_DELIVERY_OBSERVATIONS = _DEFAULT_CFG.max_delivery_observations
MAX_DELIVERY_INVENTORY_RECORDS = _DEFAULT_CFG.max_delivery_inventory_records
MAX_DELIVERY_RAW_REGISTRY_ITEMS = _DEFAULT_CFG.max_delivery_raw_registry_items
MAX_DELIVERY_RAW_STRUCTURE_WORK = _DEFAULT_CFG.max_delivery_raw_structure_work
MAX_DELIVERY_SERIALIZED_MARGIN_BYTES = _DEFAULT_CFG.max_delivery_serialized_margin_bytes

_REPORT_SCHEMA_REGISTRY: dict[str, dict[str, Any]] = {
    sid: dict(adapter.schema_config)
    for sid, adapter in ADAPTER_REGISTRY.items()
    if adapter.schema_config is not None
}

_FACADE = sys.modules[__name__]


def _default_hook(fn: Callable[..., Any]) -> Callable[..., Any]:
    fn._is_ledger_default = True  # type: ignore[attr-defined]
    return fn


# Legacy validator hooks (patchable on this facade module or owning module by tests)
@_default_hook
def _validate_pigmentation_empirical_report(report: Any, **kwargs: Any) -> dict[str, Any]:
    return pigmentation_empirical._validate_emitted_report(report, **kwargs)


@_default_hook
def _validate_organismal_exposure_empirical_report(report: Any, **kwargs: Any) -> dict[str, Any]:
    return organismal_exposure_empirical._validate_emitted_report(report, **kwargs)


@_default_hook
def _validate_immune_pathology_empirical_report(report: Any, **kwargs: Any) -> dict[str, Any]:
    return immune_pathology_empirical._validate_emitted_report(report, **kwargs)


@_default_hook
def _validate_reproductive_developmental_empirical_report(report: Any, **kwargs: Any) -> dict[str, Any]:
    return reproductive_developmental_empirical._validate_emitted_report(report, **kwargs)


@_default_hook
def _validate_plant_regeneration_generational_empirical_report(report: Any, **kwargs: Any) -> dict[str, Any]:
    return plant_regeneration_generational_empirical._validate_emitted_report(report, **kwargs)


@_default_hook
def _validate_longevity_aging_empirical_report(report: Any, **kwargs: Any) -> dict[str, Any]:
    return longevity_aging_empirical._validate_emitted_report(report, **kwargs)


@_default_hook
def _validate_regenerative_repair_empirical_report(report: Any, **kwargs: Any) -> dict[str, Any]:
    return regenerative_repair_empirical._validate_emitted_report(report, **kwargs)


@_default_hook
def _validate_combination_interaction_empirical_report(report: Any, **kwargs: Any) -> dict[str, Any]:
    return combination_interaction_empirical._validate_emitted_report(report, **kwargs)


@_default_hook
def _validate_genomic_instability_oncogenic_empirical_report(report: Any, **kwargs: Any) -> dict[str, Any]:
    return genomic_instability_oncogenic_empirical._validate_emitted_report(report, **kwargs)


@_default_hook
def _validate_delivery_cell_coverage_empirical_report(report: Any, **kwargs: Any) -> dict[str, Any]:
    return delivery_cell_coverage_empirical._validate_emitted_report(report, **kwargs)


for _imported_hook_name in (
    "_coverage_eligibility_fields",
    "_empirical_domain",
    "_delivery_raw_structural_work",
    "_genomic_raw_structural_work",
    "_regenerative_raw_lifecycle_item_count",
    "_regenerative_raw_occurrence_work",
    "_delivery_source_result",
    "_genomic_source_result",
    "_combination_source_result",
    "_regenerative_source_result",
    "_delivery_source_symbolic_size",
    "_genomic_source_symbolic_size",
    "_combination_source_symbolic_size",
    "_delivery_context_id",
    "_genomic_context_id",
    "_combination_context_id",
    "_delivery_identifier_cache_digest",
    "_genomic_identifier_cache_digest",
    "_delivery_occurrence_identifier_digest",
    "_genomic_occurrence_identifier_digest",
    "_canonical_delivery_number",
    "_canonical_genomic_number",
    "_canonical_combination_number",
    "_canonical_regenerative_number",
):
    _fn = globals()[_imported_hook_name]
    _fn._is_ledger_default = True  # type: ignore[attr-defined]


@_default_hook
def _loads_strict_json(
    raw: bytes,
    name: str,
    *,
    parse_float: Callable[[str], Any] = _finite_float,
    parse_int: Callable[[str], Any] | None = None,
) -> Any:
    return _default_loads_strict_json(raw, name, parse_float=parse_float, parse_int=parse_int)


@_default_hook
def _parse_json(raw: bytes, name: str) -> Any:
    cfg = LedgerConfig.from_module(_FACADE)
    return _default_parse_json(raw, name, max_nesting=cfg.max_json_nesting)


def _report_raw_json_stats(raw: bytes, name: str) -> tuple[int, int, int, str | None]:
    cfg = LedgerConfig.from_module(_FACADE)
    seen_schema: list[str | None] = [None]

    def on_root_schema_id(schema_id: str) -> Mapping[str, Any]:
        seen_schema[0] = schema_id
        label, max_nest, max_nodes, max_str_bytes, _mode = _schema_scan_limits(schema_id, cfg)
        return {
            "label": label,
            "max_nesting": max_nest,
            "max_nodes": max_nodes,
            "max_string_bytes": max_str_bytes,
        }

    stats = _strict_json.parse_bounded_json(
        raw,
        label=name,
        max_nesting=cfg.max_json_nesting,
        max_nodes=cfg.max_provisional_json_nodes,
        max_string_bytes=cfg.max_provisional_json_string_bytes,
        max_int_digits=None,
        max_decimal_digits=None,
        count_leaf_depth=True,
        on_root_schema_id=on_root_schema_id,
        prescan_only=True,
    )
    return stats.nodes, stats.max_depth, stats.string_bytes, stats.schema_id


def _parse_report_json(raw: bytes, name: str) -> Any:
    cfg = LedgerConfig.from_module(_FACADE)
    doc, _stats = parse_report_json_with_stats(
        raw,
        name,
        config=cfg,
        facade=_FACADE,
        default_parse_json=_parse_json,
        default_loads_strict_json=_loads_strict_json,
    )
    return doc


@_default_hook
def _parse_delivery_raw_json(raw: bytes) -> Any:
    cfg = LedgerConfig.from_module(_FACADE)
    return _pkg_parse_delivery_raw_json(raw, max_nesting=cfg.max_json_nesting)


@_default_hook
def _resolve_report(root: Path, entry: Mapping[str, Any]) -> tuple[bytes, dict[str, Any]]:
    cfg = LedgerConfig.from_module(_FACADE)
    return _pkg_resolve_report(root, entry, config=cfg)


@_default_hook
def _canonical_request(
    document: Any,
) -> tuple[str, list[dict[str, Any]], list[dict[str, Any]], int]:
    cfg = LedgerConfig.from_module(_FACADE)
    return _pkg_canonical_request(document, config=cfg)


@_default_hook
def _strict_json_serialized_size(
    value: Any,
    level: int = 0,
    canonical_number: Callable[[Any], str] = _strict_json.canonical_number,
    *,
    compact: bool = False,
) -> int:
    return _pkg_strict_json_serialized_size(value, level, canonical_number, compact=compact)


@_default_hook
def _encode_exposure_aware(
    report: Mapping[str, Any],
    canonical_number: Callable[[Any], str] = _strict_json.canonical_number,
    *,
    max_bytes: int | None = None,
    compact: bool = False,
) -> bytes:
    cfg = LedgerConfig.from_module(_FACADE)
    limit = cfg.max_output_bytes if max_bytes is None else max_bytes
    return _pkg_encode_exposure_aware(
        report, canonical_number, max_bytes=limit, compact=compact,
    )


@_default_hook
def _record_with_shared_status_list_size(
    record: Mapping[str, Any],
    level: int,
    status_bytes_sum: int,
    status_count: int,
    canonical_number: Callable[[Any], str] = _canonical_regenerative_number,
) -> int:
    return _pkg_record_with_shared_status_list_size(
        record, level, status_bytes_sum, status_count, canonical_number,
        serialized_size_fn=_strict_json_serialized_size,
    )


def _adapt_longevity_aging_empirical(
    source_id: str,
    document: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    _preflight_only: bool = False,
    _cached_plan: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    cfg = LedgerConfig.from_module(_FACADE)
    return adapt_longevity_aging_empirical(
        source_id, document, pin, scope_id,
        _preflight_only=_preflight_only, _cached_plan=_cached_plan,
        config=cfg, facade=_FACADE,
    )


def _adapt_regenerative_repair_empirical(
    source_id: str,
    document: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    _preflight_only: bool = False,
    _cached_plan: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    cfg = LedgerConfig.from_module(_FACADE)
    return adapt_regenerative_repair_empirical(
        source_id, document, pin, scope_id,
        _preflight_only=_preflight_only, _cached_plan=_cached_plan,
        config=cfg, facade=_FACADE,
    )


def _adapt_combination_interaction_empirical(
    source_id: str,
    document: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    _preflight_only: bool = False,
    _cached_plan: Mapping[str, Any] | None = None,
    _accounting_only: bool = False,
) -> dict[str, Any]:
    cfg = LedgerConfig.from_module(_FACADE)
    return adapt_combination_interaction_empirical(
        source_id, document, pin, scope_id,
        _preflight_only=_preflight_only, _cached_plan=_cached_plan,
        _accounting_only=_accounting_only, config=cfg, facade=_FACADE,
    )


def _adapt_genomic_instability_oncogenic_empirical(
    source_id: str,
    document: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    _preflight_only: bool = False,
    _cached_plan: Mapping[str, Any] | None = None,
    _accounting_only: bool = False,
) -> dict[str, Any]:
    cfg = LedgerConfig.from_module(_FACADE)
    return adapt_genomic_instability_oncogenic_empirical(
        source_id, document, pin, scope_id,
        _preflight_only=_preflight_only, _cached_plan=_cached_plan,
        _accounting_only=_accounting_only, config=cfg, facade=_FACADE,
    )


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
    cfg = LedgerConfig.from_module(_FACADE)
    return adapt_delivery_cell_coverage_empirical(
        source_id, document, pin, scope_id,
        _preflight_only=_preflight_only, _cached_plan=_cached_plan,
        _accounting_only=_accounting_only, _internal_validated_plan=_internal_validated_plan,
        _raw_bytes=_raw_bytes, config=cfg, facade=_FACADE,
    )


@_default_hook
def _adapt_source(
    source_id: str,
    document: Any,
    pin: Mapping[str, Any],
    scope_id: str,
    *,
    _raw_bytes: bytes | None = None,
) -> dict[str, Any]:
    cfg = LedgerConfig.from_module(_FACADE)
    report = _mapping(document, f"source {source_id}")
    schema_id = report.get("schema_id")
    if not isinstance(schema_id, str) or schema_id not in ADAPTER_REGISTRY:
        raise ValueError(f"source {source_id} has unsupported report schema_id: {_bounded_repr(schema_id)}")
    if schema_id == DELIVERY_CELL_COVERAGE_EMPIRICAL_SCHEMA:
        return _adapt_delivery_cell_coverage_empirical(
            source_id, report, pin, scope_id, _raw_bytes=_raw_bytes,
        )
    if schema_id == GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA:
        return _adapt_genomic_instability_oncogenic_empirical(source_id, report, pin, scope_id)
    if schema_id == COMBINATION_INTERACTION_EMPIRICAL_SCHEMA:
        return _adapt_combination_interaction_empirical(source_id, report, pin, scope_id)
    if schema_id == REGENERATIVE_REPAIR_EMPIRICAL_SCHEMA:
        return _adapt_regenerative_repair_empirical(source_id, report, pin, scope_id)
    if schema_id == LONGEVITY_AGING_EMPIRICAL_SCHEMA:
        return _adapt_longevity_aging_empirical(source_id, report, pin, scope_id)
    adapter = ADAPTER_REGISTRY[schema_id]
    return adapter.adapt_source(source_id, report, pin, scope_id, config=cfg, facade=_FACADE)


def _enforce_longevity_aggregate_preflight(resources: Sequence[Mapping[str, Any]]) -> None:
    enforce_longevity_aggregate_preflight(resources, LedgerConfig.from_module(_FACADE))


def _enforce_regenerative_aggregate_preflight(resources: Sequence[Mapping[str, Any]]) -> None:
    enforce_regenerative_aggregate_preflight(resources, LedgerConfig.from_module(_FACADE))


def _enforce_combination_aggregate_preflight(resources: Sequence[Mapping[str, Any]]) -> None:
    enforce_combination_aggregate_preflight(resources, LedgerConfig.from_module(_FACADE))


def _enforce_genomic_aggregate_preflight(resources: Sequence[Mapping[str, Any]]) -> None:
    enforce_genomic_aggregate_preflight(resources, LedgerConfig.from_module(_FACADE))


def _enforce_delivery_aggregate_preflight(resources: Sequence[Mapping[str, Any]]) -> None:
    enforce_delivery_aggregate_preflight(resources, LedgerConfig.from_module(_FACADE))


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
    work = {
        "immune": immune_work,
        "reproductive": reproductive_work,
        "plant": plant_work if plant_work is not None else {"selector_occurrences": 0, "selector_gap_work": 0},
        "longevity": longevity_work if longevity_work is not None else {"selector_occurrences": 0, "selector_gap_work": 0},
        "regenerative": regenerative_work if regenerative_work is not None else {"selector_occurrences": 0, "selector_gap_work": 0},
        "combination": combination_work if combination_work is not None else {"selector_occurrences": 0, "selector_gap_work": 0},
        "genomic": genomic_work if genomic_work is not None else {"selector_occurrences": 0, "selector_gap_work": 0},
        "delivery": delivery_work if delivery_work is not None else {"selector_occurrences": 0, "selector_gap_work": 0},
    }
    cfg = LedgerConfig.from_module(_FACADE)
    return _pkg_analyze_coverage_for_requirement(
        claim,
        requirement,
        requirement_id,
        sources,
        work,
        lightweight=lightweight,
        context_size_cache=context_size_cache,
        status_account=status_account,
        config=cfg,
        facade=_FACADE,
    )


@_default_hook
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
        claim,
        requirement,
        requirement_id,
        sources,
        immune_work,
        reproductive_work,
        plant_work,
        longevity_work,
        regenerative_work,
        combination_work,
        genomic_work,
        delivery_work,
    )


@_default_hook
def _compose(
    ledger_id: str,
    sources: list[dict[str, Any]],
    claims: list[dict[str, Any]],
    request_bytes: int,
    aggregate_report_bytes: int,
    total_requirements: int,
) -> dict[str, Any]:
    cfg = LedgerConfig.from_module(_FACADE)
    return _pkg_compose(
        ledger_id,
        sources,
        claims,
        request_bytes,
        aggregate_report_bytes,
        total_requirements,
        config=cfg,
        facade=_FACADE,
    )


def compose_safety_evidence_ledger(request_path: str | Path) -> dict[str, Any]:
    """Load one request and compose a deterministic report without side effects."""
    return _pkg_compose_safety_evidence_ledger(request_path, facade=_FACADE)


def encode_safety_evidence_ledger(report: Mapping[str, Any]) -> bytes:
    """Encode a composed cross-model safety ledger report canonically."""
    return _pkg_encode_safety_evidence_ledger(report, facade=_FACADE)


def write_safety_evidence_ledger_exclusive(
    output_path: str | Path,
    report: Mapping[str, Any],
) -> None:
    """Encode canonically and write exclusively without clobbering existing outputs."""
    _pkg_write_safety_evidence_ledger_exclusive(output_path, report, facade=_FACADE)

__all__ = [
    "ADAPTER_REGISTRY",
    "CALIBRATION_DOMAINS",
    "CALIBRATION_GATE_NAMES",
    "CALIBRATION_SCHEMA",
    "CHROMATIN_MULTIOMIC_EMPIRICAL_DOMAINS",
    "CHROMATIN_MULTIOMIC_EMPIRICAL_SCHEMA",
    "CLONAL_DOMAIN",
    "CLONAL_SCHEMA",
    "CLONAL_SPATIAL_EMPIRICAL_DOMAINS",
    "CLONAL_SPATIAL_EMPIRICAL_SCHEMA",
    "COMBINATION_INTERACTION_DOMAIN_LEDGER_KEYS",
    "COMBINATION_INTERACTION_EMPIRICAL_ANALYSIS_KIND",
    "COMBINATION_INTERACTION_EMPIRICAL_DOMAINS",
    "COMBINATION_INTERACTION_EMPIRICAL_LIMITATIONS",
    "COMBINATION_INTERACTION_EMPIRICAL_NONCLAIMS",
    "COMBINATION_INTERACTION_EMPIRICAL_SCHEMA",
    "COMBINATION_INTERACTION_SCOPE_KEY",
    "COMBINATION_SELECTOR_KINDS",
    "COMBINATION_SOURCE_LEVEL_SELECTOR_KINDS",
    "DEFAULT_MAX_OUTPUT_BYTES",
    "DELIVERY_CELL_COVERAGE_DOMAIN_LEDGER_KEYS",
    "DELIVERY_CELL_COVERAGE_EMPIRICAL_ANALYSIS_KIND",
    "DELIVERY_CELL_COVERAGE_EMPIRICAL_DOMAINS",
    "DELIVERY_CELL_COVERAGE_EMPIRICAL_LIMITATIONS",
    "DELIVERY_CELL_COVERAGE_EMPIRICAL_NONCLAIMS",
    "DELIVERY_CELL_COVERAGE_EMPIRICAL_SCHEMA",
    "DELIVERY_CELL_COVERAGE_MAXIMUM_POSITIVE_CLAIM",
    "DELIVERY_CELL_COVERAGE_SCOPE_KEY",
    "DELIVERY_PLAN_BINDING_FIELD",
    "DELIVERY_SELECTOR_KINDS",
    "DELIVERY_SOURCE_LEVEL_SELECTOR_KINDS",
    "DOMAIN_TO_ADAPTER",
    "EPIGENETIC_DOMAIN",
    "EPIGENETIC_SCHEMA",
    "GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_ANALYSIS_KIND",
    "GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_DOMAINS",
    "GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_LIMITATIONS",
    "GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_NONCLAIMS",
    "GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA",
    "GENOMIC_INSTABILITY_ONCOGENIC_MAXIMUM_POSITIVE_CLAIM",
    "GENOMIC_INSTABILITY_ONCOGENIC_SCOPE_KEY",
    "GENOMIC_SELECTOR_KINDS",
    "GENOMIC_SOURCE_LEVEL_SELECTOR_KINDS",
    "IMMUNE_PATHOLOGY_EMPIRICAL_ANALYSIS_KIND",
    "IMMUNE_PATHOLOGY_EMPIRICAL_DOMAINS",
    "IMMUNE_PATHOLOGY_EMPIRICAL_LIMITATIONS",
    "IMMUNE_PATHOLOGY_EMPIRICAL_NONCLAIMS",
    "IMMUNE_PATHOLOGY_EMPIRICAL_SCHEMA",
    "INPUT_SCHEMA_ID",
    "INPUT_SCHEMA_ID_V2",
    "LIMITATIONS",
    "LONGEVITY_AGING_DOMAIN_LEDGER_KEYS",
    "LONGEVITY_AGING_EMPIRICAL_ANALYSIS_KIND",
    "LONGEVITY_AGING_EMPIRICAL_DOMAINS",
    "LONGEVITY_AGING_EMPIRICAL_LIMITATIONS",
    "LONGEVITY_AGING_EMPIRICAL_NONCLAIMS",
    "LONGEVITY_AGING_EMPIRICAL_SCHEMA",
    "LONGEVITY_SELECTOR_KINDS",
    "MEASURED_COMPLETE_STATUSES",
    "NATIVE_DOMAINS",
    "NONCLAIMS",
    "ORGANISMAL_EXPOSURE_EMPIRICAL_ANALYSIS_KIND",
    "ORGANISMAL_EXPOSURE_EMPIRICAL_DOMAINS",
    "ORGANISMAL_EXPOSURE_EMPIRICAL_LIMITATIONS",
    "ORGANISMAL_EXPOSURE_EMPIRICAL_NONCLAIMS",
    "ORGANISMAL_EXPOSURE_EMPIRICAL_SCHEMA",
    "ORGANISMAL_FUNCTION_EMPIRICAL_DOMAINS",
    "ORGANISMAL_FUNCTION_EMPIRICAL_SCHEMA",
    "ORGANISMAL_LIMITATIONS",
    "ORGANISMAL_NONCLAIMS",
    "PIGMENTATION_DOMAINS",
    "PIGMENTATION_EMPIRICAL_DOMAINS",
    "PIGMENTATION_EMPIRICAL_LIMITATIONS",
    "PIGMENTATION_EMPIRICAL_NONCLAIMS",
    "PIGMENTATION_EMPIRICAL_SCHEMA",
    "PIGMENTATION_GATE_NAMES",
    "PIGMENTATION_SCHEMA",
    "PLANT_REGENERATION_GENERATIONAL_DOMAIN_LEDGER_KEYS",
    "PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_ANALYSIS_KIND",
    "PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_DOMAINS",
    "PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_LIMITATIONS",
    "PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_NONCLAIMS",
    "PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_SCHEMA",
    "PLANT_SELECTOR_KINDS",
    "REGENERATIVE_REPAIR_DOMAIN_LEDGER_KEYS",
    "REGENERATIVE_REPAIR_EMPIRICAL_ANALYSIS_KIND",
    "REGENERATIVE_REPAIR_EMPIRICAL_DOMAINS",
    "REGENERATIVE_REPAIR_EMPIRICAL_LIMITATIONS",
    "REGENERATIVE_REPAIR_EMPIRICAL_NONCLAIMS",
    "REGENERATIVE_REPAIR_EMPIRICAL_SCHEMA",
    "REGENERATIVE_REPAIR_SCOPE_KEY",
    "REGENERATIVE_SELECTOR_KINDS",
    "REGENERATIVE_SOURCE_LEVEL_SELECTOR_KINDS",
    "REPRODUCTIVE_DEVELOPMENTAL_DOMAIN_LEDGER_KEYS",
    "REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_ANALYSIS_KIND",
    "REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_DOMAINS",
    "REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_LIMITATIONS",
    "REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_NONCLAIMS",
    "REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_SCHEMA",
    "REPRODUCTIVE_SELECTOR_KINDS",
    "SCHEMA_ID",
    "SCHEMA_ID_V2",
    "SHA256_RE",
    "SPATIAL_DOMAIN",
    "SPATIAL_SCHEMA",
    "STATUS_PRECEDENCE",
    "SUPPORTED_SCHEMAS",
    "_COMBINATION_SCHEMA_CONFIG",
    "_DELIVERY_IDENTIFIER_CACHE_REQUIRED_KEYS",
    "_DELIVERY_SCHEMA_CONFIG",
    "_GENOMIC_IDENTIFIER_CACHE_REQUIRED_KEYS",
    "_GENOMIC_SCHEMA_CONFIG",
    "_OPTIONAL_REQUIREMENT_SELECTOR_KINDS",
    "_REGENERATIVE_SCHEMA_CONFIG",
    "_SELECTOR_ADMISSION_RULES",
    "_bounded_repr",
    "_canonical_combination_json",
    "_canonical_combination_number",
    "_canonical_delivery_json",
    "_canonical_delivery_number",
    "_canonical_genomic_json",
    "_canonical_genomic_number",
    "_canonical_regenerative_number",
    "_combination_context_id",
    "_combination_source_fields",
    "_combination_source_parts",
    "_combination_source_result",
    "_combination_source_sizing_result",
    "_combination_source_symbolic_size",
    "_combination_symbolic_object_size",
    "_coverage_eligibility_fields",
    "_delivery_context_id",
    "_delivery_identifier_cache_digest",
    "_delivery_occurrence_identifier_digest",
    "_delivery_raw_structural_work",
    "_delivery_source_fields",
    "_delivery_source_parts",
    "_delivery_source_result",
    "_delivery_source_symbolic_size",
    "_delivery_symbolic_object_size",
    "_empirical_domain",
    "_empty_delivery_identifier_cache",
    "_empty_genomic_identifier_cache",
    "_finalize_claim_record",
    "_finite_float",
    "_genomic_context_id",
    "_genomic_identifier_cache_digest",
    "_genomic_occurrence_identifier_digest",
    "_genomic_raw_structural_work",
    "_genomic_source_fields",
    "_genomic_source_parts",
    "_genomic_source_result",
    "_genomic_source_symbolic_size",
    "_genomic_symbolic_object_size",
    "_id_gap_strings",
    "_keys",
    "_mapping",
    "_regenerative_raw_lifecycle_item_count",
    "_regenerative_raw_occurrence_work",
    "_regenerative_source_result",
    "_truncate_utf8",
    "_unique_object",
    "adapt_calibration",
    "adapt_chromatin_multiomic_empirical",
    "adapt_clonal",
    "adapt_clonal_spatial_empirical",
    "adapt_epigenetic",
    "adapt_immune_pathology_empirical",
    "adapt_organismal_exposure_empirical",
    "adapt_organismal_function_empirical",
    "adapt_pigmentation",
    "adapt_pigmentation_empirical",
    "adapt_plant_regeneration_generational_empirical",
    "adapt_reproductive_developmental_empirical",
    "adapt_spatial",
    "compose_safety_evidence_ledger",
    "encode_safety_evidence_ledger",
    "json",
    "os",
    "write_safety_evidence_ledger_exclusive",
]
