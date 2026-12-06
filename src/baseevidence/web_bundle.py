"""Deterministic data-bundle compiler for the static GitHub Pages web explorer."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from baseevidence.audit import load
from baseevidence.oligo_design import load_vector_profiles
from baseevidence.site_analysis import EDITOR_PRESETS

BUNDLE_SCHEMA_ID = "baseevidence-web-bundle/1"
DEFAULT_BUNDLE_RELPATH = "docs/data/hub-bundle.json"

# Direct map from core & supplement study IDs to committed OA full-text case studies (16 reviews total; 18 study keys)
STUDY_REVIEW_PATHS: dict[str, str] = {
    "cbe-2016": "case-studies/FOUNDATIONAL_METHODS_REVIEW.md",
    "abe-2017": "case-studies/FOUNDATIONAL_METHODS_REVIEW.md",
    "prime-2019": "case-studies/FOUNDATIONAL_METHODS_REVIEW.md",
    "cbe-fidelity-2020": "case-studies/CBE_FIDELITY_REVIEW.md",
    "abe8e-y149v-2026": "case-studies/ABE8E_Y149V_REVIEW.md",
    "col7a1-rdeb-2022": "case-studies/COL7A1_REVIEW.md",
    "kcnj13-retina-2023": "case-studies/KCNJ13_REVIEW.md",
    "progeria-mice-2021": "case-studies/PROGERIA_REVIEW.md",
    "pcsk9-macaques-2021": "case-studies/MACAQUE_REVIEW.md",
    "car-t-pik3cd-2026": "case-studies/CART_PIK3CD_REVIEW.md",
    "evlp-banskota-2022": "case-studies/EVLP_BANSKOTA_2022_REVIEW.md",
    "epeg-nelson-2022": "case-studies/EPEG_NELSON_2022_REVIEW.md",
    "pemax-chen-2021": "case-studies/PEMAX_CHEN_2021_REVIEW.md",
    "cgbe-yuan-2021": "case-studies/CGBE_YUAN_2021_REVIEW.md",
    "twinpe-anzalone-2022": "case-studies/TWINPE_ANZALONE_2022_REVIEW.md",
    "multiplex-tcell-webber-2019": "case-studies/MULTIPLEX_TCELL_WEBBER_2019_REVIEW.md",
    "eepassige-pandey-2024": "case-studies/EEPASSIGE_PANDEY_2024_REVIEW.md",
    "abe8e-richter-2020": "case-studies/ABE8E_RICHTER_2020_REVIEW.md",
}

MODALITY_MATRIX: list[dict[str, Any]] = [
    {
        "id": "abe",
        "name": "Adenine Base Editor (ABE)",
        "category": "dna_base_editing",
        "changes": ["A>G", "T>C"],
        "edit_types": ["transition"],
        "dsb_risk": "minimal",
        "reversible": False,
        "works_post_mitotic": True,
        "delivery_fit": ["lnp_liver", "ex_vivo_rnp", "aav_split", "evlp"],
        "payload_kb": 4.9,
        "summary": "High-efficiency A·T -> G·C transition editor without double-strand breaks; clinical phase 1 precedents in PCSK9 (VERVE-102, YOLT-101) and ex vivo HBG1/HBG2 (BEACON).",
        "key_tradeoff": "Bystander As in the editing window (mitigated by narrowed variants like ABE8e-Y149V); permanent DNA change.",
        "reference": "Gaudelli et al., Nature 2017; Sun et al., 2026",
    },
    {
        "id": "cbe",
        "name": "Cytosine Base Editor (CBE)",
        "category": "dna_base_editing",
        "changes": ["C>T", "G>A"],
        "edit_types": ["transition", "stop_knockout"],
        "dsb_risk": "minimal",
        "reversible": False,
        "works_post_mitotic": True,
        "delivery_fit": ["lnp_liver", "ex_vivo_rnp", "aav_split", "evlp", "plant_protoplast"],
        "payload_kb": 5.1,
        "summary": "C·G -> T·A transition editor enabling splice disruption and premature-stop knockouts (CAG/CAA/CGA -> stop) without double-strand breaks.",
        "key_tradeoff": "Early BE3 variants showed Cas-independent DNA/RNA C->U off-targets; engineered YE1/R33A variants cut DNA off-targets 10-100x.",
        "reference": "Komor et al., Nature 2016; Doman et al., Nat Biotechnol 2020",
    },
    {
        "id": "cgbe_aybe",
        "name": "Transversion Base Editors (CGBE / AYBE)",
        "category": "dna_base_editing",
        "changes": ["C>G", "G>C", "A>C", "A>T", "T>G", "T>A"],
        "edit_types": ["transversion"],
        "dsb_risk": "low",
        "reversible": False,
        "works_post_mitotic": True,
        "delivery_fit": ["ex_vivo_rnp", "lnp_liver"],
        "payload_kb": 5.2,
        "summary": "Deaminase + DNA glycosylase (UNG/MPG) fusions catalyzing select transversions via base-excision repair.",
        "key_tradeoff": "Higher sequence-context sensitivity, lower product purity, and slightly more indels than classical ABE/CBE.",
        "reference": "Kurt et al., Nat Biotechnol 2021; Yuan et al., Nat Commun 2021 (PMID 34385461); Tong et al., Nat Biotechnol 2023",
        "pubmed_url": "https://pubmed.ncbi.nlm.nih.gov/34385461/",
    },
    {
        "id": "prime_editing",
        "name": "Prime Editing (PE2 / PE3 / PEmax)",
        "category": "prime_editing",
        "changes": ["all_12_substitutions", "small_insertions", "small_deletions"],
        "edit_types": ["transition", "transversion", "indel"],
        "dsb_risk": "minimal",
        "reversible": False,
        "works_post_mitotic": True,
        "delivery_fit": ["ex_vivo_rnp", "lnp_liver", "evlp", "aav_split"],
        "payload_kb": 6.3,
        "summary": "Nickase + reverse transcriptase + pegRNA writes any point substitution (including sickle HBB E6V transversion) or small indel with clean bystander avoidance.",
        "key_tradeoff": "Large ~6.3 kb cargo complicates AAV delivery; requires pegRNA PBS/RTT optimization and mismatch-repair tuning (PE4/PE5).",
        "reference": "Anzalone et al., Nature 2019; Chen et al., Cell 2021 (PMID 34653350); Nelson et al., Nat Biotechnol 2022 (PMID 34608327)",
        "pubmed_url": "https://pubmed.ncbi.nlm.nih.gov/34608327/",
    },
    {
        "id": "crispri_epigenetic",
        "name": "CRISPRi / CRISPRa / CRISPRoff (Epigenetic)",
        "category": "epigenetic_editing",
        "changes": ["transcriptional_silencing", "transcriptional_activation"],
        "edit_types": ["reversible_knockdown", "activation"],
        "dsb_risk": "none",
        "reversible": True,
        "works_post_mitotic": True,
        "delivery_fit": ["ex_vivo_rnp", "lnp_liver", "aav_split", "local_ocular_dermal"],
        "payload_kb": 4.8,
        "summary": "Catalytically dead Cas9 (dCas9) + KRAB/DNMT3A/3L/TET1/VP64 modulates gene expression without altering genomic DNA sequence.",
        "key_tradeoff": "Large protein payload for ocular/dermal delivery; transient CRISPRi fades without sustained expression while CRISPRoff requires targeted CRISPRon to reverse.",
        "reference": "Gilbert et al., Cell 2013; Nunez et al., Cell 2021 (PMID 33838111)",
        "pubmed_url": "https://pubmed.ncbi.nlm.nih.gov/33838111/",
    },
    {
        "id": "adar_rna",
        "name": "ADAR RNA Base Editing (LEAPER / REPAIR)",
        "category": "rna_editing",
        "changes": ["RNA_A>I(G)"],
        "edit_types": ["reversible_knockdown", "transition"],
        "dsb_risk": "none",
        "reversible": True,
        "works_post_mitotic": True,
        "delivery_fit": ["local_ocular_dermal", "lnp_liver", "oligo_depot"],
        "payload_kb": 0.2,
        "summary": "Recruits endogenous ADAR enzymes using short antisense RNAs (arRNA) to edit mRNA A->I (read as G) transiently; reverses naturally as mRNA turns over.",
        "key_tradeoff": "Strong 5'-U/A/C >> 5'-G preference; requires repeat dosing or sustained depot; bystander As in dsRNA duplex must be suppressed.",
        "reference": "Cox et al., Science 2017; Qu et al., Nat Biotechnol 2019 (PMID 31308540)",
        "pubmed_url": "https://pubmed.ncbi.nlm.nih.gov/31308540/",
    },
    {
        "id": "small_molecule_oligo",
        "name": "Small-Molecule / ASO / siRNA Pharmacology",
        "category": "non_crispr_baseline",
        "changes": ["enzyme_inhibition", "mrna_knockdown"],
        "edit_types": ["reversible_knockdown"],
        "dsb_risk": "none",
        "reversible": True,
        "works_post_mitotic": True,
        "delivery_fit": ["local_ocular_dermal", "oligo_depot", "oral_systemic"],
        "payload_kb": 0.01,
        "summary": "Baseline reversible comparator (e.g., thiamidol-class reversible TYR inhibitors or TYR/OCA2 ASO depots in iris stroma) achieving uniform tissue diffusion.",
        "key_tradeoff": "Requires continuous dosing; cannot permanently cure monogenic loss-of-function mutations.",
        "reference": "reversible-iris-color-change & anagen sibling tracks",
    },
]

APPLICATION_BRIDGES: list[dict[str, Any]] = [
    {
        "id": "iris-color-change",
        "title": "Reversible Iris Color Change",
        "sibling_repos": ["reversible-iris-color-change"],
        "doc_path": "applications/iris-color-change.md",
        "featured_loci": ["herc2-rs12913832", "oca2-rs1800407", "oca2-promoter-tss", "tyr-c1205g-a"],
        "verdict": "Reversible small-molecule TYR inhibition & transient RNA/ASO knockdown outrank permanent DNA base editing whenever bidirectional reversibility and uniform appearance are required.",
        "key_question": "How do partial delivery and permanent DNA mosaicism create sectoral heterochromia compared with diffusible reversible inhibitors?",
    },
    {
        "id": "balding-and-hair-follicles",
        "title": "Balding & Hair Follicle Regeneration",
        "sibling_repos": ["anagen"],
        "doc_path": "applications/balding-and-hair-follicles.md",
        "featured_loci": ["ar-promoter-tss", "dkk1-promoter-tss", "srd5a2-exon1-splice", "col7a1-c5047c-t"],
        "verdict": "Ex vivo editing of expanded dermal papilla cells / follicle germs avoids the ~3-4 mm in vivo dermal delivery barrier and allows intended-only QC prior to grafting.",
        "key_question": "Which CRISPRi promoter windows repress AR or Wnt-inhibitor DKK1 without permanent systemic anti-androgen exposure?",
    },
    {
        "id": "regenerative-medicine-and-aging",
        "title": "Regenerative Medicine & Aging",
        "sibling_repos": ["regen-workbench", "geroscience-compound-atlas", "bioprinting-workbench"],
        "doc_path": "applications/regenerative-medicine-and-aging.md",
        "featured_loci": [
            "pcsk9-exon1-splice",
            "apoc3-ivs2-splice",
            "angptl3-q135-istop",
            "b2m-exon1-splice",
            "ciita-exon3-splice",
            "trac-exon1-splice",
            "pah-r408w-prime",
            "idua-w402x-adar",
            "cftr-f508del-prime",
            "fgfr3-g380r-cgbe",
            "lmna-c1824c-t",
            "col7a1-c5047c-t",
            "kcnj13-c158g-a",
            "aavs1-ppp1r12c-intron1",
            "ccr5-exon3-twinpe",
        ],
        "verdict": "Strong fit for single-locus protective liver targets (PCSK9), ex vivo engineered/hypoimmunogenic grafts (COL7A1, KCNJ13), and transient CRISPRa reprogramming — not whole-genome mosaic aging write-back.",
        "key_question": "Where does single-locus monogenic repair end and somatic mosaicism (~40 mutations/year/adult stem cell) begin?",
    },
    {
        "id": "artificial-wombs-and-ivf",
        "title": "Artificial Wombs & Pre-Implantation IVF",
        "sibling_repos": ["artificial-womb-models"],
        "doc_path": "applications/artificial-wombs-and-ivf.md",
        "featured_loci": ["hbb-e6v-rs334", "cftr-f508del-prime", "pah-r408w-prime", "fgfr3-g380r-cgbe", "hbg1-promoter-bcl11a"],
        "verdict": "PGT embryo selection avoids editor off-targets for heterozygous monogenic risks; nickase base/prime editing literature addresses Cas9 DSB chromothripsis while embryo GOTI SNVs and mosaicism remain key hurdles.",
        "key_question": "Why did embryo research move from Cas9 nucleases to high-fidelity base and prime editors (e.g., ABE8e-Y149V GOTI benchmarks)?",
    },
    {
        "id": "crops-and-habitats",
        "title": "Crops & Controlled Habitats",
        "sibling_repos": ["rural-florida-agriculture", "habitat-resource-sandbox"],
        "doc_path": "applications/crops-and-habitats.md",
        "featured_loci": ["osals-p171-cbe", "ossd1-exon1-splice"],
        "verdict": "Clonal crop regeneration bypasses human delivery limits for compact/stress-tolerant traits, while remaining strictly separate from physical ECLSS power, water, and O2 conservation models.",
        "key_question": "What did rice WGS off-target sequencing (Jin 2019) teach the entire base-editing field about CBE vs ABE Cas-independent SNVs?",
    },
]


def _sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def audit_modalities_supplement(repo_root: str | Path | None = None) -> dict[str, Any]:
    """Validate data/modalities_supplement.json against data/modalities_epmc_provenance.json."""
    root = Path(repo_root).resolve() if repo_root is not None else Path(__file__).resolve().parents[2]
    supp_path = root / "data" / "modalities_supplement.json"
    prov_path = root / "data" / "modalities_epmc_provenance.json"
    supp_doc, supp_sha = load(supp_path)
    prov_doc, prov_sha = load(prov_path)

    if supp_doc.get("schema_id") != "baseevidence-modalities-supplement/1":
        raise ValueError("Unexpected modalities_supplement schema_id")
    if prov_doc.get("schema_id") != "baseevidence-modalities-provenance/1":
        raise ValueError("Unexpected modalities_epmc_provenance schema_id")

    studies = supp_doc.get("studies", [])
    prov_by_id = {e["id"]: e for e in prov_doc.get("entries", [])}
    if not studies or set(prov_by_id) != {s["id"] for s in studies}:
        raise ValueError("Modalities supplement IDs do not match Europe PMC provenance entries")

    by_modality: dict[str, int] = {}
    by_repo: dict[str, int] = {}
    for st in studies:
        pe = prov_by_id[st["id"]]
        if st["pmid"] != pe["pmid"] or st["doi"] != pe["doi"]:
            raise ValueError(f"PMID/DOI mismatch for {st['id']}")
        if not str(st.get("source_url", "")).startswith("https://"):
            raise ValueError(f"Non-HTTPS source_url on {st['id']}")
        by_modality[st["modality"]] = by_modality.get(st["modality"], 0) + 1
        for repo in st.get("sibling_repos", []):
            by_repo[repo] = by_repo.get(repo, 0) + 1

    return {
        "schema_id": "baseevidence-modalities-audit/1",
        "status": "verified",
        "supplement_sha256": supp_sha,
        "provenance_sha256": prov_sha,
        "epmc_response_sha256": prov_doc["response_sha256"],
        "study_count": len(studies),
        "counts_by_modality": dict(sorted(by_modality.items())),
        "counts_by_sibling_repo": dict(sorted(by_repo.items())),
        "studies": [{"id": s["id"], "pmid": s["pmid"], "doi": s["doi"], "modality": s["modality"], "source_report": s["source_report"]} for s in studies],
    }


def build_web_bundle(repo_root: str | Path | None = None) -> dict[str, Any]:
    """Compile the deterministic JSON bundle consumed by docs/index.html."""
    root = Path(repo_root).resolve() if repo_root is not None else Path(__file__).resolve().parents[2]
    studies_path = root / "data" / "studies.json"
    outcomes_path = root / "data" / "outcomes.json"
    loci_path = root / "data" / "loci.json"
    plant_path = root / "data" / "plant_addendum.json"
    mod_supp_path = root / "data" / "modalities_supplement.json"
    vector_profiles_path = root / "data" / "oligo_vector_profiles.json"

    studies_doc, _ = load(studies_path)
    outcomes_doc, _ = load(outcomes_path)
    loci_doc, _ = load(loci_path)
    plant_doc, _ = load(plant_path)
    mod_supp_doc, _ = load(mod_supp_path)
    vector_profiles = load_vector_profiles(vector_profiles_path)
    vector_profiles_public = {k: v for k, v in vector_profiles.items() if k != "_path"}
    for vector in vector_profiles_public["vectors"].values():
        vector.pop("_left_overhang", None)

    obs_by_study: dict[str, list[dict[str, Any]]] = {}
    for obs in outcomes_doc["observations"]:
        obs_by_study.setdefault(obs["study_id"], []).append(obs)

    study_cards = []
    for st in studies_doc["studies"]:
        rows = obs_by_study.get(st["id"], [])
        study_cards.append(
            {
                "id": st["id"],
                "title": st["title"],
                "stage": st["stage"],
                "model": st["model"],
                "target_tissue": st["target_tissue"],
                "intervention_class": st["intervention_class"],
                "source_url": st["source_url"],
                "source_report": st["source_report"],
                "functional_scope": st["functional_scope"],
                "limits": st["limits"],
                "access_level": st["access_level"],
                "observation_count": len(rows),
                "domains": sorted({r["domain"] for r in rows}),
                "signal_roles": sorted({r["signal_role"] for r in rows}),
                "recorded_unit_counts": sum(1 for r in rows if r.get("n_independent_units") is not None),
                "review_path": STUDY_REVIEW_PATHS.get(st["id"]),
            }
        )

    observations_compact = [
        {
            "id": o["id"],
            "study_id": o["study_id"],
            "domain": o["domain"],
            "status": o["status"],
            "signal_role": o["signal_role"],
            "outcome": o["outcome"],
            "comparison_design": o["comparison_design"],
            "endpoint_hierarchy": o["endpoint_hierarchy"],
            "independent_unit": o["independent_unit"],
            "n_independent_units": o["n_independent_units"],
            "follow_up": o["follow_up"],
            "limits": o["limits"],
        }
        for o in outcomes_doc["observations"]
    ]

    presets_out = [
        {
            "name": p.name,
            "cas_scaffold": p.cas_scaffold,
            "pam": p.pam,
            "protospacer_length": p.protospacer_length,
            "window": [p.window_start, p.window_end],
            "chemistries": list(p.chemistries),
            "notes": p.notes,
        }
        for p in EDITOR_PRESETS.values()
    ]

    return {
        "schema_id": BUNDLE_SCHEMA_ID,
        "repo": "base-editing-hub",
        "in_silico_and_literature_only": True,
        "input_digests": {
            "data/studies.json": _sha256_file(studies_path),
            "data/outcomes.json": _sha256_file(outcomes_path),
            "data/loci.json": _sha256_file(loci_path),
            "data/modalities_supplement.json": _sha256_file(mod_supp_path),
            "data/plant_addendum.json": _sha256_file(plant_path),
            "data/oligo_vector_profiles.json": _sha256_file(vector_profiles_path),
        },
        "ensembl_release": loci_doc.get("ensembl_release"),
        "assembly": loci_doc.get("assembly"),
        "counts": {
            "studies": len(study_cards),
            "modality_supplement_studies": len(mod_supp_doc["studies"]),
            "observations": len(observations_compact),
            "recorded_denominators": sum(1 for o in observations_compact if o["n_independent_units"] is not None),
            "undocumented_denominators": sum(1 for o in observations_compact if o["n_independent_units"] is None),
            "loci": len(loci_doc["loci"]),
            "plant_errata_records": len(plant_doc.get("corrections", plant_doc.get("errata", []))),
            "oligo_vector_profiles": len(vector_profiles["vectors"]),
        },
        "editor_presets": presets_out,
        "oligo_vector_profiles": vector_profiles_public,
        "loci": loci_doc["loci"],
        "modalities": MODALITY_MATRIX,
        "modality_supplement_studies": [
            {**st, "review_path": STUDY_REVIEW_PATHS.get(st["id"])}
            for st in mod_supp_doc["studies"]
        ],
        "applications": APPLICATION_BRIDGES,
        "studies": study_cards,
        "observations": observations_compact,
    }


def encode_web_bundle(bundle: dict[str, Any]) -> bytes:
    return (json.dumps(bundle, indent=2, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")


def write_web_bundle(out_path: str | Path | None = None, *, repo_root: str | Path | None = None) -> tuple[Path, bytes]:
    root = Path(repo_root).resolve() if repo_root is not None else Path(__file__).resolve().parents[2]
    target = Path(out_path) if out_path is not None else root / DEFAULT_BUNDLE_RELPATH
    encoded = encode_web_bundle(build_web_bundle(root))
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(encoded)
    return target, encoded


def check_web_bundle(bundle_path: str | Path | None = None, *, repo_root: str | Path | None = None) -> dict[str, Any]:
    root = Path(repo_root).resolve() if repo_root is not None else Path(__file__).resolve().parents[2]
    target = Path(bundle_path) if bundle_path is not None else root / DEFAULT_BUNDLE_RELPATH
    if not target.is_file():
        raise ValueError(f"Web bundle not found: {target}")
    expected = encode_web_bundle(build_web_bundle(root))
    actual = target.read_bytes()
    if actual != expected:
        raise ValueError(f"Web bundle drift detected at {target}; re-run `baseevidence build-web-bundle`")
    return {
        "status": "ok",
        "path": str(target.relative_to(root)) if target.is_relative_to(root) else str(target),
        "bytes": len(actual),
        "sha256": hashlib.sha256(actual).hexdigest(),
    }
