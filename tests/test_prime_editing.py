import unittest

from baseevidence.prime_editing import analyze_prime_site


class PrimeEditingChecks(unittest.TestCase):
    def test_forward_transversion_pegrna_pbs_rtt_geometry(self):
        # Construct forward sequence with SpCas9 PAM TGG right after 20 nt protospacer:
        # Prefix (5 nt): AAAAA (pos 1..5)
        # Protospacer (20 nt, pos 6..25): GCTCGATGCTGCTGCTGCTG
        #   - pos 17 of protospacer = forward pos 22 ('C') -> nick between pos 22 and pos 23!
        #   - pos 18 of protospacer = forward pos 23 ('T') -> nick_to_edit_distance = 1
        #   - pos 20 of protospacer = forward pos 25 ('G') -> nick_to_edit_distance = 3
        # PAM (pos 26..28): TGG
        # Downstream (20 nt, pos 29..48): AACCGGTTAACCGGTTAACC
        seq = "AAAAAGCTCGATGCTGCTGCTGCTGTGGAACCGGTTAACCGGTTAACC"
        # Edit forward pos 25 ('G' -> 'T', a transversion!)
        report = analyze_prime_site(
            seq,
            position=25,
            alt="T",
            editors=("spcas9_ngg",),
            pbs_length=13,
            rtt_overhang=10,
            max_nick_distance=15,
        )
        self.assertEqual(report["schema_id"], "baseevidence-prime-analysis/1")
        self.assertTrue(report["in_silico_only"])
        self.assertEqual(report["ref_base"], "G")
        self.assertEqual(report["alt_base"], "T")
        self.assertEqual(report["edit_type"], "transversion")
        self.assertGreaterEqual(len(report["candidates"]), 1)

        fwd = [c for c in report["candidates"] if c["strand"] == "+" and c["protospacer"] == "GCTCGATGCTGCTGCTGCTG"]
        self.assertEqual(len(fwd), 1)
        cand = fwd[0]
        self.assertEqual(cand["pam"], "TGG")
        self.assertEqual(cand["nick_forward_position"], 22)
        self.assertEqual(cand["nick_to_edit_distance"], 3)
        self.assertEqual(len(cand["pbs_sequence"]), 13)
        # Flap 13 nt ending at pos 22 (0-based indices 9..22): seq[9:22] = "GATGCTGCTGCTG" -> revcomp = "CAGCAGCAGCATC"
        self.assertEqual(cand["pbs_sequence"], "CAGCAGCAGCATC")
        self.assertEqual(cand["pbs_tm_c"], 50.93)
        self.assertEqual(cand["pbs_delta_g37_kcal"], -14.194)
        self.assertEqual(cand["pbs_na_eq_mm"], 197)
        self.assertEqual(cand["pbs_thermo_inputs"]["polymer"], "rna_dna")
        self.assertFalse(any("PBS RNA:DNA Tm" in warning for warning in cand["warnings"]))
        # Edited flap starts at pos 23 (idx 22), edit idx 24 ('G'->'T'), overhang 10 nt (indices 25..35):
        # seq[22:24]='CT' + 'T' + seq[25:35]='TGGAACCGGT' -> 'CTTTGGAACCGGT' (len 13)
        # revcomp('CTTTGGAACCGGT') = 'ACCGGTTCCAAAG'
        self.assertEqual(cand["rtt_sequence"], "ACCGGTTCCAAAG")
        self.assertFalse(cand["rtt_starts_with_c"])

    def test_pbs_tm_warning_outside_band(self):
        seq = "AAAAA" + "GCTG" + "T" * 13 + "CGG" + "TGG" + "AACCGGTTAACCGGTTAACC"
        report = analyze_prime_site(seq, position=25, alt="T", editors=("spcas9_ngg",))
        cand = next(c for c in report["candidates"] if c["strand"] == "+" and c["pbs_sequence"] == "AAAAAAAAAAAAA")
        self.assertEqual(cand["pbs_sequence"], "AAAAAAAAAAAAA")
        self.assertLess(cand["pbs_tm_c"], 32.0)
        self.assertTrue(any("PBS RNA:DNA Tm" in warning for warning in cand["warnings"]))

    def test_rtt_starts_with_c_warning_and_reverse_strand(self):
        # Put 'G' as last base of overhang -> revcomp starts with 'C'!
        # seq[25:35] ending in 'G': 'TGGAACCGGG' -> edited flap ends with 'G' -> rtt_sequence[0] == 'C'
        seq = "AAAAAGCTCGATGCTGCTGCTGCTGTGGAACCGGGAACCGGTTAACC"
        report = analyze_prime_site(seq, position=25, alt="T", editors=("spcas9_ngg",), pbs_length=13, rtt_overhang=10)
        fwd = [c for c in report["candidates"] if c["strand"] == "+" and c["protospacer"] == "GCTCGATGCTGCTGCTGCTG"][0]
        self.assertTrue(fwd["rtt_starts_with_c"])
        self.assertTrue(any("5'-C" in w for w in fwd["warnings"]))

    def test_pe3_secondary_nick_detection(self):
        # Add an opposite-strand PAM ('CCA' on + strand = 'TGG' on - strand) ~55 bp downstream of primary nick
        # Primary nick at pos 22; put 'CCA' at pos 75..77 -> - strand nick near pos 80 (delta = +58 bp -> in PE3 range 40..90!)
        prefix = "AAAAAGCTCGATGCTGCTGCTGCTGTGGAACCGGTTAACCGGTTAACC"  # len 48
        spacer = "ATATATATATATATATATATATATAT"  # len 26 (pos 49..74)
        opp_site = "CCAGCTAGCTAGCTAGCTAGCTAAAA"  # pos 75..77 = CCA (rc PAM TGG), protospacer pos 78..97
        seq = prefix + spacer + opp_site
        report = analyze_prime_site(seq, position=25, alt="T", editors=("spcas9_ngg",))
        fwd = [c for c in report["candidates"] if c["strand"] == "+" and c["protospacer"] == "GCTCGATGCTGCTGCTGCTG"][0]
        self.assertGreaterEqual(len(fwd["pe3_nick_guides"]), 1)
        pe3 = fwd["pe3_nick_guides"][0]
        self.assertEqual(pe3["strand"], "-")
        self.assertTrue(40 <= abs(pe3["nick_offset_from_primary"]) <= 90)

    def test_small_insertion_and_deletion_and_validation(self):
        seq = "AAAAAGCTCGATGCTGCTGCTGCTGTGGAACCGGTTAACCGGTTAACC"
        ins = analyze_prime_site(seq, position=25, alt="GAT", editors=("spcas9_ngg",))
        self.assertEqual(ins["edit_type"], "insertion_or_replacement")
        self.assertGreaterEqual(len(ins["candidates"]), 1)

        dele = analyze_prime_site(seq, position=25, alt="", editors=("spcas9_ngg",))
        self.assertEqual(dele["edit_type"], "deletion")
        self.assertGreaterEqual(len(dele["candidates"]), 1)

        with self.assertRaises(ValueError):
            analyze_prime_site(seq, position=25, alt="G")  # identical no-op
        with self.assertRaises(ValueError):
            analyze_prime_site("ACGT", position=0, alt="T")
        with self.assertRaises(ValueError):
            analyze_prime_site(seq, position=25, alt="T", pbs_length=4)
        with self.assertRaises(ValueError):
            analyze_prime_site(seq, position=25, alt="T", epeg_motif="nonexistent")

    def test_epegrna_motifs_and_non_interfering_linker_selection(self):
        seq = "AAAAAGCTCGATGCTGCTGCTGCTGTGGAACCGGTTAACCGGTTAACC"
        tevo = analyze_prime_site(seq, position=25, alt="T", editors=("spcas9_ngg",), epeg_motif="tevopreQ1")
        self.assertEqual(tevo["parameters"]["epeg_motif"], "tevopreQ1")
        cand = [c for c in tevo["candidates"] if c["strand"] == "+" and c["protospacer"] == "GCTCGATGCTGCTGCTGCTG"][0]
        self.assertEqual(cand["epeg_motif"], "tevopreQ1")
        self.assertEqual(len(cand["epeg_linker"]), 8)
        self.assertEqual(len(cand["epeg_motif_sequence"]), 37)
        self.assertEqual(cand["epeg_extension_3p"], cand["rtt_sequence"] + cand["pbs_sequence"] + cand["epeg_linker"] + cand["epeg_motif_sequence"])
        self.assertEqual(cand["epeg_extension_length"], len(cand["epeg_extension_3p"]))
        self.assertLessEqual(cand["epeg_linker_pbs_max_match"], 4)
        self.assertFalse(cand["epeg_synthesis_caution"])  # 13+13+8+37 = 71 <= 75

        mp = analyze_prime_site(seq, position=25, alt="T", editors=("spcas9_ngg",), epeg_motif="mpknot")
        mp_cand = [c for c in mp["candidates"] if c["strand"] == "+" and c["protospacer"] == "GCTCGATGCTGCTGCTGCTG"][0]
        self.assertEqual(len(mp_cand["epeg_motif_sequence"]), 48)
        self.assertTrue(mp_cand["epeg_synthesis_caution"])  # 13+13+8+48 = 82 > 75

    def test_prime_coding_frame_and_silent_pam_mmr_helper_mutations(self):
        # Frame 0: pos 22..24 = CTG(L), pos 25..27 = GGG(G) where pos 26..28 = GGA (NGG PAM -> pos 26..27 are GG!)
        # Wait: make pos 25..27 = GGA (Gly) so pos 26..28 = GAG? Better: pos 25..27 = CGG (Arg) or pos 25..27 = GGC (Gly) with PAM TGG at 26..28!
        # Let's make pos 25..27 = GTG (Val) and pos 26..28 = TGG (NGG PAM): pos 27 is 3rd base of GTG (Val) AND 2nd base of PAM TGG!
        # Mutating pos 27 G->A/C/T keeps Val (GTA/GTC/GTT) while BREAKING the TGG PAM (TGA/TGC/TGT)!
        seq = "AAAAAGCTCGATGCTGCTGCTGCTGTGGCCGGTTAACCGGTTAACC"
        # Check pos 25..27 (0-based 24..27): 'GTG' (len 25..27 -> index 24='G', 25='T', 26='G', 27='G' -> PAM at 26..28 = 'TGG'!)
        # Wait: protospacer pos 6..25 = 'GCTCGATGCTGCTGCTGCTG' (idx 5..25), PAM pos 26..28 = 'TGG' (idx 25..28).
        # At frame=0: codon 25..27 (idx 24..27) = 'GTG' (Val), codon 28..30 (idx 27..30) = 'GCC' (Ala)!
        # Target edit pos 25 ('G' -> 'A', GTG->ATG Val->Met); pos 27 ('G') is wobble of GTG AND 2nd base ('G') of PAM 'TGG' -> silent PAM-disrupting!
        rep = analyze_prime_site(seq, position=25, alt="A", editors=("spcas9_ngg",), frame=0, coding_strand="+")
        self.assertEqual(rep["target_codon_impact"]["ref_codon"], "GTG")
        self.assertEqual(rep["target_codon_impact"]["alt_codon"], "ATG")
        self.assertEqual(rep["target_codon_impact"]["consequence"], "missense")
        fwd = [c for c in rep["candidates"] if c["strand"] == "+" and c["protospacer"] == "GCTCGATGCTGCTGCTGCTG"][0]
        helpers = fwd["silent_helper_mutations"]
        self.assertTrue(any(h["forward_position"] == 27 and h["pam_disrupting"] and h["mmr_evasion_candidate"] for h in helpers))


if __name__ == "__main__":
    unittest.main()
