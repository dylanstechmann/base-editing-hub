# CRISPR, Base Editing, and Programmable Genome/RNA Modalities

A general reference on DNA base editors, prime editors, epigenetic/transcriptional editors, RNA base editors, and delivery vehicles. This guide frames which molecular tool actually matches a given biological goal across the workspace's sibling repositories.

*AI-assisted technical synthesis based on published literature. Not a wet-lab protocol or clinical guidance.*

---

## 1. Quick Modality Comparison

| Modality | Core Mechanism | Typical Sequence / State Change | Double-Strand Breaks (DSBs)? | Reversibility | Primary Trade-offs | Key Primary References |
|---|---|---|---|---|---|---|
| **CBE** (Cytosine Base Editor) | Cas nickase (nCas9) + cytidine deaminase + UGI | `C·G → T·A` (`C→T` or `G→A`) | Minimal (single-strand nick) | Permanent DNA edit | Bystander Cs in window; Cas-independent DNA/RNA C→U off-targets (reduced in YE1/R33A variants) | Komor et al., *Nature* 2016; Doman et al., *Nat Biotechnol* 2020 |
| **ABE** (Adenine Base Editor) | Cas nickase + evolved TadA deoxyadenosine deaminase | `A·T → G·C` (`A→G` or `T→C`) | Minimal (single-strand nick) | Permanent DNA edit | Bystander As in window; ABE8e has wide window/RNA edits; engineered variants (e.g., ABE8e-Y149V) narrow window | Gaudelli et al., *Nature* 2017; Richter et al., *Nat Biotechnol* 2020; Sun et al., 2026 |
| **Transversion / Dual Base Editors** (`OPTI-CGBE`, CGBE1, **AYBEv3**, A&C-BE) | nCas9 + deaminase + DNA glycosylase (UNG / MPG) or fused ABE+CBE | `C·G → G·C` (CGBE), `A·T → C·G/T·A` (AYBE), or simultaneous C→T & A→G | Low (apurinic/apyrimidinic site processing; higher indels than ABE) | Permanent DNA edit | Strong motif dependence (`TCW`/`WCW` for `OPTI-CGBE (YE1)`, `CCN` for `hA3G-OPTI-CGBE`); bystander/byproduct risk at non-canonical motifs ([CGBE review](../case-studies/CGBE_YUAN_2021_REVIEW.md)); AYBEv3 is `A>C`-primary only at window positions 7–8, with `A>T` secondary and `A>G` residual/byproduct (see [AYBE modeling limits](../METHODS.md#phase-9-bench-design-thermodynamics-aybe-priors-and-vector-provenance--2026-12-07-v070)) | Yuan et al., *Nat Commun* 2021; Kurt et al., *Nat Biotechnol* 2021; Tong et al., *Nat Biotechnol* 2023 |
| **Prime Editing** (PE2 / PE3 / PE4 / PE5 / PEmax + `epegRNA` / `twinPE`) | nCas9 (H840A) + engineered reverse transcriptase + 3′-stabilized `epegRNA` (or paired `twinPE` flaps + Bxb1) | All 12 point substitutions, small indels, large programmable deletions/exon recoding, or Bxb1 `attB`/`attP` gene-sized (>5 kb) insertion | Minimal (nicks; PE3/PE5 adds opposite-strand nick with modest indels) | Permanent DNA edit | Large payload (~6.3 kb); boosted by 3′ `epegRNA` stabilization ([Nelson 2022](../case-studies/EPEG_NELSON_2022_REVIEW.md)), MMR evasion (`PE4`/`PE5`/`PEmax`, [Chen 2021](../case-studies/PEMAX_CHEN_2021_REVIEW.md)), and paired flaps + Bxb1 ([Anzalone 2022](../case-studies/TWINPE_ANZALONE_2022_REVIEW.md)) | Anzalone et al., *Nature* 2019 & *Nat Biotechnol* 2022; Chen et al., *Cell* 2021; Nelson et al., *Nat Biotechnol* 2022 |
| **CRISPRi / CRISPRa / Epigenetic Editing** (CRISPRoff / CRISPRon) | Catalytically dead Cas9 (dCas9) + transcriptional or chromatin effector (KRAB, DNMT3A/3L, TET1, VP64/p300) | Represses or activates transcription / DNA methylation **without altering DNA sequence** | None | **Reversible** (transient with dCas9-KRAB; durable-yet-reversible via CRISPRon/TET1 for CRISPRoff) | Requires sustained expression (transient CRISPRi) or durable methylation maintenance; chromatin accessibility matters | Gilbert et al., *Cell* 2013; Nuñez et al., *Cell* 2021 |
| **RNA Base Editing** (ADAR / REPAIR / RESCUE / LEAPER) | Endogenous ADAR recruitment (antisense oligo) or dCas13-ADAR2 | `A → I` (read as `G`) or `C → U` in mRNA transcripts | None | **Naturally reversible** (turns over with mRNA half-life) | Transient effect requires repeat dosing; transcriptome-wide off-target A→I edits; cannot permanently cure inherited DNA defects without redosing | Cox et al., *Science* 2017; Qu et al., *Nat Biotechnol* 2019 |
| **Classic CRISPR-Cas9 Nuclease** (NHEJ / HDR) | Active Cas9 nuclease (± donor template) | Gene knockout (indels via NHEJ) or templated edit (HDR, mainly dividing cells) | **Yes (DSBs)** | Permanent DNA edit | Large deletions, translocations, p53 activation, chromothripsis risk; HDR inefficient in post-mitotic cells | Jinek et al., *Science* 2012; Kosicki et al., *Nat Biotechnol* 2018 |

---

## 2. Why Base & Prime Editing Replaced Nucleases for Point Changes

Classic Cas9 cuts both strands of DNA, triggering non-homologous end joining (NHEJ, producing heterogeneous indels) or homology-directed repair (HDR, largely restricted to S/G2 dividing cells). Base editors and prime editors avoid double-strand breaks:

1. **Works in non-dividing (post-mitotic) cells** — critical for adult hepatocytes, retinal pigment epithelium (RPE), neurons, cardiomyocytes, and stromal melanocytes.
2. **Far lower structural-variant risk** — avoiding DSBs sharply reduces large deletions, chromosomal truncations, and translocations compared with nuclease cleavage, though nicks still warrant structural monitoring.
3. **High product purity for transition point edits** — `C·G → T·A` and `A·T → G·C` account for a large share of known pathogenic human single-nucleotide variants (SNVs), as well as clean premature-stop or splice-site knockouts (e.g., `PCSK9` splice disruption).

### Choosing the right class for a goal

- **Single-base transition (`A→G`, `T→C`, `C→T`, `G→A`) at an accessible PAM without harmful bystanders:** ABE or CBE is typically the highest-efficiency permanent tool.
- **Transversion (`A↔T`, `A↔C`, `C↔G`, `G↔T`), small indel, or crowded bystander window:** Prime Editing (or CGBE/AYBE for select transversions) trades extra design/delivery complexity for clean product specificity.
- **Reversible cosmetic or physiological modulation (e.g., iris lightening that can return to baseline, or tunable follicle pathway signaling):** Permanent DNA edits fight reversibility. **CRISPRi / epigenetic editing** or **RNA base editing / ASO / siRNA** (or small-molecule pharmacology) align with reversibility because the underlying genomic sequence stays intact.
- **Multi-locus or mosaic somatic damage (e.g., ordinary aging):** Base editors act locus-by-locus and cannot rewrite thousands of distinct cell-specific random mutations in vivo; they fit targeted high-leverage pathways (e.g., `PCSK9`, `APOC3`, `ANGPTL3`, progeria `LMNA`), ex vivo engineered grafts, or CRISPRa/epigenetic reprogramming research.

---

## 3. Delivery Platforms & Tissue Reach

Editor chemistry is only half the problem — the cell fraction reached in the target tissue (`reached_cells / target_cells`) is usually the dominant bottleneck in vivo.

| Delivery Vehicle | Typical Cargo | Packaging Limit | Expression Kinetics | Strongest Demonstrated Tissues | Main Constraints |
|---|---|---|---|---|---|
| **Lipid Nanoparticles (LNPs)** | mRNA (editor) + synthetic sgRNA | Very high (fits full ABE/CBE/PE mRNAs) | Transient (hours–days; lowers cumulative off-targets) | **Liver** (hepatocytes — clinical phase 1 trials: VERVE-102, YOLT-101, CPS1); emerging extrahepatic SORT LNPs (lung, spleen, bone marrow) | Strong hepatic tropism via ApoE/LDLR; extrahepatic systemic delivery remains hard; repeat-dose immunogenicity can occur |
| **AAV** (Adeno-Associated Virus) | DNA encoding editor + sgRNA | **~4.7 kb** (requires dual-AAV split-intein for full SpCas9 base/prime editors) | Long-lived episomal expression (months–years) | Retina (subretinal), CNS, skeletal/cardiac muscle, liver | Packaging split reduces co-transduction; persistent editor expression raises cumulative off-target and anti-Cas immune risk; rare genomic integration |
| **eVLPs** (Engineered Virus-Like Particles) | Pre-assembled base editor RNP protein + sgRNA (~100–150 nm) | Fits full base-editor RNPs | Very transient (protein clears in hours → minimal Cas-dependent/independent off-targets) | Liver (`Pcsk9`), retina (`Rpe65`), ex vivo fibroblasts (`COL7A1`) & T cells (`B2M`/`CIITA`); CNS parenchyma faces diffusion limits ([Banskota 2022](../case-studies/EVLP_BANSKOTA_2022_REVIEW.md)) | Manufacturing scale-up, envelope immunogenicity on repeat dosing, ~100–150 nm tissue-diffusion ceiling |
| **Ex vivo electroporation / LNP** | mRNA or RNP into isolated cells | Unrestricted | Transient | CD34⁺ HSPCs (BEACON phase 1-2 trial), T cells (CAR-T), patient fibroblasts (`COL7A1`), iPSCs (`TYR`, RPE) | Requires cell harvest, ex vivo culture/expansion, QC, and re-implantation or conditioning (e.g., myeloablation for HSCs) |
| **Local / Topical / Anterior-Chamber / Intradermal** | LNP, RNP + cell-penetrating peptides, viral vectors, or microneedles | Varies | Localizes exposure, lowering systemic dose | Eye (subretinal/intracameral), skin/follicle niches (dermal/microneedle) | Stratum corneum / blood-aqueous / follicular sheath physical barriers; non-uniform spatial distribution |

### Quantitative CLI & Browser Comparison

Use `basehub compare-delivery --modality <mod> --tissue <tissue>`, `basehub recommend-strategy --locus <id>`, `basehub batch-analyze --input examples/batch_targets_demo.json`, `basehub scan-knockout --locus <id>`, `basehub analyze-twinpe --locus <id>`, `basehub design-oligos --locus <id> --guide-type {sgRNA,pegRNA,epegRNA,twinPE} --csv-out <order.csv>` (bench oligo / synthetic-RNA / primer orders with a deterministic ligation record), or `basehub simulate-multiplex` (grounded in [Webber 2019](../case-studies/MULTIPLEX_TCELL_WEBBER_2019_REVIEW.md)) to compare packaging limits (4.7 kb single AAV), delivery barriers, reversibility conflicts, and multi-locus translocation counts directly.

### Empirical immune-pathology evidence boundary

Delivery route and cargo do not by themselves establish a host immune response,
immune safety, or graft compatibility. The pure-standard-library, offline
`basehub assess-immune-pathology-evidence --dataset
examples/immune_pathology_empirical_demo.json` command separately accounts six
human/animal declared-record domains: acute systemic/local reactogenicity;
antigen-specific humoral immunogenicity; antigen-specific cellular/graft
immunity; hematologic/lymphoid injury; immune-mediated organ pathology; and
post-cessation resolution/rechallenge. It performs no biological modeling,
immune-risk estimation, incidence comparison, composite scoring, provenance
authentication, or biological-evidence creation.

The native contract derives editor/vector/payload/graft antigen and matched
comparator scope from the intervention and preserves exact route, target,
regimen, native time, matrix, cell, organ, assay, QC, and independent-organism
cohorts. Binding antibody is not neutralization; ex-vivo cellular proxies are
not in-vivo rejection; exposure/persistence is not immune response; immune
competence is not immune pathology; and D6 late resolution/rechallenge is not
functional or cosmetic durability. Plants remain in the separate
exposure/environmental-release guide and are excluded from this human/animal
module. The demo is visibly **SYNTHETIC TEST-ONLY animal**, empty/failing/
`not_assessed`, and not biological evidence.

```sh
basehub assess-immune-pathology-evidence \
  --dataset examples/immune_pathology_empirical_demo.json

# Read-only composition of the separately pinned native report; no public assessor/simulator/calibrator runs.
basehub compose-safety-evidence-ledger \
  --request examples/cross_model_safety_ledger/request_immune_pathology.json
```

Even complete measured-looking declarations permit at most
`eligible_for_scoped_human_review`. They do not establish immune safety,
immunological inertness, tolerability, allograft acceptance, functional
rejuvenation, clinical safety/efficacy/readiness, or intervention authorization.
Cosmetic iris and hair applications likewise gain no efficacy, safety,
tolerability, or graft-acceptance claim. See
[`../docs/IMMUNE_PATHOLOGY_EMPIRICAL.md`](../docs/IMMUNE_PATHOLOGY_EMPIRICAL.md)
for exact cohort, human clinically obtained-tissue, D6, resource, selector,
nonclaim, and verified pin boundaries. The Wave 22 checkpoint configuration is
branch `wave/immune-pathology-empirical-2026-12-18` with annotated tag
`checkpoint/wave22-immune-pathology-empirical-2026-12-18`; no commit hash or
remote-publication assertion is embedded here, and the external checkpoint
manifest is the publication and remote-state record. The nonduplication links are [`../docs/ORGANISMAL_FUNCTION_EMPIRICAL.md`](../docs/ORGANISMAL_FUNCTION_EMPIRICAL.md),
[`../docs/CLONAL_SPATIAL_EMPIRICAL.md`](../docs/CLONAL_SPATIAL_EMPIRICAL.md),
[`../docs/ORGANISMAL_EXPOSURE_EMPIRICAL.md`](../docs/ORGANISMAL_EXPOSURE_EMPIRICAL.md),
and [`../docs/PIGMENTATION_EMPIRICAL.md`](../docs/PIGMENTATION_EMPIRICAL.md).

### Reproductive/developmental evidence boundary

Editor chemistry, delivery, gonadal exposure, hormone or gamete measurements,
PGT/genotype, editing, and germline transmission answer different questions and
do not by themselves establish fertility, development, or heritable safety.
[`../docs/REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL.md`](../docs/REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL.md)
separately accounts eight human/animal domains from parental reproductive
function through descendants' own multigenerational reproduction. It requires
typed lifecycle/lineage records, F0 founding exposure and F1+ origins, direct
assay/QC, conserved stage transitions, independent assignment and lifecycle
components, exact schedules/common completers, and native birth/offspring
outcomes. Two independent clusters are a record-completeness floor, not power.

```sh
basehub assess-reproductive-developmental-evidence \
  --dataset examples/reproductive_developmental_empirical_demo.json

basehub compose-safety-evidence-ledger \
  --request examples/cross_model_safety_ledger/request_reproductive_developmental.json
```

The demo is visibly **SYNTHETIC TEST-ONLY animal**, empty/failing/`not_assessed`.
Artificial-womb and embryo-culture records remain research models; support
survival is not birth, offspring health, complete ectogenesis, equivalent
gestation, human pregnancy readiness, or clinical use. Somatic aging/function/
exposure/immune modules do not establish reproductive or descendant outcomes,
and cosmetic and bioprinting claims are unchanged. Maximum status is exactly
`eligible_for_scoped_human_review`; all biological/clinical/readiness flags
remain false.

---

## 4. Mapping to Sibling Repositories

See [`../applications/`](../applications/) for domain-specific analyses linking this modality landscape to each workspace project:

- **[Iris Color Change](../applications/iris-color-change.md)** → `reversible-iris-color-change`
- **[Balding & Hair Follicles](../applications/balding-and-hair-follicles.md)** → `anagen`
- **[Regenerative Medicine & Aging](../applications/regenerative-medicine-and-aging.md)** → `regen-workbench`, `geroscience-compound-atlas`, `bioprinting-workbench`
- **[Artificial Wombs & IVF](../applications/artificial-wombs-and-ivf.md)** → `artificial-womb-models`
- **[Crops & Controlled Habitats](../applications/crops-and-habitats.md)** → `rural-florida-agriculture`, `habitat-resource-sandbox`

---

## 5. Bench Design, Tm Basis, and AYBE Limits (`v0.7.0`)

- **Order text, not validated guides.** `basehub design-oligos` and the Tab 1
  bench panel emit sgRNA/pegRNA/epegRNA/twinPE part orders, full-length
  synthetic guide RNA and genotyping amplicon primers as a nine-column
  RFC-4180 CRLF CSV (IDT and Twist share the columns), TSV, JSON and a CLI
  string. Every guide design carries its own in-silico ligation reconstruction
  and vector/enzyme route from
  [`data/oligo_vector_profiles.json`](../data/oligo_vector_profiles.json).
  Addgene `#132777` / `#174038` full sequences were downloaded through a free
  logged-in account and verified against pinned digests and BsaI cut sites on
  2026-12-10 ([runbook](../docs/ADDGENE_ACCESS.md)); junctions are also checked
  against public maps, published protocols and NEB enzyme geometry, and
  anonymous download remains login-gated. An internal BsaI site in the AAVS1
  window blocks one twinPE route by design.
- **Two different duplex chemistries.** pegRNA PBS binding to the nicked DNA
  flap is **RNA:DNA (Sugimoto 1995)**; twinPE 3′-flap overlap annealing is
  **DNA:DNA (SantaLucia 1998)**. A DNA:DNA Tm for PBS overestimates it by about
  5 °C, which is why `pbs_tm_c` (guard 32–58 °C, preferred 35–42 °C) and
  `overlap_tm_c` (guard 50–85 °C) are never merged into one number.
- **AYBE is a product profile, not a clean transversion editor.** Window
  positions 5–6 are `A>G`-dominant, 7–8 are `A>C`-primary with `A>T` secondary,
  and position 9 is a weak tail annotation; every editable A in the window keeps
  its own dominant product. Because Tong et al. 2023 (`PMID 36624150`) is
  abstract/metadata-only, window/purity/indel figures remain secondary evidence
  plus Addgene `#193967` architecture, and Prime Editing stays the rank-1 route
  for `HBB` `A>T`. All of this is in-silico modeling for a personal hobby and
  learning project, with AI-assisted implementation and no wet-lab or clinical
  claim.

---

## 6. Plant Regeneration and Generational Evidence Are Not Modality Proxies

Editor chemistry, transformation route, regeneration, establishment, somaclonal
instability, whole-plant function, fertility, clonal propagation, and descendant
outcomes are separate evidence questions. The additive
[`../docs/PLANT_REGENERATION_GENERATIONAL_EMPIRICAL.md`](../docs/PLANT_REGENERATION_GENERATIONAL_EMPIRICAL.md)
contract uses input schema
`baseevidence-plant-regeneration-generational-empirical-input/1`, output schema
`baseevidence-plant-regeneration-generational-empirical/1`, and analysis kind
`offline_deterministic_plant_regeneration_generational_independent_unit_evidence_accounting`.

```sh
basehub assess-plant-regeneration-generational-evidence --dataset examples/plant_regeneration_generational_empirical_demo.json [--out <PATH>]
basehub compose-safety-evidence-ledger --request examples/cross_model_safety_ledger/request_plant_regeneration_generational.json [--out <PATH>]
```

Seven domains under `plant_regeneration_generational_empirical.` retain direct
organogenesis, direct somatic embryogenesis, callus-mediated organogenesis, and
callus-mediated embryogenesis without fictitious callus; explicit in-planta/
in-vitro/ex-vitro delivery; rooting/acclimatization/establishment; genomic and
direct epigenomic instability; regenerated-plant phenotype/function;
reproduction/fertility; clonal-cycle stability; and sexual/apomictic generational
outcomes. Native transitions conserve allocated subjects across advanced,
resolved-loss, validly-excluded, and unknown categories. Viable off-types,
null segregants, destructive samples, nonresponse, and infertility cannot be
silently removed.

Molecular event identity is not process independence. Shared donor/culture/
process/founding/seed-family components and exact per-scope controls/QC/
provenance remain visible, and two independent connected components is a
completeness floor, not power. Polyploid homeolog/haplotype/dosage and sector
resolution, ongoing editor/vector integration/expression, self/reciprocal/
fertile-reference controls, and descendants' own reproduction cannot be replaced
by proxies. Autonomous apomixis is not a sexual generation; T1 detection is not
T2+ reproduction; populated-domain N/A declarations fail closed.

The committed input is visibly synthetic and all seven domains are
`not_assessed`, with maximum claim `none`. Complete measured-looking custom
records can reach only `eligible_for_scoped_human_review`; biological/clinical
composition remains `blocked_biological_or_clinical_nonclaim`. No biological
validation, agronomic/field efficacy, ecological/heritable or food/feed safety,
cultivar/commercial/environmental-release readiness, human clinical claim,
lifespan/rejuvenation result, or authorization is inferred. Wave 21 exposure/
persistence/release and Wave 23 human/animal reproductive accounting remain
separate, as do field/multi-season and food/feed assessments.

The three existing plant catalog records remain abstract-only; no denominator or
outcome is inferred. The guide links the required correction, source-scope, and
abstract-only boundaries, exact 15-kind selector contract and resource ceilings.
After final remediation, `uvx ruff check src tests scripts` passed; full discovery
and `verify_hub.py` each reported **1,209 tests OK** in **1167.041s** and
**1152.387s**, respectively, including native **116/116**, plant ledger
**17/17**, and full ledger **134/134**, with **20 receipts**, **13 modalities**,
**2 vectors**, and web bundle OK in hub verification. Independent seed-0/1
replay, exact pins, no-clobber, all 19 prior artifact/request plus 7 prior
composed hashes, and no-plant vocabulary checks passed. The 21-path secrets
review found only the descriptive `ANALYSIS_KIND` false positive and no
credentials. Final logs are recorded in the guide. This section is agent-run
research accounting only, not a wet-lab protocol or owner independent review.
