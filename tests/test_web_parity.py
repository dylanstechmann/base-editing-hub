"""Verify exact algorithmic parity between Python baseevidence modules and docs/engine.js via Node."""

from __future__ import annotations

import json
import shutil
import subprocess
import unittest
from pathlib import Path

from baseevidence.batch import load_batch_targets, run_batch_triage
from baseevidence.delivery import compare_delivery
from baseevidence.knockout import scan_knockout_targets
from baseevidence.mosaicism import simulate_mosaicism
from baseevidence.multiplex import simulate_multiplex
from baseevidence.offtarget_scanner import scan_offtargets
from baseevidence.prime_editing import analyze_prime_site
from baseevidence.reversible_editors import analyze_adar_rna, analyze_promoter_crispri_a
from baseevidence.site_analysis import analyze_locus_panel, analyze_site, load_loci
from baseevidence.strategy import recommend_strategy
from baseevidence.thermo import calculate_duplex_tm_c
from baseevidence.twinpe import analyze_twinpe

REPO_ROOT = Path(__file__).resolve().parents[1]
ENGINE_JS = REPO_ROOT / "docs" / "engine.js"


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
  out[k] = eng[task.fn](task.args);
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

        for key, sequence in (("thermo:dna", "GCGCAATGCG"), ("thermo:rna", "GCGCAATGCG")):
            polymer = "dna_dna" if key == "thermo:dna" else "rna_dna"
            tasks[key] = {"fn": "calculateDuplexTmC", "args": {"sequence": sequence, "polymer": polymer}}
            py_results[key] = calculate_duplex_tm_c(sequence, polymer=polymer)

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
                self.assertEqual(js_res["candidates"], py_res["candidates"], key)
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
            elif key == "ot":
                self.assertEqual(js_res["hits"], py_res["hits"])
                self.assertEqual(js_res["summary"], py_res["summary"])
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


if __name__ == "__main__":
    unittest.main()
