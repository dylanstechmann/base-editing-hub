import hashlib
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from baseevidence.cli import main
from baseevidence.receipts import validate_receipt, verification_summary, verify_receipts

ROOT = Path(__file__).resolve().parents[1]


class ReceiptChecks(unittest.TestCase):
    """Structural provenance-receipt validation, not re-retrieval.

    Response bytes retained by fetch-receipt are committed under data/raw/ and
    re-checked locally by hash; earlier receipts record only a records hash.
    No test re-fetches anything, so a hash proves which response was
    retrieved, never that an interpretation of it is correct. Receipt records
    use Europe PMC identifiers while study cards cite publisher or PMC pages,
    so record-to-card binding is not mechanically asserted here.
    """

    def receipts(self):
        paths = sorted((ROOT / "data").glob("*receipt*.json"))
        self.assertTrue(paths, "data/ must keep at least one provenance receipt")
        return {path.name: json.loads(path.read_bytes().decode("utf-8-sig")) for path in paths}

    def test_every_committed_receipt_passes_structural_validation(self):
        for path in sorted((ROOT / "data").glob("*receipt*.json")):
            receipt = json.loads(path.read_bytes().decode("utf-8-sig"))
            validate_receipt(receipt, path.name, base_dir=path.parent)

    def test_malformed_receipts_fail_structural_validation(self):
        receipt = next(iter(self.receipts().values()))
        for patch in ({"scope": ""}, {"records_sha256": "nothex"}, {"retrieved_utc": "yesterday"},
                      {"queries": []}, {"records": [{"id": "", "title": ""}]}):
            with self.assertRaises(ValueError):
                validate_receipt({**receipt, **patch}, "broken.json")

    def test_verify_receipts_reports_failures_without_raising(self):
        receipt = next(iter(self.receipts().values()))
        with tempfile.TemporaryDirectory() as directory:
            good = Path(directory) / "good.json"
            good.write_text(json.dumps(receipt), encoding="utf-8")
            # A retained-bytes receipt needs its referenced raw response beside it
            # for the local hash re-check; copy the committed bytes into the fixture.
            response_path = receipt.get("response_path")
            if response_path is not None:
                retained = Path(directory) / response_path
                retained.parent.mkdir(parents=True, exist_ok=True)
                retained.write_bytes((ROOT / "data" / response_path).read_bytes())
            bad = Path(directory) / "bad.json"
            bad.write_text(json.dumps({**receipt, "scope": " "}), encoding="utf-8")
            report = verify_receipts([good, bad])
            self.assertEqual(report["receipts"]["good.json"], "verified")
            self.assertEqual(report["failures"], ["bad.json"])
            self.assertIn("scope", report["receipts"]["bad.json"])
            self.assertEqual(report["status"], "receipt_integrity_reported_not_retrieved")

    def test_strict_json_failures_are_named_and_valid_receipt_still_processed(self):
        receipt = next(iter(self.receipts().values()))
        with tempfile.TemporaryDirectory() as directory:
            good = Path(directory) / "good.json"
            good.write_bytes(json.dumps(receipt).encode("utf-8"))
            response_path = receipt.get("response_path")
            if response_path is not None:
                retained = Path(directory) / response_path
                retained.parent.mkdir(parents=True, exist_ok=True)
                retained.write_bytes((ROOT / "data" / response_path).read_bytes())
            malformed = Path(directory) / "malformed.json"
            malformed.write_bytes(b'{"scope":')
            encoded = json.dumps(receipt).encode("utf-8")
            duplicate = Path(directory) / "duplicate.json"
            duplicate.write_bytes(encoded[:-1] + b',"scope":' + json.dumps(receipt["scope"]).encode("utf-8") + b"}")
            report = verify_receipts([good, malformed, duplicate])
            self.assertEqual(report["receipts"]["good.json"], "verified")
            self.assertEqual(report["failures"], ["duplicate.json", "malformed.json"])
            self.assertIn("Duplicate JSON key: scope", report["receipts"]["duplicate.json"])
            buffer = io.StringIO()
            with redirect_stdout(buffer):
                exit_code = main(["verify-receipts", str(good), str(malformed), str(duplicate)])
            self.assertEqual(exit_code, 1)
            self.assertEqual(json.loads(buffer.getvalue())["receipts"], report["receipts"])

    @staticmethod
    def valid_receipt():
        return {
            "url": "https://www.ebi.ac.uk/europepmc/webservices/rest/search?query=EXT_ID:1&format=json",
            "response_sha256": "0" * 64,
            "scope": "synthetic receipt validation fixture",
            "retrieved_utc": "2026-01-01T00:00:00+00:00",
        }

    def test_records_digest_requires_a_record_block_even_with_a_response_digest(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "receipt.json"
            for record_fields in ({}, {"records": None}):
                for response_fields in ({}, {"response_sha256": "0" * 64}):
                    with self.subTest(record_fields=record_fields, response_fields=response_fields):
                        receipt = self.valid_receipt()
                        del receipt["response_sha256"]
                        receipt.update(records_sha256="a" * 64, **record_fields, **response_fields)
                        path.write_text(json.dumps(receipt), encoding="utf-8")
                        report = verify_receipts([path])
                        self.assertEqual(report["failures"], [path.name])
                        self.assertIn("records_sha256 requires", report["receipts"][path.name])

    def test_every_declared_digest_is_exactly_64_lowercase_hex_characters(self):
        for key in ("response_sha256", "records_sha256"):
            for malformed in (None, "", "A" * 64, "1" * 64 + "\n"):
                with self.subTest(key=key, malformed=malformed), self.assertRaisesRegex(ValueError, key):
                    validate_receipt({**self.valid_receipt(), key: malformed}, "bad.json")

    def test_duplicate_basename_rejected_before_invalid_receipt_validation(self):
        with tempfile.TemporaryDirectory() as directory:
            first = Path(directory) / "first" / "shared.json"
            second = Path(directory) / "second" / "shared.json"
            first.parent.mkdir()
            second.parent.mkdir()
            first.write_text(json.dumps(self.valid_receipt()), encoding="utf-8")
            second.write_text(json.dumps({**self.valid_receipt(), "scope": ""}), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, r"Duplicate receipt basename.*shared\.json"):
                verify_receipts([first, second])

    def test_two_valid_receipts_with_duplicate_basename_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            first = Path(directory) / "first" / "shared.json"
            second = Path(directory) / "second" / "shared.json"
            first.parent.mkdir()
            second.parent.mkdir()
            first.write_text(json.dumps(self.valid_receipt()), encoding="utf-8")
            second.write_text(json.dumps(self.valid_receipt()), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, r"Duplicate receipt basename.*shared\.json"):
                verify_receipts([first, second])

    def test_cli_duplicate_basenames_are_usage_error_without_success_report(self):
        with tempfile.TemporaryDirectory() as directory:
            first = Path(directory) / "first" / "shared.json"
            second = Path(directory) / "second" / "shared.json"
            first.parent.mkdir()
            second.parent.mkdir()
            first.write_text(json.dumps(self.valid_receipt()), encoding="utf-8")
            second.write_text(json.dumps(self.valid_receipt()), encoding="utf-8")
            stdout = io.StringIO()
            stderr = io.StringIO()
            with redirect_stdout(stdout), redirect_stderr(stderr), self.assertRaises(SystemExit) as raised:
                main(["verify-receipts", str(first), str(second)])
            self.assertEqual(raised.exception.code, 2)
            self.assertEqual(stdout.getvalue(), "")
            self.assertIn("error: Duplicate receipt basename", stderr.getvalue())
            self.assertNotIn("usage:", stderr.getvalue())

    def test_verify_receipts_processes_all_twenty_committed_receipts(self):
        paths = sorted((ROOT / "data").glob("*receipt*.json"))
        self.assertEqual(len(paths), 20)
        report = verify_receipts(paths)
        self.assertEqual(len(report["receipts"]), 20)
        self.assertEqual(report["failures"], [])
        self.assertEqual(set(report["receipts"].values()), {"verified"})

    def test_cli_verifies_default_receipts_and_failing_paths_exit_nonzero(self):
        with redirect_stdout(io.StringIO()):
            self.assertEqual(main(["verify-receipts"]), 0)
        with tempfile.TemporaryDirectory() as directory:
            bad = Path(directory) / "bad.json"
            bad.write_text("{}", encoding="utf-8")
            with redirect_stdout(io.StringIO()):
                self.assertEqual(main(["verify-receipts", str(bad)]), 1)

    def test_json_summary_covers_all_committed_receipts_with_file_digests(self):
        paths = sorted((ROOT / "data").glob("*receipt*.json"))
        summary = verification_summary(paths)
        self.assertEqual(summary["schema"], "baseevidence-receipt-verification/1")
        self.assertEqual(summary["status"], "receipt_integrity_reported_not_retrieved")
        self.assertEqual(summary["totals"], {"receipts": 20, "verified": 20, "failed": 0})
        self.assertEqual([entry["file"] for entry in summary["receipts"]], [path.name for path in paths])
        for entry, path in zip(summary["receipts"], paths):
            self.assertEqual(entry["sha256"], hashlib.sha256(path.read_bytes()).hexdigest())
            self.assertTrue(entry["format_ok"])
            self.assertEqual(entry["status"], "verified")
        declared = [entry for entry in summary["receipts"] if entry["records_block_ok"] is not None]
        self.assertEqual(len(declared), 8)
        self.assertTrue(all(entry["records_block_ok"] is True for entry in declared))
        undeclared = next(entry for entry in summary["receipts"] if entry["file"] == "metadata_receipt.json")
        self.assertIsNone(undeclared["records_block_ok"])

    def test_json_summary_marks_a_declared_records_digest_without_its_block(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "receipt.json"
            for record_fields in ({}, {"records": None}):
                with self.subTest(record_fields=record_fields):
                    receipt = self.valid_receipt()
                    receipt["records_sha256"] = "a" * 64
                    receipt.update(record_fields)
                    path.write_text(json.dumps(receipt), encoding="utf-8")
                    summary = verification_summary([path])
                    entry = summary["receipts"][0]
                    self.assertFalse(entry["format_ok"])
                    self.assertIs(entry["records_block_ok"], False)
                    self.assertIn("records_sha256 requires", entry["status"])
                    self.assertEqual(entry["sha256"], hashlib.sha256(path.read_bytes()).hexdigest())
                    self.assertEqual(summary["totals"], {"receipts": 1, "verified": 0, "failed": 1})

    def test_json_summary_rejects_uppercase_and_embedded_newline_digests(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "receipt.json"
            for key, malformed in (("response_sha256", "A" * 64),
                                   ("response_sha256", "1" * 64 + "\n"),
                                   ("records_sha256", "A" * 64),
                                   ("records_sha256", "1" * 64 + "\n")):
                with self.subTest(key=key, malformed=malformed):
                    receipt = self.valid_receipt()
                    if key == "records_sha256":
                        del receipt["response_sha256"]
                        receipt["records"] = [{"id": "1", "title": "record"}]
                    receipt[key] = malformed
                    path.write_text(json.dumps(receipt), encoding="utf-8")
                    summary = verification_summary([path])
                    entry = summary["receipts"][0]
                    self.assertFalse(entry["format_ok"])
                    self.assertIn(key, entry["status"])
                    self.assertIs(entry["records_block_ok"], False if key == "records_sha256" else None)

    def test_json_cli_output_is_sorted_lf_and_repeatable(self):
        first = io.StringIO()
        second = io.StringIO()
        with redirect_stdout(first):
            self.assertEqual(main(["verify-receipts", "--json"]), 0)
        with redirect_stdout(second):
            self.assertEqual(main(["verify-receipts", "--json"]), 0)
        payload = first.getvalue()
        self.assertEqual(payload, second.getvalue())
        self.assertTrue(payload.endswith("\n"))
        self.assertNotIn("\r", payload)
        parsed = json.loads(payload)
        self.assertEqual(json.dumps(parsed, indent=2, sort_keys=True) + "\n", payload)
        self.assertEqual(parsed["totals"], {"receipts": 20, "verified": 20, "failed": 0})

    def test_json_cli_failure_exits_nonzero_and_names_the_file(self):
        with tempfile.TemporaryDirectory() as directory:
            bad = Path(directory) / "bad.json"
            bad.write_text("{}", encoding="utf-8")
            buffer = io.StringIO()
            with redirect_stdout(buffer):
                self.assertEqual(main(["verify-receipts", "--json", str(bad)]), 1)
            summary = json.loads(buffer.getvalue())
            self.assertEqual(summary["totals"], {"receipts": 1, "verified": 0, "failed": 1})
            entry = summary["receipts"][0]
            self.assertEqual(entry["file"], "bad.json")
            self.assertFalse(entry["format_ok"])
            self.assertIsNone(entry["records_block_ok"])
            self.assertIn("needs a retrieval URL", entry["status"])

    def test_default_cli_report_is_unchanged_by_the_json_summary_flag(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "receipt.json"
            path.write_text(json.dumps(self.valid_receipt()), encoding="utf-8")
            buffer = io.StringIO()
            with redirect_stdout(buffer):
                self.assertEqual(main(["verify-receipts", str(path)]), 0)
            expected = json.dumps(verify_receipts([path]), indent=2, allow_nan=False) + "\n"
            self.assertEqual(buffer.getvalue(), expected)
            self.assertIn('"schema_version": 1', buffer.getvalue())
            self.assertNotIn('"schema": "baseevidence-receipt-verification/1"', buffer.getvalue())

    def test_json_summary_keeps_duplicate_basenames_fail_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            first = Path(directory) / "first" / "shared.json"
            second = Path(directory) / "second" / "shared.json"
            first.parent.mkdir()
            second.parent.mkdir()
            first.write_text(json.dumps(self.valid_receipt()), encoding="utf-8")
            second.write_text(json.dumps(self.valid_receipt()), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, r"Duplicate receipt basename.*shared\.json"):
                verification_summary([first, second])
            stdout = io.StringIO()
            stderr = io.StringIO()
            with redirect_stdout(stdout), redirect_stderr(stderr), self.assertRaises(SystemExit) as raised:
                main(["verify-receipts", "--json", str(first), str(second)])
            self.assertEqual(raised.exception.code, 2)
            self.assertEqual(stdout.getvalue(), "")
            self.assertIn("Duplicate receipt basename", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
