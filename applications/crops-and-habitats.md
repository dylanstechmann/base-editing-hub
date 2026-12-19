# Base Editing for Crops and Controlled-Environment Habitats

**Sibling repositories:**
- [`rural-florida-agriculture`](https://github.com/dylanstechmann/rural-florida-agriculture) (storm resilience, microgrid battery sizing, 30-day hydroponic nutrient ledger)
- [`habitat-resource-sandbox`](https://github.com/dylanstechmann/habitat-resource-sandbox) (closed-loop ECLSS, power/water/O₂ budgets across terrestrial and off-world sites)

---

## 1. Why Plant Base Editing Is Further Along Than Most In Vivo Human Editing

Crop plants bypass many of the clinical and systemic-delivery barriers of human somatic therapy:
- Edited cells (protoplasts, callus, or meristematic explants) are regenerated into whole clonal plants and screened via whole-genome sequencing before propagation.
- Single-base transition edits (CBE/ABE) can introduce herbicide tolerance, dwarf/compact architecture for vertical hydroponic racks, altered flowering time, heat/salinity/drought stress alleles, or grain/nutrient traits **without introducing foreign transgenes** in the final segregated line.

---

## 2. Cataloged Plant Studies & Errata

This hub commits three primary plant base-editing cards in [`../data/studies.json`](../data/studies.json) plus an additive errata/boundary record in [`../data/plant_addendum.json`](../data/plant_addendum.json):

| Study ID | Summary | Key Technical Lesson |
|---|---|---|
| `plant-cbe-2017` (Zong et al., *Nat Biotechnol* 2017) | Targeted `C→T` base editing in protoplasts and regenerated rice, wheat, and maize | Proved classical CBE works across major cereal crops; linked 2025 author correction (`PMID 40275090`) is tracked in `data/plant_addendum.json` |
| `plant-cbe-offtargets-2019` (Jin et al., *Science* 2019) | Whole-genome sequencing of base-edited rice plants | Revealed substantial genome-wide Cas-independent `C→T` off-target SNVs with early `BE3`/`HF1-BE3` (even without sgRNA), whereas **ABE** showed near-background SNV rates — motivating engineered high-fidelity CBEs (`CBE_FIDELITY_REVIEW.md`) |
| `rice-seedcoat-cbe-2021` (Tra et al., 2021) | Cytidine base-editing methods for grain-size and seed-coat-color loci | Example of phenotype-level trait editing in crop lines |

---

## 3. Verified Rice (`IRGSP-1.0`) Crop Benchmark Loci & Habitat Model Separation

Two Ensembl Plants `Oryza sativa` (`IRGSP-1.0`) loci are committed in [`../data/loci.json`](../data/loci.json) with SHA-256 provenance receipts (`data/loci_provenance.json`):
- **`osals-p171-cbe`** (`OsALS` / `Os02g0510200`, `chr2:18236630`, `Pro171`, `C→T` CBE) — herbicide-resistance missense benchmark in cereal base editing.
- **`ossd1-exon1-splice`** (`OsSD1` / `GA20ox2` / `Os01g0883800`, `chr1:38383024`, exon-1 splice donor `GT`, `A→G` ABE) — Green Revolution semi-dwarf / compact canopy architecture benchmark for vertical hydroponic racks and closed-loop grow chambers.

```sh
basehub compare-panel --track rural-florida-agriculture
basehub recommend-strategy --locus osals-p171-cbe --tissue plant_protoplast
basehub analyze-site --locus osals-p171-cbe
basehub analyze-site --locus ossd1-exon1-splice
basehub compare-delivery --modality cbe --tissue plant_protoplast
```

In `rural-florida-agriculture` and `habitat-resource-sandbox`:
- Crop genetics (e.g., compact canopy height, heat/humidity tolerance during a Florida storm outage, or elevated harvest index in a lunar/Martian grow rack) affects **agronomic trait parameters**, **not** conservation of mass, energy, or oxygen stoichiometry.
- Use `baseevidence audit-plant-agriculture` and `baseevidence audit-plant-addendum` to inspect plant-stage evidence denominators without conflating proof-of-concept sequence conversion with validated multi-season field or closed-loop ECLSS yield.

---

## 4. Plant Exposure and Environmental-Release Accounting Boundary

`basehub assess-organismal-exposure-evidence` has a distinct plant branch for whole-organism burden, non-target-tissue biodistribution, and soil, water, pollen, or other environmental release, with model-specific matrices, native units/bounds, matrix-bound QC, numeric recovery, and complete/incomplete mass-balance accounting. Human/animal systemic matrices and excreta/shedding roles do not transfer to plants, and plant exposure/release records do not establish human or animal exposure roles. Positive release is neither ecological safety nor harm, and no agronomic field efficacy, ecological safety, or environmental-release authorization is inferred.

```sh
# SYNTHETIC animal failing/not_assessed demo; not crop, habitat, or biological evidence.
basehub assess-organismal-exposure-evidence \
  --dataset examples/organismal_exposure_empirical_demo.json

# Separate byte-pinned composition; private native revalidation, not a simulator or assessor run.
basehub compose-safety-evidence-ledger \
  --request examples/cross_model_safety_ledger/request_organismal_exposure.json
```

The tool inventories declared records only: it does not fit PK/AUC/half-life/clearance/risk models, authenticate provenance, create crop/habitat evidence, or pool species, routes, analytes, matrices, generations, arms, or strata. Even a custom complete measured-looking plant report is limited to `eligible_for_scoped_human_review`; it does not establish field performance, habitat safety, or release readiness. See [`../docs/ORGANISMAL_EXPOSURE_EMPIRICAL.md`](../docs/ORGANISMAL_EXPOSURE_EMPIRICAL.md).

---

## 5. Plant Regeneration, Clonal Cycles, and Generational Evidence

The additive Wave 24 contract,
[`../docs/PLANT_REGENERATION_GENERATIONAL_EMPIRICAL.md`](../docs/PLANT_REGENERATION_GENERATIONAL_EMPIRICAL.md),
is offline deterministic declared-record accounting, not a crop protocol,
regeneration simulator, or biological validator. Its public commands are:

```sh
basehub assess-plant-regeneration-generational-evidence --dataset examples/plant_regeneration_generational_empirical_demo.json [--out <PATH>]
basehub compose-safety-evidence-ledger --request examples/cross_model_safety_ledger/request_plant_regeneration_generational.json [--out <PATH>]
```

It accepts `baseevidence-plant-regeneration-generational-empirical-input/1`, emits
`baseevidence-plant-regeneration-generational-empirical/1`, and uses analysis
kind `offline_deterministic_plant_regeneration_generational_independent_unit_evidence_accounting`.
Seven exact native domains cover explant/callus/regeneration; plantlet rooting/
acclimatization/establishment; somaclonal genomic/epigenomic instability;
regenerated-plant phenotype/function; reproductive development/fertility;
clonal propagation/cycle stability; and sexual transmission/generational
outcomes, all under the `plant_regeneration_generational_empirical.` prefix.

Direct organogenesis and direct somatic embryogenesis cannot acquire fictitious
callus or vessel ancestry; in-planta, in-vitro, and ex-vitro delivery routes stay
explicit. Typed lifecycle/lineage records, conserved native transitions,
per-scope controls/QC/provenance, destructive sampling, viable off-types,
polyploid homeolog/haplotype/dosage/sector resolution, ongoing editor/vector
integration/expression, and self/reciprocal/fertile-reference controls fail
closed. Independent process components are distinct from molecular event IDs:
shared donors, founding lines, seed families, and culture/delivery/library/
sequencing processes cannot inflate `n`. Two components per exact requirement/
scope is a completeness floor, never power. Autonomous apomictic cycles are not
sexual generations, T1 detection is not T2+ descendant reproduction, and
populated domains cannot be erased by N/A labels.

The committed demo is **10,873 bytes of visibly synthetic, empty, failing,
`not_assessed` software input**, not plant evidence. Its native maximum claim is
`none`; composed research is `blocked_missing`, and biological/clinical is
`blocked_biological_or_clinical_nonclaim`. Even complete measured-looking custom
records permit at most `eligible_for_scoped_human_review`. Biological validation,
agronomic/field efficacy, ecological/heritable safety, food/feed safety,
cultivar/commercial/environmental-release readiness, human clinical safety/
efficacy/readiness, lifespan/rejuvenation, and authorization remain false or
unsupported.

Wave 21 retains plant exposure/persistence/environmental release in section 4;
Wave 23 remains human/animal reproductive accounting. Plant phenotype is not
field efficacy. Field and multi-season performance, environmental release,
food/feed assessment, ecological/heritable safety, and cultivar/commercial
readiness require separate evidence and are not collapsed into a composite score
or transferred to human aging.

The existing `plant-cbe-2017`, `plant-cbe-offtargets-2019`, and
`rice-seedcoat-cbe-2021` catalog entries remain **abstract-only indexed
metadata** in `data/plant_addendum.json`; no null denominator or outcome may be
inferred from them. The new guide's source-rationale map also keeps the following
boundaries explicit: PMC7401131/DOI `10.1104/pp.19.01194` is a secondary review;
PMC6587709/DOI `10.1111/pbi.13020` has shared-founder T1 and four confirmed
off-targets, not zero; DOI `10.3389/fpls.2022.883847` is tissue-culture direct
somatic embryogenesis with selection escapes/`MR` infertility, not in-planta
editing; wheat DOI `10.1186/s13007-019-0503-z` must be read with correction DOI
`10.1186/s13007-019-0540-7` rather than reproducing superseded protocol values;
DOI `10.1007/s00299-026-04057-4` is an online-first review with conflicting
2026/2027 metadata; DOI `10.1371/journal.pgen.1010479` is Arabidopsis organ/
factor-specific epigenetic persistence, not CRISPR/crop proof; PMC11628256/DOI
`10.3389/fpls.2024.1496861` is diploid potato with mosaic/ongoing editing, not
commercial tetraploid stability; and rice DOI `10.7554/eLife.00354` supports
sexual-generational epigenetic persistence, not a universal phenotype or rate.
Apomixis, in-planta germline, and functional-fertilization citations and their
limits are linked in the full guide. All sources provide gate rationale only,
never biological validation.

Current focused evidence is native independent semantic/security/release **GO,
116/116 tests**, plant-ledger independent functional audit **GO, 17/17 tests**,
**874/874 transition deletions** and **789/789 scope-role deletions blocked**, and
all **19 prior artifact/request + 7 prior composed pins preserved**. After final
remediation, `uvx ruff check src tests scripts` passed; full discovery reported
**1,209 tests OK in 1167.041s**, including native **116/116**, plant ledger
**17/17**, and full ledger **134/134**. `verify_hub.py` reported **1,209 tests OK
in 1152.387s**, with **20 receipts**, **13 modalities**, **2 vectors**, and web
bundle OK. Independent seed-0/1 native/composed replay was exact, with stdout=file
and no-clobber exit 2, empty stdout, and unchanged destinations. All 19 prior
artifact/request and 7 prior composed hashes remained unchanged under both seeds;
no-plant outputs lacked plant vocabulary. `git diff --check` was clean, and the
21-path secrets review found only the descriptive `ANALYSIS_KIND` false positive
with no credentials. Logs are in `/tmp/kilo/wave24-readonly-9YitH1sI/`. Exact
native/request/composed pins and replay/
no-clobber commands are in the guide and
[`../docs/CROSS_MODEL_SAFETY_LEDGER.md`](../docs/CROSS_MODEL_SAFETY_LEDGER.md).
This is agent-run research accounting only, with no wet-lab work or owner
independent review.
