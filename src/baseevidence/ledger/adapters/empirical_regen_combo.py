"""Wave 26-27 empirical adapters (regenerative repair, combination interaction)."""

from __future__ import annotations

import copy
from collections.abc import Callable, Mapping, Sequence
from typing import Any

from baseevidence import (
    _strict_json,
    combination_interaction_empirical,
    regenerative_repair_empirical,
)

from ..config import LedgerConfig, resolve_hook
from ..helpers import (
    _NATIVE_MEASURED_IDENTIFIER_STATUSES,
    SourcePlan,
    _base_source,
    _cached_plan_current_report,
    _coverage_eligibility_fields,
    _empirical_domain,
    _pointer_token,
    _raw_structural_work,
    _schema_context_id,
    _schema_json_stats,
    _schema_source_parts,
    _schema_source_result,
    _schema_symbolic_object_size,
    _sequence_length,
    _status_list_serialized_size_from_account,
    _strict_json_serialized_size,
    _string_array,
    _to_v2_compact_source,
    enforce_schema_aggregate_preflight,
)
from ..vocab import (
    COMBINATION_INTERACTION_EMPIRICAL_ANALYSIS_KIND,
    COMBINATION_INTERACTION_EMPIRICAL_DOMAINS,
    COMBINATION_INTERACTION_EMPIRICAL_NONCLAIMS,
    COMBINATION_INTERACTION_EMPIRICAL_SCHEMA,
    COMBINATION_INTERACTION_SCOPE_KEY,
    COMBINATION_SELECTOR_KINDS,
    COMBINATION_SOURCE_LEVEL_SELECTOR_KINDS,
    EMPIRICAL_COMBINATION_D1,
    EMPIRICAL_COMBINATION_D5,
    EMPIRICAL_REGENERATIVE_D7,
    REGENERATIVE_REPAIR_EMPIRICAL_ANALYSIS_KIND,
    REGENERATIVE_REPAIR_EMPIRICAL_DOMAINS,
    REGENERATIVE_REPAIR_EMPIRICAL_SCHEMA,
    REGENERATIVE_REPAIR_SCOPE_KEY,
    REGENERATIVE_SELECTOR_KINDS,
    REGENERATIVE_SOURCE_LEVEL_SELECTOR_KINDS,
)

REGENERATIVE_SCHEMA_CONFIG: dict[str, Any] = {
    "raw_label": "regenerative-repair",
    "aggregate_label": "regenerative-repair",
    "resource_limits": {
        "source_bytes": "MAX_REGENERATIVE_SOURCE_BYTES",
        "json_nodes": "MAX_REGENERATIVE_JSON_NODES",
        "json_nesting": "MAX_REGENERATIVE_JSON_NESTING",
        "json_string_bytes": "MAX_REGENERATIVE_JSON_STRING_BYTES",
        "candidate_scopes": "MAX_REGENERATIVE_CANDIDATE_SCOPES",
        "selector_occurrences": "MAX_REGENERATIVE_SELECTOR_OCCURRENCES",
        "selector_gap_work": "MAX_REGENERATIVE_SELECTOR_GAP_WORK",
        "occurrences": "MAX_REGENERATIVE_OCCURRENCES",
        "comparisons": "MAX_REGENERATIVE_COMPARISONS",
        "unit_components": "MAX_REGENERATIVE_UNIT_COMPONENTS",
        "sites_wounds": "MAX_REGENERATIVE_SITES_WOUNDS",
        "cohorts_strata": "MAX_REGENERATIVE_COHORTS_STRATA",
        "modality_batch_qc": "MAX_REGENERATIVE_MODALITY_BATCH_QC",
        "schedules_terminal": "MAX_REGENERATIVE_SCHEDULE_TERMINAL",
        "support_withdrawal_episodes": "MAX_REGENERATIVE_SUPPORT_EPISODES",
        "mirrors": "MAX_REGENERATIVE_MIRRORS",
        "analysis_denominators": "MAX_REGENERATIVE_ANALYSIS_DENOMINATORS",
        "preflight_status_records": "MAX_REGENERATIVE_ADAPTER_STATUS_RECORDS",
        "preflight_status_work": "MAX_REGENERATIVE_ADAPTER_STATUS_WORK",
        "serialized_lower_bound_bytes": "MAX_REGENERATIVE_ADAPTER_SERIALIZED_BYTES",
    },
    "adapter_limits": (
        ("source_bytes", "MAX_REGENERATIVE_SOURCE_BYTES"),
        ("json_nodes", "MAX_REGENERATIVE_JSON_NODES"),
        ("json_nesting", "MAX_REGENERATIVE_JSON_NESTING"),
        ("json_string_bytes", "MAX_REGENERATIVE_JSON_STRING_BYTES"),
        ("candidate_scopes", "MAX_REGENERATIVE_CANDIDATE_SCOPES"),
        ("occurrences", "MAX_REGENERATIVE_OCCURRENCES"),
        ("comparisons", "MAX_REGENERATIVE_COMPARISONS"),
        ("unit_components", "MAX_REGENERATIVE_UNIT_COMPONENTS"),
        ("sites_wounds", "MAX_REGENERATIVE_SITES_WOUNDS"),
        ("cohorts_strata", "MAX_REGENERATIVE_COHORTS_STRATA"),
        ("modality_batch_qc", "MAX_REGENERATIVE_MODALITY_BATCH_QC"),
        ("schedules_terminal", "MAX_REGENERATIVE_SCHEDULE_TERMINAL"),
        ("support_withdrawal_episodes", "MAX_REGENERATIVE_SUPPORT_EPISODES"),
        ("mirrors", "MAX_REGENERATIVE_MIRRORS"),
        ("analysis_denominators", "MAX_REGENERATIVE_ANALYSIS_DENOMINATORS"),
        ("preflight_status_records", "MAX_REGENERATIVE_ADAPTER_STATUS_RECORDS"),
        ("preflight_status_work", "MAX_REGENERATIVE_ADAPTER_STATUS_WORK"),
        ("serialized_lower_bound_bytes", "MAX_REGENERATIVE_ADAPTER_SERIALIZED_BYTES"),
    ),
    "aggregate_resource_limits": {
        "source_bytes": "MAX_REGENERATIVE_SOURCE_BYTES",
        "json_nodes": "MAX_REGENERATIVE_JSON_NODES",
        "json_string_bytes": "MAX_REGENERATIVE_JSON_STRING_BYTES",
        "candidate_scopes": "MAX_REGENERATIVE_CANDIDATE_SCOPES",
        "occurrences": "MAX_REGENERATIVE_OCCURRENCES",
        "comparisons": "MAX_REGENERATIVE_COMPARISONS",
        "unit_components": "MAX_REGENERATIVE_UNIT_COMPONENTS",
        "sites_wounds": "MAX_REGENERATIVE_SITES_WOUNDS",
        "cohorts_strata": "MAX_REGENERATIVE_COHORTS_STRATA",
        "modality_batch_qc": "MAX_REGENERATIVE_MODALITY_BATCH_QC",
        "schedules_terminal": "MAX_REGENERATIVE_SCHEDULE_TERMINAL",
        "support_withdrawal_episodes": "MAX_REGENERATIVE_SUPPORT_EPISODES",
        "mirrors": "MAX_REGENERATIVE_MIRRORS",
        "analysis_denominators": "MAX_REGENERATIVE_ANALYSIS_DENOMINATORS",
    },
    "json_nodes": "MAX_REGENERATIVE_JSON_NODES",
    "json_nesting": "MAX_REGENERATIVE_JSON_NESTING",
    "json_string_bytes": "MAX_REGENERATIVE_JSON_STRING_BYTES",
    "raw_registry_items": None,
    "raw_structure_work": None,
    "status_records": "MAX_REGENERATIVE_ADAPTER_STATUS_RECORDS",
    "status_work": "MAX_REGENERATIVE_ADAPTER_STATUS_WORK",
    "serialized_bound": "MAX_REGENERATIVE_ADAPTER_SERIALIZED_BYTES",
    "raw_validate_arm_ids": False,
}

COMBINATION_SCHEMA_CONFIG: dict[str, Any] = {
    "raw_label": "combination-interaction",
    "aggregate_label": "combination-interaction",
    "resource_limits": {
        "source_bytes": "MAX_COMBINATION_SOURCE_BYTES",
        "raw_registry_items": "MAX_COMBINATION_RAW_REGISTRY_ITEMS",
        "raw_structure_work": "MAX_COMBINATION_RAW_STRUCTURE_WORK",
        "json_nodes": "MAX_COMBINATION_JSON_NODES",
        "json_nesting": "MAX_COMBINATION_JSON_NESTING",
        "json_string_bytes": "MAX_COMBINATION_JSON_STRING_BYTES",
        "candidate_scopes": "MAX_COMBINATION_CANDIDATE_SCOPES",
        "selector_occurrences": "MAX_COMBINATION_SELECTOR_OCCURRENCES",
        "selector_gap_work": "MAX_COMBINATION_SELECTOR_GAP_WORK",
        "occurrences": "MAX_COMBINATION_OCCURRENCES",
        "comparisons": "MAX_COMBINATION_COMPARISONS",
        "unit_components": "MAX_COMBINATION_UNIT_COMPONENTS",
        "arms_strata": "MAX_COMBINATION_ARMS_STRATA",
        "requirements_schedules": "MAX_COMBINATION_REQUIREMENTS_SCHEDULES",
        "assay_qc": "MAX_COMBINATION_ASSAY_QC",
        "observations_adverse": "MAX_COMBINATION_OBSERVATIONS_ADVERSE",
        "mirrors": "MAX_COMBINATION_MIRRORS",
        "preflight_status_records": "MAX_COMBINATION_ADAPTER_STATUS_RECORDS",
        "preflight_status_work": "MAX_COMBINATION_ADAPTER_STATUS_WORK",
        "serialized_lower_bound_bytes": "MAX_COMBINATION_ADAPTER_SERIALIZED_BYTES",
    },
    "adapter_limits": (
        ("source_bytes", "MAX_COMBINATION_SOURCE_BYTES"),
        ("json_nodes", "MAX_COMBINATION_JSON_NODES"),
        ("json_nesting", "MAX_COMBINATION_JSON_NESTING"),
        ("json_string_bytes", "MAX_COMBINATION_JSON_STRING_BYTES"),
        ("candidate_scopes", "MAX_COMBINATION_CANDIDATE_SCOPES"),
        ("occurrences", "MAX_COMBINATION_OCCURRENCES"),
        ("comparisons", "MAX_COMBINATION_COMPARISONS"),
        ("unit_components", "MAX_COMBINATION_UNIT_COMPONENTS"),
        ("arms_strata", "MAX_COMBINATION_ARMS_STRATA"),
        ("requirements_schedules", "MAX_COMBINATION_REQUIREMENTS_SCHEDULES"),
        ("assay_qc", "MAX_COMBINATION_ASSAY_QC"),
        ("observations_adverse", "MAX_COMBINATION_OBSERVATIONS_ADVERSE"),
        ("mirrors", "MAX_COMBINATION_MIRRORS"),
        ("preflight_status_records", "MAX_COMBINATION_ADAPTER_STATUS_RECORDS"),
        ("preflight_status_work", "MAX_COMBINATION_ADAPTER_STATUS_WORK"),
        ("serialized_lower_bound_bytes", "MAX_COMBINATION_ADAPTER_SERIALIZED_BYTES"),
    ),
    "aggregate_resource_limits": {
        "source_bytes": "MAX_COMBINATION_SOURCE_BYTES",
        "json_nodes": "MAX_COMBINATION_JSON_NODES",
        "json_string_bytes": "MAX_COMBINATION_JSON_STRING_BYTES",
        "candidate_scopes": "MAX_COMBINATION_CANDIDATE_SCOPES",
        "occurrences": "MAX_COMBINATION_OCCURRENCES",
        "comparisons": "MAX_COMBINATION_COMPARISONS",
        "unit_components": "MAX_COMBINATION_UNIT_COMPONENTS",
        "arms_strata": "MAX_COMBINATION_ARMS_STRATA",
        "requirements_schedules": "MAX_COMBINATION_REQUIREMENTS_SCHEDULES",
        "assay_qc": "MAX_COMBINATION_ASSAY_QC",
        "observations_adverse": "MAX_COMBINATION_OBSERVATIONS_ADVERSE",
        "mirrors": "MAX_COMBINATION_MIRRORS",
    },
    "json_nodes": "MAX_COMBINATION_JSON_NODES",
    "json_nesting": "MAX_COMBINATION_JSON_NESTING",
    "json_string_bytes": "MAX_COMBINATION_JSON_STRING_BYTES",
    "raw_registry_items": "MAX_COMBINATION_RAW_REGISTRY_ITEMS",
    "raw_structure_work": "MAX_COMBINATION_RAW_STRUCTURE_WORK",
    "status_records": "MAX_COMBINATION_ADAPTER_STATUS_RECORDS",
    "status_work": "MAX_COMBINATION_ADAPTER_STATUS_WORK",
    "serialized_bound": "MAX_COMBINATION_ADAPTER_SERIALIZED_BYTES",
    "raw_validate_arm_ids": False,
    "raw_registry_keys": (
        "strata", "arms", "assignment_components", "units",
        "requirements", "assays", "qc_records", "observations", "adverse_records",
    ),
    "raw_occurrence_keys": ("observations", "adverse_records"),
}

_REGEN_DROP_FIELDS = (
    "native_strata",
    "native_arms",
    "native_assignment_components",
    "native_organisms",
    "native_wound_sites",
    "native_organism_dispositions",
    "native_wound_dispositions",
    "native_withdrawal_design",
    "native_reinjury_design",
    "native_requirements",
    "native_assays",
    "native_qc_records",
    "native_observations",
    "native_observation_assessments",
    "native_adverse_records",
    "native_adverse_assessments",
    "native_qc_assessments",
    "native_identifier_inventory",
)

_COMBO_DROP_FIELDS = (
    "native_strata",
    "native_arms",
    "native_assignment_components",
    "native_units",
    "native_requirements",
    "native_assays",
    "native_qc_records",
    "native_observations",
    "native_observation_assessments",
    "native_adverse_records",
    "native_adverse_assessments",
    "native_qc_assessments",
    "native_identifier_inventory",
)


def _identity(value: Any) -> Any:
    return value


def _canonical_regenerative_number(value: Any) -> str:
    return _strict_json.canonical_number(value)


def _canonical_combination_number(value: Any) -> str:
    return _strict_json.canonical_number(value)


def _canonical_regenerative_json(value: Any, *, max_nesting: int = 128) -> bytes:
    return _strict_json.encode_canonical_json(
        value,
        max_bytes=None,
        ensure_ascii=False,
        indent=None,
        max_nesting=max_nesting,
        trailing_newline=False,
        label="regenerative-repair empirical report",
    )


def _canonical_combination_json(value: Any, *, max_nesting: int = 128) -> bytes:
    return _strict_json.encode_canonical_json(
        value,
        max_bytes=None,
        ensure_ascii=False,
        indent=None,
        max_nesting=max_nesting,
        trailing_newline=False,
        label="combination-interaction empirical report",
    )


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


def _record_with_shared_status_list_size(
    record: Mapping[str, Any],
    level: int,
    status_bytes_sum: int,
    status_count: int,
    canonical_number: Callable[[Any], str] = _canonical_regenerative_number,
    *,
    serialized_size_fn: Callable[..., int] = _strict_json_serialized_size,
) -> int:
    if "native_identifier_statuses" not in record:
        return serialized_size_fn(record, level, canonical_number)
    skeleton = dict(record)
    skeleton["native_identifier_statuses"] = []
    empty_size = serialized_size_fn(skeleton, level, canonical_number)
    status_list_size = _status_list_serialized_size_from_account(
        status_bytes_sum, status_count, level + 1,
    )
    return empty_size - 2 + status_list_size


def _regenerative_source_result(
    source_id: str,
    report: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    domains: Sequence[Mapping[str, Any]],
    adapter_resource_usage: Mapping[str, Any],
    native_inventory: Mapping[str, Any],
    clone: Callable[[Any], Any],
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


def _run_regenerative_impl(
    source_id: str,
    document: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    *,
    _preflight_only: bool = False,
    _cached_plan: Mapping[str, Any] | None = None,
    raw_stats: _strict_json.RawJsonStats | None = None,
    version: int = 1,
    config: LedgerConfig | None = None,
    facade: Any = None,
) -> dict[str, Any]:
    cfg = LedgerConfig.from_module(facade) if config is None else config
    validate_fn = resolve_hook(
        facade,
        "_validate_regenerative_repair_empirical_report",
        regenerative_repair_empirical._validate_emitted_report,
    )
    canon_num = resolve_hook(facade, "_canonical_regenerative_number", _canonical_regenerative_number)
    serialized_size_fn = resolve_hook(facade, "_strict_json_serialized_size", _strict_json_serialized_size)
    coverage_fields_fn = resolve_hook(facade, "_coverage_eligibility_fields", _coverage_eligibility_fields)
    empirical_domain_fn = resolve_hook(facade, "_empirical_domain", _empirical_domain)
    raw_lifecycle_fn = resolve_hook(facade, "_regenerative_raw_lifecycle_item_count", _regenerative_raw_lifecycle_item_count)
    raw_occurrence_fn = resolve_hook(facade, "_regenerative_raw_occurrence_work", _regenerative_raw_occurrence_work)

    clone: Callable[[Any], Any] = _identity if _preflight_only else copy.deepcopy
    if _cached_plan is not None:
        report = _cached_plan_current_report(document, _cached_plan, source_id, scope_id, pin, "regenerative-repair")
    else:
        if not isinstance(document, Mapping):
            raise ValueError(f"source {source_id} report must be a JSON object")
        raw_lifecycle_limit = cfg.max_regenerative_raw_lifecycle_items
        raw_lifecycle_count = raw_lifecycle_fn(document, raw_lifecycle_limit)
        if raw_lifecycle_count > raw_lifecycle_limit:
            raise ValueError(
                f"source {source_id} raw regenerative-repair support/withdrawal/implant lifecycle items "
                f"exceed {raw_lifecycle_limit} (used {raw_lifecycle_count}) before native validation"
            )
        raw_occurrence_work = raw_occurrence_fn(document)
        raw_structural_count = _regenerative_raw_structural_lifecycle_count(document)
        rep_limit = cfg.max_regenerative_raw_lifecycle_replication_work
        if raw_structural_count * raw_occurrence_work > rep_limit:
            raise ValueError(
                f"source {source_id} raw regenerative-repair lifecycle replication work "
                f"({raw_structural_count} x {raw_occurrence_work}) exceeds "
                f"{rep_limit} before native validation"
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
            report = validate_fn(document, source_id=source_id)
        except (TypeError, AttributeError, KeyError, IndexError, OverflowError) as error:
            raise ValueError(f"source {source_id} regenerative-repair report is malformed: {error}") from error

    def pointers(registry: str, id_field: str) -> dict[str, str]:
        return {item[id_field]: f"/{registry}/{index}/{id_field}" for index, item in enumerate(report[registry])}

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
        item["observation_id"]: (index, item) for index, item in enumerate(report["observation_assessments"])
    }
    adverse_indexes = indexes("adverse_records", "adverse_id")
    adverse_pointers = pointers("adverse_records", "adverse_id")
    adverse_assessments = {
        item["adverse_id"]: (index, item) for index, item in enumerate(report["adverse_assessments"])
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
                event_time = canon_num(organism_disposition["event_time"])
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
                event_time = canon_num(wound_disposition["event_time"])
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
                        "timepoint_ids", canon_num(timestamp),
                        "/withdrawal_design",
                    ))
        if reinjury_design is not None:
            result.append((
                "reinjury_challenge_ids", reinjury_design["challenge_id"],
                "/reinjury_design/challenge_id",
            ))
            for timestamp in reinjury_design["post_reinjury_times"]:
                result.append((
                    "timepoint_ids", canon_num(timestamp),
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
        record: Mapping[str, Any], requirement: Mapping[str, Any],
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

    def provenance_kind(value: Mapping[str, Any] | None) -> str | None:
        return None if value is None else value["provenance"]["record_kind"]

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
                    "support_id": item["support_id"], "implant_id": item["implant_id"],
                    "persistent": item["persistent"],
                    "removal_or_completion_time": item.get("removal_or_completion_time", item.get("removal_time")),
                    "provenance_kind": provenance_kind(item),
                }
                for item in design["temporary_supports"]
            ],
            "persistent_support_durability": None if persistent is None else {
                "persistent_phase_id": persistent["persistent_phase_id"],
                "persistent_support_ids": persistent["persistent_support_ids"],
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
            "timepoint_ids", canon_num(record["scheduled_time"]),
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
        return coverage_fields_fn(native_status, eligible, codes, coverage_status)

    def json_stats(value: Any) -> tuple[int, int, int]:
        nodes = 0
        max_depth = 0
        string_bytes = 0
        stack: list[tuple[str, Any, int]] = [("seq", iter((value,)), 0)]
        while stack:
            kind, it, parent_depth = stack[-1]
            try:
                item = next(it)
            except StopIteration:
                stack.pop()
                continue
            if kind == "map":
                key, current = item
                if isinstance(key, str):
                    string_bytes += len(key.encode("utf-8"))
            else:
                current = item
            depth = parent_depth + 1
            nodes += 1
            max_depth = max(max_depth, depth)
            if isinstance(current, str):
                string_bytes += len(current.encode("utf-8"))
            elif isinstance(current, Mapping):
                stack.append(("map", iter(current.items()), depth))
            elif isinstance(current, Sequence) and not isinstance(current, (str, bytes, bytearray)):
                stack.append(("seq", iter(current), depth))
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
    if _cached_plan is not None and isinstance(_cached_plan.get("resource_usage"), Mapping):
        cached_usage = _cached_plan["resource_usage"]
        json_nodes = cached_usage["json_nodes"]["used"]
        json_nesting = cached_usage["json_nesting"]["used"]
        json_string_bytes = cached_usage["json_string_bytes"]["used"]
    elif raw_stats is not None:
        json_nodes, json_nesting, json_string_bytes = (
            raw_stats.nodes, raw_stats.max_depth, raw_stats.string_bytes,
        )
    else:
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
                    "timepoint_ids", canon_num(schedule_entry["time"]),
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
            occurrence_identifiers: Sequence[tuple[str, Any, str | None]],
        ) -> None:
            nonlocal selector_occurrence_count
            unique_identifiers = sorted({
                (kind, identifier, pointer)
                for kind, identifier, pointer in occurrence_identifiers
                if identifier is not None and pointer is not None
            })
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
            occurrence_identifiers.extend(lifecycle_identifiers(observation, requirement))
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

            def obs_context(
                organism=organism, site=site, requirement=requirement, observation=observation,
                assessment=assessment, assessment_index=assessment_index, component=component,
                injury_component=injury_component, organism_disposition=organism_disposition,
                wound_disposition=wound_disposition, assay=assay, requirement_time=requirement_time,
                analysis_row=analysis_row,
            ) -> dict[str, Any]:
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

            emit_occurrence(
                f"observation:{observation_id}", "native_observation_assessment", native_status,
                assessment["record_kind"], eligible, codes, obs_context, occurrence_identifiers,
            )

        for record in domain_adverse_records:
            adverse_id = record["adverse_id"]
            index = adverse_indexes[adverse_id]
            assessment_index, assessment = adverse_assessments[adverse_id]
            requirement = requirements[record["requirement_id"]]
            assay = assays[record["assay_id"]]
            organism = organisms[record["organism_id"]]
            site = sites[record["site_id"]]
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
            occurrence_identifiers.extend(lifecycle_identifiers(record, requirement))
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

            def adv_context(
                organism=organism, site=site, requirement=requirement, record=record,
                assessment=assessment, assessment_index=assessment_index, component=component,
                injury_component=injury_component, organism_disposition=organism_disposition,
                wound_disposition=wound_disposition, assay=assay, requirement_time=requirement_time,
                analysis_row=analysis_row,
            ) -> dict[str, Any]:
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

            emit_occurrence(
                f"adverse:{adverse_id}", "native_adverse_assessment", native_status,
                assessment["record_kind"], eligible, codes, adv_context, occurrence_identifiers,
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
            for assay_item in domain_assays:
                if assay_item["assay_id"] in linked_assay_ids and assay_item["mirrors_assay_id"] is not None:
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
            site_ids: Sequence[str | None] = organism_sites.get(organism_id, []) or [None]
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

                def terminal_context(
                    organism_id=organism_id, site_id=site_id, organism=organism, stratum=stratum,
                    arm=arm, site=site, component=component, injury_component=injury_component,
                    organism_disposition=organism_disposition, wound_disposition=wound_disposition,
                    gate=gate,
                ) -> dict[str, Any]:
                    assert site_id is not None or organism_id in organism_dispositions
                    return {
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

                emit_occurrence(
                    f"terminal:{domain}:{organism_id}:{site_id if site_id is not None else 'no_site'}",
                    "native_terminal_disposition", native_status, record_kind, eligible, codes,
                    terminal_context, occurrence_identifiers,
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
        total_identifier_statuses = sum(item.get("native_identifier_status_count", 1) for item in id_statuses)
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
            native_statuses = sorted({f"{item['status']}|record_kind={item['record_kind']}" for item in id_statuses})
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
        domain_record = empirical_domain_fn(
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
        preflight_usage: dict[str, Any] = {
            "source_bytes": {"used": int(pin["bytes"]), "charged_before_occurrence_materialization": True},
            "json_nodes": {"used": json_nodes, "charged_before_occurrence_materialization": True},
            "json_nesting": {"used": json_nesting, "charged_before_occurrence_materialization": True},
            "json_string_bytes": {"used": json_string_bytes, "charged_before_occurrence_materialization": True},
            "candidate_scopes": {"used": report["resource_usage"]["candidate_scopes"]["used"], "charged_before_occurrence_materialization": True},
            "occurrences": {"used": planned_occurrence_total, "charged_before_occurrence_materialization": True},
            "comparisons": {"used": comparison_count, "charged_before_occurrence_materialization": True},
            "unit_components": {"used": len(report["organisms"]) + len(report["assignment_components"]), "charged_before_occurrence_materialization": True},
            "sites_wounds": {"used": len(report["wound_sites"]), "charged_before_occurrence_materialization": True},
            "cohorts_strata": {"used": len(report["strata"]) + len(report["arms"]), "charged_before_occurrence_materialization": True},
            "modality_batch_qc": {"used": len(report["assays"]) + len(report["qc_records"]) + batch_reference_count, "charged_before_occurrence_materialization": True},
            "schedules_terminal": {
                "used": schedule_entry_count + sum(
                    1 for item in report["organisms"] if item["selected_for_terminal_cohort"]
                ) + len(report["organism_dispositions"]) + len(report["wound_dispositions"]),
                "charged_before_occurrence_materialization": True,
            },
            "support_withdrawal_episodes": {"used": support_episode_count, "charged_before_occurrence_materialization": True},
            "mirrors": {"used": mirror_count, "charged_before_occurrence_materialization": True},
            "analysis_denominators": {"used": analysis_denominator_count, "charged_before_occurrence_materialization": True},
            "preflight_status_records": {"used": planned_status_records, "charged_before_status_materialization": True},
            "preflight_status_work": {"used": preflight_status_work, "charged_before_occurrence_materialization": True},
            "serialized_lower_bound_bytes": {"used": 99_999_999, "charged_before_occurrence_materialization": True, "conservative_lower_bound": True, "strict_non_underestimating": True},
        }
        for usage_key, limit_name in REGENERATIVE_SCHEMA_CONFIG["adapter_limits"]:
            limit = cfg.by_const_name(limit_name)
            preflight_usage[usage_key]["limit"] = limit
            if usage_key == "serialized_lower_bound_bytes":
                continue
            used = preflight_usage[usage_key]["used"]
            if used > limit:
                raise ValueError(
                    f"source {source_id}: regenerative-repair adapter {usage_key} exceeds {limit} (used {used}) before occurrence/status materialization"
                )
        native_inventory_preview = {
            kind: sorted(set().union(*(values[kind] for values in inventory_by_domain.values())))
            for kind in REGENERATIVE_SELECTOR_KINDS
        }
        preview_result = _regenerative_source_result(
            source_id, report, pin, scope_id, preview_domains, preflight_usage,
            native_inventory_preview, _identity,
        )
        exact_preview_bytes = serialized_size_fn(preview_result, 2)
        strict_bound = exact_preview_bytes + cfg.max_regenerative_serialized_margin_bytes
        preflight_usage["serialized_lower_bound_bytes"]["used"] = strict_bound
        serialized_limit = cfg.by_const_name(REGENERATIVE_SCHEMA_CONFIG["serialized_bound"])
        if strict_bound > serialized_limit:
            raise ValueError(
                f"source {source_id}: regenerative-repair adapter serialized lower bound exceeds "
                f"{serialized_limit} (used {strict_bound}) before occurrence/status materialization"
            )
        return {
            "_regenerative_plan": True,
            "native_report": report,
            "source_id": source_id,
            "pin": pin,
            "scope_id": scope_id,
            "domains": domain_preflight_plans,
            "resource_usage": preflight_usage,
        }

    native_inventory = {
        kind: sorted(set().union(*(values[kind] for values in inventory_by_domain.values())))
        for kind in REGENERATIVE_SELECTOR_KINDS
    }
    result = _regenerative_source_result(
        source_id, report, pin, scope_id, domains, adapter_resource_usage or {}, native_inventory, clone,
    )
    if version >= 2:
        return _to_v2_compact_source(
            result,
            report,
            ("strata", "arms", "assignment_components", "organisms", "wound_sites", "requirements", "assays", "qc_records", "observations", "adverse_records"),
            drop_fields=_REGEN_DROP_FIELDS,
        )
    return result


def preflight_regenerative_repair_empirical(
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
    plan_dict = _run_regenerative_impl(
        source_id, document, pin, scope_id,
        _preflight_only=True, raw_stats=raw_stats, config=config, facade=facade,
    )
    return SourcePlan(
        source_id=source_id,
        schema_id=REGENERATIVE_REPAIR_EMPIRICAL_SCHEMA,
        scope_id=scope_id,
        pin=pin,
        raw_bytes=raw_bytes,
        raw_stats=raw_stats,
        report=plan_dict["native_report"],
        domain_plans=plan_dict["domains"],
        adapter_usage=plan_dict["resource_usage"],
        extra={"legacy_plan": plan_dict},
    )


def adapt_regenerative_repair_empirical(
    source_id: str,
    document: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    _preflight_only: bool = False,
    _cached_plan: Mapping[str, Any] | None = None,
    *,
    plan: SourcePlan | None = None,
    version: int = 1,
    config: LedgerConfig | None = None,
    facade: Any = None,
) -> dict[str, Any]:
    if plan is not None:
        cached = plan.extra["legacy_plan"]
        return _run_regenerative_impl(
            source_id, plan.report, pin, scope_id,
            _preflight_only=False, _cached_plan=cached,
            version=version, config=config, facade=facade,
        )
    if not _preflight_only and _cached_plan is None:
        planned = _run_regenerative_impl(
            source_id, document, pin, scope_id,
            _preflight_only=True, config=config, facade=facade,
        )
        return _run_regenerative_impl(
            source_id, document, pin, scope_id,
            _preflight_only=False, _cached_plan=planned,
            version=version, config=config, facade=facade,
        )
    return _run_regenerative_impl(
        source_id, document, pin, scope_id,
        _preflight_only=_preflight_only, _cached_plan=_cached_plan,
        version=version, config=config, facade=facade,
    )


def enforce_regenerative_aggregate_preflight(
    resources: Sequence[Mapping[str, Any]],
    config: LedgerConfig | None = None,
) -> None:
    enforce_schema_aggregate_preflight(
        resources, REGENERATIVE_SCHEMA_CONFIG, config or LedgerConfig(),
    )


# ---------------------------------------------------------------------------
# Wave 27: Combination interaction empirical
# ---------------------------------------------------------------------------

def _combination_context_id(
    prefix: str, value: Any, source_sha256: str, *, max_nesting: int = 128,
) -> str:
    return _schema_context_id(
        prefix,
        value,
        source_sha256,
        lambda v: _canonical_combination_json(v, max_nesting=max_nesting),
    )


def _combination_symbolic_object_size(
    entries: Sequence[tuple[str, Any]],
    level: int,
    canonical_number: Callable[[Any], str] = _canonical_combination_number,
) -> int:
    return _schema_symbolic_object_size(entries, level, canonical_number)


def _combination_source_fields(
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


def _combination_source_parts(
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
    clone: Callable[[Any], Any],
) -> dict[str, Any]:
    base, fields = _combination_source_parts(
        source_id, report, pin, scope_id, domains, adapter_resource_usage, native_inventory, clone,
    )
    return _schema_source_result(base, fields)


def _combination_source_symbolic_size(
    source_id: str,
    report: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    domains: Sequence[Mapping[str, Any]],
    adapter_resource_usage: Mapping[str, Any],
    native_inventory: Mapping[str, Any],
    level: int,
    *,
    canonical_number: Callable[[Any], str] = _canonical_combination_number,
) -> int:
    base, fields = _combination_source_parts(
        source_id, report, pin, scope_id, domains, adapter_resource_usage,
        native_inventory, _identity,
    )
    return _combination_symbolic_object_size([*base.items(), *fields.items()], level, canonical_number)


def _combination_source_result(
    source_id: str,
    report: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    domains: Sequence[Mapping[str, Any]],
    adapter_resource_usage: Mapping[str, Any],
    native_inventory: Mapping[str, Any],
    clone: Callable[[Any], Any],
) -> dict[str, Any]:
    return _combination_source_sizing_result(
        source_id, report, pin, scope_id, domains, adapter_resource_usage, native_inventory, clone,
    )


def _run_combination_impl(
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
        "_validate_combination_interaction_empirical_report",
        combination_interaction_empirical._validate_emitted_report,
    )
    canon_num = resolve_hook(facade, "_canonical_combination_number", _canonical_combination_number)
    serialized_size_fn = resolve_hook(facade, "_strict_json_serialized_size", _strict_json_serialized_size)
    coverage_fields_fn = resolve_hook(facade, "_coverage_eligibility_fields", _coverage_eligibility_fields)
    empirical_domain_fn = resolve_hook(facade, "_empirical_domain", _empirical_domain)
    sizing_result_fn = resolve_hook(facade, "_combination_source_sizing_result", _combination_source_sizing_result)
    source_result_fn = resolve_hook(facade, "_combination_source_result", _combination_source_result)
    symbolic_size_fn = resolve_hook(facade, "_combination_source_symbolic_size", _combination_source_symbolic_size)

    def context_id(prefix: str, value: Any, sha: str) -> str:
        if facade is not None and hasattr(facade, "_combination_context_id"):
            return facade._combination_context_id(prefix, value, sha)
        return _combination_context_id(prefix, value, sha, max_nesting=cfg.max_combination_json_nesting)

    clone: Callable[[Any], Any] = _identity if _preflight_only else copy.deepcopy
    if _cached_plan is not None:
        report = _cached_plan_current_report(document, _cached_plan, source_id, scope_id, pin, "combination-interaction")
        cached_usage = _cached_plan.get("resource_usage")
        if isinstance(cached_usage, Mapping) and all(
            k in cached_usage for k in ("json_nodes", "json_nesting", "json_string_bytes")
        ):
            raw_json_stats = (
                cached_usage["json_nodes"]["used"],
                cached_usage["json_nesting"]["used"],
                cached_usage["json_string_bytes"]["used"],
            )
        else:
            raw_json_stats = _schema_json_stats(report, COMBINATION_SCHEMA_CONFIG, cfg, source_id=source_id)
    else:
        if not isinstance(document, Mapping):
            raise ValueError(f"source {source_id} report must be a JSON object")
        source_bytes_limit = cfg.max_combination_source_bytes
        source_bytes_used = int(pin["bytes"])
        if source_bytes_used > source_bytes_limit:
            raise ValueError(
                f"source {source_id}: combination-interaction adapter source_bytes exceeds {source_bytes_limit} (used {source_bytes_used}) before native validation"
            )
        if raw_stats is not None:
            if raw_stats.nodes > cfg.max_combination_json_nodes:
                raise ValueError(
                    f"source {source_id}: combination-interaction raw JSON nodes exceed {cfg.max_combination_json_nodes} (used {raw_stats.nodes})"
                )
            if raw_stats.max_depth > cfg.max_combination_json_nesting:
                raise ValueError(
                    f"source {source_id}: combination-interaction raw JSON nesting exceeds {cfg.max_combination_json_nesting} (used {raw_stats.max_depth})"
                )
            if raw_stats.string_bytes > cfg.max_combination_json_string_bytes:
                raise ValueError(
                    f"source {source_id}: combination-interaction raw JSON string bytes exceed {cfg.max_combination_json_string_bytes} (used {raw_stats.string_bytes})"
                )
            raw_json_stats = (raw_stats.nodes, raw_stats.max_depth, raw_stats.string_bytes)
        else:
            raw_json_stats = _schema_json_stats(document, COMBINATION_SCHEMA_CONFIG, cfg, source_id=source_id)
        _raw_structural_work(document, COMBINATION_SCHEMA_CONFIG, cfg, source_id=source_id)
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
            report = validate_fn(document, source_id=source_id)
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
                ("dose_ids", context_id("dose", dose_identity, pin["sha256"]), f"/arms/{index}/exposure_identity/components/{key}"),
                ("dose_unit_ids", component["dose_unit"], f"/arms/{index}/exposure_identity/components/{key}/dose_unit"),
                ("route_ids", component["route"], f"/arms/{index}/exposure_identity/components/{key}/route"),
            ])
            result.extend(
                ("timepoint_ids", canon_num(timestamp), f"/arms/{index}/exposure_identity/components/{key}/administration_times")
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
                "exposure_interval_ids", context_id("exposure_interval", interval_identity, pin["sha256"]),
                f"/arms/{index}/exposure_window",
            ))
        if arm["exposure_window"] is not None:
            for field in ("start", "end", "A_initiation_time", "B_initiation_time", "first_component_time", "first_coexposure_time", "followup_start", "contrast_anchor_time"):
                timestamp = arm["exposure_window"][field]
                if timestamp is not None:
                    result.append(("timepoint_ids", canon_num(timestamp), f"/arms/{index}/exposure_window/{field}"))
        for field in ("period_start", "period_end"):
            if arm[field] is not None:
                result.append(("timepoint_ids", canon_num(arm[field]), f"/arms/{index}/{field}"))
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
                    ("timepoint_ids", canon_num(unit["terminal_time"]), f"/units/{index}/terminal_time"),
                    ("terminal_timepoint_ids", canon_num(unit["terminal_time"]), f"/units/{index}/terminal_time"),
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
                ("timepoint_ids", canon_num(schedule_entry["time"]), f"/requirements/{index}/schedule/{schedule_index}/time"),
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
                    ("timepoint_ids", canon_num(cessation[field]), f"/cessation_design/{field}"),
                    ("cessation_timepoint_ids", canon_num(cessation[field]), f"/cessation_design/{field}"),
                ])
        for timestamp in cessation["post_cessation_measurement_times"]:
            result.extend([
                ("timepoint_ids", canon_num(timestamp), "/cessation_design/post_cessation_measurement_times"),
                ("cessation_timepoint_ids", canon_num(timestamp), "/cessation_design/post_cessation_measurement_times"),
            ])
        for component_key, component in cessation["component_administration_cessation"].items():
            for field in ("last_administration_time", "cessation_time"):
                if component[field] is not None:
                    result.extend([
                        ("timepoint_ids", canon_num(component[field]), f"/cessation_design/component_administration_cessation/{component_key}/{field}"),
                        ("cessation_timepoint_ids", canon_num(component[field]), f"/cessation_design/component_administration_cessation/{component_key}/{field}"),
                    ])
        for activity_key, activity in cessation["biological_activity_cessation"].items():
            result.append(("activity_cessation_state_ids", activity["state"], f"/cessation_design/biological_activity_cessation/{activity_key}/state"))
            if activity["cessation_time"] is not None:
                result.extend([
                    ("timepoint_ids", canon_num(activity["cessation_time"]), f"/cessation_design/biological_activity_cessation/{activity_key}/cessation_time"),
                    ("cessation_timepoint_ids", canon_num(activity["cessation_time"]), f"/cessation_design/biological_activity_cessation/{activity_key}/cessation_time"),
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
                        ("timepoint_ids", canon_num(rechallenge[field]), f"/cessation_design/rechallenge/{field}"),
                        ("rechallenge_timepoint_ids", canon_num(rechallenge[field]), f"/cessation_design/rechallenge/{field}"),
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
            ("timepoint_ids", canon_num(record["scheduled_time"]), f"/{registry}/{index}/scheduled_time"),
            ("timepoint_ids", canon_num(record["actual_time"]), f"/{registry}/{index}/actual_time"),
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
        return coverage_fields_fn(native_status, eligible, codes, coverage_status)

    json_nodes, json_nesting, json_string_bytes = raw_json_stats
    early_status_records = 0
    early_occurrence_total = 0
    native_serialized_floor = 0
    native_mirror_active = (
        report["evidence_gates"][EMPIRICAL_COMBINATION_D5]["evidence_status"] != "not_applicable"
        and bool(report["domain_summaries"][EMPIRICAL_COMBINATION_D5]["terminal_disposition_mirror_by_arm"])
    )
    mirror_occurrence_count = sum(
        len({unit_id for values in allocation["terminal_disposition_ids"].values() for unit_id in values})
        for allocation in report["allocation_conservation"]
    ) if native_mirror_active else 0

    if _cached_plan is None or _cached_plan.get("accounting_only"):
        serialized_limit = cfg.by_const_name(COMBINATION_SCHEMA_CONFIG["serialized_bound"])
        native_serialized_floor = serialized_size_fn(report, 1, canon_num) + cfg.max_combination_serialized_margin_bytes
        if native_serialized_floor > serialized_limit:
            raise ValueError(
                f"source {source_id}: combination-interaction adapter serialized lower bound exceeds {serialized_limit} (used {native_serialized_floor}) before occurrence/status materialization"
            )
        early_occurrence_total = len(report["observations"]) + len(report["adverse_records"]) + mirror_occurrence_count
        early_native_usage = {
            "candidate_scopes": (report["resource_usage"]["budget"]["candidate_scopes"], cfg.max_combination_candidate_scopes),
            "occurrences": (early_occurrence_total, cfg.max_combination_occurrences),
            "comparisons": (report["resource_usage"]["budget"]["required_combinations"], cfg.max_combination_comparisons),
            "unit_components": (len(report["units"]) + len(report["assignment_components"]), cfg.max_combination_unit_components),
            "arms_strata": (len(report["arms"]) + len(report["strata"]), cfg.max_combination_arms_strata),
            "requirements_schedules": (len(report["requirements"]) + sum(len(item["schedule"]) for item in report["requirements"]), cfg.max_combination_requirements_schedules),
            "assay_qc": (len(report["assays"]) + len(report["qc_records"]), cfg.max_combination_assay_qc),
            "observations_adverse": (len(report["observations"]) + len(report["adverse_records"]), cfg.max_combination_observations_adverse),
            "mirrors": (mirror_occurrence_count, cfg.max_combination_mirrors),
        }
        for usage_key, (used, limit) in early_native_usage.items():
            if used > limit:
                raise ValueError(
                    f"source {source_id}: combination-interaction adapter {usage_key} exceeds {limit} (used {used}) before occurrence/status materialization"
                )
        if _cached_plan is None:
            for domain in COMBINATION_INTERACTION_EMPIRICAL_DOMAINS.values():
                all_identifiers: dict[str, set[str]] = {kind: set() for kind in COMBINATION_SELECTOR_KINDS}
                covered_identifiers: dict[str, set[str]] = {kind: set() for kind in COMBINATION_SELECTOR_KINDS}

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
            if early_status_records > cfg.max_combination_adapter_status_records:
                raise ValueError(
                    f"source {source_id}: combination-interaction adapter preflight_status_records exceeds {cfg.max_combination_adapter_status_records} (used {early_status_records}) before occurrence/status materialization"
                )
            if early_status_work > cfg.max_combination_adapter_status_work:
                raise ValueError(
                    f"source {source_id}: combination-interaction adapter preflight_status_work exceeds {cfg.max_combination_adapter_status_work} (used {early_status_work}) before occurrence/status materialization"
                )
        else:
            early_status_records = _cached_plan["resource_usage"]["preflight_status_records"]["used"]
            early_status_work = _cached_plan["resource_usage"]["preflight_status_work"]["used"]
        if _accounting_only:
            early_usage = {
                "source_bytes": {"used": int(pin["bytes"]), "limit": cfg.max_combination_source_bytes, "charged_before_occurrence_materialization": True},
                "json_nodes": {"used": json_nodes, "limit": cfg.max_combination_json_nodes, "charged_before_occurrence_materialization": True},
                "json_nesting": {"used": json_nesting, "limit": cfg.max_combination_json_nesting, "charged_before_occurrence_materialization": True},
                "json_string_bytes": {"used": json_string_bytes, "limit": cfg.max_combination_json_string_bytes, "charged_before_occurrence_materialization": True},
                **{
                    key: {"used": used, "limit": limit, "charged_before_occurrence_materialization": True}
                    for key, (used, limit) in early_native_usage.items()
                },
                "preflight_status_records": {"used": early_status_records, "limit": cfg.max_combination_adapter_status_records, "charged_before_status_materialization": True},
                "preflight_status_work": {"used": early_status_work, "limit": cfg.max_combination_adapter_status_work, "charged_before_occurrence_materialization": True},
                "serialized_lower_bound_bytes": {"used": native_serialized_floor, "limit": cfg.max_combination_adapter_serialized_bytes, "charged_before_occurrence_materialization": True, "conservative_lower_bound": True, "strict_non_underestimating": True},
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

            def context(
                observation=observation, assessment_index=assessment_index, record=record,
                assessment=assessment, unit=unit, arm=arm, stratum=stratum, requirement=requirement,
                requirement_row=requirement_row, time_row=time_row, assay=assay,
                qc_assessments=qc_assessments, allocation=allocation, record_id=record_id,
                context_only=context_only, retained_unscheduled=retained_unscheduled,
                scheduled_eligible=scheduled_eligible, domain=domain,
            ) -> dict[str, Any]:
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

                    def mirror_context(
                        arm_id=arm_id, unit_id=unit_id, unit=unit, arm=arm,
                        allocation=allocation, summary=summary, gate=gate,
                    ) -> dict[str, Any]:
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
        domain_record = empirical_domain_fn(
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
        preflight_usage: dict[str, Any] = {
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
        for usage_key, limit_name in COMBINATION_SCHEMA_CONFIG["adapter_limits"]:
            limit = cfg.by_const_name(limit_name)
            preflight_usage[usage_key]["limit"] = limit
            used = preflight_usage[usage_key]["used"]
            if usage_key != "serialized_lower_bound_bytes" and used > limit:
                raise ValueError(
                    f"source {source_id}: combination-interaction adapter {usage_key} exceeds {limit} (used {used}) before occurrence/status materialization"
                )
        native_inventory_preview = {
            kind: sorted(set().union(*(values[kind] for values in inventory_by_domain.values())))
            for kind in COMBINATION_SELECTOR_KINDS
        }
        strict_bound = 0
        for _iteration in range(8):
            candidate = symbolic_size_fn(
                source_id, report, pin, scope_id, preview_domains, preflight_usage, native_inventory_preview, 2,
            ) + cfg.max_combination_serialized_margin_bytes
            preflight_usage["serialized_lower_bound_bytes"]["used"] = candidate
            if candidate == strict_bound:
                break
            strict_bound = candidate
        else:
            raise RuntimeError("combination-interaction serialized bound did not converge")
        serialized_limit = cfg.by_const_name(COMBINATION_SCHEMA_CONFIG["serialized_bound"])
        if strict_bound > serialized_limit:
            raise ValueError(
                f"source {source_id}: combination-interaction adapter serialized lower bound exceeds {serialized_limit} (used {strict_bound}) before occurrence/status materialization"
            )
        final_plan = {
            "_combination_plan": True, "native_report": report, "source_id": source_id, "pin": pin,
            "scope_id": scope_id, "domains": domain_preflight_plans, "resource_usage": preflight_usage,
        }
        if _cached_plan is not None and _cached_plan.get("accounting_only") and isinstance(_cached_plan, dict):
            _cached_plan.clear()
            _cached_plan.update(final_plan)
            return _cached_plan
        return final_plan

    native_inventory = {
        kind: sorted(set().union(*(values[kind] for values in inventory_by_domain.values())))
        for kind in COMBINATION_SELECTOR_KINDS
    }
    if sizing_result_fn is not _combination_source_sizing_result and source_result_fn is _combination_source_result:
        result = sizing_result_fn(
            source_id, report, pin, scope_id, domains, adapter_resource_usage or {}, native_inventory, clone,
        )
    else:
        result = source_result_fn(
            source_id, report, pin, scope_id, domains, adapter_resource_usage or {}, native_inventory, clone,
        )
    if version >= 2:
        return _to_v2_compact_source(
            result,
            report,
            ("strata", "arms", "assignment_components", "units", "requirements", "assays", "qc_records", "observations", "adverse_records"),
            drop_fields=_COMBO_DROP_FIELDS,
        )
    return result


def preflight_combination_interaction_empirical(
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
    plan_dict = _run_combination_impl(
        source_id, document, pin, scope_id,
        _preflight_only=True, raw_stats=raw_stats, config=config, facade=facade,
    )
    return SourcePlan(
        source_id=source_id,
        schema_id=COMBINATION_INTERACTION_EMPIRICAL_SCHEMA,
        scope_id=scope_id,
        pin=pin,
        raw_bytes=raw_bytes,
        raw_stats=raw_stats,
        report=plan_dict["native_report"],
        domain_plans=plan_dict["domains"],
        adapter_usage=plan_dict["resource_usage"],
        extra={"legacy_plan": plan_dict},
    )


def adapt_combination_interaction_empirical(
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
        cached = plan.extra["legacy_plan"]
        return _run_combination_impl(
            source_id, plan.report, pin, scope_id,
            _preflight_only=False, _cached_plan=cached,
            version=version, config=config, facade=facade,
        )
    if not _preflight_only and _cached_plan is None:
        planned = _run_combination_impl(
            source_id, document, pin, scope_id,
            _preflight_only=True, config=config, facade=facade,
        )
        return _run_combination_impl(
            source_id, document, pin, scope_id,
            _preflight_only=False, _cached_plan=planned,
            version=version, config=config, facade=facade,
        )
    return _run_combination_impl(
        source_id, document, pin, scope_id,
        _preflight_only=_preflight_only, _cached_plan=_cached_plan,
        _accounting_only=_accounting_only, version=version, config=config, facade=facade,
    )


def enforce_combination_aggregate_preflight(
    resources: Sequence[Mapping[str, Any]],
    config: LedgerConfig | None = None,
) -> None:
    enforce_schema_aggregate_preflight(
        resources, COMBINATION_SCHEMA_CONFIG, config or LedgerConfig(),
    )
