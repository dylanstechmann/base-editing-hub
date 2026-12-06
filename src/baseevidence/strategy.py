"""Unified end-to-end CRISPR/base/prime/ADAR/CRISPRi target strategy triage engine."""

from __future__ import annotations

from typing import Any

from baseevidence.delivery import DELIVERY_TISSUES, compare_delivery
from baseevidence.prime_editing import analyze_prime_site
from baseevidence.reversible_editors import analyze_adar_rna, analyze_promoter_crispri_a
from baseevidence.site_analysis import analyze_site, get_locus

SCHEMA_ID = "baseevidence-strategy-triage/1"

SEQ_TIER_RANK: dict[str, int] = {
    "strong": 0,
    "pathway_level": 0,
    "moderate": 1,
    "weak": 2,
    "not_applicable": 3,
}

DELIV_TIER_RANK: dict[str, int] = {
    "established_precedent": 0,
    "preclinical_or_conditional": 1,
    "major_barrier": 2,
    "incompatible": 3,
}

MODALITY_TIEBREAK: dict[str, int] = {
    "small_molecule_oligo": 0,
    "abe": 1,
    "cbe": 2,
    "adar_rna": 3,
    "crispri_epigenetic": 4,
    "cgbe_aybe": 5,
    "prime_editing": 6,
}


def infer_default_tissue(locus: dict[str, Any]) -> str:
    """Infer the most representative tissue context for a curated benchmark locus."""
    lid = locus.get("id", "")
    repos = set(locus.get("sibling_repos", []))
    if "rural-florida-agriculture" in repos or "habitat-resource-sandbox" in repos:
        return "plant_protoplast"
    if "reversible-iris-color-change" in repos:
        return "iris_stroma"
    if lid in ("ar-promoter-tss", "dkk1-promoter-tss", "srd5a2-exon1-splice"):
        return "dermal_papilla_hair"
    if lid in ("pcsk9-exon1-splice", "apoc3-ivs2-splice", "angptl3-q135-istop", "pah-r408w-prime"):
        return "liver"
    if lid == "kcnj13-c158g-a":
        return "retina_rpe"
    if lid in ("b2m-exon1-splice", "ciita-exon3-splice", "trac-exon1-splice", "col7a1-c5047c-t", "hbg1-promoter-bcl11a"):
        return "ex_vivo_cells"
    if "artificial-womb-models" in repos:
        return "preimplantation_embryo"
    return "ex_vivo_cells"


def recommend_strategy(
    *,
    locus_id: str | None = None,
    sequence: str | None = None,
    position: int | None = None,
    alt: str | None = None,
    frame: int | None = None,
    coding_strand: str = "+",
    tss_position: int | None = None,
    gene_strand: str = "+",
    tissue: str | None = None,
    require_reversible: bool = False,
    epeg_motif: str | None = "tevopreQ1",
) -> dict[str, Any]:
    """Synthesize sequence geometry, delivery feasibility, and reversibility into a ranked strategy report."""
    locus_meta = None
    if locus_id is not None:
        loc = get_locus(locus_id)
        seq_val = sequence if sequence is not None else loc["starting_sequence"]
        pos_val = position if position is not None else loc["position"]
        alt_val = alt if alt is not None else loc["target_alt"]
        frame_val = frame if frame is not None else loc.get("frame")
        cs_val = loc.get("coding_strand", "+")
        tss_val = tss_position if tss_position is not None else loc.get("tss_position")
        gs_val = loc.get("gene_strand", "+")
        tissue_val = tissue if tissue is not None else infer_default_tissue(loc)
        locus_meta = {
            "id": loc["id"],
            "label": loc["label"],
            "gene": loc["gene"],
            "species": loc.get("species_label") or loc.get("species") or "Homo sapiens",
            "assembly": loc.get("assembly", "GRCh38"),
            "genomic_coordinate": f"chr{loc['chromosome']}:{loc['target_genomic_pos']}",
        }
    else:
        if sequence is None or position is None or alt is None:
            raise ValueError("Provide either locus_id or all of sequence, position, and alt")
        seq_val, pos_val, alt_val = sequence, position, alt
        frame_val, cs_val, tss_val, gs_val = frame, coding_strand, tss_position, gene_strand
        tissue_val = tissue if tissue is not None else "ex_vivo_cells"

    if tissue_val not in DELIVERY_TISSUES:
        raise ValueError(f"Unknown tissue '{tissue_val}'. Expected one of: {', '.join(sorted(DELIVERY_TISSUES))}")

    options: list[dict[str, Any]] = []
    is_single_base_alt = len(alt_val.strip()) == 1

    # 1. DNA Base Editors (ABE / CBE / CGBE)
    if is_single_base_alt:
        site_rep = analyze_site(seq_val, position=pos_val, alt=alt_val, frame=frame_val, coding_strand=cs_val)
        chem = site_rep["chemistry"]
        chem_to_mod = {"ABE": "abe", "CBE": "cbe", "CGBE": "cgbe_aybe", "AYBE": "cgbe_aybe"}
        if chem in chem_to_mod:
            mod_id = chem_to_mod[chem]
            total_c = site_rep["summary"]["total_candidates"]
            zero_b = site_rep["summary"]["zero_bystander_candidates"]
            cgbe_m = site_rep.get("cgbe_motif")
            aybe_ctx = site_rep.get("aybe_context")
            if total_c == 0:
                seq_tier = "not_applicable"
                seq_summary = f"No PAM/window candidates found for {chem}."
            elif chem == "AYBE":
                target_alt = site_rep["alt_base"]
                seq_tier = "weak" if target_alt in ("T", "A") else "moderate"
                caution = " A>G byproduct and lower product purity remain expected." if aybe_ctx is None or aybe_ctx.get("purity_caution") else ""
                tier_note = "A>T is a secondary/weak AYBE product" if target_alt in ("T", "A") else "A>C is the favored AYBE transversion"
                seq_summary = f"{total_c} AYBE candidate(s); {tier_note}, whereas Prime Editing gives cleaner product control.{caution}"
            elif chem == "CGBE" and cgbe_m is not None and not cgbe_m["favorable"]:
                seq_tier = "moderate"
                seq_summary = f"{total_c} CGBE candidate(s), but motif {cgbe_m['triplet']} is non-canonical (Prime Editing often gives higher C->G purity)."
            elif zero_b > 0:
                seq_tier = "strong"
                motif_note = f" ({cgbe_m['motif_class']} motif: {cgbe_m['recommended_editor']})" if cgbe_m else ""
                seq_summary = f"{total_c} {chem} candidate(s) including {zero_b} zero-bystander guide(s){motif_note}."
            else:
                seq_tier = "moderate"
                motif_note = f" ({cgbe_m['motif_class']} motif)" if cgbe_m else ""
                seq_summary = f"{total_c} {chem} candidate(s), all with >=1 window bystander{motif_note}; check bystander codon impact."
            deliv = compare_delivery(modality=mod_id, tissue=tissue_val, require_reversible=require_reversible)
            options.append(_build_option(mod_id, seq_tier, seq_summary, deliv))

    # 2. Prime Editing (works across transitions, transversions, and indels)
    prime_rep = analyze_prime_site(
        seq_val,
        position=pos_val,
        alt=alt_val,
        epeg_motif=epeg_motif,
        frame=frame_val,
        coding_strand=cs_val,
    )
    pe_total = prime_rep["summary"]["total_candidates"]
    pe_clean = prime_rep["summary"]["warning_free_candidates"]
    if pe_total == 0:
        pe_tier = "not_applicable"
        pe_summary = "No pegRNA nicking sites found within default nick-to-edit distance."
    elif pe_clean > 0:
        pe_tier = "strong"
        pe_summary = f"{pe_total} pegRNA candidate(s) ({pe_clean} warning-free; {prime_rep['summary']['candidates_with_pe3_nicks']} with PE3 nicks; edit_type={prime_rep['edit_type']})."
    else:
        pe_tier = "moderate"
        pe_summary = f"{pe_total} pegRNA candidate(s) with minor PBS-GC/5'-C/TTTT cautions (edit_type={prime_rep['edit_type']})."
    pe_deliv = compare_delivery(modality="prime_editing", tissue=tissue_val, require_reversible=require_reversible)
    options.append(_build_option("prime_editing", pe_tier, pe_summary, pe_deliv))

    # 3. Reversible ADAR RNA Editing (when sense transcript base at position is 'A')
    clean_seq = "".join(seq_val.split()).upper()
    ref_base = clean_seq[pos_val - 1]
    if is_single_base_alt and ((cs_val == "+" and ref_base == "A") or (cs_val == "-" and ref_base == "T")):
        adar_rep = analyze_adar_rna(seq_val, position=pos_val, frame=frame_val, coding_strand=cs_val, shield_bystanders=True)
        pref_tier = adar_rep["preference_tier"]
        adar_seq_tier = "strong" if pref_tier == "favorable" else ("moderate" if pref_tier == "moderate" else "weak")
        adar_summary = (
            f"Reversible mRNA A->I(G) triplet {adar_rep['triplet_context']} (score {adar_rep['preference_score']}, {pref_tier}); "
            f"{adar_rep['bystander_count']} duplex bystander(s) ({len(adar_rep['shielded_bystander_positions'])} A-G shielded)."
        )
        adar_deliv = compare_delivery(modality="adar_rna", tissue=tissue_val, require_reversible=require_reversible)
        options.append(_build_option("adar_rna", adar_seq_tier, adar_summary, adar_deliv))

    # 4. Reversible CRISPRi Promoter Silencing (when TSS is declared)
    if tss_val is not None:
        prom_rep = analyze_promoter_crispri_a(seq_val, tss_position=tss_val, mode="crispri", gene_strand=gs_val)
        p_tot = prom_rep["summary"]["total_candidates"]
        p_peak = prom_rep["summary"]["optimal_peak_candidates"]
        p_tier = "strong" if p_peak > 0 else ("moderate" if p_tot > 0 else "not_applicable")
        p_summary = f"{p_tot} CRISPRi promoter site(s) ({p_peak} in optimal +25..+75 bp peak, DNA sequence untouched)."
        p_deliv = compare_delivery(modality="crispri_epigenetic", tissue=tissue_val, require_reversible=require_reversible)
        options.append(_build_option("crispri_epigenetic", p_tier, p_summary, p_deliv))

    # 5. Reversible Small-Molecule / ASO Baseline Comparator (when reversibility required or ocular/dermal tissue)
    if require_reversible or tissue_val in ("iris_stroma", "dermal_papilla_hair"):
        sm_deliv = compare_delivery(modality="small_molecule_oligo", tissue=tissue_val, require_reversible=require_reversible)
        options.append(
            _build_option(
                "small_molecule_oligo",
                "pathway_level",
                "Pathway-level reversible comparator (enzyme inhibitor / ASO / siRNA) avoiding PAM constraints and permanent DNA mosaicism.",
                sm_deliv,
            )
        )

    options.sort(
        key=lambda o: (
            1 if o["reversibility_conflict"] else 0,
            DELIV_TIER_RANK[o["top_delivery_tier"]],
            SEQ_TIER_RANK[o["sequence_fit_tier"]],
            MODALITY_TIEBREAK[o["modality"]],
        )
    )

    top = options[0]
    if top["reversibility_conflict"]:
        bottleneck = top["reversibility_note"]
    elif top["top_delivery_tier"] in ("major_barrier", "incompatible"):
        bottleneck = f"Delivery barrier in {DELIVERY_TISSUES[tissue_val]['name']}: {DELIVERY_TISSUES[tissue_val]['barrier_note']}"
    elif top["sequence_fit_tier"] != "strong" and top["sequence_fit_tier"] != "pathway_level":
        bottleneck = f"Sequence-level trade-off: {top['sequence_summary']}"
    else:
        bottleneck = f"Verify genome-wide off-targets, cell-level intended-only denominators, and functional durability in {DELIVERY_TISSUES[tissue_val]['name']}."

    return {
        "schema_id": SCHEMA_ID,
        "in_silico_and_literature_only": True,
        "locus": locus_meta,
        "inputs": {
            "tissue": tissue_val,
            "tissue_name": DELIVERY_TISSUES[tissue_val]["name"],
            "require_reversible": require_reversible,
            "position": pos_val,
            "alt": alt_val,
            "frame": frame_val,
            "coding_strand": cs_val,
            "epeg_motif": epeg_motif,
        },
        "recommended_modality": top["modality"],
        "recommended_modality_name": top["modality_name"],
        "top_delivery_vehicle": top["top_delivery_vehicle"],
        "top_delivery_tier": top["top_delivery_tier"],
        "key_bottleneck": bottleneck,
        "ranked_options": options,
    }


def _build_option(mod_id: str, seq_tier: str, seq_summary: str, deliv: dict[str, Any]) -> dict[str, Any]:
    top_route = deliv["routes"][0]
    return {
        "modality": mod_id,
        "modality_name": deliv["inputs"]["modality_name"],
        "payload_kb": deliv["inputs"]["payload_kb"],
        "reversible": deliv["inputs"]["modality_reversible"],
        "reversibility_conflict": deliv["reversibility_conflict"],
        "reversibility_note": deliv["reversibility_note"],
        "sequence_fit_tier": seq_tier,
        "sequence_summary": seq_summary,
        "top_delivery_vehicle": top_route["vehicle_id"],
        "top_delivery_vehicle_name": top_route["vehicle_name"],
        "top_delivery_tier": top_route["feasibility_tier"],
        "fits_single_aav": deliv["summary"]["fits_single_aav"],
        "cited_study_ids": top_route["cited_study_ids"],
    }
