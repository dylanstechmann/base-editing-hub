# Base Editing Hub

> **Repository name:** `base-editing-hub` (forked and refocused on 2026-12-06 from `base-editing-evidence`). Versioned schema IDs, SHA-256 provenance receipts, cross-repository settlement contracts (`settlement-001`..`settlement-007`), and the `baseevidence` CLI/package entry point intentionally keep their legacy `base-editing-evidence` / `baseevidence` identifiers so pinned digests and sibling checks remain intact.

A general reference hub, interactive browser workbench, and pure-Python computational toolkit for **CRISPR DNA base editing (ABE, CBE, OPTI-CGBE, de novo iSTOP/splice knockout scanning), prime editing (`epegRNA` + silent PAM/MMR helpers + paired-flap `twinPE`/Bxb1 `attB`), epigenetic/transcriptional editing (CRISPRi/CRISPRa), RNA base editing (ADAR), unified & batch target strategy triage, diploid mosaicism & multiplex modeling, and evidence-scope auditing**.

**Interactive Web Explorer (GitHub Pages, zero runtime dependencies):** [https://dylanstechmann.github.io/base-editing-hub/](https://dylanstechmann.github.io/base-editing-hub/) · or serve locally via `python3 -m http.server 8791 --bind 127.0.0.1 --directory docs`.

This is a personal hobby and learning project developed with substantial AI coding, literature-search, and synthesis assistance. Primary papers, Ensembl GRCh38 and rice IRGSP-1.0 reference sequences, datasets, and tools are credited throughout; agent-compiled reviews and in-silico analyses are distinct from owner wet-lab experiments or clinical validation.

---

## Repository Map

| Directory / File | Purpose |
|---|---|
| [`docs/index.html`](docs/index.html) | Zero-dependency interactive web workbench (5 tabs: GRCh38 + IRGSP-1.0 Sequence & Editor Workbench with `+/-` coding-strand translation, `OPTI-CGBE` motif rules, De Novo Knockout Scanner (`iSTOP` + splice-KO), `epegRNA` + silent PAM/MMR helpers, paired-flap `twinPE` / Bxb1 `attB` designer, ADAR `A–G` bystander shielding, live Unified Strategy Triage, MIT off-target scoring & CSV/JSON exports; Cargo/Tissue Delivery Comparator & Modality Matrix; Delivery / 100-Cell Mosaicism & Multiplex Graft Simulator; 23+10 Study Evidence Catalog with 14 direct Full-Text Review links & CSV export; and Sibling Applications + 24-Locus Panel + Batch Multi-Target Triage Runner) with automated Python↔JS parity ([`docs/engine.js`](docs/engine.js)) |
| [`reference/`](reference/) | Field-level guides: [editing modalities & delivery platforms](reference/editing-modalities.md) (CBE, ABE, prime, CRISPRi/a, ADAR RNA, LNP/AAV/eVLP), [sequence mechanics](reference/window-pam-bystanders.md) (PAMs, editing windows, bystanders, off-targets, cell denominators), and [correction-direction scope](reference/correction-scope.md) |
| [`applications/`](applications/) | Cross-repository application guides connecting base/CRISPR/RNA editing to sibling projects: [iris color change](applications/iris-color-change.md), [balding & hair follicles](applications/balding-and-hair-follicles.md), [regenerative medicine & aging](applications/regenerative-medicine-and-aging.md), [artificial wombs & IVF](applications/artificial-wombs-and-ivf.md), and [crops & controlled habitats](applications/crops-and-habitats.md) |
| [`case-studies/`](case-studies/README.md) | Fourteen open-access full-text literature reviews (`CBE/ABE/Prime`, `CBE fidelity`, `ABE8e-Y149V`, `epegRNAs` Nelson 2022, `PE4/PE5/PEmax` Chen 2021, `OPTI-CGBE` Yuan 2021, `twinPE/Bxb1` Anzalone 2022, `multiplex T-cell BE` Webber 2019, `eVLPs` Banskota 2022, `COL7A1`, `KCNJ13`, `LMNA` progeria, `PCSK9` macaques, `CAR-T PIK3CD`) |
| [`EDITOR_PRECISION_FUNCTION_COMPARISON.md`](EDITOR_PRECISION_FUNCTION_COMPARISON.md) & [`CORRECTION_SCOPE.md`](CORRECTION_SCOPE.md) | Precision-vs-function readout comparison and legacy byte-pinned scope file retained for `settlement-006` digest verification (see [`reference/correction-scope.md`](reference/correction-scope.md) for the updated hub guide) |
| [`data/`](data/) | 24 verified Ensembl benchmark loci (22 human GRCh38 + 2 rice IRGSP-1.0 in [`data/loci.json`](data/loci.json) + [`data/loci_provenance.json`](data/loci_provenance.json), Ensembl release 116), 23 curated primary-study cards ([`data/studies.json`](data/studies.json)), 54 domain-linked observations ([`data/outcomes.json`](data/outcomes.json)), 10 Europe PMC additive modality studies ([`data/modalities_supplement.json`](data/modalities_supplement.json)) + 6 OA full-text provenance records ([`data/modalities_fulltext_provenance.json`](data/modalities_fulltext_provenance.json)), plant errata addendum, and 20 SHA-256 Europe PMC provenance receipts |
| [`src/baseevidence/`](src/baseevidence/) & [`tests/`](tests/) | Pure-stdlib Python 3.11+ CLI for base/prime/ADAR/CRISPRi sequence analysis, local off-target mismatch scans, diploid mosaicism modeling, cell-denominator auditing, receipt verification, web-bundle compilation, and portfolio settlement/perturbation artifacts |
| [`NEIGHBORS.md`](NEIGHBORS.md) | Map of how sibling repositories in the workspace link to this hub |

---

## Core Framework: Three Questions Kept Separate

Whether evaluating an edit for a monogenic disease, an engineered tissue graft, a pigmentation pathway, or a crop trait, the toolkit keeps three engineering questions distinct:

1. **Sequence & Editor Fit:** What chemical change is required (`C·G→T·A` CBE, `A·T→G·C` ABE, transversion/indel via Prime Editing, or reversible repression via CRISPRi/ADAR), which Cas PAMs place the target base inside the editing window, and what bystander edits appear in that window? ([CBE](https://www.nature.com/articles/nature17946), [ABE](https://www.nature.com/articles/nature24644), [Prime](https://www.nature.com/articles/s41586-019-1711-4)).
2. **Delivery & Intended-Only Cell Coverage:** What fraction of the target cell population is actually reached (`reached / target`), edited (`intended_edited / reached`), and free of unwanted bystanders/indels (`intended_only / target`)? Bulk NGS read/allele fractions cannot silently stand in for diploid cell fractions.
3. **Functional Recovery, Off-Targets, and Durability:** Does the molecular edit translate to durable tissue/organ function without unacceptable DNA/RNA off-targets ([Grünewald et al., 2019](https://www.nature.com/articles/s41586-019-1161-z)), structural variants, or clonal drift?

---

## Quick Start (Python 3.11+, Standard Library Only)

```sh
python3 -m pip install -e .
```

### 1. In-Silico CRISPR, Base, Prime, ADAR RNA, CRISPRi/a, Off-Target & Mosaicism Tools

Inspect any of the 24 verified Ensembl benchmark loci (`22` human `GRCh38` + `2` rice `IRGSP-1.0` via `list-loci` / `compare-panel`) or supply a custom DNA/RNA sequence:

```sh
# End-to-End Unified Target Strategy Triage (single target or multi-target CSV/JSON batch)
basehub recommend-strategy --locus pcsk9-exon1-splice --tissue liver
basehub recommend-strategy --locus herc2-rs12913832 --tissue iris_stroma --require-reversible
basehub recommend-strategy --locus fgfr3-g380r-cgbe --tissue ex_vivo_cells
basehub recommend-strategy --locus osals-p171-cbe --tissue plant_protoplast
basehub batch-analyze --input examples/batch_targets_demo.json --csv-out artifacts/batch-summary.csv

# List verified Ensembl benchmark loci or run side-by-side comparison across all 21 targets
basehub list-loci
basehub list-loci --track rural-florida-agriculture
basehub compare-panel
basehub compare-panel --track bioprinting-workbench

# Quantitative Cargo-Payload, AAV 4.7 kb Packaging & Tissue-Barrier Delivery Comparator
basehub compare-delivery --modality abe --tissue liver
basehub compare-delivery --modality prime_editing --tissue iris_stroma --require-reversible

# DNA Base Editing (ABE/CBE/OPTI-CGBE, with +/- coding-strand translation & CGBE WCW/TCW/CCN motif rules)
basehub analyze-site --locus col7a1-c5047c-t
basehub analyze-site --locus fgfr3-g380r-cgbe
basehub analyze-site --locus osals-p171-cbe
basehub analyze-site \
  --sequence GCTAGCTAGCTAGCACGTAGCTAGCTAGGTGGCTAG \
  --position 15 --alt G \
  --editors spcas9_ngg spcas9_abe8e_y149v spg_ngn --frame 0 --coding-strand +

# Whole-Sequence De Novo Knockout Scanner (iSTOP premature stops + canonical GT/AG splice-site disruption)
basehub scan-knockout --locus angptl3-q135-istop
basehub scan-knockout --locus col7a1-c5047c-t

# Prime Editing (pegRNA PBS/RTT + PE3/PE3b nicking + epegRNA 8-nt linkers + silent PAM/MMR helper mutations)
basehub analyze-prime --locus hbb-e6v-rs334 --epeg-motif tevopreQ1
basehub analyze-prime --locus cftr-f508del-prime --epeg-motif tevopreQ1

# Paired-Flap twinPE Designer (programmable deletions, exon recoding & Bxb1 attB/attP recombinase landing pads)
basehub analyze-twinpe --locus pah-r408w-prime --edit-start 55 --edit-end 65 --payload-preset bxb1_attb_38bp
basehub analyze-twinpe --locus pcsk9-exon1-splice --edit-start 50 --edit-end 70 --payload ""

# Reversible ADAR RNA Base Editing (A->I/G nearest-neighbor score + arRNA A-C flip + optional A-G bystander shielding)
basehub analyze-rna-adar --locus idua-w402x-adar --shield-bystanders
basehub analyze-rna-adar --locus kcnj13-c158g-a --shield-bystanders

# Reversible CRISPRi / CRISPRa Promoter TSS-Window Scanner (+ and - strand promoters: AR, DKK1, OCA2)
basehub analyze-promoter --locus oca2-promoter-tss --mode crispri
basehub analyze-promoter --locus ar-promoter-tss --mode crispri

# Local Cas-dependent Off-Target Mismatch Scanner (Hsu et al. 2013 MIT score + window 4-8 A/C hazard flags)
basehub scan-offtargets --protospacer GCTCGATGCTGCTGCTGCTG --reference TTTGCTCGATGCTGCTGCTGCTGTGGCCC --pam NGG --max-mismatches 4

# Diploid Allele-to-Cell Coverage & 100-Cell Tissue Mosaicism Simulator
basehub simulate-mosaicism --delivery 0.35 --edit-prob 0.65 --purity 0.75 --ploidy 2

# Multiplexed Graft Yield & Cas9 DSB Translocation Comparator (e.g., B2M + CIITA + TRAC hypoimmune KO)
basehub simulate-multiplex --loci 3 --efficiency 0.8 0.75 0.7 --purity 0.9 --confidence 0.95

# Verify the 10-paper Europe PMC additive modality supplement
basehub audit-modalities

# Rebuild or verify byte-exact parity of the static web explorer bundle
basehub build-web-bundle --check
```

*(Both `basehub` and legacy `baseevidence` invoke the exact same CLI; for PowerShell without editable install, set `$env:PYTHONPATH='src'` and run `python -m baseevidence.cli ...`.)*

### 2. Chemistry Direction, Catalog Audits, and Provenance Receipts

```sh
baseevidence change-class A G --coordinate-system reference_forward_strand
baseevidence correction-class --pathogenic G --corrected A --coordinate-system reference_forward_strand
baseevidence schema
baseevidence verify-receipts --json
baseevidence audit-studies data/studies.json --out artifacts/source-audit
baseevidence audit-outcomes data/outcomes.json --studies data/studies.json --out artifacts/outcome-audit
baseevidence audit-outcomes data/outcomes.json --studies data/studies.json --domain adverse_events --out artifacts/adverse-events
baseevidence rollup-domains data/outcomes.json --studies data/studies.json --out artifacts/domain-rollup
baseevidence audit-coverage --out artifacts/coverage-audit.json
baseevidence audit-count-coverage examples/coverage.json --out artifacts/count-demo
baseevidence audit-variant-batch examples/variant_batch.json --out artifacts/variant-demo
baseevidence audit-plant-addendum data/plant_addendum.json --studies data/studies.json --json
baseevidence audit-plant-agriculture --out artifacts/plant-ag-rollup
baseevidence export-desk-receipt --outcomes data/outcomes.json --studies data/studies.json --plant-addendum data/plant_addendum.json --out artifacts/desk-receipt.json
baseevidence fetch-receipt 41931046 --out data/beacon_response_receipt.json --raw-dir data/raw
```

### 3. Cross-Repo Portfolio Settlement & Perturbation Pack Commands

Legacy `settlement-001` through `settlement-007` and virtual-cell perturbation dry-run pack commands remain supported and tested:

```sh
baseevidence emit-settlement --scenario examples/settlement-001/scenario.json --out artifacts/settlement-contribution.json
baseevidence emit-settlement-002 --scenario examples/settlement-002/scenario.json --out artifacts/settlement-002-contribution.json --gaps-out artifacts/settlement-002-site-evidence-gaps.json
baseevidence emit-settlement-003 --scenario examples/settlement-003/scenario.json --out artifacts/settlement-003-operations-contribution.json
baseevidence emit-settlement-004 --scenario examples/settlement-004/scenario.json --out artifacts/settlement-004-operations-contribution.json
baseevidence emit-settlement-005 --scenario examples/settlement-005/scenario.json --out artifacts/settlement-005-operations-contribution.json
baseevidence emit-settlement-006 --scenario examples/settlement-006/scenario.json --out artifacts/settlement-006-operations-contribution.json
baseevidence emit-settlement-007 --scenario examples/settlement-007/scenario.json --out artifacts/settlement-007-operations-contribution.json
baseevidence perturbation-request-pack --check
```

### 4. Run Tests & End-to-End Verification

```sh
PYTHONPATH=src python3 -B -m unittest discover -s tests -v
python3 -B scripts/verify_hub.py
```

---

## Curated Literature Baseline (23 Studies, 54 Observations)

The committed catalog in [`data/studies.json`](data/studies.json) and [`data/outcomes.json`](data/outcomes.json) spans six evidence stages with 20 SHA-256 Europe PMC receipts:

- **Foundational editing & precision (human cells):** CBE (Komor et al., 2016), ABE (Gaudelli et al., 2017), RNA off-targets (Grünewald et al., 2019), Prime Editing (Anzalone et al., 2019), high-fidelity CBEs (Doman et al., 2020), `COL7A1` RDEB skin equivalents (Sheriff et al., 2022), `TYR` albinism iPSC correction (2025).
- **Preclinical animal models:** Hutchinson–Gilford progeria `LMNA` mice (Koblan et al., 2021), `KCNJ13` retinal LCA16 rescue (Kabra et al., 2023), narrowed-window `ABE8e-Y149V` & mouse HTI bypass (Sun et al., 2026), `PCSK9` liver LNP base editing in cynomolgus macaques (Musunuru et al., 2021; Rothgangl et al., 2021), inducible cancer BE screens (2026), and CAR-T `PIK3CD` reprogramming (2026).
- **Human clinical cases & trials:** `CPS1` infant bespoke in vivo liver base edit (Musunuru et al., 2025), `VERVE-102` phase 1 `PCSK9` LNP trial (n=35, NEJM 2026), `YOLT-101` phase 1 `PCSK9` LNP trial (n=6, Nat Med 2026), and `BEACON` phase 1–2 ex vivo CD34⁺ `HBG1/HBG2` sickle-cell trial (n=31, NEJM 2026).
- **Observational aging cohorts:** Clonal hematopoiesis (Jaiswal et al., 2014) and adult stem-cell somatic mutation accumulation (Blokzijl et al., 2016).
- **Crop plants:** Cereal CBE (Zong et al., 2017, with linked 2025 correction `PMID 40275090` in [`data/plant_addendum.json`](data/plant_addendum.json)), rice WGS off-target profiling (Jin et al., 2019), and rice seed-coat color CBE (Tra et al., 2021).
- **Additive modality supplement (10 Europe PMC–verified papers in [`data/modalities_supplement.json`](data/modalities_supplement.json), keeping the 23-study core catalog byte-pinned):** CRISPRoff/CRISPRon reversible epigenetic silencing (Nuñez et al., *Cell* 2021, `PMID 33838111`), LEAPER endogenous ADAR RNA base editing (Qu et al., *Nat Biotechnol* 2019, `PMID 31308540`), eVLP transient base-editor RNP delivery (Banskota et al., *Cell* 2022, `PMID 35021064`, full-text reviewed), Cas9 DSB chromosomal loss in human embryos (Zuccaro et al., *Cell* 2020, `PMID 33125898`), SpG/SpRY relaxed-PAM Cas9 scaffolds (Walton et al., *Science* 2020, `PMID 32217751`), engineered epegRNAs for Prime Editing (Nelson et al., *Nat Biotechnol* 2022, `PMID 34608327`, full-text reviewed), `PE4/PE5/PEmax` mismatch-repair inhibition (Chen et al., *Cell* 2021, `PMID 34653350`, full-text reviewed), `OPTI-CGBE` `C→G` transversion editors with GOTI safety & embryo `Tyr` mosaicism (Yuan et al., *Nat Commun* 2021, `PMID 34385461`, full-text reviewed), paired-flap `twinPE` + Bxb1 gene-sized integration & 40-kb inversion (Anzalone et al., *Nat Biotechnol* 2022, `PMID 34887556`, full-text reviewed), and DSB-free multiplex `TRAC + B2M + PDCD1` human T-cell base editing (Webber et al., *Nat Commun* 2019, `PMID 31745080`, correction `PMID 31811147`, full-text reviewed).

See [`case-studies/README.md`](case-studies/README.md) for all fourteen full-text reviews, [`METHODS.md`](METHODS.md) for reproducibility and receipt verification rules, [`REPORT.md`](REPORT.md) for the original software release notes, and [`NEXT.md`](NEXT.md) for recorded open tranches and access boundaries.
