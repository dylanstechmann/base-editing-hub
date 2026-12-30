import copy
import io
import json
import math
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from baseevidence.cli import main
from baseevidence.epigenetic_calibration import (
    INPUT_SCHEMA_ID,
    MAX_INPUT_BYTES,
    MAX_OBSERVATIONS_PER_SERIES,
    MAX_OUTPUT_BYTES,
    MAX_SERIES,
    SCHEMA_ID,
    calibrate_epigenetic_dynamics_input,
    encode_epigenetic_calibration,
    load_epigenetic_calibration_input,
)

DEMO_PATH = Path(__file__).resolve().parents[1] / "examples" / "epigenetic_calibration_demo.json"


def make_input():
    # Every fixture is explicitly synthetic; no AI-generated record is labeled measured.
    return json.loads(DEMO_PATH.read_text(encoding="utf-8"))


def one_series_document():
    document = make_input()
    document["axes"] = document["axes"][:1]
    document["series"] = document["series"][:1]
    document["evidence_ledger"]["chromatin_longitudinal"] = document["evidence_ledger"]["chromatin_longitudinal"][:1]
    return document


def replace_observations(document, observations, *, start=None, end=None):
    series = document["series"][0]
    start = observations[0]["time"] if start is None else start
    end = observations[-1]["time"] if end is None else end
    series["window"]["start_time"] = start
    series["window"]["end_time"] = end
    series["initial_conditions"]["reference_value"] = observations[0]["value"]
    series["observations"] = copy.deepcopy(observations)
    return document


def exact_observations(times, x0, target, rate):
    return [{"time": time, "value": target + (x0 - target) * math.exp(-rate * time)} for time in times]


def complete_measured_ledger_only(document):
    """Complete ledger fields for gate-logic tests; no real measured record is implied."""
    ledger = document["evidence_ledger"]

    def measured_metadata(entry):
        entry["status"] = "sufficient_for_research_parameterization"
        entry["provenance"]["record_kind"] = "measured"
        entry["provenance"]["source_description"] = (
            "TEST-ONLY synthetic ledger-completion metadata; no real measured biological record or observational data."
        )
        entry["provenance"]["assay"] = "test_only_declared_assay_not_a_real_measurement"
        if "comparator_status" in entry:
            entry["comparator_status"] = "declared"
            entry["comparator_description"] = "TEST-ONLY declared comparator metadata; no real experiment or control exists."
        entry["limitations"] = "TEST-ONLY schema completion for adversarial gate tests; no biological evidence is asserted."

    for entry in ledger["chromatin_longitudinal"]:
        measured_metadata(entry)
        entry["independent_donor_count"] = 2
        entry["minimum_longitudinal_timepoints_per_donor"] = 2
        entry["initial_denominator"] = 2
        entry["final_denominator"] = 2

    lineage = ledger["lineage_identity"]
    measured_metadata(lineage)
    lineage.update({
        "independent_donor_count": 2,
        "initial_identity_cells": 2,
        "initial_identity_denominator": 2,
        "retained_identity_cells": 2,
        "retained_identity_denominator": 2,
    })

    oncogenic = ledger["oncogenic_safety"]
    measured_metadata(oncogenic)
    oncogenic.update({
        "unit_kind": "animals",
        "exposure_duration_time_units": 1,
        "follow_up_duration_time_units": 1,
        "independent_biological_unit_count": 2,
        "initial_denominator": 2,
        "final_denominator": 2,
        "initial_neoplasia_count": 0,
        "initial_teratoma_count": 0,
        "initial_dysplasia_count": 0,
        "initial_tumor_count": 0,
        "final_neoplasia_count": 0,
        "final_teratoma_count": 0,
        "final_dysplasia_count": 0,
        "final_tumor_count": 0,
    })
    oncogenic["animal_accounting"].update({
        "enrolled": 2,
        "dosed": 2,
        "surviving": 2,
        "early_deaths": 0,
        "necropsied": 2,
        "excluded": 0,
    })

    function = ledger["tissue_function"]
    measured_metadata(function)
    function.update({
        "endpoint_prespecified": True,
        "exposure_duration_time_units": 1,
        "independent_biological_unit_count": 2,
        "initial_functional_unit_count": 2,
        "initial_denominator": 2,
        "final_functional_unit_count": 2,
        "final_denominator": 2,
    })

    durability = ledger["post_withdrawal_durability"]
    measured_metadata(durability)
    durability.update({
        "endpoint_prespecified": True,
        "exposure_duration_time_units": 1,
        "post_withdrawal_duration_time_units": 1,
        "independent_biological_unit_count": 2,
        "minimum_post_withdrawal_measurements_per_unit": 2,
        "initial_functional_unit_count": 2,
        "initial_denominator": 2,
        "final_functional_unit_count": 2,
        "final_denominator": 2,
        "attrition_count": 0,
        "rebound_count": 0,
    })
    return document


def durability_gate_reasons(document):
    report = calibrate_epigenetic_dynamics_input(document)
    return report["evidence_gates"]["post_withdrawal_functional_durability"]["blocking_reasons"]


class EpigeneticCalibrationChecks(unittest.TestCase):
    def test_demo_recovers_irregular_multidonor_parameters_and_spread(self):
        report = calibrate_epigenetic_dynamics_input(make_input())
        expected = {
            "SYNTHETIC-chromatin-series-A-known-T0.25-r0.35": (0.25, 0.35),
            "SYNTHETIC-chromatin-series-B-known-T0.35-r0.22": (0.35, 0.22),
            "SYNTHETIC-lineage-series-A-known-T0.55-r0.18": (0.55, 0.18),
            "SYNTHETIC-lineage-series-B-known-T0.45-r0.12": (0.45, 0.12),
        }
        for axis in report["axes"]:
            self.assertTrue(axis["adequate_multi_donor_support_and_quality"])
            self.assertEqual(axis["fitted_independent_donor_count"], 2)
            self.assertEqual(len(axis["donor_summaries"]), 2)
            self.assertGreater(axis["donor_spread_summary"]["range_donor_mean_effective_rates"], 0.0)
            for series in axis["series_fits"]:
                target, rate = expected[series["series_id"]]
                self.assertEqual(series["fit_status"], "exploratory_fit")
                self.assertTrue(series["adequate_for_research_parameterization"])
                self.assertAlmostEqual(series["parameter_fit"]["effective_target"], target, places=10)
                self.assertAlmostEqual(series["parameter_fit"]["effective_rate"], rate, places=10)
                self.assertLess(series["residual_summary"]["rmse"], 1e-10)
                self.assertGreater(series["residual_summary"]["rate_times_final_elapsed_time"], 1.0)
                self.assertEqual(series["independent_donor_count"], 1)
                self.assertEqual(series["observed_n"], 6)
                self.assertIn("effective_single_segment", series["parameter_fit"]["parameter_scope"])
        self.assertEqual(report["input_summary"]["observed_timepoint_count"], 24)
        self.assertEqual(report["input_summary"]["declared_independent_donor_count"], 2)
        self.assertFalse(report["input_summary"]["timepoints_are_independent_donors"])
        self.assertFalse(report["input_summary"]["pooled_population_rate_estimated"])

    def test_nonzero_window_origin_and_increasing_relaxation_recover(self):
        document = one_series_document()
        observations = exact_observations([5, 5.2, 5.9, 7.1, 9.4, 15], 0.2, 0.8, 0.3)
        replace_observations(document, observations, start=5, end=15)
        report = calibrate_epigenetic_dynamics_input(document)
        fit = report["axes"][0]["series_fits"][0]
        self.assertAlmostEqual(fit["parameter_fit"]["effective_target"], 0.8, places=10)
        self.assertAlmostEqual(fit["parameter_fit"]["effective_rate"], 0.3, places=10)
        self.assertEqual(fit["window"]["start_time"], 5.0)

    def test_sparse_series_returns_insufficient_without_invented_parameters(self):
        document = one_series_document()
        replace_observations(document, document["series"][0]["observations"][:3])
        fit = calibrate_epigenetic_dynamics_input(document)["axes"][0]["series_fits"][0]
        self.assertEqual(fit["fit_status"], "insufficient_data")
        self.assertEqual(fit["identifiability_status"], "insufficient_data")
        self.assertIsNone(fit["parameter_fit"])
        self.assertIsNone(fit["residual_summary"])
        self.assertEqual(fit["optimizer"]["objective_evaluations"], 0)
        self.assertIn("no target or rate was invented", fit["limitations"][0])

    def test_constant_r_zero_target_x0_degeneracy_is_not_identifiable(self):
        document = one_series_document()
        replace_observations(document, [{"time": time, "value": 0.8} for time in [0, 1, 2, 3, 4]])
        fit = calibrate_epigenetic_dynamics_input(document)["axes"][0]["series_fits"][0]
        self.assertEqual(fit["fit_status"], "not_identifiable")
        self.assertIsNone(fit["parameter_fit"])
        self.assertIn("zero residual would not establish identifiability", fit["limitations"][0])

    def test_exact_two_level_single_informative_point_aliases_not_identifiable(self):
        document = one_series_document()
        observations = [
            {"time": 0, "value": 0.8},
            {"time": 1, "value": 0.8},
            {"time": 2, "value": 0.8},
            {"time": 3, "value": 0.3},
            {"time": 4, "value": 0.3},
        ]
        replace_observations(document, observations)
        fit = calibrate_epigenetic_dynamics_input(document)["axes"][0]["series_fits"][0]
        self.assertEqual(fit["informative_nonreference_observation_count"], 2)
        # A second repeated informative value still leaves only two levels.
        self.assertEqual(fit["distinct_observed_value_count"], 2)
        self.assertEqual(fit["fit_status"], "not_identifiable")
        self.assertIsNone(fit["parameter_fit"])

    def test_one_informative_nonreference_value_is_not_enough(self):
        document = one_series_document()
        observations = [
            {"time": 0, "value": 0.8},
            {"time": 1, "value": 0.8},
            {"time": 2, "value": 0.8},
            {"time": 3, "value": 0.8},
            {"time": 4, "value": 0.3},
        ]
        replace_observations(document, observations)
        fit = calibrate_epigenetic_dynamics_input(document)["axes"][0]["series_fits"][0]
        self.assertEqual(fit["informative_nonreference_observation_count"], 1)
        self.assertEqual(fit["fit_status"], "not_identifiable")
        self.assertIsNone(fit["parameter_fit"])

    def test_plateau_like_exact_fit_does_not_imply_identifiability(self):
        document = one_series_document()
        observations = exact_observations([0, 0.001, 0.002, 0.003, 10, 11], 0.8, 0.25, 2.0)
        replace_observations(document, observations)
        fit = calibrate_epigenetic_dynamics_input(document)["axes"][0]["series_fits"][0]
        self.assertEqual(fit["fit_status"], "exploratory_fit")
        self.assertFalse(fit["adequate_for_research_parameterization"])
        self.assertEqual(fit["identifiability_status"], "limited_identifiability_or_fit_quality")
        self.assertLess(fit["residual_summary"]["rmse"], 1e-10)
        self.assertTrue(any("plateau-like" in item for item in fit["limitations"]))

    def test_early_slope_only_and_extreme_rates_remain_bounded_and_limited(self):
        document = one_series_document()
        replace_observations(document, exact_observations([0, 0.1, 0.2, 0.3, 0.4, 0.5], 0.8, 0.25, 0.01))
        fit = calibrate_epigenetic_dynamics_input(document)["axes"][0]["series_fits"][0]
        self.assertFalse(fit["adequate_for_research_parameterization"])
        self.assertGreaterEqual(fit["parameter_fit"]["effective_rate"], 0.001)
        self.assertLessEqual(fit["parameter_fit"]["effective_rate"], 2.0)
        self.assertTrue(any("too little relaxation" in item or "plateau-like" in item for item in fit["limitations"]))
        self.assertNotIn(b"Infinity", encode_epigenetic_calibration(calibrate_epigenetic_dynamics_input(document)))

    def test_extreme_time_span_overflow_is_null_never_json_infinity(self):
        document = one_series_document()
        observations = exact_observations([0, 1, 2, 3, 4, 1e308], 0.8, 0.25, 2.0)
        replace_observations(document, observations)
        report = calibrate_epigenetic_dynamics_input(document)
        fit = report["axes"][0]["series_fits"][0]
        self.assertIsNone(fit["residual_summary"]["rate_times_final_elapsed_time"])
        self.assertEqual(fit["residual_summary"]["rate_times_final_elapsed_time_status"], "overflow")
        self.assertFalse(fit["adequate_for_research_parameterization"])
        encoded = encode_epigenetic_calibration(report)
        self.assertNotIn(b"Infinity", encoded)
        self.assertNotIn(b"NaN", encoded)

    def test_relative_rmse_overflow_is_null_and_strict_json(self):
        document = one_series_document()
        replace_observations(
            document,
            [
                {"time": 0, "value": 0.0},
                {"time": 1, "value": 5e-324},
                {"time": 2, "value": 1e-323},
                {"time": 3, "value": 1.5e-323},
            ],
        )
        document["parameter_bounds"].update({
            "target_min": 0.9,
            "target_max": 1.0,
            "min_rate_per_time_unit": 1e-12,
            "max_rate_per_time_unit": 1e-6,
        })
        report = calibrate_epigenetic_dynamics_input(document)
        fit = report["axes"][0]["series_fits"][0]
        self.assertIsNone(fit["residual_summary"]["relative_rmse_to_observed_range"])
        self.assertEqual(fit["residual_summary"]["relative_rmse_status"], "overflow")
        self.assertFalse(fit["adequate_for_research_parameterization"])
        self.assertTrue(any("Relative RMSE overflowed" in item for item in fit["limitations"]))
        encoded = encode_epigenetic_calibration(report)
        self.assertNotIn(b"Infinity", encoded)
        self.assertNotIn(b"NaN", encoded)
        self.assertEqual(json.loads(encoded), report)

    def test_monotone_wrong_model_residuals_block_adequacy(self):
        document = one_series_document()
        times = [0, 0.4, 1.3, 2.9, 5.7, 10]
        # A monotone sigmoid-like decay is deliberately not the declared exponential.
        observations = [
            {"time": time, "value": 0.25 + (0.8 - 0.25) * 2.0 / (1.0 + math.exp(0.7 * time))}
            for time in times
        ]
        replace_observations(document, observations)
        fit = calibrate_epigenetic_dynamics_input(document)["axes"][0]["series_fits"][0]
        self.assertGreater(fit["residual_summary"]["rmse"], 0.01)
        self.assertFalse(fit["adequate_for_research_parameterization"])
        self.assertTrue(any("RMSE" in item or "model mismatch" in item or "wrong-model" in item for item in fit["limitations"]))

    def test_nonmonotone_noisy_residuals_report_model_mismatch(self):
        document = one_series_document()
        observations = exact_observations([0, 0.4, 1.3, 2.9, 5.7, 10], 0.8, 0.25, 0.35)
        observations[2]["value"] += 0.12
        observations[3]["value"] -= 0.08
        replace_observations(document, observations)
        fit = calibrate_epigenetic_dynamics_input(document)["axes"][0]["series_fits"][0]
        self.assertGreater(fit["residual_summary"]["rmse"], 0.0)
        self.assertGreater(fit["residual_summary"]["max_abs_residual"], 0.0)
        self.assertFalse(fit["adequate_for_research_parameterization"])
        self.assertTrue(any("nonmonotone" in item or "model mismatch" in item for item in fit["limitations"]))

    def test_target_and_rate_active_bounds_are_explicit(self):
        target_limited = one_series_document()
        target_limited["parameter_bounds"]["target_max"] = 0.2
        fit = calibrate_epigenetic_dynamics_input(target_limited)["axes"][0]["series_fits"][0]
        self.assertAlmostEqual(fit["parameter_fit"]["effective_target"], 0.2, places=12)
        self.assertFalse(fit["adequate_for_research_parameterization"])
        self.assertTrue(any("Target is at" in item for item in fit["limitations"]))

        rate_limited = one_series_document()
        rate_limited["parameter_bounds"]["max_rate_per_time_unit"] = 0.1
        fit = calibrate_epigenetic_dynamics_input(rate_limited)["axes"][0]["series_fits"][0]
        self.assertAlmostEqual(fit["parameter_fit"]["effective_rate"], 0.1, places=10)
        self.assertTrue(any("Rate is at" in item for item in fit["limitations"]))

    def test_donor_aggregation_retains_multiple_series_without_pseudoreplication(self):
        document = make_input()
        duplicate = copy.deepcopy(document["series"][0])
        duplicate["series_id"] = "SYNTHETIC-chromatin-series-A-repeated-segment"
        document["series"].insert(1, duplicate)
        report = calibrate_epigenetic_dynamics_input(document)
        axis = report["axes"][0]
        donor_a = next(item for item in axis["donor_summaries"] if item["donor_id"] == "SYNTHETIC-donor-A")
        self.assertEqual(donor_a["fitted_series_count"], 2)
        self.assertEqual(axis["declared_series_count"], 3)
        self.assertEqual(axis["declared_independent_donor_count"], 2)
        self.assertEqual(axis["fitted_independent_donor_count"], 2)
        self.assertEqual(report["input_summary"]["observed_timepoint_count"], 30)
        self.assertEqual(report["input_summary"]["declared_independent_donor_count"], 2)
        self.assertNotEqual(report["input_summary"]["declared_independent_donor_count"], 30)

    def test_synthetic_root_blocks_otherwise_complete_measured_ledger_gates(self):
        document = complete_measured_ledger_only(make_input())
        report = calibrate_epigenetic_dynamics_input(document)
        self.assertEqual(report["parameterization_status"], "synthetic_only")
        self.assertFalse(report["biologically_calibrated"])
        for gate in report["evidence_gates"].values():
            self.assertEqual(gate["evidence_status"], "synthetic_only")
            self.assertFalse(gate["gate_passed_for_research_parameterization"])
            self.assertEqual(len(gate["blocking_reasons"]), 1)
            self.assertTrue(any("Dataset root or at least one calibrated axis is synthetic" in reason for reason in gate["blocking_reasons"]))

    def test_one_synthetic_axis_blocks_every_otherwise_complete_measured_gate(self):
        document = complete_measured_ledger_only(make_input())
        document["dataset_id"] = "SYNTHETIC-TEST-ONLY-one-axis-provenance-permutation"
        document["provenance"]["record_kind"] = "measured"
        document["provenance"]["source_description"] = (
            "TEST-ONLY provenance permutation for gate isolation; all observations are synthetic and no real measured record exists."
        )
        document["axes"][0]["provenance"]["record_kind"] = "measured"
        document["axes"][0]["provenance"]["source_description"] = (
            "TEST-ONLY measured metadata permutation; observations remain synthetic software fixtures."
        )
        report = calibrate_epigenetic_dynamics_input(document)
        self.assertEqual(report["parameterization_status"], "synthetic_only")
        for gate in report["evidence_gates"].values():
            self.assertEqual(gate["evidence_status"], "synthetic_only")
            self.assertFalse(gate["gate_passed_for_research_parameterization"])
            self.assertEqual(len(gate["blocking_reasons"]), 1)
            self.assertTrue(any("Dataset root or at least one calibrated axis is synthetic" in reason for reason in gate["blocking_reasons"]))

    def test_synthetic_plus_insufficient_preserves_insufficient_status(self):
        document = complete_measured_ledger_only(make_input())
        for entry in document["evidence_ledger"]["chromatin_longitudinal"]:
            entry["status"] = "insufficient"
        for name in ("lineage_identity", "oncogenic_safety", "tissue_function", "post_withdrawal_durability"):
            document["evidence_ledger"][name]["status"] = "insufficient"
        report = calibrate_epigenetic_dynamics_input(document)
        for gate in report["evidence_gates"].values():
            self.assertEqual(gate["evidence_status"], "insufficient")
            self.assertFalse(gate["gate_passed_for_research_parameterization"])
            self.assertTrue(any("declared insufficient" in reason for reason in gate["blocking_reasons"]))

    def test_synthetic_provenance_never_promotes_fit_to_biology_or_readiness(self):
        document = make_input()
        for entry in document["evidence_ledger"]["chromatin_longitudinal"]:
            entry["status"] = "sufficient_for_research_parameterization"
        for name in ("lineage_identity", "oncogenic_safety", "tissue_function", "post_withdrawal_durability"):
            document["evidence_ledger"][name]["status"] = "sufficient_for_research_parameterization"
        report = calibrate_epigenetic_dynamics_input(document)
        self.assertEqual(report["parameterization_status"], "synthetic_only")
        self.assertFalse(report["biologically_calibrated"])
        self.assertEqual(report["biological_validation_status"], "not_established_by_this_tool")
        for gate in report["evidence_gates"].values():
            self.assertEqual(gate["evidence_status"], "synthetic_only")
            self.assertFalse(gate["gate_passed_for_research_parameterization"])
        for gate in report["biological_claim_gates"].values():
            self.assertFalse(gate["claim_supported"])
            self.assertEqual(gate["status"], "not_established_by_this_tool")
        self.assertTrue(all(value is False for value in report["readiness"].values()))
        self.assertFalse(report["research_only"] is False)

    def test_missing_biological_ledger_gates_fail_closed_with_null_denominators(self):
        report = calibrate_epigenetic_dynamics_input(make_input())
        expected = {
            "measured_longitudinal_chromatin",
            "lineage_identity_fidelity",
            "oncogenic_safety_evidence",
            "tissue_function_evidence",
            "post_withdrawal_functional_durability",
        }
        self.assertEqual(set(report["evidence_gates"]), expected)
        for gate in report["evidence_gates"].values():
            self.assertEqual(gate["evidence_status"], "not_assessed")
            self.assertFalse(gate["gate_passed_for_research_parameterization"])
            self.assertTrue(gate["blocking_reasons"])
        ledger = report["evidence_ledger"]
        self.assertIsNone(ledger["lineage_identity"]["initial_identity_denominator"])
        self.assertIsNone(ledger["oncogenic_safety"]["animal_accounting"]["necropsied"])
        self.assertIsNone(ledger["tissue_function"]["initial_denominator"])
        self.assertIsNone(ledger["post_withdrawal_durability"]["minimum_post_withdrawal_measurements_per_unit"])
        durability_reasons = " ".join(report["evidence_gates"]["post_withdrawal_functional_durability"]["blocking_reasons"])
        self.assertIn("at least two post-withdrawal measurements", durability_reasons)
        oncogenic_reasons = " ".join(report["evidence_gates"]["oncogenic_safety_evidence"]["blocking_reasons"])
        self.assertIn("accounting is incomplete", oncogenic_reasons)

    def test_durability_attrition_cannot_exceed_initial_denominator(self):
        document = complete_measured_ledger_only(one_series_document())
        document["evidence_ledger"]["post_withdrawal_durability"]["attrition_count"] = 3
        reasons = durability_gate_reasons(document)
        self.assertIn("Durability attrition_count exceeds initial_denominator.", reasons)

    def test_durability_rebound_cannot_exceed_final_denominator(self):
        document = complete_measured_ledger_only(one_series_document())
        document["evidence_ledger"]["post_withdrawal_durability"]["rebound_count"] = 4
        reasons = durability_gate_reasons(document)
        self.assertIn("Durability rebound_count exceeds final_denominator.", reasons)

    def test_durability_final_plus_attrition_cannot_exceed_initial_cohort(self):
        document = complete_measured_ledger_only(one_series_document())
        durability = document["evidence_ledger"]["post_withdrawal_durability"]
        durability["initial_denominator"] = 4
        durability["attrition_count"] = 3
        reasons = durability_gate_reasons(document)
        self.assertNotIn("Durability attrition_count exceeds initial_denominator.", reasons)
        self.assertIn(
            "Durability final_denominator plus attrition_count exceeds initial_denominator; declared cohort accounting is inconsistent.",
            reasons,
        )

    def test_deterministic_strict_json_and_no_statistical_overclaims(self):
        first = calibrate_epigenetic_dynamics_input(make_input())
        second = calibrate_epigenetic_dynamics_input(make_input())
        self.assertEqual(first, second)
        encoded_first = encode_epigenetic_calibration(first)
        encoded_second = encode_epigenetic_calibration(second)
        self.assertEqual(encoded_first, encoded_second)
        self.assertNotIn(b"NaN", encoded_first)
        self.assertNotIn(b"Infinity", encoded_first)
        self.assertEqual(json.loads(encoded_first), first)
        serialized = encoded_first.decode("utf-8").lower()
        self.assertNotIn("p_value", serialized)
        self.assertNotIn("confidence_interval", serialized)
        self.assertNotIn("statistically_significant", serialized)
        self.assertIn("local rather than global optimum", " ".join(first["limitations"]))

    def test_strict_schema_unknown_fields_and_nonobject_root(self):
        document = make_input()
        document["schema_id"] = "wrong/1"
        with self.assertRaisesRegex(ValueError, "schema_id"):
            calibrate_epigenetic_dynamics_input(document)
        document = make_input()
        document["unexpected"] = True
        with self.assertRaisesRegex(ValueError, "unknown field"):
            calibrate_epigenetic_dynamics_input(document)
        with self.assertRaisesRegex(ValueError, "must be an object"):
            calibrate_epigenetic_dynamics_input([])
        document = one_series_document()
        document["series"][0]["unexpected"] = 1
        with self.assertRaisesRegex(ValueError, "unknown field"):
            calibrate_epigenetic_dynamics_input(document)

    def test_invalid_numbers_bounds_and_ids_fail_validation(self):
        for value in (True, math.nan, math.inf, -math.inf, 10 ** 1000):
            with self.subTest(value=value):
                document = one_series_document()
                document["series"][0]["observations"][1]["value"] = value
                with self.assertRaises(ValueError):
                    calibrate_epigenetic_dynamics_input(document)
        for bounds in (
            {"target_min": 0.8, "target_max": 0.2},
            {"min_rate_per_time_unit": 0.0},
            {"min_rate_per_time_unit": 2.0, "max_rate_per_time_unit": 1.0},
            {"max_rate_per_time_unit": math.inf},
        ):
            with self.subTest(bounds=bounds):
                document = one_series_document()
                document["parameter_bounds"].update(bounds)
                with self.assertRaises(ValueError):
                    calibrate_epigenetic_dynamics_input(document)
        document = one_series_document()
        document["series"][0]["donor_id"] = ""
        with self.assertRaisesRegex(ValueError, "nonempty string"):
            calibrate_epigenetic_dynamics_input(document)

    def test_duplicate_times_reference_mismatch_and_window_consistency(self):
        document = one_series_document()
        document["series"][0]["observations"][1]["time"] = 0
        with self.assertRaisesRegex(ValueError, "strictly increasing"):
            calibrate_epigenetic_dynamics_input(document)
        document = one_series_document()
        document["series"][0]["observations"][0]["value"] = 0.7
        with self.assertRaisesRegex(ValueError, "reference_value"):
            calibrate_epigenetic_dynamics_input(document)
        document = one_series_document()
        document["series"][0]["window"]["constant_single_axis_conditions"] = False
        with self.assertRaisesRegex(ValueError, "constant_single_axis_conditions"):
            calibrate_epigenetic_dynamics_input(document)
        document = one_series_document()
        document["series"][0]["window"]["time_unit"] = "hour"
        with self.assertRaisesRegex(ValueError, "time_unit"):
            calibrate_epigenetic_dynamics_input(document)
        document = one_series_document()
        document["series"][0]["axis_id"] = "missing"
        with self.assertRaisesRegex(ValueError, "does not reference"):
            calibrate_epigenetic_dynamics_input(document)

    def test_record_and_output_size_caps(self):
        document = one_series_document()
        template = document["series"][0]["observations"][1]
        document["series"][0]["observations"] = [template] * (MAX_OBSERVATIONS_PER_SERIES + 1)
        with self.assertRaisesRegex(ValueError, str(MAX_OBSERVATIONS_PER_SERIES)):
            calibrate_epigenetic_dynamics_input(document)
        document = make_input()
        template = document["series"][0]
        document["series"] = []
        for index in range(MAX_SERIES + 1):
            item = copy.deepcopy(template)
            item["series_id"] = f"synthetic-{index}"
            document["series"].append(item)
        with self.assertRaisesRegex(ValueError, str(MAX_SERIES)):
            calibrate_epigenetic_dynamics_input(document)
        with self.assertRaisesRegex(ValueError, str(MAX_OUTPUT_BYTES)):
            encode_epigenetic_calibration({"payload": "x" * MAX_OUTPUT_BYTES})

    def test_evidence_ledger_requires_exact_axis_coverage(self):
        document = make_input()
        document["evidence_ledger"]["chromatin_longitudinal"] = document["evidence_ledger"]["chromatin_longitudinal"][:1]
        with self.assertRaisesRegex(ValueError, "exactly one entry per declared axis"):
            calibrate_epigenetic_dynamics_input(document)
        document = make_input()
        del document["evidence_ledger"]["post_withdrawal_durability"]
        with self.assertRaisesRegex(ValueError, "missing required"):
            calibrate_epigenetic_dynamics_input(document)


class EpigeneticCalibrationCliChecks(unittest.TestCase):
    def test_cli_help_validation_stdout_and_append_only_no_clobber(self):
        with redirect_stdout(io.StringIO()) as help_stdout, self.assertRaises(SystemExit) as help_exit:
            main(["calibrate-epigenetic-dynamics", "--help"])
        self.assertEqual(help_exit.exception.code, 0)
        self.assertIn("--dataset", help_stdout.getvalue())
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "report.json"
            with redirect_stdout(io.StringIO()) as stdout:
                result = main([
                    "calibrate-epigenetic-dynamics",
                    "--dataset", str(DEMO_PATH),
                    "--out", str(output),
                ])
            self.assertEqual(result, 0)
            report = json.loads(stdout.getvalue())
            self.assertEqual(report["schema_id"], SCHEMA_ID)
            self.assertEqual(json.loads(output.read_text(encoding="utf-8")), report)
            original = output.read_bytes()
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught:
                main(["calibrate-epigenetic-dynamics", "--dataset", str(DEMO_PATH), "--out", str(output)])
            self.assertEqual(caught.exception.code, 2)
            self.assertIn("append-only", stderr.getvalue())
            self.assertEqual(output.read_bytes(), original)

    def test_cli_invalid_schema_and_malformed_numbers_do_not_leak_tracebacks(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "bad.json"
            document = make_input()
            document["schema_id"] = "wrong/1"
            source.write_text(json.dumps(document), encoding="utf-8")
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught:
                main(["calibrate-epigenetic-dynamics", "--dataset", str(source)])
            self.assertEqual(caught.exception.code, 2)
            self.assertIn("schema_id", stderr.getvalue())
            self.assertNotIn("Traceback", stderr.getvalue())
            document = one_series_document()
            document["series"][0]["observations"][1]["value"] = 10 ** 1000
            source.write_text(json.dumps(document), encoding="utf-8")
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught:
                main(["calibrate-epigenetic-dynamics", "--dataset", str(source)])
            self.assertEqual(caught.exception.code, 2)
            self.assertIn("finite number", stderr.getvalue())
            self.assertNotIn("Traceback", stderr.getvalue())

    def test_loader_rejects_duplicates_nonfinite_non_utf8_nested_and_oversized(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "bad.json"
            for raw in (
                b'{"schema_id": 1, "schema_id": 2}',
                b'{"value": NaN}',
                b"\xff{}",
                b"[]",
            ):
                source.write_bytes(raw)
                with self.subTest(raw=raw), self.assertRaises(ValueError):
                    load_epigenetic_calibration_input(source)
            source.write_text("[" * 10000 + "]" * 10000, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "JSON nesting is too deep"):
                load_epigenetic_calibration_input(source)
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught:
                main(["calibrate-epigenetic-dynamics", "--dataset", str(source)])
            self.assertEqual(caught.exception.code, 2)
            self.assertIn("JSON nesting is too deep", stderr.getvalue())
            self.assertNotIn("Traceback", stderr.getvalue())
            source.write_bytes(b" " * (MAX_INPUT_BYTES + 1))
            with self.assertRaisesRegex(ValueError, "exceeds"):
                load_epigenetic_calibration_input(source)

    def test_committed_demo_is_synthetic_and_has_no_measured_claim(self):
        document = load_epigenetic_calibration_input(DEMO_PATH)
        self.assertEqual(document["schema_id"], INPUT_SCHEMA_ID)
        self.assertEqual(document["provenance"]["record_kind"], "synthetic")
        self.assertTrue(all(axis["provenance"]["record_kind"] == "synthetic" for axis in document["axes"]))
        self.assertIn("known-T0.25-r0.35", document["series"][0]["series_id"])
        report = calibrate_epigenetic_dynamics_input(document)
        self.assertEqual(report["parameterization_status"], "synthetic_only")
        self.assertFalse(report["biologically_calibrated"])
        self.assertFalse(report["readiness"]["clinical_ready"])


if __name__ == "__main__":
    unittest.main()
