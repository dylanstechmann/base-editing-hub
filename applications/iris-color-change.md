# Base Editing & Reversible CRISPR for Iris Color Change

**Sibling repository:** [`reversible-iris-color-change`](https://github.com/dylanstechmann/reversible-iris-color-change)
**Core sibling goal:** Bidirectional, **reversible** cosmetic iris color change (**blue → dark brown → original blue**, and lightening a brown iris with return to baseline upon stopping).

---

## 1. Key Pigmentation Loci

Human iris pigmentation depends primarily on the quantity and type of melanin (eumelanin vs pheomelanin) stored in anterior **iris stromal melanocytes** (distinct from the posterior iris pigment epithelium, IPE):

| Locus / Variant | Biological Role | Relevance to Editing |
|---|---|---|
| **`HERC2` `rs12913832`** (`A/G` SNP in intron 86) | Major regulatory enhancer controlling `OCA2` transcription; single strongest genetic determinant of blue vs brown iris color | Single-base `A·T ↔ G·C` transition falls in classical **ABE / CBE** chemistry — *but* permanent DNA editing conflicts with reversibility |
| **`OCA2`** (melanosomal P-protein) | Regulates melanosomal pH and tyrosinase processing/trafficking | Knockdown reduces eumelanin synthesis; permanent knockout risks irreversible hypopigmentation |
| **`TYR`** (tyrosinase) | Rate-limiting enzyme in melanin synthesis | Catalog precedent: `tyr-ipsc-correction-2025` (in vitro iPSC `c.1205G>A` correction). Reversible inhibition (small-molecule or transient knockdown) preserves repigmentation capacity |
| **`TYRP1`**, **`SLC24A4`**, **`SLC45A2`**, **`IRF4`** | Secondary polygenic modifiers of iris hue and stroma melanin density | Polygenic fine-tuning means editing one locus rarely guarantees an exact target shade across genetic backgrounds |
| **`MC1R`** | Melanocortin-1 receptor (cAMP signaling in skin/hair melanocytes) | Human iris melanocyte responsiveness to α-MSH/MC1R is contested in vitro (see `reversible-iris-color-change` Track B & GSE199013 snRNA-seq check) |

---

## 2. Modality Fit: Why Permanent DNA Base Editing Usually Loses to Reversible Tools Here

| Modality | Matches Reversibility? | Main Technical Pros | Main Technical Cons / Failure Modes |
|---|---|---|---|
| **DNA Base Editing** (`ABE` / `CBE` on `HERC2` `rs12913832` or `OCA2`/`TYR`) | **No** (permanent genomic change) | Single-base transition chemistry fits `rs12913832`; works in non-dividing stromal melanocytes without DSBs | Reversing brown→blue→brown would require a second opposite-direction edit; incomplete delivery across the iris stroma creates **patchy / sectoral heterochromia** (mosaicism) rather than uniform lightening; existing melanosomes still turn over slowly |
| **Reversible CRISPRi / Epigenetic Silencing** (`dCas9-KRAB` or `CRISPRoff`/`CRISPRon` targeting `OCA2`/`TYR`/`HERC2` enhancer) | **Yes** (transient with `dCas9-KRAB`; toggleable in principle with `CRISPRoff` + `CRISPRon`) | Leaves DNA sequence unchanged; high locus specificity for `OCA2` or `TYR` | Large protein cargo (~4–5 kb) faces severe corneal/anterior-chamber delivery barriers; non-uniform cellular uptake still risks patchy pigmentation; sustained expression needed over months of melanin turnover |
| **RNA Base Editing (ADAR) / ASO / siRNA** targeting `TYR` or `OCA2` mRNA | **Yes** (naturally reversible as mRNA turns over) | Small oligo payloads (especially ASO/siRNA or LEAPER-style endogenous ADAR-recruiting RNAs) are far easier to formulate into anterior-chamber depots than Cas9 proteins; no permanent genomic scars | Still needs sustained local exposure over months while existing melanosomes clear; anterior-chamber pharmacokinetics and corneal/endothelial safety must be controlled |
| **Small-Molecule Reversible TYR Inhibition** (e.g., resorcinyl-thiazole prodrugs — `reversible-iris-color-change` Track A lead) | **Yes** (washout restores melanin synthesis) | Small molecules diffuse uniformly across the iris stroma (avoiding cell-by-cell genetic patchiness) and can be formulated as eyedrops or depots | Off-target ocular/IPE effects, slow melanin clearance kinetics, and anterior-chamber exposure thresholds |

---

## 3. Relevant Catalog Precedents & Boundaries

- **`tyr-ipsc-correction-2025`** (`data/studies.json`): Demonstrates in vitro correction of the albinism-associated `TYR c.1205G>A` variant in patient-derived iPSCs (the `A→G` correction direction matches classical ABE chemistry, though the paper used CRISPR-Cas9). Establishes locus editability in cultured cells, not adult iris delivery or reversible cosmetic modulation.
- **`kcnj13-retina-2023`** ([`../case-studies/KCNJ13_REVIEW.md`](../case-studies/KCNJ13_REVIEW.md)): Nonviral ocular base editing achieved ~9.5–16.8% editing in mouse retinal pigment epithelium (RPE) via subretinal delivery. Relevant as an ocular nonviral precedent — and also a reminder that **<20% editing coverage** is useful for some monogenic retinal rescues, whereas cosmetic iris lightening requires high spatial uniformity across the visible anterior stroma to avoid mottling.

---

## 4. Verified GRCh38 Loci & Practical Takeaway for `reversible-iris-color-change`

1. Keep **reversible small-molecule TYR inhibition** and **transient oligonucleotide/RNA knockdown (`TYR`/`OCA2` ASO, siRNA, or endogenous-ADAR RNA editing)** ahead of permanent DNA base editing whenever reversibility and uniform appearance are required.
2. Four curated GRCh38 pigmentation benchmark loci are wired into the CLI and Web Explorer: `herc2-rs12913832` (intron 86 enhancer), `oca2-rs1800407` (`-`-strand R419Q missense), `oca2-promoter-tss` (`-`-strand CRISPRi promoter window), and `tyr-c1205g-a` (R402Q):
   ```sh
   basehub recommend-strategy --locus herc2-rs12913832 --tissue iris_stroma --require-reversible
   basehub analyze-promoter --locus oca2-promoter-tss --mode crispri
   basehub compare-delivery --modality adar_rna --tissue iris_stroma --require-reversible
   basehub simulate-mosaicism --delivery 0.35 --edit-prob 0.65 --purity 0.75 --ploidy 2
   ```
3. See [`../case-studies/EVLP_BANSKOTA_2022_REVIEW.md`](../case-studies/EVLP_BANSKOTA_2022_REVIEW.md) for why ~100–150 nm particles still face tissue-diffusion limits in dense stromal matrices compared with small molecules or synthetic oligos.
4. **Do not cross-calibrate skin and iris.** The CLI-only [`simulate-pigmentation-dynamics`](../docs/PIGMENTATION_DYNAMICS.md) model concerns named **skin-region** normalized signaling and separate old/new pool indices. It supplies no anterior-iris-stromal rate, shade, optical response, washout time, fading time, efficacy, or safety calibration. Skin appearance and surface turnover are not iris pigment fate; iris old/new pigment, free-compound withdrawal, function, and visible anterior-stromal appearance require their own measured evidence.
5. **Composition does not create an iris claim.** The read-only [`compose-safety-evidence-ledger`](../docs/CROSS_MODEL_SAFETY_LEDGER.md) command can audit byte-pinned skin pigmentation evidence beside the other hub models, but it explicitly retains `skin_vs_iris_transfer_not_authorized` and `skin_not_iris_transfer`. It does not pool pigment pools into appearance, UV input into damage/cancer, or withdrawal persistence into cosmetic durability, and it never establishes iris safety, human efficacy, or readiness.
