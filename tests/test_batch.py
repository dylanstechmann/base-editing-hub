import csv
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from baseevidence.batch import BATCH_CSV_COLUMNS, format_batch_csv, load_batch_targets, parse_batch_csv_text, run_batch_triage
from baseevidence.cli import main

REPO_ROOT = Path(__file__).resolve().parents[1]


class BatchTriageChecks(unittest.TestCase):
    def test_demo_json_batch_and_csv_export(self):
        demo_path = REPO_ROOT / "examples" / "batch_targets_demo.json"
        targets = load_batch_targets(demo_path)
        self.assertEqual(len(targets), 6)

        report = run_batch_triage(targets)
        self.assertEqual(report["schema_id"], "baseevidence-batch-triage/1")
        self.assertEqual(report["summary"]["total_targets"], 6)
        self.assertEqual(report["summary"]["reversible_required_count"], 2)

        by_id = {r["id"]: r for r in report["results"]}
        self.assertEqual(by_id["pcsk9-liver-abe"]["recommended_modality"], "abe")
        self.assertEqual(by_id["herc2-iris-reversible"]["recommended_modality"], "small_molecule_oligo")
        self.assertEqual(by_id["fgfr3-achondroplasia-cgbe"]["chemistry"], "CGBE")
        self.assertEqual(by_id["cftr-f508del-insertion"]["recommended_modality"], "prime_editing")
        self.assertEqual(by_id["idua-w402x-rna-adar"]["recommended_modality"], "adar_rna")
        self.assertEqual(by_id["idua-w402x-rna-adar"]["adar_triplet"], "UAG")
        self.assertEqual(by_id["rice-osals-herbicide-cbe"]["chemistry"], "CBE")
        self.assertGreaterEqual(by_id["rice-osals-herbicide-cbe"]["base_editor_candidates"], 1)
        self.assertEqual(by_id["rice-osals-herbicide-cbe"]["recommended_modality"], "prime_editing")
        self.assertEqual(by_id["rice-osals-herbicide-cbe"]["top_delivery_vehicle"], "ex_vivo_electroporation_rnp")

        csv_text = format_batch_csv(report)
        parsed_rows = list(csv.DictReader(io.StringIO(csv_text)))
        self.assertEqual(len(parsed_rows), 6)
        self.assertEqual(tuple(parsed_rows[0].keys()), BATCH_CSV_COLUMNS)

    def test_csv_input_with_custom_sequence_and_cli_outputs(self):
        csv_input = (
            "id,locus,sequence,position,alt,frame,coding_strand,tissue,require_reversible\n"
            "liver_pcsk9,pcsk9-exon1-splice,,,,,,liver,false\n"
            "custom_abe,,GCTAGCTAGCTAGCACGTAGCTAGCTAGGTGGCTAG,15,G,0,+,ex_vivo_cells,false\n"
        )
        rows = parse_batch_csv_text(csv_input)
        self.assertEqual(len(rows), 2)
        report = run_batch_triage(rows)
        self.assertEqual(report["results"][1]["chemistry"], "ABE")
        self.assertGreaterEqual(report["results"][1]["base_editor_candidates"], 1)

        with tempfile.TemporaryDirectory() as tmp:
            in_csv = Path(tmp) / "targets.csv"
            in_csv.write_text(csv_input, encoding="utf-8")
            out_json = Path(tmp) / "batch.json"
            out_csv = Path(tmp) / "batch.csv"
            buf = io.StringIO()
            with redirect_stdout(buf):
                code = main(["batch-analyze", "--input", str(in_csv), "--json", "--out", str(out_json), "--csv-out", str(out_csv)])
            self.assertEqual(code, 0)
            parsed = json.loads(buf.getvalue())
            self.assertEqual(parsed["summary"]["total_targets"], 2)
            self.assertTrue(out_json.is_file())
            self.assertTrue(out_csv.is_file())
            # Append-only guard rejects overwrite
            with self.assertRaises(SystemExit):
                main(["batch-analyze", "--input", str(in_csv), "--out", str(out_json)])

    def test_validation_rejects_malformed_rows(self):
        with self.assertRaises(ValueError):
            run_batch_triage([])
        with self.assertRaises(ValueError):
            run_batch_triage([{"id": "bad_only_id"}])
        with self.assertRaises(ValueError):
            parse_batch_csv_text("   \n# comment only\n")


if __name__ == "__main__":
    unittest.main()
