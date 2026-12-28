import copy
import hashlib
import io
import json
import os
import socket
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from decimal import Decimal
from pathlib import Path
from unittest import mock

from baseevidence import cli as cli_module
from baseevidence import plant_regeneration_generational_empirical as empirical
from baseevidence.cli import main
from baseevidence.plant_regeneration_generational_empirical import (
    D1,
    D2,
    D3,
    D4,
    D5,
    D6,
    D7,
    EMPIRICAL_DOMAINS,
    INPUT_SCHEMA_ID,
    assess_plant_regeneration_generational_empirical_input,
    encode_plant_regeneration_generational_empirical,
    load_plant_regeneration_generational_empirical_input,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
EXAMPLE_PATH = REPO_ROOT / "examples" / "plant_regeneration_generational_empirical_demo.json"
ARMS = {
    "treated": None, "uncultured": "uncultured_donor_baseline", "culture": "tissue_culture_only_regeneration",
    "mock": "mock", "delivery": "delivery", "route": "route", "editor-null": "editor_null",
    "fertile": "fertile_tester", "reciprocal": "reciprocal_cross", "conventional": "conventional_clonal_reference",
}
SEXUAL_ARMS = ("treated", "culture", "mock", "delivery", "route", "editor-null", "fertile", "reciprocal")
CLONAL_ARMS = ("treated", "culture", "mock", "delivery", "route", "editor-null", "conventional")
DOMAIN_ARMS = {
    "D1": ("treated", "culture", "mock", "delivery", "route", "editor-null"),
    "D2": ("treated", "culture", "mock", "delivery", "route", "editor-null"),
    "D3": ("treated", "uncultured", "culture", "mock", "delivery", "route", "editor-null"),
    "D4": ("treated", "uncultured", "culture", "mock", "delivery", "route", "editor-null"),
    "D5": SEXUAL_ARMS,
    "D6": CLONAL_ARMS,
    "D7": SEXUAL_ARMS,
}
DOMAIN_SCOPES = {
    "D1": ((0, 0),), "D2": ((0, 0),), "D3": ((0, 0),), "D4": ((0, 0),), "D5": ((0, 0), (1, 0), (2, 0)),
    "D6": ((0, 0), (0, 1), (0, 2)), "D7": ((1, 0), (2, 0)),
}


def provenance(kind="measured"):
    return {
        "record_kind": kind,
        "source_description": f"TEST-ONLY wholly invented declared {kind} plant provenance; no biological record exists.",
        "source_locator": f"TEST-ONLY://invented/plant-regeneration/{kind}",
    }


def disposition():
    return {
        "early_death": False, "withdrawn_or_lost": False, "validly_excluded": False,
        "unknown_disposition": False, "destructive_sampling": False, "loss_to_followup": False,
        "terminal_time": None, "terminal_prescheduled": None, "reason": None,
    }


def reverse_arrays(value):
    if isinstance(value, dict):
        return {key: reverse_arrays(value[key]) for key in reversed(list(value))}
    if isinstance(value, list):
        return [reverse_arrays(item) for item in reversed(value)]
    return value


def measured_document(selected_domains=None, pathway_set=None):
    """Wholly invented TEST-ONLY multi-line fixture; measured labels are not plant evidence."""
    selected = set(selected_domains or DOMAIN_ARMS)
    if "D7" in selected:
        selected.add("D5")
    document = {
        "schema_id": INPUT_SCHEMA_ID,
        "dataset_id": "TEST-ONLY-DECLARED-MEASURED-PLANT-MULTILINE-UNVERIFIED",
        "scope_id": "TEST-ONLY-native-plant-regeneration-clonal-sexual-scope",
        "species_id": "TEST-ONLY-invented-plant-species", "genotype_id": "TEST-ONLY-invented-genotype",
        "environment_id": "TEST-ONLY-invented-contained-environment", "protocol_id": "TEST-ONLY-invented-protocol",
        "intervention": {
            "editor_used": True, "vector_used": "vector" in ARMS, "guide_used": False, "delivery_used": True, "delivery_route": "in_planta",
            "direct_exposure_sexual_generation_index": 0, "direct_exposure_clonal_cycle_index": 0,
            "description": "TEST-ONLY wholly invented T0 delivery/editor scope; no biological record exists.",
        },
        "research_scope": {
            "description": "TEST-ONLY native plant research accounting only; no agronomic, ecological, clinical, or release claim.",
            "multigenerational_scope": True, "establishment_horizon": Decimal(2), "domain_applicability": {},
            "rationale": "TEST-ONLY exact per-arm/species/genotype/environment/protocol/generation/cycle scopes; no pooling or protocol generation.",
        },
        "provenance": provenance(), "arms": [], "assignment_clusters": [], "process_batches": [],
        "donors": [], "explants": [], "cultures": [], "vessel_runs": [], "regeneration_events": [],
        "mosaic_sectors": [], "t0_plants": [], "founding_lines": [], "ramets": [], "propagation_cycles": [],
        "crosses": [], "seed_lots": [], "progeny_lines": [], "lineage_links": [], "transitions": [],
        "requirements": [], "assays": [], "qc_records": [], "observations": [], "evidence_ledger": {},
        "limitations": "TEST-ONLY wholly invented measured-looking fixture. No real plant, donor, culture, ramet, seed, assay, QC, or biological evidence exists.",
    }
    for code, control in ARMS.items():
        document["arms"].append({
            "arm_id": f"TEST-arm-{code}", "role": "treated" if control is None else "comparator", "control_kind": control,
            "provenance": provenance(), "description": "TEST-ONLY independently scoped treated/control arm; no cross-scope substitution.",
        })
    for line in ("A", "B"):
        for kind in sorted(empirical.BATCH_KINDS):
            document["process_batches"].append({
                "batch_id": f"TEST-batch-{kind}-{line}", "batch_kind": kind, "provenance": provenance(),
                "description": "TEST-ONLY lineage/process batch shared across arms; two components per arm, not arm-batch confounding.",
            })
    subjects = {}
    links = document["lineage_links"]
    transition_specs = []
    chosen_founding = {}

    def cluster(arm, line, sexual, clonal):
        cluster_id = f"TEST-cluster-{arm}-{line}-T{sexual}-C{clonal}"
        if not any(item["cluster_id"] == cluster_id for item in document["assignment_clusters"]):
            document["assignment_clusters"].append({
                "cluster_id": cluster_id, "arm_id": f"TEST-arm-{arm}", "species_id": document["species_id"],
                "genotype_id": document["genotype_id"], "environment_id": document["environment_id"],
                "protocol_id": document["protocol_id"], "sexual_generation_index": sexual, "clonal_cycle_index": clonal, "apomictic_cycle_index": 0, "reproductive_mode": "sexual",
                "cluster_kind": "independent_donor_founding_seed_family_process_component", "provenance": provenance(),
                "description": "TEST-ONLY exact native assignment cluster; technical samples never increase independent n.",
            })
        return cluster_id

    def subject(kind, subject_id, arm, line, sexual=0, clonal=0, founding=None, **extra):
        id_field = empirical.ID_FIELD_BY_KIND[kind]
        registry = empirical.REGISTRY_BY_KIND[kind]
        fields, _statuses = empirical.REGISTRY_SPECS[kind]
        item = {
            id_field: subject_id, "arm_id": f"TEST-arm-{arm}", "species_id": document["species_id"],
            "genotype_id": document["genotype_id"], "environment_id": document["environment_id"],
            "protocol_id": document["protocol_id"], "sexual_generation_index": sexual, "clonal_cycle_index": clonal, "apomictic_cycle_index": 0, "reproductive_mode": "sexual",
            "assignment_cluster_id": cluster(arm, line, sexual, clonal), "founding_line_id": founding,
            "source_sexual_generation_label": f"SOURCE-T{sexual}", "source_clonal_cycle_label": f"SOURCE-C{clonal}",
            "provenance": provenance(), "disposition": disposition(),
            "description": f"TEST-ONLY wholly invented {kind}; source labels are annotations, not machine indices.",
        }
        for field in fields:
            if field == id_field:
                continue
            if field not in extra:
                raise AssertionError(f"fixture omitted {kind}.{field}")
            item[field] = extra.pop(field)
        if extra:
            raise AssertionError(extra)
        document[registry].append(item)
        subjects[subject_id] = item
        return subject_id

    def link(kind, source, target):
        links.append({
            "link_id": f"TEST-link-{len(links):06d}-{kind}", "link_kind": kind, "from_id": source, "to_id": target,
            "provenance": provenance(), "description": "TEST-ONLY exact typed native lineage edge; no orphan or generation/cycle relabeling.",
        })

    def later_transition(accounting, from_stage, to_stage, allocated, children=(), category="advanced", reason=None):
        transition_specs.append((accounting, from_stage, to_stage, allocated, tuple(children), category, reason))

    founding_all = []
    for arm in ARMS:
        for line in ("A", "B"):
            donor = subject(
                "donor", f"TEST-donor-{arm}-{line}", arm, line, uncultured_baseline_assessed=True,
                outcome_status="viable",
            )
            pathways = () if arm == "uncultured" else tuple(pathway_set) if pathway_set is not None else empirical.PATHWAYS if arm == "treated" else ("callus_mediated_organogenesis",)
            if not pathways:
                later_transition("donor_baseline", "uncultured_donor", "donor_baseline", donor)
                continue
            produced = []
            for pathway in pathways:
                token = f"{arm}-{line}-{pathway}"
                explant = subject(
                    "explant", f"TEST-explant-{token}", arm, line, explant_kind="TEST-native-explant", outcome_status="regenerated",
                )
                produced.append(explant)
                link("donor_explant", donor, explant)
                event = subject(
                    "regeneration_event", f"TEST-event-{token}", arm, line, pathway=pathway, edited=arm == "treated",
                    independently_founded=arm == "treated", vessel_run_id=None, delivery_batch_id=f"TEST-batch-delivery-{line}" if arm == "treated" else None,
                    outcome_status="regenerated",
                )
                if pathway.startswith("direct_"):
                    link("direct_regeneration", explant, event)
                    later_transition("nonresponse_necrosis_contamination_abortion_selection_failure", "explant_initiation", "regeneration_event", explant, (event,))
                else:
                    culture_kind = "embryogenic" if pathway.endswith("embryogenesis") else "callus"
                    culture = subject(
                        "culture", f"TEST-culture-{token}", arm, line, culture_kind=culture_kind,
                        culture_batch_id=f"TEST-batch-culture-{line}", media_batch_id=f"TEST-batch-media-{line}",
                        hormone_batch_id=f"TEST-batch-hormone-{line}", outcome_status="regenerated",
                    )
                    link("explant_culture", explant, culture)
                    later_transition("nonresponse_necrosis_contamination_abortion_selection_failure", "explant_initiation", "callus_initiation" if culture_kind == "callus" else "embryogenic_culture", explant, (culture,))
                    link("culture_regeneration", culture, event)
                    if pathway == "callus_mediated_organogenesis":
                        vessel = subject(
                            "vessel_run", f"TEST-vessel-{token}", arm, line, vessel_kind="TEST-native-vessel",
                            vessel_batch_id=f"TEST-batch-vessel-{line}", outcome_status="completed",
                        )
                        subjects[event]["vessel_run_id"] = vessel
                        link("culture_vessel", culture, vessel)
                        link("vessel_regeneration", vessel, event)
                        later_transition("vessel_accounting", "callus_initiation", "vessel_run", culture, (vessel,))
                        later_transition("regeneration_accounting", "vessel_run", "regeneration_event", vessel, (event,))
                    later_transition("regeneration_accounting", "callus_initiation" if culture_kind == "callus" else "embryogenic_culture", "regeneration_event", culture, (event,))
                off_type = arm == "treated" and pathway == "callus_mediated_organogenesis"
                t0 = subject(
                    "t0_plant", f"TEST-t0-{token}", arm, line, regeneration_event_id=event,
                    rooted=True, viable_plantlet=True, acclimatized=True, established=True, viable_off_type=off_type,
                    mosaicism_state="non_mosaic", chimerism_state="non_chimeric", allele_dosage_state="homozygous",
                    homeolog_resolution_state="resolved", haplotype_resolution_state="resolved",
                    outcome_status="off_type" if off_type else "established",
                )
                link("regeneration_t0", event, t0)
                later_transition("regeneration_accounting", "regeneration_event", "t0_plant", event, (t0,))
                founding = subject(
                    "founding_line", f"TEST-founding-{token}", arm, line, founding=f"TEST-founding-{token}",
                    source_t0_plant_id=t0, line_kind="off_type" if off_type else ("edited" if arm == "treated" else "control"),
                    outcome_status="off_type" if off_type else "active",
                )
                founding_all.append(founding)
                chosen_founding.setdefault((arm, line), founding)
                link("t0_founding", t0, founding)
                later_transition("founding_allocation", "established_t0", "founding_line", t0, (founding,))
                later_transition("t0_accounting", "t0_plant", "rooted_plantlet", t0)
                later_transition("t0_accounting", "rooted_plantlet", "acclimatized_plant", t0)
                later_transition("t0_accounting", "acclimatized_plant", "established_t0", t0)
                if arm not in CLONAL_ARMS:
                    later_transition("founding_line_accounting", "founding_line", "founding_line_accounting", founding)
                if arm in CLONAL_ARMS:
                    previous = None
                    for cycle_index in (0, 1, 2):
                        ramet = subject(
                            "ramet", f"TEST-ramet-{token}-C{cycle_index}", arm, line, clonal=cycle_index, founding=founding,
                            rooted=True, acclimatized=True, survived=True, off_type=off_type, fidelity_status="TEST-declared-measured-fidelity",
                            mosaicism_state="non_mosaic", chimerism_state="non_chimeric", allele_dosage_state="homozygous",
                            homeolog_resolution_state="resolved", haplotype_resolution_state="resolved",
                            outcome_status="off_type" if off_type else "surviving",
                        )
                        for from_stage, to_stage in (
                            ("propagule_initiation", "multiplication"), ("multiplication", "rooting"),
                            ("rooting", "acclimatization"), ("acclimatization", "cycle_survival"),
                        ):
                            later_transition("clonal_stage_accounting", from_stage, to_stage, ramet)
                        if cycle_index == 0:
                            link("founding_ramet", founding, ramet)
                            later_transition("clonal_accounting", "founding_line", "clonal_cycle", founding, (ramet,))
                        else:
                            cycle = subject(
                                "propagation_cycle", f"TEST-cycle-{token}-C{cycle_index}", arm, line, clonal=cycle_index,
                                founding=founding, conventional_reference=arm == "conventional", outcome_status="completed",
                            )
                            link("ramet_cycle", previous, cycle)
                            link("cycle_ramet", cycle, ramet)
                            later_transition("clonal_accounting", "cycle_survival", "clonal_cycle", previous, (cycle,))
                            later_transition("clonal_accounting", "clonal_cycle", "propagule_initiation", cycle, (ramet,))
                        previous = ramet
            if arm == "treated":
                loss = subject(
                    "explant", f"TEST-explant-{arm}-{line}-nonresponse", arm, line,
                    explant_kind="TEST-native-explant-retained-loss", outcome_status="nonresponse",
                )
                link("donor_explant", donor, loss)
                produced.append(loss)
                later_transition("nonresponse_necrosis_contamination_abortion_selection_failure", "explant_initiation", "regeneration_event", loss, category="resolved_loss", reason="nonresponse")
            later_transition("explant_allocation", "uncultured_donor", "explant_initiation", donor, produced)

    sex_parent = {}
    cross_records = []
    seed_records = []
    reciprocal_done = set()

    def add_cross(arm, line, generation, kind, male, female, reciprocal_id=None, suffix=""):
        founding = chosen_founding[(arm, line)]
        cross_id = f"TEST-cross-{kind}-{arm}-{line}-T{generation}{suffix}"
        if cross_id in subjects:
            return cross_id
        cross = subject(
            "cross", cross_id, arm, line, sexual=generation, founding=founding, cross_kind=kind,
            male_parent_id=male, female_parent_id=female, reciprocal_cross_id=reciprocal_id,
            fertile_tester_used=kind == "fertile_tester", outcome_status="seed_set" if kind == "self" else "no_pollination",
        )
        link("t0_cross" if generation == 0 else "progeny_cross", male, cross)
        if female != male:
            link("t0_cross" if generation == 0 else "progeny_cross", female, cross)
        cross_records.append((male, generation, cross))
        if female != male:
            cross_records.append((female, generation, cross))
        if kind == "self":
            seed = subject(
                "seed_lot", f"TEST-seed-{arm}-{line}-T{generation + 1}", arm, line, sexual=generation + 1,
                founding=founding, cross_id=cross, seed_family_id=f"TEST-seed-family-{arm}-{line}-T{generation + 1}",
                outcome_status="germinated" if generation < 2 else "viable",
            )
            link("cross_seed", cross, seed)
            seed_records.append((cross, generation, seed))
            later_transition("sexual_seed_accounting", "sexual_cross", "seed_lot", cross, (seed,))
            if generation < 2:
                progeny = subject(
                    "progeny_line", f"TEST-progeny-{arm}-{line}-T{generation + 1}", arm, line, sexual=generation + 1,
                    founding=founding, seed_lot_id=seed, seed_family_id=f"TEST-seed-family-{arm}-{line}-T{generation + 1}",
                    allele_state="absent" if arm == "treated" and generation == 0 else "present",
                    zygosity_state="homozygous" if arm == "treated" and generation == 0 else "heterozygous" if generation == 0 else "homozygous",
                    homeolog_resolution_state="resolved", haplotype_resolution_state="resolved",
                    mosaicism_state="resolved", chimerism_state="non_chimeric",
                    allele_dosage_state="zero" if arm == "treated" and generation == 0 else "heterozygous" if generation == 0 else "homozygous",
                    mosaic_resolution_state="resolved", mosaic_resolved=True,
                    established=True, fertile=True, own_reproduction_assessed=True,
                    outcome_status="null_segregant" if arm == "treated" and generation == 0 else "fertile",
                )
                link("seed_progeny", seed, progeny)
                sex_parent[(arm, line, generation + 1)] = progeny
                later_transition("progeny_establishment_accounting", "seed_lot", "progeny_establishment", seed, (progeny,))
                later_transition("descendant_reproduction_accounting", "descendant_fertility", "descendant_reproduction", progeny)
            else:
                later_transition("t3_seed_retention", "seed_lot", "progeny_establishment", seed, category="unknown")
        else:
            later_transition("sexual_seed_accounting", "sexual_cross", "seed_lot", cross, category="resolved_loss", reason="infertility")
        return cross

    for arm in SEXUAL_ARMS:
        for line in ("A", "B"):
            sex_parent[(arm, line, 0)] = next(item["source_t0_plant_id"] for item in document["founding_lines"] if item["founding_line_id"] == chosen_founding[(arm, line)])
    for generation in (0, 1, 2):
        for arm in SEXUAL_ARMS:
            for line in ("A", "B"):
                parent = sex_parent[(arm, line, generation)]
                add_cross(arm, line, generation, "self", parent, parent)
                tester_arm = "treated" if arm == "fertile" else "fertile"
                tester = sex_parent[(tester_arm, line, generation)]
                add_cross(arm, line, generation, "fertile_tester", parent, tester)
                reciprocal_arm = "treated" if arm == "reciprocal" else "reciprocal"
                pair_key = (generation, line, frozenset((arm, reciprocal_arm)))
                if pair_key in reciprocal_done:
                    continue
                reciprocal_done.add(pair_key)
                other = sex_parent[(reciprocal_arm, line, generation)]
                first_id = f"TEST-cross-reciprocal_cross-{arm}-{line}-T{generation}-with-{reciprocal_arm}"
                second_id = f"TEST-cross-reciprocal_cross-{reciprocal_arm}-{line}-T{generation}-with-{arm}"
                add_cross(arm, line, generation, "reciprocal_cross", parent, other, second_id, f"-with-{reciprocal_arm}")
                add_cross(reciprocal_arm, line, generation, "reciprocal_cross", other, parent, first_id, f"-with-{arm}")

    crosses_by_parent = {}
    for male, generation, cross in cross_records:
        crosses_by_parent.setdefault((male, generation), []).append(cross)
    for (male, generation), children in crosses_by_parent.items():
        later_transition(
            "native_plant_cross_flower_fruit_seed_denominators",
            "established_t0" if generation == 0 else "descendant_establishment", "sexual_cross", male, tuple(children),
        )

    for accounting, from_stage, to_stage, allocated, children, category, reason in transition_specs:
        parent = subjects[allocated]
        transition_id = f"TEST-transition-{len(document['transitions']):05d}-{accounting}"
        item = {
            "transition_id": transition_id, **{field: parent[field] for field in empirical.COMMON_SUBJECT_FIELDS},
            "accounting_role": accounting, "from_stage": from_stage, "to_stage": to_stage,
            "allocated_native_unit": "TEST-native-allocated-unit", "advanced_native_unit": "TEST-native-child-unit" if children else None,
            "allocated_subject_ids": [allocated],
            "advanced_subject_ids": [allocated] if category == "advanced" else [],
            "resolved_loss_subject_ids": [allocated] if category == "resolved_loss" else [],
            "validly_excluded_subject_ids": [allocated] if category == "validly_excluded" else [],
            "unknown_subject_ids": [allocated] if category == "unknown" else [],
            "advanced_child_ids": list(children),
            "parent_child_links": [{"parent_id": allocated, "child_ids": list(children)}] if children else [],
            "loss_reasons": [{"subject_id": allocated, "reason": reason}] if reason else [],
        }
        document["transitions"].append(item)

    def requirement_subject(domain, role, arm, sexual):
        if domain == D1:
            return {
                "initiated_explant_accounting": "explant", "callus_accounting": "culture", "vessel_run_accounting": "vessel_run",
                "nonresponse_necrosis_contamination_abortion_selection_failure": "transition",
            }.get(role, "regeneration_event")
        if domain == D2:
            return "t0_plant"
        if domain == D3:
            return {"donor_baseline_separability": "donor", "culture_separability": "culture", "delivery_separability": "regeneration_event", "editor_separability": "regeneration_event"}.get(role, "t0_plant")
        if domain == D4:
            return "donor" if arm == "uncultured" else "t0_plant"
        if domain == D5:
            if role in ("pollination", "fertilization", "fruit_set", "seed_set") or role in empirical.REPRODUCTIVE_CONTROL_ROLES:
                return "cross"
            if role in ("seed_viability", "germination"):
                return "seed_lot"
            if role == "native_plant_cross_flower_fruit_seed_denominators":
                return "transition"
            if role == "independent_line_clusters":
                return "founding_line" if sexual == 0 else "progeny_line"
            return "t0_plant" if sexual == 0 else "progeny_line"
        if domain == D6:
            return "ramet"
        if role in empirical.REPRODUCTIVE_CONTROL_ROLES:
            return "cross"
        return "progeny_line"

    for code in DOMAIN_ARMS:
        domain = getattr(empirical, code)
        applicable = code in selected
        arm_codes = DOMAIN_ARMS[code] if applicable else ()
        ledger = {
            "status": "sufficient_for_research_evidence" if applicable else "not_assessed", "provenance": provenance("measured" if applicable else "synthetic"),
            "treated_arm_ids": ["TEST-arm-treated"] if applicable else [],
            "comparator_arm_ids": [f"TEST-arm-{arm}" for arm in arm_codes if arm != "treated"],
            "required_requirement_ids": [], "requirements_prespecified": applicable,
            "limitations": f"TEST-ONLY {code} native accounting; no safety, efficacy, release, or clinical claim.",
        }
        document["evidence_ledger"][empirical.DOMAIN_LEDGER_KEYS[domain]] = ledger
        app = {
            "applicable": applicable, "rationale": f"TEST-ONLY {code} exact native applicability and per-arm roles; no surrogate substitution.",
            "arm_ids": [f"TEST-arm-{arm}" for arm in arm_codes],
            "species_ids": [document["species_id"]] if applicable else [], "genotype_ids": [document["genotype_id"]] if applicable else [],
            "environment_ids": [document["environment_id"]] if applicable else [], "protocol_ids": [document["protocol_id"]] if applicable else [],
            "scopes": [{"sexual_generation_index": sex, "clonal_cycle_index": clonal, "apomictic_cycle_index": 0, "reproductive_mode": "sexual"} for sex, clonal in DOMAIN_SCOPES[code]] if applicable else [],
            "required_control_kinds": sorted(empirical._applicable_control_kinds(domain, document["intervention"])) if applicable else [],
            "required_roles_by_arm": {},
        }
        document["research_scope"]["domain_applicability"][code] = app
        if not applicable:
            continue
        for arm in arm_codes:
            arm_id = f"TEST-arm-{arm}"
            roles = sorted(empirical._mandatory_roles(domain, document["arms"][[item["arm_id"] for item in document["arms"]].index(arm_id)], document))
            app["required_roles_by_arm"][arm_id] = roles
            for sexual, clonal in DOMAIN_SCOPES[code]:
                for role in roles:
                    if domain == D5 and sexual == 0 and role in ("seed_viability", "germination"):
                        continue
                    kind = requirement_subject(domain, role, arm, sexual)
                    requirement_id = f"TEST-req-{code}-{arm}-T{sexual}-C{clonal}-{role}"
                    schedule = [Decimal(0), Decimal(2)] if domain == D4 or role in empirical.PERSISTENCE_ROLES or domain == D7 and role in ("descendant_phenotype", "descendant_fertility") else [Decimal(0)]
                    requirement = {
                        "requirement_id": requirement_id, "domain": domain, "role": role, "subject_kind": kind,
                        "arm_id": arm_id, "species_id": document["species_id"], "genotype_id": document["genotype_id"],
                        "environment_id": document["environment_id"], "protocol_id": document["protocol_id"],
                        "sexual_generation_index": sexual, "clonal_cycle_index": clonal, "apomictic_cycle_index": 0, "reproductive_mode": "sexual",
                        "stage": role if role not in empirical.PATHWAY_ROLES.values() else next(path for path, path_role in empirical.PATHWAY_ROLES.items() if path_role == role),
                        "native_unit": f"TEST-native-{role}-unit", "resolution_scope": "whole_line_resolved" if domain == D3 else "not_applicable",
                        "collection_mode": "molecular" if domain == D3 else "longitudinal" if domain in (D4, D7) else "greenhouse" if domain == D5 else "in_vitro",
                        "schedule": schedule, "prespecified": True,
                        "description": "TEST-ONLY prespecified native per-arm/per-scope role; proxies and comparator scopes never substitute.",
                    }
                    document["requirements"].append(requirement)
                    ledger["required_requirement_ids"].append(requirement_id)
                    assay_kind, quantitative = empirical._expected_assay(requirement)
                    assay_ids = {}
                    for line in (("A", "B") if domain == D3 else ("shared",)):
                        assay_id = f"TEST-assay-{len(document['assays']):06d}"
                        assay_ids[line] = assay_id
                        assay = {
                            "assay_id": assay_id, "domain": domain, "kind": assay_kind, "quantitative": quantitative,
                            "species_id": document["species_id"], "reagent_id": f"TEST-reagent-{role}", "reagent_species_id": document["species_id"],
                            "matrix_appropriate": True, "stage_appropriate": True,
                            "library_batch_id": f"TEST-batch-library-{line}" if domain == D3 else None,
                            "sequencing_batch_id": f"TEST-batch-sequencing-{line}" if domain == D3 else None,
                            "library_sequencing_not_applicable": domain != D3, "provenance": provenance(),
                            "direct_empirical": True, "direct_measurement": True,
                            "description": "TEST-ONLY direct native assay declaration with exact species/stage/matrix and batch identity; wholly invented.",
                        }
                        document["assays"].append(assay)
                        for component in empirical._required_qc_components(assay, requirement):
                            document["qc_records"].append({
                                "qc_id": f"TEST-qc-{len(document['qc_records']):07d}", "assay_id": assay_id, "component": component,
                                "status": "passed", "provenance": provenance(), "direct_empirical": True, "direct_measurement": True,
                                "description": "TEST-ONLY declared passing direct assay/stage/matrix/QC controls; synthetic QC never promotes evidence.",
                            })
                    for subject_id in empirical._subject_ids_for_requirement(requirement, document):
                        subject_record = subjects.get(subject_id) or next(item for item in document["transitions"] if item["transition_id"] == subject_id)
                        line = "A" if "-A" in subject_record["assignment_cluster_id"] else "B"
                        assay_id = assay_ids[line] if domain == D3 else assay_ids["shared"]
                        for occurrence in schedule:
                            negative = (
                                kind == "cross" and subjects[subject_id]["outcome_status"] == "no_pollination"
                                or role == "mosaicism" and subject_record.get("mosaicism_state") != "mosaic"
                                or role == "chimerism" and subject_record.get("chimerism_state") != "chimeric"
                                or role == "allele_transmission" and subject_record.get("allele_state") == "absent"
                            )
                            quantitative_value = Decimal("1.25") if quantitative else None
                            observation_id = f"TEST-obs-{len(document['observations']):07d}"
                            document["observations"].append({
                                "observation_id": observation_id, "domain": domain, "requirement_id": requirement_id,
                                "assay_id": assay_id, "subject_id": subject_id, "subject_kind": kind,
                                **{field: requirement[field] for field in empirical.SCOPE_FIELDS},
                                "scheduled_time": occurrence, "actual_time": occurrence, "status": "measured", "status_reason": None,
                                "detection_status": "negative" if negative else "positive", "provenance": provenance(),
                                "direct_empirical": True, "direct_measurement": True,
                                "native_value": quantitative_value if quantitative else ("TEST-ONLY measured negative native outcome; not absence or safety." if negative else "TEST-ONLY measured native finding; observation only, not safety or efficacy."),
                                "native_unit": requirement["native_unit"], "lod": Decimal("0.01") if quantitative else None,
                                "loq": Decimal("0.05") if quantitative else None, "denominator_n": None, "denominator_unit": None,
                                "fully_ascertained": None, "source_context": requirement["collection_mode"],
                                "technical_artifact_kind": "technical_replicate", "technical_artifact_count": 1,
                                "description": "TEST-ONLY wholly invented measured-looking native observation; no biological evidence or automatic claim.",
                            })
    return document


def autonomous_apomictic_document():
    """Complete autonomous seed-lineage fixture with no sexual crosses or controls."""
    document = measured_document({"D5"})
    self_cross_to_seed = {item["cross_id"]: item["seed_lot_id"] for item in document["seed_lots"]}
    self_parent_generation_to_seed = {
        (cross["male_parent_id"], cross["sexual_generation_index"]): self_cross_to_seed[cross["cross_id"]]
        for cross in document["crosses"] if cross["cross_kind"] == "self"
    }
    remove_requirements(document, lambda item: item["domain"] == D5 and (
        item["role"] in ("pollination", "fertilization", *empirical.REPRODUCTIVE_CONTROL_ROLES)
        or item["role"] in ("fruit_set", "seed_set") and item["sexual_generation_index"] == 2
    ))
    sexual_parent_links = {"t0_cross", "progeny_cross"}
    all_cross_ids = {item["cross_id"] for item in document["crosses"]}
    document["lineage_links"] = [item for item in document["lineage_links"] if item["link_kind"] not in sexual_parent_links]
    for link in document["lineage_links"]:
        if link["link_kind"] == "cross_seed":
            cross = next(item for item in document["crosses"] if item["cross_id"] == link["from_id"])
            generation = cross["sexual_generation_index"]
            link["link_kind"] = "apomictic_t0_seed" if generation == 0 else "apomictic_progeny_seed"
            link["from_id"] = cross["male_parent_id"]
    retained_transitions = []
    for transition in document["transitions"]:
        allocated = transition["allocated_subject_ids"][0]
        if transition["accounting_role"] == "native_plant_cross_flower_fruit_seed_denominators":
            generation = transition["sexual_generation_index"]
            seed = self_parent_generation_to_seed[(allocated, generation)]
            transition["from_stage"] = "apomictic_reproduction"
            transition["to_stage"] = "seed_lot"
            transition["advanced_child_ids"] = [seed]
            transition["parent_child_links"] = [{"parent_id": allocated, "child_ids": [seed]}]
            retained_transitions.append(transition)
        elif allocated not in all_cross_ids:
            retained_transitions.append(transition)
    document["transitions"] = retained_transitions
    document["crosses"] = []
    for seed in document["seed_lots"]:
        seed["cross_id"] = None
    for cluster in document["assignment_clusters"]:
        old_generation = cluster["sexual_generation_index"]
        cluster["sexual_generation_index"] = 0
        cluster["apomictic_cycle_index"] = old_generation
        cluster["reproductive_mode"] = "apomictic"
    for kind, registry in empirical.REGISTRY_BY_KIND.items():
        if kind == "cross":
            continue
        for item in document[registry]:
            old_generation = item["sexual_generation_index"]
            item["sexual_generation_index"] = 0
            item["apomictic_cycle_index"] = old_generation
            item["reproductive_mode"] = "apomictic"
    for transition in document["transitions"]:
        old_generation = transition["sexual_generation_index"]
        transition["sexual_generation_index"] = 0
        transition["apomictic_cycle_index"] = old_generation
        transition["reproductive_mode"] = "apomictic"
    for requirement in document["requirements"]:
        old_generation = requirement["sexual_generation_index"]
        requirement["sexual_generation_index"] = 0
        requirement["apomictic_cycle_index"] = old_generation
        requirement["reproductive_mode"] = "apomictic"
        if requirement["role"] in ("fruit_set", "seed_set"):
            requirement["subject_kind"] = "seed_lot"
            requirement["apomictic_cycle_index"] = old_generation + 1
    retained_observations = []
    for observation in document["observations"]:
        requirement = next(item for item in document["requirements"] if item["requirement_id"] == observation["requirement_id"])
        old_generation = observation["sexual_generation_index"]
        if requirement["role"] in ("fruit_set", "seed_set"):
            if observation["subject_id"] not in self_cross_to_seed:
                continue
            observation["subject_id"] = self_cross_to_seed[observation["subject_id"]]
            observation["subject_kind"] = "seed_lot"
            observation["apomictic_cycle_index"] = old_generation + 1
        else:
            observation["apomictic_cycle_index"] = old_generation
        observation["sexual_generation_index"] = 0
        observation["reproductive_mode"] = "apomictic"
        retained_observations.append(observation)
    document["observations"] = retained_observations
    for scope in document["research_scope"]["domain_applicability"]["D5"]["scopes"]:
        old_generation = scope["sexual_generation_index"]
        scope["sexual_generation_index"] = 0
        scope["apomictic_cycle_index"] = old_generation
        scope["reproductive_mode"] = "apomictic"
    document["dataset_id"] = "TEST-ONLY-DECLARED-MEASURED-AUTONOMOUS-APOMICTIC-UNVERIFIED"
    document["research_scope"]["multigenerational_scope"] = False
    document["limitations"] = "TEST-ONLY wholly invented autonomous apomictic seed-lineage fixture; no sexual crosses or biological evidence exist."
    return document


def remove_requirements(document, predicate):
    ids = {item["requirement_id"] for item in document["requirements"] if predicate(item)}
    assay_ids = {item["assay_id"] for item in document["observations"] if item["requirement_id"] in ids}
    document["requirements"] = [item for item in document["requirements"] if item["requirement_id"] not in ids]
    document["observations"] = [item for item in document["observations"] if item["requirement_id"] not in ids]
    document["assays"] = [item for item in document["assays"] if item["assay_id"] not in assay_ids]
    document["qc_records"] = [item for item in document["qc_records"] if item["assay_id"] not in assay_ids]
    for entry in document["evidence_ledger"].values():
        entry["required_requirement_ids"] = [item for item in entry["required_requirement_ids"] if item not in ids]
    return ids


class PlantRegenerationGenerationalEmpiricalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base_document = measured_document()
        cls.domain_documents = {code: measured_document({code}) for code in DOMAIN_ARMS}

    def document(self, *mutate_keys, domain=None):
        base = self.domain_documents[domain] if domain is not None else self.base_document
        if not mutate_keys:
            return copy.deepcopy(base)
        cloned = dict(base)
        for key in mutate_keys:
            cloned[key] = copy.deepcopy(base[key])
        return cloned

    def assert_complete(self, document):
        report = assess_plant_regeneration_generational_empirical_input(document)
        self.assertTrue(report["research_completeness"]["gate_passed_for_research_evidence"], report["research_completeness"]["blocking_reasons"][:30])
        self.assertEqual(report["research_completeness"]["maximum_positive_claim"], "eligible_for_scoped_human_review")
        for domain in report["research_completeness"]["applicable_domains"]:
            self.assertTrue(report["evidence_gates"][domain]["gate_passed_for_research_evidence"], domain)
        self.assertTrue(all(value is False for value in report["readiness"].values()))
        return report

    def assert_blocked(self, document, domain, *codes):
        report = assess_plant_regeneration_generational_empirical_input(document)
        gate = report["evidence_gates"][domain]
        self.assertFalse(gate["gate_passed_for_research_evidence"])
        for code in codes:
            self.assertIn(code, gate["blocking_codes"], gate["blocking_reasons"][:40])
        self.assertNotEqual(report["research_completeness"]["maximum_positive_claim"], "eligible_for_scoped_human_review")
        return report

    def test_valid_multiline_clonal_and_sexual_fixture(self):
        report = self.assert_complete(self.base_document)
        self.assertEqual(report["analysis_kind"], empirical.ANALYSIS_KIND)
        self.assertEqual(set(report["evidence_gates"]), set(EMPIRICAL_DOMAINS))
        self.assertGreaterEqual(report["input_summary"]["progeny_lines_count"], 2)

    def test_demo_is_synthetic_empty_failing_and_not_assessed(self):
        document = load_plant_regeneration_generational_empirical_input(EXAMPLE_PATH)
        self.assertEqual(document["provenance"]["record_kind"], "synthetic")
        self.assertEqual(document["observations"], [])
        report = assess_plant_regeneration_generational_empirical_input(document)
        self.assertEqual(report["research_completeness"]["maximum_positive_claim"], "none")
        self.assertTrue(all(gate["evidence_status"] == "not_assessed" for gate in report["evidence_gates"].values()))


def observation_for(document, domain, role, arm="treated"):
    requirements = {item["requirement_id"]: item for item in document["requirements"]}
    return next(item for item in document["observations"] if item["domain"] == domain and requirements[item["requirement_id"]]["role"] == role and item["arm_id"] == f"TEST-arm-{arm}")


class PlantRegenerationGenerationalEmpiricalTests(PlantRegenerationGenerationalEmpiricalTests):
    def test_direct_organogenesis_has_no_fictitious_callus(self):
        document = self.domain_documents["D1"]
        direct = next(item for item in document["regeneration_events"] if item["pathway"] == "direct_organogenesis")
        parents = [item for item in document["lineage_links"] if item["to_id"] == direct["regeneration_event_id"]]
        self.assertEqual([item["link_kind"] for item in parents], ["direct_regeneration"])
        self.assert_complete(document)

    def test_direct_somatic_embryogenesis_has_no_fictitious_callus(self):
        document = self.domain_documents["D1"]
        direct = next(item for item in document["regeneration_events"] if item["pathway"] == "direct_somatic_embryogenesis")
        self.assertEqual([item["link_kind"] for item in document["lineage_links"] if item["to_id"] == direct["regeneration_event_id"]], ["direct_regeneration"])
        self.assert_complete(document)

    def test_direct_only_pathways_complete_without_callus_or_vessels(self):
        for pathway in ("direct_organogenesis", "direct_somatic_embryogenesis"):
            with self.subTest(pathway=pathway):
                document = measured_document({"D1"}, (pathway,))
                self.assertEqual(document["cultures"], [])
                self.assertEqual(document["vessel_runs"], [])
                self.assert_complete(document)

    def test_callus_organogenesis_and_embryogenesis_have_distinct_cultures(self):
        document = self.domain_documents["D1"]
        for pathway, culture_kind in (("callus_mediated_organogenesis", "callus"), ("callus_mediated_embryogenesis", "embryogenic")):
            event = next(item for item in document["regeneration_events"] if item["pathway"] == pathway)
            edge = next(item for item in document["lineage_links"] if item["to_id"] == event["regeneration_event_id"] and item["link_kind"] == "culture_regeneration")
            culture = next(item for item in document["cultures"] if item["culture_id"] == edge["from_id"])
            self.assertEqual(culture["culture_kind"], culture_kind)
        self.assert_complete(document)

    def test_direct_path_cannot_be_relabelled_as_callus_mediated(self):
        document = self.document("lineage_links", domain="D1")
        event = next(item for item in document["regeneration_events"] if item["pathway"] == "direct_organogenesis")
        culture = next(item for item in document["cultures"] if item["arm_id"] == "TEST-arm-treated")
        document["lineage_links"].append({
            "link_id": "TEST-extra-fictitious-callus", "link_kind": "culture_regeneration", "from_id": culture["culture_id"],
            "to_id": event["regeneration_event_id"], "provenance": provenance(), "description": "TEST-ONLY invalid direct-path bypass.",
        })
        with self.assertRaisesRegex(ValueError, "direct pathway|exactly one native pathway"):
            assess_plant_regeneration_generational_empirical_input(document)

    def test_every_d1_native_role_is_mandatory(self):
        for role in sorted(empirical.REQUIRED_ROLES[D1] | set(empirical.PATHWAY_ROLES.values())):
            with self.subTest(role=role):
                document = self.document("requirements", "observations", "assays", "qc_records", "evidence_ledger", domain="D1")
                remove_requirements(document, lambda item, role=role: item["domain"] == D1 and item["role"] == role and item["arm_id"] == "TEST-arm-treated")
                self.assert_blocked(document, D1, "native_scope_role_missing")

    def test_every_d2_establishment_role_is_mandatory(self):
        for role in sorted(empirical.D2_ROLES):
            with self.subTest(role=role):
                document = self.document("requirements", "observations", "assays", "qc_records", "evidence_ledger", domain="D2")
                remove_requirements(document, lambda item, role=role: item["domain"] == D2 and item["role"] == role and item["arm_id"] == "TEST-arm-treated")
                self.assert_blocked(document, D2, "native_scope_role_missing")

    def test_every_d3_genomic_epigenomic_role_is_mandatory(self):
        for role in sorted(empirical.D3_ROLES - {"ongoing_vector_integration", "ongoing_vector_expression"}):
            with self.subTest(role=role):
                document = self.document("requirements", "observations", "assays", "qc_records", "evidence_ledger", domain="D3")
                remove_requirements(document, lambda item, role=role: item["domain"] == D3 and item["role"] == role and item["arm_id"] == "TEST-arm-treated")
                self.assert_blocked(document, D3, "native_scope_role_missing")

    def test_every_d4_whole_plant_role_is_mandatory(self):
        for role in sorted(empirical.D4_ROLES):
            with self.subTest(role=role):
                document = self.document("requirements", "observations", "assays", "qc_records", "evidence_ledger", domain="D4")
                remove_requirements(document, lambda item, role=role: item["domain"] == D4 and item["role"] == role and item["arm_id"] == "TEST-arm-treated")
                self.assert_blocked(document, D4, "native_scope_role_missing")

    def test_every_d5_reproductive_role_is_mandatory(self):
        for role in sorted(empirical.D5_ROLES - {"seed_viability", "germination"}):
            with self.subTest(role=role):
                document = self.document("requirements", "observations", "assays", "qc_records", "evidence_ledger", domain="D5")
                remove_requirements(document, lambda item, role=role: item["domain"] == D5 and item["role"] == role and item["arm_id"] == "TEST-arm-treated")
                self.assert_blocked(document, D5, "native_scope_role_missing")

    def test_seed_viability_and_germination_are_mandatory_at_t1(self):
        for role in ("seed_viability", "germination"):
            with self.subTest(role=role):
                document = self.document("requirements", "observations", "assays", "qc_records", "evidence_ledger", domain="D5")
                remove_requirements(document, lambda item, role=role: item["domain"] == D5 and item["role"] == role and item["arm_id"] == "TEST-arm-treated")
                self.assert_blocked(document, D5, "native_scope_role_missing")

    def test_every_d6_cycle_role_is_mandatory(self):
        for role in sorted(empirical.D6_ROLES - {"ongoing_vector_integration", "ongoing_vector_expression"}):
            with self.subTest(role=role):
                document = self.document("requirements", "observations", "assays", "qc_records", "evidence_ledger", domain="D6")
                remove_requirements(document, lambda item, role=role: item["domain"] == D6 and item["role"] == role and item["arm_id"] == "TEST-arm-treated")
                self.assert_blocked(document, D6, "native_scope_role_missing")

    def test_every_d7_generational_role_is_mandatory(self):
        for role in sorted(empirical.D7_ROLES - {"ongoing_vector_integration", "ongoing_vector_expression"}):
            with self.subTest(role=role):
                document = self.document("requirements", "observations", "assays", "qc_records", "evidence_ledger", domain="D7")
                remove_requirements(document, lambda item, role=role: item["domain"] == D7 and item["role"] == role and item["arm_id"] == "TEST-arm-treated")
                self.assert_blocked(document, D7, "native_scope_role_missing")

    def test_missing_observation_does_not_become_zero(self):
        document = self.document("observations", domain="D2")
        target = observation_for(document, D2, "rooting")
        document["observations"] = [item for item in document["observations"] if item["observation_id"] != target["observation_id"]]
        self.assert_blocked(document, D2, "missing_required_observation")

    def test_duplicate_technical_repeat_does_not_inflate_n(self):
        document = self.document("observations", domain="D1")
        target = copy.deepcopy(observation_for(document, D1, "direct_organogenesis_regeneration"))
        target["observation_id"] = "TEST-duplicate-technical-replicate"
        document["observations"].append(target)
        self.assert_blocked(document, D1, "duplicate_conflicting_or_technical_repeat")

    def test_shared_donor_culture_process_collapses_components(self):
        document = self.document("cultures", domain="D1")
        for culture in document["cultures"]:
            if culture["arm_id"] == "TEST-arm-treated":
                for field in ("culture_batch_id", "media_batch_id", "hormone_batch_id"):
                    culture[field] = "TEST-batch-culture-A" if field == "culture_batch_id" else f"TEST-batch-{field.removesuffix('_batch_id')}-A"
        self.assert_blocked(document, D1, "insufficient_independent_connected_components")

    def test_unique_arm_culture_batch_is_confounded(self):
        document = self.document("process_batches", "cultures", domain="D1")
        document["process_batches"].append({"batch_id": "TEST-batch-culture-treated-only", "batch_kind": "culture", "provenance": provenance(), "description": "TEST-ONLY unique arm-confounded batch."})
        for culture in document["cultures"]:
            if culture["arm_id"] == "TEST-arm-treated":
                culture["culture_batch_id"] = "TEST-batch-culture-treated-only"
        self.assert_blocked(document, D1, "arm_process_or_assay_batch_confounding")

    def test_unique_library_and_sequencing_batches_are_confounded(self):
        document = self.document("process_batches", "assays", domain="D3")
        for kind in ("library", "sequencing"):
            document["process_batches"].append({"batch_id": f"TEST-batch-{kind}-treated-only", "batch_kind": kind, "provenance": provenance(), "description": "TEST-ONLY unique assay batch."})
        treated_assays = {item["assay_id"] for item in document["observations"] if item["domain"] == D3 and item["arm_id"] == "TEST-arm-treated"}
        for assay in document["assays"]:
            if assay["assay_id"] in treated_assays:
                assay["library_batch_id"] = "TEST-batch-library-treated-only"
                assay["sequencing_batch_id"] = "TEST-batch-sequencing-treated-only"
        self.assert_blocked(document, D3, "arm_process_or_assay_batch_confounding")

    def test_orphan_lineage_link_fails_closed(self):
        document = self.document("lineage_links", domain="D1")
        document["lineage_links"].append({"link_id": "TEST-orphan", "link_kind": "donor_explant", "from_id": "TEST-no-donor", "to_id": "TEST-no-explant", "provenance": provenance(), "description": "TEST-ONLY orphan edge."})
        with self.assertRaisesRegex(ValueError, "orphan"):
            assess_plant_regeneration_generational_empirical_input(document)

    def test_generation_skipping_is_rejected(self):
        document = self.document("progeny_lines", domain="D5")
        progeny = next(item for item in document["progeny_lines"] if item["sexual_generation_index"] == 1)
        progeny["sexual_generation_index"] = 2
        with self.assertRaisesRegex(ValueError, "skips|relabel"):
            assess_plant_regeneration_generational_empirical_input(document)

    def test_clonal_cycle_skipping_is_rejected(self):
        document = self.document("ramets", domain="D6")
        ramet = next(item for item in document["ramets"] if item["clonal_cycle_index"] == 1)
        ramet["clonal_cycle_index"] = 2
        with self.assertRaisesRegex(ValueError, "skips|relabel"):
            assess_plant_regeneration_generational_empirical_input(document)

    def test_graph_cycle_is_detected_iteratively(self):
        subjects = {
            "a": ("donor", {"arm_id": "a", "species_id": "s", "genotype_id": "g", "environment_id": "e", "protocol_id": "p", "sexual_generation_index": 0, "clonal_cycle_index": 0, "apomictic_cycle_index": 0, "reproductive_mode": "sexual"}),
            "b": ("explant", {"arm_id": "a", "species_id": "s", "genotype_id": "g", "environment_id": "e", "protocol_id": "p", "sexual_generation_index": 0, "clonal_cycle_index": 0, "apomictic_cycle_index": 0, "reproductive_mode": "sexual"}),
        }
        specs = {"forward": ("donor", "explant", 0, 0, 0), "backward": ("explant", "donor", 0, 0, 0)}
        links = [
            {"link_id": "f", "link_kind": "forward", "from_id": "a", "to_id": "b", "provenance": provenance(), "description": "cycle"},
            {"link_id": "b", "link_kind": "backward", "from_id": "b", "to_id": "a", "provenance": provenance(), "description": "cycle"},
        ]
        with mock.patch.dict(empirical.LINK_SPECS, specs, clear=True), self.assertRaisesRegex(ValueError, "cycle"):
            empirical._validate_lineage_links(links, subjects, empirical._WorkBudget())

    def test_source_t0_t1_labels_never_override_machine_indices(self):
        document = self.document("progeny_lines", "ramets")
        progeny = next(item for item in document["progeny_lines"] if item["sexual_generation_index"] == 1)
        progeny["source_sexual_generation_label"] = "SOURCE-LEGACY-T0-LABEL-ONLY"
        ramet = next(item for item in document["ramets"] if item["clonal_cycle_index"] == 2)
        ramet["source_clonal_cycle_label"] = "SOURCE-LEGACY-C0-LABEL-ONLY"
        report = self.assert_complete(document)
        self.assertEqual(report["progeny_lines"][0]["sexual_generation_index"], 1)
        self.assertFalse(report["input_summary"]["source_labels_override_machine_indices"])

    def test_split_or_pool_child_identity_is_rejected(self):
        document = self.document("transitions", domain="D1")
        transition = next(item for item in document["transitions"] if item["advanced_child_ids"])
        transition["parent_child_links"][0]["child_ids"] = []
        with self.assertRaisesRegex(ValueError, "split/pool|advanced_child_ids"):
            assess_plant_regeneration_generational_empirical_input(document)

    def test_missing_typed_parent_child_edge_is_rejected(self):
        document = self.document("lineage_links", domain="D1")
        transition = next(item for item in document["transitions"] if item["advanced_child_ids"])
        child = transition["advanced_child_ids"][0]
        parent = transition["parent_child_links"][0]["parent_id"]
        document["lineage_links"] = [item for item in document["lineage_links"] if not (item["from_id"] == parent and item["to_id"] == child)]
        with self.assertRaisesRegex(ValueError, "requires|typed lineage|parent"):
            assess_plant_regeneration_generational_empirical_input(document)

    def test_transition_denominator_scope_switch_is_rejected(self):
        document = self.document("transitions", domain="D1")
        transition = next(item for item in document["transitions"] if item["allocated_subject_ids"])
        transition["environment_id"] = "TEST-ONLY-other-environment"
        with self.assertRaisesRegex(ValueError, "orphan cluster|cross-scope|denominator"):
            assess_plant_regeneration_generational_empirical_input(document)

    def test_nonconserved_transition_is_rejected(self):
        document = self.document("transitions", domain="D1")
        transition = document["transitions"][0]
        for field in empirical.TRANSITION_CATEGORY_FIELDS:
            transition[field] = []
        with self.assertRaisesRegex(ValueError, "conserve|orphan"):
            assess_plant_regeneration_generational_empirical_input(document)

    def test_every_resolved_loss_requires_native_reason(self):
        document = self.document("transitions", domain="D1")
        transition = next(item for item in document["transitions"] if item["resolved_loss_subject_ids"])
        transition["loss_reasons"] = []
        with self.assertRaisesRegex(ValueError, "loss reason"):
            assess_plant_regeneration_generational_empirical_input(document)

    def test_synthetic_dataset_provenance_cannot_promote_gates(self):
        for kind in ("synthetic", "model", "derived", "qc_only"):
            with self.subTest(kind=kind):
                document = self.document("provenance", domain="D1")
                document["provenance"] = provenance(kind)
                self.assert_blocked(document, D1, "nonmeasured_domain_provenance")

    def test_synthetic_subject_assay_and_observation_provenance_fail(self):
        for target in ("subject", "assay", "observation"):
            with self.subTest(target=target):
                document = self.document("observations", "assays", "t0_plants", domain="D3")
                observation = observation_for(document, D3, "intended_edit")
                if target == "observation":
                    observation["provenance"] = provenance("synthetic")
                elif target == "assay":
                    next(item for item in document["assays"] if item["assay_id"] == observation["assay_id"])["provenance"] = provenance("synthetic")
                else:
                    next(item for item in document["t0_plants"] if item["t0_plant_id"] == observation["subject_id"])["provenance"] = provenance("synthetic")
                self.assert_blocked(document, D3, "nonmeasured_provenance")

    def test_qc_only_evidence_cannot_promote_empirical_gate(self):
        document = self.document("qc_records", domain="D3")
        observation = observation_for(document, D3, "direct_epigenomic_measurement")
        next(item for item in document["qc_records"] if item["assay_id"] == observation["assay_id"])["provenance"] = provenance("qc_only")
        self.assert_blocked(document, D3, "nonmeasured_qc")

    def test_synthetic_lineage_provenance_fails_closed(self):
        document = self.document("lineage_links", domain="D1")
        document["lineage_links"][0]["provenance"] = provenance("synthetic")
        self.assert_blocked(document, D1, "nonmeasured_lineage_provenance")

    def test_comparator_only_evidence_cannot_complete_treated_scope(self):
        document = self.document("observations", domain="D1")
        document["observations"] = [item for item in document["observations"] if item["arm_id"] != "TEST-arm-treated"]
        report = assess_plant_regeneration_generational_empirical_input(document)
        self.assertFalse(report["research_completeness"]["genuine_treated_subjects_and_evidence_present"])
        self.assertEqual(report["research_completeness"]["maximum_positive_claim"], "none")

    def test_roots_alone_are_not_viable_establishment(self):
        document = self.document("t0_plants", domain="D2")
        plant = document["t0_plants"][0]
        plant.update(rooted=True, viable_plantlet=False, acclimatized=False, established=False, outcome_status="rooted")
        with self.assertRaisesRegex(ValueError, "contradicts native|acclimatization requires|establishment requires"):
            assess_plant_regeneration_generational_empirical_input(document)

    def test_viable_plantlet_requires_roots(self):
        document = self.document("t0_plants", domain="D2")
        document["t0_plants"][0]["rooted"] = False
        with self.assertRaisesRegex(ValueError, "viable plantlet requires rooting|establishment requires"):
            assess_plant_regeneration_generational_empirical_input(document)

    def test_establishment_requires_all_native_stages(self):
        document = self.document("t0_plants", domain="D2")
        document["t0_plants"][0]["acclimatized"] = False
        with self.assertRaisesRegex(ValueError, "establishment requires"):
            assess_plant_regeneration_generational_empirical_input(document)

    def test_destructive_sampling_is_not_longitudinal_completer(self):
        document = self.document("t0_plants", domain="D4")
        observation = observation_for(document, D4, "growth")
        plant = next(item for item in document["t0_plants"] if item["t0_plant_id"] == observation["subject_id"])
        plant["disposition"]["destructive_sampling"] = True
        plant["disposition"]["terminal_time"] = Decimal(1)
        plant["disposition"]["terminal_prescheduled"] = True
        self.assert_blocked(document, D4, "terminal_or_unknown_not_longitudinal_completer")

    def test_unknown_transition_disposition_is_not_zero_loss(self):
        document = self.domain_documents["D1"]
        transition = next(item for item in document["transitions"] if item["unknown_subject_ids"])
        report = assess_plant_regeneration_generational_empirical_input(document)
        row = next(item for item in report["native_transition_accounting"] if item["transition_id"] == transition["transition_id"])
        self.assertEqual(row["unknown_n"], 1)
        self.assertFalse(row["observed_zero_resolved_loss"])

    def test_empty_allocation_is_undefined_zero_denominator(self):
        document = self.document("transitions", domain="D1")
        transition = copy.deepcopy(next(item for item in document["transitions"] if item["accounting_role"] == "nonresponse_necrosis_contamination_abortion_selection_failure"))
        transition["transition_id"] = "TEST-empty-denominator"
        for field in ("allocated_subject_ids", *empirical.TRANSITION_CATEGORY_FIELDS, "advanced_child_ids", "parent_child_links", "loss_reasons"):
            transition[field] = []
        transition["advanced_native_unit"] = None
        document["transitions"].append(transition)
        report = self.assert_blocked(document, D1, "empty_allocation_denominator")
        row = next(item for item in report["native_transition_accounting"] if item["transition_id"] == "TEST-empty-denominator")
        self.assertEqual(row["rate_status"], "undefined_zero_denominator")
        self.assertIsNone(row["advanced_over_allocated"])

    def test_unknown_null_observation_is_not_measured_zero(self):
        document = self.document("observations", domain="D2")
        observation = observation_for(document, D2, "viable_plantlets")
        observation.update(status="unknown", status_reason="TEST-ONLY missing native outcome", detection_status="not_applicable", native_value=None, lod=None, loq=None)
        self.assert_blocked(document, D2, "observation_not_measured")

    def test_below_lod_is_not_zero_or_stability(self):
        document = self.document("observations", domain="D3")
        observation = observation_for(document, D3, "de_novo_snv")
        observation.update(detection_status="below_lod", native_value=None)
        self.assert_blocked(document, D3, "bounded_observation_not_zero_or_stability")

    def test_below_loq_is_not_zero_or_stability(self):
        document = self.document("observations", domain="D3")
        observation = observation_for(document, D3, "mosaicism")
        observation.update(detection_status="below_loq", native_value=None)
        self.assert_blocked(document, D3, "bounded_observation_not_zero_or_stability")

    def test_observed_zero_requires_nonzero_fully_ascertained_denominator(self):
        document = self.document("observations", domain="D3")
        observation = observation_for(document, D3, "indels")
        observation.update(detection_status="observed_zero", native_value=Decimal(0), lod=None, loq=None)
        with self.assertRaisesRegex(ValueError, "full ascertainment of a nonzero"):
            assess_plant_regeneration_generational_empirical_input(document)

    def test_numeric_zero_cannot_be_smuggled_as_negative(self):
        document = self.document("observations", domain="D3")
        observation = observation_for(document, D3, "cnv")
        observation.update(detection_status="negative", native_value=Decimal(0), lod=None, loq=None)
        with self.assertRaisesRegex(ValueError, "must use observed_zero"):
            assess_plant_regeneration_generational_empirical_input(document)

    def test_fully_ascertained_observed_zero_is_not_a_safety_claim(self):
        document = self.document("observations", domain="D3")
        observation = observation_for(document, D3, "aneuploidy")
        observation.update(
            detection_status="observed_zero", native_value=Decimal(0), lod=None, loq=None,
            denominator_n=2, denominator_unit=observation["native_unit"], fully_ascertained=True,
        )
        report = self.assert_complete(document)
        self.assertIn(observation["observation_id"], report["domain_summaries"][D3]["negative_detection_observation_ids"])
        self.assertFalse(report["readiness"]["heritable_safety_established"])

    def test_single_visible_trait_cannot_replace_growth(self):
        document = self.document("requirements", domain="D4")
        for requirement in document["requirements"]:
            if requirement["domain"] == D4 and requirement["role"] == "growth" and requirement["arm_id"] == "TEST-arm-treated":
                requirement["role"] = "single_visible_trait_proxy"
        self.assert_blocked(document, D4, "native_scope_role_missing", "proxy_scope_not_completion")

    def test_wgs_nondetection_cannot_replace_direct_epigenomics(self):
        document = self.document("requirements", domain="D3")
        for requirement in document["requirements"]:
            if requirement["domain"] == D3 and requirement["role"] == "direct_epigenomic_measurement" and requirement["arm_id"] == "TEST-arm-treated":
                requirement["role"] = "wgs_nondetection_proxy"
        self.assert_blocked(document, D3, "native_scope_role_missing", "proxy_scope_not_completion")

    def test_genotype_transcriptome_and_editor_expression_are_proxy_only(self):
        for proxy in ("genotype_proxy", "transcriptome_proxy", "editor_expression_proxy"):
            with self.subTest(proxy=proxy):
                document = self.document("requirements", domain="D4")
                requirement = next(item for item in document["requirements"] if item["domain"] == D4 and item["role"] == "physiology" and item["arm_id"] == "TEST-arm-treated")
                requirement["role"] = proxy
                self.assert_blocked(document, D4, "proxy_scope_not_completion")

    def test_per_scope_control_role_deletion_fails_closed(self):
        document = self.document("research_scope", domain="D1")
        document["research_scope"]["domain_applicability"]["D1"]["required_control_kinds"].remove("editor_null")
        self.assert_blocked(document, D1, "per_scope_control_role_missing")

    def test_mock_cannot_be_substituted_by_route_control(self):
        document = self.document("arms", domain="D1")
        next(item for item in document["arms"] if item["arm_id"] == "TEST-arm-mock")["control_kind"] = "route"
        self.assert_blocked(document, D1, "per_scope_control_role_missing")

    def test_null_segregants_are_supplemental_only(self):
        document = self.document("research_scope", domain="D7")
        document["research_scope"]["domain_applicability"]["D7"]["required_control_kinds"].append("null_segregant")
        self.assert_blocked(document, D7, "null_segregant_supplemental_only")

    def test_uncultured_baseline_cannot_be_derived_from_culture(self):
        document = self.document("donors", domain="D3")
        donor = next(item for item in document["donors"] if item["arm_id"] == "TEST-arm-uncultured")
        donor["uncultured_baseline_assessed"] = False
        self.assert_blocked(document, D3, "uncultured_donor_baseline_missing")

    def test_one_clonal_cycle_is_not_multicycle_stability(self):
        document = self.document("research_scope", domain="D6")
        document["research_scope"]["domain_applicability"]["D6"]["scopes"] = document["research_scope"]["domain_applicability"]["D6"]["scopes"][:2]
        self.assert_blocked(document, D6, "one_cycle_not_multicycle_stability")

    def test_t1_detection_alone_cannot_complete_d7(self):
        document = self.document("research_scope", domain="D7")
        document["research_scope"]["domain_applicability"]["D7"]["scopes"] = document["research_scope"]["domain_applicability"]["D7"]["scopes"][:1]
        self.assert_blocked(document, D7, "t1_transmission_not_multigenerational")

    def test_clonal_cycle_cannot_be_relabelled_as_sexual_generation(self):
        document = self.document("research_scope", domain="D7")
        document["research_scope"]["domain_applicability"]["D7"]["scopes"][0]["clonal_cycle_index"] = 1
        self.assert_blocked(document, D7, "vegetative_cycle_not_sexual_generation")

    def test_t2_descendants_own_reproduction_is_required(self):
        document = self.document("requirements", "observations", "assays", "qc_records", "evidence_ledger", domain="D7")
        remove_requirements(document, lambda item: item["domain"] == D7 and item["role"] == "descendant_own_reproduction" and item["arm_id"] == "TEST-arm-treated" and item["sexual_generation_index"] == 2)
        self.assert_blocked(document, D7, "native_scope_role_missing")

    def test_viable_off_types_and_null_segregants_remain_visible(self):
        document = self.base_document
        report = self.assert_complete(document)
        self.assertTrue(any(item["viable_off_type"] for item in report["t0_plants"] if item["arm_id"] == "TEST-arm-treated"))
        self.assertTrue(any(item["outcome_status"] == "null_segregant" for item in report["progeny_lines"]))
        self.assertTrue(any(item["line_kind"] == "off_type" for item in report["founding_lines"]))

    def test_nonresponse_and_infertility_remain_in_native_accounting(self):
        report = self.assert_complete(self.base_document)
        reasons = [reason for row in report["native_transition_accounting"] for reason in row["loss_reason_counts"]]
        self.assertIn("nonresponse", reasons)
        self.assertIn("infertility", reasons)
        self.assertTrue(any(row["resolved_loss_n"] for row in report["native_transition_accounting"]))

    def test_direct_measurement_flags_cannot_be_inferred(self):
        document = self.document("observations", domain="D4")
        observation = observation_for(document, D4, "physiology")
        observation["direct_empirical"] = False
        self.assert_blocked(document, D4, "not_direct_measurement")

    def test_actual_time_mismatch_fails_closed(self):
        document = self.document("observations", domain="D4")
        observation = observation_for(document, D4, "growth")
        observation["actual_time"] = Decimal(1)
        self.assert_blocked(document, D4, "actual_observation_time_mismatch")

    def test_species_reagent_matrix_and_stage_must_match(self):
        document = self.document("assays", domain="D3")
        observation = observation_for(document, D3, "ploidy")
        assay = next(item for item in document["assays"] if item["assay_id"] == observation["assay_id"])
        assay["reagent_species_id"] = "TEST-ONLY-other-species"
        self.assert_blocked(document, D3, "species_reagent_matrix_or_stage_mismatch")

    def test_missing_and_failed_assay_qc_fail_closed(self):
        for mutation in ("missing", "failed"):
            with self.subTest(mutation=mutation):
                document = self.document("qc_records", domain="D5")
                observation = observation_for(document, D5, "fertilization")
                qc = next(item for item in document["qc_records"] if item["assay_id"] == observation["assay_id"])
                if mutation == "missing":
                    document["qc_records"] = [item for item in document["qc_records"] if item["qc_id"] != qc["qc_id"]]
                    code = "missing_assay_qc"
                else:
                    qc["status"] = "failed"
                    code = "qc_not_passed"
                self.assert_blocked(document, D5, code)

    def test_permanent_nonclaims_and_readiness_flags(self):
        report = self.assert_complete(self.base_document)
        self.assertEqual(set(report["readiness"]), set(empirical.READINESS_KEYS))
        self.assertTrue(all(value is False for value in report["readiness"].values()))
        self.assertTrue(all(not item["claim_supported"] for item in report["nonclaims"]))
        self.assertTrue(all(not item["claim_supported"] for item in report["biological_and_clinical_claim_gates"].values()))

    def test_no_pooled_score_or_cross_scope_conversion(self):
        report = self.assert_complete(self.base_document)
        self.assertTrue(all(value is False for value in report["inference_boundaries"].values()))
        self.assertFalse(report["scope"]["cross_species_generation_cycle_or_unit_pooling_performed"])
        self.assertTrue(report["domain_summaries"][D6]["completeness_floor_is_not_power"])

    def test_molecularly_distinct_events_share_donor_component(self):
        document = self.base_document
        links = document["lineage_links"]
        components = empirical._independence_components(document, links, empirical._WorkBudget())
        events = [item["regeneration_event_id"] for item in document["regeneration_events"] if item["arm_id"] == "TEST-arm-treated" and item["assignment_cluster_id"].endswith("T0-C0") and "-A-" in item["regeneration_event_id"]]
        self.assertGreater(len(events), 1)
        self.assertEqual(len({components[event] for event in events}), 1)

    def test_ramets_remain_nested_in_founding_component(self):
        document = self.base_document
        components = empirical._independence_components(document, document["lineage_links"], empirical._WorkBudget())
        for founding in document["founding_lines"]:
            ramets = [item["ramet_id"] for item in document["ramets"] if item["founding_line_id"] == founding["founding_line_id"]]
            if ramets:
                self.assertEqual({components[ramet] for ramet in ramets}, {components[founding["source_t0_plant_id"]]})

    def test_sibling_progeny_share_seed_family_component(self):
        document = self.document("progeny_lines", "lineage_links", domain="D5")
        source = next(item for item in document["progeny_lines"] if item["sexual_generation_index"] == 1)
        sibling = copy.deepcopy(source)
        sibling["progeny_line_id"] = "TEST-progeny-shared-seed-sibling"
        document["progeny_lines"].append(sibling)
        document["lineage_links"].append({
            "link_id": "TEST-shared-seed-sibling-edge", "link_kind": "seed_progeny", "from_id": source["seed_lot_id"],
            "to_id": sibling["progeny_line_id"], "provenance": provenance(), "description": "TEST-ONLY same-seed sibling pseudoreplication probe.",
        })
        components = empirical._independence_components(document, document["lineage_links"], empirical._WorkBudget())
        self.assertEqual(components[source["progeny_line_id"]], components[sibling["progeny_line_id"]])

    def test_ramet_founding_identity_laundering_fails_closed(self):
        document = self.document("ramets", domain="D6")
        ramet = next(item for item in document["ramets"] if item["arm_id"] == "TEST-arm-treated" and "-B-" in item["ramet_id"])
        other = next(item for item in document["founding_lines"] if item["arm_id"] == "TEST-arm-treated" and "-A-" in item["founding_line_id"])
        ramet["founding_line_id"] = other["founding_line_id"]
        with self.assertRaisesRegex(ValueError, "founding"):
            assess_plant_regeneration_generational_empirical_input(document)

    def test_seed_family_identity_laundering_fails_closed(self):
        document = self.document("progeny_lines", domain="D5")
        progeny = document["progeny_lines"][0]
        progeny["seed_family_id"] = "TEST-ONLY-laundered-seed-family"
        with self.assertRaisesRegex(ValueError, "seed-family"):
            assess_plant_regeneration_generational_empirical_input(document)

    def test_reciprocal_cross_must_reverse_exact_parents(self):
        document = self.document("crosses", domain="D5")
        cross = next(item for item in document["crosses"] if item["cross_kind"] == "reciprocal_cross")
        cross["reciprocal_cross_id"] = next(item["cross_id"] for item in document["crosses"] if item["cross_kind"] == "self")
        with self.assertRaisesRegex(ValueError, "reciprocal"):
            assess_plant_regeneration_generational_empirical_input(document)

    def test_descendant_own_reproduction_requires_fertile_establishment(self):
        document = self.document("progeny_lines", domain="D7")
        progeny = next(item for item in document["progeny_lines"] if item["sexual_generation_index"] == 2)
        progeny["fertile"] = False
        with self.assertRaisesRegex(ValueError, "own reproduction requires"):
            assess_plant_regeneration_generational_empirical_input(document)

    def test_sequencing_batch_applicability_is_fail_closed(self):
        document = self.document("assays", domain="D3")
        assay = next(item for item in document["assays"] if item["domain"] == D3)
        assay["library_sequencing_not_applicable"] = True
        with self.assertRaisesRegex(ValueError, "applicability and batch IDs disagree"):
            assess_plant_regeneration_generational_empirical_input(document)

    def test_duplicate_registry_ids_are_rejected(self):
        document = self.document("donors", domain="D1")
        document["donors"].append(copy.deepcopy(document["donors"][0]))
        with self.assertRaisesRegex(ValueError, "duplicate"):
            assess_plant_regeneration_generational_empirical_input(document)

    def test_orphan_observation_subject_is_rejected(self):
        document = self.document("observations", domain="D1")
        document["observations"][0]["subject_id"] = "TEST-ONLY-orphan-subject"
        with self.assertRaisesRegex(ValueError, "undeclared requirement, assay, or subject"):
            assess_plant_regeneration_generational_empirical_input(document)

    def test_explicit_input_schema_and_version_rejection(self):
        document = load_plant_regeneration_generational_empirical_input(EXAMPLE_PATH)
        document["schema_id"] = "baseevidence-plant-regeneration-generational-empirical-input/2"
        with self.assertRaisesRegex(ValueError, INPUT_SCHEMA_ID):
            assess_plant_regeneration_generational_empirical_input(document)
        with self.assertRaisesRegex(ValueError, "unsupported plant"):
            empirical._validate_emitted_report({"schema_id": "wrong/1"})

    def test_strict_json_rejects_nan_infinity_and_duplicate_keys(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name, payload in (("nan.json", b'{"x":NaN}'), ("inf.json", b'{"x":Infinity}'), ("duplicate.json", b'{"x":1,"x":2}')):
                path = root / name
                path.write_bytes(payload)
                with self.subTest(name=name), self.assertRaises(ValueError):
                    load_plant_regeneration_generational_empirical_input(path)

    def test_bool_as_number_is_rejected(self):
        document = self.document()
        document["intervention"]["direct_exposure_sexual_generation_index"] = False
        with self.assertRaisesRegex(ValueError, "booleans are not integers"):
            assess_plant_regeneration_generational_empirical_input(document)

    def test_parser_byte_depth_integer_and_array_ceilings(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "hostile.json"
            path.write_text("[" * 20 + "0" + "]" * 20)
            with mock.patch.object(empirical, "MAX_JSON_NESTING", 4), self.assertRaisesRegex(ValueError, "nesting"):
                load_plant_regeneration_generational_empirical_input(path)
            path.write_text("0")
            with mock.patch.object(empirical, "MAX_INPUT_BYTES", 0), self.assertRaisesRegex(ValueError, "exceeds"):
                load_plant_regeneration_generational_empirical_input(path)
            path.write_text("9" * 5000)
            with self.assertRaisesRegex(ValueError, "integer exceeds"):
                load_plant_regeneration_generational_empirical_input(path)
        document = load_plant_regeneration_generational_empirical_input(EXAMPLE_PATH)
        document["arms"] = [{"arm_id": "hostile"}]
        with mock.patch.object(empirical, "MAX_ARMS", 0), self.assertRaisesRegex(ValueError, "exceeds"):
            assess_plant_regeneration_generational_empirical_input(document)

    def test_graph_scope_required_and_reason_work_budgets(self):
        with mock.patch.object(empirical, "MAX_GRAPH_WORK", 0), self.assertRaisesRegex(ValueError, "pre-traversal"):
            assess_plant_regeneration_generational_empirical_input(self.base_document)
        with mock.patch.object(empirical, "MAX_CANDIDATE_SCOPES", 0), self.assertRaisesRegex(ValueError, "pre-probe"):
            assess_plant_regeneration_generational_empirical_input(load_plant_regeneration_generational_empirical_input(EXAMPLE_PATH))
        with mock.patch.object(empirical, "MAX_REQUIRED_COMBINATIONS", 0), self.assertRaisesRegex(ValueError, "pre-materialization"):
            assess_plant_regeneration_generational_empirical_input(self.base_document)
        with mock.patch.object(empirical, "MAX_BLOCKING_REASONS", 0), self.assertRaisesRegex(ValueError, "blocking reasons"):
            assess_plant_regeneration_generational_empirical_input(load_plant_regeneration_generational_empirical_input(EXAMPLE_PATH))

    def test_output_byte_ceiling_and_iterative_deep_canonical_writer(self):
        valid_report = assess_plant_regeneration_generational_empirical_input(load_plant_regeneration_generational_empirical_input(EXAMPLE_PATH))
        with mock.patch.object(empirical, "_validate_emitted_report", return_value=valid_report), mock.patch.object(empirical, "MAX_OUTPUT_BYTES", 20), self.assertRaisesRegex(ValueError, "serialized bytes"):
            encode_plant_regeneration_generational_empirical(valid_report)
        value = current = {}
        for index in range(40):
            current["child"] = [index, {"value": "x"}]
            current = current["child"][1]
        encoded = empirical._canonical_json(value)
        self.assertEqual(json.loads(encoded), value)

    def test_deterministic_replay_and_private_output_validation(self):
        document = self.base_document
        first = assess_plant_regeneration_generational_empirical_input(document)
        second = assess_plant_regeneration_generational_empirical_input(reverse_arrays(document))
        self.assertEqual(encode_plant_regeneration_generational_empirical(first), encode_plant_regeneration_generational_empirical(second))
        self.assertIs(empirical._validate_emitted_report(first), first)
        forged = copy.deepcopy(first)
        forged["readiness"]["biological_validation_established"] = True
        with self.assertRaisesRegex(ValueError, "inconsistent"):
            empirical._validate_emitted_report(forged)

    def test_hash_seed_independent_cli_bytes(self):
        outputs = []
        for seed in ("1", "777"):
            env = os.environ.copy()
            env["PYTHONPATH"] = str(REPO_ROOT / "src")
            env["PYTHONHASHSEED"] = seed
            outputs.append(subprocess.check_output([
                sys.executable, "-B", "-m", "baseevidence", "assess-plant-regeneration-generational-evidence",
                "--dataset", str(EXAMPLE_PATH),
            ], cwd=REPO_ROOT, env=env))
        self.assertEqual(outputs[0], outputs[1])
        self.assertEqual(hashlib.sha256(outputs[0]).hexdigest(), hashlib.sha256(outputs[1]).hexdigest())

    def test_cli_help_stdout_file_replay_and_no_clobber(self):
        with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught:
            main(["assess-plant-regeneration-generational-evidence", "--help"])
        self.assertEqual(caught.exception.code, 0)
        self.assertIn(INPUT_SCHEMA_ID, "".join(stdout.getvalue().split()))
        self.assertNotIn("Traceback", stderr.getvalue())
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            outputs = []
            for name in ("first.json", "second.json"):
                target = root / name
                with redirect_stdout(io.StringIO()) as stdout:
                    self.assertEqual(main(["assess-plant-regeneration-generational-evidence", "--dataset", str(EXAMPLE_PATH), "--out", str(target)]), 0)
                self.assertEqual(target.read_bytes(), stdout.getvalue().encode())
                outputs.append(target.read_bytes())
            self.assertEqual(outputs[0], outputs[1])
            with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit):
                main(["assess-plant-regeneration-generational-evidence", "--dataset", str(EXAMPLE_PATH), "--out", str(root / "first.json")])
            self.assertEqual(stdout.getvalue(), "")
            self.assertIn("append-only", stderr.getvalue())
            self.assertEqual((root / "first.json").read_bytes(), outputs[0])

    def test_cli_no_clobber_race_dangling_and_malformed_input(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            racing = root / "racing.json"
            real_write = cli_module._write_exclusive
            def competing_write(path, block):
                path.write_bytes(b"winner-bytes")
                return real_write(path, block)
            with mock.patch.object(cli_module, "_write_exclusive", side_effect=competing_write), redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit):
                main(["assess-plant-regeneration-generational-evidence", "--dataset", str(EXAMPLE_PATH), "--out", str(racing)])
            self.assertIn("append-only", stderr.getvalue())
            self.assertEqual(racing.read_bytes(), b"winner-bytes")
            dangling = root / "dangling.json"
            dangling.symlink_to(root / "missing.json")
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit):
                main(["assess-plant-regeneration-generational-evidence", "--dataset", str(EXAMPLE_PATH), "--out", str(dangling)])
            self.assertIn("append-only", stderr.getvalue())
            self.assertTrue(dangling.is_symlink())
            malformed = root / "malformed.json"
            malformed.write_bytes(b'{"x":NaN}')
            absent = root / "absent" / "report.json"
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit):
                main(["assess-plant-regeneration-generational-evidence", "--dataset", str(malformed), "--out", str(absent)])
            self.assertIn("non-finite JSON number", stderr.getvalue())
            self.assertFalse(absent.exists())

    def test_demo_cli_offline_and_output_failure_writes_nothing(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "demo.json"
            with mock.patch.object(socket, "create_connection", side_effect=AssertionError("network attempted")), mock.patch.object(socket, "getaddrinfo", side_effect=AssertionError("DNS attempted")):
                with redirect_stdout(io.StringIO()) as stdout:
                    self.assertEqual(main(["assess-plant-regeneration-generational-evidence", "--dataset", str(EXAMPLE_PATH), "--out", str(target)]), 0)
            self.assertEqual(target.read_bytes(), stdout.getvalue().encode())
            report = json.loads(target.read_bytes())
            self.assertEqual(report["research_completeness"]["maximum_positive_claim"], "none")
            absent = Path(directory) / "must-not-exist.json"
            with mock.patch.object(empirical, "MAX_OUTPUT_BYTES", 1024), redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit):
                main(["assess-plant-regeneration-generational-evidence", "--dataset", str(EXAMPLE_PATH), "--out", str(absent)])
            self.assertEqual(stdout.getvalue(), "")
            self.assertIn("serialized bytes", stderr.getvalue())
            self.assertFalse(absent.exists())

    def test_every_individual_required_transition_deletion_fails_closed(self):
        total = len(self.base_document["transitions"])
        stage_pairs = {(item["from_stage"], item["to_stage"]) for item in self.base_document["transitions"]}
        self.assertGreaterEqual(total, 578)
        self.assertGreaterEqual(len(stage_pairs), 17)
        checked = 0
        base_transitions = self.base_document["transitions"]
        for index in range(total):
            with self.subTest(index=index, stage=stage_pairs):
                document = dict(self.base_document)
                transitions = list(base_transitions)
                transitions.pop(index)
                document["transitions"] = transitions
                with self.assertRaises(ValueError):
                    assess_plant_regeneration_generational_empirical_input(document)
                checked += 1
        self.assertEqual(checked, total)

    def test_populated_not_applicable_domains_conflict_and_block_overall(self):
        for code, domain in empirical.DOMAIN_CODES.items():
            with self.subTest(domain=domain):
                document = self.document("research_scope", domain=code)
                applicability = document["research_scope"]["domain_applicability"][code]
                applicability.update(
                    applicable=False, arm_ids=[], species_ids=[], genotype_ids=[], environment_ids=[], protocol_ids=[],
                    scopes=[], required_control_kinds=[], required_roles_by_arm={},
                )
                report = assess_plant_regeneration_generational_empirical_input(document)
                self.assertIn("populated_domain_marked_not_applicable", report["evidence_gates"][domain]["blocking_codes"])
                self.assertIn(domain, report["research_completeness"]["blocking_domains"])
                self.assertEqual(report["research_completeness"]["evidence_status"], "insufficient")
                self.assertFalse(report["research_completeness"]["gate_passed_for_research_evidence"])
                self.assertEqual(report["research_completeness"]["maximum_positive_claim"], "none")

    def test_cross_kind_conversion_cannot_satisfy_reciprocal_or_fertile_controls(self):
        document = self.document("crosses", "lineage_links", "transitions", domain="D7")
        converted = [item for item in document["crosses"] if item["cross_kind"] in ("reciprocal_cross", "fertile_tester")]
        self.assertTrue(any(item["cross_kind"] == "reciprocal_cross" for item in converted))
        self.assertTrue(any(item["cross_kind"] == "fertile_tester" for item in converted))
        removed_edges = set()
        for cross in converted:
            old_female = cross["female_parent_id"]
            cross.update(cross_kind="self", female_parent_id=cross["male_parent_id"], reciprocal_cross_id=None, fertile_tester_used=False)
            removed_edges.add((old_female, cross["cross_id"]))
        document["lineage_links"] = [item for item in document["lineage_links"] if (item["from_id"], item["to_id"]) not in removed_edges]
        for transition in document["transitions"]:
            for row in transition["parent_child_links"]:
                row["child_ids"] = [child for child in row["child_ids"] if (row["parent_id"], child) not in removed_edges]
            transition["advanced_child_ids"] = [child for child in transition["advanced_child_ids"] if (transition["allocated_subject_ids"][0], child) not in removed_edges]
            if not transition["advanced_child_ids"]:
                transition["advanced_native_unit"] = None
                transition["parent_child_links"] = []
        for domain in (D5, D7):
            self.assert_blocked(document, domain, "missing_native_subjects")

    def test_shared_library_and_sequencing_batches_collapse_components(self):
        document = self.document("assays", domain="D3")
        treated_assays = {item["assay_id"] for item in document["observations"] if item["domain"] == D3 and item["arm_id"] == "TEST-arm-treated"}
        for assay in document["assays"]:
            if assay["assay_id"] in treated_assays:
                assay["library_batch_id"] = "TEST-batch-library-A"
                assay["sequencing_batch_id"] = "TEST-batch-sequencing-A"
        self.assert_blocked(document, D3, "insufficient_independent_connected_components")

    def test_direct_event_has_no_callus_anywhere_in_ancestry(self):
        document = self.domain_documents["D1"]
        incoming = {}
        for link in document["lineage_links"]:
            incoming.setdefault(link["to_id"], []).append(link["from_id"])
        culture_ids = {item["culture_id"] for item in document["cultures"]}
        for event in document["regeneration_events"]:
            if not event["pathway"].startswith("direct_"):
                continue
            pending = [event["regeneration_event_id"]]
            ancestors = set()
            while pending:
                current = pending.pop()
                for parent in incoming.get(current, []):
                    if parent not in ancestors:
                        ancestors.add(parent)
                        pending.append(parent)
            self.assertFalse(ancestors & culture_ids)
        self.assert_complete(document)

    def test_explicit_in_planta_route_is_reported_and_cannot_disagree(self):
        document = self.document("intervention", domain="D1")
        report = self.assert_complete(document)
        self.assertEqual(report["intervention"]["delivery_route"], "in_planta")
        document["intervention"]["delivery_route"] = "not_applicable"
        with self.assertRaisesRegex(ValueError, "route declaration must agree"):
            assess_plant_regeneration_generational_empirical_input(document)

    def test_reproductive_observation_registry_contradictions_fail(self):
        for role, outcome in (("pollination", "no_pollination"), ("fertilization", "no_fertilization"), ("fruit_set", "no_fruit"), ("seed_set", "no_seed")):
            with self.subTest(role=role, outcome=outcome):
                document = self.document("crosses", domain="D5")
                cross = next(item for item in document["crosses"] if item["cross_kind"] == "self" and item["sexual_generation_index"] == 0)
                cross["outcome_status"] = outcome
                with self.assertRaisesRegex(ValueError, "contradicts cross outcome"):
                    assess_plant_regeneration_generational_empirical_input(document)

    def test_d5_destructive_sampling_is_not_a_reproductive_completer(self):
        document = self.document("t0_plants", domain="D5")
        observation = observation_for(document, D5, "flowering")
        plant = next(item for item in document["t0_plants"] if item["t0_plant_id"] == observation["subject_id"])
        plant["disposition"]["destructive_sampling"] = True
        self.assert_blocked(document, D5, "terminal_or_unknown_not_longitudinal_completer")

    def test_mosaic_sector_resolution_and_dosage_states_fail_closed(self):
        document = self.document("progeny_lines", domain="D5")
        progeny = next(item for item in document["progeny_lines"] if item["sexual_generation_index"] == 1)
        progeny["mosaic_resolution_state"] = "unresolved"
        with self.assertRaisesRegex(ValueError, "mosaic_resolved and mosaic_resolution_state disagree"):
            assess_plant_regeneration_generational_empirical_input(document)
        document = self.document("t0_plants", domain="D3")
        plant = next(item for item in document["t0_plants"] if item["mosaicism_state"] == "non_mosaic")
        plant["mosaicism_state"] = "mosaic"
        with self.assertRaisesRegex(ValueError, "unresolved/mosaic|positive mosaicism observation contradicts"):
            assess_plant_regeneration_generational_empirical_input(document)

    def test_apomictic_cycle_is_separate_from_sexual_generation(self):
        base_scope = {"arm_id": "a", "species_id": "s", "genotype_id": "g", "environment_id": "e", "protocol_id": "p", "clonal_cycle_index": 0, "reproductive_mode": "apomictic"}
        parent = {**base_scope, "sexual_generation_index": 0, "apomictic_cycle_index": 0}
        child = {**base_scope, "sexual_generation_index": 0, "apomictic_cycle_index": 1}
        subjects = {"p": ("t0_plant", parent), "s": ("seed_lot", child)}
        link = {"link_id": "a", "link_kind": "apomictic_t0_seed", "from_id": "p", "to_id": "s", "provenance": provenance(), "description": "TEST-ONLY apomictic cycle probe."}
        self.assertEqual(len(empirical._validate_lineage_links([link], subjects, empirical._WorkBudget())), 1)
        child["sexual_generation_index"] = 1
        with self.assertRaisesRegex(ValueError, "apomictic cycle"):
            empirical._validate_lineage_links([link], subjects, empirical._WorkBudget())

    def test_apomictic_scope_cannot_complete_sexual_d7(self):
        document = self.document("research_scope", domain="D7")
        scope = document["research_scope"]["domain_applicability"]["D7"]["scopes"][0]
        scope["reproductive_mode"] = "apomictic"
        scope["apomictic_cycle_index"] = 1
        self.assert_blocked(document, D7, "apomictic_cycle_not_sexual_generation")

    def test_ongoing_editor_expression_requires_longitudinal_measurements(self):
        document = self.document("requirements", "observations", domain="D3")
        requirement = next(item for item in document["requirements"] if item["role"] == "ongoing_editor_expression" and item["arm_id"] == "TEST-arm-treated")
        requirement["schedule"] = [Decimal(0)]
        document["observations"] = [item for item in document["observations"] if not (item["requirement_id"] == requirement["requirement_id"] and item["scheduled_time"] != 0)]
        self.assert_blocked(document, requirement["domain"], "ongoing_editor_expression_longitudinal_missing")

    def test_public_encoder_rejects_forged_native_report(self):
        report = assess_plant_regeneration_generational_empirical_input(load_plant_regeneration_generational_empirical_input(EXAMPLE_PATH))
        report["readiness"]["biological_validation_established"] = True
        with self.assertRaisesRegex(ValueError, "inconsistent"):
            encode_plant_regeneration_generational_empirical(report)
        with self.assertRaisesRegex(ValueError, "unsupported plant"):
            encode_plant_regeneration_generational_empirical({"schema_id": "wrong/1"})

    def test_direct_event_with_actual_vessel_ancestry_fails(self):
        document = self.document("regeneration_events", "lineage_links", "transitions", domain="D1")
        direct = next(item for item in document["regeneration_events"] if item["arm_id"] == "TEST-arm-treated" and item["pathway"] == "direct_organogenesis")
        vessel = next(item for item in document["vessel_runs"] if item["arm_id"] == direct["arm_id"] and item["assignment_cluster_id"] == direct["assignment_cluster_id"])
        direct["vessel_run_id"] = vessel["vessel_run_id"]
        document["lineage_links"].append({
            "link_id": "TEST-AUDIT-direct-callus-vessel", "link_kind": "vessel_regeneration",
            "from_id": vessel["vessel_run_id"], "to_id": direct["regeneration_event_id"],
            "provenance": provenance(), "description": "TEST-ONLY direct event with actual vessel/callus ancestry.",
        })
        template = next(item for item in document["transitions"] if item["allocated_subject_ids"] == [vessel["vessel_run_id"]] and item["from_stage"] == "vessel_run")
        addition = copy.deepcopy(template)
        addition.update(
            transition_id="TEST-AUDIT-transition-direct-callus-vessel", allocated_native_unit="TEST-AUDIT-distinct-vessel-allocation",
            advanced_child_ids=[direct["regeneration_event_id"]],
            parent_child_links=[{"parent_id": vessel["vessel_run_id"], "child_ids": [direct["regeneration_event_id"]]}],
        )
        document["transitions"].append(addition)
        with self.assertRaisesRegex(ValueError, "direct pathway cannot have actual culture/callus/vessel"):
            assess_plant_regeneration_generational_empirical_input(document)

    def test_fertile_tester_requires_positive_functional_fertility(self):
        document = self.document("observations", domain="D5")
        self_cross = next(item for item in document["crosses"] if item["cross_kind"] == "self" and item["arm_id"] == "TEST-arm-fertile" and item["sexual_generation_index"] == 0)
        tester = self_cross["male_parent_id"]
        target = next(item for item in document["observations"] if item["subject_id"] == tester and next(req for req in document["requirements"] if req["requirement_id"] == item["requirement_id"])["role"] == "female_gametes")
        target["detection_status"] = "negative"
        target["native_value"] = "TEST-ONLY measured infertile female gametes"
        with self.assertRaisesRegex(ValueError, "lacks direct positive functional-fertility"):
            assess_plant_regeneration_generational_empirical_input(document)

    def test_negative_reproductive_stage_observations_are_symmetric(self):
        for role in ("pollination", "fertilization", "fruit_set", "seed_set"):
            with self.subTest(role=role):
                document = self.document("observations", domain="D5")
                cross = next(item for item in document["crosses"] if item["cross_kind"] == "self" and item["arm_id"] == "TEST-arm-treated" and item["sexual_generation_index"] == 0)
                target = next(item for item in document["observations"] if item["subject_id"] == cross["cross_id"] and next(req for req in document["requirements"] if req["requirement_id"] == item["requirement_id"])["role"] == role)
                target["detection_status"] = "negative"
                target["native_value"] = f"TEST-ONLY negative {role} despite seed_set"
                with self.assertRaisesRegex(ValueError, f"negative {role}.*contradicts cross outcome"):
                    assess_plant_regeneration_generational_empirical_input(document)

    def test_d3_longitudinal_persistence_excludes_destructive_sampling(self):
        document = self.document("t0_plants", domain="D3")
        target = observation_for(document, D3, "ongoing_editor_expression")
        plant = next(item for item in document["t0_plants"] if item["t0_plant_id"] == target["subject_id"])
        plant["disposition"].update(destructive_sampling=True, terminal_time=Decimal(1), terminal_prescheduled=True)
        self.assert_blocked(document, D3, "terminal_or_unknown_not_longitudinal_completer")

    def test_unresolved_homeolog_haplotype_and_mixed_dosage_fail(self):
        document = self.document("progeny_lines", domain="D7")
        progeny = next(item for item in document["progeny_lines"] if item["arm_id"] == "TEST-arm-culture" and item["sexual_generation_index"] == 1 and item["allele_state"] == "present")
        progeny["homeolog_resolution_state"] = "unresolved"
        progeny["haplotype_resolution_state"] = "mixed"
        progeny["allele_dosage_state"] = "mixed"
        with self.assertRaisesRegex(ValueError, "unresolved homeolog/haplotype or mixed/unknown"):
            assess_plant_regeneration_generational_empirical_input(document)

    def test_valid_autonomous_apomictic_whole_lineage(self):
        document = autonomous_apomictic_document()
        self.assertEqual(document["crosses"], [])
        report = self.assert_complete(document)
        self.assertTrue(all(item["reproductive_mode"] == "apomictic" for item in report["seed_lots"] + report["progeny_lines"]))
        self.assertTrue(all(item["sexual_generation_index"] == 0 for item in report["seed_lots"] + report["progeny_lines"]))
        self.assertTrue(any(item["apomictic_cycle_index"] >= 2 for item in report["seed_lots"]))

    def test_vector_persistence_roles_are_required_in_d3_d6_d7(self):
        original_arms = ARMS.copy()
        original_domains = DOMAIN_ARMS.copy()
        original_sexual = globals()["SEXUAL_ARMS"]
        original_clonal = globals()["CLONAL_ARMS"]
        try:
            ARMS["vector"] = "vector"
            globals()["SEXUAL_ARMS"] = (*original_sexual, "vector")
            globals()["CLONAL_ARMS"] = (*original_clonal, "vector")
            for code, domain in (("D3", D3), ("D6", D6), ("D7", D7)):
                DOMAIN_ARMS[code] = (*original_domains[code], "vector")
                if code == "D7":
                    DOMAIN_ARMS["D5"] = (*original_domains["D5"], "vector")
                with self.subTest(domain=domain):
                    document = measured_document({code})
                    self.assertTrue(document["intervention"]["vector_used"])
                    roles = {item["role"] for item in document["requirements"] if item["domain"] == domain and item["arm_id"] == "TEST-arm-treated"}
                    self.assertIn("ongoing_vector_integration", roles)
                    self.assertIn("ongoing_vector_expression", roles)
                    self.assert_complete(document)
                    for role in ("ongoing_vector_integration", "ongoing_vector_expression"):
                        weakened = copy.deepcopy(document)
                        remove_requirements(weakened, lambda item, role=role: item["domain"] == domain and item["arm_id"] == "TEST-arm-treated" and item["role"] == role)
                        self.assert_blocked(weakened, domain, "native_scope_role_missing")
        finally:
            ARMS.clear()
            ARMS.update(original_arms)
            DOMAIN_ARMS.clear()
            DOMAIN_ARMS.update(original_domains)
            globals()["SEXUAL_ARMS"] = original_sexual
            globals()["CLONAL_ARMS"] = original_clonal

    def test_stage_chain_link_work_is_linear_and_precharged(self):
        class CountingLinks(list):
            def __init__(self, values):
                super().__init__(values)
                self.iterations = 0
                self.items_yielded = 0
            def __iter__(self):
                self.iterations += 1
                for item in super().__iter__():
                    self.items_yielded += 1
                    yield item
        for size in (16, 32, 64):
            links = CountingLinks([{"from_id": f"parent-{i}", "to_id": f"child-{i}", "link_kind": "probe"} for i in range(size)])
            registries = {name: [] for name in empirical.BIOLOGICAL_REGISTRIES}
            registries["explants"] = [{"explant_id": f"subject-{i}"} for i in range(size)]
            registries["transitions"] = [{"allocated_subject_ids": [], "parent_child_links": [{"parent_id": f"parent-{i}", "child_ids": [f"child-{i}"]}]} for i in range(size)]
            budget = empirical._WorkBudget()
            empirical._validate_required_stage_chains(registries, links, budget)
            self.assertEqual(links.iterations, 1)
            self.assertEqual(links.items_yielded, size)
            self.assertEqual(budget.graph, 4 * size)

    def test_orphan_apomictic_seed_is_value_error_not_index_error(self):
        document = load_plant_regeneration_generational_empirical_input(EXAMPLE_PATH)
        scope = {
            "arm_id": "a", "species_id": document["species_id"], "genotype_id": document["genotype_id"],
            "environment_id": document["environment_id"], "protocol_id": document["protocol_id"],
            "sexual_generation_index": 0, "clonal_cycle_index": 0, "apomictic_cycle_index": 1, "reproductive_mode": "apomictic",
        }
        document["arms"] = [{"arm_id": "a", "role": "treated", "control_kind": None, "provenance": provenance("synthetic"), "description": "probe"}]
        document["assignment_clusters"] = [{**scope, "cluster_id": "c", "cluster_kind": "probe", "provenance": provenance("synthetic"), "description": "probe"}]
        document["seed_lots"] = [{
            **scope, "seed_lot_id": "s", "assignment_cluster_id": "c", "founding_line_id": None,
            "source_sexual_generation_label": None, "source_clonal_cycle_label": None,
            "provenance": provenance("synthetic"), "disposition": disposition(), "description": "probe",
            "cross_id": None, "seed_family_id": "f", "outcome_status": "viable",
        }]
        with self.assertRaisesRegex(ValueError, "exactly one sexual-cross or apomictic parent"):
            assess_plant_regeneration_generational_empirical_input(document)

    def test_negative_self_cross_control_conflicts_with_seed_set(self):
        document = self.document("observations", domain="D5")
        cross = next(item for item in document["crosses"] if item["cross_kind"] == "self" and item["arm_id"] == "TEST-arm-culture" and item["sexual_generation_index"] == 0)
        target = next(item for item in document["observations"] if item["subject_id"] == cross["cross_id"] and next(req for req in document["requirements"] if req["requirement_id"] == item["requirement_id"])["role"] == "self_cross_control")
        target["detection_status"] = "negative"
        target["native_value"] = "TEST-ONLY negative self-cross control despite seed_set"
        with self.assertRaisesRegex(ValueError, "negative self_cross_control.*contradicts cross outcome seed_set"):
            assess_plant_regeneration_generational_empirical_input(document)

    def test_t0_homeolog_haplotype_and_non_mosaic_dosage_consistency(self):
        document = self.document("t0_plants", domain="D3")
        plant = next(item for item in document["t0_plants"] if item["mosaicism_state"] == "non_mosaic")
        plant["allele_dosage_state"] = "mixed"
        with self.assertRaisesRegex(ValueError, "non_mosaic subject cannot carry mixed allele dosage"):
            assess_plant_regeneration_generational_empirical_input(document)
        document = self.document("t0_plants", domain="D3")
        plant = next(item for item in document["t0_plants"] if item["mosaicism_state"] == "non_mosaic")
        plant["homeolog_resolution_state"] = "unresolved"
        with self.assertRaisesRegex(ValueError, "positive D3.*unresolved t0_plant homeolog/haplotype"):
            assess_plant_regeneration_generational_empirical_input(document)

    def test_resolved_t0_polyploid_and_apomictic_baselines_and_mirror(self):
        report = self.assert_complete(self.base_document)
        self.assertTrue(all(item["homeolog_resolution_state"] == "resolved" and item["haplotype_resolution_state"] == "resolved" for item in report["t0_plants"]))
        self.assert_complete(autonomous_apomictic_document())
        forged = copy.deepcopy(report)
        target = next(item for item in forged["t0_plants"] if item["arm_id"] == "TEST-arm-treated" and item["mosaicism_state"] == "non_mosaic")
        target["homeolog_resolution_state"] = "unresolved"
        with self.assertRaisesRegex(ValueError, "inconsistent|unresolved t0_plant homeolog/haplotype"):
            encode_plant_regeneration_generational_empirical(forged)

    def test_cycle_zero_ramet_substitution_cannot_lower_d3_resolution(self):
        document = self.document("requirements", "observations", domain="D3")
        requirement = next(item for item in document["requirements"] if item["domain"] == D3 and item["arm_id"] == "TEST-arm-treated" and item["role"] == "intended_edit")
        original = [item for item in document["observations"] if item["requirement_id"] == requirement["requirement_id"]]
        ramets = [item for item in document["ramets"] if item["arm_id"] == "TEST-arm-treated" and item["clonal_cycle_index"] == 0]
        requirement["subject_kind"] = "ramet"
        document["observations"] = [item for item in document["observations"] if item["requirement_id"] != requirement["requirement_id"]]
        for index, ramet in enumerate(ramets):
            observation = copy.deepcopy(original[index % len(original)])
            observation["observation_id"] = f"TEST-ramet-resolution-substitution-{index}"
            observation["subject_id"] = ramet["ramet_id"]
            observation["subject_kind"] = "ramet"
            document["observations"].append(observation)
        with self.assertRaisesRegex(ValueError, "whole-line resolved D3 role requires t0_plant"):
            assess_plant_regeneration_generational_empirical_input(document)

    def test_sector_specific_measurement_is_not_whole_line_completer_and_mirror(self):
        document = self.document("mosaic_sectors", "lineage_links", "transitions", "requirements", "observations", domain="D3")
        sectors = []
        for line in ("A", "B"):
            event = next(item for item in document["regeneration_events"] if item["regeneration_event_id"] == f"TEST-event-treated-{line}-direct_organogenesis")
            t0 = next(item for item in document["t0_plants"] if item["t0_plant_id"] == f"TEST-t0-treated-{line}-direct_organogenesis")
            sector_id = f"TEST-sector-unresolved-{line}"
            sector = {
                "mosaic_sector_id": sector_id, **{field: t0[field] for field in empirical.COMMON_SUBJECT_FIELDS},
                "sector_kind": "TEST-ONLY sector-specific unresolved measurement",
                "mosaicism_state": "mosaic", "chimerism_state": "chimeric", "allele_dosage_state": "mixed",
                "homeolog_resolution_state": "unresolved", "haplotype_resolution_state": "mixed",
                "mosaic_resolution_state": "unresolved", "outcome_status": "off_type",
            }
            document["mosaic_sectors"].append(sector)
            sectors.append(sector)
            document["lineage_links"].append({
                "link_id": f"TEST-sector-unresolved-link-{line}", "link_kind": "regeneration_sector",
                "from_id": event["regeneration_event_id"], "to_id": sector_id,
                "provenance": provenance(), "description": "TEST-ONLY unresolved sector ancestry.",
            })
            template = next(item for item in document["transitions"] if item["allocated_subject_ids"] == [event["regeneration_event_id"]] and item["from_stage"] == "regeneration_event")
            transition = copy.deepcopy(template)
            transition.update(
                transition_id=f"TEST-sector-unresolved-transition-{line}", allocated_native_unit="TEST-sector-allocation",
                advanced_child_ids=[sector_id], parent_child_links=[{"parent_id": event["regeneration_event_id"], "child_ids": [sector_id]}],
            )
            document["transitions"].append(transition)
        requirement = next(item for item in document["requirements"] if item["domain"] == D3 and item["arm_id"] == "TEST-arm-treated" and item["role"] == "intended_edit")
        requirement["subject_kind"] = "mosaic_sector"
        requirement["resolution_scope"] = "sector_specific"
        original = [item for item in document["observations"] if item["requirement_id"] == requirement["requirement_id"]]
        document["observations"] = [item for item in document["observations"] if item["requirement_id"] != requirement["requirement_id"]]
        for index, sector in enumerate(sectors):
            observation = copy.deepcopy(original[index])
            observation["observation_id"] = f"TEST-sector-unresolved-observation-{index}"
            observation["subject_id"] = sector["mosaic_sector_id"]
            observation["subject_kind"] = "mosaic_sector"
            document["observations"].append(observation)
        self.assert_blocked(document, D3, "whole_line_resolution_scope_missing", "sector_specific_not_whole_line_completer")
        report = self.assert_complete(self.domain_documents["D3"])
        forged = copy.deepcopy(report)
        forged["ramets"][0]["homeolog_resolution_state"] = "not-a-state"
        with self.assertRaisesRegex(ValueError, "unsupported homeolog/haplotype"):
            encode_plant_regeneration_generational_empirical(forged)

    def test_unresolved_subjects_negative_and_observed_zero_are_not_completers(self):
        for detection in ("negative", "observed_zero"):
            with self.subTest(detection=detection):
                document = self.document("t0_plants", "observations", domain="D3")
                for plant in document["t0_plants"]:
                    plant.update(
                        mosaicism_state="mosaic", chimerism_state="chimeric", allele_dosage_state="mixed",
                        homeolog_resolution_state="unresolved", haplotype_resolution_state="mixed",
                    )
                for observation in document["observations"]:
                    if observation["domain"] != D3:
                        continue
                    if detection == "observed_zero" and isinstance(observation["native_value"], Decimal):
                        observation.update(
                            detection_status="observed_zero", native_value=Decimal(0), lod=None, loq=None,
                            denominator_n=2, denominator_unit=observation["native_unit"], fully_ascertained=True,
                        )
                    else:
                        observation["detection_status"] = "negative"
                report = self.assert_blocked(
                    document, D3, "unresolved_whole_line_homeolog_haplotype", "chimeric_whole_line_subject",
                    "unresolved_mosaic_whole_line_subject", "mixed_or_unknown_whole_line_dosage",
                    "insufficient_independent_connected_components",
                )
                assessments = [item for item in report["observation_assessments"] if item["domain"] == D3 and item["subject_kind"] == "t0_plant"]
                self.assertTrue(assessments)
                self.assertTrue(all(item["empirical_status"] == "not_eligible" for item in assessments))
                self.assertIs(empirical._validate_emitted_report(report), report)

    def test_resolved_negative_and_observed_zero_evidence_remains_eligible(self):
        document = self.document("observations", domain="D3")
        for observation in document["observations"]:
            if observation["domain"] != D3:
                continue
            if isinstance(observation["native_value"], Decimal):
                observation.update(
                    detection_status="observed_zero", native_value=Decimal(0), lod=None, loq=None,
                    denominator_n=2, denominator_unit=observation["native_unit"], fully_ascertained=True,
                )
            else:
                observation["detection_status"] = "negative"
        report = self.assert_complete(document)
        assessments = [item for item in report["observation_assessments"] if item["domain"] == D3]
        self.assertTrue(assessments)
        self.assertTrue(all(item["empirical_status"] == "eligible_direct_measured" for item in assessments))


if __name__ == "__main__":
    unittest.main()
