import copy
import importlib
import io
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from decimal import Decimal, Inexact, Rounded, localcontext
from pathlib import Path
from unittest import mock

from baseevidence import cli as cli_module
from baseevidence import regenerative_repair_empirical as empirical
from baseevidence.cli import main
from baseevidence.regenerative_repair_empirical import (
    D1,
    D2,
    D3,
    D4,
    D5,
    D6,
    D7,
    DOMAIN_LEDGER_KEYS,
    EMPIRICAL_DOMAINS,
    INPUT_SCHEMA_ID,
    SCHEMA_ID,
    assess_regenerative_repair_empirical_input,
    encode_regenerative_repair_empirical,
    load_regenerative_repair_empirical_input,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
_CLI_WIRING_MOD = sys.modules.get("test_cli_wiring") or importlib.import_module("tests.test_cli_wiring")
NativeOutputPublicationRegressionMixin = _CLI_WIRING_MOD.NativeOutputPublicationRegressionMixin

EXAMPLE_PATH = REPO_ROOT / "examples" / "regenerative_repair_empirical_demo.json"


def provenance(kind="measured"):
    return {
        "record_kind": kind,
        "source_description": f"TEST-ONLY wholly invented declared {kind} provenance; no biological record exists.",
        "source_locator": f"TEST-ONLY://invented/regenerative-repair/{kind}",
    }


def reverse_arrays(value):
    if isinstance(value, dict):
        return {key: reverse_arrays(value[key]) for key in reversed(list(value))}
    if isinstance(value, list):
        return [reverse_arrays(item) for item in reversed(value)]
    return value


def schedule(times, phase):
    return [{"time": Decimal(time), "phase": phase} for time in times]


def measured_document(model_class="human", design_class=None):
    """Wholly invented TEST-ONLY complete fixture; measured labels are not biology."""
    animal = model_class == "animal"
    if not animal and model_class != "human":
        raise ValueError(model_class)
    design_class = design_class or ("animal_in_vivo" if animal else "human_interventional")
    species = f"TEST-ONLY-invented-{model_class}-species"
    stratum_id = f"TEST-{model_class}-stratum"
    arm_specs = [
        ("injured_control", "injured_control", "matched_injured"),
        ("native_reference", "native_reference", "native_uninjured"),
        ("treated", "treated", None),
    ]
    arm_ids = [item[0] for item in arm_specs]
    wounded_arm_ids = ["injured_control", "treated"]
    final_primary = Decimal(3)
    withdrawal_times = [Decimal(4), Decimal(5)]
    document = {
        "schema_id": INPUT_SCHEMA_ID,
        "dataset_id": f"TEST-ONLY-DECLARED-MEASURED-{model_class}-UNVERIFIED",
        "scope_id": f"TEST-ONLY-{model_class}-native-regenerative-repair-scope",
        "model_class": model_class, "design_class": design_class,
        "species_id": species, "taxonomic_class": f"TEST-ONLY-{model_class}-taxonomic-class",
        "target_scope": {
            "target_tissue": "cutaneous", "target_region": "forearm", "in_vivo": True,
            "description": "TEST-ONLY native v1 cutaneous in-vivo wound repair/regeneration; noncutaneous targets are outside scope.",
        },
        "intervention": {
            "intervention_id": "TEST-intervention", "formulation_id": "TEST-repair-formulation",
            "graft_or_flap_present": False, "implant_present": False, "implant_state": "absent", "implant_id": None,
            "description": "TEST-ONLY wholly invented intervention; no biological experiment exists.",
        },
        "time_unit": "TEST-native-weeks", "maximum_primary_followup": final_primary,
        "research_scope": {
            "description": "TEST-ONLY exact native in-vivo scope; independent organism/site accounting only.",
            "domain_applicability": {}, "schedules": {},
            "vascular_neural_subscopes": {
                "vascular": {"applicable": True, "rationale": "TEST-ONLY host vascular continuity/perfusion/oxygen endpoints declared."},
                "neural": {"applicable": True, "response_kinds": ["sensory", "autonomic", "motor"], "rationale": "TEST-ONLY neural continuity/reinnervation and declared sensory/autonomic/motor relevance."},
            },
            "mechanical_endpoint_scope": {
                endpoint: {"applicable": True, "rationale": f"TEST-ONLY prospectively declared {endpoint}; each has its own direct native reference."}
                for endpoint in sorted(empirical.MECHANICAL_ENDPOINT_KINDS)
            },
            "barrier_function_scope": {
                role: {"applicable": True, "rationale": f"TEST-ONLY prospectively typed {role}; architecture or TEER cannot substitute for transport."}
                for role in sorted(empirical.BARRIER_FUNCTION_ROLES)
            },
            "adverse_outcome_scope": {
                outcome: {"applicable": outcome not in ("graft_loss", "graft_revision"), "rationale": f"TEST-ONLY {'prospective non-graft N/A' if outcome in ('graft_loss', 'graft_revision') else 'independent full-denominator ascertainment'} for {outcome}."}
                for outcome in sorted(empirical.ADVERSE_OUTCOMES)
            },
            "rationale": "TEST-ONLY treated/matched injured/native roles remain exact; two components are never power.",
        },
        "provenance": provenance(),
        "design_reporting": {
            "sample_size_rationale_status": "declared_complete", "sample_size_rationale": "TEST-ONLY two organisms/components are a completeness floor, explicitly not power or efficacy sizing.",
            "allocation_selection_reporting_status": "declared_complete", "allocation_selection_reporting": "TEST-ONLY parent allocation, disjoint organisms, reciprocal pairing where declared, and prespecified terminal selection are reported.",
            "stage_blinding_knowledge": {
                stage: {"reporting_status": "declared_complete", "knowledge_reporting": f"TEST-ONLY {stage}-stage blinding knowledge and assessor masking are separately reported; ARRIVE/WRAHPS not certified."}
                for stage in ("allocation", "injury", "assay", "pathology", "mechanics", "clinical", "durability")
            },
            "allocation_independent_counts": {}, "provenance": provenance(),
        },
        "strata": [], "arms": [], "assignment_components": [], "organisms": [],
        "wound_sites": [], "organism_dispositions": [], "wound_dispositions": [],
        "withdrawal_design": {
            "actual_final_administration_time": Decimal(1), "administration_withdrawal_time": final_primary,
            "withdrawal_event_id": "TEST-explicit-withdrawal-event", "administration_cessation_status": "closed",
            "temporary_support_used": True, "temporary_support_removal_time": final_primary, "persistent_implant": False,
            "post_withdrawal_times": withdrawal_times, "post_withdrawal_elapsed_times": [Decimal(1), Decimal(2)],
            "final_horizon": Decimal(5), "control_scope_ids": ["injured_control"],
            "temporary_supports": [{
                "support_id": "TEST-temporary-dressing-support", "support_kind": "TEST-removable-dressing", "implant_id": None,
                "removal_or_completion_time": final_primary, "persistent": False, "provenance": provenance(),
                "rationale": "TEST-ONLY independent support removal at the unassisted durability origin.",
            }],
            "persistent_support_durability": None, "implant_removal_event": None, "provenance": provenance(),
            "rationale": "TEST-ONLY actual administration/support cessation; persistent implants would not be erased.",
        },
        "reinjury_design": None, "requirements": [], "assays": [], "qc_records": [], "observations": [],
        "adverse_records": [], "evidence_ledger": {},
        "limitations": "TEST-ONLY wholly invented measured-looking fixture; no real organism, wound, assay, pathology, clinical record, or biological evidence exists.",
    }
    for code, domain in empirical.DOMAIN_CODES.items():
        applicable = True
        scopes = wounded_arm_ids if code in ("D1", "D2", "D3", "D4", "D6") else arm_ids
        document["research_scope"]["domain_applicability"][code] = {
            "applicable": applicable, "rationale": f"TEST-ONLY {code} exact native scope; no proxy or transfer claim.",
            "arm_ids": scopes, "stratum_ids": [stratum_id],
            "mirrored_domain_codes": ["D1", "D2", "D3", "D4", "D5", "D6"] if code == "D7" else [],
        }
        if code != "D7":
            document["research_scope"]["schedules"][code] = {}
    document["strata"] = [{
        "stratum_id": stratum_id, "species_id": species, "taxonomic_class": document["taxonomic_class"],
        "strain_or_model": "TEST-exact-strain-model", "sex": "TEST-exact-sex",
        "developmental_stage_or_age": "TEST-exact-developmental-stage-age", "comorbidity": "TEST-exact-comorbidity",
        "injury_type": "TEST-exact-injury-type", "injury_depth": "TEST-exact-injury-depth", "injury_size": "TEST-exact-injury-size",
        "anatomical_site": "forearm", "regenerative_stage": "TEST-exact-regenerative-stage",
        "follow_up_context": "TEST-exact-follow-up-context", "provenance": provenance(),
        "description": "TEST-ONLY exact species/class/strain/sex/stage/comorbidity/injury/site/stage/follow-up stratum.",
    }]
    for arm_id, role, control in arm_specs:
        document["arms"].append({
            "arm_id": arm_id, "role": role, "control_kind": control, "design_mode": "parallel_independent",
            "enrolled_organism_ids": [], "allocated_organism_ids": [], "provenance": provenance(),
            "description": "TEST-ONLY disjoint parallel organism allocation; paired designs count an organism once.",
        })
    units_by_arm = {arm_id: [] for arm_id in arm_ids}
    longitudinal_ids = set()
    primary_terminal_ids = set()
    later_terminal_ids = set()
    for arm_id, role, _control in arm_specs:
        arm = next(item for item in document["arms"] if item["arm_id"] == arm_id)
        cohort_plan = []
        if animal:
            if role != "native_reference":
                cohort_plan.append(("longitudinal", None, 2))
            for terminal_time in (3, 4, 5):
                cohort_plan.append(("terminal_mechanics", terminal_time, 2))
        else:
            cohort_plan.append(("longitudinal", None, 2))
        for cohort_kind, terminal_time, count in cohort_plan:
            for index in range(count):
                label = f"{cohort_kind}-{terminal_time}-{index}"
                organism_id = f"TEST-organism-{arm_id}-{label}"
                site_id = f"TEST-site-{arm_id}-{label}"
                assignment_id = f"TEST-assignment-{organism_id}"
                injury_id = f"TEST-injury-{organism_id}"
                native = role == "native_reference"
                document["assignment_components"].extend([
                    {"component_id": assignment_id, "arm_id": arm_id, "stratum_id": stratum_id, "component_kind": "assignment", "provenance": provenance(), "description": "TEST-ONLY actual independent assignment component."},
                    {"component_id": injury_id, "arm_id": arm_id, "stratum_id": stratum_id, "component_kind": "native_reference" if native else "injury_process", "provenance": provenance(), "description": "TEST-ONLY actual injury/native-reference process component."},
                ])
                document["organisms"].append({
                    "organism_id": organism_id, "stratum_id": stratum_id, "arm_id": arm_id, "cohort_kind": cohort_kind,
                    "assignment_component_id": assignment_id, "injury_component_id": injury_id,
                    "exposure_allocation_class": "animal_research_allocation" if animal else "native_uninjured_reference" if native else "observed_injured_clinical_comparator" if design_class == "human_observational" and role == "injured_control" else "observed_clinical_exposure" if design_class == "human_observational" else "researcher_assigned_injured_control" if role == "injured_control" else "researcher_assigned_intervention",
                    "design_record_id": f"TEST-design-record-{organism_id}",
                    "terminal_selection_time": Decimal(0) if cohort_kind == "terminal_mechanics" else None,
                    "terminal_selection_rule": "TEST-ONLY prespecified independent terminal selection at parent allocation." if cohort_kind == "terminal_mechanics" else None,
                    "parent_allocation_id": arm_id, "selected_for_terminal_cohort": cohort_kind == "terminal_mechanics",
                    "nonselected_reason": None if cohort_kind == "terminal_mechanics" else "TEST-ONLY not selected for destructive terminal sampling; retained in longitudinal accounting.",
                    "cage_id": f"TEST-cage-{organism_id}" if animal else None,
                    "litter_id": f"TEST-litter-{organism_id}" if animal else None,
                    "housing_id": f"TEST-housing-{organism_id}" if animal else None,
                    "operator_id": f"TEST-operator-{organism_id}",
                    "injury_run_id": None if native else f"TEST-injury-run-{organism_id}" if animal else None,
                    "enrolled": True, "allocated": True, "treated": role == "treated", "randomized": not animal,
                    "sham_procedure": False, "research_biopsy": False, "necropsy": False,
                    "provenance": provenance(), "description": "TEST-ONLY one independent organism; nested wound/site records never add n.",
                })
                arm["enrolled_organism_ids"].append(organism_id)
                arm["allocated_organism_ids"].append(organism_id)
                units_by_arm[arm_id].append(organism_id)
                if cohort_kind == "longitudinal":
                    longitudinal_ids.add(organism_id)
                elif terminal_time == 3:
                    primary_terminal_ids.add(organism_id)
                else:
                    later_terminal_ids.add(organism_id)
                document["wound_sites"].append({
                    "site_id": site_id, "organism_id": organism_id, "stratum_id": stratum_id, "arm_id": arm_id,
                    "site_role": role, "anatomical_site": "forearm",
                    "injury_type": "none" if native else "TEST-exact-injury-type",
                    "injury_depth": "none" if native else "TEST-exact-injury-depth",
                    "injury_size": "none" if native else "TEST-exact-injury-size",
                    "injury_run_id": None if native else f"TEST-injury-run-{organism_id}" if animal else None,
                    "pair_id": None, "paired_site_id": None,
                    "geography": {
                        "spatial_targets": ["uninjured_reference"] if native else ["original_wound_center", "contracted_wound_edge", "hairless_scar_band", "native_margin"],
                        "original_wound_boundary_id": f"TEST-original-boundary-{site_id}", "current_wound_boundary_id": f"TEST-current-boundary-{site_id}", "final_wound_boundary_id": f"TEST-final-boundary-{site_id}",
                    },
                    "provenance": provenance(),
                    "description": "TEST-ONLY native/uninjured reference or exact injured site; native reference is not an injured control.",
                })
                category = "completed" if cohort_kind == "longitudinal" else "destructive_sampling"
                event = Decimal(5) if cohort_kind == "longitudinal" else Decimal(terminal_time)
                disposition = {
                    "category": category, "event_time": event, "terminal_prescheduled": cohort_kind == "terminal_mechanics",
                    "reason": "TEST-ONLY prespecified terminal cohort; replacements receive new IDs." if cohort_kind == "terminal_mechanics" else None,
                    "provenance": provenance(), "description": "TEST-ONLY authoritative organism/site disposition; terminal cohorts never become later survivors.",
                }
                document["organism_dispositions"].append({"organism_id": organism_id, **disposition})
                document["wound_dispositions"].append({"site_id": site_id, **disposition})
    primary_schedule = {
        D1: [Decimal(0), Decimal(1), Decimal(2), Decimal(3)],
        D2: [Decimal(0), Decimal(3)], D3: [Decimal(3)], D4: [Decimal(3)], D5: [Decimal(3)], D6: [Decimal(3)],
    }
    primary_phase = {D1: ["baseline", "post_injury_confirmation", "longitudinal", "final"], D2: ["baseline", "final"], D3: ["final"], D4: ["final"], D5: ["final"], D6: ["final"]}
    for domain in (D1, D2, D3, D4, D5, D6):
        code = next(code for code, value in empirical.DOMAIN_CODES.items() if value == domain)
        for role in sorted(empirical.REQUIRED_ROLES[domain]):
            phases = primary_phase[domain]
            if domain == D1:
                role_schedule = [{"time": time, "phase": phase} for time, phase in zip(primary_schedule[domain], phases, strict=True)]
            elif domain == D5 and role not in empirical.BARRIER_FUNCTION_ROLES:
                role_schedule = [{"time": Decimal(3), "phase": "terminal_primary" if animal else "final"}]
            elif domain == D5 and role in empirical.BARRIER_FUNCTION_ROLES:
                role_schedule = [{"time": Decimal(0), "phase": "baseline"}, {"time": Decimal(3), "phase": "final"}]
            else:
                role_schedule = [{"time": time, "phase": phase} for time, phase in zip(primary_schedule[domain], phases, strict=True)]
            document["research_scope"]["schedules"][code][role] = role_schedule
    source_observations = {}
    source_adverse = {}
    source_assays = {}
    source_qc = {}
    primary_requirements = []

    def collection_for(domain, role, cohort_kind):
        if role == "adverse_outcome_surveillance":
            return "veterinary_clinical_surveillance" if animal else "clinical_surveillance"
        if cohort_kind == "terminal_mechanics":
            return "terminal_mechanics"
        if not animal:
            return "clinical_function" if domain == D5 else "clinical_longitudinal"
        return "in_vivo_longitudinal"

    def add_requirement(domain, role, arm_id, source=None, mechanical_endpoint_kind=None):
        requirement_id = f"TEST-{'mirror' if source else 'req'}-{len(document['requirements']):05d}"
        assay_id = f"TEST-assay-{len(document['assays']):05d}"
        if source is None:
            code = next(code for code, value in empirical.DOMAIN_CODES.items() if value == domain)
            cohort_kind = "all_allocated" if domain == D6 else "terminal_mechanics" if animal and domain == D5 and role not in empirical.BARRIER_FUNCTION_ROLES else "longitudinal"
            requirement = {
                "requirement_id": requirement_id, "domain": domain, "role": role, "arm_id": arm_id, "stratum_id": stratum_id,
                "cohort_kind": cohort_kind, "native_unit": "TEST-native-unit", "collection_mode": collection_for(domain, role, cohort_kind),
                "mechanical_endpoint_kind": mechanical_endpoint_kind if role == "native_mechanical_reference" else empirical.MECHANICAL_ENDPOINT_BY_ROLE.get(role, "none"),
                "schedule": copy.deepcopy(document["research_scope"]["schedules"][code][role]), "prespecified": True,
                "human_chronic_closure_definition": not animal and role == "epithelial_coverage_and_actual_closure",
                "mirrors_requirement_id": None, "challenge_kind": "primary", "withdrawal_event_id": None, "persistent_phase_id": None, "provenance": provenance(),
                "description": "TEST-ONLY direct native role; no marker/image/construct or another domain can substitute.",
            }
            source_requirement = None
        else:
            source_requirement = source
            requirement = copy.deepcopy(source)
            requirement.update(
                requirement_id=requirement_id, domain=D7, schedule=schedule(withdrawal_times, "post_withdrawal"),
                mirrors_requirement_id=source["requirement_id"], challenge_kind="durability",
                withdrawal_event_id="TEST-explicit-withdrawal-event", persistent_phase_id=None,
            )
        document["requirements"].append(requirement)
        assay = {
            "assay_id": assay_id, "domain": domain, "kind": f"{role}_native_assay", "quantitative": True,
            "species_id": species, "matrix_appropriate": True,
            **empirical._expected_assay_endpoint(requirement, model_class),
            "provenance": provenance(), "direct_empirical": True,
            "direct_measurement": True, "mirrors_assay_id": source_assays[source["requirement_id"]]["assay_id"] if source else None,
            "description": "TEST-ONLY direct native assay with independent measured QC.",
        }
        document["assays"].append(assay)
        if source is None:
            source_assays[requirement_id] = assay
            primary_requirements.append(requirement)
        components = set(empirical.QC_PROFILE_COMPONENTS[assay["qc_profile"]])
        if source is not None:
            components |= empirical.QC_PROFILE_COMPONENTS[source_assays[source["requirement_id"]]["qc_profile"]] | empirical.QC_BY_DOMAIN[D7]
        for component in sorted(components):
            qc_id = f"TEST-qc-{len(document['qc_records']):06d}"
            mirror_qc = None
            if source is not None and component not in empirical.QC_BY_DOMAIN[D7]:
                mirror_qc = source_qc[(source_assays[source["requirement_id"]]["assay_id"], component)]
            qc = {
                "qc_id": qc_id, "assay_id": assay_id, "component": component, "status": "passed", "provenance": provenance(),
                "direct_empirical": True, "direct_measurement": True, "mirrors_qc_id": mirror_qc,
                "description": "TEST-ONLY direct measured passing QC; provenance remains unverified.",
            }
            document["qc_records"].append(qc)
            source_qc[(assay_id, component)] = qc_id
        organism_ids = units_by_arm[arm_id]
        for organism_id in organism_ids:
            organism = next(item for item in document["organisms"] if item["organism_id"] == organism_id)
            disposition = next(item for item in document["organism_dispositions"] if item["organism_id"] == organism_id)
            if requirement["cohort_kind"] == "all_allocated":
                include = True
            elif requirement["cohort_kind"] == "longitudinal":
                include = organism["cohort_kind"] == "longitudinal"
            else:
                include = organism["cohort_kind"] == "terminal_mechanics" and disposition["event_time"] in [entry["time"] for entry in requirement["schedule"]]
            if not include:
                continue
            site_id = next(item["site_id"] for item in document["wound_sites"] if item["organism_id"] == organism_id)
            times = [disposition["event_time"]] if requirement["cohort_kind"] == "terminal_mechanics" and domain == D7 else [entry["time"] for entry in requirement["schedule"]]
            for time in times:
                phase = next(entry["phase"] for entry in requirement["schedule"] if entry["time"] == time)
                expected_flags = empirical._expected_flags(requirement, source_requirement, model_class)
                if role == "epithelial_coverage_and_actual_closure":
                    if phase == "post_injury_confirmation":
                        expected_flags.add("confirmed_open_post_injury")
                    elif phase in ("longitudinal", "final", "post_withdrawal", "reinjury"):
                        expected_flags.add("actual_epithelial_closure")
                        if not animal:
                            expected_flags.update({"closure_confirmation", "no_drainage", "no_dressing"})
                flags = {field: field in expected_flags for field in sorted(empirical.FLAG_FIELDS)}
                batches = {field: [f"TEST-{field}-{len(document['observations']) + len(document['adverse_records'])}"] for field in empirical.BATCH_FIELDS}
                if source is not None:
                    if role == "adverse_outcome_surveillance":
                        mirrored_record = next(item for item in document["adverse_records"] if item["adverse_id"] == source_adverse[(source["requirement_id"], site_id)])
                        batches = {field: copy.deepcopy(mirrored_record[field]) for field in empirical.BATCH_FIELDS}
                    elif (source["requirement_id"], site_id) in source_observations:
                        mirrored_record = next(item for item in document["observations"] if item["observation_id"] == source_observations[(source["requirement_id"], site_id)])
                        batches = {field: copy.deepcopy(mirrored_record[field]) for field in empirical.BATCH_FIELDS}
                if role == "adverse_outcome_surveillance":
                    adverse_id = f"TEST-adverse-{len(document['adverse_records']):06d}"
                    competing = domain == D7 and disposition["event_time"] < time
                    status = "competing_destructive_sampling" if competing else "measured"
                    outcomes = [{
                        "outcome": outcome, "status": "not_assessed" if competing else "measured_absent",
                        "finding": None if competing else "TEST-ONLY direct full-denominator measured absence; not a safety claim.",
                    } for outcome in sorted(empirical.ADVERSE_OUTCOMES) if document["research_scope"]["adverse_outcome_scope"][outcome]["applicable"]]
                    record = {
                        "adverse_id": adverse_id, "domain": domain, "requirement_id": requirement_id, "assay_id": assay_id,
                        "organism_id": organism_id, "site_id": site_id, "scheduled_time": time, "actual_time": time,
                        "status": status, "status_reason": "TEST-ONLY explicit post-terminal competing ascertainment." if competing else None,
                        "native_ascertainment_denominator": None if competing else 1,
                        "record_timing": "scheduled", "durability_status": "primary" if source is None else "unassisted_post_support_durability",
                        "withdrawal_event_id": None if source is None else "TEST-explicit-withdrawal-event", "persistent_phase_id": None,
                        "persistent_support_present": False, "persistent_support_ids": [], "collection_mode": requirement["collection_mode"],
                        "animal_review": {"blinded": True, "qualified": True, "site_specific": True, "early_death_retained": True} if animal else None,
                        "human_review": None if animal else {"standardized_clinical_surveillance": True, "clinically_obtained_tissue_only": True, "research_biopsy_or_necropsy_fabricated": False},
                        "outcomes": outcomes, "provenance": provenance(), "direct_empirical": True, "direct_measurement": True,
                        **batches, "mirrors_adverse_id": source_adverse[(source["requirement_id"], site_id)] if source else None,
                        "description": "TEST-ONLY independent full-denominator adverse ascertainment; unknown is never absence.",
                    }
                    document["adverse_records"].append(record)
                    if source is None:
                        source_adverse[(requirement_id, site_id)] = adverse_id
                else:
                    observation_id = f"TEST-observation-{len(document['observations']):06d}"
                    not_assessed_later_cohort = domain == D5 and source is None and organism["cohort_kind"] == "terminal_mechanics" and disposition["event_time"] > time
                    record = {
                        "observation_id": observation_id, "domain": domain, "requirement_id": requirement_id, "assay_id": assay_id,
                        "organism_id": organism_id, "site_id": site_id, "scheduled_time": time, "actual_time": time, "phase": phase,
                        "status": "not_assessed" if not_assessed_later_cohort else "measured",
                        "status_reason": "TEST-ONLY later prespecified terminal cohort has no fabricated primary mechanical result." if not_assessed_later_cohort else None,
                        "detection_status": "not_applicable" if not_assessed_later_cohort else "positive", "provenance": provenance(),
                        "direct_empirical": True, "direct_measurement": True, "native_value": None if not_assessed_later_cohort else Decimal(1),
                        "native_unit": "TEST-native-unit", "lod": None, "loq": None, "flags": flags,
                        "technical_artifact_kind": "none", "technical_artifact_count": 0, **batches,
                        "nonresponse": False, "rebound": False, "recurrence": False, "graft_loss": False, "loss_to_follow_up": False,
                        "durability_status": "primary" if source is None else "unassisted_post_support_durability",
                        "withdrawal_event_id": None if source is None else "TEST-explicit-withdrawal-event", "persistent_phase_id": None,
                        "persistent_support_present": False, "persistent_support_ids": [],
                        "mirrors_observation_id": source_observations.get((source["requirement_id"], site_id)) if source else None,
                        "description": "TEST-ONLY measured-looking native record; no benefit, safety, efficacy, or readiness inference.",
                    }
                    document["observations"].append(record)
                    if source is None:
                        source_observations[(requirement_id, site_id)] = observation_id

    for domain in (D1, D2, D3, D4, D5, D6):
        for arm_id in wounded_arm_ids if domain != D5 else arm_ids:
            for role in sorted(empirical.REQUIRED_ROLES[domain]):
                if role == "native_mechanical_reference" and arm_id != "native_reference" or role != "native_mechanical_reference" and arm_id == "native_reference":
                    continue
                if role == "native_mechanical_reference":
                    for endpoint in sorted(empirical.MECHANICAL_ENDPOINT_KINDS):
                        add_requirement(domain, role, arm_id, mechanical_endpoint_kind=endpoint)
                else:
                    add_requirement(domain, role, arm_id)
    for source in list(primary_requirements):
        add_requirement(D7, source["role"], source["arm_id"], source=source)
    for domain in EMPIRICAL_DOMAINS:
        requirements = [item["requirement_id"] for item in document["requirements"] if item["domain"] == domain]
        treated_scope = ["treated"]
        comparator_scope = ["injured_control"]
        native_scope = ["native_reference"] if domain in (D5, D7) else []
        scopes = wounded_arm_ids if domain in (D1, D2, D3, D4, D6) else arm_ids
        if domain in (D1, D2, D3, D4):
            completers = sorted(organism_id for organism_id in longitudinal_ids if next(item for item in document["organisms"] if item["organism_id"] == organism_id)["arm_id"] != "native_reference")
        elif domain == D5:
            completers = sorted(longitudinal_ids if not animal else longitudinal_ids | primary_terminal_ids)
        elif domain == D6:
            completers = sorted(organism_id for organism_id in units_by_arm["treated"] + units_by_arm["injured_control"])
        else:
            completers = sorted(longitudinal_ids if not animal else longitudinal_ids | later_terminal_ids)
        document["evidence_ledger"][DOMAIN_LEDGER_KEYS[domain]] = {
            "status": "sufficient_for_research_evidence", "provenance": provenance(),
            "design": {"mode": "parallel_independent", "description": "TEST-ONLY disjoint parallel organisms; any paired design must remain explicit and count once."},
            "treated_arm_ids": treated_scope, "comparator_arm_ids": comparator_scope, "native_reference_arm_ids": native_scope,
            "required_requirement_ids": requirements, "requirements_prespecified": True,
            "declared_common_completer_organism_ids": completers,
            "limitations": "TEST-ONLY record completeness only; no biological, clinical, safety, efficacy, durability, or readiness conclusion.",
        }
    for code, scope in document["research_scope"]["domain_applicability"].items():
        scoped_organisms = {
            organism_id for organism_id in units_by_arm["treated"] + units_by_arm["injured_control"] + units_by_arm["native_reference"]
            if next(item for item in document["organisms"] if item["organism_id"] == organism_id)["arm_id"] in scope["arm_ids"]
        }
        document["design_reporting"]["allocation_independent_counts"][code] = {
            "independent_organism_n": len(scoped_organisms), "independent_component_n": len(scoped_organisms),
            "nested_site_n": sum(1 for item in document["wound_sites"] if item["organism_id"] in scoped_organisms),
            "rationale": f"TEST-ONLY {code} exact-scope independent organism/component and nested-site inventory; not power.",
        }
    return document


def paired_human_document():
    """TEST-ONLY two paired organisms, each with treated and injured-control sites."""
    document = measured_document("human")
    paired_arm_id = "paired_treated_injured_control"
    treated_long = [
        item["organism_id"] for item in document["organisms"]
        if item["arm_id"] == "treated" and item["cohort_kind"] == "longitudinal"
    ]
    removed_organisms = {
        item["organism_id"] for item in document["organisms"]
        if item["arm_id"] == "injured_control" or item["arm_id"] == "treated" and item["organism_id"] not in treated_long
    }
    removed_sites = {item["site_id"] for item in document["wound_sites"] if item["organism_id"] in removed_organisms}
    treated_sites = {item["site_id"]: item for item in document["wound_sites"] if item["organism_id"] in treated_long}
    document["arms"] = [item for item in document["arms"] if item["arm_id"] == "native_reference"]
    treated_arm = {
        "arm_id": paired_arm_id, "role": "paired_treated_injured_control", "control_kind": "paired_injured",
        "design_mode": "paired_within_organism", "enrolled_organism_ids": sorted(treated_long),
        "allocated_organism_ids": sorted(treated_long), "provenance": provenance(),
        "description": "TEST-ONLY explicit within-organism paired treated/contralateral injured controls; organism n is two, not four wounds.",
    }
    document["arms"].append(treated_arm)
    for organism in document["organisms"]:
        if organism["organism_id"] in treated_long:
            organism["arm_id"] = paired_arm_id
            organism["parent_allocation_id"] = paired_arm_id
    document["organisms"] = [item for item in document["organisms"] if item["organism_id"] not in removed_organisms]
    for component in document["assignment_components"]:
        if component["arm_id"] == "treated" and component["component_id"].endswith(tuple(treated_long)):
            component["arm_id"] = paired_arm_id
    document["assignment_components"] = [
        item for item in document["assignment_components"]
        if item["arm_id"] != "injured_control" and not (item["arm_id"] == "treated" and not item["component_id"].endswith(tuple(treated_long)))
    ]
    for component in document["assignment_components"]:
        if component["arm_id"] == "treated":
            component["arm_id"] = paired_arm_id
    document["organism_dispositions"] = [item for item in document["organism_dispositions"] if item["organism_id"] not in removed_organisms]
    document["wound_dispositions"] = [item for item in document["wound_dispositions"] if item["site_id"] not in removed_sites]
    document["wound_sites"] = [item for item in document["wound_sites"] if item["site_id"] not in removed_sites]
    new_site_map = {}
    for site in list(document["wound_sites"]):
        if site["site_id"] not in treated_sites:
            continue
        organism_id = site["organism_id"]
        new_site_id = f"TEST-paired-injured-{organism_id}"
        new_site = copy.deepcopy(site)
        new_site.update(site_id=new_site_id, arm_id=paired_arm_id, site_role="injured_control", pair_id=f"TEST-pair-{organism_id}", paired_site_id=site["site_id"])
        site.update(arm_id=paired_arm_id, pair_id=f"TEST-pair-{organism_id}", paired_site_id=new_site_id)
        document["wound_sites"].append(new_site)
        disposition = next(item for item in document["wound_dispositions"] if item["site_id"] == site["site_id"])
        document["wound_dispositions"].append({"site_id": new_site_id, **{key: copy.deepcopy(value) for key, value in disposition.items() if key != "site_id"}})
        new_site_map[site["site_id"]] = new_site_id
    retained_requirements = []
    for requirement in document["requirements"]:
        if requirement["arm_id"] == "injured_control":
            continue
        if requirement["arm_id"] == "treated":
            requirement["arm_id"] = paired_arm_id
        retained_requirements.append(requirement)
    document["requirements"] = retained_requirements
    required_assay_ids = {
        record["assay_id"] for registry in ("observations", "adverse_records") for record in document[registry]
        if record["requirement_id"] in {item["requirement_id"] for item in document["requirements"]}
    }
    document["assays"] = [item for item in document["assays"] if item["assay_id"] in required_assay_ids]
    document["qc_records"] = [item for item in document["qc_records"] if item["assay_id"] in required_assay_ids]
    document["observations"] = [item for item in document["observations"] if item["organism_id"] not in removed_organisms]
    document["adverse_records"] = [item for item in document["adverse_records"] if item["organism_id"] not in removed_organisms]
    for registry, id_field, mirror_field in (("observations", "observation_id", "mirrors_observation_id"), ("adverse_records", "adverse_id", "mirrors_adverse_id")):
        primary_new_ids = {}
        additions = []
        for record in list(document[registry]):
            if record["site_id"] not in new_site_map:
                continue
            if record["domain"] == D7:
                continue
            new_record = copy.deepcopy(record)
            new_id = f"TEST-paired-{id_field}-{len(primary_new_ids)}-{len(additions)}"
            new_record[id_field] = new_id
            new_record["site_id"] = new_site_map[record["site_id"]]
            for field in empirical.BATCH_FIELDS:
                new_record[field] = [f"TEST-paired-{field}-{new_id}"]
            primary_new_ids[record[id_field]] = new_id
            additions.append(new_record)
        document[registry].extend(additions)
        additions = []
        for record in list(document[registry]):
            if record["site_id"] not in new_site_map or record["domain"] != D7:
                continue
            new_record = copy.deepcopy(record)
            new_record[id_field] = f"TEST-paired-{registry}-d7-{len(additions)}"
            new_record["site_id"] = new_site_map[record["site_id"]]
            new_record[mirror_field] = primary_new_ids[record[mirror_field]]
            for field in empirical.BATCH_FIELDS:
                source = next(item for item in document[registry] if item[id_field] == new_record[mirror_field])
                new_record[field] = copy.deepcopy(source[field])
            additions.append(new_record)
        document[registry].extend(additions)
    for code, scope in document["research_scope"]["domain_applicability"].items():
        scope["arm_ids"] = sorted({paired_arm_id if arm_id in ("treated", "injured_control") else arm_id for arm_id in scope["arm_ids"]})
    document["withdrawal_design"]["control_scope_ids"] = [paired_arm_id]
    for domain in EMPIRICAL_DOMAINS:
        entry = document["evidence_ledger"][DOMAIN_LEDGER_KEYS[domain]]
        entry["design"]["mode"] = "paired_within_organism"
        entry["treated_arm_ids"] = [paired_arm_id]
        entry["comparator_arm_ids"] = [paired_arm_id]
        entry["required_requirement_ids"] = [item["requirement_id"] for item in document["requirements"] if item["domain"] == domain]
        completers = set(treated_long)
        if domain in (D5, D7):
            completers.update(item["organism_id"] for item in document["organisms"] if item["arm_id"] == "native_reference")
        entry["declared_common_completer_organism_ids"] = sorted(completers)
    for code, scope in document["research_scope"]["domain_applicability"].items():
        scoped_organisms = {item["organism_id"] for item in document["organisms"] if item["arm_id"] in scope["arm_ids"]}
        document["design_reporting"]["allocation_independent_counts"][code] = {
            "independent_organism_n": len(scoped_organisms), "independent_component_n": len(scoped_organisms),
            "nested_site_n": sum(1 for item in document["wound_sites"] if item["organism_id"] in scoped_organisms),
            "rationale": f"TEST-ONLY {code} paired independent-organism/component and nested-site inventory; paired wounds do not add n.",
        }
    return document


def encoded(document):
    return empirical._canonical_json(document) + b"\n"


class RegenerativeRepairEmpiricalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.human_document = measured_document("human")
        cls.animal_document = measured_document("animal")
        cls.human_report = assess_regenerative_repair_empirical_input(cls.human_document)
        cls.animal_report = assess_regenerative_repair_empirical_input(cls.animal_document)

    def assert_blocked(self, document, code):
        report = assess_regenerative_repair_empirical_input(document)
        self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])
        codes = {code for gate in report["evidence_gates"].values() for code in gate["blocking_codes"]}
        self.assertIn(code, codes)
        return report

    def test_public_identity_and_complete_animal_human_branches(self):
        self.assertEqual(SCHEMA_ID, self.animal_report["schema_id"])
        self.assertEqual(empirical.ANALYSIS_KIND, self.animal_report["analysis_kind"])
        self.assertEqual("regenerative_repair_empirical", self.animal_report["scope_key"])
        for report in (self.human_report, self.animal_report):
            self.assertEqual("measured_complete_for_research_evidence", report["research_completeness"]["evidence_status"])
            self.assertEqual("eligible_for_scoped_human_review", report["research_completeness"]["maximum_positive_claim"])
        self.assertFalse(any(report["readiness"].values()))
        self.assertTrue(all(not item["claim_supported"] for item in report["nonclaims"]))
        self.assertEqual(encoded(report), encode_regenerative_repair_empirical(report))

    def test_reaudit_nongraft_flag_and_graft_flap_state_consistency(self):
        document = copy.deepcopy(self.human_document)
        observation = next(item for item in document["observations"] if item["domain"] == D7)
        observation["graft_loss"] = True
        report = self.assert_blocked(document, "populated_subscope_marked_not_applicable")
        self.assertIn(observation["observation_id"], report["domain_summaries"][D7]["durability_state_observation_ids"]["graft_loss"])
        document = copy.deepcopy(self.human_document)
        document["design_class"] = "human_observational"
        for organism in document["organisms"]:
            organism["randomized"] = False
            organism["exposure_allocation_class"] = "native_uninjured_reference" if organism["arm_id"] == "native_reference" else "observed_injured_clinical_comparator" if organism["arm_id"] == "injured_control" else "observed_clinical_exposure"
        observation = next(item for item in document["observations"] if item["domain"] == D7)
        observation["graft_loss"] = True
        self.assert_blocked(document, "populated_subscope_marked_not_applicable")
        document = enable_graft_scope(copy.deepcopy(self.human_document))
        observation = next(item for item in document["observations"] if item["domain"] == D7)
        observation["graft_loss"] = True
        report = assess_regenerative_repair_empirical_input(document)
        self.assertEqual("measured_complete_for_research_evidence", report["research_completeness"]["evidence_status"])
        self.assertIn(observation["observation_id"], report["domain_summaries"][D7]["durability_state_observation_ids"]["graft_loss"])
        self.assertFalse(any(report["readiness"].values()))

    def test_reaudit_persistent_phase_omission_mismatch_and_nonclosed_support(self):
        document = add_persistent_durability(copy.deepcopy(self.human_document))
        remove_d7_challenge(document, "durability")
        persistent_report = assess_regenerative_repair_empirical_input(document)
        self.assertNotIn("persistent_durability_mirror_mismatch", persistent_report["evidence_gates"][D7]["blocking_codes"])
        self.assertTrue(all(item["empirical_status"] == "measured_eligible" for item in persistent_report["observation_assessments"] if item["observation_id"].startswith("TEST-persistent-observation")))
        observation = next(item for item in document["observations"] if item["persistent_phase_id"] == "TEST-persistent-phase")
        observation["persistent_phase_id"] = None
        report = self.assert_blocked(document, "unresolved_persistent_support_episode")
        self.assertIn(observation["observation_id"], report["domain_summaries"][D7]["unresolved_persistent_support_episode_observation_ids"])
        self.assertIn("TEST-persistent-implant-support", next(item for item in report["observations"] if item["observation_id"] == observation["observation_id"])["persistent_support_ids"])
        document = add_persistent_durability(copy.deepcopy(self.human_document))
        remove_d7_challenge(document, "durability")
        observation = next(item for item in document["observations"] if item["persistent_phase_id"] == "TEST-persistent-phase")
        observation["persistent_support_ids"] = ["TEST-mismatched-support"]
        self.assert_blocked(document, "persistent_support_identity_mismatch")
        document = add_persistent_durability(copy.deepcopy(self.human_document))
        remove_d7_challenge(document, "durability")
        support = next(item for item in document["withdrawal_design"]["temporary_supports"] if item["support_id"] == "TEST-persistent-implant-support")
        support.update(persistent=False, removal_or_completion_time=None)
        document["withdrawal_design"]["persistent_implant"] = False
        document["withdrawal_design"]["temporary_support_removal_time"] = Decimal(3)
        with self.assertRaisesRegex(ValueError, "present/persistent implant requires"):
            assess_regenerative_repair_empirical_input(document)

    def test_reaudit_unassisted_requires_closed_administration_and_no_carryover(self):
        document = copy.deepcopy(self.human_document)
        document["withdrawal_design"]["administration_cessation_status"] = "ongoing"
        self.assert_blocked(document, "unassisted_withdrawal_not_closed")
        document = add_persistent_durability(copy.deepcopy(self.human_document))
        report = self.assert_blocked(document, "unassisted_support_not_closed")
        self.assertIsNone(report["durability_origins"]["unassisted_post_support_durability"])
        document = copy.deepcopy(self.human_document)
        support = document["withdrawal_design"]["temporary_supports"][0]
        support["removal_or_completion_time"] = None
        document["withdrawal_design"]["temporary_support_removal_time"] = None
        self.assert_blocked(document, "unassisted_support_not_closed")
        report = assess_regenerative_repair_empirical_input(copy.deepcopy(self.human_document))
        self.assertEqual("measured_complete_for_research_evidence", report["research_completeness"]["evidence_status"])

    def test_reaudit_nonmechanical_references_and_applicable_mechanical_missing_reference(self):
        for model_class in ("human", "animal"):
            with self.subTest(model_class=model_class):
                document = make_nonmechanical_document(measured_document(model_class))
                report = assess_regenerative_repair_empirical_input(document)
                self.assertEqual("measured_complete_for_research_evidence", report["research_completeness"]["evidence_status"])
                self.assertFalse(any(item["role"] == "native_mechanical_reference" for item in report["requirements"]))
        document = copy.deepcopy(self.human_document)
        requirement = next(item for item in document["requirements"] if item["role"] == "native_mechanical_reference")
        delete_primary_requirement(document, requirement)
        self.assert_blocked(document, "mechanical_endpoint_or_native_reference_mismatch")

    def test_reaudit_analysis_denominator_exclusion_and_missing_endpoint(self):
        document = copy.deepcopy(self.human_document)
        organism_id = next(item["organism_id"] for item in document["organisms"] if item["arm_id"] == "treated")
        site_id = next(item["site_id"] for item in document["wound_sites"] if item["organism_id"] == organism_id)
        next(item for item in document["organism_dispositions"] if item["organism_id"] == organism_id).update(category="excluded", event_time=Decimal(0), reason="TEST-ONLY explicit analysis exclusion")
        next(item for item in document["wound_dispositions"] if item["site_id"] == site_id).update(category="excluded", event_time=Decimal(0), reason="TEST-ONLY explicit analysis exclusion")
        for observation in document["observations"]:
            if observation["organism_id"] == organism_id:
                observation.update(status="competing_excluded", status_reason="TEST-ONLY explicit exclusion", native_value=None, detection_status="not_applicable", lod=None, loq=None)
        for record in document["adverse_records"]:
            if record["organism_id"] == organism_id:
                record.update(status="competing_excluded", status_reason="TEST-ONLY explicit exclusion", native_ascertainment_denominator=None)
                for outcome in record["outcomes"]:
                    outcome.update(status="not_assessed", finding=None)
        report = self.assert_blocked(document, "prespecified_time_completer_floor")
        excluded_rows = [item for item in report["domain_summaries"][D1]["analysis_denominators"] if item["explicitly_excluded_organism_ids"]]
        self.assertTrue(excluded_rows)
        self.assertTrue(all(item["allocation_n"] > item["analysis_n"] for item in excluded_rows))
        self.assertIn(organism_id, excluded_rows[0]["explicitly_excluded_organism_ids"])
        document = copy.deepcopy(self.human_document)
        observation = document["observations"][0]
        observation.update(status="unknown", status_reason="TEST-ONLY missing endpoint value remains unknown", native_value=None, detection_status="not_applicable")
        report = self.assert_blocked(document, "prespecified_time_completer_floor")
        missing_rows = [item for item in report["domain_summaries"][observation["domain"]]["analysis_denominators"] if item["missing_or_unknown_organism_ids"]]
        self.assertTrue(missing_rows)
        self.assertIn(observation["organism_id"], missing_rows[0]["missing_or_unknown_organism_ids"])
        self.assertEqual("insufficient", missing_rows[0]["analysis_status"])
        self.assertEqual("complete", next(item for item in self.human_report["domain_summaries"][D1]["analysis_denominators"] if item["arm_id"] == "treated")["analysis_status"])

    def test_demo_empty_failing_and_encoder_rebuilds(self):
        document = load_regenerative_repair_empirical_input(EXAMPLE_PATH)
        self.assertTrue(document["dataset_id"].startswith("SYNTHETIC-TEST-ONLY"))
        self.assertEqual([], document["observations"])
        report = assess_regenerative_repair_empirical_input(document)
        self.assertEqual("not_assessed", report["research_completeness"]["evidence_status"])
        self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])
        self.assertFalse(report["inference_boundaries"]["zero_denominator_treated_as_zero_percent"])
        self.assertEqual(encode_regenerative_repair_empirical(report), encoded(report))

    def test_recursive_reordering_and_decimal_context_are_deterministic(self):
        with localcontext() as context:
            context.prec = 2
            context.traps[Inexact] = True
            context.traps[Rounded] = True
            reordered = reverse_arrays(self.human_document)
            self.assertEqual(encoded(self.human_report), encode_regenerative_repair_empirical(assess_regenerative_repair_empirical_input(reordered)))

    def test_forged_output_is_rejected_by_private_validator_and_encoder(self):
        forged = copy.deepcopy(self.human_report)
        forged["readiness"]["clinical_ready"] = True
        with self.assertRaisesRegex(ValueError, "inconsistent"):
            empirical._validate_emitted_report(forged)
        with self.assertRaisesRegex(ValueError, "inconsistent"):
            encode_regenerative_repair_empirical(forged)


def clone_longitudinal_organism(document, old_id, tag):
    """Clone one TEST-ONLY human longitudinal organism and its full mirror chain."""
    old = next(item for item in document["organisms"] if item["organism_id"] == old_id)
    new_id = f"CLONE-{tag}-{old_id}"
    old_site = next(item for item in document["wound_sites"] if item["organism_id"] == old_id)
    new_site_id = f"CLONE-{tag}-{old_site['site_id']}"
    for component_id in (old["assignment_component_id"], old["injury_component_id"]):
        component = next(item for item in document["assignment_components"] if item["component_id"] == component_id)
        cloned = copy.deepcopy(component)
        cloned["component_id"] = f"CLONE-{tag}-{component_id}"
        document["assignment_components"].append(cloned)
    cloned = copy.deepcopy(old)
    cloned.update(
        organism_id=new_id, assignment_component_id=f"CLONE-{tag}-{old['assignment_component_id']}",
        injury_component_id=f"CLONE-{tag}-{old['injury_component_id']}", design_record_id=f"CLONE-{tag}-{old['design_record_id']}",
        operator_id=f"CLONE-{tag}-{old['operator_id']}",
    )
    document["organisms"].append(cloned)
    arm = next(item for item in document["arms"] if item["arm_id"] == old["arm_id"])
    arm["enrolled_organism_ids"].append(new_id)
    arm["allocated_organism_ids"].append(new_id)
    cloned_site = copy.deepcopy(old_site)
    cloned_site.update(site_id=new_site_id, organism_id=new_id)
    document["wound_sites"].append(cloned_site)
    organism_disposition = next(item for item in document["organism_dispositions"] if item["organism_id"] == old_id)
    document["organism_dispositions"].append({**copy.deepcopy(organism_disposition), "organism_id": new_id})
    site_disposition = next(item for item in document["wound_dispositions"] if item["site_id"] == old_site["site_id"])
    document["wound_dispositions"].append({**copy.deepcopy(site_disposition), "site_id": new_site_id})
    for registry, id_field, mirror_field in (("observations", "observation_id", "mirrors_observation_id"), ("adverse_records", "adverse_id", "mirrors_adverse_id")):
        originals = [item for item in document[registry] if item["organism_id"] == old_id and item["site_id"] == old_site["site_id"]]
        primary_map = {}
        for source in [item for item in originals if item["domain"] != D7]:
            cloned = copy.deepcopy(source)
            cloned_id = f"CLONE-{tag}-{source[id_field]}"
            cloned.update(**{id_field: cloned_id, "organism_id": new_id, "site_id": new_site_id})
            for field in empirical.BATCH_FIELDS:
                cloned[field] = [f"CLONE-{tag}-{field}-{cloned_id}"]
            document[registry].append(cloned)
            primary_map[source[id_field]] = cloned
        for source in [item for item in originals if item["domain"] == D7]:
            cloned = copy.deepcopy(source)
            cloned_id = f"CLONE-{tag}-{source[id_field]}"
            cloned.update(**{id_field: cloned_id, "organism_id": new_id, "site_id": new_site_id, mirror_field: primary_map[source[mirror_field]][id_field]})
            for field in empirical.BATCH_FIELDS:
                cloned[field] = copy.deepcopy(primary_map[source[mirror_field]][field])
            document[registry].append(cloned)
    for domain in EMPIRICAL_DOMAINS:
        completers = document["evidence_ledger"][DOMAIN_LEDGER_KEYS[domain]]["declared_common_completer_organism_ids"]
        if old_id in completers:
            completers.append(new_id)
    return new_id


def add_persistent_durability(document):
    document["intervention"]["implant_present"] = True
    document["intervention"]["implant_state"] = "persistent"
    document["intervention"]["implant_id"] = "TEST-implant-1"
    enable_graft_scope(document)
    withdrawal = document["withdrawal_design"]
    support_id = "TEST-persistent-implant-support"
    withdrawal["persistent_implant"] = True
    withdrawal["temporary_supports"].append({
        "support_id": support_id, "support_kind": "TEST-persistent-implant", "implant_id": "TEST-implant-1", "removal_or_completion_time": None,
        "persistent": True, "provenance": provenance(), "rationale": "TEST-ONLY persistent support remains present at every persistent-phase observation.",
    })
    withdrawal["persistent_support_durability"] = {
        "persistent_phase_id": "TEST-persistent-phase", "origin_time": Decimal(3), "post_withdrawal_times": [Decimal(4), Decimal(5)],
        "post_withdrawal_elapsed_times": [Decimal(1), Decimal(2)], "final_horizon": Decimal(5),
        "persistent_support_ids": [support_id], "control_scope_ids": ["injured_control"], "provenance": provenance(),
        "rationale": "TEST-ONLY post-administration durability under persistent support is separate from unassisted post-support durability.",
    }
    withdrawal["implant_removal_event"] = None
    for source_requirement in [item for item in document["requirements"] if item["domain"] == D7 and item["challenge_kind"] == "durability"]:
        source_records = [item for item in document["observations"] + document["adverse_records"] if item["requirement_id"] == source_requirement["requirement_id"]]
        source_assay_id = source_records[0]["assay_id"]
        source_assay = next(item for item in document["assays"] if item["assay_id"] == source_assay_id)
        suffix = source_requirement["requirement_id"]
        requirement = copy.deepcopy(source_requirement)
        requirement.update(
            requirement_id=f"TEST-persistent-requirement-{suffix}", challenge_kind="persistent_durability",
            withdrawal_event_id="TEST-explicit-withdrawal-event", persistent_phase_id="TEST-persistent-phase",
        )
        document["requirements"].append(requirement)
        assay = copy.deepcopy(source_assay)
        assay["assay_id"] = f"TEST-persistent-assay-{suffix}"
        document["assays"].append(assay)
        for source_qc in [item for item in document["qc_records"] if item["assay_id"] == source_assay_id]:
            qc = copy.deepcopy(source_qc)
            qc.update(qc_id=f"TEST-persistent-qc-{source_qc['qc_id']}-{suffix}", assay_id=assay["assay_id"])
            document["qc_records"].append(qc)
        for source in source_records:
            cloned = copy.deepcopy(source)
            cloned.update(
                requirement_id=requirement["requirement_id"], assay_id=assay["assay_id"],
                durability_status="post_administration_durability_under_persistent_support",
                withdrawal_event_id="TEST-explicit-withdrawal-event", persistent_phase_id="TEST-persistent-phase",
                persistent_support_present=True, persistent_support_ids=[support_id],
            )
            if "observation_id" in cloned:
                cloned["observation_id"] = f"TEST-persistent-observation-{source['observation_id']}"
                cloned["flags"]["temporary_support_withdrawn"] = False
                document["observations"].append(cloned)
            else:
                cloned["adverse_id"] = f"TEST-persistent-adverse-{source['adverse_id']}"
                document["adverse_records"].append(cloned)
        document["evidence_ledger"][DOMAIN_LEDGER_KEYS[D7]]["required_requirement_ids"].append(requirement["requirement_id"])
    return document


def remove_d7_challenge(document, challenge_kind):
    requirement_ids = {item["requirement_id"] for item in document["requirements"] if item["domain"] == D7 and item["challenge_kind"] == challenge_kind}
    assay_ids = {item["assay_id"] for item in document["observations"] + document["adverse_records"] if item["requirement_id"] in requirement_ids}
    document["requirements"] = [item for item in document["requirements"] if item["requirement_id"] not in requirement_ids]
    document["observations"] = [item for item in document["observations"] if item["requirement_id"] not in requirement_ids]
    document["adverse_records"] = [item for item in document["adverse_records"] if item["requirement_id"] not in requirement_ids]
    document["assays"] = [item for item in document["assays"] if item["assay_id"] not in assay_ids]
    document["qc_records"] = [item for item in document["qc_records"] if item["assay_id"] not in assay_ids]
    ledger = document["evidence_ledger"][DOMAIN_LEDGER_KEYS[D7]]
    ledger["required_requirement_ids"] = [item for item in ledger["required_requirement_ids"] if item not in requirement_ids]


def enable_implant_adverse_scope(document):
    document["intervention"]["implant_present"] = True
    document["intervention"]["implant_id"] = "TEST-implant-1"
    for outcome in ("graft_loss", "graft_revision"):
        document["research_scope"]["adverse_outcome_scope"][outcome]["applicable"] = True
    for record in document["adverse_records"]:
        present = {item["outcome"] for item in record["outcomes"]}
        for outcome in ("graft_loss", "graft_revision"):
            if outcome not in present:
                record["outcomes"].append({"outcome": outcome, "status": "measured_absent", "finding": "TEST-ONLY implant adverse scope; no safety inference."})
    return document


def make_removed_implant_document(document):
    enable_implant_adverse_scope(document)
    document["intervention"]["implant_state"] = "removed"
    withdrawal = document["withdrawal_design"]
    withdrawal["persistent_implant"] = False
    withdrawal["implant_removal_event"] = {
        "event_id": "TEST-measured-implant-removal", "implant_id": "TEST-implant-1", "removal_time": Decimal(3),
        "provenance": provenance(), "rationale": "TEST-ONLY explicit measured implant removal included in unassisted origin.",
    }
    return document


def enable_graft_scope(document):
    document["intervention"]["graft_or_flap_present"] = True
    for outcome in ("graft_loss", "graft_revision"):
        document["research_scope"]["adverse_outcome_scope"][outcome]["applicable"] = True
    for record in document["adverse_records"]:
        present = {item["outcome"] for item in record["outcomes"]}
        for outcome in ("graft_loss", "graft_revision"):
            if outcome not in present:
                record["outcomes"].append({"outcome": outcome, "status": "measured_absent", "finding": "TEST-ONLY graft/flap scope direct measured absence; not a safety claim."})
    return document


def make_nonmechanical_document(document):
    for scope in document["research_scope"]["mechanical_endpoint_scope"].values():
        scope["applicable"] = False
    for requirement in [item for item in document["requirements"] if item["domain"] == D5 and (item["role"] in empirical.MECHANICAL_ENDPOINT_BY_ROLE or item["role"] == "native_mechanical_reference")]:
        delete_primary_requirement(document, requirement)
    for domain in (D5, D7):
        key = DOMAIN_LEDGER_KEYS[domain]
        document["research_scope"]["domain_applicability"][next(code for code, value in empirical.DOMAIN_CODES.items() if value == domain)]["arm_ids"] = [arm_id for arm_id in document["research_scope"]["domain_applicability"][next(code for code, value in empirical.DOMAIN_CODES.items() if value == domain)]["arm_ids"] if arm_id != "native_reference"]
        entry = document["evidence_ledger"][key]
        entry["native_reference_arm_ids"] = []
        entry["declared_common_completer_organism_ids"] = [
            organism_id for organism_id in entry["declared_common_completer_organism_ids"]
            if next(item for item in document["organisms"] if item["organism_id"] == organism_id)["arm_id"] != "native_reference"
            and (next(item for item in document["organisms"] if item["organism_id"] == organism_id)["cohort_kind"] == "longitudinal" or domain == D7 and next(item for item in document["organism_dispositions"] if item["organism_id"] == organism_id)["event_time"] == 5)
        ]
        code = next(code for code, value in empirical.DOMAIN_CODES.items() if value == domain)
        native_ids = {item["organism_id"] for item in document["organisms"] if item["arm_id"] == "native_reference"}
        counts = document["design_reporting"]["allocation_independent_counts"][code]
        counts["independent_organism_n"] -= len(native_ids)
        counts["independent_component_n"] -= len(native_ids)
        counts["nested_site_n"] -= len(native_ids)
        counts["rationale"] = "TEST-ONLY nonmechanical D5 with typed scar/barrier metrics; native mechanical references are prospectively N/A."
    return document


def delete_primary_requirement(document, requirement):
    requirement_id = requirement["requirement_id"]
    source_record = next(item for item in document["observations"] + document["adverse_records"] if item["requirement_id"] == requirement_id)
    source_assay_id = source_record["assay_id"]
    requirement_ids = {requirement_id} | {item["requirement_id"] for item in document["requirements"] if item["mirrors_requirement_id"] == requirement_id}
    assay_ids = {source_assay_id} | {item["assay_id"] for item in document["assays"] if item["mirrors_assay_id"] == source_assay_id}
    document["requirements"] = [item for item in document["requirements"] if item["requirement_id"] not in requirement_ids]
    document["observations"] = [item for item in document["observations"] if item["requirement_id"] not in requirement_ids]
    document["adverse_records"] = [item for item in document["adverse_records"] if item["requirement_id"] not in requirement_ids]
    document["assays"] = [item for item in document["assays"] if item["assay_id"] not in assay_ids]
    document["qc_records"] = [item for item in document["qc_records"] if item["assay_id"] not in assay_ids]
    for domain in EMPIRICAL_DOMAINS:
        entry = document["evidence_ledger"][DOMAIN_LEDGER_KEYS[domain]]
        entry["required_requirement_ids"] = [item for item in entry["required_requirement_ids"] if item not in requirement_ids]


class RegenerativeRepairAdversarialTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.human_document = measured_document("human")
        cls.animal_document = measured_document("animal")
        cls.human_report = assess_regenerative_repair_empirical_input(cls.human_document)
        cls.animal_report = assess_regenerative_repair_empirical_input(cls.animal_document)

    def assert_blocked(self, document, code):
        report = assess_regenerative_repair_empirical_input(document)
        self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])
        codes = {code for gate in report["evidence_gates"].values() for code in gate["blocking_codes"]}
        self.assertIn(code, codes)
        return report

    def test_every_primary_mandatory_role_deletion_fails_closed(self):
        for domain in (D1, D2, D3, D4, D5, D6):
            for role in sorted(empirical.REQUIRED_ROLES[domain]):
                with self.subTest(domain=domain, role=role):
                    document = copy.deepcopy(self.human_document)
                    requirement = next(item for item in document["requirements"] if item["domain"] == domain and item["role"] == role)
                    delete_primary_requirement(document, requirement)
                    self.assert_blocked(document, "mechanical_endpoint_or_native_reference_mismatch" if role == "native_mechanical_reference" else "mandatory_native_role_missing")

    def test_each_domain_direct_semantic_flag_and_proxy_counterexample(self):
        for domain in (D1, D2, D3, D4, D5):
            for role in sorted(empirical.REQUIRED_ROLES[domain]):
                with self.subTest(domain=domain, role=role):
                    document = copy.deepcopy(self.human_document)
                    requirement = next(item for item in document["requirements"] if item["domain"] == domain and item["role"] == role)
                    observation = next(item for item in document["observations"] if item["requirement_id"] == requirement["requirement_id"])
                    observation["flags"] = {field: False for field in empirical.FLAG_FIELDS}
                    self.assert_blocked(document, "phase_specific_closure_semantics" if role == "epithelial_coverage_and_actual_closure" else "domain_proxy_or_semantic_mismatch")

    def test_every_adverse_outcome_unknown_is_not_absence_or_safety(self):
        for outcome in sorted(empirical.ADVERSE_OUTCOMES):
            with self.subTest(outcome=outcome):
                document = copy.deepcopy(self.human_document)
                if not document["research_scope"]["adverse_outcome_scope"][outcome]["applicable"]:
                    self.assertTrue(all(outcome not in {item["outcome"] for item in record["outcomes"]} for record in document["adverse_records"]))
                    continue
                record = next(item for item in document["adverse_records"] if item["domain"] == D6)
                finding = next(item for item in record["outcomes"] if item["outcome"] == outcome)
                finding.update(status="unknown", finding=None)
                self.assert_blocked(document, "unknown_pathology_is_not_absence")

    def test_malicious_provenance_never_promotes_under_measured_root(self):
        cases = [
            ("dataset", lambda document: document.update(provenance=provenance("synthetic")), "nonmeasured_provenance"),
            ("organism", lambda document: document["organisms"][0].update(provenance=provenance("model")), "nonmeasured_contributing_registry"),
            ("requirement", lambda document: document["requirements"][0].update(provenance=provenance("derived")), "invalid_requirement_provenance_or_prespecification"),
            ("assay", lambda document: document["assays"][0].update(provenance=provenance("qc_only")), "invalid_native_assay"),
            ("observation", lambda document: document["observations"][0].update(provenance=provenance("proxy")), "nonmeasured_or_indirect_record"),
            ("qc", lambda document: document["qc_records"][0].update(provenance=provenance("qc_only")), "invalid_qc"),
            ("adverse", lambda document: document["adverse_records"][0].update(provenance=provenance("synthetic")), "nonmeasured_adverse_provenance"),
        ]
        for label, mutate, code in cases:
            with self.subTest(case=label):
                document = copy.deepcopy(self.human_document)
                mutate(document)
                self.assert_blocked(document, code)

    def test_ex_vivo_construct_is_explicitly_ineligible(self):
        document = copy.deepcopy(self.human_document)
        document["design_class"] = "ex_vivo_construct"
        report = assess_regenerative_repair_empirical_input(document)
        self.assertEqual("ineligible", report["research_completeness"]["evidence_status"])
        self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])
        self.assertFalse(report["input_summary"]["ex_vivo_constructs_satisfy_native_gates"])

    def test_human_observational_cannot_fabricate_procedures_or_clinical_ascertainment(self):
        for field in ("randomized", "sham_procedure", "research_biopsy", "necropsy"):
            with self.subTest(field=field):
                document = copy.deepcopy(self.human_document)
                document["design_class"] = "human_observational"
                for organism in document["organisms"]:
                    organism["randomized"] = False
                document["organisms"][0][field] = True
                with self.assertRaisesRegex(ValueError, "human observational"):
                    assess_regenerative_repair_empirical_input(document)
        document = copy.deepcopy(self.human_document)
        document["design_class"] = "human_observational"
        for organism in document["organisms"]:
            organism["randomized"] = False
            organism["exposure_allocation_class"] = "native_uninjured_reference" if organism["arm_id"] == "native_reference" else "observed_injured_clinical_comparator" if organism["arm_id"] == "injured_control" else "observed_clinical_exposure"
        for record in document["adverse_records"]:
            record["human_review"]["standardized_clinical_surveillance"] = False
        self.assert_blocked(document, "missing_human_clinical_ascertainment")

    def test_parallel_organism_reuse_and_explicit_paired_n(self):
        document = copy.deepcopy(self.human_document)
        organism_id = document["organisms"][0]["organism_id"]
        other_arm = next(item for item in document["arms"] if item["arm_id"] != document["organisms"][0]["arm_id"])
        other_arm["enrolled_organism_ids"].append(organism_id)
        with self.assertRaisesRegex(ValueError, "multiple arms"):
            assess_regenerative_repair_empirical_input(document)
        paired = paired_human_document()
        report = assess_regenerative_repair_empirical_input(paired)
        self.assertEqual("measured_complete_for_research_evidence", report["research_completeness"]["evidence_status"])
        paired_common = report["domain_summaries"][D1]["common_completer_organism_ids_by_cohort"]
        self.assertEqual(2, sum(len(ids) for ids in paired_common.values()))
        self.assertTrue(all(key.endswith("|longitudinal") for key in paired_common))
        paired_allocation = next(item for item in report["allocation_conservation"] if item["arm_id"] == "paired_treated_injured_control")
        self.assertEqual(2, paired_allocation["assessed_organism_n"])
        self.assertEqual(4, paired_allocation["assessed_wound_site_n"])
        paired_site = next(item for item in paired["wound_sites"] if item["pair_id"] is not None)
        paired_site["paired_site_id"] = None
        with self.assertRaisesRegex(ValueError, "paired site"):
            assess_regenerative_repair_empirical_input(paired)

    def test_nested_pseudoreplication_and_confounding_fail_closed(self):
        document = copy.deepcopy(self.human_document)
        repeat = copy.deepcopy(document["observations"][0])
        repeat["observation_id"] = "TEST-technical-section-repeat-not-organism"
        repeat.update(technical_artifact_kind="section", technical_artifact_count=20)
        document["observations"].append(repeat)
        self.assert_blocked(document, "duplicate_or_nested_pseudoreplication")
        for field in ("operator_id", "cage_id", "litter_id", "housing_id", "injury_run_id"):
            with self.subTest(field=field):
                document = copy.deepcopy(self.animal_document)
                arm_id = document["organisms"][0]["arm_id"]
                for organism in document["organisms"]:
                    if organism["arm_id"] == arm_id:
                        organism[field] = f"TEST-shared-{arm_id}"
                        if field == "injury_run_id":
                            site = next(item for item in document["wound_sites"] if item["organism_id"] == organism["organism_id"])
                            site[field] = organism[field]
                self.assert_blocked(document, "arm_specific_confounding")

    def test_assignment_batch_and_cross_arm_aliases_fail_closed(self):
        document = copy.deepcopy(self.animal_document)
        first = document["organisms"][0]
        for organism in document["organisms"]:
            if organism["arm_id"] == first["arm_id"]:
                organism["assignment_component_id"] = first["assignment_component_id"]
        self.assert_blocked(document, "insufficient_independent_organisms_or_components")
        document = copy.deepcopy(self.animal_document)
        first_observation = document["observations"][0]
        second_observation = next(item for item in document["observations"] if item["organism_id"] != first_observation["organism_id"])
        second_observation["assay_batch_ids"] = first_observation["assay_batch_ids"]
        self.assert_blocked(document, "assay_imaging_pathology_or_mechanics_batch_aliasing")

    def test_control_scope_stratum_omission_and_exact_injury_linkage(self):
        document = copy.deepcopy(self.human_document)
        document["research_scope"]["domain_applicability"]["D1"]["arm_ids"].remove("injured_control")
        document["evidence_ledger"][DOMAIN_LEDGER_KEYS[D1]]["comparator_arm_ids"] = []
        self.assert_blocked(document, "allocated_unit_scope_omitted")
        self.assert_blocked(document, "missing_within_stratum_injured_control")
        document = copy.deepcopy(self.human_document)
        document["wound_sites"][0]["injury_type"] = "TEST-unmatched-injury"
        with self.assertRaisesRegex(ValueError, "contradicts its exact organism/stratum"):
            assess_regenerative_repair_empirical_input(document)

    def test_second_exact_stratum_cannot_pool_or_invent_controls(self):
        document = copy.deepcopy(self.human_document)
        second = copy.deepcopy(document["strata"][0])
        second["stratum_id"] = "TEST-second-sex-stratum"
        second["sex"] = "TEST-other-exact-sex"
        document["strata"].append(second)
        treated = [item for item in document["organisms"] if item["arm_id"] == "treated"]
        treated_ids = {item["organism_id"] for item in treated}
        for organism in treated:
            organism["stratum_id"] = second["stratum_id"]
        for component in document["assignment_components"]:
            if component["arm_id"] == "treated":
                component["stratum_id"] = second["stratum_id"]
        for site in document["wound_sites"]:
            if site["organism_id"] in treated_ids:
                site["stratum_id"] = second["stratum_id"]
        for requirement in document["requirements"]:
            if requirement["arm_id"] == "treated":
                requirement["stratum_id"] = second["stratum_id"]
        for scope in document["research_scope"]["domain_applicability"].values():
            scope["stratum_ids"].append(second["stratum_id"])
        self.assert_blocked(document, "missing_within_stratum_injured_control")
        self.assert_blocked(document, "missing_native_mechanical_reference")

    def test_native_reference_is_not_injured_control_or_preinjury_baseline(self):
        document = copy.deepcopy(self.human_document)
        native_site = next(item for item in document["wound_sites"] if item["site_role"] == "native_reference")
        native_site["injury_type"] = "TEST-exact-injury-type"
        with self.assertRaisesRegex(ValueError, "native reference site"):
            assess_regenerative_repair_empirical_input(document)
        document = copy.deepcopy(self.human_document)
        requirement = next(item for item in document["requirements"] if item["role"] == "native_mechanical_reference")
        delete_primary_requirement(document, requirement)
        self.assert_blocked(document, "mechanical_endpoint_or_native_reference_mismatch")

    def test_na_laundering_cannot_hide_populated_records(self):
        document = copy.deepcopy(self.human_document)
        document["research_scope"]["domain_applicability"]["D3"].update(applicable=False, arm_ids=[], stratum_ids=[])
        document["research_scope"]["domain_applicability"]["D7"]["mirrored_domain_codes"].remove("D3")
        report = assess_regenerative_repair_empirical_input(document)
        self.assertEqual("insufficient", report["evidence_gates"][D3]["evidence_status"])
        self.assertIn("populated_domain_marked_not_applicable", report["evidence_gates"][D3]["blocking_codes"])
        self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])
        document = load_regenerative_repair_empirical_input(EXAMPLE_PATH)
        document["design_reporting"]["allocation_independent_counts"]["D3"]["independent_organism_n"] = 1
        report = assess_regenerative_repair_empirical_input(document)
        self.assertIn("design_reporting_count_mismatch", report["evidence_gates"][D3]["blocking_codes"])

    def test_human_chronic_closure_confirmation_and_animal_scope_remain_distinct(self):
        for field in ("closure_confirmation", "no_drainage", "no_dressing"):
            with self.subTest(field=field):
                document = copy.deepcopy(self.human_document)
                requirement = next(item for item in document["requirements"] if item["domain"] == D1 and item["role"] == "epithelial_coverage_and_actual_closure")
                observation = next(item for item in document["observations"] if item["requirement_id"] == requirement["requirement_id"] and item["scheduled_time"] == Decimal(3))
                observation["flags"][field] = False
                self.assert_blocked(document, "phase_specific_closure_semantics")
        self.assertEqual("measured_complete_for_research_evidence", self.animal_report["research_completeness"]["evidence_status"])
        document = copy.deepcopy(self.human_document)
        requirement = next(item for item in document["requirements"] if item["domain"] == D1 and item["role"] == "epithelial_coverage_and_actual_closure")
        observation = next(item for item in document["observations"] if item["requirement_id"] == requirement["requirement_id"] and item["scheduled_time"] == Decimal(3))
        for field in ("actual_epithelial_closure", "closure_confirmation", "no_drainage", "no_dressing"):
            observation["flags"][field] = False
        report = assess_regenerative_repair_empirical_input(document)
        self.assertEqual("measured_complete_for_research_evidence", report["research_completeness"]["evidence_status"])
        self.assertFalse(any(report["readiness"].values()))

    def test_animal_blinded_site_pathology_and_early_death_retention(self):
        for field in ("blinded", "qualified", "site_specific", "early_death_retained"):
            with self.subTest(field=field):
                document = copy.deepcopy(self.animal_document)
                for record in document["adverse_records"]:
                    record["animal_review"][field] = False
                self.assert_blocked(document, "incomplete_animal_pathology_review")

    def test_destructive_terminal_records_cannot_become_later_survivors(self):
        document = copy.deepcopy(self.animal_document)
        record = next(item for item in document["adverse_records"] if item["domain"] == D7 and item["status"] == "competing_destructive_sampling")
        record.update(status="measured", status_reason=None, native_ascertainment_denominator=1)
        for outcome in record["outcomes"]:
            outcome.update(status="measured_absent", finding="TEST-ONLY invalid post-terminal measured-looking record")
        self.assert_blocked(document, "adverse_after_terminal_disposition")
        document = copy.deepcopy(self.animal_document)
        observation = next(item for item in document["observations"] if item["domain"] == D7 and next(req for req in document["requirements"] if req["requirement_id"] == item["requirement_id"])["cohort_kind"] == "terminal_mechanics")
        other = next(item for item in document["observations"] if item["requirement_id"] == observation["requirement_id"] and item["organism_id"] != observation["organism_id"])
        observation["organism_id"] = other["organism_id"]
        observation["site_id"] = other["site_id"]
        self.assert_blocked(document, "duplicate_or_nested_pseudoreplication")

    def test_withdrawal_exact_chronology_persistent_implant_and_final_horizon(self):
        with localcontext() as context:
            context.prec = 2
            context.traps[Inexact] = True
            context.traps[Rounded] = True
            document = copy.deepcopy(self.human_document)
            document["withdrawal_design"]["post_withdrawal_elapsed_times"][0] = Decimal("1.1")
            with self.assertRaisesRegex(ValueError, "absolute/elapsed chronology"):
                assess_regenerative_repair_empirical_input(document)
        document = copy.deepcopy(self.human_document)
        document["withdrawal_design"]["final_horizon"] = Decimal(6)
        with self.assertRaisesRegex(ValueError, "post-withdrawal"):
            assess_regenerative_repair_empirical_input(document)
        document = copy.deepcopy(self.human_document)
        document["withdrawal_design"]["persistent_implant"] = True
        with self.assertRaisesRegex(ValueError, "implant absent"):
            assess_regenerative_repair_empirical_input(document)
        self.assertFalse(self.human_report["inference_boundaries"]["reinjury_substituted_for_post_withdrawal_durability"])

    def test_reinjury_is_separate_and_never_substitutes_for_durability(self):
        document = copy.deepcopy(self.human_document)
        document["reinjury_design"] = {
            "challenge_id": "TEST-separate-reinjury", "challenge_time": Decimal(6), "post_reinjury_times": [Decimal(7), Decimal(8)],
            "final_horizon": Decimal(8), "control_scope_ids": ["injured_control"], "provenance": provenance(),
            "rationale": "TEST-ONLY separate challenge mirror; it cannot replace post-withdrawal observations.",
        }
        for disposition in document["organism_dispositions"] + document["wound_dispositions"]:
            if disposition["category"] == "completed":
                disposition["event_time"] = Decimal(8)
        self.assert_blocked(document, "reinjury_requirement_mirror_mismatch")

    def test_d7_completer_loss_and_adverse_states_remain_explicit(self):
        document = copy.deepcopy(self.human_document)
        observation = next(item for item in document["observations"] if item["domain"] == D7)
        document["observations"].remove(observation)
        self.assert_blocked(document, "missing_required_record")
        document = copy.deepcopy(self.human_document)
        observation = next(item for item in document["observations"] if item["domain"] == D7)
        observation["loss_to_follow_up"] = True
        self.assert_blocked(document, "loss_to_follow_up_laundering")
        document = enable_graft_scope(copy.deepcopy(self.human_document))
        observation = next(item for item in document["observations"] if item["domain"] == D7)
        observation.update(nonresponse=True, rebound=True, recurrence=True, graft_loss=True)
        report = assess_regenerative_repair_empirical_input(document)
        self.assertEqual("measured_complete_for_research_evidence", report["research_completeness"]["evidence_status"])
        self.assertFalse(any(report["readiness"].values()))

    def test_measured_adverse_outcomes_are_not_offset_by_favorable_domains(self):
        document = copy.deepcopy(self.human_document)
        record = next(item for item in document["adverse_records"] if item["domain"] == D6)
        record["outcomes"][0].update(status="measured_present", finding="TEST-ONLY measured local adverse outcome; no safety or benefit inference")
        report = assess_regenerative_repair_empirical_input(document)
        self.assertEqual("measured_complete_for_research_evidence", report["research_completeness"]["evidence_status"])
        self.assertIn(record["adverse_id"], report["domain_summaries"][D6]["measured_present_adverse_record_ids"])
        self.assertFalse(report["inference_boundaries"]["favorable_domains_offset_adverse_outcomes"])
        self.assertFalse(any(report["readiness"].values()))


class RegenerativeRepairSecurityAndCliTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.human_document = measured_document("human")
        cls.human_report = assess_regenerative_repair_empirical_input(cls.human_document)

    def invoke(self, argv):
        raw_stdout, stderr = io.BytesIO(), io.StringIO()
        stdout = io.TextIOWrapper(raw_stdout, encoding="utf-8")
        try:
            with redirect_stdout(stdout), redirect_stderr(stderr):
                code = main(argv)
        except SystemExit as error:
            code = error.code
        stdout.flush()
        return code, raw_stdout.getvalue().decode("utf-8"), stderr.getvalue()

    def test_unknown_null_zero_and_zero_denominator_semantics(self):
        document = copy.deepcopy(self.human_document)
        observation = document["observations"][0]
        observation.update(status="unknown", status_reason="TEST-ONLY unknown remains null", native_value=None, detection_status="not_applicable")
        report = assess_regenerative_repair_empirical_input(document)
        self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])
        self.assertIn(observation["observation_id"], report["domain_summaries"][observation["domain"]]["unknown_missing_conflicting_observation_ids"])
        document = copy.deepcopy(self.human_document)
        observation = document["observations"][0]
        observation.update(status="unknown", status_reason="TEST-ONLY invalid value laundering", native_value=Decimal(1), detection_status="positive")
        report = assess_regenerative_repair_empirical_input(document)
        self.assertIn("nonmeasured_value_laundering", report["evidence_gates"][observation["domain"]]["blocking_codes"])
        document = copy.deepcopy(self.human_document)
        observation = document["observations"][0]
        observation.update(native_value=Decimal(0), detection_status="observed_zero")
        report = assess_regenerative_repair_empirical_input(document)
        self.assertEqual("measured_complete_for_research_evidence", report["research_completeness"]["evidence_status"])
        self.assertIn(observation["observation_id"], report["domain_summaries"][observation["domain"]]["negative_or_zero_detection_observation_ids"])
        document = copy.deepcopy(self.human_document)
        document["adverse_records"][0]["native_ascertainment_denominator"] = 0
        report = assess_regenerative_repair_empirical_input(document)
        self.assertIn("adverse_full_denominator_required", report["evidence_gates"][D6]["blocking_codes"])

    def test_direct_measurement_flags_and_missing_mirror_qc_fail(self):
        cases = [
            ("observation", "observations", "nonmeasured_or_indirect_record"),
            ("assay", "assays", "invalid_native_assay"),
            ("qc", "qc_records", "invalid_qc"),
            ("adverse", "adverse_records", "nonmeasured_adverse_provenance"),
        ]
        for label, registry, code in cases:
            for field in ("direct_empirical", "direct_measurement"):
                with self.subTest(case=label, field=field):
                    document = copy.deepcopy(self.human_document)
                    document[registry][0][field] = False
                    report = assess_regenerative_repair_empirical_input(document)
                    self.assertIn(code, {code for gate in report["evidence_gates"].values() for code in gate["blocking_codes"]})
        document = copy.deepcopy(self.human_document)
        qc = next(item for item in document["qc_records"] if item["component"] == "withdrawal_chronology")
        document["qc_records"].remove(qc)
        report = assess_regenerative_repair_empirical_input(document)
        self.assertIn("missing_qc", report["evidence_gates"][D7]["blocking_codes"])

    def test_cross_arm_operator_alias_is_not_parallel_independence(self):
        document = copy.deepcopy(self.human_document)
        first = document["organisms"][0]
        other = next(item for item in document["organisms"] if item["arm_id"] != first["arm_id"])
        other["operator_id"] = first["operator_id"]
        report = assess_regenerative_repair_empirical_input(document)
        self.assertIn("cross_arm_shared_independence_component", {code for gate in report["evidence_gates"].values() for code in gate["blocking_codes"]})

    def test_loader_regular_file_utf8_duplicate_nonfinite_and_integer_caps(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            cases = {
                "duplicate.json": b'{"schema_id":1,"schema_id":1}',
                "nan.json": b'{"x":NaN}',
                "infinite.json": b'{"x":Infinity}',
                "utf8.json": b"\xff",
                "integer.json": b'{"x":123456}',
            }
            for name, payload in cases.items():
                (root / name).write_bytes(payload)
            with self.assertRaisesRegex(ValueError, "duplicate JSON object key"):
                load_regenerative_repair_empirical_input(root / "duplicate.json")
            with self.assertRaisesRegex(ValueError, "non-finite"):
                load_regenerative_repair_empirical_input(root / "nan.json")
            with self.assertRaisesRegex(ValueError, "non-finite"):
                load_regenerative_repair_empirical_input(root / "infinite.json")
            with self.assertRaisesRegex(ValueError, "UTF-8"):
                load_regenerative_repair_empirical_input(root / "utf8.json")
            with mock.patch.object(empirical, "MAX_JSON_INTEGER_DIGITS", 3):
                with self.assertRaisesRegex(ValueError, "integer exceeds"):
                    load_regenerative_repair_empirical_input(root / "integer.json")
            with self.assertRaisesRegex(ValueError, "regular file"):
                load_regenerative_repair_empirical_input(root)

    def test_parser_depth_nodes_bytes_and_collection_caps(self):
        with mock.patch.object(empirical, "MAX_INPUT_BYTES", 16):
            with self.assertRaisesRegex(ValueError, "exceeds 16 bytes"):
                load_regenerative_repair_empirical_input(EXAMPLE_PATH)
        with mock.patch.object(empirical, "MAX_JSON_NESTING", 1):
            with self.assertRaisesRegex(ValueError, "nesting exceeds 1"):
                load_regenerative_repair_empirical_input(EXAMPLE_PATH)
        with mock.patch.object(empirical, "MAX_JSON_NODES", 1):
            with self.assertRaisesRegex(ValueError, "exceeds 1 nodes"):
                load_regenerative_repair_empirical_input(EXAMPLE_PATH)
        with mock.patch.object(empirical, "MAX_ARMS", 0):
            with self.assertRaisesRegex(ValueError, "exceeds 0 entries"):
                assess_regenerative_repair_empirical_input(self.human_document)
        with mock.patch.object(empirical, "MAX_OBSERVATIONS_PER_ORGANISM", 0):
            with self.assertRaisesRegex(ValueError, "exceed 0"):
                assess_regenerative_repair_empirical_input(self.human_document)
        with mock.patch.object(empirical, "MAX_SCHEDULE_ASSESSMENTS", 0):
            with self.assertRaisesRegex(ValueError, "exceeds 0"):
                assess_regenerative_repair_empirical_input(self.human_document)

    def test_work_preflight_output_depth_and_gap_caps(self):
        with mock.patch.object(empirical, "MAX_REQUIRED_COMBINATIONS", 0):
            with self.assertRaisesRegex(ValueError, "pre-materialization budget"):
                assess_regenerative_repair_empirical_input(self.human_document)
        with mock.patch.object(empirical, "MAX_CANDIDATE_SCOPES", 0):
            with self.assertRaisesRegex(ValueError, "preflight budget"):
                assess_regenerative_repair_empirical_input(self.human_document)
        with mock.patch.object(empirical, "MAX_GRAPH_WORK", 1):
            with self.assertRaisesRegex(ValueError, "pre-index budget|pre-traversal budget"):
                assess_regenerative_repair_empirical_input(self.human_document)
        with mock.patch.object(empirical, "MAX_OUTPUT_BYTES", 1):
            with self.assertRaisesRegex(ValueError, "preflight allocation estimate"):
                assess_regenerative_repair_empirical_input(load_regenerative_repair_empirical_input(EXAMPLE_PATH))
        with mock.patch.object(empirical, "MAX_JSON_NESTING", 2):
            with self.assertRaisesRegex(ValueError, "canonical JSON nesting"):
                empirical._canonical_json([[[1]]])
        document = copy.deepcopy(self.human_document)
        document["observations"].remove(document["observations"][0])
        with mock.patch.object(empirical, "MAX_GAPS_RETAINED", 0):
            report = assess_regenerative_repair_empirical_input(document)
        self.assertGreater(report["domain_summaries"][D1]["gap_count"], 0)
        self.assertTrue(report["domain_summaries"][D1]["gaps_truncated"])
        self.assertEqual([], report["domain_summaries"][D1]["gaps"])

    def test_strict_schema_unknown_and_duplicate_ids(self):
        document = copy.deepcopy(self.human_document)
        document["unexpected"] = True
        with self.assertRaisesRegex(ValueError, "unknown field"):
            assess_regenerative_repair_empirical_input(document)
        document = copy.deepcopy(self.human_document)
        document["schema_id"] = SCHEMA_ID
        with self.assertRaisesRegex(ValueError, "schema_id"):
            assess_regenerative_repair_empirical_input(document)
        document = copy.deepcopy(self.human_document)
        document["observations"][1]["observation_id"] = document["observations"][0]["observation_id"]
        with self.assertRaisesRegex(ValueError, "duplicate observation_id"):
            assess_regenerative_repair_empirical_input(document)

    def test_forged_counts_gates_claims_and_resources_are_rejected(self):
        mutations = (
            lambda report: report["research_completeness"].update(maximum_positive_claim="none"),
            lambda report: report["evidence_gates"][D1].update(gate_passed_for_research_evidence=False),
            lambda report: report["resource_usage"]["observations"].update(used=0),
            lambda report: report["domain_summaries"][D1].update(gap_count=1),
            lambda report: report["observation_assessments"][0].update(empirical_status="not_measured_or_ineligible"),
        )
        for mutate in mutations:
            forged = copy.deepcopy(self.human_report)
            mutate(forged)
            with self.assertRaisesRegex(ValueError, "inconsistent"):
                empirical._validate_emitted_report(forged)

    def test_hash_seed_determinism_for_complete_report(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "human.json"
            source.write_bytes(encoded(self.human_document))
            script = (
                "import hashlib,sys; from baseevidence.regenerative_repair_empirical import *; "
                "r=assess_regenerative_repair_empirical_input(load_regenerative_repair_empirical_input(sys.argv[1])); "
                "print(hashlib.sha256(encode_regenerative_repair_empirical(r)).hexdigest())"
            )
            outputs = []
            for seed in ("0", "1", "42"):
                environment = dict(os.environ, PYTHONPATH=str(REPO_ROOT / "src"), PYTHONHASHSEED=seed)
                outputs.append(subprocess.check_output([sys.executable, "-B", "-c", script, str(source)], env=environment))
            self.assertEqual(1, len(set(outputs)))

    def test_offline_assessment_and_cli_stdout_file_identity_no_clobber(self):
        with mock.patch("socket.create_connection", side_effect=AssertionError("network access attempted")):
            self.assertEqual(encoded(self.human_report), encode_regenerative_repair_empirical(assess_regenerative_repair_empirical_input(self.human_document)))
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "nested" / "report.json"
            argv = ["assess-regenerative-repair-evidence", "--dataset", str(EXAMPLE_PATH), "--out", str(target)]
            code, stdout, stderr = self.invoke(argv)
            self.assertEqual(0, code, stderr)
            self.assertEqual(target.read_bytes(), stdout.encode("utf-8"))
            original = target.read_bytes()
            code, stdout, stderr = self.invoke(argv)
            self.assertEqual(2, code)
            self.assertEqual("", stdout)
            self.assertNotIn("Traceback", stderr)
            self.assertEqual(original, target.read_bytes())

    def test_cli_dangling_symlink_race_encoding_failure_and_malformed_input(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            dangling = root / "dangling.json"
            dangling.symlink_to(root / "missing-target")
            argv = ["assess-regenerative-repair-evidence", "--dataset", str(EXAMPLE_PATH), "--out", str(dangling)]
            code, stdout, stderr = self.invoke(argv)
            self.assertEqual(2, code)
            self.assertEqual("", stdout)
            self.assertTrue(dangling.is_symlink())
            raced = root / "raced.json"
            with mock.patch.object(cli_module, "_write_exclusive", side_effect=FileExistsError("race")):
                code, stdout, stderr = self.invoke(["assess-regenerative-repair-evidence", "--dataset", str(EXAMPLE_PATH), "--out", str(raced)])
            self.assertEqual(2, code)
            self.assertEqual("", stdout)
            self.assertFalse(raced.exists())
            failed = root / "encoding-failure.json"
            with mock.patch.object(cli_module, "encode_regenerative_repair_empirical", side_effect=ValueError("encoding failed")):
                code, stdout, stderr = self.invoke(["assess-regenerative-repair-evidence", "--dataset", str(EXAMPLE_PATH), "--out", str(failed)])
            self.assertEqual(2, code)
            self.assertEqual("", stdout)
            self.assertFalse(failed.exists())
            malformed = root / "malformed.json"
            malformed.write_bytes(b"{")
            code, stdout, stderr = self.invoke(["assess-regenerative-repair-evidence", "--dataset", str(malformed)])
            self.assertEqual(2, code)
            self.assertEqual("", stdout)
            self.assertNotIn("Traceback", stderr)


class Wave26AuditRemediationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.human_document = measured_document("human")
        cls.animal_document = measured_document("animal")
        cls.human_report = assess_regenerative_repair_empirical_input(cls.human_document)
        cls.animal_report = assess_regenerative_repair_empirical_input(cls.animal_document)

    def assert_blocked(self, document, code):
        report = assess_regenerative_repair_empirical_input(document)
        self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])
        self.assertIn(code, {code for gate in report["evidence_gates"].values() for code in gate["blocking_codes"]})
        return report

    def test_connected_assignment_injury_components_and_exact_alias_work(self):
        document = copy.deepcopy(self.human_document)
        for arm in document["arms"]:
            first = next(item for item in arm["allocated_organism_ids"] if next(unit for unit in document["organisms"] if unit["organism_id"] == item)["cohort_kind"] == "longitudinal")
            clone_longitudinal_organism(document, first, arm["arm_id"])
        for arm in document["arms"]:
            units = sorted((next(item for item in document["organisms"] if item["organism_id"] == organism_id) for organism_id in arm["allocated_organism_ids"]), key=lambda item: item["organism_id"])
            units[1]["assignment_component_id"] = units[0]["assignment_component_id"]
            units[2]["injury_component_id"] = units[1]["injury_component_id"]
        report = self.assert_blocked(document, "insufficient_independent_organisms_or_components")
        for row in report["domain_summaries"][D1]["cohort_accounting"]:
            if row["arm_id"] in ("treated", "injured_control"):
                self.assertEqual(2, row["assignment_component_n"])
                self.assertEqual(2, row["injury_process_component_n"])
                self.assertEqual(1, row["independent_component_n"])
        alias_refs = sum(len(item[field]) for item in document["observations"] + document["adverse_records"] for field in empirical.BATCH_FIELDS)
        self.assertGreaterEqual(report["resource_usage"]["independence_alias_references"]["used"], alias_refs)
        with mock.patch.object(empirical, "MAX_GRAPH_WORK", report["resource_usage"]["independence_graph_work"]["used"] - 1), mock.patch.object(empirical._WorkBudget, "charge_index", lambda self, count: None):
            with self.assertRaisesRegex(ValueError, "pre-traversal budget"):
                assess_regenerative_repair_empirical_input(document)

    def test_cross_arm_asymmetric_batch_alias_fails(self):
        document = copy.deepcopy(self.human_document)
        first = document["observations"][0]
        other = next(item for item in document["observations"] if next(unit for unit in document["organisms"] if unit["organism_id"] == item["organism_id"])["arm_id"] != next(unit for unit in document["organisms"] if unit["organism_id"] == first["organism_id"])["arm_id"])
        other["imaging_batch_ids"] = list(first["imaging_batch_ids"])
        self.assert_blocked(document, "assay_imaging_pathology_or_mechanics_batch_aliasing")

    def test_zero_site_allocated_organism_cannot_complete_or_disappear(self):
        document = copy.deepcopy(self.human_document)
        zero_ids = set()
        for arm in document["arms"]:
            first = next(item for item in arm["allocated_organism_ids"] if next(unit for unit in document["organisms"] if unit["organism_id"] == item)["cohort_kind"] == "longitudinal")
            zero_ids.add(clone_longitudinal_organism(document, first, f"zero-{arm['arm_id']}"))
        removed_sites = {item["site_id"] for item in document["wound_sites"] if item["organism_id"] in zero_ids}
        document["wound_sites"] = [item for item in document["wound_sites"] if item["organism_id"] not in zero_ids]
        document["wound_dispositions"] = [item for item in document["wound_dispositions"] if item["site_id"] not in removed_sites]
        document["observations"] = [item for item in document["observations"] if item["organism_id"] not in zero_ids]
        document["adverse_records"] = [item for item in document["adverse_records"] if item["organism_id"] not in zero_ids]
        report = self.assert_blocked(document, "allocated_organism_missing_site_accounting")
        self.assertTrue(zero_ids.isdisjoint(report["domain_summaries"][D6]["record_complete_organism_ids_union"]))

    def test_reinjury_must_follow_primary_and_durability(self):
        document = copy.deepcopy(self.human_document)
        document["reinjury_design"] = {
            "challenge_id": "TEST-preprimary-reinjury", "challenge_time": Decimal(0), "post_reinjury_times": [Decimal(1), Decimal(2)],
            "final_horizon": Decimal(2), "control_scope_ids": ["injured_control"], "provenance": provenance(),
            "rationale": "TEST-ONLY invalid pre-primary challenge.",
        }
        with self.assertRaisesRegex(ValueError, "after primary completion"):
            assess_regenerative_repair_empirical_input(document)

    def test_interventional_registry_cannot_be_relabeled_observational(self):
        document = copy.deepcopy(self.human_document)
        document["design_class"] = "human_observational"
        for organism in document["organisms"]:
            organism["randomized"] = False
        with self.assertRaisesRegex(ValueError, "exposure/allocation/design identity"):
            assess_regenerative_repair_empirical_input(document)

    def test_noncutaneous_scope_is_rejected(self):
        document = copy.deepcopy(self.human_document)
        document["target_scope"]["target_tissue"] = "periodontal"
        with self.assertRaisesRegex(ValueError, "CUTANEOUS"):
            assess_regenerative_repair_empirical_input(document)

    def test_qc_passing_measured_proxies_fail_endpoint_identity(self):
        cases = [
            ("host_vascular_continuity", {"measurement_target": "cd31_marker", "assay_principle": "immunohistochemistry", "signal_to_claimed_endpoint_relation": "marker_only"}),
            ("host_neural_continuity", {"measurement_target": "axon_marker", "assay_principle": "immunohistochemistry", "signal_to_claimed_endpoint_relation": "marker_only"}),
            ("mechanical_failure_energy_toughness", {"measurement_target": "stiffness_scalar", "assay_principle": "single_stiffness_scalar", "mechanical_endpoint_kind": "stiffness_elasticity", "signal_to_claimed_endpoint_relation": "stiffness_scalar_only"}),
            ("epithelial_coverage_and_actual_closure", {"measurement_target": "photograph", "assay_principle": "photography", "signal_to_claimed_endpoint_relation": "photograph_only"}),
            ("wound_center_origin_and_developmental_morphology", {"measurement_target": "contracted_edge_existing_follicle", "spatial_target": "contracted_wound_edge", "assay_principle": "follicle_presence_only", "signal_to_claimed_endpoint_relation": "preexisting_displaced_follicle"}),
        ]
        for role, mutations in cases:
            with self.subTest(role=role):
                document = copy.deepcopy(self.human_document)
                requirement = next(item for item in document["requirements"] if item["domain"] != D7 and item["role"] == role)
                assay_id = next(item["assay_id"] for item in document["observations"] if item["requirement_id"] == requirement["requirement_id"])
                assay = next(item for item in document["assays"] if item["assay_id"] == assay_id)
                assay.update(mutations)
                for mirror in document["assays"]:
                    if mirror["mirrors_assay_id"] == assay_id:
                        mirror.update(mutations)
                self.assert_blocked(document, "endpoint_identity_mismatch")

    def test_vascular_and_neural_prospective_subscopes_are_independent(self):
        for keep in ("vascular", "neural"):
            with self.subTest(keep=keep):
                document = copy.deepcopy(self.human_document)
                remove_roles = empirical.NEURAL_ROLES if keep == "vascular" else empirical.VASCULAR_ROLES
                for requirement in [item for item in document["requirements"] if item["domain"] == D4 and item["role"] in remove_roles]:
                    delete_primary_requirement(document, requirement)
                subscopes = document["research_scope"]["vascular_neural_subscopes"]
                removed = "neural" if keep == "vascular" else "vascular"
                subscopes[removed]["applicable"] = False
                if removed == "neural":
                    subscopes[removed]["response_kinds"] = []
                report = assess_regenerative_repair_empirical_input(document)
                self.assertEqual("measured_complete_for_research_evidence", report["research_completeness"]["evidence_status"])

    def test_populated_subscope_na_laundering_fails(self):
        document = copy.deepcopy(self.human_document)
        document["research_scope"]["vascular_neural_subscopes"]["neural"].update(applicable=False, response_kinds=[])
        self.assert_blocked(document, "populated_subscope_marked_not_applicable")


    def test_typed_barrier_transport_abnormal_results_remain_visible(self):
        document = copy.deepcopy(self.human_document)
        requirement = next(item for item in document["requirements"] if item["role"] == "epithelial_water_transport")
        assay_id = next(item["assay_id"] for item in document["observations"] if item["requirement_id"] == requirement["requirement_id"])
        for assay in document["assays"]:
            if assay["assay_id"] == assay_id or assay["mirrors_assay_id"] == assay_id:
                assay.update(measurement_target="electrical_barrier_resistance", assay_principle="TEER_only", signal_to_claimed_endpoint_relation="electrical_only")
        self.assert_blocked(document, "endpoint_identity_mismatch")
        document = copy.deepcopy(self.human_document)
        observation = next(item for item in document["observations"] if item["requirement_id"] == requirement["requirement_id"])
        observation.update(native_value=Decimal(0), detection_status="observed_zero")
        report = assess_regenerative_repair_empirical_input(document)
        self.assertEqual("measured_complete_for_research_evidence", report["research_completeness"]["evidence_status"])
        self.assertIn(observation["observation_id"], report["domain_summaries"][D5]["negative_or_zero_detection_observation_ids"])
        self.assertFalse(any(report["readiness"].values()))

    def test_mechanical_endpoint_scalar_and_poor_toughness_are_not_success(self):
        document = copy.deepcopy(self.human_document)
        requirement = next(item for item in document["requirements"] if item["role"] == "mechanical_failure_energy_toughness")
        observation = next(item for item in document["observations"] if item["requirement_id"] == requirement["requirement_id"])
        observation.update(native_value=Decimal(0), detection_status="observed_zero")
        report = assess_regenerative_repair_empirical_input(document)
        self.assertEqual("measured_complete_for_research_evidence", report["research_completeness"]["evidence_status"])
        self.assertFalse(any(report["readiness"].values()))
        document = copy.deepcopy(self.human_document)
        native_requirement = next(item for item in document["requirements"] if item["role"] == "native_mechanical_reference" and item["mechanical_endpoint_kind"] == "failure_energy_toughness")
        delete_primary_requirement(document, native_requirement)
        self.assert_blocked(document, "mechanical_endpoint_or_native_reference_mismatch")

    def test_unscheduled_infection_and_early_death_events_retain_actual_time(self):
        document = copy.deepcopy(self.human_document)
        source = next(item for item in document["adverse_records"] if item["domain"] == D6)
        event = copy.deepcopy(source)
        event.update(
            adverse_id="TEST-unscheduled-infection-event", scheduled_time=Decimal(2), actual_time=Decimal(2),
            record_timing="unscheduled_event", status_reason="TEST-ONLY unscheduled infection ascertainment at actual event time.",
        )
        for outcome in event["outcomes"]:
            if outcome["outcome"] == "infection":
                outcome.update(status="measured_present", finding="TEST-ONLY measured infection; visible and non-offsetting.")
        for field in empirical.BATCH_FIELDS:
            event[field] = [f"TEST-unscheduled-infection-{field}"]
        document["adverse_records"].append(event)
        report = assess_regenerative_repair_empirical_input(document)
        self.assertEqual("measured_complete_for_research_evidence", report["research_completeness"]["evidence_status"])
        self.assertIn(event["adverse_id"], report["domain_summaries"][D6]["measured_present_adverse_record_ids"])
        self.assertTrue(any(item["adverse_id"] == source["adverse_id"] and item["scheduled_time"] == Decimal(3) for item in report["adverse_assessments"]))
        self.assertFalse(any(report["readiness"].values()))

    def test_early_death_scheduled_denominator_and_unscheduled_event_coexist(self):
        document = copy.deepcopy(self.animal_document)
        organism_id = next(item["organism_id"] for item in document["organisms"] if item["cohort_kind"] == "terminal_mechanics")
        next(item for item in document["organism_dispositions"] if item["organism_id"] == organism_id)["category"] = "early_death"
        site_id = next(item["site_id"] for item in document["wound_sites"] if item["organism_id"] == organism_id)
        next(item for item in document["wound_dispositions"] if item["site_id"] == site_id)["category"] = "early_death"
        for record in document["adverse_records"]:
            if record["organism_id"] == organism_id and record["status"] == "competing_destructive_sampling":
                record["status"] = "competing_early_death"
        source = next(item for item in document["adverse_records"] if item["domain"] == D6 and item["organism_id"] == organism_id)
        event = copy.deepcopy(source)
        event.update(
            adverse_id="TEST-early-death-infection-event", scheduled_time=Decimal(2), actual_time=Decimal(2),
            record_timing="unscheduled_event", status_reason="TEST-ONLY unscheduled infection before prescheduled early-death retention.",
        )
        for outcome in event["outcomes"]:
            if outcome["outcome"] == "infection":
                outcome.update(status="measured_present", finding="TEST-ONLY measured infection before early death.")
        for field in empirical.BATCH_FIELDS:
            event[field] = [f"TEST-early-death-infection-{field}"]
        document["adverse_records"].append(event)
        report = assess_regenerative_repair_empirical_input(document)
        self.assertEqual("measured_complete_for_research_evidence", report["research_completeness"]["evidence_status"])
        self.assertIn(event["adverse_id"], report["domain_summaries"][D6]["measured_present_adverse_record_ids"])

    def test_prospective_nongraft_na_cannot_be_faked_as_measured_absence(self):
        document = copy.deepcopy(self.human_document)
        for record in document["adverse_records"]:
            record["outcomes"].append({"outcome": "graft_loss", "status": "measured_absent", "finding": "TEST-ONLY invalid fake non-graft observation."})
        self.assert_blocked(document, "adverse_outcome_coverage_mismatch")

    def test_persistent_support_inventory_never_satisfies_unassisted_durability(self):
        document = add_persistent_durability(copy.deepcopy(self.human_document))
        report = assess_regenerative_repair_empirical_input(document)
        self.assertEqual("insufficient", report["research_completeness"]["evidence_status"])
        self.assertIn("unassisted_support_not_closed", report["evidence_gates"][D7]["blocking_codes"])
        inventory = report["domain_summaries"][D7]["durability_status_inventory"]
        self.assertTrue(inventory["post_administration_durability_under_persistent_support"]["observation_ids"])
        self.assertTrue(inventory["unassisted_post_support_durability"]["observation_ids"])
        self.assertIsNone(report["durability_origins"]["unassisted_post_support_durability"])
        self.assertTrue(all(item["empirical_status"] == "measured_eligible" for item in report["observation_assessments"] if item["observation_id"].startswith("TEST-persistent-observation")))
        remove_d7_challenge(document, "durability")
        self.assert_blocked(document, "withdrawal_requirement_mirror_missing")

    def test_each_support_removal_has_an_independent_durability_origin(self):
        phase = copy.deepcopy(self.human_document["withdrawal_design"])
        phase["temporary_supports"].append({
            "support_id": "TEST-second-support", "support_kind": "TEST-second-removable-support", "implant_id": None,
            "removal_or_completion_time": Decimal(4), "persistent": False, "provenance": provenance(),
            "rationale": "TEST-ONLY second independent support removal controls the unassisted origin.",
        })
        phase.update(
            temporary_support_removal_time=Decimal(4), post_withdrawal_times=[Decimal(5), Decimal(6)],
            post_withdrawal_elapsed_times=[Decimal(1), Decimal(2)], final_horizon=Decimal(6),
        )
        normalized = empirical._normalize_withdrawal(phase, Decimal(4), self.human_document["intervention"])
        self.assertEqual([Decimal(5), Decimal(6)], normalized["post_withdrawal_times"])
        phase["post_withdrawal_elapsed_times"] = [Decimal(2), Decimal(3)]
        with self.assertRaisesRegex(ValueError, "unassisted durability origin"):
            empirical._normalize_withdrawal(phase, Decimal(4), self.human_document["intervention"])

    def test_design_reporting_inventory_is_required_but_not_guideline_certification(self):
        cases = [
            ("sample_size_rationale_status", "missing_sample_size_rationale"),
            ("allocation_selection_reporting_status", "missing_allocation_selection_reporting"),
        ]
        for field, code in cases:
            with self.subTest(field=field):
                document = copy.deepcopy(self.human_document)
                document["design_reporting"][field] = "incomplete"
                self.assert_blocked(document, code)
        document = copy.deepcopy(self.human_document)
        document["design_reporting"]["stage_blinding_knowledge"]["mechanics"]["reporting_status"] = "incomplete"
        self.assert_blocked(document, "missing_stage_blinding_knowledge")
        document = copy.deepcopy(self.human_document)
        document["design_reporting"]["allocation_independent_counts"]["D1"]["independent_organism_n"] += 1
        self.assert_blocked(document, "design_reporting_count_mismatch")
        self.assertFalse(self.human_report["readiness"]["arrive_2_0_compliance_certified"])
        self.assertFalse(self.human_report["readiness"]["wrahps_compliance_certified"])
        self.assertEqual("scoped_human_reviewer_assessment_only_never_clinical_eligibility", self.human_report["research_completeness"]["human_review_meaning"])

    def test_terminal_selection_and_per_cohort_export_are_explicit(self):
        document = copy.deepcopy(self.animal_document)
        next(item for item in document["organisms"] if item["cohort_kind"] == "terminal_mechanics")["terminal_selection_rule"] = None
        with self.assertRaisesRegex(ValueError, "terminal selection|nonselected terminal"):
            assess_regenerative_repair_empirical_input(document)
        self.assertIn("common_completer_organism_ids_by_cohort", self.animal_report["domain_summaries"][D5])
        self.assertNotIn("final_common_completer_organism_ids", self.animal_report["domain_summaries"][D5])
        allocation = self.animal_report["allocation_conservation"][0]
        self.assertIn("terminal_selected_organism_ids", allocation)
        self.assertIn("terminal_nonselected_organism_ids", allocation)


    def test_iterative_loader_deep_wide_and_nested_duplicate_limits(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for depth in (129, 2000):
                source = root / f"deep-{depth}.json"
                source.write_text("[" * depth + "]" * depth)
                with self.subTest(depth=depth):
                    with self.assertRaisesRegex(ValueError, "nesting exceeds 128"):
                        load_regenerative_repair_empirical_input(source)
            nested_duplicate = root / "nested-duplicate.json"
            nested_duplicate.write_text('{"outer":{"x":1,"x":2}}')
            with self.assertRaisesRegex(ValueError, "duplicate JSON object key"):
                load_regenerative_repair_empirical_input(nested_duplicate)
            wide = root / "wide.json"
            wide.write_text("[" + ",".join("null" for _ in range(101)) + "]")
            with mock.patch.object(empirical, "MAX_JSON_NODES", 100):
                with self.assertRaisesRegex(ValueError, "exceeds 100 nodes"):
                    load_regenerative_repair_empirical_input(wide)
            with mock.patch.object(empirical, "MAX_JSON_NODES", 10_000):
                with self.assertRaisesRegex(ValueError, "nesting exceeds 128"):
                    load_regenerative_repair_empirical_input(root / "deep-2000.json")

    def test_output_preflight_precedes_assessment_and_encoder_rebuild(self):
        with mock.patch.object(empirical, "MAX_OUTPUT_BYTES", 5000):
            with self.assertRaisesRegex(ValueError, "preflight allocation estimate"):
                assess_regenerative_repair_empirical_input(load_regenerative_repair_empirical_input(EXAMPLE_PATH))
        report = assess_regenerative_repair_empirical_input(load_regenerative_repair_empirical_input(EXAMPLE_PATH))
        with mock.patch.object(empirical, "MAX_OUTPUT_BYTES", 5000), mock.patch.object(empirical, "_build_report", side_effect=AssertionError("rebuild should not run")):
            with self.assertRaisesRegex(ValueError, "preflight allocation estimate"):
                encode_regenerative_repair_empirical(report)

    def test_ids_and_issue_budgets_fail_before_mutation(self):
        with mock.patch.object(empirical, "_text", return_value="x") as text_validator:
            with self.assertRaisesRegex(ValueError, "exceeds 1 entries"):
                empirical._ids(["a", "b"], "ids", maximum=1)
            self.assertEqual(0, text_validator.call_count)
        budget = empirical._WorkBudget()
        issues = empirical._Issues(budget)
        issues.add("a", "first")
        issues.add("b", "second")
        with mock.patch.object(empirical, "MAX_BLOCKING_REASONS", 2):
            with self.assertRaisesRegex(ValueError, "blocking reasons"):
                issues.add("c", "third")
        self.assertEqual(2, len(issues.reasons))
        self.assertEqual(2, budget.blocking_reasons)

    def test_repeated_nested_references_charge_before_index_and_graph(self):
        document = copy.deepcopy(self.human_document)
        for observation in document["observations"]:
            observation["assay_batch_ids"] = [f"TEST-alias-{index % 17}" for index in range(9)]
        report = assess_regenerative_repair_empirical_input(document)
        alias_refs = sum(len(item[field]) for item in document["observations"] + document["adverse_records"] for field in empirical.BATCH_FIELDS)
        self.assertGreaterEqual(report["resource_usage"]["independence_alias_references"]["used"], alias_refs)
        with mock.patch.object(empirical, "MAX_GRAPH_WORK", report["resource_usage"]["independence_graph_work"]["used"] - 1), mock.patch.object(empirical._WorkBudget, "charge_index", lambda self, count: None):
            with self.assertRaisesRegex(ValueError, "pre-traversal budget"):
                assess_regenerative_repair_empirical_input(document)

    def test_cli_binary_stdout_under_latin1_and_ascii_subprocesses(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "cafe.json"
            source.write_bytes(encoded(load_regenerative_repair_empirical_input(EXAMPLE_PATH)).replace(b"SYNTHETIC-TEST-ONLY-empty-regenerative-repair-scope", "café-empty-regenerative-repair-scope".encode("utf-8")))
            expected = subprocess.check_output(
                [sys.executable, "-B", "-m", "baseevidence.cli", "assess-regenerative-repair-evidence", "--dataset", str(source)],
                env=dict(os.environ, PYTHONPATH=str(REPO_ROOT / "src"), PYTHONIOENCODING="utf-8"),
            )
            for encoding in ("latin-1", "ascii"):
                with self.subTest(encoding=encoding):
                    target = root / f"report-{encoding}.json"
                    completed = subprocess.run(
                        [sys.executable, "-B", "-m", "baseevidence.cli", "assess-regenerative-repair-evidence", "--dataset", str(source), "--out", str(target)],
                        env=dict(os.environ, PYTHONPATH=str(REPO_ROOT / "src"), PYTHONIOENCODING=encoding), stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
                    )
                    self.assertEqual(0, completed.returncode, completed.stderr.decode("utf-8", "replace"))
                    self.assertEqual(expected, completed.stdout)
                    self.assertEqual(expected, target.read_bytes())
                    direct = subprocess.run(
                        [sys.executable, "-B", "-m", "baseevidence.cli", "assess-regenerative-repair-evidence", "--dataset", str(source)],
                        env=dict(os.environ, PYTHONPATH=str(REPO_ROOT / "src"), PYTHONIOENCODING=encoding), stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
                    )
                    self.assertEqual(0, direct.returncode, direct.stderr.decode("utf-8", "replace"))
                    self.assertEqual(expected, direct.stdout)

    def test_stdout_failure_preserves_published_canonical_output(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "broken-stdout.json"
            broken = mock.Mock()
            broken.buffer.write.side_effect = BrokenPipeError("TEST closed pipe")
            with mock.patch.object(cli_module.sys, "stdout", broken):
                with redirect_stderr(io.StringIO()):
                    with self.assertRaises(SystemExit) as caught:
                        main(["assess-regenerative-repair-evidence", "--dataset", str(EXAMPLE_PATH), "--out", str(target)])
                    self.assertEqual(2, caught.exception.code)
            self.assertTrue(target.exists())
            expected = assess_regenerative_repair_empirical_input(load_regenerative_repair_empirical_input(EXAMPLE_PATH))
            self.assertEqual(encode_regenerative_repair_empirical(expected), target.read_bytes())

    def test_origin_geography_and_human_origin_modality_are_not_interchangeable(self):
        document = copy.deepcopy(self.human_document)
        site = next(item for item in document["wound_sites"] if item["site_role"] == "treated")
        site["geography"]["spatial_targets"].remove("original_wound_center")
        self.assert_blocked(document, "endpoint_geography_mismatch")
        human_origin_requirement = next(item for item in document["requirements"] if item["role"] == "wound_center_origin_and_developmental_morphology")
        human_assay_id = next(item["assay_id"] for item in document["observations"] if item["requirement_id"] == human_origin_requirement["requirement_id"])
        human_assay = next(item for item in document["assays"] if item["assay_id"] == human_assay_id)
        self.assertEqual("human_clinical_origin_evidence", human_assay["origin_evidence_modality"])
        animal_origin_requirement = next(item for item in self.animal_document["requirements"] if item["role"] == "wound_center_origin_and_developmental_morphology")
        animal_assay_id = next(item["assay_id"] for item in self.animal_document["observations"] if item["requirement_id"] == animal_origin_requirement["requirement_id"])
        animal_assay = next(item for item in self.animal_document["assays"] if item["assay_id"] == animal_assay_id)
        self.assertEqual("lineage_tracing", animal_assay["origin_evidence_modality"])

    def test_populated_mechanical_or_barrier_na_cannot_hide_records(self):
        document = copy.deepcopy(self.human_document)
        document["research_scope"]["barrier_function_scope"]["epithelial_water_transport"]["applicable"] = False
        self.assert_blocked(document, "populated_subscope_marked_not_applicable")

    def test_terminal_histology_appendage_and_vascular_neural_schema_paths(self):
        for domain, cohort in ((D2, "terminal_histology"), (D3, "terminal_appendage"), (D4, "terminal_vascular_neural")):
            with self.subTest(domain=domain, cohort=cohort):
                document = copy.deepcopy(self.human_document)
                code = next(code for code, value in empirical.DOMAIN_CODES.items() if value == domain)
                role = next(iter(sorted(empirical.REQUIRED_ROLES[domain])))
                requirement = next(item for item in document["requirements"] if item["domain"] == domain and item["role"] == role)
                requirement.update(cohort_kind=cohort, collection_mode="clinical_tissue", schedule=[{"time": Decimal(3), "phase": "terminal_primary"}])
                document["research_scope"]["schedules"][code][role] = copy.deepcopy(requirement["schedule"])
                normalized = empirical._normalize_requirements([requirement], document["research_scope"])
                self.assertEqual(cohort, normalized[0]["cohort_kind"])
                self.assertEqual("clinical_tissue", normalized[0]["collection_mode"])

    def test_structurally_native_observational_design_does_not_require_randomization(self):
        document = copy.deepcopy(self.human_document)
        document["design_class"] = "human_observational"
        for organism in document["organisms"]:
            organism["randomized"] = False
            organism["exposure_allocation_class"] = "native_uninjured_reference" if organism["arm_id"] == "native_reference" else "observed_injured_clinical_comparator" if organism["arm_id"] == "injured_control" else "observed_clinical_exposure"
        report = assess_regenerative_repair_empirical_input(document)
        self.assertEqual("measured_complete_for_research_evidence", report["research_completeness"]["evidence_status"])
        self.assertEqual("eligible_for_scoped_human_review", report["research_completeness"]["maximum_positive_claim"])
        self.assertFalse(any(report["readiness"].values()))


class Wave26ThirdReauditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.human_document = measured_document("human")
        cls.animal_document = measured_document("animal")

    def assert_blocked(self, document, code):
        report = assess_regenerative_repair_empirical_input(document)
        self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])
        self.assertIn(code, {code for gate in report["evidence_gates"].values() for code in gate["blocking_codes"]})
        return report

    def observational(self, document):
        document = copy.deepcopy(document)
        document["design_class"] = "human_observational"
        for organism in document["organisms"]:
            organism["randomized"] = False
            organism["exposure_allocation_class"] = "native_uninjured_reference" if organism["arm_id"] == "native_reference" else "observed_injured_clinical_comparator" if organism["arm_id"] == "injured_control" else "observed_clinical_exposure"
        return document

    def test_third_reaudit_unassisted_origin_is_max_all_closed_events(self):
        for design in ("animal_in_vivo", "human_interventional", "human_observational"):
            with self.subTest(design=design):
                document = copy.deepcopy(self.animal_document if design == "animal_in_vivo" else self.human_document)
                if design == "human_observational":
                    document = self.observational(document)
                withdrawal = document["withdrawal_design"]
                withdrawal["temporary_supports"][0]["removal_or_completion_time"] = Decimal(2)
                withdrawal["temporary_support_removal_time"] = Decimal(2)
                withdrawal["post_withdrawal_elapsed_times"] = [Decimal(2), Decimal(3)]
                with self.assertRaisesRegex(ValueError, "unassisted durability origin"):
                    assess_regenerative_repair_empirical_input(document)
                withdrawal["post_withdrawal_elapsed_times"] = [Decimal(1), Decimal(2)]
                report = assess_regenerative_repair_empirical_input(document)
                self.assertEqual("measured_complete_for_research_evidence", report["research_completeness"]["evidence_status"])
                self.assertEqual(Decimal(3), report["durability_origins"]["unassisted_post_support_durability"])
                for status in ("ongoing", "unknown"):
                    document = copy.deepcopy(self.animal_document if design == "animal_in_vivo" else self.human_document)
                    if design == "human_observational":
                        document = self.observational(document)
                    document["withdrawal_design"]["administration_cessation_status"] = status
                    report = self.assert_blocked(document, "unassisted_withdrawal_not_closed")
                    self.assertIsNone(report["durability_origins"]["unassisted_post_support_durability"])

    def test_third_reaudit_persistent_support_sets_and_record_mismatches(self):
        for case in ("empty-empty", "empty-nonempty", "nonempty-empty", "adverse-mismatch"):
            with self.subTest(case=case):
                document = add_persistent_durability(copy.deepcopy(self.human_document))
                remove_d7_challenge(document, "durability")
                phase = document["withdrawal_design"]["persistent_support_durability"]
                if case in ("empty-empty", "empty-nonempty"):
                    phase["persistent_support_ids"] = []
                    for record in document["observations"] + document["adverse_records"]:
                        if record.get("persistent_phase_id") == "TEST-persistent-phase":
                            record["persistent_support_ids"] = []
                if case in ("empty-empty", "nonempty-empty"):
                    document["withdrawal_design"]["temporary_supports"] = [item for item in document["withdrawal_design"]["temporary_supports"] if not item["persistent"]]
                    document["withdrawal_design"]["persistent_implant"] = False
                if case == "adverse-mismatch":
                    record = next(item for item in document["adverse_records"] if item["persistent_phase_id"] == "TEST-persistent-phase")
                    record["persistent_support_ids"] = ["TEST-mismatched-support"]
                    self.assert_blocked(document, "persistent_support_identity_mismatch")
                elif case in ("empty-empty", "nonempty-empty"):
                    with self.assertRaisesRegex(ValueError, "present/persistent implant requires"):
                        assess_regenerative_repair_empirical_input(document)
                else:
                    self.assert_blocked(document, "persistent_support_definition_mismatch")

    def test_third_reaudit_d5_all_function_scopes_na_blocks(self):
        document = make_nonmechanical_document(copy.deepcopy(self.human_document))
        for scope in document["research_scope"]["barrier_function_scope"].values():
            scope["applicable"] = False
        for requirement in [item for item in document["requirements"] if item["domain"] == D5]:
            delete_primary_requirement(document, requirement)
        self.assert_blocked(document, "missing_applicable_native_function_scope")

    def test_third_reaudit_support_provenance_and_terminal_event_equality(self):
        document = copy.deepcopy(self.human_document)
        document["withdrawal_design"]["temporary_supports"][0]["provenance"] = provenance("synthetic")
        self.assert_blocked(document, "nonmeasured_support_provenance")
        document = copy.deepcopy(self.animal_document)
        organism = next(item for item in document["organisms"] if item["cohort_kind"] == "terminal_mechanics")
        organism["terminal_selection_time"] = Decimal(3)
        with self.assertRaisesRegex(ValueError, "strictly before"):
            assess_regenerative_repair_empirical_input(document)

    def test_third_reaudit_unknown_third_analysis_denominator_blocks(self):
        document = copy.deepcopy(self.human_document)
        old_id = next(item["organism_id"] for item in document["organisms"] if item["arm_id"] == "treated")
        clone_id = clone_longitudinal_organism(document, old_id, "third-unknown")
        for record in document["observations"]:
            if record["organism_id"] == clone_id:
                record.update(status="unknown", status_reason="TEST-ONLY unknown third analysis unit", native_value=None, detection_status="not_applicable", lod=None, loq=None)
        for record in document["adverse_records"]:
            if record["organism_id"] == clone_id:
                record.update(status="unknown", status_reason="TEST-ONLY unknown third analysis unit", native_ascertainment_denominator=None)
                for outcome in record["outcomes"]:
                    outcome.update(status="unknown", finding=None)
        report = self.assert_blocked(document, "analysis_denominator_insufficient")
        row = next(item for item in report["domain_summaries"][D1]["analysis_denominators"] if item["arm_id"] == "treated" and clone_id in item["missing_or_unknown_organism_ids"])
        self.assertEqual(3, row["allocation_n"])
        self.assertEqual(2, row["analysis_n"])
        self.assertEqual("insufficient", row["analysis_status"])
        self.assertIn(clone_id, row["missing_or_unknown_organism_ids"])

    def test_third_reaudit_analysis_component_floor_all_models(self):
        for design in ("animal_in_vivo", "human_interventional", "human_observational"):
            with self.subTest(design=design):
                document = copy.deepcopy(self.animal_document if design == "animal_in_vivo" else self.human_document)
                if design == "human_observational":
                    document = self.observational(document)
                units = sorted((item for item in document["organisms"] if item["arm_id"] == "treated" and item["cohort_kind"] == "longitudinal"), key=lambda item: item["organism_id"])
                units[1]["assignment_component_id"] = units[0]["assignment_component_id"]
                report = self.assert_blocked(document, "analysis_denominator_insufficient")
                row = next(item for item in report["domain_summaries"][D1]["analysis_denominators"] if item["arm_id"] == "treated" and item["analysis_n"] == 2)
                self.assertEqual(1, row["analysis_independent_component_n"])
                self.assertEqual("insufficient", row["analysis_status"])

    def test_third_reaudit_primary_terminal_allocation_is_time_specific(self):
        report = assess_regenerative_repair_empirical_input(copy.deepcopy(self.animal_document))
        for time in (Decimal(3), Decimal(4), Decimal(5)):
            rows = [item for item in report["domain_summaries"][D5 if time == 3 else D7]["analysis_denominators"] if item["arm_id"] == "treated" and item["time"] == time and item["role"] in empirical.MECHANICAL_ENDPOINT_BY_ROLE]
            self.assertTrue(rows)
            for row in rows:
                self.assertEqual(2, row["allocation_n"])
                self.assertEqual(2, row["analysis_n"])
                self.assertEqual([], row["explicitly_excluded_organism_ids"])
                self.assertEqual("complete", row["analysis_status"])

    def test_third_reaudit_missing_statuses_are_not_exclusions(self):
        for status in ("not_assessed", "unknown", "unevaluable", "conflicting"):
            with self.subTest(status=status):
                document = copy.deepcopy(self.human_document)
                observation = document["observations"][0]
                observation.update(status=status, status_reason="TEST-ONLY missing unknown value", native_value=None, detection_status="not_applicable", lod=None, loq=None)
                report = assess_regenerative_repair_empirical_input(document)
                row = next(item for item in report["domain_summaries"][observation["domain"]]["requirement_time_accounting"] if observation["observation_id"] in item["record_ids"])
                self.assertEqual("missing_or_unknown", row["analysis_inclusion_status"])
                denominator = next(item for item in report["domain_summaries"][observation["domain"]]["analysis_denominators"] if item["requirement_id"] == observation["requirement_id"] and item["time"] == observation["scheduled_time"])
                self.assertIn(observation["organism_id"], denominator["missing_or_unknown_organism_ids"])
                self.assertNotIn(observation["organism_id"], denominator["explicitly_excluded_organism_ids"])

    def test_third_reaudit_cutaneous_anatomy_and_empty_adverse_scope(self):
        for target in ("target", "stratum", "site"):
            with self.subTest(target=target):
                document = copy.deepcopy(self.human_document)
                if target == "target":
                    document["target_scope"]["target_region"] = "periodontal"
                elif target == "stratum":
                    document["strata"][0]["anatomical_site"] = "periodontal"
                else:
                    document["wound_sites"][0]["anatomical_site"] = "periodontal"
                with self.assertRaisesRegex(ValueError, "cutaneous"):
                    assess_regenerative_repair_empirical_input(document)
        document = copy.deepcopy(self.human_document)
        for scope in document["research_scope"]["adverse_outcome_scope"].values():
            scope["applicable"] = False
        for record in document["adverse_records"]:
            record["outcomes"] = []
        report = self.assert_blocked(document, "empty_applicable_adverse_outcome_scope")
        self.assertIn("empty_adverse_ascertainment", {code for gate in report["evidence_gates"].values() for code in gate["blocking_codes"]})
        document = copy.deepcopy(self.human_document)
        document["intervention"]["graft_or_flap_present"] = True
        self.assert_blocked(document, "graft_scope_design_state_mismatch")

    def test_third_reaudit_preflight_and_string_bounds(self):
        document = copy.deepcopy(self.human_document)
        extra_sites = []
        extra_dispositions = []
        dispositions = {item["site_id"]: item for item in document["wound_dispositions"]}
        for site in list(document["wound_sites"]):
            clone = copy.deepcopy(site)
            clone["site_id"] += "-nested"
            extra_sites.append(clone)
            disposition = copy.deepcopy(dispositions[site["site_id"]])
            disposition["site_id"] = clone["site_id"]
            extra_dispositions.append(disposition)
        document["wound_sites"].extend(extra_sites)
        document["wound_dispositions"].extend(extra_dispositions)
        document["observations"] = []
        document["adverse_records"] = []
        step = Decimal(2) / Decimal(128)
        times = [Decimal(3) + step * index for index in range(1, 129)]
        document["withdrawal_design"]["post_withdrawal_times"] = times
        document["withdrawal_design"]["post_withdrawal_elapsed_times"] = [step * index for index in range(1, 129)]
        for requirement in document["requirements"]:
            if requirement["domain"] == D7 and requirement["challenge_kind"] == "durability":
                requirement["schedule"] = [{"time": item, "phase": "post_withdrawal"} for item in times]
        self.assertGreater(empirical._preflight_serialized_ceiling(document), empirical.MAX_OUTPUT_BYTES)
        with mock.patch.object(empirical, "_normalize_base_registries", side_effect=AssertionError("must not construct")):
            with self.assertRaisesRegex(ValueError, "preflight allocation estimate"):
                assess_regenerative_repair_empirical_input(document)
        with mock.patch.object(empirical, "MAX_JSON_STRING_CHARS", 4):
            with self.assertRaisesRegex(ValueError, "decoded string exceeds 4"):
                empirical._bounded_json_loads(b'{"value":"abcde"}')
        with mock.patch.object(empirical, "MAX_JSON_KEY_CHARS", 2):
            with self.assertRaisesRegex(ValueError, "decoded string exceeds 2"):
                empirical._bounded_json_loads(b'{"long":1}')

    def test_third_reaudit_cli_tamper_and_racing_replacement(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "tampered.json"
            real_write = cli_module._write_exclusive

            def writer(path, data):
                real_write(path, data)
                Path(path).write_bytes(b"POST-SUCCESS-TAMPER\n")

            raw, stderr = io.BytesIO(), io.StringIO()
            stdout = io.TextIOWrapper(raw, encoding="utf-8")
            with mock.patch.object(cli_module, "_write_exclusive", side_effect=writer), \
                    mock.patch.object(cli_module.sys, "stdout", stdout), \
                    mock.patch.object(cli_module.sys, "stderr", stderr), \
                    self.assertRaises(SystemExit) as caught:
                main(["assess-regenerative-repair-evidence", "--dataset", str(EXAMPLE_PATH), "--out", str(target)])
            stdout.flush()
            self.assertEqual(2, caught.exception.code)
            self.assertFalse(target.exists())
            self.assertEqual(b"", raw.getvalue())
            self.assertFalse(any(temporary.name.startswith(f".{target.name}.tmp-") for temporary in target.parent.iterdir()))

            raced = Path(directory) / "raced.json"
            winner = b"SYNTHETIC TEST-ONLY racer replacement after link\n"
            real_pass = cli_module._native_verification_pass
            calls = {"n": 0}

            def racing_pass(*args, **kwargs):
                result = real_pass(*args, **kwargs)
                calls["n"] += 1
                if calls["n"] == 1:
                    raced.unlink()
                    raced.write_bytes(winner)
                return result

            raw2, stderr2 = io.BytesIO(), io.StringIO()
            stdout2 = io.TextIOWrapper(raw2, encoding="utf-8")
            with mock.patch.object(cli_module, "_native_verification_pass", side_effect=racing_pass), \
                    mock.patch.object(cli_module.sys, "stdout", stdout2), \
                    mock.patch.object(cli_module.sys, "stderr", stderr2), \
                    self.assertRaises(SystemExit) as raced_caught:
                main(["assess-regenerative-repair-evidence", "--dataset", str(EXAMPLE_PATH), "--out", str(raced)])
            stdout2.flush()
            self.assertEqual(2, raced_caught.exception.code)
            self.assertEqual(b"", raw2.getvalue())
            self.assertEqual(winner, raced.read_bytes())
            self.assertFalse(any(temporary.name.startswith(f".{raced.name}.tmp-") for temporary in raced.parent.iterdir()))

            broken_target = Path(directory) / "broken-pipe.json"
            broken = mock.Mock()
            broken.buffer.write.side_effect = BrokenPipeError("TEST closed pipe")
            with mock.patch.object(cli_module.sys, "stdout", broken), \
                    mock.patch.object(cli_module.sys, "stderr", io.StringIO()), \
                    self.assertRaises(SystemExit) as broken_caught:
                main(["assess-regenerative-repair-evidence", "--dataset", str(EXAMPLE_PATH), "--out", str(broken_target)])
            self.assertEqual(2, broken_caught.exception.code)
            self.assertTrue(broken_target.exists())
            self.assertFalse(any(temporary.name.startswith(f".{broken_target.name}.tmp-") for temporary in broken_target.parent.iterdir()))


class Wave26FinalAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.human_document = measured_document("human")

    def test_final_implant_lifecycle_and_post_removal_origin(self):
        document = enable_implant_adverse_scope(copy.deepcopy(self.human_document))
        document["intervention"]["implant_state"] = "present"
        document["withdrawal_design"]["persistent_implant"] = False
        with self.assertRaisesRegex(ValueError, "present/persistent implant requires"):
            assess_regenerative_repair_empirical_input(document)
        document = copy.deepcopy(self.human_document)
        document["withdrawal_design"]["persistent_implant"] = True
        with self.assertRaisesRegex(ValueError, "implant absent"):
            assess_regenerative_repair_empirical_input(document)
        document = enable_implant_adverse_scope(copy.deepcopy(self.human_document))
        document["intervention"]["implant_state"] = "removed"
        with self.assertRaisesRegex(ValueError, "removed implant requires"):
            assess_regenerative_repair_empirical_input(document)
        document = make_removed_implant_document(copy.deepcopy(self.human_document))
        report = assess_regenerative_repair_empirical_input(document)
        self.assertEqual("measured_complete_for_research_evidence", report["research_completeness"]["evidence_status"])
        self.assertEqual(Decimal(3), report["durability_origins"]["unassisted_post_support_durability"])
        self.assertFalse(any(report["readiness"].values()))
        document = add_persistent_durability(copy.deepcopy(self.human_document))
        remove_d7_challenge(document, "durability")
        report = assess_regenerative_repair_empirical_input(document)
        self.assertTrue(all(item["empirical_status"] == "measured_eligible" for item in report["observation_assessments"] if item["observation_id"].startswith("TEST-persistent-observation")))

    def test_final_cli_same_inode_overwrite_is_detected_before_stdout(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "during-read.json"
            real_read = cli_module.os.read

            def tamper_after_chunk(fd, size):
                data = real_read(fd, size)
                if size > 1 and len(data) > 1:
                    target.write_bytes(b"X" * len(data))
                return data

            raw, stderr = io.BytesIO(), io.StringIO()
            stdout = io.TextIOWrapper(raw, encoding="utf-8")
            with mock.patch.object(cli_module.os, "read", side_effect=tamper_after_chunk), \
                    mock.patch.object(cli_module.sys, "stdout", stdout), \
                    mock.patch.object(cli_module.sys, "stderr", stderr), \
                    self.assertRaises(SystemExit) as caught:
                main(["assess-regenerative-repair-evidence", "--dataset", str(EXAMPLE_PATH), "--out", str(target)])
            stdout.flush()
            self.assertEqual(2, caught.exception.code)
            self.assertEqual(b"", raw.getvalue())
            self.assertFalse(target.exists())
            self.assertFalse(any(temporary.name.startswith(f".{target.name}.tmp-") for temporary in target.parent.iterdir()))

    def test_final_absent_boolean_and_removed_identity_contradictions(self):
        document = copy.deepcopy(self.human_document)
        document["intervention"]["implant_present"] = True
        with self.assertRaisesRegex(ValueError, "absent.*contradictory"):
            assess_regenerative_repair_empirical_input(document)
        document = make_removed_implant_document(copy.deepcopy(self.human_document))
        document["withdrawal_design"]["implant_removal_event"]["implant_id"] = "TEST-other-implant"
        with self.assertRaisesRegex(ValueError, "exact implant identity"):
            assess_regenerative_repair_empirical_input(document)

    def test_final_present_persistent_removal_exclusivity_all_models(self):
        for design in ("animal_in_vivo", "human_interventional", "human_observational"):
            with self.subTest(design=design):
                document = add_persistent_durability(measured_document("animal" if design == "animal_in_vivo" else "human"))
                if design == "human_observational":
                    document["design_class"] = "human_observational"
                    for organism in document["organisms"]:
                        organism["randomized"] = False
                        organism["exposure_allocation_class"] = "native_uninjured_reference" if organism["arm_id"] == "native_reference" else "observed_injured_clinical_comparator" if organism["arm_id"] == "injured_control" else "observed_clinical_exposure"
                remove_d7_challenge(document, "durability")
                for state in ("present", "persistent"):
                    document["intervention"]["implant_state"] = state
                    document["withdrawal_design"]["implant_removal_event"] = {
                        "event_id": f"TEST-{state}-removal-contradiction", "implant_id": "TEST-implant-1", "removal_time": Decimal(3),
                        "provenance": provenance(), "rationale": "TEST-ONLY present/persistent state simultaneously declares removal.",
                    }
                    with self.assertRaisesRegex(ValueError, "cannot declare an implant-removal event"):
                        assess_regenerative_repair_empirical_input(document)
                    requirement = next(item for item in document["requirements"] if item["domain"] == D7 and item["challenge_kind"] == "persistent_durability")
                    for registry, identifier in (("observations", "observation"), ("adverse_records", "adverse")):
                        record = next(item for item in document[registry] if item["domain"] == D7 and item["durability_status"] == "post_administration_durability_under_persistent_support")
                        codes = {code for code, _ in empirical._durability_episode_issues(record, requirement, document["withdrawal_design"], f"TEST-{design}-{state}-{identifier}")}
                        self.assertIn("implant_lifecycle_observation_after_removal", codes)


class RegenerativeRepairNativeOutputPublicationTests(
    NativeOutputPublicationRegressionMixin, unittest.TestCase
):
    native_command = "assess-regenerative-repair-evidence"
    native_dataset = EXAMPLE_PATH
    native_temporary_prefix = ""


if __name__ == "__main__":
    unittest.main()
