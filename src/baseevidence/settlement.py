"""Synthetic settlement-001 contribution emitter and crop-trait evidence handoff summary.

AI-assisted personal hobby and learning module. Grounded in the repo's
descriptive plant-agriculture rollup (``baseevidence-plant-agriculture-rollup/1``)
without altering committed catalogs or snapshots. All physical and labor
resources not modeled by this literature/evidence-auditing desk stay honestly
``not_assessed`` (``null``) and are never imputed. No clinical, biological,
agronomic, field-deployment, habitation, or guide-design readiness is claimed;
``BG-001..015`` remain UNRESOLVED and ``sustainability`` remains ``not_assessed``.
"""

import hashlib
import json
import math
import re
from pathlib import Path

from baseevidence.agriculture_rollup import (
    COUNT_CATEGORIES,
    build_agriculture_rollup,
    encode_agriculture_rollup,
)
from baseevidence.agriculture_rollup import (
    SCHEMA as AGRICULTURE_ROLLUP_SCHEMA,
)
from baseevidence.audit import load
from baseevidence.plant_addendum import REQUIRED_ADDENDUM_BOUNDARIES

SCENARIO_SCHEMA = "settlement-scenario/1"
CONTRIBUTION_SCHEMA = "settlement-contribution/1"
HANDOFF_SCHEMA = "baseevidence-crop-trait-handoff/1"

REPO_NAME = "base-editing-evidence"
ZONE_ID = "gene-editing-evidence"
DEFAULT_ROLLUP_SOURCE_REF = "examples/plant-agriculture-rollup/report.json"
DEFAULT_GENERATED_BY = (
    "PYTHONPATH=src python3 -B -m baseevidence.cli emit-settlement "
    "--scenario examples/settlement-001/scenario.json "
    "--out examples/settlement-001/contribution.json"
)

CANONICAL_RESOURCES = (
    "electricity_kwh_per_day",
    "water_l_per_day",
    "floor_area_m2",
    "crew_hours_per_day",
    "robot_hours_per_day",
    "drone_flight_minutes_per_day",
    "oxygen_kg_per_day",
    "consumables_kg_per_day",
    "food_kcal_per_day",
)
VALID_DIRECTIONS = frozenset({"demand", "supply"})
VALID_RESOURCE_STATUSES = frozenset({"derived", "declared_assumption", "not_assessed"})
VALID_SERVICE_DIRECTIONS = frozenset({"provides", "needs"})
VALID_SERVICE_STATUSES = frozenset(
    {"derived", "declared_assumption", "not_assessed", "evidence_only", "planned"}
)
REQUIRED_CONTRIBUTION_KEYS = frozenset(
    {
        "schema",
        "scenario_id",
        "scenario_sha256",
        "repo",
        "zone_id",
        "site",
        "synthetic",
        "resources",
        "services",
        "dependencies",
        "gates",
        "generated_by",
    }
)
REQUIRED_RESOURCE_KEYS = frozenset(
    {"resource", "direction", "value", "status", "basis", "source_ref"}
)
REQUIRED_SERVICE_KEYS = frozenset(
    {"service_id", "direction", "counterpart_zone", "status", "description"}
)
REQUIRED_DEPENDENCY_KEYS = frozenset({"on_repo", "reason"})
REQUIRED_ROLLUP_FALSE_FLAGS = (
    "confirmatory_claim_allowed",
    "agronomic_or_field_efficacy_established",
    "substitutes_for_environmental_control",
    "guide_design_or_protocol_provided",
    "risk_of_bias_score_emitted",
    "causal_effect_estimated",
    "functional_rescue_inferred",
)
HEX64_RE = re.compile(r"^[0-9a-f]{64}$")
EXTENSION_SERVICE_RE = re.compile(r"^x_[a-z0-9]+(?:_[a-z0-9]+)*$")


def _is_nonempty_str(value):
    return isinstance(value, str) and bool(value.strip())


def _is_nonneg_int(value):
    return type(value) is int and value >= 0


def _is_valid_number(value):
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
        and value >= 0
    )


def _check_safe_output_path(path):
    target = Path(path)
    if target.is_symlink():
        raise ValueError(f"Refusing to write through symlink: {target}")
    for parent in target.parents:
        if parent.is_symlink():
            raise ValueError(f"Refusing to write under symlink parent: {parent}")


def load_settlement_scenario(scenario_path):
    """Strictly load and validate a settlement-scenario/1 JSON document and its raw SHA-256."""
    document, digest = load(scenario_path)
    if document.get("schema") != SCENARIO_SCHEMA:
        raise ValueError(f"Scenario schema must be '{SCENARIO_SCHEMA}'")
    if not _is_nonempty_str(document.get("scenario_id")):
        raise ValueError("Scenario scenario_id must be a nonempty string")
    if document.get("synthetic") is not True:
        raise ValueError("Scenario synthetic flag must be boolean true")
    sites = document.get("sites")
    if not isinstance(sites, list) or not sites or not all(_is_nonempty_str(s) for s in sites):
        raise ValueError("Scenario sites must be a nonempty list of strings")
    if document.get("default_site") not in sites:
        raise ValueError("Scenario default_site must appear in sites")
    resources = document.get("resources")
    if not isinstance(resources, list) or len(set(resources)) != len(resources):
        raise ValueError("Scenario resources must be a duplicate-free list")
    missing_resources = [res for res in CANONICAL_RESOURCES if res not in resources]
    if missing_resources:
        raise ValueError(f"Scenario missing canonical resources: {', '.join(missing_resources)}")
    zones = document.get("zones")
    if not isinstance(zones, list) or not zones:
        raise ValueError("Scenario zones must be a nonempty list")
    zone_map = {}
    for zone in zones:
        if not isinstance(zone, dict) or not _is_nonempty_str(zone.get("zone_id")):
            raise ValueError("Every scenario zone must be an object with a nonempty zone_id")
        repos = zone.get("repos")
        if not isinstance(repos, list) or not repos or not all(_is_nonempty_str(r) for r in repos):
            raise ValueError(f"Scenario zone '{zone['zone_id']}' must list nonempty repos")
        zone_map[zone["zone_id"]] = list(repos)
    if ZONE_ID not in zone_map or REPO_NAME not in zone_map[ZONE_ID]:
        raise ValueError(f"Scenario must map zone '{ZONE_ID}' to repo '{REPO_NAME}'")
    services = document.get("services")
    if not isinstance(services, list) or not services:
        raise ValueError("Scenario services must be a nonempty list")
    service_ids = {
        svc["service_id"]
        for svc in services
        if isinstance(svc, dict) and _is_nonempty_str(svc.get("service_id"))
    }
    for required_service in ("crop_trait_evidence", "evidence_desk", "crew_training"):
        if required_service not in service_ids:
            raise ValueError(f"Scenario missing required canonical service '{required_service}'")
    return document, digest


def crop_trait_evidence_handoff(
    rollup,
    *,
    rollup_sha256,
    rollup_source_ref=DEFAULT_ROLLUP_SOURCE_REF,
):
    """Extract a verified crop-trait evidence handoff summary from a plant-agriculture rollup.

    Pulls plant-stage study counts, mutually exclusive count categories,
    linked author-correction identifiers, denominator-gap totals, and explicit
    non-deployment boundaries from a ``baseevidence-plant-agriculture-rollup/1``
    document without coercing undocumented denominators to zero.
    """
    if not isinstance(rollup, dict):
        raise ValueError("Plant-agriculture rollup must be a JSON object")
    if rollup.get("schema") != AGRICULTURE_ROLLUP_SCHEMA:
        raise ValueError(f"Rollup schema must be '{AGRICULTURE_ROLLUP_SCHEMA}'")
    if not isinstance(rollup_sha256, str) or not HEX64_RE.fullmatch(rollup_sha256):
        raise ValueError("rollup_sha256 must be a 64-character lowercase hex SHA-256")
    if not _is_nonempty_str(rollup_source_ref):
        raise ValueError("rollup_source_ref must be a nonempty string")

    if rollup.get("descriptive_only") is not True:
        raise ValueError("Plant-agriculture rollup must declare descriptive_only=true")
    for flag in REQUIRED_ROLLUP_FALSE_FLAGS:
        if rollup.get(flag) is not False:
            raise ValueError(f"Plant-agriculture rollup must declare {flag}=false")

    boundaries = {
        "descriptive_only": True,
        **{flag: False for flag in REQUIRED_ROLLUP_FALSE_FLAGS},
    }
    epistemic = rollup.get("epistemic_boundaries")
    if epistemic is not None:
        if not isinstance(epistemic, dict):
            raise ValueError("Rollup epistemic_boundaries must be an object or null")
        for flag in REQUIRED_ADDENDUM_BOUNDARIES:
            if epistemic.get(flag) is not False:
                raise ValueError(f"Rollup epistemic_boundaries must declare {flag}=false")
            boundaries[flag] = False

    inputs = rollup.get("inputs")
    if not isinstance(inputs, dict):
        raise ValueError("Rollup inputs must be an object")
    for key in ("outcomes_sha256", "studies_sha256"):
        digest = inputs.get(key)
        if not isinstance(digest, str) or not HEX64_RE.fullmatch(digest):
            raise ValueError(f"Rollup inputs.{key} must be a lowercase 64-hex SHA-256")
    if "plant_addendum_sha256" in inputs:
        addendum_digest = inputs["plant_addendum_sha256"]
        if not isinstance(addendum_digest, str) or not HEX64_RE.fullmatch(addendum_digest):
            raise ValueError("Rollup inputs.plant_addendum_sha256 must be a lowercase 64-hex SHA-256")

    totals = rollup.get("totals")
    if not isinstance(totals, dict):
        raise ValueError("Rollup totals must be an object")
    plant_studies = totals.get("plant_studies")
    plant_observations = totals.get("plant_observations")
    plant_study_ids = totals.get("plant_study_ids")
    if not _is_nonneg_int(plant_studies) or not _is_nonneg_int(plant_observations):
        raise ValueError("Rollup totals must carry non-negative integer study and observation counts")
    if not isinstance(plant_study_ids, list) or len(plant_study_ids) != plant_studies or not all(
        _is_nonempty_str(sid) for sid in plant_study_ids
    ):
        raise ValueError("Rollup totals.plant_study_ids must match plant_studies count")

    categories_raw = rollup.get("count_categories")
    if not isinstance(categories_raw, dict):
        raise ValueError("Rollup count_categories must be an object")
    evidence_categories = {}
    seen_obs_ids = set()
    category_total = 0
    for category in COUNT_CATEGORIES:
        block = categories_raw.get(category)
        if not isinstance(block, dict):
            raise ValueError(f"Rollup count_categories missing '{category}'")
        obs_count = block.get("observations")
        obs_ids = block.get("observation_ids")
        if not _is_nonneg_int(obs_count) or not isinstance(obs_ids, list) or len(obs_ids) != obs_count:
            raise ValueError(f"Rollup count_categories.{category} counts and IDs must agree")
        obs_set = set(obs_ids)
        if len(obs_set) != obs_count or (obs_set & seen_obs_ids):
            raise ValueError(f"Rollup count_categories.{category} has duplicate or overlapping IDs")
        seen_obs_ids |= obs_set
        category_total += obs_count
        evidence_categories[category] = {"observations": obs_count, "observation_ids": sorted(obs_ids)}
    if category_total != plant_observations:
        raise ValueError("Rollup count_categories counts must sum to plant_observations")

    addendum_entries = totals.get("addendum_entries")
    correction_links = totals.get("correction_links")
    undoc_gap_fields = totals.get("denominator_gap_count_fields_undocumented")
    for field_name, field_value in (
        ("addendum_entries", addendum_entries),
        ("correction_links", correction_links),
        ("denominator_gap_count_fields_undocumented", undoc_gap_fields),
    ):
        if field_value is not None and not _is_nonneg_int(field_value):
            raise ValueError(f"Rollup totals.{field_name} must be a non-negative integer or null")

    doc_gap_fields = None
    denominator_gaps = rollup.get("denominator_gaps")
    if denominator_gaps is not None:
        if not isinstance(denominator_gaps, dict) or not isinstance(denominator_gaps.get("totals"), dict):
            raise ValueError("Rollup denominator_gaps must include a totals object")
        doc_gap_fields = denominator_gaps["totals"].get("documented_count_fields")
        if not _is_nonneg_int(doc_gap_fields):
            raise ValueError("Rollup denominator_gaps.totals.documented_count_fields must be a non-negative integer")
        if denominator_gaps["totals"].get("undocumented_count_fields") != undoc_gap_fields:
            raise ValueError("Rollup denominator_gaps undocumented total disagrees with rollup totals")

    correction_pmids = []
    correction_studies = []
    correction_linkage = rollup.get("correction_linkage")
    if correction_linkage is not None:
        if not isinstance(correction_linkage, dict):
            raise ValueError("Rollup correction_linkage must be an object or null")
        correction_pmids = sorted(correction_linkage.get("correction_pmids", []))
        correction_studies = sorted(correction_linkage.get("plant_studies_with_correction_link", []))

    cross_repo_repos = []
    cross_repo = rollup.get("cross_repo_context")
    if cross_repo is not None:
        if not isinstance(cross_repo, list):
            raise ValueError("Rollup cross_repo_context must be a list or null")
        for item in cross_repo:
            if not isinstance(item, dict) or not _is_nonempty_str(item.get("repository")):
                raise ValueError("Rollup cross_repo_context entries require a nonempty repository name")
            if item.get("link_only") is not True or item.get("content_imported") is not False:
                raise ValueError("Rollup cross_repo_context must stay link_only=true and content_imported=false")
            cross_repo_repos.append(item["repository"])
        cross_repo_repos.sort()

    reported_n = evidence_categories["reported_count"]["observations"]
    missing_n = evidence_categories["missing_count"]["observations"]
    no_signal_n = evidence_categories["reported_no_signal"]["observations"]

    study_list_text = ", ".join(sorted(plant_study_ids))
    corr_noun = "identifier" if correction_links == 1 else "identifiers"
    addendum_clause = (
        f"{addendum_entries} plant-addendum entries, {correction_links} linked author-correction {corr_noun}"
        + (f" (PMID {', '.join(correction_pmids)})" if correction_pmids else "")
        + f", and {undoc_gap_fields} undocumented denominator-gap count fields"
        + (f" ({doc_gap_fields} documented)" if doc_gap_fields is not None else "")
        if addendum_entries is not None
        else "no plant addendum supplied (addendum-derived gap counts remain unknown/null)"
    )

    service_description = (
        f"Descriptive crop-trait base-editing evidence handoff from {rollup_source_ref} "
        f"(sha256={rollup_sha256}): {plant_studies} plant-stage studies ({study_list_text}), "
        f"{plant_observations} observations (reported_count={reported_n}, missing_count={missing_n}, "
        f"reported_no_signal={no_signal_n}), {addendum_clause}. "
        "Evidence-only boundary: descriptive_only=true, confirmatory_claim_allowed=false, "
        "agronomic_or_field_efficacy_established=false, substitutes_for_environmental_control=false, "
        "guide_design_or_protocol_provided=false."
    )

    input_provenance_parts = [f"{key}={inputs[key]}" for key in sorted(inputs)]
    provenance_gate = (
        f"Plant-agriculture evidence rollup provenance pinned to {rollup_source_ref} "
        f"(sha256={rollup_sha256}; {'; '.join(input_provenance_parts)}): "
        "descriptive_only=true, confirmatory_claim_allowed=false, "
        "agronomic_or_field_efficacy_established=false, substitutes_for_environmental_control=false, "
        "guide_design_or_protocol_provided=false."
    )

    gap_parts = [
        f"{missing_n}/{plant_observations} observations in missing_count "
        f"({reported_n} reported_count, {no_signal_n} reported_no_signal)",
    ]
    if undoc_gap_fields is not None:
        gap_parts.append(
            f"{undoc_gap_fields} undocumented addendum denominator-gap count fields (null, never coerced to zero)"
        )
    if epistemic is not None:
        corr_note = (
            f" (linked correction PMID {', '.join(correction_pmids)} unfetched)"
            if correction_pmids
            else ""
        )
        gap_parts.append(
            f"full_text_review_performed=false, correction_text_fetched_locally=false{corr_note}"
        )
    gap_gate = "Plant-stage evidence counts remain abstract-only and denominator-limited: " + ", ".join(gap_parts) + "."

    return {
        "schema": HANDOFF_SCHEMA,
        "status": "evidence_only_handoff_no_agronomic_or_field_deployment",
        "provenance": {
            "rollup_schema": AGRICULTURE_ROLLUP_SCHEMA,
            "rollup_source_ref": rollup_source_ref,
            "rollup_sha256": rollup_sha256,
            "inputs": {key: inputs[key] for key in sorted(inputs)},
        },
        "study_counts": {
            "plant_studies": plant_studies,
            "plant_study_ids": sorted(plant_study_ids),
            "plant_observations": plant_observations,
            "addendum_entries": addendum_entries,
            "correction_links": correction_links,
            "correction_pmids": correction_pmids,
            "plant_studies_with_correction_link": correction_studies,
            "denominator_gap_count_fields_documented": doc_gap_fields,
            "denominator_gap_count_fields_undocumented": undoc_gap_fields,
        },
        "evidence_categories": {
            **evidence_categories,
            "missing_denominators_coerced_to_zero": False,
        },
        "non_deployment_boundaries": dict(sorted(boundaries.items())),
        "cross_repo_repositories": cross_repo_repos,
        "service_description": service_description,
        "boundary_gates": [provenance_gate, gap_gate],
    }


def _not_assessed_resources(rollup_source_ref):
    """Declare all 9 canonical resources honestly as not_assessed (null) with evidence-desk rationales."""
    specs = (
        (
            "electricity_kwh_per_day",
            "Literature evidence-auditing CLI only; no wet-lab bench, sequencing instrument, or workstation electrical load is modeled in base-editing-evidence (never imputed).",
            rollup_source_ref,
        ),
        (
            "water_l_per_day",
            "Catalog audit only (substitutes_for_environmental_control=false); no irrigation, tissue-culture, or wet-lab water demand is modeled here (never imputed).",
            rollup_source_ref,
        ),
        (
            "floor_area_m2",
            "Software-only evidence desk; no physical laboratory, growth-room, or archive floor area is modeled in this repository (never imputed).",
            "README.md",
        ),
        (
            "crew_hours_per_day",
            "This repository audits 23 study cards, 54 observations, and 20 receipts structurally without a daily curation-hours or time-motion model; daily crew hours stay not_assessed rather than imputed.",
            "examples/coverage-audit/report.json",
        ),
        (
            "robot_hours_per_day",
            "Evidence desk runs read-only software audits and does not allocate or schedule humanoid robot labor hours (never imputed).",
            "README.md",
        ),
        (
            "drone_flight_minutes_per_day",
            "Evidence desk models no aerial survey or field-plot drone flight time; plant records stay abstract-only literature metadata (never imputed).",
            "data/plant_addendum.json",
        ),
        (
            "oxygen_kg_per_day",
            "No crew occupancy or growth-chamber gas-exchange rate is modeled in base-editing-evidence; oxygen demand and release stay unassessed (never imputed).",
            rollup_source_ref,
        ),
        (
            "consumables_kg_per_day",
            "No guide RNAs, reagents, transformation media, or physical wet-lab consumables are designed or budgeted (guide_design_or_protocol_provided=false); consumables mass stays not_assessed.",
            "data/plant_addendum.json",
        ),
        (
            "food_kcal_per_day",
            "Plant base-editing records are abstract-only molecular/method evidence (agronomic_or_field_efficacy_established=false) and model neither dietary demand nor caloric food supply; food production stays in the separate farm zone and is never imputed from sequence-conversion records.",
            rollup_source_ref,
        ),
    )
    return [
        {
            "resource": resource,
            "direction": "demand",
            "value": None,
            "status": "not_assessed",
            "basis": basis,
            "source_ref": source_ref,
        }
        for resource, basis, source_ref in specs
    ]


def validate_settlement_contribution(contribution, scenario, expected_scenario_sha256):
    """Validate a settlement-contribution/1 object against its loaded settlement-scenario/1."""
    errors = []
    if not isinstance(contribution, dict):
        return ["contribution root must be a JSON object"]

    keys = set(contribution.keys())
    missing = sorted(REQUIRED_CONTRIBUTION_KEYS - keys)
    extra = sorted(keys - REQUIRED_CONTRIBUTION_KEYS)
    if missing:
        errors.append(f"missing required top-level keys: {', '.join(missing)}")
    if extra:
        errors.append(f"unexpected top-level keys: {', '.join(extra)}")

    if contribution.get("schema") != CONTRIBUTION_SCHEMA:
        errors.append(f"schema must be '{CONTRIBUTION_SCHEMA}'")
    if contribution.get("scenario_id") != scenario["scenario_id"]:
        errors.append(f"scenario_id must match '{scenario['scenario_id']}'")
    if contribution.get("scenario_sha256") != expected_scenario_sha256:
        errors.append("scenario_sha256 does not match loaded scenario bytes")
    if contribution.get("synthetic") is not True:
        errors.append("synthetic must be boolean true")

    zone_map = {z["zone_id"]: set(z["repos"]) for z in scenario["zones"]}
    zone_id = contribution.get("zone_id")
    repo = contribution.get("repo")
    if zone_id not in zone_map:
        errors.append(f"zone_id {zone_id!r} is not declared in scenario.zones")
    elif repo not in zone_map[zone_id]:
        errors.append(f"repo {repo!r} is not listed under zone {zone_id!r}")
    if contribution.get("site") not in scenario["sites"]:
        errors.append(f"site {contribution.get('site')!r} is not in scenario.sites")
    if not _is_nonempty_str(contribution.get("generated_by")):
        errors.append("generated_by must be a nonempty string")

    canonical_resources = set(scenario["resources"])
    resources = contribution.get("resources")
    seen_resources = set()
    seen_pairs = set()
    if not isinstance(resources, list):
        errors.append("resources must be a list")
    else:
        for idx, entry in enumerate(resources):
            if not isinstance(entry, dict) or set(entry.keys()) != REQUIRED_RESOURCE_KEYS:
                errors.append(f"resources[{idx}] must have exact keys {sorted(REQUIRED_RESOURCE_KEYS)}")
                continue
            res = entry["resource"]
            direction = entry["direction"]
            status = entry["status"]
            value = entry["value"]
            if res not in canonical_resources:
                errors.append(f"resources[{idx}].resource {res!r} not in scenario.resources")
            else:
                seen_resources.add(res)
            if direction not in VALID_DIRECTIONS:
                errors.append(f"resources[{idx}].direction must be 'demand' or 'supply'")
            else:
                pair = (res, direction)
                if pair in seen_pairs:
                    errors.append(f"resources[{idx}] duplicates {pair}")
                seen_pairs.add(pair)
            if status not in VALID_RESOURCE_STATUSES:
                errors.append(f"resources[{idx}].status invalid: {status!r}")
            elif status == "not_assessed":
                if value is not None:
                    errors.append(f"resources[{idx}].value must be null when status is 'not_assessed'")
            elif not _is_valid_number(value):
                errors.append(f"resources[{idx}].value must be a finite non-negative number")
            if not _is_nonempty_str(entry["basis"]):
                errors.append(f"resources[{idx}].basis must be nonempty")
            if not _is_nonempty_str(entry["source_ref"]):
                errors.append(f"resources[{idx}].source_ref must be nonempty")
        missing_res = [r for r in scenario["resources"] if r not in seen_resources]
        if missing_res:
            errors.append(f"resources missing canonical entries: {', '.join(missing_res)}")

    canonical_services = {s["service_id"] for s in scenario["services"]}
    services = contribution.get("services")
    seen_svcs = set()
    if not isinstance(services, list):
        errors.append("services must be a list")
    else:
        for idx, entry in enumerate(services):
            if not isinstance(entry, dict) or set(entry.keys()) != REQUIRED_SERVICE_KEYS:
                errors.append(f"services[{idx}] must have exact keys {sorted(REQUIRED_SERVICE_KEYS)}")
                continue
            sid = entry["service_id"]
            if not isinstance(sid, str) or (sid not in canonical_services and not EXTENSION_SERVICE_RE.match(sid)):
                errors.append(f"services[{idx}].service_id {sid!r} is invalid")
            if entry["direction"] not in VALID_SERVICE_DIRECTIONS:
                errors.append(f"services[{idx}].direction must be 'provides' or 'needs'")
            czone = entry["counterpart_zone"]
            if czone is not None and czone not in zone_map:
                errors.append(f"services[{idx}].counterpart_zone {czone!r} is not a declared zone_id")
            if entry["status"] not in VALID_SERVICE_STATUSES:
                errors.append(f"services[{idx}].status {entry['status']!r} is invalid")
            if not _is_nonempty_str(entry["description"]):
                errors.append(f"services[{idx}].description must be nonempty")
            key = (sid, entry["direction"], czone)
            if key in seen_svcs:
                errors.append(f"services[{idx}] duplicates {key}")
            seen_svcs.add(key)

    dependencies = contribution.get("dependencies")
    seen_deps = set()
    if not isinstance(dependencies, list):
        errors.append("dependencies must be a list")
    else:
        for idx, entry in enumerate(dependencies):
            if not isinstance(entry, dict) or set(entry.keys()) != REQUIRED_DEPENDENCY_KEYS:
                errors.append(f"dependencies[{idx}] must have exact keys {sorted(REQUIRED_DEPENDENCY_KEYS)}")
                continue
            if not _is_nonempty_str(entry["on_repo"]) or not _is_nonempty_str(entry["reason"]):
                errors.append(f"dependencies[{idx}] requires nonempty on_repo and reason")
            pair = (entry["on_repo"], entry["reason"])
            if pair in seen_deps:
                errors.append(f"dependencies[{idx}] duplicates {pair}")
            seen_deps.add(pair)

    gates = contribution.get("gates")
    if not isinstance(gates, list) or not all(_is_nonempty_str(g) for g in gates):
        errors.append("gates must be a list of nonempty strings")
    elif len(set(gates)) != len(gates):
        errors.append("gates must not contain duplicates")

    return errors


def build_settlement_contribution(
    scenario_path,
    *,
    outcomes_path=None,
    studies_path=None,
    plant_addendum_path=None,
    rollup_report_path=None,
    rollup_source_ref=DEFAULT_ROLLUP_SOURCE_REF,
    site=None,
    generated_by=DEFAULT_GENERATED_BY,
):
    """Build a validated settlement-contribution/1 document for base-editing-evidence.

    Grounds the ``crop_trait_evidence`` service description and boundary gates
    in ``crop_trait_evidence_handoff(...)``. When both raw catalogs and
    ``rollup_report_path`` are supplied, verifies byte-for-byte agreement with
    the pinned ``examples/plant-agriculture-rollup/report.json`` snapshot.
    """
    scenario, scenario_sha256 = load_settlement_scenario(scenario_path)
    selected_site = scenario["default_site"] if site is None else site
    if selected_site not in scenario["sites"]:
        raise ValueError(f"Unknown settlement site '{selected_site}'; expected one of {scenario['sites']}")

    if outcomes_path is not None and studies_path is not None:
        rollup = build_agriculture_rollup(
            outcomes_path,
            studies_path,
            plant_addendum_path=plant_addendum_path,
        )
        encoded_rollup = encode_agriculture_rollup(rollup)
        rollup_sha256 = hashlib.sha256(encoded_rollup).hexdigest()
        if rollup_report_path is not None:
            snapshot_path = Path(rollup_report_path)
            _, snapshot_sha256 = load(snapshot_path)
            if snapshot_path.read_bytes() != encoded_rollup:
                raise ValueError(
                    "Committed plant-agriculture rollup snapshot does not match freshly computed catalog rollup "
                    f"(snapshot sha256={snapshot_sha256}, computed sha256={rollup_sha256})"
                )
    elif outcomes_path is None and studies_path is None and rollup_report_path is not None:
        rollup, rollup_sha256 = load(rollup_report_path)
    else:
        raise ValueError("Provide both outcomes_path and studies_path, or provide rollup_report_path alone")

    handoff = crop_trait_evidence_handoff(
        rollup,
        rollup_sha256=rollup_sha256,
        rollup_source_ref=rollup_source_ref,
    )

    correction_pmids = handoff["study_counts"]["correction_pmids"]
    pmid_note = f" (including PMID {', '.join(correction_pmids)})" if correction_pmids else ""

    contribution = {
        "schema": CONTRIBUTION_SCHEMA,
        "scenario_id": scenario["scenario_id"],
        "scenario_sha256": scenario_sha256,
        "repo": REPO_NAME,
        "zone_id": ZONE_ID,
        "site": selected_site,
        "synthetic": True,
        "resources": _not_assessed_resources(rollup_source_ref),
        "services": [
            {
                "service_id": "crop_trait_evidence",
                "direction": "provides",
                "counterpart_zone": "farm",
                "status": "evidence_only",
                "description": handoff["service_description"],
            },
            {
                "service_id": "evidence_desk",
                "direction": "needs",
                "counterpart_zone": "medical-research",
                "status": "evidence_only",
                "description": (
                    "Needs cross-study Research Desk catalog indexing, SHA-256 byte-custody "
                    "verification, and availability-status separation via export-desk-receipt "
                    "(baseevidence-desk-receipt/1) and pinned rollup snapshots; link-only "
                    "custody without importing external clinical or rejuvenation claims."
                ),
            },
            {
                "service_id": "crew_training",
                "direction": "needs",
                "counterpart_zone": "training-center",
                "status": "planned",
                "description": (
                    "Planned evidence-scope literacy modules separating classical ABE/CBE "
                    "conversion chemistry, nested cell-count denominators, missing catalog rows "
                    f"vs. source-reported no-signal findings, and linked correction identifiers{pmid_note}; "
                    "no guide design or wet-lab protocol training."
                ),
            },
        ],
        "dependencies": [
            {
                "on_repo": "habitat-resource-sandbox",
                "reason": (
                    f"Provides the canonical settlement-scenario/1 contract (sha256={scenario_sha256}) "
                    "and cross-zone balance ledger; habitat resource modeling stays separate "
                    "(separate_habitat_resource_domain)."
                ),
            },
            {
                "on_repo": "regen-workbench",
                "reason": (
                    "Hosts the medical-research Research Desk (evidence_desk) for cross-study "
                    "SHA-256 receipt custody and read-only card vendoring; no external scores "
                    "or clinical claims are imported."
                ),
            },
            {
                "on_repo": "rural-florida-agriculture",
                "reason": (
                    "Downstream farm consumer of link-only crop_trait_evidence boundary rollups; "
                    "crop energy, water, and environmental-control models remain separate "
                    "(separate_environmental_control_domain)."
                ),
            },
            {
                "on_repo": "uniStemCourseSimulators",
                "reason": (
                    "Planned crew_training counterpart tracking shared citation identifiers"
                    f"{pmid_note} as link-only references; no course text or rubrics are imported."
                ),
            },
        ],
        "gates": [
            "Owner review and approval of synthetic settlement-001 contribution pending; AI-assisted personal hobby and learning artifact only.",
            "BG-001..015 remain UNRESOLVED (human authority required); sustainability remains not_assessed across all sites.",
            "No clinical, biological, therapeutic, agronomic, or agricultural field-deployment readiness is claimed; no guide design, transformation protocol, or dosing instruction is provided.",
            *handoff["boundary_gates"],
            "All 9 canonical settlement physical and labor resources remain honestly not_assessed (null) in gene-editing-evidence because base-editing-evidence is a software evidence-auditing desk without physical wet-lab or labor-hour models.",
        ],
        "generated_by": generated_by,
    }

    errors = validate_settlement_contribution(contribution, scenario, scenario_sha256)
    if errors:
        raise ValueError("Built settlement contribution failed validation: " + "; ".join(errors))
    return contribution


def encode_settlement_contribution(contribution):
    """Encode a settlement contribution as canonical UTF-8 LF JSON bytes with sorted keys."""
    return (
        json.dumps(contribution, indent=2, sort_keys=True, ensure_ascii=False, allow_nan=False)
        + "\n"
    ).encode("utf-8")


def write_settlement_contribution(contribution, out_path):
    """Write canonical settlement contribution bytes append-only without following symlinks."""
    target = Path(out_path)
    _check_safe_output_path(target)
    if target.exists():
        raise ValueError(f"Output path already exists; settlement exports are append-only: {target}")
    encoded = encode_settlement_contribution(contribution)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(encoded)
    return encoded
