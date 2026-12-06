# eePASSIGE source: evolved Bxb1 recombinases, donor-size boundaries and primary-cell integration

This AI-assisted focused review used the actually retrieved CC BY
open-access [full text](https://pmc.ncbi.nlm.nih.gov/articles/PMC11754103/)
([PMID 38858586](https://pubmed.ncbi.nlm.nih.gov/38858586/);
[DOI 10.1038/s41551-024-01227-1](https://doi.org/10.1038/s41551-024-01227-1)),
retrieved via the [Europe PMC fullTextXML
endpoint](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC11754103/fullTextXML)
and bound here by response SHA-256
`5695ab419960c5b8421ee35ae5873c2f4a042c38632b0e3c042d377d34f56b7a`
(263,500 bytes). Its machine-readable record is in the [modality
supplement](../data/modalities_supplement.json) with [Europe PMC
provenance](../data/modalities_epmc_provenance.json). The related A-to-Y
lineage is recorded separately as `aybe-tong-2023`; that record is
abstract/metadata-only and has no review file. Guide sequences and dose
values are omitted per this catalog's charter.

| Outcome | Source comparison or denominator | Interpretation retained |
|---|---|---|
| Recombinase evolution and selection | Main/Results "Development of a recombinase PACE circuit" and "Evolution of the Bxb1 recombinase"; Fig. 1b–d, Extended Data Figs. 1–2: six PANCE subcircuits, continued PANCE to stringency 4 h and 5,000:1, then 132 h PACE with flow 0.5→3.0 vol h−1, then six PANCE passages on a 6.5-kb selection plasmid; surviving phage tolerated ~10^150 average total dilution | Bacterial selection only; the screen finds variants, it does not by itself establish mammalian performance or specificity |
| Pre-installed landing-site integration, Fig. 2b,c | HEK293T clones homozygous for attP at AAVS1 or attB at CCR5, 5.6-kb donor plasmid, three independent replicates: V105I 60% and 39% versus wild-type Bxb1 18% and 12%, a 3.2-fold average improvement | The abstract's "up to 60%" is this single V105I/pre-installed-site result, not an eeBxb1 or PASSIGE result |
| Engineered triple mutant eeBxb1, Fig. 3b | Single-transfection AAVS1 and CCR5: 36% and 27% with eePASSIGE versus 27% and 22% with evoPASSIGE and 13% and 10% with PASSIGE; N2a Rosa26 20% versus 3.2% with PASSIGE | eeBxb1 = evoBxb1 V74A + E229K + V375I; the E229K change raises activity and later proves to be the off-target liability |
| Donor-size comparison, Fig. 3e | One experiment using 10.5-kb versus 3.0-kb plasmid donors at AAVS1 and CCR5: PASSIGE integration fell 1.7-fold, PASTE 2.2-fold, evoPASSIGE 1.2-fold and eePASSIGE 1.1-fold; eePASSIGE reached up to 35% with 10.5 kb versus PASSIGE up to 9.4% | "Exceeding 10 kb" rests on this single 10.5-kb-versus-3.0-kb comparison, not a size series. The 35%-versus-9.4% pair is also different from the 60% V105I figure |
| Therapeutic-site panel, Results and Fig. 4a–e | Eight therapeutically relevant sites (ALB, B2M, TRAC, CFTR, GBA1, COL7A1, FANCA, Smn1) in HEK293T and N2a cells, attP and attB installed separately, three replicates: eePASSIGE averaged 22% and PASSIGE 7.8%; eeBxb1 recombination averaged 73%, up to 92% at GBA1 | The abstract states a 23% average under single transfection; Results state 22% across the eight-site panel. Both are retained unreconciled. Recombination is a post-installation subset, not whole-cell integration |
| Allelic outcomes and junctions, Results and Extended Data Fig. 6a–c | UMI-bearing HTS assay measuring attachment-site installation, first integration junction and indels; integration matched orthogonal ddPCR; evo/eePASSIGE did not raise indels versus PASSIGE, and most indels came from prime editing or incomplete attachment-site installation (Supplementary Table 6) | Junction assays use genome–donor primers; the authors report first-junction indel burden, not full-length or multi-junction donor integrity |
| Primary cells and iPS cells, Fig. 6c,d and Extended Data Fig. 9b,c | iPS cells with pre-installed attB at CCR5, recombinase mRNA plus 5.6-kb donor plasmid: eeBxb1 3.8% versus wild type 0.52% (7.3-fold). Primary fibroblasts with mRNA, synthetic pegRNAs and integrase-deficient lentivirus donor: 30% average at COL7A1 and 18% at FANCA (14-fold over PASSIGE); off-target 0.004% versus 0.008% at OT1/OT2 | Fibroblast delivery is not plasmid; the plasmid route in fibroblasts was substantially lower. Primary-cell data remain in vitro |
| Therapeutic cargo and protein output, Fig. 6a,b and Extended Data Fig. 9a | 5.3–8.8-kb cDNA cargoes across GBA1, FANCA, TRAC, B2M, ALB and Smn1; eePASSIGE averaged 32% with a 23% minimum and 46% at FANCA; F9 ELISA 0.79, 4.0 and 6.9 ng ml−1 after PASSIGE, evoPASSIGE and eePASSIGE (5.0- and 8.7-fold) | Protein output is one HuH7/minicircle experiment; cargo expression is not shown for every locus |
| Off-target integration, Fig. 5a–c and Extended Data Fig. 8 | Two-week plasmid dilution then mCherry flow: eeBxb1 with attP donor rose significantly above dead-Bxb1 background (P < 0.001); eeBxb1 with attB donor did not (P = 0.2). E229K caused the signal. UDiTaS nominated >100 sites for eeBxb1, 23 for evoBxb1 and 3 for wild type; ddPCR confirmed 4/5 tested sites, all attB-homologous | Nomination is not genome-wide validation; the recommended configuration is attP installation plus eeBxb1 |
| Transfection boundary | Introduction and figure legends: PASSIGE can be run as one co-delivery or two successive transfections; all integration experiments here used a single transfection or single electroporation, except the stated IDLV/mRNA primary-cell route | Two-transfection timing is described but not benchmarked in this paper |

Author-stated limitations: a landing site must first be installed by prime editing (or
be pre-installed), donor DNA is plasmid in most experiments, and the work is
confined to cell lines, primary fibroblasts and iPS cells. The authors expect
delivery, especially DNA-donor delivery, to determine primary-cell performance
and say in vivo work is future work; recombinase immunogenicity and in vivo
off-target integration are not measured. The paper also warns that UDiTaS can
nominate false off-target hits for large-gene integration.

Cross-repo relevance: the landing-pad/twinPE installation step is the direct
bridge to `regen-workbench`; large-cargo integration and construct design bear on
`bioprinting-workbench` and `artificial-womb-models`. The A-to-Y
`cgbe_aybe` lineage (`aybe-tong-2023`) is a separate abstract-only record, so its
window and indel claims should not be folded into this review. All values above
are source statistics; none were recalculated here.
