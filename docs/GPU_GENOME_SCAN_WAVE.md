# Live GPU genome-wide off-target wave (Colab, 2026-12-29)

In-silico candidate enumeration only. Nothing here is a specificity claim, a safety claim, or a
substitute for CHANGE-seq / GUIDE-seq / chromatin-aware or wet-lab validation.

This wave executed [`scripts/genome_scan_gpu.py`](../scripts/genome_scan_gpu.py) (upgraded) through the
orchestrator [`scripts/gpu_genome_scan_wave.py`](../scripts/gpu_genome_scan_wave.py) on a live Colab GPU
runtime and recorded the outputs under [`results/genome-wide-scan/gpu-wave/`](../results/genome-wide-scan/gpu-wave/).
`src/baseevidence/` is unchanged and stays pure standard library; PyTorch/CUDA exists only under `scripts/`.

## What actually ran (deviations from the plan, stated plainly)

| Item | Planned | Observed |
| --- | --- | --- |
| Accelerator | A100 High-RAM (optional H100 probe) | **Tesla T4** (14.56 GB, 2 vCPU, 12.7 GB RAM). `A100` (high-RAM and standard), `H100` and `L4` assignment requests returned HTTP 503 repeatedly; `T4` allocated immediately. |
| Runtime | one session | One earlier T4 run (~7.7 CU) was lost when the local agent server restarted before any result was downloaded; it is **not** used as evidence. The reported run is the relaunched, detached session `beh-gpu-scan` (`gpu-t4-s-usw4a3-wx28sxykknbc`, 2026-12-29T17:05Z to 22:39Z). |
| Compute | 15-35 CU budget | Balance 2,197.23 → 2,180.98 CU (**16.25 CU** total, including the lost run and a short throughput benchmark). |
| Throughput fix | none planned | A first Stage B attempt ran 12 minutes without finishing `chr1` because relaxed PAMs (`NGN`/`NRN`/`NYN`) used batches of about 4,000 sites. Batch size was raised to 524,288 sites on CUDA (GEMM memory is `O(B*(4L+G))`) and the run restarted. |
| Stage A repeated | once | Stage A passed in both T4 runs (264 s in the reported one). |

Because the accelerator was a T4 with 2 vCPUs, **the timings below say nothing about A100/H100 speed**.
The A100 timing requested in `COLAB_COMPUTE_SUGGESTIONS.md` §3.1 is still **not measured**.

## Stage A: `hg38` exact parity (guide `TGACTGAAGGGCATGTGTTC`, `NGG`, ≤ 4 mm, no bulges)

- 25/25 pinned UCSC chromosome gzips matched [`hashes.json`](../data/datasets/grch38_chromosomes/hashes.json) before scanning.
- `3,088,286,401` bp and `303,669,021` `NGG` sites, identical to the committed
  [2026-12-12 CPU baseline](GENOME_WIDE_SCAN_ALL.md#observed-all-chromosome-run-a100).
- **290/290 hits identical field-for-field** to the committed `aggregate.json` (spans, strand, site, PAM,
  mismatch positions, MIT, CFD, window flags; per-chromosome counts match; 0 missing, 0 extra, 0 field mismatches).
- Risk tiers: all 290 match the current `score_site`. Sixteen hits carry `low_risk_distal_mismatches` where
  the committed v0.9.4 aggregate says `low_risk_seed_disrupted`; this is the known Wave A tier refinement,
  not a scanner difference. Whole-genome MIT 65.50 and CFD 5.22 are unchanged.
- Wall time `264.3 s` (includes gzip decoding) versus `4,544 s` for the CPU run on a 12-vCPU A100 host
  (`17.19×` wall). That comparison is across different hardware and is indicative only.

## Stage B/C/D: expanded PAMs and 1 bp bulges

Scope: every `(locus, PAM family)` pair for the 24 human loci on `hg38` and `T2T-CHM13v2.0` (`hs1`), and the
2 rice loci on `IRGSP-1.0`; PAM families `NGG`, `NGN`, `NRN`, `NYN` (20 nt, 3' PAM), `NNGRRT` (21 nt, 3' PAM)
and `TTTV` (20 nt, 5' PAM, Cas12a); ≤ 4 mismatches, plus one internal 1 bp DNA or RNA bulge.

| Assembly | Source | Primary bases scanned | Wall (s) | Notes |
| --- | --- | ---: | ---: | --- |
| `hg38` | UCSC, SHA-256 pinned | 3,088,286,401 | 8,336 | 25 primary chromosomes |
| `T2T-CHM13v2.0` | UCSC `hs1.fa.gz`, 974,842,401 B, SHA-256 `402413dd…e279` | 3,117,292,070 | 10,372 | 25 chromosomes, 0 excluded |
| `IRGSP-1.0` | Ensembl Plants `current`, 114,731,629 B, SHA-256 `abe7b2ec…58b2` | 373,870,564 | 432 | 14 primary (1-12, Mt, Pt); **49 non-primary scaffolds excluded** |

- The T2T and rice SHA-256 values are recorded observations from this run, not pre-pinned dataset receipts.
  The Ensembl `current` URL is a moving alias; the hash is what identifies the file scanned.
- Rice on-target sanity check: both rice locus windows (`osals-p171-cbe` chr2:18,236,570-18,236,690 and
  `ossd1-exon1-splice` chr1:38,382,964-38,383,084) match `IRGSP-1.0` exactly on the forward strand.
- Guide selection per `(locus, PAM)`: the target-covering guide nearest the canonical editing-window centre,
  else the nearest PAM in the locus window (`covers_target_position: false` with the distance recorded).
  Seven human pairs and one rice pair have no PAM in the window and are listed as `no_pam_in_locus_window`
  rather than dropped: 144 human entries = 137 scanned + 7 absent (both assemblies); 12 rice entries = 11 + 1.
  Totals: `NGG`/`NGN`/`NRN`/`NYN` 26/26, `NNGRRT` 25/26, `TTTV` 19/26 loci.
- "Ref Diff" marks loci whose curated starting base differs from the wild-type reference base (pathogenic-allele
  starting sequences), so a target-covering guide there is not expected to match the wild-type genome exactly.

### Scoring and interpretation caveats

- 3' PAM ungapped hits reuse `baseevidence.offtarget_scanner.score_site`. Hsu MIT and Doench CFD are SpCas9
  3' PAM models; for `NGN`/`NRN`/`NYN`/`NNGRRT` they are applied with the existing `pam_weight = 1.0` rule
  (`cfd_pam_model: spcas9_wt_ngg_inapplicable`) and should be read as heuristic ordering, not calibrated risk.
- `TTTV` (Cas12a) and **all bulge hits report `mit_score` and `cfd_score` as `null`** with an explicit
  applicability marker. Cas12a seed mismatches are counted from the 5' PAM-proximal end.
- A bulge hit is emitted only when the ungapped alignment does not qualify or the bulge strictly lowers the
  mismatch count, using the best single bulge position per PAM site. Bulges are PAM-anchored and internal
  (positions 1..L-1 DNA, 1..L-2 RNA); terminal and multi-base bulges are out of scope.
- Hit lists are bounded (`--max-stored-hits 100`): `top_hits` keeps priority hits plus the best-ranked remainder,
  while every summary counter (hits by mismatch and bulge class, risk tiers, window A/C counts, MIT/CFD whole-genome
  specificity) is exact over all hits. The 26 MB per-assembly JSONs are therefore inside
  `gpu-wave-results.tgz` rather than committed loose.
- `T2T-CHM13v2.0` comes from a different individual than `hg38`. Differences in exact on-target matches (for
  example `herc2-rs12913832` and `srd5a2-exon1-splice` go from 1 to 0 exact genome hits) may reflect reference
  alleles; this was not investigated here.
- Counts are candidate sites for prioritisation; large counts at relaxed PAMs mostly reflect how permissive the
  PAM and 4-mismatch/bulge model is, not measured cleavage.

## Headline numbers

- Benchmark guide on `T2T-CHM13v2.0`: 287 hits (vs 290 on `hg38`), 1 exact (vs 2), MIT 65.84 (vs 65.50),
  CFD 5.28 (vs 5.22), `323,392,107` `NGG` sites. Per-chromosome shifts are in
  [`hg38-vs-t2t-delta.md`](../results/genome-wide-scan/gpu-wave/hg38-vs-t2t-delta.md).
- `hg38` panel: 4,837,248 total hits across 137 scanned entries; `T2T-CHM13v2.0`: 5,007,307.
- Per-locus tables: [`hg38`](../results/genome-wide-scan/gpu-wave/hg38-human24-expanded.md),
  [`T2T-CHM13v2.0`](../results/genome-wide-scan/gpu-wave/t2t-chm13v2-human24-expanded.md),
  [`IRGSP-1.0`](../results/genome-wide-scan/gpu-wave/irgsp1-rice2-expanded.md).

## Verification

- Local offline spot-check over the retrieved results re-scores sampled hits with independent pure-stdlib code:
  `5,548` 3'-PAM ungapped, `797` 5'-PAM, and `780` bulge hits, **0 mismatches**, plus Stage A parity re-run locally.
  Reproduce: extract `gpu-wave-results.tgz` to a scratch directory and run
  `PYTHONPATH=src python3 scripts/gpu_genome_scan_wave.py spot-check --results-dir <dir>`.
- Offline tests (`tests/test_genome_scan_gpu.py`) compare the CPU path and a pure-stdlib tensor shim of the
  CUDA path against an exhaustive brute-force bulge oracle, including strand, `N` bases, chunk boundaries and
  18/20/21 nt spacers. A live in-VM self-test also confirmed `CPU == CUDA` on a synthetic 30 kb input before the wave.
- The dispatch receipt is the last line of [`data/colab_dispatch_receipts.jsonl`](../data/colab_dispatch_receipts.jsonl)
  (status `observed`). Result hashes there pin bytes as retrieved; they do not prove which kernel produced them.
  Earlier receipt lines are unchanged.

## Reproduce

```bash
# on a GPU runtime with the repo bundle at /content/beh-gpu-code
python3 -u scripts/gpu_genome_scan_wave.py full-wave --backend torch --max-stored-hits 100 --chunk-bp 8000000
```

See [`notebooks/gpu_genome_scan.ipynb`](../notebooks/gpu_genome_scan.ipynb); the run is launched detached and
polled through `/content/run.log`. Stop the Colab session as soon as the results are downloaded.
