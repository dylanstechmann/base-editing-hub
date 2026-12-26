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
- **Declared organismal-exposure empirical boundary:** `basehub assess-organismal-exposure-evidence --dataset examples/organismal_exposure_empirical_demo.json` audits six separate native domains for administered dose, whole-organism exposure, target-site exposure, off-target biodistribution, persistence/clearance observations, and excretion/shedding/environmental release. It uses exact native dose/time arithmetic, matrix-bound QC, independent common completers, and model-specific matrices; source PK summaries are inventory only and no PK/AUC/half-life/clearance/risk estimate, provenance authentication, pooling, or biological evidence is created. The committed demo is **synthetic animal, failing/`not_assessed`**, not human, plant, or biological evidence. Even complete measured-looking declarations reach only `eligible_for_scoped_human_review`, never target delivery/cell coverage, editing or cosmetic efficacy, functional rejuvenation/durable function, clinical safety/efficacy/readiness, intervention authorization, agronomic field efficacy, ecological safety, or environmental-release authorization. The separate byte-pinned composition is `basehub compose-safety-evidence-ledger --request examples/cross_model_safety_ledger/request_organismal_exposure.json`; it privately revalidates native exposure reports without public assessors/simulators/calibrators and does not infer safety or harm. See [`../docs/ORGANISMAL_EXPOSURE_EMPIRICAL.md`](../docs/ORGANISMAL_EXPOSURE_EMPIRICAL.md).
- **Declared immune-pathology empirical boundary:** `basehub assess-immune-pathology-evidence --dataset examples/immune_pathology_empirical_demo.json` audits six separate human/animal domains for acute reactogenicity, antigen-specific humoral and cellular/graft immunity, hematologic/lymphoid injury, immune-mediated organ pathology, and post-cessation resolution/rechallenge. It preserves independent-organism common completers, per-stratum controls, exact antigen/matrix/cell/organ/assay/QC bindings, full animal ITT/necropsy/adjudication, clinically obtained-human-tissue limits, and exact D6 mirrors with no scope pooling or provenance authentication. Functional immune competence remains in [`../docs/ORGANISMAL_FUNCTION_EMPIRICAL.md`](../docs/ORGANISMAL_FUNCTION_EMPIRICAL.md); clonal/oncogenic evidence remains in [`../docs/CLONAL_SPATIAL_EMPIRICAL.md`](../docs/CLONAL_SPATIAL_EMPIRICAL.md); exposure/persistence remains in [`../docs/ORGANISMAL_EXPOSURE_EMPIRICAL.md`](../docs/ORGANISMAL_EXPOSURE_EMPIRICAL.md). The demo is **SYNTHETIC TEST-ONLY animal, empty/failing/`not_assessed`, and not biological evidence**. Even complete measured-looking declarations reach only `eligible_for_scoped_human_review`, never immune safety, immunological inertness, tolerability, allograft acceptance, functional rejuvenation, clinical safety/efficacy/readiness, or intervention authorization. The separate `basehub compose-safety-evidence-ledger --request examples/cross_model_safety_ledger/request_immune_pathology.json` composition privately revalidates each native source once and uses whole-occurrence selector conjunctions without invoking a public assessor/simulator/calibrator or creating biological/clinical claims. See [`../docs/IMMUNE_PATHOLOGY_EMPIRICAL.md`](../docs/IMMUNE_PATHOLOGY_EMPIRICAL.md).
- **Declared reproductive/developmental empirical boundary:** `basehub assess-reproductive-developmental-evidence --dataset examples/reproductive_developmental_empirical_demo.json` audits eight separate human/animal domains for parental fertility, germline lineage, mating/in-utero pregnancy, ex-utero support, developmental attrition, birth/litter outcomes, offspring development, and multigenerational reproduction. Typed lifecycle registries, F0/F1+ origins, direct QC, stage-transition conservation, independent connected components, exact schedules/common completers, and destructive/unknown outcomes fail closed; two independent clusters are a completeness floor, not power. The demo is **SYNTHETIC TEST-ONLY animal, empty/failing/`not_assessed`, and not biological evidence**. Somatic aging, organismal function, exposure, immune, chromatin, clonal, pigmentation, cosmetic, and bioprinting modules do **not** establish reproductive, pregnancy, birth, descendant, or heritable outcomes. Exposure/hormones/gametes are not fertility; genotype/PGT/editing/transmission is not development or heritable safety; artificial-womb support survival is not birth, offspring health, complete ectogenesis, equivalent gestation, human pregnancy readiness, or clinical use. Maximum status is exactly `eligible_for_scoped_human_review`, with every biological/clinical/readiness flag false. The separate `basehub compose-safety-evidence-ledger --request examples/cross_model_safety_ledger/request_reproductive_developmental.json` composition privately revalidates each native source once and uses whole-occurrence typed selectors without cross-record stitching or biological/clinical claims. See [`../docs/REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL.md`](../docs/REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL.md).
- **Declared pigmentation empirical intake boundary:** `basehub assess-pigmentation-evidence --dataset examples/pigmentation_empirical_demo.json` audits seven separate native domains: visible color phenotype, melanocyte/melanin state, clonal/spatial distribution, genomic/chromatin safety, target-tissue function, oncogenic outcomes, and post-withdrawal durability. Canonical D1 tissue specimen/compartment rules, D2 [0,1] fraction bounds, D3 LOD-only clone bounds with direct measured clone provenance, D4 distinct-cell batch balance/conflicting same-cell batch duplicates and all off-target callable/LOD bounds, D5 selected tissue subgates and named iris components, D6 human/animal ITT, surveillance, per-stratum non-dosed negative controls, direct-pathology-only hazard confirmation with dosed `hazard_control` versus declared `positive_reference`, and blinding, and D7 exact per-endpoint two-time post-withdrawal repetition with common completers and washout completion strictly after both primary horizon and withdrawal start all fail closed when absent. Cross-domain cohorts require matching treated arms and D1-D5/D7 core comparators, with only declared D6 hazard extras; proxy/unselected/QC-only/non-selected IDs are inventoried but do not satisfy measured coverage. Exact Decimal mixed arithmetic and interpreter-independent 4000-digit parsing support observed-change/schedule and loader boundaries. Only measured independent units count; tissue/species scopes never transfer, visible color is not melanin content, and proxy/simulator output cannot satisfy empirical gates. Valid measured nonresponse/rebound/loss and informative hazard lesions remain visible research accounting and do not block completeness or imply safety/efficacy; contradictory outcomes and missing definitions still block. Complete-looking declarations reach at most `eligible_for_scoped_human_review`; readiness is always false. See [`../docs/PIGMENTATION_EMPIRICAL.md`](../docs/PIGMENTATION_EMPIRICAL.md).
- **Read-only cross-model evidence boundary:** `basehub compose-safety-evidence-ledger --request examples/cross_model_safety_ledger/request.json` pins already-produced clonal, spatial, epigenetic, calibration, pigmentation, and clonal/spatial empirical reports by exact bytes/SHA-256 and juxtaposes their native scopes, identifiers, gates, conflicts, and gaps. It never runs simulator models or calibration and never invokes public empirical assessment entrypoints; the private empirical builder does recompute native validation. It never couples states, transfers fitted parameters, pools VAF/cell fractions/denominators, or computes a safety score. Matching scope labels remain unverified; model trajectories cannot satisfy empirical gates; duplicate or contradictory evidence blocks rather than averaging. The empirical adapter transparently recomputes directness, LOD bounds, cohort summaries, gates, and readiness mirrors for native validation. Research completeness can at most become eligible for scoped human review. Biological/clinical claims, oncogenic safety, human efficacy, and clinical readiness remain false even when measured-looking empirical or oncogenic evidence is complete. A separate `request_chromatin_multiomic.json` pins the synthetic chromatin report without changing the original request; its adapter privately revalidates all seven domains and exact feature/cell-type/perturbation identities without pooling metrics or coupling states. A further separate `request_organismal_function.json` pins the synthetic organismal-function report; its adapter privately revalidates all seven domains, exact endpoint/outcome/organ/unit/assay IDs, matched strata, full ITT/multi-organ pathology, and row-by-row optional-outcome coverage without pooling or coupling states. A further separate `request_pigmentation_empirical.json` pins the synthetic pigmentation empirical report; its adapter privately revalidates all seven domains, D1-D7 rules, exact endpoint/unit/assay/region IDs, compact snapshots, cross-domain/clone-provenance/coverage-eligibility retention, exact 200,000 required-combination and 500,000 observation-lookup budgets charged before every bucket match (`used == match_calls == sum(by_domain)`), and nonclaims without pooling, state coupling, safety/efficacy/readiness claims, or intervention authorization. See [`../docs/CROSS_MODEL_SAFETY_LEDGER.md`](../docs/CROSS_MODEL_SAFETY_LEDGER.md).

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
basehub simulate-pigmentation-dynamics --scenario examples/pigmentation_dynamics_demo.json
basehub assess-clonal-evidence --dataset examples/clonal_spatial_empirical_demo.json
basehub assess-chromatin-evidence --dataset examples/chromatin_multiomic_empirical_demo.json
basehub assess-organismal-function-evidence --dataset examples/organismal_function_empirical_demo.json
basehub assess-organismal-exposure-evidence --dataset examples/organismal_exposure_empirical_demo.json
basehub assess-immune-pathology-evidence --dataset examples/immune_pathology_empirical_demo.json
basehub assess-reproductive-developmental-evidence --dataset examples/reproductive_developmental_empirical_demo.json
basehub assess-pigmentation-evidence --dataset examples/pigmentation_empirical_demo.json
basehub assess-longevity-aging-evidence --dataset examples/longevity_aging_empirical_demo.json
basehub assess-regenerative-repair-evidence --dataset examples/regenerative_repair_empirical_demo.json
basehub assess-combination-interaction-evidence --dataset examples/combination_interaction_empirical_demo.json
basehub compose-safety-evidence-ledger --request examples/cross_model_safety_ledger/request.json
basehub compose-safety-evidence-ledger --request examples/cross_model_safety_ledger/request_chromatin_multiomic.json
basehub compose-safety-evidence-ledger --request examples/cross_model_safety_ledger/request_organismal_function.json
basehub compose-safety-evidence-ledger --request examples/cross_model_safety_ledger/request_pigmentation_empirical.json
basehub compose-safety-evidence-ledger --request examples/cross_model_safety_ledger/request_organismal_exposure.json
basehub compose-safety-evidence-ledger --request examples/cross_model_safety_ledger/request_immune_pathology.json
basehub compose-safety-evidence-ledger --request examples/cross_model_safety_ledger/request_reproductive_developmental.json
basehub compose-safety-evidence-ledger --request examples/cross_model_safety_ledger/request_longevity_aging.json
basehub compose-safety-evidence-ledger --request examples/regenerative_repair_empirical_ledger_demo.json
basehub compose-safety-evidence-ledger --request examples/combination_interaction_empirical_ledger_demo.json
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
  conjunction before deduplicated union and privately revalidates each native
  source once without a public assessor, simulator, or calibrator. The committed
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

## Final Wave 25 post-remediation verification — GO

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

The proposed checkpoint remains **not created or pushed** until the publication step; it is **not complete**.


## Final Wave 26 post-remediation verification — GO

**FINAL TREE VERIFIED AFTER ALL WAVE26 REMEDIATION ROUNDS.**

- `uvx ruff check src tests scripts`: **PASS**.
- Focused suites: **83/83 native tests** (38.670s), **26/26 Wave 26 ledger tests** (83.228s), and **153/153 existing full ledger tests** (289.314s).
- `python3 -B scripts/verify_hub.py`: **1,386 tests OK**, `tests_ok:true` (test **1636.709s**; wall **1641.392s**); **13 modalities**, **20 receipts**, **2 vectors**, and **web bundle OK**.
- `PYTHONPATH=src python3 -B -m baseevidence.cli --version`: `baseevidence 0.9.8`; `baseevidence.__version__` is `0.9.8`.
- Demo replay verified independently: native artifact **59,541 bytes**, SHA-256 `b10067c0f0e8da21cae5b06b098d963fd3845a5bd06155448575fdfa79bc3bf4`; request **2,795 bytes**, SHA-256 `d0b6c51e917d56629211627c085eac5375fef0fdea2a7da20b0b303b995b710a`; composed stdout **277,957 bytes**, SHA-256 `d699aa60a477db8921be7c7b1d60ac70dfcde7d94a1a67cf137507a41913d84e`.
- Focused suites verify exclusive no-clobber, stdout/file equality, cross-seed/reorder replay, exact projection/caps, and clean exit-2 malformed-input no-partial-stdout behavior. All **23 pre-Wave26 artifact/request pins plus 9 pre-Wave26 composed pins** remain byte-exact; current inventory is **25 plus 10**.
- `git diff --check`: clean; changed-documentation local links: **0 missing**.
- Logs: `/tmp/kilo/wave26-docs-rc/` (`test_regenerative_repair_empirical.log`, `test_wave26_regenerative_repair_ledger.log`, `test_cross_model_safety_ledger.log`, `verify-hub.stdout`, `verify-hub.stderr`, `verify-hub.time`).

The proposed Wave 26 checkpoint remains **not created or pushed**; this wave
branch is left uncommitted for independent final release-candidate review. No
real measured dataset, wet-lab work, owner independent source review, biological
validation, clinical/translational result, or reporting-guideline certification
is added by this documentation. Version surfaces record `0.9.8`; all 23
pre-Wave26 artifact/request pins plus 9 composed pins remain byte-exact.

## Wave 27 — research-only combination-interaction safety accounting (2026-12-23)

The Wave 27 addition is bounded, offline research-evidence accounting for exactly
two declared components, not a therapy recommendation, interaction estimate, or
commercial claim. `basehub assess-combination-interaction-evidence` accepts
`baseevidence-combination-interaction-empirical-input/1`, emits
`baseevidence-combination-interaction-empirical/1`, and records analysis kind
`offline_deterministic_combination_interaction_independent_unit_evidence_accounting`
under scope key `combination_interaction_empirical`. `basehub
compose-safety-evidence-ledger` consumes the exact-byte native artifact through
the separate Wave 27 adapter with 61 exact selectors (7 source-level),
whole-occurrence conjunction before deduplicated union, exact source-digest
namespacing, one private native validation per source, strict symbolic
size/Unicode/Decimal parity, exact/minus-one cap boundaries, and distinct
complete aggregate caps.

```sh
basehub assess-combination-interaction-evidence --dataset examples/combination_interaction_empirical_demo.json [--out <PATH>]
basehub compose-safety-evidence-ledger --request examples/combination_interaction_empirical_ledger_demo.json [--out <PATH>]
```

Five ordered noncompensating domains remain separate: D1 component-resolved
design/allocation/exposure attribution, D2 component-specific PK/PD/overlap
exposure, D3 genomic instability/clonal expansion/neoplasia, D4 multi-system
adverse/direct functional harm, and D5 cessation/resolution/rechallenge/late
surveillance. Exactly two components keep component-member contexts distinct from
exact A/B/AB/control regimen contexts; animal, human observational, and human
interventional designs stay separate; independent units, typed claim targets and
contrast support, first-coexposure/initiation-order clocks, persistent editor/
vector/edit/downstream states, retained unexpected/competing-terminal records,
missing versus observed-zero semantics, and bounded below-LOD/LOQ records fail
closed. Unknown is not zero; adverse outcomes remain measured research
accounting, not safety.

The maximum positive claim is exactly `eligible_for_scoped_human_review`:
research evidence completeness eligible for scoped human review only. No
biological, clinical, safety, efficacy, interaction, synergy/additivity/
antagonism, DDI, PK, readiness, or treatment-recommendation claim and no effect
estimation is produced; all such flags stay false. The current in-tree demo and
ledger request are visibly **SYNTHETIC TEST-ONLY**, empty/failing controls;
complete measured-looking fixtures exist only as invented tests, not datasets or
results. Exa-assisted source discovery reviewed **135 sources across three
focused research passes**; claims are grounded in the primary FDA/EMA/ICH and
peer-reviewed methodology sources in
[`../docs/COMBINATION_INTERACTION_EMPIRICAL.md`](../docs/COMBINATION_INTERACTION_EMPIRICAL.md),
not search-result authority or owner review.

Focused evidence is **41/41 native tests**, **21/21 Wave 27 ledger tests**,
**153/153 existing full ledger tests**, and focused Ruff clean, with independent
native semantic/security/documentation audits **GO** and the independent ledger
semantic/resource audit **GO**. All **25 pre-Wave27 artifact/request pins plus 10
pre-Wave27 composed pins** remain byte-exact; the current inventory is **27
artifact/request pins plus 11 composed pins**. Exact pins are in
[`../docs/COMBINATION_INTERACTION_EMPIRICAL.md`](../docs/COMBINATION_INTERACTION_EMPIRICAL.md)
and [`../docs/CROSS_MODEL_SAFETY_LEDGER.md`](../docs/CROSS_MODEL_SAFETY_LEDGER.md).
**Final verification — GO** (evidence under `/tmp/kilo/wave27-final-verification/`):
full discovery **1,448 tests OK** in **1393.389s** (`02-unittest-full.log`);
`scripts/verify_hub.py` **1,448 tests OK** in **1397.779s** with **13
modalities**, **20 receipts**, **2 vectors**, `tests_ok=true`, and
`web_bundle_status=ok` (`03-verify-hub-full.log`); stable-copy Ruff reports
`All checks passed`. Independent replay **PASS run_count=8** with different
`PYTHONHASHSEED` and recursive reorder byte-identical and stdout matching
`--out`; CLI edge probe **PASS 10/10 checks across 12 records** (existing, race,
dangling, malformed refusal exit 2 + empty stdout, no clobber, nested
stdout==file); resource probes passed at exact/minus-one boundaries (composed
**202,334/202,333**, strict adapter **15,310,341/15,310,340**), and
`rechallenge=None` is deterministically blocked across seeds 0/1/42. All
**25/25 artifact/request** and **10/10 composed** legacy pins are unchanged with
no legacy new-vocabulary leakage. Package `0.9.9` sdist/wheel built and
inspected; install/import/help/native/composed smoke passed Python 3.12.3 and
3.15.2 (native **41,063** bytes SHA-256 `12556494...`; composed **202,334**
bytes SHA-256 `804a8cb1...`; stdout==file); the setuptools `project.license`
deprecation is a nonfatal historical packaging warning. Scoped `git diff --check`
is clean, **187** local links have **0** missing, secret hits were reviewed as
descriptive false positives, **16** intended paths changed, and
`main`/`origin/main` remain at `4e74ef6ac5e09f4a900bd1d0cf8004ae190bebf8`. Final
documentation wording/claim-surface audits and independent native/ledger
semantic/resource/implementation audits are **GO**. **Checkpoint configuration for publication:**
`checkpoint/wave27-combination-interaction-empirical-2026-12-23` on existing
branch `wave/combination-interaction-empirical-2026-12-22`. Publication refs are
recorded in the external checkpoint manifests. The `origin/main` baseline remains
`4e74ef6ac5e09f4a900bd1d0cf8004ae190bebf8`. This is agent-run research
accounting only, with no wet-lab work or owner independent review.

## Wave 28 — genomic-instability/oncogenic empirical accounting and ledger integration (v0.10.0, agent-run; review-remediation verification GO at code HEAD `2fc4300`)

Version `0.10.0` adds a separate offline completeness assessor for declared
genomic-instability/oncogenic records. `basehub
assess-genomic-instability-oncogenic-evidence --dataset JSON [--out PATH]`
accepts `baseevidence-genomic-instability-oncogenic-empirical-input/1`, emits
`baseevidence-genomic-instability-oncogenic-empirical/1`, and records analysis
kind
`offline_deterministic_genomic_instability_somatic_mutation_oncogenic_independent_unit_evidence_accounting`
under scope key `genomic_instability_oncogenic_empirical`. The native guide is
[`../docs/GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL.md`](../docs/GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL.md);
the separate ledger contract is
[`../docs/CROSS_MODEL_SAFETY_LEDGER.md`](../docs/CROSS_MODEL_SAFETY_LEDGER.md).
`basehub compose-safety-evidence-ledger` consumes the exact-byte artifact
through the Wave 28 adapter with 100 exact selectors (16 source-level), whole-
occurrence conjunction including locus/region selectors and the derived arm-level
`late_unit_risk_bucket_status_ids` selector distinct from observation
`late_unit_risk_status_ids`, exact source-digest namespacing, once-per-source
private native validation without a public assessor,
missing/QC-only/context-only backfill visibility, source/aggregate preflight with
symbolic sizing, and exact output projection.

```sh
basehub assess-genomic-instability-oncogenic-evidence --dataset examples/genomic_instability_oncogenic_empirical_demo.json [--out <PATH>]
basehub compose-safety-evidence-ledger --request examples/genomic_instability_oncogenic_empirical_ledger_demo.json [--out <PATH>]
```

Six ordered noncompensating domains remain separate: D1 exposure/persistence/
baseline and independent-unit denominator; D2 chromosomal/structural instability;
D3 somatic sequence mutation and off-target editing; D4 clonal selection and
expansion; D5 pathology-confirmed neoplasia and tissue incidence; and D6
post-cessation latency and late surveillance. One versioned index exposure is
tracked, including multiplex and ex-vivo modified-cell recipient boundaries.
Human observational/interventional and animal branches stay separate; independent
units/clusters and denominator conservation are enforced; baseline/incident,
lesion class/origin, assay callability/scope/LOD/reference/genome build, VAF
versus CCF, clone identity, versioned pathology taxonomy/review, organ/organism
incidence, multi-organ mixed outcomes, persistence/cessation, and late risk-set
denominators fail closed. Two independent units/components are a completeness
floor, not power. Missing, unknown, bounded, synthetic, derived, model, proxy,
QC-only, and inferred states remain distinct and visible. All six domains are
required; an all-N/A, empty, or inventory-only input cannot pass. No universal
15-year, nine-organ, sham, necropsy, masked-review, hazard-model, or WGS
requirement is imposed.

The maximum positive claim is exactly `eligible_for_scoped_human_review`:
research evidence completeness eligible for scoped human review only. No
mutation rate, effect estimate, risk score, causal attribution, oncogenic-safety
conclusion, biological/clinical efficacy, safety, readiness, or treatment claim
is made; all such flags remain false. Positive measured mutation, clone, or
neoplasia findings are complete measured accounting, not risk or safety
conclusions. The committed demo and request are visibly **SYNTHETIC TEST-ONLY**,
empty/failing controls; complete measured-looking animal, observational-human,
and interventional-human fixtures exist only as invented TEST-ONLY tests, not
datasets, biological results, or clinical validation.

Three delegated Exa research passes reviewed **477 returned search results** with
direct primary-source follow-up; the primary sources in the native guide
motivate gates only and are not software or biological validation.

Current review-remediation verification is **GO** at code HEAD
`2fc43001891c563dddb6e58b863e4d6be678947c`, with evidence under
`/tmp/kilo/wave28-review-remediation/final-2fc43001/` (`full/11-summary.json`,
logs, and `release/verification-summary.json` plus source/replay/package/runtime
summaries). Remediation closure commits include
`bf3df2332ecb70cc82288bde757e2c46e61fa852`,
`09a4e627da194431d00b704ac5dc18c62b6f0ac2`,
`b4f0e6f37e278195f0d8088dd438a5a04707fde4`, and
`2fc43001891c563dddb6e58b863e4d6be678947c`. All six reviewer perspectives
completed targeted re-review; correctness, security, reliability, architecture,
quality, and simplicity have no remaining material findings at current code
HEAD. Remediation substance: iterative 128-level raw JSON scanner with
first-token provisional node/string budgets and named states; bounded
errors/diagnostics and streaming diagnostic collectors; indexed D1/D6
consistency checks; cached native_report/document/source/scope/full-pin binding;
complete identifier-cache shape validation and streaming expected/actual digests
only at materialization; centralized resource/selector registries; and shared
native publication retained only for regenerative/combination/genomic. The 100
exact selectors and 16 source-level selectors remain unchanged; empty canonical
selector round trips remain supported and nonempty unsupported values reject.

Final evidence records full `unittest discover` **1,583 tests OK** (1,425.701s)
and `scripts/verify_hub.py` **1,583 tests OK** (1,426.620s) with **20 receipts**,
**13 modalities**, **2 vectors**, and `web_bundle_status=ok`. Static AST counts
**1,573 test methods across 65 files**; loader/execution is 1,583 because the
5-method publication mixin is inherited by three concrete classes (+10). Ruff
`0.17.2` (CI-pinned) and `0.17.8` are clean on `src tests`; `git diff --check`
and the worktree are clean. Seeds 0/1 native and composed `stdout == file` and
cross-seed exact; no-clobber exit 2 preserves sentinel/temp state, and
nonregular or missing-parent-blocked destinations fail closed. All **29
artifact/request pins** and **12 composed pins** pass. The final focused gate is
**325 tests** (native **84/84**, Wave 28 ledger **35/35**, shared ledger
**159/159**, Wave 27 ledger **21/21**, Wave 26 ledger **26/26**). Offline wheel
(**1,028,667 bytes**, SHA-256
`84e5dcd623c05bb6dc592f2abe01f40937044442024954fedd2fb942fd390cd5`) and sdist
(**1,653,482 bytes**, SHA-256
`a01a72596b0abc07e27989f4945f1360eb1425560f79a415ca6bab3c314742a0`) at version
`0.10.0` passed isolated runtime on wheel Python **3.12.3** and **3.15.2** and
sdist Python **3.12.3**, with all imports installed-only and native/composed pins
exact; these hashes were built from code commit
`2fc43001891c563dddb6e58b863e4d6be678947c` and do not cover the later
documentation commit. Secrets scans found no credentials: 32 high-entropy
assignments were manually classified as public scientific/descriptive constants;
provider-pattern and large-file scans were clean, with deliberate dummy fixtures
documented. All **27 pre-Wave28 artifact/request pins** and **11 pre-Wave28
composed pins** remain byte-exact; the current inventory is **29 artifact/request
pins (25 pre-Wave27 + 2 Wave27 + 2 Wave28) plus 12 composed pins (10 pre-Wave27
+ 1 Wave27 + 1 Wave28)**, with no composed output file committed. Canonical pins
are unchanged and listed in
[`../docs/GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL.md`](../docs/GENOMIC_INSTABILITY_ONCOGENIC_EMPIRICAL.md)
and [`../docs/CROSS_MODEL_SAFETY_LEDGER.md`](../docs/CROSS_MODEL_SAFETY_LEDGER.md).
Maximum claim remains exactly `eligible_for_scoped_human_review` (research
completeness only), with no wet-lab validation, mutation-rate/effect/risk
scoring, causal attribution, oncogenic/biological/clinical
safety/efficacy/readiness, or human-translation claim.

**Checkpoint designation for the documentation commit:**
`checkpoint/wave28-review-remediation-2026-12-24` on existing branch
`wave/genomic-instability-oncogenic-empirical-2026-12-23`. This is the planned
checkpoint designation/release record for publication, not evidence the tag has
already been pushed. The original Wave 28 checkpoint manifest remains
historical; a distinct remediation manifest will be written at publication. The
`origin/main` baseline remains
`4e74ef6ac5e09f4a900bd1d0cf8004ae190bebf8`.

## Wave 29 — delivery-cell coverage empirical prerequisite (v0.11.0, agent-run)

The offline `basehub assess-delivery-coverage-evidence --dataset examples/delivery_cell_coverage_empirical_demo.json [--out <PATH>]` command adds a separate six-domain declared-record prerequisite D1–D6 for target population/sampling/scope binding, direct target-cell reach, diploid cell-resolved intended edit, exclusive intended-only target partition, regional/spatial mosaicism, and longitudinal/redosing/withdrawal/turnover durability. Animal in-vivo, human observational/interventional, and ex-vivo modified-cell product branches remain separate (no plant/crop scope or cross-species transfer in this wave); ex-vivo product and recipient chains are distinct; multiplex fails closed pending per-locus joint evidence; independent-unit/donor/lot clustering and the two-unit/two-component floor are completeness, not power. Baseline ITT denominators, exclusions/unknowns, below-LOD vs observed-zero, direct cell/nucleus genotype vs bulk VAF, per-arm×stratum controls/regions/times, unresolved regions, and longitudinal denominators/clocks fail closed. The committed demo and ledger request are SYNTHETIC TEST-ONLY empty/failing controls; maximum claim is exactly `eligible_for_scoped_human_review` (otherwise `none`), with no efficacy, safety, biological-validation, clinical-readiness, anti-aging, cosmetic-benefit, human-translation, or commercialization claim. See [`../docs/DELIVERY_CELL_COVERAGE_EMPIRICAL.md`](../docs/DELIVERY_CELL_COVERAGE_EMPIRICAL.md) and [`../docs/CROSS_MODEL_SAFETY_LEDGER.md`](../docs/CROSS_MODEL_SAFETY_LEDGER.md).

```sh
basehub assess-delivery-coverage-evidence --dataset examples/delivery_cell_coverage_empirical_demo.json [--out <PATH>]
basehub compose-safety-evidence-ledger --request examples/delivery_cell_coverage_empirical_ledger_demo.json [--out <PATH>]
```
