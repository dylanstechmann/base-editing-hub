import unittest

from baseevidence.reversible_editors import analyze_adar_rna, analyze_promoter_crispri_a


class ReversibleEditorsChecks(unittest.TestCase):
    def test_adar_favorable_uag_vs_disfavored_gag_and_ac_mismatch(self):
        # Canonical 5'-UAG stop codon readthrough (UAG -> UGG Trp) at pos 17 (frame=0: codon 16..18 = TAG/UAG)
        seq = "GCCCGGCCGGCCGGCTAGCCGGCCGGCCGGCC"
        report = analyze_adar_rna(seq, position=17, duplex_half_window=10, frame=0)
        self.assertEqual(report["schema_id"], "baseevidence-adar-analysis/1")
        self.assertTrue(report["reversible_rna_level"])
        self.assertEqual(report["triplet_context"], "UAG")
        self.assertEqual(report["preference_tier"], "favorable")
        self.assertAlmostEqual(report["preference_score"], 1.0, places=3)
        self.assertEqual(report["codon_impact"]["ref_codon"], "UAG")
        self.assertEqual(report["codon_impact"]["alt_codon"], "UGG")
        self.assertEqual(report["codon_impact"]["consequence"], "stop_loss")
        # arRNA antisense guide has C opposite the target A (A-C flip mismatch)
        self.assertEqual(report["arrna_flip_base"], "C")
        self.assertEqual(report["arrna_sequence"][report["arrna_target_index_0based"]], "C")
        self.assertEqual(report["bystander_count"], 0)

        # Disfavored 5'-GAG context at pos 17 with a bystander A at pos 25
        gag_seq = "GCCCGGCCGGCCGGGGAGCCGGCCAGCCG"
        gag = analyze_adar_rna(gag_seq, position=17, duplex_half_window=10)
        self.assertEqual(gag["triplet_context"], "GAG")
        self.assertEqual(gag["preference_tier"], "disfavored")
        self.assertEqual(gag["bystander_count"], 1)
        self.assertEqual(gag["bystanders"][0]["position"], 25)

    def test_adar_rejects_non_adenosine_target(self):
        with self.assertRaises(ValueError):
            analyze_adar_rna("GCGCGCGC", position=1)

    def test_crispri_and_crispra_promoter_windows_and_pol3_flag(self):
        # Build a 450 bp sequence with TSS at pos 301 (+ strand)
        # Put an SpCas9 protospacer+PAM right at +40..+62 (inside CRISPRi optimal peak +25..+75)
        # Put another protospacer with TTTT (Pol III terminator) near +100
        # Put an upstream CRISPRa protospacer+PAM around -120 (inside CRISPRa peak -200..-75)
        # Use AT-repeat background (zero GG/CC) so only our planted SpCas9 NGG sites exist
        seq = list("AT" * 225)
        # Upstream CRISPRa site at 1-based pos 170..192 (midpoint 180 -> dist = 180 - 301 = -121)
        crispra_site = "GCTAGCTAGCTAGCTAGCTAAGG"  # 20 nt + AGG
        seq[169 : 169 + len(crispra_site)] = list(crispra_site)
        # Optimal CRISPRi site at 1-based pos 335..357 (midpoint 345 -> dist = +44)
        crispri_site = "GCTAGCTAGCTAGCTAGCTATGG"  # 20 nt + TGG, GC=50%, no TTTT
        seq[334 : 334 + len(crispri_site)] = list(crispri_site)
        # Pol III TTTT site at 1-based pos 385..407 (midpoint 395 -> dist = +94)
        pol3_site = "GCTATTTTCTAGCTAGCTAGAGG"
        seq[384 : 384 + len(pol3_site)] = list(pol3_site)
        dna = "".join(seq)

        ri = analyze_promoter_crispri_a(dna, tss_position=301, mode="crispri", editors=("spcas9_ngg",))
        self.assertEqual(ri["schema_id"], "baseevidence-promoter-analysis/1")
        self.assertEqual(ri["mode"], "crispri")
        self.assertGreaterEqual(len(ri["candidates"]), 2)
        # Best candidate should be the peak +44 non-TTTT guide
        top = ri["candidates"][0]
        self.assertEqual(top["protospacer"], "GCTAGCTAGCTAGCTAGCTA")
        self.assertTrue(top["in_optimal_peak"])
        self.assertTrue(top["gc_optimal"])
        self.assertFalse(top["has_pol3_terminator"])
        pol3_hits = [c for c in ri["candidates"] if c["protospacer"] == "GCTATTTTCTAGCTAGCTAG"]
        self.assertEqual(len(pol3_hits), 1)
        self.assertTrue(pol3_hits[0]["has_pol3_terminator"])

        ra = analyze_promoter_crispri_a(dna, tss_position=301, mode="crispra", editors=("spcas9_ngg",))
        self.assertEqual(ra["mode"], "crispra")
        self.assertTrue(any(c["protospacer"] == "GCTAGCTAGCTAGCTAGCTA" and c["in_optimal_peak"] for c in ra["candidates"]))

        with self.assertRaises(ValueError):
            analyze_promoter_crispri_a(dna, tss_position=301, mode="unknown")


if __name__ == "__main__":
    unittest.main()
