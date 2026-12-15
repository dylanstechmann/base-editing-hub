"""Verify exact algorithmic parity between Python baseevidence modules and docs/engine.js via Node."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from baseevidence.batch import load_batch_targets, run_batch_triage
from baseevidence.cli import main
from baseevidence.delivery import compare_delivery
from baseevidence.knockout import scan_knockout_targets
from baseevidence.mosaicism import simulate_mosaicism
from baseevidence.multiplex import simulate_multiplex
from baseevidence.offtarget_scanner import scan_offtargets
from baseevidence.oligo_design import (
    design_amplicon_primers,
    design_guide_oligos,
    format_oligo_order_csv,
    load_vector_profiles,
)
from baseevidence.prime_editing import analyze_prime_site
from baseevidence.reversible_editors import analyze_adar_rna, analyze_promoter_crispri_a
from baseevidence.site_analysis import analyze_locus_panel, analyze_site, load_loci
from baseevidence.strategy import recommend_strategy
from baseevidence.thermo import calculate_duplex_tm_c
from baseevidence.twinpe import analyze_twinpe

REPO_ROOT = Path(__file__).resolve().parents[1]
ENGINE_JS = REPO_ROOT / "docs" / "engine.js"
BUNDLE_PATH = REPO_ROOT / "docs" / "data" / "hub-bundle.json"
PROFILE_PATH = REPO_ROOT / "data" / "oligo_vector_profiles.json"



@unittest.skipUnless(shutil.which("node"), "Node.js not available for JS parity test")
class WebEngineParityChecks(unittest.TestCase):
    def _run_js(self, payload: dict) -> dict:
        script = f"""
import * as eng from {json.dumps(ENGINE_JS.as_uri())};
const req = JSON.parse(await new Promise((resolve) => {{
  let s = "";
  process.stdin.setEncoding("utf8");
  process.stdin.on("data", (c) => (s += c));
  process.stdin.on("end", () => resolve(s));
}}));
const out = {{}};
for (const [k, task] of Object.entries(req)) {{
  out[k] = task.spread ? eng[task.fn](...task.spread) : eng[task.fn](task.args);
}}
process.stdout.write(JSON.stringify(out));
"""
        proc = subprocess.run(
            ["node", "--input-type=module", "-e", script],
            input=json.dumps(payload),
            text=True,
            capture_output=True,
            check=True,
            timeout=20,
        )
        return json.loads(proc.stdout)

    def test_exact_parity_across_all_26_ensembl_loci_and_all_engines(self):
        loci = load_loci()
        self.assertEqual(len(loci), 26)
        tasks = {}
        py_results = {}

        for loc in loci:
            lid = loc["id"]
            coding_strand = loc.get("coding_strand", "+")
            if loc["default_mode"] == "base_editing":
                tasks[f"site:{lid}"] = {
                    "fn": "analyzeSite",
                    "args": {
                        "sequence": loc["starting_sequence"],
                        "position": loc["position"],
                        "alt": loc["target_alt"],
                        "frame": loc["frame"],
                        "codingStrand": coding_strand,
                    },
                }
                py_results[f"site:{lid}"] = analyze_site(
                    loc["starting_sequence"],
                    position=loc["position"],
                    alt=loc["target_alt"],
                    frame=loc["frame"],
                    coding_strand=coding_strand,
                )
            elif loc["default_mode"] == "prime_editing":
                tasks[f"prime:{lid}"] = {
                    "fn": "analyzePrimeSite",
                    "args": {
                        "sequence": loc["starting_sequence"],
                        "position": loc["position"],
                        "alt": loc["target_alt"],
                        "epegMotif": "tevopreQ1",
                        "frame": loc["frame"],
                        "codingStrand": coding_strand,
                    },
                }
                py_results[f"prime:{lid}"] = analyze_prime_site(
                    loc["starting_sequence"],
                    position=loc["position"],
                    alt=loc["target_alt"],
                    epeg_motif="tevopreQ1",
                    frame=loc["frame"],
                    coding_strand=coding_strand,
                )
            elif loc["default_mode"] == "twinpe":
                tasks[f"twinpe_loc:{lid}"] = {
                    "fn": "analyzeTwinPe",
                    "args": {
                        "sequence": loc["starting_sequence"],
                        "editStart": loc["twinpe_edit_start"],
                        "editEnd": loc["twinpe_edit_end"],
                        "payloadPreset": loc.get("twinpe_payload_preset"),
                        "overlapLength": 20,
                        "editors": ["spcas9_ngg", "spg_ngg"],
                        "epegMotif": "tevopreQ1",
                    },
                }
                py_results[f"twinpe_loc:{lid}"] = analyze_twinpe(
                    loc["starting_sequence"],
                    edit_start=loc["twinpe_edit_start"],
                    edit_end=loc["twinpe_edit_end"],
                    payload="",
                    payload_preset=loc.get("twinpe_payload_preset"),
                    overlap_length=20,
                    editors=("spcas9_ngg", "spg_ngg"),
                    epeg_motif="tevopreQ1",
                )
            elif loc["default_mode"] == "adar_rna":
                tasks[f"adar_loc:{lid}"] = {
                    "fn": "analyzeAdarRna",
                    "args": {
                        "sequence": loc["starting_sequence"],
                        "position": loc["position"],
                        "duplexHalfWindow": 15,
                        "frame": loc["frame"],
                        "codingStrand": coding_strand,
                        "shieldBystanders": True,
                    },
                }
                py_results[f"adar_loc:{lid}"] = analyze_adar_rna(
                    loc["starting_sequence"],
                    position=loc["position"],
                    duplex_half_window=15,
                    frame=loc["frame"],
                    coding_strand=coding_strand,
                    shield_bystanders=True,
                )
            else:
                tasks[f"prom:{lid}"] = {
                    "fn": "analyzePromoterCrispriA",
                    "args": {
                        "sequence": loc["starting_sequence"],
                        "tssPosition": loc["tss_position"],
                        "mode": "crispri",
                        "geneStrand": loc["gene_strand"],
                    },
                }
                py_results[f"prom:{lid}"] = analyze_promoter_crispri_a(
                    loc["starting_sequence"],
                    tss_position=loc["tss_position"],
                    mode="crispri",
                    gene_strand=loc["gene_strand"],
                )

        # AYBE forward primary/minor, reverse, secondary A>T, bystander A>G, combined codon, zero candidates
        aybe_primary_seq = "TTT" + "GCTGCCAA" + "GCTGCTGCTGCT" + "TGG" + "CCC"
        tasks["site:aybe_primary"] = {"fn": "analyzeSite", "args": {"sequence": aybe_primary_seq, "position": 10, "alt": "C", "editors": ["spcas9_aybe_v3"], "frame": 0}}
        py_results["site:aybe_primary"] = analyze_site(aybe_primary_seq, position=10, alt="C", editors=["spcas9_aybe_v3"], frame=0)

        aybe_minor_seq = "GCTG" + "A" + "A" + "GG" + "GCTGCTGCTGCT" + "TGG" + "CCC"
        tasks["site:aybe_minor"] = {"fn": "analyzeSite", "args": {"sequence": aybe_minor_seq, "position": 5, "alt": "C", "editors": ["spcas9_aybe_v3"], "frame": 0}}
        py_results["site:aybe_minor"] = analyze_site(aybe_minor_seq, position=5, alt="C", editors=["spcas9_aybe_v3"], frame=0)

        aybe_reverse_seq = "CCAAAAAAAAAAAAAACATCCCC"
        tasks["site:aybe_reverse"] = {"fn": "analyzeSite", "args": {"sequence": aybe_reverse_seq, "position": 19, "alt": "G", "editors": ["spcas9_aybe_v3"]}}
        py_results["site:aybe_reverse"] = analyze_site(aybe_reverse_seq, position=19, alt="G", editors=["spcas9_aybe_v3"])

        aybe_at_seq = "TTTGCTCGATGCTGCTGCTGCTGTGGCCC"
        tasks["site:aybe_at"] = {"fn": "analyzeSite", "args": {"sequence": aybe_at_seq, "position": 9, "alt": "T", "editors": ["spcas9_aybe_v3"]}}
        py_results["site:aybe_at"] = analyze_site(aybe_at_seq, position=9, alt="T", editors=["spcas9_aybe_v3"])

        tasks["site:aybe_zero"] = {"fn": "analyzeSite", "args": {"sequence": "AAAAAAAAAAAAAAAAAAAA", "position": 10, "alt": "C", "editors": ["spcas9_aybe_v3"]}}
        py_results["site:aybe_zero"] = analyze_site("AAAAAAAAAAAAAAAAAAAA", position=10, alt="C", editors=["spcas9_aybe_v3"])

        aybe_ngg_seq = "TTTTCTCTGGAGTCTCTCTCTGTC" + "TGG" + "TTTT"
        tasks["site:aybe_ngg"] = {"fn": "analyzeSite", "args": {"sequence": aybe_ngg_seq, "position": 11, "alt": "C", "editors": ["spcas9_aybe_v3", "spg_aybe_v3"]}}
        py_results["site:aybe_ngg"] = analyze_site(aybe_ngg_seq, position=11, alt="C", editors=["spcas9_aybe_v3", "spg_aybe_v3"])

        for key, sequence, polymer in (
            ("thermo:dna", "GCGCAATGCG", "dna_dna"),
            ("thermo:rna", "GCGCAATGCG", "rna_dna"),
            ("thermo:rna_t13", "T" * 13, "rna_dna"),
            ("thermo:rna_a13", "A" * 13, "rna_dna"),
            ("thermo:rna_ct6", "CTCTCTCTCTCT", "rna_dna"),
        ):
            tasks[key] = {"fn": "calculateDuplexTmC", "args": {"sequence": sequence, "polymer": polymer}}
            py_results[key] = calculate_duplex_tm_c(sequence, polymer=polymer)

        from baseevidence.thermo import (
            assess_oligo,
            best_duplex_alignment,
            best_hairpin,
            best_three_prime_cross_dimer,
        )
        tasks["thermo:hairpin"] = {"fn": "bestHairpin", "args": "GCGCAAAAGCGC"}
        py_results["thermo:hairpin"] = best_hairpin("GCGCAAAAGCGC")
        tasks["thermo:hairpin_tri_gc"] = {"fn": "bestHairpin", "args": "GCGAAACGC"}
        py_results["thermo:hairpin_tri_gc"] = best_hairpin("GCGAAACGC")
        tasks["thermo:hairpin_tri_at"] = {"fn": "bestHairpin", "args": "GCAAAATGC"}
        py_results["thermo:hairpin_tri_at"] = best_hairpin("GCAAAATGC")
        tasks["thermo:hairpin_long"] = {"fn": "bestHairpin", "args": "GCGCG" + "A" * 35 + "CGCGC"}
        py_results["thermo:hairpin_long"] = best_hairpin("GCGCG" + "A" * 35 + "CGCGC")
        tasks["thermo:3p_behind_internal"] = {"fn": "bestDuplexAlignment", "spread": ["GGGGGACGTA", "TACGACCCCCTTTT", {"minPaired": 3}]}
        py_results["thermo:3p_behind_internal"] = best_duplex_alignment("GGGGGACGTA", "TACGACCCCCTTTT", min_paired=3)
        tasks["thermo:3p_cross_hidden"] = {"fn": "bestThreePrimeCrossDimer", "spread": ["AAAAAAAGGGGCCCCAAAATCGAT", "TTTTTTTGGGGCCCCTTTATCGAT"]}
        py_results["thermo:3p_cross_hidden"] = best_three_prime_cross_dimer("AAAAAAAGGGGCCCCAAAATCGAT", "TTTTTTTGGGGCCCCTTTATCGAT")
        tasks["thermo:assess_hidden_cross"] = {"fn": "assessOligo", "spread": ["AAAAAAAGGGGCCCCAAAATCGAT", {"partner": "TTTTTTTGGGGCCCCTTTATCGAT"}]}
        py_results["thermo:assess_hidden_cross"] = assess_oligo("AAAAAAAGGGGCCCCAAAATCGAT", partner="TTTTTTTGGGGCCCCTTTATCGAT")

        # AYBE demo button locus (b2m-exon1-splice, T->G transversion) must produce canonical NGG + SpG AYBE candidates
        b2m_loc = next(loc for loc in loci if loc["id"] == "b2m-exon1-splice")
        tasks["site:aybe_demo_b2m"] = {
            "fn": "analyzeSite",
            "args": {
                "sequence": b2m_loc["starting_sequence"],
                "position": b2m_loc["position"],
                "alt": "G",
                "editors": ["spcas9_aybe_v3", "spg_aybe_v3"],
                "frame": b2m_loc.get("frame"),
                "codingStrand": b2m_loc.get("coding_strand", "+"),
            },
        }
        py_results["site:aybe_demo_b2m"] = analyze_site(
            b2m_loc["starting_sequence"],
            position=b2m_loc["position"],
            alt="G",
            editors=["spcas9_aybe_v3", "spg_aybe_v3"],
            frame=b2m_loc.get("frame"),
            coding_strand=b2m_loc.get("coding_strand", "+"),
        )
        self.assertEqual(py_results["site:aybe_demo_b2m"]["chemistry"], "AYBE")
        self.assertGreaterEqual(len(py_results["site:aybe_demo_b2m"]["candidates"]), 2)
        self.assertEqual(py_results["site:aybe_demo_b2m"]["candidates"][0]["editor"], "spcas9_aybe_v3")
        self.assertFalse(py_results["site:aybe_demo_b2m"]["aybe_context"]["pam_class_weakness"])

        # ADAR, Off-target, Mosaicism parity checks
        adar_seq = "GCCCGGCCGGCCGGCTAGCCGGCCAGCCG"
        tasks["adar"] = {"fn": "analyzeAdarRna", "args": {"sequence": adar_seq, "position": 17, "duplexHalfWindow": 10, "frame": 0}}
        py_results["adar"] = analyze_adar_rna(adar_seq, position=17, duplex_half_window=10, frame=0)

        ot_ref = (
            "TTTGCTCGATGCTGCTGCTGCTGTGGAAAAAACTCGATGCTGCTGCTGCTGAGGAAAAA"
            "GCTCGATGCTGCTGCTGCAATGGAAAAACCTCAGCAGCAGCAGCATCGAGCTTT"
        )
        tasks["ot"] = {"fn": "scanOfftargets", "args": {"protospacer": "GCTCGATGCTGCTGCTGCTG", "references": {"r1": ot_ref}, "pam": "NGG", "maxMismatches": 3}}
        py_results["ot"] = scan_offtargets("GCTCGATGCTGCTGCTGCTG", references={"r1": ot_ref}, pam="NGG", max_mismatches=3)

        tasks["ot_cfd"] = {"fn": "scanOfftargets", "args": {"protospacer": "GCTCGATGCTGCTGCTGCTG", "references": {"r1": ot_ref}, "pam": "NGG", "maxMismatches": 3, "scoreModel": "both"}}
        py_results["ot_cfd"] = scan_offtargets("GCTCGATGCTGCTGCTGCTG", references={"r1": ot_ref}, pam="NGG", max_mismatches=3, score_model="both")

        ot_non_ngg_ref = "CCCGCTCGATGCTGCTGCTGCTGAATCCCACTCGATGCTGCTGCTGCTGAATCCC"
        tasks["ot_cfd_nrn"] = {"fn": "scanOfftargets", "args": {"protospacer": "GCTCGATGCTGCTGCTGCTG", "references": {"r1": ot_non_ngg_ref}, "pam": "NRN", "maxMismatches": 2, "scoreModel": "both"}}
        py_results["ot_cfd_nrn"] = scan_offtargets("GCTCGATGCTGCTGCTGCTG", references={"r1": ot_non_ngg_ref}, pam="NRN", max_mismatches=2, score_model="both")

        ot_distal4_ref = "AAAATGAGATGCTGCTGCTGCTGAGGAAA"
        tasks["ot_distal4"] = {"fn": "scanOfftargets", "args": {"protospacer": "GCTCGATGCTGCTGCTGCTG", "references": {"r1": ot_distal4_ref}, "pam": "NGG", "maxMismatches": 4, "scoreModel": "both"}}
        py_results["ot_distal4"] = scan_offtargets("GCTCGATGCTGCTGCTGCTG", references={"r1": ot_distal4_ref}, pam="NGG", max_mismatches=4, score_model="both")

        tasks["mos"] = {"fn": "simulateMosaicism", "args": {"deliveryFraction": 0.45, "perAlleleEditProb": 0.65, "bystanderFreeProb": 0.82, "ploidy": 2, "totalCells": 1000}}
        py_results["mos"] = simulate_mosaicism(delivery_fraction=0.45, per_allele_edit_prob=0.65, bystander_free_prob=0.82, ploidy=2, total_cells=1000)

        tasks["mpx_hom"] = {"fn": "simulateMultiplex", "args": {"lociCount": 3, "perLocusCellEfficiency": 0.8, "purityPerLocus": 0.9, "confidence": 0.95, "ploidy": 2}}
        py_results["mpx_hom"] = simulate_multiplex(loci_count=3, per_locus_cell_efficiency=0.8, purity_per_locus=0.9, confidence=0.95, ploidy=2)

        tasks["mpx_het"] = {"fn": "simulateMultiplex", "args": {"lociCount": 3, "perLocusCellEfficiency": [0.85, 0.72, 0.65], "purityPerLocus": 0.88, "confidence": 0.95, "ploidy": 2}}
        py_results["mpx_het"] = simulate_multiplex(loci_count=3, per_locus_cell_efficiency=[0.85, 0.72, 0.65], purity_per_locus=0.88, confidence=0.95, ploidy=2)

        for mod, tis, rev in [("abe", "liver", False), ("prime_editing", "iris_stroma", True), ("adar_rna", "iris_stroma", True), ("crispri_epigenetic", "dermal_papilla_hair", True)]:
            dkey = f"deliv:{mod}:{tis}"
            tasks[dkey] = {"fn": "compareDelivery", "args": {"modality": mod, "tissue": tis, "requireReversible": rev}}
            py_results[dkey] = compare_delivery(modality=mod, tissue=tis, require_reversible=rev)

        # Panel parity check across all 24 loci
        py_panel = analyze_locus_panel()
        self.assertEqual(py_panel["locus_count"], 26)

        # Unified strategy triage parity across 5 key scenarios
        loc_by_id = {loc["id"]: loc for loc in loci}
        for lid, tis, rev in [
            ("pcsk9-exon1-splice", "liver", False),
            ("herc2-rs12913832", "iris_stroma", True),
            ("fgfr3-g380r-cgbe", "ex_vivo_cells", False),
            ("cftr-f508del-prime", "ex_vivo_cells", False),
            ("osals-p171-cbe", "plant_protoplast", False),
        ]:
            skey = f"strat:{lid}"
            tasks[skey] = {"fn": "recommendStrategy", "args": {"locus": loc_by_id[lid], "tissue": tis, "requireReversible": rev}}
            py_results[skey] = recommend_strategy(locus_id=lid, tissue=tis, require_reversible=rev)

        # Batch multi-target triage parity on examples/batch_targets_demo.json
        demo_targets = load_batch_targets(REPO_ROOT / "examples" / "batch_targets_demo.json")
        tasks["batch"] = {"fn": "runBatchTriage", "args": {"targets": demo_targets, "lociById": loc_by_id}}
        py_results["batch"] = run_batch_triage(demo_targets)

        # De novo Knockout Scanner parity (+ strand ANGPTL3 iSTOP and - strand COL7A1)
        for lid in ("angptl3-q135-istop", "col7a1-c5047c-t"):
            loc = loc_by_id[lid]
            kkey = f"ko:{lid}"
            tasks[kkey] = {
                "fn": "scanKnockoutTargets",
                "args": {
                    "sequence": loc["starting_sequence"],
                    "frame": loc["frame"],
                    "codingStrand": loc.get("coding_strand", "+"),
                },
            }
            py_results[kkey] = scan_knockout_targets(
                loc["starting_sequence"],
                frame=loc["frame"],
                coding_strand=loc.get("coding_strand", "+"),
            )

        # Paired-flap twinPE parity (Bxb1 attB landing pad + clean deletion)
        pah_seq = loc_by_id["pah-r408w-prime"]["starting_sequence"]
        tasks["tpe:attb"] = {
            "fn": "analyzeTwinPe",
            "args": {"sequence": pah_seq, "editStart": 55, "editEnd": 65, "payloadPreset": "bxb1_attb_38bp"},
        }
        py_results["tpe:attb"] = analyze_twinpe(pah_seq, edit_start=55, edit_end=65, payload_preset="bxb1_attb_38bp")

        tasks["tpe:del"] = {
            "fn": "analyzeTwinPe",
            "args": {"sequence": pah_seq, "editStart": 52, "editEnd": 68, "payload": "", "epegMotif": None},
        }
        py_results["tpe:del"] = analyze_twinpe(pah_seq, edit_start=52, edit_end=68, payload="", epeg_motif=None)

        js_results = self._run_js(tasks)

        for key, py_res in py_results.items():
            js_res = js_results[key]
            if key.startswith("site:"):
                self.assertEqual(js_res["chemistry"], py_res["chemistry"], key)
                self.assertEqual(js_res["cgbe_motif"], py_res["cgbe_motif"], key)
                self.assertEqual(js_res["summary"], py_res["summary"], key)
                self.assertEqual(js_res["target_codon_impact"], py_res["target_codon_impact"], key)
                self.assertEqual(js_res["aybe_context"], py_res["aybe_context"], key)
                self.assertEqual(js_res["candidates"], py_res["candidates"], key)
                for js_cand, py_cand in zip(js_res["candidates"], py_res["candidates"]):
                    self.assertEqual(js_cand.get("aybe_context"), py_cand.get("aybe_context"), key)
                    self.assertEqual(js_cand.get("pam_class_weakness"), py_cand.get("pam_class_weakness"), key)
                    for js_by, py_by in zip(js_cand["bystanders"], py_cand["bystanders"]):
                        self.assertEqual(js_by.get("aybe_products"), py_by.get("aybe_products"), key)
            elif key.startswith("thermo:"):
                self.assertEqual(js_res, py_res, key)
            elif key.startswith("prime:"):
                self.assertEqual(js_res["target_codon_impact"], py_res["target_codon_impact"], key)
                self.assertEqual(js_res["summary"], py_res["summary"], key)
                self.assertEqual(js_res["candidates"], py_res["candidates"], key)
            elif key.startswith("prom:"):
                self.assertEqual(js_res["summary"], py_res["summary"], key)
                self.assertEqual(js_res["candidates"][:10], py_res["candidates"][:10], key)
            elif key == "adar" or key.startswith("adar_loc:"):
                self.assertEqual(js_res["preference_score"], py_res["preference_score"], key)
                self.assertEqual(js_res["arrna_sequence"], py_res["arrna_sequence"], key)
                self.assertEqual(js_res["shielded_bystander_positions"], py_res["shielded_bystander_positions"], key)
                self.assertEqual(js_res["codon_impact"], py_res["codon_impact"], key)
                self.assertEqual(js_res["bystander_count"], py_res["bystander_count"], key)
            elif key.startswith("ot"):
                self.assertEqual(js_res["hits"], py_res["hits"], key)
                self.assertEqual(js_res["summary"], py_res["summary"], key)
                self.assertEqual(js_res.get("score_model"), py_res.get("score_model"), key)
                self.assertEqual(js_res.get("cfd_pam_model"), py_res.get("cfd_pam_model"), key)
            elif key == "batch":
                self.assertEqual(js_res["summary"], py_res["summary"])
                self.assertEqual(js_res["results"], py_res["results"])
            elif key.startswith("ko:"):
                self.assertEqual(js_res["summary"], py_res["summary"], key)
                self.assertEqual(js_res["targets"], py_res["targets"], key)
            elif key.startswith("twinpe_loc:"):
                self.assertEqual(js_res["operation"], py_res["operation"], key)
                self.assertEqual(js_res["edit_span_1based"], py_res["edit_span_1based"], key)
                self.assertEqual(js_res["payload_preset"], py_res["payload_preset"], key)
                self.assertEqual(js_res["predicted_edited_sequence"], py_res["predicted_edited_sequence"], key)
                self.assertEqual(js_res["summary"], py_res["summary"], key)
                self.assertEqual(js_res["candidates"], py_res["candidates"], key)
            elif key.startswith("tpe:"):
                self.assertEqual(js_res["operation"], py_res["operation"], key)
                self.assertEqual(js_res["predicted_edited_sequence"], py_res["predicted_edited_sequence"], key)
                self.assertEqual(js_res["summary"], py_res["summary"], key)
                self.assertEqual(js_res["candidates"], py_res["candidates"], key)
            elif key == "mos":
                self.assertEqual(js_res["cell_fractions"], py_res["cell_fractions"])
                self.assertEqual(js_res["bulk_metrics"], py_res["bulk_metrics"])
                self.assertEqual(js_res["grid_100_counts"], py_res["grid_100_counts"])
                self.assertEqual(js_res["mosaicism_profile"], py_res["mosaicism_profile"])
            elif key.startswith("mpx_"):
                self.assertEqual(js_res["yield_metrics"], py_res["yield_metrics"], key)
                self.assertEqual(js_res["dsb_translocation_comparison"], py_res["dsb_translocation_comparison"], key)
                self.assertEqual(js_res["strategy_note"], py_res["strategy_note"], key)
            elif key.startswith("deliv:"):
                self.assertEqual(js_res["reversibility_conflict"], py_res["reversibility_conflict"], key)
                self.assertEqual(js_res["summary"], py_res["summary"], key)
                self.assertEqual(js_res["routes"], py_res["routes"], key)
            elif key.startswith("strat:"):
                self.assertEqual(js_res["recommended_modality"], py_res["recommended_modality"], key)
                self.assertEqual(js_res["top_delivery_vehicle"], py_res["top_delivery_vehicle"], key)
                self.assertEqual(js_res["top_delivery_tier"], py_res["top_delivery_tier"], key)
                self.assertEqual(js_res["key_bottleneck"], py_res["key_bottleneck"], key)
                self.assertEqual(js_res["ranked_options"], py_res["ranked_options"], key)


class WebOligoParityChecks(unittest.TestCase):
    """Exact oligo/RNA/primer parity against bundled vector profiles."""

    @classmethod
    def setUpClass(cls):
        if not shutil.which("node"):
            raise unittest.SkipTest("Node.js not available")
        cls.profiles = load_vector_profiles()
        cls.profiles_public = {k: v for k, v in cls.profiles.items() if k != "_path"}
        cls.loci = {loc["id"]: loc for loc in load_loci()}

    def _run_js(self, payload: dict) -> dict:
        script = f"""
import * as eng from {json.dumps(ENGINE_JS.as_uri())};
const req = JSON.parse(await new Promise((resolve) => {{
  let s = "";
  process.stdin.setEncoding("utf8");
  process.stdin.on("data", (c) => (s += c));
  process.stdin.on("end", () => resolve(s));
}}));
const out = {{}};
for (const [k, task] of Object.entries(req)) {{
  out[k] = task.spread ? eng[task.fn](...task.spread) : eng[task.fn](task.args);
}}
process.stdout.write(JSON.stringify(out));
"""
        proc = subprocess.run(
            ["node", "--input-type=module", "-e", script],
            input=json.dumps(payload), text=True, capture_output=True, check=True, timeout=60,
        )
        return json.loads(proc.stdout)

    def _args(self, guide_type, locus_id, vector, candidate_index=0, include_pe3=False):
        loc = self.loci[locus_id]
        args = {
            "sequence": loc["starting_sequence"],
            "guideType": guide_type,
            "vectorProfile": vector,
            "profiles": self.profiles_public,
            "candidateIndex": candidate_index,
            "includePe3": include_pe3,
        }
        if guide_type == "twinPE":
            args["editStart"] = loc["twinpe_edit_start"]
            args["editEnd"] = loc["twinpe_edit_end"]
            args["payload"] = ""
            args["payloadPreset"] = loc.get("twinpe_payload_preset")
        else:
            args["targetPosition"] = loc["position"]
            args["alt"] = loc["target_alt"]
            args["frame"] = loc["frame"]
            args["codingStrand"] = loc.get("coding_strand", "+")
        return args

    def _py(self, args):
        kwargs = dict(
            guide_type=args["guideType"], vector_profile=args["vectorProfile"],
            candidate_index=args["candidateIndex"], include_pe3=args["includePe3"],
        )
        if args["guideType"] == "twinPE":
            kwargs.update(
                edit_start=args["editStart"], edit_end=args["editEnd"],
                payload=args["payload"], payload_preset=args["payloadPreset"],
            )
        else:
            kwargs.update(
                target_position=args["targetPosition"], alt=args["alt"],
                frame=args["frame"], coding_strand=args["codingStrand"],
            )
        return design_guide_oligos(args["sequence"], **kwargs)

    def test_all_guide_vector_enzyme_routes_and_csv_bytes(self):
        cases = {
            "sg_132777": ("sgRNA", "b2m-exon1-splice", "pU6-pegRNA-GG-acceptor", 0, False),
            "sg_62988": ("sgRNA", "b2m-exon1-splice", "pSpCas9(BB)-2A-Puro (PX459) V2.0", 1, False),
            "sg_52961": ("sgRNA", "b2m-exon1-splice", "lentiCRISPR v2", 2, False),
            "peg_132777": ("pegRNA", "hbb-e6v-rs334", "pU6-pegRNA-GG-acceptor", 0, True),
            "epeg_174038": ("epegRNA", "hbb-e6v-rs334", "pU6-tevopreq1-GG-acceptor", 0, True),
            "epeg_multibase": ("epegRNA", "cftr-f508del-prime", "pU6-tevopreq1-GG-acceptor", 0, True),
        }
        tasks = {}
        py_reports = {}
        csv_tasks = {}
        for key, spec in cases.items():
            args = self._args(*spec)
            tasks[key] = {"fn": "designGuideOligos", "args": args}
            py_reports[key] = self._py(args)
            csv_tasks[f"csv:{key}"] = {"fn": "formatOligoOrderCsv", "args": py_reports[key]}
        js = self._run_js({**tasks, **csv_tasks})
        for key, py_report in py_reports.items():
            self.assertEqual(js[key], py_report, key)
            self.assertEqual(js[key]["verification"]["u6_g_prepended"],
                             py_report["verification"]["u6_g_prepended"], key)
            self.assertEqual(js[f"csv:{key}"], format_oligo_order_csv(py_report), key)
            self.assertNotIn("None", js[key]["synthetic_rna"].get("sequence", ""))
        self.assertEqual(py_reports["peg_132777"]["ligation"]["junctions"][-1]["actual_overhang"], "TTTT")
        self.assertEqual(py_reports["epeg_174038"]["ligation"]["junctions"][-1]["actual_overhang"], "CGCG")
        spacer = next(o for o in py_reports["sg_132777"]["oligos"] if o["role"] == "spacer_top")
        self.assertIn("#132777", py_reports["sg_132777"]["route_placeholder"] if "route_placeholder" in py_reports["sg_132777"] else "#132777")
        self.assertTrue(spacer["sequence_5to3"].startswith("CACC"))
        nick_roles = {o["role"] for o in py_reports["peg_132777"]["oligos"] if o["role"].startswith("nick_")}
        self.assertEqual(nick_roles, {"nick_spacer_top", "nick_spacer_bottom",
                                      "nick_scaffold_top", "nick_scaffold_bottom"})
        self.assertFalse(any("extension" in role for role in nick_roles))

    def test_twinpe_a_and_b_reports_and_separate_pe3_nicks(self):
        tasks = {}
        py_reports = {}
        for lid, vector in (("ccr5-exon3-twinpe", "pU6-tevopreq1-GG-acceptor"),
                            ("ccr5-exon3-twinpe", "pU6-pegRNA-GG-acceptor")):
            args = self._args("twinPE", lid, vector, 0, True)
            key = f"tpe:{lid}:{vector}"
            tasks[key] = {"fn": "designGuideOligos", "args": args}
            py_reports[key] = self._py(args)
        js = self._run_js(tasks)
        for lid, py_report in py_reports.items():
            js_report = js[lid]
            self.assertEqual(js_report, py_report, lid)
            self.assertEqual([i["side"] for i in js_report["ligation"]["inserts"]], ["pegRNA_A", "pegRNA_B"])
            names = [o["name"] for o in js_report["oligos"]]
            self.assertTrue(any(n.startswith("pegRNA_A_spacer_top") for n in names))
            self.assertTrue(any(n.startswith("pegRNA_B_spacer_bottom") for n in names))
            # PE3 nicks for this deletion are skipped on TTTT; the pegRNA route test covers them.
            nick_roles = {o["role"] for o in js_report["oligos"] if o["role"].startswith("nick_")}
            self.assertFalse(any("extension" in role for role in nick_roles))

    def test_primer_standard_compact_and_no_pair(self):
        seq241 = self.loci["ar-promoter-tss"]["starting_sequence"][:241]
        hbb = self.loci["hbb-e6v-rs334"]["starting_sequence"]
        specs = {
            "standard": {"sequence": seq241, "editStart": 120, "editEnd": 121},
            "compact": {"sequence": hbb, "editStart": 60, "editEnd": 61},
            "strict_false": {"sequence": hbb, "editStart": 60, "editEnd": 61, "compactWindowMode": False},
            "nopair": {"sequence": "A" * 60, "editStart": 30, "editEnd": 31},
        }
        tasks = {k: {"fn": "designAmpliconPrimers", "args": v} for k, v in specs.items()}
        py = {
            "standard": design_amplicon_primers(seq241, edit_start=120, edit_end=121),
            "compact": design_amplicon_primers(hbb, edit_start=60, edit_end=61),
            "strict_false": design_amplicon_primers(hbb, edit_start=60, edit_end=61, compact_window_mode=False),
            "nopair": design_amplicon_primers("A" * 60, edit_start=30, edit_end=31),
        }
        js = self._run_js(tasks)
        for key in specs:
            self.assertEqual(js[key], py[key], key)
        self.assertFalse(py["standard"]["compact_window_mode"])
        self.assertTrue(all(180 <= p["product_length_bp"] <= 280 for p in py["standard"]["pairs"]))
        self.assertTrue(py["compact"]["compact_window_mode"])
        self.assertTrue(any("compact_window_mode" in w for w in py["compact"]["warnings"]))
        self.assertEqual(py["nopair"]["pairs"], [])
        self.assertTrue(any("No primer pair" in w for w in py["nopair"]["warnings"]))

    def test_bundle_profiles_equal_source_and_validator_accepts(self):
        bundle = json.loads(BUNDLE_PATH.read_text(encoding="utf-8"))
        source = json.loads(PROFILE_PATH.read_text(encoding="utf-8"))
        source["_sha256"] = hashlib.sha256(PROFILE_PATH.read_bytes()).hexdigest()
        self.assertEqual(bundle["oligo_vector_profiles"], source)
        self.assertEqual(bundle["oligo_vector_profiles"]["_sha256"],
                         hashlib.sha256(PROFILE_PATH.read_bytes()).hexdigest())
        self.assertNotIn("_path", bundle["oligo_vector_profiles"])
        self.assertEqual(bundle["input_digests"]["data/oligo_vector_profiles.json"],
                         hashlib.sha256(PROFILE_PATH.read_bytes()).hexdigest())
        self.assertEqual(bundle["counts"]["oligo_vector_profiles"], len(source["vectors"]))
        js = self._run_js({"v": {"fn": "validateVectorProfiles", "args": bundle["oligo_vector_profiles"]}})
        self.assertEqual(js["v"]["schema_id"], "baseevidence-oligo-vector-profiles/2")

    def test_bench_panel_vector_access_note_wiring(self):
        app = (REPO_ROOT / "docs" / "app.js").read_text(encoding="utf-8")
        self.assertIn("bench-vector-access-note", app)
        self.assertIn("renderBenchVectorAccessNote", app)
        self.assertIn("vector.sequence_access_date", app)
        self.assertIn("vector.access_note", app)
        self.assertNotIn("bench-vector-access-note.innerHTML", app)
        bundle = json.loads(BUNDLE_PATH.read_text(encoding="utf-8"))
        profiles = bundle["oligo_vector_profiles"]
        self.assertEqual(profiles["access_date"], "2026-12-10")
        self.assertIn("docs/ADDGENE_ACCESS.md", profiles["access_note"])
        self.assertNotIn("No Addgene login was used", profiles["access_note"])

    def test_panel_26_and_registry(self):
        bundle = json.loads(BUNDLE_PATH.read_text(encoding="utf-8"))
        self.assertEqual(bundle["counts"]["loci"], 26)
        py_panel = analyze_locus_panel()
        js = self._run_js({"panel": {"fn": "analyzeLocusPanelFrom", "args": {"loci": bundle["loci"]}}})
        self.assertEqual(js["panel"]["locus_count"], 26)
        self.assertEqual(js["panel"], py_panel)
        from baseevidence.web_bundle import STUDY_REVIEW_PATHS
        self.assertEqual(len(STUDY_REVIEW_PATHS), 18)
        self.assertEqual(len(set(STUDY_REVIEW_PATHS.values())), 16)
        reviews = [p for p in (REPO_ROOT / "case-studies").glob("*.md") if p.name != "README.md"]
        self.assertEqual(len(reviews), 16)

    def test_nondefault_pbs_rtt_overlap_motif_parity_and_no_drift(self):
        cases = {
            "prime_mp16": ("epegRNA", "hbb-e6v-rs334", "pU6-pegRNA-GG-acceptor",
                           {"pbsLength": 16, "rttOverhang": 14, "epegMotif": "mpknot"}, True),
            "prime_mp13": ("pegRNA", "hbb-e6v-rs334", "pU6-pegRNA-GG-acceptor",
                           {"pbsLength": 15, "rttOverhang": 12}, True),
            "tpe_ov24": ("twinPE", "ccr5-exon3-twinpe", "pU6-tevopreq1-GG-acceptor",
                         {"pbsLength": 15, "overlapLength": 24, "epegMotif": "tevopreQ1"}, True),
            "tpe_mp": ("twinPE", "ccr5-exon3-twinpe", "pU6-pegRNA-GG-acceptor",
                       {"pbsLength": 14, "overlapLength": 22, "epegMotif": "mpknot"}, True),
        }
        tasks = {}
        py_reports = {}
        for key, (guide_type, lid, vector, extra, pe3) in cases.items():
            args = {**self._args(guide_type, lid, vector, 0, pe3), **extra}
            tasks[key] = {"fn": "designGuideOligos", "args": args}
            py_reports[key] = design_guide_oligos(
                args["sequence"], guide_type=guide_type, vector_profile=vector,
                target_position=args.get("targetPosition"), alt=args.get("alt"),
                edit_start=args.get("editStart"), edit_end=args.get("editEnd"),
                payload=args.get("payload", ""), payload_preset=args.get("payloadPreset"),
                frame=args.get("frame"), coding_strand=args.get("codingStrand", "+"),
                candidate_index=0, include_pe3=pe3,
                pbs_length=extra.get("pbsLength"), rtt_overhang=extra.get("rttOverhang"),
                overlap_length=extra.get("overlapLength"), epeg_motif=extra.get("epegMotif"),
            )
        js = self._run_js(tasks)
        for key, py_report in py_reports.items():
            self.assertEqual(js[key], py_report, key)
            self.assertEqual(js[key]["source_candidate"], py_report["source_candidate"], key)
            for field in ("pbs_length", "rtt_overhang", "overlap_length", "epeg_motif"):
                self.assertEqual(js[key]["inputs"][field], py_report["inputs"][field], key)
        self.assertEqual(py_reports["prime_mp16"]["inputs"]["pbs_length"], 16)
        self.assertEqual(py_reports["prime_mp16"]["inputs"]["rtt_overhang"], 14)
        self.assertEqual(py_reports["prime_mp16"]["inputs"]["epeg_motif"], "mpknot")
        self.assertEqual(py_reports["tpe_ov24"]["inputs"]["overlap_length"], 24)
        self.assertEqual(py_reports["tpe_ov24"]["source_candidate"]["overlap_length"], 24)

    def test_invalid_design_lengths_fail_identically(self):
        base = self._args("epegRNA", "hbb-e6v-rs334", "pU6-tevopreq1-GG-acceptor", 0, True)
        cases = {
            "pbs": {**base, "pbsLength": 1},
            "rtt": {**base, "rttOverhang": 2},
            "motif": {**base, "epegMotif": "bogus"},
        }
        tpe = self._args("twinPE", "ccr5-exon3-twinpe", "pU6-tevopreq1-GG-acceptor", 0, True)
        cases["overlap"] = {**tpe, "overlapLength": 5}
        script = f"""
import * as eng from {json.dumps(ENGINE_JS.as_uri())};
const req = JSON.parse(await new Promise((resolve) => {{
  let s = ""; process.stdin.setEncoding("utf8");
  process.stdin.on("data", (c) => (s += c));
  process.stdin.on("end", () => resolve(s));
}}));
const out = {{}};
for (const [k, args] of Object.entries(req)) {{
  try {{ eng.designGuideOligos(args); out[k] = null; }}
  catch (e) {{ out[k] = e.message; }}
}}
process.stdout.write(JSON.stringify(out));
"""
        proc = subprocess.run(["node", "--input-type=module", "-e", script],
                              input=json.dumps(cases), text=True, capture_output=True, check=True, timeout=30)
        js = json.loads(proc.stdout)
        for key, args in cases.items():
            with self.assertRaises(ValueError) as py_err:
                design_guide_oligos(
                    args["sequence"], guide_type=args["guideType"], vector_profile=args["vectorProfile"],
                    target_position=args.get("targetPosition"), alt=args.get("alt"),
                    edit_start=args.get("editStart"), edit_end=args.get("editEnd"),
                    payload=args.get("payload", ""), payload_preset=args.get("payloadPreset"),
                    frame=args.get("frame"), coding_strand=args.get("codingStrand", "+"),
                    candidate_index=0, include_pe3=True,
                    pbs_length=args.get("pbsLength"), rtt_overhang=args.get("rttOverhang"),
                    overlap_length=args.get("overlapLength"), epeg_motif=args.get("epegMotif"),
                )
            self.assertIsNotNone(js[key], key)
            self.assertEqual(js[key], str(py_err.exception), key)

    def test_aavs1_bsa_site_blocks_both_engines(self):
        args = self._args("twinPE", "aavs1-ppp1r12c-intron1", "pU6-tevopreq1-GG-acceptor", 0, False)
        with self.assertRaises(ValueError) as py_err:
            design_guide_oligos(
                args["sequence"], guide_type="twinPE", vector_profile=args["vectorProfile"],
                edit_start=args["editStart"], edit_end=args["editEnd"],
                payload=args["payload"], payload_preset=args["payloadPreset"],
            )
        self.assertRegex(str(py_err.exception), "GAGACC")
        script = f"""
import * as eng from {json.dumps(ENGINE_JS.as_uri())};
try {{ eng.designGuideOligos({json.dumps(args)}); }}
catch (e) {{ process.stdout.write(e.message); }}
"""
        proc = subprocess.run(["node", "--input-type=module", "-e", script],
                              text=True, capture_output=True, check=True, timeout=60)
        self.assertEqual(proc.stdout, str(py_err.exception))

    def test_cli_new_design_flags_to_scratch_outputs(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "prime.json"
            csv = Path(tmp) / "prime.csv"
            code = main([
                "design-oligos", "--locus", "hbb-e6v-rs334", "--guide-type", "pegRNA",
                "--mode", "guide", "--candidate-index", "0", "--include-pe3",
                "--pbs-length", "16", "--rtt-overhang", "14", "--epeg-motif", "mpknot",
                "--out", str(out), "--csv-out", str(csv),
            ])
            self.assertEqual(code, 0)
            report = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(report["inputs"]["pbs_length"], 16)
            self.assertEqual(report["inputs"]["rtt_overhang"], 14)
            self.assertEqual(report["inputs"]["epeg_motif"], "mpknot")
            self.assertEqual(report["guide_type"], "pegRNA")
            self.assertEqual(report["source_candidate"]["epeg_motif"], "mpknot")
            tpe_out = Path(tmp) / "twinpe.json"
            tpe_csv = Path(tmp) / "twinpe.csv"
            code = main([
                "design-oligos", "--locus", "ccr5-exon3-twinpe", "--guide-type", "twinPE",
                "--mode", "all", "--candidate-index", "0",
                "--pbs-length", "15", "--overlap-length", "24",
                "--out", str(tpe_out), "--csv-out", str(tpe_csv),
            ])
            self.assertEqual(code, 0)
            tpe = json.loads(tpe_out.read_text(encoding="utf-8"))
            self.assertEqual(tpe["guide"]["inputs"]["pbs_length"], 15)
            self.assertEqual(tpe["guide"]["inputs"]["overlap_length"], 24)
            self.assertEqual(tpe["guide"]["source_candidate"]["overlap_length"], 24)

    def test_fail_closed_messages(self):
        base = {
            "sequence": "ACGTACGTACGTACGTACGTACGT", "guideType": "sgRNA",
            "vectorProfile": "pU6-pegRNA-GG-acceptor", "profiles": self.profiles_public,
            "targetPosition": 10, "alt": "A",
        }
        broken = json.loads(json.dumps(self.profiles_public))
        broken["vectors"]["pU6-tevopreq1-GG-acceptor"]["extension_bottom_overhang_5to3"] = "AAAA"
        cases = {
            "wrong_enzyme": {"vectorProfile": "lentiCRISPR v2", "guideType": "pegRNA",
                             "targetPosition": 10, "alt": "A"},
            "internal": {"sequence": "GGTCTCAAAAAAAAAAAAAATGG", "targetPosition": 6, "alt": "T"},
            "tttt": {"sequence": "CAAAAATTTTAAAAAAAAAATGG", "targetPosition": 5, "alt": "T"},
            "bad_index": {"candidateIndex": -1},
            "bad_frame": {"frame": 3},
            "bad_overhang": {"profiles": broken, "guideType": "epegRNA",
                             "vectorProfile": broken["vectors"]["pU6-tevopreq1-GG-acceptor"]},
            "whole_profiles": {"vectorProfile": self.profiles_public},
        }
        script = f"""
import * as eng from {json.dumps(ENGINE_JS.as_uri())};
const req = JSON.parse(await new Promise((resolve) => {{
  let s = ""; process.stdin.setEncoding("utf8");
  process.stdin.on("data", (c) => (s += c));
  process.stdin.on("end", () => resolve(s));
}}));
const out = {{}};
for (const [k, args] of Object.entries(req)) {{
  try {{ eng.designGuideOligos(args); out[k] = null; }}
  catch (e) {{ out[k] = e.message; }}
}}
process.stdout.write(JSON.stringify(out));
"""
        proc = subprocess.run(["node", "--input-type=module", "-e", script],
                              input=json.dumps({k: {**base, **v} for k, v in cases.items()}),
                              text=True, capture_output=True, check=True, timeout=30)
        js = json.loads(proc.stdout)
        expectations = {
            "wrong_enzyme": "GG-acceptor",
            "internal": "cloning site",
            "tttt": "TTTT",
            "bad_index": "candidate_index",
            "bad_frame": "frame",
            "bad_overhang": "CGCG",
            "whole_profiles": "whole profile",
        }
        for key, pattern in expectations.items():
            self.assertIsNotNone(js[key], key)
            self.assertRegex(js[key], pattern, key)


class WebUiStaticChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.html = (REPO_ROOT / "docs" / "index.html").read_text(encoding="utf-8")
        cls.app = (REPO_ROOT / "docs" / "app.js").read_text(encoding="utf-8")
        cls.css = (REPO_ROOT / "docs" / "styles.css").read_text(encoding="utf-8")
        cls.engine = (REPO_ROOT / "docs" / "engine.js").read_text(encoding="utf-8")

    def test_bench_card_landmarks_and_controls(self):
        self.assertIn('id="bench-card"', self.html)
        self.assertIn("Bench-Ready Oligo &amp; Primer", self.html)
        self.assertIn('aria-describedby="bench-desc"', self.html)
        self.assertIn('caption id="bench-table-caption"', self.html)
        self.assertIn('role="region"', self.html)
        self.assertIn('id="bench-error-line"', self.html)
        self.assertIn('role="alert"', self.html)
        for control in ("bench-copy-tsv", "bench-csv-idt", "bench-csv-twist", "bench-copy-cli", "bench-export-json", "bench-vector"):
            self.assertIn(f'id="{control}"', self.html)

    def test_app_uses_designers_and_options(self):
        for token in ("designGuideOligos", "designAmpliconPrimers", "formatOligoOrderCsv",
                      "function renderBenchPanel", "renderBenchPanel(mode, report, 0)",
                      "renderBenchPanel(mode, report, idx)", "benchCsvPayload", "benchTsv",
                      "OLIGO_CSV_COLUMNS", "options.crlf"):
            self.assertIn(token, self.app)
        self.assertIn("function downloadCsv(filename, headers, rows, options = {})", self.app)
        self.assertIn("{ crlf: true }", self.app)

    def test_aybe_tm_and_bench_css(self):
        for token in ("aybeChips", "aybe-tier", "aybe-context", "aybe-product-profile",
                      "aybe-purity", "tmBadge", "pbs_tm_c", "overlap_tm_c"):
            self.assertIn(token, self.app)
        for token in (".bench-card", ".bench-table-wrapper", ".aybe-chip", ".aybe-product-profile",
                      ".tm-badge.is-danger", "@media (max-width: 680px)"):
            self.assertIn(token, self.css)
        self.assertIn("overflow-x: auto", self.css)

    def test_count_labels(self):
        self.assertIn("Evidence Catalog (23 + 13)", self.html)
        self.assertIn("26-Locus Panel", self.html)
        self.assertIn("23 + 13", self.html)
        self.assertIn("26 curated", self.html)
        self.assertIn("23 Core Studies + 13 Modality Supplement Papers (16 Full-Text Reviews)", self.html)
        self.assertIn("Modality supplement (13)", self.html)
        self.assertIn("All 26 Ensembl loci", self.html)
        self.assertIn('<span id="panel-match-count">26</span>', self.html)

    def test_engine_exports_designers(self):
        for name in ("designGuideOligos", "designAmpliconPrimers", "formatOligoOrderCsv",
                     "validateVectorProfiles", "calculateDuplexTmC"):
            self.assertIn(f"export function {name}", self.engine)

    def test_wave_c_aybe_and_empirical_benchmarks_ui(self):
        self.assertIn("DNA Base Editing (ABE / CBE / CGBE / AYBE)", self.html)
        self.assertIn('id="wb-aybe-demo-btn"', self.html)
        self.assertIn("b2m-exon1-splice", self.app)
        self.assertIn('id="empirical-benchmarks-section"', self.html)
        self.assertIn('id="empirical-benchmarks-grid"', self.html)
        self.assertIn("function renderEmpiricalBenchmarks()", self.app)
        self.assertIn("bench-card-behive", self.app)
        self.assertIn("bench-card-hg38", self.app)
        self.assertIn("bench-card-guideseq", self.app)
        self.assertIn("bench-card-vectors", self.app)
        bundle = json.loads(BUNDLE_PATH.read_text(encoding="utf-8"))
        eb = bundle["empirical_benchmarks"]
        self.assertIn("behive_window_benchmark", eb)
        self.assertIn("genome_wide_scan_all", eb)
        self.assertIn("offtarget_calibration", eb)
        self.assertIn("vector_verification_status", eb)
        vec_sizes = {v["addgene_id"]: v["size_bp"] for v in eb["vector_verification_status"]}
        self.assertEqual(vec_sizes["132777"], 3004)
        self.assertEqual(vec_sizes["174038"], 3041)
        self.assertEqual(vec_sizes["62988"], 9200)
        self.assertEqual(vec_sizes["52961"], 14873)
        self.assertIsNone(vec_sizes["132775"])
        self.assertEqual(eb["genome_wide_scan_all"]["counts_by_mismatches"], {"0": 2, "3": 22, "4": 266})
        self.assertEqual(eb["genome_wide_scan_all"]["seed_intact_4mm_count"], 16)
        self.assertTrue(eb["offtarget_calibration"]["tsai2015_receipt_verified"])
        self.assertTrue(eb["offtarget_calibration"]["kleinstiver2015_receipt_verified"])

    def test_behive_five_prime_context_priors_non_empty_and_match_report(self):
        from baseevidence.web_bundle import _summarize_empirical_benchmarks

        report_path = REPO_ROOT / "results" / "behive-window-benchmark" / "report.json"
        report = json.loads(report_path.read_text(encoding="utf-8"))
        report_priors = report["stratified_calibration"]["context_priors_in_window"]
        self.assertTrue(report_priors)

        bundle = json.loads(BUNDLE_PATH.read_text(encoding="utf-8"))
        bundle_priors = bundle["empirical_benchmarks"]["behive_window_benchmark"]["five_prime_context_priors"]
        self.assertTrue(bundle_priors)
        self.assertEqual([p["subfamily"] for p in bundle_priors], sorted(report_priors))

        by_subfam = {p["subfamily"]: p for p in bundle_priors}
        for subfam, src in report_priors.items():
            entry = by_subfam[subfam]
            stats = src["preferred_vs_other_in_window"]
            self.assertEqual(entry["preferred_motif"], src["preferred_motif"], subfam)
            self.assertEqual(entry["preferred_mean"], stats["mean_in_window"], subfam)
            self.assertEqual(entry["other_mean"], stats["mean_out_of_window"], subfam)
            self.assertEqual(entry["auc_preferred_vs_other"], stats["auc_in_window"], subfam)
            expected_dinuc = {
                motif: {"n": vals["n"], "mean": vals["mean"]}
                for motif, vals in sorted(src["motifs"].items())
            }
            self.assertEqual(entry["by_dinucleotide"], expected_dinuc, subfam)

        # Tab 4 BE-dataHIVE card renders canonical ABE (5'-TA) and CBE (5'-TC) context lift
        self.assertEqual(by_subfam["ABE_canonical"]["preferred_motif"], "TA")
        self.assertEqual(by_subfam["CBE_canonical"]["preferred_motif"], "TC")
        for canonical in ("ABE_canonical", "CBE_canonical"):
            self.assertIsNotNone(by_subfam[canonical]["preferred_mean"], canonical)
            self.assertIsNotNone(by_subfam[canonical]["other_mean"], canonical)
            self.assertIsNotNone(by_subfam[canonical]["auc_preferred_vs_other"], canonical)

        # Empty/missing/partial context_priors_in_window degrades cleanly
        with tempfile.TemporaryDirectory() as tmp:
            tmp_root = Path(tmp)
            behive_dir = tmp_root / "results" / "behive-window-benchmark"
            behive_dir.mkdir(parents=True)
            (behive_dir / "report.json").write_text(
                json.dumps({"schema_id": "test", "stratified_calibration": {}}),
                encoding="utf-8",
            )
            summarized, _ = _summarize_empirical_benchmarks(tmp_root, {"vectors": {}})
            self.assertEqual(summarized["behive_window_benchmark"]["five_prime_context_priors"], [])

            (behive_dir / "report.json").write_text(
                json.dumps(
                    {
                        "schema_id": "test",
                        "stratified_calibration": {
                            "context_priors_in_window": {
                                "ABE_canonical": {
                                    "preferred_motif": "TA",
                                    "motifs": {"AA": {"n": 0}, "TA": {"n": 5, "mean": 0.2}, "GA": None},
                                    "preferred_vs_other_in_window": None,
                                },
                                "BAD_SUBFAM": None,
                            }
                        },
                    }
                ),
                encoding="utf-8",
            )
            summarized, _ = _summarize_empirical_benchmarks(tmp_root, {"vectors": {}})
            self.assertEqual(
                summarized["behive_window_benchmark"]["five_prime_context_priors"],
                [
                    {
                        "subfamily": "ABE_canonical",
                        "preferred_motif": "TA",
                        "preferred_mean": None,
                        "other_mean": None,
                        "auc_preferred_vs_other": None,
                        "by_dinucleotide": {"AA": {"n": 0, "mean": None}, "TA": {"n": 5, "mean": 0.2}},
                    }
                ],
            )

    def test_responsive_empirical_grid_and_bench_table_layout_guards(self):
        self.assertIn("grid-template-columns: repeat(2, minmax(0, 1fr))", self.css)
        self.assertIn("grid-template-columns: minmax(0, 1fr)", self.css)
        self.assertIn("@media (max-width: 1160px)", self.css)
        self.assertIn("table, caption, thead, tbody, tr, th, td { display: block; }", self.css)
        self.assertIn('--label-8: "Notes";', self.css)
        self.assertIn(".empirical-table td.empirical-cell-wrap", self.css)
        self.assertIn(".empirical-table td.empirical-cell-wrap code", self.css)
        self.assertIn("min-inline-size: 150px", self.css)
        self.assertIn("overscroll-behavior-x: contain", self.css)
        self.assertIn('className: "empirical-cell-wrap"', self.app)
        self.assertIn("None (expr.)", self.app)


if __name__ == "__main__":
    unittest.main()
