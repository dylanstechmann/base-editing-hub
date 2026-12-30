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
from contextlib import redirect_stderr, redirect_stdout
from decimal import Decimal
from pathlib import Path
from unittest import mock

from baseevidence import cross_model_safety_ledger as ledger_module
from baseevidence import regenerative_repair_empirical as empirical
from baseevidence.cli import main

try:
    from tests._ledger_test_helpers import ARTIFACT_REQUEST_PINS, COMPOSED_PINS
except ModuleNotFoundError:
    from _ledger_test_helpers import ARTIFACT_REQUEST_PINS, COMPOSED_PINS

REPO_ROOT = Path(__file__).resolve().parents[1]
TEST_DIR = Path(__file__).resolve().parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
EXAMPLE_DIR = REPO_ROOT / "examples" / "cross_model_safety_ledger"
DEMO_INPUT = REPO_ROOT / "examples" / "regenerative_repair_empirical_demo.json"
NEW_ARTIFACT = EXAMPLE_DIR / "regenerative_repair_empirical.json"
NEW_REQUEST = REPO_ROOT / "examples" / "regenerative_repair_empirical_ledger_demo.json"
SCOPE = "TEST-ONLY-wave26-regenerative-repair-declared-unverified-scope"
DOMAINS = tuple(ledger_module.REGENERATIVE_REPAIR_EMPIRICAL_DOMAINS.values())
SELECTORS = tuple(ledger_module.REGENERATIVE_SELECTOR_KINDS)

_NATIVE_MOD = sys.modules.get("test_regenerative_repair_empirical") or importlib.import_module(
    "tests.test_regenerative_repair_empirical"
)
measured_document = _NATIVE_MOD.measured_document
paired_human_document = _NATIVE_MOD.paired_human_document
add_persistent_durability = _NATIVE_MOD.add_persistent_durability
remove_d7_challenge = _NATIVE_MOD.remove_d7_challenge
make_removed_implant_document = _NATIVE_MOD.make_removed_implant_document
enable_implant_adverse_scope = _NATIVE_MOD.enable_implant_adverse_scope
reverse_arrays = _NATIVE_MOD.reverse_arrays
provenance = _NATIVE_MOD.provenance


def observable_document():
    document = measured_document("human")
    document["scope_id"] = SCOPE
    document["design_class"] = "human_observational"
    for organism in document["organisms"]:
        organism["randomized"] = False
        organism["exposure_allocation_class"] = (
            "native_uninjured_reference" if organism["arm_id"] == "native_reference"
            else "observed_injured_clinical_comparator" if organism["arm_id"] == "injured_control"
            else "observed_clinical_exposure"
        )
    return document


def native_report(document):
    report = empirical.assess_regenerative_repair_empirical_input(document)
    return report, empirical.encode_regenerative_repair_empirical(report)


def request_for(source_id, path, raw, scope_id, requirements, claim_kind="research_evidence_completeness", ledger_id="TEST-WAVE26-LEDGER"):
    return {
        "schema_id": ledger_module.INPUT_SCHEMA_ID,
        "ledger_id": ledger_id,
        "reports": [{
            "source_id": source_id,
            "path": path,
            "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest(),
            "scope_id": scope_id,
        }],
        "claims": [{
            "claim_id": "TEST-WAVE26-CLAIM",
            "claim_kind": claim_kind,
            "scope_id": scope_id,
            "requirements": requirements,
        }],
    }


def canonical_requirement(domain, **selectors):
    result = {
        "domain": domain,
        "scope_id": SCOPE,
        "region_ids": [], "locus_ids": [], "axis_ids": [],
    }
    for kind in SELECTORS:
        result[kind] = sorted(selectors.get(kind, ()))
    return result


def coverage_for(sources, requirement, claim=None):
    if claim is None:
        claim = {
            "claim_id": "TEST-WAVE26-CLAIM",
            "claim_kind": "research_evidence_completeness",
            "scope_id": requirement["scope_id"],
            "requirements": [requirement],
        }
    coverage, _conflict = ledger_module._coverage_for_requirement(
        claim, requirement, "req", sources,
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


def compose_single(raw, scope_id, requirements, *, source_id="TEST-WAVE26-SOURCE", claim_kind="research_evidence_completeness", encode=False, with_biological=False):
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        (root / "report.json").write_bytes(raw)
        request = request_for(
            source_id, "report.json", raw, scope_id, requirements, claim_kind=claim_kind,
        )
        if with_biological:
            request["claims"].append({
                "claim_id": "TEST-WAVE26-BIOLOGICAL-CLAIM",
                "claim_kind": "biological_or_clinical",
                "scope_id": scope_id,
                "requirements": copy.deepcopy(requirements),
            })
        request_path = root / "request.json"
        request_path.write_text(json.dumps(request))
        report = ledger_module.compose_safety_evidence_ledger(request_path)
        if encode:
            return report, ledger_module.encode_safety_evidence_ledger(report)
        return report


def compose_documents(documents, requirements, *, source_ids=None, claim_kind="research_evidence_completeness", encode=False):
    with tempfile.TemporaryDirectory() as directory:
        root = Path(directory)
        reports = []
        for index, (document, raw, scope_id) in enumerate(documents):
            name = f"report-{index}.json"
            (root / name).write_bytes(raw)
            source_id = source_ids[index] if source_ids is not None else f"TEST-WAVE26-SOURCE-{index}"
            reports.append({
                "source_id": source_id,
                "path": name,
                "bytes": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest(),
                "scope_id": scope_id,
            })
        request = {
            "schema_id": ledger_module.INPUT_SCHEMA_ID,
            "ledger_id": "TEST-WAVE26-LEDGER",
            "reports": reports,
            "claims": [{
                "claim_id": "TEST-WAVE26-CLAIM",
                "claim_kind": claim_kind,
                "scope_id": documents[0][2],
                "requirements": requirements,
            }],
        }
        request_path = root / "request.json"
        request_path.write_text(json.dumps(request))
        report = ledger_module.compose_safety_evidence_ledger(request_path)
        if encode:
            return report, ledger_module.encode_safety_evidence_ledger(report)
        return report


def recursive_reverse(value):
    if isinstance(value, dict):
        return {key: recursive_reverse(value[key]) for key in reversed(list(value))}
    if isinstance(value, list):
        return [recursive_reverse(item) for item in reversed(value)]
    return value


class Wave26RegenerativeLedgerChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.demo_input = json.loads(DEMO_INPUT.read_text())
        cls.animal_document = measured_document("animal")
        cls.animal_document["scope_id"] = SCOPE
        cls.human_document = measured_document("human")
        cls.human_document["scope_id"] = SCOPE
        cls.observational_document = observable_document()
        cls.documents = {
            "animal": cls.animal_document,
            "human_observational": cls.observational_document,
            "human_interventional": cls.human_document,
        }
        cls.reports = {}
        cls.raws = {}
        for label, document in cls.documents.items():
            report, raw = native_report(document)
            cls.reports[label] = report
            cls.raws[label] = raw
        cls.animal_ledger = compose_single(
            cls.raws["animal"], SCOPE, [{"domain": domain} for domain in DOMAINS],
            source_id="TEST-WAVE26-COMPLETE-ANIMAL", encode=True, with_biological=True,
        )
        cls.animal_ledger_report, cls.animal_ledger_bytes = cls.animal_ledger

    def native_statuses_by_domain(self, ledger_report, domain):
        source = ledger_report["sources"][0]
        record = next(item for item in source["native_domains"] if item["domain"] == domain)
        return source, record

    def composition_statuses(self, raw, scope_id, requirements, expected_domains=DOMAINS):
        report, encoded = compose_single(raw, scope_id, requirements, encode=True)
        self.assertEqual(len(encoded), len(encoded))
        self.assertIsInstance(report, dict)
        return report, encoded

    def test_domain_contract_selectors_and_committed_demo_pins(self):
        expected_keys = [
            "macroscopic_wound_closure_and_epithelial_coverage",
            "reepithelialization_and_tissue_architecture",
            "appendage_neogenesis_and_patterning",
            "vascular_and_neural_integration",
            "tissue_specific_function_and_mechanical_competence",
            "scar_fibrosis_contracture_and_adverse_remodeling",
            "post_withdrawal_repair_durability_and_reinjury_response",
        ]
        self.assertEqual(list(ledger_module.REGENERATIVE_REPAIR_EMPIRICAL_DOMAINS), expected_keys)
        self.assertEqual(tuple(ledger_module.REGENERATIVE_REPAIR_EMPIRICAL_DOMAINS.values()), (
            empirical.D1, empirical.D2, empirical.D3, empirical.D4, empirical.D5, empirical.D6, empirical.D7,
        ))
        self.assertIn("unit_ids", SELECTORS)
        self.assertIn("withdrawal_event_ids", SELECTORS)
        self.assertIn("mirrors_observation_ids", SELECTORS)
        self.assertIn("analysis_status_ids", SELECTORS)

        demo_report, demo_raw = native_report(self.demo_input)
        self.assertEqual(demo_raw, NEW_ARTIFACT.read_bytes())
        self.assertEqual(len(demo_raw), 59541)
        self.assertEqual(
            hashlib.sha256(demo_raw).hexdigest(),
            ARTIFACT_REQUEST_PINS["regenerative_repair_empirical.json"],
        )
        self.assertEqual(NEW_ARTIFACT.read_bytes(), demo_raw)

        request_raw = NEW_REQUEST.read_bytes()
        self.assertEqual(len(request_raw), 2795)
        self.assertEqual(
            hashlib.sha256(request_raw).hexdigest(),
            ARTIFACT_REQUEST_PINS["regenerative_repair_empirical_ledger_demo.json"],
        )
        request_document = json.loads(request_raw)
        self.assertEqual(request_document["schema_id"], ledger_module.INPUT_SCHEMA_ID)
        self.assertEqual(len(request_document["reports"]), 1)
        self.assertEqual(request_document["reports"][0]["path"], "cross_model_safety_ledger/regenerative_repair_empirical.json")
        self.assertEqual(request_document["reports"][0]["bytes"], len(demo_raw))
        self.assertEqual(request_document["reports"][0]["sha256"], hashlib.sha256(demo_raw).hexdigest())
        self.assertEqual(request_document["reports"][0]["scope_id"], demo_report["scope_id"])
        self.assertIn("SYNTHETIC-TEST-ONLY", request_document["ledger_id"])
        for claim in request_document["claims"]:
            self.assertEqual([item["domain"] for item in claim["requirements"]], list(empirical.EMPIRICAL_DOMAINS))
            self.assertTrue(all(item.keys() == {"domain"} for item in claim["requirements"]))

        code, composed, stderr = invoke_cli(["compose-safety-evidence-ledger", "--request", str(NEW_REQUEST)])
        self.assertEqual(code, 0, stderr)
        self.assertEqual(len(composed), 277957)
        self.assertEqual(
            hashlib.sha256(composed).hexdigest(),
            COMPOSED_PINS["regenerative_repair_empirical_ledger_demo.json"],
        )
        self.assertTrue(composed.endswith(b"\n"))
        json.loads(composed, parse_float=Decimal, parse_constant=lambda token: (_ for _ in ()).throw(ValueError(token)))
        self.assertNotIn(b"NaN", composed)
        self.assertNotIn(b"Infinity", composed)

        report = json.loads(composed, parse_float=Decimal)
        self.assertEqual([d["domain"] for d in report["sources"][0]["native_domains"]], list(DOMAINS))
        self.assertTrue(all(item["status"] == "blocked_missing" for item in report["coverage"]))
        claims = {claim["claim_kind"]: claim for claim in report["claims"]}
        self.assertEqual(claims["research_evidence_completeness"]["status"], "blocked_missing")
        self.assertFalse(claims["research_evidence_completeness"]["claim_supported"])
        self.assertEqual(claims["biological_or_clinical"]["status"], "blocked_biological_or_clinical_nonclaim")
        self.assertFalse(claims["biological_or_clinical"]["claim_supported"])
        self.assertTrue(all(value is False for value in report["readiness"].values() if isinstance(value, bool)))
        self.assertTrue(all(value is False for value in report["sources"][0]["native_readiness"].values() if isinstance(value, bool)))
        self.assertFalse(report["composition"]["public_assessment_entrypoints_invoked"])
        self.assertTrue(report["composition"]["empirical_assessments_recomputed_for_native_validation"])
        self.assertEqual(demo_report["research_completeness"]["maximum_positive_claim"], "none")
        self.assertEqual(demo_report["research_completeness"]["evidence_status"], "not_assessed")
        self.assertIn("closure_not_regeneration", report["readiness"]["nonclaim_codes"])
        self.assertIn("no_clinical_safety_efficacy_or_readiness", report["readiness"]["nonclaim_codes"])
        self.assertFalse(any(value for key, value in report["readiness"].items() if isinstance(value, bool)))

        selection = ledger_module.REGENERATIVE_SELECTOR_KINDS
        self.assertEqual(set(report["sources"][0]["native_identifier_inventory"]), set(selection))

    def test_complete_animal_human_contributions_claims_domains_and_flags(self):
        for label in ("animal", "human_observational", "human_interventional"):
            with self.subTest(label=label):
                native = self.reports[label]
                self.assertEqual(native["evidence_gates"][empirical.D1]["evidence_status"], "measured_complete_for_research_evidence")
                self.assertEqual(native["research_completeness"]["evidence_status"], "measured_complete_for_research_evidence")
                self.assertEqual(native["research_completeness"]["maximum_positive_claim"], "eligible_for_scoped_human_review")
                self.assertTrue(all(value is False for value in native["readiness"].values() if isinstance(value, bool)))
                self.assertTrue(all(value is False for value in native["inference_boundaries"].values() if isinstance(value, bool)))
                if label == "human_observational":
                    self.assertEqual(native["design_class"], "human_observational")
                    self.assertEqual(native["model_class"], "human")
                elif label == "human_interventional":
                    self.assertEqual(native["design_class"], "human_interventional")
                else:
                    self.assertEqual(native["design_class"], "animal_in_vivo")

        for label in ("animal", "human_observational", "human_interventional"):
            with self.subTest(composed=label):
                if label == "animal":
                    report, encoded = self.animal_ledger_report, self.animal_ledger_bytes
                else:
                    report, encoded = compose_single(
                        self.raws[label], SCOPE, [{"domain": domain} for domain in DOMAINS],
                        source_id=f"TEST-WAVE26-COMPLETE-{label.upper()}", encode=True,
                        with_biological=True,
                    )
                self.assertLessEqual(len(encoded), ledger_module.MAX_OUTPUT_BYTES)
                self.assertTrue(encoded.endswith(b"\n"))
                parsed = json.loads(encoded, parse_float=Decimal)
                source = parsed["sources"][0]
                self.assertEqual([item["domain"] for item in source["native_domains"]], list(DOMAINS))
                self.assertTrue(all(item["native_gate"]["gate_passed"] for item in source["native_domains"]))
                self.assertTrue(all(item["evidence_status"] == "measured_complete_for_research_evidence" for item in source["native_domains"]))
                self.assertEqual(source["native_research_completeness"]["maximum_positive_claim"], "eligible_for_scoped_human_review")
                self.assertTrue(all(value is False for value in source["native_readiness"].values() if isinstance(value, bool)))
                self.assertTrue(all(value is False for value in parsed["readiness"].values() if isinstance(value, bool)))
                claims = {claim["claim_kind"]: claim for claim in parsed["claims"]}
                self.assertEqual(claims["research_evidence_completeness"]["status"], "eligible_for_scoped_human_review")
                self.assertTrue(claims["research_evidence_completeness"]["claim_supported"])
                self.assertEqual(
                    parsed["resource_usage"]["regenerative_projected_serialized_output_bytes"]["used"],
                    len(encoded),
                )
                self.assertEqual(
                    parsed["resource_usage"]["regenerative_projected_coverage_bytes"]["used"],
                    ledger_module._strict_json_serialized_size(
                        parsed["coverage"], 1, ledger_module._canonical_regenerative_number,
                    ),
                )
                self.assertEqual(claims["biological_or_clinical"]["status"], "blocked_biological_or_clinical_nonclaim")
                self.assertFalse(claims["biological_or_clinical"]["claim_supported"])
                self.assertTrue(all(item["status"] == "satisfied_measured_complete" for item in parsed["coverage"]))
                self.assertEqual(len(parsed["sources"]), 1)
                self.assertEqual(set(source["native_identifier_inventory"]), set(SELECTORS))
                for domain in parsed["sources"][0]["native_domains"]:
                    self.assertEqual(len(domain["native_identifier_statuses"]) > 0, True)

    def test_every_selector_kind_positive_unknown_duplicate_and_domain_rejection(self):
        source = self.animal_ledger_report["sources"][0]
        domain_records = {
            domain["domain"]: domain for domain in source["native_domains"]
        }
        present = {}
        for domain, record in domain_records.items():
            eligible_occurrences = [
                occurrence for occurrence in record["native_identifier_statuses"]
                if "native_identifier_ids" in occurrence and occurrence.get("coverage_eligible")
            ]
            if not eligible_occurrences:
                continue
            for occurrence in eligible_occurrences:
                for kind, ids in occurrence["native_identifier_ids"].items():
                    if ids:
                        present.setdefault(kind, (domain, ids[0], occurrence))
            for kind in ledger_module.REGENERATIVE_SOURCE_LEVEL_SELECTOR_KINDS:
                inventory = record["identifier_inventory"].get(kind, [])
                if inventory:
                    present.setdefault(kind, (domain, inventory[0], eligible_occurrences[0]))
        expected_absent = {
            "implant_ids", "implant_removal_event_ids", "persistent_phase_ids",
            "reinjury_challenge_ids", "pair_ids",
        }
        self.assertEqual(set(SELECTORS) - set(present), expected_absent)
        for kind in SELECTORS:
            if kind in expected_absent:
                continue
            domain, identifier, occurrence = present[kind]
            with self.subTest(kind=kind):
                selectors = {kind: [identifier]}
                binding = None
                for binding_kind in ("observation_ids", "adverse_ids", "wound_disposition_ids", "organism_disposition_ids", "unit_ids"):
                    ids = occurrence["native_identifier_ids"].get(binding_kind)
                    if ids and binding_kind != kind:
                        binding = (binding_kind, ids[0])
                        break
                if binding is not None:
                    selectors[binding[0]] = [binding[1]]
                requirement = canonical_requirement(domain, **selectors)
                coverage = coverage_for([source], requirement)
                self.assertEqual(coverage["status"], "satisfied_measured_complete", (kind, coverage["blocking_codes"]))
                self.assertTrue(any(
                    item["id_kind"] == kind[:-1] and item["id"] == identifier
                    for item in coverage["native_identifier_statuses"]
                ))
                missing = canonical_requirement(domain, **{kind: [identifier + "-UNKNOWN"]})
                missing_coverage = coverage_for([source], missing)
                self.assertEqual(missing_coverage["status"], "blocked_missing")
                self.assertIn(identifier + "-UNKNOWN", missing_coverage["missing_" + kind])

        for kind in SELECTORS:
            with self.subTest(duplicate=kind):
                request = request_for(
                    "TEST-WAVE26-SOURCE", "report.json", self.raws["animal"], SCOPE,
                    [{"domain": empirical.D1, **{kind: ["DUP", "DUP"]}}],
                )
                with self.assertRaisesRegex(ValueError, "unique"):
                    ledger_module._canonical_request(request)

        unique_regen = [
            "sex_ids", "age_or_stage_ids", "exposure_allocation_class_ids", "anatomical_site_ids",
            "cohort_kind_ids", "organism_disposition_ids", "wound_disposition_ids", "disposition_category_ids",
            "withdrawal_event_ids", "support_ids", "persistent_phase_ids", "reinjury_challenge_ids",
            "analysis_status_ids", "flag_ids", "spatial_target_ids", "wound_boundary_ids",
        ]
        for kind in unique_regen:
            with self.subTest(wrong_domain=kind):
                request = request_for(
                    "TEST-WAVE26-SOURCE", "report.json", self.raws["animal"], SCOPE,
                    [{"domain": "clonal_dynamics.model_output", kind: ["TEST-value"]}],
                )
                with self.assertRaises(ValueError):
                    ledger_module._canonical_request(request)
        for kind in ("donor_ids", "founder_ids", "propagule_ids", "frailty_item_ids", "terminal_disposition_unit_ids"):
            with self.subTest(foreign_selector=kind):
                request = request_for(
                    "TEST-WAVE26-SOURCE", "report.json", self.raws["animal"], SCOPE,
                    [{"domain": empirical.D1, kind: ["TEST-value"]}],
                )
                with self.assertRaises(ValueError):
                    ledger_module._canonical_request(request)

    def test_complete_replay_across_processes_hashseed_and_recursive_reordering(self):
        demo_raw = NEW_ARTIFACT.read_bytes()
        self.assertEqual(
            demo_raw,
            empirical.encode_regenerative_repair_empirical(
                empirical.assess_regenerative_repair_empirical_input(reverse_arrays(copy.deepcopy(self.demo_input)))
            ),
        )
        request_document = json.loads(NEW_REQUEST.read_text())
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shutil.copytree(EXAMPLE_DIR, root / "cross_model_safety_ledger")
            normal = root / "normal.json"
            reversed_request = root / "reversed.json"
            normal.write_text(json.dumps(request_document))
            reversed_request.write_text(json.dumps(recursive_reverse(request_document)))
            first = ledger_module.encode_safety_evidence_ledger(ledger_module.compose_safety_evidence_ledger(normal))
            second = ledger_module.encode_safety_evidence_ledger(ledger_module.compose_safety_evidence_ledger(reversed_request))
            self.assertEqual(first, second)
            self.assertEqual(hashlib.sha256(first).hexdigest(), "c4dd99fd85e66a1a17d96a78a6d266131b039d0a879a45f0505c6cd7e43f9602")

            complete_dir = root / "complete"
            complete_dir.mkdir()
            (complete_dir / "animal.json").write_bytes(self.raws["animal"])
            complete_request = request_for(
                "TEST-WAVE26-COMPLETE-ANIMAL", "animal.json", self.raws["animal"], SCOPE,
                [{"domain": domain} for domain in DOMAINS], ledger_id="TEST-WAVE26-REPLAY",
            )
            complete_request_path = complete_dir / "request.json"
            complete_request_path.write_text(json.dumps(complete_request))
            complete_reversed_path = complete_dir / "request-reversed.json"
            complete_reversed_path.write_text(json.dumps(recursive_reverse(complete_request)))
            expected_complete = ledger_module.encode_safety_evidence_ledger(
                ledger_module.compose_safety_evidence_ledger(complete_request_path)
            )
            reordered = ledger_module.encode_safety_evidence_ledger(
                ledger_module.compose_safety_evidence_ledger(complete_reversed_path)
            )
            self.assertEqual(len(reordered), len(expected_complete))
            self.assertEqual(reordered, expected_complete)
            environment = dict(os.environ, PYTHONPATH=str(REPO_ROOT / "src"))
            for seed in ("0", "1"):
                env = dict(environment, PYTHONHASHSEED=seed)
                completed = subprocess.run(
                    [sys.executable, "-B", "-m", "baseevidence.cli", "compose-safety-evidence-ledger", "--request", str(complete_request_path)],
                    cwd=REPO_ROOT, env=env, capture_output=True, check=False,
                )
                self.assertEqual(completed.returncode, 0, completed.stderr.decode())
                self.assertEqual(completed.stdout, expected_complete)

    def test_cli_stdout_file_byte_equality_no_clobber_and_strict_json(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shutil.copytree(EXAMPLE_DIR, root / "cross_model_safety_ledger")
            request_path = root / "demo.json"
            request_path.write_bytes(NEW_REQUEST.read_bytes())
            code, expected, stderr = invoke_cli(["compose-safety-evidence-ledger", "--request", str(request_path)])
            self.assertEqual(code, 0, stderr)
            self.assertEqual(len(expected), 277957)
            self.assertEqual(
                hashlib.sha256(expected).hexdigest(),
                COMPOSED_PINS["regenerative_repair_empirical_ledger_demo.json"],
            )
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
            strict = json.loads(expected, parse_float=Decimal, parse_constant=lambda token: (_ for _ in ()).throw(ValueError(token)))
            self.assertEqual(strict["schema_id"], ledger_module.SCHEMA_ID)
            for token in (b"NaN", b"Infinity", b"-Infinity"):
                self.assertNotIn(token, expected)

    def test_request_artifact_pin_and_format_failures(self):
        artifact = NEW_ARTIFACT.read_bytes()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            def run_case(name, report_bytes, request_override=None, request_bytes=None, expected=None):
                report_path = root / name
                report_path.write_bytes(report_bytes)
                request = request_for(
                    "TEST-WAVE26-SOURCE", name, report_bytes, SCOPE,
                    [{"domain": empirical.D1}],
                ) if request_override is None else request_override
                request_path = root / (name + ".request.json")
                if request_bytes is not None:
                    request_path.write_bytes(request_bytes)
                else:
                    request_path.write_text(json.dumps(request))
                with self.subTest(case=name):
                    if expected is None:
                        with self.assertRaises(ValueError):
                            ledger_module.compose_safety_evidence_ledger(request_path)
                    else:
                        with self.assertRaisesRegex(ValueError, expected):
                            ledger_module.compose_safety_evidence_ledger(request_path)

            run_case("wrong-schema-request.json", artifact, request_override={
                **request_for("S", "wrong-schema-request.json", artifact, SCOPE, [{"domain": empirical.D1}]),
                "schema_id": "baseevidence-cross-model-safety-ledger-input/99",
            }, expected="schema_id")
            run_case("wrong-hash.json", artifact, request_override={
                **request_for("S", "wrong-hash.json", artifact, SCOPE, [{"domain": empirical.D1}]),
                "reports": [{
                    **request_for("S", "wrong-hash.json", artifact, SCOPE, [{"domain": empirical.D1}])["reports"][0],
                    "sha256": "0" * 64,
                }],
            }, expected="SHA-256 mismatch")
            truncated_path = root / "truncated.json"
            truncated_path.write_bytes(artifact[:-1])
            truncated_request = request_for(
                "TEST-WAVE26-SOURCE", "truncated.json", artifact, SCOPE, [{"domain": empirical.D1}],
            )
            truncated_request_path = root / "truncated.json.request.json"
            truncated_request_path.write_text(json.dumps(truncated_request))
            with self.assertRaisesRegex(ValueError, "byte count|bytes|mismatch|size|length"):
                ledger_module.compose_safety_evidence_ledger(truncated_request_path)
            mutated = artifact.replace(b"baseevidence-regenerative-repair-empirical/1", b"baseevidence-regenerative-repair-empirical/9")
            run_case("wrong-report-schema.json", mutated, expected="unsupported|schema")
            run_case("nan.json", b'{"schema_id":"baseevidence-regenerative-repair-empirical/1","x":NaN}\n', expected="finite|NaN|non-finite|JSON")
            run_case("infinity.json", b'{"schema_id":"baseevidence-regenerative-repair-empirical/1","x":Infinity}\n', expected="finite|Infinity|non-finite|JSON")
            run_case("deep.json", (b"[" * 200) + b"0" + (b"]" * 200), expected="nesting|depth|JSON")
            run_case("missing-report-field.json", b'{"scope_id":"x"}\n', expected="missing|field|schema")

        request = request_for("S", "report.json", artifact, SCOPE, [{"domain": empirical.D1}])
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "report.json").write_bytes(artifact)
            request_path = root / "request.json"
            request_path.write_text(json.dumps(request))
            with mock.patch.object(ledger_module, "MAX_REPORT_BYTES", 1000):
                with self.assertRaises(ValueError):
                    ledger_module.compose_safety_evidence_ledger(request_path)
            with mock.patch.object(ledger_module, "MAX_AGGREGATE_REPORT_BYTES", 1000):
                with self.assertRaises(ValueError):
                    ledger_module.compose_safety_evidence_ledger(request_path)
            bad = copy.deepcopy(request)
            del bad["claims"]
            request_path.write_text(json.dumps(bad))
            with self.assertRaises(ValueError):
                ledger_module.compose_safety_evidence_ledger(request_path)

    def test_zero_negative_bound_unknown_synthetic_conflicting_and_adverse_states(self):
        zero_doc = copy.deepcopy(self.human_document)
        zero_obs = zero_doc["observations"][0]
        zero_obs.update(native_value=Decimal(0), detection_status="observed_zero")
        negative_obs = zero_doc["observations"][1]
        negative_obs.update(native_value=Decimal(0), detection_status="negative")
        bound_obs = zero_doc["observations"][2]
        bound_obs.update(native_value=None, lod=Decimal("0.5"), detection_status="below_lod")
        adverse_present = copy.deepcopy(zero_doc["adverse_records"][0]["outcomes"][0])
        adverse_present.update(status="measured_present", finding="TEST-ONLY measured-present adverse outcome; not a harm claim.")
        zero_doc["adverse_records"][0]["outcomes"][0] = adverse_present
        zero_report, zero_raw = native_report(zero_doc)
        self.assertEqual(zero_report["research_completeness"]["evidence_status"], "measured_complete_for_research_evidence")
        requirements = [{"domain": domain} for domain in DOMAINS]
        report = compose_single(
            zero_raw, SCOPE, requirements, source_id="TEST-WAVE26-ZERO-BOUND", encode=False,
        )
        source = report["sources"][0]
        records = []
        for domain in source["native_domains"]:
            records.extend(domain["native_identifier_statuses"])
        by_observation = {}
        for record in records:
            if "native_identifier_ids" not in record:
                continue
            for observation_id in record["native_identifier_ids"].get("observation_ids", []):
                by_observation[observation_id] = record
        self.assertEqual(by_observation[zero_obs["observation_id"]]["status"], "measured_observed_zero_declared")
        self.assertEqual(by_observation[negative_obs["observation_id"]]["status"], "measured_negative_declared")
        self.assertEqual(by_observation[bound_obs["observation_id"]]["status"], "measured_bound_declared")
        self.assertTrue(by_observation[zero_obs["observation_id"]]["coverage_eligible"])
        self.assertTrue(by_observation[negative_obs["observation_id"]]["coverage_eligible"])
        self.assertTrue(by_observation[bound_obs["observation_id"]]["coverage_eligible"])
        self.assertEqual(report["claims"][0]["status"], "eligible_for_scoped_human_review")

        adverse_domain = empirical.D6
        adverse_requirement = canonical_requirement(adverse_domain, adverse_ids=[zero_doc["adverse_records"][0]["adverse_id"]])
        coverage = coverage_for(source_list(report), adverse_requirement)
        self.assertEqual(coverage["status"], "satisfied_measured_complete")
        adverse_status = next(
            item for item in coverage["native_identifier_statuses"]
            if item["id_kind"] == "adverse_id" and item["id"] == zero_doc["adverse_records"][0]["adverse_id"]
        )
        self.assertEqual(adverse_status["status"], "measured_adverse_present_declared")
        self.assertTrue(adverse_status["coverage_eligible"])

        states_doc = copy.deepcopy(self.human_document)
        unknown_obs = states_doc["observations"][0]
        unknown_obs.update(
            status="unknown", status_reason="TEST-ONLY unknown remains unknown",
            native_value=None, detection_status="not_applicable", lod=None, loq=None,
        )
        synthetic_obs = states_doc["observations"][1]
        synthetic_obs["provenance"] = provenance("synthetic")
        mirror_candidates = [
            item for item in states_doc["observations"]
            if item["domain"] == empirical.D7 and item["mirrors_observation_id"] is not None
        ]
        conflicting_obs = mirror_candidates[0]
        conflicting_obs.update(
            status="conflicting", status_reason="TEST-ONLY conflicting mirror",
            native_value=None, detection_status="not_applicable", lod=None, loq=None,
        )
        states_report, states_raw = native_report(states_doc)
        self.assertNotEqual(states_report["research_completeness"]["maximum_positive_claim"], "eligible_for_scoped_human_review")
        composed = compose_single(
            states_raw, SCOPE,
            [
                {"domain": unknown_obs["domain"], "observation_ids": [unknown_obs["observation_id"]]},
                {"domain": synthetic_obs["domain"], "observation_ids": [synthetic_obs["observation_id"]]},
                {"domain": conflicting_obs["domain"], "observation_ids": [conflicting_obs["observation_id"]]},
            ],
            source_id="TEST-WAVE26-STATES", encode=False,
        )
        state_source = composed["sources"][0]
        observations = {}
        for domain in state_source["native_domains"]:
            for occurrence in domain["native_identifier_statuses"]:
                if "native_identifier_ids" not in occurrence:
                    continue
                for observation_id in occurrence["native_identifier_ids"].get("observation_ids", []):
                    observations[observation_id] = occurrence
        self.assertEqual(observations[unknown_obs["observation_id"]]["status"], "unknown")
        self.assertEqual(observations[unknown_obs["observation_id"]]["coverage_status"], "insufficient")
        self.assertFalse(observations[unknown_obs["observation_id"]]["coverage_eligible"])
        self.assertEqual(observations[synthetic_obs["observation_id"]]["status"], "synthetic_declared")
        self.assertEqual(observations[synthetic_obs["observation_id"]]["coverage_status"], "synthetic")
        self.assertEqual(observations[conflicting_obs["observation_id"]]["status"], "conflicting")
        self.assertEqual(observations[conflicting_obs["observation_id"]]["coverage_status"], "insufficient")
        self.assertFalse(composed["claims"][0]["claim_supported"])

    def test_post_removal_persistent_implant_and_mirror_selectors(self):
        removed_doc = make_removed_implant_document(measured_document("human"))
        removed_doc["scope_id"] = SCOPE
        removed_report, removed_raw = native_report(removed_doc)
        self.assertEqual(removed_report["research_completeness"]["maximum_positive_claim"], "eligible_for_scoped_human_review")
        self.assertEqual(removed_report["intervention"]["implant_state"], "removed")
        removal_event = removed_report["withdrawal_design"]["implant_removal_event"]["event_id"]
        support_ids = [item["support_id"] for item in removed_report["withdrawal_design"]["temporary_supports"]]
        withdrawal_event = removed_report["withdrawal_design"]["withdrawal_event_id"]
        unassisted = [
            item for item in removed_report["observations"]
            if item["domain"] == empirical.D7 and item["durability_status"] == "unassisted_post_support_durability"
        ]
        self.assertTrue(unassisted)
        self.assertTrue(all(item["withdrawal_event_id"] == withdrawal_event for item in unassisted))
        self.assertTrue(all(item["persistent_phase_id"] is None for item in unassisted))
        removed_ledger = compose_single(
            removed_raw, SCOPE, [{"domain": empirical.D7}],
            source_id="TEST-WAVE26-REMOVED", encode=False,
        )
        source = removed_ledger["sources"][0]
        record = next(item for item in source["native_domains"] if item["domain"] == empirical.D7)
        unassisted_ids = {item["observation_id"] for item in unassisted}
        matched = [
            occurrence for occurrence in record["native_identifier_statuses"]
            if "native_identifier_ids" in occurrence
            and unassisted_ids & set(occurrence["native_identifier_ids"].get("observation_ids", []))
        ]
        self.assertTrue(matched)
        self.assertTrue(all(occurrence["status"] == "measured_declared" for occurrence in matched))
        requirement = canonical_requirement(
            empirical.D7,
            observation_ids=[unassisted[0]["observation_id"]],
            withdrawal_event_ids=[withdrawal_event],
            support_ids=[support_ids[0]],
            implant_ids=["TEST-implant-1"],
            implant_state_ids=["removed"],
            implant_removal_event_ids=[removal_event],
            durability_status_ids=["unassisted_post_support_durability"],
        )
        coverage = coverage_for(source_list(removed_ledger), requirement)
        self.assertEqual(coverage["status"], "satisfied_measured_complete", coverage["blocking_codes"])
        self.assertTrue(all(
            item["status"] == "measured_declared" for item in coverage["native_identifier_statuses"]
            if item["id_kind"] in {"observation_id", "implant_id", "implant_state_id", "implant_removal_event_id"}
        ))
        self.assertEqual(removed_ledger["claims"][0]["status"], "eligible_for_scoped_human_review")

        persistent_doc = add_persistent_durability(measured_document("human"))
        remove_d7_challenge(persistent_doc, "durability")
        persistent_doc["scope_id"] = SCOPE
        persistent_report, persistent_raw = native_report(persistent_doc)
        persistent_observations = [
            item for item in persistent_report["observations"]
            if item["domain"] == empirical.D7 and item["persistent_phase_id"] == "TEST-persistent-phase"
        ]
        self.assertTrue(persistent_observations)
        self.assertTrue(all(item["persistent_support_ids"] == ["TEST-persistent-implant-support"] for item in persistent_observations))
        persistent_ledger = compose_single(
            persistent_raw, SCOPE,
            [{"domain": empirical.D7, "observation_ids": [persistent_observations[0]["observation_id"]]}],
            source_id="TEST-WAVE26-PERSISTENT", encode=False,
        )
        persistent_source = persistent_ledger["sources"][0]
        persistent_record = next(item for item in persistent_source["native_domains"] if item["domain"] == empirical.D7)
        found = [
            occurrence for occurrence in persistent_record["native_identifier_statuses"]
            if "native_identifier_ids" in occurrence
            and persistent_observations[0]["observation_id"] in occurrence["native_identifier_ids"].get("observation_ids", [])
        ]
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["status"], "measured_declared")
        self.assertTrue(found[0]["coverage_eligible"])
        identifiers = found[0]["native_identifier_ids"]
        self.assertIn("TEST-persistent-implant-support", identifiers["support_ids"])
        self.assertIn("TEST-persistent-phase", identifiers["persistent_phase_ids"])
        self.assertIn("TEST-implant-1", persistent_record["identifier_inventory"]["implant_ids"])
        self.assertIn("persistent", persistent_record["identifier_inventory"]["implant_state_ids"])
        self.assertIn("TEST-explicit-withdrawal-event", identifiers["withdrawal_event_ids"])
        self.assertIn("post_administration_durability_under_persistent_support", identifiers["durability_status_ids"])
        persistent_terminal = next(
            occurrence for occurrence in persistent_record["native_identifier_statuses"]
            if "native_identifier_ids" in occurrence
            and occurrence.get("occurrence_origin") == "native_terminal_disposition"
        )
        terminal_ids = persistent_terminal["native_identifier_ids"]
        self.assertIn("TEST-persistent-implant-support", terminal_ids["support_ids"])
        self.assertIn("TEST-persistent-phase", terminal_ids["persistent_phase_ids"])
        self.assertIn("TEST-explicit-withdrawal-event", terminal_ids["withdrawal_event_ids"])
        removed_source = removed_ledger["sources"][0]
        removed_record = next(item for item in removed_source["native_domains"] if item["domain"] == empirical.D7)
        removed_terminal = next(
            occurrence for occurrence in removed_record["native_identifier_statuses"]
            if "native_identifier_ids" in occurrence
            and occurrence.get("occurrence_origin") == "native_terminal_disposition"
        )
        self.assertIn(support_ids[0], removed_terminal["native_identifier_ids"]["support_ids"])
        self.assertIn(withdrawal_event, removed_terminal["native_identifier_ids"]["withdrawal_event_ids"])
        self.assertIn(removal_event, removed_terminal["native_identifier_ids"]["implant_removal_event_ids"])
        self.assertIn("TEST-implant-1", removed_record["identifier_inventory"]["implant_ids"])
        self.assertIn("removed", removed_record["identifier_inventory"]["implant_state_ids"])

    def test_reinjury_design_binds_terminal_occurrence_without_substitution(self):
        document = copy.deepcopy(self.human_document)
        document["scope_id"] = SCOPE
        document["reinjury_design"] = {
            "challenge_id": "TEST-separate-reinjury",
            "challenge_time": Decimal(6),
            "post_reinjury_times": [Decimal(7), Decimal(8)],
            "final_horizon": Decimal(8),
            "control_scope_ids": ["injured_control"],
            "provenance": provenance("measured"),
            "rationale": "TEST-ONLY separate challenge mirror; it cannot replace post-withdrawal observations.",
        }
        for disposition in document["organism_dispositions"] + document["wound_dispositions"]:
            if disposition["category"] == "completed":
                disposition["event_time"] = Decimal(8)
        report, raw = native_report(document)
        self.assertNotEqual(report["research_completeness"]["maximum_positive_claim"], "eligible_for_scoped_human_review")
        ledger_report = compose_single(
            raw, SCOPE, [{"domain": empirical.D7}],
            source_id="TEST-WAVE26-REINJURY", encode=False,
        )
        self.assertFalse(ledger_report["claims"][0]["claim_supported"])
        source = ledger_report["sources"][0]
        record = next(item for item in source["native_domains"] if item["domain"] == empirical.D7)
        terminal = next(
            occurrence for occurrence in record["native_identifier_statuses"]
            if "native_identifier_ids" in occurrence
            and occurrence.get("occurrence_origin") == "native_terminal_disposition"
        )
        identifiers = terminal["native_identifier_ids"]
        self.assertIn("TEST-separate-reinjury", identifiers["reinjury_challenge_ids"])
        self.assertIn("8", identifiers["disposition_event_time_ids"])
        self.assertIn("7", identifiers["timepoint_ids"])
        self.assertIn("8", identifiers["timepoint_ids"])

    def test_mirrors_and_paired_selector_contract(self):
        source = self.animal_ledger_report["sources"][0]
        mirror_occurrence = None
        for domain in source["native_domains"]:
            for occurrence in domain["native_identifier_statuses"]:
                if not occurrence.get("coverage_eligible") or "native_identifier_ids" not in occurrence:
                    continue
                if occurrence["native_identifier_ids"].get("mirrors_observation_ids"):
                    mirror_occurrence = occurrence
                    break
            if mirror_occurrence:
                break
        self.assertIsNotNone(mirror_occurrence)
        domain = next(
            item["domain"] for item in source["native_domains"]
            if mirror_occurrence in item["native_identifier_statuses"]
        )
        mirror_id = mirror_occurrence["native_identifier_ids"]["mirrors_observation_ids"][0]
        requirement = canonical_requirement(domain, mirrors_observation_ids=[mirror_id])
        coverage = coverage_for(source_list(self.animal_ledger_report), requirement)
        self.assertEqual(coverage["status"], "satisfied_measured_complete", coverage["blocking_codes"])
        self.assertTrue(any(item["id_kind"] == "mirrors_observation_id" and item["id"] == mirror_id for item in coverage["native_identifier_statuses"]))

        paired = paired_human_document()
        paired["scope_id"] = SCOPE
        paired_report, paired_raw = native_report(paired)
        self.assertEqual(paired_report["research_completeness"]["evidence_status"], "measured_complete_for_research_evidence")
        paired_ledger = compose_single(
            paired_raw, SCOPE, [{"domain": domain} for domain in DOMAINS],
            source_id="TEST-WAVE26-PAIRED", encode=False,
        )
        self.assertEqual(paired_ledger["claims"][0]["status"], "eligible_for_scoped_human_review")
        paired_source = paired_ledger["sources"][0]
        pair_ids = [item["pair_id"] for item in paired_report["wound_sites"] if item["pair_id"] is not None]
        self.assertTrue(pair_ids)
        pair_domain_record = paired_source["native_domains"][0]
        self.assertIn(pair_ids[0], pair_domain_record["identifier_inventory"]["pair_ids"])
        pair_coverage = coverage_for([paired_source], canonical_requirement(domain, pair_ids=[pair_ids[0]]))
        self.assertEqual(pair_coverage["status"], "satisfied_measured_complete", pair_coverage["blocking_codes"])
        # paired organism count and control-direction bindings remain native-only
        self.assertEqual(paired_report["allocation_conservation"][0]["assessed_organism_n"] >= 1, True)

    def test_borrowing_controls_endpoints_times_and_cross_source_is_blocked(self):
        source = self.animal_ledger_report["sources"][0]
        d2_record = next(item for item in source["native_domains"] if item["domain"] == empirical.D2)
        occurrences = [
            item for item in d2_record["native_identifier_statuses"]
            if "native_identifier_ids" in item and item.get("coverage_eligible")
        ]
        first = occurrences[0]
        first_obs = first["native_identifier_ids"]["observation_ids"][0]
        first_req = first["native_identifier_ids"]["requirement_ids"][0]
        first_unit = first["native_identifier_ids"]["unit_ids"][0]
        different = next(
            item for item in occurrences
            if item["native_identifier_ids"].get("requirement_ids")
            and first_req not in item["native_identifier_ids"]["requirement_ids"]
        )
        other_req = different["native_identifier_ids"]["requirement_ids"][0]
        different_unit = next(
            item for item in occurrences
            if item["native_identifier_ids"]["unit_ids"][0] != first_unit
        )
        other_unit = different_unit["native_identifier_ids"]["unit_ids"][0]
        different_assay = next(
            item for item in occurrences
            if item["native_identifier_ids"].get("assay_ids")
            and item["native_identifier_ids"]["assay_ids"][0] != first["native_identifier_ids"].get("assay_ids", [None])[0]
        )
        other_assay = different_assay["native_identifier_ids"]["assay_ids"][0]
        arms = source["native_arms"]
        first_arm = next(arm for arm in arms if arm["arm_id"] == first["native_identifier_ids"].get("arm_ids", [None])[0])
        other_arm = next(arm for arm in arms if arm["control_kind"] != first_arm["control_kind"])
        other_control_kind = other_arm["control_kind"]
        for label, selectors in (
            ("other requirement", {"observation_ids": [first_obs], "requirement_ids": [other_req]}),
            ("other observation unit", {"observation_ids": [first_obs], "unit_ids": [other_unit]}),
            ("other assay", {"observation_ids": [first_obs], "assay_ids": [other_assay]}),
            ("other control", {"unit_ids": [first_unit], "control_kind_ids": [other_control_kind]}),
        ):
            with self.subTest(label=label):
                coverage = coverage_for(source_list(self.animal_ledger_report), canonical_requirement(empirical.D2, **selectors))
                self.assertEqual(coverage["status"], "blocked_missing")
                self.assertIn("regenerative_repair_joint_occurrence_gap", coverage["blocking_codes"])
        # different source never contributes IDs or gates to a requirement
        other_source = compose_single(
            self.raws["human_observational"], SCOPE, [{"domain": empirical.D2}],
            source_id="TEST-WAVE26-OTHER", encode=False,
        )
        other_source_contribution = other_source["sources"][0]
        human_stratum = next(item["stratum_id"] for item in self.reports["human_observational"]["strata"])
        animal_design = self.reports["animal"]["design_class"]
        cross_coverage = coverage_for(
            [self.animal_ledger_report["sources"][0], other_source_contribution],
            canonical_requirement(empirical.D2, design_class_ids=[animal_design], stratum_ids=[human_stratum]),
        )
        self.assertIn(cross_coverage["status"], ("blocked_missing", "blocked_ambiguous"))
        self.assertFalse(cross_coverage["status"].startswith("satisfied"))
        if cross_coverage["status"] == "blocked_missing":
            self.assertIn("regenerative_repair_joint_occurrence_gap", cross_coverage["blocking_codes"])
        # direct multi-source request also refuses cross-source whole-occurrence stitching
        with mock.patch.object(ledger_module, "MAX_REGENERATIVE_ADAPTER_SERIALIZED_BYTES", 128_000_000), \
                mock.patch.object(ledger_module, "MAX_OUTPUT_BYTES", 128_000_000):
            multi = compose_documents(
                [("animal", self.raws["animal"], SCOPE), ("human", self.raws["human_observational"], SCOPE)],
                [{"domain": empirical.D2, "design_class_ids": [animal_design], "stratum_ids": [human_stratum]}],
                source_ids=["TEST-WAVE26-A", "TEST-WAVE26-H"],
            )
        self.assertIn(multi["coverage"][0]["status"], ("blocked_missing", "blocked_ambiguous"))
        self.assertFalse(multi["coverage"][0]["status"].startswith("satisfied"))
        if multi["coverage"][0]["status"] == "blocked_missing":
            self.assertIn("regenerative_repair_joint_occurrence_gap", multi["coverage"][0]["blocking_codes"])

    def test_duplicate_inputs_and_native_validation_failures(self):
        duplicate_doc = copy.deepcopy(self.human_document)
        duplicate_doc["observations"].append(copy.deepcopy(duplicate_doc["observations"][0]))
        with self.assertRaisesRegex(ValueError, "duplicate observation_id"):
            empirical.assess_regenerative_repair_empirical_input(duplicate_doc)

        duplicate_report = copy.deepcopy(self.reports["human_interventional"])
        duplicate_report["observations"].append(copy.deepcopy(duplicate_report["observations"][0]))
        duplicate_report["observation_assessments"].append(copy.deepcopy(duplicate_report["observation_assessments"][0]))
        duplicate_raw = empirical._canonical_json(duplicate_report)
        with self.assertRaises(ValueError):
            compose_single(duplicate_raw, SCOPE, [{"domain": empirical.D1}], source_id="TEST-WAVE26-DUP")

        missing_doc = copy.deepcopy(self.human_document)
        del missing_doc["intervention"]
        with self.assertRaises(ValueError):
            empirical.assess_regenerative_repair_empirical_input(missing_doc)
        missing_report = copy.deepcopy(self.reports["human_interventional"])
        del missing_report["intervention"]
        missing_raw = empirical._canonical_json(missing_report)
        with self.assertRaises(ValueError):
            compose_single(missing_raw, SCOPE, [{"domain": empirical.D1}], source_id="TEST-WAVE26-MISSING")

        relabel = copy.deepcopy(self.human_document)
        relabel["design_class"] = "human_observational"
        with self.assertRaisesRegex(ValueError, "human observational|exposure/allocation/design identity"):
            empirical.assess_regenerative_repair_empirical_input(relabel)
        relabel_report = copy.deepcopy(self.reports["human_interventional"])
        relabel_report["design_class"] = "human_observational"
        relabel_raw = empirical._canonical_json(relabel_report)
        with self.assertRaises(ValueError):
            compose_single(relabel_raw, SCOPE, [{"domain": empirical.D1}], source_id="TEST-WAVE26-RELABEL")

        invalid_request = request_for(
            "TEST-WAVE26-SOURCE", "report.json", self.raws["animal"], SCOPE,
            [{"domain": empirical.D1, "unknown_selector_ids": ["x"]}],
        )
        with self.assertRaises(ValueError):
            ledger_module._canonical_request(invalid_request)

        # all-N/A or zero denominator must not satisfy measured coverage
        na_doc = copy.deepcopy(self.human_document)
        observation = na_doc["observations"][0]
        observation.update(
            status="unknown", status_reason="TEST-ONLY all-N/A unknown",
            native_value=None, detection_status="not_applicable", lod=None, loq=None,
        )
        na_report, na_raw = native_report(na_doc)
        self.assertNotEqual(na_report["research_completeness"]["maximum_positive_claim"], "eligible_for_scoped_human_review")
        na_ledger = compose_single(
            na_raw, SCOPE,
            [{"domain": observation["domain"], "observation_ids": [observation["observation_id"]]}],
            source_id="TEST-WAVE26-NA", encode=False,
        )
        self.assertIn(na_ledger["claims"][0]["status"], ("blocked_missing", "blocked_unevaluable", "blocked_insufficient"))
        self.assertFalse(na_ledger["claims"][0]["claim_supported"])

        zero_denom = copy.deepcopy(self.human_document)
        zero_denom["adverse_records"][0]["native_ascertainment_denominator"] = 0
        zero_denom_report, zero_denom_raw = native_report(zero_denom)
        self.assertNotEqual(zero_denom_report["research_completeness"]["maximum_positive_claim"], "eligible_for_scoped_human_review")
        zero_denom_ledger = compose_single(
            zero_denom_raw, SCOPE, [{"domain": empirical.D6}],
            source_id="TEST-WAVE26-ZERO-DENOM", encode=False,
        )
        self.assertFalse(zero_denom_ledger["claims"][0]["claim_supported"])

    def test_preflight_caps_and_aggregate_caps_charge_before_materialization(self):
        raw = NEW_ARTIFACT.read_bytes()
        parsed = ledger_module._parse_report_json(raw, "TEST-WAVE26-PREFLIGHT")
        pin = {
            "path": "regenerative_repair_empirical.json",
            "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest(),
        }
        scope_id = parsed["scope_id"]
        with self.assertRaisesRegex(ValueError, "json_nodes exceeds"):
            with mock.patch.object(ledger_module, "MAX_REGENERATIVE_JSON_NODES", 0):
                ledger_module._adapt_regenerative_repair_empirical(
                    "TEST-WAVE26-PREFLIGHT", parsed, pin, scope_id, _preflight_only=True,
                )
        with self.assertRaisesRegex(ValueError, "source_bytes exceeds"):
            with mock.patch.object(ledger_module, "MAX_REGENERATIVE_SOURCE_BYTES", 0):
                ledger_module._adapt_regenerative_repair_empirical(
                    "TEST-WAVE26-PREFLIGHT", parsed, pin, scope_id, _preflight_only=True,
                )
        with mock.patch.object(ledger_module, "_empirical_domain", side_effect=AssertionError("materialized")):
            with self.assertRaisesRegex(ValueError, "serialized lower bound exceeds"):
                with mock.patch.object(ledger_module, "MAX_REGENERATIVE_ADAPTER_SERIALIZED_BYTES", 0):
                    ledger_module._adapt_regenerative_repair_empirical(
                        "TEST-WAVE26-PREFLIGHT", parsed, pin, scope_id,
                    )
        plan = ledger_module._adapt_regenerative_repair_empirical(
            "TEST-WAVE26-PREFLIGHT", parsed, pin, scope_id, _preflight_only=True,
        )
        usage = plan["resource_usage"]
        expected_keys = {
            "source_bytes", "json_nodes", "json_nesting", "json_string_bytes",
            "candidate_scopes", "occurrences", "comparisons", "unit_components",
            "sites_wounds", "cohorts_strata", "modality_batch_qc", "schedules_terminal",
            "support_withdrawal_episodes", "mirrors", "analysis_denominators",
            "preflight_status_records", "preflight_status_work",
            "serialized_lower_bound_bytes",
        }
        self.assertEqual(set(usage), expected_keys)
        self.assertTrue(all(
            item.get("charged_before_occurrence_materialization")
            or item.get("charged_before_status_materialization")
            for item in usage.values()
        ))
        self.assertTrue(usage["serialized_lower_bound_bytes"]["conservative_lower_bound"])
        capped_usage = {
            **usage,
            "preflight_status_records": {**usage["preflight_status_records"], "used": 5},
        }
        with mock.patch.object(ledger_module, "MAX_REGENERATIVE_ADAPTER_STATUS_RECORDS", 4):
            with self.assertRaisesRegex(ValueError, "aggregate regenerative-repair adapter status records exceed"):
                ledger_module._enforce_regenerative_aggregate_preflight([capped_usage])
        with mock.patch.object(ledger_module, "MAX_REGENERATIVE_JSON_NODES", usage["json_nodes"]["used"] - 1):
            with self.assertRaisesRegex(ValueError, "aggregate regenerative-repair adapter json_nodes exceeds"):
                ledger_module._enforce_regenerative_aggregate_preflight([usage])
        with mock.patch.object(ledger_module, "MAX_REGENERATIVE_SELECTOR_OCCURRENCES", 0):
            with self.assertRaisesRegex(ValueError, "selector occurrence work exceeds"):
                coverage_for(
                    [self.animal_ledger_report["sources"][0]],
                    canonical_requirement(empirical.D2, observation_ids=[self.reports["animal"]["observations"][0]["observation_id"]]),
                )

    def test_audit_security_raw_lifecycle_cap_rejects_before_validation_and_planning(self):
        parsed = ledger_module._parse_report_json(self.raws["animal"], "cap-probe")
        pin = {
            "path": "report.json",
            "bytes": len(self.raws["animal"]),
            "sha256": hashlib.sha256(self.raws["animal"]).hexdigest(),
        }
        for count in (1024, 4096):
            document = copy.deepcopy(parsed)
            base_support = document["withdrawal_design"]["temporary_supports"][0]
            document["withdrawal_design"]["temporary_supports"] = [
                {**base_support, "support_id": f"TEST-raw-support-{index}"}
                for index in range(count - 1)
            ]
            with mock.patch.object(
                ledger_module, "_validate_regenerative_repair_empirical_report",
                side_effect=AssertionError("native validation must not run for raw lifecycle overflow"),
            ), mock.patch.object(
                ledger_module, "_strict_json_serialized_size",
                side_effect=AssertionError("preflight sizing must not run for raw lifecycle overflow"),
            ), mock.patch.object(
                ledger_module, "_regenerative_source_result",
                side_effect=AssertionError("domain planning/materialization must not run"),
            ):
                with self.assertRaisesRegex(ValueError, "lifecycle items exceed"):
                    ledger_module._adapt_regenerative_repair_empirical(
                        "TEST-WAVE26-CAP", document, pin, SCOPE, _preflight_only=True,
                    )
        raw_1024 = empirical._canonical_json(document)
        self.assertGreater(len(raw_1024), 0)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "report.json").write_bytes(raw_1024)
            request = request_for(
                "TEST-WAVE26-CAP", "report.json", raw_1024, SCOPE,
                [{"domain": empirical.D1}],
            )
            request_path = root / "request.json"
            request_path.write_text(json.dumps(request))
            completed = subprocess.run(
                [sys.executable, "-B", "-m", "baseevidence.cli", "compose-safety-evidence-ledger",
                 "--request", str(request_path)],
                cwd=REPO_ROOT, env=dict(os.environ, PYTHONPATH=str(REPO_ROOT / "src")),
                capture_output=True, check=False,
            )
            self.assertEqual(completed.returncode, 2)
            self.assertEqual(completed.stdout, b"")
            self.assertNotIn(b"Traceback", completed.stderr)
            self.assertIn(b"lifecycle items exceed", completed.stderr)

    def test_audit_security_projection_rejects_32_claim_unit_expansion_before_coverage(self):
        parsed = ledger_module._parse_report_json(self.raws["animal"], "projection-probe")
        units = sorted({item["organism_id"] for item in parsed["organisms"]})
        self.assertEqual(len(units), 22)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "report.json").write_bytes(self.raws["animal"])
            claims = [{
                "claim_id": f"TEST-WAVE26-CLAIM-{index}",
                "claim_kind": "research_evidence_completeness",
                "scope_id": SCOPE,
                "requirements": [{"domain": empirical.D7, "unit_ids": units}],
            } for index in range(32)]
            request = {
                "schema_id": ledger_module.INPUT_SCHEMA_ID,
                "ledger_id": "TEST-WAVE26-PROJECTION",
                "reports": [{
                    "source_id": "TEST-WAVE26-ANIMAL",
                    "path": "report.json",
                    "bytes": len(self.raws["animal"]),
                    "sha256": hashlib.sha256(self.raws["animal"]).hexdigest(),
                    "scope_id": SCOPE,
                }],
                "claims": claims,
            }
            request_path = root / "request.json"
            request_path.write_text(json.dumps(request))
            with mock.patch.object(
                ledger_module, "_coverage_for_requirement",
                side_effect=AssertionError("coverage expansion must not be entered"),
            ):
                with self.assertRaisesRegex(ValueError, "projected serialized output exceeds"):
                    ledger_module.compose_safety_evidence_ledger(request_path)
    def test_audit_strict_serialized_size_matches_encoder_for_unicode_and_deep_nesting(self):
        sample = {
            "β": ["Δ漢字🙂", Decimal("1.250"), None, True, False],
            "z": {"nested": [{"a": "é" * 5}, [], {}]},
        }
        encoded = ledger_module._encode_exposure_aware(sample, ledger_module._canonical_regenerative_number)
        self.assertEqual(
            ledger_module._strict_json_serialized_size(
                sample, 0, ledger_module._canonical_regenerative_number,
            ) + 1,
            len(encoded),
        )
        deep = "Δ漢字🙂"
        for index in range(40):
            deep = {f"level-{index}": [deep]}
        encoded_deep = ledger_module._encode_exposure_aware(deep, ledger_module._canonical_regenerative_number)
        self.assertEqual(
            ledger_module._strict_json_serialized_size(
                deep, 0, ledger_module._canonical_regenerative_number,
            ) + 1,
            len(encoded_deep),
        )

        unicode_document = copy.deepcopy(self.human_document)
        unicode_document["scope_id"] = SCOPE
        unicode_document["provenance"]["source_description"] = "Δ漢字🙂" * 20
        unicode_report, unicode_raw = native_report(unicode_document)
        self.assertEqual(unicode_report["research_completeness"]["maximum_positive_claim"], "eligible_for_scoped_human_review")
        parsed = ledger_module._parse_report_json(unicode_raw, "unicode-probe")
        pin = {"path": "report.json", "bytes": len(unicode_raw), "sha256": hashlib.sha256(unicode_raw).hexdigest()}
        plan = ledger_module._adapt_regenerative_repair_empirical(
            "TEST-WAVE26-UNICODE", parsed, pin, SCOPE, _preflight_only=True,
        )
        bound = plan["resource_usage"]["serialized_lower_bound_bytes"]["used"]
        self.assertTrue(plan["resource_usage"]["serialized_lower_bound_bytes"]["strict_non_underestimating"])
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "report.json").write_bytes(unicode_raw)
            request = request_for(
                "TEST-WAVE26-UNICODE", "report.json", unicode_raw, SCOPE,
                [{"domain": domain} for domain in DOMAINS],
            )
            request_path = root / "request.json"
            request_path.write_text(json.dumps(request))
            composed = ledger_module.encode_safety_evidence_ledger(
                ledger_module.compose_safety_evidence_ledger(request_path)
            )
        self.assertGreaterEqual(bound, len(composed))

    def test_audit_malformed_source_and_request_types_fail_cleanly_direct_and_cli(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            report_bad = b"[]\n"
            (root / "report.json").write_bytes(report_bad)
            request = request_for(
                "TEST-WAVE26-LIST", "report.json", report_bad, SCOPE,
                [{"domain": empirical.D1}],
            )
            request_path = root / "request.json"
            request_path.write_text(json.dumps(request))
            with self.assertRaisesRegex(ValueError, "must be a JSON object"):
                ledger_module.compose_safety_evidence_ledger(request_path)
            completed = subprocess.run(
                [sys.executable, "-B", "-m", "baseevidence.cli", "compose-safety-evidence-ledger",
                 "--request", str(request_path)],
                cwd=REPO_ROOT, env=dict(os.environ, PYTHONPATH=str(REPO_ROOT / "src")),
                capture_output=True, check=False,
            )
            self.assertEqual(completed.returncode, 2)
            self.assertEqual(completed.stdout, b"")
            self.assertNotIn(b"Traceback", completed.stderr)

            request_list = root / "request-list.json"
            request_list.write_bytes(b"[]\n")
            with self.assertRaisesRegex(ValueError, "must be an object"):
                ledger_module.compose_safety_evidence_ledger(request_list)
            completed = subprocess.run(
                [sys.executable, "-B", "-m", "baseevidence.cli", "compose-safety-evidence-ledger",
                 "--request", str(request_list)],
                cwd=REPO_ROOT, env=dict(os.environ, PYTHONPATH=str(REPO_ROOT / "src")),
                capture_output=True, check=False,
            )
            self.assertEqual(completed.returncode, 2)
            self.assertEqual(completed.stdout, b"")
            self.assertNotIn(b"Traceback", completed.stderr)

            parsed = ledger_module._parse_report_json(self.raws["animal"], "type-probe")
            malformed = copy.deepcopy(parsed)
            malformed["organisms"] = 5
            malformed_raw = empirical._canonical_json(malformed)
            (root / "malformed.json").write_bytes(malformed_raw)
            pin = {"path": "malformed.json", "bytes": len(malformed_raw), "sha256": hashlib.sha256(malformed_raw).hexdigest()}
            with self.assertRaisesRegex(ValueError, "malformed"):
                ledger_module._adapt_regenerative_repair_empirical(
                    "TEST-WAVE26-MALFORMED", malformed, pin, SCOPE, _preflight_only=True,
                )
            malformed_request = request_for(
                "TEST-WAVE26-MALFORMED", "malformed.json", malformed_raw, SCOPE,
                [{"domain": empirical.D1}],
            )
            malformed_request_path = root / "malformed-request.json"
            malformed_request_path.write_text(json.dumps(malformed_request))
            completed = subprocess.run(
                [sys.executable, "-B", "-m", "baseevidence.cli", "compose-safety-evidence-ledger",
                 "--request", str(malformed_request_path)],
                cwd=REPO_ROOT, env=dict(os.environ, PYTHONPATH=str(REPO_ROOT / "src")),
                capture_output=True, check=False,
            )
            self.assertEqual(completed.returncode, 2)
            self.assertEqual(completed.stdout, b"")
            self.assertNotIn(b"Traceback", completed.stderr)
            self.assertIn(b"malformed", completed.stderr)

    def test_audit_semantic_observation_adverse_terminal_conjunction_and_pointer_attribution(self):
        source = self.animal_ledger_report["sources"][0]
        domain_records = {item["domain"]: item for item in source["native_domains"]}
        eligible = {
            domain: [
                item for item in record["native_identifier_statuses"]
                if "native_identifier_ids" in item and item.get("coverage_eligible")
            ]
            for domain, record in domain_records.items()
        }

        observation = next(
            item for item in eligible[empirical.D1]
            if item["native_identifier_ids"].get("observation_ids")
            and item["native_identifier_ids"].get("organism_disposition_ids")
            and item["native_identifier_ids"].get("wound_disposition_ids")
        )
        ids = observation["native_identifier_ids"]
        requirement = canonical_requirement(
            empirical.D1,
            observation_ids=[ids["observation_ids"][0]],
            organism_disposition_ids=[ids["organism_disposition_ids"][0]],
            wound_disposition_ids=[ids["wound_disposition_ids"][0]],
            disposition_category_ids=[ids["disposition_category_ids"][0]],
            disposition_event_time_ids=[ids["disposition_event_time_ids"][0]],
        )
        coverage = coverage_for([source], requirement)
        self.assertEqual(coverage["status"], "satisfied_measured_complete", coverage["blocking_codes"])
        kinds = {item["id_kind"] for item in coverage["native_identifier_statuses"]}
        self.assertTrue({
            "observation_id", "organism_disposition_id", "wound_disposition_id",
            "disposition_category_id", "disposition_event_time_id",
        } <= kinds)

        adverse = next(
            item for item in eligible[empirical.D6]
            if item["native_identifier_ids"].get("adverse_ids")
            and item["native_identifier_ids"].get("organism_disposition_ids")
            and item["native_identifier_ids"].get("wound_disposition_ids")
        )
        adverse_ids = adverse["native_identifier_ids"]
        adverse_requirement = canonical_requirement(
            empirical.D6,
            adverse_ids=[adverse_ids["adverse_ids"][0]],
            organism_disposition_ids=[adverse_ids["organism_disposition_ids"][0]],
            wound_disposition_ids=[adverse_ids["wound_disposition_ids"][0]],
            disposition_category_ids=[adverse_ids["disposition_category_ids"][0]],
            disposition_event_time_ids=[adverse_ids["disposition_event_time_ids"][0]],
        )
        adverse_coverage = coverage_for([source], adverse_requirement)
        self.assertEqual(adverse_coverage["status"], "satisfied_measured_complete", adverse_coverage["blocking_codes"])

        terminal = next(
            item for item in eligible[empirical.D7]
            if item.get("occurrence_origin") == "native_terminal_disposition"
            and item["native_identifier_ids"].get("withdrawal_event_ids")
            and item["native_identifier_ids"].get("support_ids")
        )
        terminal_ids = terminal["native_identifier_ids"]
        terminal_selectors = {
            "organism_disposition_ids": [terminal_ids["organism_disposition_ids"][0]],
            "wound_disposition_ids": [terminal_ids["wound_disposition_ids"][0]],
            "disposition_category_ids": [terminal_ids["disposition_category_ids"][0]],
            "disposition_event_time_ids": [terminal_ids["disposition_event_time_ids"][0]],
            "withdrawal_event_ids": [terminal_ids["withdrawal_event_ids"][0]],
            "support_ids": [terminal_ids["support_ids"][0]],
        }
        for mirror_kind in (
            "mirrors_requirement_ids", "mirrors_assay_ids", "mirrors_qc_ids",
            "mirrors_observation_ids", "mirrors_adverse_ids",
        ):
            if terminal_ids.get(mirror_kind):
                terminal_selectors[mirror_kind] = [terminal_ids[mirror_kind][0]]
        terminal_requirement = canonical_requirement(empirical.D7, **terminal_selectors)
        terminal_coverage = coverage_for([source], terminal_requirement)
        self.assertEqual(terminal_coverage["status"], "satisfied_measured_complete", terminal_coverage["blocking_codes"])
        terminal_kinds = {item["id_kind"] for item in terminal_coverage["native_identifier_statuses"]}
        self.assertTrue({
            "organism_disposition_id", "wound_disposition_id", "disposition_category_id",
            "disposition_event_time_id", "withdrawal_event_id", "support_id",
        } <= terminal_kinds)
        self.assertTrue({
            "mirrors_requirement_id", "mirrors_assay_id", "mirrors_qc_id",
            "mirrors_observation_id", "mirrors_adverse_id",
        } <= terminal_kinds)

        repeated_kinds = ("analysis_status_ids", "analysis_inclusion_status_ids", "role_ids", "provenance_kind_ids")
        for kind in repeated_kinds:
            candidates = []
            for domain, records in eligible.items():
                domain_record = domain_records[domain]
                pointer_table = domain_record["native_identifier_pointers"].get(kind, {})
                for item in records:
                    ids = item["native_identifier_ids"].get(kind, [])
                    if not ids:
                        continue
                    identifier = ids[0]
                    pointer = item.get("native_identifier_pointer_overrides", {}).get(kind, {}).get(
                        identifier, pointer_table.get(identifier, item.get("json_pointer")),
                    )
                    candidates.append((domain, item, identifier, pointer))
            pair = None
            for first in candidates:
                for second in candidates:
                    if first[2] == second[2] and first[3] != second[3]:
                        pair = (first, second)
                        break
                if pair:
                    break
            self.assertIsNotNone(pair, kind)
            for domain, item, identifier, pointer in pair:
                bindings = {}
                for binding_kind in ("observation_ids", "adverse_ids", "wound_disposition_ids", "organism_disposition_ids", "unit_ids"):
                    binding_ids = item["native_identifier_ids"].get(binding_kind)
                    if binding_ids and binding_kind != kind:
                        bindings[binding_kind] = [binding_ids[0]]
                        break
                self.assertTrue(bindings, kind)
                requirement = canonical_requirement(domain, **{kind: [identifier]}, **bindings)
                coverage = coverage_for([source], requirement)
                self.assertEqual(coverage["status"], "satisfied_measured_complete", (kind, coverage["blocking_codes"]))
                status = next(
                    entry for entry in coverage["native_identifier_statuses"]
                    if entry["id_kind"] == kind[:-1] and entry["id"] == identifier
                )
                self.assertEqual(status["json_pointer"], pointer)

        first_obs_domain = empirical.D1
        observations = [
            item for item in eligible[first_obs_domain]
            if item["native_identifier_ids"].get("observation_ids")
            and item["native_identifier_ids"].get("organism_disposition_ids")
        ]
        left, right = observations[0], next(
            item for item in observations
            if item["native_identifier_ids"]["organism_disposition_ids"][0]
            != observations[0]["native_identifier_ids"]["organism_disposition_ids"][0]
        )
        negative = canonical_requirement(
            first_obs_domain,
            observation_ids=[left["native_identifier_ids"]["observation_ids"][0]],
            organism_disposition_ids=[right["native_identifier_ids"]["organism_disposition_ids"][0]],
        )
        negative_coverage = coverage_for([source], negative)
        self.assertEqual(negative_coverage["status"], "blocked_missing")
        self.assertIn("regenerative_repair_joint_occurrence_gap", negative_coverage["blocking_codes"])

        withdraw_negative = canonical_requirement(
            first_obs_domain,
            observation_ids=[left["native_identifier_ids"]["observation_ids"][0]],
            withdrawal_event_ids=[terminal_ids["withdrawal_event_ids"][0]],
        )
        withdraw_negative_coverage = coverage_for([source], withdraw_negative)
        self.assertEqual(withdraw_negative_coverage["status"], "blocked_missing")
        self.assertIn("regenerative_repair_joint_occurrence_gap", withdraw_negative_coverage["blocking_codes"])

        pointer_source = ledger_module._parse_report_json(self.raws["animal"], "pointer-probe")
        del pointer_source  # parsed shape sanity only; source pointers are checked above

    def test_audit_projection_exact_coverage_record_and_variants(self):
        report = self.animal_ledger_report
        coverage_size = ledger_module._strict_json_serialized_size(
            report["coverage"], 1, ledger_module._canonical_regenerative_number,
        )
        self.assertEqual(
            report["resource_usage"]["regenerative_projected_coverage_bytes"]["used"],
            coverage_size,
        )
        self.assertEqual(
            report["resource_usage"]["regenerative_projected_serialized_output_bytes"]["used"],
            len(self.animal_ledger_bytes),
        )

        source = report["sources"][0]
        d2_record = next(item for item in source["native_domains"] if item["domain"] == empirical.D2)
        observation_id = next(
            item["native_identifier_ids"]["observation_ids"][0]
            for item in d2_record["native_identifier_statuses"]
            if "native_identifier_ids" in item
            and item.get("coverage_eligible")
            and item["native_identifier_ids"].get("observation_ids")
        )
        partial_report, partial_encoded = compose_single(
            self.raws["animal"], SCOPE,
            [{
                "domain": empirical.D2,
                "observation_ids": [observation_id, "TEST-MISSING-OBSERVATION"],
            }],
            source_id="TEST-WAVE26-PARTIAL", encode=True,
        )
        self.assertEqual(
            partial_report["resource_usage"]["regenerative_projected_serialized_output_bytes"]["used"],
            len(partial_encoded),
        )
        self.assertEqual(
            partial_report["resource_usage"]["regenerative_projected_coverage_bytes"]["used"],
            ledger_module._strict_json_serialized_size(
                partial_report["coverage"], 1, ledger_module._canonical_regenerative_number,
            ),
        )
        self.assertIn("TEST-MISSING-OBSERVATION", partial_report["coverage"][0]["missing_observation_ids"])

        demo_raw = NEW_ARTIFACT.read_bytes()
        demo_scope = json.loads(demo_raw)["scope_id"]
        ambiguous_report, ambiguous_encoded = compose_documents(
            [("demo-a", demo_raw, demo_scope), ("demo-b", demo_raw, demo_scope)],
            [{"domain": empirical.D1}],
            source_ids=["TEST-WAVE26-DEMO-A", "TEST-WAVE26-DEMO-B"],
            encode=True,
        )
        self.assertEqual(
            ambiguous_report["resource_usage"]["regenerative_projected_serialized_output_bytes"]["used"],
            len(ambiguous_encoded),
        )
        self.assertEqual(
            ambiguous_report["resource_usage"]["regenerative_projected_coverage_bytes"]["used"],
            ledger_module._strict_json_serialized_size(
                ambiguous_report["coverage"], 1, ledger_module._canonical_regenerative_number,
            ),
        )
        self.assertIn("ambiguous", ambiguous_report["coverage"][0]["status"])

        huge_requirement = {"domain": empirical.D7}
        for kind in SELECTORS:
            huge_requirement[kind] = [
                f"MISSING-{kind}-{index:03d}-" + ("x" * 150)
                for index in range(256)
            ]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "report.json").write_bytes(self.raws["animal"])
            request = request_for(
                "TEST-WAVE26-HUGE-MISSING", "report.json", self.raws["animal"], SCOPE,
                [huge_requirement],
            )
            request_path = root / "request.json"
            request_path.write_text(json.dumps(request))
            self.assertGreater(request_path.stat().st_size, 3_000_000)
            with mock.patch.object(
                ledger_module, "_coverage_for_requirement",
                side_effect=AssertionError("heavy coverage expansion must not be entered"),
            ):
                with self.assertRaisesRegex(ValueError, "projected serialized output exceeds"):
                    ledger_module.compose_safety_evidence_ledger(request_path)

    def test_audit_mixed_legacy_regenerative_projection_accounting(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            shutil.copytree(EXAMPLE_DIR, root / "cross_model_safety_ledger")
            longevity_path = root / "cross_model_safety_ledger" / "longevity_aging_empirical.json"
            regen_path = root / "cross_model_safety_ledger" / "regenerative_repair_empirical.json"
            longevity_raw = longevity_path.read_bytes()
            regen_raw = regen_path.read_bytes()
            longevity_doc = json.loads(longevity_raw)
            regen_doc = json.loads(regen_raw)
            request = {
                "schema_id": ledger_module.INPUT_SCHEMA_ID,
                "ledger_id": "TEST-WAVE26-MIXED",
                "reports": [
                    {
                        "source_id": "TEST-WAVE26-LEGACY",
                        "path": "cross_model_safety_ledger/longevity_aging_empirical.json",
                        "bytes": len(longevity_raw),
                        "sha256": hashlib.sha256(longevity_raw).hexdigest(),
                        "scope_id": longevity_doc["scope_id"],
                    },
                    {
                        "source_id": "TEST-WAVE26-REGEN",
                        "path": "cross_model_safety_ledger/regenerative_repair_empirical.json",
                        "bytes": len(regen_raw),
                        "sha256": hashlib.sha256(regen_raw).hexdigest(),
                        "scope_id": regen_doc["scope_id"],
                    },
                ],
                "claims": [
                    {
                        "claim_id": "TEST-WAVE26-LEGACY-CLAIM",
                        "claim_kind": "research_evidence_completeness",
                        "scope_id": longevity_doc["scope_id"],
                        "requirements": [{"domain": next(iter(longevity_doc["evidence_gates"]))}],
                    },
                    {
                        "claim_id": "TEST-WAVE26-REGEN-CLAIM",
                        "claim_kind": "research_evidence_completeness",
                        "scope_id": regen_doc["scope_id"],
                        "requirements": [{
                            "domain": ledger_module.REGENERATIVE_REPAIR_EMPIRICAL_DOMAINS[
                                "macroscopic_wound_closure_and_epithelial_coverage"
                            ],
                        }],
                    },
                ],
            }
            request_path = root / "request.json"
            request_path.write_text(json.dumps(request))
            report = ledger_module.compose_safety_evidence_ledger(request_path)
            encoded = ledger_module.encode_safety_evidence_ledger(report)
            self.assertEqual(
                report["resource_usage"]["regenerative_projected_serialized_output_bytes"]["used"],
                len(encoded),
            )
            self.assertEqual(
                report["resource_usage"]["regenerative_projected_coverage_bytes"]["used"],
                ledger_module._strict_json_serialized_size(
                    report["coverage"], 1, ledger_module._canonical_regenerative_number,
                ),
            )
            self.assertGreater(
                ledger_module._strict_json_serialized_size(
                    report["sources"][0], 2, ledger_module._canonical_regenerative_number,
                ),
                len(longevity_raw),
            )
            with mock.patch.object(ledger_module, "MAX_OUTPUT_BYTES", len(encoded) - 1000):
                with mock.patch.object(
                    ledger_module, "_coverage_for_requirement",
                    side_effect=AssertionError("heavy coverage expansion must not be entered"),
                ):
                    with self.assertRaisesRegex(ValueError, "projected serialized output exceeds"):
                        ledger_module.compose_safety_evidence_ledger(request_path)

    def test_audit_lifecycle_replication_work_cap_rejects_before_contexts(self):
        parsed = ledger_module._parse_report_json(self.raws["animal"], "replication-probe")
        document = copy.deepcopy(parsed)
        base_support = document["withdrawal_design"]["temporary_supports"][0]
        document["withdrawal_design"]["temporary_supports"] = [
            {**base_support, "support_id": f"TEST-replication-support-{index:03d}"}
            for index in range(500)
        ]
        pin = {
            "path": "report.json",
            "bytes": len(self.raws["animal"]),
            "sha256": hashlib.sha256(self.raws["animal"]).hexdigest(),
        }
        with mock.patch.object(
            ledger_module, "_validate_regenerative_repair_empirical_report",
            side_effect=AssertionError("native validation/context construction must not run"),
        ), mock.patch.object(
            ledger_module, "_strict_json_serialized_size",
            side_effect=AssertionError("preflight sizing/context must not run"),
        ), mock.patch.object(
            ledger_module, "_regenerative_source_result",
            side_effect=AssertionError("source materialization must not run"),
        ):
            with self.assertRaisesRegex(ValueError, "lifecycle replication work"):
                ledger_module._adapt_regenerative_repair_empirical(
                    "TEST-WAVE26-REPLICATION", document, pin, SCOPE, _preflight_only=True,
                )
        mutated_raw = empirical._canonical_json(document)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "report.json").write_bytes(mutated_raw)
            request = request_for(
                "TEST-WAVE26-REPLICATION", "report.json", mutated_raw, SCOPE,
                [{"domain": empirical.D7}],
            )
            request_path = root / "request.json"
            request_path.write_text(json.dumps(request))
            completed = subprocess.run(
                [sys.executable, "-B", "-m", "baseevidence.cli", "compose-safety-evidence-ledger",
                 "--request", str(request_path)],
                cwd=REPO_ROOT, env=dict(os.environ, PYTHONPATH=str(REPO_ROOT / "src")),
                capture_output=True, check=False,
            )
            self.assertEqual(completed.returncode, 2)
            self.assertEqual(completed.stdout, b"")
            self.assertNotIn(b"Traceback", completed.stderr)
            self.assertIn(b"lifecycle replication work", completed.stderr)

    def test_audit_terminal_mirror_context_scoping_matrix(self):
        source = self.animal_ledger_report["sources"][0]
        domain_records = {item["domain"]: item for item in source["native_domains"]}
        d7_record = domain_records[empirical.D7]
        terminals = [
            item for item in d7_record["native_identifier_statuses"]
            if "native_identifier_ids" in item
            and item.get("coverage_eligible")
            and item.get("occurrence_origin") == "native_terminal_disposition"
        ]
        self.assertTrue(terminals)
        mirror_kinds = (
            "mirrors_requirement_ids", "mirrors_assay_ids", "mirrors_qc_ids",
            "mirrors_observation_ids", "mirrors_adverse_ids",
        )
        native_report = self.reports["animal"]
        pointer_expected = {
            "mirrors_requirement_ids": (
                {item["requirement_id"]: f"/requirements/{index}/requirement_id" for index, item in enumerate(native_report["requirements"])},
                lambda identifier: identifier,
            ),
            "mirrors_assay_ids": (
                {item["assay_id"]: f"/assays/{index}/assay_id" for index, item in enumerate(native_report["assays"])},
                lambda identifier: identifier,
            ),
            "mirrors_qc_ids": (
                {item["qc_id"]: f"/qc_records/{index}/qc_id" for index, item in enumerate(native_report["qc_records"])},
                lambda identifier: identifier,
            ),
            "mirrors_observation_ids": (
                {item["observation_id"]: f"/observations/{index}/observation_id" for index, item in enumerate(native_report["observations"])},
                lambda identifier: identifier,
            ),
            "mirrors_adverse_ids": (
                {item["adverse_id"]: f"/adverse_records/{index}/adverse_id" for index, item in enumerate(native_report["adverse_records"])},
                lambda identifier: identifier,
            ),
        }
        human_stratum = next(item["stratum_id"] for item in self.reports["human_interventional"]["strata"])
        positives = {}
        for kind in mirror_kinds:
            terminal = next(
                item for item in terminals
                if item["native_identifier_ids"].get(kind)
            )
            tids = terminal["native_identifier_ids"]
            identifier = tids[kind][0]
            positives[kind] = (terminal, identifier)
            requirement = canonical_requirement(
                empirical.D7,
                organism_disposition_ids=[tids["organism_disposition_ids"][0]],
                wound_disposition_ids=[tids["wound_disposition_ids"][0]],
                **{kind: [identifier]},
            )
            coverage = coverage_for([source], requirement)
            self.assertEqual(coverage["status"], "satisfied_measured_complete", (kind, coverage["blocking_codes"]))
            status = next(
                item for item in coverage["native_identifier_statuses"]
                if item["id_kind"] == kind[:-1] and item["id"] == identifier
            )
            mapping, transform = pointer_expected[kind]
            self.assertEqual(status["json_pointer"], mapping.get(transform(identifier), status["json_pointer"]))
            foreign_ids = [
                candidate for candidate in d7_record["identifier_inventory"][kind]
                if candidate not in tids.get(kind, [])
            ]
            self.assertTrue(foreign_ids)
            foreign = foreign_ids[0]
            negative = canonical_requirement(
                empirical.D7,
                organism_disposition_ids=[tids["organism_disposition_ids"][0]],
                wound_disposition_ids=[tids["wound_disposition_ids"][0]],
                **{kind: [foreign]},
            )
            negative_coverage = coverage_for([source], negative)
            self.assertEqual(negative_coverage["status"], "blocked_missing", (kind, foreign))
            self.assertIn("regenerative_repair_joint_occurrence_gap", negative_coverage["blocking_codes"])
            stratum_negative = canonical_requirement(
                empirical.D7,
                organism_disposition_ids=[tids["organism_disposition_ids"][0]],
                wound_disposition_ids=[tids["wound_disposition_ids"][0]],
                stratum_ids=[human_stratum],
                **{kind: [identifier]},
            )
            self.assertEqual(
                coverage_for([source], stratum_negative)["status"],
                "blocked_missing",
                (kind, "cross-stratum"),
            )
            time_negative = canonical_requirement(
                empirical.D7,
                organism_disposition_ids=[tids["organism_disposition_ids"][0]],
                wound_disposition_ids=[tids["wound_disposition_ids"][0]],
                timepoint_ids=["999999"],
                **{kind: [identifier]},
            )
            self.assertEqual(
                coverage_for([source], time_negative)["status"],
                "blocked_missing",
                (kind, "cross-time"),
            )

        requirements_by_arm = {
            item["requirement_id"]: item for item in native_report["requirements"]
        }
        terminal, identifier = positives["mirrors_requirement_ids"]
        tids = terminal["native_identifier_ids"]
        terminal_arm = tids["arm_ids"][0]
        other_arm_mirror = next(
            item["mirrors_requirement_id"]
            for item in native_report["requirements"]
            if item["arm_id"] != terminal_arm and item["mirrors_requirement_id"] is not None
        )
        cross_arm = canonical_requirement(
            empirical.D7,
            organism_disposition_ids=[tids["organism_disposition_ids"][0]],
            wound_disposition_ids=[tids["wound_disposition_ids"][0]],
            arm_ids=[terminal_arm],
            mirrors_requirement_ids=[other_arm_mirror],
        )
        self.assertEqual(coverage_for([source], cross_arm)["status"], "blocked_missing")

        terminal, identifier = positives["mirrors_observation_ids"]
        tids = terminal["native_identifier_ids"]
        terminal_unit = tids["unit_ids"][0]
        other_observation_mirror = next(
            item["mirrors_observation_id"]
            for item in native_report["observations"]
            if item["domain"] == empirical.D7
            and item["organism_id"] != terminal_unit
            and item["mirrors_observation_id"] is not None
            and item["mirrors_observation_id"] not in tids.get("mirrors_observation_ids", [])
        )
        cross_unit = canonical_requirement(
            empirical.D7,
            organism_disposition_ids=[tids["organism_disposition_ids"][0]],
            wound_disposition_ids=[tids["wound_disposition_ids"][0]],
            mirrors_observation_ids=[other_observation_mirror],
        )
        self.assertEqual(coverage_for([source], cross_unit)["status"], "blocked_missing")

        self.assertTrue(requirements_by_arm)
        self.assertTrue(mirror_kinds)

    def test_audit_conflict_projection_shared_context_sizing_and_boundary(self):
        # Shared status-list/context sizing must be exact for Unicode contexts and absent contexts.
        context_value = {"note": "Δ漢字🙂" * 9, "nested": [1, 2, 3]}
        status_with_context = {
            "id_kind": "unit_id", "id": "u1", "status": "measured_complete",
            "native_occurrence_context": context_value,
        }
        status_without_context = {
            "id_kind": "observation_id", "id": "o1", "status": "measured_complete",
        }
        actual_conflict = {
            "conflict_id": "conflict:test",
            "native_identifier_statuses": [status_with_context, status_without_context],
        }
        metadata_conflict = {
            "conflict_id": "conflict:test",
            "native_identifier_statuses": [
                {**status_with_context, "native_occurrence_context": None},
                dict(status_without_context),
            ],
        }
        context_size = ledger_module._strict_json_serialized_size(
            context_value, 5, ledger_module._canonical_regenerative_number,
        )
        status_bytes_sum = (
            ledger_module._strict_json_serialized_size(
                {**status_with_context, "native_occurrence_context": None},
                4, ledger_module._canonical_regenerative_number,
            ) - 4 + context_size
            + ledger_module._strict_json_serialized_size(
                status_without_context, 4, ledger_module._canonical_regenerative_number,
            )
        )
        self.assertEqual(
            ledger_module._record_with_shared_status_list_size(
                metadata_conflict, 2, status_bytes_sum, 2,
            ),
            ledger_module._strict_json_serialized_size(
                actual_conflict, 2, ledger_module._canonical_regenerative_number,
            ),
        )

        units = sorted({item["organism_id"] for item in self.reports["human_interventional"]["organisms"]})
        request_document = {
            "schema_id": ledger_module.INPUT_SCHEMA_ID,
            "ledger_id": "TEST-WAVE26-CONFLICT",
            "reports": [
                {
                    "source_id": source_id,
                    "path": "report.json",
                    "bytes": len(self.raws["human_interventional"]),
                    "sha256": hashlib.sha256(self.raws["human_interventional"]).hexdigest(),
                    "scope_id": SCOPE,
                }
                for source_id in ("TEST-WAVE26-DUP-A", "TEST-WAVE26-DUP-B")
            ],
            "claims": [{
                "claim_id": "TEST-WAVE26-CONFLICT-CLAIM",
                "claim_kind": "research_evidence_completeness",
                "scope_id": SCOPE,
                "requirements": [{"domain": empirical.D7, "unit_ids": units}],
            }],
        }
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "report.json").write_bytes(self.raws["human_interventional"])
            request_path = root / "request.json"
            request_path.write_text(json.dumps(request_document))
            with mock.patch.object(
                ledger_module, "MAX_REGENERATIVE_ADAPTER_SERIALIZED_BYTES", 100_000_000,
            ), mock.patch.object(
                ledger_module, "_coverage_for_requirement",
                side_effect=AssertionError("heavy coverage expansion must not be entered"),
            ):
                with self.assertRaisesRegex(ValueError, "projected serialized output exceeds"):
                    ledger_module.compose_safety_evidence_ledger(request_path)
            with mock.patch.object(
                ledger_module, "MAX_REGENERATIVE_ADAPTER_SERIALIZED_BYTES", 100_000_000,
            ), mock.patch.object(ledger_module, "MAX_OUTPUT_BYTES", 100_000_000):
                report = ledger_module.compose_safety_evidence_ledger(request_path)
                encoded = ledger_module.encode_safety_evidence_ledger(report)
            self.assertEqual(
                report["resource_usage"]["regenerative_projected_serialized_output_bytes"]["used"],
                len(encoded),
            )
            self.assertEqual(
                report["resource_usage"]["regenerative_projected_coverage_bytes"]["used"],
                ledger_module._strict_json_serialized_size(
                    report["coverage"], 1, ledger_module._canonical_regenerative_number,
                ),
            )
            self.assertEqual(len(report["conflicts"]), 1)
            self.assertEqual(report["conflicts"][0]["kind"], "ambiguous_duplicate_source_coverage")
            self.assertTrue(all(
                "native_occurrence_context" in item
                for item in report["conflicts"][0]["native_identifier_statuses"]
                if item["id_kind"] == "unit_id"
            ))

    def test_audit_raw_lifecycle_terminal_replication_cap_boundary(self):
        parsed = ledger_module._parse_report_json(self.raws["animal"], "terminal-work-boundary")
        raw_work = ledger_module._regenerative_raw_occurrence_work(parsed)
        self.assertEqual(raw_work, 1040)
        base_support = parsed["withdrawal_design"]["temporary_supports"][0]
        for support_count, expected_product, rejected in ((191, 199_680, False), (192, 200_720, True)):
            document = copy.deepcopy(parsed)
            document["withdrawal_design"]["temporary_supports"] = [
                {**base_support, "support_id": f"TEST-boundary-support-{index:03d}"}
                for index in range(support_count)
            ]
            lifecycle_count = ledger_module._regenerative_raw_lifecycle_item_count(
                document, ledger_module.MAX_REGENERATIVE_RAW_LIFECYCLE_ITEMS,
            )
            self.assertEqual(lifecycle_count, support_count + 1)
            self.assertEqual(lifecycle_count * raw_work, expected_product)
            pin = {
                "path": "report.json",
                "bytes": len(self.raws["animal"]),
                "sha256": hashlib.sha256(self.raws["animal"]).hexdigest(),
            }
            if rejected:
                with mock.patch.object(
                    ledger_module, "_validate_regenerative_repair_empirical_report",
                    side_effect=AssertionError("native validation/context must not run"),
                ), mock.patch.object(
                    ledger_module, "_strict_json_serialized_size",
                    side_effect=AssertionError("preflight sizing/context must not run"),
                ):
                    with self.assertRaisesRegex(ValueError, "lifecycle replication work"):
                        ledger_module._adapt_regenerative_repair_empirical(
                            "TEST-WAVE26-BOUNDARY", document, pin, SCOPE, _preflight_only=True,
                        )
            else:
                with mock.patch.object(
                    ledger_module, "_validate_regenerative_repair_empirical_report",
                    side_effect=ValueError("native-validation-reached"),
                ):
                    with self.assertRaisesRegex(ValueError, "native-validation-reached"):
                        ledger_module._adapt_regenerative_repair_empirical(
                            "TEST-WAVE26-BOUNDARY", document, pin, SCOPE, _preflight_only=True,
                        )
        synthetic = {
            "observations": [None] * 12,
            "adverse_records": [],
            "organism_dispositions": [None] * 6,
            "wound_dispositions": [None] * 379,
            "requirements": [None, None],
            "organisms": [None] * 6,
            "wound_sites": [None] * 379,
            "withdrawal_design": {"temporary_supports": [None] * 500},
        }
        synthetic_count = ledger_module._regenerative_raw_lifecycle_item_count(
            synthetic, ledger_module.MAX_REGENERATIVE_RAW_LIFECYCLE_ITEMS,
        )
        synthetic_work = ledger_module._regenerative_raw_occurrence_work(synthetic)
        self.assertEqual((synthetic_count, synthetic_work), (501, 3094))
        self.assertGreater(synthetic_count * synthetic_work, 200_000)

    def test_audit_strict_sizer_randomized_parity_and_once_validation(self):
        rng = random.Random(2600)

        def random_value(depth=0):
            scalar_choices = [
                None, True, False, 0, -7, 10**25, "ASCII", "Δ漢字🙂", "\n\t\"",
                Decimal("0.000001"), Decimal("12345.678900"), Decimal("-2.5E+12"),
            ]
            if depth >= 3 or rng.random() < 0.45:
                return rng.choice(scalar_choices)
            if rng.random() < 0.5:
                return {
                    f"k{index}-Δ": random_value(depth + 1)
                    for index in range(rng.randrange(0, 4))
                }
            return [random_value(depth + 1) for _ in range(rng.randrange(0, 4))]

        for _ in range(40):
            value = random_value()
            encoded = ledger_module._encode_exposure_aware(
                value, ledger_module._canonical_regenerative_number,
            )
            self.assertEqual(
                ledger_module._strict_json_serialized_size(
                    value, 0, ledger_module._canonical_regenerative_number,
                ) + 1,
                len(encoded),
            )

        raw = NEW_ARTIFACT.read_bytes()
        parsed = ledger_module._parse_report_json(raw, "once-validation")
        pin = {"path": "report.json", "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
        original_validate = ledger_module._validate_regenerative_repair_empirical_report
        calls = []

        def counting_validate(*args, **kwargs):
            calls.append(1)
            return original_validate(*args, **kwargs)

        with mock.patch.object(
            ledger_module, "_validate_regenerative_repair_empirical_report",
            side_effect=counting_validate,
        ):
            plan = ledger_module._adapt_regenerative_repair_empirical(
                "TEST-WAVE26-ONCE", parsed, pin, parsed["scope_id"], _preflight_only=True,
            )
            result = ledger_module._adapt_regenerative_repair_empirical(
                "TEST-WAVE26-ONCE", plan["native_report"], pin, parsed["scope_id"],
                _cached_plan=plan,
            )
        self.assertEqual(len(calls), 1)
        self.assertEqual(result["schema_id"], ledger_module.REGENERATIVE_REPAIR_EMPIRICAL_SCHEMA)

    def test_all_readiness_clinical_efficacy_safety_flags_are_false(self):
        for label in ("animal", "human_observational", "human_interventional"):
            report = self.reports[label]
            for section in ("readiness", "inference_boundaries"):
                self.assertTrue(all(value is False for value in report[section].values() if isinstance(value, bool)), label)
            self.assertEqual(report["research_completeness"]["maximum_positive_claim"], "eligible_for_scoped_human_review")
        report = self.animal_ledger_report
        self.assertTrue(all(value is False for value in report["readiness"].values() if isinstance(value, bool)))
        self.assertTrue(all(value is False for value in report["sources"][0]["native_readiness"].values() if isinstance(value, bool)))
        for claim in report["claims"]:
            self.assertIn(claim["claim_supported"], (True, False))
        biological = next(claim for claim in report["claims"] if claim["claim_kind"] == "biological_or_clinical")
        self.assertFalse(biological["claim_supported"])
        self.assertEqual(biological["status"], "blocked_biological_or_clinical_nonclaim")
        self.assertFalse(biological["claim_supported"])
        research = next(claim for claim in report["claims"] if claim["claim_kind"] == "research_evidence_completeness")
        self.assertEqual(research["status"], "eligible_for_scoped_human_review")
        self.assertTrue(research["claim_supported"])
        self.assertIn("measured_completeness_not_safety_or_efficacy", report["readiness"]["nonclaim_codes"])
        self.assertIn("scoped_review_only", report["readiness"]["nonclaim_codes"])

    def test_h8_2_end_to_end_all_remaining_wave26_caps_and_no_public_assessor(self):
        raw = self.raws["animal"]
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "report.json").write_bytes(raw)
            unit_ids = sorted({item["organism_id"] for item in self.reports["animal"]["organisms"]})
            req_path = root / "request.json"
            req_path.write_text(json.dumps(request_for(
                "TEST-WAVE26-E2E-CAPS",
                "report.json",
                raw,
                SCOPE,
                [{"domain": empirical.D1, "unit_ids": unit_ids[:2]}],
            )))
            with (
                mock.patch.object(empirical, "assess_regenerative_repair_empirical_input", side_effect=AssertionError("public assessor invoked")),
                mock.patch.object(empirical, "encode_regenerative_repair_empirical", side_effect=AssertionError("public encoder invoked")),
            ):
                composed = ledger_module.compose_safety_evidence_ledger(req_path)
            usage = composed["sources"][0]["regenerative_adapter_resource_usage"]

            cap_cases = (
                ("MAX_REGENERATIVE_ADAPTER_STATUS_WORK", 1, "preflight_status_work exceeds"),
                ("MAX_REGENERATIVE_ANALYSIS_DENOMINATORS", 0, "analysis_denominators exceeds"),
                ("MAX_REGENERATIVE_CANDIDATE_SCOPES", 0, "candidate_scopes exceeds"),
                ("MAX_REGENERATIVE_COHORTS_STRATA", 0, "cohorts_strata exceeds"),
                ("MAX_REGENERATIVE_COMPARISONS", 0, "comparisons exceeds"),
                ("MAX_REGENERATIVE_JSON_NESTING", 1, "raw JSON nesting exceeds"),
                ("MAX_REGENERATIVE_JSON_STRING_BYTES", 0, "raw JSON string bytes exceed"),
                ("MAX_REGENERATIVE_MIRRORS", 0, "mirrors exceeds"),
                ("MAX_REGENERATIVE_MODALITY_BATCH_QC", 0, "modality_batch_qc exceeds"),
                ("MAX_REGENERATIVE_OCCURRENCES", 0, "occurrences exceeds"),
                ("MAX_REGENERATIVE_SCHEDULE_TERMINAL", 0, "schedules_terminal exceeds"),
                ("MAX_REGENERATIVE_SELECTOR_GAP_WORK", 0, "selector/gap work exceeds"),
                ("MAX_REGENERATIVE_SITES_WOUNDS", 0, "sites_wounds exceeds"),
                ("MAX_REGENERATIVE_SUPPORT_EPISODES", 0, "support_withdrawal_episodes exceeds"),
                ("MAX_REGENERATIVE_UNIT_COMPONENTS", 0, "unit_components exceeds"),
                ("MAX_REGENERATIVE_SERIALIZED_MARGIN_BYTES", ledger_module.MAX_REGENERATIVE_ADAPTER_SERIALIZED_BYTES + 1, "serialized lower bound exceeds"),
            )
            for const_name, value, expected_msg in cap_cases:
                with (
                    self.subTest(cap=const_name),
                    mock.patch.object(ledger_module, const_name, value),
                    mock.patch.object(empirical, "assess_regenerative_repair_empirical_input", side_effect=AssertionError("public assessor invoked")),
                    mock.patch.object(empirical, "encode_regenerative_repair_empirical", side_effect=AssertionError("public encoder invoked")),
                ):
                    with self.assertRaisesRegex(ValueError, expected_msg):
                        ledger_module.compose_safety_evidence_ledger(req_path)

            # Raw lifecycle replication work through compose_safety_evidence_ledger without _preflight_only
            rep_doc = copy.deepcopy(self.reports["animal"])
            base_support = rep_doc["withdrawal_design"]["temporary_supports"][0]
            rep_doc["withdrawal_design"]["temporary_supports"] = [
                {**base_support, "support_id": f"TEST-e2e-rep-{i}"}
                for i in range(4)
            ]
            rep_raw = empirical._canonical_json(rep_doc)
            (root / "rep.json").write_bytes(rep_raw)
            rep_req = root / "rep_request.json"
            rep_req.write_text(json.dumps(request_for(
                "TEST-WAVE26-REP-E2E", "rep.json", rep_raw, SCOPE, [{"domain": empirical.D1}],
            )))
            with (
                mock.patch.object(ledger_module, "MAX_REGENERATIVE_RAW_LIFECYCLE_REPLICATION_WORK", 1),
                mock.patch.object(empirical, "assess_regenerative_repair_empirical_input", side_effect=AssertionError("public assessor invoked")),
            ):
                with self.assertRaisesRegex(ValueError, "lifecycle replication work"):
                    ledger_module.compose_safety_evidence_ledger(rep_req)
            self.assertGreater(usage["occurrences"]["used"], 0)


def source_list(report):
    return report["sources"]


if __name__ == "__main__":
    unittest.main()
