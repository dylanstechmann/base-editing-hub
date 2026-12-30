import copy
import decimal
import hashlib
import importlib
import io
import json
import math
import os
import re
import stat
import subprocess
import sys
import tempfile
import tracemalloc
import unittest
from contextlib import redirect_stderr, redirect_stdout
from decimal import Decimal
from pathlib import Path
from unittest import mock

from baseevidence import (
    _empirical_core,
    _strict_json,
    atomic_io,
    chromatin_multiomic_empirical,
    clonal_dynamics,
    clonal_spatial_empirical,
    combination_interaction_empirical,
    cross_model_safety_ledger,
    delivery_cell_coverage_empirical,
    epigenetic_calibration,
    epigenetic_dynamics,
    immune_pathology_empirical,
    longevity_aging_empirical,
    organismal_exposure_empirical,
    organismal_function_empirical,
    pigmentation_dynamics,
    pigmentation_empirical,
    plant_regeneration_generational_empirical,
    regenerative_repair_empirical,
    reproductive_developmental_empirical,
    spatial_clonal_dynamics,
)
from baseevidence.cli import main
from baseevidence.ledger import vocab as ledger_vocab
from baseevidence.ledger.registry import ADAPTER_REGISTRY

try:
    from tests import (
        test_chromatin_multiomic_empirical as t18,
    )
    from tests import (
        test_clonal_dynamics as t11,
    )
    from tests import (
        test_clonal_spatial_empirical as t17,
    )
    from tests import (
        test_combination_interaction_empirical as t27,
    )
    from tests import (
        test_epigenetic_calibration as t13c,
    )
    from tests import (
        test_epigenetic_dynamics as t13d,
    )
    from tests import (
        test_immune_pathology_empirical as t22,
    )
    from tests import (
        test_longevity_aging_empirical as t25,
    )
    from tests import (
        test_organismal_exposure_empirical as t21,
    )
    from tests import (
        test_organismal_function_empirical as t19,
    )
    from tests import (
        test_pigmentation_dynamics as t14,
    )
    from tests import (
        test_plant_regeneration_generational_empirical as t24,
    )
    from tests import (
        test_regenerative_repair_empirical as t26,
    )
    from tests import (
        test_reproductive_developmental_empirical as t23,
    )
    from tests._ledger_test_helpers import (
        ARTIFACT_REQUEST_PIN_RECORDS,
        ARTIFACT_REQUEST_PINS,
        COMPOSED_PIN_RECORDS,
        COMPOSED_PINS,
        NATIVE_DEMO_INPUT_PINS,
        artifact_request_pins_through,
        composed_pins_through,
        ledger_example_path,
    )
except ModuleNotFoundError:
    import test_chromatin_multiomic_empirical as t18
    import test_clonal_dynamics as t11
    import test_clonal_spatial_empirical as t17
    import test_combination_interaction_empirical as t27
    import test_epigenetic_calibration as t13c
    import test_epigenetic_dynamics as t13d
    import test_immune_pathology_empirical as t22
    import test_longevity_aging_empirical as t25
    import test_organismal_exposure_empirical as t21
    import test_organismal_function_empirical as t19
    import test_pigmentation_dynamics as t14
    import test_plant_regeneration_generational_empirical as t24
    import test_regenerative_repair_empirical as t26
    import test_reproductive_developmental_empirical as t23
    from _ledger_test_helpers import (
        ARTIFACT_REQUEST_PIN_RECORDS,
        ARTIFACT_REQUEST_PINS,
        COMPOSED_PIN_RECORDS,
        COMPOSED_PINS,
        NATIVE_DEMO_INPUT_PINS,
        artifact_request_pins_through,
        composed_pins_through,
        ledger_example_path,
    )

REPO_ROOT = Path(__file__).resolve().parents[1]
EXAMPLES_DIR = REPO_ROOT / "examples"


class RemediationRegressionTests(unittest.TestCase):
    # ------------------------------------------------------------------
    # C1.2, C1.3, C1.5
    # ------------------------------------------------------------------
    def test_c1_2_reproductive_populated_non_applicable_d6_blocks_gate(self):
        doc = t23.measured_document("animal", "in_utero")
        d6_obs = next(item for item in doc["observations"] if item["domain"] == reproductive_developmental_empirical.D6)
        d6_obs.update(
            status="unevaluable",
            status_reason="TEST-ONLY unevaluable",
            detection_status="not_applicable",
            native_value=None,
            lod=None,
            loq=None,
        )
        d6_app = doc["research_scope"]["domain_applicability"]["D6"]
        d6_app.update(
            applicable=False, arm_ids=[], generation_ids=[], stratum_ids=[], support_context_ids=[],
        )

        report = reproductive_developmental_empirical.assess_reproductive_developmental_empirical_input(doc)
        d6_gate = report["evidence_gates"][reproductive_developmental_empirical.D6]
        self.assertFalse(d6_gate["gate_passed_for_research_evidence"])
        self.assertEqual(d6_gate["evidence_status"], "insufficient")
        self.assertIn("populated_domain_marked_not_applicable", d6_gate["blocking_codes"])
        self.assertFalse(report["research_completeness"]["gate_passed_for_research_evidence"])
        self.assertEqual(report["research_completeness"]["evidence_status"], "insufficient")
        self.assertEqual(report["research_completeness"]["maximum_positive_claim"], "none")

    def test_c1_3_plant_and_longevity_populated_non_applicable_blocks_overall_status(self):
        plant_doc = t24.measured_document({"D6"})
        plant_app = plant_doc["research_scope"]["domain_applicability"]["D6"]
        plant_app.update(
            applicable=False, arm_ids=[], species_ids=[], genotype_ids=[],
            environment_ids=[], protocol_ids=[], scopes=[], required_control_kinds=[], required_roles_by_arm={},
        )
        plant_report = plant_regeneration_generational_empirical.assess_plant_regeneration_generational_empirical_input(
            plant_doc
        )
        self.assertFalse(plant_report["research_completeness"]["gate_passed_for_research_evidence"])
        self.assertEqual(plant_report["research_completeness"]["evidence_status"], "insufficient")
        self.assertEqual(plant_report["research_completeness"]["maximum_positive_claim"], "none")

        long_doc = t25.measured_document("human")
        first_app_code = next(
            code for code, entry in long_doc["research_scope"]["domain_applicability"].items()
            if entry["applicable"]
        )
        long_doc["research_scope"]["domain_applicability"][first_app_code].update(
            applicable=False, arm_ids=[], stratum_ids=[], challenge_ids=[], durable_domain_codes=[],
        )
        long_report = longevity_aging_empirical.assess_longevity_aging_empirical_input(long_doc)
        self.assertFalse(long_report["research_completeness"]["gate_passed_for_research_evidence"])
        self.assertEqual(long_report["research_completeness"]["evidence_status"], "insufficient")
        self.assertEqual(long_report["research_completeness"]["maximum_positive_claim"], "none")

    def test_c1_5_epigenetic_calibration_underflow_sse_matches_residuals(self):
        bounds = {"target_min": 0.0, "target_max": 1.0, "min_rate_per_time_unit": 1e-300, "max_rate_per_time_unit": 1e-299}
        elapsed = [0.0, 1.0, 2.0, 3.0]
        values = [0.2, 0.9, 0.1, 0.8]
        x0 = 0.2
        sse, target = epigenetic_calibration._target_and_sse(1e-300, elapsed, values, x0, bounds)
        expected_sse = math.fsum((x0 - v) ** 2 for v in values)
        self.assertAlmostEqual(sse, expected_sse, places=12)
        self.assertEqual(target, 0.0)

        doc = t13c.one_series_document()
        doc["parameter_bounds"]["min_rate_per_time_unit"] = 1e-12
        doc["parameter_bounds"]["max_rate_per_time_unit"] = 1e-11
        tiny_times = [0.0, 1e-300, 2e-300, 3e-300]
        t13c.replace_observations(
            doc,
            [{"time": t, "value": v} for t, v in zip(tiny_times, values, strict=True)],
        )
        report = epigenetic_calibration.calibrate_epigenetic_dynamics_input(doc)
        fit = report["axes"][0]["series_fits"][0]
        res_summary = fit["residual_summary"]
        pfit = fit["parameter_fit"]
        recomputed_residuals = [
            v - (pfit["effective_target"] + (x0 - pfit["effective_target"]) * math.exp(-pfit["effective_rate"] * t))
            for t, v in zip(tiny_times, values, strict=True)
        ]
        recomputed_sse = math.fsum(r * r for r in recomputed_residuals)
        self.assertAlmostEqual(res_summary["sum_squared_residuals"], recomputed_sse, places=12)
        self.assertAlmostEqual(res_summary["rmse"], math.sqrt(res_summary["sum_squared_residuals"] / len(values)), places=12)
        self.assertAlmostEqual(res_summary["max_abs_residual"], max(abs(r) for r in recomputed_residuals), places=12)

    # ------------------------------------------------------------------
    # H1.1 - H1.4
    # ------------------------------------------------------------------
    def test_h1_1_5000_clone_clonal_report_fails_fast_at_preflight(self):
        base_clonal = json.loads((EXAMPLES_DIR / "cross_model_safety_ledger" / "clonal.json").read_text(encoding="utf-8"))
        base_clone = copy.deepcopy(base_clonal["scenarios"][0]["clones"][0])
        base_clonal["scenarios"][0]["clones"] = [
            {**base_clone, "id": f"clone-{i}", "locus": f"locus-{i % 10}"}
            for i in range(5_000)
        ]
        raw = (json.dumps(base_clonal, indent=2, sort_keys=True) + "\n").encode("utf-8")
        scope_id = "SYNTHETIC-cross-model-unverified-scope"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "clonal_5k.json").write_bytes(raw)
            req = {
                "schema_id": cross_model_safety_ledger.INPUT_SCHEMA_ID,
                "ledger_id": "h1-1-preflight-fail-fast",
                "reports": [{
                    "source_id": "clonal-5k",
                    "path": "clonal_5k.json",
                    "bytes": len(raw),
                    "sha256": hashlib.sha256(raw).hexdigest(),
                    "scope_id": scope_id,
                }],
                "claims": [{
                    "claim_id": "c1",
                    "claim_kind": "research_evidence_completeness",
                    "scope_id": scope_id,
                    "requirements": [
                        {
                            "domain": "clonal_dynamics.model_output",
                            "locus_ids": [f"locus-{i}" for i in range(10)],
                        },
                    ],
                }],
            }
            req_path = root / "req.json"
            req_path.write_text(json.dumps(req), encoding="utf-8")
            with mock.patch.object(cross_model_safety_ledger, "_adapt_source") as adapt_mock, \
                    mock.patch.object(cross_model_safety_ledger, "_coverage_for_requirement") as cov_mock:
                with self.assertRaisesRegex(ValueError, "exceeds"):
                    cross_model_safety_ledger.compose_safety_evidence_ledger(req_path)
            adapt_mock.assert_not_called()
            cov_mock.assert_not_called()

    def test_h1_2_waves11_to_14_abort_early_on_small_max_output_bytes(self):
        c_rep = clonal_dynamics.simulate_clonal_dynamics_input(t11.make_input())
        with mock.patch.object(clonal_dynamics, "MAX_OUTPUT_BYTES", 64):
            with self.assertRaisesRegex(ValueError, "64 bytes|exceeds"):
                clonal_dynamics.encode_clonal_dynamics(c_rep)

        e_doc = {
            "schema_id": epigenetic_dynamics.INPUT_SCHEMA_ID,
            "horizon_years": 1,
            "step_years": 1,
            "scenarios": [t13d.make_scenario()],
        }
        e_rep = epigenetic_dynamics.simulate_epigenetic_dynamics_input(e_doc)
        with mock.patch.object(epigenetic_dynamics, "MAX_OUTPUT_BYTES", 64):
            with self.assertRaisesRegex(ValueError, "64 bytes|exceeds"):
                epigenetic_dynamics.encode_epigenetic_dynamics(e_rep)

        cal_rep = epigenetic_calibration.calibrate_epigenetic_dynamics_input(t13c.one_series_document())
        with mock.patch.object(epigenetic_calibration, "MAX_OUTPUT_BYTES", 64):
            with self.assertRaisesRegex(ValueError, "64 bytes|exceeds"):
                epigenetic_calibration.encode_epigenetic_calibration(cal_rep)

        p_rep = pigmentation_dynamics.simulate_pigmentation_dynamics_input(t14.make_input())
        with mock.patch.object(pigmentation_dynamics, "MAX_OUTPUT_BYTES", 64):
            with self.assertRaisesRegex(ValueError, "64 bytes|exceeds"):
                pigmentation_dynamics.encode_pigmentation_dynamics(p_rep)

    def test_h1_3_clonal_spatial_large_matrix_bounds_retained_gaps_and_reasons(self):
        doc = t17.measured_document()
        doc["clone_definitions"] = [
            {**doc["clone_definitions"][0], "clone_id": f"CLONE-{i:03d}"}
            for i in range(40)
        ]
        doc["required_region_ids"] = [f"REG-{j:03d}" for j in range(20)]
        obs = doc["evidence_ledger"]["clonal_spatial"]["independent_units"][0]["observations"][0]
        base_reg = obs["regions"][0]
        obs["regions"] = [
            {
                **base_reg,
                "region_id": f"REG-{j:03d}",
                "clone_cell_counts": [],
                "other_measurements": [{**base_reg["other_measurements"][0], "measurement_id": f"TEST-meas-u1-{j}"}],
            }
            for j in range(20)
        ]
        obs["total_sampled_cells"] = 20 * base_reg["total_sampled_cells"]
        obs["unresolved_cells"] = 20 * base_reg["unresolved_cells"]
        obs["resolved_other_cells"] = 20 * base_reg["resolved_other_cells"]
        u2 = copy.deepcopy(doc["evidence_ledger"]["clonal_spatial"]["independent_units"][0])
        u2["unit_id"] = "unit-2"
        for j, reg in enumerate(u2["observations"][0]["regions"]):
            reg["other_measurements"][0]["measurement_id"] = f"TEST-meas-u2-{j}"
        doc["evidence_ledger"]["clonal_spatial"]["independent_units"] = [
            doc["evidence_ledger"]["clonal_spatial"]["independent_units"][0],
            u2,
        ]
        with mock.patch.object(clonal_spatial_empirical, "MAX_GAPS_RETAINED", 50):
            report = clonal_spatial_empirical.assess_clonal_spatial_empirical_input(doc)
        gaps = report["clonal_spatial_empirical"]["gaps"]
        self.assertLessEqual(len(gaps), 50)
        self.assertLessEqual(
            len(report["evidence_gates"][clonal_spatial_empirical.CLONE_CELL_DOMAIN]["blocking_reasons"]),
            clonal_spatial_empirical.MAX_BLOCKING_REASONS,
        )

    def test_h1_4_organismal_exposure_tracemalloc_decimal_matrix_bounded_heap(self):
        doc = t21.measured_document()
        base_obs = doc["observations"][0]
        doc["observations"] = [
            {
                **copy.deepcopy(base_obs),
                "observation_id": f"TEST-obs-tiny-{i}",
                "native_value": Decimal("1e-4000"),
                "lod": Decimal("1e-4000"),
                "loq": Decimal("1e-4000"),
            }
            if i > 0 else base_obs
            for i in range(120)
        ]
        # Keep tracemalloc strictly outside mock.patch setup (M7.1)
        with mock.patch.object(organismal_exposure_empirical, "MAX_OUTPUT_BYTES", 80_000):
            report = organismal_exposure_empirical.assess_organismal_exposure_empirical_input(doc)
            tracemalloc.start()
            try:
                with self.assertRaisesRegex(ValueError, "80000|serialized bytes|exceeds"):
                    organismal_exposure_empirical.encode_organismal_exposure_empirical(report)
                _current, peak = tracemalloc.get_traced_memory()
            finally:
                tracemalloc.stop()
        self.assertLess(peak, 20_000_000)

    # ------------------------------------------------------------------
    # H5.1 - H5.3
    # ------------------------------------------------------------------
    def test_h5_1_waves11_to_22_nonblocking_open_and_clonal_10000_deep_json(self):
        loaders = (
            ("w11", clonal_dynamics.load_clonal_dynamics_input, clonal_dynamics),
            ("w12", spatial_clonal_dynamics.load_spatial_clonal_dynamics_input, spatial_clonal_dynamics),
            ("w13d", epigenetic_dynamics.load_epigenetic_dynamics_input, epigenetic_dynamics),
            ("w13c", epigenetic_calibration.load_epigenetic_calibration_input, epigenetic_calibration),
            ("w14", pigmentation_dynamics.load_pigmentation_dynamics_input, pigmentation_dynamics),
            ("w17", clonal_spatial_empirical.load_clonal_spatial_empirical_input, clonal_spatial_empirical),
            ("w18", chromatin_multiomic_empirical.load_chromatin_multiomic_empirical_input, chromatin_multiomic_empirical),
            ("w19", organismal_function_empirical.load_organismal_function_empirical_input, organismal_function_empirical),
            ("w20", pigmentation_empirical.load_pigmentation_evidence_input, pigmentation_empirical),
            ("w21", organismal_exposure_empirical.load_organismal_exposure_empirical_input, organismal_exposure_empirical),
            ("w22", immune_pathology_empirical.load_immune_pathology_empirical_input, immune_pathology_empirical),
        )
        with tempfile.TemporaryDirectory() as directory:
            fifo_path = Path(directory) / "pipe.json"
            os.mkfifo(fifo_path)
            for label, loader, _mod in loaders:
                seen_flags = []
                real_open = _strict_json.os.open

                def capturing_open(target, flags, *args, **kwargs):
                    seen_flags.append(flags)
                    return real_open(target, flags, *args, **kwargs)

                with self.subTest(loader=label):
                    with mock.patch.object(_strict_json.os, "open", side_effect=capturing_open):
                        with self.assertRaisesRegex(ValueError, "regular file"):
                            loader(fifo_path)
                    self.assertTrue(seen_flags)
                    if hasattr(os, "O_NONBLOCK"):
                        self.assertTrue(seen_flags[0] & os.O_NONBLOCK)

            deep_path = Path(directory) / "deep.json"
            deep_path.write_text("[" * 10_000 + "0" + "]" * 10_000, encoding="utf-8")
            with self.assertRaises(ValueError):
                clonal_dynamics.load_clonal_dynamics_input(deep_path)

    def test_h5_2_waves21_to_25_tracemalloc_deep_array_bounded_heap(self):
        loaders = (
            ("w21", organismal_exposure_empirical.load_organismal_exposure_empirical_input),
            ("w22", immune_pathology_empirical.load_immune_pathology_empirical_input),
            ("w23", reproductive_developmental_empirical.load_reproductive_developmental_empirical_input),
            ("w24", plant_regeneration_generational_empirical.load_plant_regeneration_generational_empirical_input),
            ("w25", longevity_aging_empirical.load_longevity_aging_empirical_input),
        )
        payload = ("[" * 250 + "0" + "]" * 250).encode("utf-8")
        with tempfile.TemporaryDirectory() as directory:
            deep_path = Path(directory) / "deep250.json"
            deep_path.write_bytes(payload)
            for label, loader in loaders:
                with self.subTest(loader=label):
                    tracemalloc.start()
                    try:
                        with self.assertRaisesRegex(ValueError, "nesting"):
                            loader(deep_path)
                        _cur, peak = tracemalloc.get_traced_memory()
                    finally:
                        tracemalloc.stop()
                    self.assertLess(peak, 5_000_000)

    def test_h5_3_issues_add_15000_dedup_linear(self):
        issues = _empirical_core.Issues(max_reasons=20_000, max_reason_bytes=4_000_000)
        for i in range(15_000):
            issues.add(f"code_{i % 50}", f"unique blocking reason {i:05d}")
        for i in range(15_000):
            issues.add(f"code_{i % 50}", f"unique blocking reason {i:05d}")
        self.assertEqual(len(issues.reasons), 15_000)
        self.assertEqual(len(issues.codes), 50)

    # ------------------------------------------------------------------
    # H6.2 (PYTHONIOENCODING=ascii with non-ASCII UTF-8 input)
    # ------------------------------------------------------------------
    def test_h6_2_pythonioencoding_ascii_non_ascii_waves21_to_25_and_29(self):
        configs = (
            ("assess-organismal-exposure-evidence", "organismal_exposure_empirical_demo.json"),
            ("assess-immune-pathology-evidence", "immune_pathology_empirical_demo.json"),
            ("assess-reproductive-developmental-evidence", "reproductive_developmental_empirical_demo.json"),
            ("assess-plant-regeneration-generational-evidence", "plant_regeneration_generational_empirical_demo.json"),
            ("assess-longevity-aging-evidence", "longevity_aging_empirical_demo.json"),
            ("assess-delivery-coverage-evidence", "delivery_cell_coverage_empirical_demo.json"),
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for cmd, demo_name in configs:
                with self.subTest(cmd=cmd):
                    data = json.loads((EXAMPLES_DIR / demo_name).read_text(encoding="utf-8"))
                    data["limitations"] = f"{data['limitations']} [UTF-8 café μg β]"
                    in_path = root / f"{cmd}-utf8.json"
                    out_path = root / f"{cmd}-out.json"
                    in_path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
                    res = subprocess.run(
                        [sys.executable, "-B", "-m", "baseevidence.cli", cmd, "--dataset", str(in_path), "--out", str(out_path)],
                        cwd=REPO_ROOT,
                        env=dict(os.environ, PYTHONPATH=str(REPO_ROOT / "src"), PYTHONIOENCODING="ascii"),
                        capture_output=True,
                        check=False,
                    )
                    self.assertEqual(res.returncode, 0, res.stderr.decode("utf-8", "replace"))
                    self.assertTrue(out_path.is_file())
                    self.assertEqual(res.stdout, out_path.read_bytes())
                    self.assertIn("café", out_path.read_text(encoding="utf-8"))

    # ------------------------------------------------------------------
    # H8.1 (Waves 20-22 negative gate tests)
    # ------------------------------------------------------------------
    def test_h8_1_waves20_to_22_negative_gates(self):
        # Wave 20: _visible_color_qc_issues
        issues = pigmentation_empirical._Issues()
        statuses = []
        assays = {"a1": {"domain": pigmentation_empirical.VISIBLE_COLOR_DOMAIN}}
        pigmentation_empirical._visible_color_qc_issues(issues, "Vis", ["a1"], [], assays, statuses)
        self.assertIn("missing_visible_color_calibration_qc", issues.codes)
        self.assertEqual(statuses, ["not_assessed"])

        issues2 = pigmentation_empirical._Issues()
        statuses2 = []
        qc_fail = [{
            "qc_id": "q1",
            "assay_id": "a1",
            "kind": pigmentation_empirical.DOMAIN_QC_KIND[pigmentation_empirical.VISIBLE_COLOR_DOMAIN],
            "component": "color_calibration",
            "status": "failed",
            "provenance": {"record_kind": "synthetic"},
            "direct_empirical": True,
            "direct_measurement": True,
        }]
        pigmentation_empirical._visible_color_qc_issues(issues2, "Vis", ["a1"], qc_fail, assays, statuses2)
        self.assertIn("calibration_qc_not_passed", issues2.codes)
        self.assertIn("nonmeasured_calibration_qc", issues2.codes)

        # Wave 22: _evaluate_administration & unscheduled admin
        doc22 = t22.measured_document()
        reg22 = {
            "independent_units": doc22["independent_units"],
        }
        admin_rec = copy.deepcopy(doc22["administration_records"][0])
        admin_rec["status"] = "missing"
        admin_rec["actual_time"] = Decimal("99")
        unit_row = {"unit_id": admin_rec["unit_id"], "dosed": False, "unknown_disposition": True}
        st, adm_issues = immune_pathology_empirical._evaluate_administration(admin_rec, reg22, unit_row)
        self.assertEqual(st, "insufficient")
        adm_codes = {code for code, _msg in adm_issues}
        self.assertIn("administration_not_measured", adm_codes)
        self.assertIn("actual_administration_time_mismatch", adm_codes)
        self.assertIn("administration_unit_disposition", adm_codes)

        doc22_unsched = t22.measured_document()
        doc22_unsched["administration_records"][0]["scheduled_time"] = Decimal("999")
        rep22_unsched = immune_pathology_empirical.assess_immune_pathology_empirical_input(doc22_unsched)
        self.assertIn(
            "unscheduled_administration_record",
            rep22_unsched["evidence_gates"][immune_pathology_empirical.D1]["blocking_codes"],
        )

        # Wave 21: _cross_domain_issues
        doc21 = t21.measured_document()
        rep21 = organismal_exposure_empirical.assess_organismal_exposure_empirical_input(doc21)
        fake_ledger = copy.deepcopy(rep21["evidence_ledger"])
        fake_ledger[organismal_exposure_empirical.DOMAIN_LEDGER_KEYS[organismal_exposure_empirical.D1]]["treated_arm_ids"] = ["OTHER-ARM"]
        cross_res = organismal_exposure_empirical._cross_domain_issues(fake_ledger, rep21["domain_summaries"])
        self.assertTrue(any(c == "cross_domain_arm_mismatch" for c, _m in cross_res[organismal_exposure_empirical.D1]))

    # ------------------------------------------------------------------
    # M1.1, M1.2, M1.3
    # ------------------------------------------------------------------
    def test_m1_1_resolve_report_no_host_oracle_and_symlink_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            entry_etc = {"source_id": "s1", "path": "/etc/passwd", "bytes": 10, "sha256": "0" * 64, "scope_id": "sc"}
            entry_none = {"source_id": "s1", "path": "/nonexistent_xyz_path_123", "bytes": 10, "sha256": "0" * 64, "scope_id": "sc"}
            with self.assertRaises(ValueError) as err1:
                cross_model_safety_ledger._resolve_report(root, entry_etc)
            with self.assertRaises(ValueError) as err2:
                cross_model_safety_ledger._resolve_report(root, entry_none)
            self.assertEqual(str(err1.exception), str(err2.exception))

            outside = root / "outside.json"
            outside.write_bytes(b"{}")
            sub = root / "sub"
            sub.mkdir()
            sym = sub / "link.json"
            sym.symlink_to(outside)
            entry_sym = {"source_id": "s1", "path": "link.json", "bytes": 2, "sha256": hashlib.sha256(b"{}").hexdigest(), "scope_id": "sc"}
            with self.assertRaisesRegex(ValueError, "cannot be resolved safely"):
                cross_model_safety_ledger._resolve_report(sub, entry_sym)

    @unittest.skipIf(os.name != "posix", "POSIX umask check")
    def test_m1_2_atomic_io_and_ledger_write_respect_umask_077(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            prev = os.umask(0o077)
            try:
                p1 = root / "atomic.json"
                atomic_io.write_exclusive_atomic(p1, b"{}\n", revalidate=True)
                self.assertEqual(stat.S_IMODE(p1.stat().st_mode), 0o600)

                p2 = root / "ledger.json"
                cross_model_safety_ledger.write_safety_evidence_ledger_exclusive(p2, b"{}\n")
                self.assertEqual(stat.S_IMODE(p2.stat().st_mode), 0o600)
            finally:
                os.umask(prev)

    def test_m1_3_waves11_to_25_ansi_100kb_key_bounded_escaped_error(self):
        huge_ansi_key = "\x1b[31m" + ("K" * 100_000)
        payload = json.dumps({huge_ansi_key: 1}).encode("utf-8")
        assessors = (
            ("w11", clonal_dynamics.load_clonal_dynamics_input, clonal_dynamics.simulate_clonal_dynamics_input),
            ("w12", spatial_clonal_dynamics.load_spatial_clonal_dynamics_input, spatial_clonal_dynamics.simulate_spatial_clonal_dynamics_input),
            ("w13d", epigenetic_dynamics.load_epigenetic_dynamics_input, epigenetic_dynamics.simulate_epigenetic_dynamics_input),
            ("w13c", epigenetic_calibration.load_epigenetic_calibration_input, epigenetic_calibration.calibrate_epigenetic_dynamics_input),
            ("w14", pigmentation_dynamics.load_pigmentation_dynamics_input, pigmentation_dynamics.simulate_pigmentation_dynamics_input),
            ("w17", clonal_spatial_empirical.load_clonal_spatial_empirical_input, clonal_spatial_empirical.assess_clonal_spatial_empirical_input),
            ("w18", chromatin_multiomic_empirical.load_chromatin_multiomic_empirical_input, chromatin_multiomic_empirical.assess_chromatin_multiomic_empirical_input),
            ("w19", organismal_function_empirical.load_organismal_function_empirical_input, organismal_function_empirical.assess_organismal_function_empirical_input),
            ("w20", pigmentation_empirical.load_pigmentation_evidence_input, pigmentation_empirical.assess_pigmentation_evidence_input),
            ("w21", organismal_exposure_empirical.load_organismal_exposure_empirical_input, organismal_exposure_empirical.assess_organismal_exposure_empirical_input),
            ("w22", immune_pathology_empirical.load_immune_pathology_empirical_input, immune_pathology_empirical.assess_immune_pathology_empirical_input),
            ("w23", reproductive_developmental_empirical.load_reproductive_developmental_empirical_input, reproductive_developmental_empirical.assess_reproductive_developmental_empirical_input),
            ("w24", plant_regeneration_generational_empirical.load_plant_regeneration_generational_empirical_input, plant_regeneration_generational_empirical.assess_plant_regeneration_generational_empirical_input),
            ("w25", longevity_aging_empirical.load_longevity_aging_empirical_input, longevity_aging_empirical.assess_longevity_aging_empirical_input),
        )
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory) / "ansi_100k.json"
            p.write_bytes(payload)
            for label, loader, runner in assessors:
                with self.subTest(wave=label):
                    loaded = loader(p)
                    with self.assertRaises(ValueError) as caught:
                        runner(loaded)
                    msg = str(caught.exception)
                    self.assertNotIn("\x1b", msg)
                    self.assertLess(len(msg.encode("utf-8")), 1_200)

    # ------------------------------------------------------------------
    # M2.5 - M2.8, M3.2
    # ------------------------------------------------------------------
    def test_m2_5_waves18_and_19_exact_decimal_boundary_washout_margin(self):
        # Wave 18: 0.1 + 0.2 == 0.3 exact washout boundary
        d18 = t18.measured_document()
        d18["evidence_ledger"]["tissue_function"]["follow_up_duration_time_units"] = 0.1
        dur18 = d18["evidence_ledger"]["post_withdrawal_durability"]
        dur18["washout_duration_time_units"] = 0.2
        dur18["follow_up_duration_time_units"] = 0.3
        dur18["schedule"]["required_times"] = [0.3]
        for obs in d18["observations"]:
            if obs["domain"] == chromatin_multiomic_empirical.FUNCTION_DOMAIN and obs["time"] == 30:
                obs["time"] = 0.1
            elif obs["domain"] == chromatin_multiomic_empirical.DURABILITY_DOMAIN and obs["time"] == 40:
                obs["time"] = 0.3
        rep18 = chromatin_multiomic_empirical.assess_chromatin_multiomic_empirical_input(d18)
        dur18_gate = rep18["evidence_gates"][chromatin_multiomic_empirical.DURABILITY_DOMAIN]
        self.assertNotIn("Durability follow-up must extend", " ".join(dur18_gate["blocking_reasons"]))

        # Wave 19: 0.3 - 0.1 == 0.2 exact post-induction margin
        d19 = t19.measured_document()
        time_remap = {5: 0.05, 10: 0.25, 15: 0.3, 20: 0.4, 25: 0.5, 30: 0.6}
        d19["intervention_metadata"]["induction_window"]["end_time_units"] = 0.1
        d19["intervention_metadata"]["post_induction_follow_up"]["minimum_time_units"] = 0.2
        for obs in d19["observations"]:
            if obs["time"] in time_remap:
                obs["time"] = time_remap[obs["time"]]
        for key in ("cardiopulmonary_reserve", "neuromuscular_function", "metabolic_homeostasis", "immune_competence", "neurocognitive_function"):
            entry = d19["evidence_ledger"][key]
            entry["follow_up_duration_time_units"] = 0.3
            entry["schedule"]["final_required_horizon"] = 0.3
            for item in entry["schedule"]["required_assessments"]:
                if item["time"] in time_remap:
                    item["time"] = time_remap[item["time"]]
        d19_dur = d19["evidence_ledger"]["post_withdrawal_durability"]
        d19_dur["follow_up_duration_time_units"] = 0.6
        d19_dur["washout_duration_time_units"] = 0.3
        d19_dur["schedule"]["final_required_horizon"] = 0.6
        for item in d19_dur["schedule"]["required_assessments"]:
            if item["time"] in time_remap:
                item["time"] = time_remap[item["time"]]
        rep19 = organismal_function_empirical.assess_organismal_function_empirical_input(d19)
        self.assertNotIn(
            "post_induction_follow_up_safety_margin_insufficient",
            rep19["evidence_gates"][organismal_function_empirical.DURABILITY_DOMAIN]["blocking_codes"],
        )

    def test_m2_6_pigmentation_dynamics_tiny_horizon_overflow_raises_value_error(self):
        doc = t14.make_input()
        doc["horizon_time_units"] = 0.5
        doc["step_time_units"] = 0.5
        doc["scenarios"] = [t14.make_scenario(
            regions=[t14.make_region(uv=[
                t14.make_uv(window_id="uv-1", start=0.0, end=0.5, input_rate=1e308),
                t14.make_uv(window_id="uv-2", start=0.0, end=0.5, input_rate=1e308),
            ])]
        )]
        with self.assertRaisesRegex(ValueError, "overflow|finite"):
            pigmentation_dynamics.simulate_pigmentation_dynamics_input(doc)

    def test_m2_7_waves21_and_22_symmetric_cross_domain_outlier_d1(self):
        d21 = t21.measured_document()
        d21_d1 = d21["evidence_ledger"][organismal_exposure_empirical.DOMAIN_LEDGER_KEYS[organismal_exposure_empirical.D1]]
        d21_d1["comparator_arm_ids"] = []
        d21_d1["units"] = [row for row in d21_d1["units"] if row["arm_id"] in d21_d1["treated_arm_ids"]]
        rep21 = organismal_exposure_empirical.assess_organismal_exposure_empirical_input(d21)
        self.assertIn(
            "cross_domain_arm_mismatch",
            rep21["evidence_gates"][organismal_exposure_empirical.D1]["blocking_codes"],
        )

        d22 = t22.measured_document()
        d22_d1 = d22["evidence_ledger"][immune_pathology_empirical.DOMAIN_LEDGER_KEYS[immune_pathology_empirical.D1]]
        d22_d1["comparator_arm_ids"] = ["TEST-arm-vehicle"]
        allowed_d22 = set(d22_d1["treated_arm_ids"]) | set(d22_d1["comparator_arm_ids"])
        d22_d1["units"] = [row for row in d22_d1["units"] if row["arm_id"] in allowed_d22]
        rep22 = immune_pathology_empirical.assess_immune_pathology_empirical_input(d22)
        self.assertIn(
            "cross_domain_arm_mismatch",
            rep22["evidence_gates"][immune_pathology_empirical.D1]["blocking_codes"],
        )

    def test_m2_8_organismal_exposure_decimal_inexact_trap_raises_value_error(self):
        doc = t21.measured_document()
        doc["observations"][0]["native_value"] = Decimal("1" + "0" * 299 + "1")
        with decimal.localcontext() as ctx:
            ctx.prec = 28
            ctx.traps[decimal.Inexact] = True
            with self.assertRaises(ValueError):
                organismal_exposure_empirical.assess_organismal_exposure_empirical_input(doc)

    def test_m3_2_encode_safety_evidence_ledger_encodes_decimal_without_sources(self):
        encoded = cross_model_safety_ledger.encode_safety_evidence_ledger({
            "schema_id": cross_model_safety_ledger.SCHEMA_ID,
            "sources": [],
            "decimal_val": Decimal("0.1"),
        })
        self.assertIn(b'"decimal_val": 0.1', encoded)

    def test_m4_1_resolve_report_error_context_size_and_sha256_digests(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            payload = b'{"ok":true}'
            report_path = root / "report.json"
            report_path.write_bytes(payload)
            actual_sha = hashlib.sha256(payload).hexdigest()

            bad_size_entry = {
                "source_id": "src-size-check",
                "path": "report.json",
                "bytes": len(payload) + 10,
                "sha256": actual_sha,
                "scope_id": "sc",
            }
            with self.assertRaises(ValueError) as size_err:
                cross_model_safety_ledger._resolve_report(root, bad_size_entry)
            size_msg = str(size_err.exception)
            self.assertIn("src-size-check", size_msg)
            self.assertIn(f"declared {len(payload) + 10}", size_msg)
            self.assertIn(f"actual {len(payload)}", size_msg)

            wrong_sha = "0" * 64
            bad_sha_entry = {
                "source_id": "src-sha-check",
                "path": "report.json",
                "bytes": len(payload),
                "sha256": wrong_sha,
                "scope_id": "sc",
            }
            with self.assertRaises(ValueError) as sha_err:
                cross_model_safety_ledger._resolve_report(root, bad_sha_entry)
            sha_msg = str(sha_err.exception)
            self.assertIn("src-sha-check", sha_msg)
            self.assertIn(f"expected {wrong_sha}", sha_msg)
            self.assertIn(f"actual {actual_sha}", sha_msg)

    # ------------------------------------------------------------------
    # M5.3 (Waves 11-19 dangling symlink --out)
    # ------------------------------------------------------------------
    def test_m5_3_waves11_to_19_dangling_symlink_out_rejected(self):
        commands = (
            ("simulate-clonal-dynamics", "--scenario", "clonal_dynamics_demo.json"),
            ("simulate-spatial-clonal-dynamics", "--scenario", "spatial_clonal_dynamics_demo.json"),
            ("simulate-epigenetic-dynamics", "--scenario", "epigenetic_dynamics_demo.json"),
            ("calibrate-epigenetic-dynamics", "--dataset", "epigenetic_calibration_demo.json"),
            ("simulate-pigmentation-dynamics", "--scenario", "pigmentation_dynamics_demo.json"),
            ("assess-clonal-evidence", "--dataset", "clonal_spatial_empirical_demo.json"),
            ("assess-chromatin-evidence", "--dataset", "chromatin_multiomic_empirical_demo.json"),
            ("assess-organismal-function-evidence", "--dataset", "organismal_function_empirical_demo.json"),
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for idx, (cmd, flag, demo) in enumerate(commands):
                with self.subTest(cmd=cmd):
                    dangling = root / f"dangling-{idx}.json"
                    dangling.symlink_to(root / f"missing-target-{idx}.json")
                    with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught:
                        main([cmd, flag, str(EXAMPLES_DIR / demo), "--out", str(dangling)])
                    self.assertEqual(caught.exception.code, 2)
                    self.assertIn("append-only", stderr.getvalue())
                    self.assertTrue(dangling.is_symlink())

    def test_m5_3_legacy_cli_optional_and_csv_outputs_reject_dangling_symlinks(self):
        invocations = (
            ("design-oligos", "--locus", "hbb-e6v-rs334", "--mode", "guide", "--guide-type", "epegRNA", "--out"),
            ("design-oligos", "--locus", "hbb-e6v-rs334", "--mode", "guide", "--guide-type", "epegRNA", "--csv-out"),
            ("batch-analyze", "--input", str(EXAMPLES_DIR / "batch_targets_demo.json"), "--json", "--out"),
            ("batch-analyze", "--input", str(EXAMPLES_DIR / "batch_targets_demo.json"), "--json", "--csv-out"),
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for idx, invocation in enumerate(invocations):
                with self.subTest(invocation=invocation):
                    missing = root / f"missing-target-{idx}"
                    dangling = root / f"dangling-{idx}"
                    dangling.symlink_to(missing)
                    with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught:
                        main([*invocation, str(dangling)])
                    self.assertEqual(caught.exception.code, 2)
                    self.assertIn("already exists", stderr.getvalue())
                    self.assertTrue(dangling.is_symlink())
                    self.assertFalse(missing.exists())

    # ------------------------------------------------------------------
    # M6.1 - M6.4 & L1 (Doc consistency & L1 scrub)
    # ------------------------------------------------------------------
    def test_m6_and_l1_doc_consistency_and_hygiene_gates(self):
        doc_files = [
            REPO_ROOT / "README.md",
            REPO_ROOT / "REPORT.md",
            REPO_ROOT / "NEXT.md",
            *sorted((REPO_ROOT / "docs").glob("*.md")),
            *sorted((REPO_ROOT / "applications").glob("*.md")),
        ]
        prohibited = (
            re.compile(r"/tmp/kilo/"),
            re.compile(r"\bses_"),
            re.compile(r"/workspace/checkpoint-manifest"),
            re.compile(r"requirement has no scope field", re.IGNORECASE),
            re.compile(r"published path is never unlinked", re.IGNORECASE),
        )
        for doc_path in doc_files:
            text = doc_path.read_text(encoding="utf-8")
            for pattern in prohibited:
                self.assertIsNone(
                    pattern.search(text),
                    f"Prohibited pattern {pattern.pattern!r} found in {doc_path.name}",
                )

        ledger_doc = (REPO_ROOT / "docs" / "CROSS_MODEL_SAFETY_LEDGER.md").read_text(encoding="utf-8")
        all_129_codes = sorted({
            *ledger_vocab.NONCLAIMS,
            *ledger_vocab.ORGANISMAL_NONCLAIMS,
            *ledger_vocab.ORGANISMAL_EXPOSURE_EMPIRICAL_NONCLAIMS,
            *ledger_vocab.IMMUNE_PATHOLOGY_EMPIRICAL_NONCLAIMS,
            *ledger_vocab.REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_NONCLAIMS,
            *ledger_vocab.PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_NONCLAIMS,
            *ledger_vocab.LONGEVITY_AGING_EMPIRICAL_NONCLAIMS,
            *ledger_vocab.REGENERATIVE_REPAIR_EMPIRICAL_NONCLAIMS,
            *ledger_vocab.COMBINATION_INTERACTION_EMPIRICAL_NONCLAIMS,
            *ledger_vocab.GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_NONCLAIMS,
            *ledger_vocab.DELIVERY_CELL_COVERAGE_EMPIRICAL_NONCLAIMS,
            *ledger_vocab.PIGMENTATION_EMPIRICAL_NONCLAIMS,
        })
        self.assertEqual(len(all_129_codes), 129)
        for code in all_129_codes:
            self.assertIn(code, ledger_doc)

        for adapter in ADAPTER_REGISTRY.values():
            mod_name = "baseevidence.pigmentation_empirical" if adapter.scope_key == "pigmentation_evidence" else f"baseevidence.{adapter.scope_key}"
            mod = importlib.import_module(mod_name)
            mod_nonclaims = getattr(mod, "NONCLAIMS", None)
            if isinstance(mod_nonclaims, dict) and mod_nonclaims:
                doc_name = "PIGMENTATION_EMPIRICAL.md" if adapter.scope_key == "pigmentation_evidence" else f"{adapter.scope_key.upper()}.md"
                guide_text = (REPO_ROOT / "docs" / doc_name).read_text(encoding="utf-8")
                for nc_code in mod_nonclaims:
                    self.assertIn(nc_code, guide_text, f"Missing {nc_code} in {doc_name}")

        wave27_28_pins = (
            EXAMPLES_DIR / "cross_model_safety_ledger" / "combination_interaction_empirical.json",
            EXAMPLES_DIR / "combination_interaction_empirical_ledger_demo.json",
            EXAMPLES_DIR / "cross_model_safety_ledger" / "genomic_instability_oncogenic_empirical.json",
            EXAMPLES_DIR / "genomic_instability_oncogenic_empirical_ledger_demo.json",
        )
        pin_docs = (
            REPO_ROOT / "README.md",
            REPO_ROOT / "REPORT.md",
            REPO_ROOT / "NEXT.md",
            REPO_ROOT / "docs" / "CROSS_MODEL_SAFETY_LEDGER.md",
        )
        pin_texts = [p.read_text(encoding="utf-8") for p in pin_docs]
        for artifact in wave27_28_pins:
            digest = hashlib.sha256(artifact.read_bytes()).hexdigest()
            for doc_path, text in zip(pin_docs, pin_texts, strict=True):
                self.assertIn(digest, text, f"Digest {digest} of {artifact.name} missing from {doc_path.name}")

    # ------------------------------------------------------------------
    # Structural verifier: one-sided blocking metadata
    # ------------------------------------------------------------------
    def test_structural_verifier_rejects_one_sided_blocking_codes_or_reasons(self):
        spec = organismal_exposure_empirical._report_spec()
        cases = (
            (
                "observation-codes-only",
                {
                    "observations": [{"observation_id": "o1"}],
                    "observation_assessments": [{"observation_id": "o1", "blocking_codes": ["forged"]}],
                },
            ),
            (
                "observation-reasons-only",
                {
                    "observations": [{"observation_id": "o1"}],
                    "observation_assessments": [{"observation_id": "o1", "blocking_reasons": ["forged"]}],
                },
            ),
            (
                "administration-codes-only",
                {
                    "administration_records": [{"administration_id": "a1"}],
                    "administration_assessments": [{"administration_id": "a1", "blocking_codes": ["forged"]}],
                },
            ),
            (
                "administration-reasons-only",
                {
                    "administration_records": [{"administration_id": "a1"}],
                    "administration_assessments": [{"administration_id": "a1", "blocking_reasons": ["forged"]}],
                },
            ),
        )
        for label, report in cases:
            with self.subTest(case=label):
                report["resource_usage"] = {}
                with self.assertRaisesRegex(ValueError, "blocking_codes vs blocking_reasons mismatch"):
                    _empirical_core._verify_conservation_and_assessments(report, spec, "test", {})

        valid = {
            "observations": [{"observation_id": "o1"}],
            "observation_assessments": [{"observation_id": "o1", "blocking_codes": [], "blocking_reasons": []}],
            "administration_records": [{"administration_id": "a1"}],
            "administration_assessments": [
                {"administration_id": "a1", "blocking_codes": [], "blocking_reasons": []},
            ],
            "resource_usage": {},
        }
        _empirical_core._verify_conservation_and_assessments(valid, spec, "test", {})

    def test_structural_verifier_rejects_forged_adverse_assessments_on_complete_reports(self):
        def eligible_with_reasons(rows):
            rows[0]["blocking_reasons"] = ["forged"]

        def eligible_with_reasons_and_no_codes_key(rows):
            rows[0]["blocking_reasons"] = ["forged"]
            del rows[0]["blocking_codes"]

        def duplicate_hides_another_record(rows):
            rows[1] = copy.deepcopy(rows[0])

        def downgraded_with_codes_only(rows):
            rows[0].update(empirical_status="not_measured_or_ineligible", blocking_codes=["forged"])

        def altered_mirrored_field(rows):
            rows[0]["domain"] = "forged"

        workflows = (
            (regenerative_repair_empirical, regenerative_repair_empirical.assess_regenerative_repair_empirical_input, t26),
            (combination_interaction_empirical, combination_interaction_empirical.assess_combination_interaction_empirical_input, t27),
        )
        for module, assess, fixtures in workflows:
            report = assess(fixtures.measured_document())
            self.assertGreater(len(report["adverse_assessments"]), 1)
            module._validate_emitted_report(report)
            for forge in (
                eligible_with_reasons,
                eligible_with_reasons_and_no_codes_key,
                duplicate_hides_another_record,
                downgraded_with_codes_only,
                altered_mirrored_field,
            ):
                with self.subTest(module=module.__name__, forgery=forge.__name__):
                    forged = copy.deepcopy(report)
                    forge(forged["adverse_assessments"])
                    with self.assertRaisesRegex(ValueError, "adverse_assessments"):
                        module._validate_emitted_report(forged)

    # ------------------------------------------------------------------
    # M7.2 (Internal AttributeError not masked as ValueError)
    # ------------------------------------------------------------------
    def test_m7_2_internal_attribute_error_inside_build_report_not_masked(self):
        with mock.patch.object(
            reproductive_developmental_empirical,
            "_domain_gate",
            side_effect=AttributeError("injected internal bug"),
        ):
            with self.assertRaises(AttributeError):
                reproductive_developmental_empirical.assess_reproductive_developmental_empirical_input(
                    t23.measured_document("animal", "in_utero")
                )

        with mock.patch.object(
            delivery_cell_coverage_empirical,
            "_domain_gate",
            side_effect=AttributeError("injected internal bug"),
        ):
            doc29 = delivery_cell_coverage_empirical.load_delivery_cell_coverage_empirical_input(
                EXAMPLES_DIR / "delivery_cell_coverage_empirical_demo.json"
            )
            with self.assertRaises(AttributeError):
                delivery_cell_coverage_empirical.assess_delivery_cell_coverage_empirical_input(doc29)

    # ------------------------------------------------------------------
    # L2 (epigenetic_calibration mixed intervals + missing files -> ValueError)
    # ------------------------------------------------------------------
    def test_l2_epigenetic_calibration_mixed_intervals_and_missing_files_value_error(self):
        doc = t13c.one_series_document()
        # With MAX_REFINEMENT_ITERATIONS=1, narrow interval still converges on iter 1, or wide interval hits limit:
        # Force all intervals to hit limit when MAX_REFINEMENT_ITERATIONS=1 and narrow bounds check iter-1 best.
        with mock.patch.object(epigenetic_calibration, "MAX_REFINEMENT_ITERATIONS", 1), \
                mock.patch.object(epigenetic_calibration, "LOG_RATE_TOLERANCE", 1e-12):
            rep = epigenetic_calibration.calibrate_epigenetic_dynamics_input(doc)
        self.assertEqual(rep["axes"][0]["series_fits"][0]["optimizer"]["termination_status"], "iteration_limit")

        with mock.patch.object(epigenetic_calibration, "MAX_REFINEMENT_ITERATIONS", 1), \
                mock.patch.object(epigenetic_calibration, "MAX_RATE_GRID_POINTS", 3), \
                mock.patch.object(epigenetic_calibration, "LOG_RATE_TOLERANCE", 100.0):
            # Iter 1 still evaluates first_result/second_result and finds best even when immediate convergence holds
            rep_narrow = epigenetic_calibration.calibrate_epigenetic_dynamics_input(doc)
        self.assertGreater(rep_narrow["axes"][0]["series_fits"][0]["optimizer"]["objective_evaluations"], 3)

        missing = REPO_ROOT / "nonexistent_missing_input_file_xyz_12345.json"
        for loader in (
            cross_model_safety_ledger.compose_safety_evidence_ledger,
            clonal_dynamics.load_clonal_dynamics_input,
            spatial_clonal_dynamics.load_spatial_clonal_dynamics_input,
            epigenetic_dynamics.load_epigenetic_dynamics_input,
            epigenetic_calibration.load_epigenetic_calibration_input,
            pigmentation_dynamics.load_pigmentation_dynamics_input,
        ):
            with self.subTest(loader=loader.__name__):
                with self.assertRaises(ValueError):
                    loader(missing)

    # ------------------------------------------------------------------
    # M7.1 (Centralized SHA-256 pin registry without duplicate literals)
    # ------------------------------------------------------------------
    def test_m7_1_centralized_ledger_pin_registry_has_no_duplicate_literals(self):
        self.assertEqual(len(ARTIFACT_REQUEST_PIN_RECORDS), 31)
        self.assertEqual(len(ARTIFACT_REQUEST_PINS), 31)
        self.assertEqual(len(COMPOSED_PIN_RECORDS), 13)
        self.assertEqual(len(COMPOSED_PINS), 13)
        self.assertEqual(len(artifact_request_pins_through(29)), 31)
        self.assertEqual(len(composed_pins_through(29)), 13)

        for name, expected_sha in ARTIFACT_REQUEST_PINS.items():
            path = ledger_example_path(name)
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), expected_sha, name)
        for name, expected_sha in NATIVE_DEMO_INPUT_PINS.items():
            path = EXAMPLES_DIR / name
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), expected_sha, name)

        centralized_hashes = set(ARTIFACT_REQUEST_PINS.values()) | set(COMPOSED_PINS.values()) | set(NATIVE_DEMO_INPUT_PINS.values())
        refactored_test_files = (
            "test_cross_model_safety_ledger.py",
            "test_wave26_regenerative_repair_ledger.py",
            "test_wave27_combination_interaction_ledger.py",
            "test_wave28_genomic_instability_oncogenic_ledger.py",
            "test_wave29_delivery_cell_coverage_ledger.py",
            "test_organismal_function_empirical.py",
            "test_combination_interaction_empirical.py",
            "test_genomic_instability_oncogenic_empirical.py",
        )
        tests_dir = REPO_ROOT / "tests"
        for filename in refactored_test_files:
            text = (tests_dir / filename).read_text(encoding="utf-8")
            for digest in centralized_hashes:
                self.assertNotIn(
                    digest,
                    text,
                    f"Duplicate committed pin literal {digest[:12]}... still hardcoded in tests/{filename}",
                )


if __name__ == "__main__":
    unittest.main()
