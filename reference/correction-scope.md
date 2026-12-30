# Correction-Direction Scope: Monogenic Repair, Aging, Cancer, and Pigmentation

This note maps several recurring genome-editing goals — monogenic disease
correction, cancer research models, distributed aging mutations, and
pigmentation/appearance traits — onto the base-editing chemistry classes and
primary-literature stages cataloged in [`../data/studies.json`](../data/studies.json).

*Accompanies `baseevidence correction-class` and `baseevidence analyze-site`.
This is an in-silico and literature-scope reference, not a wet-lab or clinical
protocol.*

---

## 1. Chemistry-Direction Classification

Classical DNA base editors catalyze specific transition directions:
- **CBE** performs `C·G → T·A` (`C→T` on the forward strand, or `G→A` by editing the complementary `C` on the reverse strand).
- **ABE** performs `A·T → G·C` (`A→G` on the forward strand, or `T→C` by editing the complementary `A` on the reverse strand).

| Declared single-base change | Classical class | Next engineering step |
|---|---|---|
| `C→T` or `G→A` | Classical CBE direction | Check PAM availability, activity window, and bystander Cs (`baseevidence analyze-site`) |
| `A→G` or `T→C` | Classical ABE direction | Check PAM availability, activity window, and bystander As (`baseevidence analyze-site`) |
| Transversions (`A↔T`, `A↔C`, `T↔G`, `C↔G`) | Outside classical ABE/CBE | Evaluate Prime Editing (PE2/PE3/PEmax) or specialized transversion editors (CGBE/AYBEv3). `basehub analyze-site` models AYBEv3 with window-position product roles (`A>C` primary at 7–8, `A>T` secondary, `A>G` residual) and keeps Prime Editing rank 1 for `HBB` `A>T`; AYBE purity/indel values are secondary/abstract-level evidence |
| Identical bases | No sequence change | No edit required |

Examples: nonsense-codon conversions such as `CAG→TAG` or `CGA→TGA` fall in the
classical CBE/ABE transition classes, whereas `AAA→TAA` requires an `A→T`
transversion (prime editing, or AYBEv3 with `A>T` as a **secondary** product
rather than a clean primary route). Indels fall outside single-base substitution
classification and require prime editing or recombinase/nuclease strategies.

---

## 2. Monogenic Disease vs. Distributed Somatic Aging

A core technical distinction across this catalog is **single-locus monogenic
repair** versus **distributed mosaic somatic mutation accumulation**:

- **Monogenic precedents** (`COL7A1`/RDEB, `KCNJ13`/LCA16, `LMNA`/Hutchinson–Gilford
  progeria mice, `Hpd`/HTI bypass, `CPS1` infant case, `PCSK9` phase 1 liver
  trials, `HBG1/HBG2` ex vivo sickle-cell trials) target **one defined locus**
  in a defined cell population or organ.
- **Ordinary aging** produces heterogeneous, mosaic, cell-by-cell somatic
  mutations across tissues. Two `human_cohort` cards in this catalog quantify
  that baseline observationally:
  - Age-related clonal hematopoiesis (Jaiswal et al., 2014; 17,182-person cohort;
    `DNMT3A`, `TET2`, `ASXL1` driver clones).
  - Adult stem-cell somatic mutation accumulation of ~40 novel mutations per
    year across donors aged 3–87 (Blokzijl et al., 2016).

Because each aged cell carries a different set of accumulated mutations,
progeria-model `LMNA` rescue does **not** directly extrapolate to reversing
ordinary mosaic aging by locus-by-locus DNA base editing. In regenerative and
geroscience work, base/prime/epigenetic editing is far better matched to
**high-leverage shared pathway targets** (e.g., lipid/cardiovascular loci like
`PCSK9`), **ex vivo engineered replacement cells/grafts**, or **programmable
epigenetic/transcriptional modulation (CRISPRa/CRISPRi)**. See
[`../applications/regenerative-medicine-and-aging.md`](../applications/regenerative-medicine-and-aging.md).

---

## 3. Cancer Models

Tumors are typically multi-lesional and clonally heterogeneous. The two 2026
cancer-related cards in this catalog (`cancer-be-screens-2026` and
`car-t-pik3cd-2026`) use base editors as **functional-genomics screening tools**
and for **ex vivo CAR-T allelic engineering** (`PIK3CD` enhancement of T-cell
potency in xenografts), rather than direct in vivo correction of somatic tumor
driver mutations in patients.

---

## 4. Pigmentation and Appearance Traits

Human eye, hair, and skin pigmentation is predominantly polygenic (see indexed
reviews in [`../data/pigmentation_metadata_receipt.json`](../data/pigmentation_metadata_receipt.json):
[Manga & Loftus, 2025](https://pmc.ncbi.nlm.nih.gov/articles/PMC12233148/) and
[Bose et al., 2026](https://pmc.ncbi.nlm.nih.gov/articles/PMC13446898/)), though
major-effect regulatory variants exist (notably `HERC2` `rs12913832` for blue vs
brown iris pigmentation).

The catalog includes two pigmentation editing precedents:
- `tyr-ipsc-correction-2025`: in vitro correction of the albinism-associated
  `TYR c.1205G>A` variant in patient-derived iPSCs (the `A→G` correction direction
  is in the classical ABE class; the paper used CRISPR-Cas9).
- `rice-seedcoat-cbe-2021`: agricultural CBE methods for rice seed-coat color.

For reversible cosmetic applications (such as bidirectional iris-color change in
`reversible-iris-color-change`), the central technical trade-off is
**permanence and spatial uniformity**: a DNA base edit permanently alters only
the reached subset of melanocytes (risking patchy/sectoral mosaicism and
preventing easy washout), whereas reversible CRISPRi, RNA editing (ADAR), or
pharmacological tyrosinase inhibition leave genomic DNA unchanged. See
[`../applications/iris-color-change.md`](../applications/iris-color-change.md).

---

## 5. Evidence-Stage Map Across the Catalog

| Evidence stage | Cataloged studies | Key technical boundary |
|---|---|---|
| **Cultured human cells** | CBE 2016, ABE 2017, RNA off-targets 2019, Prime 2019, CBE fidelity 2020, `COL7A1` 2022, `TYR` iPSC 2025 | Establishes chemistry, window precision, and cell-level rescue; does not establish in vivo delivery or organ durability |
| **Animal models** | Progeria 2021, `KCNJ13` retina 2023, `ABE8e-Y149V` 2026, cancer BE screens 2026, CAR-T `PIK3CD` 2026, `PCSK9` primates/macaques 2021 | Demonstrates localized or organ-tropic in vivo editing and model-specific rescue; species/delivery differences remain |
| **Single human case** | `CPS1` infant 2025 | First bespoke in vivo liver base-editing clinical case (7-week initial follow-up) |
| **Human clinical trials** | `VERVE-102` (`PCSK9`, n=35), `YOLT-101` (`PCSK9`, n=6), `BEACON` (`HBG1/HBG2` ex vivo CD34⁺, n=31) | Demonstrates durable human biomarker/clinical-intermediate responses in liver LNP and ex vivo HSPC contexts; multi-year safety and extrahepatic in vivo reach remain open |
| **Observational human cohorts** | Clonal hematopoiesis 2014; adult stem-cell mutations 2016 | Quantifies natural mosaic aging burden; observational baseline only |
| **Crop plants** | Zong 2017 CBE crops; Jin 2019 rice WGS off-targets; Tra 2021 seed-coat color | Demonstrates agricultural base editing and plant WGS off-target profiling |

---

## 6. Software Scope

- **`baseevidence analyze-site`** — inspect a DNA sequence, target coordinate, and desired base change for candidate PAMs (`NGG`, `NGN`, `NNGRRT`), editing windows, bystander bases, and optional codon impact.
- **`baseevidence change-class` / `correction-class` / `audit-variant-batch`** — classify transition vs transversion directions and audit declared variant batches.
- **`basehub design-oligos`** — turn a selected candidate into sgRNA / pegRNA / epegRNA / twinPE part orders, synthetic guide RNA, or amplicon primers (nine-column CRLF order CSV, JSON, TSV/CLI in the browser). `basehub analyze-prime` / `analyze-twinpe` also report PBS RNA:DNA and overlap DNA:DNA Tm with their salt basis; the two chemistries are not interchangeable (DNA:DNA PBS estimates run ≈5 °C high).
- **`baseevidence audit-studies` / `audit-outcomes` / `audit-coverage` / `audit-count-coverage` / `verify-receipts`** — inspect study stage distributions, cell-level denominators, outcome domains, and SHA-256 literature receipts.

See [`../METHODS.md`](../METHODS.md) for the exact SantaLucia/Sugimoto Tm models,
the AYBEv3 prior/secondary-evidence boundary, and the login-gated
[Addgene sequence access and refresh runbook](../docs/ADDGENE_ACCESS.md) used
by the vector profile checks. Order files are in-silico design text only.

---

## 7. Correction Scope Does Not Supply Reproductive or Descendant Evidence

Monogenic correction, somatic aging/function, exposure, immune, chromatin,
clonal, pigmentation, cosmetic, and bioprinting scopes do not establish
reproductive, pregnancy, birth, descendant, or heritable outcomes. The separate
[`../docs/REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL.md`](../docs/REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL.md)
guide accounts eight human/animal domains from parental fertility and germline
lineage through offspring development and multigenerational reproduction. It
requires typed lifecycle records, F0 founding exposure and F1+ origins, direct
QC, independent connected components, exact schedules/common completers, and
conserved attrition; two independent clusters are a completeness floor, not
power.

Genotype, PGT, editing, or transmission is not development or heritable safety;
gonadal exposure, hormones, and gametes are not fertility; and artificial-womb
or embryo-culture support survival is not birth, offspring health, complete
ectogenesis, equivalent gestation, human pregnancy readiness, or clinical use.
The committed demo is visibly **SYNTHETIC TEST-ONLY animal**, empty/failing/
`not_assessed`. Maximum research status is exactly
`eligible_for_scoped_human_review`; every biological/clinical/readiness flag
remains false. Cosmetic and bioprinting claims are unchanged.

---

## 8. Plant Correction Scope Extends Through Native Lifecycle Outcomes

A corrected plant sequence or regenerated edited event is not, by itself, an
established plant, stable phenotype, fertile line, clonal-cycle record, sexual
transmission record, or multigenerational outcome. The additive
[`../docs/PLANT_REGENERATION_GENERATIONAL_EMPIRICAL.md`](../docs/PLANT_REGENERATION_GENERATIONAL_EMPIRICAL.md)
guide accounts these scopes separately with input schema
`baseevidence-plant-regeneration-generational-empirical-input/1`, output schema
`baseevidence-plant-regeneration-generational-empirical/1`, and analysis kind
`offline_deterministic_plant_regeneration_generational_independent_unit_evidence_accounting`.

```sh
basehub assess-plant-regeneration-generational-evidence --dataset examples/plant_regeneration_generational_empirical_demo.json [--out <PATH>]
basehub compose-safety-evidence-ledger --request examples/cross_model_safety_ledger/request_plant_regeneration_generational.json [--out <PATH>]
```

Seven exact `plant_regeneration_generational_empirical.` domains span native
regeneration pathways; rooting/acclimatization/establishment; somaclonal genomic/
epigenomic instability; whole-plant phenotype/function; reproduction/fertility;
clonal propagation/cycle stability; and sexual/apomictic generational outcomes.
Direct organogenesis and direct somatic embryogenesis cannot be relabeled as
callus-mediated, and in-planta delivery remains distinct from regeneration
pathway identity. Typed lifecycle/lineage, native conserved transitions,
per-scope controls/QC/provenance, destructive sampling, viable off-types and
null segregants remain in view.

Independent process clusters, not molecular event count, determine completeness;
two connected components per exact scope is a floor, not power. Whole-line D3
requires sector/homeolog/haplotype/dosage resolution, while ongoing editor/
vector integration/expression requires repeated direct measurements. Self,
reciprocal, and fertile-reference controls require native functional evidence.
Autonomous apomixis is not a sexual generation; T1 detection is not T2+
descendant reproduction; populated-domain N/A declarations fail closed.

The demo is visibly synthetic, empty/failing/`not_assessed`, and maximum `none`.
Composed research is `blocked_missing`, and biological/clinical remains
`blocked_biological_or_clinical_nonclaim`. Even complete measured-looking custom
records permit only `eligible_for_scoped_human_review`, never biological
validation, agronomic/field efficacy, ecological/heritable or food/feed safety,
cultivar/commercial/environmental-release readiness, human clinical safety/
efficacy/readiness, lifespan/rejuvenation, or authorization. Plant phenotype is
not field efficacy. Wave 21 exposure/persistence/release, Wave 23 human/animal
reproduction, field/multi-season performance, environmental release, and food/
feed assessment remain separate with no composite score or human aging transfer.

The existing plant catalog records remain abstract-only; no missing denominator
is converted to zero or an inferred outcome. The guide's source map retains the
shared-founder/four-off-target, tissue-culture-direct-embryogenesis, wheat
correction, online-first metadata, Arabidopsis-specific, diploid-potato mosaic,
rice generational-persistence, apomixis, in-planta germline, and functional-
fertilization boundaries solely as gate rationale. It also records exact selector
and resource limits and deterministic replay/no-clobber pins. After final
remediation, `uvx ruff check src tests scripts` passed; full discovery and
`verify_hub.py` each reported **1,209 tests OK** in **1167.041s** and
**1152.387s**, respectively, including native **116/116**, plant ledger
**17/17**, and full ledger **134/134**, with **20 receipts**, **13 modalities**,
**2 vectors**, and web bundle OK in hub verification. Independent seed-0/1
replay, exact pins, no-clobber, all 19 prior artifact/request plus 7 prior
composed hashes, and no-plant vocabulary checks passed. The 21-path secrets
review found only the descriptive `ANALYSIS_KIND` false positive and no
credentials. This section is agent-run research accounting only, not wet-lab
work or owner independent review.
