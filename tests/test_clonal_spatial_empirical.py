import copy
import hashlib
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from baseevidence import clonal_spatial_empirical as empirical
from baseevidence.cli import main
from baseevidence.clonal_spatial_empirical import (
    CLONE_CELL_DOMAIN,
    DURABILITY_DOMAIN,
    FUNCTION_DOMAIN,
    ONCOGENIC_DOMAIN,
    REGIONAL_SAMPLING_DOMAIN,
    assess_clonal_spatial_empirical_input,
    encode_clonal_spatial_empirical,
    load_clonal_spatial_empirical_input,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
DEMO_PATH = REPO_ROOT / "examples" / "clonal_spatial_empirical_demo.json"


def encoded(document):
    return (json.dumps(document, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")


def synthetic_document():
    return json.loads(DEMO_PATH.read_text(encoding="utf-8"))


def measured_document():
    """TEST-ONLY declared measured-looking fixture; entirely invented and unverified."""
    document = synthetic_document()
    document["dataset_id"] = "TEST-ONLY-DECLARED-MEASURED-LOOKING-UNVERIFIED"
    document["provenance"]["record_kind"] = "measured"
    document["provenance"]["source_description"] = "TEST-ONLY declared measured-looking fixture; wholly synthetic and unverified, not real data."
    for key in ("clonal_spatial", "oncogenic_outcomes", "tissue_function", "post_withdrawal_durability"):
        document["evidence_ledger"][key]["provenance"]["record_kind"] = "measured"
        document["evidence_ledger"][key]["provenance"]["source_description"] = "TEST-ONLY declared measured-looking domain; no real biological records."
    for assay in document["assays"][:2]:
        assay["provenance"]["record_kind"] = "measured"
        assay["provenance"]["source_description"] = "TEST-ONLY declared direct assay metadata; no real assay exists."
        assay["measurement_kind"] = "direct_measurement"
        assay["source_kind"] = "direct_empirical"
    return document


def reverse_arrays(value):
    if isinstance(value, dict):
        return {key: reverse_arrays(child) for key, child in value.items()}
    if isinstance(value, list):
        return [reverse_arrays(child) for child in reversed(value)]
    return value


class ClonalSpatialEmpiricalChecks(unittest.TestCase):
    def test_complete_declared_measured_fixture_is_research_completeness_only(self):
        report = assess_clonal_spatial_empirical_input(measured_document())
        self.assertEqual(report["schema_id"], empirical.SCHEMA_ID)
        self.assertTrue(report["research_completeness"]["gate_passed_for_research_evidence"])
        self.assertEqual(report["research_completeness"]["evidence_status"], "measured_complete_for_research_evidence")
        self.assertEqual(set(report["evidence_gates"]), set(empirical.EMPIRICAL_DOMAINS))
        for gate in report["evidence_gates"].values():
            self.assertEqual(gate["evidence_status"], "measured_complete_for_research_evidence")
            self.assertTrue(gate["gate_passed_for_research_evidence"])
            self.assertEqual(gate["blocking_reasons"], [])
        self.assertTrue(all(value is False for value in report["readiness"].values()))
        self.assertTrue(all(gate["claim_supported"] is False for gate in report["biological_and_clinical_claim_gates"].values()))
        for key in ("timepoints_are_independent_units", "simulator_output_promoted_to_empirical", "pooled_population_prevalence_established", "pooled_population_prevalence_estimated"):
            self.assertIs(report["inference_boundaries"][key], False)
            self.assertIs(report["input_summary"][key], False)
        self.assertFalse(report["inference_boundaries"]["simulation_models_rerun"])
        self.assertNotIn("empirical_assessments_rerun", report["inference_boundaries"])
        self.assertEqual(report["biological_validation_status"], "not_established_by_this_tool")
        self.assertEqual(report["scope_provenance"], "declared_unverified")
        self.assertFalse(report["scope_authenticated"])

        repeated = measured_document()
        first_unit = repeated["evidence_ledger"]["clonal_spatial"]["independent_units"][0]
        later = copy.deepcopy(first_unit["observations"][0])
        later["time"] = 1
        later["regions"][0]["other_measurements"][0]["measurement_id"] = "TEST-ONLY-repeated-native-measurement-A"
        first_unit["observations"].append(later)
        repeated_report = assess_clonal_spatial_empirical_input(repeated)
        self.assertEqual(repeated_report["input_summary"]["independent_clonal_unit_count"], 2)
        self.assertEqual(repeated_report["input_summary"]["clonal_observation_count"], 3)
        self.assertFalse(repeated_report["inference_boundaries"]["timepoints_are_independent_units"])

    def test_exact_regional_109_and_unit_113_sample_lod_bookkeeping(self):
        report = assess_clonal_spatial_empirical_input(measured_document())
        observation = report["clonal_spatial_empirical"]["unit_evidence"][0]["observations"][0]
        regional = observation["regions"][0]["clone_cell_counts"][0]
        self.assertEqual(regional["sample_non_detection_upper_bound_cells"], 109)
        self.assertEqual(regional["sample_non_detection_upper_bound_status"], "computed_zero_direct_measurement")
        self.assertEqual(observation["sample_non_detection_upper_bound_cells"], 113)
        self.assertEqual(observation["sample_non_detection_upper_bound_status"], "computed_zero_direct_measurement")
        self.assertFalse(observation["population_absence_established"])
        self.assertFalse(observation["non_detection_is_absence"])
        self.assertFalse(report["readiness"]["true_spatial_extent_established"])
        self.assertFalse(report["input_summary"]["pooled_population_prevalence_estimated"])

    def test_lod_one_missing_fields_detected_zero_sample_and_all_unresolved(self):
        document = measured_document()
        for assay in document["assays"][:2]:
            assay["lod_clone_cells"] = 1
        report = assess_clonal_spatial_empirical_input(document)
        observation = report["clonal_spatial_empirical"]["unit_evidence"][0]["observations"][0]
        self.assertEqual(observation["regions"][0]["clone_cell_counts"][0]["sample_non_detection_upper_bound_cells"], 100)
        self.assertEqual(observation["sample_non_detection_upper_bound_cells"], 100)

        document = measured_document()
        for assay in document["assays"][:2]:
            assay["lod_clone_cells"] = 1
        for unit in document["evidence_ledger"]["clonal_spatial"]["independent_units"]:
            observation_input = unit["observations"][0]
            for region in observation_input["regions"]:
                region["unresolved_cells"] = 0
                region["resolved_other_cells"] = region["total_sampled_cells"]
            observation_input["unresolved_cells"] = 0
            observation_input["resolved_other_cells"] = observation_input["total_sampled_cells"]
        observation = assess_clonal_spatial_empirical_input(document)["clonal_spatial_empirical"]["unit_evidence"][0]["observations"][0]
        self.assertEqual(observation["regions"][0]["clone_cell_counts"][0]["sample_non_detection_upper_bound_cells"], 0)
        self.assertEqual(observation["sample_non_detection_upper_bound_cells"], 0)
        self.assertFalse(observation["population_absence_established"])
        self.assertFalse(observation["non_detection_is_absence"])

        document = measured_document()
        document["assays"][0]["lod_status"] = "not_assessed"
        document["assays"][0]["lod_clone_cells"] = None
        observation = assess_clonal_spatial_empirical_input(document)["clonal_spatial_empirical"]["unit_evidence"][0]["observations"][0]
        self.assertEqual(observation["regions"][0]["clone_cell_counts"][0]["sample_non_detection_upper_bound_status"], "missing_lod")
        self.assertIsNone(observation["regions"][0]["clone_cell_counts"][0]["sample_non_detection_upper_bound_cells"])
        self.assertIsNone(observation["sample_non_detection_upper_bound_cells"])

        for field, status in (("total_sampled_cells", "missing_total_sampled_cells"), ("unresolved_cells", "missing_unresolved_cells")):
            document = measured_document()
            document["evidence_ledger"]["clonal_spatial"]["independent_units"][0]["observations"][0]["regions"][0][field] = None
            observation = assess_clonal_spatial_empirical_input(document)["clonal_spatial_empirical"]["unit_evidence"][0]["observations"][0]
            self.assertEqual(observation["regions"][0]["clone_cell_counts"][0]["sample_non_detection_upper_bound_status"], status)
            self.assertIsNone(observation["sample_non_detection_upper_bound_cells"])

        document = measured_document()
        unit = document["evidence_ledger"]["clonal_spatial"]["independent_units"][0]
        region = unit["observations"][0]["regions"][0]
        region["clone_cell_counts"][0]["count"] = 1
        region["resolved_other_cells"] = 899
        unit["observations"][0]["resolved_other_cells"] = 1399
        observation = assess_clonal_spatial_empirical_input(document)["clonal_spatial_empirical"]["unit_evidence"][0]["observations"][0]
        self.assertEqual(observation["regions"][0]["clone_cell_counts"][0]["sample_non_detection_upper_bound_status"], "detected")
        self.assertIsNone(observation["sample_non_detection_upper_bound_cells"])

        document = measured_document()
        unit = document["evidence_ledger"]["clonal_spatial"]["independent_units"][0]
        region = unit["observations"][0]["regions"][0]
        region.update(total_sampled_cells=0, unresolved_cells=0, resolved_other_cells=0)
        unit["observations"][0].update(total_sampled_cells=500, unresolved_cells=0, resolved_other_cells=500)
        observation = assess_clonal_spatial_empirical_input(document)["clonal_spatial_empirical"]["unit_evidence"][0]["observations"][0]
        self.assertEqual(observation["regions"][0]["clone_cell_counts"][0]["sample_non_detection_upper_bound_status"], "zero_sample")
        self.assertEqual(observation["sample_non_detection_upper_bound_status"], "zero_sample")
        zero_report = assess_clonal_spatial_empirical_input(document)
        self.assertEqual(zero_report["evidence_gates"][CLONE_CELL_DOMAIN]["evidence_status"], "insufficient")
        self.assertFalse(zero_report["evidence_gates"][CLONE_CELL_DOMAIN]["gate_passed_for_research_evidence"])
        self.assertFalse(report["readiness"]["clinical_ready"])

        document = measured_document()
        for unit in document["evidence_ledger"]["clonal_spatial"]["independent_units"]:
            observation_input = unit["observations"][0]
            for region in observation_input["regions"]:
                region["unresolved_cells"] = region["total_sampled_cells"]
                region["resolved_other_cells"] = 0
            observation_input["unresolved_cells"] = observation_input["total_sampled_cells"]
            observation_input["resolved_other_cells"] = 0
        observation = assess_clonal_spatial_empirical_input(document)["clonal_spatial_empirical"]["unit_evidence"][0]["observations"][0]
        self.assertEqual(observation["regions"][0]["clone_cell_counts"][0]["sample_non_detection_upper_bound_cells"], 1000)
        self.assertFalse(observation["population_absence_established"])

    def test_partition_off_by_one_regional_unit_mismatch_and_null_partitions(self):
        document = measured_document()
        document["evidence_ledger"]["clonal_spatial"]["independent_units"][0]["observations"][0]["regions"][0]["resolved_other_cells"] = 901
        with self.assertRaisesRegex(ValueError, "partition does not conserve"):
            assess_clonal_spatial_empirical_input(document)
        document = measured_document()
        document["evidence_ledger"]["clonal_spatial"]["independent_units"][0]["observations"][0]["total_sampled_cells"] = 1501
        with self.assertRaisesRegex(ValueError, "does not sum to the unit"):
            assess_clonal_spatial_empirical_input(document)
        document = measured_document()
        document["evidence_ledger"]["clonal_spatial"]["independent_units"][0]["observations"][0]["regions"][0]["unresolved_cells"] = None
        report = assess_clonal_spatial_empirical_input(document)
        self.assertEqual(report["evidence_gates"][REGIONAL_SAMPLING_DOMAIN]["evidence_status"], "insufficient")
        self.assertFalse(report["evidence_gates"][REGIONAL_SAMPLING_DOMAIN]["gate_passed_for_research_evidence"])

    def test_missing_and_duplicate_regions_clones_units_and_assays(self):
        document = measured_document()
        del document["evidence_ledger"]["clonal_spatial"]["independent_units"][0]["observations"][0]["regions"][1]
        report = assess_clonal_spatial_empirical_input(document)
        self.assertTrue(any(gap["status"] == "missing_region" and gap["region_id"] == "SYNTHETIC-region-B" for gap in report["clonal_spatial_empirical"]["gaps"]))
        self.assertFalse(report["evidence_gates"][CLONE_CELL_DOMAIN]["gate_passed_for_research_evidence"])

        document = measured_document()
        document["evidence_ledger"]["clonal_spatial"]["independent_units"][0]["observations"][0]["regions"][0]["clone_cell_counts"] = []
        report = assess_clonal_spatial_empirical_input(document)
        self.assertTrue(any(gap["status"] == "missing_clone" for gap in report["clonal_spatial_empirical"]["gaps"]))
        self.assertEqual(report["clonal_spatial_empirical"]["unit_evidence"][0]["observations"][0]["sample_non_detection_upper_bound_status"], "incomplete_required_clone_set")
        self.assertIsNone(report["clonal_spatial_empirical"]["unit_evidence"][0]["observations"][0]["sample_non_detection_upper_bound_cells"])

        mutations = (
            lambda d: d["evidence_ledger"]["clonal_spatial"]["independent_units"].append(copy.deepcopy(d["evidence_ledger"]["clonal_spatial"]["independent_units"][0])),
            lambda d: d["evidence_ledger"]["clonal_spatial"]["independent_units"][0]["observations"][0]["regions"].append(copy.deepcopy(d["evidence_ledger"]["clonal_spatial"]["independent_units"][0]["observations"][0]["regions"][0])),
            lambda d: d["evidence_ledger"]["clonal_spatial"]["independent_units"][0]["observations"][0]["regions"][0]["clone_cell_counts"].append(copy.deepcopy(d["evidence_ledger"]["clonal_spatial"]["independent_units"][0]["observations"][0]["regions"][0]["clone_cell_counts"][0])),
            lambda d: d["assays"].append(copy.deepcopy(d["assays"][0])),
            lambda d: d["evidence_ledger"]["clonal_spatial"]["independent_units"][0]["observations"].append(copy.deepcopy(d["evidence_ledger"]["clonal_spatial"]["independent_units"][0]["observations"][0])),
        )
        for mutate in mutations:
            document = measured_document()
            mutate(document)
            with self.subTest(mutate=mutate), self.assertRaisesRegex(ValueError, "duplicate|unique"):
                assess_clonal_spatial_empirical_input(document)

    def test_direct_derived_model_inference_and_synthetic_complete_are_distinct(self):
        direct = assess_clonal_spatial_empirical_input(measured_document())
        self.assertEqual(direct["evidence_gates"][CLONE_CELL_DOMAIN]["evidence_status"], "measured_complete_for_research_evidence")
        document = measured_document()
        for assay in document["assays"][:2]:
            assay["measurement_kind"] = "derived_measurement"
            assay["source_kind"] = "derived_empirical"
        derived = assess_clonal_spatial_empirical_input(document)
        self.assertEqual(derived["evidence_gates"][CLONE_CELL_DOMAIN]["evidence_status"], "inferred_only")
        self.assertFalse(derived["evidence_gates"][CLONE_CELL_DOMAIN]["gate_passed_for_research_evidence"])
        self.assertTrue(all(item["empirical_status"] == "inferred_only" for item in derived["clonal_spatial_empirical"]["unit_evidence"][0]["observations"][0]["regions"][0]["clone_cell_counts"]))

        synthetic = assess_clonal_spatial_empirical_input(synthetic_document())
        self.assertEqual(synthetic["evidence_gates"][CLONE_CELL_DOMAIN]["evidence_status"], "synthetic_only")
        self.assertFalse(synthetic["evidence_gates"][CLONE_CELL_DOMAIN]["gate_passed_for_research_evidence"])
        self.assertTrue(all(item["empirical_status"] == "synthetic_declared" for item in synthetic["clonal_spatial_empirical"]["unit_evidence"][0]["observations"][0]["regions"][0]["clone_cell_counts"]))
        self.assertFalse(synthetic["inference_boundaries"]["simulator_output_promoted_to_empirical"])
        self.assertFalse(synthetic["research_completeness"]["gate_passed_for_research_evidence"])
        self.assertEqual(synthetic["research_completeness"]["evidence_status"], "synthetic_only")

        document = measured_document()
        document["evidence_ledger"]["clonal_spatial"]["status"] = "not_assessed"
        document["evidence_ledger"]["clonal_spatial"]["independent_units"] = []
        missing = assess_clonal_spatial_empirical_input(document)
        self.assertEqual(missing["evidence_gates"][CLONE_CELL_DOMAIN]["evidence_status"], "not_assessed")

    def test_other_native_measurements_never_enter_cell_partition(self):
        report = assess_clonal_spatial_empirical_input(measured_document())
        native = report["evidence_ledger"]["clonal_spatial"]["independent_units"][0]["observations"][0]["regions"][0]["other_measurements"][0]
        self.assertIn("not cells", native["native_value_text"])
        self.assertEqual(report["clonal_spatial_empirical"]["unit_evidence"][0]["observations"][0]["regions"][0]["clone_cell_counts"][0]["count"], 0)
        self.assertIn("never converted", json.dumps(report["nonclaims"]))

    def test_oncogenic_cohort_conservation_and_pathology_denominators(self):
        document = measured_document()
        animal = document["evidence_ledger"]["oncogenic_outcomes"]["animals"][0]
        animal.update(surviving=None, necropsied=False)
        animal["final"] = {key: None for key in animal["final"]}
        report = assess_clonal_spatial_empirical_input(document)
        self.assertEqual(report["evidence_gates"][ONCOGENIC_DOMAIN]["evidence_status"], "insufficient")
        self.assertIn("Enrolled units do not equal", json.dumps(report["evidence_gates"][ONCOGENIC_DOMAIN]["blocking_reasons"]))

        document = measured_document()
        second = document["evidence_ledger"]["oncogenic_outcomes"]["animals"][1]
        second.update(surviving=False, early_death=True, necropsied=False)
        second["final"] = {key: None for key in second["final"]}
        report = assess_clonal_spatial_empirical_input(document)
        accounting = report["oncogenic_outcome_summary"]["animal_accounting"]
        self.assertEqual(accounting["early_deaths"], 1)
        self.assertEqual(report["oncogenic_outcome_summary"]["final_denominator"], 1)
        self.assertFalse(report["evidence_gates"][ONCOGENIC_DOMAIN]["gate_passed_for_research_evidence"])

        document = measured_document()
        excluded = document["evidence_ledger"]["oncogenic_outcomes"]["animals"][1]
        excluded.update(dosed=False, surviving=False, early_death=False, necropsied=False, excluded=True)
        excluded["initial"] = {key: None for key in excluded["initial"]}
        excluded["final"] = {key: None for key in excluded["final"]}
        report = assess_clonal_spatial_empirical_input(document)
        self.assertEqual(report["oncogenic_outcome_summary"]["animal_accounting"]["excluded"], 1)
        self.assertEqual(report["oncogenic_outcome_summary"]["initial_denominator"], 1)
        self.assertEqual(report["oncogenic_outcome_summary"]["final_denominator"], 1)
        self.assertFalse(report["evidence_gates"][ONCOGENIC_DOMAIN]["gate_passed_for_research_evidence"])

        document = measured_document()
        document["evidence_ledger"]["oncogenic_outcomes"]["animals"][0]["excluded"] = True
        with self.assertRaisesRegex(ValueError, "final outcomes must be null"):
            assess_clonal_spatial_empirical_input(document)
        document = measured_document()
        document["evidence_ledger"]["oncogenic_outcomes"]["animals"][0]["necropsied"] = False
        with self.assertRaisesRegex(ValueError, "final outcomes must be null"):
            assess_clonal_spatial_empirical_input(document)
        document = measured_document()
        document["evidence_ledger"]["oncogenic_outcomes"]["animals"].append(copy.deepcopy(document["evidence_ledger"]["oncogenic_outcomes"]["animals"][0]))
        with self.assertRaisesRegex(ValueError, "duplicate enrolled"):
            assess_clonal_spatial_empirical_input(document)

    def test_oncogenic_explicit_true_counts_unknowns_and_complete_still_not_safety(self):
        document = measured_document()
        animal = document["evidence_ledger"]["oncogenic_outcomes"]["animals"][0]
        animal["initial"]["neoplasia"] = True
        animal["final"]["tumor"] = True
        report = assess_clonal_spatial_empirical_input(document)
        self.assertEqual(report["oncogenic_outcome_summary"]["initial_denominator"], 2)
        self.assertEqual(report["oncogenic_outcome_summary"]["final_denominator"], 2)
        self.assertEqual(report["oncogenic_outcome_summary"]["initial_neoplasia_count"], 1)
        self.assertEqual(report["oncogenic_outcome_summary"]["final_tumor_count"], 1)
        self.assertFalse(report["readiness"]["oncogenic_safety_established"])
        document = measured_document()
        document["evidence_ledger"]["oncogenic_outcomes"]["animals"][0]["final"]["tumor"] = None
        report = assess_clonal_spatial_empirical_input(document)
        self.assertEqual(report["oncogenic_outcome_summary"]["final_tumor_unknown_count"], 1)
        self.assertFalse(report["evidence_gates"][ONCOGENIC_DOMAIN]["gate_passed_for_research_evidence"])

    def test_oncogenic_disjoint_dispositions_and_dosed_final_coverage(self):
        document = measured_document()
        document["evidence_ledger"]["oncogenic_outcomes"]["animals"][0]["early_death"] = True
        with self.assertRaisesRegex(ValueError, "exactly one terminal disposition"):
            assess_clonal_spatial_empirical_input(document)

        document = measured_document()
        animal = document["evidence_ledger"]["oncogenic_outcomes"]["animals"][0]
        animal.update(surviving=False, early_death=False, excluded=False)
        with self.assertRaisesRegex(ValueError, "unclassified"):
            assess_clonal_spatial_empirical_input(document)

        document = measured_document()
        animals = document["evidence_ledger"]["oncogenic_outcomes"]["animals"]
        for index in range(2):
            extra = copy.deepcopy(animals[0])
            extra["unit_id"] = f"TEST-ONLY-dosed-not-necropsied-{index}"
            extra["necropsied"] = False
            extra["final"] = {key: None for key in extra["final"]}
            animals.append(extra)
        report = assess_clonal_spatial_empirical_input(document)
        accounting = report["oncogenic_outcome_summary"]["animal_accounting"]
        self.assertEqual(accounting["dosed"], 4)
        self.assertEqual(accounting["dosed_and_necropsied"], 2)
        self.assertEqual(report["oncogenic_outcome_summary"]["final_denominator"], 2)
        self.assertFalse(report["evidence_gates"][ONCOGENIC_DOMAIN]["gate_passed_for_research_evidence"])
        self.assertIn("Every non-excluded dosed animal", json.dumps(report["evidence_gates"][ONCOGENIC_DOMAIN]["blocking_reasons"]))

        document = measured_document()
        animals = document["evidence_ledger"]["oncogenic_outcomes"]["animals"]
        for animal in animals:
            animal["dosed"] = False
            animal["initial"] = {key: None for key in animal["initial"]}
        for index in range(2):
            extra = copy.deepcopy(animals[0])
            extra["unit_id"] = f"TEST-ONLY-dosed-treated-arm-{index}"
            extra.update(dosed=True, necropsied=False)
            extra["initial"] = {key: False for key in extra["initial"]}
            extra["final"] = {key: None for key in extra["final"]}
            animals.append(extra)
        report = assess_clonal_spatial_empirical_input(document)
        accounting = report["oncogenic_outcome_summary"]["animal_accounting"]
        self.assertEqual(accounting["dosed"], 2)
        self.assertEqual(accounting["necropsied"], 2)
        self.assertEqual(accounting["dosed_and_necropsied"], 0)
        self.assertFalse(report["evidence_gates"][ONCOGENIC_DOMAIN]["gate_passed_for_research_evidence"])

        document = measured_document()
        animal = document["evidence_ledger"]["oncogenic_outcomes"]["animals"][0]
        animal.update(surviving=None, necropsied=False)
        animal["final"] = {key: None for key in animal["final"]}
        report = assess_clonal_spatial_empirical_input(document)
        self.assertEqual(report["evidence_gates"][ONCOGENIC_DOMAIN]["evidence_status"], "insufficient")
        self.assertFalse(report["evidence_gates"][ONCOGENIC_DOMAIN]["gate_passed_for_research_evidence"])

    def test_function_endpoint_cohort_attrition_and_nulls(self):
        document = measured_document()
        document["evidence_ledger"]["tissue_function"]["units"][0]["final_functional"] = None
        report = assess_clonal_spatial_empirical_input(document)
        self.assertEqual(report["evidence_gates"][FUNCTION_DOMAIN]["evidence_status"], "insufficient")
        document = measured_document()
        unit = document["evidence_ledger"]["tissue_function"]["units"][0]
        unit.update(final_functional=None, attrited=True)
        report = assess_clonal_spatial_empirical_input(document)
        self.assertEqual(report["tissue_function_summary"]["attrition_count"], 1)
        self.assertFalse(report["evidence_gates"][FUNCTION_DOMAIN]["gate_passed_for_research_evidence"])
        document = measured_document()
        document["evidence_ledger"]["tissue_function"]["units"][0]["attrited"] = True
        with self.assertRaisesRegex(ValueError, "must be null for attrited"):
            assess_clonal_spatial_empirical_input(document)

    def test_function_terminal_categories_cannot_cancel_overlap_and_unclassified(self):
        document = measured_document()
        units = document["evidence_ledger"]["tissue_function"]["units"]
        units.extend([
            {
                "unit_id": "TEST-ONLY-overlapping-terminal-C",
                "initial_functional": True,
                "final_functional": None,
                "attrited": True,
                "excluded": True,
            },
            {
                "unit_id": "TEST-ONLY-unclassified-terminal-D",
                "initial_functional": True,
                "final_functional": None,
                "attrited": False,
                "excluded": False,
            },
        ])
        report = assess_clonal_spatial_empirical_input(document)
        summary = report["tissue_function_summary"]
        self.assertEqual(summary["final_denominator"], 2)
        self.assertEqual(summary["attrition_count"], 1)
        self.assertEqual(summary["excluded_count"], 1)
        self.assertEqual(summary["final_denominator"] + summary["attrition_count"] + summary["excluded_count"], 4)
        self.assertEqual(summary["terminal_category_overlap_unit_count"], 1)
        self.assertEqual(summary["unclassified_unit_count"], 1)
        self.assertEqual(report["evidence_gates"][FUNCTION_DOMAIN]["evidence_status"], "insufficient")
        self.assertFalse(report["evidence_gates"][FUNCTION_DOMAIN]["gate_passed_for_research_evidence"])

    def test_durability_requires_same_endpoint_two_ordered_in_window_measurements(self):
        document = measured_document()
        document["evidence_ledger"]["post_withdrawal_durability"]["endpoint_id"] = "different-endpoint"
        report = assess_clonal_spatial_empirical_input(document)
        self.assertEqual(report["evidence_gates"][DURABILITY_DOMAIN]["evidence_status"], "insufficient")
        document = measured_document()
        for unit in document["evidence_ledger"]["post_withdrawal_durability"]["units"]:
            unit["measurements"] = unit["measurements"][-1:]
        report = assess_clonal_spatial_empirical_input(document)
        self.assertFalse(report["evidence_gates"][DURABILITY_DOMAIN]["gate_passed_for_research_evidence"])
        self.assertIn("timestamps alone cannot pass", json.dumps(report["evidence_gates"][DURABILITY_DOMAIN]["blocking_reasons"]))
        document = measured_document()
        document["evidence_ledger"]["post_withdrawal_durability"]["units"][0]["measurements"].append(copy.deepcopy(document["evidence_ledger"]["post_withdrawal_durability"]["units"][0]["measurements"][0]))
        with self.assertRaisesRegex(ValueError, "distinct"):
            assess_clonal_spatial_empirical_input(document)
        document = measured_document()
        document["evidence_ledger"]["post_withdrawal_durability"]["units"][0]["measurements"][0]["time"] = 15
        with self.assertRaisesRegex(ValueError, "within the post-withdrawal window"):
            assess_clonal_spatial_empirical_input(document)
        document = measured_document()
        document["evidence_ledger"]["post_withdrawal_durability"]["units"][0]["rebound"] = True
        report = assess_clonal_spatial_empirical_input(document)
        self.assertEqual(report["post_withdrawal_durability_summary"]["rebound_count"], 1)
        self.assertFalse(report["readiness"]["durable_tissue_function_established"])

    def test_durability_null_outcomes_and_unknown_rebound_never_pass(self):
        document = measured_document()
        for unit in document["evidence_ledger"]["post_withdrawal_durability"]["units"]:
            for measurement in unit["measurements"]:
                measurement["functional"] = None
        report = assess_clonal_spatial_empirical_input(document)
        summary = report["post_withdrawal_durability_summary"]
        self.assertEqual(summary["final_denominator"], 0)
        self.assertEqual(summary["unknown_measurement_count"], 4)
        self.assertEqual(summary["minimum_post_withdrawal_measurements_per_unit"], 0)
        self.assertEqual(summary["unclassified_unit_count"], 2)
        self.assertEqual([row["assessed_measurement_count"] for row in summary["unit_measurement_accounting"]], [0, 0])
        self.assertFalse(report["evidence_gates"][DURABILITY_DOMAIN]["gate_passed_for_research_evidence"])

        document = measured_document()
        document["evidence_ledger"]["post_withdrawal_durability"]["units"][0]["rebound"] = None
        report = assess_clonal_spatial_empirical_input(document)
        self.assertEqual(report["post_withdrawal_durability_summary"]["assessed_units_with_unknown_rebound"], ["SYNTHETIC-function-unit-A"])
        self.assertFalse(report["evidence_gates"][DURABILITY_DOMAIN]["gate_passed_for_research_evidence"])

    def test_durability_declared_attrition_allows_two_complete_units(self):
        document = measured_document()
        document["evidence_ledger"]["post_withdrawal_durability"]["units"].append({
            "unit_id": "TEST-ONLY-fully-accounted-attrited-C",
            "initial_functional": True,
            "attrited": True,
            "excluded": False,
            "rebound": None,
            "measurements": [],
        })
        report = assess_clonal_spatial_empirical_input(document)
        summary = report["post_withdrawal_durability_summary"]
        self.assertEqual(summary["initial_denominator"], 3)
        self.assertEqual(summary["final_denominator"], 2)
        self.assertEqual(summary["attrition_count"], 1)
        self.assertEqual(summary["rebound_not_applicable_unit_count"], 1)
        self.assertEqual(summary["unknown_disposition_unit_count"], 0)
        self.assertEqual(summary["unclassified_unit_count"], 0)
        self.assertEqual(report["evidence_gates"][DURABILITY_DOMAIN]["evidence_status"], "measured_complete_for_research_evidence")
        self.assertTrue(report["evidence_gates"][DURABILITY_DOMAIN]["gate_passed_for_research_evidence"])
        self.assertFalse(report["readiness"]["durable_tissue_function_established"])

    def test_deterministic_input_reorder_strict_finite_encoding_and_report_validator(self):
        first = assess_clonal_spatial_empirical_input(measured_document())
        second = assess_clonal_spatial_empirical_input(reverse_arrays(measured_document()))
        self.assertEqual(first, second)
        raw = encode_clonal_spatial_empirical(first)
        self.assertTrue(raw.endswith(b"\n"))
        self.assertNotIn(b"NaN", raw)
        self.assertNotIn(b"Infinity", raw)
        self.assertEqual(json.loads(raw), first)
        self.assertEqual(empirical._validate_emitted_report(copy.deepcopy(first)), first)
        forged = copy.deepcopy(first)
        forged["evidence_gates"][CLONE_CELL_DOMAIN]["gate_passed_for_research_evidence"] = False
        with self.assertRaisesRegex(ValueError, "native identities"):
            empirical._validate_emitted_report(forged)
        forged = copy.deepcopy(first)
        forged["clonal_spatial_empirical"]["unit_evidence"][0]["observations"][0]["sample_non_detection_upper_bound_cells"] = 114
        with self.assertRaisesRegex(ValueError, "native identities"):
            empirical._validate_emitted_report(forged)
        with mock.patch.object(empirical, "MAX_OUTPUT_BYTES", 20), self.assertRaisesRegex(ValueError, "serialized bytes"):
            encode_clonal_spatial_empirical({"payload": "x" * 100})

    def test_strict_json_duplicate_nonfinite_utf8_depth_size_schema_and_unknown_fields(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "input.json"
            for raw in (b'{"schema_id":1,"schema_id":2}', b'{"x":NaN}', b'{"x":Infinity}', b'{"x":1e9999}', b'\xff{}', b'[' * 10000 + b']' * 10000):
                path.write_bytes(raw)
                with self.subTest(raw=raw[:30]), self.assertRaises(ValueError):
                    load_clonal_spatial_empirical_input(path)
            path.write_bytes(b' ' * 100)
            with mock.patch.object(empirical, "MAX_INPUT_BYTES", 10), self.assertRaisesRegex(ValueError, "exceeds 10 bytes"):
                load_clonal_spatial_empirical_input(path)
        for mutate in (
            lambda d: d.update(schema_id="wrong/1"),
            lambda d: d.update(unknown=True),
            lambda d: d["evidence_ledger"]["clonal_spatial"].update(unknown=True),
            lambda d: d.update(required_region_ids=[]),
        ):
            document = measured_document()
            mutate(document)
            with self.subTest(mutate=mutate), self.assertRaises(ValueError):
                assess_clonal_spatial_empirical_input(document)

    def test_collection_count_and_cell_count_caps_fail_closed(self):
        cases = (
            ("MAX_UNITS", 1),
            ("MAX_ASSAYS", 2),
            ("MAX_REGIONS", 1),
            ("MAX_TOTAL_OBSERVATIONS", 1),
            ("MAX_CELL_COUNT", 100),
            ("MAX_DURABILITY_MEASUREMENTS_PER_UNIT", 1),
            ("MAX_TOTAL_DURABILITY_MEASUREMENTS", 2),
            ("MAX_OTHER_MEASUREMENTS", 0),
        )
        for constant, limit in cases:
            with self.subTest(constant=constant), mock.patch.object(empirical, constant, limit), self.assertRaises(ValueError):
                assess_clonal_spatial_empirical_input(measured_document())

    def test_cli_bytes_stdout_malformed_no_output_and_exclusive_no_clobber(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            dataset = root / "dataset.json"
            dataset.write_bytes(encoded(measured_document()))
            first = root / "first.json"
            second = root / "second.json"
            outputs = []
            for target in (first, second):
                with redirect_stdout(io.StringIO()) as stdout:
                    result = main(["assess-clonal-evidence", "--dataset", str(dataset), "--out", str(target)])
                self.assertEqual(result, 0)
                self.assertEqual(target.read_bytes(), stdout.getvalue().encode("utf-8"))
                outputs.append(target.read_bytes())
            self.assertEqual(outputs[0], outputs[1])
            self.assertEqual(json.loads(outputs[0])["schema_id"], empirical.SCHEMA_ID)
            original = first.read_bytes()
            with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught:
                main(["assess-clonal-evidence", "--dataset", str(dataset), "--out", str(first)])
            self.assertEqual(caught.exception.code, 2)
            self.assertEqual(stdout.getvalue(), "")
            self.assertIn("append-only", stderr.getvalue())
            self.assertEqual(first.read_bytes(), original)
            racing = root / "racing.json"
            racing.write_bytes(b"preserve")
            with mock.patch("baseevidence.cli._write_exclusive", side_effect=FileExistsError("race")), redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                main(["assess-clonal-evidence", "--dataset", str(dataset), "--out", str(racing)])
            self.assertEqual(racing.read_bytes(), b"preserve")
            malformed = root / "malformed.json"
            malformed.write_bytes(b'{"x":NaN}')
            absent = root / "absent" / "report.json"
            with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                main(["assess-clonal-evidence", "--dataset", str(malformed), "--out", str(absent)])
            self.assertEqual(stdout.getvalue(), "")
            self.assertFalse(absent.exists())

    def test_cli_huge_duration_and_null_other_measurements_fail_cleanly(self):
        huge = measured_document()
        huge["evidence_ledger"]["oncogenic_outcomes"]["exposure_duration_time_units"] = 10**400
        null_other = measured_document()
        region = null_other["evidence_ledger"]["clonal_spatial"]["independent_units"][0]["observations"][0]["regions"][0]
        region["other_measurements"] = None
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for name, document, message in (
                ("huge-duration", huge, "finite nonnegative number"),
                ("null-other-measurements", null_other, "must be an array"),
            ):
                dataset = root / f"{name}.json"
                output = root / f"{name}-report.json"
                dataset.write_bytes(encoded(document))
                with (
                    self.subTest(name=name),
                    redirect_stdout(io.StringIO()) as stdout,
                    redirect_stderr(io.StringIO()) as stderr,
                    self.assertRaises(SystemExit) as caught,
                ):
                    main(["assess-clonal-evidence", "--dataset", str(dataset), "--out", str(output)])
                self.assertEqual(caught.exception.code, 2)
                self.assertEqual(stdout.getvalue(), "")
                self.assertNotIn("Traceback", stderr.getvalue())
                self.assertIn(message, stderr.getvalue())
                self.assertFalse(output.exists())

    def test_mixed_provenance_blocks_regional_sampling_gate_and_status_agree(self):
        for record_kind, measurement_kind, source_kind, expected in (
            ("synthetic", "model_inference", "simulator", "synthetic_only"),
            ("measured", "derived_measurement", "derived_empirical", "inferred_only"),
        ):
            document = measured_document()
            assay = document["assays"][0]
            assay["provenance"]["record_kind"] = record_kind
            assay["measurement_kind"] = measurement_kind
            assay["source_kind"] = source_kind
            report = assess_clonal_spatial_empirical_input(document)
            gate = report["evidence_gates"][REGIONAL_SAMPLING_DOMAIN]
            self.assertEqual(gate["evidence_status"], expected)
            self.assertFalse(gate["gate_passed_for_research_evidence"])
            self.assertTrue(any("not direct measured evidence" in reason for reason in gate["blocking_reasons"]))

    def test_durability_early_measurements_cannot_cover_declared_horizon(self):
        document = measured_document()
        for unit in document["evidence_ledger"]["post_withdrawal_durability"]["units"]:
            for measurement, time in zip(unit["measurements"], (1, 2), strict=True):
                measurement["time"] = time
        report = assess_clonal_spatial_empirical_input(document)
        gate = report["evidence_gates"][DURABILITY_DOMAIN]
        self.assertFalse(gate["gate_passed_for_research_evidence"])
        self.assertTrue(any("final horizon" in reason for reason in gate["blocking_reasons"]))

    def test_committed_demo_is_visibly_synthetic_and_deterministic(self):
        document = load_clonal_spatial_empirical_input(DEMO_PATH)
        self.assertIn("SYNTHETIC", document["dataset_id"])
        self.assertEqual(document["provenance"]["record_kind"], "synthetic")
        first = encode_clonal_spatial_empirical(assess_clonal_spatial_empirical_input(document))
        second = encode_clonal_spatial_empirical(assess_clonal_spatial_empirical_input(reverse_arrays(document)))
        self.assertEqual(first, second)
        self.assertEqual(hashlib.sha256(first).hexdigest(), hashlib.sha256(second).hexdigest())
        self.assertFalse(json.loads(first)["research_completeness"]["gate_passed_for_research_evidence"])


if __name__ == "__main__":
    unittest.main()
