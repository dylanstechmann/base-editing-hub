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

## 3. Clean Separation From Habitat Engineering Models

In `rural-florida-agriculture` and `habitat-resource-sandbox`:
- Crop genetics (e.g., compact canopy height, heat/humidity tolerance during a Florida storm outage, or elevated harvest index in a lunar/Martian grow rack) affects **agronomic trait parameters**, **not** conservation of mass, energy, or oxygen stoichiometry.
- Use `baseevidence audit-plant-agriculture` and `baseevidence audit-plant-addendum` to inspect plant-stage evidence denominators without conflating proof-of-concept sequence conversion with validated multi-season field or closed-loop ECLSS yield.
