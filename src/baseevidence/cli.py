"""Console audit and provenance tools; only fetch-receipt retrieves over the network."""

import argparse
import json
from pathlib import Path

from baseevidence import __version__
from baseevidence.agriculture_rollup import build_agriculture_rollup, encode_agriculture_rollup
from baseevidence.audit import STAGES, coverage, load, study_report, substitution
from baseevidence.correction import correction
from baseevidence.coverage_audit import build_coverage_audit
from baseevidence.fetch import write_receipt
from baseevidence.outcomes import DESIGNS, DOMAINS, HIERARCHIES, SIGNAL_ROLES, STATUSES, domain_rollup, outcome_report
from baseevidence.perturbation_request_pack import check_perturbation_pack, emit_perturbation_pack
from baseevidence.plant_addendum import audit_plant_addendum, export_desk_receipt
from baseevidence.receipts import verification_summary, verify_receipts
from baseevidence.settlement import (
    build_settlement_contribution,
    encode_settlement_contribution,
    write_settlement_contribution,
)
from baseevidence.settlement_003 import (
    DEFAULT_SCENARIO_003_RELPATH,
    build_settlement_003_contribution,
    encode_settlement_003_contribution,
    write_settlement_003_contribution,
)
from baseevidence.settlement_004 import (
    DEFAULT_SCENARIO_004_RELPATH,
    build_settlement_004_contribution,
    encode_settlement_004_contribution,
    write_settlement_004_contribution,
)
from baseevidence.settlement_005 import (
    DEFAULT_SCENARIO_005_RELPATH,
    build_settlement_005_contribution,
    encode_settlement_005_contribution,
    write_settlement_005_contribution,
)
from baseevidence.settlement_006 import (
    DEFAULT_SCENARIO_006_RELPATH,
    build_owner_s3_worksheet,
    build_settlement_006_contribution,
    encode_owner_s3_worksheet,
    encode_settlement_006_contribution,
    write_owner_s3_worksheet,
    write_settlement_006_contribution,
)
from baseevidence.settlement_007 import (
    DEFAULT_SCENARIO_007_RELPATH,
    build_settlement_007_contribution,
    encode_settlement_007_contribution,
    write_settlement_007_contribution,
)
from baseevidence.settlement_multisite import (
    build_settlement_multisite_bundle,
    write_settlement_multisite_outputs,
)
from baseevidence.site_analysis import EDITOR_PRESETS, analyze_site
from baseevidence.variants import variant_batch_report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version=f"baseevidence {__version__}")
    actions = parser.add_subparsers(dest="command", required=True)
    change = actions.add_parser("change-class", help="Classical nucleotide conversion only, not targetability")
    change.add_argument("ref")
    change.add_argument("alt")
    change.add_argument("--coordinate-system", required=True)
    fix = actions.add_parser("correction-class", help="Declared-correction chemistry direction only, not targetability or protocol")
    fix.add_argument("--pathogenic", required=True)
    fix.add_argument("--corrected", required=True)
    fix.add_argument("--coordinate-system", required=True)
    site = actions.add_parser(
        "analyze-site",
        help="In-silico PAM, editing-window, bystander, and optional reading-frame codon analysis for a DNA target site",
    )
    site.add_argument("--sequence", required=True, help="Reference forward-strand DNA sequence (A/C/G/T)")
    site.add_argument("--position", required=True, type=int, help="1-based forward-strand target nucleotide position")
    site.add_argument("--alt", required=True, help="Desired replacement base on the forward strand (A/C/G/T)")
    site.add_argument(
        "--editors",
        nargs="+",
        default=None,
        choices=sorted(EDITOR_PRESETS),
        help="Optional subset of Cas/editor presets to scan",
    )
    site.add_argument(
        "--frame",
        type=int,
        choices=(0, 1, 2),
        default=None,
        help="Optional 0-based forward-strand reading-frame offset for codon impact annotation",
    )
    site.add_argument("--out", default=None, help="Optional append-only destination JSON file path")
    actions.add_parser("schema", help="Controlled vocabularies only, not validation or interpretation")
    variants = actions.add_parser("audit-variant-batch", help="Classify declared variant corrections; no guide design or protocol")
    variants.add_argument("input")
    variants.add_argument("--out", required=True)
    receipts = actions.add_parser("verify-receipts", help="Structural receipt integrity, not re-retrieval or authentication")
    receipts.add_argument("paths", nargs="*", help="Receipt files; defaults to data/*receipt*.json")
    receipts.add_argument("--json", action="store_true",
                          help="Emit the stable machine-readable verification summary")
    fetch = actions.add_parser("fetch-receipt", help="Live exact-EXT_ID Europe PMC retrieval; retains raw response bytes, adds no interpretation")
    fetch.add_argument("ext_id")
    fetch.add_argument("--out", required=True)
    fetch.add_argument("--raw-dir", default="data/raw")
    for command in ("audit-studies", "audit-count-coverage"):
        action = actions.add_parser(command)
        action.add_argument("input")
        action.add_argument("--out", required=True)
    outcomes = actions.add_parser("audit-outcomes", help="Source-linked outcome inventory; no rescue inference")
    outcomes.add_argument("input")
    outcomes.add_argument("--studies", required=True)
    outcomes.add_argument("--out", required=True)
    outcomes.add_argument("--domain", choices=sorted(DOMAINS),
                          help="Show recorded observations and review gaps per study for one domain")
    rollup = actions.add_parser("rollup-domains", help="Per-domain coverage rollup; a missing row stays distinct from no signal")
    rollup.add_argument("input")
    rollup.add_argument("--studies", required=True)
    rollup.add_argument("--out", required=True)
    rollup.add_argument("--domain", choices=sorted(DOMAINS), help="Restrict the rollup to one outcome domain")
    plant = actions.add_parser("audit-plant-addendum",
                               help="Audit additive plant errata and agricultural boundary metadata; no full-text or protocol inference")
    plant.add_argument("input", nargs="?", default=None,
                       help="Plant addendum JSON path; defaults to data/plant_addendum.json")
    plant.add_argument("--studies", default=None,
                       help="Study catalog JSON path; defaults to data/studies.json")
    plant.add_argument("--json", action="store_true",
                       help="Emit deterministic sorted-key JSON audit summary")
    coverage_cmd = actions.add_parser(
        "audit-coverage",
        help="Descriptive catalog coverage counts, recorded-versus-undocumented denominators, design/hierarchy distributions and plant correction linkage; no risk-of-bias or effect score")
    coverage_cmd.add_argument("input", nargs="?", help="Legacy synthetic count-audit input; use audit-count-coverage for new scripts")
    coverage_cmd.add_argument("--outcomes", default=None, help="Outcome catalog JSON path; defaults to data/outcomes.json")
    coverage_cmd.add_argument("--studies", default=None, help="Study catalog JSON path; defaults to data/studies.json")
    coverage_cmd.add_argument("--plant-addendum", default=None,
                              help="Plant addendum JSON path; defaults to data/plant_addendum.json when present")
    coverage_cmd.add_argument("--out", default=None, help="Destination JSON file path (must not already exist)")
    desk = actions.add_parser("export-desk-receipt",
                              help="Export deterministic SHA-256 provenance receipt for Research Desk and cross-repo custody")
    desk.add_argument("--outcomes", required=True, help="Outcome catalog JSON path")
    desk.add_argument("--studies", required=True, help="Study catalog JSON path")
    desk.add_argument("--plant-addendum", default=None, help="Optional plant addendum JSON path")
    desk.add_argument("--out", required=True, help="Destination JSON file path (must not already exist)")
    agriculture = actions.add_parser(
        "audit-plant-agriculture",
        help="Read-only plant/agriculture catalog rollup: plant study and observation counts, denominator gaps and link-only cross-repo context; no agronomic or field-efficacy claim")
    agriculture.add_argument("--outcomes", default=None, help="Outcome catalog JSON path; defaults to data/outcomes.json")
    agriculture.add_argument("--studies", default=None, help="Study catalog JSON path; defaults to data/studies.json")
    agriculture.add_argument("--plant-addendum", default=None,
                             help="Plant addendum JSON path; defaults to data/plant_addendum.json when present")
    agriculture.add_argument("--out", required=True, help="Destination directory (must not already exist); writes report.json")
    settlement = actions.add_parser(
        "emit-settlement",
        help="Emit deterministic synthetic settlement-contribution/1 JSON grounded in the plant-agriculture evidence rollup; evidence-only, no deployment claims")
    settlement.add_argument("--scenario", default=None,
                            help="Settlement scenario JSON path; defaults to examples/settlement-001/scenario.json")
    settlement.add_argument("--outcomes", default=None,
                            help="Outcome catalog JSON path; defaults to data/outcomes.json")
    settlement.add_argument("--studies", default=None,
                            help="Study catalog JSON path; defaults to data/studies.json")
    settlement.add_argument("--plant-addendum", default=None,
                            help="Plant addendum JSON path; defaults to data/plant_addendum.json when present")
    settlement.add_argument("--rollup-report", default=None,
                            help="Plant-agriculture rollup JSON path; defaults to examples/plant-agriculture-rollup/report.json for byte-exact cross-verification")
    settlement.add_argument("--site", default=None,
                            help="Target settlement site; defaults to scenario.default_site")
    settlement.add_argument("--out", default=None,
                            help="Destination JSON file path (must not already exist; omits file write when omitted)")
    settlement_v2 = actions.add_parser(
        "emit-settlement-002",
        help="Emit deterministic synthetic settlement-contribution/2 JSON and 7-site crop-stress evidence gap matrix grounded in the plant-agriculture rollup; evidence-only, no deployment claims")
    settlement_v2.add_argument("--scenario", default=None,
                               help="Settlement v2 scenario JSON path; defaults to examples/settlement-002/scenario.json")
    settlement_v2.add_argument("--outcomes", default=None,
                               help="Outcome catalog JSON path; defaults to data/outcomes.json")
    settlement_v2.add_argument("--studies", default=None,
                               help="Study catalog JSON path; defaults to data/studies.json")
    settlement_v2.add_argument("--plant-addendum", default=None,
                               help="Plant addendum JSON path; defaults to data/plant_addendum.json when present")
    settlement_v2.add_argument("--rollup-report", default=None,
                               help="Plant-agriculture rollup JSON path; defaults to examples/plant-agriculture-rollup/report.json for byte-exact cross-verification")
    settlement_v2.add_argument("--out", default=None,
                               help="Destination contribution JSON file path (must not already exist; omits file write when omitted)")
    settlement_v2.add_argument("--gaps-out", default=None,
                               help="Destination 7-site crop-stress evidence gap matrix JSON file path (must not already exist; omits file write when omitted)")
    settlement_v3 = actions.add_parser(
        "emit-settlement-003",
        help="Emit deterministic synthetic settlement-003 operations-contribution/1 JSON for gene-editing-evidence; literature/evidence auditing only, no wet-lab or clinical claims")
    settlement_v3.add_argument("--scenario", default=None,
                               help="Settlement-003 scenario JSON path; defaults to examples/settlement-003/scenario.json")
    settlement_v3.add_argument("--out", default=None,
                               help="Destination operations-contribution JSON file path (must not already exist; omits file write when omitted)")
    settlement_v4 = actions.add_parser(
        "emit-settlement-004",
        help="Emit deterministic synthetic settlement-004 operations-contribution/2 JSON for gene-editing-evidence; literature/evidence auditing only, no wet-lab or clinical claims")
    settlement_v4.add_argument("--scenario", default=None,
                               help="Settlement-004 scenario JSON path; defaults to examples/settlement-004/scenario.json")
    settlement_v4.add_argument("--out", default=None,
                               help="Destination operations-contribution JSON file path (must not already exist; omits file write when omitted)")
    settlement_v5 = actions.add_parser(
        "emit-settlement-005",
        help="Emit deterministic synthetic settlement-005 operations-contribution/3 JSON for gene-editing-evidence; literature/evidence auditing only, no wet-lab or clinical claims")
    settlement_v5.add_argument("--scenario", default=None,
                               help="Settlement-005 scenario JSON path; defaults to examples/settlement-005/scenario.json")
    settlement_v5.add_argument("--out", default=None,
                               help="Destination operations-contribution JSON file path (must not already exist; omits file write when omitted)")
    settlement_v6 = actions.add_parser(
        "emit-settlement-006",
        help="Emit deterministic synthetic settlement-006 operations-contribution/4 JSON for gene-editing-evidence; literature/evidence auditing only, no wet-lab or clinical claims")
    settlement_v6.add_argument("--scenario", default=None,
                               help="Settlement-006 scenario JSON path; defaults to examples/settlement-006/scenario.json")
    settlement_v6.add_argument("--out", default=None,
                               help="Destination operations-contribution JSON file path (must not already exist; omits file write when omitted)")
    s3_ws = actions.add_parser(
        "export-s3-worksheet",
        help="Emit deterministic non-authorizing owner-s3-adjudication-worksheet/1 JSON for gene-editing-evidence; agent self-signing forbidden")
    s3_ws.add_argument("--scenario", default=None,
                       help="Settlement-006 scenario JSON path; defaults to examples/settlement-006/scenario.json")
    s3_ws.add_argument("--out", default=None,
                       help="Destination Owner-S3 worksheet JSON file path (must not already exist; omits file write when omitted)")
    settlement_v7 = actions.add_parser(
        "emit-settlement-007",
        help="Emit deterministic synthetic settlement-007 operations-contribution/5 JSON with virtual_cell_tool_hooks for gene-editing-evidence; literature/evidence auditing only")
    settlement_v7.add_argument("--scenario", default=None,
                               help="Settlement-007 scenario JSON path; defaults to examples/settlement-007/scenario.json")
    settlement_v7.add_argument("--out", default=None,
                               help="Destination operations-contribution JSON file path (must not already exist; omits file write when omitted)")
    pert_pack = actions.add_parser(
        "perturbation-request-pack",
        help="Emit or verify strictly in_silico_or_synthetic_only CRISPR perturbation dry-run request fixtures (zero guide RNA sequences)")
    pert_pack.add_argument("action", choices=("emit", "check"),
                           help="Emit or check examples/settlement-007/perturbation-pack/")
    pert_pack.add_argument("--out-dir", default=None,
                           help="Optional target directory; defaults to examples/settlement-007/perturbation-pack")
    args = parser.parse_args(argv)
    if args.command == "audit-coverage" and args.input is not None:
        if args.out is None:
            parser.error("legacy audit-coverage INPUT requires --out")
        if any(value is not None for value in (args.outcomes, args.studies, args.plant_addendum)):
            parser.error("legacy audit-coverage INPUT cannot be combined with catalog options")
    try:
        if args.command == "change-class":
            print(substitution(args.ref, args.alt, coordinate_system=args.coordinate_system))
            return 0
        if args.command == "correction-class":
            print(json.dumps(correction(args.pathogenic, args.corrected,
                                        coordinate_system=args.coordinate_system), indent=2, allow_nan=False))
            return 0
        if args.command == "analyze-site":
            report = analyze_site(
                args.sequence,
                position=args.position,
                alt=args.alt,
                editors=args.editors,
                frame=args.frame,
            )
            encoded = (json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")
            if args.out is not None:
                target = Path(args.out)
                if target.exists():
                    raise ValueError(f"Output path already exists; site analyses are append-only: {target}")
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(encoded)
            print(encoded.decode("utf-8"), end="")
            return 0
        if args.command == "schema":
            print(json.dumps({"schema_version": 1, "status": "vocabulary_export_not_validation",
                              "study_stages": sorted(STAGES), "outcome_domains": sorted(DOMAINS),
                              "signal_roles": sorted(SIGNAL_ROLES), "observation_statuses": sorted(STATUSES),
                              "comparison_designs": sorted(DESIGNS),
                              "endpoint_hierarchies": sorted(HIERARCHIES)}, indent=2, allow_nan=False))
            return 0
        if args.command == "verify-receipts":
            paths = args.paths or sorted((Path(__file__).resolve().parents[2] / "data").glob("*receipt*.json"))
            if not paths:
                raise ValueError("No receipt paths given and none found under data/")
            if args.json:
                summary = verification_summary(paths)
                print(json.dumps(summary, indent=2, sort_keys=True, allow_nan=False))
                return 0 if not summary["totals"]["failed"] else 1
            report = verify_receipts(paths)
            print(json.dumps(report, indent=2, allow_nan=False))
            return 0 if not report["failures"] else 1
        if args.command == "fetch-receipt":
            receipt = write_receipt(args.ext_id, Path(args.out), Path(args.raw_dir))
            print(json.dumps(receipt, indent=2, allow_nan=False))
            return 0
        if args.command == "audit-plant-addendum":
            data_dir = Path(__file__).resolve().parents[2] / "data"
            addendum_path = Path(args.input) if args.input is not None else data_dir / "plant_addendum.json"
            studies_path = Path(args.studies) if args.studies is not None else data_dir / "studies.json"
            summary = audit_plant_addendum(addendum_path, studies_path)
            print(json.dumps(summary, indent=2, sort_keys=True, allow_nan=False))
            return 0
        if args.command == "audit-plant-agriculture":
            data_dir = Path(__file__).resolve().parents[2] / "data"
            outcomes_path = Path(args.outcomes) if args.outcomes is not None else data_dir / "outcomes.json"
            studies_path = Path(args.studies) if args.studies is not None else data_dir / "studies.json"
            if args.plant_addendum is not None:
                plant_path = Path(args.plant_addendum)
            else:
                candidate = data_dir / "plant_addendum.json"
                plant_path = candidate if candidate.is_file() else None
            report = build_agriculture_rollup(outcomes_path, studies_path, plant_addendum_path=plant_path)
            encoded = encode_agriculture_rollup(report)
            output = Path(args.out)
            output.mkdir(parents=True, exist_ok=False)
            (output / "report.json").write_bytes(encoded)
            print(encoded.decode("utf-8"), end="")
            return 0
        if args.command == "emit-settlement":
            repo_root = Path(__file__).resolve().parents[2]
            data_dir = repo_root / "data"
            scenario_path = Path(args.scenario) if args.scenario is not None else repo_root / "examples/settlement-001/scenario.json"
            explicit_catalogs = any(value is not None for value in (args.outcomes, args.studies, args.plant_addendum))
            if args.rollup_report is not None and not explicit_catalogs:
                outcomes_path = None
                studies_path = None
                plant_path = None
                rollup_path = Path(args.rollup_report)
            else:
                outcomes_path = Path(args.outcomes) if args.outcomes is not None else data_dir / "outcomes.json"
                studies_path = Path(args.studies) if args.studies is not None else data_dir / "studies.json"
                if args.plant_addendum is not None:
                    plant_path = Path(args.plant_addendum)
                else:
                    candidate = data_dir / "plant_addendum.json"
                    plant_path = candidate if candidate.is_file() else None
                if args.rollup_report is not None:
                    rollup_path = Path(args.rollup_report)
                elif not explicit_catalogs:
                    default_rollup = repo_root / "examples/plant-agriculture-rollup/report.json"
                    rollup_path = default_rollup if default_rollup.is_file() else None
                else:
                    rollup_path = None
            contribution = build_settlement_contribution(
                scenario_path,
                outcomes_path=outcomes_path,
                studies_path=studies_path,
                plant_addendum_path=plant_path,
                rollup_report_path=rollup_path,
                site=args.site,
            )
            if args.out is not None:
                encoded = write_settlement_contribution(contribution, args.out)
            else:
                encoded = encode_settlement_contribution(contribution)
            print(encoded.decode("utf-8"), end="")
            return 0
        if args.command == "emit-settlement-002":
            repo_root = Path(__file__).resolve().parents[2]
            data_dir = repo_root / "data"
            scenario_path = (
                Path(args.scenario)
                if args.scenario is not None
                else repo_root / "examples/settlement-002/scenario.json"
            )
            explicit_catalogs = any(
                value is not None for value in (args.outcomes, args.studies, args.plant_addendum)
            )
            if args.rollup_report is not None and not explicit_catalogs:
                outcomes_path = None
                studies_path = None
                plant_path = None
                rollup_path = Path(args.rollup_report)
            else:
                outcomes_path = Path(args.outcomes) if args.outcomes is not None else data_dir / "outcomes.json"
                studies_path = Path(args.studies) if args.studies is not None else data_dir / "studies.json"
                if args.plant_addendum is not None:
                    plant_path = Path(args.plant_addendum)
                else:
                    candidate = data_dir / "plant_addendum.json"
                    plant_path = candidate if candidate.is_file() else None
                if args.rollup_report is not None:
                    rollup_path = Path(args.rollup_report)
                elif not explicit_catalogs:
                    default_rollup = repo_root / "examples/plant-agriculture-rollup/report.json"
                    rollup_path = default_rollup if default_rollup.is_file() else None
                else:
                    rollup_path = None
            contribution, gaps_matrix = build_settlement_multisite_bundle(
                scenario_path,
                outcomes_path=outcomes_path,
                studies_path=studies_path,
                plant_addendum_path=plant_path,
                rollup_report_path=rollup_path,
            )
            encoded_contribution, _ = write_settlement_multisite_outputs(
                contribution,
                gaps_matrix,
                contribution_out=args.out,
                gaps_out=args.gaps_out,
            )
            print(encoded_contribution.decode("utf-8"), end="")
            return 0
        if args.command == "emit-settlement-003":
            repo_root = Path(__file__).resolve().parents[2]
            scenario_path = (
                Path(args.scenario)
                if args.scenario is not None
                else repo_root / DEFAULT_SCENARIO_003_RELPATH
            )
            contribution = build_settlement_003_contribution(
                scenario_path,
                repo_root=repo_root,
            )
            if args.out is not None:
                encoded = write_settlement_003_contribution(contribution, args.out)
            else:
                encoded = encode_settlement_003_contribution(contribution)
            print(encoded.decode("utf-8"), end="")
            return 0
        if args.command == "emit-settlement-004":
            repo_root = Path(__file__).resolve().parents[2]
            scenario_path = (
                Path(args.scenario)
                if args.scenario is not None
                else repo_root / DEFAULT_SCENARIO_004_RELPATH
            )
            contribution = build_settlement_004_contribution(
                scenario_path,
                repo_root=repo_root,
            )
            if args.out is not None:
                encoded = write_settlement_004_contribution(contribution, args.out)
            else:
                encoded = encode_settlement_004_contribution(contribution)
            print(encoded.decode("utf-8"), end="")
            return 0
        if args.command == "emit-settlement-005":
            repo_root = Path(__file__).resolve().parents[2]
            scenario_path = (
                Path(args.scenario)
                if args.scenario is not None
                else repo_root / DEFAULT_SCENARIO_005_RELPATH
            )
            contribution = build_settlement_005_contribution(
                scenario_path,
                repo_root=repo_root,
            )
            if args.out is not None:
                encoded = write_settlement_005_contribution(contribution, args.out)
            else:
                encoded = encode_settlement_005_contribution(contribution)
            print(encoded.decode("utf-8"), end="")
            return 0
        if args.command == "emit-settlement-006":
            repo_root = Path(__file__).resolve().parents[2]
            scenario_path = (
                Path(args.scenario)
                if args.scenario is not None
                else repo_root / DEFAULT_SCENARIO_006_RELPATH
            )
            contribution = build_settlement_006_contribution(
                scenario_path,
                repo_root=repo_root,
            )
            if args.out is not None:
                encoded = write_settlement_006_contribution(contribution, args.out)
            else:
                encoded = encode_settlement_006_contribution(contribution)
            print(encoded.decode("utf-8"), end="")
            return 0
        if args.command == "export-s3-worksheet":
            repo_root = Path(__file__).resolve().parents[2]
            scenario_path = (
                Path(args.scenario)
                if args.scenario is not None
                else repo_root / DEFAULT_SCENARIO_006_RELPATH
            )
            worksheet = build_owner_s3_worksheet(
                scenario_path,
                repo_root=repo_root,
            )
            if args.out is not None:
                encoded = write_owner_s3_worksheet(worksheet, args.out)
            else:
                encoded = encode_owner_s3_worksheet(worksheet)
            print(encoded.decode("utf-8"), end="")
            return 0
        if args.command == "emit-settlement-007":
            repo_root = Path(__file__).resolve().parents[2]
            scenario_path = (
                Path(args.scenario)
                if args.scenario is not None
                else repo_root / DEFAULT_SCENARIO_007_RELPATH
            )
            contribution = build_settlement_007_contribution(
                scenario_path,
                repo_root=repo_root,
            )
            if args.out is not None:
                encoded = write_settlement_007_contribution(contribution, args.out)
            else:
                encoded = encode_settlement_007_contribution(contribution)
            print(encoded.decode("utf-8"), end="")
            return 0
        if args.command == "perturbation-request-pack":
            repo_root = Path(__file__).resolve().parents[2]
            out_dir = Path(args.out_dir) if args.out_dir is not None else None
            if args.action == "emit":
                res = emit_perturbation_pack(repo_root=repo_root, out_dir=out_dir)
            else:
                res = check_perturbation_pack(repo_root=repo_root, out_dir=out_dir)
            print(json.dumps({"status": "ok", "action": args.action, "files": res}, indent=2, sort_keys=True))
            return 0
        if args.command == "audit-coverage" and args.input is None:
            data_dir = Path(__file__).resolve().parents[2] / "data"
            outcomes_path = Path(args.outcomes) if args.outcomes is not None else data_dir / "outcomes.json"
            studies_path = Path(args.studies) if args.studies is not None else data_dir / "studies.json"
            if args.plant_addendum is not None:
                plant_path = Path(args.plant_addendum)
            else:
                candidate = data_dir / "plant_addendum.json"
                plant_path = candidate if candidate.is_file() else None
            audit = build_coverage_audit(outcomes_path, studies_path, plant_addendum_path=plant_path)
            encoded = (json.dumps(audit, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")
            if args.out is not None:
                target = Path(args.out)
                if target.exists():
                    raise ValueError(f"Output path already exists; coverage audits are append-only: {target}")
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(encoded)
            print(encoded.decode("utf-8"), end="")
            return 0
        if args.command == "export-desk-receipt":
            receipt = export_desk_receipt(
                args.outcomes,
                args.studies,
                args.out,
                plant_addendum_path=args.plant_addendum,
            )
            print(json.dumps(receipt, indent=2, sort_keys=True, allow_nan=False))
            return 0
        if args.command == "audit-studies":
            report = study_report(args.input)
        elif args.command == "audit-outcomes":
            report = outcome_report(args.input, args.studies, domain=args.domain)
        elif args.command == "rollup-domains":
            report = domain_rollup(args.input, args.studies, domain=args.domain)
        elif args.command == "audit-variant-batch":
            report = variant_batch_report(args.input)
        elif args.command in ("audit-count-coverage", "audit-coverage"):
            document, digest = load(args.input)
            if document.get("origin") != "synthetic_example":
                raise ValueError("This demonstration input must declare synthetic_example")
            report = {"schema_version": 1, "origin": document["origin"], "input_sha256": digest, "audit": coverage(document)}
        encoded = json.dumps(report, indent=2, allow_nan=False) + "\n"
        output = Path(args.out)
        output.mkdir(parents=True, exist_ok=False)
        (output / "report.json").write_bytes(encoded.encode("utf-8"))
        print(encoded)
        return 0
    except (ValueError, OSError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
