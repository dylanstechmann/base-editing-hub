import copy
import io
import json
import math
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from baseevidence import pigmentation_dynamics as dynamics
from baseevidence.cli import main
from baseevidence.pigmentation_dynamics import (
    INPUT_SCHEMA_ID,
    MAX_REGION_SAMPLES,
    MAX_SAMPLED_ACTIVE_ID_REFERENCES,
    MAX_SCENARIOS,
    MAX_STEPS,
    SCHEMA_ID,
    encode_pigmentation_dynamics,
    load_pigmentation_dynamics_input,
    simulate_pigmentation_dynamics_input,
)


def make_locus(locus_id="synthetic-locus", *, status="not_assessed", **fractions):
    values = {
        "intended_clean_cell_fraction": None,
        "bystander_cell_fraction": None,
        "off_target_cell_fraction": None,
        "pre_existing_clone_cell_fraction": None,
        "bulk_intended_allele_fraction": None,
        "bulk_off_target_allele_fraction": None,
    }
    values.update(fractions)
    return {
        "locus_id": locus_id,
        "evaluation_status": status,
        **values,
        "notes": "Synthetic direct-cell and separate bulk metadata only; no signaling edge.",
    }


def make_region(
    region_id="synthetic-region",
    *,
    initial_signaling=0.2,
    baseline_return=0.0,
    initial_old=0.4,
    clearance_old=0.0,
    initial_new=0.1,
    production=0.0,
    clearance_new=0.0,
    uv=None,
    interventions=None,
    loci=None,
    coverage=None,
):
    return {
        "id": region_id,
        "description": f"VISIBLY SYNTHETIC {region_id} normalized fixture, not measured skin or appearance",
        "initial_signaling": initial_signaling,
        "baseline_return_rate_per_time_unit": baseline_return,
        "initial_old_pigment_pool_index": initial_old,
        "clearance_old_per_time_unit": clearance_old,
        "initial_new_pigment_pool_index": initial_new,
        "new_production_rate_per_time_unit": production,
        "clearance_new_per_time_unit": clearance_new,
        "spatial_coverage": copy.deepcopy(coverage) if coverage is not None else {
            "area": None,
            "cell_fraction": None,
            "cell_fraction_status": "not_assessed",
            "notes": "Missing coverage remains null.",
        },
        "static_edit_coverage": copy.deepcopy(loci) if loci is not None else [make_locus()],
        "uv_windows": copy.deepcopy(uv) if uv is not None else [],
        "signaling_intervention_windows": copy.deepcopy(interventions) if interventions is not None else [],
    }


def make_uv(
    window_id="synthetic-uv",
    *,
    start=0,
    end=1,
    input_rate=2.0,
    signaling_rate=0.3,
    target=0.9,
):
    return {
        "id": window_id,
        "start_time": start,
        "end_time": end,
        "uv_input_rate_per_time": input_rate,
        "signaling_rate_per_uv_input_unit": signaling_rate,
        "signaling_target": target,
        "notes": "Synthetic UV scalar only; not wavelength dosimetry, mutation, or cancer.",
    }


def make_intervention(window_id="synthetic-intervention", *, start=0, end=1, rate=0.4, target=0.0):
    return {
        "id": window_id,
        "start_time": start,
        "end_time": end,
        "rate_per_time_unit": rate,
        "target": target,
        "notes": "Independent hypothetical signaling intervention; never inferred from genotype.",
    }


def make_scenario(scenario_id="synthetic-baseline", regions=None):
    return {
        "id": scenario_id,
        "description": f"VISIBLY SYNTHETIC {scenario_id}; no empirical, optical, cosmetic, or clinical claim",
        "regions": copy.deepcopy(regions) if regions is not None else [make_region()],
    }


def make_evidence_ledger():
    return {
        "editing_spatial_coverage": {
            "status": "not_assessed",
            "provenance": {"record_kind": "synthetic", "source_description": "Synthetic missing evidence fixture."},
            "covered_region_ids": [],
            "covered_locus_ids": [],
            "direct_cell_fraction_measurement_complete": False,
            "spatial_area_cell_coverage_complete": False,
            "bulk_to_cell_conversion_validated": False,
            "matched_comparator_status": "not_assessed",
            "limitations": "No measured direct editing/spatial evidence.",
        },
        "exposure_phenotype_measurement": {
            "status": "not_assessed",
            "provenance": {"record_kind": "synthetic", "source_description": "Synthetic missing evidence fixture."},
            "covered_region_ids": [],
            "wavelength_resolved_uv_dose_schedule_area_duration_complete": False,
            "signaling_measurement_complete": False,
            "old_new_pigment_measurement_complete": False,
            "appearance_measurement_complete": False,
            "matched_comparator_status": "not_assessed",
            "follow_up_duration_time_units": None,
            "initial_denominator": None,
            "final_denominator": None,
            "limitations": "No measured exposure or phenotype evidence.",
        },
        "oncogenic_outcomes": {
            "status": "not_assessed",
            "provenance": {"record_kind": "synthetic", "source_description": "Synthetic missing evidence fixture."},
            "unit_kind": "not_assessed",
            "independent_biological_unit_count": None,
            "uv_exposure_duration_time_units": None,
            "follow_up_duration_time_units": None,
            "wavelength_resolved_uv_dose_schedule_area_duration_complete": False,
            "blinded_site_specific_pathology": False,
            "initial_positive_count": None,
            "final_positive_count": None,
            "initial_denominator": None,
            "final_denominator": None,
            "animal_accounting": {
                "enrolled": None,
                "dosed": None,
                "surviving": None,
                "early_deaths": None,
                "necropsied": None,
                "excluded": None,
            },
            "matched_control_status": "not_assessed",
            "limitations": "No oncogenic outcome evidence or animal accounting.",
        },
    }


def make_input(scenarios=None, *, horizon=2, step=1):
    return {
        "schema_id": INPUT_SCHEMA_ID,
        "time_unit": "synthetic_time_unit",
        "horizon_time_units": horizon,
        "step_time_units": step,
        "uv_input_unit": "synthetic_uv_input_unit",
        "provenance": {
            "record_kind": "synthetic",
            "source_description": "VISIBLY SYNTHETIC unit-test scenario; no real biological record.",
        },
        "scenarios": copy.deepcopy(scenarios) if scenarios is not None else [make_scenario()],
        "evidence_ledger": make_evidence_ledger(),
    }


def complete_measured_ledger_only(document):
    """TEST-ONLY metadata completion; no real measured record is asserted."""
    document["provenance"] = {
        "record_kind": "measured",
        "source_description": "TEST-ONLY measured-metadata permutation for independent gate logic; no real record exists.",
    }
    region_ids = sorted({region["id"] for scenario in document["scenarios"] for region in scenario["regions"]})
    locus_ids = sorted(
        {
            locus["locus_id"]
            for scenario in document["scenarios"]
            for region in scenario["regions"]
            for locus in region["static_edit_coverage"]
        }
    )
    ledger = document["evidence_ledger"]
    for entry in ledger.values():
        entry["status"] = "sufficient_for_research_evidence"
        entry["provenance"] = {
            "record_kind": "measured",
            "source_description": "TEST-ONLY measured ledger metadata; no biological observation is asserted.",
        }
        entry["limitations"] = "TEST-ONLY schema completion for adversarial gate tests, not biological validation."
    coverage = ledger["editing_spatial_coverage"]
    coverage.update({
        "covered_region_ids": region_ids,
        "covered_locus_ids": locus_ids,
        "direct_cell_fraction_measurement_complete": True,
        "spatial_area_cell_coverage_complete": True,
        "bulk_to_cell_conversion_validated": True,
        "matched_comparator_status": "declared_matched",
    })
    exposure = ledger["exposure_phenotype_measurement"]
    exposure.update({
        "covered_region_ids": region_ids,
        "wavelength_resolved_uv_dose_schedule_area_duration_complete": True,
        "signaling_measurement_complete": True,
        "old_new_pigment_measurement_complete": True,
        "appearance_measurement_complete": True,
        "matched_comparator_status": "declared_matched",
        "follow_up_duration_time_units": 10,
        "initial_denominator": 10,
        "final_denominator": 10,
    })
    oncogenic = ledger["oncogenic_outcomes"]
    oncogenic.update({
        "unit_kind": "animals",
        "independent_biological_unit_count": 2,
        "uv_exposure_duration_time_units": 5,
        "follow_up_duration_time_units": 10,
        "wavelength_resolved_uv_dose_schedule_area_duration_complete": True,
        "blinded_site_specific_pathology": True,
        "initial_positive_count": 0,
        "final_positive_count": 0,
        "initial_denominator": 10,
        "final_denominator": 10,
        "matched_control_status": "declared_matched",
    })
    oncogenic["animal_accounting"].update({
        "enrolled": 10,
        "dosed": 10,
        "surviving": 9,
        "early_deaths": 1,
        "necropsied": 10,
        "excluded": 0,
    })
    return document


def exact_relaxation(value, target, rate, duration):
    if rate == 0.0:
        return value, value * duration
    final = target + (value - target) * math.exp(-rate * duration)
    area = target * duration + (value - target) * (-math.expm1(-rate * duration)) / rate
    return final, area


def trajectory(report, region_id="synthetic-region", scenario_index=0):
    return report["scenarios"][scenario_index]["regional_trajectories"][region_id]


class PigmentationAnalyticChecks(unittest.TestCase):
    def test_baseline_signaling_returns_to_zero_with_exact_auc(self):
        region = make_region(initial_signaling=0.8, baseline_return=0.2)
        report = simulate_pigmentation_dynamics_input(make_input([make_scenario(regions=[region])], horizon=1))
        expected, area = exact_relaxation(0.8, 0.0, 0.2, 1.0)
        final = trajectory(report)[-1]
        self.assertAlmostEqual(final["signaling"], expected, places=15)
        self.assertAlmostEqual(final["cumulative_signaling_auc"], area, places=15)
        self.assertAlmostEqual(report["scenarios"][0]["regional_summaries"]["synthetic-region"]["signaling"]["integrated_auc"], area, places=15)

    def test_uv_exact_transition_input_auc_and_half_open_withdrawal(self):
        region = make_region(initial_signaling=0.1, uv=[make_uv(start=0, end=1)])
        report = simulate_pigmentation_dynamics_input(make_input([make_scenario(regions=[region])]))
        samples = trajectory(report)
        expected, area = exact_relaxation(0.1, 0.9, 0.6, 1.0)
        self.assertAlmostEqual(samples[1]["signaling"], expected, places=15)
        self.assertAlmostEqual(samples[1]["cumulative_signaling_auc"], area, places=15)
        self.assertEqual(samples[1]["cumulative_uv_input_auc"], 2.0)
        self.assertEqual(samples[0]["active_uv_window_ids"], ["synthetic-uv"])
        self.assertEqual(samples[1]["active_uv_window_ids"], [])
        self.assertEqual(samples[1]["signaling"], samples[2]["signaling"])

    def test_overlapping_uv_and_interventions_use_total_rate_weighted_target(self):
        region = make_region(
            initial_signaling=0.2,
            baseline_return=0.1,
            uv=[make_uv(input_rate=1.0, signaling_rate=0.2, target=0.8)],
            interventions=[
                make_intervention("a", rate=0.3, target=1.0),
                make_intervention("b", rate=0.1, target=0.0),
            ],
        )
        report = simulate_pigmentation_dynamics_input(make_input([make_scenario(regions=[region])], horizon=1))
        total_rate = 0.1 + 0.2 + 0.3 + 0.1
        target = (0.2 * 0.8 + 0.3 * 1.0) / total_rate
        expected, area = exact_relaxation(0.2, target, total_rate, 1.0)
        final = trajectory(report)[-1]
        self.assertAlmostEqual(final["signaling"], expected, places=15)
        self.assertAlmostEqual(final["cumulative_signaling_auc"], area, places=15)
        self.assertEqual(trajectory(report)[0]["active_signaling_intervention_window_ids"], ["a", "b"])

    def test_old_pool_exact_exponential_clearance_and_auc(self):
        region = make_region(initial_old=0.7, clearance_old=0.25)
        report = simulate_pigmentation_dynamics_input(make_input([make_scenario(regions=[region])], horizon=1))
        final = trajectory(report)[-1]
        self.assertAlmostEqual(final["old_pigment_pool_index"], 0.7 * math.exp(-0.25), places=15)
        self.assertAlmostEqual(final["cumulative_old_pigment_pool_index_auc"], 0.7 * (1 - math.exp(-0.25)) / 0.25, places=15)

    def test_new_pool_constant_signaling_exact_equilibrium_rate_and_auc(self):
        region = make_region(
            initial_signaling=0.4,
            initial_new=0.2,
            production=0.5,
            clearance_new=0.1,
        )
        report = simulate_pigmentation_dynamics_input(make_input([make_scenario(regions=[region])], horizon=1))
        total_rate = 0.5 * 0.4 + 0.1
        equilibrium = 0.5 * 0.4 / total_rate
        expected, area = exact_relaxation(0.2, equilibrium, total_rate, 1.0)
        final = trajectory(report)[-1]
        self.assertAlmostEqual(equilibrium, 2 / 3)
        self.assertAlmostEqual(final["new_pigment_pool_index"], expected, places=15)
        self.assertAlmostEqual(final["cumulative_new_pigment_pool_index_auc"], area, places=15)

    def test_new_pool_zero_total_rate_stays_constant_with_exact_auc(self):
        for production, clearance, signaling in ((0.0, 0.0, 0.8), (0.5, 0.0, 0.0)):
            with self.subTest(production=production, clearance=clearance, signaling=signaling):
                region = make_region(
                    initial_signaling=signaling,
                    initial_new=0.3,
                    production=production,
                    clearance_new=clearance,
                )
                report = simulate_pigmentation_dynamics_input(make_input([make_scenario(regions=[region])]))
                samples = trajectory(report)
                self.assertEqual(samples[-1]["new_pigment_pool_index"], 0.3)
                self.assertEqual(samples[-1]["cumulative_new_pigment_pool_index_auc"], 0.6)

    def test_new_pool_uses_declared_interval_mean_signaling_exactly(self):
        region = make_region(
            initial_signaling=0.8,
            baseline_return=0.2,
            initial_new=0.1,
            production=0.5,
            clearance_new=0.1,
        )
        report = simulate_pigmentation_dynamics_input(make_input([make_scenario(regions=[region])], horizon=1))
        samples = trajectory(report)
        mean_signaling = samples[-1]["cumulative_signaling_auc"]
        total_rate = 0.5 * mean_signaling + 0.1
        equilibrium = 0.5 * mean_signaling / total_rate
        expected, area = exact_relaxation(0.1, equilibrium, total_rate, 1.0)
        self.assertAlmostEqual(samples[-1]["new_pigment_pool_index"], expected, places=15)
        self.assertAlmostEqual(samples[-1]["cumulative_new_pigment_pool_index_auc"], area, places=15)
        self.assertIn("S_bar", report["new_production_coupling"])

    def test_extreme_rates_remain_bounded_strict_finite(self):
        region = make_region(
            initial_signaling=0.2,
            baseline_return=1e308,
            initial_old=0.8,
            clearance_old=1e308,
            initial_new=0.2,
            production=1e308,
            clearance_new=1e308,
            interventions=[make_intervention(rate=1e308, target=1.0)],
        )
        # Constant unit signaling makes the extreme new-pool equilibrium one half.
        region["initial_signaling"] = 1.0
        region["baseline_return_rate_per_time_unit"] = 0.0
        report = simulate_pigmentation_dynamics_input(make_input([make_scenario(regions=[region])], horizon=1))
        final = trajectory(report)[-1]
        self.assertEqual(final["old_pigment_pool_index"], 0.0)
        self.assertEqual(final["new_pigment_pool_index"], 0.5)
        self.assertEqual(final["signaling"], 1.0)
        encoded = encode_pigmentation_dynamics(report)
        self.assertNotIn(b"NaN", encoded)
        self.assertNotIn(b"Infinity", encoded)

    def test_constant_states_long_grid_have_compensated_exact_auc(self):
        region = make_region(initial_signaling=1.0, initial_old=1.0, initial_new=1.0)
        report = simulate_pigmentation_dynamics_input(
            make_input([make_scenario(regions=[region])], horizon=1000, step=0.1)
        )
        samples = trajectory(report)
        self.assertEqual(len(samples), MAX_STEPS + 1)
        self.assertEqual(samples[-1]["cumulative_signaling_auc"], 1000.0)
        self.assertEqual(samples[-1]["cumulative_old_pigment_pool_index_auc"], 1000.0)
        self.assertEqual(samples[-1]["cumulative_new_pigment_pool_index_auc"], 1000.0)
        self.assertEqual(samples[-1]["cumulative_pool_index_sum_auc"], 2000.0)
        summary = report["scenarios"][0]["regional_summaries"]["synthetic-region"]
        self.assertEqual(summary["signaling"]["time_averaged_value"], 1.0)
        self.assertEqual(summary["pool_index_sum"]["time_averaged_value"], 2.0)

    def test_extreme_overlapping_signaling_rates_use_bounded_weighted_equilibrium(self):
        region = make_region(
            initial_signaling=0.2,
            interventions=[
                make_intervention("huge-a", rate=1e308, target=0.0),
                make_intervention("huge-b", rate=1e308, target=1.0),
            ],
        )
        report = simulate_pigmentation_dynamics_input(
            make_input([make_scenario(regions=[region])], horizon=1)
        )
        final = trajectory(report)[-1]
        self.assertEqual(final["signaling"], 0.5)
        self.assertEqual(final["cumulative_signaling_auc"], 0.5)

    def test_tiny_duration_combined_signaling_rate_preserves_transition_and_subnormal_auc(self):
        duration = 1e-308
        region = make_region(
            initial_signaling=0.0,
            interventions=[
                make_intervention("huge-a", end=duration, rate=1e308, target=0.0),
                make_intervention("huge-b", end=duration, rate=1e308, target=1.0),
            ],
        )
        report = simulate_pigmentation_dynamics_input(
            make_input([make_scenario(regions=[region])], horizon=duration, step=duration)
        )
        exponent = 2.0
        relaxation = -math.expm1(-exponent)
        expected_final = 0.5 * relaxation
        expected_area = duration * (0.5 - 0.5 * relaxation / 2.0)
        self.assertAlmostEqual(expected_final, 0.5 * (1.0 - math.exp(-2.0)))
        self.assertGreater(expected_area, 0.0)
        self.assertLess(expected_area, duration)
        final = trajectory(report)[-1]
        self.assertTrue(math.isclose(final["signaling"], expected_final, rel_tol=1e-14, abs_tol=0.0))
        self.assertTrue(math.isclose(final["cumulative_signaling_auc"], expected_area, rel_tol=1e-14, abs_tol=0.0))
        encoded = encode_pigmentation_dynamics(report)
        self.assertNotIn(b"NaN", encoded)
        self.assertNotIn(b"Infinity", encoded)

    def test_tiny_duration_combined_new_pool_rate_preserves_transition_and_subnormal_auc(self):
        duration = 1e-308
        region = make_region(
            initial_signaling=1.0,
            initial_new=0.0,
            production=1e308,
            clearance_new=1e308,
        )
        report = simulate_pigmentation_dynamics_input(
            make_input([make_scenario(regions=[region])], horizon=duration, step=duration)
        )
        exponent = 2.0
        relaxation = -math.expm1(-exponent)
        expected_final = 0.5 * relaxation
        expected_area = duration * (0.5 - 0.5 * relaxation / 2.0)
        self.assertAlmostEqual(expected_final, 0.5 * (1.0 - math.exp(-2.0)))
        self.assertGreater(expected_area, 0.0)
        self.assertLess(expected_area, duration)
        final = trajectory(report)[-1]
        self.assertTrue(math.isclose(final["new_pigment_pool_index"], expected_final, rel_tol=1e-14, abs_tol=0.0))
        self.assertTrue(math.isclose(final["cumulative_new_pigment_pool_index_auc"], expected_area, rel_tol=1e-14, abs_tol=0.0))
        encoded = encode_pigmentation_dynamics(report)
        self.assertNotIn(b"NaN", encoded)
        self.assertNotIn(b"Infinity", encoded)

    def test_nonfinite_uv_conversion_product_is_an_error_not_json_infinity(self):
        region = make_region(uv=[make_uv(input_rate=1e308, signaling_rate=1e308)])
        with self.assertRaisesRegex(ValueError, "non-finite UV signaling rate"):
            simulate_pigmentation_dynamics_input(
                make_input([make_scenario(regions=[region])], horizon=1)
            )

    def test_withdrawal_persistence_and_old_pool_independence(self):
        region = make_region(
            initial_signaling=1.0,
            initial_old=0.7,
            clearance_old=0.0,
            initial_new=0.0,
            production=0.5,
            clearance_new=0.0,
            uv=[make_uv(start=0, end=1, input_rate=1.0, signaling_rate=0.5, target=0.0)],
        )
        report = simulate_pigmentation_dynamics_input(make_input([make_scenario(regions=[region])]))
        samples = trajectory(report)
        self.assertGreater(samples[1]["new_pigment_pool_index"], 0.0)
        self.assertGreater(samples[2]["new_pigment_pool_index"], 0.0)
        self.assertGreaterEqual(samples[2]["new_pigment_pool_index"], samples[1]["new_pigment_pool_index"])
        self.assertEqual(samples[-1]["old_pigment_pool_index"], 0.7)
        record = report["scenarios"][0]["post_withdrawal_records"][0]
        self.assertEqual(record["post_withdrawal_duration_time_units"], 1.0)
        self.assertEqual(record["horizon_states"]["new_pigment_pool_index"], samples[2]["new_pigment_pool_index"])
        self.assertFalse(record["washout_validated_cosmetic_durability"])

    def test_zero_old_and_new_has_null_old_fraction_and_zero_sum(self):
        region = make_region(initial_old=0.0, initial_new=0.0)
        report = simulate_pigmentation_dynamics_input(make_input([make_scenario(regions=[region])]))
        for sample in trajectory(report):
            self.assertEqual(sample["pool_index_sum"], 0.0)
            self.assertIsNone(sample["old_fraction"])
        self.assertIsNone(report["scenarios"][0]["regional_summaries"]["synthetic-region"]["final_old_fraction"])

    def test_regional_spread_missing_coverage_and_no_hidden_mean(self):
        first = make_region("A", initial_signaling=0.1, initial_old=0.2, initial_new=0.1)
        second = make_region(
            "B",
            initial_signaling=0.8,
            initial_old=0.7,
            initial_new=0.4,
            coverage={
                "area": None,
                "cell_fraction": None,
                "cell_fraction_status": "unevaluable",
                "notes": "Unevaluable null coverage.",
            },
        )
        report = simulate_pigmentation_dynamics_input(make_input([make_scenario(regions=[first, second])], horizon=1))
        scenario = report["scenarios"][0]
        spread = scenario["regional_spread"]
        self.assertEqual(spread["signaling"]["initial_range"], 0.7000000000000001)
        self.assertAlmostEqual(spread["old_pigment_pool_index"]["final_range"], 0.5)
        self.assertFalse(spread["pool_index_sum"]["mean_or_area_weighted_average_computed"])
        self.assertEqual(scenario["coverage_summary"]["missing_or_unevaluable_cell_coverage_region_ids"], ["A", "B"])
        self.assertIsNone(scenario["coverage_summary"]["regions"][1]["cell_fraction"])

    def test_static_genotype_is_unchanged_and_has_no_signaling_coupling(self):
        first_locus = make_locus(status="synthetic_declared", intended_clean_cell_fraction=0.1)
        second_locus = make_locus(status="synthetic_declared", intended_clean_cell_fraction=0.9)
        first = make_region(loci=[first_locus], uv=[make_uv()])
        second = make_region(loci=[second_locus], uv=[make_uv()])
        report = simulate_pigmentation_dynamics_input(make_input([
            make_scenario("first", [first]),
            make_scenario("second", [second]),
        ], horizon=1))
        first_samples = trajectory(report, scenario_index=0)
        second_samples = trajectory(report, scenario_index=1)
        for left, right in zip(first_samples, second_samples, strict=True):
            self.assertEqual(left["signaling"], right["signaling"])
            self.assertEqual(left["new_pigment_pool_index"], right["new_pigment_pool_index"])
        first_static = report["scenarios"][0]["regions"][0]["static_edit_coverage"][0]
        second_static = report["scenarios"][1]["regions"][0]["static_edit_coverage"][0]
        self.assertEqual(first_static["intended_clean_cell_fraction"], 0.1)
        self.assertEqual(second_static["intended_clean_cell_fraction"], 0.9)
        self.assertNotEqual(first_static["cell_fraction_semantics"], first_static["bulk_allele_fraction_semantics"])
        self.assertEqual(report["scenario_comparisons"][0]["identity_status"], "incompatible_region_definitions")

    def test_identity_checked_baseline_minus_scenario_and_incompatible_nulls(self):
        baseline = make_scenario("baseline", [make_region()])
        intervened = make_scenario("intervened", [make_region(interventions=[make_intervention()])])
        altered = make_scenario("altered", [make_region(initial_old=0.9)])
        report = simulate_pigmentation_dynamics_input(make_input([baseline, intervened, altered]))
        matched, incompatible = report["scenario_comparisons"]
        self.assertEqual(matched["identity_status"], "identical_static_region_definitions")
        self.assertEqual(matched["comparison_direction"], "baseline_minus_scenario")
        base_summary = report["scenarios"][0]["regional_summaries"]["synthetic-region"]
        current_summary = report["scenarios"][1]["regional_summaries"]["synthetic-region"]
        expected = base_summary["signaling"]["final_value"] - current_summary["signaling"]["final_value"]
        self.assertEqual(matched["region_deltas"]["synthetic-region"]["signaling"]["final_value"], expected)
        self.assertEqual(incompatible["identity_status"], "incompatible_region_definitions")
        self.assertIsNone(incompatible["region_deltas"])
        self.assertEqual(incompatible["different_or_unmatched_region_ids"], ["synthetic-region"])


class PigmentationEvidenceChecks(unittest.TestCase):
    def test_default_evidence_gates_fail_closed_with_null_denominators(self):
        report = simulate_pigmentation_dynamics_input(make_input())
        self.assertEqual(set(report["evidence_gates"]), {
            "editing_spatial_coverage_evidence",
            "exposure_phenotype_measurement_evidence",
            "oncogenic_outcome_evidence",
        })
        for gate in report["evidence_gates"].values():
            self.assertEqual(gate["evidence_status"], "not_assessed")
            self.assertFalse(gate["gate_passed_for_research_evidence"])
            self.assertTrue(gate["blocking_reasons"])
        ledger = report["evidence_ledger"]["oncogenic_outcomes"]
        self.assertIsNone(ledger["animal_accounting"]["necropsied"])
        self.assertIsNone(ledger["initial_denominator"])
        self.assertIsNone(ledger["final_positive_count"])

    def test_synthetic_model_cannot_pass_otherwise_complete_measured_gates(self):
        document = complete_measured_ledger_only(make_input())
        document["provenance"]["record_kind"] = "synthetic"
        report = simulate_pigmentation_dynamics_input(document)
        for gate in report["evidence_gates"].values():
            self.assertEqual(gate["evidence_status"], "synthetic_only")
            self.assertFalse(gate["gate_passed_for_research_evidence"])
            self.assertTrue(any("model output cannot pass" in reason for reason in gate["blocking_reasons"]))

    def test_complete_measured_outcome_evidence_is_not_an_oncogenic_safety_claim(self):
        report = simulate_pigmentation_dynamics_input(complete_measured_ledger_only(make_input()))
        for gate in report["evidence_gates"].values():
            self.assertTrue(gate["gate_passed_for_research_evidence"])
            self.assertEqual(gate["evidence_status"], "measured_complete_for_research_evidence")
        self.assertFalse(report["readiness"]["oncogenic_safety_established"])
        self.assertFalse(report["biological_and_clinical_claim_gates"]["oncogenic_safety"]["claim_supported"])
        self.assertIsNone(report["computed_cancer_risk_multiplier"])

    def test_oncogenic_rubric_rejects_accounting_uv_pathology_and_denominator_defects(self):
        mutations = (
            ("cohort", lambda doc: doc["evidence_ledger"]["oncogenic_outcomes"]["animal_accounting"].update({"surviving": 10}), "does not reconcile"),
            ("uv", lambda doc: doc["evidence_ledger"]["oncogenic_outcomes"].update({"wavelength_resolved_uv_dose_schedule_area_duration_complete": False}), "wavelength-resolved"),
            ("pathology", lambda doc: doc["evidence_ledger"]["oncogenic_outcomes"].update({"blinded_site_specific_pathology": False}), "blinded site-specific"),
            ("denominator", lambda doc: doc["evidence_ledger"]["oncogenic_outcomes"].update({"final_denominator": 9}), "must equal necropsied"),
            ("controls", lambda doc: doc["evidence_ledger"]["oncogenic_outcomes"].update({"matched_control_status": "not_assessed"}), "matched controls"),
        )
        for name, mutate, message in mutations:
            with self.subTest(name=name):
                document = complete_measured_ledger_only(make_input())
                mutate(document)
                report = simulate_pigmentation_dynamics_input(document)
                gate = report["evidence_gates"]["oncogenic_outcome_evidence"]
                self.assertFalse(gate["gate_passed_for_research_evidence"])
                self.assertIn(message, " ".join(gate["blocking_reasons"]))

    def test_editing_spatial_and_exposure_gates_have_distinct_requirements(self):
        document = complete_measured_ledger_only(make_input())
        document["evidence_ledger"]["editing_spatial_coverage"]["spatial_area_cell_coverage_complete"] = False
        report = simulate_pigmentation_dynamics_input(document)
        self.assertFalse(report["evidence_gates"]["editing_spatial_coverage_evidence"]["gate_passed_for_research_evidence"])
        self.assertTrue(report["evidence_gates"]["exposure_phenotype_measurement_evidence"]["gate_passed_for_research_evidence"])
        document = complete_measured_ledger_only(make_input())
        document["evidence_ledger"]["exposure_phenotype_measurement"]["old_new_pigment_measurement_complete"] = False
        report = simulate_pigmentation_dynamics_input(document)
        self.assertTrue(report["evidence_gates"]["editing_spatial_coverage_evidence"]["gate_passed_for_research_evidence"])
        self.assertFalse(report["evidence_gates"]["exposure_phenotype_measurement_evidence"]["gate_passed_for_research_evidence"])

    def test_all_claims_blocked_for_low_high_pigment_signaling_offtarget_and_withdrawal(self):
        variants = [
            make_region(initial_old=0.0, initial_new=0.0, initial_signaling=0.0),
            make_region(initial_old=1.0, initial_new=1.0, initial_signaling=1.0),
            make_region(loci=[make_locus(status="synthetic_declared", off_target_cell_fraction=0.0)], uv=[make_uv(start=0, end=1)]),
        ]
        for region in variants:
            with self.subTest(region=region["description"]):
                report = simulate_pigmentation_dynamics_input(make_input([make_scenario(regions=[region])]))
                for gate in report["biological_and_clinical_claim_gates"].values():
                    self.assertEqual(gate["status"], "not_established_by_this_simulator")
                    self.assertFalse(gate["claim_supported"])
                self.assertFalse(any(report["readiness"].values()))
                self.assertIsNone(report["computed_cancer_risk_multiplier"])


class PigmentationValidationAndCliChecks(unittest.TestCase):
    def test_invalid_schema_unknown_fields_and_numeric_validation(self):
        document = make_input()
        document["schema_id"] = "wrong/1"
        with self.assertRaisesRegex(ValueError, "schema_id"):
            simulate_pigmentation_dynamics_input(document)
        document = make_input()
        document["unknown"] = True
        with self.assertRaisesRegex(ValueError, "unknown field"):
            simulate_pigmentation_dynamics_input(document)
        region = make_region()
        region["initial_old_pigment_pool_index"] = True
        with self.assertRaisesRegex(ValueError, "booleans"):
            simulate_pigmentation_dynamics_input(make_input([make_scenario(regions=[region])]))
        region = make_region(initial_new=10 ** 1000)
        with self.assertRaisesRegex(ValueError, "finite number"):
            simulate_pigmentation_dynamics_input(make_input([make_scenario(regions=[region])]))
        region = make_region(initial_signaling=1.1)
        with self.assertRaisesRegex(ValueError, "between 0 and 1"):
            simulate_pigmentation_dynamics_input(make_input([make_scenario(regions=[region])]))

    def test_static_fraction_null_semantics_duplicates_and_window_ids(self):
        with self.assertRaisesRegex(ValueError, "all-null fractions require"):
            simulate_pigmentation_dynamics_input(make_input([make_scenario(regions=[make_region(loci=[make_locus(status="synthetic_declared")])])]))
        with self.assertRaisesRegex(ValueError, "supplied fractions require"):
            simulate_pigmentation_dynamics_input(make_input([make_scenario(regions=[make_region(loci=[make_locus(intended_clean_cell_fraction=0.2)])])]))
        with self.assertRaisesRegex(ValueError, "duplicate locus"):
            simulate_pigmentation_dynamics_input(make_input([make_scenario(regions=[make_region(loci=[make_locus(), make_locus()])])]))
        with self.assertRaisesRegex(ValueError, "duplicate region"):
            simulate_pigmentation_dynamics_input(make_input([make_scenario(regions=[make_region("same"), make_region("same")])]))
        with self.assertRaisesRegex(ValueError, "duplicate scenario"):
            simulate_pigmentation_dynamics_input(make_input([make_scenario("same"), make_scenario("same")]))
        with self.assertRaisesRegex(ValueError, "duplicate window"):
            simulate_pigmentation_dynamics_input(make_input([make_scenario(regions=[make_region(uv=[make_uv("same")], interventions=[make_intervention("same")])])]))

    def test_time_grid_window_alignment_and_scenario_caps(self):
        with self.assertRaisesRegex(ValueError, "must align"):
            simulate_pigmentation_dynamics_input(make_input(horizon=1.5, step=1))
        for horizon, step in ((0, 1), (-1, 1), (1, 0), (1, -1), (1, 2)):
            with self.subTest(horizon=horizon, step=step), self.assertRaises(ValueError):
                simulate_pigmentation_dynamics_input(make_input(horizon=horizon, step=step))
        region = make_region(uv=[make_uv(start=0.5, end=1)])
        with self.assertRaisesRegex(ValueError, "start_time must align"):
            simulate_pigmentation_dynamics_input(make_input([make_scenario(regions=[region])]))
        with self.assertRaisesRegex(ValueError, "at most"):
            simulate_pigmentation_dynamics_input(make_input([make_scenario(str(index)) for index in range(MAX_SCENARIOS + 1)]))
        with self.assertRaisesRegex(ValueError, str(MAX_STEPS)):
            simulate_pigmentation_dynamics_input(make_input(step=1.0 / (MAX_STEPS + 1)))

    def test_output_sample_active_id_and_encoded_byte_budgets(self):
        scenarios = [make_scenario(str(index)) for index in range(6)]
        with self.assertRaisesRegex(ValueError, f"{MAX_REGION_SAMPLES} regional samples"):
            simulate_pigmentation_dynamics_input(make_input(scenarios, horizon=1, step=1.0 / MAX_STEPS))
        region = make_region(uv=[make_uv(str(index)) for index in range(11)])
        with self.assertRaisesRegex(ValueError, f"{MAX_SAMPLED_ACTIVE_ID_REFERENCES} sampled active-ID references"):
            simulate_pigmentation_dynamics_input(make_input([make_scenario(regions=[region])], horizon=1, step=1.0 / MAX_STEPS))
        with mock.patch.object(dynamics, "MAX_OUTPUT_BYTES", 10):
            with self.assertRaisesRegex(ValueError, "report exceeds"):
                encode_pigmentation_dynamics({"schema_id": SCHEMA_ID, "payload": "too large"})

    def test_deterministic_repeat_strict_json_and_nonclaims(self):
        region = make_region(uv=[make_uv(start=0, end=1)], interventions=[make_intervention(start=0, end=1)])
        first = simulate_pigmentation_dynamics_input(make_input([make_scenario(regions=[region])]))
        second = simulate_pigmentation_dynamics_input(make_input([make_scenario(regions=[copy.deepcopy(region)])]))
        self.assertEqual(first, second)
        self.assertEqual(encode_pigmentation_dynamics(first), encode_pigmentation_dynamics(second))
        encoded = encode_pigmentation_dynamics(first)
        self.assertEqual(json.loads(encoded), first)
        self.assertNotIn(b"NaN", encoded)
        self.assertNotIn(b"Infinity", encoded)
        limitations = " ".join(first["limitations"])
        for phrase in ("not shade", "not wavelength-resolved", "no automatic edge", "Eumelanin", "spatial uniformity", "cosmetic durability", "cancer-risk multiplier"):
            self.assertIn(phrase, limitations)

    def test_cli_help_smoke_determinism_and_append_only_no_clobber(self):
        with redirect_stdout(io.StringIO()) as help_stdout, self.assertRaises(SystemExit) as help_exit:
            main(["simulate-pigmentation-dynamics", "--help"])
        self.assertEqual(help_exit.exception.code, 0)
        self.assertIn("--scenario", help_stdout.getvalue())
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "scenario.json"
            first = Path(directory) / "first.json"
            second = Path(directory) / "second.json"
            source.write_text(json.dumps(make_input()), encoding="utf-8")
            for output in (first, second):
                with redirect_stdout(io.StringIO()) as stdout:
                    self.assertEqual(main(["simulate-pigmentation-dynamics", "--scenario", str(source), "--out", str(output)]), 0)
                self.assertEqual(json.loads(stdout.getvalue())["schema_id"], SCHEMA_ID)
            self.assertEqual(first.read_bytes(), second.read_bytes())
            original = first.read_bytes()
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught:
                main(["simulate-pigmentation-dynamics", "--scenario", str(source), "--out", str(first)])
            self.assertEqual(caught.exception.code, 2)
            self.assertIn("append-only", stderr.getvalue())
            self.assertEqual(first.read_bytes(), original)

    def test_cli_invalid_input_has_bounded_error_without_traceback(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "bad.json"
            document = make_input()
            document["schema_id"] = "wrong/1"
            source.write_text(json.dumps(document), encoding="utf-8")
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught:
                main(["simulate-pigmentation-dynamics", "--scenario", str(source)])
            self.assertEqual(caught.exception.code, 2)
            self.assertIn("schema_id", stderr.getvalue())
            self.assertNotIn("Traceback", stderr.getvalue())

    def test_loader_rejects_duplicate_nonfinite_nonutf8_nested_and_oversized(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "bad.json"
            for raw in (b'{"schema_id": 1, "schema_id": 2}', b'{"horizon_time_units": NaN}', b"\xff{}", b"[]"):
                source.write_bytes(raw)
                with self.subTest(raw=raw), self.assertRaises(ValueError):
                    load_pigmentation_dynamics_input(source)
            source.write_text("[" * 10000 + "]" * 10000, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "JSON nesting is too deep"):
                load_pigmentation_dynamics_input(source)
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught:
                main(["simulate-pigmentation-dynamics", "--scenario", str(source)])
            self.assertEqual(caught.exception.code, 2)
            self.assertIn("JSON nesting is too deep", stderr.getvalue())
            self.assertNotIn("Traceback", stderr.getvalue())
            with mock.patch.object(dynamics, "MAX_INPUT_BYTES", 2):
                with self.assertRaisesRegex(ValueError, "exceeds 2 bytes"):
                    load_pigmentation_dynamics_input(source)

    def test_committed_demo_has_required_cases_withdrawal_spread_and_fail_closed_gates(self):
        path = Path(__file__).resolve().parents[1] / "examples" / "pigmentation_dynamics_demo.json"
        document = load_pigmentation_dynamics_input(path)
        self.assertEqual(document["provenance"]["record_kind"], "synthetic")
        report = simulate_pigmentation_dynamics_input(document)
        self.assertEqual(len(report["scenarios"]), 4)
        baseline, pulse, inhibition, uneven = report["scenarios"]
        self.assertEqual(baseline["post_withdrawal_records"], [])
        self.assertEqual(len(pulse["post_withdrawal_records"]), 2)
        self.assertEqual(len(inhibition["post_withdrawal_records"]), 4)
        self.assertGreater(pulse["regional_spread"]["signaling"]["maximum_sample_range"], 0.0)
        self.assertTrue(all("SYNTHETIC" in scenario["description"] for scenario in report["scenarios"]))
        self.assertEqual(report["scenario_comparisons"][-1]["identity_status"], "incompatible_region_definitions")
        self.assertTrue(uneven["coverage_summary"]["missing_or_unevaluable_cell_coverage_region_ids"])
        for gate in report["evidence_gates"].values():
            self.assertEqual(gate["evidence_status"], "not_assessed")
            self.assertFalse(gate["gate_passed_for_research_evidence"])
        self.assertFalse(any(report["readiness"].values()))


if __name__ == "__main__":
    unittest.main()
