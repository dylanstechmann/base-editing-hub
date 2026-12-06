"""Fetch verified Europe PMC metadata for the 10-paper additive modality supplement.

Writes:
  - data/modalities_supplement.json (schema_id: baseevidence-modalities-supplement/1)
  - data/modalities_epmc_provenance.json (schema_id: baseevidence-modalities-provenance/1)

Intentionally keeps provenance out of data/*receipt*.json so the byte-pinned
20 Europe PMC receipts and settlement-005..007 pins remain untouched.
"""

from __future__ import annotations

import hashlib
import json
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
EPMC_SEARCH = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
USER_AGENT = "base-editing-hub/0.4 (personal hobby computational biology toolkit)"

PAPER_SPECS: tuple[dict[str, Any], ...] = (
    {
        "id": "crisproff-nunez-2021",
        "pmid": "33838111",
        "expected_doi": "10.1016/j.cell.2021.03.025",
        "modality": "crispri_epigenetic",
        "stage": "human_cells",
        "model": "Human cell lines and iPSC-derived neurons (in vitro)",
        "target_tissue": "Cultured human cells / iPSC-derived neurons",
        "sibling_repos": ["reversible-iris-color-change", "anagen", "regen-workbench"],
        "functional_scope": "Demonstrates transient dCas9-DNMT3A-3L-KRAB (CRISPRoff) epigenetic silencing persisting across cell divisions without DNA sequence mutation, reversible via TET1-based CRISPRon.",
        "limits": "In vitro cell-culture and iPSC-derived neuron data; in vivo adult tissue delivery (cornea/iris stroma, dermal papilla) and multi-year persistence/reversal in vivo remain separate engineering problems.",
    },
    {
        "id": "adar-leaper-qu-2019",
        "pmid": "31308540",
        "expected_doi": "10.1038/s41587-019-0178-z",
        "modality": "adar_rna",
        "stage": "human_cells",
        "model": "Human primary cells and cell lines (in vitro)",
        "target_tissue": "Cultured human cells (including Hurler syndrome primary fibroblasts)",
        "sibling_repos": ["reversible-iris-color-change", "anagen", "regen-workbench"],
        "functional_scope": "Recruits endogenous human ADAR enzymes using engineered antisense RNAs (arRNAs, LEAPER) to catalyze reversible mRNA A->I(G) editing without delivering exogenous Cas or deaminase proteins.",
        "limits": "Transient mRNA-level editing requires ongoing oligo exposure for sustained phenotypic effect; bystander adenosines in the dsRNA duplex and endogenous ADAR expression levels constrain efficiency.",
    },
    {
        "id": "evlp-banskota-2022",
        "pmid": "35021064",
        "expected_doi": "10.1016/j.cell.2021.12.021",
        "modality": "evlp_delivery",
        "stage": "animal",
        "model": "Mouse liver, brain, and retina (in vivo) plus cultured cells",
        "target_tissue": "Liver, CNS, and retinal pigment epithelium (mouse)",
        "sibling_repos": ["regen-workbench", "reversible-iris-color-change", "anagen"],
        "functional_scope": "Fourth-generation engineered virus-like particles (eVLPs) package pre-assembled base-editor RNPs for transient in vivo protein delivery, sharply reducing DNA off-target exposure compared with persistent viral/plasmid expression.",
        "limits": "Preclinical mouse and cell benchmarks; manufacturing scale-up, envelope immunogenicity on repeat dosing, and human clinical safety are not established by this paper.",
    },
    {
        "id": "embryo-dsb-zuccaro-2020",
        "pmid": "33125898",
        "expected_doi": "10.1016/j.cell.2020.10.025",
        "modality": "cas9_dsb_boundary",
        "stage": "human_cells",
        "model": "Pre-implantation human embryos (research-only in vitro study)",
        "target_tissue": "Early cleavage-stage human embryos (in vitro research)",
        "sibling_repos": ["artificial-womb-models"],
        "functional_scope": "Documents frequent allele-specific chromosomal loss, segmental deletions, and unresolved double-strand breaks after Cas9 nuclease cleavage at EYS in early human embryos, explaining why embryo-editing research shifted away from DSB nucleases.",
        "limits": "Investigates Cas9 nuclease DSB failure modes in research embryos; does not establish safe clinical germline editing by any modality, and PGT selection remains strictly lower-risk when unaffected embryos exist.",
    },
    {
        "id": "spg-spry-walton-2020",
        "pmid": "32217751",
        "expected_doi": "10.1126/science.aba8853",
        "modality": "cas_pam_engineering",
        "stage": "human_cells",
        "model": "Human cell lines (HEK293T) base-editing and nuclease assays",
        "target_tissue": "Cultured human cells",
        "sibling_repos": ["regen-workbench", "reversible-iris-color-change", "anagen"],
        "functional_scope": "Engineers SpG (NGN PAM) and near-PAMless SpRY (NRN/NYN PAM) Cas9 scaffolds, expanding accessible base-editing target windows across genomic loci lacking canonical NGG PAMs.",
        "limits": "Relaxed PAM recognition widens the pool of candidate Cas-dependent genomic off-target loci and can cause plasmid self-editing; requires off-target profiling per target.",
    },
    {
        "id": "epeg-nelson-2022",
        "pmid": "34608327",
        "expected_doi": "10.1038/s41587-021-01039-7",
        "modality": "prime_editing",
        "stage": "human_cells",
        "model": "Human cell lines and primary fibroblasts (in vitro)",
        "target_tissue": "Cultured human cells and primary patient fibroblasts",
        "sibling_repos": ["regen-workbench", "artificial-womb-models", "bioprinting-workbench"],
        "functional_scope": "Adds structured 3' RNA motifs (e.g., tevopreQ1, mpknot) to pegRNAs (epegRNAs) to prevent 3' exonuclease degradation of the PBS/RTT extension, substantially improving prime-editing efficiency across point substitutions and indels.",
        "limits": "In vitro cell-line and fibroblast data; large ~6.3 kb prime-editor payload delivery in vivo remains separate from epegRNA stability.",
    },
    {
        "id": "pemax-chen-2021",
        "pmid": "34653350",
        "expected_doi": "10.1016/j.cell.2021.09.018",
        "modality": "prime_editing",
        "stage": "human_cells",
        "model": "Human cell lines, iPSCs, primary T cells, and fibroblasts (in vitro)",
        "target_tissue": "Cultured human cells, iPSCs, and primary T cells",
        "sibling_repos": ["regen-workbench", "artificial-womb-models", "bioprinting-workbench"],
        "functional_scope": "Identifies DNA mismatch repair (MMR) as a key antagonist of prime editing and introduces transient dominant-negative MLH1dn co-expression (PE4/PE5) plus optimized PEmax architecture to boost prime-editing efficiency and edit:indel purity.",
        "limits": "In vitro human cell benchmarks; transient MMR suppression requires careful safety/mutagenesis evaluation for clinical translation and adds cargo complexity in vivo.",
    },
    {
        "id": "cgbe-yuan-2021",
        "pmid": "34385461",
        "expected_doi": "10.1038/s41467-021-25217-y",
        "modality": "cgbe_aybe",
        "stage": "human_cells",
        "model": "Human cell lines (HEK293T, HeLa, K562, U2OS, in vitro)",
        "target_tissue": "Cultured human cells",
        "sibling_repos": ["regen-workbench", "artificial-womb-models"],
        "functional_scope": "Systematically optimizes C-to-G base editors (OPTI-CGBEs combining engineered deaminase variants and uracil-DNA glycosylase/BER modules) and maps sequence-context preferences (5'-W-C-W motifs) for DSB-free C->G transversions.",
        "limits": "Strong target-motif sequence-context dependence, residual C->T/C->A and indel byproducts at non-preferred motifs, and cultured cell-line scope without whole-genome in vivo safety profiling.",
    },
    {
        "id": "twinpe-anzalone-2022",
        "pmid": "34887556",
        "expected_doi": "10.1038/s41587-021-01133-w",
        "modality": "prime_editing",
        "stage": "human_cells",
        "model": "Human cell lines (HEK293T, HeLa, K562, U2OS; in vitro)",
        "target_tissue": "Cultured human cells",
        "sibling_repos": ["regen-workbench", "bioprinting-workbench", "artificial-womb-models"],
        "functional_scope": "Uses paired opposite-strand pegRNAs (twinPE) synthesizing complementary 3' DNA flaps to install programmable large deletions, exon replacements, 38-bp Bxb1 attB/attP landing pads for 5.6 kb gene-sized recombinase integration, and a 40 kb IDS/IDS2 inversion without double-strand breaks.",
        "limits": "In vitro human cell-line demonstrations; co-delivery of prime editor, two epegRNAs, Bxb1 integrase, and donor DNA increases cargo complexity for in vivo translation.",
    },
    {
        "id": "multiplex-tcell-webber-2019",
        "pmid": "31745080",
        "expected_doi": "10.1038/s41467-019-13007-6",
        "modality": "multiplex_base_editing",
        "stage": "human_cells",
        "model": "Primary human T cells (ex vivo)",
        "target_tissue": "Primary human T cells (TRAC, B2M, PDCD1)",
        "sibling_repos": ["bioprinting-workbench", "regen-workbench"],
        "functional_scope": "Demonstrates simultaneous triple-gene splice-site base editing (TRAC, B2M, PDCD1) in primary human T cells achieving >90% protein knockout per locus with undetectable ddPCR chromosomal translocations compared with Cas9 nuclease cleavage (linked Author Correction PMID 31811147).",
        "limits": "Ex vivo primary human T-cell engineering; Cas-independent DNA/RNA off-target screening and long-term clinical safety remain required per editor variant.",
    },
)


def _fetch_epmc(pmids: list[str], retries: int = 3) -> tuple[dict[str, Any], bytes, str]:
    query = " OR ".join(f"EXT_ID:{p}" for p in pmids)
    url = f"{EPMC_SEARCH}?format=json&resultType=core&pageSize=25&query={urllib.parse.quote(query)}"
    last_err: Exception | None = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"Accept": "application/json", "User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=25) as resp:
                raw = resp.read()
            return json.loads(raw.decode("utf-8")), raw, url
        except Exception as err:
            last_err = err
            if attempt + 1 < retries:
                time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"Europe PMC query failed: {last_err}")


def main() -> int:
    pmids = [spec["pmid"] for spec in PAPER_SPECS]
    data, raw, url = _fetch_epmc(pmids)
    hits = data.get("resultList", {}).get("result", [])
    by_pmid = {str(h.get("pmid")): h for h in hits if h.get("pmid")}

    records: list[dict[str, Any]] = []
    prov_entries: list[dict[str, Any]] = []

    for spec in PAPER_SPECS:
        pmid = spec["pmid"]
        hit = by_pmid.get(pmid)
        if hit is None:
            raise RuntimeError(f"Europe PMC did not return PMID {pmid} ({spec['id']})")
        doi = (hit.get("doi") or "").strip().lower()
        if doi != spec["expected_doi"].lower():
            raise RuntimeError(f"{spec['id']}: expected DOI {spec['expected_doi']}, got {doi!r}")

        pmcid = hit.get("pmcid")
        title = (hit.get("title") or "").rstrip(".")
        journal = (hit.get("journalInfo", {}).get("journal", {}).get("medlineAbbreviation") or hit.get("journalTitle") or "").strip()
        year = str(hit.get("pubYear") or "")
        authors = (hit.get("authorString") or "").strip()
        first_author = authors.split(",")[0].strip() if authors else ""
        source_url = f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/"

        records.append(
            {
                "id": spec["id"],
                "pmid": pmid,
                "pmcid": pmcid,
                "doi": doi,
                "title": title,
                "first_author": first_author,
                "journal": journal,
                "year": year,
                "is_open_access": hit.get("isOpenAccess") == "Y",
                "source_url": source_url,
                "source_report": f"{first_author} et al., {journal} {year} (PMID {pmid})",
                "stage": spec["stage"],
                "modality": spec["modality"],
                "model": spec["model"],
                "target_tissue": spec["target_tissue"],
                "sibling_repos": spec["sibling_repos"],
                "functional_scope": spec["functional_scope"],
                "limits": spec["limits"],
                "access_level": "Europe PMC indexed metadata retrieved live; additive modality supplement (separate from byte-pinned 23-study core catalog)",
            }
        )
        prov_entries.append(
            {
                "id": spec["id"],
                "pmid": pmid,
                "pmcid": pmcid,
                "doi": doi,
                "title": title,
                "is_open_access": hit.get("isOpenAccess") == "Y",
                "pubmed_url": source_url,
            }
        )

    retrieved_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    supp_doc = {
        "schema_id": "baseevidence-modalities-supplement/1",
        "retrieved_at_utc": retrieved_at,
        "notes": [
            "Additive primary-literature supplement covering CRISPRoff/CRISPRi, LEAPER ADAR RNA editing, eVLP delivery, embryo Cas9 DSB chromosomal loss, SpG/SpRY PAM scaffolds, epegRNAs, PE4/PE5/PEmax MMR inhibition, OPTI-CGBE C->G transversion editing, twinPE/Bxb1 integration, and DSB-free multiplex T-cell editing.",
            "Kept separate from byte-pinned data/studies.json (23 core studies) and data/outcomes.json (54 observations) so historical settlement digests remain unchanged.",
        ],
        "studies": records,
    }
    prov_doc = {
        "schema_id": "baseevidence-modalities-provenance/1",
        "source": "Europe PMC REST API (ebi.ac.uk)",
        "retrieved_at_utc": retrieved_at,
        "query_url": url,
        "response_sha256": hashlib.sha256(raw).hexdigest(),
        "response_bytes": len(raw),
        "entries": prov_entries,
    }

    data_dir = REPO_ROOT / "data"
    (data_dir / "modalities_supplement.json").write_text(json.dumps(supp_doc, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    (data_dir / "modalities_epmc_provenance.json").write_text(json.dumps(prov_doc, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print(f"Wrote {len(records)} verified Europe PMC modality papers (sha256={prov_doc['response_sha256'][:12]}...)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
