import math
import unittest

from baseevidence.thermo import (
    assess_oligo,
    best_duplex_alignment,
    best_hairpin,
    best_self_dimer,
    best_three_prime_cross_dimer,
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
        with self.assertRaises(ValueError):
            calculate_duplex_tm_c("ACGT", na_mm=True)
        with self.assertRaises(ValueError):
            calculate_duplex_tm_c("ACGT", mg_mm=False)
        with self.assertRaises(ValueError):
            calculate_duplex_tm_c("ACGT", oligo_each_nm=True)
        with self.assertRaises(ValueError):
            calculate_duplex_tm_c("ACGT", na_mm=float("nan"))
        with self.assertRaises(ValueError):
            calculate_duplex_tm_c("ACGT", na_mm=float("inf"))

    def test_sugimoto_1995_asymmetric_rna_dna_and_tt_step(self):
        # Sugimoto et al. (1995) RNA:DNA hybrids are strand-asymmetric: rU13/dA13 != rA13/dT13
        r_a13 = calculate_duplex_tm_c("A" * 13, polymer="rna_dna")
        r_u13 = calculate_duplex_tm_c("T" * 13, polymer="rna_dna")
        self.assertEqual(r_a13["delta_h_kcal"], -91.7)
        self.assertEqual(r_a13["tm_c"], 27.05)
        self.assertEqual(r_u13["delta_h_kcal"], -136.1)
        self.assertEqual(r_u13["tm_c"], 10.71)
        self.assertAlmostEqual(r_a13["tm_c"] - r_u13["tm_c"], 16.34, delta=0.02)

        # Strand orientation: r(CT)6/d(AG)6 vs r(AG)6/d(CT)6 must not be swapped or equal
        r_ct = calculate_duplex_tm_c("CTCTCTCTCTCT", polymer="rna_dna")
        r_ag = calculate_duplex_tm_c("AGAGAGAGAGAG", polymer="rna_dna")
        # r(CT)6 has 6 CT (-7.0, -19.7) + 5 TC (-8.6, -22.9) + init (1.9, -3.9) -> dH = -83.1
        self.assertEqual(r_ct["delta_h_kcal"], -83.1)
        # r(AG)6 has 6 AG (-9.1, -23.5) + 5 GA (-5.5, -13.5) + init (1.9, -3.9) -> dH = -80.2
        self.assertEqual(r_ag["delta_h_kcal"], -80.2)
        self.assertNotEqual(r_ct["tm_c"], r_ag["tm_c"])
        # Confirm r(CG)5 vs r(GC)5 use direct 5'->3' RNA strand steps
        r_ccgg = calculate_duplex_tm_c("CCCCGGGG", polymer="rna_dna")
        # 3 CC (-9.3) + 1 CG (-16.3) + 3 GG (-12.8) + init (1.9) = -80.7
        self.assertEqual(r_ccgg["delta_h_kcal"], -80.7)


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

    def test_three_prime_dimer_detected_behind_longer_internal_run(self):
        # seq_a has a 5-bp internal match (GGGGG) followed by mismatch (A) and 4-bp 3' match (CGTA)
        # against b_rc = GGGGGTCGTA -> seq_b = rc("GGGGGTCGTA") = TACGACCCCC.
        # Add 5'-flank on seq_b so b_lo > 0 and only seq_a's 3' end is paired.
        seq_a = "GGGGGACGTA"
        seq_b = "TACGACCCCCTTTT"
        record = best_duplex_alignment(seq_a, seq_b, min_paired=3)
        self.assertIsNotNone(record)
        self.assertEqual(record["paired_bases"], 5)
        self.assertTrue(record["three_prime_paired_a"])
        self.assertEqual(record["three_prime_paired_bases_a"], 4)
        self.assertEqual(record["three_prime_paired_bases"], 4)
        self.assertTrue(record["extendable"])

        # Self-dimer case where an internal 5-bp palindrome precedes a 3-bp 3'-terminal self-complement
        # Self sequence: AAAA + GGGGG + C + CCCCC + A + CATG (3' CATG is self-complementary 4 bp!)
        # Wait: at zero offset, rc(seq) aligns 3' CATG with 5' CATG? Use GGGGGA + C + T + CCCCC + A + ACGT:
        # At offset matching 3' ACGT (4 bp) while 5-bp internal match occurs in same alignment:
        # seq = "ACGTA" + "GGGGG" + "A" + "CCCCC" + "T" + "ACGT":
        # rc(seq) = "ACGT" + "A" + "GGGGG" + "T" + "CCCCC" + "TACGT"
        # At offset=0: pos 0..3 ACGT==ACGT (4 bp at b's 3' end!), pos 4 A==A (5 bp!), wait pick mismatch at pos 4:
        # seq = "CGTAA" + "GGGGG" + "T" + "CCCCC" + "C" + "TACG" -> rc = "CGTA" + "G" + "GGGGG" + "A" + "CCCCC" + "TTACG"
        # At offset=0: pos 0..3 CGTA==CGTA (4 bp at b's 3' end), pos 4 A!=G, pos 5..9 GGGGG==GGGGG (5 bp internal!)
        # pos 10 T!=A, pos 11..15 CCCCC==CCCCC (5 bp internal!), pos 16 C!=T, pos 17..20 TACG==TACG (4 bp at a's 3' end!)
        seq_self = "CGTAAGGGGGtCCCCCCTACG".upper()
        three_prime = best_three_prime_self_dimer(seq_self)
        self.assertIsNotNone(three_prime)
        self.assertTrue(three_prime["extendable"])
        self.assertGreaterEqual(three_prime["three_prime_paired_bases"], 4)

    def test_three_prime_cross_dimer_detected_behind_longer_internal_match(self):
        # 15-bp internal alignment at offset=0 (non-extendable) AND 6-bp 3'-extendable match at offset=18
        seq_f = "AAAAAAAGGGGCCCCAAAATCGAT"
        seq_r = "TTTTTTTGGGGCCCCTTTATCGAT"
        overall = best_duplex_alignment(seq_f, seq_r, min_paired=3)
        self.assertIsNotNone(overall)
        self.assertEqual(overall["paired_bases"], 15)
        self.assertFalse(overall["extendable"])

        cross_3p = best_three_prime_cross_dimer(seq_f, seq_r)
        self.assertIsNotNone(cross_3p)
        self.assertTrue(cross_3p["extendable"])
        self.assertEqual(cross_3p["three_prime_paired_bases"], 6)

        report = assess_oligo(seq_f, partner=seq_r)
        self.assertIsNotNone(report["three_prime_cross_dimer"])
        self.assertTrue(report["three_prime_cross_dimer"]["extendable"])
        self.assertTrue(any("Extendable cross-dimer" in w for w in report["warnings"]))

    def test_hairpin_requires_loop_and_stem(self):
        hairpin = best_hairpin("GCGCAAAAGCGC")
        self.assertIsNotNone(hairpin)
        self.assertEqual(hairpin["stem_length"], 4)
        self.assertEqual(hairpin["loop_length"], 4)
        self.assertEqual(hairpin["stem_sequence"], "GCGC")
        self.assertEqual(hairpin["model"], "santalucia_2004_unimolecular")
        # SantaLucia & Hicks (2004) Table 4 DNA loop initiation penalty for n=4 is 3.5 kcal/mol
        self.assertEqual(hairpin["loop_penalty_kcal"], 3.5)
        self.assertLess(hairpin["delta_g37_kcal"], -2.0)
        # Longer loop (n=12 -> 5.0 kcal/mol) has higher (less favorable) delta_g37 and lower tm_c
        wider = best_hairpin("GCGC" + "A" * 12 + "GCGC")
        self.assertIsNotNone(wider)
        self.assertEqual(wider["loop_penalty_kcal"], 5.0)
        self.assertGreater(wider["delta_g37_kcal"], hairpin["delta_g37_kcal"])
        self.assertLess(wider["tm_c"], hairpin["tm_c"])
        # SantaLucia & Hicks (2004) Eq. 8 triloop closing A-T penalty (+0.5 kcal/mol over 3.5 -> 4.0)
        tri_gc = best_hairpin("GCGAAACGC")
        tri_at = best_hairpin("GCAAAATGC")
        self.assertIsNotNone(tri_gc)
        self.assertIsNotNone(tri_at)
        self.assertEqual(tri_gc["loop_length"], 3)
        self.assertEqual(tri_gc["loop_penalty_kcal"], 3.5)
        self.assertEqual(tri_at["loop_length"], 3)
        self.assertEqual(tri_at["loop_penalty_kcal"], 4.0)
        # Loops > 30 nt use DNA Eq. 7 extrapolation: 6.3 + 2.44 * R * T * ln(n / 30)
        long_loop = best_hairpin("GCGCG" + "A" * 35 + "CGCGC")
        self.assertIsNotNone(long_loop)
        self.assertEqual(long_loop["loop_length"], 35)
        self.assertAlmostEqual(long_loop["loop_penalty_kcal"], 6.3 + 2.44 * (1.98720425864083 / 1000.0) * 310.15 * math.log(35 / 30), places=3)
        # Weak 3-bp AT stem with loop penalty must have positive (unstable) delta_g37_kcal
        weak = best_hairpin("ATAGGGGCTAT")
        self.assertIsNotNone(weak)
        self.assertGreater(weak["delta_g37_kcal"], 0)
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
