import hashlib
import io
import json
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from baseevidence.cli import main
from baseevidence.site_analysis import analyze_site, get_locus, load_loci, reverse_complement
from baseevidence.twinpe import TWINPE_PAYLOAD_PRESETS, analyze_twinpe
from baseevidence.web_bundle import STUDY_REVIEW_PATHS, check_web_bundle

REPO_ROOT = Path(__file__).resolve().parents[1]


class LociAndBundleChecks(unittest.TestCase):
    def test_loci_provenance_sha256_and_reference_bases(self):
        loci_doc = json.loads((REPO_ROOT / "data/loci.json").read_text(encoding="utf-8"))
        prov_doc = json.loads((REPO_ROOT / "data/loci_provenance.json").read_text(encoding="utf-8"))
        self.assertEqual(loci_doc["schema_id"], "baseevidence-loci-catalog/1")
        self.assertEqual(prov_doc["schema_id"], "baseevidence-loci-provenance/1")
        self.assertEqual(len(loci_doc["loci"]), 26)

        prov_by_id = {e["id"]: e for e in prov_doc["entries"]}
        self.assertEqual(set(prov_by_id), {loc["id"] for loc in loci_doc["loci"]})

        for loc in loci_doc["loci"]:
            seq = loc["grch38_reference_sequence"]
            pos = loc["position"]
            self.assertEqual(seq[pos - 1], loc["grch38_reference_base"])
            self.assertEqual(loc["starting_sequence"][pos - 1], loc["starting_base"])
            sha = hashlib.sha256(seq.encode("utf-8")).hexdigest()
            self.assertEqual(sha, loc["grch38_sequence_sha256"])
            self.assertEqual(sha, prov_by_id[loc["id"]]["grch38_sequence_sha256"])

    def test_col7a1_silent_bystander_motif_and_cli_locus_commands(self):
        col = get_locus("col7a1-c5047c-t")
        # Coding c.5047..5052 (- strand) on GRCh38 is CGAAAT (Arg1683-Asn1684); c.5052 is pos 56 (+ strand 'A')
        pos = col["position"]
        self.assertEqual(reverse_complement(col["grch38_reference_sequence"][pos - 6 : pos]), "CGAAAT")
        self.assertEqual(col["starting_sequence"][pos - 6], "A")  # silent bystander site c.5052

        # End-to-end CLI smoke tests across all new subcommands
        for argv, expected_key in [
            (["list-loci", "--json"], "loci"),
            (["compare-panel", "--json"], "rows"),
            (["compare-delivery", "--modality", "abe", "--tissue", "liver", "--json"], "routes"),
            (["recommend-strategy", "--locus", "fgfr3-g380r-cgbe", "--json"], "ranked_options"),
            (["batch-analyze", "--input", str(REPO_ROOT / "examples" / "batch_targets_demo.json"), "--json"], "results"),
            (["scan-knockout", "--locus", "angptl3-q135-istop", "--json"], "targets"),
            (["analyze-twinpe", "--locus", "pah-r408w-prime", "--edit-start", "55", "--edit-end", "65", "--payload-preset", "bxb1_attb_38bp"], "candidates"),
            (["analyze-site", "--locus", "col7a1-c5047c-t"], "candidates"),
            (["analyze-site", "--locus", "osals-p171-cbe"], "candidates"),
            (["analyze-prime", "--locus", "cftr-f508del-prime", "--epeg-motif", "tevopreQ1"], "candidates"),
            (["analyze-promoter", "--locus", "oca2-promoter-tss", "--mode", "crispri"], "candidates"),
            (["analyze-rna-adar", "--locus", "idua-w402x-adar", "--shield-bystanders"], "arrna_sequence"),
            (["scan-offtargets", "--protospacer", "GCTCGATGCTGCTGCTGCTG", "--reference", "TTTGCTCGATGCTGCTGCTGCTGTGGCCC"], "hits"),
            (["simulate-mosaicism", "--delivery", "0.5", "--edit-prob", "0.6", "--purity", "0.85"], "grid_100_counts"),
            (["simulate-multiplex", "--loci", "3", "--efficiency", "0.8", "--purity", "0.9"], "yield_metrics"),
        ]:
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = main(argv)
            self.assertEqual(code, 0)
            parsed = json.loads(buf.getvalue())
            self.assertIn(expected_key, parsed)

        # Minus-strand codon impact verification via CLI (--locus auto-loads coding_strand='-')
        buf = io.StringIO()
        with redirect_stdout(buf):
            main(["analyze-site", "--locus", "col7a1-c5047c-t"])
        col_rep = json.loads(buf.getvalue())
        self.assertEqual(col_rep["coding_strand"], "-")
        self.assertEqual(col_rep["target_codon_impact"]["ref_codon"], "TGA")
        self.assertEqual(col_rep["target_codon_impact"]["alt_codon"], "CGA")
        self.assertEqual(col_rep["target_codon_impact"]["consequence"], "stop_loss")
        bystander_impacts = [
            b["codon_impact"]
            for c in col_rep["candidates"]
            for b in c["bystanders"]
            if b["forward_position"] == 56
        ]
        self.assertTrue(bystander_impacts)
        self.assertEqual(bystander_impacts[0]["ref_codon"], "AAT")
        self.assertEqual(bystander_impacts[0]["alt_codon"], "AAC")
        self.assertEqual(bystander_impacts[0]["consequence"], "synonymous")

        buf = io.StringIO()
        with redirect_stdout(buf):
            main(["analyze-site", "--locus", "oca2-rs1800407"])
        oca2_rep = json.loads(buf.getvalue())
        self.assertEqual(oca2_rep["chemistry"], "CBE")
        self.assertEqual(oca2_rep["coding_strand"], "-")
        self.assertEqual(oca2_rep["target_codon_impact"]["ref_codon"], "CGG")
        self.assertEqual(oca2_rep["target_codon_impact"]["alt_codon"], "CAG")
        self.assertEqual(oca2_rep["target_codon_impact"]["consequence"], "missense")

        # Track filter on list-loci and compare-panel
        buf = io.StringIO()
        with redirect_stdout(buf):
            main(["list-loci", "--track", "anagen", "--json"])
        anagen_loci = json.loads(buf.getvalue())["loci"]
        self.assertGreaterEqual(len(anagen_loci), 3)
        self.assertTrue(all("anagen" in item["sibling_repos"] for item in anagen_loci))

        buf = io.StringIO()
        with redirect_stdout(buf):
            main(["compare-panel", "--track", "bioprinting-workbench", "--json"])
        bio_panel = json.loads(buf.getvalue())
        self.assertEqual(bio_panel["locus_count"], 6)
        self.assertEqual(
            {r["id"] for r in bio_panel["rows"]},
            {
                "b2m-exon1-splice",
                "ciita-exon3-splice",
                "trac-exon1-splice",
                "col7a1-c5047c-t",
                "aavs1-ppp1r12c-intron1",
                "ccr5-exon3-twinpe",
            },
        )

        # CGBE CCN motif on FGFR3 and IRGSP-1.0 rice crop loci
        buf = io.StringIO()
        with redirect_stdout(buf):
            main(["analyze-site", "--locus", "fgfr3-g380r-cgbe"])
        fgfr3_rep = json.loads(buf.getvalue())
        self.assertEqual(fgfr3_rep["chemistry"], "CGBE")
        self.assertEqual(fgfr3_rep["cgbe_motif"]["motif_class"], "CCN")
        self.assertGreaterEqual(fgfr3_rep["summary"]["total_candidates"], 1)

        buf = io.StringIO()
        with redirect_stdout(buf):
            main(["compare-panel", "--track", "rural-florida-agriculture", "--json"])
        crop_panel = json.loads(buf.getvalue())
        self.assertEqual(crop_panel["locus_count"], 2)
        self.assertEqual({r["assembly"] for r in crop_panel["rows"]}, {"IRGSP-1.0"})
        self.assertEqual({r["species"] for r in crop_panel["rows"]}, {"Oryza sativa"})

    def test_twinpe_loci_target_bases_and_predicted_edit_sequences(self):
        attb = TWINPE_PAYLOAD_PRESETS["bxb1_attb_38bp"]["sequence"]
        self.assertEqual(len(attb), 38)

        aav = get_locus("aavs1-ppp1r12c-intron1")
        self.assertEqual(len(aav["target_alt"]), 1)
        self.assertEqual(aav["starting_sequence"], aav["grch38_reference_sequence"])
        aav_rep = analyze_twinpe(
            aav["starting_sequence"],
            edit_start=aav["twinpe_edit_start"],
            edit_end=aav["twinpe_edit_end"],
            payload_preset=aav["twinpe_payload_preset"],
            overlap_length=20,
        )
        self.assertEqual(aav_rep["operation"], "recombinase_landing_pad_bxb1_attb_38bp")
        self.assertGreaterEqual(aav_rep["summary"]["total_pairs_found"], 1)
        aav_start, aav_end = aav_rep["edit_span_1based"]
        aav_expected = aav["grch38_reference_sequence"][: aav_start - 1] + attb + aav["grch38_reference_sequence"][aav_end:]
        self.assertEqual(aav_rep["predicted_edited_sequence"], aav_expected)

        ccr = get_locus("ccr5-exon3-twinpe")
        self.assertEqual(len(ccr["target_alt"]), 1)
        self.assertEqual(ccr["starting_sequence"], ccr["grch38_reference_sequence"])
        ccr_rep = analyze_twinpe(
            ccr["starting_sequence"],
            edit_start=ccr["twinpe_edit_start"],
            edit_end=ccr["twinpe_edit_end"],
            payload="",
            overlap_length=20,
        )
        self.assertEqual(ccr_rep["operation"], "deletion")
        self.assertGreaterEqual(ccr_rep["summary"]["total_pairs_found"], 1)
        ccr_start, ccr_end = ccr_rep["edit_span_1based"]
        self.assertEqual(ccr_end - ccr_start + 1, 32)
        ccr_expected = ccr["grch38_reference_sequence"][: ccr_start - 1] + ccr["grch38_reference_sequence"][ccr_end:]
        self.assertEqual(ccr_rep["predicted_edited_sequence"], ccr_expected)
        self.assertEqual(len(ccr["grch38_reference_sequence"]) - 32, len(ccr_expected))

    def test_web_bundle_byte_parity_check(self):
        res = check_web_bundle(repo_root=REPO_ROOT)
        self.assertEqual(res["status"], "ok")
        self.assertEqual(len(load_loci()), 26)
        # Ensure analyze_site works on every base-editing locus cleanly
        for loc in load_loci():
            if loc["default_mode"] == "base_editing":
                rep = analyze_site(
                    loc["starting_sequence"],
                    position=loc["position"],
                    alt=loc["target_alt"],
                    frame=loc["frame"],
                    coding_strand=loc.get("coding_strand", "+"),
                )
                self.assertGreaterEqual(rep["summary"]["total_candidates"], 1)

    def test_modalities_supplement_audit_and_cli(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main(["audit-modalities", "--json"])
        self.assertEqual(code, 0)
        parsed = json.loads(buf.getvalue())
        self.assertEqual(parsed["schema_id"], "baseevidence-modalities-audit/1")
        self.assertEqual(parsed["status"], "verified")
        self.assertEqual(parsed["study_count"], 13)
        ids = [study["id"] for study in parsed["studies"]]
        for new_id in ("eepassige-pandey-2024", "abe8e-richter-2020", "aybe-tong-2023"):
            self.assertEqual(ids.count(new_id), 1, new_id)
        self.assertIn("crispri_epigenetic", parsed["counts_by_modality"])
        self.assertIn("adar_rna", parsed["counts_by_modality"])
        self.assertIn("evlp_delivery", parsed["counts_by_modality"])
        self.assertIn("cgbe_aybe", parsed["counts_by_modality"])
        self.assertIn("multiplex_base_editing", parsed["counts_by_modality"])

        meta_prov = json.loads((REPO_ROOT / "data/modalities_epmc_provenance.json").read_text(encoding="utf-8"))
        expected_pmcids = {
            "PMC8809250", "PMC8930418", "PMC8584034", "PMC8361092",
            "PMC9117393", "PMC6864045", "PMC11754103", "PMC7357821",
        }
        actual_meta_pmcids = {e["pmcid"] for e in meta_prov["entries"] if e["pmcid"]}
        self.assertTrue(expected_pmcids.issubset(actual_meta_pmcids))
        self.assertEqual(len(actual_meta_pmcids), 10)

        ft_prov = json.loads((REPO_ROOT / "data/modalities_fulltext_provenance.json").read_text(encoding="utf-8"))
        self.assertEqual(ft_prov["schema_id"], "baseevidence-modalities-fulltext-provenance/1")
        self.assertEqual({e["pmcid"] for e in ft_prov["entries"]}, expected_pmcids)
        for entry in ft_prov["entries"]:
            self.assertEqual(len(entry["response_sha256"]), 64)
            self.assertTrue((REPO_ROOT / entry["review_path"]).is_file(), entry["review_path"])

        by_id = {e["id"]: e for e in meta_prov["entries"]}
        self.assertIsNone(by_id["aybe-tong-2023"]["pmcid"])
        self.assertNotIn("aybe-tong-2023", STUDY_REVIEW_PATHS)
        for new_id in ("eepassige-pandey-2024", "abe8e-richter-2020"):
            self.assertTrue((REPO_ROOT / STUDY_REVIEW_PATHS[new_id]).is_file(), new_id)

        review_files = [p for p in (REPO_ROOT / "case-studies").glob("*.md") if p.name != "README.md"]
        self.assertEqual(len(review_files), 16)
        self.assertEqual(len(STUDY_REVIEW_PATHS), 18)
        self.assertEqual(len(set(STUDY_REVIEW_PATHS.values())), 16)
        for path in STUDY_REVIEW_PATHS.values():
            self.assertTrue((REPO_ROOT / path).is_file(), path)

        bundle = json.loads((REPO_ROOT / "docs/data/hub-bundle.json").read_text(encoding="utf-8"))
        self.assertEqual(bundle["counts"]["modality_supplement_studies"], 13)
        self.assertEqual(bundle["counts"]["studies"], 23)
        self.assertEqual(bundle["counts"]["studies"] + bundle["counts"]["modality_supplement_studies"], 36)
        self.assertEqual(len(bundle["modality_supplement_studies"]), 13)


if __name__ == "__main__":
    unittest.main()
