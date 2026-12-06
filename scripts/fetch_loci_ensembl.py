"""Fetch verified GRCh38 benchmark genomic windows from Ensembl REST API.

Writes:
  - data/loci.json (schema_id: baseevidence-loci-catalog/1)
  - data/loci_provenance.json (exact Ensembl release, URLs, and SHA-256 digests)

Intentionally keeps provenance in data/loci_provenance.json rather than
data/*receipt*.json so the byte-pinned 20 Europe PMC receipts remain untouched.
"""

from __future__ import annotations

import hashlib
import json
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from baseevidence.site_analysis import STANDARD_CODON_TABLE, reverse_complement  # noqa: E402

ENSEMBL_BASE = "https://rest.ensembl.org"
USER_AGENT = "base-editing-hub/0.4 (personal hobby computational biology toolkit)"


LOCUS_SPECS: tuple[dict[str, Any], ...] = (
    {
        "id": "herc2-rs12913832",
        "label": "HERC2 rs12913832 (OCA2 iris enhancer)",
        "gene": "HERC2",
        "transcript": "ENST00000261609",
        "chromosome": "15",
        "start": 28120412,
        "end": 28120532,
        "target_genomic_pos": 28120472,
        "gene_strand": "-",
        "expected_grch38_base": "A",
        "starting_base": "A",
        "target_alt": "G",
        "starting_allele_note": "GRCh38 reference allele 'A' (ancestral/brown-associated); editing A>G installs the derived blue-associated enhancer allele (or reverse G>A). Permanent DNA editing conflicts with reversible eye-color goals.",
        "default_mode": "base_editing",
        "frame": None,
        "coding_strand": "+",
        "sibling_repos": ["reversible-iris-color-change"],
        "catalog_study_ids": ["tyr-ipsc-correction-2025"],
        "recommended_modalities": ["small_molecule_tyr", "crispri", "adar_rna", "abe"],
        "summary": "Intronic enhancer SNP controlling OCA2 transcription and human iris melanin density; classical A>G transition contrasts permanent DNA editing against reversible CRISPRi/ADAR/small-molecule modulation.",
    },
    {
        "id": "tyr-c1205g-a",
        "label": "TYR c.1205G>A (p.Arg402Gln, rs1126809)",
        "gene": "TYR",
        "transcript": "ENST00000263321",
        "chromosome": "11",
        "start": 89284733,
        "end": 89284853,
        "target_genomic_pos": 89284793,
        "gene_strand": "+",
        "expected_grch38_base": "G",
        "starting_base": "A",
        "target_alt": "G",
        "expected_ref_codon": "CGA",
        "frame": 2,
        "coding_strand": "+",
        "starting_allele_note": "Variant allele 'A' (CAA, p.402Gln) installed onto GRCh38 reference flank so analyze-site models ABE correction A>G back to wild-type CGA (p.402Arg).",
        "default_mode": "base_editing",
        "sibling_repos": ["reversible-iris-color-change"],
        "catalog_study_ids": ["tyr-ipsc-correction-2025"],
        "recommended_modalities": ["abe", "prime_editing", "adar_rna"],
        "summary": "Low-penetrance oculocutaneous albinism / pigmentation variant in human tyrosinase (TYR); catalog precedent tyr-ipsc-correction-2025.",
    },
    {
        "id": "pcsk9-exon1-splice",
        "label": "PCSK9 exon 1 splice donor (GT -> GC knockout)",
        "gene": "PCSK9",
        "transcript": "ENST00000302118",
        "chromosome": "1",
        "start": 55039986,
        "end": 55040106,
        "target_genomic_pos": 55040046,
        "gene_strand": "+",
        "expected_grch38_base": "T",
        "starting_base": "T",
        "target_alt": "C",
        "starting_allele_note": "Exact GRCh38 reference sequence; target pos 61 is the 'T' of the canonical GT splice donor immediately 3' of exon 1. ABE T>C (antisense A>G) disrupts splicing to lower PCSK9/LDL.",
        "default_mode": "base_editing",
        "frame": None,
        "coding_strand": "+",
        "sibling_repos": ["regen-workbench", "geroscience-compound-atlas"],
        "catalog_study_ids": [
            "pcsk9-primates-2021",
            "pcsk9-macaques-2021",
            "pcsk9-vereve102-humans-2026",
            "pcsk9-yolt101-humans-2026",
        ],
        "recommended_modalities": ["abe", "crispri"],
        "summary": "Clinical LNP-delivered liver adenine base-editing target (VERVE-102 and YOLT-101 phase 1 trials) disrupting the exon 1 splice donor.",
    },
    {
        "id": "lmna-c1824c-t",
        "label": "LMNA c.1824C>T (p.Gly608Gly progeria cryptic splice)",
        "gene": "LMNA",
        "transcript": "ENST00000368300",
        "chromosome": "1",
        "start": 156138553,
        "end": 156138673,
        "target_genomic_pos": 156138613,
        "gene_strand": "+",
        "expected_grch38_base": "C",
        "starting_base": "T",
        "target_alt": "C",
        "expected_ref_codon": "GGC",
        "frame": 1,
        "coding_strand": "+",
        "starting_allele_note": "Hutchinson-Gilford progeria pathogenic allele 'T' (GGT cryptic splice donor) installed onto GRCh38 flank so analyze-site models ABE correction T>C back to wild-type GGC (Koblan et al., 2021).",
        "default_mode": "base_editing",
        "sibling_repos": ["regen-workbench", "geroscience-compound-atlas"],
        "catalog_study_ids": ["progeria-mice-2021"],
        "recommended_modalities": ["abe", "prime_editing"],
        "summary": "Monogenic Hutchinson-Gilford progeria laminopathy splice mutation rescued in vivo in mice via ABE (Koblan et al., 2021); distinct from distributed mosaic somatic aging.",
    },
    {
        "id": "hbg1-promoter-bcl11a",
        "label": "HBG1 promoter -113 A>G (BCL11A motif disruption)",
        "gene": "HBG1",
        "transcript": "ENST00000330597",
        "chromosome": "11",
        "start": 5249910,
        "end": 5250030,
        "target_genomic_pos": 5249970,
        "gene_strand": "-",
        "expected_grch38_base": "T",
        "starting_base": "T",
        "target_alt": "C",
        "starting_allele_note": "Exact GRCh38 reference sequence (HBG1 is on the '-' strand); forward-strand T>C installs the -113 A>G substitution inside the BCL11A-binding TGACCA motif to reactivate fetal hemoglobin (HbF).",
        "default_mode": "base_editing",
        "frame": None,
        "coding_strand": "-",
        "sibling_repos": ["regen-workbench"],
        "catalog_study_ids": ["sickle-beacon-risto-2026"],
        "recommended_modalities": ["abe"],
        "summary": "Ex vivo CD34+ HSPC promoter base-editing locus modeled on the BEACON sickle-cell clinical trial (ristoglogene autogetemcel).",
    },
    {
        "id": "col7a1-c5047c-t",
        "label": "COL7A1 c.5047C>T (p.Arg1683Ter RDEB nonsense)",
        "gene": "COL7A1",
        "transcript": "ENST00000681320",
        "chromosome": "3",
        "start": 48580526,
        "end": 48580646,
        "target_genomic_pos": 48580586,
        "gene_strand": "-",
        "expected_grch38_base": "G",
        "starting_base": "A",
        "target_alt": "G",
        "expected_ref_codon": "CGA",
        "starting_allele_note": "Recurrent RDEB nonsense allele c.5047C>T ('A' on GRCh38 '+' strand; TGA stop on '-' coding strand) installed onto GRCh38 flank to model ABE A>G correction. The nearby '+'-strand 'A' at pos 56 (c.5052, chr3:48580581) is the exact silent Asn->Asn bystander reported by Sheriff et al. (2022).",
        "default_mode": "base_editing",
        "frame": 0,
        "coding_strand": "-",
        "sibling_repos": ["bioprinting-workbench", "anagen", "regen-workbench"],
        "catalog_study_ids": ["col7a1-rdeb-2022"],
        "recommended_modalities": ["abe", "prime_editing"],
        "summary": "Ex vivo primary fibroblast and 3D human skin-equivalent ABE8e correction benchmark (Sheriff et al., 2022); illustrates silent bystander editing (c.5052) in dermal grafts.",
    },
    {
        "id": "kcnj13-c158g-a",
        "label": "KCNJ13 c.158G>A (p.Trp53Ter LCA16 retinal)",
        "gene": "KCNJ13",
        "transcript": "ENST00000233826",
        "chromosome": "2",
        "start": 232771145,
        "end": 232771265,
        "target_genomic_pos": 232771205,
        "gene_strand": "-",
        "expected_grch38_base": "C",
        "starting_base": "T",
        "target_alt": "C",
        "expected_ref_codon": "TGG",
        "starting_allele_note": "LCA16 nonsense allele c.158G>A ('T' on GRCh38 '+' strand; TAG stop on '-' coding strand) installed onto GRCh38 flank to model ABE T>C correction back to TGG (p.Trp53) as in Kabra et al. (2023).",
        "default_mode": "base_editing",
        "frame": 2,
        "coding_strand": "-",
        "sibling_repos": ["regen-workbench"],
        "catalog_study_ids": ["kcnj13-retina-2023"],
        "recommended_modalities": ["abe", "adar_rna", "prime_editing"],
        "summary": "Inherited retinal channelopathy (LCA16) rescued in patient iPSC-RPE and localized mouse RPE via nonviral ABE8e nanocapsules; UAG stop codon is also an ADAR RNA-editing benchmark.",
    },
    {
        "id": "hbb-e6v-rs334",
        "label": "HBB c.20A>T (p.Glu6Val sickle transversion, rs334)",
        "gene": "HBB",
        "transcript": "ENST00000335295",
        "chromosome": "11",
        "start": 5226942,
        "end": 5227062,
        "target_genomic_pos": 5227002,
        "gene_strand": "-",
        "expected_grch38_base": "T",
        "starting_base": "A",
        "target_alt": "T",
        "expected_ref_codon": "GAG",
        "starting_allele_note": "Sickle-cell pathogenic allele c.20A>T ('A' on GRCh38 '+' strand; GTG Val on '-' coding strand) installed onto GRCh38 flank. Direct reversion A>T is a transversion outside classical ABE/CBE — demonstrating Prime Editing (whereas ABE A>G creates the benign Hb-Makassar GCG Ala variant).",
        "default_mode": "prime_editing",
        "frame": 2,
        "coding_strand": "-",
        "sibling_repos": ["artificial-womb-models", "regen-workbench"],
        "catalog_study_ids": ["prime-2019", "sickle-beacon-risto-2026"],
        "recommended_modalities": ["prime_editing", "abe"],
        "summary": "Classic transversion benchmark: shows why Prime Editing is needed for direct T->A reversion while classical ABE can only convert sickle Val to benign Makassar Ala.",
    },
    {
        "id": "ar-promoter-tss",
        "label": "AR canonical promoter TSS (-300..+150 bp)",
        "gene": "AR",
        "transcript": "ENST00000374690",
        "chromosome": "X",
        "start": 67543721,
        "end": 67544171,
        "target_genomic_pos": 67544021,
        "gene_strand": "+",
        "expected_grch38_base": "A",
        "starting_base": "A",
        "target_alt": "G",
        "tss_position": 301,
        "starting_allele_note": "Exact GRCh38 promoter window (-300 to +150 bp around canonical TSS at pos 301 on '+' strand) for reversible CRISPRi (dCas9-KRAB / CRISPRoff) silencing studies in dermal papilla cells.",
        "default_mode": "crispri",
        "frame": None,
        "coding_strand": "+",
        "sibling_repos": ["anagen"],
        "catalog_study_ids": [],
        "recommended_modalities": ["crispri", "adar_rna"],
        "summary": "Androgen receptor (AR) promoter window for exploring localized, reversible dermal-papilla transcriptional repression in androgenetic alopecia.",
    },
    {
        "id": "dkk1-promoter-tss",
        "label": "DKK1 canonical promoter TSS (-300..+150 bp)",
        "gene": "DKK1",
        "transcript": "ENST00000373970",
        "chromosome": "10",
        "start": 52313981,
        "end": 52314431,
        "target_genomic_pos": 52314281,
        "gene_strand": "+",
        "expected_grch38_base": "G",
        "starting_base": "G",
        "target_alt": "A",
        "tss_position": 301,
        "starting_allele_note": "Exact GRCh38 promoter window (-300 to +150 bp around canonical TSS at pos 301 on '+' strand) for reversible CRISPRi modulation of DHT-induced Wnt inhibitor DKK1.",
        "default_mode": "crispri",
        "frame": None,
        "coding_strand": "+",
        "sibling_repos": ["anagen"],
        "catalog_study_ids": [],
        "recommended_modalities": ["crispri", "adar_rna"],
        "summary": "Dickkopf-1 (DKK1) Wnt-inhibitor promoter window relevant to dermal papilla trichogenicity and anagen-phase maintenance.",
    },
    {
        "id": "b2m-exon1-splice",
        "label": "B2M exon 1 splice donor (HLA class I KO for hypoimmune grafts)",
        "gene": "B2M",
        "transcript": "ENST00000648006",
        "chromosome": "15",
        "start": 44711555,
        "end": 44711675,
        "target_genomic_pos": 44711615,
        "gene_strand": "+",
        "expected_grch38_base": "T",
        "starting_base": "T",
        "target_alt": "C",
        "expected_splice_donor_gt": True,
        "starting_allele_note": "Exact GRCh38 reference sequence; target pos 61 is the 'T' of the canonical GT splice donor immediately 3' of B2M exon 1. ABE T>C (antisense A>G) disrupts splicing to eliminate HLA class I without DSBs.",
        "default_mode": "base_editing",
        "frame": None,
        "coding_strand": "+",
        "sibling_repos": ["bioprinting-workbench", "regen-workbench"],
        "catalog_study_ids": [],
        "recommended_modalities": ["abe", "cbe", "prime_editing"],
        "summary": "Beta-2-microglobulin (B2M) exon 1 splice-donor knockout target used in DSB-free multiplexed hypoimmunogenic iPSC/bioprinted tissue engineering.",
    },
    {
        "id": "ciita-exon3-splice",
        "label": "CIITA exon 3 splice donor (HLA class II KO for hypoimmune grafts)",
        "gene": "CIITA",
        "transcript": "ENST00000324288",
        "chromosome": "16",
        "start": 10895706,
        "end": 10895826,
        "target_genomic_pos": 10895766,
        "gene_strand": "+",
        "expected_grch38_base": "T",
        "starting_base": "T",
        "target_alt": "C",
        "expected_splice_donor_gt": True,
        "starting_allele_note": "Exact GRCh38 reference sequence; target pos 61 is the 'T' of the canonical GT splice donor immediately 3' of CIITA exon 3. ABE T>C (antisense A>G) silences HLA class II transactivation cleanly in multiplex edits alongside B2M.",
        "default_mode": "base_editing",
        "frame": None,
        "coding_strand": "+",
        "sibling_repos": ["bioprinting-workbench", "regen-workbench"],
        "catalog_study_ids": [],
        "recommended_modalities": ["abe", "cbe", "prime_editing"],
        "summary": "Class II Major Histocompatibility Complex Transactivator (CIITA) exon 3 splice donor paired with B2M in multiplexed universal-donor graft designs.",
    },
    {
        "id": "srd5a2-exon1-splice",
        "label": "SRD5A2 exon 1 splice donor (5-alpha-reductase type II KO)",
        "gene": "SRD5A2",
        "transcript": "ENST00000622030",
        "chromosome": "2",
        "start": 31580558,
        "end": 31580678,
        "target_genomic_pos": 31580618,
        "gene_strand": "-",
        "expected_grch38_base": "A",
        "starting_base": "A",
        "target_alt": "G",
        "expected_splice_donor_gt": True,
        "starting_allele_note": "Exact GRCh38 reference sequence (SRD5A2 is on the '-' strand); forward-strand A>G converts the '-' coding-strand exon 1 GT splice donor to GC to disrupt local testosterone-to-DHT conversion.",
        "default_mode": "base_editing",
        "frame": None,
        "coding_strand": "-",
        "sibling_repos": ["anagen"],
        "catalog_study_ids": [],
        "recommended_modalities": ["abe", "crispri", "adar_rna"],
        "summary": "Steroid 5-alpha-reductase type II (SRD5A2) exon 1 splice donor benchmark for hair-follicle / dermal-papilla androgen pathway modeling (finasteride pharmacological target).",
    },
    {
        "id": "oca2-rs1800407",
        "label": "OCA2 c.1256G>A (p.Arg419Gln, rs1800407 iris pigmentation)",
        "gene": "OCA2",
        "transcript": "ENST00000354638",
        "chromosome": "15",
        "start": 27985112,
        "end": 27985232,
        "target_genomic_pos": 27985172,
        "gene_strand": "-",
        "expected_grch38_base": "C",
        "starting_base": "C",
        "target_alt": "T",
        "expected_ref_codon": "CGG",
        "starting_allele_note": "Exact GRCh38 reference allele 'C' ('G' on '-' coding strand, CGG p.419Arg); CBE C>T installs the common green/hazel-associated missense allele CAG (p.419Gln). Contrasts permanent CBE editing against reversible ocular pigmentation approaches.",
        "default_mode": "base_editing",
        "frame": 2,
        "coding_strand": "-",
        "sibling_repos": ["reversible-iris-color-change"],
        "catalog_study_ids": [],
        "recommended_modalities": ["small_molecule_tyr", "crispri", "cbe", "prime_editing"],
        "summary": "Coding missense variant in melanosomal P-protein (OCA2) modulating human iris color alongside the HERC2 rs12913832 enhancer; provides a verified forward-strand CBE benchmark.",
    },
    {
        "id": "apoc3-ivs2-splice",
        "label": "APOC3 IVS2+1G>A (rs138326449 cardioprotective CBE splice KO)",
        "gene": "APOC3",
        "transcript": "ENST00000227667",
        "chromosome": "11",
        "start": 116830578,
        "end": 116830698,
        "target_genomic_pos": 116830638,
        "gene_strand": "+",
        "expected_grch38_base": "G",
        "starting_base": "G",
        "target_alt": "A",
        "expected_splice_donor_gt": True,
        "starting_allele_note": "Exact GRCh38 reference sequence; target pos 61 is the 'G' of the canonical exon 2 GT splice donor. CBE G>A (antisense C>T) installs the naturally occurring cardioprotective rs138326449 loss-of-function splice variant lowering triglycerides.",
        "default_mode": "base_editing",
        "frame": None,
        "coding_strand": "+",
        "sibling_repos": ["geroscience-compound-atlas", "regen-workbench"],
        "catalog_study_ids": ["pcsk9-vereve102-humans-2026"],
        "recommended_modalities": ["cbe", "prime_editing", "crispri"],
        "summary": "Human cardioprotective lipid-lowering splice-donor variant (APOC3 IVS2+1G>A, rs138326449) modeled as a liver LNP cytosine base-editing (CBE) benchmark alongside PCSK9 ABE.",
    },
    {
        "id": "idua-w402x-adar",
        "label": "IDUA c.1205G>A (p.Trp402Ter Hurler ADAR / ABE benchmark)",
        "gene": "IDUA",
        "transcript": "ENST00000514224",
        "chromosome": "4",
        "start": 1002687,
        "end": 1002807,
        "target_genomic_pos": 1002747,
        "gene_strand": "+",
        "expected_grch38_base": "G",
        "starting_base": "A",
        "target_alt": "G",
        "expected_ref_codon": "TGG",
        "starting_allele_note": "Hurler syndrome (MPS-IH) pathogenic nonsense allele c.1205G>A ('A' on '+' coding strand, UAG stop codon) installed onto GRCh38 flank. Optimal 5'-UAG context (ADAR preference 1.0) serves as the canonical LEAPER reversible RNA-editing benchmark (Qu et al., 2019) as well as an ABE A>G correction site.",
        "default_mode": "adar_rna",
        "frame": 2,
        "coding_strand": "+",
        "sibling_repos": ["regen-workbench"],
        "catalog_study_ids": [],
        "recommended_modalities": ["adar_rna", "abe", "prime_editing"],
        "summary": "Canonical alpha-L-iduronidase (IDUA W402X) premature stop codon benchmarked in endogenous ADAR RNA editing (LEAPER) and eVLP/ABE fibroblast correction.",
    },
    {
        "id": "cftr-f508del-prime",
        "label": "CFTR c.1521_1523delCTT (p.Phe508del 3-bp Prime insertion)",
        "gene": "CFTR",
        "transcript": "ENST00000003084",
        "chromosome": "7",
        "start": 117559531,
        "end": 117559654,
        "target_genomic_pos": 117559591,
        "gene_strand": "+",
        "expected_grch38_base": "T",
        "starting_base": "T",
        "starting_deletion_length": 3,
        "target_alt": "TCTT",
        "starting_allele_note": "Cystic fibrosis pathogenic 3-bp deletion c.1521_1523delCTT (p.Phe508del, rs113993960) installed onto GRCh38 flank (removing 'CTT' immediately 3' of anchor pos 61 'T'). Replacing anchor 'T' with 'TCTT' models a 3-bp Prime Editing insertion restoring wild-type ATCTTT (Ile507-Phe508) — outside single-base ABE/CBE chemistry.",
        "default_mode": "prime_editing",
        "frame": None,
        "coding_strand": "+",
        "sibling_repos": ["artificial-womb-models", "regen-workbench"],
        "catalog_study_ids": ["prime-2019"],
        "recommended_modalities": ["prime_editing"],
        "summary": "Most common cystic fibrosis deletion (CFTR F508del); benchmarks multi-base 3-bp insertion pegRNA/epegRNA geometry where classical base editors cannot restore the missing codon.",
    },
    {
        "id": "oca2-promoter-tss",
        "label": "OCA2 canonical promoter TSS (-300..+150 bp, '-' strand CRISPRi)",
        "gene": "OCA2",
        "transcript": "ENST00000354638",
        "chromosome": "15",
        "start": 28099165,
        "end": 28099615,
        "target_genomic_pos": 28099315,
        "gene_strand": "-",
        "expected_grch38_base": "C",
        "starting_base": "C",
        "target_alt": "T",
        "tss_position": 151,
        "starting_allele_note": "Exact GRCh38 promoter window (-300 to +150 bp relative to '-' strand canonical TSS at pos 151, chr15:28099315) for modeling reversible CRISPRi / CRISPRoff transcriptional repression of OCA2 without permanent DNA sequence mutation.",
        "default_mode": "crispri",
        "frame": None,
        "coding_strand": "-",
        "sibling_repos": ["reversible-iris-color-change"],
        "catalog_study_ids": [],
        "recommended_modalities": ["crispri", "small_molecule_tyr", "adar_rna"],
        "summary": "OCA2 melanosomal P-protein promoter window providing a reversible epigenetic/CRISPRi benchmark for iris melanin modulation on the minus strand.",
    },
    {
        "id": "fgfr3-g380r-cgbe",
        "label": "FGFR3 c.1138G>C (p.Gly380Arg achondroplasia CGBE C>G)",
        "gene": "FGFR3",
        "transcript": "ENST00000440486",
        "species": "human",
        "species_label": "Homo sapiens",
        "assembly": "GRCh38",
        "chromosome": "4",
        "start": 1804332,
        "end": 1804452,
        "target_genomic_pos": 1804392,
        "gene_strand": "+",
        "expected_grch38_base": "G",
        "starting_base": "C",
        "target_alt": "G",
        "expected_ref_codon": "GGG",
        "starting_allele_note": "Achondroplasia transversion allele c.1138G>C (rs28931614, CGG p.380Arg) installed onto GRCh38 flank to model C->G CGBE correction back to wild-type GGG (p.380Gly). Target cytosine sits in a 5'-CCG-3' (CCN) motif preferred by hA3G-OPTI-CGBE (Yuan et al., 2021) alongside Prime Editing.",
        "default_mode": "base_editing",
        "frame": 0,
        "coding_strand": "+",
        "sibling_repos": ["artificial-womb-models", "regen-workbench"],
        "catalog_study_ids": ["prime-2019"],
        "recommended_modalities": ["cgbe", "prime_editing"],
        "summary": "Canonical human C->G transversion correction target (FGFR3 G380R) benchmarking hA3G-OPTI-CGBE CCN motif targeting against Prime Editing.",
    },
    {
        "id": "osals-p171-cbe",
        "label": "OsALS p.Pro171Ser (rice IRGSP-1.0 herbicide-tolerance CBE)",
        "gene": "OsALS",
        "transcript": "Os02t0510200-01",
        "species": "oryza_sativa",
        "species_label": "Oryza sativa",
        "assembly": "IRGSP-1.0",
        "chromosome": "2",
        "start": 18236570,
        "end": 18236690,
        "target_genomic_pos": 18236630,
        "gene_strand": "+",
        "expected_grch38_base": "C",
        "starting_base": "C",
        "target_alt": "T",
        "expected_ref_codon": "CCC",
        "starting_allele_note": "Exact Oryza sativa Japonica (IRGSP-1.0) OsALS Pro171 codon CCC; CBE C>T converts CCC(P) to TCC(S) (or P171F with pos+1 bystander), the canonical cereal herbicide-tolerance base-editing benchmark (cf. Zong et al., 2017).",
        "default_mode": "base_editing",
        "frame": 0,
        "coding_strand": "+",
        "sibling_repos": ["rural-florida-agriculture", "habitat-resource-sandbox"],
        "catalog_study_ids": ["plant-cbe-2017", "plant-cbe-offtargets-2019"],
        "recommended_modalities": ["cbe", "prime_editing"],
        "summary": "Rice acetolactate synthase (OsALS Pro171) cytosine base-editing benchmark illustrating clonal crop protoplast/callus trait engineering.",
    },
    {
        "id": "ossd1-exon1-splice",
        "label": "OsSD1 exon 1 splice donor (rice IRGSP-1.0 semi-dwarf ABE KO)",
        "gene": "OsSD1",
        "transcript": "Os01t0883800-02",
        "species": "oryza_sativa",
        "species_label": "Oryza sativa",
        "assembly": "IRGSP-1.0",
        "chromosome": "1",
        "start": 38382964,
        "end": 38383084,
        "target_genomic_pos": 38383024,
        "gene_strand": "+",
        "expected_grch38_base": "T",
        "starting_base": "T",
        "target_alt": "C",
        "expected_splice_donor_gt": True,
        "starting_allele_note": "Exact Oryza sativa Japonica (IRGSP-1.0) OsSD1 (GA20ox2) exon 1 GT splice donor; ABE T>C (antisense A>G) disrupts splicing to produce the Green Revolution semi-dwarf compact canopy phenotype relevant to vertical hydroponic racks and closed habitats.",
        "default_mode": "base_editing",
        "frame": None,
        "coding_strand": "+",
        "sibling_repos": ["rural-florida-agriculture", "habitat-resource-sandbox"],
        "catalog_study_ids": ["plant-cbe-2017"],
        "recommended_modalities": ["abe", "cbe", "prime_editing"],
        "summary": "Rice Green Revolution gibberellin oxidase (OsSD1 / GA20ox2) splice-donor knockout benchmark for compact controlled-environment crop architecture.",
    },
    {
        "id": "trac-exon1-splice",
        "label": "TRAC exon 1 splice donor (TCR-alpha KO for hypoimmune T-cell / iPSC grafts)",
        "gene": "TRAC",
        "transcript": "ENST00000611116",
        "species": "human",
        "species_label": "Homo sapiens",
        "assembly": "GRCh38",
        "chromosome": "14",
        "start": 22547720,
        "end": 22547840,
        "target_genomic_pos": 22547780,
        "gene_strand": "+",
        "expected_grch38_base": "T",
        "starting_base": "T",
        "target_alt": "C",
        "expected_splice_donor_gt": True,
        "starting_allele_note": "Exact GRCh38 reference sequence; target pos 61 is the 'T' of the canonical GT splice donor immediately 3' of TRAC exon 1 (chr14:22547779-22547780). Completes the canonical B2M + CIITA + TRAC universal-donor multiplex knockout triad (Webber et al., 2019).",
        "default_mode": "base_editing",
        "frame": None,
        "coding_strand": "+",
        "sibling_repos": ["bioprinting-workbench", "regen-workbench"],
        "catalog_study_ids": ["car-t-pik3cd-2026"],
        "recommended_modalities": ["abe", "cbe", "prime_editing"],
        "summary": "T-cell receptor alpha constant (TRAC) exon 1 splice-donor knockout benchmark completing the DSB-free B2M + CIITA + TRAC universal-donor triad.",
    },
    {
        "id": "angptl3-q135-istop",
        "label": "ANGPTL3 c.403C>T (p.Gln135Ter cardioprotective CBE iSTOP knockout)",
        "gene": "ANGPTL3",
        "transcript": "ENST00000371129",
        "species": "human",
        "species_label": "Homo sapiens",
        "assembly": "GRCh38",
        "chromosome": "1",
        "start": 62597909,
        "end": 62598029,
        "target_genomic_pos": 62597969,
        "gene_strand": "+",
        "expected_grch38_base": "C",
        "starting_base": "C",
        "target_alt": "T",
        "expected_ref_codon": "CAA",
        "starting_allele_note": "Exact GRCh38 reference sequence inside ANGPTL3 exon 1; pos 61 is the first 'C' of codon 135 CAA (p.Gln135), immediately followed by CAA (p.Gln136). CBE C>T installs a premature stop (p.Gln135Ter) to lower LDL and triglycerides without DSBs, completing the PCSK9 + APOC3 + ANGPTL3 liver-lipid triad.",
        "default_mode": "base_editing",
        "frame": 0,
        "coding_strand": "+",
        "sibling_repos": ["geroscience-compound-atlas", "regen-workbench"],
        "catalog_study_ids": ["pcsk9-vereve102-humans-2026"],
        "recommended_modalities": ["cbe", "prime_editing", "crispri"],
        "summary": "Cardioprotective liver angiopoietin-like 3 (ANGPTL3 Gln135) premature-stop CBE (iSTOP) knockout target rich in exon 1 CAA/CAG stop sites.",
    },
    {
        "id": "pah-r408w-prime",
        "label": "PAH c.1222C>T (p.Arg408Trp PKU liver ABE / Prime / twinPE target)",
        "gene": "PAH",
        "transcript": "ENST00000553106",
        "species": "human",
        "species_label": "Homo sapiens",
        "assembly": "GRCh38",
        "chromosome": "12",
        "start": 102840433,
        "end": 102840553,
        "target_genomic_pos": 102840493,
        "gene_strand": "-",
        "expected_grch38_base": "G",
        "starting_base": "A",
        "target_alt": "G",
        "expected_ref_codon": "CGG",
        "starting_allele_note": "Most common phenylketonuria (PKU) pathogenic allele c.1222C>T ('A' on GRCh38 '+' strand; TGG p.408Trp on '-' coding strand) installed onto GRCh38 exon 12 flank. Models ABE A>G correction (or Prime/twinPE Bxb1 exon replacement) back to wild-type CGG (p.408Arg) in liver hepatocytes.",
        "default_mode": "base_editing",
        "frame": 0,
        "coding_strand": "-",
        "sibling_repos": ["regen-workbench", "artificial-womb-models"],
        "catalog_study_ids": ["cps1-case-2025", "prime-2019"],
        "recommended_modalities": ["abe", "prime_editing"],
        "summary": "Phenylalanine hydroxylase (PAH R408W) recurrent liver metabolic-disease benchmark supporting ABE, epegRNA Prime Editing, and twinPE Bxb1 landing-pad modeling.",
    },
    {
        "id": "aavs1-ppp1r12c-intron1",
        "label": "AAVS1 / PPP1R12C intron 1 Bxb1 attB landing pad (twinPE 38-bp knock-in)",
        "gene": "PPP1R12C",
        "transcript": "ENST00000263433",
        "species": "human",
        "species_label": "Homo sapiens",
        "assembly": "GRCh38",
        "chromosome": "19",
        "start": 55115640,
        "end": 55115880,
        "target_genomic_pos": 55115760,
        "gene_strand": "-",
        "expected_grch38_base": "C",
        "starting_base": "C",
        "target_alt": "C",
        "starting_allele_note": "Exact GRCh38 AAVS1 intron 1 window; starting sequence is the unmutated reference. target_alt repeats the reference base because twinPE installs a 38-bp Bxb1 attB payload (span 116..125) instead of a single substitution.",
        "default_mode": "twinpe",
        "frame": None,
        "coding_strand": "+",
        "twinpe_edit_start": 116,
        "twinpe_edit_end": 125,
        "twinpe_payload_preset": "bxb1_attb_38bp",
        "twinpe_overlap_length": 20,
        "sibling_repos": ["regen-workbench", "bioprinting-workbench"],
        "catalog_study_ids": ["twinpe-anzalone-2022"],
        "recommended_modalities": ["prime_editing"],
        "summary": "AAVS1 safe-harbor intron 1 of PPP1R12C used as an in-silico twinPE benchmark: paired nickases insert the minimal 38-bp Bxb1 attB landing pad over a 10-bp span for subsequent serine-integrase cargo integration.",
    },
    {
        "id": "ccr5-exon3-twinpe",
        "label": "CCR5 exon 3 delta-32 twinPE deletion",
        "gene": "CCR5",
        "transcript": "ENST00000292303",
        "species": "human",
        "species_label": "Homo sapiens",
        "assembly": "GRCh38",
        "chromosome": "3",
        "start": 46373348,
        "end": 46373588,
        "target_genomic_pos": 46373468,
        "gene_strand": "+",
        "expected_grch38_base": "T",
        "starting_base": "T",
        "target_alt": "T",
        "expected_ref_codon": "TTC",
        "starting_allele_note": "Exact GRCh38 CCR5 exon 3 window; starting sequence is the unmutated reference. target_alt repeats the reference base because twinPE deletes the 32-bp span 109..140 (the natural CCR5 delta-32 frameshift) rather than making a single substitution.",
        "default_mode": "twinpe",
        "frame": 2,
        "coding_strand": "+",
        "twinpe_edit_start": 109,
        "twinpe_edit_end": 140,
        "twinpe_payload_preset": None,
        "twinpe_overlap_length": 20,
        "sibling_repos": ["regen-workbench", "bioprinting-workbench"],
        "catalog_study_ids": ["twinpe-anzalone-2022"],
        "recommended_modalities": ["prime_editing"],
        "summary": "CCR5 exon 3 in-silico twinPE benchmark deleting exactly 32 bp (delta-32) to recreate the natural frameshift allele associated with HIV-1 resistance and to model paired-flap excision geometry.",
    },
)


def _request_json(path: str, payload: dict[str, Any] | None = None, retries: int = 3) -> tuple[Any, bytes]:
    url = f"{ENSEMBL_BASE}{path}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Accept": "application/json", "User-Agent": USER_AGENT}
    if data is not None:
        headers["Content-Type"] = "application/json"
    last_err: Exception | None = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, data=data, headers=headers)
            with urllib.request.urlopen(req, timeout=25) as resp:
                raw = resp.read()
            return json.loads(raw.decode("utf-8")), raw
        except Exception as err:
            last_err = err
            if attempt + 1 < retries:
                time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"Ensembl request failed after {retries} attempts for {url}: {last_err}")


def fetch_all() -> tuple[dict[str, Any], dict[str, Any]]:
    software, _ = _request_json("/info/software")
    release = software.get("release")

    # Group Ensembl REST batch requests by species (human GRCh38 + oryza_sativa IRGSP-1.0)
    by_species_query: dict[tuple[str, str], dict[str, Any]] = {}
    batch_digests: dict[str, dict[str, Any]] = {}
    species_groups: dict[str, list[str]] = {}
    for s in LOCUS_SPECS:
        sp = s.get("species", "human")
        q = f"{s['chromosome']}:{s['start']}..{s['end']}:1"
        species_groups.setdefault(sp, []).append(q)
    for sp, regions in species_groups.items():
        batch_data, batch_raw = _request_json(f"/sequence/region/{sp}", payload={"regions": regions})
        batch_digests[sp] = {
            "endpoint": f"{ENSEMBL_BASE}/sequence/region/{sp}",
            "region_count": len(regions),
            "response_sha256": hashlib.sha256(batch_raw).hexdigest(),
        }
        for item in batch_data:
            by_species_query[(sp, item["query"])] = item

    loci_records: list[dict[str, Any]] = []
    provenance_entries: list[dict[str, Any]] = []

    for spec in LOCUS_SPECS:
        sp = spec.get("species", "human")
        sp_label = spec.get("species_label", "Homo sapiens")
        assembly = spec.get("assembly", "GRCh38")
        query = f"{spec['chromosome']}:{spec['start']}..{spec['end']}:1"
        item = by_species_query.get((sp, query))
        if item is None:
            raise RuntimeError(f"Missing Ensembl batch response for {spec['id']} ({sp} {query})")
        grch38_seq = item["seq"].upper()
        expected_len = spec["end"] - spec["start"] + 1
        if len(grch38_seq) != expected_len:
            raise RuntimeError(f"{spec['id']}: expected len {expected_len}, got {len(grch38_seq)}")

        pos_1based = spec["target_genomic_pos"] - spec["start"] + 1
        actual_ref_base = grch38_seq[pos_1based - 1]
        if actual_ref_base != spec["expected_grch38_base"]:
            raise RuntimeError(
                f"{spec['id']}: expected GRCh38 base '{spec['expected_grch38_base']}' at chr{spec['chromosome']}:{spec['target_genomic_pos']}, got '{actual_ref_base}'"
            )

        coding_strand = spec.get("coding_strand", "+")
        if "expected_ref_codon" in spec and spec["frame"] is not None:
            frame = spec["frame"]
            if coding_strand == "+":
                coding_seq = grch38_seq
                idx0 = pos_1based - 1
            else:
                coding_seq = reverse_complement(grch38_seq)
                idx0 = len(grch38_seq) - pos_1based
            c_start = frame + ((idx0 - frame) // 3) * 3
            actual_codon = coding_seq[c_start : c_start + 3]
            if actual_codon != spec["expected_ref_codon"]:
                raise RuntimeError(
                    f"{spec['id']}: expected ref codon {spec['expected_ref_codon']} at frame={frame} ({coding_strand}), got {actual_codon}"
                )

        if spec.get("expected_splice_donor_gt"):
            idx0 = pos_1based - 1
            if spec["gene_strand"] == "+":
                dinuc = grch38_seq[idx0 : idx0 + 2] if actual_ref_base == "G" else grch38_seq[idx0 - 1 : idx0 + 1]
            else:
                rc_seq = reverse_complement(grch38_seq)
                rc_idx0 = len(grch38_seq) - pos_1based
                dinuc = rc_seq[rc_idx0 : rc_idx0 + 2] if rc_seq[rc_idx0] == "G" else rc_seq[rc_idx0 - 1 : rc_idx0 + 1]
            if dinuc != "GT":
                raise RuntimeError(f"{spec['id']}: expected canonical splice donor GT, got {dinuc}")

        # Extra sanity check on COL7A1 c.5047..5052 coding motif (CGAAAT)
        if spec["id"] == "col7a1-c5047c-t":
            coding_6 = reverse_complement(grch38_seq[pos_1based - 6 : pos_1based])
            if coding_6 != "CGAAAT":
                raise RuntimeError(f"COL7A1 c.5047..5052 coding motif check failed: got {coding_6}")
            assert STANDARD_CODON_TABLE[coding_6[:3]] == "R" and STANDARD_CODON_TABLE[coding_6[3:]] == "N"

        # Install declared starting allele (wild-type GRCh38, point mutant, or short pathogenic deletion for Prime insertion benchmarks)
        del_len = int(spec.get("starting_deletion_length", 0))
        if del_len > 0:
            expected_wildtype_span = grch38_seq[pos_1based - 1 : pos_1based - 1 + 1 + del_len]
            if expected_wildtype_span != spec["target_alt"]:
                raise RuntimeError(
                    f"{spec['id']}: expected GRCh38 wild-type span '{spec['target_alt']}' at pos {pos_1based}, got '{expected_wildtype_span}'"
                )
            starting_seq = grch38_seq[: pos_1based - 1] + spec["starting_base"] + grch38_seq[pos_1based + del_len :]
        else:
            starting_seq = grch38_seq[: pos_1based - 1] + spec["starting_base"] + grch38_seq[pos_1based:]

        seq_sha = hashlib.sha256(grch38_seq.encode("utf-8")).hexdigest()
        record: dict[str, Any] = {
            "id": spec["id"],
            "label": spec["label"],
            "gene": spec["gene"],
            "transcript": spec["transcript"],
            "species": spec.get("species", "human"),
            "species_label": sp_label,
            "assembly": assembly,
            "chromosome": spec["chromosome"],
            "genomic_start": spec["start"],
            "genomic_end": spec["end"],
            "target_genomic_pos": spec["target_genomic_pos"],
            "gene_strand": spec["gene_strand"],
            "position": pos_1based,
            "grch38_reference_base": actual_ref_base,
            "starting_base": spec["starting_base"],
            "target_alt": spec["target_alt"],
            "grch38_reference_sequence": grch38_seq,
            "grch38_sequence_sha256": seq_sha,
            "starting_sequence": starting_seq,
            "starting_allele_note": spec["starting_allele_note"],
            "default_mode": spec["default_mode"],
            "frame": spec["frame"],
            "coding_strand": coding_strand,
            "tss_position": spec.get("tss_position"),
            "twinpe_edit_start": spec.get("twinpe_edit_start"),
            "twinpe_edit_end": spec.get("twinpe_edit_end"),
            "twinpe_payload_preset": spec.get("twinpe_payload_preset"),
            "twinpe_overlap_length": spec.get("twinpe_overlap_length"),
            "sibling_repos": spec["sibling_repos"],
            "catalog_study_ids": spec["catalog_study_ids"],
            "recommended_modalities": spec["recommended_modalities"],
            "summary": spec["summary"],
        }
        loci_records.append(record)
        provenance_entries.append(
            {
                "id": spec["id"],
                "species": sp_label,
                "assembly": assembly,
                "ensembl_id": item.get("id"),
                "query": query,
                "url": f"{ENSEMBL_BASE}/sequence/region/{sp}/{query}?content-type=application/json",
                "length": len(grch38_seq),
                "grch38_sequence_sha256": seq_sha,
                "verified_ref_base": actual_ref_base,
            }
        )

    retrieved_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    loci_doc = {
        "schema_id": "baseevidence-loci-catalog/1",
        "assembly": "GRCh38 + IRGSP-1.0",
        "ensembl_release": release,
        "retrieved_at_utc": retrieved_at,
        "notes": [
            "All flanking genomic sequences were retrieved verbatim from Ensembl REST API (Homo sapiens GRCh38 and Oryza sativa IRGSP-1.0 forward '+' strand).",
            "For disease-correction benchmarks, starting_sequence installs the declared variant allele onto the exact reference flank so tools model reversing the mutation back to wild-type; grch38_reference_sequence preserves the unmodified reference.",
        ],
        "loci": loci_records,
    }
    prov_doc = {
        "schema_id": "baseevidence-loci-provenance/1",
        "source": "Ensembl REST API (rest.ensembl.org)",
        "assembly": "GRCh38 + IRGSP-1.0",
        "ensembl_release": release,
        "retrieved_at_utc": retrieved_at,
        "batch_endpoint": f"{ENSEMBL_BASE}/sequence/region/human",
        "batch_response_sha256": batch_digests["human"]["response_sha256"],
        "batch_responses_by_species": batch_digests,
        "entries": provenance_entries,
    }
    return loci_doc, prov_doc


def main() -> int:
    loci_doc, prov_doc = fetch_all()
    data_dir = REPO_ROOT / "data"
    loci_path = data_dir / "loci.json"
    prov_path = data_dir / "loci_provenance.json"
    loci_path.write_text(json.dumps(loci_doc, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    prov_path.write_text(json.dumps(prov_doc, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print(f"Wrote {len(loci_doc['loci'])} verified GRCh38 loci (Ensembl release {loci_doc['ensembl_release']}) to {loci_path.relative_to(REPO_ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
