"""Console audit and provenance tools; only fetch-receipt and fetch-dataset retrieve over the network."""

import argparse
import http.client
import json
import os
import re
import stat
import sys
import tempfile
from pathlib import Path
from urllib.parse import unquote, urlparse

from baseevidence import __version__
from baseevidence.agriculture_rollup import build_agriculture_rollup, encode_agriculture_rollup
from baseevidence.audit import STAGES, coverage, load, study_report, substitution
from baseevidence.batch import format_batch_csv, load_batch_targets, run_batch_triage
from baseevidence.behive_benchmark import run_benchmark as run_behive_benchmark
from baseevidence.chromatin_multiomic_empirical import (
    assess_chromatin_multiomic_empirical_input,
    encode_chromatin_multiomic_empirical,
    load_chromatin_multiomic_empirical_input,
)
from baseevidence.clonal_dynamics import (
    encode_clonal_dynamics,
    load_clonal_dynamics_input,
    simulate_clonal_dynamics_input,
)
from baseevidence.clonal_spatial_empirical import (
    assess_clonal_spatial_empirical_input,
    encode_clonal_spatial_empirical,
    load_clonal_spatial_empirical_input,
)
from baseevidence.combination_interaction_empirical import (
    assess_combination_interaction_empirical_input,
    encode_combination_interaction_empirical,
    load_combination_interaction_empirical_input,
)
from baseevidence.correction import correction
from baseevidence.coverage_audit import build_coverage_audit
from baseevidence.cross_model_safety_ledger import (
    compose_safety_evidence_ledger,
    encode_safety_evidence_ledger,
    write_safety_evidence_ledger_exclusive,
)
from baseevidence.datasets import (
    _require_https,
    _write_exclusive,
    fetch_be_datahive,
    fetch_url_dataset,
    validate_url_filename,
    verify_dataset_receipts,
)
from baseevidence.datasets import (
    verification_summary as dataset_verification_summary,
)
from baseevidence.delivery import DELIVERY_MODALITIES, DELIVERY_TISSUES, compare_delivery
from baseevidence.epigenetic_calibration import (
    calibrate_epigenetic_dynamics_input,
    encode_epigenetic_calibration,
    load_epigenetic_calibration_input,
)
from baseevidence.epigenetic_dynamics import (
    encode_epigenetic_dynamics,
    load_epigenetic_dynamics_input,
    simulate_epigenetic_dynamics_input,
)
from baseevidence.fetch import write_receipt
from baseevidence.genomic_instability_oncogenic_empirical import (
    assess_genomic_instability_oncogenic_empirical_input,
    encode_genomic_instability_oncogenic_empirical,
    load_genomic_instability_oncogenic_empirical_input,
)
from baseevidence.immune_pathology_empirical import (
    assess_immune_pathology_empirical_input,
    encode_immune_pathology_empirical,
    load_immune_pathology_empirical_input,
)
from baseevidence.knockout import scan_knockout_targets
from baseevidence.longevity_aging_empirical import (
    assess_longevity_aging_empirical_input,
    encode_longevity_aging_empirical,
    load_longevity_aging_empirical_input,
)
from baseevidence.mosaicism import simulate_mosaicism
from baseevidence.multiplex import simulate_multiplex
from baseevidence.offtarget_benchmark import (
    default_paths as offtarget_benchmark_default_paths,
)
from baseevidence.offtarget_benchmark import (
    run_offtarget_benchmark,
)
from baseevidence.offtarget_benchmark import (
    write_benchmark_outputs as write_offtarget_benchmark_outputs,
)
from baseevidence.offtarget_scanner import load_fasta, scan_indexed_reference, scan_offtargets
from baseevidence.oligo_design import (
    design_amplicon_primers,
    design_guide_oligos,
    format_oligo_order_csv,
    load_vector_profiles,
    verify_vector_sequence,
)
from baseevidence.organismal_exposure_empirical import (
    assess_organismal_exposure_empirical_input,
    encode_organismal_exposure_empirical,
    load_organismal_exposure_empirical_input,
)
from baseevidence.organismal_function_empirical import (
    assess_organismal_function_empirical_input,
    encode_organismal_function_empirical,
    load_organismal_function_empirical_input,
)
from baseevidence.outcomes import DESIGNS, DOMAINS, HIERARCHIES, SIGNAL_ROLES, STATUSES, domain_rollup, outcome_report
from baseevidence.perturbation_request_pack import check_perturbation_pack, emit_perturbation_pack
from baseevidence.pigmentation_dynamics import (
    encode_pigmentation_dynamics,
    load_pigmentation_dynamics_input,
    simulate_pigmentation_dynamics_input,
)
from baseevidence.pigmentation_empirical import (
    assess_pigmentation_evidence_input,
    encode_pigmentation_evidence,
    load_pigmentation_evidence_input,
)
from baseevidence.plant_addendum import audit_plant_addendum, export_desk_receipt
from baseevidence.plant_regeneration_generational_empirical import (
    assess_plant_regeneration_generational_empirical_input,
    encode_plant_regeneration_generational_empirical,
    load_plant_regeneration_generational_empirical_input,
)
from baseevidence.prime_editing import analyze_prime_site
from baseevidence.receipts import verification_summary, verify_receipts
from baseevidence.regenerative_repair_empirical import (
    assess_regenerative_repair_empirical_input,
    encode_regenerative_repair_empirical,
    load_regenerative_repair_empirical_input,
)
from baseevidence.reproductive_developmental_empirical import (
    assess_reproductive_developmental_empirical_input,
    encode_reproductive_developmental_empirical,
    load_reproductive_developmental_empirical_input,
)
from baseevidence.reversible_editors import analyze_adar_rna, analyze_promoter_crispri_a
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
from baseevidence.site_analysis import EDITOR_PRESETS, analyze_locus_panel, analyze_site, get_locus, load_loci
from baseevidence.spatial_clonal_dynamics import (
    encode_spatial_clonal_dynamics,
    load_spatial_clonal_dynamics_input,
    simulate_spatial_clonal_dynamics_input,
)
from baseevidence.strategy import recommend_strategy
from baseevidence.twinpe import TWINPE_PAYLOAD_PRESETS, analyze_twinpe
from baseevidence.variants import variant_batch_report
from baseevidence.web_bundle import audit_modalities_supplement, check_web_bundle, write_web_bundle


def _data_root() -> Path:
    base = Path(__file__).resolve()
    for parent in base.parents:
        if (parent / "pyproject.toml").is_file() and (parent / "data").is_dir():
            return parent
    return base.parents[2]


def _remove_stale(paths) -> None:
    for path in paths:
        if path.exists():
            path.unlink()
            print(f"removed stale artifact: {path}")


def _paged_artifacts(out_dir: Path, name: str) -> list[Path]:
    stem = re.sub(r"[^A-Za-z0-9._-]+", "_", name.strip())
    return [
        out_dir / f"receipt-{stem}.json",
        out_dir / "rows.jsonl",
        out_dir / "raw" / "pages.jsonl.gz",
    ]


def _url_artifact_paths(out_dir: Path, name: str, source_url: str, filename, license_url=None) -> list[Path]:
    _require_https(source_url, name)
    if license_url is not None:
        _require_https(license_url, name)
    stem = re.sub(r"[^A-Za-z0-9._-]+", "_", name.strip())
    if filename is None:
        filename = unquote(urlparse(source_url).path).rstrip("/").rsplit("/", 1)[-1]
        if filename:
            filename = validate_url_filename(filename, name)
    else:
        filename = validate_url_filename(filename, name)
    paths = [out_dir / f"receipt-{stem}.json"]
    if filename:
        paths.append(out_dir / "raw" / filename)
    return paths


def _validate_scan_flags(args) -> None:
    if args.genome_fasta is not None:
        return
    if args.verify_index:
        raise ValueError("--verify-index requires --genome-fasta")
    if args.no_verify_source:
        raise ValueError("--no-verify-source requires --genome-fasta")


class _NativeOutputContentMismatch(ValueError):
    pass


def _native_identity_matches(parent_fd: int, name: str, identity: tuple[int, int]) -> bool:
    try:
        current = os.lstat(name, dir_fd=parent_fd)
    except FileNotFoundError:
        return False
    return stat.S_ISREG(current.st_mode) and (current.st_dev, current.st_ino) == identity


def _native_verification_pass(parent_fd: int, created_fd: int, name: str, identity: tuple[int, int], encoded: bytes, expected_metadata: tuple[int, int, int] | None) -> tuple[int, int, int]:
    before = os.fstat(created_fd)
    metadata = (before.st_size, before.st_mtime_ns, before.st_ctime_ns)
    if expected_metadata is not None and metadata != expected_metadata:
        raise _NativeOutputContentMismatch("native output metadata changed between verification passes")
    if not stat.S_ISREG(before.st_mode) or not _native_identity_matches(parent_fd, name, identity):
        raise _NativeOutputContentMismatch("native output path identity changed before verification")
    os.lseek(created_fd, 0, os.SEEK_SET)
    offset = 0
    while offset < len(encoded):
        chunk = os.read(created_fd, min(1_048_576, len(encoded) - offset))
        if not chunk or chunk != encoded[offset:offset + len(chunk)]:
            raise _NativeOutputContentMismatch("native output content changed before verification")
        offset += len(chunk)
    if os.read(created_fd, 1):
        raise _NativeOutputContentMismatch("native output content changed before verification")
    after = os.fstat(created_fd)
    after_metadata = (after.st_size, after.st_mtime_ns, after.st_ctime_ns)
    if after_metadata != metadata or not _native_identity_matches(parent_fd, name, identity):
        raise _NativeOutputContentMismatch("native output content or metadata changed during verification")
    return after_metadata


def _cleanup_published_native_output(parent_fd: int, name: str, identity: tuple[int, int]) -> None:
    try:
        if _native_identity_matches(parent_fd, name, identity):
            os.unlink(name, dir_fd=parent_fd)
    except FileNotFoundError:
        pass


def _revalidate_native_output(target: Path, encoded: bytes) -> tuple[int, int, tuple[int, int]]:
    """Run two full content/identity/metadata verification passes before stdout."""
    parent_fd = os.open(target.parent, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
    created_fd = None
    try:
        created_fd = os.open(target.name, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0), dir_fd=parent_fd)
        created_stat = os.fstat(created_fd)
        if not stat.S_ISREG(created_stat.st_mode):
            raise ValueError("native output is not a regular file")
        identity = (created_stat.st_dev, created_stat.st_ino)
        first = _native_verification_pass(parent_fd, created_fd, target.name, identity, encoded, None)
        _native_verification_pass(parent_fd, created_fd, target.name, identity, encoded, first)
        return parent_fd, created_fd, identity
    except BaseException:
        if created_fd is not None:
            os.close(created_fd)
        os.close(parent_fd)
        raise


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
    site.add_argument("--locus", default=None, help="Curated GRCh38 locus ID from data/loci.json (alternative to --sequence/--position/--alt)")
    site.add_argument("--sequence", default=None, help="Reference forward-strand DNA sequence (A/C/G/T)")
    site.add_argument("--position", default=None, type=int, help="1-based forward-strand target nucleotide position")
    site.add_argument("--alt", default=None, help="Desired replacement base on the forward strand (A/C/G/T)")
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
        help="Optional 0-based reading-frame offset on --coding-strand for codon impact annotation",
    )
    site.add_argument(
        "--coding-strand",
        choices=("+", "-"),
        default=None,
        help="Coding strand ('+' or '-') used with --frame; auto-loaded from locus catalog when --locus is given",
    )
    site.add_argument("--out", default=None, help="Optional append-only destination JSON file path")

    prime = actions.add_parser(
        "analyze-prime",
        help="In-silico Prime Editing (pegRNA PBS/RTT + PE3/PE3b nick) geometry analyzer",
    )
    prime.add_argument("--locus", default=None, help="Curated GRCh38 locus ID from data/loci.json")
    prime.add_argument("--sequence", default=None, help="Reference forward-strand DNA sequence")
    prime.add_argument("--position", default=None, type=int, help="1-based forward-strand target position")
    prime.add_argument("--alt", default=None, help="Desired replacement base(s), or empty string '' for 1-bp deletion")
    prime.add_argument("--editors", nargs="+", default=("spcas9_ngg", "spg_ngn"), choices=sorted(EDITOR_PRESETS))
    prime.add_argument("--pbs-length", type=int, default=13)
    prime.add_argument("--rtt-overhang", type=int, default=10)
    prime.add_argument("--max-nick-distance", type=int, default=15)
    prime.add_argument(
        "--epeg-motif",
        choices=("none", "tevopreQ1", "mpknot"),
        default="none",
        help="Optional 3' epegRNA structured RNA motif (adds non-interfering 8-nt linker)",
    )
    prime.add_argument("--frame", type=int, choices=(0, 1, 2), default=None, help="Optional 0-based reading frame for codon & silent PAM/MMR helper suggestions")
    prime.add_argument("--coding-strand", choices=("+", "-"), default=None, help="Coding strand ('+' or '-') used with --frame")
    prime.add_argument("--out", default=None, help="Optional append-only destination JSON file path")

    adar = actions.add_parser(
        "analyze-rna-adar",
        help="In-silico reversible ADAR RNA base-editing (A->I/G) nearest-neighbor and arRNA guide analyzer",
    )
    adar.add_argument("--locus", default=None, help="Curated GRCh38 locus ID from data/loci.json (e.g., idua-w402x-adar, kcnj13-c158g-a)")
    adar.add_argument("--sequence", default=None, help="Coding/transcript-strand DNA or RNA sequence (or genomic DNA with --coding-strand -)")
    adar.add_argument("--position", default=None, type=int, help="1-based position of target base in input sequence")
    adar.add_argument("--half-window", type=int, default=15, help="Duplex half-window length around target A")
    adar.add_argument("--frame", type=int, choices=(0, 1, 2), default=None, help="Optional 0-based reading frame")
    adar.add_argument("--coding-strand", choices=("+", "-"), default=None, help="Coding strand ('+' or '-') when passing genomic DNA")
    adar.add_argument("--shield-bystanders", action="store_true", help="Install A-G mismatches in antisense arRNA opposite non-disfavored bystander As")
    adar.add_argument("--out", default=None, help="Optional append-only destination JSON file path")

    prom = actions.add_parser(
        "analyze-promoter",
        help="In-silico reversible CRISPRi (dCas9-KRAB/CRISPRoff) or CRISPRa promoter TSS-window scanner",
    )
    prom.add_argument("--locus", default=None, help="Curated promoter locus ID from data/loci.json (e.g., ar-promoter-tss)")
    prom.add_argument("--sequence", default=None, help="Forward-strand promoter DNA sequence")
    prom.add_argument("--tss", default=None, type=int, help="1-based TSS position in sequence")
    prom.add_argument("--mode", default="crispri", choices=("crispri", "crispra"))
    prom.add_argument("--gene-strand", default="+", choices=("+", "-"))
    prom.add_argument("--editors", nargs="+", default=("spcas9_ngg", "spg_ngn"), choices=sorted(EDITOR_PRESETS))
    prom.add_argument("--out", default=None, help="Optional append-only destination JSON file path")

    ot = actions.add_parser(
        "scan-offtargets",
        help="Local or seed-indexed genome-scale Cas-dependent off-target candidate scanner (MIT and/or CFD)",
    )
    ot.add_argument("--protospacer", required=True, help="Protospacer sequence (18-25 nt)")
    ot.add_argument("--reference", default=None, help="Inline DNA reference sequence to scan (local mode)")
    ot.add_argument("--fasta", default=None, help="Path to local FASTA file to scan (local mode)")
    ot.add_argument("--genome-fasta", default=None, help="Path to genome FASTA (plain or gzip) for the streaming seed index")
    ot.add_argument("--index-cache", default=None, help="SQLite index path for --genome-fasta (built automatically when absent)")
    ot.add_argument("--build-index", action="store_true", help="Force (re)build --index-cache from --genome-fasta before scanning")
    ot.add_argument("--score-model", default="mit", choices=("mit", "cfd", "both"), help="Per-site score model (default: mit)")
    ot.add_argument("--pam", default="NGG", help="IUPAC PAM pattern (default: NGG)")
    ot.add_argument("--max-mismatches", type=int, default=4)
    ot.add_argument("--seed-length", type=int, default=8)
    ot.add_argument("--verify-index", action="store_true", help="Re-hash stored index rows and report index_verified")
    ot.add_argument("--no-verify-source", action="store_true", help="Skip re-hashing the genome FASTA against the index source digest")
    ot.add_argument("--out", default=None, help="Optional append-only destination JSON file path")

    mos = actions.add_parser(
        "simulate-mosaicism",
        help="Diploid allele-to-cell coverage and 100-cell tissue-mosaicism analytical simulator",
    )
    mos.add_argument("--delivery", required=True, type=float, help="Fraction of target cells reached (0..1)")
    mos.add_argument("--edit-prob", required=True, type=float, help="Conditional per-allele edit probability (0..1)")
    mos.add_argument("--purity", type=float, default=1.0, help="Bystander-free intended-only purity among edited alleles (0..1)")
    mos.add_argument("--ploidy", type=int, choices=(1, 2), default=2)
    mos.add_argument("--cells", type=int, default=1000)
    mos.add_argument("--out", default=None, help="Optional append-only destination JSON file path")

    clonal = actions.add_parser(
        "simulate-clonal-dynamics",
        help="CLI-only deterministic fixed-population clonal-dynamics scenario arithmetic; no clinical cancer prediction",
    )
    clonal.add_argument("--scenario", required=True, help="baseevidence-clonal-dynamics-input/1 JSON path")
    clonal.add_argument("--out", default=None, help="Optional append-only destination JSON file path")

    spatial_clonal = actions.add_parser(
        "simulate-spatial-clonal-dynamics",
        help="CLI-only normalized global-mass selection and conservative directed movement; no spatial extent or clinical prediction",
    )
    spatial_clonal.add_argument("--scenario", required=True, help="baseevidence-spatial-clonal-input/1 JSON path")
    spatial_clonal.add_argument("--out", default=None, help="Optional exclusive append-only destination JSON file path")

    epigenetic = actions.add_parser(
        "simulate-epigenetic-dynamics",
        help="CLI-only deterministic independent epigenetic-state sensitivity arithmetic; no clock or clinical prediction",
    )
    epigenetic.add_argument("--scenario", required=True, help="baseevidence-epigenetic-dynamics-input/1 JSON path")
    epigenetic.add_argument("--out", default=None, help="Optional append-only destination JSON file path")

    calibration = actions.add_parser(
        "calibrate-epigenetic-dynamics",
        help="CLI-only donor-aware effective single-segment relaxation fits with independent biological evidence gates",
    )
    calibration.add_argument("--dataset", required=True, help="baseevidence-epigenetic-calibration-input/1 JSON path")
    calibration.add_argument("--out", default=None, help="Optional append-only destination JSON file path")

    clonal_empirical = actions.add_parser(
        "assess-clonal-evidence",
        help="CLI-only declared independent-unit clonal/spatial empirical accounting; no simulator, biological, or clinical claim",
    )
    clonal_empirical.add_argument("--dataset", required=True, help="baseevidence-clonal-spatial-empirical-input/1 JSON path")
    clonal_empirical.add_argument("--out", default=None, help="Optional exclusive append-only destination JSON file path")

    chromatin_empirical = actions.add_parser(
        "assess-chromatin-evidence",
        help="CLI-only declared independent-unit chromatin/multi-omic empirical accounting; no model fitting, biological, or clinical claim",
    )
    chromatin_empirical.add_argument("--dataset", required=True, help="baseevidence-chromatin-multiomic-empirical-input/1 JSON path")
    chromatin_empirical.add_argument("--out", default=None, help="Optional exclusive append-only destination JSON file path")

    organismal_empirical = actions.add_parser(
        "assess-organismal-function-evidence",
        help="CLI-only declared independent-unit organismal-function empirical accounting; no proxy substitution, model fitting, biological, or clinical claim",
    )
    organismal_empirical.add_argument("--dataset", required=True, help="baseevidence-organismal-function-empirical-input/1 JSON path")
    organismal_empirical.add_argument("--out", default=None, help="Optional exclusive append-only destination JSON file path")

    exposure_empirical = actions.add_parser(
        "assess-organismal-exposure-evidence",
        help="CLI-only declared independent-unit organismal-exposure empirical accounting; no PK fitting, biological, clinical, or environmental claim",
    )
    exposure_empirical.add_argument("--dataset", required=True, help="baseevidence-organismal-exposure-empirical-input/1 JSON path")
    exposure_empirical.add_argument("--out", default=None, help="Optional exclusive append-only destination JSON file path")

    immune_pathology_empirical = actions.add_parser(
        "assess-immune-pathology-evidence",
        help="CLI-only declared independent-unit human/animal immune-pathology empirical accounting; no risk, safety, efficacy, or clinical claim",
    )
    immune_pathology_empirical.add_argument("--dataset", required=True, help="baseevidence-immune-pathology-empirical-input/1 JSON path")
    immune_pathology_empirical.add_argument("--out", default=None, help="Optional exclusive append-only destination JSON file path")

    reproductive_developmental_empirical = actions.add_parser(
        "assess-reproductive-developmental-evidence",
        help="CLI-only declared independent-unit human/animal reproductive/developmental empirical accounting; no simulation, safety, efficacy, or clinical claim",
    )
    reproductive_developmental_empirical.add_argument("--dataset", required=True, help="baseevidence-reproductive-developmental-empirical-input/1 JSON path")
    reproductive_developmental_empirical.add_argument("--out", default=None, help="Optional exclusive append-only destination JSON file path")

    longevity_aging_empirical = actions.add_parser(
        "assess-longevity-aging-evidence",
        help="CLI-only declared independent-organism longevity/aging empirical accounting; no survival model, biological, clinical, efficacy, safety, or readiness claim",
    )
    longevity_aging_empirical.add_argument("--dataset", required=True, help="baseevidence-longevity-aging-empirical-input/1 JSON path")
    longevity_aging_empirical.add_argument("--out", default=None, help="Optional exclusive append-only destination JSON file path")

    regenerative_repair_empirical = actions.add_parser(
        "assess-regenerative-repair-evidence",
        help="CLI-only declared independent-organism/site regenerative-repair empirical accounting; no regeneration, function, safety, efficacy, or clinical claim",
    )
    regenerative_repair_empirical.add_argument("--dataset", required=True, help="baseevidence-regenerative-repair-empirical-input/1 JSON path")
    regenerative_repair_empirical.add_argument("--out", default=None, help="Optional exclusive append-only destination JSON file path")

    combination_interaction = actions.add_parser(
        "assess-combination-interaction-evidence",
        help="CLI-only declared pairwise combination-interaction research accounting; no recommendation, safety score, interaction model, or biological/clinical claim",
    )
    combination_interaction.add_argument("--dataset", required=True, help="baseevidence-combination-interaction-empirical-input/1 JSON path")
    combination_interaction.add_argument("--out", default=None, help="Optional exclusive append-only destination JSON file path")

    genomic_instability_empirical = actions.add_parser(
        "assess-genomic-instability-oncogenic-evidence",
        help="CLI-only declared independent-unit genomic-instability/oncogenic empirical accounting; no mutation burden, neoplasia, safety, efficacy, risk, or readiness claim",
    )
    genomic_instability_empirical.add_argument("--dataset", required=True, help="baseevidence-genomic-instability-oncogenic-empirical-input/1 JSON path")
    genomic_instability_empirical.add_argument("--out", default=None, help="Optional exclusive append-only destination JSON file path")

    plant_regeneration_empirical = actions.add_parser(
        "assess-plant-regeneration-generational-evidence",
        help="CLI-only native plant regeneration/clonal-cycle/sexual-generation empirical accounting; no simulation, safety, efficacy, or readiness claim",
    )
    plant_regeneration_empirical.add_argument("--dataset", required=True, help="baseevidence-plant-regeneration-generational-empirical-input/1 JSON path")
    plant_regeneration_empirical.add_argument("--out", default=None, help="Optional exclusive append-only destination JSON file path")

    pigmentation_empirical = actions.add_parser(
        "assess-pigmentation-evidence",
        help="CLI-only declared independent-unit pigmentation empirical accounting; no proxy substitution, model fitting, biological, or clinical claim",
    )
    pigmentation_empirical.add_argument("--dataset", required=True, help="baseevidence-pigmentation-evidence-input/1 JSON path")
    pigmentation_empirical.add_argument("--out", default=None, help="Optional exclusive append-only destination JSON file path")

    pigmentation = actions.add_parser(
        "simulate-pigmentation-dynamics",
        help="CLI-only regional normalized old/new skin-pigment arithmetic with UV, withdrawal, static edits, and fail-closed evidence gates",
    )
    pigmentation.add_argument("--scenario", required=True, help="baseevidence-pigmentation-dynamics-input/1 JSON path")
    pigmentation.add_argument("--out", default=None, help="Optional append-only destination JSON file path")

    safety_ledger = actions.add_parser(
        "compose-safety-evidence-ledger",
        help="CLI-only read-only composition of byte-pinned native evidence reports; no pooling, safety score, or clinical claim",
    )
    safety_ledger.add_argument("--request", required=True, help="baseevidence-cross-model-safety-ledger-input/1 JSON path")
    safety_ledger.add_argument("--out", default=None, help="Optional exclusive append-only destination JSON file path")

    mpx = actions.add_parser(
        "simulate-multiplex",
        help="Analytical multi-locus clean-cell yield, clonal screening effort, and Cas9 DSB translocation comparator",
    )
    mpx.add_argument("--loci", required=True, type=int, help="Number of simultaneously targeted loci (1..10)")
    mpx.add_argument(
        "--efficiency",
        required=True,
        nargs="+",
        type=float,
        help="Per-locus cell editing probability (single value applied to all loci, or one value per locus)",
    )
    mpx.add_argument("--purity", type=float, default=1.0, help="Bystander-free purity per locus (0..1)")
    mpx.add_argument("--confidence", type=float, default=0.95, help="Target probability of recovering >=1 clean clone (0..1)")
    mpx.add_argument("--ploidy", type=int, choices=(1, 2), default=2)
    mpx.add_argument("--out", default=None, help="Optional append-only destination JSON file path")

    panel_cmd = actions.add_parser(
        "compare-panel",
        help="Side-by-side in-silico comparison across all curated GRCh38 loci (or a sibling-repo track)",
    )
    panel_cmd.add_argument("--track", default=None, help="Filter by sibling repository slug (e.g., anagen, bioprinting-workbench)")
    panel_cmd.add_argument("--json", action="store_true", help="Emit full machine-readable JSON comparison report")
    panel_cmd.add_argument("--out", default=None, help="Optional append-only destination JSON file path")

    deliv_cmd = actions.add_parser(
        "compare-delivery",
        help="Quantitative cargo-payload, AAV packaging limit, tissue-barrier, and exposure-window delivery comparator",
    )
    deliv_cmd.add_argument("--modality", required=True, choices=sorted(DELIVERY_MODALITIES))
    deliv_cmd.add_argument("--tissue", required=True, choices=sorted(DELIVERY_TISSUES))
    deliv_cmd.add_argument("--require-reversible", action="store_true", help="Flag modalities that permanently mutate genomic DNA")
    deliv_cmd.add_argument("--json", action="store_true", help="Emit full machine-readable JSON comparison report")
    deliv_cmd.add_argument("--out", default=None, help="Optional append-only destination JSON file path")

    strat_cmd = actions.add_parser(
        "recommend-strategy",
        help="Unified end-to-end strategy triage combining sequence geometry, delivery feasibility, and reversibility",
    )
    strat_cmd.add_argument("--locus", default=None, help="Curated Ensembl locus ID from data/loci.json")
    strat_cmd.add_argument("--sequence", default=None, help="Reference forward-strand DNA sequence")
    strat_cmd.add_argument("--position", default=None, type=int, help="1-based target position")
    strat_cmd.add_argument("--alt", default=None, help="Desired replacement base(s)")
    strat_cmd.add_argument("--frame", type=int, choices=(0, 1, 2), default=None)
    strat_cmd.add_argument("--coding-strand", choices=("+", "-"), default="+")
    strat_cmd.add_argument("--tissue", default=None, choices=sorted(DELIVERY_TISSUES), help="Target tissue (auto-inferred when --locus is used)")
    strat_cmd.add_argument("--require-reversible", action="store_true", help="Require non-DNA-mutating reversible modality")
    strat_cmd.add_argument("--epeg-motif", choices=("none", "tevopreQ1", "mpknot"), default="tevopreQ1")
    strat_cmd.add_argument("--json", action="store_true", help="Emit full machine-readable JSON triage report")
    strat_cmd.add_argument("--out", default=None, help="Optional append-only destination JSON file path")

    batch_cmd = actions.add_parser(
        "batch-analyze",
        help="Batch multi-target strategy triage across a JSON or CSV list of curated loci or custom DNA variants",
    )
    batch_cmd.add_argument("--input", required=True, help="Path to batch targets JSON or CSV file")
    batch_cmd.add_argument("--tissue", default=None, choices=sorted(DELIVERY_TISSUES), help="Optional default tissue override")
    batch_cmd.add_argument("--require-reversible", action="store_true", help="Default reversibility constraint for targets without an explicit flag")
    batch_cmd.add_argument("--epeg-motif", choices=("none", "tevopreQ1", "mpknot"), default="tevopreQ1")
    batch_cmd.add_argument("--json", action="store_true", help="Emit full machine-readable JSON batch report")
    batch_cmd.add_argument("--out", default=None, help="Optional append-only destination JSON file path")
    batch_cmd.add_argument("--csv-out", default=None, help="Optional append-only destination RFC-4180 CSV file path")

    ko_cmd = actions.add_parser(
        "scan-knockout",
        help="Whole-sequence de novo base-editing knockout scanner (iSTOP premature stops & canonical splice-site disruption)",
    )
    ko_cmd.add_argument("--locus", default=None, help="Curated Ensembl locus ID from data/loci.json")
    ko_cmd.add_argument("--sequence", default=None, help="Forward-strand DNA sequence")
    ko_cmd.add_argument("--frame", type=int, choices=(0, 1, 2), default=None, help="0-based reading frame offset (auto-loaded with --locus; defaults to 0 for custom sequence)")
    ko_cmd.add_argument("--coding-strand", choices=("+", "-"), default=None, help="Coding strand ('+' or '-')")
    ko_cmd.add_argument("--editors", nargs="+", default=None, choices=sorted(EDITOR_PRESETS))
    ko_cmd.add_argument("--no-splice", action="store_true", help="Disable putative canonical GT/AG splice-motif scanning")
    ko_cmd.add_argument("--json", action="store_true", help="Emit full machine-readable JSON report")
    ko_cmd.add_argument("--out", default=None, help="Optional append-only destination JSON file path")

    tpe_cmd = actions.add_parser(
        "analyze-twinpe",
        help="Paired-flap twinPE designer for programmable deletions, replacements, and Bxb1 attB/attP recombinase landing pads",
    )
    tpe_cmd.add_argument("--locus", default=None, help="Curated Ensembl locus ID from data/loci.json")
    tpe_cmd.add_argument("--sequence", default=None, help="Forward-strand DNA sequence")
    tpe_cmd.add_argument("--edit-start", type=int, default=None, help="1-based start of forward-strand span to replace/delete (auto-loaded with --locus)")
    tpe_cmd.add_argument("--edit-end", type=int, default=None, help="1-based inclusive end of forward-strand span to replace/delete (auto-loaded with --locus)")
    tpe_cmd.add_argument("--payload", default="", help="Replacement DNA payload (empty string '' for deletion)")
    tpe_cmd.add_argument("--payload-preset", choices=sorted(TWINPE_PAYLOAD_PRESETS), default=None, help="Built-in Bxb1 attB/attP recombinase landing-pad preset")
    tpe_cmd.add_argument("--editors", nargs="+", default=("spcas9_ngg", "spg_ngn"), choices=sorted(EDITOR_PRESETS))
    tpe_cmd.add_argument("--pbs-length", type=int, default=13)
    tpe_cmd.add_argument("--overlap-length", type=int, default=None)
    tpe_cmd.add_argument("--epeg-motif", choices=("none", "tevopreQ1", "mpknot"), default="tevopreQ1")
    tpe_cmd.add_argument("--out", default=None, help="Optional append-only destination JSON file path")

    loci_cmd = actions.add_parser("list-loci", help="List curated GRCh38 benchmark loci from data/loci.json")
    loci_cmd.add_argument("--track", default=None, help="Filter by sibling repository slug (e.g., anagen, reversible-iris-color-change)")
    loci_cmd.add_argument("--json", action="store_true", help="Emit full JSON catalog summary")

    bundle_cmd = actions.add_parser(
        "build-web-bundle",
        help="Build or verify docs/data/hub-bundle.json for the static web explorer",
    )
    bundle_cmd.add_argument("--out", default=None, help="Destination JSON bundle path (default: docs/data/hub-bundle.json)")
    bundle_cmd.add_argument("--check", action="store_true", help="Verify committed bundle matches inputs byte-for-byte")

    mod_cmd = actions.add_parser(
        "audit-modalities",
        help="Verify the 6-paper Europe PMC additive modality supplement (CRISPRoff, ADAR LEAPER, eVLP, embryo DSB, SpG/SpRY, epegRNA)",
    )
    mod_cmd.add_argument("--json", action="store_true", help="Emit deterministic sorted-key JSON audit summary")
    actions.add_parser("schema", help="Controlled vocabularies only, not validation or interpretation")
    variants = actions.add_parser("audit-variant-batch", help="Classify declared variant corrections; no guide design or protocol")
    variants.add_argument("input")
    variants.add_argument("--out", required=True)
    receipts = actions.add_parser("verify-receipts", help="Structural receipt integrity, not re-retrieval or authentication")
    receipts.add_argument("paths", nargs="*", help="Receipt files; defaults to data/*receipt*.json")
    receipts.add_argument("--json", action="store_true",
                          help="Emit the stable machine-readable verification summary")
    datasets = actions.add_parser("verify-datasets", help="Structural dataset-sample receipt integrity, not re-retrieval or source truth")
    datasets.add_argument("paths", nargs="*", help="Dataset receipt files; defaults to data/datasets/*/receipt*.json")
    datasets.add_argument("--json", action="store_true",
                          help="Emit the stable machine-readable verification summary")
    fetch_dataset = actions.add_parser("fetch-dataset", help="Retrieve and pin a deterministic dataset sample under data/datasets/NAME")
    fetch_dataset.add_argument("name", help="Dataset fetcher name (known: be-datahive)")
    fetch_dataset.add_argument("--out", required=True, help="Destination dataset directory (must not already contain a receipt)")
    fetch_dataset.add_argument("--workers", type=int, default=4, help="Concurrent page requests (default: 4)")
    fetch_dataset.add_argument("--timeout", type=float, default=30, help="Per-request timeout seconds (default: 30)")
    fetch_dataset.add_argument("--force", action="store_true", help="Remove this fetch's existing receipt-<dataset>.json, rows.jsonl, and raw/pages.jsonl.gz first")
    fetch_url = actions.add_parser("fetch-dataset-url", help="Stream one HTTPS URL into an append-only single-file dataset receipt")
    fetch_url.add_argument("name", help="Dataset name recorded in the receipt")
    fetch_url.add_argument("source_url", help="HTTPS URL of one file to retain verbatim")
    fetch_url.add_argument("--out", required=True, help="Destination dataset directory (must not already contain a receipt)")
    fetch_url.add_argument("--filename", default=None, help="Retained file name below raw/; defaults to the URL basename")
    fetch_url.add_argument("--timeout", type=float, default=60, help="Request timeout seconds (default: 60)")
    fetch_url.add_argument("--header", action="append", default=None,
                           help="Extra request header 'Name: Value'; repeatable (Authorization is stripped on cross-origin redirects)")
    fetch_url.add_argument("--expected-sha256", default=None,
                           help="Fail unless the retrieved bytes hash to this lowercase SHA-256")
    fetch_url.add_argument("--license-url", default=None,
                           help="HTTPS URL of the source licence recorded in the receipt")
    fetch_url.add_argument("--now", default=None, help="Override retrieved_utc ISO timestamp")
    fetch_url.add_argument("--force", action="store_true", help="Remove the existing receipt and derived raw file first")
    fetch_behive = actions.add_parser("fetch-be-datahive", help="Retrieve the fixed BE-dataHIVE stride sample; retains raw pages and canonical rows")
    fetch_behive.add_argument("--out", required=True, help="Destination dataset directory (writes receipt-be-datahive.json, rows.jsonl, raw/pages.jsonl.gz)")
    fetch_behive.add_argument("--workers", type=int, default=4, help="Concurrent page requests (default: 4)")
    fetch_behive.add_argument("--timeout", type=float, default=30, help="Per-request timeout seconds (default: 30)")
    fetch_behive.add_argument("--force", action="store_true", help="Remove existing receipt-<dataset>.json, rows.jsonl, and raw/pages.jsonl.gz first")
    bench = actions.add_parser("benchmark-behive", help="Compare heuristic editing windows with pinned measured BE-dataHIVE bystander fractions")
    bench.add_argument("--rows", default=None, help="Pinned bystander JSONL; defaults to data/datasets/be_datahive/rows.jsonl")
    bench.add_argument("--receipt", default=None, help="Pinned receipt; defaults to receipt-be-datahive.json beside --rows")
    bench.add_argument("--out-dir", default=None, help="Destination directory; defaults to results/behive-window-benchmark")
    bench.add_argument("--allow-unverified", action="store_true", help="Run without a receipt, recording inputs.receipt_verified=false")
    ot_bench = actions.add_parser(
        "benchmark-offtarget",
        help="Empirically calibrate MIT (Hsu 2013) vs. CFD (Doench 2016) against pinned GUIDE-seq datasets",
    )
    ot_bench.add_argument("--tsai-raw", default=None, help="Pinned Tsai 2015 nbt.3117-S2.txt path")
    ot_bench.add_argument("--tsai-receipt", default=None, help="Pinned Tsai 2015 dataset receipt path")
    ot_bench.add_argument("--kleinstiver-raw", default=None, help="Pinned Kleinstiver 2015 CSV path")
    ot_bench.add_argument("--kleinstiver-receipt", default=None, help="Pinned Kleinstiver 2015 dataset receipt path")
    ot_bench.add_argument("--out-dir", default=None, help="Destination directory; defaults to results/offtarget-calibration")
    ot_bench.add_argument("--allow-unverified", action="store_true", help="Run without receipts, recording receipt_verified=false")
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
    design = actions.add_parser(
        "design-oligos",
        help="Bench-ready in-silico guide / synthetic-RNA / amplicon-primer orders, JSON and canonical CRLF CSV")
    design.add_argument("--locus", default=None, help="Curated locus ID from data/loci.json (alternative to --sequence)")
    design.add_argument("--sequence", default=None, help="Reference forward-strand DNA sequence (A/C/G/T)")
    design.add_argument("--position", type=int, default=None, help="1-based target nucleotide position")
    design.add_argument("--alt", default=None, help="Replacement base for guide design")
    design.add_argument("--mode", choices=("guide", "primer", "all"), default="guide")
    design.add_argument("--guide-type", choices=("sgRNA", "pegRNA", "epegRNA", "twinPE"), default=None)
    design.add_argument("--edit-start", type=int, default=None)
    design.add_argument("--edit-end", type=int, default=None)
    design.add_argument("--payload", default="")
    design.add_argument("--payload-preset", default=None)
    design.add_argument("--cloning-enzyme", choices=("BsaI", "BbsI", "BsmBI"), default=None)
    design.add_argument("--vector", default=None,
                        help="Vector profile key or Addgene ID override (e.g., 132777, 174038, 62988, 52961)")
    design.add_argument("--candidate-index", type=int, default=0)
    design.add_argument("--include-pe3", action="store_true")
    design.add_argument("--pbs-length", type=int, default=None,
                        help="PBS length override; default 13 (same as analyze-prime)")
    design.add_argument("--rtt-overhang", type=int, default=None,
                        help="RT overhang override; default 10")
    design.add_argument("--overlap-length", type=int, default=None,
                        help="twinPE 3'-flap overlap override; default 20")
    design.add_argument("--epeg-motif", choices=["tevopreQ1", "mpknot"], default=None,
                        help="epegRNA 3' motif override")
    design.add_argument("--compact-window-mode", action=argparse.BooleanOptionalAction, default=None,
                        help="Force compact amplicon window (--compact-window-mode) or standard-only (--no-compact-window-mode); default auto-enables compact mode when needed")
    design.add_argument("--frame", type=int, choices=(0, 1, 2), default=None)
    design.add_argument("--coding-strand", choices=("+", "-"), default=None)
    design.add_argument("--csv-out", default=None, help="Canonical CRLF order CSV (append-only)")
    design.add_argument("--out", default=None, help="JSON output file (append-only)")
    verify_seq = actions.add_parser(
        "verify-vector-sequence",
        help="Check a fetched vector sequence against pinned BsaI sites and the canonical digest")
    verify_seq.add_argument("--vector", required=True, help="Vector profile key or Addgene ID")
    verify_seq.add_argument("--seq", required=True, help="FASTA/GenBank/plain sequence file")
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
            locus_meta = None
            if args.locus is not None:
                loc = get_locus(args.locus)
                seq_val = args.sequence if args.sequence is not None else loc["starting_sequence"]
                pos_val = args.position if args.position is not None else loc["position"]
                alt_val = args.alt if args.alt is not None else loc["target_alt"]
                frame_val = args.frame if args.frame is not None else loc.get("frame")
                coding_strand_val = args.coding_strand if args.coding_strand is not None else loc.get("coding_strand", "+")
                locus_meta = {
                    "id": loc["id"],
                    "label": loc["label"],
                    "gene": loc["gene"],
                    "assembly": loc["assembly"],
                    "genomic_coordinate": f"chr{loc['chromosome']}:{loc['target_genomic_pos']}",
                    "sibling_repos": loc["sibling_repos"],
                }
            else:
                if args.sequence is None or args.position is None or args.alt is None:
                    raise ValueError("Provide either --locus or all of --sequence, --position, and --alt")
                seq_val, pos_val, alt_val, frame_val = args.sequence, args.position, args.alt, args.frame
                coding_strand_val = args.coding_strand if args.coding_strand is not None else "+"
            report = analyze_site(
                seq_val,
                position=pos_val,
                alt=alt_val,
                editors=args.editors,
                frame=frame_val,
                coding_strand=coding_strand_val,
            )
            if locus_meta is not None:
                report["locus"] = locus_meta
            encoded = (json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")
            if args.out is not None:
                target = Path(args.out)
                if target.exists():
                    raise ValueError(f"Output path already exists; site analyses are append-only: {target}")
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(encoded)
            print(encoded.decode("utf-8"), end="")
            return 0
        if args.command == "analyze-prime":
            locus_meta = None
            if args.locus is not None:
                loc = get_locus(args.locus)
                seq_val = args.sequence if args.sequence is not None else loc["starting_sequence"]
                pos_val = args.position if args.position is not None else loc["position"]
                alt_val = args.alt if args.alt is not None else loc["target_alt"]
                frame_val = args.frame if args.frame is not None else loc.get("frame")
                coding_strand_val = args.coding_strand if args.coding_strand is not None else loc.get("coding_strand", "+")
                locus_meta = {"id": loc["id"], "label": loc["label"], "genomic_coordinate": f"chr{loc['chromosome']}:{loc['target_genomic_pos']}"}
            else:
                if args.sequence is None or args.position is None or args.alt is None:
                    raise ValueError("Provide either --locus or all of --sequence, --position, and --alt")
                seq_val, pos_val, alt_val, frame_val = args.sequence, args.position, args.alt, args.frame
                coding_strand_val = args.coding_strand if args.coding_strand is not None else "+"
            report = analyze_prime_site(
                seq_val,
                position=pos_val,
                alt=alt_val,
                editors=args.editors,
                pbs_length=args.pbs_length,
                rtt_overhang=args.rtt_overhang,
                max_nick_distance=args.max_nick_distance,
                epeg_motif=None if args.epeg_motif == "none" else args.epeg_motif,
                frame=frame_val,
                coding_strand=coding_strand_val,
            )
            if locus_meta is not None:
                report["locus"] = locus_meta
            encoded = (json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")
            if args.out is not None:
                target = Path(args.out)
                if target.exists():
                    raise ValueError(f"Output path already exists: {target}")
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(encoded)
            print(encoded.decode("utf-8"), end="")
            return 0
        if args.command == "analyze-rna-adar":
            locus_meta = None
            if args.locus is not None:
                loc = get_locus(args.locus)
                seq_val = args.sequence if args.sequence is not None else loc["starting_sequence"]
                pos_val = args.position if args.position is not None else loc["position"]
                frame_val = args.frame if args.frame is not None else loc.get("frame")
                coding_strand_val = args.coding_strand if args.coding_strand is not None else loc.get("coding_strand", "+")
                locus_meta = {"id": loc["id"], "label": loc["label"], "genomic_coordinate": f"chr{loc['chromosome']}:{loc['target_genomic_pos']}"}
            else:
                if args.sequence is None or args.position is None:
                    raise ValueError("Provide either --locus or both --sequence and --position")
                seq_val, pos_val, frame_val = args.sequence, args.position, args.frame
                coding_strand_val = args.coding_strand if args.coding_strand is not None else "+"
            report = analyze_adar_rna(
                seq_val,
                position=pos_val,
                duplex_half_window=args.half_window,
                frame=frame_val,
                coding_strand=coding_strand_val,
                shield_bystanders=args.shield_bystanders,
            )
            if locus_meta is not None:
                report["locus"] = locus_meta
            encoded = (json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")
            if args.out is not None:
                target = Path(args.out)
                if target.exists():
                    raise ValueError(f"Output path already exists: {target}")
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(encoded)
            print(encoded.decode("utf-8"), end="")
            return 0
        if args.command == "analyze-promoter":
            locus_meta = None
            if args.locus is not None:
                loc = get_locus(args.locus)
                if loc.get("tss_position") is None:
                    raise ValueError(f"Locus '{args.locus}' does not declare a tss_position")
                seq_val = args.sequence if args.sequence is not None else loc["starting_sequence"]
                tss_val = args.tss if args.tss is not None else loc["tss_position"]
                strand_val = loc["gene_strand"]
                locus_meta = {"id": loc["id"], "label": loc["label"], "genomic_coordinate": f"chr{loc['chromosome']}:{loc['target_genomic_pos']}"}
            else:
                if args.sequence is None or args.tss is None:
                    raise ValueError("Provide either --locus or both --sequence and --tss")
                seq_val, tss_val, strand_val = args.sequence, args.tss, args.gene_strand
            report = analyze_promoter_crispri_a(
                seq_val,
                tss_position=tss_val,
                mode=args.mode,
                gene_strand=strand_val,
                editors=args.editors,
            )
            if locus_meta is not None:
                report["locus"] = locus_meta
            encoded = (json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")
            if args.out is not None:
                target = Path(args.out)
                if target.exists():
                    raise ValueError(f"Output path already exists: {target}")
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(encoded)
            print(encoded.decode("utf-8"), end="")
            return 0
        if args.command == "design-oligos":
            locus_meta = None
            if args.locus is not None:
                loc = get_locus(args.locus)
                seq_val = args.sequence if args.sequence is not None else loc["starting_sequence"]
                pos_val = args.position if args.position is not None else loc.get("position")
                alt_val = args.alt if args.alt is not None else loc.get("target_alt")
                fallback_pos = pos_val if pos_val is not None else loc.get("tss_position")
                loc_edit_start = loc.get("twinpe_edit_start")
                loc_edit_end = loc.get("twinpe_edit_end")
                edit_start_val = (args.edit_start if args.edit_start is not None
                                  else (loc_edit_start if loc_edit_start is not None else fallback_pos))
                edit_end_val = (args.edit_end if args.edit_end is not None
                                else (loc_edit_end if loc_edit_end is not None else edit_start_val))
                payload_val = args.payload
                preset_val = (args.payload_preset if args.payload_preset is not None
                              else loc.get("twinpe_payload_preset"))
                frame_val = args.frame if args.frame is not None else loc.get("frame")
                coding_val = (args.coding_strand if args.coding_strand is not None
                              else loc.get("coding_strand", "+"))
                default_mode = loc.get("default_mode", "")
                guide_val = args.guide_type
                if guide_val is None:
                    guide_val = "twinPE" if default_mode == "twinpe" else (
                        "epegRNA" if default_mode == "prime_editing" else "sgRNA")
                locus_meta = {"id": loc["id"], "label": loc["label"], "gene": loc["gene"]}
            else:
                seq_val = args.sequence
                pos_val = args.position
                alt_val = args.alt
                edit_start_val = args.edit_start if args.edit_start is not None else pos_val
                edit_end_val = args.edit_end if args.edit_end is not None else edit_start_val
                payload_val = args.payload
                preset_val = args.payload_preset
                frame_val = args.frame
                coding_val = args.coding_strand if args.coding_strand is not None else "+"
                guide_val = args.guide_type or "sgRNA"
                if seq_val is None:
                    raise ValueError("Provide --locus or --sequence")
                if args.mode in ("guide", "all"):
                    if guide_val in ("sgRNA", "pegRNA", "epegRNA") and (pos_val is None or alt_val is None):
                        raise ValueError("Custom guide design requires --position and --alt")
                    if guide_val == "twinPE" and (edit_start_val is None or edit_end_val is None):
                        raise ValueError("Custom twinPE design requires --edit-start and --edit-end")
            if args.vector is not None:
                profiles_doc = load_vector_profiles()
                vector_name = None
                if args.vector in profiles_doc["vectors"]:
                    vector_name = args.vector
                else:
                    for v_name, v_obj in profiles_doc["vectors"].items():
                        if v_obj.get("addgene_id") == args.vector:
                            vector_name = v_name
                            break
                if vector_name is None:
                    raise ValueError(f"Unknown vector profile '{args.vector}'")
                vec_enzyme = profiles_doc["vectors"][vector_name].get("cloning_enzyme")
                if args.cloning_enzyme is not None and args.cloning_enzyme != vec_enzyme:
                    raise ValueError(
                        f"Selected vector '{vector_name}' uses {vec_enzyme}, not --cloning-enzyme {args.cloning_enzyme}"
                    )
                enzyme = vec_enzyme
                if enzyme != "BsaI" and guide_val != "sgRNA":
                    raise ValueError("Only sgRNA can use BbsI or BsmBI; prime/twinPE routes need BsaI")
            else:
                enzyme = args.cloning_enzyme
                if enzyme is None:
                    enzyme = "BbsI" if guide_val == "sgRNA" else "BsaI"
                if enzyme != "BsaI" and guide_val != "sgRNA":
                    raise ValueError("Only sgRNA can use BbsI or BsmBI; prime/twinPE routes need BsaI")
                if guide_val in ("epegRNA", "twinPE") and args.epeg_motif == "mpknot":
                    vector_name = "pU6-pegRNA-GG-acceptor"
                else:
                    vector_name = {
                        ("sgRNA", "BsaI"): "pU6-pegRNA-GG-acceptor",
                        ("sgRNA", "BbsI"): "pSpCas9(BB)-2A-Puro (PX459) V2.0",
                        ("sgRNA", "BsmBI"): "lentiCRISPR v2",
                        ("pegRNA", "BsaI"): "pU6-pegRNA-GG-acceptor",
                        ("epegRNA", "BsaI"): "pU6-tevopreq1-GG-acceptor",
                        ("twinPE", "BsaI"): "pU6-tevopreq1-GG-acceptor",
                    }[(guide_val, enzyme)]
            guide_report = None
            primer_report = None
            if args.mode in ("guide", "all"):
                guide_report = design_guide_oligos(
                    seq_val,
                    guide_type=guide_val,
                    vector_profile=vector_name,
                    target_position=pos_val,
                    alt=alt_val,
                    edit_start=edit_start_val,
                    edit_end=edit_end_val,
                    payload=payload_val,
                    payload_preset=preset_val,
                    frame=frame_val,
                    coding_strand=coding_val,
                    candidate_index=args.candidate_index,
                    include_pe3=args.include_pe3,
                    pbs_length=args.pbs_length,
                    rtt_overhang=args.rtt_overhang,
                    overlap_length=args.overlap_length,
                    epeg_motif=args.epeg_motif,
                )
                if locus_meta is not None:
                    guide_report["locus"] = locus_meta
            if args.mode in ("primer", "all"):
                if edit_start_val is None or edit_end_val is None:
                    raise ValueError("Primer design requires --edit-start and --edit-end (or a locus edit span)")
                primer_report = design_amplicon_primers(
                    seq_val,
                    edit_start=edit_start_val,
                    edit_end=edit_end_val,
                    compact_window_mode=args.compact_window_mode,
                )
                if locus_meta is not None:
                    primer_report["locus"] = locus_meta
            if args.mode == "all":
                report = {
                    "schema_id": "baseevidence-oligo-order/1",
                    "in_silico_only": True,
                    "guide": guide_report,
                    "primers": primer_report,
                    "oligos": (guide_report or {}).get("oligos", []) + (primer_report or {}).get("oligos", []),
                    "order_route": (guide_report or {}).get("order_route", {}),
                    "notes": (guide_report or {}).get("notes", []) + (primer_report or {}).get("notes", []),
                }
            else:
                report = guide_report if guide_report is not None else primer_report
            encoded = (json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")
            if args.out is not None:
                target = Path(args.out)
                if target.exists():
                    raise ValueError(f"Output path already exists: {target}")
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(encoded)
            if args.csv_out is not None:
                target = Path(args.csv_out)
                if target.exists():
                    raise ValueError(f"CSV output path already exists: {target}")
                target.parent.mkdir(parents=True, exist_ok=True)
                csv_design = report
                if args.mode != "all":
                    csv_design = dict(report)
                    csv_design.setdefault("order_route", {
                        "vector": "amplicon" if args.mode == "primer" else vector_name,
                        "enzyme": "-" if args.mode == "primer" else enzyme,
                        "strategy": "amplicon PCR" if args.mode == "primer" else "guide insert",
                    })
                target.write_bytes(format_oligo_order_csv(csv_design).encode("utf-8"))
            print(encoded.decode("utf-8"), end="")
            return 0
        if args.command == "scan-offtargets":
            modes = [args.reference is not None, args.fasta is not None, args.genome_fasta is not None]
            if sum(modes) != 1:
                raise ValueError("Provide exactly one of --reference, --fasta, or --genome-fasta")
            _validate_scan_flags(args)
            if args.index_cache is not None and args.genome_fasta is None:
                raise ValueError("--index-cache requires --genome-fasta")
            if args.build_index and args.genome_fasta is None:
                raise ValueError("--build-index requires --genome-fasta")
            if args.genome_fasta is not None:
                if args.index_cache is None:
                    raise ValueError("--genome-fasta requires --index-cache")
                report = scan_indexed_reference(
                    args.protospacer,
                    genome_fasta=args.genome_fasta,
                    index_cache=args.index_cache,
                    pam=args.pam,
                    max_mismatches=args.max_mismatches,
                    seed_length=args.seed_length,
                    score_model=args.score_model,
                    build=args.build_index,
                    verify_index=args.verify_index,
                    verify_source=not args.no_verify_source,
                )
            else:
                refs = load_fasta(args.fasta) if args.fasta is not None else args.reference
                report = scan_offtargets(
                    args.protospacer,
                    references=refs,
                    pam=args.pam,
                    max_mismatches=args.max_mismatches,
                    seed_length=args.seed_length,
                    score_model=args.score_model,
                )
            encoded = (json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")
            if args.out is not None:
                target = Path(args.out)
                if target.exists():
                    raise ValueError(f"Output path already exists: {target}")
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(encoded)
            print(encoded.decode("utf-8"), end="")
            return 0
        if args.command == "simulate-mosaicism":
            report = simulate_mosaicism(
                delivery_fraction=args.delivery,
                per_allele_edit_prob=args.edit_prob,
                bystander_free_prob=args.purity,
                ploidy=args.ploidy,
                total_cells=args.cells,
            )
            encoded = (json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")
            if args.out is not None:
                target = Path(args.out)
                if target.exists():
                    raise ValueError(f"Output path already exists: {target}")
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(encoded)
            print(encoded.decode("utf-8"), end="")
            return 0
        if args.command == "simulate-clonal-dynamics":
            document = load_clonal_dynamics_input(args.scenario)
            report = simulate_clonal_dynamics_input(document)
            encoded = encode_clonal_dynamics(report)
            if args.out is not None:
                target = Path(args.out)
                if target.exists():
                    raise ValueError(f"Output path already exists; clonal-dynamics reports are append-only: {target}")
                target.parent.mkdir(parents=True, exist_ok=True)
                with target.open("xb") as handle:
                    handle.write(encoded)
            print(encoded.decode("utf-8"), end="")
            return 0
        if args.command == "simulate-spatial-clonal-dynamics":
            document = load_spatial_clonal_dynamics_input(args.scenario)
            report = simulate_spatial_clonal_dynamics_input(document)
            encoded = encode_spatial_clonal_dynamics(report)
            if args.out is not None:
                target = Path(args.out)
                if target.exists():
                    raise ValueError(f"Output path already exists; spatial-clonal reports are append-only: {target}")
                target.parent.mkdir(parents=True, exist_ok=True)
                _write_exclusive(target, encoded)
            print(encoded.decode("utf-8"), end="")
            return 0
        if args.command == "simulate-epigenetic-dynamics":
            document = load_epigenetic_dynamics_input(args.scenario)
            report = simulate_epigenetic_dynamics_input(document)
            encoded = encode_epigenetic_dynamics(report)
            if args.out is not None:
                target = Path(args.out)
                if target.exists():
                    raise ValueError(f"Output path already exists; epigenetic-dynamics reports are append-only: {target}")
                target.parent.mkdir(parents=True, exist_ok=True)
                with target.open("xb") as handle:
                    handle.write(encoded)
            print(encoded.decode("utf-8"), end="")
            return 0
        if args.command == "calibrate-epigenetic-dynamics":
            document = load_epigenetic_calibration_input(args.dataset)
            report = calibrate_epigenetic_dynamics_input(document)
            encoded = encode_epigenetic_calibration(report)
            if args.out is not None:
                target = Path(args.out)
                if target.exists():
                    raise ValueError(f"Output path already exists; epigenetic-calibration reports are append-only: {target}")
                target.parent.mkdir(parents=True, exist_ok=True)
                _write_exclusive(target, encoded)
            print(encoded.decode("utf-8"), end="")
            return 0
        if args.command == "assess-clonal-evidence":
            document = load_clonal_spatial_empirical_input(args.dataset)
            report = assess_clonal_spatial_empirical_input(document)
            encoded = encode_clonal_spatial_empirical(report)
            if args.out is not None:
                target = Path(args.out)
                if target.exists():
                    raise ValueError(f"Output path already exists; clonal/spatial empirical reports are append-only: {target}")
                target.parent.mkdir(parents=True, exist_ok=True)
                _write_exclusive(target, encoded)
            print(encoded.decode("utf-8"), end="")
            return 0
        if args.command == "assess-chromatin-evidence":
            document = load_chromatin_multiomic_empirical_input(args.dataset)
            report = assess_chromatin_multiomic_empirical_input(document)
            encoded = encode_chromatin_multiomic_empirical(report)
            if args.out is not None:
                target = Path(args.out)
                if target.exists():
                    raise ValueError(f"Output path already exists; chromatin/multi-omic empirical reports are append-only: {target}")
                target.parent.mkdir(parents=True, exist_ok=True)
                _write_exclusive(target, encoded)
            print(encoded.decode("utf-8"), end="")
            return 0
        if args.command == "assess-organismal-function-evidence":
            document = load_organismal_function_empirical_input(args.dataset)
            report = assess_organismal_function_empirical_input(document)
            encoded = encode_organismal_function_empirical(report)
            if args.out is not None:
                target = Path(args.out)
                if target.exists():
                    raise ValueError(f"Output path already exists; organismal-function empirical reports are append-only: {target}")
                target.parent.mkdir(parents=True, exist_ok=True)
                _write_exclusive(target, encoded)
            print(encoded.decode("utf-8"), end="")
            return 0
        if args.command == "assess-organismal-exposure-evidence":
            document = load_organismal_exposure_empirical_input(args.dataset)
            report = assess_organismal_exposure_empirical_input(document)
            encoded = encode_organismal_exposure_empirical(report)
            if args.out is not None:
                target = Path(args.out)
                if target.exists() or target.is_symlink():
                    raise ValueError(f"Output path already exists; organismal-exposure empirical reports are append-only: {target}")
                target.parent.mkdir(parents=True, exist_ok=True)
                try:
                    _write_exclusive(target, encoded)
                except FileExistsError as error:
                    raise ValueError(f"Output path already exists; organismal-exposure empirical reports are append-only: {target}") from error
                except ValueError as error:
                    if "exists already" in str(error) or "append-only" in str(error):
                        raise ValueError(f"Output path already exists; organismal-exposure empirical reports are append-only: {target}") from error
                    raise
            print(encoded.decode("utf-8"), end="")
            return 0
        if args.command == "assess-immune-pathology-evidence":
            document = load_immune_pathology_empirical_input(args.dataset)
            report = assess_immune_pathology_empirical_input(document)
            encoded = encode_immune_pathology_empirical(report)
            if args.out is not None:
                target = Path(args.out)
                if target.exists() or target.is_symlink():
                    raise ValueError(f"Output path already exists; immune-pathology empirical reports are append-only: {target}")
                target.parent.mkdir(parents=True, exist_ok=True)
                try:
                    _write_exclusive(target, encoded)
                except FileExistsError as error:
                    raise ValueError(f"Output path already exists; immune-pathology empirical reports are append-only: {target}") from error
                except ValueError as error:
                    if "exists already" in str(error) or "append-only" in str(error):
                        raise ValueError(f"Output path already exists; immune-pathology empirical reports are append-only: {target}") from error
                    raise
            print(encoded.decode("utf-8"), end="")
            return 0
        if args.command == "assess-reproductive-developmental-evidence":
            document = load_reproductive_developmental_empirical_input(args.dataset)
            report = assess_reproductive_developmental_empirical_input(document)
            encoded = encode_reproductive_developmental_empirical(report)
            if args.out is not None:
                target = Path(args.out)
                if target.exists() or target.is_symlink():
                    raise ValueError(f"Output path already exists; reproductive/developmental empirical reports are append-only: {target}")
                target.parent.mkdir(parents=True, exist_ok=True)
                try:
                    _write_exclusive(target, encoded)
                except FileExistsError as error:
                    raise ValueError(f"Output path already exists; reproductive/developmental empirical reports are append-only: {target}") from error
                except ValueError as error:
                    if "exists already" in str(error) or "append-only" in str(error):
                        raise ValueError(f"Output path already exists; reproductive/developmental empirical reports are append-only: {target}") from error
                    raise
            print(encoded.decode("utf-8"), end="")
            return 0
        if args.command == "assess-longevity-aging-evidence":
            document = load_longevity_aging_empirical_input(args.dataset)
            report = assess_longevity_aging_empirical_input(document)
            encoded = encode_longevity_aging_empirical(report)
            if args.out is not None:
                target = Path(args.out)
                if target.exists() or target.is_symlink():
                    raise ValueError(f"Output path already exists; longevity/aging empirical reports are append-only: {target}")
                target.parent.mkdir(parents=True, exist_ok=True)
                try:
                    _write_exclusive(target, encoded)
                except FileExistsError as error:
                    raise ValueError(f"Output path already exists; longevity/aging empirical reports are append-only: {target}") from error
                except ValueError as error:
                    if "exists already" in str(error) or "append-only" in str(error):
                        raise ValueError(f"Output path already exists; longevity/aging empirical reports are append-only: {target}") from error
                    raise
            print(encoded.decode("utf-8"), end="")
            return 0
        if args.command == "assess-regenerative-repair-evidence":
            document = load_regenerative_repair_empirical_input(args.dataset)
            report = assess_regenerative_repair_empirical_input(document)
            encoded = encode_regenerative_repair_empirical(report)
            target = None
            parent_fd = created_fd = identity = None
            temporary_directory = temporary_target = None
            try:
                if args.out is not None:
                    target = Path(args.out)
                    if target.exists() or target.is_symlink():
                        raise ValueError(f"Output path already exists; regenerative-repair empirical reports are append-only: {target}")
                    target.parent.mkdir(parents=True, exist_ok=True)
                    temporary_directory = Path(tempfile.mkdtemp(prefix=".wave26-native-", dir=target.parent))
                    temporary_target = temporary_directory / "report.json"
                    temporary_relative = Path(temporary_directory.name) / temporary_target.name
                    try:
                        _write_exclusive(temporary_target, encoded)
                    except FileExistsError as error:
                        raise ValueError(f"Output path already exists; regenerative-repair empirical reports are append-only: {target}") from error
                    except ValueError as error:
                        if "exists already" in str(error) or "append-only" in str(error):
                            raise ValueError(f"Output path already exists; regenerative-repair empirical reports are append-only: {target}") from error
                        raise
                    parent_fd = os.open(target.parent, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
                    temporary_fd = os.open(os.fspath(temporary_relative), os.O_RDONLY, dir_fd=parent_fd)
                    try:
                        os.fsync(temporary_fd)
                    finally:
                        os.close(temporary_fd)
                    # Atomic no-overwrite publication. Existing destinations and
                    # racing creators win; the final path is never cleaned up.
                    os.link(os.fspath(temporary_relative), target.name, src_dir_fd=parent_fd, dst_dir_fd=parent_fd)
                    os.fsync(parent_fd)
                    os.close(parent_fd)
                    parent_fd = None
                    parent_fd, created_fd, identity = _revalidate_native_output(target, encoded)
                sys.stdout.buffer.write(encoded)
                sys.stdout.buffer.flush()
            finally:
                if temporary_target is not None:
                    try:
                        if parent_fd is not None:
                            os.unlink(os.fspath(temporary_relative), dir_fd=parent_fd)
                        else:
                            temporary_target.unlink(missing_ok=True)
                    except FileNotFoundError:
                        pass
                if temporary_directory is not None:
                    try:
                        if parent_fd is not None:
                            os.rmdir(temporary_directory.name, dir_fd=parent_fd)
                        else:
                            temporary_directory.rmdir()
                    except FileNotFoundError:
                        pass
                if created_fd is not None:
                    os.close(created_fd)
                if parent_fd is not None:
                    os.close(parent_fd)
            return 0
        if args.command == "assess-combination-interaction-evidence":
            document = load_combination_interaction_empirical_input(args.dataset)
            report = assess_combination_interaction_empirical_input(document)
            encoded = encode_combination_interaction_empirical(report)
            target = None
            parent_fd = created_fd = identity = None
            temporary_directory = temporary_target = None
            try:
                if args.out is not None:
                    target = Path(args.out)
                    if target.exists() or target.is_symlink():
                        raise ValueError(f"Output path already exists; combination-interaction empirical reports are append-only: {target}")
                    target.parent.mkdir(parents=True, exist_ok=True)
                    temporary_directory = Path(tempfile.mkdtemp(prefix=".wave27-native-", dir=target.parent))
                    temporary_target = temporary_directory / "report.json"
                    temporary_relative = Path(temporary_directory.name) / temporary_target.name
                    try:
                        _write_exclusive(temporary_target, encoded)
                    except FileExistsError as error:
                        raise ValueError(f"Output path already exists; combination-interaction empirical reports are append-only: {target}") from error
                    except ValueError as error:
                        if "exists already" in str(error) or "append-only" in str(error):
                            raise ValueError(f"Output path already exists; combination-interaction empirical reports are append-only: {target}") from error
                        raise
                    parent_fd = os.open(target.parent, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
                    temporary_fd = os.open(os.fspath(temporary_relative), os.O_RDONLY, dir_fd=parent_fd)
                    try:
                        os.fsync(temporary_fd)
                    finally:
                        os.close(temporary_fd)
                    os.link(os.fspath(temporary_relative), target.name, src_dir_fd=parent_fd, dst_dir_fd=parent_fd)
                    os.fsync(parent_fd)
                    os.close(parent_fd)
                    parent_fd = None
                    parent_fd, created_fd, identity = _revalidate_native_output(target, encoded)
                sys.stdout.buffer.write(encoded)
                sys.stdout.buffer.flush()
            finally:
                if temporary_target is not None:
                    try:
                        if parent_fd is not None:
                            os.unlink(os.fspath(temporary_relative), dir_fd=parent_fd)
                        else:
                            temporary_target.unlink(missing_ok=True)
                    except FileNotFoundError:
                        pass
                if temporary_directory is not None:
                    try:
                        if parent_fd is not None:
                            os.rmdir(temporary_directory.name, dir_fd=parent_fd)
                        else:
                            temporary_directory.rmdir()
                    except FileNotFoundError:
                        pass
                if created_fd is not None:
                    os.close(created_fd)
                if parent_fd is not None:
                    os.close(parent_fd)
            return 0
        if args.command == "assess-genomic-instability-oncogenic-evidence":
            document = load_genomic_instability_oncogenic_empirical_input(args.dataset)
            report = assess_genomic_instability_oncogenic_empirical_input(document)
            encoded = encode_genomic_instability_oncogenic_empirical(report)
            target = None
            parent_fd = created_fd = identity = None
            temporary_directory = temporary_target = None
            destination_identity = None
            try:
                if args.out is not None:
                    target = Path(args.out)
                    if target.exists() or target.is_symlink():
                        raise ValueError(f"Output path already exists; genomic-instability oncogenic empirical reports are append-only: {target}")
                    target.parent.mkdir(parents=True, exist_ok=True)
                    temporary_directory = Path(tempfile.mkdtemp(prefix=".wave28-native-", dir=target.parent))
                    temporary_target = temporary_directory / "report.json"
                    temporary_relative = Path(temporary_directory.name) / temporary_target.name
                    try:
                        _write_exclusive(temporary_target, encoded)
                    except FileExistsError as error:
                        raise ValueError(f"Output path already exists; genomic-instability oncogenic empirical reports are append-only: {target}") from error
                    except ValueError as error:
                        if "exists already" in str(error) or "append-only" in str(error):
                            raise ValueError(f"Output path already exists; genomic-instability oncogenic empirical reports are append-only: {target}") from error
                        raise
                    parent_fd = os.open(target.parent, os.O_RDONLY | getattr(os, "O_DIRECTORY", 0))
                    temporary_fd = os.open(os.fspath(temporary_relative), os.O_RDONLY, dir_fd=parent_fd)
                    try:
                        os.fsync(temporary_fd)
                        temporary_stat = os.fstat(temporary_fd)
                        destination_identity = (temporary_stat.st_dev, temporary_stat.st_ino)
                    finally:
                        os.close(temporary_fd)
                    os.link(os.fspath(temporary_relative), target.name, src_dir_fd=parent_fd, dst_dir_fd=parent_fd)
                    try:
                        os.fsync(parent_fd)
                        revalidated_parent_fd, created_fd, identity = _revalidate_native_output(target, encoded)
                    except BaseException:
                        if destination_identity is not None and parent_fd is not None:
                            _cleanup_published_native_output(parent_fd, target.name, destination_identity)
                        raise
                    os.close(revalidated_parent_fd)
                sys.stdout.buffer.write(encoded)
                sys.stdout.buffer.flush()
            finally:
                if temporary_target is not None:
                    try:
                        if parent_fd is not None:
                            os.unlink(os.fspath(temporary_relative), dir_fd=parent_fd)
                        else:
                            temporary_target.unlink(missing_ok=True)
                    except FileNotFoundError:
                        pass
                if temporary_directory is not None:
                    try:
                        if parent_fd is not None:
                            os.rmdir(temporary_directory.name, dir_fd=parent_fd)
                        else:
                            temporary_directory.rmdir()
                    except FileNotFoundError:
                        pass
                if created_fd is not None:
                    os.close(created_fd)
                if parent_fd is not None:
                    os.close(parent_fd)
            return 0
        if args.command == "assess-plant-regeneration-generational-evidence":
            document = load_plant_regeneration_generational_empirical_input(args.dataset)
            report = assess_plant_regeneration_generational_empirical_input(document)
            encoded = encode_plant_regeneration_generational_empirical(report)
            if args.out is not None:
                target = Path(args.out)
                if target.exists() or target.is_symlink():
                    raise ValueError(f"Output path already exists; plant regeneration/generational empirical reports are append-only: {target}")
                target.parent.mkdir(parents=True, exist_ok=True)
                try:
                    _write_exclusive(target, encoded)
                except FileExistsError as error:
                    raise ValueError(f"Output path already exists; plant regeneration/generational empirical reports are append-only: {target}") from error
                except ValueError as error:
                    if "exists already" in str(error) or "append-only" in str(error):
                        raise ValueError(f"Output path already exists; plant regeneration/generational empirical reports are append-only: {target}") from error
                    raise
            print(encoded.decode("utf-8"), end="")
            return 0
        if args.command == "assess-pigmentation-evidence":
            document = load_pigmentation_evidence_input(args.dataset)
            report = assess_pigmentation_evidence_input(document)
            encoded = encode_pigmentation_evidence(report)
            if args.out is not None:
                target = Path(args.out)
                if target.exists() or target.is_symlink():
                    raise ValueError(f"Output path already exists; pigmentation empirical reports are append-only: {target}")
                target.parent.mkdir(parents=True, exist_ok=True)
                try:
                    _write_exclusive(target, encoded)
                except FileExistsError as error:
                    raise ValueError(f"Output path already exists; pigmentation empirical reports are append-only: {target}") from error
                except ValueError as error:
                    if "exists already" in str(error) or "append-only" in str(error):
                        raise ValueError(f"Output path already exists; pigmentation empirical reports are append-only: {target}") from error
                    raise
            print(encoded.decode("utf-8"), end="")
            return 0
        if args.command == "simulate-pigmentation-dynamics":
            document = load_pigmentation_dynamics_input(args.scenario)
            report = simulate_pigmentation_dynamics_input(document)
            encoded = encode_pigmentation_dynamics(report)
            if args.out is not None:
                target = Path(args.out)
                if target.exists():
                    raise ValueError(f"Output path already exists; pigmentation-dynamics reports are append-only: {target}")
                target.parent.mkdir(parents=True, exist_ok=True)
                _write_exclusive(target, encoded)
            print(encoded.decode("utf-8"), end="")
            return 0
        if args.command == "compose-safety-evidence-ledger":
            report = compose_safety_evidence_ledger(args.request)
            encoded = encode_safety_evidence_ledger(report)
            if args.out is not None:
                write_safety_evidence_ledger_exclusive(args.out, encoded)
            print(encoded.decode("utf-8"), end="")
            return 0
        if args.command == "simulate-multiplex":
            eff_arg = args.efficiency[0] if len(args.efficiency) == 1 else args.efficiency
            report = simulate_multiplex(
                loci_count=args.loci,
                per_locus_cell_efficiency=eff_arg,
                purity_per_locus=args.purity,
                confidence=args.confidence,
                ploidy=args.ploidy,
            )
            encoded = (json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")
            if args.out is not None:
                target = Path(args.out)
                if target.exists():
                    raise ValueError(f"Output path already exists: {target}")
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(encoded)
            print(encoded.decode("utf-8"), end="")
            return 0
        if args.command == "compare-panel":
            report = analyze_locus_panel(track=args.track)
            encoded = (json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")
            if args.out is not None:
                target = Path(args.out)
                if target.exists():
                    raise ValueError(f"Output path already exists: {target}")
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(encoded)
            if args.json:
                print(encoded.decode("utf-8"), end="")
            else:
                print(f"{'Locus':22s} {'Coord':18s} {'Chem':12s} {'BE (0-bys)':12s} {'PE':4s} {'ADAR':10s} {'CRISPRi':7s} Codon")
                for row in report["rows"]:
                    imp = row["target_codon_impact"]
                    codon_txt = "-" if imp is None else f"{imp['ref_codon']}({imp['ref_aa']})->{imp['alt_codon']}({imp['alt_aa']}) [{imp['consequence']}]"
                    be_txt = f"{row['base_editor_candidates']} ({row['zero_bystander_candidates']})"
                    adar_txt = "-" if row.get("adar_rna") is None else f"{row['adar_rna']['triplet_context']}({row['adar_rna']['preference_score']:.2f})"
                    ci_txt = "-" if row["crispri_candidates"] is None else str(row["crispri_candidates"])
                    print(f"{row['id']:22s} {row['genomic_coordinate']:18s} {row['chemistry']:12s} {be_txt:12s} {row['prime_candidates']:<4d} {adar_txt:10s} {ci_txt:7s} {codon_txt}")
            return 0
        if args.command == "compare-delivery":
            report = compare_delivery(
                modality=args.modality,
                tissue=args.tissue,
                require_reversible=args.require_reversible,
            )
            encoded = (json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")
            if args.out is not None:
                target = Path(args.out)
                if target.exists():
                    raise ValueError(f"Output path already exists: {target}")
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(encoded)
            if args.json:
                print(encoded.decode("utf-8"), end="")
            else:
                inp = report["inputs"]
                print(f"Delivery fit: {inp['modality_name']} (~{inp['payload_kb']} kb) -> {inp['tissue_name']}")
                if report["reversibility_conflict"]:
                    print(f"WARNING: {report['reversibility_note']}")
                print(f"Tissue barrier: {report['tissue_barrier_note']}")
                for r in report["routes"]:
                    cites = f" [{', '.join(r['cited_study_ids'])}]" if r["cited_study_ids"] else ""
                    print(f"- {r['feasibility_tier']:26s} {r['vehicle_name']} ({r['packaging_status']}, {r['exposure_window']}){cites}")
            return 0
        if args.command == "recommend-strategy":
            report = recommend_strategy(
                locus_id=args.locus,
                sequence=args.sequence,
                position=args.position,
                alt=args.alt,
                frame=args.frame,
                coding_strand=args.coding_strand,
                tissue=args.tissue,
                require_reversible=args.require_reversible,
                epeg_motif=None if args.epeg_motif == "none" else args.epeg_motif,
            )
            encoded = (json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")
            if args.out is not None:
                target = Path(args.out)
                if target.exists():
                    raise ValueError(f"Output path already exists: {target}")
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(encoded)
            if args.json:
                print(encoded.decode("utf-8"), end="")
            else:
                label = report["locus"]["id"] if report["locus"] else "custom-target"
                print(f"Strategy triage: {label} -> {report['inputs']['tissue_name']} (require_reversible={report['inputs']['require_reversible']})")
                print(f"Recommended: {report['recommended_modality_name']} via {report['top_delivery_vehicle']} ({report['top_delivery_tier']})")
                print(f"Key bottleneck: {report['key_bottleneck']}")
                for opt in report["ranked_options"]:
                    rev_flag = " [REV-CONFLICT]" if opt["reversibility_conflict"] else ""
                    print(f"- {opt['modality']:20s} seq={opt['sequence_fit_tier']:14s} deliv={opt['top_delivery_tier']:26s} via {opt['top_delivery_vehicle']}{rev_flag}")
            return 0
        if args.command == "batch-analyze":
            targets = load_batch_targets(args.input)
            report = run_batch_triage(
                targets,
                default_tissue=args.tissue,
                default_require_reversible=args.require_reversible,
                epeg_motif=None if args.epeg_motif == "none" else args.epeg_motif,
            )
            encoded = (json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")
            if args.out is not None:
                target = Path(args.out)
                if target.exists():
                    raise ValueError(f"Output path already exists: {target}")
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(encoded)
            if args.csv_out is not None:
                csv_target = Path(args.csv_out)
                if csv_target.exists():
                    raise ValueError(f"Output path already exists: {csv_target}")
                csv_target.parent.mkdir(parents=True, exist_ok=True)
                csv_target.write_bytes(format_batch_csv(report).encode("utf-8"))
            if args.json:
                print(encoded.decode("utf-8"), end="")
            else:
                print(f"{'Target':26s} {'Chem':12s} {'Recommended':20s} {'Delivery':26s} {'BE(0b)':8s} {'PE(ok)':8s}")
                for row in report["results"]:
                    be_txt = f"{row['base_editor_candidates']}({row['zero_bystander_candidates']})"
                    pe_txt = f"{row['prime_candidates']}({row['prime_warning_free_candidates']})"
                    print(
                        f"{row['id']:26s} {row['chemistry']:12s} {row['recommended_modality']:20s} "
                        f"{row['top_delivery_vehicle']:26s} {be_txt:8s} {pe_txt:8s}"
                    )
            return 0
        if args.command == "scan-knockout":
            locus_meta = None
            if args.locus is not None:
                loc = get_locus(args.locus)
                seq_val = args.sequence if args.sequence is not None else loc["starting_sequence"]
                frame_val = args.frame if args.frame is not None else loc.get("frame")
                cs_val = args.coding_strand if args.coding_strand is not None else loc.get("coding_strand", "+")
                locus_meta = {"id": loc["id"], "label": loc["label"], "genomic_coordinate": f"chr{loc['chromosome']}:{loc['target_genomic_pos']}"}
            else:
                if args.sequence is None:
                    raise ValueError("Provide either --locus or --sequence")
                seq_val = args.sequence
                frame_val = 0 if args.frame is None else args.frame
                cs_val = "+" if args.coding_strand is None else args.coding_strand
            report = scan_knockout_targets(
                seq_val,
                frame=frame_val,
                coding_strand=cs_val,
                editors=args.editors,
                include_splice_motifs=not args.no_splice,
            )
            if locus_meta is not None:
                report["locus"] = locus_meta
            encoded = (json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")
            if args.out is not None:
                target = Path(args.out)
                if target.exists():
                    raise ValueError(f"Output path already exists: {target}")
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(encoded)
            if args.json:
                print(encoded.decode("utf-8"), end="")
            else:
                label = locus_meta["id"] if locus_meta else "custom-sequence"
                sm = report["summary"]
                print(
                    f"Knockout scan ({label}): {sm['total_targetable_sites']} targetable site(s) "
                    f"({sm['istop_sites']} iSTOP, {sm['splice_donor_sites']} donor, {sm['splice_acceptor_sites']} acceptor; {sm['zero_bystander_sites']} zero-bystander)"
                )
                for t in report["targets"][:20]:
                    nmd = " [NMD-CAUTION]" if t["nmd_escape_caution"] else ""
                    print(
                        f"- pos {t['forward_position']:<4d} {t['ref_base']}>{t['alt_base']} [{t['mechanism']:15s}] "
                        f"{t['codon_change']:24s} {t['best_editor']:18s} {t['best_protospacer']}[{t['best_pam']}] "
                        f"({t['zero_bystander_candidates']}/{t['total_candidates']} 0-bys){nmd}"
                    )
            return 0
        if args.command == "analyze-twinpe":
            locus_meta = None
            if args.locus is not None:
                loc = get_locus(args.locus)
                seq_val = args.sequence if args.sequence is not None else loc["starting_sequence"]
                edit_start_val = args.edit_start if args.edit_start is not None else loc.get("twinpe_edit_start")
                edit_end_val = args.edit_end if args.edit_end is not None else loc.get("twinpe_edit_end")
                payload_preset_val = args.payload_preset if args.payload_preset is not None else loc.get("twinpe_payload_preset")
                overlap_val = args.overlap_length if args.overlap_length is not None else loc.get("twinpe_overlap_length") or 20
                locus_meta = {"id": loc["id"], "label": loc["label"], "genomic_coordinate": f"chr{loc['chromosome']}:{loc['target_genomic_pos']}"}
            else:
                if args.sequence is None:
                    raise ValueError("Provide either --locus or --sequence")
                seq_val = args.sequence
                edit_start_val = args.edit_start
                edit_end_val = args.edit_end
                payload_preset_val = args.payload_preset
                overlap_val = args.overlap_length if args.overlap_length is not None else 20
                if edit_start_val is None or edit_end_val is None:
                    raise ValueError("Custom twinPE requires --edit-start and --edit-end")
            report = analyze_twinpe(
                seq_val,
                edit_start=edit_start_val,
                edit_end=edit_end_val,
                payload=args.payload,
                payload_preset=payload_preset_val,
                editors=args.editors,
                pbs_length=args.pbs_length,
                overlap_length=overlap_val,
                epeg_motif=None if args.epeg_motif == "none" else args.epeg_motif,
            )
            if locus_meta is not None:
                report["locus"] = locus_meta
            encoded = (json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")
            if args.out is not None:
                target = Path(args.out)
                if target.exists():
                    raise ValueError(f"Output path already exists: {target}")
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(encoded)
            print(encoded.decode("utf-8"), end="")
            return 0
        if args.command == "list-loci":
            loci = load_loci()
            if args.track is not None:
                loci = [item for item in loci if args.track in item.get("sibling_repos", [])]
            if args.json:
                print(json.dumps({"count": len(loci), "loci": loci}, indent=2, sort_keys=True))
            else:
                for item in loci:
                    repos = ", ".join(item.get("sibling_repos", []))
                    print(f"{item['id']:22s} chr{item['chromosome']}:{item['target_genomic_pos']:<10d} [{item['default_mode']:13s}] {item['label']} ({repos})")
            return 0
        if args.command == "verify-vector-sequence":
            try:
                profiles = load_vector_profiles()
                sequence_text = Path(args.seq).read_text(encoding="utf-8")
                result = verify_vector_sequence(profiles, args.vector, sequence_text)
            except (ValueError, OSError) as error:
                print(json.dumps({"status": "error", "error": str(error)}, indent=2, sort_keys=True))
                return 1
            print(json.dumps(result, indent=2, sort_keys=True, allow_nan=False))
            return 0
        if args.command == "build-web-bundle":
            if args.check:
                res = check_web_bundle(args.out)
                print(json.dumps(res, indent=2, sort_keys=True))
                return 0
            target, encoded = write_web_bundle(args.out)
            print(json.dumps({"status": "written", "path": str(target), "bytes": len(encoded)}, indent=2, sort_keys=True))
            return 0
        if args.command == "audit-modalities":
            res = audit_modalities_supplement()
            if args.json:
                print(json.dumps(res, indent=2, sort_keys=True, allow_nan=False))
            else:
                print(f"Verified {res['study_count']} additive modality studies (epmc sha256={res['epmc_response_sha256'][:12]}...)")
                for s in res["studies"]:
                    print(f"- {s['id']:26s} [{s['modality']:18s}] {s['source_report']}")
            return 0
        if args.command == "schema":
            print(json.dumps({"schema_version": 1, "status": "vocabulary_export_not_validation",
                              "study_stages": sorted(STAGES), "outcome_domains": sorted(DOMAINS),
                              "signal_roles": sorted(SIGNAL_ROLES), "observation_statuses": sorted(STATUSES),
                              "comparison_designs": sorted(DESIGNS),
                              "endpoint_hierarchies": sorted(HIERARCHIES)}, indent=2, allow_nan=False))
            return 0
        if args.command == "verify-receipts":
            paths = args.paths or sorted((_data_root() / "data").glob("*receipt*.json"))
            if not paths:
                raise ValueError("No receipt paths given and none found under data/")
            if args.json:
                summary = verification_summary(paths)
                print(json.dumps(summary, indent=2, sort_keys=True, allow_nan=False))
                return 0 if not summary["totals"]["failed"] else 1
            report = verify_receipts(paths)
            print(json.dumps(report, indent=2, allow_nan=False))
            return 0 if not report["failures"] else 1
        if args.command == "verify-datasets":
            paths = args.paths or sorted((_data_root() / "data" / "datasets").glob("*/receipt*.json"))
            if not paths:
                raise ValueError("No dataset receipt paths given and none found under data/datasets/")
            if args.json:
                summary = dataset_verification_summary(paths)
                print(json.dumps(summary, indent=2, sort_keys=True, allow_nan=False))
                return 0 if not summary["totals"]["failed"] else 1
            report = verify_dataset_receipts(paths)
            print(json.dumps(report, indent=2, allow_nan=False))
            return 0 if not report["failures"] else 1
        if args.command in ("fetch-dataset", "fetch-be-datahive"):
            out = Path(args.out)
            name = args.name if args.command == "fetch-dataset" else "be-datahive"
            fetchers = {"be-datahive": fetch_be_datahive}
            fetcher = fetchers.get(name)
            if fetcher is None:
                known = ", ".join(sorted(fetchers))
                raise ValueError(f"no dataset fetcher mapped for {name!r}; known fetchers: {known}")
            if args.force:
                _remove_stale(_paged_artifacts(out, name))
            receipt = fetcher(out, timeout=args.timeout, workers=args.workers)
            print(json.dumps(receipt, indent=2, allow_nan=False))
            return 0
        if args.command == "fetch-dataset-url":
            out = Path(args.out)
            if args.force:
                _remove_stale(_url_artifact_paths(out, args.name, args.source_url, args.filename,
                                                  args.license_url))
            receipt = fetch_url_dataset(args.name, args.source_url, out, filename=args.filename,
                                        timeout=args.timeout, headers=args.header,
                                        expected_sha256=args.expected_sha256, now=args.now,
                                        license_url=args.license_url)
            print(json.dumps(receipt, indent=2, allow_nan=False))
            return 0
        if args.command == "benchmark-behive":
            from baseevidence.behive_benchmark import default_paths
            default_rows, default_receipt, default_out = default_paths()
            rows = Path(args.rows) if args.rows is not None else default_rows
            out_dir = Path(args.out_dir) if args.out_dir is not None else default_out
            verify_required = True
            if args.receipt is not None:
                receipt = Path(args.receipt)
                if not receipt.is_file():
                    if not args.allow_unverified:
                        raise ValueError(f"--receipt does not exist: {receipt}; pass --allow-unverified to run without it")
                    receipt = None
                    verify_required = False
            else:
                receipt = rows.parent / "receipt-be-datahive.json"
                if not receipt.is_file():
                    receipt = None
                    verify_required = False
            if receipt is None:
                print(f"warning: no verified receipt for {rows}; benchmark inputs are unpinned", file=sys.stderr)
            report = run_behive_benchmark(rows, out_dir, receipt_path=receipt, verify_required=verify_required)
            print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False))
            return 0
        if args.command == "benchmark-offtarget":
            defaults = offtarget_benchmark_default_paths(_data_root())
            tsai_raw = Path(args.tsai_raw) if args.tsai_raw is not None else defaults["tsai_raw"]
            tsai_rcpt = Path(args.tsai_receipt) if args.tsai_receipt is not None else (
                tsai_raw.parent.parent / "receipt-guideseq-tsai2015.json"
                if args.tsai_raw is not None
                else defaults["tsai_receipt"]
            )
            kl_raw = Path(args.kleinstiver_raw) if args.kleinstiver_raw is not None else defaults["kleinstiver_raw"]
            kl_rcpt = Path(args.kleinstiver_receipt) if args.kleinstiver_receipt is not None else (
                kl_raw.parent.parent / "receipt-guideseq-kleinstiver2015.json"
                if args.kleinstiver_raw is not None
                else defaults["kleinstiver_receipt"]
            )
            out_dir = Path(args.out_dir) if args.out_dir is not None else defaults["out_dir"]
            report = run_offtarget_benchmark(
                tsai_raw=tsai_raw,
                tsai_receipt=tsai_rcpt,
                kleinstiver_raw=kl_raw,
                kleinstiver_receipt=kl_rcpt,
                allow_unverified=args.allow_unverified,
                repo_root=_data_root(),
            )
            write_offtarget_benchmark_outputs(report, out_dir)
            print(json.dumps(report, indent=2, sort_keys=True, allow_nan=False))
            return 0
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
    except (ValueError, OSError, http.client.HTTPException) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
