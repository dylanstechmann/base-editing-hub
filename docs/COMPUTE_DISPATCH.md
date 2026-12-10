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
`data/colab_dispatch_receipts.jsonl`. It refuses to append to a file that is
not JSON lines. `--execute` only probes that `uvx`/`gcloud` exists; a
`planned` or `tool_ready` receipt is not proof that a runtime started.
`--print-template` emits a minimal `.ipynb`, and `--list-templates` finds
stored templates under `notebooks/` (this repository currently keeps any
notebook templates under `docs/` instead).

## First real use

The full chr21 off-target scan on 2026-12-10 is the worked example: a runtime-mode
dispatch, requested `T4`, hashed results retrieved, session stopped, about 0.14 CU
(see `data/colab_dispatch_receipts.jsonl` and `results/genome-wide-scan/`). Its
CPU-bound indexing was **not GPU-accelerated** — the T4 did nothing for it; the
value was extra CPU, RAM and background time past the local 20-minute guard. A GPU
mainly helps future GPU-native tools, not this stdlib scanner.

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
