# Base Editing Hub

> **Repository name:** `base-editing-hub` (forked and refocused on 2026-12-06 from `base-editing-evidence`). Versioned schema IDs, SHA-256 provenance receipts, cross-repository settlement contracts (`settlement-001`..`settlement-007`), and the `baseevidence` CLI/package entry point intentionally keep their legacy `base-editing-evidence` / `baseevidence` identifiers so pinned digests and sibling checks remain intact.

**Release `v0.11.0` + Wave 29 delivery-cell coverage empirical accounting (on `wave/delivery-cell-coverage-empirical-2026-12-25`; verified code HEAD `48d8994e38073f6bc5d954c55a47a2c5909dec47`)** — adds the offline native `assess-delivery-coverage-evidence` contract and separate exact-byte safety-ledger composition for six ordered noncompensating domains D1–D6: target population/sampling-frame/scope binding, direct target-cell reach at primary time, cell-resolved intended edit among diploid reached cells, exclusive intended-only target partition, regional/spatial uniformity and mosaicism, and longitudinal/redosing/withdrawal/turnover coverage durability. Animal, human observational/interventional, and ex-vivo modified-cell product branches stay separate; ex-vivo product and recipient chains are not substitutable; multiplex fails closed pending per-locus joint evidence; independent-unit/donor/lot clustering and the two-unit/two-component floor are completeness, not power. Baseline ITT denominators, exclusions/unknowns, below-LOD vs observed-zero, direct cell/nucleus genotype vs bulk VAF, per-arm×stratum controls/regions/times, unresolved regions, longitudinal denominators/clocks, identity orthogonality, and missing/not-applicable/all-N/A inputs fail closed. The 103-selector ledger adapter (28 source-level) uses whole-occurrence conjunction, exact source/scope/pin binding, once-per-source private native validation with raw-source-byte-bound cached revalidation, resource recomputation, symbolic preflight, exact projection, no-clobber publication, and replay. Maximum positive claim is exactly `eligible_for_scoped_human_review`: research evidence completeness only, never efficacy, safety, biological validation, clinical readiness, anti-aging, cosmetic benefit, human translation, or commercialization. The current in-tree examples are visibly SYNTHETIC TEST-ONLY empty/failing controls; complete measured-looking fixtures are invented tests only. See the Wave 29 section below for exact pins and verification.

**Historical release `v0.10.0` + Wave 28 genomic-instability/oncogenic empirical accounting (on `wave/genomic-instability-oncogenic-empirical-2026-12-23`; review-remediation verification GO at code HEAD `2fc43001891c563dddb6e58b863e4d6be678947c`; planned checkpoint designation `checkpoint/wave28-review-remediation-2026-12-24`)** — adds the offline native `assess-genomic-instability-oncogenic-evidence` contract and separate exact-byte safety-ledger composition for six ordered noncompensating domains D1–D6: exposure/persistence/baseline and independent-unit denominator, chromosomal/structural instability, somatic sequence mutation and off-target editing, clonal selection and expansion, pathology-confirmed neoplasia and tissue incidence, and post-cessation latency and late surveillance. Exactly one versioned index exposure is tracked, including multiplex and ex-vivo modified-cell recipient boundaries; human observational/interventional and animal branches stay separate; baseline/incident, lesion class/origin, assay callability/scope/LOD/reference/genome build, VAF versus CCF, clone identity, versioned pathology taxonomy/review, organ/organism incidence, mixed multi-organ outcomes, persistence/cessation, and late risk-set denominators fail closed. The 100-selector ledger adapter uses whole-occurrence conjunction including locus/region selectors and the derived arm-level `late_unit_risk_bucket_status_ids` selector distinct from observation `late_unit_risk_status_ids`, exact source-digest namespacing, one private native validation per source with no public assessor, state and backfill visibility, source/aggregate preflight with symbolic sizing, output projection, no-clobber publication, and replay. Maximum positive claim is exactly `eligible_for_scoped_human_review`: research evidence completeness only, never mutation-rate/effect estimation, causal attribution, oncogenic safety, biological/clinical efficacy/safety/readiness, or treatment recommendation. The current in-tree examples are visibly SYNTHETIC TEST-ONLY empty/failing controls; complete measured-looking fixtures are invented tests only. Unknown is not zero; positive mutation/clone/neoplasia findings are complete measured accounting, not risk or safety conclusions. See the Wave 28 section below for exact pins, the current review-remediation verification record, targeted re-review, and checkpoint designation.

**Historical release `v0.9.9` + Wave 27 combination-interaction empirical accounting (on wave branch, release-candidate documentation)** — adds the offline native `assess-combination-interaction-evidence` contract and separate exact-byte safety-ledger composition for five ordered noncompensating domains D1–D5: component-resolved design/allocation/exposure attribution, component-specific PK/PD/overlap exposure, genomic instability/clonal expansion/neoplasia, multi-system adverse/direct functional harm, and cessation/resolution/rechallenge/late surveillance. Exactly two components remain distinct across component-member and exact A/B/AB/control regimen contexts, animal/human observational/human interventional designs, independent units, typed claim targets and contrast support, first-coexposure/initiation-order clocks, persistent editor/vector/edit/downstream states, and retained unexpected/competing-terminal records without scheduled-coverage substitution. The 61-selector ledger adapter uses whole-occurrence conjunction before deduplicated union, exact source-digest namespacing, one private native validation per source, strict symbolic size/Unicode/Decimal parity, constructor-free exact/minus-one caps, distinct complete aggregate caps, exact projection counts, mixed legacy replay, and native-valid `rechallenge=None` blocked without a crash. Maximum positive claim is exactly `eligible_for_scoped_human_review`: research evidence completeness only, never biological/clinical/safety/efficacy/interaction/synergy/readiness recommendation or effect estimation. The current in-tree examples are visibly SYNTHETIC TEST-ONLY empty/failing controls; complete measured-looking fixtures are invented tests only. Unknown is not zero; adverse outcomes are not safety. See the Wave 27 section below for exact pins, audits, legacy preservation, and final verification.

**Historical release `v0.9.8` + Wave 26 regenerative-repair empirical accounting (on wave branch, uncommitted release-candidate documentation)** — adds the offline native `assess-regenerative-repair-evidence` contract and separate exact-byte safety-ledger composition for seven non-pooled cutaneous in-vivo animal and observational/interventional human domains ordered D1–D7: macroscopic closure/epithelial coverage, reepithelialization/architecture, appendage neogenesis, vascular/neural integration, direct function/mechanical competence, scar/fibrosis/adverse remodeling, and post-withdrawal durability/reinjury. Independent organism/component accounting, missing/null versus measured-zero and all-N/A/zero analysis-set rules, no wound/image/visit inflation, whole-occurrence conjunction and same-context mirrors, observational/interventional separation, support/withdrawal/implant lifecycle, exact resource projection/caps, strict-finite canonical JSON, and atomic no-clobber CLI behavior are fail-closed. Maximum positive claim is exactly `eligible_for_scoped_human_review`: research evidence completeness only, never biological/clinical readiness, efficacy, safety, cosmetic benefit, regeneration proof, human translation, or ARRIVE/SYRCLE/WRAHPS certification. The committed examples are visibly SYNTHETIC TEST-ONLY empty/failing controls; complete animal/human fixtures are invented tests, not datasets or results. See the Wave 26 section below for exact pins, audit session IDs, legacy preservation, and final verification.

**Historical release `v0.9.7` + Wave 25 longevity/aging empirical accounting (on wave branch)** — adds the offline native `assess-longevity-aging-evidence` contract and separate exact-byte safety-ledger composition for five non-pooled survival/lifespan, healthspan/frailty, challenge recovery, late-life pathology/cause-of-death, and post-withdrawal durability domains. The committed examples are synthetic, empty/failing research-accounting controls; no survival, lifespan, healthspan, rejuvenation, resilience, safety, efficacy, clinical-readiness, or intervention claim is made. See the Wave 25 section below for exact pins, focused audits, legacy preservation, and the final post-remediation verification record.

**Historical release `v0.9.6` + Waves A–D remediation (on wave branch)** — builds on the completed all-chromosome (24 nuclear + chrM) UCSC hg38 off-target candidate scan (`25/25` chromosomes, `0` failures, `290` hits over `3.09 Gb`: `2` exact on chr21, `22` at 3 mm, `266` at 4 mm incl. `16` seed-intact distal-only; whole-genome MIT specificity `65.50`, CFD `5.22`, exact `6/6` chr21 parity) with: (a) **Wave A** scientific/cloning fixes (16-step asymmetric Sugimoto 1995 RNA:DNA thermodynamics, unimolecular SantaLucia 2004 DNA hairpins, `#174038` pegLIT linker preservation & 825-bp stuffer excision, non-`NGG` CFD PAM guard, AYBE `NGG` parity, worker-reap deadlock fix & CI vector verification), (b) **Wave B** single-pass FASTA indexing, PK-order streaming index digests (`pk_v2`), multi-guide/configurable-PAM genome scans, and an optional standalone 2-bit GPU scanner (`scripts/genome_scan_gpu.py`), (c) **Wave C** Web Explorer refresh surfacing AYBEv3 in Tab 1 and empirical benchmarks + Addgene verification badges in Tab 4, and (d) **Wave D** stratified BE-dataHIVE calibration (subfamilies, editable bases `A`/`C`, 5′-context priors) plus receipt-pinned Tsai 2015 & Kleinstiver 2015 GUIDE-seq MIT vs. CFD calibration (`basehub benchmark-offtarget`). All checks remain **in-silico** or offline empirical dataset analyses, not wet-lab validation.

A general reference hub, interactive browser workbench, and pure-Python computational toolkit for **CRISPR DNA base editing (ABE, CBE, OPTI-CGBE, AYBEv3, de novo iSTOP/splice knockout scanning), prime editing (`epegRNA` + silent PAM/MMR helpers + paired-flap `twinPE`/Bxb1 `attB`), epigenetic/transcriptional editing (CRISPRi/CRISPRa), RNA base editing (ADAR), unified & batch target strategy triage, dual MIT/CFD local **and genome-scale seed-indexed** off-target candidate scanning, diploid mosaicism & multiplex modeling, bench oligo/RNA/primer design, and evidence-scope auditing**.

**Interactive Web Explorer (GitHub Pages, zero runtime dependencies):** [https://dylanstechmann.github.io/base-editing-hub/](https://dylanstechmann.github.io/base-editing-hub/) · or serve locally via `python3 -m http.server 8791 --bind 127.0.0.1 --directory docs`.

This is a personal hobby and learning project developed with substantial AI coding, literature-search, and synthesis assistance. Primary papers, Ensembl GRCh38 and rice IRGSP-1.0 reference sequences, datasets, and tools are credited throughout; agent-compiled reviews and in-silico analyses are distinct from owner wet-lab experiments or clinical validation.

---

## Repository Map

| Directory / File | Purpose |
|---|---|
| [`docs/index.html`](docs/index.html) | Zero-dependency interactive web workbench (5 tabs: GRCh38 + IRGSP-1.0 Sequence & Editor Workbench with `+/-` coding-strand translation, `OPTI-CGBE` motif rules, `AYBEv3` (`SpCas9-AYBEv3` / `SpG-AYBEv3`) quick demo & product profiles, RNA:DNA/DNA:DNA Tm badges, De Novo Knockout Scanner (`iSTOP` + splice-KO), `epegRNA` + silent PAM/MMR helpers, paired-flap `twinPE` / Bxb1 `attB` designer, ADAR `A–G` bystander shielding, live Unified Strategy Triage, MIT/CFD off-target scoring & CSV/JSON exports; Cargo/Tissue Delivery Comparator & Modality Matrix; Delivery / 100-Cell Mosaicism & Multiplex Graft Simulator; 23+13 Study Evidence Catalog with 18 direct Full-Text Review links to 16 distinct reviews, CSV export, and bundled Empirical Benchmarks & Vector Verification cards; and Sibling Applications + 26-Locus Panel + Batch Multi-Target Triage Runner) with automated Python↔JS parity ([`docs/engine.js`](docs/engine.js)); Tab 1 also carries the bench-ready oligo/RNA/primer order panel (IDT/Twist CSV, TSV, JSON, CLI) with Addgene verification badges |
| [`reference/`](reference/) | Field-level guides: [editing modalities & delivery platforms](reference/editing-modalities.md) (CBE, ABE, prime, CRISPRi/a, ADAR RNA, LNP/AAV/eVLP), [sequence mechanics](reference/window-pam-bystanders.md) (PAMs, editing windows, bystanders, off-targets, cell denominators), and [correction-direction scope](reference/correction-scope.md) |
| [`docs/PIGMENTATION_EMPIRICAL.md`](docs/PIGMENTATION_EMPIRICAL.md) | **Pigmentation empirical intake:** seven non-pooled native gates (visible color, melanocyte/melanin state, clonal/spatial distribution, genomic/chromatin safety, target-tissue function, oncogenic outcomes, post-withdrawal durability): D1 canonical tissue specimen/compartment rules; D2 0–1 fraction bounds; D3 LOD-only clone bounds and direct measured clone provenance; D4 distinct-cell batch balance with conflicting-duplicate blocking and all off-target callable/LOD bounds; D5 selected subgates and named iris components; D6 human/animal ITT, surveillance, per-stratum non-dosed negative controls, direct-pathology-only hazard confirmation with dosed `hazard_control` versus declared `positive_reference`, and blinding; D7 exact per-endpoint two-time post-withdrawal repetition with common completers, independently mirrored D1/D2/D3/D4/D5 primary roles, and washout strictly after both primary horizon and withdrawal start. Cross-domain treated/core-comparator consistency permits only declared D6 hazard extras; exact Decimal mixed arithmetic, interpreter-independent 4000-digit parsing, and separate 200,000 required-combination / 500,000 observation-lookup budgets charged before every bucket match (`used == match_calls == sum(by_domain)`) apply; proxy/unselected/QC-only/non-selected IDs are inventoried but do not satisfy measured coverage. Valid measured nonresponse/rebound/loss and informative hazard lesions remain visible non-blocking research accounting, not safety/efficacy; maximum claim is `eligible_for_scoped_human_review` and readiness is always false. |
| [`docs/ORGANISMAL_EXPOSURE_EMPIRICAL.md`](docs/ORGANISMAL_EXPOSURE_EMPIRICAL.md) | **Organismal-exposure empirical intake:** six non-pooled native domains for administered dose, whole-organism exposure, target-site exposure, off-target biodistribution, persistence/clearance observations, and excretion/shedding/environmental release. Exact Decimal dose/time arithmetic, matrix-bound QC, independent common completers, native LOD/LOQ bounds, model-specific matrices, D5 full-pair/cessation rules, D6 applicability/recovery, and conjunctive ledger selectors are fail-closed. Source PK summaries are inventory only; no PK fitting, AUC/half-life/clearance/risk estimates, provenance authentication, biological evidence creation, or safety/harm inference occurs. The animal synthetic demo is failing/`not_assessed`; maximum claim is `eligible_for_scoped_human_review`, with every delivery/efficacy/safety/agronomic/ecological/readiness/authorization flag false. |
| [`docs/IMMUNE_PATHOLOGY_EMPIRICAL.md`](docs/IMMUNE_PATHOLOGY_EMPIRICAL.md) | **Immune-pathology empirical intake:** six non-pooled human/animal native domains for acute reactogenicity, antigen-specific humoral and cellular/graft immunity, hematologic/lymphoid injury, immune-mediated organ pathology, and post-cessation resolution/rechallenge. Exact Decimal schedules, antigen/matrix/cell/organ/assay/QC binding, independent common completers, full animal ITT/necropsy/adjudication, exact D6 mirrors, and conjunctive ledger occurrence selectors are fail-closed. No biological model, immune-risk estimate, incidence comparison, composite score, provenance authentication, or biological evidence creation occurs. The demo is visibly SYNTHETIC TEST-ONLY animal, empty/failing/`not_assessed`; maximum claim is `eligible_for_scoped_human_review` only when all six domains are measured complete, with every biological/clinical/readiness flag false. |
| [`docs/REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL.md`](docs/REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL.md) | **Reproductive/developmental empirical intake:** eight non-pooled human/animal native domains for parental fertility, germline lineage, mating/in-utero pregnancy, ex-utero support, developmental attrition, birth/litter outcomes, offspring development, and multigenerational reproduction. Typed lifecycle registries, F0/F1+ origins, direct QC, stage-transition conservation, independent connected components, exact schedules/common completers, and observed-zero/unknown/destructive-outcome accounting are fail-closed; two independent clusters are a completeness floor, not power. Artificial-womb and embryo-culture records remain research models, never equivalent gestation, human pregnancy readiness, or clinical use. The demo is visibly SYNTHETIC TEST-ONLY animal, empty/failing/`not_assessed`; maximum claim is `eligible_for_scoped_human_review`, with every biological/clinical/readiness flag false. |
| [`docs/PLANT_REGENERATION_GENERATIONAL_EMPIRICAL.md`](docs/PLANT_REGENERATION_GENERATIONAL_EMPIRICAL.md) | **Plant regeneration/generational empirical intake:** seven non-pooled native domains for direct/callus-mediated regeneration, rooting/acclimatization/establishment, somaclonal genomic/epigenomic instability, regenerated-plant phenotype/function, reproduction/fertility, clonal-cycle stability, and sexual/apomictic generational outcomes. Typed lifecycle/lineage, conserved native transitions, independent process components distinct from molecular event IDs, exact per-scope controls/QC/provenance, destructive-sampling/off-type retention, polyploid sector/homeolog/haplotype/dosage resolution, ongoing editor/vector persistence, and functional reproductive controls fail closed. Two components is a completeness floor, never power. The visibly synthetic demo is empty/failing/`not_assessed` with maximum `none`; complete measured-looking custom records reach only `eligible_for_scoped_human_review`, with every biological/agronomic/ecological/clinical/readiness flag false. Wave 21 exposure/persistence/release and Wave 23 human/animal reproductive scopes remain separate. |
| [`docs/LONGEVITY_AGING_EMPIRICAL.md`](docs/LONGEVITY_AGING_EMPIRICAL.md) | **Longevity/aging empirical intake:** five non-pooled native domains for full survival/lifespan, longitudinal healthspan/frailty, challenge-specific resilience/recovery, late-life pathology/cause of death, and post-withdrawal durability with survival/pathology mirrors. Exact independent-organism, allocation, risk/terminal, schedule, QC, native-value, and resource accounting fails closed. The visibly synthetic demo is empty/failing/`not_assessed`; complete measured-looking records reach only `eligible_for_scoped_human_review`, with no survival benefit, lifespan/healthspan extension, rejuvenation, ordinary-aging reversal, resilience benefit, safety, efficacy, clinical readiness, or intervention authorization. The separate ledger adapter uses 30 selector families with whole-occurrence conjunction before union. |
| [`docs/REGENERATIVE_REPAIR_EMPIRICAL.md`](docs/REGENERATIVE_REPAIR_EMPIRICAL.md) | **Regenerative-repair empirical intake:** seven non-pooled cutaneous in-vivo domains ordered D1–D7 for macroscopic closure/epithelial coverage, reepithelialization/architecture, appendage neogenesis, vascular/neural integration, direct function/mechanical competence, scar/fibrosis/adverse remodeling, and post-withdrawal durability/reinjury. Independent organism/component accounting refuses wound/image/visit inflation; missing/null remains unknown distinct from measured `observed_zero`, all-N/A/empty/zero analysis sets never complete, and observational/interventional designs, support/withdrawal/implant lifecycle, whole-occurrence conjunction, same-context mirrors, resource projection/caps, canonical strict-finite JSON, and atomic no-clobber CLI output are fail-closed. The visibly synthetic demo is empty/failing; complete animal/observational/interventional human fixtures are invented TEST-ONLY tests, not datasets or results. Maximum claim is `eligible_for_scoped_human_review` only, with every biological/clinical/readiness flag false; no ARRIVE/SYRCLE/WRAHPS certification is claimed. The separate ledger adapter uses 73 exact selectors (11 source-level) with whole-occurrence conjunction, same-context mirrors, and exact full-report projection. |
| [`docs/COMBINATION_INTERACTION_EMPIRICAL.md`](docs/COMBINATION_INTERACTION_EMPIRICAL.md) | **Combination-interaction empirical intake:** five non-pooled ordered noncompensating domains D1–D5 for component-resolved design/allocation/exposure attribution, component-specific PK/PD/overlap exposure, genomic instability/clonal expansion/neoplasia, multi-system adverse/direct functional harm, and cessation/resolution/rechallenge/late surveillance. Exactly two components keep component-member and exact A/B/AB/control regimen contexts distinct; animal/human observational/human interventional designs, independent units, typed claim targets/contrast support, first-coexposure/initiation-order clocks, persistent editor/vector/edit/downstream states, and retained unexpected/competing-terminal records fail closed. The visibly synthetic demo is empty/failing; complete measured-looking fixtures are invented TEST-ONLY tests, not datasets or results. Maximum claim is `eligible_for_scoped_human_review` only, never biological/clinical/safety/efficacy/interaction/synergy/readiness recommendation or effect estimation. The separate ledger adapter uses 61 exact selectors (7 source-level) with whole-occurrence conjunction, exact source-digest namespacing, one private native validation per source, and exact projection/resource caps. |
| [`docs/GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL.md`](docs/GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL.md) | **Genomic-instability/oncogenic empirical intake:** six non-pooled ordered noncompensating domains D1–D6 for exposure/persistence/baseline and independent-unit denominator, chromosomal/structural instability, somatic sequence mutation and off-target editing, clonal selection/expansion, pathology-confirmed neoplasia/tissue incidence, and post-cessation latency/late surveillance. One versioned index exposure covers multiplex and ex-vivo modified-cell recipient boundaries; human observational/interventional and animal branches stay separate. Baseline/incident, lesion class/origin, assay callability/scope/LOD/reference/genome build, VAF versus CCF, clone identity, versioned pathology taxonomy/review, organ/organism incidence, mixed multi-organ outcomes, persistence/cessation, and late risk-set denominators fail closed. Two independent units/components are a completeness floor, not power; missing/unknown/bounded/synthetic/model states remain distinct and visible. The committed demo is empty/failing SYNTHETIC TEST-ONLY; complete fixtures are invented TEST-ONLY tests. Maximum claim is `eligible_for_scoped_human_review` only, never mutation-rate/effect/risk/causal/oncogenic-safety/biological/clinical/readiness/treatment claims. The separate ledger adapter uses 100 exact selectors (16 source-level) with whole-occurrence conjunction including locus/region and the derived arm-level `late_unit_risk_bucket_status_ids` selector distinct from observation `late_unit_risk_status_ids`, exact source-digest namespacing, once-per-source private native validation, state/backfill visibility, and source/aggregate preflight with symbolic sizing. |
| [`docs/DELIVERY_CELL_COVERAGE_EMPIRICAL.md`](docs/DELIVERY_CELL_COVERAGE_EMPIRICAL.md) | **Delivery-cell coverage empirical intake:** six ordered noncompensating domains D1–D6 for target population/sampling/scope binding, direct target-cell reach, cell-resolved intended edit among diploid reached cells, exclusive intended-only target partition, regional/spatial mosaicism, and longitudinal/redosing/withdrawal/turnover durability. Animal, human observational/interventional, and ex-vivo modified-cell product branches stay separate; ex-vivo product and recipient chains are distinct; no plant/crop scope or cross-species transfer is added in this wave; multiplex fails closed pending per-locus joint evidence; independent-unit/donor/lot clustering and the two-unit/two-component floor are completeness, not power. Baseline ITT denominators, exclusions/unknowns, below-LOD vs observed-zero, direct cell/nucleus genotype vs bulk VAF, per-arm×stratum controls/regions/times, unresolved regions, longitudinal denominators/clocks, identity orthogonality, and missing/not-applicable/all-N/A inputs fail closed. The committed demo/request are visibly SYNTHETIC TEST-ONLY empty/failing controls; complete fixtures are invented tests only. Maximum claim is `eligible_for_scoped_human_review` only, never efficacy/safety/biological-validation/clinical-readiness/anti-aging/cosmetic-benefit/human-translation/commercialization. The separate ledger adapter uses 103 exact selectors (28 source-level) with whole-occurrence conjunction, exact source/scope/pin binding, once-per-source private native validation plus raw-source-bound cached revalidation, resource recomputation, and symbolic preflight/projection/replay. |
| [`applications/`](applications/) | Cross-repository application guides connecting base/CRISPR/RNA editing to sibling projects: [iris color change](applications/iris-color-change.md), [balding & hair follicles](applications/balding-and-hair-follicles.md), [regenerative medicine & aging](applications/regenerative-medicine-and-aging.md), [artificial wombs & IVF](applications/artificial-wombs-and-ivf.md), and [crops & controlled habitats](applications/crops-and-habitats.md) |
| [`case-studies/`](case-studies/README.md) | Sixteen open-access full-text literature reviews (18 catalog review links) (`CBE/ABE/Prime`, `CBE fidelity`, `ABE8e-Y149V`, `epegRNAs` Nelson 2022, `PE4/PE5/PEmax` Chen 2021, `OPTI-CGBE` Yuan 2021, `twinPE/Bxb1` Anzalone 2022, `multiplex T-cell BE` Webber 2019, `eVLPs` Banskota 2022, `COL7A1`, `KCNJ13`, `LMNA` progeria, `PCSK9` macaques, `CAR-T PIK3CD`, `eePASSIGE/eeBxb1` Pandey 2024, `ABE8e` Richter 2020) |
| [`EDITOR_PRECISION_FUNCTION_COMPARISON.md`](EDITOR_PRECISION_FUNCTION_COMPARISON.md) & [`CORRECTION_SCOPE.md`](CORRECTION_SCOPE.md) | Precision-vs-function readout comparison and legacy byte-pinned scope file retained for `settlement-006` digest verification (see [`reference/correction-scope.md`](reference/correction-scope.md) for the updated hub guide) |
| [`data/`](data/) | 26 verified Ensembl benchmark loci (24 human GRCh38 + 2 rice IRGSP-1.0 in [`data/loci.json`](data/loci.json) + [`data/loci_provenance.json`](data/loci_provenance.json), Ensembl release 116), 23 curated primary-study cards ([`data/studies.json`](data/studies.json)), 54 domain-linked observations ([`data/outcomes.json`](data/outcomes.json)), 13 Europe PMC additive modality studies ([`data/modalities_supplement.json`](data/modalities_supplement.json)) + 8 OA full-text provenance records ([`data/modalities_fulltext_provenance.json`](data/modalities_fulltext_provenance.json)), bundled vector/cloning profiles ([`data/oligo_vector_profiles.json`](data/oligo_vector_profiles.json)), plant errata addendum, and 20 SHA-256 Europe PMC provenance receipts |
| [`src/baseevidence/`](src/baseevidence/) & [`tests/`](tests/) | Pure-stdlib Python 3.11+ CLI for base/prime/ADAR/CRISPRi sequence analysis, local and streaming seed-indexed off-target candidate scans, diploid mosaicism modeling, cell-denominator auditing, receipt verification, web-bundle compilation, and portfolio settlement/perturbation artifacts |
| [`NEIGHBORS.md`](NEIGHBORS.md) | Map of how sibling repositories in the workspace link to this hub |

---

## Genome-Scale Candidate Scan (CLI)

`scan-offtargets --genome-fasta … --index-cache …` streams a plain or gzip FASTA
in chunks, builds a deterministic SQLite index of PAM-adjacent spacer chunks on
both strands, and recovers every site that has any exact chunk (pigeonhole-complete
for `max_mismatches + 1` chunks). Hits are rescored with the same per-site scorer
used by the local scan and can be scored with MIT, CFD, or both
(`--score-model`). The oracle test compares the indexed result set field-for-field
with brute-force scanning over the same bytes. The index remains in-silico: no
chromatin/accessibility context, no bulges or indels, and no wet-lab,
Cas-OFFinder-parity, or CHANGE-seq claim.

### Dataset Receipts and Measured-Data Checks (`v0.8.0`)

- **Dataset receipts.** A new `kind: dataset` receipt pins retrieval URLs, raw
  response bytes and canonical rows under `data/datasets/`; `basehub
  fetch-dataset`, `fetch-be-datahive`, `fetch-dataset-url` and `verify-datasets`
  retrieve, append-only pin and structurally verify samples without re-fetching.
- **BE-dataHIVE stride sample and stratified window benchmark.** [`data/datasets/be_datahive/`](data/datasets/be_datahive/)
  is a deterministic fixed-offset stride subset (4,034 rows) of the API-only
  BE-dataHIVE database — **not the full database**. `basehub benchmark-behive`
  evaluates both the legacy unstratified window prior (overall AUC **0.584**, ABE
  0.611, CBE 4–8 0.567) and the Wave D.1 stratified editable-base calibration
  (`ABE_canonical` editable-A AUC **0.656**, `CBE_canonical` editable-C AUC
  **0.609** with 5′-`TC` mean `0.2550` vs. `0.1935`, `ABE_CP` 0.503 / `CBE_CP`
  0.554 shifted windows, and `CGBE` 0.523). Separation remains descriptive and
  **not an efficiency prediction**. See
  [`docs/DATASET_BENCHMARK.md`](docs/DATASET_BENCHMARK.md).
- **GUIDE-seq empirical calibration (MIT vs. CFD).**
  [`data/datasets/guideseq_tsai2015/`](data/datasets/guideseq_tsai2015/) (Tsai et
  al., 2015 *Nat Biotechnol* Supplementary Table 2, 412 canonical 20-nt cellular
  cleavage sites) and
  [`data/datasets/guideseq_kleinstiver2015/`](data/datasets/guideseq_kleinstiver2015/)
  (Kleinstiver et al., 2015 *Nature*, 54 active / 95,775 inactive genomic
  candidates across 5 guides) are commit-pinned with SHA-256 receipts.
  `basehub benchmark-offtarget` shows CFD strongly outperforming MIT within
  1–4 mm across all PAMs (ROC-AUC **0.9581 vs. 0.8465**, PR-AUC **0.2625 vs.
  0.0607**) and on seed-intact Tsai off-targets (Spearman ρ **0.4761 vs.
  0.3426**), while MIT stays competitive on pure `NGG` candidates and avoids
  Doench's rare `CFD=0.0` table collapses — supporting dual MIT+CFD reporting.
  See [`docs/OFFTARGET_CALIBRATION.md`](docs/OFFTARGET_CALIBRATION.md).
- **Pinned GRCh38 chr21 and full-chromosome indexed scan.** [`data/datasets/grch38_chr21/`](data/datasets/grch38_chr21/)
  pins UCSC hg38 chr21 with a receipt. A receipted Colab T4 run indexed and
  scanned the whole 46.7 Mb chromosome: **2 exact hits** (the on-target site
  plus one exact duplicate elsewhere in chr21) and **4 low-risk hits at 4
  mismatches**, with an independent local rerun hit-identical and
  digest-identical, though the two report files are not byte-identical. It is still
  **in-silico, one chromosome, not whole-genome parity**, with no CHANGE-seq or
  wet-lab validation. See [`docs/GENOME_WIDE_SCAN.md`](docs/GENOME_WIDE_SCAN.md).
- **All-chromosome off-target scan (in-silico, completed once).** [`data/datasets/grch38_chromosomes/`](data/datasets/grch38_chromosomes/)
  pins all 24 hg38 nuclear chromosomes plus chrM with 25 receipts and a hashed
  manifest. [`scripts/genome_scan_all.py`](scripts/genome_scan_all.py) re-verifies
  every file before building anything, scans one chromosome per worker
  (`--jobs`, default 1) with token-suffixed per-chromosome caches, resumes
  safely and aggregates hits. A receipted A100 host-CPU run at `dc939be` with
  `--jobs 12` completed 25/25 chromosomes in 4,544 s with 0 failures:
  303,669,021 indexed sites, 3,088,286,401 bases and 290 hits (2 exact on
  chr21, 22 at 3 mm, 266 at 4 mm — 14 moderate and 274 low under committed
  `v0.9.4` labels, including 16 seed-intact 4-mm sites reclassified as
  `low_risk_distal_mismatches` on new scans; whole-genome specificity MIT
  65.50 / CFD 5.22), with chr21 exactly matching the earlier 6/6 committed
  evidence. Wave B added configurable `--pam`/`--max-mismatches`/`--chunk-count`,
  multi-guide/locus-panel batching, and an optional standalone 2-bit GPU scanner
  (`scripts/genome_scan_gpu.py`, CPU-parity verified; live A100 GPU run pending).
  Still in-silico, substitution-only, no CHANGE-seq or wet-lab validation. See
  [`docs/GENOME_WIDE_SCAN_ALL.md`](docs/GENOME_WIDE_SCAN_ALL.md).
- **Burst dispatch receipts.** `colab-mcp` is pinned to commit
  `b9ab3899e0f1fa493390b1fd6d54aa2e464ecdf1`; `scripts/colab_dispatch.py`
  hashes notebooks, assets and results into append-only JSON-lines receipts
  without promising a machine type. See
  [`docs/COMPUTE_DISPATCH.md`](docs/COMPUTE_DISPATCH.md).

## Core Framework: Three Questions Kept Separate

Whether evaluating an edit for a monogenic disease, an engineered tissue graft, a pigmentation pathway, or a crop trait, the toolkit keeps three engineering questions distinct:

1. **Sequence & Editor Fit:** What chemical change is required (`C·G→T·A` CBE, `A·T→G·C` ABE, transversion/indel via Prime Editing, or reversible repression via CRISPRi/ADAR), which Cas PAMs place the target base inside the editing window, and what bystander edits appear in that window? ([CBE](https://www.nature.com/articles/nature17946), [ABE](https://www.nature.com/articles/nature24644), [Prime](https://www.nature.com/articles/s41586-019-1711-4)).
2. **Delivery & Intended-Only Cell Coverage:** What fraction of the target cell population is actually reached (`reached / target`), edited (`intended_edited / reached`), and free of unwanted bystanders/indels (`intended_only / target`)? Bulk NGS read/allele fractions cannot silently stand in for diploid cell fractions.
3. **Functional Recovery, Off-Targets, and Durability:** Does the molecular edit translate to durable tissue/organ function without unacceptable DNA/RNA off-targets ([Grünewald et al., 2019](https://www.nature.com/articles/s41586-019-1161-z)), structural variants, or clonal drift?

---

## Quick Start (Python 3.11+, Standard Library Only)

```sh
python3 -m pip install -e .
```

### 1. In-Silico CRISPR, Base, Prime, ADAR RNA, CRISPRi/a, Off-Target & Mosaicism Tools

Inspect any of the 26 verified Ensembl benchmark loci (`24` human `GRCh38` + `2` rice `IRGSP-1.0` via `list-loci` / `compare-panel`) or supply a custom DNA/RNA sequence:

```sh
# End-to-End Unified Target Strategy Triage (single target or multi-target CSV/JSON batch)
basehub recommend-strategy --locus pcsk9-exon1-splice --tissue liver
basehub recommend-strategy --locus herc2-rs12913832 --tissue iris_stroma --require-reversible
basehub recommend-strategy --locus fgfr3-g380r-cgbe --tissue ex_vivo_cells
basehub recommend-strategy --locus osals-p171-cbe --tissue plant_protoplast
basehub batch-analyze --input examples/batch_targets_demo.json --csv-out artifacts/batch-summary.csv

# List verified Ensembl benchmark loci or run side-by-side comparison across all 26 targets
basehub list-loci
basehub list-loci --track rural-florida-agriculture
basehub compare-panel
basehub compare-panel --track bioprinting-workbench

# Quantitative Cargo-Payload, AAV 4.7 kb Packaging & Tissue-Barrier Delivery Comparator
basehub compare-delivery --modality abe --tissue liver
basehub compare-delivery --modality prime_editing --tissue iris_stroma --require-reversible

# DNA Base Editing (ABE/CBE/OPTI-CGBE, with +/- coding-strand translation & CGBE WCW/TCW/CCN motif rules)
basehub analyze-site --locus col7a1-c5047c-t
basehub analyze-site --locus fgfr3-g380r-cgbe
basehub analyze-site --locus osals-p171-cbe
basehub analyze-site \
  --sequence GCTAGCTAGCTAGCACGTAGCTAGCTAGGTGGCTAG \
  --position 15 --alt G \
  --editors spcas9_ngg spcas9_abe8e_y149v spg_ngn --frame 0 --coding-strand +

# Whole-Sequence De Novo Knockout Scanner (iSTOP premature stops + canonical GT/AG splice-site disruption)
basehub scan-knockout --locus angptl3-q135-istop
basehub scan-knockout --locus col7a1-c5047c-t

# Prime Editing (pegRNA PBS/RTT + PE3/PE3b nicking + epegRNA 8-nt linkers + silent PAM/MMR helper mutations)
basehub analyze-prime --locus hbb-e6v-rs334 --epeg-motif tevopreQ1
basehub analyze-prime --locus cftr-f508del-prime --epeg-motif tevopreQ1

# Paired-Flap twinPE Designer (programmable deletions, exon recoding & Bxb1 attB/attP recombinase landing pads)
basehub analyze-twinpe --locus pah-r408w-prime --edit-start 55 --edit-end 65 --payload-preset bxb1_attb_38bp
basehub analyze-twinpe --locus pcsk9-exon1-splice --edit-start 50 --edit-end 70 --payload ""

# Reversible ADAR RNA Base Editing (A->I/G nearest-neighbor score + arRNA A-C flip + optional A-G bystander shielding)
basehub analyze-rna-adar --locus idua-w402x-adar --shield-bystanders
basehub analyze-rna-adar --locus kcnj13-c158g-a --shield-bystanders

# Reversible CRISPRi / CRISPRa Promoter TSS-Window Scanner (+ and - strand promoters: AR, DKK1, OCA2)
basehub analyze-promoter --locus oca2-promoter-tss --mode crispri
basehub analyze-promoter --locus ar-promoter-tss --mode crispri

# Local Cas-dependent Off-Target Mismatch Scanner (Hsu et al. 2013 MIT + optional Doench et al. 2016 CFD scores; window 4-8 A/C hazard flags)
basehub scan-offtargets --protospacer GCTCGATGCTGCTGCTGCTG --reference TTTGCTCGATGCTGCTGCTGCTGTGGCCC --pam NGG --max-mismatches 4

# Genome-scale streaming FASTA seed-index candidate scan (both strands, SQLite cache; still in-silico)
basehub scan-offtargets --protospacer GCTCGATGCTGCTGCTGCTG --genome-fasta genome.fa.gz \
  --index-cache genome.offtarget.sqlite --build-index --pam NGG --max-mismatches 4 --score-model both

# Diploid Allele-to-Cell Coverage & 100-Cell Tissue Mosaicism Simulator
basehub simulate-mosaicism --delivery 0.35 --edit-prob 0.65 --purity 0.75 --ploidy 2

# Deterministic long-horizon clonal-dynamics scenario arithmetic (CLI-only, offline).
# Separates clone fractions/logs, locus VAF/logs, selection/exposure, clone-cell thresholds, and roles.
# Positive log state survives linear-float underflow; threshold timing is grid-sampled, not exact crossing.
# Hypothetical sensitivity analysis only: no malignant-conversion or clinical cancer prediction.
basehub simulate-clonal-dynamics --scenario examples/clonal_dynamics_demo.json

# Normalized regional clonal masses with global selection and conservative directed movement (CLI-only, offline).
# First-order operator splitting, regional/global VAF and roles, surveillance partitions, and conservative detection bounds.
# Finite logs preserve positive underflowed states. Coverage is not sensitivity; non-detection is not absence or spatial extent.
# Synthetic sensitivity only: no geometry, absolute counts, tissue function, metastasis, or clinical prediction.
basehub simulate-spatial-clonal-dynamics --scenario examples/spatial_clonal_dynamics_demo.json

# Independent epigenetic-state sensitivity arithmetic (CLI-only, offline).
# Exact relaxation/AUC for drift, exposures, pulses, maintenance, and withdrawal.
# Raw state-shift retention is not causal efficacy; surrogate markers are not function.
# No methylation clock, cell-state inference, rejuvenation, cancer, or clinical prediction.
basehub simulate-epigenetic-dynamics --scenario examples/epigenetic_dynamics_demo.json

# Donor-aware effective single-segment calibration + independent biological evidence gates (CLI-only, offline).
# Irregular per-series fits retain residuals, bounds, identifiability limits, and per-donor spread; timepoints are not donors.
# The committed demo is synthetic_only: exact recovery is not biological calibration, validation, safety, durability, or readiness.
basehub calibrate-epigenetic-dynamics --dataset examples/epigenetic_calibration_demo.json

# Declared independent-unit clonal/spatial empirical evidence accounting (CLI-only, offline).
# Enforces direct-count/regional/unit partitions, sample-only LOD bounds, and animal/function/durability cohort gates.
# Synthetic, derived, or inferred records never become measured evidence; sample bounds are not prevalence, absence, or extent.
# Research completeness is unverified and never enables biological/clinical claims or readiness; the demo is wholly synthetic.
# Schema and nonclaims: docs/CLONAL_SPATIAL_EMPIRICAL.md
basehub assess-clonal-evidence --dataset examples/clonal_spatial_empirical_demo.json

# Declared independent-unit chromatin/multi-omic empirical evidence accounting (CLI-only, offline).
# Seven separate native gates retain direct provenance, per-arm independent n, QC/batch/comparator and within-unit linkage requirements.
# Native ATAC/RNA/protein/pathology/physiology values are never normalized or compared; null stays unknown and synthetic/derived/model records cannot pass measured gates.
# Complete-looking declarations enable scoped human review only; all biological/clinical flags stay false. Schema: docs/CHROMATIN_MULTIOMIC_EMPIRICAL.md
basehub assess-chromatin-evidence --dataset examples/chromatin_multiomic_empirical_demo.json

# Declared independent-unit organismal-function empirical evidence accounting (CLI-only, offline).
# Seven physiological/adverse/durability domains with direct functional endpoint roles, matched (sex,strain,model,age) strata,
# per-stratum final/post-withdrawal completers, full ITT and 8-organ/lesion pathology, comparator/control scope, and induction/regimen timing.
# Proxies/molecular/resting markers never substitute; missing/null/false stay distinct and synthetic/derived/model records cannot pass measured gates.
# Complete-looking declarations enable scoped human review only; no efficacy, rejuvenation, safety, durability, clinical readiness, or authorization.
# Schema and nonclaims: docs/ORGANISMAL_FUNCTION_EMPIRICAL.md
basehub assess-organismal-function-evidence --dataset examples/organismal_function_empirical_demo.json

# Declared independent-unit pigmentation empirical evidence accounting (CLI-only, offline).
# Seven native gates: D1 calibrated multi-channel visible color with canonical tissue specimen/compartment rules;
# D2 direct melanocyte/eumelanin/pheomelanin state with 0-1 fraction bounds; D3 clonal/spatial distribution with
# LOD-only clone bounds and direct measured clone provenance; D4 genomic/chromatin safety with distinct-cell batch
# balance/conflicting-duplicate blocking and all off-target callable/LOD bounds; D5 selected tissue subgates and
# named iris components; D6 human/animal ITT, surveillance, per-stratum non-dosed negative controls, direct-pathology-
# only hazard confirmation with dosed hazard_control versus declared positive_reference, and blinding; D7 exact
# per-endpoint two-time post-withdrawal repetition with common completers and washout strictly after both primary
# horizon and withdrawal start.
# Cross-domain treated/core-comparator cohorts must agree, with only declared D6 positive_hazard_reference extras.
# Exact Decimal mixed arithmetic + interpreter-independent 4000-digit parsing; MAX_OBSERVATION_LOOKUPS=500000 is
# charged before every bucket match (used==match_calls==sum(by_domain)) beside the 200000 required-combination budget.
# Proxy/unselected/QC-only/non-selected IDs are inventoried but do not satisfy measured coverage.
# Valid measured nonresponse/rebound/loss and informative hazard lesions remain visible research accounting; they do
# not block research completeness or imply safety/efficacy. Contradictory outcomes and missing definitions still block.
# Synthetic/derived/model/proxy records cannot pass measured gates; complete-looking declarations enable scoped human
# review only; readiness is always false. Schema and nonclaims: docs/PIGMENTATION_EMPIRICAL.md
basehub assess-pigmentation-evidence --dataset examples/pigmentation_empirical_demo.json

# Declared independent-unit organismal-exposure empirical accounting (CLI-only, offline, standard library).
# Six native domains retain exact dose/time arithmetic, matrix-bound QC, native units/bounds, common completers,
# model-specific systemic/plant/target/off-target/release matrices, D5 cessation/horizon rules, and D6 recovery.
# No PK fitting, AUC/half-life/clearance/risk estimates, provenance authentication, pooling, or biological evidence creation.
# The committed demo is SYNTHETIC animal, failing/not_assessed, and not biological evidence; all readiness flags stay false.
# Schema, selectors, resource caps, pins, and nonclaims: docs/ORGANISMAL_EXPOSURE_EMPIRICAL.md
basehub assess-organismal-exposure-evidence --dataset examples/organismal_exposure_empirical_demo.json

# Declared independent-unit human/animal immune-pathology empirical accounting (CLI-only, offline, standard library).
# Six native domains retain exact antigen/matrix/cell/organ/assay/QC bindings, independent common completers,
# full animal ITT/necropsy/adjudication, exact D6 post-cessation mirrors, native bounds, and no cross-scope pooling.
# No biological model, immune-risk estimate, incidence comparison, composite score, provenance authentication, or biological evidence creation.
# The current demo is SYNTHETIC TEST-ONLY animal, empty/failing/not_assessed, and not biological evidence.
# Maximum claim is eligible_for_scoped_human_review only when all six domains are measured complete; all readiness flags stay false.
# Schema, resource caps, selectors, verified pins, and nonclaims: docs/IMMUNE_PATHOLOGY_EMPIRICAL.md
basehub assess-immune-pathology-evidence --dataset examples/immune_pathology_empirical_demo.json

# Declared independent-cluster human/animal reproductive/developmental empirical accounting (CLI-only, offline).
# Eight native domains preserve typed lifecycle/lineage, direct QC, exact schedules/common completers,
# conserved attrition, support/birth/offspring outcomes, and independent connected components without pooling.
# Two independent clusters are a record-completeness floor, not power. Support survival is not birth or equivalent gestation.
# Genotype/PGT/editing/transmission is not development or heritable safety; exposure/hormones/gametes are not fertility.
# The demo is SYNTHETIC TEST-ONLY animal, empty/failing/not_assessed; all biological/clinical/readiness flags stay false.
# Schema, selectors, resources, and nonclaims: docs/REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL.md
basehub assess-reproductive-developmental-evidence --dataset examples/reproductive_developmental_empirical_demo.json

# Declared independent-process plant regeneration/generational empirical accounting (CLI-only, offline).
# Seven native domains retain direct/callus pathways, explicit delivery route, typed lifecycle/lineage,
# conserved native denominators, per-scope controls/QC, independent components and common completers.
# Two components is a completeness floor, not power. Polyploid/sector resolution, destructive samples,
# viable off-types, ongoing editor/vector persistence, and functional reproductive controls fail closed.
# The SYNTHETIC TEST-ONLY demo is empty/failing/not_assessed with maximum none; all readiness flags stay false.
# Schema, exact limits/selectors, replay pins, and nonclaims: docs/PLANT_REGENERATION_GENERATIONAL_EMPIRICAL.md
basehub assess-plant-regeneration-generational-evidence --dataset examples/plant_regeneration_generational_empirical_demo.json

# Declared independent-organism longevity/aging empirical accounting (CLI-only, offline, standard library).
# Five native domains preserve survival/risk/terminal conservation, direct healthspan/frailty, challenge-specific
# recovery, late-life pathology/cause, and post-withdrawal survival/pathology mirrors without pooling or transfer.
# The demo is SYNTHETIC TEST-ONLY, empty/failing/not_assessed; complete records enable scoped human review only.
# No survival/lifespan/healthspan/resilience benefit, rejuvenation, ordinary-aging reversal, safety, efficacy,
# clinical readiness, or intervention authorization. Schema, selectors, pins, and nonclaims:
# docs/LONGEVITY_AGING_EMPIRICAL.md
basehub assess-longevity-aging-evidence --dataset examples/longevity_aging_empirical_demo.json

# Declared independent-organism cutaneous regenerative-repair empirical accounting (CLI-only, offline, standard library).
# Seven native domains D1-D7 cover closure/epithelial coverage, reepithelialization/architecture, appendage neogenesis,
# vascular/neural integration, direct function/mechanical competence, scar/fibrosis/adverse remodeling, and durability/reinjury.
# Animals and observational/interventional humans remain separate; support/withdrawal/implant lifecycle and exact mirrors fail closed.
# The demo is SYNTHETIC TEST-ONLY, empty/failing; complete animal/human fixtures are invented tests, not datasets or results.
# Maximum claim is eligible_for_scoped_human_review only: research completeness, never readiness/efficacy/safety/regeneration/translation.
# Schema, selectors, resources, pins, and nonclaims: docs/REGENERATIVE_REPAIR_EMPIRICAL.md
basehub assess-regenerative-repair-evidence --dataset examples/regenerative_repair_empirical_demo.json

# Declared two-component combination-interaction empirical accounting (CLI-only, offline, standard library).
# Five ordered noncompensating domains D1-D5 cover design/allocation/exposure attribution, component-specific
# PK/PD/overlap exposure, genomic instability/clonal expansion/neoplasia, multi-system adverse/direct harm,
# and cessation/resolution/rechallenge/late surveillance.
# Exactly two components keep component-member and exact A/B/AB/control regimen contexts distinct.
# The demo is SYNTHETIC TEST-ONLY, empty/failing; complete measured-looking fixtures are invented tests only.
# Maximum claim is eligible_for_scoped_human_review only; no interaction/synergy/safety/efficacy/readiness recommendation.
# Schema, selectors, resources, pins, and nonclaims: docs/COMBINATION_INTERACTION_EMPIRICAL.md
basehub assess-combination-interaction-evidence --dataset examples/combination_interaction_empirical_demo.json

# Declared genomic-instability/oncogenic empirical accounting (CLI-only, offline, standard library).
# Six ordered noncompensating domains D1-D6 cover exposure/persistence/baseline, chromosomal/structural instability,
# somatic sequence mutation/off-target editing, clonal selection/expansion, pathology-confirmed neoplasia/tissue incidence,
# and post-cessation latency/late surveillance.
# The demo is SYNTHETIC TEST-ONLY, empty/failing; complete measured-looking fixtures are invented tests only.
# Maximum claim is eligible_for_scoped_human_review only: research completeness, never mutation-rate/effect,
# causal/oncogenic-safety, efficacy/safety/readiness, or treatment recommendation.
# Schema, selectors, resources, pins, and nonclaims: docs/GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL.md
basehub assess-genomic-instability-oncogenic-evidence --dataset examples/genomic_instability_oncogenic_empirical_demo.json

# Declared delivery/target-cell coverage empirical accounting (CLI-only, offline, standard library).
# Six ordered noncompensating domains D1-D6 cover target population/sampling/scope binding, direct reach,
# cell-resolved intended edit, intended-only target partition, regional/spatial mosaicism, and longitudinal/
# redosing/withdrawal/turnover durability.
# Animal, human observational/interventional, and ex-vivo product/recipient chains stay separate; multiplex fails closed.
# Direct cell/nucleus genotype, baseline ITT denominators, below-LOD vs observed-zero, and >=2 independent units/components fail closed.
# The demo is SYNTHETIC TEST-ONLY, empty/failing; complete measured-looking fixtures are invented tests only.
# Maximum claim is eligible_for_scoped_human_review only; no efficacy/safety/biological-validation/readiness/translation/commercialization claim.
# Schema, selectors, resources, pins, and nonclaims: docs/DELIVERY_CELL_COVERAGE_EMPIRICAL.md
basehub assess-delivery-coverage-evidence --dataset examples/delivery_cell_coverage_empirical_demo.json

# Regional normalized skin-pigmentation state arithmetic (CLI-only, offline).
# Separate old/new pool indices, exact relaxation/AUC, UV input and withdrawal, and independent signaling interventions.
# Static direct-cell/bulk edit fractions have no genotype-signaling edge; ranges retain regional mosaicism without a mean.
# Synthetic/model states never pass empirical evidence gates or establish shade, SPF, mutation, cancer, cosmetic, or clinical claims.
# Direct empirical pigmentation evidence is separate and non-substitutable: docs/PIGMENTATION_EMPIRICAL.md; pool persistence is not D7 durability.
basehub simulate-pigmentation-dynamics --scenario examples/pigmentation_dynamics_demo.json

# Read-only cross-model evidence juxtaposition (CLI-only, offline); no simulator/calibrator or public assessment entrypoint runs, pooling, or safety score.
# Private empirical validation is recomputed for native mirrors; execution flags state this explicitly.
# Exact raw-byte pins, native scope/gates, empirical directness/LOD/cohort mirrors, scope/ID gaps, duplicate conflicts, and nonclaims are retained.
# Measured-looking declarations remain unverified; complete empirical/oncogenic evidence is review-only, never safety or readiness.
basehub compose-safety-evidence-ledger --request examples/cross_model_safety_ledger/request.json

# Separate byte-pinned chromatin/multi-omic adapter: seven native domains, exact feature/cell-type/perturbation IDs, compact native snapshots, private report revalidation.
basehub compose-safety-evidence-ledger --request examples/cross_model_safety_ledger/request_chromatin_multiomic.json

# Separate byte-pinned organismal-function adapter: seven domains, exact endpoint/outcome/organ/unit/assay IDs, matched cohorts, pathology grid, and outcome reconciliation.
basehub compose-safety-evidence-ledger --request examples/cross_model_safety_ledger/request_organismal_function.json

# Separate byte-pinned pigmentation empirical adapter: seven domains, exact endpoint/unit/assay/region IDs, compact native snapshots,
# private report revalidation, cross-domain/clone-provenance/resource/coverage-eligibility retention, and forged-counter rejection.
basehub compose-safety-evidence-ledger --request examples/cross_model_safety_ledger/request_pigmentation_empirical.json

# Separate byte-pinned organismal-exposure adapter: six domains, exact Decimal mirrors, private native revalidation,
# conjunctive analyte/matrix/unit/assay selectors, native QC/bounds/completer/resource retention, and no PK/safety inference.
# Schema and exact pins: docs/ORGANISMAL_EXPOSURE_EMPIRICAL.md
basehub compose-safety-evidence-ledger --request examples/cross_model_safety_ledger/request_organismal_exposure.json

# Separate byte-pinned immune-pathology adapter: six domains, exact Decimal mirrors, one private native revalidation per source,
# conjunctive antigen/matrix/cell/endpoint/outcome/organ/unit/assay occurrence selectors, native QC/cohort/D6/resource retention,
# and no public assessor/simulator/calibrator, pooling, biological/clinical claim, or legacy-byte change when immune is absent.
# Schema and verified pins: docs/IMMUNE_PATHOLOGY_EMPIRICAL.md
basehub compose-safety-evidence-ledger --request examples/cross_model_safety_ledger/request_immune_pathology.json

# Separate byte-pinned reproductive/developmental adapter: eight domains, once-per-source private native rebuild,
# typed subject/generation/endpoint/unit/assay selectors with whole-occurrence conjunction before union,
# exact Decimal and conditional nonclaims/resources, no public assessor/simulator/calibrator or cross-record stitching.
# Both example research and biological/clinical claims remain blocked/not_assessed; all readiness flags stay false.
# Schema and exact pins: docs/CROSS_MODEL_SAFETY_LEDGER.md and NEXT.md
basehub compose-safety-evidence-ledger --request examples/cross_model_safety_ledger/request_reproductive_developmental.json

# Separate byte-pinned plant regeneration/generational adapter: seven domains, once-per-source private native rebuild,
# 15 lifecycle/endpoint/assay/unit/QC selectors with whole-occurrence conjunction before deduplicated union,
# exact Decimal and conditional nonclaims/resources, no public assessor/simulator/calibrator or cross-record stitching.
# Example research is blocked_missing; biological/clinical is blocked_biological_or_clinical_nonclaim.
# Schema and exact pins: docs/PLANT_REGENERATION_GENERATIONAL_EMPIRICAL.md and docs/CROSS_MODEL_SAFETY_LEDGER.md
basehub compose-safety-evidence-ledger --request examples/cross_model_safety_ledger/request_plant_regeneration_generational.json

# Separate byte-pinned longevity/aging adapter: five domains, once-per-source private native validation,
# 30 selector families with whole-occurrence conjunction before deduplicated union, exact native mirrors,
# two-phase aggregate/nested/output preflight, and no public assessor/simulator/calibrator.
# Research is blocked_missing and biological/clinical is blocked_biological_or_clinical_nonclaim for the demo.
# Schema and exact pins: docs/LONGEVITY_AGING_EMPIRICAL.md and docs/CROSS_MODEL_SAFETY_LEDGER.md
basehub compose-safety-evidence-ledger --request examples/cross_model_safety_ledger/request_longevity_aging.json

# Separate byte-pinned cutaneous regenerative-repair adapter: seven D1-D7 domains, once-per-source private native validation,
# 73 exact selectors (11 source-level) with whole-occurrence conjunction before deduplicated union, same-context mirrors,
# exact full-report serialization projection, and no public assessor/simulator/calibrator or cross-source stitching.
# The demo is SYNTHETIC TEST-ONLY, empty/failing: research is blocked_missing and biological/clinical is
# blocked_biological_or_clinical_nonclaim; all readiness flags stay false.
# Schema and exact pins: docs/REGENERATIVE_REPAIR_EMPIRICAL.md and docs/CROSS_MODEL_SAFETY_LEDGER.md
basehub compose-safety-evidence-ledger --request examples/regenerative_repair_empirical_ledger_demo.json

# Separate byte-pinned combination-interaction adapter: five ordered noncompensating domains, 61 exact selectors
# (7 source-level), whole-occurrence conjunction before deduplicated union, exact source-digest namespacing,
# once-per-source private native validation, strict symbolic size/Unicode/Decimal parity, and exact projection caps.
# The demo is SYNTHETIC TEST-ONLY, empty/failing: research is blocked_missing and biological/clinical is
# blocked_biological_or_clinical_nonclaim; all readiness flags stay false.
# Schema and exact pins: docs/COMBINATION_INTERACTION_EMPIRICAL.md and docs/CROSS_MODEL_SAFETY_LEDGER.md
basehub compose-safety-evidence-ledger --request examples/combination_interaction_empirical_ledger_demo.json

# Separate byte-pinned delivery-cell coverage adapter: six ordered noncompensating domains, 103 exact selectors
# (28 source-level), whole-occurrence conjunction, exact source/scope/pin binding, once-per-source private native
# validation plus raw-source-bound cached revalidation, resource recomputation, symbolic preflight/projection/
# no-clobber/replay, and no public assessor/simulator/calibrator or cross-source stitching.
# The demo is SYNTHETIC TEST-ONLY, empty/failing: research is blocked_missing and biological/clinical is
# blocked_biological_or_clinical_nonclaim; all readiness flags stay false.
# Schema and exact pins: docs/DELIVERY_CELL_COVERAGE_EMPIRICAL.md and docs/CROSS_MODEL_SAFETY_LEDGER.md
basehub compose-safety-evidence-ledger --request examples/delivery_cell_coverage_empirical_ledger_demo.json

# Multiplexed Graft Yield & Cas9 DSB Translocation Comparator (e.g., B2M + CIITA + TRAC hypoimmune KO)
basehub simulate-multiplex --loci 3 --efficiency 0.8 0.75 0.7 --purity 0.9 --confidence 0.95

# Bench-ready oligo / synthetic-RNA / amplicon-primer orders (in-silico, order-ready text)
basehub design-oligos --locus pcsk9-exon1-splice --guide-type sgRNA --csv-out artifacts/pcsk9-sgRNA-order.csv
basehub design-oligos --locus hbb-e6v-rs334 --guide-type epegRNA --include-pe3 --out artifacts/hbb-epeg.json
basehub design-oligos --locus aavs1-ppp1r12c-intron1 --guide-type twinPE --out artifacts/aavs1-twinpe.json
basehub design-oligos --locus ccr5-exon3-twinpe --guide-type twinPE --csv-out artifacts/ccr5-twinpe-order.csv
basehub design-oligos --sequence GCTAGCTAGCTAGCACGTAGCTAGCTAGGTGGCTAGCTAGC --position 15 --alt G --mode all
basehub design-oligos --sequence GCTAGCTAGCTAGCACGTAGCTAGCTAGGTGGCTAG --edit-start 15 --edit-end 20 --mode primer --compact-window-mode

# Verify the 13-paper Europe PMC additive modality supplement
basehub audit-modalities

# Rebuild or verify byte-exact parity of the static web explorer bundle
basehub build-web-bundle --check
```

*(Both `basehub` and legacy `baseevidence` invoke the exact same CLI; for PowerShell without editable install, set `$env:PYTHONPATH='src'` and run `python -m baseevidence.cli ...`.)*

### 2. Chemistry Direction, Catalog Audits, and Provenance Receipts

```sh
baseevidence change-class A G --coordinate-system reference_forward_strand
baseevidence correction-class --pathogenic G --corrected A --coordinate-system reference_forward_strand
baseevidence schema
baseevidence verify-receipts --json
baseevidence audit-studies data/studies.json --out artifacts/source-audit
baseevidence audit-outcomes data/outcomes.json --studies data/studies.json --out artifacts/outcome-audit
baseevidence audit-outcomes data/outcomes.json --studies data/studies.json --domain adverse_events --out artifacts/adverse-events
baseevidence rollup-domains data/outcomes.json --studies data/studies.json --out artifacts/domain-rollup
baseevidence audit-coverage --out artifacts/coverage-audit.json
baseevidence audit-count-coverage examples/coverage.json --out artifacts/count-demo
baseevidence audit-variant-batch examples/variant_batch.json --out artifacts/variant-demo
baseevidence audit-plant-addendum data/plant_addendum.json --studies data/studies.json --json
baseevidence audit-plant-agriculture --out artifacts/plant-ag-rollup
baseevidence export-desk-receipt --outcomes data/outcomes.json --studies data/studies.json --plant-addendum data/plant_addendum.json --out artifacts/desk-receipt.json
baseevidence fetch-receipt 41931046 --out data/beacon_response_receipt.json --raw-dir data/raw

# Dataset sample receipts (offline structural verify; fetchers are append-only)
basehub fetch-dataset be-datahive --out data/datasets/be_datahive
basehub fetch-be-datahive --out data/datasets/be_datahive
basehub fetch-dataset-url grch38_chr21 https://hgdownload.soe.ucsc.edu/goldenPath/hg38/chromosomes/chr21.fa.gz --out data/datasets/grch38_chr21 --filename chr21.fa.gz
basehub verify-datasets
basehub benchmark-behive
basehub benchmark-offtarget
```

### 3. Cross-Repo Portfolio Settlement & Perturbation Pack Commands

Legacy `settlement-001` through `settlement-007` and virtual-cell perturbation dry-run pack commands remain supported and tested:

```sh
baseevidence emit-settlement --scenario examples/settlement-001/scenario.json --out artifacts/settlement-contribution.json
baseevidence emit-settlement-002 --scenario examples/settlement-002/scenario.json --out artifacts/settlement-002-contribution.json --gaps-out artifacts/settlement-002-site-evidence-gaps.json
baseevidence emit-settlement-003 --scenario examples/settlement-003/scenario.json --out artifacts/settlement-003-operations-contribution.json
baseevidence emit-settlement-004 --scenario examples/settlement-004/scenario.json --out artifacts/settlement-004-operations-contribution.json
baseevidence emit-settlement-005 --scenario examples/settlement-005/scenario.json --out artifacts/settlement-005-operations-contribution.json
baseevidence emit-settlement-006 --scenario examples/settlement-006/scenario.json --out artifacts/settlement-006-operations-contribution.json
baseevidence emit-settlement-007 --scenario examples/settlement-007/scenario.json --out artifacts/settlement-007-operations-contribution.json
baseevidence perturbation-request-pack --check
```

### 4. Run Tests & End-to-End Verification

```sh
PYTHONPATH=src python3 -B -m unittest discover -s tests -v
python3 -B scripts/verify_hub.py
```

`scripts/verify_hub.py` runs the full unittest suite alongside receipt verification,
additive modality auditing, pinned Addgene vector sequence verification (`#132777` &
`#174038`), and byte-exact `docs/data/hub-bundle.json` checking, emitting a live
machine-readable JSON summary of counts rather than relying on static prose totals.
Final Wave 21 organismal-exposure documentation-audit verification: **50 native
focused tests** and **90 ledger tests** pass; full discovery and `verify_hub.py`
each report **947 tests**. Ruff, deterministic native/ledger replay, stdout/file
equality, exclusive no-clobber/race/dangling-symlink and malformed-input
no-output checks, `git diff --check`, and scoped Wave 21 changed-file secrets
checks are clean. The empty synthetic native artifact and composed output are
byte-identical without regeneration. Earlier artifact/request pins and the
original, chromatin/multi-omic, organismal-function, and pigmentation composed
replay hashes are preserved; the exposure pins are recorded in
[`docs/ORGANISMAL_EXPOSURE_EMPIRICAL.md`](docs/ORGANISMAL_EXPOSURE_EMPIRICAL.md).
This documentation/current branch is **not yet checkpointed or published**. No
real measured dataset, biological result, checkpoint, tag, push, publication,
or biological validation is added or claimed.

**Wave 22 immune-pathology independent release verification is green:**
the native independent closure audit and ledger independent audit are clean.
Focused independent-reviewed suites passed **46 native immune-pathology tests**
and **103 cross-model ledger tests**. Full `uvx ruff check src tests` passed.
Full `PYTHONPATH=src python3 -B -m unittest discover -s tests -v` passed
**1006 tests**. `python3 -B scripts/verify_hub.py` passed **1006 tests**,
verified **20 receipts**, **13 modalities**, and **2 vectors**, and reported
**web bundle ok**. Deterministic native regeneration and two composed CLI
replays matched; no-clobber/append-only behavior passed; stdout/file bytes
matched. The changed-file credential scan found only two public scientific
constant identifiers, manually inspected, with no credentials found. All **15
prior artifact/request pins** and all **five prior composed replay hashes** were
preserved unchanged. The separate immune-pathology native and ledger contracts
and verified pins are documented in
[`docs/IMMUNE_PATHOLOGY_EMPIRICAL.md`](docs/IMMUNE_PATHOLOGY_EMPIRICAL.md).
The Wave 22 checkpoint configuration is branch
`wave/immune-pathology-empirical-2026-12-18` with annotated tag
`checkpoint/wave22-immune-pathology-empirical-2026-12-18`. No commit hash or
push/publication assertion is embedded here; the external checkpoint manifest
is the publication and remote-state record. The demo remains SYNTHETIC TEST-ONLY
animal, empty/failing/`not_assessed`, and not biological evidence. No real
measured dataset or biological result is added.

**Wave 23 reproductive/developmental final release verification is GO after all
fixes.** The focused history remains **56 native tests**, native signoff
**104/104 expectations**, **117 ledger tests**, independent ledger review **no
material findings**, and **173 combined focused tests**. Final Ruff checking of
`src`, `tests`, and `scripts` is clean. Full
`PYTHONPATH=src python3 -B -m unittest discover -s tests -v` passed **1,076
tests**. `python3 -B scripts/verify_hub.py` passed **1,076 tests**, verified
**20 receipts**, **13 modalities**, and **2 vectors**, and reported **web bundle
ok**. `git diff --check` is clean; deterministic native/composed double replay
and no-clobber checks passed; all **17 prior artifact/request pins** and all
**six prior composed outputs** remain preserved with no reproductive/developmental
leakage; and the changed-file secrets scan is clean. The final independent
release audit is **GO**, including **209/209 mandatory-role deletions blocked**,
**40/40 role substitutions failed closed**, and mixed D4 stage cross-binding
probes blocked.

The native and ledger contracts are documented in
[`docs/REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL.md`](docs/REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL.md)
and [`docs/CROSS_MODEL_SAFETY_LEDGER.md`](docs/CROSS_MODEL_SAFETY_LEDGER.md).
The separate example request remains `blocked_missing`/`not_assessed` for
research completeness and `blocked_biological_or_clinical_nonclaim` for
biological/clinical claims. The Wave 23 checkpoint configuration is branch
`wave/reproductive-developmental-empirical-2026-12-19` with annotated tag
`checkpoint/wave23-reproductive-developmental-empirical-2026-12-19`. No commit
hash or push/publication assertion is embedded here; the external checkpoint
manifest is the publication and remote-state record. No real measured dataset,
biological result, safety conclusion, or clinical validation is added.

---

## Wave 24 Plant Regeneration/Generational Empirical Accounting

Version `0.9.6` adds the standard-library, offline native intake and separate
read-only safety-ledger adapter documented in
[`docs/PLANT_REGENERATION_GENERATIONAL_EMPIRICAL.md`](docs/PLANT_REGENERATION_GENERATIONAL_EMPIRICAL.md)
and [`docs/CROSS_MODEL_SAFETY_LEDGER.md`](docs/CROSS_MODEL_SAFETY_LEDGER.md).
The exact contracts are:

```sh
basehub assess-plant-regeneration-generational-evidence --dataset examples/plant_regeneration_generational_empirical_demo.json [--out <PATH>]
basehub compose-safety-evidence-ledger --request examples/cross_model_safety_ledger/request_plant_regeneration_generational.json [--out <PATH>]
```

Input schema is `baseevidence-plant-regeneration-generational-empirical-input/1`;
output schema is `baseevidence-plant-regeneration-generational-empirical/1`;
analysis kind is
`offline_deterministic_plant_regeneration_generational_independent_unit_evidence_accounting`.
Seven exact `plant_regeneration_generational_empirical.` domains retain direct
and callus-mediated regeneration, rooting/acclimatization/establishment,
somaclonal genomic/epigenomic instability, regenerated-plant phenotype/function,
reproduction/fertility, clonal propagation/cycle stability, and sexual
transmission/generational outcomes.

Native typed lifecycle/lineage, conserved denominators, exact Decimal schedules
and values, per-scope controls/QC/provenance, destructive-sampling and viable-
off-type retention, sector/homeolog/haplotype/dosage resolution, ongoing editor/
vector integration/expression, and self/reciprocal/fertile-reference controls
fail closed. Independent process components are not molecular event counts; two
components per exact requirement/scope is a completeness floor, never power.
Autonomous apomixis is not a sexual generation, T1 detection is not T2+
descendant reproduction, and populated-domain N/A relabeling blocks. The guide
documents all 15 exact selector kinds, whole-occurrence conjunction before
deduplicated union, and exact native/composer resource ceilings.

The 10,873-byte input is visibly **SYNTHETIC TEST-ONLY**, empty/failing, with all
seven domains `not_assessed` and maximum `none`. Composed research is
`blocked_missing`; biological/clinical is
`blocked_biological_or_clinical_nonclaim`. Complete measured-looking custom
records can reach only `eligible_for_scoped_human_review`. Biological validation,
agronomic/field efficacy, ecological/heritable safety, food/feed safety,
cultivar/commercial/environmental-release readiness, human clinical safety/
efficacy/readiness, lifespan/rejuvenation, and authorization remain false or
unsupported. Wave 21 retains exposure/persistence/release and Wave 23 human/
animal reproduction; field/multi-season, environmental-release, and food/feed
assessments remain separate with no composite score or human aging transfer.

Existing plant catalog entries remain abstract-only. The guide's citations are
source rationale only: they preserve the shared-founder/four-off-target,
tissue-culture-direct-embryogenesis, wheat-correction, online-first metadata,
Arabidopsis-specific, diploid-potato mosaic, rice generational-persistence,
apomixis, in-planta germline, and functional-fertilization boundaries and never
validate the demo.

Current observed focused evidence is native independent semantic/security/release
**GO with 116/116 tests**, plant-ledger independent functional audit **GO with
17/17 tests**, full focused ledger suite **134/134**, **874/874 transition
deletions blocked**, **789/789 scope-role deletions blocked**, and all **19 prior
artifact/request + 7 prior composed pins preserved**. Different-hash-seed native/
composed replays were byte-identical, stdout/file matched, and no-clobber was
preserved.

After final remediation, `uvx ruff check src tests scripts` passed; full
discovery reported **1,209 tests OK in 1167.041s**, including native **116/116**,
plant ledger **17/17**, and full ledger **134/134**. `verify_hub.py` reported
**1,209 tests OK in 1152.387s**, with **20 receipts**, **13 modalities**,
**2 vectors**, and **web bundle OK**. Independent `PYTHONHASHSEED=0/1` native and
composed replay was exact; stdout equaled files, and no-clobber returned exit 2
with empty stdout and unchanged destinations. All **19 prior artifact/request
hashes** and **7 prior composed hashes** remained unchanged under both seeds,
and no-plant outputs lacked plant vocabulary. `git diff --check` was clean; the
21-path secrets review found only the descriptive `ANALYSIS_KIND` false positive
and no credentials. Logs are under `/tmp/kilo/wave24-readonly-9YitH1sI/`:
`replay-summary.json`, `unittest-full.stderr`, `verify-hub.stdout`, and
`verify-hub.stderr`.

Exact pins are native **93,721 bytes**, SHA-256
`4e32df7f1961486cd31f10645dfded6489cf8cb4c30cae8cec65ce6c64495f02`;
request **2,928 bytes**, SHA-256
`e4fda03e5a002f94a218e65831c76410d1798b161a7338f43c05f58cf2f88927`;
and composed output **205,019 bytes**, SHA-256
`56dfa42fb950f968b7dc4fb8069b941c867088620b7fe1752918e75eeb15c0ea`.
The synthetic input demo has no replay-pin hash. Proposed checkpoint configuration
is branch `wave/plant-regeneration-generational-empirical-2026-12-19` (the current
working branch) with annotated tag
`checkpoint/wave24-plant-regeneration-generational-empirical-2026-12-19`.
**No checkpoint commit, tag, or push has been created or performed; the tag has
not been created or pushed.** This is agent-run research accounting only, with
no wet-lab work or owner independent review.

---

## Wave 25 Longevity/Aging Empirical Accounting

Version `0.9.7` adds the standard-library, offline native assessor and separate
read-only safety-ledger adapter on branch
`wave/longevity-aging-empirical-2026-12-21`. The native contract is documented in
[`docs/LONGEVITY_AGING_EMPIRICAL.md`](docs/LONGEVITY_AGING_EMPIRICAL.md); ledger
selectors, composition limits, and replay behavior are in
[`docs/CROSS_MODEL_SAFETY_LEDGER.md`](docs/CROSS_MODEL_SAFETY_LEDGER.md).

```sh
basehub assess-longevity-aging-evidence --dataset examples/longevity_aging_empirical_demo.json [--out <PATH>]
basehub compose-safety-evidence-ledger --request examples/cross_model_safety_ledger/request_longevity_aging.json [--out <PATH>]
```

The input schema is `baseevidence-longevity-aging-empirical-input/1`, the output
schema is `baseevidence-longevity-aging-empirical/1`, and the analysis kind is
`offline_deterministic_longevity_aging_independent_unit_evidence_accounting`.
Five independently requestable domains are:

- `longevity_aging_empirical.full_survival_and_lifespan`;
- `longevity_aging_empirical.longitudinal_healthspan_and_frailty`;
- `longevity_aging_empirical.challenge_specific_resilience_and_recovery`;
- `longevity_aging_empirical.late_life_pathology_and_cause_of_death`; and
- `longevity_aging_empirical.post_withdrawal_durability_with_survival_and_pathology`.

The ledger accepts exactly 30 longevity selector families. Every nonempty
selector kind must match within one native observation, pathology, risk-interval,
terminal-disposition, or source-aggregate occurrence before qualifying
occurrences are unioned and deduplicated for requested-ID coverage. Registry
joins, cross-source/cross-phase stitching, QC-only promotion, and survivor or
comparator substitution cannot manufacture coverage. Private native validation
runs exactly once per source; no public assessor, simulator, or calibrator runs.
Two-phase aggregate/nested/output preflight bounds candidate scopes, selector
occurrences and gap work, adapter status records/work, and the conservative
serialized lower bound before materialization.

The committed examples are visibly **SYNTHETIC TEST-ONLY**, empty/failing, and
nonbiological. Native core domains are `not_assessed`; composed research
completeness is `blocked_missing` with `claim_supported=false`, and the
biological/clinical claim is `blocked_biological_or_clinical_nonclaim` with
`claim_supported=false`. Even genuine complete measured records permit at most
`eligible_for_scoped_human_review`. No survival benefit, lifespan or healthspan
extension, rejuvenation, ordinary-aging reversal, resilience or recovery benefit,
safety, efficacy, clinical readiness, or intervention authorization is asserted.
Progeroid, non-mammalian, ordinary-aging mammalian, animal, and human scopes do
not transfer into one another.

### Focused audits, replay, and exact pins

Native independent semantic/security review is **GO after remediation**, with
**49/49 native tests**. Ledger independent semantic/security review is **GO after
two-phase preflight and deterministic replay remediation**, with **19/19
longevity ledger tests** and **153/153 tests** in the complete focused
`tests.test_cross_model_safety_ledger` suite. Deterministic valid and invalid
nonempty replay is byte-exact under `PYTHONHASHSEED=0`, `PYTHONHASHSEED=1`, and `PYTHONHASHSEED=42`;
stdout/file equality, exclusive no-clobber, aggregate/nested/output preflight,
and scope-mismatch precedence are covered. All **21 legacy artifact/request
pins plus 8 legacy composed pins** remain unchanged. The new inventory is **23
artifact/request pins plus 9 composed pins**, and no-longevity output preserves
exact legacy bytes and contains no longevity vocabulary.

| Wave 25 artifact or deterministic output | Bytes | SHA-256 |
| --- | ---: | --- |
| `examples/cross_model_safety_ledger/longevity_aging_empirical.json` | 33,160 | `c66c966113e8dabfca5e55a7c26645a6bf8b76844e1fc830420bdffdbdc109e2` |
| `examples/cross_model_safety_ledger/request_longevity_aging.json` | 2,169 | `e8c9537b434b77620df100cc31cd80761e73a8cf0458559524f9d97c90e26cde` |
| Deterministic composed request stdout; no composed output file is committed | 129,002 | `81eacf6ae1a4953694d5784b3df414554bba7dbe894a475ed09670833e032f5d` |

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

The proposed checkpoint remains **not created or pushed** until the publication step; it is **not complete**. No real measured dataset, wet-lab work, owner independent source review, biological validation, or clinical result is added by this documentation.

## Wave 26 — regenerative-repair empirical accounting, ledger integration, and release documentation (2026-12-22, agent-run)

### Scope, version, and non-claims

`basehub assess-regenerative-repair-evidence` accepts
`baseevidence-regenerative-repair-empirical-input/1`, emits
`baseevidence-regenerative-repair-empirical/1`, and records analysis kind
`offline_deterministic_regenerative_repair_independent_unit_evidence_accounting`
under scope key `regenerative_repair_empirical`. The separate read-only ledger
adapter accepts that emitted report and composes the synthetic request
`examples/regenerative_repair_empirical_ledger_demo.json` without public
assessor invocation, simulation, calibration, pooling, or cross-source stitching.
Package/version surfaces are `pyproject.toml` and `src/baseevidence/__init__.py`
version **`0.9.8`** (current released Wave 25 version is `0.9.7`, preserved
historically).

The seven non-pooled native domains are ordered D1–D7:

1. D1 `regenerative_repair_empirical.macroscopic_wound_closure_and_epithelial_coverage`
2. D2 `regenerative_repair_empirical.reepithelialization_and_tissue_architecture`
3. D3 `regenerative_repair_empirical.appendage_neogenesis_and_patterning`
4. D4 `regenerative_repair_empirical.vascular_and_neural_integration`
5. D5 `regenerative_repair_empirical.tissue_specific_function_and_mechanical_competence`
6. D6 `regenerative_repair_empirical.scar_fibrosis_contracture_and_adverse_remodeling`
7. D7 `regenerative_repair_empirical.post_withdrawal_repair_durability_and_reinjury_response`

The committed demo artifact and request are visibly **SYNTHETIC TEST-ONLY**,
empty, and failing; complete animal, observational-human, and interventional-human
records exist only as invented TEST-ONLY fixtures in tests, not committed
datasets, biological examples, or results. The maximum positive claim is exactly
`eligible_for_scoped_human_review`: research evidence completeness eligible for
scoped human review only, never biological/clinical readiness, efficacy, safety,
cosmetic benefit, regeneration proof, human translation, or intervention
authorization. No ARRIVE 2.0, SYRCLE, or WRAHPS certification and no biological
validation is claimed.

### Accounting rules that fail closed

- **Independent unit/component accounting:** independent n is the organism (or
  declared connected component); wounds, sites, limbs, digits, sections, fields,
  images, constructs, assays, technical replicates, and repeated visits are nested
  and never bonus n. Reciprocal paired controls count the organism once. Union-find
  connects assignment, injury, cage, litter, housing, operator, run, and assay/
  imaging/pathology/mechanics batch aliases; cross-arm or asymmetric aliases block.
  At least two organisms and two connected components per exact arm/stratum are a
  completeness floor, never power. Allocated zero-site organisms cannot disappear.
- **Missing/null vs measured zero and all-N/A/zero analysis sets:** missing/null is
  unknown; measured `observed_zero` is explicit quantitative zero only unbounded
  by LOD/LOQ; below-LOD/LOQ keeps a null value with exact bound; measured negative
  retains a value. Empty/allocation-less analysis sets yield
  `unknown_no_analysis_set`; missing/unknown/support-incompatible units or fewer
  than two organisms/components yield `insufficient`; `complete_with_declared_exclusions`
  still requires two organisms and two components. `0/0` is undefined, never zero
  percent/completion. All-N/A/empty/non-measured sets or zero adverse denominators
  never establish coverage, absence, benefit, or safety; populated N/A blocks.
- **Whole-occurrence conjunction and same-context mirrors:** the ledger's 73
  selectors (11 source-level, 62 occurrence-level) must all co-occur within one
  native observation, adverse-record, or terminal-disposition occurrence before
  deduplicated union; registries/occurrences/sources are never stitched. Requirement,
  assay, QC, observation, and adverse mirrors require same arm/stratum/cohort or
  same organism/wound-site scope plus mirror time horizon; terminal mirrors are
  context-scoped and never use a domain-global union.
- **Observational/interventional design separation:** `animal_in_vivo`,
  `human_observational`, `human_interventional`, and ineligible `ex_vivo_construct`
  remain separate. Exact exposure/allocation classes block relabeling
  `randomized=false` as observational or observed exposure as assigned intervention.
  Human observational records cannot invent randomization, sham procedures, cages,
  litters, housing, injury runs, research biopsies, or necropsies. Randomization is
  not universally required. No animal-to-human, species, site, or age transfer.
- **Support/withdrawal/implant lifecycle:** withdrawal declares actual final
  administration, cessation status (`closed`/`ongoing`/`unknown`), withdrawal event,
  each temporary support ID/kind/removal-or-completion time, persistent support
  status, durability phases, and implant removal. Persistent phase/registry support
  sets must be nonempty and exactly match; persistent support never satisfies
  unassisted durability. Unassisted origin is `max(administration cessation, every
  closed support removal, measured implant removal)`; concurrent carryover yields
  null/unknown origin. Implant states `absent`/`present`/`removed`/`persistent`
  require exact support/removal identity; `removed` requires measured removal and
  `present`/`persistent` cannot declare removal. Post-removal persistent observations
  or adverse records block. No universal follow-up duration is imposed.
- **Exact resource projection and caps:** native parsing enforces byte/depth/node/
  digit/magnitude and registry/work caps (32 MB input, 64 MB output, depth 128,
  1,000,000 nodes, 4,000-digit/string limits, 4,096 organisms/components, 262,144
  observations, 1,000,000 required combinations/candidate scopes/index/graph work,
  512 retained gaps per domain). The ledger preflights raw lifecycle items (512),
  raw lifecycle replication work (200,000), per-source category caps, and an exact
  non-underestimating source/report serialization projection including full
  coverage records, contexts, mirrors, conflicts, and self-accounting; 32 MB
  composed output is checked before coverage expansion and again during encoding.
- **Deterministic strict-finite canonical JSON and atomic no-clobber CLI:** output
  is compact, recursively sorted, strict-finite UTF-8 with exact decimal lexemes
  and one trailing newline, identical to stdout/file bytes independent of locale.
  `--out` writes an invocation-private temporary file, fsyncs, and atomically
  hard-links exclusively to the final path, never overwriting existing files,
  dangling symlinks, or race winners; two full content passes verify identity
  before stdout success. Errors exit 2 without traceback or partial stdout; failed
  stdout never unlinks a published final artifact. The ledger retains the same
  append-only no-clobber behavior.
- **Legacy preservation:** all **23 pre-Wave26 artifact/request pins plus 9
  pre-Wave26 composed pins** remain byte-exact. Current inventory is **25
  artifact/request pins plus 10 composed pins**. No-regenerative ledger output
  preserves legacy bytes and contains no regenerative-repair vocabulary.

### CLI usage

```sh
# Native assessor; --out is optional and never overwrites.
basehub assess-regenerative-repair-evidence \
  --dataset examples/regenerative_repair_empirical_demo.json [--out <PATH>]

# Existing safety-evidence ledger CLI using the new synthetic demo request.
basehub compose-safety-evidence-ledger \
  --request examples/regenerative_repair_empirical_ledger_demo.json [--out <PATH>]
```

### Wave 26 exact demo and replay pins

| Artifact or deterministic output | Bytes | SHA-256 |
| --- | ---: | --- |
| `examples/cross_model_safety_ledger/regenerative_repair_empirical.json` | 59,541 | `b10067c0f0e8da21cae5b06b098d963fd3845a5bd06155448575fdfa79bc3bf4` |
| `examples/regenerative_repair_empirical_ledger_demo.json` | 2,795 | `d0b6c51e917d56629211627c085eac5375fef0fdea2a7da20b0b303b995b710a` |
| Deterministic composed request stdout; no composed output file is committed | 277,957 | `d699aa60a477db8921be7c7b1d60ac70dfcde7d94a1a67cf137507a41913d84e` |

Complete **invented TEST-ONLY** replay references from generated fixtures (not
committed biological examples or datasets) are:

| TEST-ONLY fixture | Native artifact bytes / SHA-256 | Composed stdout bytes / SHA-256 |
| --- | --- | --- |
| Animal | 3,416,870 / `556115510e3f88f4f5a4711995a3011d6c603cdf5ebf756c50ee5997e346acd2` | 29,724,204 / `ecda573def01da98c4776d3fdb0c5f5ab199dee11fd8a88c097efd67243713b4` |
| Observational human | 3,156,612 / `2412799e928a866a2b1bb603cdb7248eef7296d0cfef5d959ef352c4424e3ad8` | 25,158,548 / `70e6879df46a852948d0d3b4dbf6d5b6bd868150d1f6bdcce1c29b718374075b` |
| Interventional human | 3,156,617 / `07bec86e2d7f90a1d94d2cf8011de7c71484447323bfee7714e0a2f319a86120` | 25,162,253 / `eef349e786665d30cf01acb57c296ff439ed62aa62f28989f3bb907276209656` |

No large generated complete report is committed. The request and both claims of
the synthetic demo remain blocked (`blocked_missing` and
`blocked_biological_or_clinical_nonclaim`), all readiness flags false.

### Independent audits and final Wave 26 post-remediation verification — GO

Independent closure audits are all GO: native scientific
`ses_d666b06d9ffeNF59jo4VoCD1rD`, native semantic
`ses_d666b4d8dffetRbt6NELPUUzd7`, native security
`ses_d666b2de1ffe0YrWvOWoSCgjD0`, ledger semantic
`ses_d63ccfa24ffeEUZDWXjzPfgLOY` (final), and ledger security
`ses_d63cd3f80ffepROJuXt9XXk3Pi` (final).

**FINAL TREE VERIFIED AFTER ALL WAVE26 REMEDIATION ROUNDS.**

- `uvx ruff check src tests scripts`: **PASS**.
- Focused suites: **83/83 native tests** (38.670s), **26/26 Wave 26 ledger tests** (83.228s), and **153/153 existing full ledger tests** (289.314s).
- `python3 -B scripts/verify_hub.py`: **1,386 tests OK**, `tests_ok:true` (test **1636.709s**; wall **1641.392s**); **13 modalities**, **20 receipts**, **2 vectors**, and **web bundle OK**.
- `PYTHONPATH=src python3 -B -m baseevidence.cli --version`: `baseevidence 0.9.8`; `baseevidence.__version__` is `0.9.8`.
- Demo replay verified independently: native artifact **59,541 bytes**, SHA-256 `b10067c0f0e8da21cae5b06b098d963fd3845a5bd06155448575fdfa79bc3bf4`; request **2,795 bytes**, SHA-256 `d0b6c51e917d56629211627c085eac5375fef0fdea2a7da20b0b303b995b710a`; composed stdout **277,957 bytes**, SHA-256 `d699aa60a477db8921be7c7b1d60ac70dfcde7d94a1a67cf137507a41913d84e`.
- Focused suites verify exclusive no-clobber, stdout/file equality, cross-seed/reorder replay, exact projection/caps, and clean exit-2 malformed-input no-partial-stdout behavior. All **23 pre-Wave26 artifact/request pins plus 9 pre-Wave26 composed pins** remain byte-exact; current inventory is **25 plus 10**.
- `git diff --check`: clean; changed-documentation local links: **0 missing**.
- Logs: `/tmp/kilo/wave26-docs-rc/` (`test_regenerative_repair_empirical.log`, `test_wave26_regenerative_repair_ledger.log`, `test_cross_model_safety_ledger.log`, `verify-hub.stdout`, `verify-hub.stderr`, `verify-hub.time`).

The proposed checkpoint remains **not created or pushed** until the publication
step; this wave branch is left uncommitted for independent final release-candidate
review. Proposed annotated tag:
`checkpoint/wave26-regenerative-repair-empirical-2026-12-21`; proposed external
manifest:
`/workspace/checkpoint-manifest-base-editing-hub-wave26-regenerative-repair-empirical-2026-12-21.json`.
No commit, tag, push, main update, or sibling-repository edit is performed. Full
native/ledger contract details are in
[`docs/REGENERATIVE_REPAIR_EMPIRICAL.md`](docs/REGENERATIVE_REPAIR_EMPIRICAL.md)
and
[`docs/CROSS_MODEL_SAFETY_LEDGER.md`](docs/CROSS_MODEL_SAFETY_LEDGER.md).

---

## Wave 27 — combination-interaction empirical accounting and safety-ledger integration (2026-12-23, agent-run)

### Scope, version, and non-claims

`basehub assess-combination-interaction-evidence` accepts
`baseevidence-combination-interaction-empirical-input/1`, emits
`baseevidence-combination-interaction-empirical/1`, records analysis kind
`offline_deterministic_combination_interaction_independent_unit_evidence_accounting`,
and uses scope key `combination_interaction_empirical`. The guide is
[`docs/COMBINATION_INTERACTION_EMPIRICAL.md`](docs/COMBINATION_INTERACTION_EMPIRICAL.md);
the separate read-only ledger contract is
[`docs/CROSS_MODEL_SAFETY_LEDGER.md`](docs/CROSS_MODEL_SAFETY_LEDGER.md).
Package/version surfaces are `pyproject.toml` and
`src/baseevidence/__init__.py` at version **`0.9.9`** (historical releases
preserve `0.9.8` and earlier). The existing branch is
`wave/combination-interaction-empirical-2026-12-22`.

The five ordered noncompensating domains are:

1. D1 `combination_interaction_empirical.component_resolved_design_allocation_and_exposure_attribution`
2. D2 `combination_interaction_empirical.component_specific_pharmacology_and_overlap_exposure`
3. D3 `combination_interaction_empirical.genomic_instability_clonal_expansion_and_neoplasia`
4. D4 `combination_interaction_empirical.multi_system_adverse_outcomes_and_functional_harm`
5. D5 `combination_interaction_empirical.post_cessation_resolution_rechallenge_and_late_onset_surveillance`

Exactly two components remain distinct across component-member contexts and exact
A/B/AB/control regimen contexts. Animal, human observational, and human
interventional designs stay separate; independent units bind allocation and
terminal conservation; typed claim targets and contrast support govern what a
contrast can assert; initiation, first-coexposure, and follow-up clocks stay
aligned; persistent editor/vector/edit/downstream states remain distinct; and
unexpected or competing-terminal records remain retained measured inventory
without substituting for scheduled coverage. Missing/null stays unknown, not
zero; below-LOD/LOQ bounds are not zero; adverse outcomes remain research
accounting, not safety.

The maximum positive claim is exactly `eligible_for_scoped_human_review`:
research evidence completeness eligible for scoped human review only. No
biological, clinical, safety, efficacy, interaction, synergy/additivity/
antagonism, DDI, PK, readiness, or treatment-recommendation claim and no effect
estimation is produced; all such claim/readiness flags remain false.

The current in-tree examples are visibly **SYNTHETIC TEST-ONLY**, empty, failing, and
nonbiological. Complete measured-looking fixtures are invented tests only, not
datasets, biological results, or owner-performed experiments. Exa-assisted
source discovery reviewed **135 sources across three focused research passes**;
the contract grounds its claims in the primary FDA/EMA/ICH and peer-reviewed
methodology sources listed in the native guide, not search-result authority or
owner independent review.

### Ledger integration

The separate ledger request is
`examples/combination_interaction_empirical_ledger_demo.json`. It accepts 61
exact selectors (7 source-level) with whole-occurrence conjunction before
deduplicated union, exact source-digest namespacing for derived dose/exposure
interval IDs, one private native validation per source, strict symbolic
size/Unicode/Decimal parity, constructor-free exact and minus-one cap checks,
distinct complete aggregate caps, and exact projection counts. Mixed legacy plus
combination replay is byte-exact; a native-valid `rechallenge=None` input is
blocked at D5 with `rechallenge_not_declared` rather than crashing. All
readiness flags stay false and the complete report remains nonclinical.

```sh
basehub assess-combination-interaction-evidence \
  --dataset examples/combination_interaction_empirical_demo.json [--out <PATH>]

basehub compose-safety-evidence-ledger \
  --request examples/combination_interaction_empirical_ledger_demo.json [--out <PATH>]
```

### Exact pins

| Artifact or deterministic output | Bytes | SHA-256 |
| --- | ---: | --- |
| Input `examples/combination_interaction_empirical_demo.json` | 10,697 | `af2aeb57c78d624a1522663dff53fa39f6993f24825d541d693d79bb6db36b91` |
| Native artifact `examples/cross_model_safety_ledger/combination_interaction_empirical.json` | 41,063 | `12556494ef0eb42fb1c12c9ea1a6538913aa9ccba58c24a1f022dddd7d9c553f` |
| Ledger request `examples/combination_interaction_empirical_ledger_demo.json` | 2,503 | `1be424167c6d04b8392611ee229c772c1bb87b159d3309a420d6ea0004af7652` |
| Deterministic composed request stdout; no composed output file is committed | 202,334 | `804a8cb14541f27081dddf96384ebd677d64723bbbdba45e4b208d32c3b4d344` |

### Focused evidence, audits, and final verification

- Focused results: **41/41 native tests**, **21/21 Wave 27 ledger tests**, and
  **153/153 existing `tests.test_cross_model_safety_ledger` tests**; focused
  Ruff is clean.
- Independent native semantic/security/documentation audits are **GO**; the
  independent ledger semantic/resource audit is **GO**.
- Legacy preservation: all **25 pre-Wave27 artifact/request pins plus 10
  pre-Wave27 composed pins** remain unchanged. New inventory is **27
  artifact/request pins plus 11 composed pins**.
- **Final verification — GO** (evidence under `/tmp/kilo/wave27-final-verification/`):
  full discovery **1,448 tests OK** in **1393.389s** (`02-unittest-full.log`);
  `scripts/verify_hub.py` **1,448 tests OK** in **1397.779s** with **13
  modalities**, **20 receipts**, **2 vectors**, `tests_ok=true`, and
  `web_bundle_status=ok` (`03-verify-hub-full.log`); stable-copy Ruff reports
  `All checks passed`. Independent replay **PASS run_count=8** with different
  `PYTHONHASHSEED` and recursive reorder byte-identical and stdout matching
  `--out`; CLI edge probe **PASS 10/10 checks across 12 records** (existing,
  race, dangling, and malformed refusal exit 2 + empty stdout, no clobber,
  nested stdout==file). Resource probes passed: composed exact **202,334**
  accepted and **202,333** rejected before coverage expansion; strict adapter
  exact **15,310,341** accepted and **15,310,340** rejected before constructors;
  `rechallenge=None` deterministically blocked across seeds 0/1/42. All
  **25/25 artifact/request** and **10/10 composed** legacy pins are unchanged
  with no legacy new-vocabulary leakage. Package `0.9.9` sdist/wheel built and
  inspected; install/import/help/native/composed smoke passed Python 3.12.3 and
  3.15.2 with native **41,063** bytes SHA-256 `12556494...` and composed
  **202,334** bytes SHA-256 `804a8cb1...`, stdout==file. The setuptools
  `project.license` deprecation is a nonfatal historical packaging warning.
  Scoped checks: `git diff --check` clean, **187** local links and **0** missing,
  secret hits reviewed as descriptive false positives, **16** intended changed
  paths, `main`/`origin/main` unchanged at
  `4e74ef6ac5e09f4a900bd1d0cf8004ae190bebf8`. Final documentation wording/
  claim-surface audits and independent native/ledger semantic/resource/
  implementation audits are **GO**.
- **Checkpoint configuration for publication:**
  `checkpoint/wave27-combination-interaction-empirical-2026-12-23` on existing
  branch `wave/combination-interaction-empirical-2026-12-22`. Publication refs
  are recorded in the external checkpoint manifests. The `origin/main` baseline
  remains `4e74ef6ac5e09f4a900bd1d0cf8004ae190bebf8`.

---

## Wave 28 — genomic-instability/oncogenic empirical accounting and safety-ledger integration (2026-12-24, agent-run; review-remediation verification GO at code HEAD `2fc4300`)

### Scope, version, and non-claims

`basehub assess-genomic-instability-oncogenic-evidence --dataset JSON [--out PATH]`
accepts `baseevidence-genomic-instability-oncogenic-empirical-input/1`, emits
`baseevidence-genomic-instability-oncogenic-empirical/1`, records analysis kind
`offline_deterministic_genomic_instability_somatic_mutation_oncogenic_independent_unit_evidence_accounting`,
and uses scope key `genomic_instability_oncogenic_empirical`. The guide is
[`docs/GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL.md`](docs/GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL.md);
the separate read-only ledger contract is
[`docs/CROSS_MODEL_SAFETY_LEDGER.md`](docs/CROSS_MODEL_SAFETY_LEDGER.md).
Package/version surfaces are `pyproject.toml` and
`src/baseevidence/__init__.py` at version **`0.10.0`** (historical releases
preserve `0.9.9` and earlier). The existing branch is
`wave/genomic-instability-oncogenic-empirical-2026-12-23`.

The six ordered noncompensating domains are:

1. D1 `genomic_instability_oncogenic_empirical.exposure_persistence_baseline_and_independent_unit_denominator`
2. D2 `genomic_instability_oncogenic_empirical.chromosomal_structural_instability`
3. D3 `genomic_instability_oncogenic_empirical.somatic_sequence_mutation_and_off_target_editing`
4. D4 `genomic_instability_oncogenic_empirical.clonal_selection_and_expansion`
5. D5 `genomic_instability_oncogenic_empirical.pathology_confirmed_neoplasia_and_tissue_incidence`
6. D6 `genomic_instability_oncogenic_empirical.post_cessation_latency_and_late_surveillance_denominator`

Exactly one versioned index exposure is tracked, including multiplex and
ex-vivo modified-cell recipient boundaries; human observational/interventional
and animal branches stay separate; baseline versus incident, lesion class/origin,
assay callability/scope/LOD/reference/genome build, VAF versus CCF, clone
identity, versioned pathology taxonomy/review, organ/organism incidence,
multi-organ mixed outcomes, persistence/cessation, and late risk-set denominators
fail closed. Independent units and assignment clusters are conserved; two
independent units/components are a completeness floor, not power. Missing,
unknown, bounded, synthetic, derived, model, proxy, QC-only, and inferred states
remain distinct and visible. All six core domains are required and an all-N/A,
empty, or inventory-only input cannot pass. There is no universal 15-year,
nine-organ, sham, necropsy, masked-review, hazard-model, or WGS requirement.

The maximum positive claim is exactly `eligible_for_scoped_human_review`:
research evidence completeness eligible for scoped human review only. A blocked
report records `maximum_positive_claim: "none"`. No mutation rate, effect
estimate, risk score, causal attribution, oncogenic-safety conclusion,
biological/clinical efficacy, safety, readiness, or treatment claim is made even
when all six gates pass. Positive measured mutation, clone, or neoplasia
outcomes are complete measured evidence, not risk or safety conclusions. The
current in-tree demo and ledger request are visibly **SYNTHETIC TEST-ONLY**,
empty/failing controls; complete measured-looking animal, observational-human,
and interventional-human fixtures exist only as invented TEST-ONLY tests, not
datasets, biological results, or clinical validation. All provenance declarations
are inventoried, not authenticated.

Three delegated Exa research passes reviewed **477 returned search results**
with direct primary-source follow-up. The selective primary-source table in the
native guide (FDA 2024 genome-editing and 2020 LTFU guidance, draft April 2026
FDA NGS guidance, EMA/CAT/22473/2025, ICH S12, ICH S2(R1), OECD TG451, NTP
anatomic pathology, ARRIVE 2.0, Komor 2016, Kosicki 2018, Cancellieri 2022,
Tarabichi 2021, Spencer Chapman 2023, Sills 2019, Mann 2012, Austin 2016, and
Hernán 2016) motivates gates only; it does not establish a universal assay or
follow-up design, software validation, or biological validation.

### Ledger integration

The separate ledger request is
`examples/genomic_instability_oncogenic_empirical_ledger_demo.json`. It uses 100
exact selectors (16 source-level) with whole-occurrence conjunction including
locus/region selectors and the derived arm-level
`late_unit_risk_bucket_status_ids` selector distinct from observation
`late_unit_risk_status_ids`, exact source-digest namespacing, one private native
validation per source with no public assessor invocation, state and
missing/QC-only/context-only backfill visibility, no cross-unit/arm/stratum/
tissue/assay/time/clone/lesion/pathology/terminal/source stitching, source and
aggregate preflight with symbolic sizing, exact output projection, no-clobber
publication, and replay. Mixed legacy plus Wave 28 replay is byte-exact and
genomic-free composition carries no genomic adapter vocabulary.

```sh
basehub assess-genomic-instability-oncogenic-evidence \
  --dataset examples/genomic_instability_oncogenic_empirical_demo.json [--out <PATH>]

basehub compose-safety-evidence-ledger \
  --request examples/genomic_instability_oncogenic_empirical_ledger_demo.json [--out <PATH>]
```

### Exact pins

| Artifact or deterministic output | Bytes | SHA-256 |
| --- | ---: | --- |
| Input `examples/genomic_instability_oncogenic_empirical_demo.json` | 11,250 | `a3b20feebec186a22406e2e2e391611b75386230243a5bce25859455ccaecac0` |
| Native artifact `examples/cross_model_safety_ledger/genomic_instability_oncogenic_empirical.json` | 43,279 | `b680d4366f73bb87e761e518639be8a211049ad67419efeb310c595e6708c5d1` |
| Ledger request `examples/genomic_instability_oncogenic_empirical_ledger_demo.json` | 2,722 | `c2eaabc53ab660038f46d0d1f3737fec38a3a805034b988a07cdcc012f3e04b0` |
| Deterministic composed request stdout; no composed output file is committed | 322,224 | `8bfdc34f183beaab821a6d24613b2f1d51c22b2603c4249d2157ae00092d4109` |

Current pin inventory is **29 artifact/request pins** (25 pre-Wave27 + 2 Wave27
+ 2 Wave28) and **12 composed pins** (10 pre-Wave27 + 1 Wave27 + 1 Wave28). All
**27 pre-Wave28 artifact/request pins** and **11 pre-Wave28 composed pins**
remain byte-exact.

### Review-remediation final verification — GO; checkpoint designation

Current verified code HEAD is
`2fc43001891c563dddb6e58b863e4d6be678947c`. Remediation closure commits include
`bf3df2332ecb70cc82288bde757e2c46e61fa852`,
`09a4e627da194431d00b704ac5dc18c62b6f0ac2`,
`b4f0e6f37e278195f0d8088dd438a5a04707fde4`, and
`2fc43001891c563dddb6e58b863e4d6be678947c`. All six reviewer perspectives
completed targeted re-review; correctness, security, reliability, architecture,
quality, and simplicity have no remaining material findings at current code
HEAD. Remediation substance: an iterative 128-level raw JSON scanner with
first-token provisional node/string budgets and named states; bounded
errors/diagnostics and streaming diagnostic collectors; indexed D1/D6
consistency checks; cached native_report/document/source/scope/full-pin binding;
complete identifier-cache shape validation and streaming expected/actual digests
only at materialization; centralized resource/selector registries; and shared
native publication retained only for regenerative/combination/genomic. The 100
exact selectors and 16 source-level selectors remain unchanged; empty canonical
selector round trips remain supported and nonempty unsupported values reject.

Final code evidence is under `/tmp/kilo/wave28-review-remediation/final-2fc43001/`:

- `full/11-summary.json` and logs record full
  `PYTHONPATH=src python3 -B -m unittest discover -s tests -v` at **1,583 tests
  OK** (1,425.701s) and `PYTHONPATH=src python3 -B scripts/verify_hub.py` at
  **1,583 tests OK** (1,426.620s), with **20 receipts**, **13 modalities**, **2
  vectors**, and `web_bundle_status=ok`. Static AST counts **1,573 test methods
  across 65 files**; loader/execution is 1,583 because the 5-method publication
  mixin is inherited by three concrete classes (+10). Ruff `0.17.2` (CI-pinned)
  and `0.17.8` are clean on `src tests`; `git diff --check` and the worktree are
  clean.
- `release/verification-summary.json` and source/replay/package/runtime summaries
  record seeds 0/1 native and composed `stdout == file` and cross-seed exact;
  no-clobber exit 2 preserves sentinel/temp state, and nonregular or
  missing-parent-blocked destinations fail closed. All **29 artifact/request
  pins** and **12 composed pins** pass. The final focused gate is **325 tests**:
  native **84/84**, Wave 28 ledger **35/35**, shared ledger **159/159**, Wave 27
  ledger **21/21**, and Wave 26 ledger **26/26**.
- Canonical pins are unchanged: native input 11,250 bytes
  `a3b20feebec186a22406e2e2e391611b75386230243a5bce25859455ccaecac0`; native
  report 43,279 bytes
  `b680d4366f73bb87e761e518639be8a211049ad67419efeb310c595e6708c5d1`; request
  2,722 bytes
  `c2eaabc53ab660038f46d0d1f3737fec38a3a805034b988a07cdcc012f3e04b0`; composed
  322,224 bytes
  `8bfdc34f183beaab821a6d24613b2f1d51c22b2603c4249d2157ae00092d4109`.
- Offline wheel (**1,028,667 bytes**, SHA-256
  `84e5dcd623c05bb6dc592f2abe01f40937044442024954fedd2fb942fd390cd5`) and
  sdist (**1,653,482 bytes**, SHA-256
  `a01a72596b0abc07e27989f4945f1360eb1425560f79a415ca6bab3c314742a0`) at
  version `0.10.0` passed isolated runtime on wheel Python **3.12.3** and
  **3.15.2** and sdist Python **3.12.3**, with all imports installed-only and
  native/composed pins exact. These package hashes were built from code commit
  `2fc43001891c563dddb6e58b863e4d6be678947c` and do not cover the later
  documentation commit.
- Secrets scans found no credentials: 32 high-entropy assignments were manually
  classified as public scientific/descriptive constants; provider-pattern and
  large-file scans were clean, with deliberate dummy fixtures documented.
- Maximum claim remains exactly `eligible_for_scoped_human_review` (research
  completeness only): no wet-lab validation, mutation-rate/effect/risk scoring,
  causal attribution, oncogenic/biological/clinical safety/efficacy/readiness,
  or human-translation claim. The demo/request remain visibly SYNTHETIC
  TEST-ONLY empty/failing controls.

**Checkpoint designation for the documentation commit:**
`checkpoint/wave28-review-remediation-2026-12-24` on existing branch
`wave/genomic-instability-oncogenic-empirical-2026-12-23`. This is the planned
checkpoint designation/release record for publication, not evidence the tag has
already been pushed. The original Wave 28 checkpoint manifest remains
historical; a distinct remediation manifest will be written at publication.
The `origin/main` baseline remains
`4e74ef6ac5e09f4a900bd1d0cf8004ae190bebf8`.

---

## Wave 29 — delivery-cell coverage empirical accounting and safety-ledger integration (2026-12-26, agent-run; verified code HEAD `48d8994`)

### Scope, version, and non-claims

`basehub assess-delivery-coverage-evidence --dataset JSON [--out PATH]` accepts
`baseevidence-delivery-coverage-empirical-input/1`, emits
`baseevidence-delivery-coverage-empirical/1`, records analysis kind
`offline_deterministic_delivery_cell_coverage_independent_unit_evidence_accounting`,
and uses scope key `delivery_cell_coverage_empirical`. The guide is
[`docs/DELIVERY_CELL_COVERAGE_EMPIRICAL.md`](docs/DELIVERY_CELL_COVERAGE_EMPIRICAL.md);
the separate read-only ledger contract is
[`docs/CROSS_MODEL_SAFETY_LEDGER.md`](docs/CROSS_MODEL_SAFETY_LEDGER.md).
Package/version surfaces are `pyproject.toml` and `src/baseevidence/__init__.py`
at version **`0.11.0`** (historical releases preserve `0.10.0` and earlier).
The current branch is `wave/delivery-cell-coverage-empirical-2026-12-25` at
verified code HEAD `48d8994e38073f6bc5d954c55a47a2c5909dec47` before this
documentation-only commit.

The six ordered noncompensating domains are:

1. D1 `delivery_cell_coverage_empirical.target_population_sampling_frame_and_scope_binding`
2. D2 `delivery_cell_coverage_empirical.direct_target_cell_reach_primary_time`
3. D3 `delivery_cell_coverage_empirical.cell_resolved_intended_edit`
4. D4 `delivery_cell_coverage_empirical.intended_only_target_partition`
5. D5 `delivery_cell_coverage_empirical.spatial_regional_uniformity_mosaicism`
6. D6 `delivery_cell_coverage_empirical.longitudinal_coverage_redosing_durability`

Animal in-vivo, human observational/interventional, and ex-vivo modified-cell
product branches stay separate, with no plant/crop scope or cross-species
transfer added in this wave. Ex-vivo D1–D4 require ex-vivo product evidence
whereas D5–D6 require post-administration in-vivo recipient evidence; product
and recipient chains cannot substitute for one another. One index exposure,
its components/route/schedule, target population/cell/tissue/compartment/
region/construct/body-site identity, stratum/cohort/arm, and exact time origin
are conserved. Multiplex fails closed pending per-locus same-cell joint
observations and D2–D4 conservation.

D1 binds target population/sampling/scope and preserves baseline ITT-style
enrolled/allocated/analyzed/excluded/unknown conservation. Independent n is the
organism, participant, or declared construct/donor; cells, nuclei, fields,
sections, ROIs, libraries, visits, assays, and technical repeats never inflate
n; cage/litter/housing/site/run/batch/manufacturing-lot/household/cohort/
husbandry clustering uses connected components; two independent units and two
independent components per required arm/stratum/requirement are a completeness
floor, never power. D2 accounts direct target-cell reach against baseline
target denominators with exact comparator-arm binding and explicit LOD/LOQ
bounds. D3 requires diploid direct cell/nucleus genotype or validated-
equivalent intended-edit counts; bulk NGS read fractions and bulk VAF proxies
cannot satisfy direct gates; `edited = monoallelic + biallelic` between reached
and target denominators. D4 requires an exclusive phased target partition
(`edited + unedited + bystander + indel + ambiguous = target`,
`edited + bystander + indel <= reached`, `unedited >= target - reached`), clean
allele-state subsets, no best-of-N repair, all counts visible, and D3 cross-
binding. D5 retains every declared region/compartment/niche/construct with
exact fractions, declared minimum, quantiles, heterogeneity, unresolved-region
blocking, and no mean rescue. D6 requires exact longitudinal clocks for
follow-up/withdrawal/turnover/redose/substrate-transition, constant baseline
coverage denominators, no LOCF/time pooling, common-completer attrition
accounting, and direct cell-coverage durability distinct from editor, vector,
or allele persistence.

Missing, unknown, not_assessed, unevaluable, conflicting, not_applicable,
below-LOD, below-LOQ, synthetic, derived, model, proxy, QC-only, and inferred
states remain distinct and visible. Below-LOD/LOQ bounds are never observed
zero; observed zero and negative findings never establish zero risk, delivery,
mosaicism, durability, or safety. All six core domains are required; an
all-N/A, empty, or inventory-only input cannot pass. No universal edit
threshold, assay, region count, cell count, or follow-up duration is imposed.

The maximum positive claim is exactly `eligible_for_scoped_human_review`:
research evidence completeness eligible for scoped human review only. A blocked
report records `maximum_positive_claim: "none"`. No efficacy, safety,
biological-validation, clinical-readiness, anti-aging, cosmetic-benefit,
human-translation, or commercialization claim is made even when all six gates
pass; every claim/readiness flag remains false. The current in-tree demo and
ledger request are visibly **SYNTHETIC TEST-ONLY**, empty/failing controls;
complete measured-looking animal/human/ex-vivo fixtures exist only as invented
TEST-ONLY tests, not datasets, biological results, or clinical validation. All
provenance declarations are inventoried, not authenticated.

### Ledger integration

The separate ledger request is
`examples/delivery_cell_coverage_empirical_ledger_demo.json`. The Wave 29
adapter uses **103 exact selectors (28 source-level)** with whole-occurrence
conjunction before deduplicated union, exact source/scope/pin binding, exact
source-digest namespacing for derived context IDs, once-per-source private
native validation with no public assessor/encoder invocation, raw-source-byte
parsing and pin binding on cached plans, state/backfill visibility (including
QC-only, unobserved-unit, and not-assessed backfill), resource/raw-counter
recomputation, symbolic preflight with a 512,000-byte margin, exact output
projection, no-clobber publication, and deterministic replay. Coherent forged
report/pin snapshots, independent forged reports, pin drift, malformed cached
identifiers, and occurrence-plan drift fail closed. Exact raw pins accept
whitespace/key-order/pretty-printed/escaped-key variants when the semantic JSON
matches and raw bytes/hash match; raw bytes, not canonical reserialization,
determine digest namespacing. Mixed legacy plus Wave 29 replay is byte-exact
and delivery-free composition carries no delivery adapter vocabulary.

```sh
basehub assess-delivery-coverage-evidence \
  --dataset examples/delivery_cell_coverage_empirical_demo.json [--out <PATH>]

basehub compose-safety-evidence-ledger \
  --request examples/delivery_cell_coverage_empirical_ledger_demo.json [--out <PATH>]
```

### Exact pins

| Artifact or deterministic output | Bytes | SHA-256 |
| --- | ---: | --- |
| Synthetic empty/failing native input `examples/delivery_cell_coverage_empirical_demo.json` | 10,927 | `a1077a48dbcff6cdfe884e66245b4eadbf537945d37e0949f27b2b89d98bc442` |
| Native artifact `examples/cross_model_safety_ledger/delivery_cell_coverage_empirical.json` | 44,166 | `3b5765c2d119609a03caa3c2ca7e649d5077b9aabf872dc5e898e7f5be1666da` |
| Ledger request `examples/delivery_cell_coverage_empirical_ledger_demo.json` | 2,484 | `cee852c8ac82f093d11841589c9a8de88b375d68f4c7db2c737c80dbbfc08315` |
| Deterministic composed request stdout; no composed output file is committed | 368,454 | `213578128ea12a94bdc1165e3c38fdcbec3de60ef7a68e59aea075e0ba54d4ff` |

All **29 pre-Wave29 artifact/request pins** and **12 pre-Wave29 composed pins**
remain byte-exact; current inventory is **31 artifact/request pins** (29
pre-Wave29 + 2 Wave29) and **13 composed pins** (12 pre-Wave29 + 1 Wave29).

### Review-remediation closure and verification — GO

Independent native and ledger adversarial reviews are GO after iterative
remediation. Closure includes D4 direct-genotype and genotype-resolving-assay
enforcement; D3/D4 allele-state, method-resolution-basis, and denominator
binding; D2 bound/null contradictions including comparator-only records; D5
unresolved-region exact-minimum/quantile/uniform rejection; D6 baseline-target
denominator and clock ordering; target-cell identity orthogonality; multiplex
fail-closed; ex-vivo product/recipient chains; and raw-source-byte-bound cached
plans rejecting coherent report/pin forgery while recomputing resource/raw
counters.

Current verified behavior: focused native **45/45 tests** (including the 5
inherited publication-regression tests), Wave 29 ledger **21/21 tests**, and
shared ledger **159/159 tests** all pass; Ruff is clean; all **31 artifact/
request pins** and **13 composed pins** pass. Native input/artifact and ledger
request are SYNTHETIC TEST-ONLY empty/failing controls; complete fixtures are
invented TEST-ONLY tests. The source-rationale table in the native guide
motivates gates only and is not software, biological, efficacy, safety,
clinical, anti-aging, cosmetic, translation, or commercialization validation.

---

## Curated Literature Baseline (23 Studies, 54 Observations)

The committed catalog in [`data/studies.json`](data/studies.json) and [`data/outcomes.json`](data/outcomes.json) spans six evidence stages with 20 SHA-256 Europe PMC receipts:

- **Foundational editing & precision (human cells):** CBE (Komor et al., 2016), ABE (Gaudelli et al., 2017), RNA off-targets (Grünewald et al., 2019), Prime Editing (Anzalone et al., 2019), high-fidelity CBEs (Doman et al., 2020), `COL7A1` RDEB skin equivalents (Sheriff et al., 2022), `TYR` albinism iPSC correction (2025).
- **Preclinical animal models:** Hutchinson–Gilford progeria `LMNA` mice (Koblan et al., 2021), `KCNJ13` retinal LCA16 rescue (Kabra et al., 2023), narrowed-window `ABE8e-Y149V` & mouse HTI bypass (Sun et al., 2026), `PCSK9` liver LNP base editing in cynomolgus macaques (Musunuru et al., 2021; Rothgangl et al., 2021), inducible cancer BE screens (2026), and CAR-T `PIK3CD` reprogramming (2026).
- **Human clinical cases & trials:** `CPS1` infant bespoke in vivo liver base edit (Musunuru et al., 2025), `VERVE-102` phase 1 `PCSK9` LNP trial (n=35, NEJM 2026), `YOLT-101` phase 1 `PCSK9` LNP trial (n=6, Nat Med 2026), and `BEACON` phase 1–2 ex vivo CD34⁺ `HBG1/HBG2` sickle-cell trial (n=31, NEJM 2026).
- **Observational aging cohorts:** Clonal hematopoiesis (Jaiswal et al., 2014) and adult stem-cell somatic mutation accumulation (Blokzijl et al., 2016).
- **Crop plants:** Cereal CBE (Zong et al., 2017, with linked 2025 correction `PMID 40275090` in [`data/plant_addendum.json`](data/plant_addendum.json)), rice WGS off-target profiling (Jin et al., 2019), and rice seed-coat color CBE (Tra et al., 2021).
- **Additive modality supplement (13 Europe PMC–verified papers in [`data/modalities_supplement.json`](data/modalities_supplement.json), keeping the 23-study core catalog byte-pinned; 23 core + 13 supplement = 36 catalog rows, with 18 full-text review links resolving to 16 distinct review files):** CRISPRoff/CRISPRon reversible epigenetic silencing (Nuñez et al., *Cell* 2021, `PMID 33838111`), LEAPER endogenous ADAR RNA base editing (Qu et al., *Nat Biotechnol* 2019, `PMID 31308540`), eVLP transient base-editor RNP delivery (Banskota et al., *Cell* 2022, `PMID 35021064`, full-text reviewed), Cas9 DSB chromosomal loss in human embryos (Zuccaro et al., *Cell* 2020, `PMID 33125898`), SpG/SpRY relaxed-PAM Cas9 scaffolds (Walton et al., *Science* 2020, `PMID 32217751`), engineered epegRNAs for Prime Editing (Nelson et al., *Nat Biotechnol* 2022, `PMID 34608327`, full-text reviewed), `PE4/PE5/PEmax` mismatch-repair inhibition (Chen et al., *Cell* 2021, `PMID 34653350`, full-text reviewed), `OPTI-CGBE` `C→G` transversion editors with GOTI safety & embryo `Tyr` mosaicism (Yuan et al., *Nat Commun* 2021, `PMID 34385461`, full-text reviewed), paired-flap `twinPE` + Bxb1 gene-sized integration & 40-kb inversion (Anzalone et al., *Nat Biotechnol* 2022, `PMID 34887556`, full-text reviewed), and DSB-free multiplex `TRAC + B2M + PDCD1` human T-cell base editing (Webber et al., *Nat Commun* 2019, `PMID 31745080`, correction `PMID 31811147`, full-text reviewed), `eePASSIGE` / PACE-evolved `eeBxb1` large-payload integration (Pandey et al., *Nat Biomed Eng* 2024/2025, `PMID 38858586`, `PMC11754103`, full-text reviewed), evolved `ABE8e` / `TadA-8e` deaminase (Richter et al., *Nat Biotechnol* 2020, `PMID 32433547`, `PMC7357821`, author manuscript, correction `PMID 32433548`, full-text reviewed), and `AYBEv3` adenine transversion editing (Tong et al., *Nat Biotechnol* 2023, `PMID 36624150`, no PMCID, **abstract/metadata-only**).

---

## Phase 9 (`v0.7.0`) Scope and Limits

- **Bench oligo / synthetic-RNA / primer designer.** `basehub design-oligos` and Tab 1's bench panel emit `sgRNA` (BsaI / BbsI / BsmBI), `pegRNA`, `epegRNA`, `twinPE` (A/B pegRNA pairs plus optional PE3 nicks), full-length synthetic guide RNA, and genotyping amplicon primers. Every guide design carries a deterministic in-silico ligation record (`ligation`) for the transcribed insert, a vector/enzyme order route, and a canonical nine-column RFC-4180 CRLF CSV (`Name, Sequence_5to3, Scale, Purification, Role, Length_nt, Tm_C, GC_pct, Notes`) shared by the IDT and Twist exports. Outputs are **in-silico order text**, not wet-lab-validated guides.
- **AYBEv3 transversion modeling.** `spcas9_aybe_v3` (`NGG`) and `spg_aybe_v3` (`NGN`, an architecture extrapolation) classify forward `A>C` / `A>T` and reverse `T>G` / `T>A`. Window positions 5–6 are annotated `A>G`-dominant with `A>C` / `A>T` minor; positions 7–8 are `A>C`-primary with `A>T` secondary and residual `A>G`; position 9 is a weak tail annotation. Context tiers, byproduct products, and SpG PAM-class weakness are **deterministic modeling priors**, not measured efficiencies: `aybe-tong-2023` has no open full text, so window, purity and indel values come from the abstract plus Addgene `AYBEv3` `#193967` architecture, never as primary facts. Prime editing stays rank 1 for the `HBB` `A>T` target.
- **Duplex thermodynamics basis.** `thermo.py` implements the SantaLucia (1998) unified **DNA:DNA** nearest-neighbor model for twinPE 3′-flap overlap annealing and Sugimoto (1995) **RNA:DNA** parameters for pegRNA PBS binding to the nicked DNA flap, both with explicit salt conversion (`Na_eq_mM` is reported on every result). Using a DNA:DNA Tm for a PBS sequence **overestimates it by roughly 5 °C**, so the two values are reported as separate fields with separate guards: PBS warns outside 32–58 °C (preferred 35–42 °C), while normal 20–38 nt overlaps are warned below 50 °C or above 85 °C.
- **Vector profiles and provenance.** [`data/oligo_vector_profiles.json`](data/oligo_vector_profiles.json) carries per-vector accessions (`#132777`, `#174038`, pX459, lentiCRISPR v2), access dates, enzyme offsets, overhang pairs, scaffold split and phosphorylation rules; the designer refuses unknown profiles rather than inventing constants. Addgene `#132777` and `#174038` full sequences were re-fetched through the logged-in Addgene sequence download on 2026-12-10 and verified against the pinned SHA-256 digests and BsaI cut sites ([access and refresh runbook](docs/ADDGENE_ACCESS.md)); `pX459`, `lentiCRISPR v2` and `pCMV-PE2` remain page/protocol-only, and anonymous download is still login-gated. NEB BsaI/BbsI/BsmBI pages supply cut/overhang geometry. `AAVS1` has an internal `BsaI` site in one route, so that route reports a validation failure rather than silently ordering an incompatible insert — `CCR5` `twinPE` is the working paired-flap benchmark.
- **In-silico boundaries.** Nothing here is a wet-lab protocol, a genome-wide off-target assay, or clinical guidance. The `--genome-fasta` mode is a seed-index **candidate** scan (MIT/CFD sequence scores, both strands, no chromatin context) and is not Cas-OFFinder parity or CHANGE-seq validation. Guide orders, Tm values, product profiles, mosaicism/translocation simulations and delivery comparisons are modeling outputs; primary-literature denominators remain as reported by their sources.

See [`case-studies/README.md`](case-studies/README.md) for all sixteen full-text reviews, [`METHODS.md`](METHODS.md) for reproducibility and receipt verification rules, [`REPORT.md`](REPORT.md) for the original software release notes, and [`NEXT.md`](NEXT.md) for recorded open tranches and access boundaries.
