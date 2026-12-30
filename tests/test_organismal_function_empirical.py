import copy
import hashlib
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from baseevidence import organismal_function_empirical as empirical
from baseevidence.cli import main
from baseevidence.organismal_function_empirical import (
    ADVERSE_DOMAIN,
    CARDIOPULMONARY_DOMAIN,
    DURABILITY_DOMAIN,
    EMPIRICAL_DOMAINS,
    FUNCTIONAL_DOMAINS,
    IMMUNE_DOMAIN,
    INPUT_SCHEMA_ID,
    METABOLIC_DOMAIN,
    NEUROCOGNITIVE_DOMAIN,
    NEUROMUSCULAR_DOMAIN,
    PROXY_ENDPOINT_ROLES,
    SCHEMA_ID,
    assess_organismal_function_empirical_input,
    encode_organismal_function_empirical,
    load_organismal_function_empirical_input,
)

try:
    from tests._ledger_test_helpers import ARTIFACT_REQUEST_PINS
except ModuleNotFoundError:
    from _ledger_test_helpers import ARTIFACT_REQUEST_PINS

REPO_ROOT = Path(__file__).resolve().parents[1]
EXAMPLE_PATH = REPO_ROOT / "examples" / "organismal_function_empirical_demo.json"


def provenance(kind="measured"):
    return {
        "record_kind": kind,
        "source_description": f"TEST-ONLY declared {kind}-looking fixture; wholly invented, synthetic, and unverified.",
        "source_locator": f"TEST-ONLY://invented/{kind}; no biological record exists",
    }


def encoded(document):
    return (json.dumps(document, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")


def measured_document():
    doc = {
        "schema_id": INPUT_SCHEMA_ID,
        "dataset_id": "TEST-ONLY-DECLARED-MEASURED-LOOKING-ORGANISMAL-FUNCTION-UNVERIFIED",
        "scope_id": "TEST-ONLY-organismal-function-unverified-scope",
        "species_id": "TEST-ONLY-invented-organism",
        "time_unit": "day",
        "provenance": provenance(),
        "intervention_metadata": {
            "intervention_class": "non_delivery_non_reprogramming",
            "delivery_vector_used": False,
            "reprogramming_intervention": False,
            "induction_window": {
                "applicable": True,
                "start_time_units": 0,
                "end_time_units": 5,
                "rationale": "TEST-ONLY declared induction window.",
            },
            "regimen": {
                "applicable": True,
                "description": "TEST-ONLY declared structured regimen.",
                "rationale": "TEST-ONLY declared regimen rationale.",
            },
            "post_induction_follow_up": {
                "applicable": True,
                "minimum_time_units": 10,
                "rationale": "TEST-ONLY positive post-induction safety margin.",
            },
        },
        "independent_units": [
            {
                "unit_id": unit_id,
                "provenance": provenance(),
                "description": "TEST-ONLY invented independent organism.",
                "sex": "female",
                "strain_id": "TEST-strain-1",
                "model_class": "wild_type_aged",
                "age_cohort_class": "aged_adult",
            }
            for unit_id in (
                "TEST-U-T-A", "TEST-U-T-B", "TEST-U-C-A", "TEST-U-C-B", "TEST-U-H-A", "TEST-U-H-B",
            )
        ],
        "arms": [
            {
                "arm_id": "TEST-arm-treated",
                "role": "treated",
                "comparator_kind": None,
                "control_class": None,
                "age_matched_to_treated": None,
                "unit_ids": ["TEST-U-T-A", "TEST-U-T-B"],
                "description": "TEST-ONLY treated arm.",
            },
            {
                "arm_id": "TEST-arm-comparator",
                "role": "comparator",
                "comparator_kind": "untreated",
                "control_class": "negative_control",
                "age_matched_to_treated": True,
                "unit_ids": ["TEST-U-C-A", "TEST-U-C-B"],
                "description": "TEST-ONLY age-matched untreated negative comparator arm.",
            },
            {
                "arm_id": "TEST-arm-hazard",
                "role": "comparator",
                "comparator_kind": "hazard_control",
                "control_class": "positive_hazard_reference",
                "age_matched_to_treated": True,
                "unit_ids": ["TEST-U-H-A", "TEST-U-H-B"],
                "description": "TEST-ONLY supplemental positive hazard/reference control arm.",
            },
        ],
        "endpoints": [
            {
                "endpoint_id": "TEST-ep-neuromuscular",
                "domain": NEUROMUSCULAR_DOMAIN,
                "role": "strength_function",
                "description": "TEST-ONLY prespecified neuromuscular functional endpoint.",
            },
            {
                "endpoint_id": "TEST-ep-cardiopulmonary",
                "domain": CARDIOPULMONARY_DOMAIN,
                "role": "exertional_functional_reserve",
                "description": "TEST-ONLY prespecified cardiopulmonary exertional reserve endpoint.",
            },
            {
                "endpoint_id": "TEST-ep-metabolic",
                "domain": METABOLIC_DOMAIN,
                "role": "physiological_challenge_homeostasis",
                "description": "TEST-ONLY prespecified metabolic challenge/homeostasis endpoint.",
            },
            {
                "endpoint_id": "TEST-ep-immune",
                "domain": IMMUNE_DOMAIN,
                "role": "functional_immune_challenge_response",
                "description": "TEST-ONLY prespecified immune challenge response endpoint.",
            },
            {
                "endpoint_id": "TEST-ep-neurocognitive",
                "domain": NEUROCOGNITIVE_DOMAIN,
                "role": "prespecified_functional_behavioral_cognitive_assessment",
                "description": "TEST-ONLY prespecified neurocognitive assessment endpoint.",
            },
        ],
        "assays": [
            {
                "assay_id": "TEST-assay-" + domain.split(".")[-1],
                "domain": domain,
                "kind": empirical.DOMAIN_ASSAY_KIND[domain],
                "provenance": provenance(),
                "direct_empirical": True,
                "direct_measurement": True,
                "description": "TEST-ONLY declared direct functional assay.",
            }
            for domain in FUNCTIONAL_DOMAINS
        ],
        "batches": [
            {"batch_id": "TEST-batch-assessment", "role": "assessment_batch", "description": "TEST-ONLY shared assessment batch."},
            {"batch_id": "TEST-batch-husbandry", "role": "husbandry", "description": "TEST-ONLY shared husbandry batch."},
        ],
        "qc_records": [],
        "adverse_outcome_definitions": [
            {"outcome_id": "TEST-outcome-mortality", "kind": "mortality", "description": "TEST-ONLY prespecified mortality."},
            {"outcome_id": "TEST-outcome-tumor", "kind": "tumor", "description": "TEST-ONLY prespecified tumor."},
            {"outcome_id": "TEST-outcome-organ-toxicity", "kind": "organ_toxicity", "description": "TEST-ONLY prespecified organ toxicity."},
            {"outcome_id": "TEST-outcome-teratoma", "kind": "teratoma", "description": "TEST-ONLY prespecified teratoma lesion class."},
            {"outcome_id": "TEST-outcome-dysplasia", "kind": "dysplasia", "description": "TEST-ONLY prespecified dysplasia lesion class."},
            {"outcome_id": "TEST-outcome-metaplasia", "kind": "metaplasia", "description": "TEST-ONLY prespecified metaplasia lesion class."},
            {"outcome_id": "TEST-outcome-hyperplasia", "kind": "hyperplasia", "description": "TEST-ONLY prespecified hyperplasia lesion class."},
            {"outcome_id": "TEST-outcome-malignancy", "kind": "malignancy", "description": "TEST-ONLY prespecified malignancy lesion class."},
        ],
        "pathology_organs": [
            {"organ_id": "TEST-organ-liver", "organ_kind": "liver", "description": "TEST-ONLY invented prespecified liver organ."},
            {"organ_id": "TEST-organ-kidney", "organ_kind": "kidney", "description": "TEST-ONLY invented prespecified kidney organ."},
            {"organ_id": "TEST-organ-pancreas", "organ_kind": "pancreas", "description": "TEST-ONLY invented prespecified pancreas organ."},
            {"organ_id": "TEST-organ-gut", "organ_kind": "gut", "description": "TEST-ONLY invented prespecified gut organ."},
            {"organ_id": "TEST-organ-lung", "organ_kind": "lung", "description": "TEST-ONLY invented prespecified lung organ."},
            {"organ_id": "TEST-organ-skin", "organ_kind": "skin", "description": "TEST-ONLY invented prespecified skin organ."},
            {"organ_id": "TEST-organ-brain", "organ_kind": "brain", "description": "TEST-ONLY invented prespecified brain organ."},
            {"organ_id": "TEST-organ-hematopoietic", "organ_kind": "hematopoietic", "description": "TEST-ONLY invented prespecified hematopoietic tissue."},
        ],
        "observations": [],
        "evidence_ledger": {},
        "limitations": "TEST-ONLY wholly invented measured-looking records; completeness is unverified and never a biological or clinical claim.",
    }
    arm_units = {
        "TEST-arm-treated": ["TEST-U-T-A", "TEST-U-T-B"],
        "TEST-arm-comparator": ["TEST-U-C-A", "TEST-U-C-B"],
    }
    adverse_arm_units = {
        **arm_units,
        "TEST-arm-hazard": ["TEST-U-H-A", "TEST-U-H-B"],
    }
    endpoint_by_domain = {
        NEUROMUSCULAR_DOMAIN: "TEST-ep-neuromuscular",
        CARDIOPULMONARY_DOMAIN: "TEST-ep-cardiopulmonary",
        METABOLIC_DOMAIN: "TEST-ep-metabolic",
        IMMUNE_DOMAIN: "TEST-ep-immune",
        NEUROCOGNITIVE_DOMAIN: "TEST-ep-neurocognitive",
    }
    assay_by_domain = {domain: "TEST-assay-" + domain.split(".")[-1] for domain in FUNCTIONAL_DOMAINS}
    for domain in FUNCTIONAL_DOMAINS:
        suffix = domain.split(".")[-1]
        doc["qc_records"].append({
            "qc_id": "TEST-QC-" + suffix,
            "assay_id": assay_by_domain[domain],
            "kind": empirical.DOMAIN_QC_KIND[domain],
            "status": "measured",
            "provenance": provenance(),
            "direct_empirical": True,
            "direct_measurement": True,
            "native_value": "TEST-ONLY declared native QC",
            "native_unit": "TEST-QC-unit",
        })
    schedule = [
        {"time": 0, "measurement_kind": "baseline_functional"},
        {"time": 5, "measurement_kind": "intervention_functional"},
        {"time": 10, "measurement_kind": "withdrawal_functional"},
        {"time": 15, "measurement_kind": "final_functional"},
    ]
    for domain in FUNCTIONAL_DOMAINS:
        key = empirical.DOMAIN_LEDGER_KEYS[domain]
        endpoint_id = endpoint_by_domain[domain]
        doc["evidence_ledger"][key] = {
            "status": "sufficient_for_research_evidence",
            "provenance": provenance(),
            "design": {"mode": "parallel_independent", "description": "TEST-ONLY disjoint allocation."},
            "treated_arm_ids": ["TEST-arm-treated"],
            "comparator_arm_ids": ["TEST-arm-comparator"],
            "required_endpoint_ids": [endpoint_id],
            "endpoint_prespecified": True,
            "effect_direction": "higher_is_better",
            "research_relevance_threshold": 1.0,
            "exposure_duration_time_units": 5,
            "follow_up_duration_time_units": 15,
            "schedule": {
                "prespecified": True,
                "required_assessments": schedule,
                "final_required_horizon": 15,
                "description": "TEST-ONLY prespecified schedule.",
            },
            "units": [
                {
                    "unit_id": unit_id,
                    "arm_id": arm_id,
                    "attrited": False,
                    "excluded": False,
                    "terminal_event": False,
                    "terminal_event_kind": None,
                }
                for arm_id, unit_ids in arm_units.items()
                for unit_id in unit_ids
            ],
            "limitations": "TEST-ONLY gate fixture; no biological interpretation.",
        }
        for arm_id, unit_ids in arm_units.items():
            for unit_id in unit_ids:
                for assessment in schedule:
                    kind = assessment["measurement_kind"]
                    time = assessment["time"]
                    phase = empirical.MEASUREMENT_PHASES[kind][0]
                    if arm_id == "TEST-arm-treated":
                        value = {0: 10.0, 5: 11.0, 10: 12.0, 15: 13.0}[time]
                    else:
                        value = {0: 10.0, 5: 10.0, 10: 10.0, 15: 10.0}[time]
                    doc["observations"].append({
                        "observation_id": f"TEST-OBS-{key}-{arm_id}-{unit_id}-{kind}-{time}",
                        "domain": domain,
                        "endpoint_id": endpoint_id,
                        "assay_id": assay_by_domain[domain],
                        "unit_id": unit_id,
                        "arm_id": arm_id,
                        "phase": phase,
                        "measurement_kind": kind,
                        "time": time,
                        "status": "measured",
                        "provenance": provenance(),
                        "direct_empirical": True,
                        "direct_measurement": True,
                        "native_value": value,
                        "native_unit": "TEST-native-functional-unit",
                        "batch_ids": ["TEST-batch-assessment", "TEST-batch-husbandry"],
                    })
    doc["evidence_ledger"]["adverse_outcomes"] = {
        "status": "sufficient_for_research_evidence",
        "provenance": provenance(),
        "design": {"mode": "parallel_independent", "description": "TEST-ONLY adverse allocation."},
        "treated_arm_ids": ["TEST-arm-treated"],
        "comparator_arm_ids": ["TEST-arm-comparator", "TEST-arm-hazard"],
        "hazard_reference_arm_ids": ["TEST-arm-hazard"],
        "required_outcome_ids": [item["outcome_id"] for item in doc["adverse_outcome_definitions"]],
        "units": [
            {
                "unit_id": unit_id,
                "arm_id": arm_id,
                "enrolled": True,
                "dosed": arm_id == "TEST-arm-treated",
                "surviving": True,
                "early_death": False,
                "necropsied": True,
                "excluded": False,
                "terminal_disposition": "surviving",
                "pathology": {
                    "status": "measured",
                    "site_specific": True,
                    "blinded": True,
                    "organ_assessments": [
                        {"organ_id": organ["organ_id"], "status": "measured", "finding": "TEST-ONLY declared native finding; no real pathology."}
                        for organ in doc["pathology_organs"]
                    ],
                    "provenance": provenance(),
                    "direct_empirical": True,
                    "direct_measurement": True,
                },
                "cause_assessment": {
                    "status": "adjudicated",
                    "provenance": provenance(),
                    "direct_empirical": True,
                    "direct_measurement": True,
                },
                "outcomes": [{"outcome_id": item["outcome_id"], "present": False} for item in doc["adverse_outcome_definitions"]],
            }
            for arm_id, unit_ids in adverse_arm_units.items()
            for unit_id in unit_ids
        ],
        "limitations": "TEST-ONLY adverse accounting; no safety claim.",
    }
    doc["evidence_ledger"]["post_withdrawal_durability"] = {
        "status": "sufficient_for_research_evidence",
        "provenance": provenance(),
        "design": {"mode": "parallel_independent", "description": "TEST-ONLY washout allocation."},
        "treated_arm_ids": ["TEST-arm-treated"],
        "comparator_arm_ids": ["TEST-arm-comparator"],
        "required_endpoint_ids": list(endpoint_by_domain.values()),
        "endpoint_prespecified": True,
        "washout_declared": True,
        "washout_duration_time_units": 5,
        "follow_up_duration_time_units": 30,
        "schedule": {
            "prespecified": True,
            "required_assessments": [
                {"time": 20, "measurement_kind": "post_withdrawal_functional"},
                {"time": 25, "measurement_kind": "post_withdrawal_functional"},
                {"time": 30, "measurement_kind": "post_withdrawal_functional"},
            ],
            "final_required_horizon": 30,
            "description": "TEST-ONLY durability schedule.",
        },
        "rebound_definition": {"prespecified": True, "description": "TEST-ONLY rebound declaration."},
        "control_applicability": {
            "mock_withdrawal": {
                "applicable": False,
                "rationale": "TEST-ONLY untreated negative control has no mock-withdrawal procedure in this non-delivery non-reprogramming declaration.",
            },
            "vehicle": {
                "applicable": False,
                "rationale": "TEST-ONLY untreated negative control has no vehicle formulation in this declared design.",
            },
            "delivery_vector": {
                "applicable": False,
                "rationale": "TEST-ONLY non-delivery intervention has no delivery vector.",
            },
            "young_reference": {
                "applicable": False,
                "rationale": "TEST-ONLY non-reprogramming intervention has no young-reference control.",
            },
        },
        "units": [
            {
                "unit_id": unit_id,
                "arm_id": arm_id,
                "attrited": False,
                "excluded": False,
                "terminal_event": False,
                "terminal_event_kind": None,
                "nonresponse": False,
                "rebound": False,
                "loss_of_function": False,
                "outcomes_inapplicable": False,
            }
            for arm_id, unit_ids in arm_units.items()
            for unit_id in unit_ids
        ],
        "limitations": "TEST-ONLY durability accounting; no durable-function claim.",
    }
    for domain in FUNCTIONAL_DOMAINS:
        endpoint_id = endpoint_by_domain[domain]
        for arm_id, unit_ids in arm_units.items():
            for unit_id in unit_ids:
                for time in (20, 25, 30):
                    value = 13.0 if arm_id == "TEST-arm-treated" else 10.0
                    doc["observations"].append({
                        "observation_id": f"TEST-OBS-DUR-{domain.split('.')[-1]}-{arm_id}-{unit_id}-{time}",
                        "domain": DURABILITY_DOMAIN,
                        "endpoint_id": endpoint_id,
                        "assay_id": assay_by_domain[domain],
                        "unit_id": unit_id,
                        "arm_id": arm_id,
                        "phase": "post_withdrawal",
                        "measurement_kind": "post_withdrawal_functional",
                        "time": time,
                        "status": "measured",
                        "provenance": provenance(),
                        "direct_empirical": True,
                        "direct_measurement": True,
                        "native_value": value,
                        "native_unit": "TEST-native-functional-unit",
                        "batch_ids": ["TEST-batch-assessment", "TEST-batch-husbandry"],
                    })
    return doc


def paired_document(mode="terminal"):
    doc = copy.deepcopy(measured_document())
    unit_ids = ["TEST-U-P-A", "TEST-U-P-B", "TEST-U-P-C"]
    hazard_units = [item for item in doc["independent_units"] if item["unit_id"] in ("TEST-U-H-A", "TEST-U-H-B")]
    doc["independent_units"] = [
        {
            "unit_id": unit_id,
            "provenance": provenance(),
            "description": "TEST-ONLY paired independent organism.",
            "sex": "female",
            "strain_id": "TEST-strain-1",
            "model_class": "wild_type_aged",
            "age_cohort_class": "aged_adult",
        }
        for unit_id in unit_ids
    ] + hazard_units
    treated_arm = next(item for item in doc["arms"] if item["arm_id"] == "TEST-arm-treated")
    comparator_arm = next(item for item in doc["arms"] if item["arm_id"] == "TEST-arm-comparator")
    treated_arm["unit_ids"] = list(unit_ids)
    comparator_arm["unit_ids"] = list(unit_ids)
    endpoint_by_domain = {item["domain"]: item["endpoint_id"] for item in doc["endpoints"]}
    assay_by_domain = {item["domain"]: item["assay_id"] for item in doc["assays"]}
    schedule = [
        {"time": 0, "measurement_kind": "baseline_functional"},
        {"time": 5, "measurement_kind": "intervention_functional"},
        {"time": 10, "measurement_kind": "withdrawal_functional"},
        {"time": 15, "measurement_kind": "final_functional"},
    ]
    for domain in FUNCTIONAL_DOMAINS:
        key = empirical.DOMAIN_LEDGER_KEYS[domain]
        entry = doc["evidence_ledger"][key]
        entry["design"] = {"mode": "paired_within_unit", "description": "TEST-ONLY paired within-organism allocation."}
        entry["units"] = []
        for arm_id in ("TEST-arm-treated", "TEST-arm-comparator"):
            for unit_id in unit_ids:
                is_terminal_unit = unit_id == "TEST-U-P-C"
                entry["units"].append({
                    "unit_id": unit_id,
                    "arm_id": arm_id,
                    "attrited": False,
                    "excluded": is_terminal_unit and mode == "excluded",
                    "terminal_event": is_terminal_unit and mode == "terminal",
                    "terminal_event_kind": "death" if is_terminal_unit and mode == "terminal" else None,
                })
        doc["observations"] = [item for item in doc["observations"] if item["domain"] != domain]
        endpoint_id = endpoint_by_domain[domain]
        assay_id = assay_by_domain[domain]
        for arm_id in ("TEST-arm-treated", "TEST-arm-comparator"):
            for unit_id in unit_ids:
                for assessment in schedule:
                    kind = assessment["measurement_kind"]
                    time = assessment["time"]
                    if unit_id == "TEST-U-P-C" and kind != "baseline_functional":
                        continue
                    if arm_id == "TEST-arm-treated":
                        value = {0: 10.0, 5: 11.0, 10: 12.0, 15: 13.0}[time]
                    else:
                        value = 10.0
                    doc["observations"].append({
                        "observation_id": f"TEST-PAIR-OBS-{key}-{arm_id}-{unit_id}-{kind}-{time}",
                        "domain": domain,
                        "endpoint_id": endpoint_id,
                        "assay_id": assay_id,
                        "unit_id": unit_id,
                        "arm_id": arm_id,
                        "phase": empirical.MEASUREMENT_PHASES[kind][0],
                        "measurement_kind": kind,
                        "time": time,
                        "status": "measured",
                        "provenance": provenance(),
                        "direct_empirical": True,
                        "direct_measurement": True,
                        "native_value": value,
                        "native_unit": "TEST-native-functional-unit",
                        "batch_ids": ["TEST-batch-assessment", "TEST-batch-husbandry"],
                    })
    durability = doc["evidence_ledger"]["post_withdrawal_durability"]
    durability["design"] = {"mode": "paired_within_unit", "description": "TEST-ONLY paired within-organism washout allocation."}
    durability["units"] = []
    for arm_id in ("TEST-arm-treated", "TEST-arm-comparator"):
        for unit_id in unit_ids:
            is_terminal_unit = unit_id == "TEST-U-P-C"
            durability["units"].append({
                "unit_id": unit_id,
                "arm_id": arm_id,
                "attrited": False,
                "excluded": is_terminal_unit and mode == "excluded",
                "terminal_event": is_terminal_unit and mode == "terminal",
                "terminal_event_kind": "death" if is_terminal_unit and mode == "terminal" else None,
                "nonresponse": None if is_terminal_unit else False,
                "rebound": None if is_terminal_unit else False,
                "loss_of_function": None if is_terminal_unit else False,
                "outcomes_inapplicable": is_terminal_unit,
            })
    doc["observations"] = [item for item in doc["observations"] if item["domain"] != DURABILITY_DOMAIN]
    for endpoint in doc["endpoints"]:
        endpoint_id = endpoint["endpoint_id"]
        assay_id = assay_by_domain[endpoint["domain"]]
        for arm_id in ("TEST-arm-treated", "TEST-arm-comparator"):
            for unit_id in ("TEST-U-P-A", "TEST-U-P-B"):
                for time in (20, 25, 30):
                    doc["observations"].append({
                        "observation_id": f"TEST-PAIR-DUR-{endpoint_id}-{arm_id}-{unit_id}-{time}",
                        "domain": DURABILITY_DOMAIN,
                        "endpoint_id": endpoint_id,
                        "assay_id": assay_id,
                        "unit_id": unit_id,
                        "arm_id": arm_id,
                        "phase": "post_withdrawal",
                        "measurement_kind": "post_withdrawal_functional",
                        "time": time,
                        "status": "measured",
                        "provenance": provenance(),
                        "direct_empirical": True,
                        "direct_measurement": True,
                        "native_value": 13.0 if arm_id == "TEST-arm-treated" else 10.0,
                        "native_unit": "TEST-native-functional-unit",
                        "batch_ids": ["TEST-batch-assessment", "TEST-batch-husbandry"],
                    })
    adverse = doc["evidence_ledger"]["adverse_outcomes"]
    adverse["design"] = {"mode": "paired_within_unit", "description": "TEST-ONLY paired within-organism adverse allocation."}
    adverse["units"] = []
    adverse_pairs = [
        (arm_id, unit_id)
        for arm_id in ("TEST-arm-treated", "TEST-arm-comparator")
        for unit_id in unit_ids
    ] + [("TEST-arm-hazard", "TEST-U-H-A"), ("TEST-arm-hazard", "TEST-U-H-B")]
    for arm_id, unit_id in adverse_pairs:
        is_terminal_unit = unit_id == "TEST-U-P-C"
        if is_terminal_unit and mode == "terminal":
            flags = {"surviving": False, "early_death": True, "excluded": False, "terminal_disposition": "early_death"}
        elif is_terminal_unit and mode == "excluded":
            flags = {"surviving": False, "early_death": False, "excluded": True, "terminal_disposition": "excluded"}
        else:
            flags = {"surviving": True, "early_death": False, "excluded": False, "terminal_disposition": "surviving"}
        outcomes = []
        for definition in doc["adverse_outcome_definitions"]:
            present = is_terminal_unit and mode == "terminal" and definition["kind"] == "mortality"
            outcomes.append({"outcome_id": definition["outcome_id"], "present": present})
        adverse["units"].append({
            "unit_id": unit_id,
            "arm_id": arm_id,
            "enrolled": True,
            "dosed": arm_id == "TEST-arm-treated",
            "surviving": flags["surviving"],
            "early_death": flags["early_death"],
            "necropsied": True,
            "excluded": flags["excluded"],
            "terminal_disposition": flags["terminal_disposition"],
            "pathology": {
                "status": "measured",
                "site_specific": True,
                "blinded": True,
                "organ_assessments": [
                    {"organ_id": organ["organ_id"], "status": "measured", "finding": "TEST-ONLY declared native finding; no real pathology."}
                    for organ in doc["pathology_organs"]
                ],
                "provenance": provenance(),
                "direct_empirical": True,
                "direct_measurement": True,
            },
            "cause_assessment": {
                "status": "adjudicated",
                "provenance": provenance(),
                "direct_empirical": True,
                "direct_measurement": True,
            },
            "outcomes": outcomes,
        })
    return doc


def matched_two_stratum_document():
    doc = copy.deepcopy(measured_document())
    new_arm_units = {
        "TEST-arm-treated": ["TEST-U-T-C", "TEST-U-T-D"],
        "TEST-arm-comparator": ["TEST-U-C-C", "TEST-U-C-D"],
    }
    for arm_id, unit_ids in new_arm_units.items():
        arm = next(item for item in doc["arms"] if item["arm_id"] == arm_id)
        arm["unit_ids"] = sorted(arm["unit_ids"] + unit_ids)
        for unit_id in unit_ids:
            doc["independent_units"].append({
                "unit_id": unit_id,
                "provenance": provenance(),
                "description": "TEST-ONLY invented matched-stratum independent organism.",
                "sex": "male",
                "strain_id": "TEST-strain-1",
                "model_class": "wild_type_aged",
                "age_cohort_class": "aged_adult",
            })
    endpoint_by_domain = {item["domain"]: item["endpoint_id"] for item in doc["endpoints"]}
    assay_by_domain = {item["domain"]: item["assay_id"] for item in doc["assays"]}
    schedule = [
        ("baseline_functional", 0, 10.0),
        ("intervention_functional", 5, 11.0),
        ("withdrawal_functional", 10, 12.0),
        ("final_functional", 15, 13.0),
    ]
    for domain in FUNCTIONAL_DOMAINS:
        key = empirical.DOMAIN_LEDGER_KEYS[domain]
        entry = doc["evidence_ledger"][key]
        endpoint_id = endpoint_by_domain[domain]
        assay_id = assay_by_domain[domain]
        for arm_id, unit_ids in new_arm_units.items():
            for unit_id in unit_ids:
                entry["units"].append({
                    "unit_id": unit_id,
                    "arm_id": arm_id,
                    "attrited": False,
                    "excluded": False,
                    "terminal_event": False,
                    "terminal_event_kind": None,
                })
                for kind, time, treated_value in schedule:
                    value = treated_value if arm_id == "TEST-arm-treated" else 10.0
                    doc["observations"].append({
                        "observation_id": f"TEST-MALE-OBS-{key}-{arm_id}-{unit_id}-{kind}-{time}",
                        "domain": domain,
                        "endpoint_id": endpoint_id,
                        "assay_id": assay_id,
                        "unit_id": unit_id,
                        "arm_id": arm_id,
                        "phase": empirical.MEASUREMENT_PHASES[kind][0],
                        "measurement_kind": kind,
                        "time": time,
                        "status": "measured",
                        "provenance": provenance(),
                        "direct_empirical": True,
                        "direct_measurement": True,
                        "native_value": value,
                        "native_unit": "TEST-native-functional-unit",
                        "batch_ids": ["TEST-batch-assessment", "TEST-batch-husbandry"],
                    })
    durability = doc["evidence_ledger"]["post_withdrawal_durability"]
    for arm_id, unit_ids in new_arm_units.items():
        for unit_id in unit_ids:
            durability["units"].append({
                "unit_id": unit_id,
                "arm_id": arm_id,
                "attrited": False,
                "excluded": False,
                "terminal_event": False,
                "terminal_event_kind": None,
                "nonresponse": False,
                "rebound": False,
                "loss_of_function": False,
                "outcomes_inapplicable": False,
            })
    for endpoint in doc["endpoints"]:
        endpoint_id = endpoint["endpoint_id"]
        assay_id = assay_by_domain[endpoint["domain"]]
        for arm_id, unit_ids in new_arm_units.items():
            for unit_id in unit_ids:
                for time in (20, 25, 30):
                    doc["observations"].append({
                        "observation_id": f"TEST-MALE-DUR-{endpoint_id}-{arm_id}-{unit_id}-{time}",
                        "domain": DURABILITY_DOMAIN,
                        "endpoint_id": endpoint_id,
                        "assay_id": assay_id,
                        "unit_id": unit_id,
                        "arm_id": arm_id,
                        "phase": "post_withdrawal",
                        "measurement_kind": "post_withdrawal_functional",
                        "time": time,
                        "status": "measured",
                        "provenance": provenance(),
                        "direct_empirical": True,
                        "direct_measurement": True,
                        "native_value": 13.0 if arm_id == "TEST-arm-treated" else 10.0,
                        "native_unit": "TEST-native-functional-unit",
                        "batch_ids": ["TEST-batch-assessment", "TEST-batch-husbandry"],
                    })
    adverse = doc["evidence_ledger"]["adverse_outcomes"]
    for arm_id, unit_ids in new_arm_units.items():
        for unit_id in unit_ids:
            adverse["units"].append({
                "unit_id": unit_id,
                "arm_id": arm_id,
                "enrolled": True,
                "dosed": arm_id == "TEST-arm-treated",
                "surviving": True,
                "early_death": False,
                "necropsied": True,
                "excluded": False,
                "terminal_disposition": "surviving",
                "pathology": {
                    "status": "measured",
                    "site_specific": True,
                    "blinded": True,
                    "organ_assessments": [
                        {"organ_id": organ["organ_id"], "status": "measured", "finding": "TEST-ONLY declared native finding; no real pathology."}
                        for organ in doc["pathology_organs"]
                    ],
                    "provenance": provenance(),
                    "direct_empirical": True,
                    "direct_measurement": True,
                },
                "cause_assessment": {
                    "status": "adjudicated",
                    "provenance": provenance(),
                    "direct_empirical": True,
                    "direct_measurement": True,
                },
                "outcomes": [{"outcome_id": item["outcome_id"], "present": False} for item in doc["adverse_outcome_definitions"]],
            })
    return doc


def attrite_units(doc, unit_ids):
    target_units = set(unit_ids)
    for domain in FUNCTIONAL_DOMAINS:
        key = empirical.DOMAIN_LEDGER_KEYS[domain]
        for row in doc["evidence_ledger"][key]["units"]:
            if row["unit_id"] in target_units:
                row.update(attrited=True, excluded=False, terminal_event=False, terminal_event_kind=None)
        doc["observations"] = [
            item for item in doc["observations"]
            if not (
                item["domain"] == domain
                and item["unit_id"] in target_units
                and item["measurement_kind"] != "baseline_functional"
            )
        ]
    durability = doc["evidence_ledger"]["post_withdrawal_durability"]
    for row in durability["units"]:
        if row["unit_id"] in target_units:
            row.update(
                attrited=True,
                excluded=False,
                terminal_event=False,
                terminal_event_kind=None,
                nonresponse=None,
                rebound=None,
                loss_of_function=None,
                outcomes_inapplicable=True,
            )
    doc["observations"] = [
        item for item in doc["observations"]
        if not (item["domain"] == DURABILITY_DOMAIN and item["unit_id"] in target_units)
    ]
    return doc


def single_unit_per_arm_document():
    doc = copy.deepcopy(measured_document())
    keep = {"TEST-U-T-A", "TEST-U-C-A", "TEST-U-H-A"}
    doc["independent_units"] = [item for item in doc["independent_units"] if item["unit_id"] in keep]
    for arm in doc["arms"]:
        arm["unit_ids"] = [unit_id for unit_id in arm["unit_ids"] if unit_id in keep]
    for entry in doc["evidence_ledger"].values():
        if "units" in entry:
            entry["units"] = [row for row in entry["units"] if row["unit_id"] in keep]
    doc["observations"] = [item for item in doc["observations"] if item["unit_id"] in keep]
    return doc


def recursive_reorder(value):
    if isinstance(value, dict):
        return {key: recursive_reorder(child) for key, child in reversed(list(value.items()))}
    if isinstance(value, list):
        return [recursive_reorder(child) for child in reversed(value)]
    return value


def find_observation(doc, domain, unit_id, arm_id, kind, time):
    return next(
        item for item in doc["observations"]
        if item["domain"] == domain
        and item["unit_id"] == unit_id
        and item["arm_id"] == arm_id
        and item["measurement_kind"] == kind
        and item["time"] == time
    )


def gate(report, domain):
    return report["evidence_gates"][domain]


class OrganismalFunctionEmpiricalChecks(unittest.TestCase):
    def test_complete_declared_fixture_passes_all_seven_gates_and_is_review_only(self):
        report = assess_organismal_function_empirical_input(measured_document())
        self.assertEqual(report["schema_id"], SCHEMA_ID)
        self.assertEqual(set(report["evidence_gates"]), set(EMPIRICAL_DOMAINS))
        for domain in EMPIRICAL_DOMAINS:
            current = report["evidence_gates"][domain]
            self.assertTrue(current["gate_passed_for_research_evidence"], current["blocking_reasons"])
            self.assertEqual(current["evidence_status"], "measured_complete_for_research_evidence")
            self.assertEqual(current["blocking_reasons"], [])
            self.assertEqual(current["blocking_codes"], [])
            self.assertEqual(current["gate_id"], domain)
        completeness = report["research_completeness"]
        self.assertTrue(completeness["gate_passed_for_research_evidence"])
        self.assertTrue(completeness["all_seven_native_domains_measured_complete"])
        self.assertEqual(completeness["blocking_domains"], [])
        self.assertEqual(completeness["blocking_reasons"], [])
        self.assertEqual(completeness["maximum_positive_claim"], "eligible_for_scoped_human_review")
        self.assertEqual(completeness["human_review_status"], "eligible_for_scoped_human_review")
        self.assertTrue(all(value is False for value in report["readiness"].values()))
        self.assertTrue(all(value["claim_supported"] is False for value in report["biological_and_clinical_claim_gates"].values()))
        boundaries = report["inference_boundaries"]
        for key in (
            "timepoints_replicates_or_assessments_are_independent_units",
            "simulation_models_rerun",
            "calibration_rerun",
            "models_fit",
            "cross_assay_values_normalized_or_compared",
            "population_effects_inferred",
            "composite_safety_or_readiness_score_computed",
            "cross_domain_offset_or_composite_function_score_computed",
            "clinical_effect_or_efficacy_inferred",
            "threshold_crossing_is_clinical_efficacy",
            "molecular_persistence_or_early_peak_used_for_durability",
            "declared_source_provenance_authenticated",
        ):
            self.assertFalse(boundaries[key])
        codes = {item["code"] for item in report["nonclaims"]}
        self.assertIn("no_cross_domain_offset_or_composite_score", codes)
        self.assertIn("declared_direction_and_threshold_are_inputs_not_defaults", codes)
        self.assertEqual(report["input_summary"]["observation_count"], 140)
        self.assertEqual(report["input_summary"]["qc_record_count"], 5)
        self.assertEqual(report["input_summary"]["independent_unit_count"], 6)
        self.assertEqual(report["input_summary"]["arm_count"], 3)
        self.assertEqual(report["input_summary"]["adverse_outcome_row_count"], 6)
        self.assertEqual(report["input_summary"]["pathology_organ_count"], 8)
        self.assertEqual(report["input_summary"]["intervention_class"], "non_delivery_non_reprogramming")
        self.assertEqual(report["input_summary"]["cohort_stratum_count"], 1)
        self.assertEqual(report["intervention_metadata"]["induction_window"]["end_time_units"], 5.0)
        self.assertEqual(report["observations"][0]["native_unit"], "TEST-native-functional-unit")
        self.assertTrue(all("sex" in item and "strain_id" in item for item in report["independent_units"]))
        neuro = report["domain_summaries"][NEUROMUSCULAR_DOMAIN]
        self.assertEqual(neuro["initial_denominator"], 4)
        self.assertEqual(neuro["final_denominator"], 4)
        self.assertEqual(neuro["observed_direction_counts"], {"improved": 2, "worsened": 0, "unchanged": 2, "unknown": 0})
        self.assertEqual(neuro["threshold_counts"], {"declared": 4, "not_declared": 0, "met": 2, "not_met": 2})
        self.assertEqual(
            [item["measurement_kind"] for item in neuro["schedule"]["required_assessments"]],
            ["baseline_functional", "intervention_functional", "withdrawal_functional", "final_functional"],
        )
        durability = report["domain_summaries"][DURABILITY_DOMAIN]
        self.assertEqual(durability["initial_denominator"], 4)
        self.assertEqual(durability["final_denominator"], 4)
        self.assertEqual(durability["horizon_covered_row_count"], 4)
        self.assertEqual(durability["rebound_not_applicable_unit_count"], 0)
        self.assertEqual([item["time"] for item in durability["schedule"]["required_assessments"]], [20, 25, 30])
        self.assertEqual(len(durability["observed_horizon_values"]), 20)
        self.assertEqual(set(durability["control_applicability"]), {"delivery_vector", "mock_withdrawal", "vehicle", "young_reference"})
        adverse = report["domain_summaries"][ADVERSE_DOMAIN]
        self.assertEqual(adverse["itt_accounting"]["structured_arm_allocation_count"], 6)
        self.assertEqual(adverse["itt_accounting"]["row_count"], 6)
        self.assertEqual(adverse["itt_accounting"]["unique_independent_unit_row_count"], 6)
        self.assertEqual(adverse["itt_accounting"]["duplicate_unit_row_count"], 0)
        self.assertEqual(adverse["itt_accounting"]["duplicate_independent_unit_ids"], [])
        self.assertTrue(adverse["itt_accounting"]["itt_disposition_conserved"])
        self.assertTrue(adverse["itt_accounting"]["dosed_subset_of_enrolled"])
        self.assertEqual(adverse["itt_accounting"]["valid_terminal_dispositions"], ["early_death", "excluded", "surviving"])
        self.assertEqual(adverse["itt_accounting"]["enrolled_count"], 6)
        self.assertEqual(adverse["itt_accounting"]["dosed_count"], 2)
        self.assertEqual(adverse["itt_accounting"]["non_dosed_comparator_count"], 4)
        self.assertEqual(adverse["itt_accounting"]["surviving_count"], 6)
        self.assertEqual(adverse["itt_accounting"]["early_death_count"], 0)
        self.assertEqual(adverse["itt_accounting"]["necropsied_count"], 6)
        self.assertEqual(adverse["itt_accounting"]["excluded_count"], 0)
        self.assertEqual(adverse["pathology_organ_ids"], sorted([
            "TEST-organ-liver", "TEST-organ-kidney", "TEST-organ-pancreas", "TEST-organ-gut",
            "TEST-organ-lung", "TEST-organ-skin", "TEST-organ-brain", "TEST-organ-hematopoietic",
        ]))
        self.assertEqual(set(adverse["pathology_organ_kinds"].values()), set(empirical.REQUIRED_PATHOLOGY_ORGAN_KINDS))
        self.assertEqual(adverse["required_pathology_organ_kinds"], list(empirical.REQUIRED_PATHOLOGY_ORGAN_KINDS))
        self.assertEqual(adverse["missing_pathology_organ_kinds"], [])
        self.assertEqual(adverse["duplicate_pathology_organ_kinds"], [])
        self.assertEqual(adverse["required_adverse_outcome_kinds"], list(empirical.CORE_ADVERSE_OUTCOME_KINDS))
        self.assertEqual(adverse["missing_core_adverse_outcome_kinds"], [])
        self.assertEqual(adverse["organ_status_counts"], {"measured": 48, "not_assessed": 0, "unevaluable": 0})
        self.assertEqual(adverse["cause_assessment_status_counts"], {"adjudicated": 6, "not_assessed": 0, "unevaluable": 0})
        self.assertEqual(adverse["terminal_disposition_counts"], {"early_death": 0, "excluded": 0, "surviving": 6})
        for outcome_id in adverse["outcome_counts"]:
            self.assertEqual(adverse["outcome_counts"][outcome_id], {"present": 0, "absent": 6, "unknown": 0, "missing": 0})
        self.assertEqual(adverse["cohort_stratification"]["unit_metadata_complete"], True)
        self.assertEqual(adverse["cohort_stratification"]["stratum_count"], 1)
        self.assertEqual(adverse["cohort_stratification"]["strata"][0]["row_count"], 6)
        self.assertEqual(adverse["cohort_stratification"]["strata"][0]["outcome_counts"]["TEST-outcome-malignancy"]["absent"], 6)
        self.assertEqual(report["resource_usage"]["required_combinations"]["used"] > 0, True)
        self.assertIs(empirical._validate_emitted_report(report), report)

    def test_synthetic_failing_example_is_unverified_and_fails_closed(self):
        document = load_organismal_function_empirical_input(EXAMPLE_PATH)
        report = assess_organismal_function_empirical_input(document)
        self.assertEqual(report["schema_id"], SCHEMA_ID)
        self.assertEqual(report["dataset_provenance"]["record_kind"], "synthetic")
        self.assertIn("SYNTHETIC", report["dataset_id"])
        self.assertIn("SYNTHETIC", report["scope_id"])
        self.assertTrue(report["scope_provenance"] == "declared_unverified")
        self.assertFalse(report["scope_authenticated"])
        self.assertEqual(report["research_completeness"]["maximum_positive_claim"], "none")
        self.assertFalse(report["research_completeness"]["gate_passed_for_research_evidence"])
        self.assertTrue(all(value is False for value in report["readiness"].values()))
        for domain in EMPIRICAL_DOMAINS:
            current = report["evidence_gates"][domain]
            self.assertFalse(current["gate_passed_for_research_evidence"])
            self.assertTrue(current["blocking_reasons"])
            self.assertTrue(current["blocking_codes"])
        self.assertEqual(gate(report, NEUROMUSCULAR_DOMAIN)["evidence_status"], "synthetic_only")
        self.assertEqual(gate(report, CARDIOPULMONARY_DOMAIN)["evidence_status"], "not_assessed")
        self.assertIs(empirical._validate_emitted_report(report), report)

    def test_proxy_and_molecular_resting_endpoint_roles_cannot_substitute(self):
        endpoint = next(item for item in measured_document()["endpoints"] if item["domain"] == NEUROMUSCULAR_DOMAIN)
        for role in sorted(PROXY_ENDPOINT_ROLES):
            document = measured_document()
            target = next(item for item in document["endpoints"] if item["endpoint_id"] == endpoint["endpoint_id"])
            target["role"] = role
            with self.subTest(role=role):
                report = assess_organismal_function_empirical_input(document)
                current = gate(report, NEUROMUSCULAR_DOMAIN)
                self.assertFalse(current["gate_passed_for_research_evidence"])
                self.assertIn("proxy_or_incompatible_endpoint_role", current["blocking_codes"])
                self.assertIn("proxies", json.dumps(current["blocking_reasons"]).lower())
                self.assertTrue(gate(report, CARDIOPULMONARY_DOMAIN)["gate_passed_for_research_evidence"])
                self.assertNotEqual(report["research_completeness"]["human_review_status"], "eligible_for_scoped_human_review")
        cases = (
            (NEUROMUSCULAR_DOMAIN, "muscle_mass"),
            (CARDIOPULMONARY_DOMAIN, "resting_biomarker"),
            (CARDIOPULMONARY_DOMAIN, "perfusion"),
            (METABOLIC_DOMAIN, "analyte_level"),
            (METABOLIC_DOMAIN, "signaling_marker"),
            (IMMUNE_DOMAIN, "cell_count"),
            (IMMUNE_DOMAIN, "cytokine_level"),
            (IMMUNE_DOMAIN, "ex_vivo_cytolysis"),
            (NEUROCOGNITIVE_DOMAIN, "histology"),
            (NEUROCOGNITIVE_DOMAIN, "delivery_marker"),
            (NEUROCOGNITIVE_DOMAIN, "exploratory_behavior"),
        )
        for domain, role in cases:
            document = measured_document()
            target = next(item for item in document["endpoints"] if item["domain"] == domain)
            target["role"] = role
            with self.subTest(domain=domain, role=role):
                current = gate(assess_organismal_function_empirical_input(document), domain)
                self.assertFalse(current["gate_passed_for_research_evidence"])
                self.assertIn("proxy_or_incompatible_endpoint_role", current["blocking_codes"])
        document = measured_document()
        target = next(item for item in document["endpoints"] if item["endpoint_id"] == endpoint["endpoint_id"])
        target["role"] = "exertional_functional_reserve"
        current = gate(assess_organismal_function_empirical_input(document), NEUROMUSCULAR_DOMAIN)
        self.assertFalse(current["gate_passed_for_research_evidence"])
        self.assertIn("proxy_or_incompatible_endpoint_role", current["blocking_codes"])

    def test_missing_native_provenance_directness_and_root_synthetic_fail_closed(self):
        document = measured_document()
        del document["independent_units"][0]["provenance"]
        with self.assertRaises(ValueError):
            assess_organismal_function_empirical_input(document)
        document = measured_document()
        document["independent_units"][0]["provenance"] = provenance("model")
        report = assess_organismal_function_empirical_input(document)
        self.assertTrue(all(not item["gate_passed_for_research_evidence"] for item in report["evidence_gates"].values()))
        self.assertTrue(any(item["empirical_status"] == "inferred_only" for item in report["independent_unit_assessments"]))
        self.assertIn("independent unit", json.dumps(report["evidence_gates"][NEUROMUSCULAR_DOMAIN]["blocking_reasons"]).lower())
        self.assertIn("cannot launder unit provenance", json.dumps(report["evidence_gates"][NEUROMUSCULAR_DOMAIN]["blocking_reasons"]))
        document = measured_document()
        target = find_observation(document, NEUROMUSCULAR_DOMAIN, "TEST-U-T-A", "TEST-arm-treated", "final_functional", 15)
        target["provenance"] = provenance("synthetic")
        report = assess_organismal_function_empirical_input(document)
        self.assertEqual(gate(report, NEUROMUSCULAR_DOMAIN)["evidence_status"], "synthetic_only")
        self.assertFalse(gate(report, NEUROMUSCULAR_DOMAIN)["gate_passed_for_research_evidence"])
        self.assertIn("nonmeasured_observation", gate(report, NEUROMUSCULAR_DOMAIN)["blocking_codes"])
        self.assertTrue(gate(report, CARDIOPULMONARY_DOMAIN)["gate_passed_for_research_evidence"])
        self.assertTrue(gate(report, DURABILITY_DOMAIN)["gate_passed_for_research_evidence"])
        document = measured_document()
        assay = next(item for item in document["assays"] if item["domain"] == NEUROMUSCULAR_DOMAIN)
        assay["provenance"] = provenance("synthetic")
        report = assess_organismal_function_empirical_input(document)
        self.assertEqual(gate(report, NEUROMUSCULAR_DOMAIN)["evidence_status"], "inferred_only")
        self.assertFalse(gate(report, NEUROMUSCULAR_DOMAIN)["gate_passed_for_research_evidence"])
        self.assertFalse(gate(report, DURABILITY_DOMAIN)["gate_passed_for_research_evidence"])
        document = measured_document()
        target = find_observation(document, NEUROMUSCULAR_DOMAIN, "TEST-U-T-A", "TEST-arm-treated", "final_functional", 15)
        target["direct_empirical"] = False
        report = assess_organismal_function_empirical_input(document)
        self.assertEqual(gate(report, NEUROMUSCULAR_DOMAIN)["evidence_status"], "inferred_only")
        document = measured_document()
        target = find_observation(document, NEUROMUSCULAR_DOMAIN, "TEST-U-T-A", "TEST-arm-treated", "final_functional", 15)
        target["native_value"] = None
        report = assess_organismal_function_empirical_input(document)
        observation_assessment = next(
            item for item in report["observation_assessments"] if item["observation_id"] == target["observation_id"]
        )
        self.assertEqual(observation_assessment["empirical_status"], "insufficient")
        self.assertFalse(gate(report, NEUROMUSCULAR_DOMAIN)["gate_passed_for_research_evidence"])
        for root_kind, expected in (("synthetic", "synthetic_only"), ("derived", "inferred_only"), ("model", "inferred_only")):
            document = measured_document()
            document["provenance"] = provenance(root_kind)
            with self.subTest(root_kind=root_kind):
                report = assess_organismal_function_empirical_input(document)
                self.assertTrue(all(item["evidence_status"] == expected for item in report["evidence_gates"].values()))
                self.assertTrue(all(not item["gate_passed_for_research_evidence"] for item in report["evidence_gates"].values()))

    def test_technical_replicates_and_timepoints_do_not_inflate_n(self):
        document = single_unit_per_arm_document()
        report = assess_organismal_function_empirical_input(document)
        summary = report["domain_summaries"][NEUROMUSCULAR_DOMAIN]
        self.assertEqual(summary["independent_unit_count"], 2)
        self.assertEqual(summary["initial_denominator"], 2)
        self.assertEqual(summary["final_denominator"], 2)
        self.assertEqual([item["independent_unit_count"] for item in summary["arm_accounting"]], [1, 1])
        current = gate(report, NEUROMUSCULAR_DOMAIN)
        self.assertFalse(current["gate_passed_for_research_evidence"])
        self.assertIn("fewer_than_two_independent_units", current["blocking_codes"])
        self.assertIn("fewer_than_two_final_completers_per_stratum", current["blocking_codes"])
        baseline = find_observation(document, NEUROMUSCULAR_DOMAIN, "TEST-U-T-A", "TEST-arm-treated", "baseline_functional", 0)
        duplicate = copy.deepcopy(baseline)
        duplicate["observation_id"] += "-technical-replicate"
        document["observations"].append(duplicate)
        report = assess_organismal_function_empirical_input(document)
        summary = report["domain_summaries"][NEUROMUSCULAR_DOMAIN]
        self.assertEqual(summary["independent_unit_count"], 2)
        self.assertEqual(summary["initial_denominator"], 2)
        self.assertEqual(summary["final_denominator"], 2)
        self.assertEqual(summary["observation_count"], 9)
        self.assertFalse(gate(report, NEUROMUSCULAR_DOMAIN)["gate_passed_for_research_evidence"])
        document = measured_document()
        document["evidence_ledger"]["neuromuscular_function"]["units"].append(
            copy.deepcopy(document["evidence_ledger"]["neuromuscular_function"]["units"][0])
        )
        with self.assertRaisesRegex(ValueError, "duplicate unit/arm row"):
            assess_organismal_function_empirical_input(document)
        document = measured_document()
        document["arms"][0]["unit_ids"].append("TEST-U-T-A")
        with self.assertRaisesRegex(ValueError, "unique IDs"):
            assess_organismal_function_empirical_input(document)

    def test_qc_missing_wrong_assay_nonmeasured_and_assay_validation(self):
        document = measured_document()
        document["qc_records"] = [item for item in document["qc_records"] if item["assay_id"] != "TEST-assay-neuromuscular_function"]
        report = assess_organismal_function_empirical_input(document)
        self.assertFalse(gate(report, NEUROMUSCULAR_DOMAIN)["gate_passed_for_research_evidence"])
        self.assertIn("missing_domain_qc", gate(report, NEUROMUSCULAR_DOMAIN)["blocking_codes"])
        self.assertFalse(gate(report, DURABILITY_DOMAIN)["gate_passed_for_research_evidence"])
        self.assertTrue(gate(report, CARDIOPULMONARY_DOMAIN)["gate_passed_for_research_evidence"])
        document = measured_document()
        next(item for item in document["qc_records"] if "neuromuscular" in item["assay_id"])["kind"] = "immune_functional_challenge_qc"
        with self.assertRaisesRegex(ValueError, "incompatible"):
            assess_organismal_function_empirical_input(document)
        document = measured_document()
        qc = next(item for item in document["qc_records"] if "neuromuscular" in item["assay_id"])
        qc["status"] = "unevaluable"
        qc["native_value"] = None
        report = assess_organismal_function_empirical_input(document)
        self.assertFalse(gate(report, NEUROMUSCULAR_DOMAIN)["gate_passed_for_research_evidence"])
        self.assertIn("nonmeasured_domain_qc", gate(report, NEUROMUSCULAR_DOMAIN)["blocking_codes"])
        document = measured_document()
        qc = next(item for item in document["qc_records"] if "neuromuscular" in item["assay_id"])
        qc["direct_measurement"] = False
        report = assess_organismal_function_empirical_input(document)
        self.assertEqual(gate(report, NEUROMUSCULAR_DOMAIN)["evidence_status"], "inferred_only")
        document = measured_document()
        assay = next(item for item in document["assays"] if item["domain"] == NEUROMUSCULAR_DOMAIN)
        assay["kind"] = "cardiopulmonary_exertional_assay"
        with self.assertRaisesRegex(ValueError, "incompatible"):
            assess_organismal_function_empirical_input(document)
        document = measured_document()
        qc = next(item for item in document["qc_records"] if "neuromuscular" in item["assay_id"])
        qc["assay_id"] = "missing-assay"
        with self.assertRaisesRegex(ValueError, "not declared"):
            assess_organismal_function_empirical_input(document)

    def test_paired_terminal_event_and_exclusion_are_valid_and_never_double_n(self):
        for mode in ("terminal", "excluded"):
            document = paired_document(mode)
            with self.subTest(mode=mode):
                report = assess_organismal_function_empirical_input(document)
                for domain in (*FUNCTIONAL_DOMAINS, DURABILITY_DOMAIN):
                    self.assertTrue(gate(report, domain)["gate_passed_for_research_evidence"], gate(report, domain)["blocking_reasons"])
                adverse_gate = gate(report, ADVERSE_DOMAIN)
                self.assertFalse(adverse_gate["gate_passed_for_research_evidence"])
                self.assertIn("adverse_requires_disjoint_parallel_design", adverse_gate["blocking_codes"])
                self.assertIn("adverse_duplicate_independent_unit_rows", adverse_gate["blocking_codes"])
                self.assertIn(ADVERSE_DOMAIN, report["research_completeness"]["blocking_domains"])
                self.assertEqual(report["research_completeness"]["maximum_positive_claim"], "none")
                neuro = report["domain_summaries"][NEUROMUSCULAR_DOMAIN]
                self.assertEqual(neuro["independent_unit_count"], 3)
                self.assertEqual(neuro["initial_denominator"], 3)
                self.assertEqual(neuro["final_denominator"], 2)
                durability = report["domain_summaries"][DURABILITY_DOMAIN]
                self.assertEqual(durability["independent_unit_count"], 3)
                self.assertEqual(durability["initial_denominator"], 3)
                self.assertEqual(durability["final_denominator"], 2)
                self.assertEqual(durability["rebound_not_applicable_unit_count"], 1)
                adverse = report["domain_summaries"][ADVERSE_DOMAIN]
                self.assertEqual(adverse["independent_unit_count"], 5)
                self.assertEqual(adverse["row_count"], 8)
                self.assertEqual(adverse["itt_accounting"]["structured_arm_allocation_count"], 8)
                self.assertEqual(adverse["itt_accounting"]["unique_independent_unit_row_count"], 5)
                self.assertEqual(adverse["itt_accounting"]["duplicate_unit_row_count"], 3)
                self.assertEqual(adverse["itt_accounting"]["duplicate_independent_unit_ids"], ["TEST-U-P-A", "TEST-U-P-B", "TEST-U-P-C"])
                self.assertEqual(adverse["itt_accounting"]["enrolled_count"], 8)
                self.assertEqual(adverse["itt_accounting"]["dosed_count"], 3)
                self.assertEqual(adverse["itt_accounting"]["non_dosed_comparator_count"], 5)
                if mode == "terminal":
                    self.assertEqual(neuro["terminal_event_count"], 1)
                    self.assertEqual(durability["terminal_event_count"], 1)
                    self.assertEqual(adverse["itt_accounting"]["early_death_count"], 2)
                    self.assertEqual(adverse["itt_accounting"]["surviving_count"], 6)
                    self.assertEqual(adverse["terminal_disposition_counts"]["early_death"], 2)
                    self.assertEqual(adverse["outcome_counts"]["TEST-outcome-mortality"], {"present": 2, "absent": 6, "unknown": 0, "missing": 0})
                else:
                    self.assertEqual(neuro["excluded_count"], 1)
                    self.assertEqual(durability["excluded_count"], 1)
                    self.assertEqual(adverse["itt_accounting"]["early_death_count"], 0)
                    self.assertEqual(adverse["itt_accounting"]["excluded_count"], 2)
                    self.assertEqual(adverse["itt_accounting"]["surviving_count"], 6)
                    self.assertEqual(adverse["terminal_disposition_counts"]["excluded"], 2)
                self.assertIs(empirical._validate_emitted_report(report), report)
        document = paired_document("terminal")
        row = next(
            item for item in document["evidence_ledger"]["neuromuscular_function"]["units"]
            if item["unit_id"] == "TEST-U-P-C" and item["arm_id"] == "TEST-arm-treated"
        )
        row.update(excluded=True, terminal_event=False, terminal_event_kind=None)
        report = assess_organismal_function_empirical_input(document)
        self.assertFalse(gate(report, NEUROMUSCULAR_DOMAIN)["gate_passed_for_research_evidence"])
        self.assertIn("paired_disposition_mismatch", gate(report, NEUROMUSCULAR_DOMAIN)["blocking_codes"])
        document = paired_document("terminal")
        document["evidence_ledger"]["neuromuscular_function"]["design"]["mode"] = "parallel_independent"
        report = assess_organismal_function_empirical_input(document)
        self.assertFalse(gate(report, NEUROMUSCULAR_DOMAIN)["gate_passed_for_research_evidence"])
        self.assertIn("parallel_disjoint_allocation_overlap", gate(report, NEUROMUSCULAR_DOMAIN)["blocking_codes"])

    def test_functional_schedule_reconciliation_required_kinds_horizon_and_follow_up(self):
        def mutated_schedule(change):
            document = measured_document()
            schedule = document["evidence_ledger"]["neuromuscular_function"]["schedule"]
            change(document, schedule)
            return assess_organismal_function_empirical_input(document)

        cases = (
            ("baseline", lambda doc, schedule: schedule["required_assessments"].remove({"time": 0, "measurement_kind": "baseline_functional"}), "missing_baseline_required_assessment"),
            ("intervention", lambda doc, schedule: schedule["required_assessments"].remove({"time": 5, "measurement_kind": "intervention_functional"}), "missing_intervention_required_assessment"),
            ("withdrawal", lambda doc, schedule: schedule["required_assessments"].remove({"time": 10, "measurement_kind": "withdrawal_functional"}), "missing_withdrawal_required_assessment"),
            ("final", lambda doc, schedule: schedule["required_assessments"].remove({"time": 15, "measurement_kind": "final_functional"}), "missing_final_required_assessment_at_horizon"),
            ("prespecified", lambda doc, schedule: schedule.update(prespecified=False), "schedule_not_prespecified"),
            ("after horizon", lambda doc, schedule: schedule["required_assessments"].append({"time": 16, "measurement_kind": "withdrawal_functional"}), "required_assessment_after_final_horizon"),
            ("horizon after followup", lambda doc, schedule: schedule.update(final_required_horizon=16), "final_horizon_follow_up_mismatch"),
            ("intervention after exposure", lambda doc, schedule: next(item for item in schedule["required_assessments"] if item["measurement_kind"] == "intervention_functional").update(time=6), "intervention_assessment_after_exposure_end"),
            ("withdrawal before exposure", lambda doc, schedule: next(item for item in schedule["required_assessments"] if item["measurement_kind"] == "withdrawal_functional").update(time=4), "withdrawal_assessment_before_exposure_end"),
            ("horizon before exposure", lambda doc, schedule: doc["evidence_ledger"]["neuromuscular_function"].update(exposure_duration_time_units=16), "final_horizon_before_exposure_end"),
        )
        for name, change, expected_code in cases:
            with self.subTest(name=name):
                report = mutated_schedule(change)
                current = gate(report, NEUROMUSCULAR_DOMAIN)
                self.assertFalse(current["gate_passed_for_research_evidence"])
                self.assertIn(expected_code, current["blocking_codes"])
        document = measured_document()
        document["evidence_ledger"]["neuromuscular_function"]["exposure_duration_time_units"] = None
        report = assess_organismal_function_empirical_input(document)
        self.assertIn("missing_exposure_duration", gate(report, NEUROMUSCULAR_DOMAIN)["blocking_codes"])
        document = measured_document()
        document["evidence_ledger"]["neuromuscular_function"]["follow_up_duration_time_units"] = 16
        report = assess_organismal_function_empirical_input(document)
        self.assertFalse(gate(report, NEUROMUSCULAR_DOMAIN)["gate_passed_for_research_evidence"])
        self.assertIn("final_horizon_follow_up_mismatch", gate(report, NEUROMUSCULAR_DOMAIN)["blocking_codes"])
        self.assertIn("final_assessment_not_at_declared_follow_up", gate(report, NEUROMUSCULAR_DOMAIN)["blocking_codes"])
        self.assertTrue(gate(report, CARDIOPULMONARY_DOMAIN)["gate_passed_for_research_evidence"])
        self.assertIn("durability_assessment_before_washout_boundary", gate(report, DURABILITY_DOMAIN)["blocking_codes"])
        document = measured_document()
        document["evidence_ledger"]["neuromuscular_function"]["follow_up_duration_time_units"] = None
        report = assess_organismal_function_empirical_input(document)
        self.assertIn("missing_follow_up_duration", gate(report, NEUROMUSCULAR_DOMAIN)["blocking_codes"])
        document = measured_document()
        target = find_observation(document, NEUROMUSCULAR_DOMAIN, "TEST-U-T-A", "TEST-arm-treated", "final_functional", 15)
        document["observations"].remove(target)
        document["observations"].append({**copy.deepcopy(target), "observation_id": target["observation_id"] + "-early", "time": 10, "phase": "final"})
        report = assess_organismal_function_empirical_input(document)
        current = gate(report, NEUROMUSCULAR_DOMAIN)
        self.assertFalse(current["gate_passed_for_research_evidence"])
        self.assertIn("missing_or_nonmeasured_required_assessment", current["blocking_codes"])
        self.assertTrue(any(item["reason"] == "missing_required_assessment" and item["time"] == 15.0 for item in report["domain_summaries"][NEUROMUSCULAR_DOMAIN]["gaps"]))
        document = measured_document()
        target = find_observation(document, NEUROMUSCULAR_DOMAIN, "TEST-U-T-A", "TEST-arm-treated", "final_functional", 15)
        target["time"] = 16
        report = assess_organismal_function_empirical_input(document)
        self.assertIn("observation_after_declared_follow_up", gate(report, NEUROMUSCULAR_DOMAIN)["blocking_codes"])
        document = measured_document()
        target = find_observation(document, NEUROMUSCULAR_DOMAIN, "TEST-U-T-A", "TEST-arm-treated", "final_functional", 15)
        target["phase"] = "withdrawal"
        with self.assertRaisesRegex(ValueError, "phase"):
            assess_organismal_function_empirical_input(document)
        document = measured_document()
        target = find_observation(document, NEUROMUSCULAR_DOMAIN, "TEST-U-T-A", "TEST-arm-treated", "baseline_functional", 0)
        target["time"] = 1
        with self.assertRaisesRegex(ValueError, "time"):
            assess_organismal_function_empirical_input(document)
        document = measured_document()
        schedule = document["evidence_ledger"]["neuromuscular_function"]["schedule"]
        schedule["required_assessments"].append({"time": 0, "measurement_kind": "baseline_functional"})
        with self.assertRaisesRegex(ValueError, "duplicate"):
            assess_organismal_function_empirical_input(document)

    def test_durability_repeated_horizon_washout_and_control_requirements(self):
        document = measured_document()
        schedule = document["evidence_ledger"]["post_withdrawal_durability"]["schedule"]
        schedule["required_assessments"] = [{"time": 30, "measurement_kind": "post_withdrawal_functional"}]
        report = assess_organismal_function_empirical_input(document)
        self.assertIn("fewer_than_two_required_durability_times", gate(report, DURABILITY_DOMAIN)["blocking_codes"])
        document = measured_document()
        target = find_observation(document, DURABILITY_DOMAIN, "TEST-U-T-A", "TEST-arm-treated", "post_withdrawal_functional", 20)
        target["time"] = 19
        report = assess_organismal_function_empirical_input(document)
        self.assertIn("observation_before_washout_boundary", gate(report, DURABILITY_DOMAIN)["blocking_codes"])
        self.assertIn("missing_or_nonmeasured_required_assessment", gate(report, DURABILITY_DOMAIN)["blocking_codes"])
        document = measured_document()
        target = find_observation(document, DURABILITY_DOMAIN, "TEST-U-T-A", "TEST-arm-treated", "post_withdrawal_functional", 30)
        target["time"] = 31
        report = assess_organismal_function_empirical_input(document)
        self.assertIn("observation_after_declared_follow_up", gate(report, DURABILITY_DOMAIN)["blocking_codes"])
        self.assertIn("missing_or_nonmeasured_required_assessment", gate(report, DURABILITY_DOMAIN)["blocking_codes"])
        document = measured_document()
        target = find_observation(document, DURABILITY_DOMAIN, "TEST-U-T-A", "TEST-arm-treated", "post_withdrawal_functional", 30)
        document["observations"].remove(target)
        report = assess_organismal_function_empirical_input(document)
        current = gate(report, DURABILITY_DOMAIN)
        self.assertIn("durability_horizon_not_covered", current["blocking_codes"])
        self.assertIn("missing_or_nonmeasured_required_assessment", current["blocking_codes"])
        document = measured_document()
        schedule = document["evidence_ledger"]["post_withdrawal_durability"]["schedule"]
        schedule["required_assessments"] = [
            {"time": 20, "measurement_kind": "post_withdrawal_functional"},
            {"time": 30, "measurement_kind": "post_withdrawal_functional"},
        ]
        # Leave only the time-30 direct measurement for one endpoint/completer row.
        endpoint_id = "TEST-ep-neuromuscular"
        for time in (20, 25, 30):
            obs = next(
                item for item in document["observations"]
                if item["domain"] == DURABILITY_DOMAIN
                and item["unit_id"] == "TEST-U-T-A"
                and item["arm_id"] == "TEST-arm-treated"
                and item["endpoint_id"] == endpoint_id
                and item["time"] == time
            )
            if time in (20, 25):
                document["observations"].remove(obs)
        report = assess_organismal_function_empirical_input(document)
        current = gate(report, DURABILITY_DOMAIN)
        self.assertIn("fewer_than_two_post_withdrawal_measurements_per_completer", current["blocking_codes"])
        self.assertIn("missing_or_nonmeasured_required_assessment", current["blocking_codes"])
        document = measured_document()
        document["evidence_ledger"]["post_withdrawal_durability"]["required_endpoint_ids"] = [
            item for item in document["evidence_ledger"]["post_withdrawal_durability"]["required_endpoint_ids"]
            if item != "TEST-ep-neuromuscular"
        ]
        report = assess_organismal_function_empirical_input(document)
        self.assertIn("durability_endpoint_set_mismatch", gate(report, DURABILITY_DOMAIN)["blocking_codes"])
        document = measured_document()
        document["evidence_ledger"]["post_withdrawal_durability"]["washout_duration_time_units"] = 6
        report = assess_organismal_function_empirical_input(document)
        self.assertIn("durability_assessment_before_washout_boundary", gate(report, DURABILITY_DOMAIN)["blocking_codes"])
        document = measured_document()
        document["evidence_ledger"]["post_withdrawal_durability"]["washout_duration_time_units"] = 0
        report = assess_organismal_function_empirical_input(document)
        self.assertIn("missing_positive_washout", gate(report, DURABILITY_DOMAIN)["blocking_codes"])
        document = measured_document()
        document["evidence_ledger"]["post_withdrawal_durability"]["washout_declared"] = False
        report = assess_organismal_function_empirical_input(document)
        self.assertIn("washout_not_declared", gate(report, DURABILITY_DOMAIN)["blocking_codes"])
        document = measured_document()
        document["evidence_ledger"]["post_withdrawal_durability"]["rebound_definition"]["prespecified"] = False
        report = assess_organismal_function_empirical_input(document)
        self.assertIn("rebound_definition_not_prespecified", gate(report, DURABILITY_DOMAIN)["blocking_codes"])
        document = measured_document()
        document["evidence_ledger"]["post_withdrawal_durability"]["follow_up_duration_time_units"] = 25
        report = assess_organismal_function_empirical_input(document)
        self.assertIn("required_horizon_exceeds_follow_up", gate(report, DURABILITY_DOMAIN)["blocking_codes"])
        document = measured_document()
        document["evidence_ledger"]["post_withdrawal_durability"]["control_applicability"]["mock_withdrawal"]["applicable"] = True
        report = assess_organismal_function_empirical_input(document)
        self.assertIn("applicable_durability_control_missing_arm", gate(report, DURABILITY_DOMAIN)["blocking_codes"])
        self.assertTrue(gate(report, NEUROMUSCULAR_DOMAIN)["gate_passed_for_research_evidence"])
        document = measured_document()
        document["evidence_ledger"]["post_withdrawal_durability"]["schedule"]["required_assessments"][0]["measurement_kind"] = "final_functional"
        with self.assertRaisesRegex(ValueError, "unsupported"):
            assess_organismal_function_empirical_input(document)

    def test_durability_outcomes_and_terminal_disposition_consistency(self):
        for field in ("nonresponse", "rebound"):
            document = measured_document()
            document["evidence_ledger"]["post_withdrawal_durability"]["units"][0][field] = True
            report = assess_organismal_function_empirical_input(document)
            self.assertTrue(gate(report, DURABILITY_DOMAIN)["gate_passed_for_research_evidence"])
            self.assertEqual(report["domain_summaries"][DURABILITY_DOMAIN][f"{field}_count"], 1)
        for mutation, expected in (
            ({"nonresponse": True, "rebound": True}, "contradictory_durability_outcomes"),
            ({"nonresponse": True, "loss_of_function": True}, "contradictory_durability_outcomes"),
            ({"rebound": True, "loss_of_function": True}, "contradictory_durability_outcomes"),
            ({"outcomes_inapplicable": True}, "durability_outcome_disposition_mismatch"),
            ({"nonresponse": None}, "unknown_durability_outcomes"),
        ):
            document = measured_document()
            document["evidence_ledger"]["post_withdrawal_durability"]["units"][0].update(mutation)
            with self.subTest(mutation=mutation):
                current = gate(assess_organismal_function_empirical_input(document), DURABILITY_DOMAIN)
                self.assertFalse(current["gate_passed_for_research_evidence"])
                self.assertIn(expected, current["blocking_codes"])
        document = paired_document("terminal")
        row = next(
            item for item in document["evidence_ledger"]["post_withdrawal_durability"]["units"]
            if item["unit_id"] == "TEST-U-P-C" and item["arm_id"] == "TEST-arm-treated"
        )
        row["outcomes_inapplicable"] = False
        report = assess_organismal_function_empirical_input(document)
        self.assertIn("durability_outcome_disposition_mismatch", gate(report, DURABILITY_DOMAIN)["blocking_codes"])
        document = paired_document("terminal")
        row = next(
            item for item in document["evidence_ledger"]["post_withdrawal_durability"]["units"]
            if item["unit_id"] == "TEST-U-P-C" and item["arm_id"] == "TEST-arm-treated"
        )
        row["rebound"] = False
        report = assess_organismal_function_empirical_input(document)
        self.assertIn("terminal_durability_outcomes_not_null", gate(report, DURABILITY_DOMAIN)["blocking_codes"])
        document = paired_document("terminal")
        endpoint = next(item for item in document["endpoints"] if item["domain"] == NEUROMUSCULAR_DOMAIN)
        document["observations"].append({
            "observation_id": "TEST-PAIR-DUR-TERMINAL-EXTRA",
            "domain": DURABILITY_DOMAIN,
            "endpoint_id": endpoint["endpoint_id"],
            "assay_id": next(item for item in document["assays"] if item["domain"] == NEUROMUSCULAR_DOMAIN)["assay_id"],
            "unit_id": "TEST-U-P-C",
            "arm_id": "TEST-arm-treated",
            "phase": "post_withdrawal",
            "measurement_kind": "post_withdrawal_functional",
            "time": 20,
            "status": "measured",
            "provenance": provenance(),
            "direct_empirical": True,
            "direct_measurement": True,
            "native_value": 13.0,
            "native_unit": "TEST-native-functional-unit",
            "batch_ids": ["TEST-batch-assessment", "TEST-batch-husbandry"],
        })
        report = assess_organismal_function_empirical_input(document)
        self.assertIn("terminal_unit_has_durability_measurement", gate(report, DURABILITY_DOMAIN)["blocking_codes"])
        document = measured_document()
        document["evidence_ledger"]["post_withdrawal_durability"]["units"][0].update(attrited=True, excluded=True)
        report = assess_organismal_function_empirical_input(document)
        self.assertIn("terminal_category_overlap", gate(report, DURABILITY_DOMAIN)["blocking_codes"])
        document = measured_document()
        document["evidence_ledger"]["post_withdrawal_durability"]["units"][0]["attrited"] = None
        report = assess_organismal_function_empirical_input(document)
        self.assertIn("unknown_disposition", gate(report, DURABILITY_DOMAIN)["blocking_codes"])


    def test_adverse_itt_multi_organ_pathology_cause_and_unknown_blockers(self):
        report = assess_organismal_function_empirical_input(measured_document())
        self.assertTrue(gate(report, ADVERSE_DOMAIN)["gate_passed_for_research_evidence"])
        document = measured_document()
        document["evidence_ledger"]["adverse_outcomes"]["units"] = [
            item for item in document["evidence_ledger"]["adverse_outcomes"]["units"]
            if not (item["unit_id"] == "TEST-U-C-B" and item["arm_id"] == "TEST-arm-comparator")
        ]
        report = assess_organismal_function_empirical_input(document)
        current = gate(report, ADVERSE_DOMAIN)
        self.assertFalse(current["gate_passed_for_research_evidence"])
        self.assertIn("itt_allocation_mismatch", current["blocking_codes"])
        self.assertEqual(
            report["domain_summaries"][ADVERSE_DOMAIN]["itt_accounting"]["missing_itt_unit_arm_rows"],
            [{"unit_id": "TEST-U-C-B", "arm_id": "TEST-arm-comparator"}],
        )
        for field, expected in (
            ("enrolled", "adverse_unit_not_enrolled"),
            ("surviving", "inconsistent_terminal_disposition"),
            ("early_death", "inconsistent_terminal_disposition"),
            ("excluded", "inconsistent_terminal_disposition"),
            ("terminal_disposition", "unknown_terminal_disposition"),
            ("necropsied", "unit_not_necropsied"),
        ):
            document = measured_document()
            row = document["evidence_ledger"]["adverse_outcomes"]["units"][0]
            if field == "terminal_disposition":
                row[field] = None
            elif field == "enrolled":
                row[field] = False
            elif field in ("surviving", "early_death", "excluded"):
                row[field] = not row[field]
            else:
                row[field] = False
            with self.subTest(field=field):
                current = gate(assess_organismal_function_empirical_input(document), ADVERSE_DOMAIN)
                self.assertFalse(current["gate_passed_for_research_evidence"])
                self.assertIn(expected, current["blocking_codes"])
        document = measured_document()
        row = document["evidence_ledger"]["adverse_outcomes"]["units"][0]
        row["dosed"] = None
        report = assess_organismal_function_empirical_input(document)
        self.assertIn("unknown_adverse_itt_status", gate(report, ADVERSE_DOMAIN)["blocking_codes"])
        self.assertEqual(report["domain_summaries"][ADVERSE_DOMAIN]["itt_accounting"]["unknown_status_counts"]["dosed"], 1)
        document = measured_document()
        row = document["evidence_ledger"]["adverse_outcomes"]["units"][0]
        row["necropsied"] = False
        row["pathology"]["status"] = "not_assessed"
        row["pathology"]["organ_assessments"] = [
            {"organ_id": organ["organ_id"], "status": "not_assessed", "finding": None}
            for organ in document["pathology_organs"]
        ]
        for outcome in row["outcomes"]:
            outcome["present"] = None
        report = assess_organismal_function_empirical_input(document)
        current = gate(report, ADVERSE_DOMAIN)
        self.assertIn("pathology_not_measured", current["blocking_codes"])
        self.assertIn("unit_not_necropsied", current["blocking_codes"])
        self.assertIn("nonmeasured_organ_pathology", current["blocking_codes"])
        self.assertIn("unknown_adverse_outcome", current["blocking_codes"])
        document = measured_document()
        row = document["evidence_ledger"]["adverse_outcomes"]["units"][0]
        row["pathology"]["blinded"] = False
        report = assess_organismal_function_empirical_input(document)
        self.assertIn("pathology_not_blinded_or_site_specific", gate(report, ADVERSE_DOMAIN)["blocking_codes"])
        document = measured_document()
        row = document["evidence_ledger"]["adverse_outcomes"]["units"][0]
        row["pathology"]["site_specific"] = False
        report = assess_organismal_function_empirical_input(document)
        self.assertIn("pathology_not_blinded_or_site_specific", gate(report, ADVERSE_DOMAIN)["blocking_codes"])
        document = measured_document()
        row = document["evidence_ledger"]["adverse_outcomes"]["units"][0]
        row["pathology"]["organ_assessments"] = row["pathology"]["organ_assessments"][:1]
        report = assess_organismal_function_empirical_input(document)
        current = gate(report, ADVERSE_DOMAIN)
        self.assertIn("multi_organ_pathology_incomplete", current["blocking_codes"])
        document = measured_document()
        document["pathology_organs"].append({
            "organ_id": "TEST-organ-extra-liver",
            "organ_kind": "liver",
            "description": "TEST-ONLY duplicate canonical liver organ.",
        })
        report = assess_organismal_function_empirical_input(document)
        current = gate(report, ADVERSE_DOMAIN)
        self.assertIn("multi_organ_pathology_incomplete", current["blocking_codes"])
        self.assertIn("duplicate_pathology_organ_kinds", current["blocking_codes"])
        document = measured_document()
        document["pathology_organs"] = document["pathology_organs"][:1]
        retained_organ_id = document["pathology_organs"][0]["organ_id"]
        for row in document["evidence_ledger"]["adverse_outcomes"]["units"]:
            row["pathology"]["organ_assessments"] = [
                item for item in row["pathology"]["organ_assessments"] if item["organ_id"] == retained_organ_id
            ]
        report = assess_organismal_function_empirical_input(document)
        current = gate(report, ADVERSE_DOMAIN)
        self.assertIn("missing_pathology_organ_kinds", current["blocking_codes"])
        self.assertEqual(
            set(report["domain_summaries"][ADVERSE_DOMAIN]["missing_pathology_organ_kinds"]),
            set(empirical.REQUIRED_PATHOLOGY_ORGAN_KINDS) - {document["pathology_organs"][0]["organ_kind"]},
        )
        document = measured_document()
        row = document["evidence_ledger"]["adverse_outcomes"]["units"][0]
        row["pathology"]["organ_assessments"][0].update(status="not_assessed", finding=None)
        report = assess_organismal_function_empirical_input(document)
        self.assertIn("nonmeasured_organ_pathology", gate(report, ADVERSE_DOMAIN)["blocking_codes"])
        document = measured_document()
        row = document["evidence_ledger"]["adverse_outcomes"]["units"][0]
        row["cause_assessment"]["status"] = "not_assessed"
        report = assess_organismal_function_empirical_input(document)
        self.assertIn("cause_assessment_not_adjudicated", gate(report, ADVERSE_DOMAIN)["blocking_codes"])
        document = measured_document()
        row = document["evidence_ledger"]["adverse_outcomes"]["units"][0]
        row["cause_assessment"]["provenance"] = provenance("synthetic")
        report = assess_organismal_function_empirical_input(document)
        self.assertEqual(gate(report, ADVERSE_DOMAIN)["evidence_status"], "synthetic_only")
        self.assertIn("nonmeasured_adverse_row", gate(report, ADVERSE_DOMAIN)["blocking_codes"])
        document = measured_document()
        row = document["evidence_ledger"]["adverse_outcomes"]["units"][0]
        row["outcomes"] = [item for item in row["outcomes"] if item["outcome_id"] != "TEST-outcome-organ-toxicity"]
        report = assess_organismal_function_empirical_input(document)
        current = gate(report, ADVERSE_DOMAIN)
        self.assertIn("missing_required_outcome_assessment", current["blocking_codes"])
        self.assertEqual(
            report["domain_summaries"][ADVERSE_DOMAIN]["outcome_counts"]["TEST-outcome-organ-toxicity"]["missing"], 1
        )
        document = measured_document()
        row = document["evidence_ledger"]["adverse_outcomes"]["units"][0]
        row["outcomes"][0]["present"] = None
        report = assess_organismal_function_empirical_input(document)
        current = gate(report, ADVERSE_DOMAIN)
        self.assertIn("unknown_adverse_outcome", current["blocking_codes"])
        self.assertIn("unknown_adverse_outcome", {gap["reason"] for gap in report["domain_summaries"][ADVERSE_DOMAIN]["gaps"]})
        document = measured_document()
        document["evidence_ledger"]["adverse_outcomes"]["required_outcome_ids"].remove("TEST-outcome-mortality")
        report = assess_organismal_function_empirical_input(document)
        self.assertIn("missing_core_adverse_outcome_kind", gate(report, ADVERSE_DOMAIN)["blocking_codes"])
        document = measured_document()
        comparator = next(item for item in document["arms"] if item["arm_id"] == "TEST-arm-comparator")
        comparator["comparator_kind"] = "hazard_control"
        comparator["control_class"] = "positive_hazard_reference"
        report = assess_organismal_function_empirical_input(document)
        self.assertFalse(gate(report, ADVERSE_DOMAIN)["gate_passed_for_research_evidence"])
        self.assertIn("missing_age_matched_negative_comparator", gate(report, ADVERSE_DOMAIN)["blocking_codes"])
        self.assertFalse(gate(report, DURABILITY_DOMAIN)["gate_passed_for_research_evidence"])
        self.assertIn("missing_age_matched_negative_comparator", gate(report, DURABILITY_DOMAIN)["blocking_codes"])
        for mutate in (
            lambda doc: doc["evidence_ledger"]["adverse_outcomes"]["units"][0]["pathology"]["organ_assessments"].append(
                copy.deepcopy(doc["evidence_ledger"]["adverse_outcomes"]["units"][0]["pathology"]["organ_assessments"][0])
            ),
            lambda doc: doc["evidence_ledger"]["adverse_outcomes"]["units"][0]["pathology"]["organ_assessments"][0].update(
                organ_id="missing-organ", status="measured", finding="TEST-ONLY unknown organ."
            ),
            lambda doc: doc["evidence_ledger"]["adverse_outcomes"]["units"][0]["pathology"]["organ_assessments"][0].update(finding=None),
            lambda doc: doc["evidence_ledger"]["adverse_outcomes"]["units"][0]["outcomes"].append(
                {"outcome_id": "TEST-outcome-mortality", "present": False}
            ),
            lambda doc: doc["evidence_ledger"]["adverse_outcomes"]["units"][0]["outcomes"].append(
                {"outcome_id": "missing-outcome", "present": None}
            ),
            lambda doc: doc["evidence_ledger"]["adverse_outcomes"]["units"][0].update(terminal_disposition="bogus"),
        ):
            document = measured_document()
            mutate(document)
            with self.assertRaises(ValueError):
                assess_organismal_function_empirical_input(document)

    def test_parallel_paired_comparator_substitution_and_batch_confounding(self):
        document = measured_document()
        document["evidence_ledger"]["neuromuscular_function"]["design"]["mode"] = "paired_within_unit"
        report = assess_organismal_function_empirical_input(document)
        self.assertIn("paired_within_unit_allocation_mismatch", gate(report, NEUROMUSCULAR_DOMAIN)["blocking_codes"])
        document = measured_document()
        document["evidence_ledger"]["neuromuscular_function"]["comparator_arm_ids"] = []
        report = assess_organismal_function_empirical_input(document)
        self.assertIn("missing_structured_arms", gate(report, NEUROMUSCULAR_DOMAIN)["blocking_codes"])
        document = measured_document()
        document["observations"] = [
            item for item in document["observations"]
            if not (item["domain"] == NEUROMUSCULAR_DOMAIN and item["arm_id"] == "TEST-arm-comparator")
        ]
        report = assess_organismal_function_empirical_input(document)
        self.assertFalse(gate(report, NEUROMUSCULAR_DOMAIN)["gate_passed_for_research_evidence"])
        self.assertIn("missing_or_nonmeasured_required_assessment", gate(report, NEUROMUSCULAR_DOMAIN)["blocking_codes"])
        document = measured_document()
        comparator = next(item for item in document["arms"] if item["arm_id"] == "TEST-arm-comparator")
        comparator["role"] = "treated"
        with self.assertRaisesRegex(ValueError, "comparator_kind|invalid comparator arm"):
            assess_organismal_function_empirical_input(document)
        document = measured_document()
        comparator = next(item for item in document["arms"] if item["arm_id"] == "TEST-arm-comparator")
        comparator["comparator_kind"] = "bogus"
        with self.assertRaisesRegex(ValueError, "comparator_kind"):
            assess_organismal_function_empirical_input(document)
        document = measured_document()
        document["evidence_ledger"]["neuromuscular_function"]["comparator_arm_ids"] = ["TEST-arm-treated"]
        with self.assertRaisesRegex(ValueError, "invalid comparator arm"):
            assess_organismal_function_empirical_input(document)
        document = measured_document()
        document["batches"].extend([
            {"batch_id": "TEST-batch-treated-only", "role": "assessment_batch", "description": "TEST-ONLY treated-only batch."},
            {"batch_id": "TEST-batch-comparator-only", "role": "assessment_batch", "description": "TEST-ONLY comparator-only batch."},
        ])
        for observation in document["observations"]:
            if observation["domain"] == NEUROMUSCULAR_DOMAIN:
                replacement = "TEST-batch-treated-only" if observation["arm_id"] == "TEST-arm-treated" else "TEST-batch-comparator-only"
                observation["batch_ids"] = [replacement, "TEST-batch-husbandry"]
        report = assess_organismal_function_empirical_input(document)
        current = gate(report, NEUROMUSCULAR_DOMAIN)
        self.assertFalse(current["gate_passed_for_research_evidence"])
        self.assertIn("perfect_batch_confounding", current["blocking_codes"])
        self.assertIn("perfectly confounded assessment_batch", json.dumps(current["blocking_reasons"]))
        document = measured_document()
        target = find_observation(document, NEUROMUSCULAR_DOMAIN, "TEST-U-T-A", "TEST-arm-treated", "baseline_functional", 0)
        target["batch_ids"] = ["TEST-batch-husbandry"]
        report = assess_organismal_function_empirical_input(document)
        self.assertIn("missing_assessment_batch", gate(report, NEUROMUSCULAR_DOMAIN)["blocking_codes"])

    def test_native_unit_mismatch_conflicting_repeats_and_unknown_status_validation(self):
        document = measured_document()
        target = find_observation(document, NEUROMUSCULAR_DOMAIN, "TEST-U-T-A", "TEST-arm-treated", "final_functional", 15)
        target["native_unit"] = "TEST-other-native-unit"
        report = assess_organismal_function_empirical_input(document)
        self.assertIn("native_unit_mismatch", gate(report, NEUROMUSCULAR_DOMAIN)["blocking_codes"])
        document = measured_document()
        baseline = find_observation(document, NEUROMUSCULAR_DOMAIN, "TEST-U-T-A", "TEST-arm-treated", "baseline_functional", 0)
        conflict = copy.deepcopy(baseline)
        conflict["observation_id"] += "-conflict"
        conflict["native_value"] = 99.0
        document["observations"].append(conflict)
        report = assess_organismal_function_empirical_input(document)
        self.assertIn("contradictory_repeated_required_assessment", gate(report, NEUROMUSCULAR_DOMAIN)["blocking_codes"])
        document = measured_document()
        duplicate = copy.deepcopy(baseline)
        duplicate["observation_id"] += "-same-value"
        document["observations"].append(duplicate)
        report = assess_organismal_function_empirical_input(document)
        self.assertTrue(gate(report, NEUROMUSCULAR_DOMAIN)["gate_passed_for_research_evidence"])
        mutations = (
            lambda doc: doc["evidence_ledger"]["neuromuscular_function"].update(status="almost_measured"),
            lambda doc: doc["evidence_ledger"]["neuromuscular_function"].update(effect_direction="sideways"),
            lambda doc: doc["evidence_ledger"]["neuromuscular_function"].pop("research_relevance_threshold"),
            lambda doc: doc["observations"][0].update(domain=ADVERSE_DOMAIN),
            lambda doc: doc["observations"][0].update(endpoint_id="TEST-ep-cardiopulmonary"),
            lambda doc: doc["observations"][0].update(unit_id="TEST-U-C-A"),
            lambda doc: doc["observations"][0].update(batch_ids=["missing-batch"]),
            lambda doc: doc["observations"][0].update(measurement_kind="post_withdrawal_functional"),
            lambda doc: doc["observations"][0].update(status="not_assessed"),
            lambda doc: doc["observations"][0].update(phase="baseline", time=5),
            lambda doc: doc["observations"][0].update(native_unit=""),
            lambda doc: doc["observations"].append(copy.deepcopy(doc["observations"][0])),
            lambda doc: doc["arms"][0]["unit_ids"].append("TEST-U-T-A"),
            lambda doc: doc["arms"][0]["unit_ids"].remove("TEST-U-T-B"),
            lambda doc: doc["evidence_ledger"]["neuromuscular_function"].update(required_endpoint_ids=["TEST-ep-cardiopulmonary"]),
            lambda doc: doc["evidence_ledger"]["adverse_outcomes"].update(required_outcome_ids=["missing-outcome"]),
            lambda doc: doc["independent_units"].append(copy.deepcopy(doc["independent_units"][0])),
            lambda doc: doc["endpoints"][0].update(role="unknown_role"),
            lambda doc: doc["assays"][0].update(kind="unknown_assay_kind"),
        )
        for mutation in mutations:
            document = measured_document()
            mutation(document)
            with self.assertRaises(ValueError):
                assess_organismal_function_empirical_input(document)
        document = measured_document()
        document["observations"][0]["native_value"] = 1.0
        document["observations"][0]["status"] = "not_assessed"
        with self.assertRaisesRegex(ValueError, "null unless status is measured"):
            assess_organismal_function_empirical_input(document)
        document = measured_document()
        document["evidence_ledger"]["neuromuscular_function"]["effect_direction"] = "sideways"
        with self.assertRaisesRegex(ValueError, "higher_is_better"):
            assess_organismal_function_empirical_input(document)
        for threshold in (0, -1):
            document = measured_document()
            document["evidence_ledger"]["neuromuscular_function"]["research_relevance_threshold"] = threshold
            with self.assertRaisesRegex(ValueError, "positive"):
                assess_organismal_function_empirical_input(document)

    def test_effect_direction_threshold_declaration_and_no_clinical_promotion(self):
        document = measured_document()
        document["evidence_ledger"]["neuromuscular_function"]["research_relevance_threshold"] = None
        report = assess_organismal_function_empirical_input(document)
        summary = report["domain_summaries"][NEUROMUSCULAR_DOMAIN]
        self.assertEqual(summary["threshold_counts"], {"declared": 0, "not_declared": 4, "met": 0, "not_met": 0})
        self.assertTrue(all(item["threshold_met"] is None for item in summary["observed_outcomes"]))
        self.assertTrue(gate(report, NEUROMUSCULAR_DOMAIN)["gate_passed_for_research_evidence"])
        self.assertTrue(all(value is False for value in report["readiness"].values()))
        document = measured_document()
        document["evidence_ledger"]["neuromuscular_function"]["effect_direction"] = "lower_is_better"
        report = assess_organismal_function_empirical_input(document)
        summary = report["domain_summaries"][NEUROMUSCULAR_DOMAIN]
        self.assertEqual(summary["observed_direction_counts"], {"improved": 0, "worsened": 2, "unchanged": 2, "unknown": 0})
        self.assertEqual(summary["threshold_counts"]["met"], 0)
        self.assertEqual(summary["threshold_counts"]["not_met"], 4)
        self.assertTrue(gate(report, NEUROMUSCULAR_DOMAIN)["gate_passed_for_research_evidence"])
        self.assertFalse(report["readiness"]["clinical_ready"])

    def test_key_and_array_reordering_and_forged_native_report_rejection(self):
        first = encode_organismal_function_empirical(assess_organismal_function_empirical_input(measured_document()))
        variant = recursive_reorder(measured_document())
        second = encode_organismal_function_empirical(assess_organismal_function_empirical_input(variant))
        self.assertEqual(first, second)
        self.assertTrue(first.endswith(b"\n"))
        self.assertNotIn(b"NaN", first)
        self.assertNotIn(b"Infinity", first)
        demo = load_organismal_function_empirical_input(EXAMPLE_PATH)
        self.assertEqual(
            encode_organismal_function_empirical(assess_organismal_function_empirical_input(demo)),
            encode_organismal_function_empirical(assess_organismal_function_empirical_input(recursive_reorder(demo))),
        )
        base = assess_organismal_function_empirical_input(measured_document())
        for mutation in (
            lambda report: report["evidence_gates"][NEUROMUSCULAR_DOMAIN].update(evidence_status="synthetic_only"),
            lambda report: report["evidence_gates"][NEUROMUSCULAR_DOMAIN].update(gate_passed_for_research_evidence=False),
            lambda report: report["evidence_gates"][NEUROMUSCULAR_DOMAIN].update(gate_passed_for_research_evidence=1),
            lambda report: report["domain_summaries"][NEUROMUSCULAR_DOMAIN].update(independent_unit_count=99),
            lambda report: report["readiness"].update(clinical_ready=True),
            lambda report: report["observations"][0].update(direct_empirical=False),
            lambda report: report["observation_assessments"][0].update(empirical_status="synthetic_declared"),
            lambda report: report["dataset_provenance"].update(record_kind="synthetic"),
            lambda report: report["evidence_ledger"]["adverse_outcomes"]["units"][0].update(terminal_disposition="excluded"),
            lambda report: report["research_completeness"].update(maximum_positive_claim="clinical_ready"),
        ):
            forged = copy.deepcopy(base)
            mutation(forged)
            with self.assertRaisesRegex(ValueError, "inconsistent|native identities"):
                empirical._validate_emitted_report(forged)
        forged = copy.deepcopy(base)
        forged["observations"][0]["endpoint_id"] = []
        with self.assertRaises(ValueError):
            empirical._validate_emitted_report(forged)

    def test_strict_loader_resource_caps_graph_budget_and_gap_truncation(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "input.json"
            for raw in (
                b'{"schema_id":1,"schema_id":2}',
                b'{"x":NaN}',
                b'{"x":Infinity}',
                b'{"x":1e9999}',
                b"\xff{}",
                b"[" * 10000 + b"]" * 10000,
                b"[]",
            ):
                path.write_bytes(raw)
                with self.subTest(raw=raw[:30]), self.assertRaises(ValueError):
                    load_organismal_function_empirical_input(path)
            path.write_bytes(b" " * 100)
            with mock.patch.object(empirical, "MAX_INPUT_BYTES", 10), self.assertRaisesRegex(ValueError, "exceeds 10 bytes"):
                load_organismal_function_empirical_input(path)
        for constant, limit in (
            ("MAX_UNITS", 1),
            ("MAX_ARMS", 1),
            ("MAX_ENDPOINTS", 1),
            ("MAX_ASSAYS", 1),
            ("MAX_BATCHES", 1),
            ("MAX_QC_RECORDS", 1),
            ("MAX_OBSERVATIONS", 1),
            ("MAX_OBSERVATIONS_PER_UNIT", 1),
            ("MAX_ADVERSE_OUTCOME_DEFINITIONS", 1),
            ("MAX_PATHOLOGY_ORGANS", 1),
            ("MAX_LEDGER_UNITS", 1),
            ("MAX_SCHEDULE_ASSESSMENTS", 1),
        ):
            with self.subTest(constant=constant), mock.patch.object(empirical, constant, limit), self.assertRaises(ValueError):
                assess_organismal_function_empirical_input(measured_document())
        document = measured_document()
        document["observations"][0]["time"] = 10 ** 400
        with self.assertRaisesRegex(ValueError, "finite"):
            assess_organismal_function_empirical_input(document)
        with mock.patch.object(empirical, "MAX_REQUIRED_COMBINATIONS_PER_DOMAIN", 1):
            with self.assertRaisesRegex(ValueError, "pre-materialization budget"):
                assess_organismal_function_empirical_input(measured_document())
        with mock.patch.object(empirical, "MAX_REQUIRED_COMBINATIONS_TOTAL", 1):
            with self.assertRaisesRegex(ValueError, "pre-materialization budget"):
                assess_organismal_function_empirical_input(measured_document())
        demo = load_organismal_function_empirical_input(EXAMPLE_PATH)
        with mock.patch.object(empirical, "MAX_BLOCKING_REASONS", 1):
            with self.assertRaisesRegex(ValueError, "blocking reasons exceed"):
                assess_organismal_function_empirical_input(demo)
        document = measured_document()
        document["observations"] = []
        with mock.patch.object(empirical, "MAX_GAPS_RETAINED", 3):
            report = assess_organismal_function_empirical_input(document)
        for domain in FUNCTIONAL_DOMAINS:
            summary = report["domain_summaries"][domain]
            self.assertTrue(summary["gaps_truncated"])
            self.assertEqual(len(summary["gaps"]), 3)
            self.assertGreater(summary["gap_count"], 3)
        with mock.patch.object(empirical, "MAX_OUTPUT_BYTES", 20), self.assertRaisesRegex(ValueError, "serialized bytes"):
            encode_organismal_function_empirical({"payload": "x" * 100})

    def test_cli_stdout_file_replay_no_clobber_malformed_and_help(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            dataset = root / "dataset.json"
            dataset.write_bytes(encoded(measured_document()))
            outputs = []
            for name in ("first.json", "second.json"):
                target = root / name
                with redirect_stdout(io.StringIO()) as stdout:
                    result = main(["assess-organismal-function-evidence", "--dataset", str(dataset), "--out", str(target)])
                self.assertEqual(result, 0)
                self.assertEqual(target.read_bytes(), stdout.getvalue().encode("utf-8"))
                outputs.append(target.read_bytes())
            self.assertEqual(outputs[0], outputs[1])
            self.assertEqual(json.loads(outputs[0])["schema_id"], SCHEMA_ID)
            original = (root / "first.json").read_bytes()
            with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught:
                main(["assess-organismal-function-evidence", "--dataset", str(dataset), "--out", str(root / "first.json")])
            self.assertEqual(caught.exception.code, 2)
            self.assertEqual(stdout.getvalue(), "")
            self.assertIn("append-only", stderr.getvalue())
            self.assertNotIn("Traceback", stderr.getvalue())
            self.assertEqual((root / "first.json").read_bytes(), original)
            racing = root / "racing.json"
            racing.write_bytes(b"preserve")
            with mock.patch("baseevidence.cli._write_exclusive", side_effect=FileExistsError("race")), redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                main(["assess-organismal-function-evidence", "--dataset", str(dataset), "--out", str(racing)])
            self.assertEqual(racing.read_bytes(), b"preserve")
            malformed = root / "malformed.json"
            malformed.write_bytes(b'{"x":NaN}')
            absent = root / "absent" / "report.json"
            with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught:
                main(["assess-organismal-function-evidence", "--dataset", str(malformed), "--out", str(absent)])
            self.assertEqual(caught.exception.code, 2)
            self.assertEqual(stdout.getvalue(), "")
            self.assertNotIn("Traceback", stderr.getvalue())
            self.assertFalse(absent.exists())
            huge = measured_document()
            huge["observations"][0]["time"] = 10 ** 400
            huge_dataset = root / "huge.json"
            huge_dataset.write_bytes(encoded(huge))
            huge_output = root / "huge-output" / "report.json"
            with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught:
                main(["assess-organismal-function-evidence", "--dataset", str(huge_dataset), "--out", str(huge_output)])
            self.assertEqual(caught.exception.code, 2)
            self.assertEqual(stdout.getvalue(), "")
            self.assertNotIn("Traceback", stderr.getvalue())
            self.assertFalse(huge_output.exists())
            malformed_ids = measured_document()
            malformed_ids["observations"][0]["endpoint_id"] = []
            ids_dataset = root / "ids.json"
            ids_dataset.write_bytes(encoded(malformed_ids))
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                main(["assess-organismal-function-evidence", "--dataset", str(ids_dataset), "--out", str(root / "ids-report.json")])
            self.assertFalse((root / "ids-report.json").exists())
        with redirect_stdout(io.StringIO()) as help_stdout, self.assertRaises(SystemExit) as help_exit:
            main(["assess-organismal-function-evidence", "--help"])
        self.assertEqual(help_exit.exception.code, 0)
        self.assertIn("--dataset", help_stdout.getvalue())
        demo_report = encode_organismal_function_empirical(
            assess_organismal_function_empirical_input(load_organismal_function_empirical_input(EXAMPLE_PATH))
        )
        self.assertEqual(hashlib.sha256(demo_report).hexdigest(), DEMO_REPORT_SHA256)
        measured_report = encode_organismal_function_empirical(assess_organismal_function_empirical_input(measured_document()))
        self.assertEqual(hashlib.sha256(measured_report).hexdigest(), MEASURED_REPORT_SHA256)

    def test_emitted_report_mirrors_are_exact_and_source_revalidation_is_private(self):
        report = assess_organismal_function_empirical_input(measured_document())
        with mock.patch.object(empirical, "assess_organismal_function_empirical_input") as public:
            with mock.patch.object(empirical, "_build_report", wraps=empirical._build_report) as private:
                validated = empirical._validate_emitted_report(copy.deepcopy(report))
            private.assert_not_called()
        public.assert_not_called()
        self.assertEqual(validated, report)
        for key in ("observations", "evidence_ledger", "domain_summaries", "evidence_gates", "research_completeness"):
            self.assertIn(key, validated)
        forged_readiness = copy.deepcopy(report)
        forged_readiness["readiness"]["clinical_ready"] = True
        with self.assertRaisesRegex(ValueError, "inconsistent"):
            empirical._validate_emitted_report(forged_readiness)
        forged_summary = copy.deepcopy(report)
        forged_summary["input_summary"]["observation_count"] = 0
        with self.assertRaisesRegex(ValueError, "inconsistent"):
            empirical._validate_emitted_report(forged_summary)


    def test_durability_proxy_endpoint_roles_fail_closed(self):
        for role in ("muscle_mass", "histology", "cytokine_level", "exploratory_behavior"):
            document = measured_document()
            endpoint = next(item for item in document["endpoints"] if item["domain"] == NEUROMUSCULAR_DOMAIN)
            endpoint["role"] = role
            with self.subTest(role=role):
                report = assess_organismal_function_empirical_input(document)
                durability_gate = gate(report, DURABILITY_DOMAIN)
                self.assertFalse(durability_gate["gate_passed_for_research_evidence"])
                self.assertIn("proxy_or_incompatible_endpoint_role", durability_gate["blocking_codes"])
                self.assertFalse(gate(report, NEUROMUSCULAR_DOMAIN)["gate_passed_for_research_evidence"])
                self.assertTrue(gate(report, CARDIOPULMONARY_DOMAIN)["gate_passed_for_research_evidence"])
                self.assertEqual(report["domain_summaries"][DURABILITY_DOMAIN]["endpoint_roles"]["TEST-ep-neuromuscular"], role)

    def test_adverse_valid_terminal_categories_itt_conservation_and_mortality_reconciliation(self):
        document = measured_document()
        document["evidence_ledger"]["adverse_outcomes"]["units"][0]["terminal_disposition"] = "attrited"
        with self.assertRaisesRegex(ValueError, "terminal_disposition"):
            assess_organismal_function_empirical_input(document)

        document = measured_document()
        row = document["evidence_ledger"]["adverse_outcomes"]["units"][0]
        row.update(surviving=False, early_death=True, excluded=False, terminal_disposition="early_death")
        next(item for item in row["outcomes"] if item["outcome_id"] == "TEST-outcome-mortality")["present"] = True
        report = assess_organismal_function_empirical_input(document)
        self.assertTrue(gate(report, ADVERSE_DOMAIN)["gate_passed_for_research_evidence"], gate(report, ADVERSE_DOMAIN)["blocking_reasons"])
        summary = report["domain_summaries"][ADVERSE_DOMAIN]
        self.assertEqual(summary["itt_accounting"]["early_death_count"], 1)
        self.assertEqual(summary["itt_accounting"]["surviving_count"], 5)
        self.assertTrue(summary["itt_accounting"]["itt_disposition_conserved"])
        self.assertEqual(summary["outcome_counts"]["TEST-outcome-mortality"], {"present": 1, "absent": 5, "unknown": 0, "missing": 0})

        document = measured_document()
        row = document["evidence_ledger"]["adverse_outcomes"]["units"][0]
        row.update(surviving=False, early_death=False, excluded=True, terminal_disposition="excluded")
        report = assess_organismal_function_empirical_input(document)
        self.assertTrue(gate(report, ADVERSE_DOMAIN)["gate_passed_for_research_evidence"], gate(report, ADVERSE_DOMAIN)["blocking_reasons"])
        summary = report["domain_summaries"][ADVERSE_DOMAIN]
        self.assertEqual(summary["itt_accounting"]["excluded_count"], 1)
        self.assertEqual(summary["itt_accounting"]["surviving_count"], 5)
        self.assertEqual(summary["outcome_counts"]["TEST-outcome-mortality"], {"present": 0, "absent": 6, "unknown": 0, "missing": 0})

        document = measured_document()
        row = document["evidence_ledger"]["adverse_outcomes"]["units"][0]
        row.update(enrolled=False, dosed=True, surviving=True, early_death=False, excluded=False, terminal_disposition="surviving")
        report = assess_organismal_function_empirical_input(document)
        current = gate(report, ADVERSE_DOMAIN)
        self.assertIn("adverse_unit_not_enrolled", current["blocking_codes"])
        self.assertIn("adverse_itt_disposition_nonconservation", current["blocking_codes"])
        self.assertIn("adverse_dosed_without_enrollment", current["blocking_codes"])

        document = measured_document()
        row = document["evidence_ledger"]["adverse_outcomes"]["units"][0]
        row.update(surviving=True, early_death=True, excluded=False, terminal_disposition="surviving")
        report = assess_organismal_function_empirical_input(document)
        current = gate(report, ADVERSE_DOMAIN)
        self.assertIn("adverse_terminal_category_count", current["blocking_codes"])
        self.assertIn("adverse_itt_disposition_nonconservation", current["blocking_codes"])

        document = measured_document()
        row = document["evidence_ledger"]["adverse_outcomes"]["units"][0]
        next(item for item in row["outcomes"] if item["outcome_id"] == "TEST-outcome-mortality")["present"] = True
        report = assess_organismal_function_empirical_input(document)
        current = gate(report, ADVERSE_DOMAIN)
        self.assertFalse(current["gate_passed_for_research_evidence"])
        self.assertIn("surviving_mortality_contradiction", current["blocking_codes"])

        document = measured_document()
        row = document["evidence_ledger"]["adverse_outcomes"]["units"][0]
        row.update(surviving=False, early_death=True, excluded=False, terminal_disposition="early_death")
        report = assess_organismal_function_empirical_input(document)
        current = gate(report, ADVERSE_DOMAIN)
        self.assertFalse(current["gate_passed_for_research_evidence"])
        self.assertIn("early_death_mortality_contradiction", current["blocking_codes"])

        document = measured_document()
        row = document["evidence_ledger"]["adverse_outcomes"]["units"][0]
        row.update(surviving=False, early_death=True, excluded=False, terminal_disposition="early_death")
        next(item for item in row["outcomes"] if item["outcome_id"] == "TEST-outcome-mortality")["present"] = None
        report = assess_organismal_function_empirical_input(document)
        current = gate(report, ADVERSE_DOMAIN)
        self.assertIn("early_death_mortality_contradiction", current["blocking_codes"])
        self.assertIn("unknown_adverse_outcome", current["blocking_codes"])
        self.assertEqual(report["domain_summaries"][ADVERSE_DOMAIN]["outcome_counts"]["TEST-outcome-mortality"]["unknown"], 1)

        document = measured_document()
        row = document["evidence_ledger"]["adverse_outcomes"]["units"][0]
        next(item for item in row["outcomes"] if item["outcome_id"] == "TEST-outcome-mortality")["present"] = None
        report = assess_organismal_function_empirical_input(document)
        current = gate(report, ADVERSE_DOMAIN)
        self.assertIn("surviving_mortality_contradiction", current["blocking_codes"])
        self.assertIn("unknown_adverse_outcome", current["blocking_codes"])
        self.assertEqual(report["domain_summaries"][ADVERSE_DOMAIN]["outcome_counts"]["TEST-outcome-mortality"]["unknown"], 1)

        document = measured_document()
        row = document["evidence_ledger"]["adverse_outcomes"]["units"][0]
        row.update(surviving=False, early_death=False, excluded=True, terminal_disposition="excluded")
        next(item for item in row["outcomes"] if item["outcome_id"] == "TEST-outcome-mortality")["present"] = None
        report = assess_organismal_function_empirical_input(document)
        current = gate(report, ADVERSE_DOMAIN)
        self.assertIn("unknown_adverse_outcome", current["blocking_codes"])
        self.assertNotIn("early_death_mortality_contradiction", current["blocking_codes"])
        self.assertNotIn("surviving_mortality_contradiction", current["blocking_codes"])
        self.assertEqual(report["domain_summaries"][ADVERSE_DOMAIN]["outcome_counts"]["TEST-outcome-mortality"]["unknown"], 1)

    def test_terminal_categories_are_disjoint_from_final_and_remove_final_denominator(self):
        for field in ("attrited", "excluded", "terminal_event"):
            document = measured_document()
            row = next(
                item for item in document["evidence_ledger"]["neuromuscular_function"]["units"]
                if item["unit_id"] == "TEST-U-T-A" and item["arm_id"] == "TEST-arm-treated"
            )
            row[field] = True
            if field == "terminal_event":
                row["terminal_event_kind"] = "death"
            with self.subTest(field=field, scenario="final-observation"):
                report = assess_organismal_function_empirical_input(document)
                current = gate(report, NEUROMUSCULAR_DOMAIN)
                self.assertFalse(current["gate_passed_for_research_evidence"])
                self.assertIn("terminal_category_overlap", current["blocking_codes"])
                self.assertIn("terminal_unit_has_nonbaseline_measurement", current["blocking_codes"])
                summary = report["domain_summaries"][NEUROMUSCULAR_DOMAIN]
                self.assertEqual(summary["final_denominator"], 3)
                self.assertEqual(summary["final_assessed_row_count"], 3)
                self.assertEqual(summary["terminal_category_overlap_unit_count"], 1)
                self.assertEqual(summary["terminal_unit_nonbaseline_measurement_count"], 1)
                accounting = next(item for item in summary["unit_accounting"] if item["unit_id"] == "TEST-U-T-A")
                self.assertTrue(accounting["final_direct_observation_present"])
                self.assertFalse(accounting["final_assessed"])
                self.assertTrue(accounting["terminal_any_true"])
                self.assertEqual(accounting["terminal_nonbaseline_observation_count"], 3)
                outcome = next(
                    item for item in summary["observed_outcomes"]
                    if item["unit_id"] == "TEST-U-T-A" and item["endpoint_id"] == "TEST-ep-neuromuscular"
                )
                self.assertIsNone(outcome["final_value"])
                self.assertIsNone(outcome["final_observation_id"])
                self.assertEqual(outcome["observed_direction"], "unknown")
            document = measured_document()
            row = next(
                item for item in document["evidence_ledger"]["neuromuscular_function"]["units"]
                if item["unit_id"] == "TEST-U-T-A" and item["arm_id"] == "TEST-arm-treated"
            )
            row[field] = True
            if field == "terminal_event":
                row["terminal_event_kind"] = "death"
            document["observations"].remove(
                find_observation(document, NEUROMUSCULAR_DOMAIN, "TEST-U-T-A", "TEST-arm-treated", "final_functional", 15)
            )
            with self.subTest(field=field, scenario="nonbaseline-without-final"):
                report = assess_organismal_function_empirical_input(document)
                current = gate(report, NEUROMUSCULAR_DOMAIN)
                self.assertIn("terminal_unit_has_nonbaseline_measurement", current["blocking_codes"])
                self.assertNotIn("terminal_category_overlap", current["blocking_codes"])
                summary = report["domain_summaries"][NEUROMUSCULAR_DOMAIN]
                self.assertEqual(summary["final_denominator"], 3)
                self.assertEqual(summary["terminal_unit_nonbaseline_measurement_count"], 1)


    def test_comparator_scope_age_matching_hazard_reference_and_durability_controls(self):
        report = assess_organismal_function_empirical_input(measured_document())
        negative = next(item for item in report["arms"] if item["arm_id"] == "TEST-arm-comparator")
        self.assertEqual(negative["comparator_kind"], "untreated")
        self.assertEqual(negative["control_class"], "negative_control")
        self.assertTrue(negative["age_matched_to_treated"])
        self.assertEqual(report["domain_summaries"][DURABILITY_DOMAIN]["control_applicability"]["vehicle"]["applicable"], False)
        self.assertEqual(report["domain_summaries"][ADVERSE_DOMAIN]["itt_accounting"]["non_dosed_comparator_count"], 4)

        document = measured_document()
        comparator = next(item for item in document["arms"] if item["arm_id"] == "TEST-arm-comparator")
        comparator.update(comparator_kind="hazard_control", control_class="positive_hazard_reference")
        report = assess_organismal_function_empirical_input(document)
        for domain in (*FUNCTIONAL_DOMAINS, ADVERSE_DOMAIN, DURABILITY_DOMAIN):
            with self.subTest(domain=domain, scenario="hazard-not-negative"):
                self.assertFalse(gate(report, domain)["gate_passed_for_research_evidence"])
                self.assertIn("missing_age_matched_negative_comparator", gate(report, domain)["blocking_codes"])

        document = measured_document()
        comparator = next(item for item in document["arms"] if item["arm_id"] == "TEST-arm-comparator")
        comparator["age_matched_to_treated"] = False
        report = assess_organismal_function_empirical_input(document)
        self.assertIn("missing_age_matched_negative_comparator", gate(report, NEUROMUSCULAR_DOMAIN)["blocking_codes"])
        self.assertIn("missing_age_matched_negative_comparator", gate(report, ADVERSE_DOMAIN)["blocking_codes"])
        self.assertIn("missing_age_matched_negative_comparator", gate(report, DURABILITY_DOMAIN)["blocking_codes"])

        document = measured_document()
        for unit in document["independent_units"]:
            if unit["unit_id"] in ("TEST-U-C-A", "TEST-U-C-B"):
                unit["model_class"] = "progeroid"
                unit["age_cohort_class"] = "progeroid_aged"
        report = assess_organismal_function_empirical_input(document)
        for domain in (*FUNCTIONAL_DOMAINS, ADVERSE_DOMAIN, DURABILITY_DOMAIN):
            with self.subTest(domain=domain, scenario="age-mismatch"):
                self.assertIn("matched_cohort_stratum_mismatch", gate(report, domain)["blocking_codes"])

        document = measured_document()
        document["evidence_ledger"]["neuromuscular_function"]["comparator_arm_ids"] = ["TEST-arm-hazard"]
        report = assess_organismal_function_empirical_input(document)
        self.assertIn("missing_age_matched_negative_comparator", gate(report, NEUROMUSCULAR_DOMAIN)["blocking_codes"])

        document = measured_document()
        adverse = document["evidence_ledger"]["adverse_outcomes"]
        adverse["hazard_reference_arm_ids"] = []
        report = assess_organismal_function_empirical_input(document)
        self.assertIn("missing_hazard_reference_control", gate(report, ADVERSE_DOMAIN)["blocking_codes"])
        document = measured_document()
        adverse = document["evidence_ledger"]["adverse_outcomes"]
        adverse["comparator_arm_ids"] = ["TEST-arm-comparator"]
        report = assess_organismal_function_empirical_input(document)
        self.assertIn("hazard_reference_arm_not_selected", gate(report, ADVERSE_DOMAIN)["blocking_codes"])
        document = measured_document()
        del document["evidence_ledger"]["adverse_outcomes"]["hazard_reference_arm_ids"]
        with self.assertRaises(ValueError):
            assess_organismal_function_empirical_input(document)

        for control_name, kind in (
            ("mock_withdrawal", "mock_withdrawal"),
            ("vehicle", "vehicle"),
            ("delivery_vector", "delivery_vector"),
        ):
            document = measured_document()
            document["evidence_ledger"]["post_withdrawal_durability"]["control_applicability"][control_name]["applicable"] = True
            report = assess_organismal_function_empirical_input(document)
            with self.subTest(control=control_name, scenario="missing-arm"):
                self.assertIn("applicable_durability_control_missing_arm", gate(report, DURABILITY_DOMAIN)["blocking_codes"])
            comparator = next(item for item in document["arms"] if item["arm_id"] == "TEST-arm-comparator")
            comparator["comparator_kind"] = kind
            report = assess_organismal_function_empirical_input(document)
            with self.subTest(control=control_name, scenario="represented"):
                self.assertTrue(gate(report, DURABILITY_DOMAIN)["gate_passed_for_research_evidence"], gate(report, DURABILITY_DOMAIN)["blocking_reasons"])
        document = measured_document()
        document["evidence_ledger"]["post_withdrawal_durability"]["control_applicability"]["young_reference"]["applicable"] = True
        report = assess_organismal_function_empirical_input(document)
        self.assertIn("applicable_durability_control_missing_arm", gate(report, DURABILITY_DOMAIN)["blocking_codes"])
        document = measured_document()
        document["intervention_metadata"]["delivery_vector_used"] = True
        report = assess_organismal_function_empirical_input(document)
        self.assertIn("delivery_vector_control_not_applicable", gate(report, DURABILITY_DOMAIN)["blocking_codes"])
        document = measured_document()
        document["intervention_metadata"]["reprogramming_intervention"] = True
        report = assess_organismal_function_empirical_input(document)
        self.assertIn("young_reference_control_not_applicable", gate(report, DURABILITY_DOMAIN)["blocking_codes"])
        for mutation in (
            lambda doc: doc["evidence_ledger"]["post_withdrawal_durability"]["control_applicability"].pop("vehicle"),
            lambda doc: doc["evidence_ledger"]["post_withdrawal_durability"]["control_applicability"]["vehicle"].update(rationale=""),
        ):
            document = measured_document()
            mutation(document)
            with self.assertRaises(ValueError):
                assess_organismal_function_empirical_input(document)

    def test_pathology_grid_adaptive_removals_and_lesion_outcome_classes(self):
        report = assess_organismal_function_empirical_input(measured_document())
        summary = report["domain_summaries"][ADVERSE_DOMAIN]
        self.assertEqual(set(summary["pathology_organ_kinds"].values()), set(empirical.REQUIRED_PATHOLOGY_ORGAN_KINDS))
        self.assertEqual(set(summary["outcome_kind_by_id"].values()), set(empirical.ADVERSE_OUTCOME_KINDS) - {"other_prespecified_adverse_outcome"})
        self.assertEqual(summary["missing_core_adverse_outcome_kinds"], [])
        for row in report["evidence_ledger"]["adverse_outcomes"]["units"]:
            self.assertEqual(len(row["pathology"]["organ_assessments"]), len(empirical.REQUIRED_PATHOLOGY_ORGAN_KINDS))
            self.assertEqual({item["outcome_id"] for item in row["outcomes"]}, set(summary["required_outcome_ids"]))
        for organ in measured_document()["pathology_organs"]:
            document = measured_document()
            document["pathology_organs"] = [
                item for item in document["pathology_organs"] if item["organ_kind"] != organ["organ_kind"]
            ]
            for row in document["evidence_ledger"]["adverse_outcomes"]["units"]:
                row["pathology"]["organ_assessments"] = [
                    item for item in row["pathology"]["organ_assessments"] if item["organ_id"] != organ["organ_id"]
                ]
            with self.subTest(missing_organ_kind=organ["organ_kind"]):
                report = assess_organismal_function_empirical_input(document)
                current = gate(report, ADVERSE_DOMAIN)
                self.assertFalse(current["gate_passed_for_research_evidence"])
                self.assertIn("missing_pathology_organ_kinds", current["blocking_codes"])
                self.assertIn(organ["organ_kind"], report["domain_summaries"][ADVERSE_DOMAIN]["missing_pathology_organ_kinds"])
        for organ in measured_document()["pathology_organs"]:
            document = measured_document()
            row = document["evidence_ledger"]["adverse_outcomes"]["units"][0]
            row["pathology"]["organ_assessments"] = [
                item for item in row["pathology"]["organ_assessments"] if item["organ_id"] != organ["organ_id"]
            ]
            with self.subTest(per_unit_organ=organ["organ_kind"]):
                current = gate(assess_organismal_function_empirical_input(document), ADVERSE_DOMAIN)
                self.assertIn("multi_organ_pathology_incomplete", current["blocking_codes"])
        for kind in empirical.CORE_ADVERSE_OUTCOME_KINDS:
            document = measured_document()
            outcome_id = next(
                item["outcome_id"] for item in document["adverse_outcome_definitions"] if item["kind"] == kind
            )
            document["evidence_ledger"]["adverse_outcomes"]["required_outcome_ids"].remove(outcome_id)
            with self.subTest(missing_lesion_kind=kind):
                report = assess_organismal_function_empirical_input(document)
                current = gate(report, ADVERSE_DOMAIN)
                self.assertIn("missing_core_adverse_outcome_kind", current["blocking_codes"])
                self.assertIn(kind, report["domain_summaries"][ADVERSE_DOMAIN]["missing_core_adverse_outcome_kinds"])
        for kind in empirical.CORE_ADVERSE_OUTCOME_KINDS:
            document = measured_document()
            outcome_id = next(
                item["outcome_id"] for item in document["adverse_outcome_definitions"] if item["kind"] == kind
            )
            row = document["evidence_ledger"]["adverse_outcomes"]["units"][0]
            next(item for item in row["outcomes"] if item["outcome_id"] == outcome_id)["present"] = None
            with self.subTest(unknown_lesion_outcome=kind):
                report = assess_organismal_function_empirical_input(document)
                current = gate(report, ADVERSE_DOMAIN)
                self.assertIn("unknown_adverse_outcome", current["blocking_codes"])
                self.assertEqual(report["domain_summaries"][ADVERSE_DOMAIN]["outcome_counts"][outcome_id]["unknown"], 1)
        document = measured_document()
        document["adverse_outcome_definitions"][0]["kind"] = "not_a_lesion_class"
        with self.assertRaises(ValueError):
            assess_organismal_function_empirical_input(document)
        document = measured_document()
        document["pathology_organs"][0]["organ_kind"] = "heart"
        with self.assertRaises(ValueError):
            assess_organismal_function_empirical_input(document)

    def test_horizon_equals_follow_up_and_washout_follows_declared_functional_boundary(self):
        document = measured_document()
        document["evidence_ledger"]["neuromuscular_function"]["follow_up_duration_time_units"] = 16
        report = assess_organismal_function_empirical_input(document)
        neuro_gate = gate(report, NEUROMUSCULAR_DOMAIN)
        self.assertIn("final_horizon_follow_up_mismatch", neuro_gate["blocking_codes"])
        self.assertIn("final_assessment_not_at_declared_follow_up", neuro_gate["blocking_codes"])
        durability = report["domain_summaries"][DURABILITY_DOMAIN]
        self.assertEqual(durability["washout_boundary_time_units"], 21.0)
        self.assertIn("durability_assessment_before_washout_boundary", gate(report, DURABILITY_DOMAIN)["blocking_codes"])
        document = measured_document()
        schedule = document["evidence_ledger"]["neuromuscular_function"]["schedule"]
        document["evidence_ledger"]["neuromuscular_function"]["follow_up_duration_time_units"] = 16
        schedule["final_required_horizon"] = 16
        next(item for item in schedule["required_assessments"] if item["measurement_kind"] == "final_functional")["time"] = 16
        report = assess_organismal_function_empirical_input(document)
        neuro_gate = gate(report, NEUROMUSCULAR_DOMAIN)
        self.assertIn("final_assessment_not_at_declared_follow_up", neuro_gate["blocking_codes"])
        self.assertIn("missing_or_nonmeasured_required_assessment", neuro_gate["blocking_codes"])
        document = measured_document()
        target = find_observation(document, NEUROMUSCULAR_DOMAIN, "TEST-U-T-A", "TEST-arm-treated", "final_functional", 15)
        document["observations"].remove(target)
        document["observations"].append({**copy.deepcopy(target), "observation_id": target["observation_id"] + "-early", "time": 10, "phase": "final"})
        report = assess_organismal_function_empirical_input(document)
        neuro_gate = gate(report, NEUROMUSCULAR_DOMAIN)
        self.assertIn("final_assessment_not_at_declared_follow_up", neuro_gate["blocking_codes"])
        self.assertIn("missing_or_nonmeasured_required_assessment", neuro_gate["blocking_codes"])
        document = measured_document()
        document["evidence_ledger"]["post_withdrawal_durability"]["follow_up_duration_time_units"] = 31
        report = assess_organismal_function_empirical_input(document)
        self.assertIn("final_horizon_follow_up_mismatch", gate(report, DURABILITY_DOMAIN)["blocking_codes"])

    def test_cohort_stratification_and_intervention_metadata_safety_margins(self):
        report = assess_organismal_function_empirical_input(measured_document())
        strata = report["domain_summaries"][ADVERSE_DOMAIN]["cohort_stratification"]
        self.assertTrue(strata["unit_metadata_complete"])
        self.assertEqual(strata["stratum_count"], 1)
        self.assertEqual(strata["strata"][0]["sex"], "female")
        self.assertEqual(strata["strata"][0]["strain_id"], "TEST-strain-1")
        self.assertEqual(strata["strata"][0]["model_class"], "wild_type_aged")
        self.assertEqual(strata["strata"][0]["age_cohort_class"], "aged_adult")

        document = measured_document()
        unit = next(item for item in document["independent_units"] if item["unit_id"] == "TEST-U-T-A")
        unit["sex"] = "male"
        row = next(
            item for item in document["evidence_ledger"]["adverse_outcomes"]["units"]
            if item["unit_id"] == "TEST-U-T-A"
        )
        next(item for item in row["outcomes"] if item["outcome_id"] == "TEST-outcome-organ-toxicity")["present"] = True
        report = assess_organismal_function_empirical_input(document)
        adverse_gate = gate(report, ADVERSE_DOMAIN)
        self.assertFalse(adverse_gate["gate_passed_for_research_evidence"])
        self.assertIn("matched_cohort_stratum_mismatch", adverse_gate["blocking_codes"])
        self.assertIn("insufficient_measured_units_per_stratum", adverse_gate["blocking_codes"])
        stratification = report["domain_summaries"][ADVERSE_DOMAIN]["cohort_stratification"]
        self.assertNotIn("pooled_across_strata", stratification)
        self.assertTrue(stratification["global_totals_are_descriptive_only"])
        self.assertEqual(report["domain_summaries"][ADVERSE_DOMAIN]["global_totals_descriptive_only"], True)
        self.assertEqual(stratification["stratum_count"], 2)
        by_sex = {item["sex"]: item for item in stratification["strata"]}
        self.assertEqual(by_sex["male"]["unit_ids"], ["TEST-U-T-A"])
        self.assertEqual(by_sex["male"]["row_count"], 1)
        self.assertEqual(by_sex["male"]["itt_denominator"]["enrolled"], 1)
        self.assertEqual(by_sex["male"]["outcome_denominators"]["TEST-outcome-organ-toxicity"]["known_denominator"], 1)
        self.assertEqual(by_sex["male"]["outcome_counts"]["TEST-outcome-organ-toxicity"]["present"], 1)
        self.assertEqual(by_sex["female"]["row_count"], 5)
        self.assertEqual(by_sex["female"]["itt_denominator"]["enrolled"], 5)
        self.assertEqual(by_sex["female"]["outcome_denominators"]["TEST-outcome-organ-toxicity"]["known_denominator"], 5)
        self.assertEqual(by_sex["female"]["outcome_counts"]["TEST-outcome-organ-toxicity"]["present"], 0)
        self.assertEqual(by_sex["female"]["outcome_counts"]["TEST-outcome-organ-toxicity"]["absent"], 5)
        self.assertEqual(report["domain_summaries"][ADVERSE_DOMAIN]["outcome_counts"]["TEST-outcome-organ-toxicity"]["present"], 1)

        for field, value in (("strain_id", "TEST-strain-2"), ("model_class", "progeroid")):
            document = measured_document()
            unit = next(item for item in document["independent_units"] if item["unit_id"] == "TEST-U-T-A")
            unit[field] = value
            report = assess_organismal_function_empirical_input(document)
            with self.subTest(field=field, value=value):
                adverse_gate = gate(report, ADVERSE_DOMAIN)
                self.assertFalse(adverse_gate["gate_passed_for_research_evidence"])
                self.assertIn("matched_cohort_stratum_mismatch", adverse_gate["blocking_codes"])
                self.assertEqual(report["domain_summaries"][ADVERSE_DOMAIN]["cohort_stratification"]["stratum_count"], 2)
        document = measured_document()
        for unit in document["independent_units"]:
            unit["age_cohort_class"] = "aged_adult"
            unit["model_class"] = "progeroid"
        report = assess_organismal_function_empirical_input(document)
        self.assertTrue(gate(report, ADVERSE_DOMAIN)["gate_passed_for_research_evidence"], gate(report, ADVERSE_DOMAIN)["blocking_reasons"])
        self.assertEqual(report["domain_summaries"][ADVERSE_DOMAIN]["cohort_stratification"]["stratum_count"], 1)

        for field, value in (
            ("sex", "unknown"),
            ("sex", "mixed"),
            ("strain_id", "unknown"),
            ("strain_id", "mixed"),
            ("model_class", "unknown"),
            ("model_class", "mixed"),
            ("age_cohort_class", "unknown"),
            ("age_cohort_class", "mixed"),
        ):
            document = measured_document()
            unit = next(item for item in document["independent_units"] if item["unit_id"] == "TEST-U-T-A")
            unit[field] = value
            with self.subTest(field=field, value=value):
                report = assess_organismal_function_empirical_input(document)
                self.assertIn("unknown_or_mixed_unit_metadata", gate(report, NEUROMUSCULAR_DOMAIN)["blocking_codes"])
                self.assertIn("unknown_or_mixed_unit_metadata", gate(report, ADVERSE_DOMAIN)["blocking_codes"])
                self.assertIn("unknown_or_mixed_unit_metadata", gate(report, DURABILITY_DOMAIN)["blocking_codes"])
                self.assertFalse(report["domain_summaries"][ADVERSE_DOMAIN]["cohort_stratification"]["unit_metadata_complete"])
        for field, value in (("sex", "M"), ("model_class", "bogus"), ("age_cohort_class", "bogus")):
            document = measured_document()
            unit = next(item for item in document["independent_units"] if item["unit_id"] == "TEST-U-T-A")
            unit[field] = value
            with self.subTest(invalid_field=field):
                with self.assertRaises(ValueError):
                    assess_organismal_function_empirical_input(document)

        document = measured_document()
        document["intervention_metadata"]["post_induction_follow_up"]["minimum_time_units"] = 11
        report = assess_organismal_function_empirical_input(document)
        self.assertIn("post_induction_follow_up_safety_margin_insufficient", gate(report, NEUROMUSCULAR_DOMAIN)["blocking_codes"])
        self.assertIn("post_induction_follow_up_safety_margin_insufficient", gate(report, DURABILITY_DOMAIN)["blocking_codes"])
        self.assertIn("post_induction_follow_up_safety_margin_insufficient", gate(report, ADVERSE_DOMAIN)["blocking_codes"])
        document = measured_document()
        document["intervention_metadata"]["induction_window"]["end_time_units"] = 10
        report = assess_organismal_function_empirical_input(document)
        self.assertIn("post_induction_follow_up_safety_margin_insufficient", gate(report, NEUROMUSCULAR_DOMAIN)["blocking_codes"])
        document = measured_document()
        document["intervention_metadata"]["post_induction_follow_up"].update(applicable=False, minimum_time_units=None)
        report = assess_organismal_function_empirical_input(document)
        self.assertIn("post_induction_follow_up_required_after_induction", gate(report, NEUROMUSCULAR_DOMAIN)["blocking_codes"])
        document = measured_document()
        document["intervention_metadata"]["regimen"].update(applicable=False, description=None)
        report = assess_organismal_function_empirical_input(document)
        self.assertIn("regimen_required_for_intervention", gate(report, NEUROMUSCULAR_DOMAIN)["blocking_codes"])
        document = measured_document()
        document["intervention_metadata"] = {
            "intervention_class": "non_delivery_non_reprogramming",
            "delivery_vector_used": False,
            "reprogramming_intervention": False,
            "induction_window": {
                "applicable": False, "start_time_units": None, "end_time_units": None,
                "rationale": "TEST-ONLY induction window not applicable.",
            },
            "regimen": {
                "applicable": False, "description": None,
                "rationale": "TEST-ONLY regimen not applicable.",
            },
            "post_induction_follow_up": {
                "applicable": False, "minimum_time_units": None,
                "rationale": "TEST-ONLY post-induction follow-up not applicable.",
            },
        }
        report = assess_organismal_function_empirical_input(document)
        self.assertTrue(all(gate(report, domain)["gate_passed_for_research_evidence"] for domain in EMPIRICAL_DOMAINS))
        document = measured_document()
        document["intervention_metadata"]["delivery_vector_used"] = True
        document["intervention_metadata"]["induction_window"].update(
            applicable=False, start_time_units=None, end_time_units=None,
        )
        document["intervention_metadata"]["post_induction_follow_up"].update(applicable=False, minimum_time_units=None)
        report = assess_organismal_function_empirical_input(document)
        self.assertIn("induction_window_required_for_intervention", gate(report, NEUROMUSCULAR_DOMAIN)["blocking_codes"])
        for mutation in (
            lambda doc: doc.pop("intervention_metadata"),
            lambda doc: doc["intervention_metadata"]["regimen"].update(description=None),
            lambda doc: doc["intervention_metadata"]["induction_window"].update(end_time_units=0),
            lambda doc: doc["intervention_metadata"]["post_induction_follow_up"].update(minimum_time_units=0),
            lambda doc: doc["intervention_metadata"].update(induction_window=None),
        ):
            document = measured_document()
            mutation(document)
            with self.assertRaises(ValueError):
                assess_organismal_function_empirical_input(document)


    def test_matched_cohort_strata_per_stratum_denominators_and_truthful_global_totals(self):
        report = assess_organismal_function_empirical_input(matched_two_stratum_document())
        self.assertTrue(all(gate(report, domain)["gate_passed_for_research_evidence"] for domain in EMPIRICAL_DOMAINS))
        adverse = report["domain_summaries"][ADVERSE_DOMAIN]
        self.assertTrue(adverse["global_totals_descriptive_only"])
        stratification = adverse["cohort_stratification"]
        self.assertNotIn("pooled_across_strata", stratification)
        self.assertTrue(stratification["global_totals_are_descriptive_only"])
        self.assertEqual(stratification["gate_basis"], "per_stratum_matched_itt_and_outcome_denominators")
        self.assertEqual(stratification["matched_fields"], ["sex", "strain_id", "model_class", "age_cohort_class"])
        self.assertEqual(stratification["stratum_count"], 2)
        by_sex = {item["sex"]: item for item in stratification["strata"]}
        self.assertEqual(by_sex["female"]["row_count"], 6)
        self.assertEqual(by_sex["male"]["row_count"], 4)
        self.assertEqual(by_sex["female"]["itt_denominator"], {"allocated_rows": 6, "enrolled": 6, "known_terminal_dispositions": 6})
        self.assertEqual(by_sex["male"]["itt_denominator"], {"allocated_rows": 4, "enrolled": 4, "known_terminal_dispositions": 4})
        self.assertEqual(
            by_sex["female"]["outcome_denominators"]["TEST-outcome-malignancy"],
            {"enrolled_denominator": 6, "known_denominator": 6, "unknown": 0, "missing": 0},
        )
        self.assertEqual(
            by_sex["male"]["outcome_denominators"]["TEST-outcome-malignancy"],
            {"enrolled_denominator": 4, "known_denominator": 4, "unknown": 0, "missing": 0},
        )
        self.assertTrue(by_sex["female"]["gate_complete"])
        self.assertTrue(by_sex["male"]["gate_complete"])
        self.assertEqual({item["arm_id"] for item in by_sex["female"]["arm_accounting"]}, {"TEST-arm-treated", "TEST-arm-comparator", "TEST-arm-hazard"})
        self.assertEqual({item["arm_id"] for item in by_sex["male"]["arm_accounting"]}, {"TEST-arm-treated", "TEST-arm-comparator"})
        self.assertEqual(adverse["outcome_counts"]["TEST-outcome-malignancy"], {"present": 0, "absent": 10, "unknown": 0, "missing": 0})

        mismatch_cases = (
            ("sex", lambda doc: next(u for u in doc["independent_units"] if u["unit_id"] == "TEST-U-C-A").update(sex="male")),
            ("strain", lambda doc: next(u for u in doc["independent_units"] if u["unit_id"] == "TEST-U-C-A").update(strain_id="TEST-strain-2")),
            ("model", lambda doc: next(u for u in doc["independent_units"] if u["unit_id"] == "TEST-U-C-A").update(model_class="progeroid")),
            ("age", lambda doc: next(u for u in doc["independent_units"] if u["unit_id"] == "TEST-U-C-A").update(model_class="progeroid", age_cohort_class="progeroid_aged")),
            ("missing-comparator-stratum", lambda doc: next(u for u in doc["independent_units"] if u["unit_id"] == "TEST-U-T-A").update(sex="male")),
        )
        for name, mutate in mismatch_cases:
            document = measured_document()
            mutate(document)
            report = assess_organismal_function_empirical_input(document)
            with self.subTest(mismatch=name):
                for domain in (*FUNCTIONAL_DOMAINS, ADVERSE_DOMAIN, DURABILITY_DOMAIN):
                    current = gate(report, domain)
                    self.assertFalse(current["gate_passed_for_research_evidence"])
                    self.assertIn("matched_cohort_stratum_mismatch", current["blocking_codes"])
                self.assertEqual(
                    report["domain_summaries"][ADVERSE_DOMAIN]["cohort_stratification"]["stratum_count"],
                    2,
                )
        document = measured_document()
        next(u for u in document["independent_units"] if u["unit_id"] == "TEST-U-H-A").update(sex="male")
        report = assess_organismal_function_empirical_input(document)
        self.assertIn("hazard_reference_unmatched_stratum", gate(report, ADVERSE_DOMAIN)["blocking_codes"])

        document = measured_document()
        next(u for u in document["independent_units"] if u["unit_id"] == "TEST-U-T-A").update(
            model_class="wild_type_aged", age_cohort_class="young_adult"
        )
        report = assess_organismal_function_empirical_input(document)
        self.assertIn("inconsistent_unit_metadata", gate(report, ADVERSE_DOMAIN)["blocking_codes"])
        self.assertNotIn("unknown_or_mixed_unit_metadata", gate(report, ADVERSE_DOMAIN)["blocking_codes"])
        document = measured_document()
        next(u for u in document["independent_units"] if u["unit_id"] == "TEST-U-T-A").update(
            model_class="wild_type_young", age_cohort_class="aged_adult"
        )
        report = assess_organismal_function_empirical_input(document)
        self.assertIn("inconsistent_unit_metadata", gate(report, ADVERSE_DOMAIN)["blocking_codes"])
        document = measured_document()
        for unit in document["independent_units"]:
            unit.update(model_class="progeroid", age_cohort_class="aged_adult")
        report = assess_organismal_function_empirical_input(document)
        self.assertTrue(all(gate(report, domain)["gate_passed_for_research_evidence"] for domain in EMPIRICAL_DOMAINS))

    def test_intervention_class_control_mapping_induction_and_washout_consistency(self):
        document = measured_document()
        document["intervention_metadata"]["intervention_class"] = "genetic_reprogramming"
        report = assess_organismal_function_empirical_input(document)
        current = gate(report, NEUROMUSCULAR_DOMAIN)
        self.assertFalse(current["gate_passed_for_research_evidence"])
        self.assertIn("intervention_class_flag_mismatch", current["blocking_codes"])
        self.assertIn("required_durability_control_not_applicable", current["blocking_codes"])
        self.assertIn("delivery_vector_control_not_applicable", current["blocking_codes"])
        self.assertIn("young_reference_control_not_applicable", current["blocking_codes"])

        document = measured_document()
        document["intervention_metadata"].update(
            intervention_class="genetic_reprogramming",
            delivery_vector_used=True,
            reprogramming_intervention=True,
        )
        report = assess_organismal_function_empirical_input(document)
        current = gate(report, NEUROMUSCULAR_DOMAIN)
        self.assertIn("required_durability_control_not_applicable", current["blocking_codes"])
        self.assertIn("delivery_vector_control_not_applicable", current["blocking_codes"])
        self.assertIn("young_reference_control_not_applicable", current["blocking_codes"])
        self.assertNotIn("intervention_class_flag_mismatch", current["blocking_codes"])
        for control in ("mock_withdrawal", "vehicle", "delivery_vector", "young_reference"):
            document = measured_document()
            document["intervention_metadata"].update(
                intervention_class="genetic_reprogramming",
                delivery_vector_used=True,
                reprogramming_intervention=True,
            )
            document["evidence_ledger"]["post_withdrawal_durability"]["control_applicability"][control]["applicable"] = True
            report = assess_organismal_function_empirical_input(document)
            with self.subTest(genetic_control=control):
                self.assertIn("applicable_durability_control_missing_arm", gate(report, DURABILITY_DOMAIN)["blocking_codes"])
                self.assertIn("intervention_required_control_missing_arm", gate(report, NEUROMUSCULAR_DOMAIN)["blocking_codes"])

        contradictions = (
            ("cell-delivery-vector", {"intervention_class": "cell_delivery", "delivery_vector_used": True, "reprogramming_intervention": False}),
            ("cell-delivery-reprogramming", {"intervention_class": "cell_delivery", "delivery_vector_used": False, "reprogramming_intervention": True}),
            ("non-delivery-vector", {"intervention_class": "non_delivery_non_reprogramming", "delivery_vector_used": True, "reprogramming_intervention": False}),
            ("genetic-reprogramming-flag", {"intervention_class": "genetic_reprogramming", "delivery_vector_used": True, "reprogramming_intervention": False}),
        )
        for name, values in contradictions:
            document = measured_document()
            document["intervention_metadata"].update(values)
            report = assess_organismal_function_empirical_input(document)
            with self.subTest(contradiction=name):
                self.assertIn("intervention_class_flag_mismatch", gate(report, NEUROMUSCULAR_DOMAIN)["blocking_codes"])

        for class_name in ("pharmacological", "cell_delivery"):
            document = measured_document()
            document["intervention_metadata"]["intervention_class"] = class_name
            report = assess_organismal_function_empirical_input(document)
            current = gate(report, NEUROMUSCULAR_DOMAIN)
            with self.subTest(all_controls_false_class=class_name):
                self.assertFalse(current["gate_passed_for_research_evidence"])
                self.assertIn("required_durability_control_not_applicable", current["blocking_codes"])
                reasons = " ".join(current["blocking_reasons"])
                self.assertIn("mock_withdrawal", reasons)
                self.assertIn("vehicle", reasons)
        document = measured_document()
        self.assertTrue(all(gate(assess_organismal_function_empirical_input(document), domain)["gate_passed_for_research_evidence"] for domain in EMPIRICAL_DOMAINS))

        document = measured_document()
        document["intervention_metadata"]["induction_window"].update(start_time_units=9, end_time_units=14)
        report = assess_organismal_function_empirical_input(document)
        for domain in (NEUROMUSCULAR_DOMAIN, DURABILITY_DOMAIN, ADVERSE_DOMAIN):
            with self.subTest(reviewer_reproduction=domain):
                current = gate(report, domain)
                self.assertIn("induction_window_outside_exposure", current["blocking_codes"])
                self.assertIn("withdrawal_before_induction_end", current["blocking_codes"])
                self.assertIn("post_induction_follow_up_safety_margin_insufficient", current["blocking_codes"])
        document = measured_document()
        document["evidence_ledger"]["post_withdrawal_durability"]["schedule"]["required_assessments"][0]["time"] = 19
        report = assess_organismal_function_empirical_input(document)
        self.assertIn("durability_assessment_before_washout_boundary", gate(report, DURABILITY_DOMAIN)["blocking_codes"])


    def test_per_stratum_final_and_post_withdrawal_completers_exclude_terminal_units(self):
        report = assess_organismal_function_empirical_input(matched_two_stratum_document())
        self.assertTrue(all(gate(report, domain)["gate_passed_for_research_evidence"] for domain in EMPIRICAL_DOMAINS))
        neuro = report["domain_summaries"][NEUROMUSCULAR_DOMAIN]
        self.assertTrue(neuro["global_totals_descriptive_only"])
        neuro_strata = neuro["cohort_stratification"]
        self.assertEqual(neuro_strata["stratum_count"], 2)
        self.assertEqual(neuro_strata["gate_basis"], "per_stratum_matched_final_completer_denominators")
        for stratum in neuro_strata["strata"]:
            arms = {item["arm_id"]: item for item in stratum["arm_denominators"]}
            for arm_id in ("TEST-arm-treated", "TEST-arm-comparator"):
                self.assertEqual(arms[arm_id]["initial_denominator"], 2)
                self.assertEqual(arms[arm_id]["final_completer_denominator"], 2)
                self.assertEqual(arms[arm_id]["final_assessed_denominator"], 2)
                self.assertEqual(arms[arm_id]["attrited_count"], 0)
        durability = report["domain_summaries"][DURABILITY_DOMAIN]
        self.assertTrue(durability["global_totals_descriptive_only"])
        self.assertEqual(durability["cohort_stratification"]["stratum_count"], 2)
        self.assertEqual(durability["cohort_stratification"]["gate_basis"], "per_stratum_matched_post_withdrawal_completer_denominators")
        for stratum in durability["cohort_stratification"]["strata"]:
            arms = {item["arm_id"]: item for item in stratum["arm_denominators"]}
            for arm_id in ("TEST-arm-treated", "TEST-arm-comparator"):
                self.assertEqual(arms[arm_id]["initial_denominator"], 2)
                self.assertEqual(arms[arm_id]["final_completer_denominator"], 2)

        zero_male = attrite_units(
            matched_two_stratum_document(),
            ["TEST-U-T-C", "TEST-U-T-D", "TEST-U-C-C", "TEST-U-C-D"],
        )
        report = assess_organismal_function_empirical_input(zero_male)
        for domain in FUNCTIONAL_DOMAINS:
            current = gate(report, domain)
            with self.subTest(case="zero-male", domain=domain):
                self.assertFalse(current["gate_passed_for_research_evidence"])
                self.assertIn("fewer_than_two_final_completers_per_stratum", current["blocking_codes"])
            summary = report["domain_summaries"][domain]
            self.assertGreaterEqual(summary["eligible_final_completer_row_count"], 2)
            male = next(item for item in summary["cohort_stratification"]["strata"] if item["sex"] == "male")
            arms = {item["arm_id"]: item for item in male["arm_denominators"]}
            for arm_id in ("TEST-arm-treated", "TEST-arm-comparator"):
                self.assertEqual(arms[arm_id]["initial_denominator"], 2)
                self.assertEqual(arms[arm_id]["final_completer_denominator"], 0)
                self.assertEqual(arms[arm_id]["attrited_count"], 2)
                self.assertEqual(arms[arm_id]["completer_unit_ids"], [])
        durability_gate = gate(report, DURABILITY_DOMAIN)
        self.assertFalse(durability_gate["gate_passed_for_research_evidence"])
        self.assertIn("fewer_than_two_post_withdrawal_completers_per_stratum", durability_gate["blocking_codes"])
        durability_summary = report["domain_summaries"][DURABILITY_DOMAIN]
        self.assertGreaterEqual(durability_summary["eligible_post_withdrawal_completer_row_count"], 2)
        male_durability = next(
            item for item in durability_summary["cohort_stratification"]["strata"] if item["sex"] == "male"
        )
        arms = {item["arm_id"]: item for item in male_durability["arm_denominators"]}
        for arm_id in ("TEST-arm-treated", "TEST-arm-comparator"):
            self.assertEqual(arms[arm_id]["initial_denominator"], 2)
            self.assertEqual(arms[arm_id]["final_completer_denominator"], 0)
            self.assertEqual(arms[arm_id]["attrited_count"], 2)

        one_male = attrite_units(
            matched_two_stratum_document(),
            ["TEST-U-T-D", "TEST-U-C-D"],
        )
        report = assess_organismal_function_empirical_input(one_male)
        for domain in FUNCTIONAL_DOMAINS:
            current = gate(report, domain)
            with self.subTest(case="one-male", domain=domain):
                self.assertFalse(current["gate_passed_for_research_evidence"])
                self.assertIn("fewer_than_two_final_completers_per_stratum", current["blocking_codes"])
            summary = report["domain_summaries"][domain]
            self.assertGreaterEqual(summary["eligible_final_completer_row_count"], 2)
            male = next(item for item in summary["cohort_stratification"]["strata"] if item["sex"] == "male")
            arms = {item["arm_id"]: item for item in male["arm_denominators"]}
            for arm_id in ("TEST-arm-treated", "TEST-arm-comparator"):
                self.assertEqual(arms[arm_id]["initial_denominator"], 2)
                self.assertEqual(arms[arm_id]["final_completer_denominator"], 1)
                self.assertEqual(arms[arm_id]["attrited_count"], 1)
        durability_gate = gate(report, DURABILITY_DOMAIN)
        self.assertFalse(durability_gate["gate_passed_for_research_evidence"])
        self.assertIn("fewer_than_two_post_withdrawal_completers_per_stratum", durability_gate["blocking_codes"])
        durability_summary = report["domain_summaries"][DURABILITY_DOMAIN]
        self.assertGreaterEqual(durability_summary["eligible_post_withdrawal_completer_row_count"], 2)
        male_durability = next(
            item for item in durability_summary["cohort_stratification"]["strata"] if item["sex"] == "male"
        )
        arms = {item["arm_id"]: item for item in male_durability["arm_denominators"]}
        for arm_id in ("TEST-arm-treated", "TEST-arm-comparator"):
            self.assertEqual(arms[arm_id]["initial_denominator"], 2)
            self.assertEqual(arms[arm_id]["final_completer_denominator"], 1)


DEMO_REPORT_SHA256 = ARTIFACT_REQUEST_PINS["organismal_function_empirical.json"]
MEASURED_REPORT_SHA256 = "7885b97e8d45e0a0d306d459bd1f452704ef26d70cc95945f137138f10e4c2ad"


if __name__ == "__main__":
    unittest.main()
