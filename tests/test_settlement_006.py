"""Tests for base-editing-evidence settlement-006 contribution, Owner-S3 worksheet, and guardrails."""

from __future__ import annotations

import copy
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from baseevidence.cli import main as cli_main
from baseevidence.settlement import REPO_NAME, ZONE_ID
from baseevidence.settlement_006 import (
    EVIDENCE_REVIEW_SITES,
    EXCLUDED_SITES,
    EXPECTED_CONTRACT_006_BYTES,
    EXPECTED_CONTRACT_006_SHA256,
    EXPECTED_SCENARIO_006_BYTES,
    EXPECTED_SCENARIO_006_SHA256,
    TERRESTRIAL_AND_HABITAT_FARM_SITES,
    build_owner_s3_worksheet,
    build_settlement_006_contribution,
    encode_owner_s3_worksheet,
    encode_settlement_006_contribution,
)
from baseevidence.settlement_006 import (
    main as s06_main,
)
from baseevidence.settlement_006_contract import (
    CONTRIBUTION_SCHEMA,
    OWNER_S3_WORKSHEET_SCHEMA,
    RETIRED_REPOS,
    SCENARIO_ID,
    SCENARIO_SCHEMA,
    ContractError,
    load_scenario,
    validate_contribution,
    validate_owner_s3_worksheet,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
SCENARIO_006_PATH = REPO_ROOT / "examples/settlement-006/scenario.json"
CONTRIBUTION_006_PATH = REPO_ROOT / "examples/settlement-006/operations-contribution.json"
WORKSHEET_006_PATH = REPO_ROOT / "examples/settlement-006/owner-s3-worksheet.json"
VENDORED_CONTRACT_006_PATH = REPO_ROOT / "src/baseevidence/settlement_006_contract.py"
DOCS_006_PATH = REPO_ROOT / "docs/settlement-006.md"

PINNED_CONTRIBUTION_006_BYTES = 18851
PINNED_CONTRIBUTION_006_SHA256 = (
    "7ca9ef47c53734ac372199587d772c124f18bec9d91cefdd913b7796142f26a5"
)
PINNED_WORKSHEET_006_BYTES = 26538
PINNED_WORKSHEET_006_SHA256 = (
    "af3cb36c4112879be691a948268aea6a4bb8dd89bb3e8cd219aa00961437a484"
)

PINNED_UNCHANGED_FILES = (
    (
        REPO_ROOT / "examples/settlement-005/scenario.json",
        15581,
        "0be359efe13d7fd471f9e825d8a384507638dda0080895e984ff94ad61611217",
    ),
    (
        REPO_ROOT / "examples/settlement-005/operations-contribution.json",
        17905,
        "00ce2a3e3e621e39348e9390c7745ac6cf850f1254a6e228a7a2c9d3cf83c9ef",
    ),
    (
        REPO_ROOT / "src/baseevidence/settlement_005_contract.py",
        66976,
        "e7835fac2ac0c7d4af753f0c92c229546ca0ee2c5e6a015a1b4ac8db3dfd5607",
    ),
    (
        REPO_ROOT / "examples/coverage-audit/report.json",
        25954,
        "6e828eb5e3b716b28ab025bac49e204d4a2258651d1162277e80207920c69916",
    ),
    (
        REPO_ROOT / "data/studies.json",
        38138,
        "1ab4ad29c47f7001cd88eddfed709a8286f6b9ed00764d05bd961486cd98fb58",
    ),
    (
        REPO_ROOT / "data/outcomes.json",
        68505,
        "aaca627e4df181ced100fe5d3fd7e775390abbb48f182131829234ea2323729f",
    ),
)


class Settlement006Tests(unittest.TestCase):
    """Verify settlement-006 vendored pins, contribution v4, Owner-S3 worksheet, and fail-closed checks."""

    def setUp(self) -> None:
        self.scenario, self.scenario_sha256 = load_scenario(SCENARIO_006_PATH)
        self.contribution = build_settlement_006_contribution(
            SCENARIO_006_PATH,
            repo_root=REPO_ROOT,
        )
        self.worksheet = build_owner_s3_worksheet(
            SCENARIO_006_PATH,
            repo_root=REPO_ROOT,
            contribution=self.contribution,
        )

    def test_vendored_contract_and_scenario_byte_pins(self) -> None:
        scen_raw = SCENARIO_006_PATH.read_bytes()
        self.assertEqual(len(scen_raw), EXPECTED_SCENARIO_006_BYTES)
        self.assertNotIn(b"\r", scen_raw)
        self.assertTrue(scen_raw.endswith(b"\n"))
        self.assertEqual(hashlib.sha256(scen_raw).hexdigest(), EXPECTED_SCENARIO_006_SHA256)
        self.assertEqual(self.scenario_sha256, EXPECTED_SCENARIO_006_SHA256)
        self.assertEqual(self.scenario["schema"], SCENARIO_SCHEMA)
        self.assertEqual(self.scenario["scenario_id"], SCENARIO_ID)

        contract_raw = VENDORED_CONTRACT_006_PATH.read_bytes()
        self.assertEqual(len(contract_raw), EXPECTED_CONTRACT_006_BYTES)
        self.assertNotIn(b"\r", contract_raw)
        self.assertTrue(contract_raw.endswith(b"\n"))
        self.assertEqual(hashlib.sha256(contract_raw).hexdigest(), EXPECTED_CONTRACT_006_SHA256)

    def test_prior_settlement_waves_and_data_catalog_unchanged(self) -> None:
        for path, expected_bytes, expected_sha in PINNED_UNCHANGED_FILES:
            raw = path.read_bytes()
            self.assertEqual(len(raw), expected_bytes, f"byte drift on {path}")
            self.assertEqual(hashlib.sha256(raw).hexdigest(), expected_sha, f"sha drift on {path}")

    def test_contribution_v4_reemit_invariants_and_contract_validation(self) -> None:
        encoded = encode_settlement_006_contribution(self.contribution)
        committed = CONTRIBUTION_006_PATH.read_bytes()
        self.assertEqual(encoded, committed)
        self.assertEqual(len(committed), PINNED_CONTRIBUTION_006_BYTES)
        self.assertEqual(hashlib.sha256(committed).hexdigest(), PINNED_CONTRIBUTION_006_SHA256)
        self.assertNotIn(b"\r", committed)
        self.assertNotIn(b"/workspace/", committed)

        parsed = json.loads(committed.decode("utf-8"))
        self.assertEqual(
            validate_contribution(
                parsed,
                self.scenario,
                self.scenario_sha256,
                repo_root=REPO_ROOT,
                raise_on_error=False,
            ),
            [],
        )
        self.assertEqual(parsed["schema"], CONTRIBUTION_SCHEMA)
        self.assertEqual(parsed["scenario_id"], SCENARIO_ID)
        self.assertEqual(parsed["scenario_sha256"], EXPECTED_SCENARIO_006_SHA256)
        self.assertEqual(parsed["repo"], REPO_NAME)
        self.assertEqual(parsed["zone_id"], ZONE_ID)
        self.assertEqual(parsed["capabilities"], [])
        self.assertEqual(len(parsed["tasks"]), 4)
        for task in parsed["tasks"]:
            for excluded in EXCLUDED_SITES:
                self.assertNotIn(excluded, task["site_ids"])

        # Strictly genomic_instability only, 2 pending empirical links, 0 E4.
        links = parsed["longevity_links"]
        self.assertEqual(len(links), 2)
        for link in links:
            self.assertEqual(link["hallmarks"], ["genomic_instability"])
            self.assertEqual(link["approach"], "gene_editing")
            self.assertEqual(link["evidence_level"], "literature_evidence_only")
            self.assertEqual(link["owner_review_status"], "pending")
            self.assertNotEqual(link["evidence_depth"], "E4_human_or_lifespan")

        deps = {d["on_repo"] for d in parsed["dependencies"]}
        for retired in RETIRED_REPOS:
            self.assertNotIn(retired, deps)

        tasks_by_id = {t["task_id"]: t for t in parsed["tasks"]}
        self.assertEqual(
            tasks_by_id["base-editing-evidence:crop-trait-evidence-boundary-audit"]["site_ids"],
            list(TERRESTRIAL_AND_HABITAT_FARM_SITES),
        )
        self.assertEqual(
            tasks_by_id["base-editing-evidence:automated-variant-offtarget-audit"]["site_ids"],
            list(EVIDENCE_REVIEW_SITES),
        )

    def test_owner_s3_worksheet_reemit_pins_and_validation(self) -> None:
        encoded = encode_owner_s3_worksheet(self.worksheet)
        committed = WORKSHEET_006_PATH.read_bytes()
        self.assertEqual(encoded, committed)
        self.assertEqual(len(committed), PINNED_WORKSHEET_006_BYTES)
        self.assertEqual(hashlib.sha256(committed).hexdigest(), PINNED_WORKSHEET_006_SHA256)
        self.assertNotIn(b"\r", committed)
        self.assertNotIn(b"/workspace/", committed)

        parsed = json.loads(committed.decode("utf-8"))
        self.assertEqual(
            validate_owner_s3_worksheet(parsed, repo_root=REPO_ROOT, raise_on_error=False),
            [],
        )
        self.assertEqual(parsed["schema_version"], OWNER_S3_WORKSHEET_SCHEMA)
        self.assertEqual(parsed["scenario_id"], SCENARIO_ID)
        self.assertEqual(parsed["repo"], REPO_NAME)
        self.assertIs(parsed["authorizing"], False)
        self.assertIs(parsed["human_adjudication_required"], True)
        self.assertIs(parsed["agent_self_sign_forbidden"], True)
        self.assertEqual(
            parsed["source_contribution_path"],
            "examples/settlement-006/operations-contribution.json",
        )
        self.assertEqual(parsed["source_contribution_sha256"], PINNED_CONTRIBUTION_006_SHA256)
        self.assertEqual(parsed["source_contribution_bytes"], PINNED_CONTRIBUTION_006_BYTES)

        # Verify summary numbers: 23 studies / 54 obs (27 recorded / 27 null), 20/20 Europe PMC receipts.
        cov = parsed["summary"]["coverage_audit"]
        self.assertEqual(cov["studies"], 23)
        self.assertEqual(cov["observations"], 54)
        self.assertEqual(cov["recorded_independent_unit_counts"], 27)
        self.assertEqual(cov["undocumented_null_independent_unit_counts"], 27)
        self.assertEqual(parsed["summary"]["europe_pmc_receipts"]["total"], 20)
        self.assertEqual(parsed["summary"]["europe_pmc_receipts"]["verified"], 20)
        self.assertEqual(parsed["summary"]["europe_pmc_receipts"]["failed"], 0)
        self.assertEqual(parsed["summary"]["e4_claim_count"], 0)

        # Verify both pending links and every pinned file (including all 20/20 Europe PMC receipts).
        self.assertEqual(len(parsed["links"]), 2)
        pinned_paths: set[str] = set()
        for link in parsed["links"]:
            self.assertEqual(link["hallmarks"], ["genomic_instability"])
            self.assertEqual(link["current_owner_review_status"], "pending")
            self.assertNotEqual(link["current_evidence_tier"], "E4_human_or_lifespan")
            self.assertIsNone(link["proposed_owner_decision"])
            self.assertIsNone(link["reviewer_identity"])
            self.assertIsNone(link["review_date_utc"])
            self.assertIs(link["full_text_checked"], False)
            for pin in link["receipt_pins"]:
                pinned_paths.add(pin["path"])

        expected_receipts = {
            f"data/{p.name}" for p in sorted((REPO_ROOT / "data").glob("*receipt*.json"))
        }
        self.assertEqual(len(expected_receipts), 20)
        self.assertTrue(expected_receipts.issubset(pinned_paths))
        self.assertIn("examples/coverage-audit/report.json", pinned_paths)
        self.assertIn("CORRECTION_SCOPE.md", pinned_paths)
        self.assertIn("EDITOR_PRECISION_FUNCTION_COMPARISON.md", pinned_paths)

    def test_worksheet_fail_closed_anti_rubber_stamp_cases(self) -> None:
        base = copy.deepcopy(self.worksheet)
        cases = []

        bad_auth = copy.deepcopy(base)
        bad_auth["authorizing"] = True
        cases.append(("authorizing_true", bad_auth))

        bad_decision = copy.deepcopy(base)
        bad_decision["links"][0]["proposed_owner_decision"] = "approve"
        cases.append(("prefilled_decision", bad_decision))

        bad_reviewer = copy.deepcopy(base)
        bad_reviewer["links"][0]["reviewer_identity"] = "agent"
        cases.append(("agent_self_sign", bad_reviewer))

        bad_date = copy.deepcopy(base)
        bad_date["links"][0]["review_date_utc"] = "2026-12-02T00:00:00Z"
        cases.append(("stamped_date", bad_date))

        bad_ft = copy.deepcopy(base)
        bad_ft["links"][0]["full_text_checked"] = True
        cases.append(("full_text_checked_true", bad_ft))

        bad_e4 = copy.deepcopy(base)
        bad_e4["links"][0]["current_evidence_tier"] = "E4_human_or_lifespan"
        cases.append(("e4_tier_disallowed", bad_e4))

        bad_pin_sha = copy.deepcopy(base)
        bad_pin_sha["links"][0]["receipt_pins"][0]["sha256"] = "0" * 64
        cases.append(("tampered_pin_sha256", bad_pin_sha))

        bad_pin_bytes = copy.deepcopy(base)
        bad_pin_bytes["links"][0]["receipt_pins"][0]["bytes"] = 1
        cases.append(("tampered_pin_bytes", bad_pin_bytes))

        bad_ws_path = copy.deepcopy(base)
        bad_ws_path["disclaimer"] = "Leaked /workspace/base-editing-evidence path"
        cases.append(("workspace_host_path_leak", bad_ws_path))

        for label, mutated in cases:
            with self.subTest(case=label):
                errors = validate_owner_s3_worksheet(
                    mutated, repo_root=REPO_ROOT, raise_on_error=False
                )
                self.assertTrue(errors, f"expected validation error for {label}")
                with self.assertRaises(ContractError):
                    validate_owner_s3_worksheet(mutated, repo_root=REPO_ROOT)

    def test_cli_emit_export_check_and_module_subprocess(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            contrib_out = Path(tmpdir) / "operations-contribution.json"
            ws_out = Path(tmpdir) / "owner-s3-worksheet.json"

            with redirect_stdout(io.StringIO()):
                self.assertEqual(
                    cli_main(["emit-settlement-006", "--out", str(contrib_out)]),
                    0,
                )
                self.assertEqual(
                    cli_main(["export-s3-worksheet", "--out", str(ws_out)]),
                    0,
                )
            self.assertEqual(contrib_out.read_bytes(), CONTRIBUTION_006_PATH.read_bytes())
            self.assertEqual(ws_out.read_bytes(), WORKSHEET_006_PATH.read_bytes())

            # Append-only guard rejects overwriting existing files via cli_main.
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()), self.assertRaises(
                SystemExit
            ) as caught:
                cli_main(["export-s3-worksheet", "--out", str(ws_out)])
            self.assertEqual(caught.exception.code, 2)

            # Module check passes on emitted files and fails on drift.
            with redirect_stdout(io.StringIO()):
                self.assertEqual(
                    s06_main(
                        [
                            "check",
                            "--contribution",
                            str(contrib_out),
                            "--worksheet",
                            str(ws_out),
                        ]
                    ),
                    0,
                )
            ws_out.write_text('{"tampered": true}\n', encoding="utf-8")
            with redirect_stderr(io.StringIO()):
                self.assertEqual(
                    s06_main(
                        [
                            "check",
                            "--contribution",
                            str(contrib_out),
                            "--worksheet",
                            str(ws_out),
                        ]
                    ),
                    2,
                )

        env = dict(os.environ)
        env["PYTHONPATH"] = str(REPO_ROOT / "src")
        proc = subprocess.run(
            [sys.executable, "-B", "-m", "baseevidence.settlement_006", "check"],
            cwd=str(REPO_ROOT),
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, msg=proc.stderr or proc.stdout)
        self.assertIn("OK:", proc.stdout)

    def test_docs_settlement_006_content_and_guardrails(self) -> None:
        doc_text = DOCS_006_PATH.read_text(encoding="utf-8")
        self.assertIn("owner-s3-adjudication-worksheet/1", doc_text)
        self.assertIn("CellGemma", doc_text)
        self.assertIn("Arc State", doc_text)
        self.assertIn("Arc Stack", doc_text)
        self.assertIn("in_silico_or_synthetic_only", doc_text)
        self.assertIn(PINNED_CONTRIBUTION_006_SHA256, doc_text)
        self.assertIn(PINNED_WORKSHEET_006_SHA256, doc_text)
        self.assertNotIn("/workspace/", doc_text)


if __name__ == "__main__":
    unittest.main()
