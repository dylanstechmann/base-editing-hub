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
