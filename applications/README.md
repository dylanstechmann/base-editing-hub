# Application Guides (Cross-Repository Bridges)

These notes connect the general CRISPR, DNA base-editing, prime-editing, RNA-editing, and epigenetic-editing reference in [`../reference/`](../reference/) and the curated primary studies in [`../case-studies/`](../case-studies/README.md) to the specific sibling repositories in this workspace.

Each guide asks the same practical questions:
1. Which genes or pathways matter in this domain?
2. Does **permanent DNA base editing** actually fit the goal — or do **reversible CRISPRi/epigenetic editing**, **transient ADAR RNA editing**, **ex vivo cell engineering**, or **non-editing pharmacology/selection** fit better?
3. What are the real delivery, uniformity, bystander, and off-target bottlenecks?

| Guide | Sibling repository | Core focus |
|---|---|---|
| [`iris-color-change.md`](iris-color-change.md) | `reversible-iris-color-change` | Permanent `HERC2`/`TYR`/`OCA2` DNA edits vs reversible CRISPRi / ADAR RNA / small-molecule melanin modulation |
| [`balding-and-hair-follicles.md`](balding-and-hair-follicles.md) | `anagen` | Follicle androgen/Wnt signaling targets, dermal delivery barriers, and ex vivo engineered dermal papilla / follicle germs |
| [`regenerative-medicine-and-aging.md`](regenerative-medicine-and-aging.md) | `regen-workbench`, `geroscience-compound-atlas`, `bioprinting-workbench` | Monogenic clinical precedents (`PCSK9`, `COL7A1`, `KCNJ13`, `LMNA`), ex vivo hypoimmunogenic/engineered grafts, CRISPRa epigenetic reprogramming, and somatic mosaicism limits |
| [`artificial-wombs-and-ivf.md`](artificial-wombs-and-ivf.md) | `artificial-womb-models` | Pre-implantation genetics: PGT vs base/prime editing, DSB chromosomal risk vs embryo GOTI SNV benchmarks, mosaicism, and pre-fertilization progenitor editing |
| [`crops-and-habitats.md`](crops-and-habitats.md) | `rural-florida-agriculture`, `habitat-resource-sandbox` | Controlled-environment and resilient crop traits (`Zong 2017`, `Jin 2019`, `Tra 2021`) vs physical ECLSS/hydroponic constraints |

### Shared bench hand-off (`v0.7.0`)

Every guide above now ends at the same executable bench step rather than at a
verbal design: [`basehub design-oligos`](../README.md) emits sgRNA / pegRNA /
epegRNA / twinPE part orders, synthetic guide RNA and genotyping amplicon
primers with a deterministic ligation record and IDT/Twist CRLF order CSV.
[`reference/editing-modalities.md`](../reference/editing-modalities.md) carries
the RNA:DNA (PBS, Sugimoto) versus DNA:DNA (twinPE overlap, SantaLucia) Tm basis
and the AYBEv3 primary/secondary/minor product limits;
[`reference/window-pam-bystanders.md`](../reference/window-pam-bystanders.md)
explains the vector-profile and internal-cloning-site checks. The paired-flap
benchmark loci are `aavs1-ppp1r12c-intron1` (38-bp Bxb1 `attB`; one route is
blocked by an internal BsaI site) and `ccr5-exon3-twinpe` (32-bp Δ32 deletion),
both attached to `regen-workbench` and `bioprinting-workbench`. Literature
lineage and 16 full-text reviews (18 catalog review links) are indexed in
[`case-studies/README.md`](../case-studies/README.md), including eePASSIGE/eeBxb1
(Pandey 2024) and ABE8e (Richter 2020).

*All guides are AI-assisted technical syntheses for personal hobby and learning projects, not wet-lab protocols or clinical recommendations.*
