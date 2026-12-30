import copy
import hashlib
import importlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr
from decimal import Decimal, localcontext
from pathlib import Path
from unittest import mock

from baseevidence import cli as cli_module
from baseevidence import combination_interaction_empirical as empirical
from baseevidence.cli import main
from baseevidence.combination_interaction_empirical import (
    D1,
    D2,
    D3,
    D4,
    D5,
    DOMAIN_LEDGER_KEYS,
    EMPIRICAL_DOMAINS,
    INPUT_SCHEMA_ID,
    SCHEMA_ID,
    assess_combination_interaction_empirical_input,
    encode_combination_interaction_empirical,
    load_combination_interaction_empirical_input,
)

try:
    from tests._ledger_test_helpers import ARTIFACT_REQUEST_PINS, NATIVE_DEMO_INPUT_PINS
except ModuleNotFoundError:
    from _ledger_test_helpers import ARTIFACT_REQUEST_PINS, NATIVE_DEMO_INPUT_PINS

REPO_ROOT = Path(__file__).resolve().parents[1]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
_CLI_WIRING_MOD = sys.modules.get("test_cli_wiring") or importlib.import_module("tests.test_cli_wiring")
NativeOutputPublicationRegressionMixin = _CLI_WIRING_MOD.NativeOutputPublicationRegressionMixin

EXAMPLE_PATH = REPO_ROOT / "examples" / "combination_interaction_empirical_demo.json"
TEST_ORGAN_IDS = ["TEST-organ-1", "TEST-organ-2"]
DEMO_INPUT_SIZE = 10697
DEMO_INPUT_SHA256 = NATIVE_DEMO_INPUT_PINS["combination_interaction_empirical_demo.json"]
DEMO_REPORT_SIZE = 39365
DEMO_REPORT_SHA256 = ARTIFACT_REQUEST_PINS["combination_interaction_empirical.json"]


def provenance(kind="measured"):
    return {
        "record_kind": kind,
        "source_description": f"TEST-ONLY wholly invented declared {kind} provenance; no biological record exists.",
        "source_locator": f"TEST-ONLY://invented/combination-interaction/{kind}",
    }


def reverse_arrays(value):
    if isinstance(value, dict):
        return {key: reverse_arrays(value[key]) for key in reversed(list(value))}
    if isinstance(value, list):
        return [reverse_arrays(item) for item in reversed(value)]
    return value


ASSAY_SPECS = {
    "design_audit": dict(
        endpoint_kind="design_audit", measurement_class="design_audit", system_context="in_vivo",
        matrix="other_in_vivo_matrix", method="TEST declared audit", unit="audit_status",
        quantitative=False, lod=None, loq=None, sensitivity_declared=True, qualified=True,
        blinded=True, multi_organ=False, qc_profile="design_audit",
    ),
    "exposure_timeline": dict(
        endpoint_kind="exposure_timeline", measurement_class="categorical", system_context="in_vivo",
        matrix="other_in_vivo_matrix", method="TEST declared timeline audit", unit="timeline_state",
        quantitative=False, lod=None, loq=None, sensitivity_declared=True, qualified=True,
        blinded=True, multi_organ=False, qc_profile="exposure_timeline",
    ),
    "systemic_exposure": dict(
        endpoint_kind="systemic_exposure", measurement_class="quantitative", system_context="in_vivo",
        matrix="plasma_serum_blood", method="TEST declared systemic exposure assay", unit="concentration_units",
        quantitative=True, lod=Decimal(1), loq=Decimal(2), sensitivity_declared=True, qualified=True,
        blinded=True, multi_organ=False, qc_profile="exposure_pk",
    ),
    "target_site_exposure": dict(
        endpoint_kind="target_site_exposure", measurement_class="quantitative", system_context="in_vivo",
        matrix="target_tissue", method="TEST declared target-site exposure assay", unit="concentration_units",
        quantitative=True, lod=Decimal(1), loq=Decimal(2), sensitivity_declared=True, qualified=True,
        blinded=True, multi_organ=False, qc_profile="exposure_pk",
    ),
    "pk_toxicokinetic": dict(
        endpoint_kind="pk_toxicokinetic", measurement_class="quantitative", system_context="in_vivo",
        matrix="plasma_serum_blood", method="TEST declared matrix/time PK assay", unit="concentration_units",
        quantitative=True, lod=Decimal(1), loq=Decimal(2), sensitivity_declared=True, qualified=True,
        blinded=True, multi_organ=False, qc_profile="exposure_pk",
    ),
    "pd_target_engagement": dict(
        endpoint_kind="pd_target_engagement", measurement_class="quantitative", system_context="in_vivo",
        matrix="target_tissue", method="TEST declared PD/target assay", unit="pd_signal_units",
        quantitative=True, lod=Decimal(1), loq=Decimal(2), sensitivity_declared=True, qualified=True,
        blinded=True, multi_organ=False, qc_profile="exposure_pd",
    ),
    "cross_target": dict(
        endpoint_kind="cross_target", measurement_class="quantitative", system_context="in_vivo",
        matrix="multi_organ_tissue", method="TEST declared cross-target assay", unit="signal_units",
        quantitative=True, lod=Decimal(1), loq=Decimal(2), sensitivity_declared=True, qualified=True,
        blinded=True, multi_organ=True, qc_profile="exposure_cross_target",
    ),
    "genome_integrity": dict(
        endpoint_kind="genome_integrity", measurement_class="quantitative", system_context="in_vivo",
        matrix="genomic_dna", method="TEST declared genome integrity panel", unit="variant_fraction_units",
        quantitative=True, lod=Decimal(1), loq=Decimal(2), sensitivity_declared=True, qualified=True,
        blinded=True, multi_organ=True, qc_profile="genome_integrity",
    ),
    "clonal_tracking": dict(
        endpoint_kind="clonal_tracking", measurement_class="quantitative", system_context="in_vivo",
        matrix="genomic_dna", method="TEST declared clone tracking assay", unit="clone_fraction_units",
        quantitative=True, lod=Decimal(1), loq=Decimal(2), sensitivity_declared=True, qualified=True,
        blinded=True, multi_organ=True, qc_profile="clonal_tracking",
    ),
    "tumor_pathology": dict(
        endpoint_kind="tumor_pathology", measurement_class="pathology", system_context="in_vivo",
        matrix="multi_organ_tissue", method="TEST declared tumor surveillance pathology", unit="pathology_finding",
        quantitative=False, lod=Decimal(1), loq=None, sensitivity_declared=True, qualified=True,
        blinded=True, multi_organ=True, qc_profile="tumor_pathology",
    ),
    "blinded_pathology": dict(
        endpoint_kind="blinded_pathology", measurement_class="pathology", system_context="in_vivo",
        matrix="multi_organ_tissue", method="TEST declared blinded multi-organ pathology", unit="pathology_finding",
        quantitative=False, lod=Decimal(1), loq=None, sensitivity_declared=True, qualified=True,
        blinded=True, multi_organ=True, qc_profile="blinded_pathology",
    ),
    "adverse_outcome": dict(
        endpoint_kind="adverse_outcome", measurement_class="event", system_context="in_vivo",
        matrix="other_in_vivo_matrix", method="TEST declared multi-system adverse ascertainment", unit="clinical_event",
        quantitative=False, lod=None, loq=None, sensitivity_declared=True, qualified=True,
        blinded=True, multi_organ=True, qc_profile="adverse_outcome",
    ),
    "cessation_persistence": dict(
        endpoint_kind="cessation_persistence", measurement_class="categorical", system_context="in_vivo",
        matrix="other_in_vivo_matrix", method="TEST declared persistence assay", unit="persistence_state",
        quantitative=False, lod=None, loq=None, sensitivity_declared=True, qualified=True,
        blinded=True, multi_organ=False, qc_profile="cessation_persistence",
    ),
    "withdrawal_outcome": dict(
        endpoint_kind="withdrawal_outcome", measurement_class="categorical", system_context="in_vivo",
        matrix="other_in_vivo_matrix", method="TEST declared withdrawal outcome assay", unit="withdrawal_state",
        quantitative=False, lod=None, loq=None, sensitivity_declared=True, qualified=True,
        blinded=True, multi_organ=False, qc_profile="withdrawal_outcome",
    ),
    "rechallenge_outcome": dict(
        endpoint_kind="rechallenge_outcome", measurement_class="categorical", system_context="in_vivo",
        matrix="other_in_vivo_matrix", method="TEST declared rechallenge outcome assay", unit="rechallenge_state",
        quantitative=False, lod=None, loq=None, sensitivity_declared=True, qualified=True,
        blinded=True, multi_organ=False, qc_profile="rechallenge_outcome",
    ),
    "late_surveillance": dict(
        endpoint_kind="late_surveillance", measurement_class="pathology", system_context="in_vivo",
        matrix="multi_organ_tissue", method="TEST declared late-onset surveillance", unit="late_onset_finding",
        quantitative=False, lod=Decimal(1), loq=None, sensitivity_declared=True, qualified=True,
        blinded=True, multi_organ=True, qc_profile="late_surveillance",
    ),
}

ASSAY_BY_ENDPOINT = {
    "design_audit": "design_audit",
    "exposure_timeline": "exposure_timeline",
    "systemic_exposure": "systemic_exposure",
    "target_site_exposure": "target_site_exposure",
    "pk_toxicokinetic": "pk_toxicokinetic",
    "pd_target_engagement": "pd_target_engagement",
    "cross_target": "cross_target",
    "genome_integrity": "genome_integrity",
    "clonal_tracking": "clonal_tracking",
    "tumor_pathology": "tumor_pathology",
    "blinded_pathology": "blinded_pathology",
    "adverse_outcome": "adverse_outcome",
    "cessation_persistence": "cessation_persistence",
    "withdrawal_outcome": "withdrawal_outcome",
    "rechallenge_outcome": "rechallenge_outcome",
    "late_surveillance": "late_surveillance",
}


def _assay_semantics(endpoint_kind):
    compartment = {
        "exposure_timeline": "not_applicable", "systemic_exposure": "systemic", "pk_toxicokinetic": "systemic",
        "target_site_exposure": "target_site", "pd_target_engagement": "target_site", "cross_target": "multi_organ",
    }.get(endpoint_kind, "not_applicable")
    detectable = {
        "genome_integrity": ["molecular_lesion"], "clonal_tracking": ["clonal_expansion"],
        "tumor_pathology": ["pathology_confirmed_neoplasia"], "blinded_pathology": ["pathology_confirmed_neoplasia"],
        "late_surveillance": ["pathology_confirmed_neoplasia"], "pd_target_engagement": ["pd_target_engagement"],
        "adverse_outcome": ["protocol_system_coverage", "direct_function_mortality", "unexpected_adverse_occurrence"],
    }.get(endpoint_kind, ["exposure_or_pharmacology"] if endpoint_kind in empirical.D2_ENDPOINT_KINDS else ["not_applicable"])
    covered = list(TEST_ORGAN_IDS) if endpoint_kind in {
        "genome_integrity", "clonal_tracking", "tumor_pathology", "blinded_pathology", "late_surveillance",
    } else []
    return {
        "compartment": compartment, "detectable_kinds": detectable,
        "measured_moieties": ["parent"] if endpoint_kind == "pk_toxicokinetic" else ["not_applicable"],
        "resolution": "TEST-ONLY declared assay-specific detectable-kind/resolution/LOD coverage; unverified.",
        "covered_organ_tissue_ids": covered,
    }


def _role_schedule(domain, role):
    if domain == D1:
        return [{"time": Decimal(0), "phase": "baseline"}]
    if domain == D2:
        return [{"time": Decimal(1), "phase": "on_exposure"}]
    if domain == D3:
        if role == "baseline_genome_integrity":
            return [{"time": Decimal(0), "phase": "baseline"}]
        if role == "longitudinal_genome_integrity":
            return [{"time": Decimal(2), "phase": "on_exposure"}]
        if role == "clonal_emergence_and_expansion":
            return [{"time": Decimal(4), "phase": "post_cessation"}]
        return [{"time": Decimal(7), "phase": "terminal"}]
    if domain == D4:
        return [{"time": Decimal(2), "phase": "on_exposure"}]
    if role == "actual_cessation_and_exposure_persistence":
        return [{"time": Decimal(4), "phase": "post_cessation"}]
    if role == "post_cessation_resolution_recurrence":
        return [{"time": Decimal(4), "phase": "post_cessation"}, {"time": Decimal(5), "phase": "post_cessation"}]
    if role == "rechallenge_response":
        return [{"time": Decimal("6.5"), "phase": "rechallenge"}]
    return [{"time": Decimal(5), "phase": "late_surveillance"}]


def _observation_values(domain, role, assay, arm, unit_index):
    values = {
        "status": "measured", "status_reason": None, "detection_status": "assessed",
        "native_value": None, "native_text": "TEST-ONLY declared measured-looking record; unverified.",
        "lod": assay["lod"], "loq": assay["loq"], "event_count": None, "latency_time": None,
        "metastasis_present": None, "cause_attribution": None,
        "evidence_layer": "not_applicable", "disease_temporality": "not_applicable", "evaluation_context": "protocol_scheduled",
        "rechallenge_evidence_role": "not_applicable", "pathology_confirmation_status": "not_applicable", "organism_incidence_status": "not_applicable",
        "baseline_prevalence_status": "not_applicable", "organ_tissue_ids": [],
        "technical_artifact_kind": "none", "technical_artifact_count": 0,
    }
    if domain == D2 and role not in ("exposure_timeline_and_overlap",):
        values.update(detection_status="positive", native_value=Decimal(3), native_text=None)
    elif domain == D3 and role in ("baseline_genome_integrity", "longitudinal_genome_integrity", "clonal_emergence_and_expansion"):
        values.update(detection_status="observed_zero", native_value=Decimal(0), native_text=None)
    elif domain == D3 and role == "tumor_incidence_latency_multiplicity":
        values.update(
            detection_status="negative", native_text="TEST-ONLY no tumor detected; absence is not zero risk.",
            event_count=0, latency_time=None,
        )
    elif domain == D3 and role == "blinded_multi_organ_pathology_metastasis_and_cause":
        values.update(
            detection_status="negative", native_text="TEST-ONLY blinded multi-organ pathology without detected lesion.",
            metastasis_present=False, cause_attribution="TEST-ONLY no cause attribution; unverified.",
        )
    elif domain == D5 and role == "rechallenge_response":
        values.update(rechallenge_evidence_role="eligible_naive_rechallenge")
    elif domain == D5 and role == "late_onset_surveillance":
        values.update(detection_status="negative", native_text="TEST-ONLY no late-onset finding detected; not zero risk.")
    if domain == D3:
        layer = {
            "baseline_genome_integrity": "molecular_lesion", "longitudinal_genome_integrity": "molecular_lesion",
            "clonal_emergence_and_expansion": "clone",
        }.get(role, "pathology_confirmed_neoplasia")
        values.update(evidence_layer=layer, organ_tissue_ids=list(TEST_ORGAN_IDS))
        if role in ("tumor_incidence_latency_multiplicity", "blinded_multi_organ_pathology_metastasis_and_cause"):
            values.update(
                disease_temporality="incident", baseline_prevalence_status="absent",
                pathology_confirmation_status="confirmed_negative", organism_incidence_status="negative",
            )
    elif domain == D5 and role == "late_onset_surveillance":
        values.update(
            evidence_layer="pathology_confirmed_neoplasia", disease_temporality="incident",
            baseline_prevalence_status="absent", pathology_confirmation_status="confirmed_negative",
            organ_tissue_ids=list(TEST_ORGAN_IDS),
        )
    return values


def _arm_specs(model_class, design_class, design_structure):
    observational = design_class == "human_observational"
    if design_structure == "within_unit_crossover":
        arms = [
            ("single_A", "A", None, ["A"], "researcher_assigned"),
            ("single_B", "B", None, ["B"], "researcher_assigned"),
            ("combination_AB", "AB", None, ["A", "B"], "researcher_assigned"),
            ("negative_control", "none", "vehicle", [], "researcher_assigned"),
            ("positive_hazard_control", "none", "positive_hazard", [], "researcher_assigned"),
        ]
    elif observational:
        arms = [
            ("single_A", "A", None, ["A"], "observed_exposure"),
            ("single_B", "B", None, ["B"], "observed_exposure"),
            ("combination_AB", "AB", None, ["A", "B"], "observed_exposure"),
            ("unexposed_reference", "none", "unexposed_reference", [], "observed_exposure"),
        ]
    else:
        arms = [
            ("single_A", "A", None, ["A"], "researcher_assigned"),
            ("single_B", "B", None, ["B"], "researcher_assigned"),
            ("combination_AB", "AB", None, ["A", "B"], "researcher_assigned"),
            ("negative_control", "none", "vehicle", [], "researcher_assigned"),
            ("positive_hazard_control", "none", "positive_hazard", [], "researcher_assigned"),
        ]
    return arms


def measured_document(
    model_class="animal", design_class=None, design_structure="factorial_parallel", strata_count=1,
    *, persistent=False, claim_target="interaction_departure", additional_adverse_categories=(), units_per_arm=2,
):
    """Wholly invented TEST-ONLY complete fixture; measured labels are not biology."""
    if design_class is None:
        design_class = "animal_in_vivo" if model_class == "animal" else "human_interventional"
    if model_class == "animal" and design_class != "animal_in_vivo":
        raise ValueError("bad animal design")
    if model_class == "human" and design_class not in ("human_observational", "human_interventional"):
        raise ValueError("bad human design")
    observational = design_class == "human_observational"
    if observational and design_structure == "factorial_parallel":
        design_structure = "observational_exposure_groups"
    animal = model_class == "animal"
    crossover = design_structure == "within_unit_crossover"
    species = f"TEST-ONLY-invented-{model_class}-species"
    model_id = f"TEST-ONLY-invented-{model_class}-model"
    population_id = f"TEST-ONLY-invented-{model_class}-population"
    time_origin_id = "TEST-time-origin"
    max_followup = Decimal(7)
    arms_spec = _arm_specs(model_class, design_class, design_structure)
    arm_roles = [item[0] for item in arms_spec]
    strata = [
        {
            "stratum_id": f"TEST-stratum-{index}", "cohort_id": f"TEST-cohort-{index}",
            "species_id": species, "model_id": model_id, "population_id": population_id,
            "sex": "TEST-declared-sex", "age_or_stage": "TEST-declared-age-stage",
            "comorbidity": f"TEST-declared-comorbidity-{index}", "setting": "TEST-declared-setting",
            "provenance": provenance(),
            "description": "TEST-ONLY exact species/model/population stratum; no pooling across strata.",
        }
        for index in range(1, strata_count + 1)
    ]
    observational_design = None
    if observational:
        observational_design = {
            "design_type": "incident_new_user_cohort", "new_user_or_incident": True,
            "design_rationale": "TEST-ONLY incident/new-user observational design; not causal.",
            "exposure_window_definition": "TEST-ONLY exact per-arm exposure window relative to the report time origin.",
            "adherence_assessed": True, "adherence_method": "TEST-ONLY declared adherence ascertainment.",
            "cointervention_assessed": True, "cointervention_method": "TEST-ONLY declared cointervention ascertainment.",
            "confounding_control_assessed": True, "confounding_method": "TEST-ONLY declared confounder-control plan.",
            "immortal_time_bias_handled": True, "immortal_time_method": "TEST-ONLY declared landmark/new-user alignment.",
            "depletion_of_susceptibles_handled": True,
            "depletion_of_susceptibles_method": "TEST-ONLY declared depletion-of-susceptibles handling; not causal.",
            "target_trial_emulation_declared": False,
            "target_trial_emulation_method": "TEST-ONLY no target-trial emulation claimed for this incident-new-user fixture.",
            "self_controlled_rationale": "TEST-ONLY not a self-controlled design; no self-controlled claim.",
            "provenance": provenance(),
            "description": "TEST-ONLY observational design fields; unverified and not causal.",
        }
    assignment_components = []
    units = []
    arms = []
    components_by_stratum = {}
    for stratum_index, stratum in enumerate(strata, 1):
        stratum_id = stratum["stratum_id"]
        cohort_id = stratum["cohort_id"]
        if animal:
            if crossover:
                unit_ids = [f"TEST-unit-s{stratum_index}-common-{unit_index}" for unit_index in range(1, units_per_arm + 1)]
            else:
                unit_ids = [
                    f"TEST-unit-s{stratum_index}-{role}-{unit_index}" for role in arm_roles for unit_index in range(1, units_per_arm + 1)
                ]
            for unit_id in unit_ids:
                component_id = f"TEST-cage-s{stratum_index}-{unit_id}"
                assignment_components.append({
                    "component_id": component_id, "component_kind": "cage", "clusters_units": True,
                    "provenance": provenance(),
                    "description": "TEST-ONLY independent cage/husbandry component; shared cages would collapse n.",
                })
                components_by_stratum.setdefault(stratum_id, {})[unit_id] = [component_id]
        else:
            site_id = f"TEST-site-s{stratum_index}"
            assignment_components.append({
                "component_id": site_id, "component_kind": "site", "clusters_units": False,
                "provenance": provenance(),
                "description": "TEST-ONLY human site assignment component; not a replicate cluster.",
            })
            if crossover:
                unit_ids = [f"TEST-unit-s{stratum_index}-common-{unit_index}" for unit_index in range(1, units_per_arm + 1)]
            else:
                unit_ids = [
                    f"TEST-unit-s{stratum_index}-{role}-{unit_index}" for role in arm_roles for unit_index in range(1, units_per_arm + 1)
                ]
            for unit_id in unit_ids:
                components_by_stratum.setdefault(stratum_id, {})[unit_id] = [site_id]
        for unit_id in unit_ids:
            units.append({
                "unit_id": unit_id, "stratum_id": stratum_id, "cohort_id": cohort_id,
                "time_origin_id": time_origin_id, "assignment_component_ids": components_by_stratum[stratum_id][unit_id],
                "terminal_disposition": "survived_to_horizon" if not animal else "euthanized_scheduled",
                "terminal_time": max_followup, "necropsied": True if animal else False,
                "provenance": provenance(),
                "description": "TEST-ONLY independent organism/participant; nested artifacts never inflate n.",
            })
    arms_by_stratum = {}
    for stratum_index, stratum in enumerate(strata, 1):
        stratum_id = stratum["stratum_id"]
        cohort_id = stratum["cohort_id"]
        for arm_index, (role, group, control_kind, keys, allocation_basis) in enumerate(arms_spec):
            arm_id = f"TEST-arm-s{stratum_index}-{role}"
            if crossover:
                unit_ids = [f"TEST-unit-s{stratum_index}-common-{unit_index}" for unit_index in range(1, units_per_arm + 1)]
            else:
                unit_ids = [f"TEST-unit-s{stratum_index}-{role}-{unit_index}" for unit_index in range(1, units_per_arm + 1)]
            exposure_window = None
            if observational:
                initiation = Decimal(0) if group in ("A", "AB") else None
                b_initiation = Decimal(0) if group in ("B", "AB") else None
                first = Decimal(0) if group in ("A", "B", "AB") else None
                coexposure = Decimal(0) if group == "AB" else None
                order = {"A": "A_only", "B": "B_only", "AB": "simultaneous", "none": "not_applicable"}[group]
                exposure_window = {
                    "start": Decimal(0), "end": Decimal(2),
                    "definition": f"TEST-ONLY exact exposure window for {role}; unverified.",
                    "A_initiation_time": initiation, "B_initiation_time": b_initiation,
                    "first_component_time": first, "first_coexposure_time": coexposure,
                    "followup_start": Decimal(0), "contrast_anchor_time": Decimal(0), "initiation_order": order,
                    "time_since_first_component_at_start": Decimal(0) if group in ("A", "B", "AB") else None,
                    "time_since_coexposure_at_start": Decimal(0) if group == "AB" else None,
                    "time_since_post_cessation_at_start": None,
                    "time_varying_exposure_assessed": True,
                    "time_varying_exposure_method": "TEST-ONLY declared time-varying exposure method.",
                    "time_varying_confounding_assessed": True,
                    "time_varying_confounding_method": "TEST-ONLY declared time-varying confounding method.",
                    "exposure_definition_sensitivity_assessed": True,
                    "exposure_definition_sensitivity_method": "TEST-ONLY declared exposure-definition sensitivity analysis.",
                    "timing_rationale": "TEST-ONLY simultaneous time zero at actual first coexposure; comparator anchors aligned.",
                }
            period_index = arm_index if crossover else None
            period_start = Decimal(arm_index) * Decimal("0.5") if crossover else None
            period_end = period_start + Decimal("0.4") if crossover else None
            randomization = False if observational or not animal else True
            arms.append({
                "arm_id": arm_id, "stratum_id": stratum_id, "cohort_id": cohort_id,
                "exposure_group": group, "control_kind": control_kind, "component_keys": keys,
                "allocation_basis": allocation_basis, "randomization_declared": randomization,
                "allocation_blinding_declared": True,
                "exposure_window": exposure_window, "period_index": period_index,
                "period_start": period_start, "period_end": period_end,
                "enrolled_unit_ids": sorted(unit_ids), "allocated_unit_ids": sorted(unit_ids),
                "exclusions": [], "analyzed_unit_ids": sorted(unit_ids),
                "evaluated_unit_ids": sorted(unit_ids), "necropsied_unit_ids": sorted(unit_ids) if animal else [],
                "unknown_analysis_unit_ids": [], "unknown_evaluation_unit_ids": [],
                "provenance": provenance(),
                "description": "TEST-ONLY declared arm allocation and exact exposure identity; unverified.",
            })
            arms_by_stratum.setdefault(stratum_id, []).append(arms[-1])
    regimen = {
        "regimen_id": "TEST-ONLY-regimen-AB",
        "components": {
            "A": {
                "component_id": "TEST-component-A", "label": "TEST-ONLY opaque component A label",
                "class_label": "TEST-ONLY declared intervention class A", "formulation_id": "TEST-formulation-A",
                "vehicle_id": "TEST-shared-vehicle", "coformulation_id": "TEST-shared-coformulation",
                "background_id": "TEST-shared-background", "sequence_id": "TEST-shared-sequence-A",
                "dose": Decimal(1), "dose_unit": "TEST-dose-unit", "route": "TEST-route-A",
                "schedule": {
                    "first_time": Decimal(0), "last_time": Decimal(2),
                    "administration_times": [Decimal(0), Decimal(1), Decimal(2)],
                    "description": "TEST-ONLY declared component A schedule; no biological claim.",
                },
                "provenance": provenance(),
                "description": "TEST-ONLY opaque active component A; no named-compound biological claim.",
            },
            "B": {
                "component_id": "TEST-component-B", "label": "TEST-ONLY opaque component B label",
                "class_label": "TEST-ONLY declared intervention class B", "formulation_id": "TEST-formulation-B",
                "vehicle_id": "TEST-shared-vehicle", "coformulation_id": "TEST-shared-coformulation",
                "background_id": "TEST-shared-background", "sequence_id": "TEST-shared-sequence-B",
                "dose": Decimal(2), "dose_unit": "TEST-dose-unit", "route": "TEST-route-B",
                "schedule": {
                    "first_time": Decimal(0), "last_time": Decimal(2),
                    "administration_times": [Decimal(0), Decimal(1), Decimal(2)],
                    "description": "TEST-ONLY declared component B schedule; no biological claim.",
                },
                "provenance": provenance(),
                "description": "TEST-ONLY opaque active component B; no named-compound biological claim.",
            },
        },
        "overlap": {
            "relation": "concurrent_full", "A_start_time": Decimal(0), "A_end_time": Decimal(2),
            "B_start_time": Decimal(0), "B_end_time": Decimal(2),
            "description": "TEST-ONLY exact concurrent schedule overlap identity.",
            "provenance": provenance(),
        },
        "provenance": provenance(),
        "description": "TEST-ONLY exactly two declared active components; three-plus components are outside this pairwise wave.",
    }
    within_unit_design = None
    if crossover:
        within_unit_design = {
            "period_order": ["A", "B", "AB", "none", "positive_hazard"],
            "washout_time": Decimal("0.1"), "carryover_assessed": True,
            "carryover_method": "TEST-ONLY declared washout plus carryover assessment; no period laundering.",
            "provenance": provenance(),
            "description": "TEST-ONLY rigorous within-unit crossover periods separated by declared washout.",
        }
    all_unit_ids = sorted(unit["unit_id"] for unit in units)
    persistent_unit_ids = all_unit_ids if persistent else []
    cessation_design = {
        "cessation_event_id": "TEST-cessation-event", "administration_cessation_status": "closed",
        "administration_cessation_time": Decimal(3),
        "component_administration_cessation": {
            key: {
                "last_administration_time": Decimal(2), "cessation_time": Decimal(3), "status": "closed",
                "rationale": f"TEST-ONLY exact {key} administration cessation after final dose.",
            }
            for key in ("A", "B")
        },
        "biological_activity_cessation": {
            "editor": {
                "state": "persistent" if persistent else "ceased",
                "cessation_time": None if persistent else Decimal(3),
                "method": "TEST-ONLY editor activity cessation/persistence assay declaration.",
            },
            "vector": {
                "state": "ceased", "cessation_time": Decimal(3),
                "method": "TEST-ONLY vector activity cessation declaration.",
            },
        },
        "exposure_persistence": {
            "state": "persistent_editor" if persistent else "no_persistent_exposure", "measured": True,
            "method": "TEST-ONLY declared persistence assay method.",
            "persistent_agent_ids": ["TEST-persistent-editor"] if persistent else [],
            "description": "TEST-ONLY persisted/cleared state is distinct from administration cessation.",
        },
        "edit_persistence": {
            "state": "persistent" if persistent else "absent", "measured": True,
            "persistent_unit_ids": persistent_unit_ids,
            "method": "TEST-ONLY edit-persistence assay declaration.",
            "rationale": "TEST-ONLY edit persistence is independent of administration and activity cessation.",
        },
        "downstream_persistence": {
            "clone_state": "persistent" if persistent else "resolved",
            "lesion_state": "persistent" if persistent else "resolved", "measured": True,
            "persistent_unit_ids": persistent_unit_ids,
            "method": "TEST-ONLY downstream clone/lesion persistence declaration.",
            "rationale": "TEST-ONLY downstream persistence is independently measured.",
        },
        "exposure_state_dependence": "concurrent_active",
        "treatment_discontinuation_unit_ids": [], "study_withdrawal_unit_ids": [],
        "all_cause_death_unit_ids": [], "post_discontinuation_event_unit_ids": [],
        "washout_time": Decimal(1), "post_cessation_horizon": Decimal(5), "late_onset_horizon": Decimal(5),
        "post_cessation_measurement_times": [Decimal(4), Decimal(5)],
        "rechallenge": {
            "applicable": not persistent,
            "rationale": "TEST-ONLY persistent-editor rechallenge is genuinely N/A; late surveillance remains mandatory." if persistent else "TEST-ONLY declared naive nonpersistent rechallenge.",
            "rechallenge_time": None if persistent else Decimal(6),
            "horizon": None if persistent else Decimal(7),
            "eligible_unit_ids": [] if persistent else all_unit_ids,
            "naive_unit_ids": [] if persistent else all_unit_ids,
            "washout_complete": not persistent, "persistence_aware_validity": not persistent,
            "description": "TEST-ONLY persistence-aware rechallenge or permanent-editor N/A declaration.",
            "provenance": provenance(),
        },
        "provenance": provenance(),
        "description": "TEST-ONLY actual cessation plus persistence, washout, rechallenge, and late surveillance.",
    }
    adverse_categories = list(empirical.ADVERSE_CATEGORIES) + list(additional_adverse_categories)
    shared_background = {
        "background_id": "TEST-shared-background", "vehicle_id": "TEST-shared-vehicle",
        "coformulation_id": "TEST-shared-coformulation", "sequence_id": "TEST-shared-background-sequence",
        "uniform_for_declared_contrast": True,
        "rationale": "TEST-ONLY explicit uniform shared background for every declared contrast.",
    }
    for arm in arms:
        component_identities = {}
        for key in ("A", "B"):
            if key not in arm["component_keys"]:
                component_identities[key] = None
                continue
            component = regimen["components"][key]
            component_identities[key] = {
                "dose": component["dose"], "dose_unit": component["dose_unit"], "route": component["route"],
                "formulation_id": component["formulation_id"], "vehicle_id": component["vehicle_id"],
                "coformulation_id": component["coformulation_id"], "background_id": component["background_id"],
                "sequence_id": component["sequence_id"],
                "administration_times": component["schedule"]["administration_times"],
            }
        arm["exposure_identity"] = {
            "components": component_identities, "shared_background": copy.deepcopy(shared_background),
            "rationale": "TEST-ONLY exact dose/route/formulation/coformulation/vehicle/background/sequence identity.",
        }
        d2_applicability = {}
        for role, component_key in (
            [("exposure_timeline_and_overlap", None)]
            + [(role, key) for role in empirical.COMPONENT_SPECIFIC_ROLES for key in ("A", "B")]
            + [("pk_toxicokinetic_measurement", None), ("pd_target_engagement_measurement", None), ("cross_target_measurement", None)]
        ):
            slot = role if component_key is None else f"{role}:{component_key}"
            applicable = (
                role == "exposure_timeline_and_overlap"
                or (role in empirical.COMPONENT_SPECIFIC_ROLES and component_key in arm["component_keys"])
                or (role not in empirical.COMPONENT_SPECIFIC_ROLES and bool(arm["component_keys"]))
            )
            d2_applicability[slot] = {
                "applicable": applicable,
                "rationale": "TEST-ONLY populated applicable D2 role." if applicable else "TEST-ONLY truthful N/A for an unexposed/control or absent-component arm.",
            }
        arm["role_applicability"] = {
            "D2": d2_applicability,
            "D3": {role: {"applicable": True, "rationale": "TEST-ONLY applicable D3 role."} for role in empirical.DOMAIN_ROLES[D3]},
            "D4": {role: {"applicable": True, "rationale": "TEST-ONLY applicable D4 role."} for role in adverse_categories},
            "D5": {
                role: {
                    "applicable": not (persistent and role == "rechallenge_response"),
                    "rationale": "TEST-ONLY permanent-editor rechallenge N/A; late surveillance remains mandatory." if persistent and role == "rechallenge_response" else "TEST-ONLY applicable D5 role.",
                }
                for role in empirical.DOMAIN_ROLES[D5]
            },
        }
    stratum_contrasts = []
    pk_comparisons = []
    comparison_counter = 0
    for stratum in strata:
        stratum_id = stratum["stratum_id"]
        stratum_arms = arms_by_stratum[stratum_id]
        ab = next(arm for arm in stratum_arms if arm["exposure_group"] == "AB")
        comparator_roles = ["shared_background"]
        if claim_target in ("added_component_effect", "component_contribution", "interaction_departure"):
            comparator_roles.insert(0, "single_A_direct_effect")
        if claim_target in ("component_contribution", "interaction_departure"):
            comparator_roles.insert(1, "single_B_direct_effect")
            comparator_roles.insert(2, "negative_object")
        bindings = []
        for comparator_role in comparator_roles:
            if comparator_role == "single_A_direct_effect":
                comparator = next(arm for arm in stratum_arms if arm["exposure_group"] == "A")
            elif comparator_role == "single_B_direct_effect":
                comparator = next(arm for arm in stratum_arms if arm["exposure_group"] == "B")
            else:
                comparator = next(arm for arm in stratum_arms if arm["exposure_group"] == "none" and arm["control_kind"] != "positive_hazard")
            bindings.append({
                "arm_id": comparator["arm_id"], "role": comparator_role, "active_comparator_label": None,
                "rationale": f"TEST-ONLY exact {comparator_role} comparator binding with direct-effect rationale.",
            })
        stratum_contrasts.append({"ab_arm_id": ab["arm_id"], "comparator_bindings": bindings})
        for key in ("A", "B"):
            mono = next((arm for arm in stratum_arms if arm["exposure_group"] == key), None)
            if mono is None:
                continue
            pk_comparisons.append({
                "comparison_id": f"TEST-pk-comparison-{comparison_counter:03d}", "component_key": key,
                "monotherapy_arm_id": mono["arm_id"], "combination_arm_id": ab["arm_id"],
                "moiety": "parent", "object_or_precipitant": "object",
                "direction": "B_to_A" if key == "A" else "A_to_B",
                "matrix": "plasma_serum_blood", "compartment": "systemic", "sampling_times": [Decimal(1)],
                "rationale": "TEST-ONLY matched same-component monotherapy-vs-AB exposure sampling and matrix.",
            })
            comparison_counter += 1
    contrast_support = {
        "stratum_contrasts": stratum_contrasts,
        "direct_effect_rationale": "TEST-ONLY claim-specific exact direct-effect controls; AB-vs-A alone is never pure interaction.",
        "alternative_design_rationale": "TEST-ONLY alternative designs remain visible but insufficient for claims their contrasts cannot support.",
        "pk_comparisons": pk_comparisons,
    }
    assays = []
    for assay_id, spec in sorted(ASSAY_SPECS.items()):
        assays.append({
            "assay_id": f"TEST-assay-{assay_id}", **spec, **_assay_semantics(spec["endpoint_kind"]),
            "provenance": provenance(), "direct_empirical": True, "direct_measurement": True,
            "description": "TEST-ONLY declared native system-context assay; provenance unverified.",
        })
    requirements = []
    qc_records = []
    observations = []
    adverse_records = []
    requirement_ids_by_domain = {domain: [] for domain in EMPIRICAL_DOMAINS}
    obs_counter = 0
    adverse_counter = 0
    req_counter = 0
    qc_counter = 0
    for stratum in strata:
        stratum_id = stratum["stratum_id"]
        cohort_id = stratum["cohort_id"]
        for arm in arms_by_stratum[stratum_id]:
            arm_id = arm["arm_id"]
            for domain in EMPIRICAL_DOMAINS:
                if domain == D2:
                    keys = [("exposure_timeline_and_overlap", None)]
                    if arm["component_keys"]:
                        for component_key in arm["component_keys"]:
                            keys.append(("component_systemic_exposure", component_key))
                            keys.append(("component_target_site_exposure", component_key))
                        keys.extend([
                            ("pk_toxicokinetic_measurement", None),
                            ("pd_target_engagement_measurement", None),
                            ("cross_target_measurement", None),
                        ])
                elif domain == D4:
                    keys = [(category, None) for category in adverse_categories]
                else:
                    keys = [(role, None) for role in empirical.DOMAIN_ROLES[domain]]
                domain_code = next(code for code, value in empirical.DOMAIN_CODES.items() if value == domain)
                if domain != D1:
                    keys = [
                        (role, component_key) for role, component_key in keys
                        if arm["role_applicability"][domain_code][role if component_key is None else f"{role}:{component_key}"]["applicable"]
                    ]
                for role, component_key in keys:
                    endpoint_kind = "adverse_outcome" if domain == D4 else empirical.ROLE_ENDPOINT_KIND[domain][role]
                    assay_id = f"TEST-assay-{ASSAY_BY_ENDPOINT[endpoint_kind]}"
                    assay = next(item for item in assays if item["assay_id"] == assay_id)
                    requirement_id = f"TEST-req-{req_counter:05d}"
                    req_counter += 1
                    schedule = _role_schedule(domain, role)
                    requirement = {
                        "requirement_id": requirement_id, "domain": domain, "role": role,
                        "component_key": component_key, "arm_id": arm_id, "stratum_id": stratum_id,
                        "cohort_id": cohort_id, "assay_id": assay_id, "native_unit": assay["unit"],
                        "schedule": schedule, "provenance": provenance(),
                        "description": "TEST-ONLY prespecified typed endpoint requirement; unverified.",
                    }
                    requirements.append(requirement)
                    requirement_ids_by_domain[domain].append(requirement_id)
                    for component in sorted(empirical.QC_PROFILE_COMPONENTS[assay["qc_profile"]]):
                        qc_records.append({
                            "qc_id": f"TEST-qc-{qc_counter:06d}", "requirement_id": requirement_id,
                            "assay_id": assay_id, "arm_id": arm_id, "stratum_id": stratum_id,
                            "cohort_id": cohort_id, "component": component, "status": "passed",
                            "provenance": provenance(), "direct_empirical": True, "direct_measurement": True,
                            "description": "TEST-ONLY direct measured passing QC; provenance unverified.",
                        })
                        qc_counter += 1
                    for unit_index, unit_id in enumerate(arm["analyzed_unit_ids"]):
                        for schedule_entry in schedule:
                            if domain == D4:
                                category = role
                                harm = "no_adverse_outcome"
                                severity = "none"
                                onset = None
                                duration = None
                                outcome_status = "no_adverse_outcome"
                                attribution = "not_applicable"
                                native_text = "TEST-ONLY measured no-adverse-outcome record; absence is not safety."
                                if category == "metabolic" and arm["exposure_group"] == "AB" and unit_index == 0 and str(stratum_id).endswith("-1"):
                                    harm = "worse_or_adverse"
                                    severity = "moderate"
                                    onset = Decimal(1)
                                    duration = Decimal(1)
                                    outcome_status = "resolved"
                                    attribution = "possible"
                                    native_text = "TEST-ONLY measured worsening/metabolic harm; retained as a complete measured outcome."
                                adverse_records.append({
                                    "adverse_id": f"TEST-adverse-{adverse_counter:06d}", "domain": D4,
                                    "requirement_id": requirement_id, "assay_id": assay_id, "arm_id": arm_id,
                                    "stratum_id": stratum_id, "cohort_id": cohort_id, "unit_id": unit_id,
                                    "time_origin_id": time_origin_id,
                                    "scheduled_time": schedule_entry["time"], "actual_time": schedule_entry["time"],
                                    "phase": schedule_entry["phase"], "status": "measured", "status_reason": None,
                                    "category": category, "occurrence_kind": "protocol_scheduled",
                                    "endpoint_role": "direct_function_mortality" if category == "direct_function_mortality" else "system_coverage",
                                    "at_risk_unit_ids": sorted(arm["analyzed_unit_ids"]),
                                    "exposed_unit_ids": sorted(arm["analyzed_unit_ids"]) if arm["component_keys"] else [],
                                    "event_unit_ids": [] if harm == "no_adverse_outcome" else [unit_id],
                                    "person_time": schedule_entry["time"], "exposure_time": schedule_entry["time"] if arm["component_keys"] else Decimal(0),
                                    "followup_time": schedule_entry["time"], "ascertainment_window": "on_treatment",
                                    "treatment_discontinued": False, "study_withdrawn": False, "post_discontinuation_event": False,
                                    "all_cause_mortality": False, "adverse_event_related_death": False,
                                    "seriousness": "not_serious", "expectedness": "not_applicable" if harm == "no_adverse_outcome" else "expected",
                                    "terminology": {
                                        "system": "MedDRA", "version": "TEST-ONLY-version-lock",
                                        "query_scope": "TEST-ONLY fixed SMQ query scope; hits are not confirmation and no-hit is not absence.",
                                        "smq_hit": False, "smq_confirmed_event": False,
                                    },
                                    "direct_clinical_event": True,
                                    "direct_function_measured": category == "direct_function_mortality",
                                    "surrogate_only": False,
                                    "risk_context": "combination" if arm["exposure_group"] == "AB" else "monotherapy" if arm["component_keys"] else "shared_background",
                                    "harm_outcome": harm, "severity": severity,
                                    "onset_time": onset, "duration": duration, "outcome_status": outcome_status,
                                    "attribution": attribution, "blinded_adjudicated": True,
                                    "qualified_adjudicator": True, "itt_included": True,
                                    "native_text": native_text, "technical_artifact_kind": "none",
                                    "technical_artifact_count": 0, "provenance": provenance(),
                                    "direct_empirical": True, "direct_measurement": True,
                                    "description": "TEST-ONLY full-denominator adverse record; unverified.",
                                })
                                adverse_counter += 1
                            else:
                                values = _observation_values(domain, role, assay, arm, unit_index)
                                observations.append({
                                    "observation_id": f"TEST-obs-{obs_counter:07d}", "domain": domain,
                                    "requirement_id": requirement_id, "assay_id": assay_id, "arm_id": arm_id,
                                    "stratum_id": stratum_id, "cohort_id": cohort_id, "unit_id": unit_id,
                                    "time_origin_id": time_origin_id,
                                    "scheduled_time": schedule_entry["time"], "actual_time": schedule_entry["time"],
                                    "phase": schedule_entry["phase"], **values,
                                    "native_unit": assay["unit"], "provenance": provenance(),
                                    "direct_empirical": True, "direct_measurement": True,
                                    "description": "TEST-ONLY measured-looking native record; no biological conclusion.",
                                })
                                obs_counter += 1
    all_arm_ids = sorted(item["arm_id"] for item in arms)
    all_stratum_ids = sorted(item["stratum_id"] for item in strata)
    research_scope = {
        "description": "TEST-ONLY exact pairwise native scope; independent-unit accounting only.",
        "domain_applicability": {
            code: {
                "applicable": True,
                "rationale": f"TEST-ONLY {code} ordered noncompensating domain is core and cannot be skipped.",
                "arm_ids": all_arm_ids, "stratum_ids": all_stratum_ids,
            }
            for code in sorted(empirical.DOMAIN_CODES)
        },
        "adverse_outcome_scope": {
            category: {
                "applicable": True,
                "rationale": f"TEST-ONLY protocol-declared {category} full-denominator ascertainment; unfavorable results stay visible.",
            }
            for category in adverse_categories
        },
        "pathology_scope": {
            "organ_tissue_ids": list(TEST_ORGAN_IDS),
            "coverage_rationale": "TEST-ONLY fixed multi-organ/tissue coverage with assay resolution and LOD declarations.",
        },
        "historical_component_rationale": "TEST-ONLY component-only historical rationale is inventory, never direct AB evidence.",
        "rationale": "TEST-ONLY all five ordered domains are core and noncompensating; no pooling across arms/strata/visits/sources.",
    }
    evidence_ledger = {
        DOMAIN_LEDGER_KEYS[domain]: {
            "status": "sufficient_for_research_evidence", "provenance": provenance(),
            "requirements_prespecified": True, "arm_ids": all_arm_ids, "stratum_ids": all_stratum_ids,
            "required_requirement_ids": sorted(requirement_ids_by_domain[domain]),
            "limitations": f"TEST-ONLY {DOMAIN_LEDGER_KEYS[domain]} record completeness only; no biological, clinical, safety, efficacy, or readiness conclusion.",
        }
        for domain in EMPIRICAL_DOMAINS
    }
    document = {
        "schema_id": INPUT_SCHEMA_ID,
        "dataset_id": f"TEST-ONLY-DECLARED-MEASURED-{model_class}-{design_class}-UNVERIFIED",
        "scope_id": f"TEST-ONLY-{model_class}-{design_class}-pairwise-scope",
        "model_class": model_class, "design_class": design_class,
        "species_id": species, "taxonomic_class": f"TEST-ONLY-{model_class}-taxonomic-class",
        "model_id": model_id, "population_id": population_id,
        "population_description": "TEST-ONLY invented population; no pooling or transfer claim.",
        "unit_kind": "organism" if animal else "participant",
        "time_origin_id": time_origin_id, "time_unit": "TEST-native-time-unit",
        "maximum_followup": max_followup, "design_structure": design_structure,
        "claim_target": claim_target,
        "interaction_scale": "additive" if claim_target == "interaction_departure" else "not_applicable",
        "contrast_support": contrast_support,
        "regimen": regimen, "research_scope": research_scope,
        "design_reporting": {
            "sample_size_rationale_status": "declared_complete",
            "sample_size_rationale": "TEST-ONLY two independent units per arm/stratum are a completeness floor, never power.",
            "allocation_reporting_status": "declared_complete",
            "allocation_reporting": "TEST-ONLY enrollment/allocation/exclusion/analysis and husbandry components are declared.",
            "blinding_reporting_status": "declared_complete",
            "blinding_reporting": "TEST-ONLY allocation/outcome/pathology/clinical adjudication blinding is declared; unverified.",
            "independent_unit_floor_rationale": "TEST-ONLY independent unit/component floor 2; never statistical power.",
            "provenance": provenance(),
        },
        "observational_design": observational_design,
        "within_unit_design": within_unit_design,
        "cessation_design": cessation_design,
        "provenance": provenance(),
        "strata": strata, "arms": arms, "assignment_components": assignment_components,
        "units": units, "requirements": requirements, "assays": assays,
        "qc_records": qc_records, "observations": observations, "adverse_records": adverse_records,
        "evidence_ledger": evidence_ledger,
        "limitations": "TEST-ONLY wholly invented measured-looking fixture; no biological, clinical, safety, efficacy, or readiness conclusion exists.",
    }
    return document


def encoded(document):
    return empirical._canonical_json(document) + b"\n"


class CombinationInteractionPositiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.animal_document = measured_document("animal")
        cls.human_interventional_document = measured_document("human", "human_interventional")
        cls.human_observational_document = measured_document("human", "human_observational")
        cls.crossover_document = measured_document("animal", design_structure="within_unit_crossover")
        cls.animal_report = assess_combination_interaction_empirical_input(cls.animal_document)
        cls.human_interventional_report = assess_combination_interaction_empirical_input(cls.human_interventional_document)
        cls.human_observational_report = assess_combination_interaction_empirical_input(cls.human_observational_document)
        cls.crossover_report = assess_combination_interaction_empirical_input(cls.crossover_document)

    def test_public_identity_and_complete_native_branches(self):
        for report in (self.animal_report, self.human_interventional_report, self.human_observational_report, self.crossover_report):
            self.assertEqual(SCHEMA_ID, report["schema_id"])
            self.assertEqual(empirical.ANALYSIS_KIND, report["analysis_kind"])
            self.assertEqual("combination_interaction_empirical", report["scope_key"])
            self.assertEqual("eligible_for_scoped_human_review", report["research_completeness"]["maximum_positive_claim"])
            self.assertEqual("measured_complete_for_research_evidence", report["research_completeness"]["evidence_status"])
            self.assertTrue(report["research_completeness"]["treated_scope_measured"])
            self.assertTrue(report["research_completeness"]["overall_gate_passed_for_research_evidence"])
            self.assertTrue(all(not value for value in report["claim_flags"].values()))
            self.assertTrue(all(not item["claim_supported"] for item in report["readiness"].values()))
            self.assertEqual([], report["research_completeness"]["blocking_domain_codes"])
        self.assertTrue(all(report["evidence_gates"][domain]["gate_passed_for_research_evidence"] for domain in EMPIRICAL_DOMAINS))
        self.assertEqual("none_persistent_exposure".replace("none_persistent_exposure", "no_persistent_exposure"),
                         self.animal_report["cessation_summary"]["exposure_persistence_state"])

    def test_demo_is_synthetic_empty_failing_not_assessed(self):
        document = load_combination_interaction_empirical_input(EXAMPLE_PATH)
        report = assess_combination_interaction_empirical_input(document)
        self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])
        self.assertEqual("not_assessed", report["research_completeness"]["evidence_status"])
        self.assertEqual("synthetic", report["dataset_provenance"]["record_kind"])
        self.assertTrue(all(report["evidence_gates"][domain]["evidence_status"] == "not_assessed" for domain in EMPIRICAL_DOMAINS))
        self.assertTrue(not report["strata"] and not report["arms"] and not report["requirements"] and not report["observations"])
        self.assertEqual(encode_combination_interaction_empirical(report), encode_combination_interaction_empirical(assess_combination_interaction_empirical_input(load_combination_interaction_empirical_input(EXAMPLE_PATH))))

    def test_reverse_input_order_and_decimal_context_deterministic(self):
        expected = encode_combination_interaction_empirical(self.animal_report)
        reversed_document = reverse_arrays(self.animal_document)
        with localcontext() as context:
            context.prec = 1
            reversed_report = assess_combination_interaction_empirical_input(reversed_document)
            self.assertEqual(expected, encode_combination_interaction_empirical(reversed_report))
        self.assertEqual(expected, encode_combination_interaction_empirical(assess_combination_interaction_empirical_input(self.animal_document)))

    def test_adverse_outcomes_and_observed_zero_remain_complete(self):
        summary = self.animal_report["domain_summaries"][D4]
        self.assertGreaterEqual(summary["adverse_outcome_counts"].get("worse_or_adverse", 0), 1)
        self.assertIn("no_adverse_outcome", summary["adverse_outcome_counts"])
        self.assertTrue(self.animal_report["domain_summaries"][D3]["negative_or_zero_detection_record_ids"])
        self.assertEqual("eligible_for_scoped_human_review", self.animal_report["research_completeness"]["maximum_positive_claim"])
        self.assertTrue(all(not value for value in self.animal_report["claim_flags"].values()))


def delete_requirement(document, requirement_id):
    requirement = next(item for item in document["requirements"] if item["requirement_id"] == requirement_id)
    domain = requirement["domain"]
    document["requirements"] = [item for item in document["requirements"] if item["requirement_id"] != requirement_id]
    document["qc_records"] = [item for item in document["qc_records"] if item["requirement_id"] != requirement_id]
    document["observations"] = [item for item in document["observations"] if item["requirement_id"] != requirement_id]
    document["adverse_records"] = [item for item in document["adverse_records"] if item["requirement_id"] != requirement_id]
    ledger = document["evidence_ledger"][DOMAIN_LEDGER_KEYS[domain]]
    ledger["required_requirement_ids"] = [item for item in ledger["required_requirement_ids"] if item != requirement_id]
    return requirement


def delete_arm(document, arm_id):
    removed_arm = next(item for item in document["arms"] if item["arm_id"] == arm_id)
    removed_units = set(removed_arm["allocated_unit_ids"])
    document["arms"] = [item for item in document["arms"] if item["arm_id"] != arm_id]
    cessation = document.get("cessation_design")
    if cessation is not None:
        for field in ("edit_persistence", "downstream_persistence"):
            cessation[field]["persistent_unit_ids"] = [unit for unit in cessation[field]["persistent_unit_ids"] if unit not in removed_units]
        if cessation["rechallenge"] is not None:
            for field in ("eligible_unit_ids", "naive_unit_ids"):
                cessation["rechallenge"][field] = [unit for unit in cessation["rechallenge"][field] if unit not in removed_units]
    requirement_ids = {item["requirement_id"] for item in document["requirements"] if item["arm_id"] == arm_id}
    document["requirements"] = [item for item in document["requirements"] if item["arm_id"] != arm_id]
    document["qc_records"] = [item for item in document["qc_records"] if item["requirement_id"] not in requirement_ids]
    document["observations"] = [item for item in document["observations"] if item["requirement_id"] not in requirement_ids]
    document["adverse_records"] = [item for item in document["adverse_records"] if item["requirement_id"] not in requirement_ids]
    for code in sorted(empirical.DOMAIN_CODES):
        scope = document["research_scope"]["domain_applicability"][code]
        scope["arm_ids"] = [item for item in scope["arm_ids"] if item != arm_id]
    for domain in EMPIRICAL_DOMAINS:
        ledger = document["evidence_ledger"][DOMAIN_LEDGER_KEYS[domain]]
        ledger["arm_ids"] = [item for item in ledger["arm_ids"] if item != arm_id]
        ledger["required_requirement_ids"] = [
            item for item in ledger["required_requirement_ids"] if item not in requirement_ids
        ]
    return requirement_ids


def added_component_document(model_class="animal"):
    observational = model_class == "human"
    design_class = "human_observational" if observational else "animal_in_vivo"
    document = measured_document(
        model_class, design_class, design_structure="observational_exposure_groups" if observational else "parallel_combination_only",
        claim_target="added_component_effect",
    )
    delete_arm(document, "TEST-arm-s1-single_B")
    document["contrast_support"]["pk_comparisons"] = [
        comparison for comparison in document["contrast_support"]["pk_comparisons"] if comparison["component_key"] == "A"
    ]
    if observational:
        document["observational_design"]["design_type"] = "new_user_active_comparator_cohort"
        delete_arm(document, "TEST-arm-s1-unexposed_reference")
        contrast = document["contrast_support"]["stratum_contrasts"][0]
        contrast["comparator_bindings"] = [
            binding for binding in contrast["comparator_bindings"] if binding["role"] != "shared_background"
        ]
        contrast["comparator_bindings"].extend([
            {
                "arm_id": "TEST-arm-s1-single_A", "role": "active_precipitant",
                "active_comparator_label": "TEST-ONLY substantive active A precipitant",
                "rationale": "TEST-ONLY active precipitant is distinct from a negative object and is not an empty label.",
            },
            {
                "arm_id": "TEST-arm-s1-single_A", "role": "shared_background", "active_comparator_label": None,
                "rationale": "TEST-ONLY exact shared background for AB-vs-A; no neither-exposure arm is required for this narrower claim.",
            },
        ])
    return document


def delayed_observational_document(order):
    if order not in {"A_first", "B_first"}:
        raise ValueError("delayed observational fixture requires A_first or B_first")
    document = measured_document("human", "human_observational")
    delayed_key = "B" if order == "A_first" else "A"
    early_key = "A" if delayed_key == "B" else "B"
    schedules = {early_key: [Decimal(0), Decimal(1)], delayed_key: [Decimal("1.5"), Decimal("2.5")]}
    for key, times in schedules.items():
        component = document["regimen"]["components"][key]
        component["schedule"].update(
            first_time=times[0], last_time=times[-1], administration_times=times,
        )
        document["cessation_design"]["component_administration_cessation"][key]["last_administration_time"] = times[-1]
    document["regimen"]["overlap"].update(
        relation="sequential_A_then_B" if order == "A_first" else "sequential_B_then_A",
        A_start_time=schedules["A"][0], A_end_time=schedules["A"][-1],
        B_start_time=schedules["B"][0], B_end_time=schedules["B"][-1],
    )
    document["cessation_design"]["exposure_state_dependence"] = "sequential_state_dependent"
    for arm in document["arms"]:
        for key in arm["component_keys"]:
            arm["exposure_identity"]["components"][key]["administration_times"] = schedules[key]
        group = arm["exposure_group"]
        window = arm["exposure_window"]
        window.update(
            time_varying_exposure_assessed=True, time_varying_confounding_assessed=True,
            exposure_definition_sensitivity_assessed=True, contrast_anchor_time=Decimal("1.5"),
            time_since_post_cessation_at_start=None,
            timing_rationale=f"TEST-ONLY {order}: native baseline precedes actual coexposure; incident follow-up begins at first coexposure.",
        )
        if group == "AB":
            window.update(
                start=Decimal("1.5"), end=Decimal("2.5"),
                A_initiation_time=schedules["A"][0], B_initiation_time=schedules["B"][0],
                first_component_time=Decimal(0), first_coexposure_time=Decimal("1.5"),
                followup_start=Decimal("1.5"), initiation_order=order,
                time_since_first_component_at_start=Decimal("1.5"), time_since_coexposure_at_start=Decimal(0),
            )
        elif group in {"A", "B"}:
            initiation = schedules[group][0]
            window.update(
                start=initiation, end=schedules[group][-1],
                A_initiation_time=schedules["A"][0] if group == "A" else None,
                B_initiation_time=schedules["B"][0] if group == "B" else None,
                first_component_time=initiation, first_coexposure_time=None,
                followup_start=initiation, initiation_order=f"{group}_only",
                time_since_first_component_at_start=Decimal(0), time_since_coexposure_at_start=None,
            )
        else:
            window.update(
                start=Decimal("1.5"), end=Decimal("2.5"), A_initiation_time=None, B_initiation_time=None,
                first_component_time=None, first_coexposure_time=None, followup_start=Decimal("1.5"),
                initiation_order="not_applicable", time_since_first_component_at_start=None,
                time_since_coexposure_at_start=None,
            )
    for requirement in document["requirements"]:
        if requirement["domain"] == D2:
            requirement["schedule"] = [{"time": Decimal(2), "phase": "on_exposure"}]
    for comparison in document["contrast_support"]["pk_comparisons"]:
        comparison["sampling_times"] = [Decimal(2)]
    for observation in document["observations"]:
        if observation["domain"] == D2:
            observation["scheduled_time"] = observation["actual_time"] = Decimal(2)
    return document


def mixed_persistent_rechallenge_document(*, absent=False):
    document = measured_document("animal", units_per_arm=3)
    persistent_unit = "TEST-unit-s1-combination_AB-1"
    cessation = document["cessation_design"]
    cessation["exposure_persistence"].update(state="persistent_editor", persistent_agent_ids=["TEST-persistent-editor"])
    cessation["biological_activity_cessation"]["editor"].update(state="persistent", cessation_time=None)
    cessation["edit_persistence"].update(state="persistent", persistent_unit_ids=[persistent_unit])
    cessation["downstream_persistence"].update(
        clone_state="persistent", lesion_state="persistent", persistent_unit_ids=[persistent_unit]
    )
    for field in ("eligible_unit_ids", "naive_unit_ids"):
        cessation["rechallenge"][field] = [unit for unit in cessation["rechallenge"][field] if unit != persistent_unit]
    observation = next(
        item for item in document["observations"]
        if item["domain"] == D5 and item["unit_id"] == persistent_unit and item["phase"] == "rechallenge"
    )
    observation_id = observation["observation_id"]
    if absent:
        document["observations"] = [item for item in document["observations"] if item["observation_id"] != observation_id]
    else:
        observation["rechallenge_evidence_role"] = "context_only_persistent"
    return document, observation_id


def blocked_codes(report):
    return {code for gate in report["evidence_gates"].values() for code in gate["blocking_codes"]}


class CombinationInteractionAdversarialTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.animal_document = measured_document("animal")
        cls.human_observational_document = measured_document("human", "human_observational")
        cls.animal_report = assess_combination_interaction_empirical_input(cls.animal_document)

    def assert_blocked(self, document, code):
        report = assess_combination_interaction_empirical_input(document)
        self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])
        self.assertNotEqual("measured_complete_for_research_evidence", report["research_completeness"]["evidence_status"])
        codes = blocked_codes(report)
        self.assertIn(code, codes, f"expected blocking code {code!r}, got {sorted(codes)}")
        self.assertTrue(all(not value for value in report["claim_flags"].values()))
        return report

    def test_every_required_role_slot_deletion_fails_closed(self):
        for requirement in self.animal_document["requirements"]:
            with self.subTest(domain=requirement["domain"], arm=requirement["arm_id"], role=requirement["role"], component=requirement["component_key"]):
                document = copy.deepcopy(self.animal_document)
                delete_requirement(document, requirement["requirement_id"])
                self.assert_blocked(document, "mandatory_domain_role_missing")

    def test_per_stratum_role_deletion_fails_closed(self):
        document = measured_document("animal", strata_count=2)
        self.assertEqual("eligible_for_scoped_human_review", assess_combination_interaction_empirical_input(document)["research_completeness"]["maximum_positive_claim"])
        for domain in EMPIRICAL_DOMAINS:
            requirement = next(
                item for item in document["requirements"]
                if item["domain"] == domain and item["stratum_id"] == "TEST-stratum-2"
            )
            with self.subTest(domain=domain):
                mutated = copy.deepcopy(document)
                delete_requirement(mutated, requirement["requirement_id"])
                self.assert_blocked(mutated, "mandatory_domain_role_missing")

    def test_role_and_component_substitution_fails_closed(self):
        requirement = next(item for item in self.animal_document["requirements"] if item["domain"] == D3 and item["role"] == "baseline_genome_integrity")
        document = copy.deepcopy(self.animal_document)
        target = next(item for item in document["requirements"] if item["requirement_id"] == requirement["requirement_id"])
        target["role"] = "longitudinal_genome_integrity"
        self.assert_blocked(document, "mandatory_domain_role_missing")
        document = copy.deepcopy(self.animal_document)
        target = next(item for item in document["requirements"] if item["requirement_id"] == requirement["requirement_id"])
        target["role"] = "not_a_real_role"
        with self.assertRaisesRegex(ValueError, "role is not a typed role"):
            assess_combination_interaction_empirical_input(document)
        document = copy.deepcopy(self.animal_document)
        target = next(item for item in document["requirements"] if item["domain"] == D2 and item["component_key"] == "A" and item["arm_id"] == "TEST-arm-s1-single_A")
        target["component_key"] = "B"
        self.assert_blocked(document, "requirement_component_mismatch")
        document = copy.deepcopy(self.animal_document)
        target = next(item for item in document["requirements"] if item["domain"] == D2 and item["role"] == "component_systemic_exposure" and item["component_key"] == "A" and item["arm_id"] == "TEST-arm-s1-combination_AB")
        target["component_key"] = "B"
        self.assert_blocked(document, "mandatory_domain_role_missing")
        document = copy.deepcopy(self.animal_document)
        target = next(item for item in document["requirements"] if item["domain"] == D2 and item["role"] == "exposure_timeline_and_overlap" and item["arm_id"] == "TEST-arm-s1-single_A")
        assay = next(item for item in document["assays"] if item["assay_id"] == target["assay_id"])
        assay["endpoint_kind"] = "pk_toxicokinetic"
        assay["measurement_class"] = "quantitative"
        assay["quantitative"] = True
        assay["lod"] = Decimal(1)
        assay["loq"] = Decimal(2)
        assay["qc_profile"] = "exposure_pk"
        self.assert_blocked(document, "endpoint_identity_mismatch")

    def test_every_required_arm_deletion_fails_closed(self):
        roles = {
            "single_A": "required_arm_role_missing",
            "single_B": "required_arm_role_missing",
            "combination_AB": "required_arm_role_missing",
            "negative_control": "required_arm_role_missing",
            "positive_hazard_control": "positive_hazard_control_missing",
        }
        for role, code in roles.items():
            with self.subTest(role=role):
                document = copy.deepcopy(self.animal_document)
                delete_arm(document, f"TEST-arm-s1-{role}")
                self.assert_blocked(document, code)

    def test_arm_component_keys_and_regimen_component_substitution(self):
        document = copy.deepcopy(self.animal_document)
        arm = next(item for item in document["arms"] if item["exposure_group"] == "A")
        arm["component_keys"] = ["B"]
        with self.assertRaisesRegex(ValueError, "component_keys contradict"):
            assess_combination_interaction_empirical_input(document)
        document = copy.deepcopy(self.animal_document)
        document["regimen"]["components"]["C"] = copy.deepcopy(document["regimen"]["components"]["A"])
        document["regimen"]["components"]["C"]["component_id"] = "TEST-component-C"
        with self.assertRaisesRegex(ValueError, "three-or-more-component regimens"):
            assess_combination_interaction_empirical_input(document)
        document = copy.deepcopy(self.animal_document)
        document["regimen"]["components"]["B"]["component_id"] = document["regimen"]["components"]["A"]["component_id"]
        with self.assertRaisesRegex(ValueError, "distinct component_id"):
            assess_combination_interaction_empirical_input(document)
        document = copy.deepcopy(self.animal_document)
        document["regimen"]["overlap"]["relation"] = "sequential_A_then_B"
        with self.assertRaisesRegex(ValueError, "sequential_A_then_B"):
            assess_combination_interaction_empirical_input(document)
        document = copy.deepcopy(self.animal_document)
        document["regimen"]["overlap"]["A_end_time"] = Decimal(3)
        with self.assertRaisesRegex(ValueError, "interval identities"):
            assess_combination_interaction_empirical_input(document)

    def test_cross_context_mirror_mutations(self):
        case = next(
            item for item in self.animal_document["observations"]
            if item["domain"] == D2 and item["arm_id"] == "TEST-arm-s1-single_A" and item["assay_id"] != "TEST-assay-exposure_timeline"
        )
        document = copy.deepcopy(self.animal_document)
        target = next(item for item in document["observations"] if item["observation_id"] == case["observation_id"])
        target["arm_id"] = "TEST-arm-s1-single_B"
        with self.assertRaisesRegex(ValueError, "crosses arm/stratum/cohort scope"):
            assess_combination_interaction_empirical_input(document)
        document = copy.deepcopy(self.animal_document)
        target = next(item for item in document["observations"] if item["observation_id"] == case["observation_id"])
        target["unit_id"] = "TEST-unit-s1-single_B-1"
        self.assert_blocked(document, "observation_unit_not_analyzed")
        document = copy.deepcopy(self.animal_document)
        target = next(item for item in document["observations"] if item["observation_id"] == case["observation_id"])
        target["assay_id"] = "TEST-assay-exposure_timeline"
        self.assert_blocked(document, "observation_assay_mismatch")
        document = copy.deepcopy(self.animal_document)
        target = next(item for item in document["observations"] if item["observation_id"] == case["observation_id"])
        target["time_origin_id"] = "TEST-wrong-origin"
        with self.assertRaisesRegex(ValueError, "time_origin_id"):
            assess_combination_interaction_empirical_input(document)
        document = copy.deepcopy(self.animal_document)
        qc = next(item for item in document["qc_records"] if item["requirement_id"] == case["requirement_id"])
        qc["arm_id"] = "TEST-arm-s1-single_B"
        self.assert_blocked(document, "qc_scope_mismatch")
        document = copy.deepcopy(self.animal_document)
        target = next(item for item in document["observations"] if item["observation_id"] == case["observation_id"])
        target["scheduled_time"] = Decimal(2)
        target["actual_time"] = Decimal(2)
        self.assert_blocked(document, "missing_required_record")
        document = copy.deepcopy(self.animal_document)
        target = next(item for item in document["observations"] if item["observation_id"] == case["observation_id"])
        target["actual_time"] = Decimal("1.5")
        self.assert_blocked(document, "schedule_mismatch")
        document = copy.deepcopy(self.animal_document)
        extra = copy.deepcopy(case)
        extra["observation_id"] = "TEST-obs-duplicate-best-of-n"
        document["observations"].append(extra)
        self.assert_blocked(document, "duplicate_record_best_of_n")

    def test_missing_vs_zero_and_unknown_retention(self):
        observed_zero = next(item for item in self.animal_document["observations"] if item["detection_status"] == "observed_zero")
        document = copy.deepcopy(self.animal_document)
        target = next(item for item in document["observations"] if item["observation_id"] == observed_zero["observation_id"])
        target["native_value"] = None
        self.assert_blocked(document, "invalid_observed_zero")
        document = copy.deepcopy(self.animal_document)
        target = next(item for item in document["observations"] if item["observation_id"] == observed_zero["observation_id"])
        target.update(
            status="unknown", status_reason="TEST-ONLY unknown measurement; not zero.",
            detection_status="not_applicable", native_value=None, native_text=None, lod=None, loq=None,
        )
        report = self.assert_blocked(document, "nonmeasured_required_record")
        self.assertIn(observed_zero["observation_id"], report["domain_summaries"][D3]["unknown_or_nonmeasured_record_ids"])
        document = copy.deepcopy(self.animal_document)
        positive = next(item for item in document["observations"] if item["domain"] == D2 and item["detection_status"] == "positive")
        positive.update(detection_status="below_lod", native_value=None, native_text=None)
        report = assess_combination_interaction_empirical_input(document)
        self.assertEqual("eligible_for_scoped_human_review", report["research_completeness"]["maximum_positive_claim"])
        self.assertIn(positive["observation_id"], report["domain_summaries"][D2]["below_lod_or_loq_record_ids"])
        self.assertNotIn(positive["observation_id"], report["domain_summaries"][D2]["negative_or_zero_detection_record_ids"])
        document = copy.deepcopy(self.animal_document)
        positive = next(item for item in document["observations"] if item["domain"] == D2 and item["detection_status"] == "positive")
        positive["native_value"] = Decimal(0)
        self.assert_blocked(document, "invalid_positive")

    def test_all_not_applicable_laundering_is_blocked(self):
        document = copy.deepcopy(self.animal_document)
        for code in sorted(empirical.DOMAIN_CODES):
            document["research_scope"]["domain_applicability"][code]["applicable"] = False
        report = self.assert_blocked(document, "core_domain_not_applicable")
        self.assertIn("populated_domain_marked_not_applicable", blocked_codes(report))
        document = copy.deepcopy(self.animal_document)
        for category in empirical.ADVERSE_CATEGORIES:
            document["research_scope"]["adverse_outcome_scope"][category]["applicable"] = False
        report = self.assert_blocked(document, "adverse_category_not_applicable")
        self.assertIn("populated_domain_marked_not_applicable", blocked_codes(report))

    def test_empty_and_zero_analysis_sets_are_not_complete(self):
        document = copy.deepcopy(self.animal_document)
        for name in ("strata", "arms", "assignment_components", "units", "requirements", "assays", "qc_records", "observations", "adverse_records"):
            document[name] = []
        for code in sorted(empirical.DOMAIN_CODES):
            document["research_scope"]["domain_applicability"][code]["arm_ids"] = []
            document["research_scope"]["domain_applicability"][code]["stratum_ids"] = []
        for domain in EMPIRICAL_DOMAINS:
            ledger = document["evidence_ledger"][DOMAIN_LEDGER_KEYS[domain]]
            ledger["arm_ids"] = []
            ledger["stratum_ids"] = []
            ledger["required_requirement_ids"] = []
        report = assess_combination_interaction_empirical_input(document)
        self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])
        self.assertEqual("insufficient", report["research_completeness"]["evidence_status"])
        self.assertEqual(0, len(report["domain_summaries"][D1]["requirement_rows"]))
        self.assertTrue(all(not report["evidence_gates"][domain]["gate_passed_for_research_evidence"] for domain in EMPIRICAL_DOMAINS))
        document = copy.deepcopy(self.animal_document)
        arm = next(item for item in document["arms"] if item["arm_id"] == "TEST-arm-s1-single_A")
        arm["allocated_unit_ids"] = []
        arm["enrolled_unit_ids"] = []
        arm["analyzed_unit_ids"] = []
        self.assert_blocked(document, "analysis_independent_unit_floor")

    def test_unfavorable_measured_outcomes_remain_complete(self):
        document = copy.deepcopy(self.animal_document)
        for observation in document["observations"]:
            if observation["domain"] == D3:
                assay = next(item for item in document["assays"] if item["assay_id"] == observation["assay_id"])
                if observation["detection_status"] in ("observed_zero", "negative"):
                    observation["detection_status"] = "positive"
                    observation["native_text"] = "TEST-ONLY measured positive genomic/pathology finding; unfavorable but complete."
                    if observation["evidence_layer"] == "pathology_confirmed_neoplasia":
                        observation["pathology_confirmation_status"] = "confirmed_positive"
                        observation["organism_incidence_status"] = "positive"
                    if assay["quantitative"]:
                        observation["native_value"] = Decimal(3)
                        observation["native_text"] = None
                    else:
                        observation["native_value"] = None
                        if "event_count" in observation:
                            observation["event_count"] = 1
                            observation["latency_time"] = Decimal(2)
                        if "metastasis_present" in observation:
                            observation["metastasis_present"] = True
                        if observation["cause_attribution"] is not None:
                            observation["cause_attribution"] = "TEST-ONLY measured cause attribution; unverified."
            if observation["domain"] == D5 and observation["detection_status"] == "negative":
                observation["detection_status"] = "positive"
                observation["pathology_confirmation_status"] = "confirmed_positive"
                observation["native_text"] = "TEST-ONLY late-onset finding detected; unfavorable but complete."
        for record in document["adverse_records"]:
            record.update(
                harm_outcome="worse_or_adverse", severity="severe", onset_time=Decimal(1), duration=Decimal(1),
                outcome_status="resolved", attribution="possible", event_unit_ids=[record["unit_id"]],
                seriousness="serious", expectedness="expected",
                terminology={**record["terminology"], "smq_hit": True, "smq_confirmed_event": True},
                native_text="TEST-ONLY measured adverse/worse outcome; retained.",
            )
        report = assess_combination_interaction_empirical_input(document)
        self.assertEqual("eligible_for_scoped_human_review", report["research_completeness"]["maximum_positive_claim"])
        self.assertTrue(report["domain_summaries"][D3]["positive_detection_record_ids"])
        self.assertGreaterEqual(report["domain_summaries"][D4]["adverse_outcome_counts"].get("worse_or_adverse", 0), len(document["adverse_records"]))
        self.assertTrue(all(not value for value in report["claim_flags"].values()))
        document = copy.deepcopy(self.animal_document)
        requirement = next(item for item in document["requirements"] if item["domain"] == D3 and item["role"] == "clonal_emergence_and_expansion")
        delete_requirement(document, requirement["requirement_id"])
        self.assert_blocked(document, "mandatory_domain_role_missing")

    def test_independent_unit_nesting_and_duplicate_visits(self):
        report = self.animal_report
        self.assertEqual(20, len(report["domain_summaries"][D5]["common_completer_unit_ids_by_requirement"]))
        first_d5_requirement = next(
            item for item in self.animal_document["requirements"]
            if item["domain"] == D5 and item["role"] == "post_cessation_resolution_recurrence"
        )
        row = next(item for item in report["domain_summaries"][D5]["requirement_rows"] if item["requirement_id"] == first_d5_requirement["requirement_id"])
        self.assertEqual(2, len(row["expected_analyzed_unit_ids"]))
        self.assertEqual(2, len(row["time_rows"]))
        self.assertEqual(2, row["common_completer_independent_component_n"])
        document = copy.deepcopy(self.animal_document)
        observation = next(item for item in document["observations"] if item["domain"] == D2 and item["arm_id"] == "TEST-arm-s1-single_A")
        observation["technical_artifact_kind"] = "technical_repeat"
        observation["technical_artifact_count"] = 17
        mutated = assess_combination_interaction_empirical_input(document)
        self.assertEqual("eligible_for_scoped_human_review", mutated["research_completeness"]["maximum_positive_claim"])
        allocation = next(item for item in mutated["allocation_conservation"] if item["arm_id"] == "TEST-arm-s1-single_A")
        self.assertEqual(2, allocation["analyzed_n"])
        document = copy.deepcopy(self.animal_document)
        arm = next(item for item in document["arms"] if item["arm_id"] == "TEST-arm-s1-single_A")
        first, second = arm["analyzed_unit_ids"]
        first_unit = next(item for item in document["units"] if item["unit_id"] == first)
        second_unit = next(item for item in document["units"] if item["unit_id"] == second)
        second_unit["assignment_component_ids"] = list(first_unit["assignment_component_ids"])
        self.assert_blocked(document, "analysis_independent_unit_floor")

    def test_allocation_and_terminal_conservation(self):
        document = copy.deepcopy(self.animal_document)
        arm = next(item for item in document["arms"] if item["arm_id"] == "TEST-arm-s1-combination_AB")
        arm["analyzed_unit_ids"].pop()
        report = self.assert_blocked(document, "allocation_conservation")
        self.assertFalse(report["research_completeness"]["overall_gate_passed_for_research_evidence"])
        document = copy.deepcopy(self.animal_document)
        arm = next(item for item in document["arms"] if item["arm_id"] == "TEST-arm-s1-combination_AB")
        moved = arm["analyzed_unit_ids"].pop()
        arm["unknown_analysis_unit_ids"].append(moved)
        self.assert_blocked(document, "unresolved_unknown_analysis_units")
        document = copy.deepcopy(self.animal_document)
        arm = next(item for item in document["arms"] if item["arm_id"] == "TEST-arm-s1-single_A")
        arm["enrolled_unit_ids"].append("TEST-unit-s1-single_B-1")
        self.assert_blocked(document, "enrolled_not_allocated")
        document = copy.deepcopy(self.animal_document)
        unit = next(item for item in document["units"] if item["unit_id"] == "TEST-unit-s1-single_A-1")
        unit["terminal_disposition"] = "unknown"
        self.assert_blocked(document, "unknown_terminal_disposition")
        document = copy.deepcopy(self.animal_document)
        unit = next(item for item in document["units"] if item["unit_id"] == "TEST-unit-s1-single_A-1")
        unit["terminal_disposition"] = "died"
        unit["terminal_time"] = None
        self.assert_blocked(document, "terminal_time_missing")
        document = copy.deepcopy(self.animal_document)
        arm = next(item for item in document["arms"] if item["arm_id"] == "TEST-arm-s1-single_A")
        arm["unknown_analysis_unit_ids"] = list(arm["analyzed_unit_ids"])
        arm["analyzed_unit_ids"] = []
        self.assert_blocked(document, "unresolved_unknown_analysis_units")

    def test_observational_interventional_separation_and_fields(self):
        document = copy.deepcopy(self.human_observational_document)
        document["arms"][0]["randomization_declared"] = True
        with self.assertRaisesRegex(ValueError, "cannot invent randomization"):
            assess_combination_interaction_empirical_input(document)
        document = copy.deepcopy(self.human_observational_document)
        document["arms"][0]["allocation_basis"] = "researcher_assigned"
        with self.assertRaisesRegex(ValueError, "observed_exposure"):
            assess_combination_interaction_empirical_input(document)
        document = copy.deepcopy(self.human_observational_document)
        document["units"][0]["necropsied"] = True
        with self.assertRaisesRegex(ValueError, "cannot fabricate necropsy"):
            assess_combination_interaction_empirical_input(document)
        document = copy.deepcopy(self.human_observational_document)
        component = document["assignment_components"][0]
        component["component_kind"] = "cage"
        component["clusters_units"] = True
        with self.assertRaisesRegex(ValueError, "cannot declare cage"):
            assess_combination_interaction_empirical_input(document)
        document = copy.deepcopy(self.human_observational_document)
        arm = next(item for item in document["arms"] if item["control_kind"] == "unexposed_reference")
        arm["control_kind"] = "sham"
        with self.assertRaisesRegex(ValueError, "cannot invent sham/vehicle/untreated"):
            assess_combination_interaction_empirical_input(document)
        document = copy.deepcopy(self.human_observational_document)
        document["observational_design"]["new_user_or_incident"] = False
        self.assert_blocked(document, "observational_new_user_design_contradiction")
        document = copy.deepcopy(self.human_observational_document)
        document["observational_design"]["adherence_assessed"] = False
        self.assert_blocked(document, "observational_adherence_not_assessed")
        document = copy.deepcopy(self.human_observational_document)
        for arm in document["arms"]:
            arm["exposure_window"] = None
        self.assert_blocked(document, "observational_exposure_window_missing")
        document = copy.deepcopy(self.human_observational_document)
        document["design_class"] = "human_interventional"
        document["design_structure"] = "factorial_parallel"
        for arm in document["arms"]:
            arm["allocation_basis"] = "researcher_assigned"
            arm["exposure_window"] = None
            if arm["control_kind"] == "unexposed_reference":
                arm["control_kind"] = "vehicle"
        document["observational_design"] = None
        report = assess_combination_interaction_empirical_input(document)
        self.assertEqual("eligible_for_scoped_human_review", report["research_completeness"]["maximum_positive_claim"])
        document = copy.deepcopy(self.animal_document)
        document["arms"][0]["allocation_basis"] = "observed_exposure"
        with self.assertRaisesRegex(ValueError, "researcher_assigned"):
            assess_combination_interaction_empirical_input(document)

    def test_withdrawal_persistence_rechallenge_and_late_surveillance(self):
        document = copy.deepcopy(self.animal_document)
        document["cessation_design"]["administration_cessation_status"] = "not_closed"
        self.assert_blocked(document, "cessation_not_closed")
        document = copy.deepcopy(self.animal_document)
        document["cessation_design"]["exposure_persistence"]["measured"] = False
        self.assert_blocked(document, "persistence_not_measured")
        document = copy.deepcopy(self.animal_document)
        document["cessation_design"]["exposure_persistence"]["state"] = "no_persistent_exposure"
        document["cessation_design"]["exposure_persistence"]["persistent_agent_ids"] = ["TEST-persistent-editor"]
        self.assert_blocked(document, "persistence_state_contradiction")
        document = copy.deepcopy(self.animal_document)
        document["cessation_design"]["rechallenge"] = None
        self.assert_blocked(document, "rechallenge_not_declared")
        document = copy.deepcopy(self.animal_document)
        document["cessation_design"]["post_cessation_measurement_times"] = [Decimal(4)]
        self.assert_blocked(document, "repeated_post_cessation_times_missing")
        document = copy.deepcopy(self.animal_document)
        document["cessation_design"]["late_onset_horizon"] = None
        self.assert_blocked(document, "late_onset_horizon_invalid")
        document = measured_document("animal", persistent=True)
        report = assess_combination_interaction_empirical_input(document)
        self.assertEqual("eligible_for_scoped_human_review", report["research_completeness"]["maximum_positive_claim"])
        self.assertEqual("closed", report["cessation_summary"]["administration_cessation_status"])
        self.assertEqual("persistent_editor", report["cessation_summary"]["exposure_persistence_state"])
        self.assertTrue(report["cessation_summary"]["exposure_persistence_distinct_from_cessation"])
        self.assertFalse(report["cessation_summary"]["rechallenge_applicable"])
        late = next(item for item in document["requirements"] if item["domain"] == D5 and item["role"] == "late_onset_surveillance")
        delete_requirement(document, late["requirement_id"])
        self.assert_blocked(document, "mandatory_domain_role_missing")
        document = copy.deepcopy(self.animal_document)
        post_requirement = next(item for item in document["requirements"] if item["domain"] == D5 and item["role"] == "post_cessation_resolution_recurrence")
        post_obs = next(item for item in document["observations"] if item["requirement_id"] == post_requirement["requirement_id"])
        post_obs.update(status="unknown", status_reason="TEST-ONLY unknown post-cessation outcome.", detection_status="not_applicable", native_text=None)
        self.assert_blocked(document, "nonmeasured_required_record")

    def test_provenance_laundering_is_blocked(self):
        mutations = (
            lambda d: d.__setitem__("provenance", {**d["provenance"], "record_kind": "synthetic"}),
            lambda d: d["observations"][0]["provenance"].__setitem__("record_kind", "derived"),
            lambda d: d["assays"][0].__setitem__("direct_empirical", False),
            lambda d: d["requirements"][0]["provenance"].__setitem__("record_kind", "model"),
            lambda d: d["units"][0]["provenance"].__setitem__("record_kind", "proxy"),
            lambda d: d["qc_records"][0]["provenance"].__setitem__("record_kind", "qc_only"),
            lambda d: d["arms"][0]["provenance"].__setitem__("record_kind", "synthetic"),
            lambda d: d["strata"][0]["provenance"].__setitem__("record_kind", "synthetic"),
            lambda d: d["design_reporting"]["provenance"].__setitem__("record_kind", "synthetic"),
        )
        expected_codes = (
            "nonmeasured_provenance",
            "nonmeasured_or_indirect_record",
            "non_direct_measurement",
            "nonmeasured_provenance",
            "nonmeasured_provenance",
            "invalid_qc",
            "nonmeasured_provenance",
            "nonmeasured_provenance",
            "nonmeasured_provenance",
        )
        for index, mutate in enumerate(mutations):
            with self.subTest(index=index):
                document = copy.deepcopy(self.animal_document)
                mutate(document)
                report = assess_combination_interaction_empirical_input(document)
                self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])
                self.assertIn(expected_codes[index], blocked_codes(report))
                self.assertTrue(any(not gate["gate_passed_for_research_evidence"] for gate in report["evidence_gates"].values()))

    def test_non_native_inventory_is_ineligible(self):
        document = copy.deepcopy(self.animal_document)
        document["model_class"] = "ex_vivo"
        document["design_class"] = "ex_vivo"
        document["unit_kind"] = "culture"
        for stratum in document["strata"]:
            stratum["species_id"] = document["species_id"]
        document["design_structure"] = "other_declared"
        document["observational_design"] = None
        for unit in document["units"]:
            unit["necropsied"] = None
        for arm in document["arms"]:
            arm["allocation_basis"] = "researcher_assigned"
        for component in document["assignment_components"]:
            component["component_kind"] = "culture_vessel"
            component["clusters_units"] = True
        for endpoint_kind in ("systemic_exposure", "target_site_exposure", "pk_toxicokinetic", "pd_target_engagement", "cross_target"):
            assay = next(item for item in document["assays"] if item["assay_id"] == f"TEST-assay-{endpoint_kind}")
            assay["system_context"] = "ex_vivo"
        report = assess_combination_interaction_empirical_input(document)
        self.assertEqual("ineligible", report["research_completeness"]["evidence_status"])
        self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])
        self.assertTrue(all(not gate["gate_passed_for_research_evidence"] for gate in report["evidence_gates"].values()))
        self.assertTrue(all(gate["evidence_status"] == "ineligible" for gate in report["evidence_gates"].values()))

    def test_in_vitro_ddi_cannot_substitute_for_d2_native_exposure(self):
        document = copy.deepcopy(self.animal_document)
        requirement = next(item for item in document["requirements"] if item["domain"] == D2 and item["role"] == "component_systemic_exposure" and item["component_key"] == "A" and item["arm_id"] == "TEST-arm-s1-single_A")
        assay = next(item for item in document["assays"] if item["assay_id"] == requirement["assay_id"])
        assay["system_context"] = "in_vitro"
        assay["matrix"] = "in_vitro_matrix"
        self.assert_blocked(document, "d2_in_vitro_not_native_exposure")
        document = copy.deepcopy(self.animal_document)
        document["assays"][0]["system_context"] = "in_vitro"
        self.assert_blocked(document, "non_native_system_context")

    def test_within_unit_crossover_washout_and_common_units(self):
        document = measured_document("animal", design_structure="within_unit_crossover")
        self.assertEqual("eligible_for_scoped_human_review", assess_combination_interaction_empirical_input(document)["research_completeness"]["maximum_positive_claim"])
        document = copy.deepcopy(document)
        document["within_unit_design"]["washout_time"] = Decimal(0)
        self.assert_blocked(document, "zero_washout_declared")
        document = measured_document("animal", design_structure="within_unit_crossover")
        document["within_unit_design"]["carryover_assessed"] = False
        self.assert_blocked(document, "carryover_not_assessed")
        document = measured_document("animal", design_structure="within_unit_crossover")
        document["within_unit_design"]["period_order"] = ["A", "B", "AB", "positive_hazard", "none"]
        self.assert_blocked(document, "crossover_period_order_mismatch")
        document = measured_document("animal", design_structure="within_unit_crossover")
        arm = next(item for item in document["arms"] if item["arm_id"] == "TEST-arm-s1-single_B")
        arm["period_start"] = Decimal(0)
        arm["period_end"] = Decimal(4)
        self.assert_blocked(document, "crossover_washout_violation")
        document = measured_document("animal", design_structure="within_unit_crossover")
        for unit in document["units"]:
            if unit["unit_id"].endswith("common-2"):
                unit["assignment_component_ids"] = list(next(u for u in document["units"] if u["unit_id"].endswith("common-1"))["assignment_component_ids"])
        self.assert_blocked(document, "crossover_independent_unit_floor")
        document = copy.deepcopy(self.animal_document)
        unit = document["units"][0]
        other_arm = next(item for item in document["arms"] if item["arm_id"] != "TEST-arm-s1-single_A")
        other_arm["enrolled_unit_ids"] = sorted(set(other_arm["enrolled_unit_ids"]) | {unit["unit_id"]})
        other_arm["allocated_unit_ids"] = sorted(set(other_arm["allocated_unit_ids"]) | {unit["unit_id"]})
        other_arm["analyzed_unit_ids"] = sorted(set(other_arm["analyzed_unit_ids"]) | {unit["unit_id"]})
        with self.assertRaisesRegex(ValueError, "multiple arms"):
            assess_combination_interaction_empirical_input(document)


class CombinationInteractionScientificAuditRemediationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.animal = measured_document("animal")
        cls.human_observational = measured_document("human", "human_observational")
        cls.added = added_component_document("animal")
        cls.observational_added = added_component_document("human")
        cls.persistent = measured_document("animal", persistent=True)

    def assert_blocked(self, document, code):
        report = assess_combination_interaction_empirical_input(document)
        self.assertEqual("none", report["research_completeness"]["maximum_positive_claim"])
        self.assertIn(code, blocked_codes(report))
        self.assertTrue(all(not value for value in report["claim_flags"].values()))
        return report

    def assert_eligible(self, document):
        report = assess_combination_interaction_empirical_input(document)
        self.assertEqual("eligible_for_scoped_human_review", report["research_completeness"]["maximum_positive_claim"])
        self.assertTrue(all(not value for value in report["claim_flags"].values()))
        self.assertTrue(all(not item["claim_supported"] for item in report["readiness"].values()))
        return report

    def test_f1_claim_targets_and_narrower_contrast_support(self):
        for target in ("combined_use", "component_contribution"):
            with self.subTest(target=target):
                document = copy.deepcopy(self.animal)
                document["claim_target"] = target
                document["interaction_scale"] = "not_applicable"
                self.assert_eligible(document)
        self.assert_eligible(self.added)
        self.assert_eligible(self.observational_added)
        document = copy.deepcopy(self.animal)
        document["design_structure"] = "other_declared"
        next(arm for arm in document["arms"] if arm["arm_id"] == "TEST-arm-s1-negative_control")["control_kind"] = "active_comparator"
        bindings = document["contrast_support"]["stratum_contrasts"][0]["comparator_bindings"]
        bindings[:] = [binding for binding in bindings if binding["role"] != "negative_object"]
        bindings.append({
            "arm_id": "TEST-arm-s1-negative_control", "role": "dual_control", "active_comparator_label": None,
            "rationale": "TEST-ONLY genuine dual-control-only alternative replacing negative-object scope for declared interaction contrast.",
        })
        self.assert_eligible(document)
        document = copy.deepcopy(self.added)
        document["claim_target"] = "interaction_departure"
        document["interaction_scale"] = "additive"
        self.assert_blocked(document, "required_arm_role_missing")
        document = copy.deepcopy(self.added)
        delete_arm(document, "TEST-arm-s1-single_A")
        self.assert_blocked(document, "required_arm_role_missing")
        document = copy.deepcopy(self.added)
        delete_arm(document, "TEST-arm-s1-combination_AB")
        self.assert_blocked(document, "contrast_stratum_scope_mismatch")
        document = copy.deepcopy(self.observational_added)
        binding = next(
            binding for binding in document["contrast_support"]["stratum_contrasts"][0]["comparator_bindings"]
            if binding["role"] == "active_precipitant"
        )
        binding["active_comparator_label"] = ""
        with self.assertRaisesRegex(ValueError, "active_comparator_label"):
            assess_combination_interaction_empirical_input(document)
        document = copy.deepcopy(self.animal)
        document["interaction_scale"] = "not_applicable"
        with self.assertRaisesRegex(ValueError, "interaction_scale"):
            assess_combination_interaction_empirical_input(document)

    def test_f2_observational_time_zero_orders_and_comparator_anchors(self):
        self.assert_eligible(self.human_observational)
        self.assert_eligible(self.observational_added)
        document = copy.deepcopy(self.human_observational)
        window = next(arm for arm in document["arms"] if arm["exposure_group"] == "AB")["exposure_window"]
        window["first_coexposure_time"] = Decimal(1)
        self.assert_blocked(document, "observational_ab_time_zero_invalid")
        document = copy.deepcopy(self.human_observational)
        window = next(arm for arm in document["arms"] if arm["exposure_group"] == "AB")["exposure_window"]
        window["initiation_order"] = "B_first"
        self.assert_blocked(document, "observational_ab_time_zero_invalid")
        document = copy.deepcopy(self.human_observational)
        window = next(arm for arm in document["arms"] if arm["exposure_group"] == "AB")["exposure_window"]
        window["time_varying_confounding_assessed"] = False
        self.assert_blocked(document, "observational_time_varying_or_sensitivity_gap")
        document = copy.deepcopy(self.human_observational)
        window = next(arm for arm in document["arms"] if arm["exposure_group"] == "A")["exposure_window"]
        window["contrast_anchor_time"] = Decimal(1)
        self.assert_blocked(document, "observational_comparator_anchor_mismatch")
        document = copy.deepcopy(self.human_observational)
        document["observational_design"]["depletion_of_susceptibles_handled"] = False
        self.assert_blocked(document, "observational_depletion_not_handled")
        document = copy.deepcopy(self.human_observational)
        window = next(arm for arm in document["arms"] if arm["exposure_group"] == "AB")["exposure_window"]
        window["B_initiation_time"] = Decimal(2)
        self.assert_blocked(document, "observational_regimen_initiation_mismatch")
        document = copy.deepcopy(self.human_observational)
        window = next(arm for arm in document["arms"] if arm["exposure_group"] == "AB")["exposure_window"]
        window["followup_start"] = Decimal(1)
        next(item for item in document["observations"] if item["domain"] == D2 and item["arm_id"] == "TEST-arm-s1-combination_AB")["actual_time"] = Decimal(0)
        self.assert_blocked(document, "observation_before_followup_start")
        for order in ("A_first", "B_first"):
            with self.subTest(delayed_order=order):
                document = delayed_observational_document(order)
                report = self.assert_eligible(document)
                self.assertTrue(any(
                    observation["domain"] == D1 and observation["phase"] == "baseline" and observation["actual_time"] == 0
                    for observation in report["observations"]
                ))
                self.assertTrue(any(
                    observation["domain"] == D3 and observation["phase"] == "baseline" and observation["actual_time"] == 0
                    for observation in report["observations"]
                ))
                document = delayed_observational_document(order)
                window = next(arm for arm in document["arms"] if arm["exposure_group"] == "AB")["exposure_window"]
                window["followup_start"] = window["start"] = Decimal(0)
                self.assert_blocked(document, "observational_ab_time_zero_invalid")
                document = delayed_observational_document(order)
                window = next(arm for arm in document["arms"] if arm["exposure_group"] == "AB")["exposure_window"]
                window["initiation_order"] = "B_first" if order == "A_first" else "A_first"
                self.assert_blocked(document, "observational_ab_time_zero_invalid")
                document = delayed_observational_document(order)
                observation = next(item for item in document["observations"] if item["domain"] == D2 and item["arm_id"] == "TEST-arm-s1-combination_AB")
                observation["actual_time"] = Decimal(0)
                self.assert_blocked(document, "observation_before_followup_start")
                document = delayed_observational_document(order)
                window = next(arm for arm in document["arms"] if arm["exposure_group"] == "A")["exposure_window"]
                window["contrast_anchor_time"] = Decimal(0)
                self.assert_blocked(document, "observational_comparator_anchor_mismatch")

    def test_f3_d2_typed_pk_pd_subroles_and_matched_comparisons(self):
        self.assert_eligible(self.animal)
        document = copy.deepcopy(self.animal)
        document["contrast_support"]["pk_comparisons"] = [
            comparison for comparison in document["contrast_support"]["pk_comparisons"] if comparison["component_key"] != "A"
        ]
        self.assert_blocked(document, "pk_same_component_comparison_missing")
        document = copy.deepcopy(self.animal)
        document["contrast_support"]["pk_comparisons"][0]["sampling_times"] = [Decimal(0)]
        self.assert_blocked(document, "pk_comparison_sampling_matrix_mismatch")
        document = copy.deepcopy(self.animal)
        document["contrast_support"]["pk_comparisons"][0]["direction"] = "PD"
        self.assert_blocked(document, "pk_direction_mismatch")
        document = copy.deepcopy(self.animal)
        requirement = next(item for item in document["requirements"] if item["domain"] == D2 and item["role"] == "pk_toxicokinetic_measurement")
        requirement["schedule"] = [{"time": Decimal(0), "phase": "baseline"}]
        self.assert_blocked(document, "d2_overlap_baseline_only")
        document = copy.deepcopy(self.animal)
        assay = next(item for item in document["assays"] if item["endpoint_kind"] == "genome_integrity")
        assay["detectable_kinds"] = ["not_applicable"]
        self.assert_blocked(document, "assay_detectable_kind_mismatch")
        document = copy.deepcopy(self.animal)
        requirement = next(item for item in document["requirements"] if item["domain"] == D2 and item["role"] == "component_systemic_exposure")
        requirement["arm_id"] = next(arm["arm_id"] for arm in document["arms"] if arm["exposure_group"] == "none")
        with self.assertRaisesRegex(ValueError, "stratum|arm|cohort"):
            assess_combination_interaction_empirical_input(document)
        document = copy.deepcopy(self.animal)
        arm = next(arm for arm in document["arms"] if arm["exposure_group"] == "AB")
        arm["role_applicability"]["D2"]["pd_target_engagement_measurement"]["applicable"] = False
        self.assert_blocked(document, "interaction_pd_role_not_applicable")
        document = copy.deepcopy(self.animal)
        assay = next(item for item in document["assays"] if item["endpoint_kind"] == "pd_target_engagement")
        assay["detectable_kinds"] = ["not_applicable"]
        self.assert_blocked(document, "d2_assay_detectable_kind_mismatch")
        document = copy.deepcopy(self.animal)
        document["contrast_support"]["pk_comparisons"][0]["object_or_precipitant"] = "precipitant"
        self.assert_blocked(document, "pk_direction_object_component_mismatch")
        document = copy.deepcopy(self.animal)
        document["contrast_support"]["pk_comparisons"][0]["direction"] = "A_to_B"
        self.assert_blocked(document, "pk_direction_object_component_mismatch")
        document = copy.deepcopy(self.animal)
        document["contrast_support"]["pk_comparisons"][0]["moiety"] = "active_moiety"
        self.assert_blocked(document, "pk_comparison_moiety_assay_mismatch")
        document = copy.deepcopy(self.animal)
        assay = next(item for item in document["assays"] if item["endpoint_kind"] == "pk_toxicokinetic")
        assay["measured_moieties"] = ["parent", "active_moiety"]
        comparison = copy.deepcopy(document["contrast_support"]["pk_comparisons"][0])
        comparison["comparison_id"] = "TEST-pk-comparison-active-moiety"
        comparison["moiety"] = "active_moiety"
        document["contrast_support"]["pk_comparisons"].append(comparison)
        self.assert_eligible(document)

    def test_f4_d3_layers_denominators_incidence_and_pathology(self):
        self.assert_eligible(self.animal)
        self.assert_eligible(self.human_observational)
        document = copy.deepcopy(self.animal)
        arm = next(arm for arm in document["arms"] if arm["exposure_group"] == "AB")
        arm["evaluated_unit_ids"].pop()
        self.assert_blocked(document, "d3_competing_loss_excluded")
        document = copy.deepcopy(self.animal)
        arm = next(arm for arm in document["arms"] if arm["exposure_group"] == "AB")
        arm["necropsied_unit_ids"].pop()
        self.assert_blocked(document, "d3_necropsy_denominator_mismatch")
        document = copy.deepcopy(self.animal)
        observation = next(item for item in document["observations"] if item.get("evidence_layer") == "pathology_confirmed_neoplasia" and item["domain"] == D3)
        observation["pathology_confirmation_status"] = "not_confirmed"
        self.assert_blocked(document, "pathology_confirmation_mismatch")
        document = copy.deepcopy(self.animal)
        observation = next(item for item in document["observations"] if item["domain"] == D3 and item.get("organism_incidence_status") == "negative")
        observation["baseline_prevalence_status"] = "present"
        self.assert_blocked(document, "incident_disease_baseline_mismatch")
        document = copy.deepcopy(self.animal)
        assay = next(item for item in document["assays"] if item["endpoint_kind"] == "blinded_pathology")
        assay["covered_organ_tissue_ids"].pop()
        self.assert_blocked(document, "d3_organ_tissue_coverage_mismatch")
        document = copy.deepcopy(self.animal)
        assay = next(item for item in document["assays"] if item["endpoint_kind"] == "blinded_pathology")
        assay["matrix"] = "other_in_vivo_matrix"
        self.assert_blocked(document, "assay_matrix_mismatch")
        document = copy.deepcopy(self.animal)
        tumor = next(item for item in document["observations"] if item["domain"] == D3 and item.get("event_count") == 0)
        tumor["detection_status"] = "positive"
        self.assert_blocked(document, "d3_pathology_cross_role_inconsistent")
        document = copy.deepcopy(self.animal)
        tumor = next(item for item in document["observations"] if item["domain"] == D3 and item.get("event_count") == 0)
        pathology = next(
            item for item in document["observations"]
            if item["domain"] == D3 and item["arm_id"] == tumor["arm_id"] and item["unit_id"] == tumor["unit_id"]
            and item["scheduled_time"] == tumor["scheduled_time"] and item["observation_id"] != tumor["observation_id"]
            and item.get("organism_incidence_status") == "negative"
        )
        for observation in (tumor, pathology):
            observation.update(
                detection_status="positive", pathology_confirmation_status="confirmed_positive",
                organism_incidence_status="positive", native_text="TEST-ONLY positive pathology-confirmed neoplasia.",
            )
        tumor["event_count"] = 1
        tumor["latency_time"] = Decimal(8)
        self.assert_blocked(document, "latency_exceeds_observation_horizon")

    def test_f5_d4_unexpected_occurrences_additional_categories_and_function(self):
        self.assert_eligible(self.animal)
        for occurrence_kind in ("unexpected_off_schedule", "additional_same_time"):
            with self.subTest(occurrence_kind=occurrence_kind):
                document = copy.deepcopy(self.animal)
                record = copy.deepcopy(next(item for item in document["adverse_records"] if item["category"] == "metabolic"))
                record.update(
                    adverse_id=f"TEST-adverse-{occurrence_kind}", occurrence_kind=occurrence_kind,
                    endpoint_role="unexpected_adverse_occurrence", harm_outcome="worse_or_adverse", severity="moderate",
                    onset_time=Decimal(1), duration=Decimal("0.5"), outcome_status="resolved", attribution="possible",
                    expectedness="unexpected", event_unit_ids=[record["unit_id"]],
                    terminology={**record["terminology"], "smq_hit": True, "smq_confirmed_event": True},
                    native_text="TEST-ONLY retained unexpected measured outcome; never scheduled coverage.",
                )
                if occurrence_kind == "unexpected_off_schedule":
                    record["scheduled_time"] = record["actual_time"] = Decimal("1.5")
                    record["person_time"] = record["followup_time"] = Decimal("1.5")
                    if record["exposed_unit_ids"]:
                        record["exposure_time"] = Decimal("1.5")
                document["adverse_records"].append(record)
                report = self.assert_eligible(document)
                self.assertIn(record["adverse_id"], report["domain_summaries"][D4]["unexpected_or_additional_adverse_record_ids"])
                self.assertTrue(all(
                    record["adverse_id"] not in time_row["included_record_ids"]
                    for row in report["domain_summaries"][D4]["requirement_rows"] for time_row in row["time_rows"]
                ))
        additional = measured_document("animal", additional_adverse_categories=("dermatologic_additional",))
        self.assert_eligible(additional)
        requirement = next(item for item in additional["requirements"] if item["role"] == "dermatologic_additional")
        delete_requirement(additional, requirement["requirement_id"])
        self.assert_blocked(additional, "mandatory_domain_role_missing")
        document = copy.deepcopy(self.animal)
        record = next(item for item in document["adverse_records"] if item["category"] == "direct_function_mortality")
        record["endpoint_role"] = "system_coverage"
        self.assert_blocked(document, "adverse_endpoint_role_mismatch")
        document = copy.deepcopy(self.animal)
        arm = next(arm for arm in document["arms"] if arm["exposure_group"] == "AB")
        arm["role_applicability"]["D4"]["direct_function_mortality"]["applicable"] = False
        self.assert_blocked(document, "populated_role_marked_not_applicable")
        document = copy.deepcopy(self.animal)
        record = next(item for item in document["adverse_records"] if item["category"] == "metabolic")
        record["at_risk_unit_ids"].pop()
        self.assert_blocked(document, "adverse_at_risk_denominator_mismatch")
        document = copy.deepcopy(self.animal)
        record = next(item for item in document["adverse_records"] if item["category"] == "metabolic")
        record.update(severity="fatal", outcome_status="fatal")
        self.assert_blocked(document, "grade5_mortality_semantics_mismatch")
        document = copy.deepcopy(self.animal)
        record = next(item for item in document["adverse_records"] if item["category"] == "direct_function_mortality")
        record["surrogate_only"] = True
        self.assert_blocked(document, "clinical_event_surrogate_substitution")
        document = copy.deepcopy(self.animal)
        record = next(item for item in document["adverse_records"] if item["harm_outcome"] == "no_adverse_outcome")
        record["terminology"]["smq_hit"] = True
        self.assert_blocked(document, "no_harm_field_mismatch")
        document = copy.deepcopy(self.animal)
        record = copy.deepcopy(next(item for item in document["adverse_records"] if item["category"] == "metabolic" and item["arm_id"] == "TEST-arm-s1-combination_AB"))
        record.update(
            adverse_id="TEST-adverse-post-discontinuation", occurrence_kind="unexpected_off_schedule",
            endpoint_role="unexpected_adverse_occurrence", scheduled_time=Decimal(4), actual_time=Decimal(4), phase="post_cessation",
            onset_time=Decimal("3.5"), duration=Decimal("0.5"), harm_outcome="worse_or_adverse", severity="moderate",
            outcome_status="resolved", attribution="possible", seriousness="serious", expectedness="unexpected",
            person_time=Decimal(4), exposure_time=Decimal(4), followup_time=Decimal(4),
            ascertainment_window="post_discontinuation", treatment_discontinued=True, post_discontinuation_event=True,
            event_unit_ids=[record["unit_id"]],
            terminology={**record["terminology"], "smq_hit": True, "smq_confirmed_event": True},
            native_text="TEST-ONLY retained post-discontinuation clinical occurrence.",
        )
        document["adverse_records"].append(record)
        document["cessation_design"]["post_discontinuation_event_unit_ids"] = [record["unit_id"]]
        self.assert_eligible(document)
        document["cessation_design"]["post_discontinuation_event_unit_ids"] = []
        self.assert_blocked(document, "post_discontinuation_event_denominator_mismatch")

    def test_f6_d5_administration_activity_edit_clone_and_persistent_paths(self):
        self.assert_eligible(self.animal)
        self.assert_eligible(self.persistent)
        document = measured_document("animal", design_structure="within_unit_crossover", persistent=True)
        self.assert_blocked(document, "persistent_subject_crossover_invalid")
        document = copy.deepcopy(self.animal)
        document["cessation_design"]["component_administration_cessation"]["A"]["cessation_time"] = Decimal(1)
        self.assert_blocked(document, "component_cessation_before_last_administration")
        document = copy.deepcopy(self.animal)
        document["cessation_design"]["rechallenge"]["rechallenge_time"] = Decimal("3.5")
        self.assert_blocked(document, "rechallenge_washout_incomplete")
        document = copy.deepcopy(self.animal)
        document["cessation_design"]["rechallenge"]["eligible_unit_ids"].pop()
        self.assert_blocked(document, "rechallenge_naive_unit_mismatch")
        document = copy.deepcopy(self.animal)
        document["cessation_design"]["rechallenge"]["applicable"] = False
        self.assert_blocked(document, "rechallenge_not_applicable_without_persistence")
        document = copy.deepcopy(self.persistent)
        arm = next(arm for arm in document["arms"] if arm["exposure_group"] == "AB")
        arm["role_applicability"]["D5"]["late_onset_surveillance"]["applicable"] = False
        self.assert_blocked(document, "late_surveillance_not_applicable")
        document = copy.deepcopy(self.animal)
        document["cessation_design"]["exposure_state_dependence"] = "sequential_state_dependent"
        self.assert_blocked(document, "exposure_state_dependence_mismatch")
        document = copy.deepcopy(self.animal)
        document["cessation_design"]["biological_activity_cessation"]["editor"]["state"] = "persistent"
        self.assert_blocked(document, "activity_exposure_persistence_mismatch")
        document = copy.deepcopy(self.animal)
        unit = next(item for item in document["units"] if item["unit_id"] == "TEST-unit-s1-combination_AB-1")
        unit["terminal_disposition"] = "died"
        self.assert_blocked(document, "all_cause_death_denominator_mismatch")
        document = copy.deepcopy(self.animal)
        unit = next(item for item in document["units"] if item["unit_id"] == "TEST-unit-s1-combination_AB-1")
        unit["terminal_disposition"] = "withdrawn"
        self.assert_blocked(document, "study_withdrawal_denominator_mismatch")
        for code in ("D2", "D3", "D4", "D5"):
            with self.subTest(all_domain_na=code):
                document = copy.deepcopy(self.animal)
                arm = next(arm for arm in document["arms"] if arm["exposure_group"] == "AB")
                for slot in arm["role_applicability"][code].values():
                    slot["applicable"] = False
                self.assert_blocked(document, "domain_role_applicability_empty")
        document = copy.deepcopy(self.animal)
        assay = next(item for item in document["assays"] if item["endpoint_kind"] == "late_surveillance")
        assay["matrix"] = "other_in_vivo_matrix"
        self.assert_blocked(document, "assay_matrix_mismatch")
        document = copy.deepcopy(self.animal)
        persistent_unit = "TEST-unit-s1-combination_AB-1"
        next(
            observation for observation in document["observations"]
            if observation["unit_id"] == persistent_unit and observation["phase"] == "rechallenge"
        )["rechallenge_evidence_role"] = "context_only_persistent"
        cessation = document["cessation_design"]
        cessation["exposure_persistence"].update(state="persistent_editor", persistent_agent_ids=["TEST-persistent-editor"])
        cessation["biological_activity_cessation"]["editor"].update(state="persistent", cessation_time=None)
        cessation["edit_persistence"].update(state="persistent", persistent_unit_ids=[persistent_unit])
        cessation["downstream_persistence"].update(
            clone_state="persistent", lesion_state="persistent", persistent_unit_ids=[persistent_unit]
        )
        for field in ("eligible_unit_ids", "naive_unit_ids"):
            cessation["rechallenge"][field] = [unit for unit in cessation["rechallenge"][field] if unit != persistent_unit]
        report = self.assert_blocked(document, "common_completer_floor")
        row = next(
            row for row in report["domain_summaries"][D5]["requirement_rows"]
            if row["arm_id"] == "TEST-arm-s1-combination_AB" and row["role"] == "rechallenge_response"
        )
        self.assertEqual(1, len(row["expected_analyzed_unit_ids"]))
        self.assertTrue(all(persistent_unit not in time_row["included_unit_ids"] for time_row in row["time_rows"]))

    def test_f7_structured_component_and_shared_background_identity(self):
        self.assert_eligible(self.animal)
        document = copy.deepcopy(self.animal)
        arm = next(arm for arm in document["arms"] if arm["exposure_group"] == "AB")
        arm["exposure_identity"]["components"]["A"]["dose"] = Decimal(9)
        with self.assertRaisesRegex(ValueError, "identity mismatch"):
            assess_combination_interaction_empirical_input(document)
        document = copy.deepcopy(self.animal)
        arm = next(arm for arm in document["arms"] if arm["exposure_group"] == "AB")
        arm["exposure_identity"]["components"]["B"]["vehicle_id"] = "TEST-other-vehicle"
        with self.assertRaisesRegex(ValueError, "identity mismatch"):
            assess_combination_interaction_empirical_input(document)
        document = copy.deepcopy(self.animal)
        arm = next(arm for arm in document["arms"] if arm["exposure_group"] == "AB")
        arm["exposure_identity"]["shared_background"]["uniform_for_declared_contrast"] = False
        self.assert_blocked(document, "contrast_shared_background_not_uniform")
        document = copy.deepcopy(self.animal)
        arm = next(arm for arm in document["arms"] if arm["exposure_group"] == "A")
        arm["exposure_identity"]["shared_background"]["background_id"] = "TEST-other-background"
        self.assert_blocked(document, "contrast_shared_background_not_uniform")

    def test_f8_unknown_shared_components_fail_closed_and_cross_arm_aliases(self):
        self.assert_eligible(self.animal)
        for kind in ("other", "cohort"):
            with self.subTest(kind=kind):
                document = copy.deepcopy(self.animal)
                component = document["assignment_components"][0]
                component["component_kind"] = kind
                component["clusters_units"] = False
                with self.assertRaisesRegex(ValueError, "fail closed"):
                    assess_combination_interaction_empirical_input(document)
        document = copy.deepcopy(self.animal)
        a_unit = next(unit for unit in document["units"] if unit["unit_id"] == "TEST-unit-s1-single_A-1")
        ab_unit = next(unit for unit in document["units"] if unit["unit_id"] == "TEST-unit-s1-combination_AB-1")
        component = next(item for item in document["assignment_components"] if item["component_id"] == a_unit["assignment_component_ids"][0])
        component["component_kind"] = "other"
        ab_unit["assignment_component_ids"] = list(a_unit["assignment_component_ids"])
        self.assert_blocked(document, "cross_arm_assignment_alias")

    def test_f9_native_baseline_prevalence_and_competing_terminal_pathology(self):
        document = copy.deepcopy(self.animal)
        pathology_requirements = [
            requirement for requirement in document["requirements"]
            if requirement["domain"] == D3 and requirement["role"] in {
                "tumor_incidence_latency_multiplicity", "blinded_multi_organ_pathology_metastasis_and_cause",
            }
        ]
        for requirement in pathology_requirements:
            requirement["schedule"].insert(0, {"time": Decimal(0), "phase": "baseline"})
            arm = next(arm for arm in document["arms"] if arm["arm_id"] == requirement["arm_id"])
            for unit_id in arm["analyzed_unit_ids"]:
                template = next(
                    observation for observation in document["observations"]
                    if observation["requirement_id"] == requirement["requirement_id"]
                    and observation["unit_id"] == unit_id and observation["scheduled_time"] == Decimal(7)
                )
                baseline = copy.deepcopy(template)
                positive = unit_id == "TEST-unit-s1-combination_AB-1"
                baseline.update(
                    observation_id=f"TEST-baseline-{template['observation_id']}", scheduled_time=Decimal(0), actual_time=Decimal(0),
                    phase="baseline", disease_temporality="baseline_prevalent", organism_incidence_status="not_applicable",
                    baseline_prevalence_status="present" if positive else "absent",
                    pathology_confirmation_status="confirmed_positive" if positive else "confirmed_negative",
                    detection_status="positive" if positive else "negative",
                    native_text="TEST-ONLY baseline prevalent pathology, excluded from incident counts." if positive else "TEST-ONLY no baseline prevalent pathology.",
                )
                if requirement["role"] == "tumor_incidence_latency_multiplicity":
                    baseline["event_count"] = 1 if positive else 0
                    baseline["latency_time"] = None
                else:
                    baseline["metastasis_present"] = positive
                document["observations"].append(baseline)
        self.assert_eligible(document)

        document = measured_document("human", "human_observational", units_per_arm=3)
        unit_id = "TEST-unit-s1-combination_AB-3"
        unit = next(item for item in document["units"] if item["unit_id"] == unit_id)
        unit["terminal_disposition"] = "died"
        unit["terminal_time"] = Decimal(2)
        arm = next(item for item in document["arms"] if item["arm_id"] == "TEST-arm-s1-combination_AB")
        arm["analyzed_unit_ids"].remove(unit_id)
        arm["exclusions"].append({
            "unit_id": unit_id,
            "reason": "TEST-ONLY competing death before later schedules; retained in evaluated terminal pathology, not hidden.",
        })
        cessation = document["cessation_design"]
        cessation["all_cause_death_unit_ids"] = [unit_id]
        for field in ("eligible_unit_ids", "naive_unit_ids"):
            cessation["rechallenge"][field] = [unit for unit in cessation["rechallenge"][field] if unit != unit_id]
        requirement_roles = {requirement["requirement_id"]: requirement["role"] for requirement in document["requirements"]}
        for observation in document["observations"]:
            if observation["unit_id"] == unit_id and requirement_roles[observation["requirement_id"]] in {
                "tumor_incidence_latency_multiplicity", "blinded_multi_organ_pathology_metastasis_and_cause",
            }:
                observation["actual_time"] = Decimal(2)
                observation["evaluation_context"] = "competing_terminal_event"
                observation["native_text"] = "TEST-ONLY competing terminal pathology retained at actual death; negative neoplasia detection."
        document["observations"] = [
            observation for observation in document["observations"]
            if not (observation["unit_id"] == unit_id and observation["actual_time"] > Decimal(2))
        ]
        document["adverse_records"] = [
            record for record in document["adverse_records"]
            if not (record["unit_id"] == unit_id and record["category"] != "direct_function_mortality")
        ]
        mortality = next(record for record in document["adverse_records"] if record["unit_id"] == unit_id)
        mortality.update(
            at_risk_unit_ids=sorted(arm["allocated_unit_ids"]), exposed_unit_ids=sorted(arm["allocated_unit_ids"]),
            event_unit_ids=[unit_id], harm_outcome="worse_or_adverse", severity="fatal",
            onset_time=Decimal(1), duration=Decimal(1), outcome_status="fatal", attribution="unrelated",
            seriousness="serious", expectedness="unexpected", all_cause_mortality=True, adverse_event_related_death=False,
            native_text="TEST-ONLY all-cause death retained separately from AE-related death and terminal pathology.",
        )
        report = self.assert_eligible(document)
        competing = [
            observation for observation in report["observations"]
            if observation["unit_id"] == unit_id and observation["evaluation_context"] == "competing_terminal_event"
        ]
        self.assertEqual(2, len(competing))
        self.assertTrue({observation["observation_id"] for observation in competing}.issubset(
            set(report["domain_summaries"][D3]["measured_record_ids"])
        ))
        allocation = next(
            row for row in report["allocation_conservation"]
            if row["arm_id"] == "TEST-arm-s1-combination_AB"
        )
        self.assertEqual(3, allocation["evaluated_n"])
        self.assertEqual(1, allocation["excluded_n"])
        for row in report["domain_summaries"][D3]["requirement_rows"]:
            if row["arm_id"] == "TEST-arm-s1-combination_AB" and row["role"] in {
                "tumor_incidence_latency_multiplicity", "blinded_multi_organ_pathology_metastasis_and_cause",
            }:
                self.assertEqual(2, len(row["expected_analyzed_unit_ids"]))
                self.assertEqual(2, len(row["common_completer_unit_ids"]))
        next(
            observation for observation in document["observations"]
            if observation["evaluation_context"] == "competing_terminal_event"
        )["actual_time"] = Decimal(3)
        self.assert_blocked(document, "competing_terminal_evaluation_mismatch")

    def test_f10_persistent_rechallenge_context_present_absent_and_forged(self):
        document, observation_id = mixed_persistent_rechallenge_document()
        report = self.assert_eligible(document)
        self.assertIn(observation_id, report["domain_summaries"][D5]["rechallenge_context_only_record_ids"])
        self.assertNotIn(observation_id, report["domain_summaries"][D5]["measured_record_ids"])
        self.assertEqual(
            "context_only_persistent",
            next(item for item in report["observations"] if item["observation_id"] == observation_id)["rechallenge_evidence_role"],
        )
        assessment = next(item for item in report["observation_assessments"] if item["observation_id"] == observation_id)
        self.assertEqual("measured_context_only_ineligible_for_naive_rechallenge", assessment["empirical_status"])
        self.assertIn(empirical.RECHALLENGE_CONTEXT_ONLY_EXCLUSION_CODE, assessment["blocking_codes"])
        self.assertEqual(
            next(item for item in report["observations"] if item["observation_id"] == observation_id)["native_text"],
            assessment["native_text"],
        )
        present_report = report
        row = next(
            row for row in report["domain_summaries"][D5]["requirement_rows"]
            if row["arm_id"] == "TEST-arm-s1-combination_AB" and row["role"] == "rechallenge_response"
        )
        self.assertEqual(2, len(row["expected_analyzed_unit_ids"]))
        document, observation_id = mixed_persistent_rechallenge_document()
        next(item for item in document["observations"] if item["observation_id"] == observation_id)["rechallenge_evidence_role"] = "eligible_naive_rechallenge"
        self.assert_blocked(document, "rechallenge_context_eligibility_mismatch")
        document, observation_id = mixed_persistent_rechallenge_document(absent=True)
        report = self.assert_eligible(document)
        self.assertNotIn(observation_id, report["domain_summaries"][D5]["measured_record_ids"])
        self.assertNotIn(observation_id, report["domain_summaries"][D5]["rechallenge_context_only_record_ids"])
        self.assertEqual(present_report["evidence_gates"][D5], report["evidence_gates"][D5])
        for field in (
            "measured_record_ids", "positive_detection_record_ids", "negative_or_zero_detection_record_ids",
            "below_lod_or_loq_record_ids", "unknown_or_nonmeasured_record_ids", "requirement_rows",
        ):
            self.assertEqual(present_report["domain_summaries"][D5][field], report["domain_summaries"][D5][field])
        document, observation_id = mixed_persistent_rechallenge_document()
        forged = assess_combination_interaction_empirical_input(document)
        next(item for item in forged["observations"] if item["observation_id"] == observation_id)["rechallenge_evidence_role"] = "eligible_naive_rechallenge"
        with self.assertRaisesRegex(ValueError, "inconsistent"):
            encode_combination_interaction_empirical(forged)
        document, observation_id = mixed_persistent_rechallenge_document()
        forged = assess_combination_interaction_empirical_input(document)
        assessment = next(item for item in forged["observation_assessments"] if item["observation_id"] == observation_id)
        assessment["empirical_status"] = "measured_eligible"
        assessment["blocking_codes"] = []
        with self.assertRaisesRegex(ValueError, "inconsistent"):
            encode_combination_interaction_empirical(forged)


class CombinationInteractionRobustnessTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.document = measured_document("animal")
        cls.report = assess_combination_interaction_empirical_input(cls.document)

    def test_exact_public_names_and_domains(self):
        self.assertEqual("baseevidence-combination-interaction-empirical-input/1", INPUT_SCHEMA_ID)
        self.assertEqual("baseevidence-combination-interaction-empirical/1", SCHEMA_ID)
        self.assertEqual("offline_deterministic_combination_interaction_independent_unit_evidence_accounting", empirical.ANALYSIS_KIND)
        self.assertEqual("combination_interaction_empirical", empirical.SCOPE_KEY)
        self.assertEqual(
            (
                "combination_interaction_empirical.component_resolved_design_allocation_and_exposure_attribution",
                "combination_interaction_empirical.component_specific_pharmacology_and_overlap_exposure",
                "combination_interaction_empirical.genomic_instability_clonal_expansion_and_neoplasia",
                "combination_interaction_empirical.multi_system_adverse_outcomes_and_functional_harm",
                "combination_interaction_empirical.post_cessation_resolution_rechallenge_and_late_onset_surveillance",
            ),
            EMPIRICAL_DOMAINS,
        )
        self.assertEqual(
            {
                "component_resolved_design_allocation_and_exposure_attribution",
                "component_specific_pharmacology_and_overlap_exposure",
                "genomic_instability_clonal_expansion_and_neoplasia",
                "multi_system_adverse_outcomes_and_functional_harm",
                "post_cessation_resolution_rechallenge_and_late_onset_surveillance",
            },
            set(DOMAIN_LEDGER_KEYS.values()),
        )

    def test_forged_native_report_mirrors_are_rejected(self):
        mutations = (
            lambda report: report["research_completeness"].update(maximum_positive_claim="safe_and_effective"),
            lambda report: report["research_completeness"].update(evidence_status="not_assessed"),
            lambda report: report["evidence_gates"][D1].update(gate_passed_for_research_evidence=False),
            lambda report: report["evidence_gates"][D2]["blocking_codes"].append("forged"),
            lambda report: report["allocation_conservation"][0].update(analyzed_n=999),
            lambda report: report["resource_usage"]["budget"].update(required_combinations=0),
            lambda report: report["claim_flags"].update(clinical_safety_established=True),
            lambda report: report["readiness"]["intervention_authorized"].update(claim_supported=True),
            lambda report: report["observation_assessments"][0].update(empirical_status="not_measured_or_ineligible"),
            lambda report: report["domain_summaries"][D4].update(gap_count=999),
            lambda report: report["evidence_ledger"][DOMAIN_LEDGER_KEYS[D1]]["provenance"].update(record_kind="synthetic"),
            lambda report: report["cessation_summary"].update(exposure_persistence_distinct_from_cessation=False),
            lambda report: report["contrast_support"]["stratum_contrasts"].clear(),
        )
        for mutate in mutations:
            forged = copy.deepcopy(self.report)
            mutate(forged)
            with self.assertRaisesRegex(ValueError, "inconsistent"):
                empirical._validate_emitted_report(forged)

    def test_hash_seed_determinism_for_complete_report(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "complete.json"
            source.write_bytes(encoded(self.document))
            script = (
                "import hashlib,sys; from baseevidence.combination_interaction_empirical import *; "
                "r=assess_combination_interaction_empirical_input(load_combination_interaction_empirical_input(sys.argv[1])); "
                "print(hashlib.sha256(encode_combination_interaction_empirical(r)).hexdigest())"
            )
            outputs = []
            for seed in ("0", "1", "42"):
                environment = dict(os.environ, PYTHONPATH=str(REPO_ROOT / "src"), PYTHONHASHSEED=seed)
                outputs.append(subprocess.check_output([sys.executable, "-B", "-c", script, str(source)], env=environment))
            self.assertEqual(1, len(set(outputs)))

    def test_malformed_hostile_json_and_file_bounds(self):
        with self.assertRaisesRegex(ValueError, "duplicate JSON object key"):
            empirical._bounded_json_loads(b'{"a":1,"a":2}')
        with self.assertRaisesRegex(ValueError, "non-finite"):
            empirical._bounded_json_loads(b'{"a":NaN}')
        with self.assertRaisesRegex(ValueError, "non-finite"):
            empirical._bounded_json_loads(b'{"a":Infinity}')
        with self.assertRaisesRegex(ValueError, "native decimal/digit bound"):
            empirical._bounded_json_loads(b'{"a":1e999}')
        with self.assertRaisesRegex(ValueError, "UTF-8"):
            empirical._bounded_json_loads(b'\xff')
        with self.assertRaisesRegex(ValueError, "unpaired escaped surrogate"):
            empirical._bounded_json_loads(b'"\\ud800"')
        self.assertEqual("😀", empirical._bounded_json_loads(b'"\\ud83d\\ude00"'))
        with self.assertRaisesRegex(ValueError, "Unicode-scalar"):
            empirical._text("\ud800", "value")
        with self.assertRaisesRegex(ValueError, "trailing JSON content"):
            empirical._bounded_json_loads(b'{} {}')
        with self.assertRaisesRegex(ValueError, "strict JSON"):
            empirical._bounded_json_loads(b'{')
        with mock.patch.object(empirical, "MAX_JSON_NESTING", 3):
            with self.assertRaisesRegex(ValueError, "nesting exceeds 3"):
                empirical._bounded_json_loads(b"[[[[1]]]]")
        with mock.patch.object(empirical, "MAX_JSON_NODES", 2):
            with self.assertRaisesRegex(ValueError, "exceeds 2 nodes"):
                empirical._bounded_json_loads(b"[1,2]")
        with mock.patch.object(empirical, "MAX_JSON_INTEGER_DIGITS", 3):
            with self.assertRaisesRegex(ValueError, "integer exceeds 3 digits"):
                empirical._bounded_json_loads(b"1234")
        with mock.patch.object(empirical, "MAX_DECIMAL_DIGITS", 3):
            with self.assertRaisesRegex(ValueError, "decimal"):
                empirical._bounded_json_loads(b"1.2345")
        with mock.patch.object(empirical, "MAX_JSON_STRING_CHARS", 3):
            with self.assertRaisesRegex(ValueError, "decoded string exceeds 3"):
                empirical._bounded_json_loads(b'"abcd"')
        with mock.patch.object(empirical, "MAX_JSON_KEY_CHARS", 2):
            with self.assertRaisesRegex(ValueError, "decoded string exceeds 2"):
                empirical._bounded_json_loads(b'{"long":1}')
        with self.assertRaisesRegex(ValueError, "boolean"):
            empirical._decimal(True, "value")
        with self.assertRaisesRegex(ValueError, "positive"):
            empirical._decimal(Decimal(0), "value", positive=True)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            malformed = root / "malformed.json"
            malformed.write_bytes(b"{")
            with self.assertRaises(ValueError):
                load_combination_interaction_empirical_input(malformed)
            with self.assertRaisesRegex(ValueError, "regular file"):
                load_combination_interaction_empirical_input(root)
            missing = root / "missing.json"
            with self.assertRaisesRegex(ValueError, "cannot read"):
                load_combination_interaction_empirical_input(missing)
            dangling = root / "dangling.json"
            dangling.symlink_to(root / "absent.json")
            with self.assertRaisesRegex(ValueError, "cannot read"):
                load_combination_interaction_empirical_input(dangling)
            oversized = root / "large.json"
            oversized.write_bytes(b"1234567890")
            with mock.patch.object(empirical, "MAX_INPUT_BYTES", 5):
                with self.assertRaisesRegex(ValueError, "exceeds 5 bytes"):
                    load_combination_interaction_empirical_input(oversized)

    def test_resource_caps_charge_before_expansion_and_retain_bounded_gaps(self):
        with mock.patch.object(empirical, "MAX_OUTPUT_BYTES", 5000), mock.patch.object(
            empirical, "_norm_strata", side_effect=AssertionError("normalization should not run")
        ):
            with self.assertRaisesRegex(ValueError, "preflight allocation estimate"):
                assess_combination_interaction_empirical_input(self.document)
        with mock.patch.object(empirical, "MAX_REQUIRED_COMBINATIONS", 5), mock.patch.object(
            empirical, "_observation_issues", side_effect=AssertionError("observation expansion should not run")
        ):
            with self.assertRaisesRegex(ValueError, "required observation work"):
                assess_combination_interaction_empirical_input(self.document)
        with mock.patch.object(empirical, "MAX_CANDIDATE_SCOPES", 5), mock.patch.object(
            empirical, "_observation_issues", side_effect=AssertionError("candidate expansion should not run")
        ):
            with self.assertRaisesRegex(ValueError, "candidate scope work"):
                assess_combination_interaction_empirical_input(self.document)
        with mock.patch.object(empirical, "MAX_GRAPH_WORK", 1), mock.patch.object(
            empirical, "_observation_issues", side_effect=AssertionError("indexing should not expand")
        ):
            with self.assertRaisesRegex(ValueError, "budget"):
                assess_combination_interaction_empirical_input(self.document)
        with mock.patch.object(empirical, "MAX_OBSERVATIONS_PER_UNIT", 1):
            with self.assertRaisesRegex(ValueError, "observations for unit"):
                assess_combination_interaction_empirical_input(self.document)
        with mock.patch.object(empirical, "MAX_BLOCKING_REASONS", 0):
            broken = copy.deepcopy(self.document)
            broken["observations"] = [item for item in broken["observations"] if item["domain"] != D1]
            with self.assertRaisesRegex(ValueError, "blocking reasons exceed"):
                assess_combination_interaction_empirical_input(broken)
        with mock.patch.object(empirical, "MAX_BLOCKING_REASONS", 2):
            broken = copy.deepcopy(self.document)
            broken["observations"] = [item for item in broken["observations"] if item["domain"] != D1]
            with self.assertRaisesRegex(ValueError, "blocking reasons exceed"):
                assess_combination_interaction_empirical_input(broken)
        document = copy.deepcopy(self.document)
        d5_requirement_ids = {item["requirement_id"] for item in document["requirements"] if item["domain"] == D5}
        document["observations"] = [
            item for item in document["observations"] if item["requirement_id"] not in d5_requirement_ids
        ]
        with mock.patch.object(empirical, "MAX_GAPS_RETAINED", 2):
            report = assess_combination_interaction_empirical_input(document)
        summary = report["domain_summaries"][D5]
        self.assertGreater(summary["gap_count"], 2)
        self.assertTrue(summary["gaps_truncated"])
        self.assertEqual(2, len(summary["gaps"]))
        writer = empirical._CanonicalWriter(5)
        with self.assertRaisesRegex(ValueError, "exceeds 5 serialized bytes"):
            writer.write(b"123456")
        with mock.patch.object(empirical, "_validate_emitted_report", return_value=self.report), mock.patch.object(
            empirical, "MAX_OUTPUT_BYTES", 100
        ):
            with self.assertRaisesRegex(ValueError, "exceeds 99 serialized bytes"):
                encode_combination_interaction_empirical(self.report)
        complete = encode_combination_interaction_empirical(self.report)
        size_writer = empirical._CanonicalSizeWriter(len(complete) - 1)
        empirical._emit_canonical(self.report, size_writer)
        self.assertEqual(len(complete) - 1, size_writer.finish())
        with mock.patch.object(empirical, "MAX_OUTPUT_BYTES", len(complete) - 1), mock.patch.object(
            empirical, "_validate_emitted_report", side_effect=AssertionError("rebuild must happen after exact cap check")
        ):
            with self.assertRaisesRegex(ValueError, "plus newline"):
                encode_combination_interaction_empirical(self.report)
        with mock.patch.object(empirical, "MAX_OUTPUT_BYTES", 10**12):
            baseline = empirical._preflight_serialized_ceiling(self.document)
            widened = copy.deepcopy(self.document)
            target = next(item for item in widened["observations"] if item["domain"] == D2 and item["detection_status"] == "positive")
            target["native_value"] = Decimal("1e-4000")
            projected = empirical._preflight_serialized_ceiling(widened)
        self.assertGreaterEqual(projected - baseline, 100000)

    def test_security_registry_work_is_map_based_and_precharged(self):
        class CountingList(list):
            def __init__(self, values):
                super().__init__(values)
                self.iterations = 0

            def __iter__(self):
                self.iterations += 1
                return super().__iter__()

        names = (
            "strata", "arms", "assignment_components", "units", "requirements", "assays", "qc_records",
            "observations", "adverse_records",
        )
        registries = {
            name: CountingList(self.report[name]) for name in names
        }
        registries.update(
            regimen=self.report["regimen"], contrast_support=self.report["contrast_support"],
            observational_design=self.report["observational_design"], within_unit_design=self.report["within_unit_design"],
            cessation_design=self.report["cessation_design"], evidence_ledger=self.report["evidence_ledger"],
        )
        budget = empirical._WorkBudget()
        empirical._validate_design_identity(self.report, registries, budget)
        self.assertGreater(budget.index, 0)
        self.assertLessEqual(registries["units"].iterations, 3)
        self.assertLessEqual(registries["arms"].iterations, 4)
        self.assertLessEqual(registries["requirements"].iterations, 3)
        self.assertEqual(1, registries["observations"].iterations)
        qc_registries = {
            "assays": CountingList(self.report["assays"]),
            "requirements": CountingList(self.report["requirements"]),
            "qc_records": CountingList(self.report["qc_records"]),
        }
        empirical._qc_issue_map(qc_registries, empirical._WorkBudget())
        self.assertEqual(1, qc_registries["assays"].iterations)
        self.assertEqual(1, qc_registries["requirements"].iterations)
        self.assertEqual(1, qc_registries["qc_records"].iterations)

    def test_lineage_confounding_and_provenance_cross_checks(self):
        document = copy.deepcopy(self.document)
        document["strata"][0]["species_id"] = "TEST-other-species"
        with self.assertRaisesRegex(ValueError, "crosses species/model/population"):
            assess_combination_interaction_empirical_input(document)
        document = copy.deepcopy(self.document)
        document["units"][0]["cohort_id"] = "TEST-other-cohort"
        with self.assertRaisesRegex(ValueError, "cohort does not match"):
            assess_combination_interaction_empirical_input(document)
        document = copy.deepcopy(self.document)
        arm = document["arms"][0]
        arm["enrolled_unit_ids"].append("TEST-unit-s1-single_B-1")
        arm["allocated_unit_ids"] = sorted(set(arm["allocated_unit_ids"]) | {"TEST-unit-s1-single_B-1"})
        arm["analyzed_unit_ids"] = sorted(set(arm["analyzed_unit_ids"]) | {"TEST-unit-s1-single_B-1"})
        with self.assertRaisesRegex(ValueError, "multiple arms"):
            assess_combination_interaction_empirical_input(document)

    def test_cli_atomic_publication_and_no_partial_stdout(self):
        environment = dict(os.environ, PYTHONPATH=str(REPO_ROOT / "src"), PYTHONIOENCODING="utf-8")
        command = [sys.executable, "-B", "-m", "baseevidence.cli", "assess-combination-interaction-evidence", "--dataset", str(EXAMPLE_PATH)]
        direct = subprocess.run(command, env=environment, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
        self.assertEqual(0, direct.returncode, direct.stderr.decode("utf-8", "replace"))
        parsed = json.loads(direct.stdout.decode("utf-8"))
        self.assertEqual("none", parsed["research_completeness"]["maximum_positive_claim"])
        self.assertEqual("not_assessed", parsed["research_completeness"]["evidence_status"])
        self.assertNotIn(b"Traceback", direct.stderr)
        for encoding in ("latin-1", "ascii"):
            with self.subTest(encoding=encoding):
                encoded_env = dict(environment, PYTHONIOENCODING=encoding)
                with tempfile.TemporaryDirectory() as directory:
                    target = Path(directory) / "nested" / "report.json"
                    completed = subprocess.run(
                        command + ["--out", str(target)], env=encoded_env,
                        stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
                    )
                    self.assertEqual(0, completed.returncode, completed.stderr.decode("utf-8", "replace"))
                    self.assertEqual(direct.stdout, completed.stdout)
                    self.assertEqual(direct.stdout, target.read_bytes())
                    original = target.read_bytes()
                    repeated = subprocess.run(
                        command + ["--out", str(target)], env=encoded_env,
                        stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
                    )
                    self.assertEqual(2, repeated.returncode)
                    self.assertEqual(b"", repeated.stdout)
                    self.assertNotIn(b"Traceback", repeated.stderr)
                    self.assertEqual(original, target.read_bytes())
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            malformed = root / "malformed.json"
            malformed.write_bytes(b"{")
            malformed_run = subprocess.run(
                [sys.executable, "-B", "-m", "baseevidence.cli", "assess-combination-interaction-evidence", "--dataset", str(malformed)],
                env=environment, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
            )
            self.assertEqual(2, malformed_run.returncode)
            self.assertEqual(b"", malformed_run.stdout)
            self.assertNotIn(b"Traceback", malformed_run.stderr)
            dangling = root / "dangling.json"
            dangling.symlink_to(root / "absent.json")
            dangling_run = subprocess.run(
                command + ["--out", str(dangling)], env=environment,
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
            )
            self.assertEqual(2, dangling_run.returncode)
            self.assertEqual(b"", dangling_run.stdout)
            self.assertTrue(dangling.is_symlink())
            failed = root / "failed.json"
            with mock.patch.object(cli_module, "encode_combination_interaction_empirical", side_effect=ValueError("encoding failed")):
                with redirect_stderr(io.StringIO()):
                    with self.assertRaises(SystemExit) as caught:
                        main(["assess-combination-interaction-evidence", "--dataset", str(EXAMPLE_PATH), "--out", str(failed)])
                self.assertEqual(2, caught.exception.code)
            self.assertFalse(failed.exists())
            raced = root / "raced.json"
            with mock.patch.object(cli_module, "_write_exclusive", side_effect=FileExistsError("race")):
                with redirect_stderr(io.StringIO()):
                    with self.assertRaises(SystemExit) as caught:
                        main(["assess-combination-interaction-evidence", "--dataset", str(EXAMPLE_PATH), "--out", str(raced)])
                self.assertEqual(2, caught.exception.code)
            self.assertFalse(raced.exists())
            published = root / "stdout-broken.json"
            expected = encode_combination_interaction_empirical(
                assess_combination_interaction_empirical_input(load_combination_interaction_empirical_input(EXAMPLE_PATH))
            )
            broken = mock.Mock()
            broken.buffer.write.side_effect = BrokenPipeError("TEST closed pipe")
            with mock.patch.object(cli_module.sys, "stdout", broken), redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as caught:
                    main(["assess-combination-interaction-evidence", "--dataset", str(EXAMPLE_PATH), "--out", str(published)])
                self.assertEqual(2, caught.exception.code)
            self.assertTrue(published.exists())
            self.assertEqual(expected, published.read_bytes())
            self.assertFalse(any(
                temporary.name.startswith(f".{name}.tmp-")
                for name in ("failed.json", "raced.json", "stdout-broken.json")
                for temporary in root.iterdir()
            ))

    def test_non_ascii_utf8_cli_under_ascii_stdio_encoding(self):
        document = copy.deepcopy(load_combination_interaction_empirical_input(EXAMPLE_PATH))
        document["provenance"]["source_description"] = "TEST-ONLY non-ASCII Δ漢字🙂 provenance"
        expected = encode_combination_interaction_empirical(
            assess_combination_interaction_empirical_input(document)
        )
        self.assertIn("Δ漢字🙂".encode("utf-8"), expected)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "nonascii-input.json"
            target = root / "nonascii-report.json"
            source.write_bytes(encoded(document))
            env = dict(os.environ, PYTHONPATH=str(REPO_ROOT / "src"), PYTHONIOENCODING="ascii")
            run = subprocess.run(
                [sys.executable, "-B", "-m", "baseevidence.cli", "assess-combination-interaction-evidence",
                 "--dataset", str(source), "--out", str(target)],
                env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
            )
            self.assertEqual(0, run.returncode, run.stderr.decode("utf-8", "replace"))
            self.assertEqual(expected, run.stdout)
            self.assertEqual(expected, target.read_bytes())

    def test_h4_provenance_record_kind_counts_and_m4_unique_blocking_reasons(self):
        demo_doc = load_combination_interaction_empirical_input(EXAMPLE_PATH)
        demo_report = assess_combination_interaction_empirical_input(demo_doc)
        self.assertEqual({"synthetic": 11}, demo_report["resource_usage"]["record_kind_counts"])
        self.assertEqual(
            len(demo_report["research_completeness"]["blocking_reasons"]),
            len(set(demo_report["research_completeness"]["blocking_reasons"])),
        )
        measured_root = copy.deepcopy(demo_doc)
        measured_root["provenance"]["record_kind"] = "measured"
        measured_report = assess_combination_interaction_empirical_input(measured_root)
        self.assertEqual(
            {"measured": 1, "synthetic": 10},
            measured_report["resource_usage"]["record_kind_counts"],
        )

    def test_design_reporting_negative_gates_and_d5_cessation_washout_horizon_boundaries(self):
        base = measured_document("animal")
        for field, value, expected_code in (
            ("provenance", provenance("synthetic"), "design_reporting_provenance_not_measured"),
            ("sample_size_rationale_status", "incomplete", "missing_sample_size_rationale"),
            ("allocation_reporting_status", "incomplete", "missing_allocation_reporting"),
            ("blinding_reporting_status", "incomplete", "missing_blinding_reporting"),
        ):
            with self.subTest(design_reporting_field=field):
                doc = copy.deepcopy(base)
                doc["design_reporting"][field] = value
                report = assess_combination_interaction_empirical_input(doc)
                self.assertFalse(report["evidence_gates"][D1]["gate_passed_for_research_evidence"])
                self.assertIn(expected_code, report["evidence_gates"][D1]["blocking_codes"])

        exact_doc = copy.deepcopy(base)
        exact_doc["maximum_followup"] = Decimal("7")
        exact_doc["cessation_design"]["administration_cessation_time"] = Decimal("2.1")
        for comp_key in ("A", "B"):
            exact_doc["cessation_design"]["component_administration_cessation"][comp_key]["cessation_time"] = Decimal("2.1")
        exact_doc["cessation_design"]["washout_time"] = Decimal("0.2")
        exact_doc["cessation_design"]["post_cessation_measurement_times"] = [Decimal("4"), Decimal("5")]
        exact_doc["cessation_design"]["post_cessation_horizon"] = Decimal("5")
        exact_doc["cessation_design"]["late_onset_horizon"] = Decimal("5")
        exact_doc["cessation_design"]["rechallenge"]["rechallenge_time"] = Decimal("2.3")
        exact_doc["cessation_design"]["rechallenge"]["horizon"] = Decimal("7")
        for req in exact_doc["requirements"]:
            if req["domain"] == D5 and req["role"] == "rechallenge_response":
                req["schedule"] = [{"time": Decimal("2.3"), "phase": "rechallenge"}]
        for obs in exact_doc["observations"]:
            if obs["domain"] == D5 and obs["phase"] == "rechallenge":
                obs["scheduled_time"] = Decimal("2.3")
                obs["actual_time"] = Decimal("2.3")
        for adv in exact_doc["adverse_records"]:
            if adv["domain"] == D5 and adv.get("phase") == "rechallenge":
                adv["scheduled_time"] = Decimal("2.3")
                if "actual_time" in adv:
                    adv["actual_time"] = Decimal("2.3")
        # Exact Decimal 2.1 + 0.2 == 2.3 washout and horizon == maximum_followup pass _d5_cessation_issues
        exact_report = assess_combination_interaction_empirical_input(exact_doc)
        self.assertTrue(exact_report["evidence_gates"][D5]["gate_passed_for_research_evidence"])

        boundary_cases = (
            ("post_cessation_horizon_eq_cessation", lambda d: d["cessation_design"].__setitem__("post_cessation_horizon", Decimal("2.1")), "post_cessation_horizon_invalid"),
            ("late_onset_horizon_eq_cessation", lambda d: d["cessation_design"].__setitem__("late_onset_horizon", Decimal("2.1")), "late_onset_horizon_invalid"),
            ("post_cessation_horizon_gt_max", lambda d: d["cessation_design"].__setitem__("post_cessation_horizon", Decimal("7.1")), "post_horizon_exceeds_followup"),
            ("late_onset_horizon_gt_max", lambda d: d["cessation_design"].__setitem__("late_onset_horizon", Decimal("7.1")), "late_horizon_exceeds_followup"),
            ("rechallenge_time_eq_cessation", lambda d: d["cessation_design"]["rechallenge"].__setitem__("rechallenge_time", Decimal("2.1")), "rechallenge_schedule_invalid"),
            ("rechallenge_before_washout", lambda d: d["cessation_design"]["rechallenge"].__setitem__("rechallenge_time", Decimal("2.29")), "rechallenge_washout_incomplete"),
            ("rechallenge_horizon_eq_time", lambda d: d["cessation_design"]["rechallenge"].__setitem__("horizon", Decimal("2.3")), "rechallenge_schedule_invalid"),
            ("rechallenge_horizon_gt_max", lambda d: d["cessation_design"]["rechallenge"].__setitem__("horizon", Decimal("7.1")), "rechallenge_schedule_invalid"),
        )
        for name, mutate, expected_code in boundary_cases:
            with self.subTest(boundary=name):
                mutated = copy.deepcopy(exact_doc)
                mutate(mutated)
                report = assess_combination_interaction_empirical_input(mutated)
                self.assertFalse(report["evidence_gates"][D5]["gate_passed_for_research_evidence"])
                self.assertIn(expected_code, report["evidence_gates"][D5]["blocking_codes"])

    def test_demo_complete_document_pin_and_cross_seed_cli_replay(self):
        source_bytes = EXAMPLE_PATH.read_bytes()
        self.assertEqual(DEMO_INPUT_SIZE, len(source_bytes))
        self.assertEqual(DEMO_INPUT_SHA256, hashlib.sha256(source_bytes).hexdigest())
        expected = encode_combination_interaction_empirical(
            assess_combination_interaction_empirical_input(load_combination_interaction_empirical_input(EXAMPLE_PATH))
        )
        self.assertEqual(DEMO_REPORT_SIZE, len(expected))
        self.assertEqual(DEMO_REPORT_SHA256, hashlib.sha256(expected).hexdigest())
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "demo-report.json"
            for seed in ("0", "1", "42", "777"):
                with self.subTest(seed=seed):
                    environment = dict(
                        os.environ, PYTHONPATH=str(REPO_ROOT / "src"), PYTHONHASHSEED=seed, PYTHONIOENCODING="ascii"
                    )
                    command = [
                        sys.executable, "-B", "-m", "baseevidence.cli", "assess-combination-interaction-evidence",
                        "--dataset", str(EXAMPLE_PATH),
                    ]
                    direct = subprocess.run(command, env=environment, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
                    self.assertEqual(0, direct.returncode, direct.stderr.decode("utf-8", "replace"))
                    self.assertEqual(expected, direct.stdout)
                    published = subprocess.run(
                        command + ["--out", str(target)], env=environment,
                        stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
                    )
                    self.assertEqual(0, published.returncode, published.stderr.decode("utf-8", "replace"))
                    self.assertEqual(expected, published.stdout)
                    self.assertEqual(expected, target.read_bytes())
                    target.unlink()
                    self.assertFalse(target.exists())


class CombinationInteractionNativeOutputPublicationTests(
    NativeOutputPublicationRegressionMixin, unittest.TestCase
):
    native_command = "assess-combination-interaction-evidence"
    native_dataset = EXAMPLE_PATH
    native_temporary_prefix = ""


if __name__ == "__main__":
    unittest.main()
