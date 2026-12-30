import copy
import io
import json
import math
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from baseevidence.cli import main
from baseevidence.clonal_dynamics import (
    INPUT_SCHEMA_ID,
    MAX_SCENARIOS,
    MAX_STEPS,
    SCHEMA_ID,
    encode_clonal_dynamics,
    load_clonal_dynamics_input,
    simulate_clonal_dynamics,
    simulate_clonal_dynamics_input,
)


def make_clone(
    clone_id="resident",
    *,
    role="resident",
    locus="locus-a",
    initial=1.0,
    altered=0,
    growth=0.0,
    notes="synthetic fixture",
):
    return {
        "id": clone_id,
        "role": role,
        "locus": locus,
        "initial_cell_fraction": initial,
        "altered_alleles_per_cell": altered,
        "baseline_net_growth_per_year": growth,
        "notes": notes,
    }


def make_scenario(scenario_id="baseline", clones=None, exposures=None):
    scenario = {
        "id": scenario_id,
        "description": f"Synthetic {scenario_id} scenario; not calibrated biology",
        "clones": clones if clones is not None else [make_clone()],
    }
    if exposures is not None:
        scenario["exposure_windows"] = exposures
    return scenario


def make_input(scenarios=None):
    return {
        "schema_id": INPUT_SCHEMA_ID,
        "horizon_years": 1,
        "step_years": 1,
        "ploidy": 2,
        "detection_threshold_cell_fraction": {"locus-a": 0.001},
        "scenarios": scenarios if scenarios is not None else [make_scenario()],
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


class ClonalDynamicsChecks(unittest.TestCase):
    def run_model(self, scenarios=None, **overrides):
        document = make_input(scenarios)
        document.update(overrides)
        return simulate_clonal_dynamics(
            document["scenarios"],
            horizon_years=document["horizon_years"],
            step_years=document["step_years"],
            ploidy=document["ploidy"],
            detection_threshold_cell_fraction=document["detection_threshold_cell_fraction"],
        )

    def test_neutral_case_invariance_even_with_shared_exposure(self):
        exposure = {
            "id": "shared-neutral-exposure",
            "start_year": 0,
            "end_year": 1,
            "clone_net_growth_multipliers": {"resident": 2.0, "variant": 2.0},
        }
        scenario = make_scenario(
            clones=two_clones(variant_initial=0.2, variant_growth=0.1, resident_growth=0.1),
            exposures=[exposure],
        )
        report = self.run_model([scenario], horizon_years=2, step_years=1)
        for sample in report["scenarios"][0]["samples"]:
            self.assertAlmostEqual(sample["clones"]["resident"]["cell_fraction"], 0.8, places=15)
            self.assertAlmostEqual(sample["clones"]["variant"]["cell_fraction"], 0.2, places=15)
            self.assertEqual(sum(sample["role_cell_fractions"].values()), 1.0)

    def test_exact_two_clone_analytic_result(self):
        scenario = make_scenario(
            clones=two_clones(variant_initial=0.2, variant_growth=0.3, resident_growth=-0.1)
        )
        report = self.run_model([scenario])
        final = report["scenarios"][0]["samples"][1]["clones"]
        variant_weight = 0.2 * math.exp(0.3)
        resident_weight = 0.8 * math.exp(-0.1)
        expected = variant_weight / (variant_weight + resident_weight)
        self.assertAlmostEqual(final["variant"]["cell_fraction"], expected, places=15)
        self.assertAlmostEqual(final["resident"]["cell_fraction"], 1.0 - expected, places=15)

    def test_max_exponent_shift_avoids_shared_scale_overflow(self):
        scenario = make_scenario(
            clones=two_clones(variant_initial=0.2, variant_growth=1000.0, resident_growth=-1000.0)
        )
        report = self.run_model([scenario])
        final = report["scenarios"][0]["samples"][-1]["clones"]
        self.assertEqual(final["variant"]["cell_fraction"], 1.0)
        self.assertEqual(final["resident"]["cell_fraction"], 0.0)
        self.assertTrue(final["resident"]["cell_fraction_float_underflow"])
        self.assertTrue(math.isfinite(final["resident"]["log_cell_fraction"]))
        self.assertEqual(math.fsum(value["cell_fraction"] for value in final.values()), 1.0)

    def test_mass_conservation_and_nonnegativity(self):
        scenario = make_scenario(
            clones=two_clones(variant_initial=1e-12, variant_growth=2.0, resident_growth=-0.3)
        )
        report = self.run_model([scenario], horizon_years=10, step_years=1)
        for sample in report["scenarios"][0]["samples"]:
            fractions = [clone["cell_fraction"] for clone in sample["clones"].values()]
            self.assertTrue(all(fraction >= 0.0 for fraction in fractions))
            self.assertAlmostEqual(math.fsum(fractions), 1.0, places=14)

    def test_zero_clone_remains_exactly_zero(self):
        scenario = make_scenario(
            clones=two_clones(variant_initial=0.0, variant_growth=5.0, resident_growth=-1.0)
        )
        report = self.run_model([scenario], horizon_years=3, step_years=1)
        for sample in report["scenarios"][0]["samples"]:
            self.assertEqual(sample["clones"]["variant"]["cell_fraction"], 0.0)
            self.assertEqual(sample["clones"]["variant"]["locus_variant_allele_fraction"], 0.0)
        summary = report["scenarios"][0]["clone_summary"]["variant"]
        self.assertIsNone(summary["cell_fraction_fold_change"])
        self.assertEqual(summary["cell_fraction_fold_change_status"], "undefined_zero_denominator")
        self.assertIsNone(summary["log2_cell_fraction_fold_change"])
        self.assertIsNone(summary["first_sampled_clone_threshold_year"])

    def test_selective_advantage_has_expected_direction(self):
        advantageous = make_scenario(
            "advantage",
            clones=two_clones(variant_initial=0.1, variant_growth=0.2, resident_growth=0.0),
        )
        disadvantageous = make_scenario(
            "disadvantage",
            clones=two_clones(variant_initial=0.1, variant_growth=-0.2, resident_growth=0.0),
        )
        report = self.run_model([advantageous, disadvantageous])
        first, second = report["scenarios"]
        self.assertGreater(first["samples"][-1]["clones"]["variant"]["cell_fraction"], 0.1)
        self.assertLess(second["samples"][-1]["clones"]["variant"]["cell_fraction"], 0.1)

    def test_exposure_on_off_and_overlap_match_piecewise_analytic_rates(self):
        exposures = [
            {
                "id": "window-a",
                "start_year": 0,
                "end_year": 2,
                "clone_net_growth_multipliers": {"resident": 1.0, "variant": 2.0},
            },
            {
                "id": "window-b",
                "start_year": 1,
                "end_year": 3,
                "clone_net_growth_multipliers": {"resident": 1.0, "variant": 3.0},
            },
        ]
        scenario = make_scenario(
            clones=two_clones(variant_initial=0.4, variant_growth=0.25),
            exposures=exposures,
        )
        report = self.run_model([scenario], horizon_years=3, step_years=1)
        samples = report["scenarios"][0]["samples"]
        self.assertEqual([sample["active_exposure_window_ids"] for sample in samples], [
            ["window-a"], ["window-a", "window-b"], ["window-b"], []
        ])
        expected = 0.4
        for effective_rate, sample in zip((0.5, 1.5, 0.75), samples[1:], strict=True):
            numerator = expected * math.exp(effective_rate)
            expected = numerator / (numerator + (1.0 - expected))
            self.assertAlmostEqual(sample["clones"]["variant"]["cell_fraction"], expected, places=14)

    def test_zero_exposure_multiplier_zeroes_growth_not_cell_fraction(self):
        exposure = {
            "id": "zero-effective-growth",
            "start_year": 0,
            "end_year": 1,
            "clone_net_growth_multipliers": {"resident": 1.0, "variant": 0.0},
        }
        scenario = make_scenario(
            clones=two_clones(variant_initial=0.4, variant_growth=0.5),
            exposures=[exposure],
        )
        report = self.run_model([scenario], horizon_years=2, step_years=1)
        samples = report["scenarios"][0]["samples"]
        self.assertEqual(samples[1]["clones"]["variant"]["cell_fraction"], 0.4)
        self.assertGreater(samples[2]["clones"]["variant"]["cell_fraction"], 0.4)

    def test_heterozygous_homozygous_and_haploid_locus_vaf(self):
        heterozygous = make_scenario("heterozygous", clones=[
            make_clone("edited", role="intended_clean", initial=1.0, altered=1)
        ])
        homozygous = make_scenario("homozygous", clones=[
            make_clone("edited", role="intended_clean", initial=1.0, altered=2)
        ])
        diploid = self.run_model([heterozygous, homozygous])
        self.assertEqual(
            diploid["scenarios"][0]["samples"][0]["clones"]["edited"]["locus_variant_allele_fraction"],
            0.5,
        )
        self.assertEqual(
            diploid["scenarios"][1]["samples"][0]["clones"]["edited"]["locus_variant_allele_fraction"],
            1.0,
        )
        haploid = self.run_model([heterozygous], ploidy=1)
        self.assertEqual(
            haploid["scenarios"][0]["samples"][0]["clones"]["edited"]["locus_variant_allele_fraction"],
            1.0,
        )

    def test_below_threshold_retains_underlying_state_and_nulls_observables(self):
        scenario = make_scenario(clones=two_clones(variant_initial=0.001))
        report = self.run_model([scenario], detection_threshold_cell_fraction={"locus-a": 0.01})
        value = report["scenarios"][0]["samples"][0]["clones"]["variant"]
        self.assertAlmostEqual(value["cell_fraction"], 0.001)
        self.assertAlmostEqual(value["locus_variant_allele_fraction"], 0.0005)
        self.assertFalse(value["clone_threshold_met"])
        self.assertIsNone(value["clone_threshold_observable_cell_fraction"])
        self.assertIsNone(value["clone_threshold_observable_locus_variant_allele_fraction"])
        self.assertIsNone(report["scenarios"][0]["clone_summary"]["variant"]["first_sampled_clone_threshold_year"])

    def test_clone_threshold_and_zero_threshold_do_not_mean_absence(self):
        at_threshold = self.run_model(
            [make_scenario(clones=two_clones(variant_initial=0.001))],
            detection_threshold_cell_fraction={"locus-a": 0.001},
        )
        value = at_threshold["scenarios"][0]["samples"][0]["clones"]["variant"]
        self.assertTrue(value["clone_threshold_met"])
        self.assertAlmostEqual(value["clone_threshold_observable_cell_fraction"], 0.001)
        zero = self.run_model(
            [make_scenario(clones=two_clones(variant_initial=0.0))],
            detection_threshold_cell_fraction={"locus-a": 0.0},
        )
        self.assertFalse(zero["scenarios"][0]["samples"][0]["clones"]["variant"]["clone_threshold_met"])

    def test_role_totals_intended_and_unintended_fractions(self):
        clones = [
            make_clone("resident", initial=0.79),
            make_clone("somatic", role="preexisting_somatic", initial=0.01),
            make_clone("clean", role="intended_clean", initial=0.15, altered=1),
            make_clone("bystander", role="unintended_bystander", initial=0.03, altered=1),
            make_clone("off-target", role="unintended_off_target", initial=0.01, altered=1),
            make_clone("other", role="other_engineered", initial=0.01, altered=1),
        ]
        report = self.run_model([make_scenario(clones=clones)])
        sample = report["scenarios"][0]["samples"][0]
        self.assertEqual(set(sample["role_cell_fractions"]), {
            "resident", "preexisting_somatic", "intended_clean", "unintended_bystander",
            "unintended_off_target", "other_engineered",
        })
        self.assertAlmostEqual(sample["intended_clean_cell_fraction"], 0.15)
        self.assertAlmostEqual(sample["unintended_edit_cell_fraction"], 0.04)
        self.assertAlmostEqual(report["scenarios"][0]["role_summary"]["intended_clean"]["final_cell_fraction"], 0.15)

    def test_all_rare_unintended_role_logs_survive_linear_underflow(self):
        tiny = math.ulp(0.0)
        clones = [
            make_clone("resident", initial=1.0),
            make_clone(
                "bystander",
                role="unintended_bystander",
                initial=tiny,
                altered=1,
                growth=-2000.0,
            ),
            make_clone(
                "off-target",
                role="unintended_off_target",
                initial=tiny,
                altered=1,
                growth=-2000.0,
            ),
        ]
        report = self.run_model([make_scenario(clones=clones)])
        final = report["scenarios"][0]["samples"][-1]
        self.assertEqual(final["unintended_edit_cell_fraction"], 0.0)
        self.assertTrue(final["unintended_edit_cell_fraction_float_underflow"])
        self.assertTrue(math.isfinite(final["log_unintended_edit_cell_fraction"]))
        for role in ("unintended_bystander", "unintended_off_target"):
            self.assertEqual(final["role_cell_fractions"][role], 0.0)
            self.assertTrue(final["role_cell_fraction_float_underflow"][role])
            self.assertTrue(math.isfinite(final["log_role_cell_fractions"][role]))

    def test_first_sampled_threshold_and_fold_change_summaries(self):
        exposures = [{
            "id": "brief-selection",
            "start_year": 0,
            "end_year": 1,
            "clone_net_growth_multipliers": {"resident": 1.0, "variant": 2.0},
        }]
        scenario = make_scenario(
            clones=two_clones(variant_initial=0.001, variant_growth=2.0),
            exposures=exposures,
        )
        report = self.run_model(
            [scenario],
            horizon_years=2,
            step_years=1,
            detection_threshold_cell_fraction={"locus-a": 0.005},
        )
        summary = report["scenarios"][0]["clone_summary"]["variant"]
        self.assertEqual(summary["first_sampled_clone_threshold_year"], 1.0)
        self.assertGreater(summary["max_cell_fraction"], summary["initial_cell_fraction"])
        self.assertGreater(summary["cell_fraction_fold_change"], 1.0)

    def test_pairwise_deltas_are_arithmetic_against_first_scenario(self):
        baseline = make_scenario("baseline", clones=two_clones(variant_initial=0.1))
        comparator = make_scenario("comparator", clones=two_clones(variant_initial=0.2))
        report = self.run_model([baseline, comparator])
        self.assertEqual(len(report["scenario_comparisons"]), 1)
        comparison = report["scenario_comparisons"][0]
        self.assertEqual(comparison["baseline_scenario_id"], "baseline")
        variant = comparison["clone_deltas"]["variant"]
        self.assertEqual(variant["status"], "comparable")
        initial = variant["deltas"]["initial_cell_fraction"]
        final = variant["deltas"]["final_cell_fraction"]
        final_vaf = variant["deltas"]["final_locus_variant_allele_fraction"]
        self.assertAlmostEqual(initial["linear_delta"], 0.1)
        self.assertEqual(initial["status"], "defined")
        self.assertAlmostEqual(initial["log2_ratio"], 1.0)
        self.assertAlmostEqual(final["linear_delta"], 0.1)
        self.assertEqual(final["status"], "defined")
        self.assertAlmostEqual(final["log2_ratio"], 1.0)
        self.assertAlmostEqual(final_vaf["linear_delta"], 0.05)
        self.assertAlmostEqual(final_vaf["log2_ratio"], 1.0)
        resident = comparison["role_cell_fraction_deltas"]["resident"]["final_cell_fraction"]
        self.assertAlmostEqual(resident["linear_delta"], -0.1)
        self.assertEqual(resident["status"], "defined")
        self.assertLess(resident["log2_ratio"], 0.0)
        self.assertNotIn("safe", json.dumps(comparison).lower())

    def test_underflowed_comparisons_use_null_linear_deltas_and_log2_ratios(self):
        tiny = math.ulp(0.0)

        def clones(growth):
            return [
                make_clone("resident", initial=1.0),
                make_clone(
                    "clean",
                    role="intended_clean",
                    initial=tiny,
                    altered=1,
                    growth=growth,
                ),
                make_clone(
                    "off-target",
                    role="unintended_off_target",
                    initial=tiny,
                    altered=1,
                    growth=growth,
                ),
            ]

        baseline = make_scenario("baseline", clones=clones(-1000.0))
        comparator = make_scenario("comparator", clones=clones(-2000.0))
        report = self.run_model([baseline, comparator])
        comparison = report["scenario_comparisons"][0]
        expected_log2 = -1000.0 / math.log(2.0)
        clone_metrics = comparison["clone_deltas"]["off-target"]["deltas"]
        for metric in ("final_cell_fraction", "final_locus_variant_allele_fraction"):
            value = clone_metrics[metric]
            self.assertIsNone(value["linear_delta"])
            self.assertEqual(value["status"], "underflowed_operand")
            self.assertAlmostEqual(value["log2_ratio"], expected_log2, places=12)
        self.assertEqual(clone_metrics["initial_cell_fraction"]["linear_delta"], 0.0)
        self.assertEqual(clone_metrics["initial_cell_fraction"]["status"], "defined")
        self.assertEqual(clone_metrics["initial_cell_fraction"]["log2_ratio"], 0.0)
        for role in ("intended_clean", "unintended_off_target"):
            value = comparison["role_cell_fraction_deltas"][role]["final_cell_fraction"]
            self.assertIsNone(value["linear_delta"])
            self.assertEqual(value["status"], "underflowed_operand")
            self.assertAlmostEqual(value["log2_ratio"], expected_log2, places=12)
        for aggregate in (
            "final_intended_clean_cell_fraction_delta",
            "final_unintended_edit_cell_fraction_delta",
        ):
            value = comparison[aggregate]
            self.assertIsNone(value["linear_delta"])
            self.assertEqual(value["status"], "underflowed_operand")
            self.assertAlmostEqual(value["log2_ratio"], expected_log2, places=12)
        self.assertNotIn(b"Infinity", encode_clonal_dynamics(report))

    def test_unmatched_comparison_clone_has_null_delta(self):
        baseline = make_scenario("baseline")
        comparator = make_scenario("comparator", clones=[
            make_clone("different", role="other_engineered", initial=1.0, altered=1)
        ])
        report = self.run_model([baseline, comparator])
        deltas = report["scenario_comparisons"][0]["clone_deltas"]
        self.assertEqual(deltas["resident"]["status"], "unmatched")
        self.assertIsNone(deltas["resident"]["deltas"])
        self.assertEqual(deltas["different"]["status"], "unmatched")
        self.assertIsNone(deltas["different"]["deltas"])

    def test_log_state_recovers_after_linear_underflow_with_grid_refinement(self):
        final_fractions = []
        for step in (1.0, 0.5):
            with self.subTest(step=step):
                clones = [
                    make_clone("major", initial=0.5, altered=1, growth=1000.0),
                    make_clone(
                        "minor",
                        role="preexisting_somatic",
                        initial=0.5,
                        altered=1,
                        growth=1.0,
                    ),
                ]
                exposure = {
                    "id": "later-minor-advantage",
                    "start_year": 1,
                    "end_year": 2,
                    "clone_net_growth_multipliers": {"major": 0.0, "minor": 1000.0},
                }
                report = self.run_model(
                    [make_scenario(clones=clones, exposures=[exposure])],
                    horizon_years=2,
                    step_years=step,
                )
                samples = report["scenarios"][0]["samples"]
                midpoint = samples[round(1.0 / step)]
                minor = midpoint["clones"]["minor"]
                self.assertEqual(minor["cell_fraction"], 0.0)
                self.assertTrue(minor["cell_fraction_float_underflow"])
                self.assertTrue(math.isfinite(minor["log_cell_fraction"]))
                self.assertEqual(minor["locus_variant_allele_fraction"], 0.0)
                self.assertTrue(minor["locus_variant_allele_fraction_float_underflow"])
                self.assertTrue(math.isfinite(minor["log_locus_variant_allele_fraction"]))
                self.assertEqual(midpoint["role_cell_fractions"]["preexisting_somatic"], 0.0)
                self.assertTrue(midpoint["role_cell_fraction_float_underflow"]["preexisting_somatic"])
                self.assertTrue(math.isfinite(midpoint["log_role_cell_fractions"]["preexisting_somatic"]))
                final = samples[-1]["clones"]["minor"]
                self.assertFalse(final["cell_fraction_float_underflow"])
                self.assertAlmostEqual(final["cell_fraction"], math.exp(1.0) / (1.0 + math.exp(1.0)), places=13)
                final_fractions.append(final["cell_fraction"])
        self.assertAlmostEqual(final_fractions[0], final_fractions[1], places=13)

    def test_same_id_identity_mismatches_have_no_comparable_deltas(self):
        cases = {
            "locus": {"locus": "locus-b"},
            "altered_alleles_per_cell": {"altered": 1},
            "role": {"role": "other_engineered"},
        }
        for field, override in cases.items():
            with self.subTest(field=field):
                baseline = make_scenario("baseline")
                comparator_clone = make_clone("resident", initial=1.0, **override)
                comparator = make_scenario("comparator", clones=[comparator_clone])
                thresholds = {"locus-a": 0.1, "locus-b": 0.1} if field == "locus" else {"locus-a": 0.1}
                report = self.run_model(
                    [baseline, comparator],
                    detection_threshold_cell_fraction=thresholds,
                )
                value = report["scenario_comparisons"][0]["clone_deltas"]["resident"]
                self.assertEqual(value["status"], "incompatible_identity")
                self.assertEqual(value["mismatched_identity_fields"], [field])
                self.assertIsNone(value["deltas"])
                self.assertIn("baseline_identity", value)
                self.assertIn("scenario_identity", value)

    def test_wild_type_and_mixed_same_locus_use_clone_cell_thresholds(self):
        clones = [
            make_clone("wild-type", initial=0.9, altered=0),
            make_clone("variant", role="preexisting_somatic", initial=0.1, altered=1),
        ]
        report = self.run_model(
            [make_scenario(clones=clones)],
            detection_threshold_cell_fraction={"locus-a": 0.2},
        )
        sample = report["scenarios"][0]["samples"][0]
        wild_type = sample["clones"]["wild-type"]
        variant = sample["clones"]["variant"]
        self.assertTrue(wild_type["clone_threshold_met"])
        self.assertEqual(wild_type["clone_threshold_observable_cell_fraction"], 0.9)
        self.assertEqual(wild_type["clone_threshold_observable_locus_variant_allele_fraction"], 0.0)
        self.assertFalse(variant["clone_threshold_met"])
        self.assertAlmostEqual(variant["locus_variant_allele_fraction"], 0.05)
        self.assertIsNone(variant["clone_threshold_observable_locus_variant_allele_fraction"])
        self.assertNotIn("assay_detected", wild_type)
        summaries = report["scenarios"][0]["clone_summary"]
        self.assertEqual(summaries["wild-type"]["first_sampled_clone_threshold_year"], 0.0)
        self.assertIsNone(summaries["variant"]["first_sampled_clone_threshold_year"])

    def test_subnormal_fold_changes_and_logs_emit_finite_strict_json(self):
        tiny = math.ulp(0.0)
        clones = [
            make_clone("resident", initial=1.0, altered=1, growth=-2000.0),
            make_clone(
                "variant",
                role="preexisting_somatic",
                initial=tiny,
                altered=1,
                growth=2000.0,
            ),
        ]
        report = self.run_model([make_scenario(clones=clones)])
        encoded = encode_clonal_dynamics(report)
        self.assertNotIn(b"Infinity", encoded)
        self.assertNotIn(b"NaN", encoded)
        self.assertEqual(json.loads(encoded), report)
        variant = report["scenarios"][0]["clone_summary"]["variant"]
        resident = report["scenarios"][0]["clone_summary"]["resident"]
        for prefix in ("cell_fraction", "locus_variant_allele_fraction"):
            self.assertIsNone(variant[f"{prefix}_fold_change"])
            self.assertEqual(variant[f"{prefix}_fold_change_status"], "overflow")
            self.assertTrue(math.isfinite(variant[f"log2_{prefix}_fold_change"]))
            self.assertGreater(variant[f"log2_{prefix}_fold_change"], 1000.0)
            self.assertIsNone(resident[f"{prefix}_fold_change"])
            self.assertEqual(resident[f"{prefix}_fold_change_status"], "underflow")
            self.assertTrue(math.isfinite(resident[f"log2_{prefix}_fold_change"]))
        roles = report["scenarios"][0]["role_summary"]
        self.assertEqual(roles["preexisting_somatic"]["cell_fraction_fold_change_status"], "overflow")
        self.assertEqual(roles["resident"]["cell_fraction_fold_change_status"], "underflow")
        final = report["scenarios"][0]["samples"][-1]
        self.assertTrue(final["clones"]["resident"]["cell_fraction_float_underflow"])
        self.assertTrue(math.isfinite(final["clones"]["resident"]["log_cell_fraction"]))
        self.assertTrue(math.isfinite(final["log_role_cell_fractions"]["resident"]))

    def test_first_sampled_threshold_is_grid_censored_not_crossing_time(self):
        growth = math.log(3.0)
        scenario = make_scenario(
            clones=two_clones(variant_initial=0.1, variant_growth=growth)
        )
        report = self.run_model(
            [scenario],
            detection_threshold_cell_fraction={"locus-a": 0.2},
        )
        crossing_year = math.log(0.2 * 0.9 / (0.1 * 0.8)) / growth
        self.assertGreater(crossing_year, 0.0)
        self.assertLess(crossing_year, 1.0)
        summary = report["scenarios"][0]["clone_summary"]["variant"]
        self.assertGreater(crossing_year, 0.5)
        self.assertEqual(summary["first_sampled_clone_threshold_year"], 1.0)
        self.assertGreater(summary["first_sampled_clone_threshold_year"], crossing_year)

    def test_subnormal_grid_quotient_and_huge_integer_raise_value_error(self):
        with self.assertRaisesRegex(ValueError, "finite grid index"):
            self.run_model(step_years=math.ulp(0.0))
        with self.assertRaisesRegex(ValueError, "finite number"):
            self.run_model(horizon_years=10 ** 1000)

    def test_aligned_grid_and_time_bounds_validation(self):
        with self.assertRaisesRegex(ValueError, "horizon_years must align"):
            self.run_model(horizon_years=1.5, step_years=1)
        bad_exposure = {
            "id": "unaligned",
            "start_year": 0.5,
            "end_year": 1,
            "clone_net_growth_multipliers": {"resident": 1.0},
        }
        with self.assertRaisesRegex(ValueError, "start_year must align"):
            self.run_model([make_scenario(exposures=[bad_exposure])])
        invalid_windows = [
            {"start_year": -1, "end_year": 1},
            {"start_year": 0, "end_year": 0},
            {"start_year": 0, "end_year": 2},
        ]
        for bounds in invalid_windows:
            with self.subTest(bounds=bounds), self.assertRaises(ValueError):
                exposure = dict(bad_exposure, **bounds)
                self.run_model([make_scenario(exposures=[exposure])])
        for horizon, step in [(0, 1), (-1, 1), (1, 0), (1, -1), (1, 2)]:
            with self.subTest(horizon=horizon, step=step), self.assertRaises(ValueError):
                self.run_model(horizon_years=horizon, step_years=step)

    def test_invalid_schema_and_unknown_fields(self):
        document = make_input()
        document["schema_id"] = "wrong/1"
        with self.assertRaisesRegex(ValueError, "schema_id"):
            simulate_clonal_dynamics_input(document)
        document = make_input()
        document["unexpected"] = 1
        with self.assertRaisesRegex(ValueError, "unknown field"):
            simulate_clonal_dynamics_input(document)
        with self.assertRaisesRegex(ValueError, "must be an object"):
            simulate_clonal_dynamics_input([])

    def test_unique_ids_and_nonempty_collections_required(self):
        with self.assertRaisesRegex(ValueError, "nonempty"):
            self.run_model([])
        with self.assertRaisesRegex(ValueError, "clones must be nonempty"):
            self.run_model([make_scenario(clones=[])])
        with self.assertRaisesRegex(ValueError, "duplicate scenario id"):
            self.run_model([make_scenario("same"), make_scenario("same")])
        with self.assertRaisesRegex(ValueError, "duplicate clone id"):
            self.run_model([make_scenario(clones=[make_clone("same"), make_clone("same")])])
        exposure = {
            "id": "same-exposure",
            "start_year": 0,
            "end_year": 1,
            "clone_net_growth_multipliers": {"resident": 1.0},
        }
        with self.assertRaisesRegex(ValueError, "duplicate exposure id"):
            self.run_model([make_scenario(exposures=[exposure, exposure])])

    def test_missing_invalid_and_non_sum_one_fractions_rejected(self):
        missing = make_clone()
        del missing["initial_cell_fraction"]
        with self.assertRaisesRegex(ValueError, "missing required"):
            self.run_model([make_scenario(clones=[missing])])
        for fraction in (-0.1, 1.1, True, math.nan, math.inf):
            with self.subTest(fraction=fraction), self.assertRaises(ValueError):
                self.run_model([make_scenario(clones=[make_clone(initial=fraction)])])
        clones = two_clones(variant_initial=0.2)
        clones[0]["initial_cell_fraction"] = 0.7
        with self.assertRaisesRegex(ValueError, "sum to 1"):
            self.run_model([make_scenario(clones=clones)])

    def test_boolean_and_nonfinite_numbers_rejected_across_inputs(self):
        for value in (True, math.nan, math.inf, -math.inf):
            with self.subTest(field="horizon", value=value), self.assertRaises(ValueError):
                self.run_model(horizon_years=value)
            with self.subTest(field="growth", value=value), self.assertRaises(ValueError):
                self.run_model([make_scenario(clones=[make_clone(growth=value)])])
            with self.subTest(field="threshold", value=value), self.assertRaises(ValueError):
                self.run_model(detection_threshold_cell_fraction={"locus-a": value})
        exposure = {
            "id": "bad-number",
            "start_year": 0,
            "end_year": 1,
            "clone_net_growth_multipliers": {"resident": True},
        }
        with self.assertRaisesRegex(ValueError, "booleans"):
            self.run_model([make_scenario(exposures=[exposure])])
        exposure["clone_net_growth_multipliers"]["resident"] = -1.0
        with self.assertRaisesRegex(ValueError, "nonnegative"):
            self.run_model([make_scenario(exposures=[exposure])])
        with self.assertRaisesRegex(ValueError, "non-finite effective log weight"):
            self.run_model(
                [make_scenario(clones=[make_clone(growth=1e308)])],
                horizon_years=10,
                step_years=10,
            )

    def test_ploidy_zygosity_roles_and_locus_thresholds_validated(self):
        for ploidy in (True, 0, 3, 2.0):
            with self.subTest(ploidy=ploidy), self.assertRaises(ValueError):
                self.run_model(ploidy=ploidy)
        for altered in (True, -1, 3, 1.0):
            with self.subTest(altered=altered), self.assertRaises(ValueError):
                self.run_model([make_scenario(clones=[make_clone(altered=altered)])])
        with self.assertRaisesRegex(ValueError, "role"):
            self.run_model([make_scenario(clones=[make_clone(role="unknown")])])
        with self.assertRaisesRegex(ValueError, "missing=.*locus-a"):
            self.run_model(detection_threshold_cell_fraction={})
        with self.assertRaisesRegex(ValueError, "unknown=.*locus-b"):
            self.run_model(detection_threshold_cell_fraction={"locus-a": 0.1, "locus-b": 0.1})
        with self.assertRaisesRegex(ValueError, "string keys"):
            self.run_model(detection_threshold_cell_fraction={1: 0.1})
        exposure = {
            "id": "missing-clone",
            "start_year": 0,
            "end_year": 1,
            "clone_net_growth_multipliers": {},
        }
        with self.assertRaisesRegex(ValueError, "cover every clone exactly"):
            self.run_model([make_scenario(exposures=[exposure])])

    def test_output_size_guards(self):
        with self.assertRaisesRegex(ValueError, str(MAX_STEPS)):
            self.run_model(horizon_years=1.0, step_years=1.0 / (MAX_STEPS + 1))
        with self.assertRaisesRegex(ValueError, "at most"):
            self.run_model([make_scenario(str(index)) for index in range(MAX_SCENARIOS + 1)])

    def test_deterministic_repeated_output_and_finite_encoding(self):
        scenario = make_scenario(clones=two_clones(variant_initial=0.2, variant_growth=0.1))
        first = self.run_model([scenario], horizon_years=3, step_years=1)
        second = self.run_model([copy.deepcopy(scenario)], horizon_years=3, step_years=1)
        self.assertEqual(first, second)
        self.assertEqual(encode_clonal_dynamics(first), encode_clonal_dynamics(second))
        self.assertEqual(first["schema_id"], SCHEMA_ID)
        self.assertTrue(first["in_silico_only"])
        limitations = " ".join(first["limitations"])
        for phrase in ("Fixed total population", "No mutation acquisition", "No immune surveillance",
                       "No epigenetic state model", "clinical cancer-risk", "hypothetical"):
            self.assertIn(phrase, limitations)


class ClonalDynamicsCliChecks(unittest.TestCase):
    def test_cli_smoke_output_schema_and_append_only_refusal(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "input.json"
            output = Path(directory) / "report.json"
            source.write_text(json.dumps(make_input()), encoding="utf-8")
            with redirect_stdout(io.StringIO()) as stdout:
                self.assertEqual(main(["simulate-clonal-dynamics", "--scenario", str(source), "--out", str(output)]), 0)
            report = json.loads(stdout.getvalue())
            self.assertEqual(report["schema_id"], SCHEMA_ID)
            self.assertEqual(json.loads(output.read_text(encoding="utf-8")), report)
            output.write_bytes(b"preserve-existing-output\n")
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as stderr, \
                    self.assertRaises(SystemExit) as caught:
                main(["simulate-clonal-dynamics", "--scenario", str(source), "--out", str(output)])
            self.assertEqual(caught.exception.code, 2)
            self.assertIn("append-only", stderr.getvalue())
            self.assertEqual(output.read_bytes(), b"preserve-existing-output\n")

    def test_cli_rejects_invalid_input_schema(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "input.json"
            document = make_input()
            document["schema_id"] = "wrong/1"
            source.write_text(json.dumps(document), encoding="utf-8")
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as stderr, \
                    self.assertRaises(SystemExit) as caught:
                main(["simulate-clonal-dynamics", "--scenario", str(source)])
            self.assertEqual(caught.exception.code, 2)
            self.assertIn("schema_id", stderr.getvalue())

    def test_cli_subnormal_step_and_huge_integer_do_not_leak_tracebacks(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "bad-number.json"
            documents = []
            subnormal = make_input()
            subnormal["step_years"] = math.ulp(0.0)
            documents.append((subnormal, "finite grid index"))
            huge = make_input()
            huge["horizon_years"] = 10 ** 1000
            documents.append((huge, "finite number"))
            for document, message in documents:
                source.write_text(json.dumps(document), encoding="utf-8")
                with self.subTest(message=message), redirect_stdout(io.StringIO()), \
                        redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught:
                    main(["simulate-clonal-dynamics", "--scenario", str(source)])
                self.assertEqual(caught.exception.code, 2)
                self.assertIn(message, stderr.getvalue())
                self.assertNotIn("Traceback", stderr.getvalue())

    def test_json_loader_rejects_duplicate_keys_and_nonfinite_constants(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "bad.json"
            for text in ('{"schema_id": 1, "schema_id": 2}', '{"horizon_years": NaN}'):
                source.write_text(text, encoding="utf-8")
                with self.subTest(text=text), self.assertRaises(ValueError):
                    load_clonal_dynamics_input(source)

    def test_committed_demo_has_shared_clone_ids_and_synthetic_exposure(self):
        demo_path = Path(__file__).resolve().parents[1] / "examples" / "clonal_dynamics_demo.json"
        document = load_clonal_dynamics_input(demo_path)
        report = simulate_clonal_dynamics_input(document)
        self.assertGreaterEqual(len(report["scenarios"]), 2)
        self.assertEqual(
            {clone["id"] for clone in report["scenarios"][0]["clones"]},
            {clone["id"] for clone in report["scenarios"][1]["clones"]},
        )
        roles = {clone["role"] for clone in report["scenarios"][1]["clones"]}
        self.assertTrue({"preexisting_somatic", "intended_clean", "unintended_off_target"} <= roles)
        self.assertTrue(report["scenarios"][1]["exposure_windows"])
        self.assertIn("UNCALIBRATED", report["scenarios"][1]["exposure_windows"][0]["id"])
        recovery = report["scenarios"][2]
        minor = recovery["samples"][1]["clones"]["synthetic-initially-disfavored"]
        self.assertEqual(minor["cell_fraction"], 0.0)
        self.assertTrue(minor["cell_fraction_float_underflow"])
        self.assertTrue(math.isfinite(minor["log_cell_fraction"]))
        self.assertGreater(
            recovery["samples"][2]["clones"]["synthetic-initially-disfavored"]["cell_fraction"],
            0.7,
        )


if __name__ == "__main__":
    unittest.main()
