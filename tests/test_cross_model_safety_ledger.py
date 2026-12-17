import copy
import hashlib
import io
import json
import os
import runpy
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from baseevidence import chromatin_multiomic_empirical as chromatin_module
from baseevidence import clonal_spatial_empirical as empirical_module
from baseevidence import cross_model_safety_ledger as ledger_module
from baseevidence import organismal_function_empirical as organismal_module
from baseevidence.chromatin_multiomic_empirical import EMPIRICAL_DOMAINS as CHROMATIN_DOMAINS
from baseevidence.chromatin_multiomic_empirical import (
    assess_chromatin_multiomic_empirical_input,
    encode_chromatin_multiomic_empirical,
)
from baseevidence.cli import main
from baseevidence.clonal_spatial_empirical import (
    EMPIRICAL_DOMAINS,
    assess_clonal_spatial_empirical_input,
    encode_clonal_spatial_empirical,
)
from baseevidence.cross_model_safety_ledger import (
    INPUT_SCHEMA_ID,
    SCHEMA_ID,
    compose_safety_evidence_ledger,
    encode_safety_evidence_ledger,
)
from baseevidence.epigenetic_calibration import calibrate_epigenetic_dynamics_input, encode_epigenetic_calibration
from baseevidence.organismal_function_empirical import EMPIRICAL_DOMAINS as ORGANISMAL_DOMAINS
from baseevidence.organismal_function_empirical import (
    assess_organismal_function_empirical_input,
    encode_organismal_function_empirical,
)
from baseevidence.pigmentation_dynamics import encode_pigmentation_dynamics, simulate_pigmentation_dynamics_input

REPO_ROOT = Path(__file__).resolve().parents[1]
EXAMPLE_DIR = REPO_ROOT / "examples" / "cross_model_safety_ledger"
TEST_DIR = Path(__file__).resolve().parent
SCOPE = "test-declared-unverified-scope"
ALL_DOMAINS = (
    "clonal_dynamics.model_output",
    "spatial_clonal_dynamics.model_output",
    "epigenetic_dynamics.model_output",
    "epigenetic_calibration.chromatin_longitudinal",
    "epigenetic_calibration.lineage_identity",
    "epigenetic_calibration.oncogenic_safety",
    "epigenetic_calibration.tissue_function",
    "epigenetic_calibration.post_withdrawal_durability",
    "pigmentation_dynamics.editing_spatial_coverage",
    "pigmentation_dynamics.exposure_phenotype_measurement",
    "pigmentation_dynamics.oncogenic_outcomes",
)
MEASURED_DOMAINS = ALL_DOMAINS[3:]


def encoded(document):
    return (json.dumps(document, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")


def research(requirements, *, scope=SCOPE, claim_id="research-claim"):
    return {
        "claim_id": claim_id,
        "claim_kind": "research_evidence_completeness",
        "scope_id": scope,
        "requirements": requirements,
    }


def biological(requirements, *, scope=SCOPE, claim_id="biological-claim"):
    return {
        "claim_id": claim_id,
        "claim_kind": "biological_or_clinical",
        "scope_id": scope,
        "requirements": requirements,
    }


def empirical_raw(document, *, scope=SCOPE):
    document = copy.deepcopy(document)
    document["scope_id"] = scope
    return encode_clonal_spatial_empirical(assess_clonal_spatial_empirical_input(document))


class CrossModelSafetyLedgerChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.default_documents = {}
        cls.default_raw = {}
        for kind in ("clonal", "spatial", "epigenetic", "calibration", "pigmentation"):
            raw = (EXAMPLE_DIR / f"{kind}.json").read_bytes()
            cls.default_raw[kind] = raw
            cls.default_documents[kind] = json.loads(raw)

        calibration_helpers = runpy.run_path(str(TEST_DIR / "test_epigenetic_calibration.py"))
        calibration_document = calibration_helpers["complete_measured_ledger_only"](
            calibration_helpers["one_series_document"]()
        )
        calibration_document["dataset_id"] = "TEST-ONLY-DECLARED-MEASURED-LOOKING-UNVERIFIED"
        calibration_document["provenance"]["record_kind"] = "measured"
        calibration_document["provenance"]["source_description"] = (
            "TEST-ONLY declared measured-looking fixture; unverified and wholly synthetic, not a real biological record."
        )
        for axis in calibration_document["axes"]:
            axis["provenance"]["record_kind"] = "measured"
            axis["provenance"]["source_description"] = (
                "TEST-ONLY declared measured-looking axis metadata; no real measurements exist."
            )
        cls.complete_calibration_document = calibrate_epigenetic_dynamics_input(calibration_document)
        cls.complete_calibration_raw = encode_epigenetic_calibration(cls.complete_calibration_document)

        fully_calibrated = calibration_helpers["complete_measured_ledger_only"](
            calibration_helpers["make_input"]()
        )
        fully_calibrated["provenance"]["record_kind"] = "measured"
        for axis in fully_calibrated["axes"]:
            axis["provenance"]["record_kind"] = "measured"
        cls.biologically_calibrated_document = calibrate_epigenetic_dynamics_input(fully_calibrated)
        cls.biologically_calibrated_raw = encode_epigenetic_calibration(cls.biologically_calibrated_document)

        synthetic_calibration = calibration_helpers["complete_measured_ledger_only"](
            calibration_helpers["one_series_document"]()
        )
        cls.synthetic_gate_calibration_raw = encode_epigenetic_calibration(
            calibrate_epigenetic_dynamics_input(synthetic_calibration)
        )

        insufficient_calibration = calibration_helpers["complete_measured_ledger_only"](
            calibration_helpers["one_series_document"]()
        )
        insufficient_calibration["provenance"]["record_kind"] = "measured"
        for axis in insufficient_calibration["axes"]:
            axis["provenance"]["record_kind"] = "measured"
        insufficient_calibration["evidence_ledger"]["oncogenic_safety"]["status"] = "insufficient"
        cls.insufficient_calibration_raw = encode_epigenetic_calibration(
            calibrate_epigenetic_dynamics_input(insufficient_calibration)
        )

        no_fit_document = calibration_helpers["one_series_document"]()
        no_fit_document = calibration_helpers["replace_observations"](
            no_fit_document,
            no_fit_document["series"][0]["observations"][:3],
        )
        no_fit_calibration = calibration_helpers["complete_measured_ledger_only"](no_fit_document)
        no_fit_calibration["provenance"]["record_kind"] = "measured"
        for axis in no_fit_calibration["axes"]:
            axis["provenance"]["record_kind"] = "measured"
        cls.no_fit_calibration_raw = encode_epigenetic_calibration(
            calibrate_epigenetic_dynamics_input(no_fit_calibration)
        )

        single_donor_calibration = calibration_helpers["complete_measured_ledger_only"](
            calibration_helpers["one_series_document"]()
        )
        single_donor_calibration["provenance"]["record_kind"] = "measured"
        for axis in single_donor_calibration["axes"]:
            axis["provenance"]["record_kind"] = "measured"
        cls.single_donor_calibration_raw = encode_epigenetic_calibration(
            calibrate_epigenetic_dynamics_input(single_donor_calibration)
        )

        pigmentation_helpers = runpy.run_path(str(TEST_DIR / "test_pigmentation_dynamics.py"))
        pigmentation_document = pigmentation_helpers["complete_measured_ledger_only"](
            pigmentation_helpers["make_input"]()
        )
        pigmentation_document["provenance"]["source_description"] = (
            "TEST-ONLY declared measured-looking fixture; unverified and wholly synthetic, no biological observation."
        )
        for entry in pigmentation_document["evidence_ledger"].values():
            entry["provenance"]["source_description"] = (
                "TEST-ONLY declared measured-looking ledger metadata; unverified, no real experiment."
            )
        cls.complete_pigmentation_document = simulate_pigmentation_dynamics_input(pigmentation_document)
        cls.complete_pigmentation_raw = encode_pigmentation_dynamics(cls.complete_pigmentation_document)
        cls.pigmentation_helpers = pigmentation_helpers

        empirical_helpers = runpy.run_path(str(TEST_DIR / "test_clonal_spatial_empirical.py"))
        cls.empirical_helpers = empirical_helpers
        cls.complete_empirical_document = assess_clonal_spatial_empirical_input(
            {**empirical_helpers["measured_document"](), "scope_id": SCOPE}
        )
        cls.complete_empirical_raw = encode_clonal_spatial_empirical(cls.complete_empirical_document)
        cls.synthetic_empirical_raw = empirical_raw(empirical_helpers["synthetic_document"]())
        cls.committed_empirical_raw = encode_clonal_spatial_empirical(
            assess_clonal_spatial_empirical_input(empirical_helpers["synthetic_document"]())
        )
        chromatin_helpers = runpy.run_path(str(TEST_DIR / "test_chromatin_multiomic_empirical.py"))
        cls.chromatin_helpers = chromatin_helpers
        cls.complete_chromatin_document = assess_chromatin_multiomic_empirical_input(
            {**chromatin_helpers["measured_document"](), "scope_id": SCOPE}
        )
        cls.complete_chromatin_raw = encode_chromatin_multiomic_empirical(cls.complete_chromatin_document)
        cls.synthetic_chromatin_raw = encode_chromatin_multiomic_empirical(
            assess_chromatin_multiomic_empirical_input({**chromatin_helpers["synthetic_document"](), "scope_id": SCOPE})
        )
        cls.committed_chromatin_raw = encode_chromatin_multiomic_empirical(
            assess_chromatin_multiomic_empirical_input(chromatin_helpers["synthetic_document"]())
        )

    def complete_pigmentation_with_static_status(self, status):
        helpers = self.pigmentation_helpers
        declared = status in ("synthetic_declared", "measured_declared")
        coverage = {
            "area": None,
            "cell_fraction": 0.25 if declared else None,
            "cell_fraction_status": status,
            "notes": "TEST-ONLY declared per-ID status; unverified and not a biological measurement.",
        }
        locus = helpers["make_locus"](
            status=status,
            **({"intended_clean_cell_fraction": 0.1} if declared else {}),
        )
        region = helpers["make_region"](coverage=coverage, loci=[locus])
        document = helpers["make_input"](scenarios=[helpers["make_scenario"](regions=[region])])
        document = helpers["complete_measured_ledger_only"](document)
        report = simulate_pigmentation_dynamics_input(document)
        self.assertEqual(
            report["evidence_gates"]["editing_spatial_coverage_evidence"]["evidence_status"],
            "measured_complete_for_research_evidence",
        )
        self.assertTrue(report["evidence_gates"]["editing_spatial_coverage_evidence"]["gate_passed_for_research_evidence"])
        return encode_pigmentation_dynamics(report)

    def mixed_complete_pigmentation_occurrences(self):
        helpers = self.pigmentation_helpers
        regions = []
        for status in ("measured_declared", "synthetic_declared"):
            coverage = {
                "area": None,
                "cell_fraction": 0.25,
                "cell_fraction_status": status,
                "notes": "TEST-ONLY duplicate occurrence with declared status; no real measurement.",
            }
            locus = helpers["make_locus"](status=status, intended_clean_cell_fraction=0.1)
            regions.append(helpers["make_region"](coverage=coverage, loci=[locus]))
        document = helpers["make_input"](scenarios=[
            helpers["make_scenario"]("test-measured-occurrence", regions=[regions[0]]),
            helpers["make_scenario"]("test-synthetic-occurrence", regions=[regions[1]]),
        ])
        document = helpers["complete_measured_ledger_only"](document)
        report = simulate_pigmentation_dynamics_input(document)
        self.assertTrue(report["evidence_gates"]["editing_spatial_coverage_evidence"]["gate_passed_for_research_evidence"])
        return encode_pigmentation_dynamics(report)

    def write_request(self, directory, report_specs, claims, *, ledger_id="test-ledger"):
        root = Path(directory)
        reports = []
        for source_id, raw, scope in report_specs:
            filename = f"{source_id}.json"
            (root / filename).write_bytes(raw)
            reports.append({
                "source_id": source_id,
                "path": filename,
                "bytes": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest(),
                "scope_id": scope,
            })
        request = {
            "schema_id": INPUT_SCHEMA_ID,
            "ledger_id": ledger_id,
            "reports": reports,
            "claims": claims,
        }
        path = root / "request.json"
        path.write_bytes(encoded(request))
        return path

    def default_specs(self, kinds=("clonal", "spatial", "epigenetic", "calibration", "pigmentation"), *, scope=SCOPE):
        return [(f"{kind}-a", self.default_raw[kind], scope) for kind in kinds]

    def test_all_five_adapters_inventory_native_domains_and_composition_flags(self):
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                self.default_specs(),
                [research([{"domain": domain} for domain in ALL_DOMAINS])],
            )
            report = compose_safety_evidence_ledger(request)
            self.assertEqual(report["schema_id"], SCHEMA_ID)
            self.assertEqual(len(report["sources"]), 5)
            self.assertEqual(
                {domain["domain"] for source in report["sources"] for domain in source["native_domains"]},
                set(ALL_DOMAINS),
            )
            self.assertEqual({source["schema_id"] for source in report["sources"]}, {
                "baseevidence-clonal-dynamics-simulation/1",
                "baseevidence-spatial-clonal-simulation/1",
                "baseevidence-epigenetic-dynamics-simulation/1",
                "baseevidence-epigenetic-calibration/1",
                "baseevidence-pigmentation-dynamics-simulation/1",
            })
            for source in report["sources"]:
                self.assertEqual(source["scope_provenance"], "declared_unverified")
                self.assertFalse(source["scope_authenticated"])
                self.assertNotIn(str(Path(directory).resolve()), json.dumps(source))
                for domain in source["native_domains"]:
                    self.assertTrue(domain["native_evidence_snapshot"] is not None)
                    self.assertTrue(domain["native_statuses"])
            flags = report["composition"]
            self.assertTrue(flags["read_only_evidence_juxtaposition"])
            for key in (
                "simulations_rerun",
                "calibration_rerun",
                "parameters_transferred",
                "biological_states_coupled",
                "numerical_metrics_pooled",
                "scope_links_authenticated",
                "safety_or_readiness_score_computed",
            ):
                self.assertFalse(flags[key])
            self.assertEqual(len(report["coverage"]), len(ALL_DOMAINS))
            self.assertEqual(len(report["compatibilities"]), 10)
            self.assertTrue(report["limitations"])
            self.assertGreater(report["resource_usage"]["aggregate_source_bytes"]["used"], 0)

    def test_order_independent_deterministic_output_and_strict_finite_encoding(self):
        claims = [
            research([{"domain": domain} for domain in ALL_DOMAINS]),
            biological([{"domain": "epigenetic_calibration.oncogenic_safety"}]),
        ]
        with tempfile.TemporaryDirectory() as first_dir, tempfile.TemporaryDirectory() as second_dir:
            first_request = self.write_request(first_dir, self.default_specs(), claims)
            reversed_claims = copy.deepcopy(claims)
            for claim in reversed_claims:
                claim["requirements"].reverse()
            reversed_claims.reverse()
            second_request = self.write_request(second_dir, list(reversed(self.default_specs())), reversed_claims)
            first = encode_safety_evidence_ledger(compose_safety_evidence_ledger(first_request))
            second = encode_safety_evidence_ledger(compose_safety_evidence_ledger(second_request))
            self.assertEqual(first, second)
            self.assertTrue(first.endswith(b"\n"))
            self.assertNotIn(b"NaN", first)
            self.assertNotIn(b"Infinity", first)
            self.assertEqual(json.loads(first)["schema_id"], SCHEMA_ID)
            self.assertNotIn(str(Path(first_dir).resolve()).encode(), first)

    def test_real_cli_replay_no_clobber_and_source_preservation(self):
        source_paths = sorted(EXAMPLE_DIR.glob("*.json"))
        before = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in source_paths}
        with tempfile.TemporaryDirectory() as directory:
            first = Path(directory) / "first.json"
            second = Path(directory) / "second.json"
            stdouts = []
            for output in (first, second):
                with redirect_stdout(io.StringIO()) as stdout:
                    result = main([
                        "compose-safety-evidence-ledger",
                        "--request", str(EXAMPLE_DIR / "request.json"),
                        "--out", str(output),
                    ])
                self.assertEqual(result, 0)
                stdouts.append(stdout.getvalue())
            self.assertEqual(first.read_bytes(), second.read_bytes())
            self.assertEqual(first.read_text(encoding="utf-8"), stdouts[0])
            self.assertEqual(stdouts[0], stdouts[1])
            original = first.read_bytes()
            with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught:
                main([
                    "compose-safety-evidence-ledger",
                    "--request", str(EXAMPLE_DIR / "request.json"),
                    "--out", str(first),
                ])
            self.assertEqual(caught.exception.code, 2)
            self.assertIn("append-only", stderr.getvalue())
            self.assertEqual(stdout.getvalue(), "")
            self.assertEqual(first.read_bytes(), original)
        after = {path: hashlib.sha256(path.read_bytes()).hexdigest() for path in source_paths}
        self.assertEqual(before, after)

    def test_cli_help_and_ingestion_failure_never_creates_out(self):
        with redirect_stdout(io.StringIO()) as help_stdout, self.assertRaises(SystemExit) as help_exit:
            main(["compose-safety-evidence-ledger", "--help"])
        self.assertEqual(help_exit.exception.code, 0)
        self.assertIn("--request", help_stdout.getvalue())
        with tempfile.TemporaryDirectory() as directory:
            document = copy.deepcopy(self.default_documents["clonal"])
            document["schema_id"] = "unsupported/99"
            raw = encoded(document)
            request = self.write_request(directory, [("clonal-a", raw, SCOPE)], [research([{"domain": "clonal_dynamics.model_output"}])])
            output = Path(directory) / "new" / "report.json"
            with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught:
                main(["compose-safety-evidence-ledger", "--request", str(request), "--out", str(output)])
            self.assertEqual(caught.exception.code, 2)
            self.assertIn("unsupported report schema", stderr.getvalue())
            self.assertNotIn("Traceback", stderr.getvalue())
            self.assertEqual(stdout.getvalue(), "")
            self.assertFalse(output.exists())

    def test_exact_raw_pin_rejects_whitespace_and_accepts_only_repinning(self):
        with tempfile.TemporaryDirectory() as directory:
            raw = self.default_raw["clonal"] + b"\n"
            request = self.write_request(directory, [("clonal-a", raw, SCOPE)], [research([{"domain": "clonal_dynamics.model_output"}])])
            document = json.loads(request.read_text())
            document["reports"][0]["bytes"] = len(self.default_raw["clonal"])
            request.write_bytes(encoded(document))
            with self.assertRaisesRegex(ValueError, "byte count mismatch"):
                compose_safety_evidence_ledger(request)
            document = json.loads(request.read_text())
            document["reports"][0]["bytes"] = len(raw)
            document["reports"][0]["sha256"] = hashlib.sha256(self.default_raw["clonal"]).hexdigest()
            request.write_bytes(encoded(document))
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                compose_safety_evidence_ledger(request)

            repinned = json.loads(request.read_text())
            repinned["reports"][0]["bytes"] = len(raw)
            repinned["reports"][0]["sha256"] = hashlib.sha256(raw).hexdigest()
            request.write_bytes(encoded(repinned))
            report = compose_safety_evidence_ledger(request)
            self.assertEqual(report["sources"][0]["bytes"], len(raw))
            self.assertEqual(report["sources"][0]["sha256"], hashlib.sha256(raw).hexdigest())

    def test_digest_mismatch_and_unsupported_model_kind_fail_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(directory, self.default_specs(("clonal",)), [research([{"domain": "clonal_dynamics.model_output"}])])
            document = json.loads(request.read_text())
            document["reports"][0]["sha256"] = "0" * 64
            request.write_bytes(encoded(document))
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                compose_safety_evidence_ledger(request)
        with tempfile.TemporaryDirectory() as directory:
            document = copy.deepcopy(self.default_documents["clonal"])
            document["model_kind"] = "unknown-model"
            request = self.write_request(directory, [("clonal-a", encoded(document), SCOPE)], [research([{"domain": "clonal_dynamics.model_output"}])])
            with self.assertRaisesRegex(ValueError, "inconsistent clonal model identity"):
                compose_safety_evidence_ledger(request)

    def test_malformed_native_gate_boolean_status_and_claim_gates_are_rejected(self):
        pigmentation = copy.deepcopy(self.default_documents["pigmentation"])
        pigmentation["evidence_gates"]["oncogenic_outcome_evidence"]["gate_passed_for_research_evidence"] = "false"
        calibration = copy.deepcopy(self.default_documents["calibration"])
        calibration["evidence_gates"]["oncogenic_safety_evidence"]["evidence_status"] = "measured_complete_for_research_parameterization"
        spatial = copy.deepcopy(self.default_documents["spatial"])
        spatial["claim_assessment"]["clinical_readiness"]["claim_supported"] = "false"
        cases = (
            ("pigmentation-a", pigmentation, "pigmentation_dynamics.oncogenic_outcomes", "evidence_gates"),
            ("calibration-a", calibration, "epigenetic_calibration.oncogenic_safety", "evidence_gates"),
            ("spatial-a", spatial, "spatial_clonal_dynamics.model_output", "claim_supported"),
        )
        for source_id, document, domain, message in cases:
            with self.subTest(source_id=source_id), tempfile.TemporaryDirectory() as directory:
                request = self.write_request(directory, [(source_id, encoded(document), SCOPE)], [research([{"domain": domain}])])
                with self.assertRaisesRegex(ValueError, message):
                    compose_safety_evidence_ledger(request)

    def test_native_valid_biological_parameterization_is_not_overconstrained(self):
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("calibration-a", self.biologically_calibrated_raw, SCOPE)],
                [research([{"domain": "epigenetic_calibration.oncogenic_safety"}])],
            )
            report = compose_safety_evidence_ledger(request)
            source = report["sources"][0]
            self.assertEqual(source["parameterization_status"], "exploratory_fit")
            self.assertTrue(source["native_readiness"]["biological_parameterization_gate_passed"])
            self.assertEqual(report["coverage"][0]["status"], "satisfied_measured_complete")
            self.assertEqual(report["claims"][0]["status"], "eligible_for_scoped_human_review")
            self.assertFalse(report["readiness"]["clinical_ready"])

    def test_calibration_cross_field_invariants_fail_closed(self):
        measured_synthetic_status = copy.deepcopy(self.biologically_calibrated_document)
        measured_synthetic_status["parameterization_status"] = "synthetic_only"

        no_fit_true = json.loads(self.no_fit_calibration_raw)
        no_fit_true["biologically_calibrated"] = True
        no_fit_true["readiness"]["biological_parameterization_gate_passed"] = True

        single_donor_true = json.loads(self.single_donor_calibration_raw)
        single_donor_true["biologically_calibrated"] = True
        single_donor_true["readiness"]["biological_parameterization_gate_passed"] = True

        readiness_mirror = copy.deepcopy(self.biologically_calibrated_document)
        readiness_mirror["readiness"]["biological_parameterization_gate_passed"] = False

        reasons = copy.deepcopy(self.biologically_calibrated_document)
        reasons["biological_calibration_blocking_reasons"] = ["forged reason"]

        fit_inventory = copy.deepcopy(self.biologically_calibrated_document)
        fit_inventory["axes"][0]["fitted_series_count"] = 0

        summary_inventory = copy.deepcopy(self.biologically_calibrated_document)
        summary_inventory["input_summary"]["fitted_series_count"] = 0

        support_flag = copy.deepcopy(self.biologically_calibrated_document)
        support_flag["axes"][0]["adequate_multi_donor_support_and_quality"] = False

        interpretation = copy.deepcopy(self.biologically_calibrated_document)
        interpretation["biological_calibration_interpretation"] = "contradictory interpretation"

        cases = (
            ("measured provenance with synthetic status", measured_synthetic_status, "parameterization_status"),
            ("no fit with true calibration mirrors", no_fit_true, "biologically_calibrated"),
            ("single donor exploratory fit with true mirrors", single_donor_true, "biologically_calibrated"),
            ("readiness mirror", readiness_mirror, "flags disagree"),
            ("blocking reasons", reasons, "blocking_reasons"),
            ("fit inventory", fit_inventory, "counts disagree"),
            ("summary inventory", summary_inventory, "input_summary.fitted_series_count"),
            ("support flag", support_flag, "adequate support flag"),
            ("interpretation", interpretation, "interpretation disagrees"),
        )
        for name, document, message in cases:
            with self.subTest(name=name), tempfile.TemporaryDirectory() as directory:
                request = self.write_request(
                    directory,
                    [("calibration-a", encoded(document), SCOPE)],
                    [research([{"domain": "epigenetic_calibration.oncogenic_safety"}])],
                )
                with self.assertRaisesRegex(ValueError, message):
                    compose_safety_evidence_ledger(request)

    def test_native_boolean_numbers_never_equal_json_booleans(self):
        for value in (0, 1, 0.0, 1.0):
            with self.subTest(field="calibration evidence gate", value=value), tempfile.TemporaryDirectory() as directory:
                document = copy.deepcopy(self.complete_calibration_document)
                document["evidence_gates"]["oncogenic_safety_evidence"]["gate_passed_for_research_parameterization"] = value
                request = self.write_request(
                    directory,
                    [("calibration-a", encoded(document), SCOPE)],
                    [research([{"domain": "epigenetic_calibration.oncogenic_safety"}])],
                )
                with self.assertRaisesRegex(ValueError, "evidence_gates"):
                    compose_safety_evidence_ledger(request)
            with self.subTest(field="pigmentation claim gate", value=value), tempfile.TemporaryDirectory() as directory:
                document = copy.deepcopy(self.default_documents["pigmentation"])
                document["biological_and_clinical_claim_gates"]["clinical_readiness"]["claim_supported"] = value
                request = self.write_request(
                    directory,
                    [("pigmentation-a", encoded(document), SCOPE)],
                    [research([{"domain": "pigmentation_dynamics.oncogenic_outcomes"}])],
                )
                with self.assertRaisesRegex(ValueError, "biological_and_clinical_claim_gates"):
                    compose_safety_evidence_ledger(request)
            with self.subTest(field="calibration readiness", value=value), tempfile.TemporaryDirectory() as directory:
                document = copy.deepcopy(self.complete_calibration_document)
                document["readiness"]["biological_parameterization_gate_passed"] = value
                request = self.write_request(
                    directory,
                    [("calibration-a", encoded(document), SCOPE)],
                    [research([{"domain": "epigenetic_calibration.oncogenic_safety"}])],
                )
                with self.assertRaisesRegex(ValueError, "boolean"):
                    compose_safety_evidence_ledger(request)

    def test_path_escape_symlink_directory_and_special_file_policies(self):
        with tempfile.TemporaryDirectory() as directory, tempfile.TemporaryDirectory() as outside:
            root = Path(directory)
            outside_report = Path(outside) / "outside.json"
            outside_report.write_bytes(self.default_raw["clonal"])
            request = self.write_request(directory, self.default_specs(("clonal",)), [research([{"domain": "clonal_dynamics.model_output"}])])
            document = json.loads(request.read_text())
            for path in ("../outside.json", "."):
                document["reports"][0]["path"] = path
                request.write_bytes(encoded(document))
                with self.subTest(path=path), self.assertRaises(ValueError):
                    compose_safety_evidence_ledger(request)
            if hasattr(os, "symlink"):
                (root / "escape.json").symlink_to(outside_report)
                document["reports"][0]["path"] = "escape.json"
                request.write_bytes(encoded(document))
                with self.assertRaisesRegex(ValueError, "outside the request directory"):
                    compose_safety_evidence_ledger(request)
            if hasattr(os, "mkfifo"):
                os.mkfifo(root / "fifo.json")
                document["reports"][0]["path"] = "fifo.json"
                request.write_bytes(encoded(document))
                with self.assertRaisesRegex(ValueError, "special file"):
                    compose_safety_evidence_ledger(request)

    def test_symlink_swap_between_validation_and_open_is_rejected(self):
        if not hasattr(os, "symlink"):
            self.skipTest("symlinks unavailable")
        with tempfile.TemporaryDirectory() as directory, tempfile.TemporaryDirectory() as outside:
            root = Path(directory)
            outside_report = Path(outside) / "outside.json"
            outside_report.write_bytes(self.default_raw["clonal"])
            request = self.write_request(
                directory,
                self.default_specs(("clonal",)),
                [research([{"domain": "clonal_dynamics.model_output"}])],
            )
            original_open = Path.open
            swapped = False

            def swapping_open(path, mode="r", *args, **kwargs):
                nonlocal swapped
                if path == root / "clonal-a.json" and mode == "rb" and not swapped:
                    swapped = True
                    path.unlink()
                    path.symlink_to(outside_report)
                return original_open(path, mode, *args, **kwargs)

            with mock.patch.object(Path, "open", swapping_open):
                with self.assertRaisesRegex(ValueError, "changed between validation and open"):
                    compose_safety_evidence_ledger(request)
            self.assertTrue(swapped)

    def test_bounded_deep_duplicate_nonfinite_and_non_utf8_json(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            request = root / "request.json"
            for raw in (
                b'{"schema_id": 1, "schema_id": 2}',
                b'{"value": NaN}',
                b'{"value": Infinity}',
                b"\xff{}",
                b"[" * 10000 + b"]" * 10000,
            ):
                request.write_bytes(raw)
                with self.subTest(raw=raw[:30]), self.assertRaises(ValueError):
                    compose_safety_evidence_ledger(request)
            request.write_bytes(b" " * 100)
            with mock.patch.object(ledger_module, "MAX_REQUEST_BYTES", 10):
                with self.assertRaisesRegex(ValueError, "exceeds 10 bytes"):
                    compose_safety_evidence_ledger(request)

    def test_output_byte_cap_is_enforced(self):
        with mock.patch.object(ledger_module, "MAX_OUTPUT_BYTES", 24):
            with self.assertRaisesRegex(ValueError, "serialized bytes"):
                encode_safety_evidence_ledger({"payload": "abcdefghijklmnopqrstuvwxyz"})

    def test_report_json_bounds_and_aggregate_budgets(self):
        with tempfile.TemporaryDirectory() as directory:
            for raw in (
                b'{"schema_id": 1, "schema_id": 2}',
                b'{"value": NaN}',
                b"\xff{}",
                b"[" * 10000 + b"]" * 10000,
            ):
                request = self.write_request(directory, [("bad-report", raw, SCOPE)], [research([{"domain": "clonal_dynamics.model_output"}])])
                with self.subTest(raw=raw[:30]), self.assertRaises(ValueError):
                    compose_safety_evidence_ledger(request)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(directory, self.default_specs(("clonal",)), [research([{"domain": "clonal_dynamics.model_output"}])])
            with mock.patch.object(ledger_module, "MAX_REPORT_BYTES", 10):
                with self.assertRaisesRegex(ValueError, "1 to 10"):
                    compose_safety_evidence_ledger(request)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(directory, self.default_specs(("clonal", "spatial")), [research([{"domain": "clonal_dynamics.model_output"}])])
            with mock.patch.object(ledger_module, "MAX_AGGREGATE_REPORT_BYTES", 100):
                with self.assertRaisesRegex(ValueError, "aggregate report bytes exceed 100"):
                    compose_safety_evidence_ledger(request)

    def test_composer_never_invokes_simulators_or_calibrator(self):
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(directory, self.default_specs(), [research([{"domain": domain} for domain in ALL_DOMAINS])])
            with (
                mock.patch("baseevidence.clonal_dynamics.simulate_clonal_dynamics_input") as clonal,
                mock.patch("baseevidence.spatial_clonal_dynamics.simulate_spatial_clonal_dynamics_input") as spatial,
                mock.patch("baseevidence.epigenetic_dynamics.simulate_epigenetic_dynamics_input") as epigenetic,
                mock.patch("baseevidence.epigenetic_calibration.calibrate_epigenetic_dynamics_input") as calibration,
                mock.patch("baseevidence.pigmentation_dynamics.simulate_pigmentation_dynamics_input") as pigmentation,
            ):
                compose_safety_evidence_ledger(request)
            for function in (clonal, spatial, epigenetic, calibration, pigmentation):
                function.assert_not_called()

    def test_same_ids_across_models_are_not_composable(self):
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                self.default_specs(("clonal", "spatial")),
                [research([
                    {"domain": "clonal_dynamics.model_output", "locus_ids": ["synthetic-locus"]},
                    {"domain": "spatial_clonal_dynamics.model_output", "locus_ids": ["synthetic-locus"]},
                ])],
            )
            report = compose_safety_evidence_ledger(request)
            compatibility = report["compatibilities"][0]
            self.assertIn("clonal_fixed_population_vs_spatial_global_masses", compatibility["incompatibility_codes"])
            self.assertIn("regional_vs_global_vaf", compatibility["incompatibility_codes"])
            self.assertFalse(compatibility["numerical_pooling_authorized"])
            self.assertFalse(compatibility["parameter_transfer_authorized"])
            self.assertEqual(report["claims"][0]["status"], "blocked_synthetic")

    def test_compatibility_ids_are_unambiguous_and_unique_for_colon_ids(self):
        with tempfile.TemporaryDirectory() as directory:
            specs = [
                ("a", self.default_raw["clonal"], SCOPE),
                ("b:c", self.default_raw["spatial"], SCOPE),
                ("a:b", self.default_raw["epigenetic"], SCOPE),
                ("c", self.default_raw["pigmentation"], SCOPE),
            ]
            request = self.write_request(
                directory,
                specs,
                [research([{"domain": "clonal_dynamics.model_output"}])],
            )
            report = compose_safety_evidence_ledger(request)
            by_pair = {tuple(item["source_ids"]): item["compatibility_id"] for item in report["compatibilities"]}
            self.assertEqual(len(report["compatibilities"]), 6)
            self.assertEqual(len(by_pair), 6)
            self.assertEqual(len({item["compatibility_id"] for item in report["compatibilities"]}), 6)
            self.assertNotEqual(by_pair[("a", "b:c")], by_pair[("a:b", "c")])
            for compatibility_id in by_pair.values():
                self.assertRegex(compatibility_id, r"^compatibility:[0-9a-f]{64}$")

    def test_scope_mismatch_and_completely_missing_domain_are_distinct(self):
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("calibration-a", self.default_raw["calibration"], "other-scope")],
                [research([{"domain": "epigenetic_calibration.oncogenic_safety"}])],
            )
            report = compose_safety_evidence_ledger(request)
            coverage = report["coverage"][0]
            self.assertEqual(coverage["status"], "blocked_scope_mismatch")
            self.assertEqual(report["conflicts"][0]["kind"], "scope_mismatch")
            self.assertTrue(coverage["source_refs"])
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(directory, self.default_specs(("clonal",)), [research([{"domain": "epigenetic_calibration.oncogenic_safety"}])])
            coverage = compose_safety_evidence_ledger(request)["coverage"][0]
            self.assertEqual(coverage["status"], "blocked_missing")
            self.assertEqual(coverage["native_status"], "missing")
            self.assertEqual(coverage["source_refs"], [])

    def test_missing_unevaluable_insufficient_and_synthetic_native_evidence(self):
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(directory, self.default_specs(("calibration",)), [research([{"domain": "epigenetic_calibration.oncogenic_safety"}])])
            self.assertEqual(compose_safety_evidence_ledger(request)["coverage"][0]["status"], "blocked_missing")
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(directory, [("calibration-a", self.insufficient_calibration_raw, SCOPE)], [research([{"domain": "epigenetic_calibration.oncogenic_safety"}])])
            self.assertEqual(compose_safety_evidence_ledger(request)["coverage"][0]["status"], "blocked_insufficient")
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(directory, [("calibration-a", self.synthetic_gate_calibration_raw, SCOPE)], [research([{"domain": "epigenetic_calibration.oncogenic_safety"}])])
            self.assertEqual(compose_safety_evidence_ledger(request)["coverage"][0]["status"], "blocked_synthetic")
        unevaluable = copy.deepcopy(self.default_documents["pigmentation"])
        unevaluable["scenarios"][0]["regions"][0]["spatial_coverage"]["cell_fraction_status"] = "unevaluable"
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("pigmentation-a", encoded(unevaluable), SCOPE)],
                [research([{"domain": "pigmentation_dynamics.editing_spatial_coverage", "region_ids": ["SYNTHETIC-region"]}])],
            )
            coverage = compose_safety_evidence_ledger(request)["coverage"][0]
            self.assertEqual(coverage["status"], "blocked_unevaluable")
            self.assertIn("native_identifier_unevaluable", coverage["blocking_codes"])

    def test_measured_complete_pigmentation_per_id_statuses_fail_closed(self):
        cases = (
            ("not_assessed", "blocked_missing", "native_identifier_not_assessed"),
            ("synthetic_declared", "blocked_synthetic", "native_identifier_synthetic"),
            ("unevaluable", "blocked_unevaluable", "native_identifier_unevaluable"),
        )
        for native_status, expected_status, expected_code in cases:
            raw = self.complete_pigmentation_with_static_status(native_status)
            for id_kind in ("region_ids", "locus_ids"):
                with self.subTest(native_status=native_status, id_kind=id_kind), tempfile.TemporaryDirectory() as directory:
                    requirement = {
                        "domain": "pigmentation_dynamics.editing_spatial_coverage",
                        id_kind: ["synthetic-region" if id_kind == "region_ids" else "synthetic-locus"],
                    }
                    request = self.write_request(
                        directory,
                        [("pigmentation-a", raw, SCOPE)],
                        [research([requirement])],
                    )
                    report = compose_safety_evidence_ledger(request)
                    coverage = report["coverage"][0]
                    self.assertEqual(coverage["native_declarations"][0]["native_status"], "measured_complete_for_research_evidence")
                    self.assertTrue(coverage["native_declarations"][0]["native_gate_passed"])
                    self.assertEqual(coverage["status"], expected_status)
                    self.assertEqual(report["claims"][0]["status"], expected_status)
                    self.assertFalse(report["claims"][0]["claim_supported"])
                    self.assertIn(expected_code, coverage["blocking_codes"])
                    self.assertTrue(any(item["status"] == native_status for item in coverage["native_identifier_statuses"]))

        measured_raw = self.complete_pigmentation_with_static_status("measured_declared")
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("pigmentation-a", measured_raw, SCOPE)],
                [research([{
                    "domain": "pigmentation_dynamics.editing_spatial_coverage",
                    "region_ids": ["synthetic-region"],
                    "locus_ids": ["synthetic-locus"],
                }])],
            )
            report = compose_safety_evidence_ledger(request)
            self.assertEqual(report["coverage"][0]["status"], "satisfied_measured_complete")
            self.assertEqual(report["claims"][0]["status"], "eligible_for_scoped_human_review")

    def test_identical_measured_duplicate_exact_id_is_ambiguous(self):
        measured_raw = self.complete_pigmentation_with_static_status("measured_declared")
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [
                    ("pigmentation-measured-a", measured_raw, SCOPE),
                    ("pigmentation-measured-b", measured_raw, SCOPE),
                ],
                [research([{
                    "domain": "pigmentation_dynamics.editing_spatial_coverage",
                    "region_ids": ["synthetic-region"],
                }])],
            )
            report = compose_safety_evidence_ledger(request)
            coverage = report["coverage"][0]
            self.assertEqual(coverage["status"], "blocked_ambiguous")
            self.assertEqual(report["claims"][0]["status"], "blocked_ambiguous")
            self.assertFalse(report["claims"][0]["claim_supported"])
            self.assertEqual(report["conflicts"][0]["kind"], "ambiguous_duplicate_source_coverage")
            self.assertEqual(len(coverage["source_refs"]), 2)
            self.assertEqual(coverage["source_refs"][0]["sha256"], coverage["source_refs"][1]["sha256"])
            self.assertNotIn("unresolved_evidence_status_conflict", coverage["blocking_codes"])
            self.assertTrue(all(
                declaration["native_status"] == "measured_complete_for_research_evidence"
                for declaration in coverage["native_declarations"]
            ))

    def test_duplicate_mixed_pigmentation_id_occurrences_fail_closed(self):
        mixed_raw = self.mixed_complete_pigmentation_occurrences()
        requirement = {
            "domain": "pigmentation_dynamics.editing_spatial_coverage",
            "region_ids": ["synthetic-region"],
            "locus_ids": ["synthetic-locus"],
        }
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("pigmentation-mixed", mixed_raw, SCOPE)],
                [research([requirement])],
            )
            report = compose_safety_evidence_ledger(request)
            coverage = report["coverage"][0]
            self.assertEqual(coverage["status"], "blocked_synthetic")
            self.assertEqual(report["claims"][0]["status"], "blocked_synthetic")
            self.assertIn("native_identifier_synthetic", coverage["blocking_codes"])
            self.assertEqual(len(coverage["native_identifier_statuses"]), 4)
            self.assertEqual(report["conflicts"], [])

        measured_raw = self.complete_pigmentation_with_static_status("measured_declared")
        synthetic_raw = self.complete_pigmentation_with_static_status("synthetic_declared")
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [
                    ("pigmentation-measured", measured_raw, SCOPE),
                    ("pigmentation-synthetic", synthetic_raw, SCOPE),
                ],
                [research([{
                    "domain": "pigmentation_dynamics.editing_spatial_coverage",
                    "region_ids": ["synthetic-region"],
                }])],
            )
            report = compose_safety_evidence_ledger(request)
            self.assertEqual(report["coverage"][0]["status"], "blocked_synthetic")
            self.assertEqual(report["claims"][0]["status"], "blocked_synthetic")
            self.assertIn("native_identifier_synthetic", report["coverage"][0]["blocking_codes"])
            self.assertEqual(report["conflicts"][0]["kind"], "unresolved_evidence_status_conflict")

    def test_complete_measured_looking_oncogenic_is_review_only_never_safety(self):
        cases = (
            ("calibration-a", self.complete_calibration_raw, "epigenetic_calibration.oncogenic_safety"),
            ("pigmentation-a", self.complete_pigmentation_raw, "pigmentation_dynamics.oncogenic_outcomes"),
        )
        for source_id, raw, domain in cases:
            with self.subTest(source_id=source_id), tempfile.TemporaryDirectory() as directory:
                request = self.write_request(
                    directory,
                    [(source_id, raw, SCOPE)],
                    [research([{"domain": domain}]), biological([{"domain": domain}])],
                )
                report = compose_safety_evidence_ledger(request)
                claims = {claim["claim_kind"]: claim for claim in report["claims"]}
                self.assertEqual(claims["research_evidence_completeness"]["status"], "eligible_for_scoped_human_review")
                self.assertTrue(claims["research_evidence_completeness"]["claim_supported"])
                self.assertEqual(claims["research_evidence_completeness"]["scope_provenance"], "declared_unverified")
                self.assertFalse(claims["biological_or_clinical"]["claim_supported"])
                self.assertEqual(claims["biological_or_clinical"]["status"], "blocked_biological_or_clinical_nonclaim")
                self.assertFalse(report["readiness"]["oncogenic_safety_established"])
                self.assertFalse(report["readiness"]["clinical_ready"])
                self.assertIn("complete_oncogenic_evidence_not_oncogenic_safety", report["readiness"]["nonclaim_codes"])

    def test_positive_multisource_oncogenic_research_claim_is_review_only(self):
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [
                    ("calibration-a", self.complete_calibration_raw, SCOPE),
                    ("pigmentation-a", self.complete_pigmentation_raw, SCOPE),
                ],
                [
                    research([
                        {"domain": "epigenetic_calibration.oncogenic_safety"},
                        {"domain": "pigmentation_dynamics.oncogenic_outcomes"},
                    ]),
                    biological([
                        {"domain": "epigenetic_calibration.oncogenic_safety"},
                        {"domain": "pigmentation_dynamics.oncogenic_outcomes"},
                    ]),
                ],
            )
            report = compose_safety_evidence_ledger(request)
            self.assertTrue(all(item["status"] == "satisfied_measured_complete" for item in report["coverage"]))
            claims = {claim["claim_kind"]: claim for claim in report["claims"]}
            research_claim = claims["research_evidence_completeness"]
            self.assertEqual(research_claim["status"], "eligible_for_scoped_human_review")
            self.assertTrue(research_claim["claim_supported"])
            self.assertTrue(research_claim["incompatibility_ids"])
            self.assertEqual(len(report["compatibilities"]), 1)
            self.assertFalse(report["compatibilities"][0]["numerical_pooling_authorized"])
            self.assertEqual(claims["biological_or_clinical"]["status"], "blocked_biological_or_clinical_nonclaim")
            self.assertFalse(claims["biological_or_clinical"]["claim_supported"])
            self.assertFalse(report["readiness"]["oncogenic_safety_established"])
            self.assertFalse(report["readiness"]["clinical_ready"])

    def test_all_models_success_still_blocks_every_biological_claim(self):
        with tempfile.TemporaryDirectory() as directory:
            specs = [
                ("calibration-a", self.complete_calibration_raw, SCOPE),
                ("pigmentation-a", self.complete_pigmentation_raw, SCOPE),
            ]
            request = self.write_request(directory, specs, [biological([{"domain": domain} for domain in MEASURED_DOMAINS])])
            report = compose_safety_evidence_ledger(request)
            self.assertTrue(all(item["status"] == "satisfied_measured_complete" for item in report["coverage"]))
            claim = report["claims"][0]
            self.assertFalse(claim["claim_supported"])
            self.assertEqual(claim["status"], "blocked_biological_or_clinical_nonclaim")
            for key in (
                "confirmatory_biological_or_clinical_claim_allowed",
                "clinical_ready",
                "oncogenic_safety_established",
                "human_efficacy_established",
            ):
                self.assertFalse(report["readiness"][key])

    def test_complete_single_calibration_claim_can_only_reach_scoped_review(self):
        with tempfile.TemporaryDirectory() as directory:
            requirements = [{"domain": domain} for domain in MEASURED_DOMAINS[:5]]
            request = self.write_request(
                directory,
                [("calibration-a", self.complete_calibration_raw, SCOPE)],
                [research(requirements)],
            )
            report = compose_safety_evidence_ledger(request)
            self.assertTrue(all(item["status"] == "satisfied_measured_complete" for item in report["coverage"]))
            claim = report["claims"][0]
            self.assertEqual(claim["status"], "eligible_for_scoped_human_review")
            self.assertEqual(claim["human_review_authorization"], "eligible_for_scoped_human_review_only")
            self.assertFalse(claim["intervention_authorized"])

    def test_contradictory_and_identical_duplicate_sources_never_select_a_winner(self):
        with tempfile.TemporaryDirectory() as directory:
            specs = [
                ("calibration-complete", self.complete_calibration_raw, SCOPE),
                ("calibration-missing", self.default_raw["calibration"], SCOPE),
            ]
            request = self.write_request(directory, specs, [research([{"domain": "epigenetic_calibration.oncogenic_safety"}])])
            report = compose_safety_evidence_ledger(request)
            self.assertEqual(report["coverage"][0]["status"], "blocked_contradictory")
            conflict = report["conflicts"][0]
            self.assertEqual(conflict["kind"], "unresolved_evidence_status_conflict")
            self.assertEqual(len(conflict["source_refs"]), 2)
            self.assertEqual(len(conflict["native_declarations"]), 2)
            self.assertNotEqual(
                conflict["native_declarations"][0]["native_status"],
                conflict["native_declarations"][1]["native_status"],
            )
        with tempfile.TemporaryDirectory() as directory:
            specs = [
                ("calibration-one", self.complete_calibration_raw, SCOPE),
                ("calibration-two", self.complete_calibration_raw, SCOPE),
            ]
            request = self.write_request(directory, specs, [research([{"domain": "epigenetic_calibration.oncogenic_safety"}])])
            report = compose_safety_evidence_ledger(request)
            self.assertEqual(report["coverage"][0]["status"], "blocked_ambiguous")
            self.assertEqual(report["conflicts"][0]["kind"], "ambiguous_duplicate_source_coverage")
            self.assertEqual(report["claims"][0]["status"], "blocked_ambiguous")

    def test_requested_region_locus_and_axis_gaps_are_exact(self):
        pigmentation_region = self.default_documents["pigmentation"]["scenarios"][0]["regions"][0]["id"]
        pigmentation_locus = self.default_documents["pigmentation"]["scenarios"][0]["regions"][0]["static_edit_coverage"][0]["locus_id"]
        with tempfile.TemporaryDirectory() as directory:
            requirement = {
                "domain": "pigmentation_dynamics.editing_spatial_coverage",
                "region_ids": [pigmentation_region, "missing-region"],
                "locus_ids": [pigmentation_locus, "missing-locus"],
            }
            request = self.write_request(directory, self.default_specs(("pigmentation",)), [research([requirement])])
            coverage = compose_safety_evidence_ledger(request)["coverage"][0]
            self.assertEqual(coverage["missing_region_ids"], ["missing-region"])
            self.assertEqual(coverage["missing_locus_ids"], ["missing-locus"])
            self.assertEqual(coverage["missing_axis_ids"], [])
            self.assertEqual(coverage["gap_ids"], ["locus_id:missing-locus", "region_id:missing-region"])
            self.assertEqual(coverage["status"], "blocked_missing")

        complete_axis = self.complete_calibration_document["axes"][0]["axis_id"]
        with tempfile.TemporaryDirectory() as directory:
            requirements = [{
                "domain": "epigenetic_calibration.chromatin_longitudinal",
                "axis_ids": [complete_axis, "missing-axis"],
            }]
            request = self.write_request(directory, [("calibration-a", self.complete_calibration_raw, SCOPE)], [research(requirements)])
            coverage = compose_safety_evidence_ledger(request)["coverage"][0]
            self.assertEqual(coverage["missing_axis_ids"], ["missing-axis"])
            self.assertEqual(coverage["status"], "blocked_missing")
        with tempfile.TemporaryDirectory() as directory:
            requirements = [{"domain": "epigenetic_calibration.chromatin_longitudinal", "axis_ids": [complete_axis]}]
            request = self.write_request(directory, [("calibration-a", self.complete_calibration_raw, SCOPE)], [research(requirements)])
            self.assertEqual(compose_safety_evidence_ledger(request)["coverage"][0]["status"], "satisfied_measured_complete")

    def test_no_pooled_metrics_parameter_transfer_or_safety_score(self):
        with tempfile.TemporaryDirectory() as directory:
            specs = [
                ("calibration-a", self.complete_calibration_raw, SCOPE),
                ("epigenetic-a", self.default_raw["epigenetic"], SCOPE),
                ("pigmentation-a", self.complete_pigmentation_raw, SCOPE),
            ]
            claims = [research([
                {"domain": "epigenetic_calibration.post_withdrawal_durability"},
                {"domain": "epigenetic_dynamics.model_output"},
                {"domain": "pigmentation_dynamics.exposure_phenotype_measurement"},
            ])]
            request = self.write_request(directory, specs, claims)
            report = compose_safety_evidence_ledger(request)
            self.assertFalse(report["composition"]["numerical_metrics_pooled"])
            self.assertFalse(report["composition"]["parameters_transferred"])
            self.assertFalse(report["composition"]["biological_states_coupled"])
            self.assertFalse(report["composition"]["safety_or_readiness_score_computed"])
            codes = {code for item in report["compatibilities"] for code in item["incompatibility_codes"]}
            self.assertIn("effective_fitted_parameters_vs_simulator_parameters", codes)
            self.assertIn("distinct_withdrawal_semantics_not_comparable", codes)
            self.assertIn("measured_functional_durability_vs_cosmetic_pool_withdrawal", codes)
            self.assertNotIn("safety_score", report)
            self.assertNotIn("pooled_metrics", report)

    def test_required_cross_model_incompatibility_codes_are_retained(self):
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(directory, self.default_specs(), [research([{"domain": domain} for domain in ALL_DOMAINS])])
            report = compose_safety_evidence_ledger(request)
            codes = {code for item in report["compatibilities"] for code in item["incompatibility_codes"]}
            expected = {
                "clonal_fixed_population_vs_spatial_global_masses",
                "regional_vs_global_vaf",
                "bulk_af_vs_direct_cell_fractions",
                "surveillance_vs_assay_sensitivity_or_pigment_coverage",
                "effective_fitted_parameters_vs_simulator_parameters",
                "distinct_withdrawal_semantics_not_comparable",
                "pigment_pools_vs_appearance_or_function",
                "uv_input_vs_damage_or_cancer",
                "skin_vs_iris_transfer_not_authorized",
                "native_comparison_direction_difference",
            }
            self.assertTrue(expected <= codes)
            self.assertFalse(all(item["numerical_pooling_authorized"] for item in report["compatibilities"]))

    def test_request_schema_unique_ids_bounded_counts_and_no_arbitrary_requirement_keys(self):
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(directory, self.default_specs(("clonal",)), [research([{"domain": "clonal_dynamics.model_output"}])])
            document = json.loads(request.read_text())
            mutations = (
                lambda value: value.update(schema_id="wrong/1"),
                lambda value: value["claims"][0]["requirements"][0].update(expression="x > 0"),
                lambda value: value["claims"][0]["requirements"][0].update(domain="unknown.domain"),
                lambda value: value["claims"][0]["requirements"][0].update(locus_ids=["same", "same"]),
                lambda value: value["claims"][0].update(requirements=[]),
                lambda value: value["reports"].append(copy.deepcopy(value["reports"][0])),
            )
            for mutate in mutations:
                changed = copy.deepcopy(document)
                mutate(changed)
                request.write_bytes(encoded(changed))
                with self.subTest(mutate=mutate), self.assertRaises(ValueError):
                    compose_safety_evidence_ledger(request)

    def test_committed_example_is_visibly_synthetic_and_biological_claims_remain_blocked(self):
        request_document = json.loads((EXAMPLE_DIR / "request.json").read_text())
        self.assertIn("SYNTHETIC", request_document["ledger_id"])
        self.assertTrue(all("SYNTHETIC" in report["source_id"] for report in request_document["reports"]))
        report = compose_safety_evidence_ledger(EXAMPLE_DIR / "request.json")
        claims = {claim["claim_kind"]: claim for claim in report["claims"]}
        self.assertFalse(claims["research_evidence_completeness"]["claim_supported"])
        self.assertEqual(claims["research_evidence_completeness"]["status"], "blocked_synthetic")
        self.assertFalse(claims["biological_or_clinical"]["claim_supported"])
        self.assertFalse(report["readiness"]["human_efficacy_established"])
        self.assertFalse(report["readiness"]["clinical_ready"])
        self.assertFalse(report["readiness"]["confirmatory_biological_or_clinical_claim_allowed"])


    def test_empirical_adapter_recomputes_privately_without_public_entrypoints(self):
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("empirical-a", self.complete_empirical_raw, SCOPE)],
                [research([{"domain": domain} for domain in EMPIRICAL_DOMAINS]), biological([{"domain": domain} for domain in EMPIRICAL_DOMAINS])],
            )
            with (
                mock.patch("baseevidence.clonal_spatial_empirical.assess_clonal_spatial_empirical_input") as assessor,
                mock.patch("baseevidence.clonal_spatial_empirical._build_report", wraps=empirical_module._build_report) as private_builder,
                mock.patch("baseevidence.clonal_dynamics.simulate_clonal_dynamics_input") as clonal,
                mock.patch("baseevidence.spatial_clonal_dynamics.simulate_spatial_clonal_dynamics_input") as spatial,
                mock.patch("baseevidence.epigenetic_dynamics.simulate_epigenetic_dynamics_input") as epigenetic,
                mock.patch("baseevidence.pigmentation_dynamics.simulate_pigmentation_dynamics_input") as pigmentation,
            ):
                report = compose_safety_evidence_ledger(request)
            private_builder.assert_called_once()
            for function in (assessor, clonal, spatial, epigenetic, pigmentation):
                function.assert_not_called()
            source = report["sources"][0]
            self.assertEqual(source["schema_id"], "baseevidence-clonal-spatial-empirical/1")
            self.assertEqual({domain["domain"] for domain in source["native_domains"]}, set(EMPIRICAL_DOMAINS))
            self.assertIn("SYNTHETIC-unit-A", source["native_identifier_inventory"]["unit_ids"])
            self.assertIn("SYNTHETIC-clone-1", source["native_identifier_inventory"]["clone_ids"])
            self.assertIn("SYNTHETIC-locus-1", source["native_identifier_inventory"]["locus_ids"])
            self.assertEqual(source["native_identifier_inventory"]["required_region_ids"], ["SYNTHETIC-region-A", "SYNTHETIC-region-B"])
            self.assertFalse(report["composition"]["simulation_models_rerun"])
            self.assertFalse(report["composition"]["public_assessment_entrypoints_invoked"])
            self.assertTrue(report["composition"]["empirical_assessments_recomputed_for_native_validation"])
            self.assertNotIn("empirical_assessments_rerun", report["composition"])
            self.assertTrue(all(item["status"] == "satisfied_measured_complete" for item in report["coverage"]))
            claims = {claim["claim_kind"]: claim for claim in report["claims"]}
            self.assertEqual(claims["research_evidence_completeness"]["status"], "eligible_for_scoped_human_review")
            self.assertTrue(claims["research_evidence_completeness"]["claim_supported"])
            self.assertEqual(claims["biological_or_clinical"]["status"], "blocked_biological_or_clinical_nonclaim")
            self.assertFalse(claims["biological_or_clinical"]["claim_supported"])
            self.assertFalse(report["readiness"]["clinical_ready"])
            self.assertFalse(report["readiness"]["oncogenic_safety_established"])

    def test_empirical_native_forged_gates_counts_bounds_directness_and_readiness_fail_closed(self):
        domain = "clonal_spatial_empirical.clone_cell_counts"
        cases = []
        forged = copy.deepcopy(self.complete_empirical_document)
        forged["evidence_gates"][domain]["evidence_status"] = "synthetic_only"
        cases.append(("status", forged))
        forged = copy.deepcopy(self.complete_empirical_document)
        forged["evidence_gates"][domain]["gate_passed_for_research_evidence"] = False
        cases.append(("gate", forged))
        forged = copy.deepcopy(self.complete_empirical_document)
        forged["evidence_gates"][domain]["gate_passed_for_research_evidence"] = 1
        cases.append(("boolean lookalike", forged))
        forged = copy.deepcopy(self.complete_empirical_document)
        forged["clonal_spatial_empirical"]["unit_evidence"][0]["observations"][0]["sample_non_detection_upper_bound_cells"] = 114
        cases.append(("LOD bound", forged))
        forged = copy.deepcopy(self.complete_empirical_document)
        forged["evidence_ledger"]["clonal_spatial"]["independent_units"][0]["observations"][0]["regions"][0]["clone_cell_counts"][0]["count"] = 1
        cases.append(("clone count", forged))
        forged = copy.deepcopy(self.complete_empirical_document)
        forged["assay_registry"][0]["measurement_kind"] = "model_inference"
        cases.append(("directness", forged))
        forged = copy.deepcopy(self.complete_empirical_document)
        forged["oncogenic_outcome_summary"]["animal_accounting"]["enrolled"] = 99
        cases.append(("cohort summary", forged))
        forged = copy.deepcopy(self.complete_empirical_document)
        forged["readiness"]["clinical_ready"] = True
        cases.append(("readiness", forged))
        forged = copy.deepcopy(self.complete_empirical_document)
        forged["inference_boundaries"]["timepoints_are_independent_units"] = True
        cases.append(("timepoint independence", forged))
        for name, document in cases:
            with self.subTest(name=name), tempfile.TemporaryDirectory() as directory:
                request = self.write_request(directory, [("empirical-a", encode_clonal_spatial_empirical(document), SCOPE)], [research([{"domain": domain}])])
                with self.assertRaisesRegex(ValueError, "native identities|inconsistent|partition does not conserve"):
                    compose_safety_evidence_ledger(request)

    def test_empirical_scope_label_is_required_but_remains_unverified(self):
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("empirical-a", self.complete_empirical_raw, "different-scope")],
                [research([{"domain": "clonal_spatial_empirical.clone_cell_counts"}], scope="different-scope")],
            )
            with self.assertRaisesRegex(ValueError, "scope_id does not match"):
                compose_safety_evidence_ledger(request)

    def test_empirical_synthetic_insufficient_inferred_and_not_assessed_statuses(self):
        document = self.empirical_helpers["measured_document"]()
        for assay in document["assays"][:2]:
            assay["measurement_kind"] = "derived_measurement"
            assay["source_kind"] = "derived_empirical"
        inferred_raw = empirical_raw(document)
        document = self.empirical_helpers["measured_document"]()
        document["evidence_ledger"]["clonal_spatial"]["status"] = "insufficient"
        insufficient_raw = empirical_raw(document)
        document = self.empirical_helpers["measured_document"]()
        document["evidence_ledger"]["clonal_spatial"]["status"] = "not_assessed"
        document["evidence_ledger"]["clonal_spatial"]["independent_units"] = []
        missing_raw = empirical_raw(document)
        cases = (
            ("synthetic", self.synthetic_empirical_raw, "blocked_synthetic", "native_identifier_synthetic"),
            ("inferred", inferred_raw, "blocked_unevaluable", "native_identifier_inferred_only"),
            ("insufficient", insufficient_raw, "blocked_insufficient", "native_insufficient"),
            ("not assessed", missing_raw, "blocked_missing", "requested_identifier_gap"),
        )
        for name, raw, expected, code in cases:
            with self.subTest(name=name), tempfile.TemporaryDirectory() as directory:
                request = self.write_request(directory, [("empirical-a", raw, SCOPE)], [research([{"domain": "clonal_spatial_empirical.clone_cell_counts", "region_ids": ["SYNTHETIC-region-A"]}])])
                coverage = compose_safety_evidence_ledger(request)["coverage"][0]
                self.assertEqual(coverage["status"], expected)
                self.assertIn(code, coverage["blocking_codes"])
                if name == "not assessed":
                    self.assertEqual(coverage["native_declarations"][0]["native_status"], "not_assessed")

    def test_empirical_exact_region_gaps_survive_native_snapshot_and_coverage(self):
        document = self.empirical_helpers["measured_document"]()
        for unit in document["evidence_ledger"]["clonal_spatial"]["independent_units"]:
            unit["observations"][0]["regions"] = [region for region in unit["observations"][0]["regions"] if region["region_id"] != "SYNTHETIC-region-B"]
        raw = empirical_raw(document)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(directory, [("empirical-a", raw, SCOPE)], [research([{"domain": "clonal_spatial_empirical.clone_cell_counts", "region_ids": ["SYNTHETIC-region-B"]}])])
            report = compose_safety_evidence_ledger(request)
            coverage = report["coverage"][0]
            self.assertEqual(coverage["status"], "blocked_missing")
            self.assertEqual(coverage["missing_region_ids"], ["SYNTHETIC-region-B"])
            self.assertEqual(coverage["gap_ids"], ["region_id:SYNTHETIC-region-B"])
            native_domain = next(item for item in report["sources"][0]["native_domains"] if item["domain"] == "clonal_spatial_empirical.clone_cell_counts")
            gaps = native_domain["native_evidence_snapshot"]["gaps"]
            self.assertEqual({item["region_id"] for item in gaps if item["status"] == "missing_region"}, {"SYNTHETIC-region-B"})
            self.assertEqual({item["unit_id"] for item in gaps if item["status"] == "missing_region"}, {"SYNTHETIC-unit-A", "SYNTHETIC-unit-B"})

    def test_empirical_duplicate_complete_is_ambiguous_and_conflicting_is_not_a_winner(self):
        document = self.empirical_helpers["measured_document"]()
        document["evidence_ledger"]["clonal_spatial"]["status"] = "insufficient"
        insufficient_raw = empirical_raw(document)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("empirical-a", self.complete_empirical_raw, SCOPE), ("empirical-b", self.complete_empirical_raw, SCOPE)],
                [research([{"domain": "clonal_spatial_empirical.clone_cell_counts"}])],
            )
            report = compose_safety_evidence_ledger(request)
            self.assertEqual(report["coverage"][0]["status"], "blocked_ambiguous")
            self.assertEqual(report["conflicts"][0]["kind"], "ambiguous_duplicate_source_coverage")
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("empirical-complete", self.complete_empirical_raw, SCOPE), ("empirical-insufficient", insufficient_raw, SCOPE)],
                [research([{"domain": "clonal_spatial_empirical.clone_cell_counts"}])],
            )
            report = compose_safety_evidence_ledger(request)
            self.assertEqual(report["coverage"][0]["status"], "blocked_contradictory")
            self.assertEqual(report["conflicts"][0]["kind"], "unresolved_evidence_status_conflict")
            self.assertEqual(report["claims"][0]["status"], "blocked_contradictory")

    def test_committed_empirical_report_is_compact_synthetic_and_exactly_pinned(self):
        path = EXAMPLE_DIR / "clonal_spatial_empirical.json"
        self.assertTrue(path.is_file())
        raw = path.read_bytes()
        self.assertEqual(raw, self.committed_empirical_raw)
        request_document = json.loads((EXAMPLE_DIR / "request.json").read_text())
        entry = next(item for item in request_document["reports"] if item["path"] == "clonal_spatial_empirical.json")
        self.assertEqual(entry["bytes"], len(raw))
        self.assertEqual(entry["sha256"], hashlib.sha256(raw).hexdigest())
        self.assertTrue(any(requirement["domain"] in EMPIRICAL_DOMAINS for claim in request_document["claims"] for requirement in claim["requirements"]))
        report = json.loads(raw)
        self.assertEqual(report["dataset_provenance"]["record_kind"], "synthetic")
        self.assertFalse(report["research_completeness"]["gate_passed_for_research_evidence"])

    def test_chromatin_adapter_all_seven_domains_private_revalidation_and_exact_ids(self):
        feature_id = "TEST-H3K9me3"
        cell_type_id = "TEST-somatic-cell"
        perturbation_id = "TEST-perturbation-chromatin_state-treated"
        requirements = [{"domain": domain} for domain in CHROMATIN_DOMAINS]
        requirements[0].update(feature_ids=[feature_id], cell_type_ids=[cell_type_id], perturbation_ids=[perturbation_id])
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory, [("chromatin-a", self.complete_chromatin_raw, SCOPE)],
                [research(requirements), biological([{"domain": domain} for domain in CHROMATIN_DOMAINS])],
            )
            with (
                mock.patch("baseevidence.chromatin_multiomic_empirical.assess_chromatin_multiomic_empirical_input") as assessor,
                mock.patch("baseevidence.chromatin_multiomic_empirical._build_report", wraps=chromatin_module._build_report) as private_builder,
                mock.patch("baseevidence.clonal_dynamics.simulate_clonal_dynamics_input") as simulator,
                mock.patch("baseevidence.epigenetic_calibration.calibrate_epigenetic_dynamics_input") as calibrator,
            ):
                report = compose_safety_evidence_ledger(request)
            private_builder.assert_called_once()
            assessor.assert_not_called()
            simulator.assert_not_called()
            calibrator.assert_not_called()
            source = report["sources"][0]
            self.assertEqual(source["schema_id"], "baseevidence-chromatin-multiomic-empirical/1")
            self.assertEqual({item["domain"] for item in source["native_domains"]}, set(CHROMATIN_DOMAINS))
            inventory = source["native_identifier_inventory"]
            self.assertIn(feature_id, inventory["feature_ids"])
            self.assertIn(cell_type_id, inventory["cell_type_ids"])
            self.assertIn(perturbation_id, inventory["perturbation_ids"])
            self.assertEqual(inventory["axis_ids"], [])
            self.assertTrue(all(item["status"] == "satisfied_measured_complete" for item in report["coverage"]))
            claims = {claim["claim_kind"]: claim for claim in report["claims"]}
            self.assertEqual(claims["research_evidence_completeness"]["status"], "eligible_for_scoped_human_review")
            self.assertEqual(claims["biological_or_clinical"]["status"], "blocked_biological_or_clinical_nonclaim")
            self.assertFalse(report["composition"]["simulation_models_rerun"])
            self.assertFalse(report["composition"]["calibration_rerun"])
            self.assertFalse(report["composition"]["public_assessment_entrypoints_invoked"])
            self.assertTrue(report["composition"]["empirical_assessments_recomputed_for_native_validation"])
            self.assertFalse(report["composition"]["parameters_transferred"])
            self.assertFalse(report["composition"]["numerical_metrics_pooled"])

    def test_chromatin_native_report_forgery_is_recomputed_not_trusted(self):
        domain = CHROMATIN_DOMAINS[0]
        cases = []
        forged = copy.deepcopy(self.complete_chromatin_document)
        forged["evidence_gates"][domain]["gate_passed_for_research_evidence"] = False
        cases.append(("gate", forged))
        forged = copy.deepcopy(self.complete_chromatin_document)
        forged["evidence_gates"][domain]["gate_passed_for_research_evidence"] = 1
        cases.append(("boolean lookalike", forged))
        forged = copy.deepcopy(self.complete_chromatin_document)
        forged["evidence_gates"][domain]["evidence_status"] = "synthetic_only"
        cases.append(("status", forged))
        forged = copy.deepcopy(self.complete_chromatin_document)
        forged["domain_summaries"][domain]["independent_unit_count"] = 999
        cases.append(("unit count", forged))
        forged = copy.deepcopy(self.complete_chromatin_document)
        forged["readiness"]["clinical_ready"] = True
        cases.append(("readiness", forged))
        forged = copy.deepcopy(self.complete_chromatin_document)
        forged["observations"][0]["direct_empirical"] = False
        cases.append(("directness", forged))
        for name, document in cases:
            with self.subTest(name=name), tempfile.TemporaryDirectory() as directory:
                request = self.write_request(directory, [("chromatin-a", encode_chromatin_multiomic_empirical(document), SCOPE)], [research([{"domain": domain}])])
                with self.assertRaisesRegex(ValueError, "native identities|inconsistent"):
                    compose_safety_evidence_ledger(request)

    def test_chromatin_mixed_provenance_requested_feature_blocks_coverage(self):
        document = self.chromatin_helpers["measured_document"]()
        document["scope_id"] = SCOPE
        target = next(item for item in document["observations"] if item["feature_id"] == "TEST-H3K9me3")
        target["provenance"] = self.chromatin_helpers["provenance"]("synthetic")
        raw = encode_chromatin_multiomic_empirical(assess_chromatin_multiomic_empirical_input(document))
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory, [("chromatin-mixed", raw, SCOPE)],
                [research([{"domain": CHROMATIN_DOMAINS[0], "feature_ids": ["TEST-H3K9me3"]}])],
            )
            report = compose_safety_evidence_ledger(request)
            coverage = report["coverage"][0]
            self.assertEqual(coverage["status"], "blocked_synthetic")
            self.assertIn("native_identifier_synthetic", coverage["blocking_codes"])
            self.assertTrue(any(item["status"] == "synthetic_declared" for item in coverage["native_identifier_statuses"]))

    def test_chromatin_independent_unit_provenance_blocks_native_ledger(self):
        document = self.chromatin_helpers["measured_document"]()
        document["scope_id"] = SCOPE
        unit = next(item for item in document["independent_units"] if item["unit_id"] == "TEST-U-A")
        unit["provenance"] = self.chromatin_helpers["provenance"]("synthetic")
        raw = encode_chromatin_multiomic_empirical(assess_chromatin_multiomic_empirical_input(document))
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory, [("chromatin-unit-synthetic", raw, SCOPE)],
                [research([{
                    "domain": CHROMATIN_DOMAINS[0], "feature_ids": ["TEST-H3K9me3"],
                    "cell_type_ids": ["TEST-somatic-cell"], "perturbation_ids": ["TEST-perturbation-chromatin_state-treated"],
                }])],
            )
            report = compose_safety_evidence_ledger(request)
            coverage = report["coverage"][0]
            self.assertEqual(coverage["status"], "blocked_synthetic")
            self.assertIn("native_identifier_synthetic", coverage["blocking_codes"])
            self.assertTrue(any(item["id_kind"] == "cell_type_id" and item["status"] == "synthetic_declared" for item in coverage["native_identifier_statuses"]))
            native_domain = next(item for item in report["sources"][0]["native_domains"] if item["domain"] == CHROMATIN_DOMAINS[0])
            self.assertTrue(any(item["id_kind"] == "unit_id" and item["id"] == "TEST-U-A" and item["status"] == "synthetic_declared" for item in native_domain["native_identifier_statuses"]))
            self.assertIn("cannot launder unit provenance", json.dumps(native_domain["native_gate_snapshot"]["blocking_reasons"]))
            self.assertTrue(any(item["empirical_status"] == "synthetic_declared" for item in native_domain["native_evidence_snapshot"]["native_independent_unit_assessments"]))
            self.assertNotEqual(report["claims"][0]["status"], "eligible_for_scoped_human_review")

    def test_chromatin_ledger_nested_identifier_fuzz_fails_closed_without_output(self):
        for index, (field, value) in enumerate((("feature_id", []), ("assay_id", None), ("cell_type_id", []), ("domain", []))):
            document = copy.deepcopy(self.complete_chromatin_document)
            document["observations"][0][field] = value
            raw = encode_chromatin_multiomic_empirical(document)
            with self.subTest(field=field, value=value), tempfile.TemporaryDirectory() as directory:
                request = self.write_request(directory, [("chromatin-fuzz", raw, SCOPE)], [research([{"domain": CHROMATIN_DOMAINS[0]}])])
                with self.assertRaises(ValueError):
                    compose_safety_evidence_ledger(request)
                target = Path(directory) / "absent" / "ledger.json"
                with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught:
                    main(["compose-safety-evidence-ledger", "--request", str(request), "--out", str(target)])
                self.assertEqual(caught.exception.code, 2)
                self.assertEqual(stdout.getvalue(), "")
                self.assertNotIn("Traceback", stderr.getvalue())
                self.assertFalse(target.exists())

    def test_chromatin_pu_key_permutation_ledger_replays_exactly_with_valid_exclusion(self):
        document = self.chromatin_helpers["lexically_divergent_pu_document"]()
        document["scope_id"] = SCOPE
        variants = (
            document,
            self.chromatin_helpers["permute_object_keys"](document),
            self.chromatin_helpers["reverse_arrays"](self.chromatin_helpers["permute_object_keys"](document, reverse=True)),
        )
        native_raws = [
            encode_chromatin_multiomic_empirical(assess_chromatin_multiomic_empirical_input(variant))
            for variant in variants
        ]
        self.assertTrue(all(raw == native_raws[0] for raw in native_raws[1:]))
        ledger_raws = []
        for raw in native_raws:
            with tempfile.TemporaryDirectory() as directory:
                request = self.write_request(
                    directory, [("chromatin-valid-exclusion", raw, SCOPE)],
                    [
                        research([{"domain": CHROMATIN_DOMAINS[4]}]),
                        biological([{"domain": CHROMATIN_DOMAINS[4]}]),
                    ],
                )
                ledger_raws.append(encode_safety_evidence_ledger(compose_safety_evidence_ledger(request)))
        self.assertTrue(all(raw == ledger_raws[0] for raw in ledger_raws[1:]))
        report = json.loads(ledger_raws[0])
        claims = {claim["claim_kind"]: claim for claim in report["claims"]}
        self.assertEqual(claims["research_evidence_completeness"]["status"], "eligible_for_scoped_human_review")
        self.assertEqual(claims["biological_or_clinical"]["status"], "blocked_biological_or_clinical_nonclaim")
        self.assertTrue(all(value is False for value in report["sources"][0]["native_readiness"].values()))
        self.assertFalse(report["composition"]["simulation_models_rerun"])
        self.assertFalse(report["composition"]["calibration_rerun"])

    def test_chromatin_duplicate_and_contradictory_sources_never_select_winner(self):
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory, [("chromatin-a", self.complete_chromatin_raw, SCOPE), ("chromatin-b", self.complete_chromatin_raw, SCOPE)],
                [research([{"domain": CHROMATIN_DOMAINS[0]}])],
            )
            report = compose_safety_evidence_ledger(request)
            self.assertEqual(report["coverage"][0]["status"], "blocked_ambiguous")
            self.assertEqual(report["conflicts"][0]["kind"], "ambiguous_duplicate_source_coverage")
        document = self.chromatin_helpers["measured_document"]()
        document["scope_id"] = SCOPE
        document["observations"][0]["provenance"] = self.chromatin_helpers["provenance"]("synthetic")
        mixed_raw = encode_chromatin_multiomic_empirical(assess_chromatin_multiomic_empirical_input(document))
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory, [("chromatin-complete", self.complete_chromatin_raw, SCOPE), ("chromatin-mixed", mixed_raw, SCOPE)],
                [research([{"domain": CHROMATIN_DOMAINS[0]}])],
            )
            report = compose_safety_evidence_ledger(request)
            self.assertEqual(report["conflicts"][0]["kind"], "unresolved_evidence_status_conflict")
            self.assertNotEqual(report["coverage"][0]["status"], "satisfied_measured_complete")
            self.assertNotEqual(report["claims"][0]["status"], "eligible_for_scoped_human_review")

    def test_chromatin_exact_feature_cell_perturbation_gaps_and_axis_non_overload(self):
        with tempfile.TemporaryDirectory() as directory:
            requirement = {
                "domain": CHROMATIN_DOMAINS[0], "feature_ids": ["TEST-H3K9me3", "missing-feature"],
                "cell_type_ids": ["TEST-somatic-cell", "missing-cell"], "perturbation_ids": ["TEST-perturbation-chromatin_state-treated", "missing-perturbation"],
            }
            request = self.write_request(directory, [("chromatin-a", self.complete_chromatin_raw, SCOPE)], [research([requirement])])
            coverage = compose_safety_evidence_ledger(request)["coverage"][0]
            self.assertEqual(coverage["status"], "blocked_missing")
            self.assertEqual(coverage["missing_feature_ids"], ["missing-feature"])
            self.assertEqual(coverage["missing_cell_type_ids"], ["missing-cell"])
            self.assertEqual(coverage["missing_perturbation_ids"], ["missing-perturbation"])
            self.assertEqual(coverage["gap_ids"], ["cell_type_id:missing-cell", "feature_id:missing-feature", "perturbation_id:missing-perturbation"])
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory, [("chromatin-a", self.complete_chromatin_raw, SCOPE)],
                [research([{"domain": CHROMATIN_DOMAINS[2], "axis_ids": ["TEST-RNA"]}])],
            )
            coverage = compose_safety_evidence_ledger(request)["coverage"][0]
            self.assertEqual(coverage["missing_axis_ids"], ["TEST-RNA"])
            self.assertEqual(coverage["status"], "blocked_missing")

    def test_chromatin_request_resource_cap_and_cross_schema_noncomposition(self):
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory, [("chromatin-a", self.complete_chromatin_raw, SCOPE)],
                [research([{"domain": CHROMATIN_DOMAINS[0], "feature_ids": ["one", "two"]}])],
            )
            with mock.patch.object(ledger_module, "MAX_IDS_PER_KIND", 1), self.assertRaisesRegex(ValueError, "exceeds 1 entries"):
                compose_safety_evidence_ledger(request)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("chromatin-a", self.complete_chromatin_raw, SCOPE), ("clonal-a", self.default_raw["clonal"], SCOPE)],
                [research([{"domain": CHROMATIN_DOMAINS[0]}, {"domain": "clonal_dynamics.model_output"}])],
            )
            report = compose_safety_evidence_ledger(request)
            codes = set(report["compatibilities"][0]["incompatibility_codes"])
            self.assertIn("native_chromatin_assays_not_cross_assay_normalization", codes)
            self.assertIn("empirical_multiomic_linkage_not_state_coupling", codes)
            self.assertFalse(report["compatibilities"][0]["numerical_pooling_authorized"])
            self.assertFalse(report["compatibilities"][0]["parameter_transfer_authorized"])

    def test_committed_chromatin_ledger_cli_replay_no_clobber_and_nonclaims(self):
        request_path = EXAMPLE_DIR / "request_chromatin_multiomic.json"
        original_request = (EXAMPLE_DIR / "request.json").read_bytes()
        with tempfile.TemporaryDirectory() as directory:
            outputs = []
            for name in ("first.json", "second.json"):
                target = Path(directory) / name
                with redirect_stdout(io.StringIO()) as stdout:
                    result = main(["compose-safety-evidence-ledger", "--request", str(request_path), "--out", str(target)])
                self.assertEqual(result, 0)
                self.assertEqual(target.read_bytes(), stdout.getvalue().encode("utf-8"))
                outputs.append(target.read_bytes())
            self.assertEqual(outputs[0], outputs[1])
            self.assertEqual(hashlib.sha256(outputs[0]).hexdigest(), "69ed6d5f8eb50e6d0641c3f4f6d567fcb983a98d7eace7597c4796166f26b162")
            report = json.loads(outputs[0])
            claims = {claim["claim_kind"]: claim for claim in report["claims"]}
            self.assertEqual(claims["research_evidence_completeness"]["status"], "blocked_synthetic")
            self.assertEqual(claims["biological_or_clinical"]["status"], "blocked_biological_or_clinical_nonclaim")
            original = (Path(directory) / "first.json").read_bytes()
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                main(["compose-safety-evidence-ledger", "--request", str(request_path), "--out", str(Path(directory) / "first.json")])
            self.assertEqual((Path(directory) / "first.json").read_bytes(), original)
        self.assertEqual((EXAMPLE_DIR / "request.json").read_bytes(), original_request)

    def test_committed_chromatin_synthetic_report_is_compact_and_exactly_pinned(self):
        path = EXAMPLE_DIR / "chromatin_multiomic_empirical.json"
        self.assertTrue(path.is_file())
        raw = path.read_bytes()
        self.assertEqual(raw, self.committed_chromatin_raw)
        request_document = json.loads((EXAMPLE_DIR / "request_chromatin_multiomic.json").read_text())
        entry = request_document["reports"][0]
        self.assertEqual(entry["path"], "chromatin_multiomic_empirical.json")
        self.assertEqual(entry["bytes"], len(raw))
        self.assertEqual(entry["sha256"], hashlib.sha256(raw).hexdigest())
        self.assertEqual({item["domain"] for claim in request_document["claims"] for item in claim["requirements"]}, set(CHROMATIN_DOMAINS))
        report = json.loads(raw)
        self.assertEqual(report["dataset_provenance"]["record_kind"], "synthetic")
        self.assertFalse(report["research_completeness"]["gate_passed_for_research_evidence"])
        self.assertTrue(all(value is False for value in report["readiness"].values()))


class OrganismalFunctionLedgerChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        helpers = runpy.run_path(str(TEST_DIR / "test_organismal_function_empirical.py"))
        cls.organismal_helpers = helpers
        cls.complete_document = assess_organismal_function_empirical_input(
            {**helpers["measured_document"](), "scope_id": SCOPE}
        )
        cls.complete_raw = encode_organismal_function_empirical(cls.complete_document)
        cls.synthetic_document = json.loads((TEST_DIR.parent / "examples" / "organismal_function_empirical_demo.json").read_text())
        cls.synthetic_raw = encode_organismal_function_empirical(
            assess_organismal_function_empirical_input(cls.synthetic_document)
        )

    def write_request(self, directory, report_specs, claims, *, ledger_id="test-organismal-ledger"):
        root = Path(directory)
        reports = []
        for source_id, raw, scope in report_specs:
            filename = f"{source_id}.json"
            (root / filename).write_bytes(raw)
            reports.append({
                "source_id": source_id,
                "path": filename,
                "bytes": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest(),
                "scope_id": scope,
            })
        request = {
            "schema_id": INPUT_SCHEMA_ID,
            "ledger_id": ledger_id,
            "reports": reports,
            "claims": claims,
        }
        path = root / "request.json"
        path.write_bytes(encoded(request))
        return path

    def test_organismal_adapter_all_seven_domains_private_revalidation_and_exact_ids(self):
        neuro_requirement = {
            "domain": ORGANISMAL_DOMAINS[0],
            "endpoint_ids": ["TEST-ep-neuromuscular"],
            "unit_ids": ["TEST-U-T-A"],
            "assay_ids": ["TEST-assay-neuromuscular_function"],
        }
        requirements = [neuro_requirement] + [{"domain": domain} for domain in ORGANISMAL_DOMAINS[1:]]
        adverse_requirement = next(item for item in requirements if item["domain"] == ORGANISMAL_DOMAINS[5])
        adverse_requirement.update({
            "outcome_ids": [
                "TEST-outcome-mortality", "TEST-outcome-tumor", "TEST-outcome-organ-toxicity",
                "TEST-outcome-teratoma", "TEST-outcome-dysplasia", "TEST-outcome-metaplasia",
                "TEST-outcome-hyperplasia", "TEST-outcome-malignancy",
            ],
            "organ_ids": ["TEST-organ-liver", "TEST-organ-kidney"],
        })
        durability_requirement = next(item for item in requirements if item["domain"] == ORGANISMAL_DOMAINS[6])
        durability_requirement.update({"unit_ids": ["TEST-U-C-A"], "endpoint_ids": ["TEST-ep-neuromuscular"]})
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("organismal-a", self.complete_raw, SCOPE)],
                [research(requirements), biological([{"domain": domain} for domain in ORGANISMAL_DOMAINS])],
            )
            with (
                mock.patch("baseevidence.organismal_function_empirical.assess_organismal_function_empirical_input") as assessor,
                mock.patch("baseevidence.organismal_function_empirical._build_report", wraps=organismal_module._build_report) as private_builder,
                mock.patch("baseevidence.clonal_spatial_empirical.assess_clonal_spatial_empirical_input") as empirical_assessor,
                mock.patch("baseevidence.clonal_dynamics.simulate_clonal_dynamics_input") as clonal,
                mock.patch("baseevidence.chromatin_multiomic_empirical.assess_chromatin_multiomic_empirical_input") as chromatin,
            ):
                report = compose_safety_evidence_ledger(request)
            private_builder.assert_called_once()
            for function in (assessor, empirical_assessor, clonal, chromatin):
                function.assert_not_called()
            source = report["sources"][0]
            self.assertEqual(source["schema_id"], "baseevidence-organismal-function-empirical/1")
            self.assertEqual({item["domain"] for item in source["native_domains"]}, set(ORGANISMAL_DOMAINS))
            self.assertEqual(source["scope_provenance"], "declared_unverified")
            self.assertFalse(source["scope_authenticated"])
            inventory = source["native_identifier_inventory"]
            self.assertIn("TEST-ep-neuromuscular", inventory["endpoint_ids"])
            self.assertIn("TEST-outcome-mortality", inventory["outcome_ids"])
            self.assertIn("TEST-outcome-malignancy", inventory["outcome_ids"])
            self.assertIn("TEST-organ-liver", inventory["organ_ids"])
            self.assertIn("TEST-organ-hematopoietic", inventory["organ_ids"])
            self.assertIn("TEST-U-T-A", inventory["unit_ids"])
            self.assertIn("TEST-assay-neuromuscular_function", inventory["assay_ids"])
            self.assertEqual(source["native_intervention_metadata"]["intervention_class"], "non_delivery_non_reprogramming")
            self.assertTrue(all(item["status"] == "satisfied_measured_complete" for item in report["coverage"]))
            adverse_domain = next(item for item in source["native_domains"] if item["domain"] == ORGANISMAL_DOMAINS[5])
            adverse_summary = adverse_domain["native_evidence_snapshot"]["summary"]
            self.assertEqual(set(adverse_summary["pathology_organ_kinds"].values()), set(organismal_module.REQUIRED_PATHOLOGY_ORGAN_KINDS))
            self.assertEqual(adverse_summary["itt_accounting"]["enrolled_count"], 6)
            self.assertEqual(adverse_summary["itt_accounting"]["non_dosed_comparator_count"], 4)
            self.assertTrue(adverse_summary["global_totals_descriptive_only"])
            self.assertEqual(adverse_summary["cohort_stratification"]["stratum_count"], 1)
            self.assertTrue(adverse_summary["cohort_stratification"]["global_totals_are_descriptive_only"])
            self.assertEqual(
                adverse_summary["cohort_stratification"]["strata"][0]["itt_denominator"],
                {"allocated_rows": 6, "enrolled": 6, "known_terminal_dispositions": 6},
            )
            self.assertEqual(
                adverse_summary["cohort_stratification"]["strata"][0]["outcome_denominators"]["TEST-outcome-malignancy"],
                {"enrolled_denominator": 6, "known_denominator": 6, "unknown": 0, "missing": 0},
            )
            durability_domain = next(item for item in source["native_domains"] if item["domain"] == ORGANISMAL_DOMAINS[6])
            durability_summary = durability_domain["native_evidence_snapshot"]["summary"]
            self.assertEqual(durability_summary["schedule"]["required_assessments"][0]["time"], 20)
            self.assertEqual(set(durability_summary["control_applicability"]), {"mock_withdrawal", "vehicle", "delivery_vector", "young_reference"})
            claims = {claim["claim_kind"]: claim for claim in report["claims"]}
            self.assertEqual(claims["research_evidence_completeness"]["status"], "eligible_for_scoped_human_review")
            self.assertTrue(claims["research_evidence_completeness"]["claim_supported"])
            self.assertEqual(claims["biological_or_clinical"]["status"], "blocked_biological_or_clinical_nonclaim")
            self.assertFalse(claims["biological_or_clinical"]["claim_supported"])
            self.assertTrue(all(value is False for value in report["sources"][0]["native_readiness"].values()))
            self.assertFalse(report["composition"]["simulation_models_rerun"])
            self.assertFalse(report["composition"]["calibration_rerun"])
            self.assertFalse(report["composition"]["public_assessment_entrypoints_invoked"])
            self.assertTrue(report["composition"]["empirical_assessments_recomputed_for_native_validation"])
            self.assertFalse(report["composition"]["parameters_transferred"])
            self.assertFalse(report["composition"]["numerical_metrics_pooled"])
            self.assertIn("organismal_functional_endpoint_not_proxy_or_molecular_marker", report["readiness"]["nonclaim_codes"])
            self.assertIn("durability_requires_horizon_not_molecular_persistence_or_early_peak", report["readiness"]["nonclaim_codes"])
            self.assertTrue(any("Organismal-function empirical intake" in item for item in report["limitations"]))
            self.assertNotIn(str(Path(directory).resolve()), json.dumps(source))

    def test_organismal_exact_ids_gaps_and_requirement_kind_restrictions(self):
        with tempfile.TemporaryDirectory() as directory:
            requirements = [{
                "domain": ORGANISMAL_DOMAINS[0],
                "endpoint_ids": ["TEST-ep-neuromuscular", "missing-endpoint"],
                "unit_ids": ["TEST-U-T-A", "missing-unit"],
                "assay_ids": ["TEST-assay-neuromuscular_function", "missing-assay"],
            }]
            request = self.write_request(directory, [("organismal-a", self.complete_raw, SCOPE)], [research(requirements)])
            coverage = compose_safety_evidence_ledger(request)["coverage"][0]
            self.assertEqual(coverage["status"], "blocked_missing")
            self.assertEqual(coverage["missing_endpoint_ids"], ["missing-endpoint"])
            self.assertEqual(coverage["missing_unit_ids"], ["missing-unit"])
            self.assertEqual(coverage["missing_assay_ids"], ["missing-assay"])
            self.assertEqual(
                coverage["gap_ids"],
                ["assay_id:missing-assay", "endpoint_id:missing-endpoint", "unit_id:missing-unit"],
            )
            self.assertIn("requested_identifier_gap", coverage["blocking_codes"])
        with tempfile.TemporaryDirectory() as directory:
            requirements = [{
                "domain": ORGANISMAL_DOMAINS[5],
                "outcome_ids": ["TEST-outcome-mortality", "missing-outcome"],
                "organ_ids": ["TEST-organ-liver", "missing-organ"],
            }]
            request = self.write_request(directory, [("organismal-a", self.complete_raw, SCOPE)], [research(requirements)])
            coverage = compose_safety_evidence_ledger(request)["coverage"][0]
            self.assertEqual(coverage["status"], "blocked_missing")
            self.assertEqual(coverage["missing_outcome_ids"], ["missing-outcome"])
            self.assertEqual(coverage["missing_organ_ids"], ["missing-organ"])
            self.assertEqual(coverage["gap_ids"], ["organ_id:missing-organ", "outcome_id:missing-outcome"])
        with tempfile.TemporaryDirectory() as directory:
            requirements = [{
                "domain": ORGANISMAL_DOMAINS[6],
                "endpoint_ids": ["TEST-ep-neuromuscular"],
                "unit_ids": ["TEST-U-C-A"],
                "assay_ids": ["TEST-assay-neuromuscular_function"],
            }]
            request = self.write_request(directory, [("organismal-a", self.complete_raw, SCOPE)], [research(requirements)])
            self.assertEqual(compose_safety_evidence_ledger(request)["coverage"][0]["status"], "satisfied_measured_complete")
        for requirement in (
            {"domain": "clonal_dynamics.model_output", "endpoint_ids": ["TEST-ep-neuromuscular"]},
            {"domain": ORGANISMAL_DOMAINS[0], "feature_ids": ["TEST-feature"]},
            {"domain": "clonal_dynamics.model_output", "organ_ids": ["TEST-organ-liver"]},
        ):
            with tempfile.TemporaryDirectory() as directory:
                request = self.write_request(directory, [("organismal-a", self.complete_raw, SCOPE)], [research([requirement])])
                with self.subTest(requirement=requirement), self.assertRaises(ValueError):
                    compose_safety_evidence_ledger(request)
        with tempfile.TemporaryDirectory() as directory:
            requirement = {"domain": ORGANISMAL_DOMAINS[0], "endpoint_ids": ["TEST-ep-neuromuscular", "TEST-ep-neuromuscular"]}
            request = self.write_request(directory, [("organismal-a", self.complete_raw, SCOPE)], [research([requirement])])
            with self.assertRaises(ValueError):
                compose_safety_evidence_ledger(request)

    def test_organismal_native_forgery_scope_status_and_pin_handling(self):
        for mutation in (
            lambda doc: doc["evidence_gates"][ORGANISMAL_DOMAINS[0]].update(gate_passed_for_research_evidence=False),
            lambda doc: doc["evidence_gates"][ORGANISMAL_DOMAINS[0]].update(evidence_status="synthetic_only"),
            lambda doc: doc["domain_summaries"][ORGANISMAL_DOMAINS[0]].update(independent_unit_count=999),
            lambda doc: doc["readiness"].update(clinical_ready=True),
            lambda doc: doc["observations"][0].update(direct_empirical=False),
            lambda doc: doc["evidence_ledger"]["adverse_outcomes"]["units"][0].update(terminal_disposition="excluded"),
        ):
            document = copy.deepcopy(self.complete_document)
            mutation(document)
            raw = encode_organismal_function_empirical(document)
            with tempfile.TemporaryDirectory() as directory:
                request = self.write_request(directory, [("organismal-forged", raw, SCOPE)], [research([{"domain": ORGANISMAL_DOMAINS[0]}])])
                with self.subTest(mutation=mutation), self.assertRaisesRegex(ValueError, "native identities|inconsistent"):
                    compose_safety_evidence_ledger(request)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("organismal-a", self.complete_raw, "different-scope")],
                [research([{"domain": ORGANISMAL_DOMAINS[0]}], scope="different-scope")],
            )
            with self.assertRaisesRegex(ValueError, "scope_id does not match"):
                compose_safety_evidence_ledger(request)
        with tempfile.TemporaryDirectory() as directory:
            raw = self.complete_raw + b"\n"
            request = self.write_request(directory, [("organismal-pin", raw, SCOPE)], [research([{"domain": ORGANISMAL_DOMAINS[0]}])])
            request_document = json.loads(request.read_text())
            request_document["reports"][0]["bytes"] = len(self.complete_raw)
            request_document["reports"][0]["sha256"] = hashlib.sha256(self.complete_raw).hexdigest()
            request.write_bytes(encoded(request_document))
            with self.assertRaises(ValueError):
                compose_safety_evidence_ledger(request)
        document = {**self.organismal_helpers["measured_document"](), "scope_id": SCOPE}
        target = next(item for item in document["observations"] if item["domain"] == ORGANISMAL_DOMAINS[0])
        target["provenance"] = self.organismal_helpers["provenance"]("synthetic")
        synthetic_raw = encode_organismal_function_empirical(assess_organismal_function_empirical_input(document))
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("organismal-mixed", synthetic_raw, SCOPE)],
                [research([{"domain": ORGANISMAL_DOMAINS[0], "endpoint_ids": ["TEST-ep-neuromuscular"]}])],
            )
            report = compose_safety_evidence_ledger(request)
            coverage = report["coverage"][0]
            self.assertEqual(coverage["status"], "blocked_synthetic")
            self.assertIn("native_identifier_synthetic", coverage["blocking_codes"])
            self.assertNotEqual(report["claims"][0]["status"], "eligible_for_scoped_human_review")
        document = {**self.organismal_helpers["measured_document"](), "scope_id": SCOPE}
        document["evidence_ledger"]["neuromuscular_function"]["status"] = "insufficient"
        insufficient_raw = encode_organismal_function_empirical(assess_organismal_function_empirical_input(document))
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("organismal-complete", self.complete_raw, SCOPE), ("organismal-insufficient", insufficient_raw, SCOPE)],
                [research([{"domain": ORGANISMAL_DOMAINS[0]}])],
            )
            report = compose_safety_evidence_ledger(request)
            self.assertEqual(report["conflicts"][0]["kind"], "unresolved_evidence_status_conflict")
            self.assertEqual(report["coverage"][0]["status"], "blocked_contradictory")
            self.assertEqual(report["claims"][0]["status"], "blocked_contradictory")
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("organismal-a", self.complete_raw, SCOPE), ("organismal-b", self.complete_raw, SCOPE)],
                [research([{"domain": ORGANISMAL_DOMAINS[0]}])],
            )
            report = compose_safety_evidence_ledger(request)
            self.assertEqual(report["coverage"][0]["status"], "blocked_ambiguous")
            self.assertEqual(report["conflicts"][0]["kind"], "ambiguous_duplicate_source_coverage")

    def test_organismal_request_resource_cap_cross_schema_and_cli_fuzz(self):
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("organismal-a", self.complete_raw, SCOPE)],
                [research([{"domain": ORGANISMAL_DOMAINS[0], "endpoint_ids": ["one", "two"]}])],
            )
            with mock.patch.object(ledger_module, "MAX_IDS_PER_KIND", 1), self.assertRaisesRegex(ValueError, "exceeds 1 entries"):
                compose_safety_evidence_ledger(request)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("organismal-a", self.complete_raw, SCOPE), ("clonal-a", (EXAMPLE_DIR / "clonal.json").read_bytes(), SCOPE)],
                [research([{"domain": ORGANISMAL_DOMAINS[0]}, {"domain": "clonal_dynamics.model_output"}])],
            )
            report = compose_safety_evidence_ledger(request)
            codes = set(report["compatibilities"][0]["incompatibility_codes"])
            self.assertIn("organismal_functional_endpoints_not_surrogates_or_cross_model_outputs", codes)
            self.assertIn("declared_effect_threshold_not_clinical_efficacy", codes)
            self.assertFalse(report["compatibilities"][0]["numerical_pooling_authorized"])
            self.assertFalse(report["compatibilities"][0]["parameter_transfer_authorized"])
            self.assertEqual(len({item["compatibility_id"] for item in report["compatibilities"]}), len(report["compatibilities"]))
        forged = copy.deepcopy(self.complete_document)
        forged["observations"][0]["endpoint_id"] = []
        raw = encode_organismal_function_empirical(forged)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(directory, [("organismal-fuzz", raw, SCOPE)], [research([{"domain": ORGANISMAL_DOMAINS[0]}])])
            with self.assertRaises(ValueError):
                compose_safety_evidence_ledger(request)
            target = Path(directory) / "absent" / "ledger.json"
            with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught:
                main(["compose-safety-evidence-ledger", "--request", str(request), "--out", str(target)])
            self.assertEqual(caught.exception.code, 2)
            self.assertEqual(stdout.getvalue(), "")
            self.assertNotIn("Traceback", stderr.getvalue())
            self.assertFalse(target.exists())

    def test_organismal_review_findings_fail_closed_through_ledger(self):
        helpers = self.organismal_helpers

        def raw_for(document):
            document = copy.deepcopy(document)
            document["scope_id"] = SCOPE
            return encode_organismal_function_empirical(assess_organismal_function_empirical_input(document))

        proxy_document = helpers["measured_document"]()
        proxy_endpoint = next(item for item in proxy_document["endpoints"] if item["domain"] == ORGANISMAL_DOMAINS[0])
        proxy_endpoint["role"] = "muscle_mass"
        paired_report = helpers["paired_document"]("terminal")
        terminal_document = helpers["measured_document"]()
        terminal_row = next(
            item for item in terminal_document["evidence_ledger"]["neuromuscular_function"]["units"]
            if item["unit_id"] == "TEST-U-T-A" and item["arm_id"] == "TEST-arm-treated"
        )
        terminal_row["attrited"] = True
        mortality_document = helpers["measured_document"]()
        mortality_row = mortality_document["evidence_ledger"]["adverse_outcomes"]["units"][0]
        mortality_row.update(surviving=False, early_death=True, excluded=False, terminal_disposition="early_death")
        cases = (
            ("proxy-durability", proxy_document, {"domain": ORGANISMAL_DOMAINS[6], "endpoint_ids": ["TEST-ep-neuromuscular"]}),
            ("paired-adverse", paired_report, {"domain": ORGANISMAL_DOMAINS[5]}),
            ("terminal-nonbaseline", terminal_document, {"domain": ORGANISMAL_DOMAINS[0]}),
            ("mortality-contradiction", mortality_document, {"domain": ORGANISMAL_DOMAINS[5]}),
        )
        for name, document, requirement in cases:
            with self.subTest(case=name), tempfile.TemporaryDirectory() as directory:
                raw = raw_for(document)
                request = self.write_request(directory, [(f"organismal-{name}", raw, SCOPE)], [research([requirement])])
                report = compose_safety_evidence_ledger(request)
                coverage = report["coverage"][0]
                self.assertEqual(coverage["status"], "blocked_insufficient")
                self.assertIn("native_insufficient", coverage["blocking_codes"])
                self.assertEqual(report["claims"][0]["status"], "blocked_insufficient")
                self.assertFalse(report["claims"][0]["claim_supported"])

    def test_organismal_review_findings_6_to_9_fail_closed_through_ledger(self):
        helpers = self.organismal_helpers

        def raw_for(document):
            document = copy.deepcopy(document)
            document["scope_id"] = SCOPE
            return encode_organismal_function_empirical(assess_organismal_function_empirical_input(document))

        hazard_only = helpers["measured_document"]()
        comparator = next(item for item in hazard_only["arms"] if item["arm_id"] == "TEST-arm-comparator")
        comparator.update(comparator_kind="hazard_control", control_class="positive_hazard_reference")
        missing_organ = helpers["measured_document"]()
        organ = next(item for item in missing_organ["pathology_organs"] if item["organ_kind"] == "kidney")
        missing_organ["pathology_organs"] = [
            item for item in missing_organ["pathology_organs"] if item["organ_kind"] != "kidney"
        ]
        for row in missing_organ["evidence_ledger"]["adverse_outcomes"]["units"]:
            row["pathology"]["organ_assessments"] = [
                item for item in row["pathology"]["organ_assessments"] if item["organ_id"] != organ["organ_id"]
            ]
        horizon_mismatch = helpers["measured_document"]()
        horizon_mismatch["evidence_ledger"]["neuromuscular_function"]["follow_up_duration_time_units"] = 16
        unknown_metadata = helpers["measured_document"]()
        next(item for item in unknown_metadata["independent_units"] if item["unit_id"] == "TEST-U-T-A")["sex"] = "unknown"
        margin_insufficient = helpers["measured_document"]()
        margin_insufficient["intervention_metadata"]["post_induction_follow_up"]["minimum_time_units"] = 11
        missing_control_arm = helpers["measured_document"]()
        missing_control_arm["evidence_ledger"]["post_withdrawal_durability"]["control_applicability"]["vehicle"]["applicable"] = True
        cases = (
            ("hazard-only-comparator", hazard_only, {"domain": ORGANISMAL_DOMAINS[6]}, "blocked_insufficient"),
            ("missing-pathology-organ-kind", missing_organ, {"domain": ORGANISMAL_DOMAINS[5], "organ_ids": ["TEST-organ-liver"]}, "blocked_insufficient"),
            ("horizon-followup-mismatch", horizon_mismatch, {"domain": ORGANISMAL_DOMAINS[0]}, "blocked_insufficient"),
            ("unknown-cohort-metadata", unknown_metadata, {"domain": ORGANISMAL_DOMAINS[0]}, "blocked_insufficient"),
            ("intervention-margin-insufficient", margin_insufficient, {"domain": ORGANISMAL_DOMAINS[0]}, "blocked_insufficient"),
            ("durability-control-missing-arm", missing_control_arm, {"domain": ORGANISMAL_DOMAINS[6]}, "blocked_insufficient"),
        )
        for name, document, requirement, expected_status in cases:
            with self.subTest(case=name), tempfile.TemporaryDirectory() as directory:
                raw = raw_for(document)
                request = self.write_request(directory, [(f"organismal-{name}", raw, SCOPE)], [research([requirement])])
                report = compose_safety_evidence_ledger(request)
                coverage = report["coverage"][0]
                self.assertEqual(coverage["status"], expected_status)
                self.assertIn("native_insufficient", coverage["blocking_codes"])
                self.assertEqual(report["claims"][0]["status"], expected_status)
                self.assertFalse(report["claims"][0]["claim_supported"])

    def test_organismal_closure_review_matched_strata_class_controls_and_optional_outcomes(self):
        helpers = self.organismal_helpers

        def raw_for(document):
            document = copy.deepcopy(document)
            document["scope_id"] = SCOPE
            return encode_organismal_function_empirical(assess_organismal_function_empirical_input(document))

        strata_cases = (
            (
                "sex-mismatch",
                ORGANISMAL_DOMAINS[0],
                lambda doc: next(u for u in doc["independent_units"] if u["unit_id"] == "TEST-U-C-A").update(sex="male"),
            ),
            (
                "strain-mismatch",
                ORGANISMAL_DOMAINS[6],
                lambda doc: next(u for u in doc["independent_units"] if u["unit_id"] == "TEST-U-C-A").update(strain_id="TEST-strain-2"),
            ),
            (
                "model-mismatch",
                ORGANISMAL_DOMAINS[5],
                lambda doc: next(u for u in doc["independent_units"] if u["unit_id"] == "TEST-U-C-A").update(model_class="progeroid"),
            ),
            (
                "age-mismatch",
                ORGANISMAL_DOMAINS[6],
                lambda doc: next(u for u in doc["independent_units"] if u["unit_id"] == "TEST-U-C-A").update(
                    model_class="progeroid", age_cohort_class="progeroid_aged"
                ),
            ),
            (
                "missing-comparator-stratum",
                ORGANISMAL_DOMAINS[5],
                lambda doc: next(u for u in doc["independent_units"] if u["unit_id"] == "TEST-U-T-A").update(sex="male"),
            ),
        )
        for name, domain, mutate in strata_cases:
            document = helpers["measured_document"]()
            mutate(document)
            with self.subTest(case=name), tempfile.TemporaryDirectory() as directory:
                request = self.write_request(
                    directory,
                    [(f"organismal-{name}", raw_for(document), SCOPE)],
                    [research([{"domain": domain}])],
                )
                report = compose_safety_evidence_ledger(request)
                coverage = report["coverage"][0]
                self.assertEqual(coverage["status"], "blocked_insufficient")
                self.assertIn("native_insufficient", coverage["blocking_codes"])
                self.assertEqual(report["claims"][0]["status"], "blocked_insufficient")
                self.assertFalse(report["claims"][0]["claim_supported"])

        with tempfile.TemporaryDirectory() as directory:
            raw = raw_for(helpers["matched_two_stratum_document"]())
            request = self.write_request(
                directory,
                [("organismal-matched-strata", raw, SCOPE)],
                [research([{"domain": ORGANISMAL_DOMAINS[5], "outcome_ids": ["TEST-outcome-malignancy"]}])],
            )
            report = compose_safety_evidence_ledger(request)
            self.assertEqual(report["coverage"][0]["status"], "satisfied_measured_complete")
            self.assertEqual(report["claims"][0]["status"], "eligible_for_scoped_human_review")

        intervention_cases = (
            (
                "genetic-false-flags",
                ORGANISMAL_DOMAINS[6],
                lambda doc: doc["intervention_metadata"].update(intervention_class="genetic_reprogramming"),
            ),
            (
                "pharmacological-all-controls-false",
                ORGANISMAL_DOMAINS[0],
                lambda doc: doc["intervention_metadata"].update(intervention_class="pharmacological"),
            ),
            (
                "cell-delivery-vector-contradiction",
                ORGANISMAL_DOMAINS[6],
                lambda doc: doc["intervention_metadata"].update(
                    intervention_class="cell_delivery", delivery_vector_used=True
                ),
            ),
            (
                "induction-outside-exposure",
                ORGANISMAL_DOMAINS[0],
                lambda doc: doc["intervention_metadata"]["induction_window"].update(start_time_units=9, end_time_units=14),
            ),
        )
        for name, domain, mutate in intervention_cases:
            document = helpers["measured_document"]()
            mutate(document)
            with self.subTest(case=name), tempfile.TemporaryDirectory() as directory:
                request = self.write_request(
                    directory,
                    [(f"organismal-{name}", raw_for(document), SCOPE)],
                    [research([{"domain": domain}])],
                )
                report = compose_safety_evidence_ledger(request)
                coverage = report["coverage"][0]
                self.assertEqual(coverage["status"], "blocked_insufficient")
                self.assertIn("native_insufficient", coverage["blocking_codes"])
                self.assertFalse(report["claims"][0]["claim_supported"])

        optional_tumor = helpers["measured_document"]()
        optional_tumor["evidence_ledger"]["adverse_outcomes"]["required_outcome_ids"] = [
            outcome_id for outcome_id in optional_tumor["evidence_ledger"]["adverse_outcomes"]["required_outcome_ids"]
            if outcome_id != "TEST-outcome-tumor"
        ]
        optional_raw = raw_for(optional_tumor)
        reordered_raw = raw_for(helpers["recursive_reorder"](optional_tumor))
        self.assertEqual(optional_raw, reordered_raw)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("organismal-optional-tumor", optional_raw, SCOPE)],
                [research([{"domain": ORGANISMAL_DOMAINS[5], "outcome_ids": ["TEST-outcome-tumor"]}])],
            )
            report = compose_safety_evidence_ledger(request)
            coverage = report["coverage"][0]
            self.assertEqual(coverage["status"], "satisfied_measured_complete")
            self.assertEqual(coverage["missing_outcome_ids"], [])
            self.assertEqual(report["claims"][0]["status"], "eligible_for_scoped_human_review")
            source = report["sources"][0]
            self.assertIn("TEST-outcome-tumor", source["native_identifier_inventory"]["outcome_ids"])
            adverse_domain = next(
                item for item in source["native_domains"] if item["domain"] == ORGANISMAL_DOMAINS[5]
            )
            tumor_statuses = [
                item for item in adverse_domain["native_identifier_statuses"]
                if item["id_kind"] == "outcome_id" and item["id"] == "TEST-outcome-tumor"
            ]
            self.assertEqual({item["status"] for item in tumor_statuses}, {"measured_declared"})
            reconciliation = adverse_domain["native_evidence_snapshot"]["native_outcome_reconciliation"]
            tumor_reconciliation = next(item for item in reconciliation if item["outcome_id"] == "TEST-outcome-tumor")
            self.assertEqual(tumor_reconciliation["applicable_nonexcluded_rows"], 6)
            self.assertEqual(tumor_reconciliation["measured_absent"], 6)
            self.assertEqual(tumor_reconciliation["measured_present"], 0)
            self.assertEqual(tumor_reconciliation["unknown"], 0)
            self.assertEqual(tumor_reconciliation["missing"], 0)
            self.assertEqual(len(tumor_reconciliation["strata"]), 1)
            self.assertEqual(tumor_reconciliation["strata"][0]["applicable_nonexcluded_rows"], 6)
            original_report = encode_safety_evidence_ledger(report)
            reordered_request = helpers["recursive_reorder"](json.loads(request.read_text()))
            reordered_request_path = Path(directory) / "reordered-request.json"
            reordered_request_path.write_bytes(encoded(reordered_request))
            self.assertEqual(
                encode_safety_evidence_ledger(compose_safety_evidence_ledger(reordered_request_path)),
                original_report,
            )
            optional_output = Path(directory) / "optional-ledger.json"
            with redirect_stdout(io.StringIO()) as stdout:
                self.assertEqual(
                    main(["compose-safety-evidence-ledger", "--request", str(request), "--out", str(optional_output)]),
                    0,
                )
            self.assertEqual(optional_output.read_bytes(), original_report)
            self.assertEqual(stdout.getvalue().encode("utf-8"), original_report)
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                main(["compose-safety-evidence-ledger", "--request", str(request), "--out", str(optional_output)])
            self.assertEqual(optional_output.read_bytes(), original_report)

        omitted_tumor = copy.deepcopy(optional_tumor)
        omitted_row = omitted_tumor["evidence_ledger"]["adverse_outcomes"]["units"][0]
        omitted_row["outcomes"] = [
            item for item in omitted_row["outcomes"] if item["outcome_id"] != "TEST-outcome-tumor"
        ]
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("organismal-omitted-tumor", raw_for(omitted_tumor), SCOPE)],
                [research([{"domain": ORGANISMAL_DOMAINS[5], "outcome_ids": ["TEST-outcome-tumor"]}])],
            )
            report = compose_safety_evidence_ledger(request)
            coverage = report["coverage"][0]
            self.assertEqual(coverage["status"], "blocked_missing")
            self.assertIn("native_identifier_not_assessed", coverage["blocking_codes"])
            self.assertFalse(report["claims"][0]["claim_supported"])
            source = report["sources"][0]
            adverse_domain = next(item for item in source["native_domains"] if item["domain"] == ORGANISMAL_DOMAINS[5])
            tumor_reconciliation = next(
                item for item in adverse_domain["native_evidence_snapshot"]["native_outcome_reconciliation"]
                if item["outcome_id"] == "TEST-outcome-tumor"
            )
            self.assertEqual(tumor_reconciliation["applicable_nonexcluded_rows"], 6)
            self.assertEqual(tumor_reconciliation["measured_absent"], 5)
            self.assertEqual(tumor_reconciliation["missing"], 1)
            self.assertEqual(tumor_reconciliation["unknown"], 0)
            self.assertEqual(tumor_reconciliation["measured_present"], 0)
            omitted_statuses = {
                item["status"] for item in adverse_domain["native_identifier_statuses"]
                if item["id_kind"] == "outcome_id" and item["id"] == "TEST-outcome-tumor"
            }
            self.assertEqual(omitted_statuses, {"measured_declared", "missing"})
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("organismal-absent-outcome", optional_raw, SCOPE)],
                [research([{"domain": ORGANISMAL_DOMAINS[5], "outcome_ids": ["TEST-outcome-absent"]}])],
            )
            coverage = compose_safety_evidence_ledger(request)["coverage"][0]
            self.assertEqual(coverage["status"], "blocked_missing")
            self.assertEqual(coverage["missing_outcome_ids"], ["TEST-outcome-absent"])

        unknown_tumor = helpers["measured_document"]()
        unknown_tumor["evidence_ledger"]["adverse_outcomes"]["required_outcome_ids"] = [
            outcome_id for outcome_id in unknown_tumor["evidence_ledger"]["adverse_outcomes"]["required_outcome_ids"]
            if outcome_id != "TEST-outcome-tumor"
        ]
        row = unknown_tumor["evidence_ledger"]["adverse_outcomes"]["units"][0]
        next(item for item in row["outcomes"] if item["outcome_id"] == "TEST-outcome-tumor")["present"] = None
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("organismal-unknown-tumor", raw_for(unknown_tumor), SCOPE)],
                [research([{"domain": ORGANISMAL_DOMAINS[5], "outcome_ids": ["TEST-outcome-tumor"]}])],
            )
            report = compose_safety_evidence_ledger(request)
            coverage = report["coverage"][0]
            self.assertEqual(coverage["status"], "blocked_insufficient")
            self.assertIn("native_identifier_insufficient", coverage["blocking_codes"])
            self.assertFalse(report["claims"][0]["claim_supported"])

        unmeasured_tumor = helpers["measured_document"]()
        unmeasured_tumor["evidence_ledger"]["adverse_outcomes"]["required_outcome_ids"] = [
            outcome_id for outcome_id in unmeasured_tumor["evidence_ledger"]["adverse_outcomes"]["required_outcome_ids"]
            if outcome_id != "TEST-outcome-tumor"
        ]
        for adverse_row in unmeasured_tumor["evidence_ledger"]["adverse_outcomes"]["units"]:
            adverse_row["outcomes"] = [
                item for item in adverse_row["outcomes"] if item["outcome_id"] != "TEST-outcome-tumor"
            ]
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("organismal-unmeasured-tumor", raw_for(unmeasured_tumor), SCOPE)],
                [research([{"domain": ORGANISMAL_DOMAINS[5], "outcome_ids": ["TEST-outcome-tumor"]}])],
            )
            report = compose_safety_evidence_ledger(request)
            coverage = report["coverage"][0]
            self.assertEqual(coverage["status"], "blocked_missing")
            self.assertEqual(coverage["missing_outcome_ids"], [])
            source = report["sources"][0]
            adverse_domain = next(item for item in source["native_domains"] if item["domain"] == ORGANISMAL_DOMAINS[5])
            tumor_reconciliation = next(
                item for item in adverse_domain["native_evidence_snapshot"]["native_outcome_reconciliation"]
                if item["outcome_id"] == "TEST-outcome-tumor"
            )
            self.assertEqual(tumor_reconciliation["applicable_nonexcluded_rows"], 6)
            self.assertEqual(tumor_reconciliation["missing"], 6)
            self.assertEqual(tumor_reconciliation["measured_absent"], 0)

    def test_organismal_closure_per_stratum_completers_fail_closed_through_ledger(self):
        helpers = self.organismal_helpers

        def raw_for(document):
            document = copy.deepcopy(document)
            document["scope_id"] = SCOPE
            return encode_organismal_function_empirical(assess_organismal_function_empirical_input(document))

        with tempfile.TemporaryDirectory() as directory:
            raw = raw_for(helpers["matched_two_stratum_document"]())
            request = self.write_request(
                directory,
                [("organismal-matched-completers", raw, SCOPE)],
                [research([{"domain": domain} for domain in (ORGANISMAL_DOMAINS[0], ORGANISMAL_DOMAINS[6], ORGANISMAL_DOMAINS[5])])],
            )
            report = compose_safety_evidence_ledger(request)
            self.assertTrue(all(item["status"] == "satisfied_measured_complete" for item in report["coverage"]))
            self.assertEqual(report["claims"][0]["status"], "eligible_for_scoped_human_review")
        for name, attrited_units in (
            ("zero-male-completers", ["TEST-U-T-C", "TEST-U-T-D", "TEST-U-C-C", "TEST-U-C-D"]),
            ("one-male-completer", ["TEST-U-T-D", "TEST-U-C-D"]),
        ):
            document = helpers["attrite_units"](helpers["matched_two_stratum_document"](), attrited_units)
            with self.subTest(case=name), tempfile.TemporaryDirectory() as directory:
                request = self.write_request(
                    directory,
                    [(f"organismal-{name}", raw_for(document), SCOPE)],
                    [research([{"domain": domain} for domain in (ORGANISMAL_DOMAINS[0], ORGANISMAL_DOMAINS[6], ORGANISMAL_DOMAINS[5])])],
                )
                report = compose_safety_evidence_ledger(request)
                coverages = {item["requirement"]["domain"]: item for item in report["coverage"]}
                self.assertEqual(coverages[ORGANISMAL_DOMAINS[0]]["status"], "blocked_insufficient")
                self.assertEqual(coverages[ORGANISMAL_DOMAINS[6]]["status"], "blocked_insufficient")
                self.assertEqual(coverages[ORGANISMAL_DOMAINS[5]]["status"], "satisfied_measured_complete")
                self.assertEqual(report["claims"][0]["status"], "blocked_insufficient")
                self.assertFalse(report["claims"][0]["claim_supported"])
                source = report["sources"][0]
                neuro_domain = next(item for item in source["native_domains"] if item["domain"] == ORGANISMAL_DOMAINS[0])
                durability_domain = next(item for item in source["native_domains"] if item["domain"] == ORGANISMAL_DOMAINS[6])
                male_neuro = next(
                    item for item in neuro_domain["native_evidence_snapshot"]["summary"]["cohort_stratification"]["strata"]
                    if item["sex"] == "male"
                )
                male_durability = next(
                    item for item in durability_domain["native_evidence_snapshot"]["summary"]["cohort_stratification"]["strata"]
                    if item["sex"] == "male"
                )
                expected = 0 if name == "zero-male-completers" else 1
                for arm in male_neuro["arm_denominators"]:
                    if arm["arm_id"] in ("TEST-arm-treated", "TEST-arm-comparator"):
                        self.assertEqual(arm["final_completer_denominator"], expected)
                for arm in male_durability["arm_denominators"]:
                    if arm["arm_id"] in ("TEST-arm-treated", "TEST-arm-comparator"):
                        self.assertEqual(arm["final_completer_denominator"], expected)

    def test_committed_organismal_ledger_example_replay_no_clobber_and_prior_preservation(self):
        request_path = EXAMPLE_DIR / "request_organismal_function.json"
        native_path = EXAMPLE_DIR / "organismal_function_empirical.json"
        request_document = json.loads(request_path.read_text())
        self.assertIn("SYNTHETIC", request_document["ledger_id"])
        self.assertEqual(request_document["reports"][0]["path"], "organismal_function_empirical.json")
        native_raw = native_path.read_bytes()
        self.assertEqual(request_document["reports"][0]["bytes"], len(native_raw))
        self.assertEqual(request_document["reports"][0]["sha256"], hashlib.sha256(native_raw).hexdigest())
        self.assertEqual(hashlib.sha256(native_raw).hexdigest(), "619adaec0c36aa7063137aabc29d814be0073af075c13ea3420dd1770e572184")
        self.assertEqual(hashlib.sha256(request_path.read_bytes()).hexdigest(), "538f84287c4cbe1bf4310aed0cb9c57b749ad4f11e557106c1727a644c0670f9")
        self.assertEqual(native_raw, self.synthetic_raw)
        self.assertEqual(
            {item["domain"] for claim in request_document["claims"] for item in claim["requirements"]},
            set(ORGANISMAL_DOMAINS),
        )
        original_request = (EXAMPLE_DIR / "request.json").read_bytes()
        original_chromatin_request = (EXAMPLE_DIR / "request_chromatin_multiomic.json").read_bytes()
        prior_sources = sorted(EXAMPLE_DIR.glob("*.json"))
        prior_hashes = {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in prior_sources}
        with tempfile.TemporaryDirectory() as directory:
            outputs = []
            for name in ("first.json", "second.json"):
                target = Path(directory) / name
                with redirect_stdout(io.StringIO()) as stdout:
                    result = main(["compose-safety-evidence-ledger", "--request", str(request_path), "--out", str(target)])
                self.assertEqual(result, 0)
                self.assertEqual(target.read_bytes(), stdout.getvalue().encode("utf-8"))
                outputs.append(target.read_bytes())
            self.assertEqual(outputs[0], outputs[1])
            self.assertEqual(hashlib.sha256(outputs[0]).hexdigest(), "418cc80b58e6a38a8cc6b5feec22b995b8eaae2d9e83e7d7c76f21c23c00c71c")
            report = json.loads(outputs[0])
            claims = {claim["claim_kind"]: claim for claim in report["claims"]}
            self.assertEqual(claims["research_evidence_completeness"]["status"], "blocked_synthetic")
            self.assertFalse(claims["research_evidence_completeness"]["claim_supported"])
            self.assertEqual(claims["biological_or_clinical"]["status"], "blocked_biological_or_clinical_nonclaim")
            self.assertFalse(report["readiness"]["clinical_ready"])
            self.assertTrue(report["composition"]["empirical_assessments_recomputed_for_native_validation"])
            self.assertFalse(report["composition"]["public_assessment_entrypoints_invoked"])
            self.assertEqual(report["sources"][0]["dataset_provenance"]["record_kind"], "synthetic")
            original = (Path(directory) / "first.json").read_bytes()
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                main(["compose-safety-evidence-ledger", "--request", str(request_path), "--out", str(Path(directory) / "first.json")])
            self.assertEqual((Path(directory) / "first.json").read_bytes(), original)
        self.assertEqual((EXAMPLE_DIR / "request.json").read_bytes(), original_request)
        self.assertEqual((EXAMPLE_DIR / "request_chromatin_multiomic.json").read_bytes(), original_chromatin_request)
        for request_name in ("request.json", "request_chromatin_multiomic.json", "request_organismal_function.json"):
            existing = json.loads((EXAMPLE_DIR / request_name).read_text())
            for entry in existing["reports"]:
                raw = (EXAMPLE_DIR / entry["path"]).read_bytes()
                self.assertEqual(entry["bytes"], len(raw))
                self.assertEqual(entry["sha256"], hashlib.sha256(raw).hexdigest())
        prior_jsons = sorted(EXAMPLE_DIR.glob("*.json"))
        self.assertEqual(prior_hashes["request.json"], hashlib.sha256(original_request).hexdigest())
        for path in prior_jsons:
            if path.name in ("request_organismal_function.json", "organismal_function_empirical.json"):
                self.assertTrue(path.is_file())
            else:
                self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), prior_hashes[path.name])
        existing_request = compose_safety_evidence_ledger(EXAMPLE_DIR / "request.json")
        self.assertEqual(
            hashlib.sha256(encode_safety_evidence_ledger(existing_request)).hexdigest(),
            "ee91631f935e47c2722877b3bdfe7467bc09ecea72c13449d78aa2d02de358ac",
        )
        existing_chromatin = compose_safety_evidence_ledger(EXAMPLE_DIR / "request_chromatin_multiomic.json")
        self.assertEqual(
            hashlib.sha256(encode_safety_evidence_ledger(existing_chromatin)).hexdigest(),
            "69ed6d5f8eb50e6d0641c3f4f6d567fcb983a98d7eace7597c4796166f26b162",
        )


if __name__ == "__main__":
    unittest.main()
