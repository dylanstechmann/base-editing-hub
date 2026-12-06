import unittest

from baseevidence.delivery import DELIVERY_MODALITIES, DELIVERY_TISSUES, compare_delivery


class DeliveryComparatorChecks(unittest.TestCase):
    def test_liver_abe_vs_prime_single_aav_limit(self):
        rep = compare_delivery(modality="abe", tissue="liver")
        self.assertEqual(rep["schema_id"], "baseevidence-delivery-fit/1")
        self.assertFalse(rep["summary"]["fits_single_aav"])
        self.assertEqual(rep["summary"]["top_route"], "lnp_mrna")
        self.assertEqual(rep["summary"]["top_route_tier"], "established_precedent")
        by_id = {r["vehicle_id"]: r for r in rep["routes"]}
        self.assertEqual(by_id["aav_single"]["packaging_status"], "exceeds_4.7kb_aav_limit")
        self.assertEqual(by_id["aav_single"]["feasibility_tier"], "incompatible")
        self.assertIn("evlp-banskota-2022", by_id["evlp_rnp"]["cited_study_ids"])

        pe = compare_delivery(modality="prime_editing", tissue="ex_vivo_cells")
        self.assertFalse(pe["summary"]["fits_single_aav"])
        self.assertEqual(pe["summary"]["top_route"], "ex_vivo_electroporation_rnp")

    def test_iris_reversibility_conflict_and_adar_fits_single_aav(self):
        conflict = compare_delivery(modality="abe", tissue="iris_stroma", require_reversible=True)
        self.assertTrue(conflict["reversibility_conflict"])
        self.assertIn("adar_rna", conflict["reversibility_note"])
        self.assertEqual(conflict["summary"]["established_or_preclinical_routes"], 0)

        adar = compare_delivery(modality="adar_rna", tissue="iris_stroma", require_reversible=True)
        self.assertFalse(adar["reversibility_conflict"])
        self.assertTrue(adar["summary"]["fits_single_aav"])
        self.assertEqual(adar["summary"]["top_route"], "oligo_depot_small_mol")
        self.assertEqual(adar["summary"]["top_route_tier"], "established_precedent")

    def test_all_modality_tissue_pairs_and_validation(self):
        for mod in DELIVERY_MODALITIES:
            for tis in DELIVERY_TISSUES:
                rep = compare_delivery(modality=mod, tissue=tis)
                self.assertEqual(len(rep["routes"]), 6)

        with self.assertRaises(ValueError):
            compare_delivery(modality="unknown", tissue="liver")
        with self.assertRaises(ValueError):
            compare_delivery(modality="abe", tissue="unknown")


if __name__ == "__main__":
    unittest.main()
