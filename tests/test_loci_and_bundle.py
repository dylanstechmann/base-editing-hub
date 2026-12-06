import hashlib
import io
import json
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from baseevidence.cli import main
from baseevidence.site_analysis import analyze_site, get_locus, load_loci, reverse_complement
from baseevidence.web_bundle import check_web_bundle

REPO_ROOT = Path(__file__).resolve().parents[1]


class LociAndBundleChecks(unittest.TestCase):
    def test_loci_provenance_sha256_and_reference_bases(self):
        loci_doc = json.loads((REPO_ROOT / "data/loci.json").read_text(encoding="utf-8"))
        prov_doc = json.loads((REPO_ROOT / "data/loci_provenance.json").read_text(encoding="utf-8"))
        self.assertEqual(loci_doc["schema_id"], "baseevidence-loci-catalog/1")
        self.assertEqual(prov_doc["schema_id"], "baseevidence-loci-provenance/1")
        self.assertEqual(len(loci_doc["loci"]), 10)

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
            (["analyze-site", "--locus", "col7a1-c5047c-t"], "candidates"),
            (["analyze-prime", "--locus", "hbb-e6v-rs334"], "candidates"),
            (["analyze-promoter", "--locus", "ar-promoter-tss", "--mode", "crispri"], "candidates"),
            (["analyze-rna-adar", "--sequence", "GCCCGGCCGGCCGGCTAGCCGGCCGGCCGGCC", "--position", "17"], "arrna_sequence"),
            (["scan-offtargets", "--protospacer", "GCTCGATGCTGCTGCTGCTG", "--reference", "TTTGCTCGATGCTGCTGCTGCTGTGGCCC"], "hits"),
            (["simulate-mosaicism", "--delivery", "0.5", "--edit-prob", "0.6", "--purity", "0.85"], "grid_100_counts"),
        ]:
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = main(argv)
            self.assertEqual(code, 0)
            parsed = json.loads(buf.getvalue())
            self.assertIn(expected_key, parsed)

        # Track filter on list-loci
        buf = io.StringIO()
        with redirect_stdout(buf):
            main(["list-loci", "--track", "anagen", "--json"])
        anagen_loci = json.loads(buf.getvalue())["loci"]
        self.assertGreaterEqual(len(anagen_loci), 2)
        self.assertTrue(all("anagen" in item["sibling_repos"] for item in anagen_loci))

    def test_web_bundle_byte_parity_check(self):
        res = check_web_bundle(repo_root=REPO_ROOT)
        self.assertEqual(res["status"], "ok")
        self.assertEqual(len(load_loci()), 10)
        # Ensure analyze_site works on every base-editing locus cleanly
        for loc in load_loci():
            if loc["default_mode"] == "base_editing":
                rep = analyze_site(loc["starting_sequence"], position=loc["position"], alt=loc["target_alt"], frame=loc["frame"])
                self.assertGreaterEqual(rep["summary"]["total_candidates"], 1)

    def test_modalities_supplement_audit_and_cli(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main(["audit-modalities", "--json"])
        self.assertEqual(code, 0)
        parsed = json.loads(buf.getvalue())
        self.assertEqual(parsed["schema_id"], "baseevidence-modalities-audit/1")
        self.assertEqual(parsed["status"], "verified")
        self.assertEqual(parsed["study_count"], 6)
        self.assertIn("crispri_epigenetic", parsed["counts_by_modality"])
        self.assertIn("adar_rna", parsed["counts_by_modality"])
        self.assertIn("evlp_delivery", parsed["counts_by_modality"])


if __name__ == "__main__":
    unittest.main()
