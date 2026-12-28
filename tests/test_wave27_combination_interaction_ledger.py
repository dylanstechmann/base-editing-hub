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
from decimal import Decimal
from pathlib import Path
from unittest import mock

from baseevidence import combination_interaction_empirical as empirical
from baseevidence import cross_model_safety_ledger as ledger_module
from baseevidence.cli import main
from baseevidence.ledger import composer as ledger_composer

REPO_ROOT = Path(__file__).resolve().parents[1]
TEST_DIR = Path(__file__).resolve().parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
EXAMPLE_DIR = REPO_ROOT / "examples" / "cross_model_safety_ledger"
DEMO_INPUT = REPO_ROOT / "examples" / "combination_interaction_empirical_demo.json"
NEW_ARTIFACT = EXAMPLE_DIR / "combination_interaction_empirical.json"
NEW_REQUEST = REPO_ROOT / "examples" / "combination_interaction_empirical_ledger_demo.json"
SCOPE = "TEST-ONLY-wave27-combination-interaction-declared-unverified-scope"
DOMAINS = tuple(ledger_module.COMBINATION_INTERACTION_EMPIRICAL_DOMAINS.values())
SELECTORS = tuple(ledger_module.COMBINATION_SELECTOR_KINDS)

_NATIVE_MOD = sys.modules.get("test_combination_interaction_empirical") or importlib.import_module(
    "tests.test_combination_interaction_empirical"
)
NATIVE = vars(_NATIVE_MOD)
measured_document = _NATIVE_MOD.measured_document
mixed_persistent_rechallenge_document = _NATIVE_MOD.mixed_persistent_rechallenge_document


def recursive_reorder(value):
    if isinstance(value, dict):
        return {key: recursive_reorder(child) for key, child in reversed(list(value.items()))}
    if isinstance(value, list):
        return [recursive_reorder(child) for child in reversed(value)]
    return value


def native_report(document):
    report = empirical.assess_combination_interaction_empirical_input(document)
    return report, empirical.encode_combination_interaction_empirical(report)


def request_for(source_id, path, raw, scope_id, requirements, claim_kind="research_evidence_completeness", ledger_id="TEST-WAVE27-LEDGER"):
    return {
        "schema_id": ledger_module.INPUT_SCHEMA_ID,
        "ledger_id": ledger_id,
        "reports": [{
            "source_id": source_id, "path": path, "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest(), "scope_id": scope_id,
        }],
        "claims": [{
            "claim_id": "TEST-WAVE27-CLAIM", "claim_kind": claim_kind,
            "scope_id": scope_id, "requirements": requirements,
        }],
    }


def canonical_requirement(domain, **selectors):
    result = {
        "domain": domain, "scope_id": SCOPE,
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
            "claim_id": "TEST-WAVE27-CLAIM", "claim_kind": "research_evidence_completeness",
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
    )
    return coverage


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


def compose_single(raw, scope_id, requirements, *, source_id="TEST-WAVE27-SOURCE", claim_kind="research_evidence_completeness", encode=False, with_biological=False):
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        (root / "report.json").write_bytes(raw)
        request = request_for(source_id, "report.json", raw, scope_id, requirements, claim_kind=claim_kind)
        if with_biological:
            request["claims"].append({
                "claim_id": "TEST-WAVE27-BIOLOGICAL-CLAIM", "claim_kind": "biological_or_clinical",
                "scope_id": scope_id, "requirements": copy.deepcopy(requirements),
            })
        request_path = root / "request.json"
        request_path.write_text(json.dumps(request))
        report = ledger_module.compose_safety_evidence_ledger(request_path)
        if encode:
            return report, ledger_module.encode_safety_evidence_ledger(report)
        return report


def compose_documents(documents, requirements, *, source_ids=None, encode=False):
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        reports = []
        for index, (raw, scope_id) in enumerate(documents):
            name = f"report-{index}.json"
            (root / name).write_bytes(raw)
            source_id = source_ids[index] if source_ids is not None else f"TEST-WAVE27-SOURCE-{index}"
            reports.append({
                "source_id": source_id, "path": name, "bytes": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest(), "scope_id": scope_id,
            })
        request = {
            "schema_id": ledger_module.INPUT_SCHEMA_ID, "ledger_id": "TEST-WAVE27-LEDGER",
            "reports": reports,
            "claims": [{
                "claim_id": "TEST-WAVE27-CLAIM", "claim_kind": "research_evidence_completeness",
                "scope_id": documents[0][1], "requirements": requirements,
            }],
        }
        request_path = root / "request.json"
        request_path.write_text(json.dumps(request))
        report = ledger_module.compose_safety_evidence_ledger(request_path)
        if encode:
            return report, ledger_module.encode_safety_evidence_ledger(report)
        return report


def occurrence_requirement(occurrence):
    return canonical_requirement(
        occurrence["native_occurrence_context"]["scope"].get("domain", DOMAINS[0]),
        **occurrence["native_identifier_ids"],
    )


class Wave27CombinationInteractionLedgerChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.demo_input = json.loads(DEMO_INPUT.read_text())
        cls.demo_report, cls.demo_raw = native_report(cls.demo_input)
        cls.documents = {
            "animal": measured_document("animal"),
            "human_observational": measured_document("human", "human_observational"),
            "human_interventional": measured_document("human", "human_interventional"),
        }
        cls.reports = {}
        cls.raws = {}
        for label, document in cls.documents.items():
            document["scope_id"] = SCOPE
            report, raw = native_report(document)
            cls.reports[label], cls.raws[label] = report, raw
        cls.animal_ledger_report, cls.animal_ledger_bytes = compose_single(
            cls.raws["animal"], SCOPE, [{"domain": domain} for domain in DOMAINS],
            source_id="TEST-WAVE27-COMPLETE-ANIMAL", encode=True, with_biological=True,
        )

    def domain_record(self, report, domain):
        return next(item for item in report["sources"][0]["native_domains"] if item["domain"] == domain)

    def eligible_occurrence(self, domain, *, component_set=None, component=None):
        for item in self.domain_record(self.animal_ledger_report, domain)["native_identifier_statuses"]:
            if not item.get("coverage_eligible") or "native_identifier_ids" not in item:
                continue
            scope = item["native_occurrence_context"]["scope"]
            if component_set is not None and scope["component_set_id"] != component_set:
                continue
            if component is not None and item["native_identifier_ids"].get("component_ids") != [component]:
                continue
            return item
        self.fail("no eligible native occurrence matched the requested test context")

    def test_domain_contract_and_committed_demo_pins(self):
        expected_keys = [
            "component_resolved_design_allocation_and_exposure_attribution",
            "component_specific_pharmacology_and_overlap_exposure",
            "genomic_instability_clonal_expansion_and_neoplasia",
            "multi_system_adverse_outcomes_and_functional_harm",
            "post_cessation_resolution_rechallenge_and_late_onset_surveillance",
        ]
        self.assertEqual(list(ledger_module.COMBINATION_INTERACTION_EMPIRICAL_DOMAINS), expected_keys)
        self.assertEqual(tuple(ledger_module.COMBINATION_INTERACTION_EMPIRICAL_DOMAINS.values()), tuple(empirical.EMPIRICAL_DOMAINS))
        self.assertEqual(empirical.DOMAIN_LEDGER_KEYS, {
            domain: key for key, domain in ledger_module.COMBINATION_INTERACTION_EMPIRICAL_DOMAINS.items()
        })
        for selector in ("component_ids", "component_set_ids", "arm_ids", "unit_ids", "exposure_interval_ids", "terminal_disposition_mirror_ids"):
            self.assertIn(selector, SELECTORS)
        demo_input_raw = DEMO_INPUT.read_bytes()
        self.assertEqual(len(demo_input_raw), 10697)
        self.assertEqual(hashlib.sha256(demo_input_raw).hexdigest(), "af2aeb57c78d624a1522663dff53fa39f6993f24825d541d693d79bb6db36b91")
        self.assertEqual(self.demo_raw, NEW_ARTIFACT.read_bytes())
        self.assertEqual(len(self.demo_raw), 39365)
        self.assertEqual(hashlib.sha256(self.demo_raw).hexdigest(), "caa28a358b7e4b206e17125b4da3741efa9af2aa46c241bbfb7359ea4a5eea0b")
        request_raw = NEW_REQUEST.read_bytes()
        self.assertEqual(len(request_raw), 2503)
        self.assertEqual(hashlib.sha256(request_raw).hexdigest(), "7c9b1d067f0dd81d1ff34f15c624d684ef8aa616148a07461542098967ee362e")
        request_document = json.loads(request_raw)
        self.assertEqual(request_document["reports"][0]["path"], "cross_model_safety_ledger/combination_interaction_empirical.json")
        self.assertEqual(request_document["reports"][0]["bytes"], len(self.demo_raw))
        self.assertEqual(request_document["reports"][0]["sha256"], "caa28a358b7e4b206e17125b4da3741efa9af2aa46c241bbfb7359ea4a5eea0b")
        self.assertEqual(request_document["reports"][0]["scope_id"], "SYNTHETIC-TEST-ONLY-empty-combination-interaction-scope")
        for claim in request_document["claims"]:
            self.assertEqual([item["domain"] for item in claim["requirements"]], list(empirical.EMPIRICAL_DOMAINS))
            self.assertTrue(all(item.keys() == {"domain"} for item in claim["requirements"]))
        code, composed, stderr = invoke_cli(["compose-safety-evidence-ledger", "--request", str(NEW_REQUEST)])
        self.assertEqual(code, 0, stderr)
        self.assertEqual(len(composed), 200612)
        self.assertEqual(hashlib.sha256(composed).hexdigest(), "ded62d6daa7eb7f948f18fda1b4341d80a22412832a077ed413be5ade06ab879")
        self.assertTrue(composed.endswith(b"\n"))
        report = json.loads(composed, parse_float=Decimal)
        self.assertTrue(all(item["status"] == "blocked_missing" for item in report["coverage"]))
        claims = {claim["claim_kind"]: claim for claim in report["claims"]}
        self.assertEqual(claims["research_evidence_completeness"]["status"], "blocked_missing")
        self.assertEqual(claims["biological_or_clinical"]["status"], "blocked_biological_or_clinical_nonclaim")
        self.assertFalse(report["composition"]["public_assessment_entrypoints_invoked"])
        self.assertFalse(report["composition"]["safety_or_readiness_score_computed"])
        self.assertTrue(report["sources"][0]["native_research_completeness"]["no_interaction_or_safety_score"])
        self.assertEqual(report["sources"][0]["native_research_completeness"]["maximum_positive_claim"], "none")
        self.assertTrue(all(value is False for value in report["sources"][0]["native_claim_flags"].values()))
        self.assertIn("no_interaction_or_synergy_estimate", report["readiness"]["nonclaim_codes"])

    def test_complete_animal_human_coverage_and_projection(self):
        for label in ("animal", "human_observational", "human_interventional"):
            with self.subTest(native=label):
                native = self.reports[label]
                self.assertEqual(native["research_completeness"]["maximum_positive_claim"], "eligible_for_scoped_human_review")
                self.assertTrue(all(native["evidence_gates"][domain]["gate_passed_for_research_evidence"] for domain in DOMAINS))
                self.assertEqual(native["research_completeness"]["evidence_status"], "measured_complete_for_research_evidence")
                self.assertTrue(all(native["evidence_gates"][domain]["evidence_status"] == "measured_complete_for_research_evidence" for domain in DOMAINS))
                self.assertTrue(all(not native["evidence_gates"][domain]["blocking_codes"] for domain in DOMAINS))
                self.assertTrue(all(value is False for value in native["claim_flags"].values()))
        report, encoded = self.animal_ledger_report, self.animal_ledger_bytes
        research_claim = next(item for item in report["claims"] if item["claim_kind"] == "research_evidence_completeness")
        self.assertEqual(research_claim["status"], "eligible_for_scoped_human_review")
        self.assertTrue(research_claim["claim_supported"])
        self.assertEqual({item["claim_kind"]: item for item in report["claims"]}["biological_or_clinical"]["status"], "blocked_biological_or_clinical_nonclaim")
        self.assertTrue(all(item["status"] == "satisfied_measured_complete" for item in report["coverage"]))
        source = report["sources"][0]
        self.assertTrue(all(item["native_gate"]["gate_passed"] for item in source["native_domains"]))
        self.assertTrue(all(item["evidence_status"] == "measured_complete_for_research_evidence" for item in source["native_domains"]))
        self.assertTrue(all(not item["native_gate_snapshot"]["blocking_codes"] for item in source["native_domains"]))
        self.assertEqual(source["native_research_completeness"]["evidence_status"], "measured_complete_for_research_evidence")
        self.assertEqual(source["native_research_completeness"]["maximum_positive_claim"], "eligible_for_scoped_human_review")
        self.assertTrue(all(value is False for value in source["native_claim_flags"].values()))
        self.assertEqual(report["resource_usage"]["combination_projected_serialized_output_bytes"]["used"], len(encoded))
        self.assertEqual(
            report["resource_usage"]["combination_projected_coverage_bytes"]["used"],
            ledger_module._strict_json_serialized_size(report["coverage"], 1, ledger_module._canonical_combination_number),
        )
        self.assertGreaterEqual(source["combination_adapter_resource_usage"]["serialized_lower_bound_bytes"]["used"], len(encoded))
        for label in ("human_observational", "human_interventional"):
            with self.subTest(composed=label):
                human = compose_single(self.raws[label], SCOPE, [{"domain": domain} for domain in DOMAINS], source_id=f"TEST-WAVE27-{label}")
                self.assertEqual(human["claims"][0]["status"], "eligible_for_scoped_human_review")
                self.assertTrue(all(item["status"] == "satisfied_measured_complete" for item in human["coverage"]))
                self.assertEqual(human["sources"][0]["design_class"], label)

    def test_every_domain_positive_unknown_duplicate_and_wrong_domain(self):
        for domain in DOMAINS:
            with self.subTest(domain=domain):
                positive = compose_single(self.raws["animal"], SCOPE, [{"domain": domain}], source_id=f"TEST-WAVE27-POSITIVE-{domain}")
                self.assertEqual(positive["coverage"][0]["status"], "satisfied_measured_complete")
                unknown = canonical_requirement(domain, component_set_ids=["TEST-MISSING-COMPONENT-SET"])
                coverage = coverage_for([self.animal_ledger_report["sources"][0]], unknown)
                self.assertEqual(coverage["status"], "blocked_missing")
                self.assertEqual(coverage["missing_component_set_ids"], ["TEST-MISSING-COMPONENT-SET"])
        duplicate, duplicate_bytes = compose_documents(
            [(self.demo_raw, self.demo_report["scope_id"]), (self.demo_raw, self.demo_report["scope_id"])],
            [{"domain": empirical.D1}], source_ids=["TEST-WAVE27-DUPLICATE-A", "TEST-WAVE27-DUPLICATE-B"], encode=True,
        )
        self.assertEqual(duplicate["coverage"][0]["status"], "blocked_ambiguous")
        self.assertEqual(duplicate["resource_usage"]["combination_projected_serialized_output_bytes"]["used"], len(duplicate_bytes))
        selected_observation_id = self.documents["animal"]["observations"][0]["observation_id"]
        selected_duplicate = compose_documents(
            [(self.raws["animal"], SCOPE), (self.raws["animal"], SCOPE)],
            [{"domain": empirical.D1, "observation_ids": [selected_observation_id]}],
            source_ids=["TEST-WAVE27-SELECTED-DUP-A", "TEST-WAVE27-SELECTED-DUP-B"],
        )
        self.assertEqual(selected_duplicate["coverage"][0]["status"], "blocked_ambiguous")
        conflicting_document = copy.deepcopy(self.documents["animal"])
        target = conflicting_document["observations"][0]
        target.update(status="unknown", status_reason="TEST-ONLY conflicting unknown", detection_status="not_applicable", native_value=None, native_text=None, lod=None, loq=None)
        _conflicting_report, conflicting_raw = native_report(conflicting_document)
        conflicting = compose_documents(
            [(self.raws["animal"], SCOPE), (conflicting_raw, SCOPE)], [{"domain": empirical.D1, "observation_ids": [selected_observation_id]}],
            source_ids=["TEST-WAVE27-CONFLICT-A", "TEST-WAVE27-CONFLICT-B"],
        )
        self.assertEqual(conflicting["coverage"][0]["status"], "blocked_unevaluable")
        self.assertIn("unresolved_evidence_status_conflict", conflicting["coverage"][0]["blocking_codes"])
        self.assertEqual(conflicting["conflicts"][0]["kind"], "unresolved_evidence_status_conflict")
        mismatch = canonical_requirement(empirical.D1, component_set_ids=["AB"])
        mismatch["scope_id"] = "TEST-WAVE27-OTHER-SCOPE"
        coverage = coverage_for([self.animal_ledger_report["sources"][0]], mismatch)
        self.assertEqual(coverage["status"], "blocked_scope_mismatch")
        self.assertEqual(coverage["blocking_codes"], ["scope_mismatch"])
        self.assertEqual(coverage["missing_component_set_ids"], [])
        request = request_for("TEST-WAVE27-WRONG", "report.json", self.demo_raw, SCOPE, [{"domain": empirical.D1, "component_set_ids": ["AB"]}])
        request["claims"][0]["requirements"] = [{
            "domain": ledger_module.REGENERATIVE_REPAIR_EMPIRICAL_DOMAINS["macroscopic_wound_closure_and_epithelial_coverage"],
            "component_set_ids": ["AB"],
        }]
        with self.assertRaisesRegex(
            ValueError,
            r"claims\[0\]\.requirements\[0\]\.component_set_ids is not supported for domain .*supported only for combination-interaction",
        ):
            ledger_module._canonical_request(request)

    def test_whole_occurrence_anti_stitching_and_pointer_overrides(self):
        occurrence = self.eligible_occurrence(
            empirical.D2, component_set="AB", component=self.documents["animal"]["regimen"]["components"]["A"]["component_id"],
        )
        requirement = canonical_requirement(empirical.D2, **occurrence["native_identifier_ids"])
        source = self.animal_ledger_report["sources"][0]
        self.assertTrue(occurrence.get("native_identifier_pointer_overrides"))
        self.assertEqual(coverage_for([source], requirement)["status"], "satisfied_measured_complete")
        alternatives = {
            "component_set_ids": "A",
            "arm_ids": next(value for value in self.domain_record(self.animal_ledger_report, empirical.D2)["identifier_inventory"]["arm_ids"] if value != occurrence["native_identifier_ids"]["arm_ids"][0]),
            "unit_ids": next(value for value in self.domain_record(self.animal_ledger_report, empirical.D2)["identifier_inventory"]["unit_ids"] if value != occurrence["native_identifier_ids"]["unit_ids"][0]),
            "timepoint_ids": "999999",
            "assay_ids": next(value for value in self.domain_record(self.animal_ledger_report, empirical.D2)["identifier_inventory"]["assay_ids"] if value != occurrence["native_identifier_ids"]["assay_ids"][0]),
            "qc_ids": next(value for value in self.domain_record(self.animal_ledger_report, empirical.D2)["identifier_inventory"]["qc_ids"] if value != occurrence["native_identifier_ids"]["qc_ids"][0]),
        }
        for kind, alternative in alternatives.items():
            with self.subTest(anti_stitch=kind):
                changed = copy.deepcopy(requirement)
                changed[kind] = [alternative]
                coverage = coverage_for([source], changed)
                self.assertEqual(coverage["status"], "blocked_missing")
                expected_codes = ["combination_interaction_joint_occurrence_gap"] if kind != "timepoint_ids" else ["combination_interaction_joint_occurrence_gap", "requested_identifier_gap"]
                self.assertEqual(coverage["blocking_codes"], expected_codes)
                if kind == "timepoint_ids":
                    self.assertEqual(coverage["missing_timepoint_ids"], ["999999"])
                self.assertEqual(coverage["gap_ids"], [] if kind != "timepoint_ids" else ["timepoint_id:999999"])
                self.assertEqual(coverage["joint_occurrence_gap_ids"], expected_joint_ids(changed))
        d5 = self.domain_record(self.animal_ledger_report, empirical.D5)
        observation = next(item for item in d5["native_identifier_statuses"] if item.get("coverage_eligible") and item["native_identifier_ids"].get("observation_ids"))
        mirror_id = d5["identifier_inventory"]["terminal_disposition_mirror_ids"][0]
        mirror_requirement = canonical_requirement(
            empirical.D5,
            observation_ids=observation["native_identifier_ids"]["observation_ids"],
            terminal_disposition_mirror_ids=[mirror_id],
        )
        coverage = coverage_for([source], mirror_requirement)
        self.assertEqual(coverage["status"], "blocked_missing")
        self.assertEqual(coverage["blocking_codes"], ["combination_interaction_joint_occurrence_gap"])
        self.assertEqual(coverage["gap_ids"], [])
        self.assertEqual(coverage["joint_occurrence_gap_ids"], expected_joint_ids(mirror_requirement))

    def test_exact_component_set_and_control_semantics(self):
        component_a = self.documents["animal"]["regimen"]["components"]["A"]["component_id"]
        component_b = self.documents["animal"]["regimen"]["components"]["B"]["component_id"]
        source = self.animal_ledger_report["sources"][0]
        for group, component in (("A", component_a), ("B", component_b)):
            with self.subTest(single=group):
                occurrence = self.eligible_occurrence(empirical.D2, component_set=group, component=component)
                requirement = canonical_requirement(empirical.D2, **occurrence["native_identifier_ids"])
                self.assertEqual(coverage_for([source], requirement)["status"], "satisfied_measured_complete")
        occurrence = self.eligible_occurrence(empirical.D2, component_set="AB", component=component_a)
        self.assertEqual(coverage_for([source], canonical_requirement(empirical.D2, **occurrence["native_identifier_ids"]))["status"], "satisfied_measured_complete")
        for group in ("A", "B", "AB"):
            with self.subTest(exact_set=group):
                requirement = canonical_requirement(empirical.D2, component_set_ids=[group])
                self.assertEqual(coverage_for([source], requirement)["status"], "satisfied_measured_complete")
        both = canonical_requirement(empirical.D2, component_ids=[component_a, component_b])
        coverage = coverage_for([source], both)
        self.assertEqual(coverage["status"], "blocked_missing")
        self.assertEqual(coverage["blocking_codes"], ["combination_interaction_joint_occurrence_gap"])
        self.assertEqual(coverage["gap_ids"], [])
        self.assertEqual(coverage["joint_occurrence_gap_ids"], expected_joint_ids(both))
        control_arm = next(arm["arm_id"] for arm in self.reports["animal"]["arms"] if arm["control_kind"] == "vehicle")
        control = canonical_requirement(empirical.D1, component_set_ids=["none"], control_kind_ids=["vehicle"], arm_ids=[control_arm])
        self.assertEqual(coverage_for([source], control)["status"], "satisfied_measured_complete")

    def test_persistent_context_only_and_d5_mirrors_not_promoted(self):
        document, observation_id = mixed_persistent_rechallenge_document()
        document["scope_id"] = SCOPE
        _report, raw = native_report(document)
        composed = compose_single(raw, SCOPE, [{"domain": empirical.D5}], source_id="TEST-WAVE27-PERSISTENT")
        native_d5 = self.domain_record(composed, empirical.D5)
        native_occurrence = next(item for item in native_d5["native_identifier_statuses"] if item["native_identifier_ids"].get("observation_ids") == [observation_id])
        self.assertTrue(native_occurrence["native_occurrence_context"]["scope"]["persistent_context_only"])
        coverage = coverage_for(composed["sources"], canonical_requirement(empirical.D5, observation_ids=[observation_id]))
        self.assertEqual(coverage["status"], "blocked_insufficient")
        self.assertEqual(coverage["blocking_codes"], [
            "combination_occurrence_not_measured", "combination_occurrence_not_selected",
            "combination_persistent_context_only_not_eligible", "native_persistent_context_only",
        ])
        self.assertEqual(coverage["gap_ids"], [])
        self.assertEqual(coverage["joint_occurrence_gap_ids"], [])
        statuses = coverage["native_identifier_statuses"]
        self.assertIn("combination_persistent_context_only_not_eligible", {code for item in statuses for code in item["coverage_ineligibility_codes"]})
        for kind in ("arm_ids", "requirement_ids", "assay_ids", "unit_ids"):
            with self.subTest(persistent_shared=kind):
                requirement = canonical_requirement(empirical.D5, **{kind: native_occurrence["native_identifier_ids"][kind]})
                self.assertEqual(coverage_for(composed["sources"], requirement)["status"], "satisfied_measured_complete")
        persistent_pair = canonical_requirement(
            empirical.D5,
            unit_ids=native_occurrence["native_identifier_ids"]["unit_ids"],
            requirement_ids=native_occurrence["native_identifier_ids"]["requirement_ids"],
        )
        persistent_coverage = coverage_for(composed["sources"], persistent_pair)
        self.assertEqual(persistent_coverage["blocking_codes"], ["combination_interaction_joint_occurrence_gap"])
        self.assertEqual(persistent_coverage["gap_ids"], [])
        self.assertEqual(persistent_coverage["joint_occurrence_gap_ids"], expected_joint_ids(persistent_pair))
        d5 = self.domain_record(self.animal_ledger_report, empirical.D5)
        mirror_id = d5["identifier_inventory"]["terminal_disposition_mirror_ids"][0]
        mirror = canonical_requirement(empirical.D5, terminal_disposition_mirror_ids=[mirror_id])
        coverage = coverage_for([self.animal_ledger_report["sources"][0]], mirror)
        self.assertEqual(coverage["status"], "blocked_insufficient")
        self.assertEqual(coverage["blocking_codes"], ["combination_mirror_context_only_not_eligible", "native_terminal_mirror_context_only"])
        self.assertEqual(coverage["gap_ids"], [])
        self.assertEqual(coverage["joint_occurrence_gap_ids"], [])

    def test_native_valid_none_rechallenge_is_blocked_not_a_crash(self):
        document = copy.deepcopy(self.documents["animal"])
        document["cessation_design"]["rechallenge"] = None
        document["scope_id"] = SCOPE
        report, raw = native_report(document)
        self.assertEqual(report["research_completeness"]["maximum_positive_claim"], "none")
        self.assertIn("rechallenge_not_declared", report["evidence_gates"][empirical.D5]["blocking_codes"])
        composed = compose_single(raw, SCOPE, [{"domain": empirical.D5}], source_id="TEST-WAVE27-NONE-RECHALLENGE")
        self.assertNotEqual(composed["coverage"][0]["status"], "satisfied_measured_complete")
        self.assertIn("rechallenge_not_declared", self.domain_record(composed, empirical.D5)["native_gate_snapshot"]["blocking_codes"])

    def test_missing_negative_zero_below_lod_and_adverse_states(self):
        observed_statuses = {
            item["status"]
            for domain in DOMAINS
            for item in self.domain_record(self.animal_ledger_report, domain)["native_identifier_statuses"]
        }
        self.assertIn("measured_observed_zero_declared", observed_statuses)
        self.assertIn("measured_negative_declared", observed_statuses)
        below_document = copy.deepcopy(self.documents["animal"])
        positive = next(item for item in below_document["observations"] if item["domain"] == empirical.D2 and item["detection_status"] == "positive")
        positive.update(detection_status="below_lod", native_value=None, native_text=None)
        below_report, below_raw = native_report(below_document)
        self.assertEqual(below_report["research_completeness"]["maximum_positive_claim"], "eligible_for_scoped_human_review")
        below = compose_single(below_raw, SCOPE, [{"domain": empirical.D2, "observation_ids": [positive["observation_id"]]}], source_id="TEST-WAVE27-BELOW-LOD")
        self.assertEqual(below["coverage"][0]["status"], "satisfied_measured_complete")
        self.assertEqual(below["coverage"][0]["native_identifier_statuses"][0]["status"], "measured_bound_declared")
        unknown_document = copy.deepcopy(self.documents["animal"])
        unknown = unknown_document["observations"][0]
        unknown.update(status="unknown", status_reason="TEST-ONLY unknown not zero", detection_status="not_applicable", native_value=None, native_text=None, lod=None, loq=None)
        _unknown_report, unknown_raw = native_report(unknown_document)
        unknown_result = compose_single(unknown_raw, SCOPE, [{"domain": empirical.D1, "observation_ids": [unknown["observation_id"]]}], source_id="TEST-WAVE27-UNKNOWN")
        self.assertEqual(unknown_result["coverage"][0]["status"], "blocked_unevaluable")
        self.assertEqual(unknown_result["coverage"][0]["blocking_codes"], [
            "combination_occurrence_not_measured", "combination_occurrence_not_selected", "native_identifier_status_not_measured",
        ])
        self.assertEqual(unknown_result["coverage"][0]["gap_ids"], [])
        adverse_document = copy.deepcopy(self.documents["animal"])
        for record in adverse_document["adverse_records"]:
            record.update(harm_outcome="worse_or_adverse", severity="severe", onset_time=Decimal(1), duration=Decimal(1), outcome_status="resolved", attribution="possible", event_unit_ids=[record["unit_id"]], seriousness="serious", expectedness="expected")
        adverse_report, adverse_raw = native_report(adverse_document)
        self.assertEqual(adverse_report["research_completeness"]["maximum_positive_claim"], "eligible_for_scoped_human_review")
        adverse_id = adverse_document["adverse_records"][0]["adverse_id"]
        adverse = compose_single(adverse_raw, SCOPE, [{"domain": empirical.D4, "adverse_ids": [adverse_id]}], source_id="TEST-WAVE27-ADVERSE")
        self.assertEqual(adverse["coverage"][0]["status"], "satisfied_measured_complete")
        self.assertEqual(adverse["coverage"][0]["native_identifier_statuses"][0]["status"], "measured_adverse_present_declared")

    def test_registry_backfill_qc_only_and_unselected_records_do_not_cover(self):
        qc_document = copy.deepcopy(self.documents["animal"])
        requirement = next(item for item in qc_document["requirements"] if item["domain"] == empirical.D1)
        requirement_id = requirement["requirement_id"]
        qc_document["observations"] = [item for item in qc_document["observations"] if item["requirement_id"] != requirement_id]
        qc_id = next(item["qc_id"] for item in qc_document["qc_records"] if item["requirement_id"] == requirement_id)
        _qc_report, qc_raw = native_report(qc_document)
        qc_requirement = canonical_requirement(empirical.D1, requirement_ids=[requirement_id], qc_ids=[qc_id], assay_ids=[requirement["assay_id"]])
        result = compose_single(qc_raw, SCOPE, [{"domain": empirical.D1, "requirement_ids": [requirement_id], "qc_ids": [qc_id], "assay_ids": [requirement["assay_id"]]}], source_id="TEST-WAVE27-QC-ONLY")
        coverage = result["coverage"][0]
        self.assertEqual(coverage["status"], "blocked_missing")
        self.assertEqual(coverage["blocking_codes"], [
            "combination_interaction_joint_occurrence_gap", "combination_qc_only_not_measurement",
            "combination_requirement_id_not_observed", "native_identifier_not_assessed",
        ])
        self.assertEqual(coverage["gap_ids"], [])
        self.assertEqual(coverage["joint_occurrence_gap_ids"], expected_joint_ids(qc_requirement))
        self.assertTrue(all(item.get("occurrence_origin") == "native_registry_backfill" for item in coverage["native_identifier_statuses"]))
        unselected_document = copy.deepcopy(self.documents["animal"])
        record = copy.deepcopy(next(item for item in unselected_document["adverse_records"] if item["category"] == "metabolic"))
        record.update(
            adverse_id="TEST-WAVE27-NATIVE-ELIGIBLE-UNSELECTED", occurrence_kind="additional_same_time",
            endpoint_role="unexpected_adverse_occurrence", harm_outcome="worse_or_adverse", severity="moderate",
            onset_time=Decimal(1), duration=Decimal("0.5"), outcome_status="resolved", attribution="possible",
            expectedness="unexpected", event_unit_ids=[record["unit_id"]],
            terminology={**record["terminology"], "smq_hit": True, "smq_confirmed_event": True},
            native_text="TEST-ONLY native-eligible retained occurrence; not scheduled coverage.",
        )
        unselected_document["adverse_records"].append(record)
        unselected_report, unselected_raw = native_report(unselected_document)
        self.assertEqual(unselected_report["research_completeness"]["maximum_positive_claim"], "eligible_for_scoped_human_review")
        result = compose_single(unselected_raw, SCOPE, [{"domain": empirical.D4}], source_id="TEST-WAVE27-NATIVE-ELIGIBLE-UNSELECTED")
        occurrence = next(item for item in self.domain_record(result, empirical.D4)["native_identifier_statuses"] if item["native_identifier_ids"].get("adverse_ids") == [record["adverse_id"]])
        self.assertFalse(occurrence["native_scheduled_coverage_eligible"])
        self.assertEqual(coverage_for(result["sources"], canonical_requirement(empirical.D4, adverse_ids=[record["adverse_id"]]))["status"], "satisfied_measured_complete")
        scheduled = coverage_for(result["sources"], canonical_requirement(empirical.D4, adverse_ids=[record["adverse_id"]], requirement_ids=[record["requirement_id"]]))
        self.assertEqual(scheduled["status"], "blocked_missing")
        self.assertEqual(scheduled["blocking_codes"], ["combination_interaction_joint_occurrence_gap"])
        expected_gap = sorted([f"adverse_id:{record['adverse_id']}", f"requirement_id:{record['requirement_id']}"])
        self.assertEqual(scheduled["gap_ids"], [])
        self.assertEqual(scheduled["joint_occurrence_gap_ids"], expected_gap)

    def test_native_validator_once_no_public_calls_and_forged_mirrors(self):
        parsed = ledger_module._parse_report_json(self.raws["animal"], "TEST-WAVE27-VALIDATOR")
        pin = {"path": "report.json", "bytes": len(self.raws["animal"]), "sha256": hashlib.sha256(self.raws["animal"]).hexdigest()}
        with mock.patch.object(empirical, "assess_combination_interaction_empirical_input", side_effect=AssertionError("public assessor invoked")), mock.patch.object(ledger_module, "_validate_combination_interaction_empirical_report", wraps=empirical._validate_emitted_report) as validator:
            adapted = ledger_module._adapt_combination_interaction_empirical("TEST-WAVE27-ONCE", parsed, pin, SCOPE)
            self.assertEqual(validator.call_count, 1)
            self.assertEqual(len(adapted["native_domains"]), 5)
            symbolic_size = ledger_module._combination_source_symbolic_size(
                "TEST-WAVE27-ONCE", parsed, pin, SCOPE, adapted["native_domains"],
                adapted["combination_adapter_resource_usage"], adapted["native_identifier_inventory"], 2,
            )
            self.assertEqual(symbolic_size, ledger_module._strict_json_serialized_size(adapted, 2, ledger_module._canonical_combination_number))
        for field, mutate in (
            ("resource_usage", lambda report: report["resource_usage"]["budget"].__setitem__("candidate_scopes", report["resource_usage"]["budget"]["candidate_scopes"] + 1)),
            ("terminal_mirror", lambda report: report["domain_summaries"][empirical.D5]["terminal_disposition_mirror_by_arm"][0]["terminal_disposition_counts"].__setitem__("unknown", 999)),
        ):
            forged = copy.deepcopy(parsed)
            mutate(forged)
            with self.subTest(forged=field), self.assertRaisesRegex(ValueError, "inconsistent|invalid|mirror|resource"):
                ledger_module._adapt_combination_interaction_empirical("TEST-WAVE27-FORGED", forged, pin, SCOPE, _preflight_only=True)
        forged = copy.deepcopy(parsed)
        forged["nonclaims"] = {}
        with mock.patch.object(ledger_module, "_validate_combination_interaction_empirical_report", side_effect=AssertionError("identity must fail first")):
            with self.assertRaisesRegex(ValueError, "identity/nonclaims"):
                ledger_module._adapt_combination_interaction_empirical("TEST-WAVE27-NONCLAIM", forged, pin, SCOPE, _preflight_only=True)
        for field, mutate, expected in (
            ("schema", lambda report: report.__setitem__("schema_id", ledger_module.COMBINATION_INTERACTION_EMPIRICAL_SCHEMA + "-forged"), "schema"),
            ("scope", lambda report: report.__setitem__("scope_id", "TEST-WAVE27-WRONG-SCOPE"), "scope_id"),
            ("claim", lambda report: report["claim_flags"].__setitem__(next(iter(report["claim_flags"])), True), "readiness"),
            ("readiness", lambda report: report["readiness"]["biological_effect_established"].__setitem__("claim_supported", True), "inconsistent"),
        ):
            forged = copy.deepcopy(parsed)
            mutate(forged)
            with self.subTest(forged=field), self.assertRaisesRegex(ValueError, expected):
                ledger_module._adapt_combination_interaction_empirical("TEST-WAVE27-FORGED-" + field, forged, pin, SCOPE, _preflight_only=True)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "report.json").write_bytes(self.demo_raw)
            request = request_for("TEST-WAVE27-BAD-PIN", "report.json", self.demo_raw, self.demo_report["scope_id"], [{"domain": empirical.D1}])
            request["reports"][0]["sha256"] = "0" * 64
            request_path = root / "request.json"
            request_path.write_text(json.dumps(request))
            with self.assertRaisesRegex(ValueError, "SHA-256 mismatch"):
                ledger_module.compose_safety_evidence_ledger(request_path)

    def test_mixed_combination_legacy_replay_and_strict_parity(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "combination.json").write_bytes(self.demo_raw)
            regenerative_raw = (EXAMPLE_DIR / "regenerative_repair_empirical.json").read_bytes()
            (root / "regenerative.json").write_bytes(regenerative_raw)
            regenerative_scope = json.loads(regenerative_raw)["scope_id"]
            request = {
                "schema_id": ledger_module.INPUT_SCHEMA_ID, "ledger_id": "TEST-WAVE27-MIXED",
                "reports": [
                    {"source_id": "TEST-WAVE27-COMBO", "path": "combination.json", "bytes": len(self.demo_raw), "sha256": hashlib.sha256(self.demo_raw).hexdigest(), "scope_id": self.demo_report["scope_id"]},
                    {"source_id": "TEST-WAVE27-REGEN", "path": "regenerative.json", "bytes": len(regenerative_raw), "sha256": hashlib.sha256(regenerative_raw).hexdigest(), "scope_id": regenerative_scope},
                ],
                "claims": [
                    {
                        "claim_id": "TEST-WAVE27-MIXED-COMBO", "claim_kind": "research_evidence_completeness",
                        "scope_id": self.demo_report["scope_id"], "requirements": [{"domain": empirical.D1}],
                    },
                    {
                        "claim_id": "TEST-WAVE27-MIXED-REGEN", "claim_kind": "research_evidence_completeness",
                        "scope_id": regenerative_scope,
                        "requirements": [{"domain": ledger_module.REGENERATIVE_REPAIR_EMPIRICAL_DOMAINS["macroscopic_wound_closure_and_epithelial_coverage"]}],
                    },
                ],
            }
            request_path = root / "request.json"
            request_path.write_text(json.dumps(request, sort_keys=True, separators=(",", ":")))
            first = ledger_module.compose_safety_evidence_ledger(request_path)
            first_raw = ledger_module.encode_safety_evidence_ledger(first)
            self.assertEqual({source["schema_id"] for source in first["sources"]}, {ledger_module.COMBINATION_INTERACTION_EMPIRICAL_SCHEMA, ledger_module.REGENERATIVE_REPAIR_EMPIRICAL_SCHEMA})
            self.assertEqual(ledger_module._strict_json_serialized_size(first, 0, ledger_module._canonical_combination_number) + 1, len(first_raw))
            request["reports"].reverse()
            request["claims"].reverse()
            request_path.write_text(json.dumps(request, sort_keys=True, separators=(",", ":")))
            second_raw = ledger_module.encode_safety_evidence_ledger(ledger_module.compose_safety_evidence_ledger(request_path))
            self.assertEqual(second_raw, first_raw)

    def test_exact_decimal_recursive_reorder_and_hashseed_replay(self):
        parsed = ledger_module._parse_report_json(self.raws["animal"], "TEST-WAVE27-DECIMAL")
        rechallenge = next(item for item in parsed["observations"] if item["phase"] == "rechallenge")
        self.assertIsInstance(rechallenge["scheduled_time"], Decimal)
        self.assertIsInstance(parsed["observations"][0]["technical_artifact_count"], int)
        reordered_raw = empirical.encode_combination_interaction_empirical(
            empirical.assess_combination_interaction_empirical_input(recursive_reorder(self.documents["animal"])),
        )
        self.assertEqual(reordered_raw, self.raws["animal"])
        self.assertEqual(
            ledger_module._canonical_combination_number(Decimal("1.2500")),
            ledger_module._canonical_combination_number(Decimal("1.25")),
        )
        expected = NEW_REQUEST.read_bytes()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shutil.copytree(EXAMPLE_DIR, root / "cross_model_safety_ledger")
            request_path = root / "request.json"
            request_path.write_bytes(expected)
            outputs = []
            for seed in ("1", "777"):
                completed = subprocess.run(
                    [sys.executable, "-B", "-m", "baseevidence.cli", "compose-safety-evidence-ledger", "--request", str(request_path)],
                    cwd=REPO_ROOT, env=dict(os.environ, PYTHONPATH=str(REPO_ROOT / "src"), PYTHONHASHSEED=seed), capture_output=True, check=False,
                )
                self.assertEqual(completed.returncode, 0, completed.stderr.decode())
                outputs.append(completed.stdout)
            self.assertEqual(outputs[0], outputs[1])
            self.assertEqual(hashlib.sha256(outputs[0]).hexdigest(), "ded62d6daa7eb7f948f18fda1b4341d80a22412832a077ed413be5ade06ab879")
            reordered = recursive_reorder(json.loads(expected))
            request_path.write_text(json.dumps(reordered, indent=2) + "\n")
            replayed = subprocess.run(
                [sys.executable, "-B", "-m", "baseevidence.cli", "compose-safety-evidence-ledger", "--request", str(request_path)],
                cwd=REPO_ROOT, env=dict(os.environ, PYTHONPATH=str(REPO_ROOT / "src"), PYTHONHASHSEED="42"), capture_output=True, check=False,
            )
            self.assertEqual(replayed.returncode, 0, replayed.stderr.decode())
            self.assertEqual(replayed.stdout, outputs[0])

    def test_raw_and_aggregate_preflight_caps_and_counting_lists(self):
        parsed = ledger_module._parse_report_json(self.demo_raw, "TEST-WAVE27-PREFLIGHT")
        pin = {"path": "report.json", "bytes": len(self.demo_raw), "sha256": hashlib.sha256(self.demo_raw).hexdigest()}
        raw_cap_document = ledger_module._parse_report_json(self.raws["animal"], "TEST-WAVE27-RAW-CAP")
        raw_cap_pin = {"path": "report.json", "bytes": len(self.raws["animal"]), "sha256": hashlib.sha256(self.raws["animal"]).hexdigest()}
        hostile = b'{"schema_id":"' + ledger_module.COMBINATION_INTERACTION_EMPIRICAL_SCHEMA.encode("ascii") + b'","padding":[[],[],[]]}'
        with mock.patch.object(ledger_module, "MAX_COMBINATION_JSON_NODES", 1), mock.patch.object(ledger_module, "_parse_json", side_effect=AssertionError("generic tree materialized")):
            with self.assertRaisesRegex(ValueError, "raw JSON nodes exceed"):
                ledger_module._parse_report_json(hostile, "TEST-WAVE27-PARSE-CAP")
        escaped_hostile = hostile.replace(b"combination", b"combin\\u0061tion")
        escaped_valid = self.demo_raw.replace(
            b"baseevidence-combination-interaction-empirical/1",
            b"baseevidence-combin\\u0061tion-interaction-empirical/1",
            1,
        )
        self.assertEqual(ledger_module._parse_report_json(escaped_valid, "TEST-WAVE27-ESCAPED-VALID"), parsed)
        for constant, limit, message in (
            ("MAX_COMBINATION_JSON_NODES", 1, "raw JSON nodes exceed 1"),
            ("MAX_COMBINATION_JSON_STRING_BYTES", 0, "raw JSON string bytes exceed 0"),
            ("MAX_COMBINATION_JSON_NESTING", 1, "raw JSON nesting exceeds 1"),
        ):
            with self.subTest(escaped_schema_cap=constant), mock.patch.object(ledger_module, constant, limit), mock.patch.object(ledger_module, "_parse_json", side_effect=AssertionError("escaped schema reached generic tree")):
                with self.assertRaisesRegex(ValueError, message):
                    ledger_module._parse_report_json(escaped_hostile, "TEST-WAVE27-ESCAPED-CAP")
        for constant in ("MAX_COMBINATION_JSON_NODES", "MAX_COMBINATION_RAW_REGISTRY_ITEMS", "MAX_COMBINATION_RAW_STRUCTURE_WORK"):
            document = parsed if constant == "MAX_COMBINATION_JSON_NODES" else raw_cap_document
            document_pin = pin if constant == "MAX_COMBINATION_JSON_NODES" else raw_cap_pin
            with self.subTest(raw_cap=constant), mock.patch.object(ledger_module, constant, 0), mock.patch.object(ledger_module, "_validate_combination_interaction_empirical_report", side_effect=AssertionError("native validator must not run")):
                with self.assertRaises(ValueError):
                    ledger_module._adapt_combination_interaction_empirical("TEST-WAVE27-RAW-CAP", document, document_pin, self.demo_report["scope_id"] if constant == "MAX_COMBINATION_JSON_NODES" else SCOPE, _preflight_only=True)
        for constant in ("MAX_COMBINATION_ADAPTER_STATUS_RECORDS", "MAX_COMBINATION_ADAPTER_STATUS_WORK", "MAX_COMBINATION_ADAPTER_SERIALIZED_BYTES"):
            with self.subTest(pre_materialization_cap=constant), mock.patch.object(ledger_module, constant, 0), mock.patch.object(ledger_module, "_coverage_eligibility_fields", side_effect=AssertionError("status/context materialized")):
                with self.assertRaises(ValueError):
                    ledger_module._adapt_combination_interaction_empirical("TEST-WAVE27-EARLY-CAP", parsed, pin, self.demo_report["scope_id"], _preflight_only=True)
        with mock.patch.object(ledger_module, "_empirical_domain", side_effect=AssertionError("materialized")), mock.patch.object(ledger_module, "MAX_COMBINATION_ADAPTER_SERIALIZED_BYTES", 0):
            with self.assertRaisesRegex(ValueError, "serialized lower bound exceeds"):
                ledger_module._adapt_combination_interaction_empirical("TEST-WAVE27-SIZE-CAP", parsed, pin, self.demo_report["scope_id"])
        plan = ledger_module._adapt_combination_interaction_empirical("TEST-WAVE27-PLAN", parsed, pin, self.demo_report["scope_id"], _preflight_only=True)
        usage = plan["resource_usage"]
        self.assertTrue(usage["serialized_lower_bound_bytes"]["strict_non_underestimating"])
        final_strict_bound = usage["serialized_lower_bound_bytes"]["used"]
        with mock.patch.object(ledger_module, "MAX_COMBINATION_ADAPTER_SERIALIZED_BYTES", final_strict_bound), mock.patch.object(ledger_module, "_coverage_eligibility_fields", side_effect=AssertionError("exact preview materialized final fields")), mock.patch.object(ledger_module, "_combination_source_result", side_effect=AssertionError("exact preview materialized final source")), mock.patch.object(ledger_module, "_combination_source_sizing_result", side_effect=AssertionError("exact preview constructed sizing result")):
            exact = ledger_module._adapt_combination_interaction_empirical("TEST-WAVE27-PLAN", parsed, pin, self.demo_report["scope_id"], _preflight_only=True)
        stable_bound = exact["resource_usage"]["serialized_lower_bound_bytes"]["used"]
        with mock.patch.object(ledger_module, "MAX_COMBINATION_ADAPTER_SERIALIZED_BYTES", stable_bound), mock.patch.object(ledger_module, "_coverage_eligibility_fields", side_effect=AssertionError("stable exact preview materialized final fields")), mock.patch.object(ledger_module, "_combination_source_result", side_effect=AssertionError("stable exact preview materialized final source")), mock.patch.object(ledger_module, "_combination_source_sizing_result", side_effect=AssertionError("stable exact preview constructed sizing result")):
            exact = ledger_module._adapt_combination_interaction_empirical("TEST-WAVE27-PLAN", parsed, pin, self.demo_report["scope_id"], _preflight_only=True)
            self.assertEqual(exact["resource_usage"]["serialized_lower_bound_bytes"]["used"], stable_bound)
        with mock.patch.object(ledger_module, "MAX_COMBINATION_ADAPTER_SERIALIZED_BYTES", stable_bound - 1), mock.patch.object(ledger_module, "_coverage_eligibility_fields", side_effect=AssertionError("minus-one preview materialized final fields")), mock.patch.object(ledger_module, "_combination_source_result", side_effect=AssertionError("minus-one preview materialized final source")), mock.patch.object(ledger_module, "_combination_source_sizing_result", side_effect=AssertionError("minus-one preview constructed sizing result")):
            with self.assertRaisesRegex(ValueError, "serialized lower bound exceeds"):
                ledger_module._adapt_combination_interaction_empirical("TEST-WAVE27-PLAN", parsed, pin, self.demo_report["scope_id"], _preflight_only=True)
        accounting_usage = ledger_module._adapt_combination_interaction_empirical("TEST-WAVE27-ACCOUNTING", raw_cap_document, raw_cap_pin, SCOPE, _preflight_only=True, _accounting_only=True)["resource_usage"]
        self.assertTrue(all(item["used"] > 0 for item in accounting_usage.values()))
        limit_names = {
            "source_bytes": "MAX_COMBINATION_SOURCE_BYTES", "json_nodes": "MAX_COMBINATION_JSON_NODES",
            "json_nesting": "MAX_COMBINATION_JSON_NESTING", "json_string_bytes": "MAX_COMBINATION_JSON_STRING_BYTES",
            "candidate_scopes": "MAX_COMBINATION_CANDIDATE_SCOPES", "occurrences": "MAX_COMBINATION_OCCURRENCES",
            "comparisons": "MAX_COMBINATION_COMPARISONS", "unit_components": "MAX_COMBINATION_UNIT_COMPONENTS",
            "arms_strata": "MAX_COMBINATION_ARMS_STRATA", "requirements_schedules": "MAX_COMBINATION_REQUIREMENTS_SCHEDULES",
            "assay_qc": "MAX_COMBINATION_ASSAY_QC", "observations_adverse": "MAX_COMBINATION_OBSERVATIONS_ADVERSE",
            "mirrors": "MAX_COMBINATION_MIRRORS", "preflight_status_records": "MAX_COMBINATION_ADAPTER_STATUS_RECORDS",
            "preflight_status_work": "MAX_COMBINATION_ADAPTER_STATUS_WORK",
            "serialized_lower_bound_bytes": "MAX_COMBINATION_ADAPTER_SERIALIZED_BYTES",
        }
        for key, limit_name in limit_names.items():
            used = accounting_usage[key]["used"]
            with self.subTest(cap_exact=key), mock.patch.object(ledger_module, limit_name, used):
                exact_plan = ledger_module._adapt_combination_interaction_empirical("TEST-WAVE27-CAP-EXACT", raw_cap_document, raw_cap_pin, SCOPE, _preflight_only=True, _accounting_only=True)
                self.assertTrue(exact_plan["accounting_only"])
            with self.subTest(cap_minus_one=key), mock.patch.object(ledger_module, limit_name, used - 1), mock.patch.object(ledger_module, "_coverage_eligibility_fields", side_effect=AssertionError("cap followed materialization")):
                with self.assertRaises(ValueError):
                    ledger_module._adapt_combination_interaction_empirical("TEST-WAVE27-CAP-MINUS", raw_cap_document, raw_cap_pin, SCOPE, _preflight_only=True, _accounting_only=True)
        capped = {**usage, "preflight_status_records": {**usage["preflight_status_records"], "used": 1}}
        with mock.patch.object(ledger_module, "MAX_COMBINATION_ADAPTER_STATUS_RECORDS", 1):
            ledger_module._enforce_combination_aggregate_preflight([capped])
        with mock.patch.object(ledger_module, "MAX_COMBINATION_ADAPTER_STATUS_RECORDS", 0):
            with self.assertRaisesRegex(ValueError, "status records exceed"):
                ledger_module._enforce_combination_aggregate_preflight([capped])
        occurrence = self.eligible_occurrence(empirical.D2, component_set="AB")
        requirement = canonical_requirement(empirical.D2, **occurrence["native_identifier_ids"])
        work = [{"selector_occurrences": 0, "selector_gap_work": 0} for _index in range(6)]
        claim = {"claim_id": "TEST-WAVE27-CAP", "claim_kind": "research_evidence_completeness", "scope_id": SCOPE, "requirements": [requirement]}
        with mock.patch.object(ledger_module, "MAX_COMBINATION_SELECTOR_OCCURRENCES", 0):
            with self.assertRaisesRegex(ValueError, "selector occurrence work exceeds"):
                ledger_module._coverage_for_requirement(claim, requirement, "req", [self.animal_ledger_report["sources"][0]], *work)
        self.assertEqual(work[-1], {"selector_occurrences": 0, "selector_gap_work": 0})

        class CountingList(list):
            def __init__(self, values, counter):
                super().__init__(values)
                self.counter = counter
            def __iter__(self):
                self.counter["count"] += 1
                return super().__iter__()

        bare_source = copy.deepcopy(self.animal_ledger_report["sources"][0])
        bare_domain = next(item for item in bare_source["native_domains"] if item["domain"] == empirical.D2)
        counter = {"count": 0}
        bare_domain["native_identifier_statuses"] = CountingList(bare_domain["native_identifier_statuses"], counter)
        bare_requirement = canonical_requirement(empirical.D2)
        coverage_for([bare_source], bare_requirement)
        self.assertEqual(counter["count"], 0)
        selected_source = copy.deepcopy(self.animal_ledger_report["sources"][0])
        selected_domain = next(item for item in selected_source["native_domains"] if item["domain"] == empirical.D2)
        selected_domain["native_identifier_statuses"] = CountingList(selected_domain["native_identifier_statuses"], counter)
        coverage_for([selected_source], requirement)
        self.assertGreater(counter["count"], 0)
        precharge_source = copy.deepcopy(self.animal_ledger_report["sources"][0])
        precharge_domain = next(item for item in precharge_source["native_domains"] if item["domain"] == empirical.D2)
        status_counter = {"count": 0}
        inventory_counter = {"count": 0}
        precharge_domain["native_identifier_statuses"] = CountingList(precharge_domain["native_identifier_statuses"], status_counter)
        precharge_domain["identifier_inventory"] = {
            kind: CountingList(values, inventory_counter) if requirement.get(kind) else values
            for kind, values in precharge_domain["identifier_inventory"].items()
        }
        for limit_name in ("MAX_COMBINATION_SELECTOR_OCCURRENCES", "MAX_COMBINATION_SELECTOR_GAP_WORK"):
            status_counter["count"] = inventory_counter["count"] = 0
            work = [{"selector_occurrences": 0, "selector_gap_work": 0} for _index in range(6)]
            with self.subTest(zero_iteration_precharge=limit_name), mock.patch.object(ledger_module, limit_name, 0):
                with self.assertRaises(ValueError):
                    ledger_module._coverage_for_requirement(claim, requirement, "req", [precharge_source], *work)
            self.assertEqual(status_counter["count"], 0)
            self.assertEqual(inventory_counter["count"], 0)
            self.assertEqual(work[-1], {"selector_occurrences": 0, "selector_gap_work": 0})
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shutil.copytree(EXAMPLE_DIR, root / "cross_model_safety_ledger")
            request_path = root / "request.json"
            request_path.write_bytes(NEW_REQUEST.read_bytes())
            aggregate_request = json.loads(NEW_REQUEST.read_bytes())
            aggregate_request["reports"][0]["source_id"] = "TEST-WAVE27-AGGREGATE-A"
            aggregate_request["reports"].append({**aggregate_request["reports"][0], "source_id": "TEST-WAVE27-AGGREGATE-B"})
            request_path.write_text(json.dumps(aggregate_request))
            with mock.patch.object(ledger_module, "MAX_COMBINATION_ADAPTER_STATUS_RECORDS", 10):
                aggregate = ledger_module.compose_safety_evidence_ledger(request_path)
                self.assertTrue(any(item["status"] == "blocked_ambiguous" for item in aggregate["coverage"]))
            with mock.patch.object(ledger_module, "MAX_COMBINATION_ADAPTER_STATUS_RECORDS", 5), mock.patch.object(ledger_module, "_coverage_eligibility_fields", side_effect=AssertionError("aggregate preflight materialized statuses")):
                with self.assertRaisesRegex(ValueError, "aggregate combination-interaction adapter status records exceed"):
                    ledger_module.compose_safety_evidence_ledger(request_path)
            request_path.write_bytes(NEW_REQUEST.read_bytes())
            with mock.patch.object(ledger_module, "MAX_OUTPUT_BYTES", 200605), mock.patch.object(ledger_composer, "_analyze_coverage_for_requirement", wraps=ledger_composer._analyze_coverage_for_requirement) as lightweight, mock.patch.object(ledger_module, "_coverage_for_requirement", side_effect=AssertionError("coverage expansion entered")) as full_coverage:
                with self.assertRaisesRegex(ValueError, "projected serialized output exceeds"):
                    ledger_module.compose_safety_evidence_ledger(request_path)
                self.assertEqual(lightweight.call_count, 10)
                self.assertTrue(all(call.kwargs.get("lightweight") is True for call in lightweight.call_args_list))
                self.assertEqual(full_coverage.call_count, 0)
            with mock.patch.object(ledger_module, "_coverage_for_requirement", wraps=ledger_module._coverage_for_requirement) as full_coverage:
                ledger_module.compose_safety_evidence_ledger(request_path)
                self.assertEqual(full_coverage.call_count, 10)

    def test_real_complete_two_source_aggregate_cap_boundaries(self):
        parsed_reports = [
            ledger_module._parse_report_json(self.raws["animal"], "TEST-WAVE27-REAL-ANIMAL"),
            ledger_module._parse_report_json(self.raws["human_observational"], "TEST-WAVE27-REAL-HUMAN"),
        ]
        source_ids = ["TEST-WAVE27-REAL-AGGREGATE-A", "TEST-WAVE27-REAL-AGGREGATE-B"]
        raws = [self.raws["animal"], self.raws["human_observational"]]
        pins = [
            {"path": f"report-{index}.json", "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
            for index, raw in enumerate(raws)
        ]
        plans = [
            ledger_module._adapt_combination_interaction_empirical(source_id, parsed, pin, SCOPE, _preflight_only=True)
            for source_id, parsed, pin in zip(source_ids, parsed_reports, pins, strict=True)
        ]
        self.assertTrue(all(len(plan["domains"]) == 5 for plan in plans))
        values = {
            "MAX_COMBINATION_CANDIDATE_SCOPES": sum(plan["resource_usage"]["candidate_scopes"]["used"] for plan in plans),
            "MAX_COMBINATION_OCCURRENCES": sum(plan["resource_usage"]["occurrences"]["used"] for plan in plans),
            "MAX_COMBINATION_COMPARISONS": sum(plan["resource_usage"]["comparisons"]["used"] for plan in plans),
            "MAX_COMBINATION_ADAPTER_STATUS_RECORDS": sum(plan["resource_usage"]["preflight_status_records"]["used"] for plan in plans),
            "MAX_COMBINATION_ADAPTER_STATUS_WORK": sum(plan["resource_usage"]["preflight_status_work"]["used"] for plan in plans),
            "MAX_COMBINATION_ADAPTER_SERIALIZED_BYTES": sum(plan["resource_usage"]["serialized_lower_bound_bytes"]["used"] for plan in plans),
            "MAX_COMBINATION_MIRRORS": sum(plan["resource_usage"]["mirrors"]["used"] for plan in plans),
        }
        self.assertTrue(all(value > 0 for value in values.values()))
        documents = [(self.raws["animal"], SCOPE), (self.raws["human_observational"], SCOPE)]
        with ExitStack() as stack:
            for limit_name, used in values.items():
                stack.enter_context(mock.patch.object(ledger_module, limit_name, used))
            validator = stack.enter_context(mock.patch.object(ledger_module, "_validate_combination_interaction_empirical_report", wraps=empirical._validate_emitted_report))
            accepted = compose_documents(documents, [{"domain": empirical.D1}], source_ids=source_ids)
            self.assertEqual(validator.call_count, 2)
            self.assertEqual(sum(len(source["native_domains"]) for source in accepted["sources"]), 10)
        for limit_name, used in values.items():
            with self.subTest(real_aggregate_minus_one=limit_name), ExitStack() as stack:
                stack.enter_context(mock.patch.object(ledger_module, limit_name, used - 1))
                stack.enter_context(mock.patch.object(ledger_module, "_empirical_domain", side_effect=AssertionError("final domains materialized")))
                validator = stack.enter_context(mock.patch.object(ledger_module, "_validate_combination_interaction_empirical_report", wraps=empirical._validate_emitted_report))
                with self.assertRaisesRegex(ValueError, "aggregate combination-interaction adapter"):
                    compose_documents(documents, [{"domain": empirical.D1}], source_ids=source_ids)
                self.assertEqual(validator.call_count, 2)

    def test_retained_unscheduled_competing_baseline_and_not_assessed(self):
        unexpected_document = copy.deepcopy(self.documents["animal"])
        unexpected_ids = []
        for occurrence_kind in ("unexpected_off_schedule", "additional_same_time"):
            record = copy.deepcopy(next(item for item in unexpected_document["adverse_records"] if item["category"] == "metabolic"))
            record.update(
                adverse_id=f"TEST-WAVE27-adverse-{occurrence_kind}", occurrence_kind=occurrence_kind,
                endpoint_role="unexpected_adverse_occurrence", harm_outcome="worse_or_adverse", severity="moderate",
                onset_time=Decimal(1), duration=Decimal("0.5"), outcome_status="resolved", attribution="possible",
                expectedness="unexpected", event_unit_ids=[record["unit_id"]],
                terminology={**record["terminology"], "smq_hit": True, "smq_confirmed_event": True},
                native_text="TEST-ONLY retained unexpected measured outcome; never scheduled coverage.",
            )
            if occurrence_kind == "unexpected_off_schedule":
                record["scheduled_time"] = record["actual_time"] = Decimal("1.5")
                record["person_time"] = record["followup_time"] = Decimal("1.5")
                if record["exposed_unit_ids"]:
                    record["exposure_time"] = Decimal("1.5")
            unexpected_document["adverse_records"].append(record)
            unexpected_ids.append(record["adverse_id"])
        unexpected_document["scope_id"] = SCOPE
        unexpected_report, unexpected_raw = native_report(unexpected_document)
        self.assertEqual(unexpected_report["research_completeness"]["maximum_positive_claim"], "eligible_for_scoped_human_review")
        unexpected = compose_single(unexpected_raw, SCOPE, [{"domain": empirical.D4}], source_id="TEST-WAVE27-UNEXPECTED")
        unexpected_d4 = self.domain_record(unexpected, empirical.D4)
        for adverse_id in unexpected_ids:
            with self.subTest(unexpected=adverse_id):
                occurrence = next(item for item in unexpected_d4["native_identifier_statuses"] if item["native_identifier_ids"].get("adverse_ids") == [adverse_id])
                self.assertTrue(occurrence["coverage_eligible"])
                self.assertFalse(occurrence["native_scheduled_coverage_eligible"])
                self.assertEqual(coverage_for(unexpected["sources"], canonical_requirement(empirical.D4, adverse_ids=[adverse_id]))["status"], "satisfied_measured_complete")
                shared = canonical_requirement(empirical.D4, adverse_ids=[adverse_id], arm_ids=occurrence["native_identifier_ids"]["arm_ids"])
                self.assertEqual(coverage_for(unexpected["sources"], shared)["status"], "satisfied_measured_complete")
                scheduled = canonical_requirement(empirical.D4, adverse_ids=[adverse_id], requirement_ids=occurrence["native_identifier_ids"]["requirement_ids"])
                scheduled_coverage = coverage_for(unexpected["sources"], scheduled)
                self.assertEqual(scheduled_coverage["blocking_codes"], ["combination_interaction_joint_occurrence_gap"])
                self.assertEqual(scheduled_coverage["gap_ids"], [])
                self.assertEqual(scheduled_coverage["joint_occurrence_gap_ids"], expected_joint_ids(scheduled))

        baseline_document = copy.deepcopy(self.documents["animal"])
        baseline_ids = []
        pathology_requirements = [
            requirement for requirement in baseline_document["requirements"]
            if requirement["domain"] == empirical.D3 and requirement["role"] in {
                "tumor_incidence_latency_multiplicity", "blinded_multi_organ_pathology_metastasis_and_cause",
            }
        ]
        for requirement in pathology_requirements:
            requirement["schedule"].insert(0, {"time": Decimal(0), "phase": "baseline"})
            arm = next(arm for arm in baseline_document["arms"] if arm["arm_id"] == requirement["arm_id"])
            for unit_id in arm["analyzed_unit_ids"]:
                template = next(
                    observation for observation in baseline_document["observations"]
                    if observation["requirement_id"] == requirement["requirement_id"]
                    and observation["unit_id"] == unit_id and observation["scheduled_time"] == Decimal(7)
                )
                baseline = copy.deepcopy(template)
                positive = unit_id == "TEST-unit-s1-combination_AB-1"
                baseline.update(
                    observation_id=f"TEST-WAVE27-baseline-{template['observation_id']}", scheduled_time=Decimal(0), actual_time=Decimal(0),
                    phase="baseline", disease_temporality="baseline_prevalent", organism_incidence_status="not_applicable",
                    baseline_prevalence_status="present" if positive else "absent",
                    pathology_confirmation_status="confirmed_positive" if positive else "confirmed_negative",
                    detection_status="positive" if positive else "negative",
                    native_text="TEST-ONLY baseline pathology excluded from incident counts.",
                )
                if requirement["role"] == "tumor_incidence_latency_multiplicity":
                    baseline["event_count"] = 1 if positive else 0
                    baseline["latency_time"] = None
                else:
                    baseline["metastasis_present"] = positive
                baseline_document["observations"].append(baseline)
                baseline_ids.append(baseline["observation_id"])
        baseline_document["scope_id"] = SCOPE
        _baseline_report, baseline_raw = native_report(baseline_document)
        baseline = compose_single(baseline_raw, SCOPE, [{"domain": empirical.D3}], source_id="TEST-WAVE27-BASELINE")
        self.assertEqual(coverage_for(baseline["sources"], canonical_requirement(empirical.D3, observation_ids=[baseline_ids[0]]))["status"], "satisfied_measured_complete")

        competing_document = measured_document("human", "human_observational", units_per_arm=3)
        unit_id = "TEST-unit-s1-combination_AB-3"
        unit = next(item for item in competing_document["units"] if item["unit_id"] == unit_id)
        unit["terminal_disposition"] = "died"
        unit["terminal_time"] = Decimal(2)
        arm = next(item for item in competing_document["arms"] if item["arm_id"] == "TEST-arm-s1-combination_AB")
        arm["analyzed_unit_ids"].remove(unit_id)
        arm["exclusions"].append({"unit_id": unit_id, "reason": "TEST-ONLY competing death retained in terminal pathology."})
        cessation = competing_document["cessation_design"]
        cessation["all_cause_death_unit_ids"] = [unit_id]
        for field in ("eligible_unit_ids", "naive_unit_ids"):
            cessation["rechallenge"][field] = [item for item in cessation["rechallenge"][field] if item != unit_id]
        requirement_roles = {item["requirement_id"]: item["role"] for item in competing_document["requirements"]}
        for observation in competing_document["observations"]:
            if observation["unit_id"] == unit_id and requirement_roles[observation["requirement_id"]] in {
                "tumor_incidence_latency_multiplicity", "blinded_multi_organ_pathology_metastasis_and_cause",
            }:
                observation["actual_time"] = Decimal(2)
                observation["evaluation_context"] = "competing_terminal_event"
                observation["native_text"] = "TEST-ONLY competing terminal pathology retained at death."
        competing_document["observations"] = [
            item for item in competing_document["observations"] if not (item["unit_id"] == unit_id and item["actual_time"] > Decimal(2))
        ]
        competing_document["adverse_records"] = [
            item for item in competing_document["adverse_records"]
            if not (item["unit_id"] == unit_id and item["category"] != "direct_function_mortality")
        ]
        mortality = next(item for item in competing_document["adverse_records"] if item["unit_id"] == unit_id)
        mortality.update(
            at_risk_unit_ids=sorted(arm["allocated_unit_ids"]), exposed_unit_ids=sorted(arm["allocated_unit_ids"]),
            event_unit_ids=[unit_id], harm_outcome="worse_or_adverse", severity="fatal",
            onset_time=Decimal(1), duration=Decimal(1), outcome_status="fatal", attribution="unrelated",
            seriousness="serious", expectedness="unexpected", all_cause_mortality=True, adverse_event_related_death=False,
            native_text="TEST-ONLY all-cause death retained separately from terminal pathology.",
        )
        competing_document["scope_id"] = SCOPE
        competing_report, competing_raw = native_report(competing_document)
        competing_ids = [item["observation_id"] for item in competing_report["observations"] if item["evaluation_context"] == "competing_terminal_event"]
        self.assertEqual(len(competing_ids), 2)
        competing = compose_single(competing_raw, SCOPE, [{"domain": empirical.D3}], source_id="TEST-WAVE27-COMPETING")
        competing_d3 = self.domain_record(competing, empirical.D3)
        for observation_id in competing_ids:
            occurrence = next(item for item in competing_d3["native_identifier_statuses"] if item["native_identifier_ids"].get("observation_ids") == [observation_id])
            self.assertTrue(occurrence["coverage_eligible"])
            self.assertFalse(occurrence["native_scheduled_coverage_eligible"])
            self.assertEqual(coverage_for(competing["sources"], canonical_requirement(empirical.D3, observation_ids=[observation_id]))["status"], "satisfied_measured_complete")
            scheduled = canonical_requirement(empirical.D3, observation_ids=[observation_id], requirement_ids=occurrence["native_identifier_ids"]["requirement_ids"])
            scheduled_coverage = coverage_for(competing["sources"], scheduled)
            self.assertEqual(scheduled_coverage["blocking_codes"], ["combination_interaction_joint_occurrence_gap"])
            self.assertEqual(scheduled_coverage["gap_ids"], [])
            self.assertEqual(scheduled_coverage["joint_occurrence_gap_ids"], expected_joint_ids(scheduled))

        not_assessed_document = copy.deepcopy(self.documents["animal"])
        target = not_assessed_document["observations"][0]
        target.update(status="not_assessed", status_reason="TEST-ONLY not assessed", detection_status="not_applicable", native_value=None, native_text=None, lod=None, loq=None)
        not_assessed_document["scope_id"] = SCOPE
        _not_assessed_report, not_assessed_raw = native_report(not_assessed_document)
        not_assessed = compose_single(not_assessed_raw, SCOPE, [{"domain": empirical.D1}], source_id="TEST-WAVE27-NOT-ASSESSED")
        coverage = coverage_for(not_assessed["sources"], canonical_requirement(empirical.D1, observation_ids=[target["observation_id"]]))
        self.assertEqual(coverage["status"], "blocked_missing")
        self.assertEqual(coverage["native_identifier_statuses"][0]["coverage_status"], "not_assessed")
        self.assertEqual(coverage["blocking_codes"], ["combination_occurrence_not_assessed", "native_identifier_not_assessed"])
        self.assertEqual(coverage["gap_ids"], [])

    def test_selector_inventory_positive_unknown_and_d5_readiness(self):
        source = self.animal_ledger_report["sources"][0]
        self.assertEqual(source["native_readiness"], self.reports["animal"]["readiness"])
        d5 = self.domain_record(self.animal_ledger_report, empirical.D5)
        mirror_occurrences = [item for item in d5["native_identifier_statuses"] if item.get("occurrence_origin") == "native_terminal_disposition_mirror"]
        self.assertEqual(source["combination_adapter_resource_usage"]["mirrors"]["used"], len(mirror_occurrences))
        self.assertEqual(len(mirror_occurrences), len(self.reports["animal"]["units"]))
        demo = compose_single(self.demo_raw, self.demo_report["scope_id"], [{"domain": empirical.D5}], source_id="TEST-WAVE27-D5-NA")
        self.assertEqual(demo["sources"][0]["combination_adapter_resource_usage"]["mirrors"]["used"], 0)
        self.assertFalse(any(item.get("occurrence_origin") == "native_terminal_disposition_mirror" for item in self.domain_record(demo, empirical.D5)["native_identifier_statuses"]))
        d5_positive = next(item for item in d5["native_identifier_statuses"] if item.get("coverage_eligible") and item["native_occurrence_context"]["scope"]["component_set_id"] == "AB")
        for kind in (
            "arm_ids", "stratum_ids", "component_set_ids", "cessation_event_ids", "persistence_state_ids",
            "exposure_state_ids", "activity_cessation_state_ids", "edit_persistence_state_ids",
            "downstream_persistence_state_ids", "cessation_timepoint_ids", "rechallenge_timepoint_ids",
        ):
            with self.subTest(d5_shared=kind):
                requirement = canonical_requirement(empirical.D5, **{kind: d5_positive["native_identifier_ids"][kind]})
                self.assertEqual(coverage_for([source], requirement)["status"], "satisfied_measured_complete")
        occurrences = [
            item
            for domain in DOMAINS
            for item in self.domain_record(self.animal_ledger_report, domain)["native_identifier_statuses"]
            if item.get("coverage_eligible") and item.get("native_scheduled_coverage_eligible")
        ]
        for kind in SELECTORS:
            if kind in {"terminal_disposition_mirror_ids", "post_discontinuation_mirror_ids"}:
                continue
            candidate = next((item for item in occurrences if item["native_identifier_ids"].get(kind)), None)
            self.assertIsNotNone(candidate, kind)
            domain = candidate["native_occurrence_context"]["scope"].get("domain")
            if domain is None:
                domain = next(domain_name for domain_name in DOMAINS if candidate in self.domain_record(self.animal_ledger_report, domain_name)["native_identifier_statuses"])
            with self.subTest(selector_positive=kind):
                identifiers = {"observation_ids": candidate["native_identifier_ids"]["observation_ids"]} if candidate["native_identifier_ids"].get("observation_ids") else {"adverse_ids": candidate["native_identifier_ids"]["adverse_ids"]}
                identifiers[kind] = candidate["native_identifier_ids"][kind]
                self.assertEqual(coverage_for([source], canonical_requirement(domain, **identifiers))["status"], "satisfied_measured_complete")
            with self.subTest(selector_unknown=kind):
                missing = "TEST-MISSING-" + kind
                coverage = coverage_for([source], canonical_requirement(empirical.D1, **{kind: [missing]}))
                self.assertEqual(coverage["status"], "blocked_missing")
                self.assertEqual(coverage["missing_" + kind], [missing])

    def test_source_scoped_interval_ids_and_d5_mirror_conjunctions(self):
        parsed = ledger_module._parse_report_json(self.raws["animal"], "TEST-WAVE27-DIGEST-A")
        reparsed = ledger_module._parse_report_json(self.raws["animal"] + b" \n", "TEST-WAVE27-DIGEST-B")
        pin_a = {"path": "a.json", "bytes": len(self.raws["animal"]), "sha256": hashlib.sha256(self.raws["animal"]).hexdigest()}
        changed_raw = self.raws["animal"] + b" \n"
        pin_b = {"path": "b.json", "bytes": len(changed_raw), "sha256": hashlib.sha256(changed_raw).hexdigest()}
        plan_a = ledger_module._adapt_combination_interaction_empirical("TEST-WAVE27-DIGEST-A", parsed, pin_a, SCOPE, _preflight_only=True)
        plan_b = ledger_module._adapt_combination_interaction_empirical("TEST-WAVE27-DIGEST-B", reparsed, pin_b, SCOPE, _preflight_only=True)
        for kind in ("dose_ids", "exposure_interval_ids"):
            ids_a = {identifier for occurrence in plan_a["domains"][empirical.D2]["occurrences"] for selector, identifier, _pointer in occurrence["identifiers"] if selector == kind}
            ids_b = {identifier for occurrence in plan_b["domains"][empirical.D2]["occurrences"] for selector, identifier, _pointer in occurrence["identifiers"] if selector == kind}
            self.assertTrue(ids_a)
            self.assertTrue(ids_b)
            self.assertTrue(ids_a.isdisjoint(ids_b))
        d5 = self.domain_record(self.animal_ledger_report, empirical.D5)
        mirrors = [item for item in d5["native_identifier_statuses"] if item.get("occurrence_origin") == "native_terminal_disposition_mirror"]
        mirror = mirrors[0]
        full = canonical_requirement(empirical.D5, **mirror["native_identifier_ids"])
        coverage = coverage_for([self.animal_ledger_report["sources"][0]], full)
        self.assertEqual(coverage["joint_occurrence_gap_ids"], [])
        self.assertEqual(coverage["status"], "blocked_insufficient")
        self.assertEqual(coverage["blocking_codes"], ["combination_mirror_context_only_not_eligible", "native_terminal_mirror_context_only"])
        other = next(item for item in mirrors if item["native_identifier_ids"]["unit_ids"] != mirror["native_identifier_ids"]["unit_ids"])
        wrong_unit = copy.deepcopy(full)
        wrong_unit["unit_ids"] = other["native_identifier_ids"]["unit_ids"]
        coverage = coverage_for([self.animal_ledger_report["sources"][0]], wrong_unit)
        self.assertEqual(coverage["blocking_codes"], ["combination_interaction_joint_occurrence_gap"])
        self.assertEqual(coverage["gap_ids"], [])
        self.assertEqual(coverage["joint_occurrence_gap_ids"], expected_joint_ids(wrong_unit))
        wrong_time_requirement = copy.deepcopy(full)
        wrong_time_requirement["terminal_timepoint_ids"] = ["999999"]
        coverage = coverage_for([self.animal_ledger_report["sources"][0]], wrong_time_requirement)
        self.assertEqual(coverage["blocking_codes"], ["combination_interaction_joint_occurrence_gap", "requested_identifier_gap"])
        self.assertEqual(coverage["missing_terminal_timepoint_ids"], ["999999"])
        self.assertEqual(coverage["gap_ids"], ["terminal_timepoint_id:999999"])
        self.assertEqual(coverage["joint_occurrence_gap_ids"], expected_joint_ids(wrong_time_requirement))
        all_mirrors = d5["identifier_inventory"]["terminal_disposition_mirror_ids"]
        mirror_report, mirror_encoded = compose_single(self.raws["animal"], SCOPE, [{"domain": empirical.D5, "terminal_disposition_mirror_ids": all_mirrors}], source_id="TEST-WAVE27-ALL-MIRRORS", encode=True)
        self.assertGreaterEqual(mirror_report["resource_usage"]["combination_projected_serialized_output_bytes"]["used"], len(mirror_encoded))
        self.assertEqual(ledger_module._strict_json_serialized_size(mirror_report, 0, ledger_module._canonical_combination_number) + 1, len(mirror_encoded))
        with mock.patch.object(ledger_module, "MAX_OUTPUT_BYTES", len(mirror_encoded) - 1), mock.patch.object(ledger_module, "_coverage_for_requirement", side_effect=AssertionError("mirror coverage expansion entered")):
            with self.assertRaisesRegex(ValueError, "projected serialized output exceeds"):
                compose_single(self.raws["animal"], SCOPE, [{"domain": empirical.D5, "terminal_disposition_mirror_ids": all_mirrors}], source_id="TEST-WAVE27-ALL-MIRRORS-CAP")

    def test_native_provenance_assertions_are_direct_not_tautological(self):
        mutations = (
            lambda d: d.__setitem__("provenance", {**d["provenance"], "record_kind": "synthetic"}),
            lambda d: d["observations"][0]["provenance"].__setitem__("record_kind", "derived"),
            lambda d: d["assays"][0].__setitem__("direct_empirical", False),
            lambda d: d["requirements"][0]["provenance"].__setitem__("record_kind", "model"),
            lambda d: d["units"][0]["provenance"].__setitem__("record_kind", "proxy"),
            lambda d: d["qc_records"][0]["provenance"].__setitem__("record_kind", "qc_only"),
            lambda d: d["arms"][0]["provenance"].__setitem__("record_kind", "synthetic"),
            lambda d: d["strata"][0]["provenance"].__setitem__("record_kind", "synthetic"),
            lambda d: d["design_reporting"]["provenance"].__setitem__("record_kind", "synthetic"),
        )
        expected = (
            "nonmeasured_provenance", "nonmeasured_or_indirect_record", "non_direct_measurement",
            "nonmeasured_provenance", "nonmeasured_provenance", "invalid_qc",
            "nonmeasured_provenance", "nonmeasured_provenance", "design_reporting_provenance_not_measured",
        )
        for index, (mutate, expected_code) in enumerate(zip(mutations, expected, strict=True)):
            with self.subTest(index=index):
                document = copy.deepcopy(self.documents["animal"])
                mutate(document)
                report = empirical.assess_combination_interaction_empirical_input(document)
                codes = NATIVE["blocked_codes"](report)
                self.assertIn(expected_code, codes)
                self.assertEqual(report["research_completeness"]["maximum_positive_claim"], "none")

    def test_strict_sizer_parity_unicode_deep_and_randomized(self):
        samples = [{
            "β": ["Δ漢字🙂", Decimal("1.250"), None, True, False],
            "z": {"nested": [{"a": "é" * 5}, [], {}]},
        }]
        deep = "Δ漢字🙂"
        for index in range(40):
            deep = {f"level-{index}": [deep]}
        samples.append(deep)
        rng = random.Random(27027)
        for _index in range(12):
            samples.append({"items": [rng.randrange(-1000, 1000), "Δ" * rng.randrange(5), Decimal("1.25")], "deep": deep})
        for sample in samples:
            encoded = ledger_module._encode_exposure_aware(sample, ledger_module._canonical_combination_number)
            self.assertEqual(ledger_module._strict_json_serialized_size(sample, 0, ledger_module._canonical_combination_number) + 1, len(encoded))
        unicode_document = copy.deepcopy(self.documents["animal"])
        unicode_document["provenance"]["source_description"] = "Δ漢字🙂" * 20
        _unicode_report, unicode_raw = native_report(unicode_document)
        parsed = ledger_module._parse_report_json(unicode_raw, "TEST-WAVE27-UNICODE")
        pin = {"path": "report.json", "bytes": len(unicode_raw), "sha256": hashlib.sha256(unicode_raw).hexdigest()}
        plan = ledger_module._adapt_combination_interaction_empirical("TEST-WAVE27-UNICODE", parsed, pin, SCOPE, _preflight_only=True)
        selected = next(item for item in unicode_document["observations"] if item["domain"] == empirical.D2)
        requirements = [{"domain": domain} for domain in DOMAINS] + [{"domain": empirical.D2, "unit_ids": [selected["unit_id"]], "observation_ids": [selected["observation_id"]]}]
        composed, encoded = compose_single(unicode_raw, SCOPE, requirements, source_id="TEST-WAVE27-UNICODE", encode=True)
        self.assertGreaterEqual(plan["resource_usage"]["serialized_lower_bound_bytes"]["used"], len(encoded))
        self.assertGreaterEqual(composed["resource_usage"]["combination_projected_serialized_output_bytes"]["used"], len(encoded))
        self.assertEqual(ledger_module._strict_json_serialized_size(composed, 0, ledger_module._canonical_combination_number) + 1, len(encoded))

    def test_cli_atomic_no_clobber_race_dangling_symlink_and_malformed(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shutil.copytree(EXAMPLE_DIR, root / "cross_model_safety_ledger")
            request_path = root / "request.json"
            request_path.write_bytes(NEW_REQUEST.read_bytes())
            code, expected, stderr = invoke_cli(["compose-safety-evidence-ledger", "--request", str(request_path)])
            self.assertEqual(code, 0, stderr)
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
            dangling = root / "dangling.json"
            dangling_target = root / "must-not-be-created.json"
            dangling.symlink_to(dangling_target)
            code, printed, stderr = invoke_cli(["compose-safety-evidence-ledger", "--request", str(request_path), "--out", str(dangling)])
            self.assertEqual(code, 2)
            self.assertEqual(printed, b"")
            self.assertFalse(dangling_target.exists())
            race = root / "race.json"
            real_link = os.link
            def competing_link(source, target):
                Path(target).write_bytes(b"competitor\n")
                return real_link(source, target)
            with mock.patch.object(ledger_module.os, "link", side_effect=competing_link):
                code, printed, stderr = invoke_cli(["compose-safety-evidence-ledger", "--request", str(request_path), "--out", str(race)])
            self.assertEqual(code, 2)
            self.assertEqual(printed, b"")
            self.assertEqual(race.read_bytes(), b"competitor\n")
            malformed = root / "malformed.json"
            malformed.write_bytes(b'{"schema_id":')
            malformed_output = root / "malformed-output.json"
            code, printed, stderr = invoke_cli(["compose-safety-evidence-ledger", "--request", str(malformed), "--out", str(malformed_output)])
            self.assertEqual(code, 2)
            self.assertEqual(printed, b"")
            self.assertFalse(malformed_output.exists())

    def test_all_legacy_artifact_request_and_composed_pins_unchanged(self):
        artifact_request_pins = {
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
            "longevity_aging_empirical.json": "c66c966113e8dabfca5e55a7c26645a6bf8b76844e1fc830420bdffdbdc109e2",
            "request_longevity_aging.json": "e8c9537b434b77620df100cc31cd80761e73a8cf0458559524f9d97c90e26cde",
            "regenerative_repair_empirical.json": "b10067c0f0e8da21cae5b06b098d963fd3845a5bd06155448575fdfa79bc3bf4",
            "regenerative_repair_empirical_ledger_demo.json": "d0b6c51e917d56629211627c085eac5375fef0fdea2a7da20b0b303b995b710a",
        }
        self.assertEqual(len(artifact_request_pins), 25)
        for name, digest in artifact_request_pins.items():
            path = REPO_ROOT / "examples" / name if name == "regenerative_repair_empirical_ledger_demo.json" else EXAMPLE_DIR / name
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), digest, name)
        composed_pins = {
            "request.json": "ee91631f935e47c2722877b3bdfe7467bc09ecea72c13449d78aa2d02de358ac",
            "request_chromatin_multiomic.json": "69ed6d5f8eb50e6d0641c3f4f6d567fcb983a98d7eace7597c4796166f26b162",
            "request_organismal_function.json": "418cc80b58e6a38a8cc6b5feec22b995b8eaae2d9e83e7d7c76f21c23c00c71c",
            "request_pigmentation_empirical.json": "e1c97974a2f0bcb19fa61215cd9dd84c83dd87cb85f0d0747f7eae655e677c07",
            "request_organismal_exposure.json": "e9a59ae2e652d5f524af3382d846182e8d46913c8f674699785d31bc4dc2c374",
            "request_immune_pathology.json": "2b70e8526d9b15d5d813d41d9b905ba2f958c50194e2ae79ff09898b26fb3072",
            "request_reproductive_developmental.json": "4abec5bb42d125b7a927d041a21189751d0e632d298301afd884e70f1446dd64",
            "request_plant_regeneration_generational.json": "56dfa42fb950f968b7dc4fb8069b941c867088620b7fe1752918e75eeb15c0ea",
            "request_longevity_aging.json": "81eacf6ae1a4953694d5784b3df414554bba7dbe894a475ed09670833e032f5d",
            "regenerative_repair_empirical_ledger_demo.json": "d699aa60a477db8921be7c7b1d60ac70dfcde7d94a1a67cf137507a41913d84e",
        }
        self.assertEqual(len(composed_pins), 10)
        forbidden = (b"combination_adapter", b"combination_projected", b"combination-interaction empirical intake")
        for name, digest in composed_pins.items():
            path = REPO_ROOT / "examples" / name if name == "regenerative_repair_empirical_ledger_demo.json" else EXAMPLE_DIR / name
            output = ledger_module.encode_safety_evidence_ledger(ledger_module.compose_safety_evidence_ledger(path))
            self.assertEqual(hashlib.sha256(output).hexdigest(), digest, name)
            for vocabulary in forbidden:
                self.assertNotIn(vocabulary, output, name)

    def test_m2_2_cross_source_synthetic_and_same_source_failed_not_suppressed(self):
        selected_observation_id = self.documents["animal"]["observations"][0]["observation_id"]
        synthetic_doc = copy.deepcopy(self.documents["animal"])
        synthetic_doc["observations"][0]["provenance"]["record_kind"] = "synthetic"
        _syn_rep, synthetic_raw = native_report(synthetic_doc)
        mixed = compose_documents(
            [(self.raws["animal"], SCOPE), (synthetic_raw, SCOPE)],
            [{"domain": empirical.D1, "observation_ids": [selected_observation_id]}],
            source_ids=["TEST-WAVE27-ELIGIBLE-A", "TEST-WAVE27-SYNTHETIC-B"],
        )
        cov = mixed["coverage"][0]
        self.assertNotEqual(cov["status"], "satisfied_measured_complete")
        self.assertIn(cov["status"], ("blocked_synthetic", "blocked_contradictory"))
        self.assertIn("unresolved_evidence_status_conflict", cov["blocking_codes"])

        # Same-source non-measured (unevaluable) observation is never suppressed by eligible_over_context
        failed_doc = copy.deepcopy(self.documents["animal"])
        failed_doc["observations"][0].update(
            status="unevaluable",
            status_reason="TEST-ONLY unevaluable assay",
            detection_status="not_applicable",
            native_value=None,
            native_text=None,
            lod=None,
            loq=None,
        )
        _fail_rep, failed_raw = native_report(failed_doc)
        failed = compose_documents(
            [(failed_raw, SCOPE)],
            [{"domain": empirical.D1, "observation_ids": [selected_observation_id]}],
            source_ids=["TEST-WAVE27-FAILED-A"],
        )
        self.assertNotEqual(failed["coverage"][0]["status"], "satisfied_measured_complete")
        self.assertEqual(failed["coverage"][0]["status"], "blocked_unevaluable")

    def test_h8_2_end_to_end_caps_through_compose_and_non_ascii_ascii_cli(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "report.json").write_bytes(self.raws["animal"])
            obs_ids = [item["observation_id"] for item in self.documents["animal"]["observations"][:3]]
            req_path = root / "request.json"
            req_path.write_text(json.dumps(request_for(
                "TEST-WAVE27-E2E-CAP", "report.json", self.raws["animal"], SCOPE,
                [{"domain": empirical.D1, "observation_ids": obs_ids}],
            )))
            for const_name, value, expected_msg in (
                ("MAX_COMBINATION_JSON_NODES", 5, "raw JSON nodes exceed"),
                ("MAX_COMBINATION_RAW_REGISTRY_ITEMS", 1, "raw registry items exceed"),
                ("MAX_COMBINATION_ADAPTER_STATUS_RECORDS", 1, "adapter preflight_status_records exceeds"),
                ("MAX_COMBINATION_ADAPTER_SERIALIZED_BYTES", 100, "adapter serialized lower bound exceeds"),
                ("MAX_COMBINATION_SELECTOR_OCCURRENCES", 1, "selector occurrence work exceeds"),
            ):
                with self.subTest(cap=const_name), mock.patch.object(ledger_module, const_name, value):
                    with self.assertRaisesRegex(ValueError, expected_msg):
                        ledger_module.compose_safety_evidence_ledger(req_path)

            # Non-ASCII UTF-8 input in PYTHONIOENCODING=ascii CLI run
            nonascii_doc = copy.deepcopy(self.documents["animal"])
            nonascii_doc["provenance"]["source_description"] = "TEST-ONLY Δ漢字🙂 non-ASCII provenance"
            _na_rep, nonascii_raw = native_report(nonascii_doc)
            (root / "nonascii.json").write_bytes(nonascii_raw)
            na_req = root / "na_request.json"
            na_req.write_text(json.dumps(request_for(
                "TEST-WAVE27-NONASCII", "nonascii.json", nonascii_raw, SCOPE,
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
            self.assertEqual(json.loads(completed.stdout)["sources"][0]["dataset_provenance"]["source_description"], "TEST-ONLY Δ漢字🙂 non-ASCII provenance")


if __name__ == "__main__":
    unittest.main()
