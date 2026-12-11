# Whole-genome off-target scan: all 24 nuclear chromosomes + chrM (prepared, receipted)

Status: **prepared and validated, not yet executed end-to-end here**. The committed
pipeline pins every UCSC hg38 primary chromosome, verifies each gzip against a
receipt and an expected-hash manifest before building anything, scans one
chromosome at a time with the repository's seed-indexed substitution scanner, and
folds the per-chromosome reports into one sorted aggregate. The scan itself is a
multi-hour Colab job; this document records exactly how to run it, what it bounds,
and what it does not claim.

## Scope

- Exactly the 24 nuclear chromosomes (`chr1`..`chr22`, `chrX`, `chrY`) plus
  `chrM` from the UCSC hg38 `goldenPath/hg38/chromosomes/` directory.
- Alternative haplotypes (`chr1_KI270706v1_random` and the rest of the `_alt` /
  `_random` set) and unplaced/unlocalized contigs are **excluded**.
- `--chromosomes` may restrict the run to a subset (for example
  `--chromosomes chrM`); the aggregate scope and `chromosomes_expected` follow
  the actual request.
- One guide (`TGACTGAAGGGCATGTGTTC`, the same chr21 guide as
  [`GENOME_WIDE_SCAN.md`](GENOME_WIDE_SCAN.md)), PAM `NGG`, at most four
  substitutions, MIT and CFD scored together.
- UCSC hard-masks assembly gaps with `N`. `N` is scored like any other mismatch,
  so an N-containing window can still enter the candidate set. Only a site with
  no all-ACGT 3-4 nt seed chunk is unindexed/seed-unrecoverable; the scanner
  counts those in `index.seedless_site_count`.

This is still an in-silico, substitution-only candidate set. It is not
Cas-OFFinder parity, not CHANGE-seq, and has no wet-lab validation.

## Pinned sources

Every file below is a single streamed HTTPS GET retained byte-for-byte under
`data/datasets/grch38_chromosomes/raw/`, with one append-only `url_file` receipt
per file. `data/datasets/grch38_chromosomes/hashes.json` maps each filename to
the receipt-bound SHA-256, and the driver re-hashes every file and re-validates
every receipt before the first index build. A mismatch, a missing file or a
missing receipt stops the run before any scan.

| Filename | Source URL | Raw SHA-256 prefix |
| --- | --- | --- |
| `chr1.fa.gz` | `https://hgdownload.soe.ucsc.edu/goldenPath/hg38/chromosomes/chr1.fa.gz` | `baf03990d81e` |
| `chr2.fa.gz` | `https://hgdownload.soe.ucsc.edu/goldenPath/hg38/chromosomes/chr2.fa.gz` | `748007e19831` |
| `chr3.fa.gz` | `https://hgdownload.soe.ucsc.edu/goldenPath/hg38/chromosomes/chr3.fa.gz` | `8085449fc0da` |
| `chr4.fa.gz` | `https://hgdownload.soe.ucsc.edu/goldenPath/hg38/chromosomes/chr4.fa.gz` | `0f50973dd3c9` |
| `chr5.fa.gz` | `https://hgdownload.soe.ucsc.edu/goldenPath/hg38/chromosomes/chr5.fa.gz` | `a29cb40486d4` |
| `chr6.fa.gz` | `https://hgdownload.soe.ucsc.edu/goldenPath/hg38/chromosomes/chr6.fa.gz` | `88b83042e9e0` |
| `chr7.fa.gz` | `https://hgdownload.soe.ucsc.edu/goldenPath/hg38/chromosomes/chr7.fa.gz` | `455aa4c3faee` |
| `chr8.fa.gz` | `https://hgdownload.soe.ucsc.edu/goldenPath/hg38/chromosomes/chr8.fa.gz` | `68d2be09d82c` |
| `chr9.fa.gz` | `https://hgdownload.soe.ucsc.edu/goldenPath/hg38/chromosomes/chr9.fa.gz` | `dc07c4ea0800` |
| `chr10.fa.gz` | `https://hgdownload.soe.ucsc.edu/goldenPath/hg38/chromosomes/chr10.fa.gz` | `4425ab3327d5` |
| `chr11.fa.gz` | `https://hgdownload.soe.ucsc.edu/goldenPath/hg38/chromosomes/chr11.fa.gz` | `2d8357fd5caa` |
| `chr12.fa.gz` | `https://hgdownload.soe.ucsc.edu/goldenPath/hg38/chromosomes/chr12.fa.gz` | `13a3a52fa31c` |
| `chr13.fa.gz` | `https://hgdownload.soe.ucsc.edu/goldenPath/hg38/chromosomes/chr13.fa.gz` | `73da1d4cc471` |
| `chr14.fa.gz` | `https://hgdownload.soe.ucsc.edu/goldenPath/hg38/chromosomes/chr14.fa.gz` | `7c41d84d3f9e` |
| `chr15.fa.gz` | `https://hgdownload.soe.ucsc.edu/goldenPath/hg38/chromosomes/chr15.fa.gz` | `0e0d988d6cbd` |
| `chr16.fa.gz` | `https://hgdownload.soe.ucsc.edu/goldenPath/hg38/chromosomes/chr16.fa.gz` | `588201116a65` |
| `chr17.fa.gz` | `https://hgdownload.soe.ucsc.edu/goldenPath/hg38/chromosomes/chr17.fa.gz` | `9acaede8d9b0` |
| `chr18.fa.gz` | `https://hgdownload.soe.ucsc.edu/goldenPath/hg38/chromosomes/chr18.fa.gz` | `fa2077f5ebee` |
| `chr19.fa.gz` | `https://hgdownload.soe.ucsc.edu/goldenPath/hg38/chromosomes/chr19.fa.gz` | `e56423c5fb8d` |
| `chr20.fa.gz` | `https://hgdownload.soe.ucsc.edu/goldenPath/hg38/chromosomes/chr20.fa.gz` | `271ca0ee4247` |
| `chr21.fa.gz` | `https://hgdownload.soe.ucsc.edu/goldenPath/hg38/chromosomes/chr21.fa.gz` | `c979ca1e5065` |
| `chr22.fa.gz` | `https://hgdownload.soe.ucsc.edu/goldenPath/hg38/chromosomes/chr22.fa.gz` | `05f9d97d6fbf` |
| `chrX.fa.gz` | `https://hgdownload.soe.ucsc.edu/goldenPath/hg38/chromosomes/chrX.fa.gz` | `1c7134f42896` |
| `chrY.fa.gz` | `https://hgdownload.soe.ucsc.edu/goldenPath/hg38/chromosomes/chrY.fa.gz` | `a51b0a5b35dc` |
| `chrM.fa.gz` | `https://hgdownload.soe.ucsc.edu/goldenPath/hg38/chromosomes/chrM.fa.gz` | `4f7735feca8d` |

Total pinned size is **948,008,082 bytes** (about 905 MiB gzip). The files are
ordinary Git blobs; no Git LFS is required, and the largest single file is
chr2 at about 79 MB, below GitHub's 100 MB per-file limit.

## Machine, runtime and disk bounds

- Expected runtime: **about 6-8 hours on a 2 vCPU, 12 GB Colab CPU runtime**.
  The chr21 benchmark built a 46.7 Mb index in about 327 s and scanned it in
  7 s; scaling across ~3.1 Gb puts indexing near six hours before scan time.
- **No GPU acceleration.** The generated Tesla T4 idles: indexing, hashing and
  scanning are pure-CPU Python and SQLite. A CPU-only runtime is sufficient.
- Disk is bounded to **one chromosome cache at a time**. The driver builds
  `cache-dir/<chr>.ngg.idx.sqlite`, scans it, then deletes it (with SQLite
  sidecars) in a `finally` block before moving on. The largest single cache is
  expected around 5-6 GB for chr1, on top of the ~948 MB pinned inputs and the
  JSON reports, so peak use stays well below the 20 GB free-space guard.
- `--keep-cache` keeps caches for inspection instead of deleting them; every
  run still rebuilds the selected chromosome's index, and kept caches accumulate
  on disk. Reports record `cache_retained` (true only with `--keep-cache`) but
  keep the built `cache_path` for provenance, even after the file is deleted.
- The driver refuses to start under a free-space threshold (`--min-free-gb`,
  default 20 GB), measured on both the out-dir and cache-dir filesystems with
  the smaller free value used. It holds an exclusive
  `.genome_scan_all.lock` in `--out-dir` for the run (removed in a `finally`);
  a concurrent run fails with a clear error. A pre-existing report or aggregate
  is refused unless `--resume` is given.

## Colab command sequence

Run from a checkout of the wave branch (or the merged commit) on a CPU runtime.
The scan writes only below `results/genome-wide-scan-all/` and `data/cache/`.

```bash
git clone --depth 1 --branch wave/genome-offtarget-2026-12-08 \
  https://github.com/dylanstechmann/base-editing-hub.git
cd base-editing-hub
df -h .                                   # confirm >= 20 GB free
mkdir -p results/genome-wide-scan-all
PYTHONPATH=src python3 -B scripts/genome_scan_all.py \
  --fasta-dir data/datasets/grch38_chromosomes/raw \
  --out-dir results/genome-wide-scan-all \
  --receipt data/datasets/grch38_chromosomes \
  --expected-hashes data/datasets/grch38_chromosomes/hashes.json \
  --cache-dir data/cache/genome-scan-all \
  2>&1 | tee results/genome-wide-scan-all/driver.log
```

`--receipt` accepts the receipt directory (or repeated individual receipt
paths). The default guide is the chr21 guide; pass `--protospacer` to change it.
Each scanned chromosome emits one `PROGRESS {json}` stdout line, flushed
immediately, one `per-chromosome.log` line recording wall time, hit counts and
status, and one `report-<chr>.json`. A failing chromosome emits only its
`PROGRESS`/log failure line and no report; it does not stop the rest. The
process finishes every remaining chromosome, writes the aggregate with the
failures listed, prints the failure count, and exits non-zero.

Copy the reports, log and aggregate off the runtime before stopping it:
consumer Colab is ephemeral (see Limits).

## Resume rule

- Without `--resume`, any existing per-chromosome report or aggregate makes the
  driver refuse to start.
- Every written report records `source_file_sha256` (the verified raw gzip
  hash), `source_url` from its receipt, and a `driver` block with `pam_pattern`,
  `max_mismatches`, `score_model`, `seed_length` and `index_verified`.
- With `--resume`, an existing **non-empty** report is skipped only if it parses,
  carries schema `baseevidence-offtarget-scan-indexed/1`, matches the requested
  `protospacer`, its `source_file_sha256` equals the currently verified raw hash
  and its `source_url` equals the receipt URL, its `driver` block matches the
  current parameters, and it is index-verified. Any mismatch fails that
  chromosome closed with a clear message and leaves the report untouched (delete
  the report and rescan to rebind it). Empty, corrupt, wrong-schema or
  wrong-guide reports fail the same way; nothing is silently reused.
- A skipped report still feeds the aggregate. Aggregates may be rewritten on a
  resumed run; reports are never overwritten while resuming.

## Aggregate

`aggregate.json` records the guide, a `scope` derived from the requested
chromosome list (whole-genome only for the full 25-chromosome set, otherwise a
`chromosome_subset_...` scope), the actual `chromosomes_expected`, the verified
source manifest hashes, per-chromosome report SHA-256 and counts, totals, and
every hit, sorted by mismatch count and then chromosome. `aggregate.md` is a
short human summary with the same scope, totals and top hits; `|` in failure
messages is Markdown-escaped. Reports and logs stay per chromosome so a partial
run is auditable.

## Limits

- **Substitution-only, in-silico.** PAM-adjacent sites only; no chromatin or
  accessibility context, no bulges or indels, no RNA off-targets, and no
  Cas-independent DNA/RNA deamination. A site whose PAM is destroyed by a
  mismatch is still indexed from the reference, but PAM-relaxed or bulged
  binding is outside the model.
- **One guide.** Changing the guide invalidates nothing on disk but requires a
  fresh run; caches are guide-independent for a fixed protospacer length, yet
  the current driver still deletes them per scan.
- **N-masked bases are scored, not skipped.** `N` compares as a mismatch against
  the guide, so an N-containing window can still qualify. A site with no
  all-ACGT 3-4 nt seed chunk cannot be recovered by a seed lookup and is counted
  in `index.seedless_site_count`; an N-containing protospacer only increases
  that count.
- **Consumer Colab is ephemeral** and guarantees no machine type. A preempted
  session loses the current chromosome's work; use `--resume` from the copied
  reports on the next runtime.
- **One cache at a time** keeps disk bounded but means a single-chromosome rerun
  rebuilds that index from the pinned gzip.
- **Not a whole-genome Cas-OFFinder parity or CHANGE-seq result**, and not a
  safety claim. Ranking comes from primary sequence alone.

## Recreate the receipts

For each listed URL and filename (loop over `1..22`, `X`, `Y`, `M`):

```bash
PYTHONPATH=src python3 -B -m baseevidence.cli fetch-dataset-url \
  grch38_chromosomes_chr{N} \
  https://hgdownload.soe.ucsc.edu/goldenPath/hg38/chromosomes/chr{N}.fa.gz \
  --out data/datasets/grch38_chromosomes --filename chr{N}.fa.gz
```

Then rebuild `hashes.json` from the receipt `raw_sha256` values (sorted keys) and
run `PYTHONPATH=src python3 -B -m baseevidence.cli verify-datasets`.
