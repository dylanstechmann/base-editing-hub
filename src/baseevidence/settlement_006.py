"""Synthetic settlement-006 Operations, Longevity & Owner-S3 Worksheet module for base-editing-evidence.

AI-assisted personal hobby and learning module. Emits and verifies:
1. Canonical ``operations-contribution/4`` JSON for ``base-editing-evidence``
   in the ``gene-editing-evidence`` zone using the vendored byte-exact
   ``baseevidence.settlement_006_contract`` contract and validator.
2. Non-authorizing ``owner-s3-adjudication-worksheet/1`` JSON covering both
   pending ``genomic_instability`` longevity links, cryptographically pinning
   ``examples/coverage-audit/report.json`` (23 studies / 54 observations:
   27 recorded / 27 undocumented ``null`` independent-unit counts), all 20/20
   Europe PMC receipts under ``data/*receipt*.json``, ``CORRECTION_SCOPE.md``,
   ``EDITOR_PRECISION_FUNCTION_COMPARISON.md``, and catalog inputs by exact
   relative path, SHA-256, and byte size.

Pure Python standard library only (Python 3.11 and 3.12 compatible, zero
``/workspace/`` host paths). Literature and evidence auditing ONLY: all weekly
task hours are synthetic and illustrative, ``capabilities`` stays empty (``[]``),
``longevity_links`` stays strictly grounded on ``genomic_instability`` with
``owner_review_status: "pending"`` and ``0`` ``E4_human_or_lifespan`` claims,
``BG-001..015`` remain UNRESOLVED, ``sustainability`` remains ``not_assessed``,
``physical_flight_ready`` remains ``false``, and ``habitability_assessed``
remains ``false``. No guide design, wet-lab DNA-editing protocol, dosing
instruction, therapeutic, clinical, cosmetic-enhancement, or agronomic
field-release claim is made.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

from baseevidence.coverage_audit import build_coverage_audit
from baseevidence.receipts import verification_summary
from baseevidence.settlement import REPO_NAME, ZONE_ID, _check_safe_output_path
from baseevidence.settlement_006_contract import (
    CONTRIBUTION_SCHEMA,
    OWNER_S3_WORKSHEET_SCHEMA,
    ContractError,
    canonical_json_bytes,
    canonicalize_contribution,
    load_scenario,
    load_strict_json,
    sha256_bytes,
    validate_contribution,
    validate_owner_s3_worksheet,
)

DEFAULT_SCENARIO_006_RELPATH = "examples/settlement-006/scenario.json"
DEFAULT_CONTRIBUTION_006_RELPATH = "examples/settlement-006/operations-contribution.json"
DEFAULT_WORKSHEET_006_RELPATH = "examples/settlement-006/owner-s3-worksheet.json"
DEFAULT_COVERAGE_AUDIT_RELPATH = "examples/coverage-audit/report.json"

EXPECTED_SCENARIO_006_BYTES = 16069
EXPECTED_SCENARIO_006_SHA256 = (
    "ede4fbba0218b1fc2a05c4cf329e0730f952c81094161a45395d13ed16e92ff8"
)
EXPECTED_CONTRACT_006_BYTES = 96957
EXPECTED_CONTRACT_006_SHA256 = (
    "334ecabac318a5b1de02e80c9c0de48862f680bea3ca8269428d02e5cadc6aca"
)

DEFAULT_GENERATED_BY_006 = (
    "PYTHONPATH=src python3 -B -m baseevidence.settlement_006 emit-settlement-006 "
    "--scenario examples/settlement-006/scenario.json "
    "--out examples/settlement-006/operations-contribution.json"
)
DEFAULT_WORKSHEET_GENERATED_BY_006 = (
    "PYTHONPATH=src python3 -B -m baseevidence.settlement_006 export-s3-worksheet "
    "--scenario examples/settlement-006/scenario.json "
    "--out examples/settlement-006/owner-s3-worksheet.json"
)

DOMAIN_ROLLUP_PIN_SHA256 = (
    "0373c0861d8019452e34b9c729861c8a0cf29452aaf8359279b133a2dbc26b1d"
)

TERRESTRIAL_AND_HABITAT_FARM_SITES: tuple[str, ...] = (
    "earth-subsurface",
    "earth-surface-rural-florida",
    "earth-underwater",
    "mars-subsurface",
    "moon-subsurface",
    "orbital-station",
    "sky-island",
)
EVIDENCE_REVIEW_SITES: tuple[str, ...] = (
    "deep-space-ship",
    "earth-subsurface",
    "earth-surface-rural-florida",
    "earth-underwater",
    "mars-subsurface",
    "moon-subsurface",
    "orbital-station",
    "sky-island",
)
EXCLUDED_SITES: tuple[str, ...] = ("satellite-platform",)

SCOPE_BOUNDARY_RECEIPTS: tuple[str, ...] = (
    "data/aging_metadata_receipt.json",
    "data/beacon_metadata_receipt.json",
    "data/beacon_response_receipt.json",
    "data/cancer_metadata_receipt.json",
    "data/human_trials_metadata_receipt.json",
    "data/metadata_receipt.json",
    "data/pigmentation_metadata_receipt.json",
    "data/progeria_fulltext_receipt.json",
    "data/progeria_metadata_receipt.json",
)

DISCLAIMER_006 = (
    "AI-assisted personal hobby and learning operations and longevity contribution "
    "for base-editing-evidence (settlement-006, zone gene-editing-evidence, "
    "14-repo active portfolio with 6 pruned settlement-004 repos recorded "
    "read-only in scenario.retired_repos, primary tie-break policy "
    "prefer_non_humanoid_stationary_first with standard retained for legacy "
    "comparison, and fail-closed owner-s3-adjudication-worksheet/1 verification). "
    "Literature and evidence auditing ONLY: all weekly task hours are synthetic "
    "and illustrative, capabilities stays empty ([]), longevity links remain "
    "strictly grounded on genomic_instability at literature_evidence_only with "
    "explicit evidence_depth grades (0 E4_human_or_lifespan claims) and "
    "owner_review_status='pending', paired with the non-authorizing adjudication "
    "packet in examples/settlement-006/owner-s3-worksheet.json. BG-001..015 "
    "remain UNRESOLVED, sustainability remains not_assessed, "
    "physical_flight_ready remains false, and habitability_assessed remains "
    "false. base-editing-evidence's coverage-audit "
    "(src/baseevidence/coverage_audit.py), verify-receipts "
    "(src/baseevidence/receipts.py), and export-desk-receipt "
    "(baseevidence-desk-receipt/1) serve as the active portfolio descriptive "
    "denominator and receipt anchor without emitting pooled effect sizes, "
    "risk-of-bias scores, or source-truth authentication. deep-space-ship is "
    "included only as comparative_transit_ledger evidence-review bookkeeping "
    "(bounded by habitat-resource-sandbox/examples/spaceship-concept-boundary.json) "
    "and excluded from crop-trait boundary audits. No owner laboratory work or "
    "personal source verification is implied, and no wet-lab DNA-editing "
    "protocol, guide design, therapeutic, clinical, cosmetic-enhancement, or "
    "agronomic release claim is made."
)

LONGEVITY_NOTE_006 = (
    "Literature-evidence-only audit strictly grounded on genomic_instability "
    "under the López-Otín et al. (2023) hallmarks framework with structured "
    "evidence_depth grading (0 E4_human_or_lifespan claims) and "
    "owner_review_status='pending' on every link, paired with the non-authorizing "
    "Owner-S3 adjudication packet in examples/settlement-006/owner-s3-worksheet.json: "
    "base-editing-evidence assigns E3_in_vivo_model to its audited published "
    "monogenic in-vivo/human-precedent precision and off-target evidence records "
    "(without generalizing monogenic rescue to ordinary aging) and "
    "E1_in_vitro_or_correlative to its somatic-mutation aging scope boundary "
    "(separating observational human somatic-mutation cohorts and cell-level "
    "conversion directions from aging-reversal claims). No telomere_attrition "
    "or epigenetic_alterations links are claimed or fabricated. Terrestrial plant "
    "crop-trait records, polygenic appearance/pigmentation scope boundaries, and "
    "portfolio denominator/receipt hygiene tasks stay strictly separate from "
    "human aging hallmarks (longevity_hallmarks=[]). Complementary in-silico "
    "CRISPR perturbation models (CellGemma, Arc State ST/SE, Arc Stack) are "
    "documented in docs/settlement-006.md strictly as transcriptional triage "
    "subordinate to measured editing and off-target denominators. No guide "
    "design, wet-lab DNA-editing protocol, therapeutic, clinical, cosmetic, or "
    "agronomic release claim is made."
)


def default_repo_root() -> Path:
    """Return the repository root directory containing src/ and examples/."""
    return Path(__file__).resolve().parents[2]


def _pin_file(repo_root: Path, relpath: str, note: str) -> dict[str, Any]:
    """Compute a deterministic SHA-256 + byte-length receipt pin for a repo-relative file."""
    target = repo_root / relpath
    if not target.is_file():
        raise ContractError(f"missing required evidence file for receipt pin: {relpath}")
    raw = target.read_bytes()
    return {
        "bytes": len(raw),
        "note": note,
        "path": relpath,
        "sha256": sha256_bytes(raw),
    }


def verify_catalog_and_receipts(repo_root: Path) -> dict[str, Any]:
    """Cross-verify live coverage-audit counts and all 20/20 Europe PMC receipts."""
    data_dir = repo_root / "data"
    outcomes_path = data_dir / "outcomes.json"
    studies_path = data_dir / "studies.json"
    plant_addendum_path = data_dir / "plant_addendum.json"
    coverage_report_path = repo_root / DEFAULT_COVERAGE_AUDIT_RELPATH

    live_audit = build_coverage_audit(
        outcomes_path,
        studies_path,
        plant_addendum_path=plant_addendum_path if plant_addendum_path.is_file() else None,
    )
    committed_audit, _ = load_strict_json(coverage_report_path)
    if committed_audit != live_audit:
        raise ContractError(
            f"{DEFAULT_COVERAGE_AUDIT_RELPATH} differs from live build_coverage_audit() output"
        )

    totals = live_audit["totals"]
    iu_cov = live_audit["independent_unit_coverage"]
    if totals["studies"] != 23 or totals["observations"] != 54:
        raise ContractError(
            f"unexpected coverage-audit totals: studies={totals['studies']}, "
            f"observations={totals['observations']}"
        )
    if (
        iu_cov["observations_with_independent_unit_count"] != 27
        or iu_cov["observations_with_undocumented_independent_unit_count"] != 27
    ):
        raise ContractError(
            "unexpected independent-unit coverage counts: "
            f"recorded={iu_cov['observations_with_independent_unit_count']}, "
            f"undocumented={iu_cov['observations_with_undocumented_independent_unit_count']}"
        )

    receipt_paths = sorted(data_dir.glob("*receipt*.json"))
    summary = verification_summary(receipt_paths)
    if summary["totals"]["receipts"] != 20 or summary["totals"]["verified"] != 20 or summary["totals"]["failed"] != 0:
        raise ContractError(
            f"Europe PMC receipt verification mismatch: {summary['totals']}"
        )

    studies_obj, _ = load_strict_json(studies_path)
    return {
        "coverage_audit": live_audit,
        "receipt_summary": summary,
        "receipt_relpaths": [f"data/{p.name}" for p in receipt_paths],
        "studies": studies_obj["studies"],
    }


def encode_settlement_006_contribution(contribution: dict[str, Any]) -> bytes:
    """Encode an operations-contribution/4 object to canonical UTF-8 LF JSON bytes."""
    return canonical_json_bytes(contribution)


def encode_owner_s3_worksheet(worksheet: dict[str, Any]) -> bytes:
    """Encode an owner-s3-adjudication-worksheet/1 object to canonical UTF-8 LF JSON bytes."""
    return canonical_json_bytes(worksheet)


def build_settlement_006_contribution(
    scenario_path: str | Path,
    *,
    repo_root: str | Path | None = None,
    generated_by: str = DEFAULT_GENERATED_BY_006,
) -> dict[str, Any]:
    """Build and strictly validate base-editing-evidence's operations-contribution/4 object."""
    scenario_file = Path(scenario_path)
    scenario, scenario_sha256 = load_scenario(scenario_file)
    resolved_root = Path(repo_root) if repo_root is not None else default_repo_root()

    verify_catalog_and_receipts(resolved_root)

    declared_sites = {site["site_id"] for site in scenario["sites"]}
    missing_sites = sorted(set(EVIDENCE_REVIEW_SITES) - declared_sites)
    if missing_sites:
        raise ContractError(
            "settlement-006 scenario missing expected evidence-review sites: "
            + ", ".join(missing_sites)
        )

    evidence_sites = list(EVIDENCE_REVIEW_SITES)
    farm_sites = list(TERRESTRIAL_AND_HABITAT_FARM_SITES)

    tasks: list[dict[str, Any]] = [
        {
            "task_id": f"{REPO_NAME}:automated-variant-offtarget-audit",
            "title": "Automated variant-batch, receipt, and off-target evidence audit",
            "zone_id": ZONE_ID,
            "site_ids": evidence_sites,
            "required_skills": ["data_review_evidence"],
            "safety_class": "S0_software_only",
            "hours_per_week": "2",
            "status": "evidence_only",
            "source_ref": "src/baseevidence/variants.py",
            "longevity_hallmarks": ["genomic_instability"],
        },
        {
            "task_id": f"{REPO_NAME}:crop-trait-evidence-boundary-audit",
            "title": "Automated crop-trait evidence rollup and plant-addendum denominator-gap check",
            "zone_id": ZONE_ID,
            "site_ids": farm_sites,
            "required_skills": ["data_review_evidence"],
            "safety_class": "S0_software_only",
            "hours_per_week": "1",
            "status": "evidence_only",
            "source_ref": "examples/plant-agriculture-rollup/report.json",
            "longevity_hallmarks": [],
        },
        {
            "task_id": f"{REPO_NAME}:human-evidence-adjudication-signoff",
            "title": "Human S3 evidence adjudication, denominator review, and boundary sign-off",
            "zone_id": ZONE_ID,
            "site_ids": evidence_sites,
            "required_skills": ["data_review_evidence"],
            "safety_class": "S3_crew_judgement_only",
            "hours_per_week": "1.5",
            "status": "evidence_only",
            "source_ref": DEFAULT_COVERAGE_AUDIT_RELPATH,
            "longevity_hallmarks": ["genomic_instability"],
        },
        {
            "task_id": f"{REPO_NAME}:portfolio-denominator-and-receipt-audit",
            "title": (
                "Automated portfolio coverage-audit denominator, Europe PMC "
                "verify-receipts, and export-desk-receipt provenance anchor check"
            ),
            "zone_id": ZONE_ID,
            "site_ids": evidence_sites,
            "required_skills": ["data_review_evidence"],
            "safety_class": "S0_software_only",
            "hours_per_week": "1",
            "status": "evidence_only",
            "source_ref": "src/baseevidence/coverage_audit.py",
            "longevity_hallmarks": [],
        },
    ]

    longevity_links: list[dict[str, Any]] = [
        {
            "link_id": f"{REPO_NAME}:somatic-mutation-aging-scope-boundary",
            "hallmarks": ["genomic_instability"],
            "approach": "gene_editing",
            "evidence_level": "literature_evidence_only",
            "evidence_depth": "E1_in_vitro_or_correlative",
            "owner_review_status": "pending",
            "description": (
                "Somatic mutation burden literature boundary separating observational "
                "human cohorts quantifying distributed age-acquired somatic mutation "
                "accumulation (clonal hematopoiesis and adult stem-cell mutation "
                "accumulation) and in-silico/cell-level conversion directions from "
                "monogenic disease-rescue precedents (progeria mouse laminopathy, "
                "CPS1, RDEB, KCNJ13, VERVE-102, YOLT-101, BEACON), while keeping "
                "polygenic appearance/pigmentation editing limits "
                "(tyr-ipsc-correction-2025, rice-seedcoat-cbe-2021, "
                "data/pigmentation_metadata_receipt.json) separate from healthy-adult "
                "modification. Bound for Owner-S3 adjudication in "
                "examples/settlement-006/owner-s3-worksheet.json. Explicitly rejects "
                "extrapolation from monogenic rescue to ordinary-aging reversal and "
                "makes no telomere_attrition, epigenetic_alterations, or "
                "E4_human_or_lifespan claim; no guide design, wet-lab DNA-editing "
                "protocol, therapeutic, or clinical readiness claim."
            ),
            "source_ref": "CORRECTION_SCOPE.md",
        },
        {
            "link_id": f"{REPO_NAME}:variant-correction-offtarget-audit",
            "hallmarks": ["genomic_instability"],
            "approach": "gene_editing",
            "evidence_level": "literature_evidence_only",
            "evidence_depth": "E3_in_vivo_model",
            "owner_review_status": "pending",
            "description": (
                "Literature-based auditing of published monogenic in-vivo and "
                "human-precedent evidence records (progeria mouse laminopathy, "
                "KCNJ13 retinal mouse model, ABE8e-Y149V HTI mouse bypass, "
                "nonhuman-primate PCSK9 liver delivery, single-patient CPS1 report, "
                "and phase 1/1-2 trials VERVE-102, YOLT-101, BEACON across 23 "
                "cataloged studies and 54 source-linked observations, 27 with "
                "recorded independent-unit counts and 27 undocumented null) alongside "
                "declared ABE/CBE conversion directions, intended-only vs. "
                "allele-fraction denominators, and guide-dependent/guide-independent "
                "DNA, RNA, and structural-DNA off-target findings, audited without "
                "generalizing monogenic rescue to ordinary aging and bound with all "
                "20/20 Europe PMC receipts in "
                "examples/settlement-006/owner-s3-worksheet.json. Evidence-only "
                "auditing with 0 E4_human_or_lifespan claims and no guide design, "
                "wet-lab DNA-editing protocol, therapeutic claim, or clinical readiness."
            ),
            "source_ref": "EDITOR_PRECISION_FUNCTION_COMPARISON.md",
        },
    ]

    dependencies: list[dict[str, str]] = [
        {
            "on_repo": "bioprinting-workbench",
            "reason": (
                "Link-only cross-reference counterparty (bio-lab zone) matching "
                "bioprinting-workbench/docs/BASE_EDITING_CONTEXT.md (and "
                "bioprinting-workbench/docs/base-editing-snapshot.json), where "
                "bioprinting-workbench's genome-restore ideas-desk entry cites "
                "base-editing-evidence's descriptive 23-study / 54-observation census "
                "(27 observations with recorded independent-unit counts, 27 "
                "undocumented null; descriptive_only=true, confirmatory_claim_allowed=false, "
                "risk_of_bias_score_emitted=false; outcome-domain-rollup/1 SHA-256 "
                f"pin {DOMAIN_ROLLUP_PIN_SHA256}; linked unfetched plant correction "
                "PMID 40275090) without copying source cards or upgrading any "
                "genome-restore verdict; no wet-lab editing, bioprinting, or clinical "
                "claims cross the boundary."
            ),
        },
        {
            "on_repo": "geroscience-compound-atlas",
            "reason": (
                "Citation-audit and Owner-S3 adjudication provenance counterparty "
                "(medical-research zone) aligning base-editing-evidence's portfolio "
                "denominator and receipt anchor—coverage-audit "
                "(src/baseevidence/coverage_audit.py), Europe PMC SHA-256 "
                "verify-receipts (src/baseevidence/receipts.py), export-desk-receipt "
                "(baseevidence-desk-receipt/1), and owner-s3-adjudication-worksheet/1—"
                "with geroscience-compound-atlas's identifier-audit, probability "
                "calibration audit, and hash-pinned dossier discipline; no external "
                "compound scores, protocols, or aging-reversal claims are imported."
            ),
        },
        {
            "on_repo": "habitat-resource-sandbox",
            "reason": (
                f"Provides the canonical settlement-operations-scenario/4 9-site / "
                f"14-active-repo (plus 6 read-only retired_repos) contract "
                f"(sha256={scenario_sha256}) with primary tie-break policy "
                "prefer_non_humanoid_stationary_first, fail-closed "
                "owner-s3-adjudication-worksheet/1 validation, the frozen 5/5 "
                "comparative synthetic transit ledgers "
                "(habitat-resource-sandbox/examples/settlement-004/deep-space-ship-ledgers-v2.json "
                "bounded by habitat-resource-sandbox/examples/spaceship-concept-boundary.json), "
                "and crew performer capacities required for S3_crew_judgement_only "
                "evidence adjudication across the 8 crewed sites; "
                "physical_flight_ready=false and habitability_assessed=false."
            ),
        },
        {
            "on_repo": "iris-color-without-contacts",
            "reason": (
                "Shared non-pooling denominator, byte-hashed receipt discipline, and "
                "pigmentation scope-boundary counterparty (medical-research zone) "
                "aligning base-editing-evidence's portfolio denominator and receipt "
                "anchor—coverage-audit (src/baseevidence/coverage_audit.py, keeping "
                "undocumented denominators null rather than zero without pooling), "
                "verify-receipts (src/baseevidence/receipts.py), and "
                "export-desk-receipt (baseevidence-desk-receipt/1)—with "
                "iris-color-without-contacts's non-pooled per-scenario strata auditing "
                "and SHA-256 desk receipts, while keeping base-editing-evidence's "
                "polygenic appearance/pigmentation editing boundary "
                "(CORRECTION_SCOPE.md, data/pigmentation_metadata_receipt.json, "
                "tyr-ipsc-correction-2025, rice-seedcoat-cbe-2021) strictly separate "
                "from non-clinical cosmetic ocular washout modeling; no enhancement, "
                "ocular-delivery, or clinical claim is made."
            ),
        },
        {
            "on_repo": "regen-workbench",
            "reason": (
                "Cross-study Research Desk (medical-research zone) counterparty for "
                "SHA-256 provenance receipt custody (export-desk-receipt / "
                "baseevidence-desk-receipt/1), portfolio denominator and receipt "
                "anchor indexing (coverage-audit and verify-receipts), and "
                "complementary in-silico CRISPR perturbation triage boundaries "
                "(CellGemma, Arc State ST/SE, Arc Stack kept strictly subordinate to "
                "measured editing and off-target denominators); no external clinical "
                "or rejuvenation claims are imported."
            ),
        },
        {
            "on_repo": "rural-florida-agriculture",
            "reason": (
                "Cross-repo link-only crop-trait evidence boundary handoff consumer "
                "(farm zone, covering terrestrial field site earth-surface-rural-florida "
                "and controlled-environment habitat farms across the 7 farm sites, "
                "excluding deep-space-ship and satellite-platform) referencing "
                "examples/plant-agriculture-rollup/report.json and "
                "examples/settlement-002/site-evidence-gaps.json; agronomic, irrigation, "
                "environmental-control, and field-release domains remain strictly "
                "separate (agronomic_or_field_efficacy_established=false, "
                "substitutes_for_environmental_control=false, "
                "guide_design_or_protocol_provided=false)."
            ),
        },
        {
            "on_repo": "uniStemCourseSimulators",
            "reason": (
                "STEM training-center counterparty tracking shared literature citation "
                "identifiers (including linked author-correction PMID 40275090 for "
                "plant-cbe-2017) and evidence-scope literacy boundaries as link-only "
                "references; no guide-design or wet-lab protocol training."
            ),
        },
    ]

    gates: list[str] = [
        (
            "Owner review and S3 adjudication of synthetic settlement-006 operations "
            "contribution and both genomic_instability longevity links remain pending "
            "(owner_review_status='pending', 0 E4_human_or_lifespan claims, "
            "non-authorizing packet at examples/settlement-006/owner-s3-worksheet.json "
            "with authorizing=false, human_adjudication_required=true, and "
            "agent_self_sign_forbidden=true; AI-assisted personal hobby and learning "
            "project; no owner laboratory work or personal source verification implied)."
        ),
        (
            "BG-001..015 remain UNRESOLVED (human authority required; "
            "constructionBlocked=true, nonHabitable=true); sustainability remains "
            "not_assessed across all 9 settlement-006 sites; deep-space-ship remains "
            "in comparative_transit_ledger bookkeeping via frozen 5/5 synthetic "
            "ledgers in habitat-resource-sandbox/examples/settlement-004/deep-space-ship-ledgers-v2.json "
            "bounded by habitat-resource-sandbox/examples/spaceship-concept-boundary.json "
            "with physical_flight_ready=false and habitability_assessed=false."
        ),
        (
            "Active portfolio denominator and receipt anchor: base-editing-evidence "
            "serves as the active portfolio descriptive denominator and receipt anchor "
            "via coverage-audit (src/baseevidence/coverage_audit.py, "
            "baseevidence-coverage-audit/1, descriptive_only=true, "
            "confirmatory_claim_allowed=false, risk_of_bias_score_emitted=false, "
            "23 studies / 54 observations: 27 recorded vs. 27 undocumented null "
            "independent-unit counts), verify-receipts (src/baseevidence/receipts.py, "
            "baseevidence-receipt-verification/1, 20/20 Europe PMC receipts "
            "structurally verified), and export-desk-receipt "
            "(src/baseevidence/plant_addendum.py, baseevidence-desk-receipt/1). "
            "All live dependencies target only the 14 active contributing_repos; "
            "all 6 pruned settlement-004 repos stay read-only in scenario.retired_repos."
        ),
        (
            "Literature and evidence auditing ONLY: no guide design, wet-lab "
            "DNA-editing protocol, transformation procedure, dosing instruction, "
            "therapeutic claim, clinical readiness, cosmetic-enhancement claim, or "
            "agronomic field-release claim is emitted."
        ),
        (
            "All weekly task hours (hours_per_week) are synthetic illustrative "
            "assumptions for operations-scheduling modeling only (primary tie-break "
            "policy prefer_non_humanoid_stationary_first); base-editing-evidence "
            "contributes capabilities=[] and relies on external crew "
            "(S3_crew_judgement_only) and software-agent or crew (S0_software_only) "
            "performer capacity."
        ),
        (
            "Cross-repo crop-trait evidence handoff to rural-florida-agriculture "
            "(scoped to the 7 terrestrial and habitat farm sites including "
            "earth-surface-rural-florida, excluding deep-space-ship and "
            "satellite-platform) stays link-only with "
            "agronomic_or_field_efficacy_established=false, "
            "substitutes_for_environmental_control=false, "
            "guide_design_or_protocol_provided=false, 0/3 plant observations with "
            "documented independent-unit counts, 12 undocumented addendum "
            "denominator-gap fields, and linked unfetched author-correction "
            "identifier PMID 40275090 (DOI 10.1038/s41587-025-02671-3)."
        ),
        (
            "Cross-repo link-only boundaries with bioprinting-workbench "
            "(bioprinting-workbench/docs/BASE_EDITING_CONTEXT.md, domain-rollup "
            f"SHA-256 pin {DOMAIN_ROLLUP_PIN_SHA256}, no upgrade of genome-restore "
            "verdicts), geroscience-compound-atlas (citation-audit and S3 worksheet "
            "provenance discipline without importing external compound rankings or "
            "aging-reversal claims), iris-color-without-contacts (shared non-pooling "
            "denominator and byte-hashed receipt discipline plus polygenic "
            "pigmentation scope boundary), and regen-workbench (in-silico CRISPR "
            "perturbation models kept strictly subordinate to measured editing and "
            "off-target denominators) stay strictly methodological and link-only."
        ),
        (
            "Longevity links remain strictly grounded on genomic_instability at "
            "literature_evidence_only with explicit evidence_depth grades and "
            "owner_review_status='pending' (0 E4_human_or_lifespan claims): "
            "E3_in_vivo_model covers audited monogenic in-vivo/human-precedent "
            "records without generalizing to ordinary aging, while "
            "E1_in_vitro_or_correlative covers the observational somatic-mutation "
            "aging scope boundary rejecting extrapolation from monogenic rescue to "
            "aging reversal; no telomere_attrition or epigenetic_alterations links "
            "are fabricated."
        ),
        (
            "Uncrewed satellite-platform is excluded from all base-editing-evidence "
            "tasks; comparative_transit_ledger deep-space-ship is included in "
            "automated-variant-offtarget-audit, portfolio-denominator-and-receipt-audit, "
            "and human-evidence-adjudication-signoff only and excluded from "
            "crop-trait-evidence-boundary-audit."
        ),
    ]

    contribution = canonicalize_contribution(
        {
            "schema": CONTRIBUTION_SCHEMA,
            "scenario_id": scenario["scenario_id"],
            "scenario_sha256": scenario_sha256,
            "repo": REPO_NAME,
            "zone_id": ZONE_ID,
            "generated_by": generated_by,
            "disclaimer": DISCLAIMER_006,
            "tasks": tasks,
            "capabilities": [],
            "longevity_links": longevity_links,
            "longevity_note": LONGEVITY_NOTE_006,
            "gates": gates,
            "dependencies": dependencies,
        }
    )

    errors = validate_contribution(
        contribution,
        scenario,
        scenario_sha256,
        repo_root=resolved_root,
        raise_on_error=False,
    )
    if errors:
        raise ContractError(
            "Built settlement-006 contribution failed validation: " + "; ".join(errors),
            errors=errors,
        )
    return contribution


def build_owner_s3_worksheet(
    scenario_path: str | Path,
    *,
    repo_root: str | Path | None = None,
    contribution: dict[str, Any] | None = None,
    generated_by: str = DEFAULT_WORKSHEET_GENERATED_BY_006,
) -> dict[str, Any]:
    """Build and strictly validate base-editing-evidence's owner-s3-adjudication-worksheet/1."""
    scenario_file = Path(scenario_path)
    scenario, scenario_sha256 = load_scenario(scenario_file)
    resolved_root = Path(repo_root) if repo_root is not None else default_repo_root()

    verified = verify_catalog_and_receipts(resolved_root)
    if contribution is None:
        contribution = build_settlement_006_contribution(scenario_file, repo_root=resolved_root)
    contrib_bytes = encode_settlement_006_contribution(contribution)
    contrib_sha256 = sha256_bytes(contrib_bytes)

    links_by_id = {link["link_id"]: link for link in contribution["longevity_links"]}
    variant_link = links_by_id[f"{REPO_NAME}:variant-correction-offtarget-audit"]
    somatic_link = links_by_id[f"{REPO_NAME}:somatic-mutation-aging-scope-boundary"]

    receipt_scopes: dict[str, str] = {}
    for relpath in verified["receipt_relpaths"]:
        obj, _ = load_strict_json(resolved_root / relpath)
        receipt_scopes[relpath] = str(obj.get("scope", "Europe PMC receipt"))

    all_receipt_pins = [
        _pin_file(
            resolved_root,
            relpath,
            f"Europe PMC receipt ({receipt_scopes[relpath]})",
        )
        for relpath in verified["receipt_relpaths"]
    ]
    scope_receipt_pins = [
        _pin_file(
            resolved_root,
            relpath,
            f"Europe PMC receipt ({receipt_scopes[relpath]})",
        )
        for relpath in SCOPE_BOUNDARY_RECEIPTS
    ]

    variant_pins = [
        _pin_file(
            resolved_root,
            "EDITOR_PRECISION_FUNCTION_COMPARISON.md",
            "Focused comparison of primary base-editing precision, off-target, and recovered-function studies.",
        ),
        _pin_file(
            resolved_root,
            DEFAULT_COVERAGE_AUDIT_RELPATH,
            "Coverage-audit snapshot (23 studies / 54 observations: 27 recorded, 27 undocumented null independent-unit counts; descriptive_only=true).",
        ),
        _pin_file(
            resolved_root,
            "data/studies.json",
            "Catalog of 23 base-editing and somatic-mutation studies across 6 evidence stages.",
        ),
        _pin_file(
            resolved_root,
            "data/outcomes.json",
            "Catalog of 54 source-linked observations across 11 outcome domains (27 recorded / 27 null independent-unit counts).",
        ),
        _pin_file(
            resolved_root,
            "data/plant_addendum.json",
            "Additive plant errata and agricultural boundary metadata (linked unfetched author-correction PMID 40275090).",
        ),
        *all_receipt_pins,
    ]
    variant_pins.sort(key=lambda item: item["path"])

    somatic_pins = [
        _pin_file(
            resolved_root,
            "CORRECTION_SCOPE.md",
            "Correction-direction scope boundary covering cancer, aging, and polygenic appearance/pigmentation traits.",
        ),
        _pin_file(
            resolved_root,
            DEFAULT_COVERAGE_AUDIT_RELPATH,
            "Coverage-audit snapshot (23 studies / 54 observations: 27 recorded, 27 undocumented null independent-unit counts; descriptive_only=true).",
        ),
        _pin_file(
            resolved_root,
            "data/studies.json",
            "Catalog of 23 studies keeping observational human somatic-mutation cohorts distinct from monogenic disease models.",
        ),
        _pin_file(
            resolved_root,
            "data/outcomes.json",
            "Catalog of 54 source-linked observations keeping observational cohort findings distinct from intervention outcomes.",
        ),
        *scope_receipt_pins,
    ]
    somatic_pins.sort(key=lambda item: item["path"])

    studies_by_id = {s["id"]: s for s in verified["studies"]}
    variant_study_ids = (
        "cbe-fidelity-2020",
        "col7a1-rdeb-2022",
        "kcnj13-retina-2023",
        "abe8e-y149v-2026",
        "progeria-mice-2021",
        "cps1-case-2025",
        "pcsk9-primates-2021",
        "pcsk9-macaques-2021",
        "pcsk9-vereve102-humans-2026",
        "pcsk9-yolt101-humans-2026",
        "sickle-beacon-risto-2026",
    )
    somatic_study_ids = (
        "clonal-hematopoiesis-2014",
        "stemcell-mutation-accumulation-2016",
        "progeria-mice-2021",
        "tyr-ipsc-correction-2025",
        "rice-seedcoat-cbe-2021",
    )

    def _study_citations(ids: tuple[str, ...]) -> list[str]:
        out: list[str] = []
        for sid in ids:
            st = studies_by_id[sid]
            out.append(f"{sid} [{st['stage']}]: {st['title']} ({st['source_url']})")
        return out

    worksheet_links: list[dict[str, Any]] = [
        {
            "link_id": variant_link["link_id"],
            "repo": REPO_NAME,
            "hallmarks": list(variant_link["hallmarks"]),
            "approach": variant_link["approach"],
            "evidence_level": variant_link["evidence_level"],
            "current_evidence_tier": variant_link["evidence_depth"],
            "current_owner_review_status": "pending",
            "proposed_owner_decision": None,
            "reviewer_identity": None,
            "review_date_utc": None,
            "full_text_checked": False,
            "priority_rank": 1,
            "description": variant_link["description"],
            "target_claim": (
                "Published monogenic in-vivo animal disease models (progeria mouse "
                "laminopathy, KCNJ13 retinal RPE mouse, ABE8e-Y149V HTI mouse bypass, "
                "NHP PCSK9 liver editing) and early human disease-specific precedents "
                "(single-patient CPS1 report, phase 1/1-2 trials VERVE-102, YOLT-101, "
                "BEACON) document locus-specific genomic editing with explicit "
                "intended-only vs. allele-fraction denominators and off-target "
                "tradeoffs, capped strictly at E3_in_vivo_model without generalizing "
                "monogenic rescue to ordinary aging."
            ),
            "source_refs": [
                "EDITOR_PRECISION_FUNCTION_COMPARISON.md",
                DEFAULT_COVERAGE_AUDIT_RELPATH,
                "data/studies.json",
                "data/outcomes.json",
                "data/plant_addendum.json",
            ],
            "receipt_pins": variant_pins,
            "citations": _study_citations(variant_study_ids),
            "falsification_criteria": [
                "Owner full-text check finds that cited monogenic rescue or phase 1/1-2 biomarker readouts misstate edited-cell fractions as bulk allele fractions or omit severe off-target/structural DNA events.",
                "Retraction, major erratum, or unresolved author correction (including linked unfetched plant correction PMID 40275090 where applicable to catalog metadata) invalidates core recorded precision or functional outcomes.",
                "Any wording conflates monogenic disease rescue (progeria laminopathy, CPS1, PCSK9, sickle-cell) with ordinary-aging reversal or implies E4_human_or_lifespan status.",
                "Audit of the 27/54 undocumented (null) independent-unit denominators reveals insufficient primary animal/patient replication to sustain E3_in_vivo_model.",
            ],
            "claim_limits": [
                "Strictly capped at E3_in_vivo_model; zero E4_human_or_lifespan claims allowed.",
                "Catalog coverage is descriptive only (23 studies / 54 observations: 27 recorded independent-unit counts, 27 undocumented null; descriptive_only=true, confirmatory_claim_allowed=false, risk_of_bias_score_emitted=false).",
                "All 20/20 Europe PMC receipts prove structural retrieval integrity only, never owner verification of primary full-text truth.",
                "No guide design, editor selection ranking, wet-lab DNA-editing protocol, dosing instruction, therapeutic claim, or clinical readiness is asserted.",
            ],
            "open_questions": [
                "After owner full-text inspection of the 27/54 observations with null independent-unit counts, should E3_in_vivo_model be retained with explicit denominator caveats or downgraded?",
                "Should open-label phase 1/1-2 biomarker trials (VERVE-102, YOLT-101, BEACON) remain grouped strictly under E3_in_vivo_model claim limits pending multi-year clinical outcome trials?",
            ],
            "adjudication_options": [
                "confirm_E3_in_vivo_model_with_claim_limits",
                "downgrade_to_E2_target_engagement",
                "downgrade_to_E1_in_vitro_or_correlative",
                "withhold_at_E0_pending_full_text_audit",
            ],
        },
        {
            "link_id": somatic_link["link_id"],
            "repo": REPO_NAME,
            "hallmarks": list(somatic_link["hallmarks"]),
            "approach": somatic_link["approach"],
            "evidence_level": somatic_link["evidence_level"],
            "current_evidence_tier": somatic_link["evidence_depth"],
            "current_owner_review_status": "pending",
            "proposed_owner_decision": None,
            "reviewer_identity": None,
            "review_date_utc": None,
            "full_text_checked": False,
            "priority_rank": 2,
            "description": somatic_link["description"],
            "target_claim": (
                "Observational human cohorts (Jaiswal et al. 2014 clonal hematopoiesis; "
                "Blokzijl et al. 2016 adult stem-cell somatic mutation accumulation) "
                "document distributed age-acquired somatic mutation burden as an "
                "E1_in_vitro_or_correlative scope boundary that explicitly rejects "
                "extrapolating monogenic disease rescue or polygenic appearance edits "
                "to ordinary-aging reversal or healthy-adult modification."
            ),
            "source_refs": [
                "CORRECTION_SCOPE.md",
                DEFAULT_COVERAGE_AUDIT_RELPATH,
                "data/studies.json",
                "data/outcomes.json",
            ],
            "receipt_pins": somatic_pins,
            "citations": _study_citations(somatic_study_ids),
            "falsification_criteria": [
                "Owner full-text check of Jaiswal et al. (2014) or Blokzijl et al. (2016) finds that observational somatic-mutation rates or cohort counts in data/studies.json misrepresent the published human cohort data.",
                "Any claim in CORRECTION_SCOPE.md or downstream summaries treats observational somatic-mutation burden as a targetable editing list or extrapolates monogenic progeria laminopathy rescue to ordinary aging.",
                "Any text blurs the boundary separating polygenic appearance/pigmentation precedents (tyr-ipsc-correction-2025, rice-seedcoat-cbe-2021) from healthy-adult enhancement or germline modification.",
            ],
            "claim_limits": [
                "Strictly capped at E1_in_vitro_or_correlative; zero E4_human_or_lifespan claims allowed.",
                "Observational human somatic-mutation cohorts establish distributed mutation accumulation only — no editing intervention, targetable lesion list, or causal aging-reversal evidence.",
                "No telomere_attrition or epigenetic_alterations links are claimed or fabricated.",
                "No guide design, wet-lab protocol, cosmetic-enhancement proposal, or clinical readiness claim is made.",
            ],
            "open_questions": [
                "Does CORRECTION_SCOPE.md state the distinction between distributed mosaic somatic mutations and single-lesion monogenic precedents strictly enough for owner sign-off at E1_in_vitro_or_correlative?",
            ],
            "adjudication_options": [
                "confirm_E1_in_vitro_or_correlative_with_claim_limits",
                "downgrade_to_E0_hypothesis_or_slogan",
                "keep_pending_for_full_text_check",
            ],
        },
    ]

    worksheet: dict[str, Any] = {
        "schema_version": OWNER_S3_WORKSHEET_SCHEMA,
        "scenario_id": scenario["scenario_id"],
        "scenario_sha256": scenario_sha256,
        "repo": REPO_NAME,
        "zone_id": ZONE_ID,
        "authorizing": False,
        "human_adjudication_required": True,
        "agent_self_sign_forbidden": True,
        "generated_by": generated_by,
        "source_contribution_path": DEFAULT_CONTRIBUTION_006_RELPATH,
        "source_contribution_sha256": contrib_sha256,
        "source_contribution_bytes": len(contrib_bytes),
        "disclaimer": (
            "Non-authorizing Owner-S3 adjudication worksheet for base-editing-evidence "
            "(settlement-006; AI-assisted personal hobby and learning project). "
            "Agent self-signing is strictly forbidden: proposed_owner_decision, "
            "reviewer_identity, and review_date_utc MUST remain null and "
            "full_text_checked MUST remain false until the human owner independently "
            "reads the pinned primary sources and records an adjudication in a "
            "human-authored review. Zero E4_human_or_lifespan claims. No wet-lab "
            "protocol, guide design, or clinical readiness is claimed."
        ),
        "instructions": [
            "1. Verify that every pinned SHA-256 and byte length matches the committed repository files via `PYTHONPATH=src python3 -B -m baseevidence.settlement_006 check`.",
            "2. Review examples/coverage-audit/report.json (23 studies / 54 observations: 27 recorded vs. 27 undocumented null independent-unit counts), all 20/20 Europe PMC receipts, CORRECTION_SCOPE.md, and EDITOR_PRECISION_FUNCTION_COMPARISON.md.",
            "3. Inspect primary full texts for each link before deciding whether to retain, downgrade, or withhold each evidence tier; never promote monogenic animal or short-term biomarker trials to E4_human_or_lifespan.",
            "4. Record human adjudication only in an owner-authored review artifact — never allow an AI agent to populate reviewer_identity, review_date_utc, proposed_owner_decision, or full_text_checked=true.",
        ],
        "summary": {
            "pending_link_count": len(worksheet_links),
            "e4_claim_count": 0,
            "hallmarks": ["genomic_instability"],
            "coverage_audit": {
                "report_path": DEFAULT_COVERAGE_AUDIT_RELPATH,
                "studies": 23,
                "observations": 54,
                "recorded_independent_unit_counts": 27,
                "undocumented_null_independent_unit_counts": 27,
                "descriptive_only": True,
                "confirmatory_claim_allowed": False,
                "risk_of_bias_score_emitted": False,
            },
            "europe_pmc_receipts": {
                "total": 20,
                "verified": 20,
                "failed": 0,
                "all_20_pinned": True,
            },
            "pinned_scope_docs": [
                "CORRECTION_SCOPE.md",
                "EDITOR_PRECISION_FUNCTION_COMPARISON.md",
            ],
        },
        "gates": [
            "authorizing=false, human_adjudication_required=true, agent_self_sign_forbidden=true.",
            "Both genomic_instability links remain owner_review_status='pending' with 0 E4_human_or_lifespan claims.",
            "BG-001..015 remain UNRESOLVED, sustainability=not_assessed, physical_flight_ready=false, habitability_assessed=false.",
        ],
        "links": worksheet_links,
    }

    errors = validate_owner_s3_worksheet(
        worksheet,
        repo_root=resolved_root,
        raise_on_error=False,
    )
    if errors:
        raise ContractError(
            "Built settlement-006 Owner-S3 worksheet failed validation: " + "; ".join(errors),
            errors=errors,
        )
    return worksheet


def write_settlement_006_contribution(
    contribution: dict[str, Any],
    out_path: str | Path,
    *,
    overwrite: bool = False,
) -> bytes:
    """Write canonical UTF-8 LF JSON bytes without following symlinks."""
    target = Path(out_path)
    _check_safe_output_path(target)
    if not overwrite and target.exists():
        raise ValueError(
            f"Output path already exists; settlement-006 exports are append-only: {target}"
        )
    encoded = encode_settlement_006_contribution(contribution)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(encoded)
    return encoded


def write_owner_s3_worksheet(
    worksheet: dict[str, Any],
    out_path: str | Path,
    *,
    overwrite: bool = False,
) -> bytes:
    """Write canonical UTF-8 LF Owner-S3 worksheet JSON bytes without following symlinks."""
    target = Path(out_path)
    _check_safe_output_path(target)
    if not overwrite and target.exists():
        raise ValueError(
            f"Output path already exists; Owner-S3 worksheet exports are append-only: {target}"
        )
    encoded = encode_owner_s3_worksheet(worksheet)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(encoded)
    return encoded


def _cmd_emit_contribution(args: argparse.Namespace) -> int:
    repo_root = Path(args.repo_root)
    scenario_path = Path(args.scenario)
    try:
        contribution = build_settlement_006_contribution(scenario_path, repo_root=repo_root)
        if args.out is not None:
            encoded = write_settlement_006_contribution(
                contribution, args.out, overwrite=bool(args.overwrite)
            )
            print(
                f"Wrote {args.out} ({len(encoded)} bytes, sha256={sha256_bytes(encoded)})"
            )
        else:
            encoded = encode_settlement_006_contribution(contribution)
            print(encoded.decode("utf-8"), end="")
    except (OSError, ValueError, ContractError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    return 0


def _cmd_export_worksheet(args: argparse.Namespace) -> int:
    repo_root = Path(args.repo_root)
    scenario_path = Path(args.scenario)
    try:
        worksheet = build_owner_s3_worksheet(scenario_path, repo_root=repo_root)
        if args.out is not None:
            encoded = write_owner_s3_worksheet(
                worksheet, args.out, overwrite=bool(args.overwrite)
            )
            print(
                f"Wrote {args.out} ({len(encoded)} bytes, sha256={sha256_bytes(encoded)})"
            )
        else:
            encoded = encode_owner_s3_worksheet(worksheet)
            print(encoded.decode("utf-8"), end="")
    except (OSError, ValueError, ContractError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    return 0


def _cmd_check(args: argparse.Namespace) -> int:
    repo_root = Path(args.repo_root)
    scenario_path = Path(args.scenario)
    contrib_path = Path(args.contribution)
    worksheet_path = Path(args.worksheet)
    contract_path = Path(__file__).resolve().with_name("settlement_006_contract.py")
    try:
        contract_raw = contract_path.read_bytes()
        if (
            len(contract_raw) != EXPECTED_CONTRACT_006_BYTES
            or sha256_bytes(contract_raw) != EXPECTED_CONTRACT_006_SHA256
        ):
            print(
                f"DRIFT: vendored contract mismatch (bytes={len(contract_raw)}, "
                f"sha256={sha256_bytes(contract_raw)})",
                file=sys.stderr,
            )
            return 2

        scenario, scenario_sha = load_scenario(scenario_path)
        scenario_raw = scenario_path.read_bytes()
        if (
            len(scenario_raw) != EXPECTED_SCENARIO_006_BYTES
            or scenario_sha != EXPECTED_SCENARIO_006_SHA256
        ):
            print(
                f"DRIFT: vendored scenario mismatch (bytes={len(scenario_raw)}, "
                f"sha256={scenario_sha})",
                file=sys.stderr,
            )
            return 2

        rebuilt_contrib = build_settlement_006_contribution(scenario_path, repo_root=repo_root)
        rebuilt_contrib_bytes = encode_settlement_006_contribution(rebuilt_contrib)
        committed_contrib_obj, committed_contrib_bytes = load_strict_json(contrib_path)
        if rebuilt_contrib_bytes != committed_contrib_bytes:
            print(
                f"DRIFT: {contrib_path} differs from re-emitted bytes "
                f"(committed={sha256_bytes(committed_contrib_bytes)}, "
                f"rebuilt={sha256_bytes(rebuilt_contrib_bytes)})",
                file=sys.stderr,
            )
            return 2

        c_errors = validate_contribution(
            committed_contrib_obj,
            scenario,
            scenario_sha,
            repo_root=repo_root,
            raise_on_error=False,
        )
        if c_errors:
            print(f"INVALID: {contrib_path}", file=sys.stderr)
            for err in c_errors:
                print(f"- {err}", file=sys.stderr)
            return 2

        rebuilt_ws = build_owner_s3_worksheet(
            scenario_path, repo_root=repo_root, contribution=rebuilt_contrib
        )
        rebuilt_ws_bytes = encode_owner_s3_worksheet(rebuilt_ws)
        committed_ws_obj, committed_ws_bytes = load_strict_json(worksheet_path)
        if rebuilt_ws_bytes != committed_ws_bytes:
            print(
                f"DRIFT: {worksheet_path} differs from re-emitted bytes "
                f"(committed={sha256_bytes(committed_ws_bytes)}, "
                f"rebuilt={sha256_bytes(rebuilt_ws_bytes)})",
                file=sys.stderr,
            )
            return 2

        w_errors = validate_owner_s3_worksheet(
            committed_ws_obj,
            repo_root=repo_root,
            raise_on_error=False,
        )
        if w_errors:
            print(f"INVALID: {worksheet_path}", file=sys.stderr)
            for err in w_errors:
                print(f"- {err}", file=sys.stderr)
            return 2
    except (OSError, ValueError, ContractError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    print(
        f"OK: contribution={sha256_bytes(committed_contrib_bytes)[:12]} "
        f"({len(committed_contrib_bytes)} B, tasks={len(committed_contrib_obj['tasks'])}, "
        f"links={len(committed_contrib_obj['longevity_links'])}), "
        f"worksheet={sha256_bytes(committed_ws_bytes)[:12]} "
        f"({len(committed_ws_bytes)} B, links={len(committed_ws_obj['links'])}, "
        f"authorizing={committed_ws_obj['authorizing']})"
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    """Build the pure-stdlib settlement-006 CLI parser."""
    repo_root = default_repo_root()
    parser = argparse.ArgumentParser(
        description=(
            "Emit and verify settlement-006 operations-contribution/4 and "
            "owner-s3-adjudication-worksheet/1 artifacts for base-editing-evidence."
        )
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_emit = sub.add_parser(
        "emit-settlement-006",
        help="Emit canonical examples/settlement-006/operations-contribution.json.",
    )
    p_emit.add_argument("--scenario", default=str(repo_root / DEFAULT_SCENARIO_006_RELPATH))
    p_emit.add_argument("--out", default=None)
    p_emit.add_argument("--repo-root", default=str(repo_root))
    p_emit.add_argument("--overwrite", action="store_true")
    p_emit.set_defaults(func=_cmd_emit_contribution)

    p_ws = sub.add_parser(
        "export-s3-worksheet",
        help="Emit canonical non-authorizing examples/settlement-006/owner-s3-worksheet.json.",
    )
    p_ws.add_argument("--scenario", default=str(repo_root / DEFAULT_SCENARIO_006_RELPATH))
    p_ws.add_argument("--out", default=None)
    p_ws.add_argument("--repo-root", default=str(repo_root))
    p_ws.add_argument("--overwrite", action="store_true")
    p_ws.set_defaults(func=_cmd_export_worksheet)

    p_chk = sub.add_parser(
        "check",
        help="Verify pinned contract/scenario, coverage-audit, 20/20 receipts, contribution, and S3 worksheet.",
    )
    p_chk.add_argument("--scenario", default=str(repo_root / DEFAULT_SCENARIO_006_RELPATH))
    p_chk.add_argument("--contribution", default=str(repo_root / DEFAULT_CONTRIBUTION_006_RELPATH))
    p_chk.add_argument("--worksheet", default=str(repo_root / DEFAULT_WORKSHEET_006_RELPATH))
    p_chk.add_argument("--repo-root", default=str(repo_root))
    p_chk.set_defaults(func=_cmd_check)

    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
