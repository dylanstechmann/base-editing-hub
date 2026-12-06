import math
import unittest

from baseevidence.thermo import (
    assess_oligo,
    best_duplex_alignment,
    best_hairpin,
    best_self_dimer,
    best_three_prime_self_dimer,
    calculate_duplex_tm_c,
    duplex_thermo,
)


class DuplexThermoChecks(unittest.TestCase):
    def test_reference_benchmark_dna_and_rna_dna(self):
        dna = calculate_duplex_tm_c("GCGCAATGCG")
        self.assertEqual(dna["polymer"], "dna_dna")
        self.assertEqual(dna["length_nt"], 10)
        self.assertEqual(dna["na_eq_mm"], 197)
        self.assertEqual(dna["delta_h_kcal"], -82.5)
        self.assertEqual(dna["delta_s_cal"], -226.581)
        self.assertEqual(dna["delta_g37_kcal"], -12.226)
        self.assertAlmostEqual(dna["tm_c"], 46.4, delta=0.15)
        self.assertEqual(dna["gc_pct"], 70.0)
        self.assertFalse(dna["self_complementary"])
        self.assertEqual(dna["inputs"]["na_mm"], 50.0)
        self.assertEqual(dna["inputs"]["mg_mm"], 1.5)
        self.assertEqual(dna["inputs"]["dntp_mm"], 0.0)
        self.assertEqual(dna["inputs"]["k_mm"], 0.0)
        self.assertEqual(dna["inputs"]["tris_mm"], 0.0)
        self.assertEqual(dna["inputs"]["oligo_each_nm"], 250.0)

        hybrid = calculate_duplex_tm_c("GCGCAATGCG", polymer="rna_dna")
        self.assertEqual(hybrid["polymer"], "rna_dna")
        self.assertEqual(hybrid["na_eq_mm"], 197)
        self.assertEqual(hybrid["delta_h_kcal"], -90.2)
        self.assertEqual(hybrid["delta_s_cal"], -255.081)
        self.assertEqual(hybrid["delta_g37_kcal"], -11.087)
        self.assertAlmostEqual(hybrid["tm_c"], 41.5, delta=0.15)
        self.assertFalse(hybrid["self_complementary"])

    def test_duplex_thermo_alias_and_self_complementary_convention(self):
        alias = duplex_thermo("gcg caa tgcg", polymer="dna_dna")
        self.assertEqual(alias["length_nt"], 10)
        self.assertEqual(alias["delta_s_cal"], -226.581)

        palindrome = calculate_duplex_tm_c("ATGCAT")
        self.assertTrue(palindrome["self_complementary"])
        self.assertEqual(palindrome["delta_h_kcal"], -36.6)
        self.assertEqual(palindrome["delta_s_cal"], -106.789)
        non_palindrome = calculate_duplex_tm_c("ATGCAA")
        self.assertFalse(non_palindrome["self_complementary"])

    def test_salt_conversion_includes_monovalent_additives(self):
        report = calculate_duplex_tm_c("GCGCAATGCG", na_mm=10, k_mm=5, tris_mm=2, mg_mm=3, dntp_mm=1)
        expected = 10 + 5 + 2 / 2 + 120 * math.sqrt(2)
        self.assertAlmostEqual(report["na_eq_mm"], round(expected, 1))
        self.assertEqual(report["inputs"]["k_mm"], 5.0)
        self.assertEqual(report["inputs"]["tris_mm"], 2.0)

    def test_invalid_sequences_and_polymers(self):
        for sequence in ("", "A", "ACGTN", "ACGTU"):
            with self.assertRaises(ValueError):
                calculate_duplex_tm_c(sequence)
        with self.assertRaises(ValueError):
            calculate_duplex_tm_c("ACGT", polymer="dna_rna")
        with self.assertRaises(ValueError):
            calculate_duplex_tm_c("ACGT", na_mm=-1)
        with self.assertRaises(ValueError):
            calculate_duplex_tm_c("ACGT", oligo_each_nm=0)


class AlignmentChecks(unittest.TestCase):
    def test_reverse_complement_full_duplex(self):
        record = best_duplex_alignment("GCTCGATG", "CATCGAGC", min_paired=3)
        self.assertIsNotNone(record)
        self.assertEqual(record["paired_bases"], 8)
        self.assertEqual(record["total_paired_bases"], 8)
        self.assertEqual(record["mismatches"], 0)
        self.assertEqual(record["paired_segment_a"], "GCTCGATG")
        self.assertEqual(record["paired_segment_b"], "CATCGAGC")
        self.assertTrue(record["three_prime_paired"])
        self.assertTrue(record["both_three_prime_paired"])
        self.assertTrue(record["extendable"])

    def test_mismatch_is_counted(self):
        record = best_duplex_alignment("GCTCGATG", "CATCGAGT", min_paired=3)
        self.assertIsNotNone(record)
        self.assertEqual(record["mismatches"], 1)
        self.assertEqual(record["paired_bases"], 7)

    def test_internal_run_is_not_extendable_but_terminal_run_is(self):
        internal = best_duplex_alignment("GGGTTTCCC", "CAAAG", min_paired=3)
        self.assertIsNotNone(internal)
        self.assertEqual(internal["paired_bases"], 3)
        self.assertFalse(internal["three_prime_paired_a"])
        self.assertFalse(internal["extendable"])

        terminal = best_duplex_alignment("GGGTTT", "AAA", min_paired=3)
        self.assertIsNotNone(terminal)
        self.assertTrue(terminal["three_prime_paired_a"])
        self.assertTrue(terminal["extendable"])

    def test_min_paired_filter_and_self_dimer(self):
        self.assertIsNone(best_duplex_alignment("AAAA", "CCCC", min_paired=3))
        dimer = best_self_dimer("GTGCACGTACGTACGTACGT")
        self.assertIsNotNone(dimer)
        self.assertGreaterEqual(dimer["paired_bases"], 3)
        three_prime = best_three_prime_self_dimer("GTGCACGTACGTACGTACGT")
        self.assertIsNotNone(three_prime)
        self.assertTrue(three_prime["extendable"])
        self.assertTrue(three_prime["three_prime_paired"])

    def test_hairpin_requires_loop_and_stem(self):
        hairpin = best_hairpin("GCGCAAAAGCGC")
        self.assertIsNotNone(hairpin)
        self.assertEqual(hairpin["stem_length"], 4)
        self.assertEqual(hairpin["loop_length"], 4)
        self.assertEqual(hairpin["stem_sequence"], "GCGC")
        self.assertLess(hairpin["delta_g37_kcal"], 0)
        self.assertIsNone(best_hairpin("AAAAAA"))
        self.assertIsNone(best_hairpin("ATATAT"))


class AssessOligoChecks(unittest.TestCase):
    def test_assessment_is_deterministic_and_ordered(self):
        first = assess_oligo("GTGCACGTACGTACGTACGT")
        second = assess_oligo("gtg cacg tacg tacg tacg t")
        self.assertEqual(first, second)
        self.assertEqual(first["length_nt"], 20)
        self.assertEqual(first["gc_pct"], 55.0)
        self.assertEqual(first["longest_homopolymer"], 1)
        self.assertFalse(first["three_prime_gc_clamp"])
        self.assertEqual(first["na_eq_mm"], 197)
        self.assertIsNotNone(first["self_dimer"])
        self.assertIsNotNone(first["three_prime_self_dimer"])
        self.assertIsNotNone(first["hairpin"])

    def test_homopolymer_and_warnings(self):
        report = assess_oligo("AAAAAAAAAAAAAAAAAAAA")
        self.assertEqual(report["longest_homopolymer"], 20)
        self.assertEqual(report["gc_pct"], 0.0)
        self.assertTrue(any("Homopolymer" in warning for warning in report["warnings"]))
        self.assertTrue(any("GC percentage" in warning for warning in report["warnings"]))
        self.assertEqual(report["cross_dimer"], None)

    def test_cross_dimer_partner(self):
        report = assess_oligo("GCTCGATG", partner="CATCGAGC")
        self.assertIsNotNone(report["cross_dimer"])
        self.assertTrue(report["cross_dimer"]["extendable"])
        self.assertTrue(any("cross-dimer" in warning for warning in report["warnings"]))

    def test_assess_invalid(self):
        with self.assertRaises(ValueError):
            assess_oligo("")
        with self.assertRaises(ValueError):
            assess_oligo("ACGTN")


if __name__ == "__main__":
    unittest.main()
