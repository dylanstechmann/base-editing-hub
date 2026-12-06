# Sequence Mechanics: PAMs, Editing Windows, Bystanders, and Denominators

How CRISPR base editors locate a target nucleotide in double-stranded DNA, why neighboring bases get co-edited, and how sequence-level analysis connects to cell-level outcome accounting.

This reference pairs directly with the `baseevidence analyze-site` and `baseevidence audit-count-coverage` CLI commands.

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
| Transversions (`A↔T`, `A↔C`, `C↔G`, `G↔T`) | **Prime Editing** (or CGBE/AYBE for select C→G / A→Y) | Template-encoded RT synthesis (PE) or glycosylase excision | Depends on PE pegRNA PBS/RTT geometry |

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
2. **Cas-dependent DNA off-targets** — editing at genomic loci with 1–5 mismatches to the spacer sequence.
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

## 6. Inspecting a Site with `baseevidence analyze-site`

```sh
PYTHONPATH=src python3 -m baseevidence.cli analyze-site \
  --sequence GCTAGCTAGCTAGCACGTAGCTAGCTAGGTGGCTAG \
  --position 15 \
  --alt G \
  --editors spcas9_ngg spcas9_abe8e_y149v spg_ngn
```

This reports:
- The chemistry class (`ABE`, `CBE`, or `transversion` / prime-editing candidate) and required strand,
- Every candidate protospacer/PAM placing the target nucleotide inside each selected editor's window,
- The exact window position (e.g., pos 5 of 20), PAM sequence, and exact coordinates of any bystander `A`s or `C`s inside the window (plus codon impact if `--frame` is supplied).
