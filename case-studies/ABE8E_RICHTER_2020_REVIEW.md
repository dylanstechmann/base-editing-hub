# ABE8e source: evolved TadA-8e kinetics, Cas compatibility and off-target costs

This AI-assisted focused review used the actually retrieved open-access
author-manuscript [full text](https://pmc.ncbi.nlm.nih.gov/articles/PMC7357821/)
([PMID 32433547](https://pubmed.ncbi.nlm.nih.gov/32433547/);
[DOI 10.1038/s41587-020-0453-z](https://doi.org/10.1038/s41587-020-0453-z)),
retrieved via the [Europe PMC fullTextXML
endpoint](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC7357821/fullTextXML)
and bound here by response SHA-256
`f8ae83932b2f10ef0bca0f3aa88a4a6ce8ab72dd7c698ce802f5f0826a85608b`
(152,079 bytes). This is an author manuscript, not the publisher's version of
record. The [Author Correction, PMID 32433548](https://pubmed.ncbi.nlm.nih.gov/32433548/),
[DOI 10.1038/s41587-020-0562-8](https://doi.org/10.1038/s41587-020-0562-8),
relabels edited bases at site 18 in Fig. 2e (A6/A8 become A9/A11) and the
corresponding Supplementary Fig. 6 axis; it does not revise the values retained
below. The machine-readable record is in the [modality
supplement](../data/modalities_supplement.json) with [Europe PMC
provenance](../data/modalities_epmc_provenance.json). The related A-to-Y
lineage is recorded separately as `aybe-tong-2023`; that record is
abstract/metadata-only and has no review file.

| Outcome | Source comparison or denominator | Interpretation retained |
|---|---|---|
| TadA evolution, Fig. 2a and Extended Data Fig. 1 | PANCE for 25 passages then 84 h PACE, ~10^174-fold total dilution; eight additional mutations distinguish TadA-8e; five evolved genotypes compared in cells | Bacterial selection; the enzyme is then tested in human cells, not in animals |
| Deamination kinetics, Fig. 2d | Single-turnover in vitro assay, n = 3: kapp 0.59 ± 0.034 min−1 for ABE8e versus 0.0010 ± 0.00030 min−1 for ABE7.10, a 590-fold increase | In vitro rate constant; faster deamination is the proposed reason non-SpCas9 effectors become usable |
| Cas compatibility, Fig. 2e–g | HEK293T, three days, n = 3: SpCas9 second-most-edited A 18–86% versus 1.7–20% for ABE7.10; SaCas9 33–69% versus 3.6–26%; dead LbCas12a average 2.9→24% (up to 46 ± 5.0%); enAsCas12a 0.31→18% (up to 29 ± 0.51%); SpCas9-NG up to 28-fold; SaCas9-KKH 37–78% versus 12–45%; circularly permuted CP1028/CP1041 windows extend to positions 3–14 | Editing-window positions differ by Cas homolog: Sp 4–8, Sa 3–14, Lb/enAs 8–14. Broader windows also mean more bystander positions |
| Processivity, Results and Supplementary Fig. 9 | Three genomic sites: alleles with multiple edits rose 11- to 17-fold for ABE8e versus ABE7.10 | Useful for screens and regulatory disruption; multiple edits are not always wanted |
| Plasmid-delivery DNA off-targets, Fig. 3a and Supplementary Fig. 10 | Nine previously reported off-target sites for HBG site 5, VEGFA3 site 6 and EMX1; editing rose at 6/9 sites, while on-target:off-target ratios were comparable at all but two; EMX1 top three off-targets averaged 74 ± 3.0%, 58 ± 4.9% and 5.9 ± 4.8%, close to Cas9 nuclease indels (81 ± 2.2%, 48 ± 4.9%, 6.0 ± 1.0%) | ABE8e plasmid off-target editing approaches nuclease levels at these nominated sites |
| RNP mitigation, Fig. 3a | Purified ABE8e RNP: on-target editing similar, off-target editing much lower, on-target:off-target ratio up to 1,300-fold higher | RNP is the authors' recommendation where off-targets must be minimized; it does not remove off-target risk |
| Cas9-independent DNA off-targets, Fig. 3e | Orthogonal dSaCas9 R-loop assay, five R-loops, n = 3, percentage of reads converted: ABE7.10 0.079–0.32% (text), ABE8e 1.9–6.7%, ABE8e V106W 0.32–1.3% (text); the plotted green V106W bars read approximately 0.01–0.088% | The Results text and the figure disagree on the V106W range; both are retained. ABE8e raises Cas9-independent editing and V106W lowers it sharply |
| Transcriptome RNA off-targets, Fig. 3b | HEK293T LDLR guide, n = 3: transcriptome-wide A-to-I 0.19 ± 0.017% for Cas9(D10A), 0.24 ± 0.0066% for ABE7.10, 0.35 ± 0.010% for ABE8e, 0.25 ± 0.011% for ABE8e V106W; V82G and K20A/R21A also tested | V106W restores RNA editing toward baseline while preserving on-target DNA editing; plasmid delivery is the context |
| Disease-locus multiplexing, Fig. 4a,b | HEK293T, n = 3: BCL11A GATA1 site double editing 54.4 ± 12.5% of alleles with ABE8e versus 7.9 ± 3.4% with ABE7.10; HBG1/2 dual guide combined editing 24 ± 2.2% versus 5.1 ± 0.9% | Two edits in one allele; fetal-hemoglobin protein induction is not measured here |

Author-stated costs and limitations: ABE8e raises Cas9-dependent and
Cas9-independent DNA off-target editing and transcriptome-wide RNA editing;
V106W lowers both off-target classes but the authors still recommend RNP
delivery where off-targets matter. Cas9-independent and RNA assays are
cell-culture assays with nominated sites or transcriptome sequencing, not
whole-genome or whole-animal safety. All work is in bacteria and HEK293T
cells: there is no whole-animal efficacy, delivery, immunogenicity or clinical
claim. The higher processivity and broadened windows can increase bystander
editing, so window fit remains target-specific.

Cross-repo relevance: the ABE architecture and V106W/RNP mitigations inform
editor selection in `regen-workbench` and `artificial-womb-models`, while
reversible or pigment-adjacent editing work in
`reversible-iris-color-change` inherits the RNA/DNA off-target tradeoff. The
A-to-Y `cgbe_aybe` lineage (`aybe-tong-2023`) is a separate abstract-only
record and supplies no measured purity or indel data here. All values above
are source statistics; none were recalculated.
