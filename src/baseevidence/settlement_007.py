"""Synthetic settlement-007 Operations, Longevity & Virtual-Cell Hooks module for base-editing-evidence.

AI-assisted personal hobby and learning module. Emits and verifies:
- Canonical ``operations-contribution/5`` JSON for ``base-editing-evidence``
  in the ``gene-editing-evidence`` zone using the vendored byte-exact
  ``baseevidence.settlement_007_contract`` contract and validator, keeping
  ``genomic_instability`` only (``2`` pending empirical links, ``0`` ``E4``),
  adding four fail-closed ``virtual_cell_tool_hooks`` covering ``cellgemma``,
  ``arc-state-st``, and ``arc-stack`` anchored to the audited monogenic
  dry-run fixtures under ``examples/settlement-007/perturbation-pack/``.

Pure Python standard library only (Python 3.11 and 3.12 compatible, zero
``/workspace/`` or ``/home/vscode/`` host paths). Literature and evidence
auditing ONLY: ``guide_design_or_protocol_provided=false``, zero guide RNA
sequences, ``capabilities=[]``, ``BG-001..015`` remain UNRESOLVED,
``sustainability`` remains ``not_assessed``, ``physical_flight_ready=false``,
and ``habitability_assessed=false``.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

from baseevidence.coverage_audit import build_coverage_audit
from baseevidence.perturbation_request_pack import (
    DEFAULT_OUT_DIR_REL as DEFAULT_PACK_DIR_REL,
)
from baseevidence.perturbation_request_pack import (
    MANIFEST_FILENAME as PACK_MANIFEST_FILENAME,
)
from baseevidence.perturbation_request_pack import (
    check_perturbation_pack,
)
from baseevidence.receipts import verification_summary
from baseevidence.settlement import REPO_NAME, ZONE_ID, _check_safe_output_path
from baseevidence.settlement_007_contract import (
    CONTRIBUTION_SCHEMA,
    VIRTUAL_CELL_EVIDENCE_DEPTH_CAP,
    ContractError,
    canonical_json_bytes,
    canonicalize_contribution,
    load_scenario,
    load_strict_json,
    sha256_bytes,
    validate_contribution,
)

DEFAULT_SCENARIO_007_RELPATH = "examples/settlement-007/scenario.json"
DEFAULT_CONTRIBUTION_007_RELPATH = "examples/settlement-007/operations-contribution.json"
DEFAULT_COVERAGE_AUDIT_RELPATH = "examples/coverage-audit/report.json"
DEFAULT_S06_WORKSHEET_RELPATH = "examples/settlement-006/owner-s3-worksheet.json"

EXPECTED_SCENARIO_007_BYTES = 16908
EXPECTED_SCENARIO_007_SHA256 = (
    "c116fd948ed6bd31aa4b4f4145330ab20ae06b77cb656273a021050c145ab475"
)
EXPECTED_CONTRACT_007_BYTES = 107744
EXPECTED_CONTRACT_007_SHA256 = (
    "90c3245a41067833281c309ffb885be0e30c7be7a5256885f92b5f444c2f511e"
)

DEFAULT_GENERATED_BY_007 = (
    "PYTHONPATH=src python3 -B -m baseevidence.settlement_007 emit-settlement-007 "
    "--scenario examples/settlement-007/scenario.json "
    "--out examples/settlement-007/operations-contribution.json"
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

_FORBIDDEN_HOST_TOKENS: tuple[str, ...] = (
    "/" + "workspace" + "/",
    "/" + "home" + "/" + "vscode" + "/",
)

DISCLAIMER_007 = (
    "AI-assisted personal hobby and learning operations, longevity, and virtual-cell "
    "tool-hook contribution for base-editing-evidence (settlement-007, zone "
    "gene-editing-evidence, 14-repo active portfolio with 6 pruned settlement-004 "
    "repos recorded read-only in scenario.retired_repos, primary tie-break policy "
    "prefer_non_humanoid_stationary_first, and fail-closed virtual_cell_tool_hooks "
    "strictly capped at in_silico_or_synthetic_only). Literature and evidence "
    "auditing ONLY: all weekly task hours and perturbation fixtures are synthetic "
    "and illustrative, capabilities stays empty ([]), longevity links remain "
    "strictly grounded on genomic_instability at literature_evidence_only with "
    "explicit evidence_depth grades (0 E4_human_or_lifespan claims) and "
    "owner_review_status='pending', paired with the non-authorizing Owner-S3 packet "
    "in examples/settlement-006/owner-s3-worksheet.json. BG-001..015 remain "
    "UNRESOLVED, sustainability remains not_assessed, physical_flight_ready remains "
    "false, and habitability_assessed remains false. All dry-run virtual-cell "
    "perturbation fixtures under examples/settlement-007/perturbation-pack/ carry "
    "guide_design_or_protocol_provided=false, zero guide RNA sequences, and never "
    "elevate empirical E1-E4 links. No owner laboratory work or personal source "
    "verification is implied, and no wet-lab DNA-editing protocol, guide design, "
    "therapeutic, clinical, cosmetic-enhancement, or agronomic release claim is made."
)

LONGEVITY_NOTE_007 = (
    "Literature-evidence-only audit strictly grounded on genomic_instability "
    "under the López-Otín et al. (2023) hallmarks framework with structured "
    "evidence_depth grading (0 E4_human_or_lifespan claims) and "
    "owner_review_status='pending' on both empirical links: "
    "base-editing-evidence assigns E3_in_vivo_model to its audited published "
    "monogenic in-vivo/human-precedent precision and off-target evidence records "
    "(without generalizing monogenic rescue to ordinary aging) and "
    "E1_in_vitro_or_correlative to its somatic-mutation aging scope boundary "
    "(separating observational human somatic-mutation cohorts and cell-level "
    "conversion directions from ordinary-aging claims). No telomere_attrition "
    "or epigenetic_alterations links are claimed or fabricated. The four "
    "virtual_cell_tool_hooks (cellgemma crispr_ko/crispr_a, arc-state-st, "
    "arc-stack) under examples/settlement-007/perturbation-pack/ remain strictly "
    "capped at in_silico_or_synthetic_only with guide_design_or_protocol_provided=false "
    "and zero guide RNA sequences, permanently subordinate to measured editing "
    "and off-target denominators and never counted toward empirical E1-E4 links."
)


def default_repo_root() -> Path:
    """Return the repository root directory containing src/ and examples/."""
    return Path(__file__).resolve().parents[2]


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
    if (
        summary["totals"]["receipts"] != 20
        or summary["totals"]["verified"] != 20
        or summary["totals"]["failed"] != 0
    ):
        raise ContractError(f"Europe PMC receipt verification mismatch: {summary['totals']}")

    return {
        "coverage_audit": live_audit,
        "receipt_summary": summary,
        "receipt_relpaths": [f"data/{p.name}" for p in receipt_paths],
    }


def build_virtual_cell_tool_hooks() -> list[dict[str, Any]]:
    """Build the four fail-closed settlement-007 virtual_cell_tool_hooks entries."""
    return [
        {
            "hook_id": f"{REPO_NAME}:arc-stack-offtarget-context",
            "model_family": "arc-stack",
            "modality": "in_context_single_cell_offtarget_stress_triage",
            "adapter_status": "offline_dry_run_fixture",
            "evidence_depth_cap": VIRTUAL_CELL_EVIDENCE_DEPTH_CAP,
            "wet_lab_validation_required": True,
            "clinical_or_therapeutic_authorized": False,
            "source_ref": f"{DEFAULT_PACK_DIR_REL}/arc-stack-offtarget-context.json",
            "notes": (
                "Offline arc-stack-request/1 dry-run fixture pairing all 10 audited monogenic "
                "targets (PCSK9, HBG1, HBG2, COL7A1, KCNJ13, LMNA, HPD, PIK3CD, TRBC1, TRBC2) "
                "with p53/DNA-damage stress sentinels. guide_design_or_protocol_provided=false; "
                "zero guide RNA sequences; never substitutes for WGS/GOTI/RNA off-target assays."
            ),
        },
        {
            "hook_id": f"{REPO_NAME}:arc-state-st-monogenic",
            "model_family": "arc-state-st",
            "modality": "cell_set_crispr_perturbation_transition",
            "adapter_status": "offline_dry_run_fixture",
            "evidence_depth_cap": VIRTUAL_CELL_EVIDENCE_DEPTH_CAP,
            "wet_lab_validation_required": True,
            "clinical_or_therapeutic_authorized": False,
            "source_ref": f"{DEFAULT_PACK_DIR_REL}/arc-state-st-monogenic.json",
            "notes": (
                "Offline arc-state-st-request/1 dry-run transition fixture anchored read-only "
                "to all 10 audited monogenic targets in data/studies.json with 27 recorded / "
                "27 null independent-unit denominator boundaries. Zero guide RNA sequences; "
                "strictly in_silico_or_synthetic_only."
            ),
        },
        {
            "hook_id": f"{REPO_NAME}:cellgemma-crispr-a-hbg",
            "model_family": "cellgemma",
            "modality": "single_cell_crispr_a_perturbation_lm",
            "adapter_status": "offline_dry_run_fixture",
            "evidence_depth_cap": VIRTUAL_CELL_EVIDENCE_DEPTH_CAP,
            "wet_lab_validation_required": True,
            "clinical_or_therapeutic_authorized": False,
            "source_ref": f"{DEFAULT_PACK_DIR_REL}/cellgemma-crispr-a-hbg.json",
            "notes": (
                "Offline cellgemma-perturbation-request/1 (crispr_a) dry-run transcriptional "
                "triage fixture anchored read-only to audited HBG1/HBG2 study "
                "sickle-beacon-risto-2026. guide_design_or_protocol_provided=false; zero guide "
                "RNA sequences; preserves reported myeloablative-conditioning and SAE limits."
            ),
        },
        {
            "hook_id": f"{REPO_NAME}:cellgemma-crispr-ko-pcsk9",
            "model_family": "cellgemma",
            "modality": "single_cell_crispr_ko_perturbation_lm",
            "adapter_status": "offline_dry_run_fixture",
            "evidence_depth_cap": VIRTUAL_CELL_EVIDENCE_DEPTH_CAP,
            "wet_lab_validation_required": True,
            "clinical_or_therapeutic_authorized": False,
            "source_ref": f"{DEFAULT_PACK_DIR_REL}/cellgemma-crispr-ko-pcsk9.json",
            "notes": (
                "Offline cellgemma-perturbation-request/1 (crispr_ko) dry-run transcriptional "
                "triage fixture anchored read-only to audited PCSK9 studies (primates, "
                "macaques, VERVE-102, YOLT-101). guide_design_or_protocol_provided=false; "
                "zero guide RNA sequences; strictly subordinate to measured editing denominators."
            ),
        },
    ]


def encode_settlement_007_contribution(contribution: dict[str, Any]) -> bytes:
    """Encode an operations-contribution/5 object to canonical UTF-8 LF JSON bytes."""
    return canonical_json_bytes(contribution)


def build_settlement_007_contribution(
    scenario_path: str | Path,
    *,
    repo_root: str | Path | None = None,
    generated_by: str = DEFAULT_GENERATED_BY_007,
) -> dict[str, Any]:
    """Build and strictly validate base-editing-evidence's operations-contribution/5 object."""
    scenario_file = Path(scenario_path)
    scenario, scenario_sha256 = load_scenario(scenario_file)
    resolved_root = Path(repo_root) if repo_root is not None else default_repo_root()

    verify_catalog_and_receipts(resolved_root)
    pack_verified = check_perturbation_pack(repo_root=resolved_root)
    manifest_sha = pack_verified[PACK_MANIFEST_FILENAME]["sha256"]

    declared_sites = {site["site_id"] for site in scenario["sites"]}
    missing_sites = sorted(set(EVIDENCE_REVIEW_SITES) - declared_sites)
    if missing_sites:
        raise ContractError(
            "settlement-007 scenario missing expected evidence-review sites: "
            + ", ".join(missing_sites)
        )

    evidence_sites = list(EVIDENCE_REVIEW_SITES)
    farm_sites = list(TERRESTRIAL_AND_HABITAT_FARM_SITES)

    tasks: list[dict[str, Any]] = [
        {
            "task_id": f"{REPO_NAME}:automated-variant-offtarget-audit",
            "title": "Automated variant-batch, receipt, perturbation-pack, and off-target evidence audit",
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
                "verify-receipts, and perturbation-pack manifest provenance check"
            ),
            "zone_id": ZONE_ID,
            "site_ids": evidence_sites,
            "required_skills": ["data_review_evidence"],
            "safety_class": "S0_software_only",
            "hours_per_week": "1",
            "status": "evidence_only",
            "source_ref": f"{DEFAULT_PACK_DIR_REL}/{PACK_MANIFEST_FILENAME}",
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
                f"{DEFAULT_S06_WORKSHEET_RELPATH}. Explicitly rejects extrapolation "
                "from monogenic rescue to ordinary-aging intervention and makes no "
                "telomere_attrition, epigenetic_alterations, or E4_human_or_lifespan "
                "claim; no guide design, wet-lab DNA-editing protocol, therapeutic, or "
                "clinical readiness claim."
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
                f"20/20 Europe PMC receipts in {DEFAULT_S06_WORKSHEET_RELPATH}. "
                "Evidence-only auditing with 0 E4_human_or_lifespan claims and no "
                "guide design, wet-lab DNA-editing protocol, therapeutic claim, or "
                "clinical readiness."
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
                "Citation-audit, Owner-S3 adjudication, and virtual-cell boundary "
                "counterparty (medical-research zone) aligning base-editing-evidence's "
                "portfolio denominator and receipt anchor—coverage-audit, Europe PMC "
                "SHA-256 verify-receipts, export-desk-receipt, and strictly capped "
                "in_silico_or_synthetic_only perturbation request pack—with "
                "geroscience-compound-atlas's identifier-audit, recalibration/abstention "
                "diagnostics, and hash-pinned dossier discipline; no external compound "
                "scores, protocols, or longevity-intervention claims are imported."
            ),
        },
        {
            "on_repo": "habitat-resource-sandbox",
            "reason": (
                f"Provides the canonical settlement-operations-scenario/5 9-site / "
                f"14-active-repo (plus 6 read-only retired_repos) contract "
                f"(sha256={scenario_sha256}) with primary tie-break policy "
                "prefer_non_humanoid_stationary_first, fail-closed "
                "virtual_cell_tool_hooks validation, the frozen 5/5 comparative "
                "synthetic transit ledgers "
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
                "anchor with iris-color-without-contacts's non-pooled per-scenario "
                "strata auditing and SHA-256 desk receipts, while keeping "
                "base-editing-evidence's polygenic appearance/pigmentation editing "
                "boundary (CORRECTION_SCOPE.md, data/pigmentation_metadata_receipt.json, "
                "tyr-ipsc-correction-2025, rice-seedcoat-cbe-2021) strictly separate "
                "from non-clinical ocular washout modeling; no enhancement, "
                "ocular-delivery, or clinical claim is made."
            ),
        },
        {
            "on_repo": "regen-workbench",
            "reason": (
                "Cross-study Research Desk (medical-research zone) counterparty for "
                "SHA-256 provenance receipt custody (export-desk-receipt / "
                "baseevidence-desk-receipt/1) and live pure-stdlib schema validation "
                "(regen cellgemma validate / regen vc validate) of the four offline "
                "CRISPR perturbation dry-run request fixtures under "
                "examples/settlement-007/perturbation-pack/ (cellgemma, arc-state-st, "
                "arc-stack kept strictly in_silico_or_synthetic_only and subordinate "
                "to measured editing and off-target denominators)."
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
            "Owner review and S3 adjudication of synthetic settlement-007 operations "
            "contribution and both genomic_instability longevity links remain pending "
            "(owner_review_status='pending', 0 E4_human_or_lifespan claims, paired with "
            f"non-authorizing packet {DEFAULT_S06_WORKSHEET_RELPATH}; AI-assisted "
            "personal hobby and learning project; no owner laboratory work or personal "
            "source verification implied)."
        ),
        (
            "BG-001..015 remain UNRESOLVED (human authority required; "
            "constructionBlocked=true, nonHabitable=true); sustainability remains "
            "not_assessed across all 9 settlement-007 sites; deep-space-ship remains "
            "in comparative_transit_ledger bookkeeping via frozen 5/5 synthetic ledgers "
            "with physical_flight_ready=false and habitability_assessed=false."
        ),
        (
            "Active portfolio denominator and receipt anchor: 23 studies / 54 "
            "observations (27 recorded vs. 27 undocumented null independent-unit "
            "counts; descriptive_only=true, confirmatory_claim_allowed=false, "
            "risk_of_bias_score_emitted=false) and 20/20 structurally verified Europe "
            "PMC receipts. Live dependencies target only the 14 active "
            "contributing_repos; all 6 pruned settlement-004 repos stay read-only in "
            "scenario.retired_repos."
        ),
        (
            f"Audited-target CRISPR perturbation dry-run pack "
            f"({DEFAULT_PACK_DIR_REL}/{PACK_MANIFEST_FILENAME}, sha256={manifest_sha[:12]}): "
            "four offline_dry_run_fixture hooks (cellgemma crispr_ko PCSK9, cellgemma "
            "crispr_a HBG1/HBG2, arc-state-st monogenic 10-target panel, arc-stack "
            "off-target stress context) strictly capped at in_silico_or_synthetic_only "
            "with guide_design_or_protocol_provided=false, zero guide RNA sequences, "
            "wet_lab_validation_required=true, and clinical_or_therapeutic_authorized=false; "
            "never elevates or counts toward empirical E1-E4 longevity_links."
        ),
        (
            "Literature and evidence auditing ONLY: no guide design, wet-lab "
            "DNA-editing protocol, transformation procedure, therapeutic claim, "
            "clinical readiness, cosmetic-enhancement claim, or agronomic "
            "field-release claim is emitted."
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
            "Longevity links remain strictly grounded on genomic_instability at "
            "literature_evidence_only with explicit evidence_depth grades and "
            "owner_review_status='pending' (0 E4_human_or_lifespan claims); no "
            "telomere_attrition or epigenetic_alterations links are fabricated. "
            "Uncrewed satellite-platform is excluded from all tasks."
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
            "disclaimer": DISCLAIMER_007,
            "tasks": tasks,
            "capabilities": [],
            "longevity_links": longevity_links,
            "longevity_note": LONGEVITY_NOTE_007,
            "virtual_cell_tool_hooks": build_virtual_cell_tool_hooks(),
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
            "Built settlement-007 contribution failed validation: " + "; ".join(errors),
            errors=errors,
        )

    encoded_text = encode_settlement_007_contribution(contribution).decode("utf-8")
    for token in _FORBIDDEN_HOST_TOKENS:
        if token in encoded_text:
            raise ContractError(f"Built contribution leaked host path token {token!r}")
    return contribution


def write_settlement_007_contribution(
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
            f"Output path already exists; settlement-007 exports are append-only: {target}"
        )
    encoded = encode_settlement_007_contribution(contribution)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(encoded)
    return encoded


def _cmd_emit_contribution(args: argparse.Namespace) -> int:
    repo_root = Path(args.repo_root)
    scenario_path = Path(args.scenario)
    try:
        contribution = build_settlement_007_contribution(scenario_path, repo_root=repo_root)
        if args.out is not None:
            encoded = write_settlement_007_contribution(
                contribution, args.out, overwrite=bool(args.overwrite)
            )
            print(f"Wrote {args.out} ({len(encoded)} bytes, sha256={sha256_bytes(encoded)})")
        else:
            encoded = encode_settlement_007_contribution(contribution)
            print(encoded.decode("utf-8"), end="")
    except (OSError, ValueError, ContractError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2
    return 0


def _cmd_check(args: argparse.Namespace) -> int:
    repo_root = Path(args.repo_root)
    scenario_path = Path(args.scenario)
    contrib_path = Path(args.contribution)
    contract_path = Path(__file__).resolve().with_name("settlement_007_contract.py")
    try:
        contract_raw = contract_path.read_bytes()
        if (
            len(contract_raw) != EXPECTED_CONTRACT_007_BYTES
            or sha256_bytes(contract_raw) != EXPECTED_CONTRACT_007_SHA256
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
            len(scenario_raw) != EXPECTED_SCENARIO_007_BYTES
            or scenario_sha != EXPECTED_SCENARIO_007_SHA256
        ):
            print(
                f"DRIFT: vendored scenario mismatch (bytes={len(scenario_raw)}, "
                f"sha256={scenario_sha})",
                file=sys.stderr,
            )
            return 2

        pack_verified = check_perturbation_pack(repo_root=repo_root)

        rebuilt_contrib = build_settlement_007_contribution(scenario_path, repo_root=repo_root)
        rebuilt_contrib_bytes = encode_settlement_007_contribution(rebuilt_contrib)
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

        decoded_text = committed_contrib_bytes.decode("utf-8")
        for token in _FORBIDDEN_HOST_TOKENS:
            if token in decoded_text:
                print(f"HOST PATH LEAKAGE ({token!r}) in {contrib_path}", file=sys.stderr)
                return 2
    except (OSError, ValueError, ContractError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 2

    print(
        f"OK: contribution={sha256_bytes(committed_contrib_bytes)[:12]} "
        f"({len(committed_contrib_bytes)} B, tasks={len(committed_contrib_obj['tasks'])}, "
        f"links={len(committed_contrib_obj['longevity_links'])}, "
        f"hooks={len(committed_contrib_obj.get('virtual_cell_tool_hooks', []))}, "
        f"pack_files={len(pack_verified)})"
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    """Build the pure-stdlib settlement-007 CLI parser."""
    repo_root = default_repo_root()
    parser = argparse.ArgumentParser(
        description=(
            "Emit and verify settlement-007 operations-contribution/5 and "
            "virtual-cell perturbation request pack for base-editing-evidence."
        )
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_emit = sub.add_parser(
        "emit-settlement-007",
        help="Emit canonical examples/settlement-007/operations-contribution.json.",
    )
    p_emit.add_argument("--scenario", default=str(repo_root / DEFAULT_SCENARIO_007_RELPATH))
    p_emit.add_argument("--out", default=None)
    p_emit.add_argument("--repo-root", default=str(repo_root))
    p_emit.add_argument("--overwrite", action="store_true")
    p_emit.set_defaults(func=_cmd_emit_contribution)

    p_chk = sub.add_parser(
        "check",
        help="Verify pinned contract/scenario, coverage-audit, 20/20 receipts, perturbation pack, and contribution v5.",
    )
    p_chk.add_argument("--scenario", default=str(repo_root / DEFAULT_SCENARIO_007_RELPATH))
    p_chk.add_argument("--contribution", default=str(repo_root / DEFAULT_CONTRIBUTION_007_RELPATH))
    p_chk.add_argument("--repo-root", default=str(repo_root))
    p_chk.set_defaults(func=_cmd_check)

    return parser


def main(argv: list[str] | None = None) -> int:
    """CLI entry point."""
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
