# Genome-wide off-target scan: pinned GRCh38 chr21, receipted

Status: **in-silico candidate scan only**. This page records one real received-source run:
a GRCh38 chr21 FASTA was downloaded, pinned with a dataset receipt, and scanned end-to-end
with the repository's own seed-indexed scanner. It is not a whole-genome parity result and
has no wet-lab or CHANGE-seq validation.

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
| Machine-readable source map | `results/genome-wide-scan/scan-source.json` |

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
- The index records a normalized-source SHA-256 (`dbc10aad...`) and its own index digest
  (`b490d69f...`); `data/cache/` is gitignored and rebuilt from the pinned raw file.
- Cross-check: an independent brute-force local scan of the same slice with N bases removed
  (2,190,000 bp, coordinates shifted by the removed 5,010,000 Ns) reproduced exactly one hit
  at offset 154, matching chr21:5,010,154.

## Execution and result

The full 46,709,983 bp chr21 index exceeded the 20-minute guard (killed at 1,200 s while
still building; no partial cache is kept). The run therefore used the documented real-sequence
fallback: `results/genome-wide-scan/chr21.first8Mb.fa`, the first 8,000,000 bases of the same
pinned GRCh38 chr21 (5,810,000 N bases and 2,190,000 A/C/G/T bases). Index build plus scan
took 805 s wall time under `timeout 1200`.

Report: `results/genome-wide-scan/report.json` (schema
`baseevidence-offtarget-scan-indexed/1`), SHA-256 `19773ed45405681443b93f6dcd0f41eca1d97c54e721a51af98a90c5040ec705`.

| Metric | Value |
| --- | --- |
| Reference bases indexed | 8,000,000 (2,190,000 A/C/G/T) |
| Indexed PAM-adjacent sites (both strands) | 249,166 |
| Candidate sites examined after seed lookups | 22,623 (0.1414% of both-strand positions) |
| Exact on-target hit | 1 (MIT 1.0, CFD 1.0) |
| Off-target hits within 4 mismatches | 0 |
| Hits by mismatch count | 0 mm: 1; 1-4 mm: 0 |
| Risk tiers | `exact_match`: 1 |

Top hit: `TGACTGAAGGGCATGTGTTC` + `AGG`, strand `+`, chr21:5,010,154-5,010,176, 0
mismatches, MIT 1.0, CFD 1.0. No off-target site in the slice is within four substitutions,
so no mismatch alignment is printed.

## Limits

- **Not whole-genome parity.** One chromosome is pinned, and the scored run covers only its
  first 8 Mb (2.19 Mb non-N). Other chromosomes, the rest of chr21, and N-masked bases are
  not scanned. The full-chr21 index was attempted but not completed inside the guard.
- **In-silico only.** Candidate ranking from primary sequence; no chromatin accessibility,
  nucleosome or 3D context, no bulges, indels,RNA off-targets, or Cas-independent DNA/RNA
  deamination.
- **No experimental validation.** No CHANGE-seq, GUIDE-seq, CIRCLE-seq, or wet-lab check; a
  zero-off-target count in 2.19 Mb says nothing by itself about editing outcomes.
- **Substitution-only candidate set.** Only PAM-adjacent sites enter the index; a site whose
  PAM is destroyed by the mismatch set is still a PAM site in the reference, but bulged or
  PAM-relaxed binding is outside the model.
- **The guide was selected by a simple determinism rule**, not by transcript context,
  expression, or editing-window suitability.
- `data/cache/` is ignored by git; the index is byte-reproducible from the pinned raw digest
  but must be rebuilt locally.

## Reproduce

Both scan commands write an append-only report; delete an existing
`results/genome-wide-scan/report.json` before rerunning. Full chr21 (same guide, real chromosome; expect >20 min on a laptop-class CPU):

```bash
PYTHONPATH=src python3 -B -m baseevidence.cli scan-offtargets \
  --protospacer TGACTGAAGGGCATGTGTTC \
  --genome-fasta data/datasets/grch38_chr21/raw/chr21.fa.gz \
  --index-cache data/cache/grch38_chr21.ngg.sqlite \
  --score-model both --max-mismatches 4 \
  --out results/genome-wide-scan/report.json
```

The scored 8 Mb slice actually used here (rebuild the slice deterministically from the pinned
gzip first 8,000,000 bases, then scan):

```bash
python3 - <<'PY'
import gzip
want, have, parts = 8_000_000, 0, []
with gzip.open("data/datasets/grch38_chr21/raw/chr21.fa.gz", "rt", encoding="ascii") as src:
    src.readline()
    for line in src:
        part = line.strip()
        if part:
            parts.append(part[: want - have])
            have += len(part)
            if have >= want:
                break
seq = "".join(parts)
assert len(seq) == want
with open("results/genome-wide-scan/chr21.first8Mb.fa", "w", encoding="ascii") as out:
    out.write(">chr21_first8Mb_GRCh38 first 8000000 bases of >chr21\n")
    for i in range(0, len(seq), 80):
        out.write(seq[i:i + 80] + "\n")
PY
PYTHONPATH=src python3 -B -m baseevidence.cli scan-offtargets \
  --protospacer TGACTGAAGGGCATGTGTTC \
  --genome-fasta results/genome-wide-scan/chr21.first8Mb.fa \
  --index-cache data/cache/chr21.first8Mb.ngg.sqlite \
  --score-model both --max-mismatches 4 \
  --out results/genome-wide-scan/report.json
```

Recreate the receipt:

```bash
PYTHONPATH=src python3 -B -m baseevidence.cli fetch-dataset-url grch38_chr21 \
  https://hgdownload.soe.ucsc.edu/goldenPath/hg38/chromosomes/chr21.fa.gz \
  --out data/datasets/grch38_chr21 --filename chr21.fa.gz
```
