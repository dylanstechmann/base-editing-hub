import base64
import hashlib
import http.client
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock
from urllib.request import Request

from baseevidence.cli import main
from baseevidence.datasets import (
    _AuthStripRedirectHandler,
    _origin,
    _write_exclusive,
    fetch_url_dataset,
    validate_dataset_receipt,
    validate_url_filename,
    verification_summary,
    verify_dataset_receipts,
)

SOURCE = "https://example.test/release/chr21.fa.gz?download=1"
PAYLOAD = b"\x1f\x8b\x08\x00" + b"real-ish gzip bytes\n" * 4096


class StreamResponse:
    def __init__(self, payload=PAYLOAD, status=200, chunk=997, content_length=None, final_url=None,
                 transfer_encoding=None):
        self.status = status
        self._payload = payload
        self._chunk = chunk
        self._cursor = 0
        self._final_url = final_url
        self.headers = {}
        if content_length is not None:
            self.headers["Content-Length"] = str(content_length)
        if transfer_encoding is not None:
            self.headers["Transfer-Encoding"] = transfer_encoding

    def geturl(self):
        return self._final_url

    def read(self, size=-1):
        size = self._chunk if size is None or size < 0 else min(size, self._chunk)
        block = self._payload[self._cursor : self._cursor + size]
        self._cursor += len(block)
        return block

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def _patcher(response=None, userinfo_redirect=False):
    opener = mock.Mock()
    opener.open = mock.Mock(return_value=response if response is not None else StreamResponse())

    def build(handler):
        if userinfo_redirect:
            handler.userinfo_auth_attached = True
        return opener

    return mock.patch("baseevidence.datasets.build_opener", side_effect=build), opener


class UrlFetcherChecks(unittest.TestCase):
    def fetch(self, out, **kwargs):
        patcher, opened = _patcher()
        with patcher:
            receipt = fetch_url_dataset("chr21", SOURCE, out, **kwargs)
        return receipt, opened

    def test_streams_one_file_hashes_it_and_writes_verifiable_receipt(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "grch38_chr21"
            receipt, opened = self.fetch(out)
            self.assertEqual(opened.open.call_count, 1)
            self.assertEqual(opened.open.call_args.kwargs["timeout"], 60)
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
            patcher, _ = _patcher(StreamResponse(content_length=len(PAYLOAD)))
            with patcher:
                receipt = fetch_url_dataset("chr21", SOURCE, out, filename="chr21.fa.gz")
            self.assertEqual(receipt["raw_path"], "raw/chr21.fa.gz")
            self.assertIn(f"Content-Length: {len(PAYLOAD)} bytes", receipt["limits"])

    def test_truncated_download_fails_and_leaves_no_artifact(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "data"
            patcher, _ = _patcher(StreamResponse(content_length=len(PAYLOAD) + 10))
            with patcher:
                with self.assertRaisesRegex(ValueError, "truncated"):
                    fetch_url_dataset("chr21", SOURCE, out)
            self.assertFalse((out / "raw" / "chr21.fa.gz").exists())
            self.assertEqual(list(out.glob("receipt-*.json")), [])
            self.assertEqual(list(out.rglob("*.tmp")), [])
            receipt, _ = self.fetch(out)
            self.assertEqual(receipt["bytes"], len(PAYLOAD))

    def test_non_https_final_url_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "data"
            response = StreamResponse(final_url="http://mirror.example.test/chr21.fa.gz")
            patcher, _ = _patcher(response)
            with patcher:
                with self.assertRaisesRegex(ValueError, "non-HTTPS"):
                    fetch_url_dataset("chr21", SOURCE, out)
            self.assertFalse((out / "raw" / "chr21.fa.gz").exists())

    def test_cross_origin_https_final_url_is_recorded(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "data"
            final = "https://cdn.example.test/chr21.fa.gz"
            patcher, _ = _patcher(StreamResponse(final_url=final))
            with patcher:
                receipt = fetch_url_dataset("chr21", SOURCE, out)
            self.assertEqual(receipt["final_url"], final)
            self.assertEqual(receipt["source_url"], SOURCE)
            self.assertEqual(receipt["queries"], [SOURCE])
            validate_dataset_receipt(receipt, "receipt-chr21.json", base_dir=out)

    def test_same_url_redirect_records_no_final_url(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "data"
            patcher, _ = _patcher(StreamResponse(final_url=SOURCE))
            with patcher:
                receipt = fetch_url_dataset("chr21", SOURCE, out)
            self.assertNotIn("final_url", receipt)

    def test_same_origin_redirect_records_no_final_url(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "data"
            patcher, _ = _patcher(StreamResponse(final_url="https://example.test/mirror/chr21.fa.gz"))
            with patcher:
                receipt = fetch_url_dataset("chr21", SOURCE, out)
            self.assertNotIn("final_url", receipt)

    def test_final_url_userinfo_is_stripped(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "data"
            final = "https://cdn.example.test/chr21.fa.gz"
            patcher, _ = _patcher(StreamResponse(final_url="https://u:p%40ss@cdn.example.test/chr21.fa.gz"))
            with patcher:
                receipt = fetch_url_dataset("chr21", SOURCE, out)
            self.assertEqual(receipt["final_url"], final)
            self.assertNotIn("@", receipt["final_url"])
            self.assertNotIn("p%40ss", json.dumps(receipt))
            validate_dataset_receipt(receipt, "receipt-chr21.json", base_dir=out)

    def test_userinfo_sends_basic_auth_and_stores_stripped_url(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "data"
            source = "https://user:pa%40ss@example.test/release/chr21.fa.gz?download=1"
            patcher, opened = _patcher()
            with patcher:
                receipt = fetch_url_dataset("chr21", source, out)
            request = opened.open.call_args.args[0]
            self.assertNotIn("@", request.full_url)
            self.assertEqual(request.full_url, "https://example.test/release/chr21.fa.gz?download=1")
            self.assertEqual(request.get_header("Authorization"),
                             "Basic " + base64.b64encode(b"user:pa@ss").decode("ascii"))
            self.assertTrue(receipt["userinfo_auth"])
            self.assertEqual(receipt["source_url"], "https://example.test/release/chr21.fa.gz?download=1")
            self.assertEqual(receipt["queries"], [receipt["source_url"]])
            self.assertNotIn("pa%40ss", json.dumps(receipt))
            validate_dataset_receipt(receipt, "receipt-chr21.json", base_dir=out)

    def test_redirect_userinfo_auth_is_recorded(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "data"
            final = "https://cdn.example.test/chr21.fa.gz"
            patcher, _ = _patcher(StreamResponse(final_url=final), userinfo_redirect=True)
            with patcher:
                receipt = fetch_url_dataset("chr21", SOURCE, out)
            self.assertEqual(receipt["auth"], "basic_userinfo")
            self.assertTrue(receipt["userinfo_auth"])
            self.assertEqual(receipt["final_url"], final)
            self.assertEqual(_origin(receipt["final_url"]), ("https", "cdn.example.test", 443))
            self.assertEqual(receipt["source_url"], SOURCE)
            self.assertNotIn("@", json.dumps(receipt))
            validate_dataset_receipt(receipt, "receipt-chr21.json", base_dir=out)

    def test_nested_relative_filename_is_created(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "data"
            receipt, _ = self.fetch(out, filename="sub/dir/chr21.fa.gz")
            self.assertEqual(receipt["raw_path"], "raw/sub/dir/chr21.fa.gz")
            self.assertEqual((out / "raw" / "sub" / "dir" / "chr21.fa.gz").read_bytes(), PAYLOAD)
            validate_dataset_receipt(receipt, "receipt-chr21.json", base_dir=out)

    def test_chunk_size_and_now_are_honoured(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "data"
            receipt, _ = self.fetch(out, chunk_size=7, now="2026-02-03T04:05:06+00:00")
            self.assertEqual(receipt["retrieved_utc"], "2026-02-03T04:05:06+00:00")
            self.assertEqual(receipt["rows_sha256"], hashlib.sha256(PAYLOAD).hexdigest())
            self.assertEqual((out / "raw" / "chr21.fa.gz").read_bytes(), PAYLOAD)

    def test_url_file_receipt_reports_rows_block_ok(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "data"
            self.fetch(out)
            entry = verification_summary(sorted(out.glob("receipt-*.json")))["receipts"][0]
            self.assertEqual(entry["status"], "verified")
            self.assertTrue(entry["rows_block_ok"])

    def test_tampered_raw_bytes_fail_verification(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "data"
            receipt, _ = self.fetch(out)
            raw_path = out / "raw" / "chr21.fa.gz"
            raw_path.write_bytes(raw_path.read_bytes() + b"tamper")
            with self.assertRaisesRegex(ValueError, "raw_sha256"):
                validate_dataset_receipt(receipt, "receipt-grch38_chr21.json", base_dir=out)
            report = verify_dataset_receipts(sorted(out.glob("receipt-*.json")))
            self.assertEqual(report["failures"], ["receipt-chr21.json"])
            entry = verification_summary(sorted(out.glob("receipt-*.json")))["receipts"][0]
            self.assertFalse(entry["rows_block_ok"])
            self.assertIn("raw_sha256", entry["status"])

    def test_receipts_are_append_only(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "data"
            self.fetch(out)
            with mock.patch("baseevidence.datasets.build_opener", side_effect=AssertionError("no network")):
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
            patcher, _ = _patcher(StreamResponse(payload=b""))
            with patcher:
                with self.assertRaisesRegex(ValueError, "empty body"):
                    fetch_url_dataset("x", SOURCE, out)
            patcher, _ = _patcher(StreamResponse(status=404))
            with patcher:
                with self.assertRaisesRegex(ValueError, "HTTP 200"):
                    fetch_url_dataset("x", SOURCE, out)
            self.assertFalse((out / "raw" / "chr21.fa.gz").exists())
            self.assertFalse(list((out / "raw").glob("*.part")))

    def test_extra_headers_are_sent_and_recorded(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "data"
            patcher, opened = _patcher()
            with patcher:
                receipt = fetch_url_dataset("gene", SOURCE, out,
                                            headers=["X-Api-Token: abc", "Accept: text/plain"])
            request = opened.open.call_args.args[0]
            self.assertEqual(request.get_header("X-api-token"), "abc")
            self.assertEqual(request.get_header("Accept"), "text/plain")
            self.assertEqual(receipt["auth"], "none")
            self.assertEqual(receipt["request_headers"], ["Accept", "X-Api-Token"])
            validate_dataset_receipt(receipt, "receipt-gene.json", base_dir=out)

    def test_authorization_header_marks_auth_mode(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "data"
            patcher, opened = _patcher()
            with patcher:
                receipt = fetch_url_dataset("gene", SOURCE, out, headers=["Authorization: Bearer secret"])
            self.assertEqual(opened.open.call_args.args[0].get_header("Authorization"), "Bearer secret")
            self.assertEqual(receipt["auth"], "header")
            self.assertNotIn("secret", json.dumps({k: v for k, v in receipt.items() if k != "request_headers"}))

    def test_lowercase_authorization_header_marks_auth_mode(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "data"
            patcher, opened = _patcher()
            with patcher:
                receipt = fetch_url_dataset("gene", SOURCE, out, headers=["authorization: Bearer secret"])
            self.assertEqual(opened.open.call_args.args[0].get_header("Authorization"), "Bearer secret")
            self.assertEqual(receipt["auth"], "header")
            self.assertEqual(receipt["request_headers"], ["Authorization"])

    def test_userinfo_header_wins_over_lowercase_supplied_header(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "data"
            patcher, opened = _patcher()
            with patcher:
                receipt = fetch_url_dataset("chr21", "https://user:pw@example.test/x.fa", out,
                                            headers=["authorization: Bearer secret"])
            self.assertEqual(opened.open.call_args.args[0].get_header("Authorization"), "Bearer secret")
            self.assertEqual(receipt["auth"], "header")
            self.assertTrue(receipt["userinfo_auth"])

    def test_expected_sha256_is_enforced_and_recorded(self):
        digest = hashlib.sha256(PAYLOAD).hexdigest()
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "data"
            patcher, _ = _patcher()
            with patcher:
                receipt = fetch_url_dataset("gene", SOURCE, out, expected_sha256=digest.upper())
            self.assertEqual(receipt["expected_sha256"], digest)
            validate_dataset_receipt(receipt, "receipt-gene.json", base_dir=out)

        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "data"
            patcher, _ = _patcher()
            with patcher:
                with self.assertRaisesRegex(ValueError, "does not match expected"):
                    fetch_url_dataset("gene", SOURCE, out, expected_sha256="0" * 64)
            self.assertFalse((out / "raw" / "chr21.fa.gz").exists())
            self.assertEqual(list(out.glob("receipt-*.json")), [])
            with self.assertRaisesRegex(ValueError, "64-hex"):
                fetch_url_dataset("gene", SOURCE, Path(directory) / "other", expected_sha256="xyz")

    def test_redirect_handler_strips_authorization_across_origins(self):
        handler = _AuthStripRedirectHandler()
        handler.origin = _origin(SOURCE)
        request = Request(SOURCE, headers={"Authorization": "Bearer secret"})
        same = handler.redirect_request(request, None, 302, "Found", {}, "https://example.test/next")
        self.assertEqual(same.get_header("Authorization"), "Bearer secret")
        cross = handler.redirect_request(request, None, 302, "Found", {}, "https://cdn.example.test/next")
        self.assertIsNone(cross.get_header("Authorization"))
        port = handler.redirect_request(request, None, 302, "Found", {}, "https://example.test:8443/next")
        self.assertIsNone(port.get_header("Authorization"))

    def test_redirect_handler_strips_userinfo_into_basic_auth(self):
        handler = _AuthStripRedirectHandler()
        handler.origin = _origin(SOURCE)
        request = Request(SOURCE)
        same = handler.redirect_request(request, None, 302, "Found", {},
                                        "https://user:p%40ss@example.test/next")
        self.assertTrue(handler.userinfo_auth_attached)
        self.assertEqual(same.full_url, "https://example.test/next")
        self.assertEqual(same.get_header("Authorization"),
                         "Basic " + base64.b64encode(b"user:p@ss").decode("ascii"))
        cross = handler.redirect_request(request, None, 302, "Found", {},
                                         "https://user:pw@cdn.example.test/next")
        self.assertEqual(cross.full_url, "https://cdn.example.test/next")
        self.assertEqual(cross.get_header("Authorization"),
                         "Basic " + base64.b64encode(b"user:pw").decode("ascii"))

    def test_redirect_userinfo_overrides_inherited_authorization(self):
        handler = _AuthStripRedirectHandler()
        handler.origin = _origin(SOURCE)
        request = Request(SOURCE, headers={"Authorization": "Bearer secret"})
        redirected = handler.redirect_request(request, None, 302, "Found", {},
                                              "https://user:pw@example.test/next")
        self.assertEqual(redirected.get_header("Authorization"),
                         "Basic " + base64.b64encode(b"user:pw").decode("ascii"))

    def test_force_with_nested_filename_creates_parents(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "data"
            patcher, _ = _patcher()
            with patcher, redirect_stdout(io.StringIO()):
                self.assertEqual(main(["fetch-dataset-url", "chr21", SOURCE, "--out", str(out),
                                       "--force", "--filename", "nested/chr21.fa.gz"]), 0)
            self.assertTrue((out / "raw" / "nested" / "chr21.fa.gz").is_file())

    def test_filename_defaults_and_validation(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "data"
            patcher, _ = _patcher()
            with patcher:
                receipt = fetch_url_dataset("x", "https://example.test/a/b/chr.fa.gz?x=1", out)
            self.assertEqual(receipt["raw_path"], "raw/chr.fa.gz")
            with self.assertRaisesRegex(ValueError, "below raw/"):
                fetch_url_dataset("x", SOURCE, out, filename="../escape.fa.gz")
            patcher, _ = _patcher()
            with patcher:
                with self.assertRaisesRegex(ValueError, "cannot derive"):
                    fetch_url_dataset("x", "https://example.test/", Path(directory) / "other")

    def test_validate_url_filename(self):
        self.assertEqual(validate_url_filename(" chr.fa.gz ", "x"), "chr.fa.gz")
        self.assertEqual(validate_url_filename("sub/chr.fa.gz", "x"), "sub/chr.fa.gz")
        for bad in ("", "   ", "/tmp/chr.fa.gz", "../chr.fa.gz", "a/../../chr.fa.gz",
                    "a//b.fa", "sub/", ".", None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                validate_url_filename(bad, "x")

    def test_force_with_invalid_filename_deletes_nothing(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "data"
            self.fetch(out)
            before = sorted(path.relative_to(out) for path in out.rglob("*") if path.is_file())
            stderr = io.StringIO()
            with redirect_stderr(stderr), self.assertRaises(SystemExit):
                main(["fetch-dataset-url", "chr21", SOURCE, "--out", str(out),
                      "--force", "--filename", "../x"])
            self.assertIn("below raw/", stderr.getvalue())
            after = sorted(path.relative_to(out) for path in out.rglob("*") if path.is_file())
            self.assertEqual(before, after)
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                main(["fetch-dataset-url", "chr21", SOURCE, "--out", str(out),
                      "--force", "--license-url", "http://example.test/LICENSE"])
            self.assertEqual(sorted(path.relative_to(out) for path in out.rglob("*") if path.is_file()),
                             before)
            with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                main(["fetch-dataset-url", "chr21", "http://example.test/chr21.fa.gz", "--out", str(out),
                      "--force"])
            self.assertEqual(sorted(path.relative_to(out) for path in out.rglob("*") if path.is_file()),
                             before)

    def test_chunked_response_skips_content_length_equality(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "data"
            patcher, _ = _patcher(StreamResponse(content_length=len(PAYLOAD) + 100,
                                                 transfer_encoding="chunked"))
            with patcher:
                receipt = fetch_url_dataset("chr21", SOURCE, out)
            self.assertEqual(receipt["bytes"], len(PAYLOAD))
            self.assertIn("Transfer-Encoding: chunked", receipt["limits"])
            self.assertNotIn("Server-declared Content-Length", receipt["limits"])
            validate_dataset_receipt(receipt, "receipt-chr21.json", base_dir=out)

    def test_license_url_is_validated_and_recorded(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "data"
            license_url = "https://example.test/LICENSE"
            patcher, _ = _patcher()
            with patcher:
                receipt = fetch_url_dataset("chr21", SOURCE, out, license_url=license_url)
            self.assertEqual(receipt["license_url"], license_url)
            validate_dataset_receipt(receipt, "receipt-chr21.json", base_dir=out)
            with self.assertRaisesRegex(ValueError, "HTTPS"):
                fetch_url_dataset("chr21", SOURCE, Path(directory) / "other",
                                  license_url="http://example.test/LICENSE")

    def test_http_exception_from_read_is_a_clean_error(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "data"
            opener = mock.Mock()
            opener.open = mock.Mock(side_effect=http.client.LineTooLong("header line"))
            with mock.patch("baseevidence.datasets.build_opener", return_value=opener):
                with self.assertRaisesRegex(ValueError, "retrieval failed"):
                    fetch_url_dataset("chr21", SOURCE, out)
            self.assertEqual(list(out.rglob("*.tmp")), [])
            stderr = io.StringIO()
            with mock.patch("baseevidence.cli.fetch_url_dataset",
                            side_effect=http.client.LineTooLong("header line")), \
                    redirect_stderr(stderr), self.assertRaises(SystemExit):
                main(["fetch-dataset-url", "chr21", SOURCE, "--out", str(out)])
            self.assertIn("header line", stderr.getvalue())

    def test_exclusive_receipt_creation_refuses_existing_file(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "receipt.json"
            _write_exclusive(target, b"first\n")
            self.assertEqual(target.read_bytes(), b"first\n")
            with self.assertRaisesRegex(ValueError, "append-only"):
                _write_exclusive(target, b"second\n")
            self.assertEqual(target.read_bytes(), b"first\n")
            self.assertEqual(list(Path(directory).glob("*.tmp")), [])
            self.assertEqual(list(Path(directory).glob(".*.tmp")), [])

    def test_cli_fetch_dataset_url_then_verify(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "data"
            patcher, _ = _patcher()
            with patcher, redirect_stdout(io.StringIO()):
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
CACHE = ROOT / "data" / "cache" / "chr21.first8Mb.ngg.sqlite"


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

    @unittest.skipUnless(CACHE.is_file(), "8 Mb cache absent")
    def test_report_seedless_count_matches_cache_metadata(self):
        from baseevidence.offtarget_index import index_metadata
        report = json.loads(REPORT.read_text(encoding="utf-8"))
        self.assertEqual(report["index"]["seedless_site_count"],
                         index_metadata(CACHE)["seedless_site_count"])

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
