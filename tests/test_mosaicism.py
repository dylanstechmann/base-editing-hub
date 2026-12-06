import unittest

from baseevidence.mosaicism import simulate_mosaicism


class MosaicismChecks(unittest.TestCase):
    def test_diploid_probabilities_sum_to_one_and_match_analytic_formulas(self):
        # d=0.5, p=0.6, q=0.8 -> p_clean=0.48, p_bys=0.12, p0=0.40
        rep = simulate_mosaicism(delivery_fraction=0.5, per_allele_edit_prob=0.6, bystander_free_prob=0.8, ploidy=2, total_cells=1000)
        self.assertEqual(rep["schema_id"], "baseevidence-mosaicism-simulation/1")
        f = rep["cell_fractions"]
        total_p = (
            f["homozygous_intended_only"]
            + f["heterozygous_intended_only"]
            + f["edited_with_bystander"]
            + f["unedited"]
        )
        self.assertAlmostEqual(total_p, 1.0, places=9)
        self.assertAlmostEqual(f["homozygous_intended_only"], 0.5 * (0.48 ** 2), places=6)
        self.assertAlmostEqual(f["heterozygous_intended_only"], 0.5 * 2 * 0.48 * 0.40, places=6)
        self.assertAlmostEqual(f["unedited"], 0.5 + 0.5 * (0.40 ** 2), places=6)

        # Bulk NGS allele fraction = d * p = 0.30; any edited cell = d * (1 - 0.4^2) = 0.42
        self.assertAlmostEqual(rep["bulk_metrics"]["bulk_ngs_allele_fraction"], 0.30, places=6)
        self.assertAlmostEqual(rep["bulk_metrics"]["any_edited_cell_fraction"], 0.42, places=6)
        self.assertAlmostEqual(rep["bulk_metrics"]["allele_to_cell_ratio"], 0.42 / 0.30, places=6)

        # 100-cell grid counts sum identically to 100
        self.assertEqual(sum(rep["grid_100_counts"].values()), 100)
        self.assertEqual(len(rep["grid_100_cells"]), 100)

    def test_haploid_and_boundary_cases(self):
        hap = simulate_mosaicism(delivery_fraction=0.5, per_allele_edit_prob=0.6, bystander_free_prob=0.8, ploidy=1)
        self.assertAlmostEqual(hap["bulk_metrics"]["bulk_ngs_allele_fraction"], 0.30, places=6)
        self.assertAlmostEqual(hap["bulk_metrics"]["any_edited_cell_fraction"], 0.30, places=6)
        self.assertAlmostEqual(hap["cell_fractions"]["homozygous_intended_only"], 0.24, places=6)
        self.assertAlmostEqual(hap["cell_fractions"]["heterozygous_intended_only"], 0.0, places=6)
        self.assertEqual(sum(hap["grid_100_counts"].values()), 100)

        zero = simulate_mosaicism(delivery_fraction=0.0, per_allele_edit_prob=0.5, bystander_free_prob=1.0)
        self.assertAlmostEqual(zero["cell_fractions"]["unedited"], 1.0, places=9)
        self.assertIsNone(zero["bulk_metrics"]["allele_to_cell_ratio"])

        full = simulate_mosaicism(delivery_fraction=1.0, per_allele_edit_prob=1.0, bystander_free_prob=1.0)
        self.assertAlmostEqual(full["cell_fractions"]["homozygous_intended_only"], 1.0, places=9)
        self.assertEqual(full["grid_100_counts"]["homozygous_intended_only"], 100)

    def test_validation_rejects_out_of_range(self):
        for kw in [
            {"delivery_fraction": -0.1, "per_allele_edit_prob": 0.5, "bystander_free_prob": 1.0},
            {"delivery_fraction": 1.1, "per_allele_edit_prob": 0.5, "bystander_free_prob": 1.0},
            {"delivery_fraction": 0.5, "per_allele_edit_prob": 0.5, "bystander_free_prob": 1.0, "ploidy": 3},
            {"delivery_fraction": 0.5, "per_allele_edit_prob": 0.5, "bystander_free_prob": 1.0, "total_cells": 0},
        ]:
            with self.assertRaises(ValueError):
                simulate_mosaicism(**kw)


if __name__ == "__main__":
    unittest.main()
