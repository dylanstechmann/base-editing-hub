import copy
import io
import json
import math
import random
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

import baseevidence.spatial_clonal_dynamics as spatial_clonal_dynamics
from baseevidence.cli import main
from baseevidence.spatial_clonal_dynamics import (
    INPUT_SCHEMA_ID,
    MAX_SCENARIOS,
    MAX_STEPS,
    SCHEMA_ID,
    encode_spatial_clonal_dynamics,
    load_spatial_clonal_dynamics_input,
    simulate_spatial_clonal_dynamics_input,
)


def make_clone(
    clone_id="resident",
    *,
    role="resident",
    locus="locus-a",
    initial=1.0,
    altered=0,
    growth=0.0,
    notes="synthetic fixture; arbitrary value",
):
    return {
        "id": clone_id,
        "role": role,
        "locus": locus,
        "initial_global_cell_fraction": initial,
        "altered_alleles_per_cell": altered,
        "baseline_net_growth_per_year": growth,
        "notes": notes,
    }


def neutral_exposure(clones, horizon, exposure_id="neutral-exposure", start=0.0, multipliers=None):
    return {
        "id": exposure_id,
        "start_year": start,
        "end_year": horizon,
        "clone_net_growth_multipliers": {
            clone["id"]: 1.0 if multipliers is None else multipliers.get(clone["id"], 1.0)
            for clone in clones
        },
        "notes": "synthetic exposure coverage; not a compound parameter",
    }


def immobile_windows(clones, horizon):
    return [
        {
            "id": f"immobile-{clone['id']}",
            "clone_id": clone["id"],
            "start_year": 0.0,
            "end_year": horizon,
            "edges": [],
            "notes": "synthetic immobile coverage",
        }
        for clone in clones
    ]


def make_region(region_id, clones, *, horizon=1.0, coverage=1.0, thresholds=None, exposures=None):
    loci = {clone["locus"] for clone in clones}
    return {
        "id": region_id,
        "surveillance_cell_fraction": coverage,
        "detection_threshold_cell_fraction": (
            {locus: 0.1 for locus in loci} if thresholds is None else thresholds
        ),
        "clones": clones,
        "exposure_windows": (
            [neutral_exposure(clones, horizon)] if exposures is None else exposures
        ),
    }


def make_scenario(scenario_id="baseline", regions=None, clones=None, movements=None, horizon=1.0):
    if regions is None:
        regions = [make_region("region-a", clones or [make_clone()], horizon=horizon)]
    if movements is None:
        movements = immobile_windows(regions[0]["clones"], horizon)
    return {
        "id": scenario_id,
        "description": f"SYNTHETIC {scenario_id}; arbitrary values, not calibrated biology",
        "regions": regions,
        "movement_windows": movements,
    }


def make_input(scenarios=None, *, horizon=1.0, step=1.0, ploidy=2):
    return {
        "schema_id": INPUT_SCHEMA_ID,
        "horizon_years": horizon,
        "step_years": step,
        "ploidy": ploidy,
        "scenarios": scenarios if scenarios is not None else [make_scenario(horizon=horizon)],
    }


def two_clones(*, variant_initial=0.2, variant_growth=0.0, resident_growth=0.0, altered=1):
    return [
        make_clone("resident", initial=1.0 - variant_initial, growth=resident_growth),
        make_clone(
            "variant",
            role="preexisting_somatic",
            initial=variant_initial,
            altered=altered,
            growth=variant_growth,
        ),
    ]


def matching_regions(clones_a, clones_b, *, horizon=1.0, coverage_a=1.0, coverage_b=1.0, thresholds_a=None):
    return [
        make_region("region-a", clones_a, horizon=horizon, coverage=coverage_a, thresholds=thresholds_a),
        make_region("region-b", clones_b, horizon=horizon, coverage=coverage_b),
    ]


class SpatialClonalDynamicsChecks(unittest.TestCase):
    def run_model(self, scenarios=None, **overrides):
        horizon = overrides.get("horizon_years", 1.0)
        document = make_input(scenarios, horizon=horizon)
        document.update(overrides)
        return simulate_spatial_clonal_dynamics_input(document)

    def test_two_clone_exact_global_replicator_selection(self):
        scenario = make_scenario(clones=two_clones(variant_growth=0.3, resident_growth=-0.1))
        report = self.run_model([scenario])
        final = report["scenarios"][0]["samples"][-1]["global_clones"]
        variant_weight = 0.2 * math.exp(0.3)
        resident_weight = 0.8 * math.exp(-0.1)
        expected = variant_weight / (variant_weight + resident_weight)
        self.assertAlmostEqual(final["variant"]["global_cell_fraction"], expected, places=15)
        self.assertAlmostEqual(final["resident"]["global_cell_fraction"], 1.0 - expected, places=15)

    def test_neutral_selection_movement_and_global_conservation(self):
        clone_a = [make_clone("clone", initial=0.6, altered=1, growth=0.2)]
        clone_b = [make_clone("clone", initial=0.4, altered=1, growth=0.2)]
        regions = matching_regions(clone_a, clone_b, horizon=2)
        movement = [{
            "id": "bidirectional",
            "clone_id": "clone",
            "start_year": 0,
            "end_year": 2,
            "edges": [
                {"from": "region-a", "to": "region-b", "rate": 0.3},
                {"from": "region-b", "to": "region-a", "rate": 0.2},
            ],
        }]
        report = self.run_model([make_scenario(regions=regions, movements=movement, horizon=2)], horizon_years=2)
        totals = []
        for sample in report["scenarios"][0]["samples"]:
            self.assertAlmostEqual(sample["global_total_cell_fraction"], 1.0, places=14)
            self.assertAlmostEqual(sample["global_clones"]["clone"]["global_cell_fraction"], 1.0, places=14)
            regional_total = math.fsum(
                region["regional_total_global_cell_fraction"] for region in sample["regions"].values()
            )
            self.assertAlmostEqual(regional_total, 1.0, places=14)
            totals.append([region["regional_total_global_cell_fraction"] for region in sample["regions"].values()])
        self.assertNotEqual(totals[0], totals[-1])

    def test_zero_clone_is_structural_zero_without_mutation(self):
        regions = matching_regions(
            [make_clone("resident", initial=1.0), make_clone("zero", role="intended_clean", initial=0.0, altered=1)],
            [make_clone("resident", initial=0.0), make_clone("zero", role="intended_clean", initial=0.0, altered=1)],
        )
        movement = [
            {"id": "resident-move", "clone_id": "resident", "start_year": 0, "end_year": 1,
             "edges": [{"from": "region-a", "to": "region-b", "rate": 0.2}]},
            {"id": "zero-immobile", "clone_id": "zero", "start_year": 0, "end_year": 1, "edges": []},
        ]
        report = self.run_model([make_scenario(regions=regions, movements=movement)])
        final = report["scenarios"][0]["samples"][-1]
        self.assertGreater(final["regions"]["region-b"]["clones"]["resident"]["global_cell_fraction"], 0.0)
        for sample in report["scenarios"][0]["samples"]:
            self.assertEqual(sample["global_clones"]["zero"]["global_cell_fraction"], 0.0)
            self.assertIsNone(sample["global_clones"]["zero"]["log_global_cell_fraction"])

    def test_overlapping_region_exposures_multiply(self):
        clones = two_clones(variant_initial=0.4, variant_growth=0.25)
        exposures = [
            neutral_exposure(clones, 2, "window-a", multipliers={"variant": 2.0}),
            {
                "id": "window-b", "start_year": 1, "end_year": 2,
                "clone_net_growth_multipliers": {"resident": 1.0, "variant": 3.0},
            },
        ]
        scenario = make_scenario(
            regions=[make_region("region-a", clones, horizon=2, exposures=exposures)],
            horizon=2,
        )
        report = self.run_model([scenario], horizon_years=2)
        samples = report["scenarios"][0]["samples"]
        self.assertEqual([sample["active_exposure_window_ids"]["region-a"] for sample in samples],
                         [["window-a"], ["window-a", "window-b"], []])
        expected = 0.4
        for rate, sample in zip((0.5, 1.5), samples[1:], strict=True):
            numerator = expected * math.exp(rate)
            expected = numerator / (numerator + 1.0 - expected)
            self.assertAlmostEqual(sample["global_clones"]["variant"]["global_cell_fraction"], expected, places=14)

    def test_empty_movement_windows_leave_regional_masses_unchanged(self):
        regions = matching_regions(
            two_clones(variant_initial=0.2),
            two_clones(variant_initial=0.0),
        )
        # Normalize the two regional rows to global mass one.
        regions[0]["clones"][0]["initial_global_cell_fraction"] = 0.5
        regions[0]["clones"][1]["initial_global_cell_fraction"] = 0.1
        regions[1]["clones"][0]["initial_global_cell_fraction"] = 0.4
        regions[1]["clones"][1]["initial_global_cell_fraction"] = 0.0
        report = self.run_model([make_scenario(regions=regions)])
        samples = report["scenarios"][0]["samples"]
        for region_id in ("region-a", "region-b"):
            for clone_id in ("resident", "variant"):
                self.assertEqual(
                    samples[-1]["regions"][region_id]["clones"][clone_id]["global_cell_fraction"],
                    samples[0]["regions"][region_id]["clones"][clone_id]["global_cell_fraction"],
                )

    def test_directed_edge_matches_independent_hand_calculation(self):
        regions = matching_regions(
            [make_clone("clone", initial=0.6)],
            [make_clone("clone", initial=0.4)],
        )
        movement = [{"id": "directed", "clone_id": "clone", "start_year": 0, "end_year": 1,
                     "edges": [{"from": "region-a", "to": "region-b", "rate": 0.3}]}]
        report = self.run_model([make_scenario(regions=regions, movements=movement)])
        final = report["scenarios"][0]["samples"][-1]["regions"]
        expected_a = 0.6 * math.exp(-0.3)
        expected_b = 0.4 + 0.6 * (-math.expm1(-0.3))
        self.assertAlmostEqual(final["region-a"]["clones"]["clone"]["global_cell_fraction"], expected_a, places=15)
        self.assertAlmostEqual(final["region-b"]["clones"]["clone"]["global_cell_fraction"], expected_b, places=15)
        self.assertAlmostEqual(expected_a + expected_b, 1.0, places=15)

    def test_overlapping_directed_edges_add_before_transfer(self):
        regions = matching_regions([make_clone("clone", initial=0.8)], [make_clone("clone", initial=0.2)])
        movements = [
            {"id": "edge-a", "clone_id": "clone", "start_year": 0, "end_year": 1,
             "edges": [{"from": "region-a", "to": "region-b", "rate": 0.1}]},
            {"id": "edge-b", "clone_id": "clone", "start_year": 0, "end_year": 1,
             "edges": [{"from": "region-a", "to": "region-b", "rate": 0.2}]},
        ]
        report = self.run_model([make_scenario(regions=regions, movements=movements)])
        final = report["scenarios"][0]["samples"][-1]["regions"]
        self.assertAlmostEqual(final["region-a"]["clones"]["clone"]["global_cell_fraction"], 0.8 * math.exp(-0.3), places=15)

    def test_bidirectional_grid_refinement_approaches_continuous_two_state_solution(self):
        rate = 0.4
        errors = []
        continuous_a = (1.0 + math.exp(-2.0 * rate)) / 2.0
        for step in (1.0, 0.5, 0.25):
            with self.subTest(step=step):
                regions = matching_regions(
                    [make_clone("clone", initial=1.0)],
                    [make_clone("clone", initial=0.0)],
                    horizon=1.0,
                )
                for region in regions:
                    region["exposure_windows"] = [neutral_exposure(region["clones"], step)]
                    region["exposure_windows"][0]["end_year"] = 1.0
                movement = [{
                    "id": "symmetric", "clone_id": "clone", "start_year": 0, "end_year": 1,
                    "edges": [
                        {"from": "region-a", "to": "region-b", "rate": rate},
                        {"from": "region-b", "to": "region-a", "rate": rate},
                    ],
                }]
                document = make_input([make_scenario(regions=regions, movements=movement)], step=step)
                report = simulate_spatial_clonal_dynamics_input(document)
                final = report["scenarios"][0]["samples"][-1]["regions"]
                actual_a = final["region-a"]["clones"]["clone"]["global_cell_fraction"]
                count = round(1.0 / step)
                discrete_a = (1.0 + (2.0 * math.exp(-rate * step) - 1.0) ** count) / 2.0
                self.assertAlmostEqual(actual_a, discrete_a, places=14)
                self.assertAlmostEqual(final["region-b"]["clones"]["clone"]["global_cell_fraction"], 1.0 - discrete_a, places=14)
                errors.append(abs(actual_a - continuous_a))
        self.assertGreater(errors[0], errors[1])
        self.assertGreater(errors[1], errors[2])
        self.assertLess(errors[-1], 0.025)

    def test_tiny_positive_movement_is_not_flushed_to_structural_zero(self):
        tiny = math.ulp(0.0)
        regions = matching_regions([make_clone("clone", initial=tiny)], [make_clone("clone", initial=0.0)])
        # A tiny positive mass cannot sum alone to one; use a second immobile clone as remainder.
        for region in regions:
            region["clones"].append(make_clone("remainder", role="other_engineered", initial=0.0))
            region["exposure_windows"] = [neutral_exposure(region["clones"], 1)]
        regions[0]["clones"][1]["initial_global_cell_fraction"] = 1.0 - tiny
        regions[1]["clones"][1]["initial_global_cell_fraction"] = 0.0
        movements = [
            {"id": "tiny-edge", "clone_id": "clone", "start_year": 0, "end_year": 1,
             "edges": [{"from": "region-a", "to": "region-b", "rate": tiny}]},
            {"id": "remainder-still", "clone_id": "remainder", "start_year": 0, "end_year": 1, "edges": []},
        ]
        report = self.run_model([make_scenario(regions=regions, movements=movements)])
        destination = report["scenarios"][0]["samples"][-1]["regions"]["region-b"]["clones"]["clone"]
        self.assertTrue(destination["global_cell_fraction_float_underflow"])
        self.assertEqual(destination["global_cell_fraction"], 0.0)
        self.assertIsNotNone(destination["log_global_cell_fraction"])
        self.assertTrue(math.isfinite(destination["log_global_cell_fraction"]))
        self.assertNotIn(b"Infinity", encode_spatial_clonal_dynamics(report))

    def test_extreme_selection_emits_strict_json_and_finite_underflow_logs(self):
        tiny = math.ulp(0.0)
        clones = [
            make_clone("resident", initial=1.0, growth=-1_000_000.0),
            make_clone("variant", role="preexisting_somatic", initial=tiny, growth=1_000_000.0, altered=1),
        ]
        report = self.run_model([make_scenario(clones=clones)])
        encoded = encode_spatial_clonal_dynamics(report)
        self.assertEqual(json.loads(encoded), report)
        self.assertNotIn(b"NaN", encoded)
        self.assertNotIn(b"Infinity", encoded)
        resident = report["scenarios"][0]["samples"][-1]["global_clones"]["resident"]
        self.assertTrue(resident["global_cell_fraction_float_underflow"])
        self.assertTrue(math.isfinite(resident["log_global_cell_fraction"]))

    def test_regional_global_vaf_roles_and_aggregates(self):
        roles = [
            make_clone("resident", initial=0.25),
            make_clone("somatic", role="preexisting_somatic", initial=0.01, altered=1),
            make_clone("clean", role="intended_clean", initial=0.2, altered=1),
            make_clone("bystander", role="unintended_bystander", initial=0.02, altered=1),
            make_clone("off-target", role="unintended_off_target", initial=0.01, altered=1),
            make_clone("other", role="other_engineered", initial=0.01, altered=1),
        ]
        zeros = [make_clone(clone["id"], role=clone["role"], initial=0.0, altered=clone["altered_alleles_per_cell"]) for clone in roles]
        zeros[0]["initial_global_cell_fraction"] = 0.5
        regions = matching_regions(roles, zeros)
        report = self.run_model([make_scenario(regions=regions)])
        sample = report["scenarios"][0]["samples"][0]
        clean_a = sample["regions"]["region-a"]["clones"]["clean"]
        clean_global = sample["global_clones"]["clean"]
        self.assertAlmostEqual(clean_a["within_region_cell_fraction"], 0.4)
        self.assertAlmostEqual(clean_a["regional_locus_variant_allele_fraction"], 0.2)
        self.assertAlmostEqual(clean_global["global_cell_fraction"], 0.2)
        self.assertAlmostEqual(clean_global["global_locus_variant_allele_fraction"], 0.1)
        self.assertAlmostEqual(sample["role_global_cell_fractions"]["resident"], 0.75)
        self.assertAlmostEqual(sample["regions"]["region-a"]["role_global_cell_fractions"]["intended_clean"], 0.2)
        self.assertAlmostEqual(sample["intended_clean_global_cell_fraction"], 0.2)
        self.assertAlmostEqual(sample["unintended_edit_global_cell_fraction"], 0.03)

    def test_surveillance_partition_detection_bounds_and_zero_coverage(self):
        variant_a = make_clone("variant", role="intended_clean", initial=0.2, altered=1)
        resident_a = make_clone("resident", initial=0.3)
        variant_b = make_clone("variant", role="intended_clean", initial=0.1, altered=1)
        resident_b = make_clone("resident", initial=0.4)
        regions = matching_regions(
            [resident_a, variant_a], [resident_b, variant_b], coverage_a=0.25, coverage_b=0.0,
            thresholds_a={"locus-a": 0.1},
        )
        report = self.run_model([make_scenario(regions=regions)])
        sample = report["scenarios"][0]["samples"][0]
        self.assertAlmostEqual(sample["regions"]["region-a"]["evaluated_global_cell_fraction"], 0.125)
        self.assertAlmostEqual(sample["regions"]["region-a"]["unevaluated_global_cell_fraction"], 0.375)
        self.assertEqual(sample["regions"]["region-b"]["evaluated_global_cell_fraction"], 0.0)
        self.assertAlmostEqual(sample["regions"]["region-b"]["unevaluated_global_cell_fraction"], 0.5)
        value = sample["global_clones"]["variant"]
        self.assertAlmostEqual(value["detected_global_cell_fraction_lower_bound"], 0.05)
        self.assertAlmostEqual(value["unresolved_global_cell_fraction_upper_bound"], 0.3)
        self.assertAlmostEqual(value["global_cell_fraction"], 0.3)
        self.assertEqual(value["sampled_threshold_positive_region_ids"], ["region-a"])
        self.assertEqual(value["sampled_threshold_positive_region_count"], 1)
        self.assertEqual(value["unevaluated_region_ids"], ["region-a", "region-b"])
        self.assertFalse(sample["regions"]["region-b"]["clones"]["variant"]["clone_threshold_met"])
        self.assertIsNone(sample["regions"]["region-b"]["clones"]["variant"]["clone_threshold_observable_global_cell_fraction"])

    def test_below_threshold_has_null_observables(self):
        clones = two_clones(variant_initial=0.2)
        region = make_region("region-a", clones, coverage=1.0, thresholds={"locus-a": 0.9})
        report = self.run_model([make_scenario(regions=[region])])
        sample = report["scenarios"][0]["samples"][0]
        value = sample["global_clones"]["variant"]
        self.assertFalse(sample["regions"]["region-a"]["clones"]["variant"]["clone_threshold_met"])
        self.assertIsNone(sample["regions"]["region-a"]["clones"]["variant"]["clone_threshold_observable_within_region_cell_fraction"])
        self.assertEqual(value["detected_global_cell_fraction_lower_bound"], 0.0)
        self.assertAlmostEqual(value["unresolved_global_cell_fraction_upper_bound"], 0.2)

    def test_zero_threshold_detects_positive_covered_clone_not_structural_zero(self):
        clones = two_clones(variant_initial=0.2)
        region = make_region("region-a", clones, coverage=1.0, thresholds={"locus-a": 0.0})
        report = self.run_model([make_scenario(regions=[region])])
        sample = report["scenarios"][0]["samples"][0]
        variant = sample["regions"]["region-a"]["clones"]["variant"]
        self.assertTrue(variant["clone_threshold_met"])
        self.assertAlmostEqual(variant["clone_threshold_observable_within_region_cell_fraction"], 0.2)
        self.assertAlmostEqual(sample["global_clones"]["variant"]["detected_global_cell_fraction_lower_bound"], 0.2)

        zero_clones = two_clones(variant_initial=0.0)
        zero_region = make_region("region-a", zero_clones, coverage=1.0, thresholds={"locus-a": 0.0})
        zero_report = self.run_model([make_scenario(regions=[zero_region])])
        self.assertFalse(zero_report["scenarios"][0]["samples"][0]["regions"]["region-a"]["clones"]["variant"]["clone_threshold_met"])

    def test_first_sampled_detection_is_grid_censored(self):
        growth = math.log(3.0)
        clones = two_clones(variant_initial=0.1, variant_growth=growth)
        region = make_region("region-a", clones, thresholds={"locus-a": 0.2})
        report = self.run_model([make_scenario(regions=[region])])
        crossing = math.log(0.2 * 0.9 / (0.1 * 0.8)) / growth
        self.assertGreater(crossing, 0.5)
        self.assertLess(crossing, 1.0)
        scenario = report["scenarios"][0]
        self.assertEqual(scenario["global_clone_summary"]["variant"]["first_sampled_detected_threshold_year"], 1.0)
        self.assertEqual(scenario["region_clone_summary"]["region-a"]["variant"]["first_sampled_regional_threshold_year"], 1.0)

    def test_final_comparison_metrics_and_underflow_null_linear_deltas(self):
        baseline = make_scenario("baseline", clones=two_clones(variant_initial=0.1))
        comparator = make_scenario("comparator", clones=two_clones(variant_initial=0.2))
        report = self.run_model([baseline, comparator])
        comparison = report["scenario_comparisons"][0]
        global_delta = comparison["global_clone_final_deltas"]["variant"]["deltas"]
        regional_delta = comparison["regional_clone_final_deltas"]["variant"]["regions"]["region-a"]
        self.assertAlmostEqual(global_delta["global_cell_fraction"]["linear_delta"], 0.1)
        self.assertAlmostEqual(global_delta["global_locus_variant_allele_fraction"]["linear_delta"], 0.05)
        self.assertAlmostEqual(global_delta["global_cell_fraction"]["log2_ratio"], 1.0)
        self.assertAlmostEqual(regional_delta["within_region_cell_fraction"]["linear_delta"], 0.1)
        self.assertAlmostEqual(regional_delta["regional_locus_variant_allele_fraction"]["linear_delta"], 0.05)

        tiny = math.ulp(0.0)
        def extreme(scenario_id, multiplier):
            clones = [
                make_clone("resident", initial=1.0),
                make_clone("variant", role="preexisting_somatic", initial=tiny, altered=1, growth=-1000.0),
            ]
            exposures = [neutral_exposure(clones, 1, multipliers={"variant": multiplier})]
            return make_scenario(
                scenario_id,
                regions=[make_region("region-a", clones, exposures=exposures)],
            )
        extreme_report = self.run_model([extreme("baseline", 1.0), extreme("comparator", 2.0)])
        delta = extreme_report["scenario_comparisons"][0]["global_clone_final_deltas"]["variant"]["deltas"]["global_cell_fraction"]
        self.assertIsNone(delta["linear_delta"])
        self.assertEqual(delta["status"], "underflowed_operand")
        self.assertAlmostEqual(delta["log2_ratio"], -1000.0 / math.log(2.0), places=12)

    def test_identity_missing_growth_and_surveillance_mismatches_null_deltas(self):
        cases = {
            "role": {"role": "other_engineered"},
            "locus": {"locus": "locus-b"},
            "altered_alleles_per_cell": {"altered": 1},
            "baseline_net_growth_per_year": {"growth": 0.2},
        }
        for field, override in cases.items():
            with self.subTest(field=field):
                baseline = make_scenario("baseline")
                changed = make_clone("resident", **override)
                comparator = make_scenario("comparator", clones=[changed])
                report = self.run_model([baseline, comparator])
                value = report["scenario_comparisons"][0]["global_clone_final_deltas"]["resident"]
                self.assertEqual(value["status"], "incompatible_identity")
                self.assertEqual(value["mismatched_identity_fields"], [field])
                self.assertIsNone(value["deltas"])
        missing = self.run_model([
            make_scenario("baseline"),
            make_scenario("comparator", clones=[make_clone("different", role="other_engineered", altered=1)]),
        ])
        self.assertEqual(missing["scenario_comparisons"][0]["global_clone_final_deltas"]["resident"]["status"], "unmatched")

        baseline = make_scenario("baseline")
        comparator = make_scenario("comparator", regions=[make_region("region-a", [make_clone()], coverage=0.5)])
        coverage = self.run_model([baseline, comparator])
        value = coverage["scenario_comparisons"][0]["global_clone_final_deltas"]["resident"]
        self.assertEqual(value["status"], "incompatible_surveillance_coverage")
        self.assertIsNone(value["deltas"])
        self.assertEqual(coverage["scenario_comparisons"][0]["mismatched_surveillance_region_ids"], ["region-a"])

        threshold_comparator = make_scenario(
            "comparator",
            regions=[make_region("region-a", [make_clone()], thresholds={"locus-a": 0.2})],
        )
        thresholds = self.run_model([baseline, threshold_comparator])
        comparison = thresholds["scenario_comparisons"][0]
        self.assertEqual(comparison["region_compatibility_status"], "incompatible_detection_thresholds")
        self.assertEqual(comparison["mismatched_detection_threshold_region_ids"], ["region-a"])
        self.assertIsNone(comparison["global_clone_final_deltas"]["resident"]["deltas"])
        self.assertIsNone(comparison["regional_clone_final_deltas"]["resident"]["deltas"])

    def test_deterministic_replay_and_static_claim_gates(self):
        scenario = make_scenario(clones=two_clones(variant_growth=0.1))
        first = self.run_model([scenario])
        second = self.run_model([copy.deepcopy(scenario)])
        self.assertEqual(first, second)
        self.assertEqual(encode_spatial_clonal_dynamics(first), encode_spatial_clonal_dynamics(second))
        self.assertEqual(first["schema_id"], SCHEMA_ID)
        self.assertEqual(set(first["claim_assessment"]), {
            "spatial_delivery_editing", "clone_movement", "tissue_function", "oncogenic_outcomes", "clinical_readiness",
        })
        for claim in first["claim_assessment"].values():
            self.assertEqual(claim["status"], "not_assessed")
            self.assertFalse(claim["claim_supported"])
            self.assertTrue(claim["blocking_reasons"])
        limitations = " ".join(first["limitations"])
        for phrase in ("no absolute cell counts", "No mutation acquisition", "No immune surveillance", "No lineage transitions",
                       "first-order operator splitting", "Non-detection is not absence", "not assay sensitivity"):
            self.assertIn(phrase, limitations)

    def test_zero_regional_total_has_null_within_fraction_and_vaf(self):
        regions = matching_regions(
            [make_clone("resident", initial=1.0)],
            [make_clone("resident", initial=0.0)],
        )
        report = self.run_model([make_scenario(regions=regions)])
        empty = report["scenarios"][0]["samples"][0]["regions"]["region-b"]["clones"]["resident"]
        self.assertIsNone(empty["within_region_cell_fraction"])
        self.assertIsNone(empty["regional_locus_variant_allele_fraction"])
        summary = report["scenarios"][0]["region_clone_summary"]["region-b"]["resident"]
        self.assertIsNone(summary["max_within_region_cell_fraction"])


class SpatialClonalAuditRegressionChecks(unittest.TestCase):
    def run_model(self, scenarios, **overrides):
        horizon = overrides.get("horizon_years", 1.0)
        document = make_input(scenarios, horizon=horizon)
        document.update(overrides)
        return simulate_spatial_clonal_dynamics_input(document)

    def assert_conservative_bounds(self, sample):
        for value in sample["global_clones"].values():
            lower = value["detected_global_cell_fraction_lower_bound"]
            true = value["global_cell_fraction"]
            upper = value["unresolved_global_cell_fraction_upper_bound"]
            self.assertLessEqual(lower, true)
            self.assertLessEqual(true, upper)
            log_true = value["log_global_cell_fraction"]
            log_lower = value["log_detected_global_cell_fraction_lower_bound"]
            log_upper = value["log_unresolved_global_cell_fraction_upper_bound"]
            if log_true is not None:
                if log_lower is not None:
                    self.assertLessEqual(log_lower, log_true)
                self.assertIsNotNone(log_upper)
                self.assertLessEqual(log_true, log_upper)
            for prefix in (
                "global_cell_fraction",
                "detected_global_cell_fraction_lower_bound",
                "unresolved_global_cell_fraction_upper_bound",
            ):
                if value[f"log_{prefix}"] is not None and value[prefix] == 0.0:
                    self.assertTrue(value[f"{prefix}_float_underflow"])

    def test_log_domain_exposure_composition_tiny_growth_regression(self):
        clones = two_clones(variant_initial=0.2, variant_growth=1e-320)
        exposures = [
            neutral_exposure(clones, 1, f"exposure-{index}", multipliers={"variant": 1e6})
            for index in range(52)
        ]
        region = make_region("region-a", clones, exposures=exposures)
        report = self.run_model([make_scenario(regions=[region])])
        # Independently: 1e-320 * (1e6)**52 = 1e-8 exactly.
        variant_weight = 0.2 * math.exp(1e-8)
        expected = variant_weight / (variant_weight + 0.8)
        self.assertAlmostEqual(
            report["scenarios"][0]["samples"][-1]["global_clones"]["variant"]["global_cell_fraction"],
            expected,
            places=13,
        )

        zero = copy.deepcopy(exposures)
        zero[-1]["clone_net_growth_multipliers"]["variant"] = 0.0
        zero_region = make_region("region-a", clones, exposures=zero)
        zero_report = self.run_model([make_scenario(regions=[zero_region])])
        self.assertEqual(
            zero_report["scenarios"][0]["samples"][-1]["global_clones"]["variant"]["global_cell_fraction"],
            0.2,
        )
        zero_growth = two_clones(variant_initial=0.2, variant_growth=0.0)
        zero_growth_region = make_region("region-a", zero_growth, exposures=exposures)
        zero_growth_report = self.run_model([make_scenario(regions=[zero_growth_region])])
        self.assertEqual(
            zero_growth_report["scenarios"][0]["samples"][-1]["global_clones"]["variant"]["global_cell_fraction"],
            0.2,
        )

    def test_effective_exponent_beyond_float_range_is_clear_error(self):
        clones = two_clones(variant_initial=0.2, variant_growth=1e6)
        exposures = [
            neutral_exposure(clones, 1, f"exposure-{index}", multipliers={"variant": 1e6})
            for index in range(52)
        ]
        region = make_region("region-a", clones, exposures=exposures)
        with self.assertRaisesRegex(ValueError, "exceeds finite float range"):
            self.run_model([make_scenario(regions=[region])])

    def test_threshold_equality_rounding_regression(self):
        regions = matching_regions(
            [
                make_clone("resident", initial=0.12),
                make_clone("variant", role="preexisting_somatic", initial=0.03, altered=1),
            ],
            [
                make_clone("resident", initial=0.85),
                make_clone("variant", role="preexisting_somatic", initial=0.0, altered=1),
            ],
            coverage_a=1.0,
            coverage_b=0.0,
            thresholds_a={"locus-a": 0.2},
        )
        self.assertEqual(0.03 / (0.12 + 0.03), 0.2)
        report = self.run_model([make_scenario(regions=regions)])
        sample = report["scenarios"][0]["samples"][0]
        regional = sample["regions"]["region-a"]["clones"]["variant"]
        self.assertTrue(regional["clone_threshold_met"])
        value = sample["global_clones"]["variant"]
        self.assertEqual(value["sampled_threshold_positive_region_ids"], ["region-a"])
        self.assertAlmostEqual(value["detected_global_cell_fraction_lower_bound"], 0.03)
        self.assert_conservative_bounds(sample)

    def assert_roundoff_upper_reproduction(self, masses, coverages, detected):
        def log_sum_exp(values):
            present = [value for value in values if value is not None]
            if not present:
                return None
            maximum = max(present)
            return maximum + math.log(math.fsum(math.exp(value - maximum) for value in present))

        logs = [math.log(value) for value in masses]
        raw_global = log_sum_exp(logs)
        raw_upper_parts = []
        for log_mass, coverage, detected_flag in zip(logs, coverages, detected, strict=True):
            evaluated = log_mass + math.log(coverage)
            unevaluated = log_mass + math.log1p(-coverage) if coverage < 1.0 else None
            raw_upper_parts.extend((evaluated, unevaluated))
        raw_upper = log_sum_exp(raw_upper_parts)
        self.assertLess(raw_upper, raw_global)  # Independent pre-clamp one-ulp reproduction.

        regions = []
        threshold = 0.0 if all(detected) else 1.0
        for index, region_id in enumerate(("region-a", "region-b", "region-c")):
            regions.append(make_region(
                region_id,
                [
                    make_clone("resident", initial=0.01),
                    make_clone("variant", role="preexisting_somatic", initial=masses[index], altered=1),
                ],
                coverage=coverages[index],
                thresholds={"locus-a": threshold},
            ))
        regions.append(make_region(
            "region-d",
            [
                make_clone("resident", initial=1.0 - math.fsum(masses) - 0.03),
                make_clone("variant", role="preexisting_somatic", initial=0.0, altered=1),
            ],
            thresholds={"locus-a": threshold},
        ))
        report = self.run_model([make_scenario(regions=regions)])
        for sample in report["scenarios"][0]["samples"]:
            value = sample["global_clones"]["variant"]
            self.assertEqual(
                value["log_unresolved_global_cell_fraction_upper_bound"],
                value["log_global_cell_fraction"],
            )
            self.assertEqual(
                value["unresolved_global_cell_fraction_upper_bound"],
                value["global_cell_fraction"],
            )
            self.assert_conservative_bounds(sample)

    def test_surveillance_roundoff_reproduction_below_threshold(self):
        self.assert_roundoff_upper_reproduction(
            [2.9459589289182526e-08, 3.915971093572452e-11, 2.692052146052375e-05],
            [0.25, 1.0, 0.75],
            [False, False, False],
        )

    def test_surveillance_roundoff_reproduction_detected_multisource(self):
        self.assert_roundoff_upper_reproduction(
            [0.16055710688041608, 0.27003605255351765, 0.058934286560111945],
            [0.75, 0.9, 0.99],
            [True, True, True],
        )

    def test_randomized_adversarial_surveillance_bound_invariants(self):
        rng = random.Random(20261216)
        coverages = (0.0, math.ulp(0.0), 1e-12, 0.01, 0.5, 0.999999, 1.0)
        thresholds = (0.0, math.ulp(0.0), 1e-12, 0.2, 0.9, 1.0)
        scenarios = []
        for scenario_index in range(12):
            raw_masses = [rng.random() for _ in range(6)]
            raw_masses[scenario_index % 6] = 0.0
            raw_masses[(scenario_index + 3) % 6] = math.ulp(0.0)
            total = math.fsum(raw_masses)
            probabilities = [value / total for value in raw_masses]
            regions = []
            for region_index, region_id in enumerate(("region-a", "region-b", "region-c")):
                regions.append(make_region(
                    region_id,
                    [
                        make_clone("resident", initial=probabilities[2 * region_index]),
                        make_clone(
                            "variant",
                            role="preexisting_somatic",
                            initial=probabilities[2 * region_index + 1],
                            altered=1,
                        ),
                    ],
                    coverage=rng.choice(coverages),
                    thresholds={"locus-a": rng.choice(thresholds)},
                ))
            scenarios.append(make_scenario(f"adversarial-{scenario_index}", regions=regions))
        report = self.run_model(scenarios)
        for scenario in report["scenarios"]:
            for sample in scenario["samples"]:
                self.assert_conservative_bounds(sample)

    def test_multiclone_three_region_fan_in_out_conserves_selection_masses(self):
        region_ids = ("region-a", "region-b", "region-c")
        initial = {
            "region-a": {"alpha": 0.2, "beta": 0.1},
            "region-b": {"alpha": 0.1, "beta": 0.2},
            "region-c": {"alpha": 0.1, "beta": 0.3},
        }
        growth = {"alpha": 0.2, "beta": -0.1}
        multipliers = {
            "region-a": {"alpha": 2.0, "beta": 0.5},
            "region-b": {"alpha": 0.5, "beta": 2.0},
            "region-c": {"alpha": 1.5, "beta": 1.0},
        }
        regions = []
        for region_id in region_ids:
            clones = [
                make_clone("alpha", role="preexisting_somatic", initial=initial[region_id]["alpha"], altered=1, growth=0.2),
                make_clone("beta", role="unintended_off_target", initial=initial[region_id]["beta"], altered=1, growth=-0.1),
            ]
            regions.append(make_region(
                region_id,
                clones,
                exposures=[neutral_exposure(clones, 1, multipliers=multipliers[region_id])],
            ))
        movements = [
            {"id": "alpha-fan-in-a", "clone_id": "alpha", "start_year": 0, "end_year": 1,
             "edges": [{"from": "region-a", "to": "region-c", "rate": 0.1},
                       {"from": "region-b", "to": "region-c", "rate": 0.1}]},
            {"id": "alpha-fan-in-b", "clone_id": "alpha", "start_year": 0, "end_year": 1,
             "edges": [{"from": "region-a", "to": "region-c", "rate": 0.1},
                       {"from": "region-b", "to": "region-c", "rate": 0.2},
                       {"from": "region-a", "to": "region-b", "rate": 0.1}]},
            {"id": "beta-fan-out", "clone_id": "beta", "start_year": 0, "end_year": 1,
             "edges": [{"from": "region-c", "to": "region-a", "rate": 0.25},
                       {"from": "region-c", "to": "region-b", "rate": 0.15},
                       {"from": "region-a", "to": "region-b", "rate": 0.1}]},
        ]
        report = self.run_model([make_scenario(regions=regions, movements=movements)])
        scenario = report["scenarios"][0]
        self.assertEqual(
            scenario["samples"][0]["active_movement_window_ids"]["alpha"],
            ["alpha-fan-in-a", "alpha-fan-in-b"],
        )
        weights = {
            region_id: {
                clone_id: initial[region_id][clone_id] * math.exp(growth[clone_id] * multipliers[region_id][clone_id])
                for clone_id in ("alpha", "beta")
            }
            for region_id in region_ids
        }
        normalizer = math.fsum(value for region in weights.values() for value in region.values())
        final = scenario["samples"][-1]
        for clone_id in ("alpha", "beta"):
            expected = math.fsum(weights[region_id][clone_id] for region_id in region_ids) / normalizer
            value = final["global_clones"][clone_id]
            self.assertAlmostEqual(value["global_cell_fraction"], expected, places=14)
            self.assertAlmostEqual(value["log_global_cell_fraction"], math.log(expected), places=12)
            self.assertTrue(math.isfinite(value["log_global_cell_fraction"]))
        self.assertAlmostEqual(final["global_total_cell_fraction"], 1.0, places=14)
        self.assertAlmostEqual(math.fsum(
            region["regional_total_global_cell_fraction"] for region in final["regions"].values()
        ), 1.0, places=14)

    def test_tiny_rate_three_region_fan_in_out_preserves_positive_logs(self):
        tiny = math.ulp(0.0)
        regions = [
            make_region("region-a", [make_clone("clone", initial=0.1)]),
            make_region("region-b", [make_clone("clone", initial=0.1)]),
            make_region("region-c", [make_clone("clone", initial=0.0)]),
        ]
        for region in regions:
            region["clones"].append(make_clone("remainder", role="other_engineered", initial=0.0))
            region["exposure_windows"] = [neutral_exposure(region["clones"], 1)]
        regions[2]["clones"][1]["initial_global_cell_fraction"] = 0.8
        movements = [
            {"id": "tiny-fan-in", "clone_id": "clone", "start_year": 0, "end_year": 1,
             "edges": [{"from": "region-a", "to": "region-c", "rate": tiny},
                       {"from": "region-b", "to": "region-c", "rate": tiny}]},
            {"id": "tiny-cross", "clone_id": "clone", "start_year": 0, "end_year": 1,
             "edges": [{"from": "region-a", "to": "region-b", "rate": tiny},
                       {"from": "region-b", "to": "region-a", "rate": tiny}]},
            {"id": "remainder-immobile", "clone_id": "remainder", "start_year": 0, "end_year": 1, "edges": []},
        ]
        report = self.run_model([make_scenario(regions=regions, movements=movements)])
        final = report["scenarios"][0]["samples"][-1]
        for region_id in ("region-a", "region-b", "region-c"):
            log_mass = final["regions"][region_id]["clones"]["clone"]["log_global_cell_fraction"]
            self.assertIsNotNone(log_mass)
            self.assertTrue(math.isfinite(log_mass))
        self.assertTrue(final["regions"]["region-c"]["clones"]["clone"]["global_cell_fraction_float_underflow"])
        self.assertAlmostEqual(final["global_clones"]["clone"]["global_cell_fraction"], 0.2, places=15)

    def test_active_id_reference_budget_review_case_fails_preflight(self):
        clones = [make_clone()]
        exposures = [neutral_exposure(clones, 1_000, "x" * 200) for _ in range(64)]
        for index, exposure in enumerate(exposures):
            exposure["id"] = f"{index:02d}-" + "x" * 197
        region = make_region("region-a", clones, horizon=1_000, exposures=exposures)
        scenario = make_scenario(regions=[region], horizon=1_000)
        with self.assertRaisesRegex(ValueError, "active-ID reference budget"):
            self.run_model([scenario], horizon_years=1_000, step_years=0.1)

    def test_active_id_character_budget_includes_clone_movement(self):
        clones = [make_clone()]
        movements = []
        for index in range(3):
            movements.append({
                "id": f"{index:02d}-" + "m" * 197,
                "clone_id": "resident",
                "start_year": 0,
                "end_year": 1_000,
                "edges": [],
            })
        scenario = make_scenario(clones=clones, movements=movements, horizon=1_000)
        with self.assertRaisesRegex(ValueError, "active-ID character budget"):
            self.run_model([scenario], horizon_years=1_000, step_years=0.1)

    def test_encoder_enforces_report_byte_cap_incrementally(self):
        with mock.patch.object(spatial_clonal_dynamics, "MAX_REPORT_BYTES", 24):
            with self.assertRaisesRegex(ValueError, "serialized bytes"):
                encode_spatial_clonal_dynamics({"payload": "abcdefghijklmnopqrstuvwxyz"})
        with mock.patch.object(spatial_clonal_dynamics, "MAX_REPORT_BYTES", 1_000_000):
            encoded = encode_spatial_clonal_dynamics({"payload": [1, 2, 3]})
            self.assertEqual(json.loads(encoded), {"payload": [1, 2, 3]})


class SpatialClonalValidationChecks(unittest.TestCase):
    def test_schema_unknown_fields_and_bad_types(self):
        document = make_input()
        document["schema_id"] = "wrong/1"
        with self.assertRaisesRegex(ValueError, "schema_id"):
            simulate_spatial_clonal_dynamics_input(document)
        document = make_input()
        document["unexpected"] = True
        with self.assertRaisesRegex(ValueError, "unknown field"):
            simulate_spatial_clonal_dynamics_input(document)
        with self.assertRaisesRegex(ValueError, "must be an object"):
            simulate_spatial_clonal_dynamics_input([])
        clone = make_clone()
        del clone["notes"]
        with self.assertRaisesRegex(ValueError, "missing required"):
            simulate_spatial_clonal_dynamics_input(make_input([make_scenario(clones=[clone])]))

    def test_nonfinite_boolean_fraction_and_rate_validation(self):
        for value in (True, math.nan, math.inf, -math.inf):
            with self.subTest(value=value):
                document = make_input()
                document["horizon_years"] = value
                with self.assertRaises(ValueError):
                    simulate_spatial_clonal_dynamics_input(document)
                with self.assertRaises(ValueError):
                    simulate_spatial_clonal_dynamics_input(make_input([make_scenario(clones=[make_clone(growth=value)])]))
                region = make_region("region-a", [make_clone()], coverage=value)
                with self.assertRaises(ValueError):
                    simulate_spatial_clonal_dynamics_input(make_input([make_scenario(regions=[region])]))
        for rate in (-1.0, 1_000_001.0):
            regions = matching_regions([make_clone("clone", initial=0.5)], [make_clone("clone", initial=0.5)])
            movement = [{"id": "bad-rate", "clone_id": "clone", "start_year": 0, "end_year": 1,
                         "edges": [{"from": "region-a", "to": "region-b", "rate": rate}]}]
            with self.subTest(rate=rate), self.assertRaises(ValueError):
                simulate_spatial_clonal_dynamics_input(make_input([make_scenario(regions=regions, movements=movement)]))
        with self.assertRaises(ValueError):
            simulate_spatial_clonal_dynamics_input(make_input([make_scenario(clones=[make_clone(growth=1_000_001.0)])]))

    def test_initial_sum_region_identity_and_threshold_maps(self):
        clones = two_clones()
        clones[0]["initial_global_cell_fraction"] = 0.7
        with self.assertRaisesRegex(ValueError, "sum to 1"):
            simulate_spatial_clonal_dynamics_input(make_input([make_scenario(clones=clones)]))
        regions = matching_regions([make_clone("same")], [make_clone("same", growth=0.1)])
        with self.assertRaisesRegex(ValueError, "must match the first region"):
            simulate_spatial_clonal_dynamics_input(make_input([make_scenario(regions=regions)]))
        for thresholds in ({}, {"locus-a": 0.1, "locus-b": 0.1}):
            region = make_region("region-a", [make_clone()], thresholds=thresholds)
            with self.subTest(thresholds=thresholds), self.assertRaisesRegex(ValueError, "threshold"):
                simulate_spatial_clonal_dynamics_input(make_input([make_scenario(regions=[region])]))

    def test_exposure_coverage_alignment_multipliers_and_duplicates(self):
        clones = [make_clone()]
        bad = neutral_exposure(clones, 1)
        bad["start_year"] = 0.5
        region = make_region("region-a", clones, exposures=[bad])
        with self.assertRaisesRegex(ValueError, "align"):
            simulate_spatial_clonal_dynamics_input(make_input([make_scenario(regions=[region])]))
        region = make_region("region-a", clones, exposures=[])
        with self.assertRaisesRegex(ValueError, "cover every interval"):
            simulate_spatial_clonal_dynamics_input(make_input([make_scenario(regions=[region])]))
        bad = neutral_exposure(clones, 1)
        bad["clone_net_growth_multipliers"] = {}
        region = make_region("region-a", clones, exposures=[bad])
        with self.assertRaisesRegex(ValueError, "every region clone"):
            simulate_spatial_clonal_dynamics_input(make_input([make_scenario(regions=[region])]))
        bad = neutral_exposure(clones, 1)
        bad["clone_net_growth_multipliers"]["resident"] = True
        region = make_region("region-a", clones, exposures=[bad])
        with self.assertRaisesRegex(ValueError, "booleans"):
            simulate_spatial_clonal_dynamics_input(make_input([make_scenario(regions=[region])]))
        region = make_region("region-a", clones, exposures=[neutral_exposure(clones, 1, "same"), neutral_exposure(clones, 1, "same")])
        with self.assertRaisesRegex(ValueError, "duplicate exposure"):
            simulate_spatial_clonal_dynamics_input(make_input([make_scenario(regions=[region])]))

    def test_movement_coverage_ids_and_edge_validation(self):
        with self.assertRaisesRegex(ValueError, "cover every clone"):
            simulate_spatial_clonal_dynamics_input(make_input([make_scenario(movements=[])]))
        regions = matching_regions([make_clone("clone", initial=0.5)], [make_clone("clone", initial=0.5)])
        base = {"id": "move", "clone_id": "clone", "start_year": 0, "end_year": 1,
                "edges": [{"from": "region-a", "to": "region-b", "rate": 0.1}]}
        with self.assertRaisesRegex(ValueError, "duplicate scenario-wide"):
            simulate_spatial_clonal_dynamics_input(make_input([make_scenario(regions=regions, movements=[base, base])]))
        for edge in (
            {"from": "region-a", "to": "region-a", "rate": 0.1},
            {"from": "region-a", "to": "unknown", "rate": 0.1},
        ):
            movement = dict(base, edges=[edge])
            with self.subTest(edge=edge), self.assertRaises(ValueError):
                simulate_spatial_clonal_dynamics_input(make_input([make_scenario(regions=regions, movements=[movement])]))
        duplicate = dict(base, edges=[base["edges"][0], base["edges"][0]])
        with self.assertRaisesRegex(ValueError, "duplicate directed edge"):
            simulate_spatial_clonal_dynamics_input(make_input([make_scenario(regions=regions, movements=[duplicate])]))
        regions_gap = matching_regions(
            [make_clone("clone", initial=0.5)], [make_clone("clone", initial=0.5)], horizon=2,
        )
        gap = dict(base, start_year=1, end_year=2)
        with self.assertRaisesRegex(ValueError, "cover every integration interval"):
            simulate_spatial_clonal_dynamics_input(
                make_input([make_scenario(regions=regions_gap, movements=[gap], horizon=2)], horizon=2)
            )
        unknown = dict(base, clone_id="unknown")
        with self.assertRaisesRegex(ValueError, "unknown"):
            simulate_spatial_clonal_dynamics_input(make_input([make_scenario(regions=regions, movements=[unknown])]))

    def test_time_scenario_and_sample_bounds(self):
        document = make_input(horizon=1.0, step=1.0 / (MAX_STEPS + 1))
        with self.assertRaisesRegex(ValueError, str(MAX_STEPS)):
            simulate_spatial_clonal_dynamics_input(document)
        scenarios = [make_scenario(str(index)) for index in range(MAX_SCENARIOS + 1)]
        with self.assertRaisesRegex(ValueError, "at most"):
            simulate_spatial_clonal_dynamics_input(make_input(scenarios))
        with self.assertRaisesRegex(ValueError, "finite grid index"):
            simulate_spatial_clonal_dynamics_input(make_input(step=math.ulp(0.0)))
        with self.assertRaisesRegex(ValueError, "finite number"):
            simulate_spatial_clonal_dynamics_input(make_input(horizon=10 ** 1000))


class SpatialClonalCliChecks(unittest.TestCase):
    def test_stdout_exclusive_output_and_determinism(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "input.json"
            output = Path(directory) / "nested" / "report.json"
            source.write_text(json.dumps(make_input()), encoding="utf-8")
            with redirect_stdout(io.StringIO()) as stdout:
                self.assertEqual(main(["simulate-spatial-clonal-dynamics", "--scenario", str(source), "--out", str(output)]), 0)
            report = json.loads(stdout.getvalue())
            self.assertEqual(report["schema_id"], SCHEMA_ID)
            self.assertEqual(output.read_bytes(), encode_spatial_clonal_dynamics(report))
            output.write_bytes(b"preserve-existing-output\n")
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught:
                main(["simulate-spatial-clonal-dynamics", "--scenario", str(source), "--out", str(output)])
            self.assertEqual(caught.exception.code, 2)
            self.assertIn("append-only", stderr.getvalue())
            self.assertEqual(output.read_bytes(), b"preserve-existing-output\n")

    def test_cli_invalid_schema_is_controlled_error(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "bad.json"
            document = make_input()
            document["schema_id"] = "wrong/1"
            source.write_text(json.dumps(document), encoding="utf-8")
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught:
                main(["simulate-spatial-clonal-dynamics", "--scenario", str(source)])
            self.assertEqual(caught.exception.code, 2)
            self.assertIn("schema_id", stderr.getvalue())
            self.assertNotIn("Traceback", stderr.getvalue())

    def test_json_loader_rejects_duplicates_nonfinite_and_non_utf8(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "bad.json"
            for raw in (b'{"schema_id": 1, "schema_id": 2}', b'{"horizon_years": NaN}', b"\xff"):
                source.write_bytes(raw)
                with self.subTest(raw=raw), self.assertRaises(ValueError):
                    load_spatial_clonal_dynamics_input(source)

    def test_oversized_and_deeply_nested_input_fail_cleanly(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "bad.json"
            source.write_bytes(b" " * (spatial_clonal_dynamics.MAX_INPUT_BYTES + 1))
            with self.assertRaisesRegex(ValueError, "exceeds"):
                load_spatial_clonal_dynamics_input(source)
            source.write_text("[" * 10_000 + "0" + "]" * 10_000, encoding="utf-8")
            with self.assertRaises(ValueError) as caught:
                load_spatial_clonal_dynamics_input(source)
            self.assertEqual(str(caught.exception), "JSON nesting is too deep")

    def test_cli_deep_nesting_is_controlled_error(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "deep.json"
            source.write_text("[" * 10_000 + "0" + "]" * 10_000, encoding="utf-8")
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught:
                main(["simulate-spatial-clonal-dynamics", "--scenario", str(source)])
            self.assertEqual(caught.exception.code, 2)
            self.assertIn("JSON nesting is too deep", stderr.getvalue())
            self.assertNotIn("Traceback", stderr.getvalue())

    def test_committed_demo_is_synthetic_three_way_comparison(self):
        path = Path(__file__).resolve().parents[1] / "examples" / "spatial_clonal_dynamics_demo.json"
        document = load_spatial_clonal_dynamics_input(path)
        report = simulate_spatial_clonal_dynamics_input(document)
        encoded = encode_spatial_clonal_dynamics(report)
        self.assertEqual(json.loads(encoded), report)
        self.assertNotIn(b"NaN", encoded)
        self.assertNotIn(b"Infinity", encoded)
        self.assertLessEqual(len(encoded), spatial_clonal_dynamics.MAX_REPORT_BYTES)
        self.assertGreater(report["resource_usage"]["active_id_references"], 0)
        self.assertGreater(report["resource_usage"]["active_id_characters"], 0)
        self.assertEqual(len(report["scenarios"]), 3)
        self.assertIn("no-edit", report["scenarios"][0]["id"])
        self.assertIn("immobile", report["scenarios"][1]["id"])
        self.assertIn("movement", report["scenarios"][2]["id"])
        self.assertIn("SYNTHETIC", json.dumps(document))
        self.assertTrue(any(region["surveillance_cell_fraction"] == 0.0 for region in document["scenarios"][1]["regions"]))
        immobile = report["scenarios"][1]
        moving = report["scenarios"][2]
        self.assertTrue(all(not window["edges"] for window in immobile["movement_windows"]))
        self.assertTrue(any(window["edges"] for window in moving["movement_windows"]))
        self.assertEqual(len(report["scenario_comparisons"]), 2)


if __name__ == "__main__":
    unittest.main()
