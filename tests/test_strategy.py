import unittest

from baseevidence.strategy import recommend_strategy


class StrategyTriageChecks(unittest.TestCase):
    def test_liver_pcsk9_recommends_abe_lnp(self):
        rep = recommend_strategy(locus_id="pcsk9-exon1-splice", tissue="liver")
        self.assertEqual(rep["schema_id"], "baseevidence-strategy-triage/1")
        self.assertEqual(rep["recommended_modality"], "abe")
        self.assertEqual(rep["top_delivery_vehicle"], "lnp_mrna")
        self.assertEqual(rep["top_delivery_tier"], "established_precedent")

    def test_reversible_iris_outranks_permanent_dna_editors(self):
        rep = recommend_strategy(locus_id="herc2-rs12913832", tissue="iris_stroma", require_reversible=True)
        self.assertIn(rep["recommended_modality"], ("small_molecule_oligo", "adar_rna"))
        abe_opt = [o for o in rep["ranked_options"] if o["modality"] == "abe"][0]
        self.assertTrue(abe_opt["reversibility_conflict"])

    def test_cftr_3bp_insertion_recommends_prime_and_fgfr3_surfaces_cgbe(self):
        cftr = recommend_strategy(locus_id="cftr-f508del-prime", tissue="ex_vivo_cells")
        self.assertEqual(cftr["recommended_modality"], "prime_editing")
        self.assertEqual(cftr["top_delivery_vehicle"], "ex_vivo_electroporation_rnp")

        fgfr3 = recommend_strategy(locus_id="fgfr3-g380r-cgbe", tissue="ex_vivo_cells")
        mods = [o["modality"] for o in fgfr3["ranked_options"]]
        self.assertIn("cgbe_aybe", mods)
        self.assertIn("prime_editing", mods)

    def test_rice_crop_locus_recommends_plant_protoplast_cbe(self):
        rice = recommend_strategy(locus_id="osals-p171-cbe")
        self.assertEqual(rice["inputs"]["tissue"], "plant_protoplast")
        self.assertEqual(rice["top_delivery_tier"], "established_precedent")
        self.assertIn("cbe", [o["modality"] for o in rice["ranked_options"]])

    def test_aybe_tiers_rank_below_prime_and_report_byproduct(self):
        seq = "TTTGCTGCTAGCTGCTGCTGCTGTGGCCC"
        ac = recommend_strategy(sequence=seq, position=10, alt="C", tissue="ex_vivo_cells")
        aybe = [o for o in ac["ranked_options"] if o["modality"] == "cgbe_aybe"][0]
        prime = [o for o in ac["ranked_options"] if o["modality"] == "prime_editing"][0]
        self.assertEqual(aybe["sequence_fit_tier"], "moderate")
        self.assertIn("A>G byproduct", aybe["sequence_summary"])
        self.assertIn("Prime Editing", aybe["sequence_summary"])
        self.assertIn(prime["sequence_fit_tier"], ("strong", "moderate", "weak", "not_applicable"))

        at = recommend_strategy(sequence=seq, position=10, alt="T", tissue="ex_vivo_cells")
        at_aybe = [o for o in at["ranked_options"] if o["modality"] == "cgbe_aybe"][0]
        self.assertEqual(at_aybe["sequence_fit_tier"], "weak")

    def test_aybe_zero_candidates_is_not_applicable(self):
        rep = recommend_strategy(sequence="AAAAAAAAAAAAAAAAAAAA", position=10, alt="C", tissue="ex_vivo_cells")
        aybe = [o for o in rep["ranked_options"] if o["modality"] == "cgbe_aybe"][0]
        self.assertEqual(aybe["sequence_fit_tier"], "not_applicable")

    def test_hbb_a_to_t_keeps_prime_rank_one(self):
        rep = recommend_strategy(locus_id="hbb-e6v-rs334")
        self.assertEqual(rep["recommended_modality"], "prime_editing")
        self.assertEqual(rep["ranked_options"][0]["modality"], "prime_editing")

    def test_validation_errors(self):
        with self.assertRaises(ValueError):
            recommend_strategy(tissue="liver")
        with self.assertRaises(ValueError):
            recommend_strategy(locus_id="pcsk9-exon1-splice", tissue="invalid_tissue")


if __name__ == "__main__":
    unittest.main()
