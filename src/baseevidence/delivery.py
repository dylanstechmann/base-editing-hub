"""Quantitative cargo-payload, tissue-barrier, and exposure-window delivery comparator."""

from __future__ import annotations

from typing import Any

SCHEMA_ID = "baseevidence-delivery-fit/1"
SINGLE_AAV_LIMIT_KB = 4.7

DELIVERY_MODALITIES: dict[str, dict[str, Any]] = {
    "abe": {
        "name": "Adenine Base Editor (ABE)",
        "payload_kb": 4.9,
        "reversible": False,
        "cargo_class": "protein_or_mrna",
    },
    "cbe": {
        "name": "Cytosine Base Editor (CBE)",
        "payload_kb": 5.1,
        "reversible": False,
        "cargo_class": "protein_or_mrna",
    },
    "cgbe_aybe": {
        "name": "Transversion Base Editors (CGBE / AYBE)",
        "payload_kb": 5.2,
        "reversible": False,
        "cargo_class": "protein_or_mrna",
    },
    "prime_editing": {
        "name": "Prime Editing (PE2 / PE3 / PEmax)",
        "payload_kb": 6.3,
        "reversible": False,
        "cargo_class": "protein_or_mrna",
    },
    "crispri_epigenetic": {
        "name": "CRISPRi / CRISPRa / CRISPRoff (Epigenetic)",
        "payload_kb": 4.8,
        "reversible": True,
        "cargo_class": "protein_or_mrna",
    },
    "adar_rna": {
        "name": "ADAR RNA Base Editing (LEAPER / arRNA)",
        "payload_kb": 0.2,
        "reversible": True,
        "cargo_class": "short_rna_oligo",
    },
    "small_molecule_oligo": {
        "name": "Small-Molecule / ASO / siRNA Pharmacology",
        "payload_kb": 0.01,
        "reversible": True,
        "cargo_class": "small_mol_or_aso",
    },
}

DELIVERY_TISSUES: dict[str, dict[str, Any]] = {
    "liver": {
        "name": "Liver Hepatocytes (systemic in vivo)",
        "barrier_note": "Fenestrated sinusoidal endothelium (~100-150 nm pores) allows high-efficiency systemic LNP-mRNA and eVLP uptake.",
        "sibling_repos": ["regen-workbench", "geroscience-compound-atlas"],
    },
    "retina_rpe": {
        "name": "Retinal Pigment Epithelium (subretinal local)",
        "barrier_note": "Immune-privileged local compartment accessible via subretinal injection of nanocapsules, eVLPs, or dual AAV; spatial spread stays localized around bleb.",
        "sibling_repos": ["regen-workbench"],
    },
    "iris_stroma": {
        "name": "Anterior Iris Stroma (ocular topical / intracameral)",
        "barrier_note": "Corneal and stromal diffusion barriers make uniform cellular coverage hard for ~70-150 nm particles; partial permanent DNA editing risks visible sectoral mosaicism.",
        "sibling_repos": ["reversible-iris-color-change"],
    },
    "dermal_papilla_hair": {
        "name": "Hair Follicle / Dermal Papilla (~3-4 mm dermis)",
        "barrier_note": "Stratum corneum and ~3-4 mm dermal depth block in vivo macromolecular delivery; ex vivo DP/follicle-germ editing with pre-graft QC avoids the topical barrier.",
        "sibling_repos": ["anagen"],
    },
    "cns_brain": {
        "name": "Central Nervous System (intrathecal / ICV)",
        "barrier_note": "Blood-brain barrier and narrow extracellular space (~40-60 nm) restrict bulk diffusion of ~100-150 nm particles (e.g., Banskota 2022: 53-55% in GFP+ vs 4-6% bulk cortex/mid-brain).",
        "sibling_repos": ["regen-workbench"],
    },
    "ex_vivo_cells": {
        "name": "Ex Vivo Primary Cells / iPSCs / Bioprinted Grafts",
        "barrier_note": "Direct electroporation or eVLP transduction reaches >85-95% of cells and permits clonal intended-only screening before grafting.",
        "sibling_repos": ["bioprinting-workbench", "regen-workbench", "anagen"],
    },
    "preimplantation_embryo": {
        "name": "Pre-Implantation Research Embryo (microinjection)",
        "barrier_note": "Direct microinjection bypasses tissue barriers, but PGT embryo selection avoids editor off-targets and mosaicism whenever unaffected embryos exist.",
        "sibling_repos": ["artificial-womb-models"],
    },
    "plant_protoplast": {
        "name": "Crop Plant Protoplasts / Callus (clonal regeneration)",
        "barrier_note": "Cell-wall bypass via protoplast PEG transfection, biolistics, or Agrobacterium paired with clonal regeneration avoids mammalian delivery constraints.",
        "sibling_repos": ["rural-florida-agriculture", "habitat-resource-sandbox"],
    },
}

DELIVERY_VEHICLES: tuple[dict[str, Any], ...] = (
    {
        "id": "lnp_mrna",
        "name": "Lipid Nanoparticle (LNP-mRNA / sgRNA)",
        "particle_size_nm": "70-100 nm",
        "max_cargo_kb": 12.0,
        "exposure_window": "transient_hours_to_days",
        "dna_integration_risk": "none_mrna_only",
        "compatible_cargos": ("protein_or_mrna", "short_rna_oligo"),
    },
    {
        "id": "evlp_rnp",
        "name": "Engineered Virus-Like Particle (v4 eVLP RNP)",
        "particle_size_nm": "100-150 nm",
        "max_cargo_kb": 10.0,
        "exposure_window": "ultra_transient_hours",
        "dna_integration_risk": "minimal_dna_free_rnp",
        "compatible_cargos": ("protein_or_mrna",),
    },
    {
        "id": "aav_single",
        "name": "Single AAV Vector (<=4.7 kb ITR limit)",
        "particle_size_nm": "~25 nm",
        "max_cargo_kb": SINGLE_AAV_LIMIT_KB,
        "exposure_window": "persistent_months_to_years",
        "dna_integration_risk": "low_nonzero_vector_integration",
        "compatible_cargos": ("protein_or_mrna", "short_rna_oligo"),
    },
    {
        "id": "aav_dual_intein",
        "name": "Dual Split-Intein AAV Vectors",
        "particle_size_nm": "~25 nm",
        "max_cargo_kb": 8.5,
        "exposure_window": "persistent_months_to_years",
        "dna_integration_risk": "low_nonzero_vector_integration",
        "compatible_cargos": ("protein_or_mrna",),
    },
    {
        "id": "ex_vivo_electroporation_rnp",
        "name": "Ex Vivo RNP / mRNA Electroporation (or Microinjection)",
        "particle_size_nm": "direct_physical",
        "max_cargo_kb": 15.0,
        "exposure_window": "ultra_transient_hours",
        "dna_integration_risk": "none_rnp_or_mrna",
        "compatible_cargos": ("protein_or_mrna", "short_rna_oligo"),
    },
    {
        "id": "oligo_depot_small_mol",
        "name": "Small-Molecule / Synthetic Oligo Topical or Depot",
        "particle_size_nm": "<5 nm",
        "max_cargo_kb": 0.5,
        "exposure_window": "reversible_dose_dependent",
        "dna_integration_risk": "none",
        "compatible_cargos": ("short_rna_oligo", "small_mol_or_aso"),
    },
)

# Per-(vehicle_id, tissue_id) biological fit tier and verified study citations
TISSUE_VEHICLE_FIT: dict[tuple[str, str], tuple[str, str, tuple[str, ...]]] = {
    ("lnp_mrna", "liver"): (
        "established_precedent",
        "Clinical phase 1 human precedent (VERVE-102, YOLT-101) and NHP durability benchmarks for liver PCSK9 base editing.",
        ("pcsk9-vereve102-humans-2026", "pcsk9-yolt101-humans-2026", "pcsk9-macaques-2021"),
    ),
    ("evlp_rnp", "liver"): (
        "preclinical_or_conditional",
        "63% mouse liver Pcsk9 editing and 78% protein knockdown with 0 detected CIRCLE-seq off-targets at 1 week; NHP/human PK and repeat-dosing immunity remain open.",
        ("evlp-banskota-2022",),
    ),
    ("aav_dual_intein", "liver"): (
        "preclinical_or_conditional",
        "Transduces hepatocytes well, but persistent DNA expression increases off-target exposure and vector integration risk relative to transient LNP-mRNA or eVLP.",
        ("progeria-mice-2021", "evlp-banskota-2022"),
    ),
    ("aav_single", "liver"): (
        "preclinical_or_conditional",
        "Fits compact RNA/arRNA payloads (<=4.7 kb); prolonged expression elevates off-target/integration considerations vs transient oligos.",
        ("progeria-mice-2021",),
    ),
    ("oligo_depot_small_mol", "liver"): (
        "established_precedent",
        "GalNAc-conjugated ASO/siRNA and synthetic arRNA formats achieve mature, reversible hepatocyte dosing without permanent DNA edits.",
        ("adar-leaper-qu-2019",),
    ),
    ("evlp_rnp", "retina_rpe"): (
        "preclinical_or_conditional",
        "Subretinal v4 ABE7.10-NG-eVLP restored Rpe65 protein and scotopic ERG in rd12 mice with zero residual BE protein at 5 weeks.",
        ("evlp-banskota-2022",),
    ),
    ("lnp_mrna", "retina_rpe"): (
        "preclinical_or_conditional",
        "Nonviral silica/lipid nanocapsules delivered ABE8e mRNA to localized mouse RPE and rescued Kir7.1 ERG c-waves (Kabra 2023).",
        ("kcnj13-retina-2023",),
    ),
    ("aav_dual_intein", "retina_rpe"): (
        "preclinical_or_conditional",
        "High RPE tropism in subretinal bleb; prolonged expression raises bystander/RNA off-target duration vs transient RNP/eVLP.",
        ("evlp-banskota-2022",),
    ),
    ("aav_single", "retina_rpe"): (
        "preclinical_or_conditional",
        "Strong RPE tropism when cargo fits <=4.7 kb (e.g., compact arRNA/U6 guides).",
        ("kcnj13-retina-2023",),
    ),
    ("oligo_depot_small_mol", "retina_rpe"): (
        "preclinical_or_conditional",
        "Intravitreal/subretinal antisense oligos diffuse broadly and stay reversible, requiring repeat maintenance dosing.",
        ("adar-leaper-qu-2019",),
    ),
    ("oligo_depot_small_mol", "iris_stroma"): (
        "established_precedent",
        "Diffusible small-molecule TYR inhibitors or local ASO/arRNA depots provide uniform, reversible pigmentation control without permanent sectoral mosaicism.",
        ("adar-leaper-qu-2019",),
    ),
    ("lnp_mrna", "iris_stroma"): (
        "major_barrier",
        "Poor trans-corneal penetration and uneven anterior-chamber stromal uptake; partial permanent DNA editing risks patchy heterochromia.",
        (),
    ),
    ("evlp_rnp", "iris_stroma"): (
        "major_barrier",
        "~100-150 nm particles face dense iris stromal diffusion barriers and require intraocular injection; no in vivo iris-stroma editing precedent.",
        ("evlp-banskota-2022",),
    ),
    ("aav_dual_intein", "iris_stroma"): (
        "major_barrier",
        "Requires intracameral delivery, risks off-target corneal/trabecular transduction, and persistent expression conflicts with reversibility.",
        (),
    ),
    ("aav_single", "iris_stroma"): (
        "major_barrier",
        "Requires intracameral delivery and carries persistent transduction risk outside target melanocytes.",
        (),
    ),
    ("ex_vivo_electroporation_rnp", "dermal_papilla_hair"): (
        "preclinical_or_conditional",
        "Bypasses the ~3-4 mm dermal barrier by editing expanded dermal papilla cells or follicle germs ex vivo with clonal QC before grafting.",
        ("col7a1-rdeb-2022",),
    ),
    ("oligo_depot_small_mol", "dermal_papilla_hair"): (
        "established_precedent",
        "Topical/intradermal small molecules (e.g., 5-alpha-reductase / androgen modulators) and microneedle oligos stay reversible and avoid permanent systemic effects.",
        ("adar-leaper-qu-2019",),
    ),
    ("lnp_mrna", "dermal_papilla_hair"): (
        "major_barrier",
        "Intact stratum corneum and ~3-4 mm follicle bulb depth severely limit in vivo dermal LNP coverage.",
        (),
    ),
    ("evlp_rnp", "dermal_papilla_hair"): (
        "major_barrier",
        "~100-150 nm eVLPs edit cultured dermal fibroblasts at >95% ex vivo, but face steep dermal-matrix diffusion barriers in vivo.",
        ("evlp-banskota-2022",),
    ),
    ("aav_dual_intein", "dermal_papilla_hair"): (
        "major_barrier",
        "Requires intradermal injection with mosaic follicular coverage and persistent expression.",
        (),
    ),
    ("aav_single", "dermal_papilla_hair"): (
        "major_barrier",
        "Requires intradermal injection and mosaic follicular coverage.",
        (),
    ),
    ("aav_dual_intein", "cns_brain"): (
        "preclinical_or_conditional",
        "~25 nm AAV9/PHP.eB capsids diffuse far better through CNS parenchyma than ~100-150 nm particles, though prolonged expression increases off-target exposure.",
        ("progeria-mice-2021",),
    ),
    ("aav_single", "cns_brain"): (
        "preclinical_or_conditional",
        "Compact ~25 nm AAV capsids fit short RNA cargoes (<=4.7 kb) for broad CNS transduction.",
        ("progeria-mice-2021",),
    ),
    ("evlp_rnp", "cns_brain"): (
        "major_barrier",
        "P0 ICV v4 eVLPs edited 53-55% of transduced GFP+ nuclei but only 4.4-6.1% of bulk cortex/mid-brain due to ~100-150 nm extracellular-space diffusion limits.",
        ("evlp-banskota-2022",),
    ),
    ("lnp_mrna", "cns_brain"): (
        "major_barrier",
        "Standard systemic LNPs do not cross the blood-brain barrier and diffuse poorly through solid brain parenchyma.",
        (),
    ),
    ("oligo_depot_small_mol", "cns_brain"): (
        "established_precedent",
        "Intrathecal ASOs (nusinersen class) achieve clinically validated CNS parenchymal diffusion with reversible repeat dosing.",
        ("adar-leaper-qu-2019",),
    ),
    ("ex_vivo_electroporation_rnp", "ex_vivo_cells"): (
        "established_precedent",
        "Standard clinical/preclinical ex vivo route (BEACON CD34+ HSPC trial, COL7A1 RDEB fibroblasts, iPSC grafts) enabling clonal intended-only QC before transplant.",
        ("sickle-beacon-risto-2026", "col7a1-rdeb-2022", "epeg-nelson-2022"),
    ),
    ("evlp_rnp", "ex_vivo_cells"): (
        "preclinical_or_conditional",
        "Achieved >95% COL7A1 correction in RDEB fibroblasts and 45-60% B2M/CIITA disruption in primary human T cells with minimal viability loss.",
        ("evlp-banskota-2022",),
    ),
    ("lnp_mrna", "ex_vivo_cells"): (
        "preclinical_or_conditional",
        "Gentle ex vivo mRNA transfection option for sensitive primary cells and T cells when electroporation toxicity is limiting.",
        ("col7a1-rdeb-2022",),
    ),
    ("oligo_depot_small_mol", "ex_vivo_cells"): (
        "preclinical_or_conditional",
        "Direct transfection of synthetic arRNA/ASO into primary human cells (e.g., Hurler IDUA W402X fibroblasts in LEAPER).",
        ("adar-leaper-qu-2019",),
    ),
    ("aav_dual_intein", "ex_vivo_cells"): (
        "major_barrier",
        "Unnecessary persistent DNA exposure ex vivo when transient RNP/mRNA electroporation or eVLP achieves higher purity.",
        (),
    ),
    ("aav_single", "ex_vivo_cells"): (
        "major_barrier",
        "Unnecessary persistent DNA exposure ex vivo compared with transient RNP/mRNA/oligo transfection.",
        (),
    ),
    ("ex_vivo_electroporation_rnp", "preimplantation_embryo"): (
        "preclinical_or_conditional",
        "Zygote microinjection of high-fidelity ABE8e-Y149V or PE RNPs avoids Cas9 DSB chromothripsis in research embryos; PGT remains lower-risk for heterozygous clinical risks.",
        ("abe8e-y149v-2026", "embryo-dsb-zuccaro-2020"),
    ),
    ("lnp_mrna", "preimplantation_embryo"): (
        "major_barrier",
        "Zona pellucida blocks standard nanoparticle uptake; research models rely on direct microinjection.",
        ("embryo-dsb-zuccaro-2020",),
    ),
    ("ex_vivo_electroporation_rnp", "plant_protoplast"): (
        "established_precedent",
        "Protoplast PEG/RNP transfection or biolistics with clonal plant regeneration avoids DNA integration and mammalian delivery constraints (Zong 2017, Jin 2019, Tra 2021).",
        ("plant-cbe-2017", "plant-cbe-offtargets-2019"),
    ),
}

TIER_ORDER: dict[str, int] = {
    "established_precedent": 0,
    "preclinical_or_conditional": 1,
    "major_barrier": 2,
    "incompatible": 3,
}


def compare_delivery(
    *,
    modality: str,
    tissue: str,
    require_reversible: bool = False,
) -> dict[str, Any]:
    """Rank delivery vehicles by cargo-size fit, tissue barrier, exposure profile, and primary citations."""
    if modality not in DELIVERY_MODALITIES:
        raise ValueError(f"Unknown modality '{modality}'. Expected one of: {', '.join(sorted(DELIVERY_MODALITIES))}")
    if tissue not in DELIVERY_TISSUES:
        raise ValueError(f"Unknown tissue '{tissue}'. Expected one of: {', '.join(sorted(DELIVERY_TISSUES))}")
    if type(require_reversible) is not bool:
        raise ValueError("require_reversible must be a boolean")

    mod = DELIVERY_MODALITIES[modality]
    tis = DELIVERY_TISSUES[tissue]
    payload_kb = float(mod["payload_kb"])
    reversibility_conflict = require_reversible and not mod["reversible"]

    routes: list[dict[str, Any]] = []
    for veh in DELIVERY_VEHICLES:
        vid = veh["id"]
        cargo_ok = mod["cargo_class"] in veh["compatible_cargos"]
        size_ok = payload_kb <= float(veh["max_cargo_kb"])

        if not cargo_ok:
            tier = "incompatible"
            packaging_status = "incompatible_cargo_class"
            rationale = f"{veh['name']} does not carry {mod['cargo_class']} cargoes."
            citations: tuple[str, ...] = ()
        elif not size_ok:
            tier = "incompatible"
            packaging_status = "exceeds_4.7kb_aav_limit" if vid == "aav_single" else "exceeds_cargo_limit"
            rationale = (
                f"{mod['name']} (~{payload_kb} kb) exceeds the {veh['max_cargo_kb']} kb packaging ceiling of {veh['name']}; "
                "use split-intein dual AAV, LNP-mRNA, or eVLP instead."
            )
            citations = ()
        else:
            packaging_status = "fits_split_intein" if vid == "aav_dual_intein" else "fits"
            if (vid, tissue) in TISSUE_VEHICLE_FIT:
                tier, rationale, citations = TISSUE_VEHICLE_FIT[(vid, tissue)]
            else:
                tier = "incompatible"
                rationale = f"{veh['name']} is not applicable to {tis['name']}."
                citations = ()

        routes.append(
            {
                "vehicle_id": vid,
                "vehicle_name": veh["name"],
                "feasibility_tier": tier,
                "packaging_status": packaging_status,
                "particle_size_nm": veh["particle_size_nm"],
                "max_cargo_kb": veh["max_cargo_kb"],
                "exposure_window": veh["exposure_window"],
                "dna_integration_risk": veh["dna_integration_risk"],
                "rationale": rationale,
                "cited_study_ids": list(citations),
            }
        )

    routes.sort(key=lambda r: (TIER_ORDER[r["feasibility_tier"]], r["vehicle_id"]))

    recommended_reversible = ["small_molecule_oligo", "adar_rna", "crispri_epigenetic"] if reversibility_conflict else []
    return {
        "schema_id": SCHEMA_ID,
        "in_silico_and_literature_only": True,
        "inputs": {
            "modality": modality,
            "modality_name": mod["name"],
            "payload_kb": payload_kb,
            "modality_reversible": mod["reversible"],
            "tissue": tissue,
            "tissue_name": tis["name"],
            "require_reversible": require_reversible,
        },
        "reversibility_conflict": reversibility_conflict,
        "reversibility_note": (
            f"{mod['name']} makes a permanent DNA change and conflicts with require_reversible=True; consider {', '.join(recommended_reversible)}."
            if reversibility_conflict
            else f"{mod['name']} matches the requested reversibility constraint."
        ),
        "tissue_barrier_note": tis["barrier_note"],
        "sibling_repos": list(tis["sibling_repos"]),
        "routes": routes,
        "summary": {
            "established_or_preclinical_routes": sum(
                1 for r in routes if r["feasibility_tier"] in ("established_precedent", "preclinical_or_conditional")
            ),
            "top_route": routes[0]["vehicle_id"] if routes else None,
            "top_route_tier": routes[0]["feasibility_tier"] if routes else None,
            "fits_single_aav": payload_kb <= SINGLE_AAV_LIMIT_KB,
        },
    }
