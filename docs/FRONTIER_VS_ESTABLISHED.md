# Frontier versus established evidence

**Date:** 2026-11-27

**Updated:** 2026-12-13 (agent-run)

This note separates reproducible repository checks from unresolved biological and clinical questions. “Established” here describes the current catalog and software audit, not independent confirmation of every underlying source.

## Established: reproducible catalog and software audit

- `python3 -B scripts/verify_hub.py` and `PYTHONPATH=src python3 -B -m unittest discover -s tests` pass all automated unit, parity, receipt, modality, vector-sequence, and web-bundle checks (the original 2026-11-27 baseline had 68 tests; later dated updates below record subsequent expansions).
- With the LF-designated catalogs, `PYTHONPATH=src python3 -B -m baseevidence.cli audit-outcomes data/outcomes.json --studies data/studies.json --out fresh-full` creates `fresh-full/report.json` at **101,772 bytes** with SHA-256 `9ef4b8c0d76a35b5249c55808414abcee38bf5e5fadb85073395cb50582f29c6`. The committed reproducible snapshot is byte-identical; earlier snapshots remain historical.
- The adverse-events domain review covers 23 catalogued studies: **16 have `no_catalog_row`**, while **seven have recorded outcomes**. A missing row means only that this catalog has no adverse-events observation for that study. It is not a zero count, a source-reported absence of signal, or a negative biological finding. Recorded `source_reports_no_signal` rows remain distinct source-scoped observations.

## Frontier and not established

- **Source completeness:** the catalog is not shown to be exhaustive. Source access limits, unreviewed reports, incomplete extraction and later publications can leave gaps.
- **Absence-of-signal interpretation:** no detected signal in a particular assay, population or follow-up interval does not establish zero risk, universal absence or long-term safety.
- **Editor safety and efficacy:** the audit does not identify a safe or effective editor, rank editors clinically, establish comparative efficacy or support treatment decisions.
- **Functional outcomes:** sequence products and molecular measurements do not by themselves establish tissue-level functional rescue, durable benefit or improved clinical outcomes.
- **Laboratory and clinical validation:** passing software tests and reproducing a report provide no laboratory replication, functional experiment, clinical validation or owner review of the source claims.

## Update when evidence changes

Revisit this note whenever the catalogs, source access, reviewed evidence, implementation or tests change. Generate a new snapshot rather than overwriting historical reports; rerun the full tests and audit before updating counts or byte pins. Keep missing catalog rows, explicit review gaps and source-reported absence of signal separate, and state any new laboratory, clinical or independent source review explicitly rather than inferring it from software results.

## Update — outcome-domain rollup (2026-11-27, agent-run)

Added `domain_rollup` and the `rollup-domains` subcommand: per-domain
coverage counts per study (`source_outcome_recorded`, `explicit_review_gap`,
`no_catalog_row`) plus observation IDs by status, preserving the
missing-row versus source-reported-absence distinction. The suite passes 54
tests. The whole-catalog rollup contains 54 observations across 11 domains,
and every domain retains all 23 studies as its coverage denominator.
Filtering to `adverse_events` scopes the observation total and role/status
IDs to seven rows, while coverage remains 7 recorded outcomes, 0 explicit
review gaps and 16 missing catalog rows over 23 studies. The three recorded
`source_reports_no_signal` observations stay distinct from missing rows and
do not represent zero risk.

The pinned `audit-outcomes` report was regenerated into a scratch directory
and matched both `fresh-full/report.json` and the committed reproducible
snapshot byte-for-byte: 101,772 LF bytes, SHA-256
`9ef4b8c0d76a35b5249c55808414abcee38bf5e5fadb85073395cb50582f29c6`.
Neither pinned artifact was overwritten. No source or outcome records were
added; this is fresh software verification, not new biological evidence or an
editor safety, rescue or evidence-quality claim.

## Update — receipt JSON summary (2026-11-28, agent-run)

Added `verify-receipts --json`, a deterministic summary with schema id
`baseevidence-receipt-verification/1`: per-receipt file SHA-256, structural
`format_ok`, `records_block_ok` (`true`/`false`, or `null` when no records
digest is declared) and status, plus totals and limits, with sorted keys and
LF output. The default report is unchanged. Negative fixtures cover a declared
`records_sha256` without a record block, uppercase digests, embedded newlines
and duplicate basenames; the duplicate-basename refusal remains fail-closed.
The suite now passes 68 tests. No source cards, study records or outcome
records were added, and the pinned 101,772-byte audit snapshot is unchanged;
this is software verification, not new biological evidence.

## Update — genome-indexed and measured checks (2026-12-08, agent-run)

Off-target candidate scanning is now genome-indexed, and the editing-window
prior is measured-checked against a pinned BE-dataHIVE stride sample; both stay
in-silico and behind CRISPOR / BE-dataHIVE in scope: off-target scanning now
covers one full chromosome (46.7 Mb chr21) via a receipted Colab run, but stays
substitution-only, and the measured benchmark is a 4,034-row stride sample
(1,967 usable after mapping fixes) whose unit-normalized window check gives
overall AUC 0.584 with CBE 4-8 primary and 4-7 as a narrowed secondary window.
No whole-genome parity or Cas-OFFinder equivalence, and the AUC separation
stays modest.

## Update — 25-chromosome hg38 scan, scientific remediation & GUIDE-seq / stratified BE-dataHIVE calibration (2026-12-13, agent-run)

- **Whole-genome in-silico candidate scan (25/25 hg38 chromosomes):** Completed once on a Colab A100 host-CPU runtime (`303,669,021` indexed NGG sites, `3.09 Gb`, `290` hits: `2` exact on chr21, `22` at 3 mm, `266` at 4 mm including `16` seed-intact distal-only sites; whole-genome MIT specificity `65.50`, CFD `5.22`), with exact 6/6 chr21 parity. Still in-silico, substitution-only, and without chromatin/bulge modeling.
- **Stratified BE-dataHIVE calibration (Wave D.1):** Separating canonical ABE/CBE (4–8), shifted circularly-permuted CP editors (4–12), and CGBE (4–7) and filtering strictly to editable bases (`A`/`C`) increases canonical separation (`ABE_canonical` editable-A AUC `0.656`, `CBE_canonical` editable-C AUC `0.609` with 5′-`TC` mean `0.2550` vs `0.1935`), while confirming shifted/broadened windows in `ABE_CP` and `CBE_CP`. Still descriptive on a fixed-offset stride sample, not an efficiency predictor.
- **Empirical GUIDE-seq calibration of MIT vs. CFD (Wave D.2):** Commit-pinned Tsai et al. (2015) Supplementary Table 2 (`412` canonical 20-nt cellular cleavage sites) and Kleinstiver et al. (2015) 5-gRNA whole-genome candidates (`54` active / `95,775` inactive) with SHA-256 receipts (`benchmark-offtarget`). Within `1–4 mm` across all PAMs, CFD strongly outperforms MIT (ROC-AUC `0.9581` vs `0.8465`, PR-AUC `0.2625` vs `0.0607`), and on seed-intact Tsai off-targets CFD correlates better with reads (ρ `0.4761` vs `0.3426`), while MIT stays competitive on pure `NGG` sites and avoids Doench's rare `CFD=0.0` table-cell collapses — supporting dual MIT+CFD reporting.
- **Addgene vector sequence verification:** `#132777` and `#174038` full GenBank files are pinned, verified inside `verify_hub.py` and CI, and model exact 825-bp excised stuffers and `#174038` pegLIT linker retention; `#132775`, `#62988`, and `#52961` remain protocol-only pending authenticated Addgene access.
- **Unchanged biological boundary:** Passing software verification and empirical calibration on published wild-type SpCas9 / BE-dataHIVE tables does not establish clinical efficacy, base-editor Cas-independent safety, or wet-lab validation of any specific guide design.
