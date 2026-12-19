# Sequence Mechanics: PAMs, Editing Windows, Bystanders, and Denominators

How CRISPR base editors locate a target nucleotide in double-stranded DNA, why neighboring bases get co-edited, and how sequence-level analysis connects to cell-level outcome accounting.

This reference pairs directly with the `basehub analyze-site`, `basehub analyze-prime`, `basehub scan-offtargets` (local or genome-indexed), `basehub recommend-strategy`, `basehub batch-analyze`, and `baseevidence audit-count-coverage` CLI commands.

---

## 1. R-Loop Geometry and Strand Orientation

A DNA base editor fuses a catalytically impaired Cas protein (typically a Cas9 nickase, `nCas9 D10A`) to a single-stranded DNA deaminase:

1. **PAM recognition:** The Cas protein binds a short **Protospacer Adjacent Motif (PAM)** immediately 3' of a 20-nucleotide target sequence (for Cas9 family enzymes).
2. **R-loop unwinding:** The guide RNA (`sgRNA`) base-pairs with the **target strand**, displacing the complementary **non-target strand** as a short loop of single-stranded DNA (ssDNA).
3. **Deamination on the non-target strand:** Because classical cytidine and adenine deaminases act on ssDNA, chemical conversion occurs **only on the displaced non-target strand** within a narrow position window counted `5' → 3'` from the PAM-distal end of the 20 nt protospacer (positions 1 through 20; the PAM sits at positions 21–23 for `SpCas9`).

```text
5' ... [1 2 3 | 4 5 6 7 8 | 9 ... 20] [N G G] ... 3'   <- Non-target strand (deaminated in window 4-8)
                ^^^^^^^^^
             editing window
3' ... [         sgRNA pairs here       ] [N C C] ... 5'   <- Target strand (nicked by nCas9 D10A)
```

### Which strand places your edit in the window?

Given a desired change declared on the **reference forward (`+`) strand**:

| Forward-strand edit | Editor class | Base actually deaminated | Strand carrying the 20 nt protospacer + 3' PAM |
|---|---|---|---|
| `C → T` | **CBE** (`C → U → T`) | `C` on forward (`+`) strand | **Forward (`+`) strand** (PAM is 3' / downstream of the target) |
| `G → A` | **CBE** (`C → U → T` on opposite strand) | `C` on reverse (`-`) strand | **Reverse (`-`) strand** (PAM is 3' on `-`, i.e., reverse-complement PAM upstream on `+`) |
| `A → G` | **ABE** (`A → I → G`) | `A` on forward (`+`) strand | **Forward (`+`) strand** (PAM is 3' / downstream of the target) |
| `T → C` | **ABE** (`A → I → G` on opposite strand) | `A` on reverse (`-`) strand | **Reverse (`-`) strand** (PAM is 3' on `-`, i.e., reverse-complement PAM upstream on `+`) |
| `C → G` / `G → C` | **OPTI-CGBE** (motif-matched) or **Prime Editing** | `C` on `+` (`C→G`) or `-` (`G→C`) strand | Same strand as CBE; `TCW`/`WCW` favors `OPTI-CGBE (YE1)`, `CCN` favors `hA3G-OPTI-CGBE` (Yuan et al., 2021) |
| `A → C` / `T → G` | **AYBEv3** (`spcas9_aybe_v3`, `spg_aybe_v3`) or **Prime Editing** | `A` on `+` (`A→C`) or `-` (`T→G`) strand | Same strand as ABE; primary only at window positions 7–8, with `A>T` secondary and `A>G` residual/byproduct |
| `A → T` / `T → A` | **Prime Editing** preferred; AYBEv3 `A>T` is a **secondary** product | `A` on `+` or `-` strand | `basehub recommend-strategy` keeps Prime Editing rank 1 for `HBB` `A>T` |
| Other transversions (`G↔T`) & small indels | **Prime Editing** (`epegRNA` + `PEmax`/silent PAM/MMR helpers) | Template-encoded RT synthesis | Depends on pegRNA PBS/RTT geometry and optional PE3/PE3b secondary nick |

---

## 2. Common Cas PAMs and Editing Windows

Relaxed-PAM Cas9 variants dramatically expand how many target sites have a PAM at the right distance, at the cost of a larger pool of potential genomic off-target loci.

| Editor / Cas Scaffold | PAM (`5' → 3'` on protospacer strand) | Protospacer Length | Canonical Activity Window (5'→3' pos) | Notes |
|---|---|---|---|---|
| **SpCas9** (BE4max / ABE7.10) | `NGG` | 20 nt | **4–8** | Gold-standard specificity; requires `NGG` ~12–16 nt downstream of target |
| **SpCas9-ABE8e** | `NGG` | 20 nt | **4–8** (detectable tails 3–9) | Very high processivity/efficiency; wider window increases bystander edits |
| **SpCas9-ABE8e-Y149V** | `NGG` | 20 nt | **4–7** (narrowed) | Engineered narrower window and reduced Cas-independent off-targets (Sun et al., 2026) |
| **SpG** (Walton et al., 2020) | `NGN` | 20 nt | **4–8** | Targets ~4× more loci than `NGG` with moderate specificity trade-off |
| **SpRY** (Walton et al., 2020) | `NRN` (prefers), `NYN` (lower) | 20 nt | **4–8** | Near-PAMless; highest off-target screening burden and self-editing risk in plasmid delivery |
| **SaCas9** | `NNGRRT` | 21 nt | **4–12** (broader window) | Smaller Cas (~3.2 kb) fits single AAV more easily, but stricter PAM and wider bystander window |
| **SpCas9 / SpG OPTI-CGBE** | `NGG` / `NGN` | 20 nt | **4–7** | Engineered `YE1`/UNG `C→G` transversion editors (`TCW`/`WCW` & `CCN` motif scoring; Yuan et al., 2021) |
| **SpCas9-AYBEv3 / SpG-AYBEv3** (`spcas9_aybe_v3`, `spg_aybe_v3`) | `NGG` / `NGN` | 20 nt | **5–8** (9 tail) | TadA-8e–nCas9(D10A)–MPGv3 (Addgene `#193967`); positions 5–6 `A>G`-dominant, 7–8 `A>C`-primary with `A>T` secondary and residual `A>G`, 9 weak tail. SpG entry is an architecture extrapolation; window/purity/indel values are abstract + secondary architecture evidence (Tong 2023, `PMID 36624150`, no PMCID) |

*IUPAC nucleotide codes: `N` = A/C/G/T, `R` = A/G, `Y` = C/T.*

---

## 3. Bystander Edits

Any other editable base of the same chemistry (`C` for CBE, `A` for ABE) sitting inside the editing window alongside the intended target base is a **bystander**.

- **Zero bystanders in window:** Cleanest geometric candidate — maximizes the ratio of intended-only products to total edited reads.
- **Synonymous bystanders (coding regions):** If a bystander falls on a degenerate wobble position and preserves the amino acid (and doesn't disrupt splicing), it may be functionally benign.
- **Non-synonymous / splice / regulatory bystanders:** Missense changes, unintended premature stops (CBE converting `CAA/CAG/CGA` to stop codons), or disrupted splice donors/acceptors can negate functional rescue even when on-target editing looks high.
- **Mitigation levers:** Shift the guide by 1–3 nt using a different PAM (e.g., `SpG`), switch to a narrower-window deaminase (e.g., `ABE8e-Y149V` or `YE1-BE4max`), or switch to Prime Editing.

---

## 4. Off-Target Taxonomy

Evaluating editing precision requires separating four distinct unintended-edit classes:

1. **On-target bystanders & indels** — unwanted edits within or adjacent to the intended protospacer.
2. **Cas-dependent DNA off-targets** — editing at genomic loci with 1–5 mismatches to the spacer sequence. `basehub scan-offtargets` scores PAM-matched local hits with Hsu et al. (*Nat Biotechnol* 2013) MIT position weights (`mit_score` + guide-level `local_specificity_score`) and flags whether each off-target site carries editable `A`/`C` nucleotides inside canonical window positions `4–8`. Optional `--score-model cfd|both` adds Doench et al. (*Nat Biotechnol* 2016) CFD percent-active penalties (Supplementary Table 19) times the final-two-base PAM activity; the `cfd_score` uses the same 5'→3' position indexing and is not defined for bulges/indels.

   The browser panel still scans only curated windows / pasted DNA. The CLI can instead stream a whole FASTA (plain or gzip) through `--genome-fasta … --index-cache …`: a deterministic SQLite index of PAM-adjacent chunks on both strands recovers every site with at least one exact chunk, then the same per-site scorer is applied. That is a genome-scale **candidate** scan with `scope: "indexed_reference_genome_scan"`, verified against brute force by an oracle test. It still lacks chromatin context, bulges/indels, and Cas-independent deamination; it is neither Cas-OFFinder parity nor a CHANGE-seq substitute.
3. **Cas-independent DNA off-targets** — stochastic deamination of transient ssDNA across the genome (transcription bubbles, replication forks), measured by unbiased assays such as GOTI or whole-genome sequencing of clones.
4. **RNA off-targets** — transcriptome-wide `C→U` or `A→I` deamination by the deaminase domain, independent of guide targeting (Grünewald et al., *Nature* 2019).

---

## 5. From Sequence Analysis to Cell-Level Denominators

Even a clean sequence window with zero bystanders only answers the **first** question. Across tissue-level experiments, four nested counts must remain distinct:

1. `target_cells` — total cells in the target tissue/compartment.
2. `reached_cells` — subset actually transduced/transfected by the delivery vehicle.
3. `intended_edited_cells` — subset carrying the desired base change (with or without bystanders).
4. `intended_only_cells` — subset carrying the desired edit **cleanly** without unwanted bystanders/indels.

A 60% conditional edit rate among reached cells (`300 / 500`) with 50% delivery (`500 / 1,000`) and 250 intended-only cells yields **25% whole-population intended-only coverage** — and bulk sequencing allele/read fractions do not directly equal diploid cell fractions (heterozygous vs homozygous edits, ploidy, and cell-type mixtures all shift the mapping). Use `baseevidence audit-count-coverage` to keep those denominators explicit.

---

## 6. Inspecting Single & Batch Targets with `basehub`

```sh
basehub analyze-site --locus fgfr3-g380r-cgbe
basehub analyze-prime --locus hbb-e6v-rs334 --epeg-motif tevopreQ1
basehub recommend-strategy --locus pcsk9-exon1-splice --tissue liver
basehub batch-analyze --input examples/batch_targets_demo.json --csv-out artifacts/batch.csv
```

These report:
- The chemistry class (`ABE`, `CBE`, `CGBE` with `TCW`/`WCW`/`CCN` motif scoring, `transversion`, or `indel`) and required strand,
- Every candidate protospacer/PAM placing the target nucleotide inside each selected editor's window,
- Exact coordinates and `+`/`-` coding-strand codon consequences of any window bystanders (or Prime `epegRNA` linkers and silent PAM/MMR helper co-edits), plus MIT local off-target scoring and tissue-delivery triage.

---

## 7. From a Candidate Window to an Orderable Design (`v0.7.0`)

Window/PAM/bystander analysis ends at candidate geometry; ordering needs the
cloning junctions and annealing chemistry as well. `basehub design-oligos` (and
Tab 1's bench panel) carries the selected candidate into sgRNA / pegRNA /
epegRNA / twinPE part orders, full-length synthetic guide RNA, or amplicon
primers, with a deterministic in-silico ligation record and vector/enzyme route.

- **Tm basis differs by step.** pegRNA PBS annealing to the nicked DNA flap is
  **RNA:DNA (Sugimoto 1995)** and warns outside 32–58 °C (preferred 35–42 °C);
  twinPE 3′-flap overlap is **DNA:DNA (SantaLucia 1998)** and warns below 50 °C
  or above 85 °C. Applying the DNA table to PBS overestimates Tm by ≈5 °C, so
  `pbs_tm_c` and `overlap_tm_c` are reported separately with `Na_eq_mM`, ΔG37
  and GC. Salt conversion defaults are `Na 50 mM`, `Mg 1.5 mM`, `K/Tris/dNTP 0`.
- **Vector profiles are checked, not assumed.** Addgene `#132777` / `#174038`
  full sequences were downloaded through a free logged-in account and verified
  against pinned digests and BsaI cut sites on 2026-12-10
  ([runbook](../docs/ADDGENE_ACCESS.md)); anonymous access is still gated.
  `data/oligo_vector_profiles.json` records the access dates and verified
  overhang pairs (`GGTG` vector-left, `TTTT` or `CGCG` vector-right), scaffold
  split and phosphorylation rules.
  Internal BsaI/BbsI/BsmBI sites and Pol III `TTTT` runs invalidate a design —
  the AAVS1 benchmark fails one twinPE route for exactly that reason, and CCR5
  is the working paired-flap benchmark.
- **AYBE byproducts stay visible.** Every editable A in the window keeps its own
  dominant product, so an A5/A6 bystander is reported as `A>G` rather than as the
  target's transversion. That byproduct accounting, plus MIT local off-target
  scoring, remains a local sequence check rather than a genome-wide assay.

---

## 8. Sequence and Cell Denominators Are Not Reproductive Outcomes

PAM/window geometry, intended-only cell fractions, genotype/PGT, editing, and
germline transmission do not establish fertility, development, birth, offspring
health, or heritable safety. The separate
[`../docs/REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL.md`](../docs/REPRODUCTIVE_DEVELOPMENTAL_EMPIRICAL.md)
contract keeps those sequence/cell-level questions upstream of eight native
human/animal domains spanning parental reproductive function through
multigenerational reproduction. It uses typed lifecycle/lineage registries,
F0/F1+ origins, direct QC, independent connected components, exact schedules/
common completers, and conserved attrition rather than converting molecular or
cell fractions into descendant evidence. Two independent clusters are a
record-completeness floor, not statistical power.

```sh
basehub assess-reproductive-developmental-evidence \
  --dataset examples/reproductive_developmental_empirical_demo.json
```

The demo is visibly **SYNTHETIC TEST-ONLY animal**, empty/failing/`not_assessed`.
Gonadal exposure, hormones, and gametes are not fertility; artificial-womb or
embryo-culture support survival is not birth, offspring health, complete
ectogenesis, or equivalent gestation. This human/animal intake makes no plant,
risk-estimate, cross-species/generation/stage/support pooling, or developmental-
age conversion claim. Maximum status is exactly
`eligible_for_scoped_human_review`; all biological/clinical/readiness flags
remain false. Somatic aging/function/exposure/immune modules, cosmetic
applications, and bioprinting claims remain separate and unchanged.

---

## 9. Plant Sequence Metrics Are Not Regeneration or Generational Outcomes

PAM/window geometry, intended-only fractions, homeolog-aware candidate analysis,
and off-target measurements remain upstream of plant regeneration and
generational evidence. The separate
[`../docs/PLANT_REGENERATION_GENERATIONAL_EMPIRICAL.md`](../docs/PLANT_REGENERATION_GENERATIONAL_EMPIRICAL.md)
contract accepts `baseevidence-plant-regeneration-generational-empirical-input/1`
and emits `baseevidence-plant-regeneration-generational-empirical/1` with
analysis kind
`offline_deterministic_plant_regeneration_generational_independent_unit_evidence_accounting`.

```sh
basehub assess-plant-regeneration-generational-evidence --dataset examples/plant_regeneration_generational_empirical_demo.json [--out <PATH>]
basehub compose-safety-evidence-ledger --request examples/cross_model_safety_ledger/request_plant_regeneration_generational.json [--out <PATH>]
```

Its seven native domains retain explant/callus/regeneration, rooting/
acclimatization/establishment, somaclonal genomic/epigenomic instability,
regenerated-plant phenotype/function, reproductive development/fertility,
clonal-cycle stability, and sexual transmission/generational outcomes. Direct
pathways do not acquire fictitious callus; in-planta delivery is explicit and is
not inferred from tissue-culture direct embryogenesis. WGS non-detection is not
genomic or epigenomic stability, and genotype/transcriptome/editor-expression or
one visible trait cannot complete whole-plant phenotype/function.

Typed lifecycle/lineage, conserved native denominators, per-scope controls/QC/
provenance, destructive sampling, viable off-types, and independent process
components are required. Distinct molecular event IDs do not erase shared donor,
culture, batch, founding-line, or seed-family dependence; two components is a
completeness floor, never power. D3 whole-line resolution requires resolved
homeolog/haplotype and nonmixed/known dosage rather than unresolved sectors or
bulk genotype. Ongoing editor/vector integration/expression requires repeated
direct measurements. Self/reciprocal/fertile-reference controls and actual
descendants' own reproduction cannot be replaced by allele detection or T1
labels. Autonomous apomixis has its own cycle index and cannot complete sexual
D7. Populated-domain N/A declarations fail closed.

The demo is visibly synthetic, all seven gates are `not_assessed`, and maximum
claim is `none`; composed research is `blocked_missing` and biological/clinical
is `blocked_biological_or_clinical_nonclaim`. Even custom measured-looking
completeness permits only `eligible_for_scoped_human_review`. No biological
validation, agronomic/field efficacy, ecological/heritable or food/feed safety,
cultivar/commercial/environmental-release readiness, human clinical safety/
efficacy/readiness, lifespan/rejuvenation, or authorization follows. Wave 21
plant exposure/persistence/release, Wave 23 human/animal reproduction, field/
multi-season performance, environmental release, and food/feed assessment remain
separate; no composite score or human aging transfer is computed.

Existing plant catalog entries remain abstract-only and cannot supply native
denominators. The full guide records all 15 exact selector kinds, whole-
occurrence conjunction before deduplicated union, exact resource limits,
source-rationale cautions, and deterministic replay/no-clobber pins. After final
remediation, `uvx ruff check src tests scripts` passed; full discovery and
`verify_hub.py` each reported **1,209 tests OK** in **1167.041s** and
**1152.387s**, respectively, including native **116/116**, plant ledger
**17/17**, and full ledger **134/134**, with **20 receipts**, **13 modalities**,
**2 vectors**, and web bundle OK in hub verification. Independent seed-0/1
replay, exact pins, no-clobber, all 19 prior artifact/request plus 7 prior
composed hashes, and no-plant vocabulary checks passed. The 21-path secrets
review found only the descriptive `ANALYSIS_KIND` false positive and no
credentials. This is agent-run research accounting only; owner independent
review is not claimed.
