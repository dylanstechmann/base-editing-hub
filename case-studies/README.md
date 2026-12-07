# Literature Case Studies

Full-text open-access reviews supporting the 23-study catalog in [`../data/studies.json`](../data/studies.json) and outcome inventory in [`../data/outcomes.json`](../data/outcomes.json). Each review preserves exact reported denominators, assay scopes, off-target measurements, and model limitations from the primary paper. There are 16 review files.

All reviews were compiled with AI coding/retrieval assistance and are not independent wet-lab replications or owner clinical sign-off.

## Foundational editing chemistries

- **[FOUNDATIONAL_METHODS_REVIEW.md](FOUNDATIONAL_METHODS_REVIEW.md)** — Komor et al. (2016) CBE, Gaudelli et al. (2017) ABE, and Anzalone et al. (2019) Prime Editing: cell-line editing denominators, bystander/indel profiles, and early off-target measurements.
- **[CBE_FIDELITY_REVIEW.md](CBE_FIDELITY_REVIEW.md)** — Doman et al. (2020): engineering cytosine base editors (e.g., YE1, R33A) to cut Cas9-independent DNA off-targets 10–100× while retaining on-target activity.
- **[ABE8E_Y149V_REVIEW.md](ABE8E_Y149V_REVIEW.md)** — Sun et al. (2026): narrowed-window adenine base editor (`ABE8e-Y149V`), embryo GOTI whole-genome off-target comparison vs `ABE8e`, and mouse HTI bypass editing (`Hpd`).
- **[EPEG_NELSON_2022_REVIEW.md](EPEG_NELSON_2022_REVIEW.md)** — Nelson et al. (2022, `PMC8930418`): structured 3′-pseudoknot engineered pegRNAs (`epegRNAs` / `tevopreQ1` + `pegLIT`) boosting prime editing 1.5–5.6× across cell lines and primary fibroblasts without raising targeted off-targets.
- **[PEMAX_CHEN_2021_REVIEW.md](PEMAX_CHEN_2021_REVIEW.md)** — Chen et al. (2021, `PMC8584034`): Repair-seq discovery of mismatch-repair antagonism, dominant-negative `MLH1dn` (`PE4`/`PE5`), optimized `PEmax` architecture, and patient iPSC/primary T-cell benchmarks.
- **[CGBE_YUAN_2021_REVIEW.md](CGBE_YUAN_2021_REVIEW.md)** — Yuan et al. (2021, `PMC8361092`): high-fidelity `YE1` C-to-G transversion base editors (`OPTI-CGBE`), 41,388-sgRNA `WCW`/`TCW`/`CCN` motif profiling, mouse embryo GOTI/RNA-seq safety, and F0 `Tyr` pigmentation mosaicism.
- **[TWINPE_ANZALONE_2022_REVIEW.md](TWINPE_ANZALONE_2022_REVIEW.md)** — Anzalone et al. (2022, `PMC9117393`): paired opposite-strand `twinPE` complementary 3′ flaps for large deletions (`DMD` exon 51), `PAH` exon recoding, `38-bp` Bxb1 `attB`/`attP` landing pads for `5.6-kb` donor integration, and `40-kb` `IDS`/`IDS2` inversion without DSBs.
- **[MULTIPLEX_TCELL_WEBBER_2019_REVIEW.md](MULTIPLEX_TCELL_WEBBER_2019_REVIEW.md)** — Webber et al. (2019, `PMC6864045`, correction `PMID 31811147`): simultaneous triple-gene (`TRAC + B2M + PDCD1`) splice-site base editing (`coBE4` mRNA) in primary human T cells achieving `~87–90%` triple-KO with undetectable ddPCR translocations vs `SpCas9` nuclease. This multiplex lineage is later extended by the evolved `ABE8e` work (Richter 2020) and the A-to-Y `AYBE` lineage.

## Delivery engineering & preclinical disease models

- **[EVLP_BANSKOTA_2022_REVIEW.md](EVLP_BANSKOTA_2022_REVIEW.md)** — Banskota et al. (2022, `PMC8809250`): DNA-free fourth-generation engineered virus-like particles (`v4 BE-eVLPs`) delivering base editor RNPs to primary human RDEB fibroblasts (`COL7A1`), primary T cells (`B2M`/`CIITA`), mouse liver (`Pcsk9`), brain (`Dnmt1`), and `rd12` retina (`Rpe65`).

- **[COL7A1_REVIEW.md](COL7A1_REVIEW.md)** — Sheriff et al. (2022): `ABE8e` correction of a recurrent `COL7A1` nonsense mutation in patient fibroblasts and 3D engineered human skin equivalents (RDEB).
- **[KCNJ13_REVIEW.md](KCNJ13_REVIEW.md)** — Kabra et al. (2023): nonviral base editing in patient iPSC-RPE and localized mouse RPE (`KCNJ13` / LCA16) with Kir7.1 channel and ERG c-wave recovery.
- **[PROGERIA_REVIEW.md](PROGERIA_REVIEW.md)** — Koblan et al. (2021): in vivo `LMNA` `c.1824C>T` adenine base editing in Hutchinson–Gilford progeria mice, survival cohorts, vascular histology, and vector integration / necropsy findings.
- **[MACAQUE_REVIEW.md](MACAQUE_REVIEW.md)** — Rothgangl et al. (2021): LNP-delivered mRNA adenine base editing of `PCSK9` in mouse and cynomolgus macaque livers, biodistribution (liver vs spleen), and repeat-dosing humoral response.
- **[CART_PIK3CD_REVIEW.md](CART_PIK3CD_REVIEW.md)** — 2026 CAR-adapted `PIK3CD` allelic reprogramming of engineered T cells and xenograft efficacy screens.

## Large-payload integration & evolved editors

- **[EEPASSIGE_PANDEY_2024_REVIEW.md](EEPASSIGE_PANDEY_2024_REVIEW.md)** — Pandey et al. (2024/2025, `PMC11754103`): PACE/PANCE-evolved `Bxb1` (`evoBxb1`/`eeBxb1`) for `PASSIGE` integration of `5.6–10.5 kb` donors, pre-installed/twinPE landing sites continuing the `TWINPE_ANZALONE_2022_REVIEW.md` lineage, therapeutic-site and primary-fibroblast/iPS denominators, indels/junction outcomes, and `attP`-vs-`attB` off-target boundaries. Cross-links the A-to-Y `AYBE` lineage.
- **[ABE8E_RICHTER_2020_REVIEW.md](ABE8E_RICHTER_2020_REVIEW.md)** — Richter et al. (2020, `PMC7357821`; author manuscript; correction `PMID 32433548`): PACE/PANCE-evolved `TadA-8e` (`ABE8e`), `590-fold` deamination `kapp`, SpCas9/SaCas9/Cas12a compatibility, plasmid-vs-RNP DNA off-targets, `V106W` mitigation, R-loop and transcriptome RNA off-target costs, and BCL11A/HBG multiplex editing with no whole-animal or clinical claim. Cross-links the Webber multiplex lineage and the A-to-Y `AYBE` lineage.

`aybe-tong-2023` (Tong et al. 2023, [PMID 36624150](https://pubmed.ncbi.nlm.nih.gov/36624150/), no PMCID) is catalogued in the modality supplement but has no review file: access is abstract/metadata-only, so window, purity and indel values are secondary/Addgene `AYBEv3` (`#193967`) architecture rather than primary facts.

## From reviewed chemistry to bench order text (`v0.7.0`)

The 18 catalog review links above resolve to these 16 distinct review files;
`aybe-tong-2023` remains abstract/metadata-only by design. The executable side
of the same literature lives in [`../README.md`](../README.md):
`basehub design-oligos` turns a selected candidate into sgRNA / pegRNA /
epegRNA / twinPE part orders, synthetic guide RNA and amplicon primers, using
[`../data/oligo_vector_profiles.json`](../data/oligo_vector_profiles.json) for
login-gated Addgene `#132777` / `#174038` junction geometry. PBS RNA:DNA
(Sugimoto) versus twinPE-overlap DNA:DNA (SantaLucia) Tm, AYBEv3 product-role
priors, and the AAVS1 internal-BsaI route limitation are documented in
[`../METHODS.md`](../METHODS.md). Orders are in-silico design text, not
wet-lab-validated reagents.
