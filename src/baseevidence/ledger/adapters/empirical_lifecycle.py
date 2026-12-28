"""Wave 23-25 empirical adapters (reproductive/developmental, plant regeneration/generational, longevity/aging)."""

from __future__ import annotations

import copy
from collections.abc import Mapping, Sequence
from typing import Any

from baseevidence import (
    _strict_json,
    longevity_aging_empirical,
    plant_regeneration_generational_empirical,
    reproductive_developmental_empirical,
)

from ..config import LedgerConfig, resolve_hook
from ..helpers import (
    SourcePlan,
    _base_source,
    _cached_plan_current_report,
    _coverage_eligibility_fields,
    _empirical_domain,
    _schema_context_id,
    _string_array,
)
from ..vocab import (
    EMPIRICAL_LONGEVITY_D1,
    EMPIRICAL_LONGEVITY_D3,
    EMPIRICAL_LONGEVITY_D4,
    EMPIRICAL_LONGEVITY_D5,
    EMPIRICAL_REPRODUCTIVE_D1,
    EMPIRICAL_REPRODUCTIVE_D2,
    EMPIRICAL_REPRODUCTIVE_D3,
    EMPIRICAL_REPRODUCTIVE_D4,
    EMPIRICAL_REPRODUCTIVE_D5,
    EMPIRICAL_REPRODUCTIVE_D6,
    EMPIRICAL_REPRODUCTIVE_D7,
    EMPIRICAL_REPRODUCTIVE_D8,
    LONGEVITY_AGING_EMPIRICAL_ANALYSIS_KIND,
    LONGEVITY_AGING_EMPIRICAL_DOMAINS,
    LONGEVITY_AGING_EMPIRICAL_SCHEMA,
    LONGEVITY_SELECTOR_KINDS,
    PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_ANALYSIS_KIND,
    PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_DOMAINS,
    PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_SCHEMA,
    PLANT_SELECTOR_KINDS,
    REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_ANALYSIS_KIND,
    REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_DOMAINS,
    REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_SCHEMA,
    REPRODUCTIVE_SELECTOR_KINDS,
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


def _to_v2_lifecycle_source(
    result: dict[str, Any],
    report: Mapping[str, Any],
    registry_fields: Sequence[str],
    *,
    drop_fields: Sequence[str],
) -> dict[str, Any]:
    source_sha = result["sha256"]
    domains_v2 = []
    id_index: dict[str, dict[str, list[str]]] = {}
    domain_gates: dict[str, Any] = {}
    for dom in result.get("native_domains", ()):
        statuses_v2 = []
        for st in dom.get("native_identifier_statuses", ()):
            if "native_occurrence_context" in st and st["native_occurrence_context"] is not None:
                ctx = st["native_occurrence_context"]
                ptr = ctx.get("native_occurrence_pointer") or ctx.get("observation_assessment_pointer") or st.get("json_pointer")
                cid = _schema_context_id("context", {"pointer": ptr, "occurrence_id": st.get("native_occurrence_id") or st.get("native_observation_id")}, source_sha)
                st_copy = {k: v for k, v in st.items() if k != "native_occurrence_context"}
                st_copy["context_id"] = cid
                if ptr is not None:
                    st_copy["native_occurrence_context_pointer"] = ptr
                statuses_v2.append(st_copy)
            else:
                statuses_v2.append(st)
        dom_copy = {
            "domain": dom["domain"],
            "json_pointer": dom["json_pointer"],
            "evidence_status": dom["evidence_status"],
            "native_statuses": dom["native_statuses"],
            "identifier_inventory": dom["identifier_inventory"],
            "native_identifier_statuses": statuses_v2,
            "native_gate": dom["native_gate"],
        }
        if "native_selector_occurrence_count" in dom:
            dom_copy["native_selector_occurrence_count"] = dom["native_selector_occurrence_count"]
        if "native_selector_status_count" in dom:
            dom_copy["native_selector_status_count"] = dom["native_selector_status_count"]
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


# ---------------------------------------------------------------------------
# Wave 23: Reproductive/Developmental Empirical
# ---------------------------------------------------------------------------

def preflight_reproductive_developmental_empirical(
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
        document.get("analysis_kind") != REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_ANALYSIS_KIND
        or document.get("research_only") is not True
        or document.get("scope_provenance") != "declared_unverified"
        or document.get("scope_authenticated") is not False
        or document.get("biological_validation_status") != "not_established_by_this_tool"
    ):
        raise ValueError(f"source {source_id} has inconsistent reproductive/developmental empirical identity")
    validator = resolve_hook(
        facade,
        "_validate_reproductive_developmental_empirical_report",
        reproductive_developmental_empirical._validate_emitted_report,
    )
    report = validator(document, source_id=source_id)
    cand_scopes = report["resource_usage"]["candidate_scopes"]["used"]
    if cand_scopes > config.max_reproductive_candidate_scopes:
        raise ValueError(
            f"source {source_id} reproductive/developmental candidate scopes "
            f"exceed {config.max_reproductive_candidate_scopes} (got {cand_scopes})"
        )
    return SourcePlan(
        source_id=source_id,
        schema_id=REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_SCHEMA,
        scope_id=scope_id,
        pin=pin,
        raw_bytes=raw_bytes,
        raw_stats=raw_stats,
        report=report,
    )


def adapt_reproductive_developmental_empirical(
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
        plan = preflight_reproductive_developmental_empirical(
            source_id, document, pin, scope_id,
            raw_bytes=b"", raw_stats=None, config=cfg, facade=facade,
        )
    report = plan.report
    emp_domain = resolve_hook(facade, "_empirical_domain", _empirical_domain)
    cov_fields = resolve_hook(facade, "_coverage_eligibility_fields", _coverage_eligibility_fields)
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
            native_eligible = (
                gate_selected
                and assessment["subject_id"] in requirement_time["measured_provenance_eligible_subject_ids"]
            )
            eligible = native_status in _NATIVE_MEASURED_STATUSES and native_eligible
            if not gate_selected:
                codes = ["reproductive_requirement_time_not_gate_selected"]
                if native_status not in _NATIVE_MEASURED_STATUSES:
                    codes.append("reproductive_occurrence_not_measured")
            elif native_status == "not_assessed":
                codes = ["reproductive_occurrence_not_assessed"]
            elif native_status not in _NATIVE_MEASURED_STATUSES or not native_eligible:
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
        backfill_pointers: dict[str, dict[str, str]] = {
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
        domain_record = emp_domain(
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
    if version >= 2:
        return _to_v2_lifecycle_source(
            result,
            report,
            (
                "strata", "arms", "formulations", "assignment_clusters", "parents", "matings",
                "pregnancies", "birth_cohorts", "conceptuses", "support_episodes", "offspring",
                "generations", "lineage_links", "stage_transitions", "requirements", "assays",
                "qc_records", "observations",
            ),
            drop_fields=(
                "native_strata", "native_arms", "native_formulations", "native_assignment_clusters",
                "native_parents", "native_matings", "native_pregnancies", "native_birth_cohorts",
                "native_conceptuses", "native_support_episodes", "native_offspring",
                "native_generations", "native_lineage_links", "native_stage_transitions",
                "native_stage_transition_accounting", "native_requirements", "native_assays",
                "native_qc_records", "native_observations", "native_observation_assessments",
                "native_qc_assessments",
            ),
        )
    return result


# ---------------------------------------------------------------------------
# Wave 24: Plant Regeneration/Generational Empirical
# ---------------------------------------------------------------------------

def preflight_plant_regeneration_generational_empirical(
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
        document.get("analysis_kind") != PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_ANALYSIS_KIND
        or document.get("research_only") is not True
        or document.get("scope_provenance") != "declared_unverified"
        or document.get("scope_authenticated") is not False
        or document.get("biological_validation_status") != "not_established_by_this_tool"
    ):
        raise ValueError(f"source {source_id} has inconsistent plant regeneration/generational empirical identity")
    validator = resolve_hook(
        facade,
        "_validate_plant_regeneration_generational_empirical_report",
        plant_regeneration_generational_empirical._validate_emitted_report,
    )
    report = validator(document, source_id=source_id)
    cand_scopes = report["resource_usage"]["candidate_scopes"]["used"]
    if cand_scopes > config.max_plant_candidate_scopes:
        raise ValueError(
            f"source {source_id} plant regeneration/generational candidate scopes "
            f"exceed {config.max_plant_candidate_scopes} (got {cand_scopes})"
        )
    return SourcePlan(
        source_id=source_id,
        schema_id=PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_SCHEMA,
        scope_id=scope_id,
        pin=pin,
        raw_bytes=raw_bytes,
        raw_stats=raw_stats,
        report=report,
    )


def adapt_plant_regeneration_generational_empirical(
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
        plan = preflight_plant_regeneration_generational_empirical(
            source_id, document, pin, scope_id,
            raw_bytes=b"", raw_stats=None, config=cfg, facade=facade,
        )
    report = plan.report
    emp_domain = resolve_hook(facade, "_empirical_domain", _empirical_domain)
    cov_fields = resolve_hook(facade, "_coverage_eligibility_fields", _coverage_eligibility_fields)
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

    for ledger_key, domain in PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_DOMAINS.items():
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
        for subject_id, (kind, subject, _pointer, id_pointer) in subjects.items():
            if kind == "transition":
                continue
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
            native_eligible = (
                gate_selected
                and assessment["subject_id"] in requirement_time["measured_provenance_eligible_subject_ids"]
            )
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
                status_record: dict[str, Any] = {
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
                if id_kind == "unit_id" or (kind == "transition" and id_kind == "assignment_cluster_id"):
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
                    raise ValueError(
                        f"source {source_id} lacks a deterministic native backfill pointer for {singular} {identifier}"
                    )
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
        domain_record = emp_domain(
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
    if version >= 2:
        return _to_v2_lifecycle_source(
            result,
            report,
            ("arms", "assignment_clusters", "process_batches", "transitions", "lineage_links", "requirements", "assays", "qc_records", "observations"),
            drop_fields=(
                "native_arms", "native_assignment_clusters", "native_process_batches",
                "native_biological_registries", "native_transitions", "native_lineage_links",
                "native_transition_accounting", "native_requirements", "native_assays",
                "native_qc_records", "native_observations", "native_observation_assessments",
                "native_qc_assessments",
            ),
        )
    return result


# ---------------------------------------------------------------------------
# Wave 25: Longevity/Aging Empirical
# ---------------------------------------------------------------------------

def _longevity_canonical_json(value: Any) -> bytes:
    return _strict_json.encode_canonical_json(value, ensure_ascii=False, indent=2)


def preflight_longevity_aging_empirical(
    source_id: str,
    document: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    *,
    raw_bytes: bytes = b"",
    raw_stats: Any = None,
    config: LedgerConfig | None = None,
    facade: Any = None,
) -> SourcePlan:
    cfg = config or LedgerConfig()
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
    validator = resolve_hook(
        facade, "_validate_longevity_aging_empirical_report", longevity_aging_empirical._validate_emitted_report,
    )
    report = validator(document, source_id=source_id)
    cand_scopes = report["resource_usage"]["candidate_scopes"]["used"]
    if cand_scopes > cfg.max_longevity_candidate_scopes:
        raise ValueError(
            f"source {source_id} longevity/aging candidate scopes "
            f"exceed {cfg.max_longevity_candidate_scopes} (got {cand_scopes})"
        )
    legacy_plan = _build_longevity_plan_or_result(
        source_id, report, pin, scope_id, _preflight_only=True,
        _cached_plan=None, config=cfg, facade=facade,
    )
    return SourcePlan(
        source_id=source_id,
        schema_id=LONGEVITY_AGING_EMPIRICAL_SCHEMA,
        scope_id=scope_id,
        pin=pin,
        raw_bytes=raw_bytes,
        raw_stats=raw_stats,
        report=report,
        domain_plans=legacy_plan["domains"],
        adapter_usage=legacy_plan["resource_usage"],
        extra={"legacy_plan": legacy_plan},
    )


def enforce_longevity_aggregate_preflight(
    resources: Sequence[Mapping[str, Any]], config: LedgerConfig,
) -> None:
    status_records = sum(item["preflight_status_records"]["used"] for item in resources)
    if status_records > config.max_longevity_adapter_status_records:
        raise ValueError(
            f"aggregate longevity/aging adapter status records exceed {config.max_longevity_adapter_status_records}"
        )
    status_work = sum(item["preflight_status_work"]["used"] for item in resources)
    if status_work > config.max_longevity_adapter_status_work:
        raise ValueError(
            f"aggregate longevity/aging adapter status work exceeds {config.max_longevity_adapter_status_work}"
        )
    serialized_lower_bound = sum(item["serialized_lower_bound_bytes"]["used"] for item in resources)
    if serialized_lower_bound > config.max_longevity_adapter_serialized_bytes:
        raise ValueError(
            f"aggregate longevity/aging adapter serialized lower bound exceeds {config.max_longevity_adapter_serialized_bytes}"
        )


def _build_longevity_plan_or_result(
    source_id: str,
    report: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    *,
    _preflight_only: bool,
    _cached_plan: Mapping[str, Any] | None,
    config: LedgerConfig,
    facade: Any = None,
) -> dict[str, Any]:
    emp_domain = resolve_hook(facade, "_empirical_domain", _empirical_domain)
    cov_fields = resolve_hook(facade, "_coverage_eligibility_fields", _coverage_eligibility_fields)

    def pointers(registry: str, id_field: str) -> dict[str, str]:
        return {item[id_field]: f"/{registry}/{index}/{id_field}" for index, item in enumerate(report[registry])}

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
        return {item[id_field]: len(_longevity_canonical_json(item)) for item in report[registry]}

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
        item["observation_id"]: len(_longevity_canonical_json(item))
        for item in report["observation_assessments"]
    }
    qc_assessment_sizes_by_assay = {
        assay_id: sum(len(_longevity_canonical_json(item)) for item in items)
        for assay_id, items in qc_assessments_by_assay.items()
    }
    risk_accounting_sizes = {
        row["interval_id"]: len(_longevity_canonical_json(row))
        for domain in LONGEVITY_AGING_EMPIRICAL_DOMAINS.values()
        for cohort in report["domain_summaries"][domain]["cohort_accounting"]
        for row in cohort.get("risk_interval_accounting", [])
    }
    intervention_size = len(_longevity_canonical_json(report["intervention"]))
    withdrawal_size = len(_longevity_canonical_json(report["withdrawal_design"]))
    total_occurrences = 0
    serialized_lower_bound = int(pin["bytes"])
    for domain in LONGEVITY_AGING_EMPIRICAL_DOMAINS.values():
        summary = report["domain_summaries"][domain]
        selected_units = {unit_id for row in summary["cohort_accounting"] for unit_id in row["unit_ids"]}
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

        selected_units = {unit_id for row in summary["cohort_accounting"] for unit_id in row["unit_ids"]}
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
            context_fn: Any,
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
            context = context_fn()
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

            def _obs_ctx(
                _obs=observation,
                _idx=assessment_index,
                _ass=assessment,
                _unit=unit,
                _req=requirement,
                _assay=assay,
            ) -> dict[str, Any]:
                return {
                    "native_occurrence_pointer": f"/observation_assessments/{_idx}",
                    "native_observation": copy.deepcopy(_obs),
                    "native_observation_assessment": copy.deepcopy(_ass),
                    "native_unit": copy.deepcopy(_unit),
                    "native_arm": copy.deepcopy(arms[_unit["arm_id"]]),
                    "native_stratum": copy.deepcopy(strata[_unit["stratum_id"]]),
                    "native_requirement": copy.deepcopy(_req),
                    "native_assay": copy.deepcopy(_assay),
                    "native_qc_assessments": copy.deepcopy(qc_assessments_by_assay.get(_assay["assay_id"], [])),
                    "native_intervention": copy.deepcopy(report["intervention"]),
                    "native_withdrawal_design": copy.deepcopy(report["withdrawal_design"]),
                    "scope": {
                        "arm_id": _unit["arm_id"], "stratum_id": _unit["stratum_id"], "site_id": _unit["site_id"],
                        "challenge_id": _unit["challenge_id"] if _req["challenge_id"] is not None else None,
                        "challenge_run_id": _unit["challenge_run_id"] if _req["challenge_id"] is not None else None,
                        "phase": _obs["phase"], "scheduled_time": _obs["scheduled_time"],
                        "actual_time": _obs["actual_time"], "native_unit": _obs["native_unit"],
                        "time_origin": report["time_origin"], "time_unit": report["time_unit"],
                    },
                    "native_blocking_codes": copy.deepcopy(_ass["blocking_codes"]),
                    "native_blocking_reasons": copy.deepcopy(_ass["blocking_reasons"]),
                    "native_status_reason": _obs["status_reason"],
                }

            emit_occurrence(
                f"observation:{observation_id}", "native_observation_assessment", native_status,
                assessment["record_kind"], eligible, codes, _obs_ctx, occurrence_identifiers,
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

            def _path_ctx(
                _p=pathology,
                _idx=index,
                _aids=sorted(pathology_assay_ids),
                _row=native_row,
            ) -> dict[str, Any]:
                return {
                    "native_occurrence_pointer": f"/pathology_records/{_idx}",
                    "native_pathology_record": copy.deepcopy(_p),
                    "native_unit": copy.deepcopy(units[_p["unit_id"]]),
                    "native_arm": copy.deepcopy(arms[_p["arm_id"]]),
                    "native_stratum": copy.deepcopy(strata[_p["stratum_id"]]),
                    "native_challenge": copy.deepcopy(challenges.get(_p["challenge_id"])),
                    "native_assays": [copy.deepcopy(assays[aid]) for aid in _aids],
                    "native_qc_assessments": [
                        copy.deepcopy(item) for aid in _aids for item in qc_assessments_by_assay.get(aid, [])
                    ],
                    "native_withdrawal_design": copy.deepcopy(report["withdrawal_design"]),
                    "scope": {
                        "arm_id": _p["arm_id"], "stratum_id": _p["stratum_id"],
                        "site_id": units[_p["unit_id"]]["site_id"], "challenge_id": _p["challenge_id"],
                        "phase": "pathology_record" if domain == EMPIRICAL_LONGEVITY_D4 else "post_withdrawal",
                        "scheduled_time": _p["scheduled_time"], "actual_time": _p["actual_time"],
                        "attained_age": _p["attained_age"], "collection_mode": _p["collection_mode"],
                        "time_origin": report["time_origin"], "time_unit": report["time_unit"],
                    },
                    "native_blocking_codes": copy.deepcopy([] if _row is None else _row["blocking_codes"]),
                    "native_blocking_reasons": copy.deepcopy(gate["blocking_reasons"]),
                    "native_status_reason": _p["status_reason"],
                }

            emit_occurrence(
                f"pathology:{pathology_id}", "native_pathology_record", native_status,
                pathology["provenance"]["record_kind"], eligible, codes, _path_ctx, occurrence_identifiers,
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

            def _risk_ctx(
                _r=risk,
                _idx=index,
                _row=native_row,
                _uids=sorted(risk_unit_ids),
            ) -> dict[str, Any]:
                return {
                    "native_occurrence_pointer": f"/risk_intervals/{_idx}",
                    "native_risk_interval": copy.deepcopy(_r),
                    "native_risk_accounting": copy.deepcopy(_row),
                    "native_units": [copy.deepcopy(units[uid]) for uid in _uids],
                    "native_arm": copy.deepcopy(arms[_r["arm_id"]]),
                    "native_stratum": copy.deepcopy(strata[_r["stratum_id"]]),
                    "native_withdrawal_design": copy.deepcopy(report["withdrawal_design"]),
                    "scope": {
                        "arm_id": _r["arm_id"], "stratum_id": _r["stratum_id"],
                        "site_id": strata[_r["stratum_id"]]["site_id"],
                        "phase": "survival_record" if domain == EMPIRICAL_LONGEVITY_D1 else "post_withdrawal",
                        "start_time": _r["start_time"], "end_time": _r["end_time"],
                        "time_origin": report["time_origin"], "time_unit": report["time_unit"],
                    },
                    "native_blocking_codes": copy.deepcopy(gate["blocking_codes"]),
                    "native_blocking_reasons": copy.deepcopy(gate["blocking_reasons"]),
                    "native_status_reason": None,
                }

            emit_occurrence(
                f"risk:{interval_id}", "native_risk_interval", native_status,
                risk["provenance"]["record_kind"], eligible, codes, _risk_ctx, occurrence_identifiers,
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

            def _term_ctx(_d=disposition, _idx=index, _u=unit) -> dict[str, Any]:
                return {
                    "native_occurrence_pointer": f"/terminal_dispositions/{_idx}",
                    "native_terminal_disposition": copy.deepcopy(_d),
                    "native_unit": copy.deepcopy(_u),
                    "native_arm": copy.deepcopy(arms[_u["arm_id"]]),
                    "native_stratum": copy.deepcopy(strata[_u["stratum_id"]]),
                    "scope": {
                        "arm_id": _u["arm_id"], "stratum_id": _u["stratum_id"], "site_id": _u["site_id"],
                        "challenge_id": _u["challenge_id"], "phase": "terminal_disposition",
                        "event_time": _d["event_time"], "event_age": _d["event_age"],
                        "time_origin": report["time_origin"], "time_unit": report["time_unit"],
                    },
                    "native_blocking_codes": copy.deepcopy(gate["blocking_codes"]),
                    "native_blocking_reasons": copy.deepcopy(gate["blocking_reasons"]),
                    "native_status_reason": _d["reason"],
                }

            emit_occurrence(
                f"terminal:{domain}:{unit_id}", "native_terminal_disposition", native_status,
                disposition["provenance"]["record_kind"], eligible, codes, _term_ctx, occurrence_identifiers,
            )

        if domain in (EMPIRICAL_LONGEVITY_D1, EMPIRICAL_LONGEVITY_D5):
            for aggregate in report["source_aggregates"]:
                if (aggregate["arm_id"], aggregate["stratum_id"]) not in selected_scopes:
                    continue
                aggregate_id = aggregate["aggregate_id"]
                index = aggregate_indexes[aggregate_id]

                def _agg_ctx(_a=aggregate, _idx=index) -> dict[str, Any]:
                    return {
                        "native_occurrence_pointer": f"/source_aggregates/{_idx}",
                        "native_source_aggregate": copy.deepcopy(_a),
                        "native_arm": copy.deepcopy(arms[_a["arm_id"]]),
                        "native_stratum": copy.deepcopy(strata[_a["stratum_id"]]),
                        "scope": {
                            "arm_id": _a["arm_id"], "stratum_id": _a["stratum_id"],
                            "site_id": strata[_a["stratum_id"]]["site_id"],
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
                    _agg_ctx, occurrence_identifiers,
                )

        qc_only_assay_ids = {qc["assay_id"] for qc in domain_qc}
        for kind in LONGEVITY_SELECTOR_KINDS:
            singular = kind[:-1]
            for identifier in sorted(identifiers[kind]):
                if (singular, identifier) in covered:
                    continue
                pointer = backfill_pointers[kind].get(identifier)
                if pointer is None:
                    raise ValueError(
                        f"source {source_id} lacks a deterministic native backfill pointer for {singular} {identifier}"
                    )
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
            occurrence_status_count = sum(len(p["identifiers"]) for p in domain_occurrence_plans)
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
        domain_record = emp_domain(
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
        serialized_lower_bound += planned_status_records * config.longevity_adapter_min_status_bytes
        if planned_status_records > config.max_longevity_adapter_status_records:
            raise ValueError(
                f"longevity/aging adapter preflight status records exceed {config.max_longevity_adapter_status_records}"
            )
        if preflight_status_work > config.max_longevity_adapter_status_work:
            raise ValueError(
                f"longevity/aging adapter preflight status work exceeds {config.max_longevity_adapter_status_work}"
            )
        if serialized_lower_bound > config.max_longevity_adapter_serialized_bytes:
            raise ValueError(
                "longevity/aging adapter serialized lower bound exceeds "
                f"{config.max_longevity_adapter_serialized_bytes} before occurrence/status materialization"
            )
        adapter_resource_usage = {
            "preflight_status_records": {
                "used": planned_status_records,
                "limit": config.max_longevity_adapter_status_records,
                "charged_before_status_materialization": True,
            },
            "preflight_status_work": {
                "used": preflight_status_work,
                "limit": config.max_longevity_adapter_status_work,
                "charged_before_occurrence_materialization": True,
            },
            "serialized_lower_bound_bytes": {
                "used": serialized_lower_bound,
                "limit": config.max_longevity_adapter_serialized_bytes,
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


def adapt_longevity_aging_empirical(
    source_id: str,
    document: Mapping[str, Any],
    pin: Mapping[str, Any],
    scope_id: str,
    *,
    plan: SourcePlan | None = None,
    _preflight_only: bool = False,
    _cached_plan: Mapping[str, Any] | None = None,
    version: int = 1,
    config: LedgerConfig | None = None,
    facade: Any = None,
) -> dict[str, Any]:
    cfg = config or LedgerConfig()
    if plan is not None:
        result = _build_longevity_plan_or_result(
            source_id, plan.report, pin, scope_id,
            _preflight_only=False,
            _cached_plan=plan.extra["legacy_plan"],
            config=cfg,
            facade=facade,
        )
    elif _preflight_only:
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
        validator = resolve_hook(
            facade, "_validate_longevity_aging_empirical_report", longevity_aging_empirical._validate_emitted_report,
        )
        report = validator(document, source_id=source_id)
        return _build_longevity_plan_or_result(
            source_id, report, pin, scope_id,
            _preflight_only=True, _cached_plan=None, config=cfg, facade=facade,
        )
    elif _cached_plan is not None:
        report = _cached_plan_current_report(document, _cached_plan, source_id, scope_id, pin, "longevity/aging")
        result = _build_longevity_plan_or_result(
            source_id, report, pin, scope_id,
            _preflight_only=False, _cached_plan=_cached_plan, config=cfg, facade=facade,
        )
    else:
        plan_obj = preflight_longevity_aging_empirical(
            source_id, document, pin, scope_id,
            raw_bytes=b"", raw_stats=None, config=cfg, facade=facade,
        )
        result = _build_longevity_plan_or_result(
            source_id, plan_obj.report, pin, scope_id,
            _preflight_only=False, _cached_plan=plan_obj.extra["legacy_plan"], config=cfg, facade=facade,
        )

    if version >= 2:
        return _to_v2_lifecycle_source(
            result,
            plan.report if plan is not None else document,
            (
                "strata", "arms", "assignment_components", "independent_units",
                "terminal_dispositions", "risk_intervals", "source_aggregates",
                "challenges", "pathology_records", "requirements", "assays",
                "qc_records", "observations",
            ),
            drop_fields=(
                "native_allocation_conservation", "native_strata", "native_arms",
                "native_assignment_components", "native_independent_units",
                "native_terminal_dispositions", "native_risk_intervals",
                "native_source_aggregates", "native_challenges", "native_pathology_protocol",
                "native_pathology_records", "native_withdrawal_design",
                "native_requirements", "native_assays", "native_qc_records",
                "native_observations", "native_observation_assessments", "native_qc_assessments",
            ),
        )
    return result
