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
            self.assertEqual(sample["clones"]["resident"]["cell_fraction"], 0.8)
            self.assertEqual(sample["clones"]["variant"]["cell_fraction"], 0.2)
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
        self.assertIsNone(summary["first_assay_detection_year"])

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
        self.assertEqual(value["cell_fraction"], 0.001)
        self.assertEqual(value["locus_variant_allele_fraction"], 0.0005)
        self.assertFalse(value["assay_detected"])
        self.assertIsNone(value["assay_observable_cell_fraction"])
        self.assertIsNone(value["assay_observable_locus_variant_allele_fraction"])
        self.assertIsNone(report["scenarios"][0]["clone_summary"]["variant"]["first_assay_detection_year"])

    def test_detection_threshold_and_zero_threshold_do_not_mean_absence(self):
        at_threshold = self.run_model(
            [make_scenario(clones=two_clones(variant_initial=0.001))],
            detection_threshold_cell_fraction={"locus-a": 0.001},
        )
        value = at_threshold["scenarios"][0]["samples"][0]["clones"]["variant"]
        self.assertTrue(value["assay_detected"])
        self.assertEqual(value["assay_observable_cell_fraction"], 0.001)
        zero = self.run_model(
            [make_scenario(clones=two_clones(variant_initial=0.0))],
            detection_threshold_cell_fraction={"locus-a": 0.0},
        )
        self.assertFalse(zero["scenarios"][0]["samples"][0]["clones"]["variant"]["assay_detected"])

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
        self.assertEqual(sample["intended_clean_cell_fraction"], 0.15)
        self.assertAlmostEqual(sample["unintended_edit_cell_fraction"], 0.04)
        self.assertEqual(report["scenarios"][0]["role_summary"]["intended_clean"]["final_cell_fraction"], 0.15)

    def test_first_detection_and_fold_change_summaries(self):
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
        self.assertEqual(summary["first_assay_detection_year"], 1.0)
        self.assertGreater(summary["max_cell_fraction"], summary["initial_cell_fraction"])
        self.assertGreater(summary["cell_fraction_fold_change"], 1.0)

    def test_pairwise_deltas_are_arithmetic_against_first_scenario(self):
        baseline = make_scenario("baseline", clones=two_clones(variant_initial=0.1))
        comparator = make_scenario("comparator", clones=two_clones(variant_initial=0.2))
        report = self.run_model([baseline, comparator])
        self.assertEqual(len(report["scenario_comparisons"]), 1)
        comparison = report["scenario_comparisons"][0]
        self.assertEqual(comparison["baseline_scenario_id"], "baseline")
        self.assertAlmostEqual(comparison["clone_deltas"]["variant"]["initial_cell_fraction"], 0.1)
        self.assertAlmostEqual(comparison["clone_deltas"]["variant"]["final_cell_fraction"], 0.1)
        self.assertAlmostEqual(comparison["clone_deltas"]["variant"]["final_locus_variant_allele_fraction"], 0.05)
        self.assertAlmostEqual(comparison["role_cell_fraction_deltas"]["resident"]["final_cell_fraction"], -0.1)
        self.assertNotIn("safe", json.dumps(comparison).lower())

    def test_unmatched_comparison_clone_has_null_delta(self):
        baseline = make_scenario("baseline")
        comparator = make_scenario("comparator", clones=[
            make_clone("different", role="other_engineered", initial=1.0, altered=1)
        ])
        report = self.run_model([baseline, comparator])
        deltas = report["scenario_comparisons"][0]["clone_deltas"]
        self.assertIsNone(deltas["resident"])
        self.assertIsNone(deltas["different"])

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
        with self.assertRaisesRegex(ValueError, "non-finite effective growth"):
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


if __name__ == "__main__":
    unittest.main()
