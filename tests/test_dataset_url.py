import hashlib
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from baseevidence.cli import main
from baseevidence.datasets import fetch_url_dataset, validate_dataset_receipt, verify_dataset_receipts

SOURCE = "https://example.test/release/chr21.fa.gz?download=1"
PAYLOAD = b"\x1f\x8b\x08\x00" + b"real-ish gzip bytes\n" * 4096


class StreamResponse:
    def __init__(self, payload=PAYLOAD, status=200, chunk=997, content_length=None):
        self.status = status
        self._payload = payload
        self._chunk = chunk
        self._cursor = 0
        self.headers = {}
        if content_length is not None:
            self.headers["Content-Length"] = str(content_length)

    def read(self, size=-1):
        size = self._chunk if size is None or size < 0 else min(size, self._chunk)
        block = self._payload[self._cursor : self._cursor + size]
        self._cursor += len(block)
        return block

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class UrlFetcherChecks(unittest.TestCase):
    def fetch(self, out, **kwargs):
        with mock.patch("baseevidence.datasets.urlopen", side_effect=lambda request, timeout=None: StreamResponse()) as opened:
            receipt = fetch_url_dataset("chr21", SOURCE, out, **kwargs)
        return receipt, opened

    def test_streams_one_file_hashes_it_and_writes_verifiable_receipt(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "grch38_chr21"
            receipt, opened = self.fetch(out)
            self.assertEqual(opened.call_count, 1)
            self.assertEqual(opened.call_args.kwargs["timeout"], 60)
            self.assertEqual(receipt["kind"], "dataset")
            self.assertEqual(receipt["fetch"], "url_file")
            self.assertEqual(receipt["queries"], [SOURCE])
            self.assertEqual(receipt["row_count"], 1)
            self.assertEqual(receipt["raw_path"], "raw/chr21.fa.gz")
            self.assertEqual(receipt["bytes"], len(PAYLOAD))
            self.assertEqual(receipt["rows_sha256"], receipt["raw_sha256"])
            self.assertEqual(receipt["rows_sha256"], hashlib.sha256(PAYLOAD).hexdigest())
            self.assertEqual((out / "raw" / "chr21.fa.gz").read_bytes(), PAYLOAD)
            validate_dataset_receipt(receipt, "receipt-grch38_chr21.json", base_dir=out)
            report = verify_dataset_receipts(sorted(out.glob("receipt-*.json")))
            self.assertEqual(report["failures"], [])

    def test_custom_filename_and_content_length_echo(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "data"
            with mock.patch("baseevidence.datasets.urlopen", side_effect=lambda request, timeout=None: StreamResponse(content_length=len(PAYLOAD))):
                receipt = fetch_url_dataset("chr21", SOURCE, out, filename="chr21.fa.gz")
            self.assertEqual(receipt["raw_path"], "raw/chr21.fa.gz")
            self.assertIn(f"Content-Length: {len(PAYLOAD)} bytes", receipt["limits"])

    def test_tampered_raw_bytes_fail_verification(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "data"
            receipt, _ = self.fetch(out)
            raw_path = out / "raw" / "chr21.fa.gz"
            raw_path.write_bytes(raw_path.read_bytes() + b"tamper")
            with self.assertRaisesRegex(ValueError, "raw_sha256"):
                validate_dataset_receipt(receipt, "receipt-grch38_chr21.json", base_dir=out)
            self.assertEqual(verify_dataset_receipts(sorted(out.glob("receipt-*.json")))["failures"], ["receipt-chr21.json"])

    def test_receipts_are_append_only(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "data"
            self.fetch(out)
            with mock.patch("baseevidence.datasets.urlopen", side_effect=AssertionError("no network")):
                with self.assertRaisesRegex(ValueError, "append-only"):
                    fetch_url_dataset("chr21", SOURCE, out)
            (out / "raw" / "chr21.fa.gz").unlink()
            with self.assertRaisesRegex(ValueError, "append-only"):
                fetch_url_dataset("chr21", SOURCE, out)

    def test_rejects_non_https_empty_body_and_non_200(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "data"
            with self.assertRaisesRegex(ValueError, "HTTPS"):
                fetch_url_dataset("x", "http://example.test/x.fa", out)
            with mock.patch("baseevidence.datasets.urlopen", side_effect=lambda request, timeout=None: StreamResponse(payload=b"")):
                with self.assertRaisesRegex(ValueError, "empty body"):
                    fetch_url_dataset("x", SOURCE, out)
            with mock.patch("baseevidence.datasets.urlopen", side_effect=lambda request, timeout=None: StreamResponse(status=404)):
                with self.assertRaisesRegex(ValueError, "HTTP 200"):
                    fetch_url_dataset("x", SOURCE, out)
            self.assertFalse((out / "raw" / "chr21.fa.gz").exists())
            self.assertFalse(list((out / "raw").glob("*.part")))

    def test_filename_defaults_and_validation(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "data"
            with mock.patch("baseevidence.datasets.urlopen", side_effect=lambda request, timeout=None: StreamResponse()):
                receipt = fetch_url_dataset("x", "https://example.test/a/b/chr.fa.gz?x=1", out)
            self.assertEqual(receipt["raw_path"], "raw/chr.fa.gz")
            with self.assertRaisesRegex(ValueError, "bare file name"):
                fetch_url_dataset("x", SOURCE, out, filename="../escape.fa.gz")
            with mock.patch("baseevidence.datasets.urlopen", side_effect=lambda request, timeout=None: StreamResponse()):
                with self.assertRaisesRegex(ValueError, "cannot derive"):
                    fetch_url_dataset("x", "https://example.test/", Path(directory) / "other")

    def test_cli_fetch_dataset_url_then_verify(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "data"
            with mock.patch("baseevidence.datasets.urlopen", side_effect=lambda request, timeout=None: StreamResponse()), redirect_stdout(io.StringIO()):
                self.assertEqual(main(["fetch-dataset-url", "chr21", SOURCE, "--out", str(out), "--filename", "chr21.fa.gz"]), 0)
            stdout = io.StringIO()
            with redirect_stdout(stdout):
                self.assertEqual(main(["verify-datasets", str(sorted(out.glob("receipt-*.json"))[0])]), 0)
            self.assertEqual(json.loads(stdout.getvalue())["failures"], [])
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                main(["fetch-dataset-url", "chr21", SOURCE, "--out", str(out)])


ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "results" / "genome-wide-scan" / "report.json"
PINNED = ROOT / "data" / "datasets" / "grch38_chr21"


@unittest.skipUnless(REPORT.is_file(), "real slice scan report not present")
class RealScanReportChecks(unittest.TestCase):
    def test_report_has_stable_schema_and_linkable_coordinates(self):
        report = json.loads(REPORT.read_text(encoding="utf-8"))
        for key in ("schema_id", "in_silico_only", "scope", "protospacer", "pam_pattern",
                    "max_mismatches", "seed_length", "score_model", "references_scanned",
                    "index", "hits", "summary", "notes"):
            self.assertIn(key, report)
        self.assertEqual(report["schema_id"], "baseevidence-offtarget-scan-indexed/1")
        self.assertTrue(report["in_silico_only"])
        self.assertEqual(report["protospacer"], "TGACTGAAGGGCATGTGTTC")
        self.assertEqual(report["max_mismatches"], 4)
        index = report["index"]
        for key in ("source_digest", "index_digest", "candidate_sites_examined",
                    "indexed_pam_sites", "seed_queries", "seed_lookup_rows"):
            self.assertIn(key, index)
        self.assertEqual(index["reference_bases"], 8000000)
        self.assertEqual(index["seed_queries"], 5)
        exact = [h for h in report["hits"] if h["total_mismatches"] == 0]
        self.assertEqual(len(exact), 1)
        self.assertEqual(exact[0]["forward_span"], [5010154, 5010173])
        self.assertEqual(exact[0]["pam_forward_span"], [5010174, 5010176])
        self.assertEqual(exact[0]["strand"], "+")
        for key in ("mit_score", "cfd_score", "risk_tier", "alignment_vs_spacer", "seed_mismatches"):
            self.assertIn(key, exact[0])

    @unittest.skipUnless((ROOT / "results" / "genome-wide-scan" / "scan-source.json").is_file(), "source map absent")
    def test_source_map_links_report_to_pinned_receipt(self):
        source = json.loads((ROOT / "results" / "genome-wide-scan" / "scan-source.json").read_text(encoding="utf-8"))
        receipt = json.loads((ROOT / source["receipt"]).read_text(encoding="utf-8"))
        report = json.loads(REPORT.read_text(encoding="utf-8"))
        self.assertEqual(source["raw_sha256"], receipt["raw_sha256"])
        self.assertEqual(source["report_sha256"], hashlib.sha256(REPORT.read_bytes()).hexdigest())
        self.assertEqual(source["guide"], report["protospacer"])
        self.assertEqual(source["guide_forward_start_1based"], report["hits"][0]["forward_span"][0])
        self.assertFalse(source["full_chromosome_scored"])

    @unittest.skipUnless((PINNED / "raw" / "chr21.fa.gz").is_file(), "pinned chr21 bytes absent")
    def test_pinned_receipt_still_binds_the_raw_bytes(self):
        from baseevidence.datasets import validate_dataset_receipt
        receipt_path = PINNED / "receipt-grch38_chr21.json"
        receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
        validate_dataset_receipt(receipt, receipt_path.name, base_dir=PINNED)
        self.assertEqual(receipt["bytes"], (PINNED / "raw" / "chr21.fa.gz").stat().st_size)


if __name__ == "__main__":
    unittest.main()
