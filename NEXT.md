# Recorded open work and access limits — as of v0.3.0

This file preserves the session-end state for future AI-assisted tranches.
Working conventions and the tranche recipe live in AGENTS.md and
EVIDENCE_INTAKE.md; this file records what remains open, not how to work.

## Tagged state (2026-10-24, tag v0.3.0)

- 23 source cards across 7 stages: human_cells 7, animal 7, plant 3,
  human_cohort 2, human_case 1, human_trial 3.
- All 11 outcome domains have at least one source-reported observation,
  including delivery and durability (PCSK9 nonhuman-primate cards).
- 41 unit tests, Ruff clean, 20 provenance receipts all passing
  `baseevidence verify-receipts`. Current snapshot:
  examples/outcome-audit-domain-gaps/report.json.

## Continuation verification (2026-11-27, agent-run)

- 54 standard-library unit tests pass.
- `rollup-domains` reports 54 observations across 11 domains in the
  whole-catalog rollup. Each domain's coverage counts use all 23 catalogued
  studies as the denominator.
- `--domain adverse_events` scopes observation totals and role/status IDs to
  seven adverse-events observations while retaining the 23-study coverage
  denominator: 7 recorded outcomes, 0 explicit review gaps and 16
  `no_catalog_row` studies. Recorded `source_reports_no_signal` observations
  remain recorded outcomes, not missing rows or zero-risk findings.
- A scratch regeneration of `audit-outcomes` matched the pinned 101,772-byte
  LF report and SHA-256
  `9ef4b8c0d76a35b5249c55808414abcee38bf5e5fadb85073395cb50582f29c6`
  exactly. Existing pinned artifacts were not overwritten. This continuation
  adds no source records, outcome records or biological evidence.

The JSON reader requires finite numbers throughout evidence inputs, including
optional metadata. Missing numerical values can be represented with JSON null.

## Continuation verification (2026-11-28, agent-run)

- 68 standard-library unit tests pass.
- `verify-receipts --json` now emits the stable
  `baseevidence-receipt-verification/1` summary with per-receipt file SHA-256,
  `format_ok`, `records_block_ok` and status plus totals; the default report
  is unchanged and all 20 committed receipts verify. Negative fixtures cover
  a declared `records_sha256` without a record block, uppercase hex, embedded
  newlines and duplicate basenames (still fail-closed).
- No source cards, study records or outcome records were added; the
  2026-11-27 pinned audit snapshot remains byte-identical. This tranche is
  software verification, not new biological evidence or an editor-safety
  claim.

## Continuation verification (2026-11-29, agent-run)

- 87 standard-library unit tests pass (77 baseline plus 10 new coverage-audit
  tests), Ruff clean (`E4,E7,E9,F,I`, line length 200).
- `audit-coverage` is now the read-only descriptive coverage audit
  (`baseevidence-coverage-audit/1`): 23 studies, 54 observations, 27 recorded
  and 27 undocumented independent-unit counts, six populated stages, eleven
  domains, and one linked plant correction (PMID 40275090). It emits no
  pooled effect size, no risk-of-bias score and no confirmatory claim;
  blinding/randomization reporting stays `not_carried_by_catalog` because the
  catalog carries no such fields. The earlier synthetic cell-count demo moved
  to `audit-count-coverage` with unchanged behavior.
- Pinned inputs unchanged: `data/outcomes.json` SHA-256
  `aaca627e4df181ced100fe5d3fd7e775390abbb48f182131829234ea2323729f`, the
  `outcome-domain-rollup/1` output bytes
  `0373c0861d8019452e34b9c729861c8a0cf29452aaf8359279b133a2dbc26b1d`, the
  `examples/outcome-audit-reproducible/report.json` snapshot, and all 20
  provenance receipts (`verify-receipts --json` 20/20). No source cards,
  outcome records or biological evidence were added; this tranche is
  descriptive software coverage accounting.

## Whole-genome off-target scan: completed once (2026-12-11 prep, 2026-12-12 run)

- `scripts/genome_scan_all.py` and `data/datasets/grch38_chromosomes/` pin and
  verify all 24 hg38 nuclear chromosomes plus chrM (25 gzip FASTAs, hash
  manifest, 25 receipts) before any build; token-suffixed caches are deleted per
  chromosome; existing reports are refused unless `--resume`, which validates
  schema and guide.
- **Ran end-to-end on 2026-12-12** on a receipted consumer Colab A100 runtime
  (`gpu-a100-hm-ass1c0-3espgrgoyktj1`, A100-SXM4-80GB idle, 12 host vCPU /
  167 GB / 236 GB disk) at clean `dc939be` with `--jobs 12 --resume`. Wall
  4,544 s (75.7 min), driver+worker total 51,187.7 s, CU 2,484.60 → 2,467.16
  (Δ17.44), exit 0. 25/25 reports, 0 failures, all `index_verified`, 25/25
  receipts and raw hashes verified.
- Totals: 303,669,021 indexed PAM sites, 3,088,286,401 bases, 290 hits
  (2 exact, 14 moderate, 274 low). chr21 reproduces the committed 6/6 evidence
  exactly, including 4,106,080 sites, 46,709,983 bases and index digest
  `643950ab…`. The earlier T4 run did chr1–chr7 in ~3.5 h; the A100 did the full
  genome in 76 min, ≈6.7× less wall for ~3.2× the sequence, with the GPU unused
  (host-CPU scanner).
- Evidence: `results/genome-wide-scan/all-chromosomes/` (`aggregate.json` SHA
  `18fcadd1…`, `out.tgz` `75e8050719…`, `run.log` `6b5508fb…`, runtime
  `035fe962…`), runbook and observed-run section in
  `docs/GENOME_WIDE_SCAN_ALL.md`, receipt line in
  `data/colab_dispatch_receipts.jsonl`. Still in-silico, substitution-only, one
  guide; no CHANGE-seq or wet-lab validation.
- Honest follow-ups, in rough value order: CHANGE-seq (or other experimental)
  validation of the candidate set; a real GPU path (CUDA/CuPy index build or
  scan) instead of host CPU only; multi-guide scaling and cache reuse across
  guides; migration and eventual sweep of pre-token legacy caches; and the
  LOW-severity review residuals (docs/driver polish) left from the parallel
  wave.

## Open tranches, in rough value order

1. None remain in the full-text-review category: all ten cards with
   open-access full texts are full-text reviewed as of 2026-10-24
   (case-studies/PROGERIA_REVIEW.md, case-studies/MACAQUE_REVIEW.md, case-studies/COL7A1_REVIEW.md,
   case-studies/KCNJ13_REVIEW.md, case-studies/CBE_FIDELITY_REVIEW.md, case-studies/ABE8E_Y149V_REVIEW.md,
   case-studies/CART_PIK3CD_REVIEW.md and case-studies/FOUNDATIONAL_METHODS_REVIEW.md). Candidate
   next tranches: new source cards using `fetch-receipt`, or re-probing
   access for the non-open records.

## Standing access limits (not gaps in diligence)

- Every card added on 2026-10-24 is abstract-level: full texts were not
  accessed and cards say so in their access_level field.
- All ten cards with open-access full texts (progeria, pcsk9-macaques,
  col7a1-rdeb, kcnj13-retina, cbe-fidelity, abe8e-y149v, car-t-pik3cd,
  cbe-2016, abe-2017 and prime-2019) are full-text reviewed as of
  2026-10-24; their stated denominators are source-stated.
- The NEJM re-review tranche closed 2026-10-24 by live test: both NEJM
  records (cps1-case-2025, clonal-hematopoiesis-2014) are present in
  Europe PMC but non-open, and fullTextXML requests return HTTP 500.
  rna-offtargets-2019 and stemcell-mutation-accumulation-2016 are
  likewise present but non-open in Europe PMC.
- Per-animal, per-donor and per-cohort denominators stay null wherever
  the accessed abstracts do not state them.
- The delivery/durability precedent is liver-targeted LNP editing in
  nonhuman primates: one organ, one route, one disease context. No card
  establishes whole-body adult delivery, durable human safety, or
  enhancement use.
- The three 2026 human trial cards are open-label phase 1/1-2 biomarker
  and interim safety results in patients; no card here establishes
  cardiovascular outcomes, sickle-cell cure, multi-year safety or
  healthy-adult use.

## Hub evolution (`v0.4.0` → `v0.6.0`, 2026-12-06, agent-run)

- Preserved the byte-pinned 23-study / 54-observation core catalog, 20 Europe
  PMC receipts, `CORRECTION_SCOPE.md`, and `settlement-001`..`settlement-007`
  contracts verbatim while adding the `base-editing-hub` computational
  workbench and static GitHub Pages explorer (`docs/`).
- Added 24 Ensembl-verified multi-species benchmark loci (`22` human `GRCh38` +
  `2` rice `IRGSP-1.0` in `data/loci.json`, completing both the
  `B2M + CIITA + TRAC` hypoimmune triad and `PCSK9 + APOC3 + ANGPTL3` lipid
  triad plus `PAH` R408W), 10 Europe PMC additive modality records
  (`data/modalities_supplement.json`), and 6 additional OA full-text reviews
  (`EVLP`, `EPEG`, `PEMAX`, `CGBE`, `TWINPE`, `MULTIPLEX_TCELL` — 14 full-text
  reviews total, linked directly in the browser catalog).
- Added pure-stdlib computational modules mirrored bit-for-bit in
  `docs/engine.js`: `OPTI-CGBE` motif rules, whole-sequence de novo knockout
  scanning (`scan-knockout`: `iSTOP` + splice-KO), Prime `epegRNA` + silent
  PAM/MMR helpers, paired-flap `twinPE` & Bxb1 `attB`/`attP` designer
  (`analyze-twinpe`), reversible ADAR (`A–G` shielding) & CRISPRi/a, Hsu et al.
  (2013) MIT local off-target scoring + window `4–8` hazard flags, diploid
  mosaicism & multiplex translocation simulators, cargo/tissue delivery
  comparator, unified strategy triage (`recommend-strategy`), and multi-target
  batch triage (`batch-analyze`).
- All software checks and in-silico analyses remain strictly distinct from
  wet-lab validation, genome-wide off-target assays, or clinical protocols.

### Genome-scale off-target candidate scan — 2026-12-08 (wave/genome-offtarget-2026-12-08)

- Added `src/baseevidence/offtarget_index.py`: streaming plain/gzip FASTA reader,
  deterministic both-strand PAM-adjacent chunk index in SQLite, chunk-boundary
  overlap, source/index SHA-256 digests, record/strand/forward-coordinate
  mapping, and candidate instrumentation.
- Added `scan_indexed_reference` with `scope:
  "indexed_reference_genome_scan"` and a pinned Doench et al. (2016) CFD table;
  `scan_offtargets` now shares the per-site scorer and accepts
  `score_model="mit"|"cfd"|"both"` while the default local bytes/scope stay
  unchanged.
- Oracle test compares the indexed result set field-for-field with brute-force
  scanning over identical deterministic multi-Mb bytes, plus gzip, multi-record,
  block-boundary, both-strand coordinates, deterministic reload digest, and
  seed-loss checks. Python↔JS parity covers the CFD/`score_model` mirror; the
  browser states that genome mode is CLI-only.
- Still open/honest limits: no chromatin or accessibility context, no
  bulge/indel modeling, no Cas-independent deamination, not Cas-OFFinder parity,
  not CHANGE-seq, no wet-lab validation, and no whole human genome is committed
  (short pinned fixture only). Large-genome short-seed candidate volume is the
  known scaling pressure.

## Phase 9 execution record

### Scope Decision Record (2026-12-06; condensed after the v0.7.0 release)

- The owner **reapproved the full Phase 9 scope on 2026-12-06**: all five
  components were required and none was dropped or relabeled. The scope-fidelity
  probe passed on the uncensored coding model, and the completed implementation
  is the evidence.
- The earlier `openai/gpt-6.2-sol` refusal was **execution-only and is superseded
  by the successful v0.7.0 implementation**; it was never a scope change.
- The authoritative plan remains
  [`docs/phase9_full_scope_plan.md`](docs/phase9_full_scope_plan.md). Release
  evidence is in the Wave sections below and in `REPORT.md`.

### Wave 0 preflight evidence (2026-12-06)

- Baseline gate: clean tree at `420b507e43be7e05979394b01cb04b5c6bc752d2`,
  `origin/main` identical, no `v0.7.0` tag. Baseline suite 198 tests green.
  Branch `phase9/v0.7.0` created; `origin/main` untouched.
- Plan probe passed as recorded above; no scope reduction.
- OA XMLs fetched verbatim to scratch from Europe PMC `fullTextXML`:
  `PMC11754103` 263500 bytes, SHA-256
  `5695ab419960c5b8421ee35ae5873c2f4a042c38632b0e3c042d377d34f56b7a`;
  `PMC7357821` 152079 bytes, SHA-256
  `f8ae83932b2f10ef0bca0f3aa88a4a6ce8ab72dd7c698ce802f5f0826a85608b`.
  `PMID 36624150` (AYBE) has no PMCID, `isOpenAccess=N`, `inEPMC=N`; it stays
  abstract/metadata-only.
- Vector profiles: Addgene full-sequence download is login-gated, so facts were
  verified from the public plasmid pages, public SnapGene media sequence JSON
  and map images, and the published spacer/scaffold/extension protocol.
  `#132777` is 3004 bp with exactly two BsaI sites (GAGACC 496, GGTCTC 1309);
  right overhang `TTTT`. `#174038` is 3041 bp with exactly two BsaI sites
  (GAGACC 2129, GGTCTC 2942); the inferred `CGCG` junction is re-confirmed
  (`GGTCTC|CGCG|CGTTCTATCTAG…`) and `AAAA` is not reused there. Verified
  sequence SHA-256: `#132777`
  `7f9a9609d9b2a4f83fa1285db224b7750d61ab4069cbf07e9fe104bd155704f6`,
  `#174038`
  `beb311d7d098a33c8e3f08ecf7a9528a2600fcd2c964b2c7562e0e478ebdd4d7`.
- **Plan-constant correction:** live cuts and the published spacer 5′ `CACC`
  overhang both yield a vector-left bottom overhang of `GGTG`, not the plan's
  `GTGG`. `GGTG` reverse-complements `CACC`; `GTGG` does not. The designer will
  consume `GGTG` from `data/oligo_vector_profiles.json`. Right-side `TTTT`
  (`#132777`) and `CGCG` (`#174038`) remain as planned.
- Locus scratch run through `scripts/fetch_loci_ensembl.py`: both windows are
  241 bp with expected GRCh38 base at target 121 (AAVS1 `C`, CCR5 `T`); CCR5
  positions 109..140 are the 32-bp Δ32 span `GTCAGTATCAATTCTGGAAGAATTTCCAGACA`
  and frame 2 codon `TTC`. Loci were not added to the catalog in Wave 0.
  SHA-256: AAVS1
  `a9371ae81a6926c5347d70f6872dd1a2e93da6e47dc524f4bf7a40ea55d46d52`,
  CCR5 `f939e0e976950a73f76709d0afe2b6d66acbcc210ed7a2a82bffd1357f322be5`.
- Tools: Node `v24.18.1`, `uvx 0.13.6`, Python `3.12.3`, Playwright
  `1.65.2`; `gh` authenticated with push/admin on
  `dylanstechmann/base-editing-hub`; Pages source is `main:/docs`, legacy
  build, current status `built`.
- Wave 0 validation: JSON parse OK, `ruff==0.17.2` clean, full 198-test suite
  green. 20 receipts and pinned catalogs/contracts are content-unchanged
  (`CORRECTION_SCOPE.md` differs only by its checked-out CRLF attribute).

### Waves 1–5 completion evidence (2026-12-06 → 2026-12-07)

- Wave 1 (`553b367`, tag `checkpoint/phase9-aybe-2026-12-06`): exact
  SantaLucia DNA:DNA and Sugimoto RNA:DNA thermodynamics with the 10-mer
  benchmark (`Na_eq_mM == 197`, DNA ≈46.4 °C, RNA:DNA ≈41.5 °C), AYBEv3
  forward/reverse classification, per-A product profiles, priors, and
  PBS/overlap Tm fields mirrored in `docs/engine.js`.
- Wave 2 (`e9aac8a`, corrected in `c09296b`, tag
  `checkpoint/phase9-oligo-2026-12-06`): `baseevidence-oligo-design/1` designer,
  canonical nine-column CRLF order CSV, ligation round-trip tests, primer
  compact-window mode, CLI and browser order routes.
- Wave 3 (`99afe29`, tag `checkpoint/phase9-loci-2026-12-06`): AAVS1/CCR5 twinPE
  loci with exact 38-bp attB insertion and 32-bp Δ32 deletion reassembly, 26-locus
  panel, twinPE defaults, and schema/parity updates.
- Wave 4 (`de5cf67`, tag `checkpoint/phase9-literature-2026-12-06`):
  `eepassige-pandey-2024`, `abe8e-richter-2020`, `aybe-tong-2023` supplement
  records, 8 full-text provenance records, two new OA reviews (16 files, 18
  review links), 36-row catalog expectation. AYBE stays abstract-only.
- Wave 5 (`4e3dd52`, candidate-order fix `fd8dcbb`, tag
  `checkpoint/phase9-web-2026-12-06`): Tab 1 bench panel, bundled vector
  profiles, AYBE/Tm UI, IDT/Twist CRLF exports with legacy LF preserved, and
  Python↔JS parity.

### Wave 6 release verification and outcome (2026-12-07)

- Versions bumped to `0.7.0`; README, METHODS, REPORT, reference guides,
  application and case-study indexes now state 26 loci (24 human GRCh38 + 2 rice
  IRGSP-1.0), 23 core + 13 modality studies (36 rows), 18 review links to 16
  distinct reviews, the PBS RNA:DNA versus overlap DNA:DNA Tm basis, AYBEv3
  primary/secondary/minor limits, and the Addgene login gate with NEB geometry.
- Full matrix green: JSON parse, Ruff, `node --check`, 264 tests,
  `scripts/verify_hub.py` (13 modalities, 20 receipts, bundle ok),
  `build-web-bundle --check`, `audit-modalities --json`, `verify-receipts --json`
  20/20, all oligo CLI modes to scratch with nine columns/CRLF/quoting and
  append-only refusal, 26 locus hashes, relative-link audit, secrets scan, and
  Playwright at both viewports with zero console errors. A live-smoke follow-up
  fixed the twinPE bench summary (`ligation.inserts[].ligation` normalization), so
  paired-flap round-trips now display `verified` instead of a false `failed`.
- Copy-CLI scope: the copied `design-oligos` string carries the CLI default
  editor set, not a non-default browser editor-chip selection; matching editor
  selections give byte-equal order rows across Python and the browser.
- Honest limits carried into the release notes: in-silico only; Addgene maps
  login-gated; AYBE values secondary/abstract where noted; AAVS1 internal BsaI
  site blocks one twinPE route; not wet-lab or clinical.
- **Release outcome (2026-12-07T02:54:18Z):** release commit
  `570af27c2ecaca5f0bcafa7bf7d535291b15b196`, annotated tag `v0.7.0`, release
  <https://github.com/dylanstechmann/base-editing-hub/releases/tag/v0.7.0>.
  CI runs `47735032828` (release-ready `c37bbce`) and `47738267030` (release
  commit) are green on Python 3.11/3.12/3.13 with zero annotations on every job.
  `origin/main` was fast-forwarded (never forced) to the release commit; Pages
  runs `47735381218` and `47738458998` succeeded, and the live site serves 26
  loci, 23+13 studies, 36 catalog rows, 18 review links to 16 distinct review
  paths and a working nine-column CRLF twinPE bench export with zero console
  errors. Post-release refusal scrub: this record is condensed to the scope
  decision plus release evidence; no scope or pinned data changed.

## Measured dataset pinning, window benchmark and real chr21 scan — 2026-12-08 (wave/genome-offtarget-2026-12-08)

This entry is additive: the `v0.3.0` header above is stale, and earlier history is not rewritten.

- Added `kind: dataset` provenance receipts in `src/baseevidence/datasets.py`
  with `fetch-dataset`, `fetch-be-datahive`, `fetch-dataset-url` and
  `verify-datasets`; receipts and retained samples live under `data/datasets/`
  and verification re-hashes offline without re-fetching.
- Pinned a deterministic BE-dataHIVE fixed-offset stride sample
  (`data/datasets/be_datahive/`, 4,034 rows, `rows_sha256`
  `d3d7a7c2ae00137e…`) and added `benchmark-behive` plus
  `src/baseevidence/behive_benchmark.py`: measured window-prior AUC 0.592
  overall (ABE 0.607, CBE 0.581), in-window mean 0.362 vs 0.087 out; 0.5 is no
  discrimination. Report `results/behive-window-benchmark/report.json`,
  write-up `docs/DATASET_BENCHMARK.md`.
- Pinned real GRCh38 chr21 (`data/datasets/grch38_chr21/`, raw 12,709,705
  bytes) and ran the indexed scanner end-to-end on the first 8 Mb slice
  (2,190,000 non-N bases): 1 exact hit, 0 off-targets ≤4 mismatches. Evidence:
  `results/genome-wide-scan/report.json` and `scan-source.json`, write-up
  `docs/GENOME_WIDE_SCAN.md`.
- Pinned `colab-mcp` to commit `b9ab3899e0f1fa493390b1fd6d54aa2e464ecdf1`,
  added `scripts/colab_dispatch.py` and `docs/COMPUTE_DISPATCH.md`, and
  `.env.example` placeholders.
- Evidence: 316 tests pass; `scripts/verify_hub.py` exits 0 with
  `tests_run: 316`, `receipts_verified: 20` and `web_bundle_status: ok`.
- Limits: the BE-dataHIVE sample is a deterministic stride subset, not the
  full database; the benchmark covers window membership only, not abundance,
  context, chromatin or guide ranking; the scan is one pinned chromosome's
  8 Mb slice, not whole-genome parity; no chromatin, bulge, indel or
  Cas-independent deamination modeling and no CHANGE-seq or wet-lab
  validation; dispatch receipts record requests, not guaranteed hardware.

## Colab follow-up: full chr21 scan completed — 2026-12-10 (agent-run)

Supersedes the 8 Mb fallback note above for off-target scope. The full
46,709,983 bp GRCh38 chr21 index and scan that exceeded the local 20-minute
guard were completed on a Google Colab T4 runtime from the checkpoint clone at
HEAD `c826c8d`, via the new `colab-mcp`:

- Runtime: 2 vCPU, 12 GB RAM, Tesla T4, session `behive-chr21-full`; index
  build 326.92 s, scan 7.29 s, ~0.14 CU, session stopped. The pinned FASTA SHA
  `c979ca1e...` and normalized source digest `ada41316...` match the receipt /
  report; post-fix seed-inclusive index digest (format /2) `643950ab28b94704868be9737c27d6c3785305f2258c33c4c7268a5345f1dd8c`
  (the earlier /1 digest was `832ac25f...`).
- Result: 4,106,080 indexed PAM sites, 386,269 raw seed rows / 13,725 duplicates
  (372,544 unique candidates), **6 hits** — 2 exact
  (chr21:5,010,154 `+` on-target and chr21:44,253,324 `-`, an exact duplicate
  the 8 Mb slice missed) and 4 `low_risk_seed_disrupted` at 4 mismatches;
  local/CFD specificity 99.22 / 79.01.
- An independent local rerun from the same pinned source was hit-identical. Wave
  6B then rebuilt both caches and reports locally with `--verify-index`
  (full-chromosome report SHA-256 `60155742f47735fbafbfb968de36df2769a23633321be6535b6ea513f0006b3c`; 8 Mb
  `4bdc8250d37f99f905d2644eebd1feee2ae431d28bb0eba4e97144a8fb40d75d`), confirming determinism.
- Evidence: `results/genome-wide-scan/report-full-chr21.json`,
  `colab-build.log`, `colab-scan.log`, `colab-runtime.json`, dispatch receipt
  in `data/colab_dispatch_receipts.jsonl`, write-up
  `docs/GENOME_WIDE_SCAN.md`. Index cache (1.1 GB) stays gitignored in
  `data/cache/`.
- Limits: still one chromosome of 24, in-silico and substitution-only; no
  chromatin, bulge, indel or Cas-independent deamination modeling; no
  CHANGE-seq or wet-lab validation; one determinism-rule guide; consumer Colab
  is ephemeral with no guaranteed machine type.

## 2026-12-10 review-fix pass (agent-run)

Review fixes landed; no scope or pinned-data change.

- CI: sorted test imports so `ruff check` rule `I001` is clean again; no
  behavior change.
- Dataset provenance: `fetch-dataset-url` now streams to an exclusively created
  raw file while hashing, enforces declared `Content-Length` and a byte
  ceiling, rejects non-200 and non-HTTPS final URLs, records `final_url` for a
  cross-origin HTTPS redirect, writes the receipt atomically, and removes a
  partial raw file on failure. Tests cover truncation, redirects and partial
  cleanup.
- Receipt naming: receipts are now `receipt-<slug>.json` (for example
  `receipt-be-datahive.json`) so two receipts can share a directory without a
  basename collision; the committed receipts were renamed and docs point at the
  new names.
- `--force` on the dataset fetchers removes only that fetch's owned artifacts
  (receipt, rows, raw pages/raw file) and leaves unrelated files alone.
- Benchmark: per-record unit normalization (study-3 percent divided by 100;
  `units_by_study` records the detected scale), CBE 4-8 becomes primary with
  CBE 4-7 a clearly labelled narrowed-window secondary, and a clean
  one-substitution placement at the expected offset is accepted as
  `expected_offset_one_mismatch` before the reverse-complement and free-search
  fallbacks. Usable rows 1,491 → 1,967 (476 accepted, 50 still dropped);
  overall AUC 0.592 → 0.583, ABE 0.607 unchanged, CBE 4-8 0.567, secondary
  CBE 4-7 0.578; means are now comparable in fraction units (0.0746 vs 0.0387
  instead of mixed-scale 0.362 vs 0.087). The report records
  `receipt_verified`, and `--allow-unverified` is now explicit.
- Dispatch: the status enum is `planned` / `observed` / `tool_*`; supplying
  `--runtime-observed` and/or `--result` records `observed`, while a bare
  record-only call stays `planned`. The committed receipt still says legacy
  `planned` because it predates the status change.
- `docs/template.ipynb` is committed and byte-identical to
  `--print-template`, enforced by a test.

## 2026-12-10 Addgene sequence verification (wave/genome-offtarget-2026-12-08, docs follow-up)

Both vector sequences were downloaded through the logged-in Addgene sequence
pages, so they no longer rest on indirect public-map cross-checks.

- Files: `data/datasets/addgene_132777/raw/132777.gbk` (8,296 bytes) and
  `data/datasets/addgene_174038/raw/174038.gbk` (8,328 bytes), each with a
  `url_file` receipt (`auth: none`, logged-in manual download).
- New `verify-vector-sequence` CLI action checks one retained file against that
  vector's pinned SHA-256 and BsaI site table. Both vectors report
  `digest_state: match` and exactly the expected two sites; canonical digests
  equal the historical `verified_sequence_sha256` values.
- Refresh runbook: `docs/ADDGENE_ACCESS.md`. Anonymous download remains
  login-gated, and pX459, lentiCRISPR v2 and pCMV-PE2 remain page/protocol-only.
- In-silico only; receipts prove the retained bytes, not redistribution rights.

## 2026-12-10 wave 6B: seed-inclusive digest and per-study units (agent-run)

- **Index integrity.** `INDEX_FORMAT` is now `baseevidence-offtarget-index/2`; the
  metadata `index_digest` hashes the config, every site row and every seed row
  (`site_id, chunk_ix, seed` order), and `verify_index_digest` cross-checks the
  metadata `site_count`/`seed_count` against `COUNT(*)` and `COUNT(DISTINCT
  site_id)` plus the recorded seedless count. Damaged caches raise `IndexFormatError` instead of
  `sqlite3.OperationalError`, including through `iter_candidate_rows`.
- **Seed counters restored.** `iter_candidate_rows` accepts an optional `stats`
  dict; `seed_lookup_rows` is again the raw seed-row count, with
  `seed_rows_fetched` and `duplicate_seed_rows` broken out and
  `candidate_sites_examined` the unique count.
- **Benchmark units.** Scale is decided once per study (any value above 1.0
  marks the whole study percent and all its records divide by 100), not per
  record; `units_by_study` records `scale`, `values_divided_by`,
  `records_with_any_value_over_1`, `records_all_values_le_1` and the per-record
  classification counts. `records_used_before_mapping_fix` gained a `_basis`
  sibling, and `default_paths` returns `receipt-be-datahive.json`.
- **Regenerated evidence.** Both chr21 caches were rebuilt and both scans rerun
  locally with `--verify-index`; hits are unchanged (2 exact, 4 low-risk at 4
  mismatches). Full index digest `643950ab28b94704868be9737c27d6c3785305f2258c33c4c7268a5345f1dd8c`, 8 Mb
  `cc67d145a6653669d9aa7957bb4ec0df5d42778820f0ea5befa0cbcdd1ba411f`; report SHA-256 values as above. `scan-source.json`
  matches the new 8 Mb report. The Colab logs still contain only `time(1)`
  metrics, so this is a post-fix local rerun, not a re-measurement of the T4
  session.
- No pinned catalogs, cache gitignore behavior or sibling-owned files changed.

## 2026-12-15 wave 11: clonal-dynamics sensitivity simulator (agent-run)

> Historical initial-wave record. Its field names, linear-underflow behavior,
> test count, and demo digest are superseded by the additive review-fix entry
> below; its original values are retained unchanged for audit continuity.

- Added `baseevidence-clonal-dynamics-simulation/1` and the offline, CLI-only
  `basehub simulate-clonal-dynamics --scenario <JSON>` command with schemaed
  `baseevidence-clonal-dynamics-input/1` input and append-only `--out`.
- The pure-standard-library model applies exact max-shifted homeostatic
  replicator steps on an aligned grid. It preserves underlying cell fractions
  and per-locus VAF below assay thresholds, separately reports role totals,
  intended/unintended classes, fold changes and first detection, and emits only
  arithmetic deltas against the first scenario. Overlapping generic exposure
  multipliers compose multiplicatively; zero initial clones stay zero.
- Added `examples/clonal_dynamics_demo.json` with visibly synthetic baseline
  and permanent-edit scenarios, shared clone IDs, a tiny pre-existing somatic
  clone, intended-clean and rare off-target fractions, and an explicitly
  uncalibrated systemic-exposure sensitivity window. Added equations,
  detection-limit behavior, evidence boundaries, and commands in
  `docs/CLONAL_DYNAMICS.md`, plus README and regenerative-medicine guidance.
- Verification: 27 targeted tests pass; Ruff `check src tests` passes; the full
  suite and `python3 -B scripts/verify_hub.py` pass with 525 tests, 20 receipts,
  13 modality records, two vectors, and `web_bundle_status: ok`.
- External temporary demo verification produced 31 samples per scenario and
  byte-identical 132,799-byte reports on repeat runs (SHA-256
  `2879e57d9acf872de1a061130c8b360f4ba6a2fe88bfa5e3ff9f61b4c41e19a2`).
  A third run against the same `--out` refused overwrite with exit 2 and left
  the original bytes unchanged. The initial rare off-target fraction remained
  `1e-7` with a null assay-observable value below threshold; baseline zero
  intended-clean fraction remained exactly zero at year 30.
- Scope remains deterministic fixed-population scenario arithmetic, not
  calibrated biology: no mutation acquisition, absolute cell counts, spatial
  structure, immune surveillance, lineage transitions, epigenetic state,
  malignant conversion, cancer probability, or individual clinical risk.
  Permanent DNA clone dynamics remain separate from reversible
  epigenetic/transcriptional editing and cosmetic pigmentation models. No
  pinned studies, outcomes, plant records, receipts, version, release files,
  or sibling repositories were changed.

## 2026-12-15 wave 11 review fixes: log-state and semantics (agent-run)

> Historical review-fix record. Its comparison-delta representation, test
> count, and demo digest are superseded by the additive comparison follow-up
> below; the original values remain unchanged for audit continuity.

- Supersedes the initial wave-11 field semantics and verification above without
  altering its historical record. Both schema IDs remain unchanged and the
  original checkpoint tag is preserved.
- Replaced linear internal clone state with log-fractions, log-weights, and
  log-sum-exp normalization. Only initial structural zeros have null logs.
  Positive clone, per-locus VAF, role, intended-clean, and unintended-edit
  states now retain finite logs and explicit linear-float underflow flags.
  Equal-initial-clone regressions demonstrate later recovery after linear
  underflow at both 1-year and 0.5-year grids; all-rare unintended role logs
  are covered as well.
- Clone comparisons now require matching role, locus, and zygosity. Same-ID
  mismatches return `incompatible_identity` metadata and null deltas; absent
  IDs return explicit `unmatched` metadata and null deltas.
- Renamed assay-like public fields to `clone_threshold_met`,
  `clone_threshold_observable_*`, and `first_sampled_clone_threshold_year`.
  Wild-type and mixed same-locus tests confirm these are per-clone cell
  thresholds, not variant-assay sensitivity or aggregate VAF detection.
  Threshold timing is documented as grid-sampled/censored, not exact crossing.
- Clone, VAF, and role summaries now expose finite log2 fold changes for
  positive initial/final states, linear fold-change nulls on overflow,
  underflow, or undefined zero denominators, and explicit statuses. A
  minimum-subnormal regression verifies finite strict JSON.
- Grid validation rejects non-finite quotients before rounding, and numeric
  conversion catches huge-integer overflow. API and CLI regressions verify
  `ValueError`/exit 2 rather than leaked tracebacks.
- Verification: 35 targeted tests pass; Ruff `check src tests` passes; the full
  suite and `python3 -B scripts/verify_hub.py` pass with 533 tests, 20 receipts,
  13 modality records, two vectors, and `web_bundle_status: ok`.
- Re-executed the expanded three-scenario demo twice to external temporary
  paths. Reports were byte-identical strict finite JSON, 356,098 bytes with
  SHA-256 `3670ab59c9dea64f218388ce33dc9ee59d4643c43911dd1ce50907017ddb0a0d`;
  all scenarios emitted 31 samples. A third invocation refused to overwrite
  `--out` with exit 2 and preserved the original bytes. The synthetic stress
  clone had linear fraction `0.0`, finite log fraction `-999.0`, and underflow
  flag `true` at year 1, then recovered to `0.7310585786300049` at year 2.
- `docs/CLONAL_DYNAMICS.md`, README, the regenerative-medicine guide, and the
  committed example now document linear underflow versus underlying log state,
  identity compatibility, clone-cell thresholds, fold statuses, and sampled
  timing. The fixed-population/no-clinical-risk boundaries and separation of
  permanent DNA editing from reversible or cosmetic models remain unchanged.

## 2026-12-15 wave 11 comparison follow-up: underflow-safe deltas (agent-run)

- Supersedes the prior review entry's comparison representation and verification
  without erasing it. Existing schema IDs and all earlier checkpoint tags remain
  unchanged.
- Added a shared comparison-delta helper used by every initial/final/max clone
  cell/VAF metric, every role metric, and final intended-clean/unintended-edit
  aggregate. Each metric now reports `linear_delta`, `status`, and `log2_ratio`.
  Ordinary operands retain arithmetic deltas with `defined`; if either operand
  underflowed, the linear delta is null with `underflowed_operand` rather than a
  misleading zero. Non-null log operands retain finite log2 ratios, while
  structural-zero operands produce null ratios.
- Added the exact reviewer regression: identical minimum-subnormal
  intended-clean and off-target clones with final growth -1000 versus -2000.
  Both linear final operands are zero, but clone, role, and aggregate deltas
  are null with `underflowed_operand`, and log2 ratios preserve
  -1000/ln(2), approximately -1442.695. Ordinary numeric-delta tests remain.
- Updated `comparison_basis`, report limitations, and
  `docs/CLONAL_DYNAMICS.md` to distinguish null underflowed linear deltas from
  log2 ratios and to prohibit interpreting null as no change.
- Verification: 36 targeted tests pass; Ruff `check src tests` passes; the full
  suite and `python3 -B scripts/verify_hub.py` pass with 534 tests, 20 receipts,
  13 modality records, two vectors, and `web_bundle_status: ok`.
- Re-executed the three-scenario demo twice to external temporary paths. Both
  reports were byte-identical strict finite JSON, 363,576 bytes with SHA-256
  `39821e3c273be0e90f10b1c176f1359c84ef3d79deedfa5bff224c9173fe9829`;
  every scenario emitted 31 samples. Clone, role, and aggregate comparison
  metrics exposed the same three-field structure. A third invocation refused
  `--out` overwrite with exit 2 and preserved the original bytes.

## 2026-12-15 wave 12: epigenetic-state sensitivity simulator (agent-run)

> Historical initial-wave record. Its output-budget, cumulative-AUC accumulation,
> nested-loader behavior, test count, and demo digest are superseded by the
> additive review-fix entry below; the original record and checkpoint remain
> unchanged for audit continuity.

- Added pure-stdlib `src/baseevidence/epigenetic_dynamics.py` with input schema
  `baseevidence-epigenetic-dynamics-input/1`, output schema
  `baseevidence-epigenetic-dynamics-simulation/1`, and the offline, CLI-only
  `basehub simulate-epigenetic-dynamics --scenario <JSON>` command with
  append-only `--out`. Six generic independent normalized state kinds remain
  separate; no youth/rejuvenation aggregate or surrogate-as-function inference
  is emitted.
- Implemented exact exponential relaxation and exact per-interval AUC for
  baseline drift, multiplicative environmental exposures, additive overlapping
  intervention rates, rate-weighted targets, maintenance pulses, and withdrawal.
  Complete per-state window mappings are required. Overlapping exposure
  setpoints must be identical; zero multipliers disable drift but not
  interventions, and zero intervention rates leave targets inert. Normalized
  equilibrium weights, `expm1`, finite-result guards, and strict JSON prevent
  non-finite output under extreme finite rates.
- Every scenario has identical ordered state definitions. Reports include active
  window IDs, per-state cumulative AUC, initial/final/min/max and raw deltas,
  integrated/time-averaged values, baseline-adjusted final/min/max/AUC deltas,
  and per-pulse raw state-shift retention. Raw retention is explicitly not
  causal efficacy and is distinct from baseline-adjusted AUC; zero denominators
  are null, and subnormal ratio overflow is null with an explicit status.
- Added `examples/epigenetic_dynamics_demo.json` with natural drift, one pulse
  plus withdrawal, the same pulse plus adverse exposure, and three maintenance
  pulses across chromatin, lineage, heterochromatin, repeat, and surrogate axes.
  The lineage target is a deliberate tradeoff. `docs/EPIGENETIC_DYNAMICS.md`
  documents equations, exact AUC, overlap/alignment, command, raw-retention
  semantics, `crisproff-nunez-2021` as motivation only, and all four regen
  evidence pillars. README, Regime C, and `docs/CLONAL_DYNAMICS.md` cross-link
  the separate composable models without changing clonal code or results.
- Verification: 31 targeted tests pass; full `ruff check src tests` passes;
  full unittest discovery and `python3 -B scripts/verify_hub.py` pass with 565
  tests, 20 receipts, 13 modality records, two vectors, and
  `web_bundle_status: ok`. Tests cover analytical values/AUC, withdrawal,
  overlaps, exposure rules, extreme rates, independent axes, raw retention,
  repeated pulses, comparisons, validation/caps, deterministic strict JSON,
  CLI/append-only behavior, and fine-versus-coarse aligned grids.
- External demo runs were byte-identical: 155,407-byte reports with SHA-256
  `d9d9ce97edf6bb5d960a4347c5cc0e073cbc9e8a639b10f224bae54969ffe30c`.
  Each of four scenarios emitted 25 samples; there were three baseline
  comparisons and 25 post-withdrawal records total (5 single pulse, 5 adverse
  exposure, 15 maintenance). A third invocation refused existing `--out` with
  exit 2 and preserved that digest.
- Synthetic single-pulse final values at year 24 were chromatin
  `0.4718547347683886`, lineage `0.5133662856705824`, heterochromatin
  `0.7857322325167967`, repeat `0.2729187757017089`, and surrogate
  `0.6777669628378898`; corresponding raw retention fractions were
  `0.6773742503307482`, `0.9808096872543105`, `0.5782850811198353`,
  `0.0013983037492410876`, and `0.9221255930311257`. Repeated maintenance ended
  at chromatin `0.3670146322263078`, lineage `0.42835923444594515`,
  heterochromatin `0.8555144431069533`, repeat `0.18638220298737188`, and
  surrogate `0.7685688797720294`. These are scenario arithmetic results, not
  biological effect estimates.
- No pinned studies, outcomes, plant records, receipts, clonal behavior,
  versions, releases, origin/main, or sibling repositories changed. The model
  supplies no donor, necropsy, chromatin, lineage, teratoma/dysplasia/tumor,
  post-withdrawal physiological-function, functional-durability, or clinical
  denominator or claim.

## 2026-12-15 wave 12 review fixes: output budgets, compensated AUC, nested JSON (agent-run)

- Supersedes the initial wave-12 verification and numerical-accumulation details
  above without erasing them. Original commit `b87b493` and annotated tag
  `checkpoint/wave12-epigenetic-dynamics-2026-12-15` remain preserved. Exact
  relaxation, interval AUC equations, scenario comparisons, raw-retention
  semantics, and scientific scope are unchanged.
- Added all-scenario preflight output budgets: 250,000 state samples, 100,000
  post-withdrawal records, 250,000 sampled active-ID references, and 20,000,000
  approximate sampled-active-ID JSON bytes. Every intervention/exposure
  contributes `end_step-start_step` ID references. Byte accounting uses escaped
  `json.dumps(id, ensure_ascii=True)` length plus four delimiter bytes per
  reference. Long Unicode IDs and many full-horizon windows fail before
  simulation with clear `ValueError` messages. Accepted reports expose used and
  limiting values under `output_budget`.
- Replaced naive cumulative-area `+=` with Neumaier compensated accumulation.
  Raw totals and compensation remain internal; emitted cumulative values use
  their sum with only last-bit clamping to `[0, elapsed_time]`, and final time
  averages are bounded to `[0,1]`. The 10,000-step constant-one/1,000-year
  regression now emits integrated area exactly `1000.0` and average `1.0`.
  A separate 10,000-step mixed drift/intervention/exposure scenario matches
  piecewise analytical values and totals at every window boundary.
- `load_epigenetic_dynamics_input` now catches `RecursionError` from `json.loads`
  and raises bounded `ValueError: epigenetic-dynamics input JSON nesting is too
  deep`. A 10,000-level nested-array fixture verifies both the loader error and
  CLI exit 2 without a traceback.
- Verification: 36 targeted tests pass; full `ruff check src tests` passes;
  full unittest discovery and `python3 -B scripts/verify_hub.py` pass with 570
  tests, 20 receipts, 13 modality records, two vectors, and
  `web_bundle_status: ok`. The five added regressions cover both active-ID
  budgets and metadata, 10,000-step constant AUC, long mixed analytical AUC,
  and nested loader/CLI failures.
- Re-executed the demo twice externally. Reports were byte-identical strict
  finite JSON, 155,784 bytes with SHA-256
  `dee03aed30538635692f4db305fb78a76411a7d61ff420690ef4fbbc62f9d719`.
  A third invocation refused existing `--out` with exit 2 and preserved that
  digest. All four scenarios' final state values are identical to the initial
  wave's arithmetic results. Demo `output_budget` is 500 state samples, 25
  post-withdrawal records, 23 sampled active-ID references, and 749 approximate
  active-ID JSON bytes.
- Residual limits: the 20 MB byte budget is an explicit estimate for repeated
  escaped IDs plus small delimiters, not a full serialized-report byte count;
  state samples, withdrawal records, steps, scenarios, states, and windows retain
  separate caps. The model remains abstract scenario arithmetic and supplies no
  empirical chromatin, lineage, donor, necropsy, tumor, physiological-function,
  durability, safety, or clinical denominator or claim. No pinned records,
  clonal behavior, version, release, origin/main, or sibling repository changed.

## 2026-12-15 wave 13 additive checkpoint intent: donor-aware epigenetic calibration

- Branch `wave/epigenetic-calibration-2026-12-15` starts from reviewed wave-12
  commit `9e50307969d5def16f87c24c0cdaa517ca8368c3`. This additive wave does
  not create or push a checkpoint tag; independent review and any tagging stay
  with the orchestrator. `origin/main`, versions, dependencies, pinned catalogs,
  receipts, vectors, keys, web bundles, and sibling repositories stay untouched.
- Add only the offline, pure-standard-library
  `calibrate-epigenetic-dynamics --dataset <JSON> [--out <PATH>]` path, its
  synthetic demo, focused tests, and linked documentation. Effective
  single-segment target/rate fits remain donor/series explicit, irregular-time
  capable, bounded, residual-reporting, and non-population; no intervention/drift
  decomposition or durability claim is allowed.
- A required independent evidence ledger fail-closes chromatin, lineage,
  oncogenic, tissue-function, and post-withdrawal durability gates. Missing
  direct evidence is `not_assessed`, weak evidence is `insufficient`, unknown
  denominators stay null, and synthetic equation recovery stays `synthetic_only`
  with all biological and clinical readiness claims blocked.
- Verification intent: focused adversarial tests, full Ruff/unittest/verify_hub,
  two byte-identical external demo reports, no-clobber preservation, strict
  finite JSON, and scientific-overclaim inspection before the scoped commit.
- Completion verification: 25 focused calibration tests and 595 full-suite tests
  pass; `ruff check src tests` and `python3 -B scripts/verify_hub.py` pass with
  20 receipts, 13 modality records, two vectors, and `web_bundle_status: ok`.
  Two fresh external reports were byte-identical strict finite JSON, 41,583
  bytes with SHA-256 `2e0ab77d9240b8090bedcffa10dda6d873b6528dc3b39231df3639379ac5ac80`.
  A third invocation refused existing `--out` with exit 2 and preserved that
  digest. Inspection confirmed synthetic exact recovery only, two independent
  donor labels rather than 24 donor claims, and every biological/clinical gate
  blocked. No real or external observational record was created or fetched.

## 2026-12-15 wave 13 calibration independent-review fixes

- Closed the synthetic provenance gate bypass: root or any synthetic axis now
  forces every empirical research-parameterization gate false, including an
  otherwise-complete measured ledger. Missing/weak statuses retain
  `not_assessed`/`insufficient` precedence; `synthetic_only` applies only to
  otherwise-sufficient evidence blocked by synthetic provenance.
- Relative RMSE overflow now serializes as `null` with `overflow` status and
  conservative inadequacy. Durability rejects attrition above the initial
  denominator, rebound above the final denominator, and final denominator plus
  attrition above the initial cohort with separate precise reasons. Plateau
  documentation now distinguishes pre-fit null-parameter degeneracy from
  post-fit limited exploratory parameters.
- Review verification: 32 focused calibration tests and 602 full-suite tests
  pass; Ruff and `python3 -B scripts/verify_hub.py` pass with 20 receipts, 13
  modality records, two vectors, and `web_bundle_status: ok`. Fresh external
  reports were byte-identical strict finite JSON, 42,486 bytes with SHA-256
  `94bd31967fdf8965cad04e39b8f8e2526574632b0ad33c08f954e257d85cd6a1`.
  No-clobber preserved that digest. All five demo evidence statuses are
  `not_assessed`, every empirical gate is false, and biological/clinical claims
  remain blocked. No checkpoint tag, push, or `origin/main` change was made.

## 2026-12-16 wave 14: regional pigmentation dynamics (agent-run)

- Branch `wave/pigmentation-dynamics-2026-12-16` starts from reviewed wave-13
  commit `a02e1d9db26c22beede75e41d8bc05e719d10256`. Added pure-stdlib
  `src/baseevidence/pigmentation_dynamics.py`, input schema
  `baseevidence-pigmentation-dynamics-input/1`, output schema
  `baseevidence-pigmentation-dynamics-simulation/1`, and offline CLI-only
  `basehub simulate-pigmentation-dynamics --scenario <JSON> [--out <PATH>]`
  with strict finite bounded JSON and atomic append-only output.
- Regional normalized signaling uses exact piecewise-constant relaxation with
  baseline return to zero, UV-driven terms, independent hypothetical
  interventions, additive overlapping rates, rate-weighted targets, and exact
  signaling/UV-input AUC. Old pigment clears independently by exact exponential.
  New pigment uses exact interval-mean signaling as a declared constant driver
  with separate production/clearance and exact equilibrium/transition/AUC;
  this is not a continuously coupled time-varying ODE or Euler integration.
- Static region/locus intended-clean, bystander, off-target, pre-existing-clone
  direct cell fractions remain distinct from bulk allele fractions and have no
  automatic signaling/pigment edge. Missing/unevaluable values stay null.
  Reports preserve full regional trajectories, separate old/new indices,
  arithmetic `pool_index_sum`, zero-denominator-null `old_fraction`, regional
  ranges, missing coverage, raw withdrawal states, and identity-checked
  baseline-minus-scenario deltas. The deliberately altered fourth demo case
  returns `incompatible_region_definitions` and null numeric deltas.
- Added `examples/pigmentation_dynamics_demo.json` with visibly synthetic
  no-UV baseline, UV pulse/withdrawal, UV plus reversible signaling inhibition,
  and uneven static coverage/regional parameters. Added equations, exact AUC,
  interval-mean coupling semantics, spatial and old/new boundaries, evidence
  requirements, and nonclaims in `docs/PIGMENTATION_DYNAMICS.md`; linked the
  README, iris skin-vs-iris boundary, regenerative-medicine safety guide, and
  this continuation record without editing sibling repositories.
- Independent editing/spatial, exposure/phenotype, and oncogenic evidence gates
  fail closed. The oncogenic rubric retains complete enrolled/dosed/surviving/
  early-death/necropsied/excluded accounting, matched controls,
  wavelength-resolved UV details, follow-up, blinded site-specific pathology,
  and positive initial/final denominators. Synthetic/model output never passes
  empirical gates; measured evidence completeness is not oncogenic safety.
  Shade/fading, SPF, UV->CPD/mutation, melanoma/clinical risk, human cosmetic
  efficacy, clinical readiness, genotype coupling, spatial uniformity, and
  post-withdrawal cosmetic durability remain explicitly unestablished.
- Verification: 31 focused tests and 633 full-suite tests pass;
  `uvx ruff check src tests` and `python3 -B scripts/verify_hub.py` pass with
  20 receipts, 13 modality records, two vectors, and `web_bundle_status: ok`.
  Tests cover independent analytic transitions/AUC, 10,000-step compensated
  accumulation, overlaps, extreme finite rates, withdrawal, null fractions,
  spatial spread, static-genotype independence, identity failures, evidence
  rubrics, strict/deep JSON, CLI help/validation/no-clobber/determinism, and
  actual output-size limits.
- Two external demo reports were byte-identical strict finite JSON, 168,744
  bytes with SHA-256 `d35dce1305899b72f76843f355cd72a7223d08b43d2b96ab1e07744df9ab4a4e`.
  A third invocation refused existing `--out` with exit 2 and preserved that
  digest. Inspection confirmed bounded states, null zero-denominator old
  fractions, all demo evidence gates `not_assessed`, every biological/clinical
  claim gate blocked, and no cancer-risk multiplier. No checkpoint tag, push,
  version/dependency/package, pinned evidence/receipt/vector/key/web bundle,
  sibling repository, or `origin/main` change was made; independent review and
  checkpointing remain with the orchestrator.

## 2026-12-16 wave-14 review fix: tiny-duration combined rates

- Independent review of `6b41bc3` identified premature signaling and new-pool
  equilibration when `maximum * scaled_rate` overflowed before multiplication
  by a tiny duration. Both paths now compute
  `(maximum * interval_duration) * scaled_rate` directly, derive decay and the
  integrated fraction from that exponent, and retain explicit zero/infinite
  limits without materializing total rate or changing the declared model.
- Added independent `lambda*duration = 2` regressions for two overlapping
  signaling rates and for constant-signaling new-pool production/clearance at
  duration `1e-308`. Both corrected paths emit transition
  `0.43233235838169365` and positive finite subnormal AUC
  `2.83833820809153e-309`; ordinary transitions/AUC, unit-duration
  infinite-exponent behavior, zero rates, and long-grid accumulation remain
  covered. Documentation records the exponent-order semantics.
- Review-fix verification: 33 focused tests and 635 full-suite tests pass;
  `uvx ruff check src tests` and `python3 -B scripts/verify_hub.py` pass with
  20 receipts, 13 modality records, two vectors, and `web_bundle_status: ok`.
- Fresh demo reports remained byte-identical strict finite JSON, 168,744 bytes
  with unchanged SHA-256
  `d35dce1305899b72f76843f355cd72a7223d08b43d2b96ab1e07744df9ab4a4e`.
  No-clobber preserved that digest. No tag, push, checkpoint, sibling repository,
  or `origin/main` change was made.

## 2026-12-16 wave 15: spatial clonal dynamics (agent-run)

- Branch `wave/spatial-clonal-dynamics-2026-12-16` starts from clean commit
  `61f7f192acaa0ad010d6ef7ffe4aad39c82e468e`. Added pure-standard-library
  `src/baseevidence/spatial_clonal_dynamics.py`, strict input schema
  `baseevidence-spatial-clonal-input/1`, deterministic output schema
  `baseevidence-spatial-clonal-simulation/1`, and offline CLI-only
  `basehub simulate-spatial-clonal-dynamics --scenario <JSON> [--out <PATH>]`
  with exclusive append-only output. Existing clonal code and pinned data were
  not modified.
- The normalized global-mass model applies exact region-and-clone exposure
  replicator selection with global log-sum-exp normalization, then synchronous
  conservative directed movement per clone using exact retention/outgoing
  exponentials and rate splits. It is documented first-order operator
  splitting, not a coupled spatial ODE. Finite logs, subnormal movement
  handling, and underflow flags distinguish positive states from structural
  zero.
- Samples report active exposure/movement windows separately, regional totals,
  regional/global mass and VAF, all six roles, intended/unintended aggregates,
  evaluated/unevaluated surveillance partitions, detected lower bounds,
  unresolved upper bounds, threshold-positive regions, and unevaluated
  regions. Initial/final/max summaries, grid-censored detection times, and
  identity/region/surveillance-gated final baseline comparisons retain log2
  ratios and underflow-null linear deltas without region averaging.
- Added `examples/spatial_clonal_dynamics_demo.json` with visibly synthetic
  no-edit, region-specific edit/off-target immobile unequal-surveillance, and
  matching directed-movement scenarios. Added equations, schema, surveillance
  semantics, comparisons, commands, static fail-closed claims, and limitations
  in `docs/SPATIAL_CLONAL_DYNAMICS.md`; linked the existing clonal guide,
  regenerative-medicine quick commands/safety boundary, and README.
- Verification: 28 focused tests and 663 full-suite tests pass;
  `uvx ruff check src tests` and `python3 -B scripts/verify_hub.py` pass with
  20 receipts, 13 modality records, two vectors, and `web_bundle_status: ok`.
  Tests include independent analytic selection, directed hand calculations,
  bidirectional refinement toward the continuous two-state solution,
  conservation, zero clones, overlap, tiny-rate log preservation, strict
  extreme JSON, VAF/roles, surveillance bounds, threshold timing,
  compatibility failures, deterministic replay, malformed input, and CLI
  stdout/no-clobber behavior. The 36 legacy clonal tests also pass.
- All spatial-delivery/editing, clone-movement, tissue-function, oncogenic,
  and clinical-readiness claims remain `not_assessed` with
  `claim_supported: false`. No absolute counts, geometry/distance, mutation,
  immunity, lineage/epigenetic/pigment coupling, tissue function, malignant
  conversion, neoplasia, metastasis, clinical risk, assay sensitivity, or true
  spatial extent is inferred. No tag, push, commit, version/release change,
  pinned-data change, sibling-repository change, or `origin/main` change was
  made; files remain uncommitted for orchestrator review.

## 2026-12-16 wave-15 independent-audit remediation (agent-run)

- Added `MAX_REPORT_BYTES = 64,000,000` with incremental bounded
  `JSONEncoder.iterencode` output, plus preflight budgets of 250,000 sampled
  active-ID references and 4,000,000 active-ID characters across all region
  exposures, clone movements, samples, and scenarios. The 64-by-200-character
  by-10,000-step review case now fails analytically before sample or giant
  string allocation. `resource_usage` reports actual counts and limits.
- Overlapping exposure multipliers now compose by compensated log summation;
  zero growth and any zero multiplier short-circuit, tiny nonzero growth is
  preserved, and effective exponents beyond the finite float range fail with a
  clear `ValueError`. The 52-overlap `1e-320 * (1e6)**52 = 1e-8` regression
  passes without an overflowing intermediate product.
- Surveillance components are computed first, then a documented roundoff-only
  guard clamps lower logs to no more than true global logs and upper logs to no
  less than true global logs before deriving linear values and underflow flags.
  Two independent one-ulp upper-bound inversion reproductions and seeded
  mixed-coverage/threshold/underflow invariants pass. Threshold equality uses a
  `1e-12` absolute log tolerance; zero thresholds detect every positive covered
  clone but not structural zero. Exact threshold-map mismatches now return
  `incompatible_detection_thresholds`, mismatched region IDs, and null deltas.
- Input loading reads at most `MAX_INPUT_BYTES + 1` bytes and converts deep JSON
  recursion to `ValueError("JSON nesting is too deep")`; oversized and deep CLI
  errors are controlled. Added multi-clone three-region fan-in/fan-out
  conservation with unequal post-selection masses and overlapping movement,
  plus tiny-rate multi-source/multi-destination positive-log regressions.
- Updated `docs/SPATIAL_CLONAL_DYNAMICS.md` and focused tests for all review
  findings. Verification: 42 focused spatial tests and 36 legacy clonal tests
  pass; the full suite now has 677 passing tests; `uvx ruff check src tests` and
  `python3 -B scripts/verify_hub.py` pass with 20 receipts, 13 modality records,
  two vectors, and `web_bundle_status: ok`. The committed three-scenario demo
  remains deterministic strict finite JSON below the serialized cap. No commit,
  push, tag, pinned-data change, legacy-module change, or `origin/main` change
  was made; the wave remains uncommitted.

## 2026-12-16 wave 16: cross-model safety evidence ledger (agent-run)

- Branch `wave/cross-model-safety-ledger-2026-12-16` started from clean commit
  `2691686a14255034d393639b259a1d77e398de1a`. Added pure-standard-library
  `src/baseevidence/cross_model_safety_ledger.py` and offline CLI-only
  `basehub compose-safety-evidence-ledger --request <JSON> [--out <PATH>]`.
  Input schema is `baseevidence-cross-model-safety-ledger-input/1`; output is
  `baseevidence-cross-model-safety-ledger/1`. Existing simulator/calibrator
  code, pinned evidence, replay behavior, sibling repositories, and `origin/main`
  were not changed.
- The read-only composer accepts exact versions of all five existing report
  schemas, verifies per-report raw bytes/SHA-256 and request-directory/symlink
  containment, rejects malformed native evidence/gates, inventories native
  identifiers/scopes/claims, and emits bounded deterministic sorted strict JSON
  with exclusive no-clobber output. It never invokes simulation/calibration,
  couples states, transfers parameters, pools metrics or biological
  denominators, averages conflicts, authenticates scope labels, or computes a
  safety/readiness score.
- Pairwise compatibilities retain clonal/spatial mass, regional/global VAF,
  bulk-AF/direct-cell, surveillance/sensitivity/pigment-coverage,
  effective-fit/simulator, three withdrawal, pigment/appearance/function,
  UV/damage/cancer, and skin/iris boundaries. Conjunctive coverage records
  retain exact region/locus/axis gaps and native statuses. Same-scope duplicate
  evidence produces unresolved contradictory or ambiguous conflicts; no source
  winner is selected. Research completeness can at most reach
  `eligible_for_scoped_human_review`; biological/clinical claims always remain
  unsupported, including complete measured-looking oncogenic evidence.
- Added compact visibly synthetic byte-pinned artifacts and request under
  `examples/cross_model_safety_ledger/`, schema/rules/nonclaims/resource bounds
  in `docs/CROSS_MODEL_SAFETY_LEDGER.md`, CLI help and README command, additive
  regenerative-medicine and iris application boundaries, and 24 focused tests
  in `tests/test_cross_model_safety_ledger.py`. Declared measured-looking test
  fixtures are explicitly TEST-ONLY, synthetic, and unverified.
- Verification: 24 focused tests and 701 full-suite tests pass;
  `uvx ruff check src tests` passes; `python3 -B scripts/verify_hub.py` passes
  with 20 receipts, 13 modality records, two vectors, and
  `web_bundle_status: ok`. Two real CLI demo outputs were byte-identical at
  124,111 bytes with SHA-256
  `f2516deae8adfe23257d8ad560ebc1fe4a30b5f6b38f900e814cace5b31c65eb`;
  stdout matched the files, strict-finite JSON parsed, the existing-output
  retry exited 2 without clobbering, and every source digest was unchanged.
- The synthetic demo has five sources, ten pairwise incompatibilities, 13
  coverage records, no conflicts, 22 machine-readable nonclaims, synthetic and
  missing coverage, a research claim blocked by incompatible models, and a
  biological/clinical claim blocked by the native nonclaim boundary. All
  readiness flags and intervention authorization remain false. No tag, push,
  checkpoint manifest, release, pinned-data change, or `origin/main` change was
  made.

## 2026-12-16 wave-16 independent-audit remediation (agent-run)

- Remediated all six independent findings on
  `wave/cross-model-safety-ledger-2026-12-16` without changing simulator or
  calibrator semantics. Requested pigmentation region/locus occurrences now
  fail closed for every `not_assessed`, `synthetic_declared`, `unevaluable`,
  insufficient, or other non-measured status even when the domain gate is
  measured-complete. Mixed occurrences within one source and across duplicate
  sources retain native statuses and precise blocking codes.
- Calibration ingestion now cross-checks native provenance/status against fit
  inventory, series/donor counts and summaries, per-axis support and blocking
  reasons, input-summary mirrors, evidence gates, biological-calibration
  reasons/interpretation, `biologically_calibrated`, and readiness mirrors.
  Native valid exploratory reports with adequate support remain accepted;
  contradictory synthetic/insufficient/exploratory combinations fail closed.
  Native gate and claim comparisons recursively require exact JSON types, so
  numeric `0`, `1`, `0.0`, and `1.0` never masquerade as booleans.
- Pairwise numerical incompatibilities remain complete audit records but no
  longer block research completeness by themselves. Actual scope, gap,
  duplicate, per-ID, and conflict failures still block. Independently
  measured-complete calibration-oncogenic plus pigmentation-oncogenic research
  coverage now reaches only `eligible_for_scoped_human_review`; the matching
  biological/clinical claim remains unsupported and all readiness flags false.
- Hardened source opening with pre-open versus `fstat` device/inode equality,
  including a deterministic symlink-swap regression. Replaced colon-concatenated
  compatibility IDs with SHA-256 digests of canonical JSON source-ID pairs and
  added explicit uniqueness checks plus collision regressions.
- Expanded focused coverage to 32 tests, including genuinely measured-complete
  pigmentation per-ID fixtures, mixed duplicates, adversarial calibration
  combinations, native boolean numeric lookalikes, symlink swap, colon-ID
  collision, and positive multi-source review eligibility. Verification: 32
  focused tests and 709 full-suite tests pass; `uvx ruff check src tests` passes;
  `python3 -B scripts/verify_hub.py` passes with 20 receipts, 13 modality
  records, two vectors, and `web_bundle_status: ok`.
- Regenerated two real CLI demos byte-identically at 124,671 bytes with SHA-256
  `686785ac13b7a258532798fdd131ebd3242007e1510fd1c77c864108762d873d`.
  Stdout matched the files, strict-finite JSON parsed, existing-output retry
  exited 2 without clobbering, and source digests were unchanged. The synthetic
  research demo now blocks specifically as `blocked_synthetic`; biological
  claims and all readiness/nonclaim boundaries remain blocked. Explicit probes
  confirmed region/locus `not_assessed` -> `blocked_missing` and
  `synthetic_declared` -> `blocked_synthetic` despite measured-complete domain
  gates. The positive multi-source probe returned two measured-complete
  coverages per claim, research `eligible_for_scoped_human_review`, biological
  `blocked_biological_or_clinical_nonclaim`, and no oncogenic-safety inference.
  No push, tag, checkpoint manifest, sibling-repository change, or
  `origin/main` change was made.

## 2026-12-16 wave-16 duplicate-classification regression fix (agent-run)

- Removed caller `source_id` from the per-source native evidence signature while
  retaining the outer per-source grouping. Byte-identical measured pigmentation
  declarations with the same scope and exact requested measured region now
  correctly produce `blocked_ambiguous` plus
  `ambiguous_duplicate_source_coverage`, rather than a contradictory conflict.
- The existing mixed measured/synthetic regression still produces an unresolved
  contradictory conflict and retains the more specific
  `native_identifier_synthetic` block. Added an exact-ID, byte-identical,
  `measured_declared` duplicate regression alongside that mixed-occurrence
  coverage. Documentation already stated this contract and required no rewrite.
- Verification: 33 focused tests and 710 full-suite tests pass;
  `uvx ruff check src tests` passes; `python3 -B scripts/verify_hub.py` passes
  with 20 receipts, 13 modality records, two vectors, and
  `web_bundle_status: ok`. Two real CLI demos remained byte-identical at
  124,671 bytes with SHA-256
  `686785ac13b7a258532798fdd131ebd3242007e1510fd1c77c864108762d873d`;
  strict-finite JSON parsed and the existing-output retry exited 2 without
  clobbering. No push, tag, checkpoint manifest, sibling-repository change, or
  `origin/main` change was made.

## 2026-12-16 wave-17 clonal/spatial empirical evidence intake (agent-run)

- Added `basehub assess-clonal-evidence --dataset <JSON> [--out <PATH>]` with
  strict `baseevidence-clonal-spatial-empirical-input/1` validation and canonical
  `baseevidence-clonal-spatial-empirical/1` output. The standard-library-only
  intake retains declared independent-unit direct clone counts, regional and
  unit cell partitions, assay/source directness, native LOD text and other
  native measurements, row-derived oncogenic pathology and cohort accounting,
  tissue-function outcomes, and post-withdrawal durability. Arrays are sorted,
  unknown values remain null, and missing regions/clones/measurements remain
  explicit gaps rather than zero.
- Regional sample-only LOD bookkeeping is exactly `min(N,U+L-1)` for direct
  measured zero counts with positive known N, known U, and integer L >= 1.
  Complete all-required zero regional sets use
  `min(unit_total,unit_unresolved+sum(region L-1))`; regressions assert 109 for
  N=1000/U=100/L=10 and 113 after adding N=500/U=0/L=5. L=1 and even a zero
  computed bound never establish absence. Detected, non-direct, missing LOD,
  unresolved/total, required region/clone, unknown count, and zero-sample states
  emit explicit null-bound statuses. These are not prevalence, probability,
  confidence intervals, sensitivity, spatial extent, or simulator bounds.
- The five native gates distinguish not-assessed, insufficient, synthetic-only,
  inferred-only, and measured-complete research evidence. Timepoints never
  increase independent-unit n; synthetic/model inference never becomes measured
  sensitivity. Overall research completeness alone can pass for a TEST-ONLY
  declared measured-looking fixture. True spatial extent, oncogenic safety,
  tissue restoration, durable function, clinical safety/efficacy/readiness,
  population prevalence, and simulator-promotion flags remain false with stable
  machine-readable nonclaims.
- Added fail-closed `_adapt_clonal_spatial_empirical` support for all five
  empirical domains. Exact scope labels remain declared/unverified. The native
  validator revalidates emitted identities, directness, partitions, cohort
  conservation, LOD bounds, summaries, gates, claims, and readiness mirrors
  without invoking the assessor or simulators. It rejects forged statuses,
  counts, bounds, directness, gates, readiness, and boolean lookalikes.
  `composition.empirical_assessments_rerun` is false; inferred evidence maps to
  `blocked_unevaluable`, synthetic evidence to `blocked_synthetic`, exact region
  gaps persist, and duplicate complete sources remain ambiguous/contradictory.
  Complete measured-looking research coverage is review-eligible only; clinical
  and intervention claims remain blocked.
- Added the visibly synthetic `examples/clonal_spatial_empirical_demo.json`,
  compact emitted `examples/cross_model_safety_ledger/clonal_spatial_empirical.json`,
  and exact request byte/SHA pin plus five empirical requirements. Added
  `docs/CLONAL_SPATIAL_EMPIRICAL.md` and updated the ledger, clonal/spatial,
  regenerative-medicine, README, and command/nonclaim guidance. No real measured
  data, owner wet-lab work, scientific validation, or clinical claim is implied.
- Verification: 16 focused empirical tests and 40 focused ledger tests (56
  total) pass; all 733 repository tests pass; the required five-file Ruff command
  passes; `python3 -B scripts/verify_hub.py` passes with 20 receipts, 13 modality
  records, two vectors, and `web_bundle_status: ok`. Two scratch empirical demos,
  their stdout, and the checked-in compact report were byte-identical at 35,341
  bytes with SHA-256
  `6e9230748d3db0c28d1f4c43f1a63995d23b01fdf024779fdad16a0ae5d3eeb0`;
  strict-finite parsing and exact request pins passed, and existing-output
  retries exited 2 without clobbering. Two updated ledger demos were likewise
  byte-identical at 211,403 bytes with SHA-256
  `fcb7eaf8ba17c8a67a5f33f3dfdbe0e8b7f8f53c33b82d225e03db105e2b8564`.
  No push, tag, checkpoint manifest, sibling-repository change, pinned external
  catalog/receipt/vector/web change, or `origin/main` change was made.

## 2026-12-16 wave-17 independent-audit remediation (agent-run)

- Oncogenic rows now require exactly one terminal disposition among surviving,
  early death, and excluded; overlaps and fully known unclassified rows are
  rejected, while partial/null states remain insufficient. Necropsy cannot agree
  with exclusion. New row-derived `dosed_and_necropsied`,
  non-excluded-dosed, and treated final denominators prevent comparator
  necropsies from replacing treated pathology. Every non-excluded dosed animal
  needs final necropsy/pathology. Regressions cover surviving+early-death
  overlap, all-false unclassified rows, four dosed with only two necropsied,
  disjoint treated/comparator coverage, and incomplete null states.
- Durability timestamps no longer count as assessments by themselves. Per-unit
  and aggregate accounting separates timestamp, nonnull assessed, and unknown
  functional measurements; final denominators require nonnull final function,
  two assessed measurements per completer, and known rebound. Null outcomes,
  unknown rebound, overlap, and unclassified rows block. Properly declared
  attrition/exclusion makes rebound null `not_applicable`; two completers plus
  one fully accounted attrited unit passes without enabling durability or any
  clinical claim.
- Tissue-function terminal categories are explicitly disjoint final-assessed,
  attrited, or excluded. Attrited+excluded overlap and null-final unclassified
  rows block even when independent aggregate counts cancel arithmetically.
- Execution flags now tell the truth: simulator models and public assessment
  entrypoints are not invoked, while
  `empirical_assessments_recomputed_for_native_validation` is true because the
  native validator calls the private `_build_report`. Mocks assert one private
  recomputation, no public wrapper call, and no simulator invocation. The old
  misleading `empirical_assessments_rerun: false` flag was removed.
- Oversized integer durations are normalized to `ValueError`, and
  `other_measurements` is validated as an array before iteration. Real CLI
  regressions require exit 2, empty stdout, no traceback, and no output for
  `10**400` and `other_measurements: null`.
- Verification: 21 focused empirical tests and 40 focused ledger tests (61
  total) pass; all 738 repository tests pass; the required Ruff command passes;
  `python3 -B scripts/verify_hub.py` passes with 20 receipts, 13 modality
  records, two vectors, and `web_bundle_status: ok`. Exact 109/113 sample-only
  formulas, direct-vs-model separation, simulator replay, and clinical
  nonclaims are preserved. Two empirical demos, their stdout, and the compact
  checked-in report were byte-identical at 36,703 bytes with SHA-256
  `f82108b4c621b5702226181640dae464236b5a219598bcc72e7125a0ba51dc08`;
  the request pin was updated accordingly. Two ledger demos were byte-identical
  at 213,331 bytes with SHA-256
  `ee91631f935e47c2722877b3bdfe7467bc09ecea72c13449d78aa2d02de358ac`.
  Both output kinds passed strict-finite parse, byte comparison, SHA-256, and
  no-clobber checks. No push, tag, checkpoint manifest, sibling-repository
  change, pinned external catalog/receipt/vector/web change, or `origin/main`
  change was made.

## 2026-12-16 wave 18: chromatin/multi-omic empirical evidence intake, independent-audit closure, and checkpoint (agent-run)

- Branch `wave/chromatin-multiomic-empirical-2026-12-16` started from reviewed
  baseline `585ef755316823cdb01954b709466722ccd2f8ce`. The independently
  reviewed implementation head is `88c20ce34187b557df3215773e6d76e23368da81`.
  Added deterministic, offline, standard-library-only
  `basehub assess-chromatin-evidence --dataset <JSON> [--out <PATH>]` with exact
  input schema `baseevidence-chromatin-multiomic-empirical-input/1` and canonical
  output schema `baseevidence-chromatin-multiomic-empirical/1`. The bounded
  strict-finite JSON reader, native time/value/unit preservation, null-as-unknown
  semantics, graph/resource budgets, exclusive no-clobber writer, sorted strict
  JSON output, compact machine-readable nonclaims, and private native report
  revalidation are documented in `docs/CHROMATIN_MULTIOMIC_EMPIRICAL.md`.
- Seven separate native domains are inventoried without a composite safety score:
  `chromatin_multiomic_empirical.chromatin_state`,
  `off_target_chromatin_changes`, `transcriptional_translational_effects`,
  `lineage_specificity`, `oncogenic_outcomes`, `tissue_function`, and
  `post_withdrawal_durability`. Chromatin gates require baseline/intervention/
  post-withdrawal measurements, ATAC/snATAC QC, somatic/pluripotency enhancer and
  H3K9me3/H3K27me3/LAD/LINE-1-ERV roles, matched mock/vehicle and failed-
  reprogramming or catalytically inactive controls, and composition handling.
  Off-target gates require a separate locus registry and direct coverage; on-
  target and sequence-only evidence cannot substitute. RNA and translation/
  protein are separate subgates requiring common-PU or valid within-unit links.
  Lineage gates retain terminal effectors, exogenous/endogenous pluripotency,
  off-lineage/dedifferentiated fractions, karyotype/CNV/aneuploidy and TP53/
  oncogene clonal-selection denominators independent of functional outcomes.
- Only independent biological units contribute n, and every contributing unit
  must itself have measured provenance compatible with direct observations.
  Aliquots, libraries, constructs, nuclei, wells, timepoints, longitudinal series
  and technical replicates never increment n. Parallel arms require disjoint
  allocation; paired arms share units without doubling n. Complete accounting
  requires at least two measured-provenance independent units per required arm,
  never n=2 pooled or a comparator label alone. Batch confounding is checked for
  every treated-arm x comparator-arm x batch-role tuple, and matched culture
  batches cannot cancel sequencing or another confounded role. QC kinds accept
  only their permissible native assay kinds. Off-target and transcription
  comparators are mock/vehicle/matched controls; hazard arms cannot substitute.
- Oncogenic accounting requires exact `(unit_id, arm_id)` equality between
  structured allocation and ITT rows, parallel-disjoint terminal cohorts,
  dosed/surviving/early-death/necropsied/excluded consistency, early-death
  retention, positive exposure/follow-up, and complete final blinded multi-organ
  pathology for every applicable non-excluded required treated/comparator/hazard
  animal regardless of dosing, with per-arm denominators. Properly inapplicable
  excluded pathology does not block when enough other covered units remain.
  Function requires prespecified native physiology, nonnull baseline/final values
  within exposure/follow-up, final coverage at the declared final horizon,
  matched observations, and disjoint final/attrition/exclusion categories.
  Durability requires exact endpoint identity, positive declared washout after
  the function final horizon, every prespecified time, distinct direct measured
  timestamps, at least two nonnull measurements per completer, and actual final-
  horizon coverage. Early points cannot imply durability. Nonresponse with
  rebound/loss is contradictory; valid nonresponse, rebound/loss and inapplicable
  attrition/exclusion classifications remain explicit research accounting only.
- The cross-model safety ledger adapter accepts the exact native schema and
  privately revalidates report bytes and every native registry, unit/arm link,
  directness flag, QC declaration, multi-omic pairing, cohort summary, gate,
  nonclaim and readiness mirror. It supports exact `feature_ids`, `cell_type_ids`
  and `perturbation_ids` without overloading `axis_ids`, retains compact native
  snapshots and independent-unit statuses, and preserves
  `simulation_models_rerun=false`, `calibration_rerun=false`,
  `public_assessment_entrypoints_invoked=false`, and
  `empirical_assessments_recomputed_for_native_validation=true`. No parameter
  transfer, metric pooling, state coupling, averaging, conflict winner or
  composite readiness is authorized. Canonical registries sort by explicit
  primary identities, including perturbation units by `perturbation_unit_id`, so
  object-key permutation, recursive reorder and sorted JSON round trips preserve
  exact native and composed bytes.
- Wave 17 regressions remain fixed: mixed synthetic/derived occurrences now block
  regional sampling with consistent status and boolean, and early clonal
  durability measurements no longer satisfy the declared final horizon. The
  legacy compact clonal report remains 36,703 bytes with SHA-256
  `f82108b4c621b5702226181640dae464236b5a219598bcc72e7125a0ba51dc08`; the
  original composed ledger remains 213,331 bytes with SHA-256
  `ee91631f935e47c2722877b3bdfe7467bc09ecea72c13449d78aa2d02de358ac`.
- Independent audit remediation was exhaustive. The initial twelve findings
  covered (1) independent-unit provenance propagation, (2) exact oncology
  allocation and non-dosed/comparator pathology, (3) required schedules,
  follow-up windows and positive washout, (4) QC-to-assay compatibility,
  (5) pairwise treated/comparator batch confounding, (6) nonresponse/rebound/loss
  contradictions, (7) domain-specific comparator substitution, (8) valid
  exclusions and actionable blockers, (9) parallel-only oncology instead of an
  unsatisfiable paired schema, (10) malformed identifier/container fail-closed
  behavior, (11) pre-materialization graph budgets, and (12) paired terminal-row
  canonical ordering. A final canonical perturbation-unit registry-ordering
  blocker was then fixed with lexically divergent identities, valid-exclusion
  in-memory and serialized JSON round trips, PU object-key permutations,
  recursive reorder, and exact-byte ledger composition. The independent closure
  reviewer explicitly reports no material findings; final independent review is
  clean.
- Final verification: `uvx ruff check src tests` passes; 102 focused tests pass;
  all 779 repository tests pass under
  `PYTHONPATH=src python3 -B -m unittest discover -s tests -v`;
  `python3 -B scripts/verify_hub.py` also runs 779 passing tests and verifies 20
  receipts, 13 modality records, two vectors, and `web_bundle_status: ok`.
  Changed-file and staged secrets scans are clean. Native and composed demos each
  replay twice with identical stdout/file bytes, recursive input/key reordering
  is byte-identical, valid-exclusion ledger composition is byte-identical, and
  direct no-clobber retries exit 2 with empty stdout while preserving outputs.
- Final artifact pins: synthetic input SHA-256
  `d23a7f349ea65af7df6c9626f947fa5f8b4ad2673b3b836a1108e0aef33878fb`;
  separate request SHA-256
  `d365587a2a8fa240dd2e9c36052e2163c3696169dbeba3fceb47d1f69e148436`;
  native report 49,699 bytes, SHA-256
  `108f9eacf549265d397b01bd831f9b18761bae2712e240443c707f4f99f687ab`;
  composed chromatin ledger 86,367 bytes, SHA-256
  `69ed6d5f8eb50e6d0641c3f4f6d567fcb983a98d7eace7597c4796166f26b162`.
  Checked-in examples are visibly synthetic/test-only and do not satisfy measured
  gates. Declared measured-looking fixtures are TEST-ONLY and unverified;
  complete-looking research accounting reaches at most
  `eligible_for_scoped_human_review`. It never authenticates provenance or
  establishes chromatin fidelity, off-target-free status or safety, lineage
  specificity, oncogenic safety, function restoration, durable function,
  rejuvenation, population effects, clinical safety/efficacy/readiness, or
  intervention authorization. All biological/clinical readiness flags remain
  false.
- Checkpoint `checkpoint/wave18-chromatin-multiomic-empirical-review-fixes-2026-12-16`
  records this reviewed history on the wave branch only. No sibling repository,
  pinned external catalog/receipt/vector/web bundle, PR, release, main merge, or
  `origin/main` change is included; `origin/main` remains
  `4e74ef6ac5e09f4a900bd1d0cf8004ae190bebf8`.

## 2026-12-16 wave 19: organismal-function empirical evidence intake, audit closure, and local verification (agent-run)

- Branch `wave/organismal-function-empirical-2026-12-16` started from reviewed
  baseline `e22e9e3077acec9281f3f9464942b6d3e54f29e5`. Added deterministic,
  offline, standard-library-only `basehub assess-organismal-function-evidence
  --dataset <JSON> [--out <PATH>]` with exact input schema
  `baseevidence-organismal-function-empirical-input/1` and canonical output
  schema `baseevidence-organismal-function-empirical/1`. The strict finite
  bounded JSON reader, canonical sorted output, exclusive no-clobber writer,
  resource ceilings, native unit/value provenance, null-as-unknown semantics,
  seven independent gates, and machine-readable blockers/nonclaims are
  documented in `docs/ORGANISMAL_FUNCTION_EMPIRICAL.md`.
- Seven separate native domains are inventoried without a proxy substitution,
  cross-domain offset, or composite function score:
  `organismal_function_empirical.neuromuscular_function`,
  `cardiopulmonary_reserve`, `metabolic_homeostasis`, `immune_competence`,
  `neurocognitive_function`, `adverse_outcomes`, and
  `post_withdrawal_durability`. Direct functional endpoint roles and
  domain-specific assays/QC reject muscle mass, resting biomarkers, gene
  expression, epigenetic age, molecular/pathway, cell counts, cytokines,
  histology, perfusion, patency, editing efficiency, clock shifts, ex vivo
  cytolysis, delivery markers, exploratory behavior, and other surrogates.
  Functional outcomes require declared effect direction and declared-or-null
  research threshold; baseline/intervention/withdrawal/final schedules must
  reconcile exactly, and `final_required_horizon == follow_up_duration_time_units`.
- Only independent biological units contribute n. Units carry structured
  `sex`, `strain_id`, `model_class`, and `age_cohort_class`; unknown/mixed or
  logically inconsistent metadata fails closed while separate matched model/age
  strata remain permitted (including progeroid plus chronological aged-adult).
  Functional and durability cohorts require exact matched four-field strata
  across treated and age-matched negative comparator arms, at least two
  measured units per arm/stratum, and at least two eligible final or
  post-withdrawal completers per treated and matched negative arm in every
  required stratum. Baseline-only attrited/excluded/terminal units remain in
  initial denominators but never count as completers; per-stratum initial/
  final/completer/arm denominators are emitted and global totals are explicitly
  descriptive only. Comparator classes distinguish negative, positive hazard/
  reference, and young-reference arms; positive hazard arms never substitute
  for negative comparators, and unmatched hazard strata block.
- Adverse ITT accounting requires parallel-disjoint globally unique independent-
  unit rows, exact allocation for all allocated units, enrolled/dosed/
  surviving/early-death/necropsied/excluded/terminal-disposition conservation,
  retained early deaths, mortality reconciliation, and a separate required
  hazard/reference arm. Pathology maps one study-local ID per canonical organ
  kind across liver, kidney, pancreas, gut, lung, skin, brain, and hematopoietic
  tissue, with required mortality, organ toxicity, teratoma, dysplasia,
  metaplasia, hyperplasia, and malignancy outcomes plus optional declared tumor;
  all rows require blinded site-specific multi-organ findings and adjudicated
  cause. Excluded and unknown outcomes stay explicit null/unknown blockers.
- Durability requires positive washout after the maximum declared functional
  follow-up boundary, repeated prespecified post-withdrawal measurements,
  exact horizon coverage, explicit rebound/nonresponse/loss disposition, and
  explicit applicability/rationale for mock-withdrawal, vehicle, delivery-vector,
  and young-reference controls; valid untreated negative controls are accepted.
  Intervention class rules reconcile delivery-vector/reprogramming flags,
  induction windows, regimen, post-induction safety margins, and required
  controls; induction outside exposure or before withdrawal, insufficient
  margins, and durability before valid washout fail closed.
- The cross-model safety ledger adapter accepts
  `baseevidence-organismal-function-empirical/1`, byte-pins exact source
  reports, privately rebuilds native validation through the private builder
  (never the public assessor or any simulator/calibrator), and inventories all
  seven domains plus exact `endpoint_ids`, `outcome_ids`, `organ_ids`,
  `unit_ids`, and `assay_ids`. Adverse outcome inventory is the union of
  required IDs, declared definitions, and actual row records; every inventoried
  outcome reconciles every applicable nonexcluded ITT row and stratum, keeping
  missing, unknown, and measured absence distinct. Optional five-of-six omission
  blocks as missing rather than satisfying a ledger request. Composition retains
  `simulation_models_rerun=false`, `calibration_rerun=false`,
  `public_assessment_entrypoints_invoked=false`,
  `empirical_assessments_recomputed_for_native_validation=true`, and no
  parameter transfer, metric pooling, state coupling, averaging, conflict
  winner, or composite score.
- Independent audit history: ten initial findings (direct functional/proxy
  role, independent-unit provenance and schedule/QC/batch/paired accounting,
  adverse ITT/multi-organ/mortality, durability controls/horizon, cohort
  metadata/intervention timing, and malformed/resource behavior), three closure
  findings (matched full-tuple strata and per-stratum accounting, intervention/
  control class consistency and induction reconciliation, optional-outcome
  inventory), and two final findings (per-stratum final/post-withdrawal
  completers excluding baseline-only terminal units, and per-row optional
  adverse outcome omission statuses), all remediated, with final independent
  review reporting clean closure and no remaining material findings.
- Documentation: added `docs/ORGANISMAL_FUNCTION_EMPIRICAL.md`; updated
  `docs/CROSS_MODEL_SAFETY_LEDGER.md`, `README.md`,
  `applications/regenerative-medicine-and-aging.md`, and this `NEXT.md`.
- Final verification: `uvx ruff check src tests` passes; 88 focused tests pass
  (28 organismal intake + 60 ledger); all 816 repository tests pass under
  `PYTHONPATH=src python3 -B -m unittest discover -s tests -v`; and
  `python3 -B scripts/verify_hub.py` passes with 816 tests, 20 receipts, 13
  modality records, two vectors, and `web_bundle_status: ok`. Touched-file
  secrets scans and `git diff --check` are clean.
- Final deterministic replay: native synthetic demo replays byte-identically at
  90,246 bytes, SHA-256
  `619adaec0c36aa7063137aabc29d814be0073af075c13ea3420dd1770e572184`;
  composed organismal ledger replays byte-identically at 114,534 bytes, SHA-256
  `418cc80b58e6a38a8cc6b5feec22b995b8eaae2d9e83e7d7c76f21c23c00c71c`.
  Native input `examples/organismal_function_empirical_demo.json` is 13,485
  bytes, SHA-256
  `345b14528e47478bd245eeb92d927579c0250914629595e58b3cb60d570c604c`;
  separate request `examples/cross_model_safety_ledger/request_organismal_function.json`
  is 1,832 bytes, SHA-256
  `538f84287c4cbe1bf4310aed0cb9c57b749ad4f11e557106c1727a644c0670f9`.
  Recursive key/array reordered native input and composed request are
  byte-identical; stdout/file equality, malformed-input exit-2/no-output, and
  exclusive no-clobber preservation pass. The TEST-ONLY complete positive
  fixture replays at 449,560 bytes, SHA-256
  `7885b97e8d45e0a0d306d459bd1f452704ef26d70cc95945f137138f10e4c2ad`
  with all seven gates complete and `maximum_positive_claim:
  eligible_for_scoped_human_review`; it is not added to the repository.
  Pre-Wave-19 artifacts remain unchanged: original composed ledger 213,331
  bytes, SHA-256
  `ee91631f935e47c2722877b3bdfe7467bc09ecea72c13449d78aa2d02de358ac`;
  composed chromatin ledger 86,367 bytes, SHA-256
  `69ed6d5f8eb50e6d0641c3f4f6d567fcb983a98d7eace7597c4796166f26b162`;
  existing request/source pins verify unchanged.
- Scientific boundary: committed organismal examples are visibly SYNTHETIC,
  TEST-ONLY, declared, and unverified; declared provenance is never
  authenticated. Complete-looking declarations reach at most
  `eligible_for_scoped_human_review` and never establish organismal functional
  benefit, durable function, adverse-outcome freedom or safety, functional
  rejuvenation, population effects, clinical safety/efficacy/readiness, or
  intervention authorization. All biological/clinical readiness flags remain
  false. No real measured dataset or clinical result is claimed.
- No push, tag, PR, main merge, checkpoint manifest, sibling-repository change,
  or pinned external catalog/receipt/vector/web change is included; committed
  locally on the wave branch only.

## 2026-12-18 wave 20: pigmentation empirical evidence intake, remediation waves, and ledger finalization (agent-run)

- Added the native `src/baseevidence/pigmentation_empirical.py` intake with
  input/output schemas `baseevidence-pigmentation-evidence-input/1` and
  `baseevidence-pigmentation-evidence/1`, CLI `assess-pigmentation-evidence`,
  and the visibly synthetic `examples/pigmentation_empirical_demo.json`.
  One report scope is one species/model, one target tissue (`skin`,
  `hair_follicle`, or `iris_eye`), and one target site. All seven native gates
  are implemented: D1 calibrated multi-channel visible color with canonical
  tissue specimen/compartment rules; D2 direct melanocyte/eumelanin/pheomelanin
  state with 0–1 fraction/percent bounds; D3 clonal/spatial distribution with
  LOD-only clone bounds and direct measured clone provenance; D4 genomic/
  chromatin safety with distinct required-observation-cell batch balance,
  conflicting-batch duplicate blocking, and all off-target callable/LOD bounds;
  D5 selected target-tissue subgates and named iris components; D6 human/animal
  ITT, surveillance, per-stratum non-dosed negative controls, direct-
  pathology-only hazard confirmation with dosed `hazard_control` versus
  declared `positive_reference`, and blinding; and D7 exact per-endpoint
  two-time post-withdrawal repetition with common completers and washout
  strictly after both primary horizon and withdrawal start. Cross-domain
  consistency requires identical treated arms and D1–D5/D7 core comparators,
  with only declared D6 hazard extras. Valid measured nonresponse/rebound/loss
  and informative hazard lesions remain visible research accounting without
  blocking completeness; contradictory outcomes and missing definitions still
  block. Complete-looking declarations reach at most
  `eligible_for_scoped_human_review`; all readiness flags remain false.
- Parser/resource hardening: strict bounded UTF-8 JSON with O(depth) iterative
  node traversal and `MAX_JSON_NODES = 1_000_000`, interpreter-independent
  9-digit chunk parsing up to 4000 digits (stable module error above 4000),
  bounded integer counts, exact large-integer preservation and signed-zero/
  type-aware mirror checks, relative-path permission diagnostics, stdlib
  `Decimal` exact mixed int/float differences and sums for every emitted
  `observed_change` and D7 washout completion, ordered observation buckets with
  a graph-wide 200,000 required-combination budget plus a separate 500,000
  observation-lookup budget charged before every bucket match
  (`used == match_calls == sum(by_domain)`), and exclusive/dangling-symlink/
  racing-writer CLI output handling.
- Ledger integration: added `baseevidence-pigmentation-evidence/1` and all
  seven `pigmentation_evidence.*` native domains to
  `cross_model_safety_ledger.py`, imported via a distinct
  `PIGMENTATION_EMPIRICAL_SCHEMA` alias, with exact `endpoint_ids`/`unit_ids`/
  `assay_ids` request support, private one-time native revalidation, native
  summary/snapshot/`resource_usage` retention, D5 subgate and D6/D7 snapshot
  preservation, conditional compatibility/nonclaims, and separate byte-pinned
  `examples/cross_model_safety_ledger/pigmentation_empirical.json` and
  `request_pigmentation_empirical.json`. Existing request.json and
  chromatin/organismal artifacts remain byte-identical (composed replay hashes
  `ee91631f935e47c2722877b3bdfe7467bc09ecea72c13449d78aa2d02de358ac`,
  `69ed6d5f8eb50e6d0641c3f4f6d567fcb983a98d7eace7597c4796166f26b162`,
  `418cc80b58e6a38a8cc6b5feec22b995b8eaae2d9e83e7d7c76f21c23c00c71c`).
- Independent audit/remediation history for this wave: initial scientific
  findings covering D7 (outcome visibility, all-applicable D3/D4 roles and
  horizons, per-endpoint repetition/common completers, exact mapped-primary
  selection, conflicting mapped finals), D1 specimen/compartment rules, D2
  fraction bounds, D4 balanced batches and all-role off-target callable/LOD,
  D5 named iris components, and D6 per-stratum non-dosed/hazard/blinding rules
  were remediated in native waves 1–3; security audit findings covering loader
  node memory, D7 non-visible `color_values`, giant integers, path diagnostics,
  CLI race/dangling symlinks, exact-number mirrors, test hygiene, and the
  graph-wide observation-index/pre-match budget were remediated in waves 4a/4b.
  The ledger finalization pass then refreshed its native/request/ledger pins,
  retained `native_resource_usage`, and added valid-outcome/animal-hazard
  snapshots. Focused verification now passes **51 native focused tests**,
  **74 ledger tests**, and **881 full-suite tests**, with `verify_hub.py`
  passing **881 tests / 20 receipts / 13 modalities / 2 vectors / web bundle
  ok**. Independent focused closure is complete (**all current findings closed,
  including endpoint coverage, with no material regression**). Latest
  checkpoint publication configuration: branch
  `wave/pigmentation-empirical-2026-12-17`, annotated tag
  `checkpoint/wave20-pigmentation-empirical-endpoint-coverage-remediation-2026-12-18`,
  external manifest
  `/workspace/checkpoint-manifest-base-editing-hub-wave20-pigmentation-empirical-endpoint-coverage-remediation-2026-12-18.json`.
  Publication execution and remote verification follow this commit; no commit
  hash or remote state is claimed here, and all Wave20 work is included in this
  checkpoint commit.
- Verification in the current workspace: **51 native focused pigmentation
  tests**, **74 cross-model ledger tests**, and **881 full-suite tests** pass;
  `python3 -B scripts/verify_hub.py` passes **881 tests** with **20 receipts**,
  **13 modalities**, **2 vectors**, and `web_bundle_status: ok`; focused Ruff
  and `py_compile` pass; `git diff --check` is clean; deterministic native and
  ledger stdout/file replays and exclusive no-clobber checks pass. The explicit
  8-file Wave20 secrets scan is clean (the full-worktree scan retains 24
  unrelated pre-existing baseline hits and is not claimed clean globally); all
  **11 prior artifact pins** and the **3 prior composed hashes** are preserved.
  Current pins: native report **131,033 bytes**, SHA-256
  `fc4fa2d0dcf4e984195234b177dfbd78a9b34d81402c333adec96d7e0e44c881`;
  request **2,265 bytes**, SHA-256
  `a7bcbcbaba5d86e4a885a9baa37e9110ed46f9866f28775908d37708e59a6aaf`;
  composed pigmentation ledger **212,608 bytes**, SHA-256
  `e1c97974a2f0bcb19fa61215cd9dd84c83dd87cb85f0d0747f7eae655e677c07`.
  Prior composed hashes remain `ee91631f935e47c2722877b3bdfe7467bc09ecea72c13449d78aa2d02de358ac`,
  `69ed6d5f8eb50e6d0641c3f4f6d567fcb983a98d7eace7597c4796166f26b162`, and
  `418cc80b58e6a38a8cc6b5feec22b995b8eaae2d9e83e7d7c76f21c23c00c71c`.
- Documentation: added `docs/PIGMENTATION_EMPIRICAL.md`; updated `README.md`,
  `docs/CROSS_MODEL_SAFETY_LEDGER.md`, `docs/PIGMENTATION_DYNAMICS.md`,
  `applications/iris-color-change.md`, `applications/regenerative-medicine-and-aging.md`,
  and this `NEXT.md` append-only wave history. Research links are orientation
  anchors only and are not validation or publication claims.

### Wave 20 post-intake audit/remediation addendum (2026-12-18, agent-run)

- **Closure-audit native remediation wave (41 → 43 native tests):** D4 required-
  batch balance is computed from distinct cells keyed by `(endpoint_id,
  arm_id, unit_id, measurement_kind, time, compartment_id)`; same-cell/same-
  batch duplicates deduplicate, conflicting `batch_id` records emit
  `contradictory_required_batch_records`, and symmetric opposite-batch
  duplicates across treated/comparator rows no longer mask imbalance. D6 animal
  `hazard_kind: hazard_control` now requires a positive arm dosed count and
  `dosed: true` for every non-excluded hazard unit consistent with ITT (zero/
  undosed controls block `hazard_control_not_dosed`); a deliberately declared
  `positive_reference` may remain undosed under the existing matched-stratum,
  informative-status, and direct-pathology requirements. Hazard confirmation
  remains direct-pathology-only. Exact regression and valid positive-reference
  controls were added.
- **Ledger closure/coverage-eligibility remediation wave:** the pigmentation
  adapter inventories selected-arm plus observed/assessment units and
  observation/registered/QC-linked assays, emits explicit per-occurrence
  `native_empirical_status`/`coverage_eligible`/`coverage_status`/
  `coverage_ineligibility_codes`, preserves scoped schema/domain guards,
  retains `native_cross_domain_consistency` and clone provenance, and ensures
  proxy/unselected/QC-only/non-selected IDs are inventoried but do not satisfy
  measured coverage. Private revalidation and prior artifact replay remain
  byte-exact; focused ledger count reached 70.
- **Native robustness wave (43 → 45 native tests):** stdlib `Decimal` helpers
  now perform native differences/sums without rounding exact-int/representable-
  float pairs above `2^53` through float first across all emitted
  `observed_change` fields and D7 washout completion (example: baseline
  `9007199254740993`, final `9007199254740994.0` → change `1.0`).
  `_finite_int` parses bounded 9-digit chunks independently of
  `sys.set_int_max_str_digits` up to 4000 digits with the stable >4000 module
  error. `MAX_OBSERVATION_LOOKUPS = 500,000` is charged inside `_ObservationIndex.match`
  before bucket filtering/materialization for every lookup (including D7
  preloops and observed-outcome queries), exposed with `limit`/`used`/`by_domain`
  and scoped before-bucket flags; normal reports reconcile
  `used == match_calls == sum(by_domain)` beside the separate 200,000
  required-combination budget. Native report pins changed to **126,975 bytes**
  SHA-256 `a393c738e994941bebf24f38042c4f19f0834fd6429924fa786ab4cac0ad23aa`
  (measured fixture `743,871` bytes, SHA-256
  `fae16c89013c4b8b0218624e2fc62b443c38953ff6bd3e6a4f3b69af624b2621`).
- **Ledger repin wave (70 ledger tests):** regenerated
  `examples/cross_model_safety_ledger/pigmentation_empirical.json`, updated the
  request pin and composed-ledger hash to **2,265 bytes**
  `d0eaaa70d65c1ac2f1a9e3d9c06d7a79148749e900d8ee8499015644f0645c75` and
  **208,306 bytes**
  `eadc11ca0f0083210e24d3d43f6490916fce7f164bd169e902420d3224f2fd48`; tests
  assert exact `native_resource_usage` retention, lookup reconciliation,
  scoped flags, and rejection of forged lookup counters/flags while all prior
  composed hashes remain unchanged.
- **Documentation refresh wave:** refreshed the seven named docs against the
  then-current 45-native/70-ledger state, pins, coverage-eligibility wording,
  cross-domain/clone/D4/D6/D7 rules, exact arithmetic, and dual budgets without
  changing Python, tests, or examples.
- **Final native test/security hygiene wave (45 → 46 native tests):** added
  cross-domain regressions for `cross_domain_core_comparator_arm_mismatch` and
  `cross_domain_d6_nonhazard_comparator` including summary fields
  `d6_missing_core_comparator_arm_ids`/`d6_extra_comparator_hazard_only`;
  added clone `direct_empirical=False` and `record_kind="model"` exact D3/D7
  statuses; migrated both exact-reason tests to `assert_exact_blocked` with
  nonpassing status/nonempty reasons and corrected cascade sets; fixed D5
  non-direct and D6 `no_expected_lesion` target-neoplasia fixture bookkeeping;
  strengthened lookup tests by wrapping real `_ObservationIndex.match` calls and
  checking exact-used pass / used-1 failure; added signed-positive-zero
  `copysign` assertion; renamed the contains helper to
  `assert_blocked_contains`; and added 36 inline
  `# SECRETS-GUARD-IGNORE: schema vocabulary` annotations (46 total markers)
  with no report-byte change.
- **Clone-provenance applicability edge wave (46 → 47 native tests; new
  47th regression):** clone provenance is now enforced whenever clones are
  declared or clonal endpoint/observation evidence is present, even with
  `clonal_applicability: false`; unused declared clones cannot bypass
  validation. Synthetic/derived/model or non-direct clones block D3 and D7
  with the existing provenance codes/status; a false applicability flag with
  clonal endpoint/observation evidence emits
  `clonal_applicability_false_with_clone_evidence` and fails closed. The new
  47th native regression method covers synthetic/derived/model clones with flag
  false and required clone endpoints, unused declared synthetic clones, and
  valid unused measured/direct clone declarations, preserving nonclonal D3
  core/D7 requirements and valid nonclonal measured fixture behavior.
- **Final release-candidate findings wave (47 → 49 native tests; 70 → 71 ledger
  tests):** D7 independently mirrors D1/D2 primary requirements (target D1
  visible-color role, D2 core density/eumelanin/pheomelanin, old/new for iris
  or `old_new_claim_made`, lineage for `cell_delivery` or
  `pluripotent_or_reprogramming_derived`, preserving full D3/D4/D5 mirroring),
  with exact D1 color, D2 pheomelanin, skin old/new, and both lineage omission
  regressions; a focused ledger regression shows a D7-only requirement blocks
  as `blocked_insufficient` when native D7 is missing the D1 durability role.
  Washout comparisons use exact `Decimal` end-to-end: exact integral completions
  unrepresentable as float are preserved as JSON integers
  (`9007199254740993 + 2.0 == 9007199254740995` accepted with an exact integer
  scheduled time), while unrepresentable nonintegral completions emit
  `washout_time_not_exactly_representable` (`9007199254740993 + 1.4` with first
  schedule `9007199254740994.0` fails); ordinary `56 + 28 = 84` bytes remain
  unchanged. Pins updated to native 131,033/`fc4fa2d0...`, request
  2,265/`a7bcbcba...`, and composed ledger 212,608/`e1c97974...`.
  Independent focused closure: **both findings closed, no material regression**.
- **Final verification and release-gate state:** **51 native focused tests**,
  **74 ledger tests**, and **881 full-suite tests** pass; `verify_hub.py`
  passes **881 tests** and verifies **20 receipts / 13 modalities / 2 vectors /
  web bundle ok**; focused Ruff and `git diff --check` are clean; explicit
  8-file Wave20 secrets scan is clean; deterministic native/ledger replay and
  no-clobber checks pass; all 11 prior artifact pins and 3 prior composed
  hashes remain preserved; current native/request/ledger pins remain
  131,033/`fc4fa2d0...`, 2,265/`a7bcbcba...`, and 212,608/`e1c97974...`.
  Full-worktree scanner retains 24 unrelated pre-existing baseline hits (not
  claimed clean globally). Independent focused closure is complete (**all
  current findings closed, including endpoint coverage, with no material
  regression**). Latest endpoint-coverage checkpoint configuration is recorded
  in the dated entry below.

### 2026-12-18 Wave 20 exactness remediation follow-up (agent-run)

- **Late finding:** `_exact_native_difference` and `_exact_native_sum` still
  cast exact `Decimal` results to float, rounding exact derived values above
  `2^53`. `_exact_native_difference` now uses `_exact_native_json_number`:
  exact integral differences not representable as float remain JSON integers,
  representable results remain floats, positive zero/small-number bytes are
  preserved, and nonintegral unrepresentable changes return `None` (`null`)
  rather than a misleading rounded `observed_change`. `_exact_native_sum`
  follows the same exact representation and raises a clear `ValueError` for
  nonintegral unrepresentable sums; exact `Decimal` washout behavior is
  unchanged.
- **Regressions:** direct checks assert
  `_exact_native_difference(9007199254740993, 0.0)` returns int
  `9007199254740993` and `_exact_native_sum(9007199254740993, 2.0)` returns
  int `9007199254740995` (nonintegral unrepresentable sum raises); report-level
  `observed_change` assertions preserve exact large integer values and return
  `null` for nonintegral-unrepresentable changes. Existing exact washout
  integer schedule and `1.0` mixed-difference regressions are retained.
- **Independent focused closure: no regression.** Native focused suite: **49
  tests OK**; ledger suite: **71 tests OK**; full suite: **876 tests OK**;
  `verify_hub.py`: **876 tests / 20 receipts / 13 modalities / 2 vectors / web
  bundle ok**. Focused Ruff and `git diff --check` are clean; the explicit
  8-file Wave20 secrets scan is clean; deterministic native/ledger
  replay/no-clobber checks are clean. Native/request/ledger pins remain
  131,033/`fc4fa2d0...`, 2,265/`a7bcbcba...`, and 212,608/`e1c97974...`; all
  11 prior artifact pins and 3 prior composed hashes remain preserved.
- **Follow-up checkpoint configuration:** branch
  `wave/pigmentation-empirical-2026-12-17`, annotated tag
  `checkpoint/wave20-pigmentation-empirical-exactness-remediation-2026-12-18`,
  external manifest
  `/workspace/checkpoint-manifest-base-editing-hub-wave20-pigmentation-empirical-exactness-remediation-2026-12-18.json`;
  publication execution and remote verification follow this commit (no commit
  hash or remote state is claimed here).

### 2026-12-18 Wave 20 coverage remediation (agent-run)

- **Delayed 45-test audit triage:** the late triage surfaced four open/current
  issues and one already-closed clone item. All four current issues were
  independently closure-verified with no regression:
  - **D4 matched compartment coverage:** every required role/time/matched
    stratum comparison now requires matching treated/comparator compartment
    coverage; one-sided or mismatched groups emit
    `unbalanced_required_compartment_coverage` and cannot skip into pass. Added
    exact `comp-skin` treated vs `comp-basal` vehicle disjoint-batch regression
    and balanced valid control; distinct-cell batch dedup/conflict retained.
  - **D7 D2/D3 bounds:** every post-withdrawal observation reuses primary
    D2/D3 value/unit bounds (density fraction/proportion 0..1, percent 0..100,
    other density nonnegative; eumelanin/pheomelanin nonnegative; old/new and
    lineage fraction 0..1; D3 distribution/pigment/spatial fraction 0..1) with
    exact D7 lineage=2, spatial=2, density=150%, and eumelanin=-5 bound probes.
  - **Ledger region eligibility:** derived per occurrence from gate-eligible
    direct D3 spatial/clone role, required endpoint, selected arm, measured
    observation/QC, and gate-required measurement kind. Proxy/`other_measurement`,
    non-spatial, and unselected/hazard-arm occurrences remain inventoried with
    native status but are ineligible; requested unobserved regions backfill
    ineligible/`not_assessed` (`region_not_observed`). Valid selected spatial
    region and all failure probes added.
  - **Ledger unit eligibility:** a selected arm plus provenance is insufficient;
    at least one gate-eligible measured domain observation is required. D6
    excluded and D7 noncompleter zero-observation units remain inventoried with
    native status but report `coverage_eligible: false`/`not_assessed` with
    `unit_no_gate_eligible_measured_observation`; valid observed completer
    controls added.
- **Independent closure/verification:** all four findings independently
  closure-verified with no regression. Native focused suite: **51 tests OK**;
  ledger suite: **73 tests OK**; full suite: **880 tests OK**; `verify_hub.py`:
  **880 tests / 20 receipts / 13 modalities / 2 vectors / web bundle ok**.
  Focused Ruff and `git diff --check` are clean; explicit 8-file Wave20 secrets
  scan is clean; deterministic native/ledger replay and no-clobber checks are
  clean. Native/request/ledger pins remain unchanged at 131,033/`fc4fa2d0...`,
  2,265/`a7bcbcba...`, and 212,608/`e1c97974...`; all 11 prior artifact pins
  and all 3 prior composed hashes remain preserved.
- **Coverage-remediation checkpoint configuration:** branch
  `wave/pigmentation-empirical-2026-12-17`, annotated tag
  `checkpoint/wave20-pigmentation-empirical-coverage-remediation-2026-12-18`,
  external manifest
  `/workspace/checkpoint-manifest-base-editing-hub-wave20-pigmentation-empirical-coverage-remediation-2026-12-18.json`;
  publication execution and remote verification follow this commit (no commit
  hash or remote state is claimed here).

### 2026-12-18 Wave 20 endpoint-coverage remediation (agent-run)

- **Delayed audit triage:** the delayed audit's region item was already closed;
  the endpoint-coverage item was reproduced/open and then fixed. Endpoint
  coverage now requires an eligible endpoint role/required endpoint, selected
  arm, selected unit, eligible assay/QC, and a measured native observation.
  Unselected-only or otherwise ineligible endpoint occurrences remain
  inventoried with preserved `native_empirical_status` and emit applicable
  `endpoint_arm_not_gate_selected`, `endpoint_unit_not_gate_selected`,
  `endpoint_assay_not_gate_eligible`, and/or
  `endpoint_observation_not_measured` codes, and cannot satisfy measured
  coverage.
- **Regressions:** exact tests cover D6 `ep-d6-extra` observed only on
  `arm-extra`/`u5`, a required D2 endpoint observed only on hazard/unselected
  `arm-hazard`/`u5`, and valid selected/direct/QC-passed endpoint controls for
  D2 and D6. Region and zero-observation unit eligibility fixes remain intact.
- **Independent closure/verification:** endpoint finding independently
  focused-closure verified closed with no regression. Native focused suite:
  **51 tests OK**; ledger suite: **74 tests OK**; full suite: **881 tests OK**;
  `verify_hub.py`: **881 tests / 20 receipts / 13 modalities / 2 vectors / web
  bundle ok**. Focused Ruff and `git diff --check` are clean; explicit 8-file
  Wave20 secrets scan is clean; deterministic native/ledger replay and
  no-clobber checks are clean. Native/request/ledger pins remain unchanged at
  131,033/`fc4fa2d0...`, 2,265/`a7bcbcba...`, and 212,608/`e1c97974...`; all
  11 prior artifact pins and all 3 prior composed hashes remain preserved.
- **Endpoint-coverage checkpoint configuration:** branch
  `wave/pigmentation-empirical-2026-12-17`, annotated tag
  `checkpoint/wave20-pigmentation-empirical-endpoint-coverage-remediation-2026-12-18`,
  external manifest
  `/workspace/checkpoint-manifest-base-editing-hub-wave20-pigmentation-empirical-endpoint-coverage-remediation-2026-12-18.json`;
  publication execution and remote verification follow this commit (no commit
  hash or remote state is claimed here).

## 2026-12-18 wave 21: organismal-exposure empirical evidence intake, ledger integration, and audit remediation (agent-run)

- Branch `wave/organismal-exposure-empirical-2026-12-18` added the pure-standard-
  library, offline, deterministic `basehub assess-organismal-exposure-evidence
  --dataset <JSON> [--out <PATH>]` command in
  `src/baseevidence/organismal_exposure_empirical.py`, with input/output schemas
  `baseevidence-organismal-exposure-empirical-input/1` and
  `baseevidence-organismal-exposure-empirical/1` and analysis kind
  `offline_deterministic_organismal_exposure_independent_unit_evidence_accounting`.
  The strict finite parser retains exact JSON decimals/integers; canonical
  output uses exact Decimal arithmetic and exclusive no-clobber creation. One
  report binds one species/model/intervention/formulation/route/target/native
  time unit without pooling species, routes, analytes, matrices, organs,
  compartments, generations, arms, or strata. No PK model, AUC, half-life,
  clearance, exposure-response, risk, prevalence, or composite safety/readiness
  is fitted or inferred, and provenance is not authenticated.
- Six native domains are independent: D1 administered-dose accounting; D2
  whole-organism exposure; D3 target-site exposure; D4 off-target
  biodistribution; D5 persistence/clearance observations; and D6 excretion,
  shedding, and environmental release. Human/animal D2 uses systemic matrices,
  plant D2 uses whole-organism burden, D4 uses human accessible/animal
  off-target/plant non-target matrices, and D5 applies the same model-specific
  systemic/whole-organism/declared-target/off-target boundaries. D6 uses
  model-specific excreta/shedding/soil/water/pollen/other-environmental roles. Dose, editing,
  reporter, and nominal-regimen records cannot substitute for direct D2–D6
  observations. Only independent common completers count, with at least two per
  selected arm/stratum/generation and no technical-replicate inflation.
- D1 requires exact concentration-times-volume delivered-dose reconciliation,
  formulation/lot/preparation QC, schedule reconciliation, positive treated and
  active-comparator doses, and zero-active matched vehicle. D2–D6 require
  measured provenance/flags at root/unit/assay/observation/QC levels,
  matrix-bound assay/matrix/component QC, native units, sampled/callable
  denominators with `callable_amount <= sampled_amount`, and exact
  below-LOD/LOQ bound semantics. D5 mirrors every direct D2/D3 analyte/matrix
  pair, anchors withdrawal to the actual last treated-arm administration,
  requires an exact declining-phase observation excluding treated-arm
  administration timestamps and at least two post-cessation points including
  the exact final horizon, intersects common completers within each cohort,
  and compares the declared list with the sorted union of those cohort-specific
  sets. D6 reconciles route triggers/applicability, requires
  numeric recovery for every applicable observation, and keeps complete/
  incomplete mass balance and positive release visible without safety/harm
  inference. Source PK summaries are inventory only.
- Native/audit remediation closed formulation-to-arm scope gaps, matrix-bound
  QC substitution, incompatible direct analytes and model-specific D4/D5/D6
  matrices, optional-recovery bypasses, observed-zero/positive-bound
  contradictions, unselected treated and critical-D4 requirements, incomplete
  D5 pair/cessation/declining-phase coverage, unscheduled/post-final
  observations, and `callable_amount > sampled_amount`. Follow-up remediations
  require positive active-comparator doses and zero-active matched vehicle.
  The final audit added conjunctive per-occurrence ledger selector enforcement
  (`exposure_joint_occurrence_gap`) and the all-inapplicable D6 selected-
  requirement/observation contradiction (`applicability_occurrence_mismatch`).
- The safety-ledger adapter accepts the exact native schema/analysis kind with
  byte/SHA-256/scope pins and one private `_validate_emitted_report` native
  rebuild; it never invokes the public assessor, simulators, or calibrators.
  Exposure-only exact Decimal parsing/encoding preserves legacy source and
  output encoding when exposure is absent. Each qualifying occurrence satisfies
  every nonempty analyte/matrix/unit/assay selector kind with at least one
  requested ID per kind; coverage then unions eligible qualifying occurrences
  and requires every requested ID in that union, allowing multi-ID coverage
  across multiple qualifying occurrences. `exposure_joint_occurrence_gap`
  identifies requested IDs absent from an empty or inadequate filtered union.
  D1 supports unit/assay only. QC-only/unselected/nonmeasured occurrences, native reasons, bounds,
  resources, and D6 not-applicable blocking remain retained. Conditional
  compatibility codes/nonclaims appear only when exposure participates, with
  no PK/composite inference, pooling, parameter transfer, state coupling, or
  safety/harm inference.
- Documentation in this tranche adds `docs/ORGANISMAL_EXPOSURE_EMPIRICAL.md`
  and updates `README.md`, `docs/CROSS_MODEL_SAFETY_LEDGER.md`, the
  regenerative-medicine, iris, and crops/habitats application boundaries, and
  this append-only record. The committed demo is visibly **SYNTHETIC animal**,
  failing/`not_assessed`, and not biological evidence. TEST-ONLY measured-
  looking fixtures are invented gate tests. Maximum claim is exactly
  `eligible_for_scoped_human_review`; all delivery/cell-coverage/editing/
  cosmetic/functional/durable/clinical/agronomic/ecological/readiness/
  authorization flags remain false.
- **Final independent release verification on the corrected code (2026-12-18):**
  D5 enforces model-specific persistence matrices with
  `model_specific_persistence_matrix`; independent temporary probes confirmed
  valid human `accessible_matrix`, animal `off_target_tissue`, and plant
  `non_target_tissue` persistence, plus blocking for human/animal incompatible
  off-target/whole-organism matrices and plant plasma. The probes also confirmed
  per-occurrence selector conjunction followed by valid multi-ID union coverage,
  nonexistent joint-tuple gaps, zero-active-comparator blocking, and genuine D6
  not-applicable versus contradictory-occurrence behavior. Documentation states
  treated-arm timing anchors, cohort-specific completer intersections and their
  sorted union, and the observed selector semantics. **50 native focused tests**,
  **90 cross-model ledger tests**, and **947 full-discovery tests** pass;
  `verify_hub.py` reports **947 tests / 20 receipts / 13 modalities / 2 vectors /
  web bundle ok**. Ruff and `git diff --check` are clean; the scoped 15-file Wave
  21 secrets-guard scan is clean, with no global secrets-clean claim. Native demo
  replay twice matched the committed artifact byte-for-byte; new-request
  composition twice matched its pin, with stdout/file equality, exclusive
  no-clobber preservation, and malformed-input no-output. All four legacy
  composed outputs replayed to their prior hashes, and all 13 prior
  artifact/request pins remain unchanged. The worktree was clean at the gate.
- Exact current pins: native artifact
  `examples/cross_model_safety_ledger/organismal_exposure_empirical.json`
  **33,391 bytes**, SHA-256
  `452f543d3d2b99ff6ba2e9e5d84c058e7e7a25aa9b1cf4754e6e42ac5e1c9070`;
  request `examples/cross_model_safety_ledger/request_organismal_exposure.json`
  **2,183 bytes**, SHA-256
  `6f34cfe0ccac4f614db017f5173004016a821bcbaf078c8c9561d878263efc6a`;
  deterministic composed replay **101,035 bytes**, SHA-256
  `e9a59ae2e652d5f524af3382d846182e8d46913c8f674699785d31bc4dc2c374`.
  Existing composed hashes remain original
  `ee91631f935e47c2722877b3bdfe7467bc09ecea72c13449d78aa2d02de358ac`,
  chromatin `69ed6d5f8eb50e6d0641c3f4f6d567fcb983a98d7eace7597c4796166f26b162`,
  organismal-function
  `418cc80b58e6a38a8cc6b5feec22b995b8eaae2d9e83e7d7c76f21c23c00c71c`, and
  pigmentation `e1c97974a2f0bcb19fa61215cd9dd84c83dd87cb85f0d0747f7eae655e677c07`.
  No digest is added for the synthetic input demo.
- **No real measured dataset or biological result was added.** The committed
  demo remains visibly synthetic, failing/`not_assessed`, and not biological
  evidence; readiness, biological/clinical, agronomic/ecological, and
  authorization nonclaims remain unchanged. **Release configuration:** branch
  `wave/organismal-exposure-empirical-2026-12-18`, annotated tag
  `checkpoint/wave21-organismal-exposure-empirical-2026-12-18`, and external
  checkpoint manifest
  `/workspace/checkpoint-manifest-base-editing-hub-wave21-organismal-exposure-empirical-2026-12-18.json`.
  Publication and remote-state evidence are handled by that external checkpoint
  manifest. No manifest hash, `main` update, sibling-repository change, or
  biological validation is claimed here.

## 2026-12-18 wave 22: immune-pathology scientific/boundary documentation (agent-run)

- This is a **separate Wave 22 documentation and implementation record** on
  branch `wave/immune-pathology-empirical-2026-12-18`; it preserves the Wave 21
  implementation, verification, and checkpoint history above without altering
  it. The record adds `docs/IMMUNE_PATHOLOGY_EMPIRICAL.md` and scoped
  crosslinks/status updates alongside the native and ledger implementation. The wave also adds/modifies `src/baseevidence/cli.py`,
  `src/baseevidence/cross_model_safety_ledger.py`,
  `src/baseevidence/immune_pathology_empirical.py`,
  `tests/test_cross_model_safety_ledger.py`,
  `tests/test_immune_pathology_empirical.py`, and the immune-pathology JSON
  examples/ledger artifacts; no `main` or sibling-repository change is included.
- The native command is `basehub assess-immune-pathology-evidence --dataset
  examples/immune_pathology_empirical_demo.json [--out <PATH>]`, with input
  `baseevidence-immune-pathology-empirical-input/1`, output
  `baseevidence-immune-pathology-empirical/1`, and analysis kind
  `offline_deterministic_immune_pathology_independent_unit_evidence_accounting`.
  It is pure-standard-library, offline, deterministic declared-record
  accounting: no biological model, immune-risk estimate, incidence comparison,
  composite score, or provenance authentication. The demo is visibly
  **SYNTHETIC TEST-ONLY animal**, empty/failing/`not_assessed`, and not
  biological evidence; measured-looking TEST-ONLY fixtures are invented gate
  tests, not biological work.
- The six independent domains are D1 acute systemic/local reactogenicity; D2
  antigen-specific humoral immunogenicity; D3 antigen-specific cellular/graft
  immunity; D4 hematologic/lymphoid injury; D5 immune-mediated organ pathology;
  and D6 post-cessation resolution/rechallenge. One report binds one
  human/animal species/model, intervention/formulation or graft, route, target,
  regimen, and native time unit; plants remain exposure/environmental-release
  only. Editor/vector/payload/graft applicability derives antigen and matched
  comparator scope. Required controls are enforced within every stratum without
  cross-stratum pooling or scope transfer.
- Native requirements preserve exact antigen/matrix/cell/organ/assay/QC/native
  value bindings. D2 binding and neutralization are separate per antigen; D3
  ex-vivo proxies are not in-vivo rejection; D4 circulating and lymphoid-tissue
  measurements are distinct; D5 clinical surveillance and terminal pathology
  are distinct. Humans are not assigned fabricated research biopsy/necropsy;
  clinically obtained D4 tissue requires clinical collection/source,
  applicability/justification, surveillance, site-specific review, and exact D6
  mirroring. Only independent organisms count, normally at least two common
  completers per arm/stratum/requirement/time/terminal cohort. The registry
  cohort is authoritative and terminal cohorts never pool; only a retained-
  early-death-only D4/D5 terminal scope has the narrow `n = 1` exception, without
  calling early deaths survivors. Animal ITT/necropsy/comparator coverage and
  exact per-group adjudication remain mandatory.
- D6 exactly mirrors every D1-D5 requirement. Actual final treated
  administration equals cessation; final is strictly later and no earlier than
  maximum primary follow-up, with at least two post-cessation assessments
  including exact final and none later. Repeat dosing requires explicit
  applicable rechallenge; only coherent single exposure may declare it not
  applicable, and that never removes late follow-up. Missing/unknown/null/
  bounds/conflicts never become negative/zero/resolved. Exact Decimal,
  32,000,000-byte input/64,000,000-byte native output, bounded streaming,
  no-clobber/race/symlink safety, private emitted-report revalidation, and all
  collection/work/reason/gap ceilings are documented from the implementation.
- Maximum native claim is exactly `eligible_for_scoped_human_review` only when
  all six domains are measured complete, otherwise `none`. Immune safety,
  immunological inertness, tolerability, allograft acceptance, functional
  rejuvenation, clinical safety/efficacy/readiness, and intervention
  authorization remain false, with the exact ten nonclaim codes retained.
  Nonduplication links keep immune competence, clonal/oncogenic outcomes,
  exposure/persistence, pigmentation ocular/skin evidence, and cosmetic
  durability in their own native guides; iris/hair documentation makes no
  efficacy, safety, tolerability, or graft-acceptance claim.
- The ledger command is `basehub compose-safety-evidence-ledger --request
  examples/cross_model_safety_ledger/request_immune_pathology.json [--out
  <PATH>]`. It pins exact bytes/SHA-256/scope and privately validates each native
  source exactly once through the private builder, never a public assessor,
  simulator, or calibrator. Antigen/matrix/cell/endpoint/outcome/organ/unit/
  assay selectors conjoin within each occurrence, then union qualifying
  occurrences; inadequate unions emit `immune_joint_occurrence_gap` and exact
  missing tuple IDs. QC-only/unselected/unmeasured occurrences cannot satisfy
  coverage; duplicate/conflicting sources never pick a winner. Conditional
  immune nonclaims and exact Decimal apply only with immune participation;
  legacy bytes remain unchanged without it. Composer candidate-scope,
  selector-occurrence, selector/gap-work, and existing ceilings are recorded.
- **Verified Wave 22 pins:** native artifact
  `examples/cross_model_safety_ledger/immune_pathology_empirical.json`
  **44,441 bytes**, SHA-256
  `40dc8fc0ce96bbba1363ea1408e9e0ee8b5b3cf357dd89694ef85725a95e38e2`;
  request `examples/cross_model_safety_ledger/request_immune_pathology.json`
  **2,383 bytes**, SHA-256
  `f3468a9a17931143a3204f7913f3becae2edbe84008436f5bbfaf839aa0601da`;
  deterministic composed replay **119,949 bytes**, SHA-256
  `2b70e8526d9b15d5d813d41d9b905ba2f958c50194e2ae79ff09898b26fb3072`.
  All **15 prior artifact/request pins** and all **five prior composed replay
  hashes** were preserved unchanged.
- **Full verification green; Wave 22 checkpoint configuration:** the native
  independent closure audit and ledger independent audit are clean. Focused
  independent-reviewed suites passed **46 native immune-pathology tests** and
  **103 cross-model ledger tests**. Full `uvx ruff check src tests` passed.
  Full `PYTHONPATH=src python3 -B -m unittest discover -s tests -v` passed
  **1006 tests**. `python3 -B scripts/verify_hub.py` passed **1006 tests**,
  verified **20 receipts**, **13 modalities**, and **2 vectors**, and reported
  **web bundle ok**. Deterministic native regeneration and two composed CLI
  replays matched; no-clobber/append-only behavior passed; stdout/file bytes
  matched. The changed-file credential scan found only two public scientific
  constant identifiers, which were manually inspected; no credentials were
  found. The Wave 22 checkpoint configuration names branch
  `wave/immune-pathology-empirical-2026-12-18` and annotated tag
  `checkpoint/wave22-immune-pathology-empirical-2026-12-18`. No commit hash or
  push/publication assertion is embedded here; the external checkpoint manifest
  is the publication and remote-state record. This record adds no real measured
  dataset, biological evidence, safety conclusion, or clinical result.

## 2026-12-19 wave 23: reproductive/developmental empirical accounting and documentation (agent-run)

- This additive Wave 23 record is on branch
  `wave/reproductive-developmental-empirical-2026-12-19`, preserves all Wave 22
  implementation and checkpoint history, and remains single-repository work.
  The package version is additively `0.9.5`. The native guide is
  [`docs/REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL.md`](docs/REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL.md);
  the additive adapter contract and pins are in
  [`docs/CROSS_MODEL_SAFETY_LEDGER.md`](docs/CROSS_MODEL_SAFETY_LEDGER.md).
  No sibling repository or `main` is changed by this work.
- **Motivation and source mapping, not evidence import.** The local
  `regen-workbench` reproductive-aging denominator work, especially
  `studies/checklist-translation-2026-10-19/rapamycin/REPORT.md` and its
  `ANALYSIS_PLAN.md`, motivates keeping parent exposure, endocrine/gamete/organ
  measurements, direct reproductive function, intended somatic benefit, and
  human translation separate rather than allowing tissue mass, hormones,
  pathway selectivity, or observational contrasts to become fertility evidence.
  The local `artificial-womb-models` embryo/fetal support and lineage evidence
  map, especially `EVIDENCE.md` and
  `config/source_inventories/fetal_ovine_support_transition_2023_2026.json`,
  motivates preserving embryo/fetal stages, support entry/exit, cohort linkage,
  destructive sampling, transition and follow-up outcomes without concatenating
  studies into gestation or treating support survival as birth. These sibling
  records are motivation-only source mappings: no sibling code, observations,
  denominators, parameters, pins, evidence, or readiness claims are imported,
  and no runtime cross-repository coupling is added.
- **Exact native contract.** `basehub
  assess-reproductive-developmental-evidence --dataset <JSON> [--out <PATH>]`
  accepts `baseevidence-reproductive-developmental-empirical-input/1` and emits
  `baseevidence-reproductive-developmental-empirical/1` with analysis kind
  `offline_deterministic_reproductive_developmental_independent_unit_evidence_accounting`.
  It is pure-standard-library, offline, deterministic declared-record human/
  animal accounting with exact Decimal schedules, values, bounds, and support
  durations. It authenticates no provenance, runs no reproductive model,
  estimates no risk or incidence, converts no developmental age, and pools no
  species, arm, stratum, generation, stage, support context, litter, or lineage.
  The committed demo is visibly SYNTHETIC TEST-ONLY animal, empty/failing/
  `not_assessed`, explicitly artificial-womb scoped, and not biological evidence.
- **Eight-domain architecture.** D1 is parental fertility/reproductive function;
  D2 germline editing/reproductive lineage; D3 mating/conception/in-utero
  pregnancy; D4 ex-utero embryo/fetal support; D5 pregnancy loss/developmental
  attrition; D6 birth/litter outcomes; D7 offspring growth/development; and D8
  offspring fertility/multigenerational reproduction. Typed parent, mating,
  pregnancy, birth-cohort, conceptus, support-episode, offspring, generation,
  lineage, and stage-transition registries preserve native lifecycle identity.
  D1 requires gamete/endocrine/organ and functional fertility; D2 separates
  intended/bystander/off-target/mosaic/transmission measurements from genotype/
  PGT proxies; D3 keeps mating, implantation, pregnancy, placenta, and maternal–
  fetal scopes distinct; D4 derives its required support-survival role from
  preimplantation, postimplantation, or artificial-womb support; D5 conserves
  stage-resolved loss and complete ascertainment; D6 retains human birth/animal
  litter, live birth, stillbirth, congenital defect, and neonatal disposition;
  D7 requires longitudinal survival, growth, organ/neurodevelopment, function,
  and reproductive maturation; and D8 requires descendants' own mating,
  pregnancy, birth, and offspring records rather than F1 genotype persistence.
- **Lifecycle and exposure anchors.** Generations form a contiguous F0–Fn chain;
  F0 records found their own lineages, and F1+ genetic parents require one-to-one
  `source_offspring_id` plus `reproductive_maturation` origins. Whenever D8 is
  applicable or any applicable treated experimental evidence exists,
  `direct_exposure_generation_ids` must identify exactly the sole F0 founding
  exposure generation. Parent roles, genetic sire/dam, gestational carrier,
  rearing, conception, embryo transfer, support, birth allocation, birth, and
  reproductive-maturation edges are acyclic, endpoint/role/scope checked, and
  cannot be relabeled across generations. D8 independently requires F1 and F2
  own-reproduction scope; F1 transmission is not F2 or multigenerational safety.
- **Direct measurement, QC, controls, and lifecycle consistency.** Dataset,
  domain, formulation, cluster, lineage, subject, assay, observation, and QC
  provenance/directness are independently checked. Role-specific native assays
  require shared and domain-specific QC, species/reagent/matrix/stage agreement,
  exact schedules, and native units. Active formulations must be active and
  component-distinct from comparator formulations; treated and matched negative
  controls cannot be replaced by comparator-only or positive-hazard records.
  Cross-record checks close outcome contradictions for nonconception, pregnancy
  loss/zero litter, resorption, support survival/death, live birth, stillbirth,
  neonatal death, surviving offspring, destructive sampling, terminal timing,
  and positive/negative observations. Live-born conceptuses require exactly one
  offspring and birth edge.
- **Independent components and completers.** Every required scope, requirement,
  and exact time retains typed subjects and exact observation coverage. Two
  independent clusters per requirement/scope and two common completer clusters
  across mandatory requirements are a **record-completeness floor, not
  statistical power**. Run/litter/recipient/rearing clustering uses connected
  components: D3 shared recipients; D4 transitive culture/device runs; D6
  assignment/litter/recipient/pregnancy/birth allocation; D7 actual rearing plus
  birth components; and D8 independently founded lineages. Siblings, cousins,
  repeated matings, technical repeats, device/culture runs, and survivor-only
  stitching never create independent n. D7 requires at least two longitudinal
  times and surviving common completers; terminal metadata alone cannot create
  a completer.
- **Conservation and unknowns.** D5 exact native stage topology requires
  `allocated = advanced + lost + validly_excluded + unknown` with nonnull,
  disjoint, exhaustive categories, no duplicate stage allocation, and no
  post-allocation omission or founder pooling. Empty allocation is 0/0
  undefined, not 0%; null categories and unknown loss remain unknown; an
  explicitly conserved empty lost list is observed zero. Nonconception, zero
  litter, resorption, stillbirth, neonatal/early death, withdrawal, destructive
  sampling, valid exclusion, and follow-up loss remain visible rather than
  erasing denominators. Measured negative, observed-zero, and below-LOD/LOQ
  records retain separate native semantics and never imply safety, harm,
  absence, or survival.
- **Human and artificial-womb boundaries.** Human D1/D3/D6/D7/D8 evidence must
  remain clinical; clinical mating-record applicability and rationale are paired,
  while animals cannot use that exemption and must retain source mating records.
  Human records are not forced into fabricated animal mating, biopsy, necropsy,
  housing, or interventions, but missing evidence still blocks and cannot be
  made complete by exemption. Preimplantation culture, postimplantation embryo
  support, and artificial-womb fetal support preserve exact entry/exit stages
  and positive native duration for support survival. Artificial-womb and embryo
  culture remain research models, never equivalent gestation, complete
  ectogenesis, human pregnancy readiness, clinical use, or intervention
  authorization. There are no plant claims, risk estimates, cross-species/
  generation/stage/support pooling, or developmental-age conversion.
- **Adversarial audit closures recorded by the implementation.** Native audit
  remediation closed outcome contradictions and global unknown/support/birth
  consistency; lineage roles and one-to-one descendant-parent origins;
  formulation component semantics and active-versus-control indistinguishability;
  run/litter/rearing/recipient connected-component clustering; conceptus
  lifecycle stage/outcome state machines and repeated support episodes;
  generation anchors independent of D8 applicability relabeling; mandatory roles
  enforced per exact arm/stratum/generation/support scope so comparators cannot
  fill treated omissions; and D4 observations/subjects exactly matching each
  requirement's support kind and developmental stages. Graph-wide resource scans
  include unselected/not-applicable observations and large direct-string
  preflight; iterative deep mapping/sequence encoding and exact comparison; and
  nonblocking FIFO/swap-race loader completion with deadline handling. Public
  assessment precharges before the second subject list; required-combination,
  candidate-scope, graph-work, blocking-reason, gap, collection, and
  streaming-output ceilings fail closed. No full-suite result is inferred from
  these focused closures.
- **Native claim ceiling and nonduplication.** Maximum native positive claim is
  exactly `eligible_for_scoped_human_review` only when every applicable domain
  is measured complete, at least one domain applies, genuine treated evidence
  exists, and no blocker remains; otherwise `none`. All eighteen reproductive,
  fertility, pregnancy, embryo/fetal, birth/litter, offspring/developmental,
  heritable/multigenerational, complete-ectogenesis, equivalent-gestation,
  clinical, pregnancy-readiness, and authorization flags remain false. Gonadal
  exposure/hormones/gametes are not fertility; genotype/PGT/editing/transmission
  is not development or heritable safety; support survival is not birth,
  offspring health, or complete ectogenesis. Somatic aging/function/exposure/
  immune modules do not establish reproductive or descendant outcomes; cosmetic
  and bioprinting claims remain unchanged.
- **Separate ledger adapter.** `basehub compose-safety-evidence-ledger --request
  examples/cross_model_safety_ledger/request_reproductive_developmental.json
  [--out <PATH>]` pins exact source bytes/SHA-256/scope and privately calls the
  native emitted-report validator exactly once per source, rebuilding through
  the private builder once without any public assessor, simulator, or
  calibrator. It retains all eight native snapshots and supports exactly eleven
  selectors: parent, mating, pregnancy, birth-cohort, conceptus, offspring,
  generation, support-episode, endpoint, unit, and assay IDs. Every nonempty
  selector kind conjoins within one observation occurrence before qualifying
  occurrences are unioned; unrelated registries, occurrences, generations,
  support contexts, or assignment/litter/device clusters cannot be stitched.
  Inadequate unions emit `reproductive_joint_occurrence_gap` and exact missing
  tuple IDs. QC-only/unselected/unobserved records remain visible with unique
  backfill pointers and cannot become measured coverage.
- Reproductive-only source parsing uses exact Decimal/bounded integers;
  reproductive-aware exact encoding, conditional nonclaims, limitations, and
  resource fields apply only when this schema participates, leaving legacy bytes
  unchanged otherwise. Aggregate candidate scopes are capped at 1,000,000,
  selector occurrences at 1,000,000, and selector/gap work at 8,000,000, all
  precharged before filtering; existing request/source/output ceilings remain.
  Duplicate/conflicting sources never select a winner. Both example claims stay
  negative controls: research completeness is `blocked_missing`/
  `not_assessed`, and biological/clinical is
  `blocked_biological_or_clinical_nonclaim`; both have `claim_supported: false`.
  Every biological/clinical/readiness flag remains false.
- **Independent focused signoffs and exact pins.** Native signoff is clean at
  **104/104 expectations** with **56 native tests**. Independent ledger review
  reports **no material findings** with **117 ledger tests**. The combined
  focused total is **173 tests**. Current exact new pins are native artifact
  `examples/cross_model_safety_ledger/reproductive_developmental_empirical.json`
  **101,914 bytes**, SHA-256
  `7fbbb72c63eedc51235ceedf091daa387f39ecc63a8a907fb56e2855994170b5`;
  request `examples/cross_model_safety_ledger/request_reproductive_developmental.json`
  **3,047 bytes**, SHA-256
  `69bb8161c3213c5ace920f2cac93499139c1730c8f2de5cf9e233134bbba0637`;
  and deterministic composed output **213,127 bytes**, SHA-256
  `4abec5bb42d125b7a927d041a21189751d0e632d298301afd884e70f1446dd64`.
  Focused legacy checks preserve all **17 prior artifact/request pins** and all
  **six prior composed outputs** unchanged. No digest is assigned to the
  synthetic input demo, and no legacy pin is rewritten.
- **Final release verification is GO after all fixes.** The earlier full run was
  superseded by a final full run after the native scope remediations. Final Ruff
  checking of `src`, `tests`, and `scripts` is clean. Full
  `PYTHONPATH=src python3 -B -m unittest discover -s tests -v` passed **1,076
  tests**. `python3 -B scripts/verify_hub.py` passed **1,076 tests**, verified
  **20 receipts**, **13 modalities**, and **2 vectors**, and reported **web
  bundle ok**. `git diff --check` is clean; deterministic native/composed double
  replay and no-clobber checks passed; all **17 prior artifact/request pins** and
  all **six prior composed outputs** remain preserved with no reproductive/
  developmental leakage; and the changed-file secrets scan is clean with no
  credentials found. The final independent release audit is **GO**, including
  **209/209 mandatory-role deletions blocked**, **40/40 role substitutions failed
  closed**, and mixed D4 stage cross-binding probes blocked. The focused history
  remains useful detail: **56 native tests**, **117 ledger tests**, **173 combined
  focused tests**, native signoff **104/104 expectations**, and independent
  ledger review with no material findings.
- **Wave 23 checkpoint configuration.** The configuration is branch
  `wave/reproductive-developmental-empirical-2026-12-19` with annotated tag
  `checkpoint/wave23-reproductive-developmental-empirical-2026-12-19`. No commit
  hash or push/publication assertion is embedded here; the external checkpoint
  manifest is the publication and remote-state record. The final pins above remain
  unchanged. No real measured dataset, biological result, safety conclusion, or
  clinical validation is added.

## 2026-12-19 wave 24: plant regeneration/generational empirical accounting and documentation (agent-run)

- This additive Wave 24 record is on branch
  `wave/plant-regeneration-generational-empirical-2026-12-19`, preserves all
  Wave 21–23 schemas, pins, and history, and remains single-repository work.
  The package version is additively `0.9.6`. The native guide is
  [`docs/PLANT_REGENERATION_GENERATIONAL_EMPIRICAL.md`](docs/PLANT_REGENERATION_GENERATIONAL_EMPIRICAL.md);
  the adapter and exact pins are also in
  [`docs/CROSS_MODEL_SAFETY_LEDGER.md`](docs/CROSS_MODEL_SAFETY_LEDGER.md).
  No sibling repository or `main` is changed by this work.
- **Exact native contract.** `basehub
  assess-plant-regeneration-generational-evidence --dataset
  examples/plant_regeneration_generational_empirical_demo.json [--out <PATH>]`
  accepts `baseevidence-plant-regeneration-generational-empirical-input/1` and
  emits `baseevidence-plant-regeneration-generational-empirical/1` with analysis
  kind `offline_deterministic_plant_regeneration_generational_independent_unit_evidence_accounting`.
  The separate composition is `basehub compose-safety-evidence-ledger --request
  examples/cross_model_safety_ledger/request_plant_regeneration_generational.json
  [--out <PATH>]`. Both are pure-standard-library, offline, deterministic,
  declared-record accounting with exact Decimal values and canonical JSON.
  Neither authenticates provenance nor creates biological evidence.
- **Seven native domains.** D1 is
  `plant_regeneration_generational_empirical.explant_callus_and_regeneration`;
  D2 `plant_regeneration_generational_empirical.plantlet_rooting_acclimatization_and_establishment`;
  D3 `plant_regeneration_generational_empirical.somaclonal_genomic_and_epigenomic_instability`;
  D4 `plant_regeneration_generational_empirical.regenerated_plant_phenotype_and_function`;
  D5 `plant_regeneration_generational_empirical.reproductive_development_and_fertility`;
  D6 `plant_regeneration_generational_empirical.clonal_propagation_and_cycle_stability`;
  and D7
  `plant_regeneration_generational_empirical.sexual_transmission_and_generational_outcomes`.
  No cross-species, arm, genotype, environment, protocol, generation, clonal/
  apomictic cycle, unit, efficacy, agronomic, ecological, or safety pooling is
  performed.
- **Native lifecycle and routes.** Direct organogenesis and direct somatic
  embryogenesis originate at the explant without fictitious callus or vessel
  ancestry; callus-mediated organogenesis and embryogenesis retain distinct
  actual cultures. Delivery routes are explicitly `in_planta`, `in_vitro`,
  `ex_vitro`, or `not_applicable`, agree with `delivery_used`, and anchor direct
  exposure at T0/clonal cycle zero. Tissue-culture direct embryogenesis is not
  direct in-planta editing.
- **Typed lineage and conserved denominators.** Thirteen biological registries
  preserve donors, explants, cultures, vessel runs, regeneration events, mosaic
  sectors, T0 plants, founding lines, ramets, propagation cycles, crosses, seed
  lots, and progeny lines. Acyclic endpoint-checked links preserve scope and
  exact sexual/clonal/apomictic indices; source labels cannot relabel machine
  indices. Every transition requires `allocated = advanced + resolved_loss +
  validly_excluded + unknown`, exact typed parent/child links, native loss
  reasons, and no post-allocation erasure. Empty allocation is 0/0 undefined,
  not 0%; unknown is never zero loss. Transition IDs are process definitions,
  not selectable unit IDs.
- **Independent components and completers.** Molecularly distinct events can
  share one donor/process component. Assignment, founding, seed family, typed
  lineage, culture/media/hormone/vessel/delivery/library/sequencing batches and
  their confounding are preserved. Every exact requirement/subject/time needs
  one eligible direct observation; two eligible connected components per
  requirement and two common completers per exact scope are a **completeness
  floor, never power**. Technical repeats, siblings, ramets, crosses, seeds,
  assays, images, plates, and libraries do not inflate `n`.
- **Controls, QC, and direct evidence.** Applicability derives exact per-arm/
  per-scope controls. Uncultured donor, culture-only, mock, delivery/route/
  vector/editor/guide, conventional clonal, and reproductive controls cannot be
  substituted across scopes. Null segregants are supplemental only. Self and
  reciprocal crosses retain exact parent direction; fertile testers require
  direct positive functional fertility including a successful self cross.
  Dataset/domain/assignment/batch/lineage/subject/assay/observation/QC
  provenance and directness are independently checked. Role-specific assays,
  species/reagent/matrix/stage matching, exact schedules, and general,
  quantitative, and domain QC fail closed.
- **Native outcomes remain distinct.** Roots are not establishment; viable
  off-types, null segregants, nonresponse, infertility, destructive sampling,
  valid exclusions, and unknown dispositions remain in denominators rather than
  being deleted. Destructive/terminal subjects are not longitudinal completers.
  WGS non-detection is not genomic or epigenomic stability, and molecular or
  single-visible-trait proxies are not whole-plant function. Below-LOD/LOQ is a
  bound, not zero/absence/stability; observed zero requires exact zero, a
  positive fully ascertained native denominator, and no LOD/LOQ.
- **Polyploid, persistence, and reproductive modes.** D3 whole-line completion
  requires resolved homeolog/haplotype and nonchimeric, non-mosaic/resolved,
  known nonmixed dosage; sector-specific evidence cannot substitute. D7 allele
  transmission/zygosity/segregation has equivalent resolution checks. Ongoing
  editor expression is required in D3/D6/D7, and vector use adds ongoing vector
  integration/expression with repeated direct measurements. Autonomous apomictic
  seed links advance a separate apomictic-cycle index while sexual generation
  remains zero; they cannot complete sexual D7. D6 requires post-founding cycles
  1 and 2; D7 requires T1 and T2+ sexual scopes and actual descendants' own
  reproduction. Populated requirements/observations marked N/A emit
  `populated_domain_marked_not_applicable` and block overall completeness.
- **Maximum claim and permanent nonclaims.** Native maximum is exactly
  `eligible_for_scoped_human_review` only with at least one applicable domain,
  every applicable domain measured complete with no blockers, and genuine treated
  direct measured evidence; otherwise `none`. The demo is visibly SYNTHETIC
  TEST-ONLY, 10,873 bytes, empty/failing, with all seven gates `not_assessed` and
  maximum `none`. Every readiness flag remains false: biological validation;
  agronomic/field efficacy; ecological/heritable safety; environmental-release
  readiness; human relevance; clinical safety/efficacy/readiness; lifespan
  extension; rejuvenation; and intervention authorization. Food/feed safety and
  cultivar/commercial readiness are likewise not established. Plant phenotype is
  not field efficacy, and no composite agronomic/ecological score or human aging
  transfer is computed.
- **Nonduplication.** Wave 21 retains plant exposure, persistence/clearance, and
  environmental release in
  [`docs/ORGANISMAL_EXPOSURE_EMPIRICAL.md`](docs/ORGANISMAL_EXPOSURE_EMPIRICAL.md).
  Wave 23 remains human/animal reproductive/developmental accounting in
  [`docs/REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL.md`](docs/REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL.md).
  Field/multi-season performance, environmental release, food/feed assessment,
  ecological/heritable safety, and cultivar/commercial readiness remain separate.
  The three existing plant catalog records remain abstract-only indexed metadata;
  no denominators or outcomes are inferred.
- **Source-rationale only.** The guide uses PMC7401131/DOI
  `10.1104/pp.19.01194` only as a secondary review; PMC6587709/DOI
  `10.1111/pbi.13020` as shared-founder T1 with four confirmed off-targets, not
  zero; DOI `10.3389/fpls.2022.883847` as tissue-culture direct somatic
  embryogenesis with selection escapes/`MR` infertility, not in-planta editing;
  wheat DOI `10.1186/s13007-019-0503-z` only with correction DOI
  `10.1186/s13007-019-0540-7`, without superseded protocol values; DOI
  `10.1007/s00299-026-04057-4` cautiously as online-first review with conflicting
  2026/2027 metadata; DOI `10.1371/journal.pgen.1010479` as Arabidopsis organ/
  factor-specific epigenetic persistence, not CRISPR/crop proof; PMC11628256/DOI
  `10.3389/fpls.2024.1496861` as diploid-potato mosaic/ongoing editing, not
  commercial tetraploid stability; and rice DOI `10.7554/eLife.00354` as sexual-
  generational epigenetic persistence, not universal phenotype/rate. Apomixis
  gates cite DOI `10.3389/fpls.2023.1225775`, `10.1007/s00497-024-00499-6`, and
  `10.3390/plants11131639`; in-planta germline boundaries cite PMC6954279 and
  PMC6158239; functional fertilization cites PMC5853877. These sources motivate
  gates only and never validate the synthetic demo or establish biological,
  agronomic, ecological, food/feed, clinical, or readiness claims.
- **Strict parser, output, and exact ceilings.** The regular-file UTF-8 loader
  rejects duplicate keys, nonfinite values, invalid structure, and excessive
  resources; integers parse in nine-digit chunks and decimals remain exact.
  Canonical output is sorted, strict-finite JSON with a trailing newline after
  full emitted-report revalidation. Native limits are 32,000,000 input bytes,
  64,000,000 output bytes, JSON nesting 128, 1,000,000 nodes, 4,000 integer/
  decimal digits and absolute decimal exponent, magnitude `1e300`, 128 arms,
  16 species IDs and 128 each genotype/environment/protocol IDs per domain,
  128 generation/cycle/mode scopes, 4,096 assignment clusters and each biological
  registry, 4,096 process batches and transitions, 65,536 lineage links, 4,096
  requirements and assays, 65,536 QC records and observations total, 4,096
  observations per subject, 128 schedule assessments, 1,000,000 required
  combinations/candidate scopes/typed graph work, 20,000 blocking reasons, and
  512 retained gaps per domain with counts/truncation retained.
- **Ledger selectors and occurrence conjunction.** Plant requirements accept
  exactly 15 selector kinds: `donor_ids`, `founder_ids`, `culture_ids`,
  `assignment_cluster_ids`, `lineage_ids`, `generation_ids`, `clonal_cycle_ids`,
  `explant_ids`, `propagule_ids`, `cross_ids`, `seed_ids`, `endpoint_ids`,
  `assay_ids`, `unit_ids`, and `qc_ids`. Each nonempty selector kind must match
  within one native observation-assessment occurrence before qualifying
  occurrences are unioned and deduplicated for requested-ID coverage. Missing
  unions emit `plant_regeneration_joint_occurrence_gap` and exact `kind:id`
  members. QC-only, comparator-only, shared-ID, ancestor/descendant, cross-source,
  cross-arm, cross/seed, cycle, and generation stitching fail closed. QC-only and
  unobserved identifiers retain unique not-assessed backfills and cannot become
  measured coverage.
- **Composer limits and private validation.** The adapter privately invokes the
  native emitted-report validator once per plant source and the private builder
  once, with no public assessor, simulator, or calibrator. It retains exact
  Decimal/native mirrors only for participating plant sources and leaves legacy
  bytes unchanged otherwise. Aggregate candidate scopes are capped at 1,000,000,
  selector occurrences at 1,000,000, and selector/gap work at 8,000,000, all
  precharged before filtering. Existing limits remain request 4,000,000 bytes,
  source 64,000,000 bytes, aggregate sources 128,000,000 bytes, composed output
  32,000,000 bytes, 16 reports, 32 claims, 64 requirements per claim, 256 total
  requirements and IDs per selector array, JSON nesting 128, and 120 source pairs.
- **Deterministic output and no-clobber.** Native stdout/file bytes are identical
  canonical JSON after validation and bounded encoding. Exclusive native creation
  preserves existing, dangling-symlink, and racing outputs. Composition validates
  and encodes before using a same-directory temporary file, flush/fsync, and
  exclusive hard link. Replays require fresh paths and byte-identical output;
  reused paths must fail closed without altering prior bytes.
- **Observed focused verification and exact pins.** Native independent semantic/
  security/release signoff is **GO with 116/116 tests**. Plant ledger independent
  functional audit is **GO with 17/17 tests**. The full focused cross-model
  ledger suite passed **134/134 tests**, and Ruff checks on the changed
  implementation/test files passed. Different-hash-seed native/composed double replays were byte-
  identical, stdout matched files, and no-clobber was preserved. The adversarial
  record reports **874/874 transition deletions blocked** and **789/789 scope-role
  deletions blocked**. All **19 prior artifact/request pins** and all **7 prior
  composed output pins** are preserved. Exact new pins are native
  `examples/cross_model_safety_ledger/plant_regeneration_generational_empirical.json`
  **93,721 bytes**, SHA-256
  `4e32df7f1961486cd31f10645dfded6489cf8cb4c30cae8cec65ce6c64495f02`;
  request `examples/cross_model_safety_ledger/request_plant_regeneration_generational.json`
  **2,928 bytes**, SHA-256
  `e4fda03e5a002f94a218e65831c76410d1798b161a7338f43c05f58cf2f88927`;
  and composed output **205,019 bytes**, SHA-256
  `56dfa42fb950f968b7dc4fb8069b941c867088620b7fe1752918e75eeb15c0ea`.
  The visibly synthetic input demo has no replay-pin hash.
- **Observed final full verification after final remediation.** `uvx ruff check
  src tests scripts` passed. `PYTHONPATH=src python3 -B -m unittest discover -s
  tests -v` reported **1,209 tests OK in 1167.041s**, including native
  **116/116**, plant ledger **17/17**, and full ledger **134/134**.
  `python3 -B scripts/verify_hub.py` reported **1,209 tests OK in 1152.387s**,
  with **20 receipts**, **13 modalities**, **2 vectors**, and **web bundle OK**.
  Independent `PYTHONHASHSEED=0/1` native and composed replay was exact: stdout
  equaled files, and every no-clobber retry returned exit 2 with empty stdout and
  an unchanged destination. All **19 prior artifact/request hashes** and **7
  prior composed hashes** remained unchanged under both seeds; no-plant outputs
  lacked plant vocabulary. `git diff --check` was clean. The 21-path secrets
  review found only the descriptive `ANALYSIS_KIND` constant as a false positive,
  with no credentials. Focused commands remain
  `PYTHONPATH=src python3 -B -m unittest
  tests.test_plant_regeneration_generational_empirical -v` and
  `PYTHONPATH=src python3 -B -m unittest tests.test_cross_model_safety_ledger -v`.
  Final logs are `/tmp/kilo/wave24-readonly-9YitH1sI/replay-summary.json`,
  `unittest-full.stderr`, `verify-hub.stdout`, and `verify-hub.stderr` in that
  directory.
- **Proposed checkpoint configuration.** Branch
  `wave/plant-regeneration-generational-empirical-2026-12-19` (the current working
  branch) with annotated tag
  `checkpoint/wave24-plant-regeneration-generational-empirical-2026-12-19`.
  **No checkpoint commit, annotated tag, or push has been created or performed;
  the tag has not been created or pushed.** The external checkpoint manifest is
  the publication and remote-state record. This Wave 24 work is agent-run research
  accounting only: no real measured dataset, wet-lab work, owner independent
  review, biological validation, agronomic/field efficacy, ecological/heritable or
  food/feed safety, cultivar/commercial/environmental-release readiness, human
  clinical result, lifespan/rejuvenation result, or authorization is added.

## 2026-12-21 wave 25: longevity/aging empirical accounting, ledger integration, and release documentation (agent-run)

- **Release scope and branch.** This additive Wave 25 record supersedes the
  former optional longevity follow-up with the implemented native assessor,
  separate exact-byte ledger adapter, and version `0.9.7` release documentation
  on branch `wave/longevity-aging-empirical-2026-12-21`. It preserves Wave 19
  organismal function, Wave 22 immune pathology, Wave 23 reproductive/
  developmental accounting, Wave 24 plant accounting, all earlier schemas and
  pins, and all no-longevity output bytes/vocabulary. No sibling repository or
  `main` is changed. The native guide is
  [`docs/LONGEVITY_AGING_EMPIRICAL.md`](docs/LONGEVITY_AGING_EMPIRICAL.md), and
  the adapter contract is in
  [`docs/CROSS_MODEL_SAFETY_LEDGER.md`](docs/CROSS_MODEL_SAFETY_LEDGER.md).
- **Exact native and composition contracts.** `basehub
  assess-longevity-aging-evidence --dataset examples/longevity_aging_empirical_demo.json
  [--out <PATH>]` accepts `baseevidence-longevity-aging-empirical-input/1` and
  emits `baseevidence-longevity-aging-empirical/1` with analysis kind
  `offline_deterministic_longevity_aging_independent_unit_evidence_accounting`.
  The separate composition is `basehub compose-safety-evidence-ledger --request
  examples/cross_model_safety_ledger/request_longevity_aging.json [--out <PATH>]`.
  Both are pure-standard-library, offline, deterministic declared-record
  accounting. The adapter privately invokes the native emitted-report validator
  exactly once per source; it invokes no public assessor, simulator, or
  calibrator and creates no biological evidence.
- **Five scope decisions.** D1 is
  `longevity_aging_empirical.full_survival_and_lifespan`; D2
  `longevity_aging_empirical.longitudinal_healthspan_and_frailty`; D3
  `longevity_aging_empirical.challenge_specific_resilience_and_recovery`; D4
  `longevity_aging_empirical.late_life_pathology_and_cause_of_death`; and D5
  `longevity_aging_empirical.post_withdrawal_durability_with_survival_and_pathology`.
  Independent people/animals, not visits, assays, cages, litters, runs, or
  repeats, contribute organism `n`; two independent organisms/components are a
  completeness floor, never power. Exact allocation, terminal/risk conservation,
  native chronology, direct function/frailty components, challenge-specific
  recovery, complete pathology/cause ascertainment, and withdrawal survival/
  pathology mirrors fail closed. Source aggregates remain insufficient inventory.
- **No transfer or claim promotion.** Progeroid, ordinary-aging, non-mammalian,
  mammalian, animal, and human scopes remain disjoint. There is no evidence
  import from Wave 19 function, Wave 22 immune, Wave 23 reproductive/developmental,
  or any other module; no age conversion, survivor/comparator substitution,
  cross-species/model transfer, pooled survival/frailty model, or composite
  longevity score. Native and composed research can reach only
  `eligible_for_scoped_human_review`. The demo is visibly SYNTHETIC TEST-ONLY,
  empty/failing/`not_assessed`; composed research is `blocked_missing/false` and
  biological/clinical is `blocked_biological_or_clinical_nonclaim/false`. No
  survival benefit, lifespan/healthspan extension, rejuvenation, ordinary-aging
  reversal, resilience/recovery benefit, safety, efficacy, clinical readiness,
  or intervention authorization is established.
- **Thirty exact selector families.** Longevity/aging requirements accept only
  these exact unique selector keys, with every nonempty kind conjoined within
  one native occurrence before qualifying occurrences are unioned and
  deduplicated for requested-ID coverage:
  - independent organism/allocation: `unit_ids`, `arm_ids`, `stratum_ids`,
    `site_ids`, `assignment_component_ids`, `cage_ids`, `litter_ids`,
    `husbandry_ids`, `challenge_run_ids`;
  - survival/risk/terminal: `risk_interval_ids`, `source_aggregate_ids`,
    `terminal_disposition_unit_ids`;
  - requirement/observation chain: `requirement_ids`, `assay_ids`, `qc_ids`,
    `observation_ids`, `challenge_ids`;
  - pathology/function: `pathology_ids`, `organ_ids`, `disease_ids`,
    `cause_pathology_ids`, `frailty_item_ids`;
  - native batches: `assay_batch_ids`, `necropsy_batch_ids`; and
  - D5 mirrors: `mirrors_requirement_ids`, `mirrors_assay_ids`,
    `mirrors_qc_ids`, `mirrors_observation_ids`, `mirrors_pathology_ids`,
    `mirrors_interval_ids`.

  Observation, pathology, risk-interval, terminal-disposition, and source-
  aggregate occurrences are never stitched together or across sources, arms,
  strata, sites, challenges, phases, or times. QC-only promotion, unobserved
  backfill, shared-ID substitution, best-of-N selection, and registry joins do
  not satisfy coverage. The withdrawal design remains a scoped singleton; no
  nonexistent withdrawal-design selector is invented.
- **Two-phase preflight and deterministic output.** Conditional composer budgets
  are 1,000,000 candidate scopes, 1,000,000 selector occurrences, and 8,000,000
  selector/gap work units. Adapter preflight separately caps aggregate status
  records at 1,000,000, status work at 8,000,000, and conservative serialized
  lower-bound bytes at 32,000,000 before any occurrence/context/status/domain
  materialization. Exact nested identifier/backfill plans supply the charges and
  are rechecked during materialization. Generic request/source/output caps stay
  unchanged. Canonical strict-finite JSON, stdout/file equality, exclusive
  no-clobber/race/dangling-symlink handling, and malformed-input no-output
  behavior are retained. Valid and invalid nonempty shared-challenge reports
  replay byte-exactly under `PYTHONHASHSEED=0`, `PYTHONHASHSEED=1`, and `PYTHONHASHSEED=42`.
- **Implementation, test, example, and documentation files.** Native/adapter/CLI
  implementation is in `src/baseevidence/longevity_aging_empirical.py`,
  `src/baseevidence/cross_model_safety_ledger.py`, and `src/baseevidence/cli.py`.
  Focused tests are `tests/test_longevity_aging_empirical.py` and
  `tests/test_cross_model_safety_ledger.py`. Examples are
  `examples/longevity_aging_empirical_demo.json`,
  `examples/cross_model_safety_ledger/longevity_aging_empirical.json`, and
  `examples/cross_model_safety_ledger/request_longevity_aging.json`; no composed
  output file is committed. Scientific/application/adapter documentation is in
  `docs/LONGEVITY_AGING_EMPIRICAL.md`,
  `docs/CROSS_MODEL_SAFETY_LEDGER.md`, and
  `applications/regenerative-medicine-and-aging.md`; release history is in
  `README.md`, `REPORT.md`, and this file. Only `pyproject.toml` and
  `src/baseevidence/__init__.py` carry the additive `0.9.7` implementation
  version bump. No catalog, case-study, receipt, vector, web bundle, or pinned
  no-longevity artifact is broadened or rewritten.
- **Independent native and ledger audits.** Native independent semantic/security
  review is **GO after remediation with 49/49 native tests**. Ledger independent
  semantic/security review is **GO after two-phase preflight and deterministic
  replay remediation**, with **19/19 longevity ledger tests** and the complete
  focused `tests.test_cross_model_safety_ledger` suite at **153/153**. Review
  coverage includes all 30 selectors and wrong-domain paths, once-per-source
  private validation, forged mirrors, exact Decimal/native resource mirrors,
  anti-distributed/cross-occurrence attacks, QC-only/unobserved backfills,
  aggregate/nested/output preflight boundaries, scope-mismatch precedence,
  valid/invalid seed-0/1/42 replay, and output failure behavior. These are
  focused results, not repository-wide verification.
- **Exact pins and legacy preservation.** Native artifact
  `examples/cross_model_safety_ledger/longevity_aging_empirical.json` is
  **33,160 bytes**, SHA-256
  `c66c966113e8dabfca5e55a7c26645a6bf8b76844e1fc830420bdffdbdc109e2`;
  request `examples/cross_model_safety_ledger/request_longevity_aging.json` is
  **2,169 bytes**, SHA-256
  `e8c9537b434b77620df100cc31cd80761e73a8cf0458559524f9d97c90e26cde`;
  deterministic composed request stdout is **129,002 bytes**, SHA-256
  `81eacf6ae1a4953694d5784b3df414554bba7dbe894a475ed09670833e032f5d`.
  The synthetic input demo has no replay-pin hash. All **21 legacy artifact/
  request pins plus 8 legacy composed pins** are unchanged. The new inventory
  is **23 artifact/request pins plus 9 composed pins**. No-longevity reports
  retain exact legacy bytes and contain no longevity vocabulary.
- **Proposed checkpoint configuration; not executed.** Branch
  `wave/longevity-aging-empirical-2026-12-21` with proposed annotated tag
  `checkpoint/wave25-longevity-aging-empirical-2026-12-21` and proposed external
  manifest
  `/workspace/checkpoint-manifest-base-editing-hub-wave25-longevity-aging-empirical-2026-12-21.json`.
  **No checkpoint commit, annotated tag, manifest, or push has been created or
  performed; the proposed tag has not been created or pushed.** Publication,
  remote-state evidence, and any checkpoint decision remain with the verification
  and checkpoint agents.
### Final Wave 25 post-remediation verification — GO

**FINAL TREE VERIFIED AFTER THE LATE-LIFE LOWER-BOUND REMEDIATION.**

- `uvx ruff check src tests scripts`: **PASS** (wall **1.441s**).
- `PYTHONPATH=src python3 -B -m unittest discover -s tests -v`: **1,277 tests OK** (test **931.370s**; wall **933.637s**).
- `python3 -B scripts/verify_hub.py`: **1,277 tests OK**, `tests_ok:true` (test **893.074s**; wall **895.612s**); **13 modalities**, **20 receipts**, **2 vectors**, and **web bundle OK**.
- Focused results: **49/49 native tests**, **19/19 longevity ledger tests**, and **153/153 full ledger tests**.
- Independent CLI replay under `PYTHONHASHSEED=0`, `1`, and `42`: stdout equaled file bytes and outputs were cross-seed exact. Native artifact `examples/cross_model_safety_ledger/longevity_aging_empirical.json` is **33,160 bytes**, SHA-256 `c66c966113e8dabfca5e55a7c26645a6bf8b76844e1fc830420bdffdbdc109e2`; request `examples/cross_model_safety_ledger/request_longevity_aging.json` is **2,169 bytes**, SHA-256 `e8c9537b434b77620df100cc31cd80761e73a8cf0458559524f9d97c90e26cde`; deterministic composed output is **129,002 bytes**, SHA-256 `81eacf6ae1a4953694d5784b3df414554bba7dbe894a475ed09670833e032f5d`. No-clobber returned **exit 2** with **zero stdout** and an unchanged destination.
- All **21 legacy artifact/request pins plus 8 legacy composed pins** are unchanged; current inventory is **23 artifact/request pins plus 9 composed pins**. No-longevity exact bytes and vocabulary are preserved.
- `git diff --check` is clean, with **160 local link targets and 0 missing** and **0 whitespace issues**. The secrets scan had only descriptive `ANALYSIS_KIND` and `PREFIX` false positives; **no credentials** were found.
- Logs: `/tmp/kilo/wave25-final-readonly-XUiygx` and `/tmp/kilo/wave25-final-readonly-XUiygx/replay-p49hhwp2`.
- Final release-candidate re-audit is **GO after the inclusive D4/D5 late-life lower-bound fix**, with **49 native tests** and **5/5 targeted closure probes**.

The proposed checkpoint remains **not created or pushed** until the publication step; it is **not complete**. This Wave 25 work adds agent-run research accounting only: no real measured dataset, wet-lab work, owner independent source review, biological validation, survival/lifespan/healthspan/resilience benefit, rejuvenation, ordinary-aging reversal, safety, clinical efficacy/readiness, or intervention authorization.

## 2026-12-22 wave 26: cutaneous regenerative-repair empirical accounting, ledger integration, and release documentation (agent-run)

- **Release scope and branch.** This additive Wave 26 release-candidate record adds
  the native `assess-regenerative-repair-evidence` assessor, separate exact-byte
  `compose-safety-evidence-ledger` integration, and version `0.9.8` release
  documentation on branch `wave/regenerative-repair-empirical-2026-12-21`. It
  preserves Wave 25 and all earlier text, schemas, and pins. No commit, tag, push,
  `main` update, or sibling-repository edit is performed; the worktree is left
  uncommitted for independent final release-candidate review. Native guide:
  [`docs/REGENERATIVE_REPAIR_EMPIRICAL.md`](docs/REGENERATIVE_REPAIR_EMPIRICAL.md);
  ledger contract: [`docs/CROSS_MODEL_SAFETY_LEDGER.md`](docs/CROSS_MODEL_SAFETY_LEDGER.md).
- **Exact native and composition contracts.** `basehub
  assess-regenerative-repair-evidence --dataset examples/regenerative_repair_empirical_demo.json
  [--out <PATH>]` accepts
  `baseevidence-regenerative-repair-empirical-input/1` and emits
  `baseevidence-regenerative-repair-empirical/1` with analysis kind
  `offline_deterministic_regenerative_repair_independent_unit_evidence_accounting`
  and scope key `regenerative_repair_empirical`. The separate composition is
  `basehub compose-safety-evidence-ledger --request
  examples/regenerative_repair_empirical_ledger_demo.json [--out <PATH>]`. Both
  are pure-standard-library, offline, deterministic declared-record accounting.
  The adapter privately revalidates each native source through native
  `_validate_emitted_report` exactly once per source; it invokes no public
  assessor, simulator, or calibrator and creates no biological evidence.
- **Seven cutaneous scope decisions (D1-D7).** D1
  `regenerative_repair_empirical.macroscopic_wound_closure_and_epithelial_coverage`;
  D2 `regenerative_repair_empirical.reepithelialization_and_tissue_architecture`;
  D3 `regenerative_repair_empirical.appendage_neogenesis_and_patterning`; D4
  `regenerative_repair_empirical.vascular_and_neural_integration`; D5
  `regenerative_repair_empirical.tissue_specific_function_and_mechanical_competence`;
  D6 `regenerative_repair_empirical.scar_fibrosis_contracture_and_adverse_remodeling`;
  D7 `regenerative_repair_empirical.post_withdrawal_repair_durability_and_reinjury_response`.
  Periodontal, limb, organ, and other noncutaneous targets, plus ex-vivo
  constructs/organoids, are outside native in-vivo eligibility.
- **Independent-unit/component accounting.** Organisms are independent n (or
  declared connected components); wounds, sites, limbs, digits, sections, fields,
  images, constructs, assays, technical replicates, cages, litters, housing,
  operators, runs, and repeated visits are nested and never inflate n. Reciprocal
  paired controls count the organism once. Union-find connects assignment, injury,
  housing, and batch aliases; cross-arm or asymmetric aliases block. Two independent
  organisms and two connected components per exact arm/stratum are a completeness
  floor, never power. Zero-site allocated organisms cannot disappear from
  denominators or common completers.
- **Missing/null vs measured zero; all-N/A/zero analysis sets.** Missing/null stays
  unknown; measured `observed_zero` is explicit quantitative zero only unbounded by
  LOD/LOQ; below-LOD/LOQ retains a null value with exact bound; measured negative
  results retain a non-null value. Analysis denominators derive from actual valid
  measured records; empty allocation yields `unknown_no_analysis_set`; missing/
  unknown/support-incompatible units or fewer than two organisms/components yield
  `insufficient`; `complete_with_declared_exclusions` still requires two organisms
  and two components. `0/0` is undefined, never zero percent/completion. All-N/A,
  wholly empty, or non-measured sets never promote; populated N/A blocks; zero
  adverse denominators never establish absence or safety.
- **Whole-occurrence conjunction and same-context mirrors.** Ledger requirements
  accept 73 exact selectors (11 source-level population/design/tissue/intervention
  selectors bound uniformly to the domain's occurrences plus 62 occurrence-level
  selectors). Whole-occurrence conjunction precedes deduplicated union across
  observation, adverse-record, and terminal-disposition occurrences; registries,
  occurrences, and sources are never stitched. Requirement/assay/QC/observation/
  adverse mirrors require same arm/stratum/cohort or same organism/wound-site scope
  and mirror time horizon; terminal mirrors are context-scoped and never use a
  domain-global union.
- **Observational/interventional separation and lifecycle.** `animal_in_vivo`,
  `human_observational`, `human_interventional`, and ineligible `ex_vivo_construct`
  remain separate with exact exposure/allocation classes; setting
  `randomized=false` cannot relabel researcher-assigned intervention as
  observational, and observed exposure cannot masquerade as assigned intervention.
  Human observational records cannot invent randomization, sham, cages, litters,
  housing, injury runs, research biopsies, or necropsies; randomization is not
  universally required. Withdrawal separately models cessation status, temporary/
  persistent supports, persistent durability phases, and implant lifecycle.
  Persistent phase/registry sets must be nonempty and exactly match; unassisted
  origin is per exact max of cessation, closed support removal, and measured implant
  removal; concurrent carryover yields null/unknown origin. Implant states
  `absent`/`present`/`removed`/`persistent` enforce exact support/removal identity;
  `removed` requires measured removal; post-removal persistent observations/adverse
  records block. No universal follow-up duration is imposed.
- **Resource projection, canonical JSON, and no-clobber CLI.** Native parsing/output
  enforce byte/depth/node/digit/string/magnitude and registry/work caps (32 MB
  input, 64 MB output, depth 128, 1,000,000 nodes, 4,096 organisms/components,
  262,144 observations, 1,000,000 required combinations/candidate scopes/index/
  graph work, 512 retained gaps per domain). Ledger preflights raw lifecycle items
  (512), raw lifecycle replication work (200,000), per-source category caps, and an
  exact non-underestimating source/report serialization projection (including full
  coverage records, contexts, mirrors, conflicts, and self-accounting) against the
  32 MB composed-output ceiling before coverage expansion and again during encoding.
  Output is compact, recursively sorted, strict-finite UTF-8 canonical JSON with
  exact decimal lexemes and one trailing newline, independent of locale. `--out`
  writes an invocation-private temp file, fsyncs, and atomically hard-links
  exclusively to the destination without ever clobbering existing files, dangling
  symlinks, or race winners; two full content passes verify bytes before stdout
  success, and errors exit 2 without traceback or partial stdout.
- **Legacy preservation.** All **23 pre-Wave26 artifact/request pins plus 9
  pre-Wave26 composed pins** remain byte-exact; the current inventory is **25
  artifact/request pins plus 10 composed pins**. No-regenerative composition
  preserves legacy bytes and contains no regenerative-repair vocabulary.
- **Independent audits.** Native scientific audit
  `ses_d666b06d9ffeNF59jo4VoCD1rD`: GO. Native semantic audit
  `ses_d666b4d8dffetRbt6NELPUUzd7`: GO. Native security audit
  `ses_d666b2de1ffe0YrWvOWoSCgjD0`: GO. Ledger semantic audit
  `ses_d63ccfa24ffeEUZDWXjzPfgLOY`: final GO after remediation. Ledger security
  audit `ses_d63cd3f80ffepROJuXt9XXk3Pi`: final GO after remediation.
- **Exact demo and complete TEST-ONLY replay pins.** Demo native artifact
  `examples/cross_model_safety_ledger/regenerative_repair_empirical.json` is
  **59,541 bytes**, SHA-256
  `b10067c0f0e8da21cae5b06b098d963fd3845a5bd06155448575fdfa79bc3bf4`; request
  `examples/regenerative_repair_empirical_ledger_demo.json` is **2,795 bytes**,
  SHA-256 `d0b6c51e917d56629211627c085eac5375fef0fdea2a7da20b0b303b995b710a`;
  deterministic composed stdout is **277,957 bytes**, SHA-256
  `d699aa60a477db8921be7c7b1d60ac70dfcde7d94a1a67cf137507a41913d84e` (no composed
  file committed). Complete TEST-ONLY fixture replay references (invented tests,
  not committed biological examples): animal artifact **3,416,870** bytes SHA-256
  `556115510e3f88f4f5a4711995a3011d6c603cdf5ebf756c50ee5997e346acd2`, composed
  **29,724,204** bytes SHA-256
  `ecda573def01da98c4776d3fdb0c5f5ab199dee11fd8a88c097efd67243713b4`;
  observational human artifact **3,156,612** bytes SHA-256
  `2412799e928a866a2b1bb603cdb7248eef7296d0cfef5d959ef352c4424e3ad8`, composed
  **25,158,548** bytes SHA-256
  `70e6879df46a852948d0d3b4dbf6d5b6bd868150d1f6bdcce1c29b718374075b`;
  interventional human artifact **3,156,617** bytes SHA-256
  `07bec86e2d7f90a1d94d2cf8011de7c71484447323bfee7714e0a2f319a86120`, composed
  **25,162,253** bytes SHA-256
  `eef349e786665d30cf01acb57c296ff439ed62aa62f28989f3bb907276209656`. No large
  generated complete report is committed. The committed demo/request are visibly
  SYNTHETIC TEST-ONLY empty/failing; research is `blocked_missing/false`,
  biological/clinical is `blocked_biological_or_clinical_nonclaim/false`, and max
  positive claim is exactly `eligible_for_scoped_human_review` (research
  completeness only, never readiness/efficacy/safety/cosmetic/regeneration/human
  translation). No ARRIVE 2.0, SYRCLE, or WRAHPS certification or biological
  validation is claimed.
- **Implementation, test, example, and documentation files.** Native/adapter/CLI
  implementation is in `src/baseevidence/regenerative_repair_empirical.py`,
  `src/baseevidence/cross_model_safety_ledger.py`, and `src/baseevidence/cli.py`.
  Focused tests are `tests/test_regenerative_repair_empirical.py` (83 tests) and
  `tests/test_wave26_regenerative_repair_ledger.py` (26 tests), with the existing
  `tests/test_cross_model_safety_ledger.py` suite at 153 tests. Examples are
  `examples/regenerative_repair_empirical_demo.json`,
  `examples/cross_model_safety_ledger/regenerative_repair_empirical.json`, and
  `examples/regenerative_repair_empirical_ledger_demo.json`; no composed output
  file is committed. Documentation is in
  `docs/REGENERATIVE_REPAIR_EMPIRICAL.md`,
  `docs/CROSS_MODEL_SAFETY_LEDGER.md`,
  `applications/regenerative-medicine-and-aging.md`, `README.md`, `REPORT.md`,
  and this file. Only `pyproject.toml` and `src/baseevidence/__init__.py` carry the
  additive `0.9.8` version bump.
- **Proposed checkpoint configuration; not executed.** Branch
  `wave/regenerative-repair-empirical-2026-12-21` with proposed annotated tag
  `checkpoint/wave26-regenerative-repair-empirical-2026-12-21` and proposed
  external manifest
  `/workspace/checkpoint-manifest-base-editing-hub-wave26-regenerative-repair-empirical-2026-12-21.json`.
  **No checkpoint commit, annotated tag, manifest, or push has been created or
  performed; the proposed tag has not been created or pushed.** Publication,
  remote-state evidence, and any checkpoint decision remain with verification and
  checkpoint agents.

### Final Wave 26 post-remediation verification — GO

**FINAL TREE VERIFIED AFTER ALL WAVE26 REMEDIATION ROUNDS.**

- `uvx ruff check src tests scripts`: **PASS**.
- Focused suites: **83/83 native tests** (38.670s), **26/26 Wave 26 ledger tests** (83.228s), and **153/153 existing full ledger tests** (289.314s).
- `python3 -B scripts/verify_hub.py`: **1,386 tests OK**, `tests_ok:true` (test **1636.709s**; wall **1641.392s**); **13 modalities**, **20 receipts**, **2 vectors**, and **web bundle OK**.
- `PYTHONPATH=src python3 -B -m baseevidence.cli --version`: `baseevidence 0.9.8`; `baseevidence.__version__` is `0.9.8`.
- Demo replay verified independently: native artifact **59,541 bytes**, SHA-256 `b10067c0f0e8da21cae5b06b098d963fd3845a5bd06155448575fdfa79bc3bf4`; request **2,795 bytes**, SHA-256 `d0b6c51e917d56629211627c085eac5375fef0fdea2a7da20b0b303b995b710a`; composed stdout **277,957 bytes**, SHA-256 `d699aa60a477db8921be7c7b1d60ac70dfcde7d94a1a67cf137507a41913d84e`.
- Focused suites verify exclusive no-clobber, stdout/file equality, cross-seed/reorder replay, exact projection/caps, and clean exit-2 malformed-input no-partial-stdout behavior. All **23 pre-Wave26 artifact/request pins plus 9 pre-Wave26 composed pins** remain byte-exact; current inventory is **25 plus 10**.
- `git diff --check`: clean; changed-documentation local links: **0 missing**.
- Logs: `/tmp/kilo/wave26-docs-rc/` (`test_regenerative_repair_empirical.log`, `test_wave26_regenerative_repair_ledger.log`, `test_cross_model_safety_ledger.log`, `verify-hub.stdout`, `verify-hub.stderr`, `verify-hub.time`).

## 2026-12-23 wave 27: combination-interaction empirical accounting, ledger integration, and release documentation (agent-run)

- **Release scope and branch.** This additive Wave 27 release-candidate record
  adds the native `assess-combination-interaction-evidence` assessor, separate
  exact-byte `compose-safety-evidence-ledger` integration, and version `0.9.9`
  release documentation on the existing branch
  `wave/combination-interaction-empirical-2026-12-22`. It preserves Wave 26 and
  all earlier text, schemas, and pins; publication refs are recorded in the
  external checkpoint manifests. Native guide:
  [`docs/COMBINATION_INTERACTION_EMPIRICAL.md`](docs/COMBINATION_INTERACTION_EMPIRICAL.md);
  ledger contract: [`docs/CROSS_MODEL_SAFETY_LEDGER.md`](docs/CROSS_MODEL_SAFETY_LEDGER.md).
  Only documentation/version files (`README.md`, `NEXT.md`, `REPORT.md`,
  `docs/CROSS_MODEL_SAFETY_LEDGER.md`, `docs/COMBINATION_INTERACTION_EMPIRICAL.md`,
  `applications/regenerative-medicine-and-aging.md`, `pyproject.toml`, and
  `src/baseevidence/__init__.py`) are edited by this slice; implementation,
  tests, examples, data, web bundle, and sibling repositories are untouched.
- **Exact native and composition contracts.** `basehub
  assess-combination-interaction-evidence --dataset JSON [--out PATH]` accepts
  `baseevidence-combination-interaction-empirical-input/1` and emits
  `baseevidence-combination-interaction-empirical/1` with analysis kind
  `offline_deterministic_combination_interaction_independent_unit_evidence_accounting`
  and scope key `combination_interaction_empirical`. The separate composition is
  `basehub compose-safety-evidence-ledger --request
  examples/combination_interaction_empirical_ledger_demo.json [--out PATH]`.
  Both are pure-standard-library, offline, deterministic declared-record
  accounting. The adapter privately revalidates each native source through native
  `_validate_emitted_report` exactly once per source; it invokes no public
  assessor, simulator, or calibrator and creates no biological evidence.
- **Five ordered noncompensating domains (D1-D5).** D1
  `combination_interaction_empirical.component_resolved_design_allocation_and_exposure_attribution`;
  D2 `combination_interaction_empirical.component_specific_pharmacology_and_overlap_exposure`;
  D3 `combination_interaction_empirical.genomic_instability_clonal_expansion_and_neoplasia`;
  D4 `combination_interaction_empirical.multi_system_adverse_outcomes_and_functional_harm`;
  D5 `combination_interaction_empirical.post_cessation_resolution_rechallenge_and_late_onset_surveillance`.
  Exactly two components remain distinct across component-member and exact
  A/B/AB/control regimen contexts; animal, human observational, and human
  interventional designs stay separate; independent units, typed claim targets
  and contrast support, first-coexposure/initiation-order clocks, persistent
  editor/vector/edit/downstream states, and unexpected/competing-terminal records
  retained without scheduled-coverage substitution fail closed.
- **Maximum claim and nonclaims.** The maximum positive claim is exactly
  `eligible_for_scoped_human_review` (research evidence completeness only).
  No biological, clinical, safety, efficacy, interaction, synergy/additivity/
  antagonism, DDI, PK, readiness, or treatment-recommendation claim and no effect
  estimation is produced; all such flags stay false. Unknown is not zero; below-
  LOD/LOQ bounds are not zero; adverse outcomes remain measured research
  accounting, not safety. The current in-tree examples are visibly SYNTHETIC TEST-ONLY
  empty/failing; complete measured-looking fixtures are invented tests only, not
  datasets or results.
- **Exa-assisted source discovery.** Exa-assisted source discovery reviewed
  **135 sources across three focused research passes**. Ground claims in the
  primary FDA/EMA/ICH and peer-reviewed methodology sources listed in the native
  guide; search results are not authority and this is not owner review.
- **Ledger semantics.** The adapter uses 61 exact selectors (7 source-level) with
  whole-occurrence conjunction before deduplicated union, exact source-digest
  namespacing, one private native validation per source, strict symbolic
  size/Unicode/Decimal parity, constructor-free exact/minus-one caps, distinct
  complete aggregate caps, and exact projection counts. Mixed legacy plus
  combination replay is byte-exact, and a native-valid `rechallenge=None` input
  is blocked at D5 with `rechallenge_not_declared` without crashing.
- **Focused verification and audits.** Observed focused evidence: native
  **41/41** tests, Wave 27 ledger **21/21** tests, existing full
  `tests.test_cross_model_safety_ledger` **153/153** tests, and focused Ruff
  clean. Independent native semantic/security/documentation audits are **GO**;
  the independent ledger semantic/resource audit is **GO**.
- **Legacy preservation and exact pins.** All **25 pre-Wave27 artifact/request
  pins plus 10 pre-Wave27 composed pins** remain unchanged; current inventory is
  **27 artifact/request pins plus 11 composed pins**. Exact Wave 27 pins: native
  demo input `examples/combination_interaction_empirical_demo.json` **10,697
  bytes**, SHA-256
  `af2aeb57c78d624a1522663dff53fa39f6993f24825d541d693d79bb6db36b91`; native
  artifact `examples/cross_model_safety_ledger/combination_interaction_empirical.json`
  **41,063 bytes**, SHA-256
  `12556494ef0eb42fb1c12c9ea1a6538913aa9ccba58c24a1f022dddd7d9c553f`; ledger
  request `examples/combination_interaction_empirical_ledger_demo.json` **2,503
  bytes**, SHA-256
  `1be424167c6d04b8392611ee229c772c1bb87b159d3309a420d6ea0004af7652`; and
  deterministic composed request stdout **202,334 bytes**, SHA-256
  `804a8cb14541f27081dddf96384ebd677d64723bbbdba45e4b208d32c3b4d344` (no
  composed output file is committed).
- **Final verification — GO.** Evidence is under
  `/tmp/kilo/wave27-final-verification/`: full discovery **1,448 tests OK** in
  **1393.389s** (`02-unittest-full.log`); `scripts/verify_hub.py` **1,448 tests
  OK** in **1397.779s** with **13 modalities**, **20 receipts**, **2 vectors**,
  `tests_ok=true`, and `web_bundle_status=ok` (`03-verify-hub-full.log`);
  stable-copy Ruff reports `All checks passed`. Focused suites remain native
  **41/41**, Wave 27 ledger **21/21**, and existing ledger **153/153**.
  Independent replay **PASS run_count=8** with different `PYTHONHASHSEED` and
  recursive reorder byte-identical and stdout matching `--out`; CLI edge probe
  **PASS 10/10 checks across 12 records** (existing, race, dangling, malformed
  refusal exit 2 + empty stdout, no clobber, nested stdout==file); resource
  probes passed at exact/minus-one boundaries (composed **202,334/202,333**,
  strict adapter **15,310,341/15,310,340**), and `rechallenge=None` is
  deterministically blocked across seeds 0/1/42. All **25/25 artifact/request**
  and **10/10 composed** legacy pins are unchanged with no legacy new-vocabulary
  leakage. Package `0.9.9` sdist/wheel built and inspected; install/import/help/
  native/composed smoke passed Python 3.12.3 and 3.15.2 (native **41,063** bytes
  SHA-256 `12556494...`; composed **202,334** bytes SHA-256 `804a8cb1...`;
  stdout==file); the setuptools `project.license` deprecation is a nonfatal
  historical packaging warning. Scoped `git diff --check` is clean, **187**
  local links have **0** missing, secret hits were reviewed as descriptive false
  positives, **16** intended paths changed, and `main`/`origin/main` remain
  `4e74ef6ac5e09f4a900bd1d0cf8004ae190bebf8`. Final documentation wording/
  claim-surface audits and independent native/ledger semantic/resource/
  implementation audits are **GO**.
- **Checkpoint configuration for publication:**
  `checkpoint/wave27-combination-interaction-empirical-2026-12-23` on existing
  branch `wave/combination-interaction-empirical-2026-12-22`. Publication refs
  are recorded in the external checkpoint manifests. The `origin/main` baseline
  remains `4e74ef6ac5e09f4a900bd1d0cf8004ae190bebf8`.

## 2026-12-24 wave 28: genomic-instability/oncogenic empirical accounting, ledger integration, and release documentation (agent-run)

- **Release scope and branch.** This additive Wave 28 release record
  (review-remediation verification GO at code HEAD
  `2fc43001891c563dddb6e58b863e4d6be678947c`; planned checkpoint designation
  `checkpoint/wave28-review-remediation-2026-12-24`) adds
  the native
  `assess-genomic-instability-oncogenic-evidence` assessor,
  separate exact-byte `compose-safety-evidence-ledger` integration, and version
  `0.10.0` release documentation on the existing branch
  `wave/genomic-instability-oncogenic-empirical-2026-12-23`. It preserves Wave
  27 and all earlier text, schemas, and pins. Native guide:
  [`docs/GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL.md`](docs/GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL.md);
  ledger contract: [`docs/CROSS_MODEL_SAFETY_LEDGER.md`](docs/CROSS_MODEL_SAFETY_LEDGER.md).
  This review-remediation documentation record edits only
  `docs/GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL.md`,
  `docs/CROSS_MODEL_SAFETY_LEDGER.md`, `README.md`, `NEXT.md`, `REPORT.md`, and
  `applications/regenerative-medicine-and-aging.md`; package version remains
  `0.10.0`. The original Wave 28 checkpoint manifest remains historical; a
  distinct remediation manifest will be written at publication. Publication
  refs are recorded in the external checkpoint manifests.
- **Exact native contract.** `basehub assess-genomic-instability-oncogenic-evidence
  --dataset JSON [--out PATH]` accepts
  `baseevidence-genomic-instability-oncogenic-empirical-input/1` and emits
  `baseevidence-genomic-instability-oncogenic-empirical/1` with analysis kind
  `offline_deterministic_genomic_instability_somatic_mutation_oncogenic_independent_unit_evidence_accounting`
  and scope key `genomic_instability_oncogenic_empirical`. The separate
  composition is `basehub compose-safety-evidence-ledger --request
  examples/genomic_instability_oncogenic_empirical_ledger_demo.json [--out PATH]`.
  Both are pure-standard-library, offline, deterministic declared-record
  accounting. The adapter privately revalidates each native source through
  native `_validate_emitted_report` exactly once per source; it invokes no
  public assessor, simulator, or calibrator and creates no biological evidence.
- **Six ordered noncompensating domains (D1–D6).** D1
  `genomic_instability_oncogenic_empirical.exposure_persistence_baseline_and_independent_unit_denominator`;
  D2 `...chromosomal_structural_instability`;
  D3 `...somatic_sequence_mutation_and_off_target_editing`;
  D4 `...clonal_selection_and_expansion`;
  D5 `...pathology_confirmed_neoplasia_and_tissue_incidence`;
  D6 `...post_cessation_latency_and_late_surveillance_denominator`.
  Exactly one versioned index exposure is tracked, including multiplex and
  ex-vivo modified-cell recipient boundaries; human observational/interventional
  and animal branches stay separate; baseline/incident, lesion class/origin,
  assay callability/scope/LOD/reference/genome build, VAF versus CCF, clone
  identity, versioned pathology taxonomy/review, organ/organism incidence,
  multi-organ mixed outcomes, persistence/cessation, and late risk-set
  denominators fail closed. Independent units and assignment clusters are
  conserved; two independent units/components are a completeness floor, not
  power. Missing/unknown/bounded/synthetic/derived/model/proxy/QC-only/inferred
  states remain distinct and visible. All six core domains are required and an
  all-N/A, empty, or inventory-only input cannot pass. No universal 15-year,
  nine-organ, sham, necropsy, masked-review, hazard-model, or WGS requirement is
  imposed.
- **Maximum claim and nonclaims.** The maximum positive claim is exactly
  `eligible_for_scoped_human_review` (research evidence completeness only); a
  blocked report records `maximum_positive_claim: "none"`. No mutation rate,
  effect estimate, risk score, causal attribution, oncogenic-safety conclusion,
  biological/clinical efficacy, safety, readiness, or treatment claim is made;
  all such flags stay false. Positive measured mutation, clone, or neoplasia
  findings are complete measured evidence, not risk or safety conclusions.
  Unknown is not zero; below-LOD/LOQ bounds are not zero. The current in-tree
  demo and request are visibly SYNTHETIC TEST-ONLY, empty, and failing; complete
  measured-looking fixtures are invented TEST-ONLY tests, not datasets,
  biological results, or clinical validation. Provenance is inventoried, not
  authenticated.
- **Research basis.** Three delegated Exa passes reviewed **477 returned search
  results** with direct primary-source follow-up. The native guide's selective
  primary-source table cites FDA genome-editing (2024), draft NGS (April 2026),
  and LTFU (2020) guidance; EMA/CAT/22473/2025; ICH S12 and S2(R1); OECD TG451;
  NTP anatomic pathology; ARRIVE 2.0; Komor 2016; Kosicki 2018; Cancellieri 2022;
  Tarabichi 2021; Spencer Chapman 2023; Sills 2019; Mann 2012; Austin 2016; and
  Hernán 2016. Sources motivate gates only and do not establish a universal
  assay/follow-up design or validate the software or any biological claim.
- **Ledger semantics.** The adapter uses 100 exact selectors (16 source-level)
  with whole-occurrence conjunction including locus/region selectors and the
  derived arm-level `late_unit_risk_bucket_status_ids` selector distinct from
  observation `late_unit_risk_status_ids`, exact source-digest namespacing, one
  private native validation per source with no
  public assessor, no cross-unit/arm/stratum/tissue/assay/time/clone/lesion/
  pathology/terminal/source stitching, missing/QC-only/context-only backfill,
  state visibility, source and aggregate preflight with symbolic sizing, and
  exact output projection. No-clobber publication, mixed legacy replay, and
  legacy vocabulary isolation are preserved.
- **Review-remediation final verification — GO.** Current verified code HEAD is
  `2fc43001891c563dddb6e58b863e4d6be678947c`; remediation closure commits include
  `bf3df2332ecb70cc82288bde757e2c46e61fa852`,
  `09a4e627da194431d00b704ac5dc18c62b6f0ac2`,
  `b4f0e6f37e278195f0d8088dd438a5a04707fde4`, and
  `2fc43001891c563dddb6e58b863e4d6be678947c`. All six reviewer perspectives
  completed targeted re-review; correctness, security, reliability, architecture,
  quality, and simplicity have no remaining material findings at current code
  HEAD. Remediation substance: iterative 128-level raw JSON scanner with
  first-token provisional node/string budgets and named states; bounded
  errors/diagnostics and streaming diagnostic collectors; indexed D1/D6
  consistency checks; cached native_report/document/source/scope/full-pin
  binding; complete identifier-cache shape validation and streaming expected/actual
  digests only at materialization; centralized resource/selector registries; and
  shared native publication retained only for regenerative/combination/genomic.
  The 100 exact selectors and 16 source-level selectors remain unchanged; empty
  canonical selector round trips remain supported and nonempty unsupported values
  reject.
- **Final code evidence under
  `/tmp/kilo/wave28-review-remediation/final-2fc43001/`.** `full/11-summary.json`
  and logs record full `unittest discover` at **1,583 tests OK** (1,425.701s) and
  `scripts/verify_hub.py` at **1,583 tests OK** (1,426.620s), with **20
  receipts**, **13 modalities**, **2 vectors**, and `web_bundle_status=ok`.
  Static AST counts **1,573 test methods across 65 files**; loader/execution is
  1,583 because the 5-method publication mixin is inherited by three concrete
  classes (+10). Ruff `0.17.2` (CI-pinned) and `0.17.8` are clean on `src tests`;
  `git diff --check` and the worktree are clean. `release/verification-summary.json`
  and source/replay/package/runtime summaries record seeds 0/1 native and
  composed `stdout == file` and cross-seed exact; no-clobber exit 2 preserves
  sentinel/temp state, and nonregular or missing-parent-blocked destinations fail
  closed. All **29 artifact/request pins** and **12 composed pins** pass. The
  final focused gate is **325 tests**: native **84/84**, Wave 28 ledger **35/35**,
  shared ledger **159/159**, Wave 27 ledger **21/21**, and Wave 26 ledger
  **26/26**.
- **Packaging, secrets, and nonclaims.** Offline wheel (**1,028,667 bytes**,
  SHA-256 `84e5dcd623c05bb6dc592f2abe01f40937044442024954fedd2fb942fd390cd5`) and
  sdist (**1,653,482 bytes**, SHA-256
  `a01a72596b0abc07e27989f4945f1360eb1425560f79a415ca6bab3c314742a0`) at
  version `0.10.0` passed isolated runtime on wheel Python **3.12.3** and
  **3.15.2** and sdist Python **3.12.3**, with all imports installed-only and
  native/composed pins exact; these hashes were built from code commit
  `2fc43001891c563dddb6e58b863e4d6be678947c` and do not cover the later
  documentation commit. Secrets scans found no credentials: 32 high-entropy
  assignments were manually classified as public scientific/descriptive constants;
  provider-pattern and large-file scans were clean, with deliberate dummy fixtures
  documented. Maximum claim remains exactly `eligible_for_scoped_human_review`
  (research completeness only), with no wet-lab validation,
  mutation-rate/effect/risk scoring, causal attribution,
  oncogenic/biological/clinical safety/efficacy/readiness, or human-translation
  claim.
- **Legacy preservation and exact pins.** All **27 pre-Wave28 artifact/request
  pins** and **11 pre-Wave28 composed pins** remain byte-exact; current
  inventory is **29 artifact/request pins** (25 pre-Wave27 + 2 Wave27 + 2
  Wave28) and **12 composed pins** (10 pre-Wave27 + 1 Wave27 + 1 Wave28). Exact
  Wave 28 pins:
  - native demo input `examples/genomic_instability_oncogenic_empirical_demo.json`:
    **11,250 bytes**, SHA-256
    `a3b20feebec186a22406e2e2e391611b75386230243a5bce25859455ccaecac0`;
  - native artifact `examples/cross_model_safety_ledger/genomic_instability_oncogenic_empirical.json`:
    **43,279 bytes**, SHA-256
    `b680d4366f73bb87e761e518639be8a211049ad67419efeb310c595e6708c5d1`;
  - ledger request `examples/genomic_instability_oncogenic_empirical_ledger_demo.json`:
    **2,722 bytes**, SHA-256
    `c2eaabc53ab660038f46d0d1f3737fec38a3a805034b988a07cdcc012f3e04b0`;
  - deterministic composed request stdout: **322,224 bytes**, SHA-256
    `8bfdc34f183beaab821a6d24613b2f1d51c22b2603c4249d2157ae00092d4109`
    (no composed output file is committed).
- **Checkpoint designation for publication.**
  `checkpoint/wave28-review-remediation-2026-12-24` on existing branch
  `wave/genomic-instability-oncogenic-empirical-2026-12-23`. This is the planned
  checkpoint designation/release record for the documentation commit, not
  evidence the tag has already been pushed. The original Wave 28 checkpoint
  manifest remains historical; a distinct remediation manifest will be written
  at publication. The `origin/main` baseline remains
  `4e74ef6ac5e09f4a900bd1d0cf8004ae190bebf8`. Changed-documentation local links,
  version/pin consistency, and `git diff --check` are re-run and reported in the
  final handoff.

## 2026-12-26 wave 29: delivery-cell coverage empirical accounting, ledger integration, and release documentation (agent-run)

- **Release scope and branch.** This Wave 29 documentation record adds the
  native `assess-delivery-coverage-evidence` guide and separate exact-byte
  ledger integration on the existing branch
  `wave/delivery-cell-coverage-empirical-2026-12-25`. It preserves Wave 28 and
  all earlier text, schemas, and pins. The verified code HEAD before this
  documentation-only commit is
  `48d8994e38073f6bc5d954c55a47a2c5909dec47`; package/version surfaces are
  `pyproject.toml` and `src/baseevidence/__init__.py` at version **`0.11.0`**.
  This documentation commit edits only
  `docs/DELIVERY_CELL_COVERAGE_EMPIRICAL.md` (new),
  `docs/CROSS_MODEL_SAFETY_LEDGER.md`, `README.md`, `NEXT.md`, `REPORT.md`,
  `applications/regenerative-medicine-and-aging.md`,
  `applications/iris-color-change.md`,
  `applications/balding-and-hair-follicles.md`, and
  `applications/artificial-wombs-and-ivf.md`; source, tests, examples, and the
  web bundle are unchanged. No push, tag, sibling manifest, or root manifest
  was created.
- **Native contract.** `basehub assess-delivery-coverage-evidence --dataset
  JSON [--out PATH]` accepts
  `baseevidence-delivery-coverage-empirical-input/1`, emits
  `baseevidence-delivery-coverage-empirical/1`, records analysis kind
  `offline_deterministic_delivery_cell_coverage_independent_unit_evidence_accounting`,
  and uses scope key `delivery_cell_coverage_empirical`. Both the native and
  ledger paths are pure-standard-library, offline, deterministic declared-record
  accounting with strict bounded parsing, exact Decimal/Fraction arithmetic,
  canonical output, resource caps, replay, no-clobber publication, and private
  report reconstruction/validation; the native encoder and ledger adapter never
  create biological evidence or invoke a public assessor/simulator/calibrator.
- **Six ordered noncompensating domains.** D1 target population/sampling-frame/
  scope binding and independent-unit/ITT baseline denominator; D2 direct
  target-cell reach at primary time; D3 cell-resolved intended edit among
  diploid reached cells; D4 exclusive intended-only target partition; D5
  regional/spatial uniformity and mosaicism; and D6 longitudinal/redosing/
  withdrawal/turnover coverage durability. Animal in-vivo, human observational/
  interventional, and ex-vivo modified-cell-product branches stay separate; no
  plant/crop scope or cross-species transfer is added in this wave; ex-vivo
  product versus recipient chains are distinct; multiplex fails closed pending
  per-locus same-cell joint observations; independent-unit/donor/lot clustering
  and the two-unit/two-component floor are completeness, not power.
- **Fail-closed accounting.** Baseline ITT-style enrolled/allocated/analyzed/
  excluded/unknown conservation; assay qualification/callability and
  exclusions/unknowns retained; below-LOD/LOQ versus observed-zero separation;
  direct cell/nucleus genotype and validated-equivalent methods versus bulk
  NGS/VAF proxy rejection; per-arm×stratum matched controls, exact regions, and
  exact times; identity orthogonality; finite region inventories, declared
  minimum/quantiles, heterogeneity, unresolved-region blocking, and no mean
  rescue; constant longitudinal target denominators, ordered clocks,
  attrition/common completers, and persistence versus direct cell-coverage
  durability; missing/not_assessed/not_applicable/all-N/A/empty/inventory-only
  inputs fail closed.
- **Ledger integration.** The Wave 29 adapter uses **103 exact selectors (28
  source-level)**, whole-occurrence conjunction before deduplicated union,
  exact source/scope/pin binding, exact source-digest namespacing for derived
  context IDs, once-per-source normal private native validation plus
  raw-source-byte-bound cached revalidation, state/backfill visibility,
  resource/raw-counter recomputation, symbolic preflight with a 512,000-byte
  margin, exact projection, no-clobber publication, and deterministic replay.
  Cached report/pin coherent forgery, independent forgery, pin/report drift,
  malformed identifier caches, and occurrence-plan drift fail closed; exact
  raw pins support whitespace/key-order/pretty/escaped-key variants through
  raw-byte parsing and digest binding. Mixed legacy plus Wave 29 replay is
  byte-exact with no cross-vocabulary leakage.
- **Adversarial closure and verification — GO.** Independent native and ledger
  adversarial reviews are GO after iterative remediation. Closure includes D4
  direct-genotype/genotype-resolving-assay enforcement, D3/D4 allele-state and
  method-resolution-basis binding, D2 null contradictions including
  comparator-only records, D5 unresolved regions, D6 denominators/clocks,
  identity orthogonality, multiplex fail-closed, and cached resource/raw counter
  tamper fail-closed. Focused native **45/45 tests** (including the 5 inherited
  publication-regression tests), Wave 29 ledger **21/21 tests**, and shared
  ledger **159/159 tests** all pass; Ruff is clean; all **31 artifact/request
  pins** and **13 composed pins** pass.
- **Maximum claim and nonclaims.** Maximum positive claim is exactly
  `eligible_for_scoped_human_review` (research evidence completeness only),
  otherwise `none`; no efficacy, safety, biological-validation, clinical-
  readiness, anti-aging, cosmetic-benefit, human-translation, or
  commercialization claim is established. The demo and ledger request remain
  visibly SYNTHETIC TEST-ONLY empty/failing controls; complete measured-looking
  fixtures are invented TEST-ONLY tests. The source-rationale table in the
  native guide motivates gates only and is not software or biological
  validation.
- **Exact pins and legacy preservation.** All **29 pre-Wave29 artifact/request
  pins** and **12 pre-Wave29 composed pins** remain byte-exact; current
  inventory is **31 artifact/request pins** (29 pre-Wave29 + 2 Wave29) and **13
  composed pins** (12 pre-Wave29 + 1 Wave29). Exact Wave 29 pins:
  - native input `examples/delivery_cell_coverage_empirical_demo.json`:
    **10,927 bytes**, SHA-256
    `a1077a48dbcff6cdfe884e66245b4eadbf537945d37e0949f27b2b89d98bc442`;
  - native artifact `examples/cross_model_safety_ledger/delivery_cell_coverage_empirical.json`:
    **44,166 bytes**, SHA-256
    `3b5765c2d119609a03caa3c2ca7e649d5077b9aabf872dc5e898e7f5be1666da`;
  - ledger request `examples/delivery_cell_coverage_empirical_ledger_demo.json`:
    **2,484 bytes**, SHA-256
    `cee852c8ac82f093d11841589c9a8de88b375d68f4c7db2c737c80dbbfc08315`;
  - deterministic composed request stdout, no composed file committed:
    **368,454 bytes**, SHA-256
    `213578128ea12a94bdc1165e3c38fdcbec3de60ef7a68e59aea075e0ba54d4ff`.
- **Checks.** Changed-documentation local Markdown links resolve with **0
  missing**; `git diff --check` is clean; changed-document secret/provider-
  pattern scan is clean (no credentials); source/tests/examples/web bundle remain
  unchanged. The `origin/main` baseline remains
  `4e74ef6ac5e09f4a900bd1d0cf8004ae190bebf8`. This Wave 29 work adds agent-run
  research accounting only: no real measured dataset, wet-lab work, owner
  independent source review, biological validation, or clinical result.
