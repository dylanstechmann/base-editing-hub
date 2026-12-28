# Base Editing & CRISPR for Regenerative Medicine and Aging

**Sibling repositories:**
- [`regen-workbench`](https://github.com/dylanstechmann/regen-workbench) (ResearchDesk, virtual-cell perturbation adapters, dental regeneration track)
- [`geroscience-compound-atlas`](https://github.com/dylanstechmann/geroscience-compound-atlas) (aging hallmarks & compound evidence)
- [`bioprinting-workbench`](https://github.com/dylanstechmann/bioprinting-workbench) (3D vascularized grafts & [`docs/GENOME_RESTORE.md`](https://github.com/dylanstechmann/bioprinting-workbench/blob/main/docs/GENOME_RESTORE.md))

---

## 1. Where Base & CRISPR Editing Actually Works vs. Where It Hits Hard Limits

Across regenerative medicine and geroscience, four very different regimes get lumped together under "genetic anti-aging" — separating them clarifies where base editing is ready today versus where other tools are required:

### Regime A — High-Leverage Single-Locus In Vivo Edits (Active Clinical Frontier)
Targeting a single protective or causal gene in an accessible organ (especially the liver via LNP-mRNA):
- **Cataloged human clinical trials (2026):** `VERVE-102` (n=35, NEJM) and `YOLT-101` (n=6, Nat Med) use liver-tropic LNP adenine base editing of `PCSK9` to durably lower LDL cholesterol (`51%–88%` mean PCSK9 reduction in VERVE-102, sustained ≥1 year in follow-up cohorts).
- **Monogenic disease precedents:** `CPS1` infant bespoke liver edit (Musunuru et al., 2025), `LMNA` Hutchinson–Gilford progeria mice ([`../case-studies/PROGERIA_REVIEW.md`](../case-studies/PROGERIA_REVIEW.md)), and `HBG1/HBG2` ex vivo CD34⁺ sickle-cell editing (`BEACON`, n=31, NEJM 2026).
- **Geroscience relevance:** Protective loss-of-function or gain-of-function human variants (`PCSK9`, `APOC3`, `ANGPTL3`, `LPA`, `APOE` protective alleles) represent tractable single-locus healthspan targets wherever organ delivery is solved.

### Regime B — Ex Vivo Cell & Bioprinted Tissue Engineering (Strongest Fit for `bioprinting-workbench` & `regen-workbench`)
Editing cells **outside the body** before assembling skin, vascular grafts, RPE sheets, or dental/periodontal constructs:
- **Disease correction in constructs:** `COL7A1` fibroblast base editing → 3D skin equivalent with restored dermal–epidermal collagen VII ([`../case-studies/COL7A1_REVIEW.md`](../case-studies/COL7A1_REVIEW.md)); `KCNJ13` patient iPSC-RPE Kir7.1 channel rescue ([`../case-studies/KCNJ13_REVIEW.md`](../case-studies/KCNJ13_REVIEW.md)).
- **Multiplexed hypoimmunogenic ("universal donor") iPSCs:** Classic Cas9 nucleases cause chromosomal translocations when multiplexing 3–5 knockouts simultaneously (e.g., `B2M`, `CIITA`, `TRAC`, `PDCD1`). Because **base editors avoid double-strand breaks**, they enable clean multiplexed knockouts (via splice-site or premature-stop edits) for off-the-shelf allogeneic cell therapies and bioprinted tissues — as demonstrated in primary human T cells with undetectable ddPCR translocations ([`../case-studies/MULTIPLEX_TCELL_WEBBER_2019_REVIEW.md`](../case-studies/MULTIPLEX_TCELL_WEBBER_2019_REVIEW.md)) and CAR-T base-editing programs (`car-t-pik3cd-2026`, [`../case-studies/CART_PIK3CD_REVIEW.md`](../case-studies/CART_PIK3CD_REVIEW.md)). For multi-mutation exons or safe-harbor gene-sized knock-in without DSBs, see paired-flap `twinPE` + Bxb1 integration ([`../case-studies/TWINPE_ANZALONE_2022_REVIEW.md`](../case-studies/TWINPE_ANZALONE_2022_REVIEW.md)). The hub now bundles two Ensembl-verified paired-flap benchmarks for this track — `aavs1-ppp1r12c-intron1` (safe-harbor 38-bp `attB` landing pad; its internal BsaI site blocks one cloning route) and `ccr5-exon3-twinpe` (exact 32-bp Δ32 deletion) — plus `basehub analyze-twinpe --locus <id>` and `basehub design-oligos --locus <id> --guide-type twinPE` for order text. PACE-evolved `eeBxb1` payload scaling and its primary-cell denominators are reviewed in [`../case-studies/EEPASSIGE_PANDEY_2024_REVIEW.md`](../case-studies/EEPASSIGE_PANDEY_2024_REVIEW.md); the evolved `TadA-8e`/`ABE8e` deaminase behind many of these windows, with its RNA/R-loop costs and RNP mitigation, is in [`../case-studies/ABE8E_RICHTER_2020_REVIEW.md`](../case-studies/ABE8E_RICHTER_2020_REVIEW.md).
- **Dental & complex organ boundary:** As tracked in `regen-workbench`'s dental track, correcting a single gene or tuning a lineage factor does not by itself build enamel, dentin, pulp, periodontal ligament, and host vascular integration — base editing supplies engineered cell inputs, while bioprinting/morphogenesis/perfusion supply tissue architecture.

### Regime C — Programmable Epigenetic & Transcriptional Reprogramming (`CRISPRa` / `CRISPRi` / `CRISPRoff`)
Aging involves widespread epigenetic drift, transcriptional noise, and senescent/SASP phenotypes shared across cells even when their DNA mutations differ:
- **dCas9-based CRISPRa / CRISPRi** can transiently activate youthful transcriptional modules (e.g., partial reprogramming factors such as `OCT4`/`SOX2`/`KLF4` without permanent viral integration) or repress pro-inflammatory senescence/SASP drivers.
- Directly pairs with `regen-workbench`'s virtual-cell perturbation adapters (`CellGemma`, `Arc State`, `Tahoe-x1`, `C2S-Scale`) and `geroscience-compound-atlas` hallmark mappings (`genomic_instability`, `epigenetic_alterations`, `cellular_senescence`).
- Note that `base-editing-hub`'s `perturbation-request-pack` already exports bounded dry-run fixtures anchored to the 10 audited monogenic target symbols in `data/studies.json` (`PCSK9`, `HBG1`, `HBG2`, `COL7A1`, `KCNJ13`, `LMNA`, `HPD`, `PIK3CD`, `TRBC1`, `TRBC2`).
- **Abstract persistence sensitivity only:** `basehub simulate-epigenetic-dynamics --scenario examples/epigenetic_dynamics_demo.json` compares independent normalized chromatin, lineage, heterochromatin, repeat, and surrogate scalars under hypothetical drift, exposures, intervention pulses, maintenance, and withdrawal. It uses exact relaxation and AUC, and reports raw state-shift retention separately from baseline-adjusted AUC deltas. It is not a methylation clock, cell-state simulator, rejuvenation predictor, cancer model, or clinical tool; surrogate axes are not functional benefit. It supplies none of the regen desk's chromatin/heterochromatin, somatic-lineage, donor/necropsy/teratoma/dysplasia/tumor, or post-withdrawal physiological-function denominators. See [`../docs/EPIGENETIC_DYNAMICS.md`](../docs/EPIGENETIC_DYNAMICS.md) and the stable [four-pillar evidence report](https://github.com/dylanstechmann/regen-workbench/blob/main/studies/epigenetic-chromatin-safety-denominators-2026-12-02/REPORT.md).
- **Donor-aware measured-series calibration boundary:** `basehub calibrate-epigenetic-dynamics --dataset examples/epigenetic_calibration_demo.json` separately fits per-series effective targets/rates for one declared constant segment, retains per-donor spread and residuals, and audits a mandatory independent evidence ledger. It does not pool timepoints as donors or emit population rates. Sparse/aliased records fail closed; exact synthetic recovery remains `synthetic_only`, not biological validation. Chromatin, lineage, complete oncogenic/necropsy, tissue-function, and two-or-more-post-withdrawal functional-durability gates fail closed when evidence is missing or synthetic. Even a measured research parameterization would not establish chromatin fidelity, functional rejuvenation, physiological durability, oncogenic/clinical safety, efficacy, or readiness. See [`../docs/EPIGENETIC_CALIBRATION.md`](../docs/EPIGENETIC_CALIBRATION.md).
- **Declared clonal/spatial empirical intake boundary:** `basehub assess-clonal-evidence --dataset examples/clonal_spatial_empirical_demo.json` audits independent-unit direct clone-cell counts, exact regional/unit partitions, sample-specific integer LODs, and row-derived oncogenic, tissue-function, and post-withdrawal cohort accounting. It never runs simulators or turns surveillance into measured sensitivity. Sample non-detection bounds are not population prevalence, confidence intervals, absence, or true spatial extent; timepoints never increase independent-unit n. The committed fixture is wholly synthetic and cannot pass measured gates. Even a TEST-ONLY declared measured-looking complete fixture is unverified research completeness only, with no biological validation, functional restoration, durable function, oncogenic/clinical safety, efficacy, or readiness. See [`../docs/CLONAL_SPATIAL_EMPIRICAL.md`](../docs/CLONAL_SPATIAL_EMPIRICAL.md).
- **Declared chromatin/multi-omic empirical intake boundary:** `basehub assess-chromatin-evidence --dataset examples/chromatin_multiomic_empirical_demo.json` audits seven separate native domains: chromatin state, off-target chromatin changes, transcription/translation, lineage specificity, oncogenic outcomes, tissue function, and post-withdrawal durability. Only independent biological units count; every required treated/comparator arm needs at least two. Direct per-observation and per-independent-unit provenance, assay-specific ATAC/snATAC and off-target QC, domain-scoped matched controls, disjoint or paired designs, per-arm-pair batch-confounding checks, valid within-unit multi-omic links, clonal-selection denominators, exact ITT allocation and complete non-excluded treated/comparator/hazard pathology, native physiology, every prespecified durability time, positive washout ordering, and actual final-horizon measurements fail closed when absent. Native assay values are never normalized or pooled, and synthetic/derived/model records cannot be laundered through a measured root or assay. Complete-looking declarations are review-eligible research accounting only, never chromatin fidelity, off-target or oncogenic safety, lineage specificity, restoration, durable rejuvenation, clinical readiness, or intervention authorization. See [`../docs/CHROMATIN_MULTIOMIC_EMPIRICAL.md`](../docs/CHROMATIN_MULTIOMIC_EMPIRICAL.md).
- **Declared organismal-function empirical intake boundary:** `basehub assess-organismal-function-evidence --dataset examples/organismal_function_empirical_demo.json` audits seven separate native domains: neuromuscular function, cardiopulmonary reserve, metabolic homeostasis, immune competence, neurocognitive function, adverse outcomes, and post-withdrawal durability. Direct functional endpoint roles reject proxies, molecular, resting, histologic, cell-count, cytokine, perfusion, patency, editing, and clock-shift substitutes. Only independent measured units count; functional and durability cohorts require exact matched `(sex, strain_id, model_class, age_cohort_class)` strata and at least two eligible final/post-withdrawal completers per treated and matched negative-comparator arm in every required stratum, with baseline-only terminal units excluded and global totals descriptive only. Adverse accounting requires exhaustive ITT conservation and mortality reconciliation, blinded eight-organ pathology and mortality/organ-toxicity/lesion outcomes, per-stratum denominators, and a separate required hazard/reference control. Comparator/control classes, intervention class/flags, induction/regimen timing, exact follow-up/washout boundaries, and native schedules are enforced. Missing, null/unknown, and measured absence remain distinct; synthetic/derived/model records cannot be laundered through measured roots or assays. The committed demo is wholly synthetic and fails measured gates; complete-looking declarations reach at most `eligible_for_scoped_human_review` and never establish efficacy, functional rejuvenation, safety, durable function, clinical readiness, or intervention authorization. See [`../docs/ORGANISMAL_FUNCTION_EMPIRICAL.md`](../docs/ORGANISMAL_FUNCTION_EMPIRICAL.md).
- **Declared organismal-exposure empirical boundary:** `basehub assess-organismal-exposure-evidence --dataset examples/organismal_exposure_empirical_demo.json` audits six separate native domains for administered dose, whole-organism exposure, target-site exposure, off-target biodistribution, persistence/clearance observations, and excretion/shedding/environmental release. It uses exact native dose/time arithmetic, matrix-bound QC, independent common completers, and model-specific matrices; source PK summaries are inventory only and no PK/AUC/half-life/clearance/risk estimate, provenance authentication, pooling, or biological evidence is created. The committed demo is **synthetic animal, failing/`not_assessed`**, not human, plant, or biological evidence. Even complete measured-looking declarations reach only `eligible_for_scoped_human_review`, never target delivery/cell coverage, editing or cosmetic efficacy, functional rejuvenation/durable function, clinical safety/efficacy/readiness, intervention authorization, agronomic field efficacy, ecological safety, or environmental-release authorization. The separate byte-pinned composition is `basehub compose-safety-evidence-ledger --request examples/cross_model_safety_ledger/request_organismal_exposure.json`; it validates native exposure reports once structurally via `SourcePlan` ingress without calling `_build_report` or public assessors/simulators/calibrators and does not infer safety or harm. See [`../docs/ORGANISMAL_EXPOSURE_EMPIRICAL.md`](../docs/ORGANISMAL_EXPOSURE_EMPIRICAL.md).
- **Declared immune-pathology empirical boundary:** `basehub assess-immune-pathology-evidence --dataset examples/immune_pathology_empirical_demo.json` audits six separate human/animal domains for acute reactogenicity, antigen-specific humoral and cellular/graft immunity, hematologic/lymphoid injury, immune-mediated organ pathology, and post-cessation resolution/rechallenge. It preserves independent-organism common completers, per-stratum controls, exact antigen/matrix/cell/organ/assay/QC bindings, full animal ITT/necropsy/adjudication, clinically obtained-human-tissue limits, and exact D6 mirrors with no scope pooling or provenance authentication. Functional immune competence remains in [`../docs/ORGANISMAL_FUNCTION_EMPIRICAL.md`](../docs/ORGANISMAL_FUNCTION_EMPIRICAL.md); clonal/oncogenic evidence remains in [`../docs/CLONAL_SPATIAL_EMPIRICAL.md`](../docs/CLONAL_SPATIAL_EMPIRICAL.md); exposure/persistence remains in [`../docs/ORGANISMAL_EXPOSURE_EMPIRICAL.md`](../docs/ORGANISMAL_EXPOSURE_EMPIRICAL.md). The demo is **SYNTHETIC TEST-ONLY animal, empty/failing/`not_assessed`, and not biological evidence**. Even complete measured-looking declarations reach only `eligible_for_scoped_human_review`, never immune safety, immunological inertness, tolerability, allograft acceptance, functional rejuvenation, clinical safety/efficacy/readiness, or intervention authorization. The separate `basehub compose-safety-evidence-ledger --request examples/cross_model_safety_ledger/request_immune_pathology.json` composition validates each native source once structurally via `SourcePlan` ingress and uses whole-occurrence selector conjunctions without invoking `_build_report`, a public assessor/simulator/calibrator, or creating biological/clinical claims. See [`../docs/IMMUNE_PATHOLOGY_EMPIRICAL.md`](../docs/IMMUNE_PATHOLOGY_EMPIRICAL.md).
- **Declared reproductive/developmental empirical boundary:** `basehub assess-reproductive-developmental-evidence --dataset examples/reproductive_developmental_empirical_demo.json` audits eight separate human/animal domains for parental fertility, germline lineage, mating/in-utero pregnancy, ex-utero support, developmental attrition, birth/litter outcomes, offspring development, and multigenerational reproduction. Typed lifecycle registries, F0/F1+ origins, direct QC, stage-transition conservation, independent connected components, exact schedules/common completers, and destructive/unknown outcomes fail closed; two independent clusters are a completeness floor, not power. The demo is **SYNTHETIC TEST-ONLY animal, empty/failing/`not_assessed`, and not biological evidence**. Somatic aging, organismal function, exposure, immune, chromatin, clonal, pigmentation, cosmetic, and bioprinting modules do **not** establish reproductive, pregnancy, birth, descendant, or heritable outcomes. Exposure/hormones/gametes are not fertility; genotype/PGT/editing/transmission is not development or heritable safety; artificial-womb support survival is not birth, offspring health, complete ectogenesis, equivalent gestation, human pregnancy readiness, or clinical use. Maximum status is exactly `eligible_for_scoped_human_review`, with every biological/clinical/readiness flag false. The separate `basehub compose-safety-evidence-ledger --request examples/cross_model_safety_ledger/request_reproductive_developmental.json` composition validates each native source once structurally via `SourcePlan` ingress and uses whole-occurrence typed selectors without calling `_build_report`, cross-record stitching, or biological/clinical claims. See [`../docs/REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL.md`](../docs/REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL.md).
- **Declared pigmentation empirical intake boundary:** `basehub assess-pigmentation-evidence --dataset examples/pigmentation_empirical_demo.json` audits seven separate native domains: visible color phenotype, melanocyte/melanin state, clonal/spatial distribution, genomic/chromatin safety, target-tissue function, oncogenic outcomes, and post-withdrawal durability. Canonical D1 tissue specimen/compartment rules, D2 [0,1] fraction bounds, D3 LOD-only clone bounds with direct measured clone provenance, D4 distinct-cell batch balance/conflicting same-cell batch duplicates and all off-target callable/LOD bounds, D5 selected tissue subgates and named iris components, D6 human/animal ITT, surveillance, per-stratum non-dosed negative controls, direct-pathology-only hazard confirmation with dosed `hazard_control` versus declared `positive_reference`, and blinding, and D7 exact per-endpoint two-time post-withdrawal repetition with common completers and washout completion strictly after both primary horizon and withdrawal start all fail closed when absent. Cross-domain cohorts require matching treated arms and D1-D5/D7 core comparators, with only declared D6 hazard extras; proxy/unselected/QC-only/non-selected IDs are inventoried but do not satisfy measured coverage. Exact Decimal mixed arithmetic and interpreter-independent 4000-digit parsing support observed-change/schedule and loader boundaries. Only measured independent units count; tissue/species scopes never transfer, visible color is not melanin content, and proxy/simulator output cannot satisfy empirical gates. Valid measured nonresponse/rebound/loss and informative hazard lesions remain visible research accounting and do not block completeness or imply safety/efficacy; contradictory outcomes and missing definitions still block. Complete-looking declarations reach at most `eligible_for_scoped_human_review`; readiness is always false. See [`../docs/PIGMENTATION_EMPIRICAL.md`](../docs/PIGMENTATION_EMPIRICAL.md).
- **Read-only cross-model evidence boundary:** `basehub compose-safety-evidence-ledger --request examples/cross_model_safety_ledger/request.json` pins already-produced clonal, spatial, epigenetic, calibration, pigmentation, and clonal/spatial empirical reports by exact bytes/SHA-256 and juxtaposes their native scopes, identifiers, gates, conflicts, and gaps. It never runs simulator models or calibration and never invokes public empirical assessment entrypoints or `_build_report`; `SourcePlan` / `verify_emitted_report_v1` structural ingress validates pinned source JSON cleanly (`composer.py` retains `empirical_assessments_recomputed_for_native_validation: true` as a frozen compatibility field for `/1` and `/2` pin parity without live `_build_report` re-execution). It never couples states, transfers fitted parameters, pools VAF/cell fractions/denominators, or computes a safety score. Matching scope labels remain unverified; model trajectories cannot satisfy empirical gates; duplicate or contradictory evidence blocks rather than averaging. Research completeness can at most become eligible for scoped human review. Biological/clinical claims, oncogenic safety, human efficacy, and clinical readiness remain false even when measured-looking empirical or oncogenic evidence is complete. A separate `request_chromatin_multiomic.json` pins the synthetic chromatin report without changing the original request; its adapter validates all seven domains and exact feature/cell-type/perturbation identities without pooling metrics or coupling states. A further separate `request_organismal_function.json` pins the synthetic organismal-function report; its adapter validates all seven domains, exact endpoint/outcome/organ/unit/assay IDs, matched strata, full ITT/multi-organ pathology, and row-by-row optional-outcome coverage without pooling or coupling states. A further separate `request_pigmentation_empirical.json` pins the synthetic pigmentation empirical report; its adapter validates all seven domains, D1-D7 rules, exact endpoint/unit/assay/region IDs, compact snapshots, cross-domain/clone-provenance/coverage-eligibility retention, exact 200,000 required-combination and 500,000 observation-lookup budgets charged before every bucket match (`used == match_calls == sum(by_domain)`), and nonclaims without pooling, state coupling, safety/efficacy/readiness claims, or intervention authorization. See [`../docs/CROSS_MODEL_SAFETY_LEDGER.md`](../docs/CROSS_MODEL_SAFETY_LEDGER.md).

### Regime D — Why "Whole-Genome DNA Backup & Write-Back" Fails With In Vivo Base Editing
Connects directly to `bioprinting-workbench`'s [`GENOME_RESTORE.md`](https://github.com/dylanstechmann/bioprinting-workbench/blob/main/docs/GENOME_RESTORE.md) and [`../reference/correction-scope.md`](../reference/correction-scope.md):
- Adult human stem cells accumulate ~40 unique somatic mutations per year (Blokzijl et al., 2016) and undergo clonal expansion (`DNMT3A`/`TET2`/`ASXL1` clonal hematopoiesis; Jaiswal et al., 2014).
- Because nearly every aged cell has a **different** set of mutations, locus-by-locus DNA base editors cannot rewrite thousands of distinct mutations across trillions of mosaic cells in vivo.
- **Practical engineering implication:** Rather than whole-genome in vivo write-back, realistic genetic anti-aging architectures combine:
  1. **Banked young autologous stem cells / iPSCs** (with WGS screening and ex vivo base/prime editing if needed) for periodic **cell/tissue replacement**,
  2. **Targeted in vivo base/prime edits** on high-leverage protective loci, and
  3. **Transient epigenetic/small-molecule rejuvenation** (`geroscience-compound-atlas`, `regen-workbench`).

---

## 2. Key Open Bottlenecks Across Regeneration & Aging

1. **Extrahepatic in vivo delivery:** LNPs excel in liver hepatocytes (`PCSK9`, `APOC3`), whereas adult brain, heart, muscle, kidney, bone marrow, and skin stem-cell niches face steep size/diffusion limits ([`../case-studies/EVLP_BANSKOTA_2022_REVIEW.md`](../case-studies/EVLP_BANSKOTA_2022_REVIEW.md): 53–55% in GFP⁺ CNS nuclei vs 4.4–6.1% bulk cortex/mid-brain).
2. **Clonal & long-term safety:** Multi-year follow-up on Cas-independent DNA SNVs, bystander products, rare nick-induced structural variants, and vector integration ([`../case-studies/PROGERIA_REVIEW.md`](../case-studies/PROGERIA_REVIEW.md), [`../case-studies/MACAQUE_REVIEW.md`](../case-studies/MACAQUE_REVIEW.md), `VERVE-102`, `BEACON`). The CLI-only `simulate-clonal-dynamics` command adds deterministic fixed-population sensitivity arithmetic for pre-existing, intended-clean, bystander, and off-target clones, with separate locus VAF, selection/exposure, clone-cell thresholds, and identity-checked baseline deltas. Log-fractions and log role totals preserve positive state through linear-float underflow; sampled threshold times are grid-dependent, not exact crossing estimates. It is not calibrated biology and makes no malignant-conversion or clinical cancer claim; permanent DNA clone dynamics remain distinct from reversible epigenetic/transcriptional editing and cosmetic pigmentation models. See [`../docs/CLONAL_DYNAMICS.md`](../docs/CLONAL_DYNAMICS.md). The additive [`simulate-spatial-clonal-dynamics`](../docs/SPATIAL_CLONAL_DYNAMICS.md) command separately models normalized regional masses using global selection followed by conservative directed movement, with regional/global VAF, roles, surveillance partitions, and detection bounds. This first-order split is grid-dependent and supplies no geometry, absolute counts, true spatial extent, tissue function, malignant conversion, metastasis, or clinical-risk claim; coverage is not sensitivity and non-detection is not absence.
3. **Repeat-dose immunity & transversion/indel editing:** Humoral/cellular immune responses against LNP components or bacterial Cas/deaminase proteins limit systemic redosing, while non-transition edits require epegRNA + PEmax/MMR-evading prime editing ([`../case-studies/EPEG_NELSON_2022_REVIEW.md`](../case-studies/EPEG_NELSON_2022_REVIEW.md), [`../case-studies/PEMAX_CHEN_2021_REVIEW.md`](../case-studies/PEMAX_CHEN_2021_REVIEW.md)) or motif-matched `OPTI-CGBE` ([`../case-studies/CGBE_YUAN_2021_REVIEW.md`](../case-studies/CGBE_YUAN_2021_REVIEW.md)).
4. **Pigmentation is not a safety or rejuvenation surrogate:** The CLI-only [`simulate-pigmentation-dynamics`](../docs/PIGMENTATION_DYNAMICS.md) command retains regional normalized signaling and separate old/new pool indices under synthetic UV and reversible interventions. Static edit fractions do not drive signaling, and pool persistence is not cosmetic washout, tissue function, oncogenic safety, or clinical readiness. Its independent fail-closed ledger retains full animal-cohort, wavelength-resolved UV, blinded site-specific pathology, and initial/final denominator requirements; model states never satisfy those empirical gates. The separate [`assess-pigmentation-evidence`](../docs/PIGMENTATION_EMPIRICAL.md) intake audits direct tissue/species-scoped D1-D7 evidence without using simulator pools or proxies; D7 post-withdrawal measurements, common completers, and washout strictly after both primary horizon and withdrawal start are not pool persistence, and valid nonresponse/rebound/loss or informative hazard lesions are visible accounting, not safety or rejuvenation. Proxy/unselected/QC-only/non-selected IDs are inventoried but do not satisfy measured coverage, and mixed arithmetic/integer parsing are exact and interpreter-independent.

### Verified GRCh38 Benchmark Loci & Quick Commands

```sh
basehub compare-panel --track bioprinting-workbench
basehub compare-panel --track geroscience-compound-atlas
basehub recommend-strategy --locus pcsk9-exon1-splice --tissue liver
basehub recommend-strategy --locus fgfr3-g380r-cgbe --tissue ex_vivo_cells
basehub analyze-prime --locus cftr-f508del-prime --epeg-motif tevopreQ1
basehub analyze-rna-adar --locus idua-w402x-adar --shield-bystanders
basehub simulate-multiplex --loci 3 --efficiency 0.75 --purity 0.9 --confidence 0.95
basehub simulate-clonal-dynamics --scenario examples/clonal_dynamics_demo.json
basehub simulate-spatial-clonal-dynamics --scenario examples/spatial_clonal_dynamics_demo.json
basehub simulate-epigenetic-dynamics --scenario examples/epigenetic_dynamics_demo.json
basehub calibrate-epigenetic-dynamics --dataset examples/epigenetic_calibration_demo.json
basehub simulate-pigmentation-dynamics --scenario examples/pigmentation_dynamics_demo.json
basehub assess-clonal-evidence --dataset examples/clonal_spatial_empirical_demo.json
basehub assess-chromatin-evidence --dataset examples/chromatin_multiomic_empirical_demo.json
basehub assess-organismal-function-evidence --dataset examples/organismal_function_empirical_demo.json
basehub assess-organismal-exposure-evidence --dataset examples/organismal_exposure_empirical_demo.json
basehub assess-immune-pathology-evidence --dataset examples/immune_pathology_empirical_demo.json
basehub assess-reproductive-developmental-evidence --dataset examples/reproductive_developmental_empirical_demo.json
basehub assess-pigmentation-evidence --dataset examples/pigmentation_empirical_demo.json
basehub assess-plant-regeneration-generational-evidence --dataset examples/plant_regeneration_generational_empirical_demo.json
basehub assess-longevity-aging-evidence --dataset examples/longevity_aging_empirical_demo.json
basehub assess-regenerative-repair-evidence --dataset examples/regenerative_repair_empirical_demo.json
basehub assess-combination-interaction-evidence --dataset examples/combination_interaction_empirical_demo.json
basehub assess-genomic-instability-oncogenic-evidence --dataset examples/genomic_instability_oncogenic_empirical_demo.json
basehub assess-delivery-coverage-evidence --dataset examples/delivery_cell_coverage_empirical_demo.json
basehub compose-safety-evidence-ledger --request examples/cross_model_safety_ledger/request.json
basehub compose-safety-evidence-ledger --request examples/cross_model_safety_ledger/request_chromatin_multiomic.json
basehub compose-safety-evidence-ledger --request examples/cross_model_safety_ledger/request_organismal_function.json
basehub compose-safety-evidence-ledger --request examples/cross_model_safety_ledger/request_pigmentation_empirical.json
basehub compose-safety-evidence-ledger --request examples/cross_model_safety_ledger/request_organismal_exposure.json
basehub compose-safety-evidence-ledger --request examples/cross_model_safety_ledger/request_immune_pathology.json
basehub compose-safety-evidence-ledger --request examples/cross_model_safety_ledger/request_reproductive_developmental.json
basehub compose-safety-evidence-ledger --request examples/cross_model_safety_ledger/request_plant_regeneration_generational.json
basehub compose-safety-evidence-ledger --request examples/cross_model_safety_ledger/request_longevity_aging.json
basehub compose-safety-evidence-ledger --request examples/regenerative_repair_empirical_ledger_demo.json
basehub compose-safety-evidence-ledger --request examples/combination_interaction_empirical_ledger_demo.json
basehub compose-safety-evidence-ledger --request examples/genomic_instability_oncogenic_empirical_ledger_demo.json
basehub compose-safety-evidence-ledger --request examples/delivery_cell_coverage_empirical_ledger_demo.json
basehub compose-safety-evidence-ledger --request examples/cross_model_safety_ledger/request_v2_multiwave_demo.json
basehub schema --list-contracts
```

- **Declared plant regeneration/generational empirical boundary (Wave 24):**
  `basehub assess-plant-regeneration-generational-evidence --dataset examples/plant_regeneration_generational_empirical_demo.json`
  separately accounts seven plant-native domains from regeneration and
  establishment through somaclonal instability, whole-plant phenotype/function,
  fertility, clonal cycles, and sexual/apomictic generational outcomes. Typed
  lifecycle/lineage, conserved native denominators, per-scope controls/QC,
  independent process components, destructive sampling, viable off-types,
  polyploid sector/homeolog/haplotype/dosage resolution, ongoing editor/vector
  persistence, and functional reproductive controls are mandatory. Two
  components is a completeness floor, not power; autonomous apomixis is not a
  sexual generation, and populated domains cannot be hidden by N/A. The demo is
  visibly **SYNTHETIC TEST-ONLY**, empty/failing/`not_assessed`, with maximum
  claim `none`. Composed research is `blocked_missing`; biological/clinical is
  `blocked_biological_or_clinical_nonclaim`.

  ```sh
  basehub assess-plant-regeneration-generational-evidence --dataset examples/plant_regeneration_generational_empirical_demo.json [--out <PATH>]
  basehub compose-safety-evidence-ledger --request examples/cross_model_safety_ledger/request_plant_regeneration_generational.json [--out <PATH>]
  ```

  This plant-native contract supplies **no human clinical, regenerative-medicine,
  lifespan, healthspan, or rejuvenation evidence** and no cross-species transfer.
  It establishes no biological validation, agronomic/field efficacy, ecological/
  heritable or food/feed safety, cultivar/commercial/environmental-release
  readiness, human clinical safety/efficacy/readiness, or authorization. Wave 21
  retains plant exposure/persistence/release; Wave 23 retains human/animal
  reproductive and developmental evidence. Field/multi-season performance and
  environmental/food/feed assessments remain separate. Maximum status even for
  complete measured-looking custom records is exactly
  `eligible_for_scoped_human_review`, with every readiness flag false. See
  [`../docs/PLANT_REGENERATION_GENERATIONAL_EMPIRICAL.md`](../docs/PLANT_REGENERATION_GENERATIONAL_EMPIRICAL.md)
  for exact schemas, selectors, resource limits, source-rationale boundaries,
  replay pins, and focused verification. This is agent-run research accounting
  only, not wet-lab work or owner independent review.

- **Declared longevity/aging empirical boundary (Wave 25):**
  `basehub assess-longevity-aging-evidence` accepts
  `baseevidence-longevity-aging-empirical-input/1` and emits
  `baseevidence-longevity-aging-empirical/1` under analysis kind
  `offline_deterministic_longevity_aging_independent_unit_evidence_accounting`.
  It separately accounts five domains: full survival/lifespan, longitudinal
  healthspan/frailty, challenge-specific resilience/recovery, late-life
  pathology/cause of death, and post-withdrawal durability with survival and
  pathology mirrors. Independent-organism allocation, terminal/risk conservation,
  exact native schedules/values, direct function/frailty components, complete
  pathology/cause ascertainment, QC, and common completers fail closed. Source
  aggregates cannot substitute for unit-complete survival accounting.

  ```sh
  basehub assess-longevity-aging-evidence --dataset examples/longevity_aging_empirical_demo.json [--out <PATH>]
  basehub compose-safety-evidence-ledger --request examples/cross_model_safety_ledger/request_longevity_aging.json [--out <PATH>]
  ```

  The separate composition uses 30 exact selector families with whole-occurrence
  conjunction before deduplicated union and validates each native source once
  structurally via `SourcePlan` ingress without `_build_report`, a public assessor, simulator, or calibrator. The committed
  demo and composition are visibly **SYNTHETIC TEST-ONLY**, empty/failing:
  research is `blocked_missing/false`, biological/clinical is
  `blocked_biological_or_clinical_nonclaim/false`, and complete measured-looking
  records permit at most `eligible_for_scoped_human_review`.

  This assessor imports **no evidence** from the Wave 19
  [`organismal-function`](../docs/ORGANISMAL_FUNCTION_EMPIRICAL.md), Wave 22
  [`immune-pathology`](../docs/IMMUNE_PATHOLOGY_EMPIRICAL.md), or Wave 23
  [`reproductive/developmental`](../docs/REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL.md)
  contracts; those native scopes remain necessary and separate where applicable.
  Progeroid, non-mammalian, ordinary-aging mammalian, animal, and human records
  never transfer into one another, and no age conversion or pooled survival,
  frailty, recovery, pathology, or longevity score is produced. No survival
  benefit, lifespan/healthspan extension, rejuvenation, ordinary-aging reversal,
  resilience benefit, safety, efficacy, clinical readiness, or intervention
  authorization is established. See
  [`../docs/LONGEVITY_AGING_EMPIRICAL.md`](../docs/LONGEVITY_AGING_EMPIRICAL.md)
  for the native contract, exact pins, and audits, and
  [`../docs/CROSS_MODEL_SAFETY_LEDGER.md`](../docs/CROSS_MODEL_SAFETY_LEDGER.md)
  for composition selectors, preflight limits, and replay boundaries.

- **Declared cutaneous regenerative-repair empirical boundary (Wave 26):**
  `basehub assess-regenerative-repair-evidence` accepts
  `baseevidence-regenerative-repair-empirical-input/1` and emits
  `baseevidence-regenerative-repair-empirical/1` under analysis kind
  `offline_deterministic_regenerative_repair_independent_unit_evidence_accounting`
  for cutaneous in-vivo animal and observational/interventional human records.
  Seven non-pooled domains ordered D1–D7 separately account macroscopic
  closure/epithelial coverage, reepithelialization/architecture, appendage
  neogenesis, vascular/neural integration, direct function/mechanical competence,
  scar/fibrosis/adverse remodeling, and post-withdrawal durability/reinjury.
  Organisms/components are independent units (nested wounds/sites/limbs/digits/
  sections/fields/images/constructs/assays/technical replicates/visits never
  inflate n); missing/null remains unknown distinct from measured `observed_zero`,
  below-LOD/LOQ bounds are not zero, all-N/A/empty/zero analysis sets never
  complete, support/withdrawal/implant lifecycle and same-context mirrors fail
  closed, and observational/interventional designs remain separate. Resource
  projection/caps, strict-finite canonical JSON, and atomic no-clobber CLI output
  are fail-closed.

  ```sh
  basehub assess-regenerative-repair-evidence --dataset examples/regenerative_repair_empirical_demo.json [--out <PATH>]
  basehub compose-safety-evidence-ledger --request examples/regenerative_repair_empirical_ledger_demo.json [--out <PATH>]
  ```

  The ledger adapter uses 73 exact selectors (11 source-level) with
  whole-occurrence conjunction before deduplicated union, same-context mirrors,
  exact full-report serialization projection, and once-per-source private native
  validation without a public assessor, simulator, or calibrator. The committed
  demo and composition are visibly **SYNTHETIC TEST-ONLY**, empty/failing:
  research is `blocked_missing/false`, biological/clinical is
  `blocked_biological_or_clinical_nonclaim/false`, and complete measured-looking
  fixtures are invented tests, not datasets or results. Maximum positive claim is
  exactly `eligible_for_scoped_human_review`, meaning research completeness only:
  never biological/clinical readiness, efficacy, safety, cosmetic benefit,
  regeneration proof, human translation, or intervention authorization. No
  ARRIVE 2.0, SYRCLE, or WRAHPS certification or biological validation is claimed.
  See [`../docs/REGENERATIVE_REPAIR_EMPIRICAL.md`](../docs/REGENERATIVE_REPAIR_EMPIRICAL.md)
  and
  [`../docs/CROSS_MODEL_SAFETY_LEDGER.md`](../docs/CROSS_MODEL_SAFETY_LEDGER.md)
  for exact pins, selectors, resources, audits, and replay boundaries.

## Wave 27 — combination-interaction empirical boundary (v0.9.9, agent-run)

The Wave 27 addition provides offline research-evidence accounting for exactly two declared components across five ordered noncompensating domains (D1 component-resolved design/allocation/exposure attribution, D2 component-specific PK/PD/overlap exposure, D3 genomic instability/clonal expansion/neoplasia, D4 multi-system adverse/direct functional harm, and D5 cessation/resolution/rechallenge/late surveillance). Exactly two components keep component-member contexts distinct from exact A/B/AB/control regimen contexts; animal, human observational, and human interventional designs stay separate; unknown/null stays distinct from observed zero; adverse outcomes remain measured research accounting, not safety. Maximum positive claim is `eligible_for_scoped_human_review` (research completeness only), with no interaction, synergy, DDI, PK, safety, efficacy, or treatment-recommendation claim. See [`../docs/COMBINATION_INTERACTION_EMPIRICAL.md`](../docs/COMBINATION_INTERACTION_EMPIRICAL.md) and [`../docs/CROSS_MODEL_SAFETY_LEDGER.md`](../docs/CROSS_MODEL_SAFETY_LEDGER.md) for schemas, 61 selectors, and pins.

```sh
basehub assess-combination-interaction-evidence --dataset examples/combination_interaction_empirical_demo.json [--out <PATH>]
basehub compose-safety-evidence-ledger --request examples/combination_interaction_empirical_ledger_demo.json [--out <PATH>]
```

## Wave 28 — genomic-instability/oncogenic empirical boundary (v0.10.0, agent-run)

Version `0.10.0` adds offline completeness accounting for declared genomic-instability/oncogenic records across six ordered noncompensating domains: D1 exposure/persistence/baseline and independent-unit denominator, D2 chromosomal/structural instability, D3 somatic sequence mutation and off-target editing, D4 clonal selection/expansion, D5 pathology-confirmed neoplasia and tissue incidence, and D6 post-cessation latency and late surveillance. One versioned index exposure is tracked (including multiplex and ex-vivo modified-cell recipient boundaries), while human observational/interventional and animal branches stay separate and two independent units/components per arm/stratum serve as a completeness floor rather than power. Maximum claim is `eligible_for_scoped_human_review` (research completeness only), with no mutation-rate/effect/risk score, causal attribution, or oncogenic/clinical safety claim. See [`../docs/GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL.md`](../docs/GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL.md) and [`../docs/CROSS_MODEL_SAFETY_LEDGER.md`](../docs/CROSS_MODEL_SAFETY_LEDGER.md) for schemas, 100 selectors, and pins.

```sh
basehub assess-genomic-instability-oncogenic-evidence --dataset examples/genomic_instability_oncogenic_empirical_demo.json [--out <PATH>]
basehub compose-safety-evidence-ledger --request examples/genomic_instability_oncogenic_empirical_ledger_demo.json [--out <PATH>]
```

## Wave 29 — delivery-cell coverage empirical prerequisite (v0.11.0, agent-run)

The offline `basehub assess-delivery-coverage-evidence --dataset examples/delivery_cell_coverage_empirical_demo.json [--out <PATH>]` command adds a separate six-domain declared-record prerequisite D1–D6 for target population/sampling/scope binding, direct target-cell reach, diploid cell-resolved intended edit, exclusive intended-only target partition, regional/spatial mosaicism, and longitudinal/redosing/withdrawal/turnover durability. Animal in-vivo, human observational/interventional, and ex-vivo modified-cell product branches remain separate (no plant/crop scope or cross-species transfer in this wave); ex-vivo product and recipient chains are distinct; multiplex fails closed pending per-locus joint evidence; independent-unit/donor/lot clustering and the two-unit/two-component floor are completeness, not power. Baseline ITT denominators, exclusions/unknowns, below-LOD vs observed-zero, direct cell/nucleus genotype vs bulk VAF, per-arm×stratum controls/regions/times, unresolved regions, and longitudinal denominators/clocks fail closed. The committed demo and ledger request are SYNTHETIC TEST-ONLY empty/failing controls; maximum claim is exactly `eligible_for_scoped_human_review` (otherwise `none`), with no efficacy, safety, biological-validation, clinical-readiness, anti-aging, cosmetic-benefit, human-translation, or commercialization claim. See [`../docs/DELIVERY_CELL_COVERAGE_EMPIRICAL.md`](../docs/DELIVERY_CELL_COVERAGE_EMPIRICAL.md) and [`../docs/CROSS_MODEL_SAFETY_LEDGER.md`](../docs/CROSS_MODEL_SAFETY_LEDGER.md).

```sh
basehub assess-delivery-coverage-evidence --dataset examples/delivery_cell_coverage_empirical_demo.json [--out <PATH>]
basehub compose-safety-evidence-ledger --request examples/delivery_cell_coverage_empirical_ledger_demo.json [--out <PATH>]
```
