import copy
import hashlib
import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from baseevidence.cli import main
from baseevidence.settlement import REPO_NAME, ZONE_ID
from baseevidence.settlement_005 import (
    DOMAIN_ROLLUP_PIN_SHA256,
    EVIDENCE_REVIEW_SITES,
    EXCLUDED_SITES,
    TERRESTRIAL_AND_HABITAT_FARM_SITES,
    build_settlement_005_contribution,
    encode_settlement_005_contribution,
)
from baseevidence.settlement_005_contract import (
    CONTRIBUTION_SCHEMA,
    RETIRED_REPOS,
    SCENARIO_ID,
    SCENARIO_SCHEMA,
    ContractError,
    load_scenario,
    validate_contribution,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
SCENARIO_005_PATH = REPO_ROOT / "examples/settlement-005/scenario.json"
CONTRIBUTION_005_PATH = REPO_ROOT / "examples/settlement-005/operations-contribution.json"
VENDORED_CONTRACT_005_PATH = REPO_ROOT / "src/baseevidence/settlement_005_contract.py"
DOCS_005_PATH = REPO_ROOT / "docs/settlement-005.md"

PINNED_SCENARIO_005_SHA256 = "0be359efe13d7fd471f9e825d8a384507638dda0080895e984ff94ad61611217"
PINNED_SCENARIO_005_BYTES = 15581
PINNED_CONTRACT_005_SHA256 = "e7835fac2ac0c7d4af753f0c92c229546ca0ee2c5e6a015a1b4ac8db3dfd5607"
PINNED_CONTRACT_005_BYTES = 66976
PINNED_CONTRIBUTION_005_SHA256 = "00ce2a3e3e621e39348e9390c7745ac6cf850f1254a6e228a7a2c9d3cf83c9ef"
PINNED_CONTRIBUTION_005_BYTES = 17905

PINNED_UNCHANGED_PRIOR_FILES = (
    (
        REPO_ROOT / "examples/settlement-001/scenario.json",
        6432,
        "7f0afd3e4553a3ba2560fba8256aba6ba68c4c8fb0c75b495e51cb2317f73e00",
    ),
    (
        REPO_ROOT / "examples/settlement-001/contribution.json",
        8484,
        "39baae989ebdc2617e89de03667bbea865b2cdc29aa22edc8e953013c1a98031",
    ),
    (
        REPO_ROOT / "examples/settlement-002/scenario.json",
        9129,
        "6ea84242c01b3dfdb44ce62723e6de99651c0ccab531f7f120cfd0ea1b35e9ea",
    ),
    (
        REPO_ROOT / "examples/settlement-002/contribution.json",
        37212,
        "059ea4c3df819c49b8dea0ad4937d35e80b44f1fe910693afa0e291dc87e72a9",
    ),
    (
        REPO_ROOT / "examples/settlement-002/site-evidence-gaps.json",
        26906,
        "f96589029da8268b5194c7832ef22e56d59664493b4b89d8deb0b0adc675e225",
    ),
    (
        REPO_ROOT / "examples/settlement-003/scenario.json",
        11221,
        "c5ec0463af9f6ed752ff8cb39713ca837bd8c80b98f7d0114fa46f3c4c8219c6",
    ),
    (
        REPO_ROOT / "examples/settlement-003/operations-contribution.json",
        9119,
        "a92c6685957d15353265ea84efbd674fe28ce186133e0ede4eaa1a808ed8ca1b",
    ),
    (
        REPO_ROOT / "src/baseevidence/settlement_operations.py",
        43666,
        "fb45a5010c0db2917913efa9fc7dfab8d63b81b9a0612ff7718751b9122ec402",
    ),
    (
        REPO_ROOT / "examples/settlement-004/scenario.json",
        12094,
        "a6294aebab8d506ac3039c3cfb3256060952581cf8ce54d9908264246b12846b",
    ),
    (
        REPO_ROOT / "examples/settlement-004/operations-contribution.json",
        11769,
        "0c978c5ea1575866e683022de519765669dea40af1436b5ea63f7e211610cf1a",
    ),
    (
        REPO_ROOT / "src/baseevidence/settlement_004_contract.py",
        47100,
        "79caca0e4e5c874382bf08ba822a8ce6b73cd934e2cd99ef1244705afa416a47",
    ),
    (
        REPO_ROOT / "src/baseevidence/settlement_004.py",
        18131,
        "f22015feb14e0927c447e7ad72e1b97949fc45d4202c862cd46873ff0364b3b5",
    ),
    (
        REPO_ROOT / "examples/outcome-audit-reproducible/report.json",
        101772,
        "9ef4b8c0d76a35b5249c55808414abcee38bf5e5fadb85073395cb50582f29c6",
    ),
)


class Settlement005Tests(unittest.TestCase):
    """Verify settlement-005 vendored pins, re-emit determinism, repo_root validation, and epistemic bounds."""

    def setUp(self):
        self.scenario, self.scenario_sha256 = load_scenario(SCENARIO_005_PATH)
        self.contribution = build_settlement_005_contribution(
            SCENARIO_005_PATH,
            repo_root=REPO_ROOT,
        )

    def test_vendored_scenario_and_contract_match_pinned_bytes_and_sha256(self):
        scenario_raw = SCENARIO_005_PATH.read_bytes()
        self.assertEqual(len(scenario_raw), PINNED_SCENARIO_005_BYTES)
        self.assertNotIn(b"\r", scenario_raw)
        self.assertTrue(scenario_raw.endswith(b"\n"))
        self.assertEqual(hashlib.sha256(scenario_raw).hexdigest(), PINNED_SCENARIO_005_SHA256)
        self.assertEqual(self.scenario_sha256, PINNED_SCENARIO_005_SHA256)
        self.assertEqual(self.scenario["schema"], SCENARIO_SCHEMA)
        self.assertEqual(self.scenario["scenario_id"], SCENARIO_ID)
        self.assertEqual(len(self.scenario["sites"]), 9)
        self.assertEqual(len(self.scenario["zones"]), 10)
        self.assertEqual(len(self.scenario["contributing_repos"]), 14)
        self.assertEqual(len(self.scenario["retired_repos"]), 6)

        sites_by_id = {site["site_id"]: site for site in self.scenario["sites"]}
        self.assertEqual(sites_by_id["deep-space-ship"]["tier"], "comparative_transit_ledger")

        contract_raw = VENDORED_CONTRACT_005_PATH.read_bytes()
        self.assertEqual(len(contract_raw), PINNED_CONTRACT_005_BYTES)
        self.assertNotIn(b"\r", contract_raw)
        self.assertTrue(contract_raw.endswith(b"\n"))
        self.assertEqual(hashlib.sha256(contract_raw).hexdigest(), PINNED_CONTRACT_005_SHA256)

    def test_existing_prior_waves_and_snapshots_remain_unchanged(self):
        for path, expected_bytes, expected_sha256 in PINNED_UNCHANGED_PRIOR_FILES:
            raw = path.read_bytes()
            self.assertEqual(len(raw), expected_bytes, f"Unexpected byte length for {path}")
            self.assertEqual(
                hashlib.sha256(raw).hexdigest(),
                expected_sha256,
                f"Unexpected SHA-256 drift for {path}",
            )

    def test_reemit_byte_equality_sha256_pin_and_validate_contribution(self):
        encoded = encode_settlement_005_contribution(self.contribution)
        committed = CONTRIBUTION_005_PATH.read_bytes()
        self.assertEqual(encoded, committed)
        self.assertEqual(len(committed), PINNED_CONTRIBUTION_005_BYTES)
        self.assertEqual(hashlib.sha256(committed).hexdigest(), PINNED_CONTRIBUTION_005_SHA256)
        self.assertNotIn(b"\r", committed)
        self.assertTrue(committed.endswith(b"\n"))

        committed_text = committed.decode("utf-8")
        self.assertNotIn("/workspace/", committed_text)

        parsed = json.loads(committed_text)
        canonical = json.dumps(parsed, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
        self.assertEqual(committed_text, canonical)

        errors = validate_contribution(
            parsed,
            self.scenario,
            self.scenario_sha256,
            repo_root=REPO_ROOT,
            raise_on_error=False,
        )
        self.assertEqual(errors, [])

        self.assertEqual(parsed["schema"], CONTRIBUTION_SCHEMA)
        self.assertEqual(parsed["scenario_id"], SCENARIO_ID)
        self.assertEqual(parsed["scenario_sha256"], PINNED_SCENARIO_005_SHA256)
        self.assertEqual(parsed["repo"], REPO_NAME)
        self.assertEqual(parsed["zone_id"], ZONE_ID)
        self.assertEqual(parsed["capabilities"], [])

        tasks_by_id = {task["task_id"]: task for task in parsed["tasks"]}
        self.assertEqual(
            set(tasks_by_id.keys()),
            {
                "base-editing-evidence:automated-variant-offtarget-audit",
                "base-editing-evidence:crop-trait-evidence-boundary-audit",
                "base-editing-evidence:human-evidence-adjudication-signoff",
                "base-editing-evidence:portfolio-denominator-and-receipt-audit",
            },
        )
        for task in tasks_by_id.values():
            self.assertTrue(task["task_id"].startswith("base-editing-evidence:"))
            self.assertEqual(task["zone_id"], ZONE_ID)
            for excluded in EXCLUDED_SITES:
                self.assertNotIn(excluded, task["site_ids"])
            self.assertEqual(task["required_skills"], ["data_review_evidence"])
            self.assertEqual(task["status"], "evidence_only")
            self.assertTrue((REPO_ROOT / task["source_ref"]).is_file())

        auto_task = tasks_by_id["base-editing-evidence:automated-variant-offtarget-audit"]
        self.assertEqual(auto_task["safety_class"], "S0_software_only")
        self.assertEqual(auto_task["hours_per_week"], "2")
        self.assertEqual(auto_task["site_ids"], list(EVIDENCE_REVIEW_SITES))
        self.assertIn("deep-space-ship", auto_task["site_ids"])
        self.assertEqual(auto_task["longevity_hallmarks"], ["genomic_instability"])

        anchor_task = tasks_by_id["base-editing-evidence:portfolio-denominator-and-receipt-audit"]
        self.assertEqual(anchor_task["safety_class"], "S0_software_only")
        self.assertEqual(anchor_task["hours_per_week"], "1")
        self.assertEqual(anchor_task["site_ids"], list(EVIDENCE_REVIEW_SITES))
        self.assertIn("deep-space-ship", anchor_task["site_ids"])
        self.assertEqual(anchor_task["source_ref"], "src/baseevidence/coverage_audit.py")
        self.assertEqual(anchor_task["longevity_hallmarks"], [])

        human_task = tasks_by_id["base-editing-evidence:human-evidence-adjudication-signoff"]
        self.assertEqual(human_task["safety_class"], "S3_crew_judgement_only")
        self.assertEqual(human_task["hours_per_week"], "1.5")
        self.assertEqual(human_task["site_ids"], list(EVIDENCE_REVIEW_SITES))
        self.assertIn("deep-space-ship", human_task["site_ids"])
        self.assertEqual(human_task["longevity_hallmarks"], ["genomic_instability"])

        crop_task = tasks_by_id["base-editing-evidence:crop-trait-evidence-boundary-audit"]
        self.assertEqual(crop_task["safety_class"], "S0_software_only")
        self.assertEqual(crop_task["hours_per_week"], "1")
        self.assertEqual(crop_task["site_ids"], list(TERRESTRIAL_AND_HABITAT_FARM_SITES))
        self.assertNotIn("deep-space-ship", crop_task["site_ids"])
        self.assertEqual(crop_task["longevity_hallmarks"], [])

        links_by_id = {link["link_id"]: link for link in parsed["longevity_links"]}
        self.assertEqual(
            set(links_by_id.keys()),
            {
                "base-editing-evidence:variant-correction-offtarget-audit",
                "base-editing-evidence:somatic-mutation-aging-scope-boundary",
            },
        )
        for link in links_by_id.values():
            self.assertTrue(link["link_id"].startswith("base-editing-evidence:"))
            self.assertEqual(link["approach"], "gene_editing")
            self.assertEqual(link["hallmarks"], ["genomic_instability"])
            self.assertNotIn("telomere_attrition", link["hallmarks"])
            self.assertNotIn("epigenetic_alterations", link["hallmarks"])
            self.assertEqual(link["evidence_level"], "literature_evidence_only")
            self.assertEqual(link["owner_review_status"], "pending")
            self.assertTrue((REPO_ROOT / link["source_ref"]).is_file())

        variant_link = links_by_id["base-editing-evidence:variant-correction-offtarget-audit"]
        self.assertEqual(variant_link["evidence_depth"], "E3_in_vivo_model")
        self.assertEqual(variant_link["source_ref"], "EDITOR_PRECISION_FUNCTION_COMPARISON.md")

        somatic_link = links_by_id["base-editing-evidence:somatic-mutation-aging-scope-boundary"]
        self.assertEqual(somatic_link["evidence_depth"], "E1_in_vitro_or_correlative")
        self.assertEqual(somatic_link["source_ref"], "CORRECTION_SCOPE.md")

        deps_by_repo = {dep["on_repo"]: dep["reason"] for dep in parsed["dependencies"]}
        self.assertEqual(
            set(deps_by_repo.keys()),
            {
                "bioprinting-workbench",
                "geroscience-compound-atlas",
                "habitat-resource-sandbox",
                "iris-color-without-contacts",
                "regen-workbench",
                "rural-florida-agriculture",
                "uniStemCourseSimulators",
            },
        )
        for retired in RETIRED_REPOS:
            self.assertNotIn(retired, deps_by_repo)

        self.assertIn(
            "bioprinting-workbench/docs/BASE_EDITING_CONTEXT.md",
            deps_by_repo["bioprinting-workbench"],
        )
        self.assertIn(DOMAIN_ROLLUP_PIN_SHA256, deps_by_repo["bioprinting-workbench"])
        self.assertIn("citation-audit", deps_by_repo["geroscience-compound-atlas"].lower())
        self.assertIn("src/baseevidence/coverage_audit.py", deps_by_repo["iris-color-without-contacts"])
        self.assertIn("src/baseevidence/receipts.py", deps_by_repo["iris-color-without-contacts"])
        self.assertIn("baseevidence-desk-receipt/1", deps_by_repo["iris-color-without-contacts"])
        self.assertIn("pigmentation", deps_by_repo["iris-color-without-contacts"].lower())
        self.assertIn("crop-trait evidence", deps_by_repo["rural-florida-agriculture"])
        self.assertIn("earth-surface-rural-florida", deps_by_repo["rural-florida-agriculture"])
        self.assertIn(
            "agronomic_or_field_efficacy_established=false",
            deps_by_repo["rural-florida-agriculture"],
        )
        self.assertIn(
            "habitat-resource-sandbox/examples/spaceship-concept-boundary.json",
            deps_by_repo["habitat-resource-sandbox"],
        )

        gates_joined = "\n".join(parsed["gates"])
        self.assertIn("BG-001..015", gates_joined)
        self.assertIn("sustainability remains not_assessed", gates_joined)
        self.assertIn("physical_flight_ready=false", gates_joined)
        self.assertIn("habitability_assessed=false", gates_joined)
        self.assertIn("owner_review_status='pending'", gates_joined)
        self.assertIn("src/baseevidence/coverage_audit.py", gates_joined)
        self.assertIn("src/baseevidence/receipts.py", gates_joined)
        self.assertIn("baseevidence-desk-receipt/1", gates_joined)
        self.assertIn("regen-benchmark-kit", gates_joined)
        self.assertIn("bioprinting-workbench/docs/BASE_EDITING_CONTEXT.md", gates_joined)
        self.assertIn("iris-color-without-contacts", gates_joined)
        self.assertIn("habitat-resource-sandbox/examples/spaceship-concept-boundary.json", gates_joined)
        self.assertIn("geroscience-compound-atlas", gates_joined)
        self.assertIn("rural-florida-agriculture", gates_joined)
        self.assertIn("PMID 40275090", gates_joined)

    def test_cli_emit_settlement_005_determinism_append_only_and_symlink_guard(self):
        committed = CONTRIBUTION_005_PATH.read_bytes()

        stdout_only = io.StringIO()
        with redirect_stdout(stdout_only):
            self.assertEqual(main(["emit-settlement-005"]), 0)
        self.assertEqual(stdout_only.getvalue().encode("utf-8"), committed)

        with tempfile.TemporaryDirectory() as directory:
            out_file = Path(directory) / "operations-contribution.json"
            cli_stdout = io.StringIO()
            with redirect_stdout(cli_stdout):
                self.assertEqual(
                    main(
                        [
                            "emit-settlement-005",
                            "--scenario",
                            str(SCENARIO_005_PATH),
                            "--out",
                            str(out_file),
                        ]
                    ),
                    0,
                )
            self.assertEqual(out_file.read_bytes(), committed)
            self.assertEqual(cli_stdout.getvalue().encode("utf-8"), committed)

            # Append-only guard rejects existing output path
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as caught:
                main(
                    [
                        "emit-settlement-005",
                        "--scenario",
                        str(SCENARIO_005_PATH),
                        "--out",
                        str(out_file),
                    ]
                )
            self.assertEqual(caught.exception.code, 2)

            # Symlink guard rejects symlink target
            symlink_out = Path(directory) / "link.json"
            os.symlink(Path(directory) / "target.json", symlink_out)
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as caught:
                main(
                    [
                        "emit-settlement-005",
                        "--scenario",
                        str(SCENARIO_005_PATH),
                        "--out",
                        str(symlink_out),
                    ]
                )
            self.assertEqual(caught.exception.code, 2)

    def test_validate_contribution_fail_closed_cases(self):
        cases = []

        missing_ref = copy.deepcopy(self.contribution)
        missing_ref["tasks"][0]["source_ref"] = "does/not/exist.json"
        cases.append(("missing_source_ref", missing_ref))

        bad_prefix = copy.deepcopy(self.contribution)
        bad_prefix["tasks"][0]["task_id"] = "unprefixed-task"
        cases.append(("unprefixed_task_id", bad_prefix))

        bad_hours = copy.deepcopy(self.contribution)
        bad_hours["tasks"][0]["hours_per_week"] = "-1"
        cases.append(("negative_hours", bad_hours))

        bad_sha = copy.deepcopy(self.contribution)
        bad_sha["scenario_sha256"] = "0" * 64
        cases.append(("bad_scenario_sha", bad_sha))

        bad_depth = copy.deepcopy(self.contribution)
        bad_depth["longevity_links"][0]["evidence_depth"] = "E9_not_declared"
        cases.append(("undeclared_evidence_depth", bad_depth))

        missing_review = copy.deepcopy(self.contribution)
        del missing_review["longevity_links"][0]["owner_review_status"]
        cases.append(("missing_owner_review_status", missing_review))

        overclaimed_review = copy.deepcopy(self.contribution)
        overclaimed_review["longevity_links"][0]["owner_review_status"] = (
            "not_applicable_synthetic_or_curriculum"
        )
        cases.append(("empirical_depth_with_not_applicable_review", overclaimed_review))

        retired_dep = copy.deepcopy(self.contribution)
        retired_dep["dependencies"].append(
            {"on_repo": "regen-benchmark-kit", "reason": "Must fail closed on retired repo."}
        )
        cases.append(("retired_repo_dependency", retired_dep))

        self_dep = copy.deepcopy(self.contribution)
        self_dep["dependencies"].append(
            {"on_repo": REPO_NAME, "reason": "Must fail closed on self dependency."}
        )
        cases.append(("self_dependency", self_dep))

        for label, mutated in cases:
            with self.subTest(case=label):
                errors = validate_contribution(
                    mutated,
                    self.scenario,
                    self.scenario_sha256,
                    repo_root=REPO_ROOT,
                    raise_on_error=False,
                )
                self.assertTrue(errors, f"Expected validation error for {label}")
                with self.assertRaises(ContractError):
                    validate_contribution(
                        mutated,
                        self.scenario,
                        self.scenario_sha256,
                        repo_root=REPO_ROOT,
                    )

    def test_docs_settlement_005_portable_validator_and_qualified_boundary_refs(self):
        doc_text = DOCS_005_PATH.read_text(encoding="utf-8")
        self.assertIn("src/baseevidence/settlement_005_contract.py", doc_text)
        self.assertIn("habitat-resource-sandbox/examples/spaceship-concept-boundary.json", doc_text)
        self.assertIn("bioprinting-workbench/docs/BASE_EDITING_CONTEXT.md", doc_text)
        self.assertIn("iris-color-without-contacts", doc_text)
        self.assertIn("geroscience-compound-atlas", doc_text)
        self.assertIn("rural-florida-agriculture", doc_text)
        self.assertIn("src/baseevidence/coverage_audit.py", doc_text)
        self.assertIn("src/baseevidence/receipts.py", doc_text)
        self.assertIn("baseevidence-desk-receipt/1", doc_text)
        self.assertIn("regen-benchmark-kit", doc_text)
        self.assertNotIn("/workspace/", doc_text)


if __name__ == "__main__":
    unittest.main()
