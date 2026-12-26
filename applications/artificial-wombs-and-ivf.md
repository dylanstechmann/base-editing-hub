# Base Editing, Prime Editing, and Pre-Implantation / IVF Genetics

**Sibling repository:** [`artificial-womb-models`](https://github.com/dylanstechmann/artificial-womb-models)
**Core sibling focus:** Engineering and evidence mapping for complete ectogenesis (development from IVF through birth outside a human uterus, assuming upstream embryo cohorts are available).

*Technical literature synthesis covering published pre-implantation / embryo genome-editing research, off-target benchmarks, and how genetic selection compares with direct editing. Clinical heritable human germline editing is legally prohibited or restricted in most jurisdictions; this note documents the biological and engineering trade-offs objectively.*

---

## 1. Selection (PGT) vs. Direct Editing in an IVF Pipeline

When an upstream IVF workflow generates multiple embryos (as assumed in `artificial-womb-models`'s program plan), **pre-implantation genetic testing (PGT-M / PGT-A)** and **direct genome editing** have sharply different risk profiles:

| Strategy | When It Applies | Molecular Risk Profile | Main Engineering Bottleneck |
|---|---|---|---|
| **PGT-M / PGT-A Selection** (no editing) | Whenever at least one parent is heterozygous or embryos segregate desired/unaffected alleles (vast majority of monogenic disease risks) | **Zero** editor-induced DNA/RNA off-targets, bystanders, or editing mosaicism (only standard trophectoderm biopsy risk) | Number of mature oocytes/embryos available; cannot generate alleles absent from both parents or resolve double-homozygous carrier pairs |
| **Direct Zygote / Embryo Base or Prime Editing** | Theoretical cases where no unaffected embryo can be selected (e.g., homozygous autosomal-dominant parent, or both parents homozygous recessive for the same locus) | Avoids Cas9 DSB chromothripsis, **but** faces editing mosaicism, bystander edits, and Cas-independent SNVs | Post-zygotic cleavage timing (causing mosaic embryos), inability to WGS-verify the entire embryo destructively before gestation, and strict clinical/regulatory barriers |
| **Pre-Fertilization Progenitor / IVG Editing** (e.g., spermatogonial stem cells or iPSC-derived gametes — preclinical/early research) | Future/research concept separating editing + QC from fertilization | Allows **single-cell clonal expansion + whole-genome sequencing verification** before creating an embryo, eliminating mosaicism and unknown off-targets | Complete human in vitro gametogenesis (IVG) from iPSCs through meiosis to euploid functional gametes remains unestablished |

---

## 2. Why Published Embryo Research Moved Away From Cas9 Nucleases Toward Base & Prime Editors

Landmark studies on CRISPR-Cas9 nuclease cleavage in early human and mammalian embryos (e.g., Zuccaro et al., *Cell* 2020; Alanis-Lobato et al., *PNAS* 2021; Papathanasiou et al., *Nature* 2021) exposed severe failure modes of double-strand breaks (DSBs) during early embryonic cell cycles:

- **Chromosomal arm loss, segmental deletions, and chromothripsis** (shattering and chaotic reassembly of targeted chromosomes).
- **Unintended loss of heterozygosity (LOH)** via interhomolog repair or large deletions spanning kilobases to megabases, which standard short-amplicon PCR can completely miss.

**Base editors (ABE/CBE) and Prime Editors** avoid deliberate DSBs, substantially reducing gross chromosomal truncation in model embryo studies — which is why developmental-biology editing research shifted toward nickase-based editors.

---

## 3. Remaining Biological Hurdles Demonstrated in This Catalog

Even without double-strand breaks, embryo-stage base editing faces three hard technical constraints directly illustrated by studies in [`../data/studies.json`](../data/studies.json):

1. **Cas-independent whole-genome off-target SNVs (Embryo GOTI benchmark):**
   In the catalog's [`ABE8E_Y149V_REVIEW.md`](../case-studies/ABE8E_Y149V_REVIEW.md) (Sun et al., 2026), Genome-wide Off-target analysis by Two-cell embryo Injection (**GOTI**) in mice measured an average of **371 off-target SNVs per embryo** with hyperactive `ABE8e` versus **13 SNVs** in Cre controls. Engineering the narrowed-window `ABE8e-Y149V` variant sharply cut those embryo SNVs — demonstrating that deaminase fidelity is critical in early embryos where any induced mutation propagates into an entire lineage. (Similarly, Zuo et al., *Science* 2019 originally used GOTI to discover substantial Cas9-independent SNVs from early `BE3` cytosine base editors.)
2. **Embryonic mosaicism:**
   If editor mRNA/RNP remains active past the first S-phase / cleavage division, daughter blastomeres acquire different alleles (edited, unedited, or bystander-edited). A single trophectoderm biopsy cannot guarantee the inner cell mass carries an identical intended-only genotype.
3. **Bystander and RNA off-target effects:**
   Early embryos rely on maternal mRNA stores and tightly timed zygotic genome activation; high-activity deaminases with broad RNA editing (`rna-offtargets-2019`) or wide DNA bystander windows can perturb developmental timing even when the target base is corrected.

---

## 4. Relevance to `artificial-womb-models`

- Keep **ectogenesis hardware/physiology engineering** (`artificial-womb-models`) strictly modular and decoupled from upstream embryo genetics: the ectogenesis unit receives a viable embryo regardless of whether upstream genetics used standard IVF, PGT screening, or (in future/animal research models) edited progenitors.
- In comparative animal validation models (e.g., mouse/lamb/NHP ectogenesis research), `basehub recommend-strategy`, `basehub analyze-site`, `basehub analyze-prime`, `basehub analyze-twinpe`, and the catalog's [`ABE8E_Y149V_REVIEW.md`](../case-studies/ABE8E_Y149V_REVIEW.md), [`CGBE_YUAN_2021_REVIEW.md`](../case-studies/CGBE_YUAN_2021_REVIEW.md) (mouse embryo GOTI WGS + F0 `Tyr` mosaicism), [`PEMAX_CHEN_2021_REVIEW.md`](../case-studies/PEMAX_CHEN_2021_REVIEW.md), and [`TWINPE_ANZALONE_2022_REVIEW.md`](../case-studies/TWINPE_ANZALONE_2022_REVIEW.md) benchmarks document DSB-free off-target, mosaicism, and structural-variant bounds:
  ```sh
  basehub compare-panel --track artificial-womb-models
  basehub recommend-strategy --locus hbb-e6v-rs334 --tissue preimplantation_embryo
  basehub analyze-site --locus fgfr3-g380r-cgbe
  basehub analyze-prime --locus cftr-f508del-prime --epeg-motif tevopreQ1
  basehub analyze-twinpe --locus pah-r408w-prime --edit-start 55 --edit-end 65 --payload-preset bxb1_attb_38bp
  ```

---

## 5. Reproductive/Developmental Research Evidence Intake

[`../docs/REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL.md`](../docs/REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL.md)
adds an offline, human/animal declared-record accounting contract across eight
separate domains: parental fertility, germline lineage, mating/in-utero
pregnancy, ex-utero support, developmental attrition, birth/litter outcomes,
offspring development, and multigenerational reproduction. It preserves typed
parent/conceptus/support/offspring/generation lineages, F0 founding exposure and
F1+ origins, independent recipient/litter/rearing/device/culture components,
exact schedules/common completers, stage-transition conservation, and unknown,
destructive, and negative outcomes. Two independent clusters are only a
record-completeness floor, not statistical power.

```sh
basehub assess-reproductive-developmental-evidence \
  --dataset examples/reproductive_developmental_empirical_demo.json

basehub compose-safety-evidence-ledger \
  --request examples/cross_model_safety_ledger/request_reproductive_developmental.json
```

The committed demo is visibly **SYNTHETIC TEST-ONLY animal**, empty/failing/
`not_assessed`, and not biological evidence. This is **research evidence intake,
not an embryo-culture, artificial-womb, IVF, animal, or human protocol and not a
human intervention recommendation**. Gonadal exposure, hormones, and gametes do
not establish fertility; genotype, PGT, editing, or transmission does not
establish development or heritable safety; and support survival does not
establish birth, offspring health, complete ectogenesis, or equivalent
gestation. Artificial-womb and embryo-culture records remain research models
and never imply human pregnancy readiness or clinical use. There are no plant,
risk-estimate, cross-species/generation/stage/support pooling, or developmental-
age conversion claims. Maximum research status is exactly
`eligible_for_scoped_human_review`; every biological, clinical, ectogenesis,
gestational-equivalence, pregnancy-readiness, and authorization flag remains
false. Somatic aging/function/exposure/immune modules and bioprinting or cosmetic
applications do not substitute for these reproductive/descendant outcomes.

## 6. Delivery-Cell Coverage Prerequisite (Wave 29)

`basehub assess-delivery-coverage-evidence --dataset examples/delivery_cell_coverage_empirical_demo.json [--out <PATH>]`
is a separate six-domain declared-record prerequisite D1–D6 for target
population/sampling/scope binding, direct target-cell reach, diploid
cell-resolved intended edit, exclusive intended-only target partition,
regional/spatial mosaicism, and longitudinal/redosing/withdrawal/turnover
durability. Animal, human observational/interventional, and ex-vivo modified-
cell product branches stay separate; ex-vivo product and recipient chains are
distinct; multiplex fails closed pending per-locus joint evidence; no plant/crop
scope or cross-species transfer is added; independent-unit/donor/lot clustering
and the two-unit/two-component floor are completeness, not power. Baseline ITT
denominators, below-LOD vs observed-zero, direct cell/nucleus genotype vs bulk
VAF, per-arm×stratum controls/regions/times, unresolved regions, and
longitudinal denominators/clocks fail closed. The demo and ledger request are
SYNTHETIC TEST-ONLY empty/failing controls; maximum claim is exactly
`eligible_for_scoped_human_review` (otherwise `none`), establishing no embryo,
gestation, fertility, pregnancy, birth, ectogenesis, safety, efficacy, clinical
readiness, anti-aging, human translation, or commercialization claim. Somatic
delivery/cell-coverage evidence does not substitute for reproductive/
developmental outcomes. See [`../docs/DELIVERY_CELL_COVERAGE_EMPIRICAL.md`](../docs/DELIVERY_CELL_COVERAGE_EMPIRICAL.md)
and [`../docs/CROSS_MODEL_SAFETY_LEDGER.md`](../docs/CROSS_MODEL_SAFETY_LEDGER.md).
