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
        "starting_allele_note": "Recurrent RDEB nonsense allele c.5047C>T ('A' on GRCh38 '+' strand; TGA stop on '-' coding strand) installed onto GRCh38 flank to model ABE A>G correction. The nearby '+'-strand 'A' at pos 56 (c.5052, chr3:48580581) is the exact silent Asn->Asn bystander reported by Sheriff et al. (2022).",
        "default_mode": "base_editing",
        "frame": None,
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
        "starting_allele_note": "LCA16 nonsense allele c.158G>A ('T' on GRCh38 '+' strand; TAG stop on '-' coding strand) installed onto GRCh38 flank to model ABE T>C correction back to TGG (p.Trp53) as in Kabra et al. (2023).",
        "default_mode": "base_editing",
        "frame": None,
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
        "starting_allele_note": "Sickle-cell pathogenic allele c.20A>T ('A' on GRCh38 '+' strand; GTG Val on '-' coding strand) installed onto GRCh38 flank. Direct reversion A>T is a transversion outside classical ABE/CBE — demonstrating Prime Editing (whereas ABE A>G creates the benign Hb-Makassar GCG Ala variant).",
        "default_mode": "prime_editing",
        "frame": None,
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
        "sibling_repos": ["anagen"],
        "catalog_study_ids": [],
        "recommended_modalities": ["crispri", "adar_rna"],
        "summary": "Dickkopf-1 (DKK1) Wnt-inhibitor promoter window relevant to dermal papilla trichogenicity and anagen-phase maintenance.",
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
    regions = [f"{s['chromosome']}:{s['start']}..{s['end']}:1" for s in LOCUS_SPECS]
    batch_data, batch_raw = _request_json("/sequence/region/human", payload={"regions": regions})
    by_query = {item["query"]: item for item in batch_data}

    loci_records: list[dict[str, Any]] = []
    provenance_entries: list[dict[str, Any]] = []

    for spec in LOCUS_SPECS:
        query = f"{spec['chromosome']}:{spec['start']}..{spec['end']}:1"
        item = by_query.get(query)
        if item is None:
            raise RuntimeError(f"Missing Ensembl batch response for {spec['id']} ({query})")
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

        if "expected_ref_codon" in spec and spec["frame"] is not None:
            frame = spec["frame"]
            idx0 = pos_1based - 1
            c_start = frame + ((idx0 - frame) // 3) * 3
            actual_codon = grch38_seq[c_start : c_start + 3]
            if actual_codon != spec["expected_ref_codon"]:
                raise RuntimeError(
                    f"{spec['id']}: expected ref codon {spec['expected_ref_codon']} at frame={frame}, got {actual_codon}"
                )

        # Extra sanity check on COL7A1 c.5047..5052 coding motif (CGAAAT)
        if spec["id"] == "col7a1-c5047c-t":
            coding_6 = reverse_complement(grch38_seq[pos_1based - 6 : pos_1based])
            if coding_6 != "CGAAAT":
                raise RuntimeError(f"COL7A1 c.5047..5052 coding motif check failed: got {coding_6}")
            assert STANDARD_CODON_TABLE[coding_6[:3]] == "R" and STANDARD_CODON_TABLE[coding_6[3:]] == "N"

        # Install declared starting base (identical to GRCh38 ref for wild-type loci, mutant base for disease-correction loci)
        starting_seq = grch38_seq[: pos_1based - 1] + spec["starting_base"] + grch38_seq[pos_1based:]

        seq_sha = hashlib.sha256(grch38_seq.encode("utf-8")).hexdigest()
        record: dict[str, Any] = {
            "id": spec["id"],
            "label": spec["label"],
            "gene": spec["gene"],
            "transcript": spec["transcript"],
            "assembly": "GRCh38",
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
            "tss_position": spec.get("tss_position"),
            "sibling_repos": spec["sibling_repos"],
            "catalog_study_ids": spec["catalog_study_ids"],
            "recommended_modalities": spec["recommended_modalities"],
            "summary": spec["summary"],
        }
        loci_records.append(record)
        provenance_entries.append(
            {
                "id": spec["id"],
                "ensembl_id": item.get("id"),
                "query": query,
                "url": f"{ENSEMBL_BASE}/sequence/region/human/{query}?content-type=application/json",
                "length": len(grch38_seq),
                "grch38_sequence_sha256": seq_sha,
                "verified_ref_base": actual_ref_base,
            }
        )

    retrieved_at = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    loci_doc = {
        "schema_id": "baseevidence-loci-catalog/1",
        "assembly": "GRCh38",
        "ensembl_release": release,
        "retrieved_at_utc": retrieved_at,
        "notes": [
            "All flanking genomic sequences were retrieved verbatim from Ensembl REST API (GRCh38 forward '+' strand).",
            "For disease-correction benchmarks, starting_sequence installs the single declared variant allele onto the exact GRCh38 flank so tools model reversing the mutation back to wild-type; grch38_reference_sequence preserves the unmodified reference.",
        ],
        "loci": loci_records,
    }
    prov_doc = {
        "schema_id": "baseevidence-loci-provenance/1",
        "source": "Ensembl REST API (rest.ensembl.org)",
        "assembly": "GRCh38",
        "ensembl_release": release,
        "retrieved_at_utc": retrieved_at,
        "batch_endpoint": f"{ENSEMBL_BASE}/sequence/region/human",
        "batch_response_sha256": hashlib.sha256(batch_raw).hexdigest(),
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
