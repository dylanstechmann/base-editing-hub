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
4. **Pigmentation is not a safety or rejuvenation surrogate:** The CLI-only [`simulate-pigmentation-dynamics`](../docs/PIGMENTATION_DYNAMICS.md) command retains regional normalized signaling and separate old/new pool indices under synthetic UV and reversible interventions. Static edit fractions do not drive signaling, and pool persistence is not cosmetic washout, tissue function, oncogenic safety, or clinical readiness. Its independent fail-closed ledger retains full animal-cohort, wavelength-resolved UV, blinded site-specific pathology, and initial/final denominator requirements; model states never satisfy those empirical gates.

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
```
