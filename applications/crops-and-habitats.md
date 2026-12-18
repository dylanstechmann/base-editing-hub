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
