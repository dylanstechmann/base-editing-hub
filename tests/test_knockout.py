import unittest

from baseevidence.knockout import scan_knockout_targets
from baseevidence.site_analysis import get_locus, reverse_complement


class KnockoutScannerChecks(unittest.TestCase):
    def test_forward_strand_istop_codons_and_nmd_flag(self):
        # Construct coding sequence (frame=0, + strand) with CAG (pos 4), CAA (pos 10), CGA (pos 16), TGG (pos 22)
        # followed by NGG PAMs in range and a late CAG near the 3' tail (>90% CDS)
        seq = (
            "ATGGTT"  # 1..6 upstream buffer
            + "CAG"  # 7..9 Q -> TAG
            + "TTC"  # 10..12 F
            + "CAA"  # 13..15 Q -> TAA
            + "GTT"  # 16..18 V
            + "CGA"  # 19..21 R -> TGA
            + "GGA"  # 22..24 G (GG PAM for pos 7!)
            + "TGG"  # 25..27 W -> TAG/TGA (- strand CBE)
            + "GTTGGTTGGTTTGGTTTGGTTTGG"  # PAM-rich padding
            + "TTTGGTTTGGTTTGGTTTGGTTT"
            + "TTTGGTTTGGTTTGGTTTGGTTT"
            + "TTTGGTTTGGTTTGGTTTGGTTT"
            + "TTTGGTTTGGTTTGGTTTGGTTT"
            + "TTTGGTTTGGTTTGGTTTGGTTT"
            + "TTTGGTTTGGTTTGGTTTGGTTT"
            + "CAG"  # near 3' end (>90% CDS -> nmd_escape_caution=True)
            + "GTTGGTTGGTTGGTTGGTTGG"  # 21-nt tail with PAMs
        )
        rep = scan_knockout_targets(seq, frame=0, coding_strand="+", include_splice_motifs=False)
        self.assertEqual(rep["schema_id"], "baseevidence-knockout-scan/1")
        self.assertGreaterEqual(rep["summary"]["istop_sites"], 4)
        self.assertEqual(rep["summary"]["splice_donor_sites"], 0)
        codons_found = {t["codon_change"] for t in rep["targets"]}
        self.assertIn("CAG(Q)->TAG(*)", codons_found)
        self.assertIn("CAA(Q)->TAA(*)", codons_found)
        self.assertIn("CGA(R)->TGA(*)", codons_found)
        self.assertTrue(any(c.startswith("TGG(W)->") for c in codons_found))
        # Late CAG near 3' end must be flagged with nmd_escape_caution=True
        late_targets = [t for t in rep["targets"] if t["nmd_escape_caution"]]
        self.assertTrue(late_targets)
        self.assertTrue(all(t["cds_fraction"] > 0.90 for t in late_targets))

    def test_minus_strand_istop_and_explicit_splice_donor(self):
        # Reverse-complement a coding sequence containing CAG and TGG
        coding_minus = "ATGGTTCAGGTTGGTTGGTTGGTTGGTTGGTTGGTTGG"
        fwd_seq = reverse_complement(coding_minus)
        rep = scan_knockout_targets(fwd_seq, frame=0, coding_strand="-", include_splice_motifs=False)
        self.assertGreaterEqual(rep["summary"]["istop_sites"], 1)
        self.assertTrue(any(t["codon_change"] == "CAG(Q)->TAG(*)" for t in rep["targets"]))

        # Curated PCSK9 exon-1 splice donor (GT at pos 60..61 on + strand)
        pcsk9 = get_locus("pcsk9-exon1-splice")
        sp_rep = scan_knockout_targets(
            pcsk9["starting_sequence"],
            frame=None,
            coding_strand="+",
            splice_donor_positions=[pcsk9["position"] - 1],
        )
        self.assertEqual(sp_rep["summary"]["istop_sites"], 0)
        self.assertGreaterEqual(sp_rep["summary"]["splice_donor_sites"], 1)
        self.assertTrue(all(t["splice_motif_status"] == "annotated_junction" for t in sp_rep["targets"]))

    def test_validation(self):
        with self.assertRaises(ValueError):
            scan_knockout_targets("ACGT" * 4)
        with self.assertRaises(ValueError):
            scan_knockout_targets("ACGT" * 10, frame=3)
        with self.assertRaises(ValueError):
            scan_knockout_targets("ACGT" * 10, coding_strand="*")


if __name__ == "__main__":
    unittest.main()
