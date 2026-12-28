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
import tracemalloc
import unittest
from contextlib import ExitStack, redirect_stderr, redirect_stdout
from decimal import ROUND_DOWN, Decimal, localcontext
from pathlib import Path
from types import MappingProxyType
from unittest import mock

from baseevidence import cross_model_safety_ledger as ledger_module
from baseevidence import genomic_instability_oncogenic_empirical as empirical
from baseevidence.cli import main

REPO_ROOT = Path(__file__).resolve().parents[1]
TEST_DIR = Path(__file__).resolve().parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
EXAMPLE_DIR = REPO_ROOT / "examples" / "cross_model_safety_ledger"
DEMO_INPUT = REPO_ROOT / "examples" / "genomic_instability_oncogenic_empirical_demo.json"
NEW_ARTIFACT = EXAMPLE_DIR / "genomic_instability_oncogenic_empirical.json"
NEW_REQUEST = REPO_ROOT / "examples" / "genomic_instability_oncogenic_empirical_ledger_demo.json"
SCOPE = "SYNTHETIC-TEST-ONLY-scope-not-biological"
DOMAINS = tuple(ledger_module.GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_DOMAINS.values())
SELECTORS = tuple(ledger_module.GENOMIC_SELECTOR_KINDS)
NATIVE = vars(
    sys.modules.get("test_genomic_instability_oncogenic_empirical")
    or importlib.import_module("tests.test_genomic_instability_oncogenic_empirical")
)


class CountingList(list):
    def __init__(
        self, values, counter=None, name=None, *, count_items=False, passthrough_deepcopy=False,
    ):
        super().__init__(values)
        self.counter = counter
        self.name = name
        self.count_items = count_items
        self.passthrough_deepcopy = passthrough_deepcopy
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
        if self.passthrough_deepcopy:
            memo[id(self)] = self
            return self
        copied = type(self)(
            [copy.deepcopy(item, memo) for item in list.__iter__(self)],
            self.counter,
            self.name,
            count_items=self.count_items,
            passthrough_deepcopy=self.passthrough_deepcopy,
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
    report = empirical.assess_genomic_instability_oncogenic_empirical_input(document)
    return report, empirical.encode_genomic_instability_oncogenic_empirical(report)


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


def request_for(source_id, path, raw, scope_id, requirements, claim_kind="research_evidence_completeness", ledger_id="TEST-WAVE28-LEDGER"):
    return {
        "schema_id": ledger_module.INPUT_SCHEMA_ID,
        "ledger_id": ledger_id,
        "reports": [{
            "source_id": source_id, "path": path, "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest(), "scope_id": scope_id,
        }],
        "claims": [{
            "claim_id": "TEST-WAVE28-CLAIM", "claim_kind": claim_kind,
            "scope_id": scope_id, "requirements": requirements,
        }],
    }


def compose_single(raw, scope_id, requirements, *, source_id="TEST-WAVE28-SOURCE", with_biological=False):
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        (root / "report.json").write_bytes(raw)
        request = request_for(source_id, "report.json", raw, scope_id, requirements)
        if with_biological:
            request["claims"].append({
                "claim_id": "TEST-WAVE28-BIOLOGICAL", "claim_kind": "biological_or_clinical",
                "scope_id": scope_id, "requirements": copy.deepcopy(requirements),
            })
        request_path = root / "request.json"
        request_path.write_text(json.dumps(request))
        return ledger_module.compose_safety_evidence_ledger(request_path)


def canonical_requirement(domain, scope_id, **selectors):
    result = {
        "domain": domain, "scope_id": scope_id,
        "region_ids": [], "locus_ids": [], "axis_ids": [],
    }
    for kind in SELECTORS:
        result[kind] = sorted(selectors.get(kind, ()))
    return result


def expected_joint_ids(requirement):
    return sorted(
        f"{kind[:-1]}:{identifier}"
        for kind in SELECTORS
        for identifier in requirement.get(kind, ())
    )


def coverage_for(sources, requirement, claim=None):
    if claim is None:
        claim = {
            "claim_id": "TEST-WAVE28-CLAIM", "claim_kind": "research_evidence_completeness",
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
    )
    return coverage


def finalize_claim(claim_kind, scope_id, coverages):
    claim = {"claim_id": "TEST-WAVE28-FINAL", "claim_kind": claim_kind, "scope_id": scope_id}
    return ledger_module._finalize_claim_record(claim, coverages, [], [])


def native_source_root(source):
    return {
        "dataset_id": source["dataset_id"],
        "scope_key": source["scope_key"],
        "model_class": source["model_class"],
        "design_class": source["design_class"],
        "species_id": source["species_id"],
        "taxonomic_class": source["taxonomic_class"],
        "model_id": source["model_id"],
        "branch_id": source["branch_id"],
        "tissue_or_organ_id": source["tissue_or_organ_id"],
        "population_id": source["population_id"],
        "population_description": source["population_description"],
        "unit_kind": source["unit_kind"],
        "time_origin_id": source["time_origin_id"],
        "time_unit": source["time_unit"],
        "maximum_followup": source["maximum_followup"],
        "dataset_provenance": source["native_dataset_provenance"],
        "research_scope": source["native_research_scope"],
        "index_exposure": source["native_index_exposure"],
        "design_reporting_inventory": source["native_design_reporting_inventory"],
        "observational_design": source["native_observational_design"],
        "cessation_design": source["native_cessation_design"],
        "cessation_summary": source["native_cessation_summary"],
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
        "evidence_gates": source["native_evidence_gates"],
        "domain_summaries": source["native_domain_summaries"],
        "evidence_ledger": source["native_evidence_ledger"],
        "readiness": source["native_readiness"],
        "claim_flags": source["native_claim_flags"],
        "nonclaims": source["native_nonclaims"],
    }


class Wave28GenomicInstabilityOncogenicLedgerBasicChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.demo_input = json.loads(DEMO_INPUT.read_text())
        cls.demo_report, cls.demo_raw = native_report(cls.demo_input)
        cls.complete = {}
        for label, builder in (
            ("animal", NATIVE["measured_animal_document"]),
            ("human_observational", NATIVE["measured_human_observational_document"]),
            ("human_interventional", NATIVE["measured_human_interventional_document"]),
        ):
            document = builder()
            report, raw = native_report(document)
            composed = compose_single(
                raw, document["scope_id"], [{"domain": domain} for domain in DOMAINS],
                source_id=f"TEST-WAVE28-COMPLETE-{label.upper()}", with_biological=True,
            )
            cls.complete[label] = (report, raw, composed, document)
        animal_document = NATIVE["measured_animal_document"]()
        alt_mapping = {
            "TEST-S1": "TEST-WAVE28-ALT-S2",
            "TEST-C1": "TEST-WAVE28-ALT-C2",
            "TEST-organ-1": "TEST-WAVE28-ALT-organ-2",
            "TEST-region-1": "TEST-WAVE28-ALT-region-2",
            "TEST-model-1": "TEST-WAVE28-ALT-model",
        }

        def replace_ids(value):
            if isinstance(value, dict):
                return {key: replace_ids(child) for key, child in value.items()}
            if isinstance(value, list):
                return [replace_ids(child) for child in value]
            if isinstance(value, str):
                if value in alt_mapping:
                    return alt_mapping[value]
                if value.startswith("TEST-O-"):
                    return "TEST-WAVE28-ALT-" + value
                return value
            return value

        alt_document = replace_ids(copy.deepcopy(animal_document))
        alt_document["scope_id"] = "SYNTHETIC-TEST-ONLY-wave28-alt-scope"
        alt_report, alt_raw = native_report(alt_document)
        alt_parsed = ledger_module._parse_report_json(alt_raw, "TEST-WAVE28-ALT-ADAPTER")
        alt_pin = {"path": "alt.json", "bytes": len(alt_raw), "sha256": hashlib.sha256(alt_raw).hexdigest()}
        cls.alt_source = ledger_module._adapt_genomic_instability_oncogenic_empirical(
            "TEST-WAVE28-ALT-SOURCE", alt_parsed, alt_pin, alt_document["scope_id"],
        )
        cls.alt_scope = alt_document["scope_id"]

    def test_domain_schema_selector_and_new_pins(self):
        expected_domains = [
            "exposure_persistence_baseline_and_independent_unit_denominator",
            "chromosomal_structural_instability",
            "somatic_sequence_mutation_and_off_target_editing",
            "clonal_selection_and_expansion",
            "pathology_confirmed_neoplasia_and_tissue_incidence",
            "post_cessation_latency_and_late_surveillance_denominator",
        ]
        self.assertEqual(list(ledger_module.GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_DOMAINS), expected_domains)
        self.assertEqual(tuple(ledger_module.GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_DOMAINS.values()), tuple(empirical.EMPIRICAL_DOMAINS))
        self.assertEqual(empirical.DOMAIN_LEDGER_KEYS, {domain: domain for domain in empirical.EMPIRICAL_DOMAINS})
        self.assertEqual(ledger_module.GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA, "baseevidence-genomic-instability-oncogenic-empirical/1")
        self.assertEqual(ledger_module.GENOMIC_INSTABILITY_ONCOGENIC_SCOPE_KEY, "genomic_instability_oncogenic_empirical")
        self.assertIn(ledger_module.GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA, ledger_module.SUPPORTED_SCHEMAS)
        for domain in DOMAINS:
            self.assertIn(domain, ledger_module.NATIVE_DOMAINS)
        for selector in (
            "model_class_ids", "design_class_ids", "species_ids", "taxonomic_class_ids", "population_ids", "exposure_ids",
            "arm_ids", "arm_role_ids", "control_kind_ids", "stratum_ids", "cohort_ids", "site_ids", "assignment_component_ids",
            "unit_ids", "organ_tissue_ids", "requirement_ids", "role_ids", "assay_ids", "endpoint_kind_ids", "measurement_class_ids",
            "matrix_ids", "qc_profile_ids", "qc_ids", "native_unit_ids", "technical_artifact_kind_ids", "provenance_kind_ids",
            "observation_ids", "observation_status_ids", "detection_status_ids", "phase_ids", "timepoint_ids", "cessation_event_ids",
            "structural_event_class_ids", "mutation_class_ids", "off_target_locus_ids", "locus_ids", "region_ids", "clone_ids",
            "lineage_ids", "selection_scope_ids", "lesion_class_ids", "lesion_behaviour_ids", "pathology_confirmation_status_ids",
            "organism_incidence_status_ids", "disease_temporality_ids", "late_event_type_ids",
            "late_unit_risk_status_ids", "late_unit_risk_bucket_status_ids",
            "terminal_disposition_ids", "terminal_disposition_mirror_ids",
            "post_discontinuation_mirror_ids", "late_risk_set_ids",
        ):
            self.assertIn(selector, SELECTORS)
        for combination_only in ("component_ids", "component_set_ids", "regimen_ids"):
            self.assertNotIn(combination_only, SELECTORS)
        self.assertFalse(any("rechallenge" in selector for selector in SELECTORS))
        demo_input_raw = DEMO_INPUT.read_bytes()
        self.assertEqual(len(demo_input_raw), 11250)
        self.assertEqual(hashlib.sha256(demo_input_raw).hexdigest(), "a3b20feebec186a22406e2e2e391611b75386230243a5bce25859455ccaecac0")
        self.assertEqual(len(self.demo_raw), 41525)
        self.assertEqual(hashlib.sha256(self.demo_raw).hexdigest(), "87d846aedf217ed24807e9b5d620a1879cfb2c99c19e68c6e0c9973278ba084d")
        self.assertEqual(self.demo_raw, NEW_ARTIFACT.read_bytes())
        request_raw = NEW_REQUEST.read_bytes()
        self.assertEqual(len(request_raw), 2722)
        self.assertEqual(hashlib.sha256(request_raw).hexdigest(), "7e24c5a88ef7d735c0d0a767f928edd67f137bcbd641442a94f551c7aebb2fc5")
        request_document = json.loads(request_raw)
        self.assertEqual(request_document["reports"][0]["path"], "cross_model_safety_ledger/genomic_instability_oncogenic_empirical.json")
        self.assertEqual(request_document["reports"][0]["bytes"], len(self.demo_raw))
        self.assertEqual(request_document["reports"][0]["sha256"], hashlib.sha256(self.demo_raw).hexdigest())
        self.assertEqual(request_document["reports"][0]["scope_id"], self.demo_report["scope_id"])
        self.assertEqual({claim["claim_kind"] for claim in request_document["claims"]}, {"research_evidence_completeness", "biological_or_clinical"})
        for claim in request_document["claims"]:
            self.assertEqual([requirement for requirement in claim["requirements"]], [{"domain": domain} for domain in DOMAINS])

    def test_synthetic_failing_demo_nonclaims_and_all_false_claim_flags(self):
        code1, stdout1, stderr1 = invoke_cli(["compose-safety-evidence-ledger", "--request", str(NEW_REQUEST)])
        code2, stdout2, stderr2 = invoke_cli(["compose-safety-evidence-ledger", "--request", str(NEW_REQUEST)])
        self.assertEqual(code1, 0, stderr1)
        self.assertEqual(code2, 0, stderr2)
        self.assertEqual(stdout1, stdout2)
        self.assertEqual(len(stdout1), 320322)
        self.assertEqual(hashlib.sha256(stdout1).hexdigest(), "8b00f8f519b59662e275003b6b79a56f1681bba49bf9438fffb22f9e90dc6579")
        self.assertTrue(stdout1.endswith(b"\n"))
        report = json.loads(stdout1)
        self.assertEqual(len(report["sources"]), 1)
        source = report["sources"][0]
        self.assertEqual(source["schema_id"], ledger_module.GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA)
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
        self.assertEqual(source["native_research_completeness"]["evidence_status"], "not_assessed")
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
        self.assertIn("Genomic-instability/oncogenic empirical intake", "\n".join(report["limitations"]))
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
        parsed = ledger_module._parse_report_json(self.demo_raw, "TEST-WAVE28-DISPATCH")
        pin = {"path": "report.json", "bytes": len(self.demo_raw), "sha256": hashlib.sha256(self.demo_raw).hexdigest()}
        with (
            mock.patch.object(empirical, "assess_genomic_instability_oncogenic_empirical_input", side_effect=AssertionError("public assessor invoked")),
            mock.patch.object(empirical, "encode_genomic_instability_oncogenic_empirical", side_effect=AssertionError("public encoder invoked")),
            mock.patch.object(ledger_module, "_validate_genomic_instability_oncogenic_empirical_report", wraps=empirical._validate_emitted_report) as validator,
        ):
            adapted = ledger_module._adapt_source("TEST-WAVE28-ONCE", parsed, pin, self.demo_report["scope_id"])
            self.assertEqual(validator.call_count, 1)
            self.assertEqual(len(adapted["native_domains"]), 6)
            self.assertEqual(adapted["schema_id"], ledger_module.GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA)
            self.assertTrue(all(value is False for value in adapted["native_claim_flags"].values()))
            self.assertEqual(adapted["native_nonclaims"], empirical.NONCLAIMS)
        with (
            mock.patch.object(empirical, "assess_genomic_instability_oncogenic_empirical_input", side_effect=AssertionError("public assessor invoked")),
            mock.patch.object(empirical, "encode_genomic_instability_oncogenic_empirical", side_effect=AssertionError("public encoder invoked")),
            mock.patch.object(ledger_module, "_validate_genomic_instability_oncogenic_empirical_report", wraps=empirical._validate_emitted_report) as validator,
        ):
            report = ledger_module.compose_safety_evidence_ledger(NEW_REQUEST)
            self.assertEqual(validator.call_count, 1)
            encoded = ledger_module.encode_safety_evidence_ledger(report)
            self.assertEqual(len(encoded), 320322)
            self.assertEqual(hashlib.sha256(encoded).hexdigest(), "8b00f8f519b59662e275003b6b79a56f1681bba49bf9438fffb22f9e90dc6579")
        document = NATIVE["measured_animal_document"]()
        report, raw = native_report(document)
        self.assertEqual(report["research_completeness"]["maximum_positive_claim"], empirical.MAXIMUM_POSITIVE_CLAIM)
        parsed_complete = ledger_module._parse_report_json(raw, "TEST-WAVE28-COMPLETE")
        complete_pin = {"path": "complete.json", "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
        with (
            mock.patch.object(empirical, "assess_genomic_instability_oncogenic_empirical_input", side_effect=AssertionError("public assessor invoked")),
            mock.patch.object(empirical, "encode_genomic_instability_oncogenic_empirical", side_effect=AssertionError("public encoder invoked")),
            mock.patch.object(ledger_module, "_validate_genomic_instability_oncogenic_empirical_report", wraps=empirical._validate_emitted_report) as validator,
        ):
            adapted = ledger_module._adapt_genomic_instability_oncogenic_empirical(
                "TEST-WAVE28-COMPLETE", parsed_complete, complete_pin, document["scope_id"],
            )
            self.assertEqual(validator.call_count, 1)
            self.assertEqual(len(adapted["native_domains"]), 6)
            self.assertTrue(all(
                item["evidence_status"] == "measured_complete_for_research_evidence"
                for item in adapted["native_domains"]
            ))
            d6 = adapted["native_domains"][5]
            mirrors = [
                item for item in d6["native_identifier_statuses"]
                if item.get("occurrence_origin") == "native_genomic_d6_mirror"
            ]
            self.assertEqual(len(mirrors), 4)
            for mirror in mirrors:
                self.assertEqual(mirror["status"], "measured_context_only_genomic_mirror")
                self.assertFalse(mirror["coverage_eligible"])
                self.assertEqual(mirror["coverage_status"], "insufficient")
                self.assertIn("genomic_mirror_context_only_not_eligible", mirror["coverage_ineligibility_codes"])
                pointer_value = resolve_json_pointer(
                    {"units": adapted["native_units"]},
                    mirror["json_pointer"],
                )
                self.assertIsInstance(pointer_value, str)
            self.assertTrue(all(value is False for value in adapted["native_claim_flags"].values()))
            self.assertTrue(all(value is False for value in adapted["native_readiness"].values() if isinstance(value, bool)))
            self.assertEqual(adapted["native_research_completeness"]["maximum_positive_claim"], "eligible_for_scoped_human_review")

    def test_forged_schema_identity_claim_and_native_mirror_rejections(self):
        parsed = ledger_module._parse_report_json(self.demo_raw, "TEST-WAVE28-FORGED")
        pin = {"path": "report.json", "bytes": len(self.demo_raw), "sha256": hashlib.sha256(self.demo_raw).hexdigest()}
        for field, mutate, expected in (
            ("schema", lambda report: report.__setitem__("schema_id", ledger_module.GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA + "-forged"), "schema"),
            ("scope", lambda report: report.__setitem__("scope_id", "TEST-WAVE28-WRONG-SCOPE"), "scope_id"),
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
                ledger_module, "_validate_genomic_instability_oncogenic_empirical_report",
                side_effect=AssertionError("identity/raw must fail before native validator"),
            ):
                with self.assertRaisesRegex(ValueError, expected):
                    ledger_module._adapt_genomic_instability_oncogenic_empirical(
                        "TEST-WAVE28-FORGED-" + field, forged, pin, self.demo_report["scope_id"], _preflight_only=True,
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
                lambda report: report["readiness"]["clinical_efficacy_established"].__setitem__("claim_supported", True),
                "inconsistent|invalid",
            ),
            (
                "late_risk_mirror",
                lambda report: report["domain_summaries"][empirical.D6].__setitem__("late_risk_set_mirror", [{"forged": True}]),
                "inconsistent|invalid|mirror",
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
                ledger_module, "_validate_genomic_instability_oncogenic_empirical_report",
                wraps=empirical._validate_emitted_report,
            ) as validator:
                with self.assertRaisesRegex(ValueError, expected):
                    ledger_module._adapt_genomic_instability_oncogenic_empirical(
                        "TEST-WAVE28-NATIVE-FORGED-" + field, forged, pin, self.demo_report["scope_id"], _preflight_only=True,
                    )
                self.assertEqual(validator.call_count, 1)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "report.json").write_bytes(self.demo_raw)
            request = {
                "schema_id": ledger_module.INPUT_SCHEMA_ID,
                "ledger_id": "TEST-WAVE28-BAD-PIN",
                "reports": [{
                    "source_id": "TEST-WAVE28-BAD-PIN", "path": "report.json", "bytes": len(self.demo_raw),
                    "sha256": "0" * 64, "scope_id": self.demo_report["scope_id"],
                }],
                "claims": [{
                    "claim_id": "TEST-WAVE28-BAD-PIN", "claim_kind": "research_evidence_completeness",
                    "scope_id": self.demo_report["scope_id"], "requirements": [{"domain": empirical.D1}],
                }],
            }
            request_path = root / "request.json"
            request_path.write_text(json.dumps(request))
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                ledger_module.compose_safety_evidence_ledger(request_path)

    def test_all_29_artifact_request_and_12_composed_pins_unchanged_without_legacy_leakage(self):
        pre_wave28_artifact_request_pins = {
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
        }
        wave28_artifact_request_pins = {
            "genomic_instability_oncogenic_empirical.json": "87d846aedf217ed24807e9b5d620a1879cfb2c99c19e68c6e0c9973278ba084d",
            "genomic_instability_oncogenic_empirical_ledger_demo.json": "7e24c5a88ef7d735c0d0a767f928edd67f137bcbd641442a94f551c7aebb2fc5",
        }
        root_demo_names = {
            "combination_interaction_empirical_ledger_demo.json",
            "regenerative_repair_empirical_ledger_demo.json",
            "genomic_instability_oncogenic_empirical_ledger_demo.json",
        }

        def pin_path(name):
            return REPO_ROOT / "examples" / name if name in root_demo_names else EXAMPLE_DIR / name

        self.assertEqual(len(pre_wave28_artifact_request_pins), 27)
        self.assertEqual(len(wave28_artifact_request_pins), 2)
        self.assertEqual(
            len(pre_wave28_artifact_request_pins) + len(wave28_artifact_request_pins),
            29,
        )
        for name, digest in pre_wave28_artifact_request_pins.items():
            path = pin_path(name)
            raw = path.read_bytes()
            self.assertEqual(hashlib.sha256(raw).hexdigest(), digest, name)
            for vocabulary in (
                b"genomic_adapter",
                b"genomic_projected",
                ledger_module.GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA.encode("ascii"),
            ):
                self.assertNotIn(vocabulary, raw, name)
        for name, digest in wave28_artifact_request_pins.items():
            path = pin_path(name)
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), digest, name)
        pre_wave28_composed_pins = {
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
        }
        wave28_composed_pins = {
            "genomic_instability_oncogenic_empirical_ledger_demo.json": "8b00f8f519b59662e275003b6b79a56f1681bba49bf9438fffb22f9e90dc6579",
        }
        self.assertEqual(len(pre_wave28_composed_pins), 11)
        self.assertEqual(len(wave28_composed_pins), 1)
        self.assertEqual(
            len(pre_wave28_composed_pins) + len(wave28_composed_pins),
            12,
        )
        forbidden = (
            b"genomic_adapter",
            b"genomic_projected",
            b"genomic_mirror_context_only_not_eligible",
            b"genomic_instability_oncogenic_joint_occurrence_gap",
            b"Genomic-instability/oncogenic empirical intake",
            ledger_module.GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA.encode("ascii"),
        )
        for name, digest in pre_wave28_composed_pins.items():
            output = ledger_module.encode_safety_evidence_ledger(
                ledger_module.compose_safety_evidence_ledger(pin_path(name))
            )
            self.assertEqual(hashlib.sha256(output).hexdigest(), digest, name)
            for vocabulary in forbidden:
                self.assertNotIn(vocabulary, output, name)
        for name, digest in wave28_composed_pins.items():
            output = ledger_module.encode_safety_evidence_ledger(
                ledger_module.compose_safety_evidence_ledger(pin_path(name))
            )
            self.assertEqual(hashlib.sha256(output).hexdigest(), digest, name)
            self.assertIn(ledger_module.GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA.encode("ascii"), output)

    def test_cli_stdout_file_no_clobber_and_malformed_native_source_basic(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shutil.copytree(EXAMPLE_DIR, root / "cross_model_safety_ledger")
            request_path = root / "request.json"
            request_path.write_bytes(NEW_REQUEST.read_bytes())
            code, expected, stderr = invoke_cli(["compose-safety-evidence-ledger", "--request", str(request_path)])
            self.assertEqual(code, 0, stderr)
            self.assertEqual(len(expected), 320322)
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
            (root / "cross_model_safety_ledger" / "genomic_instability_oncogenic_empirical.json").write_bytes(b'{"schema_id":')
            malformed_output = root / "malformed-output.json"
            code, printed, stderr = invoke_cli(["compose-safety-evidence-ledger", "--request", str(request_path), "--out", str(malformed_output)])
            self.assertEqual(code, 2)
            self.assertEqual(printed, b"")
            self.assertFalse(malformed_output.exists())

    def eligible_occurrences(self, source):
        for domain in source["native_domains"]:
            for item in domain["native_identifier_statuses"]:
                if (
                    item.get("occurrence_origin") == "native_observation_assessment"
                    and item.get("coverage_eligible") is True
                    and item.get("native_scheduled_coverage_eligible") is True
                ):
                    yield domain["domain"], item

    def mirror_occurrences(self, source):
        for domain in source["native_domains"]:
            for item in domain["native_identifier_statuses"]:
                if item.get("occurrence_origin") == "native_genomic_d6_mirror":
                    yield domain["domain"], item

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
            "native_cessation_design": "cessation_design",
            "native_cessation_summary": "cessation_summary",
            "native_readiness": "readiness",
            "native_claim_flags": "claim_flags",
            "native_nonclaims": "nonclaims",
        }
        derived_kinds = {
            "lineage_ids", "late_risk_set_ids", "late_unit_risk_status_ids",
            "late_unit_risk_bucket_status_ids", "terminal_disposition_mirror_ids",
            "post_discontinuation_mirror_ids",
        }
        for label in ("animal", "human_observational", "human_interventional"):
            report, raw, composed, _document = self.complete[label]
            source = composed["sources"][0]
            scope = source["scope_id"]
            self.assertEqual(source["schema_id"], ledger_module.GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA)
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
                self.assertEqual(
                    resolve_json_pointer(root, domain_record["json_pointer"]),
                    report["evidence_gates"][domain],
                )
                self.assertEqual(domain_record["native_evidence_snapshot"]["native_evidence_ledger"], report["evidence_ledger"][domain])
                self.assertEqual(
                    domain_record["native_evidence_snapshot"]["native_requirements"],
                    [item for item in report["requirements"] if item["domain"] == domain],
                )
                self.assertEqual(
                    domain_record["native_evidence_snapshot"]["native_observations"],
                    [item for item in report["observations"] if item["domain"] == domain],
                )
                self.assertEqual(
                    domain_record["native_evidence_snapshot"]["native_observation_assessments"],
                    [item for item in report["observation_assessments"] if item["domain"] == domain],
                )
                occurrences = [
                    item for item in domain_record["native_identifier_statuses"]
                    if item.get("occurrence_origin") == "native_observation_assessment"
                ]
                self.assertTrue(occurrences)
                sample = occurrences if label == "animal" else occurrences[:3]
                for item in sample:
                    self.assertEqual(
                        resolve_json_pointer(root, item["json_pointer"]),
                        item["native_occurrence_context"]["native_observation_assessment"],
                    )
                    for kind, identifiers in item["native_identifier_ids"].items():
                        self.assertTrue(identifiers)
                        for identifier in identifiers:
                            self.assertIn(kind, SELECTORS)
                    self.assertEqual(item["native_occurrence_context"]["native_observation"]["observation_id"], item["native_identifier_ids"]["observation_ids"][0])
                mirrors = [
                    item for item in domain_record["native_identifier_statuses"]
                    if item.get("occurrence_origin") == "native_genomic_d6_mirror"
                ]
                for mirror in mirrors:
                    self.assertEqual(
                        resolve_json_pointer(root, mirror["json_pointer"]),
                        mirror["native_occurrence_context"]["scope"]["terminal_disposition"],
                    )
                    self.assertEqual(mirror["status"], "measured_context_only_genomic_mirror")
                    self.assertFalse(mirror["coverage_eligible"])
            if label == "animal":
                for domain_record in source["native_domains"]:
                    for kind, pointer_map in domain_record["native_identifier_pointers"].items():
                        for identifier, pointer in pointer_map.items():
                            resolved = resolve_json_pointer(root, pointer)
                            if kind in derived_kinds:
                                self.assertIsNotNone(resolved)
                            elif kind == "timepoint_ids":
                                self.assertEqual(ledger_module._canonical_genomic_number(resolved), identifier)
                            elif isinstance(resolved, list):
                                self.assertIn(identifier, resolved)
                            else:
                                self.assertEqual(str(resolved), identifier, f"{kind}:{identifier}@{pointer}")
            claims = {item["claim_kind"]: item for item in composed["claims"]}
            research_claim = claims["research_evidence_completeness"]
            self.assertEqual(research_claim["status"], "eligible_for_scoped_human_review")
            self.assertTrue(research_claim["claim_supported"])
            self.assertEqual(research_claim["human_review_authorization"], "eligible_for_scoped_human_review_only")
            self.assertEqual(research_claim["blocking_codes"], [])
            biological_claim = claims["biological_or_clinical"]
            self.assertEqual(biological_claim["status"], "blocked_biological_or_clinical_nonclaim")
            self.assertFalse(biological_claim["claim_supported"])
            self.assertEqual(biological_claim["human_review_authorization"], "not_eligible")
            self.assertIn("biological_or_clinical_claim_not_supported_by_source_schemas", biological_claim["blocking_codes"])
            self.assertEqual(len(composed["coverage"]), 12)
            self.assertTrue(all(item["status"] == "satisfied_measured_complete" for item in composed["coverage"]))
            self.assertTrue(all(value is False for value in composed["readiness"].values() if isinstance(value, bool)))
            for code in empirical.NONCLAIMS:
                self.assertIn(code, composed["readiness"]["nonclaim_codes"])
            for domain in DOMAINS:
                domain_coverage = coverage_for([source], canonical_requirement(domain, scope))
                self.assertEqual(domain_coverage["status"], "satisfied_measured_complete")
                self.assertEqual(domain_coverage["coverage_status"], "measured_complete")
                self.assertEqual(domain_coverage["blocking_codes"], [])
            failed = coverage_for(
                [source],
                canonical_requirement(DOMAINS[1], scope, observation_ids=["TEST-WAVE28-UNKNOWN-OBSERVATION"]),
            )
            self.assertEqual(failed["status"], "blocked_missing")
            good = coverage_for([source], canonical_requirement(DOMAINS[0], scope))
            mixed_claim = finalize_claim("research_evidence_completeness", scope, [good, failed])
            self.assertNotEqual(mixed_claim["status"], "eligible_for_scoped_human_review")
            self.assertFalse(mixed_claim["claim_supported"])
            biological_mixed = finalize_claim("biological_or_clinical", scope, [good, failed])
            self.assertEqual(biological_mixed["status"], "blocked_biological_or_clinical_nonclaim")
            self.assertFalse(biological_mixed["claim_supported"])

    def test_whole_occurrence_anti_stitching_axes_registry_and_source(self):
        animal_report, animal_raw, animal_composed, animal_document = self.complete["animal"]
        source = animal_composed["sources"][0]
        scope = source["scope_id"]
        alt_source = self.alt_source
        self.assertNotEqual(alt_source["scope_id"], scope)

        def pairs_for(kind, source_value):
            found = []
            for domain_name, item in self.eligible_occurrences(source_value):
                identifiers = item["native_identifier_ids"]
                if identifiers.get(kind) and identifiers.get("observation_ids"):
                    found.append((domain_name, item, identifiers[kind]))
            return found

        for kind in (
            "unit_ids", "arm_ids", "assay_ids", "timepoint_ids", "clone_ids",
            "lesion_class_ids", "pathology_confirmation_status_ids", "late_event_type_ids",
            "late_risk_set_ids",
        ):
            found = pairs_for(kind, source)
            self.assertTrue(found, kind)
            domain_name, occurrence_a, values_a = found[0]
            alternative = None
            for other_domain, other, values in found:
                if other_domain != domain_name:
                    continue
                candidate = next((value for value in values if value not in values_a), None)
                if candidate is not None:
                    alternative = candidate
                    break
            self.assertIsNotNone(alternative, kind)
            observation_id = occurrence_a["native_identifier_ids"]["observation_ids"][0]
            full_requirement = canonical_requirement(
                domain_name, scope, observation_ids=[observation_id], **{kind: [values_a[0]]},
            )
            full_coverage = coverage_for([source], full_requirement)
            self.assertEqual(full_coverage["status"], "satisfied_measured_complete", kind)
            self.assertEqual(full_coverage["joint_occurrence_gap_ids"], [], kind)
            wrong_requirement = canonical_requirement(
                domain_name, scope, observation_ids=[observation_id], **{kind: [alternative]},
            )
            wrong_coverage = coverage_for([source], wrong_requirement)
            self.assertEqual(wrong_coverage["status"], "blocked_missing", kind)
            self.assertIn("genomic_instability_oncogenic_joint_occurrence_gap", wrong_coverage["blocking_codes"])
            self.assertEqual(wrong_coverage["joint_occurrence_gap_ids"], expected_joint_ids(wrong_requirement))
            self.assertNotIn("requested_identifier_gap", wrong_coverage["blocking_codes"])
        for kind in ("stratum_ids", "cohort_ids", "organ_tissue_ids", "tissue_or_organ_ids", "model_ids"):
            found = pairs_for(kind, source)
            self.assertTrue(found, kind)
            domain_name, occurrence_a, values_a = found[0]
            alternative = None
            for other_domain, other, values in pairs_for(kind, alt_source):
                if other_domain != domain_name:
                    continue
                candidate = next((value for value in values if value not in values_a), None)
                if candidate is not None:
                    alternative = candidate
                    break
            self.assertIsNotNone(alternative, kind)
            observation_id = occurrence_a["native_identifier_ids"]["observation_ids"][0]
            full_requirement = canonical_requirement(
                domain_name, scope, observation_ids=[observation_id], **{kind: [values_a[0]]},
            )
            self.assertEqual(coverage_for([source], full_requirement)["status"], "satisfied_measured_complete", kind)
            wrong_requirement = canonical_requirement(
                domain_name, scope, observation_ids=[observation_id], **{kind: [alternative]},
            )
            wrong_coverage = coverage_for([source], wrong_requirement)
            self.assertEqual(wrong_coverage["status"], "blocked_missing", kind)
            self.assertIn("genomic_instability_oncogenic_joint_occurrence_gap", wrong_coverage["blocking_codes"])
            self.assertIn("requested_identifier_gap", wrong_coverage["blocking_codes"])
            self.assertEqual(wrong_coverage["joint_occurrence_gap_ids"], expected_joint_ids(wrong_requirement))
        mirrors = list(self.mirror_occurrences(source))
        self.assertEqual(len(mirrors), 4)
        mirror_a = mirrors[0][1]
        mirror_b = next(item for _domain, item in mirrors if item["native_identifier_ids"]["unit_ids"] != mirror_a["native_identifier_ids"]["unit_ids"])
        unit_a = mirror_a["native_identifier_ids"]["unit_ids"][0]
        unit_b = mirror_b["native_identifier_ids"]["unit_ids"][0]
        for kind in ("terminal_disposition_mirror_ids", "post_discontinuation_mirror_ids"):
            mirror_id = mirror_a["native_identifier_ids"][kind][0]
            full_requirement = canonical_requirement(
                DOMAINS[5], scope, unit_ids=[unit_a], **{kind: [mirror_id]},
            )
            full_coverage = coverage_for([source], full_requirement)
            self.assertEqual(full_coverage["joint_occurrence_gap_ids"], [])
            self.assertEqual(full_coverage["status"], "blocked_insufficient")
            self.assertIn("genomic_mirror_context_only_not_eligible", full_coverage["blocking_codes"])
            wrong_requirement = canonical_requirement(
                DOMAINS[5], scope, unit_ids=[unit_b], **{kind: [mirror_id]},
            )
            wrong_coverage = coverage_for([source], wrong_requirement)
            self.assertEqual(wrong_coverage["status"], "blocked_missing")
            self.assertIn("genomic_instability_oncogenic_joint_occurrence_gap", wrong_coverage["blocking_codes"])
            self.assertEqual(wrong_coverage["joint_occurrence_gap_ids"], expected_joint_ids(wrong_requirement))
        d1_pairs = pairs_for("requirement_ids", source)
        d1_a = next(item for domain_name, item, _values in d1_pairs if domain_name == DOMAINS[0])
        req_a = d1_a["native_identifier_ids"]["requirement_ids"][0]
        obs_a = d1_a["native_identifier_ids"]["observation_ids"][0]
        d1_b = next(
            item for domain_name, item, _values in d1_pairs
            if domain_name == DOMAINS[0] and item["native_identifier_ids"]["requirement_ids"] != [req_a]
        )
        req_b = d1_b["native_identifier_ids"]["requirement_ids"][0]
        full_requirement = canonical_requirement(DOMAINS[0], scope, observation_ids=[obs_a], requirement_ids=[req_a])
        self.assertEqual(coverage_for([source], full_requirement)["status"], "satisfied_measured_complete")
        wrong_requirement = canonical_requirement(DOMAINS[0], scope, observation_ids=[obs_a], requirement_ids=[req_b])
        wrong_coverage = coverage_for([source], wrong_requirement)
        self.assertEqual(wrong_coverage["status"], "blocked_missing")
        self.assertIn("genomic_instability_oncogenic_joint_occurrence_gap", wrong_coverage["blocking_codes"])
        self.assertEqual(wrong_coverage["joint_occurrence_gap_ids"], expected_joint_ids(wrong_requirement))
        alt_model = next(
            item["native_identifier_ids"]["model_ids"][0]
            for _domain, item in self.eligible_occurrences(alt_source)
            if item["native_identifier_ids"].get("model_ids")
        )
        source_stitch = canonical_requirement(DOMAINS[0], scope, observation_ids=[obs_a], model_ids=[alt_model])
        source_coverage = coverage_for([source], source_stitch)
        self.assertEqual(source_coverage["status"], "blocked_missing")
        self.assertIn("genomic_instability_oncogenic_joint_occurrence_gap", source_coverage["blocking_codes"])
        self.assertIn("requested_identifier_gap", source_coverage["blocking_codes"])
        self.assertEqual(source_coverage["joint_occurrence_gap_ids"], expected_joint_ids(source_stitch))
        same_scope_alt = copy.deepcopy(alt_source)
        same_scope_alt["scope_id"] = scope
        same_scope_alt["source_id"] = "TEST-WAVE28-ALT-SAME-SCOPE"
        two_source_coverage = coverage_for([source, same_scope_alt], source_stitch)
        self.assertNotEqual(two_source_coverage["status"], "satisfied_measured_complete")
        self.assertIn("genomic_instability_oncogenic_joint_occurrence_gap", two_source_coverage["blocking_codes"])
        self.assertEqual(two_source_coverage["joint_occurrence_gap_ids"], expected_joint_ids(source_stitch))

    def test_missing_id_backfill_qc_only_and_d6_mirror_context_only(self):
        animal_report, animal_raw, animal_composed, animal_document = self.complete["animal"]
        source = animal_composed["sources"][0]
        scope = source["scope_id"]
        unknown = "TEST-WAVE28-MISSING-OBSERVATION"
        missing = coverage_for([source], canonical_requirement(DOMAINS[0], scope, observation_ids=[unknown]))
        self.assertEqual(missing["status"], "blocked_missing")
        self.assertEqual(missing["missing_observation_ids"], [unknown])
        self.assertEqual(missing["gap_ids"], [f"observation_id:{unknown}"])
        self.assertIn("requested_identifier_gap", missing["blocking_codes"])
        self.assertEqual(missing["native_identifier_statuses"], [])
        document = copy.deepcopy(animal_document)
        late_requirement = next(
            item for item in document["requirements"]
            if item["domain"] == empirical.D6 and item["role"] == "late_surveillance_ascertainment"
        )
        target_assay = late_requirement["assay_id"]
        affected = {
            item["requirement_id"] for item in document["requirements"]
            if item["assay_id"] == target_assay
        }
        qc_record = next(
            item for item in document["qc_records"]
            if item["requirement_id"] == late_requirement["requirement_id"]
        )
        d4_requirement = next(item for item in document["requirements"] if item["domain"] == empirical.D4)
        d4_arm = next(item for item in document["arms"] if item["arm_id"] == d4_requirement["arm_id"])
        d4_unit = d4_arm["analyzed_unit_ids"][0]
        document["observations"] = [
            item for item in document["observations"]
            if item["requirement_id"] not in affected and item["domain"] != empirical.D4
        ]
        qc_report, qc_raw = native_report(document)
        qc_parsed = ledger_module._parse_report_json(qc_raw, "TEST-WAVE28-QC-ONLY")
        qc_pin = {"path": "qc.json", "bytes": len(qc_raw), "sha256": hashlib.sha256(qc_raw).hexdigest()}
        qc_source = ledger_module._adapt_genomic_instability_oncogenic_empirical(
            "TEST-WAVE28-QC-SOURCE", qc_parsed, qc_pin, document["scope_id"],
        )
        qc_requirement = canonical_requirement(
            empirical.D6, scope,
            requirement_ids=[late_requirement["requirement_id"]],
            qc_ids=[qc_record["qc_id"]],
            assay_ids=[target_assay],
        )
        qc_coverage = coverage_for([qc_source], qc_requirement)
        self.assertEqual(qc_coverage["status"], "blocked_missing")
        self.assertEqual(qc_coverage["coverage_status"], "not_assessed")
        for code in (
            "genomic_instability_oncogenic_joint_occurrence_gap",
            "genomic_qc_only_not_measurement",
            "genomic_assay_qc_only_not_measurement",
            "genomic_requirement_id_not_observed",
            "native_identifier_not_assessed",
        ):
            self.assertIn(code, qc_coverage["blocking_codes"])
        qc_root = native_source_root(qc_source)
        qc_statuses = {(item["id_kind"], item["id"]): item for item in qc_coverage["native_identifier_statuses"]}
        self.assertEqual(
            qc_statuses[("requirement_id", late_requirement["requirement_id"])]["status"],
            "not_assessed",
        )
        self.assertEqual(
            qc_statuses[("qc_id", qc_record["qc_id"])]["status"],
            "not_assessed",
        )
        self.assertEqual(
            qc_statuses[("assay_id", target_assay)]["status"],
            "not_assessed",
        )
        self.assertIn("genomic_qc_only_not_measurement", qc_statuses[("qc_id", qc_record["qc_id"])]["coverage_ineligibility_codes"])
        self.assertIn("genomic_assay_qc_only_not_measurement", qc_statuses[("assay_id", target_assay)]["coverage_ineligibility_codes"])
        for (id_kind, identifier), item in qc_statuses.items():
            self.assertEqual(item["occurrence_origin"], "native_registry_backfill")
            self.assertFalse(item["coverage_eligible"])
            resolved = resolve_json_pointer(qc_root, item["json_pointer"])
            self.assertEqual(str(resolved), identifier)
        unit_requirement = canonical_requirement(
            empirical.D4, scope,
            requirement_ids=[d4_requirement["requirement_id"]],
            unit_ids=[d4_unit],
        )
        unit_coverage = coverage_for([qc_source], unit_requirement)
        self.assertEqual(unit_coverage["status"], "blocked_missing")
        self.assertEqual(unit_coverage["coverage_status"], "not_assessed")
        unit_statuses = {(item["id_kind"], item["id"]): item for item in unit_coverage["native_identifier_statuses"]}
        self.assertIn("genomic_unit_id_not_observed", unit_statuses[("unit_id", d4_unit)]["coverage_ineligibility_codes"])
        self.assertIn("genomic_requirement_id_not_observed", unit_statuses[("requirement_id", d4_requirement["requirement_id"])]["coverage_ineligibility_codes"])
        mirrors = list(self.mirror_occurrences(source))
        self.assertEqual(len(mirrors), 4)
        mirror = mirrors[0][1]
        unit_id = mirror["native_identifier_ids"]["unit_ids"][0]
        terminal_id = mirror["native_identifier_ids"]["terminal_disposition_mirror_ids"][0]
        post_id = mirror["native_identifier_ids"]["post_discontinuation_mirror_ids"][0]
        self.assertEqual(mirror["status"], "measured_context_only_genomic_mirror")
        self.assertFalse(mirror["coverage_eligible"])
        self.assertEqual(mirror["coverage_status"], "insufficient")
        self.assertIn("genomic_mirror_context_only_not_eligible", mirror["coverage_ineligibility_codes"])
        self.assertEqual(
            resolve_json_pointer(native_source_root(source), mirror["json_pointer"]),
            mirror["native_occurrence_context"]["scope"]["terminal_disposition"],
        )
        for selector, identifier in (
            ("terminal_disposition_mirror_ids", terminal_id),
            ("post_discontinuation_mirror_ids", post_id),
        ):
            only_mirror = coverage_for([source], canonical_requirement(empirical.D6, scope, **{selector: [identifier]}))
            self.assertEqual(only_mirror["status"], "blocked_insufficient")
            self.assertEqual(only_mirror["coverage_status"], "insufficient")
            self.assertEqual(
                sorted(only_mirror["blocking_codes"]),
                ["genomic_mirror_context_only_not_eligible", "native_genomic_mirror_context_only"],
            )
            with_observation = canonical_requirement(
                empirical.D6, scope, unit_ids=[unit_id], **{selector: [identifier]},
            )
            self.assertEqual(coverage_for([source], with_observation)["status"], "blocked_insufficient")
            d6_observation = next(
                item for domain_name, item in self.eligible_occurrences(source)
                if domain_name == empirical.D6 and item["native_identifier_ids"].get("observation_ids")
            )
            obs_id = d6_observation["native_identifier_ids"]["observation_ids"][0]
            mixed = canonical_requirement(
                empirical.D6, scope, observation_ids=[obs_id], **{selector: [identifier]},
            )
            mixed_coverage = coverage_for([source], mixed)
            self.assertEqual(mixed_coverage["status"], "blocked_missing")
            self.assertIn("genomic_instability_oncogenic_joint_occurrence_gap", mixed_coverage["blocking_codes"])
        unit_only = coverage_for([source], canonical_requirement(empirical.D6, scope, unit_ids=[unit_id]))
        self.assertEqual(unit_only["status"], "satisfied_measured_complete")

    def test_state_visibility_and_no_biological_promotion(self):
        animal_report, animal_raw, animal_composed, animal_document = self.complete["animal"]
        source = animal_composed["sources"][0]
        scope = source["scope_id"]
        occurrences = [
            item for _domain, item in self.eligible_occurrences(source)
        ]
        by_status = {status: next(item for item in occurrences if item["status"] == status) for status in (
            "measured_positive_declared", "measured_negative_declared", "measured_observed_zero_declared",
        )}
        for status, occurrence in by_status.items():
            domain_name = occurrence["native_occurrence_context"]["scope"]["domain"]
            observation_id = occurrence["native_identifier_ids"]["observation_ids"][0]
            coverage = coverage_for(
                [source], canonical_requirement(domain_name, scope, observation_ids=[observation_id]),
            )
            self.assertEqual(coverage["status"], "satisfied_measured_complete", status)
            self.assertEqual(coverage["coverage_status"], "measured_complete", status)
            research_claim = finalize_claim("research_evidence_completeness", scope, [coverage])
            self.assertEqual(research_claim["status"], "eligible_for_scoped_human_review")
            biological_claim = finalize_claim("biological_or_clinical", scope, [coverage])
            self.assertEqual(biological_claim["status"], "blocked_biological_or_clinical_nonclaim")
            self.assertFalse(biological_claim["claim_supported"])
        document = copy.deepcopy(animal_document)
        requirements_by_id = {item["requirement_id"]: item for item in document["requirements"]}
        bounded = next(
            item for item in document["observations"]
            if item["domain"] == empirical.D4
            and requirements_by_id[item["requirement_id"]]["role"] == "variant_allele_fraction"
        )
        bounded.update(detection_status="below_lod", native_value=None, vaf=None, ccf=None, native_text=None)
        d3_measured = [
            item for item in document["observations"]
            if item["domain"] == empirical.D3 and item["status"] == "measured"
        ]
        unknown = d3_measured[0]
        unknown.update(status="unknown", status_reason="TEST-WAVE28-UNKNOWN", detection_status="unknown", native_value=None, native_text=None)
        not_assessed = d3_measured[1]
        not_assessed.update(status="not_assessed", status_reason="TEST-WAVE28-NOT-ASSESSED", detection_status="unknown", native_value=None, native_text=None)
        synthetic = d3_measured[2]
        synthetic["provenance"]["record_kind"] = "synthetic"
        derived = d3_measured[3]
        derived["provenance"]["record_kind"] = "derived"
        model = d3_measured[4]
        model["provenance"]["record_kind"] = "model"
        inferred = d3_measured[5]
        inferred["provenance"]["record_kind"] = "inferred"
        state_report, state_raw = native_report(document)
        state_parsed = ledger_module._parse_report_json(state_raw, "TEST-WAVE28-STATES")
        state_pin = {"path": "states.json", "bytes": len(state_raw), "sha256": hashlib.sha256(state_raw).hexdigest()}
        state_source = ledger_module._adapt_genomic_instability_oncogenic_empirical(
            "TEST-WAVE28-STATES-SOURCE", state_parsed, state_pin, document["scope_id"],
        )
        state_occurrences = {
            item["native_identifier_ids"]["observation_ids"][0]: item
            for _domain, item in self.eligible_or_all_occurrences(state_source)
        }
        expectations = {
            bounded["observation_id"]: ("measured_bound_declared", True, "measured_complete", "satisfied_measured_complete", None),
            unknown["observation_id"]: ("unknown", False, "insufficient", "blocked_unevaluable", "native_identifier_status_not_measured"),
            not_assessed["observation_id"]: ("not_assessed", False, "not_assessed", "blocked_missing", "native_identifier_not_assessed"),
            synthetic["observation_id"]: ("synthetic_declared", False, "synthetic", "blocked_synthetic", "native_identifier_synthetic"),
            derived["observation_id"]: ("derived_only_declared", False, "inferred", "blocked_unevaluable", "native_identifier_derived_only"),
            model["observation_id"]: ("model_only_declared", False, "synthetic", "blocked_synthetic", "native_identifier_model_only"),
            inferred["observation_id"]: ("inferred_only", False, "inferred", "blocked_unevaluable", "native_identifier_inferred_only"),
        }
        for observation_id, (native_status, eligible, coverage_status, expected_status, expected_code) in expectations.items():
            occurrence = state_occurrences[observation_id]
            self.assertEqual(occurrence["status"], native_status, observation_id)
            self.assertEqual(occurrence["coverage_eligible"], eligible, observation_id)
            self.assertEqual(occurrence["coverage_status"], coverage_status, observation_id)
            domain_name = occurrence["native_occurrence_context"]["scope"]["domain"]
            coverage = coverage_for(
                [state_source], canonical_requirement(domain_name, scope, observation_ids=[observation_id]),
            )
            self.assertEqual(coverage["status"], expected_status, observation_id)
            if expected_code is not None:
                self.assertIn(expected_code, coverage["blocking_codes"], observation_id)
            research_claim = finalize_claim("research_evidence_completeness", scope, [coverage])
            biological_claim = finalize_claim("biological_or_clinical", scope, [coverage])
            self.assertEqual(biological_claim["status"], "blocked_biological_or_clinical_nonclaim")
            self.assertFalse(biological_claim["claim_supported"])
            if eligible:
                self.assertEqual(research_claim["status"], "eligible_for_scoped_human_review")
                self.assertTrue(research_claim["claim_supported"])
            else:
                self.assertNotEqual(research_claim["status"], "eligible_for_scoped_human_review")
                self.assertFalse(research_claim["claim_supported"])
        self.assertTrue(all(value is False for value in state_source["native_claim_flags"].values()))
        self.assertIn(
            state_source["native_research_completeness"]["maximum_positive_claim"],
            {"none", "eligible_for_scoped_human_review"},
        )

    def eligible_or_all_occurrences(self, source):
        for domain in source["native_domains"]:
            for item in domain["native_identifier_statuses"]:
                if item.get("occurrence_origin") == "native_observation_assessment":
                    yield domain["domain"], item

    def test_private_validator_once_across_accounting_preflight_materialization(self):
        animal_report, animal_raw, animal_composed, _document = self.complete["animal"]
        parsed = ledger_module._parse_report_json(animal_raw, "TEST-WAVE28-PHASES")
        pin = {"path": "animal.json", "bytes": len(animal_raw), "sha256": hashlib.sha256(animal_raw).hexdigest()}
        with (
            mock.patch.object(empirical, "assess_genomic_instability_oncogenic_empirical_input", side_effect=AssertionError("public assessor invoked")),
            mock.patch.object(empirical, "encode_genomic_instability_oncogenic_empirical", side_effect=AssertionError("public encoder invoked")),
            mock.patch.object(ledger_module, "_validate_genomic_instability_oncogenic_empirical_report", wraps=empirical._validate_emitted_report) as validator,
        ):
            accounting = ledger_module._adapt_genomic_instability_oncogenic_empirical(
                "TEST-WAVE28-PHASES", parsed, pin, animal_composed["sources"][0]["scope_id"],
                _preflight_only=True, _accounting_only=True,
            )
            self.assertEqual(validator.call_count, 1)
            self.assertTrue(accounting["accounting_only"])
            preflight = ledger_module._adapt_genomic_instability_oncogenic_empirical(
                "TEST-WAVE28-PHASES", parsed, pin, animal_composed["sources"][0]["scope_id"],
                _preflight_only=True, _cached_plan=accounting,
            )
            self.assertEqual(validator.call_count, 1)
            self.assertFalse(accounting["accounting_only"])
            self.assertEqual(len(preflight["domains"]), 6)
            materialized = ledger_module._adapt_genomic_instability_oncogenic_empirical(
                "TEST-WAVE28-PHASES", parsed, pin, animal_composed["sources"][0]["scope_id"],
                _cached_plan=accounting,
            )
            self.assertEqual(validator.call_count, 1)
            self.assertEqual(len(materialized["native_domains"]), 6)
            self.assertTrue(all(value is False for value in materialized["native_claim_flags"].values()))
            self.assertTrue(all(item["evidence_status"] == "measured_complete_for_research_evidence" for item in materialized["native_domains"]))


    def test_resource_preflight_caps_symbolic_sizing_and_output_projection(self):
        schema = ledger_module.GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA.encode("ascii")
        hostile = b'{"schema_id":"' + schema + b'","padding":[[],[],[]]}'
        escaped_hostile = hostile.replace(b"genomic", b"genom\\u0069c")
        for raw in (hostile, escaped_hostile):
            with mock.patch.object(ledger_module, "MAX_GENOMIC_JSON_NODES", 1), mock.patch.object(
                ledger_module, "_parse_json", side_effect=AssertionError("generic tree materialized"),
            ):
                with self.assertRaisesRegex(ValueError, "genomic-instability raw JSON nodes exceed 1"):
                    ledger_module._parse_report_json(raw, "TEST-WAVE28-RAW-NODES")
            with mock.patch.object(ledger_module, "MAX_GENOMIC_JSON_STRING_BYTES", 0), mock.patch.object(
                ledger_module, "_parse_json", side_effect=AssertionError("generic tree materialized"),
            ):
                with self.assertRaisesRegex(ValueError, "genomic-instability raw JSON string bytes exceed 0"):
                    ledger_module._parse_report_json(raw, "TEST-WAVE28-RAW-STRINGS")
            with mock.patch.object(ledger_module, "MAX_GENOMIC_JSON_NESTING", 1), mock.patch.object(
                ledger_module, "_parse_json", side_effect=AssertionError("generic tree materialized"),
            ):
                with self.assertRaisesRegex(ValueError, "genomic-instability raw JSON nesting exceeds 1"):
                    ledger_module._parse_report_json(raw, "TEST-WAVE28-RAW-NESTING")
        schema_late_nested = b'{"padding":[[],[],[[]]],"schema_id":"' + schema + b'"}'
        with mock.patch.object(ledger_module, "MAX_GENOMIC_JSON_NESTING", 2), mock.patch.object(
            ledger_module, "_parse_json", side_effect=AssertionError("generic tree materialized"),
        ):
            with self.assertRaisesRegex(ValueError, "genomic-instability raw JSON nesting exceeds 2"):
                ledger_module._parse_report_json(schema_late_nested, "TEST-WAVE28-RAW-NESTING-LATE")
        escaped_valid = self.demo_raw.replace(
            b"baseevidence-genomic-instability-oncogenic-empirical/1",
            b"baseevidence-genom\\u0069c-instability-oncogenic-empirical/1",
            1,
        )
        self.assertEqual(
            ledger_module._parse_report_json(escaped_valid, "TEST-WAVE28-ESCAPED-VALID"),
            ledger_module._parse_report_json(self.demo_raw, "TEST-WAVE28-PLAIN-VALID"),
        )
        for token in (b"NaN", b"Infinity", b"1.", b"01"):
            with mock.patch.object(ledger_module, "_parse_json", side_effect=AssertionError("lexical cap bypassed")):
                with self.assertRaises(ValueError):
                    ledger_module._parse_report_json(
                        b'{"schema_id":"' + schema + b'","x":' + token + b'}', "TEST-WAVE28-BAD-LEXEME",
                    )
        decimal_raw = b'{"schema_id":"' + schema + b'","a":1.2500,"b":-0.0,"c":7,"d":1e2}'
        decimal_parsed = ledger_module._parse_report_json(decimal_raw, "TEST-WAVE28-DECIMAL")
        self.assertIsInstance(decimal_parsed["a"], Decimal)
        self.assertEqual(decimal_parsed["a"], Decimal("1.2500"))
        self.assertIsInstance(decimal_parsed["c"], int)
        self.assertEqual(ledger_module._canonical_genomic_number(decimal_parsed["a"]), "1.25")
        self.assertEqual(
            ledger_module._canonical_genomic_number(Decimal("1.2500")),
            ledger_module._canonical_genomic_number(Decimal("1.25")),
        )

        rng = random.Random(28028)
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
            encoded = ledger_module._encode_exposure_aware(sample, ledger_module._canonical_genomic_number)
            self.assertEqual(
                ledger_module._strict_json_serialized_size(sample, 0, ledger_module._canonical_genomic_number) + 1,
                len(encoded),
            )
        mapping = {
            "β": ["Δ漢字🙂", Decimal("1.2600"), None],
            "deep": deep,
            "z": {"nested": [{"a": "é" * 5}, [], {}]},
        }
        self.assertEqual(
            ledger_module._genomic_symbolic_object_size(list(mapping.items()), 0),
            ledger_module._strict_json_serialized_size(mapping, 0, ledger_module._canonical_genomic_number),
        )

        animal_report, animal_raw, animal_composed, animal_document = self.complete["animal"]
        animal_source = animal_composed["sources"][0]
        animal_scope = animal_source["scope_id"]
        animal_parsed = ledger_module._parse_report_json(animal_raw, "TEST-WAVE28-CAPS")
        animal_pin = {"path": "animal.json", "bytes": len(animal_raw), "sha256": hashlib.sha256(animal_raw).hexdigest()}
        self.assertEqual(
            ledger_module._genomic_source_symbolic_size(
                "TEST-WAVE28-COMPLETE-ANIMAL", animal_report, animal_pin, animal_scope,
                animal_source["native_domains"], animal_source["genomic_adapter_resource_usage"],
                animal_source["native_identifier_inventory"], 2,
            ),
            ledger_module._strict_json_serialized_size(animal_source, 2, ledger_module._canonical_genomic_number),
        )
        unicode_document = copy.deepcopy(self.demo_input)
        unicode_document["provenance"]["source_description"] = "TEST-ONLY-Δ漢字🙂"
        unicode_report, unicode_raw = native_report(unicode_document)
        unicode_parsed = ledger_module._parse_report_json(unicode_raw, "TEST-WAVE28-UNICODE")
        unicode_pin = {"path": "unicode.json", "bytes": len(unicode_raw), "sha256": hashlib.sha256(unicode_raw).hexdigest()}
        unicode_source = ledger_module._adapt_genomic_instability_oncogenic_empirical(
            "TEST-WAVE28-UNICODE", unicode_parsed, unicode_pin, unicode_document["scope_id"],
        )
        self.assertIn("Δ漢字🙂", unicode_source["native_dataset_provenance"]["source_description"])
        self.assertEqual(
            ledger_module._genomic_source_symbolic_size(
                "TEST-WAVE28-UNICODE", unicode_report, unicode_pin, unicode_document["scope_id"],
                unicode_source["native_domains"], unicode_source["genomic_adapter_resource_usage"],
                unicode_source["native_identifier_inventory"], 2,
            ),
            ledger_module._strict_json_serialized_size(unicode_source, 2, ledger_module._canonical_genomic_number),
        )

        limit_names = {
            "source_bytes": "MAX_GENOMIC_SOURCE_BYTES",
            "json_nodes": "MAX_GENOMIC_JSON_NODES",
            "json_nesting": "MAX_GENOMIC_JSON_NESTING",
            "json_string_bytes": "MAX_GENOMIC_JSON_STRING_BYTES",
            "raw_registry_items": "MAX_GENOMIC_RAW_REGISTRY_ITEMS",
            "raw_structure_work": "MAX_GENOMIC_RAW_STRUCTURE_WORK",
            "candidate_scopes": "MAX_GENOMIC_CANDIDATE_SCOPES",
            "occurrences": "MAX_GENOMIC_OCCURRENCES",
            "comparisons": "MAX_GENOMIC_COMPARISONS",
            "clone_work": "MAX_GENOMIC_CLONE_WORK",
            "lesion_work": "MAX_GENOMIC_LESION_WORK",
            "units_assignments": "MAX_GENOMIC_UNITS_ASSIGNMENTS",
            "arms_strata": "MAX_GENOMIC_ARMS_STRATA",
            "requirements_schedules": "MAX_GENOMIC_REQUIREMENTS_SCHEDULES",
            "assay_qc": "MAX_GENOMIC_ASSAY_QC",
            "observations": "MAX_GENOMIC_OBSERVATIONS",
            "mirrors": "MAX_GENOMIC_MIRRORS",
            "preflight_status_records": "MAX_GENOMIC_ADAPTER_STATUS_RECORDS",
            "preflight_status_work": "MAX_GENOMIC_ADAPTER_STATUS_WORK",
            "serialized_lower_bound_bytes": "MAX_GENOMIC_ADAPTER_SERIALIZED_BYTES",
        }
        accounting = ledger_module._adapt_genomic_instability_oncogenic_empirical(
            "TEST-WAVE28-ACCOUNTING", animal_parsed, animal_pin, animal_scope,
            _preflight_only=True, _accounting_only=True,
        )
        usage = accounting["resource_usage"]
        self.assertEqual(set(usage), set(limit_names))
        self.assertTrue(all(item["used"] > 0 for item in usage.values()))
        cap_messages = {
            "source_bytes": "adapter source_bytes exceeds",
            "json_nodes": "raw JSON nodes exceed",
            "json_nesting": "raw JSON nesting exceeds",
            "json_string_bytes": "raw JSON string bytes exceed",
            "raw_registry_items": "raw registry items exceed",
            "raw_structure_work": "raw structural/work bound exceeds",
            "serialized_lower_bound_bytes": "adapter serialized lower bound exceeds",
        }
        for key, limit_name in limit_names.items():
            used = usage[key]["used"]
            with self.subTest(cap_exact=key), mock.patch.object(ledger_module, limit_name, used):
                exact = ledger_module._adapt_genomic_instability_oncogenic_empirical(
                    "TEST-WAVE28-EXACT", animal_parsed, animal_pin, animal_scope,
                    _preflight_only=True, _accounting_only=True,
                )
                self.assertTrue(exact["accounting_only"])
            with (
                self.subTest(cap_minus_one=key),
                mock.patch.object(ledger_module, limit_name, used - 1),
                mock.patch.object(ledger_module, "_coverage_eligibility_fields", side_effect=AssertionError("status materialized")),
                mock.patch.object(ledger_module, "_empirical_domain", side_effect=AssertionError("domain materialized")),
                mock.patch.object(ledger_module, "_genomic_source_result", side_effect=AssertionError("source materialized")),
            ):
                with self.assertRaises(ValueError) as raised:
                    ledger_module._adapt_genomic_instability_oncogenic_empirical(
                        "TEST-WAVE28-MINUS-ONE", animal_parsed, animal_pin, animal_scope,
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
            ledger_module._enforce_genomic_aggregate_preflight([usage, usage])
        aggregate_messages = {
            "preflight_status_records": "aggregate genomic-instability/oncogenic adapter status records exceed",
            "preflight_status_work": "aggregate genomic-instability/oncogenic adapter status work exceeds",
            "serialized_lower_bound_bytes": "aggregate genomic-instability/oncogenic adapter serialized lower bound exceeds",
            "json_nesting": "aggregate genomic-instability/oncogenic adapter json_nesting exceeds",
        }
        for key, limit_name in limit_names.items():
            with self.subTest(aggregate_minus_one=key), mock.patch.object(
                ledger_module, limit_name, aggregate_values[key] - 1,
            ):
                with self.assertRaises(ValueError) as raised:
                    ledger_module._enforce_genomic_aggregate_preflight([usage, usage])
                self.assertIn(
                    aggregate_messages.get(key, f"aggregate genomic-instability/oncogenic adapter {key} exceeds"),
                    str(raised.exception), key,
                )

        occurrence = next(
            item for _domain, item in self.eligible_occurrences(animal_source)
            if item["native_identifier_ids"].get("observation_ids") and item["native_identifier_ids"].get("unit_ids")
        )
        selector_domain = occurrence["native_occurrence_context"]["scope"]["domain"]
        selector_requirement = canonical_requirement(
            selector_domain, animal_scope,
            observation_ids=occurrence["native_identifier_ids"]["observation_ids"],
            unit_ids=occurrence["native_identifier_ids"]["unit_ids"],
        )
        selector_claim = {
            "claim_id": "TEST-WAVE28-SELECTOR-CAP", "claim_kind": "research_evidence_completeness",
            "scope_id": animal_scope, "requirements": [selector_requirement],
        }
        work = [{"selector_occurrences": 0, "selector_gap_work": 0} for _index in range(7)]
        coverage, _conflict = ledger_module._coverage_for_requirement(
            selector_claim, selector_requirement, "req", [animal_source], *work,
        )
        self.assertEqual(coverage["status"], "satisfied_measured_complete")
        used_occurrences = work[-1]["selector_occurrences"]
        used_gap_work = work[-1]["selector_gap_work"]
        self.assertGreater(used_occurrences, 0)
        self.assertGreater(used_gap_work, 0)

        for limit_name, used_work, work_key in (
            ("MAX_GENOMIC_SELECTOR_OCCURRENCES", used_occurrences, "selector_occurrences"),
            ("MAX_GENOMIC_SELECTOR_GAP_WORK", used_gap_work, "selector_gap_work"),
        ):
            with self.subTest(selector_cap_exact=limit_name), mock.patch.object(ledger_module, limit_name, used_work):
                exact_work = [{"selector_occurrences": 0, "selector_gap_work": 0} for _index in range(7)]
                exact_coverage, _ = ledger_module._coverage_for_requirement(
                    selector_claim, selector_requirement, "req", [animal_source], *exact_work,
                )
                self.assertEqual(exact_coverage["status"], "satisfied_measured_complete")
                self.assertEqual(exact_work[-1][work_key], used_work)
            bare_source = copy.deepcopy(animal_source)
            bare_domain = next(item for item in bare_source["native_domains"] if item["domain"] == selector_domain)
            counter = {"status": 0, "inventory": 0}
            bare_domain["native_identifier_statuses"] = CountingList(
                bare_domain["native_identifier_statuses"], counter, "status",
            )
            bare_domain["identifier_inventory"] = {
                kind: CountingList(values, counter, "inventory") if selector_requirement.get(kind) else values
                for kind, values in bare_domain["identifier_inventory"].items()
            }
            rejected_work = [{"selector_occurrences": 0, "selector_gap_work": 0} for _index in range(7)]
            with (
                self.subTest(selector_cap_minus_one=limit_name),
                mock.patch.object(ledger_module, limit_name, used_work - 1),
                mock.patch.object(ledger_module, "_coverage_eligibility_fields", side_effect=AssertionError("status materialized")),
            ):
                with self.assertRaises(ValueError):
                    ledger_module._coverage_for_requirement(
                        selector_claim, selector_requirement, "req", [bare_source], *rejected_work,
                    )
            self.assertEqual(counter, {"status": 0, "inventory": 0})
            self.assertEqual(rejected_work[-1], {"selector_occurrences": 0, "selector_gap_work": 0})

        plan = ledger_module._adapt_genomic_instability_oncogenic_empirical(
            "TEST-WAVE28-PREFLIGHT", animal_parsed, animal_pin, animal_scope, _preflight_only=True,
        )
        bound = plan["resource_usage"]["serialized_lower_bound_bytes"]["used"]
        # Exact symbolic sizing intentionally builds preview occurrence/status records;
        # only final _coverage_eligibility_fields/_empirical_domain/_genomic_source_result
        # and final coverage materialization are deferred.
        self.assertEqual(
            sum(item["status_record_count"] for item in plan["domains"].values()),
            plan["resource_usage"]["preflight_status_records"]["used"],
        )
        self.assertTrue(all(item["status_record_count"] > 0 for item in plan["domains"].values()))
        self.assertTrue(plan["resource_usage"]["serialized_lower_bound_bytes"]["conservative_lower_bound"])
        self.assertTrue(plan["resource_usage"]["serialized_lower_bound_bytes"]["strict_non_underestimating"])
        with (
            mock.patch.object(ledger_module, "MAX_GENOMIC_ADAPTER_SERIALIZED_BYTES", bound),
            mock.patch.object(ledger_module, "_coverage_eligibility_fields", side_effect=AssertionError("final fields materialized")),
            mock.patch.object(ledger_module, "_empirical_domain", side_effect=AssertionError("final domains materialized")),
            mock.patch.object(ledger_module, "_genomic_source_result", side_effect=AssertionError("final source materialized")),
        ):
            accepted_plan = ledger_module._adapt_genomic_instability_oncogenic_empirical(
                "TEST-WAVE28-PREFLIGHT", animal_parsed, animal_pin, animal_scope, _preflight_only=True,
            )
            self.assertEqual(accepted_plan["resource_usage"]["serialized_lower_bound_bytes"]["used"], bound)
        with (
            mock.patch.object(ledger_module, "MAX_GENOMIC_ADAPTER_SERIALIZED_BYTES", bound - 1),
            mock.patch.object(ledger_module, "_coverage_eligibility_fields", side_effect=AssertionError("minus-one fields materialized")),
            mock.patch.object(ledger_module, "_empirical_domain", side_effect=AssertionError("minus-one domains materialized")),
            mock.patch.object(ledger_module, "_genomic_source_result", side_effect=AssertionError("minus-one source materialized")),
        ):
            with self.assertRaisesRegex(ValueError, "serialized lower bound exceeds"):
                ledger_module._adapt_genomic_instability_oncogenic_empirical(
                    "TEST-WAVE28-PREFLIGHT-MINUS", animal_parsed, animal_pin, animal_scope, _preflight_only=True,
                )
        with (
            mock.patch.object(ledger_module, "_genomic_source_result", wraps=ledger_module._genomic_source_result) as source_result_spy,
            mock.patch.object(ledger_module, "_empirical_domain", wraps=ledger_module._empirical_domain) as domain_spy,
            mock.patch.object(ledger_module, "_coverage_eligibility_fields", wraps=ledger_module._coverage_eligibility_fields) as fields_spy,
        ):
            materialized = ledger_module._adapt_genomic_instability_oncogenic_empirical(
                "TEST-WAVE28-PREFLIGHT", animal_parsed, animal_pin, animal_scope, _cached_plan=accepted_plan,
            )
        self.assertEqual(source_result_spy.call_count, 1)
        self.assertEqual(domain_spy.call_count, 6)
        self.assertGreater(fields_spy.call_count, 0)
        self.assertLessEqual(
            ledger_module._strict_json_serialized_size(materialized, 2, ledger_module._canonical_genomic_number),
            bound,
        )

        demo_parsed = ledger_module._parse_report_json(self.demo_raw, "TEST-WAVE28-AGG-DEMO")
        demo_pin = {"path": "demo.json", "bytes": len(self.demo_raw), "sha256": hashlib.sha256(self.demo_raw).hexdigest()}
        demo_accounting = ledger_module._adapt_genomic_instability_oncogenic_empirical(
            "TEST-WAVE28-AGG-A", demo_parsed, demo_pin, self.demo_report["scope_id"],
            _preflight_only=True, _accounting_only=True,
        )
        aggregate_status_limit = 2 * demo_accounting["resource_usage"]["preflight_status_records"]["used"]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "report.json").write_bytes(self.demo_raw)
            request = {
                "schema_id": ledger_module.INPUT_SCHEMA_ID,
                "ledger_id": "TEST-WAVE28-AGGREGATE-PREFLIGHT",
                "reports": [
                    {
                        "source_id": "TEST-WAVE28-AGG-A", "path": "report.json", "bytes": len(self.demo_raw),
                        "sha256": demo_pin["sha256"], "scope_id": self.demo_report["scope_id"],
                    },
                    {
                        "source_id": "TEST-WAVE28-AGG-B", "path": "report.json", "bytes": len(self.demo_raw),
                        "sha256": demo_pin["sha256"], "scope_id": self.demo_report["scope_id"],
                    },
                ],
                "claims": [{
                    "claim_id": "TEST-WAVE28-AGG-CLAIM", "claim_kind": "research_evidence_completeness",
                    "scope_id": self.demo_report["scope_id"], "requirements": [{"domain": DOMAINS[0]}],
                }],
            }
            request_path = root / "request.json"
            request_path.write_text(json.dumps(request))
            with (
                mock.patch.object(empirical, "assess_genomic_instability_oncogenic_empirical_input", side_effect=AssertionError("public assessor invoked")),
                mock.patch.object(empirical, "encode_genomic_instability_oncogenic_empirical", side_effect=AssertionError("public encoder invoked")),
                mock.patch.object(ledger_module, "_validate_genomic_instability_oncogenic_empirical_report", wraps=empirical._validate_emitted_report) as validator,
                mock.patch.object(ledger_module, "MAX_GENOMIC_ADAPTER_STATUS_RECORDS", aggregate_status_limit),
            ):
                aggregate_report = ledger_module.compose_safety_evidence_ledger(request_path)
                self.assertEqual(validator.call_count, 2)
                self.assertEqual(len(aggregate_report["sources"]), 2)
                self.assertEqual(
                    aggregate_report["resource_usage"]["genomic_adapter_status_records"]["used"],
                    aggregate_status_limit,
                )
            with (
                mock.patch.object(ledger_module, "MAX_GENOMIC_ADAPTER_STATUS_RECORDS", aggregate_status_limit - 1),
                mock.patch.object(ledger_module, "_coverage_eligibility_fields", side_effect=AssertionError("aggregate statuses materialized")),
                mock.patch.object(ledger_module, "_empirical_domain", side_effect=AssertionError("aggregate domains materialized")),
                mock.patch.object(ledger_module, "_genomic_source_result", side_effect=AssertionError("aggregate source materialized")),
                mock.patch.object(ledger_module, "_validate_genomic_instability_oncogenic_empirical_report", wraps=empirical._validate_emitted_report) as rejected_validator,
            ):
                with self.assertRaisesRegex(ValueError, "aggregate genomic-instability/oncogenic adapter status records exceed"):
                    ledger_module.compose_safety_evidence_ledger(request_path)
                self.assertEqual(rejected_validator.call_count, 2)

        encoded_complete = ledger_module.encode_safety_evidence_ledger(animal_composed)
        projected_total = animal_composed["resource_usage"]["genomic_projected_serialized_output_bytes"]["used"]
        projected_coverage = animal_composed["resource_usage"]["genomic_projected_coverage_bytes"]["used"]
        self.assertEqual(len(animal_composed["coverage"]), 12)
        self.assertEqual(len(animal_composed["claims"]), 2)
        self.assertEqual(projected_total, len(encoded_complete))
        self.assertGreater(projected_coverage, 0)
        self.assertLessEqual(projected_coverage, projected_total)
        self.assertEqual(
            ledger_module._strict_json_serialized_size(animal_composed, 0, ledger_module._canonical_genomic_number) + 1,
            len(encoded_complete),
        )
        self.assertEqual(
            animal_composed["resource_usage"]["genomic_projected_serialized_output_bytes"]["limit"],
            ledger_module.MAX_GENOMIC_OUTPUT_BYTES,
        )
        def output_requirement(domain):
            if domain == DOMAINS[0]:
                return copy.deepcopy(selector_requirement)
            return canonical_requirement(domain, animal_scope)

        claims = [
            {
                "claim_id": "TEST-WAVE28-CLAIM", "claim_kind": "research_evidence_completeness",
                "scope_id": animal_scope, "requirements": [output_requirement(domain) for domain in DOMAINS],
            },
            {
                "claim_id": "TEST-WAVE28-BIOLOGICAL", "claim_kind": "biological_or_clinical",
                "scope_id": animal_scope, "requirements": [output_requirement(domain) for domain in DOMAINS],
            },
        ]
        baseline = ledger_module._compose(
            "TEST-WAVE28-LEDGER", [copy.deepcopy(animal_source)], claims, 1, 1, 12,
        )
        baseline_total = baseline["resource_usage"]["genomic_projected_serialized_output_bytes"]["used"]
        self.assertGreater(baseline["resource_usage"]["genomic_projected_coverage_bytes"]["used"], 0)
        self.assertEqual(len(baseline["coverage"]), 12)
        with (
            mock.patch.object(ledger_module, "MAX_GENOMIC_OUTPUT_BYTES", baseline_total),
            mock.patch.object(ledger_module, "_coverage_for_requirement", wraps=ledger_module._coverage_for_requirement) as full_coverage,
        ):
            accepted = ledger_module._compose(
                "TEST-WAVE28-LEDGER", [copy.deepcopy(animal_source)], claims, 1, 1, 12,
            )
            self.assertEqual(full_coverage.call_count, 12)
            self.assertEqual(len(accepted["coverage"]), 12)
            self.assertEqual(accepted["resource_usage"]["genomic_projected_serialized_output_bytes"]["used"], baseline_total)
        with (
            mock.patch.object(ledger_module, "MAX_GENOMIC_OUTPUT_BYTES", baseline_total - 1),
            mock.patch.object(ledger_module, "_coverage_for_requirement", side_effect=AssertionError("coverage materialized past cap")) as blocked_coverage,
        ):
            with self.assertRaisesRegex(ValueError, "projected serialized output exceeds"):
                ledger_module._compose(
                    "TEST-WAVE28-LEDGER", [copy.deepcopy(animal_source)], claims, 1, 1, 12,
                )
            self.assertEqual(blocked_coverage.call_count, 0)

    def test_recursive_reorder_decimal_context_and_hashseed_replay(self):
        animal_document = NATIVE["measured_animal_document"]()
        _report, original_raw = native_report(animal_document)
        reordered_raw = native_report(recursive_reorder(copy.deepcopy(animal_document)))[1]
        self.assertEqual(reordered_raw, original_raw)
        reordered_demo_raw = native_report(recursive_reorder(copy.deepcopy(self.demo_input)))[1]
        self.assertEqual(reordered_demo_raw, self.demo_raw)
        request_document = json.loads(NEW_REQUEST.read_text())
        request_document["claims"][0]["requirements"][0]["model_class_ids"] = ["TEST-Z", "TEST-A"]
        canonical_plain = ledger_module._canonical_request(request_document)
        canonical_reordered = ledger_module._canonical_request(recursive_reorder(copy.deepcopy(request_document)))
        self.assertEqual(canonical_plain, canonical_reordered)
        expected = ledger_module.encode_safety_evidence_ledger(
            ledger_module.compose_safety_evidence_ledger(NEW_REQUEST)
        )
        self.assertEqual(len(expected), 320322)
        self.assertEqual(
            hashlib.sha256(expected).hexdigest(),
            "8b00f8f519b59662e275003b6b79a56f1681bba49bf9438fffb22f9e90dc6579",
        )
        normal_number = ledger_module._canonical_genomic_number(Decimal("1.2500"))
        normal_complete = ledger_module.encode_safety_evidence_ledger(self.complete["animal"][2])
        with localcontext() as context:
            context.prec = 2
            context.rounding = ROUND_DOWN
            self.assertEqual(ledger_module._canonical_genomic_number(Decimal("1.2500")), normal_number)
            low_complete = ledger_module.encode_safety_evidence_ledger(self.complete["animal"][2])
            parsed_low = ledger_module._parse_report_json(self.complete["animal"][1], "TEST-WAVE28-DECIMAL-CTX")
            self.assertIsInstance(parsed_low["observations"][0]["lod"], Decimal)
            low_demo = ledger_module.encode_safety_evidence_ledger(
                ledger_module.compose_safety_evidence_ledger(NEW_REQUEST)
            )
        self.assertEqual(normal_number, "1.25")
        self.assertEqual(low_complete, normal_complete)
        self.assertEqual(low_demo, expected)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shutil.copytree(EXAMPLE_DIR, root / "cross_model_safety_ledger")
            request_path = root / "request.json"
            request_path.write_bytes(NEW_REQUEST.read_bytes())
            outputs = []
            for seed in ("0", "1", "42", "777"):
                completed = subprocess.run(
                    [
                        sys.executable, "-B", "-m", "baseevidence.cli",
                        "compose-safety-evidence-ledger", "--request", str(request_path),
                    ],
                    cwd=REPO_ROOT,
                    env=dict(os.environ, PYTHONPATH=str(REPO_ROOT / "src"), PYTHONHASHSEED=seed),
                    capture_output=True,
                    check=False,
                )
                self.assertEqual(completed.returncode, 0, completed.stderr.decode())
                self.assertEqual(completed.stderr, b"")
                outputs.append(completed.stdout)
            for output in outputs:
                self.assertEqual(output, expected)
            self.assertEqual(hashlib.sha256(outputs[0]).hexdigest(), hashlib.sha256(expected).hexdigest())
            reordered_request = recursive_reorder(json.loads(NEW_REQUEST.read_text()))
            request_path.write_text(json.dumps(reordered_request, indent=2) + "\n")
            replayed = subprocess.run(
                [
                    sys.executable, "-B", "-m", "baseevidence.cli",
                    "compose-safety-evidence-ledger", "--request", str(request_path),
                ],
                cwd=REPO_ROOT,
                env=dict(os.environ, PYTHONPATH=str(REPO_ROOT / "src"), PYTHONHASHSEED="42"),
                capture_output=True,
                check=False,
            )
            self.assertEqual(replayed.returncode, 0, replayed.stderr.decode())
            self.assertEqual(replayed.stdout, expected)

    def test_mixed_legacy_genomic_both_request_orders_and_no_legacy_leakage(self):
        genomic_raw = NEW_ARTIFACT.read_bytes()
        genomic_document = json.loads(genomic_raw)
        legacy_path = EXAMPLE_DIR / "combination_interaction_empirical.json"
        legacy_raw = legacy_path.read_bytes()
        legacy_document = json.loads(legacy_raw)
        legacy_domain = next(iter(ledger_module.COMBINATION_INTERACTION_EMPIRICAL_DOMAINS.values()))
        request = {
            "schema_id": ledger_module.INPUT_SCHEMA_ID,
            "ledger_id": "TEST-WAVE28-MIXED-LEGACY-GENOMIC",
            "reports": [
                {
                    "source_id": "TEST-WAVE28-MIXED-GENOMIC", "path": "cross_model_safety_ledger/genomic_instability_oncogenic_empirical.json",
                    "bytes": len(genomic_raw), "sha256": hashlib.sha256(genomic_raw).hexdigest(),
                    "scope_id": genomic_document["scope_id"],
                },
                {
                    "source_id": "TEST-WAVE28-MIXED-LEGACY", "path": "cross_model_safety_ledger/combination_interaction_empirical.json",
                    "bytes": len(legacy_raw), "sha256": hashlib.sha256(legacy_raw).hexdigest(),
                    "scope_id": legacy_document["scope_id"],
                },
            ],
            "claims": [
                {
                    "claim_id": "TEST-WAVE28-MIXED-GENOMIC-CLAIM", "claim_kind": "research_evidence_completeness",
                    "scope_id": genomic_document["scope_id"], "requirements": [{"domain": DOMAINS[0]}],
                },
                {
                    "claim_id": "TEST-WAVE28-MIXED-LEGACY-CLAIM", "claim_kind": "research_evidence_completeness",
                    "scope_id": legacy_document["scope_id"], "requirements": [{"domain": legacy_domain}],
                },
            ],
        }
        reordered_request = recursive_reorder(copy.deepcopy(request))
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shutil.copytree(EXAMPLE_DIR, root / "cross_model_safety_ledger")
            first_path = root / "request-first.json"
            second_path = root / "request-second.json"
            first_path.write_text(json.dumps(request, sort_keys=True, indent=2) + "\n")
            second_path.write_text(json.dumps(reordered_request, sort_keys=True, indent=2) + "\n")
            first = ledger_module.encode_safety_evidence_ledger(
                ledger_module.compose_safety_evidence_ledger(first_path)
            )
            second = ledger_module.encode_safety_evidence_ledger(
                ledger_module.compose_safety_evidence_ledger(second_path)
            )
        self.assertEqual(first, second)
        mixed_report = json.loads(first)
        self.assertEqual(
            {source["schema_id"] for source in mixed_report["sources"]},
            {ledger_module.GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA, ledger_module.COMBINATION_INTERACTION_EMPIRICAL_SCHEMA},
        )
        compatibility_codes = {
            code for item in mixed_report["compatibilities"] for code in item["incompatibility_codes"]
        }
        self.assertTrue(set(empirical.NONCLAIMS) & compatibility_codes)
        self.assertTrue(set(ledger_module.COMBINATION_INTERACTION_EMPIRICAL_NONCLAIMS) & compatibility_codes)
        for code in empirical.NONCLAIMS:
            self.assertIn(code, mixed_report["readiness"]["nonclaim_codes"])
        limitations = "\n".join(mixed_report["limitations"])
        self.assertIn("Genomic-instability/oncogenic empirical intake", limitations)
        self.assertIn("Combination-interaction empirical intake", limitations)
        self.assertIn(ledger_module.GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA.encode("ascii"), first)
        legacy_only = ledger_module.encode_safety_evidence_ledger(
            ledger_module.compose_safety_evidence_ledger(EXAMPLE_DIR / "request.json")
        )
        for vocabulary in (
            b"genomic_adapter", b"genomic_projected",
            b"genomic_mirror_context_only_not_eligible",
            b"genomic_instability_oncogenic_joint_occurrence_gap",
            b"Genomic-instability/oncogenic empirical intake",
            ledger_module.GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA.encode("ascii"),
        ):
            self.assertNotIn(vocabulary, legacy_only)

    def test_cli_stdout_file_race_dangling_malformed_request_and_no_traceback(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shutil.copytree(EXAMPLE_DIR, root / "cross_model_safety_ledger")
            request_path = root / "request.json"
            request_path.write_bytes(NEW_REQUEST.read_bytes())
            code, expected, stderr = invoke_cli(["compose-safety-evidence-ledger", "--request", str(request_path)])
            self.assertEqual(code, 0, stderr)
            self.assertEqual(len(expected), 320322)
            self.assertEqual(
                hashlib.sha256(expected).hexdigest(),
                "8b00f8f519b59662e275003b6b79a56f1681bba49bf9438fffb22f9e90dc6579",
            )
            self.assertNotIn("Traceback", stderr)
            output = root / "out.json"
            code, printed, stderr = invoke_cli(
                ["compose-safety-evidence-ledger", "--request", str(request_path), "--out", str(output)]
            )
            self.assertEqual(code, 0, stderr)
            self.assertEqual(printed, expected)
            self.assertEqual(output.read_bytes(), expected)
            self.assertNotIn("Traceback", stderr)
            original = output.read_bytes()
            code, printed, stderr = invoke_cli(
                ["compose-safety-evidence-ledger", "--request", str(request_path), "--out", str(output)]
            )
            self.assertEqual(code, 2)
            self.assertEqual(printed, b"")
            self.assertIn("append-only", stderr)
            self.assertNotIn("Traceback", stderr)
            self.assertEqual(output.read_bytes(), original)
            dangling = root / "dangling.json"
            dangling_target = root / "must-not-be-created.json"
            dangling.symlink_to(dangling_target)
            code, printed, stderr = invoke_cli(
                ["compose-safety-evidence-ledger", "--request", str(request_path), "--out", str(dangling)]
            )
            self.assertEqual(code, 2)
            self.assertEqual(printed, b"")
            self.assertNotIn("Traceback", stderr)
            self.assertFalse(dangling_target.exists())
            race = root / "race.json"
            real_link = os.link

            def competing_link(source, target):
                Path(target).write_bytes(b"competitor\n")
                return real_link(source, target)

            with mock.patch.object(ledger_module.os, "link", side_effect=competing_link):
                code, printed, stderr = invoke_cli(
                    ["compose-safety-evidence-ledger", "--request", str(request_path), "--out", str(race)]
                )
            self.assertEqual(code, 2)
            self.assertEqual(printed, b"")
            self.assertNotIn("Traceback", stderr)
            self.assertEqual(race.read_bytes(), b"competitor\n")
            malformed_request = root / "malformed-request.json"
            malformed_request.write_bytes(b'{"schema_id":')
            malformed_output = root / "malformed-request-output.json"
            code, printed, stderr = invoke_cli(
                ["compose-safety-evidence-ledger", "--request", str(malformed_request), "--out", str(malformed_output)]
            )
            self.assertEqual(code, 2)
            self.assertEqual(printed, b"")
            self.assertNotIn("Traceback", stderr)
            self.assertFalse(malformed_output.exists())
            malformed_source_output = root / "malformed-source-output.json"
            (root / "cross_model_safety_ledger" / "genomic_instability_oncogenic_empirical.json").write_bytes(b'{"schema_id":')
            code, printed, stderr = invoke_cli(
                ["compose-safety-evidence-ledger", "--request", str(request_path), "--out", str(malformed_source_output)]
            )
            self.assertEqual(code, 2)
            self.assertEqual(printed, b"")
            self.assertNotIn("Traceback", stderr)
            self.assertFalse(malformed_source_output.exists())

    def test_d3_cross_locus_and_d4_cross_region_reject_stitching(self):
        document = copy.deepcopy(NATIVE["measured_animal_document"]())
        next(item for item in document["observations"] if item["observation_id"] == "TEST-O-00066")["confirmed_loci"] = ["TEST-locus-offtarget-2"]
        next(item for item in document["observations"] if item["observation_id"] == "TEST-O-00068")["tissue_region_id"] = "TEST-region-2"
        report, raw = native_report(document)
        self.assertTrue(all(
            gate["evidence_status"] == "measured_complete_for_research_evidence"
            for gate in report["evidence_gates"].values()
        ))
        parsed = ledger_module._parse_report_json(raw, "TEST-WAVE28-CROSS-LOCUS-REGION")
        pin = {"path": "cross.json", "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
        source = ledger_module._adapt_genomic_instability_oncogenic_empirical(
            "TEST-WAVE28-CROSS-SOURCE", parsed, pin, document["scope_id"],
        )
        scope = source["scope_id"]
        for label, domain, observation_id, kind, good, bad in (
            ("D3-cross-locus", empirical.D3, "TEST-O-00065", "locus_ids", "TEST-locus-offtarget-1", "TEST-locus-offtarget-2"),
            ("D4-cross-region", empirical.D4, "TEST-O-00067", "region_ids", "TEST-region-1", "TEST-region-2"),
        ):
            full = coverage_for(
                [source],
                canonical_requirement(domain, scope, observation_ids=[observation_id], **{kind: [good]}),
            )
            self.assertEqual(full["status"], "satisfied_measured_complete", label)
            self.assertEqual(full["joint_occurrence_gap_ids"], [], label)
            full_claim = finalize_claim("research_evidence_completeness", scope, [full])
            self.assertEqual(full_claim["status"], "eligible_for_scoped_human_review", label)
            cross_requirement = canonical_requirement(
                domain, scope, observation_ids=[observation_id], **{kind: [bad]},
            )
            cross = coverage_for([source], cross_requirement)
            self.assertEqual(cross["status"], "blocked_missing", label)
            self.assertEqual(cross["gap_ids"], [], label)
            self.assertIn("genomic_instability_oncogenic_joint_occurrence_gap", cross["blocking_codes"], label)
            self.assertNotIn("requested_identifier_gap", cross["blocking_codes"], label)
            self.assertEqual(cross["joint_occurrence_gap_ids"], expected_joint_ids(cross_requirement), label)
            cross_claim = finalize_claim("research_evidence_completeness", scope, [cross])
            self.assertNotEqual(cross_claim["status"], "eligible_for_scoped_human_review", label)
            self.assertFalse(cross_claim["claim_supported"], label)
            biological_claim = finalize_claim("biological_or_clinical", scope, [cross])
            self.assertEqual(biological_claim["status"], "blocked_biological_or_clinical_nonclaim", label)
            self.assertFalse(biological_claim["claim_supported"], label)
            unknown = "TEST-WAVE28-MISSING-" + kind
            missing_requirement = canonical_requirement(
                domain, scope, observation_ids=[observation_id], **{kind: [unknown]},
            )
            missing = coverage_for([source], missing_requirement)
            self.assertEqual(missing["status"], "blocked_missing", label)
            self.assertIn("requested_identifier_gap", missing["blocking_codes"], label)
            self.assertIn("genomic_instability_oncogenic_joint_occurrence_gap", missing["blocking_codes"], label)
            self.assertEqual(missing[f"missing_{kind}"], [unknown], label)
            self.assertEqual(missing["joint_occurrence_gap_ids"], expected_joint_ids(missing_requirement), label)

    def test_state_visibility_preserved_with_requirement_and_role_selectors(self):
        document = copy.deepcopy(NATIVE["measured_animal_document"]())
        observations = [
            item for item in document["observations"]
            if item["domain"] == empirical.D3 and item["status"] == "measured"
        ][:5]
        synthetic, derived, model, qc_only, unknown = observations
        synthetic["provenance"]["record_kind"] = "synthetic"
        derived["provenance"]["record_kind"] = "derived"
        model["provenance"]["record_kind"] = "model"
        qc_only["provenance"]["record_kind"] = "qc_only"
        unknown.update(
            status="unknown", status_reason="TEST-WAVE28-UNKNOWN", detection_status="unknown",
            native_value=None, native_text=None,
        )
        report, raw = native_report(document)
        parsed = ledger_module._parse_report_json(raw, "TEST-WAVE28-STATE-SELECTORS")
        pin = {"path": "states.json", "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
        source = ledger_module._adapt_genomic_instability_oncogenic_empirical(
            "TEST-WAVE28-STATE-SELECTOR-SOURCE", parsed, pin, document["scope_id"],
        )
        scope = source["scope_id"]
        occurrences = {
            item["native_identifier_ids"]["observation_ids"][0]: item
            for domain in source["native_domains"]
            for item in domain["native_identifier_statuses"]
            if item.get("occurrence_origin") == "native_observation_assessment"
        }
        expectations = {
            synthetic["observation_id"]: ("synthetic_declared", "blocked_synthetic", "synthetic", "native_identifier_synthetic"),
            derived["observation_id"]: ("derived_only_declared", "blocked_unevaluable", "inferred", "native_identifier_derived_only"),
            model["observation_id"]: ("model_only_declared", "blocked_synthetic", "synthetic", "native_identifier_model_only"),
            qc_only["observation_id"]: ("qc_only_declared", "blocked_insufficient", "inferred", "native_identifier_qc_only"),
            unknown["observation_id"]: ("unknown", "blocked_unevaluable", "insufficient", "native_identifier_status_not_measured"),
        }
        for observation_id, (native_status, block_status, coverage_state, code) in expectations.items():
            occurrence = occurrences[observation_id]
            self.assertEqual(occurrence["status"], native_status, observation_id)
            domain = occurrence["native_occurrence_context"]["scope"]["domain"]
            for selector in ("requirement_ids", "role_ids"):
                value = occurrence["native_identifier_ids"][selector][0]
                requirement = canonical_requirement(
                    domain, scope, observation_ids=[observation_id], **{selector: [value]},
                )
                coverage = coverage_for([source], requirement)
                self.assertEqual(coverage["status"], block_status, (observation_id, selector))
                self.assertNotEqual(coverage["status"], "blocked_missing", (observation_id, selector))
                self.assertEqual(coverage["coverage_status"], coverage_state, (observation_id, selector))
                self.assertNotEqual(coverage["coverage_status"], "missing", (observation_id, selector))
                self.assertEqual(coverage["joint_occurrence_gap_ids"], [], (observation_id, selector))
                self.assertIn(code, coverage["blocking_codes"], (observation_id, selector))
                research_claim = finalize_claim("research_evidence_completeness", scope, [coverage])
                self.assertNotEqual(research_claim["status"], "eligible_for_scoped_human_review")
                self.assertFalse(research_claim["claim_supported"])
                biological_claim = finalize_claim("biological_or_clinical", scope, [coverage])
                self.assertEqual(biological_claim["status"], "blocked_biological_or_clinical_nonclaim")
                self.assertFalse(biological_claim["claim_supported"])

    def test_unallocated_unit_native_report_backfill_and_clean_composition(self):
        document = NATIVE["measured_animal_document"]()
        unallocated_id = "TEST-WAVE28-U-UNALLOCATED"
        unallocated = copy.deepcopy(document["units"][0])
        unallocated["unit_id"] = unallocated_id
        document["units"].append(unallocated)
        report, raw = native_report(document)
        self.assertTrue(all(
            gate["evidence_status"] == "measured_complete_for_research_evidence"
            for gate in report["evidence_gates"].values()
        ))
        parsed = ledger_module._parse_report_json(raw, "TEST-WAVE28-UNALLOCATED")
        pin = {"path": "unallocated.json", "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
        source = ledger_module._adapt_genomic_instability_oncogenic_empirical(
            "TEST-WAVE28-UNALLOCATED", parsed, pin, document["scope_id"],
        )
        scope = source["scope_id"]
        mirrors = list(self.mirror_occurrences(source))
        self.assertEqual(len(mirrors), 4)
        for _domain, mirror in mirrors:
            self.assertNotIn(unallocated_id, mirror["native_identifier_ids"]["unit_ids"])
        backfills = [
            item for domain in source["native_domains"]
            for item in domain["native_identifier_statuses"]
            if item["id_kind"] == "unit_id" and item["id"] == unallocated_id
        ]
        self.assertEqual(len(backfills), 6)
        root = native_source_root(source)
        for status in backfills:
            self.assertEqual(status["status"], "not_assessed")
            self.assertEqual(status["occurrence_origin"], "native_registry_backfill")
            self.assertFalse(status["coverage_eligible"])
            self.assertIn("genomic_unit_id_not_observed", status["coverage_ineligibility_codes"])
            self.assertEqual(resolve_json_pointer(root, status["json_pointer"]), unallocated_id)
        with tempfile.TemporaryDirectory() as directory:
            root_path = Path(directory)
            (root_path / "unallocated.json").write_bytes(raw)
            request = {
                "schema_id": ledger_module.INPUT_SCHEMA_ID,
                "ledger_id": "TEST-WAVE28-UNALLOCATED-COMPOSE",
                "reports": [{
                    "source_id": "TEST-WAVE28-UNALLOCATED", "path": "unallocated.json",
                    "bytes": len(raw), "sha256": pin["sha256"], "scope_id": scope,
                }],
                "claims": [{
                    "claim_id": "TEST-WAVE28-UNALLOCATED-CLAIM", "claim_kind": "research_evidence_completeness",
                    "scope_id": scope,
                    "requirements": [{"domain": empirical.D1, "unit_ids": [unallocated_id]}],
                }],
            }
            request_path = root_path / "request.json"
            request_path.write_text(json.dumps(request))
            composed = ledger_module.compose_safety_evidence_ledger(request_path)
            self.assertEqual(composed["claims"][0]["status"], "blocked_missing")
            self.assertFalse(composed["claims"][0]["claim_supported"])
            coverage = composed["coverage"][0]
            self.assertEqual(coverage["status"], "blocked_missing")
            self.assertEqual(coverage["coverage_status"], "not_assessed")
            self.assertIn("genomic_unit_id_not_observed", coverage["blocking_codes"])
            self.assertIn("native_identifier_not_assessed", coverage["blocking_codes"])
            code, printed, stderr = invoke_cli(
                ["compose-safety-evidence-ledger", "--request", str(request_path)]
            )
            self.assertEqual(code, 0, stderr)
            self.assertNotIn("Traceback", stderr)
            self.assertEqual(json.loads(printed)["claims"][0]["status"], "blocked_missing")

    def test_malformed_arm_id_types_reject_cleanly_before_hash_and_cli_no_traceback(self):
        animal_document = NATIVE["measured_animal_document"]()
        animal_raw = native_report(animal_document)[1]
        animal_report = json.loads(animal_raw)
        cases = (
            ("arm_id_list", lambda document: document["arms"][0].__setitem__("arm_id", [])),
            ("arm_id_dict", lambda document: document["arms"][0].__setitem__("arm_id", {})),
            ("requirement_arm_id_list", lambda document: document["requirements"][0].__setitem__("arm_id", [])),
            ("requirement_arm_id_dict", lambda document: document["requirements"][0].__setitem__("arm_id", {})),
        )
        for label, mutate in cases:
            document = copy.deepcopy(animal_report)
            mutate(document)
            bad_raw = json.dumps(document, ensure_ascii=False, separators=(",", ":")).encode()
            bad_parsed = ledger_module._parse_report_json(bad_raw, label)
            bad_pin = {"path": "bad.json", "bytes": len(bad_raw), "sha256": hashlib.sha256(bad_raw).hexdigest()}
            with self.subTest(raw_accounting=label):
                with self.assertRaises(ValueError) as raised:
                    ledger_module._genomic_raw_structural_work(bad_parsed)
                self.assertIn("arm_id must be a string", str(raised.exception))
            with self.subTest(adapter=label):
                with self.assertRaises(ValueError) as raised:
                    ledger_module._adapt_genomic_instability_oncogenic_empirical(
                        "TEST-WAVE28-BAD-ARM-" + label, bad_parsed, bad_pin,
                        animal_document["scope_id"], _preflight_only=True,
                    )
                self.assertIn("arm_id must be a string", str(raised.exception))
            with tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                (root / "bad.json").write_bytes(bad_raw)
                request = {
                    "schema_id": ledger_module.INPUT_SCHEMA_ID,
                    "ledger_id": "TEST-WAVE28-BAD-ARM-" + label,
                    "reports": [{
                        "source_id": "TEST-WAVE28-BAD-ARM", "path": "bad.json",
                        "bytes": len(bad_raw), "sha256": bad_pin["sha256"],
                        "scope_id": animal_document["scope_id"],
                    }],
                    "claims": [{
                        "claim_id": "TEST-WAVE28-BAD-ARM-CLAIM", "claim_kind": "research_evidence_completeness",
                        "scope_id": animal_document["scope_id"],
                        "requirements": [{"domain": empirical.D1}],
                    }],
                }
                request_path = root / "request.json"
                request_path.write_text(json.dumps(request))
                output_path = root / "out.json"
                with self.subTest(cli=label):
                    code, printed, stderr = invoke_cli([
                        "compose-safety-evidence-ledger", "--request", str(request_path),
                        "--out", str(output_path),
                    ])
                    self.assertEqual(code, 2)
                    self.assertEqual(printed, b"")
                    self.assertNotIn("Traceback", stderr)
                    self.assertIn("arm_id must be a string", stderr)
                    self.assertFalse(output_path.exists())


    def test_exact_parser_skips_generic_for_every_exact_schema_and_keeps_genomic_semantics(self):
        exact_schemas = (
            ledger_module.ORGANISMAL_EXPOSURE_EMPIRICAL_SCHEMA,
            ledger_module.IMMUNE_PATHOLOGY_EMPIRICAL_SCHEMA,
            ledger_module.REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL_SCHEMA,
            ledger_module.PLANT_REGENERATION_GENERATIONAL_EMPIRICAL_SCHEMA,
            ledger_module.LONGEVITY_AGING_EMPIRICAL_SCHEMA,
            ledger_module.REGENERATIVE_REPAIR_EMPIRICAL_SCHEMA,
            ledger_module.COMBINATION_INTERACTION_EMPIRICAL_SCHEMA,
            ledger_module.GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA,
        )
        with mock.patch.object(
            ledger_module, "_parse_json", side_effect=AssertionError("generic parser invoked"),
        ):
            for schema in exact_schemas:
                raw = b'{"schema_id":"' + schema.encode("ascii") + b'"}'
                self.assertEqual(
                    ledger_module._parse_report_json(raw, "TEST-WAVE28-EXACT-" + schema),
                    {"schema_id": schema},
                )
            parsed = ledger_module._parse_report_json(self.demo_raw, "TEST-WAVE28-EXACT-DEMO")
            self.assertEqual(parsed["schema_id"], ledger_module.GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA)
            decimal_raw = (
                b'{"schema_id":"'
                + ledger_module.GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA.encode("ascii")
                + b'","a":1.2500,"b":-0.0,"c":7,"d":1e2}'
            )
            decimal_parsed = ledger_module._parse_report_json(decimal_raw, "TEST-WAVE28-EXACT-DECIMAL")
            self.assertIsInstance(decimal_parsed["a"], Decimal)
            self.assertEqual(decimal_parsed["a"], Decimal("1.2500"))
            self.assertIsInstance(decimal_parsed["c"], int)
            self.assertEqual(decimal_parsed["c"], 7)
            duplicate_raw = (
                b'{"schema_id":"'
                + ledger_module.GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA.encode("ascii")
                + b'","a":1,"a":2}'
            )
            with self.assertRaisesRegex(ValueError, "duplicate JSON object key"):
                ledger_module._parse_report_json(duplicate_raw, "TEST-WAVE28-EXACT-DUPLICATE")

    def test_default_raw_nesting_limit_names_genomic_and_combination(self):
        limit = ledger_module.MAX_GENOMIC_JSON_NESTING
        self.assertEqual(limit, ledger_module.MAX_COMBINATION_JSON_NESTING)
        nested = b"[" * limit + b"0" + b"]" * limit
        genomic = ledger_module.GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA.encode("ascii")
        combination = ledger_module.COMBINATION_INTERACTION_EMPIRICAL_SCHEMA.encode("ascii")
        cases = (
            (
                b'{"schema_id":"' + genomic + b'","padding":' + nested + b"}",
                f"genomic-instability raw JSON nesting exceeds {limit}",
            ),
            (
                b'{"padding":' + nested + b',"schema_id":"' + genomic + b'"}',
                f"TEST-WAVE28-DEFAULT-NESTING raw JSON nesting exceeds {ledger_module.MAX_JSON_NESTING}",
            ),
            (
                b'{"schema_id":"' + combination + b'","padding":' + nested + b"}",
                f"combination-interaction raw JSON nesting exceeds {limit}",
            ),
        )
        for raw, message in cases:
            with self.subTest(message=message), mock.patch.object(
                ledger_module, "_parse_json", side_effect=AssertionError("generic tree materialized"),
            ):
                with self.assertRaisesRegex(ValueError, message):
                    ledger_module._parse_report_json(raw, "TEST-WAVE28-DEFAULT-NESTING")

    def test_deep_root_array_and_deep_padding_before_late_schema(self):
        limit = ledger_module.MAX_JSON_NESTING
        self.assertEqual(limit, 128)
        schema = ledger_module.GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA.encode("ascii")
        probes = (
            (
                b"[" * 200_000 + b"]" * 200_000,
                "TEST-WAVE28-DEEP-ROOT",
                f"TEST-WAVE28-DEEP-ROOT raw JSON nesting exceeds {limit}",
            ),
            (
                b'{"padding":' + b"[" * 200_000 + b"0" + b"]" * 200_000
                + b',"schema_id":"' + schema + b'"}',
                "TEST-WAVE28-DEEP-PADDING",
                f"TEST-WAVE28-DEEP-PADDING raw JSON nesting exceeds {limit}",
            ),
        )
        for raw, label, message in probes:
            with self.subTest(label=label):
                tracemalloc.start()
                try:
                    with self.assertRaisesRegex(ValueError, message):
                        ledger_module._report_raw_json_stats(raw, label)
                    _current, peak = tracemalloc.get_traced_memory()
                finally:
                    tracemalloc.stop()
                self.assertLess(peak, 8 * 1024 * 1024, label)

    def test_late_unit_risk_bucket_selector_ownership_and_mismatch(self):
        _animal_report, _animal_raw, animal_composed, _document = self.complete["animal"]
        source = animal_composed["sources"][0]
        scope = source["scope_id"]
        occurrence = next(
            item for domain_name, item in self.eligible_occurrences(source)
            if domain_name == empirical.D6
            and item["native_occurrence_context"]["scope"].get("late_unit_risk_status") == "not_applicable"
            and item["native_identifier_ids"].get("late_unit_risk_bucket_status_ids")
        )
        observation_id = occurrence["native_identifier_ids"]["observation_ids"][0]
        bucket_status = occurrence["native_identifier_ids"]["late_unit_risk_bucket_status_ids"][0]
        self.assertNotIn("late_unit_risk_status_ids", occurrence["native_identifier_ids"])
        bucket_requirement = canonical_requirement(empirical.D6, scope, observation_ids=[observation_id])
        old_selector = canonical_requirement(
            empirical.D6, scope, observation_ids=[observation_id],
            late_unit_risk_status_ids=[bucket_status],
        )
        old_coverage = coverage_for([source], old_selector)
        self.assertEqual(old_coverage["status"], "blocked_missing")
        self.assertEqual(old_coverage["missing_late_unit_risk_status_ids"], [])
        self.assertIn("genomic_instability_oncogenic_joint_occurrence_gap", old_coverage["blocking_codes"])
        self.assertTrue(old_coverage["joint_occurrence_gap_ids"])
        self.assertNotEqual(old_coverage["status"], "satisfied_measured_complete")
        new_selector = canonical_requirement(
            empirical.D6, scope, observation_ids=[observation_id],
            late_unit_risk_bucket_status_ids=[bucket_status],
        )
        new_coverage = coverage_for([source], new_selector)
        self.assertEqual(new_coverage["status"], "satisfied_measured_complete")
        self.assertEqual(new_coverage["missing_late_unit_risk_bucket_status_ids"], [])
        self.assertEqual(new_coverage["joint_occurrence_gap_ids"], [])
        self.assertEqual(coverage_for([source], bucket_requirement)["status"], "satisfied_measured_complete")
        d6_domain = next(item for item in source["native_domains"] if item["domain"] == empirical.D6)
        old_pointer = d6_domain["native_identifier_pointers"]["late_unit_risk_status_ids"][bucket_status]
        bucket_pointer = d6_domain["native_identifier_pointers"]["late_unit_risk_bucket_status_ids"][bucket_status]
        self.assertTrue(old_pointer.startswith("/observations/"), old_pointer)
        self.assertTrue(old_pointer.endswith("/late_unit_risk_status"), old_pointer)
        self.assertTrue(
            bucket_pointer.startswith("/cessation_design/late_surveillance/late_risk_sets/"),
            bucket_pointer,
        )
        mirror = next(item for _domain, item in self.mirror_occurrences(source))
        mirror_ids = mirror["native_identifier_ids"]
        self.assertIn(bucket_status, mirror_ids["late_unit_risk_bucket_status_ids"])
        self.assertNotIn("late_unit_risk_status_ids", mirror_ids)
        self.assertEqual(mirror["native_occurrence_context"]["scope"]["late_unit_risk_bucket_status"], bucket_status)
        mirror_selector = canonical_requirement(
            empirical.D6, scope, terminal_disposition_mirror_ids=mirror_ids["terminal_disposition_mirror_ids"],
            late_unit_risk_bucket_status_ids=[bucket_status],
        )
        mirror_coverage = coverage_for([source], mirror_selector)
        self.assertEqual(mirror_coverage["status"], "blocked_insufficient")
        self.assertEqual(mirror_coverage["missing_late_unit_risk_bucket_status_ids"], [])
        self.assertNotIn("genomic_instability_oncogenic_joint_occurrence_gap", mirror_coverage["blocking_codes"])

    def test_genomic_axis_ids_empty_accepted_nonempty_rejected_and_canonical_roundtrip(self):
        domain = DOMAINS[-1]
        empty_request = request_for("TEST-WAVE28-AXIS", "report.json", b"{}", SCOPE, [{"domain": domain, "axis_ids": []}])
        canonical_empty = ledger_module._canonical_request(empty_request)
        canonical_requirement_record = canonical_empty[2][0]["requirements"][0]
        self.assertEqual(canonical_requirement_record["axis_ids"], [])
        echo_request = request_for(
            "TEST-WAVE28-AXIS", "report.json", b"{}", SCOPE, [copy.deepcopy(canonical_requirement_record)],
        )
        self.assertEqual(
            ledger_module._canonical_request(echo_request)[2][0]["requirements"][0],
            canonical_requirement_record,
        )
        helper_request = request_for(
            "TEST-WAVE28-AXIS", "report.json", b"{}", SCOPE,
            [canonical_requirement(domain, SCOPE)],
        )
        self.assertEqual(
            ledger_module._canonical_request(helper_request)[2][0]["requirements"][0],
            canonical_requirement_record,
        )
        nonempty_request = request_for(
            "TEST-WAVE28-AXIS", "report.json", b"{}", SCOPE,
            [{"domain": domain, "axis_ids": ["TEST-WAVE28-AXIS-ID"]}],
        )
        with self.assertRaisesRegex(ValueError, "axis_ids"):
            ledger_module._canonical_request(nonempty_request)
        mismatched_scope = copy.deepcopy(canonical_requirement_record)
        mismatched_scope["scope_id"] = "TEST-WAVE28-OTHER-SCOPE"
        with self.assertRaisesRegex(ValueError, "scope_id"):
            ledger_module._canonical_request(
                request_for("TEST-WAVE28-AXIS", "report.json", b"{}", SCOPE, [mismatched_scope])
            )

    def test_inventory_memoization_does_not_expand_repeated_components_per_requirement(self):
        animal_report, animal_raw, animal_composed, _document = self.complete["animal"]
        parsed = ledger_module._parse_report_json(animal_raw, "TEST-WAVE28-INVENTORY")
        pin = {"path": "animal.json", "bytes": len(animal_raw), "sha256": hashlib.sha256(animal_raw).hexdigest()}
        report = copy.deepcopy(parsed)

        target_arm = report["arms"][0]
        repeated_units = CountingList(target_arm["analyzed_unit_ids"] * 1024)
        target_arm["analyzed_unit_ids"] = repeated_units
        base_requirement = next(
            item for item in report["requirements"] if item["arm_id"] == target_arm["arm_id"]
        )
        for index in range(256):
            duplicate = copy.deepcopy(base_requirement)
            duplicate["requirement_id"] = f"TEST-WAVE28-INVENTORY-DUPLICATE-{index:04d}"
            report["requirements"].append(duplicate)
        with mock.patch.object(
            ledger_module, "_validate_genomic_instability_oncogenic_empirical_report",
            return_value=report,
        ):
            accounting = ledger_module._adapt_genomic_instability_oncogenic_empirical(
                "TEST-WAVE28-INVENTORY", parsed, pin, animal_composed["sources"][0]["scope_id"],
                _preflight_only=True, _accounting_only=True,
            )
        self.assertLessEqual(
            repeated_units.iterations, 2,
            f"arm analyzed_unit_ids iterated {repeated_units.iterations} times with repeated requirements",
        )
        self.assertGreater(len(report["requirements"]), 256)
        self.assertGreater(accounting["resource_usage"]["preflight_status_records"]["used"], 0)
        self.assertLessEqual(
            accounting["resource_usage"]["preflight_status_records"]["used"],
            ledger_module.MAX_GENOMIC_ADAPTER_STATUS_RECORDS,
        )

    def test_d6_mirror_work_reuses_mirror_ids_and_snapshot_has_single_copy_isolation(self):
        _animal_report, animal_raw, animal_composed, _document = self.complete["animal"]
        parsed = ledger_module._parse_report_json(animal_raw, "TEST-WAVE28-MIRROR-WORK")
        pin = {"path": "animal.json", "bytes": len(animal_raw), "sha256": hashlib.sha256(animal_raw).hexdigest()}
        scope = animal_composed["sources"][0]["scope_id"]
        with mock.patch.object(
            ledger_module, "_validate_genomic_instability_oncogenic_empirical_report",
            return_value=parsed,
        ):
            accounting = ledger_module._adapt_genomic_instability_oncogenic_empirical(
                "TEST-WAVE28-MIRROR-WORK", parsed, pin, scope,
                _preflight_only=True, _accounting_only=True,
            )
            ledger_module._adapt_genomic_instability_oncogenic_empirical(
                "TEST-WAVE28-MIRROR-WORK", parsed, pin, scope,
                _preflight_only=True, _cached_plan=accounting,
            )
        context_calls = {"mirror_occurrence": 0, "terminal_mirror": 0, "post_discontinuation_mirror": 0}
        original_context_id = ledger_module._genomic_context_id
        original_empirical_domain = ledger_module._empirical_domain
        snapshot_checks = []

        def counting_context_id(prefix, value, source_sha256):
            if prefix in context_calls:
                context_calls[prefix] += 1
            return original_context_id(prefix, value, source_sha256)

        def checking_empirical_domain(domain, gate, identifiers, id_statuses, evidence_snapshot):
            if domain == empirical.D6:
                snapshot_checks.append((
                    evidence_snapshot["summary"] is parsed["domain_summaries"][domain],
                    evidence_snapshot["native_evidence_ledger"] is parsed["evidence_ledger"][domain],
                    evidence_snapshot["native_cessation_design"] is parsed["cessation_design"],
                ))
            return original_empirical_domain(domain, gate, identifiers, id_statuses, evidence_snapshot)

        with (
            mock.patch.object(ledger_module, "_genomic_context_id", side_effect=counting_context_id),
            mock.patch.object(ledger_module, "_empirical_domain", side_effect=checking_empirical_domain),
        ):
            materialized = ledger_module._adapt_genomic_instability_oncogenic_empirical(
                "TEST-WAVE28-MIRROR-WORK", parsed, pin, scope, _cached_plan=accounting,
            )
        mirror_count = sum(
            1 for _domain, _item in self.mirror_occurrences(materialized)
        )
        self.assertEqual(mirror_count, 4)
        for prefix in context_calls:
            self.assertEqual(context_calls[prefix], mirror_count, prefix)
        self.assertTrue(snapshot_checks)
        self.assertTrue(all(all(flags) for flags in snapshot_checks), snapshot_checks)
        d6_record = next(item for item in materialized["native_domains"] if item["domain"] == empirical.D6)
        self.assertEqual(
            d6_record["native_evidence_snapshot"]["summary"],
            parsed["domain_summaries"][empirical.D6],
        )
        self.assertIsNot(
            d6_record["native_evidence_snapshot"]["summary"],
            parsed["domain_summaries"][empirical.D6],
        )
        before = copy.deepcopy(parsed["domain_summaries"][empirical.D6])
        d6_record["native_evidence_snapshot"]["summary"]["sentinel"] = "isolated"
        self.assertEqual(parsed["domain_summaries"][empirical.D6], before)


    def test_unit_component_cache_base_terminal_unallocated_reuse_and_plan_digests(self):
        _animal_report, animal_raw, animal_composed, _document = self.complete["animal"]
        parsed = ledger_module._parse_report_json(animal_raw, "TEST-WAVE28-CACHE-REUSE")
        report = copy.deepcopy(parsed)
        pin = {"path": "animal.json", "bytes": len(animal_raw), "sha256": hashlib.sha256(animal_raw).hexdigest()}
        scope = animal_composed["sources"][0]["scope_id"]

        component_ids = [item["component_id"] for item in report["assignment_components"][:2]]
        unallocated_unit_id = report["units"][-1]["unit_id"]
        shared_unit_id = report["units"][0]["unit_id"]
        wrapped_units = []
        for unit in report["units"]:
            if unit["unit_id"] == unallocated_unit_id:
                unit["assignment_component_ids"] = CountingList(component_ids, passthrough_deepcopy=True)
                wrapped_units.append(unit["assignment_component_ids"])
            elif unit["unit_id"] == shared_unit_id:
                unit["assignment_component_ids"] = CountingList([component_ids[0]], passthrough_deepcopy=True)
                wrapped_units.append(unit["assignment_component_ids"])
        for arm in report["arms"]:
            arm["allocated_unit_ids"] = [uid for uid in arm["allocated_unit_ids"] if uid != unallocated_unit_id]
            arm["analyzed_unit_ids"] = [uid for uid in arm["analyzed_unit_ids"] if uid != unallocated_unit_id]
        with mock.patch.object(
            ledger_module, "_validate_genomic_instability_oncogenic_empirical_report",
            return_value=report,
        ):
            accounting = ledger_module._adapt_genomic_instability_oncogenic_empirical(
                "TEST-WAVE28-CACHE-REUSE", parsed, pin, scope,
                _preflight_only=True, _accounting_only=True,
            )
            for wrapped in wrapped_units:
                self.assertLessEqual(
                    wrapped.iterations, 2,
                    f"component list expanded {wrapped.iterations} times in accounting phase",
                )
                self.assertGreater(wrapped.iterations, 0)
            cache = accounting["identifier_cache"]
            unit_base_cache = cache["unit_base_identifiers"]
            terminal_cache = cache["unit_terminal_identifiers"]
            component_cache = cache["component_identifiers"]
            unallocated_inventory = cache["unallocated_inventory"]
            self.assertIsInstance(unallocated_inventory, tuple)
            self.assertTrue(all(isinstance(key, str) for key in unit_base_cache))
            self.assertTrue(all(isinstance(key, str) for key in terminal_cache))
            for unit_id, entries in terminal_cache.items():
                self.assertTrue(entries)
                self.assertTrue({entry[0] for entry in entries} <= {
                    "terminal_disposition_ids", "timepoint_ids",
                }, unit_id)
                self.assertLessEqual(len(entries), 2)
            for unit_id, entries in unit_base_cache.items():
                self.assertNotIn("terminal_disposition_ids", {entry[0] for entry in entries}, unit_id)
                if any(
                    entry[0] == "assignment_component_ids" for entry in entries
                ):
                    component_pointers = {
                        entry[2] for entry in entries if entry[0] == "assignment_component_ids"
                    }
                    self.assertEqual(len(component_pointers), 1)
            shared_entries = unit_base_cache[shared_unit_id]
            unallocated_entries = unit_base_cache[unallocated_unit_id]
            shared_kind_entry = shared_entries[
                next(index for index, entry in enumerate(shared_entries)
                     if entry[0] == "assignment_component_ids" and entry[1] == component_ids[0]) + 1
            ]
            for index, entry in enumerate(unallocated_entries):
                if entry[0] != "assignment_component_ids" or entry[1] not in component_ids:
                    continue
                kind_entry = unallocated_entries[index + 1]
                self.assertIn(kind_entry, component_cache[entry[1]])
                if entry[1] == component_ids[0]:
                    self.assertIs(kind_entry, shared_kind_entry)
            self.assertIn(shared_kind_entry, component_cache[component_ids[0]])
            unallocated_pair = next(item for item in unallocated_inventory if item[0] == unallocated_unit_id)
            self.assertIs(unallocated_pair[1], unit_base_cache[unallocated_unit_id])
            self.assertIs(unallocated_pair[2], terminal_cache[unallocated_unit_id])
            cached_unit_base = dict(unit_base_cache)
            cached_component_cache = component_cache
            cached_component_ids = set(component_cache)

            ledger_module._adapt_genomic_instability_oncogenic_empirical(
                "TEST-WAVE28-CACHE-REUSE", report, pin, scope,
                _preflight_only=True, _cached_plan=accounting,
            )
            materialized = ledger_module._adapt_genomic_instability_oncogenic_empirical(
                "TEST-WAVE28-CACHE-REUSE", report, pin, scope,
                _cached_plan=accounting,
            )
        self.assertEqual(materialized["schema_id"], ledger_module.GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA)
        self.assertIs(accounting["identifier_cache"]["component_identifiers"], cached_component_cache)
        self.assertEqual(set(cached_component_cache), cached_component_ids)
        self.assertIs(
            accounting["identifier_cache"]["unallocated_inventory"], unallocated_inventory,
        )
        for unit_id, entries in cached_unit_base.items():
            self.assertIs(accounting["identifier_cache"]["unit_base_identifiers"][unit_id], entries)
        for domain_plan in accounting["domains"].values():
            self.assertTrue(domain_plan["occurrences"])
            for occurrence in domain_plan["occurrences"]:
                self.assertEqual(set(occurrence), {"occurrence_id", "identifier_count", "identifier_digest"})
                self.assertGreater(occurrence["identifier_count"], 0)
                self.assertEqual(len(occurrence["identifier_digest"]), 64)


    def test_cached_plan_requires_current_keys_and_detects_occurrence_drift(self):
        _animal_report, animal_raw, animal_composed, _document = self.complete["animal"]
        parsed = ledger_module._parse_report_json(animal_raw, "TEST-WAVE28-PLAN-DRIFT")
        pin = {"path": "animal.json", "bytes": len(animal_raw), "sha256": hashlib.sha256(animal_raw).hexdigest()}
        scope = animal_composed["sources"][0]["scope_id"]
        plan = ledger_module._adapt_genomic_instability_oncogenic_empirical(
            "TEST-WAVE28-PLAN-DRIFT", parsed, pin, scope, _preflight_only=True,
        )
        domain, domain_plan = next(
            (domain, domain_plan) for domain, domain_plan in plan["domains"].items()
            if domain_plan["occurrences"]
        )
        self.assertEqual(
            set(domain_plan["occurrences"][0]),
            {"occurrence_id", "identifier_count", "identifier_digest"},
        )

        def materialize_with(mutate_plan=None, mutate_occurrence=None):
            plan_copy = copy.deepcopy(plan)
            if mutate_plan is not None:
                mutate_plan(plan_copy)
            if mutate_occurrence is not None:
                domains = plan_copy["domains"]
                occurrences = domains[domain]["occurrences"]
                mutate_occurrence(occurrences[0])
            return ledger_module._adapt_genomic_instability_oncogenic_empirical(
                "TEST-WAVE28-PLAN-DRIFT", parsed, pin, scope, _cached_plan=plan_copy,
            )

        with self.assertRaisesRegex(ValueError, "identifier_cache"):
            materialize_with(mutate_plan=lambda value: value.pop("identifier_cache"))
        for bad_cache in (None, [], "cache"):
            with self.subTest(bad_cache=bad_cache), self.assertRaisesRegex(ValueError, "identifier_cache"):
                materialize_with(mutate_plan=lambda value, cache=bad_cache: value.update(identifier_cache=cache))
        for cache_key in (
            "component_identifiers", "unit_base_identifiers", "unit_terminal_identifiers",
            "unallocated_inventory", "arm_analyzed_units",
        ):
            def drop_cache_key(plan_copy, key=cache_key):
                plan_copy["identifier_cache"].pop(key)
            with self.subTest(cache_key=cache_key), self.assertRaisesRegex(ValueError, cache_key):
                materialize_with(mutate_plan=drop_cache_key)
        with self.assertRaisesRegex(ValueError, "must be objects"):
            materialize_with(
                mutate_plan=lambda value: value["identifier_cache"].update(component_identifiers=[])
            )
        with self.assertRaisesRegex(ValueError, "domains"):
            materialize_with(mutate_plan=lambda value: value.pop("domains"))
        with self.assertRaisesRegex(ValueError, "identifier_count"):
            materialize_with(mutate_occurrence=lambda item: item.pop("identifier_count"))
        with self.assertRaisesRegex(ValueError, "identifier_digest"):
            materialize_with(mutate_occurrence=lambda item: item.pop("identifier_digest"))
        with self.assertRaisesRegex(ValueError, "occurrence_id"):
            materialize_with(mutate_occurrence=lambda item: item.pop("occurrence_id"))
        with self.assertRaisesRegex(ValueError, "malformed identifier metadata"):
            materialize_with(mutate_occurrence=lambda item: item.update(identifier_count="1"))
        with self.assertRaisesRegex(ValueError, "malformed identifier metadata"):
            materialize_with(mutate_occurrence=lambda item: item.update(identifier_digest=None))
        with self.assertRaisesRegex(RuntimeError, "occurrence plan drift"):
            materialize_with(
                mutate_occurrence=lambda item: item.update(identifier_count=item["identifier_count"] + 1)
            )
        with self.assertRaisesRegex(RuntimeError, "occurrence plan drift"):
            materialize_with(
                mutate_occurrence=lambda item: item.update(identifier_digest="0" * 64)
            )

        def legacy_shape(item):
            item.pop("identifier_count")
            item.pop("identifier_digest")
            item["identifiers"] = []
        with self.assertRaisesRegex(ValueError, "identifier_count.*identifier_digest"):
            materialize_with(mutate_occurrence=legacy_shape)

    def test_provisional_raw_budget_late_and_exact_schema_pre_materialization(self):
        genomic_schema = ledger_module.GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA
        genomic_bytes = genomic_schema.encode("ascii")
        flat_values = b",".join(b"0" for _ in range(512))
        late_genomic = (
            b'{"padding":[' + flat_values + b'],"schema_id":"' + genomic_bytes + b'"}'
        )
        late_unknown = (
            b'{"padding":[' + flat_values + b'],"schema_id":"baseevidence-unknown-late-schema/1"}'
        )
        with mock.patch.object(ledger_module, "MAX_PROVISIONAL_JSON_NODES", 12):
            with self.assertRaisesRegex(ValueError, r"TEST-WAVE28-LATE-FLAT raw JSON nodes exceed 12"):
                ledger_module._parse_report_json(late_genomic, "TEST-WAVE28-LATE-FLAT")
            with self.assertRaisesRegex(ValueError, r"TEST-WAVE28-LATE-UNKNOWN raw JSON nodes exceed 12"):
                ledger_module._parse_report_json(late_unknown, "TEST-WAVE28-LATE-UNKNOWN")
        with mock.patch.object(ledger_module, "_parse_json", side_effect=AssertionError("generic parser invoked")):
            with self.assertRaisesRegex(ValueError, r"TEST-WAVE28-ROOT-FLAT raw JSON nodes exceed 12"):
                with mock.patch.object(ledger_module, "MAX_PROVISIONAL_JSON_NODES", 12):
                    ledger_module._parse_report_json(b"[" + flat_values + b"]", "TEST-WAVE28-ROOT-FLAT")
            with mock.patch.object(ledger_module, "MAX_PROVISIONAL_JSON_NODES", 12):
                with self.assertRaisesRegex(ValueError, r"TEST-WAVE28-MISSING-SCHEMA raw JSON nodes exceed 12"):
                    ledger_module._parse_report_json(b'{"padding":[' + flat_values + b"]}", "TEST-WAVE28-MISSING-SCHEMA")
        late_nodes = (
            b'{"padding":[0,0,0],"schema_id":"' + genomic_bytes + b'"}'
        )
        with mock.patch.object(ledger_module, "MAX_GENOMIC_JSON_NODES", 4):
            with self.assertRaisesRegex(ValueError, r"genomic-instability raw JSON nodes exceed 4"):
                ledger_module._parse_report_json(late_nodes, "TEST-WAVE28-LATE-GENOMIC-NODES")
        legacy_raw = b'{"schema_id":"' + ledger_module.CLONAL_SCHEMA.encode("ascii") + b'"}'
        with mock.patch.object(ledger_module, "_parse_json", return_value={"legacy": True}) as generic:
            self.assertEqual(
                ledger_module._parse_report_json(legacy_raw, "TEST-WAVE28-LEGACY-FALLBACK"),
                {"legacy": True},
            )
            generic.assert_called_once()
        with mock.patch.object(ledger_module, "_parse_json", side_effect=AssertionError("generic parser invoked")):
            with mock.patch.object(ledger_module, "MAX_PROVISIONAL_JSON_NODES", 12):
                with self.assertRaisesRegex(ValueError, r"TEST-WAVE28-LEGACY-BUDGET raw JSON nodes exceed 12"):
                    ledger_module._parse_report_json(
                        b'{"padding":[' + flat_values + b'],"schema_id":"'
                        + ledger_module.CLONAL_SCHEMA.encode("ascii") + b'"}',
                        "TEST-WAVE28-LEGACY-BUDGET",
                    )
        for schema, config in ledger_module._REPORT_SCHEMA_REGISTRY.items():
            raw = b'{"schema_id":"' + schema.encode("ascii") + b'","padding":[0]}'
            with self.subTest(exact_schema=schema), mock.patch.object(
                ledger_module, "_loads_strict_json", side_effect=AssertionError("tree materialized"),
            ):
                with mock.patch.object(ledger_module, config["json_nodes"], 3):
                    with self.assertRaises(ValueError) as raised:
                        ledger_module._parse_report_json(raw, "TEST-WAVE28-EXACT-LIMIT")
                self.assertIn(f"{config['raw_label']} raw JSON nodes exceed 3", str(raised.exception))
        exposure_schema = ledger_module.ORGANISMAL_EXPOSURE_EMPIRICAL_SCHEMA
        exposure_raw = b'{"schema_id":"' + exposure_schema.encode("ascii") + b'","padding":[[0]]}'
        with mock.patch.object(ledger_module, "_loads_strict_json", side_effect=AssertionError("tree materialized")):
            with mock.patch.object(ledger_module, "MAX_JSON_NESTING", 2):
                with self.assertRaisesRegex(ValueError, r"organismal-exposure raw JSON nesting exceeds 2"):
                    ledger_module._parse_report_json(exposure_raw, "TEST-WAVE28-EXACT-NESTING")
        with mock.patch.object(ledger_module, "_parse_json", side_effect=AssertionError("generic parser invoked")), mock.patch.object(
            ledger_module, "_loads_strict_json", side_effect=AssertionError("tree materialized"),
        ):
            with self.assertRaisesRegex(ValueError, r"unsupported report schema_id: 'baseevidence-unknown/1'"):
                ledger_module._parse_report_json(b'{"schema_id":"baseevidence-unknown/1"}', "TEST-WAVE28-UNKNOWN-SCHEMA")

    def test_cached_identifier_cache_digest_inventory_tamper_and_malformed_shapes(self):
        _animal_report, animal_raw, animal_composed, _document = self.complete["animal"]
        parsed = ledger_module._parse_report_json(animal_raw, "TEST-WAVE28-CACHE-DIGEST")
        report = copy.deepcopy(parsed)
        pin = {"path": "animal.json", "bytes": len(animal_raw), "sha256": hashlib.sha256(animal_raw).hexdigest()}
        scope = animal_composed["sources"][0]["scope_id"]
        unallocated_unit_id = report["units"][-1]["unit_id"]
        for arm in report["arms"]:
            arm["allocated_unit_ids"] = [uid for uid in arm["allocated_unit_ids"] if uid != unallocated_unit_id]
            arm["analyzed_unit_ids"] = [uid for uid in arm["analyzed_unit_ids"] if uid != unallocated_unit_id]
        with mock.patch.object(
            ledger_module, "_validate_genomic_instability_oncogenic_empirical_report",
            return_value=report,
        ):
            plan = ledger_module._adapt_genomic_instability_oncogenic_empirical(
                "TEST-WAVE28-CACHE-DIGEST", parsed, pin, scope, _preflight_only=True,
            )
        unit_base_id = next(iter(plan["identifier_cache"]["unit_base_identifiers"]))
        unit_terminal_id = next(iter(plan["identifier_cache"]["unit_terminal_identifiers"]))
        component_id = next(iter(plan["identifier_cache"]["component_identifiers"]))
        arm_id = next(iter(plan["identifier_cache"]["arm_analyzed_units"]))

        def materialize_cached(candidate):
            return ledger_module._adapt_genomic_instability_oncogenic_empirical(
                "TEST-WAVE28-CACHE-DIGEST", report, pin, scope, _cached_plan=candidate,
            )

        valid = materialize_cached(copy.deepcopy(plan))
        self.assertEqual(valid["schema_id"], ledger_module.GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA)
        with mock.patch.object(
            ledger_module, "_empirical_domain", side_effect=AssertionError("domain emitted before cache validation"),
        ):
            def fabricate_unallocated(cache):
                first = cache["unallocated_inventory"][0]
                cache["unallocated_inventory"] = (("FABRICATED-UNALLOCATED-UNIT", first[1], first[2]), *cache["unallocated_inventory"][1:])

            def fabricate_base(cache):
                entries = cache["unit_base_identifiers"][unit_base_id]
                cache["unit_base_identifiers"][unit_base_id] = (
                    ("unit_ids", "FABRICATED-BASE-UNIT", "/units/0/unit_id"), *entries[1:],
                )

            def fabricate_terminal(cache):
                entries = cache["unit_terminal_identifiers"][unit_terminal_id]
                cache["unit_terminal_identifiers"][unit_terminal_id] = (
                    ("terminal_disposition_ids", "FABRICATED-TERMINAL", "/units/0/terminal_disposition"), *entries[1:],
                )

            def fabricate_component(cache):
                cache["component_identifiers"][component_id] = (
                    ("assignment_component_kind_ids", "FABRICATED-COMPONENT", "/assignment_components/0/component_kind"),
                )

            def reorder_inventory(cache):
                cache["unallocated_inventory"] = tuple(
                    (unit_id, tuple(reversed(base)), tuple(reversed(terminal)))
                    for unit_id, base, terminal in cache["unallocated_inventory"]
                )

            for name, mutate in (
                ("fabricated_unallocated_unit_id", fabricate_unallocated),
                ("inventory_unit_base_identifier", fabricate_base),
                ("inventory_unit_terminal_identifier", fabricate_terminal),
                ("inventory_arm_analyzed_units", lambda cache: cache["arm_analyzed_units"].__setitem__(
                    arm_id, (*cache["arm_analyzed_units"][arm_id], "FABRICATED-ANALYZED-UNIT"),
                )),
                ("inventory_component_identifier", fabricate_component),
                ("reordered_unallocated_inventory_entries", reorder_inventory),
                ("extra_cache_entry", lambda cache: cache["unit_base_identifiers"].__setitem__("EXTRA-UNIT", ())),
            ):
                candidate = copy.deepcopy(plan)
                mutate(candidate["identifier_cache"])
                with self.subTest(tamper=name), self.assertRaisesRegex(ValueError, "identifier_cache"):
                    materialize_cached(candidate)
            malformed_inventories = (
                ("non_iterable", 7),
                ("string", "bad"),
                ("bad_entry", ["bad"]),
                ("wrong_entry_length", [(unallocated_unit_id, ())]),
                ("bad_base_collection", [(unallocated_unit_id, 5, ())]),
                ("bad_terminal_collection", [(unallocated_unit_id, (), "bad")]),
                ("bad_entry_length", [(unallocated_unit_id, [("kind", "id")], ())]),
                ("bad_pointer_type", [(unallocated_unit_id, [("kind", "id", None)], [("kind", "id", 5)])]),
            )
            for name, malformed in malformed_inventories:
                candidate = copy.deepcopy(plan)
                candidate["identifier_cache"]["unallocated_inventory"] = malformed
                with self.subTest(malformed=name), self.assertRaises(ValueError) as raised:
                    materialize_cached(candidate)
                self.assertNotIsInstance(raised.exception, TypeError)
        self.assertGreater(len(plan["identifier_cache"]["unallocated_inventory"]), 0)

    def test_cached_plan_report_substitution_is_rejected_before_emission(self):
        _animal_report, animal_raw, animal_composed, _document = self.complete["animal"]
        parsed = ledger_module._parse_report_json(animal_raw, "TEST-WAVE28-CACHED-REPORT")
        pin = {"path": "animal.json", "bytes": len(animal_raw), "sha256": hashlib.sha256(animal_raw).hexdigest()}
        scope = animal_composed["sources"][0]["scope_id"]
        plan = ledger_module._adapt_genomic_instability_oncogenic_empirical(
            "TEST-WAVE28-CACHED-REPORT", parsed, pin, scope, _preflight_only=True,
        )
        self.assertNotIn("identifier_cache_digest", plan)

        def materialize(candidate, document=parsed):
            return ledger_module._adapt_genomic_instability_oncogenic_empirical(
                "TEST-WAVE28-CACHED-REPORT", document, pin, scope, _cached_plan=candidate,
            )

        baseline = materialize(copy.deepcopy(plan))
        self.assertEqual(baseline["schema_id"], ledger_module.GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA)
        distinct_same = materialize(plan, copy.deepcopy(parsed))
        self.assertEqual(
            ledger_module._canonical_genomic_json(distinct_same),
            ledger_module._canonical_genomic_json(baseline),
        )
        tampered = copy.deepcopy(plan)
        cached_report = tampered["native_report"]
        observation = next(
            item for item in cached_report["observations"]
            if item["observation_id"] == "TEST-O-00069"
        )
        observation["vaf"] = observation["vaf"] + Decimal("0.1")
        gate = cached_report["evidence_gates"][next(iter(cached_report["evidence_gates"]))]
        gate["evidence_status"] = "blocked_insufficient"
        gate["gate_passed_for_research_evidence"] = False
        gate["blocking_codes"] = ["TAMPERED-BLOCKING-CODE"]
        gate["blocking_reasons"] = ["TAMPERED-BLOCKING-REASON"]
        first_flag = next(iter(cached_report["claim_flags"]))
        cached_report["claim_flags"][first_flag] = True
        with mock.patch.object(
            ledger_module, "_empirical_domain", side_effect=AssertionError("domain emitted before report correspondence"),
        ):
            with self.assertRaisesRegex(ValueError, "cached plan native_report does not match"):
                materialize(tampered)
            for bad_document in ([], None, "report"):
                with self.subTest(bad_document=type(bad_document).__name__), self.assertRaises(ValueError):
                    materialize(copy.deepcopy(plan), bad_document)
            for bad_native in (None, [], "report", {}):
                candidate = copy.deepcopy(plan)
                candidate["native_report"] = bad_native
                with self.subTest(bad_native=repr(bad_native)), self.assertRaises(ValueError):
                    materialize(candidate)
            missing_native = copy.deepcopy(plan)
            missing_native.pop("native_report")
            with self.assertRaises(ValueError):
                materialize(missing_native)
            cyclic = {}
            cyclic["self"] = cyclic
            candidate = copy.deepcopy(plan)
            candidate["native_report"] = cyclic
            with self.assertRaises(ValueError) as raised:
                materialize(candidate)
            self.assertNotIsInstance(raised.exception, (TypeError, RecursionError))

    def test_cached_plan_metadata_binding_rejects_wrong_scope_source_and_pin(self):
        parsed = ledger_module._parse_report_json(self.demo_raw, "TEST-WAVE28-CACHED-METADATA")
        pin = {
            "path": "demo.json", "bytes": len(self.demo_raw),
            "sha256": hashlib.sha256(self.demo_raw).hexdigest(),
        }
        scope = self.demo_report["scope_id"]
        source_id = "TEST-WAVE28-CACHED-METADATA"
        plan = ledger_module._adapt_genomic_instability_oncogenic_empirical(
            source_id, parsed, pin, scope, _preflight_only=True,
        )

        def materialize(candidate=None, document=parsed, current_scope=scope, current_pin=pin, current_source=source_id):
            return ledger_module._adapt_genomic_instability_oncogenic_empirical(
                current_source, document, current_pin, current_scope,
                _cached_plan=plan if candidate is None else candidate,
            )

        valid = materialize(copy.deepcopy(plan))
        self.assertEqual(valid["schema_id"], ledger_module.GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA)
        with self.assertRaisesRegex(ValueError, "scope_id"):
            materialize(current_scope="WRONG-CURRENT-SCOPE")
        with self.assertRaisesRegex(ValueError, "scope_id"):
            materialize(candidate=copy.deepcopy(plan), current_scope="WRONG-CURRENT-SCOPE")
        wrong_scope_plan = copy.deepcopy(plan)
        wrong_scope_plan["scope_id"] = "WRONG-PLAN-SCOPE"
        with self.assertRaisesRegex(ValueError, "scope_id"):
            materialize(candidate=wrong_scope_plan)
        wrong_scope_document = copy.deepcopy(parsed)
        wrong_scope_document["scope_id"] = "WRONG-DOCUMENT-SCOPE"
        with self.assertRaisesRegex(ValueError, "scope_id"):
            materialize(document=wrong_scope_document)
        with self.assertRaisesRegex(ValueError, "source_id"):
            materialize(current_source="WRONG-CURRENT-SOURCE")
        wrong_source_plan = copy.deepcopy(plan)
        wrong_source_plan["source_id"] = "WRONG-PLAN-SOURCE"
        with self.assertRaisesRegex(ValueError, "source_id"):
            materialize(candidate=wrong_source_plan)
        for label, bad_pin in (
            ("zero_sha", {**pin, "sha256": "0" * 64}),
            ("fabricated_sha", {**pin, "sha256": "f" * 64}),
            ("wrong_bytes", {**pin, "bytes": pin["bytes"] + 1}),
            ("wrong_path", {**pin, "path": "other-demo.json"}),
            ("missing_path_vs_matching", {"bytes": pin["bytes"], "sha256": pin["sha256"]}),
            ("bad_path_type", {**pin, "path": 7}),
            ("bad_sha_type", {**pin, "sha256": 7}),
            ("bad_bytes_type", {**pin, "bytes": True}),
            ("missing_bytes", {"path": pin["path"], "sha256": pin["sha256"]}),
        ):
            with self.subTest(bad_pin=label), mock.patch.object(
                ledger_module, "_empirical_domain", side_effect=AssertionError("emitted with bad pin"),
            ):
                with self.assertRaisesRegex(ValueError, "pin"):
                    materialize(current_pin=bad_pin)
        with mock.patch.object(
            ledger_module, "_empirical_domain", side_effect=AssertionError("emitted with bad metadata"),
        ):
            for mutate in (
                lambda candidate: candidate.pop("scope_id"),
                lambda candidate: candidate.update(scope_id=None),
                lambda candidate: candidate.pop("source_id"),
                lambda candidate: candidate.update(source_id=7),
                lambda candidate: candidate.pop("pin"),
                lambda candidate: candidate.update(pin=[]),
                lambda candidate: candidate["pin"].update(bytes=-1),
            ):
                candidate = copy.deepcopy(plan)
                mutate(candidate)
                with self.assertRaises(ValueError):
                    materialize(candidate=candidate)
        with self.assertRaisesRegex(ValueError, "scope_id"):
            ledger_module._adapt_genomic_instability_oncogenic_empirical(
                source_id, parsed, pin, "WRONG-CURRENT-SCOPE", _preflight_only=True,
            )

    def test_cache_digest_call_counts_and_streaming_digest_parity(self):
        _animal_report, animal_raw, animal_composed, _document = self.complete["animal"]
        parsed = ledger_module._parse_report_json(animal_raw, "TEST-WAVE28-DIGEST-COUNTS")
        pin = {"path": "animal.json", "bytes": len(animal_raw), "sha256": hashlib.sha256(animal_raw).hexdigest()}
        scope = animal_composed["sources"][0]["scope_id"]
        original_digest = ledger_module._genomic_identifier_cache_digest
        with mock.patch.object(
            ledger_module, "_genomic_identifier_cache_digest", wraps=original_digest,
        ) as digest_spy:
            accounting = ledger_module._adapt_genomic_instability_oncogenic_empirical(
                "TEST-WAVE28-DIGEST-COUNTS", parsed, pin, scope,
                _preflight_only=True, _accounting_only=True,
            )
            self.assertEqual(digest_spy.call_count, 0)
            full_plan = ledger_module._adapt_genomic_instability_oncogenic_empirical(
                "TEST-WAVE28-DIGEST-COUNTS", parsed, pin, scope,
                _preflight_only=True, _cached_plan=accounting,
            )
            self.assertEqual(digest_spy.call_count, 0)
            materialized = ledger_module._adapt_genomic_instability_oncogenic_empirical(
                "TEST-WAVE28-DIGEST-COUNTS", parsed, pin, scope, _cached_plan=full_plan,
            )
            self.assertEqual(digest_spy.call_count, 2)
        self.assertEqual(materialized["schema_id"], ledger_module.GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL_SCHEMA)
        cache = full_plan["identifier_cache"]
        normalized = {
            key: cache[key] for key in ledger_module._GENOMIC_IDENTIFIER_CACHE_REQUIRED_KEYS
        }
        if normalized["unallocated_inventory"] is None:
            normalized["unallocated_inventory"] = ()
        previous_digest = hashlib.sha256(ledger_module._canonical_genomic_json({
            "source_sha256": pin["sha256"],
            "identifier_cache": normalized,
        })).hexdigest()
        self.assertEqual(ledger_module._genomic_identifier_cache_digest(cache, pin["sha256"]), previous_digest)
        empty_cache = {
            "component_identifiers": {}, "unit_base_identifiers": {},
            "unit_terminal_identifiers": {}, "arm_analyzed_units": {},
            "unallocated_inventory": None,
        }
        previous_empty = hashlib.sha256(ledger_module._canonical_genomic_json({
            "source_sha256": pin["sha256"],
            "identifier_cache": {**empty_cache, "unallocated_inventory": ()},
        })).hexdigest()
        self.assertEqual(
            ledger_module._genomic_identifier_cache_digest(empty_cache, pin["sha256"]),
            previous_empty,
        )

    def test_cached_identifier_cache_requires_mutable_mapping_containers(self):
        parsed = ledger_module._parse_report_json(self.demo_raw, "TEST-WAVE28-READONLY-CACHE")
        pin = {"path": "demo.json", "bytes": len(self.demo_raw), "sha256": hashlib.sha256(self.demo_raw).hexdigest()}
        scope = self.demo_report["scope_id"]
        plan = ledger_module._adapt_genomic_instability_oncogenic_empirical(
            "TEST-WAVE28-READONLY-CACHE", parsed, pin, scope, _preflight_only=True,
        )
        with mock.patch.object(
            ledger_module, "_empirical_domain", side_effect=AssertionError("domain emitted before cache validation"),
        ):
            read_only_top = copy.deepcopy(plan)
            read_only_top["identifier_cache"] = MappingProxyType(dict(read_only_top["identifier_cache"]))
            with self.assertRaisesRegex(ValueError, "mutable"):
                ledger_module._adapt_genomic_instability_oncogenic_empirical(
                    "TEST-WAVE28-READONLY-CACHE", parsed, pin, scope, _cached_plan=read_only_top,
                )
            read_only_inner = copy.deepcopy(plan)
            read_only_inner["identifier_cache"]["component_identifiers"] = MappingProxyType({})
            with self.assertRaisesRegex(ValueError, "mutable"):
                ledger_module._adapt_genomic_instability_oncogenic_empirical(
                    "TEST-WAVE28-READONLY-CACHE", parsed, pin, scope, _cached_plan=read_only_inner,
                )

    def test_valid_empty_plan_and_empty_identifier_cache_still_materialize(self):
        parsed = ledger_module._parse_report_json(self.demo_raw, "TEST-WAVE28-EMPTY-PLAN")
        pin = {"path": "demo.json", "bytes": len(self.demo_raw), "sha256": hashlib.sha256(self.demo_raw).hexdigest()}
        scope = self.demo_report["scope_id"]
        plan = ledger_module._adapt_genomic_instability_oncogenic_empirical(
            "TEST-WAVE28-EMPTY-PLAN", parsed, pin, scope, _preflight_only=True,
        )
        self.assertEqual(
            {domain: len(domain_plan["occurrences"]) for domain, domain_plan in plan["domains"].items()},
            {domain: 0 for domain in DOMAINS},
        )
        plain = ledger_module._adapt_genomic_instability_oncogenic_empirical(
            "TEST-WAVE28-EMPTY-PLAN", parsed, pin, scope,
        )
        via_empty_plan = ledger_module._adapt_genomic_instability_oncogenic_empirical(
            "TEST-WAVE28-EMPTY-PLAN", parsed, pin, scope, _cached_plan=plan,
        )
        self.assertEqual(
            ledger_module._canonical_genomic_json(via_empty_plan),
            ledger_module._canonical_genomic_json(plain),
        )
        empty_cache_plan = copy.deepcopy(plan)
        empty_cache_plan["identifier_cache"] = {
            "component_identifiers": {},
            "unit_base_identifiers": {},
            "unit_terminal_identifiers": {},
            "unallocated_inventory": None,
            "arm_analyzed_units": {},
        }
        via_empty_cache = ledger_module._adapt_genomic_instability_oncogenic_empirical(
            "TEST-WAVE28-EMPTY-PLAN", parsed, pin, scope, _cached_plan=empty_cache_plan,
        )
        self.assertEqual(
            ledger_module._canonical_genomic_json(via_empty_cache),
            ledger_module._canonical_genomic_json(plain),
        )
        self.assertEqual(len(via_empty_cache["native_domains"]), 6)

    def test_m2_2_cross_source_synthetic_and_same_source_failed_not_suppressed(self):
        doc_a = NATIVE["measured_animal_document"]()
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
            req = {
                "schema_id": ledger_module.INPUT_SCHEMA_ID,
                "ledger_id": "TEST-WAVE28-M22",
                "reports": [
                    {"source_id": "SRC-A", "path": "a.json", "bytes": len(raw_a), "sha256": hashlib.sha256(raw_a).hexdigest(), "scope_id": scope_a},
                    {"source_id": "SRC-B", "path": "b.json", "bytes": len(raw_b), "sha256": hashlib.sha256(raw_b).hexdigest(), "scope_id": scope_a},
                ],
                "claims": [{
                    "claim_id": "TEST-WAVE28-M22-CLAIM",
                    "claim_kind": "research_evidence_completeness",
                    "scope_id": scope_a,
                    "requirements": [{"domain": empirical.D1, "observation_ids": [obs_id]}],
                }],
            }
            req_path = root / "req.json"
            req_path.write_text(json.dumps(req))
            with (
                mock.patch.object(ledger_module, "MAX_GENOMIC_ADAPTER_SERIALIZED_BYTES", 100_000_000),
                mock.patch.object(ledger_module, "MAX_GENOMIC_OUTPUT_BYTES", 100_000_000),
                mock.patch.object(ledger_module, "MAX_OUTPUT_BYTES", 100_000_000),
            ):
                composed = ledger_module.compose_safety_evidence_ledger(req_path)
            cov = composed["coverage"][0]
            self.assertNotEqual(cov["status"], "satisfied_measured_complete")
            self.assertIn("unresolved_evidence_status_conflict", cov["blocking_codes"])

            # Same-source non-measured (unevaluable) observation is not suppressed by eligible_over_context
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
            failed_composed = compose_single(
                raw_f, scope_a, [{"domain": empirical.D1, "observation_ids": [obs_id]}],
                source_id="SRC-FAIL",
            )
            self.assertEqual(failed_composed["coverage"][0]["status"], "blocked_unevaluable")

    def test_h8_2_end_to_end_caps_through_compose_and_non_ascii_ascii_cli(self):
        doc = NATIVE["measured_animal_document"]()
        scope_id = doc["scope_id"]
        _rep, raw = native_report(doc)
        obs_ids = [item["observation_id"] for item in doc["observations"][:3]]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "report.json").write_bytes(raw)
            req_path = root / "request.json"
            req_path.write_text(json.dumps(request_for(
                "TEST-WAVE28-E2E-CAP", "report.json", raw, scope_id,
                [{"domain": empirical.D1, "observation_ids": obs_ids}],
            )))
            for const_name, value, expected_msg in (
                ("MAX_GENOMIC_JSON_NODES", 5, "raw JSON nodes exceed"),
                ("MAX_GENOMIC_RAW_REGISTRY_ITEMS", 1, "raw registry items exceed"),
                ("MAX_GENOMIC_ADAPTER_STATUS_RECORDS", 1, "adapter preflight_status_records exceeds"),
                ("MAX_GENOMIC_ADAPTER_SERIALIZED_BYTES", 100, "adapter serialized lower bound exceeds"),
                ("MAX_GENOMIC_SELECTOR_OCCURRENCES", 1, "selector occurrence work exceeds"),
                ("MAX_GENOMIC_OUTPUT_BYTES", 100, "projected serialized output exceeds 100 bytes"),
            ):
                with self.subTest(cap=const_name), mock.patch.object(ledger_module, const_name, value):
                    with self.assertRaisesRegex(ValueError, expected_msg):
                        ledger_module.compose_safety_evidence_ledger(req_path)

            # Non-ASCII UTF-8 input in PYTHONIOENCODING=ascii CLI run
            nonascii_doc = copy.deepcopy(doc)
            nonascii_doc["provenance"]["source_description"] = "SYNTHETIC TEST-ONLY Δ漢字🙂 provenance"
            _na_rep, nonascii_raw = native_report(nonascii_doc)
            (root / "nonascii.json").write_bytes(nonascii_raw)
            na_req = root / "na_request.json"
            na_req.write_text(json.dumps(request_for(
                "TEST-WAVE28-NONASCII", "nonascii.json", nonascii_raw, scope_id,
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


if __name__ == "__main__":
    unittest.main()
