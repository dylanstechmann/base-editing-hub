import unittest

from baseevidence.offtarget_scanner import compute_cfd_score, compute_mit_score, scan_offtargets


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

    def test_cfd_score_table_and_known_doench_example(self):
        # Doench et al. 2016 worked example: rG:dA at guide position 6 scores 0.67.
        spacer = "GGGGGGGGGGGGGGGGGGGG"  # guide position 6 is G
        site = "GGGGGTGGGGGGGGGGGGGG"  # protospacer base T -> DNA target-strand A
        self.assertEqual(compute_cfd_score(spacer, site, "GGG"), 0.666667)
        self.assertEqual(compute_cfd_score(spacer, spacer, "GGG"), 1.0)
        # PAM activity uses the final two PAM bases: AGN is weaker than NGG even at an exact site.
        self.assertEqual(compute_cfd_score(spacer, spacer, "CGT"), 0.016129)
        self.assertEqual(compute_cfd_score(spacer, spacer, "AGG"), 1.0)
        # 25 nt spacers anchor to the PAM-proximal 20 positions; outside positions are unpenalized.
        long_spacer = "G" * 25
        outside = long_spacer[:4] + "T" + long_spacer[5:]
        inside = long_spacer[:6] + "T" + long_spacer[7:]
        self.assertEqual(compute_cfd_score(long_spacer, outside, "GGG"), 1.0)
        self.assertEqual(compute_cfd_score(long_spacer, inside, "GGG"), 0.636364)

    def test_score_model_both_appends_cfd_and_keeps_mit_fields(self):
        spacer = "GCTCGATGCTGCTGCTGCTG"
        ref = "TTT" + spacer + "TGG" + "AAAAA" + "ACTCGATGCTGCTGCTGCTGAGG" + "TTT"
        default = scan_offtargets(spacer, references={"r": ref}, pam="NGG", max_mismatches=2)
        both = scan_offtargets(spacer, references={"r": ref}, pam="NGG", max_mismatches=2, score_model="both")
        self.assertEqual(default["scope"], "local_reference_scan_not_whole_genome")
        self.assertNotIn("score_model", default)
        self.assertNotIn("cfd_score", default["hits"][0])
        self.assertEqual(set(default), {"schema_id", "in_silico_only", "scope", "protospacer", "pam_pattern", "max_mismatches", "seed_length", "references_scanned", "hits", "summary", "notes"})
        self.assertEqual(both["scope"], "local_reference_scan_not_whole_genome")
        self.assertEqual(both["score_model"], "both")
        self.assertEqual(len(both["hits"]), 2)
        exact = next(h for h in both["hits"] if h["total_mismatches"] == 0)
        distal = next(h for h in both["hits"] if h["total_mismatches"] == 1)
        self.assertEqual(exact["cfd_score"], 1.0)
        self.assertEqual(distal["cfd_score"], 0.9)
        self.assertIn("mit_score", distal)
        self.assertIn("cfd_specificity_score", both["summary"])
        self.assertNotIn("cfd_specificity_score", default["summary"])
        self.assertEqual(default["hits"], [{k: v for k, v in h.items() if k != "cfd_score"} for h in both["hits"]])
        self.assertEqual(both["cfd_pam_model"], "spcas9_wt_ngg")

    def test_non_ngg_pam_cfd_uses_unit_pam_weight_and_flags_inapplicable_model(self):
        spacer = "GCTCGATGCTGCTGCTGCTG"
        # SpRY NRN PAM "AAT" and SaCas9 NNGRRT PAM "AAGAAT" and SpG NGN PAM "AGT"
        for pam_pat, site_pam in (("NRN", "AAT"), ("NNGRRT", "AAGAAT"), ("NGN", "AGT")):
            ref = "CCC" + spacer + site_pam + "CCC" + "ACTCGATGCTGCTGCTGCTG" + site_pam + "CCC"
            rep = scan_offtargets(spacer, references={"r": ref}, pam=pam_pat, max_mismatches=2, score_model="both")
            self.assertEqual(rep["cfd_pam_model"], "spcas9_wt_ngg_inapplicable", pam_pat)
            exact = next(h for h in rep["hits"] if h["total_mismatches"] == 0)
            distal = next(h for h in rep["hits"] if h["total_mismatches"] == 1)
            self.assertEqual(exact["cfd_score"], 1.0, pam_pat)
            self.assertEqual(distal["cfd_score"], 0.9, pam_pat)
            self.assertLess(rep["summary"]["cfd_specificity_score"], 100.0, pam_pat)
            self.assertTrue(any("pam_weight=1.0" in note for note in rep["notes"]), pam_pat)

    def test_four_distal_mismatches_with_intact_seed_not_mislabeled_seed_disrupted(self):
        spacer = "GCTCGATGCTGCTGCTGCTG"  # seed = pos 13..20
        # 4 mismatches strictly in distal positions 1..4 (seed_mismatches == 0)
        distal4 = "ATGAGATGCTGCTGCTGCTG"
        # 4 mismatches including 1 in seed (pos 1,2,3,20)
        seed1_4 = "ATGCGATGCTGCTGCTGCTA"
        ref = "AAA" + distal4 + "AGG" + "AAA" + seed1_4 + "AGG" + "AAA"
        rep = scan_offtargets(spacer, references={"r": ref}, pam="NGG", max_mismatches=4, score_model="both")
        by_seq = {h["site_sequence"]: h for h in rep["hits"]}
        self.assertEqual(by_seq[distal4]["seed_mismatches"], 0)
        self.assertEqual(by_seq[distal4]["risk_tier"], "low_risk_distal_mismatches")
        self.assertEqual(by_seq[seed1_4]["seed_mismatches"], 1)
        self.assertEqual(by_seq[seed1_4]["risk_tier"], "low_risk_seed_disrupted")

    def test_validation(self):
        with self.assertRaises(ValueError):
            scan_offtargets("SHORT", references={"r": "ACGT" * 20})
        with self.assertRaises(ValueError):
            scan_offtargets("GCTCGATGCTGCTGCTGCTG", references={"r": "ACGT" * 20}, max_mismatches=-1)
        with self.assertRaises(ValueError):
            scan_offtargets("GCTCGATGCTGCTGCTGCTG", references={"r": "ACGT" * 20}, score_model="crisprscan")


if __name__ == "__main__":
    unittest.main()
