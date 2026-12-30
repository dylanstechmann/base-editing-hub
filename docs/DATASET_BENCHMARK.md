# Pinned BE-dataHIVE sample and window-prior benchmark

This document describes the first committed measured-data sample in this
repository and the small benchmark that checks one existing heuristic against
it. Both are analysis aids, not independent validation.

## Why a dataset receipt kind exists

Existing receipts bind one Europe PMC response and its transcribed metadata.
That shape does not describe a paged, sampled measurement table. A dataset
receipt adds a sibling structure with `"kind": "dataset"` and binds:

- every retrieval URL and the retrieval time;
- the retained per-page response bytes (`raw/pages.jsonl.gz`, one base64 body
  and body SHA-256 per line, gzip-compressed with a zero mtime);
- the canonical rows block (`rows.jsonl`, one sorted-key JSON object per line,
  newline-terminated) by `rows_sha256` and `row_count`;
- the sample scope, limits and optional license URL.

`validate_dataset_receipt` requires HTTPS URLs, lowercase 64-hex digests,
recomputes the raw-archive, per-page-body and rows digests, re-counts rows, and
fails closed. Validation never re-fetches.

## Exact sample plan

Source: BE-dataHIVE API, `https://api.be-datahive.com`, endpoints `/bystander`
and `/efficiency` (API-only; the project publishes no bulk archive).

- Each endpoint reports 463,217 rows (verified by offset probing on
  2026-12-08).
- Rows are requested in contiguous windows of 100 (`limit=100`, the documented
  safe paging size below the 1000 maximum).
- Window starts are the fixed stride `range(0, 463217, 23160)`, where
  `23160 = 463217 * 100 // 2000`. This targets about 2,000 sampled rows per
  endpoint instead of a full download.
- 21 windows per endpoint were requested (20 full plus a final 17-row tail):
  2,017 rows per endpoint and 4,034 rows total.
- Requests used a browser `User-Agent: Mozilla/5.0`, a per-request timeout,
  a small shared start-rate gate, and up to eight retries with backoff on HTTP
  429/502/504/508 or short/malformed/non-contiguous bodies. No page identity is
  inferred; every returned row must carry the expected consecutive `index`.
- `rows.jsonl` transcribes a documented subset of API fields (identifiers,
  target/context sequence, coordinates, editor, cell, study, counts and the
  `Position_-11..30` fractions for `/bystander`; efficiency fields for
  `/efficiency`). It is not every API column; the raw archive is the complete
  record of what was returned.

Receipt: `data/datasets/be_datahive/receipt-be-datahive.json`
(`row_count` 4,034, `rows_sha256` prefix `d3d7a7c2ae00137e`, raw archive
2,657,106 bytes, canonical rows 4,084,824 bytes). The archive and rows are
kept because reproducibility needs the exact bytes the digest binds.

Verify offline:

```sh
PYTHONPATH=src python3 -B -m baseevidence.cli verify-datasets
```

## Coordinate mapping, checked before use

The brief suggested checking
`sequence[protospace_position:protospace_position + 20] == grna`. That literal
check holds for only 217 of the 2,017 bystander rows (about 11%), so it cannot
be used as the mapping rule. Empirical inspection of the pinned rows and the
API schema established the actual layout:

- `protospace_position` is a **0-based index into `full_context_sequence`**,
  not into `sequence`.
- The 40 nt `sequence` field is centred, with the 20 nt protospacer beginning
  at offset 10; shorter 20/30 nt records appear when the source study supplied
  less flank and are resolved by an explicit search.
- `pam_index` is the 0-based end of the protospacer (`protospace_position + 20`
  in the ordinary 40 nt records).
- `Position_n` is **1-based from the gRNA 5' end**: `Position_1` is the first
  protospacer base, `Position_0` the preceding flank base, `Position_20` the
  last protospacer base, and `Position_21..30` lie in the PAM/downstream
  flank. The repo's window presets are also 1-based, so `Position_4..8`
  (primary CBE and ABE) and the secondary narrowed `Position_4..7` (CBE)
  compare directly.
- A reverse-complement match, when present, flips the analysis sequence so
  position numbering still counts from the gRNA 5' end.

The benchmark records every row's mapping outcome rather than trusting the
declared coordinate. On the pinned bystander rows: 1,132 matched at the
expected offset, 476 carried exactly one substituted base at that expected
offset and are accepted as `expected_offset_one_mismatch` before the
reverse-complement and free-search fallbacks, 259 were gRNA-only sequences
(offset 0, hence a -10 shift), 100 were found at offset 4 (a -6 shift), and 50
had no placement at all (mismatch/indel or ambiguous record) and are dropped.
None required a reverse-complement correction. Only found rows with a non-null
fraction contribute; accepting the clean one-substitution placements raises
usable rows from 1,491 to 1,967.

## Benchmark method

For each usable row, `Position_1..20` with a non-null finite fraction is
labelled in-window (primary CBE 4-8, ABE 4-8) or out-of-window; flanking
positions outside the protospacer are excluded. A clearly-labelled CBE 4-7
narrowed-window grouping is kept as a secondary comparison with the older CGBE
window. Study 3 reports percent while the other studies report fractions. The
unit scale is decided once per study: if any qualifying value in a study
exceeds 1.0, the whole study is treated as percent and every record is divided
by 100, including records whose own values stay at or below 1.0. The report
records, per study, `scale`, `values_divided_by`,
`records_with_any_value_over_1`, `records_all_values_le_1` and the per-record
`records_fraction`/`records_percent` classification. Editor names beginning
`ABE` are class ABE; every other nonempty editor name is class CBE. The report
gives counts, means, medians, a rank-based AUC (Mann-Whitney U with average
ranks for ties) and a Cohen's-d-style separation, overall, per class, per study
and for both CBE windows.

AUC is read as P(in-window fraction > out-of-window fraction): 0.5 is no
discrimination. It is a sanity check on the geometric prior, not an efficiency
prediction or guide-ranking score.

## Result on this sample

From `results/behive-window-benchmark/report.json` (4,034 rows read, 1,967
usable, 9,835 in-window and 29,088 out-of-window observations; the report's
`inputs.receipt_verified` is true only when a pinned receipt was checked before
the run):

| Group | Mean in | Mean out | AUC | Cohen's d |
| --- | ---: | ---: | ---: | ---: |
| overall | 0.0687 | 0.0352 | 0.584 | 0.278 |
| ABE 4-8 | 0.0586 | 0.0243 | 0.611 | 0.357 |
| CBE 4-8 (primary) | 0.0757 | 0.0430 | 0.567 | 0.243 |
| CBE 4-7 (secondary) | 0.0815 | 0.0436 | 0.578 | 0.282 |

The overall AUC is essentially unchanged from the 0.583 per-record-normalized
run and the 0.592 pre-normalization run. The direction matches the window prior
in every class and in all five studies (per-study AUC 0.546-0.608), with a
modest separation. All 111 study-3 records whose own values never exceed 1.0
are now also divided by 100, which lowers study-3 and overall means relative to
per-record normalization but leaves the rank statistic essentially unchanged;
the earlier mixed-scale means (0.362 vs 0.087) were inflated by unnormalized
study-3 percent records. Means are in common fraction units but pooling still
mixes differently scaled source measurements. Medians are often zero because
most positions are unedited, so the rank statistic is more informative than the
median.

## Stratified calibration (subfamily, editable-base filter & 5'-context priors)

Wave D.1 added `stratified_calibration` to `results/behive-window-benchmark/report.json` alongside the backward-compatible unstratified summary above. It separates canonical SpCas9 editors (`ABE_canonical` 4–8, `CBE_canonical` 4–8) from shifted circularly-permuted variants (`ABE_CP` 4–12, `CBE_CP` 4–12) and `CGBE` (4–7), restricts observations strictly to each editor's editable base (`A` or `C`), and evaluates 5′-dinucleotide sequence-context priors inside the window:

| Subfamily (base, window) | n in | n out | Mean in | Mean out | AUC | Cohen's d |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `ABE_canonical` (`A`, 4–8) | 891 | 2,398 | 0.1046 | 0.0539 | 0.656 | 0.444 |
| `CBE_canonical` (`C`, 4–8) | 1,344 | 3,216 | 0.2075 | 0.1509 | 0.609 | 0.267 |
| `ABE_CP` (`A`, 4–12) | 271 | 265 | 0.2175 | 0.2255 | 0.503 | -0.042 |
| `CBE_CP` (`C`, 4–12) | 476 | 495 | 0.1543 | 0.1370 | 0.554 | 0.136 |
| `CGBE` (`C`, 4–7) | 287 | 928 | 0.0182 | 0.0094 | 0.523 | 0.177 |

- **5′-dinucleotide context lift (in-window editable bases):** `CBE_canonical` peaks on 5′-`TC` (mean `0.2550` vs. `0.1935` for non-`TC`, motif AUC `0.577`); `ABE_canonical` peaks on 5′-`TA` (mean `0.1242` vs. `0.0977`, AUC `0.546`); `ABE_CP` peaks on `TA` (`0.2525` vs. `0.2083`, AUC `0.590`); `CGBE` (dominated by A3G-CGBE in this stride sample) peaks on `CC` (`0.0228`) rather than `TC` (`0.0107`).
- **Shifted CP windows:** `ABE_CP` and `CBE_CP` confirm broadened/shifted activity profiles compared with canonical 4–8 windows, explaining why pooling CP and CGBE variants with canonical editors depressed the unstratified AUC to `0.584`.

## Limits

- The sample is a deterministic offset stride, not a uniform random sample.
  Windows of 100 contiguous rows are nearby records; studies and editors are
  not equally represented and no confidence interval is claimed.
- The unstratified top-level table tests window membership only without filtering to editable bases; the additive `stratified_calibration` block filters strictly to `A`/`C` and tests 5′-dinucleotide context priors, but still does not model abundance, chromatin, cell-state, PAM strength, or free-energy terms and is not a guide-ranking efficiency predictor.
- `Position_n` is a measured read fraction for the source study. Study 3
  reports percent while the others report fractions; the scale is decided per
  study (any value above 1.0 marks the whole study as percent) and all of its
  records are divided by 100 before pooling, but pooling still mixes different
  editing chemistries and depths and the grouped statistics stay descriptive.
- A row with no exact or clean one-substitution placement is dropped rather
  than realigned, so mismatch/indel-heavy records are under-used and the
  usable subset is positively selected for clean coordinates.
- `protospace_position` semantics were inferred from the pinned records and
  schema; a future API change could alter them without notice.
- No license is asserted by the BE-dataHIVE site or the receipt. Source truth
  and the right to redistribute remain with the database authors.

## Reproduce

```sh
PYTHONPATH=src python3 -B -m baseevidence.cli fetch-be-datahive --out data/datasets/be_datahive --force
PYTHONPATH=src python3 -B -m baseevidence.cli verify-datasets
PYTHONPATH=src python3 -B -m baseevidence.cli benchmark-behive
PYTHONPATH=src python3 -B -m unittest tests.test_datasets tests.test_behive_benchmark -v
```

## Authenticated Addgene sequence receipts

Unlike the anonymous BE-dataHIVE sample, the two Addgene vector sequences are
`url_file` receipts under `data/datasets/addgene_132777/` and
`data/datasets/addgene_174038/`. They were captured through a logged-in Addgene
session on 2026-12-10 and record `auth: none` because the receipt binds the
retained bytes, not the session; re-fetching with `scripts/addgene_fetch.py`
performs its own login. Each receipt still binds one raw file by `bytes` and
`raw_sha256`, so `verify-datasets` checks them offline without a session.
Re-verification against Addgene needs a new logged-in download; see [`ADDGENE_ACCESS.md`](ADDGENE_ACCESS.md). The receipts
prove the retained bytes, not completeness, currency or redistribution rights.
