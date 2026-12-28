import hashlib
import io
import json
import os
import stat
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from baseevidence.cli import main
from baseevidence.datasets import (
    MAX_PAGE_BYTES,
    _inspect_receipt,
    _raw_bytes,
    _rows_bytes,
    _write_atomic,
    _write_exclusive,
    fetch_be_datahive,
    page_url,
    sample_offsets,
    validate_dataset_receipt,
    verification_summary,
    verify_dataset_receipts,
)


class FakeResponse:
    def __init__(self, payload, status=200, headers=None):
        self.status = status
        self._payload = payload
        self.headers = headers or {}

    def read(self, size=-1):
        if size is None or size < 0:
            return self._payload
        return self._payload[:size]

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


def page(offset):
    row = {"index": offset, "grna": "A" * 20, "sequence": "C" * 40, "base_editor": "BE4",
           "protospace_position": 11, "pam_index": 31, "study_id": 1,
           **{f"Position_{n}": 0.5 for n in range(-11, 31)}}
    return (json.dumps([row], indent=1) + "\n").encode("utf-8")


def fixture(directory, row_values=(0.5,)):
    base = Path(directory)
    rows = [{"grna": "A" * 20, "value": value} for value in row_values]
    rows_block = _rows_bytes(rows)
    raw_block = _raw_bytes([("bystander", 0, page(0)), ("efficiency", 0, page(0))])
    (base / "rows.jsonl").write_bytes(rows_block)
    (base / "raw").mkdir()
    (base / "raw" / "pages.jsonl.gz").write_bytes(raw_block)
    receipt = {
        "kind": "dataset",
        "dataset": "synthetic",
        "source_url": "https://api.example.test",
        "queries": [page_url("bystander", 0)],
        "retrieved_utc": "2026-01-01T00:00:00+00:00",
        "row_count": len(rows),
        "rows_sha256": hashlib.sha256(rows_block).hexdigest(),
        "raw_path": "raw/pages.jsonl.gz",
        "raw_sha256": hashlib.sha256(raw_block).hexdigest(),
        "scope": "synthetic fixture",
        "limits": "synthetic fixture, not measured",
    }
    (base / "receipt-be-datahive.json").write_text(json.dumps(receipt), encoding="utf-8")
    return receipt


class DatasetReceiptChecks(unittest.TestCase):
    def test_valid_receipt_passes_and_contract_fields_are_bound(self):
        with tempfile.TemporaryDirectory() as directory:
            receipt = fixture(directory)
            validate_dataset_receipt(receipt, "receipt-be-datahive.json", base_dir=directory)
            report = verify_dataset_receipts([Path(directory) / "receipt-be-datahive.json"])
            self.assertEqual(report["receipts"]["receipt-be-datahive.json"], "verified")
            self.assertEqual(report["failures"], [])

    def test_tampered_raw_bytes_fail(self):
        with tempfile.TemporaryDirectory() as directory:
            receipt = fixture(directory)
            raw_path = Path(directory) / "raw" / "pages.jsonl.gz"
            raw_path.write_bytes(raw_path.read_bytes() + b"\n")
            with self.assertRaisesRegex(ValueError, "raw_sha256"):
                validate_dataset_receipt(receipt, "receipt-be-datahive.json", base_dir=directory)
            report = verify_dataset_receipts([Path(directory) / "receipt-be-datahive.json"])
            self.assertEqual(report["failures"], ["receipt-be-datahive.json"])

    def test_tampered_rows_and_row_count_fail(self):
        with tempfile.TemporaryDirectory() as directory:
            receipt = fixture(directory, row_values=(0.1, 0.2))
            rows_path = Path(directory) / "rows.jsonl"
            original = rows_path.read_bytes()
            rows_path.write_bytes(original + _rows_bytes([{"grna": "T" * 20}])[0:])
            with self.assertRaisesRegex(ValueError, "rows_sha256"):
                validate_dataset_receipt(receipt, "receipt-be-datahive.json", base_dir=directory)
            receipt["rows_sha256"] = hashlib.sha256(rows_path.read_bytes()).hexdigest()
            with self.assertRaisesRegex(ValueError, "row_count"):
                validate_dataset_receipt(receipt, "receipt-be-datahive.json", base_dir=directory)

    def test_paged_receipt_reports_rows_block_ok(self):
        with tempfile.TemporaryDirectory() as directory:
            fixture(directory)
            entry = _inspect_receipt(Path(directory) / "receipt-be-datahive.json")
            self.assertEqual(entry["status"], "verified")
            self.assertTrue(entry["rows_block_ok"])

    def test_raw_symlink_escape_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory, tempfile.TemporaryDirectory() as elsewhere:
            receipt = fixture(directory)
            raw_file = Path(directory) / "raw" / "pages.jsonl.gz"
            escaped = Path(elsewhere) / "pages.jsonl.gz"
            escaped.write_bytes(raw_file.read_bytes())
            raw_file.unlink()
            try:
                raw_file.symlink_to(escaped)
            except OSError:
                self.skipTest("platform lacks symlinks")
            with self.assertRaisesRegex(ValueError, "outside"):
                validate_dataset_receipt(receipt, "receipt-be-datahive.json", base_dir=directory)

    def test_malformed_receipt_fields_fail_closed(self):
        with tempfile.TemporaryDirectory() as directory:
            receipt = fixture(directory)
            patches = (
                {"kind": "receipt"},
                {"source_url": "http://api.example.test"},
                {"queries": []},
                {"rows_sha256": "A" * 64},
                {"row_count": 0},
                {"raw_path": "/tmp/elsewhere.gz"},
                {"scope": " "},
                {"limits": ""},
                {"retrieved_utc": "yesterday"},
                {"final_url": "http://api.example.test"},
                {"userinfo_auth": "yes"},
            )
            for patch in patches:
                with self.subTest(patch=patch), self.assertRaises(ValueError):
                    validate_dataset_receipt({**receipt, **patch}, "receipt-be-datahive.json", base_dir=directory)

    def test_duplicate_basenames_are_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            first = Path(directory) / "a" / "receipt.json"
            second = Path(directory) / "b" / "receipt.json"
            first.parent.mkdir()
            second.parent.mkdir()
            first.write_text("{}", encoding="utf-8")
            second.write_text("{}", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Duplicate dataset receipt basename"):
                verify_dataset_receipts([first, second])

    def test_expected_sha256_mismatch_fails_and_inspect_hashes_raw_once(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            raw_file = base / "raw" / "sample.bin"
            raw_file.parent.mkdir()
            raw_file.write_bytes(b"deterministic raw payload\n")
            raw_sha = hashlib.sha256(raw_file.read_bytes()).hexdigest()
            receipt = {
                "kind": "dataset",
                "fetch": "url_file",
                "dataset": "single-file-check",
                "source_url": "https://example.test/sample.bin",
                "queries": ["https://example.test/sample.bin"],
                "retrieved_utc": "2026-12-13T00:00:00+00:00",
                "row_count": 1,
                "rows_sha256": raw_sha,
                "raw_path": "raw/sample.bin",
                "raw_sha256": raw_sha,
                "expected_sha256": raw_sha,
                "scope": "synthetic single file",
                "limits": "synthetic test",
            }
            receipt_path = base / "receipt-single.json"
            receipt_path.write_text(json.dumps(receipt), encoding="utf-8")

            # _inspect_receipt must hash the raw file only once (not twice)
            hashed_paths: list[Path] = []
            from baseevidence import datasets as ds_mod
            real_sha = ds_mod._file_sha256

            def counting_sha(path):
                hashed_paths.append(Path(path).resolve())
                return real_sha(path)

            with mock.patch("baseevidence.datasets._file_sha256", side_effect=counting_sha):
                entry = _inspect_receipt(receipt_path)
            self.assertEqual(entry["status"], "verified")
            self.assertTrue(entry["rows_block_ok"])
            self.assertEqual(hashed_paths.count(raw_file.resolve()), 1)

            # Mismatched expected_sha256 must fail closed
            bad_receipt = {**receipt, "expected_sha256": "0" * 64}
            with self.assertRaisesRegex(ValueError, "expected_sha256"):
                validate_dataset_receipt(bad_receipt, "receipt-single.json", base_dir=base)


class FetcherChecks(unittest.TestCase):
    def test_stride_is_fixed_and_covers_the_documented_total(self):
        offsets = sample_offsets()
        self.assertEqual(offsets[0], 0)
        self.assertEqual(offsets[1], 23160)
        self.assertEqual(offsets[-1], 463200)
        self.assertEqual(len(offsets), 21)

    def test_502_then_200_is_retried(self):
        from baseevidence.datasets import _get_page
        with mock.patch("baseevidence.datasets.urlopen", side_effect=[FakeResponse(b"bad", 502), FakeResponse(page(0))]) as retrieval, \
                mock.patch("baseevidence.datasets._throttle"), mock.patch("baseevidence.datasets.time.sleep") as sleeper:
            body, rows = _get_page(page_url("bystander", 0), 0)
        self.assertEqual(retrieval.call_count, 2)
        self.assertGreaterEqual(sleeper.call_count, 1)
        self.assertEqual(rows[0]["index"], 0)
        self.assertTrue(body)

    def test_429_retry_after_is_honoured_and_capped(self):
        from baseevidence.datasets import _get_page
        with mock.patch("baseevidence.datasets.urlopen",
                        side_effect=[FakeResponse(b"bad", 429, {"Retry-After": "120"}), FakeResponse(page(0))]), \
                mock.patch("baseevidence.datasets._throttle"), mock.patch("baseevidence.datasets.time.sleep") as sleeper:
            _get_page(page_url("bystander", 0), 0)
        sleeper.assert_called_once_with(30.0)

    def test_503_is_retried_with_jittered_backoff(self):
        from baseevidence.datasets import _get_page
        with mock.patch("baseevidence.datasets.urlopen",
                        side_effect=[FakeResponse(b"bad", 503), FakeResponse(page(0))]), \
                mock.patch("baseevidence.datasets._throttle"), mock.patch("baseevidence.datasets.time.sleep") as sleeper:
            body, rows = _get_page(page_url("bystander", 0), 0)
        self.assertEqual(rows[0]["index"], 0)
        self.assertTrue(body)
        wait = sleeper.call_args.args[0]
        self.assertGreaterEqual(wait, 0.4)
        self.assertLessEqual(wait, 0.6)

    def test_malformed_retry_after_falls_back_to_backoff(self):
        from baseevidence.datasets import _get_page
        with mock.patch("baseevidence.datasets.urlopen",
                        side_effect=[FakeResponse(b"bad", 429, {"Retry-After": "soon"}), FakeResponse(page(0))]), \
                mock.patch("baseevidence.datasets._throttle"), mock.patch("baseevidence.datasets.time.sleep") as sleeper:
            _get_page(page_url("bystander", 0), 0)
        wait = sleeper.call_args.args[0]
        self.assertGreaterEqual(wait, 12.0)
        self.assertLessEqual(wait, 18.0)

    def test_oversized_page_body_is_retried(self):
        from baseevidence.datasets import _get_page
        oversized = b"x" * (MAX_PAGE_BYTES + 1)
        with mock.patch("baseevidence.datasets.urlopen", side_effect=[FakeResponse(oversized), FakeResponse(page(0))]) as retrieval, \
                mock.patch("baseevidence.datasets._throttle"), mock.patch("baseevidence.datasets.time.sleep"):
            body, rows = _get_page(page_url("bystander", 0), 0)
        self.assertEqual(retrieval.call_count, 2)
        self.assertEqual(rows[0]["index"], 0)
        self.assertEqual(body, page(0))

    def test_fetch_writes_verifiable_append_only_receipt(self):
        offsets = sample_offsets()

        def fake_urlopen(request, timeout=None):
            offset = int(dict(part.split("=") for part in request.full_url.split("?")[1].split("&"))["offset"])
            return FakeResponse(page(offset))

        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "be_datahive"
            with mock.patch("baseevidence.datasets.urlopen", side_effect=fake_urlopen), mock.patch("baseevidence.datasets._throttle"):
                receipt = fetch_be_datahive(out, workers=4, now="2026-01-01T00:00:00+00:00")
            self.assertEqual(receipt["row_count"], len(offsets) * len(("bystander", "efficiency")))
            self.assertEqual(receipt["queries"][0], page_url("bystander", 0))
            validate_dataset_receipt(receipt, "receipt-be-datahive.json", base_dir=out)
            with mock.patch("baseevidence.datasets.urlopen", side_effect=fake_urlopen), mock.patch("baseevidence.datasets._throttle"):
                with self.assertRaisesRegex(ValueError, "append-only"):
                    fetch_be_datahive(out, workers=4)

    def test_force_removes_only_this_fetchs_receipt(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "be_datahive"
            (out / "raw").mkdir(parents=True)
            (out / "receipt-be-datahive.json").write_text("{}", encoding="utf-8")
            (out / "receipt-other.json").write_text('{"other": true}', encoding="utf-8")
            (out / "rows.jsonl").write_bytes(b"stale\n")
            (out / "raw" / "pages.jsonl.gz").write_bytes(b"stale")

            def fake_urlopen(request, timeout=None):
                offset = int(dict(part.split("=") for part in request.full_url.split("?")[1].split("&"))["offset"])
                return FakeResponse(page(offset))

            with mock.patch("baseevidence.datasets.urlopen", side_effect=fake_urlopen), \
                    mock.patch("baseevidence.datasets._throttle"), redirect_stdout(io.StringIO()):
                self.assertEqual(main(["fetch-dataset", "be-datahive", "--out", str(out),
                                       "--workers", "4", "--force"]), 0)
            self.assertEqual((out / "receipt-other.json").read_text(encoding="utf-8"), '{"other": true}')
            self.assertTrue((out / "receipt-be-datahive.json").is_file())
            validate_dataset_receipt(
                json.loads((out / "receipt-be-datahive.json").read_text(encoding="utf-8")),
                "receipt-be-datahive.json", base_dir=out)

    def test_cli_fetch_dataset_and_verify_datasets(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "be_datahive"

            def fake_urlopen(request, timeout=None):
                offset = int(dict(part.split("=") for part in request.full_url.split("?")[1].split("&"))["offset"])
                return FakeResponse(page(offset))

            with mock.patch("baseevidence.datasets.urlopen", side_effect=fake_urlopen), mock.patch("baseevidence.datasets._throttle"), redirect_stdout(io.StringIO()):
                self.assertEqual(main(["fetch-dataset", "be-datahive", "--out", str(out), "--workers", "4"]), 0)
            receipt_path = out / "receipt-be-datahive.json"
            self.assertTrue(receipt_path.is_file())
            stdout = io.StringIO()
            with redirect_stdout(stdout):
                self.assertEqual(main(["verify-datasets", str(receipt_path)]), 0)
            self.assertEqual(json.loads(stdout.getvalue())["failures"], [])
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                self.assertEqual(main(["verify-datasets", str(Path(directory) / "missing.json")]), 1)

    def test_json_summary_is_deterministic_and_counts_failures(self):
        with tempfile.TemporaryDirectory() as directory:
            good = fixture(directory)
            good_path = Path(directory) / "receipt-be-datahive.json"
            first = verification_summary([good_path])
            second = verification_summary([good_path])
            self.assertEqual(first, second)
            self.assertEqual(first["totals"], {"receipts": 1, "verified": 1, "failed": 0})
            self.assertEqual(first["schema"], "baseevidence-dataset-verification/1")
            self.assertTrue(good["kind"] == "dataset")

    @unittest.skipIf(os.name != "posix", "POSIX file mode check")
    def test_write_helpers_set_standard_0644_permissions(self):
        with tempfile.TemporaryDirectory() as directory:
            previous_umask = os.umask(0o022)
            try:
                atomic_path = Path(directory) / "atomic.json"
                exclusive_path = Path(directory) / "exclusive.json"
                _write_atomic(atomic_path, b'{"ok": true}\n')
                _write_exclusive(exclusive_path, b'{"ok": true}\n')
                self.assertEqual(stat.S_IMODE(atomic_path.stat().st_mode), 0o644)
                self.assertEqual(stat.S_IMODE(exclusive_path.stat().st_mode), 0o644)
            finally:
                os.umask(previous_umask)

    @unittest.skipIf(os.name != "posix", "POSIX umask check")
    def test_write_helpers_respect_restrictive_077_umask(self):
        with tempfile.TemporaryDirectory() as directory:
            previous_umask = os.umask(0o077)
            try:
                atomic_path = Path(directory) / "atomic-0600.json"
                exclusive_path = Path(directory) / "exclusive-0600.json"
                _write_atomic(atomic_path, b'{"ok": true}\n')
                _write_exclusive(exclusive_path, b'{"ok": true}\n')
                self.assertEqual(stat.S_IMODE(atomic_path.stat().st_mode), 0o600)
                self.assertEqual(stat.S_IMODE(exclusive_path.stat().st_mode), 0o600)
            finally:
                os.umask(previous_umask)


class ScanFlagChecks(unittest.TestCase):
    def assert_requires_genome(self, flag):
        stderr = io.StringIO()
        with redirect_stderr(stderr), self.assertRaises(SystemExit):
            main(["scan-offtargets", "--protospacer", "TGACTGAAGGGCATGTGTTC",
                  "--reference", "ACGT" * 20, flag])
        self.assertIn(f"{flag} requires --genome-fasta", stderr.getvalue())

    def test_verify_index_requires_genome_fasta(self):
        self.assert_requires_genome("--verify-index")

    def test_no_verify_source_requires_genome_fasta(self):
        self.assert_requires_genome("--no-verify-source")


if __name__ == "__main__":
    unittest.main()
