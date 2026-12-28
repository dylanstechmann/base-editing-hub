import copy
import hashlib
import importlib
import io
import json
import os
import subprocess
import sys
import tempfile
import tracemalloc
import unittest
from contextlib import redirect_stderr, redirect_stdout
from decimal import Decimal
from pathlib import Path
from unittest import mock

from baseevidence import chromatin_multiomic_empirical as chromatin_module
from baseevidence import clonal_spatial_empirical as empirical_module
from baseevidence import cross_model_safety_ledger as ledger_module
from baseevidence import immune_pathology_empirical as immune_module
from baseevidence import longevity_aging_empirical as longevity_module
from baseevidence import organismal_exposure_empirical as exposure_module
from baseevidence import organismal_function_empirical as organismal_module
from baseevidence import pigmentation_empirical as pigmentation_empirical_module
from baseevidence import plant_regeneration_generational_empirical as plant_module
from baseevidence import reproductive_developmental_empirical as reproductive_module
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
from baseevidence.immune_pathology_empirical import EMPIRICAL_DOMAINS as IMMUNE_DOMAINS
from baseevidence.immune_pathology_empirical import (
    assess_immune_pathology_empirical_input,
    encode_immune_pathology_empirical,
)
from baseevidence.ledger import request as ledger_request_module
from baseevidence.longevity_aging_empirical import EMPIRICAL_DOMAINS as LONGEVITY_DOMAINS
from baseevidence.longevity_aging_empirical import (
    assess_longevity_aging_empirical_input,
    encode_longevity_aging_empirical,
)
from baseevidence.organismal_exposure_empirical import EMPIRICAL_DOMAINS as EXPOSURE_DOMAINS
from baseevidence.organismal_exposure_empirical import (
    assess_organismal_exposure_empirical_input,
    encode_organismal_exposure_empirical,
)
from baseevidence.organismal_function_empirical import EMPIRICAL_DOMAINS as ORGANISMAL_DOMAINS
from baseevidence.organismal_function_empirical import (
    assess_organismal_function_empirical_input,
    encode_organismal_function_empirical,
)
from baseevidence.pigmentation_dynamics import encode_pigmentation_dynamics, simulate_pigmentation_dynamics_input
from baseevidence.pigmentation_empirical import EMPIRICAL_DOMAINS as PIGMENTATION_EMPIRICAL_DOMAINS
from baseevidence.pigmentation_empirical import (
    assess_pigmentation_evidence_input,
    encode_pigmentation_evidence,
)
from baseevidence.plant_regeneration_generational_empirical import EMPIRICAL_DOMAINS as PLANT_DOMAINS
from baseevidence.plant_regeneration_generational_empirical import (
    assess_plant_regeneration_generational_empirical_input,
    encode_plant_regeneration_generational_empirical,
)
from baseevidence.reproductive_developmental_empirical import EMPIRICAL_DOMAINS as REPRODUCTIVE_DOMAINS
from baseevidence.reproductive_developmental_empirical import (
    assess_reproductive_developmental_empirical_input,
    encode_reproductive_developmental_empirical,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
EXAMPLE_DIR = REPO_ROOT / "examples" / "cross_model_safety_ledger"
TEST_DIR = Path(__file__).resolve().parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))


def _load_test_vars(module_name: str) -> dict:
    mod = sys.modules.get(module_name) or importlib.import_module(f"tests.{module_name}")
    return vars(mod)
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

        calibration_helpers = _load_test_vars("test_epigenetic_calibration")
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

        pigmentation_helpers = _load_test_vars("test_pigmentation_dynamics")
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

        empirical_helpers = _load_test_vars("test_clonal_spatial_empirical")
        cls.empirical_helpers = empirical_helpers
        cls.complete_empirical_document = assess_clonal_spatial_empirical_input(
            {**empirical_helpers["measured_document"](), "scope_id": SCOPE}
        )
        cls.complete_empirical_raw = encode_clonal_spatial_empirical(cls.complete_empirical_document)
        cls.synthetic_empirical_raw = empirical_raw(empirical_helpers["synthetic_document"]())
        cls.committed_empirical_raw = encode_clonal_spatial_empirical(
            assess_clonal_spatial_empirical_input(empirical_helpers["synthetic_document"]())
        )
        chromatin_helpers = _load_test_vars("test_chromatin_multiomic_empirical")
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
                with self.assertRaisesRegex(ValueError, "cannot be resolved safely inside request directory"):
                    compose_safety_evidence_ledger(request)
            oracle_errors = []
            for host_path in ("/etc/passwd", "/nonexistent_xyz"):
                document["reports"][0]["path"] = host_path
                request.write_bytes(encoded(document))
                with self.assertRaises(ValueError) as caught:
                    compose_safety_evidence_ledger(request)
                oracle_errors.append(str(caught.exception))
            self.assertEqual(oracle_errors[0], oracle_errors[1])
            self.assertIn("cannot be resolved safely inside request directory", oracle_errors[0])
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
            real_os_open = os.open
            swapped = False

            def swapping_os_open(path, flags, mode=0o777, *, dir_fd=None):
                nonlocal swapped
                if path == "clonal-a.json" and dir_fd is not None and not swapped:
                    swapped = True
                    target = root / "clonal-a.json"
                    target.unlink()
                    target.symlink_to(outside_report)
                if dir_fd is not None:
                    return real_os_open(path, flags, mode, dir_fd=dir_fd)
                return real_os_open(path, flags, mode)

            with (
                mock.patch.object(ledger_request_module, "_supports_dir_fd_open", return_value=True),
                mock.patch.object(ledger_request_module.os, "open", side_effect=swapping_os_open),
            ):
                with self.assertRaisesRegex(ValueError, "cannot be resolved safely inside request directory"):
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
                mock.patch("baseevidence.clonal_spatial_empirical._validate_emitted_report", wraps=empirical_module._validate_emitted_report) as private_validator,
                mock.patch("baseevidence.clonal_spatial_empirical._build_report", wraps=empirical_module._build_report) as private_builder,
                mock.patch("baseevidence.clonal_dynamics.simulate_clonal_dynamics_input") as clonal,
                mock.patch("baseevidence.spatial_clonal_dynamics.simulate_spatial_clonal_dynamics_input") as spatial,
                mock.patch("baseevidence.epigenetic_dynamics.simulate_epigenetic_dynamics_input") as epigenetic,
                mock.patch("baseevidence.pigmentation_dynamics.simulate_pigmentation_dynamics_input") as pigmentation,
            ):
                report = compose_safety_evidence_ledger(request)
            private_validator.assert_called_once()
            private_builder.assert_not_called()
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
                mock.patch("baseevidence.chromatin_multiomic_empirical._validate_emitted_report", wraps=chromatin_module._validate_emitted_report) as private_validator,
                mock.patch("baseevidence.chromatin_multiomic_empirical._build_report", wraps=chromatin_module._build_report) as private_builder,
                mock.patch("baseevidence.clonal_dynamics.simulate_clonal_dynamics_input") as simulator,
                mock.patch("baseevidence.epigenetic_calibration.calibrate_epigenetic_dynamics_input") as calibrator,
            ):
                report = compose_safety_evidence_ledger(request)
            private_validator.assert_called_once()
            private_builder.assert_not_called()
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


    def test_report_raw_scanner_malformed_labels_and_deep_accounting(self):
        plant_schema = ledger_module.PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_SCHEMA.encode("ascii")
        label = "TEST-NON-COMBINATION-REPORT"
        malformed = (
            b'{"schema_id":"' + plant_schema + b'","x":tru}',
            b'{"schema_id":"' + plant_schema + b'","x":[1,2,]}',
            b'{"schema_id":"' + plant_schema + b'","x":}',
            b'{"schema_id":"' + plant_schema + b'","x":1,}',
            b'{"schema_id":"' + plant_schema + b'","x":1} trailing',
            b'{"x":?}',
            b'[1,2,]',
        )
        for raw in malformed:
            with self.subTest(raw=raw):
                with self.assertRaises(ValueError) as caught:
                    ledger_module._parse_report_json(raw, label)
                message = str(caught.exception)
                self.assertIn(label, message)
                self.assertNotIn("combination-interaction", message)
        with self.assertRaises(ValueError) as caught:
            ledger_module._report_raw_json_stats(b'{"x":?}', label)
        self.assertIn("must be valid strict JSON", str(caught.exception))
        self.assertIn(label, str(caught.exception))
        self.assertNotIn("combination-interaction", str(caught.exception))

        schema_text = ledger_module.COMBINATION_INTERACTION_EMPIRICAL_SCHEMA
        nested = 256
        raw = (
            b'{"schema_id":"' + schema_text.encode("ascii") + b'","padding":'
            + b"[" * nested + b'"hello"' + b"]" * nested + b"}"
        )
        with (
            mock.patch.object(ledger_module, "MAX_JSON_NESTING", nested + 10),
            mock.patch.object(ledger_module, "MAX_COMBINATION_JSON_NESTING", nested + 10),
            mock.patch.object(ledger_module, "MAX_GENOMIC_JSON_NESTING", nested + 10),
        ):
            stats = ledger_module._report_raw_json_stats(raw, "TEST-DEEP-ACCOUNTING")
        expected_string_bytes = sum(
            len(part.encode("utf-8")) for part in (schema_text, "padding", "schema_id", "hello")
        )
        self.assertEqual(
            stats,
            (nested + 3, nested + 2, expected_string_bytes, schema_text),
        )
        late_raw = (
            b'{"padding":' + b"[" * nested + b'"hello"' + b"]" * nested
            + b',"schema_id":"' + schema_text.encode("ascii") + b'"}'
        )
        with (
            mock.patch.object(ledger_module, "MAX_JSON_NESTING", nested + 10),
            mock.patch.object(ledger_module, "MAX_COMBINATION_JSON_NESTING", nested + 10),
            mock.patch.object(ledger_module, "MAX_GENOMIC_JSON_NESTING", nested + 10),
        ):
            self.assertEqual(
                ledger_module._report_raw_json_stats(late_raw, "TEST-DEEP-LATE"),
                (nested + 3, nested + 2, expected_string_bytes, schema_text),
            )

    def test_report_raw_scanner_global_nesting_cap_bounds_deep_inputs(self):
        limit = ledger_module.MAX_JSON_NESTING
        valid = b"[" * (limit - 1) + b"0" + b"]" * (limit - 1)
        self.assertEqual(
            ledger_module._report_raw_json_stats(valid, "TEST-NESTING-BOUNDARY"),
            (limit, limit, 0, None),
        )
        invalid = b"[" * limit + b"0" + b"]" * limit
        with self.assertRaisesRegex(
            ValueError, f"TEST-NESTING-BOUNDARY raw JSON nesting exceeds {limit}",
        ):
            ledger_module._report_raw_json_stats(invalid, "TEST-NESTING-BOUNDARY")

        deep_root = b"[" * 200_000 + b"]" * 200_000
        tracemalloc.start()
        try:
            with self.assertRaisesRegex(
                ValueError, f"TEST-DEEP-ROOT raw JSON nesting exceeds {limit}",
            ):
                ledger_module._report_raw_json_stats(deep_root, "TEST-DEEP-ROOT")
            _current, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        self.assertLess(peak, 8 * 1024 * 1024)

        schema = ledger_module.GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA.encode("ascii")
        deep_padding = (
            b'{"padding":' + b"[" * 200_000 + b"0" + b"]" * 200_000
            + b',"schema_id":"' + schema + b'"}'
        )
        tracemalloc.start()
        try:
            with self.assertRaisesRegex(
                ValueError, f"TEST-DEEP-PADDING raw JSON nesting exceeds {limit}",
            ):
                ledger_module._report_raw_json_stats(deep_padding, "TEST-DEEP-PADDING")
            _current, peak = tracemalloc.get_traced_memory()
        finally:
            tracemalloc.stop()
        self.assertLess(peak, 8 * 1024 * 1024)

    def test_bounded_error_messages_for_large_untrusted_schema_numbers_and_keys(self):
        huge_schema = "x" * 100_000
        raw = b'{"schema_id":"' + huge_schema.encode("ascii") + b'"}'
        with mock.patch.object(
            ledger_module, "_parse_json", side_effect=AssertionError("generic parser invoked"),
        ), mock.patch.object(
            ledger_module, "_loads_strict_json", side_effect=AssertionError("tree materialized"),
        ):
            with self.assertRaises(ValueError) as raised:
                ledger_module._parse_report_json(raw, "TEST-BOUNDED-SCHEMA")
        message = str(raised.exception)
        self.assertLess(len(message), 1000)
        self.assertIn("unsupported report schema_id", message)
        self.assertNotIn(huge_schema, message)
        with self.assertRaises(ValueError) as raised:
            ledger_module._adapt_source(
                "TEST-BOUNDED-SOURCE", {"schema_id": huge_schema}, {}, "test-scope",
            )
        self.assertLess(len(str(raised.exception)), 1000)
        self.assertIn("unsupported report schema_id", str(raised.exception))
        huge_number = "9" * 100_000
        with self.assertRaises(ValueError) as raised:
            ledger_module._finite_float(huge_number)
        self.assertLess(len(str(raised.exception)), 1000)
        self.assertIn("non-finite JSON number", str(raised.exception))
        long_keys = {f"key-{index:05d}-" + "k" * 1000: True for index in range(2000)}
        with self.assertRaises(ValueError) as raised:
            ledger_module._keys(long_keys, required=set(), name="TEST-BOUNDED-KEYS")
        message = str(raised.exception)
        self.assertLess(len(message), 1000)
        self.assertIn("unknown field(s)", message)
        self.assertIn("more omitted", message)
        missing_keys = {f"missing-{index:05d}-" + "m" * 1000 for index in range(2000)}
        with self.assertRaises(ValueError) as raised:
            ledger_module._keys({}, required=missing_keys, name="TEST-BOUNDED-MISSING")
        message = str(raised.exception)
        self.assertLess(len(message), 1000)
        self.assertIn("missing required field(s)", message)
        self.assertIn("more omitted", message)
        duplicate_key = "duplicate-" + "d" * 100_000
        with self.assertRaises(ValueError) as raised:
            ledger_module._unique_object([(duplicate_key, 1), (duplicate_key, 2)])
        message = str(raised.exception)
        self.assertLess(len(message), 1000)
        self.assertIn("duplicate JSON object key", message)
        self.assertNotIn(duplicate_key, message)

    def test_bounded_utf8_truncation_for_small_maxima_and_multibyte_text(self):
        samples = (
            "", "a", "abcdefghij", "x" * 100, "é" * 40, "😀" * 40, "e\u0301" * 40,
            "mix-é-😀-" * 30, "\ud800" * 12,
        )
        for maximum in range(0, 48):
            for sample in samples:
                with self.subTest(maximum=maximum, sample=sample[:8]):
                    result = ledger_module._truncate_utf8(sample, maximum)
                    self.assertLessEqual(len(result.encode("utf-8")), maximum)
        useful = ledger_module._truncate_utf8("x" * 100, 40)
        self.assertLessEqual(len(useful.encode("utf-8")), 40)
        self.assertIn("omitted", useful)
        self.assertIn("82 chars omitted", useful)
        multibyte = ledger_module._truncate_utf8("é" * 100, 60)
        self.assertLessEqual(len(multibyte.encode("utf-8")), 60)
        self.assertIn("omitted", multibyte)
        self.assertEqual(ledger_module._truncate_utf8("abc", 0), "")
        self.assertEqual(ledger_module._truncate_utf8("abc", -1), "")

    def test_native_domain_canonical_requirement_roundtrip_and_empty_shared_selectors(self):
        reports = [{
            "source_id": "TEST-CANONICAL", "path": "report.json", "bytes": 1,
            "sha256": "0" * 64, "scope_id": SCOPE,
        }]

        def request(requirement):
            return {
                "schema_id": INPUT_SCHEMA_ID,
                "ledger_id": "TEST-CANONICAL-LEDGER",
                "reports": reports,
                "claims": [{
                    "claim_id": "TEST-CANONICAL-CLAIM",
                    "claim_kind": "research_evidence_completeness",
                    "scope_id": SCOPE,
                    "requirements": [requirement],
                }],
            }

        for domain in sorted(ledger_module.NATIVE_DOMAINS):
            with self.subTest(domain=domain):
                canonical = ledger_module._canonical_request(request({"domain": domain}))
                requirement = canonical[2][0]["requirements"][0]
                self.assertEqual(requirement["scope_id"], SCOPE)
                self.assertEqual(requirement["region_ids"], [])
                self.assertEqual(requirement["locus_ids"], [])
                self.assertEqual(requirement["axis_ids"], [])
                echoed = ledger_module._canonical_request(request(copy.deepcopy(requirement)))
                self.assertEqual(echoed[2][0]["requirements"][0], requirement)
        restricted_domains = (
            *ledger_module.PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_DOMAINS.values(),
            *ledger_module.LONGEVITY_AGING_EMPIRICAL_DOMAINS.values(),
            *ledger_module.REGENERATIVE_REPAIR_EMPIRICAL_DOMAINS.values(),
            *ledger_module.COMBINATION_INTERACTION_EMPIRICAL_DOMAINS.values(),
            *ledger_module.REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_DOMAINS.values(),
        )
        for domain in restricted_domains:
            for kind in ("region_ids", "locus_ids", "axis_ids"):
                with self.subTest(domain=domain, kind=kind):
                    empty = ledger_module._canonical_request(request({"domain": domain, kind: []}))
                    self.assertEqual(empty[2][0]["requirements"][0][kind], [])
                    with self.assertRaisesRegex(ValueError, kind):
                        ledger_module._canonical_request(
                            request({"domain": domain, kind: ["TEST-NONEMPTY-SHARED"]})
                        )

    def test_restricted_domain_shared_empty_rules_and_error_messages(self):
        reports = [{
            "source_id": "TEST-RESTRICTED-RULES", "path": "report.json", "bytes": 1,
            "sha256": "0" * 64, "scope_id": SCOPE,
        }]

        def request(requirement):
            return {
                "schema_id": INPUT_SCHEMA_ID,
                "ledger_id": "TEST-RESTRICTED-RULES-LEDGER",
                "reports": reports,
                "claims": [{
                    "claim_id": "TEST-RESTRICTED-RULES-CLAIM",
                    "claim_kind": "research_evidence_completeness",
                    "scope_id": SCOPE,
                    "requirements": [requirement],
                }],
            }

        restricted_rules = (
            (
                ledger_module.PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_DOMAINS["explant_callus_and_regeneration"],
                "plant regeneration/generational empirical",
            ),
            (
                ledger_module.LONGEVITY_AGING_EMPIRICAL_DOMAINS["full_survival_and_lifespan"],
                "longevity/aging empirical",
            ),
            (
                ledger_module.REGENERATIVE_REPAIR_EMPIRICAL_DOMAINS["macroscopic_wound_closure_and_epithelial_coverage"],
                "regenerative-repair empirical",
            ),
            (
                ledger_module.COMBINATION_INTERACTION_EMPIRICAL_DOMAINS["component_resolved_design_allocation_and_exposure_attribution"],
                "combination-interaction empirical",
            ),
            (
                ledger_module.REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_DOMAINS["parental_fertility_and_reproductive_function"],
                "reproductive/developmental empirical",
            ),
        )
        for domain, domain_label in restricted_rules:
            with self.subTest(domain=domain):
                canonical = ledger_module._canonical_request(request({"domain": domain}))
                canonical_requirement = canonical[2][0]["requirements"][0]
                self.assertEqual(canonical_requirement["region_ids"], [])
                self.assertEqual(canonical_requirement["locus_ids"], [])
                self.assertEqual(canonical_requirement["axis_ids"], [])
                for kind in ("region_ids", "locus_ids", "axis_ids"):
                    with self.subTest(domain=domain, kind=kind):
                        empty = ledger_module._canonical_request(request({"domain": domain, kind: []}))
                        empty_requirement = empty[2][0]["requirements"][0]
                        self.assertEqual(empty_requirement[kind], [])
                        self.assertEqual(
                            ledger_module._canonical_request(
                                request(copy.deepcopy(empty_requirement))
                            )[2][0]["requirements"][0],
                            empty_requirement,
                        )
                        with self.assertRaisesRegex(
                            ValueError,
                            rf"claims\[0\]\.requirements\[0\]\.{kind} is not supported for domain {domain} \({domain_label}\); supported only for ",
                        ):
                            ledger_module._canonical_request(
                                request({"domain": domain, kind: ["TEST-RESTRICTED-NONEMPTY"]})
                            )
                with self.assertRaisesRegex(
                    ValueError,
                    rf"claims\[0\]\.requirements\[0\]\.feature_ids is not supported for domain {domain} \({domain_label}\); supported only for ",
                ):
                    ledger_module._canonical_request(
                        request({"domain": domain, "feature_ids": ["TEST-RESTRICTED-FEATURE"]})
                    )

        genomic_domain = ledger_module.GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_DOMAINS[
            "post_cessation_latency_and_late_surveillance_denominator"
        ]
        supported = ledger_module._canonical_request(
            request({
                "domain": genomic_domain,
                "region_ids": ["TEST-GENOMIC-REGION"],
                "locus_ids": ["TEST-GENOMIC-LOCUS"],
                "axis_ids": [],
            })
        )[2][0]["requirements"][0]
        self.assertEqual(supported["region_ids"], ["TEST-GENOMIC-REGION"])
        self.assertEqual(supported["locus_ids"], ["TEST-GENOMIC-LOCUS"])
        self.assertEqual(supported["axis_ids"], [])
        self.assertEqual(
            ledger_module._canonical_request(request(copy.deepcopy(supported)))[2][0]["requirements"][0],
            supported,
        )
        with self.assertRaisesRegex(
            ValueError,
            rf"claims\[0\]\.requirements\[0\]\.axis_ids is not supported for domain {genomic_domain} \(genomic-instability/oncogenic empirical\); supported only for ",
        ):
            ledger_module._canonical_request(
                request({"domain": genomic_domain, "axis_ids": ["TEST-GENOMIC-AXIS"]})
            )
        with self.assertRaisesRegex(
            ValueError,
            rf"claims\[0\]\.requirements\[0\]\.feature_ids is not supported for domain {genomic_domain} \(genomic-instability/oncogenic empirical\); supported only for ",
        ):
            ledger_module._canonical_request(
                request({"domain": genomic_domain, "feature_ids": ["TEST-GENOMIC-FEATURE"]})
            )


class OrganismalFunctionLedgerChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        helpers = _load_test_vars("test_organismal_function_empirical")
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
                mock.patch("baseevidence.organismal_function_empirical._validate_emitted_report", wraps=organismal_module._validate_emitted_report) as private_validator,
                mock.patch("baseevidence.organismal_function_empirical._build_report", wraps=organismal_module._build_report) as private_builder,
                mock.patch("baseevidence.clonal_spatial_empirical.assess_clonal_spatial_empirical_input") as empirical_assessor,
                mock.patch("baseevidence.clonal_dynamics.simulate_clonal_dynamics_input") as clonal,
                mock.patch("baseevidence.chromatin_multiomic_empirical.assess_chromatin_multiomic_empirical_input") as chromatin,
            ):
                report = compose_safety_evidence_ledger(request)
            private_validator.assert_called_once()
            private_builder.assert_not_called()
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


class OrganismalExposureLedgerChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.exposure_helpers = _load_test_vars("test_organismal_exposure_empirical")
        cls.complete_documents = {}
        cls.complete_raw = {}
        for model in ("human", "animal", "plant"):
            document = {**cls.exposure_helpers["measured_document"](model), "scope_id": SCOPE}
            native_report = assess_organismal_exposure_empirical_input(document)
            cls.complete_documents[model] = native_report
            cls.complete_raw[model] = encode_organismal_exposure_empirical(native_report)
        cls.complete_document = cls.complete_documents["animal"]
        synthetic_input = json.loads(
            (REPO_ROOT / "examples" / "organismal_exposure_empirical_demo.json").read_text(encoding="utf-8")
        )
        cls.synthetic_raw = encode_organismal_exposure_empirical(
            assess_organismal_exposure_empirical_input(synthetic_input)
        )
        cls.committed_synthetic_raw = (EXAMPLE_DIR / "organismal_exposure_empirical.json").read_bytes()

        pigmentation_helpers = _load_test_vars("test_pigmentation_empirical")
        legacy_document = {**pigmentation_helpers["measured_document"](), "scope_id": SCOPE}
        cls.mixed_legacy_raw = encode_pigmentation_evidence(
            assess_pigmentation_evidence_input(legacy_document)
        )

    def write_request(self, directory, report_specs, claims, *, ledger_id="test-exposure-ledger"):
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
        path = root / "request.json"
        path.write_bytes(encoded({
            "schema_id": INPUT_SCHEMA_ID,
            "ledger_id": ledger_id,
            "reports": reports,
            "claims": claims,
        }))
        return path

    def exact_requirements(self, native_report):
        dose_assessment = next(
            item for item in native_report["administration_assessments"] if item["unit_id"] == "TEST-T1"
        )
        dose = next(
            item for item in native_report["administration_records"]
            if item["administration_id"] == dose_assessment["administration_id"]
        )
        requirements = [{
            "domain": EXPOSURE_DOMAINS[0],
            "unit_ids": [dose_assessment["unit_id"]],
            "assay_ids": [dose["assay_id"]],
        }]
        for domain in EXPOSURE_DOMAINS[1:]:
            assessment = next(
                item for item in native_report["observation_assessments"]
                if item["domain"] == domain and item["unit_id"] == "TEST-T1"
            )
            requirements.append({
                "domain": domain,
                "analyte_ids": [assessment["analyte_id"]],
                "matrix_ids": [assessment["matrix_id"]],
                "unit_ids": [assessment["unit_id"]],
                "assay_ids": [assessment["assay_id"]],
            })
        return requirements

    def test_exposure_human_animal_plant_adapter_exact_selectors_private_once_and_retention(self):
        for model in ("human", "animal", "plant"):
            native_report = self.complete_documents[model]
            requirements = self.exact_requirements(native_report)
            with self.subTest(model=model), tempfile.TemporaryDirectory() as directory:
                request = self.write_request(
                    directory,
                    [("exposure-a", self.complete_raw[model], SCOPE)],
                    [research(requirements), biological([{"domain": domain} for domain in EXPOSURE_DOMAINS])],
                )
                with (
                    mock.patch.object(
                        ledger_module,
                        "_validate_organismal_exposure_empirical_report",
                        wraps=ledger_module._validate_organismal_exposure_empirical_report,
                    ) as private_validator,
                    mock.patch(
                        "baseevidence.organismal_exposure_empirical._build_report",
                        wraps=exposure_module._build_report,
                    ) as private_builder,
                    mock.patch("baseevidence.organismal_exposure_empirical.assess_organismal_exposure_empirical_input") as assessor,
                    mock.patch("baseevidence.organismal_function_empirical.assess_organismal_function_empirical_input") as organismal_assessor,
                    mock.patch("baseevidence.pigmentation_empirical.assess_pigmentation_evidence_input") as pigmentation_assessor,
                    mock.patch("baseevidence.clonal_spatial_empirical.assess_clonal_spatial_empirical_input") as empirical_assessor,
                    mock.patch("baseevidence.pigmentation_dynamics.simulate_pigmentation_dynamics_input") as simulator,
                    mock.patch("baseevidence.epigenetic_calibration.calibrate_epigenetic_dynamics_input") as calibrator,
                ):
                    report = compose_safety_evidence_ledger(request)
                private_validator.assert_called_once()
                private_builder.assert_not_called()
                for function in (assessor, organismal_assessor, pigmentation_assessor, empirical_assessor, simulator, calibrator):
                    function.assert_not_called()
                source = report["sources"][0]
                self.assertEqual(source["schema_id"], exposure_module.SCHEMA_ID)
                self.assertEqual(source["model_class"], model)
                self.assertEqual(source["dataset_provenance"]["record_kind"], "measured")
                self.assertEqual(source["native_resource_usage"], native_report["resource_usage"])
                self.assertEqual(source["native_research_completeness"], native_report["research_completeness"])
                self.assertEqual(source["native_input_summary"], native_report["input_summary"])
                self.assertEqual(source["native_source_pk_summaries"], native_report["source_pk_summaries"])
                self.assertEqual(source["native_nonclaims"], native_report["nonclaims"])
                self.assertEqual(source["native_inference_boundaries"], native_report["inference_boundaries"])
                self.assertEqual(source["native_qc_records"], native_report["qc_records"])
                self.assertTrue(all(value is False for value in source["native_readiness"].values()))
                self.assertEqual(source["native_source_pk_summaries"][0]["summary_kind"], "half_life")
                self.assertFalse(source["native_inference_boundaries"]["pk_models_fit"])
                self.assertFalse(source["native_inference_boundaries"]["auc_calculated"])
                domains = {item["domain"]: item for item in source["native_domains"]}
                self.assertEqual(set(domains), set(EXPOSURE_DOMAINS))
                for domain in EXPOSURE_DOMAINS:
                    snapshot = domains[domain]["native_evidence_snapshot"]
                    self.assertEqual(snapshot["summary"], native_report["domain_summaries"][domain])
                    self.assertEqual(snapshot["native_evidence_ledger"], native_report["evidence_ledger"][exposure_module.DOMAIN_LEDGER_KEYS[domain]])
                    qc = [item for item in native_report["qc_assessments"] if item["assay_id"].endswith(domain.rsplit(".", 1)[-1])]
                    self.assertEqual(snapshot["native_qc_assessments"], qc)
                    if domain == EXPOSURE_DOMAINS[0]:
                        self.assertEqual(domains[domain]["identifier_inventory"]["analyte_ids"], [])
                        self.assertEqual(domains[domain]["identifier_inventory"]["matrix_ids"], [])
                        self.assertEqual(snapshot["native_administration_records"], native_report["administration_records"])
                        self.assertEqual(snapshot["native_administration_assessments"], native_report["administration_assessments"])
                    else:
                        self.assertEqual(snapshot["native_requirements"], [item for item in native_report["requirements"] if item["domain"] == domain])
                        self.assertEqual(snapshot["native_observations"], [item for item in native_report["observations"] if item["domain"] == domain])
                        self.assertEqual(snapshot["native_observation_assessments"], [item for item in native_report["observation_assessments"] if item["domain"] == domain])
                self.assertTrue(native_report["domain_summaries"][EXPOSURE_DOMAINS[3]]["positive_detection_observation_ids"])
                self.assertTrue(domains[EXPOSURE_DOMAINS[3]]["native_evidence_snapshot"]["summary"]["positive_findings_are_visible_not_safety_or_harm"])
                research_coverages = [item for item in report["coverage"] if item["claim_id"] == "research-claim"]
                self.assertEqual(len(research_coverages), 6)
                self.assertTrue(all(item["status"] == "satisfied_measured_complete" for item in research_coverages))
                claims = {claim["claim_kind"]: claim for claim in report["claims"]}
                self.assertEqual(claims["research_evidence_completeness"]["status"], "eligible_for_scoped_human_review")
                self.assertEqual(claims["biological_or_clinical"]["status"], "blocked_biological_or_clinical_nonclaim")
                self.assertFalse(claims["biological_or_clinical"]["claim_supported"])
                self.assertFalse(report["composition"]["public_assessment_entrypoints_invoked"])
                self.assertFalse(report["composition"]["numerical_metrics_pooled"])
                self.assertFalse(report["readiness"]["clinical_ready"])
                self.assertTrue(set(exposure_module.NONCLAIMS) <= set(report["readiness"]["nonclaim_codes"]))
    def test_exposure_missing_ids_domain_restrictions_duplicates_and_per_kind_cap(self):
        requirement = self.exact_requirements(self.complete_document)[1]
        requirement["analyte_ids"].append("missing-analyte")
        requirement["matrix_ids"].append("missing-matrix")
        requirement["unit_ids"].append("missing-unit")
        requirement["assay_ids"].append("missing-assay")
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(directory, [("exposure-a", self.complete_raw["animal"], SCOPE)], [research([requirement])])
            coverage = compose_safety_evidence_ledger(request)["coverage"][0]
            self.assertEqual(coverage["status"], "blocked_missing")
            self.assertEqual(coverage["coverage_status"], "missing")
            self.assertEqual(coverage["missing_analyte_ids"], ["missing-analyte"])
            self.assertEqual(coverage["missing_matrix_ids"], ["missing-matrix"])
            self.assertEqual(coverage["missing_unit_ids"], ["missing-unit"])
            self.assertEqual(coverage["missing_assay_ids"], ["missing-assay"])
            self.assertEqual(coverage["gap_ids"], [
                "analyte_id:missing-analyte", "assay_id:missing-assay",
                "matrix_id:missing-matrix", "unit_id:missing-unit",
            ])
            self.assertIn("requested_identifier_gap", coverage["blocking_codes"])
            self.assertTrue(any("organismal-exposure analyte/matrix/unit/assay" in reason for reason in coverage["blocking_reasons"]))
        for domain in (
            "clonal_dynamics.model_output",
            ORGANISMAL_DOMAINS[0],
            PIGMENTATION_EMPIRICAL_DOMAINS[0],
        ):
            for id_kind in ("analyte_ids", "matrix_ids"):
                with self.subTest(domain=domain, id_kind=id_kind), tempfile.TemporaryDirectory() as directory:
                    request = self.write_request(
                        directory,
                        [("exposure-a", self.complete_raw["animal"], SCOPE)],
                        [research([{"domain": domain, id_kind: ["TEST-parent"]}])],
                    )
                    with self.assertRaisesRegex(
                        ValueError,
                        rf"claims\[0\]\.requirements\[0\]\.{id_kind} is not supported for domain {domain}.*supported only for .*organismal-exposure",
                    ):
                        compose_safety_evidence_ledger(request)
        with tempfile.TemporaryDirectory() as directory:
            duplicate = {"domain": EXPOSURE_DOMAINS[1], "analyte_ids": ["TEST-parent", "TEST-parent"]}
            request = self.write_request(directory, [("exposure-a", self.complete_raw["animal"], SCOPE)], [research([duplicate])])
            with self.assertRaisesRegex(ValueError, "exact unique IDs"):
                compose_safety_evidence_ledger(request)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("exposure-a", self.complete_raw["animal"], SCOPE)],
                [research([{"domain": EXPOSURE_DOMAINS[1], "matrix_ids": ["one", "two"]}])],
            )
            with mock.patch.object(ledger_module, "MAX_IDS_PER_KIND", 1), self.assertRaisesRegex(ValueError, "exceeds 1 entries"):
                compose_safety_evidence_ledger(request)

    def test_exposure_d5_d6_selector_conjunction_requires_joint_occurrence(self):
        cases = (
            (
                "d5-parent-target",
                EXPOSURE_DOMAINS[4],
                "TEST-matrix-target",
                "TEST-assay-persistence_and_clearance",
            ),
            (
                "d6-parent-shedding",
                EXPOSURE_DOMAINS[5],
                "TEST-matrix-shedding",
                "TEST-assay-excretion_shedding_and_environmental_release",
            ),
        )
        for label, domain, matrix_id, assay_id in cases:
            with self.subTest(case=label), tempfile.TemporaryDirectory() as directory:
                requirement = {
                    "domain": domain,
                    "analyte_ids": ["TEST-parent"],
                    "matrix_ids": [matrix_id],
                    "unit_ids": ["TEST-T1"],
                    "assay_ids": [assay_id],
                }
                request = self.write_request(
                    directory,
                    [("exposure-joint-gap", self.complete_raw["animal"], SCOPE)],
                    [research([requirement])],
                )
                report = compose_safety_evidence_ledger(request)
                coverage = report["coverage"][0]
                self.assertEqual(coverage["status"], "blocked_missing")
                self.assertEqual(coverage["coverage_status"], "missing")
                self.assertEqual(coverage["gap_ids"], [])
                self.assertIn("exposure_joint_occurrence_gap", coverage["blocking_codes"])
                self.assertIn(f"matrix_id:{matrix_id}", coverage["joint_occurrence_gap_ids"])
                self.assertEqual(coverage["native_identifier_statuses"], [])
                self.assertTrue(any("selector conjunction" in reason for reason in coverage["blocking_reasons"]))
                self.assertEqual(report["claims"][0]["status"], "blocked_missing")
                self.assertFalse(report["claims"][0]["claim_supported"])

    def test_exposure_multi_id_joint_selection_and_partial_tuple_gap(self):
        valid_requirements = [
            {
                "domain": EXPOSURE_DOMAINS[4],
                "analyte_ids": ["TEST-parent", "TEST-vector"],
                "matrix_ids": ["TEST-matrix-plasma"],
                "unit_ids": ["TEST-T1", "TEST-T2"],
                "assay_ids": ["TEST-assay-persistence_and_clearance"],
            },
            {
                "domain": EXPOSURE_DOMAINS[5],
                "analyte_ids": ["TEST-parent", "TEST-vector"],
                "matrix_ids": ["TEST-matrix-urine", "TEST-matrix-shedding"],
                "unit_ids": ["TEST-T1", "TEST-T2"],
                "assay_ids": ["TEST-assay-excretion_shedding_and_environmental_release"],
            },
        ]
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("exposure-valid-joint", self.complete_raw["animal"], SCOPE)],
                [research(valid_requirements)],
            )
            report = compose_safety_evidence_ledger(request)
            self.assertTrue(all(item["status"] == "satisfied_measured_complete" for item in report["coverage"]))
            self.assertTrue(all(item["joint_occurrence_gap_ids"] == [] for item in report["coverage"]))
            self.assertEqual(report["claims"][0]["status"], "eligible_for_scoped_human_review")

        partial_gap = copy.deepcopy(valid_requirements[0])
        partial_gap["matrix_ids"].append("TEST-matrix-target")
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("exposure-partial-joint-gap", self.complete_raw["animal"], SCOPE)],
                [research([partial_gap])],
            )
            report = compose_safety_evidence_ledger(request)
            coverage = report["coverage"][0]
            self.assertEqual(coverage["status"], "blocked_missing")
            self.assertEqual(coverage["coverage_status"], "missing")
            self.assertEqual(coverage["gap_ids"], [])
            self.assertEqual(coverage["joint_occurrence_gap_ids"], ["matrix_id:TEST-matrix-target"])
            self.assertIn("exposure_joint_occurrence_gap", coverage["blocking_codes"])
            self.assertEqual(report["claims"][0]["status"], "blocked_missing")
            self.assertFalse(report["claims"][0]["claim_supported"])

    def test_exposure_d1_selector_gaps_and_qc_only_unobserved_assay(self):
        with tempfile.TemporaryDirectory() as directory:
            requirement = {
                "domain": EXPOSURE_DOMAINS[0],
                "analyte_ids": ["TEST-parent"],
                "matrix_ids": ["TEST-matrix-plasma"],
            }
            request = self.write_request(directory, [("exposure-a", self.complete_raw["animal"], SCOPE)], [research([requirement])])
            coverage = compose_safety_evidence_ledger(request)["coverage"][0]
            self.assertEqual(coverage["status"], "blocked_missing")
            self.assertEqual(coverage["missing_analyte_ids"], ["TEST-parent"])
            self.assertEqual(coverage["missing_matrix_ids"], ["TEST-matrix-plasma"])
            self.assertEqual(coverage["gap_ids"], ["analyte_id:TEST-parent", "matrix_id:TEST-matrix-plasma"])
        document = self.exposure_helpers["measured_document"]("animal")
        document["scope_id"] = SCOPE
        assay = copy.deepcopy(next(item for item in document["assays"] if item["domain"] == EXPOSURE_DOMAINS[1]))
        assay["assay_id"] = "TEST-assay-qc-only-unobserved"
        document["assays"].append(assay)
        qc_additions = []
        for qc in document["qc_records"]:
            if qc["assay_id"] == "TEST-assay-whole_organism_exposure":
                qc = copy.deepcopy(qc)
                qc["assay_id"] = assay["assay_id"]
                qc["qc_id"] = qc["qc_id"].replace("TEST-qc-", "TEST-qc-only-", 1)
                qc_additions.append(qc)
        document["qc_records"].extend(qc_additions)
        native_report = assess_organismal_exposure_empirical_input(document)
        raw = encode_organismal_exposure_empirical(native_report)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("exposure-qc-only", raw, SCOPE)],
                [research([{"domain": EXPOSURE_DOMAINS[1], "assay_ids": [assay["assay_id"]]}])],
            )
            report = compose_safety_evidence_ledger(request)
            coverage = report["coverage"][0]
            self.assertEqual(coverage["status"], "blocked_missing")
            self.assertEqual(coverage["coverage_status"], "not_assessed")
            self.assertIn("native_identifier_not_assessed", coverage["blocking_codes"])
            self.assertIn("assay_qc_only_not_measurement", coverage["blocking_codes"])
            status = next(item for item in coverage["native_identifier_statuses"] if item["id"] == assay["assay_id"])
            self.assertEqual(status["status"], "not_assessed")
            domain = next(item for item in report["sources"][0]["native_domains"] if item["domain"] == EXPOSURE_DOMAINS[1])
            retained_qc = domain["native_evidence_snapshot"]["native_qc_assessments"]
            self.assertTrue(any(item["assay_id"] == assay["assay_id"] for item in retained_qc))
    def test_exposure_forged_values_times_products_gates_assessments_summaries_and_resources(self):
        mutations = (
            ("raw-value", lambda doc: doc["observations"][0].update(native_value=Decimal("999"))),
            ("raw-time", lambda doc: doc["observations"][0].update(scheduled_time=Decimal("999"), actual_time=Decimal("999"))),
            ("dose-product", lambda doc: doc["administration_records"][0].update(actual_delivered_dose=Decimal("999"))),
            ("dose-time", lambda doc: doc["administration_records"][0].update(actual_time=Decimal("999"))),
            ("gate", lambda doc: doc["evidence_gates"][EXPOSURE_DOMAINS[1]].update(gate_passed_for_research_evidence=False)),
            ("readiness", lambda doc: doc["readiness"].update(clinical_ready=True)),
            ("claim-gate", lambda doc: next(iter(doc["biological_and_clinical_claim_gates"].values())).update(claim_supported=True)),
            ("observation-assessment", lambda doc: doc["observation_assessments"][0].update(actual_time=Decimal("999"))),
            ("administration-assessment", lambda doc: doc["administration_assessments"][0].update(blocking_reasons=["forged"])),
            ("qc-assessment", lambda doc: doc["qc_assessments"][0].update(declared_status="failed")),
            ("common-completer-summary", lambda doc: doc["domain_summaries"][EXPOSURE_DOMAINS[4]].update(common_completer_map=[])),
            ("common-completer-ledger", lambda doc: doc["evidence_ledger"]["persistence_and_clearance"].update(declared_common_completer_unit_ids=[])),
            ("domain-summary", lambda doc: doc["domain_summaries"][EXPOSURE_DOMAINS[1]].update(required_combinations=0)),
            ("research-completeness", lambda doc: doc["research_completeness"].update(gate_passed_for_research_evidence=False)),
            ("input-summary", lambda doc: doc["input_summary"].update(observation_count=0)),
            ("resource", lambda doc: doc["resource_usage"]["observations"].update(used=0)),
            ("requirement-schedule", lambda doc: doc["requirements"][0].update(schedule=[])),
        )
        for label, mutation in mutations:
            with self.subTest(forgery=label), tempfile.TemporaryDirectory() as directory:
                document = copy.deepcopy(self.complete_document)
                mutation(document)
                raw = encode_organismal_exposure_empirical(document)
                request = self.write_request(directory, [("exposure-forged", raw, SCOPE)], [research([{"domain": EXPOSURE_DOMAINS[1]}])])
                with self.assertRaisesRegex(ValueError, "native identities|invalid native reconstruction|inconsistent"):
                    compose_safety_evidence_ledger(request)

    def test_exposure_wrong_schema_scope_missing_source_and_cli_no_output(self):
        with tempfile.TemporaryDirectory() as directory:
            document = copy.deepcopy(self.complete_document)
            document["schema_id"] = "unsupported/99"
            request = self.write_request(
                directory,
                [("exposure-wrong-schema", encode_organismal_exposure_empirical(document), SCOPE)],
                [research([{"domain": EXPOSURE_DOMAINS[0]}])],
            )
            with self.assertRaisesRegex(ValueError, "unsupported report schema"):
                compose_safety_evidence_ledger(request)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("exposure-scope", self.complete_raw["animal"], "different-scope")],
                [research([{"domain": EXPOSURE_DOMAINS[0]}], scope="different-scope")],
            )
            with self.assertRaisesRegex(ValueError, "scope_id does not match"):
                compose_safety_evidence_ledger(request)
        with tempfile.TemporaryDirectory() as directory:
            document = copy.deepcopy(self.complete_document)
            document["analysis_kind"] = "forged-analysis"
            request = self.write_request(
                directory,
                [("exposure-kind", encode_organismal_exposure_empirical(document), SCOPE)],
                [research([{"domain": EXPOSURE_DOMAINS[0]}])],
            )
            with self.assertRaisesRegex(ValueError, "inconsistent organismal-exposure"):
                compose_safety_evidence_ledger(request)
        with tempfile.TemporaryDirectory() as directory:
            document = copy.deepcopy(self.complete_document)
            del document["observations"]
            request = self.write_request(
                directory,
                [("exposure-missing-field", encode_organismal_exposure_empirical(document), SCOPE)],
                [research([{"domain": EXPOSURE_DOMAINS[0]}])],
            )
            with self.assertRaisesRegex(ValueError, "missing native report fields"):
                compose_safety_evidence_ledger(request)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("exposure-missing-source", self.complete_raw["animal"], SCOPE)],
                [research([{"domain": EXPOSURE_DOMAINS[0]}])],
            )
            (Path(directory) / "exposure-missing-source.json").unlink()
            with self.assertRaisesRegex(ValueError, "path cannot be resolved"):
                compose_safety_evidence_ledger(request)
        with tempfile.TemporaryDirectory() as directory:
            document = copy.deepcopy(self.complete_document)
            document["readiness"]["clinical_ready"] = True
            request = self.write_request(
                directory,
                [("exposure-forged-cli", encode_organismal_exposure_empirical(document), SCOPE)],
                [research([{"domain": EXPOSURE_DOMAINS[0]}])],
            )
            output = Path(directory) / "new" / "report.json"
            with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught:
                main(["compose-safety-evidence-ledger", "--request", str(request), "--out", str(output)])
            self.assertEqual(caught.exception.code, 2)
            self.assertIn("native identities", stderr.getvalue())
            self.assertNotIn("Traceback", stderr.getvalue())
            self.assertEqual(stdout.getvalue(), "")
            self.assertFalse(output.exists())

    def test_exposure_duplicate_and_contradictory_sources_never_select_winner(self):
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("exposure-a", self.complete_raw["animal"], SCOPE), ("exposure-b", self.complete_raw["animal"], SCOPE)],
                [research([{"domain": EXPOSURE_DOMAINS[1]}])],
            )
            report = compose_safety_evidence_ledger(request)
            self.assertEqual(report["coverage"][0]["status"], "blocked_ambiguous")
            self.assertEqual(report["claims"][0]["status"], "blocked_ambiguous")
            self.assertEqual(report["conflicts"][0]["kind"], "ambiguous_duplicate_source_coverage")
        document = self.exposure_helpers["measured_document"]("animal")
        document["scope_id"] = SCOPE
        document["evidence_ledger"]["whole_organism_exposure"]["status"] = "insufficient"
        insufficient_raw = encode_organismal_exposure_empirical(
            assess_organismal_exposure_empirical_input(document)
        )
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("exposure-complete", self.complete_raw["animal"], SCOPE), ("exposure-insufficient", insufficient_raw, SCOPE)],
                [research([{"domain": EXPOSURE_DOMAINS[1]}])],
            )
            report = compose_safety_evidence_ledger(request)
            self.assertEqual(report["coverage"][0]["status"], "blocked_contradictory")
            self.assertEqual(report["claims"][0]["status"], "blocked_contradictory")
            self.assertEqual(report["conflicts"][0]["kind"], "unresolved_evidence_status_conflict")
    def test_exposure_synthetic_proxy_and_not_selected_occurrences_retain_reasons(self):
        for label, expected_status, expected_code, mutation in (
            (
                "synthetic", "blocked_synthetic", "native_identifier_synthetic",
                lambda doc, obs: obs.update(provenance=self.exposure_helpers["provenance"]("synthetic")),
            ),
            (
                "proxy", "blocked_insufficient", "native_identifier_insufficient",
                lambda doc, obs: obs.update(measurement_kind="proxy"),
            ),
        ):
            with self.subTest(occurrence=label), tempfile.TemporaryDirectory() as directory:
                document = self.exposure_helpers["measured_document"]("animal")
                document["scope_id"] = SCOPE
                observation = next(
                    item for item in document["observations"]
                    if item["domain"] == EXPOSURE_DOMAINS[1] and item["unit_id"] == "TEST-T1"
                )
                mutation(document, observation)
                native_report = assess_organismal_exposure_empirical_input(document)
                assessment = next(
                    item for item in native_report["observation_assessments"]
                    if item["observation_id"] == observation["observation_id"]
                )
                requirement = {
                    "domain": EXPOSURE_DOMAINS[1],
                    "analyte_ids": [assessment["analyte_id"]],
                    "matrix_ids": [assessment["matrix_id"]],
                    "unit_ids": [assessment["unit_id"]],
                    "assay_ids": [assessment["assay_id"]],
                }
                request = self.write_request(
                    directory,
                    [("exposure-occurrence", encode_organismal_exposure_empirical(native_report), SCOPE)],
                    [research([requirement])],
                )
                report = compose_safety_evidence_ledger(request)
                coverage = report["coverage"][0]
                self.assertEqual(coverage["status"], expected_status)
                self.assertIn(expected_code, coverage["blocking_codes"])
                retained = next(
                    item for item in coverage["native_identifier_statuses"]
                    if item["id_kind"] == "unit_id" and item["id"] == assessment["unit_id"]
                    and item["status"] == assessment["empirical_status"]
                )
                self.assertTrue(retained["native_blocking_reasons"])
                snapshot = next(
                    item for item in report["sources"][0]["native_domains"]
                    if item["domain"] == EXPOSURE_DOMAINS[1]
                )["native_evidence_snapshot"]
                self.assertIn(assessment, snapshot["native_observation_assessments"])

        document = self.exposure_helpers["measured_document"]("animal")
        document["scope_id"] = SCOPE
        unit = copy.deepcopy(next(item for item in document["independent_units"] if item["unit_id"] == "TEST-T1"))
        unit["unit_id"] = "TEST-late-T1"
        document["independent_units"].append(unit)
        arm = copy.deepcopy(next(item for item in document["arms"] if item["arm_id"] == "TEST-arm-treated"))
        arm.update(arm_id="TEST-arm-treated-late", unit_ids=[unit["unit_id"]])
        document["arms"].append(arm)
        dose = copy.deepcopy(next(
            item for item in document["administration_records"]
            if item["unit_id"] == "TEST-T1" and item["scheduled_time"] == 5
        ))
        dose.update(
            administration_id="TEST-late-unselected-dose",
            unit_id=unit["unit_id"],
            arm_id=arm["arm_id"],
            scheduled_time=20,
            actual_time=20,
        )
        document["administration_records"].append(dose)
        native_report = assess_organismal_exposure_empirical_input(document)
        late_assessment = next(
            item for item in native_report["administration_assessments"]
            if item["administration_id"] == dose["administration_id"]
        )
        self.assertEqual(late_assessment["empirical_status"], "not_selected")
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("exposure-unselected-dose", encode_organismal_exposure_empirical(native_report), SCOPE)],
                [research([{"domain": EXPOSURE_DOMAINS[0], "unit_ids": [unit["unit_id"]]}])],
            )
            report = compose_safety_evidence_ledger(request)
            coverage = report["coverage"][0]
            self.assertEqual(coverage["status"], "blocked_insufficient")
            self.assertIn("native_identifier_not_selected", coverage["blocking_codes"])
            retained = next(item for item in coverage["native_identifier_statuses"] if item["id"] == unit["unit_id"])
            self.assertEqual(retained["status"], "not_selected")
            self.assertIn("unselected_dose_record", retained["native_blocking_codes"])

        document = self.exposure_helpers["measured_document"]("animal")
        document["scope_id"] = SCOPE
        unit = copy.deepcopy(next(item for item in document["independent_units"] if item["unit_id"] == "TEST-T1"))
        unit["unit_id"] = "TEST-unselected-U1"
        document["independent_units"].append(unit)
        arm = copy.deepcopy(next(item for item in document["arms"] if item["arm_id"] == "TEST-arm-control"))
        arm.update(arm_id="TEST-arm-unselected", unit_ids=[unit["unit_id"]])
        document["arms"].append(arm)
        observation = copy.deepcopy(next(
            item for item in document["observations"]
            if item["domain"] == EXPOSURE_DOMAINS[1] and item["unit_id"] == "TEST-T1"
        ))
        observation.update(
            observation_id="TEST-unselected-observation",
            unit_id=unit["unit_id"],
            arm_id=arm["arm_id"],
        )
        document["observations"].append(observation)
        native_report = assess_organismal_exposure_empirical_input(document)
        unselected = next(
            item for item in native_report["observation_assessments"]
            if item["observation_id"] == observation["observation_id"]
        )
        self.assertEqual(unselected["empirical_status"], "not_selected")
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("exposure-unselected-observation", encode_organismal_exposure_empirical(native_report), SCOPE)],
                [research([{"domain": EXPOSURE_DOMAINS[1], "unit_ids": [unit["unit_id"]]}])],
            )
            report = compose_safety_evidence_ledger(request)
            coverage = report["coverage"][0]
            self.assertEqual(coverage["status"], "blocked_insufficient")
            self.assertIn("native_identifier_not_selected", coverage["blocking_codes"])
            retained = next(item for item in coverage["native_identifier_statuses"] if item["id"] == unit["unit_id"])
            self.assertEqual(retained["status"], "not_selected")
            self.assertIn("unselected_observation", retained["native_blocking_codes"])

    def test_exposure_valid_below_lod_and_loq_bounds_are_measured_bounds_not_zero(self):
        for detection in ("below_lod", "below_loq"):
            with self.subTest(detection=detection), tempfile.TemporaryDirectory() as directory:
                document = self.exposure_helpers["measured_document"]("animal")
                document["scope_id"] = SCOPE
                observation = next(
                    item for item in document["observations"]
                    if item["domain"] == EXPOSURE_DOMAINS[4] and item["scheduled_time"] == 10
                    and item["unit_id"] == "TEST-T1"
                )
                observation.update(
                    native_value=None,
                    detection_status=detection,
                    status_reason="TEST-ONLY valid native bound; not zero, absence, or clearance",
                )
                native_report = assess_organismal_exposure_empirical_input(document)
                assessment = next(
                    item for item in native_report["observation_assessments"]
                    if item["observation_id"] == observation["observation_id"]
                )
                self.assertEqual(assessment["empirical_status"], "measured_bound_declared")
                requirement = {
                    "domain": EXPOSURE_DOMAINS[4],
                    "analyte_ids": [assessment["analyte_id"]],
                    "matrix_ids": [assessment["matrix_id"]],
                    "unit_ids": [assessment["unit_id"]],
                    "assay_ids": [assessment["assay_id"]],
                }
                request = self.write_request(
                    directory,
                    [("exposure-bound", encode_organismal_exposure_empirical(native_report), SCOPE)],
                    [research([requirement])],
                )
                report = compose_safety_evidence_ledger(request)
                coverage = report["coverage"][0]
                self.assertEqual(coverage["status"], "satisfied_measured_complete")
                self.assertEqual(coverage["coverage_status"], "measured_complete")
                self.assertTrue(any(item["status"] == "measured_bound_declared" for item in coverage["native_identifier_statuses"]))
                snapshot = next(
                    item for item in report["sources"][0]["native_domains"]
                    if item["domain"] == EXPOSURE_DOMAINS[4]
                )["native_evidence_snapshot"]
                retained = next(item for item in snapshot["native_observations"] if item["observation_id"] == observation["observation_id"])
                self.assertIsNone(retained["native_value"])
                self.assertIsNotNone(retained["lod"] if detection == "below_lod" else retained["loq"])
                self.assertIn(observation["observation_id"], snapshot["summary"]["bound_only_observation_ids"])
                self.assertFalse(report["sources"][0]["native_inference_boundaries"]["below_lod_or_loq_treated_as_zero_absence_or_clearance"])
                self.assertIn("bounds_are_not_zero_or_absence", report["readiness"]["nonclaim_codes"])
                self.assertFalse(report["readiness"]["clinical_ready"])
    def test_exposure_d6_not_applicable_rationale_is_not_measured_release(self):
        document = self.exposure_helpers["measured_document"]("animal")
        document["scope_id"] = SCOPE
        document["administration_route"]["release_triggers"] = {
            "excreta": False, "shedding": False, "environmental_release": False,
        }
        applicability = document["evidence_ledger"]["excretion_shedding_and_environmental_release"]["applicability"]
        applicability.update(excreta=False, shedding=False, environmental_release=False)
        document["evidence_ledger"]["excretion_shedding_and_environmental_release"]["required_requirement_ids"] = []
        document["observations"] = [item for item in document["observations"] if item["domain"] != EXPOSURE_DOMAINS[5]]
        native_report = assess_organismal_exposure_empirical_input(document)
        self.assertEqual(
            native_report["evidence_gates"][EXPOSURE_DOMAINS[5]]["evidence_status"],
            "not_applicable_with_declared_rationale",
        )
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("exposure-not-applicable", encode_organismal_exposure_empirical(native_report), SCOPE)],
                [research([{"domain": domain} for domain in EXPOSURE_DOMAINS])],
            )
            report = compose_safety_evidence_ledger(request)
            coverage = next(item for item in report["coverage"] if item["requirement"]["domain"] == EXPOSURE_DOMAINS[5])
            self.assertEqual(coverage["native_status"], "not_applicable_with_declared_rationale")
            self.assertEqual(coverage["status"], "blocked_insufficient")
            self.assertEqual(coverage["coverage_status"], "insufficient")
            self.assertIn("native_gate_not_measured_complete", coverage["blocking_codes"])
            self.assertEqual(report["claims"][0]["status"], "blocked_insufficient")
            snapshot = next(
                item for item in report["sources"][0]["native_domains"] if item["domain"] == EXPOSURE_DOMAINS[5]
            )["native_evidence_snapshot"]
            self.assertEqual(snapshot["native_observations"], [])
            self.assertFalse(report["readiness"]["clinical_ready"])

    def test_exposure_d6_all_inapplicable_scope_with_release_records_stays_blocked(self):
        document = self.exposure_helpers["measured_document"]("animal")
        document["scope_id"] = SCOPE
        document["administration_route"]["release_triggers"] = {
            "excreta": False, "shedding": False, "environmental_release": False,
        }
        applicability = document["evidence_ledger"]["excretion_shedding_and_environmental_release"]["applicability"]
        applicability.update(excreta=False, shedding=False, environmental_release=False)
        native_report = assess_organismal_exposure_empirical_input(document)
        native_gate = native_report["evidence_gates"][EXPOSURE_DOMAINS[5]]
        self.assertIn("applicability_occurrence_mismatch", native_gate["blocking_codes"])
        self.assertFalse(native_gate["gate_passed_for_research_evidence"])
        self.assertEqual(len(native_report["domain_summaries"][EXPOSURE_DOMAINS[5]]["positive_detection_observation_ids"]), 8)
        self.assertFalse(native_report["research_completeness"]["gate_passed_for_research_evidence"])
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("exposure-inapplicable-contradiction", encode_organismal_exposure_empirical(native_report), SCOPE)],
                [research([{"domain": domain} for domain in EXPOSURE_DOMAINS])],
            )
            report = compose_safety_evidence_ledger(request)
            coverage = next(item for item in report["coverage"] if item["requirement"]["domain"] == EXPOSURE_DOMAINS[5])
            self.assertEqual(coverage["native_status"], "insufficient")
            self.assertEqual(coverage["status"], "blocked_insufficient")
            self.assertEqual(coverage["coverage_status"], "insufficient")
            self.assertIn("native_insufficient", coverage["blocking_codes"])
            self.assertEqual(report["claims"][0]["status"], "blocked_insufficient")
            self.assertFalse(report["claims"][0]["claim_supported"])
            self.assertFalse(report["sources"][0]["native_research_completeness"]["gate_passed_for_research_evidence"])
            self.assertFalse(report["readiness"]["clinical_ready"])

    def test_exposure_exact_decimal_dose_and_mixed_legacy_float_formatting(self):
        document = self.exposure_helpers["measured_document"]("animal")
        document["scope_id"] = SCOPE
        dose = next(
            item for item in document["administration_records"]
            if item["unit_id"] == "TEST-T1" and item["scheduled_time"] == 0
        )
        dose.update(
            measured_concentration=Decimal("0.1"),
            administered_volume=Decimal("0.3"),
            actual_delivered_dose=Decimal("0.03"),
            nominal_concentration=Decimal("0.1"),
        )
        native_report = assess_organismal_exposure_empirical_input(document)
        raw = encode_organismal_exposure_empirical(native_report)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("exposure-exact", raw, SCOPE)],
                [research([self.exact_requirements(native_report)[0]])],
            )
            report = compose_safety_evidence_ledger(request)
            self.assertEqual(report["coverage"][0]["status"], "satisfied_measured_complete")
            retained = next(
                item for item in report["sources"][0]["native_domains"][0]["native_evidence_snapshot"]["native_administration_records"]
                if item["administration_id"] == dose["administration_id"]
            )
            self.assertEqual(retained["measured_concentration"], Decimal("0.1"))
            self.assertEqual(retained["administered_volume"], Decimal("0.3"))
            self.assertEqual(retained["actual_delivered_dose"], Decimal("0.03"))
            output = encode_safety_evidence_ledger(report)
            self.assertIn(b'"measured_concentration": 0.1', output)
            self.assertIn(b'"administered_volume": 0.3', output)
            self.assertIn(b'"actual_delivered_dose": 0.03', output)
            self.assertIn(b'"actual_delivered_dose_total": 6.03', output)
            self.assertNotIn(b"0.03000000000000000", output)

        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("legacy-pigmentation", self.mixed_legacy_raw, SCOPE)],
                [research([{"domain": PIGMENTATION_EMPIRICAL_DOMAINS[0]}])],
            )
            legacy_report = compose_safety_evidence_ledger(request)
            legacy_output = encode_safety_evidence_ledger(legacy_report)
            self.assertEqual(legacy_output, encoded(legacy_report))
            self.assertNotIn(b"organismal_exposure_empirical", legacy_output)
            self.assertNotIn(b"no_pk_or_composite_inference", legacy_output)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("exposure-exact", raw, SCOPE), ("legacy-pigmentation", self.mixed_legacy_raw, SCOPE)],
                [research([
                    self.exact_requirements(native_report)[0],
                    {"domain": PIGMENTATION_EMPIRICAL_DOMAINS[0]},
                ])],
            )
            mixed = encode_safety_evidence_ledger(compose_safety_evidence_ledger(request))
            self.assertIn(b"-0.30000000000000004", mixed)
            self.assertIn(b"0.21", mixed)
            self.assertNotIn(b"-0.3000000000000000444089209850062616169452667236328125", mixed)
            self.assertNotIn(b"0.2099999999999999922284608266231305782794952392578125", mixed)
            compatibility = next(
                item for item in json.loads(mixed)["compatibilities"]
                if exposure_module.SCHEMA_ID in item["schema_ids"]
            )
            for code in (
                "no_pk_or_composite_inference", "positive_findings_not_safety_or_harm",
                "bounds_are_not_zero_or_absence", "no_cross_scope_pooling",
            ):
                self.assertIn(code, compatibility["incompatibility_codes"])
    def test_exposure_recursive_input_order_replay_conditional_nonclaims_and_resource_caps(self):
        document = self.exposure_helpers["measured_document"]("animal")
        document["scope_id"] = SCOPE
        canonical = encode_organismal_exposure_empirical(
            assess_organismal_exposure_empirical_input(document)
        )
        for variant in (
            self.exposure_helpers["reverse_arrays"](document),
            self.exposure_helpers["reverse_arrays"](self.exposure_helpers["reverse_arrays"](document)),
        ):
            self.assertEqual(
                encode_organismal_exposure_empirical(assess_organismal_exposure_empirical_input(variant)),
                canonical,
            )
        claims = [
            research([{"domain": domain} for domain in EXPOSURE_DOMAINS] + [
                {"domain": PIGMENTATION_EMPIRICAL_DOMAINS[0]},
            ]),
            biological([{"domain": domain} for domain in EXPOSURE_DOMAINS]),
        ]
        specs = [("exposure-a", canonical, SCOPE), ("legacy-pigmentation", self.mixed_legacy_raw, SCOPE)]
        with tempfile.TemporaryDirectory() as first_dir, tempfile.TemporaryDirectory() as second_dir:
            first_request = self.write_request(first_dir, specs, claims)
            reversed_claims = copy.deepcopy(claims)
            for claim in reversed_claims:
                claim["requirements"].reverse()
            reversed_claims.reverse()
            second_request = self.write_request(second_dir, list(reversed(specs)), reversed_claims)
            first_report = compose_safety_evidence_ledger(first_request)
            first = encode_safety_evidence_ledger(first_report)
            second = encode_safety_evidence_ledger(compose_safety_evidence_ledger(second_request))
            self.assertEqual(first, second)
            self.assertTrue(first.endswith(b"\n"))
            self.assertEqual(json.loads(first)["schema_id"], SCHEMA_ID)
            for code in exposure_module.NONCLAIMS:
                self.assertIn(code, first_report["readiness"]["nonclaim_codes"])
            for limitation in ledger_module.ORGANISMAL_EXPOSURE_EMPIRICAL_LIMITATIONS:
                self.assertIn(limitation, first_report["limitations"])
            with mock.patch.object(ledger_module, "MAX_OUTPUT_BYTES", 24):
                with self.assertRaisesRegex(ValueError, "serialized bytes"):
                    encode_safety_evidence_ledger(first_report)
            with mock.patch.object(ledger_module, "MAX_REPORT_BYTES", 10):
                with self.assertRaisesRegex(ValueError, "1 to 10"):
                    compose_safety_evidence_ledger(first_request)

    def test_exposure_all_legacy_artifact_request_and_composed_hashes_are_preserved(self):
        legacy_pins = {
            "calibration.json": "e9c2321db31c112eca9b499bf7824860d4f850096e0a3d78925137bf546828f8",
            "chromatin_multiomic_empirical.json": "108f9eacf549265d397b01bd831f9b18761bae2712e240443c707f4f99f687ab",
            "clonal.json": "82b2c9a8d0c964e2362e370b4f4232cb1965a40bacbc982fb74fb81d71bca900",
            "clonal_spatial_empirical.json": "f82108b4c621b5702226181640dae464236b5a219598bcc72e7125a0ba51dc08",
            "epigenetic.json": "7737c956a50afce7331e3425ebe8099a1cc4ae764861c97c0cfef20547a613f5",
            "organismal_function_empirical.json": "619adaec0c36aa7063137aabc29d814be0073af075c13ea3420dd1770e572184",
            "pigmentation.json": "1917b36f776a3cd408e3776328f738724e587b3461d8f08a3a53c8a0d74adc9d",
            "pigmentation_empirical.json": "fc4fa2d0dcf4e984195234b177dfbd78a9b34d81402c333adec96d7e0e44c881",
            "request.json": "70c85766e50246e632600f6a1aa6e1fa5256a7ed087dd68195fe14bf2049e376",
            "request_chromatin_multiomic.json": "d365587a2a8fa240dd2e9c36052e2163c3696169dbeba3fceb47d1f69e148436",
            "request_organismal_function.json": "538f84287c4cbe1bf4310aed0cb9c57b749ad4f11e557106c1727a644c0670f9",
            "request_pigmentation_empirical.json": "a7bcbcbaba5d86e4a885a9baa37e9110ed46f9866f28775908d37708e59a6aaf",
            "spatial.json": "e9b97a266f557396252ca3f1b0c0092c185d0ad13197cabeb9944984c1cd1608",
        }
        self.assertEqual(len(legacy_pins), 13)
        for name, digest in legacy_pins.items():
            self.assertEqual(hashlib.sha256((EXAMPLE_DIR / name).read_bytes()).hexdigest(), digest, name)
        composed_pins = {
            "request.json": "ee91631f935e47c2722877b3bdfe7467bc09ecea72c13449d78aa2d02de358ac",
            "request_chromatin_multiomic.json": "69ed6d5f8eb50e6d0641c3f4f6d567fcb983a98d7eace7597c4796166f26b162",
            "request_organismal_function.json": "418cc80b58e6a38a8cc6b5feec22b995b8eaae2d9e83e7d7c76f21c23c00c71c",
            "request_pigmentation_empirical.json": "e1c97974a2f0bcb19fa61215cd9dd84c83dd87cb85f0d0747f7eae655e677c07",
        }
        for name, digest in composed_pins.items():
            report = compose_safety_evidence_ledger(EXAMPLE_DIR / name)
            output = encode_safety_evidence_ledger(report)
            self.assertEqual(output, encoded(report), name)
            self.assertEqual(hashlib.sha256(output).hexdigest(), digest, name)
            self.assertNotIn(b"organismal_exposure_empirical", output, name)

    def test_committed_exposure_artifact_request_cli_replay_no_clobber_and_exact_pins(self):
        request_path = EXAMPLE_DIR / "request_organismal_exposure.json"
        native_path = EXAMPLE_DIR / "organismal_exposure_empirical.json"
        native_raw = native_path.read_bytes()
        request_raw = request_path.read_bytes()
        self.assertEqual(len(native_raw), 33391)
        self.assertEqual(hashlib.sha256(native_raw).hexdigest(), "452f543d3d2b99ff6ba2e9e5d84c058e7e7a25aa9b1cf4754e6e42ac5e1c9070")
        self.assertEqual(len(request_raw), 2183)
        self.assertEqual(hashlib.sha256(request_raw).hexdigest(), "6f34cfe0ccac4f614db017f5173004016a821bcbaf078c8c9561d878263efc6a")
        self.assertEqual(native_raw, self.synthetic_raw)
        self.assertEqual(native_raw, self.committed_synthetic_raw)
        request_document = json.loads(request_raw)
        self.assertEqual(request_document["reports"][0]["bytes"], len(native_raw))
        self.assertEqual(request_document["reports"][0]["sha256"], hashlib.sha256(native_raw).hexdigest())
        for claim in request_document["claims"]:
            self.assertEqual({item["domain"] for item in claim["requirements"]}, set(EXPOSURE_DOMAINS))
            self.assertEqual(len(claim["requirements"]), 6)
        native_document = json.loads(native_raw, parse_float=Decimal)
        self.assertEqual(native_document["dataset_provenance"]["record_kind"], "synthetic")
        self.assertFalse(native_document["research_completeness"]["gate_passed_for_research_evidence"])
        self.assertTrue(all(gate["evidence_status"] == "not_assessed" for gate in native_document["evidence_gates"].values()))
        self.assertTrue(all(value is False for value in native_document["readiness"].values()))
        before = {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in EXAMPLE_DIR.glob("*.json")}
        with tempfile.TemporaryDirectory() as directory:
            outputs = []
            for name in ("first.json", "second.json"):
                target = Path(directory) / name
                with redirect_stdout(io.StringIO()) as stdout:
                    self.assertEqual(main([
                        "compose-safety-evidence-ledger", "--request", str(request_path), "--out", str(target),
                    ]), 0)
                    self.assertEqual(target.read_bytes(), stdout.getvalue().encode("utf-8"))
                outputs.append(target.read_bytes())
            self.assertEqual(outputs[0], outputs[1])
            self.assertEqual(len(outputs[0]), 101035)
            self.assertEqual(hashlib.sha256(outputs[0]).hexdigest(), "e9a59ae2e652d5f524af3382d846182e8d46913c8f674699785d31bc4dc2c374")
            report = json.loads(outputs[0], parse_float=Decimal)
            claims = {claim["claim_kind"]: claim for claim in report["claims"]}
            self.assertEqual(claims["research_evidence_completeness"]["status"], "blocked_missing")
            self.assertFalse(claims["research_evidence_completeness"]["claim_supported"])
            self.assertEqual(claims["biological_or_clinical"]["status"], "blocked_biological_or_clinical_nonclaim")
            self.assertTrue(all(item["status"] == "blocked_missing" for item in report["coverage"]))
            self.assertTrue(all(value is False for key, value in report["readiness"].items() if isinstance(value, bool)))
            self.assertEqual(report["sources"][0]["parameterization_status"], "not_assessed")
            self.assertFalse(report["composition"]["public_assessment_entrypoints_invoked"])
            self.assertFalse(report["composition"]["numerical_metrics_pooled"])
            original = outputs[0]
            with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught:
                main([
                    "compose-safety-evidence-ledger", "--request", str(request_path),
                    "--out", str(Path(directory) / "first.json"),
                ])
            self.assertEqual(caught.exception.code, 2)
            self.assertIn("append-only", stderr.getvalue())
            self.assertEqual(stdout.getvalue(), "")
            self.assertEqual((Path(directory) / "first.json").read_bytes(), original)
        after = {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in EXAMPLE_DIR.glob("*.json")}
        self.assertEqual(before, after)


class PigmentationEmpiricalLedgerChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        helpers = _load_test_vars("test_pigmentation_empirical")
        cls.pigmentation_helpers = helpers
        cls.complete_document = assess_pigmentation_evidence_input(
            {**helpers["measured_document"](), "scope_id": SCOPE}
        )
        cls.complete_raw = encode_pigmentation_evidence(cls.complete_document)
        cls.synthetic_document = json.loads(
            (TEST_DIR.parent / "examples" / "pigmentation_empirical_demo.json").read_text(encoding="utf-8")
        )
        cls.synthetic_raw = encode_pigmentation_evidence(
            assess_pigmentation_evidence_input(cls.synthetic_document)
        )

    def write_request(self, directory, report_specs, claims, *, ledger_id="test-pigmentation-ledger"):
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

    def measured_domain_ids(self):
        ids = {}
        for domain in PIGMENTATION_EMPIRICAL_DOMAINS:
            observations = [item for item in self.complete_document["observations"] if item["domain"] == domain]
            ids[domain] = (
                sorted({item["endpoint_id"] for item in observations})[0],
                sorted({item["unit_id"] for item in observations})[0],
                sorted({item["assay_id"] for item in observations})[0],
            )
        return ids

    def test_pigmentation_adapter_all_seven_domains_private_revalidation_and_exact_ids(self):
        ids = self.measured_domain_ids()
        requirements = []
        for domain in PIGMENTATION_EMPIRICAL_DOMAINS:
            endpoint_id, unit_id, assay_id = ids[domain]
            requirements.append({
                "domain": domain,
                "endpoint_ids": [endpoint_id],
                "unit_ids": [unit_id],
                "assay_ids": [assay_id],
            })
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("pigmentation-empirical-a", self.complete_raw, SCOPE)],
                [research(requirements), biological([{"domain": domain} for domain in PIGMENTATION_EMPIRICAL_DOMAINS])],
            )
            with (
                mock.patch.object(
                    ledger_module, "_validate_pigmentation_empirical_report",
                    wraps=ledger_module._validate_pigmentation_empirical_report,
                ) as private_validator,
                mock.patch(
                    "baseevidence.pigmentation_empirical._build_report",
                    wraps=pigmentation_empirical_module._build_report,
                ) as private_builder,
                mock.patch("baseevidence.pigmentation_empirical.assess_pigmentation_evidence_input") as assessor,
                mock.patch("baseevidence.pigmentation_dynamics.simulate_pigmentation_dynamics_input") as simulator,
                mock.patch("baseevidence.clonal_dynamics.simulate_clonal_dynamics_input") as clonal_simulator,
                mock.patch("baseevidence.epigenetic_calibration.calibrate_epigenetic_dynamics_input") as calibrator,
            ):
                report = compose_safety_evidence_ledger(request)
            private_validator.assert_called_once()
            private_builder.assert_not_called()
            for function in (assessor, simulator, clonal_simulator, calibrator):
                function.assert_not_called()
            source = report["sources"][0]
            self.assertEqual(source["schema_id"], "baseevidence-pigmentation-evidence/1")
            self.assertEqual({item["domain"] for item in source["native_domains"]}, set(PIGMENTATION_EMPIRICAL_DOMAINS))
            self.assertEqual(source["scope_provenance"], "declared_unverified")
            self.assertFalse(source["scope_authenticated"])
            self.assertEqual(source["model_class"], "human")
            self.assertEqual(source["target_tissue"]["tissue_kind"], "skin")
            self.assertEqual(source["target_site"]["site_id"], "site-skin")
            self.assertEqual(source["dataset_provenance"]["record_kind"], "measured")
            self.assertEqual(source["native_intervention_metadata"]["cell_delivery"], True)
            self.assertEqual(source["parameterization_status"], "measured_complete_for_research_evidence")
            self.assertEqual(source["native_research_completeness"]["maximum_positive_claim"], "eligible_for_scoped_human_review")
            inventory = source["native_identifier_inventory"]
            for domain in PIGMENTATION_EMPIRICAL_DOMAINS:
                endpoint_id, unit_id, assay_id = ids[domain]
                self.assertIn(endpoint_id, inventory["endpoint_ids"])
                self.assertIn(unit_id, inventory["unit_ids"])
                self.assertIn(assay_id, inventory["assay_ids"])
            self.assertIn("CLONE-1", inventory["clone_ids"])
            self.assertIn("region-1", inventory["region_ids"])
            self.assertIn("comp-skin", inventory["compartment_ids"])
            self.assertEqual(inventory["outcome_ids"], [])
            self.assertEqual(inventory["organ_ids"], [])
            self.assertTrue(all(item["status"] == "satisfied_measured_complete" for item in report["coverage"]))
            claims = {claim["claim_kind"]: claim for claim in report["claims"]}
            self.assertEqual(claims["research_evidence_completeness"]["status"], "eligible_for_scoped_human_review")
            self.assertTrue(claims["research_evidence_completeness"]["claim_supported"])
            self.assertEqual(claims["biological_or_clinical"]["status"], "blocked_biological_or_clinical_nonclaim")
            self.assertFalse(claims["biological_or_clinical"]["claim_supported"])
            self.assertFalse(report["composition"]["simulation_models_rerun"])
            self.assertFalse(report["composition"]["public_assessment_entrypoints_invoked"])
            self.assertTrue(report["composition"]["empirical_assessments_recomputed_for_native_validation"])
            self.assertFalse(report["composition"]["parameters_transferred"])
            self.assertFalse(report["composition"]["numerical_metrics_pooled"])
            self.assertTrue(all(value is False for value in source["native_readiness"].values()))
            self.assertEqual(source["native_claim_gates"], self.complete_document["biological_and_clinical_claim_gates"])
            self.assertEqual(source["native_inference_boundaries"], self.complete_document["inference_boundaries"])
            self.assertEqual(source["native_nonclaims"], self.complete_document["nonclaims"])
            self.assertEqual(source["native_resource_usage"], self.complete_document["resource_usage"])
            self.assertEqual(source["native_cross_domain_consistency"], self.complete_document["cross_domain_consistency"])
            self.assertIn("required_combinations", source["native_resource_usage"])
            self.assertIn("observation_lookups", source["native_resource_usage"])
            lookups = source["native_resource_usage"]["observation_lookups"]
            required_combinations = source["native_resource_usage"]["required_combinations"]
            self.assertEqual(lookups["limit"], pigmentation_empirical_module.MAX_OBSERVATION_LOOKUPS)
            self.assertEqual(lookups["used"], lookups["match_calls"])
            self.assertEqual(lookups["used"], sum(lookups["by_domain"].values()))
            self.assertEqual(set(lookups["by_domain"]), set(PIGMENTATION_EMPIRICAL_DOMAINS))
            self.assertEqual(lookups["used"], 480)
            self.assertEqual(lookups["match_calls"], 480)
            self.assertEqual(required_combinations["used"], 296)
            self.assertTrue(lookups["charged_before_bucket_materialization"])
            self.assertEqual(lookups["charge_scope"], "all _ObservationIndex.match calls before bucket access")
            self.assertNotIn("charged_before_match_materialization", lookups)
            self.assertTrue(required_combinations["charged_before_required_combination_match"])
            self.assertEqual(
                required_combinations["charge_scope"],
                "required-combination loops only; observation lookups are budgeted separately",
            )
            self.assertNotIn("charged_before_match_materialization", required_combinations)
            self.assertGreater(lookups["used"], required_combinations["used"])
            self.assertGreater(
                lookups["by_domain"][PIGMENTATION_EMPIRICAL_DOMAINS[6]],
                required_combinations["by_domain"][PIGMENTATION_EMPIRICAL_DOMAINS[6]],
            )
            self.assertEqual(lookups["bucket_limit"], 256)
            self.assertLessEqual(lookups["max_bucket_size"], 256)
            self.assertGreater(len(source["native_limitations"]), 1)
            domains = {item["domain"]: item for item in source["native_domains"]}
            for domain in PIGMENTATION_EMPIRICAL_DOMAINS:
                snapshot = domains[domain]["native_evidence_snapshot"]
                self.assertEqual(snapshot["summary"], self.complete_document["domain_summaries"][domain])
                self.assertEqual(
                    snapshot["native_observations"],
                    [item for item in self.complete_document["observations"] if item["domain"] == domain],
                )
            d2_summary = domains[PIGMENTATION_EMPIRICAL_DOMAINS[1]]["native_evidence_snapshot"]["summary"]
            self.assertIn("old_new_fraction_required", d2_summary)
            self.assertIn("old_new_claim_made", d2_summary)
            self.assertIn("required_compartments", d2_summary)
            self.assertEqual(domains[PIGMENTATION_EMPIRICAL_DOMAINS[1]]["identifier_inventory"]["compartment_ids"], ["comp-skin"])
            d3 = domains[PIGMENTATION_EMPIRICAL_DOMAINS[2]]
            self.assertEqual(d3["identifier_inventory"]["clone_ids"], ["CLONE-1", "CLONE-2"])
            self.assertEqual(d3["identifier_inventory"]["region_ids"], ["region-1", "region-2"])
            self.assertEqual(d3["identifier_inventory"]["compartment_ids"], ["comp-skin"])
            self.assertTrue(d3["native_evidence_snapshot"]["summary"]["clone_partition_observations"])
            self.assertIn("clone_registry_provenance", d3["native_evidence_snapshot"]["summary"])
            self.assertTrue(all(item["lod_bound_only"] for item in d3["native_evidence_snapshot"]["summary"]["clone_partition_observations"]))
            self.assertTrue(d3["native_evidence_snapshot"]["summary"]["spatial_region_observations"])
            self.assertTrue(d3["native_evidence_snapshot"]["native_observations"][0].get("clone_partition") is not None or any("clone_partition" in item for item in d3["native_evidence_snapshot"]["native_observations"]))
            d4 = domains[PIGMENTATION_EMPIRICAL_DOMAINS[3]]
            self.assertIn("direct_dna_damage", d4["native_evidence_snapshot"]["summary"]["required_role_ids"])
            self.assertIn("direct_tp53_or_oncogene_clonal_selection", d4["native_evidence_snapshot"]["summary"]["required_role_ids"])
            d5 = domains[PIGMENTATION_EMPIRICAL_DOMAINS[4]]
            self.assertEqual(d5["native_evidence_snapshot"]["summary"]["selected_subgate_id"], "pigmentation_evidence.tissue_specific_function.skin_barrier_photoprotection")
            self.assertIn("native_tissue_specific_function_subgates", d5["native_evidence_snapshot"])
            self.assertEqual(source["native_tissue_specific_function_subgates"]["active_subgate_id"], "pigmentation_evidence.tissue_specific_function.skin_barrier_photoprotection")
            self.assertTrue(source["native_tissue_specific_function_subgates"]["subgates"]["pigmentation_evidence.tissue_specific_function.skin_barrier_photoprotection"]["gate_passed_for_research_evidence"])
            for key, item in source["native_tissue_specific_function_subgates"]["subgates"].items():
                if key != source["native_tissue_specific_function_subgates"]["active_subgate_id"]:
                    self.assertEqual(item["evidence_status"], "not_applicable_target_tissue")
                    self.assertEqual(item["implementation_status"], "not_applicable_target_tissue")
            d6 = domains[PIGMENTATION_EMPIRICAL_DOMAINS[5]]
            self.assertEqual(d6["native_evidence_snapshot"]["summary"]["design_branch"], "human_cohort_or_paired")
            self.assertEqual(d6["native_evidence_snapshot"]["summary"]["surveillance_details"]["modality"], "human_clinical_surveillance")
            self.assertEqual(len(d6["native_evidence_snapshot"]["native_evidence_ledger"]["units"]), 4)
            d7 = domains[PIGMENTATION_EMPIRICAL_DOMAINS[6]]
            d7_summary = d7["native_evidence_snapshot"]["summary"]
            self.assertEqual(d7_summary["scheduled_post_withdrawal_times"], [84.0, 112.0])
            self.assertEqual(d7_summary["washout_completion_time_units"], 84)
            self.assertEqual(d7_summary["primary_persistence_horizon_time_units"], 56)
            self.assertTrue(d7_summary["withdrawal_metadata"]["applicable"])
            self.assertEqual(d7_summary["attrition_accounting"]["arms"][0]["completers"], 2)
            self.assertEqual(d7_summary["common_completer_rule"], "identical_measured_completer_subsets_required_across_all_endpoints")
            self.assertTrue(d7_summary["survivor_subsets_by_arm_role"])
            self.assertIn("survivor_subsets_by_arm_endpoint", d7_summary)
            self.assertIn("required_mapped_endpoint_pairs", d7_summary)
            self.assertIn("visible_outcome_summary", d7_summary)
            self.assertEqual(d7_summary["visible_outcome_summary"]["valid_outcomes_are_visible_not_blocking"], True)
            self.assertTrue(d7_summary["primary_endpoint_map"])
            self.assertTrue(d7_summary["clone_registry_provenance"])
            self.assertTrue(all(item["lod_bound_only"] for item in d7_summary["clone_partition_observations"]))
            self.assertEqual(d7["native_evidence_snapshot"]["native_evidence_ledger"]["status"], "sufficient_for_research_evidence")
            self.assertEqual(source["native_comparison_direction"], "independent_unit_native_pigmentation_evidence_accounting_no_simulator_proxy_or_cross_scope_substitution")
            self.assertIn("Per-domain, per-arm, per-independent-unit", source["native_comparison_basis"])
            self.assertIn("separate native states", source["native_state_semantics"])
            self.assertNotIn(str(Path(directory).resolve()), json.dumps(source))

    def test_pigmentation_exact_ids_gaps_kind_restrictions_and_wording(self):
        d1 = PIGMENTATION_EMPIRICAL_DOMAINS[0]
        with tempfile.TemporaryDirectory() as directory:
            requirement = {
                "domain": d1,
                "endpoint_ids": ["ep-color", "missing-endpoint"],
                "unit_ids": ["u1", "missing-unit"],
                "assay_ids": ["assay-color", "missing-assay"],
            }
            request = self.write_request(
                directory, [("pigmentation-a", self.complete_raw, SCOPE)], [research([requirement])]
            )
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
            reason_text = " ".join(coverage["blocking_reasons"])
            self.assertNotIn("region/locus/axis", reason_text)
            self.assertIn("endpoint/unit/assay", reason_text)
        ids = self.measured_domain_ids()
        d7 = PIGMENTATION_EMPIRICAL_DOMAINS[6]
        with tempfile.TemporaryDirectory() as directory:
            endpoint_id, unit_id, assay_id = ids[d7]
            request = self.write_request(
                directory,
                [("pigmentation-a", self.complete_raw, SCOPE)],
                [research([{"domain": d7, "endpoint_ids": [endpoint_id], "unit_ids": [unit_id], "assay_ids": [assay_id]}])],
            )
            self.assertEqual(compose_safety_evidence_ledger(request)["coverage"][0]["status"], "satisfied_measured_complete")
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("pigmentation-a", self.complete_raw, SCOPE)],
                [research([{"domain": PIGMENTATION_EMPIRICAL_DOMAINS[2], "region_ids": ["region-1"]}])],
            )
            self.assertEqual(compose_safety_evidence_ledger(request)["coverage"][0]["status"], "satisfied_measured_complete")
        for requirement in (
            {"domain": d1, "outcome_ids": ["TEST-outcome"]},
            {"domain": d1, "organ_ids": ["TEST-organ"]},
            {"domain": d1, "feature_ids": ["TEST-feature"]},
            {"domain": d1, "cell_type_ids": ["TEST-cell"]},
            {"domain": d1, "perturbation_ids": ["TEST-perturbation"]},
            {"domain": "clonal_dynamics.model_output", "endpoint_ids": ["ep-color"]},
        ):
            with tempfile.TemporaryDirectory() as directory:
                request = self.write_request(
                    directory, [("pigmentation-a", self.complete_raw, SCOPE)], [research([requirement])]
                )
                with self.subTest(requirement=requirement), self.assertRaises(ValueError):
                    compose_safety_evidence_ledger(request)
        with tempfile.TemporaryDirectory() as directory:
            requirement = {"domain": d1, "endpoint_ids": ["ep-color", "ep-color"]}
            request = self.write_request(
                directory, [("pigmentation-a", self.complete_raw, SCOPE)], [research([requirement])]
            )
            with self.assertRaises(ValueError):
                compose_safety_evidence_ledger(request)

    def test_pigmentation_native_report_forgery_scope_status_and_pin_handling(self):
        domain = PIGMENTATION_EMPIRICAL_DOMAINS[0]
        cases = []
        forged = copy.deepcopy(self.complete_document)
        forged["evidence_gates"][domain]["gate_passed_for_research_evidence"] = False
        cases.append(("gate", forged))
        forged = copy.deepcopy(self.complete_document)
        forged["evidence_gates"][domain]["evidence_status"] = "synthetic_only"
        cases.append(("gate status", forged))
        forged = copy.deepcopy(self.complete_document)
        forged["domain_summaries"][domain]["independent_unit_count"] = 999
        cases.append(("summary count", forged))
        forged = copy.deepcopy(self.complete_document)
        forged["readiness"]["clinical_ready"] = True
        cases.append(("readiness", forged))
        forged = copy.deepcopy(self.complete_document)
        forged["observations"][0]["direct_empirical"] = False
        cases.append(("directness", forged))
        forged = copy.deepcopy(self.complete_document)
        forged["evidence_ledger"]["visible_color_phenotype"]["status"] = "insufficient"
        cases.append(("ledger status", forged))
        forged = copy.deepcopy(self.complete_document)
        forged["domain_summaries"][PIGMENTATION_EMPIRICAL_DOMAINS[6]]["survivor_subsets_by_arm_role"]["arm-treated|direct_tewl"] = ["u1"]
        cases.append(("d7 survivor map", forged))
        forged = copy.deepcopy(self.complete_document)
        forged["domain_summaries"][PIGMENTATION_EMPIRICAL_DOMAINS[6]]["visible_outcome_summary"]["arm_counts"][0]["nonresponse"] = 1
        cases.append(("d7 visible outcome summary", forged))
        forged = copy.deepcopy(self.complete_document)
        forged["resource_usage"]["required_combinations"]["used"] += 1
        cases.append(("resource usage", forged))
        forged = copy.deepcopy(self.complete_document)
        forged["resource_usage"]["observation_lookups"]["used"] += 1
        cases.append(("observation lookup used", forged))
        forged = copy.deepcopy(self.complete_document)
        forged["resource_usage"]["observation_lookups"]["match_calls"] += 1
        cases.append(("observation lookup match calls", forged))
        forged = copy.deepcopy(self.complete_document)
        forged["resource_usage"]["observation_lookups"]["by_domain"][PIGMENTATION_EMPIRICAL_DOMAINS[0]] += 1
        cases.append(("observation lookup by_domain", forged))
        forged = copy.deepcopy(self.complete_document)
        forged["resource_usage"]["observation_lookups"]["limit"] += 1
        cases.append(("observation lookup limit", forged))
        forged = copy.deepcopy(self.complete_document)
        forged["resource_usage"]["observation_lookups"]["charged_before_bucket_materialization"] = False
        cases.append(("observation lookup charge flag", forged))
        forged = copy.deepcopy(self.complete_document)
        forged["resource_usage"]["observation_lookups"]["charge_scope"] = "required matches only"
        cases.append(("observation lookup charge scope", forged))
        forged = copy.deepcopy(self.complete_document)
        forged["resource_usage"]["observation_lookups"]["charged_before_match_materialization"] = True
        cases.append(("ambiguous legacy lookup flag", forged))
        forged = copy.deepcopy(self.complete_document)
        forged["resource_usage"]["required_combinations"]["charged_before_required_combination_match"] = False
        cases.append(("required combination charge flag", forged))
        forged = copy.deepcopy(self.complete_document)
        forged["resource_usage"]["required_combinations"]["charge_scope"] = "all observation match calls"
        cases.append(("required combination charge scope", forged))
        for name, document in cases:
            raw = encode_pigmentation_evidence(document)
            with self.subTest(name=name), tempfile.TemporaryDirectory() as directory:
                request = self.write_request(
                    directory, [("pigmentation-forged", raw, SCOPE)], [research([{"domain": domain}])]
                )
                with self.assertRaises(ValueError):
                    compose_safety_evidence_ledger(request)
        for field, value in (
            ("analysis_kind", "wrong_kind"),
            ("research_only", False),
            ("scope_provenance", "authenticated"),
            ("scope_authenticated", True),
            ("biological_validation_status", "validated"),
        ):
            document = copy.deepcopy(self.complete_document)
            document[field] = value
            raw = encode_pigmentation_evidence(document)
            with self.subTest(identity_field=field), tempfile.TemporaryDirectory() as directory:
                request = self.write_request(
                    directory, [("pigmentation-identity", raw, SCOPE)], [research([{"domain": domain}])]
                )
                with self.assertRaisesRegex(ValueError, "inconsistent pigmentation empirical identity"):
                    compose_safety_evidence_ledger(request)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("pigmentation-scope", self.complete_raw, "different-scope")],
                [research([{"domain": domain}], scope="different-scope")],
            )
            with self.assertRaisesRegex(ValueError, "scope_id does not match"):
                compose_safety_evidence_ledger(request)
        with tempfile.TemporaryDirectory() as directory:
            raw = self.complete_raw + b"\n"
            root = Path(directory)
            (root / "pigmentation-pin.json").write_bytes(raw)
            request_document = {
                "schema_id": INPUT_SCHEMA_ID,
                "ledger_id": "test-pin",
                "reports": [{
                    "source_id": "pigmentation-pin",
                    "path": "pigmentation-pin.json",
                    "bytes": len(self.complete_raw),
                    "sha256": hashlib.sha256(self.complete_raw).hexdigest(),
                    "scope_id": SCOPE,
                }],
                "claims": [research([{"domain": domain}])],
            }
            request = root / "request.json"
            request.write_bytes(encoded(request_document))
            with self.assertRaises(ValueError):
                compose_safety_evidence_ledger(request)

    def test_pigmentation_mixed_provenance_and_duplicate_contradictory_sources(self):
        helpers = self.pigmentation_helpers
        domain = PIGMENTATION_EMPIRICAL_DOMAINS[0]

        def raw_for(document):
            document = copy.deepcopy(document)
            document["scope_id"] = SCOPE
            return encode_pigmentation_evidence(assess_pigmentation_evidence_input(document))

        document = helpers["measured_document"]()
        target = next(item for item in document["observations"] if item["domain"] == domain and item["endpoint_id"] == "ep-color")
        target["provenance"] = helpers["provenance"]("synthetic")
        mixed_raw = raw_for(document)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("pigmentation-mixed", mixed_raw, SCOPE)],
                [research([{"domain": domain, "endpoint_ids": ["ep-color"]}])],
            )
            report = compose_safety_evidence_ledger(request)
            coverage = report["coverage"][0]
            self.assertEqual(coverage["status"], "blocked_synthetic")
            self.assertIn("native_identifier_synthetic", coverage["blocking_codes"])
            self.assertTrue(any(item["status"] == "synthetic_declared" for item in coverage["native_identifier_statuses"]))
            native_domain = next(item for item in report["sources"][0]["native_domains"] if item["domain"] == domain)
            self.assertTrue(any(item["empirical_status"] == "synthetic_declared" for item in native_domain["native_evidence_snapshot"]["native_observation_assessments"]))
            self.assertNotEqual(report["claims"][0]["status"], "eligible_for_scoped_human_review")
        document = helpers["measured_document"]()
        unit = next(item for item in document["independent_units"] if item["unit_id"] == "u1")
        unit["provenance"] = helpers["provenance"]("synthetic")
        unit_raw = raw_for(document)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("pigmentation-unit-synthetic", unit_raw, SCOPE)],
                [research([{"domain": domain, "unit_ids": ["u1"]}])],
            )
            report = compose_safety_evidence_ledger(request)
            coverage = report["coverage"][0]
            self.assertEqual(coverage["status"], "blocked_synthetic")
            self.assertIn("native_identifier_synthetic", coverage["blocking_codes"])
            self.assertTrue(any(item["id_kind"] == "unit_id" and item["id"] == "u1" and item["status"] == "synthetic_declared" for item in coverage["native_identifier_statuses"]))
            native_domain = next(item for item in report["sources"][0]["native_domains"] if item["domain"] == domain)
            self.assertTrue(any(item["empirical_status"] == "synthetic_declared" for item in native_domain["native_evidence_snapshot"]["native_independent_unit_assessments"]))
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("pigmentation-a", self.complete_raw, SCOPE), ("pigmentation-b", self.complete_raw, SCOPE)],
                [research([{"domain": domain}])],
            )
            report = compose_safety_evidence_ledger(request)
            self.assertEqual(report["coverage"][0]["status"], "blocked_ambiguous")
            self.assertEqual(report["conflicts"][0]["kind"], "ambiguous_duplicate_source_coverage")
            self.assertNotEqual(report["claims"][0]["status"], "eligible_for_scoped_human_review")
        document = helpers["measured_document"]()
        document["scope_id"] = SCOPE
        document["evidence_ledger"]["visible_color_phenotype"]["status"] = "insufficient"
        insufficient_raw = encode_pigmentation_evidence(assess_pigmentation_evidence_input(document))
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("pigmentation-complete", self.complete_raw, SCOPE), ("pigmentation-insufficient", insufficient_raw, SCOPE)],
                [research([{"domain": domain}])],
            )
            report = compose_safety_evidence_ledger(request)
            self.assertEqual(report["conflicts"][0]["kind"], "unresolved_evidence_status_conflict")
            self.assertEqual(report["coverage"][0]["status"], "blocked_contradictory")
            self.assertEqual(report["claims"][0]["status"], "blocked_contradictory")

    def test_pigmentation_recursive_order_replay_determinism(self):
        helpers = self.pigmentation_helpers
        document = helpers["measured_document"]()
        document["scope_id"] = SCOPE
        variants = (
            document,
            helpers["permute_object_keys"](document),
            helpers["reverse_arrays"](helpers["permute_object_keys"](document, reverse=True)),
        )
        native_raws = [
            encode_pigmentation_evidence(assess_pigmentation_evidence_input(variant)) for variant in variants
        ]
        self.assertTrue(all(raw == native_raws[0] for raw in native_raws[1:]))
        requirements = [{"domain": domain} for domain in PIGMENTATION_EMPIRICAL_DOMAINS]
        ledger_raws = []
        for raw in native_raws:
            with tempfile.TemporaryDirectory() as directory:
                request = self.write_request(
                    directory,
                    [("pigmentation-order", raw, SCOPE)],
                    [research(requirements), biological([{"domain": PIGMENTATION_EMPIRICAL_DOMAINS[0]}])],
                )
                ledger_raws.append(encode_safety_evidence_ledger(compose_safety_evidence_ledger(request)))
        self.assertTrue(all(raw == ledger_raws[0] for raw in ledger_raws[1:]))
        report = json.loads(ledger_raws[0])
        claims = {claim["claim_kind"]: claim for claim in report["claims"]}
        self.assertEqual(claims["research_evidence_completeness"]["status"], "eligible_for_scoped_human_review")
        self.assertEqual(claims["biological_or_clinical"]["status"], "blocked_biological_or_clinical_nonclaim")

    def test_pigmentation_request_resource_cap_nested_fuzz_cross_schema_noncomposition(self):
        d1 = PIGMENTATION_EMPIRICAL_DOMAINS[0]
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("pigmentation-a", self.complete_raw, SCOPE)],
                [research([{"domain": d1, "endpoint_ids": ["one", "two"]}])],
            )
            with mock.patch.object(ledger_module, "MAX_IDS_PER_KIND", 1), self.assertRaisesRegex(ValueError, "exceeds 1 entries"):
                compose_safety_evidence_ledger(request)
        for index, (field, value) in enumerate((("endpoint_id", []), ("assay_id", None), ("unit_id", []), ("domain", []))):
            document = copy.deepcopy(self.complete_document)
            document["observations"][0][field] = value
            raw = encode_pigmentation_evidence(document)
            with self.subTest(field=field, value=value), tempfile.TemporaryDirectory() as directory:
                request = self.write_request(
                    directory, [("pigmentation-fuzz", raw, SCOPE)], [research([{"domain": d1}])]
                )
                with self.assertRaises(ValueError):
                    compose_safety_evidence_ledger(request)
                target = Path(directory) / "absent" / "ledger.json"
                with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught:
                    main(["compose-safety-evidence-ledger", "--request", str(request), "--out", str(target)])
                self.assertEqual(caught.exception.code, 2)
                self.assertEqual(stdout.getvalue(), "")
                self.assertNotIn("Traceback", stderr.getvalue())
                self.assertFalse(target.exists())
        with tempfile.TemporaryDirectory() as directory:
            legacy_raw = (EXAMPLE_DIR / "pigmentation.json").read_bytes()
            request = self.write_request(
                directory,
                [("pigmentation-empirical", self.complete_raw, SCOPE), ("pigmentation-legacy", legacy_raw, SCOPE)],
                [research([
                    {"domain": d1},
                    {"domain": "pigmentation_dynamics.oncogenic_outcomes"},
                ])],
            )
            report = compose_safety_evidence_ledger(request)
            self.assertEqual(len(report["compatibilities"]), 1)
            codes = set(report["compatibilities"][0]["incompatibility_codes"])
            self.assertTrue({
                "empirical_pigmentation_not_simulator_or_proxy_substitute",
                "visible_color_vs_melanin_non_substitution",
                "skin_hair_iris_and_human_animal_non_transfer",
                "genomic_chromatin_vs_oncogenic_outcome_non_substitution",
                "post_withdrawal_measurement_vs_normalized_pigment_pool_persistence",
            } <= codes)
            self.assertFalse(report["compatibilities"][0]["numerical_pooling_authorized"])
            self.assertFalse(report["compatibilities"][0]["parameter_transfer_authorized"])
            self.assertEqual(len({item["compatibility_id"] for item in report["compatibilities"]}), len(report["compatibilities"]))

    def test_pigmentation_valid_outcome_and_animal_hazard_snapshots(self):
        helpers = self.pigmentation_helpers
        all_requirements = [{"domain": domain} for domain in PIGMENTATION_EMPIRICAL_DOMAINS]
        for flag in ("nonresponse", "rebound", "loss_of_effect"):
            with self.subTest(outcome=flag), tempfile.TemporaryDirectory() as directory:
                document = helpers["measured_document"]()
                document["scope_id"] = SCOPE
                helpers["d7_unit_row"](document, "u1", "arm-treated")[flag] = True
                helpers["d7_arm_row"](document, "arm-treated")[flag] = 1
                native_report = assess_pigmentation_evidence_input(document)
                self.assertTrue(all(gate["gate_passed_for_research_evidence"] for gate in native_report["evidence_gates"].values()))
                self.assertTrue(all(value is False for value in native_report["readiness"].values()))
                raw = encode_pigmentation_evidence(native_report)
                request = self.write_request(
                    directory,
                    [(f"pigmentation-outcome-{flag}", raw, SCOPE)],
                    [research(all_requirements), biological([{"domain": PIGMENTATION_EMPIRICAL_DOMAINS[6]}])],
                )
                report = compose_safety_evidence_ledger(request)
                self.assertTrue(all(item["status"] == "satisfied_measured_complete" for item in report["coverage"]))
                claims = {claim["claim_kind"]: claim for claim in report["claims"]}
                self.assertEqual(claims["research_evidence_completeness"]["status"], "eligible_for_scoped_human_review")
                self.assertEqual(claims["biological_or_clinical"]["status"], "blocked_biological_or_clinical_nonclaim")
                source = report["sources"][0]
                self.assertTrue(all(value is False for value in source["native_readiness"].values()))
                self.assertFalse(report["readiness"]["clinical_ready"])
                self.assertEqual(source["native_resource_usage"], native_report["resource_usage"])
                d7 = next(
                    item for item in source["native_domains"]
                    if item["domain"] == PIGMENTATION_EMPIRICAL_DOMAINS[6]
                )["native_evidence_snapshot"]["summary"]
                arm_counts = {item["arm_id"]: item for item in d7["visible_outcome_summary"]["arm_counts"]}
                self.assertEqual(arm_counts["arm-treated"][flag], 1)
                self.assertTrue(any(
                    item["arm_id"] == "arm-treated" and item["unit_id"] == "u1" and item[flag] is True
                    for item in d7["visible_outcome_summary"]["unit_outcomes"]
                ))
        with tempfile.TemporaryDirectory() as directory:
            animal_document = {**helpers["animal_skin_document"](), "scope_id": SCOPE}
            native_report = assess_pigmentation_evidence_input(animal_document)
            raw = encode_pigmentation_evidence(native_report)
            request = self.write_request(
                directory, [("pigmentation-animal-hazard", raw, SCOPE)], [research(all_requirements)]
            )
            report = compose_safety_evidence_ledger(request)
            self.assertTrue(all(item["status"] == "satisfied_measured_complete" for item in report["coverage"]))
            source = report["sources"][0]
            domains = {item["domain"]: item for item in source["native_domains"]}
            d6 = domains[PIGMENTATION_EMPIRICAL_DOMAINS[5]]["native_evidence_snapshot"]
            self.assertEqual(d6["summary"]["hazard_control_arm_ids"], ["arm-hazard"])
            self.assertTrue(d6["summary"]["hazard_control_assessments"])
            self.assertEqual(d6["summary"]["hazard_control_assessments"][0]["reference_status"], "informative_positive")
            self.assertTrue(d6["summary"]["hazard_control_assessments"][0]["expected_lesion_confirmed"])
            outcome = d6["summary"]["hazard_control_outcomes"][0]
            self.assertEqual(outcome["reference_status"], "informative_positive")
            self.assertTrue(outcome["expected_lesion_confirmed_in_pathology"])
            self.assertTrue(any(
                finding["present"] is True and finding["histopathologic_confirmation"] == "confirmed"
                for finding in outcome["hazard_final_findings"]
            ))
            self.assertEqual(len(d6["summary"]["arm_accounting"]), 3)
            self.assertIn("hazard_control_assessments", d6["native_evidence_ledger"])
            self.assertTrue(d6["native_evidence_ledger"]["hazard_control_assessments"][0]["expected_lesion_confirmed"])
            self.assertEqual(d6["summary"], native_report["domain_summaries"][PIGMENTATION_EMPIRICAL_DOMAINS[5]])
            self.assertTrue(any(
                row.get("dosed") is False
                for row in d6["native_evidence_ledger"]["units"] if row.get("arm_id") == "arm-vehicle"
            ))
            d4 = domains[PIGMENTATION_EMPIRICAL_DOMAINS[3]]["native_evidence_snapshot"]["summary"]
            self.assertEqual(
                {item["role"] for item in d4["off_target_bounds"]},
                {
                    "direct_off_target_sequence_outcome",
                    "direct_locus_specific_chromatin_off_target",
                    "direct_repeat_heterochromatin_off_target",
                },
            )
            for item in d4["off_target_bounds"]:
                self.assertEqual(item["callable_fraction"], 0.90)
                self.assertEqual(item["lod"], 0.001)
                self.assertEqual(item["lod_unit"], "fraction")
                self.assertFalse(item["off_target_free_claim_supported"])
            self.assertEqual(source["native_resource_usage"], native_report["resource_usage"])
            forged = copy.deepcopy(native_report)
            forged["domain_summaries"][PIGMENTATION_EMPIRICAL_DOMAINS[5]]["hazard_control_outcomes"][0]["reference_status"] = "hollow"
            forged_raw = encode_pigmentation_evidence(forged)
        with tempfile.TemporaryDirectory() as forged_directory:
            forged_request = self.write_request(
                forged_directory,
                [("pigmentation-animal-forged", forged_raw, SCOPE)],
                [research(all_requirements)],
            )
            with self.assertRaises(ValueError):
                compose_safety_evidence_ledger(forged_request)

    def test_pigmentation_coverage_eligibility_proxy_units_qc_only_and_schema_guards(self):
        helpers = self.pigmentation_helpers
        d1 = PIGMENTATION_EMPIRICAL_DOMAINS[0]
        d5 = PIGMENTATION_EMPIRICAL_DOMAINS[4]

        def coverage_for(document, requirement):
            raw = encode_pigmentation_evidence(assess_pigmentation_evidence_input({**document, "scope_id": SCOPE}))
            with tempfile.TemporaryDirectory() as directory:
                request = self.write_request(
                    directory,
                    [("pigmentation-coverage", raw, SCOPE)],
                    [research([requirement])],
                )
                report = compose_safety_evidence_ledger(request)
            return report["coverage"][0], report

        # D1 melanin_index proxy endpoint plus an assay with no required QC.
        document = helpers["measured_document"]()
        base_assay = next(item for item in document["assays"] if item["assay_id"] == "assay-color")
        proxy_assay = copy.deepcopy(base_assay)
        proxy_assay["assay_id"] = "assay-d1-proxy"
        proxy_assay["description"] = "TEST-ONLY proxy assay without required QC"
        document["assays"].append(proxy_assay)
        document["endpoints"].append({
            "endpoint_id": "ep-d1-proxy", "domain": d1, "role": "melanin_index",
            "site_id": "site-skin", "compartment_id": "comp-skin",
            "description": "TEST-ONLY melanin index proxy endpoint",
        })
        document["observations"].append({
            "observation_id": "obs-d1-proxy-u1-baseline",
            "domain": d1, "endpoint_id": "ep-d1-proxy", "assay_id": "assay-d1-proxy",
            "unit_id": "u1", "arm_id": "arm-treated", "site_id": "site-skin", "compartment_id": "comp-skin",
            "phase": "baseline", "measurement_kind": "baseline_visible_color", "time": 0.0,
            "status": "measured", "provenance": helpers["provenance"](),
            "direct_empirical": True, "direct_measurement": True,
            "native_unit": "CIELAB_D65_10deg", "specimen_context": "in_vivo_target_site",
            "color_values": {"L": 60, "a": 10, "b": 18},
        })
        coverage, report = coverage_for(
            document,
            {"domain": d1, "endpoint_ids": ["ep-d1-proxy"], "unit_ids": ["u1"], "assay_ids": ["assay-d1-proxy"]},
        )
        self.assertNotEqual(coverage["status"], "satisfied_measured_complete")
        self.assertEqual(coverage["status"], "blocked_insufficient")
        self.assertEqual(coverage["coverage_status"], "insufficient")
        self.assertEqual(coverage["missing_endpoint_ids"], [])
        self.assertEqual(coverage["missing_assay_ids"], [])
        self.assertEqual(coverage["missing_unit_ids"], [])
        self.assertEqual(
            coverage["blocking_codes"],
            [
                "assay_required_qc_not_passed",
                "assay_role_not_gate_required",
                "endpoint_assay_not_gate_eligible",
                "endpoint_role_not_gate_required",
            ],
        )
        self.assertFalse(report["claims"][0]["claim_supported"])
        proxy_statuses = [
            item for item in coverage["native_identifier_statuses"] if item["id"] in ("ep-d1-proxy", "assay-d1-proxy")
        ]
        self.assertTrue(proxy_statuses)
        self.assertTrue(all(item["status"] == "measured_declared" for item in proxy_statuses))
        self.assertTrue(all(item["native_empirical_status"] == "measured_declared" for item in proxy_statuses))
        self.assertTrue(all(item["coverage_eligible"] is False for item in proxy_statuses))

        # Skin report with an extra hair-function D5 endpoint: native D5 gate still passes,
        # but the hair-subgate role is not selected for skin.
        document = helpers["measured_document"]()
        document["endpoints"].append({
            "endpoint_id": "ep-d5-hair-extra", "domain": d5, "role": "direct_hair_fiber_growth_rate",
            "site_id": "site-skin", "compartment_id": "comp-skin",
            "description": "TEST-ONLY hair-function endpoint on a skin report",
        })
        document["observations"].append({
            "observation_id": "obs-d5-hair-extra-u1-baseline", "domain": d5,
            "endpoint_id": "ep-d5-hair-extra", "assay_id": "assay-d5-tewl",
            "unit_id": "u1", "arm_id": "arm-treated", "site_id": "site-skin", "compartment_id": "comp-skin",
            "phase": "baseline", "measurement_kind": "baseline_measurement", "time": 0.0,
            "status": "measured", "provenance": helpers["provenance"](),
            "direct_empirical": True, "direct_measurement": True,
            "native_unit": "mm/day", "specimen_context": "in_vivo_target_site", "native_value": 0.4,
        })
        coverage, report = coverage_for(document, {"domain": d5, "endpoint_ids": ["ep-d5-hair-extra"]})
        self.assertEqual(coverage["status"], "blocked_insufficient")
        self.assertEqual(coverage["coverage_status"], "insufficient")
        self.assertEqual(coverage["missing_endpoint_ids"], [])
        self.assertEqual(coverage["blocking_codes"], ["endpoint_role_not_gate_required"])
        self.assertFalse(report["claims"][0]["claim_supported"])

        # Observed hazard-arm unit on D1 is inventoried (no false missing gap) but cannot
        # satisfy selected-domain D1 coverage.
        document = helpers["animal_skin_document"]()
        coverage, report = coverage_for(document, {"domain": d1, "unit_ids": ["u5"]})
        self.assertEqual(coverage["status"], "blocked_insufficient")
        self.assertEqual(coverage["coverage_status"], "insufficient")
        self.assertEqual(coverage["missing_unit_ids"], [])
        self.assertEqual(coverage["blocking_codes"], ["unit_or_arm_not_gate_selected"])
        self.assertFalse(report["claims"][0]["claim_supported"])
        unit_statuses = [item for item in coverage["native_identifier_statuses"] if item["id"] == "u5"]
        self.assertTrue(unit_statuses)
        self.assertTrue(all(item["native_empirical_status"] == "measured_declared" for item in unit_statuses))
        self.assertTrue(all(item["coverage_eligible"] is False for item in unit_statuses))

        # QC-only registered D1 assay: inventoried with native QC status, not missing,
        # but coverage is not_assessed for measurement and not satisfied by QC alone.
        document = helpers["measured_document"]()
        qc_only_assay = copy.deepcopy(base_assay)
        qc_only_assay["assay_id"] = "assay-d1-qc-only"
        qc_only_assay["description"] = "TEST-ONLY registered D1 assay with QC only"
        document["assays"].append(qc_only_assay)
        base_qc = next(item for item in document["qc_records"] if item["assay_id"] == "assay-color")
        qc_only_record = copy.deepcopy(base_qc)
        qc_only_record["qc_id"] = "qc-d1-qc-only"
        qc_only_record["assay_id"] = "assay-d1-qc-only"
        document["qc_records"].append(qc_only_record)
        coverage, report = coverage_for(document, {"domain": d1, "assay_ids": ["assay-d1-qc-only"]})
        self.assertEqual(coverage["status"], "blocked_insufficient")
        self.assertEqual(coverage["coverage_status"], "not_assessed")
        self.assertEqual(coverage["missing_assay_ids"], [])
        self.assertEqual(coverage["blocking_codes"], ["assay_qc_only_not_measurement"])
        self.assertFalse(report["claims"][0]["claim_supported"])
        assay_statuses = [item for item in coverage["native_identifier_statuses"] if item["id"] == "assay-d1-qc-only"]
        self.assertTrue(assay_statuses)
        self.assertTrue(all(item["native_empirical_status"] == "measured_declared" for item in assay_statuses))
        self.assertTrue(all(item["coverage_eligible"] is False for item in assay_statuses))
        self.assertTrue(all(item["coverage_status"] == "not_assessed" for item in assay_statuses))

        # Valid selected direct endpoint/unit/assay with required passing QC still satisfy.
        coverage, report = coverage_for(
            helpers["measured_document"](),
            {"domain": d1, "endpoint_ids": ["ep-color"], "unit_ids": ["u1"], "assay_ids": ["assay-color"]},
        )
        self.assertEqual(coverage["status"], "satisfied_measured_complete")
        self.assertEqual(coverage["coverage_status"], "measured_complete")
        self.assertEqual(coverage["missing_endpoint_ids"], [])
        self.assertEqual(coverage["missing_unit_ids"], [])
        self.assertEqual(coverage["missing_assay_ids"], [])
        self.assertTrue(report["claims"][0]["claim_supported"])

        # schema_id and requirement domain must be strings before set membership.
        for bad_schema in ([], {}):
            document = copy.deepcopy(self.complete_document)
            document["schema_id"] = bad_schema
            raw = encode_pigmentation_evidence(document)
            with self.subTest(bad_schema=bad_schema), tempfile.TemporaryDirectory() as directory:
                request = self.write_request(
                    directory, [("bad-schema", raw, SCOPE)], [research([{"domain": d1}])]
                )
                with self.assertRaisesRegex(ValueError, "unsupported report schema_id"):
                    compose_safety_evidence_ledger(request)
                target = Path(directory) / "out.json"
                with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught:
                    main(["compose-safety-evidence-ledger", "--request", str(request), "--out", str(target)])
                self.assertEqual(caught.exception.code, 2)
                self.assertEqual(stdout.getvalue(), "")
                self.assertNotIn("Traceback", stderr.getvalue())
                self.assertIn("unsupported report schema_id", stderr.getvalue())
                self.assertFalse(target.exists())
        for bad_domain in ([], {}):
            with self.subTest(bad_domain=bad_domain), tempfile.TemporaryDirectory() as directory:
                request = self.write_request(
                    directory,
                    [("pigmentation-a", self.complete_raw, SCOPE)],
                    [research([{"domain": bad_domain}])],
                )
                with self.assertRaisesRegex(ValueError, "unsupported native domain"):
                    compose_safety_evidence_ledger(request)
                target = Path(directory) / "out.json"
                with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught:
                    main(["compose-safety-evidence-ledger", "--request", str(request), "--out", str(target)])
                self.assertEqual(caught.exception.code, 2)
                self.assertEqual(stdout.getvalue(), "")
                self.assertNotIn("Traceback", stderr.getvalue())
                self.assertIn("unsupported native domain", stderr.getvalue())
                self.assertFalse(target.exists())

    def test_pigmentation_endpoint_coverage_eligibility_occurrences_and_controls(self):
        helpers = self.pigmentation_helpers
        d2 = PIGMENTATION_EMPIRICAL_DOMAINS[1]
        d6 = PIGMENTATION_EMPIRICAL_DOMAINS[5]

        def coverage_for(document, requirement):
            raw = encode_pigmentation_evidence(
                assess_pigmentation_evidence_input({**document, "scope_id": SCOPE})
            )
            with tempfile.TemporaryDirectory() as directory:
                request = self.write_request(
                    directory,
                    [("pigmentation-endpoint", raw, SCOPE)],
                    [research([requirement])],
                )
                report = compose_safety_evidence_ledger(request)
            return report["coverage"][0], report

        document = helpers["measured_document"]()
        unit = copy.deepcopy(document["independent_units"][0])
        unit["unit_id"] = "u5"
        document["independent_units"].append(unit)
        document["arms"].append({
            "arm_id": "arm-extra",
            "role": "comparator",
            "comparator_kind": "vehicle",
            "control_class": "negative_control",
            "matched_to_treated": True,
            "unit_ids": ["u5"],
            "description": "TEST-ONLY unselected extra arm",
        })
        assay = copy.deepcopy(next(item for item in document["assays"] if item["assay_id"] == "assay-d6-surveillance"))
        assay["assay_id"] = "assay-d6-extra"
        document["assays"].append(assay)
        for qc_record in list(document["qc_records"]):
            if qc_record["assay_id"] == "assay-d6-surveillance":
                cloned_record = copy.deepcopy(qc_record)
                cloned_record["qc_id"] += "-extra"
                cloned_record["assay_id"] = "assay-d6-extra"
                document["qc_records"].append(cloned_record)
        document["endpoints"].append({
            "endpoint_id": "ep-d6-extra",
            "domain": d6,
            "role": "direct_standardized_target_organ_surveillance",
            "site_id": "site-skin",
            "compartment_id": "comp-skin",
            "description": "TEST-ONLY extra D6 endpoint observed only on unselected arm/unit",
        })
        document["evidence_ledger"]["oncogenic_outcomes"]["required_endpoint_ids"].append("ep-d6-extra")
        for measurement_kind, time in (("baseline_measurement", 0), ("final_measurement", 56)):
            source = next(
                item for item in document["observations"]
                if item["domain"] == d6 and item["unit_id"] == "u1"
                and item["measurement_kind"] == measurement_kind
            )
            observation = copy.deepcopy(source)
            observation.update({
                "observation_id": f"obs-d6-extra-u5-{measurement_kind}",
                "endpoint_id": "ep-d6-extra",
                "assay_id": "assay-d6-extra",
                "unit_id": "u5",
                "arm_id": "arm-extra",
                "time": time,
            })
            document["observations"].append(observation)
        self.assertTrue(
            assess_pigmentation_evidence_input({**document, "scope_id": SCOPE})["evidence_gates"][d6][
                "gate_passed_for_research_evidence"
            ]
        )
        coverage, report = coverage_for(document, {"domain": d6, "endpoint_ids": ["ep-d6-extra"]})
        expected_codes = [
            "endpoint_arm_not_gate_selected",
            "endpoint_assay_not_gate_eligible",
            "endpoint_unit_not_gate_selected",
        ]
        self.assertNotEqual(coverage["status"], "satisfied_measured_complete")
        self.assertEqual(coverage["status"], "blocked_insufficient")
        self.assertEqual(coverage["coverage_status"], "insufficient")
        self.assertEqual(coverage["missing_endpoint_ids"], [])
        self.assertEqual(coverage["missing_unit_ids"], [])
        self.assertEqual(coverage["missing_assay_ids"], [])
        self.assertEqual(coverage["blocking_codes"], expected_codes)
        self.assertFalse(report["claims"][0]["claim_supported"])
        endpoint_statuses = [
            item for item in coverage["native_identifier_statuses"]
            if item["id_kind"] == "endpoint_id" and item["id"] == "ep-d6-extra"
        ]
        self.assertTrue(endpoint_statuses)
        self.assertTrue(
            all(item["native_empirical_status"] == "measured_declared" for item in endpoint_statuses)
        )
        self.assertTrue(all(item["coverage_eligible"] is False for item in endpoint_statuses))
        self.assertTrue(all(item["coverage_status"] == "insufficient" for item in endpoint_statuses))
        self.assertTrue(
            all(item["coverage_ineligibility_codes"] == expected_codes for item in endpoint_statuses)
        )

        document = copy.deepcopy(helpers["animal_skin_document"]())
        target_endpoint_id = "ep-d2-2"
        displaced_observations = [
            item for item in document["observations"]
            if item["domain"] == d2 and item["endpoint_id"] == target_endpoint_id
        ]
        document["observations"] = [
            item for item in document["observations"]
            if not (item["domain"] == d2 and item["endpoint_id"] == target_endpoint_id)
        ]
        for index, source in enumerate(displaced_observations[:2]):
            observation = copy.deepcopy(source)
            observation.update({
                "observation_id": f"obs-d2-hazard-u5-{index}",
                "unit_id": "u5",
                "arm_id": "arm-hazard",
            })
            document["observations"].append(observation)
        coverage, report = coverage_for(document, {"domain": d2, "endpoint_ids": [target_endpoint_id]})
        self.assertNotEqual(coverage["status"], "satisfied_measured_complete")
        self.assertEqual(coverage["status"], "blocked_insufficient")
        self.assertEqual(coverage["coverage_status"], "insufficient")
        self.assertEqual(coverage["missing_endpoint_ids"], [])
        self.assertEqual(coverage["blocking_codes"], expected_codes)
        self.assertFalse(report["claims"][0]["claim_supported"])
        endpoint_statuses = [
            item for item in coverage["native_identifier_statuses"]
            if item["id_kind"] == "endpoint_id" and item["id"] == target_endpoint_id
        ]
        self.assertTrue(endpoint_statuses)
        self.assertTrue(
            all(item["native_empirical_status"] == "measured_declared" for item in endpoint_statuses)
        )
        self.assertTrue(all(item["coverage_eligible"] is False for item in endpoint_statuses))
        self.assertTrue(all(item["coverage_status"] == "insufficient" for item in endpoint_statuses))
        self.assertTrue(
            all(item["coverage_ineligibility_codes"] == expected_codes for item in endpoint_statuses)
        )

        for domain, endpoint_id in ((d2, "ep-d2-density"), (d6, "ep-d6-surveillance")):
            with self.subTest(valid_endpoint_control=endpoint_id):
                coverage, report = coverage_for(
                    helpers["measured_document"](), {"domain": domain, "endpoint_ids": [endpoint_id]}
                )
                self.assertEqual(coverage["status"], "satisfied_measured_complete")
                self.assertEqual(coverage["coverage_status"], "measured_complete")
                self.assertEqual(coverage["blocking_codes"], [])
                self.assertTrue(report["claims"][0]["claim_supported"])
                endpoint_statuses = [
                    item for item in coverage["native_identifier_statuses"]
                    if item["id_kind"] == "endpoint_id" and item["id"] == endpoint_id
                ]
                self.assertTrue(endpoint_statuses)
                self.assertTrue(
                    all(item["native_empirical_status"] == "measured_declared" for item in endpoint_statuses)
                )
                self.assertTrue(all(item["coverage_eligible"] is True for item in endpoint_statuses))
                self.assertTrue(all(item["coverage_status"] == "measured_complete" for item in endpoint_statuses))

    def test_pigmentation_region_coverage_eligibility_occurrences_and_unobserved_backfill(self):
        helpers = self.pigmentation_helpers
        d3 = PIGMENTATION_EMPIRICAL_DOMAINS[2]

        def coverage_for(document, requirement):
            raw = encode_pigmentation_evidence(
                assess_pigmentation_evidence_input({**document, "scope_id": SCOPE})
            )
            with tempfile.TemporaryDirectory() as directory:
                request = self.write_request(
                    directory,
                    [("pigmentation-region", raw, SCOPE)],
                    [research([requirement])],
                )
                report = compose_safety_evidence_ledger(request)
            return report["coverage"][0], report

        coverage, report = coverage_for(helpers["measured_document"](), {"domain": d3, "region_ids": ["region-1"]})
        self.assertEqual(coverage["status"], "satisfied_measured_complete")
        self.assertEqual(coverage["coverage_status"], "measured_complete")
        self.assertEqual(coverage["missing_region_ids"], [])
        self.assertTrue(report["claims"][0]["claim_supported"])
        valid_statuses = [
            item for item in coverage["native_identifier_statuses"]
            if item["id_kind"] == "region_id" and item["id"] == "region-1"
        ]
        self.assertTrue(valid_statuses)
        self.assertTrue(all(item["coverage_eligible"] is True for item in valid_statuses))

        document = helpers["measured_document"]()
        endpoint = next(
            item for item in document["endpoints"]
            if item["domain"] == d3 and item["role"] == "direct_melanocyte_compartment_distribution"
        )
        observation = next(
            item for item in document["observations"]
            if item["domain"] == d3 and item["endpoint_id"] == endpoint["endpoint_id"]
            and item["unit_id"] == "u1" and item["measurement_kind"] == "baseline_measurement"
        )
        observation["region_id"] = "region-nonspatial"
        coverage, report = coverage_for(document, {"domain": d3, "region_ids": ["region-nonspatial"]})
        self.assertEqual(coverage["status"], "blocked_insufficient")
        self.assertEqual(coverage["coverage_status"], "insufficient")
        self.assertEqual(coverage["missing_region_ids"], [])
        self.assertEqual(coverage["blocking_codes"], ["region_role_not_gate_required"])
        self.assertFalse(report["claims"][0]["claim_supported"])
        nonspatial_statuses = [
            item for item in coverage["native_identifier_statuses"]
            if item["id_kind"] == "region_id" and item["id"] == "region-nonspatial"
        ]
        self.assertTrue(nonspatial_statuses)
        self.assertTrue(all(item["native_empirical_status"] == "measured_declared" for item in nonspatial_statuses))
        self.assertTrue(all(item["coverage_eligible"] is False for item in nonspatial_statuses))
        self.assertTrue(all(item["coverage_status"] == "insufficient" for item in nonspatial_statuses))

        document = helpers["measured_document"]()
        document["endpoints"].append({
            "endpoint_id": "ep-d3-proxy-region",
            "domain": d3,
            "role": "other_measurement",
            "site_id": "site-skin",
            "compartment_id": "comp-skin",
            "description": "TEST-ONLY proxy measurement region endpoint",
        })
        document["observations"].append(helpers["base_obs"](
            "obs-d3-proxy-region-u1-baseline",
            d3,
            "ep-d3-proxy-region",
            "assay-d3-spatial",
            "u1",
            "arm-treated",
            "baseline_measurement",
            0.0,
            "fraction",
            region_id="region-proxy",
            native_value=0.5,
        ))
        coverage, report = coverage_for(document, {"domain": d3, "region_ids": ["region-proxy"]})
        self.assertEqual(coverage["status"], "blocked_insufficient")
        self.assertEqual(coverage["coverage_status"], "insufficient")
        self.assertEqual(coverage["missing_region_ids"], [])
        self.assertEqual(
            coverage["blocking_codes"],
            ["region_endpoint_not_gate_required", "region_role_not_gate_required"],
        )
        self.assertFalse(report["claims"][0]["claim_supported"])
        proxy_statuses = [
            item for item in coverage["native_identifier_statuses"]
            if item["id_kind"] == "region_id" and item["id"] == "region-proxy"
        ]
        self.assertTrue(proxy_statuses)
        self.assertTrue(all(item["native_empirical_status"] == "measured_declared" for item in proxy_statuses))
        self.assertTrue(all(item["coverage_eligible"] is False for item in proxy_statuses))

        document = helpers["animal_skin_document"]()
        endpoint = next(
            item for item in document["endpoints"]
            if item["domain"] == d3 and item["role"] == "direct_spatial_coverage"
        )
        base_observation = next(
            item for item in document["observations"]
            if item["domain"] == d3 and item["endpoint_id"] == endpoint["endpoint_id"]
            and item["unit_id"] == "u1" and item["measurement_kind"] == "baseline_measurement"
        )
        hazard_observation = copy.deepcopy(base_observation)
        hazard_observation.update({
            "observation_id": "obs-d3-spatial-hazard-u5-baseline",
            "unit_id": "u5",
            "arm_id": "arm-hazard",
            "region_id": "region-hazard",
        })
        document["observations"].append(hazard_observation)
        coverage, report = coverage_for(document, {"domain": d3, "region_ids": ["region-hazard"]})
        self.assertEqual(coverage["status"], "blocked_insufficient")
        self.assertEqual(coverage["coverage_status"], "insufficient")
        self.assertEqual(coverage["missing_region_ids"], [])
        self.assertEqual(coverage["blocking_codes"], ["region_arm_not_gate_selected"])
        self.assertFalse(report["claims"][0]["claim_supported"])
        hazard_statuses = [
            item for item in coverage["native_identifier_statuses"]
            if item["id_kind"] == "region_id" and item["id"] == "region-hazard"
        ]
        self.assertTrue(hazard_statuses)
        self.assertTrue(all(item["native_empirical_status"] == "measured_declared" for item in hazard_statuses))
        self.assertTrue(all(item["coverage_eligible"] is False for item in hazard_statuses))

        coverage, report = coverage_for(
            helpers["measured_document"](), {"domain": d3, "region_ids": ["region-unobserved"]}
        )
        self.assertEqual(coverage["status"], "blocked_missing")
        self.assertEqual(coverage["missing_region_ids"], ["region-unobserved"])
        self.assertEqual(coverage["gap_ids"], ["region_id:region-unobserved"])
        self.assertFalse(report["claims"][0]["claim_supported"])
        backfilled = [
            item for item in coverage["native_identifier_statuses"]
            if item["id_kind"] == "region_id" and item["id"] == "region-unobserved"
        ]
        self.assertTrue(backfilled)
        self.assertTrue(all(item["status"] == "not_assessed" for item in backfilled))
        self.assertTrue(all(item["native_empirical_status"] == "not_assessed" for item in backfilled))
        self.assertTrue(all(item["coverage_eligible"] is False for item in backfilled))
        self.assertTrue(all(item["coverage_status"] == "not_assessed" for item in backfilled))
        self.assertTrue(all(item["coverage_ineligibility_codes"] == ["region_not_observed"] for item in backfilled))

    def test_pigmentation_unit_coverage_eligibility_requires_gate_eligible_measurements(self):
        helpers = self.pigmentation_helpers
        d6 = PIGMENTATION_EMPIRICAL_DOMAINS[5]
        d7 = PIGMENTATION_EMPIRICAL_DOMAINS[6]

        def add_zero_observation_unit(document, domain):
            unit = copy.deepcopy(document["independent_units"][0])
            unit["unit_id"] = "u5"
            document["independent_units"].append(unit)
            arm = next(item for item in document["arms"] if item["arm_id"] == "arm-treated")
            arm["unit_ids"].append("u5")
            if domain == d6:
                units = document["evidence_ledger"]["oncogenic_outcomes"]["units"]
                row = copy.deepcopy(units[0])
                row.update({
                    "unit_id": "u5",
                    "arm_id": "arm-treated",
                    "excluded": True,
                    "completer": False,
                    "disposition": "excluded",
                })
                units.append(row)
                arm_row = next(
                    item for item in document["evidence_ledger"]["oncogenic_outcomes"]["arm_accounting"]
                    if item["arm_id"] == "arm-treated"
                )
                arm_row.update({
                    "enrolled": 3,
                    "randomized": 3,
                    "dosed": 3,
                    "completers": 2,
                    "excluded": 1,
                })
            else:
                accounting = document["evidence_ledger"]["post_withdrawal_durability"]["attrition_accounting"]
                row = copy.deepcopy(accounting["units"][0])
                row.update({
                    "unit_id": "u5",
                    "arm_id": "arm-treated",
                    "withdrawn": True,
                    "completer": False,
                    "disposition": "withdrawn",
                })
                accounting["units"].append(row)
                arm_row = next(
                    item for item in accounting["arms"] if item["arm_id"] == "arm-treated"
                )
                arm_row.update({"enrolled": 3, "withdrawn": 1, "completers": 2})
            return document

        def coverage_for(document, requirement):
            raw = encode_pigmentation_evidence(
                assess_pigmentation_evidence_input({**document, "scope_id": SCOPE})
            )
            with tempfile.TemporaryDirectory() as directory:
                request = self.write_request(
                    directory,
                    [("pigmentation-unit", raw, SCOPE)],
                    [research([requirement])],
                )
                report = compose_safety_evidence_ledger(request)
            return report["coverage"][0], report

        for domain in (d6, d7):
            with self.subTest(zero_observation_domain=domain):
                document = add_zero_observation_unit(helpers["measured_document"](), domain)
                self.assertTrue(
                    assess_pigmentation_evidence_input({**document, "scope_id": SCOPE})["evidence_gates"][domain][
                        "gate_passed_for_research_evidence"
                    ]
                )
                coverage, report = coverage_for(document, {"domain": domain, "unit_ids": ["u5"]})
                self.assertEqual(coverage["status"], "blocked_insufficient")
                self.assertEqual(coverage["coverage_status"], "not_assessed")
                self.assertEqual(coverage["missing_unit_ids"], [])
                self.assertEqual(coverage["blocking_codes"], ["unit_no_gate_eligible_measured_observation"])
                self.assertFalse(report["claims"][0]["claim_supported"])
                unit_statuses = [
                    item for item in coverage["native_identifier_statuses"]
                    if item["id_kind"] == "unit_id" and item["id"] == "u5"
                ]
                self.assertTrue(unit_statuses)
                self.assertTrue(all(item["native_empirical_status"] == "measured_declared" for item in unit_statuses))
                self.assertTrue(all(item["coverage_eligible"] is False for item in unit_statuses))
                self.assertTrue(all(item["coverage_status"] == "not_assessed" for item in unit_statuses))
                self.assertTrue(
                    all(item["coverage_ineligibility_codes"] == ["unit_no_gate_eligible_measured_observation"] for item in unit_statuses)
                )

        for domain, unit_id in ((d6, "u1"), (d7, "u1")):
            with self.subTest(valid_observed_completer_domain=domain):
                coverage, report = coverage_for(
                    helpers["measured_document"](), {"domain": domain, "unit_ids": [unit_id]}
                )
                self.assertEqual(coverage["status"], "satisfied_measured_complete")
                self.assertEqual(coverage["coverage_status"], "measured_complete")
                self.assertEqual(coverage["missing_unit_ids"], [])
                self.assertEqual(coverage["blocking_codes"], [])
                self.assertTrue(report["claims"][0]["claim_supported"])
                unit_statuses = [
                    item for item in coverage["native_identifier_statuses"]
                    if item["id_kind"] == "unit_id" and item["id"] == unit_id
                ]
                self.assertTrue(unit_statuses)
                self.assertTrue(all(item["coverage_eligible"] is True for item in unit_statuses))

    def test_pigmentation_d7_only_requirement_blocks_when_d7_missing_d1_durability_role(self):
        helpers = self.pigmentation_helpers
        d1 = PIGMENTATION_EMPIRICAL_DOMAINS[0]
        d7 = PIGMENTATION_EMPIRICAL_DOMAINS[6]
        document = helpers["measured_document"]()
        primary_endpoint = next(
            endpoint for endpoint in document["endpoints"]
            if endpoint["domain"] == d1 and endpoint["role"] == "direct_visible_color_skin"
        )
        document["evidence_ledger"]["visible_color_phenotype"]["required_endpoint_ids"].remove(
            primary_endpoint["endpoint_id"]
        )
        d7_endpoint = next(
            endpoint for endpoint in document["endpoints"]
            if endpoint["domain"] == d7 and endpoint["role"] == "direct_visible_color_skin"
        )
        document["evidence_ledger"]["post_withdrawal_durability"]["required_endpoint_ids"].remove(
            d7_endpoint["endpoint_id"]
        )
        raw = encode_pigmentation_evidence(
            assess_pigmentation_evidence_input({**document, "scope_id": SCOPE})
        )
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("pigmentation-d7-only", raw, SCOPE)],
                [research([{"domain": d7}])],
            )
            report = compose_safety_evidence_ledger(request)
        coverage = report["coverage"][0]
        self.assertEqual(coverage["requirement"]["domain"], d7)
        self.assertNotEqual(coverage["status"], "satisfied_measured_complete")
        self.assertEqual(coverage["status"], "blocked_insufficient")
        self.assertEqual(coverage["coverage_status"], "insufficient")
        self.assertEqual(coverage["blocking_codes"], ["native_insufficient"])
        self.assertEqual(coverage["native_declarations"][0]["native_status"], "insufficient")
        self.assertFalse(coverage["native_declarations"][0]["native_gate_passed"])
        self.assertFalse(report["claims"][0]["claim_supported"])
        source_domain = next(
            item for item in report["sources"][0]["native_domains"] if item["domain"] == d7
        )
        gate_snapshot = source_domain["native_gate_snapshot"]
        self.assertFalse(gate_snapshot["gate_passed_for_research_evidence"])
        self.assertEqual(
            gate_snapshot["blocking_codes"],
            ["missing_d1_visible_color_durability_role", "missing_required_domain_role"],
        )

    def test_committed_pigmentation_ledger_cli_replay_no_clobber_nonclaims_and_prior_preservation(self):
        request_path = EXAMPLE_DIR / "request_pigmentation_empirical.json"
        native_path = EXAMPLE_DIR / "pigmentation_empirical.json"
        request_document = json.loads(request_path.read_text(encoding="utf-8"))
        self.assertIn("SYNTHETIC", request_document["ledger_id"])
        self.assertEqual(request_document["reports"][0]["path"], "pigmentation_empirical.json")
        native_raw = native_path.read_bytes()
        self.assertEqual(native_raw, self.synthetic_raw)
        self.assertEqual(hashlib.sha256(native_raw).hexdigest(), "fc4fa2d0dcf4e984195234b177dfbd78a9b34d81402c333adec96d7e0e44c881")
        self.assertEqual(request_document["reports"][0]["bytes"], len(native_raw))
        self.assertEqual(request_document["reports"][0]["sha256"], hashlib.sha256(native_raw).hexdigest())
        self.assertEqual(
            hashlib.sha256(request_path.read_bytes()).hexdigest(),
            "a7bcbcbaba5d86e4a885a9baa37e9110ed46f9866f28775908d37708e59a6aaf",
        )
        self.assertEqual(
            {item["domain"] for claim in request_document["claims"] for item in claim["requirements"]},
            set(PIGMENTATION_EMPIRICAL_DOMAINS),
        )
        prior_pins = {
            "calibration.json": "e9c2321db31c112eca9b499bf7824860d4f850096e0a3d78925137bf546828f8",
            "chromatin_multiomic_empirical.json": "108f9eacf549265d397b01bd831f9b18761bae2712e240443c707f4f99f687ab",
            "clonal.json": "82b2c9a8d0c964e2362e370b4f4232cb1965a40bacbc982fb74fb81d71bca900",
            "clonal_spatial_empirical.json": "f82108b4c621b5702226181640dae464236b5a219598bcc72e7125a0ba51dc08",
            "epigenetic.json": "7737c956a50afce7331e3425ebe8099a1cc4ae764861c97c0cfef20547a613f5",
            "organismal_function_empirical.json": "619adaec0c36aa7063137aabc29d814be0073af075c13ea3420dd1770e572184",
            "pigmentation.json": "1917b36f776a3cd408e3776328f738724e587b3461d8f08a3a53c8a0d74adc9d",
            "request.json": "70c85766e50246e632600f6a1aa6e1fa5256a7ed087dd68195fe14bf2049e376",
            "request_chromatin_multiomic.json": "d365587a2a8fa240dd2e9c36052e2163c3696169dbeba3fceb47d1f69e148436",
            "request_organismal_function.json": "538f84287c4cbe1bf4310aed0cb9c57b749ad4f11e557106c1727a644c0670f9",
            "spatial.json": "e9b97a266f557396252ca3f1b0c0092c185d0ad13197cabeb9944984c1cd1608",
        }
        for name, digest in prior_pins.items():
            self.assertEqual(hashlib.sha256((EXAMPLE_DIR / name).read_bytes()).hexdigest(), digest, name)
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
            self.assertEqual(
                hashlib.sha256(outputs[0]).hexdigest(),
                "e1c97974a2f0bcb19fa61215cd9dd84c83dd87cb85f0d0747f7eae655e677c07",
            )
            report = json.loads(outputs[0])
            committed_lookups = report["sources"][0]["native_resource_usage"]["observation_lookups"]
            self.assertEqual(committed_lookups["used"], 0)
            self.assertEqual(committed_lookups["match_calls"], 0)
            self.assertEqual(sum(committed_lookups["by_domain"].values()), 0)
            self.assertTrue(committed_lookups["charged_before_bucket_materialization"])
            self.assertEqual(committed_lookups["charge_scope"], "all _ObservationIndex.match calls before bucket access")
            self.assertNotIn("charged_before_match_materialization", committed_lookups)
            claims = {claim["claim_kind"]: claim for claim in report["claims"]}
            self.assertEqual(claims["research_evidence_completeness"]["status"], "blocked_missing")
            self.assertFalse(claims["research_evidence_completeness"]["claim_supported"])
            self.assertEqual(claims["biological_or_clinical"]["status"], "blocked_biological_or_clinical_nonclaim")
            self.assertTrue(all(item["status"] == "blocked_missing" for item in report["coverage"]))
            self.assertFalse(report["readiness"]["clinical_ready"])
            for key in (
                "confirmatory_biological_or_clinical_claim_allowed",
                "clinical_ready",
                "oncogenic_safety_established",
                "human_efficacy_established",
            ):
                self.assertFalse(report["readiness"][key])
            for code in ledger_module.PIGMENTATION_EMPIRICAL_NONCLAIMS:
                self.assertIn(code, report["readiness"]["nonclaim_codes"])
            for limitation in ledger_module.PIGMENTATION_EMPIRICAL_LIMITATIONS:
                self.assertIn(limitation, report["limitations"])
            self.assertTrue(report["composition"]["empirical_assessments_recomputed_for_native_validation"])
            self.assertFalse(report["composition"]["public_assessment_entrypoints_invoked"])
            self.assertEqual(report["sources"][0]["dataset_provenance"]["record_kind"], "synthetic")
            original = (Path(directory) / "first.json").read_bytes()
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                main(["compose-safety-evidence-ledger", "--request", str(request_path), "--out", str(Path(directory) / "first.json")])
            self.assertEqual((Path(directory) / "first.json").read_bytes(), original)
        for request_name, expected_hash in (
            ("request.json", "ee91631f935e47c2722877b3bdfe7467bc09ecea72c13449d78aa2d02de358ac"),
            ("request_chromatin_multiomic.json", "69ed6d5f8eb50e6d0641c3f4f6d567fcb983a98d7eace7597c4796166f26b162"),
            ("request_organismal_function.json", "418cc80b58e6a38a8cc6b5feec22b995b8eaae2d9e83e7d7c76f21c23c00c71c"),
        ):
            existing_report = compose_safety_evidence_ledger(EXAMPLE_DIR / request_name)
            self.assertEqual(
                hashlib.sha256(encode_safety_evidence_ledger(existing_report)).hexdigest(),
                expected_hash,
                request_name,
            )


    def test_pigmentation_iris_hair_and_animal_snapshots_are_preserved(self):
        helpers = self.pigmentation_helpers
        all_requirements = [{"domain": domain} for domain in PIGMENTATION_EMPIRICAL_DOMAINS]
        for label, builder, expected_target in (
            ("iris", helpers["human_iris_document"], "iris_eye"),
            ("hair", helpers["human_hair_document"], "hair_follicle"),
            ("animal", helpers["animal_skin_document"], "skin"),
        ):
            document = {**builder(), "scope_id": SCOPE}
            native_report = assess_pigmentation_evidence_input(document)
            raw = encode_pigmentation_evidence(native_report)
            with self.subTest(variant=label), tempfile.TemporaryDirectory() as directory:
                request = self.write_request(
                    directory, [(f"pigmentation-{label}", raw, SCOPE)], [research(all_requirements)]
                )
                report = compose_safety_evidence_ledger(request)
                source = report["sources"][0]
                self.assertEqual(source["target_tissue"]["tissue_kind"], expected_target)
                self.assertTrue(all(item["status"] == "satisfied_measured_complete" for item in report["coverage"]))
                domains = {item["domain"]: item for item in source["native_domains"]}
                if label == "iris":
                    d1_observations = domains[PIGMENTATION_EMPIRICAL_DOMAINS[0]]["native_evidence_snapshot"]["native_observations"]
                    self.assertTrue(d1_observations)
                    self.assertTrue(all(item["specimen_context"] == "in_vivo_target_site" for item in d1_observations))
                    self.assertTrue(all(item["compartment_id"] == "comp-ant" for item in d1_observations))
                    d2 = domains[PIGMENTATION_EMPIRICAL_DOMAINS[1]]["native_evidence_snapshot"]["summary"]
                    self.assertTrue(d2["old_new_fraction_required"])
                    self.assertIn("direct_old_new_melanin_fraction", d2["required_role_ids"])
                    self.assertEqual(len(d2["required_compartment_ids"]), 2)
                    self.assertEqual(
                        source["native_tissue_specific_function_subgates"]["active_subgate_id"],
                        "pigmentation_evidence.tissue_specific_function.iris_visual_function",
                    )
                    self.assertIn("direct_old_new_melanin_fraction", domains[PIGMENTATION_EMPIRICAL_DOMAINS[6]]["native_evidence_snapshot"]["summary"]["required_role_ids"])
                elif label == "hair":
                    d1_observations = domains[PIGMENTATION_EMPIRICAL_DOMAINS[0]]["native_evidence_snapshot"]["native_observations"]
                    self.assertTrue(d1_observations)
                    self.assertTrue(all(item["specimen_context"] == "newly_grown_hair" for item in d1_observations))
                    self.assertTrue(all(item["compartment_id"] == "comp-shaft" for item in d1_observations))
                    d2_snapshot = domains[PIGMENTATION_EMPIRICAL_DOMAINS[1]]["native_evidence_snapshot"]
                    self.assertEqual({item["compartment_kind"] for item in d2_snapshot["summary"]["required_compartments"]}, {"hair_bulb_matrix", "hair_shaft"})
                    shaft = [item for item in d2_snapshot["native_observations"] if item["compartment_id"] == "comp-shaft"]
                    self.assertTrue(shaft)
                    self.assertTrue(all(item["specimen_context"] == "newly_grown_hair" for item in shaft))
                    self.assertEqual(
                        source["native_tissue_specific_function_subgates"]["active_subgate_id"],
                        "pigmentation_evidence.tissue_specific_function.hair_follicle_function",
                    )
                else:
                    d6_snapshot = domains[PIGMENTATION_EMPIRICAL_DOMAINS[5]]["native_evidence_snapshot"]
                    self.assertEqual(d6_snapshot["summary"]["design_branch"], "animal_itt_pathology")
                    self.assertEqual(d6_snapshot["summary"]["surveillance_details"]["modality"], "animal_necroscopy_pathology")
                    self.assertEqual(set(d6_snapshot["summary"]["surveillance_details"]["organ_grid"]), set(pigmentation_empirical_module.D6_ORGAN_GRID))
                    self.assertTrue(any(row.get("early_death") is True and row.get("necropsied") is True for row in d6_snapshot["native_evidence_ledger"]["units"]))
                    self.assertTrue(any(row.get("terminal_disposition") == "early_death_necropsied" for row in d6_snapshot["native_evidence_ledger"]["units"]))
                    self.assertTrue(domains[PIGMENTATION_EMPIRICAL_DOMAINS[3]]["native_evidence_snapshot"]["summary"]["triggered_role_ids"])
                    self.assertIn("direct_mutation_burden", domains[PIGMENTATION_EMPIRICAL_DOMAINS[6]]["native_evidence_snapshot"]["summary"]["required_role_ids"])


class ImmunePathologyLedgerChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.immune_helpers = _load_test_vars("test_immune_pathology_empirical")
        cls.base_human_input = {**cls.immune_helpers["measured_document"]("human"), "scope_id": SCOPE}
        cls.complete_documents = {}
        cls.complete_raw = {}
        for model in ("human", "animal"):
            document = cls.base_human_input if model == "human" else {**cls.immune_helpers["measured_document"](model), "scope_id": SCOPE}
            native_report = assess_immune_pathology_empirical_input(document)
            cls.complete_documents[model] = native_report
            cls.complete_raw[model] = encode_immune_pathology_empirical(native_report)
        cls.complete_document = cls.complete_documents["animal"]
        cls.human_document = cls.complete_documents["human"]
        cls.human_raw = cls.complete_raw["human"]
        cls.synthetic_input = json.loads(
            (REPO_ROOT / "examples" / "immune_pathology_empirical_demo.json").read_text(encoding="utf-8")
        )
        cls.synthetic_raw = (EXAMPLE_DIR / "immune_pathology_empirical.json").read_bytes()
        pigmentation_helpers = _load_test_vars("test_pigmentation_empirical")
        cls.mixed_legacy_raw = encode_pigmentation_evidence(
            assess_pigmentation_evidence_input({**pigmentation_helpers["measured_document"](), "scope_id": SCOPE})
        )

    @classmethod
    def clone_human_input(cls, *mutate_keys):
        if not mutate_keys:
            return copy.deepcopy(cls.base_human_input)
        cloned = dict(cls.base_human_input)
        for key in mutate_keys:
            cloned[key] = copy.deepcopy(cls.base_human_input[key])
        return cloned

    def write_request(self, directory, report_specs, claims, *, ledger_id="test-immune-ledger"):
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
        path = root / "request.json"
        path.write_bytes(encoded({
            "schema_id": INPUT_SCHEMA_ID,
            "ledger_id": ledger_id,
            "reports": reports,
            "claims": claims,
        }))
        return path

    def occurrence_requirement(self, native_report, assessment):
        requirement = next(
            item for item in native_report["requirements"]
            if item["requirement_id"] == assessment["requirement_id"]
        )
        selected = {"domain": assessment["domain"]}
        for kind, value in (
            ("antigen_ids", assessment["antigen_id"]),
            ("matrix_ids", assessment["matrix_id"]),
            ("cell_type_ids", assessment["cell_type"]),
            ("endpoint_ids", assessment["requirement_id"]),
            ("outcome_ids", requirement["outcome_kind"]),
            ("organ_ids", assessment["organ_id"]),
            ("unit_ids", assessment["unit_id"]),
            ("assay_ids", assessment["assay_id"]),
        ):
            if value is not None:
                selected[kind] = [value]
        return selected

    def exact_requirements(self, native_report):
        return [
            self.occurrence_requirement(
                native_report,
                next(
                    item for item in native_report["observation_assessments"]
                    if item["domain"] == domain and item["empirical_status"] == "measured_declared"
                ),
            )
            for domain in IMMUNE_DOMAINS
        ]

    def test_immune_human_animal_adapter_private_once_all_six_retention_and_review_ceiling(self):
        for model in ("human", "animal"):
            native_report = self.complete_documents[model]
            requirements = self.exact_requirements(native_report)
            with self.subTest(model=model), tempfile.TemporaryDirectory() as directory:
                request = self.write_request(
                    directory,
                    [("immune-a", self.complete_raw[model], SCOPE)],
                    [research(requirements), biological([{"domain": domain} for domain in IMMUNE_DOMAINS])],
                )
                with (
                    mock.patch.object(
                        ledger_module,
                        "_validate_immune_pathology_empirical_report",
                        wraps=ledger_module._validate_immune_pathology_empirical_report,
                    ) as private_validator,
                    mock.patch(
                        "baseevidence.immune_pathology_empirical._build_report",
                        wraps=immune_module._build_report,
                    ) as private_builder,
                    mock.patch("baseevidence.immune_pathology_empirical.assess_immune_pathology_empirical_input") as assessor,
                    mock.patch("baseevidence.organismal_exposure_empirical.assess_organismal_exposure_empirical_input") as exposure_assessor,
                    mock.patch("baseevidence.organismal_function_empirical.assess_organismal_function_empirical_input") as organismal_assessor,
                    mock.patch("baseevidence.clonal_dynamics.simulate_clonal_dynamics_input") as simulator,
                    mock.patch("baseevidence.epigenetic_calibration.calibrate_epigenetic_dynamics_input") as calibrator,
                ):
                    report = compose_safety_evidence_ledger(request)
                private_validator.assert_called_once()
                private_builder.assert_not_called()
                for function in (assessor, exposure_assessor, organismal_assessor, simulator, calibrator):
                    function.assert_not_called()
                source = report["sources"][0]
                self.assertEqual(source["schema_id"], immune_module.SCHEMA_ID)
                self.assertEqual(source["analysis_kind"], immune_module.ANALYSIS_KIND)
                self.assertEqual(source["model_class"], model)
                self.assertEqual(source["native_resource_usage"], native_report["resource_usage"])
                self.assertEqual(source["native_research_completeness"], native_report["research_completeness"])
                self.assertEqual(source["native_input_summary"], native_report["input_summary"])
                self.assertEqual(source["native_nonclaims"], native_report["nonclaims"])
                self.assertEqual(source["native_inference_boundaries"], native_report["inference_boundaries"])
                self.assertEqual(source["native_qc_records"], native_report["qc_records"])
                self.assertEqual(source["native_administration_records"], native_report["administration_records"])
                self.assertEqual(source["native_administration_assessments"], native_report["administration_assessments"])
                self.assertEqual(source["native_independent_units"], native_report["independent_units"])
                self.assertEqual(source["native_strata"], native_report["strata"])
                self.assertEqual(source["native_regimen"], native_report["regimen"])
                self.assertEqual(source["native_research_scope"], native_report["research_scope"])
                self.assertTrue(all(value is False for value in source["native_readiness"].values()))
                self.assertEqual(set(source["native_identifier_inventory"]), {
                    "antigen_ids", "matrix_ids", "cell_type_ids", "endpoint_ids",
                    "outcome_ids", "organ_ids", "unit_ids", "assay_ids",
                })
                domains = {item["domain"]: item for item in source["native_domains"]}
                self.assertEqual(set(domains), set(IMMUNE_DOMAINS))
                assay_domains = {item["assay_id"]: item["domain"] for item in native_report["assays"]}
                for domain in IMMUNE_DOMAINS:
                    domain_record = domains[domain]
                    self.assertEqual(set(domain_record["identifier_inventory"]) - {"region_ids", "locus_ids", "axis_ids"}, set(source["native_identifier_inventory"]))
                    snapshot = domain_record["native_evidence_snapshot"]
                    self.assertEqual(snapshot["summary"], native_report["domain_summaries"][domain])
                    self.assertEqual(snapshot["native_evidence_ledger"], native_report["evidence_ledger"][immune_module.DOMAIN_LEDGER_KEYS[domain]])
                    self.assertEqual(snapshot["native_requirements"], [item for item in native_report["requirements"] if item["domain"] == domain])
                    self.assertEqual(snapshot["native_observations"], [item for item in native_report["observations"] if item["domain"] == domain])
                    self.assertEqual(snapshot["native_observation_assessments"], [item for item in native_report["observation_assessments"] if item["domain"] == domain])
                    self.assertEqual(snapshot["native_qc_assessments"], [item for item in native_report["qc_assessments"] if assay_domains[item["assay_id"]] == domain])
                research_coverages = [item for item in report["coverage"] if item["claim_id"] == "research-claim"]
                self.assertEqual(len(research_coverages), 6)
                self.assertTrue(all(item["status"] == "satisfied_measured_complete" for item in research_coverages))
                claims = {claim["claim_kind"]: claim for claim in report["claims"]}
                self.assertEqual(claims["research_evidence_completeness"]["status"], "eligible_for_scoped_human_review")
                self.assertTrue(claims["research_evidence_completeness"]["claim_supported"])
                self.assertEqual(claims["biological_or_clinical"]["status"], "blocked_biological_or_clinical_nonclaim")
                self.assertFalse(claims["biological_or_clinical"]["claim_supported"])
                self.assertFalse(report["readiness"]["clinical_ready"])
                self.assertFalse(report["composition"]["public_assessment_entrypoints_invoked"])
                self.assertFalse(report["composition"]["numerical_metrics_pooled"])
                self.assertTrue(set(immune_module.NONCLAIMS) <= set(report["readiness"]["nonclaim_codes"]))
                self.assertGreater(report["resource_usage"]["candidate_scopes"]["used"], 0)
                self.assertGreater(report["resource_usage"]["immune_selector_occurrences"]["used"], 0)

    def test_immune_selector_inventories_missing_ids_duplicates_and_domain_guards(self):
        requirement = next(item for item in self.exact_requirements(self.human_document) if item["domain"] == IMMUNE_DOMAINS[2])
        for kind in ("antigen_ids", "matrix_ids", "cell_type_ids", "endpoint_ids", "outcome_ids", "organ_ids", "unit_ids", "assay_ids"):
            requirement[kind] = requirement.get(kind, []) + [f"missing-{kind[:-1]}"]
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(directory, [("immune-missing", self.human_raw, SCOPE)], [research([requirement])])
            coverage = compose_safety_evidence_ledger(request)["coverage"][0]
            self.assertEqual(coverage["status"], "blocked_missing")
            self.assertEqual(coverage["coverage_status"], "missing")
            for kind in ("antigen_ids", "matrix_ids", "cell_type_ids", "endpoint_ids", "outcome_ids", "organ_ids", "unit_ids", "assay_ids"):
                self.assertEqual(coverage[f"missing_{kind}"], [f"missing-{kind[:-1]}"])
            self.assertEqual(coverage["gap_ids"], sorted(f"{kind[:-1]}:missing-{kind[:-1]}" for kind in (
                "antigen_ids", "matrix_ids", "cell_type_ids", "endpoint_ids", "outcome_ids", "organ_ids", "unit_ids", "assay_ids",
            )))
            self.assertIn("requested_identifier_gap", coverage["blocking_codes"])
        guards = (
            (EXPOSURE_DOMAINS[0], "antigen_ids", r"claims\[0\]\.requirements\[0\]\.antigen_ids is not supported.*supported only for immune-pathology empirical"),
            (PIGMENTATION_EMPIRICAL_DOMAINS[0], "cell_type_ids", r"claims\[0\]\.requirements\[0\]\.cell_type_ids is not supported.*supported only for .*immune-pathology empirical"),
            (ORGANISMAL_DOMAINS[0], "matrix_ids", r"claims\[0\]\.requirements\[0\]\.matrix_ids is not supported.*supported only for .*organismal-exposure"),
        )
        synthetic_scope = self.synthetic_input["scope_id"]
        for domain, kind, message in guards:
            with self.subTest(domain=domain, kind=kind), tempfile.TemporaryDirectory() as directory:
                request = self.write_request(directory, [("immune-guard", self.synthetic_raw, synthetic_scope)], [research([{"domain": domain, kind: ["invalid"]}], scope=synthetic_scope)])
                with self.assertRaisesRegex(ValueError, message):
                    compose_safety_evidence_ledger(request)
        with tempfile.TemporaryDirectory() as directory:
            duplicate = {"domain": IMMUNE_DOMAINS[1], "antigen_ids": ["TEST-antigen-editor", "TEST-antigen-editor"]}
            request = self.write_request(directory, [("immune-duplicate", self.synthetic_raw, synthetic_scope)], [research([duplicate], scope=synthetic_scope)])
            with self.assertRaisesRegex(ValueError, "exact unique IDs"):
                compose_safety_evidence_ledger(request)
            request = self.write_request(directory, [("immune-cap", self.synthetic_raw, synthetic_scope)], [research([{"domain": IMMUNE_DOMAINS[1], "antigen_ids": ["one", "two"]}], scope=synthetic_scope)])
            with mock.patch.object(ledger_module, "MAX_IDS_PER_KIND", 1), self.assertRaisesRegex(ValueError, "exceeds 1 entries"):
                compose_safety_evidence_ledger(request)

    def test_immune_joint_occurrence_partial_gap_mismatch_and_valid_union(self):
        native_report = self.human_document
        eligible = [
            item for item in native_report["observation_assessments"]
            if item["domain"] == IMMUNE_DOMAINS[1] and item["empirical_status"] == "measured_declared"
        ]
        first = eligible[0]
        second = next(
            item for item in eligible
            if item["unit_id"] == first["unit_id"] and item["antigen_id"] != first["antigen_id"]
            and item["role"] == first["role"]
        )
        base = self.occurrence_requirement(native_report, first)
        partial = copy.deepcopy(base)
        partial["assay_ids"].append(second["assay_id"])
        mismatch = copy.deepcopy(base)
        mismatch["assay_ids"] = [second["assay_id"]]
        valid_union = copy.deepcopy(base)
        valid_union["antigen_ids"].append(second["antigen_id"])
        valid_union["endpoint_ids"].append(second["requirement_id"])
        valid_union["assay_ids"].append(second["assay_id"])
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("immune-joint", self.human_raw, SCOPE)],
                [
                    research([partial], claim_id="partial"),
                    research([mismatch], claim_id="mismatch"),
                ],
            )
            blocked_report = compose_safety_evidence_ledger(request)
            blocked_by_claim = {item["claim_id"]: item for item in blocked_report["coverage"]}
            for label, expected_gap in (
                ("partial", [f"assay_id:{second['assay_id']}"]),
                ("mismatch", None),
            ):
                coverage = blocked_by_claim[label]
                with self.subTest(case=label):
                    self.assertEqual(coverage["status"], "blocked_missing")
                    self.assertEqual(coverage["gap_ids"], [])
                    if expected_gap is None:
                        self.assertIn(f"assay_id:{second['assay_id']}", coverage["joint_occurrence_gap_ids"])
                    else:
                        self.assertEqual(coverage["joint_occurrence_gap_ids"], expected_gap)
                    self.assertEqual(coverage["coverage_status"], "missing")
                    self.assertIn("immune_joint_occurrence_gap", coverage["blocking_codes"])
                    self.assertTrue(any("Missing joint tuple members" in reason for reason in coverage["blocking_reasons"]))
            with self.subTest(case="union"):
                request = self.write_request(directory, [("immune-joint", self.human_raw, SCOPE)], [research([valid_union])])
                report = compose_safety_evidence_ledger(request)
                coverage = report["coverage"][0]
                self.assertEqual(coverage["status"], "satisfied_measured_complete")
                self.assertEqual(coverage["gap_ids"], [])
                self.assertEqual(coverage["joint_occurrence_gap_ids"], [])
                self.assertEqual(report["claims"][0]["status"], "eligible_for_scoped_human_review")

    def test_immune_qc_only_unobserved_and_unselected_occurrences_stay_visible(self):
        document = self.clone_human_input("assays", "qc_records")
        assay = copy.deepcopy(next(item for item in document["assays"] if item["domain"] == IMMUNE_DOMAINS[1]))
        assay["assay_id"] = "TEST-assay-qc-only-unobserved"
        document["assays"].append(assay)
        additions = []
        for qc in document["qc_records"]:
            if qc["assay_id"] == assay["assay_id"].replace("TEST-assay-qc-only-unobserved", "TEST-assay-TEST-req-d2-binding_antibody-editor"):
                qc = copy.deepcopy(qc)
                qc["assay_id"] = assay["assay_id"]
                qc["qc_id"] = qc["qc_id"] + "-qc-only"
                additions.append(qc)
        if not additions:
            template_assay = next(item["assay_id"] for item in document["assays"] if item["domain"] == IMMUNE_DOMAINS[1])
            for qc in document["qc_records"]:
                if qc["assay_id"] == template_assay:
                    qc = copy.deepcopy(qc)
                    qc["assay_id"] = assay["assay_id"]
                    qc["qc_id"] = qc["qc_id"] + "-qc-only"
                    additions.append(qc)
        document["qc_records"].extend(additions)
        native_report = assess_immune_pathology_empirical_input(document)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("immune-qc-only", encode_immune_pathology_empirical(native_report), SCOPE)],
                [research([{"domain": IMMUNE_DOMAINS[1], "assay_ids": [assay["assay_id"]]}])],
            )
            report = compose_safety_evidence_ledger(request)
            coverage = report["coverage"][0]
            self.assertEqual(coverage["status"], "blocked_missing")
            self.assertEqual(coverage["coverage_status"], "not_assessed")
            self.assertIn("assay_qc_only_not_measurement", coverage["blocking_codes"])
            retained = next(item for item in coverage["native_identifier_statuses"] if item["id"] == assay["assay_id"])
            self.assertEqual(retained["status"], "not_assessed")
            domain = next(item for item in report["sources"][0]["native_domains"] if item["domain"] == IMMUNE_DOMAINS[1])
            self.assertTrue(any(item["assay_id"] == assay["assay_id"] for item in domain["native_evidence_snapshot"]["native_qc_assessments"]))

        document = self.clone_human_input("observations")
        requirement_id = next(item["requirement_id"] for item in document["requirements"] if item["domain"] == IMMUNE_DOMAINS[1])
        document["observations"] = [item for item in document["observations"] if item["requirement_id"] != requirement_id]
        native_report = assess_immune_pathology_empirical_input(document)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("immune-unobserved", encode_immune_pathology_empirical(native_report), SCOPE)],
                [research([{"domain": IMMUNE_DOMAINS[1], "endpoint_ids": [requirement_id]}])],
            )
            report = compose_safety_evidence_ledger(request)
            coverage = report["coverage"][0]
            self.assertEqual(coverage["coverage_status"], "not_assessed")
            self.assertIn("immune_endpoint_id_not_observed", coverage["blocking_codes"])
            domain = next(item for item in report["sources"][0]["native_domains"] if item["domain"] == IMMUNE_DOMAINS[1])
            self.assertTrue(any(item["requirement_id"] == requirement_id for item in domain["native_evidence_snapshot"]["native_requirements"]))

        document = self.clone_human_input("independent_units", "arms", "observations")
        unit = copy.deepcopy(next(item for item in document["independent_units"] if item["unit_id"] == "TEST-treated-core1"))
        unit["unit_id"] = "TEST-unselected-unit"
        document["independent_units"].append(unit)
        arm = copy.deepcopy(next(item for item in document["arms"] if item["arm_id"] == "TEST-arm-vehicle"))
        arm.update(arm_id="TEST-arm-unselected-hazard", control_kind="positive_hazard", unit_ids=[unit["unit_id"]])
        document["arms"].append(arm)
        observation = copy.deepcopy(next(
            item for item in document["observations"]
            if item["domain"] == IMMUNE_DOMAINS[1] and item["unit_id"] == "TEST-treated-core1"
        ))
        observation.update(observation_id="TEST-unselected-observation", unit_id=unit["unit_id"], arm_id=arm["arm_id"])
        document["observations"].append(observation)
        native_report = assess_immune_pathology_empirical_input(document)
        unselected = next(item for item in native_report["observation_assessments"] if item["observation_id"] == observation["observation_id"])
        self.assertEqual(unselected["empirical_status"], "not_selected")
        requirement = self.occurrence_requirement(native_report, unselected)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("immune-unselected", encode_immune_pathology_empirical(native_report), SCOPE)],
                [research([requirement])],
            )
            report = compose_safety_evidence_ledger(request)
            coverage = report["coverage"][0]
            self.assertEqual(coverage["status"], "blocked_insufficient")
            self.assertIn("native_identifier_not_selected", coverage["blocking_codes"])
            self.assertIn("immune_occurrence_not_selected", coverage["blocking_codes"])
            retained = next(item for item in coverage["native_identifier_statuses"] if item["id"] == unit["unit_id"])
            self.assertEqual(retained["status"], "not_selected")
            self.assertIn("unselected_observation", retained["native_blocking_codes"])

    def test_immune_synthetic_proxy_qc_failed_and_not_assessed_occurrences_fail_closed(self):
        for label in ("synthetic", "proxy", "qc", "not_assessed"):
            with self.subTest(case=label), tempfile.TemporaryDirectory() as directory:
                document = self.clone_human_input("observations", "qc_records")
                observation = next(
                    item for item in document["observations"]
                    if item["domain"] == IMMUNE_DOMAINS[1] and item["unit_id"] == "TEST-treated-core1"
                )
                if label == "synthetic":
                    observation["provenance"] = self.immune_helpers["provenance"]("synthetic")
                elif label == "proxy":
                    observation["direct_measurement"] = False
                elif label == "not_assessed":
                    observation.update(
                        status="not_assessed", status_reason="TEST-ONLY not assessed", native_value=None,
                        detection_status="not_applicable", lod=None, loq=None,
                    )
                else:
                    qc = next(item for item in document["qc_records"] if item["assay_id"] == observation["assay_id"])
                    qc["status"] = "failed"
                native_report = assess_immune_pathology_empirical_input(document)
                assessment = next(item for item in native_report["observation_assessments"] if item["observation_id"] == observation["observation_id"])
                requirement = self.occurrence_requirement(native_report, assessment)
                request = self.write_request(
                    directory,
                    [("immune-occurrence", encode_immune_pathology_empirical(native_report), SCOPE)],
                    [research([requirement])],
                )
                report = compose_safety_evidence_ledger(request)
                coverage = report["coverage"][0]
                self.assertEqual(coverage["status"], "blocked_synthetic" if label == "synthetic" else "blocked_insufficient")
                self.assertIn("native_identifier_synthetic" if label == "synthetic" else "native_identifier_insufficient", coverage["blocking_codes"])
                retained = next(item for item in coverage["native_identifier_statuses"] if item["id"] == assessment["unit_id"] and item["status"] == assessment["empirical_status"])
                self.assertEqual(retained["status"], assessment["empirical_status"])
                self.assertTrue(retained["native_blocking_reasons"])

    def test_immune_forged_status_cohorts_qc_gates_readiness_summaries_schedules_and_resources(self):
        mutations = (
            ("ledger-status", lambda doc: doc["evidence_ledger"]["antigen_specific_humoral_immunogenicity"].update(status="not_assessed")),
            ("cohort-count", lambda doc: doc["domain_summaries"][IMMUNE_DOMAINS[3]]["cohort_accounting"][0].update(allocated_n=0)),
            ("common-completer", lambda doc: doc["domain_summaries"][IMMUNE_DOMAINS[4]].update(common_completer_map=[])),
            ("qc", lambda doc: doc["qc_assessments"][0].update(declared_status="failed")),
            ("observation-assessment", lambda doc: doc["observation_assessments"][0].update(actual_time=Decimal(999))),
            ("administration-assessment", lambda doc: doc["administration_assessments"][0].update(blocking_reasons=["forged"])),
            ("gate", lambda doc: doc["evidence_gates"][IMMUNE_DOMAINS[1]].update(gate_passed_for_research_evidence=False)),
            ("readiness", lambda doc: doc["readiness"].update(clinical_ready=True)),
            ("claim", lambda doc: next(iter(doc["biological_and_clinical_claim_gates"].values())).update(claim_supported=True)),
            ("research-completeness", lambda doc: doc["research_completeness"].update(gate_passed_for_research_evidence=False)),
            ("summary", lambda doc: doc["domain_summaries"][IMMUNE_DOMAINS[1]].update(required_combinations=0)),
            ("input-summary", lambda doc: doc["input_summary"].update(observation_count=0)),
            ("resource", lambda doc: doc["resource_usage"]["observations"].update(used=0)),
            ("candidate-scopes", lambda doc: doc["resource_usage"]["candidate_scopes"].update(used=0)),
            ("regimen", lambda doc: doc["regimen"].update(rechallenge_time=Decimal(999))),
            ("d6-schedule", lambda doc: doc["evidence_ledger"]["post_cessation_resolution_and_rechallenge"].update(final_horizon=Decimal(999))),
            ("native-value", lambda doc: doc["observations"][0].update(native_value=Decimal(999))),
        )
        for label, mutation in mutations:
            with self.subTest(forgery=label), tempfile.TemporaryDirectory() as directory:
                document = copy.deepcopy(self.human_document)
                mutation(document)
                request = self.write_request(
                    directory,
                    [("immune-forged", encode_immune_pathology_empirical(document), SCOPE)],
                    [research([{"domain": IMMUNE_DOMAINS[1]}])],
                )
                with self.assertRaisesRegex(ValueError, "native identities|invalid native reconstruction|inconsistent"):
                    compose_safety_evidence_ledger(request)

    def test_immune_exact_scope_sha_bytes_whitespace_and_analysis_kind(self):
        synthetic_scope = self.synthetic_input["scope_id"]
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(directory, [("immune-scope", self.synthetic_raw, "other-scope")], [research([{"domain": IMMUNE_DOMAINS[0]}], scope="other-scope")])
            with self.assertRaisesRegex(ValueError, "scope_id does not match"):
                compose_safety_evidence_ledger(request)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(directory, [("immune-bytes", self.synthetic_raw, synthetic_scope)], [research([{"domain": IMMUNE_DOMAINS[0]}], scope=synthetic_scope)])
            document = json.loads(request.read_text())
            document["reports"][0]["bytes"] -= 1
            request.write_bytes(encoded(document))
            with self.assertRaisesRegex(ValueError, "byte count mismatch"):
                compose_safety_evidence_ledger(request)
            document = json.loads(request.read_text())
            document["reports"][0]["bytes"] = len(self.synthetic_raw)
            document["reports"][0]["sha256"] = "0" * 64
            request.write_bytes(encoded(document))
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                compose_safety_evidence_ledger(request)
        with tempfile.TemporaryDirectory() as directory:
            raw = self.synthetic_raw + b"\n"
            request = self.write_request(directory, [("immune-whitespace", raw, synthetic_scope)], [research([{"domain": IMMUNE_DOMAINS[0]}], scope=synthetic_scope)])
            document = json.loads(request.read_text())
            document["reports"][0]["bytes"] = len(self.synthetic_raw)
            request.write_bytes(encoded(document))
            with self.assertRaisesRegex(ValueError, "byte count mismatch"):
                compose_safety_evidence_ledger(request)
        with tempfile.TemporaryDirectory() as directory:
            document = copy.deepcopy(self.human_document)
            document["analysis_kind"] = "forged-analysis"
            request = self.write_request(directory, [("immune-kind", encode_immune_pathology_empirical(document), SCOPE)], [research([{"domain": IMMUNE_DOMAINS[0]}])])
            with self.assertRaisesRegex(ValueError, "inconsistent immune-pathology"):
                compose_safety_evidence_ledger(request)

    def test_immune_identical_source_ambiguous_and_contradictory_without_winner(self):
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("immune-a", self.human_raw, SCOPE), ("immune-b", self.human_raw, SCOPE)],
                [research([{"domain": IMMUNE_DOMAINS[1]}])],
            )
            report = compose_safety_evidence_ledger(request)
            self.assertEqual(report["coverage"][0]["status"], "blocked_ambiguous")
            self.assertEqual(report["claims"][0]["status"], "blocked_ambiguous")
            self.assertEqual(report["conflicts"][0]["kind"], "ambiguous_duplicate_source_coverage")
            self.assertEqual(len(report["coverage"][0]["source_refs"]), 2)
        document = self.clone_human_input("evidence_ledger")
        document["evidence_ledger"]["antigen_specific_humoral_immunogenicity"]["status"] = "insufficient"
        insufficient_raw = encode_immune_pathology_empirical(assess_immune_pathology_empirical_input(document))
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("immune-complete", self.human_raw, SCOPE), ("immune-insufficient", insufficient_raw, SCOPE)],
                [research([{"domain": IMMUNE_DOMAINS[1]}])],
            )
            report = compose_safety_evidence_ledger(request)
            self.assertEqual(report["coverage"][0]["status"], "blocked_contradictory")
            self.assertEqual(report["claims"][0]["status"], "blocked_contradictory")
            self.assertEqual(report["conflicts"][0]["kind"], "unresolved_evidence_status_conflict")

    def test_immune_exact_decimal_native_values_and_mixed_legacy_float_encoding(self):
        document = self.clone_human_input("observations")
        observation = next(
            item for item in document["observations"]
            if item["domain"] == IMMUNE_DOMAINS[1] and isinstance(item["native_value"], Decimal)
        )
        exact_value = Decimal("1.2500000000000000000000000001")
        exact_loq = Decimal("0.0500000000000000000000000001")
        observation.update(native_value=exact_value, loq=exact_loq)
        native_report = assess_immune_pathology_empirical_input(document)
        raw = encode_immune_pathology_empirical(native_report)
        assessment = next(item for item in native_report["observation_assessments"] if item["observation_id"] == observation["observation_id"])
        requirement = self.occurrence_requirement(native_report, assessment)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(directory, [("immune-exact", raw, SCOPE)], [research([requirement])])
            report = compose_safety_evidence_ledger(request)
            retained = next(
                item
                for domain in report["sources"][0]["native_domains"]
                for item in domain["native_evidence_snapshot"]["native_observations"]
                if item["observation_id"] == observation["observation_id"]
            )
            self.assertEqual(retained["native_value"], exact_value)
            self.assertEqual(retained["loq"], exact_loq)
            output = encode_safety_evidence_ledger(report)
            self.assertIn(str(exact_value).encode(), output)
            self.assertIn(str(exact_loq).encode(), output)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("immune-exact", raw, SCOPE), ("legacy-pigmentation", self.mixed_legacy_raw, SCOPE)],
                [research([requirement, {"domain": PIGMENTATION_EMPIRICAL_DOMAINS[0]}])],
            )
            mixed = encode_safety_evidence_ledger(compose_safety_evidence_ledger(request))
            self.assertIn(str(exact_value).encode(), mixed)
            self.assertIn(b"-0.30000000000000004", mixed)
            self.assertNotIn(b"1.250000000000000000000000000100000000000000000000", mixed)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("legacy-pigmentation", self.mixed_legacy_raw, SCOPE)],
                [research([{"domain": PIGMENTATION_EMPIRICAL_DOMAINS[0]}])],
            )
            legacy_report = compose_safety_evidence_ledger(request)
            legacy_output = encode_safety_evidence_ledger(legacy_report)
            self.assertEqual(legacy_output, encoded(legacy_report))
            self.assertNotIn(b"immune_pathology_empirical", legacy_output)

    def test_immune_recursive_reorder_and_stdout_file_deterministic_replay(self):
        document = self.clone_human_input()
        reordered = self.immune_helpers["reverse_arrays"](document)
        self.assertEqual(encode_immune_pathology_empirical(assess_immune_pathology_empirical_input(reordered)), self.human_raw)
        claims = [
            research(self.exact_requirements(self.human_document) + [{"domain": PIGMENTATION_EMPIRICAL_DOMAINS[0]}]),
            biological([{"domain": domain} for domain in IMMUNE_DOMAINS]),
        ]
        specs = [("immune-a", self.human_raw, SCOPE), ("legacy-pigmentation", self.mixed_legacy_raw, SCOPE)]
        with tempfile.TemporaryDirectory() as first_dir, tempfile.TemporaryDirectory() as second_dir:
            first_request = self.write_request(first_dir, specs, claims)
            reversed_claims = copy.deepcopy(claims)
            for claim in reversed_claims:
                claim["requirements"].reverse()
            reversed_claims.reverse()
            second_request = self.write_request(second_dir, list(reversed(specs)), reversed_claims)
            first = encode_safety_evidence_ledger(compose_safety_evidence_ledger(first_request))
            second = encode_safety_evidence_ledger(compose_safety_evidence_ledger(second_request))
            self.assertEqual(first, second)
            self.assertTrue(first.endswith(b"\n"))
            self.assertEqual(json.loads(first)["schema_id"], SCHEMA_ID)

    def test_immune_resource_ceilings_candidate_scopes_and_bounded_selector_gap_work(self):
        self.assertGreater(self.human_document["resource_usage"]["candidate_scopes"]["used"], 0)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("immune-resource", self.human_raw, SCOPE)],
                [research(self.exact_requirements(self.human_document))],
            )
            for constant, message in (
                ("MAX_IMMUNE_SELECTOR_OCCURRENCES", "selector occurrence work exceeds 0"),
                ("MAX_IMMUNE_GAP_WORK", "selector/gap work exceeds 0"),
                ("MAX_IMMUNE_CANDIDATE_SCOPES", "candidate scopes exceed 0"),
            ):
                with self.subTest(cap=constant), mock.patch.object(ledger_module, constant, 0), self.assertRaisesRegex(ValueError, message):
                    compose_safety_evidence_ledger(request)
            report = compose_safety_evidence_ledger(request)
            self.assertGreater(report["resource_usage"]["immune_selector_occurrences"]["used"], 0)
            self.assertGreater(report["resource_usage"]["immune_selector_gap_work"]["used"], 0)
            with mock.patch.object(ledger_module, "MAX_OUTPUT_BYTES", 24), self.assertRaisesRegex(ValueError, "serialized bytes"):
                encode_safety_evidence_ledger(report)

    def test_committed_immune_artifact_request_replay_no_clobber_and_all_legacy_preservation(self):
        request_path = EXAMPLE_DIR / "request_immune_pathology.json"
        native_path = EXAMPLE_DIR / "immune_pathology_empirical.json"
        native_raw = native_path.read_bytes()
        request_raw = request_path.read_bytes()
        self.assertEqual(len(native_raw), 44441)
        self.assertEqual(hashlib.sha256(native_raw).hexdigest(), "40dc8fc0ce96bbba1363ea1408e9e0ee8b5b3cf357dd89694ef85725a95e38e2")
        self.assertEqual(len(request_raw), 2383)
        self.assertEqual(hashlib.sha256(request_raw).hexdigest(), "f3468a9a17931143a3204f7913f3becae2edbe84008436f5bbfaf839aa0601da")
        self.assertEqual(native_raw, encode_immune_pathology_empirical(assess_immune_pathology_empirical_input(self.synthetic_input)))
        request_document = json.loads(request_raw)
        self.assertEqual(request_document["reports"][0]["bytes"], len(native_raw))
        self.assertEqual(request_document["reports"][0]["sha256"], hashlib.sha256(native_raw).hexdigest())
        for claim in request_document["claims"]:
            self.assertEqual({item["domain"] for item in claim["requirements"]}, set(IMMUNE_DOMAINS))
            self.assertEqual(len(claim["requirements"]), 6)
        prior_pins = {
            "calibration.json": "e9c2321db31c112eca9b499bf7824860d4f850096e0a3d78925137bf546828f8",
            "chromatin_multiomic_empirical.json": "108f9eacf549265d397b01bd831f9b18761bae2712e240443c707f4f99f687ab",
            "clonal.json": "82b2c9a8d0c964e2362e370b4f4232cb1965a40bacbc982fb74fb81d71bca900",
            "clonal_spatial_empirical.json": "f82108b4c621b5702226181640dae464236b5a219598bcc72e7125a0ba51dc08",
            "epigenetic.json": "7737c956a50afce7331e3425ebe8099a1cc4ae764861c97c0cfef20547a613f5",
            "organismal_exposure_empirical.json": "452f543d3d2b99ff6ba2e9e5d84c058e7e7a25aa9b1cf4754e6e42ac5e1c9070",
            "organismal_function_empirical.json": "619adaec0c36aa7063137aabc29d814be0073af075c13ea3420dd1770e572184",
            "pigmentation.json": "1917b36f776a3cd408e3776328f738724e587b3461d8f08a3a53c8a0d74adc9d",
            "pigmentation_empirical.json": "fc4fa2d0dcf4e984195234b177dfbd78a9b34d81402c333adec96d7e0e44c881",
            "request.json": "70c85766e50246e632600f6a1aa6e1fa5256a7ed087dd68195fe14bf2049e376",
            "request_chromatin_multiomic.json": "d365587a2a8fa240dd2e9c36052e2163c3696169dbeba3fceb47d1f69e148436",
            "request_organismal_exposure.json": "6f34cfe0ccac4f614db017f5173004016a821bcbaf078c8c9561d878263efc6a",
            "request_organismal_function.json": "538f84287c4cbe1bf4310aed0cb9c57b749ad4f11e557106c1727a644c0670f9",
            "request_pigmentation_empirical.json": "a7bcbcbaba5d86e4a885a9baa37e9110ed46f9866f28775908d37708e59a6aaf",
            "spatial.json": "e9b97a266f557396252ca3f1b0c0092c185d0ad13197cabeb9944984c1cd1608",
        }
        self.assertEqual(len(prior_pins), 15)
        for name, digest in prior_pins.items():
            self.assertEqual(hashlib.sha256((EXAMPLE_DIR / name).read_bytes()).hexdigest(), digest, name)
        before = {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in EXAMPLE_DIR.glob("*.json")}
        with tempfile.TemporaryDirectory() as directory:
            outputs = []
            for name in ("first.json", "second.json"):
                target = Path(directory) / name
                with redirect_stdout(io.StringIO()) as stdout:
                    self.assertEqual(main([
                        "compose-safety-evidence-ledger", "--request", str(request_path), "--out", str(target),
                    ]), 0)
                    self.assertEqual(target.read_bytes(), stdout.getvalue().encode("utf-8"))
                outputs.append(target.read_bytes())
            self.assertEqual(outputs[0], outputs[1])
            self.assertEqual(len(outputs[0]), 119949)
            self.assertEqual(hashlib.sha256(outputs[0]).hexdigest(), "2b70e8526d9b15d5d813d41d9b905ba2f958c50194e2ae79ff09898b26fb3072")
            report = json.loads(outputs[0], parse_float=Decimal)
            claims = {claim["claim_kind"]: claim for claim in report["claims"]}
            self.assertEqual(claims["research_evidence_completeness"]["status"], "blocked_missing")
            self.assertFalse(claims["research_evidence_completeness"]["claim_supported"])
            self.assertEqual(claims["biological_or_clinical"]["status"], "blocked_biological_or_clinical_nonclaim")
            self.assertFalse(claims["biological_or_clinical"]["claim_supported"])
            self.assertTrue(all(item["status"] == "blocked_missing" for item in report["coverage"]))
            self.assertTrue(all(value is False for key, value in report["readiness"].items() if isinstance(value, bool)))
            self.assertEqual(report["sources"][0]["parameterization_status"], "not_assessed")
            self.assertEqual(report["sources"][0]["native_resource_usage"]["candidate_scopes"]["used"], 0)
            self.assertFalse(report["composition"]["public_assessment_entrypoints_invoked"])
            original = outputs[0]
            with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught:
                main(["compose-safety-evidence-ledger", "--request", str(request_path), "--out", str(Path(directory) / "first.json")])
            self.assertEqual(caught.exception.code, 2)
            self.assertIn("append-only", stderr.getvalue())
            self.assertEqual(stdout.getvalue(), "")
            self.assertEqual((Path(directory) / "first.json").read_bytes(), original)
        after = {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in EXAMPLE_DIR.glob("*.json")}
        self.assertEqual(before, after)
        composed_pins = {
            "request.json": "ee91631f935e47c2722877b3bdfe7467bc09ecea72c13449d78aa2d02de358ac",
            "request_chromatin_multiomic.json": "69ed6d5f8eb50e6d0641c3f4f6d567fcb983a98d7eace7597c4796166f26b162",
            "request_organismal_function.json": "418cc80b58e6a38a8cc6b5feec22b995b8eaae2d9e83e7d7c76f21c23c00c71c",
            "request_pigmentation_empirical.json": "e1c97974a2f0bcb19fa61215cd9dd84c83dd87cb85f0d0747f7eae655e677c07",
            "request_organismal_exposure.json": "e9a59ae2e652d5f524af3382d846182e8d46913c8f674699785d31bc4dc2c374",
        }
        for name, digest in composed_pins.items():
            output = encode_safety_evidence_ledger(compose_safety_evidence_ledger(EXAMPLE_DIR / name))
            self.assertEqual(hashlib.sha256(output).hexdigest(), digest, name)
            self.assertNotIn(b"immune_pathology_empirical", output, name)

    def test_immune_conditional_compatibility_nonclaims_and_cli_malformed_no_output(self):
        exposure_raw = (EXAMPLE_DIR / "organismal_exposure_empirical.json").read_bytes()
        exposure_scope = json.loads(exposure_raw)["scope_id"]
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("immune-synthetic", self.synthetic_raw, self.synthetic_input["scope_id"]), ("exposure-synthetic", exposure_raw, exposure_scope)],
                [research(
                    [{"domain": domain} for domain in IMMUNE_DOMAINS], scope=self.synthetic_input["scope_id"],
                ), research(
                    [{"domain": domain} for domain in EXPOSURE_DOMAINS], scope=exposure_scope, claim_id="exposure-research",
                )],
            )
            report = compose_safety_evidence_ledger(request)
            compatibility = next(item for item in report["compatibilities"] if immune_module.SCHEMA_ID in item["schema_ids"])
            self.assertTrue(set(immune_module.NONCLAIMS) <= set(compatibility["incompatibility_codes"]))
            self.assertFalse(compatibility["numerical_pooling_authorized"])
            self.assertFalse(compatibility["parameter_transfer_authorized"])
            self.assertTrue(set(immune_module.NONCLAIMS) <= set(report["readiness"]["nonclaim_codes"]))
            self.assertFalse(report["readiness"]["clinical_ready"])
            for limitation in ledger_module.IMMUNE_PATHOLOGY_EMPIRICAL_LIMITATIONS:
                self.assertIn(limitation, report["limitations"])
        with tempfile.TemporaryDirectory() as directory:
            forged = copy.deepcopy(self.complete_document)
            forged["readiness"]["clinical_ready"] = True
            request = self.write_request(
                directory,
                [("immune-forged-cli", encode_immune_pathology_empirical(forged), SCOPE)],
                [research([{"domain": IMMUNE_DOMAINS[0]}])],
            )
            output = Path(directory) / "new" / "report.json"
            with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught:
                main(["compose-safety-evidence-ledger", "--request", str(request), "--out", str(output)])
            self.assertEqual(caught.exception.code, 2)
            self.assertIn("native identities", stderr.getvalue())
            self.assertNotIn("Traceback", stderr.getvalue())
            self.assertEqual(stdout.getvalue(), "")
            self.assertFalse(output.exists())
            request.write_bytes(b'{"schema_id": 1, "schema_id": 2}')
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                main(["compose-safety-evidence-ledger", "--request", str(request), "--out", str(output)])
            self.assertFalse(output.exists())


class ReproductiveDevelopmentalLedgerChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reproductive_helpers = _load_test_vars("test_reproductive_developmental_empirical")
        scope_arguments = {
            "human_in_utero": ("human",),
            "animal_in_utero": ("animal",),
            "human_embryo_culture": ("human", "preimplantation_culture"),
            "animal_postimplantation_support": ("animal", "postimplantation_embryo_support"),
            "animal_artificial_womb": ("animal", "artificial_womb_fetal_support"),
            "animal_multigenerational": ("animal", "in_utero", True),
        }
        cls.base_animal_input = {**cls.reproductive_helpers["measured_document"]("animal"), "scope_id": SCOPE}
        cls.complete_documents = {}
        cls.complete_raw = {}
        for name, arguments in scope_arguments.items():
            document = cls.base_animal_input if name == "animal_in_utero" else {**cls.reproductive_helpers["measured_document"](*arguments), "scope_id": SCOPE}
            native_report = assess_reproductive_developmental_empirical_input(document)
            cls.complete_documents[name] = native_report
            cls.complete_raw[name] = encode_reproductive_developmental_empirical(native_report)
        cls.complete_document = cls.complete_documents["animal_in_utero"]
        cls.synthetic_input = json.loads(
            (REPO_ROOT / "examples" / "reproductive_developmental_empirical_demo.json").read_text(encoding="utf-8")
        )
        cls.synthetic_raw = (EXAMPLE_DIR / "reproductive_developmental_empirical.json").read_bytes()
        pigmentation_helpers = _load_test_vars("test_pigmentation_empirical")
        cls.mixed_legacy_raw = encode_pigmentation_evidence(
            assess_pigmentation_evidence_input({**pigmentation_helpers["measured_document"](), "scope_id": SCOPE})
        )
        cls.input_by_domain = {}
        cls.documents_by_domain = {}
        cls.raw_by_domain = {}

    @classmethod
    def domain_input(cls, domain):
        if domain in cls.input_by_domain:
            return copy.deepcopy(cls.input_by_domain[domain])
        document = copy.deepcopy(cls.base_animal_input)
        document["requirements"] = [item for item in document["requirements"] if item["domain"] == domain]
        document["assays"] = [item for item in document["assays"] if item["domain"] == domain]
        assay_ids = {item["assay_id"] for item in document["assays"]}
        document["qc_records"] = [item for item in document["qc_records"] if item["assay_id"] in assay_ids]
        document["observations"] = [item for item in document["observations"] if item["domain"] == domain]
        for native_domain, ledger_key in reproductive_module.DOMAIN_LEDGER_KEYS.items():
            if native_domain == domain:
                continue
            document["evidence_ledger"][ledger_key].update(
                status="not_assessed", treated_arm_ids=[], comparator_arm_ids=[],
                required_requirement_ids=[], requirements_prespecified=False,
                declared_common_completer_cluster_ids=[],
            )
        cls.input_by_domain[domain] = copy.deepcopy(document)
        return document

    @classmethod
    def raw_for_domain(cls, domain):
        if domain not in cls.raw_by_domain:
            report = assess_reproductive_developmental_empirical_input(cls.domain_input(domain))
            cls.documents_by_domain[domain] = report
            cls.raw_by_domain[domain] = encode_reproductive_developmental_empirical(report)
        return cls.raw_by_domain[domain]

    def write_request(self, directory, report_specs, claims, *, ledger_id="test-reproductive-ledger"):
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
        path = root / "request.json"
        path.write_bytes(encoded({
            "schema_id": INPUT_SCHEMA_ID,
            "ledger_id": ledger_id,
            "reports": reports,
            "claims": claims,
        }))
        return path

    def occurrence_requirement(self, native_report, assessment):
        selected = {
            "domain": assessment["domain"],
            "generation_ids": [assessment["generation_id"]],
            "endpoint_ids": [assessment["requirement_id"]],
            "unit_ids": [assessment["subject_id"]],
            "assay_ids": [assessment["assay_id"]],
        }
        selector = {
            "parent": "parent_ids",
            "mating": "mating_ids",
            "pregnancy": "pregnancy_ids",
            "birth_cohort": "birth_cohort_ids",
            "conceptus": "conceptus_ids",
            "support_episode": "support_episode_ids",
            "offspring": "offspring_ids",
            "stage_transition": None,
        }[assessment["subject_kind"]]
        if selector is not None:
            selected[selector] = [assessment["subject_id"]]
        return selected

    def exact_requirements(self, native_report, domains=None):
        domains = native_report["research_completeness"]["applicable_domains"] if domains is None else domains
        return [
            self.occurrence_requirement(
                native_report,
                next(
                    item for item in native_report["observation_assessments"]
                    if item["domain"] == domain and item["empirical_status"] == "measured_declared"
                ),
            )
            for domain in domains
        ]

    def test_reproductive_all_positive_scopes_private_once_eight_snapshots_and_review_ceiling(self):
        registry_fields = {
            "native_strata": "strata",
            "native_arms": "arms",
            "native_formulations": "formulations",
            "native_assignment_clusters": "assignment_clusters",
            "native_parents": "parents",
            "native_matings": "matings",
            "native_pregnancies": "pregnancies",
            "native_birth_cohorts": "birth_cohorts",
            "native_conceptuses": "conceptuses",
            "native_support_episodes": "support_episodes",
            "native_offspring": "offspring",
            "native_generations": "generations",
            "native_lineage_links": "lineage_links",
            "native_stage_transitions": "stage_transitions",
            "native_requirements": "requirements",
            "native_assays": "assays",
            "native_qc_records": "qc_records",
            "native_observations": "observations",
            "native_observation_assessments": "observation_assessments",
            "native_qc_assessments": "qc_assessments",
        }
        for name, native_report in self.complete_documents.items():
            requirements = self.exact_requirements(native_report)
            with self.subTest(scope=name), tempfile.TemporaryDirectory() as directory:
                request = self.write_request(
                    directory,
                    [("reproductive-a", self.complete_raw[name], SCOPE)],
                    [research(requirements), biological([{"domain": domain} for domain in REPRODUCTIVE_DOMAINS])],
                )
                with (
                    mock.patch.object(
                        ledger_module,
                        "_validate_reproductive_developmental_empirical_report",
                        wraps=ledger_module._validate_reproductive_developmental_empirical_report,
                    ) as private_validator,
                    mock.patch(
                        "baseevidence.reproductive_developmental_empirical._build_report",
                        wraps=reproductive_module._build_report,
                    ) as private_builder,
                    mock.patch("baseevidence.reproductive_developmental_empirical.assess_reproductive_developmental_empirical_input") as assessor,
                    mock.patch("baseevidence.immune_pathology_empirical.assess_immune_pathology_empirical_input") as immune_assessor,
                    mock.patch("baseevidence.organismal_exposure_empirical.assess_organismal_exposure_empirical_input") as exposure_assessor,
                    mock.patch("baseevidence.organismal_function_empirical.assess_organismal_function_empirical_input") as organismal_assessor,
                    mock.patch("baseevidence.clonal_dynamics.simulate_clonal_dynamics_input") as simulator,
                    mock.patch("baseevidence.epigenetic_calibration.calibrate_epigenetic_dynamics_input") as calibrator,
                ):
                    report = compose_safety_evidence_ledger(request)
                private_validator.assert_called_once()
                private_builder.assert_not_called()
                for function in (assessor, immune_assessor, exposure_assessor, organismal_assessor, simulator, calibrator):
                    function.assert_not_called()
                source = report["sources"][0]
                self.assertEqual(source["schema_id"], reproductive_module.SCHEMA_ID)
                self.assertEqual(source["analysis_kind"], reproductive_module.ANALYSIS_KIND)
                self.assertEqual(source["native_resource_usage"], native_report["resource_usage"])
                self.assertEqual(source["native_research_completeness"], native_report["research_completeness"])
                self.assertEqual(source["native_input_summary"], native_report["input_summary"])
                self.assertEqual(source["native_nonclaims"], native_report["nonclaims"])
                self.assertEqual(source["native_inference_boundaries"], native_report["inference_boundaries"])
                self.assertEqual(source["native_stage_transition_accounting"], native_report["stage_transition_accounting"])
                for adapted_field, native_field in registry_fields.items():
                    self.assertEqual(source[adapted_field], native_report[native_field], adapted_field)
                for adapted_field, native_field in (
                    ("native_scope", "scope"),
                    ("native_support_context", "support_context"),
                    ("native_research_scope", "research_scope"),
                    ("native_intervention", "intervention"),
                    ("native_administration_route", "administration_route"),
                    ("native_target", "target"),
                ):
                    self.assertEqual(source[adapted_field], native_report[native_field])
                self.assertTrue(all(value is False for value in source["native_readiness"].values()))
                self.assertEqual(set(source["native_identifier_inventory"]), set(ledger_module.REPRODUCTIVE_SELECTOR_KINDS))
                self.assertNotIn("TEST-cluster-treated-F0-A", source["native_identifier_inventory"]["unit_ids"])
                self.assertFalse(any("device-run" in item or "culture-run" in item for item in source["native_identifier_inventory"]["unit_ids"]))
                domains = {item["domain"]: item for item in source["native_domains"]}
                self.assertEqual(set(domains), set(REPRODUCTIVE_DOMAINS))
                assay_domains = {item["assay_id"]: item["domain"] for item in native_report["assays"]}
                for domain in REPRODUCTIVE_DOMAINS:
                    domain_record = domains[domain]
                    self.assertEqual(
                        set(domain_record["identifier_inventory"]),
                        {"region_ids", "locus_ids", "axis_ids", *ledger_module.REPRODUCTIVE_SELECTOR_KINDS},
                    )
                    snapshot = domain_record["native_evidence_snapshot"]
                    self.assertEqual(snapshot["summary"], native_report["domain_summaries"][domain])
                    self.assertEqual(snapshot["native_evidence_ledger"], native_report["evidence_ledger"][reproductive_module.DOMAIN_LEDGER_KEYS[domain]])
                    self.assertEqual(snapshot["native_requirements"], [item for item in native_report["requirements"] if item["domain"] == domain])
                    self.assertEqual(snapshot["native_observations"], [item for item in native_report["observations"] if item["domain"] == domain])
                    self.assertEqual(snapshot["native_observation_assessments"], [item for item in native_report["observation_assessments"] if item["domain"] == domain])
                    self.assertEqual(snapshot["native_qc_assessments"], [item for item in native_report["qc_assessments"] if assay_domains[item["assay_id"]] == domain])
                    if domain == reproductive_module.D5:
                        self.assertEqual(snapshot["native_stage_transitions"], native_report["stage_transitions"])
                        self.assertEqual(snapshot["native_stage_transition_accounting"], native_report["stage_transition_accounting"])
                research_coverages = [item for item in report["coverage"] if item["claim_id"] == "research-claim"]
                self.assertEqual(len(research_coverages), len(requirements))
                self.assertTrue(all(item["status"] == "satisfied_measured_complete" for item in research_coverages))
                claims = {claim["claim_kind"]: claim for claim in report["claims"]}
                self.assertEqual(claims["research_evidence_completeness"]["status"], "eligible_for_scoped_human_review")
                self.assertTrue(claims["research_evidence_completeness"]["claim_supported"])
                self.assertEqual(claims["biological_or_clinical"]["status"], "blocked_biological_or_clinical_nonclaim")
                self.assertFalse(claims["biological_or_clinical"]["claim_supported"])
                self.assertFalse(report["readiness"]["clinical_ready"])
                self.assertFalse(report["composition"]["public_assessment_entrypoints_invoked"])
                self.assertFalse(report["composition"]["numerical_metrics_pooled"])
                self.assertTrue(set(reproductive_module.NONCLAIMS) <= set(report["readiness"]["nonclaim_codes"]))
                self.assertGreater(report["resource_usage"]["reproductive_candidate_scopes"]["used"], 0)
                self.assertGreater(report["resource_usage"]["reproductive_selector_occurrences"]["used"], 0)

    def test_reproductive_selector_inventory_all_eleven_missing_guards_duplicates_and_caps(self):
        d3_raw = self.raw_for_domain(reproductive_module.D3)
        native_report = self.documents_by_domain[reproductive_module.D3]
        assessment = next(
            item for item in native_report["observation_assessments"]
            if item["domain"] == reproductive_module.D3 and item["subject_kind"] == "mating"
            and item["empirical_status"] == "measured_declared"
        )
        requirement = self.occurrence_requirement(native_report, assessment)
        kinds = ledger_module.REPRODUCTIVE_SELECTOR_KINDS
        for kind in kinds:
            requirement[kind] = requirement.get(kind, []) + [f"missing-{kind[:-1]}"]
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(directory, [("reproductive-missing", d3_raw, SCOPE)], [research([requirement])])
            coverage = compose_safety_evidence_ledger(request)["coverage"][0]
            self.assertEqual(coverage["status"], "blocked_missing")
            self.assertEqual(coverage["coverage_status"], "missing")
            for kind in kinds:
                self.assertEqual(coverage[f"missing_{kind}"], [f"missing-{kind[:-1]}"])
            self.assertEqual(coverage["gap_ids"], sorted(f"{kind[:-1]}:missing-{kind[:-1]}" for kind in kinds))
            self.assertIn("requested_identifier_gap", coverage["blocking_codes"])
        synthetic_scope = self.synthetic_input["scope_id"]
        for kind in kinds[:8]:
            with self.subTest(guard=kind), tempfile.TemporaryDirectory() as directory:
                request = self.write_request(
                    directory,
                    [("reproductive-guard", self.synthetic_raw, synthetic_scope)],
                    [research([{"domain": PIGMENTATION_EMPIRICAL_DOMAINS[0], kind: ["invalid"]}], scope=synthetic_scope)],
                )
                with self.assertRaisesRegex(
                    ValueError,
                    rf"claims\[0\]\.requirements\[0\]\.{kind} is not supported for domain .*supported only for .*reproductive/developmental empirical",
                ):
                    compose_safety_evidence_ledger(request)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("reproductive-guard", self.synthetic_raw, synthetic_scope)],
                [research([{"domain": reproductive_module.D1, "region_ids": ["invalid"]}], scope=synthetic_scope)],
            )
            with self.assertRaisesRegex(
                ValueError,
                r"claims\[0\]\.requirements\[0\]\.region_ids is not supported for domain .*supported only for ",
            ):
                compose_safety_evidence_ledger(request)
            duplicate = {"domain": reproductive_module.D1, "parent_ids": ["duplicate", "duplicate"]}
            request = self.write_request(directory, [("reproductive-duplicate", self.synthetic_raw, synthetic_scope)], [research([duplicate], scope=synthetic_scope)])
            with self.assertRaisesRegex(ValueError, "exact unique IDs"):
                compose_safety_evidence_ledger(request)
            request = self.write_request(
                directory,
                [("reproductive-cap", self.synthetic_raw, synthetic_scope)],
                [research([{"domain": reproductive_module.D1, "parent_ids": ["one", "two"]}], scope=synthetic_scope)],
            )
            with mock.patch.object(ledger_module, "MAX_IDS_PER_KIND", 1), self.assertRaisesRegex(ValueError, "exceeds 1 entries"):
                compose_safety_evidence_ledger(request)

    def test_reproductive_joint_partial_mismatch_valid_union_and_generation_isolation(self):
        d3_raw = self.raw_for_domain(reproductive_module.D3)
        native_report = self.documents_by_domain[reproductive_module.D3]
        eligible = [
            item for item in native_report["observation_assessments"]
            if item["domain"] == reproductive_module.D3 and item["subject_kind"] == "mating"
            and item["empirical_status"] == "measured_declared"
        ]
        first = eligible[0]
        second = next(
            item for item in eligible
            if item["subject_id"] != first["subject_id"] and item["generation_id"] == first["generation_id"]
            and item["requirement_id"] != first["requirement_id"] and item["assay_id"] != first["assay_id"]
        )
        base = self.occurrence_requirement(native_report, first)
        partial = copy.deepcopy(base)
        partial["assay_ids"].append(second["assay_id"])
        mismatch = copy.deepcopy(base)
        mismatch["assay_ids"] = [second["assay_id"]]
        valid_union = copy.deepcopy(base)
        for kind in ("mating_ids", "endpoint_ids", "unit_ids", "assay_ids"):
            valid_union[kind].append(second[{
                "mating_ids": "subject_id",
                "endpoint_ids": "requirement_id",
                "unit_ids": "subject_id",
                "assay_ids": "assay_id",
            }[kind]])
        other_generation = copy.deepcopy(base)
        other_generation["generation_ids"] = ["TEST-gen-F1"]
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("reproductive-joint", d3_raw, SCOPE)],
                [
                    research([partial], claim_id="partial"),
                    research([mismatch], claim_id="mismatch"),
                    research([other_generation], claim_id="generation"),
                ],
            )
            blocked_report = compose_safety_evidence_ledger(request)
            blocked_by_claim = {item["claim_id"]: item for item in blocked_report["coverage"]}
            for label in ("partial", "mismatch", "generation"):
                coverage = blocked_by_claim[label]
                with self.subTest(case=label):
                    self.assertEqual(coverage["status"], "blocked_missing")
                    self.assertEqual(coverage["gap_ids"], [])
                    self.assertEqual(coverage["coverage_status"], "missing")
                    self.assertIn("reproductive_joint_occurrence_gap", coverage["blocking_codes"])
                    self.assertTrue(any("Missing joint tuple members" in reason for reason in coverage["blocking_reasons"]))
                    if label == "partial":
                        self.assertEqual(coverage["joint_occurrence_gap_ids"], [f"assay_id:{second['assay_id']}"])
                    elif label == "mismatch":
                        self.assertIn(f"assay_id:{second['assay_id']}", coverage["joint_occurrence_gap_ids"])
                    else:
                        self.assertIn("generation_id:TEST-gen-F1", coverage["joint_occurrence_gap_ids"])
            with self.subTest(case="union"):
                request = self.write_request(directory, [("reproductive-joint", d3_raw, SCOPE)], [research([valid_union])])
                report = compose_safety_evidence_ledger(request)
                coverage = report["coverage"][0]
                self.assertEqual(coverage["status"], "satisfied_measured_complete")
                self.assertEqual(coverage["gap_ids"], [])
                self.assertEqual(coverage["joint_occurrence_gap_ids"], [])
                self.assertEqual(report["claims"][0]["status"], "eligible_for_scoped_human_review")

    def test_reproductive_qc_only_unselected_and_unobserved_unique_backfills(self):
        document = self.domain_input(reproductive_module.D2)
        template_assay = next(item for item in document["assays"] if item["domain"] == reproductive_module.D2)
        qc_only_assay = copy.deepcopy(template_assay)
        qc_only_assay["assay_id"] = "TEST-assay-qc-only-reproductive"
        document["assays"].append(qc_only_assay)
        for qc in list(document["qc_records"]):
            if qc["assay_id"] != template_assay["assay_id"]:
                continue
            addition = copy.deepcopy(qc)
            addition.update(qc_id=qc["qc_id"] + "-qc-only", assay_id=qc_only_assay["assay_id"])
            document["qc_records"].append(addition)
        native_report = assess_reproductive_developmental_empirical_input(document)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("reproductive-qc-only", encode_reproductive_developmental_empirical(native_report), SCOPE)],
                [research([{"domain": reproductive_module.D2, "assay_ids": [qc_only_assay["assay_id"]]}])],
            )
            report = compose_safety_evidence_ledger(request)
            coverage = report["coverage"][0]
            self.assertEqual(coverage["status"], "blocked_missing")
            self.assertEqual(coverage["coverage_status"], "not_assessed")
            self.assertIn("assay_qc_only_not_measurement", coverage["blocking_codes"])
            retained = next(item for item in coverage["native_identifier_statuses"] if item["id"] == qc_only_assay["assay_id"])
            self.assertEqual(retained["status"], "not_assessed")
            self.assertTrue(retained["json_pointer"].startswith("/assays/"))
            domain = next(item for item in report["sources"][0]["native_domains"] if item["domain"] == reproductive_module.D2)
            self.assertTrue(any(item["assay_id"] == qc_only_assay["assay_id"] for item in domain["native_evidence_snapshot"]["native_qc_assessments"]))

        document = self.domain_input(reproductive_module.D2)
        requirement_id = next(item["requirement_id"] for item in document["requirements"] if item["domain"] == reproductive_module.D2)
        ledger_entry = document["evidence_ledger"][reproductive_module.DOMAIN_LEDGER_KEYS[reproductive_module.D2]]
        ledger_entry["required_requirement_ids"].remove(requirement_id)
        native_report = assess_reproductive_developmental_empirical_input(document)
        assessment = next(item for item in native_report["observation_assessments"] if item["requirement_id"] == requirement_id)
        self.assertEqual(assessment["empirical_status"], "measured_declared")
        self.assertFalse(any(
            row["requirement_id"] == requirement_id
            for row in native_report["domain_summaries"][reproductive_module.D2]["requirement_time_accounting"]
        ))
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("reproductive-unselected", encode_reproductive_developmental_empirical(native_report), SCOPE)],
                [research([self.occurrence_requirement(native_report, assessment)])],
            )
            coverage = compose_safety_evidence_ledger(request)["coverage"][0]
            self.assertEqual(coverage["status"], "blocked_insufficient")
            self.assertEqual(coverage["coverage_status"], "insufficient")
            self.assertIn("reproductive_requirement_time_not_gate_selected", coverage["blocking_codes"])
            self.assertTrue(all(item["coverage_eligible"] is False for item in coverage["native_identifier_statuses"]))
            self.assertTrue(any(item["status"] == "measured_declared" for item in coverage["native_identifier_statuses"]))

        cases = []
        document = self.domain_input(reproductive_module.D2)
        requirement_id = next(item["requirement_id"] for item in document["requirements"] if item["domain"] == reproductive_module.D2)
        document["observations"] = [item for item in document["observations"] if item["requirement_id"] != requirement_id]
        cases.append(("endpoint", document, reproductive_module.D2, {"domain": reproductive_module.D2, "endpoint_ids": [requirement_id]}, "reproductive_endpoint_id_not_observed", "/requirements/"))

        document = self.domain_input(reproductive_module.D1)
        parent_id = next(item["parent_id"] for item in document["parents"] if item["arm_id"] == "TEST-arm-treated")
        document["observations"] = [item for item in document["observations"] if not (item["domain"] == reproductive_module.D1 and item["subject_id"] == parent_id)]
        cases.append(("parent", document, reproductive_module.D1, {"domain": reproductive_module.D1, "parent_ids": [parent_id]}, "reproductive_parent_id_not_observed", "/parents/"))

        document = self.domain_input(reproductive_module.D5)
        transition_id = next(item["transition_id"] for item in document["stage_transitions"] if item["arm_id"] == "TEST-arm-treated")
        document["observations"] = [item for item in document["observations"] if not (item["domain"] == reproductive_module.D5 and item["subject_id"] == transition_id)]
        cases.append(("transition-unit", document, reproductive_module.D5, {"domain": reproductive_module.D5, "unit_ids": [transition_id]}, "reproductive_unit_id_not_observed", "/stage_transitions/"))

        document = self.domain_input(reproductive_module.D3)
        cases.append(("generation", document, reproductive_module.D3, {"domain": reproductive_module.D3, "generation_ids": ["TEST-gen-F1"]}, "reproductive_generation_id_not_observed", "/generations/"))
        for label, mutated, domain, requirement, code, pointer_prefix in cases:
            with self.subTest(unobserved=label), tempfile.TemporaryDirectory() as directory:
                native_report = assess_reproductive_developmental_empirical_input(mutated)
                request = self.write_request(
                    directory,
                    [("reproductive-unobserved", encode_reproductive_developmental_empirical(native_report), SCOPE)],
                    [research([requirement])],
                )
                report = compose_safety_evidence_ledger(request)
                coverage = report["coverage"][0]
                self.assertEqual(coverage["status"], "blocked_missing")
                self.assertEqual(coverage["coverage_status"], "not_assessed")
                self.assertEqual(coverage["gap_ids"], [])
                self.assertIn(code, coverage["blocking_codes"])
                self.assertTrue(any(item["status"] == "not_assessed" and item["json_pointer"].startswith(pointer_prefix) for item in coverage["native_identifier_statuses"]))
                domain_record = next(item for item in report["sources"][0]["native_domains"] if item["domain"] == domain)
                backfills = [item for item in domain_record["native_identifier_statuses"] if item["status"] == "not_assessed"]
                self.assertEqual(len({item["json_pointer"] for item in backfills}), len(backfills))

    def test_reproductive_synthetic_proxy_qc_not_assessed_negative_zero_and_bound_statuses(self):
        cases = {
            "positive": ("measured_declared", "satisfied_measured_complete"),
            "synthetic": ("synthetic_declared", "blocked_synthetic"),
            "proxy": ("insufficient", "blocked_insufficient"),
            "qc": ("insufficient", "blocked_insufficient"),
            "not_assessed": ("insufficient", "blocked_insufficient"),
            "negative": ("measured_negative_declared", "satisfied_measured_complete"),
            "zero": ("measured_negative_declared", "satisfied_measured_complete"),
            "bound": ("measured_bound_declared", "satisfied_measured_complete"),
        }
        for label, (native_status, expected_status) in cases.items():
            with self.subTest(case=label), tempfile.TemporaryDirectory() as directory:
                document = self.domain_input(reproductive_module.D2)
                observation = next(
                    item for item in document["observations"]
                    if item["domain"] == reproductive_module.D2 and isinstance(item["native_value"], Decimal)
                )
                if label == "synthetic":
                    observation["provenance"] = self.reproductive_helpers["provenance"]("synthetic")
                elif label == "proxy":
                    observation["direct_measurement"] = False
                elif label == "qc":
                    qc = next(item for item in document["qc_records"] if item["assay_id"] == observation["assay_id"])
                    qc["status"] = "failed"
                elif label == "not_assessed":
                    observation.update(
                        status="not_assessed", status_reason="TEST-ONLY not assessed", native_value=None,
                        detection_status="not_applicable", lod=None, loq=None,
                    )
                elif label == "negative":
                    observation.update(native_value=Decimal(0), detection_status="negative")
                elif label == "zero":
                    observation.update(native_value=Decimal(0), detection_status="observed_zero", lod=None, loq=None)
                elif label == "bound":
                    observation.update(
                        native_value=None, detection_status="below_lod",
                        status_reason="TEST-ONLY exact native LOD bound, not zero or absence",
                    )
                native_report = assess_reproductive_developmental_empirical_input(document)
                assessment = next(item for item in native_report["observation_assessments"] if item["observation_id"] == observation["observation_id"])
                self.assertEqual(assessment["empirical_status"], native_status)
                request = self.write_request(
                    directory,
                    [("reproductive-status", encode_reproductive_developmental_empirical(native_report), SCOPE)],
                    [research([self.occurrence_requirement(native_report, assessment)])],
                )
                report = compose_safety_evidence_ledger(request)
                coverage = report["coverage"][0]
                self.assertEqual(coverage["status"], expected_status)
                retained = next(item for item in coverage["native_identifier_statuses"] if item["id_kind"] == "unit_id")
                self.assertEqual(retained["status"], native_status)
                self.assertEqual(retained["coverage_eligible"], expected_status == "satisfied_measured_complete")
                if expected_status == "satisfied_measured_complete":
                    self.assertEqual(report["claims"][0]["status"], "eligible_for_scoped_human_review")
                    self.assertFalse(report["readiness"]["clinical_ready"])
                else:
                    self.assertTrue(retained["native_blocking_reasons"])

    def test_reproductive_every_forged_native_mirror_fails_private_reconstruction(self):
        self.raw_for_domain(reproductive_module.D2)
        self.raw_for_domain(reproductive_module.D3)
        self.raw_for_domain(reproductive_module.D5)
        mutations = (
            ("ledger-status", lambda doc: doc["evidence_ledger"][reproductive_module.DOMAIN_LEDGER_KEYS[reproductive_module.D2]].update(status="not_assessed")),
            ("cohort-count", lambda doc: doc["domain_summaries"][reproductive_module.D3]["cohort_accounting"][0].update(allocated_n=0)),
            ("requirement-time", lambda doc: doc["domain_summaries"][reproductive_module.D2]["requirement_time_accounting"].clear()),
            ("common-completer", lambda doc: doc["domain_summaries"][reproductive_module.D5].update(common_completer_map=[])),
            ("qc", lambda doc: doc["qc_assessments"][0].update(declared_status="failed")),
            ("observation-assessment", lambda doc: doc["observation_assessments"][0].update(actual_time=Decimal(999))),
            ("transition-accounting", lambda doc: doc["stage_transition_accounting"][0].update(allocated_n=999)),
            ("gate", lambda doc: doc["evidence_gates"][reproductive_module.D2].update(gate_passed_for_research_evidence=False)),
            ("readiness", lambda doc: doc["readiness"].update(clinical_ready=True)),
            ("inference", lambda doc: doc["inference_boundaries"].update(developmental_age_conversion_performed=True)),
            ("claim", lambda doc: next(iter(doc["biological_and_clinical_claim_gates"].values())).update(claim_supported=True)),
            ("research-completeness", lambda doc: doc["research_completeness"].update(gate_passed_for_research_evidence=False)),
            ("summary", lambda doc: doc["domain_summaries"][reproductive_module.D2].update(required_combinations=0)),
            ("input-summary", lambda doc: doc["input_summary"].update(observations_count=0)),
            ("resource", lambda doc: doc["resource_usage"]["observations"].update(used=0)),
            ("candidate-scopes", lambda doc: doc["resource_usage"]["candidate_scopes"].update(used=0)),
            ("support-duration", lambda doc: doc["support_episodes"][0].update(native_duration=Decimal(0))),
            ("schedule", lambda doc: doc["requirements"][0].update(schedule=[Decimal(999)])),
            ("native-value", lambda doc: doc["observations"][0].update(native_value=Decimal(999))),
            ("scope", lambda doc: doc["scope"].update(developmental_age_conversion_performed=True)),
        )
        base_by_label = {
            "support-duration": (self.complete_documents["animal_artificial_womb"], reproductive_module.D2),
            "research-completeness": (self.complete_document, reproductive_module.D2),
            "cohort-count": (self.documents_by_domain[reproductive_module.D3], reproductive_module.D3),
            "common-completer": (self.documents_by_domain[reproductive_module.D5], reproductive_module.D5),
            "transition-accounting": (self.documents_by_domain[reproductive_module.D5], reproductive_module.D5),
        }
        for label, mutation in mutations:
            with self.subTest(forgery=label), tempfile.TemporaryDirectory() as directory:
                base_doc, domain = base_by_label.get(label, (self.documents_by_domain[reproductive_module.D2], reproductive_module.D2))
                document = copy.deepcopy(base_doc)
                mutation(document)
                request = self.write_request(
                    directory,
                    [("reproductive-forged", encode_reproductive_developmental_empirical(document), SCOPE)],
                    [research([{"domain": domain}])],
                )
                with self.assertRaises(ValueError):
                    compose_safety_evidence_ledger(request)

    def test_reproductive_exact_scope_sha_bytes_whitespace_and_required_native_identity(self):
        self.raw_for_domain(reproductive_module.D2)
        d2_doc = self.documents_by_domain[reproductive_module.D2]
        synthetic_scope = self.synthetic_input["scope_id"]
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("reproductive-scope", self.synthetic_raw, "other-scope")],
                [research([{"domain": reproductive_module.D1}], scope="other-scope")],
            )
            with self.assertRaisesRegex(ValueError, "scope_id does not match"):
                compose_safety_evidence_ledger(request)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("reproductive-bytes", self.synthetic_raw, synthetic_scope)],
                [research([{"domain": reproductive_module.D1}], scope=synthetic_scope)],
            )
            document = json.loads(request.read_text())
            document["reports"][0]["bytes"] -= 1
            request.write_bytes(encoded(document))
            with self.assertRaisesRegex(ValueError, "byte count mismatch"):
                compose_safety_evidence_ledger(request)
            document = json.loads(request.read_text())
            document["reports"][0]["bytes"] = len(self.synthetic_raw)
            document["reports"][0]["sha256"] = "0" * 64
            request.write_bytes(encoded(document))
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                compose_safety_evidence_ledger(request)
        with tempfile.TemporaryDirectory() as directory:
            raw = self.synthetic_raw + b"\n"
            request = self.write_request(
                directory,
                [("reproductive-whitespace", raw, synthetic_scope)],
                [research([{"domain": reproductive_module.D1}], scope=synthetic_scope)],
            )
            document = json.loads(request.read_text())
            document["reports"][0]["bytes"] = len(self.synthetic_raw)
            request.write_bytes(encoded(document))
            with self.assertRaisesRegex(ValueError, "byte count mismatch"):
                compose_safety_evidence_ledger(request)
        identity_mutations = (
            ("analysis_kind", "forged-analysis"),
            ("research_only", False),
            ("scope_provenance", "authenticated"),
            ("scope_authenticated", True),
            ("biological_validation_status", "established"),
        )
        for field, value in identity_mutations:
            with self.subTest(identity=field), tempfile.TemporaryDirectory() as directory:
                document = copy.deepcopy(d2_doc)
                document[field] = value
                request = self.write_request(
                    directory,
                    [("reproductive-identity", encode_reproductive_developmental_empirical(document), SCOPE)],
                    [research([{"domain": reproductive_module.D2}])],
                )
                with self.assertRaisesRegex(ValueError, "inconsistent reproductive/developmental"):
                    compose_safety_evidence_ledger(request)

    def test_reproductive_duplicate_and_contradictory_sources_never_choose_winner(self):
        d2_raw = self.raw_for_domain(reproductive_module.D2)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [
                    ("reproductive-a", d2_raw, SCOPE),
                    ("reproductive-b", d2_raw, SCOPE),
                ],
                [research([{"domain": reproductive_module.D2}])],
            )
            report = compose_safety_evidence_ledger(request)
            self.assertEqual(report["coverage"][0]["status"], "blocked_ambiguous")
            self.assertEqual(report["claims"][0]["status"], "blocked_ambiguous")
            self.assertEqual(report["conflicts"][0]["kind"], "ambiguous_duplicate_source_coverage")
            self.assertEqual(len(report["coverage"][0]["source_refs"]), 2)
        document = self.domain_input(reproductive_module.D2)
        document["evidence_ledger"][reproductive_module.DOMAIN_LEDGER_KEYS[reproductive_module.D2]]["status"] = "insufficient"
        insufficient_raw = encode_reproductive_developmental_empirical(assess_reproductive_developmental_empirical_input(document))
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("reproductive-complete", d2_raw, SCOPE), ("reproductive-insufficient", insufficient_raw, SCOPE)],
                [research([{"domain": reproductive_module.D2}])],
            )
            report = compose_safety_evidence_ledger(request)
            self.assertEqual(report["coverage"][0]["status"], "blocked_contradictory")
            self.assertEqual(report["claims"][0]["status"], "blocked_contradictory")
            self.assertEqual(report["conflicts"][0]["kind"], "unresolved_evidence_status_conflict")

    def test_reproductive_exact_decimal_schedules_values_bounds_durations_and_mixed_legacy_encoding(self):
        document = self.reproductive_helpers["measured_document"]("animal", "artificial_womb_fetal_support")
        document["scope_id"] = SCOPE
        exact_time = Decimal("0.0000000000000000000000000001")
        exact_value = Decimal("1.2500000000000000000000000001")
        exact_loq = Decimal("0.0500000000000000000000000001")
        exact_duration = Decimal("2.2500000000000000000000000001")
        observation = next(
            item for item in document["observations"]
            if item["domain"] == reproductive_module.D2 and isinstance(item["native_value"], Decimal)
        )
        requirement = next(item for item in document["requirements"] if item["requirement_id"] == observation["requirement_id"])
        requirement["schedule"] = [exact_time]
        for item in document["observations"]:
            if item["requirement_id"] == requirement["requirement_id"]:
                item.update(scheduled_time=exact_time, actual_time=exact_time)
        observation.update(native_value=exact_value, loq=exact_loq)
        document["support_episodes"][0]["native_duration"] = exact_duration
        native_report = assess_reproductive_developmental_empirical_input(document)
        raw = encode_reproductive_developmental_empirical(native_report)
        assessment = next(item for item in native_report["observation_assessments"] if item["observation_id"] == observation["observation_id"])
        occurrence = self.occurrence_requirement(native_report, assessment)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(directory, [("reproductive-exact", raw, SCOPE)], [research([occurrence])])
            report = compose_safety_evidence_ledger(request)
            retained = next(
                item for item in report["sources"][0]["native_observations"]
                if item["observation_id"] == observation["observation_id"]
            )
            self.assertEqual(retained["native_value"], exact_value)
            self.assertEqual(retained["loq"], exact_loq)
            self.assertEqual(retained["scheduled_time"], exact_time)
            self.assertTrue(any(item["native_duration"] == exact_duration for item in report["sources"][0]["native_support_episodes"]))
            output = encode_safety_evidence_ledger(report)
            for exact in (exact_time, exact_value, exact_loq, exact_duration):
                self.assertIn(reproductive_module._canonical_number(exact).encode(), output)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("reproductive-exact", raw, SCOPE), ("legacy-pigmentation", self.mixed_legacy_raw, SCOPE)],
                [research([occurrence, {"domain": PIGMENTATION_EMPIRICAL_DOMAINS[0]}])],
            )
            mixed = encode_safety_evidence_ledger(compose_safety_evidence_ledger(request))
            self.assertIn(reproductive_module._canonical_number(exact_value).encode(), mixed)
            self.assertIn(reproductive_module._canonical_number(exact_time).encode(), mixed)
            self.assertIn(b"-0.30000000000000004", mixed)
            self.assertNotIn(b"1.250000000000000000000000000100000000000000000000", mixed)
        immune_raw = (EXAMPLE_DIR / "immune_pathology_empirical.json").read_bytes()
        exposure_raw = (EXAMPLE_DIR / "organismal_exposure_empirical.json").read_bytes()
        immune_scope = json.loads(immune_raw)["scope_id"]
        exposure_scope = json.loads(exposure_raw)["scope_id"]
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [
                    ("reproductive-exact", raw, SCOPE),
                    ("legacy-immune", immune_raw, immune_scope),
                    ("legacy-exposure", exposure_raw, exposure_scope),
                ],
                [
                    research([occurrence]),
                    research([{"domain": IMMUNE_DOMAINS[0]}], scope=immune_scope, claim_id="immune-research"),
                    research([{"domain": EXPOSURE_DOMAINS[0]}], scope=exposure_scope, claim_id="exposure-research"),
                ],
            )
            mixed = encode_safety_evidence_ledger(compose_safety_evidence_ledger(request))
            for exact in (exact_time, exact_value, exact_loq, exact_duration):
                self.assertIn(reproductive_module._canonical_number(exact).encode(), mixed)
            self.assertIn(b"immune_pathology_empirical", mixed)
            self.assertIn(b"organismal_exposure_empirical", mixed)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("legacy-pigmentation", self.mixed_legacy_raw, SCOPE)],
                [research([{"domain": PIGMENTATION_EMPIRICAL_DOMAINS[0]}])],
            )
            legacy_report = compose_safety_evidence_ledger(request)
            legacy_output = encode_safety_evidence_ledger(legacy_report)
            self.assertEqual(legacy_output, encoded(legacy_report))
            self.assertNotIn(b"reproductive_developmental_empirical", legacy_output)
    def test_reproductive_recursive_reorder_and_deterministic_composed_replay(self):
        document = self.reproductive_helpers["measured_document"]("animal")
        document["scope_id"] = SCOPE
        reordered = self.reproductive_helpers["reverse_arrays"](document)
        self.assertEqual(
            encode_reproductive_developmental_empirical(assess_reproductive_developmental_empirical_input(reordered)),
            self.complete_raw["animal_in_utero"],
        )
        claims = [
            research(self.exact_requirements(self.complete_document) + [{"domain": PIGMENTATION_EMPIRICAL_DOMAINS[0]}]),
            biological([{"domain": domain} for domain in REPRODUCTIVE_DOMAINS]),
        ]
        specs = [("reproductive-a", self.complete_raw["animal_in_utero"], SCOPE), ("legacy-pigmentation", self.mixed_legacy_raw, SCOPE)]
        with tempfile.TemporaryDirectory() as first_dir, tempfile.TemporaryDirectory() as second_dir:
            first_request = self.write_request(first_dir, specs, claims)
            reversed_claims = copy.deepcopy(claims)
            for claim in reversed_claims:
                claim["requirements"].reverse()
            reversed_claims.reverse()
            second_request = self.write_request(second_dir, list(reversed(specs)), reversed_claims)
            first = encode_safety_evidence_ledger(compose_safety_evidence_ledger(first_request))
            second = encode_safety_evidence_ledger(compose_safety_evidence_ledger(second_request))
            self.assertEqual(first, second)
            self.assertTrue(first.endswith(b"\n"))
            self.assertEqual(json.loads(first)["schema_id"], SCHEMA_ID)

    def test_reproductive_resource_ceilings_precharge_and_output_cap(self):
        self.assertGreater(self.complete_document["resource_usage"]["candidate_scopes"]["used"], 0)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("reproductive-resource", self.complete_raw["animal_in_utero"], SCOPE)],
                [research(self.exact_requirements(self.complete_document))],
            )
            for constant, message in (
                ("MAX_REPRODUCTIVE_SELECTOR_OCCURRENCES", "selector occurrence work exceeds 0"),
                ("MAX_REPRODUCTIVE_SELECTOR_GAP_WORK", "selector/gap work exceeds 0"),
                ("MAX_REPRODUCTIVE_CANDIDATE_SCOPES", "candidate scopes exceed 0"),
            ):
                with (
                    self.subTest(cap=constant),
                    mock.patch.object(ledger_module, constant, 0),
                    mock.patch.object(ledger_module, "_id_gap_strings", side_effect=AssertionError("ID scan reached before budget charge")),
                    self.assertRaisesRegex(ValueError, message),
                ):
                    compose_safety_evidence_ledger(request)
            report = compose_safety_evidence_ledger(request)
            self.assertGreater(report["resource_usage"]["reproductive_selector_occurrences"]["used"], 0)
            self.assertGreater(report["resource_usage"]["reproductive_selector_gap_work"]["used"], 0)
            self.assertTrue(report["resource_usage"]["reproductive_selector_occurrences"]["charged_before_occurrence_filtering"])
            self.assertTrue(report["resource_usage"]["reproductive_selector_gap_work"]["charged_before_occurrence_filtering"])
            with mock.patch.object(ledger_module, "MAX_OUTPUT_BYTES", 24), self.assertRaisesRegex(ValueError, "serialized bytes"):
                encode_safety_evidence_ledger(report)
    def test_reproductive_instrumented_bare_selected_scans_and_zero_cap_precharge(self):
        class CountingList(list):
            def __init__(self, values):
                super().__init__(values)
                self.iterated_items = 0

            def __iter__(self):
                self.iterated_items += len(self)
                return super().__iter__()

        def instrument(domain):
            status_counter = CountingList(domain["native_identifier_statuses"])
            domain["native_identifier_statuses"] = status_counter
            inventory_counters = {}
            for kind, values in domain["identifier_inventory"].items():
                counter = CountingList(values)
                domain["identifier_inventory"][kind] = counter
                inventory_counters[kind] = counter
            return status_counter, inventory_counters

        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("reproductive-scan-budget", self.complete_raw["animal_in_utero"], SCOPE)],
                [research([{"domain": reproductive_module.D1}])],
            )
            composed = compose_safety_evidence_ledger(request)
        bare_source = copy.deepcopy(composed["sources"][0])
        bare_domain = next(item for item in bare_source["native_domains"] if item["domain"] == reproductive_module.D1)
        bare_status, bare_inventory = instrument(bare_domain)
        bare_requirement = {
            "domain": reproductive_module.D1,
            "scope_id": SCOPE,
            "region_ids": [],
            "locus_ids": [],
            "axis_ids": [],
            **{kind: [] for kind in ledger_module.REPRODUCTIVE_SELECTOR_KINDS},
        }
        bare_work = {"selector_occurrences": 0, "selector_gap_work": 0}
        ledger_module._coverage_for_requirement(
            research([{"domain": reproductive_module.D1}]), bare_requirement, "requirement_0001",
            [bare_source], {"selector_occurrences": 0, "selector_gap_work": 0}, bare_work,
        )
        self.assertEqual(bare_status.iterated_items, 0)
        self.assertEqual(sum(counter.iterated_items for counter in bare_inventory.values()), 0)
        self.assertEqual(bare_work, {"selector_occurrences": 0, "selector_gap_work": 0})
        for constant in ("MAX_REPRODUCTIVE_SELECTOR_OCCURRENCES", "MAX_REPRODUCTIVE_SELECTOR_GAP_WORK"):
            with self.subTest(bare_cap=constant), mock.patch.object(ledger_module, constant, 0):
                with self.assertRaisesRegex(ValueError, "work exceeds 0"):
                    ledger_module._coverage_for_requirement(
                        research([{"domain": reproductive_module.D1}]), bare_requirement, "requirement_0001",
                        [bare_source], {"selector_occurrences": 0, "selector_gap_work": 0},
                        {"selector_occurrences": 0, "selector_gap_work": 0},
                    )
            self.assertEqual(bare_status.iterated_items, 0)
            self.assertEqual(sum(counter.iterated_items for counter in bare_inventory.values()), 0)

        selected_source = copy.deepcopy(composed["sources"][0])
        selected_domain = next(item for item in selected_source["native_domains"] if item["domain"] == reproductive_module.D1)
        selected_status, selected_inventory = instrument(selected_domain)
        assessment = next(
            item for item in self.complete_document["observation_assessments"]
            if item["domain"] == reproductive_module.D1 and item["empirical_status"] == "measured_declared"
        )
        selected_requirement = self.occurrence_requirement(self.complete_document, assessment)
        selected_requirement.update(scope_id=SCOPE, region_ids=[], locus_ids=[], axis_ids=[])
        for kind in ledger_module.REPRODUCTIVE_SELECTOR_KINDS:
            selected_requirement.setdefault(kind, [])
        selected_kind_count = sum(bool(selected_requirement[kind]) for kind in ledger_module.REPRODUCTIVE_SELECTOR_KINDS)
        occurrences_per_kind = selected_domain["native_selector_occurrence_count"]
        status_work = selected_domain["native_selector_status_count"]
        expected_occurrence_charge = selected_kind_count * occurrences_per_kind
        expected_gap_charge = selected_kind_count * (status_work + occurrences_per_kind)
        selected_work = {"selector_occurrences": 0, "selector_gap_work": 0}
        selected_coverage, _ = ledger_module._coverage_for_requirement(
            research([selected_requirement]), selected_requirement, "requirement_0001",
            [selected_source], {"selector_occurrences": 0, "selector_gap_work": 0}, selected_work,
        )
        self.assertEqual(selected_status.iterated_items, selected_kind_count * len(selected_status))
        self.assertEqual(selected_work["selector_occurrences"], expected_occurrence_charge)
        self.assertEqual(selected_work["selector_gap_work"], expected_gap_charge)
        self.assertLessEqual(selected_status.iterated_items, selected_work["selector_gap_work"])
        self.assertLessEqual(sum(counter.iterated_items for counter in selected_inventory.values()), selected_work["selector_gap_work"])
        self.assertLessEqual(len(selected_coverage["native_identifier_statuses"]), selected_work["selector_occurrences"])
        for constant in ("MAX_REPRODUCTIVE_SELECTOR_OCCURRENCES", "MAX_REPRODUCTIVE_SELECTOR_GAP_WORK"):
            selected_status.iterated_items = 0
            for counter in selected_inventory.values():
                counter.iterated_items = 0
            with self.subTest(selected_cap=constant), mock.patch.object(ledger_module, constant, 0):
                with self.assertRaisesRegex(ValueError, "work exceeds 0"):
                    ledger_module._coverage_for_requirement(
                        research([selected_requirement]), selected_requirement, "requirement_0001",
                        [selected_source], {"selector_occurrences": 0, "selector_gap_work": 0},
                        {"selector_occurrences": 0, "selector_gap_work": 0},
                    )
            self.assertEqual(selected_status.iterated_items, 0)
            self.assertEqual(sum(counter.iterated_items for counter in selected_inventory.values()), 0)

    def test_committed_reproductive_artifact_request_cli_replay_and_all_legacy_preservation(self):
        request_path = EXAMPLE_DIR / "request_reproductive_developmental.json"
        native_path = EXAMPLE_DIR / "reproductive_developmental_empirical.json"
        native_raw = native_path.read_bytes()
        request_raw = request_path.read_bytes()
        self.assertEqual(len(native_raw), 101914)
        self.assertEqual(hashlib.sha256(native_raw).hexdigest(), "7fbbb72c63eedc51235ceedf091daa387f39ecc63a8a907fb56e2855994170b5")
        self.assertEqual(len(request_raw), 3047)
        self.assertEqual(hashlib.sha256(request_raw).hexdigest(), "69bb8161c3213c5ace920f2cac93499139c1730c8f2de5cf9e233134bbba0637")
        self.assertEqual(native_raw, encode_reproductive_developmental_empirical(assess_reproductive_developmental_empirical_input(self.synthetic_input)))
        request_document = json.loads(request_raw)
        self.assertEqual(request_document["reports"][0]["bytes"], len(native_raw))
        self.assertEqual(request_document["reports"][0]["sha256"], hashlib.sha256(native_raw).hexdigest())
        for claim in request_document["claims"]:
            self.assertEqual({item["domain"] for item in claim["requirements"]}, set(REPRODUCTIVE_DOMAINS))
            self.assertEqual(len(claim["requirements"]), 8)
        prior_pins = {
            "calibration.json": "e9c2321db31c112eca9b499bf7824860d4f850096e0a3d78925137bf546828f8",
            "chromatin_multiomic_empirical.json": "108f9eacf549265d397b01bd831f9b18761bae2712e240443c707f4f99f687ab",
            "clonal.json": "82b2c9a8d0c964e2362e370b4f4232cb1965a40bacbc982fb74fb81d71bca900",
            "clonal_spatial_empirical.json": "f82108b4c621b5702226181640dae464236b5a219598bcc72e7125a0ba51dc08",
            "epigenetic.json": "7737c956a50afce7331e3425ebe8099a1cc4ae764861c97c0cfef20547a613f5",
            "immune_pathology_empirical.json": "40dc8fc0ce96bbba1363ea1408e9e0ee8b5b3cf357dd89694ef85725a95e38e2",
            "organismal_exposure_empirical.json": "452f543d3d2b99ff6ba2e9e5d84c058e7e7a25aa9b1cf4754e6e42ac5e1c9070",
            "organismal_function_empirical.json": "619adaec0c36aa7063137aabc29d814be0073af075c13ea3420dd1770e572184",
            "pigmentation.json": "1917b36f776a3cd408e3776328f738724e587b3461d8f08a3a53c8a0d74adc9d",
            "pigmentation_empirical.json": "fc4fa2d0dcf4e984195234b177dfbd78a9b34d81402c333adec96d7e0e44c881",
            "request.json": "70c85766e50246e632600f6a1aa6e1fa5256a7ed087dd68195fe14bf2049e376",
            "request_chromatin_multiomic.json": "d365587a2a8fa240dd2e9c36052e2163c3696169dbeba3fceb47d1f69e148436",
            "request_immune_pathology.json": "f3468a9a17931143a3204f7913f3becae2edbe84008436f5bbfaf839aa0601da",
            "request_organismal_exposure.json": "6f34cfe0ccac4f614db017f5173004016a821bcbaf078c8c9561d878263efc6a",
            "request_organismal_function.json": "538f84287c4cbe1bf4310aed0cb9c57b749ad4f11e557106c1727a644c0670f9",
            "request_pigmentation_empirical.json": "a7bcbcbaba5d86e4a885a9baa37e9110ed46f9866f28775908d37708e59a6aaf",
            "spatial.json": "e9b97a266f557396252ca3f1b0c0092c185d0ad13197cabeb9944984c1cd1608",
        }
        self.assertEqual(len(prior_pins), 17)
        for name, digest in prior_pins.items():
            self.assertEqual(hashlib.sha256((EXAMPLE_DIR / name).read_bytes()).hexdigest(), digest, name)
        before = {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in EXAMPLE_DIR.glob("*.json")}
        with tempfile.TemporaryDirectory() as directory:
            outputs = []
            for name in ("first.json", "second.json"):
                target = Path(directory) / name
                with redirect_stdout(io.StringIO()) as stdout:
                    self.assertEqual(main([
                        "compose-safety-evidence-ledger", "--request", str(request_path), "--out", str(target),
                    ]), 0)
                    self.assertEqual(target.read_bytes(), stdout.getvalue().encode("utf-8"))
                outputs.append(target.read_bytes())
            self.assertEqual(outputs[0], outputs[1])
            self.assertEqual(len(outputs[0]), 213127)
            self.assertEqual(hashlib.sha256(outputs[0]).hexdigest(), "4abec5bb42d125b7a927d041a21189751d0e632d298301afd884e70f1446dd64")
            report = json.loads(outputs[0], parse_float=Decimal)
            claims = {claim["claim_kind"]: claim for claim in report["claims"]}
            self.assertEqual(claims["research_evidence_completeness"]["status"], "blocked_missing")
            self.assertFalse(claims["research_evidence_completeness"]["claim_supported"])
            self.assertEqual(claims["biological_or_clinical"]["status"], "blocked_biological_or_clinical_nonclaim")
            self.assertFalse(claims["biological_or_clinical"]["claim_supported"])
            self.assertTrue(all(item["status"] == "blocked_missing" for item in report["coverage"]))
            self.assertTrue(all(value is False for key, value in report["readiness"].items() if isinstance(value, bool)))
            self.assertEqual(report["sources"][0]["parameterization_status"], "not_assessed")
            self.assertTrue(all(item["evidence_status"] == "not_assessed" for item in report["sources"][0]["native_domains"]))
            self.assertEqual(report["sources"][0]["native_resource_usage"]["candidate_scopes"]["used"], 8)
            self.assertEqual(report["resource_usage"]["reproductive_candidate_scopes"]["used"], 8)
            self.assertFalse(report["composition"]["public_assessment_entrypoints_invoked"])
            original = outputs[0]
            with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught:
                main(["compose-safety-evidence-ledger", "--request", str(request_path), "--out", str(Path(directory) / "first.json")])
            self.assertEqual(caught.exception.code, 2)
            self.assertIn("append-only", stderr.getvalue())
            self.assertEqual(stdout.getvalue(), "")
            self.assertEqual((Path(directory) / "first.json").read_bytes(), original)
        after = {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in EXAMPLE_DIR.glob("*.json")}
        self.assertEqual(before, after)
        composed_pins = {
            "request.json": "ee91631f935e47c2722877b3bdfe7467bc09ecea72c13449d78aa2d02de358ac",
            "request_chromatin_multiomic.json": "69ed6d5f8eb50e6d0641c3f4f6d567fcb983a98d7eace7597c4796166f26b162",
            "request_organismal_function.json": "418cc80b58e6a38a8cc6b5feec22b995b8eaae2d9e83e7d7c76f21c23c00c71c",
            "request_pigmentation_empirical.json": "e1c97974a2f0bcb19fa61215cd9dd84c83dd87cb85f0d0747f7eae655e677c07",
            "request_organismal_exposure.json": "e9a59ae2e652d5f524af3382d846182e8d46913c8f674699785d31bc4dc2c374",
            "request_immune_pathology.json": "2b70e8526d9b15d5d813d41d9b905ba2f958c50194e2ae79ff09898b26fb3072",
        }
        forbidden = (
            b"reproductive_developmental_empirical",
            b"reproductive/developmental",
            b"reproductive_candidate_scopes",
            b"reproductive_selector_occurrences",
            b"reproductive_selector_gap_work",
            b"parent_exposure_not_transmission",
            b"support_survival_not_birth_or_development",
        )
        for name, digest in composed_pins.items():
            output = encode_safety_evidence_ledger(compose_safety_evidence_ledger(EXAMPLE_DIR / name))
            self.assertEqual(hashlib.sha256(output).hexdigest(), digest, name)
            for vocabulary in forbidden:
                self.assertNotIn(vocabulary, output, name)

    def test_reproductive_conditional_compatibility_nonclaims_resources_and_cli_malformed_no_output(self):
        immune_raw = (EXAMPLE_DIR / "immune_pathology_empirical.json").read_bytes()
        immune_scope = json.loads(immune_raw)["scope_id"]
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("reproductive-synthetic", self.synthetic_raw, self.synthetic_input["scope_id"]), ("immune-synthetic", immune_raw, immune_scope)],
                [
                    research([{"domain": domain} for domain in REPRODUCTIVE_DOMAINS], scope=self.synthetic_input["scope_id"]),
                    research([{"domain": IMMUNE_DOMAINS[0]}], scope=immune_scope, claim_id="immune-research"),
                ],
            )
            report = compose_safety_evidence_ledger(request)
            compatibility = next(item for item in report["compatibilities"] if reproductive_module.SCHEMA_ID in item["schema_ids"])
            self.assertTrue(set(reproductive_module.NONCLAIMS) <= set(compatibility["incompatibility_codes"]))
            self.assertFalse(compatibility["numerical_pooling_authorized"])
            self.assertFalse(compatibility["parameter_transfer_authorized"])
            self.assertTrue(set(reproductive_module.NONCLAIMS) <= set(report["readiness"]["nonclaim_codes"]))
            self.assertFalse(report["readiness"]["clinical_ready"])
            for limitation in ledger_module.REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_LIMITATIONS:
                self.assertIn(limitation, report["limitations"])
            self.assertIn("reproductive_candidate_scopes", report["resource_usage"])
            self.assertIn("reproductive_selector_occurrences", report["resource_usage"])
            self.assertIn("reproductive_selector_gap_work", report["resource_usage"])
        with tempfile.TemporaryDirectory() as directory:
            forged = copy.deepcopy(self.complete_document)
            forged["readiness"]["clinical_ready"] = True
            request = self.write_request(
                directory,
                [("reproductive-forged-cli", encode_reproductive_developmental_empirical(forged), SCOPE)],
                [research([{"domain": reproductive_module.D1}])],
            )
            output = Path(directory) / "new" / "report.json"
            with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught:
                main(["compose-safety-evidence-ledger", "--request", str(request), "--out", str(output)])
            self.assertEqual(caught.exception.code, 2)
            self.assertIn("native identities", stderr.getvalue())
            self.assertNotIn("Traceback", stderr.getvalue())
            self.assertEqual(stdout.getvalue(), "")
            self.assertFalse(output.exists())
            request.write_bytes(b'{"schema_id": 1, "schema_id": 2}')
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                main(["compose-safety-evidence-ledger", "--request", str(request), "--out", str(output)])
            self.assertFalse(output.exists())


class PlantRegenerationGenerationalLedgerChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plant_helpers = _load_test_vars("test_plant_regeneration_generational_empirical")
        complete_input = cls.plant_helpers["measured_document"]()
        complete_input["scope_id"] = SCOPE
        cls.complete_document = assess_plant_regeneration_generational_empirical_input(complete_input)
        cls.complete_raw = encode_plant_regeneration_generational_empirical(cls.complete_document)
        apomictic_input = cls.plant_helpers["autonomous_apomictic_document"]()
        apomictic_input["scope_id"] = SCOPE
        cls.apomictic_document = assess_plant_regeneration_generational_empirical_input(apomictic_input)
        cls.apomictic_raw = encode_plant_regeneration_generational_empirical(cls.apomictic_document)
        cls.small_input = cls.plant_helpers["measured_document"]({"D2"}, ("direct_organogenesis",))
        cls.small_input["scope_id"] = SCOPE
        cls.small_document = assess_plant_regeneration_generational_empirical_input(cls.small_input)
        cls.small_raw = encode_plant_regeneration_generational_empirical(cls.small_document)
        cls.raw_by_domain = {plant_module.D2: cls.small_raw}
        cls.documents_by_domain = {plant_module.D2: cls.small_document}
        cls.synthetic_input = plant_module.load_plant_regeneration_generational_empirical_input(
            REPO_ROOT / "examples" / "plant_regeneration_generational_empirical_demo.json"
        )
        cls.synthetic_raw = (EXAMPLE_DIR / "plant_regeneration_generational_empirical.json").read_bytes()
        pigmentation_helpers = _load_test_vars("test_pigmentation_empirical")
        cls.mixed_legacy_raw = encode_pigmentation_evidence(
            assess_pigmentation_evidence_input({**pigmentation_helpers["measured_document"](), "scope_id": SCOPE})
        )

    @classmethod
    def raw_for_domain(cls, domain):
        if domain not in cls.raw_by_domain:
            code = next(code for code, value in plant_module.DOMAIN_CODES.items() if value == domain)
            document = cls.plant_helpers["measured_document"]({code})
            document["scope_id"] = SCOPE
            report = assess_plant_regeneration_generational_empirical_input(document)
            cls.documents_by_domain[domain] = report
            cls.raw_by_domain[domain] = encode_plant_regeneration_generational_empirical(report)
        return cls.raw_by_domain[domain]

    def write_request(self, directory, report_specs, claims, *, ledger_id="test-plant-ledger"):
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
        path = root / "request.json"
        path.write_bytes(encoded({
            "schema_id": INPUT_SCHEMA_ID,
            "ledger_id": ledger_id,
            "reports": reports,
            "claims": claims,
        }))
        return path

    def occurrence_requirement(self, native_report, assessment):
        selected = {
            "domain": assessment["domain"],
            "assignment_cluster_ids": [assessment["assignment_cluster_id"]],
            "generation_ids": [str(
                assessment["sexual_generation_index"]
                if assessment["reproductive_mode"] == "sexual"
                else assessment["apomictic_cycle_index"]
            )],
            "clonal_cycle_ids": [str(assessment["clonal_cycle_index"])],
            "endpoint_ids": [assessment["requirement_id"]],
            "assay_ids": [assessment["assay_id"]],
            "qc_ids": [
                item["qc_id"] for item in native_report["qc_assessments"]
                if item["assay_id"] == assessment["assay_id"]
            ],
        }
        selector = {
            "donor": "donor_ids", "founding_line": "founder_ids", "culture": "culture_ids",
            "progeny_line": "lineage_ids", "explant": "explant_ids", "ramet": "propagule_ids",
            "cross": "cross_ids", "seed_lot": "seed_ids",
        }.get(assessment["subject_kind"])
        if selector is not None:
            selected[selector] = [assessment["subject_id"]]
        if assessment["subject_kind"] != "transition":
            selected["unit_ids"] = [assessment["subject_id"]]
        return selected

    def eligible_assessment(self, native_report, domain, **constraints):
        for assessment in native_report["observation_assessments"]:
            if assessment["domain"] != domain or assessment["empirical_status"] != "eligible_direct_measured":
                continue
            if all(assessment[key] == value for key, value in constraints.items()):
                return assessment
        raise AssertionError(f"no eligible assessment for {domain} {constraints}")

    def exact_requirements(self, native_report):
        return [
            self.occurrence_requirement(native_report, self.eligible_assessment(native_report, domain))
            for domain in PLANT_DOMAINS
        ]

    def test_plant_all_seven_positive_scopes_private_once_and_native_snapshots(self):
        requirements = self.exact_requirements(self.complete_document)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("plant-complete", self.complete_raw, SCOPE)],
                [research(requirements), biological([{"domain": domain} for domain in PLANT_DOMAINS])],
            )
            with (
                mock.patch.object(
                    ledger_module,
                    "_validate_plant_regeneration_generational_empirical_report",
                    wraps=ledger_module._validate_plant_regeneration_generational_empirical_report,
                ) as private_validator,
                mock.patch(
                    "baseevidence.plant_regeneration_generational_empirical._build_report",
                    wraps=plant_module._build_report,
                ) as private_builder,
                mock.patch("baseevidence.plant_regeneration_generational_empirical.assess_plant_regeneration_generational_empirical_input") as assessor,
                mock.patch("baseevidence.clonal_dynamics.simulate_clonal_dynamics_input") as simulator,
                mock.patch("baseevidence.epigenetic_calibration.calibrate_epigenetic_dynamics_input") as calibrator,
            ):
                report = compose_safety_evidence_ledger(request)
            private_validator.assert_called_once()
            private_builder.assert_not_called()
            for function in (assessor, simulator, calibrator):
                function.assert_not_called()
            source = report["sources"][0]
            self.assertEqual(source["schema_id"], plant_module.SCHEMA_ID)
            self.assertEqual(source["analysis_kind"], plant_module.ANALYSIS_KIND)
            self.assertEqual(source["parameterization_status"], "measured_complete_for_research_evidence")
            self.assertFalse(source["scope_authenticated"])
            self.assertEqual(source["native_scope"], self.complete_document["scope"])
            self.assertEqual(source["native_research_scope"], self.complete_document["research_scope"])
            self.assertEqual(source["native_intervention"], self.complete_document["intervention"])
            self.assertEqual(source["native_resource_usage"], self.complete_document["resource_usage"])
            self.assertEqual(source["native_research_completeness"], self.complete_document["research_completeness"])
            self.assertEqual(source["native_input_summary"], self.complete_document["input_summary"])
            self.assertEqual(source["native_nonclaims"], self.complete_document["nonclaims"])
            self.assertEqual(source["native_inference_boundaries"], self.complete_document["inference_boundaries"])
            self.assertEqual(source["native_transition_accounting"], self.complete_document["native_transition_accounting"])
            for adapted, native in (
                ("native_arms", "arms"), ("native_assignment_clusters", "assignment_clusters"),
                ("native_process_batches", "process_batches"), ("native_transitions", "transitions"),
                ("native_lineage_links", "lineage_links"), ("native_requirements", "requirements"),
                ("native_assays", "assays"), ("native_qc_records", "qc_records"),
                ("native_observations", "observations"), ("native_observation_assessments", "observation_assessments"),
                ("native_qc_assessments", "qc_assessments"),
            ):
                self.assertEqual(source[adapted], self.complete_document[native], adapted)
            self.assertEqual(set(source["native_biological_registries"]), set(plant_module.BIOLOGICAL_REGISTRIES))
            for registry in plant_module.BIOLOGICAL_REGISTRIES:
                self.assertEqual(source["native_biological_registries"][registry], self.complete_document[registry])
            self.assertTrue(all(value is False for value in source["native_readiness"].values()))
            self.assertEqual(set(source["native_identifier_inventory"]), set(ledger_module.PLANT_SELECTOR_KINDS))
            domains = {item["domain"]: item for item in source["native_domains"]}
            self.assertEqual(set(domains), set(PLANT_DOMAINS))
            assay_domains = {item["assay_id"]: item["domain"] for item in self.complete_document["assays"]}
            for domain in PLANT_DOMAINS:
                record = domains[domain]
                self.assertEqual(set(record["identifier_inventory"]), {"region_ids", "locus_ids", "axis_ids", *ledger_module.PLANT_SELECTOR_KINDS})
                snapshot = record["native_evidence_snapshot"]
                self.assertEqual(snapshot["summary"], self.complete_document["domain_summaries"][domain])
                self.assertEqual(snapshot["native_evidence_ledger"], self.complete_document["evidence_ledger"][plant_module.DOMAIN_LEDGER_KEYS[domain]])
                self.assertEqual(snapshot["native_requirements"], [item for item in self.complete_document["requirements"] if item["domain"] == domain])
                self.assertEqual(snapshot["native_observations"], [item for item in self.complete_document["observations"] if item["domain"] == domain])
                self.assertEqual(snapshot["native_observation_assessments"], [item for item in self.complete_document["observation_assessments"] if item["domain"] == domain])
                self.assertEqual(snapshot["native_qc_assessments"], [item for item in self.complete_document["qc_assessments"] if assay_domains[item["assay_id"]] == domain])
            research_coverage = [item for item in report["coverage"] if item["claim_id"] == "research-claim"]
            self.assertEqual(len(research_coverage), 7)
            self.assertTrue(all(item["status"] == "satisfied_measured_complete" for item in research_coverage))
            self.assertTrue(all(item["joint_occurrence_gap_ids"] == [] for item in research_coverage))
            claims = {item["claim_kind"]: item for item in report["claims"]}
            self.assertEqual(claims["research_evidence_completeness"]["status"], "eligible_for_scoped_human_review")
            self.assertEqual(claims["biological_or_clinical"]["status"], "blocked_biological_or_clinical_nonclaim")
            self.assertFalse(claims["biological_or_clinical"]["claim_supported"])
            self.assertFalse(report["composition"]["public_assessment_entrypoints_invoked"])
            self.assertFalse(report["composition"]["simulation_models_rerun"])
            self.assertFalse(report["composition"]["calibration_rerun"])
            self.assertTrue(report["composition"]["empirical_assessments_recomputed_for_native_validation"])
            self.assertTrue(set(plant_module.NONCLAIMS) <= set(report["readiness"]["nonclaim_codes"]))

    def test_plant_autonomous_apomictic_and_resolved_polyploid_positive_scopes(self):
        assessment = next(
            item for item in self.apomictic_document["observation_assessments"]
            if item["domain"] == plant_module.D5 and item["empirical_status"] == "eligible_direct_measured"
            and item["subject_kind"] == "progeny_line" and item["reproductive_mode"] == "apomictic"
            and item["apomictic_cycle_index"] >= 1
        )
        requirement = self.occurrence_requirement(self.apomictic_document, assessment)
        self.assertGreaterEqual(assessment["apomictic_cycle_index"], 1)
        self.assertEqual(assessment["sexual_generation_index"], 0)
        self.assertFalse(self.apomictic_document["crosses"])
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(directory, [("plant-apomictic", self.apomictic_raw, SCOPE)], [research([requirement])])
            report = compose_safety_evidence_ledger(request)
            coverage = report["coverage"][0]
            self.assertEqual(coverage["status"], "satisfied_measured_complete")
            self.assertTrue(any(item["id_kind"] == "lineage_id" for item in coverage["native_identifier_statuses"]))
            retained = next(item for item in coverage["native_identifier_statuses"] if item["id_kind"] == "unit_id")
            context = retained["native_occurrence_context"]
            self.assertEqual(context["scope"]["reproductive_mode"], "apomictic")
            self.assertGreaterEqual(context["scope"]["apomictic_cycle_index"], 1)
            self.assertEqual(context["scope"]["sexual_generation_index"], 0)
            self.assertEqual(report["claims"][0]["status"], "eligible_for_scoped_human_review")
        d3_raw = self.raw_for_domain(plant_module.D3)
        d3_report = self.documents_by_domain[plant_module.D3]
        polyploid = self.eligible_assessment(d3_report, plant_module.D3, subject_kind="t0_plant")
        self.assertEqual(polyploid["homeolog_resolution_state"] if "homeolog_resolution_state" in polyploid else "resolved", "resolved")
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("plant-polyploid", d3_raw, SCOPE)],
                [research([self.occurrence_requirement(d3_report, polyploid)])],
            )
            coverage = compose_safety_evidence_ledger(request)["coverage"][0]
            self.assertEqual(coverage["status"], "satisfied_measured_complete")
            context = next(item for item in coverage["native_identifier_statuses"] if item["id_kind"] == "unit_id")["native_occurrence_context"]
            self.assertEqual(context["native_subject"]["homeolog_resolution_state"], "resolved")
            self.assertEqual(context["native_subject"]["haplotype_resolution_state"], "resolved")
            self.assertEqual(context["native_subject"]["allele_dosage_state"], "homozygous")
            self.assertEqual(context["native_requirement"]["resolution_scope"], "whole_line_resolved")

    def test_plant_every_selector_positive_unknown_duplicate_cap_and_wrong_domain(self):
        positive_domains = {
            "donor_ids": plant_module.D3, "founder_ids": plant_module.D5, "culture_ids": plant_module.D1,
            "assignment_cluster_ids": plant_module.D2, "lineage_ids": plant_module.D5,
            "generation_ids": plant_module.D5, "clonal_cycle_ids": plant_module.D6,
            "explant_ids": plant_module.D1, "propagule_ids": plant_module.D6, "cross_ids": plant_module.D5,
            "seed_ids": plant_module.D5, "endpoint_ids": plant_module.D2, "assay_ids": plant_module.D2,
            "unit_ids": plant_module.D2, "qc_ids": plant_module.D2,
        }
        grouped = {}
        for kind, domain in positive_domains.items():
            raw = self.raw_for_domain(domain)
            native_report = self.documents_by_domain[domain]
            assessment = self.eligible_assessment(native_report, domain)
            exact = self.occurrence_requirement(native_report, assessment)
            if not exact.get(kind):
                candidates = [
                    item for item in native_report["observation_assessments"]
                    if item["empirical_status"] == "eligible_direct_measured"
                    and self.occurrence_requirement(native_report, item).get(kind)
                ]
                self.assertTrue(candidates, kind)
                assessment = candidates[0]
                exact = self.occurrence_requirement(native_report, assessment)
            grouped.setdefault(domain, (raw, []))[1].append((kind, exact[kind][:1]))
        for domain, (raw, entries) in grouped.items():
            with tempfile.TemporaryDirectory() as directory:
                request = self.write_request(
                    directory,
                    [("plant-selector", raw, SCOPE)],
                    [research([{"domain": domain, kind: values}], claim_id=f"claim-{kind}") for kind, values in entries],
                )
                report = compose_safety_evidence_ledger(request)
            positive_by_claim = {item["claim_id"]: item for item in report["coverage"]}
            for kind, values in entries:
                coverage = positive_by_claim[f"claim-{kind}"]
                with self.subTest(positive=kind):
                    self.assertEqual(coverage[f"missing_{kind}"], [])
                    self.assertEqual(coverage["gap_ids"], [])
                    self.assertTrue(any(
                        item["id_kind"] == kind[:-1] and item["id"] == values[0]
                        and item.get("occurrence_origin") == "native_observation_assessment"
                        for item in coverage["native_identifier_statuses"]
                    ), kind)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("plant-unknown", self.small_raw, SCOPE)],
                [research([{"domain": plant_module.D2, kind: [f"unknown-{kind}"]}], claim_id=f"unknown-{kind}") for kind in ledger_module.PLANT_SELECTOR_KINDS],
            )
            unknown_report = compose_safety_evidence_ledger(request)
        unknown_by_claim = {item["claim_id"]: item for item in unknown_report["coverage"]}
        for kind in ledger_module.PLANT_SELECTOR_KINDS:
            coverage = unknown_by_claim[f"unknown-{kind}"]
            with self.subTest(unknown=kind):
                self.assertEqual(coverage[f"missing_{kind}"], [f"unknown-{kind}"])
                self.assertIn("requested_identifier_gap", coverage["blocking_codes"])
        synthetic_scope = self.synthetic_input["scope_id"]
        for kind in ledger_module.PLANT_SELECTOR_KINDS:
            if kind not in {"endpoint_ids", "assay_ids", "unit_ids"}:
                with self.subTest(wrong_domain=kind), tempfile.TemporaryDirectory() as directory:
                    request = self.write_request(
                        directory,
                        [("plant-wrong-domain", self.synthetic_raw, synthetic_scope)],
                        [research([{"domain": PIGMENTATION_EMPIRICAL_DOMAINS[0], kind: ["invalid"]}], scope=synthetic_scope)],
                    )
                    with self.assertRaises(ValueError):
                        compose_safety_evidence_ledger(request)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("plant-guard", self.synthetic_raw, synthetic_scope)],
                [research([{"domain": plant_module.D2, "region_ids": ["invalid"]}], scope=synthetic_scope)],
            )
            with self.assertRaisesRegex(
                ValueError,
                r"claims\[0\]\.requirements\[0\]\.region_ids is not supported for domain .*supported only for ",
            ):
                compose_safety_evidence_ledger(request)
            request = self.write_request(
                directory,
                [("plant-duplicate", self.synthetic_raw, synthetic_scope)],
                [research([{"domain": plant_module.D2, "qc_ids": ["duplicate", "duplicate"]}], scope=synthetic_scope)],
            )
            with self.assertRaisesRegex(ValueError, "exact unique IDs"):
                compose_safety_evidence_ledger(request)
            request = self.write_request(
                directory,
                [("plant-cap", self.synthetic_raw, synthetic_scope)],
                [research([{"domain": plant_module.D2, "qc_ids": ["one", "two"]}], scope=synthetic_scope)],
            )
            with mock.patch.object(ledger_module, "MAX_IDS_PER_KIND", 1), self.assertRaisesRegex(ValueError, "exceeds 1 entries"):
                compose_safety_evidence_ledger(request)

    def _minimal_occurrence_source(self):
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("plant-synthetic", self.synthetic_raw, self.synthetic_input["scope_id"])],
                [research([{"domain": plant_module.D1}], scope=self.synthetic_input["scope_id"])],
            )
            source = copy.deepcopy(compose_safety_evidence_ledger(request)["sources"][0])
        source["scope_id"] = SCOPE
        domain = next(item for item in source["native_domains"] if item["domain"] == plant_module.D1)
        domain.update(
            evidence_status="measured_complete_for_research_evidence",
            native_statuses=["measured_complete_for_research_evidence"],
            native_selector_occurrence_count=2,
            native_selector_status_count=4,
        )
        domain["native_gate"]["gate_passed"] = True
        domain["native_gate"]["evidence_status"] = "measured_complete_for_research_evidence"
        source["native_domains"] = [domain]
        for donor, founder, observation in (("D1", "F1", "O1"), ("D2", "F2", "O2")):
            domain["native_identifier_statuses"].extend([
                {
                    "id_kind": "donor_id", "id": donor, "status": "measured_declared",
                    "record_kind": "measured", "json_pointer": f"/observation_assessments/{observation}",
                    "occurrence_origin": "native_observation_assessment", "native_observation_id": observation,
                    "native_empirical_status": "measured_declared", "coverage_eligible": True,
                    "coverage_status": "measured_complete", "coverage_ineligibility_codes": [],
                },
                {
                    "id_kind": "founder_id", "id": founder, "status": "measured_declared",
                    "record_kind": "measured", "json_pointer": f"/observation_assessments/{observation}",
                    "occurrence_origin": "native_observation_assessment", "native_observation_id": observation,
                    "native_empirical_status": "measured_declared", "coverage_eligible": True,
                    "coverage_status": "measured_complete", "coverage_ineligibility_codes": [],
                },
            ])
        domain["identifier_inventory"]["donor_ids"] = ["D1", "D2"]
        domain["identifier_inventory"]["founder_ids"] = ["F1", "F2"]
        return source

    def test_plant_anti_distributed_conjunction_union_dedupe_and_reorder(self):
        source = self._minimal_occurrence_source()

        def requirement(donors, founders):
            return {
                "domain": plant_module.D1, "scope_id": SCOPE, "region_ids": [], "locus_ids": [], "axis_ids": [],
                **{kind: [] for kind in ledger_module.PLANT_SELECTOR_KINDS},
                "donor_ids": donors, "founder_ids": founders,
            }

        for donors, founders, expected in (
            (["D1"], ["F1"], "satisfied_measured_complete"),
            (["D2"], ["F2"], "satisfied_measured_complete"),
            (["D1", "D2"], ["F1", "F2"], "satisfied_measured_complete"),
            (["D1"], ["F2"], "blocked_missing"),
            (["D2"], ["F1"], "blocked_missing"),
        ):
            with self.subTest(donors=donors, founders=founders):
                selected = requirement(donors, founders)
                work = {"selector_occurrences": 0, "selector_gap_work": 0}
                coverage, _ = ledger_module._coverage_for_requirement(
                    research([selected]), selected, "requirement_0001", [source],
                    {"selector_occurrences": 0, "selector_gap_work": 0},
                    {"selector_occurrences": 0, "selector_gap_work": 0}, work,
                )
                self.assertEqual(coverage["status"], expected)
                if expected == "blocked_missing":
                    self.assertIn("plant_regeneration_joint_occurrence_gap", coverage["blocking_codes"])
                    self.assertEqual(coverage["joint_occurrence_gap_ids"], ["donor_id:" + donors[0], "founder_id:" + founders[0]])
                else:
                    self.assertEqual(coverage["joint_occurrence_gap_ids"], [])
        selected = requirement(["D1", "D2"], ["F1", "F2"])
        first, _ = ledger_module._coverage_for_requirement(
            research([selected]), selected, "requirement_0001", [source],
            {"selector_occurrences": 0, "selector_gap_work": 0}, {"selector_occurrences": 0, "selector_gap_work": 0},
        )
        reordered = copy.deepcopy(source)
        reordered["native_domains"][0]["native_identifier_statuses"].reverse()
        second, _ = ledger_module._coverage_for_requirement(
            research([selected]), selected, "requirement_0001", [reordered],
            {"selector_occurrences": 0, "selector_gap_work": 0}, {"selector_occurrences": 0, "selector_gap_work": 0},
        )
        self.assertEqual(first, second)
        self.assertEqual(len({item["native_observation_id"] for item in first["native_identifier_statuses"]}), 2)

    def test_plant_shared_ids_no_ancestor_or_process_substitution_and_scope_bindings(self):
        d5_raw = self.raw_for_domain(plant_module.D5)
        d5_report = self.documents_by_domain[plant_module.D5]
        first = self.eligible_assessment(d5_report, plant_module.D5, subject_kind="founding_line", sexual_generation_index=0)
        second = self.eligible_assessment(d5_report, plant_module.D5, subject_kind="progeny_line", sexual_generation_index=1)
        first_exact = self.occurrence_requirement(d5_report, first)
        second_exact = self.occurrence_requirement(d5_report, second)
        mismatched = {
            "domain": plant_module.D5,
            "founder_ids": first_exact["founder_ids"], "lineage_ids": second_exact["lineage_ids"],
            "generation_ids": first_exact["generation_ids"], "endpoint_ids": first_exact["endpoint_ids"],
            "assay_ids": first_exact["assay_ids"], "unit_ids": first_exact["unit_ids"],
        }
        d1_raw = self.raw_for_domain(plant_module.D1)
        d1_report = self.documents_by_domain[plant_module.D1]
        transition = next(item for item in d1_report["observation_assessments"] if item["subject_kind"] == "transition")
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(directory, [("plant-no-stitch", d5_raw, SCOPE)], [research([mismatched])])
            coverage = compose_safety_evidence_ledger(request)["coverage"][0]
            self.assertEqual(coverage["status"], "blocked_missing")
            self.assertIn("plant_regeneration_joint_occurrence_gap", coverage["blocking_codes"])
            request = self.write_request(
                directory,
                [("plant-transition", d1_raw, SCOPE)],
                [research([{"domain": transition["domain"], "unit_ids": [transition["subject_id"]]}])],
            )
            coverage = compose_safety_evidence_ledger(request)["coverage"][0]
            self.assertEqual(coverage["missing_unit_ids"], [transition["subject_id"]])
            self.assertEqual(coverage["status"], "blocked_missing")
        d3_raw = self.raw_for_domain(plant_module.D3)
        d3_report = self.documents_by_domain[plant_module.D3]
        treated = self.eligible_assessment(d3_report, plant_module.D3, arm_id="TEST-arm-treated", subject_kind="t0_plant")
        exact = self.occurrence_requirement(d3_report, treated)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(directory, [("plant-context", d3_raw, SCOPE)], [research([exact])])
            coverage = compose_safety_evidence_ledger(request)["coverage"][0]
            retained = next(item for item in coverage["native_identifier_statuses"] if item["id_kind"] == "unit_id")
            context = retained["native_occurrence_context"]
            self.assertEqual(context["scope"]["arm_id"], "TEST-arm-treated")
            self.assertEqual(context["native_subject"]["homeolog_resolution_state"], "resolved")
            self.assertEqual(context["native_subject"]["haplotype_resolution_state"], "resolved")
            self.assertIn("allele_dosage_state", context["native_subject"])
            self.assertEqual(context["native_requirement"]["resolution_scope"], "whole_line_resolved")
            self.assertEqual(context["delivery_route"], "in_planta")
            self.assertTrue(context["native_intervention"]["editor_used"])
            self.assertFalse(context["native_intervention"]["vector_used"])
            self.assertGreater(len(context["native_qc_assessments"]), 1)

    def test_plant_sector_and_editor_vector_persistence_context_bindings(self):
        sector_input = self.plant_helpers["measured_document"]({"D3"}, ("direct_organogenesis",))
        sector_input["scope_id"] = SCOPE
        sectors = []
        for line in ("A", "B"):
            event = next(item for item in sector_input["regeneration_events"] if item["regeneration_event_id"] == f"TEST-event-treated-{line}-direct_organogenesis")
            t0 = next(item for item in sector_input["t0_plants"] if item["t0_plant_id"] == f"TEST-t0-treated-{line}-direct_organogenesis")
            sector_id = f"TEST-sector-unresolved-{line}"
            sector = {
                "mosaic_sector_id": sector_id,
                **{field: t0[field] for field in plant_module.COMMON_SUBJECT_FIELDS},
                "sector_kind": "TEST-ONLY sector-specific unresolved measurement",
                "mosaicism_state": "mosaic", "chimerism_state": "chimeric", "allele_dosage_state": "mixed",
                "homeolog_resolution_state": "unresolved", "haplotype_resolution_state": "mixed",
                "mosaic_resolution_state": "unresolved", "outcome_status": "off_type",
            }
            sector_input["mosaic_sectors"].append(sector)
            sectors.append(sector)
            sector_input["lineage_links"].append({
                "link_id": f"TEST-sector-unresolved-link-{line}", "link_kind": "regeneration_sector",
                "from_id": event["regeneration_event_id"], "to_id": sector_id,
                "provenance": self.plant_helpers["provenance"](),
                "description": "TEST-ONLY unresolved sector ancestry; no ancestor borrowing.",
            })
            template = next(
                item for item in sector_input["transitions"]
                if item["allocated_subject_ids"] == [event["regeneration_event_id"]] and item["from_stage"] == "regeneration_event"
            )
            transition = copy.deepcopy(template)
            transition.update(
                transition_id=f"TEST-sector-unresolved-transition-{line}",
                allocated_native_unit="TEST-sector-allocation", advanced_child_ids=[sector_id],
                parent_child_links=[{"parent_id": event["regeneration_event_id"], "child_ids": [sector_id]}],
            )
            sector_input["transitions"].append(transition)
        requirement = next(
            item for item in sector_input["requirements"]
            if item["domain"] == plant_module.D3 and item["arm_id"] == "TEST-arm-treated" and item["role"] == "intended_edit"
        )
        requirement["subject_kind"] = "mosaic_sector"
        requirement["resolution_scope"] = "sector_specific"
        original = [item for item in sector_input["observations"] if item["requirement_id"] == requirement["requirement_id"]]
        sector_input["observations"] = [item for item in sector_input["observations"] if item["requirement_id"] != requirement["requirement_id"]]
        for index, sector in enumerate(sectors):
            observation = copy.deepcopy(original[index])
            observation.update(
                observation_id=f"TEST-sector-unresolved-observation-{index}",
                subject_id=sector["mosaic_sector_id"], subject_kind="mosaic_sector",
            )
            sector_input["observations"].append(observation)
        sector_report = assess_plant_regeneration_generational_empirical_input(sector_input)
        sector_assessment = next(item for item in sector_report["observation_assessments"] if item["subject_kind"] == "mosaic_sector")
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("plant-sector", encode_plant_regeneration_generational_empirical(sector_report), SCOPE)],
                [research([self.occurrence_requirement(sector_report, sector_assessment)])],
            )
            coverage = compose_safety_evidence_ledger(request)["coverage"][0]
            self.assertEqual(coverage["status"], "blocked_insufficient")
            context = next(item for item in coverage["native_identifier_statuses"] if item["id_kind"] == "unit_id")["native_occurrence_context"]
            self.assertEqual(context["native_subject"]["identifiers"]["mosaic_sector_id"], sector_assessment["subject_id"])
            self.assertEqual(context["native_subject"]["allele_dosage_state"], "mixed")
            self.assertEqual(context["native_subject"]["homeolog_resolution_state"], "unresolved")
            self.assertEqual(context["native_subject"]["haplotype_resolution_state"], "mixed")
            self.assertEqual(context["native_requirement"]["resolution_scope"], "sector_specific")

        original_arms = copy.deepcopy(self.plant_helpers["ARMS"])
        original_d3_arms = copy.deepcopy(self.plant_helpers["DOMAIN_ARMS"]["D3"])
        try:
            self.plant_helpers["ARMS"]["vector"] = "vector"
            self.plant_helpers["DOMAIN_ARMS"]["D3"] = (*original_d3_arms, "vector")
            vector_input = self.plant_helpers["measured_document"]({"D3"})
        finally:
            self.plant_helpers["ARMS"].clear()
            self.plant_helpers["ARMS"].update(original_arms)
            self.plant_helpers["DOMAIN_ARMS"]["D3"] = original_d3_arms
        vector_input["scope_id"] = SCOPE
        self.assertTrue(vector_input["intervention"]["vector_used"])
        vector_report = assess_plant_regeneration_generational_empirical_input(vector_input)
        self.assertEqual(vector_report["evidence_gates"][plant_module.D3]["evidence_status"], "measured_complete_for_research_evidence")
        roles = ("ongoing_editor_expression", "ongoing_vector_expression", "ongoing_vector_integration")
        vector_raw = encode_plant_regeneration_generational_empirical(vector_report)
        assessments = [self.eligible_assessment(vector_report, plant_module.D3, role=role) for role in roles]
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("plant-persistence", vector_raw, SCOPE)],
                [research([self.occurrence_requirement(vector_report, assessment)], claim_id=f"persistence-{role}") for role, assessment in zip(roles, assessments, strict=True)],
            )
            report = compose_safety_evidence_ledger(request)
        persistence_by_claim = {item["claim_id"]: item for item in report["coverage"]}
        for role in roles:
            coverage = persistence_by_claim[f"persistence-{role}"]
            with self.subTest(persistence=role):
                self.assertEqual(coverage["status"], "satisfied_measured_complete")
                context = next(item for item in coverage["native_identifier_statuses"] if item["id_kind"] == "unit_id")["native_occurrence_context"]
                self.assertEqual(context["native_requirement"]["role"], role)
                self.assertGreaterEqual(len(context["native_requirement"]["schedule"]), 2)
                self.assertTrue(context["native_intervention"]["editor_used"])
                self.assertTrue(context["native_intervention"]["vector_used"])

    def test_plant_qc_only_unobserved_failed_qc_and_unique_backfills(self):
        document = copy.deepcopy(self.small_input)
        template_assay = next(item for item in document["assays"] if item["domain"] == plant_module.D2)
        qc_only_assay = copy.deepcopy(template_assay)
        qc_only_assay["assay_id"] = "TEST-plant-qc-only-assay"
        document["assays"].append(qc_only_assay)
        qc_only_id = None
        for qc in list(document["qc_records"]):
            if qc["assay_id"] != template_assay["assay_id"]:
                continue
            addition = copy.deepcopy(qc)
            addition.update(qc_id=qc["qc_id"] + "-qc-only", assay_id=qc_only_assay["assay_id"])
            qc_only_id = addition["qc_id"]
            document["qc_records"].append(addition)
        native_report = assess_plant_regeneration_generational_empirical_input(document)
        raw = encode_plant_regeneration_generational_empirical(native_report)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("plant-qc-only", raw, SCOPE)],
                [research([
                    {"domain": plant_module.D2, "assay_ids": [qc_only_assay["assay_id"]]},
                    {"domain": plant_module.D2, "qc_ids": [qc_only_id]},
                ])],
            )
            report = compose_safety_evidence_ledger(request)
            for coverage in report["coverage"]:
                self.assertEqual(coverage["status"], "blocked_missing")
                self.assertEqual(coverage["coverage_status"], "not_assessed")
                self.assertTrue(any(item["status"] == "not_assessed" for item in coverage["native_identifier_statuses"]))
                self.assertTrue(any("qc_only" in code or "qc_only_not_measurement" in code for item in coverage["native_identifier_statuses"] for code in item["coverage_ineligibility_codes"]))
        document = copy.deepcopy(self.small_input)
        observation = document["observations"][0]
        requirement_id = observation["requirement_id"]
        document["observations"] = [item for item in document["observations"] if item["requirement_id"] != requirement_id]
        native_report = assess_plant_regeneration_generational_empirical_input(document)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("plant-unobserved", encode_plant_regeneration_generational_empirical(native_report), SCOPE)],
                [research([{"domain": plant_module.D2, "endpoint_ids": [requirement_id]}])],
            )
            report = compose_safety_evidence_ledger(request)
            coverage = report["coverage"][0]
            self.assertIn("plant_endpoint_id_not_observed", coverage["blocking_codes"])
            self.assertTrue(any(item["json_pointer"].startswith("/requirements/") for item in coverage["native_identifier_statuses"]))
            domain = next(item for item in report["sources"][0]["native_domains"] if item["domain"] == plant_module.D2)
            backfills = [item for item in domain["native_identifier_statuses"] if item["status"] == "not_assessed"]
            self.assertEqual(len({item["json_pointer"] for item in backfills}), len(backfills))
        document = copy.deepcopy(self.small_input)
        observation = document["observations"][0]
        next(item for item in document["qc_records"] if item["assay_id"] == observation["assay_id"])["status"] = "failed"
        native_report = assess_plant_regeneration_generational_empirical_input(document)
        assessment = next(item for item in native_report["observation_assessments"] if item["observation_id"] == observation["observation_id"])
        self.assertEqual(assessment["empirical_status"], "not_eligible")
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("plant-qc-failed", encode_plant_regeneration_generational_empirical(native_report), SCOPE)],
                [research([self.occurrence_requirement(native_report, assessment)])],
            )
            coverage = compose_safety_evidence_ledger(request)["coverage"][0]
            self.assertEqual(coverage["status"], "blocked_insufficient")
            self.assertIn("plant_occurrence_not_measured", coverage["blocking_codes"])
            self.assertTrue(all(not item["coverage_eligible"] for item in coverage["native_identifier_statuses"]))

    def test_plant_negative_observed_zero_bounds_missing_and_insufficient_states(self):
        base = self.plant_helpers["measured_document"]({"D3"})
        base["scope_id"] = SCOPE
        target = next(item for item in base["observations"] if isinstance(item["native_value"], Decimal))
        cases = ("negative", "observed_zero", "below_lod", "not_assessed", "insufficient")
        expected_statuses = {
            "negative": "measured_negative_declared", "observed_zero": "measured_observed_zero_declared",
            "below_lod": "measured_bound_declared", "not_assessed": "not_assessed", "insufficient": "insufficient",
        }
        for case in cases:
            with self.subTest(case=case), tempfile.TemporaryDirectory() as directory:
                document = copy.deepcopy(base)
                observation = next(item for item in document["observations"] if item["observation_id"] == target["observation_id"])
                if case == "negative":
                    observation["detection_status"] = "negative"
                elif case == "observed_zero":
                    observation.update(
                        detection_status="observed_zero", native_value=Decimal(0), lod=None, loq=None,
                        denominator_n=2, denominator_unit=observation["native_unit"], fully_ascertained=True,
                    )
                elif case == "below_lod":
                    observation.update(detection_status="below_lod", native_value=None)
                elif case == "not_assessed":
                    observation.update(
                        status="not_assessed", status_reason="TEST-ONLY missing native observation",
                        detection_status="not_applicable", native_value=None, lod=None, loq=None,
                        denominator_n=None, denominator_unit=None, fully_ascertained=None,
                    )
                else:
                    observation["direct_measurement"] = False
                native_report = assess_plant_regeneration_generational_empirical_input(document)
                assessment = next(item for item in native_report["observation_assessments"] if item["observation_id"] == observation["observation_id"])
                raw = encode_plant_regeneration_generational_empirical(native_report)
                request = self.write_request(directory, [("plant-states", raw, SCOPE)], [research([self.occurrence_requirement(native_report, assessment)])])
                coverage = compose_safety_evidence_ledger(request)["coverage"][0]
                retained = next(item for item in coverage["native_identifier_statuses"] if item["id_kind"] == "unit_id")
                self.assertEqual(retained["status"], expected_statuses[case])
                self.assertEqual(retained["native_detection_status"], observation["detection_status"])
                self.assertEqual(retained["native_occurrence_context"]["native_measurement"]["native_value"], observation["native_value"])
                if case in ("negative", "observed_zero"):
                    self.assertEqual(coverage["status"], "satisfied_measured_complete")
                elif case == "not_assessed":
                    self.assertEqual(coverage["status"], "blocked_missing")
                    self.assertEqual(coverage["coverage_status"], "not_assessed")
                else:
                    self.assertEqual(coverage["status"], "blocked_insufficient")

    def test_plant_comparator_cross_arm_generation_and_cycle_substitution(self):
        treated = self.eligible_assessment(self.small_document, plant_module.D2, arm_id="TEST-arm-treated")
        comparator = next(
            item for item in self.small_document["observation_assessments"]
            if item["domain"] == plant_module.D2 and item["arm_id"] != "TEST-arm-treated"
            and item["empirical_status"] == "eligible_direct_measured"
        )
        treated_exact = self.occurrence_requirement(self.small_document, treated)
        comparator_exact = self.occurrence_requirement(self.small_document, comparator)
        cross_arm = copy.deepcopy(treated_exact)
        cross_arm["unit_ids"] = comparator_exact["unit_ids"]
        cross_arm["assignment_cluster_ids"] = comparator_exact["assignment_cluster_ids"]

        d7_raw = self.raw_for_domain(plant_module.D7)
        d7_report = self.documents_by_domain[plant_module.D7]
        generation = self.eligible_assessment(d7_report, plant_module.D7, sexual_generation_index=1)
        generation_exact = self.occurrence_requirement(d7_report, generation)
        cross_generation = copy.deepcopy(generation_exact)
        cross_generation["generation_ids"] = ["2"]

        d6_raw = self.raw_for_domain(plant_module.D6)
        d6_report = self.documents_by_domain[plant_module.D6]
        cycle = self.eligible_assessment(d6_report, plant_module.D6, clonal_cycle_index=1)
        cycle_exact = self.occurrence_requirement(d6_report, cycle)
        cross_cycle = copy.deepcopy(cycle_exact)
        cross_cycle["clonal_cycle_ids"] = ["2"]

        cross_exact = self.occurrence_requirement(
            d7_report,
            self.eligible_assessment(d7_report, plant_module.D5, subject_kind="cross"),
        )
        seed_exact = self.occurrence_requirement(
            d7_report,
            self.eligible_assessment(d7_report, plant_module.D5, subject_kind="seed_lot"),
        )
        cross_seed = copy.deepcopy(cross_exact)
        cross_seed["seed_ids"] = seed_exact["seed_ids"]

        for label, raw, requirements in (
            ("cross-arm", self.small_raw, [("cross-arm", cross_arm)]),
            ("cross-generation-and-seed", d7_raw, [("cross-generation", cross_generation), ("cross-seed", cross_seed)]),
            ("cross-cycle", d6_raw, [("cross-cycle", cross_cycle)]),
        ):
            with tempfile.TemporaryDirectory() as directory:
                request = self.write_request(
                    directory,
                    [(f"plant-substitution-{label}", raw, SCOPE)],
                    [research([req], claim_id=case_label) for case_label, req in requirements],
                )
                report = compose_safety_evidence_ledger(request)
            sub_by_claim = {item["claim_id"]: item for item in report["coverage"]}
            for case_label, _ in requirements:
                coverage = sub_by_claim[case_label]
                with self.subTest(case=case_label):
                    self.assertEqual(coverage["status"], "blocked_missing")
                    self.assertIn("plant_regeneration_joint_occurrence_gap", coverage["blocking_codes"])
                    self.assertTrue(coverage["joint_occurrence_gap_ids"])

    def test_plant_duplicate_identical_and_contradictory_sources(self):
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("plant-a", self.small_raw, SCOPE), ("plant-b", self.small_raw, SCOPE)],
                [research([{"domain": plant_module.D2}])],
            )
            report = compose_safety_evidence_ledger(request)
            self.assertEqual(report["coverage"][0]["status"], "blocked_ambiguous")
            self.assertEqual(report["conflicts"][0]["kind"], "ambiguous_duplicate_source_coverage")
        conflicting_input = copy.deepcopy(self.small_input)
        conflicting_input["evidence_ledger"][plant_module.DOMAIN_LEDGER_KEYS[plant_module.D2]]["status"] = "insufficient"
        conflicting_raw = encode_plant_regeneration_generational_empirical(
            assess_plant_regeneration_generational_empirical_input(conflicting_input)
        )
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("plant-complete", self.small_raw, SCOPE), ("plant-conflict", conflicting_raw, SCOPE)],
                [research([{"domain": plant_module.D2}])],
            )
            report = compose_safety_evidence_ledger(request)
            self.assertEqual(report["coverage"][0]["status"], "blocked_contradictory")
            self.assertEqual(report["conflicts"][0]["kind"], "unresolved_evidence_status_conflict")

    def test_plant_every_forged_native_mirror_is_rebuilt_privately(self):
        mutations = (
            ("ledger", lambda doc: doc["evidence_ledger"][plant_module.DOMAIN_LEDGER_KEYS[plant_module.D2]].update(status="not_assessed")),
            ("summary", lambda doc: doc["domain_summaries"][plant_module.D2]["requirement_time_accounting"].clear()),
            ("cohort", lambda doc: doc["domain_summaries"][plant_module.D2]["cohort_accounting"].clear()),
            ("completer", lambda doc: doc["domain_summaries"][plant_module.D2]["common_completer_map"].clear()),
            ("qc", lambda doc: doc["qc_assessments"][0].update(declared_status="failed")),
            ("assessment", lambda doc: doc["observation_assessments"][0].update(actual_time=Decimal(999))),
            ("transition", lambda doc: doc["native_transition_accounting"][0].update(allocated_n=999)),
            ("gate", lambda doc: doc["evidence_gates"][plant_module.D2].update(gate_passed_for_research_evidence=False)),
            ("readiness", lambda doc: doc["readiness"].update(clinical_ready=True)),
            ("inference", lambda doc: doc["inference_boundaries"].update(surrogate_substitution_performed=True)),
            ("claim", lambda doc: next(iter(doc["biological_and_clinical_claim_gates"].values())).update(claim_supported=True)),
            ("completeness", lambda doc: doc["research_completeness"].update(gate_passed_for_research_evidence=False)),
            ("input-summary", lambda doc: doc["input_summary"].update(observations_count=0)),
            ("resource", lambda doc: doc["resource_usage"]["observations"].update(used=0)),
            ("candidate", lambda doc: doc["resource_usage"]["candidate_scopes"].update(used=0)),
            ("scope", lambda doc: doc["scope"].update(cross_species_generation_cycle_or_unit_pooling_performed=True)),
            ("schedule", lambda doc: doc["requirements"][0].update(schedule=[Decimal(999)])),
            ("native-value", lambda doc: doc["observations"][0].update(native_value="FORGED")),
            ("nonclaims", lambda doc: doc["nonclaims"].clear()),
            ("limitations", lambda doc: doc.update(method_limitations=[])),
        )
        for label, mutation in mutations:
            with self.subTest(forgery=label), tempfile.TemporaryDirectory() as directory:
                document = copy.deepcopy(self.small_document)
                mutation(document)
                raw = plant_module._canonical_json(document) + b"\n"
                request = self.write_request(directory, [("plant-forged", raw, SCOPE)], [research([{"domain": plant_module.D2}])])
                with self.assertRaises(ValueError):
                    compose_safety_evidence_ledger(request)

    def test_plant_exact_scope_pin_identity_and_exact_decimal_parser(self):
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(directory, [("plant-scope", self.small_raw, "other-scope")], [research([{"domain": plant_module.D2}], scope="other-scope")])
            with self.assertRaisesRegex(ValueError, "scope_id does not match"):
                compose_safety_evidence_ledger(request)
            request = self.write_request(directory, [("plant-bytes", self.small_raw, SCOPE)], [research([{"domain": plant_module.D2}])])
            document = json.loads(request.read_text())
            document["reports"][0]["bytes"] -= 1
            request.write_bytes(encoded(document))
            with self.assertRaisesRegex(ValueError, "byte count mismatch"):
                compose_safety_evidence_ledger(request)
            document = json.loads(request.read_text())
            document["reports"][0]["bytes"] = len(self.small_raw)
            document["reports"][0]["sha256"] = "0" * 64
            request.write_bytes(encoded(document))
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                compose_safety_evidence_ledger(request)
        for field, value in (
            ("analysis_kind", "forged-analysis"), ("research_only", False),
            ("scope_provenance", "authenticated"), ("scope_authenticated", True),
            ("biological_validation_status", "established"),
        ):
            with self.subTest(identity=field), tempfile.TemporaryDirectory() as directory:
                document = copy.deepcopy(self.small_document)
                document[field] = value
                raw = plant_module._canonical_json(document) + b"\n"
                request = self.write_request(directory, [("plant-identity", raw, SCOPE)], [research([{"domain": plant_module.D2}])])
                with self.assertRaisesRegex(ValueError, "inconsistent plant regeneration/generational"):
                    compose_safety_evidence_ledger(request)
        with self.assertRaises(ValueError):
            ledger_module._parse_report_json(
                b'{"schema_id":"baseevidence-plant-regeneration-generational-empirical/1","value":1e9999}',
                "plant exponent probe",
            )

    def test_plant_exact_decimal_and_mixed_legacy_compositions(self):
        document = self.plant_helpers["measured_document"]({"D3"}, ("direct_organogenesis",))
        document["scope_id"] = SCOPE
        exact_time = Decimal("0.0000000000000000000000000001")
        exact_value = Decimal("1.2500000000000000000000000001")
        exact_loq = Decimal("0.0500000000000000000000000001")
        observation = next(item for item in document["observations"] if isinstance(item["native_value"], Decimal))
        requirement = next(item for item in document["requirements"] if item["requirement_id"] == observation["requirement_id"])
        requirement["schedule"] = [exact_time]
        for item in document["observations"]:
            if item["requirement_id"] == requirement["requirement_id"]:
                item.update(scheduled_time=exact_time, actual_time=exact_time)
        observation.update(native_value=exact_value, loq=exact_loq)
        native_report = assess_plant_regeneration_generational_empirical_input(document)
        raw = encode_plant_regeneration_generational_empirical(native_report)
        assessment = next(item for item in native_report["observation_assessments"] if item["observation_id"] == observation["observation_id"])
        occurrence = self.occurrence_requirement(native_report, assessment)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(directory, [("plant-exact", raw, SCOPE)], [research([occurrence])])
            report = compose_safety_evidence_ledger(request)
            retained = next(item for item in report["sources"][0]["native_observations"] if item["observation_id"] == observation["observation_id"])
            self.assertEqual(retained["native_value"], exact_value)
            self.assertEqual(retained["loq"], exact_loq)
            output = encode_safety_evidence_ledger(report)
            for exact in (exact_time, exact_value, exact_loq):
                self.assertIn(plant_module._canonical_number(exact).encode(), output)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("plant-exact", raw, SCOPE), ("legacy-pigmentation", self.mixed_legacy_raw, SCOPE)],
                [research([occurrence, {"domain": PIGMENTATION_EMPIRICAL_DOMAINS[0]}])],
            )
            mixed = encode_safety_evidence_ledger(compose_safety_evidence_ledger(request))
            self.assertIn(plant_module._canonical_number(exact_value).encode(), mixed)
            self.assertIn(b"-0.30000000000000004", mixed)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory,
                [("legacy-pigmentation", self.mixed_legacy_raw, SCOPE)],
                [research([{"domain": PIGMENTATION_EMPIRICAL_DOMAINS[0]}])],
            )
            legacy_report = compose_safety_evidence_ledger(request)
            legacy_output = encode_safety_evidence_ledger(legacy_report)
            self.assertEqual(legacy_output, encoded(legacy_report))
            for vocabulary in (b"plant_regeneration_generational_empirical", b"plant_candidate_scopes", b"wgs_nondetection_not_stability"):
                self.assertNotIn(vocabulary, legacy_output)

    def test_plant_recursive_reorder_resource_precharge_bare_scans_and_output_cap(self):
        reordered = self.plant_helpers["reverse_arrays"](self.small_input)
        self.assertEqual(
            encode_plant_regeneration_generational_empirical(assess_plant_regeneration_generational_empirical_input(reordered)),
            self.small_raw,
        )
        assessment = self.eligible_assessment(self.small_document, plant_module.D2)
        occurrence = self.occurrence_requirement(self.small_document, assessment)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(directory, [("plant-resource", self.small_raw, SCOPE)], [research([occurrence])])
            report = compose_safety_evidence_ledger(request)
            occurrence_used = report["resource_usage"]["plant_selector_occurrences"]["used"]
            gap_used = report["resource_usage"]["plant_selector_gap_work"]["used"]
            self.assertGreater(occurrence_used, 0)
            self.assertGreater(gap_used, 0)
            for constant in ("MAX_PLANT_SELECTOR_OCCURRENCES", "MAX_PLANT_SELECTOR_GAP_WORK", "MAX_PLANT_CANDIDATE_SCOPES"):
                with self.subTest(cap=constant), mock.patch.object(ledger_module, constant, 0), mock.patch.object(
                    ledger_module, "_id_gap_strings", side_effect=AssertionError("ID scan reached before budget charge")
                ), self.assertRaises(ValueError):
                    compose_safety_evidence_ledger(request)
            for constant, used in (("MAX_PLANT_SELECTOR_OCCURRENCES", occurrence_used), ("MAX_PLANT_SELECTOR_GAP_WORK", gap_used)):
                with self.subTest(cap_minus_one=constant), mock.patch.object(ledger_module, constant, used - 1), self.assertRaises(ValueError):
                    compose_safety_evidence_ledger(request)
                with self.subTest(exact_cap=constant), mock.patch.object(ledger_module, constant, used):
                    compose_safety_evidence_ledger(request)
            double_request = self.write_request(
                directory,
                [("plant-resource", self.small_raw, SCOPE)],
                [research([occurrence]), research([occurrence], claim_id="research-two")],
            )
            double_report = compose_safety_evidence_ledger(double_request)
            self.assertEqual(double_report["resource_usage"]["plant_selector_occurrences"]["used"], 2 * occurrence_used)
            self.assertEqual(double_report["resource_usage"]["plant_selector_gap_work"]["used"], 2 * gap_used)
            with mock.patch.object(ledger_module, "MAX_OUTPUT_BYTES", 24), self.assertRaisesRegex(ValueError, "serialized bytes"):
                encode_safety_evidence_ledger(report)
            bare_request = self.write_request(directory, [("plant-bare", self.small_raw, SCOPE)], [research([{"domain": plant_module.D2}])])
            bare_composed = compose_safety_evidence_ledger(bare_request)
        bare_source = copy.deepcopy(bare_composed["sources"][0])
        bare_domain = next(item for item in bare_source["native_domains"] if item["domain"] == plant_module.D2)

        class CountingList(list):
            def __init__(self, values):
                super().__init__(values)
                self.iterated_items = 0

            def __iter__(self):
                self.iterated_items += len(self)
                return super().__iter__()

        status_counter = CountingList(bare_domain["native_identifier_statuses"])
        bare_domain["native_identifier_statuses"] = status_counter
        inventory_counters = {}
        for kind, values in bare_domain["identifier_inventory"].items():
            counter = CountingList(values)
            bare_domain["identifier_inventory"][kind] = counter
            inventory_counters[kind] = counter
        bare_requirement = {
            "domain": plant_module.D2, "scope_id": SCOPE, "region_ids": [], "locus_ids": [], "axis_ids": [],
            **{kind: [] for kind in ledger_module.PLANT_SELECTOR_KINDS},
        }
        work = {"selector_occurrences": 0, "selector_gap_work": 0}
        for constant in ("MAX_PLANT_SELECTOR_OCCURRENCES", "MAX_PLANT_SELECTOR_GAP_WORK"):
            with mock.patch.object(ledger_module, constant, 0):
                ledger_module._coverage_for_requirement(
                    research([bare_requirement]), bare_requirement, "requirement_0001", [bare_source],
                    {"selector_occurrences": 0, "selector_gap_work": 0}, {"selector_occurrences": 0, "selector_gap_work": 0}, work,
                )
        self.assertEqual(status_counter.iterated_items, 0)
        self.assertEqual(sum(item.iterated_items for item in inventory_counters.values()), 0)
        self.assertEqual(work, {"selector_occurrences": 0, "selector_gap_work": 0})
        self.assertEqual(ledger_module.MAX_PLANT_CANDIDATE_SCOPES, 1_000_000)
        self.assertEqual(ledger_module.MAX_PLANT_SELECTOR_OCCURRENCES, 1_000_000)
        self.assertEqual(ledger_module.MAX_PLANT_SELECTOR_GAP_WORK, 8_000_000)
        self.assertEqual(ledger_module.MAX_OUTPUT_BYTES, 32_000_000)

        selected_source = copy.deepcopy(report["sources"][0])
        selected_domain = next(item for item in selected_source["native_domains"] if item["domain"] == plant_module.D2)
        selected_status = CountingList(selected_domain["native_identifier_statuses"])
        selected_domain["native_identifier_statuses"] = selected_status
        selected_inventory = {}
        for kind, values in selected_domain["identifier_inventory"].items():
            counter = CountingList(values)
            selected_domain["identifier_inventory"][kind] = counter
            selected_inventory[kind] = counter
        selected_requirement = {
            **occurrence, "scope_id": SCOPE, "region_ids": [], "locus_ids": [], "axis_ids": [],
            **{kind: occurrence.get(kind, []) for kind in ledger_module.PLANT_SELECTOR_KINDS},
        }
        selected_kinds = tuple(kind for kind in ledger_module.PLANT_SELECTOR_KINDS if selected_requirement[kind])
        kind_count = len(selected_kinds)
        occurrence_count = selected_domain["native_selector_occurrence_count"]
        status_count = selected_domain["native_selector_status_count"]
        inventory_count = sum(len(selected_domain["identifier_inventory"][kind]) for kind in selected_kinds)
        request_count = sum(len(selected_requirement[kind]) for kind in selected_kinds)
        expected_occurrence_work = kind_count * occurrence_count
        expected_gap_work = kind_count * (status_count + occurrence_count + inventory_count) + request_count
        selected_work = {"selector_occurrences": 0, "selector_gap_work": 0}
        selected_coverage, _ = ledger_module._coverage_for_requirement(
            research([selected_requirement]), selected_requirement, "requirement_0001", [selected_source],
            {"selector_occurrences": 0, "selector_gap_work": 0}, {"selector_occurrences": 0, "selector_gap_work": 0}, selected_work,
        )
        self.assertEqual(selected_work, {"selector_occurrences": expected_occurrence_work, "selector_gap_work": expected_gap_work})
        self.assertEqual(selected_status.iterated_items, kind_count * status_count)
        self.assertEqual(sum(item.iterated_items for item in selected_inventory.values()), inventory_count)
        self.assertLessEqual(len(selected_coverage["native_identifier_statuses"]), expected_occurrence_work)
        for constant in ("MAX_PLANT_SELECTOR_OCCURRENCES", "MAX_PLANT_SELECTOR_GAP_WORK"):
            selected_status.iterated_items = 0
            for counter in selected_inventory.values():
                counter.iterated_items = 0
            with self.subTest(selected_precharge=constant), mock.patch.object(ledger_module, constant, 0), self.assertRaises(ValueError):
                ledger_module._coverage_for_requirement(
                    research([selected_requirement]), selected_requirement, "requirement_0001", [selected_source],
                    {"selector_occurrences": 0, "selector_gap_work": 0}, {"selector_occurrences": 0, "selector_gap_work": 0},
                    {"selector_occurrences": 0, "selector_gap_work": 0},
                )
            self.assertEqual(selected_status.iterated_items, 0)
            self.assertEqual(sum(item.iterated_items for item in selected_inventory.values()), 0)

    def test_plant_deterministic_source_claim_requirement_reorder(self):
        assessment = self.eligible_assessment(self.small_document, plant_module.D2)
        claims = [
            research([self.occurrence_requirement(self.small_document, assessment), {"domain": PIGMENTATION_EMPIRICAL_DOMAINS[0]}]),
            biological([{"domain": domain} for domain in PLANT_DOMAINS]),
        ]
        specs = [("plant-a", self.small_raw, SCOPE), ("legacy-pigmentation", self.mixed_legacy_raw, SCOPE)]
        with tempfile.TemporaryDirectory() as first_dir, tempfile.TemporaryDirectory() as second_dir:
            first_request = self.write_request(first_dir, specs, claims)
            reversed_claims = copy.deepcopy(claims)
            for claim in reversed_claims:
                claim["requirements"].reverse()
            reversed_claims.reverse()
            second_request = self.write_request(second_dir, list(reversed(specs)), reversed_claims)
            first = encode_safety_evidence_ledger(compose_safety_evidence_ledger(first_request))
            second = encode_safety_evidence_ledger(compose_safety_evidence_ledger(second_request))
            self.assertEqual(first, second)
            self.assertTrue(first.endswith(b"\n"))
            self.assertEqual(json.loads(first)["schema_id"], SCHEMA_ID)

    def test_plant_committed_cli_replay_no_clobber_race_and_dangling_symlink(self):
        request_path = EXAMPLE_DIR / "request_plant_regeneration_generational.json"
        before = {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in EXAMPLE_DIR.glob("*.json")}
        with tempfile.TemporaryDirectory() as directory:
            outputs = []
            for name in ("first.json", "second.json"):
                target = Path(directory) / name
                with redirect_stdout(io.StringIO()) as stdout:
                    self.assertEqual(main(["compose-safety-evidence-ledger", "--request", str(request_path), "--out", str(target)]), 0)
                    self.assertEqual(target.read_bytes(), stdout.getvalue().encode("utf-8"))
                outputs.append(target.read_bytes())
            self.assertEqual(outputs[0], outputs[1])
            original = outputs[0]
            with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught:
                main(["compose-safety-evidence-ledger", "--request", str(request_path), "--out", str(Path(directory) / "first.json")])
            self.assertEqual(caught.exception.code, 2)
            self.assertIn("append-only", stderr.getvalue())
            self.assertEqual(stdout.getvalue(), "")
            self.assertEqual((Path(directory) / "first.json").read_bytes(), original)
            race = Path(directory) / "race.json"
            real_link = os.link

            def racing_link(source, target):
                Path(target).write_bytes(b"competitor\n")
                return real_link(source, target)

            with mock.patch.object(os, "link", racing_link), redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                main(["compose-safety-evidence-ledger", "--request", str(request_path), "--out", str(race)])
            self.assertEqual(race.read_bytes(), b"competitor\n")
            if hasattr(os, "symlink"):
                dangling = Path(directory) / "dangling.json"
                dangling.symlink_to(Path(directory) / "absent-target.json")
                with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                    main(["compose-safety-evidence-ledger", "--request", str(request_path), "--out", str(dangling)])
                self.assertTrue(dangling.is_symlink())
                self.assertFalse(dangling.exists())
        after = {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in EXAMPLE_DIR.glob("*.json")}
        self.assertEqual(before, after)

    def test_plant_committed_artifact_request_and_all_legacy_19_7_preservation(self):
        native_path = EXAMPLE_DIR / "plant_regeneration_generational_empirical.json"
        request_path = EXAMPLE_DIR / "request_plant_regeneration_generational.json"
        native_raw = native_path.read_bytes()
        request_raw = request_path.read_bytes()
        self.assertEqual(len(native_raw), 93721)
        self.assertEqual(hashlib.sha256(native_raw).hexdigest(), "4e32df7f1961486cd31f10645dfded6489cf8cb4c30cae8cec65ce6c64495f02")
        self.assertEqual(native_raw, encode_plant_regeneration_generational_empirical(
            assess_plant_regeneration_generational_empirical_input(self.synthetic_input)
        ))
        request_document = json.loads(request_raw)
        self.assertEqual(request_document["reports"][0]["bytes"], len(native_raw))
        self.assertEqual(request_document["reports"][0]["sha256"], hashlib.sha256(native_raw).hexdigest())
        for claim in request_document["claims"]:
            self.assertEqual({item["domain"] for item in claim["requirements"]}, set(PLANT_DOMAINS))
            self.assertEqual(len(claim["requirements"]), 7)
        prior_pins = {
            "calibration.json": "e9c2321db31c112eca9b499bf7824860d4f850096e0a3d78925137bf546828f8",
            "chromatin_multiomic_empirical.json": "108f9eacf549265d397b01bd831f9b18761bae2712e240443c707f4f99f687ab",
            "clonal.json": "82b2c9a8d0c964e2362e370b4f4232cb1965a40bacbc982fb74fb81d71bca900",
            "clonal_spatial_empirical.json": "f82108b4c621b5702226181640dae464236b5a219598bcc72e7125a0ba51dc08",
            "epigenetic.json": "7737c956a50afce7331e3425ebe8099a1cc4ae764861c97c0cfef20547a613f5",
            "immune_pathology_empirical.json": "40dc8fc0ce96bbba1363ea1408e9e0ee8b5b3cf357dd89694ef85725a95e38e2",
            "organismal_exposure_empirical.json": "452f543d3d2b99ff6ba2e9e5d84c058e7e7a25aa9b1cf4754e6e42ac5e1c9070",
            "organismal_function_empirical.json": "619adaec0c36aa7063137aabc29d814be0073af075c13ea3420dd1770e572184",
            "pigmentation.json": "1917b36f776a3cd408e3776328f738724e587b3461d8f08a3a53c8a0d74adc9d",
            "pigmentation_empirical.json": "fc4fa2d0dcf4e984195234b177dfbd78a9b34d81402c333adec96d7e0e44c881",
            "reproductive_developmental_empirical.json": "7fbbb72c63eedc51235ceedf091daa387f39ecc63a8a907fb56e2855994170b5",
            "request.json": "70c85766e50246e632600f6a1aa6e1fa5256a7ed087dd68195fe14bf2049e376",
            "request_chromatin_multiomic.json": "d365587a2a8fa240dd2e9c36052e2163c3696169dbeba3fceb47d1f69e148436",
            "request_immune_pathology.json": "f3468a9a17931143a3204f7913f3becae2edbe84008436f5bbfaf839aa0601da",
            "request_organismal_exposure.json": "6f34cfe0ccac4f614db017f5173004016a821bcbaf078c8c9561d878263efc6a",
            "request_organismal_function.json": "538f84287c4cbe1bf4310aed0cb9c57b749ad4f11e557106c1727a644c0670f9",
            "request_pigmentation_empirical.json": "a7bcbcbaba5d86e4a885a9baa37e9110ed46f9866f28775908d37708e59a6aaf",
            "request_reproductive_developmental.json": "69bb8161c3213c5ace920f2cac93499139c1730c8f2de5cf9e233134bbba0637",
            "spatial.json": "e9b97a266f557396252ca3f1b0c0092c185d0ad13197cabeb9944984c1cd1608",
        }
        self.assertEqual(len(prior_pins), 19)
        for name, digest in prior_pins.items():
            self.assertEqual(hashlib.sha256((EXAMPLE_DIR / name).read_bytes()).hexdigest(), digest, name)
        outputs = []
        for _ in range(2):
            with redirect_stdout(io.StringIO()) as stdout:
                self.assertEqual(main(["compose-safety-evidence-ledger", "--request", str(request_path)]), 0)
                outputs.append(stdout.getvalue().encode("utf-8"))
        self.assertEqual(outputs[0], outputs[1])
        self.assertEqual(len(outputs[0]), 205019)
        self.assertEqual(hashlib.sha256(outputs[0]).hexdigest(), "56dfa42fb950f968b7dc4fb8069b941c867088620b7fe1752918e75eeb15c0ea")
        report = json.loads(outputs[0], parse_float=Decimal)
        claims = {claim["claim_kind"]: claim for claim in report["claims"]}
        self.assertEqual(claims["research_evidence_completeness"]["status"], "blocked_missing")
        self.assertFalse(claims["research_evidence_completeness"]["claim_supported"])
        self.assertEqual(claims["biological_or_clinical"]["status"], "blocked_biological_or_clinical_nonclaim")
        self.assertFalse(claims["biological_or_clinical"]["claim_supported"])
        self.assertTrue(all(item["status"] == "blocked_missing" for item in report["coverage"]))
        self.assertTrue(all(item["evidence_status"] == "not_assessed" for item in report["sources"][0]["native_domains"]))
        self.assertTrue(all(value is False for value in report["sources"][0]["native_readiness"].values()))
        self.assertFalse(report["composition"]["public_assessment_entrypoints_invoked"])
        composed_pins = {
            "request.json": "ee91631f935e47c2722877b3bdfe7467bc09ecea72c13449d78aa2d02de358ac",
            "request_chromatin_multiomic.json": "69ed6d5f8eb50e6d0641c3f4f6d567fcb983a98d7eace7597c4796166f26b162",
            "request_organismal_function.json": "418cc80b58e6a38a8cc6b5feec22b995b8eaae2d9e83e7d7c76f21c23c00c71c",
            "request_pigmentation_empirical.json": "e1c97974a2f0bcb19fa61215cd9dd84c83dd87cb85f0d0747f7eae655e677c07",
            "request_organismal_exposure.json": "e9a59ae2e652d5f524af3382d846182e8d46913c8f674699785d31bc4dc2c374",
            "request_immune_pathology.json": "2b70e8526d9b15d5d813d41d9b905ba2f958c50194e2ae79ff09898b26fb3072",
            "request_reproductive_developmental.json": "4abec5bb42d125b7a927d041a21189751d0e632d298301afd884e70f1446dd64",
        }
        self.assertEqual(len(composed_pins), 7)
        forbidden = (
            b"plant_regeneration_generational_empirical", b"plant_candidate_scopes",
            b"plant_selector_occurrences", b"plant_selector_gap_work", b"wgs_nondetection_not_stability",
        )
        for name, digest in composed_pins.items():
            output = encode_safety_evidence_ledger(compose_safety_evidence_ledger(EXAMPLE_DIR / name))
            self.assertEqual(hashlib.sha256(output).hexdigest(), digest, name)
            for vocabulary in forbidden:
                self.assertNotIn(vocabulary, output, name)
        self.assertEqual(len(request_raw), 2928)
        self.assertEqual(hashlib.sha256(request_raw).hexdigest(), "e4fda03e5a002f94a218e65831c76410d1798b161a7338f43c05f58cf2f88927")


class LongevityAgingLedgerChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.longevity_helpers = _load_test_vars("test_longevity_aging_empirical")
        complete_input = cls.longevity_helpers["measured_document"]("animal")
        complete_input["scope_id"] = SCOPE
        cls.complete_input = complete_input
        cls.complete_document = assess_longevity_aging_empirical_input(complete_input)
        cls.complete_raw = encode_longevity_aging_empirical(cls.complete_document)
        primary_input = cls.longevity_helpers["primary_animal_document"]()
        primary_input["scope_id"] = SCOPE
        cls.primary_input = primary_input
        cls.primary_document = assess_longevity_aging_empirical_input(primary_input)
        cls.primary_raw = encode_longevity_aging_empirical(cls.primary_document)
        cls.synthetic_input = longevity_module.load_longevity_aging_empirical_input(
            REPO_ROOT / "examples" / "longevity_aging_empirical_demo.json"
        )
        cls.synthetic_raw = (EXAMPLE_DIR / "longevity_aging_empirical.json").read_bytes()
        pigmentation_helpers = _load_test_vars("test_pigmentation_empirical")
        cls.mixed_legacy_raw = encode_pigmentation_evidence(
            assess_pigmentation_evidence_input({**pigmentation_helpers["measured_document"](), "scope_id": SCOPE})
        )
        cls.input_by_domain = {}
        cls.documents_by_domain = {}
        cls.raw_by_domain = {}
        aggregate_input = cls.domain_input(longevity_module.D1)
        aggregate_input["source_aggregates"] = [{
            "aggregate_id": "TEST-source-aggregate-not-unit-complete",
            "arm_id": "treated-challenge", "stratum_id": "TEST-animal-stratum",
            "kind": "TEST-ONLY source median inventory, never a full survival distribution",
            "native_value": Decimal("9.5"), "native_unit": "TEST-native-months",
            "provenance": cls.longevity_helpers["provenance"](),
            "description": "TEST-ONLY source aggregate; complete unit/risk records remain separately required.",
        }]
        cls.aggregate_input = aggregate_input
        cls.aggregate_document = assess_longevity_aging_empirical_input(aggregate_input)
        cls.aggregate_raw = encode_longevity_aging_empirical(cls.aggregate_document)

    @classmethod
    def domain_input(cls, domain):
        if domain == longevity_module.D5:
            return copy.deepcopy(cls.complete_input)
        if domain in cls.input_by_domain:
            return copy.deepcopy(cls.input_by_domain[domain])
        document = copy.deepcopy(cls.primary_input)
        document["requirements"] = [item for item in document["requirements"] if item["domain"] == domain]
        document["assays"] = [item for item in document["assays"] if item["domain"] == domain]
        assay_ids = {item["assay_id"] for item in document["assays"]}
        document["qc_records"] = [item for item in document["qc_records"] if item["assay_id"] in assay_ids]
        document["observations"] = [item for item in document["observations"] if item["domain"] == domain]
        document["pathology_records"] = [item for item in document["pathology_records"] if item["domain"] == domain]
        document["risk_intervals"] = [item for item in document["risk_intervals"] if item["domain"] == domain]
        for native_domain, ledger_key in longevity_module.DOMAIN_LEDGER_KEYS.items():
            if native_domain == domain:
                continue
            document["evidence_ledger"][ledger_key].update(
                status="not_assessed", treated_arm_ids=[], comparator_arm_ids=[], required_requirement_ids=[],
                requirements_prespecified=False, declared_common_completer_unit_ids=[],
            )
        cls.input_by_domain[domain] = copy.deepcopy(document)
        return document

    @classmethod
    def raw_for_domain(cls, domain):
        if domain not in cls.raw_by_domain:
            document = assess_longevity_aging_empirical_input(cls.domain_input(domain))
            cls.documents_by_domain[domain] = document
            cls.raw_by_domain[domain] = encode_longevity_aging_empirical(document)
        return cls.raw_by_domain[domain]

    def write_request(self, directory, report_specs, claims, *, ledger_id="test-longevity-ledger"):
        root = Path(directory)
        reports = []
        for source_id, raw, scope in report_specs:
            filename = f"{source_id}.json"
            (root / filename).write_bytes(raw)
            reports.append({
                "source_id": source_id, "path": filename, "bytes": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest(), "scope_id": scope,
            })
        path = root / "request.json"
        path.write_bytes(encoded({
            "schema_id": INPUT_SCHEMA_ID, "ledger_id": ledger_id, "reports": reports, "claims": claims,
        }))
        return path

    def eligible_observation(self, native_report, domain, **constraints):
        eligible_ids = {
            item["observation_id"] for item in native_report["observation_assessments"]
            if item["empirical_status"] == "measured_eligible"
        }
        for observation in native_report["observations"]:
            if observation["domain"] != domain or observation["observation_id"] not in eligible_ids:
                continue
            if "arm_id" in constraints:
                unit = next(item for item in native_report["independent_units"] if item["unit_id"] == observation["unit_id"])
                if unit["arm_id"] != constraints["arm_id"]:
                    continue
            if all(observation[key] == value for key, value in constraints.items() if key != "arm_id"):
                return observation
        raise AssertionError(f"no eligible observation for {domain} {constraints}")

    def unit_selectors(self, native_report, unit_id, *, include_challenge=False):
        unit = next(item for item in native_report["independent_units"] if item["unit_id"] == unit_id)
        result = {
            "unit_ids": [unit_id], "arm_ids": [unit["arm_id"]], "stratum_ids": [unit["stratum_id"]],
            "site_ids": [unit["site_id"]], "assignment_component_ids": [unit["assignment_component_id"]],
        }
        for kind, field in (
            ("cage_ids", "cage_id"), ("litter_ids", "litter_id"), ("husbandry_ids", "husbandry_id"),
            ("challenge_run_ids", "challenge_run_id"),
        ):
            if unit[field] is not None and (field != "challenge_run_id" or include_challenge):
                result[kind] = [unit[field]]
        if include_challenge and unit["challenge_id"] is not None:
            result["challenge_ids"] = [unit["challenge_id"]]
        return result

    def observation_requirement(self, native_report, observation):
        requirement = next(item for item in native_report["requirements"] if item["requirement_id"] == observation["requirement_id"])
        assay = next(item for item in native_report["assays"] if item["assay_id"] == observation["assay_id"])
        qc = [item for item in native_report["qc_records"] if item["assay_id"] == assay["assay_id"]]
        selected = {
            "domain": observation["domain"],
            **self.unit_selectors(native_report, observation["unit_id"], include_challenge=requirement["challenge_id"] is not None),
            "requirement_ids": [observation["requirement_id"]], "assay_ids": [observation["assay_id"]],
            "qc_ids": [item["qc_id"] for item in qc], "observation_ids": [observation["observation_id"]],
            "frailty_item_ids": [item["item_id"] for item in observation["frailty_item_results"]],
            "assay_batch_ids": list(observation["assay_batch_ids"]),
            "necropsy_batch_ids": list(observation["necropsy_batch_ids"]),
        }
        for field, kind in (
            ("mirrors_requirement_id", "mirrors_requirement_ids"),
            ("mirrors_assay_id", "mirrors_assay_ids"),
            ("mirrors_observation_id", "mirrors_observation_ids"),
        ):
            source = requirement if field == "mirrors_requirement_id" else assay if field == "mirrors_assay_id" else observation
            if source[field] is not None:
                selected[kind] = [source[field]]
        mirrored_qc = [item["mirrors_qc_id"] for item in qc if item["mirrors_qc_id"] is not None]
        if mirrored_qc:
            selected["mirrors_qc_ids"] = mirrored_qc
        return {key: value for key, value in selected.items() if value}

    def pathology_requirement(self, native_report, pathology):
        assay_ids = {pathology["assay_id"], *(item["assay_id"] for item in pathology["disease_findings"])}
        assays = [item for item in native_report["assays"] if item["assay_id"] in assay_ids]
        qc = [item for item in native_report["qc_records"] if item["assay_id"] in assay_ids]
        selected = {
            "domain": pathology["domain"],
            **self.unit_selectors(native_report, pathology["unit_id"], include_challenge=pathology["challenge_id"] is not None),
            "pathology_ids": [pathology["pathology_id"]], "cause_pathology_ids": [pathology["pathology_id"]],
            "organ_ids": [item["organ_id"] for item in pathology["organs"]],
            "disease_ids": [item["disease_id"] for item in pathology["disease_findings"]],
            "assay_ids": sorted(assay_ids), "qc_ids": [item["qc_id"] for item in qc],
            "necropsy_batch_ids": list(pathology["necropsy_batch_ids"]),
        }
        if pathology["mirrors_pathology_id"] is not None:
            selected["mirrors_pathology_ids"] = [pathology["mirrors_pathology_id"]]
        mirrored_assays = [item["mirrors_assay_id"] for item in assays if item["mirrors_assay_id"] is not None]
        if mirrored_assays:
            selected["mirrors_assay_ids"] = mirrored_assays
        mirrored_qc = [item["mirrors_qc_id"] for item in qc if item["mirrors_qc_id"] is not None]
        if mirrored_qc:
            selected["mirrors_qc_ids"] = mirrored_qc
        return {key: value for key, value in selected.items() if value}

    def risk_requirement(self, native_report, risk):
        unit_ids = {
            unit_id
            for field in (
                "prior_risk_unit_ids", "new_entrant_unit_ids", "death_unit_ids", "censor_unit_ids",
                "destructive_sampling_unit_ids", "valid_exclusion_unit_ids", "loss_unit_ids",
                "unknown_unit_ids", "next_risk_unit_ids",
            )
            for unit_id in risk[field]
        }
        stratum = next(item for item in native_report["strata"] if item["stratum_id"] == risk["stratum_id"])
        selected = {
            "domain": risk["domain"], "risk_interval_ids": [risk["interval_id"]],
            "arm_ids": [risk["arm_id"]], "stratum_ids": [risk["stratum_id"]], "site_ids": [stratum["site_id"]],
            "unit_ids": sorted(unit_ids),
        }
        if risk["mirrors_interval_id"] is not None:
            selected["mirrors_interval_ids"] = [risk["mirrors_interval_id"]]
        return selected

    def exact_requirements(self, native_report):
        requirements = [
            self.observation_requirement(native_report, self.eligible_observation(native_report, domain))
            for domain in (longevity_module.D1, longevity_module.D2, longevity_module.D3, longevity_module.D5)
        ]
        pathology = next(item for item in native_report["pathology_records"] if item["domain"] == longevity_module.D4)
        requirements.insert(3, self.pathology_requirement(native_report, pathology))
        return sorted(requirements, key=lambda item: item["domain"])

    def canonical_selector_requirement(self, domain, kind, identifiers):
        return {
            "domain": domain, "scope_id": SCOPE, "region_ids": [], "locus_ids": [], "axis_ids": [],
            **{selector: [] for selector in ledger_module.LONGEVITY_SELECTOR_KINDS},
            kind: list(identifiers),
        }

    def coverage(self, source, requirement):
        work = {"selector_occurrences": 0, "selector_gap_work": 0}
        record, _ = ledger_module._coverage_for_requirement(
            research([requirement]), requirement, "requirement_0001", [source],
            {"selector_occurrences": 0, "selector_gap_work": 0},
            {"selector_occurrences": 0, "selector_gap_work": 0},
            {"selector_occurrences": 0, "selector_gap_work": 0}, work,
        )
        return record, work

    def selector_probes(self):
        native = self.complete_document
        observation = self.eligible_observation(native, longevity_module.D2)
        unit = next(item for item in native["independent_units"] if item["unit_id"] == observation["unit_id"])
        result = {}
        for kind, field in (
            ("unit_ids", "unit_id"), ("arm_ids", "arm_id"), ("stratum_ids", "stratum_id"),
            ("site_ids", "site_id"), ("assignment_component_ids", "assignment_component_id"),
            ("cage_ids", "cage_id"), ("litter_ids", "litter_id"), ("husbandry_ids", "husbandry_id"),
        ):
            result[kind] = (longevity_module.D2, unit[field], "satisfied_measured_complete")
        risk = next(item for item in native["risk_intervals"] if item["domain"] == longevity_module.D1)
        result["risk_interval_ids"] = (longevity_module.D1, risk["interval_id"], "satisfied_measured_complete")
        result["source_aggregate_ids"] = (
            longevity_module.D1, "TEST-source-aggregate-not-unit-complete", "blocked_insufficient",
        )
        result["terminal_disposition_unit_ids"] = (longevity_module.D1, unit["unit_id"], "satisfied_measured_complete")
        for kind, field in (
            ("requirement_ids", "requirement_id"), ("assay_ids", "assay_id"), ("observation_ids", "observation_id"),
        ):
            result[kind] = (longevity_module.D2, observation[field], "satisfied_measured_complete")
        result["qc_ids"] = (
            longevity_module.D2,
            next(item["qc_id"] for item in native["qc_records"] if item["assay_id"] == observation["assay_id"]),
            "satisfied_measured_complete",
        )
        challenge_observation = self.eligible_observation(native, longevity_module.D3)
        challenge_unit = next(item for item in native["independent_units"] if item["unit_id"] == challenge_observation["unit_id"])
        result["challenge_ids"] = (longevity_module.D3, challenge_unit["challenge_id"], "satisfied_measured_complete")
        result["challenge_run_ids"] = (longevity_module.D3, challenge_unit["challenge_run_id"], "satisfied_measured_complete")
        pathology = next(item for item in native["pathology_records"] if item["domain"] == longevity_module.D4)
        result["pathology_ids"] = (longevity_module.D4, pathology["pathology_id"], "satisfied_measured_complete")
        result["cause_pathology_ids"] = (longevity_module.D4, pathology["pathology_id"], "satisfied_measured_complete")
        result["organ_ids"] = (longevity_module.D4, pathology["organs"][0]["organ_id"], "satisfied_measured_complete")
        result["disease_ids"] = (longevity_module.D4, pathology["disease_findings"][0]["disease_id"], "satisfied_measured_complete")
        frailty = self.eligible_observation(native, longevity_module.D2, requirement_id=next(
            item["requirement_id"] for item in native["requirements"]
            if item["domain"] == longevity_module.D2 and item["role"] == "native_frailty"
        ))
        result["frailty_item_ids"] = (longevity_module.D2, frailty["frailty_item_results"][0]["item_id"], "satisfied_measured_complete")
        result["assay_batch_ids"] = (longevity_module.D2, observation["assay_batch_ids"][0], "satisfied_measured_complete")
        result["necropsy_batch_ids"] = (longevity_module.D4, pathology["necropsy_batch_ids"][0], "satisfied_measured_complete")
        mirror = self.eligible_observation(native, longevity_module.D5)
        mirror_requirement = next(item for item in native["requirements"] if item["requirement_id"] == mirror["requirement_id"])
        mirror_assay = next(item for item in native["assays"] if item["assay_id"] == mirror["assay_id"])
        result["mirrors_requirement_ids"] = (longevity_module.D5, mirror_requirement["mirrors_requirement_id"], "satisfied_measured_complete")
        result["mirrors_assay_ids"] = (longevity_module.D5, mirror_assay["mirrors_assay_id"], "satisfied_measured_complete")
        result["mirrors_qc_ids"] = (
            longevity_module.D5,
            next(item["mirrors_qc_id"] for item in native["qc_records"] if item["assay_id"] == mirror["assay_id"] and item["mirrors_qc_id"] is not None),
            "satisfied_measured_complete",
        )
        result["mirrors_observation_ids"] = (longevity_module.D5, mirror["mirrors_observation_id"], "satisfied_measured_complete")
        mirror_pathology = next(item for item in native["pathology_records"] if item["domain"] == longevity_module.D5)
        result["mirrors_pathology_ids"] = (longevity_module.D5, mirror_pathology["mirrors_pathology_id"], "satisfied_measured_complete")
        mirror_risk = next(item for item in native["risk_intervals"] if item["domain"] == longevity_module.D5)
        result["mirrors_interval_ids"] = (longevity_module.D5, mirror_risk["mirrors_interval_id"], "satisfied_measured_complete")
        self.assertEqual(set(result), set(ledger_module.LONGEVITY_SELECTOR_KINDS))
        return result

    def test_longevity_all_five_positive_domains_private_once_and_native_snapshots(self):
        requirements = self.exact_requirements(self.complete_document)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory, [("longevity-complete", self.complete_raw, SCOPE)],
                [research(requirements), biological([{"domain": domain} for domain in LONGEVITY_DOMAINS])],
            )
            with (
                mock.patch.object(
                    ledger_module, "_validate_longevity_aging_empirical_report",
                    wraps=ledger_module._validate_longevity_aging_empirical_report,
                ) as private_validator,
                mock.patch("baseevidence.longevity_aging_empirical._build_report", wraps=longevity_module._build_report) as private_builder,
                mock.patch("baseevidence.longevity_aging_empirical.assess_longevity_aging_empirical_input") as assessor,
                mock.patch("baseevidence.clonal_dynamics.simulate_clonal_dynamics_input") as simulator,
                mock.patch("baseevidence.epigenetic_calibration.calibrate_epigenetic_dynamics_input") as calibrator,
            ):
                report = compose_safety_evidence_ledger(request)
            private_validator.assert_called_once()
            private_builder.assert_not_called()
            for function in (assessor, simulator, calibrator):
                function.assert_not_called()
            source = report["sources"][0]
            self.assertEqual(source["schema_id"], longevity_module.SCHEMA_ID)
            self.assertEqual(source["analysis_kind"], longevity_module.ANALYSIS_KIND)
            self.assertEqual(source["parameterization_status"], "measured_complete_for_research_evidence")
            self.assertFalse(source["scope_authenticated"])
            for adapted, native in (
                ("native_scope", "scope"), ("native_research_scope", "research_scope"),
                ("native_intervention", "intervention"), ("native_resource_usage", "resource_usage"),
                ("native_research_completeness", "research_completeness"), ("native_input_summary", "input_summary"),
                ("native_nonclaims", "nonclaims"), ("native_inference_boundaries", "inference_boundaries"),
                ("native_allocation_conservation", "allocation_conservation"), ("native_strata", "strata"),
                ("native_arms", "arms"), ("native_assignment_components", "assignment_components"),
                ("native_independent_units", "independent_units"), ("native_terminal_dispositions", "terminal_dispositions"),
                ("native_risk_intervals", "risk_intervals"), ("native_source_aggregates", "source_aggregates"),
                ("native_challenges", "challenges"), ("native_pathology_protocol", "pathology_protocol"),
                ("native_pathology_records", "pathology_records"), ("native_withdrawal_design", "withdrawal_design"),
                ("native_requirements", "requirements"), ("native_assays", "assays"),
                ("native_qc_records", "qc_records"), ("native_observations", "observations"),
                ("native_observation_assessments", "observation_assessments"), ("native_qc_assessments", "qc_assessments"),
            ):
                self.assertEqual(source[adapted], self.complete_document[native], adapted)
            self.assertTrue(all(value is False for value in source["native_readiness"].values()))
            self.assertEqual(set(source["native_identifier_inventory"]), set(ledger_module.LONGEVITY_SELECTOR_KINDS))
            domains = {item["domain"]: item for item in source["native_domains"]}
            self.assertEqual(set(domains), set(LONGEVITY_DOMAINS))
            for domain in LONGEVITY_DOMAINS:
                record = domains[domain]
                self.assertEqual(set(record["identifier_inventory"]), {"region_ids", "locus_ids", "axis_ids", *ledger_module.LONGEVITY_SELECTOR_KINDS})
                snapshot = record["native_evidence_snapshot"]
                self.assertEqual(snapshot["summary"], self.complete_document["domain_summaries"][domain])
                self.assertEqual(snapshot["native_evidence_ledger"], self.complete_document["evidence_ledger"][longevity_module.DOMAIN_LEDGER_KEYS[domain]])
            research_coverage = [item for item in report["coverage"] if item["claim_id"] == "research-claim"]
            self.assertEqual(len(research_coverage), 5)
            self.assertTrue(all(item["status"] == "satisfied_measured_complete" for item in research_coverage))
            self.assertTrue(all(item["joint_occurrence_gap_ids"] == [] for item in research_coverage))
            claims = {item["claim_kind"]: item for item in report["claims"]}
            self.assertEqual(claims["research_evidence_completeness"]["status"], "eligible_for_scoped_human_review")
            self.assertTrue(claims["research_evidence_completeness"]["claim_supported"])
            self.assertEqual(claims["biological_or_clinical"]["status"], "blocked_biological_or_clinical_nonclaim")
            self.assertFalse(claims["biological_or_clinical"]["claim_supported"])
            self.assertFalse(report["composition"]["public_assessment_entrypoints_invoked"])
            self.assertFalse(report["composition"]["simulation_models_rerun"])
            self.assertFalse(report["composition"]["calibration_rerun"])
            self.assertTrue(report["composition"]["empirical_assessments_recomputed_for_native_validation"])
            self.assertTrue(set(longevity_module.NONCLAIMS) <= set(report["readiness"]["nonclaim_codes"]))

    def test_longevity_every_selector_positive_unknown_duplicate_cap_and_wrong_domain(self):
        probes = self.selector_probes()
        for domain in LONGEVITY_DOMAINS:
            raw = self.aggregate_raw if domain == longevity_module.D1 else self.raw_for_domain(domain)
            with tempfile.TemporaryDirectory() as directory:
                request = self.write_request(directory, [("longevity-selectors", raw, SCOPE)], [research([{"domain": domain}])])
                source = compose_safety_evidence_ledger(request)["sources"][0]
            for kind, (native_domain, identifier, expected) in probes.items():
                if native_domain != domain:
                    continue
                with self.subTest(positive=kind):
                    requirement = self.canonical_selector_requirement(domain, kind, [identifier])
                    coverage, work = self.coverage(source, requirement)
                    self.assertEqual(coverage["status"], expected, kind)
                    self.assertEqual(coverage[f"missing_{kind}"], [])
                    self.assertGreater(work["selector_occurrences"], 0)
                    self.assertGreater(work["selector_gap_work"], 0)
                    if expected == "satisfied_measured_complete":
                        self.assertEqual(coverage["joint_occurrence_gap_ids"], [])
                    else:
                        self.assertIn("longevity_source_aggregate_not_unit_complete", coverage["blocking_codes"])
            if domain == longevity_module.D2:
                for kind in ledger_module.LONGEVITY_SELECTOR_KINDS:
                    with self.subTest(unknown=kind):
                        unknown = f"unknown-{kind}"
                        requirement = self.canonical_selector_requirement(domain, kind, [unknown])
                        coverage, _ = self.coverage(source, requirement)
                        self.assertEqual(coverage[f"missing_{kind}"], [unknown])
                        self.assertIn("requested_identifier_gap", coverage["blocking_codes"])
                        self.assertEqual(coverage["gap_accounting"]["requested_identifier_gap_count"], 1)
        with tempfile.TemporaryDirectory() as directory:
            for kind in ledger_module.LONGEVITY_SELECTOR_KINDS:
                with self.subTest(wrong_domain=kind):
                    request = self.write_request(
                        directory, [("longevity-wrong", self.synthetic_raw, SCOPE)],
                        [research([{"domain": ALL_DOMAINS[0], kind: ["invalid"]}])],
                    )
                    with self.assertRaises(ValueError):
                        compose_safety_evidence_ledger(request)
                with self.subTest(duplicate=kind):
                    request = self.write_request(
                        directory, [("longevity-duplicate", self.synthetic_raw, SCOPE)],
                        [research([{"domain": longevity_module.D2, kind: ["duplicate", "duplicate"]}])],
                    )
                    with self.assertRaisesRegex(ValueError, "exact unique IDs"):
                        compose_safety_evidence_ledger(request)
                with self.subTest(cap=kind):
                    request = self.write_request(
                        directory, [("longevity-cap", self.synthetic_raw, SCOPE)],
                        [research([{"domain": longevity_module.D2, kind: ["one", "two"]}])],
                    )
                    with mock.patch.object(ledger_module, "MAX_IDS_PER_KIND", 1), self.assertRaisesRegex(ValueError, "exceeds 1 entries"):
                        compose_safety_evidence_ledger(request)

    def _minimal_occurrence_source(self):
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory, [("longevity-synthetic", self.synthetic_raw, self.synthetic_input["scope_id"])],
                [research([{"domain": longevity_module.D1}], scope=self.synthetic_input["scope_id"])],
            )
            source = copy.deepcopy(compose_safety_evidence_ledger(request)["sources"][0])
        source["scope_id"] = SCOPE
        domain = next(item for item in source["native_domains"] if item["domain"] == longevity_module.D1)
        domain.update(
            evidence_status="measured_complete_for_research_evidence",
            native_statuses=["measured_complete_for_research_evidence"],
            native_selector_occurrence_count=2, native_selector_status_count=60,
        )
        domain["native_gate"]["gate_passed"] = True
        domain["native_gate"]["evidence_status"] = "measured_complete_for_research_evidence"
        source["native_domains"] = [domain]
        domain["native_identifier_statuses"] = []
        for prefix, occurrence in (("A", "occurrence-A"), ("B", "occurrence-B")):
            for kind in ledger_module.LONGEVITY_SELECTOR_KINDS:
                identifier = f"{prefix}-{kind}"
                domain["identifier_inventory"][kind] = sorted({*domain["identifier_inventory"][kind], identifier})
                domain["native_identifier_statuses"].append({
                    "id_kind": kind[:-1], "id": identifier, "status": "measured_declared",
                    "record_kind": "measured", "json_pointer": f"/native/{occurrence}/{kind}",
                    "occurrence_origin": "native_observation_assessment", "native_occurrence_id": occurrence,
                    "native_empirical_status": "measured_declared", "coverage_eligible": True,
                    "coverage_status": "measured_complete", "coverage_ineligibility_codes": [],
                })
        return source

    def test_longevity_anti_distributed_conjunction_union_dedupe_and_reorder(self):
        source = self._minimal_occurrence_source()
        for kind in ledger_module.LONGEVITY_SELECTOR_KINDS:
            with self.subTest(split=kind):
                other = "unit_ids" if kind != "unit_ids" else "arm_ids"
                requirement = self.canonical_selector_requirement(longevity_module.D1, kind, [f"A-{kind}"])
                requirement[other] = [f"B-{other}"]
                coverage, _ = self.coverage(source, requirement)
                self.assertEqual(coverage["status"], "blocked_missing")
                self.assertIn("longevity_joint_occurrence_gap", coverage["blocking_codes"])
                self.assertTrue(coverage["joint_occurrence_gap_ids"])
        requirement = self.canonical_selector_requirement(longevity_module.D1, "unit_ids", ["A-unit_ids", "B-unit_ids"])
        requirement["arm_ids"] = ["A-arm_ids", "B-arm_ids"]
        first, _ = self.coverage(source, requirement)
        self.assertEqual(first["status"], "satisfied_measured_complete")
        self.assertEqual(len({item["native_occurrence_id"] for item in first["native_identifier_statuses"]}), 2)
        reordered = copy.deepcopy(source)
        reordered["native_domains"][0]["native_identifier_statuses"].reverse()
        second, _ = self.coverage(reordered, requirement)
        self.assertEqual(first, second)

    def test_longevity_shared_ids_cross_arm_scope_phase_survivor_comparator_no_join(self):
        treated = self.eligible_observation(self.complete_document, longevity_module.D2, arm_id="treated-challenge")
        comparator = self.eligible_observation(self.complete_document, longevity_module.D2, arm_id="comparator-challenge")
        treated_exact = self.observation_requirement(self.complete_document, treated)
        comparator_exact = self.observation_requirement(self.complete_document, comparator)
        primary = self.eligible_observation(self.complete_document, longevity_module.D2)
        withdrawal = self.eligible_observation(self.complete_document, longevity_module.D5)
        withdrawal_exact = self.observation_requirement(self.complete_document, withdrawal)
        attacks = []
        cross_arm = copy.deepcopy(treated_exact)
        cross_arm["unit_ids"] = comparator_exact["unit_ids"]
        attacks.append(("cross-arm", cross_arm))
        survivor = copy.deepcopy(withdrawal_exact)
        withdrawal_arm = next(
            item["arm_id"] for item in self.complete_document["independent_units"]
            if item["unit_id"] == withdrawal["unit_id"]
        )
        survivor["unit_ids"] = [next(
            item["unit_id"] for item in self.complete_document["independent_units"]
            if item["unit_id"] != withdrawal["unit_id"] and item["arm_id"] != withdrawal_arm
        )]
        attacks.append(("survivor-comparator", survivor))
        phase = copy.deepcopy(withdrawal_exact)
        phase["observation_ids"] = [primary["observation_id"]]
        attacks.append(("primary-post-withdrawal-substitution", phase))
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory, [("longevity-no-stitch", self.complete_raw, SCOPE)],
                [research([requirement], claim_id=label) for label, requirement in attacks],
            )
            report = compose_safety_evidence_ledger(request)
        attack_by_claim = {item["claim_id"]: item for item in report["coverage"]}
        for label, _ in attacks:
            coverage = attack_by_claim[label]
            with self.subTest(case=label):
                self.assertEqual(coverage["status"], "blocked_missing")
                self.assertIn("longevity_joint_occurrence_gap", coverage["blocking_codes"])
                self.assertTrue(coverage["joint_occurrence_gap_ids"])
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory, [("longevity-scope", self.raw_for_domain(longevity_module.D2), "other-scope")],
                [research([{"domain": longevity_module.D2}], scope="other-scope")],
            )
            with self.assertRaisesRegex(ValueError, "scope_id does not match"):
                compose_safety_evidence_ledger(request)

    def test_longevity_qc_only_failed_unobserved_and_bounded_gap_backfills(self):
        document = self.domain_input(longevity_module.D2)
        template_assay = document["assays"][0]
        qc_only_assay = copy.deepcopy(template_assay)
        qc_only_assay["assay_id"] = "TEST-longevity-qc-only-assay"
        document["assays"].append(qc_only_assay)
        qc_only_id = None
        for qc in list(document["qc_records"]):
            if qc["assay_id"] != template_assay["assay_id"]:
                continue
            addition = copy.deepcopy(qc)
            addition.update(qc_id=qc["qc_id"] + "-qc-only", assay_id=qc_only_assay["assay_id"], mirrors_qc_id=None)
            qc_only_id = addition["qc_id"]
            document["qc_records"].append(addition)
        native_report = assess_longevity_aging_empirical_input(document)
        raw = encode_longevity_aging_empirical(native_report)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory, [("longevity-qc-only", raw, SCOPE)],
                [research([
                    {"domain": longevity_module.D2, "assay_ids": [qc_only_assay["assay_id"]]},
                    {"domain": longevity_module.D2, "qc_ids": [qc_only_id]},
                ])],
            )
            report = compose_safety_evidence_ledger(request)
            for coverage in report["coverage"]:
                self.assertEqual(coverage["status"], "blocked_missing")
                self.assertEqual(coverage["coverage_status"], "not_assessed")
                self.assertTrue(any(item["status"] == "not_assessed" for item in coverage["native_identifier_statuses"]))
        document = self.domain_input(longevity_module.D2)
        observation = document["observations"][0]
        next(item for item in document["qc_records"] if item["assay_id"] == observation["assay_id"])["status"] = "failed"
        native_report = assess_longevity_aging_empirical_input(document)
        failed_observation = next(item for item in native_report["observations"] if item["observation_id"] == observation["observation_id"])
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory, [("longevity-qc-failed", encode_longevity_aging_empirical(native_report), SCOPE)],
                [research([self.observation_requirement(native_report, failed_observation)])],
            )
            coverage = compose_safety_evidence_ledger(request)["coverage"][0]
            self.assertEqual(coverage["status"], "blocked_insufficient")
            self.assertIn("longevity_occurrence_not_measured", coverage["blocking_codes"])
        document = self.domain_input(longevity_module.D2)
        requirement_id = document["observations"][0]["requirement_id"]
        document["observations"] = [item for item in document["observations"] if item["requirement_id"] != requirement_id]
        with mock.patch.object(longevity_module, "MAX_GAPS_RETAINED", 0):
            native_report = assess_longevity_aging_empirical_input(document)
            raw = encode_longevity_aging_empirical(native_report)
        self.assertGreater(native_report["domain_summaries"][longevity_module.D2]["gap_count"], 0)
        self.assertTrue(native_report["domain_summaries"][longevity_module.D2]["gaps_truncated"])
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory, [("longevity-unobserved", raw, SCOPE)],
                [research([{"domain": longevity_module.D2, "requirement_ids": [requirement_id]}])],
            )
            with mock.patch.object(longevity_module, "MAX_GAPS_RETAINED", 0):
                report = compose_safety_evidence_ledger(request)
            coverage = report["coverage"][0]
            self.assertIn("longevity_requirement_id_not_observed", coverage["blocking_codes"])
            snapshot = next(
                item for item in report["sources"][0]["native_domains"] if item["domain"] == longevity_module.D2
            )["native_evidence_snapshot"]
            self.assertTrue(snapshot["summary"]["gaps_truncated"])
            self.assertGreater(snapshot["summary"]["gap_count"], len(snapshot["summary"]["gaps"]))
            unknown_requirement = self.canonical_selector_requirement(
                longevity_module.D2, "requirement_ids", ["missing-one", "missing-two"],
            )
            gap_coverage, _ = self.coverage(report["sources"][0], unknown_requirement)
            self.assertEqual(gap_coverage["gap_accounting"], {
                "requested_identifier_gap_count": 2, "retained_requested_identifier_gap_count": 2,
                "joint_occurrence_gap_count": 2, "retained_joint_occurrence_gap_count": 2,
                "gaps_truncated": False,
            })

    def test_longevity_negative_zero_bounds_unknown_insufficient_and_na_states(self):
        cases = {
            "negative": ("measured_negative_declared", "satisfied_measured_complete"),
            "observed_zero": ("measured_observed_zero_declared", "satisfied_measured_complete"),
            "below_lod": ("measured_bound_declared", "satisfied_measured_complete"),
            "not_assessed": ("not_assessed", "blocked_missing"),
            "unknown": ("unknown", "blocked_unevaluable"),
            "insufficient": ("insufficient", "blocked_insufficient"),
        }
        for case, (expected_native, expected_coverage) in cases.items():
            with self.subTest(case=case), tempfile.TemporaryDirectory() as directory:
                document = self.domain_input(longevity_module.D2)
                target = next(item for item in document["observations"] if item["assay_id"] in {
                    assay["assay_id"] for assay in document["assays"] if assay["quantitative"]
                } and not item["frailty_item_results"])
                if case == "observed_zero":
                    target.update(detection_status="observed_zero", native_value=Decimal(0), lod=None, loq=None)
                elif case == "below_lod":
                    target.update(detection_status="below_lod", native_value=None, lod=Decimal("0.05"), loq=None)
                elif case in ("not_assessed", "unknown"):
                    target.update(
                        status=case, status_reason=f"TEST-ONLY {case} native observation", detection_status="not_applicable",
                        native_value=None, lod=None, loq=None,
                    )
                elif case == "insufficient":
                    target["direct_measurement"] = False
                native_report = assess_longevity_aging_empirical_input(document)
                observation = next(item for item in native_report["observations"] if item["observation_id"] == target["observation_id"])
                raw = encode_longevity_aging_empirical(native_report)
                request = self.write_request(
                    directory, [("longevity-states", raw, SCOPE)],
                    [research([self.observation_requirement(native_report, observation)])],
                )
                coverage = compose_safety_evidence_ledger(request)["coverage"][0]
                retained = next(item for item in coverage["native_identifier_statuses"] if item["id_kind"] == "unit_id")
                self.assertEqual(retained["status"], expected_native)
                self.assertEqual(retained["native_occurrence_context"]["native_observation"]["native_value"], observation["native_value"])
                self.assertEqual(coverage["status"], expected_coverage)
        document = self.domain_input(longevity_module.D4)
        pathology = document["pathology_records"][0]
        pathology["organs"][0]["finding_class"] = "worse_or_increased_pathology"
        native_report = assess_longevity_aging_empirical_input(document)
        pathology = next(item for item in native_report["pathology_records"] if item["pathology_id"] == pathology["pathology_id"])
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory, [("longevity-harm", encode_longevity_aging_empirical(native_report), SCOPE)],
                [research([self.pathology_requirement(native_report, pathology)])],
            )
            coverage = compose_safety_evidence_ledger(request)["coverage"][0]
            self.assertEqual(coverage["status"], "satisfied_measured_complete")
            retained = next(item for item in coverage["native_identifier_statuses"] if item["id_kind"] == "unit_id")
            self.assertEqual(retained["native_occurrence_context"]["native_pathology_record"]["organs"][0]["finding_class"], "worse_or_increased_pathology")

    def test_longevity_duplicate_identical_and_contradictory_sources(self):
        small_raw = self.raw_for_domain(longevity_module.D2)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory, [("longevity-a", small_raw, SCOPE), ("longevity-b", small_raw, SCOPE)],
                [research([{"domain": longevity_module.D2}])],
            )
            report = compose_safety_evidence_ledger(request)
            self.assertEqual(report["coverage"][0]["status"], "blocked_ambiguous")
            self.assertEqual(report["conflicts"][0]["kind"], "ambiguous_duplicate_source_coverage")
        conflicting_input = self.domain_input(longevity_module.D2)
        conflicting_input["evidence_ledger"][longevity_module.DOMAIN_LEDGER_KEYS[longevity_module.D2]]["status"] = "insufficient"
        conflicting_raw = encode_longevity_aging_empirical(assess_longevity_aging_empirical_input(conflicting_input))
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory, [("longevity-complete", small_raw, SCOPE), ("longevity-conflict", conflicting_raw, SCOPE)],
                [research([{"domain": longevity_module.D2}])],
            )
            report = compose_safety_evidence_ledger(request)
            self.assertEqual(report["coverage"][0]["status"], "blocked_contradictory")
            self.assertEqual(report["conflicts"][0]["kind"], "unresolved_evidence_status_conflict")

    def test_longevity_every_forged_native_mirror_is_rebuilt_privately(self):
        domain = longevity_module.D2
        native_document = assess_longevity_aging_empirical_input(self.domain_input(domain))
        mutations = (
            ("ledger", lambda doc: doc["evidence_ledger"][longevity_module.DOMAIN_LEDGER_KEYS[domain]].update(status="not_assessed")),
            ("summary", lambda doc: doc["domain_summaries"][domain]["requirement_time_accounting"].clear()),
            ("cohort", lambda doc: doc["domain_summaries"][domain]["cohort_accounting"].clear()),
            ("completer", lambda doc: doc["domain_summaries"][domain]["common_completer_map"].clear()),
            ("allocation", lambda doc: doc["allocation_conservation"].clear()),
            ("qc", lambda doc: doc["qc_assessments"][0].update(declared_status="failed")),
            ("assessment", lambda doc: doc["observation_assessments"][0].update(actual_time=Decimal(999))),
            ("gate", lambda doc: doc["evidence_gates"][domain].update(gate_passed_for_research_evidence=False)),
            ("readiness", lambda doc: doc["readiness"].update(clinical_ready=True)),
            ("inference", lambda doc: doc["inference_boundaries"].update(unknown_or_null_treated_as_zero_absence_or_survival=True)),
            ("claim", lambda doc: next(iter(doc["biological_and_clinical_claim_gates"].values())).update(claim_supported=True)),
            ("completeness", lambda doc: doc["research_completeness"].update(maximum_positive_claim="eligible_for_scoped_human_review")),
            ("input-summary", lambda doc: doc["input_summary"].update(observations_count=0)),
            ("resource", lambda doc: doc["resource_usage"]["observations"].update(used=0)),
            ("candidate", lambda doc: doc["resource_usage"]["candidate_scopes"].update(used=0)),
            ("scope", lambda doc: doc["scope"].update(cross_species_progeroid_xenograft_animal_human_or_age_conversion_performed=True)),
            ("schedule", lambda doc: doc["requirements"][0].update(schedule=[{"time": Decimal(999), "phase": "baseline"}])),
            ("native-value", lambda doc: doc["observations"][0].update(native_value="FORGED")),
            ("nonclaims", lambda doc: doc["nonclaims"].clear()),
            ("limitations", lambda doc: doc.update(method_limitations=[])),
        )
        for label, mutation in mutations:
            with self.subTest(forgery=label), tempfile.TemporaryDirectory() as directory:
                document = copy.deepcopy(native_document)
                mutation(document)
                raw = longevity_module._canonical_json(document) + b"\n"
                request = self.write_request(directory, [("longevity-forged", raw, SCOPE)], [research([{"domain": domain}])])
                with self.assertRaises(ValueError):
                    compose_safety_evidence_ledger(request)

    def test_longevity_exact_scope_pin_identity_whitespace_and_decimal_parser(self):
        small_raw = self.raw_for_domain(longevity_module.D2)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(directory, [("longevity-bytes", small_raw, SCOPE)], [research([{"domain": longevity_module.D2}])])
            document = json.loads(request.read_text())
            document["reports"][0]["bytes"] -= 1
            request.write_bytes(encoded(document))
            with self.assertRaisesRegex(ValueError, "byte count mismatch"):
                compose_safety_evidence_ledger(request)
            document = json.loads(request.read_text())
            document["reports"][0]["bytes"] = len(small_raw)
            document["reports"][0]["sha256"] = "0" * 64
            request.write_bytes(encoded(document))
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                compose_safety_evidence_ledger(request)
            whitespace = small_raw + b"\n"
            request = self.write_request(directory, [("longevity-whitespace", whitespace, SCOPE)], [research([{"domain": longevity_module.D2}])])
            document = json.loads(request.read_text())
            document["reports"][0]["sha256"] = hashlib.sha256(small_raw).hexdigest()
            request.write_bytes(encoded(document))
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                compose_safety_evidence_ledger(request)
        native_document = assess_longevity_aging_empirical_input(self.domain_input(longevity_module.D2))
        for field, value in (
            ("analysis_kind", "forged-analysis"), ("research_only", False),
            ("scope_provenance", "authenticated"), ("scope_authenticated", True),
            ("biological_validation_status", "established"),
        ):
            with self.subTest(identity=field), tempfile.TemporaryDirectory() as directory:
                document = copy.deepcopy(native_document)
                document[field] = value
                raw = longevity_module._canonical_json(document) + b"\n"
                request = self.write_request(directory, [("longevity-identity", raw, SCOPE)], [research([{"domain": longevity_module.D2}])])
                with self.assertRaisesRegex(ValueError, "inconsistent longevity/aging"):
                    compose_safety_evidence_ledger(request)
        with tempfile.TemporaryDirectory() as directory:
            document = copy.deepcopy(native_document)
            document["schema_id"] = "baseevidence-longevity-aging-empirical/99"
            request = self.write_request(
                directory, [("longevity-schema", longevity_module._canonical_json(document) + b"\n", SCOPE)],
                [research([{"domain": longevity_module.D2}])],
            )
            with self.assertRaisesRegex(ValueError, "unsupported report schema"):
                compose_safety_evidence_ledger(request)
        with self.assertRaises(ValueError):
            ledger_module._parse_report_json(
                b'{"schema_id":"baseevidence-longevity-aging-empirical/1","value":1e9999}',
                "longevity exponent probe",
            )

    def test_longevity_exact_decimal_and_mixed_legacy_compositions(self):
        document = self.domain_input(longevity_module.D2)
        exact_time = Decimal("5.0000000000000000000000000001")
        exact_value = Decimal("1.2500000000000000000000000001")
        exact_loq = Decimal("0.0500000000000000000000000001")
        observation = next(item for item in document["observations"] if isinstance(item["native_value"], Decimal) and not item["frailty_item_results"])
        requirement = next(item for item in document["requirements"] if item["requirement_id"] == observation["requirement_id"])
        original_time = next(entry["time"] for entry in requirement["schedule"] if entry["time"] > 0)
        for entry in requirement["schedule"]:
            if entry["time"] == original_time:
                entry["time"] = exact_time
        for item in document["observations"]:
            if item["requirement_id"] == requirement["requirement_id"] and item["scheduled_time"] == original_time:
                item.update(scheduled_time=exact_time, actual_time=exact_time)
        observation.update(native_value=exact_value, loq=exact_loq)
        native_report = assess_longevity_aging_empirical_input(document)
        raw = encode_longevity_aging_empirical(native_report)
        observation = next(item for item in native_report["observations"] if item["observation_id"] == observation["observation_id"])
        occurrence = self.observation_requirement(native_report, observation)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(directory, [("longevity-exact", raw, SCOPE)], [research([occurrence])])
            report = compose_safety_evidence_ledger(request)
            retained = next(item for item in report["sources"][0]["native_observations"] if item["observation_id"] == observation["observation_id"])
            self.assertEqual(retained["native_value"], exact_value)
            self.assertEqual(retained["loq"], exact_loq)
            output = encode_safety_evidence_ledger(report)
            for exact in (exact_time, exact_value, exact_loq):
                self.assertIn(longevity_module._canonical_number(exact).encode(), output)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory, [("longevity-exact", raw, SCOPE), ("legacy-pigmentation", self.mixed_legacy_raw, SCOPE)],
                [research([occurrence, {"domain": PIGMENTATION_EMPIRICAL_DOMAINS[0]}])],
            )
            mixed = encode_safety_evidence_ledger(compose_safety_evidence_ledger(request))
            self.assertIn(longevity_module._canonical_number(exact_value).encode(), mixed)
            self.assertIn(b"-0.30000000000000004", mixed)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory, [("legacy-pigmentation", self.mixed_legacy_raw, SCOPE)],
                [research([{"domain": PIGMENTATION_EMPIRICAL_DOMAINS[0]}])],
            )
            legacy_report = compose_safety_evidence_ledger(request)
            legacy_output = encode_safety_evidence_ledger(legacy_report)
            self.assertEqual(legacy_output, encoded(legacy_report))
            for vocabulary in (
                b"longevity_aging_empirical", b"longevity_candidate_scopes", b"longevity_selector_occurrences",
                b"accounting_not_survival_or_frailty_model", b"negative_outcomes_retained",
            ):
                self.assertNotIn(vocabulary, legacy_output)

    def test_longevity_recursive_reorder_resource_precharge_bare_scans_and_output_cap(self):
        small_input = self.domain_input(longevity_module.D2)
        reordered = self.longevity_helpers["reverse_arrays"](small_input)
        small_raw = self.raw_for_domain(longevity_module.D2)
        self.assertEqual(encode_longevity_aging_empirical(assess_longevity_aging_empirical_input(reordered)), small_raw)
        small_document = assess_longevity_aging_empirical_input(small_input)
        observation = self.eligible_observation(small_document, longevity_module.D2)
        occurrence = self.observation_requirement(small_document, observation)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(directory, [("longevity-resource", small_raw, SCOPE)], [research([occurrence])])
            report = compose_safety_evidence_ledger(request)
            occurrence_used = report["resource_usage"]["longevity_selector_occurrences"]["used"]
            gap_used = report["resource_usage"]["longevity_selector_gap_work"]["used"]
            self.assertGreater(occurrence_used, 0)
            self.assertGreater(gap_used, 0)
            for constant in ("MAX_LONGEVITY_SELECTOR_OCCURRENCES", "MAX_LONGEVITY_SELECTOR_GAP_WORK", "MAX_LONGEVITY_CANDIDATE_SCOPES"):
                with self.subTest(cap=constant), mock.patch.object(ledger_module, constant, 0), mock.patch.object(
                    ledger_module, "_id_gap_strings", side_effect=AssertionError("ID scan reached before budget charge")
                ), self.assertRaises(ValueError):
                    compose_safety_evidence_ledger(request)
            for constant, used in (("MAX_LONGEVITY_SELECTOR_OCCURRENCES", occurrence_used), ("MAX_LONGEVITY_SELECTOR_GAP_WORK", gap_used)):
                with self.subTest(cap_minus_one=constant), mock.patch.object(ledger_module, constant, used - 1), self.assertRaises(ValueError):
                    compose_safety_evidence_ledger(request)
                with self.subTest(exact_cap=constant), mock.patch.object(ledger_module, constant, used):
                    compose_safety_evidence_ledger(request)
            double_request = self.write_request(
                directory, [("longevity-resource", small_raw, SCOPE)],
                [research([occurrence]), research([occurrence], claim_id="research-two")],
            )
            double_report = compose_safety_evidence_ledger(double_request)
            self.assertEqual(double_report["resource_usage"]["longevity_selector_occurrences"]["used"], 2 * occurrence_used)
            self.assertEqual(double_report["resource_usage"]["longevity_selector_gap_work"]["used"], 2 * gap_used)
            with mock.patch.object(ledger_module, "MAX_OUTPUT_BYTES", 24), self.assertRaisesRegex(ValueError, "serialized bytes"):
                encode_safety_evidence_ledger(report)
            bare_request = self.write_request(directory, [("longevity-bare", small_raw, SCOPE)], [research([{"domain": longevity_module.D2}])])
            bare_composed = compose_safety_evidence_ledger(bare_request)
        bare_source = copy.deepcopy(bare_composed["sources"][0])
        bare_domain = next(item for item in bare_source["native_domains"] if item["domain"] == longevity_module.D2)

        class CountingList(list):
            def __init__(self, values):
                super().__init__(values)
                self.iterated_items = 0

            def __iter__(self):
                self.iterated_items += len(self)
                return super().__iter__()

        status_counter = CountingList(bare_domain["native_identifier_statuses"])
        bare_domain["native_identifier_statuses"] = status_counter
        inventory_counters = {}
        for kind, values in bare_domain["identifier_inventory"].items():
            counter = CountingList(values)
            bare_domain["identifier_inventory"][kind] = counter
            inventory_counters[kind] = counter
        bare_requirement = {
            "domain": longevity_module.D2, "scope_id": SCOPE, "region_ids": [], "locus_ids": [], "axis_ids": [],
            **{kind: [] for kind in ledger_module.LONGEVITY_SELECTOR_KINDS},
        }
        work = {"selector_occurrences": 0, "selector_gap_work": 0}
        for constant in ("MAX_LONGEVITY_SELECTOR_OCCURRENCES", "MAX_LONGEVITY_SELECTOR_GAP_WORK"):
            with mock.patch.object(ledger_module, constant, 0):
                ledger_module._coverage_for_requirement(
                    research([bare_requirement]), bare_requirement, "requirement_0001", [bare_source],
                    {"selector_occurrences": 0, "selector_gap_work": 0}, {"selector_occurrences": 0, "selector_gap_work": 0},
                    {"selector_occurrences": 0, "selector_gap_work": 0}, work,
                )
        self.assertEqual(status_counter.iterated_items, 0)
        self.assertEqual(sum(item.iterated_items for item in inventory_counters.values()), 0)
        self.assertEqual(work, {"selector_occurrences": 0, "selector_gap_work": 0})
        self.assertEqual(ledger_module.MAX_LONGEVITY_CANDIDATE_SCOPES, 1_000_000)
        self.assertEqual(ledger_module.MAX_LONGEVITY_SELECTOR_OCCURRENCES, 1_000_000)
        self.assertEqual(ledger_module.MAX_LONGEVITY_SELECTOR_GAP_WORK, 8_000_000)
        self.assertEqual(ledger_module.MAX_OUTPUT_BYTES, 32_000_000)

        selected_source = copy.deepcopy(report["sources"][0])
        selected_domain = next(item for item in selected_source["native_domains"] if item["domain"] == longevity_module.D2)
        selected_status = CountingList(selected_domain["native_identifier_statuses"])
        selected_domain["native_identifier_statuses"] = selected_status
        selected_inventory = {}
        for kind, values in selected_domain["identifier_inventory"].items():
            counter = CountingList(values)
            selected_domain["identifier_inventory"][kind] = counter
            selected_inventory[kind] = counter
        selected_requirement = self.canonical_selector_requirement(longevity_module.D2, "unit_ids", [])
        for kind in ledger_module.LONGEVITY_SELECTOR_KINDS:
            selected_requirement[kind] = occurrence.get(kind, [])
        selected_kinds = tuple(kind for kind in ledger_module.LONGEVITY_SELECTOR_KINDS if selected_requirement[kind])
        kind_count = len(selected_kinds)
        occurrence_count = selected_domain["native_selector_occurrence_count"]
        status_count = selected_domain["native_selector_status_count"]
        inventory_count = sum(len(selected_domain["identifier_inventory"][kind]) for kind in selected_kinds)
        request_count = sum(len(selected_requirement[kind]) for kind in selected_kinds)
        expected_occurrence_work = kind_count * occurrence_count
        expected_gap_work = kind_count * (status_count + occurrence_count + inventory_count) + request_count
        selected_coverage, selected_work = self.coverage(selected_source, selected_requirement)
        self.assertEqual(selected_work, {"selector_occurrences": expected_occurrence_work, "selector_gap_work": expected_gap_work})
        self.assertEqual(selected_status.iterated_items, kind_count * status_count)
        self.assertEqual(sum(item.iterated_items for item in selected_inventory.values()), inventory_count)
        self.assertLessEqual(len(selected_coverage["native_identifier_statuses"]), expected_occurrence_work)
        for constant in ("MAX_LONGEVITY_SELECTOR_OCCURRENCES", "MAX_LONGEVITY_SELECTOR_GAP_WORK"):
            selected_status.iterated_items = 0
            for counter in selected_inventory.values():
                counter.iterated_items = 0
            with self.subTest(selected_precharge=constant), mock.patch.object(ledger_module, constant, 0), self.assertRaises(ValueError):
                self.coverage(selected_source, selected_requirement)
            self.assertEqual(selected_status.iterated_items, 0)
            self.assertEqual(sum(item.iterated_items for item in selected_inventory.values()), 0)

    def test_longevity_nonempty_valid_invalid_shared_challenge_hashseed_replay(self):
        self.assertEqual(len({
            item["challenge_id"] for item in self.complete_document["independent_units"]
            if item["challenge_id"] is not None
        }), 1)
        invalid_input = self.domain_input(longevity_module.D2)
        invalid_input["observations"].pop()
        invalid_report = assess_longevity_aging_empirical_input(invalid_input)
        invalid_raw = encode_longevity_aging_empirical(invalid_report)
        self.assertGreater(len(invalid_report["observations"]), 0)
        self.assertEqual(len({
            item["challenge_id"] for item in invalid_report["independent_units"]
            if item["challenge_id"] is not None
        }), 1)
        d1_raw = self.raw_for_domain(longevity_module.D1)
        d1_doc = self.documents_by_domain[longevity_module.D1]
        self.assertEqual(len({
            item["challenge_id"] for item in d1_doc["independent_units"]
            if item["challenge_id"] is not None
        }), 1)
        for label, raw, domain in (
            ("valid", d1_raw, longevity_module.D1),
            ("invalid", invalid_raw, longevity_module.D2),
        ):
            with self.subTest(case=label), tempfile.TemporaryDirectory() as directory:
                request = self.write_request(
                    directory, [(f"longevity-{label}-hashseed", raw, SCOPE)],
                    [research([{"domain": domain}])],
                )
                expected = encode_safety_evidence_ledger(compose_safety_evidence_ledger(request))
                for seed in ("0", "1", "42"):
                    environment = dict(os.environ, PYTHONPATH=str(REPO_ROOT / "src"), PYTHONHASHSEED=seed)
                    completed = subprocess.run(
                        [
                            sys.executable, "-B", "-m", "baseevidence.cli",
                            "compose-safety-evidence-ledger", "--request", str(request),
                        ],
                        cwd=REPO_ROOT, env=environment, capture_output=True, check=False,
                    )
                    self.assertEqual(completed.returncode, 0, completed.stderr.decode())
                    self.assertEqual(completed.stdout, expected, f"{label} seed {seed}")

    def test_longevity_adapter_preflight_caps_and_large_valid_early_rejection(self):
        small_raw = self.raw_for_domain(longevity_module.D2)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory, [("longevity-preflight", small_raw, SCOPE)],
                [research([{"domain": longevity_module.D2}])],
            )
            report = compose_safety_evidence_ledger(request)
            source_usage = report["sources"][0]["longevity_adapter_resource_usage"]
            self.assertTrue(source_usage["preflight_status_records"]["charged_before_status_materialization"])
            self.assertTrue(source_usage["preflight_status_work"]["charged_before_occurrence_materialization"])
            self.assertTrue(source_usage["serialized_lower_bound_bytes"]["charged_before_occurrence_materialization"])
            self.assertTrue(source_usage["serialized_lower_bound_bytes"]["conservative_lower_bound"])
            for source_key, composed_key in (
                ("preflight_status_records", "longevity_adapter_status_records"),
                ("preflight_status_work", "longevity_adapter_status_work"),
                ("serialized_lower_bound_bytes", "longevity_adapter_serialized_lower_bound_bytes"),
            ):
                self.assertEqual(report["resource_usage"][composed_key]["used"], source_usage[source_key]["used"])
                self.assertTrue(report["resource_usage"][composed_key]["source_preflight_mirrored"])
            cases = (
                ("MAX_LONGEVITY_ADAPTER_STATUS_RECORDS", source_usage["preflight_status_records"]["used"]),
                ("MAX_LONGEVITY_ADAPTER_STATUS_WORK", source_usage["preflight_status_work"]["used"]),
                ("MAX_LONGEVITY_ADAPTER_SERIALIZED_BYTES", source_usage["serialized_lower_bound_bytes"]["used"]),
            )
            for constant, used in cases:
                self.assertGreater(used, 0)
                for cap in (0, used - 1):
                    with self.subTest(cap=constant, value=cap), mock.patch.object(ledger_module, constant, cap), mock.patch.object(
                        ledger_module, "_coverage_eligibility_fields",
                        side_effect=AssertionError("status materialization occurred before preflight rejection"),
                    ), self.assertRaisesRegex(ValueError, "longevity/aging adapter"):
                        compose_safety_evidence_ledger(request)
                with self.subTest(exact_cap=constant), mock.patch.object(ledger_module, constant, used):
                    compose_safety_evidence_ledger(request)
        large_input = self.longevity_helpers["measured_document"]("animal", units_per_arm=16)
        large_input["scope_id"] = SCOPE
        large_report = assess_longevity_aging_empirical_input(large_input)
        self.assertEqual(
            large_report["research_completeness"]["maximum_positive_claim"],
            "eligible_for_scoped_human_review",
        )
        large_raw = encode_longevity_aging_empirical(large_report)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory, [("longevity-large-valid", large_raw, SCOPE)],
                [research([{"domain": longevity_module.D1}])],
            )
            with mock.patch.object(
                ledger_module, "_coverage_eligibility_fields",
                side_effect=AssertionError("large valid fixture reached status materialization"),
            ) as status_materialization, self.assertRaisesRegex(
                ValueError, "serialized lower bound exceeds 32000000 before occurrence/status materialization",
            ):
                compose_safety_evidence_ledger(request)
            status_materialization.assert_not_called()

    def test_longevity_aggregate_preflight_rejects_before_any_source_materialization(self):
        large_input = self.longevity_helpers["measured_document"]("animal", units_per_arm=4)
        large_input["scope_id"] = SCOPE
        large_report = assess_longevity_aging_empirical_input(large_input)
        large_raw = encode_longevity_aging_empirical(large_report)
        parsed = ledger_module._parse_report_json(large_raw, "aggregate preflight probe")
        plan = ledger_module._adapt_longevity_aging_empirical(
            "aggregate-plan-probe", parsed, {"bytes": len(large_raw)}, SCOPE, _preflight_only=True,
        )
        per_source = {
            "MAX_LONGEVITY_ADAPTER_STATUS_RECORDS": plan["resource_usage"]["preflight_status_records"]["used"],
            "MAX_LONGEVITY_ADAPTER_STATUS_WORK": plan["resource_usage"]["preflight_status_work"]["used"],
            "MAX_LONGEVITY_ADAPTER_SERIALIZED_BYTES": plan["resource_usage"]["serialized_lower_bound_bytes"]["used"],
        }
        self.assertTrue(all(value > 0 for value in per_source.values()))
        with tempfile.TemporaryDirectory() as directory:
            report_specs = [
                (f"longevity-aggregate-{index}", large_raw, SCOPE)
                for index in range(3)
            ]
            request = self.write_request(
                directory, report_specs, [research([{"domain": longevity_module.D1}])],
            )
            self.assertEqual(len({item[0] for item in report_specs}), 3)
            for constant, used in per_source.items():
                with self.subTest(aggregate_cap=constant), mock.patch.object(
                    ledger_module, constant, used * 2,
                ), mock.patch.object(
                    ledger_module, "_validate_longevity_aging_empirical_report",
                    wraps=ledger_module._validate_longevity_aging_empirical_report,
                ) as private_validator, mock.patch.object(
                    ledger_module, "_coverage_eligibility_fields",
                    side_effect=AssertionError("occurrence/status construction ran before aggregate rejection"),
                ) as status_constructor, mock.patch.object(
                    ledger_module, "_empirical_domain",
                    side_effect=AssertionError("domain materialization ran before aggregate rejection"),
                ) as domain_constructor, self.assertRaisesRegex(
                    ValueError, "aggregate longevity/aging adapter",
                ):
                    compose_safety_evidence_ledger(request)
                self.assertEqual(private_validator.call_count, 3)
                status_constructor.assert_not_called()
                domain_constructor.assert_not_called()

    def test_longevity_nested_identifier_exact_preflight_boundaries(self):
        document = self.domain_input(longevity_module.D2)
        frailty_requirement = next(
            item for item in document["requirements"]
            if item["domain"] == longevity_module.D2 and item["role"] == "native_frailty"
        )
        item_ids = [f"TEST-frailty-nested-{index:04d}" for index in range(512)]
        frailty_requirement["frailty_item_ids"] = item_ids
        nested_observation_id = None
        for observation in document["observations"]:
            if observation["requirement_id"] != frailty_requirement["requirement_id"]:
                continue
            template = observation["frailty_item_results"][0]
            observation["frailty_item_results"] = [
                {**copy.deepcopy(template), "item_id": item_id}
                for item_id in item_ids
            ]
            observation["frailty_missing_item_ids"] = []
            observation["frailty_evaluable_denominator"] = len(item_ids)
            if nested_observation_id is None:
                nested_observation_id = observation["observation_id"]
                observation["assay_batch_ids"] = [
                    f"TEST-assay-batch-nested-{index:04d}" for index in range(1024)
                ]
        native_report = assess_longevity_aging_empirical_input(document)
        self.assertTrue(native_report["evidence_gates"][longevity_module.D2]["gate_passed_for_research_evidence"])
        raw = encode_longevity_aging_empirical(native_report)
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory, [("longevity-nested-identifiers", raw, SCOPE)],
                [research([{"domain": longevity_module.D2}])],
            )
            for constant, resource_key in (
                ("MAX_LONGEVITY_ADAPTER_STATUS_RECORDS", "preflight_status_records"),
                ("MAX_LONGEVITY_ADAPTER_STATUS_WORK", "preflight_status_work"),
            ):
                with self.subTest(exact_cap=constant), mock.patch.object(
                    ledger_module, constant,
                    getattr(ledger_module, constant),
                ):
                    baseline = compose_safety_evidence_ledger(request)
                usage = baseline["sources"][0]["longevity_adapter_resource_usage"]
                used = usage[resource_key]["used"]
                with self.subTest(exact_accept=constant), mock.patch.object(ledger_module, constant, used):
                    accepted = compose_safety_evidence_ledger(request)
                actual_status_records = sum(
                    domain["native_selector_status_count"]
                    for domain in accepted["sources"][0]["native_domains"]
                )
                if resource_key == "preflight_status_records":
                    self.assertEqual(actual_status_records, used)
                    nested_statuses = [
                        item for domain in accepted["sources"][0]["native_domains"]
                        for item in domain["native_identifier_statuses"]
                        if item.get("native_occurrence_id") == f"observation:{nested_observation_id}"
                    ]
                    self.assertGreaterEqual(len(nested_statuses), 512 + 1024)
                    self.assertGreaterEqual(
                        usage["serialized_lower_bound_bytes"]["used"],
                        len(raw) + actual_status_records * ledger_module._LONGEVITY_ADAPTER_MIN_STATUS_BYTES,
                    )
                with self.subTest(cap_minus_one=constant), mock.patch.object(
                    ledger_module, constant, used - 1,
                ), mock.patch.object(
                    ledger_module, "_coverage_eligibility_fields",
                    side_effect=AssertionError("nested status construction ran before cap rejection"),
                ) as status_constructor, self.assertRaisesRegex(ValueError, "longevity/aging adapter"):
                    compose_safety_evidence_ledger(request)
                status_constructor.assert_not_called()

    def test_longevity_scope_mismatch_precedes_selector_and_joint_gaps(self):
        other_input = self.domain_input(longevity_module.D2)
        other_input["scope_id"] = "other-longevity-scope"
        other_raw = encode_longevity_aging_empirical(assess_longevity_aging_empirical_input(other_input))
        with tempfile.TemporaryDirectory() as directory:
            request = self.write_request(
                directory, [("longevity-other-scope", other_raw, "other-longevity-scope")],
                [research([
                    {"domain": longevity_module.D2},
                    {"domain": longevity_module.D2, "unit_ids": ["unknown-wrong-scope-unit"]},
                ])],
            )
            report = compose_safety_evidence_ledger(request)
            selected = next(item for item in report["coverage"] if item["requirement"]["unit_ids"])
            bare = next(item for item in report["coverage"] if not item["requirement"]["unit_ids"])
            for coverage in (bare, selected):
                self.assertEqual(coverage["status"], "blocked_scope_mismatch")
                self.assertEqual(coverage["coverage_status"], "scope_mismatch")
                self.assertEqual(coverage["blocking_codes"], ["scope_mismatch"])
                self.assertEqual(coverage["conflict_ids"], [
                    f"conflict:research-claim:{coverage['requirement_id']}:scope_mismatch"
                ])
            self.assertEqual(bare.get("joint_occurrence_gap_ids", []), [])
            self.assertEqual(selected["joint_occurrence_gap_ids"], [])
            self.assertEqual(selected["missing_unit_ids"], [])
            self.assertEqual(selected["gap_ids"], [])
            self.assertEqual(selected["gap_accounting"], {
                "requested_identifier_gap_count": 0, "retained_requested_identifier_gap_count": 0,
                "joint_occurrence_gap_count": 0, "retained_joint_occurrence_gap_count": 0,
                "gaps_truncated": False,
            })
            self.assertTrue(all(claim["status"] == "blocked_scope_mismatch" for claim in report["claims"]))
            self.assertTrue(all(conflict["kind"] == "scope_mismatch" for conflict in report["conflicts"]))

    def test_longevity_deterministic_source_claim_requirement_reorder(self):
        small_document = assess_longevity_aging_empirical_input(self.domain_input(longevity_module.D2))
        occurrence = self.observation_requirement(small_document, self.eligible_observation(small_document, longevity_module.D2))
        claims = [
            research([occurrence, {"domain": PIGMENTATION_EMPIRICAL_DOMAINS[0]}]),
            biological([{"domain": domain} for domain in LONGEVITY_DOMAINS]),
        ]
        specs = [("longevity-a", self.raw_for_domain(longevity_module.D2), SCOPE), ("legacy-pigmentation", self.mixed_legacy_raw, SCOPE)]
        with tempfile.TemporaryDirectory() as first_dir, tempfile.TemporaryDirectory() as second_dir:
            first_request = self.write_request(first_dir, specs, claims)
            reversed_claims = copy.deepcopy(claims)
            for claim in reversed_claims:
                claim["requirements"].reverse()
            reversed_claims.reverse()
            second_request = self.write_request(second_dir, list(reversed(specs)), reversed_claims)
            first = encode_safety_evidence_ledger(compose_safety_evidence_ledger(first_request))
            second = encode_safety_evidence_ledger(compose_safety_evidence_ledger(second_request))
            self.assertEqual(first, second)
            self.assertTrue(first.endswith(b"\n"))
            self.assertEqual(json.loads(first)["schema_id"], SCHEMA_ID)

    def test_longevity_committed_cli_hashseed_replay_no_clobber_race_symlink_and_malformed(self):
        request_path = EXAMPLE_DIR / "request_longevity_aging.json"
        native_path = EXAMPLE_DIR / "longevity_aging_empirical.json"
        with redirect_stdout(io.StringIO()) as native_stdout:
            self.assertEqual(main([
                "assess-longevity-aging-evidence", "--dataset", "examples/longevity_aging_empirical_demo.json",
            ]), 0)
        self.assertEqual(native_stdout.getvalue().encode("utf-8"), native_path.read_bytes())
        with redirect_stdout(io.StringIO()) as composed_stdout:
            self.assertEqual(main(["compose-safety-evidence-ledger", "--request", str(request_path)]), 0)
        expected = composed_stdout.getvalue().encode("utf-8")
        self.assertEqual(len(expected), 129002)
        self.assertEqual(hashlib.sha256(expected).hexdigest(), "81eacf6ae1a4953694d5784b3df414554bba7dbe894a475ed09670833e032f5d")
        before = {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in EXAMPLE_DIR.glob("*.json")}
        with tempfile.TemporaryDirectory() as directory:
            first = Path(directory) / "first.json"
            second = Path(directory) / "second.json"
            for seed, output in (("0", first), ("1", second)):
                environment = dict(os.environ, PYTHONPATH=str(REPO_ROOT / "src"), PYTHONHASHSEED=seed)
                completed = subprocess.run(
                    [sys.executable, "-B", "-m", "baseevidence.cli", "compose-safety-evidence-ledger", "--request", str(request_path), "--out", str(output)],
                    cwd=REPO_ROOT, env=environment, capture_output=True, check=False,
                )
                self.assertEqual(completed.returncode, 0, completed.stderr.decode())
                self.assertEqual(completed.stdout, expected)
                self.assertEqual(output.read_bytes(), expected)
            original = first.read_bytes()
            with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught:
                main(["compose-safety-evidence-ledger", "--request", str(request_path), "--out", str(first)])
            self.assertEqual(caught.exception.code, 2)
            self.assertIn("append-only", stderr.getvalue())
            self.assertEqual(stdout.getvalue(), "")
            self.assertEqual(first.read_bytes(), original)
            race = Path(directory) / "race.json"
            real_link = os.link

            def racing_link(source, target):
                Path(target).write_bytes(b"competitor\n")
                return real_link(source, target)

            with mock.patch.object(os, "link", racing_link), redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                main(["compose-safety-evidence-ledger", "--request", str(request_path), "--out", str(race)])
            self.assertEqual(race.read_bytes(), b"competitor\n")
            if hasattr(os, "symlink"):
                dangling = Path(directory) / "dangling.json"
                dangling.symlink_to(Path(directory) / "absent-target.json")
                with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                    main(["compose-safety-evidence-ledger", "--request", str(request_path), "--out", str(dangling)])
                self.assertTrue(dangling.is_symlink())
                self.assertFalse(dangling.exists())
            malformed = Path(directory) / "malformed.json"
            malformed.write_bytes(b"{not-json\n")
            no_output = Path(directory) / "no-output.json"
            with redirect_stdout(io.StringIO()) as stdout, redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                main(["compose-safety-evidence-ledger", "--request", str(malformed), "--out", str(no_output)])
            self.assertEqual(stdout.getvalue(), "")
            self.assertFalse(no_output.exists())
        after = {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in EXAMPLE_DIR.glob("*.json")}
        self.assertEqual(before, after)

    def test_longevity_committed_artifact_request_and_all_legacy_21_8_then_23_9_preservation(self):
        native_path = EXAMPLE_DIR / "longevity_aging_empirical.json"
        request_path = EXAMPLE_DIR / "request_longevity_aging.json"
        native_raw = native_path.read_bytes()
        request_raw = request_path.read_bytes()
        self.assertEqual(len(native_raw), 33160)
        self.assertEqual(hashlib.sha256(native_raw).hexdigest(), "c66c966113e8dabfca5e55a7c26645a6bf8b76844e1fc830420bdffdbdc109e2")
        self.assertEqual(native_raw, encode_longevity_aging_empirical(
            assess_longevity_aging_empirical_input(self.synthetic_input)
        ))
        request_document = json.loads(request_raw)
        self.assertEqual(request_document["reports"], [{
            "bytes": len(native_raw), "path": "longevity_aging_empirical.json",
            "scope_id": self.synthetic_input["scope_id"], "sha256": hashlib.sha256(native_raw).hexdigest(),
            "source_id": "SYNTHETIC-TEST-ONLY-longevity-aging-empirical-nonbiological-unverified",
        }])
        for claim in request_document["claims"]:
            self.assertEqual({item["domain"] for item in claim["requirements"]}, set(LONGEVITY_DOMAINS))
            self.assertEqual(len(claim["requirements"]), 5)
        prior_pins = {
            "calibration.json": "e9c2321db31c112eca9b499bf7824860d4f850096e0a3d78925137bf546828f8",
            "chromatin_multiomic_empirical.json": "108f9eacf549265d397b01bd831f9b18761bae2712e240443c707f4f99f687ab",
            "clonal.json": "82b2c9a8d0c964e2362e370b4f4232cb1965a40bacbc982fb74fb81d71bca900",
            "clonal_spatial_empirical.json": "f82108b4c621b5702226181640dae464236b5a219598bcc72e7125a0ba51dc08",
            "epigenetic.json": "7737c956a50afce7331e3425ebe8099a1cc4ae764861c97c0cfef20547a613f5",
            "immune_pathology_empirical.json": "40dc8fc0ce96bbba1363ea1408e9e0ee8b5b3cf357dd89694ef85725a95e38e2",
            "organismal_exposure_empirical.json": "452f543d3d2b99ff6ba2e9e5d84c058e7e7a25aa9b1cf4754e6e42ac5e1c9070",
            "organismal_function_empirical.json": "619adaec0c36aa7063137aabc29d814be0073af075c13ea3420dd1770e572184",
            "pigmentation.json": "1917b36f776a3cd408e3776328f738724e587b3461d8f08a3a53c8a0d74adc9d",
            "pigmentation_empirical.json": "fc4fa2d0dcf4e984195234b177dfbd78a9b34d81402c333adec96d7e0e44c881",
            "reproductive_developmental_empirical.json": "7fbbb72c63eedc51235ceedf091daa387f39ecc63a8a907fb56e2855994170b5",
            "plant_regeneration_generational_empirical.json": "4e32df7f1961486cd31f10645dfded6489cf8cb4c30cae8cec65ce6c64495f02",
            "request.json": "70c85766e50246e632600f6a1aa6e1fa5256a7ed087dd68195fe14bf2049e376",
            "request_chromatin_multiomic.json": "d365587a2a8fa240dd2e9c36052e2163c3696169dbeba3fceb47d1f69e148436",
            "request_immune_pathology.json": "f3468a9a17931143a3204f7913f3becae2edbe84008436f5bbfaf839aa0601da",
            "request_organismal_exposure.json": "6f34cfe0ccac4f614db017f5173004016a821bcbaf078c8c9561d878263efc6a",
            "request_organismal_function.json": "538f84287c4cbe1bf4310aed0cb9c57b749ad4f11e557106c1727a644c0670f9",
            "request_pigmentation_empirical.json": "a7bcbcbaba5d86e4a885a9baa37e9110ed46f9866f28775908d37708e59a6aaf",
            "request_reproductive_developmental.json": "69bb8161c3213c5ace920f2cac93499139c1730c8f2de5cf9e233134bbba0637",
            "request_plant_regeneration_generational.json": "e4fda03e5a002f94a218e65831c76410d1798b161a7338f43c05f58cf2f88927",
            "spatial.json": "e9b97a266f557396252ca3f1b0c0092c185d0ad13197cabeb9944984c1cd1608",
        }
        self.assertEqual(len(prior_pins), 21)
        for name, digest in prior_pins.items():
            self.assertEqual(hashlib.sha256((EXAMPLE_DIR / name).read_bytes()).hexdigest(), digest, name)
        self.assertEqual(len(native_raw), 33160)
        self.assertEqual(len(request_raw), 2169)
        self.assertEqual(hashlib.sha256(request_raw).hexdigest(), "e8c9537b434b77620df100cc31cd80761e73a8cf0458559524f9d97c90e26cde")
        outputs = []
        for _ in range(2):
            with redirect_stdout(io.StringIO()) as stdout:
                self.assertEqual(main(["compose-safety-evidence-ledger", "--request", str(request_path)]), 0)
                outputs.append(stdout.getvalue().encode("utf-8"))
        self.assertEqual(outputs[0], outputs[1])
        self.assertEqual(len(outputs[0]), 129002)
        self.assertEqual(hashlib.sha256(outputs[0]).hexdigest(), "81eacf6ae1a4953694d5784b3df414554bba7dbe894a475ed09670833e032f5d")
        report = json.loads(outputs[0], parse_float=Decimal)
        claims = {claim["claim_kind"]: claim for claim in report["claims"]}
        self.assertEqual(claims["research_evidence_completeness"]["status"], "blocked_missing")
        self.assertFalse(claims["research_evidence_completeness"]["claim_supported"])
        self.assertEqual(claims["biological_or_clinical"]["status"], "blocked_biological_or_clinical_nonclaim")
        self.assertFalse(claims["biological_or_clinical"]["claim_supported"])
        self.assertTrue(all(item["status"] == "blocked_missing" for item in report["coverage"]))
        self.assertFalse(report["composition"]["public_assessment_entrypoints_invoked"])
        self.assertFalse(report["composition"]["simulation_models_rerun"])
        self.assertFalse(report["composition"]["calibration_rerun"])
        self.assertTrue(report["composition"]["empirical_assessments_recomputed_for_native_validation"])
        composed_pins = {
            "request.json": "ee91631f935e47c2722877b3bdfe7467bc09ecea72c13449d78aa2d02de358ac",
            "request_chromatin_multiomic.json": "69ed6d5f8eb50e6d0641c3f4f6d567fcb983a98d7eace7597c4796166f26b162",
            "request_organismal_function.json": "418cc80b58e6a38a8cc6b5feec22b995b8eaae2d9e83e7d7c76f21c23c00c71c",
            "request_pigmentation_empirical.json": "e1c97974a2f0bcb19fa61215cd9dd84c83dd87cb85f0d0747f7eae655e677c07",
            "request_organismal_exposure.json": "e9a59ae2e652d5f524af3382d846182e8d46913c8f674699785d31bc4dc2c374",
            "request_immune_pathology.json": "2b70e8526d9b15d5d813d41d9b905ba2f958c50194e2ae79ff09898b26fb3072",
            "request_reproductive_developmental.json": "4abec5bb42d125b7a927d041a21189751d0e632d298301afd884e70f1446dd64",
            "request_plant_regeneration_generational.json": "56dfa42fb950f968b7dc4fb8069b941c867088620b7fe1752918e75eeb15c0ea",
        }
        self.assertEqual(len(composed_pins), 8)
        forbidden = (
            b"longevity_aging_empirical", b"longevity_candidate_scopes", b"longevity_selector_occurrences",
            b"longevity_selector_gap_work", b"accounting_not_survival_or_frailty_model",
        )
        for name, digest in composed_pins.items():
            output = encode_safety_evidence_ledger(compose_safety_evidence_ledger(EXAMPLE_DIR / name))
            self.assertEqual(hashlib.sha256(output).hexdigest(), digest, name)
            for vocabulary in forbidden:
                self.assertNotIn(vocabulary, output, name)
        all_artifact_request_pins = {
            **prior_pins,
            "longevity_aging_empirical.json": "c66c966113e8dabfca5e55a7c26645a6bf8b76844e1fc830420bdffdbdc109e2",
            "request_longevity_aging.json": "e8c9537b434b77620df100cc31cd80761e73a8cf0458559524f9d97c90e26cde",
        }
        all_composed_pins = {
            **composed_pins,
            "request_longevity_aging.json": "81eacf6ae1a4953694d5784b3df414554bba7dbe894a475ed09670833e032f5d",
        }
        self.assertEqual(len(all_artifact_request_pins), 23)
        self.assertEqual(len(all_composed_pins), 9)


class CrossModelLedgerRemediationRegressionTests(unittest.TestCase):
    def test_c1_4_finalize_claim_record_preserves_contradictory_precedence(self):
        claim = {
            "claim_id": "TEST-C14-CLAIM",
            "claim_kind": "research_evidence_completeness",
            "scope_id": SCOPE,
            "requirements": [
                {"domain": "d1", "scope_id": SCOPE},
                {"domain": "d2", "scope_id": SCOPE},
            ],
        }
        for second_status in ("blocked_scope_mismatch", "blocked_missing"):
            with self.subTest(second_status=second_status):
                cov1 = {
                    "coverage_id": "cov-1",
                    "claim_id": "TEST-C14-CLAIM",
                    "requirement_id": "requirement_0001",
                    "status": "blocked_contradictory",
                    "source_refs": [{"source_id": "SRC-A"}, {"source_id": "SRC-B"}],
                    "blocking_codes": ["unresolved_evidence_status_conflict"],
                    "blocking_reasons": ["contradictory"],
                }
                cov2 = {
                    "coverage_id": "cov-2",
                    "claim_id": "TEST-C14-CLAIM",
                    "requirement_id": "requirement_0002",
                    "status": second_status,
                    "source_refs": [],
                    "blocking_codes": [second_status],
                    "blocking_reasons": [second_status],
                }
                conflicts = [{
                    "conflict_id": "conflict-1",
                    "requirement_id": "requirement_0001",
                    "kind": "unresolved_evidence_status_conflict",
                }]
                if second_status == "blocked_scope_mismatch":
                    conflicts.append({
                        "conflict_id": "conflict-2",
                        "requirement_id": "requirement_0002",
                        "kind": "scope_mismatch",
                    })
                finalized = ledger_module._finalize_claim_record(claim, [cov1, cov2], conflicts, [])
                self.assertEqual("blocked_contradictory", finalized["status"])
                self.assertFalse(finalized["claim_supported"])

    def test_m2_3_waves20_to_29_scope_mismatch_with_selectors(self):
        cases = (
            ("wave20", "pigmentation_empirical.json", PIGMENTATION_EMPIRICAL_DOMAINS[0], {"region_ids": ["TEST-REGION"]}),
            ("wave21", "organismal_exposure_empirical.json", EXPOSURE_DOMAINS[1], {"analyte_ids": ["TEST-ANALYTE"]}),
            ("wave22", "immune_pathology_empirical.json", IMMUNE_DOMAINS[1], {"antigen_ids": ["TEST-ANTIGEN"]}),
            ("wave23", "reproductive_developmental_empirical.json", REPRODUCTIVE_DOMAINS[0], {"parent_ids": ["TEST-PARENT"]}),
            ("wave24", "plant_regeneration_generational_empirical.json", PLANT_DOMAINS[0], {"founder_ids": ["TEST-FOUNDER"]}),
            ("wave25", "longevity_aging_empirical.json", LONGEVITY_DOMAINS[0], {"unit_ids": ["TEST-UNIT"]}),
            ("wave26", "regenerative_repair_empirical.json", ledger_module.REGENERATIVE_REPAIR_EMPIRICAL_DOMAINS["macroscopic_wound_closure_and_epithelial_coverage"], {"unit_ids": ["TEST-UNIT"]}),
            ("wave27", "combination_interaction_empirical.json", ledger_module.COMBINATION_INTERACTION_EMPIRICAL_DOMAINS["component_resolved_design_allocation_and_exposure_attribution"], {"unit_ids": ["TEST-UNIT"]}),
            ("wave28", "genomic_instability_oncogenic_empirical.json", ledger_module.GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_DOMAINS["exposure_persistence_baseline_and_independent_unit_denominator"], {"unit_ids": ["TEST-UNIT"]}),
            ("wave29", "delivery_cell_coverage_empirical.json", ledger_module.DELIVERY_CELL_COVERAGE_EMPIRICAL_DOMAINS["target_population_sampling_frame_and_scope_binding"], {"unit_ids": ["TEST-UNIT"]}),
        )
        expected_reason = "The required native domain exists only under different declared scope IDs; scope labels are not interchangeable."
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for label, filename, domain, selectors in cases:
                with self.subTest(wave=label):
                    raw = (EXAMPLE_DIR / filename).read_bytes()
                    source_scope = json.loads(raw)["scope_id"]
                    report_file = root / filename
                    report_file.write_bytes(raw)
                    req_path = root / f"{label}_request.json"
                    req_path.write_text(json.dumps({
                        "schema_id": INPUT_SCHEMA_ID,
                        "ledger_id": f"TEST-M23-{label}",
                        "reports": [{
                            "source_id": f"SRC-{label}",
                            "path": filename,
                            "bytes": len(raw),
                            "sha256": hashlib.sha256(raw).hexdigest(),
                            "scope_id": source_scope,
                        }],
                        "claims": [{
                            "claim_id": f"CLAIM-{label}",
                            "claim_kind": "research_evidence_completeness",
                            "scope_id": "TEST-M23-OTHER-SCOPE",
                            "requirements": [{"domain": domain, **selectors}],
                        }],
                    }))
                    report = compose_safety_evidence_ledger(req_path)
                    cov = report["coverage"][0]
                    conflict = report["conflicts"][0]
                    self.assertEqual(cov["status"], "blocked_scope_mismatch")
                    self.assertEqual(cov["coverage_status"], "scope_mismatch")
                    self.assertEqual(conflict["kind"], "scope_mismatch")
                    self.assertEqual(conflict["blocking_reason"], expected_reason)

    def test_m3_1_wave28_and_wave29_retain_both_nonclaim_statements_on_collision(self):
        genomic_raw = (EXAMPLE_DIR / "genomic_instability_oncogenic_empirical.json").read_bytes()
        delivery_raw = (EXAMPLE_DIR / "delivery_cell_coverage_empirical.json").read_bytes()
        genomic_scope = json.loads(genomic_raw)["scope_id"]
        delivery_scope = json.loads(delivery_raw)["scope_id"]
        genomic_nonclaims = ledger_module.GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_NONCLAIMS
        delivery_nonclaims = ledger_module.DELIVERY_CELL_COVERAGE_EMPIRICAL_NONCLAIMS
        colliding = sorted(
            code for code in set(genomic_nonclaims) & set(delivery_nonclaims)
            if genomic_nonclaims[code] != delivery_nonclaims[code]
        )
        self.assertTrue(colliding)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "g.json").write_bytes(genomic_raw)
            (root / "d.json").write_bytes(delivery_raw)
            req_path = root / "req.json"
            req_path.write_text(json.dumps({
                "schema_id": INPUT_SCHEMA_ID,
                "ledger_id": "TEST-M31-COLLISION",
                "reports": [
                    {
                        "source_id": "SRC-G", "path": "g.json",
                        "bytes": len(genomic_raw), "sha256": hashlib.sha256(genomic_raw).hexdigest(),
                        "scope_id": genomic_scope,
                    },
                    {
                        "source_id": "SRC-D", "path": "d.json",
                        "bytes": len(delivery_raw), "sha256": hashlib.sha256(delivery_raw).hexdigest(),
                        "scope_id": delivery_scope,
                    },
                ],
                "claims": [
                    {
                        "claim_id": "CLAIM-G", "claim_kind": "research_evidence_completeness",
                        "scope_id": genomic_scope,
                        "requirements": [{"domain": ledger_module.GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_DOMAINS["exposure_persistence_baseline_and_independent_unit_denominator"]}],
                    },
                    {
                        "claim_id": "CLAIM-D", "claim_kind": "research_evidence_completeness",
                        "scope_id": delivery_scope,
                        "requirements": [{"domain": ledger_module.DELIVERY_CELL_COVERAGE_EMPIRICAL_DOMAINS["target_population_sampling_frame_and_scope_binding"]}],
                    },
                ],
            }))
            report = compose_safety_evidence_ledger(req_path)
            by_code = {item["code"]: item for item in report["readiness"]["nonclaims"]}
            for code in colliding:
                self.assertIn(genomic_nonclaims[code], by_code[code]["blocking_reasons"])
                self.assertIn(delivery_nonclaims[code], by_code[code]["blocking_reasons"])


if __name__ == "__main__":
    unittest.main()
