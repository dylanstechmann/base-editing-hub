import io
import json
import unittest
from contextlib import redirect_stdout

from baseevidence.cli import main
from baseevidence.site_analysis import get_locus, reverse_complement
from baseevidence.twinpe import TWINPE_PAYLOAD_PRESETS, analyze_twinpe


class TwinPeChecks(unittest.TestCase):
    def test_bxb1_attb_landing_pad_flap_complementarity_and_junction(self):
        # 121-nt curated GRCh38 locus (COL7A1 or HBB) has opposing SpG/SpCas9 nicks flanking pos 55..65
        hbb = get_locus("hbb-e6v-rs334")
        seq = hbb["starting_sequence"]
        rep = analyze_twinpe(
            seq,
            edit_start=55,
            edit_end=65,
            payload_preset="bxb1_attb_38bp",
            editors=("spcas9_ngg", "spg_ngn"),
            overlap_length=20,
            epeg_motif="tevopreQ1",
        )
        self.assertEqual(rep["schema_id"], "baseevidence-twinpe-analysis/1")
        self.assertEqual(rep["operation"], "recombinase_landing_pad_bxb1_attb_38bp")
        self.assertEqual(rep["inserted_length"], 38)
        self.assertEqual(rep["deleted_length"], 11)
        self.assertEqual(rep["net_length_change"], 27)
        self.assertGreaterEqual(rep["summary"]["total_pairs_found"], 1)

        # Verify exact Watson-Crick complementarity of synthesized 3' flaps and predicted sequence reconstruction!
        cand = rep["candidates"][0]
        ov = cand["overlap_sequence"]
        self.assertEqual(len(ov), 20)
        flap_a_fwd = reverse_complement(cand["peg_a"]["rtt_sequence"])
        flap_b_fwd = cand["peg_b"]["rtt_sequence"]
        self.assertTrue(flap_a_fwd.endswith(ov))
        self.assertTrue(flap_b_fwd.startswith(ov))
        # Reassembling upstream + flap_a + (flap_b minus overlap) + downstream equals predicted_edited_sequence!
        nick_a = cand["peg_a"]["nick_forward_position"]
        nick_b_0based = cand["peg_b"]["nick_forward_position"] - 1
        reassembled = seq[:nick_a] + flap_a_fwd + flap_b_fwd[len(ov) :] + seq[nick_b_0based:]
        self.assertEqual(reassembled, rep["predicted_edited_sequence"])
        self.assertIn(TWINPE_PAYLOAD_PRESETS["bxb1_attb_38bp"]["sequence"], reassembled)
        self.assertEqual(cand["peg_a"]["epeg_motif"], "tevopreQ1")
        self.assertEqual(cand["peg_b"]["epeg_motif"], "tevopreQ1")
        self.assertEqual(len(cand["peg_a"]["epeg_linker"]), 8)
        self.assertEqual(len(cand["peg_b"]["epeg_linker"]), 8)
        self.assertEqual(cand["overlap_tm_c"], 65.25)
        self.assertEqual(cand["overlap_thermo_inputs"]["polymer"], "dna_dna")
        self.assertEqual(cand["peg_a"]["pbs_tm_c"], 50.03)
        self.assertEqual(cand["peg_a"]["pbs_delta_g37_kcal"], -13.761)
        self.assertEqual(cand["peg_a"]["pbs_na_eq_mm"], 197)
        self.assertEqual(cand["peg_a"]["pbs_thermo_inputs"]["oligo_each_nm"], 250.0)
        self.assertFalse(any("Flap overlap DNA:DNA Tm" in warning for warning in cand["warnings"]))

    def test_overlap_tm_warning_outside_band(self):
        hbb = get_locus("hbb-e6v-rs334")
        report = analyze_twinpe(
            hbb["starting_sequence"],
            edit_start=55,
            edit_end=65,
            payload="",
            overlap_length=12,
            epeg_motif=None,
        )
        cand = report["candidates"][0]
        self.assertLess(cand["overlap_tm_c"], 50.0)
        self.assertTrue(any("Flap overlap DNA:DNA Tm" in warning for warning in cand["warnings"]))

    def test_clean_deletion_and_cli_smoke(self):
        pcsk9 = get_locus("pcsk9-exon1-splice")
        rep = analyze_twinpe(
            pcsk9["starting_sequence"],
            edit_start=50,
            edit_end=70,
            payload="",
            editors=("spcas9_ngg", "spg_ngn"),
            epeg_motif=None,
        )
        self.assertEqual(rep["operation"], "deletion")
        self.assertEqual(rep["net_length_change"], -21)
        self.assertGreaterEqual(rep["summary"]["total_pairs_found"], 1)
        cand = rep["candidates"][0]
        self.assertNotIn("epeg_motif", cand["peg_a"])

        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main([
                "analyze-twinpe",
                "--locus", "hbb-e6v-rs334",
                "--edit-start", "55",
                "--edit-end", "65",
                "--payload-preset", "bxb1_attp_48bp",
            ])
        self.assertEqual(code, 0)
        parsed = json.loads(buf.getvalue())
        self.assertEqual(parsed["inserted_length"], 48)

    def test_validation(self):
        with self.assertRaises(ValueError):
            analyze_twinpe("ACGT" * 20, edit_start=50, edit_end=40)
        with self.assertRaises(ValueError):
            analyze_twinpe("ACGT" * 20, edit_start=20, edit_end=30, payload_preset="bogus_pad")


if __name__ == "__main__":
    unittest.main()
