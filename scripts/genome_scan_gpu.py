#!/usr/bin/env python3
"""Optional 2-bit bit-parallel GPU (PyTorch CUDA / A100) + pure-stdlib CPU off-target scanner.

Keeps `src/baseevidence/` pure Python standard library while offering a high-throughput
2-bit bit-parallel scanner (`lo`, `hi`, `ambig` bitplanes) for Colab A100 / CUDA GPUs
and a bit-identical pure-stdlib CPU fallback (`int.bit_count()`) for offline parity testing.

Every surviving candidate site is scored through `baseevidence.offtarget_scanner.score_site`
so emitted hit records, MIT/CFD scores, risk tiers, and summaries are field-for-field
identical to `scan_offtargets` and `scan_indexed_reference`.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC = REPO_ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from baseevidence.offtarget_index import IndexFormatError, _iter_fasta_lines, _reverse_complement_iupac  # noqa: E402
from baseevidence.offtarget_scanner import (  # noqa: E402
    SCORE_MODELS,
    _hit_sort_key,
    _is_wt_spcas9_cfd_pam,
    _summarize,
    _validate_scan_inputs,
    score_site,
)
from baseevidence.site_analysis import IUPAC_MAP  # noqa: E402

SCHEMA_ID = "baseevidence-offtarget-scan-bitparallel/1"

# 2-bit base encoding: A=00, C=01, G=10, T=11; any non-ACGT IUPAC code sets ambig=1.
_LO_CHAR = {"A": 0, "C": 1, "G": 0, "T": 1}
_HI_CHAR = {"A": 0, "C": 0, "G": 1, "T": 1}


def _encode_guide_bits(spacer: str) -> tuple[int, int]:
    """Pack a pure-ACGT guide protospacer into (lo_bits, hi_bits) with MSB at index 0."""
    lo = 0
    hi = 0
    for ch in spacer:
        lo = (lo << 1) | _LO_CHAR[ch]
        hi = (hi << 1) | _HI_CHAR[ch]
    return lo, hi


def _pam_allowed_sets(pam: str) -> tuple[frozenset[str], ...]:
    return tuple(frozenset(IUPAC_MAP[code]) for code in pam)


def _scan_strand_cpu_bitparallel(
    scan_seq: str,
    *,
    record_name: str,
    strand: str,
    ref_len: int,
    guides: list[str],
    guide_bits: list[tuple[int, int]],
    pam_clean: str,
    pam_sets: tuple[frozenset[str], ...],
    max_mismatches: int,
    seed_start_1based: int,
    score_model: str,
    hits_by_guide: list[list[dict[str, Any]]],
) -> int:
    """Pure-stdlib 2-bit rolling-bitmask scan over one oriented strand."""
    p_len = len(guides[0])
    pam_len = len(pam_clean)
    seq_len = len(scan_seq)
    if seq_len < p_len + pam_len:
        return 0
    mask = (1 << p_len) - 1
    lo_map = _LO_CHAR
    hi_map = _HI_CHAR

    # Pre-seed rolling 2-bit planes over the first p_len bases (indices 0..p_len-1)
    lo = 0
    hi = 0
    ambig = 0
    for idx in range(p_len):
        ch = scan_seq[idx]
        if ch in lo_map:
            lo = (lo << 1) | lo_map[ch]
            hi = (hi << 1) | hi_map[ch]
            ambig <<= 1
        else:
            lo <<= 1
            hi <<= 1
            ambig = (ambig << 1) | 1

    pam_sites = 0
    max_p_start = seq_len - p_len - pam_len
    is_plus = strand == "+"

    for p_start in range(max_p_start + 1):
        p_end = p_start + p_len
        if p_start > 0:
            ch = scan_seq[p_end - 1]
            if ch in lo_map:
                lo = ((lo << 1) | lo_map[ch]) & mask
                hi = ((hi << 1) | hi_map[ch]) & mask
                ambig = (ambig << 1) & mask
            else:
                lo = (lo << 1) & mask
                hi = (hi << 1) & mask
                ambig = ((ambig << 1) | 1) & mask

        # Fast PAM check before checking any guide
        pam_ok = True
        for offset, allowed in enumerate(pam_sets):
            if scan_seq[p_end + offset] not in allowed:
                pam_ok = False
                break
        if not pam_ok:
            continue

        pam_sites += 1
        pam_seq: str | None = None
        site_seq: str | None = None
        fwd_span: list[int] | None = None
        pam_span: list[int] | None = None

        for g_idx, (g_lo, g_hi) in enumerate(guide_bits):
            diff = ((lo ^ g_lo) | (hi ^ g_hi)) | ambig
            if diff.bit_count() <= max_mismatches:
                if site_seq is None:
                    site_seq = scan_seq[p_start:p_end]
                    pam_seq = scan_seq[p_end : p_end + pam_len]
                    if is_plus:
                        fwd_span = [p_start + 1, p_end]
                        pam_span = [p_end + 1, p_end + pam_len]
                    else:
                        fwd_span = [ref_len - p_end + 1, ref_len - p_start]
                        pam_span = [ref_len - (p_end + pam_len) + 1, ref_len - p_end]
                assert pam_seq is not None and fwd_span is not None and pam_span is not None
                hit = score_site(
                    guides[g_idx],
                    site_seq,
                    pam_sequence=pam_seq,
                    reference=record_name,
                    strand=strand,
                    forward_span=fwd_span,
                    pam_forward_span=pam_span,
                    seed_start_1based=seed_start_1based,
                    max_mismatches=max_mismatches,
                    score_model=score_model,
                    pam_pattern=pam_clean,
                )
                if hit is not None:
                    hits_by_guide[g_idx].append(hit)
    return pam_sites


def _scan_strand_torch(
    scan_seq: str,
    *,
    record_name: str,
    strand: str,
    ref_len: int,
    guides: list[str],
    pam_clean: str,
    max_mismatches: int,
    seed_start_1based: int,
    score_model: str,
    hits_by_guide: list[list[dict[str, Any]]],
    device: str,
    chunk_bp: int = 8_000_000,
) -> int:
    """Vectorized PyTorch CUDA/CPU bit-parallel scan over one oriented strand."""
    import torch  # type: ignore[import-not-found]

    p_len = len(guides[0])
    pam_len = len(pam_clean)
    seq_len = len(scan_seq)
    if seq_len < p_len + pam_len:
        return 0

    # Lookup table mapping ASCII byte -> 4-bit base mask (A=1, C=2, G=4, T=8, non-ACGT=0)
    base_lut = torch.zeros(256, dtype=torch.uint8, device=device)
    base_lut[ord("A")] = 1
    base_lut[ord("C")] = 2
    base_lut[ord("G")] = 4
    base_lut[ord("T")] = 8

    pam_masks = []
    for code in pam_clean:
        m = 0
        for b, bit in (("A", 1), ("C", 2), ("G", 4), ("T", 8)):
            if b in IUPAC_MAP[code]:
                m |= bit
        pam_masks.append(m)

    # Guide matrix: shape (G, p_len) with A=1, C=2, G=4, T=8
    guide_tensor = torch.tensor(
        [[1 if c == "A" else 2 if c == "C" else 4 if c == "G" else 8 for c in g] for g in guides],
        dtype=torch.uint8,
        device=device,
    )
    offsets = torch.arange(p_len, dtype=torch.int64, device=device)
    is_plus = strand == "+"
    total_pam_sites = 0
    window = p_len + pam_len
    raw_bytes = scan_seq.encode("ascii")

    step = max(chunk_bp, window * 2)
    pos = 0
    while pos <= seq_len - window:
        end = min(seq_len, pos + step + window - 1)
        sub = torch.frombuffer(bytearray(raw_bytes[pos:end]), dtype=torch.uint8).to(device=device)
        encoded = base_lut[sub.long()]
        n_positions = (end - pos) - window + 1
        if n_positions <= 0:
            break
        pam_ok = torch.ones(n_positions, dtype=torch.bool, device=device)
        for k, pmask in enumerate(pam_masks):
            pam_ok &= (encoded[p_len + k : p_len + k + n_positions] & pmask) != 0
        pam_idx = torch.nonzero(pam_ok, as_tuple=False).squeeze(1)
        count = int(pam_idx.numel())
        total_pam_sites += count
        if count > 0:
            # Sub-batch PAM sites so (batch_n, G, p_len) stays strictly bounded in VRAM
            # even on relaxed PAMs (NGN/NRN) with large multi-guide panels.
            max_pam_batch = max(1, 2_000_000 // max(1, len(guides) * p_len))
            pam_idx_cpu = pam_idx.cpu().tolist()
            for b_start in range(0, count, max_pam_batch):
                b_end = min(count, b_start + max_pam_batch)
                batch_idx = pam_idx[b_start:b_end]
                site_idx = batch_idx.unsqueeze(1) + offsets.unsqueeze(0)
                sites = encoded[site_idx]  # (B, p_len)
                # Mismatch when (site & guide) == 0 (handles both substitutions and N/ambiguous=0!)
                mm = ((sites.unsqueeze(1) & guide_tensor.unsqueeze(0)) == 0).sum(dim=2)  # (B, G)
                matches = torch.nonzero(mm <= max_mismatches, as_tuple=False).cpu().tolist()
                for row_i, g_idx in matches:
                    p_start = pos + pam_idx_cpu[b_start + row_i]
                    p_end = p_start + p_len
                    site_seq = scan_seq[p_start:p_end]
                    pam_seq = scan_seq[p_end : p_end + pam_len]
                    if is_plus:
                        fwd_span = [p_start + 1, p_end]
                        pam_span = [p_end + 1, p_end + pam_len]
                    else:
                        fwd_span = [ref_len - p_end + 1, ref_len - p_start]
                        pam_span = [ref_len - (p_end + pam_len) + 1, ref_len - p_end]
                    hit = score_site(
                        guides[g_idx],
                        site_seq,
                        pam_sequence=pam_seq,
                        reference=record_name,
                        strand=strand,
                        forward_span=fwd_span,
                        pam_forward_span=pam_span,
                        seed_start_1based=seed_start_1based,
                        max_mismatches=max_mismatches,
                        score_model=score_model,
                        pam_pattern=pam_clean,
                    )
                    if hit is not None:
                        hits_by_guide[g_idx].append(hit)
        pos += step
    return total_pam_sites


def _choose_backend(requested: str) -> tuple[str, str]:
    if requested == "cpu":
        return "cpu", "cpu"
    try:
        import torch  # type: ignore[import-not-found]
    except ImportError:
        if requested == "torch":
            raise RuntimeError("PyTorch is not installed; install torch or pass --backend cpu/auto") from None
        return "cpu", "cpu"
    if torch.cuda.is_available():
        return "torch", "cuda"
    if requested == "torch":
        return "torch", "cpu"
    return "cpu", "cpu"


def scan_fasta_bitparallel(
    fasta_path: str | Path,
    protospacers: list[str],
    *,
    pam: str = "NGG",
    max_mismatches: int = 4,
    seed_length: int = 8,
    score_model: str = "both",
    backend: str = "auto",
) -> dict[str, Any]:
    """Scan a plain or gzipped FASTA for one or more equal-length guides with exact parity."""
    if not protospacers:
        raise ValueError("protospacers cannot be empty")
    guides: list[str] = []
    pam_clean = ""
    for raw in protospacers:
        spacer, pam_clean = _validate_scan_inputs(raw, pam, max_mismatches, seed_length, score_model)
        guides.append(spacer)
    if len({len(g) for g in guides}) != 1:
        raise ValueError("All guides in a bit-parallel batch must have the same length")

    resolved_backend, device = _choose_backend(backend)
    p_len = len(guides[0])
    seed_start_1based = p_len - seed_length + 1
    guide_bits = [_encode_guide_bits(g) for g in guides]
    pam_sets = _pam_allowed_sets(pam_clean)

    # Stream FASTA record-by-record so memory stays bounded to one chromosome at a time
    hits_by_guide: list[list[dict[str, Any]]] = [[] for _ in guides]
    references_scanned: dict[str, int] = {}
    total_pam_sites = 0
    t0 = time.perf_counter()

    current_name: str | None = None
    chunks: list[str] = []

    def process_record(name: str, seq: str) -> None:
        nonlocal total_pam_sites
        if not seq:
            raise IndexFormatError(f"FASTA record contains no sequence: {name}")
        ref_len = len(seq)
        references_scanned[name] = ref_len
        rc_seq = _reverse_complement_iupac(seq)
        for strand, scan_seq in (("+", seq), ("-", rc_seq)):
            if resolved_backend == "torch":
                total_pam_sites += _scan_strand_torch(
                    scan_seq,
                    record_name=name,
                    strand=strand,
                    ref_len=ref_len,
                    guides=guides,
                    pam_clean=pam_clean,
                    max_mismatches=max_mismatches,
                    seed_start_1based=seed_start_1based,
                    score_model=score_model,
                    hits_by_guide=hits_by_guide,
                    device=device,
                )
            else:
                total_pam_sites += _scan_strand_cpu_bitparallel(
                    scan_seq,
                    record_name=name,
                    strand=strand,
                    ref_len=ref_len,
                    guides=guides,
                    guide_bits=guide_bits,
                    pam_clean=pam_clean,
                    pam_sets=pam_sets,
                    max_mismatches=max_mismatches,
                    seed_start_1based=seed_start_1based,
                    score_model=score_model,
                    hits_by_guide=hits_by_guide,
                )

    for kind, value in _iter_fasta_lines(Path(fasta_path)):
        if kind == "header":
            if current_name is not None:
                process_record(current_name, "".join(chunks))
            current_name = value
            chunks = []
        else:
            chunks.append(value)
    if current_name is not None:
        process_record(current_name, "".join(chunks))

    wall = round(time.perf_counter() - t0, 4)
    results: list[dict[str, Any]] = []
    cfd_model = (
        ("spcas9_wt_ngg" if _is_wt_spcas9_cfd_pam(pam_clean) else "spcas9_wt_ngg_inapplicable")
        if score_model in ("cfd", "both")
        else None
    )
    for guide, hits in zip(guides, hits_by_guide):
        hits.sort(key=_hit_sort_key)
        entry: dict[str, Any] = {
            "protospacer": guide,
            "pam_pattern": pam_clean,
            "max_mismatches": max_mismatches,
            "seed_length": seed_length,
            "score_model": score_model,
            "hits": hits,
            "summary": _summarize(hits, score_model),
        }
        if cfd_model is not None:
            entry["cfd_pam_model"] = cfd_model
        results.append(entry)

    return {
        "schema_id": SCHEMA_ID,
        "in_silico_only": True,
        "backend": resolved_backend,
        "device": device,
        "fasta": str(fasta_path),
        "pam_pattern": pam_clean,
        "max_mismatches": max_mismatches,
        "seed_length": seed_length,
        "score_model": score_model,
        "references_scanned": dict(sorted(references_scanned.items())),
        "pam_sites_scanned": total_pam_sites,
        "wall_seconds": wall,
        "guide_count": len(guides),
        "results": results,
    }


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Optional 2-bit bit-parallel GPU/CPU CRISPR off-target scanner (field-identical to baseevidence.offtarget_scanner)."
    )
    parser.add_argument("--fasta", required=True, help="Plain or gzipped reference FASTA")
    parser.add_argument("--protospacer", nargs="+", required=True, help="One or more equal-length guide protospacers (18-25 nt)")
    parser.add_argument("--pam", default="NGG", help="IUPAC PAM pattern (default: NGG)")
    parser.add_argument("--max-mismatches", type=int, default=4, help="Maximum mismatches 0..6 (default: 4)")
    parser.add_argument("--seed-length", type=int, default=8, help="PAM-proximal seed length (default: 8)")
    parser.add_argument("--score-model", choices=SCORE_MODELS, default="both", help="Scoring model (default: both)")
    parser.add_argument("--backend", choices=("auto", "torch", "cpu"), default="auto", help="Execution backend (default: auto)")
    parser.add_argument("--out", default=None, help="Optional JSON output path")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    report = scan_fasta_bitparallel(
        args.fasta,
        args.protospacer,
        pam=args.pam,
        max_mismatches=args.max_mismatches,
        seed_length=args.seed_length,
        score_model=args.score_model,
        backend=args.backend,
    )
    encoded = json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n"
    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(encoded, encoding="utf-8")
    print(encoded, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
