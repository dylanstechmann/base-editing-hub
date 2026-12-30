# Burst compute dispatch (honest matrix)

Long scans (for example genome-wide off-target enumeration) can outgrow the
local container. This page records what each surface actually guarantees and
how a dispatch receipt is produced. Nothing here is a promise of hardware.

| Surface | Cost model | Machine type | How results return |
| --- | --- | --- | --- |
| Local container CPU (default) | free, instant, offline | fixed by this container | already local; suite runs with `PYTHONPATH=src python3 -B -m unittest discover -s tests` |
| `colab-mcp` Session mode | consumer Colab compute units (CCUs) | not guaranteed; requested GPU is a hint | remote notebook output, retrieved then hashed by `scripts/colab_dispatch.py` |
| `colab-mcp` Runtime mode | consumer CCUs | not guaranteed; attached runtime can change or be preempted | same: retrieve, then hash before trusting |
| Colab Enterprise via `gcloud colab` | GCP credits, billed for as long as the runtime exists | named machine types (for example `n1-standard-8` with an attached accelerator) | same, plus Cloud Storage staging; delete the runtime afterwards |

## Why pin a commit

`.mcp.json` launches `colab-mcp` from
`git+https://github.com/googlecolab/colab-mcp@b9ab3899e0f1fa493390b1fd6d54aa2e464ecdf1`,
not from `main` or a floating PyPI range. A moving tip can change tool schemas
or the OAuth flow under an unattended run; a full 40-hex SHA makes the server
version reproducible and auditable. The same SHA is embedded in the probe
command inside `scripts/colab_dispatch.py`. Upgrade by resolving a new commit
deliberately, updating both places, and re-running the dispatch tests.

`colab-mcp` requires Python 3.13+; `uvx` fetches a suitable interpreter, so the
3.11+ floor of this repository's own code is unaffected.

## Dispatch receipts

`scripts/colab_dispatch.py` is stdlib-only and runs offline:

```
python3 scripts/colab_dispatch.py --notebook docs/template.ipynb \
  --assets data/loci.json --backend session --gpu T4
```

It hashes the notebook and every asset, records backend, requested GPU, an
explicitly null `runtime_observed` (unless `--runtime-observed` is supplied),
hashes any `--result` files, and appends one JSON line to
`data/colab_dispatch_receipts.jsonl`. Existing lines are re-parsed as strict
JSON (unique keys, finite numbers) before anything is appended; the file is
left untouched if any line fails. New lines are written with sorted keys and
non-finite numbers refused. It refuses to append to a file that is not JSON
lines.

The status enum is `planned` / `observed` / `tool_*` (`tool_ready`,
`tool_unavailable`). The choice is deliberate:

- `planned` — bare record-only call: no `--execute`, no `--runtime-observed`,
  no `--result`. A plan, not evidence that a remote run happened.
- `observed` — `--runtime-observed` and/or `--result` supplied, i.e. an actual
  run is being recorded. `dispatch_detail` says which evidence was captured.
- `tool_ready` / `tool_unavailable` — `--execute` probe result when no run
  evidence is supplied. `observed` wins when both are present.

The committed receipt line is `observed` (2026-12-10T06:09:08Z). Its
`result_sha256` pins the report bytes exactly as retrieved from Colab before the
later local regeneration: the regenerated report has a different hash, and
nothing re-checks dispatch `result_sha256` later (including `verify-receipts`,
which covers the Europe PMC receipts, not this JSON-lines file).

`--print-template` emits a minimal `.ipynb`; the committed copy at
`docs/template.ipynb` is byte-identical to that output, and a test enforces
it. `--list-templates` finds stored templates under `notebooks/`, then
`docs/`.

## Observed remote runs & optional GPU path

1. **Full chr21 scan (2026-12-10, Colab T4 runtime):** runtime-mode dispatch, requested `T4`,
   hashed results retrieved, session stopped, about 0.14 CU (see
   `data/colab_dispatch_receipts.jsonl` and `results/genome-wide-scan/`). That receipt is
   `observed` and records the runtime and pre-regeneration result hashes; later locally
   regenerated reports no longer match its `result_sha256`, so treat the hash as a retrieval
   record, not a current-file check. Its CPU-bound indexing was **not GPU-accelerated** — the T4
   was idle and the benefit came from extra CPU, RAM, and runtime beyond the local guard.
2. **All-chromosome 25-file hg38 scan (2026-12-12, Colab A100 runtime):** completed all 24
   nuclear chromosomes plus `chrM` in 4,544 s (75.7 min, 17.44 CU, `--jobs 12`) using the same
   pure-Python host-CPU scanner (GPU unused); see [`GENOME_WIDE_SCAN_ALL.md`](GENOME_WIDE_SCAN_ALL.md#observed-all-chromosome-run-a100).
3. **Optional GPU-native scanner (`scripts/genome_scan_gpu.py`):** Wave B added a standalone
   optional 2-bit bit-parallel scanner (PyTorch CUDA GPU with a pure-stdlib CPU parity backend)
   that reuses `baseevidence.offtarget_scanner.score_site` for field-identical hits. CPU parity
   is verified in `tests/test_genome_scan_gpu.py`.
4. **Live GPU wave (2026-12-29, Colab Tesla T4):** `A100`/`H100`/`L4` assignments returned HTTP 503, so the
   upgraded scanner (5' PAM Cas12a `TTTV`, 1 bp DNA/RNA bulges, GEMM kernel) ran on a T4 (about 16 CU in total,
   including one lost run). Result: exact `hg38` parity (290/290), a `T2T-CHM13v2.0` delta, and 6-PAM sweeps for
   26 loci. Observed receipt is the last line of `data/colab_dispatch_receipts.jsonl`; details and caveats in
   [`GPU_GENOME_SCAN_WAVE.md`](GPU_GENOME_SCAN_WAVE.md). A100/H100 timing remains unmeasured.

## Rules

- **No guaranteed machine type.** Consumer Colab may hand out a different CPU,
  reclaim the runtime, or ignore the requested accelerator. Record what was
  requested; only write `runtime_observed` when it was actually seen.
- **Remote output is untrusted** until it is retrieved and SHA-256 hashed
  locally. A hash proves bytes, not that the producing kernel was honest.
- **Secrets stay out of notebooks.** Inject via environment variables, Colab
  secrets, or Workload Identity; never paste keys into `.ipynb` cells or
  receipt JSON. See `.env.example` for placeholder names.
- **Delete Enterprise runtimes.** Billing follows runtime existence, not
  activity.

Reference: <https://github.com/googlecolab/colab-mcp>.
