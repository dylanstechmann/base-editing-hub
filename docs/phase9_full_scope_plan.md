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

### Scope-fidelity and refusal handling (condensed after release)

The scope-fidelity probe passed on the uncensored coding model with all five
components intact; the probe text and result are summarized in `NEXT.md`'s Scope
Decision Record. Refusals were treated as execution events to retry or re-route,
never as scope changes. The earlier refusal history is superseded by the shipped
`v0.7.0` implementation and is no longer reproduced here.

## Wave 0 — Preflight and provenance

**Done 2026-12-06 — `10d2f96`, tag `checkpoint/phase9-preflight-2026-12-06`.** Evidence: Scope Decision Record and Wave 0 evidence in `NEXT.md` (baseline 198 tests, OA XML hashes, verified vector profiles including the `GGTG` correction, 241-bp locus scratch verification, tool versions).

- [x] Reserve `/workspace/base-editing-hub`; inspect `git status`, `git diff`, HEAD, and tags. Require a clean tree at `420b507e…`; stop and reconcile any drift before continuing.
- [x] Create release branch `phase9/v0.7.0`; keep `origin/main` untouched until release.
- [x] Copy this plan to `docs/phase9_full_scope_plan.md`, link it from the Scope Decision Record in `NEXT.md`, and save the memory correction so future sessions do not depend on the host-only source path.
- [x] Run the model smoke test and record the result.
- [x] Fetch, but do not yet substitute, the two OA XMLs (`PMC11754103`, `PMC7357821`) into scratch; record bytes/SHA. Confirm AYBE has no PMC copy and remains abstract/metadata-only.
- [x] Open Addgene #132777, #174038, #132775, pX459/lentiCRISPR maps and NEB BsaI/BbsI/BsmBI pages. Both #132777 and #174038 full sequences are login-gated; record the vendor ORIGIN fallback and the access date. Write `data/oligo_vector_profiles.json` with schema ID, accession, access date, enzyme offsets/sites, left/right overhang pairs, scaffold split, phosphorylation rules, and source URL. The designer must consume this file, not scatter vector constants. Re-verify the inferred #174038 `CGCG` junction and absence of extra sites.
- [x] Verify `chr19:55115640..55115880` and `chr3:46373348..46373588` through the Ensembl fetch script in a scratch run; confirm 241 bp, expected bases, CCR5 Δ32 at 109..140, and frame 2.
- [x] Verify Node, `uvx`, Playwright, `gh auth status`, push permission, and the Pages source branch/build settings. Record only tool/version facts, not credentials.
- [x] Commit preflight; tag `checkpoint/phase9-preflight-2026-12-06` after review.

## Wave 1 — Shared thermodynamics and AYBE

**Done 2026-12-06 — `553b367`, tag `checkpoint/phase9-aybe-2026-12-06`.** Evidence: `src/baseevidence/thermo.py`, `tests/test_thermo.py`, `tests/test_site_analysis.py`, `tests/test_prime_editing.py`, `tests/test_twinpe.py`, `docs/engine.js` parity cases.

### New `src/baseevidence/thermo.py` and `tests/test_thermo.py`

Implement exact, pure-stdlib thermodynamics:

- [x] SantaLucia (1998) unified DNA:DNA nearest-neighbor table, initiation and symmetry terms, `Tm = ΔH / (ΔS + R ln(CT/4))`, salt correction with `N = L−1`, and documented `CT` convention.
- [x] Sugimoto (1995) RNA:DNA parameters for PBS annealing to the nicked DNA flap.
- [x] Monovalent-equivalent conversion with explicit defaults `Na=50 mM`, `Mg=1.5 mM`, `K=0`, `Tris=0`, `dNTP=0`: `Na_eq = Na + K + Tris/2 + 120·sqrt(max(0, Mg−dNTP))`. Expose every input and `Na_eq_mM` in output.
- [x] Duplex/dimer/hairpin alignment with contiguous paired length and 3′-terminal pairing; only call a 3′ dimer when the 3′ base is paired, using ≥3 contiguous 3′ pairs as extendable.
- [x] A worked 10-mer test (`GCGCAATGCG`) must assert `Na_eq_mM == 197`, then reproduce DNA ≈46.4 °C and RNA:DNA ≈41.5 °C at the declared salts, within rounding. Keep calculations deterministic.

### AYBE in `site_analysis.py` and `strategy.py`

- [x] Add `spcas9_aybe_v3` (`NGG`, 20 nt, window 5–8) and `spg_aybe_v3` (`NGN`, 20 nt, window 5–8). Notes state AYBEv3 = TadA-8e–nCas9(D10A)–MPGv3, Addgene #193967; SpG is an architecture extrapolation.
- [x] Classify forward `A>C`/`A>T` and reverse `T>G`/`T>A` as `AYBE` with required strand and A deamination. Preserve the intended scan-strand product: forward A>C/T>G = scan `C`; forward A>T/T>A = scan `T`.
- [x] Add `aybe_context`: centered trinucleotide, position tier, primary/secondary/byproduct products, favored/weak context, purity caution. Use this position matrix independent of the selected target:

  | Window position | Dominant product | Transversion role |
  |---:|---|---|
  | 5, 6 | A>G | A>C minor, A>T minor |
  | 7, 8 | A>C | A>T secondary, A>G residual |
  | 9 (tail annotation) | A>G | weak A>C/A>T |

- [x] Add every editable A in the window to the profile. An A5/A6 bystander reports A>G as its dominant product, not the target's transversion product; reverse-strand forward changes are complemented. Add deterministic tier priors and PAM-class weakness for SpG, clearly marked as priors.
- [x] Include AYBE products in combined-window codon impacts. Rank candidates by bystander count, target transversion tier, context, then existing stable keys.
- [x] Tests must cover forward A>C at A7, forward A>C at A5, reverse T>G, A>T secondary labeling, A>G bystander products, and combined codon impact.
- [x] Map `AYBE` → `cgbe_aybe` in strategy. A>C is `moderate`; A>T is `weak`; zero candidates is `not_applicable`. Include the A>G byproduct and Prime trade-off. Pin `hbb-e6v-rs334` to Prime as rank 1 for A>T.
- [x] Mirror all behavior in `docs/engine.js`; update `test_site_analysis.py`, `test_strategy.py`, bundle presets, and parity cases.

### Tm fields

- [x] Add `pbs_tm_c` with RNA:DNA Sugimoto Tm, ΔG37, `Na_eq_mM`, and GC to every prime/twinPE side.
- [x] Add `overlap_tm_c` as DNA:DNA SantaLucia Tm to twinPE candidates.
- [x] Warn when PBS Tm is outside 32–58 °C; preferred band is 35–42 °C. Treat the overlap separately: normal 20–38 nt overlaps melt around 60–80 °C, so warn below 50 or above 85, not above 58.
- [x] Pin exact values/fields in `test_prime_editing.py` and `test_twinpe.py`; mirror in JS.

**Gate:** Ruff + unit tests + Node syntax + parity pass. Commit; tag `checkpoint/phase9-aybe-2026-12-06`.

## Wave 2 — Component 1: oligo / synthetic RNA / primer designer

**Done 2026-12-06 — `e9aac8a`, corrected in `c09296b`, tag `checkpoint/phase9-oligo-2026-12-06`.** Evidence: `src/baseevidence/oligo_design.py`, `tests/test_oligo_design.py`, `basehub design-oligos`, `data/oligo_vector_profiles.json`.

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

- [x] Guide output contains `schema_id`, `in_silico_only`, inputs, selected candidate source, warnings, `ligation`, synthetic RNA flags, and `oligos`. Every oligo contains `name`, `sequence_5to3`, `scale`, `purification`, `role`, `length_nt`, `tm_c`, `gc_pct`, `orientation`, and `notes`. Primer output contains ranked `pairs`, each with forward/reverse sequence, positions, product length, Tm, GC, clearance, and warnings.
- [x] Use closed enums: roles `spacer_top/bottom`, `scaffold_top/bottom`, `extension_top/bottom`, `nick_spacer_top/bottom`, `nick_scaffold_top/bottom`, `synthetic_rna`, `primer_forward/reverse`; scales `25nmol`, `100nmol`, `4nmol`, `synthetic_rna`; purifications `desalted`, `PAGE`, `PAGE_5Phos`, `HPLC_RNaseFree`.
- [x] Always emit oligos in transcribed/top orientation with an explicit strand field. Reverse-strand candidates use the reverse-complement spacer but never reverse the scaffold or extension chemistry.
- [x] sgRNA: enforce U6 G/A or prepend G without duplicating an existing G; BbsI or BsmBI `CACC`/`AAAC` pairs; full sgRNA with 76-nt SpCas9 scaffold.
- [x] pegRNA/epegRNA: emit all three parts and all four junction overhangs. Full chain: vector-left bottom `GTGG`→spacer top `CACC`; spacer bottom `CTCT`→scaffold top `AGAG`; scaffold bottom `GCAC`→extension top `GTGC`; extension bottom `AAAA`→vector `TTTT` for #132777, or `CGCG`→vector `CGCG` for #174038. Scaffold parts are the only phosphorylated parts.
- [x] PE3 nick guide: emit a separate two-part set into #132777 (spacer + nicking scaffold, terminal `AAAA`) or the selected BbsI/BsmBI sgRNA vector. Never force the nicking guide through the 3-part extension.
- [x] twinPE: emit both pegRNA_A and pegRNA_B plus optional flanking PE3 nicks. Synthetic RNA: full spacer+scaffold(+extension+motif) with >130/>150 nt flags.
- [x] Reject internal BsaI/BbsI/BsmBI sites, TTTT in spacer/extension, non-ACGT, invalid lengths, and wrong overhang profiles.
- [x] Deterministic in-silico ligation reconstructs the transcribed template exactly. Tests assert every vector/part junction, both vector termini, scaffold split, motif, terminator, one phosphate carrier per junction, and final circular size.
- [x] `design_amplicon_primers`: 18–25 nt; standard 180–280 bp with ≥40 bp edit clearance; auto `compact_window_mode` for 121-bp inputs with warning; top 5 ranked by Tm difference, GC, homopolymer, dimer; Primer-BLAST/In-Silico PCR advice in notes.
- [x] `format_oligo_order_csv`: exactly `Name,Sequence_5to3,Scale,Purification,Role,Length_nt,Tm_C,GC_pct,Notes`, RFC-4180 CRLF quoting. PAGE/Ultramer 5′-phosphate for scaffold >60 nt; desalted 25 nmol for short oligos; synthetic-RNA vendor mode. IDT and Twist exports use the same canonical columns and differ only in scale/purification notes.
- [x] Browser equivalents in `engine.js`: same design functions, vendor CSV/TSV, JSON, and CLI command builder.

### CLI

- [x] Add `design-oligos` with `--locus` or `--sequence`, `--position`, `--mode {guide,primer,all}`, `--guide-type {sgRNA,pegRNA,epegRNA,twinPE}`, `--alt`, `--edit-start/--edit-end`, `--payload/--payload-preset`, `--cloning-enzyme`, `--compact-window-mode`, `--csv-out`, and `--out`.
- [x] Make locus defaults populate sequence, target/edit span, and payload. Keep all outputs append-only.

### Tests `tests/test_oligo_design.py`

Cover vector-profile schema/accessions, Tm benchmark, U6 G insertion/no duplication, ligation reconstruction for BbsI sgRNA, pegRNA `AAAA`, epegRNA `CGCG`+tevopreQ1, twinPE A/B, PE3 nicks, 241-bp primer products, 121-bp compact warning, validation failures, order flags, CRLF, and comma quoting in RFC CSV.

**Gate:** CLI smoke for every guide type and primer mode; full tests/Ruff/parity. Commit; tag `checkpoint/phase9-oligo-2026-12-06`.

## Wave 3 — twinPE loci and schema

**Done 2026-12-06 — `99afe29`, tag `checkpoint/phase9-loci-2026-12-06`.** Evidence: `data/loci.json` (26 loci), `data/loci_provenance.json`, `tests/test_loci_and_bundle.py`, `tests/test_web_parity.py` twinPE branch, exact attB/Δ32 reassembly assertions.

- [x] Extend `scripts/fetch_loci_ensembl.py` with complete `LOCUS_SPECS` and record-builder support. Both records need `id`, `label`, `gene`, verified `transcript`, coordinates, target 121, `expected_grch38_base`, `starting_base`, `target_alt` equal to starting base, `starting_allele_note`, `default_mode: "twinpe"`, `frame`, `coding_strand`, `sibling_repos`, `catalog_study_ids: ["twinpe-anzalone-2022"]`, `recommended_modalities: ["prime_editing"]`, `summary`, plus `twinpe_edit_start`, `twinpe_edit_end`, `twinpe_payload_preset`, `twinpe_overlap_length: 20`.
- [x] AAVS1: `aavs1-ppp1r12c-intron1`, `chr19:55115640..55115880`, attB insertion span 116..125, payload preset `bxb1_attb_38bp`, frame null. CCR5: `ccr5-exon3-twinpe`, `chr3:46373348..46373588`, delete span 109..140, frame 2, payload preset null. Attach both to `regen-workbench` and `bioprinting-workbench`.
- [x] Regenerate loci and provenance; verify per-locus SHA, exact bases, Δ32 span, transcripts, and Ensembl release.
- [x] Add a twinPE branch to Python and JS locus panels; never send a long payload through `target_alt`.
- [x] Let `analyze-twinpe --locus` default edit span/payload/overlap; require explicit values only for custom sequences.
- [x] Load twinPE fields in `loadLocusIntoWorkbench`; treat a null preset as `deletion`, and clear all twinPE fields on non-twinPE loci. Add both loci to the regen application featured list.
- [x] Add an explicit twinPE branch to `test_web_parity`; update `test_loci_and_bundle.py` count/set assertions to 26 loci, 13 supplement, 10 PMCIDs, and 6 bioprinting rows.
- [x] Require at least one pair for each new locus. Assert AAVS1 inserts the exact 38-bp attB and CCR5 deletes exactly 32 bp; reassemble the predicted sequence from the selected pair and compare it exactly.

**Gate:** loci/provenance/schema/parity tests and CLI smoke. Commit; tag `checkpoint/phase9-loci-2026-12-06`.

## Wave 4 — Literature and provenance

**Done 2026-12-06 — `de5cf67`, tag `checkpoint/phase9-literature-2026-12-06`.** Evidence: `data/modalities_supplement.json` (13), `data/modalities_fulltext_provenance.json` (8), `case-studies/EEPASSIGE_PANDEY_2024_REVIEW.md`, `case-studies/ABE8E_RICHTER_2020_REVIEW.md`, 18 link keys / 16 distinct review paths.

- [x] Add supplement records: `eepassige-pandey-2024` (PMID 38858586, PMC11754103, DOI `10.1038/s41551-024-01227-1`), `abe8e-richter-2020` (PMID 32433547, PMC7357821, DOI `10.1038/s41587-020-0453-z`), and `aybe-tong-2023` (PMID 36624150, DOI `10.1038/s41587-022-01595-6`, no PMC).
- [x] Add metadata provenance for all three and full-text provenance only for the two OA papers; total full-text provenance 6→8. Do not add or alter receipts.
- [x] Write `EEPASSIGE_PANDEY_2024_REVIEW.md` and `ABE8E_RICHTER_2020_REVIEW.md` in house format. Every number carries figure/section provenance; retain source contradictions rather than smoothing them.
- [x] eePASSIGE must distinguish abstract “60%” (V105I at pre-installed sites) from eeBxb1 integration, and 23% vs the Results’ 22%; state that >10 kb rests on one donor-size experiment.
- [x] ABE8e must include the Author Correction PMID 32433548, the author-manuscript access level, RNA/R-loop costs, and RNP mitigation.
- [x] AYBE remains abstract/metadata-only. Do not claim window, purity, or indel values as primary facts; mark Addgene/secondary architecture evidence.
- [x] Update `case-studies/README.md`; review files 14→16, `STUDY_REVIEW_PATHS` link keys 16→18, and distinct review paths 14→16. Add Webber/Pandey/Richter/AYBE lineage cross-links.
- [x] Update supplement audit, exact PMCID set, review-path existence checks, and the 36-row catalog expectation.

**Gate:** provenance audit, receipt verification, review link/citation audit, full tests. Commit; tag `checkpoint/phase9-literature-2026-12-06`.

## Wave 5 — Web Explorer and parity

**Done 2026-12-06 — `4e3dd52`, candidate-order fix `fd8dcbb`, tag `checkpoint/phase9-web-2026-12-06`.** Evidence: Tab 1 bench panel in `docs/index.html`/`docs/app.js`, bundled vector profiles, AYBE/Tm UI, CRLF bench exports with legacy LF preserved, `tests/test_web_parity.py`.

- [x] Add Tab 1 “Bench-Ready Oligo & Primer” panel after `results-grid`: reaction summary, table, Copy TSV, separate IDT CSV and Twist CSV, Copy CLI, Export JSON. Reuse `el`, `downloadCsv`, `downloadJson`, and `copyWithFeedback`; reset state on every run.
- [x] Call the bench renderer from `runWorkbench` after `renderWorkbenchResults`, so ADAR/knockout/twinPE/no-candidate early returns cannot suppress it. Hide guide rows when no candidate exists, but keep primer rows available from the edit span; candidate clicks refresh both report and bench panel.
- [x] Include `data/oligo_vector_profiles.json` in the web bundle and parity fixtures so both engines consume identical vector profiles.
- [x] Add AYBE chips, context/tier/purity note, and target product profile. Add PBS/overlap Tm badges beside GC badges. Add CSS for AYBE, Tm, and bench layout at desktop and mobile widths.
- [x] Extend all per-mode browser CSV/CLI builders with Tm and bench columns without breaking existing exports. Add a CRLF option to `downloadCsv` for bench order files; leave legacy exports unchanged and byte-test the bench output.
- [x] Follow the repo’s existing Modern Web Guidance: accessible dialog/landmarks, semantic table/caption, native controls, keyboard operation, focus-visible states, and reduced-motion-safe feedback.
- [x] Update Tab 4 to 23+13 / 36 rows and 18 review links; Tab 5 to 26 loci; all static and runtime count labels.
- [x] Extend `test_web_parity.py` for AYBE forward/reverse, both Tm kinds, all oligo designers, 26 locus panel, twinPE loci, and the review registry (18 link keys / 16 distinct paths).

**Gate:** exact Python↔JS parity, zero console errors, exports verified. Commit; tag `checkpoint/phase9-web-2026-12-06`.

## Wave 6 — Docs, version, release

**Released 2026-12-07T02:54:18Z — release commit `570af27c2ecaca5f0bcafa7bf7d535291b15b196`, annotated tag `v0.7.0`, release https://github.com/dylanstechmann/base-editing-hub/releases/tag/v0.7.0 ; CI run `47738267030` (3.11/3.12/3.13 success, 0 annotations on all jobs); Pages run `47738458998` success on the same SHA; live site 26 loci / 23+13 studies / 36 rows / 18 review links to 16 distinct paths with a working CRLF bench export and 0 console errors.**


- [x] Bump `pyproject.toml` and `baseevidence/__init__.py` to `0.7.0`.
- [x] Update README, reference guides, applications, METHODS, REPORT, case-study index, and NEXT with the Scope Decision Record and completed counts. Document Tm basis/caveats and AYBE priors. (2026-12-07 — README `v0.7.0` section, METHODS Phase 9 section, REPORT Phase 9 release section, NEXT Wave 1–6 evidence)
- [x] Rebuild `docs/data/hub-bundle.json`; verify only loci/supplement/presets/vector-profile/hash counts changed in the bundle. (2026-12-07 — rebuild byte-identical, 198,904 bytes, SHA-256 `aca805e5…`; six input digests re-verified, zero core catalog drift)
- [x] Run the full validation matrix below and record results. (2026-12-07 — local matrix all green: JSON parse 82 files, Ruff clean, Node syntax clean, 264 tests, `verify_hub.py` OK, bundle `--check` ok, 13 modalities verified, 20/20 receipts; CI/Pages/release boxes below track the remote gates)
- [x] Push `phase9/v0.7.0`; require green CI with zero annotations. (2026-12-07 — checkpoint tag `checkpoint/phase9-release-ready-2026-12-07` on `c37bbce`; release commit `570af27`; CI runs `47735032828` and `47738267030` green on 3.11/3.12/3.13 with 0 annotations per check-run annotation query)
- [x] Fast-forward `main` and push. Pages deploys from `main`; wait for `pages-build-deployment` success, then verify live `loci: 26` and `modality_supplement_studies: 13`. (2026-12-07 — `origin/main` fast-forwarded `420b507` → `c37bbce` → `570af27`, no force; Pages runs `47735381218` and `47738458998` success; live bundle SHA-256 `aca805e5…` matches the local build; live counts 26 / 13 / 36 rows / 18 links to 16 paths; live twinPE bench export 24 rows, nine columns, CRLF)
- [x] Only after Pages is green: tag annotated `v0.7.0`, push the tag, create the GitHub release, and verify with `gh release view v0.7.0`. (2026-12-07T02:54:18Z — annotated `v0.7.0` on `570af27c2ecaca5f0bcafa7bf7d535291b15b196`; `gh release view v0.7.0` resolves, non-draft, targetCommitish `570af27`)

## Risks and required handling

- **Refusal recurrence (closed):** refusals were execution events, handled by retry/re-routing with the plan and scope unchanged; the shipped release supersedes the earlier history.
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

- [x] CLI smoke every oligo mode to scratch; validate CSV columns, CRLF quoting, ligation reconstruction, and append-only behaviour. (sgRNA BsaI/BbsI/BsmBI, pegRNA, epegRNA + PE3, twinPE CCR5, primer standard/compact, `--mode all`; nine canonical columns with CRLF and RFC-4180 quoting, ligation round-trip verified, existing `--out`/`--csv-out` refused; AAVS1 twinPE fails closed on its internal BsaI site)
- [x] Confirm 20 receipts, core catalog hashes, and all 26 locus hashes. (20/20 receipts; `studies`/`outcomes`/`plant_addendum` digests match the bundle; all 26 `grch38_reference_sequence` SHA-256 values match `data/loci_provenance.json`; 24 human + 2 rice; 18 review link keys / 16 distinct paths, none missing)
- [x] Relative-link audit and `secrets-guard`/staged secret scan. (37 Markdown files plus `docs/index.html` refs: 0 broken relative links; changed files secrets-clean; the 8 worktree hits are pre-existing false positives on untouched files such as `USER_AGENT` and `DEFAULT_BUNDLE_RELPATH`)
- [x] Playwright at 1280×900 and 390×844: all tabs, all guide types, primer compact warning, Tm/AYBE chips, CSV/TSV/JSON/CLI actions; 0 console errors, no `null`/`undefined`, no horizontal overflow. (2026-12-07 — both viewports, five tabs, 0 console errors/warnings, 0 horizontal overflow, no rendered `null`/`undefined`; catalog 36 rows / 18 review links / 16 distinct paths / 26-locus panel; candidate click refreshes bench rows; AAVS1 surfaces its BsaI reason; bench IDT/Twist CSVs CRLF with nine columns, legacy exports LF-only)
- [x] GitHub Actions green with 0 annotations. (runs `47735032828`, `47735032959`, `47738267030`; six + three unit jobs success, `check-runs/{id}/annotations` returned 0 for every job)
- [x] Live Pages HTML/bundle shows 26 loci, 23+13 studies, 36 rows, 18 review links, and 16 distinct review paths. (verified 2026-12-07 on https://dylanstechmann.github.io/base-editing-hub/ plus a live IDT bench export)
- [x] `gh release view v0.7.0` resolves after publication. (https://github.com/dylanstechmann/base-editing-hub/releases/tag/v0.7.0)
