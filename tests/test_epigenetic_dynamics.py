import copy
import io
import json
import math
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from baseevidence.cli import main
from baseevidence.epigenetic_dynamics import (
    INPUT_SCHEMA_ID,
    MAX_EXPOSURE_WINDOWS_PER_SCENARIO,
    MAX_INTERVENTION_WINDOWS_PER_SCENARIO,
    MAX_SAMPLED_ACTIVE_ID_JSON_BYTES,
    MAX_SAMPLED_ACTIVE_ID_REFERENCES,
    MAX_SCENARIOS,
    MAX_STATE_SAMPLES,
    MAX_STATES_PER_SCENARIO,
    MAX_STEPS,
    SCHEMA_ID,
    encode_epigenetic_dynamics,
    load_epigenetic_dynamics_input,
    simulate_epigenetic_dynamics,
    simulate_epigenetic_dynamics_input,
)


def make_state(
    state_id="axis",
    *,
    kind="other_epigenetic",
    initial=0.2,
    setpoint=0.8,
    drift=0.1,
    notes="synthetic scalar fixture; not calibrated biology",
):
    return {
        "id": state_id,
        "kind": kind,
        "initial_value": initial,
        "drift_setpoint": setpoint,
        "baseline_drift_rate_per_year": drift,
        "notes": notes,
    }


def make_intervention(
    intervention_id="pulse",
    *,
    start=0,
    end=1,
    states=None,
    target=0.9,
    rate=0.5,
):
    states = states if states is not None else [make_state()]
    return {
        "id": intervention_id,
        "start_year": start,
        "end_year": end,
        "state_targets": {
            state["id"]: {"target_value": target, "rate_per_year": rate} for state in states
        },
        "notes": "synthetic intervention arithmetic only",
    }


def make_exposure(
    exposure_id="exposure",
    *,
    start=0,
    end=1,
    states=None,
    multiplier=2.0,
    setpoint=0.6,
):
    states = states if states is not None else [make_state()]
    return {
        "id": exposure_id,
        "start_year": start,
        "end_year": end,
        "state_effects": {
            state["id"]: {"drift_rate_multiplier": multiplier, "drift_setpoint": setpoint}
            for state in states
        },
        "notes": "synthetic exposure arithmetic only",
    }


def make_scenario(scenario_id="baseline", states=None, interventions=None, exposures=None):
    scenario = {
        "id": scenario_id,
        "description": f"Synthetic {scenario_id} scenario; not calibrated biology or a clinical model",
        "states": copy.deepcopy(states) if states is not None else [make_state()],
    }
    if interventions is not None:
        scenario["intervention_windows"] = copy.deepcopy(interventions)
    if exposures is not None:
        scenario["environmental_exposure_windows"] = copy.deepcopy(exposures)
    return scenario


def make_input(scenarios=None, *, horizon=1, step=1):
    return {
        "schema_id": INPUT_SCHEMA_ID,
        "horizon_years": horizon,
        "step_years": step,
        "scenarios": scenarios if scenarios is not None else [make_scenario()],
    }


def exact_relaxation(value, setpoint, rate, duration):
    if rate == 0.0:
        return value, value * duration
    final = setpoint + (value - setpoint) * math.exp(-rate * duration)
    area = setpoint * duration + (value - setpoint) * (-math.expm1(-rate * duration)) / rate
    return final, area


class EpigeneticDynamicsChecks(unittest.TestCase):
    def run_model(self, scenarios=None, *, horizon=1, step=1):
        return simulate_epigenetic_dynamics(
            scenarios if scenarios is not None else [make_scenario()],
            horizon_years=horizon,
            step_years=step,
        )

    def test_analytical_pure_drift_value_and_exact_auc(self):
        state = make_state(initial=0.2, setpoint=0.8, drift=0.1)
        report = self.run_model([make_scenario(states=[state])])
        scenario = report["scenarios"][0]
        expected_final, expected_area = exact_relaxation(0.2, 0.8, 0.1, 1.0)
        final = scenario["samples"][-1]["states"]["axis"]
        self.assertAlmostEqual(final["value"], expected_final, places=15)
        self.assertAlmostEqual(final["cumulative_integrated_state_value_years"], expected_area, places=15)
        summary = scenario["state_summary"]["axis"]
        self.assertAlmostEqual(summary["integrated_state_value_years"], expected_area, places=15)
        self.assertAlmostEqual(summary["time_averaged_state_value"], expected_area, places=15)
        self.assertNotAlmostEqual(summary["integrated_state_value_years"], (0.2 + expected_final) / 2, places=5)

    def test_zero_rate_and_zero_rate_intervention_leave_constant_value_and_area(self):
        state = make_state(initial=0.3, setpoint=0.9, drift=0.0)
        pulse = make_intervention(states=[state], target=1.0, rate=0.0)
        report = self.run_model([make_scenario(states=[state], interventions=[pulse])], horizon=2)
        for sample in report["scenarios"][0]["samples"]:
            self.assertEqual(sample["states"]["axis"]["value"], 0.3)
        self.assertEqual(report["scenarios"][0]["samples"][1]["states"]["axis"]["cumulative_integrated_state_value_years"], 0.3)
        self.assertEqual(report["scenarios"][0]["samples"][-1]["states"]["axis"]["cumulative_integrated_state_value_years"], 0.6)
        retention = report["scenarios"][0]["post_withdrawal_state_shift_records"][0]
        self.assertEqual(retention["raw_shift_retention_status"], "undefined_zero_window_shift")
        self.assertIsNone(retention["raw_shift_retention_fraction_at_horizon"])

    def test_compensated_auc_constant_state_ten_thousand_steps(self):
        state = make_state(initial=1.0, setpoint=0.0, drift=0.0)
        report = self.run_model([make_scenario(states=[state])], horizon=1000, step=0.1)
        samples = report["scenarios"][0]["samples"]
        self.assertEqual(len(samples), MAX_STEPS + 1)
        for index, sample in enumerate(samples):
            area = sample["states"]["axis"]["cumulative_integrated_state_value_years"]
            self.assertGreaterEqual(area, 0.0)
            self.assertLessEqual(area, index * 0.1)
        summary = report["scenarios"][0]["state_summary"]["axis"]
        self.assertEqual(summary["integrated_state_value_years"], 1000.0)
        self.assertEqual(summary["time_averaged_state_value"], 1.0)

    def test_compensated_auc_long_mixed_scenario_matches_analytical_totals(self):
        state = make_state(initial=0.2, setpoint=0.7, drift=0.15)
        pulse = make_intervention(states=[state], target=0.9, rate=0.4, start=100, end=250)
        exposure = make_exposure(states=[state], multiplier=2.0, setpoint=0.5, start=200, end=800)
        scenario = make_scenario(states=[state], interventions=[pulse], exposures=[exposure])
        report = self.run_model([scenario], horizon=1000, step=0.1)
        samples = report["scenarios"][0]["samples"]
        expected_value = 0.2
        expected_area = 0.0
        segments = (
            (0, 100, False, False),
            (100, 200, True, False),
            (200, 250, True, True),
            (250, 800, False, True),
            (800, 1000, False, False),
        )
        for start, end, intervention_active, exposure_active in segments:
            drift_rate = 0.15 * (2.0 if exposure_active else 1.0)
            setpoint = 0.5 if exposure_active else 0.7
            intervention_rate = 0.4 if intervention_active else 0.0
            total_rate = drift_rate + intervention_rate
            equilibrium = (
                (drift_rate * setpoint + intervention_rate * 0.9) / total_rate
                if total_rate > 0.0 else 0.0
            )
            expected_value, interval_area = exact_relaxation(
                expected_value, equilibrium, total_rate, end - start
            )
            expected_area += interval_area
            sample = samples[round(end / 0.1)]["states"]["axis"]
            self.assertAlmostEqual(sample["value"], expected_value, places=12)
            self.assertAlmostEqual(sample["cumulative_integrated_state_value_years"], expected_area, places=10)
        summary = report["scenarios"][0]["state_summary"]["axis"]
        self.assertAlmostEqual(summary["integrated_state_value_years"], expected_area, places=10)
        self.assertAlmostEqual(summary["time_averaged_state_value"], expected_area / 1000, places=12)
        self.assertGreaterEqual(summary["time_averaged_state_value"], 0.0)
        self.assertLessEqual(summary["time_averaged_state_value"], 1.0)

    def test_combined_drift_intervention_equilibrium_value_and_auc(self):
        state = make_state(initial=0.1, setpoint=0.7, drift=0.2)
        pulse = make_intervention(states=[state], target=0.9, rate=0.3)
        report = self.run_model([make_scenario(states=[state], interventions=[pulse])])
        equilibrium = (0.2 * 0.7 + 0.3 * 0.9) / 0.5
        expected_final, expected_area = exact_relaxation(0.1, equilibrium, 0.5, 1.0)
        final = report["scenarios"][0]["samples"][-1]["states"]["axis"]
        self.assertAlmostEqual(equilibrium, 0.82)
        self.assertAlmostEqual(final["value"], expected_final, places=15)
        self.assertAlmostEqual(final["cumulative_integrated_state_value_years"], expected_area, places=15)

    def test_withdrawal_relaxes_toward_drift_setpoint_with_exact_piecewise_auc(self):
        state = make_state(initial=0.2, setpoint=0.8, drift=0.1)
        pulse = make_intervention(states=[state], target=0.9, rate=0.4, start=0, end=1)
        report = self.run_model([make_scenario(states=[state], interventions=[pulse])], horizon=2)
        equilibrium = (0.1 * 0.8 + 0.4 * 0.9) / 0.5
        at_end, area_one = exact_relaxation(0.2, equilibrium, 0.5, 1.0)
        final, area_two = exact_relaxation(at_end, 0.8, 0.1, 1.0)
        samples = report["scenarios"][0]["samples"]
        self.assertAlmostEqual(samples[1]["states"]["axis"]["value"], at_end, places=15)
        self.assertAlmostEqual(samples[2]["states"]["axis"]["value"], final, places=15)
        self.assertAlmostEqual(samples[2]["states"]["axis"]["cumulative_integrated_state_value_years"], area_one + area_two, places=15)
        self.assertEqual(samples[1]["active_intervention_window_ids"], [])
        self.assertEqual(samples[2]["active_intervention_window_ids"], [])

    def test_overlapping_interventions_add_rates_and_rate_weight_targets(self):
        state = make_state(initial=0.2, setpoint=0.8, drift=0.0)
        first = make_intervention("a", states=[state], target=0.0, rate=0.2)
        second = make_intervention("b", states=[state], target=1.0, rate=0.3)
        report = self.run_model([make_scenario(states=[state], interventions=[first, second])])
        expected_final, expected_area = exact_relaxation(0.2, 0.6, 0.5, 1.0)
        scenario = report["scenarios"][0]
        self.assertEqual(scenario["samples"][0]["active_intervention_window_ids"], ["a", "b"])
        self.assertAlmostEqual(scenario["samples"][-1]["states"]["axis"]["value"], expected_final, places=15)
        self.assertAlmostEqual(scenario["samples"][-1]["states"]["axis"]["cumulative_integrated_state_value_years"], expected_area, places=15)

    def test_environmental_activation_rate_multiplier_and_setpoint(self):
        state = make_state(initial=0.2, setpoint=0.8, drift=0.1)
        exposure = make_exposure(states=[state], multiplier=3.0, setpoint=0.4, start=0, end=1)
        report = self.run_model([make_scenario(states=[state], exposures=[exposure])], horizon=2)
        expected_one, area_one = exact_relaxation(0.2, 0.4, 0.3, 1.0)
        expected_two, area_two = exact_relaxation(expected_one, 0.8, 0.1, 1.0)
        samples = report["scenarios"][0]["samples"]
        self.assertEqual(samples[0]["active_environmental_exposure_window_ids"], ["exposure"])
        self.assertEqual(samples[1]["active_environmental_exposure_window_ids"], [])
        self.assertAlmostEqual(samples[1]["states"]["axis"]["value"], expected_one, places=15)
        self.assertAlmostEqual(samples[2]["states"]["axis"]["value"], expected_two, places=15)
        self.assertAlmostEqual(samples[2]["states"]["axis"]["cumulative_integrated_state_value_years"], area_one + area_two, places=15)

    def test_overlapping_exposure_multipliers_compose_with_identical_setpoint(self):
        state = make_state(initial=0.2, setpoint=0.8, drift=0.1)
        first = make_exposure("a", states=[state], multiplier=2.0, setpoint=0.9)
        second = make_exposure("b", states=[state], multiplier=3.0, setpoint=0.9)
        report = self.run_model([make_scenario(states=[state], exposures=[first, second])])
        expected, _ = exact_relaxation(0.2, 0.9, 0.6, 1.0)
        self.assertAlmostEqual(report["scenarios"][0]["samples"][-1]["states"]["axis"]["value"], expected, places=15)

    def test_conflicting_overlapping_setpoints_rejected_but_disjoint_allowed(self):
        state = make_state()
        first = make_exposure("a", states=[state], setpoint=0.2, start=0, end=1)
        conflict = make_exposure("b", states=[state], setpoint=0.3, start=0, end=1)
        with self.assertRaisesRegex(ValueError, "overlapping overrides must be identical"):
            self.run_model([make_scenario(states=[state], exposures=[first, conflict])])
        conflict["start_year"] = 1
        conflict["end_year"] = 2
        report = self.run_model([make_scenario(states=[state], exposures=[first, conflict])], horizon=2)
        self.assertEqual(report["scenarios"][0]["samples"][1]["active_environmental_exposure_window_ids"], ["b"])

    def test_zero_environmental_multiplier_disables_drift_but_not_intervention(self):
        state = make_state(initial=0.2, setpoint=0.8, drift=0.2)
        exposure = make_exposure(states=[state], multiplier=0.0, setpoint=0.1)
        pulse = make_intervention(states=[state], target=0.9, rate=0.5)
        report = self.run_model([make_scenario(states=[state], interventions=[pulse], exposures=[exposure])])
        expected, area = exact_relaxation(0.2, 0.9, 0.5, 1.0)
        final = report["scenarios"][0]["samples"][-1]["states"]["axis"]
        self.assertAlmostEqual(final["value"], expected, places=15)
        self.assertAlmostEqual(final["cumulative_integrated_state_value_years"], area, places=15)
        without_pulse = self.run_model([make_scenario(states=[state], exposures=[exposure])])
        self.assertEqual(without_pulse["scenarios"][0]["samples"][-1]["states"]["axis"]["value"], 0.2)

    def test_extreme_finite_rates_use_normalized_weights_and_remain_bounded(self):
        state = make_state(initial=0.2, setpoint=0.8, drift=0.0)
        first = make_intervention("huge-a", states=[state], target=0.0, rate=1e308)
        second = make_intervention("huge-b", states=[state], target=1.0, rate=1e308)
        report = self.run_model([make_scenario(states=[state], interventions=[first, second])])
        final = report["scenarios"][0]["samples"][-1]["states"]["axis"]
        self.assertEqual(final["value"], 0.5)
        self.assertEqual(final["cumulative_integrated_state_value_years"], 0.5)
        encoded = encode_epigenetic_dynamics(report)
        self.assertNotIn(b"Infinity", encoded)
        self.assertNotIn(b"NaN", encoded)

    def test_nonfinite_effective_environmental_product_is_rejected(self):
        state = make_state(drift=1e308)
        exposure = make_exposure(states=[state], multiplier=1e308)
        with self.assertRaisesRegex(ValueError, "non-finite (environmental multiplier product|effective drift rate)"):
            self.run_model([make_scenario(states=[state], exposures=[exposure])])

    def test_independent_axes_and_surrogate_are_never_pooled(self):
        states = [
            make_state("functional-axis", kind="chromatin_accessibility", initial=0.1, setpoint=0.2, drift=0.0),
            make_state("marker", kind="surrogate_marker", initial=0.9, setpoint=0.8, drift=0.0),
        ]
        report = self.run_model([make_scenario(states=states)])
        scenario = report["scenarios"][0]
        self.assertEqual(set(scenario["samples"][0]["states"]), {"functional-axis", "marker"})
        self.assertNotEqual(scenario["state_summary"]["functional-axis"], scenario["state_summary"]["marker"])
        serialized = json.dumps(scenario).lower()
        self.assertNotIn("youth_score", serialized)
        self.assertNotIn("rejuvenation_score", serialized)
        self.assertIn("never", report["surrogate_marker_interpretation"])
        self.assertIn("functional benefit", report["surrogate_marker_interpretation"])

    def test_raw_retention_is_raw_shift_not_causal_or_baseline_adjusted_auc(self):
        state = make_state(initial=0.2, setpoint=0.0, drift=0.1)
        pulse = make_intervention(states=[state], target=1.0, rate=1.0)
        report = self.run_model([make_scenario(states=[state], interventions=[pulse])], horizon=2)
        record = report["scenarios"][0]["post_withdrawal_state_shift_records"][0]
        end = record["window_end_value"]
        final = record["final_value_at_horizon"]
        self.assertAlmostEqual(record["raw_shift_during_window"], end - 0.2, places=15)
        self.assertAlmostEqual(record["raw_final_shift_relative_to_window_start"], final - 0.2, places=15)
        self.assertAlmostEqual(record["raw_shift_retention_fraction_at_horizon"], (final - 0.2) / (end - 0.2), places=15)
        self.assertEqual(record["post_withdrawal_years"], 1.0)
        self.assertIn("RAW state-shift retention", record["interpretation"])
        self.assertIn("not causal efficacy", record["interpretation"])
        self.assertIn("distinct from raw post-withdrawal retention", report["comparison_basis"])

    def test_zero_followup_and_zero_denominator_semantics(self):
        state = make_state(initial=0.2, drift=0.0)
        pulse = make_intervention(states=[state], target=1.0, rate=1.0, start=0, end=1)
        report = self.run_model([make_scenario(states=[state], interventions=[pulse])])
        record = report["scenarios"][0]["post_withdrawal_state_shift_records"][0]
        self.assertEqual(record["post_withdrawal_years"], 0.0)
        self.assertEqual(record["raw_shift_retention_fraction_at_horizon"], 1.0)
        inert = make_intervention(states=[state], target=1.0, rate=0.0)
        inert_report = self.run_model([make_scenario(states=[state], interventions=[inert])])
        self.assertIsNone(inert_report["scenarios"][0]["post_withdrawal_state_shift_records"][0]["raw_shift_retention_fraction_at_horizon"])

    def test_repeated_pulses_each_get_independent_raw_record(self):
        state = make_state(initial=0.0, setpoint=0.0, drift=0.0)
        first = make_intervention("first", states=[state], target=1.0, rate=1.0, start=0, end=1)
        second = make_intervention("second", states=[state], target=1.0, rate=1.0, start=2, end=3)
        report = self.run_model([make_scenario(states=[state], interventions=[first, second])], horizon=3)
        records = report["scenarios"][0]["post_withdrawal_state_shift_records"]
        self.assertEqual([record["intervention_id"] for record in records], ["first", "second"])
        self.assertGreater(records[0]["raw_shift_retention_fraction_at_horizon"], 1.0)
        self.assertEqual(records[1]["raw_shift_retention_fraction_at_horizon"], 1.0)
        self.assertEqual(records[0]["post_withdrawal_years"], 2.0)
        self.assertEqual(records[1]["post_withdrawal_years"], 0.0)

    def test_baseline_final_min_max_auc_and_time_average_deltas(self):
        state = make_state(initial=0.2, setpoint=0.8, drift=0.1)
        baseline = make_scenario("baseline", states=[state])
        pulse = make_intervention(states=[state], target=0.9, rate=0.4)
        comparator = make_scenario("comparator", states=[state], interventions=[pulse])
        report = self.run_model([baseline, comparator], horizon=2)
        base_summary = report["scenarios"][0]["state_summary"]["axis"]
        current_summary = report["scenarios"][1]["state_summary"]["axis"]
        deltas = report["scenario_comparisons"][0]["state_deltas"]["axis"]
        expected = {
            "final_value_delta": current_summary["final_value"] - base_summary["final_value"],
            "min_value_delta": current_summary["min_value"] - base_summary["min_value"],
            "max_value_delta": current_summary["max_value"] - base_summary["max_value"],
            "integrated_state_value_years_delta": current_summary["integrated_state_value_years"] - base_summary["integrated_state_value_years"],
            "time_averaged_state_value_delta": current_summary["time_averaged_state_value"] - base_summary["time_averaged_state_value"],
        }
        for key, value in expected.items():
            self.assertAlmostEqual(deltas[key], value, places=15)
        self.assertNotIn("safe", json.dumps(report["scenario_comparisons"]).lower())
        self.assertNotIn("effective", json.dumps(report["scenario_comparisons"]).lower())

    def test_identical_state_signature_enforced_across_scenarios(self):
        overrides = {
            "id": {"state_id": "different"},
            "kind": {"kind": "surrogate_marker"},
            "initial_value": {"initial": 0.3},
            "drift_setpoint": {"setpoint": 0.7},
            "baseline_drift_rate_per_year": {"drift": 0.2},
            "notes": {"notes": "different notes"},
        }
        for field, override in overrides.items():
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, "only windows may differ"):
                self.run_model([
                    make_scenario("baseline"),
                    make_scenario("comparator", states=[make_state(**override)]),
                ])
        with self.assertRaisesRegex(ValueError, "only windows may differ"):
            self.run_model([
                make_scenario("baseline", states=[make_state("a"), make_state("b")]),
                make_scenario("comparator", states=[make_state("b"), make_state("a")]),
            ])

    def test_invalid_schema_root_and_unknown_fields(self):
        document = make_input()
        document["schema_id"] = "wrong/1"
        with self.assertRaisesRegex(ValueError, "schema_id"):
            simulate_epigenetic_dynamics_input(document)
        document = make_input()
        document["unknown"] = True
        with self.assertRaisesRegex(ValueError, "unknown field"):
            simulate_epigenetic_dynamics_input(document)
        with self.assertRaisesRegex(ValueError, "must be an object"):
            simulate_epigenetic_dynamics_input([])
        scenario = make_scenario()
        scenario["states"][0]["unexpected"] = 1
        with self.assertRaisesRegex(ValueError, "unknown field"):
            self.run_model([scenario])

    def test_duplicate_and_empty_ids_rejected(self):
        with self.assertRaisesRegex(ValueError, "nonempty"):
            self.run_model([])
        with self.assertRaisesRegex(ValueError, "states must be nonempty"):
            self.run_model([make_scenario(states=[])])
        with self.assertRaisesRegex(ValueError, "duplicate scenario id"):
            self.run_model([make_scenario("same"), make_scenario("same")])
        with self.assertRaisesRegex(ValueError, "duplicate state id"):
            self.run_model([make_scenario(states=[make_state("same"), make_state("same")])])
        state = make_state()
        pulse = make_intervention(states=[state])
        with self.assertRaisesRegex(ValueError, "duplicate intervention id"):
            self.run_model([make_scenario(states=[state], interventions=[pulse, pulse])])
        exposure = make_exposure(states=[state])
        with self.assertRaisesRegex(ValueError, "duplicate exposure id"):
            self.run_model([make_scenario(states=[state], exposures=[exposure, exposure])])
        with self.assertRaisesRegex(ValueError, "nonempty string"):
            self.run_model([make_scenario(states=[make_state("")])])

    def test_invalid_fractions_rates_booleans_and_huge_integers(self):
        for field, values in {
            "initial": (-0.1, 1.1, True, math.nan, math.inf, 10 ** 1000),
            "setpoint": (-0.1, 1.1, True, math.nan, math.inf, 10 ** 1000),
            "drift": (-0.1, True, math.nan, math.inf, 10 ** 1000),
        }.items():
            for value in values:
                with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                    self.run_model([make_scenario(states=[make_state(**{field: value})])])
        state = make_state()
        for value in (True, -0.1, math.nan, math.inf, 10 ** 1000):
            with self.subTest(field="intervention rate", value=value), self.assertRaises(ValueError):
                self.run_model([make_scenario(states=[state], interventions=[make_intervention(states=[state], rate=value)])])
            with self.subTest(field="exposure multiplier", value=value), self.assertRaises(ValueError):
                self.run_model([make_scenario(states=[state], exposures=[make_exposure(states=[state], multiplier=value)])])

    def test_complete_per_state_mappings_and_strict_window_effect_keys(self):
        states = [make_state("a"), make_state("b")]
        incomplete = make_intervention(states=[states[0]])
        with self.assertRaisesRegex(ValueError, "cover every state exactly"):
            self.run_model([make_scenario(states=states, interventions=[incomplete])])
        exposure = make_exposure(states=states)
        exposure["state_effects"]["a"]["unexpected"] = 0
        with self.assertRaisesRegex(ValueError, "unknown field"):
            self.run_model([make_scenario(states=states, exposures=[exposure])])
        pulse = make_intervention(states=states)
        del pulse["state_targets"]["a"]["target_value"]
        with self.assertRaisesRegex(ValueError, "missing required"):
            self.run_model([make_scenario(states=states, interventions=[pulse])])

    def test_time_grid_bounds_and_nonfinite_grid_quotient(self):
        with self.assertRaisesRegex(ValueError, "horizon_years must align"):
            self.run_model(horizon=1.5, step=1)
        for horizon, step in [(0, 1), (-1, 1), (1, 0), (1, -1), (1, 2), (1001, 1)]:
            with self.subTest(horizon=horizon, step=step), self.assertRaises(ValueError):
                self.run_model(horizon=horizon, step=step)
        with self.assertRaisesRegex(ValueError, "finite grid index"):
            self.run_model(step=math.ulp(0.0))
        with self.assertRaisesRegex(ValueError, "finite number"):
            self.run_model(horizon=10 ** 1000)
        pulse = make_intervention(start=0.5, end=1)
        with self.assertRaisesRegex(ValueError, "start_year must align"):
            self.run_model([make_scenario(interventions=[pulse])])
        exposure = make_exposure(start=0, end=2)
        with self.assertRaisesRegex(ValueError, "start_year < end_year <= horizon_years"):
            self.run_model([make_scenario(exposures=[exposure])])

    def test_output_caps_for_scenarios_states_windows_steps_and_samples(self):
        with self.assertRaisesRegex(ValueError, "at most"):
            self.run_model([make_scenario(str(index)) for index in range(MAX_SCENARIOS + 1)])
        with self.assertRaisesRegex(ValueError, "states"):
            self.run_model([make_scenario(states=[make_state(str(index)) for index in range(MAX_STATES_PER_SCENARIO + 1)])])
        state = make_state()
        with self.assertRaisesRegex(ValueError, "intervention windows"):
            self.run_model([make_scenario(states=[state], interventions=[
                make_intervention(str(index), states=[state]) for index in range(MAX_INTERVENTION_WINDOWS_PER_SCENARIO + 1)
            ])])
        with self.assertRaisesRegex(ValueError, "exposure windows"):
            self.run_model([make_scenario(states=[state], exposures=[
                make_exposure(str(index), states=[state]) for index in range(MAX_EXPOSURE_WINDOWS_PER_SCENARIO + 1)
            ])])
        with self.assertRaisesRegex(ValueError, str(MAX_STEPS)):
            self.run_model(step=1.0 / (MAX_STEPS + 1))
        scenario_count = MAX_STATE_SAMPLES // (2 * (MAX_STEPS + 1)) + 1
        with self.assertRaisesRegex(ValueError, "state samples"):
            self.run_model(
                [make_scenario(str(index), states=[make_state("a"), make_state("b")]) for index in range(scenario_count)],
                step=1.0 / MAX_STEPS,
            )

    def test_sampled_active_id_reference_cap_preflight_and_budget_metadata(self):
        state = make_state(drift=0.0)
        windows = [
            make_intervention(f"full-{index}", states=[state], rate=0.0)
            for index in range(26)
        ]
        with self.assertRaisesRegex(ValueError, f"{MAX_SAMPLED_ACTIVE_ID_REFERENCES} sampled active-ID references"):
            self.run_model(
                [make_scenario(states=[state], interventions=windows)],
                step=1.0 / MAX_STEPS,
            )

        accepted = self.run_model([make_scenario(states=[state], interventions=[make_intervention(states=[state])])])
        budget = accepted["output_budget"]
        self.assertEqual(budget["state_samples"], {"used": 2, "limit": MAX_STATE_SAMPLES})
        self.assertEqual(budget["post_withdrawal_records"]["used"], 1)
        self.assertEqual(budget["sampled_active_id_references"], {
            "used": 1,
            "limit": MAX_SAMPLED_ACTIVE_ID_REFERENCES,
        })
        expected_bytes = len(json.dumps("pulse", ensure_ascii=True)) + 4
        self.assertEqual(budget["sampled_active_id_approximate_json_bytes"], {
            "used": expected_bytes,
            "limit": MAX_SAMPLED_ACTIVE_ID_JSON_BYTES,
            "delimiter_allowance_per_reference": 4,
        })

    def test_sampled_active_id_unicode_byte_cap_preflight(self):
        state = make_state(drift=0.0)
        windows = [
            make_intervention(("࿿" * 190) + f"-{index}", states=[state], rate=0.0)
            for index in range(2)
        ]
        with self.assertRaisesRegex(ValueError, f"{MAX_SAMPLED_ACTIVE_ID_JSON_BYTES} approximate JSON bytes"):
            self.run_model(
                [make_scenario(states=[state], interventions=windows)],
                step=1.0 / MAX_STEPS,
            )

    def test_deterministic_repeat_strict_json_and_required_limitations(self):
        state = make_state()
        scenario = make_scenario(states=[state], interventions=[make_intervention(states=[state])])
        first = self.run_model([scenario], horizon=2)
        second = self.run_model([copy.deepcopy(scenario)], horizon=2)
        self.assertEqual(first, second)
        self.assertEqual(encode_epigenetic_dynamics(first), encode_epigenetic_dynamics(second))
        self.assertEqual(first["schema_id"], SCHEMA_ID)
        self.assertTrue(first["in_silico_only"])
        encoded = encode_epigenetic_dynamics(first)
        self.assertNotIn(b"NaN", encoded)
        self.assertNotIn(b"Infinity", encoded)
        self.assertEqual(json.loads(encoded), first)
        limitations = " ".join(first["limitations"])
        for phrase in (
            "independent normalized scalar",
            "methylation-clock",
            "cell heterogeneity",
            "clonal dynamics",
            "teratoma",
            "dysplasia",
            "tissue-function",
            "post-withdrawal physiological-function",
            "hypothetical",
            "donor, necropsy",
            "functional-durability denominators",
        ):
            self.assertIn(phrase, limitations)

    def test_subnormal_retention_overflow_never_emits_infinity(self):
        state = make_state(initial=0.0, setpoint=0.0, drift=0.0)
        tiny = make_intervention("tiny", states=[state], target=math.ulp(0.0), rate=1.0, start=0, end=1)
        later = make_intervention("later", states=[state], target=1.0, rate=1.0, start=1, end=2)
        report = self.run_model([make_scenario(states=[state], interventions=[tiny, later])], horizon=2)
        first = report["scenarios"][0]["post_withdrawal_state_shift_records"][0]
        self.assertNotEqual(first["raw_shift_during_window"], 0.0)
        self.assertEqual(first["raw_shift_retention_status"], "overflow")
        self.assertIsNone(first["raw_shift_retention_fraction_at_horizon"])
        self.assertNotIn(b"Infinity", encode_epigenetic_dynamics(report))

    def test_small_positive_rate_uses_stable_expm1_relaxation_and_auc(self):
        state = make_state(initial=0.2, setpoint=0.8, drift=1e-12)
        report = self.run_model([make_scenario(states=[state])])
        final = report["scenarios"][0]["samples"][-1]["states"]["axis"]
        expected_final, expected_area = exact_relaxation(0.2, 0.8, 1e-12, 1.0)
        self.assertAlmostEqual(final["value"], expected_final, places=15)
        self.assertAlmostEqual(final["cumulative_integrated_state_value_years"], expected_area, places=15)

    def test_fine_and_coarse_aligned_grids_match_piecewise_constant_solution(self):
        state = make_state(initial=0.2, setpoint=0.7, drift=0.15)
        pulse = make_intervention(states=[state], target=0.9, rate=0.4, start=1, end=3)
        exposure = make_exposure(states=[state], multiplier=2.0, setpoint=0.6, start=2, end=4)
        scenario = make_scenario(states=[state], interventions=[pulse], exposures=[exposure])
        coarse = self.run_model([scenario], horizon=4, step=1)["scenarios"][0]
        fine = self.run_model([scenario], horizon=4, step=0.5)["scenarios"][0]
        for year in range(5):
            coarse_sample = coarse["samples"][year]["states"]["axis"]
            fine_sample = fine["samples"][2 * year]["states"]["axis"]
            self.assertAlmostEqual(coarse_sample["value"], fine_sample["value"], places=12)
            self.assertAlmostEqual(
                coarse_sample["cumulative_integrated_state_value_years"],
                fine_sample["cumulative_integrated_state_value_years"],
                places=12,
            )
        self.assertAlmostEqual(
            coarse["state_summary"]["axis"]["integrated_state_value_years"],
            fine["state_summary"]["axis"]["integrated_state_value_years"],
            places=12,
        )


class EpigeneticDynamicsCliChecks(unittest.TestCase):
    def test_cli_smoke_output_schema_and_append_only_refusal(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "input.json"
            output = Path(directory) / "report.json"
            source.write_text(json.dumps(make_input()), encoding="utf-8")
            with redirect_stdout(io.StringIO()) as stdout:
                self.assertEqual(main(["simulate-epigenetic-dynamics", "--scenario", str(source), "--out", str(output)]), 0)
            report = json.loads(stdout.getvalue())
            self.assertEqual(report["schema_id"], SCHEMA_ID)
            self.assertEqual(json.loads(output.read_text(encoding="utf-8")), report)
            original = output.read_bytes()
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as stderr, \
                    self.assertRaises(SystemExit) as caught:
                main(["simulate-epigenetic-dynamics", "--scenario", str(source), "--out", str(output)])
            self.assertEqual(caught.exception.code, 2)
            self.assertIn("append-only", stderr.getvalue())
            self.assertEqual(output.read_bytes(), original)

    def test_cli_invalid_schema_and_huge_integer_do_not_leak_tracebacks(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "bad.json"
            invalid = make_input()
            invalid["schema_id"] = "wrong/1"
            huge = make_input(horizon=10 ** 1000)
            for document, message in [(invalid, "schema_id"), (huge, "finite number")]:
                source.write_text(json.dumps(document), encoding="utf-8")
                with self.subTest(message=message), redirect_stdout(io.StringIO()), \
                        redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught:
                    main(["simulate-epigenetic-dynamics", "--scenario", str(source)])
                self.assertEqual(caught.exception.code, 2)
                self.assertIn(message, stderr.getvalue())
                self.assertNotIn("Traceback", stderr.getvalue())

    def test_json_loader_rejects_duplicates_nonfinite_and_non_utf8(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "bad.json"
            for raw in (
                b'{"schema_id": 1, "schema_id": 2}',
                b'{"horizon_years": NaN}',
                b"\xff{}",
                b"[]",
            ):
                source.write_bytes(raw)
                with self.subTest(raw=raw), self.assertRaises(ValueError):
                    load_epigenetic_dynamics_input(source)

    def test_deeply_nested_json_has_bounded_loader_and_cli_errors(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "nested.json"
            source.write_text("[" * 10000 + "]" * 10000, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "JSON nesting is too deep"):
                load_epigenetic_dynamics_input(source)
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as stderr, \
                    self.assertRaises(SystemExit) as caught:
                main(["simulate-epigenetic-dynamics", "--scenario", str(source)])
            self.assertEqual(caught.exception.code, 2)
            self.assertIn("JSON nesting is too deep", stderr.getvalue())
            self.assertNotIn("Traceback", stderr.getvalue())

    def test_committed_demo_covers_required_synthetic_regimens_and_tradeoff(self):
        demo_path = Path(__file__).resolve().parents[1] / "examples" / "epigenetic_dynamics_demo.json"
        document = load_epigenetic_dynamics_input(demo_path)
        report = simulate_epigenetic_dynamics_input(document)
        self.assertEqual(len(report["scenarios"]), 4)
        baseline, single, adverse, maintenance = report["scenarios"]
        self.assertEqual(baseline["intervention_windows"], [])
        self.assertEqual(len(single["intervention_windows"]), 1)
        self.assertEqual(len(adverse["environmental_exposure_windows"]), 1)
        self.assertEqual(len(maintenance["intervention_windows"]), 3)
        kinds = {state["kind"] for state in baseline["states"]}
        self.assertEqual(kinds, {
            "chromatin_accessibility", "lineage_identity", "heterochromatin_homeostasis",
            "repeat_derepression", "surrogate_marker",
        })
        lineage_target = single["intervention_windows"][0]["state_targets"]["lineage-axis"]["target_value"]
        lineage_initial = next(state for state in single["states"] if state["id"] == "lineage-axis")["initial_value"]
        self.assertLess(lineage_target, lineage_initial)
        self.assertEqual(len(maintenance["post_withdrawal_state_shift_records"]), 15)
        self.assertTrue(all("SYNTHETIC" in scenario["description"] for scenario in report["scenarios"]))


if __name__ == "__main__":
    unittest.main()
