import unittest

from baseevidence.offtarget_scanner import compute_mit_score, scan_offtargets


class OfftargetScannerChecks(unittest.TestCase):
    def test_exact_distal_seed_and_reverse_strand_hits(self):
        spacer = "GCTCGATGCTGCTGCTGCTG"  # len 20; seed = positions 13..20 ("TGCTGCTG")
        # 1. Exact match on + strand with TGG PAM
        # 2. 1-mismatch PAM-distal (pos 1 G->A) -> high_risk_seed_match
        # 3. 2-mismatch inside seed (pos 19 T->A, pos 20 G->A) -> low_risk_seed_disrupted (Wait: 2 seed mm -> low/moderate)
        # 4. Exact match on - strand (revcomp of spacer+AGG = CCT + CAGCAGCAGCAGCATCGAGC)
        ref = (
            "TTT"
            + "GCTCGATGCTGCTGCTGCTGTGG"  # exact (+)
            + "AAAAA"
            + "ACTCGATGCTGCTGCTGCTGAGG"  # 1 distal mm (+) -> high_risk_seed_match
            + "AAAAA"
            + "GCTCGATGCTGCTGCTGCAATGG"  # 2 seed mm (pos 19,20) (+)
            + "AAAAA"
            + "CCTCAGCAGCAGCAGCATCGAGC"  # exact (-)
            + "TTT"
        )
        report = scan_offtargets(spacer, references={"demo_region": ref}, pam="NGG", max_mismatches=3)
        self.assertEqual(report["schema_id"], "baseevidence-offtarget-scan/1")
        self.assertEqual(report["scope"], "local_reference_scan_not_whole_genome")
        hits = report["hits"]
        self.assertEqual(len(hits), 4)

        exact = [h for h in hits if h["total_mismatches"] == 0]
        self.assertEqual(len(exact), 2)
        self.assertEqual({h["strand"] for h in exact}, {"+", "-"})
        self.assertTrue(all(h["risk_tier"] == "exact_match" for h in exact))

        distal = [h for h in hits if h["total_mismatches"] == 1][0]
        self.assertEqual(distal["seed_mismatches"], 0)
        self.assertEqual(distal["mismatch_positions"], [1])
        self.assertEqual(distal["risk_tier"], "high_risk_seed_match")

        seed_mm = [h for h in hits if h["total_mismatches"] == 2][0]
        self.assertEqual(seed_mm["seed_mismatches"], 2)
        self.assertEqual(seed_mm["mismatch_positions"], [19, 20])
        self.assertEqual(seed_mm["risk_tier"], "low_risk_seed_disrupted")

        # MIT position-weighted scoring monotonicity and BE window flags
        self.assertEqual(exact[0]["mit_score"], 1.0)
        self.assertEqual(distal["mit_score"], 1.0)  # pos 1 weight is 0.0 in Hsu et al. 2013
        self.assertLess(seed_mm["mit_score"], 0.05)
        self.assertGreater(distal["mit_score"], seed_mm["mit_score"])
        self.assertTrue(distal["window_4_8_has_a"])  # G-C-T-C-G-A-T-G -> pos 4..8 is CGATG (has C & A)
        self.assertTrue(distal["window_4_8_has_c"])
        self.assertGreater(report["summary"]["local_specificity_score"], 0.0)
        self.assertLess(report["summary"]["local_specificity_score"], 100.0)
        self.assertEqual(report["summary"]["offtarget_hits_with_window_a"], 2)
        self.assertEqual(report["summary"]["offtarget_hits_with_window_c"], 2)

    def test_mit_score_seed_vs_distal_and_spacing_damping(self):
        # Single PAM-distal mismatch (pos 3) scores much higher than PAM-proximal seed mismatch (pos 14)
        self.assertGreater(compute_mit_score([3], 20), compute_mit_score([14], 20))
        # Spaced double mismatches (pos 1, 18) score higher than adjacent clustered mismatches (pos 17, 18)
        self.assertGreater(compute_mit_score([1, 18], 20), compute_mit_score([17, 18], 20))
        # Window 4-8 without any A (TGGGG inside positions 4..8) flags window_4_8_has_a=False
        spacer_no_a = "GGTTGGGGTGGGGTTGGGGG"
        ref = "TTT" + "AGTTGGGGTGGGGTTGGGGGAGG" + "TTT"
        rep = scan_offtargets(spacer_no_a, references={"r": ref}, pam="NGG", max_mismatches=2)
        self.assertEqual(len(rep["hits"]), 1)
        self.assertFalse(rep["hits"][0]["window_4_8_has_a"])
        self.assertFalse(rep["hits"][0]["window_4_8_has_c"])
        self.assertEqual(rep["summary"]["offtarget_hits_with_window_a"], 0)

    def test_validation(self):
        with self.assertRaises(ValueError):
            scan_offtargets("SHORT", references={"r": "ACGT" * 20})
        with self.assertRaises(ValueError):
            scan_offtargets("GCTCGATGCTGCTGCTGCTG", references={"r": "ACGT" * 20}, max_mismatches=-1)


if __name__ == "__main__":
    unittest.main()
