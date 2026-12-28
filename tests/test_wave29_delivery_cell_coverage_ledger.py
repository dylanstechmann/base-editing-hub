import copy
import hashlib
import importlib
import io
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import ExitStack, redirect_stderr, redirect_stdout
from decimal import Decimal, localcontext
from pathlib import Path
from types import MappingProxyType
from unittest import mock

from baseevidence import _strict_json
from baseevidence import cross_model_safety_ledger as ledger_module
from baseevidence import delivery_cell_coverage_empirical as empirical
from baseevidence.cli import main

REPO_ROOT = Path(__file__).resolve().parents[1]
TEST_DIR = Path(__file__).resolve().parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
EXAMPLE_DIR = REPO_ROOT / "examples" / "cross_model_safety_ledger"
NEW_ARTIFACT = EXAMPLE_DIR / "delivery_cell_coverage_empirical.json"
NEW_REQUEST = REPO_ROOT / "examples" / "delivery_cell_coverage_empirical_ledger_demo.json"
SCOPE = "SYNTHETIC-TEST-ONLY-scope-not-biological"
DOMAINS = tuple(ledger_module.DELIVERY_CELL_COVERAGE_EMPIRICAL_DOMAINS.values())
SELECTORS = tuple(ledger_module.DELIVERY_SELECTOR_KINDS)
NATIVE = vars(
    sys.modules.get("test_delivery_cell_coverage_empirical")
    or importlib.import_module("tests.test_delivery_cell_coverage_empirical")
)


class CountingList(list):
    def __init__(self, values, counter=None, name=None, *, count_items=False):
        super().__init__(values)
        self.counter = counter
        self.name = name
        self.count_items = count_items
        self.iterations = 0
        self.iterated_items = 0

    def __iter__(self):
        self.iterations += 1
        if self.counter is not None:
            key = self.name if self.name is not None else "count"
            self.counter[key] = self.counter.get(key, 0) + 1
        if self.count_items:
            self.iterated_items += len(self)
        return super().__iter__()

    def __deepcopy__(self, memo):
        copied = type(self)(
            [copy.deepcopy(item, memo) for item in list.__iter__(self)],
            self.counter, self.name, count_items=self.count_items,
        )
        memo[id(self)] = copied
        return copied


def recursive_reorder(value):
    if isinstance(value, dict):
        return {key: recursive_reorder(child) for key, child in reversed(list(value.items()))}
    if isinstance(value, list):
        return [recursive_reorder(child) for child in reversed(value)]
    return value


def native_report(document):
    report = empirical.assess_delivery_cell_coverage_empirical_input(document)
    return report, empirical.encode_delivery_cell_coverage_empirical(report)


def invoke_cli(argv):
    raw_stdout, stderr = io.BytesIO(), io.StringIO()
    stdout = io.TextIOWrapper(raw_stdout, encoding="utf-8")
    try:
        with redirect_stdout(stdout), redirect_stderr(stderr):
            code = main(argv)
    except SystemExit as error:
        code = error.code
    stdout.flush()
    return code, raw_stdout.getvalue(), stderr.getvalue()


def resolve_json_pointer(document, pointer):
    if pointer in ("", "/"):
        return document
    if not pointer.startswith("/"):
        raise AssertionError(pointer)
    current = document
    for token in pointer[1:].split("/"):
        token = token.replace("~1", "/").replace("~0", "~")
        current = current[int(token)] if isinstance(current, list) else current[token]
    return current


def request_for(
    source_id, path, raw, scope_id, requirements,
    claim_kind="research_evidence_completeness", ledger_id="TEST-WAVE29-LEDGER",
):
    return {
        "schema_id": ledger_module.INPUT_SCHEMA_ID,
        "ledger_id": ledger_id,
        "reports": [{
            "source_id": source_id, "path": path, "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest(), "scope_id": scope_id,
        }],
        "claims": [{
            "claim_id": "TEST-WAVE29-CLAIM", "claim_kind": claim_kind,
            "scope_id": scope_id, "requirements": requirements,
        }],
    }


def compose_single(raw, scope_id, requirements, *, source_id="TEST-WAVE29-SOURCE", with_biological=False):
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        (root / "report.json").write_bytes(raw)
        request = request_for(source_id, "report.json", raw, scope_id, requirements)
        if with_biological:
            request["claims"].append({
                "claim_id": "TEST-WAVE29-BIOLOGICAL", "claim_kind": "biological_or_clinical",
                "scope_id": scope_id, "requirements": copy.deepcopy(requirements),
            })
        request_path = root / "request.json"
        request_path.write_text(json.dumps(request))
        return ledger_module.compose_safety_evidence_ledger(request_path)


def compose_sources(report_specs, scope_id, requirements, *, ledger_id="TEST-WAVE29-MULTI"):
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        reports = []
        for index, (source_id, raw) in enumerate(report_specs):
            name = f"report-{index}.json"
            (root / name).write_bytes(raw)
            reports.append({
                "source_id": source_id, "path": name, "bytes": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest(), "scope_id": scope_id,
            })
        request = {
            "schema_id": ledger_module.INPUT_SCHEMA_ID,
            "ledger_id": ledger_id,
            "reports": reports,
            "claims": [{
                "claim_id": "TEST-WAVE29-MULTI-CLAIM",
                "claim_kind": "research_evidence_completeness",
                "scope_id": scope_id, "requirements": requirements,
            }],
        }
        request_path = root / "request.json"
        request_path.write_text(json.dumps(request))
        return ledger_module.compose_safety_evidence_ledger(request_path)


def canonical_requirement(domain, scope_id, **selectors):
    result = {"domain": domain, "scope_id": scope_id, "axis_ids": []}
    for kind in SELECTORS:
        result[kind] = sorted(selectors.get(kind, ()))
    return result


def coverage_for(sources, requirement, claim=None):
    if claim is None:
        claim = {
            "claim_id": "TEST-WAVE29-CLAIM", "claim_kind": "research_evidence_completeness",
            "scope_id": requirement["scope_id"], "requirements": [requirement],
        }
    coverage, _conflict = ledger_module._coverage_for_requirement(
        claim, requirement, "req", sources,
        {"selector_occurrences": 0, "selector_gap_work": 0},
        {"selector_occurrences": 0, "selector_gap_work": 0},
        {"selector_occurrences": 0, "selector_gap_work": 0},
        {"selector_occurrences": 0, "selector_gap_work": 0},
        {"selector_occurrences": 0, "selector_gap_work": 0},
        {"selector_occurrences": 0, "selector_gap_work": 0},
        {"selector_occurrences": 0, "selector_gap_work": 0},
        {"selector_occurrences": 0, "selector_gap_work": 0},
    )
    return coverage


def finalize_claim(claim_kind, scope_id, coverages):
    claim = {"claim_id": "TEST-WAVE29-FINAL", "claim_kind": claim_kind, "scope_id": scope_id}
    return ledger_module._finalize_claim_record(claim, coverages, [], [])


def native_source_root(source):
    return {
        "dataset_id": source["dataset_id"],
        "scope_key": source["scope_key"],
        "model_class": source["model_class"],
        "design_class": source["design_class"],
        "species_id": source["species_id"],
        "model_id": source["model_id"],
        "branch_id": source["branch_id"],
        "target_tissue_id": source["target_tissue_id"],
        "target_cell_type_id": source["target_cell_type_id"],
        "target_compartment_id": source["target_compartment_id"],
        "target_region_id": source["target_region_id"],
        "target_construct_id": source["target_construct_id"],
        "target_body_site_id": source["target_body_site_id"],
        "target_population_id": source["target_population_id"],
        "target_population_description": source["target_population_description"],
        "unit_kind": source["unit_kind"],
        "time_origin_id": source["time_origin_id"],
        "time_unit": source["time_unit"],
        "dataset_provenance": source["native_dataset_provenance"],
        "research_scope": source["native_research_scope"],
        "index_exposure": source["native_index_exposure"],
        "design_reporting_inventory": source["native_design_reporting_inventory"],
        "observational_design": source["native_observational_design"],
        "longitudinal_design": source["native_longitudinal_design"],
        "longitudinal_summary": source["native_longitudinal_summary"],
        "research_completeness": source["native_research_completeness"],
        "input_summary": source["native_input_summary"],
        "resource_usage": source["native_resource_usage"],
        "independence_accounting": source["native_independence_accounting"],
        "allocation_conservation": source["native_allocation_conservation"],
        "strata": source["native_strata"],
        "arms": source["native_arms"],
        "assignment_components": source["native_assignment_components"],
        "units": source["native_units"],
        "requirements": source["native_requirements"],
        "assays": source["native_assays"],
        "qc_records": source["native_qc_records"],
        "qc_assessments": source["native_qc_assessments"],
        "observations": source["native_observations"],
        "observation_assessments": source["native_observation_assessments"],
        "inventory_records": source["native_inventory_records"],
        "evidence_ledger": source["native_evidence_ledger"],
        "domain_summaries": source["native_domain_summaries"],
        "evidence_gates": source["native_evidence_gates"],
        "readiness": source["native_readiness"],
        "claim_flags": source["native_claim_flags"],
        "nonclaims": source["native_nonclaims"],
    }


class Wave29DeliveryCellCoverageLedgerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.demo_input = json.loads((REPO_ROOT / "examples" / "delivery_cell_coverage_empirical_demo.json").read_text())
        cls.demo_report, cls.demo_raw = native_report(cls.demo_input)
        cls.complete = {}
        for label, kwargs in (
            ("animal", {}),
            ("human_observational", {"model_class": "human", "design_class": "human_observational"}),
            ("human_interventional", {"model_class": "human", "design_class": "human_interventional"}),
        ):
            document = copy.deepcopy(NATIVE["measured_document"](**kwargs))
            document["scope_id"] = SCOPE
            report, raw = native_report(document)
            composed = compose_single(
                raw, document["scope_id"], [{"domain": domain} for domain in DOMAINS],
                source_id=f"TEST-WAVE29-COMPLETE-{label.upper()}", with_biological=True,
            )
            cls.complete[label] = (report, raw, composed, document)

    def complete_animal_source(self):
        return self.complete["animal"][2]["sources"][0]

    def adapted_source(self, raw, source_id="TEST-WAVE29-ADAPTED"):
        parsed = ledger_module._parse_report_json(raw, source_id)
        pin = {"path": "report.json", "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
        return ledger_module._adapt_delivery_cell_coverage_empirical(
            source_id, parsed, pin, parsed["scope_id"], _raw_bytes=raw,
        )

    def eligible_occurrences(self, source):
        for domain in source["native_domains"]:
            for item in domain["native_identifier_statuses"]:
                if (
                    item.get("occurrence_origin") == "native_observation_assessment"
                    and item.get("coverage_eligible") is True
                    and item.get("native_scheduled_coverage_eligible") is True
                ):
                    yield domain["domain"], item

    def all_occurrences(self, source):
        for domain in source["native_domains"]:
            for item in domain["native_identifier_statuses"]:
                if item.get("occurrence_origin") == "native_observation_assessment":
                    yield domain["domain"], item

    def test_native_command_domain_selector_registration_and_input_pins(self):
        self.assertEqual(ledger_module.DELIVERY_CELL_COVERAGE_EMPIRICAL_SCHEMA, empirical.SCHEMA_ID)
        self.assertEqual(ledger_module.DELIVERY_CELL_COVERAGE_EMPIRICAL_ANALYSIS_KIND, empirical.ANALYSIS_KIND)
        self.assertEqual(ledger_module.DELIVERY_CELL_COVERAGE_SCOPE_KEY, empirical.SCOPE_KEY)
        self.assertEqual(len(DOMAINS), 6)
        self.assertEqual(tuple(ledger_module.DELIVERY_CELL_COVERAGE_EMPIRICAL_DOMAINS.values()), empirical.EMPIRICAL_DOMAINS)
        self.assertIn(empirical.SCHEMA_ID, ledger_module.SUPPORTED_SCHEMAS)
        self.assertEqual(ledger_module.DELIVERY_CELL_COVERAGE_MAXIMUM_POSITIVE_CLAIM, "eligible_for_scoped_human_review")
        for kind in (
            "target_population_ids", "target_cell_identity_ids", "target_cell_type_ids",
            "region_ids", "target_region_ids", "target_compartment_ids", "compartment_ids",
            "assay_ids", "observation_status_ids", "coverage_state_ids", "coverage_fraction_ids",
            "region_coverage_fraction_ids", "observed_minimum_fraction_ids", "paired_comparator_arm_ids",
            "timepoint_ids", "phase_ids", "withdrawal_timepoint_ids", "redose_timepoint_ids",
            "turnover_timepoint_ids", "persistence_state_ids", "persistence_evidence_basis_ids",
        ):
            self.assertIn(kind, ledger_module.DELIVERY_SELECTOR_KINDS, kind)
        artifact_raw = NEW_ARTIFACT.read_bytes()
        request_raw = NEW_REQUEST.read_bytes()
        self.assertEqual(len(artifact_raw), 44166)
        self.assertEqual(hashlib.sha256(artifact_raw).hexdigest(), "3b5765c2d119609a03caa3c2ca7e649d5077b9aabf872dc5e898e7f5be1666da")
        self.assertEqual(len(request_raw), 2484)
        self.assertEqual(hashlib.sha256(request_raw).hexdigest(), "cee852c8ac82f093d11841589c9a8de88b375d68f4c7db2c737c80dbbfc08315")

    def test_synthetic_failing_demo_nonclaims_and_all_false_claim_flags(self):
        code1, stdout1, stderr1 = invoke_cli(["compose-safety-evidence-ledger", "--request", str(NEW_REQUEST)])
        code2, stdout2, stderr2 = invoke_cli(["compose-safety-evidence-ledger", "--request", str(NEW_REQUEST)])
        self.assertEqual(code1, 0, stderr1)
        self.assertEqual(code2, 0, stderr2)
        self.assertEqual(stdout1, stdout2)
        self.assertEqual(len(stdout1), 368454)
        self.assertEqual(hashlib.sha256(stdout1).hexdigest(), "213578128ea12a94bdc1165e3c38fdcbec3de60ef7a68e59aea075e0ba54d4ff")
        self.assertTrue(stdout1.endswith(b"\n"))
        report = json.loads(stdout1)
        self.assertEqual(len(report["sources"]), 1)
        source = report["sources"][0]
        self.assertEqual(source["schema_id"], ledger_module.DELIVERY_CELL_COVERAGE_EMPIRICAL_SCHEMA)
        self.assertEqual(source["scope_id"], self.demo_report["scope_id"])
        self.assertEqual(len(source["native_domains"]), 6)
        self.assertEqual([item["domain"] for item in source["native_domains"]], list(DOMAINS))
        self.assertTrue(all(value is False for value in source["native_claim_flags"].values()))
        self.assertTrue(source["native_claim_flags"])
        self.assertTrue(all(value is False for value in source["native_inference_boundaries"].values()))
        self.assertTrue(source["native_readiness"])
        self.assertTrue(all(item["claim_supported"] is False for item in source["native_readiness"].values()))
        self.assertEqual(source["native_nonclaims"], empirical.NONCLAIMS)
        self.assertEqual(source["native_research_completeness"]["maximum_positive_claim"], "none")
        self.assertEqual(source["native_research_completeness"]["evidence_status"], "insufficient")
        self.assertIn("native_requirements", source)
        self.assertIn("native_assays", source)
        self.assertIn("native_qc_records", source)
        self.assertIn("native_observations", source)
        self.assertIn("native_observation_assessments", source)
        self.assertIn("native_evidence_gates", source)
        for domain_record in source["native_domains"]:
            domain = domain_record["domain"]
            self.assertEqual(domain_record["evidence_status"], "not_assessed")
            self.assertEqual(domain_record["native_selector_occurrence_count"], 0)
            self.assertEqual(domain_record["json_pointer"], f"/evidence_gates/{domain}")
            self.assertEqual(
                resolve_json_pointer({"evidence_gates": source["native_evidence_gates"]}, domain_record["json_pointer"]),
                domain_record["native_gate_snapshot"],
            )
            self.assertTrue(all(
                item["status"] == "not_assessed" and item["coverage_eligible"] is False
                for item in domain_record["native_identifier_statuses"]
            ))
        claims = {item["claim_kind"]: item for item in report["claims"]}
        research_claim = claims["research_evidence_completeness"]
        self.assertEqual(research_claim["status"], "blocked_missing")
        self.assertFalse(research_claim["claim_supported"])
        self.assertEqual(research_claim["human_review_authorization"], "not_eligible")
        self.assertIn("native_not_assessed", research_claim["blocking_codes"])
        biological_claim = claims["biological_or_clinical"]
        self.assertEqual(biological_claim["status"], "blocked_biological_or_clinical_nonclaim")
        self.assertFalse(biological_claim["claim_supported"])
        self.assertEqual(biological_claim["human_review_authorization"], "not_eligible")
        self.assertTrue(all(item["status"] == "blocked_missing" for item in report["coverage"]))
        self.assertTrue(all(item["coverage_status"] == "not_assessed" for item in report["coverage"]))
        self.assertTrue(all("native_not_assessed" in item["blocking_codes"] for item in report["coverage"]))
        self.assertIn("Delivery-cell coverage empirical intake", "\n".join(report["limitations"]))
        self.assertTrue(all(value is False for value in report["readiness"].values() if isinstance(value, bool)))
        readiness = report["readiness"]
        self.assertFalse(readiness["confirmatory_biological_or_clinical_claim_allowed"])
        self.assertFalse(readiness["clinical_ready"])
        self.assertFalse(readiness["oncogenic_safety_established"])
        self.assertFalse(readiness["human_efficacy_established"])
        self.assertEqual(set(source["native_nonclaims"]), set(readiness["nonclaim_codes"]) & set(empirical.NONCLAIMS))
        for code in empirical.NONCLAIMS:
            self.assertIn(code, readiness["nonclaim_codes"])

    def test_private_validator_dispatch_once_no_public_calls_and_complete_adapter_basic(self):
        demo_raw = NEW_ARTIFACT.read_bytes()
        parsed = ledger_module._parse_report_json(demo_raw, "TEST-WAVE29-DISPATCH")
        pin = {"path": "report.json", "bytes": len(demo_raw), "sha256": hashlib.sha256(demo_raw).hexdigest()}
        with (
            mock.patch.object(empirical, "assess_delivery_cell_coverage_empirical_input", side_effect=AssertionError("public assessor invoked")),
            mock.patch.object(empirical, "encode_delivery_cell_coverage_empirical", side_effect=AssertionError("public encoder invoked")),
            mock.patch.object(ledger_module, "_validate_delivery_cell_coverage_empirical_report", wraps=empirical._validate_emitted_report) as validator,
        ):
            adapted = ledger_module._adapt_source("TEST-WAVE29-ONCE", parsed, pin, json.loads(demo_raw)["scope_id"], _raw_bytes=demo_raw)
            self.assertEqual(validator.call_count, 1)
            self.assertEqual(len(adapted["native_domains"]), 6)
            self.assertEqual(adapted["schema_id"], ledger_module.DELIVERY_CELL_COVERAGE_EMPIRICAL_SCHEMA)
            self.assertTrue(all(value is False for value in adapted["native_claim_flags"].values()))
            self.assertEqual(adapted["native_nonclaims"], empirical.NONCLAIMS)
        with (
            mock.patch.object(empirical, "assess_delivery_cell_coverage_empirical_input", side_effect=AssertionError("public assessor invoked")),
            mock.patch.object(empirical, "encode_delivery_cell_coverage_empirical", side_effect=AssertionError("public encoder invoked")),
            mock.patch.object(ledger_module, "_validate_delivery_cell_coverage_empirical_report", wraps=empirical._validate_emitted_report) as validator,
        ):
            report = ledger_module.compose_safety_evidence_ledger(NEW_REQUEST)
            self.assertEqual(validator.call_count, 1)
            encoded = ledger_module.encode_safety_evidence_ledger(report)
            self.assertEqual(len(encoded), 368454)
            self.assertEqual(hashlib.sha256(encoded).hexdigest(), "213578128ea12a94bdc1165e3c38fdcbec3de60ef7a68e59aea075e0ba54d4ff")
        document = copy.deepcopy(NATIVE["measured_document"]())
        document["scope_id"] = SCOPE
        report, raw = native_report(document)
        self.assertEqual(report["research_completeness"]["maximum_positive_claim"], empirical.MAXIMUM_POSITIVE_CLAIM)
        parsed_complete = ledger_module._parse_report_json(raw, "TEST-WAVE29-COMPLETE")
        complete_pin = {"path": "complete.json", "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
        with (
            mock.patch.object(empirical, "assess_delivery_cell_coverage_empirical_input", side_effect=AssertionError("public assessor invoked")),
            mock.patch.object(empirical, "encode_delivery_cell_coverage_empirical", side_effect=AssertionError("public encoder invoked")),
            mock.patch.object(ledger_module, "_validate_delivery_cell_coverage_empirical_report", wraps=empirical._validate_emitted_report) as validator,
        ):
            adapted = ledger_module._adapt_delivery_cell_coverage_empirical(
                "TEST-WAVE29-COMPLETE", parsed_complete, complete_pin, document["scope_id"], _raw_bytes=raw,
            )
            self.assertEqual(validator.call_count, 1)
            self.assertEqual(len(adapted["native_domains"]), 6)
            self.assertTrue(all(
                item["evidence_status"] == "measured_complete_for_research_evidence"
                for item in adapted["native_domains"]
            ))
            self.assertTrue(all(value is False for value in adapted["native_claim_flags"].values()))
            self.assertTrue(all(item["claim_supported"] is False for item in adapted["native_readiness"].values()))
            self.assertEqual(adapted["native_research_completeness"]["maximum_positive_claim"], "eligible_for_scoped_human_review")

    def test_forged_schema_identity_claim_and_native_mirror_rejections(self):
        demo_raw = NEW_ARTIFACT.read_bytes()
        parsed = ledger_module._parse_report_json(demo_raw, "TEST-WAVE29-FORGED")
        pin = {"path": "report.json", "bytes": len(demo_raw), "sha256": hashlib.sha256(demo_raw).hexdigest()}
        scope = parsed["scope_id"]
        for field, mutate, expected in (
            ("schema", lambda report: report.__setitem__("schema_id", ledger_module.DELIVERY_CELL_COVERAGE_EMPIRICAL_SCHEMA + "-forged"), "schema"),
            ("scope", lambda report: report.__setitem__("scope_id", "TEST-WAVE29-WRONG-SCOPE"), "scope_id"),
            ("analysis", lambda report: report.__setitem__("analysis_kind", "forged-analysis-kind"), "identity/nonclaims"),
            ("scope_key", lambda report: report.__setitem__("scope_key", "forged.scope.key"), "identity/nonclaims"),
            ("research_only", lambda report: report.__setitem__("research_only", False), "identity/nonclaims"),
            ("provenance", lambda report: report.__setitem__("scope_provenance", "authenticated"), "identity/nonclaims"),
            ("authenticated", lambda report: report.__setitem__("scope_authenticated", True), "identity/nonclaims"),
            ("nonclaims", lambda report: report.__setitem__("nonclaims", {}), "identity/nonclaims"),
            ("claim_flags", lambda report: report["claim_flags"].__setitem__(next(iter(report["claim_flags"])), True), "readiness"),
            ("maximum_claim", lambda report: report["research_completeness"].__setitem__("maximum_positive_claim", "clinical"), "readiness"),
        ):
            forged = copy.deepcopy(parsed)
            mutate(forged)
            with self.subTest(forged=field), mock.patch.object(
                ledger_module, "_validate_delivery_cell_coverage_empirical_report",
                side_effect=AssertionError("identity/raw must fail before native validator"),
            ):
                with self.assertRaisesRegex(ValueError, expected):
                    ledger_module._adapt_delivery_cell_coverage_empirical(
                        "TEST-WAVE29-FORGED-" + field, forged, pin, scope, _preflight_only=True, _raw_bytes=demo_raw,
                    )
        validator_cases = (
            (
                "resource_usage",
                lambda report: report["resource_usage"]["budget"].__setitem__(
                    "candidate_scopes", report["resource_usage"]["budget"]["candidate_scopes"] + 1,
                ),
                "inconsistent|invalid|resource",
            ),
            (
                "readiness",
                lambda report: report["readiness"]["anti_aging_established"].__setitem__("claim_supported", True),
                "inconsistent|invalid",
            ),
            (
                "gate",
                lambda report: report["evidence_gates"][empirical.D2].__setitem__("gate_passed_for_research_evidence", True),
                "inconsistent|invalid|gate",
            ),
            (
                "malformed_type",
                lambda report: report.__setitem__("observations", "forged-not-a-list"),
                "observations must be an array",
            ),
        )
        for field, mutate, expected in validator_cases:
            forged = copy.deepcopy(parsed)
            mutate(forged)
            with self.subTest(native_forged=field), mock.patch.object(
                ledger_module, "_validate_delivery_cell_coverage_empirical_report",
                wraps=empirical._validate_emitted_report,
            ) as validator:
                with self.assertRaisesRegex(ValueError, expected):
                    ledger_module._adapt_delivery_cell_coverage_empirical(
                        "TEST-WAVE29-NATIVE-FORGED-" + field, forged, pin, scope, _preflight_only=True, _raw_bytes=demo_raw,
                    )
                self.assertEqual(validator.call_count, 1)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "report.json").write_bytes(demo_raw)
            request = {
                "schema_id": ledger_module.INPUT_SCHEMA_ID,
                "ledger_id": "TEST-WAVE29-BAD-PIN",
                "reports": [{
                    "source_id": "TEST-WAVE29-BAD-PIN", "path": "report.json", "bytes": len(demo_raw),
                    "sha256": "0" * 64, "scope_id": scope,
                }],
                "claims": [{
                    "claim_id": "TEST-WAVE29-BAD-PIN", "claim_kind": "research_evidence_completeness",
                    "scope_id": scope, "requirements": [{"domain": empirical.D1}],
                }],
            }
            request_path = root / "request.json"
            request_path.write_text(json.dumps(request))
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                ledger_module.compose_safety_evidence_ledger(request_path)

    def test_all_31_artifact_request_and_13_composed_pins_unchanged_without_legacy_leakage(self):
        pre_wave29_artifact_request_pins = {
            "calibration.json": "e9c2321db31c112eca9b499bf7824860d4f850096e0a3d78925137bf546828f8",
            "chromatin_multiomic_empirical.json": "108f9eacf549265d397b01bd831f9b18761bae2712e240443c707f4f99f687ab",
            "clonal.json": "82b2c9a8d0c964e2362e370b4f4232cb1965a40bacbc982fb74fb81d71bca900",
            "clonal_spatial_empirical.json": "f82108b4c621b5702226181640dae464236b5a219598bcc72e7125a0ba51dc08",
            "combination_interaction_empirical.json": "caa28a358b7e4b206e17125b4da3741efa9af2aa46c241bbfb7359ea4a5eea0b",
            "combination_interaction_empirical_ledger_demo.json": "7c9b1d067f0dd81d1ff34f15c624d684ef8aa616148a07461542098967ee362e",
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
            "longevity_aging_empirical.json": "c66c966113e8dabfca5e55a7c26645a6bf8b76844e1fc830420bdffdbdc109e2",
            "request_longevity_aging.json": "e8c9537b434b77620df100cc31cd80761e73a8cf0458559524f9d97c90e26cde",
            "regenerative_repair_empirical.json": "b10067c0f0e8da21cae5b06b098d963fd3845a5bd06155448575fdfa79bc3bf4",
            "regenerative_repair_empirical_ledger_demo.json": "d0b6c51e917d56629211627c085eac5375fef0fdea2a7da20b0b303b995b710a",
            "genomic_instability_oncogenic_empirical.json": "87d846aedf217ed24807e9b5d620a1879cfb2c99c19e68c6e0c9973278ba084d",
            "genomic_instability_oncogenic_empirical_ledger_demo.json": "7e24c5a88ef7d735c0d0a767f928edd67f137bcbd641442a94f551c7aebb2fc5",
        }
        wave29_artifact_request_pins = {
            "delivery_cell_coverage_empirical.json": "3b5765c2d119609a03caa3c2ca7e649d5077b9aabf872dc5e898e7f5be1666da",
            "delivery_cell_coverage_empirical_ledger_demo.json": "cee852c8ac82f093d11841589c9a8de88b375d68f4c7db2c737c80dbbfc08315",
        }
        root_demo_names = {
            "combination_interaction_empirical_ledger_demo.json",
            "regenerative_repair_empirical_ledger_demo.json",
            "genomic_instability_oncogenic_empirical_ledger_demo.json",
            "delivery_cell_coverage_empirical_ledger_demo.json",
        }

        def pin_path(name):
            return REPO_ROOT / "examples" / name if name in root_demo_names else EXAMPLE_DIR / name

        self.assertEqual(len(pre_wave29_artifact_request_pins), 29)
        self.assertEqual(len(wave29_artifact_request_pins), 2)
        self.assertEqual(
            len(pre_wave29_artifact_request_pins) + len(wave29_artifact_request_pins),
            31,
        )
        for name, digest in pre_wave29_artifact_request_pins.items():
            path = pin_path(name)
            raw = path.read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(), digest, name)
            for vocabulary in (
                b"delivery_adapter",
                b"delivery_projected",
                ledger_module.DELIVERY_CELL_COVERAGE_EMPIRICAL_SCHEMA.encode("ascii"),
            ):
                self.assertNotIn(vocabulary, raw, name)
        for name, digest in wave29_artifact_request_pins.items():
            path = pin_path(name)
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), digest, name)
        pre_wave29_composed_pins = {
            "request.json": "ee91631f935e47c2722877b3bdfe7467bc09ecea72c13449d78aa2d02de358ac",
            "request_chromatin_multiomic.json": "69ed6d5f8eb50e6d0641c3f4f6d567fcb983a98d7eace7597c4796166f26b162",
            "request_organismal_function.json": "418cc80b58e6a38a8cc6b5feec22b995b8eaae2d9e83e7d7c76f21c23c00c71c",
            "request_pigmentation_empirical.json": "e1c97974a2f0bcb19fa61215cd9dd84c83dd87cb85f0d0747f7eae655e677c07",
            "request_organismal_exposure.json": "e9a59ae2e652d5f524af3382d846182e8d46913c8f674699785d31bc4dc2c374",
            "request_immune_pathology.json": "2b70e8526d9b15d5d813d41d9b905ba2f958c50194e2ae79ff09898b26fb3072",
            "request_reproductive_developmental.json": "4abec5bb42d125b7a927d041a21189751d0e632d298301afd884e70f1446dd64",
            "request_plant_regeneration_generational.json": "56dfa42fb950f968b7dc4fb8069b941c867088620b7fe1752918e75eeb15c0ea",
            "request_longevity_aging.json": "81eacf6ae1a4953694d5784b3df414554bba7dbe894a475ed09670833e032f5d",
            "combination_interaction_empirical_ledger_demo.json": "ded62d6daa7eb7f948f18fda1b4341d80a22412832a077ed413be5ade06ab879",
            "regenerative_repair_empirical_ledger_demo.json": "d699aa60a477db8921be7c7b1d60ac70dfcde7d94a1a67cf137507a41913d84e",
            "genomic_instability_oncogenic_empirical_ledger_demo.json": "8b00f8f519b59662e275003b6b79a56f1681bba49bf9438fffb22f9e90dc6579",
        }
        wave29_composed_pins = {
            "delivery_cell_coverage_empirical_ledger_demo.json": "213578128ea12a94bdc1165e3c38fdcbec3de60ef7a68e59aea075e0ba54d4ff",
        }
        self.assertEqual(len(pre_wave29_composed_pins), 12)
        self.assertEqual(len(wave29_composed_pins), 1)
        self.assertEqual(
            len(pre_wave29_composed_pins) + len(wave29_composed_pins),
            13,
        )
        forbidden = (
            b"delivery_adapter",
            b"delivery_projected",
            b"delivery_cell_coverage_joint_occurrence_gap",
            b"Delivery-cell coverage empirical intake",
            ledger_module.DELIVERY_CELL_COVERAGE_EMPIRICAL_SCHEMA.encode("ascii"),
        )
        for name, digest in pre_wave29_composed_pins.items():
            output = ledger_module.encode_safety_evidence_ledger(
                ledger_module.compose_safety_evidence_ledger(pin_path(name))
            )
            self.assertEqual(hashlib.sha256(output).hexdigest(), digest, name)
            for vocabulary in forbidden:
                self.assertNotIn(vocabulary, output, name)
        for name, digest in wave29_composed_pins.items():
            output = ledger_module.encode_safety_evidence_ledger(
                ledger_module.compose_safety_evidence_ledger(pin_path(name))
            )
            self.assertEqual(hashlib.sha256(output).hexdigest(), digest, name)
            self.assertIn(ledger_module.DELIVERY_CELL_COVERAGE_EMPIRICAL_SCHEMA.encode("ascii"), output)
            for vocabulary in (
                b"genomic_adapter",
                b"genomic_projected",
                b"genomic_instability_oncogenic_empirical",
                b"Genomic-instability/oncogenic empirical intake",
            ):
                self.assertNotIn(vocabulary, output, name)

    def test_complete_animal_human_all_six_domains_claims_and_exact_pointers(self):
        mirror_pairs = {
            "native_requirements": "requirements",
            "native_assays": "assays",
            "native_qc_records": "qc_records",
            "native_qc_assessments": "qc_assessments",
            "native_observations": "observations",
            "native_observation_assessments": "observation_assessments",
            "native_inventory_records": "inventory_records",
            "native_evidence_ledger": "evidence_ledger",
            "native_domain_summaries": "domain_summaries",
            "native_evidence_gates": "evidence_gates",
            "native_research_completeness": "research_completeness",
            "native_input_summary": "input_summary",
            "native_resource_usage": "resource_usage",
            "native_independence_accounting": "independence_accounting",
            "native_allocation_conservation": "allocation_conservation",
            "native_strata": "strata",
            "native_arms": "arms",
            "native_assignment_components": "assignment_components",
            "native_units": "units",
            "native_dataset_provenance": "dataset_provenance",
            "native_research_scope": "research_scope",
            "native_index_exposure": "index_exposure",
            "native_design_reporting_inventory": "design_reporting_inventory",
            "native_observational_design": "observational_design",
            "native_longitudinal_design": "longitudinal_design",
            "native_longitudinal_summary": "longitudinal_summary",
            "native_readiness": "readiness",
            "native_claim_flags": "claim_flags",
            "native_nonclaims": "nonclaims",
        }
        numeric_kinds = {
            "timepoint_ids", "coverage_fraction_ids", "minimum_region_fraction_ids",
            "quantile_level_ids", "quantile_value_ids", "region_coverage_fraction_ids",
            "observed_minimum_fraction_ids",
        }
        for label in ("animal", "human_observational", "human_interventional"):
            report, _raw, composed, _document = self.complete[label]
            source = composed["sources"][0]
            self.assertEqual(source["schema_id"], ledger_module.DELIVERY_CELL_COVERAGE_EMPIRICAL_SCHEMA)
            self.assertEqual(source["analysis_kind"], empirical.ANALYSIS_KIND)
            self.assertEqual(source["native_scope_key"], empirical.SCOPE_KEY)
            self.assertEqual(source["native_nonclaims"], empirical.NONCLAIMS)
            self.assertTrue(all(value is False for value in source["native_claim_flags"].values()))
            self.assertTrue(all(value is False for value in source["native_inference_boundaries"].values()))
            self.assertTrue(all(item["claim_supported"] is False for item in source["native_readiness"].values()))
            self.assertEqual(source["native_research_completeness"]["maximum_positive_claim"], "eligible_for_scoped_human_review")
            for source_key, report_key in mirror_pairs.items():
                self.assertEqual(source[source_key], report[report_key], f"{label}:{source_key}")
            self.assertEqual([item["domain"] for item in source["native_domains"]], list(DOMAINS))
            root = native_source_root(source)
            for domain_record in source["native_domains"]:
                domain = domain_record["domain"]
                self.assertEqual(domain_record["evidence_status"], "measured_complete_for_research_evidence")
                self.assertGreater(domain_record["native_selector_occurrence_count"], 0)
                self.assertEqual(
                    resolve_json_pointer({"evidence_gates": source["native_evidence_gates"]}, domain_record["json_pointer"]),
                    domain_record["native_gate_snapshot"],
                )
                self.assertEqual(domain_record["native_evidence_snapshot"]["native_evidence_ledger"], source["native_evidence_ledger"][domain])
                for kind, pointers in domain_record["native_identifier_pointers"].items():
                    self.assertIn(kind, SELECTORS)
                    for identifier, pointer in pointers.items():
                        resolved = resolve_json_pointer(root, pointer)
                        if kind in numeric_kinds:
                            expected = (
                                ledger_module._canonical_delivery_number(resolved)
                                if isinstance(resolved, Decimal) else str(resolved)
                            )
                            self.assertEqual(expected, identifier, f"{label}:{domain}:{kind}:{pointer}")
                        elif isinstance(resolved, list):
                            self.assertIn(identifier, resolved, f"{label}:{domain}:{kind}:{pointer}")
                        else:
                            self.assertEqual(str(resolved), identifier, f"{label}:{domain}:{kind}:{pointer}")
                for item in domain_record["native_identifier_statuses"]:
                    for kind, identifiers in item.get("native_identifier_ids", {}).items():
                        self.assertIn(kind, SELECTORS)
                    if item.get("occurrence_origin") == "native_observation_assessment":
                        context = item["native_occurrence_context"]
                        self.assertEqual(context["native_occurrence_pointer"], item["json_pointer"])
                        self.assertTrue(context["native_derived_occurrence_context_id"].startswith("observation_context:"))
                        expected_derived = ledger_module._delivery_context_id(
                            "observation_context",
                            {
                                "domain": context["scope"]["domain"],
                                "observation_id": context["scope"]["observation_id"],
                            },
                            source["sha256"],
                        )
                        self.assertEqual(context["native_derived_occurrence_context_id"], expected_derived)
                        for kind, overrides in item.get("native_identifier_pointer_overrides", {}).items():
                            for identifier, pointer in overrides.items():
                                resolved = resolve_json_pointer(root, pointer)
                                if kind in numeric_kinds:
                                    expected = (
                                        ledger_module._canonical_delivery_number(resolved)
                                        if isinstance(resolved, Decimal) else str(resolved)
                                    )
                                    self.assertEqual(expected, identifier)
                                elif isinstance(resolved, list):
                                    self.assertIn(identifier, resolved)
                                else:
                                    self.assertEqual(str(resolved), identifier)
            claims = {item["claim_kind"]: item for item in composed["claims"]}
            self.assertEqual(claims["research_evidence_completeness"]["status"], "eligible_for_scoped_human_review")
            self.assertEqual(claims["research_evidence_completeness"]["human_review_authorization"], "eligible_for_scoped_human_review_only")
            self.assertTrue(claims["research_evidence_completeness"]["claim_supported"])
            self.assertEqual(claims["biological_or_clinical"]["status"], "blocked_biological_or_clinical_nonclaim")
            self.assertFalse(claims["biological_or_clinical"]["claim_supported"])
            self.assertEqual(claims["biological_or_clinical"]["human_review_authorization"], "not_eligible")
            self.assertTrue(all(item["status"] == "satisfied_measured_complete" for item in composed["coverage"]))
            self.assertTrue(all(item["coverage_status"] == "measured_complete" for item in composed["coverage"]))
            readiness = composed["readiness"]
            self.assertFalse(readiness["confirmatory_biological_or_clinical_claim_allowed"])
            self.assertFalse(readiness["clinical_ready"])
            self.assertFalse(readiness["oncogenic_safety_established"])
            self.assertFalse(readiness["human_efficacy_established"])
            for code in empirical.NONCLAIMS:
                self.assertIn(code, readiness["nonclaim_codes"])
            self.assertEqual(source["native_research_completeness"]["maximum_positive_claim"], "eligible_for_scoped_human_review")

    def test_exact_selectors_canonical_empty_nonempty_and_unsupported_rejection(self):
        reports = [{
            "source_id": "TEST-SELECTORS", "path": "report.json", "bytes": 1,
            "sha256": "0" * 64, "scope_id": SCOPE,
        }]

        def request(requirement):
            return {
                "schema_id": ledger_module.INPUT_SCHEMA_ID,
                "ledger_id": "TEST-SELECTORS-LEDGER",
                "reports": reports,
                "claims": [{
                    "claim_id": "TEST-SELECTORS-CLAIM",
                    "claim_kind": "research_evidence_completeness",
                    "scope_id": SCOPE, "requirements": [requirement],
                }],
            }

        for domain in DOMAINS:
            canonical = ledger_module._canonical_request(request({"domain": domain}))
            requirement = canonical[2][0]["requirements"][0]
            for kind in SELECTORS:
                self.assertEqual(requirement[kind], [])
            self.assertEqual(requirement["axis_ids"], [])
            echoed = ledger_module._canonical_request(request(copy.deepcopy(requirement)))
            self.assertEqual(echoed[2][0]["requirements"][0], requirement)
        domain = empirical.D3
        nonempty_requirement = {"domain": domain}
        for kind in SELECTORS:
            nonempty_requirement[kind] = [f"TEST-{kind}"]
        canonical = ledger_module._canonical_request(request(nonempty_requirement))[2][0]["requirements"][0]
        for kind in SELECTORS:
            self.assertEqual(canonical[kind], [f"TEST-{kind}"])
        echoed = ledger_module._canonical_request(request(copy.deepcopy(canonical)))[2][0]["requirements"][0]
        self.assertEqual(echoed, canonical)
        self.assertEqual(
            ledger_module._canonical_request(request({"domain": domain, "region_ids": ["TEST-REGION"], "locus_ids": ["TEST-LOCUS"], "axis_ids": []}))[2][0]["requirements"][0]["region_ids"],
            ["TEST-REGION"],
        )
        with self.assertRaisesRegex(
            ValueError,
            rf"claims\[0\]\.requirements\[0\]\.axis_ids is not supported for domain {domain} \(delivery-coverage empirical\); supported only for ",
        ):
            ledger_module._canonical_request(request({"domain": domain, "axis_ids": ["TEST-AXIS"]}))
        for unsupported in (
            "feature_ids", "clone_ids", "lesion_class_ids", "mutation_class_ids",
            "lineage_ids", "late_risk_set_ids", "terminal_disposition_mirror_ids",
            "parent_ids", "offspring_ids", "antigen_ids", "analyte_ids",
        ):
            with self.subTest(unsupported=unsupported):
                with self.assertRaisesRegex(
                    ValueError,
                    rf"claims\[0\]\.requirements\[0\]\.{unsupported} is not supported for domain {domain} \(delivery-coverage empirical\); supported only for ",
                ):
                    ledger_module._canonical_request(request({"domain": domain, unsupported: ["TEST-UNSUPPORTED"]}))
        legacy_selector_names = {
            "clone_ids", "lesion_class_ids", "mutation_class_ids", "lineage_ids",
            "late_risk_set_ids", "terminal_disposition_mirror_ids",
            "post_discontinuation_mirror_ids", "parent_ids", "offspring_ids",
            "feature_ids", "antigen_ids", "analyte_ids", "outcome_ids", "organ_ids",
        }
        self.assertTrue(legacy_selector_names.isdisjoint(SELECTORS))
        source = self.complete_animal_source()
        scope = source["scope_id"]
        occurrences_by_kind = {}
        for domain_name, item in self.all_occurrences(source):
            for kind, values in item.get("native_identifier_ids", {}).items():
                for value in values:
                    occurrences_by_kind.setdefault(kind, (domain_name, value))
        self.assertTrue(occurrences_by_kind)
        for kind in SELECTORS:
            if kind not in occurrences_by_kind:
                continue
            with self.subTest(selector=kind):
                domain_name, value = occurrences_by_kind[kind]
                coverage = coverage_for([source], canonical_requirement(domain_name, scope, **{kind: [value]}))
                self.assertEqual(coverage["status"], "satisfied_measured_complete", kind)
                self.assertEqual(coverage["coverage_status"], "measured_complete", kind)

    def test_selector_state_conjunction_no_cross_occurrence_or_source_stitching(self):
        source = self.complete_animal_source()
        scope = source["scope_id"]
        d2 = [
            item for domain, item in self.eligible_occurrences(source)
            if domain == empirical.D2
        ]
        first_id = d2[0]["native_identifier_ids"]["observation_ids"][0]
        second_id = next(
            item["native_identifier_ids"]["observation_ids"][0]
            for item in d2[1:]
            if item["native_identifier_ids"]["observation_ids"][0] != first_id
        )
        coverage = coverage_for(
            [source], canonical_requirement(empirical.D2, scope, observation_ids=[first_id, second_id]),
        )
        self.assertEqual(coverage["status"], "blocked_missing")
        self.assertEqual(coverage["coverage_status"], "missing")
        self.assertIn("delivery_cell_coverage_joint_occurrence_gap", coverage["blocking_codes"])
        qualified = coverage_for(
            [source], canonical_requirement(empirical.D2, scope, observation_ids=[first_id]),
        )
        self.assertEqual(qualified["status"], "satisfied_measured_complete")
        first_occurrence = next(item for item in d2 if item["native_identifier_ids"]["observation_ids"][0] == first_id)
        unit_requirement = canonical_requirement(
            empirical.D2, scope, observation_ids=[first_id],
            unit_ids=first_occurrence["native_identifier_ids"].get("unit_ids", []),
        )
        self.assertEqual(coverage_for([source], unit_requirement)["status"], "satisfied_measured_complete")
        d6 = [item for domain, item in self.eligible_occurrences(source) if domain == empirical.D6]
        pair = None
        for left_index, left in enumerate(d6):
            left_times = set(left["native_identifier_ids"].get("timepoint_ids", ()))
            for right in d6[left_index + 1:]:
                right_times = set(right["native_identifier_ids"].get("timepoint_ids", ()))
                shared = left_times & right_times
                differing = sorted(
                    (left_times - shared) | (right_times - shared),
                )
                if len(differing) >= 2:
                    left_only = sorted(left_times - right_times)
                    right_only = sorted(right_times - left_times)
                    if left_only and right_only:
                        pair = (left_only[0], right_only[0])
                        break
            if pair is not None:
                break
        if pair is not None:
            time_coverage = coverage_for(
                [source], canonical_requirement(empirical.D6, scope, timepoint_ids=list(pair)),
            )
            self.assertEqual(time_coverage["status"], "blocked_missing")
            self.assertIn("delivery_cell_coverage_joint_occurrence_gap", time_coverage["blocking_codes"])
        composed = compose_sources(
            [("TEST-WAVE29-SOURCE-A", self.complete["animal"][1]), ("TEST-WAVE29-SOURCE-B", self.complete["animal"][1])],
            scope, [{"domain": domain} for domain in DOMAINS],
        )
        self.assertTrue(composed["conflicts"])
        self.assertTrue(all(item["status"] == "blocked_ambiguous" for item in composed["coverage"]))
        self.assertTrue(all(item["coverage_status"] == "conflicting" for item in composed["coverage"]))
        demo_source = self.adapted_source(NEW_ARTIFACT.read_bytes(), "TEST-WAVE29-DEMO-STITCH")
        demo_inventory = demo_source["native_identifier_inventory"]["inventory_ids"][0]
        cross_source = coverage_for(
            [demo_source, source],
            canonical_requirement(empirical.D1, scope, observation_ids=[first_id], inventory_ids=[demo_inventory]),
        )
        self.assertEqual(cross_source["status"], "blocked_missing")
        self.assertIn("delivery_cell_coverage_joint_occurrence_gap", cross_source["blocking_codes"])

    def test_missing_id_backfill_qc_only_and_model_synthetic_state_visibility(self):
        animal_report, animal_raw, animal_composed, animal_document = self.complete["animal"]
        source = animal_composed["sources"][0]
        scope = source["scope_id"]
        # Remove all D4 observations so every D4 requirement, assay, QC, and unit is backfill-only.
        backfill_document = copy.deepcopy(animal_document)
        backfill_document["observations"] = [
            item for item in backfill_document["observations"] if item["domain"] != empirical.D4
        ]
        backfill_report, backfill_raw = native_report(backfill_document)
        backfill_source = self.adapted_source(backfill_raw, "TEST-WAVE29-BACKFILL")
        backfill_domain = next(item for item in backfill_source["native_domains"] if item["domain"] == empirical.D4)
        self.assertEqual(backfill_domain["native_selector_occurrence_count"], 0)
        d4_requirement = next(item for item in backfill_report["requirements"] if item["domain"] == empirical.D4)
        d4_qc = next(item for item in backfill_report["qc_records"] if item["requirement_id"] == d4_requirement["requirement_id"])
        statuses = {
            (item["id_kind"], item["id"]): item for item in backfill_domain["native_identifier_statuses"]
        }
        qc_status = statuses[("qc_id", d4_qc["qc_id"])]
        self.assertEqual(qc_status["status"], "not_assessed")
        self.assertFalse(qc_status["coverage_eligible"])
        self.assertEqual(qc_status["occurrence_origin"], "native_registry_backfill")
        self.assertIn("delivery_qc_only_not_measurement", qc_status["coverage_ineligibility_codes"])
        self.assertIn(("assay_id", d4_requirement["assay_id"]), statuses)
        self.assertIn(("requirement_id", d4_requirement["requirement_id"]), statuses)
        self.assertIn("delivery_assay_qc_only_not_measurement",
                      statuses[("assay_id", d4_requirement["assay_id"])]["coverage_ineligibility_codes"])
        self.assertIn("delivery_requirement_id_not_observed",
                      statuses[("requirement_id", d4_requirement["requirement_id"])]["coverage_ineligibility_codes"])
        unit_statuses = {item["id"]: item for item in backfill_domain["native_identifier_statuses"] if item["id_kind"] == "unit_id"}
        self.assertTrue(set(unit_statuses).issubset({item["unit_id"] for item in animal_report["units"]}))
        if animal_report["units"][0]["unit_id"] in unit_statuses:
            self.assertIn("delivery_unit_id_not_observed", unit_statuses[animal_report["units"][0]["unit_id"]]["coverage_ineligibility_codes"])
        backfill_coverage = coverage_for(
            [backfill_source], canonical_requirement(empirical.D4, scope, qc_ids=[d4_qc["qc_id"]]),
        )
        self.assertEqual(backfill_coverage["status"], "blocked_missing")
        self.assertEqual(backfill_coverage["coverage_status"], "not_assessed")
        self.assertIn("delivery_qc_only_not_measurement", backfill_coverage["blocking_codes"])
        self.assertIn("native_identifier_not_assessed", backfill_coverage["blocking_codes"])
        # Demo inventory-only context backfills are visible and ineligible.
        demo_source = self.adapted_source(NEW_ARTIFACT.read_bytes(), "TEST-WAVE29-DEMO-BACKFILL")
        for domain_record in demo_source["native_domains"]:
            statuses = {
                (item["id_kind"], item["id"]): item for item in domain_record["native_identifier_statuses"]
            }
            self.assertIn(("inventory_id", demo_source["native_identifier_inventory"]["inventory_ids"][0]), statuses)
            inventory_status = statuses[("inventory_id", demo_source["native_identifier_inventory"]["inventory_ids"][0])]
            self.assertEqual(inventory_status["status"], "not_assessed")
            self.assertFalse(inventory_status["coverage_eligible"])
            self.assertIn("delivery_inventory_id_not_observed", inventory_status["coverage_ineligibility_codes"])
        # State visibility mutations: bounded, unknown, not_assessed, synthetic, derived, model, qc_only, proxy, inferred.
        document = copy.deepcopy(animal_document)
        d2_observations = NATIVE["observations_for"](
            document, empirical.D2, "target_cell_reach_primary_time", arm_id="TEST-ARM-TREATED-1",
        )
        bounded = d2_observations[0]
        bounded.update({"detection_status": "below_lod", "reached_count": None, "native_value": None, "lod": Decimal("0.01")})
        for item in d2_observations[1:]:
            item.update({"detection_status": "below_lod", "reached_count": None, "native_value": None})
        d2_all = NATIVE["observations_for"](document, empirical.D2, "target_cell_reach_primary_time", arm_id="TEST-ARM-TREATED-1")
        unknown = d2_all[0]
        unknown.update({
            "status": "unknown", "status_reason": "TEST-WAVE29-UNKNOWN", "detection_status": "unknown",
            "native_value": None, "native_text": None, "target_count": None, "reached_count": None,
        })
        not_assessed = d2_all[1]
        not_assessed.update({
            "status": "not_assessed", "status_reason": "TEST-WAVE29-NOT-ASSESSED", "detection_status": "unknown",
            "native_value": None, "native_text": None, "target_count": None, "reached_count": None,
        })
        d3_measured = [item for item in document["observations"] if item["domain"] == empirical.D3 and item["status"] == "measured"]
        state_ids = {}
        for kind, observation in zip(
            ("synthetic", "derived", "model", "qc_only", "proxy", "inferred"), d3_measured,
        ):
            observation["provenance"]["record_kind"] = kind
            state_ids[kind] = observation["observation_id"]
        state_report, state_raw = native_report(document)
        state_source = self.adapted_source(state_raw, "TEST-WAVE29-STATES")
        occurrences = {}
        for _domain_name, item in self.all_occurrences(state_source):
            observation_id = item["native_identifier_ids"].get("observation_ids", [None])[0]
            if observation_id is not None:
                occurrences[observation_id] = item
        expectations = {
            bounded["observation_id"]: ("measured_bound_declared", True, "measured_complete", "satisfied_measured_complete", None),
            unknown["observation_id"]: ("unknown", False, "insufficient", "blocked_unevaluable", "native_identifier_status_not_measured"),
            not_assessed["observation_id"]: ("not_assessed", False, "not_assessed", "blocked_missing", "native_identifier_not_assessed"),
            state_ids["synthetic"]: ("synthetic_declared", False, "synthetic", "blocked_synthetic", "native_identifier_synthetic"),
            state_ids["derived"]: ("derived_only_declared", False, "inferred", "blocked_unevaluable", "native_identifier_derived_only"),
            state_ids["model"]: ("model_only_declared", False, "synthetic", "blocked_synthetic", "native_identifier_model_only"),
            state_ids["qc_only"]: ("qc_only_declared", False, "inferred", "blocked_insufficient", "native_identifier_qc_only"),
            state_ids["proxy"]: ("proxy_only_declared", False, "inferred", "blocked_unevaluable", "native_identifier_proxy_only"),
            state_ids["inferred"]: ("inferred_only", False, "inferred", "blocked_unevaluable", "native_identifier_inferred_only"),
        }
        for observation_id, (native_status, eligible, coverage_status, expected_status, expected_code) in expectations.items():
            occurrence = occurrences[observation_id]
            self.assertEqual(occurrence["status"], native_status, observation_id)
            self.assertEqual(occurrence["coverage_eligible"], eligible, observation_id)
            self.assertEqual(occurrence["coverage_status"], coverage_status, observation_id)
            domain_name = occurrence["native_occurrence_context"]["scope"]["domain"]
            state_coverage = coverage_for(
                [state_source], canonical_requirement(domain_name, scope, observation_ids=[observation_id]),
            )
            self.assertEqual(state_coverage["status"], expected_status, observation_id)
            if expected_code is not None:
                self.assertIn(expected_code, state_coverage["blocking_codes"], observation_id)
            research_claim = finalize_claim("research_evidence_completeness", scope, [state_coverage])
            biological_claim = finalize_claim("biological_or_clinical", scope, [state_coverage])
            self.assertEqual(biological_claim["status"], "blocked_biological_or_clinical_nonclaim")
            self.assertFalse(biological_claim["claim_supported"])
            if eligible:
                self.assertEqual(research_claim["status"], "eligible_for_scoped_human_review")
                self.assertTrue(research_claim["claim_supported"])
            else:
                self.assertNotEqual(research_claim["status"], "eligible_for_scoped_human_review")
                self.assertFalse(research_claim["claim_supported"])
        # Dataset/model class state remains visible and ineligible for positive review.
        model_document = copy.deepcopy(animal_document)
        model_document["model_class"] = "model_only"
        model_document["design_class"] = "model_only"
        model_document["unit_kind"] = "model"
        model_report, model_raw = native_report(model_document)
        model_source = self.adapted_source(model_raw, "TEST-WAVE29-MODEL")
        self.assertIn("model_only", model_source["native_identifier_inventory"]["model_class_ids"])
        self.assertTrue(all(item["evidence_status"] == "ineligible" for item in model_source["native_domains"]))
        model_coverage = coverage_for(
            [model_source], canonical_requirement(empirical.D1, scope),
        )
        self.assertEqual(model_coverage["status"], "blocked_insufficient")
        self.assertEqual(model_coverage["coverage_status"], "insufficient")
        research_claim = finalize_claim("research_evidence_completeness", scope, [model_coverage])
        self.assertNotEqual(research_claim["status"], "eligible_for_scoped_human_review")

    def test_private_validator_once_across_accounting_preflight_materialization(self):
        animal_report, animal_raw, animal_composed, _document = self.complete["animal"]
        parsed = ledger_module._parse_report_json(animal_raw, "TEST-WAVE29-PHASES")
        pin = {"path": "animal.json", "bytes": len(animal_raw), "sha256": hashlib.sha256(animal_raw).hexdigest()}
        scope = animal_composed["sources"][0]["scope_id"]
        with (
            mock.patch.object(empirical, "assess_delivery_cell_coverage_empirical_input", side_effect=AssertionError("public assessor invoked")),
            mock.patch.object(empirical, "encode_delivery_cell_coverage_empirical", side_effect=AssertionError("public encoder invoked")),
            mock.patch.object(ledger_module, "_validate_delivery_cell_coverage_empirical_report", wraps=empirical._validate_emitted_report) as validator,
        ):
            accounting = ledger_module._adapt_delivery_cell_coverage_empirical(
                "TEST-WAVE29-PHASES", parsed, pin, scope, _preflight_only=True, _accounting_only=True, _raw_bytes=animal_raw,
            )
            self.assertEqual(validator.call_count, 1)
            self.assertTrue(accounting["accounting_only"])
            preflight = ledger_module._adapt_delivery_cell_coverage_empirical(
                "TEST-WAVE29-PHASES", parsed, pin, scope, _preflight_only=True, _cached_plan=accounting, _raw_bytes=animal_raw,
            )
            self.assertEqual(validator.call_count, 2)
            self.assertFalse(accounting["accounting_only"])
            self.assertEqual(len(preflight["domains"]), 6)
            materialized = ledger_module._adapt_delivery_cell_coverage_empirical(
                "TEST-WAVE29-PHASES", parsed, pin, scope, _cached_plan=accounting, _raw_bytes=animal_raw,
            )
            self.assertEqual(validator.call_count, 3)
            self.assertEqual(len(materialized["native_domains"]), 6)
            self.assertTrue(all(value is False for value in materialized["native_claim_flags"].values()))
            self.assertTrue(all(item["evidence_status"] == "measured_complete_for_research_evidence" for item in materialized["native_domains"]))

    def test_cached_delivery_plan_binding_report_pin_and_independent_forgery(self):
        demo_raw = NEW_ARTIFACT.read_bytes()
        demo_parsed = ledger_module._parse_report_json(demo_raw, "TEST-WAVE29-BIND-DEMO")
        demo_pin = {
            "path": "report.json", "bytes": len(demo_raw),
            "sha256": hashlib.sha256(demo_raw).hexdigest(),
        }
        scope = demo_parsed["scope_id"]
        accounting = ledger_module._adapt_delivery_cell_coverage_empirical(
            "TEST-WAVE29-BIND", demo_parsed, demo_pin, scope, _raw_bytes=demo_raw,
            _preflight_only=True, _accounting_only=True,
        )
        forged_report_plan = copy.deepcopy(accounting)
        forged_report_plan["native_report"]["evidence_gates"][empirical.D1][
            "gate_passed_for_research_evidence"
        ] = True
        forged_report_plan["native_report"]["research_completeness"][
            "maximum_positive_claim"
        ] = "clinical_ready"
        with self.assertRaisesRegex(ValueError, "claim ceiling|native_report|inconsistent"):
            ledger_module._adapt_delivery_cell_coverage_empirical(
                "TEST-WAVE29-BIND", demo_parsed, demo_pin, scope, _raw_bytes=demo_raw,
                _cached_plan=forged_report_plan,
            )
        forged_gate_plan = copy.deepcopy(accounting)
        forged_gate_plan["native_report"]["evidence_gates"][empirical.D1][
            "gate_passed_for_research_evidence"
        ] = True
        with self.assertRaisesRegex(ValueError, "native_report does not match"):
            ledger_module._adapt_delivery_cell_coverage_empirical(
                "TEST-WAVE29-BIND", demo_parsed, demo_pin, scope, _raw_bytes=demo_raw,
                _cached_plan=forged_gate_plan,
            )

        alias_parsed = copy.deepcopy(demo_parsed)
        alias_accounting = ledger_module._adapt_delivery_cell_coverage_empirical(
            "TEST-WAVE29-ALIAS", alias_parsed, demo_pin, scope, _raw_bytes=demo_raw,
            _preflight_only=True, _accounting_only=True,
        )
        alias_full = ledger_module._adapt_delivery_cell_coverage_empirical(
            "TEST-WAVE29-ALIAS", alias_parsed, demo_pin, scope, _raw_bytes=demo_raw,
            _preflight_only=True, _cached_plan=alias_accounting,
        )
        alias_parsed["evidence_gates"][empirical.D1]["gate_passed_for_research_evidence"] = True
        alias_parsed["research_completeness"]["maximum_positive_claim"] = "clinical_ready"
        with self.assertRaisesRegex(ValueError, "native_report does not match"):
            ledger_module._adapt_delivery_cell_coverage_empirical(
                "TEST-WAVE29-ALIAS", alias_parsed, demo_pin, scope, _raw_bytes=demo_raw,
                _cached_plan=alias_full,
            )

        full = ledger_module._adapt_delivery_cell_coverage_empirical(
            "TEST-WAVE29-BIND", demo_parsed, demo_pin, scope, _raw_bytes=demo_raw,
            _preflight_only=True, _cached_plan=copy.deepcopy(accounting),
        )
        independent_forged = copy.deepcopy(demo_parsed)
        independent_forged["independent_forged_field"] = {"forged": True}
        independent_from_bound = copy.deepcopy(full)
        independent_from_bound["native_report"] = copy.deepcopy(independent_forged)
        with self.assertRaisesRegex(ValueError, "native_report|inconsistent"):
            ledger_module._adapt_delivery_cell_coverage_empirical(
                "TEST-WAVE29-BIND", independent_forged, demo_pin, scope, _raw_bytes=demo_raw,
                _cached_plan=independent_from_bound,
            )
        independent_from_legacy = copy.deepcopy(full)
        independent_from_legacy.pop(ledger_module.DELIVERY_PLAN_BINDING_FIELD)
        independent_from_legacy["native_report"] = copy.deepcopy(independent_forged)
        with self.assertRaisesRegex(ValueError, "delivery-coverage native identities.*inconsistent"):
            ledger_module._adapt_delivery_cell_coverage_empirical(
                "TEST-WAVE29-BIND", independent_forged, demo_pin, scope, _raw_bytes=demo_raw,
                _cached_plan=independent_from_legacy,
            )

        animal_report, animal_raw, animal_composed, _document = self.complete["animal"]
        animal_parsed = ledger_module._parse_report_json(animal_raw, "TEST-WAVE29-BIND-PIN")
        animal_scope = animal_composed["sources"][0]["scope_id"]
        shared_pin = {
            "path": "animal.json", "bytes": len(animal_raw),
            "sha256": hashlib.sha256(animal_raw).hexdigest(),
        }
        baseline = ledger_module._adapt_delivery_cell_coverage_empirical(
            "TEST-WAVE29-BIND-PIN", animal_parsed, shared_pin, animal_scope, _raw_bytes=animal_raw,
        )
        shared_accounting = ledger_module._adapt_delivery_cell_coverage_empirical(
            "TEST-WAVE29-BIND-PIN", animal_parsed, shared_pin, animal_scope, _raw_bytes=animal_raw,
            _preflight_only=True, _accounting_only=True,
        )
        original_pin = copy.deepcopy(shared_pin)
        shared_pin["bytes"] = 1
        shared_pin["sha256"] = "f" * 64
        with self.assertRaisesRegex(ValueError, "pin does not match"):
            ledger_module._adapt_delivery_cell_coverage_empirical(
                "TEST-WAVE29-BIND-PIN", animal_parsed, shared_pin, animal_scope, _raw_bytes=animal_raw,
                _preflight_only=True, _cached_plan=shared_accounting,
            )
        via_snapshot_pin = ledger_module._adapt_delivery_cell_coverage_empirical(
            "TEST-WAVE29-BIND-PIN", animal_parsed, shared_accounting["pin"], animal_scope, _raw_bytes=animal_raw,
            _preflight_only=True, _cached_plan=shared_accounting,
        )
        self.assertEqual(via_snapshot_pin["pin"], original_pin)
        materialized = ledger_module._adapt_delivery_cell_coverage_empirical(
            "TEST-WAVE29-BIND-PIN", animal_parsed, shared_accounting["pin"], animal_scope, _raw_bytes=animal_raw,
            _cached_plan=shared_accounting,
        )
        self.assertEqual(materialized["bytes"], original_pin["bytes"])
        self.assertEqual(materialized["sha256"], original_pin["sha256"])
        self.assertEqual(
            ledger_module._canonical_delivery_json(materialized),
            ledger_module._canonical_delivery_json(baseline),
        )
        for label, mutate in (
            ("bytes", lambda pin: pin.__setitem__("bytes", 1)),
            ("sha", lambda pin: pin.__setitem__("sha256", "f" * 64)),
            ("path", lambda pin: pin.__setitem__("path", "other.json")),
            ("extra", lambda pin: pin.__setitem__("forged_metadata", "x")),
        ):
            with self.subTest(pin_tamper=label):
                tampered_plan = copy.deepcopy(shared_accounting)
                mutate(tampered_plan["pin"])
                with self.assertRaisesRegex(ValueError, "pin does not match"):
                    ledger_module._adapt_delivery_cell_coverage_empirical(
                        "TEST-WAVE29-BIND-PIN", animal_parsed, original_pin, animal_scope, _raw_bytes=animal_raw,
                        _cached_plan=tampered_plan,
                    )
                with self.assertRaisesRegex(ValueError, "pin does not match"):
                    ledger_module._adapt_delivery_cell_coverage_empirical(
                        "TEST-WAVE29-BIND-PIN", animal_parsed, tampered_plan["pin"], animal_scope, _raw_bytes=animal_raw,
                        _cached_plan=tampered_plan,
                    )

    def test_cached_delivery_plan_coherent_snapshot_rewrites_and_pin_recomputation(self):
        demo_raw = NEW_ARTIFACT.read_bytes()
        demo_parsed = ledger_module._parse_report_json(demo_raw, "TEST-WAVE29-COHERENT-DEMO")
        demo_pin = {
            "path": "report.json", "bytes": len(demo_raw),
            "sha256": hashlib.sha256(demo_raw).hexdigest(),
        }
        scope = demo_parsed["scope_id"]
        accounting = ledger_module._adapt_delivery_cell_coverage_empirical(
            "TEST-WAVE29-COHERENT", demo_parsed, demo_pin, scope, _raw_bytes=demo_raw,
            _preflight_only=True, _accounting_only=True,
        )
        full = ledger_module._adapt_delivery_cell_coverage_empirical(
            "TEST-WAVE29-COHERENT", demo_parsed, demo_pin, scope, _raw_bytes=demo_raw,
            _preflight_only=True, _cached_plan=copy.deepcopy(accounting),
        )

        def canonical_pin(report):
            raw = ledger_module._canonical_delivery_json(report) + b"\n"
            return {
                "path": "report.json", "bytes": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest(),
            }

        def canonical_raw(report):
            return ledger_module._canonical_delivery_json(report) + b"\n"

        def coherent_plan(base, report, pin):
            plan = copy.deepcopy(base)
            plan["native_report"] = copy.deepcopy(report)
            plan["pin"] = copy.deepcopy(pin)
            binding = plan.get(ledger_module.DELIVERY_PLAN_BINDING_FIELD)
            self.assertIsInstance(binding, dict)
            binding["native_report"] = copy.deepcopy(report)
            binding["pin"] = copy.deepcopy(pin)
            return plan

        control = ledger_module._adapt_delivery_cell_coverage_empirical(
            "TEST-WAVE29-COHERENT", demo_parsed, demo_pin, scope, _raw_bytes=demo_raw,
            _cached_plan=copy.deepcopy(full),
        )
        self.assertEqual(control["bytes"], demo_pin["bytes"])
        self.assertEqual(control["sha256"], demo_pin["sha256"])

        extra_report = copy.deepcopy(demo_parsed)
        extra_report["forged_extra_field"] = {"forged": True}
        extra_raw = canonical_raw(extra_report)
        extra_pin = canonical_pin(extra_report)
        extra_plan = coherent_plan(full, extra_report, extra_pin)
        for preflight in (True, False):
            with self.subTest(rewrite="extra_field", preflight=preflight):
                with self.assertRaisesRegex(ValueError, "native identities|inconsistent"):
                    ledger_module._adapt_delivery_cell_coverage_empirical(
                        "TEST-WAVE29-COHERENT", extra_report, extra_pin, scope, _raw_bytes=extra_raw,
                        _preflight_only=preflight, _cached_plan=copy.deepcopy(extra_plan),
                    )

        claim_report = copy.deepcopy(demo_parsed)
        claim_report["evidence_gates"][empirical.D1]["gate_passed_for_research_evidence"] = True
        claim_report["research_completeness"]["maximum_positive_claim"] = "clinical_ready"
        claim_raw = canonical_raw(claim_report)
        claim_pin = canonical_pin(claim_report)
        claim_plan = coherent_plan(full, claim_report, claim_pin)
        for preflight in (True, False):
            with self.subTest(rewrite="claim_and_gate", preflight=preflight):
                with self.assertRaisesRegex(ValueError, "claim|readiness|inconsistent|native"):
                    ledger_module._adapt_delivery_cell_coverage_empirical(
                        "TEST-WAVE29-COHERENT", claim_report, claim_pin, scope, _raw_bytes=claim_raw,
                        _preflight_only=preflight, _cached_plan=copy.deepcopy(claim_plan),
                    )

        for label, forged_pin in (
            ("bytes_only", {"path": "report.json", "bytes": 1, "sha256": demo_pin["sha256"]}),
            ("sha_only", {"path": "report.json", "bytes": demo_pin["bytes"], "sha256": "f" * 64}),
            ("all_copy", {"path": "report.json", "bytes": 1, "sha256": "f" * 64}),
        ):
            pin_plan = coherent_plan(full, demo_parsed, forged_pin)
            for preflight in (True, False):
                with self.subTest(pin_forge=label, preflight=preflight):
                    with self.assertRaisesRegex(ValueError, "pin does not match raw report source bytes"):
                        ledger_module._adapt_delivery_cell_coverage_empirical(
                            "TEST-WAVE29-COHERENT", demo_parsed, forged_pin, scope, _raw_bytes=demo_raw,
                            _preflight_only=preflight, _cached_plan=copy.deepcopy(pin_plan),
                        )

        animal_report, animal_raw, animal_composed, _document = self.complete["animal"]
        animal_parsed = ledger_module._parse_report_json(animal_raw, "TEST-WAVE29-COHERENT-ANIMAL")
        animal_scope = animal_composed["sources"][0]["scope_id"]
        animal_pin = {
            "path": "animal.json", "bytes": len(animal_raw),
            "sha256": hashlib.sha256(animal_raw).hexdigest(),
        }
        animal_accounting = ledger_module._adapt_delivery_cell_coverage_empirical(
            "TEST-WAVE29-COHERENT-ANIMAL", animal_parsed, animal_pin, animal_scope, _raw_bytes=animal_raw,
            _preflight_only=True, _accounting_only=True,
        )
        animal_plan = ledger_module._adapt_delivery_cell_coverage_empirical(
            "TEST-WAVE29-COHERENT-ANIMAL", animal_parsed, animal_pin, animal_scope, _raw_bytes=animal_raw,
            _preflight_only=True, _cached_plan=copy.deepcopy(animal_accounting),
        )
        animal_materialized = ledger_module._adapt_delivery_cell_coverage_empirical(
            "TEST-WAVE29-COHERENT-ANIMAL", animal_parsed, animal_pin, animal_scope, _raw_bytes=animal_raw,
            _cached_plan=copy.deepcopy(animal_plan),
        )
        self.assertEqual(animal_materialized["bytes"], animal_pin["bytes"])
        self.assertEqual(animal_materialized["sha256"], animal_pin["sha256"])
        self.assertEqual(
            animal_materialized["delivery_adapter_resource_usage"]["source_bytes"]["used"],
            animal_pin["bytes"],
        )
        contexts = [
            status["native_occurrence_context"]
            for domain in animal_materialized["native_domains"]
            for status in domain["native_identifier_statuses"]
            if status.get("native_occurrence_context") is not None
        ]
        self.assertTrue(contexts)
        context = contexts[0]
        expected_context_id = ledger_module._delivery_context_id(
            "observation_context",
            {
                "domain": context["native_observation"]["domain"],
                "observation_id": context["native_observation"]["observation_id"],
            },
            animal_pin["sha256"],
        )
        self.assertEqual(
            context["native_derived_occurrence_context_id"],
            expected_context_id,
        )

    def test_formatted_raw_source_pins_compose_and_drive_digest_namespace(self):
        base_raw = NEW_ARTIFACT.read_bytes()
        base_object = json.loads(base_raw)
        scope = base_object["scope_id"]

        def reverse_object_keys(value):
            if isinstance(value, dict):
                return {
                    key: reverse_object_keys(value[key])
                    for key in reversed(tuple(value))
                }
            if isinstance(value, list):
                return [reverse_object_keys(item) for item in value]
            return value

        variants = (
            ("extra_newline", base_raw + b"\n"),
            ("trailing_space", base_raw + b" "),
            ("pretty_json", json.dumps(base_object, indent=2, ensure_ascii=False).encode("utf-8") + b"\n"),
            (
                "compact_reversed_keys",
                json.dumps(
                    reverse_object_keys(base_object),
                    separators=(",", ":"),
                    ensure_ascii=False,
                ).encode("utf-8"),
            ),
        )
        base_digest = hashlib.sha256(base_raw).hexdigest()
        for label, raw in variants:
            with self.subTest(raw_format=label):
                self.assertNotEqual(raw, base_raw)
                raw_pin = {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
                self.assertNotEqual(raw_pin["sha256"], base_digest)
                composed = compose_single(
                    raw, scope, [{"domain": domain} for domain in DOMAINS],
                    source_id=f"TEST-WAVE29-FORMAT-{label.upper()}",
                )
                source = composed["sources"][0]
                self.assertEqual(source["bytes"], raw_pin["bytes"])
                self.assertEqual(source["sha256"], raw_pin["sha256"])
                self.assertEqual(
                    source["delivery_adapter_resource_usage"]["source_bytes"]["used"],
                    raw_pin["bytes"],
                )
                self.assertEqual(
                    source["delivery_adapter_resource_usage"]["source_bytes"]["limit"],
                    ledger_module.MAX_DELIVERY_SOURCE_BYTES,
                )

        animal_report, animal_raw, animal_composed, _document = self.complete["animal"]
        raw = animal_raw + b"\n"
        raw_sha256 = hashlib.sha256(raw).hexdigest()
        self.assertNotEqual(raw_sha256, hashlib.sha256(animal_raw).hexdigest())
        source = self.adapted_source(raw, "TEST-WAVE29-FORMAT-ANIMAL")
        self.assertEqual(source["bytes"], len(raw))
        self.assertEqual(source["sha256"], raw_sha256)
        self.assertEqual(
            source["delivery_adapter_resource_usage"]["source_bytes"]["used"],
            len(raw),
        )
        contexts = [
            status["native_occurrence_context"]
            for domain in source["native_domains"]
            for status in domain["native_identifier_statuses"]
            if status.get("native_occurrence_context") is not None
        ]
        self.assertTrue(contexts)
        context = contexts[0]
        identity = {
            "domain": context["native_observation"]["domain"],
            "observation_id": context["native_observation"]["observation_id"],
        }
        expected_raw_id = ledger_module._delivery_context_id(
            "observation_context", identity, raw_sha256,
        )
        self.assertEqual(context["native_derived_occurrence_context_id"], expected_raw_id)
        self.assertNotEqual(
            expected_raw_id,
            ledger_module._delivery_context_id(
                "observation_context", identity, hashlib.sha256(animal_raw).hexdigest(),
            ),
        )

    def test_cached_delivery_raw_document_mismatch_parser_bound_and_all_copy_forge(self):
        demo_raw = NEW_ARTIFACT.read_bytes()
        demo_parsed = ledger_module._parse_report_json(demo_raw, "TEST-WAVE29-RAWBOUND-DEMO")
        demo_pin = {
            "path": "report.json", "bytes": len(demo_raw),
            "sha256": hashlib.sha256(demo_raw).hexdigest(),
        }
        scope = demo_parsed["scope_id"]
        accounting = ledger_module._adapt_delivery_cell_coverage_empirical(
            "TEST-WAVE29-RAWBOUND", demo_parsed, demo_pin, scope,
            _preflight_only=True, _accounting_only=True, _raw_bytes=demo_raw,
        )
        full = ledger_module._adapt_delivery_cell_coverage_empirical(
            "TEST-WAVE29-RAWBOUND", demo_parsed, demo_pin, scope,
            _preflight_only=True, _cached_plan=copy.deepcopy(accounting),
            _raw_bytes=demo_raw,
        )

        mismatched = copy.deepcopy(demo_parsed)
        mismatched["dataset_id"] = "TEST-WAVE29-MISMATCHED-DATASET"
        mismatched_plan = copy.deepcopy(full)
        mismatched_plan["native_report"] = copy.deepcopy(mismatched)
        binding = mismatched_plan[ledger_module.DELIVERY_PLAN_BINDING_FIELD]
        binding["native_report"] = copy.deepcopy(mismatched)
        for preflight in (True, False):
            with self.subTest(cached_document_mismatch=preflight):
                with self.assertRaisesRegex(
                    ValueError, "current document does not match parsed raw report source bytes",
                ):
                    ledger_module._adapt_delivery_cell_coverage_empirical(
                        "TEST-WAVE29-RAWBOUND", mismatched, demo_pin, scope,
                        _preflight_only=preflight, _cached_plan=copy.deepcopy(mismatched_plan),
                        _raw_bytes=demo_raw,
                    )

        forged_pin = {
            "path": "report.json", "bytes": 1, "sha256": "f" * 64,
        }
        forged_plan = copy.deepcopy(full)
        forged_plan["native_report"] = copy.deepcopy(demo_parsed)
        forged_plan["pin"] = copy.deepcopy(forged_pin)
        binding = forged_plan[ledger_module.DELIVERY_PLAN_BINDING_FIELD]
        binding["native_report"] = copy.deepcopy(demo_parsed)
        binding["pin"] = copy.deepcopy(forged_pin)
        for preflight in (True, False):
            with self.subTest(all_copy_pin_forge=preflight):
                with self.assertRaisesRegex(
                    ValueError, "pin does not match raw report source bytes",
                ):
                    ledger_module._adapt_delivery_cell_coverage_empirical(
                        "TEST-WAVE29-RAWBOUND", demo_parsed, forged_pin, scope,
                        _preflight_only=preflight, _cached_plan=copy.deepcopy(forged_plan),
                        _raw_bytes=demo_raw,
                    )

        malformed_raw = demo_raw + b"{}"
        malformed_pin = {
            "path": "report.json", "bytes": len(malformed_raw),
            "sha256": hashlib.sha256(malformed_raw).hexdigest(),
        }
        with self.assertRaisesRegex(ValueError, "strict bounded JSON"):
            ledger_module._adapt_delivery_cell_coverage_empirical(
                "TEST-WAVE29-RAWBOUND", demo_parsed, malformed_pin, scope,
                _preflight_only=True, _accounting_only=True, _raw_bytes=malformed_raw,
            )
        with (
            mock.patch.object(
                ledger_module, "MAX_DELIVERY_SOURCE_BYTES", len(demo_raw) - 1,
            ),
            mock.patch.object(
                ledger_module, "_parse_delivery_raw_json",
                side_effect=AssertionError("cached raw parser exceeded byte cap"),
            ),
        ):
            with self.assertRaisesRegex(ValueError, "source_bytes exceeds"):
                ledger_module._adapt_delivery_cell_coverage_empirical(
                    "TEST-WAVE29-RAWBOUND", demo_parsed, demo_pin, scope,
                    _preflight_only=True, _cached_plan=copy.deepcopy(full),
                    _raw_bytes=demo_raw,
                )

    def test_cached_delivery_plan_recomputes_resource_usage_and_raw_accounting(self):
        animal_report, animal_raw, animal_composed, _document = self.complete["animal"]
        parsed = ledger_module._parse_report_json(animal_raw, "TEST-WAVE29-RECOMPUTE")
        pin = {
            "path": "animal.json", "bytes": len(animal_raw),
            "sha256": hashlib.sha256(animal_raw).hexdigest(),
        }
        scope = animal_composed["sources"][0]["scope_id"]
        accounting = ledger_module._adapt_delivery_cell_coverage_empirical(
            "TEST-WAVE29-RECOMPUTE", parsed, pin, scope, _raw_bytes=animal_raw,
            _preflight_only=True, _accounting_only=True,
        )
        expected_raw = copy.deepcopy(accounting["raw_accounting"])
        full = ledger_module._adapt_delivery_cell_coverage_empirical(
            "TEST-WAVE29-RECOMPUTE", parsed, pin, scope, _raw_bytes=animal_raw,
            _preflight_only=True, _cached_plan=copy.deepcopy(accounting),
        )
        expected_preflight_status = full["resource_usage"]["preflight_status_records"]["used"]
        baseline = ledger_module._adapt_delivery_cell_coverage_empirical(
            "TEST-WAVE29-RECOMPUTE", parsed, pin, scope, _raw_bytes=animal_raw,
            _cached_plan=copy.deepcopy(full),
        )
        expected_adapter_usage = copy.deepcopy(baseline["delivery_adapter_resource_usage"])
        self.assertEqual(expected_adapter_usage["json_nodes"]["used"], expected_raw["json_nodes"])
        self.assertNotEqual(expected_adapter_usage["json_nodes"]["used"], 1)
        self.assertEqual(expected_adapter_usage["source_bytes"]["used"], len(animal_raw))

        for label, mutate in (
            ("resource_usage", lambda plan: (
                plan["resource_usage"]["json_nodes"].__setitem__("used", 1),
                plan["resource_usage"]["source_bytes"].__setitem__("used", 1),
            )),
            ("raw_accounting", lambda plan: (
                plan["raw_accounting"].__setitem__("json_nodes", 0),
                plan["raw_accounting"].__setitem__("raw_registry_items", 5),
            )),
            ("both", lambda plan: (
                plan["resource_usage"]["json_nodes"].__setitem__("used", 1),
                plan["resource_usage"]["source_bytes"].__setitem__("used", 1),
                plan["raw_accounting"].__setitem__("json_nodes", 0),
                plan["raw_accounting"].__setitem__("raw_registry_items", 5),
            )),
        ):
            with self.subTest(tamper=label):
                tampered = copy.deepcopy(full)
                mutate(tampered)
                materialized = ledger_module._adapt_delivery_cell_coverage_empirical(
                    "TEST-WAVE29-RECOMPUTE", parsed, pin, scope, _raw_bytes=animal_raw,
                    _cached_plan=tampered,
                )
                self.assertEqual(
                    materialized["delivery_adapter_resource_usage"],
                    expected_adapter_usage,
                )

        tampered_accounting = copy.deepcopy(accounting)
        tampered_accounting["resource_usage"]["json_nodes"]["used"] = 1
        tampered_accounting["resource_usage"]["source_bytes"]["used"] = 1
        tampered_accounting["resource_usage"]["preflight_status_records"]["used"] = 0
        tampered_accounting["raw_accounting"]["json_nodes"] = 0
        tampered_accounting["raw_accounting"]["raw_registry_items"] = 5
        preflight = ledger_module._adapt_delivery_cell_coverage_empirical(
            "TEST-WAVE29-RECOMPUTE", parsed, pin, scope, _raw_bytes=animal_raw,
            _preflight_only=True, _cached_plan=tampered_accounting,
        )
        self.assertEqual(preflight["raw_accounting"], expected_raw)
        self.assertEqual(preflight["resource_usage"]["json_nodes"]["used"], expected_raw["json_nodes"])
        self.assertEqual(preflight["resource_usage"]["source_bytes"]["used"], len(animal_raw))
        self.assertEqual(
            preflight["resource_usage"]["preflight_status_records"]["used"],
            expected_preflight_status,
        )
        self.assertEqual(
            tampered_accounting["resource_usage"],
            preflight["resource_usage"],
        )
        recomputed_status = preflight["resource_usage"]["preflight_status_records"]["used"]
        ledger_module._enforce_delivery_aggregate_preflight([
            preflight["resource_usage"], preflight["resource_usage"],
        ])
        with mock.patch.object(
            ledger_module, "MAX_DELIVERY_ADAPTER_STATUS_RECORDS", 2 * recomputed_status,
        ):
            ledger_module._enforce_delivery_aggregate_preflight([
                preflight["resource_usage"], preflight["resource_usage"],
            ])
        with mock.patch.object(
            ledger_module, "MAX_DELIVERY_ADAPTER_STATUS_RECORDS", 2 * recomputed_status - 1,
        ):
            with self.assertRaisesRegex(ValueError, "aggregate delivery-coverage adapter status records exceed"):
                ledger_module._enforce_delivery_aggregate_preflight([
                    preflight["resource_usage"], preflight["resource_usage"],
                ])

    def test_resource_preflight_caps_symbolic_sizing_and_output_projection(self):
        schema = ledger_module.DELIVERY_CELL_COVERAGE_EMPIRICAL_SCHEMA.encode("ascii")
        hostile = b'{"schema_id":"' + schema + b'","padding":[[],[],[]]}'
        escaped_hostile = hostile.replace(b"delivery", b"deliver\\u0079")
        for raw in (hostile, escaped_hostile):
            with mock.patch.object(ledger_module, "MAX_DELIVERY_JSON_NODES", 1), mock.patch.object(
                ledger_module, "_parse_json", side_effect=AssertionError("generic tree materialized"),
            ):
                with self.assertRaisesRegex(ValueError, "delivery-coverage raw JSON nodes exceed 1"):
                    ledger_module._parse_report_json(raw, "TEST-WAVE29-RAW-NODES")
            with mock.patch.object(ledger_module, "MAX_DELIVERY_JSON_STRING_BYTES", 0), mock.patch.object(
                ledger_module, "_parse_json", side_effect=AssertionError("generic tree materialized"),
            ):
                with self.assertRaisesRegex(ValueError, "delivery-coverage raw JSON string bytes exceed 0"):
                    ledger_module._parse_report_json(raw, "TEST-WAVE29-RAW-STRINGS")
            with mock.patch.object(ledger_module, "MAX_DELIVERY_JSON_NESTING", 1), mock.patch.object(
                ledger_module, "_parse_json", side_effect=AssertionError("generic tree materialized"),
            ):
                with self.assertRaisesRegex(ValueError, "delivery-coverage raw JSON nesting exceeds 1"):
                    ledger_module._parse_report_json(raw, "TEST-WAVE29-RAW-NESTING")
        schema_late_nested = b'{"padding":[[],[],[[]]],"schema_id":"' + schema + b'"}'
        with mock.patch.object(ledger_module, "MAX_DELIVERY_JSON_NESTING", 2), mock.patch.object(
            ledger_module, "_parse_json", side_effect=AssertionError("generic tree materialized"),
        ):
            with self.assertRaisesRegex(ValueError, "delivery-coverage raw JSON nesting exceeds 2"):
                ledger_module._parse_report_json(schema_late_nested, "TEST-WAVE29-RAW-NESTING-LATE")
        demo_raw = NEW_ARTIFACT.read_bytes()
        escaped_valid = demo_raw.replace(
            b"baseevidence-delivery-coverage-empirical/1",
            b"baseevidence-deliver\\u0079-coverage-empirical/1",
            1,
        )
        self.assertEqual(
            ledger_module._parse_report_json(escaped_valid, "TEST-WAVE29-ESCAPED-VALID"),
            ledger_module._parse_report_json(demo_raw, "TEST-WAVE29-PLAIN-VALID"),
        )
        for token in (b"NaN", b"Infinity", b"1.", b"01"):
            with mock.patch.object(ledger_module, "_parse_json", side_effect=AssertionError("lexical cap bypassed")):
                with self.assertRaises(ValueError):
                    ledger_module._parse_report_json(
                        b'{"schema_id":"' + schema + b'","x":' + token + b'}', "TEST-WAVE29-BAD-LEXEME",
                    )
        decimal_raw = b'{"schema_id":"' + schema + b'","a":1.2500,"b":-0.0,"c":7,"d":1e2}'
        decimal_parsed = ledger_module._parse_report_json(decimal_raw, "TEST-WAVE29-DECIMAL")
        self.assertIsInstance(decimal_parsed["a"], Decimal)
        self.assertEqual(decimal_parsed["a"], Decimal("1.2500"))
        self.assertIsInstance(decimal_parsed["c"], int)
        self.assertEqual(ledger_module._canonical_delivery_number(decimal_parsed["a"]), "1.25")
        self.assertEqual(
            ledger_module._canonical_delivery_number(Decimal("1.2500")),
            ledger_module._canonical_delivery_number(Decimal("1.25")),
        )
        rng = random.Random(29029)
        deep = "Δ漢字🙂"
        for index in range(40):
            deep = {f"level-{index}": [deep]}
        samples = [{
            "β": ["Δ漢字🙂", Decimal("1.250"), None, True, False],
            "z": {"nested": [{"a": "é" * 5}, [], {}]},
        }, deep]
        for _index in range(12):
            samples.append({"items": [rng.randrange(-1000, 1000), "Δ" * rng.randrange(5), Decimal("1.25")], "deep": deep})
        for sample in samples:
            encoded = ledger_module._encode_exposure_aware(sample, ledger_module._canonical_delivery_number)
            self.assertEqual(
                ledger_module._strict_json_serialized_size(sample, 0, ledger_module._canonical_delivery_number) + 1,
                len(encoded),
            )
        mapping = {
            "β": ["Δ漢字🙂", Decimal("1.2600"), None],
            "deep": deep,
            "z": {"nested": [{"a": "é" * 5}, [], {}]},
        }
        self.assertEqual(
            ledger_module._delivery_symbolic_object_size(list(mapping.items()), 0),
            ledger_module._strict_json_serialized_size(mapping, 0, ledger_module._canonical_delivery_number),
        )
        animal_report, animal_raw, animal_composed, _document = self.complete["animal"]
        animal_source = animal_composed["sources"][0]
        animal_scope = animal_source["scope_id"]
        animal_parsed = ledger_module._parse_report_json(animal_raw, "TEST-WAVE29-CAPS")
        animal_pin = {"path": "animal.json", "bytes": len(animal_raw), "sha256": hashlib.sha256(animal_raw).hexdigest()}
        self.assertEqual(
            ledger_module._delivery_source_symbolic_size(
                "TEST-WAVE29-COMPLETE-ANIMAL", animal_report, animal_pin, animal_scope,
                animal_source["native_domains"], animal_source["delivery_adapter_resource_usage"],
                animal_source["native_identifier_inventory"], 2,
            ),
            ledger_module._strict_json_serialized_size(animal_source, 2, ledger_module._canonical_delivery_number),
        )
        limit_names = {
            "source_bytes": "MAX_DELIVERY_SOURCE_BYTES",
            "json_nodes": "MAX_DELIVERY_JSON_NODES",
            "json_nesting": "MAX_DELIVERY_JSON_NESTING",
            "json_string_bytes": "MAX_DELIVERY_JSON_STRING_BYTES",
            "raw_registry_items": "MAX_DELIVERY_RAW_REGISTRY_ITEMS",
            "raw_structure_work": "MAX_DELIVERY_RAW_STRUCTURE_WORK",
            "candidate_scopes": "MAX_DELIVERY_CANDIDATE_SCOPES",
            "occurrences": "MAX_DELIVERY_OCCURRENCES",
            "comparisons": "MAX_DELIVERY_COMPARISONS",
            "units_assignments": "MAX_DELIVERY_UNITS_ASSIGNMENTS",
            "arms_strata": "MAX_DELIVERY_ARMS_STRATA",
            "requirements_schedules": "MAX_DELIVERY_REQUIREMENTS_SCHEDULES",
            "assay_qc": "MAX_DELIVERY_ASSAY_QC",
            "observations": "MAX_DELIVERY_OBSERVATIONS",
            "preflight_status_records": "MAX_DELIVERY_ADAPTER_STATUS_RECORDS",
            "preflight_status_work": "MAX_DELIVERY_ADAPTER_STATUS_WORK",
            "serialized_lower_bound_bytes": "MAX_DELIVERY_ADAPTER_SERIALIZED_BYTES",
        }
        accounting = ledger_module._adapt_delivery_cell_coverage_empirical(
            "TEST-WAVE29-ACCOUNTING", animal_parsed, animal_pin, animal_scope, _raw_bytes=animal_raw,
            _preflight_only=True, _accounting_only=True,
        )
        usage = accounting["resource_usage"]
        self.assertEqual(set(usage), set(limit_names))
        self.assertTrue(all(item["used"] > 0 for item in usage.values()))
        cap_messages = {
            "source_bytes": "adapter source_bytes exceeds",
            "json_nodes": "raw JSON nodes exceed",
            "json_nesting": "raw JSON nesting exceed",
            "json_string_bytes": "raw JSON string bytes exceed",
            "raw_registry_items": "raw registry items exceed",
            "raw_structure_work": "raw structural/work bound exceeds",
            "serialized_lower_bound_bytes": "adapter serialized lower bound exceeds",
        }
        for key, limit_name in limit_names.items():
            used = usage[key]["used"]
            with self.subTest(cap_exact=key), mock.patch.object(ledger_module, limit_name, used):
                exact = ledger_module._adapt_delivery_cell_coverage_empirical(
                    "TEST-WAVE29-EXACT", animal_parsed, animal_pin, animal_scope, _raw_bytes=animal_raw,
                    _preflight_only=True, _accounting_only=True,
                )
                self.assertTrue(exact["accounting_only"])
            with (
                self.subTest(cap_minus_one=key),
                mock.patch.object(ledger_module, limit_name, used - 1),
                mock.patch.object(ledger_module, "_coverage_eligibility_fields", side_effect=AssertionError("status materialized")),
                mock.patch.object(ledger_module, "_empirical_domain", side_effect=AssertionError("domain materialized")),
                mock.patch.object(ledger_module, "_delivery_source_result", side_effect=AssertionError("source materialized")),
            ):
                with self.assertRaises(ValueError) as raised:
                    ledger_module._adapt_delivery_cell_coverage_empirical(
                        "TEST-WAVE29-MINUS-ONE", animal_parsed, animal_pin, animal_scope, _raw_bytes=animal_raw,
                        _preflight_only=True, _accounting_only=True,
                    )
                self.assertIn(
                    cap_messages.get(key, f"adapter {key} exceeds"),
                    str(raised.exception), key,
                )
        aggregate_values = {
            key: (usage[key]["used"] if key == "json_nesting" else 2 * usage[key]["used"])
            for key in limit_names
        }
        with ExitStack() as stack:
            for key, value in aggregate_values.items():
                stack.enter_context(mock.patch.object(ledger_module, limit_names[key], value))
            ledger_module._enforce_delivery_aggregate_preflight([usage, usage])
        for key, limit_name in limit_names.items():
            with (
                self.subTest(aggregate_exact=key),
                mock.patch.object(ledger_module, limit_name, aggregate_values[key]),
            ):
                ledger_module._enforce_delivery_aggregate_preflight([usage, usage])
            with (
                self.subTest(aggregate_minus_one=key),
                mock.patch.object(ledger_module, limit_name, aggregate_values[key] - 1),
            ):
                with self.assertRaises(ValueError):
                    ledger_module._enforce_delivery_aggregate_preflight([usage, usage])
        # Symbolic preflight must reject before materializing domains or sources.
        preflight_accounting = copy.deepcopy(accounting)
        preflight_accounting["source_id"] = "TEST-WAVE29-PREFLIGHT-CAP"
        preflight = ledger_module._adapt_delivery_cell_coverage_empirical(
            "TEST-WAVE29-PREFLIGHT-CAP", animal_parsed, animal_pin, animal_scope, _raw_bytes=animal_raw,
            _preflight_only=True, _cached_plan=preflight_accounting,
        )
        bound = preflight["resource_usage"]["serialized_lower_bound_bytes"]["used"]
        with (
            mock.patch.object(ledger_module, "MAX_DELIVERY_ADAPTER_SERIALIZED_BYTES", bound - 1),
            mock.patch.object(ledger_module, "_coverage_eligibility_fields", side_effect=AssertionError("status materialized")),
            mock.patch.object(ledger_module, "_empirical_domain", side_effect=AssertionError("domain materialized")),
            mock.patch.object(ledger_module, "_delivery_source_result", side_effect=AssertionError("source materialized")),
        ):
            with self.assertRaisesRegex(ValueError, "serialized lower bound exceeds"):
                ledger_module._adapt_delivery_cell_coverage_empirical(
                    "TEST-WAVE29-PREFLIGHT-CAP", animal_parsed, animal_pin, animal_scope, _raw_bytes=animal_raw,
                    _preflight_only=True, _cached_plan=copy.deepcopy(preflight_accounting),
                )
        with mock.patch.object(ledger_module, "MAX_DELIVERY_OUTPUT_BYTES", 1):
            with self.assertRaisesRegex(ValueError, "projected serialized output exceeds"):
                ledger_module._compose(
                    "TEST-WAVE29-PROJECTION",
                    [copy.deepcopy(animal_source)],
                    [{"claim_id": "TEST-WAVE29-PROJECTION", "claim_kind": "research_evidence_completeness", "scope_id": animal_scope, "requirements": [{"domain": empirical.D1}]}],
                    1, int(animal_pin["bytes"]), 1,
                )

    def test_cached_plan_binding_tamper_occurrence_drift_and_identifier_cache(self):
        demo_raw = NEW_ARTIFACT.read_bytes()
        parsed = ledger_module._parse_report_json(demo_raw, "TEST-WAVE29-CACHE-DEMO")
        pin = {"path": "report.json", "bytes": len(demo_raw), "sha256": hashlib.sha256(demo_raw).hexdigest()}
        scope = parsed["scope_id"]
        accounting = ledger_module._adapt_delivery_cell_coverage_empirical(
            "TEST-WAVE29-CACHE", parsed, pin, scope, _raw_bytes=demo_raw, _preflight_only=True, _accounting_only=True,
        )
        ledger_module._adapt_delivery_cell_coverage_empirical(
            "TEST-WAVE29-CACHE", parsed, pin, scope, _raw_bytes=demo_raw, _preflight_only=True, _cached_plan=accounting,
        )
        materialized = ledger_module._adapt_delivery_cell_coverage_empirical(
            "TEST-WAVE29-CACHE", parsed, pin, scope, _raw_bytes=demo_raw, _cached_plan=accounting,
        )
        uncached = ledger_module._adapt_delivery_cell_coverage_empirical(
            "TEST-WAVE29-CACHE", parsed, pin, scope, _raw_bytes=demo_raw,
        )
        self.assertEqual(
            ledger_module._canonical_delivery_json(materialized),
            ledger_module._canonical_delivery_json(uncached),
        )
        self.assertEqual(materialized["native_domains"][0]["native_selector_occurrence_count"], 0)
        for field, mutate, pattern in (
            ("source_id", lambda plan: plan.__setitem__("source_id", "OTHER"), "source_id does not match"),
            ("scope_id", lambda plan: plan.__setitem__("scope_id", "OTHER"), "scope_id does not match"),
            ("pin", lambda plan: plan["pin"].__setitem__("bytes", plan["pin"]["bytes"] + 1), "pin does not match"),
            ("report", lambda plan: plan["native_report"].__setitem__("dataset_id", "FORGED"), "native_report does not match"),
        ):
            forged = copy.deepcopy(accounting)
            mutate(forged)
            with self.subTest(plan_tamper=field):
                with self.assertRaisesRegex(ValueError, pattern):
                    ledger_module._adapt_delivery_cell_coverage_empirical(
                        "TEST-WAVE29-CACHE", parsed, pin, scope, _raw_bytes=demo_raw, _cached_plan=forged,
                    )
        with self.assertRaisesRegex(ValueError, "scope_id does not match"):
            ledger_module._adapt_delivery_cell_coverage_empirical(
                "TEST-WAVE29-CACHE", parsed, pin, "OTHER-SCOPE", _preflight_only=True, _raw_bytes=demo_raw,
            )
        # Non-accounting cached plan metadata and occurrence drift.
        full = ledger_module._adapt_delivery_cell_coverage_empirical(
            "TEST-WAVE29-CACHE", parsed, pin, scope, _raw_bytes=demo_raw, _preflight_only=True, _cached_plan=copy.deepcopy(accounting),
        )
        mutated_full = copy.deepcopy(full)
        mutated_full["domains"][DOMAINS[0]]["occurrences"].append({
            "occurrence_id": "observation:FORGED", "identifier_count": 1, "identifier_digest": "0" * 64,
        })
        with self.assertRaisesRegex((ValueError, RuntimeError), "cached occurrence plan|missing|drift"):
            ledger_module._adapt_delivery_cell_coverage_empirical(
                "TEST-WAVE29-CACHE", parsed, pin, scope, _raw_bytes=demo_raw, _cached_plan=mutated_full,
            )
        mutate_cache = copy.deepcopy(full)
        mutate_cache["identifier_cache"]["stratum_identifiers"] = {"FORGED": []}
        with self.assertRaisesRegex(ValueError, "identifier_cache"):
            ledger_module._adapt_delivery_cell_coverage_empirical(
                "TEST-WAVE29-CACHE", parsed, pin, scope, _raw_bytes=demo_raw, _cached_plan=mutate_cache,
            )
        with self.assertRaisesRegex(ValueError, "mutable object"):
            ledger_module._adapt_delivery_cell_coverage_empirical(
                "TEST-WAVE29-CACHE", parsed, pin, scope, _raw_bytes=demo_raw,
                _cached_plan={**copy.deepcopy(full), "identifier_cache": MappingProxyType(copy.deepcopy(full["identifier_cache"]))},
            )
        empty_cache_plan = {
            "_delivery_plan": True, "accounting_only": False, "native_report": parsed,
            "source_id": "TEST-WAVE29-CACHE", "pin": pin, "scope_id": scope,
            "domains": copy.deepcopy(full["domains"]),
            "resource_usage": copy.deepcopy(full["resource_usage"]),
            "raw_accounting": copy.deepcopy(full["raw_accounting"]),
            "identifier_cache": ledger_module._empty_delivery_identifier_cache(),
        }
        empty_materialized = ledger_module._adapt_delivery_cell_coverage_empirical(
            "TEST-WAVE29-CACHE", parsed, pin, scope, _raw_bytes=demo_raw, _cached_plan=empty_cache_plan,
        )
        self.assertEqual(
            ledger_module._canonical_delivery_json(empty_materialized),
            ledger_module._canonical_delivery_json(materialized),
        )
        # Cache digest call counts on full-plan materialization.
        with mock.patch.object(
            ledger_module, "_delivery_identifier_cache_digest",
            wraps=ledger_module._delivery_identifier_cache_digest,
        ) as digest:
            ledger_module._adapt_delivery_cell_coverage_empirical(
                "TEST-WAVE29-CACHE", parsed, pin, scope, _raw_bytes=demo_raw, _cached_plan=full,
            )
            self.assertEqual(digest.call_count, 2)
        cache = full["identifier_cache"]
        normalized = {
            key: (() if key == "unallocated_inventory" and cache[key] is None else cache[key])
            for key in ledger_module._DELIVERY_IDENTIFIER_CACHE_REQUIRED_KEYS
        }
        expected_digest = hashlib.sha256(
            ledger_module._canonical_delivery_json({
                "source_sha256": pin["sha256"], "identifier_cache": normalized,
            })
        ).hexdigest()
        self.assertEqual(
            ledger_module._delivery_identifier_cache_digest(cache, pin["sha256"]),
            expected_digest,
        )
        tampered_cache = copy.deepcopy(cache)
        tampered_cache["unallocated_inventory"] = [["TEST-FORGED", [], []]]
        with self.assertRaisesRegex(ValueError, "digest mismatch"):
            ledger_module._adapt_delivery_cell_coverage_empirical(
                "TEST-WAVE29-CACHE", parsed, pin, scope, _raw_bytes=demo_raw,
                _cached_plan={**copy.deepcopy(full), "identifier_cache": tampered_cache},
            )
        # Cache reuse and invalidation with counted input and full measured report.
        animal_report, animal_raw, animal_composed, _document = self.complete["animal"]
        animal_parsed = ledger_module._parse_report_json(animal_raw, "TEST-WAVE29-CACHE-ANIMAL")
        animal_pin = {"path": "animal.json", "bytes": len(animal_raw), "sha256": hashlib.sha256(animal_raw).hexdigest()}
        animal_scope = animal_composed["sources"][0]["scope_id"]
        counted_document = copy.deepcopy(animal_parsed)
        wrapped_units = []
        for index, unit in enumerate(counted_document["units"]):
            if index in (0, len(counted_document["units"]) - 1):
                unit["assignment_component_ids"] = CountingList(
                    unit["assignment_component_ids"], {}, "unit_components", count_items=True,
                )
                wrapped_units.append(unit["assignment_component_ids"])
        with mock.patch.object(
            ledger_module, "_validate_delivery_cell_coverage_empirical_report",
            return_value=counted_document,
        ):
            counted_accounting = ledger_module._adapt_delivery_cell_coverage_empirical(
                "TEST-WAVE29-CACHE-ANIMAL", animal_parsed, animal_pin, animal_scope, _raw_bytes=animal_raw,
                _preflight_only=True, _accounting_only=True,
            )
        for wrapped in wrapped_units:
            self.assertGreater(wrapped.iterations, 0)
            self.assertLessEqual(wrapped.iterations, 2)
        counted_plan = ledger_module._adapt_delivery_cell_coverage_empirical(
            "TEST-WAVE29-CACHE-ANIMAL", counted_document, animal_pin, animal_scope, _raw_bytes=animal_raw,
            _preflight_only=True, _cached_plan=counted_accounting,
        )
        counted_materialized = ledger_module._adapt_delivery_cell_coverage_empirical(
            "TEST-WAVE29-CACHE-ANIMAL", counted_document, animal_pin, animal_scope, _raw_bytes=animal_raw,
            _cached_plan=counted_plan,
        )
        self.assertGreater(len(counted_plan["identifier_cache"]["component_identifiers"]), 0)
        self.assertEqual(
            len(counted_materialized["native_domains"]), 6,
        )
        drifted_plan = copy.deepcopy(counted_plan)
        domain_name, domain_plan = next(
            (name, value) for name, value in drifted_plan["domains"].items() if value["occurrences"]
        )
        self.assertGreaterEqual(len(domain_plan["occurrences"]), 1)
        domain_plan["occurrences"][0]["identifier_count"] += 1
        with self.assertRaisesRegex(RuntimeError, "occurrence plan drift"):
            ledger_module._adapt_delivery_cell_coverage_empirical(
                "TEST-WAVE29-CACHE-ANIMAL", counted_document, animal_pin, animal_scope, _raw_bytes=animal_raw,
                _cached_plan=drifted_plan,
            )
        # Removing a unit from every analyzed set exposes it as unallocated cache inventory.
        excluded_document = copy.deepcopy(animal_parsed)
        excluded_unit = excluded_document["units"][0]["unit_id"]
        for arm in excluded_document["arms"]:
            arm["analyzed_unit_ids"] = [unit for unit in arm["analyzed_unit_ids"] if unit != excluded_unit]
        excluded_raw = ledger_module._canonical_delivery_json(excluded_document) + b"\n"
        excluded_pin = {
            "path": "excluded.json", "bytes": len(excluded_raw),
            "sha256": hashlib.sha256(excluded_raw).hexdigest(),
        }
        with mock.patch.object(
            ledger_module, "_validate_delivery_cell_coverage_empirical_report",
            return_value=excluded_document,
        ):
            excluded_accounting = ledger_module._adapt_delivery_cell_coverage_empirical(
                "TEST-WAVE29-CACHE-EXCLUDED", excluded_document, excluded_pin, animal_scope, _raw_bytes=excluded_raw,
                _preflight_only=True, _accounting_only=True,
            )
        self.assertIn(excluded_unit, {item[0] for item in excluded_accounting["identifier_cache"]["unallocated_inventory"]})

    def test_cli_stdout_file_no_clobber_exit2_sentinel_and_malformed_no_partial_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shutil.copytree(EXAMPLE_DIR, root / "cross_model_safety_ledger")
            request_path = root / "request.json"
            request_path.write_bytes(NEW_REQUEST.read_bytes())
            code, expected, stderr = invoke_cli(["compose-safety-evidence-ledger", "--request", str(request_path)])
            self.assertEqual(code, 0, stderr)
            self.assertEqual(len(expected), 368454)
            output = root / "out.json"
            code, printed, stderr = invoke_cli(["compose-safety-evidence-ledger", "--request", str(request_path), "--out", str(output)])
            self.assertEqual(code, 0, stderr)
            self.assertEqual(printed, expected)
            self.assertEqual(output.read_bytes(), expected)
            original = output.read_bytes()
            code, printed, stderr = invoke_cli(["compose-safety-evidence-ledger", "--request", str(request_path), "--out", str(output)])
            self.assertEqual(code, 2)
            self.assertEqual(printed, b"")
            self.assertIn("append-only", stderr)
            self.assertEqual(output.read_bytes(), original)
            sentinel_output = root / "sentinel.json"
            sentinel_bytes = b"sentinel-must-survive\n"
            sentinel_output.write_bytes(sentinel_bytes)
            code, printed, stderr = invoke_cli(["compose-safety-evidence-ledger", "--request", str(request_path), "--out", str(sentinel_output)])
            self.assertEqual(code, 2)
            self.assertEqual(printed, b"")
            self.assertIn("append-only", stderr)
            self.assertEqual(sentinel_output.read_bytes(), sentinel_bytes)
            (root / "cross_model_safety_ledger" / "delivery_cell_coverage_empirical.json").write_bytes(b'{"schema_id":')
            malformed_output = root / "malformed-output.json"
            code, printed, stderr = invoke_cli(["compose-safety-evidence-ledger", "--request", str(request_path), "--out", str(malformed_output)])
            self.assertEqual(code, 2)
            self.assertEqual(printed, b"")
            self.assertFalse(malformed_output.exists())
            code, printed, stderr = invoke_cli(["compose-safety-evidence-ledger", "--request", str(root / "missing.json")])
            self.assertEqual(code, 2)
            self.assertEqual(printed, b"")
            self.assertIn("request", stderr.lower())

    def test_streaming_digest_parity_reorder_decimal_contexts_and_hashseed_replay(self):
        demo_raw = NEW_ARTIFACT.read_bytes()
        self.assertEqual(
            native_report(recursive_reorder(copy.deepcopy(self.demo_input)))[1],
            self.demo_raw,
        )
        request = json.loads(NEW_REQUEST.read_text())
        canonical_plain = ledger_module._canonical_request(request)
        self.assertEqual(
            ledger_module._canonical_request(recursive_reorder(copy.deepcopy(request))),
            canonical_plain,
        )
        reordered = recursive_reorder(copy.deepcopy(request))
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "cross_model_safety_ledger").mkdir()
            (root / "cross_model_safety_ledger" / "delivery_cell_coverage_empirical.json").write_bytes(demo_raw)
            request_path = root / "request.json"
            request_path.write_text(json.dumps(reordered, indent=2) + "\n")
            reordered_output = ledger_module.encode_safety_evidence_ledger(
                ledger_module.compose_safety_evidence_ledger(request_path)
            )
        baseline = ledger_module.encode_safety_evidence_ledger(
            ledger_module.compose_safety_evidence_ledger(NEW_REQUEST)
        )
        self.assertEqual(reordered_output, baseline)
        with localcontext() as context:
            context.prec = 6
            context.rounding = "ROUND_DOWN"
            decimal_output = ledger_module.encode_safety_evidence_ledger(
                ledger_module.compose_safety_evidence_ledger(NEW_REQUEST)
            )
        self.assertEqual(decimal_output, baseline)
        script = (
            "from baseevidence import cross_model_safety_ledger as ledger;"
            "import hashlib;"
            f"report=ledger.compose_safety_evidence_ledger({str(NEW_REQUEST)!r});"
            "encoded=ledger.encode_safety_evidence_ledger(report);"
            "import sys;sys.stdout.buffer.write(encoded)"
        )
        env_base = {**os.environ, "PYTHONPATH": str(REPO_ROOT / "src")}
        outputs = []
        for seed in ("0", "1"):
            completed = subprocess.run(
                [sys.executable, "-c", script], env={**env_base, "PYTHONHASHSEED": seed},
                stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr.decode("utf-8"))
            outputs.append(completed.stdout)
        self.assertEqual(outputs[0], outputs[1])
        self.assertEqual(outputs[0], baseline)
        occurrence_identifiers = [("a", "1", "/x"), ("b", "2", "/y")]
        digest = ledger_module._delivery_occurrence_identifier_digest(occurrence_identifiers)
        self.assertEqual(len(digest), 64)
        self.assertEqual(
            digest,
            ledger_module._delivery_occurrence_identifier_digest(list(occurrence_identifiers)),
        )
        manual = hashlib.sha256()
        for kind, identifier, pointer in occurrence_identifiers:
            for part in (kind, identifier, pointer):
                type_tag = type(part).__name__.encode("ascii")
                encoded = str(part).encode("utf-8")
                manual.update(len(type_tag).to_bytes(4, "big"))
                manual.update(type_tag)
                manual.update(len(encoded).to_bytes(8, "big"))
                manual.update(encoded)
        self.assertEqual(digest, manual.hexdigest())
        cache = {
            "component_identifiers": {},
            "unit_base_identifiers": {},
            "unit_terminal_identifiers": {},
            "unallocated_inventory": None,
            "arm_analyzed_units": {},
        }
        source_sha = "a" * 64
        expected = hashlib.sha256(
            ledger_module._canonical_delivery_json({
                "source_sha256": source_sha,
                "identifier_cache": {**cache, "unallocated_inventory": ()},
            })
        ).hexdigest()
        self.assertEqual(ledger_module._delivery_identifier_cache_digest(cache, source_sha), expected)

    def test_mixed_legacy_and_wave29_ordering_and_no_cross_vocabulary(self):
        delivery_raw = NEW_ARTIFACT.read_bytes()
        delivery_scope = json.loads(delivery_raw)["scope_id"]
        legacy_raw = (EXAMPLE_DIR / "organismal_function_empirical.json").read_bytes()
        legacy_scope = json.loads(legacy_raw)["scope_id"]
        legacy_domain = next(iter(ledger_module.ORGANISMAL_FUNCTION_EMPIRICAL_DOMAINS.values()))
        delivery_domain = empirical.D1
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "delivery.json").write_bytes(delivery_raw)
            (root / "legacy.json").write_bytes(legacy_raw)
            outputs = []
            for order in (("delivery", "legacy"), ("legacy", "delivery")):
                reports = {}
                for name in order:
                    raw = delivery_raw if name == "delivery" else legacy_raw
                    scope = delivery_scope if name == "delivery" else legacy_scope
                    reports[name] = {
                        "source_id": f"TEST-WAVE29-MIXED-{name.upper()}",
                        "path": f"{name}.json", "bytes": len(raw),
                        "sha256": hashlib.sha256(raw).hexdigest(), "scope_id": scope,
                    }
                request = {
                    "schema_id": ledger_module.INPUT_SCHEMA_ID,
                    "ledger_id": "TEST-WAVE29-MIXED",
                    "reports": [reports[name] for name in order],
                    "claims": [
                        {
                            "claim_id": "TEST-WAVE29-MIXED-DELIVERY",
                            "claim_kind": "research_evidence_completeness",
                            "scope_id": delivery_scope,
                            "requirements": [{"domain": delivery_domain}],
                        },
                        {
                            "claim_id": "TEST-WAVE29-MIXED-LEGACY",
                            "claim_kind": "research_evidence_completeness",
                            "scope_id": legacy_scope,
                            "requirements": [{"domain": legacy_domain}],
                        },
                    ],
                }
                path = root / "request.json"
                path.write_text(json.dumps(request))
                outputs.append(ledger_module.encode_safety_evidence_ledger(
                    ledger_module.compose_safety_evidence_ledger(path)
                ))
            self.assertEqual(outputs[0], outputs[1])
            self.assertIn(ledger_module.DELIVERY_CELL_COVERAGE_EMPIRICAL_SCHEMA.encode("ascii"), outputs[0])
            self.assertIn(ledger_module.ORGANISMAL_FUNCTION_EMPIRICAL_SCHEMA.encode("ascii"), outputs[0])
            report = json.loads(outputs[0])
            self.assertEqual([source["source_id"] for source in report["sources"]], [
                "TEST-WAVE29-MIXED-DELIVERY", "TEST-WAVE29-MIXED-LEGACY",
            ])
            delivery_source = report["sources"][0]
            legacy_source = report["sources"][1]
            self.assertEqual(delivery_source["schema_id"], ledger_module.DELIVERY_CELL_COVERAGE_EMPIRICAL_SCHEMA)
            self.assertEqual(legacy_source["schema_id"], ledger_module.ORGANISMAL_FUNCTION_EMPIRICAL_SCHEMA)
            for key in ("genomic_adapter", "genomic_projected", "genomic_instability_oncogenic_empirical"):
                self.assertNotIn(key.encode("ascii"), ledger_module._canonical_delivery_json(delivery_source))
            self.assertNotIn(b"delivery_adapter", ledger_module._canonical_delivery_json(legacy_source))
            self.assertIn("delivery_adapter_resource_usage", delivery_source)
            self.assertIn("delivery_candidate_scopes", report["resource_usage"])
            self.assertIn("delivery_projected_serialized_output_bytes", report["resource_usage"])
            self.assertNotIn("delivery_candidate_scopes", legacy_source)

    def test_native_cli_assess_command_and_ledger_cli_schema_wiring(self):
        code, stdout, stderr = invoke_cli(["assess-delivery-coverage-evidence", "--dataset", str(REPO_ROOT / "examples" / "delivery_cell_coverage_empirical_demo.json")])
        self.assertEqual(code, 0, stderr)
        native_report_payload = json.loads(stdout)
        self.assertEqual(native_report_payload["schema_id"], empirical.SCHEMA_ID)
        self.assertEqual(native_report_payload["scope_id"], "SYNTHETIC-TEST-ONLY-SCOPE-NONBIOLOGICAL")
        self.assertEqual(native_report_payload["research_completeness"]["maximum_positive_claim"], "none")
        code, stdout, stderr = invoke_cli(["compose-safety-evidence-ledger", "--request", str(NEW_REQUEST)])
        self.assertEqual(code, 0, stderr)
        composed = json.loads(stdout)
        self.assertEqual(composed["sources"][0]["schema_id"], empirical.SCHEMA_ID)
        self.assertEqual(set(composed["sources"][0]["native_nonclaims"]), set(empirical.NONCLAIMS))

    def test_h3_1_single_pass_parse_hash_and_zero_build_report(self):
        demo_len = len(NEW_ARTIFACT.read_bytes())
        raw_sha_calls = []
        orig_sha256 = hashlib.sha256

        def tracking_sha256(data=b"", *args, **kwargs):
            if len(data) == demo_len:
                raw_sha_calls.append(len(data))
            return orig_sha256(data, *args, **kwargs)

        with (
            mock.patch.object(_strict_json, "parse_bounded_json", wraps=_strict_json.parse_bounded_json) as parse_spy,
            mock.patch.object(hashlib, "sha256", side_effect=tracking_sha256),
            mock.patch.object(empirical, "_build_report", side_effect=AssertionError("_build_report must not run")),
        ):
            report = ledger_module.compose_safety_evidence_ledger(NEW_REQUEST)
        self.assertEqual(parse_spy.call_count, 1)
        self.assertEqual(len(raw_sha_calls), 1)
        self.assertEqual(report["sources"][0]["schema_id"], empirical.SCHEMA_ID)

    def test_h2_1_h2_2_combined_wave28_wave29_tightest_output_cap_fails_closed(self):
        genomic_raw = (EXAMPLE_DIR / "genomic_instability_oncogenic_empirical.json").read_bytes()
        delivery_raw = NEW_ARTIFACT.read_bytes()
        genomic_scope = json.loads(genomic_raw)["scope_id"]
        delivery_scope = json.loads(delivery_raw)["scope_id"]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "genomic.json").write_bytes(genomic_raw)
            (root / "delivery.json").write_bytes(delivery_raw)
            request = {
                "schema_id": ledger_module.INPUT_SCHEMA_ID,
                "ledger_id": "TEST-WAVE28-29-CAP",
                "reports": [
                    {
                        "source_id": "SRC-GENOMIC", "path": "genomic.json",
                        "bytes": len(genomic_raw), "sha256": hashlib.sha256(genomic_raw).hexdigest(),
                        "scope_id": genomic_scope,
                    },
                    {
                        "source_id": "SRC-DELIVERY", "path": "delivery.json",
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
                        "requirements": [{"domain": empirical.D1}],
                    },
                ],
            }
            req_path = root / "req.json"
            req_path.write_text(json.dumps(request))
            with mock.patch.object(ledger_module, "MAX_GENOMIC_OUTPUT_BYTES", 200_000):
                with self.assertRaisesRegex(ValueError, r"200000"):
                    ledger_module.compose_safety_evidence_ledger(req_path)

    def test_h8_2_end_to_end_aggregate_output_selector_caps_and_non_ascii_cli(self):
        doc = NATIVE["measured_document"](model_class="animal")
        scope_id = doc["scope_id"]
        _rep, raw = native_report(doc)
        obs_ids = [item["observation_id"] for item in doc["observations"][:4]]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "report.json").write_bytes(raw)
            req_path = root / "request.json"
            req_path.write_text(json.dumps(request_for(
                "TEST-WAVE29-E2E-CAP", "report.json", raw, scope_id,
                [{"domain": empirical.D1, "observation_ids": obs_ids}],
            )))
            for const_name, value, expected_msg in (
                ("MAX_DELIVERY_OUTPUT_BYTES", 100, "projected serialized output exceeds 100 bytes"),
                ("MAX_DELIVERY_SELECTOR_OCCURRENCES", 1, "selector occurrence work exceeds"),
                ("MAX_DELIVERY_SELECTOR_GAP_WORK", 1, "selector/gap work exceeds"),
            ):
                with self.subTest(cap=const_name), mock.patch.object(ledger_module, const_name, value):
                    with self.assertRaisesRegex(ValueError, expected_msg):
                        ledger_module.compose_safety_evidence_ledger(req_path)

            # Aggregate preflight through compose_safety_evidence_ledger
            one_status_records = ledger_module.compose_safety_evidence_ledger(req_path)["sources"][0]["delivery_adapter_resource_usage"]["preflight_status_records"]["used"]
            agg_req = root / "agg_request.json"
            agg_req.write_text(json.dumps({
                "schema_id": ledger_module.INPUT_SCHEMA_ID,
                "ledger_id": "TEST-WAVE29-AGG-E2E",
                "reports": [
                    {"source_id": "SRC-1", "path": "report.json", "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(), "scope_id": scope_id},
                    {"source_id": "SRC-2", "path": "report.json", "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(), "scope_id": scope_id},
                ],
                "claims": [{
                    "claim_id": "CLAIM-AGG", "claim_kind": "research_evidence_completeness",
                    "scope_id": scope_id, "requirements": [{"domain": empirical.D1}],
                }],
            }))
            with mock.patch.object(ledger_module, "MAX_DELIVERY_ADAPTER_STATUS_RECORDS", 2 * one_status_records - 1):
                with self.assertRaisesRegex(ValueError, "aggregate delivery-coverage adapter status records exceed"):
                    ledger_module.compose_safety_evidence_ledger(agg_req)

            # Non-ASCII UTF-8 input in PYTHONIOENCODING=ascii CLI run
            nonascii_doc = copy.deepcopy(doc)
            nonascii_doc["provenance"]["source_description"] = "SYNTHETIC TEST-ONLY Δ漢字🙂 provenance"
            _na_rep, nonascii_raw = native_report(nonascii_doc)
            (root / "nonascii.json").write_bytes(nonascii_raw)
            na_req = root / "na_request.json"
            na_req.write_text(json.dumps(request_for(
                "TEST-WAVE29-NONASCII", "nonascii.json", nonascii_raw, scope_id,
                [{"domain": empirical.D1}],
            )))
            na_out = root / "na_out.json"
            env = dict(os.environ, PYTHONPATH=str(REPO_ROOT / "src"), PYTHONIOENCODING="ascii")
            completed = subprocess.run(
                [sys.executable, "-B", "-m", "baseevidence.cli", "compose-safety-evidence-ledger",
                 "--request", str(na_req), "--out", str(na_out)],
                cwd=REPO_ROOT, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False,
            )
            self.assertEqual(0, completed.returncode, completed.stderr.decode("utf-8", "replace"))
            self.assertEqual(completed.stdout, na_out.read_bytes())
            self.assertEqual(json.loads(completed.stdout)["sources"][0]["dataset_provenance"]["source_description"], "SYNTHETIC TEST-ONLY Δ漢字🙂 provenance")

    def test_m2_2_m2_4_and_m4_1_cross_source_projection_and_error_context(self):
        # M2.2: source A eligible + source B synthetic_only blocks; same-source failed blocks
        doc_a = NATIVE["measured_document"](model_class="animal")
        scope_a = doc_a["scope_id"]
        _rep_a, raw_a = native_report(doc_a)
        obs_id = doc_a["observations"][0]["observation_id"]

        doc_b = copy.deepcopy(doc_a)
        doc_b["observations"][0]["provenance"]["record_kind"] = "synthetic"
        _rep_b, raw_b = native_report(doc_b)

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "a.json").write_bytes(raw_a)
            (root / "b.json").write_bytes(raw_b)
            req_m22 = root / "m22.json"
            req_m22.write_text(json.dumps({
                "schema_id": ledger_module.INPUT_SCHEMA_ID,
                "ledger_id": "TEST-WAVE29-M22",
                "reports": [
                    {"source_id": "SRC-A", "path": "a.json", "bytes": len(raw_a), "sha256": hashlib.sha256(raw_a).hexdigest(), "scope_id": scope_a},
                    {"source_id": "SRC-B", "path": "b.json", "bytes": len(raw_b), "sha256": hashlib.sha256(raw_b).hexdigest(), "scope_id": scope_a},
                ],
                "claims": [{
                    "claim_id": "CLAIM-M22", "claim_kind": "research_evidence_completeness",
                    "scope_id": scope_a, "requirements": [{"domain": empirical.D1, "observation_ids": [obs_id]}],
                }],
            }))
            mixed = ledger_module.compose_safety_evidence_ledger(req_m22)
            self.assertNotEqual(mixed["coverage"][0]["status"], "satisfied_measured_complete")
            self.assertIn("unresolved_evidence_status_conflict", mixed["coverage"][0]["blocking_codes"])

            doc_fail = copy.deepcopy(doc_a)
            doc_fail["observations"][0].update(
                status="unevaluable",
                status_reason="TEST-ONLY unevaluable assay",
                detection_status="not_applicable",
                native_value=None,
                native_text=None,
                lod=None,
                loq=None,
            )
            _rep_f, raw_f = native_report(doc_fail)
            failed = compose_single(raw_f, scope_a, [{"domain": empirical.D1, "observation_ids": [obs_id]}])
            self.assertEqual(failed["coverage"][0]["status"], "blocked_unevaluable")

            # M2.4: mixed Wave 20 + Wave 29 with unobserved region_ids projected bytes >= serialized bytes
            pig_raw = (EXAMPLE_DIR / "pigmentation_empirical.json").read_bytes()
            pig_scope = json.loads(pig_raw)["scope_id"]
            deliv_raw = NEW_ARTIFACT.read_bytes()
            deliv_scope = json.loads(deliv_raw)["scope_id"]
            (root / "pig.json").write_bytes(pig_raw)
            (root / "deliv.json").write_bytes(deliv_raw)
            req_m24 = root / "m24.json"
            req_m24.write_text(json.dumps({
                "schema_id": ledger_module.INPUT_SCHEMA_ID,
                "ledger_id": "TEST-WAVE20-29-M24",
                "reports": [
                    {"source_id": "SRC-PIG", "path": "pig.json", "bytes": len(pig_raw), "sha256": hashlib.sha256(pig_raw).hexdigest(), "scope_id": pig_scope},
                    {"source_id": "SRC-DELIV", "path": "deliv.json", "bytes": len(deliv_raw), "sha256": hashlib.sha256(deliv_raw).hexdigest(), "scope_id": deliv_scope},
                ],
                "claims": [
                    {
                        "claim_id": "CLAIM-PIG", "claim_kind": "research_evidence_completeness",
                        "scope_id": pig_scope,
                        "requirements": [{
                            "domain": next(iter(ledger_module.PIGMENTATION_EMPIRICAL_DOMAINS.values())),
                            "region_ids": [f"TEST-UNOBSERVED-REGION-{i:03d}" for i in range(12)],
                        }],
                    },
                    {
                        "claim_id": "CLAIM-DELIV", "claim_kind": "research_evidence_completeness",
                        "scope_id": deliv_scope, "requirements": [{"domain": empirical.D1}],
                    },
                ],
            }))
            mixed_20_29 = ledger_module.compose_safety_evidence_ledger(req_m24)
            encoded_20_29 = ledger_module.encode_safety_evidence_ledger(mixed_20_29)
            projected = mixed_20_29["resource_usage"]["delivery_projected_serialized_output_bytes"]["used"]
            self.assertGreaterEqual(projected, len(encoded_20_29))

            # M4.1: rich error context (source_id, actual opened_stat.st_size, expected/actual SHA-256)
            bad_len_req = root / "bad_len.json"
            bad_len_req.write_text(json.dumps({
                "schema_id": ledger_module.INPUT_SCHEMA_ID,
                "ledger_id": "TEST-M41-LEN",
                "reports": [{
                    "source_id": "SRC-M41-LEN", "path": "a.json",
                    "bytes": len(raw_a) - 5, "sha256": hashlib.sha256(raw_a).hexdigest(), "scope_id": scope_a,
                }],
                "claims": [{"claim_id": "C", "claim_kind": "research_evidence_completeness", "scope_id": scope_a, "requirements": [{"domain": empirical.D1}]}],
            }))
            with self.assertRaisesRegex(ValueError, rf"SRC-M41-LEN.*declared {len(raw_a) - 5}, actual {len(raw_a)}"):
                ledger_module.compose_safety_evidence_ledger(bad_len_req)

            bad_sha = "0" * 64
            actual_sha = hashlib.sha256(raw_a).hexdigest()
            bad_sha_req = root / "bad_sha.json"
            bad_sha_req.write_text(json.dumps({
                "schema_id": ledger_module.INPUT_SCHEMA_ID,
                "ledger_id": "TEST-M41-SHA",
                "reports": [{
                    "source_id": "SRC-M41-SHA", "path": "a.json",
                    "bytes": len(raw_a), "sha256": bad_sha, "scope_id": scope_a,
                }],
                "claims": [{"claim_id": "C", "claim_kind": "research_evidence_completeness", "scope_id": scope_a, "requirements": [{"domain": empirical.D1}]}],
            }))
            with self.assertRaisesRegex(ValueError, rf"SRC-M41-SHA.*expected {bad_sha}, actual {actual_sha}"):
                ledger_module.compose_safety_evidence_ledger(bad_sha_req)


if __name__ == "__main__":
    unittest.main()
