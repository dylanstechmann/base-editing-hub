# Full-chromosome off-target scan: pinned GRCh38 chr21, receipted Colab run

Status: **in-silico candidate scan only, but now over a whole chromosome**. A GRCh38
chr21 FASTA was downloaded, pinned with a dataset receipt, and scanned end-to-end
(46,709,983 bp, both strands) with the repository's own seed-indexed scanner on a
receipted Google Colab T4 runtime. The result is six candidate sites — two exact and
four low-risk — and an independent local rerun from the same cache was hit-identical
(byte-identical apart from the previously-stored `seed_lookup_rows` counter).
It is still one chromosome of 24, not a whole-genome parity result, and has no wet-lab
or CHANGE-seq validation.

## Pinned source

| Field | Value |
| --- | --- |
| Source URL | `https://hgdownload.soe.ucsc.edu/goldenPath/hg38/chromosomes/chr21.fa.gz` |
| Receipt | `data/datasets/grch38_chr21/receipt-grch38_chr21.json` |
| Raw file | `data/datasets/grch38_chr21/raw/chr21.fa.gz` (12,709,705 bytes) |
| Raw / rows SHA-256 | `c979ca1e5065c2521a50773473e0d0cc018fd6f3e9bb3aa90493fe7b45d57d1b` |
| Retrieved (UTC) | 2026-12-08T18:20:39+00:00 |
| Receipt SHA-256 | `207d3dd2155f456bc3b9e73383117e458ee4190dc76337970d8ef1746b017a03` |
| Retrieval | one streamed HTTPS GET, server `Content-Length` echoed (12,709,705) and matched |
| Machine-readable source map | `results/genome-wide-scan/scan-source.json` (8 Mb fallback run) |

`PYTHONPATH=src python3 -B -m baseevidence.cli verify-datasets` reports both pinned dataset
receipts (`be_datahive` and `grch38_chr21`) as `verified`, with no failures. The generic
fetcher (`fetch-dataset-url`) retains one file verbatim and hashes the stream while writing;
`row_count` is one raw file and `rows_sha256` repeats `raw_sha256` over the same bytes.

## Guide

| Field | Value |
| --- | --- |
| Protospacer (5'->3') | `TGACTGAAGGGCATGTGTTC` (20 nt) |
| PAM | `AGG` (NGG) |
| Forward-strand span (1-based) | chr21:5,010,154-5,010,173 |
| PAM span (1-based) | chr21:5,010,174-5,010,176 |
| Strand | `+` |

How it was chosen: stream-decompress the pinned `chr21.fa.gz` and scan the forward strand
from 1-based position 2,000,001, taking the **first** 20-mer that is immediately followed by
an `NGG` PAM where N is A/C/G/T and the 20-mer itself is A/C/G/T with at least three distinct
bases. The first qualifying site is at 5,010,154; the intervening sequence is dominated by a
~5.01 Mb N gap, which is why the hit is not near the 2 Mb start. The same rule against the
same pinned bytes reproduces the same guide and coordinate.

## Method

- Build a SQLite seed index over PAM-adjacent sites only, both strands. The 20-nt spacer is
  split into seven fixed chunks (3,3,3,3,3,3,2); a query with at most 4 mismatches reads the
  first 5 chunks, so by pigeonhole at least one queried chunk is exact and no
  seed-recoverable hit is dropped.
- Score surviving candidates with both published substitution models: MIT position weights
  (Hsu et al., Nat Biotechnol 2013) and CFD (Doench et al., Nat Biotechnol 2016,
  Supplementary Table 19), PAM `NGG`, maximum 4 mismatches, 8-nt seed accounting.
- The full-chromosome index records normalized-source SHA-256
  `ada41316efeceba192072555146e1e7155f3d07f58a310a98be2018a6727dc40` and its own index
  digest `832ac25fe50cd7b22d9c2ec8738d8f67c43c90a8bd6a6a890dd53d790b11454a`;
  `data/cache/` is gitignored and rebuilt from the pinned raw file.
- Determinism cross-check: an independent rerun of the same guide against the same rebuilt
  cache on the local container was hit-identical and byte-identical except for the
  previously-stored `seed_lookup_rows` counter (now aligned); the stored report matches
  SHA-256 `d0675f7780652b0f80b2419378428061f41ddab5e21e647e4c025845b2c38ec7`. The later
  performance and robustness fixes leave the normalized-source and index digest algorithms
  unchanged, so the existing digests still match.

## Colab execution

The full index had previously exceeded the local 20-minute guard (killed at 1,200 s while
still building). It was completed instead from a checkpoint clone at HEAD `c826c8d` on a
consumer Colab runtime, and the hashed artifacts were retrieved before the session was
stopped.

| Field | Value |
| --- | --- |
| Runtime | Google Colab, Tesla T4, 2 vCPU, 12 GB RAM |
| Session | `behive-chr21-full` (`gpu-t4-s-usw1b3-7nvcav7tmlnc`) |
| Index build wall time | 326.92 s |
| Scan wall time | 7.29 s |
| Compute units | ~0.14 CU (2508.24 → 2508.10), session stopped |
| HEAD | `c826c8d7155bd2a52e1979d064e08b69449f7413` |
| Runtime record | `results/genome-wide-scan/colab-runtime.json` (SHA-256 `9adda37d...`) |
| Build / scan logs | `results/genome-wide-scan/colab-build.log`, `colab-scan.log` |
| Dispatch receipt | `data/colab_dispatch_receipts.jsonl` |

The T4 did no GPU work for this run: indexing is CPU- and I/O-bound Python. Colab was used
for its extra background time, CPU and RAM, not acceleration.

## Result

Report: `results/genome-wide-scan/report-full-chr21.json` (schema
`baseevidence-offtarget-scan-indexed/1`), SHA-256
`d0675f7780652b0f80b2419378428061f41ddab5e21e647e4c025845b2c38ec7`.

| Metric | Value |
| --- | --- |
| Reference bases indexed | 46,709,983 (whole chr21) |
| Indexed PAM-adjacent sites (both strands) | 4,106,080 |
| Candidate sites examined after seed lookups | 372,544 (0.3988% of both-strand positions) |
| Exact hits | 2 (both MIT 1.0, CFD 1.0) |
| Off-target hits at 4 mismatches | 4, all `low_risk_seed_disrupted` |
| Hits by mismatch count | 0 mm: 2; 1-3 mm: 0; 4 mm: 4 |
| Local specificity score | 99.22 |
| CFD specificity score | 79.01 |

The two exact hits:

| Coordinate (1-based) | Strand | Mismatches | MIT | CFD | Note |
| --- | --- | --- | --- | --- | --- |
| chr21:5,010,154-5,010,176 | `+` | 0 | 1.0 | 1.0 | on-target, guide's own site |
| chr21:44,253,324-44,253,343 | `-` | 0 | 1.0 | 1.0 | exact duplicate; PAM at 44,253,321-44,253,323; missed by the 8 Mb slice |

The four low-risk candidates all carry 4 substitutions, with 1-3 of them in the seed and
MIT/CFD scores from 0.000245/0.005102 to 0.003573/0.148352 (chr21:9,607,514 `+`,
10,548,433 `-`, 30,169,900 `+`, 31,859,883 `+`). None is closer than four substitutions, so
the nearest plausible off-target is the exact duplicate rather than a near-miss.

## Earlier local fallback (first 8 Mb)

Before the Colab run, the documented fallback scanned only the first 8,000,000 bases of the
same pinned file (5,810,000 N and 2,190,000 A/C/G/T). Index build plus scan took 805 s under
`timeout 1200`. Report `results/genome-wide-scan/report.json` (SHA-256 `19773ed4...`):
249,166 indexed sites, 22,623 candidates, 1 exact on-target hit, 0 off-targets ≤4 mm,
local/CFD specificity 100.0. That slice ends at 8 Mb, so it could not contain the exact
duplicate at 44.25 Mb; its "0 off-target" line is superseded by the full-chromosome result.

## Limits

- **Not whole-genome parity.** One chromosome (chr21; one of the 24 nuclear chromosomes) is
  fully scanned. The other chromosomes and N-masked bases are not scanned, and the index is
  not a whole-genome Cas-OFFinder parity guarantee.
- **In-silico only.** Candidate ranking from primary sequence; no chromatin accessibility,
  nucleosome or 3D context, no bulges, indels, RNA off-targets, or Cas-independent DNA/RNA
  deamination.
- **No experimental validation.** No CHANGE-seq, GUIDE-seq, CIRCLE-seq, or wet-lab check; a
  six-candidate count says nothing by itself about editing outcomes.
- **Substitution-only candidate set.** Only PAM-adjacent sites enter the index; a site whose
  PAM is destroyed by the mismatch set is still a PAM site in the reference, but bulged or
  PAM-relaxed binding is outside the model.
- **The guide was selected by a simple determinism rule**, not by transcript context,
  expression, or editing-window suitability.
- **Consumer Colab is ephemeral and grants no machine type.** The T4, 2 vCPU and 12 GB were
  what the session happened to receive; a rerun may land elsewhere, and the runtime can be
  reclaimed. `data/cache/` is ignored by git; the index is byte-reproducible from the pinned
  raw digest but must be rebuilt.

## Reproduce

The scanner refuses an existing `--out`: delete or move the report before rerunning. Rebuild
the full-chr21 cache from the pinned gzip (about 6 minutes even on 2 vCPU Colab), then scan:

```bash
PYTHONPATH=src python3 -B -c "from baseevidence.offtarget_index import build_index; import json; m=build_index('data/datasets/grch38_chr21/raw/chr21.fa.gz','data/cache/chr21.full.ngg.sqlite',pam='NGG',spacer_length=20); print(json.dumps({k:m[k] for k in ('source_digest','index_digest','site_count','seed_count')}))"
PYTHONPATH=src python3 -B -m baseevidence.cli scan-offtargets \
  --protospacer TGACTGAAGGGCATGTGTTC \
  --genome-fasta data/datasets/grch38_chr21/raw/chr21.fa.gz \
  --index-cache data/cache/chr21.full.ngg.sqlite \
  --score-model both --max-mismatches 4 --verify-index \
  --out results/genome-wide-scan/report-full-chr21.json
```

`--verify-index` is optional: it re-hashes the stored index rows and reports `index_verified`
before scanning. Without it the source digest is still checked against the FASTA.

A receipt for the actual dispatch is appended at `data/colab_dispatch_receipts.jsonl`
(`backend: runtime`, requested GPU `T4`, `runtime_observed` set, result hashes recorded).

Recreate the receipt:

```bash
PYTHONPATH=src python3 -B -m baseevidence.cli fetch-dataset-url grch38_chr21 \
  https://hgdownload.soe.ucsc.edu/goldenPath/hg38/chromosomes/chr21.fa.gz \
  --out data/datasets/grch38_chr21 --filename chr21.fa.gz --force
```
