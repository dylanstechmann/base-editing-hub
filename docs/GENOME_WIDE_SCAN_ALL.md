# Whole-genome off-target scan: all 24 nuclear chromosomes + chrM (prepared, receipted)

Status: **prepared and validated, not yet executed end-to-end here**. The committed
pipeline pins every UCSC hg38 primary chromosome, verifies each gzip against a
receipt and an expected-hash manifest before building anything, scans one
chromosome per worker (default one worker, in-process) with the repository's
seed-indexed substitution scanner, and folds the per-chromosome reports into one
deterministic aggregate whose hit array and report rows are canonically
ordered. The scan itself is a multi-hour Colab job; this document records
exactly how to run it, what it bounds, and what it does not claim.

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

- Expected runtime: **about 6-8 hours on a 2 vCPU, 12 GB Colab CPU runtime**
  with the default `--jobs 1`. This is arithmetic, not measured end-to-end: the
  chr21 benchmark built a 46.7 Mb index in about 327 s and scanned it in 7 s;
  scaling across ~3.1 Gb puts indexing near six hours before scan time.
- **A100 runtime is used for host CPU and RAM, not CUDA.** The scanner is
  pure-Python plus SQLite on the host: no GPU kernels, no CuPy, no CUDA build.
  The Colab A100 runtime spec documents roughly 12 vCPU and 85 GB RAM, which
  `--jobs 8` targets; the A100 itself idles exactly as a T4 does.
- `--jobs N` (1..32, default 1) runs one chromosome per worker process, so the
  CPU-bound scan actually leaves the GIL. `--jobs 1` stays sequential
  in-process; only `N > 1` starts a process pool. The pool uses an explicit
  Linux `fork` multiprocessing context. Largest chromosomes are queued first,
  and at most `N` scans are in flight. Workers own exactly one chromosome:
  build index, scan, atomically write `report-<chr>.json`, remove the cache
  unless `--keep-cache`. The parent alone verifies hashes, writes
  progress/log/aggregate, and re-hashes the exact report bytes it parses before
  trusting them. The test-only `GENOME_INDEX_TEST_DELAY` environment variable
  sleeps for the given seconds right after the unique build temp file exists
  (inside `build_index`, after `mkstemp`), so concurrency tests can prove two
  builders never share a temp; it has no effect on normal runs.
- The 32-worker cap is disk- and memory-gated: at the code-derived estimate of
  about 0.35 GB RSS per worker, 32 workers is roughly 11 GB, inside the A100's
  85 GB; further workers buy little on an I/O- and CPU-bound scan. The default
  stays 1 so a 2 vCPU / 12 GB runtime is not oversubscribed.
- The 10 GB-per-in-flight backpressure term means 32 in-flight workers need
  roughly **320 GB free** on top of the `--min-free-gb` floor, so `--jobs 32` is
  a disk budget as much as a CPU budget.

| Runtime | Command | Expected wall time | Basis |
| --- | --- | --- | --- |
| 2 vCPU / 12 GB CPU | `--jobs 1` | about 6-8 h | arithmetic from chr21 benchmark |
| A100 (12 vCPU / 85 GB host, documented spec) | `--jobs 8` | roughly 1-1.5 h | Amdahl floor: chr1+chr2 are ~16% of the genome, so ~1 h is the best case before overhead |

No whole-genome run has been timed on either runtime yet.

- Disk is bounded by **one cache plus SQLite temp per in-flight worker**. Each
  worker builds `cache-dir/<chr>.<run-token>.ngg.idx.sqlite` and scans it while
  SQLite temp spill points at the cache directory (`SQLITE_TMPDIR`, set around
  each build/scan and restored afterwards, so serial and parallel runs never
  leak it into the caller).
  Worst case is about **6 GB cache+temp per large chromosome** (chr1; estimate
  scaled from chr21's index), plus about **0.35 GB RSS per worker** (estimate
  from code, not profiled), on top of the ~948 MB pinned inputs and the JSON
  reports. `--keep-cache` keeps every cache for all 25 selected chromosomes:
  summing the same per-chromosome estimate puts that near a **70+ GB** total at
  whole-genome scope (chr1 alone is about 6 GB), on top of the ~948 MB pinned
  inputs. The backpressure gate counts only *in-flight* caches; retained caches
  lower measured free bytes but are not added to the per-worker gate term, so a
  whole-genome keep-cache run must fit comfortably in free space up front.
- Backpressure: before scheduling another chromosome the parent requires free
  bytes (smaller of the out-dir and cache-dir filesystems) of at least
  `min_free_gb + 10 GB * in_flight`. One submit is always allowed below that
  threshold (so free space between `--min-free-gb` and the gate still starts a
  worker); after that it waits for a completion before submitting more.
- Free-space evidence: about 230 GB free was observed on the **T4** test
  runtime. The A100 runtime's free space is not measured here.
- The driver refuses to start under a free-space threshold (`--min-free-gb`,
  default 20 GB), measured on both the out-dir and cache-dir filesystems with
  the smaller free value used. It holds an exclusive
  `.genome_scan_all.lock` in `--out-dir` for the run; a second run with the
  same out-dir fails with a clear error. The lock stays per out-dir, so
  concurrent runs with distinct out-dirs may share one `--cache-dir` and are
  fully isolated: every cache filename and build temp carries a fresh per-run
  token, and a run removes only its own files. Pre-existing untokenized legacy
  caches (`<chr>.ngg.idx.sqlite` with no run token, from older driver versions)
  are ignored: they are neither adopted nor swept by a run. A shared cache
  directory therefore accumulates only if a run is killed or `--keep-cache` is
  used; stale killed-run caches are safe to delete manually. On Ctrl-C the parent
  cancels pending futures, terminates running workers, waits for the pool to
  shut down, then removes the lock and exits 130 without writing a fresh
  aggregate; completed per-chromosome reports stay resumable, but a worker
  killed mid-write can leave a `.report-<chr>.json.tmp` in the out-dir and a
  SIGINT during the final write can leave an `.aggregate.json.tmp` or
  `.aggregate.md.tmp` temp; the committed `aggregate.json`/`aggregate.md` files
  themselves are replaced atomically, so they are complete or stale, never
  partially written. Startup sweeps report and aggregate temp files older than
  two hours as described under Limits. A finally block removes the lock on any other exit
  too. A pre-existing report or aggregate is refused unless `--resume` is
  given.

## Colab command sequence

Run from a checkout of the wave branch (or the merged commit) on an A100 runtime
for the parallel example below, or on a CPU runtime with `--jobs 1`. The scan
writes only below `results/genome-wide-scan-all/` and `data/cache/`.

```bash
set -o pipefail
git clone --depth 1 --branch wave/genome-parallel-a100-2026-12-11 \
  https://github.com/dylanstechmann/base-editing-hub.git
cd base-editing-hub
df -h .                                   # confirm >= 20 GB free (about 230 GB observed on the T4 test runtime)
mkdir -p results/genome-wide-scan-all
PYTHONPATH=src python3 -B scripts/genome_scan_all.py \
  --fasta-dir data/datasets/grch38_chromosomes/raw \
  --out-dir results/genome-wide-scan-all \
  --receipt data/datasets/grch38_chromosomes \
  --expected-hashes data/datasets/grch38_chromosomes/hashes.json \
  --cache-dir data/cache/genome-scan-all \
  --jobs 8 \
  2>&1 | tee results/genome-wide-scan-all/driver.log
```

`--receipt` accepts the receipt directory (or repeated individual receipt
paths). The default guide is the chr21 guide; pass `--protospacer` to change it.
`--jobs 8` suits the A100 host CPU; on a 2 vCPU runtime use the default 1.
`set -o pipefail` keeps a driver failure visible through `tee`. The clone
branch name above is unpushed at the time of writing: push
`wave/genome-parallel-a100-2026-12-11` (or substitute the merged commit) before
relying on the clone command in a runbook.
Each scanned chromosome emits one `PROGRESS {json}` stdout line, flushed
immediately by the parent only (no interleaving; completion order with
`--jobs > 1` is arbitrary), one `per-chromosome.log` line recording wall time,
hit counts and status, and one `report-<chr>.json`. A failing chromosome emits
only its `PROGRESS`/log failure line and no report; it does not stop the rest.
The process finishes every remaining chromosome, writes the aggregate with the
failures listed, prints the failure count, and exits non-zero. The hits array
and the per-chromosome/failure rows are ordered canonically (CHROMOSOMES order),
so they do not depend on completion order; the JSON object keys themselves stay
lexicographic under `sort_keys=True`. A dead worker collapses the pool. The
first two collapses (`PROCESS_CRASH_ATTEMPTS`) requeue every in-flight
chromosome into a
fresh multi-worker pool without counting a failure against healthy siblings;
once that global budget is spent the driver quarantines the rest and runs each
remaining chromosome alone in a fresh single-worker executor, recreating it
after every crash, so only a chromosome that dies after the budget (or in
quarantine) is recorded as a permanent failure. Before a break or quarantine
failure is recorded, an already-written report is re-validated and accepted if
complete. Every worker-crash path still reaches the aggregate; Ctrl-C is the
exception: it cancels pending futures, terminates running workers, removes the
lock and exits 130 with no fresh aggregate, leaving the completed reports for
`--resume`.

Copy the reports, log and aggregate off the runtime before stopping it:
consumer Colab is ephemeral (see Limits).

## Resume rule

- Without `--resume`, any existing per-chromosome report or aggregate makes the
  driver refuse to start.
- Every written report records `source_file_sha256` (the verified raw gzip
  hash), `source_url` from its receipt, and a `driver` block with `pam_pattern`,
  `max_mismatches`, `score_model`, `seed_length` and `index_verified`, plus
  `cache_retained` (the run's `--keep-cache` decision) and the build-time
  `index.cache_path`. On a resumed report both are provenance, not live state:
  `index.cache_path` is the original run's path including its run token, which
  can differ from the current `--cache-dir`/token, and `cache_retained` does not
  promise the file still exists.
- A hit may carry `mismatches` instead of `total_mismatches`; the loader
  normalizes the alias to `total_mismatches`. If both are present and unequal,
  the report is rejected as a schema mismatch.
- With `--resume`, an existing **non-empty** report is skipped only if it parses,
  carries schema `baseevidence-offtarget-scan-indexed/1`, matches the requested
  `protospacer`, its `source_file_sha256` equals the currently verified raw hash
  and its `source_url` equals the receipt URL, its `driver` block matches the
  current parameters, and it is index-verified. Any mismatch fails that
  chromosome closed with a clear message and leaves the report untouched (delete
  the report and rescan to rebind it). Empty (zero-byte) reports are not resume
  hits: they are rescanned and overwritten. Corrupt, wrong-schema or wrong-guide
  reports fail the same way as parameter mismatches; nothing invalid is silently
  reused.
- A skipped report still feeds the aggregate. Aggregates may be rewritten on a
  resumed run; validated reports are not rewritten while resuming, except that
  an empty (zero-byte) report is rescanned and overwritten.

## Aggregate

`aggregate.json` records the guide, a `scope` derived from the requested
chromosome list (whole-genome only for the full 25-chromosome set, otherwise a
`chromosome_subset_...` scope), the actual `chromosomes_expected`, the verified
source manifest hashes, per-chromosome report SHA-256 and counts, totals, and
every hit, sorted by mismatch count and then canonical chromosome order
(`chr1`..`chr22`, `chrX`, `chrY`, `chrM`). The per-chromosome and failure
*rows* also iterate in that canonical order, and `aggregate.md` lists them that
way (`resumed` for a validated `--resume` skip, `scanned` otherwise), but the
JSON object keys themselves stay lexicographic (`chr1`, `chr10`, ..., `chr2`)
because the writer emits `sort_keys=True`; only the hits array, the Markdown
rows and the failure order are canonical. `aggregate.md` is a short human
summary with the same scope, totals and top hits; `|` in failure messages is
Markdown-escaped. Both aggregate files are written atomically (dot-prefixed
temp plus `os.replace`), so a concurrent reader never sees a half-written
file. Reports and logs stay per chromosome so a partial run is auditable. When
`--keep-cache` retained files, the final completion line also prints the
retained cache count.

## Limits

- **Substitution-only, in-silico.** PAM-adjacent sites only; no chromatin or
  accessibility context, no bulges or indels, no RNA off-targets, and no
  Cas-independent DNA/RNA deamination. A site whose PAM is destroyed by a
  mismatch is still indexed from the reference, but PAM-relaxed or bulged
  binding is outside the model.
- **One guide.** Changing the guide invalidates nothing on disk but requires a
  fresh run; caches are guide-independent for a fixed protospacer length, yet
  the current driver still deletes them per scan.
- **Linux only for `--jobs > 1`.** The pool is created with an explicit `fork`
  context; a platform without `fork` (for example Windows) raises a clear
  `PreparationError` instead of a bare `ValueError`, and `--jobs 1` is always
  safe. `--help` states the requirement.
- **N-masked bases are scored, not skipped.** `N` compares as a mismatch against
  the guide, so an N-containing window can still qualify. A site with no
  all-ACGT 3-4 nt seed chunk cannot be recovered by a seed lookup and is counted
  in `index.seedless_site_count`; an N-containing protospacer only increases
  that count.
- **Consumer Colab is ephemeral** and guarantees no machine type. A preempted
  session loses every in-flight chromosome's work; use `--resume` from the
  copied reports on the next runtime.
- **One cache per in-flight worker** keeps disk bounded but means a
  single-chromosome rerun rebuilds that index from the pinned gzip. Every cache
  is named `<chr>.<run-token>.ngg.idx.sqlite` and every build temp adds the
  same token, where the token is a fresh random per-run value. Deleting a cache
  also removes its SQLite sidecars (`-journal`, `-wal`, `-shm`) and only that
  token's build temps. A SIGKILL/segfault skips the worker's finally, so killed
  workers can leave `.tmp` files behind, as can a SIGINT during report or
  aggregate writing. At startup, after the lock is taken and the pinned inputs
  are verified (before the first build), the driver removes temp index files for
  the **selected** chromosomes together with `.report-<chr>.json.tmp`,
  `.aggregate.json.tmp` and `.aggregate.md.tmp` files in the out-dir, but only
  once they are older
  than two hours. That keeps a live
  concurrent run's temps safe while eventually clearing killed-run debris.
  Unselected chromosomes wait until they are selected; completed caches are
  never swept. `--keep-cache` retains every cache, so disk use scales with all
  selected chromosomes, not with `--jobs`, and can reach 70+ GB for the full set
  (see Machine, runtime and disk bounds).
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
