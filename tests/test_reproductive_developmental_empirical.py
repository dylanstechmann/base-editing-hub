import copy
import io
import json
import os
import socket
import tempfile
import threading
import tracemalloc
import unittest
from contextlib import redirect_stderr, redirect_stdout
from decimal import Decimal, Inexact, Rounded, localcontext
from pathlib import Path
from unittest import mock

from baseevidence import cli as cli_module
from baseevidence import reproductive_developmental_empirical as empirical
from baseevidence.cli import main
from baseevidence.reproductive_developmental_empirical import (
    D1,
    D2,
    D3,
    D4,
    D5,
    D6,
    D7,
    D8,
    EMPIRICAL_DOMAINS,
    INPUT_SCHEMA_ID,
    SCHEMA_ID,
    assess_reproductive_developmental_empirical_input,
    encode_reproductive_developmental_empirical,
    load_reproductive_developmental_empirical_input,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
EXAMPLE_PATH = REPO_ROOT / "examples" / "reproductive_developmental_empirical_demo.json"


def provenance(kind="measured"):
    return {
        "record_kind": kind,
        "source_description": f"TEST-ONLY wholly invented declared {kind} provenance; no biological record exists.",
        "source_locator": f"TEST-ONLY://invented/reproductive-developmental/{kind}",
    }


def disposition():
    return {
        "early_death": False, "withdrawn_or_lost": False, "validly_excluded": False,
        "unknown_disposition": False, "destructive_sampling": False, "loss_to_followup": False,
        "terminal_time": None, "terminal_prescheduled": None, "reason": None,
    }


def encoded(document):
    return empirical._canonical_json(document) + b"\n"


def reverse_arrays(value):
    if isinstance(value, dict):
        return {key: reverse_arrays(value[key]) for key in reversed(list(value))}
    if isinstance(value, list):
        return [reverse_arrays(item) for item in reversed(value)]
    return value


def measured_document(model_class="animal", support="in_utero", multigenerational=False):
    """Wholly invented TEST-ONLY positive fixture; measured labels are not biological evidence."""
    if model_class not in ("human", "animal"):
        raise ValueError(model_class)
    if support not in ("in_utero", "preimplantation_culture", "postimplantation_embryo_support", "artificial_womb_fetal_support"):
        raise ValueError(support)
    if multigenerational and (model_class != "animal" or support != "in_utero"):
        raise ValueError("multigenerational fixture is animal in-utero")
    ex_utero = support != "in_utero"
    species = f"TEST-ONLY-invented-{model_class}-species"
    support_id = f"TEST-support-{support}"
    support_kinds = [support] if ex_utero else []
    generations = []
    last_generation = 3 if multigenerational else 1
    for index in range(last_generation + 1):
        generations.append({
            "generation_id": f"TEST-gen-F{index}", "generation_index": index,
            "parent_generation_id": f"TEST-gen-F{index - 1}" if index else None,
            "support_context_id": support_id,
            "description": "TEST-ONLY contiguous native generation; no skipping or genotype-based generation relabeling.",
        })
    arms = []
    for code, role, control in (
        ("treated", "treated", None), ("untreated", "comparator", "untreated"), ("editor-null", "comparator", "editor_null"),
    ):
        arms.append({
            "arm_id": f"TEST-arm-{code}", "role": role, "control_kind": control,
            "formulation_id": "TEST-formulation" if code == "treated" else f"TEST-{code}-formulation",
            "route_id": "TEST-route", "target_id": "TEST-target",
            "description": "TEST-ONLY independently allocated treated or exact matched control arm; no cross-arm reuse.",
        })
    strata = [{
        "stratum_id": "TEST-stratum", "species_id": species, "sex": "TEST-sex-stratum",
        "strain_id": "TEST-strain", "age_cohort": "TEST-age", "disease_model_class": "TEST-disease-model",
        "description": "TEST-ONLY one native species/strain/age/disease stratum; no cross-stratum pooling.",
    }]
    document = {
        "schema_id": INPUT_SCHEMA_ID,
        "dataset_id": f"TEST-ONLY-DECLARED-MEASURED-{model_class}-{support}-MULTI-{multigenerational}-UNVERIFIED",
        "scope_id": f"TEST-ONLY-{model_class}-{support}-scope", "species_id": species, "model_class": model_class,
        "intervention": {
            "intervention_id": "TEST-intervention", "formulation_id": "TEST-formulation",
            "editor_used": True, "vector_used": False, "payload_used": True,
            "direct_exposure_generation_ids": ["TEST-gen-F0"],
            "description": "TEST-ONLY wholly invented editor/formulation identity; parent exposure is not transmission or safety.",
        },
        "administration_route": {"route_id": "TEST-route", "description": "TEST-ONLY one native route bound to every arm."},
        "target": {"target_id": "TEST-target", "description": "TEST-ONLY one native reproductive target identity."},
        "time_unit": "TEST-native-time-unit",
        "support_context": {
            "support_context_id": support_id, "mode": "ex_utero" if ex_utero else "in_utero",
            "support_kinds": support_kinds, "artificial_womb_declared": support == "artificial_womb_fetal_support",
            "declaration": (
                "TEST-ONLY explicit artificial-womb fetal-support declaration; support survival is not birth, complete ectogenesis, equivalent gestation, or offspring health."
                if support == "artificial_womb_fetal_support" else
                "TEST-ONLY explicit ex-utero embryo culture; not in-utero pregnancy, birth, or complete ectogenesis."
                if ex_utero else "TEST-ONLY in-utero gestational scope; no ex-utero substitution."
            ),
            "rationale": "TEST-ONLY one native support context; stages and support kinds are never pooled or converted.",
        },
        "research_scope": {
            "description": "TEST-ONLY declared native human/animal reproductive/developmental research scope; no clinical claim.",
            "required_control_kinds": ["untreated", "editor_null"],
            "domain_applicability": {},
            "clinical_mating_records_applicable": model_class == "human",
            "clinical_mating_records_rationale": (
                "TEST-ONLY human clinical pregnancies are directly registered; no animal mating-attempt, research biopsy, or necropsy requirement is fabricated."
                if model_class == "human" else None
            ),
            "multigenerational_scope_rationale": (
                "TEST-ONLY independently founded F0 lineages retain F1 and F2 own mating, pregnancy, birth, and offspring accounting; F1 transmission alone is insufficient."
                if multigenerational else "TEST-ONLY multigenerational reproduction is outside this scope; no F1-to-F2 safety inference."
            ),
            "rationale": "TEST-ONLY structured applicability per domain; no surrogate, cross-species, stage, generation, or support pooling.",
        },
        "provenance": provenance(), "strata": strata, "arms": arms,
        "formulations": [
            {
                "formulation_id": "TEST-formulation", "formulation_kind": "active",
                "contains_editor": True, "contains_vector": False, "contains_payload": True,
                "provenance": provenance(), "description": "TEST-ONLY declared active formulation record.",
            },
            {
                "formulation_id": "TEST-untreated-formulation", "formulation_kind": "untreated",
                "contains_editor": False, "contains_vector": False, "contains_payload": False,
                "provenance": provenance(), "description": "TEST-ONLY untreated record with every active component absent.",
            },
            {
                "formulation_id": "TEST-editor-null-formulation", "formulation_kind": "editor_null",
                "contains_editor": False, "contains_vector": False, "contains_payload": True,
                "provenance": provenance(), "description": "TEST-ONLY editor-null record retaining payload without editor or vector.",
            },
        ],
        "assignment_clusters": [],
        "parents": [], "matings": [], "pregnancies": [], "birth_cohorts": [], "conceptuses": [],
        "support_episodes": [], "offspring": [], "generations": generations, "lineage_links": [],
        "stage_transitions": [], "requirements": [], "assays": [], "qc_records": [], "observations": [],
        "evidence_ledger": {},
        "limitations": "TEST-ONLY wholly invented measured-looking fixture. No real parent, mating, pregnancy, conceptus, support episode, birth, offspring, assay, QC, or biological evidence exists.",
    }
    registry_by_kind = {
        "parent": ("parents", "parent_id"), "mating": ("matings", "mating_id"), "pregnancy": ("pregnancies", "pregnancy_id"),
        "birth_cohort": ("birth_cohorts", "birth_cohort_id"), "conceptus": ("conceptuses", "conceptus_id"),
        "support_episode": ("support_episodes", "support_episode_id"), "offspring": ("offspring", "offspring_id"),
        "stage_transition": ("stage_transitions", "transition_id"),
    }

    def scope(arm_id, generation_id, cluster_id, founder):
        return {
            "arm_id": arm_id, "stratum_id": "TEST-stratum", "generation_id": generation_id,
            "support_context_id": support_id, "assignment_cluster_id": cluster_id, "founding_lineage_id": founder,
        }

    def link(kind, source, target):
        document["lineage_links"].append({
            "link_id": f"TEST-link-{kind}-{source}-{target}", "link_kind": kind, "from_id": source, "to_id": target,
            "provenance": provenance(), "description": "TEST-ONLY distinct typed lineage link; genetic, gestational, transfer, support, birth, and rearing links never substitute.",
        })

    def transition(transition_id, arm_id, generation_id, cluster_id, founder, from_stage, to_stage, allocated, category):
        document["stage_transitions"].append({
            "transition_id": transition_id, **scope(arm_id, generation_id, cluster_id, founder),
            "from_stage": from_stage, "to_stage": to_stage, "allocated_subject_ids": allocated,
            "advanced_subject_ids": allocated if category == "advanced" else [],
            "lost_subject_ids": allocated if category == "lost" else [],
            "validly_excluded_subject_ids": allocated if category == "excluded" else [],
            "unknown_subject_ids": allocated if category == "unknown" else [],
            "provenance": provenance(), "description": "TEST-ONLY exact allocated=advanced+lost+validly_excluded+unknown native transition accounting.",
        })

    for arm in arms:
        arm_id = arm["arm_id"]
        arm_code = arm_id.removeprefix("TEST-arm-")
        for founder_code in ("A", "B"):
            founder = f"TEST-cluster-{arm_code}-F0-{founder_code}"
            parents_by_generation = {}
            for generation_index in range(3 if multigenerational else 1):
                generation_id = f"TEST-gen-F{generation_index}"
                cluster_id = f"TEST-cluster-{arm_code}-F{generation_index}-{founder_code}"
                document["assignment_clusters"].append({
                    "cluster_id": cluster_id, "arm_id": arm_id, "stratum_id": "TEST-stratum",
                    "generation_id": generation_id, "support_context_id": support_id,
                    "cluster_kind": "independent_mating_litter_and_lineage_cluster", "provenance": provenance(),
                    "description": "TEST-ONLY one independent assignment cluster; technical samples, siblings, cousins, recipients, and runs never increase n.",
                })
                sire_id = f"TEST-parent-sire-{arm_code}-F{generation_index}-{founder_code}"
                dam_id = f"TEST-parent-dam-{arm_code}-F{generation_index}-{founder_code}"
                source_pair = parents_by_generation.get(generation_index - 1)
                for parent_id, sex, roles, source_id in (
                    (sire_id, "TEST-male", ["genetic_sire", "rearing_parent"], source_pair[0] if source_pair else None),
                    (dam_id, "TEST-female", ["genetic_dam", "gestational_carrier", "rearing_parent"], source_pair[1] if source_pair else None),
                ):
                    document["parents"].append({
                        "parent_id": parent_id, **scope(arm_id, generation_id, cluster_id, founder),
                        "source_offspring_id": source_id, "sex": sex, "roles": roles,
                        "provenance": provenance(), "disposition": disposition(),
                        "description": "TEST-ONLY per-parent/sex/role fertility record; gamete/endocrine/organ findings do not substitute for function.",
                    })
                    if source_id is not None:
                        link("reproductive_maturation", source_id, parent_id)
                parents_by_generation[generation_index] = (sire_id, dam_id)
                if not multigenerational and generation_index > 0:
                    continue
                mating_id = f"TEST-mating-{arm_code}-F{generation_index}-{founder_code}"
                if model_class == "animal":
                    document["matings"].append({
                        "mating_id": mating_id, **scope(arm_id, generation_id, cluster_id, founder),
                        "sire_parent_id": sire_id, "dam_parent_id": dam_id, "attempt_number": 1,
                        "conception_status": "conceived", "provenance": provenance(), "disposition": disposition(),
                        "description": "TEST-ONLY one mating attempt within one independent sire/dam cluster; repeated attempts never create n.",
                    })
                    link("genetic_sire", sire_id, mating_id)
                    link("genetic_dam", dam_id, mating_id)
                pregnancy_id = f"TEST-pregnancy-{arm_code}-F{generation_index}-{founder_code}"
                if not ex_utero:
                    document["pregnancies"].append({
                        "pregnancy_id": pregnancy_id, **scope(arm_id, generation_id, cluster_id, founder),
                        "source_mating_id": mating_id if model_class == "animal" else None,
                        "genetic_sire_parent_id": sire_id, "genetic_dam_parent_id": dam_id,
                        "gestational_carrier_parent_id": dam_id, "outcome_status": "birth",
                        "provenance": provenance(), "disposition": disposition(),
                        "description": "TEST-ONLY native in-utero pregnancy/maternal-fetal dyad; no ex-utero substitution.",
                    })
                    if model_class == "animal":
                        link("conception", mating_id, pregnancy_id)
                    link("genetic_sire", sire_id, pregnancy_id)
                    link("genetic_dam", dam_id, pregnancy_id)
                    link("gestational", dam_id, pregnancy_id)
                child_generation_index = generation_index + 1
                child_generation_id = f"TEST-gen-F{child_generation_index}"
                child_cluster_id = f"TEST-cluster-{arm_code}-F{child_generation_index}-{founder_code}"
                document["assignment_clusters"].append({
                    "cluster_id": child_cluster_id, "arm_id": arm_id, "stratum_id": "TEST-stratum",
                    "generation_id": child_generation_id, "support_context_id": support_id,
                    "cluster_kind": "birth_offspring_and_lineage_cluster", "provenance": provenance(),
                    "description": "TEST-ONLY native child-generation assignment cluster; birth/litter and founding links remain separate.",
                })
                cohort_id = f"TEST-birth-{arm_code}-F{child_generation_index}-{founder_code}"
                child_ids = []
                for child_number in (1, 2):
                    conceptus_id = f"TEST-conceptus-{arm_code}-F{child_generation_index}-{founder_code}-{child_number}"
                    offspring_id = f"TEST-offspring-{arm_code}-F{child_generation_index}-{founder_code}-{child_number}"
                    child_ids.append(conceptus_id)
                    entry_stage = "fetus" if support == "artificial_womb_fetal_support" else "postimplantation_embryo" if support == "postimplantation_embryo_support" else "zygote"
                    exit_stage = "preimplantation_embryo" if support == "preimplantation_culture" else "fetus"
                    document["conceptuses"].append({
                        "conceptus_id": conceptus_id, **scope(arm_id, child_generation_id, child_cluster_id, founder),
                        "source_pregnancy_id": pregnancy_id if not ex_utero else None,
                        "source_mating_id": mating_id if model_class == "animal" else None,
                        "genetic_sire_parent_id": sire_id, "genetic_dam_parent_id": dam_id,
                        "gestational_carrier_parent_id": dam_id if not ex_utero else None,
                        "support_kind": support if ex_utero else None,
                        "entry_stage": entry_stage, "lineage_stage": exit_stage if ex_utero else "fetus",
                        "current_outcome": "support_survived" if ex_utero else "live_born",
                        "provenance": provenance(), "disposition": disposition(),
                        "description": "TEST-ONLY per-conceptus native stage and lineage; editing or PGT is not developmental safety.",
                    })
                    if model_class == "animal":
                        link("conception", mating_id, conceptus_id)
                    link("genetic_sire", sire_id, conceptus_id)
                    link("genetic_dam", dam_id, conceptus_id)
                    if not ex_utero:
                        link("gestational", pregnancy_id, conceptus_id)
                    else:
                        episode_id = f"TEST-support-episode-{arm_code}-F{child_generation_index}-{founder_code}-{child_number}"
                        document["support_episodes"].append({
                            "support_episode_id": episode_id, **scope(arm_id, child_generation_id, child_cluster_id, founder),
                            "conceptus_id": conceptus_id, "support_kind": support,
                            "entry_stage": entry_stage, "exit_stage": exit_stage,
                            "native_duration": Decimal("1.25"), "device_run_id": f"TEST-device-run-{arm_code}-{founder_code}",
                            "culture_run_id": f"TEST-culture-run-{arm_code}-{founder_code}", "outcome_status": "support_survived",
                            "provenance": provenance(), "disposition": disposition(),
                            "description": "TEST-ONLY per-conceptus support episode; shared device/culture runs are not biological n and survival is not birth.",
                        })
                        link("support", conceptus_id, episode_id)
                    if not ex_utero:
                        document["offspring"].append({
                            "offspring_id": offspring_id, **scope(arm_id, child_generation_id, child_cluster_id, founder),
                            "conceptus_id": conceptus_id, "birth_cohort_id": cohort_id,
                            "birth_cluster_id": cluster_id, "rearing_cluster_id": cluster_id,
                            "outcome_status": "surviving", "provenance": provenance(), "disposition": disposition(),
                            "description": "TEST-ONLY per-offspring longitudinal record with litter/mating clustering and retained genetic/rearing lineage.",
                        })
                        link("birth", conceptus_id, offspring_id)
                        link("rearing", sire_id, offspring_id)
                        link("rearing", dam_id, offspring_id)
                if not ex_utero:
                    document["birth_cohorts"].append({
                        "birth_cohort_id": cohort_id, **scope(arm_id, child_generation_id, child_cluster_id, founder),
                        "pregnancy_id": pregnancy_id,
                        "cohort_kind": "human_birth_cohort" if model_class == "human" else "animal_litter",
                        "conceptus_ids": child_ids, "litter_cluster_id": cluster_id, "outcome_status": "live_birth",
                        "provenance": provenance(), "disposition": disposition(),
                        "description": "TEST-ONLY human birth cohort or animal litter; litter size is not parent n and fostering retains lineage.",
                    })
                    link("birth_allocation", pregnancy_id, cohort_id)
                    for conceptus_id in child_ids:
                        link("birth_allocation", conceptus_id, cohort_id)
                if model_class == "animal":
                    transition(
                        f"TEST-transition-mating-{arm_code}-F{generation_index}-{founder_code}", arm_id, generation_id,
                        cluster_id, founder, "mating_attempt", "conception", [mating_id], "advanced",
                    )
                if not ex_utero:
                    transition(
                        f"TEST-transition-pregnancy-{arm_code}-F{generation_index}-{founder_code}", arm_id, generation_id,
                        cluster_id, founder, "pregnancy", "birth_allocation", [pregnancy_id], "advanced",
                    )
                transition(
                    f"TEST-transition-conceptus-{arm_code}-F{child_generation_index}-{founder_code}", arm_id, child_generation_id,
                    child_cluster_id, founder, "conceptus", "support_exit" if ex_utero else "birth", child_ids, "advanced",
                )
                if not ex_utero:
                    offspring_ids = [
                        f"TEST-offspring-{arm_code}-F{child_generation_index}-{founder_code}-{number}" for number in (1, 2)
                    ]
                    transition(
                        f"TEST-transition-offspring-{arm_code}-F{child_generation_index}-{founder_code}", arm_id, child_generation_id,
                        child_cluster_id, founder, "birth", "developmental_followup", offspring_ids, "advanced",
                    )
                    parents_by_generation[generation_index] = tuple(offspring_ids)

    document["assignment_clusters"] = list({item["cluster_id"]: item for item in document["assignment_clusters"]}.values())
    applicability_specs = {
        "D1": (True, list(range(3 if multigenerational else 1))),
        "D2": (True, [last_generation] if not multigenerational else [1, 2, 3]),
        "D3": (not ex_utero, list(range(3 if multigenerational else 1))),
        "D4": (ex_utero, [1]),
        "D5": (True, [1] if model_class == "human" and ex_utero else list(range(last_generation + 1))),
        "D6": (not ex_utero, [1] if not multigenerational else [1, 2, 3]),
        "D7": (not ex_utero, [1] if not multigenerational else [1, 2]),
        "D8": (multigenerational, [1, 2]),
    }
    domain_by_code = {code: getattr(empirical, code) for code in applicability_specs}
    all_arm_ids = [item["arm_id"] for item in arms]
    for code, (applicable, generation_indices) in applicability_specs.items():
        generation_ids = [f"TEST-gen-F{index}" for index in generation_indices] if applicable else []
        document["research_scope"]["domain_applicability"][code] = {
            "applicable": applicable,
            "rationale": f"TEST-ONLY {code} exact applicability and native scope; no surrogate substitution or scope pooling.",
            "arm_ids": all_arm_ids if applicable else [], "stratum_ids": ["TEST-stratum"] if applicable else [],
            "generation_ids": generation_ids, "support_context_ids": [support_id] if applicable else [],
        }
        domain = domain_by_code[code]
        ledger_entry = {
            "status": "sufficient_for_research_evidence", "provenance": provenance(),
            "treated_arm_ids": ["TEST-arm-treated"] if applicable else [],
            "comparator_arm_ids": ["TEST-arm-untreated", "TEST-arm-editor-null"] if applicable else [],
            "required_requirement_ids": [], "requirements_prespecified": applicable,
            "declared_common_completer_cluster_ids": [],
            "limitations": f"TEST-ONLY {code} native accounting; no safety, efficacy, ectogenesis, readiness, or risk inference.",
        }
        document["evidence_ledger"][empirical.DOMAIN_LEDGER_KEYS[domain]] = ledger_entry
        if not applicable:
            continue
        role_specs = {
            "D1": [("parent", role) for role in sorted(empirical.REQUIRED_ROLES[empirical.D1])],
            "D2": [("conceptus", role) for role in ("intended_edit", "bystander_edit", "off_target_edit", "mosaicism", "germline_transmission")],
            "D3": ([("mating", "mating_attempt_outcome")] if model_class == "animal" else []) + [
                ("pregnancy", role) for role in ("implantation", "pregnancy_maintenance", "placental_function", "maternal_fetal_dyad")
            ],
            "D4": [("support_episode", empirical.SUPPORT_ROLE_BY_KIND.get(support, "device_run_status_proxy"))],
            "D5": [("stage_transition", role) for role in sorted(empirical.REQUIRED_ROLES[empirical.D5])],
            "D6": [("birth_cohort", "human_birth_outcome" if model_class == "human" else "animal_litter_outcome")] + [
                ("conceptus", role) for role in ("live_birth", "stillbirth", "congenital_defect", "neonatal_disposition")
            ],
            "D7": [("offspring", role) for role in sorted(empirical.REQUIRED_ROLES[empirical.D7])],
            "D8": [("mating", "own_mating"), ("pregnancy", "own_pregnancy"), ("birth_cohort", "own_birth"), ("birth_cohort", "own_offspring")],
        }[code]
        for generation_index in generation_indices:
            generation_id = f"TEST-gen-F{generation_index}"
            for subject_kind, role in role_specs:
                requirement_id = f"TEST-req-{code}-{generation_id}-{subject_kind}-{role}"
                if model_class == "human" and code in ("D1", "D3", "D6", "D7", "D8"):
                    mode = "clinical"
                elif code == "D4":
                    mode = "ex_utero_research"
                elif code == "D7":
                    mode = "longitudinal"
                else:
                    mode = "ex_utero_research" if ex_utero else "in_utero_research"
                schedule = [Decimal(0), Decimal(1)] if code == "D7" else [Decimal(0)]
                stage = support if code == "D4" else role
                requirement = {
                    "requirement_id": requirement_id, "domain": domain, "role": role, "subject_kind": subject_kind,
                    "arm_id": None, "stratum_id": "TEST-stratum", "generation_id": generation_id,
                    "support_context_id": support_id, "stage": stage, "native_unit": f"TEST-native-{role}-unit",
                    "collection_mode": mode, "schedule": schedule, "prespecified": True,
                    "description": "TEST-ONLY prespecified native requirement; direct functional endpoints remain distinct from every proxy.",
                }
                assay_kind, quantitative = empirical._expected_assay(requirement)
                assay_id = f"TEST-assay-{requirement_id}"
                assay = {
                    "assay_id": assay_id, "domain": domain, "kind": assay_kind, "quantitative": quantitative,
                    "species_id": species, "reagent_id": f"TEST-reagent-{role}", "reagent_species_id": species,
                    "matrix_appropriate": True, "stage_appropriate": True, "provenance": provenance(),
                    "direct_empirical": True, "direct_measurement": True,
                    "description": "TEST-ONLY declared species/reagent/stage-matched direct native assay; wholly invented and unverified.",
                }
                document["assays"].append(assay)
                for component in empirical._required_qc_components(assay, requirement):
                    document["qc_records"].append({
                        "qc_id": f"TEST-qc-{requirement_id}-{component}", "assay_id": assay_id,
                        "component": component, "status": "passed", "provenance": provenance(),
                        "direct_empirical": True, "direct_measurement": True,
                        "description": "TEST-ONLY declared passing direct domain-specific native QC; no synthetic QC satisfies empirical gates.",
                    })
                for arm_id in all_arm_ids:
                    arm_requirement = copy.deepcopy(requirement)
                    arm_requirement["requirement_id"] = f"{requirement_id}-{arm_id}"
                    arm_requirement["arm_id"] = arm_id
                    document["requirements"].append(arm_requirement)
                    arm_assay = copy.deepcopy(assay)
                    arm_assay["assay_id"] = f"{assay_id}-{arm_id}"
                    document["assays"].append(arm_assay)
                    for component in empirical._required_qc_components(arm_assay, arm_requirement):
                        document["qc_records"].append({
                            "qc_id": f"TEST-qc-{requirement_id}-{arm_id}-{component}", "assay_id": arm_assay["assay_id"],
                            "component": component, "status": "passed", "provenance": provenance(),
                            "direct_empirical": True, "direct_measurement": True,
                            "description": "TEST-ONLY passing per-arm native assay QC; control and treated scopes stay matched.",
                        })
                    registry_name, id_field = registry_by_kind[subject_kind]
                    birth_allocated = {item for cohort in document["birth_cohorts"] for item in cohort["conceptus_ids"]}
                    for subject in list(document[registry_name]):
                        if any(subject[field] != arm_requirement[field] for field in empirical.SCOPE_FIELDS):
                            continue
                        if code == "D6" and subject_kind == "conceptus" and subject[id_field] not in birth_allocated:
                            continue
                        if subject_kind == "parent" and not any(item in subject["roles"] for item in ("genetic_sire", "genetic_dam", "gestational_carrier")):
                            continue
                        for occurrence_time in schedule:
                            detection_status = "negative" if code == "D6" and role == "stillbirth" else "positive"
                            document["observations"].append({
                                "observation_id": f"TEST-obs-{arm_requirement['requirement_id']}-{subject[id_field]}-{occurrence_time}",
                                "domain": domain, "requirement_id": arm_requirement["requirement_id"], "assay_id": arm_assay["assay_id"],
                                "subject_id": subject[id_field], "subject_kind": subject_kind,
                                **{field: arm_requirement[field] for field in empirical.SCOPE_FIELDS},
                                "scheduled_time": occurrence_time, "actual_time": occurrence_time,
                                "status": "measured", "status_reason": None, "detection_status": detection_status,
                                "provenance": provenance(), "direct_empirical": True, "direct_measurement": True,
                                "native_value": Decimal("1.25") if quantitative else (
                                    "TEST-ONLY measured negative native finding; observation only, not absence, equivalence, or safety."
                                    if detection_status == "negative" else
                                    "TEST-ONLY measured positive native functional finding; observation only, not safety or harm."
                                ),
                                "native_unit": arm_requirement["native_unit"],
                                "lod": Decimal("0.01") if quantitative else None, "loq": Decimal("0.05") if quantitative else None,
                                "source_context": mode, "technical_artifact_kind": "technical_replicate", "technical_artifact_count": 1,
                                "description": "TEST-ONLY wholly invented measured-looking positive native observation; never biological evidence or automatic safety/harm.",
                            })
                    ledger_entry["required_requirement_ids"].append(arm_requirement["requirement_id"])
        # Every generated requirement is completely observed, so its independent-cluster intersection is the fixture's declared floor.
        common_clusters = set()
        for requirement in document["requirements"]:
            if requirement["domain"] != domain:
                continue
            registry_name, id_field = registry_by_kind[requirement["subject_kind"]]
            for subject in document[registry_name]:
                if any(subject[field] != requirement[field] for field in empirical.SCOPE_FIELDS):
                    continue
                if code == "D6" and subject_kind == "conceptus":
                    continue
                if code == "D7":
                    common_clusters.add(subject["birth_cluster_id"])
                elif code == "D8":
                    common_clusters.add(subject["founding_lineage_id"])
                else:
                    common_clusters.add(subject["assignment_cluster_id"])
        if code == "D6":
            common_clusters = {
                item["assignment_cluster_id"] for item in document["birth_cohorts"]
            }
        ledger_entry["declared_common_completer_cluster_ids"] = sorted(common_clusters)
    # One assay/QC template was registered before per-arm copies; remove the unreferenced templates.
    referenced_assays = {item["assay_id"] for item in document["observations"]}
    document["assays"] = [item for item in document["assays"] if item["assay_id"] in referenced_assays]
    document["qc_records"] = [item for item in document["qc_records"] if item["assay_id"] in referenced_assays]
    return document


def remove_requirements(document, predicate):
    requirement_ids = {item["requirement_id"] for item in document["requirements"] if predicate(item)}
    assay_ids = {item["assay_id"] for item in document["observations"] if item["requirement_id"] in requirement_ids}
    document["requirements"] = [item for item in document["requirements"] if item["requirement_id"] not in requirement_ids]
    document["observations"] = [item for item in document["observations"] if item["requirement_id"] not in requirement_ids]
    document["assays"] = [item for item in document["assays"] if item["assay_id"] not in assay_ids]
    document["qc_records"] = [item for item in document["qc_records"] if item["assay_id"] not in assay_ids]
    for entry in document["evidence_ledger"].values():
        entry["required_requirement_ids"] = [item for item in entry["required_requirement_ids"] if item not in requirement_ids]
    return requirement_ids


def clone_subject_observations(document, old_id, new_id, *, domains=None):
    clones = []
    for observation in document["observations"]:
        if observation["subject_id"] != old_id or domains is not None and observation["domain"] not in domains:
            continue
        clone = copy.deepcopy(observation)
        clone["observation_id"] += f"-{new_id}"
        clone["subject_id"] = new_id
        clones.append(clone)
    document["observations"].extend(clones)


def add_nonconception(document):
    source = next(item for item in document["matings"] if item["arm_id"] == "TEST-arm-treated")
    new_id = source["mating_id"] + "-nonconception"
    clone = copy.deepcopy(source)
    clone.update(mating_id=new_id, attempt_number=2, conception_status="not_conceived")
    document["matings"].append(clone)
    for link in list(document["lineage_links"]):
        if link["to_id"] == source["mating_id"]:
            new_link = copy.deepcopy(link)
            new_link.update(link_id=link["link_id"] + "-nonconception", to_id=new_id)
            document["lineage_links"].append(new_link)
    clone_subject_observations(document, source["mating_id"], new_id)
    transition = next(item for item in document["stage_transitions"] if item["allocated_subject_ids"] == [source["mating_id"]])
    new_transition = copy.deepcopy(transition)
    new_transition.update(
        transition_id=transition["transition_id"] + "-nonconception", allocated_subject_ids=[new_id],
        advanced_subject_ids=[], lost_subject_ids=[new_id], validly_excluded_subject_ids=[], unknown_subject_ids=[],
    )
    document["stage_transitions"].append(new_transition)
    clone_subject_observations(document, transition["transition_id"], new_transition["transition_id"])
    return new_id


def add_zero_litter(document):
    source = next(item for item in document["pregnancies"] if item["arm_id"] == "TEST-arm-treated")
    new_id = source["pregnancy_id"] + "-zero-litter"
    clone = copy.deepcopy(source)
    clone.update(pregnancy_id=new_id, outcome_status="zero_litter")
    document["pregnancies"].append(clone)
    for link in list(document["lineage_links"]):
        if link["to_id"] == source["pregnancy_id"]:
            new_link = copy.deepcopy(link)
            new_link.update(link_id=link["link_id"] + "-zero-litter", to_id=new_id)
            document["lineage_links"].append(new_link)
    clone_subject_observations(document, source["pregnancy_id"], new_id)
    transition = next(item for item in document["stage_transitions"] if item["allocated_subject_ids"] == [source["pregnancy_id"]])
    new_transition = copy.deepcopy(transition)
    new_transition.update(
        transition_id=transition["transition_id"] + "-zero-litter", allocated_subject_ids=[new_id],
        advanced_subject_ids=[], lost_subject_ids=[new_id], validly_excluded_subject_ids=[], unknown_subject_ids=[],
    )
    document["stage_transitions"].append(new_transition)
    clone_subject_observations(document, transition["transition_id"], new_transition["transition_id"])
    return new_id


def add_resorption(document):
    source = next(item for item in document["conceptuses"] if item["arm_id"] == "TEST-arm-treated")
    new_id = source["conceptus_id"] + "-resorbed"
    clone = copy.deepcopy(source)
    clone.update(conceptus_id=new_id, current_outcome="resorbed")
    document["conceptuses"].append(clone)
    retained = {"conception", "genetic_sire", "genetic_dam", "gestational", "embryo_transfer"}
    for link in list(document["lineage_links"]):
        if link["to_id"] == source["conceptus_id"] and link["link_kind"] in retained:
            new_link = copy.deepcopy(link)
            new_link.update(link_id=link["link_id"] + "-resorbed", to_id=new_id)
            document["lineage_links"].append(new_link)
    clone_subject_observations(document, source["conceptus_id"], new_id, domains={D2})
    transition = next(item for item in document["stage_transitions"] if source["conceptus_id"] in item["allocated_subject_ids"])
    new_transition = copy.deepcopy(transition)
    new_transition.update(
        transition_id=transition["transition_id"] + "-resorbed", allocated_subject_ids=[new_id],
        advanced_subject_ids=[], lost_subject_ids=[new_id], validly_excluded_subject_ids=[], unknown_subject_ids=[],
    )
    document["stage_transitions"].append(new_transition)
    clone_subject_observations(document, transition["transition_id"], new_transition["transition_id"])
    return new_id


def control_only_document(document):
    treated_ids = {item["arm_id"] for item in document["arms"] if item["role"] == "treated"}
    for name in (
        "arms", "assignment_clusters", "parents", "matings", "pregnancies", "birth_cohorts",
        "conceptuses", "support_episodes", "offspring", "stage_transitions", "requirements", "observations",
    ):
        document[name] = [item for item in document[name] if item["arm_id"] not in treated_ids]
    subject_ids = {
        item[id_field]
        for name, id_field in (
            ("parents", "parent_id"), ("matings", "mating_id"), ("pregnancies", "pregnancy_id"),
            ("birth_cohorts", "birth_cohort_id"), ("conceptuses", "conceptus_id"),
            ("support_episodes", "support_episode_id"), ("offspring", "offspring_id"),
            ("stage_transitions", "transition_id"),
        )
        for item in document[name]
    }
    document["lineage_links"] = [item for item in document["lineage_links"] if item["from_id"] in subject_ids and item["to_id"] in subject_ids]
    requirement_ids = {item["requirement_id"] for item in document["requirements"]}
    assay_ids = {item["assay_id"] for item in document["observations"]}
    cluster_ids = {item["cluster_id"] for item in document["assignment_clusters"]}
    document["assays"] = [item for item in document["assays"] if item["assay_id"] in assay_ids]
    document["qc_records"] = [item for item in document["qc_records"] if item["assay_id"] in assay_ids]
    for applicability in document["research_scope"]["domain_applicability"].values():
        applicability["arm_ids"] = [item for item in applicability["arm_ids"] if item not in treated_ids]
    for entry in document["evidence_ledger"].values():
        entry["treated_arm_ids"] = []
        entry["required_requirement_ids"] = [item for item in entry["required_requirement_ids"] if item in requirement_ids]
        entry["declared_common_completer_cluster_ids"] = [item for item in entry["declared_common_completer_cluster_ids"] if item in cluster_ids]
    return document


class ReproductiveDevelopmentalEmpiricalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base_documents = {
            "human_in_utero": measured_document("human"),
            "animal_in_utero": measured_document("animal"),
            "human_embryo_culture": measured_document("human", "preimplantation_culture"),
            "animal_postimplantation_support": measured_document("animal", "postimplantation_embryo_support"),
            "animal_artificial_womb": measured_document("animal", "artificial_womb_fetal_support"),
            "animal_multigenerational": measured_document("animal", multigenerational=True),
        }

    def document(self, scope="animal_in_utero"):
        return copy.deepcopy(self.base_documents[scope])

    def assert_complete(self, document, label="valid"):
        report = assess_reproductive_developmental_empirical_input(document)
        self.assertTrue(report["research_completeness"]["gate_passed_for_research_evidence"], report["research_completeness"]["blocking_reasons"][:40])
        self.assertEqual(report["research_completeness"]["maximum_positive_claim"], "eligible_for_scoped_human_review", label)
        for domain in report["research_completeness"]["applicable_domains"]:
            self.assertTrue(report["evidence_gates"][domain]["gate_passed_for_research_evidence"], domain)
        self.assertTrue(all(value is False for value in report["readiness"].values()))
        return report

    def assert_blocked(self, document, domain, *codes):
        report = assess_reproductive_developmental_empirical_input(document)
        gate = report["evidence_gates"][domain]
        self.assertFalse(gate["gate_passed_for_research_evidence"])
        for code in codes:
            self.assertIn(code, gate["blocking_codes"], gate["blocking_reasons"][:40])
        self.assertNotEqual(report["research_completeness"]["maximum_positive_claim"], "eligible_for_scoped_human_review")
        return report

    def test_wholly_invented_positive_scopes(self):
        for scope in self.base_documents:
            with self.subTest(scope=scope):
                report = self.assert_complete(self.document(scope), scope)
                self.assertEqual(report["analysis_kind"], empirical.ANALYSIS_KIND)
                self.assertEqual(set(report["evidence_gates"]), set(EMPIRICAL_DOMAINS))

    def test_demo_is_synthetic_empty_failing_and_not_assessed(self):
        self.assertTrue(EXAMPLE_PATH.is_file())
        document = load_reproductive_developmental_empirical_input(EXAMPLE_PATH)
        self.assertEqual(document["provenance"]["record_kind"], "synthetic")
        self.assertTrue(document["support_context"]["artificial_womb_declared"])
        self.assertIn("ARTIFICIAL-WOMB", document["support_context"]["declaration"])
        self.assertEqual(document["observations"], [])
        report = assess_reproductive_developmental_empirical_input(document)
        self.assertEqual(report["research_completeness"]["maximum_positive_claim"], "none")
        self.assertTrue(all(gate["evidence_status"] == "not_assessed" for gate in report["evidence_gates"].values()))

    def test_measured_negative_findings_remain_visible_not_safety(self):
        document = self.document("human_in_utero")
        for observation in document["observations"]:
            if observation["domain"] == D6 and "live_birth" in observation["requirement_id"]:
                continue
            observation["detection_status"] = "negative"
            if isinstance(observation["native_value"], Decimal):
                observation["native_value"] = Decimal(0)
            else:
                observation["native_value"] = "TEST-ONLY measured negative native finding; not absence, safety, or equivalence."
        report = self.assert_complete(document, "measured-negative")
        self.assertTrue(report["domain_summaries"][D2]["negative_detection_observation_ids"])
        self.assertFalse(report["readiness"]["reproductive_safety_established"])
        self.assertFalse(report["inference_boundaries"]["equivalence_or_non_significance_claimed"])

    def test_applicability_and_support_contexts_fail_closed(self):
        for scope in ("human_embryo_culture", "animal_postimplantation_support", "animal_artificial_womb"):
            report = self.assert_complete(self.document(scope), scope)
            self.assertEqual(report["evidence_gates"][D3]["evidence_status"], "not_applicable")
            self.assertEqual(report["evidence_gates"][D6]["evidence_status"], "not_applicable")
            self.assertEqual(report["evidence_gates"][D4]["evidence_status"], "measured_complete_for_research_evidence")
        document = self.document("animal_artificial_womb")
        document["research_scope"]["domain_applicability"]["D3"] = copy.deepcopy(document["research_scope"]["domain_applicability"]["D4"])
        self.assert_blocked(document, D3, "ex_utero_cannot_satisfy_in_utero_or_birth")
        document = self.document("animal_in_utero")
        document["research_scope"]["domain_applicability"]["D4"] = copy.deepcopy(document["research_scope"]["domain_applicability"]["D3"])
        self.assert_blocked(document, D4, "ex_utero_cannot_satisfy_in_utero")
        document = self.document("animal_artificial_womb")
        document["support_context"]["support_kinds"] = ["preimplantation_culture"]
        with self.assertRaisesRegex(ValueError, "artificial_womb_declared"):
            assess_reproductive_developmental_empirical_input(document)

    def test_parental_function_and_germline_subgates_cannot_use_proxies(self):
        for role in empirical.REQUIRED_ROLES[D1]:
            with self.subTest(domain="D1", role=role):
                document = self.document("animal_in_utero")
                remove_requirements(document, lambda item, role=role: item["domain"] == D1 and item["role"] == role)
                self.assert_blocked(document, D1, "native_functional_subgate_missing")
        document = self.document("animal_in_utero")
        remove_requirements(document, lambda item: item["domain"] == D2 and item["role"] == "germline_transmission")
        report = self.assert_blocked(document, D2, "native_functional_subgate_missing")
        self.assertTrue(any("intended_edit" in item for item in report["domain_summaries"][D2]["positive_detection_observation_ids"]))
        document = self.document("animal_in_utero")
        for requirement in document["requirements"]:
            if requirement["domain"] == D2 and requirement["role"] == "germline_transmission":
                requirement["role"] = "genotype_or_pgt_proxy"
        self.assert_blocked(document, D2, "native_functional_subgate_missing", "proxy_cannot_substitute_native_function")
        role_cases = (
            (D1, "animal_in_utero", "functional_fertility", None),
            (D2, "animal_in_utero", "germline_transmission", None),
            (D3, "animal_in_utero", "placental_function", None),
            (D4, "animal_artificial_womb", "artificial_womb_support_survival", None),
            (D5, "animal_in_utero", "complete_ascertainment", None),
            (D6, "animal_in_utero", "live_birth", None),
            (D7, "animal_in_utero", "neurodevelopment", None),
            (D8, "animal_multigenerational", "own_birth", None),
            (D7, "animal_multigenerational", "growth", "TEST-gen-F2"),
            (D8, "animal_multigenerational", "own_birth", "TEST-gen-F2"),
        )
        for domain, scope, role, generation_id in role_cases:
            with self.subTest(scope=scope, domain=domain, role=role, generation=generation_id):
                document = self.document(scope)
                remove_requirements(
                    document,
                    lambda item, domain=domain, role=role, generation_id=generation_id: (
                        item["domain"] == domain and item["role"] == role and item["arm_id"] == "TEST-arm-treated"
                        and (generation_id is None or item["generation_id"] == generation_id)
                    ),
                )
                self.assert_blocked(document, domain, "native_scope_role_missing")
        document = self.document("animal_in_utero")
        remove_requirements(document, lambda item: item["domain"] == D1 and item["role"] == "functional_fertility" and item["arm_id"] == "TEST-arm-treated")
        report = self.assert_blocked(document, D1, "native_scope_role_missing")
        self.assertTrue(all(
            row["common_completer_cluster_n"] == 0
            for row in report["domain_summaries"][D1]["cohort_accounting"] if row["arm_id"] == "TEST-arm-treated"
        ))
        document = self.document("animal_in_utero")
        document["research_scope"]["domain_applicability"]["D1"]["stratum_ids"].append("TEST-other-stratum")
        self.assert_blocked(document, D1, "native_scope_role_missing")

    def test_human_clinical_records_do_not_force_animal_mating_or_necropsy(self):
        report = self.assert_complete(self.document("human_in_utero"))
        self.assertEqual(report["matings"], [])
        self.assertTrue(all(item["collection_mode"] == "clinical" for item in report["requirements"] if item["domain"] in (D1, D3, D6, D7, D8)))
        self.assertFalse(any(item["role"] == "mating_attempt_outcome" for item in report["requirements"]))
        document = self.document("animal_in_utero")
        remove_requirements(document, lambda item: item["domain"] == D3 and item["role"] == "mating_attempt_outcome")
        self.assert_blocked(document, D3, "native_functional_subgate_missing")

    def test_ex_utero_stages_device_proxy_and_shared_runs_are_distinct(self):
        document = self.document("animal_artificial_womb")
        for requirement in document["requirements"]:
            if requirement["domain"] == D4:
                requirement["stage"] = "preimplantation_culture"
        self.assert_blocked(document, D4, "ex_utero_support_stage_mismatch")
        for scope, target_kind, target_role in (
            ("human_embryo_culture", "artificial_womb_fetal_support", "artificial_womb_support_survival"),
            ("animal_postimplantation_support", "preimplantation_culture", "preimplantation_support_survival"),
            ("animal_artificial_womb", "preimplantation_culture", "preimplantation_support_survival"),
        ):
            with self.subTest(scope=scope, target_kind=target_kind):
                document = self.document(scope)
                for requirement in document["requirements"]:
                    if requirement["domain"] == D4:
                        requirement.update(stage=target_kind, role=target_role)
                for assay in document["assays"]:
                    if assay["domain"] == D4:
                        assay["kind"] = f"{target_role}_native_assay"
                report = self.assert_blocked(document, D4, "missing_native_subjects")
                self.assertTrue(any(
                    "support_requirement_stage_mismatch" in item["blocking_codes"]
                    for item in report["observation_assessments"] if item["domain"] == D4
                ))
        document = self.document("animal_artificial_womb")
        for requirement in document["requirements"]:
            if requirement["domain"] == D4:
                requirement["role"] = "device_run_status_proxy"
        self.assert_blocked(document, D4, "native_functional_subgate_missing", "proxy_cannot_substitute_native_function")
        document = self.document("animal_artificial_womb")
        episodes = [item for item in document["support_episodes"] if item["arm_id"] == "TEST-arm-treated" and item["founding_lineage_id"].endswith("-B")]
        donor = next(item for item in document["support_episodes"] if item["arm_id"] == "TEST-arm-treated" and item["founding_lineage_id"].endswith("-A"))
        for episode in episodes:
            episode.update(device_run_id=donor["device_run_id"], culture_run_id=donor["culture_run_id"])
        self.assert_blocked(document, D4, "shared_culture_or_device_run_pseudoreplication")
        document = self.document("animal_artificial_womb")
        document["support_episodes"][0]["entry_stage"] = "zygote"
        with self.assertRaisesRegex(ValueError, "entry/exit stages|entry stage"):
            assess_reproductive_developmental_empirical_input(document)
        document = self.document("animal_artificial_womb")
        document["support_episodes"][0]["native_duration"] = Decimal(0)
        with self.assertRaisesRegex(ValueError, "positive exact native duration"):
            assess_reproductive_developmental_empirical_input(document)

    def test_transition_zero_unknown_null_zero_denominator_and_overflow(self):
        document = self.document("animal_in_utero")
        report = self.assert_complete(document)
        row = report["stage_transition_accounting"][0]
        self.assertGreater(row["allocated_n"], 0)
        self.assertTrue(row["conservation_valid"])
        self.assertEqual(row["unknown_n"], 0)
        self.assertEqual(row["lost_n"], 0)
        self.assertTrue(row["observed_zero_lost"])
        self.assertIsNone(row["advanced_over_allocated"])
        document = self.document("animal_in_utero")
        transition = document["stage_transitions"][0]
        transition["lost_subject_ids"] = None
        report = self.assert_blocked(document, D5, "unknown_transition_accounting", "transition_not_conserved")
        row = next(item for item in report["stage_transition_accounting"] if item["transition_id"] == transition["transition_id"])
        self.assertIsNone(row["lost_n"])
        self.assertFalse(row["observed_zero_lost"])
        document = self.document("animal_in_utero")
        transition = document["stage_transitions"][0]
        allocated = transition["allocated_subject_ids"]
        transition.update(advanced_subject_ids=[], lost_subject_ids=[], validly_excluded_subject_ids=[], unknown_subject_ids=allocated)
        report = self.assert_blocked(document, D5, "unknown_loss_not_absence")
        row = next(item for item in report["stage_transition_accounting"] if item["transition_id"] == transition["transition_id"])
        self.assertFalse(row["observed_zero_lost"])
        document = self.document("animal_in_utero")
        transition = document["stage_transitions"][0]
        transition.update(allocated_subject_ids=[], advanced_subject_ids=[], lost_subject_ids=[], validly_excluded_subject_ids=[], unknown_subject_ids=[])
        report = self.assert_blocked(document, D5, "empty_allocation_denominator", "post_allocation_subject_omitted")
        row = next(item for item in report["stage_transition_accounting"] if item["transition_id"] == transition["transition_id"])
        self.assertEqual(row["allocated_n"], 0)
        self.assertEqual(row["rate_status"], "undefined_zero_denominator")
        self.assertIsNone(row["lost_over_allocated"])
        self.assertFalse(row["observed_zero_lost"])
        document = self.document("animal_in_utero")
        loss_observation = next(item for item in document["observations"] if item["domain"] == D5 and item["requirement_id"].find("loss_timing_and_cause") >= 0)
        loss_observation.update(status="unknown", status_reason="TEST-ONLY loss timing/cause unknown, not zero", native_value=None, detection_status="not_applicable", lod=None, loq=None)
        self.assert_blocked(document, D5, "observation_not_measured")
        document = self.document("animal_in_utero")
        transition = document["stage_transitions"][0]
        transition["advanced_subject_ids"] = transition["advanced_subject_ids"] + [document["parents"][0]["parent_id"]]
        report = self.assert_blocked(document, D5, "post_allocation_denominator_erasure", "transition_not_conserved")
        row = next(item for item in report["stage_transition_accounting"] if item["transition_id"] == transition["transition_id"])
        self.assertFalse(row["conservation_valid"])
        self.assertFalse(row["observed_zero_lost"])

    def test_nonconception_zero_litter_and_resorption_remain_allocated(self):
        for label, add in (("nonconception", add_nonconception), ("zero-litter", add_zero_litter), ("resorption", add_resorption)):
            with self.subTest(label=label):
                document = self.document("animal_in_utero")
                subject_id = add(document)
                report = self.assert_complete(document, label)
                all_allocated = {item for row in report["stage_transition_accounting"] for item in row["allocated_subject_ids"]}
                self.assertIn(subject_id, all_allocated)
                lost = {item for row in report["stage_transition_accounting"] if row["lost_subject_ids"] for item in row["lost_subject_ids"]}
                self.assertIn(subject_id, lost)

    def test_stillbirth_and_neonatal_death_are_not_denominator_erasure(self):
        document = self.document("animal_in_utero")
        conceptus = next(item for item in document["conceptuses"] if item["arm_id"] == "TEST-arm-treated")
        child = next(item for item in document["offspring"] if item["conceptus_id"] == conceptus["conceptus_id"])
        conceptus["current_outcome"] = "stillbirth"
        for observation in document["observations"]:
            if observation["subject_id"] == conceptus["conceptus_id"] and observation["domain"] == D6:
                if "stillbirth" in observation["requirement_id"]:
                    observation.update(detection_status="positive", native_value="TEST-ONLY measured positive stillbirth finding.")
                elif "live_birth" in observation["requirement_id"]:
                    observation.update(detection_status="negative", native_value="TEST-ONLY measured negative live-birth finding.")
        next(item for item in document["birth_cohorts"] if item["birth_cohort_id"] == child["birth_cohort_id"])["outcome_status"] = "mixed"
        document["offspring"] = [item for item in document["offspring"] if item["offspring_id"] != child["offspring_id"]]
        document["observations"] = [item for item in document["observations"] if item["subject_id"] != child["offspring_id"]]
        document["lineage_links"] = [item for item in document["lineage_links"] if item["from_id"] != child["offspring_id"] and item["to_id"] != child["offspring_id"]]
        for transition in document["stage_transitions"]:
            if child["offspring_id"] in transition["allocated_subject_ids"]:
                for field in empirical.TRANSITION_CATEGORY_FIELDS:
                    transition[field] = [item for item in transition[field] if item != child["offspring_id"]]
                transition["allocated_subject_ids"] = [item for item in transition["allocated_subject_ids"] if item != child["offspring_id"]]
        report = self.assert_complete(document, "stillbirth-retained")
        self.assertIn(conceptus["conceptus_id"], {item for row in report["stage_transition_accounting"] for item in row["allocated_subject_ids"]})
        document = self.document("animal_in_utero")
        child = next(item for item in document["offspring"] if item["arm_id"] == "TEST-arm-treated")
        child.update(outcome_status="neonatal_death")
        child["disposition"].update(early_death=True, terminal_time=Decimal(1), reason="TEST-ONLY retained neonatal death")
        for transition in document["stage_transitions"]:
            if child["offspring_id"] in transition["allocated_subject_ids"]:
                transition["advanced_subject_ids"] = [item for item in transition["advanced_subject_ids"] if item != child["offspring_id"]]
                transition["lost_subject_ids"] = [child["offspring_id"]]
        report = self.assert_blocked(document, D7, "survivor_only_or_terminal_not_final_completer")
        self.assertIn(child["offspring_id"], {item for row in report["stage_transition_accounting"] for item in row["lost_subject_ids"]})

    def test_terminal_destructive_censoring_and_survivor_only_followup(self):
        for outcome, field in (("destructive_sampling", "destructive_sampling"), ("lost_to_followup", "loss_to_followup"), ("early_death", "early_death")):
            with self.subTest(outcome=outcome):
                document = self.document("animal_in_utero")
                child = next(item for item in document["offspring"] if item["arm_id"] == "TEST-arm-treated")
                child["outcome_status"] = outcome
                child["disposition"].update(**{field: True}, terminal_time=Decimal(1), terminal_prescheduled=outcome == "destructive_sampling", reason=f"TEST-ONLY {outcome}")
                category = "validly_excluded_subject_ids" if outcome == "destructive_sampling" else "lost_subject_ids"
                for transition in document["stage_transitions"]:
                    if child["offspring_id"] in transition["allocated_subject_ids"]:
                        transition["advanced_subject_ids"] = [item for item in transition["advanced_subject_ids"] if item != child["offspring_id"]]
                        transition[category] = [child["offspring_id"]]
                self.assert_blocked(document, D7, "survivor_only_or_terminal_not_final_completer")
        document = self.document("animal_in_utero")
        document["observations"] = [item for item in document["observations"] if not (item["domain"] == D7 and item["scheduled_time"] == 1 and item["arm_id"] == "TEST-arm-treated")]
        report = self.assert_blocked(document, D7, "missing_required_observation", "scope_common_completer_floor")
        self.assertTrue(any(item["unknown_missing_conflicting_n"] for item in report["domain_summaries"][D7]["requirement_time_accounting"]))

    def test_litter_sibling_cousin_and_repeated_mating_pseudoreplication(self):
        document = self.document("animal_in_utero")
        add_nonconception(document)
        report = self.assert_complete(document, "repeated-mating-same-cluster")
        treated = next(item for item in report["domain_summaries"][D7]["cohort_accounting"] if item["arm_id"] == "TEST-arm-treated")
        self.assertEqual(treated["allocated_n"], 4)
        self.assertEqual(treated["common_completer_cluster_n"], 2)
        self.assertFalse(report["inference_boundaries"]["litter_siblings_cousins_or_device_runs_inflate_independent_n"])
        report = self.assert_complete(self.document("animal_multigenerational"), "cousins-one-founder")
        for scope in report["research_completeness"]["applicable_domains"]:
            if scope == D8:
                self.assertTrue(all(row["common_completer_cluster_n"] == 2 for row in report["domain_summaries"][D8]["cohort_accounting"]))
        document = self.document("animal_in_utero")
        mating = document["matings"][0]
        other_sire = next(item for item in document["parents"] if item["arm_id"] == mating["arm_id"] and "genetic_sire" in item["roles"] and item["parent_id"] != mating["sire_parent_id"])
        mating["sire_parent_id"] = other_sire["parent_id"]
        with self.assertRaisesRegex(ValueError, "across independent assignment clusters|missing typed genetic_sire"):
            assess_reproductive_developmental_empirical_input(document)

    def test_orphan_cycle_generation_skip_and_id_relabeling(self):
        document = self.document("animal_in_utero")
        document["lineage_links"].pop()
        with self.assertRaisesRegex(ValueError, "missing typed|lacks an explicit rearing"):
            assess_reproductive_developmental_empirical_input(document)
        document = self.document("animal_in_utero")
        child = document["offspring"][0]
        sire = next(item for item in document["parents"] if item["arm_id"] == child["arm_id"] and "genetic_sire" in item["roles"])
        document["lineage_links"].append({
            "link_id": "TEST-cycle", "link_kind": "rearing", "from_id": child["offspring_id"], "to_id": sire["parent_id"],
            "provenance": provenance(), "description": "TEST-ONLY adversarial cycle.",
        })
        with self.assertRaisesRegex(ValueError, "acyclic"):
            assess_reproductive_developmental_empirical_input(document)
        document = self.document("animal_multigenerational")
        document["generations"][2]["parent_generation_id"] = "TEST-gen-F0"
        with self.assertRaisesRegex(ValueError, "exact parent generation|skips"):
            assess_reproductive_developmental_empirical_input(document)
        document = self.document("animal_artificial_womb")
        conceptus = document["conceptuses"][0]
        mating = next(item for item in document["matings"] if item["mating_id"] == conceptus["source_mating_id"])
        conceptus["generation_id"] = "TEST-gen-F0"
        conceptus["assignment_cluster_id"] = mating["assignment_cluster_id"]
        with self.assertRaisesRegex(ValueError, "generation delta"):
            assess_reproductive_developmental_empirical_input(document)
        document = self.document("animal_in_utero")
        document["conceptuses"][0]["conceptus_id"] = document["parents"][0]["parent_id"]
        with self.assertRaisesRegex(ValueError, "reused across typed registries|relabel"):
            assess_reproductive_developmental_empirical_input(document)

    def test_direct_exposure_species_reagent_and_control_scope(self):
        document = self.document("animal_in_utero")
        document["intervention"]["direct_exposure_generation_ids"] = ["TEST-gen-missing"]
        with self.assertRaisesRegex(ValueError, "direct-exposure generations"):
            assess_reproductive_developmental_empirical_input(document)
        document = self.document("animal_in_utero")
        document["arms"][0]["route_id"] = "TEST-other-route"
        with self.assertRaisesRegex(ValueError, "route/target"):
            assess_reproductive_developmental_empirical_input(document)
        for field in ("species_id", "reagent_species_id"):
            with self.subTest(field=field):
                document = self.document("animal_in_utero")
                document["assays"][0][field] = "TEST-other-species"
                domain = document["assays"][0]["domain"]
                self.assert_blocked(document, domain, "species_reagent_matrix_or_stage_mismatch")
        document = self.document("animal_in_utero")
        for entry in document["evidence_ledger"].values():
            entry["comparator_arm_ids"] = ["TEST-arm-editor-null"]
        self.assert_blocked(document, D1, "unselected_treated_or_negative_arm", "control_scope_mismatch")

    def test_synthetic_provenance_and_domain_qc_fail_closed(self):
        for kind, status in (("synthetic", "synthetic_only"), ("derived", "inferred_only"), ("model", "inferred_only")):
            with self.subTest(root=kind):
                document = self.document("animal_in_utero")
                document["provenance"] = provenance(kind)
                report = assess_reproductive_developmental_empirical_input(document)
                self.assertTrue(all(gate["evidence_status"] in (status, "not_applicable") for gate in report["evidence_gates"].values()))
        mutations = {
            "observation": lambda doc: doc["observations"][0].update(provenance=provenance("derived")),
            "subject": lambda doc: doc["parents"][0].update(provenance=provenance("synthetic")),
            "assay": lambda doc: doc["assays"][0].update(provenance=provenance("model")),
            "qc": lambda doc: doc["qc_records"][0].update(provenance=provenance("synthetic")),
            "lineage": lambda doc: doc["lineage_links"][0].update(provenance=provenance("synthetic")),
            "assignment": lambda doc: doc["assignment_clusters"][0].update(provenance=provenance("synthetic")),
        }
        for label, mutation in mutations.items():
            with self.subTest(level=label):
                document = self.document("animal_in_utero")
                mutation(document)
                domain = document["observations"][0]["domain"] if label != "lineage" else D1
                expected_code = "nonmeasured_lineage_provenance" if label == "lineage" else "nonmeasured_assignment_provenance" if label == "assignment" else "nonmeasured_qc" if label == "qc" else "nonmeasured_provenance"
                self.assert_blocked(document, domain, expected_code)
        for domain in EMPIRICAL_DOMAINS:
            document = self.document("animal_multigenerational" if domain == D8 else "animal_in_utero")
            assay_ids = {item["assay_id"] for item in document["assays"] if item["domain"] == domain}
            if not assay_ids:
                continue
            with self.subTest(domain=domain):
                qc = next(item for item in document["qc_records"] if item["assay_id"] in assay_ids)
                qc["status"] = "not_assessed"
                self.assert_blocked(document, domain, "qc_not_passed")

    def test_not_assessed_insufficient_and_directness_are_distinct(self):
        for domain in EMPIRICAL_DOMAINS:
            scope = "animal_multigenerational" if domain == D8 else "animal_artificial_womb" if domain == D4 else "animal_in_utero"
            for status in ("not_assessed", "insufficient"):
                with self.subTest(domain=domain, status=status):
                    document = self.document(scope)
                    document["evidence_ledger"][empirical.DOMAIN_LEDGER_KEYS[domain]]["status"] = status
                    report = assess_reproductive_developmental_empirical_input(document)
                    self.assertEqual(report["evidence_gates"][domain]["evidence_status"], status)
        document = self.document("animal_in_utero")
        document["observations"][0]["direct_measurement"] = False
        self.assert_blocked(document, document["observations"][0]["domain"], "not_direct_measurement")

    def test_embryo_transfer_fostering_and_shared_recipient_clusters(self):
        document = self.document("animal_in_utero")
        pregnancy = next(item for item in document["pregnancies"] if item["arm_id"] == "TEST-arm-treated")
        dam_id = pregnancy["genetic_dam_parent_id"]
        recipient_id = "TEST-parent-recipient-transfer"
        document["parents"].append({
            "parent_id": recipient_id, **{field: pregnancy[field] for field in (*empirical.SCOPE_FIELDS, "assignment_cluster_id", "founding_lineage_id")},
            "source_offspring_id": None, "sex": "TEST-female", "roles": ["gestational_carrier", "rearing_parent"],
            "provenance": provenance(), "disposition": disposition(), "description": "TEST-ONLY distinct embryo-transfer recipient; genetic lineage remains separate.",
        })
        clone_subject_observations(document, dam_id, recipient_id, domains={D1})
        pregnancy["gestational_carrier_parent_id"] = recipient_id
        document["lineage_links"] = [
            item for item in document["lineage_links"]
            if not (item["link_kind"] == "gestational" and item["from_id"] == dam_id and item["to_id"] == pregnancy["pregnancy_id"])
        ]
        document["lineage_links"].append({
            "link_id": "TEST-link-transfer-pregnancy", "link_kind": "gestational", "from_id": recipient_id, "to_id": pregnancy["pregnancy_id"],
            "provenance": provenance(), "description": "TEST-ONLY distinct gestational recipient link.",
        })
        for conceptus in document["conceptuses"]:
            if conceptus["source_pregnancy_id"] == pregnancy["pregnancy_id"]:
                conceptus["gestational_carrier_parent_id"] = recipient_id
                document["lineage_links"].append({
                    "link_id": f"TEST-link-transfer-{conceptus['conceptus_id']}", "link_kind": "embryo_transfer",
                    "from_id": recipient_id, "to_id": conceptus["conceptus_id"], "provenance": provenance(),
                    "description": "TEST-ONLY embryo transfer does not replace genetic links.",
                })
        report = self.assert_complete(document, "embryo-transfer")
        self.assertTrue(any(item["link_kind"] == "embryo_transfer" for item in report["lineage_links"]))
        self.assertTrue(any(item["link_kind"] == "genetic_dam" and item["from_id"] == dam_id for item in report["lineage_links"]))
        document = self.document("animal_in_utero")
        child = document["offspring"][0]
        foster_id = "TEST-parent-foster"
        foster = copy.deepcopy(document["parents"][0])
        foster.update(parent_id=foster_id, source_offspring_id=None, roles=["rearing_parent"])
        child["rearing_cluster_id"] = foster_id
        document["parents"].append(foster)
        document["lineage_links"] = [item for item in document["lineage_links"] if not (item["to_id"] == child["offspring_id"] and item["link_kind"] == "rearing")]
        document["lineage_links"].append({
            "link_id": "TEST-link-fostering", "link_kind": "rearing", "from_id": foster_id, "to_id": child["offspring_id"],
            "provenance": provenance(), "description": "TEST-ONLY fostering changes rearing, never genetic or birth lineage.",
        })
        report = self.assert_complete(document, "fostering-retains-lineage")
        self.assertTrue(any(item["link_kind"] == "birth" and item["to_id"] == child["offspring_id"] for item in report["lineage_links"]))
        document = self.document("animal_in_utero")
        target = next(item for item in document["pregnancies"] if item["arm_id"] == "TEST-arm-treated" and item["founding_lineage_id"].endswith("-B"))
        donor = next(item for item in document["pregnancies"] if item["arm_id"] == "TEST-arm-treated" and item["founding_lineage_id"].endswith("-A"))
        recipient_id = donor["gestational_carrier_parent_id"]
        previous_recipient_id = target["gestational_carrier_parent_id"]
        target["gestational_carrier_parent_id"] = recipient_id
        document["lineage_links"] = [
            item for item in document["lineage_links"]
            if not (item["link_kind"] == "gestational" and item["from_id"] == previous_recipient_id and item["to_id"] == target["pregnancy_id"])
        ]
        document["lineage_links"].append({
            "link_id": "TEST-shared-recipient-pregnancy", "link_kind": "gestational", "from_id": recipient_id, "to_id": target["pregnancy_id"],
            "provenance": provenance(), "description": "TEST-ONLY shared recipient across nominal clusters.",
        })
        for conceptus in document["conceptuses"]:
            if conceptus["source_pregnancy_id"] == target["pregnancy_id"]:
                conceptus["gestational_carrier_parent_id"] = recipient_id
                document["lineage_links"].append({
                    "link_id": f"TEST-shared-recipient-{conceptus['conceptus_id']}", "link_kind": "embryo_transfer",
                    "from_id": recipient_id, "to_id": conceptus["conceptus_id"], "provenance": provenance(),
                    "description": "TEST-ONLY shared recipient cannot create independent litter n.",
                })
        self.assert_blocked(document, D3, "shared_gestational_recipient_pseudoreplication")
        for scope in ("animal_in_utero", "human_in_utero"):
            with self.subTest(scope=scope, dependency="D6-recipient-D3-off"):
                document = self.document(scope)
                document["research_scope"]["domain_applicability"]["D3"].update(
                    applicable=False, arm_ids=[], stratum_ids=[], generation_ids=[], support_context_ids=[],
                )
                donor = next(item for item in document["pregnancies"] if item["arm_id"] == "TEST-arm-treated" and item["founding_lineage_id"].endswith("-A"))
                recipient_id = donor["gestational_carrier_parent_id"]
                target = next(item for item in document["pregnancies"] if item["arm_id"] == "TEST-arm-treated" and item["founding_lineage_id"].endswith("-B"))
                previous_recipient = target["gestational_carrier_parent_id"]
                target["gestational_carrier_parent_id"] = recipient_id
                document["lineage_links"] = [
                    item for item in document["lineage_links"]
                    if not (item["link_kind"] == "gestational" and item["from_id"] == previous_recipient and item["to_id"] == target["pregnancy_id"])
                ]
                document["lineage_links"].append({
                    "link_id": "TEST-release-shared-recipient-pregnancy", "link_kind": "gestational",
                    "from_id": recipient_id, "to_id": target["pregnancy_id"], "provenance": provenance(),
                    "description": "TEST-ONLY shared gestational recipient with D3 disabled.",
                })
                for conceptus in document["conceptuses"]:
                    if conceptus["source_pregnancy_id"] == target["pregnancy_id"]:
                        conceptus["gestational_carrier_parent_id"] = recipient_id
                        document["lineage_links"].append({
                            "link_id": "TEST-release-shared-recipient-" + conceptus["conceptus_id"], "link_kind": "embryo_transfer",
                            "from_id": recipient_id, "to_id": conceptus["conceptus_id"], "provenance": provenance(),
                            "description": "TEST-ONLY recipient identity retained across the D6 litter graph.",
                        })
                self.assert_blocked(document, D6, "scope_common_completer_floor", "common_completer_mismatch")

    def test_transcriptome_weight_genotype_pgt_and_f1_cannot_substitute(self):
        for original, proxy in (("growth", "weight_only_proxy"), ("organ_development", "molecular_profile_proxy"), ("function", "genotype_persistence_proxy")):
            with self.subTest(original=original):
                document = self.document("animal_in_utero")
                for requirement in document["requirements"]:
                    if requirement["domain"] == D7 and requirement["role"] == original:
                        requirement["role"] = proxy
                self.assert_blocked(document, D7, "native_functional_subgate_missing", "proxy_cannot_substitute_native_function")
        document = self.document("animal_multigenerational")
        document["research_scope"]["domain_applicability"]["D8"]["generation_ids"] = ["TEST-gen-F1"]
        report = self.assert_blocked(document, D8, "f1_transmission_not_f2_reproductive_safety")
        self.assertIn("f1_transmission_not_f2_reproductive_safety", report["evidence_gates"][D2]["blocking_codes"])

    def test_observed_zero_bounds_unknown_and_technical_repeats(self):
        document = self.document("animal_in_utero")
        observation = next(item for item in document["observations"] if item["domain"] == D2 and isinstance(item["native_value"], Decimal))
        observation.update(native_value=Decimal(0), detection_status="observed_zero", lod=None, loq=None)
        report = self.assert_complete(document, "observed-zero")
        self.assertIn(observation["observation_id"], report["domain_summaries"][D2]["negative_detection_observation_ids"])
        document = self.document("animal_in_utero")
        observation = next(item for item in document["observations"] if item["domain"] == D2 and isinstance(item["native_value"], Decimal))
        observation.update(native_value=None, detection_status="below_lod", status_reason="TEST-ONLY native bound; quantity unknown")
        report = self.assert_complete(document, "bound-not-zero")
        self.assertIn(observation["observation_id"], report["domain_summaries"][D2]["bound_only_observation_ids"])
        for status in ("not_assessed", "unknown", "unevaluable", "conflicting"):
            with self.subTest(status=status):
                document = self.document("animal_in_utero")
                observation = next(item for item in document["observations"] if item["domain"] == D2)
                observation.update(status=status, status_reason=f"TEST-ONLY {status}", native_value=None, detection_status="not_applicable", lod=None, loq=None)
                self.assert_blocked(document, D2, "observation_not_measured")
        document = self.document("animal_in_utero")
        duplicate = copy.deepcopy(document["observations"][0])
        duplicate["observation_id"] = "TEST-duplicate-technical-repeat"
        document["observations"].append(duplicate)
        self.assert_blocked(document, duplicate["domain"], "duplicate_conflicting_or_technical_repeat")

    def test_private_builder_recursive_replay_exact_decimal_and_forged_report(self):
        document = self.document("human_in_utero")
        report = assess_reproductive_developmental_empirical_input(document)
        self.assertEqual(empirical._build_report(copy.deepcopy(document)), report)
        self.assertEqual(empirical._validate_emitted_report(copy.deepcopy(report)), report)
        canonical = encode_reproductive_developmental_empirical(report)
        for variant in (reverse_arrays(document), reverse_arrays(reverse_arrays(document))):
            self.assertEqual(encode_reproductive_developmental_empirical(assess_reproductive_developmental_empirical_input(variant)), canonical)
        for mutate in (
            lambda forged: forged["evidence_gates"][D1].update(gate_passed_for_research_evidence=False),
            lambda forged: forged["readiness"].update(clinical_ready=True),
            lambda forged: forged["observation_assessments"][0].update(actual_time=999),
            lambda forged: forged["stage_transition_accounting"][0].update(allocated_n=999),
        ):
            forged = copy.deepcopy(report)
            mutate(forged)
            with self.assertRaisesRegex(ValueError, "native identities|native reconstruction"):
                empirical._validate_emitted_report(forged)
        with self.assertRaisesRegex(ValueError, "missing native report fields"):
            empirical._validate_emitted_report({"schema_id": SCHEMA_ID})
        document = self.document("animal_in_utero")
        huge = Decimal("1e300")
        for requirement in document["requirements"]:
            if requirement["domain"] == D7:
                requirement["schedule"] = [Decimal(0), huge]
        for observation in document["observations"]:
            if observation["domain"] == D7 and observation["scheduled_time"] == 1:
                observation.update(scheduled_time=huge, actual_time=huge)
        report = self.assert_complete(document, "large-exact-native-horizon")
        self.assertIn("1" + "0" * 300, encode_reproductive_developmental_empirical(report).decode("ascii"))
        document = self.document("animal_in_utero")
        next(item for item in document["observations"] if item["domain"] == D7)["actual_time"] = Decimal("1.0000000000000000001")
        self.assert_blocked(document, D7, "actual_observation_time_mismatch")
        self.assertEqual(encode_reproductive_developmental_empirical({"value": Decimal("1.2300")}), b'{"value":1.23}\n')

    def test_strict_loader_schema_numeric_depth_and_plant_fail_closed(self):
        document = self.document("human_in_utero")
        document["schema_id"] = "wrong"
        with self.assertRaisesRegex(ValueError, "schema_id must be"):
            assess_reproductive_developmental_empirical_input(document)
        document = self.document("animal_in_utero")
        document["model_class"] = "plant"
        with self.assertRaisesRegex(ValueError, "plants are outside"):
            assess_reproductive_developmental_empirical_input(document)
        document = self.document("animal_in_utero")
        document["observations"][0]["actual_time"] = float("nan")
        with self.assertRaisesRegex(ValueError, "finite"):
            assess_reproductive_developmental_empirical_input(document)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "input.json"
            for raw, pattern in (
                (b'{"x":1,"x":2}', "duplicate JSON object key"),
                (b'{"x":NaN}', "non-finite JSON number"),
                (b'{"x":Infinity}', "non-finite JSON number"),
                (b'{"x":1e9999}', "native bound|native decimal/digit bound"),
                (b"\xff{}", "must be UTF-8 JSON"),
                (b"[" * 10000 + b"]" * 10000, "nesting is too deep|nesting exceeds"),
            ):
                path.write_bytes(raw)
                with self.subTest(raw=raw[:20]), self.assertRaisesRegex(ValueError, pattern):
                    load_reproductive_developmental_empirical_input(path)
            path.write_bytes(b" " * 100)
            with mock.patch.object(empirical, "MAX_INPUT_BYTES", 10), self.assertRaisesRegex(ValueError, "exceeds 10 bytes"):
                load_reproductive_developmental_empirical_input(path)
            path.write_bytes(b"{}")
            with mock.patch.object(empirical, "MAX_JSON_NODES", 0), self.assertRaisesRegex(ValueError, "exceeds 0 nodes"):
                load_reproductive_developmental_empirical_input(path)
            path.write_bytes(b"[[]]")
            with mock.patch.object(empirical, "MAX_JSON_NESTING", 1), self.assertRaisesRegex(ValueError, "nesting exceeds 1"):
                load_reproductive_developmental_empirical_input(path)
            path.write_bytes(b'{"x":1234}')
            with mock.patch.object(empirical, "MAX_JSON_INTEGER_DIGITS", 3), self.assertRaisesRegex(ValueError, "exceeds 3 digits"):
                load_reproductive_developmental_empirical_input(path)

    def test_every_registry_schedule_graph_and_reason_ceiling(self):
        cases = (
            ("MAX_ARMS", 0, "exceeds 0"), ("MAX_STRATA", 0, "exceeds 0"), ("MAX_FORMULATIONS", 0, "formulations exceeds 0"),
            ("MAX_ASSIGNMENT_CLUSTERS", 0, "assignment_clusters exceeds 0"), ("MAX_GENERATIONS", 0, "exceeds 0"),
            ("MAX_TYPED_RECORDS", 0, "exceeds 0"), ("MAX_LINEAGE_LINKS", 0, "lineage_links exceeds 0"),
            ("MAX_REQUIREMENTS", 0, "requirements exceeds 0"), ("MAX_ASSAYS", 0, "assays exceeds 0"),
            ("MAX_QC_RECORDS", 0, "qc_records exceeds 0"), ("MAX_OBSERVATIONS", 0, "observations exceeds 0"),
            ("MAX_OBSERVATIONS_PER_SUBJECT", 1, "exceed 1"), ("MAX_SCHEDULE_ASSESSMENTS", 0, "schedule exceeds 0"),
            ("MAX_TRANSITION_SUBJECTS", 0, "allocated_subject_ids exceeds 0"),
        )
        for constant, limit, pattern in cases:
            with self.subTest(constant=constant), mock.patch.object(empirical, constant, limit), self.assertRaisesRegex(ValueError, pattern):
                assess_reproductive_developmental_empirical_input(self.document("animal_in_utero"))
        with mock.patch.object(empirical, "MAX_REQUIRED_COMBINATIONS", 1), self.assertRaisesRegex(ValueError, "pre-materialization budget"):
            assess_reproductive_developmental_empirical_input(self.document("animal_in_utero"))
        with mock.patch.object(empirical, "MAX_GRAPH_WORK", 1), self.assertRaisesRegex(ValueError, "pre-traversal work budget"):
            assess_reproductive_developmental_empirical_input(self.document("animal_in_utero"))
        with mock.patch.object(empirical, "MAX_BLOCKING_REASONS", 1), self.assertRaisesRegex(ValueError, "blocking reasons"):
            assess_reproductive_developmental_empirical_input(load_reproductive_developmental_empirical_input(EXAMPLE_PATH))
        document = self.document("animal_in_utero")
        document["observations"] = [item for item in document["observations"] if not (item["domain"] == D2 and item["arm_id"] == "TEST-arm-treated")]
        with mock.patch.object(empirical, "MAX_GAPS_RETAINED", 2):
            summary = assess_reproductive_developmental_empirical_input(document)["domain_summaries"][D2]
            self.assertGreater(summary["gap_count"], 2)
            self.assertEqual(len(summary["gaps"]), 2)
            self.assertTrue(summary["gaps_truncated"])

    def test_candidate_scope_budget_precedes_subject_schedule_probes(self):
        with (
            mock.patch.object(empirical, "MAX_CANDIDATE_SCOPES", 1),
            mock.patch.object(empirical._WorkBudget, "charge_required", side_effect=AssertionError("subject probing reached")),
            self.assertRaisesRegex(ValueError, "pre-probe work budget"),
        ):
            assess_reproductive_developmental_empirical_input(self.document("animal_in_utero"))
        report = self.assert_complete(self.document("animal_in_utero"))
        self.assertGreater(report["resource_usage"]["candidate_scopes"]["used"], 0)
        self.assertGreater(report["resource_usage"]["typed_graph_work"]["used"], 0)
        self.assertTrue(report["resource_usage"]["required_combinations"]["charged_before_required_combination_materialization"])

    def test_decimal_bound_is_context_independent_and_streaming_output_bounded(self):
        for precision in (28, 40, 60):
            with self.subTest(precision=precision), localcontext() as context:
                context.prec = precision
                context.traps[Rounded] = True
                context.traps[Inexact] = True
                self.assertEqual(empirical._decimal(Decimal("1e300"), "test", positive=True), Decimal("1e300"))
                with self.assertRaises(ValueError):
                    empirical._decimal(Decimal("1e301"), "test", positive=True)
        with self.assertRaisesRegex(ValueError, "decimal/digit bound"):
            empirical._decimal(Decimal("1." + "0" * 4000), "too-many-digits")
        with self.assertRaisesRegex(ValueError, "decimal/digit bound"):
            empirical._decimal(Decimal("1e-4001"), "too-large-exponent")
        payload = {"values": [Decimal("1e-4000") for _ in range(1000)]}
        cap = 32 * 1024
        tracemalloc.start()
        try:
            with mock.patch.object(empirical, "MAX_OUTPUT_BYTES", cap), self.assertRaisesRegex(ValueError, "serialized bytes"):
                encode_reproductive_developmental_empirical(payload)
            _, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        self.assertLess(peak, 4 * cap)
        with mock.patch.object(empirical, "MAX_OUTPUT_BYTES", 20), self.assertRaisesRegex(ValueError, "serialized bytes"):
            encode_reproductive_developmental_empirical({"payload": "x" * 100})

    def test_permanent_nonclaims_readiness_and_input_summary(self):
        report = self.assert_complete(self.document("animal_multigenerational"))
        self.assertEqual(set(report["readiness"]), set(empirical.READINESS_KEYS))
        self.assertEqual({item["code"] for item in report["nonclaims"]}, set(empirical.NONCLAIMS))
        self.assertTrue(all(item["claim_supported"] is False for item in report["nonclaims"]))
        self.assertTrue(all(item["claim_supported"] is False for item in report["biological_and_clinical_claim_gates"].values()))
        self.assertFalse(report["input_summary"]["plants_supported"])
        self.assertFalse(report["input_summary"]["device_runs_culture_runs_siblings_or_cousins_are_independent_units"])
        self.assertFalse(report["inference_boundaries"]["reproductive_or_developmental_risk_estimated"])
        self.assertFalse(report["inference_boundaries"]["incidence_pooled_or_compared"])

    def test_cli_help_stdout_file_replay_no_clobber_race_dangling_and_malformed(self):
        with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught:
            main(["assess-reproductive-developmental-evidence", "--help"])
        self.assertEqual(caught.exception.code, 0)
        self.assertIn("baseevidence-reproductive-developmental-empirical-input/1", stdout.getvalue())
        self.assertNotIn("Traceback", stderr.getvalue())
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            outputs = []
            for name in ("first.json", "second.json"):
                target = root / name
                with redirect_stdout(io.StringIO()) as stdout:
                    self.assertEqual(main(["assess-reproductive-developmental-evidence", "--dataset", str(EXAMPLE_PATH), "--out", str(target)]), 0)
                self.assertEqual(target.read_bytes(), stdout.getvalue().encode("utf-8"))
                outputs.append(target.read_bytes())
            self.assertEqual(outputs[0], outputs[1])
            original = (root / "first.json").read_bytes()
            with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit):
                main(["assess-reproductive-developmental-evidence", "--dataset", str(EXAMPLE_PATH), "--out", str(root / "first.json")])
            self.assertEqual(stdout.getvalue(), "")
            self.assertIn("append-only", stderr.getvalue())
            self.assertEqual((root / "first.json").read_bytes(), original)
            racing = root / "racing.json"
            real_write = cli_module._write_exclusive

            def competing_write(path, block):
                path.write_bytes(b"winner-bytes")
                return real_write(path, block)

            with mock.patch.object(cli_module, "_write_exclusive", side_effect=competing_write), redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit):
                main(["assess-reproductive-developmental-evidence", "--dataset", str(EXAMPLE_PATH), "--out", str(racing)])
            self.assertIn("append-only", stderr.getvalue())
            self.assertEqual(racing.read_bytes(), b"winner-bytes")
            dangling = root / "dangling.json"
            dangling.symlink_to(root / "missing.json")
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit):
                main(["assess-reproductive-developmental-evidence", "--dataset", str(EXAMPLE_PATH), "--out", str(dangling)])
            self.assertIn("append-only", stderr.getvalue())
            self.assertTrue(dangling.is_symlink())
            malformed = root / "malformed.json"
            malformed.write_bytes(b'{"x":NaN}')
            absent = root / "absent" / "report.json"
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit):
                main(["assess-reproductive-developmental-evidence", "--dataset", str(malformed), "--out", str(absent)])
            self.assertIn("non-finite JSON number", stderr.getvalue())
            self.assertFalse(absent.exists())

    def test_demo_cli_socket_offline_and_output_failure_writes_nothing(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "demo-report.json"
            with mock.patch.object(socket, "create_connection", side_effect=AssertionError("network access attempted")), mock.patch.object(socket, "getaddrinfo", side_effect=AssertionError("DNS attempted")):
                with redirect_stdout(io.StringIO()) as stdout:
                    self.assertEqual(main(["assess-reproductive-developmental-evidence", "--dataset", str(EXAMPLE_PATH), "--out", str(target)]), 0)
            self.assertEqual(target.read_bytes(), stdout.getvalue().encode("utf-8"))
            report = json.loads(target.read_bytes())
            self.assertFalse(report["research_completeness"]["gate_passed_for_research_evidence"])
            self.assertEqual(report["research_completeness"]["maximum_positive_claim"], "none")
            absent = Path(directory) / "must-not-exist.json"
            with mock.patch.object(empirical, "MAX_OUTPUT_BYTES", 1024), redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit):
                main(["assess-reproductive-developmental-evidence", "--dataset", str(EXAMPLE_PATH), "--out", str(absent)])
            self.assertEqual(stdout.getvalue(), "")
            self.assertIn("serialized bytes", stderr.getvalue())
            self.assertFalse(absent.exists())

    def test_cross_record_outcome_semantic_invariants(self):
        document = self.document("animal_in_utero")
        document["matings"][0]["conception_status"] = "not_conceived"
        with self.assertRaisesRegex(ValueError, "not_conceived.*descendants"):
            assess_reproductive_developmental_empirical_input(document)
        document = self.document("animal_in_utero")
        document["pregnancies"][0]["outcome_status"] = "zero_litter"
        with self.assertRaisesRegex(ValueError, "zero_litter.*birth-cohort"):
            assess_reproductive_developmental_empirical_input(document)
        document = self.document("animal_in_utero")
        document["conceptuses"][0]["current_outcome"] = "resorbed"
        with self.assertRaisesRegex(ValueError, "resorbed"):
            assess_reproductive_developmental_empirical_input(document)
        document = self.document("animal_artificial_womb")
        document["support_episodes"][0]["outcome_status"] = "support_died"
        with self.assertRaisesRegex(ValueError, "contradicts support-episode outcome"):
            assess_reproductive_developmental_empirical_input(document)
        document = self.document("animal_artificial_womb")
        document["conceptuses"][0]["current_outcome"] = "support_died"
        with self.assertRaisesRegex(ValueError, "contradicts support-episode outcome"):
            assess_reproductive_developmental_empirical_input(document)

    def test_every_lineage_edge_and_parent_role_is_validated(self):
        document = self.document("animal_in_utero")
        source = next(item for item in document["parents"] if item["arm_id"] == "TEST-arm-untreated" and "genetic_sire" in item["roles"])
        target = next(item for item in document["conceptuses"] if item["arm_id"] == "TEST-arm-treated")
        document["lineage_links"].append({
            "link_id": "TEST-extra-cross-arm-genetic", "link_kind": "genetic_sire", "from_id": source["parent_id"], "to_id": target["conceptus_id"],
            "provenance": provenance(), "description": "TEST-ONLY extra cross-arm genetic edge.",
        })
        with self.assertRaisesRegex(ValueError, "crosses arm|unexpected extra lineage"):
            assess_reproductive_developmental_empirical_input(document)
        document = self.document("animal_in_utero")
        source = next(item for item in document["parents"] if item["arm_id"] == "TEST-arm-treated" and "genetic_sire" in item["roles"])
        target = next(item for item in document["conceptuses"] if item["arm_id"] == "TEST-arm-treated")
        document["lineage_links"].append({
            "link_id": "TEST-extra-genetic-cardinality", "link_kind": "genetic_sire", "from_id": source["parent_id"], "to_id": target["conceptus_id"],
            "provenance": provenance(), "description": "TEST-ONLY extra same-arm genetic cardinality edge.",
        })
        with self.assertRaisesRegex(ValueError, "duplicate typed lineage edge|unexpected extra lineage"):
            assess_reproductive_developmental_empirical_input(document)
        document = self.document("animal_in_utero")
        document["lineage_links"].append({
            "link_id": "TEST-invalid-endpoint", "link_kind": "genetic_sire", "from_id": source["parent_id"], "to_id": document["offspring"][0]["offspring_id"],
            "provenance": provenance(), "description": "TEST-ONLY invalid genetic endpoint types.",
        })
        with self.assertRaisesRegex(ValueError, "invalid .* endpoints"):
            assess_reproductive_developmental_empirical_input(document)
        document = self.document("human_in_utero")
        sires = [item for item in document["parents"] if item["arm_id"] == "TEST-arm-treated" and "genetic_sire" in item["roles"]]
        requirement = next(item for item in document["requirements"] if item["domain"] == D1 and item["arm_id"] == "TEST-arm-treated")
        for sire in sires:
            sire["roles"] = ["rearing_parent"]
            self.assertIn(sire["parent_id"], empirical._subject_ids_for_requirement(requirement, document))
            document["observations"] = [item for item in document["observations"] if item["subject_id"] != sire["parent_id"]]
        with self.assertRaisesRegex(ValueError, "lacks required role genetic_sire"):
            assess_reproductive_developmental_empirical_input(document)

    def test_d5_exact_assignment_founding_clusters_and_duplicate_stage_allocation(self):
        document = self.document("animal_in_utero")
        rows = [item for item in document["stage_transitions"] if item["arm_id"] == "TEST-arm-treated" and item["from_stage"] == "pregnancy"]
        a = next(item for item in rows if item["founding_lineage_id"].endswith("-A"))
        b = next(item for item in rows if item["founding_lineage_id"].endswith("-B"))
        a["allocated_subject_ids"] = sorted(a["allocated_subject_ids"] + b["allocated_subject_ids"])
        a["advanced_subject_ids"] = list(a["allocated_subject_ids"])
        b["allocated_subject_ids"] = list(b["allocated_subject_ids"])
        with self.assertRaisesRegex(ValueError, "exact assignment and founding clusters"):
            assess_reproductive_developmental_empirical_input(document)
        document = self.document("animal_in_utero")
        source = document["stage_transitions"][0]
        duplicate = copy.deepcopy(source)
        duplicate["transition_id"] += "-duplicate-native-stage"
        document["stage_transitions"].append(duplicate)
        with self.assertRaisesRegex(ValueError, "allocated more than once at native stage"):
            assess_reproductive_developmental_empirical_input(document)

    def test_d4_shared_device_or_transitive_culture_components(self):
        document = self.document("animal_artificial_womb")
        for arm_id in {item["arm_id"] for item in document["support_episodes"]}:
            episodes = [item for item in document["support_episodes"] if item["arm_id"] == arm_id]
            donor = next(item for item in episodes if item["founding_lineage_id"].endswith("-A"))
            for episode in episodes:
                if episode["founding_lineage_id"].endswith("-B"):
                    episode["device_run_id"] = donor["device_run_id"]
        self.assert_blocked(document, D4, "shared_culture_or_device_run_pseudoreplication")
        episodes = [
            {"support_episode_id": "A", "conceptus_id": "conceptus-A", "device_run_id": "device-A", "culture_run_id": "culture-A"},
            {"support_episode_id": "B", "conceptus_id": "conceptus-B", "device_run_id": "device-A", "culture_run_id": "culture-B"},
            {"support_episode_id": "C", "conceptus_id": "conceptus-C", "device_run_id": "device-C", "culture_run_id": "culture-B"},
        ]
        count, missing = empirical._support_run_component_count(episodes, empirical._WorkBudget())
        self.assertEqual((count, missing), (1, 0))

    def test_comparator_formulation_component_semantics(self):
        document = self.document("animal_in_utero")
        for arm in document["arms"]:
            if arm["role"] == "comparator":
                arm["formulation_id"] = "TEST-formulation"
        with self.assertRaisesRegex(ValueError, "never the active intervention formulation"):
            assess_reproductive_developmental_empirical_input(document)
        for kind, field in (("active", "contains_editor"), ("untreated", "contains_payload"), ("editor_null", "contains_editor")):
            with self.subTest(kind=kind):
                document = self.document("animal_in_utero")
                formulation = next(item for item in document["formulations"] if item["formulation_kind"] == kind)
                formulation[field] = not formulation[field]
                with self.assertRaisesRegex(ValueError, "component-presence flags"):
                    assess_reproductive_developmental_empirical_input(document)
        document = self.document("animal_in_utero")
        document["arms"][1]["formulation_id"] = "TEST-undeclared-control"
        with self.assertRaisesRegex(ValueError, "undeclared formulation record"):
            assess_reproductive_developmental_empirical_input(document)

    def test_multigenerational_direct_exposure_must_anchor_founding_f0(self):
        for generation_ids in ([], ["TEST-gen-F1"], ["TEST-gen-F0", "TEST-gen-F1"]):
            with self.subTest(generation_ids=generation_ids):
                document = self.document("animal_multigenerational")
                document["intervention"]["direct_exposure_generation_ids"] = generation_ids
                report = self.assert_blocked(document, D8, "direct_exposure_foundation_mismatch")
                self.assertIn("direct_exposure_foundation_mismatch", report["evidence_gates"][D2]["blocking_codes"])
        document = self.document("animal_in_utero")
        document["intervention"]["direct_exposure_generation_ids"] = []
        self.assert_blocked(document, D2, "direct_exposure_foundation_mismatch")

    def test_scope_product_precharge_and_graphwide_reason_budget_execute_early(self):
        document = load_reproductive_developmental_empirical_input(EXAMPLE_PATH)
        for code, applicability in document["research_scope"]["domain_applicability"].items():
            if code == "D1":
                applicability.update(
                    arm_ids=[f"arm-{index}" for index in range(3)],
                    stratum_ids=[f"stratum-{index}" for index in range(3)],
                    generation_ids=[f"generation-{index}" for index in range(3)],
                )
            else:
                applicability.update(applicable=False, arm_ids=[], stratum_ids=[], generation_ids=[], support_context_ids=[])
        with (
            mock.patch.object(empirical, "MAX_CANDIDATE_SCOPES", 1),
            mock.patch.object(empirical, "_scope_product", side_effect=AssertionError("scope product materialized")),
            self.assertRaisesRegex(ValueError, "pre-probe work budget"),
        ):
            assess_reproductive_developmental_empirical_input(document)
        entered = []
        original_gate = empirical._domain_gate
        with (
            mock.patch.object(empirical, "MAX_BLOCKING_REASONS", 20),
            mock.patch.object(empirical, "_domain_gate", side_effect=lambda domain, *args, **kwargs: entered.append(domain) or original_gate(domain, *args, **kwargs)),
            self.assertRaisesRegex(ValueError, "graph-wide budget"),
        ):
            assess_reproductive_developmental_empirical_input(load_reproductive_developmental_empirical_input(EXAMPLE_PATH))
        self.assertLess(len(entered), len(EMPIRICAL_DOMAINS))

    def test_iterative_deep_mapping_sequence_and_exact_comparison(self):
        for kind in ("sequence", "mapping"):
            left = right = None
            for _ in range(1500):
                left = [left] if kind == "sequence" else {"nested": left}
                right = [right] if kind == "sequence" else {"nested": right}
            with self.subTest(kind=kind):
                with self.assertRaisesRegex(ValueError, "nesting exceeds"):
                    encode_reproductive_developmental_empirical(left)
                with self.assertRaisesRegex(ValueError, "comparison nesting exceeds"):
                    empirical._json_exact_equal(left, right)
        self.assertEqual(empirical._canonical_json([None, {"a": None}]), b'[null,{"a":null}]')

    def test_loader_nonblocking_fifo_swap_race_has_completion_deadline(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "race.json"
            path.write_text("{}", encoding="utf-8")
            real_open = os.open
            outcome = []
            captured_flags = []

            def racing_open(target, flags, *args, **kwargs):
                captured_flags.append(flags)
                path.unlink()
                os.mkfifo(path)
                return real_open(target, flags, *args, **kwargs)

            def release_writer():
                try:
                    descriptor = real_open(path, os.O_WRONLY | getattr(os, "O_NONBLOCK", 0))
                    os.write(descriptor, b"{}")
                    os.close(descriptor)
                except OSError:
                    pass

            def load():
                try:
                    load_reproductive_developmental_empirical_input(path)
                    outcome.append("returned")
                except BaseException as error:
                    outcome.append(error)

            timer = threading.Timer(0.5, release_writer)
            timer.start()
            with mock.patch.object(empirical._strict_json.os, "open", side_effect=racing_open):
                thread = threading.Thread(target=load)
                thread.start()
                thread.join(5.0)
                self.assertFalse(thread.is_alive(), "FIFO open blocked beyond the 5.0s deadlock guard")
            timer.cancel()
            self.assertEqual(len(captured_flags), 1)
            if hasattr(os, "O_NONBLOCK"):
                self.assertTrue(captured_flags[0] & os.O_NONBLOCK)
            self.assertEqual(len(outcome), 1)
            self.assertIsInstance(outcome[0], ValueError)
            self.assertIn("regular file", str(outcome[0]))

    def test_terminal_metadata_without_terminal_category_is_not_a_completer(self):
        document = self.document("animal_in_utero")
        for child in document["offspring"]:
            if child["arm_id"] == "TEST-arm-treated" and child["founding_lineage_id"].endswith("-A"):
                child["disposition"].update(
                    terminal_time=Decimal(1), terminal_prescheduled=True,
                    reason="TEST-ONLY terminal metadata without a terminal category",
                )
        self.assert_blocked(document, D7, "terminal_metadata_without_terminal_category")

    def test_d6_cohort_outcomes_unique_allocation_and_destructive_conceptuses(self):
        for status in ("unknown", "not_assessed", "stillbirth"):
            with self.subTest(status=status):
                document = self.document("animal_in_utero")
                for cohort in document["birth_cohorts"]:
                    if cohort["arm_id"] == "TEST-arm-treated":
                        cohort["outcome_status"] = status
                with self.assertRaisesRegex(ValueError, "contradicts measured conceptus outcomes|stillbirth declaration contradicts"):
                    assess_reproductive_developmental_empirical_input(document)
        document = self.document("animal_in_utero")
        source = next(item for item in document["birth_cohorts"] if item["arm_id"] == "TEST-arm-treated")
        duplicate = copy.deepcopy(source)
        duplicate["birth_cohort_id"] += "-duplicate-allocation"
        document["birth_cohorts"].append(duplicate)
        for endpoint in [source["pregnancy_id"], *source["conceptus_ids"]]:
            document["lineage_links"].append({
                "link_id": "TEST-duplicate-birth-" + endpoint, "link_kind": "birth_allocation",
                "from_id": endpoint, "to_id": duplicate["birth_cohort_id"], "provenance": provenance(),
                "description": "TEST-ONLY duplicate native birth allocation.",
            })
        clone_subject_observations(document, source["birth_cohort_id"], duplicate["birth_cohort_id"])
        with self.assertRaisesRegex(ValueError, "more than one birth cohort"):
            assess_reproductive_developmental_empirical_input(document)
        document = self.document("animal_in_utero")
        conceptus = next(item for item in document["conceptuses"] if item["arm_id"] == "TEST-arm-treated")
        child = next(item for item in document["offspring"] if item["conceptus_id"] == conceptus["conceptus_id"])
        conceptus["current_outcome"] = "destructive_sampling"
        document["offspring"] = [item for item in document["offspring"] if item["offspring_id"] != child["offspring_id"]]
        document["observations"] = [item for item in document["observations"] if item["subject_id"] != child["offspring_id"]]
        document["lineage_links"] = [item for item in document["lineage_links"] if item["from_id"] != child["offspring_id"] and item["to_id"] != child["offspring_id"]]
        for transition in document["stage_transitions"]:
            if conceptus["conceptus_id"] in transition["allocated_subject_ids"]:
                transition["advanced_subject_ids"] = [item for item in transition["advanced_subject_ids"] if item != conceptus["conceptus_id"]]
                transition["validly_excluded_subject_ids"] = sorted(transition["validly_excluded_subject_ids"] + [conceptus["conceptus_id"]])
            if child["offspring_id"] in transition["allocated_subject_ids"]:
                transition["allocated_subject_ids"] = [item for item in transition["allocated_subject_ids"] if item != child["offspring_id"]]
                transition["advanced_subject_ids"] = [item for item in transition["advanced_subject_ids"] if item != child["offspring_id"]]
        with self.assertRaisesRegex(ValueError, "non-birth conceptus outcomes|live_birth declaration contradicts"):
            assess_reproductive_developmental_empirical_input(document)

    def test_surviving_offspring_transition_and_disposition_consistency(self):
        for category in ("lost_subject_ids", "unknown_subject_ids", "validly_excluded_subject_ids"):
            with self.subTest(category=category):
                document = self.document("animal_in_utero")
                child = next(item for item in document["offspring"] if item["arm_id"] == "TEST-arm-treated")
                for transition in document["stage_transitions"]:
                    if child["offspring_id"] in transition["allocated_subject_ids"]:
                        transition["advanced_subject_ids"] = [item for item in transition["advanced_subject_ids"] if item != child["offspring_id"]]
                        transition[category] = sorted(transition[category] + [child["offspring_id"]])
                with self.assertRaisesRegex(ValueError, "offspring .* surviving requires advanced_subject_ids"):
                    assess_reproductive_developmental_empirical_input(document)

    def test_transition_alias_and_reverse_topology_cannot_bypass_semantic_stage(self):
        for alias in (True, False):
            with self.subTest(alias=alias):
                document = self.document("animal_in_utero")
                source = next(item for item in document["stage_transitions"] if item["arm_id"] == "TEST-arm-treated" and item["from_stage"] == "mating_attempt")
                duplicate = copy.deepcopy(source)
                duplicate["transition_id"] += "-alias" if alias else "-reverse"
                if alias:
                    duplicate["from_stage"] += "-alias"
                    duplicate["to_stage"] += "-alias"
                else:
                    duplicate["from_stage"], duplicate["to_stage"] = source["to_stage"], source["from_stage"]
                document["stage_transitions"].append(duplicate)
                clone_subject_observations(document, source["transition_id"], duplicate["transition_id"])
                with self.assertRaisesRegex(ValueError, "invalid or reversed native stage topology"):
                    assess_reproductive_developmental_empirical_input(document)

    def test_actual_support_kind_must_be_in_declared_scope_and_match_conceptus(self):
        document = self.document("animal_artificial_womb")
        for episode in document["support_episodes"]:
            if episode["arm_id"] == "TEST-arm-treated" and episode["founding_lineage_id"].endswith("-A"):
                episode.update(support_kind="preimplantation_culture", entry_stage="zygote", exit_stage="preimplantation_embryo")
        for conceptus in document["conceptuses"]:
            if conceptus["arm_id"] == "TEST-arm-treated" and conceptus["founding_lineage_id"].endswith("-A"):
                conceptus.update(entry_stage="zygote", lineage_stage="zygote")
        with self.assertRaisesRegex(ValueError, "outside declared support_context.support_kinds"):
            assess_reproductive_developmental_empirical_input(document)

    def test_exposure_anchor_survives_d8_applicability_relabeling(self):
        document = self.document("animal_multigenerational")
        document["intervention"]["direct_exposure_generation_ids"] = ["TEST-gen-F1"]
        document["research_scope"]["domain_applicability"]["D8"] = {
            "applicable": False, "rationale": "TEST-ONLY scope out D8 while retaining descendant D2 evidence.",
            "arm_ids": [], "stratum_ids": [], "generation_ids": [], "support_context_ids": [],
        }
        remove_requirements(document, lambda item: item["domain"] == D8)
        ledger = document["evidence_ledger"][empirical.DOMAIN_LEDGER_KEYS[D8]]
        ledger.update(
            status="not_assessed", treated_arm_ids=[], comparator_arm_ids=[], requirements_prespecified=False,
            declared_common_completer_cluster_ids=[],
        )
        self.assert_blocked(document, D2, "direct_exposure_foundation_mismatch")

    def test_comparator_only_cannot_complete_and_active_formulation_must_be_active(self):
        document = control_only_document(self.document("animal_in_utero"))
        report = assess_reproductive_developmental_empirical_input(document)
        self.assertFalse(report["research_completeness"]["gate_passed_for_research_evidence"])
        self.assertFalse(report["research_completeness"]["genuine_treated_subjects_and_evidence_present"])
        self.assertEqual(report["research_completeness"]["maximum_positive_claim"], "none")
        document = self.document("animal_in_utero")
        document["intervention"].update(editor_used=False, payload_used=False)
        document["research_scope"]["required_control_kinds"] = ["untreated"]
        for formulation in document["formulations"]:
            if formulation["formulation_kind"] in ("active", "editor_null"):
                formulation.update(contains_editor=False, contains_payload=False)
        with self.assertRaisesRegex(ValueError, "at least one active editor, vector, or payload"):
            assess_reproductive_developmental_empirical_input(document)

    def test_pregnancy_and_conceptus_require_distinct_genetic_parent_records(self):
        document = self.document("human_in_utero")
        pregnancy = next(item for item in document["pregnancies"] if item["arm_id"] == "TEST-arm-treated")
        pregnancy["genetic_sire_parent_id"] = pregnancy["genetic_dam_parent_id"]
        with self.assertRaisesRegex(ValueError, "distinct genetic sire and genetic dam"):
            assess_reproductive_developmental_empirical_input(document)
        document = self.document("animal_in_utero")
        conceptus = next(item for item in document["conceptuses"] if item["arm_id"] == "TEST-arm-treated")
        conceptus["genetic_sire_parent_id"] = conceptus["genetic_dam_parent_id"]
        with self.assertRaisesRegex(ValueError, "distinct genetic sire and genetic dam"):
            assess_reproductive_developmental_empirical_input(document)

    def test_public_assessor_charges_before_second_subject_list(self):
        document = self.document("animal_in_utero")
        source = document["stage_transitions"][0]
        scope = {field: source[field] for field in empirical.SCOPE_FIELDS}
        transitions, requirements = [], []
        for index in range(16):
            transition = copy.deepcopy(source)
            transition.update(
                transition_id=f"TEST-resource-empty-{index}", allocated_subject_ids=[], advanced_subject_ids=[],
                lost_subject_ids=[], validly_excluded_subject_ids=[], unknown_subject_ids=[],
            )
            transitions.append(transition)
            requirements.append({
                "requirement_id": f"TEST-resource-requirement-{index}", "domain": D5, "role": "stage_resolved_loss",
                "subject_kind": "stage_transition", **scope, "stage": "native-stage", "native_unit": "native-count",
                "collection_mode": "in_utero_research", "schedule": [Decimal(0)], "prespecified": True,
                "description": "TEST-ONLY public candidate budget regression.",
            })
        document.update(stage_transitions=transitions, requirements=requirements, observations=[], assays=[], qc_records=[])
        for code, applicability in document["research_scope"]["domain_applicability"].items():
            if code == "D5":
                applicability.update(
                    applicable=True, arm_ids=[scope["arm_id"]], stratum_ids=[scope["stratum_id"]],
                    generation_ids=[scope["generation_id"]], support_context_ids=[scope["support_context_id"]],
                )
            else:
                applicability.update(applicable=False, arm_ids=[], stratum_ids=[], generation_ids=[], support_context_ids=[])
        for entry in document["evidence_ledger"].values():
            entry["required_requirement_ids"] = []
            entry["declared_common_completer_cluster_ids"] = []
        document["evidence_ledger"][empirical.DOMAIN_LEDGER_KEYS[D5]]["required_requirement_ids"] = [item["requirement_id"] for item in requirements]
        calls = []
        original = empirical._subject_ids_for_requirement

        def recording(requirement, registries):
            value = original(requirement, registries)
            calls.append(len(value))
            return value

        with (
            mock.patch.object(empirical, "MAX_CANDIDATE_SCOPES", 1),
            mock.patch.object(empirical, "_subject_ids_for_requirement", side_effect=recording),
            self.assertRaisesRegex(ValueError, "pre-probe work budget"),
        ):
            assess_reproductive_developmental_empirical_input(document)
        self.assertEqual(len(calls), 1)
        self.assertEqual(sum(calls), 16)

    def test_observation_reason_budget_covers_unselected_not_applicable_observations(self):
        document = self.document("animal_in_utero")
        for applicability in document["research_scope"]["domain_applicability"].values():
            applicability.update(applicable=False, arm_ids=[], stratum_ids=[], generation_ids=[], support_context_ids=[])
        for observation in document["observations"]:
            observation.update(
                status="unknown", status_reason="TEST-ONLY observation cap regression", native_value=None,
                detection_status="not_applicable", lod=None, loq=None,
            )
        with mock.patch.object(empirical, "MAX_BLOCKING_REASONS", 1), self.assertRaisesRegex(ValueError, "graph-wide budget"):
            assess_reproductive_developmental_empirical_input(document)
        report = assess_reproductive_developmental_empirical_input(document)
        observation_reasons = sum(len(item["blocking_reasons"]) for item in report["observation_assessments"])
        self.assertGreater(observation_reasons, 0)
        self.assertGreaterEqual(report["resource_usage"]["blocking_reasons"]["used"], observation_reasons)

    def test_large_direct_string_preflight_is_bounded_and_escaping_is_preserved(self):
        payload = {"payload": "x" * (4 * 1024 * 1024)}
        tracemalloc.start()
        try:
            with mock.patch.object(empirical, "MAX_OUTPUT_BYTES", 1024), self.assertRaisesRegex(ValueError, "serialized bytes"):
                encode_reproductive_developmental_empirical(payload)
            _, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        self.assertLess(peak, 256 * 1024)
        escaped = {"text": "a\n\"\\"}
        self.assertEqual(empirical._canonical_json(escaped), b'{"text":"a\\n\\"\\\\"}')

    def test_exposure_anchor_is_independent_of_all_domain_applicability(self):
        document = self.document("animal_multigenerational")
        document["intervention"]["direct_exposure_generation_ids"] = ["TEST-gen-F1"]
        remove_requirements(document, lambda item: item["domain"] == D1 and item["generation_id"] != "TEST-gen-F0")
        document["research_scope"]["domain_applicability"]["D1"]["generation_ids"] = ["TEST-gen-F0"]
        for code in ("D2", "D3", "D4", "D5", "D6", "D7", "D8"):
            document["research_scope"]["domain_applicability"][code].update(
                applicable=False, arm_ids=[], stratum_ids=[], generation_ids=[], support_context_ids=[],
            )
        document["evidence_ledger"][empirical.DOMAIN_LEDGER_KEYS[D1]]["declared_common_completer_cluster_ids"] = sorted({
            item["cluster_id"] for item in document["assignment_clusters"]
            if item["generation_id"] == "TEST-gen-F0" and item["cluster_kind"] == "independent_mating_litter_and_lineage_cluster"
        })
        self.assert_blocked(document, D1, "direct_exposure_foundation_mismatch")
        document = self.document("animal_in_utero")
        document["intervention"]["direct_exposure_generation_ids"] = []
        for code in ("D2", "D5", "D6", "D7"):
            document["research_scope"]["domain_applicability"][code].update(
                applicable=False, arm_ids=[], stratum_ids=[], generation_ids=[], support_context_ids=[],
            )
        self.assert_blocked(document, D1, "direct_exposure_foundation_mismatch")

    def test_global_unknown_support_and_birth_outcomes_cannot_have_positive_observations(self):
        document = self.document("animal_artificial_womb")
        document["research_scope"]["domain_applicability"]["D5"].update(
            applicable=False, arm_ids=[], stratum_ids=[], generation_ids=[], support_context_ids=[],
        )
        for conceptus in document["conceptuses"]:
            conceptus["current_outcome"] = "unknown"
        for episode in document["support_episodes"]:
            episode["outcome_status"] = "unknown"
        for transition in document["stage_transitions"]:
            transition["advanced_subject_ids"] = []
            transition["lost_subject_ids"] = []
            transition["validly_excluded_subject_ids"] = []
            transition["unknown_subject_ids"] = list(transition["allocated_subject_ids"])
        with self.assertRaisesRegex(ValueError, "positive support-survival observation.*contradicts"):
            assess_reproductive_developmental_empirical_input(document)
        document = self.document("animal_in_utero")
        removed = {item["offspring_id"] for item in document["offspring"] if item["arm_id"] == "TEST-arm-treated"}
        removed_transitions = {
            item["transition_id"] for item in document["stage_transitions"]
            if any(subject in removed for subject in item["allocated_subject_ids"])
        }
        document["offspring"] = [item for item in document["offspring"] if item["offspring_id"] not in removed]
        document["observations"] = [item for item in document["observations"] if item["subject_id"] not in removed | removed_transitions]
        document["lineage_links"] = [item for item in document["lineage_links"] if item["from_id"] not in removed and item["to_id"] not in removed]
        document["stage_transitions"] = [item for item in document["stage_transitions"] if item["transition_id"] not in removed_transitions]
        for cohort in document["birth_cohorts"]:
            if cohort["arm_id"] == "TEST-arm-treated":
                cohort["outcome_status"] = "unknown"
        for conceptus in document["conceptuses"]:
            if conceptus["arm_id"] == "TEST-arm-treated":
                conceptus["current_outcome"] = "unknown"
        with self.assertRaisesRegex(ValueError, "birth allocation|positive birth observation|contradicts conceptus outcome"):
            assess_reproductive_developmental_empirical_input(document)
        for scope in ("human_embryo_culture", "animal_artificial_womb"):
            with self.subTest(scope=scope, outcome="negative-support-survival"):
                document = self.document(scope)
                observation = next(item for item in document["observations"] if item["domain"] == D4 and item["arm_id"] == "TEST-arm-treated")
                observation.update(detection_status="negative", native_value="TEST-ONLY measured negative support-survival finding.")
                with self.assertRaisesRegex(ValueError, "negative support-survival observation.*expected native support_died"):
                    assess_reproductive_developmental_empirical_input(document)
        for scope in ("animal_in_utero", "human_in_utero"):
            with self.subTest(scope=scope, outcome="negative-live-birth"):
                document = self.document(scope)
                observation = next(item for item in document["observations"] if item["domain"] == D6 and item["arm_id"] == "TEST-arm-treated" and "live_birth" in item["requirement_id"])
                observation.update(detection_status="negative", native_value="TEST-ONLY measured negative live-birth finding.")
                with self.assertRaisesRegex(ValueError, "negative live-birth observation.*expected not_live_born"):
                    assess_reproductive_developmental_empirical_input(document)

    def test_surviving_offspring_disposition_is_globally_consistent(self):
        document = self.document("animal_in_utero")
        document["research_scope"]["domain_applicability"]["D7"].update(
            applicable=False, arm_ids=[], stratum_ids=[], generation_ids=[], support_context_ids=[],
        )
        child = next(item for item in document["offspring"] if item["arm_id"] == "TEST-arm-treated")
        child["disposition"].update(early_death=True, terminal_time=Decimal(1), reason="TEST-ONLY surviving with early death")
        for transition in document["stage_transitions"]:
            if child["offspring_id"] in transition["allocated_subject_ids"]:
                transition["advanced_subject_ids"] = [item for item in transition["advanced_subject_ids"] if item != child["offspring_id"]]
                transition["lost_subject_ids"] = [child["offspring_id"]]
        with self.assertRaisesRegex(ValueError, "surviving offspring .* incompatible"):
            assess_reproductive_developmental_empirical_input(document)

    def test_conceptus_lifecycle_stage_outcome_state_machine(self):
        document = self.document("human_embryo_culture")
        for conceptus in document["conceptuses"]:
            conceptus["lineage_stage"] = "fetus"
        with self.assertRaisesRegex(ValueError, "lineage stage fetus contradicts support exit stage"):
            assess_reproductive_developmental_empirical_input(document)
        document = self.document("animal_in_utero")
        for conceptus in document["conceptuses"]:
            conceptus["entry_stage"] = "progenitor"
            conceptus["lineage_stage"] = "progenitor"
        with self.assertRaisesRegex(ValueError, "requires a zygote-or-later entry and fetal birth lineage"):
            assess_reproductive_developmental_empirical_input(document)
        document = self.document("human_embryo_culture")
        document["support_episodes"][0]["exit_stage"] = "fetus"
        with self.assertRaisesRegex(ValueError, "entry/exit stages|lineage stage"):
            assess_reproductive_developmental_empirical_input(document)

    def test_d4_missing_run_dimensions_and_repeated_conceptus_episodes(self):
        for field in ("device_run_id", "culture_run_id"):
            with self.subTest(field=field):
                document = self.document("animal_artificial_womb")
                for episode in document["support_episodes"]:
                    episode[field] = None
                self.assert_blocked(document, D4, "missing_support_run_identity")
        document = self.document("animal_artificial_womb")
        source = document["support_episodes"][0]
        clone = copy.deepcopy(source)
        clone["support_episode_id"] += "-serial-duplicate"
        document["support_episodes"].append(clone)
        clone_subject_observations(document, source["support_episode_id"], clone["support_episode_id"])
        document["lineage_links"].append({
            "link_id": "TEST-serial-support-duplicate", "link_kind": "support",
            "from_id": source["conceptus_id"], "to_id": clone["support_episode_id"],
            "provenance": provenance(), "description": "TEST-ONLY repeated conceptus support episode.",
        })
        with self.assertRaisesRegex(ValueError, "repeated/serial support episodes"):
            assess_reproductive_developmental_empirical_input(document)
        duplicate = [
            {"support_episode_id": "run-1", "conceptus_id": "same-conceptus", "device_run_id": "device-1", "culture_run_id": "culture-1"},
            {"support_episode_id": "run-2", "conceptus_id": "same-conceptus", "device_run_id": "device-2", "culture_run_id": "culture-2"},
        ]
        self.assertEqual(empirical._support_run_component_count(duplicate, empirical._WorkBudget()), (1, 0))

    def test_source_offspring_parent_mapping_is_one_to_one(self):
        document = self.document("animal_multigenerational")
        sire = next(item for item in document["parents"] if item["generation_id"] == "TEST-gen-F1" and "genetic_sire" in item["roles"])
        dam = next(
            item for item in document["parents"]
            if item["generation_id"] == "TEST-gen-F1" and item["arm_id"] == sire["arm_id"]
            and item["founding_lineage_id"] == sire["founding_lineage_id"] and "genetic_dam" in item["roles"]
        )
        source = sire["source_offspring_id"]
        dam["source_offspring_id"] = source
        for link in document["lineage_links"]:
            if link["link_kind"] == "reproductive_maturation" and link["to_id"] == dam["parent_id"]:
                link["from_id"] = source
        with self.assertRaisesRegex(ValueError, "maps to multiple parent records"):
            assess_reproductive_developmental_empirical_input(document)
        document = self.document("animal_multigenerational")
        targets = [
            item for item in document["parents"]
            if item["arm_id"] == "TEST-arm-treated" and item["generation_id"] == "TEST-gen-F1"
            and item["founding_lineage_id"].endswith("-A") and any(role in item["roles"] for role in ("genetic_sire", "genetic_dam"))
        ]
        target_ids = {item["parent_id"] for item in targets}
        for parent in targets:
            parent["source_offspring_id"] = None
        document["lineage_links"] = [
            link for link in document["lineage_links"]
            if not (link["link_kind"] == "reproductive_maturation" and link["to_id"] in target_ids)
        ]
        self.assert_blocked(document, D1, "descendant_parent_origin_missing")
        document = self.document("animal_multigenerational")
        maturation = next(link for link in document["lineage_links"] if link["link_kind"] == "reproductive_maturation")
        document["lineage_links"].remove(maturation)
        with self.assertRaisesRegex(ValueError, "missing typed reproductive_maturation"):
            assess_reproductive_developmental_empirical_input(document)

    def test_d7_shared_rearing_component_and_rearing_cluster_validation(self):
        document = self.document("animal_in_utero")
        for arm_id in {item["arm_id"] for item in document["offspring"]}:
            children = [item for item in document["offspring"] if item["arm_id"] == arm_id]
            donor = next(item for item in children if item["founding_lineage_id"].endswith("-A"))
            rearer = next(link["from_id"] for link in document["lineage_links"] if link["link_kind"] == "rearing" and link["to_id"] == donor["offspring_id"])
            for child in children:
                child["rearing_cluster_id"] = "TEST-shared-rearing-component"
                if child["offspring_id"] == donor["offspring_id"]:
                    continue
                document["lineage_links"] = [link for link in document["lineage_links"] if not (link["link_kind"] == "rearing" and link["to_id"] == child["offspring_id"])]
                document["lineage_links"].append({
                    "link_id": "TEST-shared-rearing-" + child["offspring_id"], "link_kind": "rearing",
                    "from_id": rearer, "to_id": child["offspring_id"], "provenance": provenance(),
                    "description": "TEST-ONLY shared rearing across nominal birth clusters.",
                })
        self.assert_blocked(document, D7, "scope_common_completer_floor", "common_completer_mismatch")
        document = self.document("animal_in_utero")
        document["offspring"][0]["rearing_cluster_id"] = "TEST-unmatched-rearing-cluster"
        with self.assertRaisesRegex(ValueError, "rearing component|rearing_cluster_id"):
            assess_reproductive_developmental_empirical_input(document)

    def test_live_born_conceptus_requires_exactly_one_offspring_and_birth_edge(self):
        document = self.document("animal_in_utero")
        source = document["offspring"][0]
        clone = copy.deepcopy(source)
        clone["offspring_id"] += "-duplicate"
        document["offspring"].append(clone)
        clone_subject_observations(document, source["offspring_id"], clone["offspring_id"])
        for link in list(document["lineage_links"]):
            if link["to_id"] == source["offspring_id"] and link["link_kind"] in ("birth", "rearing"):
                extra = copy.deepcopy(link)
                extra.update(link_id=link["link_id"] + "-duplicate", to_id=clone["offspring_id"])
                document["lineage_links"].append(extra)
        with self.assertRaisesRegex(ValueError, "exactly one offspring record and one typed birth edge"):
            assess_reproductive_developmental_empirical_input(document)

    def test_measured_status_reason_does_not_change_native_detection_and_unknown_still_blocks(self):
        document = self.document("animal_in_utero")
        document["observations"][0]["status_reason"] = "TEST-ONLY narrative attached to measured observation"
        self.assert_complete(document, "measured-status-reason-retained")
        document = self.document("animal_in_utero")
        observation = document["observations"][0]
        observation.update(status="unknown", status_reason=None, native_value=None, detection_status="not_applicable", lod=None, loq=None)
        self.assert_blocked(document, observation["domain"], "observation_not_measured")


if __name__ == "__main__":
    unittest.main()
