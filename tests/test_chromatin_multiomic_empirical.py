import copy
import hashlib
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from baseevidence import chromatin_multiomic_empirical as empirical
from baseevidence.chromatin_multiomic_empirical import (
    CHROMATIN_STATE_DOMAIN,
    DURABILITY_DOMAIN,
    FUNCTION_DOMAIN,
    LINEAGE_DOMAIN,
    OFF_TARGET_DOMAIN,
    ONCOGENIC_DOMAIN,
    TRANSCRIPTION_DOMAIN,
    assess_chromatin_multiomic_empirical_input,
    encode_chromatin_multiomic_empirical,
    load_chromatin_multiomic_empirical_input,
)
from baseevidence.cli import main

REPO_ROOT = Path(__file__).resolve().parents[1]
DEMO_PATH = REPO_ROOT / "examples" / "chromatin_multiomic_empirical_demo.json"


def encoded(document):
    return (json.dumps(document, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")


def provenance(kind="measured"):
    return {
        "record_kind": kind,
        "source_description": f"TEST-ONLY declared {kind}-looking fixture; wholly invented, synthetic, and unverified.",
        "source_locator": f"TEST-ONLY://invented-fixture/{kind}; no biological record exists",
    }


def synthetic_document():
    return json.loads(DEMO_PATH.read_text(encoding="utf-8"))


def measured_document():
    """TEST-ONLY declared measured-looking fixture; no real biological records."""
    document = {
        "schema_id": empirical.INPUT_SCHEMA_ID,
        "dataset_id": "TEST-ONLY-DECLARED-MEASURED-LOOKING-CHROMATIN-UNVERIFIED",
        "scope_id": "TEST-ONLY-chromatin-multiomic-unverified-scope",
        "tissue_id": "TEST-ONLY-invented-tissue", "time_unit": "day",
        "provenance": provenance(),
        "independent_units": [], "perturbations": [], "perturbation_units": [], "arms": [],
        "features": [], "assays": [], "batches": [], "multiomic_links": [], "qc_records": [], "observations": [],
        "evidence_ledger": {}, "limitations": "TEST-ONLY wholly invented measured-looking records; completeness is unverified and never a biological or clinical claim.",
    }
    units = {}
    for unit_id, cell_type in (
        ("TEST-U-A", "TEST-somatic-cell"), ("TEST-U-B", "TEST-somatic-cell"),
        ("TEST-ONC-T-A", "TEST-animal"), ("TEST-ONC-T-B", "TEST-animal"),
        ("TEST-ONC-C-A", "TEST-animal"), ("TEST-ONC-C-B", "TEST-animal"),
        ("TEST-FN-T-A", "TEST-somatic-cell"), ("TEST-FN-T-B", "TEST-somatic-cell"),
        ("TEST-FN-C-A", "TEST-somatic-cell"), ("TEST-FN-C-B", "TEST-somatic-cell"),
    ):
        units[unit_id] = cell_type
        document["independent_units"].append({"unit_id": unit_id, "cell_type_id": cell_type, "provenance": provenance()})
    for batch_id, role in (("TEST-shared-culture", "culture"), ("TEST-shared-sequencing", "sequencing")):
        document["batches"].append({"batch_id": batch_id, "role": role, "description": "TEST-ONLY shared batch declaration; not authentication."})
    arm_units = {}

    def add_arm(label, role, comparator_kind, unit_ids):
        arm_id = f"TEST-arm-{label}"
        perturbation_id = f"TEST-perturbation-{label}"
        document["perturbations"].append({"perturbation_id": perturbation_id, "description": "TEST-ONLY invented perturbation identity."})
        pu_ids = []
        for index, unit_id in enumerate(unit_ids):
            pu_id = f"TEST-PU-{label}-{index}"
            pu_ids.append(pu_id)
            document["perturbation_units"].append({
                "perturbation_unit_id": pu_id, "unit_id": unit_id, "perturbation_id": perturbation_id, "kind": "longitudinal_series",
            })
        document["arms"].append({
            "arm_id": arm_id, "role": role, "comparator_kind": comparator_kind,
            "perturbation_unit_ids": pu_ids, "description": "TEST-ONLY structured arm; no real treatment or control occurred.",
        })
        arm_units[arm_id] = list(unit_ids)
        return arm_id

    for feature_id, domain, role in (
        ("TEST-ATAC", CHROMATIN_STATE_DOMAIN, "chromatin_accessibility"),
        ("TEST-somatic-enhancer", CHROMATIN_STATE_DOMAIN, "somatic_enhancer"),
        ("TEST-pluripotency-enhancer", CHROMATIN_STATE_DOMAIN, "pluripotency_enhancer"),
        ("TEST-H3K9me3", CHROMATIN_STATE_DOMAIN, "H3K9me3"),
        ("TEST-H3K27me3", CHROMATIN_STATE_DOMAIN, "H3K27me3"),
        ("TEST-LAD", CHROMATIN_STATE_DOMAIN, "LAD"),
        ("TEST-LINE1-ERV", CHROMATIN_STATE_DOMAIN, "LINE1_ERV"),
        ("TEST-off-target-locus", OFF_TARGET_DOMAIN, "off_target_locus"),
        ("TEST-RNA", TRANSCRIPTION_DOMAIN, "RNA"),
        ("TEST-protein", TRANSCRIPTION_DOMAIN, "translation_or_protein"),
        ("TEST-lineage-TF", LINEAGE_DOMAIN, "lineage_TF"),
        ("TEST-terminal-effector", LINEAGE_DOMAIN, "terminal_effector"),
        ("TEST-exogenous-vector", LINEAGE_DOMAIN, "exogenous_vector_pluripotency_marker"),
        ("TEST-endogenous-pluripotency", LINEAGE_DOMAIN, "endogenous_pluripotency_marker"),
        ("TEST-off-lineage", LINEAGE_DOMAIN, "off_lineage_fraction"),
        ("TEST-dedifferentiated", LINEAGE_DOMAIN, "dedifferentiated_fraction"),
        ("TEST-karyotype-CNV", LINEAGE_DOMAIN, "karyotype_CNV_aneuploidy"),
        ("TEST-TP53-clonal", LINEAGE_DOMAIN, "TP53_oncogene_clonal_selection"),
        ("TEST-physiology", FUNCTION_DOMAIN, "physiology_endpoint"),
    ):
        document["features"].append({"feature_id": feature_id, "domain": domain, "role": role, "description": "TEST-ONLY invented native feature; no gene/protein identifier is implied."})
    assay_by_role = {}
    for kind in ("ATAC", "chromatin", "chromatin_off_target", "RNA", "translation_or_protein", "lineage", "clonal_selection", "physiology"):
        assay_id = f"TEST-assay-{kind}"
        document["assays"].append({
            "assay_id": assay_id, "kind": kind, "cell_type_id": "TEST-somatic-cell", "provenance": provenance(),
            "direct_empirical": True, "direct_measurement": True, "description": "TEST-ONLY declared direct assay metadata; no assay exists.",
        })
        assay_by_role[kind] = assay_id
    for kind in ("TSS_enrichment", "FRiP", "nucleosomal_periodicity", "mitochondrial_fraction", "off_target_coverage_qc"):
        assay_id = assay_by_role["ATAC"] if kind != "off_target_coverage_qc" else assay_by_role["chromatin_off_target"]
        document["qc_records"].append({
            "qc_id": f"TEST-QC-{kind}", "assay_id": assay_id, "kind": kind, "cell_type_id": "TEST-somatic-cell",
            "status": "measured", "provenance": provenance(), "direct_empirical": True, "direct_measurement": True,
            "native_value": "TEST-ONLY declared native QC value", "native_unit": "TEST-ONLY-native-QC-unit",
        })

    def add_observation(domain, feature_id, phase, time, arm_id, unit_index, assay_id, *, fraction=False):
        unit_id = arm_units[arm_id][unit_index]
        observation_id = f"TEST-OBS-{domain}-{feature_id}-{phase}-{time}-{arm_id}-{unit_index}"
        document["observations"].append({
            "observation_id": observation_id, "domain": domain, "feature_id": feature_id, "assay_id": assay_id,
            "perturbation_unit_id": document["arms"][[item["arm_id"] for item in document["arms"]].index(arm_id)]["perturbation_unit_ids"][unit_index],
            "arm_id": arm_id, "cell_type_id": units[unit_id], "phase": phase, "time": time,
            "status": "measured", "provenance": provenance(), "direct_empirical": True, "direct_measurement": True,
            "native_value": "TEST-ONLY native measured-looking value", "native_unit": "TEST-ONLY-native-unit",
            "numerator": 0 if fraction else None, "denominator": 100 if fraction else None,
            "batch_ids": ["TEST-shared-culture", "TEST-shared-sequencing"] if domain in empirical.MOLECULAR_DOMAINS else [],
            "link_group_id": None,
        })

    def molecular_entry(key, domain, feature_ids, comparator_specs, *, composition=False):
        treated = add_arm(f"{key}-treated", "treated", None, ["TEST-U-A", "TEST-U-B"])
        comparators = [add_arm(f"{key}-{label}", "comparator", kind, ["TEST-U-A", "TEST-U-B"]) for label, kind in comparator_specs]
        entry = {
            "status": "sufficient_for_research_evidence", "provenance": provenance(),
            "design": {"mode": "paired_within_unit", "description": "TEST-ONLY explicit within-independent-unit design; paired units never double n."},
            "treated_arm_ids": [treated], "comparator_arm_ids": comparators, "limitations": "TEST-ONLY gate fixture; no biological interpretation.",
        }
        if key == "transcriptional_translational_effects":
            entry["required_rna_feature_ids"] = ["TEST-RNA"]
            entry["required_translation_or_protein_feature_ids"] = ["TEST-protein"]
        else:
            entry["required_feature_ids"] = feature_ids
        entry["required_cell_type_ids"] = ["TEST-somatic-cell"]
        if composition:
            entry["cell_composition_handling"] = {
                "method": "stratification", "status": "measured", "provenance": provenance(),
                "direct_empirical": True, "direct_measurement": True, "description": "TEST-ONLY declared stratification; no real composition data.",
            }
        document["evidence_ledger"][key] = entry
        assay_kind_by_domain = {
            CHROMATIN_STATE_DOMAIN: "chromatin", OFF_TARGET_DOMAIN: "chromatin_off_target", TRANSCRIPTION_DOMAIN: "RNA", LINEAGE_DOMAIN: "lineage",
        }
        for arm_id in [treated, *comparators]:
            for unit_index in range(2):
                for feature_id in feature_ids:
                    role = next(item["role"] for item in document["features"] if item["feature_id"] == feature_id)
                    if role == "chromatin_accessibility":
                        assay_id = assay_by_role["ATAC"]
                    elif role in ("karyotype_CNV_aneuploidy", "TP53_oncogene_clonal_selection"):
                        assay_id = assay_by_role["clonal_selection"]
                    elif role == "translation_or_protein":
                        assay_id = assay_by_role["translation_or_protein"]
                    elif role == "RNA":
                        assay_id = assay_by_role["RNA"]
                    else:
                        assay_id = assay_by_role[assay_kind_by_domain[domain]]
                    phases = (("baseline", 0), ("intervention", 5), ("post_withdrawal", 20)) if domain == CHROMATIN_STATE_DOMAIN else (("baseline", 0), ("final", 10))
                    for phase, time in phases:
                        add_observation(domain, feature_id, phase, time, arm_id, unit_index, assay_id, fraction=role in empirical.FRACTION_ROLES)
        return treated, comparators

    molecular_entry("chromatin_state", CHROMATIN_STATE_DOMAIN,
                    ["TEST-ATAC", "TEST-somatic-enhancer", "TEST-pluripotency-enhancer", "TEST-H3K9me3", "TEST-H3K27me3", "TEST-LAD", "TEST-LINE1-ERV"],
                    [("mock", "mock"), ("failed-reprogramming", "failed_reprogramming")], composition=True)
    molecular_entry("off_target_chromatin_changes", OFF_TARGET_DOMAIN, ["TEST-off-target-locus"], [("mock", "mock")])
    molecular_entry("transcriptional_translational_effects", TRANSCRIPTION_DOMAIN, ["TEST-RNA", "TEST-protein"], [("matched", "matched_control")])
    molecular_entry("lineage_specificity", LINEAGE_DOMAIN,
                    ["TEST-lineage-TF", "TEST-terminal-effector", "TEST-exogenous-vector", "TEST-endogenous-pluripotency", "TEST-off-lineage", "TEST-dedifferentiated", "TEST-karyotype-CNV", "TEST-TP53-clonal"],
                    [("matched", "matched_control")], composition=True)

    onc_treated = add_arm("onc-treated", "treated", None, ["TEST-ONC-T-A", "TEST-ONC-T-B"])
    onc_comparator = add_arm("onc-hazard", "comparator", "hazard_control", ["TEST-ONC-C-A", "TEST-ONC-C-B"])

    def pathology_record():
        return {
            "status": "measured", "provenance": provenance(), "direct_empirical": True, "direct_measurement": True,
            "organs": [{"organ_id": organ, **{outcome: False for outcome in empirical.OUTCOME_NAMES}} for organ in ("TEST-brain", "TEST-liver")],
        }

    animals = []
    for arm_id in (onc_treated, onc_comparator):
        for unit_id in arm_units[arm_id]:
            animals.append({
                "unit_id": unit_id, "arm_id": arm_id, "dosed": True, "surviving": True, "early_death": False,
                "necropsied": True, "excluded": False, "initial": pathology_record(), "final": pathology_record(),
            })
    document["evidence_ledger"]["oncogenic_outcomes"] = {
        "status": "sufficient_for_research_evidence", "provenance": provenance(),
        "design": {"mode": "parallel_independent", "description": "TEST-ONLY disjoint treated/comparator animal allocation."},
        "treated_arm_ids": [onc_treated], "comparator_arm_ids": [onc_comparator],
        "exposure_duration_time_units": 10, "follow_up_duration_time_units": 30,
        "pathology": {"site_specific": True, "blinded": True, "required_organ_ids": ["TEST-brain", "TEST-liver"]},
        "comparator_scope_description": "TEST-ONLY scoped parallel comparator declaration; no real experiment.",
        "hazard_control_description": "TEST-ONLY scoped hazard-control declaration; not oncogenic safety.", "animals": animals,
        "limitations": "TEST-ONLY complete-looking ITT rows establish no oncogenic safety.",
    }
    function_treated = add_arm("function-treated", "treated", None, ["TEST-FN-T-A", "TEST-FN-T-B"])
    function_comparator = add_arm("function-matched", "comparator", "matched_control", ["TEST-FN-C-A", "TEST-FN-C-B"])
    function_units = [
        {"unit_id": unit_id, "arm_id": arm_id, "initial_functional": True, "attrited": False, "excluded": False}
        for arm_id in (function_treated, function_comparator) for unit_id in arm_units[arm_id]
    ]
    document["evidence_ledger"]["tissue_function"] = {
        "status": "sufficient_for_research_evidence", "provenance": provenance(),
        "design": {"mode": "parallel_independent", "description": "TEST-ONLY disjoint physiological treated/comparator allocation."},
        "treated_arm_ids": [function_treated], "comparator_arm_ids": [function_comparator],
        "endpoint_id": "TEST-physiology", "endpoint_description": "TEST-ONLY prespecified native tissue-specific physiological endpoint, not chromatin/clocks/RNA/surrogates.",
        "endpoint_prespecified": True, "exposure_duration_time_units": 10, "follow_up_duration_time_units": 30, "units": function_units,
        "limitations": "TEST-ONLY native physiological values are not restoration or efficacy.",
    }
    durability_units = [
        {"unit_id": row["unit_id"], "arm_id": row["arm_id"], "initial_functional": True, "attrited": False, "excluded": False,
         "nonresponse": False, "rebound": False, "loss_of_function": False, "outcomes_inapplicable": False}
        for row in function_units
    ]
    document["evidence_ledger"]["post_withdrawal_durability"] = {
        "status": "sufficient_for_research_evidence", "provenance": provenance(),
        "design": {"mode": "parallel_independent", "description": "TEST-ONLY declared washout and prespecified parallel schedule."},
        "treated_arm_ids": [function_treated], "comparator_arm_ids": [function_comparator],
        "endpoint_id": "TEST-physiology", "endpoint_description": document["evidence_ledger"]["tissue_function"]["endpoint_description"],
        "endpoint_prespecified": True, "washout_declared": True, "washout_duration_time_units": 5, "follow_up_duration_time_units": 40,
        "schedule": {"prespecified": True, "required_times": [35, 40], "final_required_horizon": 40, "description": "TEST-ONLY positive-washout schedule with every required time and the final horizon."},
        "rebound_definition": {"prespecified": True, "description": "TEST-ONLY rebound declaration; no biological validation."}, "units": durability_units,
        "limitations": "TEST-ONLY horizon coverage is accounting, never durable function or rejuvenation.",
    }
    for arm_id in (function_treated, function_comparator):
        for unit_index in range(2):
            add_observation(FUNCTION_DOMAIN, "TEST-physiology", "baseline", 0, arm_id, unit_index, assay_by_role["physiology"])
            add_observation(FUNCTION_DOMAIN, "TEST-physiology", "final", 30, arm_id, unit_index, assay_by_role["physiology"])
            add_observation(DURABILITY_DOMAIN, "TEST-physiology", "post_withdrawal", 35, arm_id, unit_index, assay_by_role["physiology"])
            add_observation(DURABILITY_DOMAIN, "TEST-physiology", "post_withdrawal", 40, arm_id, unit_index, assay_by_role["physiology"])
    return document


def paired_terminal_document():
    """Valid paired function/durability fixture used for n and replay tests."""
    document = measured_document()
    paired_units = ["TEST-FN-T-A", "TEST-FN-T-B"]
    comparator = next(arm for arm in document["arms"] if arm["arm_id"] == "TEST-arm-function-matched")
    for index, pu_id in enumerate(comparator["perturbation_unit_ids"]):
        perturbation_unit = next(item for item in document["perturbation_units"] if item["perturbation_unit_id"] == pu_id)
        perturbation_unit["unit_id"] = paired_units[index]
    for key in ("tissue_function", "post_withdrawal_durability"):
        entry = document["evidence_ledger"][key]
        entry["design"]["mode"] = "paired_within_unit"
        comparator_rows = [row for row in entry["units"] if row["arm_id"] == comparator["arm_id"]]
        for row, unit_id in zip(comparator_rows, paired_units, strict=True):
            row["unit_id"] = unit_id
    return document


def not_assessed_pathology():
    return {
        "status": "not_assessed", "provenance": provenance(), "direct_empirical": False, "direct_measurement": False,
        "organs": [{"organ_id": organ, **{outcome: None for outcome in empirical.OUTCOME_NAMES}} for organ in ("TEST-brain", "TEST-liver")],
    }


def valid_exclusion_document():
    """Complete-looking valid exclusion control with two covered controls left."""
    document = measured_document()
    comparator = next(arm for arm in document["arms"] if arm["arm_id"] == "TEST-arm-onc-hazard")
    unit_id = "TEST-ONC-C-C"
    document["independent_units"].append({"unit_id": unit_id, "cell_type_id": "TEST-animal", "provenance": provenance()})
    perturbation_id = "TEST-ONC-C-C-perturbation"
    pu_id = "TEST-ONC-C-C-PU"
    document["perturbations"].append({"perturbation_id": perturbation_id, "description": "TEST-ONLY valid exclusion allocation."})
    document["perturbation_units"].append({"perturbation_unit_id": pu_id, "unit_id": unit_id, "perturbation_id": perturbation_id, "kind": "longitudinal_series"})
    comparator["perturbation_unit_ids"].append(pu_id)
    excluded = copy.deepcopy(next(item for item in document["evidence_ledger"]["oncogenic_outcomes"]["animals"] if item["arm_id"] == comparator["arm_id"]))
    excluded.update(unit_id=unit_id, surviving=False, early_death=False, necropsied=False, excluded=True, final=not_assessed_pathology())
    document["evidence_ledger"]["oncogenic_outcomes"]["animals"].append(excluded)
    return document


def lexically_divergent_pu_document():
    """PU IDs sort opposite to their distinct perturbation IDs."""
    document = valid_exclusion_document()
    ordered = sorted(document["perturbation_units"], key=lambda item: item["perturbation_unit_id"])
    perturbations = []
    count = len(ordered)
    for index, perturbation_unit in enumerate(ordered):
        perturbation_id = f"TEST-LEX-perturbation-{count - index:04d}"
        perturbation_unit["perturbation_id"] = perturbation_id
        perturbations.append({"perturbation_id": perturbation_id, "description": "TEST-ONLY lexically divergent identity."})
    document["perturbations"] = perturbations
    return document


def permute_object_keys(value, *, reverse=False):
    if isinstance(value, dict):
        return {key: permute_object_keys(value[key], reverse=reverse) for key in sorted(value, reverse=reverse)}
    if isinstance(value, list):
        return [permute_object_keys(item, reverse=reverse) for item in value]
    return value


def reverse_arrays(value):
    if isinstance(value, dict):
        return {key: reverse_arrays(child) for key, child in value.items()}
    if isinstance(value, list):
        return [reverse_arrays(child) for child in reversed(value)]
    return value


class ChromatinMultiomicEmpiricalChecks(unittest.TestCase):
    def test_complete_measured_looking_fixture_is_research_review_only(self):
        report = assess_chromatin_multiomic_empirical_input(measured_document())
        self.assertEqual(set(report["evidence_gates"]), set(empirical.EMPIRICAL_DOMAINS))
        for gate in report["evidence_gates"].values():
            self.assertEqual(gate["evidence_status"], "measured_complete_for_research_evidence", gate["blocking_reasons"])
            self.assertTrue(gate["gate_passed_for_research_evidence"])
            self.assertEqual(gate["blocking_reasons"], [])
        self.assertTrue(report["research_completeness"]["gate_passed_for_research_evidence"])
        self.assertEqual(report["research_completeness"]["human_review_status"], "eligible_for_scoped_human_review")
        self.assertTrue(report["evidence_gates"][TRANSCRIPTION_DOMAIN]["subgates"]["rna"]["gate_passed_for_research_evidence"])
        self.assertTrue(report["evidence_gates"][TRANSCRIPTION_DOMAIN]["subgates"]["translation_or_protein"]["gate_passed_for_research_evidence"])
        self.assertTrue(all(value is False for value in report["readiness"].values()))
        self.assertTrue(all(gate["claim_supported"] is False for gate in report["biological_and_clinical_claim_gates"].values()))
        self.assertEqual(empirical._validate_emitted_report(copy.deepcopy(report)), report)

    def test_committed_demo_is_synthetic_not_assessed_and_never_measured_complete(self):
        report = assess_chromatin_multiomic_empirical_input(synthetic_document())
        self.assertEqual(report["evidence_gates"][CHROMATIN_STATE_DOMAIN]["evidence_status"], "synthetic_only")
        for domain in empirical.EMPIRICAL_DOMAINS[1:]:
            self.assertEqual(report["evidence_gates"][domain]["evidence_status"], "not_assessed")
            self.assertFalse(report["evidence_gates"][domain]["gate_passed_for_research_evidence"])
        self.assertFalse(report["research_completeness"]["gate_passed_for_research_evidence"])
        self.assertTrue(all(value is False for value in report["readiness"].values()))

    def test_recursive_reorder_and_native_forgery_fail_closed(self):
        first = assess_chromatin_multiomic_empirical_input(measured_document())
        second = assess_chromatin_multiomic_empirical_input(reverse_arrays(measured_document()))
        self.assertEqual(first, second)
        raw = encode_chromatin_multiomic_empirical(first)
        self.assertEqual(raw, encode_chromatin_multiomic_empirical(second))
        forged = copy.deepcopy(first)
        forged["evidence_gates"][CHROMATIN_STATE_DOMAIN]["gate_passed_for_research_evidence"] = False
        with self.assertRaisesRegex(ValueError, "native identities"):
            empirical._validate_emitted_report(forged)
        forged = copy.deepcopy(first)
        forged["readiness"]["clinical_ready"] = True
        with self.assertRaisesRegex(ValueError, "native identities"):
            empirical._validate_emitted_report(forged)
        paired = paired_terminal_document()
        self.assertEqual(
            encode_chromatin_multiomic_empirical(assess_chromatin_multiomic_empirical_input(paired)),
            encode_chromatin_multiomic_empirical(assess_chromatin_multiomic_empirical_input(reverse_arrays(paired))),
        )

    def test_pu_identity_order_survives_key_permutation_and_json_roundtrip(self):
        document = lexically_divergent_pu_document()
        variants = (
            document,
            permute_object_keys(document),
            reverse_arrays(document),
            reverse_arrays(permute_object_keys(document, reverse=True)),
        )
        raw_reports = []
        for variant in variants:
            report = assess_chromatin_multiomic_empirical_input(variant)
            self.assertTrue(report["research_completeness"]["gate_passed_for_research_evidence"])
            self.assertEqual(report["research_completeness"]["human_review_status"], "eligible_for_scoped_human_review")
            self.assertTrue(all(value is False for value in report["readiness"].values()))
            self.assertTrue(all(gate["claim_supported"] is False for gate in report["biological_and_clinical_claim_gates"].values()))
            empirical._validate_emitted_report(copy.deepcopy(report))
            roundtripped = json.loads(json.dumps(report, sort_keys=True))
            self.assertEqual(empirical._validate_emitted_report(roundtripped), report)
            raw_reports.append(encode_chromatin_multiomic_empirical(report))
        self.assertTrue(all(raw == raw_reports[0] for raw in raw_reports[1:]))

    def gate(self, document, domain):
        return assess_chromatin_multiomic_empirical_input(document)["evidence_gates"][domain]

    def test_one_donor_many_libraries_and_split_one_per_arm_never_reach_two(self):
        document = measured_document()
        chromatin_pus = {
            pu_id
            for arm in document["arms"] if arm["arm_id"].startswith("TEST-arm-chromatin_state-")
            for pu_id in arm["perturbation_unit_ids"]
        }
        for perturbation_unit in document["perturbation_units"]:
            if perturbation_unit["perturbation_unit_id"] in chromatin_pus and perturbation_unit["unit_id"] == "TEST-U-B":
                perturbation_unit["unit_id"] = "TEST-U-A"
                perturbation_unit["kind"] = "library"
        gate = self.gate(document, CHROMATIN_STATE_DOMAIN)
        self.assertFalse(gate["gate_passed_for_research_evidence"])
        self.assertTrue(any("fewer than two independent units" in reason for reason in gate["blocking_reasons"]))

        document = measured_document()
        treated = next(arm for arm in document["arms"] if arm["arm_id"] == "TEST-arm-chromatin_state-treated")
        comparator = next(arm for arm in document["arms"] if arm["arm_id"] == "TEST-arm-chromatin_state-mock")
        retained = {treated["perturbation_unit_ids"][0], comparator["perturbation_unit_ids"][1]}
        removed = (set(treated["perturbation_unit_ids"] + comparator["perturbation_unit_ids"])) - retained
        treated["perturbation_unit_ids"] = [treated["perturbation_unit_ids"][0]]
        comparator["perturbation_unit_ids"] = [comparator["perturbation_unit_ids"][1]]
        document["perturbation_units"] = [item for item in document["perturbation_units"] if item["perturbation_unit_id"] not in removed]
        document["observations"] = [item for item in document["observations"] if item["perturbation_unit_id"] not in removed]
        document["evidence_ledger"]["chromatin_state"]["design"]["mode"] = "parallel_independent"
        gate = self.gate(document, CHROMATIN_STATE_DOMAIN)
        self.assertFalse(gate["gate_passed_for_research_evidence"])
        self.assertGreaterEqual(sum("fewer than two independent units" in reason for reason in gate["blocking_reasons"]), 2)

    def test_unknown_and_invalid_fraction_denominators_fail_closed(self):
        document = measured_document()
        target = next(item for item in document["observations"] if item["feature_id"] == "TEST-off-lineage")
        target["numerator"] = None
        target["denominator"] = None
        gate = self.gate(document, LINEAGE_DOMAIN)
        self.assertFalse(gate["gate_passed_for_research_evidence"])
        self.assertTrue(any("assessed denominator" in reason for reason in gate["blocking_reasons"]))
        document = measured_document()
        target = next(item for item in document["observations"] if item["feature_id"] == "TEST-off-lineage")
        target["numerator"] = 101
        with self.assertRaisesRegex(ValueError, "cannot exceed denominator"):
            assess_chromatin_multiomic_empirical_input(document)

    def test_missing_required_features_qc_and_cell_composition_block_only_relevant_domains(self):
        document = measured_document()
        document["evidence_ledger"]["chromatin_state"]["required_feature_ids"].remove("TEST-H3K9me3")
        report = assess_chromatin_multiomic_empirical_input(document)
        self.assertFalse(report["evidence_gates"][CHROMATIN_STATE_DOMAIN]["gate_passed_for_research_evidence"])
        self.assertIn("missing role", json.dumps(report["evidence_gates"][CHROMATIN_STATE_DOMAIN]["blocking_reasons"]))
        self.assertTrue(report["evidence_gates"][OFF_TARGET_DOMAIN]["gate_passed_for_research_evidence"])
        document = measured_document()
        document["qc_records"] = [item for item in document["qc_records"] if item["kind"] != "FRiP"]
        gate = self.gate(document, CHROMATIN_STATE_DOMAIN)
        self.assertFalse(gate["gate_passed_for_research_evidence"])
        self.assertIn("FRiP", json.dumps(gate["blocking_reasons"]))
        document = measured_document()
        document["evidence_ledger"]["lineage_specificity"]["cell_composition_handling"]["method"] = "not_assessed"
        report = assess_chromatin_multiomic_empirical_input(document)
        self.assertFalse(report["evidence_gates"][LINEAGE_DOMAIN]["gate_passed_for_research_evidence"])
        self.assertTrue(report["evidence_gates"][FUNCTION_DOMAIN]["gate_passed_for_research_evidence"])

    def test_rna_only_subgate_and_unlinked_multiomics_are_distinct(self):
        document = measured_document()
        document["evidence_ledger"]["transcriptional_translational_effects"]["required_translation_or_protein_feature_ids"] = []
        gate = self.gate(document, TRANSCRIPTION_DOMAIN)
        self.assertFalse(gate["gate_passed_for_research_evidence"])
        self.assertTrue(gate["subgates"]["rna"]["gate_passed_for_research_evidence"])
        self.assertFalse(gate["subgates"]["translation_or_protein"]["gate_passed_for_research_evidence"])

        document = measured_document()
        protein_observations = [item for item in document["observations"] if item["feature_id"] == "TEST-protein"]
        for index, observation in enumerate(protein_observations):
            pu_id = f"TEST-unlinked-protein-PU-{index}"
            perturbation_id = f"TEST-unlinked-protein-perturbation-{index}"
            document["perturbations"].append({"perturbation_id": perturbation_id, "description": "TEST-ONLY unlinked aliquot."})
            document["perturbation_units"].append({
                "perturbation_unit_id": pu_id, "unit_id": observation["unit_id"] if "unit_id" in observation else next(
                    item["unit_id"] for item in document["perturbation_units"] if item["perturbation_unit_id"] == observation["perturbation_unit_id"]
                ),
                "perturbation_id": perturbation_id, "kind": "library",
            })
            arm = next(item for item in document["arms"] if item["arm_id"] == observation["arm_id"])
            arm["perturbation_unit_ids"].append(pu_id)
            observation["perturbation_unit_id"] = pu_id
        gate = self.gate(document, TRANSCRIPTION_DOMAIN)
        self.assertFalse(gate["gate_passed_for_research_evidence"])
        self.assertIn("not linked to the other layer", json.dumps(gate["blocking_reasons"]))

        # The same separate libraries become valid only through an explicit
        # within-independent-unit link containing both native layers.
        pu_units = {item["perturbation_unit_id"]: item["unit_id"] for item in document["perturbation_units"]}
        rna_observations = [item for item in document["observations"] if item["feature_id"] == "TEST-RNA"]
        for index, protein in enumerate(protein_observations):
            protein_unit = pu_units[protein["perturbation_unit_id"]]
            rna = next(item for item in rna_observations if (
                item["arm_id"] == protein["arm_id"] and item["phase"] == protein["phase"] and pu_units[item["perturbation_unit_id"]] == protein_unit
            ))
            group_id = f"TEST-valid-within-unit-link-{index}"
            document["multiomic_links"].append({
                "link_group_id": group_id, "unit_id": protein_unit,
                "perturbation_unit_ids": [rna["perturbation_unit_id"], protein["perturbation_unit_id"]],
                "design": "paired_within_independent_unit",
            })
            rna["link_group_id"] = group_id
            protein["link_group_id"] = group_id
        self.assertTrue(self.gate(document, TRANSCRIPTION_DOMAIN)["gate_passed_for_research_evidence"])
        with mock.patch.object(empirical, "MAX_MULTIOMIC_LINKS", 0), self.assertRaisesRegex(ValueError, "multiomic_links exceeds 0"):
            assess_chromatin_multiomic_empirical_input(document)

    def test_parallel_overlap_comparator_label_only_and_batch_arm_confounding(self):
        document = measured_document()
        document["evidence_ledger"]["chromatin_state"]["design"]["mode"] = "parallel_independent"
        gate = self.gate(document, CHROMATIN_STATE_DOMAIN)
        self.assertFalse(gate["gate_passed_for_research_evidence"])
        self.assertIn("overlap independent-unit allocation", json.dumps(gate["blocking_reasons"]))
        document = measured_document()
        document["evidence_ledger"]["chromatin_state"]["comparator_arm_ids"] = []
        gate = self.gate(document, CHROMATIN_STATE_DOMAIN)
        self.assertFalse(gate["gate_passed_for_research_evidence"])
        self.assertIn("text label alone", json.dumps(gate["blocking_reasons"]))

        document = measured_document()
        document["batches"].extend([
            {"batch_id": "TEST-treated-seq", "role": "sequencing", "description": "TEST-ONLY treated-only sequencing batch."},
            {"batch_id": "TEST-comparator-seq", "role": "sequencing", "description": "TEST-ONLY comparator-only sequencing batch."},
        ])
        for observation in document["observations"]:
            if observation["domain"] == CHROMATIN_STATE_DOMAIN:
                replacement = "TEST-treated-seq" if observation["arm_id"].endswith("treated") else "TEST-comparator-seq"
                observation["batch_ids"] = ["TEST-shared-culture", replacement]
        gate = self.gate(document, CHROMATIN_STATE_DOMAIN)
        self.assertFalse(gate["gate_passed_for_research_evidence"])
        self.assertIn("perfectly confounded sequencing", json.dumps(gate["blocking_reasons"]))

    def test_synthetic_observation_under_measured_assay_cannot_be_laundered(self):
        document = measured_document()
        target = next(item for item in document["observations"] if item["domain"] == CHROMATIN_STATE_DOMAIN)
        target["provenance"] = provenance("synthetic")
        report = assess_chromatin_multiomic_empirical_input(document)
        gate = report["evidence_gates"][CHROMATIN_STATE_DOMAIN]
        self.assertEqual(gate["evidence_status"], "synthetic_only")
        self.assertFalse(gate["gate_passed_for_research_evidence"])
        self.assertIn("cannot launder", json.dumps(gate["blocking_reasons"]))
        self.assertTrue(report["evidence_gates"][OFF_TARGET_DOMAIN]["gate_passed_for_research_evidence"])

    def test_on_target_and_sequence_level_only_never_satisfy_off_target_domain(self):
        for role, assay_kind in (("on_target_locus", "chromatin_off_target"), ("sequence_level_only", "sequence_level_only")):
            document = measured_document()
            feature = next(item for item in document["features"] if item["feature_id"] == "TEST-off-target-locus")
            feature["role"] = role
            if assay_kind == "sequence_level_only":
                assay = next(item for item in document["assays"] if item["assay_id"] == "TEST-assay-chromatin_off_target")
                assay["kind"] = assay_kind
                with self.assertRaisesRegex(ValueError, "incompatible with native assay kind"):
                    assess_chromatin_multiomic_empirical_input(document)
                continue
            gate = self.gate(document, OFF_TARGET_DOMAIN)
            self.assertFalse(gate["gate_passed_for_research_evidence"])
            self.assertIn("cannot satisfy", json.dumps(gate["blocking_reasons"]))

    def test_paired_function_and_durability_units_never_double_n(self):
        report = assess_chromatin_multiomic_empirical_input(paired_terminal_document())
        for domain in (FUNCTION_DOMAIN, DURABILITY_DOMAIN):
            self.assertTrue(report["evidence_gates"][domain]["gate_passed_for_research_evidence"], report["evidence_gates"][domain]["blocking_reasons"])
            self.assertEqual(report["domain_summaries"][domain]["initial_denominator"], 2)
            self.assertEqual(report["domain_summaries"][domain]["final_denominator"], 2)

    def test_attrition_exclusion_overlap_and_early_horizon_points(self):
        document = measured_document()
        row = document["evidence_ledger"]["tissue_function"]["units"][0]
        row["attrited"] = True
        row["excluded"] = True
        report = assess_chromatin_multiomic_empirical_input(document)
        self.assertEqual(report["domain_summaries"][FUNCTION_DOMAIN]["terminal_category_overlap_unit_count"], 1)
        self.assertFalse(report["evidence_gates"][FUNCTION_DOMAIN]["gate_passed_for_research_evidence"])
        document = measured_document()
        for observation in document["observations"]:
            if observation["domain"] == DURABILITY_DOMAIN:
                observation["time"] = 1 if observation["time"] == 35 else 40
        gate = self.gate(document, DURABILITY_DOMAIN)
        self.assertFalse(gate["gate_passed_for_research_evidence"])
        self.assertIn("prespecified required times", json.dumps(gate["blocking_reasons"]))

    def test_attrited_rebound_not_applicable_is_not_unknown(self):
        document = measured_document()
        row = document["evidence_ledger"]["post_withdrawal_durability"]["units"][0]
        unit_id = row["unit_id"]
        row.update(attrited=True, excluded=False, nonresponse=None, rebound=None, loss_of_function=None, outcomes_inapplicable=True)
        # Remove the attrited unit's observations by its structured arm/unit allocation.
        pu_ids = {pu["perturbation_unit_id"] for pu in document["perturbation_units"] if pu["unit_id"] == unit_id}
        document["observations"] = [item for item in document["observations"] if not (item["domain"] == DURABILITY_DOMAIN and item["perturbation_unit_id"] in pu_ids)]
        report = assess_chromatin_multiomic_empirical_input(document)
        summary = report["domain_summaries"][DURABILITY_DOMAIN]
        accounting = next(item for item in summary["unit_measurement_accounting"] if item["unit_id"] == unit_id)
        self.assertFalse(accounting["unknown_disposition"])
        self.assertEqual(summary["rebound_not_applicable_unit_count"], 1)
        self.assertFalse(report["evidence_gates"][DURABILITY_DOMAIN]["gate_passed_for_research_evidence"])

    def test_missing_treated_necropsy_and_early_death_retention(self):
        document = measured_document()
        row = next(item for item in document["evidence_ledger"]["oncogenic_outcomes"]["animals"] if item["arm_id"] == "TEST-arm-onc-treated")
        row["necropsied"] = False
        report = assess_chromatin_multiomic_empirical_input(document)
        self.assertLess(report["domain_summaries"][ONCOGENIC_DOMAIN]["treated_final_necropsied_unit_count"], 2)
        self.assertFalse(report["evidence_gates"][ONCOGENIC_DOMAIN]["gate_passed_for_research_evidence"])
        document = measured_document()
        row = document["evidence_ledger"]["oncogenic_outcomes"]["animals"][0]
        row.update(surviving=False, early_death=True, necropsied=False)
        report = assess_chromatin_multiomic_empirical_input(document)
        self.assertIn("Early-death", json.dumps(report["evidence_gates"][ONCOGENIC_DOMAIN]["blocking_reasons"]))
        self.assertFalse(report["evidence_gates"][ONCOGENIC_DOMAIN]["gate_passed_for_research_evidence"])
        document = measured_document()
        row = document["evidence_ledger"]["oncogenic_outcomes"]["animals"][0]
        row.update(surviving=False, early_death=False, necropsied=False, excluded=True)
        report = assess_chromatin_multiomic_empirical_input(document)
        self.assertIn("final outcomes must be null for excluded", json.dumps(report["evidence_gates"][ONCOGENIC_DOMAIN]["blocking_reasons"]))
        self.assertFalse(report["evidence_gates"][ONCOGENIC_DOMAIN]["gate_passed_for_research_evidence"])

    def test_independent_unit_provenance_propagates_to_every_affected_domain(self):
        cases = (
            (CHROMATIN_STATE_DOMAIN, "TEST-U-A"), (OFF_TARGET_DOMAIN, "TEST-U-A"),
            (TRANSCRIPTION_DOMAIN, "TEST-U-A"), (LINEAGE_DOMAIN, "TEST-U-A"),
            (ONCOGENIC_DOMAIN, "TEST-ONC-T-A"), (FUNCTION_DOMAIN, "TEST-FN-T-A"),
            (DURABILITY_DOMAIN, "TEST-FN-T-A"),
        )
        for domain, unit_id in cases:
            for kind in (("synthetic", "derived", "model") if domain == CHROMATIN_STATE_DOMAIN else ("synthetic",)):
                with self.subTest(domain=domain, kind=kind):
                    document = measured_document()
                    unit = next(item for item in document["independent_units"] if item["unit_id"] == unit_id)
                    unit["provenance"] = provenance(kind)
                    report = assess_chromatin_multiomic_empirical_input(document)
                    affected = [domain]
                    if domain == FUNCTION_DOMAIN:
                        affected.append(DURABILITY_DOMAIN)
                    for affected_domain in affected:
                        gate = report["evidence_gates"][affected_domain]
                        self.assertFalse(gate["gate_passed_for_research_evidence"])
                        self.assertEqual(gate["evidence_status"], "synthetic_only" if kind == "synthetic" else "inferred_only")
                        self.assertIn("independent unit", json.dumps(gate["blocking_reasons"]))
                        self.assertIn("cannot launder unit provenance", json.dumps(gate["blocking_reasons"]))
                    assessment = next(item for item in report["independent_unit_assessments"] if item["domain"] == domain and item["unit_id"] == unit_id)
                    self.assertEqual(assessment["empirical_status"], "synthetic_declared" if kind == "synthetic" else "inferred_only")
                    self.assertNotEqual(report["research_completeness"]["human_review_status"], "eligible_for_scoped_human_review")

    def test_oncogenic_exact_itt_allocation_non_dosed_and_parallel_requirement(self):
        document = measured_document()
        unit_id = "TEST-ONC-T-C"
        document["independent_units"].append({"unit_id": unit_id, "cell_type_id": "TEST-animal", "provenance": provenance()})
        treated = next(arm for arm in document["arms"] if arm["arm_id"] == "TEST-arm-onc-treated")
        perturbation_id = "TEST-ONC-T-C-perturbation"
        pu_id = "TEST-ONC-T-C-PU"
        document["perturbations"].append({"perturbation_id": perturbation_id, "description": "TEST-ONLY omitted ITT allocation."})
        document["perturbation_units"].append({"perturbation_unit_id": pu_id, "unit_id": unit_id, "perturbation_id": perturbation_id, "kind": "longitudinal_series"})
        treated["perturbation_unit_ids"].append(pu_id)
        report = assess_chromatin_multiomic_empirical_input(document)
        summary = report["domain_summaries"][ONCOGENIC_DOMAIN]
        self.assertEqual(summary["animal_accounting"]["structured_arm_allocation_count"], 5)
        self.assertEqual(summary["animal_accounting"]["missing_itt_unit_arm_row_count"], 1)
        self.assertFalse(report["evidence_gates"][ONCOGENIC_DOMAIN]["gate_passed_for_research_evidence"])
        self.assertIn("exactly equal structured arm allocation", json.dumps(report["evidence_gates"][ONCOGENIC_DOMAIN]["blocking_reasons"]))

        document = measured_document()
        row = next(item for item in document["evidence_ledger"]["oncogenic_outcomes"]["animals"] if item["arm_id"] == "TEST-arm-onc-treated")
        row.update(dosed=False, necropsied=False, initial=not_assessed_pathology(), final=not_assessed_pathology())
        report = assess_chromatin_multiomic_empirical_input(document)
        self.assertFalse(report["evidence_gates"][ONCOGENIC_DOMAIN]["gate_passed_for_research_evidence"])
        self.assertIn("final non-excluded required treated/comparator/hazard", json.dumps(report["evidence_gates"][ONCOGENIC_DOMAIN]["blocking_reasons"]))
        document = measured_document()
        row = next(item for item in document["evidence_ledger"]["oncogenic_outcomes"]["animals"] if item["arm_id"] == "TEST-arm-onc-treated")
        row.update(dosed=False, initial=not_assessed_pathology())
        gate = self.gate(document, ONCOGENIC_DOMAIN)
        self.assertTrue(gate["gate_passed_for_research_evidence"], gate["blocking_reasons"])
        document = measured_document()
        document["evidence_ledger"]["oncogenic_outcomes"]["design"]["mode"] = "paired_within_unit"
        with self.assertRaisesRegex(ValueError, "must be parallel_independent"):
            assess_chromatin_multiomic_empirical_input(document)

    def test_valid_oncogenic_exclusion_is_inapplicable_and_denominator_bounded(self):
        report = assess_chromatin_multiomic_empirical_input(valid_exclusion_document())
        gate = report["evidence_gates"][ONCOGENIC_DOMAIN]
        self.assertTrue(gate["gate_passed_for_research_evidence"], gate["blocking_reasons"])
        self.assertEqual(gate["evidence_status"], "measured_complete_for_research_evidence")
        self.assertEqual(report["domain_summaries"][ONCOGENIC_DOMAIN]["animal_accounting"]["excluded"], 1)
        self.assertFalse(report["evidence_gates"][ONCOGENIC_DOMAIN]["blocking_reasons"])

    def test_temporal_required_times_distinct_windows_and_positive_washout(self):
        document = measured_document()
        for observation in document["observations"]:
            if observation["domain"] == DURABILITY_DOMAIN and observation["time"] == 35:
                observation["time"] = 1
        gate = self.gate(document, DURABILITY_DOMAIN)
        self.assertFalse(gate["gate_passed_for_research_evidence"])
        self.assertIn("prespecified required times", json.dumps(gate["blocking_reasons"]))
        document = measured_document()
        for observation in document["observations"]:
            if observation["domain"] == DURABILITY_DOMAIN and observation["time"] == 35:
                observation["time"] = 40
        gate = self.gate(document, DURABILITY_DOMAIN)
        self.assertFalse(gate["gate_passed_for_research_evidence"])
        self.assertIn("distinct direct measured timestamps", json.dumps(gate["blocking_reasons"]))
        for final_time in (10, 999):
            document = measured_document()
            for observation in document["observations"]:
                if observation["domain"] == FUNCTION_DOMAIN and observation["phase"] == "final":
                    observation["time"] = final_time
            gate = self.gate(document, FUNCTION_DOMAIN)
            self.assertFalse(gate["gate_passed_for_research_evidence"])
            self.assertIn("declared final follow-up horizon", json.dumps(gate["blocking_reasons"]))
        document = measured_document()
        for observation in document["observations"]:
            if observation["domain"] == DURABILITY_DOMAIN and observation["time"] == 35:
                observation["time"] = 34
        gate = self.gate(document, DURABILITY_DOMAIN)
        self.assertFalse(gate["gate_passed_for_research_evidence"])
        self.assertIn("function-final-plus-washout", json.dumps(gate["blocking_reasons"]))

    def test_qc_requires_permissible_native_assay_kind(self):
        for assay_kind in ("RNA", "translation_or_protein", "pathology"):
            document = measured_document()
            assay_id = f"TEST-unrelated-{assay_kind}"
            document["assays"].append({
                "assay_id": assay_id, "kind": assay_kind, "cell_type_id": "TEST-somatic-cell", "provenance": provenance(),
                "direct_empirical": True, "direct_measurement": True, "description": "TEST-ONLY unrelated QC assay.",
            })
            next(item for item in document["qc_records"] if item["kind"] == "TSS_enrichment")["assay_id"] = assay_id
            with self.subTest(assay_kind=assay_kind), self.assertRaisesRegex(ValueError, "incompatible with native assay kind"):
                assess_chromatin_multiomic_empirical_input(document)
        document = measured_document()
        next(item for item in document["qc_records"] if item["kind"] == "off_target_coverage_qc")["assay_id"] = "TEST-assay-ATAC"
        with self.assertRaisesRegex(ValueError, "incompatible with native assay kind"):
            assess_chromatin_multiomic_empirical_input(document)
        document = measured_document()
        next(item for item in document["assays"] if item["assay_id"] == "TEST-assay-ATAC")["kind"] = "snATAC"
        self.assertTrue(self.gate(document, CHROMATIN_STATE_DOMAIN)["gate_passed_for_research_evidence"])

    def test_second_treated_arm_cannot_hide_batch_confounding(self):
        document = measured_document()
        source_arm = next(arm for arm in document["arms"] if arm["arm_id"] == "TEST-arm-chromatin_state-treated")
        arm_id = "TEST-arm-chromatin_state-second-treated"
        perturbation_id = "TEST-second-treated-perturbation"
        document["perturbations"].append({"perturbation_id": perturbation_id, "description": "TEST-ONLY second treated arm."})
        pu_map = {}
        pu_ids = []
        for index, unit_id in enumerate(("TEST-U-A", "TEST-U-B")):
            pu_id = f"TEST-second-treated-PU-{index}"
            pu_map[index] = pu_id
            pu_ids.append(pu_id)
            document["perturbation_units"].append({"perturbation_unit_id": pu_id, "unit_id": unit_id, "perturbation_id": perturbation_id, "kind": "longitudinal_series"})
        document["arms"].append({"arm_id": arm_id, "role": "treated", "comparator_kind": None, "perturbation_unit_ids": pu_ids, "description": "TEST-ONLY second treated arm with isolated batches."})
        document["batches"].extend([
            {"batch_id": "TEST-second-culture", "role": "culture", "description": "TEST-ONLY second-arm culture."},
            {"batch_id": "TEST-second-seq", "role": "sequencing", "description": "TEST-ONLY second-arm sequencing."},
        ])
        for index in range(2):
            source_pu = source_arm["perturbation_unit_ids"][index]
            for original in [item for item in document["observations"] if item["arm_id"] == source_arm["arm_id"] and item["perturbation_unit_id"] == source_pu]:
                observation = copy.deepcopy(original)
                observation["observation_id"] += "-second-treated"
                observation["arm_id"] = arm_id
                observation["perturbation_unit_id"] = pu_map[index]
                observation["batch_ids"] = ["TEST-second-culture", "TEST-second-seq"]
                document["observations"].append(observation)
        document["evidence_ledger"]["chromatin_state"]["treated_arm_ids"].append(arm_id)
        gate = self.gate(document, CHROMATIN_STATE_DOMAIN)
        self.assertFalse(gate["gate_passed_for_research_evidence"])
        self.assertIn(f"{arm_id}", json.dumps(gate["blocking_reasons"]))
        self.assertIn("perfectly confounded culture", json.dumps(gate["blocking_reasons"]))
        self.assertIn("perfectly confounded sequencing", json.dumps(gate["blocking_reasons"]))

    def test_durability_outcome_classifications_are_consistent_but_not_efficacy(self):
        document = measured_document()
        for row in document["evidence_ledger"]["post_withdrawal_durability"]["units"]:
            row["nonresponse"] = True
        report = assess_chromatin_multiomic_empirical_input(document)
        self.assertTrue(report["evidence_gates"][DURABILITY_DOMAIN]["gate_passed_for_research_evidence"])
        self.assertEqual(report["domain_summaries"][DURABILITY_DOMAIN]["nonresponse_count"], 4)
        self.assertFalse(report["readiness"]["durable_tissue_function_established"])
        document = measured_document()
        document["evidence_ledger"]["post_withdrawal_durability"]["units"][0].update(nonresponse=True, rebound=True)
        gate = self.gate(document, DURABILITY_DOMAIN)
        self.assertFalse(gate["gate_passed_for_research_evidence"])
        self.assertIn("contradictory nonresponse plus rebound/loss", json.dumps(gate["blocking_reasons"]))
        document = measured_document()
        document["evidence_ledger"]["post_withdrawal_durability"]["units"][0]["rebound"] = True
        report = assess_chromatin_multiomic_empirical_input(document)
        self.assertTrue(report["evidence_gates"][DURABILITY_DOMAIN]["gate_passed_for_research_evidence"])
        self.assertEqual(report["domain_summaries"][DURABILITY_DOMAIN]["rebound_count"], 1)
        self.assertFalse(report["readiness"]["durable_tissue_function_established"])

    def test_off_target_and_transcription_hazard_control_cannot_substitute(self):
        for domain, key, label in ((OFF_TARGET_DOMAIN, "off_target_chromatin_changes", "mock"), (TRANSCRIPTION_DOMAIN, "transcriptional_translational_effects", "matched")):
            document = measured_document()
            arm = next(item for item in document["arms"] if item["arm_id"] == f"TEST-arm-{key}-{label}")
            arm["comparator_kind"] = "hazard_control"
            gate = self.gate(document, domain)
            self.assertFalse(gate["gate_passed_for_research_evidence"])
            self.assertIn("hazard control cannot substitute", json.dumps(gate["blocking_reasons"]))

    def test_nested_null_identifier_fuzz_native_and_cli_fail_closed(self):
        mutations = (
            ("feature_id", []), ("feature_id", None), ("assay_id", []), ("domain", []),
            ("perturbation_unit_id", []), ("arm_id", None), ("cell_type_id", []), ("link_group_id", []),
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for index, (field, value) in enumerate(mutations):
                document = measured_document()
                document["observations"][0][field] = value
                with self.subTest(field=field, value=value):
                    with self.assertRaises(ValueError):
                        assess_chromatin_multiomic_empirical_input(document)
                    dataset = root / f"fuzz-{index}.json"
                    target = root / f"fuzz-output-{index}" / "report.json"
                    dataset.write_bytes(encoded(document))
                    with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught:
                        main(["assess-chromatin-evidence", "--dataset", str(dataset), "--out", str(target)])
                    self.assertEqual(caught.exception.code, 2)
                    self.assertEqual(stdout.getvalue(), "")
                    self.assertNotIn("Traceback", stderr.getvalue())
                    self.assertFalse(target.exists())
            report = assess_chromatin_multiomic_empirical_input(measured_document())
            report["observations"][0]["feature_id"] = []
            with self.assertRaises(ValueError):
                empirical._validate_emitted_report(report)

    def test_graph_wide_combination_budget_precedes_cartesian_materialization(self):
        document = synthetic_document()
        document["independent_units"] = [{"unit_id": "GRAPH-U", "cell_type_id": "GRAPH-CT", "provenance": provenance()}]
        document["features"] = [item for item in document["features"] if item["role"] == "physiology_endpoint"]
        feature_ids = []
        for index in range(511):
            feature_id = f"GRAPH-feature-{index}"
            feature_ids.append(feature_id)
            document["features"].append({"feature_id": feature_id, "domain": OFF_TARGET_DOMAIN, "role": "off_target_locus", "description": "TEST-ONLY graph budget feature."})
        arm_ids = []
        for index in range(128):
            perturbation_id = f"GRAPH-perturbation-{index}"
            pu_id = f"GRAPH-PU-{index}"
            arm_id = f"GRAPH-arm-{index}"
            arm_ids.append(arm_id)
            document["perturbations"].append({"perturbation_id": perturbation_id, "description": "TEST-ONLY graph budget perturbation."})
            document["perturbation_units"].append({"perturbation_unit_id": pu_id, "unit_id": "GRAPH-U", "perturbation_id": perturbation_id, "kind": "library"})
            document["arms"].append({"arm_id": arm_id, "role": "treated", "comparator_kind": None, "perturbation_unit_ids": [pu_id], "description": "TEST-ONLY graph budget arm."})
        entry = document["evidence_ledger"]["off_target_chromatin_changes"]
        entry.update(treated_arm_ids=arm_ids, required_feature_ids=feature_ids, required_cell_type_ids=[f"GRAPH-cell-{index}" for index in range(512)])
        with self.assertRaisesRegex(ValueError, "pre-materialization budget"):
            assess_chromatin_multiomic_empirical_input(document)
        with mock.patch.object(empirical, "MAX_REQUIRED_COMBINATIONS_PER_DOMAIN", 1), self.assertRaisesRegex(ValueError, "pre-materialization budget"):
            assess_chromatin_multiomic_empirical_input(measured_document())
        with mock.patch.object(empirical, "MAX_BLOCKING_REASONS", 1), self.assertRaisesRegex(ValueError, "blocking-reason budget"):
            assess_chromatin_multiomic_empirical_input(synthetic_document())

    def test_strict_json_depth_size_huge_numbers_and_resource_caps(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "input.json"
            for raw in (b'{"schema_id":1,"schema_id":2}', b'{"x":NaN}', b'{"x":Infinity}', b'{"x":1e9999}', b'\xff{}', b'[' * 10000 + b']' * 10000):
                path.write_bytes(raw)
                with self.subTest(raw=raw[:30]), self.assertRaises(ValueError):
                    load_chromatin_multiomic_empirical_input(path)
            path.write_bytes(b" " * 100)
            with mock.patch.object(empirical, "MAX_INPUT_BYTES", 10), self.assertRaisesRegex(ValueError, "exceeds 10 bytes"):
                load_chromatin_multiomic_empirical_input(path)
        for constant, limit in (
            ("MAX_UNITS", 1), ("MAX_PERTURBATION_UNITS", 1), ("MAX_ARMS", 1), ("MAX_FEATURES", 1),
            ("MAX_ASSAYS", 1), ("MAX_BATCHES", 1), ("MAX_OBSERVATIONS", 1), ("MAX_OBSERVATIONS_PER_UNIT", 1),
            ("MAX_QC_RECORDS", 1), ("MAX_ANIMAL_UNITS", 1), ("MAX_FUNCTION_UNITS", 1),
        ):
            with self.subTest(constant=constant), mock.patch.object(empirical, constant, limit), self.assertRaises(ValueError):
                assess_chromatin_multiomic_empirical_input(measured_document())
        document = measured_document()
        document["observations"][0]["time"] = 10 ** 400
        with self.assertRaisesRegex(ValueError, "finite"):
            assess_chromatin_multiomic_empirical_input(document)
        with mock.patch.object(empirical, "MAX_OUTPUT_BYTES", 20), self.assertRaisesRegex(ValueError, "serialized bytes"):
            encode_chromatin_multiomic_empirical({"payload": "x" * 100})

    def test_cli_stdout_file_replay_no_clobber_and_malformed_no_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            dataset = root / "dataset.json"
            dataset.write_bytes(encoded(measured_document()))
            outputs = []
            for name in ("first.json", "second.json"):
                target = root / name
                with redirect_stdout(io.StringIO()) as stdout:
                    result = main(["assess-chromatin-evidence", "--dataset", str(dataset), "--out", str(target)])
                self.assertEqual(result, 0)
                self.assertEqual(target.read_bytes(), stdout.getvalue().encode("utf-8"))
                outputs.append(target.read_bytes())
            self.assertEqual(outputs[0], outputs[1])
            original = (root / "first.json").read_bytes()
            with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught:
                main(["assess-chromatin-evidence", "--dataset", str(dataset), "--out", str(root / "first.json")])
            self.assertEqual(caught.exception.code, 2)
            self.assertEqual(stdout.getvalue(), "")
            self.assertIn("append-only", stderr.getvalue())
            self.assertNotIn("Traceback", stderr.getvalue())
            self.assertEqual((root / "first.json").read_bytes(), original)
            racing = root / "racing.json"
            racing.write_bytes(b"preserve")
            with mock.patch("baseevidence.cli._write_exclusive", side_effect=FileExistsError("race")), redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                main(["assess-chromatin-evidence", "--dataset", str(dataset), "--out", str(racing)])
            self.assertEqual(racing.read_bytes(), b"preserve")
            malformed = root / "malformed.json"
            malformed.write_bytes(b'{"x":NaN}')
            absent = root / "absent" / "report.json"
            with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit):
                main(["assess-chromatin-evidence", "--dataset", str(malformed), "--out", str(absent)])
            self.assertEqual(stdout.getvalue(), "")
            self.assertNotIn("Traceback", stderr.getvalue())
            self.assertFalse(absent.exists())
            huge = measured_document()
            huge["observations"][0]["time"] = 10 ** 400
            huge_dataset = root / "huge.json"
            huge_dataset.write_bytes(encoded(huge))
            huge_output = root / "huge-output" / "report.json"
            with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught:
                main(["assess-chromatin-evidence", "--dataset", str(huge_dataset), "--out", str(huge_output)])
            self.assertEqual(caught.exception.code, 2)
            self.assertEqual(stdout.getvalue(), "")
            self.assertNotIn("Traceback", stderr.getvalue())
            self.assertFalse(huge_output.exists())

    def test_demo_cli_hash_is_deterministic_and_native_values_remain_native(self):
        first = encode_chromatin_multiomic_empirical(assess_chromatin_multiomic_empirical_input(synthetic_document()))
        second = encode_chromatin_multiomic_empirical(assess_chromatin_multiomic_empirical_input(reverse_arrays(synthetic_document())))
        self.assertEqual(first, second)
        self.assertEqual(hashlib.sha256(first).hexdigest(), hashlib.sha256(second).hexdigest())
        report = assess_chromatin_multiomic_empirical_input(measured_document())
        observation = report["observations"][0]
        self.assertEqual(observation["native_unit"], "TEST-ONLY-native-unit")
        self.assertFalse(report["inference_boundaries"]["cross_assay_values_normalized_or_compared"])
        self.assertFalse(report["inference_boundaries"]["population_effects_inferred"])


if __name__ == "__main__":
    unittest.main()
