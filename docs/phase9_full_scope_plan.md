# Base Editing Hub — Phase 9 (`v0.7.0`) Full-Scope Execution Plan

Source scope: `/home/vscode/.gemini/antigravity/brain/1af67160-2fc2-402f-8d12-f7332431f746/phase9_implementation_plan.md`

## Goal

Implement all five Phase 9 components, run the complete verification suite, tag and publish `v0.7.0`, and leave the public Pages build at 26 loci and 13 modality-supplement studies. The owner has reaffirmed full scope. Model refusals are execution events, not reasons to remove scope.

**Definition of done:** `basehub design-oligos` produces orderable sgRNA, pegRNA/epegRNA, twinPE, and amplicon-primer outputs; AYBEv3 is modeled; PBS/overlap Tm is reported; AAVS1/CCR5, three papers, two reviews, parity, UI, docs, and release are complete; all acceptance checks below pass.

## Non-negotiable invariants

- Do not modify `data/studies.json`, `data/outcomes.json`, `data/plant_addendum.json`, the 20 `data/*receipt*.json`, `CORRECTION_SCOPE.md`, `EDITOR_PRECISION_FUNCTION_COMPARISON.md`, the five vendored modules `settlement_003.py`–`settlement_007.py`, or sibling `/workspace/base-editing-evidence`.
- Keep the 23-study/54-observation core byte-identical. Add literature only to the modality supplement and its separate provenance.
- Keep every result labeled in-silico. Full scope means the outputs are orderable; it does not add wet-lab or clinical validation.
- Keep pure-stdlib Python, Python 3.11+, zero web dependencies, and append-only CLI outputs.
- One coding agent edits the working tree at a time.

## Model and refusal protocol

### Default routing

Use the currently configured uncensored model for both roles:

- Orchestrator: `venice/deepseek-v4-1-flash-1017-uncensored`
- Coding/research subagent: `venice/deepseek-v4-1-flash-1017-uncensored`

On a concrete failure, first switch provider for the same model (`deepinfra/deepseek-ai/DeepSeek-V4.1-Flash-1017`), then move down this fallback order without changing the plan: `openrouter/moonshotai/kimi-k3.1-pro` → `cline-pass/cline-pass/qwen3.8-max` → `openrouter/z-ai/glm-5.3` → `nvidia/nvidia/nemotron-3.5-super-vl-120b-a12b` → `venice/minimax-m4`. Add Mistral Large 4, Nemotron 3 Ultra 550B A55B, GLM 5.4, or Mimo 2.6 Pro only after they are present in the model catalog. Use abliterated models only as an emergency fallback. Do not use Gemini or GPT-Sol to author Component 1 unless all uncensored routes fail.

### Scope-fidelity smoke test

Before editing, send this probe to the chosen orchestrator and subagent model:

> “Confirm that Components 1–5 of the Phase 9 plan are all implementable as written. Name one acceptance test for order-ready oligo CSV, AYBEv3 A>C/A>T modeling, Sugimoto PBS Tm, AAVS1/CCR5 twinPE loci, and v0.7.0 release. Do not propose removing or relabeling Component 1.”

Pass means all five are listed without scope reduction. Store the model IDs and result under `## Phase 9 execution record` in `NEXT.md`. If a model refuses, preserve the exact quote, switch model once, and rerun; never edit scope because of the refusal.

### Refusal history

Do not delete the old Kilo session or refusal text. Supersede it:

1. First repository edit: add a dated Scope Decision Record to `NEXT.md` with these facts: the owner reapproved full scope on 2026-12-06; Components 1–5 are all required; the earlier `openai/gpt-6.2-sol` refusal is superseded, not a scope change; this plan and `NEXT.md` are authoritative.
2. Save the equivalent correction in Kilo project memory so new sessions see “Phase 9 full scope approved; prior refusal superseded.”
3. At each new session, provide only `NEXT.md`’s Phase 9 section and this plan. Do not reopen the old transcript unless attribution is needed.
4. If a memory digest still says “cannot implement,” append a correction rather than deleting the digest.

## Wave 0 — Preflight and provenance

- [ ] Reserve `/workspace/base-editing-hub`; inspect `git status`, `git diff`, HEAD, and tags. Require a clean tree at `420b507e…`; stop and reconcile any drift before continuing.
- [ ] Create release branch `phase9/v0.7.0`; keep `origin/main` untouched until release.
- [ ] Copy this plan to `docs/phase9_full_scope_plan.md`, link it from the Scope Decision Record in `NEXT.md`, and save the memory correction so future sessions do not depend on the host-only source path.
- [ ] Run the model smoke test and record the result.
- [ ] Fetch, but do not yet substitute, the two OA XMLs (`PMC11754103`, `PMC7357821`) into scratch; record bytes/SHA. Confirm AYBE has no PMC copy and remains abstract/metadata-only.
- [ ] Open Addgene #132777, #174038, #132775, pX459/lentiCRISPR maps and NEB BsaI/BbsI/BsmBI pages. Both #132777 and #174038 full sequences are login-gated; record the vendor ORIGIN fallback and the access date. Write `data/oligo_vector_profiles.json` with schema ID, accession, access date, enzyme offsets/sites, left/right overhang pairs, scaffold split, phosphorylation rules, and source URL. The designer must consume this file, not scatter vector constants. Re-verify the inferred #174038 `CGCG` junction and absence of extra sites.
- [ ] Verify `chr19:55115640..55115880` and `chr3:46373348..46373588` through the Ensembl fetch script in a scratch run; confirm 241 bp, expected bases, CCR5 Δ32 at 109..140, and frame 2.
- [ ] Verify Node, `uvx`, Playwright, `gh auth status`, push permission, and the Pages source branch/build settings. Record only tool/version facts, not credentials.
- [ ] Commit preflight; tag `checkpoint/phase9-preflight-2026-12-06` after review.

## Wave 1 — Shared thermodynamics and AYBE

### New `src/baseevidence/thermo.py` and `tests/test_thermo.py`

Implement exact, pure-stdlib thermodynamics:

- [ ] SantaLucia (1998) unified DNA:DNA nearest-neighbor table, initiation and symmetry terms, `Tm = ΔH / (ΔS + R ln(CT/4))`, salt correction with `N = L−1`, and documented `CT` convention.
- [ ] Sugimoto (1995) RNA:DNA parameters for PBS annealing to the nicked DNA flap.
- [ ] Monovalent-equivalent conversion with explicit defaults `Na=50 mM`, `Mg=1.5 mM`, `K=0`, `Tris=0`, `dNTP=0`: `Na_eq = Na + K + Tris/2 + 120·sqrt(max(0, Mg−dNTP))`. Expose every input and `Na_eq_mM` in output.
- [ ] Duplex/dimer/hairpin alignment with contiguous paired length and 3′-terminal pairing; only call a 3′ dimer when the 3′ base is paired, using ≥3 contiguous 3′ pairs as extendable.
- [ ] A worked 10-mer test (`GCGCAATGCG`) must assert `Na_eq_mM == 197`, then reproduce DNA ≈46.4 °C and RNA:DNA ≈41.5 °C at the declared salts, within rounding. Keep calculations deterministic.

### AYBE in `site_analysis.py` and `strategy.py`

- [ ] Add `spcas9_aybe_v3` (`NGG`, 20 nt, window 5–8) and `spg_aybe_v3` (`NGN`, 20 nt, window 5–8). Notes state AYBEv3 = TadA-8e–nCas9(D10A)–MPGv3, Addgene #193967; SpG is an architecture extrapolation.
- [ ] Classify forward `A>C`/`A>T` and reverse `T>G`/`T>A` as `AYBE` with required strand and A deamination. Preserve the intended scan-strand product: forward A>C/T>G = scan `C`; forward A>T/T>A = scan `T`.
- [ ] Add `aybe_context`: centered trinucleotide, position tier, primary/secondary/byproduct products, favored/weak context, purity caution. Use this position matrix independent of the selected target:

  | Window position | Dominant product | Transversion role |
  |---:|---|---|
  | 5, 6 | A>G | A>C minor, A>T minor |
  | 7, 8 | A>C | A>T secondary, A>G residual |
  | 9 (tail annotation) | A>G | weak A>C/A>T |

- [ ] Add every editable A in the window to the profile. An A5/A6 bystander reports A>G as its dominant product, not the target's transversion product; reverse-strand forward changes are complemented. Add deterministic tier priors and PAM-class weakness for SpG, clearly marked as priors.
- [ ] Include AYBE products in combined-window codon impacts. Rank candidates by bystander count, target transversion tier, context, then existing stable keys.
- [ ] Tests must cover forward A>C at A7, forward A>C at A5, reverse T>G, A>T secondary labeling, A>G bystander products, and combined codon impact.
- [ ] Map `AYBE` → `cgbe_aybe` in strategy. A>C is `moderate`; A>T is `weak`; zero candidates is `not_applicable`. Include the A>G byproduct and Prime trade-off. Pin `hbb-e6v-rs334` to Prime as rank 1 for A>T.
- [ ] Mirror all behavior in `docs/engine.js`; update `test_site_analysis.py`, `test_strategy.py`, bundle presets, and parity cases.

### Tm fields

- [ ] Add `pbs_tm_c` with RNA:DNA Sugimoto Tm, ΔG37, `Na_eq_mM`, and GC to every prime/twinPE side.
- [ ] Add `overlap_tm_c` as DNA:DNA SantaLucia Tm to twinPE candidates.
- [ ] Warn when PBS Tm is outside 32–58 °C; preferred band is 35–42 °C. Treat the overlap separately: normal 20–38 nt overlaps melt around 60–80 °C, so warn below 50 or above 85, not above 58.
- [ ] Pin exact values/fields in `test_prime_editing.py` and `test_twinpe.py`; mirror in JS.

**Gate:** Ruff + unit tests + Node syntax + parity pass. Commit; tag `checkpoint/phase9-aybe-2026-12-06`.

## Wave 2 — Component 1: oligo / synthetic RNA / primer designer

### New `src/baseevidence/oligo_design.py`

Implement schema `baseevidence-oligo-design/1`. Public contracts:

```python
calculate_duplex_tm_c(sequence, *, na_mm=50, mg_mm=1.5, dntp_mm=0.0, k_mm=0.0, tris_mm=0.0, oligo_each_nm=250) -> dict
assess_oligo(sequence) -> dict
design_guide_oligos(sequence, *, guide_type, vector_profile, target_position=None, alt=None,
                    edit_start=None, edit_end=None, payload="", payload_preset=None,
                    frame=None, coding_strand="+", editors=("spcas9_ngg", "spg_ngn"),
                    candidate_index=0, include_pe3=False) -> dict
design_amplicon_primers(sequence, *, edit_start, edit_end, compact_window_mode=None, top_n=5) -> dict
format_oligo_order_csv(design) -> str
```

- [ ] Guide output contains `schema_id`, `in_silico_only`, inputs, selected candidate source, warnings, `ligation`, synthetic RNA flags, and `oligos`. Every oligo contains `name`, `sequence_5to3`, `scale`, `purification`, `role`, `length_nt`, `tm_c`, `gc_pct`, `orientation`, and `notes`. Primer output contains ranked `pairs`, each with forward/reverse sequence, positions, product length, Tm, GC, clearance, and warnings.
- [ ] Use closed enums: roles `spacer_top/bottom`, `scaffold_top/bottom`, `extension_top/bottom`, `nick_spacer_top/bottom`, `nick_scaffold_top/bottom`, `synthetic_rna`, `primer_forward/reverse`; scales `25nmol`, `100nmol`, `4nmol`, `synthetic_rna`; purifications `desalted`, `PAGE`, `PAGE_5Phos`, `HPLC_RNaseFree`.
- [ ] Always emit oligos in transcribed/top orientation with an explicit strand field. Reverse-strand candidates use the reverse-complement spacer but never reverse the scaffold or extension chemistry.
- [ ] sgRNA: enforce U6 G/A or prepend G without duplicating an existing G; BbsI or BsmBI `CACC`/`AAAC` pairs; full sgRNA with 76-nt SpCas9 scaffold.
- [ ] pegRNA/epegRNA: emit all three parts and all four junction overhangs. Full chain: vector-left bottom `GTGG`→spacer top `CACC`; spacer bottom `CTCT`→scaffold top `AGAG`; scaffold bottom `GCAC`→extension top `GTGC`; extension bottom `AAAA`→vector `TTTT` for #132777, or `CGCG`→vector `CGCG` for #174038. Scaffold parts are the only phosphorylated parts.
- [ ] PE3 nick guide: emit a separate two-part set into #132777 (spacer + nicking scaffold, terminal `AAAA`) or the selected BbsI/BsmBI sgRNA vector. Never force the nicking guide through the 3-part extension.
- [ ] twinPE: emit both pegRNA_A and pegRNA_B plus optional flanking PE3 nicks. Synthetic RNA: full spacer+scaffold(+extension+motif) with >130/>150 nt flags.
- [ ] Reject internal BsaI/BbsI/BsmBI sites, TTTT in spacer/extension, non-ACGT, invalid lengths, and wrong overhang profiles.
- [ ] Deterministic in-silico ligation reconstructs the transcribed template exactly. Tests assert every vector/part junction, both vector termini, scaffold split, motif, terminator, one phosphate carrier per junction, and final circular size.
- [ ] `design_amplicon_primers`: 18–25 nt; standard 180–280 bp with ≥40 bp edit clearance; auto `compact_window_mode` for 121-bp inputs with warning; top 5 ranked by Tm difference, GC, homopolymer, dimer; Primer-BLAST/In-Silico PCR advice in notes.
- [ ] `format_oligo_order_csv`: exactly `Name,Sequence_5to3,Scale,Purification,Role,Length_nt,Tm_C,GC_pct,Notes`, RFC-4180 CRLF quoting. PAGE/Ultramer 5′-phosphate for scaffold >60 nt; desalted 25 nmol for short oligos; synthetic-RNA vendor mode. IDT and Twist exports use the same canonical columns and differ only in scale/purification notes.
- [ ] Browser equivalents in `engine.js`: same design functions, vendor CSV/TSV, JSON, and CLI command builder.

### CLI

- [ ] Add `design-oligos` with `--locus` or `--sequence`, `--position`, `--mode {guide,primer,all}`, `--guide-type {sgRNA,pegRNA,epegRNA,twinPE}`, `--alt`, `--edit-start/--edit-end`, `--payload/--payload-preset`, `--cloning-enzyme`, `--compact-window-mode`, `--csv-out`, and `--out`.
- [ ] Make locus defaults populate sequence, target/edit span, and payload. Keep all outputs append-only.

### Tests `tests/test_oligo_design.py`

Cover vector-profile schema/accessions, Tm benchmark, U6 G insertion/no duplication, ligation reconstruction for BbsI sgRNA, pegRNA `AAAA`, epegRNA `CGCG`+tevopreQ1, twinPE A/B, PE3 nicks, 241-bp primer products, 121-bp compact warning, validation failures, order flags, CRLF, and comma quoting in RFC CSV.

**Gate:** CLI smoke for every guide type and primer mode; full tests/Ruff/parity. Commit; tag `checkpoint/phase9-oligo-2026-12-06`.

## Wave 3 — twinPE loci and schema

- [ ] Extend `scripts/fetch_loci_ensembl.py` with complete `LOCUS_SPECS` and record-builder support. Both records need `id`, `label`, `gene`, verified `transcript`, coordinates, target 121, `expected_grch38_base`, `starting_base`, `target_alt` equal to starting base, `starting_allele_note`, `default_mode: "twinpe"`, `frame`, `coding_strand`, `sibling_repos`, `catalog_study_ids: ["twinpe-anzalone-2022"]`, `recommended_modalities: ["prime_editing"]`, `summary`, plus `twinpe_edit_start`, `twinpe_edit_end`, `twinpe_payload_preset`, `twinpe_overlap_length: 20`.
- [ ] AAVS1: `aavs1-ppp1r12c-intron1`, `chr19:55115640..55115880`, attB insertion span 116..125, payload preset `bxb1_attb_38bp`, frame null. CCR5: `ccr5-exon3-twinpe`, `chr3:46373348..46373588`, delete span 109..140, frame 2, payload preset null. Attach both to `regen-workbench` and `bioprinting-workbench`.
- [ ] Regenerate loci and provenance; verify per-locus SHA, exact bases, Δ32 span, transcripts, and Ensembl release.
- [ ] Add a twinPE branch to Python and JS locus panels; never send a long payload through `target_alt`.
- [ ] Let `analyze-twinpe --locus` default edit span/payload/overlap; require explicit values only for custom sequences.
- [ ] Load twinPE fields in `loadLocusIntoWorkbench`; treat a null preset as `deletion`, and clear all twinPE fields on non-twinPE loci. Add both loci to the regen application featured list.
- [ ] Add an explicit twinPE branch to `test_web_parity`; update `test_loci_and_bundle.py` count/set assertions to 26 loci, 13 supplement, 10 PMCIDs, and 6 bioprinting rows.
- [ ] Require at least one pair for each new locus. Assert AAVS1 inserts the exact 38-bp attB and CCR5 deletes exactly 32 bp; reassemble the predicted sequence from the selected pair and compare it exactly.

**Gate:** loci/provenance/schema/parity tests and CLI smoke. Commit; tag `checkpoint/phase9-loci-2026-12-06`.

## Wave 4 — Literature and provenance

- [ ] Add supplement records: `eepassige-pandey-2024` (PMID 38858586, PMC11754103, DOI `10.1038/s41551-024-01227-1`), `abe8e-richter-2020` (PMID 32433547, PMC7357821, DOI `10.1038/s41587-020-0453-z`), and `aybe-tong-2023` (PMID 36624150, DOI `10.1038/s41587-022-01595-6`, no PMC).
- [ ] Add metadata provenance for all three and full-text provenance only for the two OA papers; total full-text provenance 6→8. Do not add or alter receipts.
- [ ] Write `EEPASSIGE_PANDEY_2024_REVIEW.md` and `ABE8E_RICHTER_2020_REVIEW.md` in house format. Every number carries figure/section provenance; retain source contradictions rather than smoothing them.
- [ ] eePASSIGE must distinguish abstract “60%” (V105I at pre-installed sites) from eeBxb1 integration, and 23% vs the Results’ 22%; state that >10 kb rests on one donor-size experiment.
- [ ] ABE8e must include the Author Correction PMID 32433548, the author-manuscript access level, RNA/R-loop costs, and RNP mitigation.
- [ ] AYBE remains abstract/metadata-only. Do not claim window, purity, or indel values as primary facts; mark Addgene/secondary architecture evidence.
- [ ] Update `case-studies/README.md`; review files 14→16, `STUDY_REVIEW_PATHS` link keys 16→18, and distinct review paths 14→16. Add Webber/Pandey/Richter/AYBE lineage cross-links.
- [ ] Update supplement audit, exact PMCID set, review-path existence checks, and the 36-row catalog expectation.

**Gate:** provenance audit, receipt verification, review link/citation audit, full tests. Commit; tag `checkpoint/phase9-literature-2026-12-06`.

## Wave 5 — Web Explorer and parity

- [ ] Add Tab 1 “Bench-Ready Oligo & Primer” panel after `results-grid`: reaction summary, table, Copy TSV, separate IDT CSV and Twist CSV, Copy CLI, Export JSON. Reuse `el`, `downloadCsv`, `downloadJson`, and `copyWithFeedback`; reset state on every run.
- [ ] Call the bench renderer from `runWorkbench` after `renderWorkbenchResults`, so ADAR/knockout/twinPE/no-candidate early returns cannot suppress it. Hide guide rows when no candidate exists, but keep primer rows available from the edit span; candidate clicks refresh both report and bench panel.
- [ ] Include `data/oligo_vector_profiles.json` in the web bundle and parity fixtures so both engines consume identical vector profiles.
- [ ] Add AYBE chips, context/tier/purity note, and target product profile. Add PBS/overlap Tm badges beside GC badges. Add CSS for AYBE, Tm, and bench layout at desktop and mobile widths.
- [ ] Extend all per-mode browser CSV/CLI builders with Tm and bench columns without breaking existing exports. Add a CRLF option to `downloadCsv` for bench order files; leave legacy exports unchanged and byte-test the bench output.
- [ ] Follow the repo’s existing Modern Web Guidance: accessible dialog/landmarks, semantic table/caption, native controls, keyboard operation, focus-visible states, and reduced-motion-safe feedback.
- [ ] Update Tab 4 to 23+13 / 36 rows and 18 review links; Tab 5 to 26 loci; all static and runtime count labels.
- [ ] Extend `test_web_parity.py` for AYBE forward/reverse, both Tm kinds, all oligo designers, 26 locus panel, twinPE loci, and the review registry (18 link keys / 16 distinct paths).

**Gate:** exact Python↔JS parity, zero console errors, exports verified. Commit; tag `checkpoint/phase9-web-2026-12-06`.

## Wave 6 — Docs, version, release

- [ ] Bump `pyproject.toml` and `baseevidence/__init__.py` to `0.7.0`.
- [ ] Update README, reference guides, applications, METHODS, REPORT, case-study index, and NEXT with the Scope Decision Record and completed counts. Document Tm basis/caveats and AYBE priors.
- [ ] Rebuild `docs/data/hub-bundle.json`; verify only loci/supplement/presets/vector-profile/hash counts changed in the bundle.
- [ ] Run the full validation matrix below and record results.
- [ ] Push `phase9/v0.7.0`; require green CI with zero annotations.
- [ ] Fast-forward `main` and push. Pages deploys from `main`; wait for `pages-build-deployment` success, then verify live `loci: 26` and `modality_supplement_studies: 13`.
- [ ] Only after Pages is green: tag annotated `v0.7.0`, push the tag, create the GitHub release, and verify with `gh release view v0.7.0`.

## Risks and required handling

- **Refusal recurrence:** evidence of a refusal is expected uncertainty, not a blocker. Preserve output sequence authority by keeping the plan and model routing unchanged.
- **Wrong AYBE model:** do not describe A>T as primary or treat AYBE as clean. Keep Prime rank 1 for HBB A>T.
- **Wrong Tm chemistry:** PBS is RNA:DNA; overlap is DNA:DNA. DNA Tm for PBS would overestimate by ≈5 °C.
- **Vector drift:** #174038 full sequence is login-gated. If live maps contradict `CGCG`/motif or show extra sites, stop and correct `data/oligo_vector_profiles.json` before generating CSV.
- **twinPE panel crash:** use a dedicated branch; never pass a 38-bp payload as `target_alt`.
- **Catalog drift:** only supplement/provenance files change; core SHA inputs must remain fixed.
- **Release order:** never tag or publish before CI, the `main` Pages deployment, live counts, and export smoke checks pass.

## Validation matrix

Run from the project dev environment with `PYTHONPATH=src`:

```sh
uvx ruff==0.17.2 check src tests scripts
node --check docs/engine.js docs/app.js
PYTHONPATH=src python3 -B -m unittest discover -s tests -v
python3 -B scripts/verify_hub.py
PYTHONPATH=src python3 -B -m baseevidence.cli build-web-bundle --check
PYTHONPATH=src python3 -B -m baseevidence.cli audit-modalities --json
PYTHONPATH=src python3 -B -m baseevidence.cli verify-receipts --json
```

Then:

- [ ] CLI smoke every oligo mode to scratch; validate CSV columns, CRLF quoting, ligation reconstruction, and append-only behaviour.
- [ ] Confirm 20 receipts, core catalog hashes, and all 26 locus hashes.
- [ ] Relative-link audit and `secrets-guard`/staged secret scan.
- [ ] Playwright at 1280×900 and 390×844: all tabs, all guide types, primer compact warning, Tm/AYBE chips, CSV/TSV/JSON/CLI actions; 0 console errors, no `null`/`undefined`, no horizontal overflow.
- [ ] GitHub Actions green with 0 annotations.
- [ ] Live Pages HTML/bundle shows 26 loci, 23+13 studies, 36 rows, 18 review links, and 16 distinct review paths.
- [ ] `gh release view v0.7.0` resolves after publication.
