"""Wave 28-29 empirical adapters (genomic instability/oncogenic, delivery cell coverage)."""

from __future__ import annotations

import copy
import hashlib
import math
from collections.abc import Callable, Mapping, MutableMapping, Sequence
from decimal import Decimal
from typing import Any

from baseevidence import (
    _strict_json,
    delivery_cell_coverage_empirical,
    genomic_instability_oncogenic_empirical,
)

from ..config import LedgerConfig, resolve_hook
from ..helpers import (
    _NATIVE_MEASURED_IDENTIFIER_STATUSES,
    SourcePlan,
    _bounded_key_sample,
    _bounded_repr,
    _cached_plan_current_report,
    _coverage_eligibility_fields,
    _empirical_domain,
    _json_exact_equal,
    _pointer_token,
    _raw_structural_work,
    _schema_context_id,
    _schema_json_stats,
    _schema_source_parts,
    _schema_source_result,
    _schema_symbolic_object_size,
    _sequence,
    _Sha256StreamingWriter,
    _strict_json_serialized_size,
    _string_array,
    _to_v2_compact_source,
    enforce_schema_aggregate_preflight,
)
from ..vocab import (
    DELIVERY_CELL_COVERAGE_EMPIRICAL_ANALYSIS_KIND,
    DELIVERY_CELL_COVERAGE_EMPIRICAL_DOMAINS,
    DELIVERY_CELL_COVERAGE_EMPIRICAL_NONCLAIMS,
    DELIVERY_CELL_COVERAGE_EMPIRICAL_SCHEMA,
    DELIVERY_CELL_COVERAGE_MAXIMUM_POSITIVE_CLAIM,
    DELIVERY_CELL_COVERAGE_SCOPE_KEY,
    DELIVERY_PLAN_BINDING_FIELD,
    DELIVERY_SELECTOR_KINDS,
    DELIVERY_SOURCE_LEVEL_SELECTOR_KINDS,
    EMPIRICAL_DELIVERY_D5,
    EMPIRICAL_DELIVERY_D6,
    EMPIRICAL_GENOMIC_D3,
    EMPIRICAL_GENOMIC_D5,
    EMPIRICAL_GENOMIC_D6,
    GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_ANALYSIS_KIND,
    GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_DOMAINS,
    GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_NONCLAIMS,
    GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA,
    GENOMIC_INSTABILITY_ONCOGENIC_MAXIMUM_POSITIVE_CLAIM,
    GENOMIC_INSTABILITY_ONCOGENIC_SCOPE_KEY,
    GENOMIC_SELECTOR_KINDS,
    GENOMIC_SOURCE_LEVEL_SELECTOR_KINDS,
    SHA256_RE,
)

_IDENTIFIER_CACHE_REQUIRED_KEYS = (
    "component_identifiers",
    "unit_base_identifiers",
    "unit_terminal_identifiers",
    "arm_analyzed_units",
    "unallocated_inventory",
)
_IDENTIFIER_CACHE_OBJECT_KEYS = (
    "component_identifiers",
    "unit_base_identifiers",
    "unit_terminal_identifiers",
    "arm_analyzed_units",
)
_GENOMIC_IDENTIFIER_CACHE_REQUIRED_KEYS = _IDENTIFIER_CACHE_REQUIRED_KEYS
_DELIVERY_IDENTIFIER_CACHE_REQUIRED_KEYS = _IDENTIFIER_CACHE_REQUIRED_KEYS

GENOMIC_SCHEMA_CONFIG: dict[str, Any] = {
    "raw_label": "genomic-instability",
    "aggregate_label": "genomic-instability/oncogenic",
    "resource_limits": {
        "source_bytes": "MAX_GENOMIC_SOURCE_BYTES",
        "json_nodes": "MAX_GENOMIC_JSON_NODES",
        "json_nesting": "MAX_GENOMIC_JSON_NESTING",
        "json_string_bytes": "MAX_GENOMIC_JSON_STRING_BYTES",
        "raw_registry_items": "MAX_GENOMIC_RAW_REGISTRY_ITEMS",
        "raw_structure_work": "MAX_GENOMIC_RAW_STRUCTURE_WORK",
        "candidate_scopes": "MAX_GENOMIC_CANDIDATE_SCOPES",
        "selector_occurrences": "MAX_GENOMIC_SELECTOR_OCCURRENCES",
        "selector_gap_work": "MAX_GENOMIC_SELECTOR_GAP_WORK",
        "occurrences": "MAX_GENOMIC_OCCURRENCES",
        "comparisons": "MAX_GENOMIC_COMPARISONS",
        "clone_work": "MAX_GENOMIC_CLONE_WORK",
        "lesion_work": "MAX_GENOMIC_LESION_WORK",
        "units_assignments": "MAX_GENOMIC_UNITS_ASSIGNMENTS",
        "arms_strata": "MAX_GENOMIC_ARMS_STRATA",
        "requirements_schedules": "MAX_GENOMIC_REQUIREMENTS_SCHEDULES",
        "assay_qc": "MAX_GENOMIC_ASSAY_QC",
        "observations": "MAX_GENOMIC_OBSERVATIONS",
        "mirrors": "MAX_GENOMIC_MIRRORS",
        "preflight_status_records": "MAX_GENOMIC_ADAPTER_STATUS_RECORDS",
        "preflight_status_work": "MAX_GENOMIC_ADAPTER_STATUS_WORK",
        "serialized_lower_bound_bytes": "MAX_GENOMIC_ADAPTER_SERIALIZED_BYTES",
        "projected_output_bytes": "MAX_GENOMIC_OUTPUT_BYTES",
    },
    "adapter_limits": (
        ("source_bytes", "MAX_GENOMIC_SOURCE_BYTES"),
        ("json_nodes", "MAX_GENOMIC_JSON_NODES"),
        ("json_nesting", "MAX_GENOMIC_JSON_NESTING"),
        ("json_string_bytes", "MAX_GENOMIC_JSON_STRING_BYTES"),
        ("raw_registry_items", "MAX_GENOMIC_RAW_REGISTRY_ITEMS"),
        ("raw_structure_work", "MAX_GENOMIC_RAW_STRUCTURE_WORK"),
        ("candidate_scopes", "MAX_GENOMIC_CANDIDATE_SCOPES"),
        ("occurrences", "MAX_GENOMIC_OCCURRENCES"),
        ("comparisons", "MAX_GENOMIC_COMPARISONS"),
        ("clone_work", "MAX_GENOMIC_CLONE_WORK"),
        ("lesion_work", "MAX_GENOMIC_LESION_WORK"),
        ("units_assignments", "MAX_GENOMIC_UNITS_ASSIGNMENTS"),
        ("arms_strata", "MAX_GENOMIC_ARMS_STRATA"),
        ("requirements_schedules", "MAX_GENOMIC_REQUIREMENTS_SCHEDULES"),
        ("assay_qc", "MAX_GENOMIC_ASSAY_QC"),
        ("observations", "MAX_GENOMIC_OBSERVATIONS"),
        ("mirrors", "MAX_GENOMIC_MIRRORS"),
        ("preflight_status_records", "MAX_GENOMIC_ADAPTER_STATUS_RECORDS"),
        ("preflight_status_work", "MAX_GENOMIC_ADAPTER_STATUS_WORK"),
        ("serialized_lower_bound_bytes", "MAX_GENOMIC_ADAPTER_SERIALIZED_BYTES"),
    ),
    "aggregate_resource_limits": {
        "source_bytes": "MAX_GENOMIC_SOURCE_BYTES",
        "json_nodes": "MAX_GENOMIC_JSON_NODES",
        "json_string_bytes": "MAX_GENOMIC_JSON_STRING_BYTES",
        "raw_registry_items": "MAX_GENOMIC_RAW_REGISTRY_ITEMS",
        "raw_structure_work": "MAX_GENOMIC_RAW_STRUCTURE_WORK",
        "candidate_scopes": "MAX_GENOMIC_CANDIDATE_SCOPES",
        "occurrences": "MAX_GENOMIC_OCCURRENCES",
        "comparisons": "MAX_GENOMIC_COMPARISONS",
        "clone_work": "MAX_GENOMIC_CLONE_WORK",
        "lesion_work": "MAX_GENOMIC_LESION_WORK",
        "units_assignments": "MAX_GENOMIC_UNITS_ASSIGNMENTS",
        "arms_strata": "MAX_GENOMIC_ARMS_STRATA",
        "requirements_schedules": "MAX_GENOMIC_REQUIREMENTS_SCHEDULES",
        "assay_qc": "MAX_GENOMIC_ASSAY_QC",
        "observations": "MAX_GENOMIC_OBSERVATIONS",
        "mirrors": "MAX_GENOMIC_MIRRORS",
    },
    "json_nodes": "MAX_GENOMIC_JSON_NODES",
    "json_nesting": "MAX_GENOMIC_JSON_NESTING",
    "json_string_bytes": "MAX_GENOMIC_JSON_STRING_BYTES",
    "raw_registry_items": "MAX_GENOMIC_RAW_REGISTRY_ITEMS",
    "raw_structure_work": "MAX_GENOMIC_RAW_STRUCTURE_WORK",
    "status_records": "MAX_GENOMIC_ADAPTER_STATUS_RECORDS",
    "status_work": "MAX_GENOMIC_ADAPTER_STATUS_WORK",
    "serialized_bound": "MAX_GENOMIC_ADAPTER_SERIALIZED_BYTES",
    "raw_validate_arm_ids": True,
    "raw_registry_keys": (
        "strata", "arms", "assignment_components", "units",
        "requirements", "assays", "qc_records", "observations", "inventory_records",
    ),
    "raw_occurrence_keys": ("observations", "inventory_records"),
}

DELIVERY_SCHEMA_CONFIG: dict[str, Any] = {
    "raw_label": "delivery-coverage",
    "aggregate_label": "delivery-coverage",
    "resource_limits": {
        "source_bytes": "MAX_DELIVERY_SOURCE_BYTES",
        "json_nodes": "MAX_DELIVERY_JSON_NODES",
        "json_nesting": "MAX_DELIVERY_JSON_NESTING",
        "json_string_bytes": "MAX_DELIVERY_JSON_STRING_BYTES",
        "raw_registry_items": "MAX_DELIVERY_RAW_REGISTRY_ITEMS",
        "raw_structure_work": "MAX_DELIVERY_RAW_STRUCTURE_WORK",
        "candidate_scopes": "MAX_DELIVERY_CANDIDATE_SCOPES",
        "selector_occurrences": "MAX_DELIVERY_SELECTOR_OCCURRENCES",
        "selector_gap_work": "MAX_DELIVERY_SELECTOR_GAP_WORK",
        "occurrences": "MAX_DELIVERY_OCCURRENCES",
        "comparisons": "MAX_DELIVERY_COMPARISONS",
        "units_assignments": "MAX_DELIVERY_UNITS_ASSIGNMENTS",
        "arms_strata": "MAX_DELIVERY_ARMS_STRATA",
        "requirements_schedules": "MAX_DELIVERY_REQUIREMENTS_SCHEDULES",
        "assay_qc": "MAX_DELIVERY_ASSAY_QC",
        "observations": "MAX_DELIVERY_OBSERVATIONS",
        "preflight_status_records": "MAX_DELIVERY_ADAPTER_STATUS_RECORDS",
        "preflight_status_work": "MAX_DELIVERY_ADAPTER_STATUS_WORK",
        "serialized_lower_bound_bytes": "MAX_DELIVERY_ADAPTER_SERIALIZED_BYTES",
        "projected_output_bytes": "MAX_DELIVERY_OUTPUT_BYTES",
    },
    "adapter_limits": (
        ("source_bytes", "MAX_DELIVERY_SOURCE_BYTES"),
        ("json_nodes", "MAX_DELIVERY_JSON_NODES"),
        ("json_nesting", "MAX_DELIVERY_JSON_NESTING"),
        ("json_string_bytes", "MAX_DELIVERY_JSON_STRING_BYTES"),
        ("raw_registry_items", "MAX_DELIVERY_RAW_REGISTRY_ITEMS"),
        ("raw_structure_work", "MAX_DELIVERY_RAW_STRUCTURE_WORK"),
        ("candidate_scopes", "MAX_DELIVERY_CANDIDATE_SCOPES"),
        ("occurrences", "MAX_DELIVERY_OCCURRENCES"),
        ("comparisons", "MAX_DELIVERY_COMPARISONS"),
        ("units_assignments", "MAX_DELIVERY_UNITS_ASSIGNMENTS"),
        ("arms_strata", "MAX_DELIVERY_ARMS_STRATA"),
        ("requirements_schedules", "MAX_DELIVERY_REQUIREMENTS_SCHEDULES"),
        ("assay_qc", "MAX_DELIVERY_ASSAY_QC"),
        ("observations", "MAX_DELIVERY_OBSERVATIONS"),
        ("preflight_status_records", "MAX_DELIVERY_ADAPTER_STATUS_RECORDS"),
        ("preflight_status_work", "MAX_DELIVERY_ADAPTER_STATUS_WORK"),
        ("serialized_lower_bound_bytes", "MAX_DELIVERY_ADAPTER_SERIALIZED_BYTES"),
    ),
    "aggregate_resource_limits": {
        "source_bytes": "MAX_DELIVERY_SOURCE_BYTES",
        "json_nodes": "MAX_DELIVERY_JSON_NODES",
        "json_string_bytes": "MAX_DELIVERY_JSON_STRING_BYTES",
        "raw_registry_items": "MAX_DELIVERY_RAW_REGISTRY_ITEMS",
        "raw_structure_work": "MAX_DELIVERY_RAW_STRUCTURE_WORK",
        "candidate_scopes": "MAX_DELIVERY_CANDIDATE_SCOPES",
        "occurrences": "MAX_DELIVERY_OCCURRENCES",
        "comparisons": "MAX_DELIVERY_COMPARISONS",
        "units_assignments": "MAX_DELIVERY_UNITS_ASSIGNMENTS",
        "arms_strata": "MAX_DELIVERY_ARMS_STRATA",
        "requirements_schedules": "MAX_DELIVERY_REQUIREMENTS_SCHEDULES",
        "assay_qc": "MAX_DELIVERY_ASSAY_QC",
        "observations": "MAX_DELIVERY_OBSERVATIONS",
    },
    "json_nodes": "MAX_DELIVERY_JSON_NODES",
    "json_nesting": "MAX_DELIVERY_JSON_NESTING",
    "json_string_bytes": "MAX_DELIVERY_JSON_STRING_BYTES",
    "raw_registry_items": "MAX_DELIVERY_RAW_REGISTRY_ITEMS",
    "raw_structure_work": "MAX_DELIVERY_RAW_STRUCTURE_WORK",
    "status_records": "MAX_DELIVERY_ADAPTER_STATUS_RECORDS",
    "status_work": "MAX_DELIVERY_ADAPTER_STATUS_WORK",
    "serialized_bound": "MAX_DELIVERY_ADAPTER_SERIALIZED_BYTES",
    "raw_validate_arm_ids": True,
    "raw_registry_keys": (
        "strata", "arms", "assignment_components", "units",
        "requirements", "assays", "qc_records", "observations", "inventory_records",
    ),
    "raw_occurrence_keys": ("observations", "inventory_records"),
}

_GENOMIC_DROP_FIELDS = (
    "native_index_exposure",
    "native_research_scope",
    "native_design_reporting_inventory",
    "native_observational_design",
    "native_cessation_design",
    "native_cessation_summary",
    "native_independence_accounting",
    "native_allocation_conservation",
    "native_strata",
    "native_arms",
    "native_assignment_components",
    "native_units",
    "native_requirements",
    "native_assays",
    "native_qc_records",
    "native_qc_assessments",
    "native_observations",
    "native_observation_assessments",
    "native_inventory_records",
    "native_evidence_ledger",
    "native_domain_summaries",
    "native_evidence_gates",
    "native_identifier_inventory",
)

_DELIVERY_DROP_FIELDS = (
    "native_index_exposure",
    "native_research_scope",
    "native_design_reporting_inventory",
    "native_observational_design",
    "native_longitudinal_design",
    "native_longitudinal_summary",
    "native_independence_accounting",
    "native_allocation_conservation",
    "native_strata",
    "native_arms",
    "native_assignment_components",
    "native_units",
    "native_requirements",
    "native_assays",
    "native_qc_records",
    "native_qc_assessments",
    "native_observations",
    "native_observation_assessments",
    "native_inventory_records",
    "native_evidence_ledger",
    "native_domain_summaries",
    "native_evidence_gates",
    "native_identifier_inventory",
)


def _identity(value: Any) -> Any:
    return value


def _sizing_adapter_usage(usage: Mapping[str, Any]) -> dict[str, Any]:
    result = {key: dict(value) for key, value in usage.items()}
    for value in result.values():
        if "limit" in value:
            value["limit"] = 10**18
    return result


# ---------------------------------------------------------------------------
# Wave 28: Genomic instability / oncogenic empirical
# ---------------------------------------------------------------------------

def _canonical_genomic_number(value: Any) -> str:
    return _strict_json.canonical_number(value)


def _canonical_genomic_json(value: Any, *, max_nesting: int = 128) -> bytes:
    return _strict_json.encode_canonical_json(
        value,
        max_bytes=None,
        ensure_ascii=False,
        indent=None,
        max_nesting=max_nesting,
        trailing_newline=False,
        label="genomic-instability empirical report",
    )


def _genomic_context_id(
    prefix: str, value: Any, source_sha256: str, *, max_nesting: int = 128,
) -> str:
    return _schema_context_id(
        prefix, value, source_sha256,
        lambda v: _canonical_genomic_json(v, max_nesting=max_nesting),
    )


def _empty_identifier_cache() -> dict[str, Any]:
    cache: dict[str, Any] = {}
    for key in _IDENTIFIER_CACHE_REQUIRED_KEYS:
        cache[key] = None if key == "unallocated_inventory" else {}
    return cache


def _validate_identifier_entries(value: Any, name: str) -> Sequence[Any]:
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


def _validate_identifier_cache(
    identifier_cache: Any, source_id: str, label: str,
) -> MutableMapping[str, Any]:
    if not isinstance(identifier_cache, Mapping):
        raise ValueError(f"source {source_id} {label} cached plan identifier_cache must be an object")
    if not isinstance(identifier_cache, MutableMapping):
        raise ValueError(f"source {source_id} {label} cached plan identifier_cache must be a mutable object")
    if any(not isinstance(key, str) for key in identifier_cache):
        raise ValueError(f"source {source_id} {label} cached plan identifier_cache keys must be strings")
    missing = [key for key in _IDENTIFIER_CACHE_REQUIRED_KEYS if key not in identifier_cache]
    if missing:
        raise ValueError(
            f"source {source_id} {label} cached plan identifier_cache is missing required field(s): {', '.join(missing)}"
        )
    unknown = [key for key in identifier_cache if key not in _IDENTIFIER_CACHE_REQUIRED_KEYS]
    if unknown:
        raise ValueError(
            f"source {source_id} {label} cached plan identifier_cache has unknown field(s): {_bounded_key_sample(unknown)}"
        )
    non_object = [
        key for key in _IDENTIFIER_CACHE_OBJECT_KEYS
        if not isinstance(identifier_cache[key], Mapping)
    ]
    if non_object:
        raise ValueError(
            f"source {source_id} {label} cached plan identifier_cache field(s) must be objects: {', '.join(non_object)}"
        )
    non_mutable = [
        key for key in _IDENTIFIER_CACHE_OBJECT_KEYS
        if not isinstance(identifier_cache[key], MutableMapping)
    ]
    if non_mutable:
        raise ValueError(
            f"source {source_id} {label} cached plan identifier_cache field(s) must be mutable objects: {', '.join(non_mutable)}"
        )
    for key in _IDENTIFIER_CACHE_OBJECT_KEYS:
        entries_by_id = identifier_cache[key]
        for map_key, value in entries_by_id.items():
            if not isinstance(map_key, str):
                raise ValueError(
                    f"source {source_id} {label} cached plan identifier_cache {key} keys must be strings"
                )
            entry_name = f"source {source_id} {label} cached plan identifier_cache {key}[{_bounded_repr(map_key)}]"
            if key == "arm_analyzed_units":
                items = _sequence(value, entry_name)
                for index, item in enumerate(items):
                    if not isinstance(item, str):
                        raise ValueError(f"{entry_name}[{index}] must be a string")
            else:
                _validate_identifier_entries(value, entry_name)
    inventory = identifier_cache["unallocated_inventory"]
    if inventory is not None:
        inventory_name = f"source {source_id} {label} cached plan identifier_cache unallocated_inventory"
        items = _sequence(inventory, inventory_name)
        for index, item in enumerate(items):
            if isinstance(item, (str, bytes, bytearray)) or not isinstance(item, Sequence):
                raise ValueError(f"{inventory_name}[{index}] must be a 3-entry array")
            if len(item) != 3:
                raise ValueError(f"{inventory_name}[{index}] must contain exactly 3 entries")
            unit_id, base_entries, terminal_entries = item
            if not isinstance(unit_id, str):
                raise ValueError(f"{inventory_name}[{index}][0] must be a string")
            _validate_identifier_entries(base_entries, f"{inventory_name}[{index}][1]")
            _validate_identifier_entries(terminal_entries, f"{inventory_name}[{index}][2]")
    return identifier_cache


def _identifier_cache_digest(
    identifier_cache: Mapping[str, Any], source_sha256: str, label: str, max_nesting: int,
) -> str:
    normalized: dict[str, Any] = {}
    for key in _IDENTIFIER_CACHE_REQUIRED_KEYS:
        value = identifier_cache[key]
        if key == "unallocated_inventory" and value is None:
            value = ()
        normalized[key] = value
    writer = _Sha256StreamingWriter()
    try:
        _strict_json.emit_canonical(
            {"source_sha256": source_sha256, "identifier_cache": normalized},
            writer,
            max_nesting=max_nesting,
        )
    except (TypeError, ValueError, KeyError, OverflowError, RecursionError) as error:
        raise ValueError(f"{label} cached plan identifier_cache cannot be canonicalized: {error}") from error
    return writer.hexdigest()


def _occurrence_identifier_digest(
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


def _empty_genomic_identifier_cache() -> dict[str, Any]:
    return _empty_identifier_cache()


def _genomic_identifier_cache_digest(
    identifier_cache: Mapping[str, Any], source_sha256: str, *, max_nesting: int = 128,
) -> str:
    return _identifier_cache_digest(identifier_cache, source_sha256, "genomic-instability", max_nesting)


def _genomic_occurrence_identifier_digest(
    identifiers: Sequence[tuple[str, Any, str | None]],
) -> str:
    return _occurrence_identifier_digest(identifiers)


def _genomic_json_stats(
    value: Any,
    config: LedgerConfig | None = None,
    *,
    source_id: str | None = None,
) -> tuple[int, int, int]:
    return _schema_json_stats(value, GENOMIC_SCHEMA_CONFIG, config or LedgerConfig(), source_id=source_id)


def _genomic_raw_structural_work(
    document: Mapping[str, Any],
    config: LedgerConfig | None = None,
    *,
    source_id: str | None = None,
) -> tuple[int, int]:
    return _raw_structural_work(document, GENOMIC_SCHEMA_CONFIG, config or LedgerConfig(), source_id=source_id)


def _genomic_symbolic_object_size(
    entries: Sequence[tuple[str, Any]],
    level: int,
    canonical_number: Callable[[Any], str] = _canonical_genomic_number,
) -> int:
    return _schema_symbolic_object_size(entries, level, canonical_number)


def _genomic_source_fields(
    source_id: str,
    report: Mapping[str, Any],
    domains: Sequence[Mapping[str, Any]],
    adapter_resource_usage: Mapping[str, Any],
    native_inventory: Mapping[str, Any],
    clone: Callable[[Any], Any],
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
    clone: Callable[[Any], Any],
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


def _genomic_source_symbolic_size(
    source_id: str,
    report: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    domains: Sequence[Mapping[str, Any]],
    adapter_resource_usage: Mapping[str, Any],
    native_inventory: Mapping[str, Any],
    level: int,
    *,
    canonical_number: Callable[[Any], str] = _canonical_genomic_number,
) -> int:
    base, fields = _genomic_source_parts(
        source_id, report, pin, scope_id, domains, adapter_resource_usage,
        native_inventory, _identity,
    )
    return _genomic_symbolic_object_size([*base.items(), *fields.items()], level, canonical_number)


def _genomic_source_result(
    source_id: str,
    report: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    domains: Sequence[Mapping[str, Any]],
    adapter_resource_usage: Mapping[str, Any],
    native_inventory: Mapping[str, Any],
    clone: Callable[[Any], Any],
) -> dict[str, Any]:
    base, fields = _genomic_source_parts(
        source_id, report, pin, scope_id, domains, adapter_resource_usage, native_inventory, clone,
    )
    return _schema_source_result(base, fields)


def _run_genomic_impl(
    source_id: str,
    document: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    *,
    _preflight_only: bool = False,
    _cached_plan: Mapping[str, Any] | None = None,
    _accounting_only: bool = False,
    raw_stats: _strict_json.RawJsonStats | None = None,
    version: int = 1,
    config: LedgerConfig | None = None,
    facade: Any = None,
) -> dict[str, Any]:
    cfg = LedgerConfig.from_module(facade) if config is None else config
    validate_fn = resolve_hook(
        facade,
        "_validate_genomic_instability_oncogenic_empirical_report",
        genomic_instability_oncogenic_empirical._validate_emitted_report,
    )
    canon_num = resolve_hook(facade, "_canonical_genomic_number", _canonical_genomic_number)
    serialized_size_fn = resolve_hook(facade, "_strict_json_serialized_size", _strict_json_serialized_size)
    coverage_fields_fn = resolve_hook(facade, "_coverage_eligibility_fields", _coverage_eligibility_fields)
    empirical_domain_fn = resolve_hook(facade, "_empirical_domain", _empirical_domain)
    source_result_fn = resolve_hook(facade, "_genomic_source_result", _genomic_source_result)
    symbolic_size_fn = resolve_hook(facade, "_genomic_source_symbolic_size", _genomic_source_symbolic_size)
    raw_work_fn = resolve_hook(facade, "_genomic_raw_structural_work", None)

    ctx_fn = resolve_hook(facade, "_genomic_context_id", None)
    digest_fn = resolve_hook(facade, "_genomic_identifier_cache_digest", None)
    occ_fn = resolve_hook(facade, "_genomic_occurrence_identifier_digest", None)

    def context_id(prefix: str, value: Any, sha: str) -> str:
        if ctx_fn is not None:
            return ctx_fn(prefix, value, sha)
        return _genomic_context_id(prefix, value, sha, max_nesting=cfg.max_genomic_json_nesting)

    def cache_digest(cache: Mapping[str, Any], sha: str) -> str:
        if digest_fn is not None:
            return digest_fn(cache, sha)
        return _genomic_identifier_cache_digest(cache, sha, max_nesting=cfg.max_genomic_json_nesting)

    def occ_digest(ids: Sequence[tuple[str, Any, str | None]]) -> str:
        if occ_fn is not None:
            return occ_fn(ids)
        return _genomic_occurrence_identifier_digest(ids)

    clone: Callable[[Any], Any] = _identity if _preflight_only else copy.deepcopy
    if _cached_plan is not None:
        report = _cached_plan_current_report(document, _cached_plan, source_id, scope_id, pin, "genomic-instability")
        raw_accounting = _cached_plan.get("raw_accounting")
        if not isinstance(raw_accounting, Mapping):
            raise ValueError(f"source {source_id} genomic-instability cached plan is missing raw_accounting")
        for key in ("json_nodes", "json_nesting", "json_string_bytes", "raw_registry_items", "raw_structure_work"):
            if type(raw_accounting.get(key)) is not int:
                raise ValueError(f"source {source_id} genomic-instability cached plan raw_accounting {key} must be an int")
    else:
        if not isinstance(document, Mapping):
            raise ValueError(f"source {source_id} report must be a JSON object")
        source_bytes_used = int(pin["bytes"])
        if source_bytes_used > cfg.max_genomic_source_bytes:
            raise ValueError(
                f"source {source_id}: genomic-instability adapter source_bytes exceeds {cfg.max_genomic_source_bytes} (used {source_bytes_used}) before native validation"
            )
        try:
            if raw_stats is not None:
                if raw_stats.nodes > cfg.max_genomic_json_nodes:
                    raise ValueError(
                        f"source {source_id}: genomic-instability raw JSON nodes exceed {cfg.max_genomic_json_nodes} (used {raw_stats.nodes})"
                    )
                if raw_stats.max_depth > cfg.max_genomic_json_nesting:
                    raise ValueError(
                        f"source {source_id}: genomic-instability raw JSON nesting exceeds {cfg.max_genomic_json_nesting} (used {raw_stats.max_depth})"
                    )
                if raw_stats.string_bytes > cfg.max_genomic_json_string_bytes:
                    raise ValueError(
                        f"source {source_id}: genomic-instability raw JSON string bytes exceed {cfg.max_genomic_json_string_bytes} (used {raw_stats.string_bytes})"
                    )
                json_nodes, json_nesting, json_string_bytes = (
                    raw_stats.nodes, raw_stats.max_depth, raw_stats.string_bytes,
                )
            else:
                json_nodes, json_nesting, json_string_bytes = _genomic_json_stats(document, cfg, source_id=source_id)
            if raw_work_fn is not None:
                raw_registry_items, raw_structure_work = raw_work_fn(document)
            else:
                raw_registry_items, raw_structure_work = _genomic_raw_structural_work(document, cfg, source_id=source_id)
        except (TypeError, KeyError, AttributeError, IndexError, OverflowError, RecursionError) as error:
            raise ValueError(f"source {source_id} genomic-instability raw accounting is malformed: {error}") from error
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
            raise ValueError(f"source {source_id} has inconsistent genomic-instability oncogenic empirical identity/nonclaims")
        completeness = document.get("research_completeness")
        claim_flags = document.get("claim_flags")
        if (
            not isinstance(completeness, Mapping)
            or completeness.get("maximum_positive_claim") not in ("none", GENOMIC_INSTABILITY_ONCOGENIC_MAXIMUM_POSITIVE_CLAIM)
            or not isinstance(claim_flags, Mapping)
            or not claim_flags
            or any(value is not False for value in claim_flags.values())
        ):
            raise ValueError(f"source {source_id} has inconsistent genomic-instability readiness or claim ceilings")
        try:
            report = validate_fn(document, source_id=source_id)
        except (TypeError, AttributeError, KeyError, IndexError, OverflowError, RecursionError, ArithmeticError) as error:
            raise ValueError(f"source {source_id} genomic-instability oncogenic report is malformed: {error}") from error

    def indexes(registry: str, id_field: str) -> dict[str, int]:
        return {item[id_field]: index for index, item in enumerate(report[registry])}

    strata = {item["stratum_id"]: item for item in report["strata"]}
    stratum_indexes = indexes("strata", "stratum_id")
    arms = {item["arm_id"]: item for item in report["arms"]}
    arm_indexes = indexes("arms", "arm_id")
    assignment_components = {item["component_id"]: item for item in report["assignment_components"]}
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
        item["observation_id"]: (index, item) for index, item in enumerate(report["observation_assessments"])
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
            cached = context_id("late_risk_set", {"arm_id": arm_id, "risk_set": risk_sets_by_arm[arm_id][1]}, pin["sha256"])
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
        source_identifiers.append(("target_locus_ids", locus, f"/index_exposure/target_loci/{locus_index}"))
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
        identifier_cache = _validate_identifier_cache(_cached_plan.get("identifier_cache"), source_id, "genomic-instability")
        if not _cached_plan.get("accounting_only"):
            cached_domains = _cached_plan.get("domains")
            if not isinstance(cached_domains, Mapping):
                raise ValueError(f"source {source_id} genomic-instability cached plan domains must be an object")
            for cached_domain in GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_DOMAINS.values():
                cached_domain_plan = cached_domains.get(cached_domain)
                if not isinstance(cached_domain_plan, Mapping):
                    raise ValueError(f"source {source_id} genomic-instability cached plan is missing domain plan for {cached_domain}")
                cached_occurrences = cached_domain_plan.get("occurrences")
                if isinstance(cached_occurrences, (str, bytes, bytearray)) or not isinstance(cached_occurrences, Sequence):
                    raise ValueError(f"source {source_id} genomic-instability cached occurrence plans for {cached_domain} must be an array")
                for occurrence_index, cached_occurrence in enumerate(cached_occurrences):
                    if not isinstance(cached_occurrence, Mapping):
                        raise ValueError(f"source {source_id} genomic-instability cached occurrence plan {cached_domain}[{occurrence_index}] must be an object")
                    missing_occurrence_keys = [key for key in ("occurrence_id", "identifier_count", "identifier_digest") if key not in cached_occurrence]
                    if missing_occurrence_keys:
                        raise ValueError(f"source {source_id} genomic-instability cached occurrence plan {cached_domain}[{occurrence_index}] is missing required field(s): {', '.join(missing_occurrence_keys)}")
                    if type(cached_occurrence["identifier_count"]) is not int or not isinstance(cached_occurrence["identifier_digest"], str):
                        raise ValueError(f"source {source_id} genomic-instability cached occurrence plan {cached_domain}[{occurrence_index}] has malformed identifier metadata")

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

    def component_identifiers(component_id: str, cache: MutableMapping[str, Any] = identifier_cache) -> tuple[tuple[str, Any, str | None], ...]:
        target = cache["component_identifiers"]
        cached = target.get(component_id)
        if cached is not None:
            return cached
        component_index = assignment_component_indexes[component_id]
        component = assignment_components[component_id]
        entries = [("assignment_component_kind_ids", component["component_kind"], f"/assignment_components/{component_index}/component_kind")]
        if component["component_kind"] == "site":
            entries.append(("site_ids", component_id, f"/assignment_components/{component_index}/component_id"))
        cached = tuple(entries)
        target[component_id] = cached
        return cached

    def unit_base_identifiers(unit_id: str, cache: MutableMapping[str, Any] = identifier_cache) -> tuple[tuple[str, Any, str | None], ...]:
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

    def unit_terminal_identifiers(unit_id: str, cache: MutableMapping[str, Any] = identifier_cache) -> tuple[tuple[str, Any, str | None], ...]:
        target = cache["unit_terminal_identifiers"]
        cached = target.get(unit_id)
        if cached is not None:
            return cached
        index = unit_indexes[unit_id]
        unit = units[unit_id]
        result: list[tuple[str, Any, str | None]] = [("terminal_disposition_ids", unit["terminal_disposition"], f"/units/{index}/terminal_disposition")]
        if unit["terminal_time"] is not None:
            result.append(("timepoint_ids", canon_num(unit["terminal_time"]), f"/units/{index}/terminal_time"))
        cached = tuple(result)
        target[unit_id] = cached
        return cached

    def add_unit_identifiers(unit_id: str, include_terminal: bool, add: Callable[[str, Any, str | None], None]) -> None:
        for kind, identifier, pointer in unit_base_identifiers(unit_id):
            add(kind, identifier, pointer)
        if include_terminal:
            for kind, identifier, pointer in unit_terminal_identifiers(unit_id):
                add(kind, identifier, pointer)

    def requirement_identifiers(requirement: Mapping[str, Any], *, include_schedule: bool = False) -> list[tuple[str, Any, str | None]]:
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
                timestamp = canon_num(schedule_entry["time"])
                result.extend([
                    ("phase_ids", schedule_entry["phase"], f"/requirements/{index}/schedule/{schedule_index}/phase"),
                    ("timepoint_ids", timestamp, f"/requirements/{index}/schedule/{schedule_index}/time"),
                ])
                if requirement["domain"] == EMPIRICAL_GENOMIC_D6 and schedule_entry["phase"] in ("post_cessation", "late_surveillance"):
                    result.append(("post_discontinuation_timepoint_ids", timestamp, f"/requirements/{index}/schedule/{schedule_index}/time"))
                    if schedule_entry["phase"] == "late_surveillance":
                        result.append(("late_surveillance_timepoint_ids", timestamp, f"/requirements/{index}/schedule/{schedule_index}/time"))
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

    def cessation_identifiers(domain: str, arm_id: str | None = None, unit_id: str | None = None) -> list[tuple[str, Any, str | None]]:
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
            timestamp = canon_num(value)
            result.extend([
                ("timepoint_ids", timestamp, "/cessation_design/administration_cessation_time"),
                ("cessation_timepoint_ids", timestamp, "/cessation_design/administration_cessation_time"),
            ])
        for field in ("editor_clearance_time", "vector_clearance_time"):
            value = activity[field]
            if value is not None:
                timestamp = canon_num(value)
                result.extend([
                    ("timepoint_ids", timestamp, f"/cessation_design/activity_clearance/{field}"),
                    ("cessation_timepoint_ids", timestamp, f"/cessation_design/activity_clearance/{field}"),
                ])
        for key in ("vector_persistence", "edit_persistence"):
            result.append(("persistence_state_ids", cessation[key]["state"], f"/cessation_design/{key}/state"))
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
                timestamp = canon_num(value)
                result.extend([
                    ("timepoint_ids", timestamp, f"/cessation_design/late_surveillance/{field}"),
                    ("late_surveillance_timepoint_ids", timestamp, f"/cessation_design/late_surveillance/{field}"),
                ])
        for time_index, value in enumerate(late["post_cessation_ascertainment_times"]):
            timestamp = canon_num(value)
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
                result.append(("late_risk_set_ids", risk_id, f"/cessation_design/late_surveillance/late_risk_sets/{risk_index}/arm_id"))
            if unit_id is not None:
                status = late_unit_risk_status(arm_id, unit_id)
                if status is not None:
                    risk_index = risk_sets_by_arm[arm_id][0]
                    result.append(("late_unit_risk_bucket_status_ids", status, f"/cessation_design/late_surveillance/late_risk_sets/{risk_index}"))
        cessation_identifier_cache[cache_key] = result
        return result

    def synthetic_lineage_id(record: Mapping[str, Any]) -> str | None:
        clone_id = record["clone_id"]
        if clone_id is None:
            return None
        return context_id(
            "lineage",
            {"clone_id": clone_id, "unit_id": record["unit_id"], "tissue_region_id": record["tissue_region_id"], "event_id": record["event_id"]},
            pin["sha256"],
        )

    def observation_identifiers(record: Mapping[str, Any]) -> list[tuple[str, Any, str | None]]:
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
            *(unit_terminal_identifiers(record["unit_id"]) if record["domain"] in (EMPIRICAL_GENOMIC_D5, EMPIRICAL_GENOMIC_D6) else ()),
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
            ("timepoint_ids", canon_num(record["scheduled_time"]), f"{pointer}/scheduled_time"),
            ("timepoint_ids", canon_num(record["actual_time"]), f"{pointer}/actual_time"),
            ("technical_artifact_kind_ids", record["technical_artifact_kind"], f"{pointer}/technical_artifact_kind"),
            ("native_unit_ids", record["native_unit"], f"{pointer}/native_unit"),
            ("provenance_kind_ids", record["provenance"]["record_kind"], f"{pointer}/provenance/record_kind"),
        ]
        if record["domain"] == EMPIRICAL_GENOMIC_D6 and record["phase"] in ("post_cessation", "late_surveillance"):
            result.extend([
                ("post_discontinuation_timepoint_ids", canon_num(record["scheduled_time"]), f"{pointer}/scheduled_time"),
                ("post_discontinuation_timepoint_ids", canon_num(record["actual_time"]), f"{pointer}/actual_time"),
            ])
            if record["phase"] == "late_surveillance":
                result.extend([
                    ("late_surveillance_timepoint_ids", canon_num(record["scheduled_time"]), f"{pointer}/scheduled_time"),
                    ("late_surveillance_timepoint_ids", canon_num(record["actual_time"]), f"{pointer}/actual_time"),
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
            result.append(("terminal_disposition_ids", record["terminal_disposition_observed"], f"{pointer}/terminal_disposition_observed"))
        if record["event_id"] is not None:
            result.append(("event_ids", record["event_id"], f"{pointer}/event_id"))
        for locus_index, locus in enumerate(record["confirmed_loci"]):
            result.extend([
                ("locus_ids", locus, f"{pointer}/confirmed_loci/{locus_index}"),
                ("off_target_locus_ids", locus, f"{pointer}/confirmed_loci/{locus_index}"),
            ])
        if "off_target" in record["role"] or "off_target" in record["lesion_class"] or record["confirmation_status"] == "direct_relevant_cell_confirmed":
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
            "arm_id": arm_id, "unit_id": unit_id,
            "terminal_disposition": unit["terminal_disposition"],
            "terminal_time": canon_num(unit["terminal_time"]) if unit["terminal_time"] is not None else None,
        }
        post_context = {
            "arm_id": arm_id, "unit_id": unit_id,
            "cessation_event_id": cessation["cessation_event_id"] if cessation is not None else None,
            "late_risk_set_id": risk_id,
        }
        terminal_mirror_id = context_id("terminal_mirror", terminal_context, pin["sha256"])
        post_mirror_id = context_id("post_discontinuation_mirror", post_context, pin["sha256"])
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

    def arm_analyzed_units(arm_id: str, cache: MutableMapping[str, Any] = identifier_cache) -> tuple[str, ...]:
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

    def unallocated_unit_inventory(cache: MutableMapping[str, Any] = identifier_cache) -> tuple[tuple[str, tuple[Any, ...], tuple[Any, ...]], ...]:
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
        if cache_digest(expected_identifier_cache, pin["sha256"]) != cache_digest(identifier_cache, pin["sha256"]):
            raise ValueError(f"source {source_id} genomic-instability cached plan identifier_cache digest mismatch")

    def inventory_domain_identifiers(domain: str, add: Callable[[str, Any, str | None], None]) -> None:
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
                add("organ_tissue_ids", organ_id, f"/research_scope/pathology_scope/organ_tissue_ids/{organ_index}")
        if domain == EMPIRICAL_GENOMIC_D3:
            variant_scope = report["research_scope"]["variant_nomination_scope"]
            for locus_index, locus in enumerate(variant_scope["nominated_loci"]):
                add("locus_ids", locus, f"/research_scope/variant_nomination_scope/nominated_loci/{locus_index}")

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
        return coverage_fields_fn(native_status, eligible, codes, coverage_status)

    early_status_records = 0
    early_occurrence_total = 0
    native_serialized_floor = 0
    early_native_usage: dict[str, tuple[int, int]] = {}
    if _cached_plan is None or _cached_plan.get("accounting_only"):
        serialized_limit = cfg.max_genomic_adapter_serialized_bytes
        native_serialized_floor = serialized_size_fn(report, 1, canon_num) + cfg.max_genomic_serialized_margin_bytes
        if native_serialized_floor > serialized_limit:
            raise ValueError(
                f"source {source_id}: genomic-instability adapter serialized lower bound exceeds {serialized_limit} (used {native_serialized_floor}) before occurrence/status materialization"
            )
        early_occurrence_total = len(report["observations"]) + mirror_occurrence_count
        early_native_usage = {
            "raw_registry_items": (raw_accounting["raw_registry_items"], cfg.max_genomic_raw_registry_items),
            "raw_structure_work": (raw_accounting["raw_structure_work"], cfg.max_genomic_raw_structure_work),
            "candidate_scopes": (report["resource_usage"]["budget"]["candidate_scopes"], cfg.max_genomic_candidate_scopes),
            "occurrences": (early_occurrence_total, cfg.max_genomic_occurrences),
            "comparisons": (report["resource_usage"]["budget"]["required_combinations"], cfg.max_genomic_comparisons),
            "clone_work": (report["resource_usage"]["budget"]["clone_work"], cfg.max_genomic_clone_work),
            "lesion_work": (report["resource_usage"]["budget"]["lesion_work"], cfg.max_genomic_lesion_work),
            "units_assignments": (len(report["units"]) + len(report["assignment_components"]), cfg.max_genomic_units_assignments),
            "arms_strata": (len(report["arms"]) + len(report["strata"]), cfg.max_genomic_arms_strata),
            "requirements_schedules": (len(report["requirements"]) + sum(len(item["schedule"]) for item in report["requirements"]), cfg.max_genomic_requirements_schedules),
            "assay_qc": (len(report["assays"]) + len(report["qc_records"]), cfg.max_genomic_assay_qc),
            "observations": (len(report["observations"]), cfg.max_genomic_observations),
            "mirrors": (mirror_occurrence_count, cfg.max_genomic_mirrors),
        }
        for usage_key, (used, limit) in early_native_usage.items():
            if used > limit:
                raise ValueError(
                    f"source {source_id}: genomic-instability adapter {usage_key} exceeds {limit} (used {used}) before occurrence/status materialization"
                )
        if _cached_plan is None:
            for domain in GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_DOMAINS.values():
                all_identifiers: dict[str, set[str]] = {kind: set() for kind in GENOMIC_SELECTOR_KINDS}
                covered_identifiers: dict[str, set[str]] = {kind: set() for kind in GENOMIC_SELECTOR_KINDS}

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
                if domain == EMPIRICAL_GENOMIC_D6 and native_mirror_active:
                    for unit_id in mirror_unit_ids:
                        early_status_records += account_early(mirror_occurrence_identifiers(unit_arm[unit_id], unit_id))
                early_status_records += sum(
                    len(all_identifiers[kind] - covered_identifiers[kind])
                    for kind in GENOMIC_SELECTOR_KINDS
                    if kind not in GENOMIC_SOURCE_LEVEL_SELECTOR_KINDS
                )
            early_status_work = early_status_records + early_occurrence_total
            if early_status_records > cfg.max_genomic_adapter_status_records:
                raise ValueError(
                    f"source {source_id}: genomic-instability adapter preflight_status_records exceeds {cfg.max_genomic_adapter_status_records} (used {early_status_records}) before occurrence/status materialization"
                )
            if early_status_work > cfg.max_genomic_adapter_status_work:
                raise ValueError(
                    f"source {source_id}: genomic-instability adapter preflight_status_work exceeds {cfg.max_genomic_adapter_status_work} (used {early_status_work}) before occurrence/status materialization"
                )
        else:
            early_status_records = _cached_plan["resource_usage"]["preflight_status_records"]["used"]
            early_status_work = _cached_plan["resource_usage"]["preflight_status_work"]["used"]
        if _accounting_only:
            early_usage = {
                "source_bytes": {"used": int(pin["bytes"]), "limit": cfg.max_genomic_source_bytes, "charged_before_occurrence_materialization": True},
                "json_nodes": {"used": raw_accounting["json_nodes"], "limit": cfg.max_genomic_json_nodes, "charged_before_occurrence_materialization": True},
                "json_nesting": {"used": raw_accounting["json_nesting"], "limit": cfg.max_genomic_json_nesting, "charged_before_occurrence_materialization": True},
                "json_string_bytes": {"used": raw_accounting["json_string_bytes"], "limit": cfg.max_genomic_json_string_bytes, "charged_before_occurrence_materialization": True},
                **{key: {"used": used, "limit": limit, "charged_before_occurrence_materialization": True} for key, (used, limit) in early_native_usage.items()},
                "preflight_status_records": {"used": early_status_records, "limit": cfg.max_genomic_adapter_status_records, "charged_before_status_materialization": True},
                "preflight_status_work": {"used": early_status_work, "limit": cfg.max_genomic_adapter_status_work, "charged_before_occurrence_materialization": True},
                "serialized_lower_bound_bytes": {"used": native_serialized_floor, "limit": cfg.max_genomic_adapter_serialized_bytes, "charged_before_occurrence_materialization": True, "conservative_lower_bound": True, "strict_non_underestimating": True},
            }
            return {
                "_genomic_plan": True, "accounting_only": True, "native_report": report,
                "source_id": source_id, "pin": pin, "scope_id": scope_id,
                "resource_usage": early_usage, "raw_accounting": raw_accounting,
                "identifier_cache": identifier_cache,
            }

    domain_preflight_plans: dict[str, Any] = {} if _cached_plan is None or _cached_plan.get("accounting_only") else _cached_plan["domains"]
    adapter_resource_usage = None if _cached_plan is None or _cached_plan.get("accounting_only") else _cached_plan["resource_usage"]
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
        domain_qc = [item for item in report["qc_records"] if requirements[item["requirement_id"]]["domain"] == domain]
        domain_assays = [assays[assay_id] for assay_id in sorted({item["assay_id"] for item in domain_requirements})]
        domain_qc_assessments = [item for item in report["qc_assessments"] if requirements[item["requirement_id"]]["domain"] == domain]
        domain_observation_assessments = [item for item in report["observation_assessments"] if item["domain"] == domain]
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
            context: Callable[[], dict[str, Any]],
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
                    "identifier_digest": occ_digest(unique_identifiers),
                })
            else:
                domain_plan = domain_preflight_plans.get(domain)
                cached_occurrences = domain_plan.get("occurrences") if isinstance(domain_plan, Mapping) else None
                if isinstance(cached_occurrences, (str, bytes, bytearray)) or not isinstance(cached_occurrences, Sequence) or selector_occurrence_count >= len(cached_occurrences):
                    raise ValueError(f"source {source_id} genomic-instability cached occurrence plan for {occurrence_id} is missing")
                expected_plan = cached_occurrences[selector_occurrence_count]
                if not isinstance(expected_plan, Mapping):
                    raise ValueError(f"source {source_id} genomic-instability cached occurrence plan for {occurrence_id} must be an object")
                missing_occurrence_keys = [key for key in ("occurrence_id", "identifier_count", "identifier_digest") if key not in expected_plan]
                if missing_occurrence_keys:
                    raise ValueError(f"source {source_id} genomic-instability cached occurrence plan for {occurrence_id} is missing required field(s): {', '.join(missing_occurrence_keys)}")
                if (
                    expected_plan["occurrence_id"] != occurrence_id
                    or expected_plan["identifier_count"] != len(unique_identifiers)
                    or expected_plan["identifier_digest"] != occ_digest(unique_identifiers)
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
            occurrence_record: dict[str, Any] = {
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

            def obs_context(
                record=record, record_id=record_id, assessment=assessment, assessment_index=assessment_index,
                requirement=requirement, requirement_row=requirement_row, time_row=time_row,
                detection=detection, eligible=eligible, gate=gate,
            ) -> dict[str, Any]:
                unit = units[record["unit_id"]]
                arm = arms[record["arm_id"]]
                qc_rows = [compact_qc_assessment(item) for item in qc_assessments_by_requirement.get(record["requirement_id"], ())]
                risk_entry = risk_sets_by_arm.get(record["arm_id"]) if record["domain"] == EMPIRICAL_GENOMIC_D6 else None
                site_ids = [cid for cid in unit["assignment_component_ids"] if assignment_components[cid]["component_kind"] == "site"]
                risk_status = late_unit_risk_status(record["arm_id"], record["unit_id"]) if record["domain"] == EMPIRICAL_GENOMIC_D6 else None
                return {
                    "native_occurrence_pointer": f"/observation_assessments/{assessment_index}",
                    "native_observation": clone(record),
                    "native_observation_assessment": clone(assessment),
                    "native_unit": clone(unit),
                    "native_arm": compact_arm(arm),
                    "native_stratum": clone(strata[record["stratum_id"]]),
                    "native_assignment_components": [clone(assignment_components[cid]) for cid in unit["assignment_component_ids"]],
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
                        "scope_key": report["scope_key"], "domain": record["domain"], "dataset_id": report["dataset_id"],
                        "model_class": report["model_class"], "design_class": report["design_class"],
                        "species_id": report["species_id"], "taxonomic_class": report["taxonomic_class"],
                        "model_id": report["model_id"], "branch_id": report["branch_id"],
                        "tissue_or_organ_id": report["tissue_or_organ_id"], "population_id": report["population_id"],
                        "unit_kind": report["unit_kind"], "time_origin_id": record["time_origin_id"],
                        "exposure_id": index_exposure["exposure_id"], "exposure_version": index_exposure["exposure_version"],
                        "product_mode": index_exposure["product_mode"], "editing_modality": index_exposure["editing_modality"],
                        "multiplex": index_exposure["multiplex"], "arm_id": record["arm_id"],
                        "arm_role": arm["exposure_group"], "control_kind": arm["control_kind"],
                        "allocation_basis": arm["allocation_basis"], "stratum_id": record["stratum_id"],
                        "cohort_id": record["cohort_id"], "assignment_component_ids": clone(unit["assignment_component_ids"]),
                        "site_ids": sorted(site_ids), "unit_id": record["unit_id"], "requirement_id": record["requirement_id"],
                        "role": record["role"], "assay_id": record["assay_id"],
                        "qc_ids": sorted(item["qc_id"] for item in qc_by_requirement.get(record["requirement_id"], ())),
                        "observation_id": record_id, "status": record["status"], "detection_status": detection,
                        "phase": record["phase"], "scheduled_time": record["scheduled_time"], "actual_time": record["actual_time"],
                        "native_unit": record["native_unit"], "technical_artifact_kind": record["technical_artifact_kind"],
                        "technical_artifact_count": record["technical_artifact_count"],
                        "structural_event_class": record["structural_event_class"],
                        "structural_measurement_basis": record["structural_measurement_basis"], "event_id": record["event_id"],
                        "lesion_class": record["lesion_class"], "lesion_origin": record["lesion_origin"],
                        "measurement_basis": record["measurement_basis"], "nomination_level": record["nomination_level"],
                        "confirmation_status": record["confirmation_status"], "confirmed_loci": clone(record["confirmed_loci"]),
                        "clone_id": record["clone_id"], "clone_identity_basis": record["clone_identity_basis"],
                        "clone_edited_state": record["clone_edited_state"], "clone_role": record["clone_role"],
                        "selection_scope": record["selection_scope"], "selection_evidence": clone(record["selection_evidence"]),
                        "tissue_region_id": record["tissue_region_id"], "organ_tissue_id": record["organ_tissue_id"],
                        "lesion_behaviour": record["lesion_behaviour"], "lesion_relation": record["lesion_relation"],
                        "pathology_confirmation_status": record["pathology_confirmation_status"],
                        "organism_incidence_status": record["organism_incidence_status"],
                        "disease_temporality": record["disease_temporality"], "ascertainment_source": record["ascertainment_source"],
                        "terminal_disposition": unit["terminal_disposition"],
                        "terminal_disposition_observed": record["terminal_disposition_observed"],
                        "terminal_time": unit["terminal_time"],
                        "cessation_event_id": cessation["cessation_event_id"] if cessation is not None else None,
                        "persistence_state": record["persistence_state"],
                        "editor_activity_state": record["editor_activity_state"],
                        "vector_activity_state": record["vector_activity_state"],
                        "late_event_type": record["late_event_type"], "index_linkage_status": record["index_linkage_status"],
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
                f"observation:{record_id}", "native_observation_assessment",
                native_status, record_kind, eligible, codes, obs_context, observation_identifiers(record),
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
                mirror_occurrence_id = f"d6_mirror:{context_id('mirror_occurrence', {'arm_id': arm_id, 'unit_id': unit_id}, pin['sha256'])}"
                mirror_identifiers = mirror_occurrence_identifiers(arm_id, unit_id)
                terminal_mirror_id = next(ident for kind, ident, _p in mirror_identifiers if kind == "terminal_disposition_mirror_ids")
                post_mirror_id = next(ident for kind, ident, _p in mirror_identifiers if kind == "post_discontinuation_mirror_ids")

                def mirror_context(
                    arm_id=arm_id, unit_id=unit_id, unit=unit, risk_entry=risk_entry,
                    risk_status=risk_status, terminal_mirror_id=terminal_mirror_id,
                    post_mirror_id=post_mirror_id, gate=gate,
                ) -> dict[str, Any]:
                    return {
                        "native_occurrence_pointer": f"/units/{unit_indexes[unit_id]}/terminal_disposition",
                        "native_unit": clone(unit),
                        "native_arm": compact_arm(arms[arm_id]),
                        "native_stratum": clone(strata[unit["stratum_id"]]),
                        "native_assignment_components": [clone(assignment_components[cid]) for cid in unit["assignment_component_ids"]],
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
                            "scope_key": report["scope_key"], "domain": EMPIRICAL_GENOMIC_D6,
                            "dataset_id": report["dataset_id"], "arm_id": arm_id, "unit_id": unit_id,
                            "stratum_id": unit["stratum_id"], "cohort_id": unit["cohort_id"],
                            "terminal_disposition": unit["terminal_disposition"], "terminal_time": unit["terminal_time"],
                            "late_unit_risk_bucket_status": risk_status, "late_risk_set_id": late_risk_set_id(arm_id),
                            "terminal_disposition_mirror_id": terminal_mirror_id,
                            "post_discontinuation_mirror_id": post_mirror_id,
                            "cessation_event_id": cessation["cessation_event_id"] if cessation is not None else None,
                            "context_only": True, "scheduled_coverage_eligible": False,
                        },
                        "native_blocking_codes": clone(gate.get("blocking_codes", [])),
                        "native_blocking_reasons": clone(gate.get("blocking_reasons", [])),
                        "native_status_reason": "D6 terminal and post-discontinuation mirror records are occurrence-local context only and never eligible measured coverage.",
                    }

                emit_occurrence(
                    mirror_occurrence_id, "native_genomic_d6_mirror",
                    "measured_context_only_genomic_mirror", unit["provenance"]["record_kind"],
                    False, ["genomic_mirror_context_only_not_eligible"], mirror_context, mirror_identifiers,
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
                    codes = ["genomic_assay_qc_only_not_measurement" if in_qc else "genomic_assay_no_measurement_observation"]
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
                    "id_kind": singular, "id": identifier, "json_pointer": pointer,
                    "native_occurrence_id": None, "occurrence_origin": "native_registry_backfill",
                    "status": "not_assessed", "record_kind": entry["provenance"]["record_kind"],
                    "native_empirical_status": "not_assessed", "native_blocking_codes": [],
                    "native_blocking_reasons": [],
                    "native_status_reason": f"Declared genomic-instability {singular} {identifier} has no eligible native occurrence in this domain; registry declaration is not measurement.",
                    "native_scheduled_coverage_eligible": False,
                    "native_identifier_ids": {kind: [identifier]}, "native_occurrence_context": None,
                    **coverage_fields("not_assessed", False, codes),
                })
        id_statuses.extend(backfill_entries)
        id_statuses.sort(key=lambda item: (item["id_kind"], item["id"], item.get("json_pointer") or ""))
        pointers_sorted = {kind: dict(sorted(backfill_pointers[kind].items())) for kind in GENOMIC_SELECTOR_KINDS}
        identifiers_sorted = {kind: sorted(identifiers[kind]) for kind in GENOMIC_SELECTOR_KINDS}
        total_identifier_statuses = sum(item.get("native_identifier_status_count", 1) for item in id_statuses)
        snapshot = {
            "summary": summary, "native_requirements": domain_requirements, "native_assays": domain_assays,
            "native_qc_records": domain_qc, "native_qc_assessments": domain_qc_assessments,
            "native_observations": domain_observations, "native_observation_assessments": domain_observation_assessments,
            "native_evidence_ledger": entry,
            "native_cessation_design": cessation if domain == EMPIRICAL_GENOMIC_D6 else None,
            "native_cessation_summary": cessation_summary if domain == EMPIRICAL_GENOMIC_D6 else None,
        }
        native_statuses = sorted({f"{item['status']}|record_kind={item['record_kind']}" for item in id_statuses})
        if not native_statuses:
            native_statuses = [f"{gate['evidence_status']}|record_kind=unavailable"]
        if _preflight_only:
            occurrence_status_count = sum(item["identifier_count"] for item in domain_occurrence_plans)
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
                "domain": domain, "json_pointer": f"/evidence_gates/{_pointer_token(domain)}",
                "evidence_status": gate["evidence_status"], "native_statuses": native_statuses,
                "identifier_inventory": identifiers_sorted, "native_identifier_statuses": id_statuses,
                "native_gate": {"name": domain, "json_pointer": f"/evidence_gates/{_pointer_token(domain)}", "gate_passed": gate["gate_passed_for_research_evidence"]},
                "native_evidence_snapshot": snapshot, "native_gate_snapshot": gate,
                "native_selector_occurrence_count": selector_occurrence_count,
                "native_selector_status_count": total_identifier_statuses,
                "native_identifier_record_count": len(id_statuses),
                "native_identifier_pointers": pointers_sorted,
            })
            continue
        expected_domain_plan = domain_preflight_plans[domain]
        if selector_occurrence_count != len(expected_domain_plan["occurrences"]) or total_identifier_statuses != expected_domain_plan["status_record_count"]:
            raise RuntimeError(f"genomic-instability status plan drift for {domain}")
        domain_record = empirical_domain_fn(domain, gate, identifiers_sorted, id_statuses, snapshot)
        domain_record["native_selector_occurrence_count"] = selector_occurrence_count
        domain_record["native_selector_status_count"] = total_identifier_statuses
        domain_record["native_identifier_record_count"] = len(id_statuses)
        domain_record["native_identifier_pointers"] = pointers_sorted
        domains.append(domain_record)

    if _preflight_only:
        if planned_status_records != early_status_records or planned_occurrence_total != early_occurrence_total:
            raise RuntimeError("genomic-instability early status/work accounting drift")
        preflight_status_work = planned_status_records + planned_occurrence_total
        preflight_usage: dict[str, Any] = {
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
        for usage_key, limit_name in GENOMIC_SCHEMA_CONFIG["adapter_limits"]:
            limit = cfg.by_const_name(limit_name)
            preflight_usage[usage_key]["limit"] = limit
            used = preflight_usage[usage_key]["used"]
            if usage_key != "serialized_lower_bound_bytes" and used > limit:
                raise ValueError(
                    f"source {source_id}: genomic-instability adapter {usage_key} exceeds {limit} (used {used}) before occurrence/status materialization"
                )
        native_inventory_preview = {
            kind: sorted(set().union(*(values[kind] for values in inventory_by_domain.values())))
            for kind in GENOMIC_SELECTOR_KINDS
        }
        strict_bound = 0
        for _iteration in range(8):
            candidate = symbolic_size_fn(
                source_id, report, pin, scope_id, preview_domains,
                _sizing_adapter_usage(preflight_usage), native_inventory_preview, 2,
            ) + cfg.max_genomic_serialized_margin_bytes
            preflight_usage["serialized_lower_bound_bytes"]["used"] = candidate
            if candidate == strict_bound:
                break
            strict_bound = candidate
        else:
            raise RuntimeError("genomic-instability serialized bound did not converge")
        if strict_bound > cfg.max_genomic_adapter_serialized_bytes:
            raise ValueError(
                f"source {source_id}: genomic-instability adapter serialized lower bound exceeds {cfg.max_genomic_adapter_serialized_bytes} (used {strict_bound}) before occurrence/status materialization"
            )
        final_plan = {
            "_genomic_plan": True, "accounting_only": False, "native_report": report,
            "source_id": source_id, "pin": pin, "scope_id": scope_id,
            "domains": domain_preflight_plans, "resource_usage": preflight_usage,
            "raw_accounting": raw_accounting, "identifier_cache": identifier_cache,
        }
        if _cached_plan is not None and _cached_plan.get("accounting_only") and isinstance(_cached_plan, dict):
            _cached_plan.clear()
            _cached_plan.update(final_plan)
            return _cached_plan
        return final_plan

    native_inventory = {
        kind: sorted(set().union(*(values[kind] for values in inventory_by_domain.values())))
        for kind in GENOMIC_SELECTOR_KINDS
    }
    result = source_result_fn(
        source_id, report, pin, scope_id, domains, adapter_resource_usage or {}, native_inventory, clone,
    )
    if version >= 2:
        return _to_v2_compact_source(
            result,
            report,
            ("strata", "arms", "assignment_components", "units", "requirements", "assays", "qc_records", "observations", "inventory_records"),
            drop_fields=_GENOMIC_DROP_FIELDS,
        )
    return result


def preflight_genomic_instability_oncogenic_empirical(
    source_id: str,
    document: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    *,
    raw_bytes: bytes,
    raw_stats: _strict_json.RawJsonStats,
    config: LedgerConfig,
    facade: Any = None,
) -> SourcePlan:
    plan_dict = _run_genomic_impl(
        source_id, document, pin, scope_id,
        _preflight_only=True, raw_stats=raw_stats, config=config, facade=facade,
    )
    return SourcePlan(
        source_id=source_id,
        schema_id=GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA,
        scope_id=scope_id,
        pin=pin,
        raw_bytes=raw_bytes,
        raw_stats=raw_stats,
        report=plan_dict["native_report"],
        raw_accounting=plan_dict["raw_accounting"],
        domain_plans=plan_dict["domains"],
        adapter_usage=plan_dict["resource_usage"],
        identifier_cache=plan_dict["identifier_cache"],
        extra={"legacy_plan": plan_dict},
    )


def adapt_genomic_instability_oncogenic_empirical(
    source_id: str,
    document: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    _preflight_only: bool = False,
    _cached_plan: Mapping[str, Any] | None = None,
    _accounting_only: bool = False,
    *,
    plan: SourcePlan | None = None,
    version: int = 1,
    config: LedgerConfig | None = None,
    facade: Any = None,
) -> dict[str, Any]:
    if plan is not None:
        return _run_genomic_impl(
            source_id, plan.report, pin, scope_id,
            _preflight_only=False, _cached_plan=plan.extra["legacy_plan"],
            version=version, config=config, facade=facade,
        )
    if not _preflight_only and _cached_plan is None:
        planned = _run_genomic_impl(
            source_id, document, pin, scope_id,
            _preflight_only=True, config=config, facade=facade,
        )
        return _run_genomic_impl(
            source_id, document, pin, scope_id,
            _preflight_only=False, _cached_plan=planned,
            version=version, config=config, facade=facade,
        )
    return _run_genomic_impl(
        source_id, document, pin, scope_id,
        _preflight_only=_preflight_only, _cached_plan=_cached_plan,
        _accounting_only=_accounting_only, version=version, config=config, facade=facade,
    )


def enforce_genomic_aggregate_preflight(
    resources: Sequence[Mapping[str, Any]],
    config: LedgerConfig | None = None,
) -> None:
    enforce_schema_aggregate_preflight(resources, GENOMIC_SCHEMA_CONFIG, config or LedgerConfig())


# ---------------------------------------------------------------------------
# Wave 29: Delivery cell coverage empirical
# ---------------------------------------------------------------------------

def _canonical_delivery_number(value: Any) -> str:
    if type(value) is bool:
        raise ValueError("booleans are not JSON numbers in canonical numeric fields")
    if isinstance(value, (int, Decimal)):
        if isinstance(value, Decimal) and not value.is_finite():
            raise ValueError("canonical number must be finite")
    elif isinstance(value, float):
        if not math.isfinite(value):
            raise ValueError("canonical number must be finite")
    else:
        raise ValueError("canonical number must be a JSON number")
    return _strict_json.canonical_number(value)


def _canonical_delivery_json(value: Any, *, max_nesting: int = 128) -> bytes:
    return _strict_json.encode_canonical_json(
        value,
        max_nesting=max_nesting,
        ensure_ascii=False,
        label="delivery-coverage empirical report",
    )


def _parse_delivery_raw_json(raw: bytes, *, max_nesting: int = 128) -> Any:
    return _strict_json.parse_bounded_json(
        raw,
        label="delivery-coverage input",
        max_nesting=max_nesting,
        parse_mode="decimal",
    )


def _delivery_context_id(
    prefix: str, value: Any, source_sha256: str, *, max_nesting: int = 128,
) -> str:
    return _schema_context_id(
        prefix, value, source_sha256,
        lambda v: _canonical_delivery_json(v, max_nesting=max_nesting),
    )


def _empty_delivery_identifier_cache() -> dict[str, Any]:
    return _empty_identifier_cache()


def _delivery_identifier_cache_digest(
    identifier_cache: Mapping[str, Any], source_sha256: str, *, max_nesting: int = 128,
) -> str:
    return _identifier_cache_digest(identifier_cache, source_sha256, "delivery-coverage", max_nesting)


def _delivery_occurrence_identifier_digest(
    identifiers: Sequence[tuple[str, Any, str | None]],
) -> str:
    return _occurrence_identifier_digest(identifiers)


def _delivery_json_stats(
    value: Any,
    config: LedgerConfig | None = None,
    *,
    source_id: str | None = None,
) -> tuple[int, int, int]:
    return _schema_json_stats(value, DELIVERY_SCHEMA_CONFIG, config or LedgerConfig(), source_id=source_id)


def _delivery_raw_structural_work(
    document: Mapping[str, Any],
    config: LedgerConfig | None = None,
    *,
    source_id: str | None = None,
) -> tuple[int, int]:
    return _raw_structural_work(document, DELIVERY_SCHEMA_CONFIG, config or LedgerConfig(), source_id=source_id)


def _delivery_symbolic_object_size(
    entries: Sequence[tuple[str, Any]],
    level: int,
    canonical_number: Callable[[Any], str] = _canonical_delivery_number,
) -> int:
    return _schema_symbolic_object_size(entries, level, canonical_number)


def _delivery_source_fields(
    source_id: str,
    report: Mapping[str, Any],
    domains: Sequence[Mapping[str, Any]],
    adapter_resource_usage: Mapping[str, Any],
    native_inventory: Mapping[str, Any],
    clone: Callable[[Any], Any],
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
    clone: Callable[[Any], Any],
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


def _delivery_source_symbolic_size(
    source_id: str,
    report: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    domains: Sequence[Mapping[str, Any]],
    adapter_resource_usage: Mapping[str, Any],
    native_inventory: Mapping[str, Any],
    level: int,
    *,
    canonical_number: Callable[[Any], str] = _canonical_delivery_number,
) -> int:
    base, fields = _delivery_source_parts(
        source_id, report, pin, scope_id, domains, adapter_resource_usage,
        native_inventory, _identity,
    )
    return _delivery_symbolic_object_size([*base.items(), *fields.items()], level, canonical_number)


def _delivery_source_result(
    source_id: str,
    report: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    domains: Sequence[Mapping[str, Any]],
    adapter_resource_usage: Mapping[str, Any],
    native_inventory: Mapping[str, Any],
    clone: Callable[[Any], Any],
) -> dict[str, Any]:
    base, fields = _delivery_source_parts(
        source_id, report, pin, scope_id, domains, adapter_resource_usage, native_inventory, clone,
    )
    return _schema_source_result(base, fields)


def _delivery_pin_copy(pin: Any, source_id: str, label: str) -> dict[str, Any]:
    if not isinstance(pin, Mapping):
        raise ValueError(f"source {source_id} {label} pin must be an object")
    try:
        copied = copy.deepcopy(dict(pin))
    except (TypeError, ValueError, RecursionError) as error:
        raise ValueError(f"source {source_id} {label} pin cannot be copied: {error}") from error
    bytes_value = copied.get("bytes")
    sha_value = copied.get("sha256")
    path_value = copied.get("path")
    if type(bytes_value) is not int or bytes_value < 0:
        raise ValueError(f"source {source_id} {label} pin bytes must be a nonnegative integer")
    if not isinstance(sha_value, str) or SHA256_RE.fullmatch(sha_value) is None:
        raise ValueError(f"source {source_id} {label} pin sha256 must be 64 lowercase hexadecimal characters")
    if path_value is not None and not isinstance(path_value, str):
        raise ValueError(f"source {source_id} {label} pin path must be a string")
    return copied


def _delivery_plan_snapshot(
    source_id: str, scope_id: str, report: Mapping[str, Any], pin: Mapping[str, Any],
) -> dict[str, Any]:
    return {
        "source_id": source_id,
        "scope_id": scope_id,
        "native_report": copy.deepcopy(report),
        "pin": copy.deepcopy(dict(pin)),
    }


def _delivery_validate_native_report(
    report: Mapping[str, Any],
    source_id: str,
    validate_fn: Callable[..., dict[str, Any]] | None = None,
) -> dict[str, Any]:
    fn = validate_fn or delivery_cell_coverage_empirical._validate_emitted_report
    try:
        return fn(report, source_id=source_id)
    except (
        TypeError, AttributeError, KeyError, IndexError,
        OverflowError, RecursionError, ArithmeticError,
    ) as error:
        raise ValueError(f"source {source_id} delivery-coverage report is malformed: {error}") from error


def _delivery_validate_raw_source(
    document: Mapping[str, Any],
    raw_bytes: bytes,
    pin: Mapping[str, Any],
    source_id: str,
    *,
    config: LedgerConfig | None = None,
    parse_raw_fn: Callable[[bytes], Any] | None = None,
) -> None:
    cfg = config or LedgerConfig()
    limit = cfg.max_delivery_source_bytes
    if len(raw_bytes) > limit:
        raise ValueError(
            f"source {source_id}: delivery-coverage adapter source_bytes exceeds {limit} (used {len(raw_bytes)}) before raw source verification"
        )
    parser = parse_raw_fn or _parse_delivery_raw_json
    try:
        parsed_raw = parser(raw_bytes)
    except (
        TypeError, ValueError, KeyError, IndexError,
        OverflowError, RecursionError, ArithmeticError, UnicodeError,
    ) as error:
        raise ValueError(f"source {source_id} delivery-coverage raw report source is not valid strict bounded JSON: {error}") from error
    if not isinstance(parsed_raw, Mapping):
        raise ValueError(f"source {source_id} delivery-coverage raw report source must be a JSON object")
    if not _json_exact_equal(parsed_raw, document):
        raise ValueError(f"source {source_id} delivery-coverage current document does not match parsed raw report source bytes")
    actual_bytes = len(raw_bytes)
    actual_sha256 = hashlib.sha256(raw_bytes).hexdigest()
    if pin["bytes"] != actual_bytes or pin["sha256"] != actual_sha256:
        raise ValueError(
            f"source {source_id} delivery-coverage current pin does not match raw report source bytes: "
            f"pin bytes {pin['bytes']} sha256 {pin['sha256']} != "
            f"raw bytes {actual_bytes} sha256 {actual_sha256}"
        )


def _delivery_raw_accounting(
    report: Mapping[str, Any],
    source_id: str,
    *,
    raw_stats: _strict_json.RawJsonStats | None = None,
    config: LedgerConfig | None = None,
    raw_work_fn: Callable[[Mapping[str, Any]], tuple[int, int]] | None = None,
) -> dict[str, int]:
    cfg = config or LedgerConfig()
    try:
        if raw_stats is not None:
            if raw_stats.nodes > cfg.max_delivery_json_nodes:
                raise ValueError(
                    f"source {source_id}: delivery-coverage raw JSON nodes exceed {cfg.max_delivery_json_nodes} (used {raw_stats.nodes})"
                )
            if raw_stats.max_depth > cfg.max_delivery_json_nesting:
                raise ValueError(
                    f"source {source_id}: delivery-coverage raw JSON nesting exceeds {cfg.max_delivery_json_nesting} (used {raw_stats.max_depth})"
                )
            if raw_stats.string_bytes > cfg.max_delivery_json_string_bytes:
                raise ValueError(
                    f"source {source_id}: delivery-coverage raw JSON string bytes exceed {cfg.max_delivery_json_string_bytes} (used {raw_stats.string_bytes})"
                )
            json_nodes, json_nesting, json_string_bytes = (
                raw_stats.nodes, raw_stats.max_depth, raw_stats.string_bytes,
            )
        else:
            json_nodes, json_nesting, json_string_bytes = _delivery_json_stats(report, cfg, source_id=source_id)
        if raw_work_fn is not None:
            raw_registry_items, raw_structure_work = raw_work_fn(report)
        else:
            raw_registry_items, raw_structure_work = _delivery_raw_structural_work(report, cfg, source_id=source_id)
    except (TypeError, KeyError, AttributeError, IndexError, OverflowError, RecursionError) as error:
        raise ValueError(f"source {source_id} delivery-coverage raw accounting is malformed: {error}") from error
    return {
        "json_nodes": json_nodes,
        "json_nesting": json_nesting,
        "json_string_bytes": json_string_bytes,
        "raw_registry_items": raw_registry_items,
        "raw_structure_work": raw_structure_work,
    }


def _delivery_usage_record(
    pin: Mapping[str, Any],
    raw_accounting: Mapping[str, int],
    report: Mapping[str, Any],
    planned_status_records: int,
    planned_occurrence_total: int,
    config: LedgerConfig | None = None,
    *,
    source_id: str | None = None,
) -> dict[str, Any]:
    cfg = config or LedgerConfig()
    preflight_status_work = planned_status_records + planned_occurrence_total
    usage: dict[str, Any] = {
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
    prefix = f"source {source_id}: " if source_id else ""
    for usage_key, limit_name in DELIVERY_SCHEMA_CONFIG["adapter_limits"]:
        limit = cfg.by_const_name(limit_name)
        usage[usage_key]["limit"] = limit
        used = usage[usage_key]["used"]
        if usage_key != "serialized_lower_bound_bytes" and used > limit:
            raise ValueError(
                f"{prefix}delivery-coverage adapter {usage_key} exceeds {limit} (used {used}) before occurrence/status materialization"
            )
    return usage


def _run_delivery_impl(
    source_id: str,
    document: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    *,
    _preflight_only: bool = False,
    _cached_plan: Mapping[str, Any] | None = None,
    _accounting_only: bool = False,
    _internal_validated_plan: bool = False,
    _raw_bytes: bytes | None = None,
    raw_stats: _strict_json.RawJsonStats | None = None,
    version: int = 1,
    config: LedgerConfig | None = None,
    facade: Any = None,
) -> dict[str, Any]:
    cfg = LedgerConfig.from_module(facade) if config is None else config
    validate_fn = resolve_hook(
        facade,
        "_validate_delivery_cell_coverage_empirical_report",
        delivery_cell_coverage_empirical._validate_emitted_report,
    )
    parse_raw_fn = resolve_hook(facade, "_parse_delivery_raw_json", None)
    canon_num = resolve_hook(facade, "_canonical_delivery_number", _canonical_delivery_number)
    serialized_size_fn = resolve_hook(facade, "_strict_json_serialized_size", _strict_json_serialized_size)
    coverage_fields_fn = resolve_hook(facade, "_coverage_eligibility_fields", _coverage_eligibility_fields)
    empirical_domain_fn = resolve_hook(facade, "_empirical_domain", _empirical_domain)
    source_result_fn = resolve_hook(facade, "_delivery_source_result", _delivery_source_result)
    symbolic_size_fn = resolve_hook(facade, "_delivery_source_symbolic_size", _delivery_source_symbolic_size)
    raw_work_fn = resolve_hook(facade, "_delivery_raw_structural_work", None)

    ctx_fn = resolve_hook(facade, "_delivery_context_id", None)
    digest_fn = resolve_hook(facade, "_delivery_identifier_cache_digest", None)
    occ_fn = resolve_hook(facade, "_delivery_occurrence_identifier_digest", None)

    def context_id(prefix: str, value: Any, sha: str) -> str:
        if ctx_fn is not None:
            return ctx_fn(prefix, value, sha)
        return _delivery_context_id(prefix, value, sha, max_nesting=cfg.max_delivery_json_nesting)

    def cache_digest(cache: Mapping[str, Any], sha: str) -> str:
        if digest_fn is not None:
            return digest_fn(cache, sha)
        return _delivery_identifier_cache_digest(cache, sha, max_nesting=cfg.max_delivery_json_nesting)

    def occ_digest(ids: Sequence[tuple[str, Any, str | None]]) -> str:
        if occ_fn is not None:
            return occ_fn(ids)
        return _delivery_occurrence_identifier_digest(ids)

    clone: Callable[[Any], Any] = _identity if _preflight_only else copy.deepcopy
    if _cached_plan is not None:
        if _internal_validated_plan:
            report = _cached_plan_current_report(
                document, _cached_plan, source_id, scope_id, pin, "delivery-coverage",
            )
            verified_pin = _delivery_pin_copy(pin, source_id, "current")
            plan_binding = _cached_plan.get(DELIVERY_PLAN_BINDING_FIELD)
            raw_accounting = _cached_plan.get("raw_accounting")
            if not isinstance(raw_accounting, Mapping):
                raise ValueError(f"source {source_id} delivery-coverage cached plan is missing raw_accounting")
            for key in ("json_nodes", "json_nesting", "json_string_bytes", "raw_registry_items", "raw_structure_work"):
                if type(raw_accounting.get(key)) is not int:
                    raise ValueError(f"source {source_id} delivery-coverage cached plan raw_accounting {key} must be an int")
        else:
            if not isinstance(document, Mapping):
                raise ValueError(f"source {source_id} report must be a JSON object")
            verified_pin = _delivery_pin_copy(pin, source_id, "current")
            _cached_plan_current_report(
                document, _cached_plan, source_id, scope_id, verified_pin, "delivery-coverage",
            )
            cached_report = _cached_plan.get("native_report")
            if not isinstance(cached_report, Mapping):
                raise ValueError(f"source {source_id} delivery-coverage cached plan native_report must be an object")
            cached_binding = _cached_plan.get(DELIVERY_PLAN_BINDING_FIELD)
            binding_report = cached_binding.get("native_report") if isinstance(cached_binding, Mapping) else None
            if not _json_exact_equal(cached_report, document):
                raise ValueError(
                    f"source {source_id} delivery-coverage cached plan native_report does not match current document"
                )
            if isinstance(binding_report, Mapping) and not _json_exact_equal(cached_report, binding_report):
                raise ValueError(
                    f"source {source_id} delivery-coverage cached plan native_report does not match immutable snapshot; inconsistent or forged native report"
                )
            report = _delivery_validate_native_report(document, source_id, validate_fn)
            if _raw_bytes is not None:
                raw_source_bytes = _raw_bytes if isinstance(_raw_bytes, bytes) else bytes(_raw_bytes)
                _delivery_validate_raw_source(
                    document, raw_source_bytes, verified_pin, source_id,
                    config=cfg, parse_raw_fn=parse_raw_fn,
                )
            elif _accounting_only or not _preflight_only:
                raise ValueError(
                    f"source {source_id} delivery-coverage external cached plan requires raw report source bytes"
                )
            inventory_count = len(report["inventory_records"])
            if inventory_count > cfg.max_delivery_inventory_records:
                raise ValueError(
                    f"source {source_id}: delivery-coverage adapter inventory_records exceeds {cfg.max_delivery_inventory_records} (used {inventory_count}) before occurrence/status materialization"
                )
            raw_accounting = _delivery_raw_accounting(report, source_id, config=cfg, raw_work_fn=raw_work_fn)
            plan_binding = _delivery_plan_snapshot(source_id, scope_id, report, verified_pin)
            cached_pin = _cached_plan.get("pin")
            if not isinstance(cached_pin, Mapping) or not _json_exact_equal(cached_pin, verified_pin):
                raise ValueError(f"source {source_id} delivery-coverage cached plan pin does not match current pin")
            if cached_binding is not None:
                if not isinstance(cached_binding, Mapping):
                    raise ValueError(f"source {source_id} delivery-coverage cached plan binding must be an object")
                binding_pin = cached_binding.get("pin")
                if not isinstance(binding_pin, Mapping) or not _json_exact_equal(binding_pin, verified_pin):
                    raise ValueError(
                        f"source {source_id} delivery-coverage cached plan pin does not match immutable snapshot"
                    )
                allow_rebound = (
                    _cached_plan.get("accounting_only") is True
                    and _cached_plan.get("source_id") == source_id
                )
                if allow_rebound:
                    rebound_snapshot = {**plan_binding, "source_id": cached_binding.get("source_id")}
                    if not _json_exact_equal(cached_binding, rebound_snapshot):
                        raise ValueError(f"source {source_id} delivery-coverage cached plan binding does not match current source")
                elif not _json_exact_equal(cached_binding, plan_binding):
                    raise ValueError(f"source {source_id} delivery-coverage cached plan binding does not match current source")
    else:
        if not isinstance(document, Mapping):
            raise ValueError(f"source {source_id} report must be a JSON object")
        verified_pin = _delivery_pin_copy(pin, source_id, "current")
        raw_accounting = _delivery_raw_accounting(
            document, source_id, raw_stats=raw_stats, config=cfg, raw_work_fn=raw_work_fn,
        )
        if _raw_bytes is not None:
            raw_source_bytes = _raw_bytes if isinstance(_raw_bytes, bytes) else bytes(_raw_bytes)
            if len(raw_source_bytes) > cfg.max_delivery_source_bytes:
                raise ValueError(
                    f"source {source_id}: delivery-coverage adapter source_bytes exceeds {cfg.max_delivery_source_bytes} (used {len(raw_source_bytes)}) before native validation"
                )
        elif _preflight_only or _accounting_only:
            raw_source_bytes = _canonical_delivery_json(document, max_nesting=cfg.max_delivery_json_nesting)
            if verified_pin["bytes"] != len(raw_source_bytes) or verified_pin["sha256"] != hashlib.sha256(raw_source_bytes).hexdigest():
                raise ValueError(f"source {source_id} delivery-coverage external preflight requires raw report source bytes matching pin")
        else:
            raise ValueError(f"source {source_id} delivery-coverage external call requires raw report source bytes")
        verified_bytes = int(verified_pin["bytes"])
        if verified_bytes > cfg.max_delivery_source_bytes:
            raise ValueError(
                f"source {source_id}: delivery-coverage adapter source_bytes exceeds {cfg.max_delivery_source_bytes} (used {verified_bytes}) before native validation"
            )
        if document.get("schema_id") != DELIVERY_CELL_COVERAGE_EMPIRICAL_SCHEMA:
            raise ValueError(f"source {source_id} has unsupported delivery-coverage empirical schema")
        if document.get("scope_id") != scope_id:
            raise ValueError(f"source {source_id} scope_id does not match its declared request scope label")
        if (
            document.get("analysis_kind") != DELIVERY_CELL_COVERAGE_EMPIRICAL_ANALYSIS_KIND
            or document.get("scope_key") != DELIVERY_CELL_COVERAGE_SCOPE_KEY
            or document.get("research_only") is not True
            or document.get("scope_provenance") != "declared_unverified"
            or document.get("scope_authenticated") is not False
            or document.get("nonclaims") != DELIVERY_CELL_COVERAGE_EMPIRICAL_NONCLAIMS
        ):
            raise ValueError(f"source {source_id} has inconsistent delivery-coverage empirical identity/nonclaims")
        completeness = document.get("research_completeness")
        claim_flags = document.get("claim_flags")
        if (
            not isinstance(completeness, Mapping)
            or completeness.get("maximum_positive_claim") not in ("none", DELIVERY_CELL_COVERAGE_MAXIMUM_POSITIVE_CLAIM)
            or not isinstance(claim_flags, Mapping)
            or not claim_flags
            or any(value is not False for value in claim_flags.values())
        ):
            raise ValueError(f"source {source_id} has inconsistent delivery-coverage readiness or claim ceilings")
        report = _delivery_validate_native_report(document, source_id, validate_fn)
        if raw_stats is None:
            _delivery_validate_raw_source(
                document, raw_source_bytes, verified_pin, source_id,
                config=cfg, parse_raw_fn=parse_raw_fn,
            )
        inventory_count = len(report["inventory_records"])
        if inventory_count > cfg.max_delivery_inventory_records:
            raise ValueError(
                f"source {source_id}: delivery-coverage adapter inventory_records exceeds {cfg.max_delivery_inventory_records} (used {inventory_count}) before occurrence/status materialization"
            )
        plan_binding = _delivery_plan_snapshot(source_id, scope_id, report, verified_pin)

    def indexes(registry: str, id_field: str) -> dict[str, int]:
        return {item[id_field]: index for index, item in enumerate(report[registry])}

    strata = {item["stratum_id"]: item for item in report["strata"]}
    stratum_indexes = indexes("strata", "stratum_id")
    arms = {item["arm_id"]: item for item in report["arms"]}
    arm_indexes = indexes("arms", "arm_id")
    assignment_components = {item["component_id"]: item for item in report["assignment_components"]}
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
        item["observation_id"]: (index, item) for index, item in enumerate(report["observation_assessments"])
    }
    qc_by_requirement: dict[str, list[Mapping[str, Any]]] = {}
    qc_assessments_by_requirement: dict[str, list[Mapping[str, Any]]] = {}
    for item in report["qc_records"]:
        qc_by_requirement.setdefault(item["requirement_id"], []).append(item)
    for item in report["qc_assessments"]:
        qc_assessments_by_requirement.setdefault(item["requirement_id"], []).append(item)
    allocation_by_arm = {item["arm_id"]: item for item in report["allocation_conservation"]}
    independence_by_arm = {item["arm_id"]: item for item in report["independence_accounting"]}
    analyzed_unit_ids_all = {unit_id for arm in report["arms"] for unit_id in arm["analyzed_unit_ids"]}
    unallocated_unit_ids = tuple(sorted(unit_id for unit_id in units if unit_id not in analyzed_unit_ids_all))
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
        source_identifiers.append(("provenance_kind_ids", spatial_scope["provenance"]["record_kind"], "/research_scope/spatial_scope/provenance/record_kind"))
    for locus_index, locus in enumerate(index_exposure["target_locus_ids"]):
        source_identifiers.extend([
            ("target_locus_ids", locus, f"/index_exposure/target_locus_ids/{locus_index}"),
            ("locus_ids", locus, f"/index_exposure/target_locus_ids/{locus_index}"),
        ])
    component_keys_pointer = next(
        (f"/arms/{arm_index}/component_keys" for arm_index, arm in enumerate(report["arms"]) if sorted(arm["component_keys"]) == sorted(index_exposure["component_set"])),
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
        timestamp = canon_num(value)
        source_identifiers.append(("administration_timepoint_ids", timestamp, f"/index_exposure/administration_times/{time_index}"))
    for inventory_index, inventory_record in enumerate(report["inventory_records"]):
        source_identifiers.extend([
            ("inventory_ids", inventory_record["inventory_id"], f"/inventory_records/{inventory_index}/inventory_id"),
            ("inventory_context_ids", inventory_record["context"], f"/inventory_records/{inventory_index}/context"),
            ("provenance_kind_ids", inventory_record["provenance"]["record_kind"], f"/inventory_records/{inventory_index}/provenance/record_kind"),
        ])

    if _cached_plan is None:
        identifier_cache = _empty_delivery_identifier_cache()
    else:
        identifier_cache = _validate_identifier_cache(_cached_plan.get("identifier_cache"), source_id, "delivery-coverage")
        if not _cached_plan.get("accounting_only"):
            cached_domains = _cached_plan.get("domains")
            if not isinstance(cached_domains, Mapping):
                raise ValueError(f"source {source_id} delivery-coverage cached plan domains must be an object")
            for cached_domain in DELIVERY_CELL_COVERAGE_EMPIRICAL_DOMAINS.values():
                cached_domain_plan = cached_domains.get(cached_domain)
                if not isinstance(cached_domain_plan, Mapping):
                    raise ValueError(f"source {source_id} delivery-coverage cached plan is missing domain plan for {cached_domain}")
                cached_occurrences = cached_domain_plan.get("occurrences")
                if isinstance(cached_occurrences, (str, bytes, bytearray)) or not isinstance(cached_occurrences, Sequence):
                    raise ValueError(f"source {source_id} delivery-coverage cached occurrence plans for {cached_domain} must be an array")
                for occurrence_index, cached_occurrence in enumerate(cached_occurrences):
                    if not isinstance(cached_occurrence, Mapping):
                        raise ValueError(f"source {source_id} delivery-coverage cached occurrence plan {cached_domain}[{occurrence_index}] must be an object")
                    missing_occurrence_keys = [key for key in ("occurrence_id", "identifier_count", "identifier_digest") if key not in cached_occurrence]
                    if missing_occurrence_keys:
                        raise ValueError(f"source {source_id} delivery-coverage cached occurrence plan {cached_domain}[{occurrence_index}] is missing required field(s): {', '.join(missing_occurrence_keys)}")
                    if type(cached_occurrence["identifier_count"]) is not int or not isinstance(cached_occurrence["identifier_digest"], str):
                        raise ValueError(f"source {source_id} delivery-coverage cached occurrence plan {cached_domain}[{occurrence_index}] has malformed identifier metadata")

    requirement_identifier_cache: dict[tuple[str, bool], list[tuple[str, Any, str | None]]] = {}
    stratum_identifier_cache: dict[str, tuple[tuple[str, Any, str | None], ...]] = {}
    arm_identifier_cache: dict[str, tuple[tuple[str, Any, str | None], ...]] = {}
    assay_identifier_cache: dict[str, tuple[tuple[str, Any, str | None], ...]] = {}
    qc_identifier_cache: dict[str, tuple[tuple[str, Any, str | None], ...]] = {}

    def stratum_identifiers(stratum_id: str) -> tuple[tuple[str, Any, str | None], ...]:
        cached = stratum_identifier_cache.get(stratum_id)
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
        stratum_identifier_cache[stratum_id] = cached
        return cached

    def arm_identifiers(arm_id: str) -> tuple[tuple[str, Any, str | None], ...]:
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
            ("provenance_kind_ids", arm["provenance"]["record_kind"], f"/arms/{index}/provenance/record_kind"),
        ]
        if arm["control_kind"] is not None:
            result.append(("control_kind_ids", arm["control_kind"], f"/arms/{index}/control_kind"))
        for key in arm["component_keys"]:
            result.append(("component_key_ids", key, f"/arms/{index}/component_keys"))
        cached = tuple(result)
        arm_identifier_cache[arm_id] = cached
        return cached

    def arm_analyzed_units(arm_id: str, cache: MutableMapping[str, Any] = identifier_cache) -> tuple[str, ...]:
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

    def component_identifiers(component_id: str, cache: MutableMapping[str, Any] = identifier_cache) -> tuple[tuple[str, Any, str | None], ...]:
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

    def unit_base_identifiers(unit_id: str, cache: MutableMapping[str, Any] = identifier_cache) -> tuple[tuple[str, Any, str | None], ...]:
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

    def unit_terminal_identifiers(unit_id: str, cache: MutableMapping[str, Any] = identifier_cache) -> tuple[tuple[str, Any, str | None], ...]:
        target = cache["unit_terminal_identifiers"]
        cached = target.get(unit_id)
        if cached is not None:
            return cached
        index = unit_indexes[unit_id]
        unit = units[unit_id]
        result: list[tuple[str, Any, str | None]] = [("followup_disposition_ids", unit["followup_disposition"], f"/units/{index}/followup_disposition")]
        if unit["followup_exit_time"] is not None:
            result.append(("timepoint_ids", canon_num(unit["followup_exit_time"]), f"/units/{index}/followup_exit_time"))
        cached = tuple(result)
        target[unit_id] = cached
        return cached

    def unallocated_unit_inventory(cache: MutableMapping[str, Any] = identifier_cache) -> tuple[tuple[str, tuple[Any, ...], tuple[Any, ...]], ...]:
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

    def requirement_identifiers(requirement: Mapping[str, Any], *, include_schedule: bool = True) -> tuple[tuple[str, Any, str | None], ...]:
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
            phase_map = {
                "primary": "primary_timepoint_ids",
                "followup": "followup_timepoint_ids",
                "withdrawal": "withdrawal_timepoint_ids",
                "turnover": "turnover_timepoint_ids",
                "redose": "redose_timepoint_ids",
                "substrate_transition": "substrate_transition_timepoint_ids",
            }
            for schedule_index, schedule_entry in enumerate(requirement["schedule"]):
                timestamp = canon_num(schedule_entry["time"])
                phase = schedule_entry["phase"]
                time_pointer = f"/requirements/{index}/schedule/{schedule_index}/time"
                result.extend([
                    ("phase_ids", phase, f"/requirements/{index}/schedule/{schedule_index}/phase"),
                    ("timepoint_ids", timestamp, time_pointer),
                ])
                phase_time_kind = phase_map.get(phase)
                if phase_time_kind is not None:
                    result.append((phase_time_kind, timestamp, time_pointer))
        requirement_identifier_cache[cache_key] = result
        return tuple(result)

    def assay_identifiers(assay: Mapping[str, Any]) -> tuple[tuple[str, Any, str | None], ...]:
        assay_id = assay["assay_id"]
        cached = assay_identifier_cache.get(assay_id)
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
        assay_identifier_cache[assay_id] = cached
        return cached

    def qc_identifiers(requirement_id: str) -> tuple[tuple[str, Any, str | None], ...]:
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
        cached = tuple(result)
        qc_identifier_cache[requirement_id] = cached
        return cached

    if _cached_plan is None:
        populate_identifier_cache(identifier_cache)
    elif not _preflight_only and not _accounting_only:
        expected_identifier_cache = populate_identifier_cache(_empty_delivery_identifier_cache())
        if cache_digest(expected_identifier_cache, pin["sha256"]) != cache_digest(identifier_cache, pin["sha256"]):
            raise ValueError(f"source {source_id} delivery-coverage cached plan identifier_cache digest mismatch")

    def spatial_scope_identifiers() -> list[tuple[str, Any, str | None]]:
        if spatial_scope is None:
            return []
        result: list[tuple[str, Any, str | None]] = []
        for region_index, region_id in enumerate(spatial_scope["region_ids"]):
            result.append(("region_ids", region_id, f"/research_scope/spatial_scope/region_ids/{region_index}"))
        minimum = canon_num(spatial_scope["minimum_region_fraction"])
        result.extend([
            ("minimum_region_fraction_ids", minimum, "/research_scope/spatial_scope/minimum_region_fraction"),
            ("coverage_fraction_ids", minimum, "/research_scope/spatial_scope/minimum_region_fraction"),
        ])
        for level_index, level in enumerate(spatial_scope["reported_quantile_levels"]):
            result.append(("quantile_level_ids", canon_num(level), f"/research_scope/spatial_scope/reported_quantile_levels/{level_index}"))
        return result

    def longitudinal_identifiers() -> list[tuple[str, Any, str | None]]:
        if longitudinal_design is None:
            return []
        result: list[tuple[str, Any, str | None]] = [
            ("longitudinal_design_ids", longitudinal_design["design_id"], "/longitudinal_design/design_id"),
            ("provenance_kind_ids", longitudinal_design["provenance"]["record_kind"], "/longitudinal_design/provenance/record_kind"),
        ]
        primary = canon_num(longitudinal_design["primary_time"])
        result.extend([("timepoint_ids", primary, "/longitudinal_design/primary_time"), ("primary_timepoint_ids", primary, "/longitudinal_design/primary_time")])
        for field, kind in (
            ("followup_times", "followup_timepoint_ids"),
            ("turnover_times", "turnover_timepoint_ids"),
            ("redose_times", "redose_timepoint_ids"),
            ("substrate_transition_times", "substrate_transition_timepoint_ids"),
        ):
            for time_index, value in enumerate(longitudinal_design[field]):
                timestamp = canon_num(value)
                pointer = f"/longitudinal_design/{field}/{time_index}"
                result.extend([("timepoint_ids", timestamp, pointer), (kind, timestamp, pointer)])
        withdrawal = longitudinal_design["withdrawal_time"]
        if withdrawal is not None:
            timestamp = canon_num(withdrawal)
            result.extend([("timepoint_ids", timestamp, "/longitudinal_design/withdrawal_time"), ("withdrawal_timepoint_ids", timestamp, "/longitudinal_design/withdrawal_time")])
        return result

    def observation_identifiers(record: Mapping[str, Any]) -> list[tuple[str, Any, str | None]]:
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
            ("timepoint_ids", canon_num(record["scheduled_time"]), f"{pointer}/scheduled_time"),
            ("timepoint_ids", canon_num(record["actual_time"]), f"{pointer}/actual_time"),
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
                (phase_time_kind, canon_num(record["scheduled_time"]), f"{pointer}/scheduled_time"),
                (phase_time_kind, canon_num(record["actual_time"]), f"{pointer}/actual_time"),
            ])
        if record["species_model_branch_identity"] is not None:
            result.append(("species_model_branch_identity_ids", record["species_model_branch_identity"], f"{pointer}/species_model_branch_identity"))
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
            result.extend([("region_ids", region_id, region_pointer), ("scope_region_ids", region_id, region_pointer)])
        for region_index, region_id in enumerate(record["affected_region_ids"]):
            region_pointer = f"{pointer}/affected_region_ids/{region_index}"
            result.extend([("region_ids", region_id, region_pointer), ("affected_region_ids", region_id, region_pointer)])
        if record["region_coverage_fraction"] is not None:
            fraction = canon_num(record["region_coverage_fraction"])
            result.extend([("coverage_fraction_ids", fraction, f"{pointer}/region_coverage_fraction"), ("region_coverage_fraction_ids", fraction, f"{pointer}/region_coverage_fraction")])
        if record["observed_minimum_fraction"] is not None:
            fraction = canon_num(record["observed_minimum_fraction"])
            result.extend([("coverage_fraction_ids", fraction, f"{pointer}/observed_minimum_fraction"), ("observed_minimum_fraction_ids", fraction, f"{pointer}/observed_minimum_fraction")])
        for quantile_index, value in enumerate(record["quantile_values"]):
            result.append(("quantile_value_ids", canon_num(value), f"{pointer}/quantile_values/{quantile_index}"))
        for time_index, value in enumerate(record["administration_times_mirror"]):
            timestamp = canon_num(value)
            time_pointer = f"{pointer}/administration_times_mirror/{time_index}"
            result.extend([("timepoint_ids", timestamp, time_pointer), ("administration_timepoint_ids", timestamp, time_pointer)])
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

    def inventory_domain_identifiers(domain: str, add: Callable[[str, Any, str | None], None]) -> None:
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
        return coverage_fields_fn(native_status, eligible, codes, coverage_status)

    early_status_records = 0
    early_status_work = 0
    early_occurrence_total = 0
    native_serialized_floor = 0
    early_native_usage: dict[str, tuple[int, int]] = {}
    if _cached_plan is None or _cached_plan.get("accounting_only") or _preflight_only:
        native_serialized_floor = serialized_size_fn(report, 1, canon_num) + cfg.max_delivery_serialized_margin_bytes
        if native_serialized_floor > cfg.max_delivery_adapter_serialized_bytes:
            raise ValueError(
                f"source {source_id}: delivery-coverage adapter serialized lower bound exceeds {cfg.max_delivery_adapter_serialized_bytes} (used {native_serialized_floor}) before occurrence/status materialization"
            )
        early_occurrence_total = len(report["observations"])
        early_native_usage = {
            "raw_registry_items": (raw_accounting["raw_registry_items"], cfg.max_delivery_raw_registry_items),
            "raw_structure_work": (raw_accounting["raw_structure_work"], cfg.max_delivery_raw_structure_work),
            "candidate_scopes": (report["resource_usage"]["budget"]["candidate_scopes"], cfg.max_delivery_candidate_scopes),
            "occurrences": (early_occurrence_total + len(report["inventory_records"]), cfg.max_delivery_occurrences),
            "comparisons": (report["resource_usage"]["budget"]["required_combinations"], cfg.max_delivery_comparisons),
            "units_assignments": (len(report["units"]) + len(report["assignment_components"]), cfg.max_delivery_units_assignments),
            "arms_strata": (len(report["arms"]) + len(report["strata"]), cfg.max_delivery_arms_strata),
            "requirements_schedules": (len(report["requirements"]) + sum(len(item["schedule"]) for item in report["requirements"]), cfg.max_delivery_requirements_schedules),
            "assay_qc": (len(report["assays"]) + len(report["qc_records"]), cfg.max_delivery_assay_qc),
            "observations": (len(report["observations"]), cfg.max_delivery_observations),
        }
        for usage_key, (used, limit) in early_native_usage.items():
            if used > limit:
                raise ValueError(
                    f"source {source_id}: delivery-coverage adapter {usage_key} exceeds {limit} (used {used}) before occurrence/status materialization"
                )
        for domain in DELIVERY_CELL_COVERAGE_EMPIRICAL_DOMAINS.values():
            all_identifiers: dict[str, set[str]] = {kind: set() for kind in DELIVERY_SELECTOR_KINDS}
            covered_identifiers: dict[str, set[str]] = {kind: set() for kind in DELIVERY_SELECTOR_KINDS}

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
        if early_status_records > cfg.max_delivery_adapter_status_records:
            raise ValueError(
                f"source {source_id}: delivery-coverage adapter preflight_status_records exceeds {cfg.max_delivery_adapter_status_records} (used {early_status_records}) before occurrence/status materialization"
            )
        if early_status_work > cfg.max_delivery_adapter_status_work:
            raise ValueError(
                f"source {source_id}: delivery-coverage adapter preflight_status_work exceeds {cfg.max_delivery_adapter_status_work} (used {early_status_work}) before occurrence/status materialization"
            )
        if _accounting_only:
            early_usage = {
                "source_bytes": {"used": int(verified_pin["bytes"]), "limit": cfg.max_delivery_source_bytes, "charged_before_occurrence_materialization": True},
                "json_nodes": {"used": raw_accounting["json_nodes"], "limit": cfg.max_delivery_json_nodes, "charged_before_occurrence_materialization": True},
                "json_nesting": {"used": raw_accounting["json_nesting"], "limit": cfg.max_delivery_json_nesting, "charged_before_occurrence_materialization": True},
                "json_string_bytes": {"used": raw_accounting["json_string_bytes"], "limit": cfg.max_delivery_json_string_bytes, "charged_before_occurrence_materialization": True},
                **{key: {"used": used, "limit": limit, "charged_before_occurrence_materialization": True} for key, (used, limit) in early_native_usage.items()},
                "preflight_status_records": {"used": early_status_records, "limit": cfg.max_delivery_adapter_status_records, "charged_before_status_materialization": True},
                "preflight_status_work": {"used": early_status_work, "limit": cfg.max_delivery_adapter_status_work, "charged_before_occurrence_materialization": True},
                "serialized_lower_bound_bytes": {"used": native_serialized_floor, "limit": cfg.max_delivery_adapter_serialized_bytes, "charged_before_occurrence_materialization": True, "conservative_lower_bound": True, "strict_non_underestimating": True},
            }
            return {
                "_delivery_plan": True, "accounting_only": True,
                "native_report": copy.deepcopy(report), "source_id": source_id,
                "pin": copy.deepcopy(verified_pin), "scope_id": scope_id,
                "resource_usage": early_usage, "raw_accounting": copy.deepcopy(raw_accounting),
                "identifier_cache": identifier_cache,
                DELIVERY_PLAN_BINDING_FIELD: copy.deepcopy(plan_binding),
            }

    domain_preflight_plans: dict[str, Any] = {} if _cached_plan is None or _cached_plan.get("accounting_only") else _cached_plan["domains"]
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
        domain_qc = [item for item in report["qc_records"] if requirements[item["requirement_id"]]["domain"] == domain]
        domain_assays = [assays[assay_id] for assay_id in sorted({item["assay_id"] for item in domain_requirements})]
        domain_qc_assessments = [item for item in report["qc_assessments"] if requirements[item["requirement_id"]]["domain"] == domain]
        domain_observation_assessments = [item for item in report["observation_assessments"] if item["domain"] == domain]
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
            context: Callable[[], dict[str, Any]],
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
                    "identifier_digest": occ_digest(unique_identifiers),
                })
            else:
                domain_plan = domain_preflight_plans.get(domain)
                cached_occurrences = domain_plan.get("occurrences") if isinstance(domain_plan, Mapping) else None
                if isinstance(cached_occurrences, (str, bytes, bytearray)) or not isinstance(cached_occurrences, Sequence) or selector_occurrence_count >= len(cached_occurrences):
                    raise ValueError(f"source {source_id} delivery-coverage cached occurrence plan for {occurrence_id} is missing")
                expected_plan = cached_occurrences[selector_occurrence_count]
                if not isinstance(expected_plan, Mapping):
                    raise ValueError(f"source {source_id} delivery-coverage cached occurrence plan for {occurrence_id} must be an object")
                missing_occurrence_keys = [key for key in ("occurrence_id", "identifier_count", "identifier_digest") if key not in expected_plan]
                if missing_occurrence_keys:
                    raise ValueError(f"source {source_id} delivery-coverage cached occurrence plan for {occurrence_id} is missing required field(s): {', '.join(missing_occurrence_keys)}")
                if (
                    expected_plan["occurrence_id"] != occurrence_id
                    or expected_plan["identifier_count"] != len(unique_identifiers)
                    or expected_plan["identifier_digest"] != occ_digest(unique_identifiers)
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
            occurrence_record: dict[str, Any] = {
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

            def obs_context(
                record=record, record_id=record_id, assessment=assessment, assessment_index=assessment_index,
                requirement=requirement, requirement_row=requirement_row, time_row=time_row,
                detection=detection, eligible=eligible, gate=gate,
            ) -> dict[str, Any]:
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
                    "native_assignment_components": [clone(assignment_components[cid]) for cid in unit["assignment_component_ids"]],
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
                    "native_derived_occurrence_context_id": context_id(
                        "observation_context",
                        {"domain": record["domain"], "observation_id": record_id},
                        verified_pin["sha256"],
                    ),
                    "scope": {
                        "scope_key": report["scope_key"], "domain": record["domain"], "dataset_id": report["dataset_id"],
                        "model_class": report["model_class"], "design_class": report["design_class"],
                        "species_id": report["species_id"], "model_id": report["model_id"], "branch_id": report["branch_id"],
                        "target_population_id": report["target_population_id"],
                        "target_tissue_id": record["target_tissue_id"], "target_cell_type_id": record["target_cell_type_id"],
                        "target_compartment_id": record["target_compartment_id"], "target_region_id": record["target_region_id"],
                        "target_construct_id": record["target_construct_id"], "target_body_site_id": record["target_body_site_id"],
                        "unit_kind": report["unit_kind"], "time_origin_id": record["time_origin_id"],
                        "exposure_id": index_exposure["exposure_id"], "exposure_version": index_exposure["exposure_version"],
                        "product_mode": index_exposure["product_mode"], "editing_modality": index_exposure["editing_modality"],
                        "multiplex": index_exposure["multiplex"], "arm_id": record["arm_id"],
                        "arm_role": arm["exposure_group"], "control_kind": arm["control_kind"],
                        "allocation_basis": arm["allocation_basis"], "stratum_id": record["stratum_id"],
                        "cohort_id": record["cohort_id"], "assignment_component_ids": clone(unit["assignment_component_ids"]),
                        "unit_id": record["unit_id"], "requirement_id": record["requirement_id"],
                        "role": record["role"], "assay_id": record["assay_id"],
                        "qc_ids": sorted(item["qc_id"] for item in qc_by_requirement.get(record["requirement_id"], ())),
                        "observation_id": record_id, "status": record["status"], "detection_status": detection,
                        "phase": record["phase"], "scheduled_time": record["scheduled_time"], "actual_time": record["actual_time"],
                        "native_unit": record["native_unit"], "technical_artifact_kind": record["technical_artifact_kind"],
                        "technical_artifact_count": record["technical_artifact_count"],
                        "target_cell_identity": record["target_cell_identity"],
                        "target_cell_identity_basis": record["target_cell_identity_basis"],
                        "ploidy_context": record["ploidy_context"], "cell_cycle_context": record["cell_cycle_context"],
                        "intended_genotype_basis": record["intended_genotype_basis"], "repair_policy": record["repair_policy"],
                        "region_id": record["region_id"], "scope_region_ids": clone(record["scope_region_ids"]),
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
                f"observation:{record_id}", "native_observation_assessment",
                native_status, record_kind, eligible, codes, obs_context, observation_identifiers(record),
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
                    codes = ["delivery_assay_qc_only_not_measurement" if in_qc else "delivery_assay_no_measurement_observation"]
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
                    "id_kind": singular, "id": identifier, "json_pointer": pointer,
                    "native_occurrence_id": None, "occurrence_origin": "native_registry_backfill",
                    "status": "not_assessed", "record_kind": entry["provenance"]["record_kind"],
                    "native_empirical_status": "not_assessed", "native_blocking_codes": [],
                    "native_blocking_reasons": [],
                    "native_status_reason": f"Declared delivery-coverage {singular} {identifier} has no eligible native occurrence in this domain; registry declaration is not measurement.",
                    "native_scheduled_coverage_eligible": False,
                    "native_identifier_ids": {kind: [identifier]}, "native_occurrence_context": None,
                    **coverage_fields("not_assessed", False, codes),
                })
        id_statuses.extend(backfill_entries)
        id_statuses.sort(key=lambda item: (item["id_kind"], item["id"], item.get("json_pointer") or ""))
        pointers_sorted = {kind: dict(sorted(backfill_pointers[kind].items())) for kind in DELIVERY_SELECTOR_KINDS}
        identifiers_sorted = {kind: sorted(identifiers[kind]) for kind in DELIVERY_SELECTOR_KINDS}
        total_identifier_statuses = sum(item.get("native_identifier_status_count", 1) for item in id_statuses)
        snapshot = {
            "summary": summary, "native_requirements": domain_requirements, "native_assays": domain_assays,
            "native_qc_records": domain_qc, "native_qc_assessments": domain_qc_assessments,
            "native_observations": domain_observations, "native_observation_assessments": domain_observation_assessments,
            "native_inventory_records": report["inventory_records"], "native_evidence_ledger": entry,
            "native_longitudinal_design": longitudinal_design if domain == EMPIRICAL_DELIVERY_D6 else None,
            "native_longitudinal_summary": report["longitudinal_summary"] if domain == EMPIRICAL_DELIVERY_D6 else None,
            "native_spatial_scope": spatial_scope if domain == EMPIRICAL_DELIVERY_D5 else None,
        }
        native_statuses = sorted({f"{item['status']}|record_kind={item['record_kind']}" for item in id_statuses})
        if not native_statuses:
            native_statuses = [f"{gate['evidence_status']}|record_kind=unavailable"]
        if _preflight_only:
            occurrence_status_count = sum(item["identifier_count"] for item in domain_occurrence_plans)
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
                "domain": domain, "json_pointer": f"/evidence_gates/{_pointer_token(domain)}",
                "evidence_status": gate["evidence_status"], "native_statuses": native_statuses,
                "identifier_inventory": identifiers_sorted, "native_identifier_statuses": id_statuses,
                "native_gate": {"name": domain, "json_pointer": f"/evidence_gates/{_pointer_token(domain)}", "gate_passed": gate["gate_passed_for_research_evidence"]},
                "native_evidence_snapshot": snapshot, "native_gate_snapshot": gate,
                "native_selector_occurrence_count": selector_occurrence_count,
                "native_selector_status_count": total_identifier_statuses,
                "native_identifier_record_count": len(id_statuses),
                "native_identifier_pointers": pointers_sorted,
            })
            continue
        expected_domain_plan = domain_preflight_plans[domain]
        if selector_occurrence_count != len(expected_domain_plan["occurrences"]) or total_identifier_statuses != expected_domain_plan["status_record_count"]:
            raise RuntimeError(f"delivery-coverage status plan drift for {domain}")
        domain_record = empirical_domain_fn(domain, gate, identifiers_sorted, id_statuses, snapshot)
        domain_record["native_selector_occurrence_count"] = selector_occurrence_count
        domain_record["native_selector_status_count"] = total_identifier_statuses
        domain_record["native_identifier_record_count"] = len(id_statuses)
        domain_record["native_identifier_pointers"] = pointers_sorted
        domains.append(domain_record)

    native_inventory = {
        kind: sorted(set().union(*(values[kind] for values in inventory_by_domain.values())))
        for kind in DELIVERY_SELECTOR_KINDS
    }

    if _preflight_only:
        if planned_status_records != early_status_records or planned_occurrence_total != early_occurrence_total:
            raise RuntimeError("delivery-coverage early status/work accounting drift")
        preflight_usage = _delivery_usage_record(
            verified_pin, raw_accounting, report, planned_status_records, planned_occurrence_total, cfg,
        )
        strict_bound = 0
        for _iteration in range(8):
            candidate = symbolic_size_fn(
                source_id, report, verified_pin, scope_id, preview_domains,
                _sizing_adapter_usage(preflight_usage), native_inventory, 2,
            ) + cfg.max_delivery_serialized_margin_bytes
            preflight_usage["serialized_lower_bound_bytes"]["used"] = candidate
            if candidate == strict_bound:
                break
            strict_bound = candidate
        else:
            raise RuntimeError("delivery-coverage serialized bound did not converge")
        if strict_bound > cfg.max_delivery_adapter_serialized_bytes:
            raise ValueError(
                f"source {source_id}: delivery-coverage adapter serialized lower bound exceeds {cfg.max_delivery_adapter_serialized_bytes} (used {strict_bound}) before occurrence/status materialization"
            )
        final_plan = {
            "_delivery_plan": True, "accounting_only": False, "native_report": copy.deepcopy(report),
            "source_id": source_id, "pin": copy.deepcopy(verified_pin), "scope_id": scope_id,
            "domains": domain_preflight_plans, "resource_usage": preflight_usage,
            "raw_accounting": copy.deepcopy(raw_accounting), "identifier_cache": identifier_cache,
            DELIVERY_PLAN_BINDING_FIELD: copy.deepcopy(plan_binding),
        }
        if _cached_plan is not None and _cached_plan.get("accounting_only") and isinstance(_cached_plan, dict):
            _cached_plan.clear()
            _cached_plan.update(final_plan)
            return _cached_plan
        return final_plan

    planned_status_records = sum(domain["native_selector_status_count"] for domain in domains)
    planned_occurrence_total = sum(domain["native_selector_occurrence_count"] for domain in domains)
    adapter_resource_usage = _delivery_usage_record(
        verified_pin, raw_accounting, report, planned_status_records, planned_occurrence_total, cfg,
        source_id=source_id,
    )
    strict_bound = 0
    for _iteration in range(8):
        candidate = symbolic_size_fn(
            source_id, report, verified_pin, scope_id, domains,
            _sizing_adapter_usage(adapter_resource_usage), native_inventory, 2,
        ) + cfg.max_delivery_serialized_margin_bytes
        adapter_resource_usage["serialized_lower_bound_bytes"]["used"] = candidate
        if candidate == strict_bound:
            break
        strict_bound = candidate
    else:
        raise RuntimeError("delivery-coverage serialized bound did not converge")
    if strict_bound > cfg.max_delivery_adapter_serialized_bytes:
        raise ValueError(
            f"source {source_id}: delivery-coverage adapter serialized lower bound exceeds {cfg.max_delivery_adapter_serialized_bytes} (used {strict_bound}) before occurrence/status materialization"
        )

    result = source_result_fn(
        source_id, report, verified_pin, scope_id, domains, adapter_resource_usage, native_inventory, clone,
    )
    if version >= 2:
        compact = _to_v2_compact_source(
            result,
            report,
            ("strata", "arms", "assignment_components", "units", "requirements", "assays", "qc_records", "observations", "inventory_records"),
            drop_fields=_DELIVERY_DROP_FIELDS,
        )
        compact["native_scope"] = copy.deepcopy(report["research_scope"])
        compact["preflight_allocation_estimate"] = (
            delivery_cell_coverage_empirical.estimate_delivery_cell_coverage_preflight(report)
        )
        return compact
    return result


def preflight_delivery_cell_coverage_empirical(
    source_id: str,
    document: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    *,
    raw_bytes: bytes,
    raw_stats: _strict_json.RawJsonStats,
    config: LedgerConfig,
    facade: Any = None,
) -> SourcePlan:
    plan_dict = _run_delivery_impl(
        source_id, document, pin, scope_id,
        _preflight_only=True, _raw_bytes=raw_bytes, raw_stats=raw_stats,
        config=config, facade=facade,
    )
    return SourcePlan(
        source_id=source_id,
        schema_id=DELIVERY_CELL_COVERAGE_EMPIRICAL_SCHEMA,
        scope_id=scope_id,
        pin=pin,
        raw_bytes=raw_bytes,
        raw_stats=raw_stats,
        report=plan_dict["native_report"],
        raw_accounting=plan_dict["raw_accounting"],
        domain_plans=plan_dict["domains"],
        adapter_usage=plan_dict["resource_usage"],
        identifier_cache=plan_dict["identifier_cache"],
        extra={"legacy_plan": plan_dict},
    )


def adapt_delivery_cell_coverage_empirical(
    source_id: str,
    document: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    _preflight_only: bool = False,
    _cached_plan: Mapping[str, Any] | None = None,
    _accounting_only: bool = False,
    _internal_validated_plan: bool = False,
    _raw_bytes: bytes | None = None,
    *,
    plan: SourcePlan | None = None,
    version: int = 1,
    config: LedgerConfig | None = None,
    facade: Any = None,
) -> dict[str, Any]:
    if plan is not None:
        return _run_delivery_impl(
            source_id, plan.report, pin, scope_id,
            _preflight_only=False, _cached_plan=plan.extra["legacy_plan"],
            _internal_validated_plan=True, _raw_bytes=plan.raw_bytes,
            version=version, config=config, facade=facade,
        )
    if not _preflight_only and _cached_plan is None:
        planned = _run_delivery_impl(
            source_id, document, pin, scope_id,
            _preflight_only=True, _raw_bytes=_raw_bytes,
            config=config, facade=facade,
        )
        return _run_delivery_impl(
            source_id, planned["native_report"], pin, scope_id,
            _preflight_only=False, _cached_plan=planned,
            _internal_validated_plan=True, _raw_bytes=_raw_bytes,
            version=version, config=config, facade=facade,
        )
    return _run_delivery_impl(
        source_id, document, pin, scope_id,
        _preflight_only=_preflight_only, _cached_plan=_cached_plan,
        _accounting_only=_accounting_only, _internal_validated_plan=_internal_validated_plan,
        _raw_bytes=_raw_bytes, version=version, config=config, facade=facade,
    )


def enforce_delivery_aggregate_preflight(
    resources: Sequence[Mapping[str, Any]],
    config: LedgerConfig | None = None,
) -> None:
    enforce_schema_aggregate_preflight(resources, DELIVERY_SCHEMA_CONFIG, config or LedgerConfig())
