# Base Editing & CRISPR for Balding and Hair Follicle Regeneration

**Sibling repository:** [`anagen`](https://github.com/dylanstechmann/anagen)
**Core sibling focus:** Hair follicle (and tooth) mini-organ atlas, androgenetic alopecia (AGA) biology, Norwood VI–VII miniaturization/dropout limits, and de novo follicle neogenesis (`throughput × take × patterning × maturation × cycling`).

---

## 1. Two Very Different Biology Problems

Applying CRISPR / base editing to hair loss depends sharply on whether viable miniaturized follicles still exist:

1. **Preserving / reviving existing miniaturized follicles (early–mid AGA):**
   Here the target cells — **dermal papilla (DP) cells** and **hair follicle stem cells (HFSCs)** in the bulge — are still present, so modulating local androgen sensitivity or Wnt/BMP signaling could theoretically arrest miniaturization or prolong anagen.
2. **Regrowing hair on a completely bald or scarred scalp (Norwood VI–VII / neogenesis):**
   Where terminal follicles have fibrosed or dropped out, editing a single gene in situ cannot assemble a new 3D multi-lineage mini-organ. Here, CRISPR / base / epigenetic editing is most relevant **ex vivo** — engineering expanded autologous DP cells, epithelial progenitors, or iPSC-derived follicular organoids before grafting or bioprinting.

---

## 2. Candidate Pathways & Modality Comparison

| Target / Pathway | Role in Hair Follicle Biology | Relevant Editing Modality | Key Trade-offs |
|---|---|---|---|
| **`AR` (Androgen Receptor)** in dermal papilla | Mediates DHT-induced DP miniaturization and downstream `DKK1`/`TGF-β` paracrine inhibition | Local **CRISPRi / RNA editing / siRNA** (reversible) or **ex vivo CBE/ABE** splice/stop knockout in grafted DP cells | Systemic `AR` loss is undesirable; localized knockdown/editing in DP cells avoids systemic endocrine side effects if delivery stays strictly local |
| **`SRD5A2`** (5α-reductase type 2) | Converts testosterone to DHT locally in scalp follicles | Transient **RNA knockdown / CRISPRi** or localized base-edited disruption | Pharmacological inhibitors (finasteride/dutasteride) already exist; genetic approaches only win if they deliver durable local suppression with lower systemic exposure |
| **Wnt inhibitors (`DKK1`, `SFRP1`, `CXXC5`)** | Suppress Wnt/β-catenin signaling required for anagen entry and DP trichogenicity | **CRISPRi / base-edited knockout** (repressing inhibitors) or **CRISPRa** on Wnt/Lef1 cues | Chronic over-activation of Wnt/β-catenin carries hyperplasia/pilomatricoma risk — favoring **reversible/transient** CRISPRi/a or tightly bounded ex vivo conditioning over permanent constitutive activation |
| **`PTGDS` / `GPR44` (PGD₂ pathway)** | Elevated PGD₂ in balding scalp inhibits hair growth | Transient **CRISPRi / RNA editing** or small-molecule antagonism | Secondary pathway compared to androgen/Wnt axes; functional magnitude in humans remains under study |
| **DP trichogenicity / culture-loss genes** (ex vivo expansion) | Human DP cells rapidly lose hair-inductive capacity in 2D passaging | **Ex vivo CRISPRa / epigenetic editing** (transient transcriptional reprogramming during 3D spheroid / germ assembly) | Directly attacks a bottleneck in `anagen`'s **Regenerate** track without needing in vivo skin delivery |

---

## 3. Why Ex Vivo Follicle Engineering Fits Base/CRISPR Editing Better Than Topical In Vivo Delivery

- **In vivo scalp delivery bottleneck:** Terminal human hair bulbs sit ~3–4 mm deep in the dermis/subcutis beneath an intact stratum corneum and follicular sheath. Large Cas9/base-editor mRNAs (~4.5–5 kb) in LNPs or RNPs do not passively diffuse to the dermal papilla from simple topicals; in vivo delivery requires intradermal microinjection, dissolving microneedles, or targeted viral/eVLP vectors, with steep spatial falloff (`reached_cells / target_cells` denominator!).
- **Ex vivo workflow advantages (for `anagen` + `bioprinting-workbench`):**
  1. Expanded patient DP cells / keratinocytes / iPSC-derived follicular progenitors can be edited via transient **electroporation (RNP or mRNA)** with high efficiency and short editor half-life (minimizing off-targets).
  2. Edited cells can be screened *before* implantation for intended-only edit coverage, karyotype stability, and off-target profiles.
  3. Directly complements `anagen`'s five-term parity checklist: genetic engineering can improve **maturation/cycling** (e.g., DHT resistance in DP cells), while microfluidics / bioprinting handle **throughput, patterning, and vascular take**.

---

## 4. Relevant Catalog Benchmarks

- **`col7a1-rdeb-2022`** ([`../case-studies/COL7A1_REVIEW.md`](../case-studies/COL7A1_REVIEW.md)) & **`evlp-banskota-2022`** ([`../case-studies/EVLP_BANSKOTA_2022_REVIEW.md`](../case-studies/EVLP_BANSKOTA_2022_REVIEW.md)): Ex vivo `ABE8e` and v4 eVLP RNP editing of primary human skin fibroblasts achieved >95% correction and restored functional collagen VII in a 3D skin equivalent — a direct proof-of-concept for ex vivo dermal cell base editing prior to 3D construct assembly.
- **`abe8e-y149v-2026`** ([`../case-studies/ABE8E_Y149V_REVIEW.md`](../case-studies/ABE8E_Y149V_REVIEW.md)) & **`cbe-fidelity-2020`** ([`../case-studies/CBE_FIDELITY_REVIEW.md`](../case-studies/CBE_FIDELITY_REVIEW.md)): Highlight why engineered high-fidelity / narrowed-window editors matter if editing self-renewing stem cells (HFSCs) where clonal persistence amplifies any off-target mutations.

### Verified GRCh38 Benchmark Loci (`anagen` track)

```sh
basehub compare-panel --track anagen
basehub recommend-strategy --locus srd5a2-exon1-splice --tissue dermal_papilla_hair --require-reversible
basehub analyze-promoter --locus ar-promoter-tss --mode crispri
basehub analyze-promoter --locus dkk1-promoter-tss --mode crispri
basehub simulate-multiplex --loci 2 --efficiency 0.65 --purity 0.88 --confidence 0.95
```

---

## 5. Immune-Pathology, Graft, and Cosmetic Evidence Boundary

`basehub assess-immune-pathology-evidence --dataset
examples/immune_pathology_empirical_demo.json` is a separate declared-record
human/animal accounting command for acute reactogenicity, antigen-specific
humoral and cellular/graft immunity, hematologic/lymphoid injury, immune-mediated
organ pathology, and post-cessation resolution/rechallenge. It is not a hair
growth, follicle neogenesis, pigmentation, exposure, or rejuvenation model. Its
demo is **SYNTHETIC TEST-ONLY animal, empty/failing/`not_assessed`, and not
biological evidence**.

For follicular organoids, DP/HFSC constructs, and other cell/tissue grafts,
ex-vivo cytolysis, polyclonal stimulation, bulk cytokines, editing efficiency,
and construct maturation cannot establish in-vivo alloreactivity, clinical or
functional graft rejection, immune-mediated graft pathology, or allograft
acceptance. Applicable graft reports require native graft antigen and
unmodified-graft comparator scope, direct graft-specific cellular/rejection/
function/pathology records, independent-organism cohorts, matched controls,
and exact D6 mirrors. The separate `basehub compose-safety-evidence-ledger
--request examples/cross_model_safety_ledger/request_immune_pathology.json`
adapter retains those native boundaries and never turns selector coverage into
a biological or clinical claim.

Hair color, visible appearance, melanocyte/melanin state, and post-withdrawal
pigmentation durability remain in
[`../docs/PIGMENTATION_EMPIRICAL.md`](../docs/PIGMENTATION_EMPIRICAL.md);
ocular/skin pigmentation and iris-specific durability boundaries are also
explained in [`iris-color-change.md`](iris-color-change.md). Immune D5
`ocular_skin_immune_injury` is not skin or hair pigmentation evidence, and D6
resolution/rechallenge is not cosmetic or pigmentation durability. Exposure or
persistence is not a host immune response, and immune competence is not immune
pathology.

Neither native review eligibility nor ledger composition establishes **hair or
cosmetic efficacy, follicle regeneration, pigmentation change, safety,
tolerability, immunological inertness, graft acceptance, durable function,
clinical readiness, or intervention authorization**. See
[`../docs/IMMUNE_PATHOLOGY_EMPIRICAL.md`](../docs/IMMUNE_PATHOLOGY_EMPIRICAL.md)
for the exact six-domain, cohort, output, selector, and nonclaim contract.

## 6. Delivery-Cell Coverage Prerequisite (Wave 29)

`basehub assess-delivery-coverage-evidence --dataset examples/delivery_cell_coverage_empirical_demo.json [--out <PATH>]`
adds a separate six-domain declared-record prerequisite D1–D6 for target
population/sampling/scope binding, direct target-cell reach, diploid
cell-resolved intended edit, exclusive intended-only target partition,
regional/spatial mosaicism, and longitudinal/redosing/withdrawal/turnover
durability. Animal, human observational/interventional, and ex-vivo modified-
cell product branches stay separate; for ex-vivo grafts the D1–D4 modified-
product chain and D5–D6 post-administration recipient chain cannot substitute
for each other; multiplex fails closed pending per-locus joint evidence; no
plant/crop scope or cross-species transfer is added; independent-unit/donor/lot
clustering and the two-unit/two-component floor are completeness, not power.
Baseline ITT denominators, below-LOD vs observed-zero, direct cell/nucleus
genotype vs bulk VAF, per-arm×stratum controls/regions/times, unresolved
regions, and longitudinal denominators/clocks fail closed. The demo and ledger
request are SYNTHETIC TEST-ONLY empty/failing controls; maximum claim is exactly
`eligible_for_scoped_human_review` (otherwise `none`), establishing no hair
growth, follicle regeneration, graft acceptance, safety, cosmetic benefit,
clinical readiness, anti-aging, human translation, or commercialization claim.
See [`../docs/DELIVERY_CELL_COVERAGE_EMPIRICAL.md`](../docs/DELIVERY_CELL_COVERAGE_EMPIRICAL.md)
and [`../docs/CROSS_MODEL_SAFETY_LEDGER.md`](../docs/CROSS_MODEL_SAFETY_LEDGER.md).
