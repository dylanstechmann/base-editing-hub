import unittest

from baseevidence.offtarget_scanner import scan_offtargets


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

    def test_validation(self):
        with self.assertRaises(ValueError):
            scan_offtargets("SHORT", references={"r": "ACGT" * 20})
        with self.assertRaises(ValueError):
            scan_offtargets("GCTCGATGCTGCTGCTGCTG", references={"r": "ACGT" * 20}, max_mismatches=-1)


if __name__ == "__main__":
    unittest.main()
