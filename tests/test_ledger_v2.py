import hashlib
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest import mock

from baseevidence import (
    combination_interaction_empirical as m27,
)
from baseevidence import (
    cross_model_safety_ledger as ledger,
)
from baseevidence import (
    delivery_cell_coverage_empirical as m29,
)
from baseevidence import (
    genomic_instability_oncogenic_empirical as m28,
)
from baseevidence import (
    longevity_aging_empirical as m25,
)
from baseevidence import (
    regenerative_repair_empirical as m26,
)
from baseevidence.cli import main
from baseevidence.ledger.adapters.empirical_genomic_delivery import _parse_delivery_raw_json
from baseevidence.ledger.registry import (
    ADAPTER_REGISTRY,
    DOMAIN_TO_ADAPTER,
    NATIVE_DOMAINS,
    SUPPORTED_SCHEMAS,
)
from tests import (
    test_combination_interaction_empirical as t27,
)
from tests import (
    test_delivery_cell_coverage_empirical as t29,
)
from tests import (
    test_genomic_instability_oncogenic_empirical as t28,
)
from tests import (
    test_longevity_aging_empirical as t25,
)
from tests import (
    test_regenerative_repair_empirical as t26,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
LEDGER_EXAMPLES = REPO_ROOT / "examples" / "cross_model_safety_ledger"
DEMO_V2_REQUEST_PATH = LEDGER_EXAMPLES / "request_v2_multiwave_demo.json"


class LedgerV2Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.w25_report = m25.assess_longevity_aging_empirical_input(t25.measured_document("human"))
        cls.w25_bytes = m25.encode_longevity_aging_empirical(cls.w25_report)
        cls.w26_report = m26.assess_regenerative_repair_empirical_input(t26.measured_document("human"))
        cls.w26_bytes = m26.encode_regenerative_repair_empirical(cls.w26_report)
        cls.w27_report = m27.assess_combination_interaction_empirical_input(t27.measured_document())
        cls.w27_bytes = m27.encode_combination_interaction_empirical(cls.w27_report)
        cls.w28_report = m28.assess_genomic_instability_oncogenic_empirical_input(
            t28.measured_human_interventional_document()
        )
        cls.w28_bytes = m28.encode_genomic_instability_oncogenic_empirical(cls.w28_report)
        cls.w29_report = m29.assess_delivery_cell_coverage_empirical_input(t29.measured_document())
        cls.w29_bytes = m29.encode_delivery_cell_coverage_empirical(cls.w29_report)

    def test_registry_completeness_all_18_schemas_and_cli_contracts(self):
        self.assertEqual(len(SUPPORTED_SCHEMAS), 18)
        self.assertEqual(set(SUPPORTED_SCHEMAS), set(ADAPTER_REGISTRY))
        for schema_id, adapter in ADAPTER_REGISTRY.items():
            self.assertEqual(adapter.schema_id, schema_id)
            self.assertTrue(adapter.domains)
            for domain in adapter.domains:
                self.assertIn(domain, NATIVE_DOMAINS)
                self.assertIs(DOMAIN_TO_ADAPTER[domain], adapter)

        list_buf = io.StringIO()
        with redirect_stdout(list_buf):
            self.assertEqual(main(["schema", "--list-contracts"]), 0)
        listed = json.loads(list_buf.getvalue())
        self.assertEqual(listed["count"], 20)
        listed_by_schema = {entry["schema_id"]: entry["scope_key"] for entry in listed["contracts"]}
        for schema_id, adapter in ADAPTER_REGISTRY.items():
            self.assertIn(schema_id, listed_by_schema)
            self.assertEqual(listed_by_schema[schema_id], adapter.scope_key)
            contract_buf = io.StringIO()
            with redirect_stdout(contract_buf):
                self.assertEqual(main(["schema", "--contract", adapter.scope_key]), 0)
            contract = json.loads(contract_buf.getvalue())
            self.assertEqual(contract["schema_id"], schema_id)
            self.assertEqual(contract["scope_key"], adapter.scope_key)
            self.assertEqual(sorted(adapter.domains), contract["ledger_domains"])

    def test_v2_multiwave_18_schema_demo_composition_and_contract(self):
        self.assertGreaterEqual(ledger.LedgerConfig().max_reports_v2, 18)
        raw_req = DEMO_V2_REQUEST_PATH.read_bytes()
        expected_req_sha = hashlib.sha256(raw_req).hexdigest()

        report = ledger.compose_safety_evidence_ledger(DEMO_V2_REQUEST_PATH)
        encoded = ledger.encode_safety_evidence_ledger(report)

        self.assertEqual(report["schema_id"], ledger.SCHEMA_ID_V2)
        self.assertEqual(report["request_sha256"], expected_req_sha)
        self.assertEqual(len(report["sources"]), 18)
        self.assertEqual({src["schema_id"] for src in report["sources"]}, set(SUPPORTED_SCHEMAS))
        self.assertLess(len(encoded), ledger.MAX_OUTPUT_BYTES)

        w29_sources = [src for src in report["sources"] if src["schema_id"] == m29.SCHEMA_ID]
        self.assertEqual(len(w29_sources), 1)
        self.assertIn("native_scope", w29_sources[0])
        self.assertIn("preflight_allocation_estimate", w29_sources[0])

        ru = report["resource_usage"]
        self.assertIn("by_schema", ru)
        self.assertIn("immune_candidate_scopes", ru)
        self.assertNotIn("candidate_scopes", ru)
        self.assertNotIn("longevity_adapter_serialized_lower_bound_bytes", ru)
        self.assertEqual(ru["serialized_output_bytes"]["limit"], ledger.MAX_OUTPUT_BYTES)
        self.assertTrue(ru["projected_coverage_bytes"]["conservative_upper_bound"])
        self.assertTrue(ru["projected_serialized_output_bytes"]["conservative_upper_bound"])
        self.assertGreaterEqual(ru["projected_serialized_output_bytes"]["used"], len(encoded))

        for cov in report["coverage"]:
            selectors = cov["requirement"]["selectors"]
            self.assertTrue(all(bool(vals) for vals in selectors.values()))
            for status_row in cov["native_identifier_statuses"]:
                self.assertNotIn("native_occurrence_context", status_row)

        nonclaim_rows = {row["code"]: row for row in report["readiness"]["nonclaims"]}
        self.assertTrue(any(len(row["blocking_reasons"]) > 1 for row in nonclaim_rows.values()))

    def test_v2_populated_waves_25_to_29_composition_and_context_id_references(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            populated = (
                ("w25", "w25.json", self.w25_report, self.w25_bytes),
                ("w26", "w26.json", self.w26_report, self.w26_bytes),
                ("w27", "w27.json", self.w27_report, self.w27_bytes),
                ("w28", "w28.json", self.w28_report, self.w28_bytes),
                ("w29", "w29.json", self.w29_report, self.w29_bytes),
            )
            reports_meta = []
            claims = []
            for source_id, filename, native_report, raw_bytes in populated:
                (root / filename).write_bytes(raw_bytes)
                scope_id = native_report["scope_id"]
                reports_meta.append({
                    "source_id": source_id,
                    "path": filename,
                    "bytes": len(raw_bytes),
                    "sha256": hashlib.sha256(raw_bytes).hexdigest(),
                    "scope_id": scope_id,
                })
                complete_domain = next(
                    (
                        dom
                        for dom, gate in sorted(native_report["evidence_gates"].items())
                        if gate["gate_passed_for_research_evidence"]
                    ),
                    sorted(native_report["evidence_gates"])[0],
                )
                req = {"domain": complete_domain, "scope_id": scope_id}
                if source_id == "w29":
                    req["selectors"] = {
                        "unit_ids": [native_report["units"][0]["unit_id"]],
                    }
                claims.append({
                    "claim_id": f"claim-{source_id}",
                    "claim_kind": "research_evidence_completeness",
                    "scope_id": scope_id,
                    "requirements": [req],
                })

            request_doc = {
                "schema_id": ledger.INPUT_SCHEMA_ID_V2,
                "ledger_id": "test-populated-waves-25-29-v2",
                "reports": reports_meta,
                "claims": claims,
            }
            req_path = root / "request.json"
            req_bytes = json.dumps(request_doc).encode("utf-8")
            req_path.write_bytes(req_bytes)

            composed = ledger.compose_safety_evidence_ledger(req_path)
            encoded = ledger.encode_safety_evidence_ledger(composed)
            self.assertEqual(composed["schema_id"], ledger.SCHEMA_ID_V2)
            self.assertEqual(composed["request_sha256"], hashlib.sha256(req_bytes).hexdigest())
            self.assertGreater(len(encoded), 100_000)
            self.assertLess(len(encoded), ledger.MAX_OUTPUT_BYTES)

            for src in composed["sources"]:
                self.assertIn("native_identifier_index", src)
                self.assertIn("native_registry_counts", src)
                self.assertNotIn("observations", src)
                self.assertNotIn("qc_records", src)
                if src["schema_id"] == m29.SCHEMA_ID:
                    self.assertIn("native_scope", src)
                    self.assertEqual(
                        src["preflight_allocation_estimate"],
                        m29.estimate_delivery_cell_coverage_preflight(_parse_delivery_raw_json(self.w29_bytes)),
                    )

            w29_cov = next(
                cov for cov in composed["coverage"]
                if cov["requirement"]["domain"].startswith("delivery_cell_coverage_empirical.")
            )
            self.assertTrue(w29_cov["native_identifier_statuses"])
            for status_row in w29_cov["native_identifier_statuses"]:
                self.assertIn("context_id", status_row)
                self.assertNotIn("native_occurrence_context", status_row)

            nonclaim_rows = {row["code"]: row for row in composed["readiness"]["nonclaims"]}
            self.assertTrue(any(len(row["blocking_reasons"]) > 1 for row in nonclaim_rows.values()))

    def test_v2_selector_validation_requirement_scope_id_and_inventory_cap(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            w29_path = root / "w29.json"
            w29_path.write_bytes(self.w29_bytes)
            clonal_bytes = (LEDGER_EXAMPLES / "clonal.json").read_bytes()
            (root / "clonal.json").write_bytes(clonal_bytes)

            base_reports = [
                {
                    "source_id": "src-clonal",
                    "path": "clonal.json",
                    "bytes": len(clonal_bytes),
                    "sha256": hashlib.sha256(clonal_bytes).hexdigest(),
                    "scope_id": "SYNTHETIC-cross-model-unverified-scope",
                },
                {
                    "source_id": "src-w29",
                    "path": "w29.json",
                    "bytes": len(self.w29_bytes),
                    "sha256": hashlib.sha256(self.w29_bytes).hexdigest(),
                    "scope_id": self.w29_report["scope_id"],
                },
            ]

            # Disallowed selector key even when empty must be rejected under /2
            disallowed_empty = {
                "schema_id": ledger.INPUT_SCHEMA_ID_V2,
                "ledger_id": "test-disallowed-empty",
                "reports": base_reports,
                "claims": [{
                    "claim_id": "c1",
                    "claim_kind": "research_evidence_completeness",
                    "scope_id": "SYNTHETIC-cross-model-unverified-scope",
                    "requirements": [{
                        "domain": "clonal_dynamics.model_output",
                        "selectors": {"unit_ids": []},
                    }],
                }],
            }
            bad_req = root / "bad_empty_sel.json"
            bad_req.write_text(json.dumps(disallowed_empty), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, r"claims\[0\]\.requirements\[0\]\.selectors\.unit_ids"):
                ledger.compose_safety_evidence_ledger(bad_req)

            # Mismatching requirement.scope_id must be rejected
            bad_scope = {
                "schema_id": ledger.INPUT_SCHEMA_ID_V2,
                "ledger_id": "test-bad-req-scope",
                "reports": base_reports,
                "claims": [{
                    "claim_id": "c1",
                    "claim_kind": "research_evidence_completeness",
                    "scope_id": self.w29_report["scope_id"],
                    "requirements": [{
                        "domain": "delivery_cell_coverage_empirical.target_population_sampling_frame_and_scope_binding",
                        "scope_id": "DIFFERENT-SCOPE",
                    }],
                }],
            }
            bad_scope_req = root / "bad_scope.json"
            bad_scope_req.write_text(json.dumps(bad_scope), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "scope_id does not match"):
                ledger.compose_safety_evidence_ledger(bad_scope_req)

            # MAX_DELIVERY_INVENTORY_RECORDS enforcement (M7.3)
            inv_doc = t29.measured_document()
            inv_doc["inventory_records"] = [{
                "inventory_id": "TEST-inv-1",
                "context": "in_vivo",
                "description": "TEST-ONLY inventory record for cap enforcement.",
                "provenance": t29.measured_provenance(),
            }]
            inv_report = m29.assess_delivery_cell_coverage_empirical_input(inv_doc)
            inv_bytes = m29.encode_delivery_cell_coverage_empirical(inv_report)
            (root / "w29_inv.json").write_bytes(inv_bytes)
            valid_req = {
                "schema_id": ledger.INPUT_SCHEMA_ID_V2,
                "ledger_id": "test-inventory-cap",
                "reports": [{
                    "source_id": "src-w29-inv",
                    "path": "w29_inv.json",
                    "bytes": len(inv_bytes),
                    "sha256": hashlib.sha256(inv_bytes).hexdigest(),
                    "scope_id": inv_report["scope_id"],
                }],
                "claims": [{
                    "claim_id": "c1",
                    "claim_kind": "research_evidence_completeness",
                    "scope_id": inv_report["scope_id"],
                    "requirements": [{
                        "domain": "delivery_cell_coverage_empirical.target_population_sampling_frame_and_scope_binding",
                        "scope_id": inv_report["scope_id"],
                    }],
                }],
            }
            valid_req_path = root / "valid_w29.json"
            valid_req_path.write_text(json.dumps(valid_req), encoding="utf-8")
            with mock.patch.object(ledger, "MAX_DELIVERY_INVENTORY_RECORDS", 0):
                with self.assertRaisesRegex(ValueError, "inventory_records"):
                    ledger.compose_safety_evidence_ledger(valid_req_path)

    def test_v2_estimate_delivery_cell_coverage_preflight_helper_and_output_cap(self):
        demo_doc = m29.load_delivery_cell_coverage_empirical_input(
            REPO_ROOT / "examples" / "delivery_cell_coverage_empirical_demo.json"
        )
        demo_report = m29.assess_delivery_cell_coverage_empirical_input(demo_doc)
        demo_est = m29.estimate_delivery_cell_coverage_preflight(demo_report)
        pop_est = m29.estimate_delivery_cell_coverage_preflight(self.w29_report)
        self.assertIsInstance(demo_est, int)
        self.assertGreater(demo_est, 0)
        self.assertGreater(pop_est, demo_est)

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "w28.json").write_bytes(self.w28_bytes)
            (root / "w29.json").write_bytes(self.w29_bytes)
            req = {
                "schema_id": ledger.INPUT_SCHEMA_ID_V2,
                "ledger_id": "test-tightest-cap",
                "reports": [
                    {
                        "source_id": "w28",
                        "path": "w28.json",
                        "bytes": len(self.w28_bytes),
                        "sha256": hashlib.sha256(self.w28_bytes).hexdigest(),
                        "scope_id": self.w28_report["scope_id"],
                    },
                    {
                        "source_id": "w29",
                        "path": "w29.json",
                        "bytes": len(self.w29_bytes),
                        "sha256": hashlib.sha256(self.w29_bytes).hexdigest(),
                        "scope_id": self.w29_report["scope_id"],
                    },
                ],
                "claims": [{
                    "claim_id": "c-genomic",
                    "claim_kind": "research_evidence_completeness",
                    "scope_id": self.w28_report["scope_id"],
                    "requirements": [{
                        "domain": "genomic_instability_oncogenic_empirical.chromosomal_structural_instability",
                    }],
                }],
            }
            req_path = root / "req.json"
            req_path.write_text(json.dumps(req), encoding="utf-8")
            with mock.patch.object(ledger, "MAX_GENOMIC_OUTPUT_BYTES", 200_000):
                with self.assertRaisesRegex(ValueError, "200000"):
                    ledger.compose_safety_evidence_ledger(req_path)
            with mock.patch.object(ledger, "MAX_GENOMIC_OUTPUT_BYTES", 10_000_000):
                composed = ledger.compose_safety_evidence_ledger(req_path)
            self.assertEqual(composed["resource_usage"]["serialized_output_bytes"]["limit"], 10_000_000)
            self.assertLessEqual(
                composed["resource_usage"]["projected_serialized_output_bytes"]["used"],
                composed["resource_usage"]["projected_serialized_output_bytes"]["limit"],
            )


if __name__ == "__main__":
    unittest.main()
