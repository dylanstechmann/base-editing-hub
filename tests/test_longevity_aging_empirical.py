import copy
import io
import os
import socket
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from decimal import Decimal, Inexact, Rounded, localcontext
from pathlib import Path
from unittest import mock

from baseevidence import cli as cli_module
from baseevidence import longevity_aging_empirical as empirical
from baseevidence.cli import main
from baseevidence.longevity_aging_empirical import (
    D1,
    D2,
    D3,
    D4,
    D5,
    DOMAIN_LEDGER_KEYS,
    EMPIRICAL_DOMAINS,
    INPUT_SCHEMA_ID,
    SCHEMA_ID,
    assess_longevity_aging_empirical_input,
    encode_longevity_aging_empirical,
    load_longevity_aging_empirical_input,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
EXAMPLE_PATH = REPO_ROOT / "examples" / "longevity_aging_empirical_demo.json"


def provenance(kind="measured"):
    return {
        "record_kind": kind,
        "source_description": f"TEST-ONLY wholly invented declared {kind} provenance; no biological record exists.",
        "source_locator": f"TEST-ONLY://invented/longevity-aging/{kind}",
    }


def reverse_arrays(value):
    if isinstance(value, dict):
        return {key: reverse_arrays(value[key]) for key in reversed(list(value))}
    if isinstance(value, list):
        return [reverse_arrays(item) for item in reversed(value)]
    return value


def schedule(time, phase):
    return {"time": Decimal(time), "phase": phase}


def measured_document(model_class="animal", units_per_arm=2):
    """Wholly invented TEST-ONLY complete fixture; measured labels are not biology."""
    if units_per_arm < 2 or units_per_arm > 26:
        raise ValueError("TEST fixtures require two to 26 organisms per arm")
    lines = tuple("ABCDEFGHIJKLMNOPQRSTUVWXYZ"[:units_per_arm])
    animal = model_class == "animal"
    if model_class not in ("human", "animal"):
        raise ValueError(model_class)
    species = f"TEST-ONLY-invented-{model_class}-species"
    stratum_id = f"TEST-{model_class}-stratum"
    arms_spec = [
        ("treated-challenge", "treated", None),
        ("comparator-challenge", "comparator", "untreated"),
    ]
    if animal:
        arms_spec += [
            ("treated-sham", "treated", None),
            ("comparator-sham", "comparator", "sham"),
        ]
    arms_spec.sort()
    arm_ids = [item[0] for item in arms_spec]
    challenge_ids = ["TEST-challenge"] if animal else []
    final = Decimal(12) if animal else Decimal(10)
    final_age = Decimal(20) if animal else Decimal(18)
    withdrawal_times = [Decimal(11), Decimal(12)] if animal else []
    document = {
        "schema_id": INPUT_SCHEMA_ID,
        "dataset_id": f"TEST-ONLY-DECLARED-MEASURED-{model_class}-UNVERIFIED",
        "scope_id": f"TEST-ONLY-{model_class}-native-longevity-scope",
        "species_id": species, "taxonomic_class": f"TEST-ONLY-{model_class}-taxonomic-class",
        "model_class": model_class,
        "intervention": {
            "intervention_id": "TEST-intervention", "formulation_id": "TEST-active-formulation",
            "editor_used": False, "vector_used": False, "payload_used": False,
            "description": "TEST-ONLY wholly invented intervention identity; no biological experiment exists.",
        },
        "time_origin": "TEST-native-intervention-start", "time_unit": "TEST-native-months",
        "maximum_primary_followup": Decimal(10),
        "research_scope": {
            "description": "TEST-ONLY one native species/model/intervention/time-origin scope; record accounting only.",
            "required_control_kinds": ["untreated", "sham"] if animal else ["untreated"],
            "domain_applicability": {},
            "rationale": "TEST-ONLY exact within-stratum controls and independent organisms; two components are not power.",
        },
        "provenance": provenance(), "strata": [], "arms": [], "assignment_components": [],
        "independent_units": [], "terminal_dispositions": [], "risk_intervals": [], "source_aggregates": [],
        "challenges": [], "pathology_protocol": {
            "prespecified_disease_ids": ["TEST-disease-A", "TEST-disease-B"],
            "target_organ_kinds": sorted(empirical.MULTI_ORGAN_KINDS),
            "late_life_window_start": Decimal(8), "late_life_window_end": final_age,
            "multi_organ_safety_scope": True, "provenance": provenance(),
            "rationale": "TEST-ONLY all protocol organs and native late windows retained; terminal lesions are not incidence.",
        },
        "pathology_records": [], "withdrawal_design": None, "requirements": [], "assays": [],
        "qc_records": [], "observations": [], "evidence_ledger": {},
        "limitations": "TEST-ONLY wholly invented measured-looking fixture; no real organism, assay, husbandry, pathology, or biological evidence exists.",
    }
    for code, domain in empirical.DOMAIN_CODES.items():
        applicable = animal or code in ("D1", "D2", "D4")
        document["research_scope"]["domain_applicability"][code] = {
            "applicable": applicable,
            "rationale": f"TEST-ONLY {code} exact native scope; no proxy or cross-model claim." if applicable else f"TEST-ONLY prospective {code} not_applicable rationale; no native design or observations.",
            "arm_ids": arm_ids if applicable else [], "stratum_ids": [stratum_id] if applicable else [],
            "challenge_ids": challenge_ids if animal and code in ("D3", "D5") else [],
            "durable_domain_codes": ["D1", "D2", "D3", "D4"] if animal and code == "D5" else [],
        }
    document["strata"] = [{
        "stratum_id": stratum_id, "species_id": species,
        "taxonomic_class": document["taxonomic_class"], "site_id": "TEST-site",
        "sex": "TEST-exact-sex-stratum", "strain_or_model_id": "TEST-exact-strain-model",
        "disease_or_progeroid_class": "TEST-exact-disease-progeroid-class", "start_age": Decimal(8),
        "time_origin": document["time_origin"], "provenance": provenance(),
        "description": "TEST-ONLY exact arm/site/sex/strain/model/disease/species/start-age/time-origin stratum.",
    }]
    for arm_id, role, control in arms_spec:
        document["arms"].append({
            "arm_id": arm_id, "role": role, "control_kind": control,
            "formulation_id": "TEST-active-formulation" if role == "treated" else f"TEST-{control}-formulation",
            "enrolled_unit_ids": [], "allocated_unit_ids": [], "provenance": provenance(),
            "description": "TEST-ONLY independently allocated arm with exact within-stratum control; no unit reuse.",
        })
    if animal:
        run_ids = [f"TEST-run-{arm}-{line}" for arm in arm_ids for line in lines]
        document["challenges"] = [{
            "challenge_id": "TEST-challenge", "stratum_id": stratum_id, "design_class": "experimental",
            "dose": "TEST-exact-dose", "intensity": "TEST-exact-intensity", "route": "TEST-exact-route",
            "duration": Decimal(1), "run_ids": run_ids,
            "treated_sham_arm_id": "treated-sham", "treated_challenge_arm_id": "treated-challenge",
            "comparator_sham_arm_id": "comparator-sham", "comparator_challenge_arm_id": "comparator-challenge",
            "baseline_time": Decimal(0), "acute_time": Decimal(1),
            "recovery_times": [Decimal(5), Decimal(10)], "final_recovery_horizon": Decimal(10),
            "provenance": provenance(),
            "description": "TEST-ONLY named factorial challenge; acute nadir is not final recovery or general resilience.",
        }]
        document["withdrawal_design"] = {
            "actual_final_administration_time": Decimal(10), "cessation_time": Decimal(10),
            "ongoing_exposure_expression": "washed_out", "maximum_primary_followup_boundary": Decimal(10),
            "post_withdrawal_times": withdrawal_times, "final_horizon": Decimal(12), "single_dose": True,
            "control_scope_ids": ["comparator-challenge", "comparator-sham"], "provenance": provenance(),
            "rationale": "TEST-ONLY single dose receives no exemption; exact survival/pathology/function/challenge mirrors and washout are retained.",
        }
    units_by_arm = {}
    for arm_id, role, _control in arms_spec:
        arm = next(item for item in document["arms"] if item["arm_id"] == arm_id)
        units_by_arm[arm_id] = []
        for line in lines:
            unit_id = f"TEST-unit-{arm_id}-{line}"
            component_id = f"TEST-component-{arm_id}-{line}"
            condition = ("sham" if arm_id.endswith("sham") else "challenge") if animal else "not_applicable"
            document["assignment_components"].append({
                "component_id": component_id, "arm_id": arm_id, "stratum_id": stratum_id,
                "component_kind": "independent_assignment_husbandry_component", "provenance": provenance(),
                "description": "TEST-ONLY one genuinely independent organism/assignment component; technical repeats never add n.",
            })
            document["independent_units"].append({
                "unit_id": unit_id, "stratum_id": stratum_id, "arm_id": arm_id,
                "assignment_component_id": component_id,
                "cage_id": f"TEST-cage-{arm_id}-{line}" if animal else None,
                "litter_id": f"TEST-litter-{arm_id}-{line}" if animal else None,
                "husbandry_id": f"TEST-husbandry-{arm_id}-{line}" if animal else None,
                "site_id": "TEST-site", "challenge_id": "TEST-challenge" if animal else None,
                "challenge_condition": condition,
                "challenge_run_id": f"TEST-run-{arm_id}-{line}" if animal else None,
                "entry_age": Decimal(8), "entry_time": Decimal(0), "enrolled": True, "allocated": True,
                "provenance": provenance(), "description": "TEST-ONLY one independent organism, never a visit/cage/assay/run inflate n.",
            })
            arm["enrolled_unit_ids"].append(unit_id)
            arm["allocated_unit_ids"].append(unit_id)
            units_by_arm[arm_id].append(unit_id)
            document["terminal_dispositions"].append({
                "unit_id": unit_id, "terminal_category": "censor", "death_kind": None,
                "censor_kind": "administrative", "event_age": final_age, "event_time": final,
                "last_known_alive_age": final_age, "last_known_alive_time": final,
                "terminal_prescheduled": False, "reason": "TEST-ONLY administrative final right censor; not death or exclusion.",
                "provenance": provenance(), "description": "TEST-ONLY authoritative final administrative censor with last-known-alive reconciliation.",
            })
            for domain, start, end, mirror in ((D1, Decimal(0), Decimal(10), None), *(([(D5, Decimal(10), final, "PRIMARY")] if animal else []))):
                interval_id = f"TEST-risk-{domain}-{arm_id}"
                document["risk_intervals"].append({
                    "interval_id": interval_id, "domain": domain,
                    "mirrors_interval_id": f"TEST-risk-{D1}-{arm_id}" if mirror else None,
                    "arm_id": arm_id, "stratum_id": stratum_id, "interval_index": 0,
                    "start_time": start, "end_time": end, "prior_risk_unit_ids": [],
                    "new_entrant_unit_ids": [unit_id] if line == "A" else [],
                    "death_unit_ids": [], "censor_unit_ids": [unit_id] if line == "A" else [],
                    "destructive_sampling_unit_ids": [], "valid_exclusion_unit_ids": [],
                    "loss_unit_ids": [], "unknown_unit_ids": [], "next_risk_unit_ids": [],
                    "provenance": provenance(), "description": "TEST-ONLY placeholder risk row replaced with exact whole-arm conservation below.",
                })
    # Replace per-unit placeholder risk rows with one exact row per arm/domain.
    document["risk_intervals"] = []
    for domain, start, end in ((D1, Decimal(0), Decimal(10)), *(([(D5, Decimal(10), final)] if animal else []))):
        for arm_id in arm_ids:
            members = units_by_arm[arm_id]
            document["risk_intervals"].append({
                "interval_id": f"TEST-risk-{domain}-{arm_id}", "domain": domain,
                "mirrors_interval_id": f"TEST-risk-{D1}-{arm_id}" if domain == D5 else None,
                "arm_id": arm_id, "stratum_id": stratum_id, "interval_index": 0,
                "start_time": start, "end_time": end, "prior_risk_unit_ids": [],
                "new_entrant_unit_ids": list(members), "death_unit_ids": [], "censor_unit_ids": list(members),
                "destructive_sampling_unit_ids": [], "valid_exclusion_unit_ids": [],
                "loss_unit_ids": [], "unknown_unit_ids": [], "next_risk_unit_ids": [],
                "provenance": provenance(), "description": "TEST-ONLY exact prior+new=next+all exits; right censoring remains explicit.",
            })

    primary_requirements = {}
    primary_assays = {}
    primary_qc = {}
    primary_observations = {}
    for arm_id in arm_ids:
        requirement_specs = [
            (D1, role, None, [schedule("0", "survival_record")]) for role in sorted(empirical.REQUIRED_ROLES[D1])
        ] + [
            (D2, role, None, [schedule("0", "baseline"), schedule("5", "longitudinal"), schedule("10", "longitudinal")])
            for role in sorted(empirical.REQUIRED_ROLES[D2])
        ] + [
            (D4, role, None, [schedule("0", "pathology_record")]) for role in sorted(empirical.REQUIRED_ROLES[D4])
        ]
        if animal:
            requirement_specs.append((D3, "challenge_specific_response_and_recovery", "TEST-challenge", [schedule("0", "baseline"), schedule("1", "acute"), schedule("5", "recovery"), schedule("10", "recovery")]))
        for domain, role, challenge_id, native_schedule in requirement_specs:
            domain_code = next(code for code, value in empirical.DOMAIN_CODES.items() if value == domain)
            requirement_id = f"TEST-req-{domain_code}-{arm_id}-{role}"
            collection = "clinical" if not animal else "longitudinal"
            if domain == D4:
                collection = "clinical_tissue" if not animal else "terminal_necropsy"
            requirement = {
                "requirement_id": requirement_id, "domain": domain, "role": role,
                "stratum_id": stratum_id, "arm_id": arm_id, "challenge_id": challenge_id,
                "organ_id": "TEST-protocol-all-organs" if role == "organ_pathology" else None,
                "native_unit": "TEST-native-unit", "collection_mode": collection,
                "schedule": native_schedule, "prespecified": True,
                "frailty_version": "TEST-frailty-v1" if role == "native_frailty" else None,
                "frailty_item_ids": ["TEST-item-1", "TEST-item-2", "TEST-item-3"] if role == "native_frailty" else [],
                "frailty_direction": "higher_is_worse" if role == "native_frailty" else None,
                "mirrors_requirement_id": None, "provenance": provenance(),
                "description": "TEST-ONLY exact native role/schedule; direct components and horizons cannot be proxied.",
            }
            document["requirements"].append(requirement)
            primary_requirements[requirement_id] = requirement
            assay_id = f"TEST-assay-{len(document['assays']):05d}"
            assay = {
                "assay_id": assay_id, "domain": domain, "kind": f"{role}_native_assay",
                "quantitative": domain == D2, "species_id": species, "matrix_appropriate": True,
                "provenance": provenance(), "direct_empirical": True, "direct_measurement": True,
                "mirrors_assay_id": None, "description": "TEST-ONLY direct native assay with complete role-specific QC.",
            }
            document["assays"].append(assay)
            primary_assays[requirement_id] = assay
            primary_qc[assay_id] = []
            for component in empirical._required_qc_components(assay):
                qc = {
                    "qc_id": f"TEST-qc-{len(document['qc_records']):06d}", "assay_id": assay_id,
                    "component": component, "status": "passed", "provenance": provenance(),
                    "direct_empirical": True, "direct_measurement": True, "mirrors_qc_id": None,
                    "description": "TEST-ONLY direct measured passing QC; provenance remains unverified.",
                }
                document["qc_records"].append(qc)
                primary_qc[assay_id].append(qc)
            if domain == D4:
                continue
            for unit_id in units_by_arm[arm_id]:
                for entry in native_schedule:
                    observation_id = f"TEST-observation-{len(document['observations']):06d}"
                    frailty_results = []
                    if role == "native_frailty":
                        frailty_results = [{
                            "item_id": item_id, "status": "measured", "native_value": Decimal("0.1"),
                            "native_unit": "TEST-native-unit",
                        } for item_id in requirement["frailty_item_ids"]]
                    observation = {
                        "observation_id": observation_id, "domain": domain, "requirement_id": requirement_id,
                        "assay_id": assay_id, "unit_id": unit_id, "scheduled_time": entry["time"],
                        "actual_time": entry["time"], "phase": entry["phase"], "status": "measured",
                        "status_reason": None, "detection_status": "negative",
                        "provenance": provenance(), "direct_empirical": True, "direct_measurement": True,
                        "native_value": Decimal("0.1") if domain == D2 else "TEST-ONLY native measured record; no benefit inference",
                        "native_unit": "TEST-native-unit", "lod": None, "loq": None,
                        "technical_artifact_kind": "none", "technical_artifact_count": 0,
                        "assay_batch_ids": [f"TEST-assay-batch-{arm_id}-{unit_id}"],
                        "necropsy_batch_ids": [], "frailty_item_results": frailty_results,
                        "frailty_missing_item_ids": [], "frailty_evaluable_denominator": 3 if role == "native_frailty" else None,
                        "nonresponse": False, "rebound": False, "loss_of_effect": False,
                        "mirrors_observation_id": None, "description": "TEST-ONLY measured-looking native outcome; no efficacy, safety, or readiness claim.",
                    }
                    document["observations"].append(observation)
                    primary_observations[(requirement_id, unit_id, entry["time"])] = observation

    def pathology_record(domain, unit_id, arm_id, time, source=None):
        pathology_id = f"TEST-pathology-{len(document['pathology_records']):06d}"
        assay_id = primary_assays[f"TEST-req-D4-{arm_id}-organ_pathology"]["assay_id"] if source is None else f"TEST-assay-{source['assay_id']}"
        if source is not None:
            assay_id = next(item["assay_id"] for item in document["assays"] if item["mirrors_assay_id"] == source["assay_id"])
        disease_assay_id = primary_assays[f"TEST-req-D4-{arm_id}-prespecified_disease_onset"]["assay_id"] if source is None else next(
            item["assay_id"] for item in document["assays"] if item["mirrors_assay_id"] == source["disease_findings"][0]["assay_id"]
        )
        record = {
            "pathology_id": pathology_id, "domain": domain, "unit_id": unit_id, "stratum_id": stratum_id,
            "arm_id": arm_id, "challenge_id": "TEST-challenge" if animal else None,
            "assay_id": assay_id, "scheduled_time": time, "actual_time": time,
            "status": "measured", "status_reason": None,
            "collection_mode": "terminal_necropsy" if animal else "clinical_tissue",
            "native_ascertainment_denominator": 1, "within_unit_joint_morbidity_status": "measured",
            "disease_findings": [{
                "disease_id": disease_id, "status": "measured_absent",
                "finding": "TEST-ONLY disease absent under complete within-unit native ascertainment",
                "onset_detection_age": None,
                "collection_mode": "terminal_necropsy" if animal else "clinical_tissue",
                "assay_id": disease_assay_id,
            } for disease_id in sorted(document["pathology_protocol"]["prespecified_disease_ids"])],
            "attained_age": Decimal(8) + time if domain == D5 else final_age,
            "animal_review": {
                "complete_nonexcluded_itt_necropsy": True, "blinded": True, "qualified": True,
                "site_specific": True, "selective_necropsy": False, "autolysis_or_missing_tissue": False,
                "unavailable_adjudication": False,
            } if animal else None,
            "human_review": None if animal else {
                "clinical_ascertainment": False, "registry_ascertainment": False,
                "clinical_tissue_ascertainment": True, "independent_death_specialty_adjudication": False,
                "research_necropsy_fabricated": False,
            },
            "organs": [{
                "organ_id": f"TEST-organ-{unit_id}-{kind}", "organ_kind": kind, "status": "measured",
                "finding": "TEST-ONLY no lesion detected under complete native ascertainment; not incidence or safety",
                "finding_class": "no_detected_lesion",
                "collection_mode": "terminal_necropsy" if animal else "clinical_tissue",
                "onset_detection_age": Decimal(8) + time if domain == D5 else final_age,
            } for kind in sorted(empirical.MULTI_ORGAN_KINDS)],
            "cause": {"underlying": None, "contributing": None, "immediate": None, "humane_endpoint_context": None, "adjudication_status": "not_applicable"},
            "provenance": provenance(), "direct_empirical": True, "direct_measurement": True,
            "mirrors_pathology_id": source["pathology_id"] if source else None,
            "necropsy_batch_ids": [f"TEST-necropsy-batch-{arm_id}-{unit_id}"],
            "description": "TEST-ONLY complete within-unit native pathology ascertainment; no selective subset or multimorbidity stitching.",
        }
        document["pathology_records"].append(record)
        return record

    primary_pathology = {}
    for arm_id in arm_ids:
        for unit_id in units_by_arm[arm_id]:
            primary_pathology[unit_id] = pathology_record(D4, unit_id, arm_id, Decimal(0))

    if animal:
        for requirement_id, requirement in list(primary_requirements.items()):
            mirror_id = f"TEST-mirror-{requirement_id}"
            mirror = copy.deepcopy(requirement)
            mirror.update(
                requirement_id=mirror_id, domain=D5,
                schedule=[schedule(time, "post_withdrawal") for time in withdrawal_times],
                mirrors_requirement_id=requirement_id,
            )
            document["requirements"].append(mirror)
            source_assay = primary_assays[requirement_id]
            assay_mirror = copy.deepcopy(source_assay)
            assay_mirror.update(assay_id=f"TEST-assay-{len(document['assays']):05d}", domain=D5, mirrors_assay_id=source_assay["assay_id"])
            document["assays"].append(assay_mirror)
            for source_qc in primary_qc[source_assay["assay_id"]]:
                qc_mirror = copy.deepcopy(source_qc)
                qc_mirror.update(qc_id=f"TEST-qc-{len(document['qc_records']):06d}", assay_id=assay_mirror["assay_id"], mirrors_qc_id=source_qc["qc_id"])
                document["qc_records"].append(qc_mirror)
            for component in sorted(empirical.QC_BY_DOMAIN[D5]):
                document["qc_records"].append({
                    "qc_id": f"TEST-qc-{len(document['qc_records']):06d}", "assay_id": assay_mirror["assay_id"],
                    "component": component, "status": "passed", "provenance": provenance(),
                    "direct_empirical": True, "direct_measurement": True, "mirrors_qc_id": None,
                    "description": "TEST-ONLY withdrawal-specific mirror/time/outcome QC; not a primary QC mirror.",
                })
            if requirement["domain"] == D4:
                continue
            for unit_id in units_by_arm[requirement["arm_id"]]:
                for time in withdrawal_times:
                    for source_time in [entry["time"] for entry in requirement["schedule"]][:1]:
                        source = primary_observations[(requirement_id, unit_id, source_time)]
                        observation_mirror = copy.deepcopy(source)
                        observation_mirror.update(
                            observation_id=f"TEST-observation-{len(document['observations']):06d}", domain=D5,
                            requirement_id=mirror_id, assay_id=assay_mirror["assay_id"],
                            scheduled_time=time, actual_time=time, phase="post_withdrawal",
                            mirrors_observation_id=source["observation_id"],
                        )
                        document["observations"].append(observation_mirror)
        for unit_id, source in list(primary_pathology.items()):
            for time in withdrawal_times:
                pathology_record(D5, unit_id, source["arm_id"], time, source)

    for domain in EMPIRICAL_DOMAINS:
        requirements = [item["requirement_id"] for item in document["requirements"] if item["domain"] == domain]
        document["evidence_ledger"][DOMAIN_LEDGER_KEYS[domain]] = {
            "status": "sufficient_for_research_evidence", "provenance": provenance(),
            "design": {"mode": "parallel_independent", "description": "TEST-ONLY independent arms/units; paired observations reuse the same unit ID and never add n."},
            "treated_arm_ids": [arm for arm in arm_ids if next(item for item in arms_spec if item[0] == arm)[1] == "treated"],
            "comparator_arm_ids": [arm for arm in arm_ids if next(item for item in arms_spec if item[0] == arm)[1] == "comparator"],
            "required_requirement_ids": requirements, "requirements_prespecified": True,
            "declared_common_completer_unit_ids": [unit for members in units_by_arm.values() for unit in members],
            "limitations": "TEST-ONLY record completeness only; no biological, clinical, efficacy, safety, durability, or readiness conclusion.",
        }
    return document


def primary_animal_document(units_per_arm=2):
    document = measured_document("animal", units_per_arm=units_per_arm)
    applicability = document["research_scope"]["domain_applicability"]["D5"]
    applicability.update(applicable=False, arm_ids=[], stratum_ids=[], challenge_ids=[], durable_domain_codes=[])
    document["withdrawal_design"] = None
    document["pathology_protocol"]["late_life_window_end"] = Decimal(18)
    for disposition in document["terminal_dispositions"]:
        disposition.update(event_time=Decimal(10), last_known_alive_time=Decimal(10), event_age=Decimal(18), last_known_alive_age=Decimal(18))
    for record in document["pathology_records"]:
        if record["domain"] == D4:
            record["attained_age"] = Decimal(18)
            for organ in record["organs"]:
                organ["onset_detection_age"] = Decimal(18)
    for registry in ("requirements", "assays", "observations", "pathology_records", "risk_intervals"):
        document[registry] = [item for item in document[registry] if item["domain"] != D5]
    remaining_assays = {item["assay_id"] for item in document["assays"]}
    document["qc_records"] = [item for item in document["qc_records"] if item["assay_id"] in remaining_assays]
    entry = document["evidence_ledger"][DOMAIN_LEDGER_KEYS[D5]]
    entry.update(
        status="not_assessed", treated_arm_ids=[], comparator_arm_ids=[], required_requirement_ids=[],
        requirements_prespecified=False, declared_common_completer_unit_ids=[],
    )
    return document


def delete_primary_requirement(document, requirement):
    requirement_id = requirement["requirement_id"]
    document["requirements"].remove(requirement)
    document["observations"] = [item for item in document["observations"] if item["requirement_id"] != requirement_id]
    entry = document["evidence_ledger"][DOMAIN_LEDGER_KEYS[requirement["domain"]]]
    entry["required_requirement_ids"].remove(requirement_id)


def set_pathology_competing(record, status, disposition, reason):
    record.update(
        status=status, status_reason=reason, native_ascertainment_denominator=None,
        within_unit_joint_morbidity_status=status, attained_age=disposition["event_age"],
    )
    for organ in record["organs"]:
        organ.update(status="not_assessed", finding=None, finding_class="unknown", onset_detection_age=None)
    for disease in record["disease_findings"]:
        disease.update(status="not_assessed", finding=None, onset_detection_age=None)


def set_observation_competing(observation, status, reason):
    observation.update(status=status, status_reason=reason, native_value=None, detection_status="not_applicable")
    for item in observation["frailty_item_results"]:
        item.update(status="not_assessed", native_value=None)
    if observation["frailty_item_results"]:
        observation["frailty_missing_item_ids"] = [item["item_id"] for item in observation["frailty_item_results"]]
        observation["frailty_evaluable_denominator"] = 0


def configure_terminal(document, unit_id, time, *, sacrifice=False):
    """TEST-ONLY complete phase-aware terminal outcome with all ITT records retained."""
    age = Decimal(8) + Decimal(time)
    disposition = next(item for item in document["terminal_dispositions"] if item["unit_id"] == unit_id)
    disposition.update(
        terminal_category="censor" if sacrifice else "death",
        death_kind=None if sacrifice else "natural",
        censor_kind="scheduled_sacrifice" if sacrifice else None,
        event_time=Decimal(time), event_age=age,
        last_known_alive_time=Decimal(time), last_known_alive_age=age,
        terminal_prescheduled=True if sacrifice else False,
    )
    competing = "competing_destructive_sampling" if sacrifice else "competing_death"
    for observation in document["observations"]:
        if observation["unit_id"] == unit_id and observation["actual_time"] > time:
            set_observation_competing(observation, competing, "TEST-ONLY explicit terminal competing outcome")
    for risk in document["risk_intervals"]:
        members = risk["censor_unit_ids"]
        if unit_id not in members:
            continue
        if sacrifice or risk["domain"] == D1 and time > 10:
            continue
        members.remove(unit_id)
        risk["death_unit_ids"].append(unit_id)
    primary_pathology = next(item for item in document["pathology_records"] if item["domain"] == D4 and item["unit_id"] == unit_id)
    primary_pathology["attained_age"] = age
    for organ in primary_pathology["organs"]:
        organ["onset_detection_age"] = age
    cause = {
        "underlying": "TEST-ONLY underlying", "contributing": "TEST-ONLY contributing",
        "immediate": "TEST-ONLY immediate", "humane_endpoint_context": "TEST-ONLY natural death",
        "adjudication_status": "adjudicated",
    }
    if not sacrifice:
        primary_pathology["cause"] = copy.deepcopy(cause)
    for pathology in document["pathology_records"]:
        if pathology["domain"] != D5 or pathology["unit_id"] != unit_id:
            continue
        if not sacrifice:
            pathology["cause"] = copy.deepcopy(cause)
        if pathology["scheduled_time"] > time:
            set_pathology_competing(pathology, competing, disposition, "TEST-ONLY explicit competing pathology")
    for domain in (D2, D3, D5):
        if any(item["unit_id"] == unit_id and item["domain"] == domain and item["status"].startswith("competing_") for item in document["observations"]):
            completers = document["evidence_ledger"][DOMAIN_LEDGER_KEYS[domain]]["declared_common_completer_unit_ids"]
            if unit_id in completers:
                completers.remove(unit_id)
    return disposition


def encoded(document):
    return empirical._canonical_json(document) + b"\n"


class LongevityAgingEmpiricalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.animal_document = measured_document("animal")
        cls.human_document = measured_document("human")
        cls.primary_animal_document = primary_animal_document()
        cls.animal_report = assess_longevity_aging_empirical_input(cls.animal_document)
        cls.human_report = assess_longevity_aging_empirical_input(cls.human_document)

    def assert_blocked(self, document, code):
        report = assess_longevity_aging_empirical_input(document)
        self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])
        codes = {code for gate in report["evidence_gates"].values() for code in gate["blocking_codes"]}
        self.assertIn(code, codes)
        return report

    def test_public_identity_and_complete_animal_human_branches(self):
        self.assertEqual(SCHEMA_ID, self.animal_report["schema_id"])
        self.assertEqual(empirical.ANALYSIS_KIND, self.animal_report["analysis_kind"])
        for report in (self.animal_report, self.human_report):
            self.assertEqual("measured_complete_for_research_evidence", report["research_completeness"]["evidence_status"])
            self.assertEqual("eligible_for_scoped_human_review", report["research_completeness"]["maximum_positive_claim"])
            self.assertFalse(any(report["readiness"].values()))
            self.assertTrue(all(not item["claim_supported"] for item in report["nonclaims"]))
            self.assertEqual(encoded(report), encode_longevity_aging_empirical(report))

    def test_demo_empty_failing_and_encoder_rebuilds(self):
        document = load_longevity_aging_empirical_input(EXAMPLE_PATH)
        self.assertTrue(document["dataset_id"].startswith("SYNTHETIC-TEST-ONLY"))
        self.assertEqual([], document["observations"])
        report = assess_longevity_aging_empirical_input(document)
        self.assertEqual("not_assessed", report["research_completeness"]["evidence_status"])
        self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])
        self.assertFalse(report["inference_boundaries"]["zero_denominator_treated_as_zero_percent"])
        self.assertEqual(encode_longevity_aging_empirical(report), encoded(report))

    def test_recursive_reordering_and_exact_decimal_context_are_deterministic(self):
        with localcontext() as context:
            context.prec = 2
            reordered = reverse_arrays(self.animal_document)
            self.assertEqual(encoded(self.animal_report), encode_longevity_aging_empirical(assess_longevity_aging_empirical_input(reordered)))

    def test_forged_output_is_rejected_by_private_validator_and_encoder(self):
        forged = copy.deepcopy(self.animal_report)
        forged["readiness"]["clinical_ready"] = True
        with self.assertRaisesRegex(ValueError, "inconsistent"):
            empirical._validate_emitted_report(forged)
        with self.assertRaisesRegex(ValueError, "inconsistent"):
            encode_longevity_aging_empirical(forged)

    def test_measured_negative_outcomes_remain_visible_without_benefit_claim(self):
        document = copy.deepcopy(self.human_document)
        observation = next(item for item in document["observations"] if item["domain"] == D2)
        observation["native_value"] = Decimal("0.2")
        observation["description"] = "TEST-ONLY measured worse native function; negative outcome remains visible."
        report = assess_longevity_aging_empirical_input(document)
        self.assertEqual("eligible_for_scoped_human_review", report["research_completeness"]["maximum_positive_claim"])
        self.assertIn(observation["observation_id"], report["domain_summaries"][D2]["negative_detection_observation_ids"])
        self.assertFalse(report["readiness"]["healthspan_extension_established"])


class LongevityAgingAdversarialTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.animal_document = measured_document("animal")
        cls.human_document = measured_document("human")
        cls.primary_animal_document = primary_animal_document()
        cls.animal_report = assess_longevity_aging_empirical_input(cls.animal_document)
        cls.human_report = assess_longevity_aging_empirical_input(cls.human_document)

    def assert_blocked(self, document, code):
        report = assess_longevity_aging_empirical_input(document)
        self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])
        codes = {code for gate in report["evidence_gates"].values() for code in gate["blocking_codes"]}
        self.assertIn(code, codes)
        return report

    def test_every_primary_mandatory_role_deletion_fails_closed(self):
        cases = [(self.human_document, domain) for domain in (D1, D2, D4)] + [(self.primary_animal_document, D3)]
        for source, domain in cases:
            for role in sorted(empirical.REQUIRED_ROLES[domain]):
                with self.subTest(domain=domain, role=role):
                    document = copy.deepcopy(source)
                    requirement = next(item for item in document["requirements"] if item["domain"] == domain and item["role"] == role)
                    delete_primary_requirement(document, requirement)
                    self.assert_blocked(document, "mandatory_native_role_missing")

    def test_core_arm_scope_and_per_stratum_control_deletions_fail(self):
        for domain in (D1, D2, D4):
            with self.subTest(domain=domain):
                document = copy.deepcopy(self.human_document)
                code = next(code for code, value in empirical.DOMAIN_CODES.items() if value == domain)
                document["research_scope"]["domain_applicability"][code]["arm_ids"].remove("comparator-challenge")
                document["evidence_ledger"][DOMAIN_LEDGER_KEYS[domain]]["comparator_arm_ids"] = []
                self.assert_blocked(document, "allocated_unit_scope_omitted")
                self.assert_blocked(document, "missing_within_stratum_control")
        for source, domain, arm_id in (
            (self.primary_animal_document, D3, "comparator-sham"),
            (self.animal_document, D5, "comparator-challenge"),
        ):
            with self.subTest(domain=domain, scope=arm_id):
                document = copy.deepcopy(source)
                code = next(code for code, value in empirical.DOMAIN_CODES.items() if value == domain)
                document["research_scope"]["domain_applicability"][code]["arm_ids"].remove(arm_id)
                document["evidence_ledger"][DOMAIN_LEDGER_KEYS[domain]]["comparator_arm_ids"].remove(arm_id)
                self.assert_blocked(document, "allocated_unit_scope_omitted")

    def test_independence_and_cage_litter_husbandry_alias_fail_closed(self):
        for field in ("assignment_component_id", "cage_id", "litter_id", "husbandry_id", "challenge_run_id"):
            with self.subTest(field=field):
                document = copy.deepcopy(self.primary_animal_document)
                for unit in document["independent_units"]:
                    if field == "assignment_component_id":
                        if unit["unit_id"].endswith("-B"):
                            other = next(item for item in document["independent_units"] if item["arm_id"] == unit["arm_id"] and item["unit_id"].endswith("-A"))
                            unit[field] = other[field]
                    else:
                        unit[field] = f"TEST-shared-{unit['arm_id']}"
                if field == "challenge_run_id":
                    with self.assertRaisesRegex(ValueError, "challenge run/stratum"):
                        assess_longevity_aging_empirical_input(document)
                else:
                    self.assert_blocked(document, "insufficient_independent_organisms_or_components")
        document = copy.deepcopy(self.human_document)
        repeat = copy.deepcopy(document["observations"][0])
        repeat["observation_id"] = "TEST-technical-repeat-not-organism"
        repeat.update(technical_artifact_kind="technical_replicate", technical_artifact_count=2)
        document["observations"].append(repeat)
        self.assert_blocked(document, "duplicate_or_technical_repeat_observation")

    def test_site_sex_strain_start_age_and_time_origin_cannot_be_relabeled(self):
        for field in ("site_id", "entry_age"):
            with self.subTest(field=field):
                document = copy.deepcopy(self.human_document)
                document["independent_units"][0][field] = "TEST-other-site" if field == "site_id" else Decimal(9)
                with self.assertRaisesRegex(ValueError, "contradicts its exact native stratum"):
                    assess_longevity_aging_empirical_input(document)
        document = copy.deepcopy(self.human_document)
        document["strata"][0]["time_origin"] = "TEST-relabeled-origin"
        with self.assertRaisesRegex(ValueError, "cannot pool or convert"):
            assess_longevity_aging_empirical_input(document)
        for field in ("sex", "strain_or_model_id", "disease_or_progeroid_class"):
            with self.subTest(field=field):
                document = copy.deepcopy(self.human_document)
                treated_units = [item for item in document["independent_units"] if item["arm_id"] == "treated-challenge"]
                second = copy.deepcopy(document["strata"][0])
                second["stratum_id"] = "TEST-second-stratum"
                second[field] = f"TEST-unmatched-{field}"
                document["strata"].append(second)
                for code in ("D1", "D2", "D4"):
                    document["research_scope"]["domain_applicability"][code]["stratum_ids"].append(second["stratum_id"])
                for unit in treated_units:
                    unit["stratum_id"] = second["stratum_id"]
                for registry in ("assignment_components", "requirements", "risk_intervals", "pathology_records"):
                    for record in document[registry]:
                        if record.get("arm_id") == "treated-challenge":
                            record["stratum_id"] = second["stratum_id"]
                self.assert_blocked(document, "insufficient_independent_organisms_or_components")

    def test_risk_set_deletion_nonconservation_and_source_aggregate_insufficiency(self):
        document = copy.deepcopy(self.human_document)
        document["risk_intervals"] = []
        self.assert_blocked(document, "missing_full_risk_distribution")
        document = copy.deepcopy(self.human_document)
        document["risk_intervals"][0]["censor_unit_ids"] = []
        self.assert_blocked(document, "risk_set_nonconservation")
        document = copy.deepcopy(self.human_document)
        document["source_aggregates"] = [{
            "aggregate_id": "TEST-median-only", "arm_id": "treated-challenge", "stratum_id": "TEST-human-stratum",
            "kind": "median", "native_value": Decimal(10), "native_unit": "TEST-native-months",
            "provenance": provenance(), "description": "TEST-ONLY source median is inventory, never a full distribution.",
        }]
        document["risk_intervals"] = [item for item in document["risk_intervals"] if item["arm_id"] != "treated-challenge"]
        self.assert_blocked(document, "missing_full_risk_distribution")
        document = copy.deepcopy(self.human_document)
        disposition = document["terminal_dispositions"][0]
        disposition.update(event_time=Decimal(5), event_age=Decimal(13), last_known_alive_time=Decimal(5), last_known_alive_age=Decimal(13))
        self.assert_blocked(document, "premature_or_unbounded_administrative_censor")

    def test_censor_death_destructive_and_unknown_disposition_misclassification(self):
        for category, death_kind, censor_kind in (
            ("death", "natural", None),
            ("destructive_sampling", None, None),
            ("unknown", None, None),
        ):
            with self.subTest(category=category):
                document = copy.deepcopy(self.human_document)
                disposition = document["terminal_dispositions"][0]
                disposition.update(
                    terminal_category=category, death_kind=death_kind, censor_kind=censor_kind,
                    terminal_prescheduled=True if category == "destructive_sampling" else False,
                    reason="TEST-ONLY explicit terminal category mutation",
                )
                if category == "death":
                    disposition.update(event_age=Decimal(13), event_time=Decimal(5), last_known_alive_age=Decimal(13), last_known_alive_time=Decimal(5))
                if category == "unknown":
                    disposition.update(event_age=None, event_time=None, last_known_alive_age=None, last_known_alive_time=None)
                report = assess_longevity_aging_empirical_input(document)
                self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])
                codes = {code for gate in report["evidence_gates"].values() for code in gate["blocking_codes"]}
                self.assertTrue({"risk_disposition_mismatch", "censor_death_destructive_misclassification", "unknown_disposition"} & codes)

    def test_post_terminal_measurements_require_matching_competing_outcomes(self):
        document = copy.deepcopy(self.human_document)
        disposition = document["terminal_dispositions"][0]
        unit_id = disposition["unit_id"]
        arm_id = next(item["arm_id"] for item in document["independent_units"] if item["unit_id"] == unit_id)
        disposition.update(
            terminal_category="death", death_kind="natural", censor_kind=None,
            event_time=Decimal(5), event_age=Decimal(13),
            last_known_alive_time=Decimal(5), last_known_alive_age=Decimal(13),
        )
        risk = next(item for item in document["risk_intervals"] if item["arm_id"] == arm_id)
        risk["censor_unit_ids"].remove(unit_id)
        risk["death_unit_ids"].append(unit_id)
        self.assert_blocked(document, "terminal_competing_outcome_required")
        document = copy.deepcopy(self.animal_document)
        disposition = document["terminal_dispositions"][0]
        disposition.update(
            terminal_category="death", death_kind="natural", censor_kind=None,
            event_time=Decimal(11), event_age=Decimal(19),
            last_known_alive_time=Decimal(11), last_known_alive_age=Decimal(19),
        )
        self.assert_blocked(document, "pathology_after_terminal_disposition")

    def test_phase_aware_post_primary_death_with_additional_survivor(self):
        document = measured_document("animal", units_per_arm=3)
        disposition = document["terminal_dispositions"][0]
        unit_id = disposition["unit_id"]
        arm_id = next(item["arm_id"] for item in document["independent_units"] if item["unit_id"] == unit_id)
        disposition.update(
            terminal_category="death", death_kind="natural", censor_kind=None,
            event_time=Decimal(11), event_age=Decimal(19),
            last_known_alive_time=Decimal(11), last_known_alive_age=Decimal(19),
        )
        risk = next(item for item in document["risk_intervals"] if item["domain"] == D5 and item["arm_id"] == arm_id)
        risk["censor_unit_ids"].remove(unit_id)
        risk["death_unit_ids"].append(unit_id)
        for observation in document["observations"]:
            if observation["domain"] == D5 and observation["unit_id"] == unit_id and observation["scheduled_time"] == 12:
                observation.update(
                    status="competing_death", status_reason="TEST-ONLY explicit post-primary death",
                    native_value=None, detection_status="not_applicable",
                )
                for item in observation["frailty_item_results"]:
                    item.update(status="not_assessed", native_value=None)
                if observation["frailty_item_results"]:
                    observation["frailty_missing_item_ids"] = [item["item_id"] for item in observation["frailty_item_results"]]
                    observation["frailty_evaluable_denominator"] = 0
        cause = {
            "underlying": "TEST-ONLY underlying", "contributing": "TEST-ONLY contributing",
            "immediate": "TEST-ONLY immediate", "humane_endpoint_context": "TEST-ONLY natural death",
            "adjudication_status": "adjudicated",
        }
        primary_pathology = next(item for item in document["pathology_records"] if item["domain"] == D4 and item["unit_id"] == unit_id)
        primary_pathology["attained_age"] = Decimal(19)
        primary_pathology["cause"] = copy.deepcopy(cause)
        for organ in primary_pathology["organs"]:
            organ["onset_detection_age"] = Decimal(19)
        for pathology in document["pathology_records"]:
            if pathology["domain"] == D5 and pathology["unit_id"] == unit_id:
                pathology["cause"] = copy.deepcopy(cause)
                if pathology["scheduled_time"] == 12:
                    set_pathology_competing(pathology, "competing_death", disposition, "TEST-ONLY death-time pathology already ascertained")
        document["evidence_ledger"][DOMAIN_LEDGER_KEYS[D5]]["declared_common_completer_unit_ids"].remove(unit_id)
        report = assess_longevity_aging_empirical_input(document)
        self.assertEqual("eligible_for_scoped_human_review", report["research_completeness"]["maximum_positive_claim"])
        death_row = next(row for row in report["domain_summaries"][D5]["cohort_accounting"] if row["arm_id"] == arm_id and row["challenge_id"] is None)
        self.assertIn(unit_id, death_row["death_unit_ids"])
        pathology_rows = [row for row in death_row["pathology_accounting"] if row["unit_id"] == unit_id]
        self.assertEqual(["measured", "competing_death"], [row["status"] for row in pathology_rows])
        self.assertEqual([True, True], [row["record_complete"] for row in pathology_rows])
        self.assertFalse(any(report["readiness"].values()))

    def test_valid_prescheduled_sacrifice_with_additional_survivors(self):
        document = primary_animal_document(units_per_arm=3)
        disposition = document["terminal_dispositions"][0]
        unit_id = disposition["unit_id"]
        disposition.update(
            terminal_category="censor", death_kind=None, censor_kind="scheduled_sacrifice",
            event_time=Decimal(5), event_age=Decimal(13),
            last_known_alive_time=Decimal(5), last_known_alive_age=Decimal(13),
            terminal_prescheduled=True,
        )
        for observation in document["observations"]:
            if observation["unit_id"] == unit_id and observation["actual_time"] > 5:
                observation.update(
                    status="competing_destructive_sampling", status_reason="TEST-ONLY prescheduled sacrifice",
                    native_value=None, detection_status="not_applicable",
                )
                for item in observation["frailty_item_results"]:
                    item.update(status="not_assessed", native_value=None)
                if observation["frailty_item_results"]:
                    observation["frailty_missing_item_ids"] = [item["item_id"] for item in observation["frailty_item_results"]]
                    observation["frailty_evaluable_denominator"] = 0
        pathology = next(item for item in document["pathology_records"] if item["unit_id"] == unit_id)
        pathology["attained_age"] = Decimal(13)
        for organ in pathology["organs"]:
            organ["onset_detection_age"] = Decimal(13)
        for domain in (D2, D3):
            document["evidence_ledger"][DOMAIN_LEDGER_KEYS[domain]]["declared_common_completer_unit_ids"].remove(unit_id)
        report = assess_longevity_aging_empirical_input(document)
        self.assertEqual("eligible_for_scoped_human_review", report["research_completeness"]["maximum_positive_claim"])
        codes = {code for gate in report["evidence_gates"].values() for code in gate["blocking_codes"]}
        self.assertNotIn("invalid_competing_outcome", codes)
        self.assertFalse(any(report["readiness"].values()))

    def test_survivor_stitching_and_proxy_substitution_do_not_complete(self):
        document = copy.deepcopy(self.human_document)
        for observation in document["observations"]:
            if observation["domain"] == D2 and observation["scheduled_time"] == 10:
                role = next(item["role"] for item in document["requirements"] if item["requirement_id"] == observation["requirement_id"])
                if role == "direct_function" and observation["unit_id"].endswith("-A") or role == "disability_or_adl_iadl" and observation["unit_id"].endswith("-B"):
                    observation.update(status="not_assessed", status_reason="TEST-ONLY survivor missing", detection_status="not_applicable", native_value=None)
        self.assert_blocked(document, "scope_common_completer_floor")
        document = copy.deepcopy(self.human_document)
        requirement = next(item for item in document["requirements"] if item["domain"] == D2 and item["role"] == "direct_function")
        requirement["role"] = "clock_proxy"
        assay = next(item for item in document["assays"] if item["kind"] == "direct_function_native_assay")
        assay["kind"] = "clock_proxy_native_assay"
        self.assert_blocked(document, "mandatory_native_role_missing")

    def test_frailty_missing_item_zeroing_and_black_box_score_fail(self):
        document = copy.deepcopy(self.human_document)
        observation = next(item for item in document["observations"] if item["frailty_item_results"])
        observation["frailty_item_results"][0].update(status="unknown", native_value=None)
        observation["frailty_evaluable_denominator"] = 2
        self.assert_blocked(document, "frailty_item_missingness_mismatch")
        document = copy.deepcopy(self.human_document)
        observation = next(item for item in document["observations"] if item["frailty_item_results"])
        observation["frailty_item_results"] = []
        observation["frailty_evaluable_denominator"] = 0
        self.assert_blocked(document, "frailty_item_missingness_mismatch")
        document = copy.deepcopy(self.human_document)
        observation = next(item for item in document["observations"] if item["frailty_item_results"])
        observation["frailty_missing_item_ids"] = [observation["frailty_item_results"][0]["item_id"]]
        self.assert_blocked(document, "frailty_item_missingness_mismatch")

    def test_challenge_factorial_and_acute_as_recovery_fail(self):
        document = copy.deepcopy(self.primary_animal_document)
        challenge = document["challenges"][0]
        challenge["treated_sham_arm_id"] = None
        for requirement in [item for item in document["requirements"] if item["domain"] == D3 and item["arm_id"] == "treated-sham"]:
            delete_primary_requirement(document, requirement)
        with self.assertRaisesRegex(ValueError, "arm/sham/challenge identity"):
            assess_longevity_aging_empirical_input(document)
        document = copy.deepcopy(self.primary_animal_document)
        observation = next(item for item in document["observations"] if item["domain"] == D3 and item["scheduled_time"] == 5)
        observation["phase"] = "acute"
        self.assert_blocked(document, "schedule_mismatch")
        document = copy.deepcopy(self.primary_animal_document)
        challenge = document["challenges"][0]
        challenge["recovery_times"] = [Decimal(5), Decimal(11)]
        challenge["final_recovery_horizon"] = Decimal(11)
        for requirement in document["requirements"]:
            if requirement["domain"] == D3:
                for entry in requirement["schedule"]:
                    if entry["time"] == 10:
                        entry["time"] = Decimal(11)
        for observation in document["observations"]:
            if observation["domain"] == D3 and observation["scheduled_time"] == 10:
                observation["scheduled_time"] = Decimal(11)
                observation["actual_time"] = Decimal(11)
        self.assert_blocked(document, "challenge_outside_declared_native_horizon")

    def test_human_observational_challenge_cannot_fabricate_recovery_design(self):
        document = copy.deepcopy(self.primary_animal_document)
        challenge = document["challenges"][0]
        challenge["design_class"] = "observational"
        issues = empirical._Issues()
        registries = {"model_class": "human", "arms": document["arms"], "independent_units": document["independent_units"], "maximum_primary_followup": Decimal(10)}
        empirical._challenge_issues(challenge, registries, issues)
        self.assertIn("human_observational_not_native_challenge_recovery", issues.codes)

    def test_pathology_selective_necropsy_multimorbidity_and_cause_erasure(self):
        document = copy.deepcopy(self.primary_animal_document)
        document["pathology_records"][0]["animal_review"]["selective_necropsy"] = True
        self.assert_blocked(document, "selective_or_unevaluable_necropsy")
        document = copy.deepcopy(self.primary_animal_document)
        document["pathology_records"][0]["native_ascertainment_denominator"] = 2
        self.assert_blocked(document, "native_ascertainment_or_joint_morbidity_gap")
        document = copy.deepcopy(self.primary_animal_document)
        document["terminal_dispositions"][0].update(terminal_category="death", death_kind="natural", censor_kind=None)
        self.assert_blocked(document, "unknown_cause_of_death")
        document = copy.deepcopy(self.primary_animal_document)
        document["pathology_records"][0]["organs"][0].update(status="unknown", finding=None, finding_class="unknown")
        self.assert_blocked(document, "unknown_or_missing_tissue")

    def test_protocol_organs_and_human_ascertainment_fail_closed(self):
        document = copy.deepcopy(self.primary_animal_document)
        document["pathology_protocol"]["multi_organ_safety_scope"] = False
        document["pathology_protocol"]["target_organ_kinds"].remove("liver")
        self.assert_blocked(document, "protocol_organ_coverage_mismatch")
        document = copy.deepcopy(self.human_document)
        document["pathology_records"][0]["human_review"]["clinical_tissue_ascertainment"] = False
        self.assert_blocked(document, "missing_human_ascertainment")
        document = copy.deepcopy(self.human_document)
        document["pathology_records"][0]["human_review"]["research_necropsy_fabricated"] = True
        with self.assertRaisesRegex(ValueError, "cannot fabricate research necropsy"):
            assess_longevity_aging_empirical_input(document)
        document = copy.deepcopy(self.human_document)
        document["independent_units"][0]["cage_id"] = "TEST-fabricated-animal-cage"
        with self.assertRaisesRegex(ValueError, "cannot acquire fabricated animal"):
            assess_longevity_aging_empirical_input(document)
        document = copy.deepcopy(self.human_document)
        next(item for item in document["requirements"] if item["domain"] == D4)["collection_mode"] = "terminal_necropsy"
        with self.assertRaisesRegex(ValueError, "human pathology requires"):
            assess_longevity_aging_empirical_input(document)
        document = copy.deepcopy(self.primary_animal_document)
        document["pathology_protocol"]["prespecified_disease_ids"] = []
        self.assert_blocked(document, "pathology_protocol_targets_or_window_missing")
        document = copy.deepcopy(self.primary_animal_document)
        document["pathology_protocol"]["late_life_window_start"] = Decimal(19)
        with self.assertRaisesRegex(ValueError, "window start cannot exceed"):
            assess_longevity_aging_empirical_input(document)
        document = copy.deepcopy(self.primary_animal_document)
        document["pathology_records"][0]["attained_age"] = Decimal(19)
        self.assert_blocked(document, "outside_declared_late_life_window")

    def test_withdrawal_mandatory_mirrors_and_single_dose_do_not_pass_by_exemption(self):
        roles = sorted(set().union(*(empirical.REQUIRED_ROLES[domain] for domain in (D1, D2, D3, D4))))
        for role in roles:
            with self.subTest(role=role):
                document = copy.deepcopy(self.animal_document)
                requirement = next(item for item in document["requirements"] if item["domain"] == D5 and item["role"] == role)
                requirement_id = requirement["requirement_id"]
                document["requirements"].remove(requirement)
                document["observations"] = [item for item in document["observations"] if item["requirement_id"] != requirement_id]
                document["evidence_ledger"][DOMAIN_LEDGER_KEYS[D5]]["required_requirement_ids"].remove(requirement_id)
                self.assertTrue(document["withdrawal_design"]["single_dose"])
                self.assert_blocked(document, "withdrawal_requirement_mirror_missing")
        document = copy.deepcopy(self.animal_document)
        document["pathology_records"] = [item for item in document["pathology_records"] if not (item["domain"] == D5 and item["scheduled_time"] == 12)]
        self.assert_blocked(document, "missing_pathology_record")
        document = copy.deepcopy(self.animal_document)
        document["risk_intervals"] = [item for item in document["risk_intervals"] if item["domain"] != D5]
        self.assert_blocked(document, "missing_full_risk_distribution")
        document = copy.deepcopy(self.animal_document)
        document["observations"] = [item for item in document["observations"] if item["domain"] != D5 or item["scheduled_time"] != 12]
        self.assert_blocked(document, "missing_required_observation")

    def test_withdrawal_washout_contradictions_and_late_harms(self):
        document = copy.deepcopy(self.animal_document)
        document["withdrawal_design"]["final_horizon"] = Decimal(11)
        self.assert_blocked(document, "withdrawal_washout_or_horizon_invalid")
        document = copy.deepcopy(self.animal_document)
        observation = next(item for item in document["observations"] if item["domain"] == D5)
        observation.update(nonresponse=True, rebound=True)
        self.assert_blocked(document, "contradictory_or_unknown_durability_state")
        document = copy.deepcopy(self.animal_document)
        document["withdrawal_design"]["ongoing_exposure_expression"] = "unknown"
        self.assert_blocked(document, "ongoing_exposure_expression_unknown")
        document = copy.deepcopy(self.animal_document)
        pathology = next(item for item in document["pathology_records"] if item["domain"] == D5)
        pathology["organs"][0].update(finding="TEST-ONLY measured increased late harm retained", finding_class="worse_or_increased_pathology")
        report = assess_longevity_aging_empirical_input(document)
        self.assertEqual("eligible_for_scoped_human_review", report["research_completeness"]["maximum_positive_claim"])
        harm_ids = [row.get("measured_late_harm_pathology_record_ids", []) for row in report["domain_summaries"][D5]["cohort_accounting"]]
        self.assertIn(pathology["pathology_id"], {item for group in harm_ids for item in group})

    def test_provenance_qc_unknown_null_bounds_and_observed_zero(self):
        document = copy.deepcopy(self.human_document)
        document["provenance"] = provenance("synthetic")
        self.assert_blocked(document, "nonmeasured_provenance")
        document = copy.deepcopy(self.human_document)
        document["qc_records"][0]["status"] = "failed"
        self.assert_blocked(document, "invalid_qc")
        document = copy.deepcopy(self.human_document)
        observation = next(item for item in document["observations"] if item["domain"] == D2)
        observation.update(status="unknown", status_reason="TEST-ONLY unknown remains unknown", native_value=None, detection_status="not_applicable")
        report = self.assert_blocked(document, "requirement_independent_completer_floor")
        self.assertIn(observation["observation_id"], report["domain_summaries"][D2]["unknown_missing_conflicting_observation_ids"])
        document = copy.deepcopy(self.human_document)
        observation = next(item for item in document["observations"] if item["domain"] == D2)
        observation.update(native_value=Decimal(0), detection_status="observed_zero")
        report = assess_longevity_aging_empirical_input(document)
        self.assertEqual("eligible_for_scoped_human_review", report["research_completeness"]["maximum_positive_claim"])
        self.assertIn(observation["observation_id"], report["domain_summaries"][D2]["negative_detection_observation_ids"])
        document = copy.deepcopy(self.human_document)
        observation = next(item for item in document["observations"] if item["domain"] == D2)
        observation.update(native_value=None, detection_status="below_lod", lod=Decimal(1))
        report = assess_longevity_aging_empirical_input(document)
        self.assertEqual("eligible_for_scoped_human_review", report["research_completeness"]["maximum_positive_claim"])
        self.assertIn(observation["observation_id"], report["domain_summaries"][D2]["bound_only_observation_ids"])

    def test_measured_mortality_pathology_and_worse_recovery_are_not_laundered(self):
        document = copy.deepcopy(self.human_document)
        disposition = document["terminal_dispositions"][0]
        unit_id = disposition["unit_id"]
        arm_id = next(item["arm_id"] for item in document["independent_units"] if item["unit_id"] == unit_id)
        disposition.update(terminal_category="death", death_kind="natural", censor_kind=None)
        risk = next(item for item in document["risk_intervals"] if item["arm_id"] == arm_id)
        risk["censor_unit_ids"].remove(unit_id)
        risk["death_unit_ids"].append(unit_id)
        pathology = next(item for item in document["pathology_records"] if item["unit_id"] == unit_id)
        pathology["cause"] = {
            "underlying": "TEST-ONLY underlying cause", "contributing": "TEST-ONLY contributing cause",
            "immediate": "TEST-ONLY immediate cause", "humane_endpoint_context": "TEST-ONLY not humane endpoint",
            "adjudication_status": "adjudicated",
        }
        pathology["human_review"]["independent_death_specialty_adjudication"] = True
        pathology["organs"][0].update(finding="TEST-ONLY measured increased pathology retained", finding_class="worse_or_increased_pathology")
        report = assess_longevity_aging_empirical_input(document)
        self.assertEqual("eligible_for_scoped_human_review", report["research_completeness"]["maximum_positive_claim"])
        self.assertFalse(report["readiness"]["clinical_safety_established"])
        pathology["human_review"]["independent_death_specialty_adjudication"] = False
        self.assert_blocked(document, "missing_independent_death_adjudication")
        document = copy.deepcopy(self.primary_animal_document)
        observation = next(item for item in document["observations"] if item["domain"] == D3 and item["scheduled_time"] == 10)
        observation["native_value"] = "TEST-ONLY measured worse final recovery retained"
        report = assess_longevity_aging_empirical_input(document)
        self.assertEqual("eligible_for_scoped_human_review", report["research_completeness"]["maximum_positive_claim"])
        self.assertIn(observation["observation_id"], report["domain_summaries"][D3]["negative_detection_observation_ids"])

    def test_component_controls_supplemental_references_and_paired_unit_conservation(self):
        for field, control in (("editor_used", "editor_null"), ("vector_used", "vector_only"), ("payload_used", "vehicle")):
            with self.subTest(field=field):
                document = copy.deepcopy(self.human_document)
                document["intervention"][field] = True
                with self.assertRaisesRegex(ValueError, "control scopes"):
                    assess_longevity_aging_empirical_input(document)
                document["research_scope"]["required_control_kinds"].append(control)
                self.assert_blocked(document, "missing_required_control_kind")
        comparator = next(item for item in document["arms"] if item["role"] == "comparator")
        comparator["control_kind"] = "young_reference"
        self.assert_blocked(document, "missing_within_stratum_control")
        document = copy.deepcopy(self.human_document)
        treated = next(item for item in document["arms"] if item["role"] == "treated")
        comparator = next(item for item in document["arms"] if item["role"] == "comparator")
        unit_id = treated["allocated_unit_ids"][0]
        comparator["enrolled_unit_ids"].append(unit_id)
        comparator["allocated_unit_ids"].append(unit_id)
        with self.assertRaisesRegex(ValueError, "contradicts the unit registry"):
            assess_longevity_aging_empirical_input(document)

    def test_not_applicable_rationale_cannot_hide_populated_observations(self):
        document = copy.deepcopy(self.human_document)
        document["research_scope"]["domain_applicability"]["D2"].update(applicable=False, arm_ids=[], stratum_ids=[])
        report = self.assert_blocked(document, "populated_domain_marked_not_applicable")
        self.assertIn("research_completeness.core_scope", report["research_completeness"]["blocking_gate_ids"])


def run_cli(arguments):
    stdout, stderr = io.StringIO(), io.StringIO()
    try:
        with redirect_stdout(stdout), redirect_stderr(stderr):
            result = main(arguments)
    except SystemExit as error:
        result = error.code
    return result, stdout.getvalue(), stderr.getvalue()


class LongevityAgingParserResourceCliTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.document = measured_document("human")
        cls.primary_document = primary_animal_document()
        cls.report = assess_longevity_aging_empirical_input(cls.document)
        cls.demo = load_longevity_aging_empirical_input(EXAMPLE_PATH)

    def test_loader_regular_file_utf8_duplicate_and_nonfinite_json(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            valid = root / "valid.json"
            valid.write_text('{"x": 1}', encoding="utf-8")
            self.assertEqual({"x": 1}, load_longevity_aging_empirical_input(valid))
            for name, content in (
                ("duplicate.json", '{"x": 1, "x": 2}'),
                ("nan.json", '{"x": NaN}'),
                ("infinity.json", '{"x": Infinity}'),
                ("malformed.json", '{"x":'),
            ):
                path = root / name
                path.write_text(content, encoding="utf-8")
                with self.subTest(name=name), self.assertRaises(ValueError):
                    load_longevity_aging_empirical_input(path)
            invalid = root / "invalid-utf8.json"
            invalid.write_bytes(b'{"x": "\xff"}')
            with self.assertRaisesRegex(ValueError, "UTF-8"):
                load_longevity_aging_empirical_input(invalid)
            with self.assertRaisesRegex(ValueError, "regular file"):
                load_longevity_aging_empirical_input(root)
            fifo = root / "input.fifo"
            os.mkfifo(fifo)
            with self.assertRaisesRegex(ValueError, "regular file"):
                load_longevity_aging_empirical_input(fifo)
            dangling = root / "dangling.json"
            dangling.symlink_to(root / "absent.json")
            with self.assertRaises(ValueError):
                load_longevity_aging_empirical_input(dangling)

    def test_input_bytes_exact_below_and_above_cap(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "bounded.json"
            path.write_text('{"x": 1}      ', encoding="utf-8")
            size = path.stat().st_size
            with mock.patch.object(empirical, "MAX_INPUT_BYTES", size):
                self.assertEqual({"x": 1}, load_longevity_aging_empirical_input(path))
            with mock.patch.object(empirical, "MAX_INPUT_BYTES", size - 1), self.assertRaisesRegex(ValueError, "exceeds"):
                load_longevity_aging_empirical_input(path)
            with mock.patch.object(empirical, "MAX_INPUT_BYTES", size + 1):
                self.assertEqual({"x": 1}, load_longevity_aging_empirical_input(path))

    def test_parser_deep_large_integer_and_decimal_caps(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            depth3 = root / "depth3.json"
            depth4 = root / "depth4.json"
            depth3.write_text("[[[0]]]", encoding="utf-8")
            depth4.write_text("[[[[0]]]]", encoding="utf-8")
            with mock.patch.object(empirical, "MAX_JSON_NESTING", 4):
                with self.assertRaisesRegex(ValueError, "JSON object"):
                    load_longevity_aging_empirical_input(depth3)
                with self.assertRaisesRegex(ValueError, "nesting exceeds"):
                    load_longevity_aging_empirical_input(depth4)
            nodes3 = root / "nodes3.json"
            nodes4 = root / "nodes4.json"
            nodes3.write_text("[1,2]", encoding="utf-8")
            nodes4.write_text("[1,2,3]", encoding="utf-8")
            with mock.patch.object(empirical, "MAX_JSON_NODES", 3):
                with self.assertRaisesRegex(ValueError, "JSON object"):
                    load_longevity_aging_empirical_input(nodes3)
                with self.assertRaisesRegex(ValueError, "nodes"):
                    load_longevity_aging_empirical_input(nodes4)
            integer = root / "integer.json"
            integer.write_text('{"x": 1234}', encoding="utf-8")
            with mock.patch.object(empirical, "MAX_JSON_INTEGER_DIGITS", 3), self.assertRaisesRegex(ValueError, "integer exceeds"):
                load_longevity_aging_empirical_input(integer)
            decimal = root / "decimal.json"
            decimal.write_text('{"x": 0.1234}', encoding="utf-8")
            with mock.patch.object(empirical, "MAX_DECIMAL_DIGITS", 3), self.assertRaises(ValueError):
                load_longevity_aging_empirical_input(decimal)
            exact = root / "exact.json"
            exact.write_text('{"x": 0.1000000000000000000000000000001}', encoding="utf-8")
            loaded = load_longevity_aging_empirical_input(exact)
            self.assertEqual(Decimal("0.1000000000000000000000000000001"), loaded["x"])

    def test_strict_schema_duplicate_and_orphan_ids(self):
        document = copy.deepcopy(self.document)
        document["unexpected"] = True
        with self.assertRaisesRegex(ValueError, "unknown field"):
            assess_longevity_aging_empirical_input(document)
        document = copy.deepcopy(self.document)
        document["independent_units"].append(copy.deepcopy(document["independent_units"][0]))
        with self.assertRaisesRegex(ValueError, "duplicate unit_id"):
            assess_longevity_aging_empirical_input(document)
        document = copy.deepcopy(self.document)
        document["observations"][0]["requirement_id"] = "TEST-orphan-requirement"
        with self.assertRaisesRegex(ValueError, "orphan requirement"):
            assess_longevity_aging_empirical_input(document)
        document = copy.deepcopy(self.document)
        document["observations"][0]["direct_empirical"] = 1
        with self.assertRaisesRegex(ValueError, "must be a boolean"):
            assess_longevity_aging_empirical_input(document)

    def test_registry_schedule_observation_and_qc_caps_exact_and_above(self):
        for field, exact in (
            ("MAX_UNITS", len(self.document["independent_units"])),
            ("MAX_OBSERVATIONS", len(self.document["observations"])),
            ("MAX_QC_RECORDS", len(self.document["qc_records"])),
            ("MAX_SCHEDULE_ASSESSMENTS", 3),
        ):
            with self.subTest(field=field, cap="exact"), mock.patch.object(empirical, field, exact):
                assess_longevity_aging_empirical_input(self.document)
            with self.subTest(field=field, cap="above"), mock.patch.object(empirical, field, exact - 1), self.assertRaises(ValueError):
                assess_longevity_aging_empirical_input(self.document)

    def test_work_precharge_and_bounded_gaps(self):
        for field in ("MAX_CANDIDATE_SCOPES", "MAX_REQUIRED_COMBINATIONS", "MAX_GRAPH_WORK"):
            with self.subTest(field=field), mock.patch.object(empirical, field, 0), self.assertRaises(ValueError):
                assess_longevity_aging_empirical_input(self.document)
        with mock.patch.object(empirical, "MAX_BLOCKING_REASONS", 0), self.assertRaisesRegex(ValueError, "blocking reasons"):
            assess_longevity_aging_empirical_input(self.demo)
        document = copy.deepcopy(self.document)
        document["observations"].pop()
        with mock.patch.object(empirical, "MAX_GAPS_RETAINED", 0):
            report = assess_longevity_aging_empirical_input(document)
        self.assertGreater(report["domain_summaries"][D2]["gap_count"], 0)
        self.assertEqual([], report["domain_summaries"][D2]["gaps"])
        self.assertTrue(report["domain_summaries"][D2]["gaps_truncated"])

    def test_iterative_canonical_depth_and_output_cap(self):
        nested = [[0]]
        with mock.patch.object(empirical, "MAX_JSON_NESTING", 3):
            self.assertEqual(b"[[0]]", empirical._canonical_json(nested))
            with self.assertRaisesRegex(ValueError, "nesting exceeds"):
                empirical._canonical_json([[[0]]])
        writer = empirical._CanonicalWriter(5)
        with self.assertRaisesRegex(ValueError, "serialized bytes"):
            writer.write(b"123456")
        self.assertEqual(5, len(writer.buffer))
        with mock.patch.object(empirical, "MAX_OUTPUT_BYTES", 100):
            report = assess_longevity_aging_empirical_input(self.document)
            with self.assertRaisesRegex(ValueError, "serialized bytes"):
                encode_longevity_aging_empirical(report)

    def test_forged_counts_gates_claims_and_resource_mirrors_are_rejected(self):
        mutations = (
            ("research_completeness", "maximum_positive_claim", "none"),
            ("allocation_conservation", None, []),
            ("observation_assessments", None, []),
            ("resource_usage", None, {}),
            ("evidence_gates", None, {}),
        )
        for field, nested, value in mutations:
            with self.subTest(field=field):
                forged = copy.deepcopy(self.report)
                if nested is None:
                    forged[field] = value
                else:
                    forged[field][nested] = value
                with self.assertRaises(ValueError):
                    encode_longevity_aging_empirical(forged)

    def test_offline_socket_assessment_and_cli(self):
        with mock.patch.object(socket.socket, "connect", side_effect=AssertionError("network access attempted")):
            assess_longevity_aging_empirical_input(self.demo)
            code, _stdout, _stderr = run_cli(["assess-longevity-aging-evidence", "--dataset", str(EXAMPLE_PATH)])
            self.assertEqual(0, code)

    def test_cli_stdout_file_identity_exclusive_no_clobber_and_malformed_input(self):
        expected = encode_longevity_aging_empirical(assess_longevity_aging_empirical_input(self.demo))
        code, stdout, _stderr = run_cli(["assess-longevity-aging-evidence", "--dataset", str(EXAMPLE_PATH)])
        self.assertEqual(0, code)
        self.assertEqual(expected, stdout.encode("utf-8"))
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            output = root / "report.json"
            code, stdout, _stderr = run_cli(["assess-longevity-aging-evidence", "--dataset", str(EXAMPLE_PATH), "--out", str(output)])
            self.assertEqual(0, code)
            self.assertEqual(expected, output.read_bytes())
            self.assertEqual(expected, stdout.encode("utf-8"))
            original = b"existing-output-preserved"
            output.write_bytes(original)
            code, _stdout, _stderr = run_cli(["assess-longevity-aging-evidence", "--dataset", str(EXAMPLE_PATH), "--out", str(output)])
            self.assertEqual(2, code)
            self.assertEqual(original, output.read_bytes())
            malformed = root / "malformed.json"
            malformed.write_text("{", encoding="utf-8")
            code, stdout, _stderr = run_cli(["assess-longevity-aging-evidence", "--dataset", str(malformed)])
            self.assertEqual(2, code)
            self.assertEqual("", stdout)

    def test_cli_dangling_symlink_race_and_encoding_failure_preserve_outputs(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            dangling = root / "dangling-report.json"
            dangling.symlink_to(root / "absent-target.json")
            code, _stdout, _stderr = run_cli(["assess-longevity-aging-evidence", "--dataset", str(EXAMPLE_PATH), "--out", str(dangling)])
            self.assertEqual(2, code)
            self.assertTrue(dangling.is_symlink())
            output = root / "race.json"
            original_writer = cli_module._write_exclusive
            def racing_writer(path, payload):
                Path(path).write_bytes(b"racing-existing-output")
                return original_writer(path, payload)
            with mock.patch.object(cli_module, "_write_exclusive", side_effect=racing_writer):
                code, _stdout, _stderr = run_cli(["assess-longevity-aging-evidence", "--dataset", str(EXAMPLE_PATH), "--out", str(output)])
            self.assertEqual(2, code)
            self.assertEqual(b"racing-existing-output", output.read_bytes())
            absent = root / "not-created.json"
            with mock.patch.object(cli_module, "encode_longevity_aging_empirical", side_effect=ValueError("encoding failed")):
                code, _stdout, _stderr = run_cli(["assess-longevity-aging-evidence", "--dataset", str(EXAMPLE_PATH), "--out", str(absent)])
            self.assertEqual(2, code)
            self.assertFalse(absent.exists())


class Wave25IndependentAuditRemediationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.animal_document = measured_document("animal")
        cls.human_document = measured_document("human")
        cls.primary_document = primary_animal_document()

    def assert_blocked(self, document, code):
        report = assess_longevity_aging_empirical_input(document)
        self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])
        codes = {code for gate in report["evidence_gates"].values() for code in gate["blocking_codes"]}
        self.assertIn(code, codes)
        return report

    def test_allocation_is_exact_and_bidirectional(self):
        document = copy.deepcopy(self.human_document)
        arm = next(item for item in document["arms"] if item["arm_id"] == "comparator-challenge")
        arm["allocated_unit_ids"].pop()
        with self.assertRaisesRegex(ValueError, "allocated-unit ownership|allocated_unit_ids must exactly equal"):
            assess_longevity_aging_empirical_input(document)
        document = copy.deepcopy(self.human_document)
        treated = next(item for item in document["arms"] if item["role"] == "treated")
        comparator = next(item for item in document["arms"] if item["role"] == "comparator")
        unit_id = treated["allocated_unit_ids"][0]
        comparator["enrolled_unit_ids"].append(unit_id)
        comparator["allocated_unit_ids"].append(unit_id)
        with self.assertRaises(ValueError):
            assess_longevity_aging_empirical_input(document)

    def test_chronology_and_structured_disease_onset(self):
        document = copy.deepcopy(self.human_document)
        disposition = document["terminal_dispositions"][0]
        disposition.update(event_age=Decimal(19), last_known_alive_age=Decimal(19))
        record = next(item for item in document["pathology_records"] if item["unit_id"] == disposition["unit_id"])
        record["attained_age"] = Decimal(19)
        document["pathology_protocol"]["late_life_window_end"] = Decimal(19)
        for organ in record["organs"]:
            organ["onset_detection_age"] = Decimal(19)
        self.assert_blocked(document, "event_age_time_reconciliation")
        document = copy.deepcopy(self.human_document)
        document["pathology_protocol"]["late_life_window_end"] = Decimal(19)
        document["pathology_records"][0]["organs"][0]["onset_detection_age"] = Decimal(19)
        self.assert_blocked(document, "organ_detection_after_attained_age")
        document = copy.deepcopy(self.human_document)
        disease = document["pathology_records"][0]["disease_findings"][0]
        disease.update(status="measured_present", finding="TEST-ONLY positive disease", onset_detection_age=None)
        self.assert_blocked(document, "positive_disease_onset_missing")
        document = copy.deepcopy(self.human_document)
        document["pathology_records"][0]["disease_findings"].pop()
        self.assert_blocked(document, "prespecified_disease_coverage_mismatch")
        document = copy.deepcopy(self.human_document)
        disease = document["pathology_records"][0]["disease_findings"][0]
        disease.update(status="measured_present", finding="TEST-ONLY measured disease onset retained", onset_detection_age=Decimal(17))
        report = assess_longevity_aging_empirical_input(document)
        self.assertEqual("eligible_for_scoped_human_review", report["research_completeness"]["maximum_positive_claim"])
        self.assertFalse(any(report["readiness"].values()))

    def test_multi_batch_and_cross_arm_independence_graphs(self):
        document = copy.deepcopy(self.human_document)
        unit_arm = {item["unit_id"]: item["arm_id"] for item in document["independent_units"]}
        for observation in document["observations"]:
            arm_id = unit_arm[observation["unit_id"]]
            observation["assay_batch_ids"] = [f"TEST-{arm_id}-batch-1", f"TEST-{arm_id}-batch-2"]
        self.assert_blocked(document, "assay_batch_arm_aliasing")
        document = copy.deepcopy(self.primary_document)
        for unit in document["independent_units"]:
            line = unit["unit_id"].rsplit("-", 1)[-1]
            unit["cage_id"] = f"TEST-cross-arm-cage-{line}"
        self.assert_blocked(document, "cross_arm_shared_independence_component")
        document = copy.deepcopy(self.primary_document)
        for record in document["pathology_records"]:
            arm_id = record["arm_id"]
            record["necropsy_batch_ids"] = [f"TEST-{arm_id}-necropsy-1", f"TEST-{arm_id}-necropsy-2"]
        self.assert_blocked(document, "necropsy_batch_arm_aliasing")

    def test_na_assay_qc_mirror_and_challenge_identity_conflicts(self):
        document = copy.deepcopy(self.primary_document)
        document["research_scope"]["domain_applicability"]["D3"].update(
            applicable=False, arm_ids=[], stratum_ids=[], challenge_ids=[], durable_domain_codes=[],
        )
        document["requirements"] = [item for item in document["requirements"] if item["domain"] != D3]
        document["observations"] = [item for item in document["observations"] if item["domain"] != D3]
        entry = document["evidence_ledger"][DOMAIN_LEDGER_KEYS[D3]]
        entry.update(
            status="not_assessed", treated_arm_ids=[], comparator_arm_ids=[], required_requirement_ids=[],
            requirements_prespecified=False, declared_common_completer_unit_ids=[],
        )
        self.assert_blocked(document, "populated_domain_marked_not_applicable")
        document["challenges"] = []
        with self.assertRaisesRegex(ValueError, "undeclared challenge/sham"):
            assess_longevity_aging_empirical_input(document)
        document = copy.deepcopy(self.human_document)
        for unit in document["independent_units"]:
            unit["challenge_id"] = "TEST-UNDECLARED-HUMAN-SHAM"
            unit["challenge_condition"] = "sham"
        for record in document["pathology_records"]:
            record["challenge_id"] = "TEST-UNDECLARED-HUMAN-SHAM"
        with self.assertRaisesRegex(ValueError, "undeclared challenge/sham"):
            assess_longevity_aging_empirical_input(document)
        document = copy.deepcopy(self.animal_document)
        document["research_scope"]["domain_applicability"]["D5"].update(
            applicable=False, arm_ids=[], stratum_ids=[], challenge_ids=[], durable_domain_codes=[],
        )
        document["withdrawal_design"] = None
        document["pathology_protocol"]["late_life_window_end"] = Decimal(18)
        for disposition in document["terminal_dispositions"]:
            disposition.update(event_time=Decimal(10), last_known_alive_time=Decimal(10), event_age=Decimal(18), last_known_alive_age=Decimal(18))
        for record in document["pathology_records"]:
            if record["domain"] == D4:
                record["attained_age"] = Decimal(18)
                for organ in record["organs"]:
                    organ["onset_detection_age"] = Decimal(18)
        for registry in ("requirements", "observations", "pathology_records", "risk_intervals"):
            document[registry] = [item for item in document[registry] if item["domain"] != D5]
        entry = document["evidence_ledger"][DOMAIN_LEDGER_KEYS[D5]]
        entry.update(
            status="not_assessed", treated_arm_ids=[], comparator_arm_ids=[], required_requirement_ids=[],
            requirements_prespecified=False, declared_common_completer_unit_ids=[],
        )
        self.assert_blocked(document, "populated_domain_marked_not_applicable")

    def test_unknown_censor_and_each_requirement_prespecification(self):
        document = copy.deepcopy(self.human_document)
        document["terminal_dispositions"][0]["censor_kind"] = "unknown"
        self.assert_blocked(document, "unknown_censor_classification")
        document = copy.deepcopy(self.human_document)
        next(item for item in document["requirements"] if item["domain"] == D2)["prespecified"] = False
        self.assert_blocked(document, "requirement_not_prespecified")
        document = copy.deepcopy(self.animal_document)
        primary = next(item for item in document["requirements"] if item["domain"] == D2)
        mirror = next(item for item in document["requirements"] if item["mirrors_requirement_id"] == primary["requirement_id"])
        primary["prespecified"] = False
        mirror["prespecified"] = False
        self.assert_blocked(document, "requirement_not_prespecified")
        document = copy.deepcopy(self.animal_document)
        primary = next(item for item in document["requirements"] if item["domain"] == D2)
        mirror = next(item for item in document["requirements"] if item["mirrors_requirement_id"] == primary["requirement_id"])
        mirror["prespecified"] = False
        with self.assertRaisesRegex(ValueError, "prespecified"):
            assess_longevity_aging_empirical_input(document)

    def test_exact_decimal_arithmetic_is_precision_and_trap_independent(self):
        with localcontext() as context:
            context.prec = 120
            shifted_entry = Decimal("8.123456789012345678901234567890123456789")
            delta = shifted_entry - Decimal(8)
            document = copy.deepcopy(self.animal_document)
            document["strata"][0]["start_age"] = shifted_entry
            document["pathology_protocol"]["late_life_window_start"] += delta
            document["pathology_protocol"]["late_life_window_end"] += delta
            for unit in document["independent_units"]:
                unit["entry_age"] = shifted_entry
            for disposition in document["terminal_dispositions"]:
                disposition["event_age"] += delta
                disposition["last_known_alive_age"] += delta
            for record in document["pathology_records"]:
                record["attained_age"] += delta
                for organ in record["organs"]:
                    organ["onset_detection_age"] += delta
        outputs = []
        for precision in (5, 90):
            with localcontext() as context:
                context.prec = precision
                context.traps[Inexact] = True
                context.traps[Rounded] = True
                report = assess_longevity_aging_empirical_input(document)
                self.assertEqual("eligible_for_scoped_human_review", report["research_completeness"]["maximum_positive_claim"])
                outputs.append(encode_longevity_aging_empirical(report))
        self.assertEqual(outputs[0], outputs[1])

    def test_invalid_report_is_hash_seed_deterministic_across_processes(self):
        probe = """
import copy, hashlib
from baseevidence import longevity_aging_empirical as empirical
from tests.test_longevity_aging_empirical import measured_document
document = copy.deepcopy(measured_document('human'))
document['risk_intervals'][0]['censor_unit_ids'] = []
report = empirical.assess_longevity_aging_empirical_input(document)
print(hashlib.sha256(empirical.encode_longevity_aging_empirical(report)).hexdigest())
"""
        outputs = []
        for seed in ("1", "777"):
            environment = os.environ.copy()
            environment.update(PYTHONPATH="src:.", PYTHONHASHSEED=seed)
            outputs.append(subprocess.check_output([sys.executable, "-B", "-c", probe], cwd=REPO_ROOT, env=environment, text=True).strip())
        self.assertEqual(outputs[0], outputs[1])

    def test_indexes_linear_work_and_zero_caps_precede_risk_iteration(self):
        with (
            mock.patch.object(empirical, "_build_indexes", wraps=empirical._build_indexes) as build_indexes,
            mock.patch.object(empirical, "_observation_issues", wraps=empirical._observation_issues) as evaluate_observation,
            mock.patch.object(empirical, "_pathology_record_issues", wraps=empirical._pathology_record_issues) as evaluate_pathology,
        ):
            report = assess_longevity_aging_empirical_input(self.human_document)
        self.assertEqual(1, build_indexes.call_count)
        self.assertEqual(len(self.human_document["observations"]), evaluate_observation.call_count)
        self.assertEqual(len(self.human_document["pathology_records"]), evaluate_pathology.call_count)
        expected_index_work = sum(len(self.human_document[name]) for name in (
            "arms", "independent_units", "terminal_dispositions", "requirements", "assays", "qc_records",
            "observations", "pathology_records", "risk_intervals",
        ))
        self.assertEqual(expected_index_work, report["resource_usage"]["index_work"]["used"])
        with mock.patch.object(empirical, "MAX_GRAPH_WORK", 0), mock.patch.object(empirical, "_risk_issues", wraps=empirical._risk_issues) as risk:
            with self.assertRaisesRegex(ValueError, "pre-index"):
                assess_longevity_aging_empirical_input(self.human_document)
            self.assertEqual(0, risk.call_count)

        class GuardedList:
            def __init__(self, values):
                self.values = values
                self.iterated = False
            def __len__(self):
                return len(self.values)
            def __iter__(self):
                self.iterated = True
                return iter(self.values)
            def sort(self, **kwargs):
                self.iterated = True
                self.values.sort(**kwargs)

        guarded = []
        original_build_indexes = empirical._build_indexes
        def guard_risk_indexes(registries, budget):
            indexes = original_build_indexes(registries, budget)
            for key, records in list(indexes["risk_by_scope"].items()):
                replacement = GuardedList(records)
                guarded.append(replacement)
                indexes["risk_by_scope"][key] = replacement
            return indexes

        with mock.patch.object(empirical, "MAX_REQUIRED_COMBINATIONS", 0), mock.patch.object(empirical, "_build_indexes", side_effect=guard_risk_indexes):
            with self.assertRaisesRegex(ValueError, "required observation work"):
                assess_longevity_aging_empirical_input(self.human_document)
        self.assertTrue(guarded)
        self.assertFalse(any(item.iterated for item in guarded))


class Wave25ReauditRemediationTests(unittest.TestCase):
    def assert_blocked(self, document, code):
        report = assess_longevity_aging_empirical_input(document)
        self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])
        codes = {code for gate in report["evidence_gates"].values() for code in gate["blocking_codes"]}
        self.assertIn(code, codes)
        return report

    def test_two_disjoint_multi_organism_components_per_arm_are_arm_aliased(self):
        document = measured_document("human", units_per_arm=4)
        self.assertEqual("eligible_for_scoped_human_review", assess_longevity_aging_empirical_input(document)["research_completeness"]["maximum_positive_claim"])
        unit_arm = {item["unit_id"]: item["arm_id"] for item in document["independent_units"]}
        for observation in document["observations"]:
            line = observation["unit_id"].rsplit("-", 1)[-1]
            cluster = "1" if line in ("A", "B") else "2"
            observation["assay_batch_ids"] = [f"TEST-{unit_arm[observation['unit_id']]}-shared-batch-component-{cluster}"]
        self.assert_blocked(document, "assay_batch_arm_aliasing")
        document = primary_animal_document(units_per_arm=4)
        for record in document["pathology_records"]:
            cluster = "1" if record["unit_id"].rsplit("-", 1)[-1] in ("A", "B") else "2"
            record["necropsy_batch_ids"] = [f"TEST-{record['arm_id']}-shared-necropsy-component-{cluster}"]
        self.assert_blocked(document, "necropsy_batch_arm_aliasing")
        document = measured_document("human", units_per_arm=4)
        for observation in document["observations"]:
            unit_id = observation["unit_id"]
            arm_id = next(item["arm_id"] for item in document["independent_units"] if item["unit_id"] == unit_id)
            if arm_id == "comparator-challenge":
                cluster = "1" if unit_id.rsplit("-", 1)[-1] in ("A", "B") else "2"
                observation["assay_batch_ids"] = [f"TEST-comparator-shared-component-{cluster}"]
        self.assert_blocked(document, "assay_batch_arm_aliasing")
        document = primary_animal_document(units_per_arm=4)
        self.assertEqual("eligible_for_scoped_human_review", assess_longevity_aging_empirical_input(document)["research_completeness"]["maximum_positive_claim"])
        for record in document["pathology_records"]:
            if record["arm_id"] == "comparator-challenge":
                cluster = "1" if record["unit_id"].rsplit("-", 1)[-1] in ("A", "B") else "2"
                record["necropsy_batch_ids"] = [f"TEST-comparator-shared-necropsy-{cluster}"]
        self.assert_blocked(document, "necropsy_batch_arm_aliasing")

    def test_precessation_death_is_explicit_d5_origin_outcome(self):
        document = measured_document("animal", units_per_arm=3)
        unit_id = document["terminal_dispositions"][0]["unit_id"]
        arm_id = next(item["arm_id"] for item in document["independent_units"] if item["unit_id"] == unit_id)
        configure_terminal(document, unit_id, 5)
        report = assess_longevity_aging_empirical_input(document)
        self.assertEqual("eligible_for_scoped_human_review", report["research_completeness"]["maximum_positive_claim"])
        row = next(item for item in report["domain_summaries"][D5]["cohort_accounting"] if item["arm_id"] == arm_id and item["challenge_id"] is None)
        self.assertIn(unit_id, row["death_unit_ids"])
        risk_rows = row["risk_interval_accounting"]
        self.assertIn(unit_id, risk_rows[0]["phase_origin_outcome_unit_ids"])
        pathology_rows = [item for item in row["pathology_accounting"] if item["unit_id"] == unit_id]
        self.assertEqual(["competing_death", "competing_death"], [item["status"] for item in pathology_rows])
        self.assertTrue(all(item["record_complete"] for item in pathology_rows))
        self.assertFalse(any(report["readiness"].values()))

    def test_post_primary_prescheduled_sacrifice_has_matching_d5_mirrors(self):
        document = measured_document("animal", units_per_arm=3)
        unit_id = document["terminal_dispositions"][0]["unit_id"]
        arm_id = next(item["arm_id"] for item in document["independent_units"] if item["unit_id"] == unit_id)
        configure_terminal(document, unit_id, 11, sacrifice=True)
        report = assess_longevity_aging_empirical_input(document)
        self.assertEqual("eligible_for_scoped_human_review", report["research_completeness"]["maximum_positive_claim"])
        primary_row = next(item for item in report["domain_summaries"][D1]["cohort_accounting"] if item["arm_id"] == arm_id)
        self.assertIn(unit_id, primary_row["risk_interval_accounting"][0]["primary_boundary_censor_before_later_outcome_unit_ids"])
        withdrawal_row = next(item for item in report["domain_summaries"][D5]["cohort_accounting"] if item["arm_id"] == arm_id and item["challenge_id"] is None)
        self.assertIn(unit_id, withdrawal_row["censor_unit_ids"])
        pathology_rows = [item for item in withdrawal_row["pathology_accounting"] if item["unit_id"] == unit_id]
        self.assertEqual(["measured", "competing_destructive_sampling"], [item["status"] for item in pathology_rows])
        self.assertTrue(all(item["record_complete"] for item in pathology_rows))
        self.assertFalse(any(report["readiness"].values()))


class Wave25ReleaseCandidateAuditTests(unittest.TestCase):
    def test_attained_age_lower_bound_and_allowed_earlier_onset(self):
        # Exact independent human reproduction: attained 18 is below declared [19, 20].
        document = measured_document("human")
        document["pathology_protocol"].update(
            late_life_window_start=Decimal(19), late_life_window_end=Decimal(20),
        )
        report = assess_longevity_aging_empirical_input(document)
        self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])
        self.assertNotEqual("measured_complete_for_research_evidence", report["evidence_gates"][D4]["evidence_status"])
        self.assertIn("outside_declared_late_life_window", report["evidence_gates"][D4]["blocking_codes"])
        self.assertEqual("not_applicable", report["evidence_gates"][D5]["evidence_status"])

        # D5 mirrors also reject attained ages below the declared lower bound.
        document = measured_document("animal")
        document["pathology_protocol"].update(
            late_life_window_start=Decimal(21), late_life_window_end=Decimal(21),
        )
        report = assess_longevity_aging_empirical_input(document)
        self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])
        for domain in (D4, D5):
            self.assertNotEqual("measured_complete_for_research_evidence", report["evidence_gates"][domain]["evidence_status"])
            self.assertIn("outside_declared_late_life_window", report["evidence_gates"][domain]["blocking_codes"])

        # In-window attained-age collection at the inclusive lower bound retains earlier onset.
        document = measured_document("human")
        document["pathology_protocol"].update(
            late_life_window_start=Decimal(18), late_life_window_end=Decimal(19),
        )
        record = document["pathology_records"][0]
        for organ in record["organs"]:
            organ["onset_detection_age"] = Decimal(17)
        disease = record["disease_findings"][0]
        disease.update(
            status="measured_present", finding="TEST-ONLY earlier onset retained by later in-window ascertainment",
            onset_detection_age=Decimal(17),
        )
        report = assess_longevity_aging_empirical_input(document)
        self.assertEqual("eligible_for_scoped_human_review", report["research_completeness"]["maximum_positive_claim"])
        self.assertFalse(any(report["readiness"].values()))


if __name__ == "__main__":
    unittest.main()
