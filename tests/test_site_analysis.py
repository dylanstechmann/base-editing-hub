import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from baseevidence.cli import main
from baseevidence.site_analysis import EDITOR_PRESETS, analyze_site


class SiteAnalysisChecks(unittest.TestCase):
    def test_forward_abe_zero_bystander_candidate(self):
        # Protospacer (pos 4..23): GCT CGATG CTGCTGCTGCTG, target A at pos 9 (window pos 6), PAM TGG at 24..26
        seq = "TTTGCTCGATGCTGCTGCTGCTGTGGCCC"
        report = analyze_site(seq, position=9, alt="G", editors=["spcas9_ngg"])
        self.assertEqual(report["schema_id"], "baseevidence-site-analysis/1")
        self.assertTrue(report["in_silico_only"])
        self.assertEqual(report["chemistry"], "ABE")
        self.assertEqual(report["edit_class"], "classical_ABE_conversion_class_only")
        self.assertEqual(report["required_strand"], "+")
        self.assertEqual(report["ref_base"], "A")
        self.assertEqual(report["alt_base"], "G")
        self.assertEqual(len(report["candidates"]), 1)
        cand = report["candidates"][0]
        self.assertEqual(cand["editor"], "spcas9_ngg")
        self.assertEqual(cand["strand"], "+")
        self.assertEqual(cand["protospacer"], "GCTCGATGCTGCTGCTGCTG")
        self.assertEqual(cand["pam"], "TGG")
        self.assertEqual(cand["target_window_position"], 6)
        self.assertEqual(cand["protospacer_forward_span"], [4, 23])
        self.assertEqual(cand["pam_forward_span"], [24, 26])
        self.assertEqual(cand["bystander_count"], 0)
        self.assertEqual(cand["bystanders"], [])
        self.assertEqual(report["summary"]["zero_bystander_candidates"], 1)

    def test_narrowed_abe8e_y149v_eliminates_pos8_bystander(self):
        # Target A at pos 9 (window pos 6), bystander A at pos 11 (window pos 8)
        seq = "TTTGCTCGATACTGCTGCTGCTGTGGCCC"
        report = analyze_site(seq, position=9, alt="G", editors=["spcas9_ngg", "spcas9_abe8e_y149v"])
        by_editor = {c["editor"]: c for c in report["candidates"]}
        self.assertEqual(set(by_editor), {"spcas9_ngg", "spcas9_abe8e_y149v"})
        self.assertEqual(by_editor["spcas9_ngg"]["bystander_count"], 1)
        self.assertEqual(by_editor["spcas9_ngg"]["bystanders"][0]["forward_position"], 11)
        self.assertEqual(by_editor["spcas9_ngg"]["bystanders"][0]["window_position"], 8)
        self.assertEqual(by_editor["spcas9_ngg"]["bystanders"][0]["forward_change"], "A>G")
        # ABE8e-Y149V window [4, 7] excludes pos 8 bystander
        self.assertEqual(by_editor["spcas9_abe8e_y149v"]["bystander_count"], 0)
        # Cleanest zero-bystander candidate sorts first
        self.assertEqual(report["candidates"][0]["editor"], "spcas9_abe8e_y149v")

    def test_reverse_strand_cbe_coordinates_and_bystander(self):
        # Forward seq = CCC + CCT(PAM rc=AGG) + CTACTACTACTACTAGGAAA(rc=TTTCCTAGTAGTAGTAGTAG) + TTT
        # Target G at forward pos 22 (- strand C at window pos 5), bystander G at pos 23 (- strand C at window pos 4)
        seq = "CCCCCTCTACTACTACTACTAGGAAATTT"
        report = analyze_site(seq, position=22, alt="A", editors=["spcas9_ngg", "spcas9_ye1_cbe"])
        self.assertEqual(report["chemistry"], "CBE")
        self.assertEqual(report["required_strand"], "-")
        by_editor = {c["editor"]: c for c in report["candidates"]}
        self.assertEqual(set(by_editor), {"spcas9_ngg", "spcas9_ye1_cbe"})

        sp = by_editor["spcas9_ngg"]
        self.assertEqual(sp["strand"], "-")
        self.assertEqual(sp["protospacer"], "TTTCCTAGTAGTAGTAGTAG")
        self.assertEqual(sp["pam"], "AGG")
        self.assertEqual(sp["target_window_position"], 5)
        self.assertEqual(sp["protospacer_forward_span"], [7, 26])
        self.assertEqual(sp["pam_forward_span"], [4, 6])
        self.assertEqual(sp["bystander_count"], 1)
        self.assertEqual(sp["bystanders"][0]["forward_position"], 23)
        self.assertEqual(sp["bystanders"][0]["window_position"], 4)
        self.assertEqual(sp["bystanders"][0]["forward_change"], "G>A")

        # YE1 window [5, 7] excludes the window-pos-4 bystander
        self.assertEqual(by_editor["spcas9_ye1_cbe"]["bystander_count"], 0)

    def test_reverse_strand_abe_t_to_c(self):
        # - strand protospacer: GGGGATGTTTTTTTTTTTTT (target A at window pos 5) + TGG (PAM)
        # Forward revcomp: CCA + AAAAAAAAAAAAACATCCCC
        seq = "CCAAAAAAAAAAAAAACATCCCC"
        # Forward len=23; - strand target index 4 -> forward index 22-4=18 -> 1-based pos 19 ('T')
        report = analyze_site(seq, position=19, alt="C", editors=["spcas9_ngg"])
        self.assertEqual(report["chemistry"], "ABE")
        self.assertEqual(report["required_strand"], "-")
        self.assertEqual(len(report["candidates"]), 1)
        cand = report["candidates"][0]
        self.assertEqual(cand["protospacer"], "GGGGATGTTTTTTTTTTTTT")
        self.assertEqual(cand["pam"], "TGG")
        self.assertEqual(cand["target_window_position"], 5)
        self.assertEqual(cand["bystander_count"], 0)

    def test_relaxed_spg_and_sacas9_pams(self):
        # PAM AGA matches SpG (NGN) and SpRY (NRN), not SpCas9 (NGG)
        seq = "TTTGCTCGATGCTGCTGCTGCTGAGACCC"
        report = analyze_site(seq, position=9, alt="G", editors=["spcas9_ngg", "spg_ngn", "spry_nrn"])
        editors_found = {c["editor"] for c in report["candidates"]}
        self.assertNotIn("spcas9_ngg", editors_found)
        self.assertIn("spg_ngn", editors_found)
        self.assertIn("spry_nrn", editors_found)

        # SaCas9: 21 nt protospacer + NNGRRT (e.g. AAGAAT)
        sa_seq = "GCTCGATGCTGCTGCTGCTGCAAGAAT"
        sa_report = analyze_site(sa_seq, position=6, alt="G", editors=["sacas9_nngrrt"])
        self.assertEqual(len(sa_report["candidates"]), 1)
        self.assertEqual(sa_report["candidates"][0]["pam"], "AAGAAT")
        self.assertEqual(len(sa_report["candidates"][0]["protospacer"]), 21)

    def test_transversions_and_no_change(self):
        seq = "TTTGCTCGATGCTGCTGCTGCTGTGGCCC"
        tv = analyze_site(seq, position=9, alt="T")
        self.assertEqual(tv["chemistry"], "AYBE")
        self.assertEqual(tv["required_strand"], "+")
        self.assertGreaterEqual(len(tv["candidates"]), 1)
        self.assertIn("prime_editing", tv["recommended_modalities"])
        self.assertIn("aybe", tv["recommended_modalities"])
        self.assertIn(tv["aybe_context"]["target_products"]["T"], ("minor", "secondary"))
        self.assertTrue(tv["aybe_context"]["purity_caution"])

        # A transversion that is not an AYBE substrate remains outside classical classes.
        gt = analyze_site(seq, position=8, alt="T", editors=["spcas9_ngg"])
        self.assertEqual(gt["chemistry"], "transversion")

        cg = analyze_site(seq, position=7, alt="G")  # pos 7 is C -> G (CGBE!)
        self.assertEqual(cg["chemistry"], "CGBE")
        self.assertIn("prime_editing", cg["recommended_modalities"])
        self.assertIn("cgbe", cg["recommended_modalities"])
        self.assertIsNotNone(cg["cgbe_motif"])
        self.assertGreaterEqual(cg["summary"]["total_candidates"], 1)

        # Verify WCW / TCW / CCN CGBE motif classification (Yuan et al., 2021)
        # Put 5'-TCA-3' (TCW favorable) at pos 8 (idx 7) inside window 4..7 with NGG PAM at pos 24..26
        tcw_seq = "TTTGCTTCATGCTGCTGCTGCTGTGGCCC"
        tcw = analyze_site(tcw_seq, position=8, alt="G", editors=["spcas9_opti_cgbe"])
        self.assertEqual(tcw["cgbe_motif"]["triplet"], "TCA")
        self.assertEqual(tcw["cgbe_motif"]["motif_class"], "TCW")
        self.assertTrue(tcw["cgbe_motif"]["favorable"])
        self.assertEqual(tcw["summary"]["total_candidates"], 1)

        # Put 5'-CCG-3' (CCN favorable for hA3G-OPTI-CGBE) at pos 7
        ccn_seq = "TTTGCCCGATGCTGCTGCTGCTGTGGCCC"
        ccn = analyze_site(ccn_seq, position=7, alt="G", editors=["spcas9_opti_cgbe"])
        self.assertEqual(ccn["cgbe_motif"]["motif_class"], "CCN")
        self.assertIn("hA3G-OPTI-CGBE", ccn["cgbe_motif"]["recommended_editor"])

        nc = analyze_site(seq, position=9, alt="A")
        self.assertEqual(nc["chemistry"], "no_sequence_change")
        self.assertEqual(nc["candidates"], [])

    def test_aybe_forward_a_to_c_at_primary_and_minor_positions(self):
        primary_seq = "TTT" + "GCTGCCAA" + "GCTGCTGCTGCT" + "TGG" + "CCC"
        primary = analyze_site(primary_seq, position=10, alt="C", editors=["spcas9_aybe_v3"])
        self.assertEqual(primary["chemistry"], "AYBE")
        self.assertEqual(primary["required_strand"], "+")
        self.assertEqual(primary["aybe_context"]["window_tier"], "primary")
        self.assertEqual(primary["aybe_context"]["target_products"]["C"], "primary")
        self.assertEqual(primary["aybe_context"]["centered_trinucleotide"], "CAA")
        self.assertEqual(primary["aybe_context"]["context_class"], "favored")
        self.assertFalse(primary["aybe_context"]["purity_caution"])
        self.assertEqual(primary["candidates"][0]["target_window_position"], 7)

        minor_seq = "GCTG" + "A" + "A" + "GG" + "GCTGCTGCTGCT" + "TGG" + "CCC"
        minor = analyze_site(minor_seq, position=5, alt="C", editors=["spcas9_aybe_v3"], frame=0)
        self.assertEqual(minor["chemistry"], "AYBE")
        self.assertEqual(minor["aybe_context"]["window_tier"], "minor")
        self.assertEqual(minor["aybe_context"]["target_products"]["C"], "minor")
        self.assertTrue(minor["aybe_context"]["purity_caution"])
        cand = minor["candidates"][0]
        self.assertEqual(cand["target_window_position"], 5)
        self.assertEqual(cand["bystander_count"], 1)
        bystander = cand["bystanders"][0]
        self.assertEqual(bystander["forward_position"], 6)
        self.assertEqual(bystander["forward_change"], "A>G")
        self.assertEqual(bystander["aybe_products"]["dominant"], "G")
        self.assertEqual(bystander["aybe_products"]["roles"]["G"], "dominant")
        self.assertEqual(cand["combined_window_codon_impacts"][0]["ref_codon"], "GAA")
        self.assertEqual(cand["combined_window_codon_impacts"][0]["alt_codon"], "GCG")

    def test_aybe_tail_nine_bystander_uses_a_to_g(self):
        seq = "GCTG" + "A" + "CCG" + "A" + "GCTGCTGCTGC" + "TGG" + "CCC"
        report = analyze_site(seq, position=5, alt="C", editors=["spcas9_aybe_v3"])
        cand = report["candidates"][0]
        self.assertEqual(cand["target_window_position"], 5)
        self.assertEqual(cand["bystander_count"], 1)
        bystander = cand["bystanders"][0]
        self.assertEqual(bystander["window_position"], 9)
        self.assertEqual(bystander["forward_change"], "A>G")
        self.assertEqual(bystander["aybe_products"]["dominant"], "G")

    def test_aybe_reverse_t_to_g_maps_complement_products(self):
        seq = "CCAAAAAAAAAAAAAACATCCCC"
        report = analyze_site(seq, position=19, alt="G", editors=["spcas9_aybe_v3"])
        self.assertEqual(report["chemistry"], "AYBE")
        self.assertEqual(report["required_strand"], "-")
        self.assertEqual(report["aybe_context"]["centered_trinucleotide"][1], "A")
        self.assertEqual(len(report["candidates"]), 1)
        cand = report["candidates"][0]
        self.assertEqual(cand["strand"], "-")
        self.assertEqual(cand["aybe_context"]["target_products"]["C"], "primary" if cand["target_window_position"] in (7, 8) else "minor")

    def test_aybe_zero_candidates_still_reports_context(self):
        report = analyze_site("AAAAAAAAAAAAAAAAAAAA", position=10, alt="C", editors=["spcas9_aybe_v3"])
        self.assertEqual(report["chemistry"], "AYBE")
        self.assertEqual(report["candidates"], [])
        self.assertEqual(report["summary"]["total_candidates"], 0)
        self.assertIsNotNone(report["aybe_context"])
        self.assertIsNone(report["aybe_context"]["window_tier"])
        self.assertTrue(report["aybe_context"]["purity_caution"])

    def test_codon_frame_annotations_and_combined_window(self):
        # Frame 0: ATG(M) CCC(P) TTG(L) TTG(L) TTG(L) TTG(L) TT + AGG
        # Target C at pos 4 -> T (TCC, Ser, missense); bystanders at pos 5 (CTC, Leu, missense) & pos 6 (CCT, Pro, synonymous)
        # Combined all-window edit of codon 4..6: CCC -> TTT (Phe)
        seq = "ATGCCCTTGTTGTTGTTGTTAGG"
        report = analyze_site(seq, position=4, alt="T", editors=["spcas9_ngg"], frame=0)
        self.assertEqual(report["target_codon_impact"]["ref_codon"], "CCC")
        self.assertEqual(report["target_codon_impact"]["alt_codon"], "TCC")
        self.assertEqual(report["target_codon_impact"]["ref_aa"], "P")
        self.assertEqual(report["target_codon_impact"]["alt_aa"], "S")
        self.assertEqual(report["target_codon_impact"]["consequence"], "missense")

        cand = report["candidates"][0]
        self.assertEqual(cand["bystander_count"], 2)
        consequences = {b["forward_position"]: b["codon_impact"]["consequence"] for b in cand["bystanders"]}
        self.assertEqual(consequences, {5: "missense", 6: "synonymous"})
        self.assertEqual(cand["combined_window_codon_impacts"][0]["ref_codon"], "CCC")
        self.assertEqual(cand["combined_window_codon_impacts"][0]["alt_codon"], "TTT")
        self.assertEqual(cand["combined_window_codon_impacts"][0]["alt_aa"], "F")

        # Nonsense edit check: CAG -> TAG
        stop_seq = "ATGCAGGTTGTTGTTGTTGTAGG"
        stop_report = analyze_site(stop_seq, position=4, alt="T", editors=["spcas9_ngg"], frame=0)
        self.assertEqual(stop_report["target_codon_impact"]["consequence"], "nonsense")
        self.assertEqual(stop_report["target_codon_impact"]["alt_aa"], "*")

    def test_minus_strand_coding_frame_translation(self):
        # Real COL7A1 c.5047..5052 motif on GRCh38 '+' strand: ...ATTTCA... (revcomp = TGAAAT: TGA stop + AAT Asn)
        # Put ATTTCA at pos 5..10 of a 29-nt sequence so revcomp has TGAAAT at rc pos 20..25 (0-based 19..24 -> frame=1)
        # Target A at forward pos 10 (rc pos 20 = 'T' of TGA) -> G (rc 'C' -> CGA Arg, stop_loss!)
        # Bystander A at forward pos 5 (rc pos 25 = 'T' of AAT) -> G (rc 'C' -> AAC Asn, synonymous!)
        seq = "GGGGATTTCATCCATCCTCTCCAGGTTTT"
        # Verify: len=29, seq[4:10] = 'ATTTCA', revcomp('ATTTCA') = 'TGAAAT'
        # Forward pos 10 = 'A' -> rc 0-based index = 29 - 10 = 19 -> frame = 19 % 3 = 1
        rep = analyze_site(seq, position=10, alt="G", editors=["spcas9_ngg"], frame=1, coding_strand="-")
        self.assertEqual(rep["coding_strand"], "-")
        self.assertEqual(rep["target_codon_impact"]["ref_codon"], "TGA")
        self.assertEqual(rep["target_codon_impact"]["alt_codon"], "CGA")
        self.assertEqual(rep["target_codon_impact"]["ref_aa"], "*")
        self.assertEqual(rep["target_codon_impact"]["alt_aa"], "R")
        self.assertEqual(rep["target_codon_impact"]["consequence"], "stop_loss")
        self.assertEqual(rep["target_codon_impact"]["codon_forward_span"], [8, 10])

    def test_validation_and_normalization(self):
        # Lowercase and whitespace are normalized
        rep = analyze_site("  ttt gct cga tgc tgc tgc tgc tgt ggc cc ", position=9, alt="g", editors=["spcas9_ngg"])
        self.assertEqual(len(rep["candidates"]), 1)

        # Short sequence returns 0 candidates cleanly
        short = analyze_site("ACGTACGT", position=4, alt="G")
        self.assertEqual(short["candidates"], [])

        for kwargs in [
            {"sequence": "", "position": 1, "alt": "G"},
            {"sequence": "ACGTN", "position": 1, "alt": "G"},
            {"sequence": "ACGT", "position": 0, "alt": "G"},
            {"sequence": "ACGT", "position": 5, "alt": "G"},
            {"sequence": "ACGT", "position": 1, "alt": "U"},
            {"sequence": "ACGT", "position": 1, "alt": "G", "editors": ["unknown_editor"]},
            {"sequence": "ACGT", "position": 1, "alt": "G", "frame": 3},
        ]:
            with self.assertRaises(ValueError):
                analyze_site(**kwargs)

        self.assertIn("spcas9_ngg", EDITOR_PRESETS)

    def test_cli_analyze_site_stdout_and_append_only_out(self):
        seq = "TTTGCTCGATGCTGCTGCTGCTGTGGCCC"
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main(["analyze-site", "--sequence", seq, "--position", "9", "--alt", "G", "--editors", "spcas9_ngg"])
        self.assertEqual(code, 0)
        parsed = json.loads(buf.getvalue())
        self.assertEqual(parsed["schema_id"], "baseevidence-site-analysis/1")
        self.assertEqual(len(parsed["candidates"]), 1)

        with tempfile.TemporaryDirectory() as tmp:
            out_path = Path(tmp) / "site.json"
            buf2 = io.StringIO()
            with redirect_stdout(buf2):
                code2 = main([
                    "analyze-site", "--sequence", seq, "--position", "9", "--alt", "G",
                    "--editors", "spcas9_ngg", "--frame", "0", "--out", str(out_path),
                ])
            self.assertEqual(code2, 0)
            self.assertTrue(out_path.is_file())
            self.assertEqual(json.loads(out_path.read_text(encoding="utf-8"))["schema_id"], "baseevidence-site-analysis/1")
            # Append-only guard rejects overwriting existing file
            with self.assertRaises(SystemExit):
                main(["analyze-site", "--sequence", seq, "--position", "9", "--alt", "G", "--out", str(out_path)])

    def test_aybe_top_level_pam_class_weakness_respects_canonical_ngg_candidate(self):
        # Canonical NGG protospacer with target A at window pos 7 (index 6) and PAM TGG
        # Checking both spcas9_aybe_v3 (NGG) and spg_aybe_v3 (NGN) must NOT mark top-level
        # aybe_context.pam_class_weakness=True when the top-ranked candidate uses canonical NGG.
        seq = "TTTTTTCTCTGGAGTCTCTCCTCTGGTTTTTT"  # pos 7..26 = CTCTGGAGTCTCTCCTCTGG -> A at pos 7 of spacer, PAM TGG?
        # Build explicit exact sequence: prefix(4) + spacer(20: CTCTGGAGTCTCTCTCTGTC -> A at pos 7) + PAM(TGG) + suffix(4)
        seq = "TTTT" + "CTCTGGAGTCTCTCTCTGTC" + "TGG" + "TTTT"
        rep = analyze_site(seq, position=11, alt="C", editors=["spcas9_aybe_v3", "spg_aybe_v3"])
        self.assertEqual(rep["chemistry"], "AYBE")
        self.assertGreaterEqual(len(rep["candidates"]), 1)
        self.assertEqual(rep["candidates"][0]["editor"], "spcas9_aybe_v3")
        self.assertFalse(rep["candidates"][0]["pam_class_weakness"])
        self.assertFalse(rep["aybe_context"]["pam_class_weakness"])

        # When only relaxed NGN PAM exists (AGA instead of TGG), top candidate is spg_aybe_v3 -> True
        seq_ngn = "TTTT" + "CTCTGGAGTCTCTCTCTGTC" + "AGA" + "TTTT"
        rep_ngn = analyze_site(seq_ngn, position=11, alt="C", editors=["spcas9_aybe_v3", "spg_aybe_v3"])
        self.assertGreaterEqual(len(rep_ngn["candidates"]), 1)
        self.assertEqual(rep_ngn["candidates"][0]["editor"], "spg_aybe_v3")
        self.assertTrue(rep_ngn["candidates"][0]["pam_class_weakness"])
        self.assertTrue(rep_ngn["aybe_context"]["pam_class_weakness"])


if __name__ == "__main__":
    unittest.main()
