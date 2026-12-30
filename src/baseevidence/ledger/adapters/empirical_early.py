"""Wave 16-20 empirical adapters (clonal/spatial, chromatin/multi-omic, organismal function, exposure, immune, pigmentation)."""

from __future__ import annotations

import copy
from collections.abc import Mapping, Sequence
from typing import Any

from baseevidence import (
    chromatin_multiomic_empirical,
    clonal_spatial_empirical,
    immune_pathology_empirical,
    organismal_exposure_empirical,
    organismal_function_empirical,
    pigmentation_empirical,
)

from ..config import LedgerConfig, resolve_hook
from ..helpers import (
    SourcePlan,
    _base_source,
    _coverage_eligibility_fields,
    _empirical_domain,
    _empirical_unit_statuses,
    _mapping,
    _string_array,
)
from ..vocab import (
    CHROMATIN_MULTIOMIC_EMPIRICAL_DOMAINS,
    CHROMATIN_MULTIOMIC_EMPIRICAL_SCHEMA,
    CLONAL_SPATIAL_EMPIRICAL_SCHEMA,
    EMPIRICAL_CHROMATIN_DURABILITY_DOMAIN,
    EMPIRICAL_CHROMATIN_FUNCTION_DOMAIN,
    EMPIRICAL_CHROMATIN_ONCOGENIC_DOMAIN,
    EMPIRICAL_CLONE_CELL_DOMAIN,
    EMPIRICAL_DURABILITY_DOMAIN,
    EMPIRICAL_EXPOSURE_D1,
    EMPIRICAL_FUNCTION_DOMAIN,
    EMPIRICAL_ONCOGENIC_DOMAIN,
    EMPIRICAL_ORGANISMAL_ADVERSE_DOMAIN,
    EMPIRICAL_PIGMENTATION_BASELINE_MEASUREMENT,
    EMPIRICAL_PIGMENTATION_CLONAL_DOMAIN,
    EMPIRICAL_PIGMENTATION_CLONE_PARTITION_ROLE,
    EMPIRICAL_PIGMENTATION_DURABILITY_DOMAIN,
    EMPIRICAL_PIGMENTATION_FINAL_MEASUREMENT,
    EMPIRICAL_PIGMENTATION_POST_WITHDRAWAL_MEASUREMENT,
    EMPIRICAL_PIGMENTATION_SPATIAL_COVERAGE_ROLE,
    EMPIRICAL_PIGMENTATION_TISSUE_FUNCTION_DOMAIN,
    EMPIRICAL_PIGMENTATION_VISIBLE_COLOR_DOMAIN,
    EMPIRICAL_REGIONAL_SAMPLING_DOMAIN,
    IMMUNE_PATHOLOGY_EMPIRICAL_ANALYSIS_KIND,
    IMMUNE_PATHOLOGY_EMPIRICAL_DOMAINS,
    IMMUNE_PATHOLOGY_EMPIRICAL_SCHEMA,
    ORGANISMAL_EXPOSURE_EMPIRICAL_ANALYSIS_KIND,
    ORGANISMAL_EXPOSURE_EMPIRICAL_DOMAINS,
    ORGANISMAL_EXPOSURE_EMPIRICAL_SCHEMA,
    ORGANISMAL_FUNCTION_EMPIRICAL_DOMAINS,
    ORGANISMAL_FUNCTION_EMPIRICAL_SCHEMA,
    PIGMENTATION_EMPIRICAL_DOMAINS,
    PIGMENTATION_EMPIRICAL_SCHEMA,
)

_NATIVE_MEASURED_STATUSES = frozenset({
    "measured_declared",
    "measured_bound_declared",
    "measured_negative_declared",
    "measured_observed_zero_declared",
    "measured_adverse_present_declared",
    "measured_positive_declared",
    "measured_assessed_declared",
    "sufficient_for_research_parameterization",
})


def _to_v2_empirical_source(
    result: dict[str, Any],
    report: Mapping[str, Any],
    registry_fields: Sequence[str],
    *,
    drop_fields: Sequence[str] = (),
) -> dict[str, Any]:
    domains_v2 = []
    id_index: dict[str, dict[str, list[str]]] = {}
    domain_gates: dict[str, Any] = {}
    for dom in result.get("native_domains", ()):
        dom_copy = {
            "domain": dom["domain"],
            "json_pointer": dom["json_pointer"],
            "evidence_status": dom["evidence_status"],
            "native_statuses": dom["native_statuses"],
            "identifier_inventory": dom["identifier_inventory"],
            "native_identifier_statuses": dom["native_identifier_statuses"],
            "native_gate": dom["native_gate"],
        }
        domains_v2.append(dom_copy)
        id_index[dom["domain"]] = dom["identifier_inventory"]
        domain_gates[dom["domain"]] = {
            "evidence_status": dom["evidence_status"],
            "native_gate": dom["native_gate"],
        }
    compact = {k: v for k, v in result.items() if k not in drop_fields}
    compact["native_domains"] = domains_v2
    compact["native_scope"] = compact.get("native_scope") or report.get("research_scope") or report.get("scope")
    compact["native_scope_key"] = report.get("scope_key") or result["schema_id"]
    compact["native_registry_counts"] = {
        field: len(report[field])
        for field in registry_fields
        if field in report and isinstance(report[field], Sequence)
    }
    compact["native_domain_gates"] = domain_gates
    compact["native_identifier_index"] = id_index
    return compact


def _check_early_empirical_caps(
    source_id: str,
    document: Mapping[str, Any],
    schema_label: str,
    registry_keys: Sequence[str],
    config: LedgerConfig,
) -> None:
    total = 0
    for key in registry_keys:
        val = document.get(key)
        if isinstance(val, Sequence) and not isinstance(val, (str, bytes, bytearray)):
            total += len(val)
    if total > config.max_provisional_json_nodes:
        raise ValueError(
            f"source {source_id} {schema_label} registry count ({total}) exceeds {config.max_provisional_json_nodes}"
        )


# ---------------------------------------------------------------------------
# Wave 16: Clonal/Spatial Empirical
# ---------------------------------------------------------------------------

def preflight_clonal_spatial_empirical(
    source_id: str,
    document: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    *,
    raw_bytes: bytes,
    raw_stats: Any,
    config: LedgerConfig,
    facade: Any = None,
) -> SourcePlan:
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
    _check_early_empirical_caps(
        source_id, document, "clonal/spatial empirical",
        ("clone_definitions", "assay_registry", "required_region_ids"), config,
    )
    validator = resolve_hook(
        facade, "_validate_clonal_spatial_empirical_report", clonal_spatial_empirical._validate_emitted_report,
    )
    report = validator(document, source_id=source_id)
    return SourcePlan(
        source_id=source_id,
        schema_id=CLONAL_SPATIAL_EMPIRICAL_SCHEMA,
        scope_id=scope_id,
        pin=pin,
        raw_bytes=raw_bytes,
        raw_stats=raw_stats,
        report=report,
    )


def adapt_clonal_spatial_empirical(
    source_id: str,
    document: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    *,
    plan: SourcePlan | None = None,
    version: int = 1,
    config: LedgerConfig | None = None,
    facade: Any = None,
) -> dict[str, Any]:
    cfg = config or LedgerConfig()
    if plan is None:
        plan = preflight_clonal_spatial_empirical(
            source_id, document, pin, scope_id,
            raw_bytes=b"", raw_stats=None, config=cfg, facade=facade,
        )
    report = plan.report
    emp_domain = resolve_hook(facade, "_empirical_domain", _empirical_domain)
    kind = "offline_deterministic_independent_unit_empirical_evidence_accounting"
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
        emp_domain(
            EMPIRICAL_CLONE_CELL_DOMAIN,
            report["evidence_gates"][EMPIRICAL_CLONE_CELL_DOMAIN],
            common_identifiers,
            clonal_statuses,
            {"unit_evidence": detail["unit_evidence"], "gaps": detail["gaps"], "bound_semantics": detail["bound_semantics"]},
        ),
        emp_domain(
            EMPIRICAL_REGIONAL_SAMPLING_DOMAIN,
            report["evidence_gates"][EMPIRICAL_REGIONAL_SAMPLING_DOMAIN],
            common_identifiers,
            [item for item in clonal_statuses if item["id_kind"] in ("region_id", "unit_id")],
            {"unit_evidence": detail["unit_evidence"], "gaps": detail["gaps"], "regional_sampling": clonal},
        ),
        emp_domain(
            EMPIRICAL_ONCOGENIC_DOMAIN,
            report["evidence_gates"][EMPIRICAL_ONCOGENIC_DOMAIN],
            {"region_ids": [], "locus_ids": [], "axis_ids": [], "clone_ids": [], "unit_ids": oncogenic_units, "assay_ids": []},
            oncogenic_statuses,
            {"evidence": ledger["oncogenic_outcomes"], "summary": report["oncogenic_outcome_summary"]},
        ),
        emp_domain(
            EMPIRICAL_FUNCTION_DOMAIN,
            report["evidence_gates"][EMPIRICAL_FUNCTION_DOMAIN],
            {"region_ids": [], "locus_ids": [], "axis_ids": [], "clone_ids": [], "unit_ids": function_units, "assay_ids": []},
            function_statuses,
            {"evidence": ledger["tissue_function"], "summary": report["tissue_function_summary"]},
        ),
        emp_domain(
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
    if version >= 2:
        return _to_v2_empirical_source(
            result, report, ("clone_definitions", "assay_registry", "required_region_ids"),
        )
    return result


# ---------------------------------------------------------------------------
# Wave 17: Chromatin/Multi-omic Empirical
# ---------------------------------------------------------------------------

def _chromatin_pathology_status(record: Mapping[str, Any]) -> tuple[str, str]:
    kind = record["provenance"]["record_kind"]
    if record["status"] in ("not_assessed", "unevaluable"):
        return record["status"], kind
    if kind == "synthetic":
        return "synthetic_declared", kind
    if kind in ("derived", "model") or not record["direct_empirical"] or not record["direct_measurement"]:
        return "inferred_only", kind
    return "measured_declared", kind


def preflight_chromatin_multiomic_empirical(
    source_id: str,
    document: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    *,
    raw_bytes: bytes,
    raw_stats: Any,
    config: LedgerConfig,
    facade: Any = None,
) -> SourcePlan:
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
    _check_early_empirical_caps(
        source_id, document, "chromatin/multi-omic empirical",
        ("feature_registry", "independent_units", "perturbations", "perturbation_units", "arms", "observations"),
        config,
    )
    validator = resolve_hook(
        facade, "_validate_chromatin_multiomic_empirical_report", chromatin_multiomic_empirical._validate_emitted_report,
    )
    report = validator(document, source_id=source_id)
    return SourcePlan(
        source_id=source_id,
        schema_id=CHROMATIN_MULTIOMIC_EMPIRICAL_SCHEMA,
        scope_id=scope_id,
        pin=pin,
        raw_bytes=raw_bytes,
        raw_stats=raw_stats,
        report=report,
    )


def adapt_chromatin_multiomic_empirical(
    source_id: str,
    document: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    *,
    plan: SourcePlan | None = None,
    version: int = 1,
    config: LedgerConfig | None = None,
    facade: Any = None,
) -> dict[str, Any]:
    cfg = config or LedgerConfig()
    if plan is None:
        plan = preflight_chromatin_multiomic_empirical(
            source_id, document, pin, scope_id,
            raw_bytes=b"", raw_stats=None, config=cfg, facade=facade,
        )
    report = plan.report
    emp_domain = resolve_hook(facade, "_empirical_domain", _empirical_domain)
    kind = "offline_deterministic_chromatin_multiomic_independent_unit_evidence_accounting"
    provenance = _mapping(report["dataset_provenance"], f"source {source_id}.dataset_provenance")
    features = report["feature_registry"]
    assessments = report["observation_assessments"]
    unit_assessments = report["independent_unit_assessments"]
    observations = {item["observation_id"]: item for item in report["observations"]}
    units = {item["unit_id"]: item for item in report["independent_units"]}
    perturbation_units = {item["perturbation_unit_id"]: item for item in report["perturbation_units"]}
    arms = {item["arm_id"]: item for item in report["arms"]}
    domains = []
    all_unit_ids: set[str] = set()
    all_assay_ids: set[str] = set()
    for ledger_key, domain in CHROMATIN_MULTIOMIC_EMPIRICAL_DOMAINS.items():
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
            if item["domain"] == domain or (
                item["role"] == "physiology_endpoint"
                and domain in (EMPIRICAL_CHROMATIN_FUNCTION_DOMAIN, EMPIRICAL_CHROMATIN_DURABILITY_DOMAIN)
            )
        })
        cell_type_ids = sorted(
            {units[unit_id]["cell_type_id"] for unit_id in domain_unit_ids}
            | {item["cell_type_id"] for item in domain_observations}
        )
        id_statuses = []
        covered_status_ids = set()
        for index, assessment in enumerate(unit_assessments):
            if assessment["domain"] != domain:
                continue
            unit_id = assessment["unit_id"]
            arm_pu_ids = [
                pu_id for pu_id in arms[assessment["arm_id"]]["perturbation_unit_ids"]
                if perturbation_units[pu_id]["unit_id"] == unit_id
            ]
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
                animal_pu_ids = [
                    pu_id for pu_id in arms[animal["arm_id"]]["perturbation_unit_ids"]
                    if perturbation_units[pu_id]["unit_id"] == animal["unit_id"]
                ]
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
        domains.append(emp_domain(domain, report["evidence_gates"][domain], identifiers, id_statuses, snapshot))
    domains.sort(key=lambda item: item["domain"])
    result = _base_source(source_id, CHROMATIN_MULTIOMIC_EMPIRICAL_SCHEMA, "analysis_kind", kind, pin, scope_id)
    result.update({
        "dataset_id": report["dataset_id"],
        "tissue_id": report["tissue_id"],
        "dataset_provenance": copy.deepcopy(provenance),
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
        "native_domains": domains,
        "native_claim_gates": copy.deepcopy(report["biological_and_clinical_claim_gates"]),
        "native_readiness": {**copy.deepcopy(report["readiness"]), **copy.deepcopy(report["inference_boundaries"])},
        "native_limitations": _string_array([report["limitations"], *report["method_limitations"]], f"source {source_id}.limitations", maximum_items=64),
    })
    if version >= 2:
        return _to_v2_empirical_source(
            result, report, ("feature_registry", "independent_units", "perturbations", "perturbation_units", "arms", "observations"),
        )
    return result


# ---------------------------------------------------------------------------
# Wave 18: Organismal Function Empirical
# ---------------------------------------------------------------------------

def preflight_organismal_function_empirical(
    source_id: str,
    document: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    *,
    raw_bytes: bytes,
    raw_stats: Any,
    config: LedgerConfig,
    facade: Any = None,
) -> SourcePlan:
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
    _check_early_empirical_caps(
        source_id, document, "organismal-function empirical",
        ("arms", "independent_units", "assays", "observations", "pathology_organs", "adverse_outcome_definitions"),
        config,
    )
    validator = resolve_hook(
        facade, "_validate_organismal_function_empirical_report", organismal_function_empirical._validate_emitted_report,
    )
    report = validator(document, source_id=source_id)
    return SourcePlan(
        source_id=source_id,
        schema_id=ORGANISMAL_FUNCTION_EMPIRICAL_SCHEMA,
        scope_id=scope_id,
        pin=pin,
        raw_bytes=raw_bytes,
        raw_stats=raw_stats,
        report=report,
    )


def adapt_organismal_function_empirical(
    source_id: str,
    document: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    *,
    plan: SourcePlan | None = None,
    version: int = 1,
    config: LedgerConfig | None = None,
    facade: Any = None,
) -> dict[str, Any]:
    cfg = config or LedgerConfig()
    if plan is None:
        plan = preflight_organismal_function_empirical(
            source_id, document, pin, scope_id,
            raw_bytes=b"", raw_stats=None, config=cfg, facade=facade,
        )
    report = plan.report
    emp_domain = resolve_hook(facade, "_empirical_domain", _empirical_domain)
    kind = "offline_deterministic_organismal_function_independent_unit_evidence_accounting"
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
                if row["excluded"] is not True:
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
        domains.append(emp_domain(domain, report["evidence_gates"][domain], identifiers, id_statuses, snapshot))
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
    if version >= 2:
        return _to_v2_empirical_source(
            result, report, ("arms", "independent_units", "assays", "observations", "pathology_organs", "adverse_outcome_definitions"),
        )
    return result


# ---------------------------------------------------------------------------
# Wave 20: Pigmentation Empirical
# ---------------------------------------------------------------------------

def preflight_pigmentation_empirical(
    source_id: str,
    document: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    *,
    raw_bytes: bytes,
    raw_stats: Any,
    config: LedgerConfig,
    facade: Any = None,
) -> SourcePlan:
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
    _check_early_empirical_caps(
        source_id, document, "pigmentation empirical",
        ("arms", "clones", "endpoints", "assays", "observations", "qc_assessments"),
        config,
    )
    validator = resolve_hook(
        facade, "_validate_pigmentation_empirical_report", pigmentation_empirical._validate_emitted_report,
    )
    report = validator(document, source_id=source_id)
    return SourcePlan(
        source_id=source_id,
        schema_id=PIGMENTATION_EMPIRICAL_SCHEMA,
        scope_id=scope_id,
        pin=pin,
        raw_bytes=raw_bytes,
        raw_stats=raw_stats,
        report=report,
    )


def adapt_pigmentation_empirical(
    source_id: str,
    document: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    *,
    plan: SourcePlan | None = None,
    version: int = 1,
    config: LedgerConfig | None = None,
    facade: Any = None,
) -> dict[str, Any]:
    cfg = config or LedgerConfig()
    if plan is None:
        plan = preflight_pigmentation_empirical(
            source_id, document, pin, scope_id,
            raw_bytes=b"", raw_stats=None, config=cfg, facade=facade,
        )
    report = plan.report
    emp_domain = resolve_hook(facade, "_empirical_domain", _empirical_domain)
    cov_fields = resolve_hook(facade, "_coverage_eligibility_fields", _coverage_eligibility_fields)
    kind = "offline_deterministic_pigmentation_independent_unit_evidence_accounting"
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
        elif native_status in _NATIVE_MEASURED_STATUSES:
            coverage_status = "measured_complete"
        elif native_status in ("synthetic_declared", "synthetic_only", "present_model_only"):
            coverage_status = "synthetic"
        elif native_status == "inferred_only":
            coverage_status = "inferred"
        elif native_status == "not_assessed":
            coverage_status = "not_assessed"
        else:
            coverage_status = "insufficient"
        return cov_fields(native_status, eligible, codes, coverage_status)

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
                and native_status in _NATIVE_MEASURED_STATUSES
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
            if native_status not in _NATIVE_MEASURED_STATUSES:
                codes.append("endpoint_observation_not_measured")
            eligible = observation_gate_eligible(observation, native_status)
            ineligible_status = "not_assessed" if native_status == "not_assessed" and not eligible else "insufficient"
            return identifier_fields(native_status, eligible, codes, ineligible_status=ineligible_status)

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
            if native_status not in _NATIVE_MEASURED_STATUSES:
                codes.append("region_observation_not_measured")
            if not assay_eligibility[observation["assay_id"]]["eligible"]:
                codes.append("region_assay_not_gate_eligible")
            obs_kind = observation["measurement_kind"]
            if domain == EMPIRICAL_PIGMENTATION_CLONAL_DOMAIN:
                kind_ok = obs_kind in (
                    EMPIRICAL_PIGMENTATION_BASELINE_MEASUREMENT,
                    EMPIRICAL_PIGMENTATION_FINAL_MEASUREMENT,
                )
            elif domain == EMPIRICAL_PIGMENTATION_DURABILITY_DOMAIN:
                kind_ok = obs_kind == EMPIRICAL_PIGMENTATION_POST_WITHDRAWAL_MEASUREMENT
            else:
                kind_ok = False
            if not kind_ok:
                codes.append("region_measurement_not_gate_required")
            ineligible_status = "not_assessed" if native_status == "not_assessed" and not codes else "insufficient"
            return identifier_fields(native_status, not codes, codes, ineligible_status=ineligible_status)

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
        domains.append(emp_domain(domain, report["evidence_gates"][domain], identifiers, id_statuses, snapshot))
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
    if version >= 2:
        return _to_v2_empirical_source(
            result, report, ("arms", "clones", "endpoints", "assays", "observations", "qc_assessments"),
        )
    return result


# ---------------------------------------------------------------------------
# Wave 21: Organismal Exposure Empirical
# ---------------------------------------------------------------------------

def preflight_organismal_exposure_empirical(
    source_id: str,
    document: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    *,
    raw_bytes: bytes,
    raw_stats: Any,
    config: LedgerConfig,
    facade: Any = None,
) -> SourcePlan:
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
    _check_early_empirical_caps(
        source_id, document, "organismal-exposure empirical",
        ("independent_units", "arms", "analytes", "matrices", "requirements", "assays", "qc_records", "observations"),
        config,
    )
    validator = resolve_hook(
        facade, "_validate_organismal_exposure_empirical_report", organismal_exposure_empirical._validate_emitted_report,
    )
    report = validator(document, source_id=source_id)
    return SourcePlan(
        source_id=source_id,
        schema_id=ORGANISMAL_EXPOSURE_EMPIRICAL_SCHEMA,
        scope_id=scope_id,
        pin=pin,
        raw_bytes=raw_bytes,
        raw_stats=raw_stats,
        report=report,
    )


def adapt_organismal_exposure_empirical(
    source_id: str,
    document: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    *,
    plan: SourcePlan | None = None,
    version: int = 1,
    config: LedgerConfig | None = None,
    facade: Any = None,
) -> dict[str, Any]:
    cfg = config or LedgerConfig()
    if plan is None:
        plan = preflight_organismal_exposure_empirical(
            source_id, document, pin, scope_id,
            raw_bytes=b"", raw_stats=None, config=cfg, facade=facade,
        )
    report = plan.report
    emp_domain = resolve_hook(facade, "_empirical_domain", _empirical_domain)
    cov_fields = resolve_hook(facade, "_coverage_eligibility_fields", _coverage_eligibility_fields)
    provenance = _mapping(report["dataset_provenance"], f"source {source_id}.dataset_provenance")
    observations = {item["observation_id"]: item for item in report["observations"]}
    administrations = {item["administration_id"]: item for item in report["administration_records"]}
    arms = {item["arm_id"]: item for item in report["arms"]}
    assays = {item["assay_id"]: item for item in report["assays"]}
    observation_assessments = report["observation_assessments"]
    administration_assessments = report["administration_assessments"]
    qc_assessments = report["qc_assessments"]

    def coverage_fields(
        native_status: str, eligible: bool, codes: Sequence[str], coverage_status: str | None = None,
    ) -> dict[str, Any]:
        if coverage_status is None:
            if eligible and native_status in _NATIVE_MEASURED_STATUSES:
                coverage_status = "measured_complete"
            elif native_status in ("synthetic_declared", "synthetic_only"):
                coverage_status = "synthetic"
            elif native_status == "inferred_only":
                coverage_status = "inferred"
            elif native_status == "not_assessed":
                coverage_status = "not_assessed"
            else:
                coverage_status = "insufficient"
        return cov_fields(native_status, eligible, codes, coverage_status)

    domains = []
    all_unit_ids: set[str] = set()
    all_assay_ids: set[str] = set()
    all_analyte_ids: set[str] = set()
    all_matrix_ids: set[str] = set()
    for ledger_key, domain in ORGANISMAL_EXPOSURE_EMPIRICAL_DOMAINS.items():
        entry = report["evidence_ledger"][ledger_key]
        arm_ids = sorted(entry["treated_arm_ids"] + entry["comparator_arm_ids"])
        selected_unit_ids = {unit_id for arm_id in arm_ids for unit_id in arms[arm_id]["unit_ids"]}
        domain_qc_assessments = [item for item in qc_assessments if assays[item["assay_id"]]["domain"] == domain]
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
            elif native_status in _NATIVE_MEASURED_STATUSES:
                codes = []
            elif native_status == "not_assessed":
                codes = ["exposure_occurrence_not_assessed"]
            else:
                codes = ["exposure_occurrence_not_measured"]
            eligible = native_status in _NATIVE_MEASURED_STATUSES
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
            analyte_ids: list[str] = []
            matrix_ids: list[str] = []
            unit_ids = sorted(selected_unit_ids | {item["unit_id"] for item in domain_assessments})
            assay_ids = sorted(
                {item["assay_id"] for item in report["assays"] if item["domain"] == domain}
                | {item["assay_id"] for item in domain_records}
            )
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
            assay_ids = sorted(
                {item["assay_id"] for item in report["assays"] if item["domain"] == domain}
                | {item["assay_id"] for item in domain_records}
            )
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
        domains.append(emp_domain(domain, report["evidence_gates"][domain], identifiers, id_statuses, snapshot))
    domains.sort(key=lambda item: item["domain"])
    result = _base_source(
        source_id, ORGANISMAL_EXPOSURE_EMPIRICAL_SCHEMA, "analysis_kind",
        ORGANISMAL_EXPOSURE_EMPIRICAL_ANALYSIS_KIND, pin, scope_id,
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
            "matrix_ids": sorted(item["matrix_id"] for item in report["matrices"]),
            "unit_ids": sorted(all_unit_ids),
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
    if version >= 2:
        return _to_v2_empirical_source(
            result,
            report,
            ("independent_units", "arms", "analytes", "matrices", "requirements", "assays", "qc_records", "observations"),
            drop_fields=(
                "native_source_pk_summaries", "native_independent_units", "native_arms",
                "native_analytes", "native_matrices", "native_requirements",
                "native_assays", "native_qc_records",
            ),
        )
    return result


# ---------------------------------------------------------------------------
# Wave 22: Immune Pathology Empirical
# ---------------------------------------------------------------------------

def preflight_immune_pathology_empirical(
    source_id: str,
    document: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    *,
    raw_bytes: bytes,
    raw_stats: Any,
    config: LedgerConfig,
    facade: Any = None,
) -> SourcePlan:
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
    _check_early_empirical_caps(
        source_id, document, "immune-pathology empirical",
        ("strata", "independent_units", "arms", "antigens", "matrices", "requirements", "assays", "qc_records", "observations"),
        config,
    )
    validator = resolve_hook(
        facade, "_validate_immune_pathology_empirical_report", immune_pathology_empirical._validate_emitted_report,
    )
    report = validator(document, source_id=source_id)
    cand_scopes = report["resource_usage"]["candidate_scopes"]["used"]
    if cand_scopes > config.max_immune_candidate_scopes:
        raise ValueError(
            f"source {source_id} immune-pathology candidate scopes exceed {config.max_immune_candidate_scopes} (got {cand_scopes})"
        )
    return SourcePlan(
        source_id=source_id,
        schema_id=IMMUNE_PATHOLOGY_EMPIRICAL_SCHEMA,
        scope_id=scope_id,
        pin=pin,
        raw_bytes=raw_bytes,
        raw_stats=raw_stats,
        report=report,
    )


def adapt_immune_pathology_empirical(
    source_id: str,
    document: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    *,
    plan: SourcePlan | None = None,
    version: int = 1,
    config: LedgerConfig | None = None,
    facade: Any = None,
) -> dict[str, Any]:
    cfg = config or LedgerConfig()
    if plan is None:
        plan = preflight_immune_pathology_empirical(
            source_id, document, pin, scope_id,
            raw_bytes=b"", raw_stats=None, config=cfg, facade=facade,
        )
    report = plan.report
    emp_domain = resolve_hook(facade, "_empirical_domain", _empirical_domain)
    cov_fields = resolve_hook(facade, "_coverage_eligibility_fields", _coverage_eligibility_fields)
    arms = {item["arm_id"]: item for item in report["arms"]}
    assays = {item["assay_id"]: item for item in report["assays"]}
    requirements_by_id = {item["requirement_id"]: item for item in report["requirements"]}
    inventory_by_domain: dict[str, dict[str, set[str]]] = {}
    domains = []

    def coverage_fields(native_status: str, eligible: bool, codes: Sequence[str]) -> dict[str, Any]:
        if eligible and native_status in _NATIVE_MEASURED_STATUSES:
            coverage_status = "measured_complete"
        elif native_status == "synthetic_declared":
            coverage_status = "synthetic"
        elif native_status == "inferred_only":
            coverage_status = "inferred"
        elif native_status == "not_assessed":
            coverage_status = "not_assessed"
        else:
            coverage_status = "insufficient"
        return cov_fields(native_status, eligible, codes, coverage_status)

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
            eligible = native_status in _NATIVE_MEASURED_STATUSES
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
        domains.append(
            emp_domain(
                domain,
                report["evidence_gates"][domain],
                {kind: sorted(values) for kind, values in identifiers.items()},
                id_statuses,
                snapshot,
            )
        )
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
    if version >= 2:
        return _to_v2_empirical_source(
            result,
            report,
            ("strata", "independent_units", "arms", "antigens", "matrices", "requirements", "assays", "qc_records", "observations"),
            drop_fields=(
                "native_strata", "native_independent_units", "native_arms", "native_antigens",
                "native_matrices", "native_requirements", "native_assays", "native_qc_records",
                "native_administration_records", "native_administration_assessments",
            ),
        )
    return result
