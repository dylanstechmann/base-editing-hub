import math
import unittest

from baseevidence.multiplex import simulate_multiplex


class MultiplexChecks(unittest.TestCase):
    def test_three_locus_universal_donor_graft_math(self):
        # B2M + CIITA + TRAC (k=3, e=0.70, q=0.90, diploid)
        rep = simulate_multiplex(loci_count=3, per_locus_cell_efficiency=0.70, purity_per_locus=0.90, confidence=0.95, ploidy=2)
        self.assertEqual(rep["schema_id"], "baseevidence-multiplex-simulation/1")
        self.assertTrue(rep["in_silico_only"])
        self.assertAlmostEqual(rep["yield_metrics"]["joint_all_loci_edited_fraction"], 0.70 ** 3, places=6)
        p_clean = (0.70 * 0.90) ** 3
        self.assertAlmostEqual(rep["yield_metrics"]["joint_all_loci_clean_fraction"], p_clean, places=6)
        expected_clones = math.ceil(math.log(0.05) / math.log(1.0 - p_clean))
        self.assertEqual(rep["yield_metrics"]["clones_needed_for_confidence"], expected_clones)

        # 3 diploid loci -> 6 simultaneous Cas9 nuclease DSBs -> C(6, 2) = 15 pairwise mis-ligation pairings vs 0 deliberate DSBs for base editors
        self.assertEqual(rep["dsb_translocation_comparison"]["cas9_nuclease_simultaneous_dsbs"], 6)
        self.assertEqual(rep["dsb_translocation_comparison"]["cas9_nuclease_pairwise_rearrangement_pairs"], 15)
        self.assertEqual(rep["dsb_translocation_comparison"]["base_editor_deliberate_dsbs"], 0)

    def test_per_locus_list_and_boundary_cases(self):
        rep = simulate_multiplex(loci_count=2, per_locus_cell_efficiency=[0.8, 0.5], purity_per_locus=1.0)
        self.assertAlmostEqual(rep["yield_metrics"]["joint_all_loci_edited_fraction"], 0.4, places=6)
        self.assertAlmostEqual(rep["yield_metrics"]["joint_all_loci_clean_fraction"], 0.4, places=6)

        zero = simulate_multiplex(loci_count=2, per_locus_cell_efficiency=0.0, purity_per_locus=1.0)
        self.assertIsNone(zero["yield_metrics"]["clones_needed_for_confidence"])

        full = simulate_multiplex(loci_count=2, per_locus_cell_efficiency=1.0, purity_per_locus=1.0)
        self.assertEqual(full["yield_metrics"]["clones_needed_for_confidence"], 1)

    def test_validation_errors(self):
        for kw in [
            {"loci_count": 0, "per_locus_cell_efficiency": 0.5},
            {"loci_count": 11, "per_locus_cell_efficiency": 0.5},
            {"loci_count": 2, "per_locus_cell_efficiency": [0.5]},
            {"loci_count": 2, "per_locus_cell_efficiency": 1.5},
            {"loci_count": 2, "per_locus_cell_efficiency": 0.5, "confidence": 1.0},
        ]:
            with self.assertRaises(ValueError):
                simulate_multiplex(**kw)


if __name__ == "__main__":
    unittest.main()
