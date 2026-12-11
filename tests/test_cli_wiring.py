import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from baseevidence.cli import _data_root, main


def receipt(name="be-datahive"):
    return {"kind": "dataset", "dataset": name, "row_count": 1}


class PagedForceChecks(unittest.TestCase):
    def make_artifacts(self, out):
        (out / "raw").mkdir(parents=True)
        receipt_path = out / "receipt-be-datahive.json"
        receipt_path.write_text("{}", encoding="utf-8")
        (out / "rows.jsonl").write_text("old\n", encoding="utf-8")
        (out / "raw" / "pages.jsonl.gz").write_bytes(b"old")
        (out / "unrelated.txt").write_text("keep", encoding="utf-8")
        return receipt_path, out / "rows.jsonl", out / "raw" / "pages.jsonl.gz"

    def fake_fetch(self, seen):
        def fetch(out, *, timeout=30, workers=4):
            seen.append(sorted(path.name for path in Path(out).rglob("*") if path.is_file()))
            for artifact in _paged(Path(out)):
                if artifact.exists():
                    raise ValueError(f"dataset artifact exists already; receipts are append-only: {artifact}")
            (Path(out) / "raw").mkdir(parents=True, exist_ok=True)
            (Path(out) / "rows.jsonl").write_text("new\n", encoding="utf-8")
            return receipt()
        return fetch

    def test_force_removes_owned_artifacts_only(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "be_datahive"
            artifacts = self.make_artifacts(out)
            seen = []
            with mock.patch("baseevidence.cli.fetch_be_datahive", side_effect=self.fake_fetch(seen)), \
                    redirect_stdout(io.StringIO()) as stdout:
                self.assertEqual(main(["fetch-dataset", "be-datahive", "--out", str(out), "--force"]), 0)
            receipt_path, rows_path, pages_path = artifacts
            self.assertFalse(receipt_path.exists())
            self.assertFalse(pages_path.exists())
            self.assertEqual(rows_path.read_text(encoding="utf-8"), "new\n")
            self.assertTrue((out / "unrelated.txt").is_file())
            self.assertEqual(seen[0], ["unrelated.txt"])
            self.assertEqual(stdout.getvalue().count("removed stale artifact:"), 3)

    def test_without_force_existing_artifacts_still_refuse(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "be_datahive"
            self.make_artifacts(out)
            with mock.patch("baseevidence.cli.fetch_be_datahive", side_effect=self.fake_fetch([])), \
                    redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()), \
                    self.assertRaises(SystemExit) as caught:
                main(["fetch-dataset", "be-datahive", "--out", str(out)])
            self.assertEqual(caught.exception.code, 2)
            self.assertTrue((out / "rows.jsonl").is_file())

    def test_fetch_be_datahive_alias_also_forces(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "be_datahive"
            artifacts = self.make_artifacts(out)
            with mock.patch("baseevidence.cli.fetch_be_datahive", side_effect=self.fake_fetch([])), redirect_stdout(io.StringIO()):
                self.assertEqual(main(["fetch-be-datahive", "--out", str(out), "--force"]), 0)
            receipt_path, rows_path, pages_path = artifacts
            self.assertFalse(receipt_path.exists())
            self.assertFalse(pages_path.exists())
            self.assertEqual(rows_path.read_text(encoding="utf-8"), "new\n")


class UrlForceChecks(unittest.TestCase):
    def fake_fetch(self):
        def fetch(name, source_url, out, *, filename=None, timeout=60, headers=None, expected_sha256=None, now=None, license_url=None):
            raw = Path(out) / "raw" / (filename or source_url.rstrip("/").rsplit("/", 1)[-1])
            receipt_path = Path(out) / f"receipt-{name}.json"
            if receipt_path.exists() or raw.exists():
                raise ValueError(f"dataset artifact exists already; receipts are append-only: {receipt_path}")
            raw.parent.mkdir(parents=True, exist_ok=True)
            raw.write_bytes(b"new")
            return receipt(name)
        return fetch

    def test_force_removes_derived_receipt_and_raw_file(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "grch38"
            (out / "raw").mkdir(parents=True)
            receipt_path = out / "receipt-grch38_chr21.json"
            raw_path = out / "raw" / "chr21.fa.gz"
            receipt_path.write_text("{}", encoding="utf-8")
            raw_path.write_bytes(b"old")
            with mock.patch("baseevidence.cli.fetch_url_dataset", side_effect=self.fake_fetch()), \
                    redirect_stdout(io.StringIO()) as stdout:
                self.assertEqual(main(["fetch-dataset-url", "grch38_chr21", "https://example.test/chr21.fa.gz",
                                       "--out", str(out), "--force"]), 0)
            self.assertFalse(receipt_path.exists())
            self.assertEqual(raw_path.read_bytes(), b"new")
            self.assertIn(f"removed stale artifact: {receipt_path}", stdout.getvalue())
            self.assertIn(f"removed stale artifact: {raw_path}", stdout.getvalue())

    def test_without_force_existing_artifacts_still_refuse(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "grch38"
            (out / "raw").mkdir(parents=True)
            (out / "receipt-grch38_chr21.json").write_text("{}", encoding="utf-8")
            (out / "raw" / "chr21.fa.gz").write_bytes(b"old")
            with mock.patch("baseevidence.cli.fetch_url_dataset", side_effect=self.fake_fetch()), \
                    redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()), \
                    self.assertRaises(SystemExit) as caught:
                main(["fetch-dataset-url", "grch38_chr21", "https://example.test/chr21.fa.gz", "--out", str(out)])
            self.assertEqual(caught.exception.code, 2)


class DispatchChecks(unittest.TestCase):
    def test_unknown_name_is_a_clear_error(self):
        with tempfile.TemporaryDirectory() as directory, redirect_stdout(io.StringIO()), \
                redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught:
            main(["fetch-dataset", "not-a-dataset", "--out", directory])
        self.assertEqual(caught.exception.code, 2)
        self.assertIn("no dataset fetcher mapped for 'not-a-dataset'", stderr.getvalue())

    def test_be_datahive_dispatches_to_the_mapped_fetcher_not_the_url_fetcher(self):
        with tempfile.TemporaryDirectory() as directory, \
                mock.patch("baseevidence.cli.fetch_be_datahive", return_value=receipt()) as mapped, \
                mock.patch("baseevidence.cli.fetch_url_dataset") as url_fetch, \
                redirect_stdout(io.StringIO()):
            self.assertEqual(main(["fetch-dataset", "be-datahive", "--out", directory, "--workers", "2"]), 0)
        mapped.assert_called_once()
        self.assertEqual(mapped.call_args.kwargs["workers"], 2)
        url_fetch.assert_not_called()


class BenchmarkReceiptChecks(unittest.TestCase):
    def test_missing_explicit_receipt_requires_allow_unverified(self):
        with tempfile.TemporaryDirectory() as directory:
            rows = Path(directory) / "rows.jsonl"
            rows.write_text("", encoding="utf-8")
            with mock.patch("baseevidence.cli.run_behive_benchmark") as run, \
                    redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as stderr, \
                    self.assertRaises(SystemExit) as caught:
                main(["benchmark-behive", "--rows", str(rows), "--receipt", str(Path(directory) / "missing.json"),
                      "--out-dir", str(Path(directory) / "out")])
            self.assertEqual(caught.exception.code, 2)
            self.assertIn("--allow-unverified", stderr.getvalue())
            run.assert_not_called()

    def test_allow_unverified_passes_flag_and_warns(self):
        with tempfile.TemporaryDirectory() as directory:
            rows = Path(directory) / "rows.jsonl"
            rows.write_text("", encoding="utf-8")
            with mock.patch("baseevidence.cli.run_behive_benchmark",
                            return_value={"inputs": {"receipt_verified": False}}) as run, \
                    redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as stderr:
                self.assertEqual(main(["benchmark-behive", "--rows", str(rows), "--out-dir", str(Path(directory) / "out"),
                                       "--allow-unverified"]), 0)
            self.assertIsNone(run.call_args.kwargs["receipt_path"])
            self.assertFalse(run.call_args.kwargs["verify_required"])
            self.assertIn("warning: no verified receipt", stderr.getvalue())

    def test_default_receipt_is_beside_rows(self):
        with tempfile.TemporaryDirectory() as directory:
            rows = Path(directory) / "rows.jsonl"
            rows.write_text("", encoding="utf-8")
            pinned = Path(directory) / "receipt-be-datahive.json"
            pinned.write_text("{}", encoding="utf-8")
            with mock.patch("baseevidence.cli.run_behive_benchmark", return_value={"inputs": {}}) as run, \
                    redirect_stdout(io.StringIO()):
                self.assertEqual(main(["benchmark-behive", "--rows", str(rows), "--out-dir", str(Path(directory) / "out")]), 0)
            self.assertEqual(run.call_args.kwargs["receipt_path"], pinned)
            self.assertTrue(run.call_args.kwargs["verify_required"])

    def test_missing_default_receipt_runs_unverified_with_warning(self):
        with tempfile.TemporaryDirectory() as directory:
            rows = Path(directory) / "rows.jsonl"
            rows.write_text("", encoding="utf-8")
            with mock.patch("baseevidence.cli.run_behive_benchmark", return_value={"inputs": {}}) as run, \
                    redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as stderr:
                self.assertEqual(main(["benchmark-behive", "--rows", str(rows), "--out-dir", str(Path(directory) / "out")]), 0)
            self.assertIsNone(run.call_args.kwargs["receipt_path"])
            self.assertFalse(run.call_args.kwargs["verify_required"])
            self.assertIn("warning: no verified receipt", stderr.getvalue())


class ScanFlagChecks(unittest.TestCase):
    def run_scan(self, argv):
        with mock.patch("baseevidence.cli.scan_indexed_reference", return_value={"hits": []}) as scanner, \
                redirect_stdout(io.StringIO()):
            self.assertEqual(main(argv), 0)
        return scanner.call_args.kwargs

    def test_defaults_verify_source_but_not_index(self):
        kwargs = self.run_scan(["scan-offtargets", "--protospacer", "A" * 20,
                                "--genome-fasta", "g.fa", "--index-cache", "i.sqlite"])
        self.assertTrue(kwargs["verify_source"])
        self.assertFalse(kwargs["verify_index"])

    def test_flags_reach_the_scanner(self):
        kwargs = self.run_scan(["scan-offtargets", "--protospacer", "A" * 20,
                                "--genome-fasta", "g.fa", "--index-cache", "i.sqlite",
                                "--verify-index", "--no-verify-source"])
        self.assertFalse(kwargs["verify_source"])
        self.assertTrue(kwargs["verify_index"])


class DataRootChecks(unittest.TestCase):
    def test_walks_up_to_pyproject_and_data(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory) / "repo"
            nested = root / "src" / "pkg"
            nested.mkdir(parents=True)
            (root / "pyproject.toml").write_text("", encoding="utf-8")
            (root / "data").mkdir()
            fake_module = nested / "cli.py"
            fake_module.write_text("", encoding="utf-8")
            with mock.patch("baseevidence.cli.__file__", str(fake_module)):
                self.assertEqual(_data_root(), root)

    def test_falls_back_to_second_parent(self):
        with tempfile.TemporaryDirectory() as directory:
            nested = Path(directory) / "src" / "pkg"
            nested.mkdir(parents=True)
            fake_module = nested / "cli.py"
            fake_module.write_text("", encoding="utf-8")
            with mock.patch("baseevidence.cli.__file__", str(fake_module)):
                self.assertEqual(_data_root(), nested.parents[1])

    def test_verify_receipts_default_uses_resolved_root(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "data").mkdir()
            found = root / "data" / "receipt-x.json"
            found.write_text("{}", encoding="utf-8")
            with mock.patch("baseevidence.cli._data_root", return_value=root), \
                    mock.patch("baseevidence.cli.verify_receipts", return_value={"failures": [], "receipts": []}) as verify, \
                    redirect_stdout(io.StringIO()):
                self.assertEqual(main(["verify-receipts"]), 0)
            self.assertEqual(verify.call_args.args[0], [found])


def _paged(out):
    return [out / "rows.jsonl", out / "raw" / "pages.jsonl.gz", *sorted(out.glob("receipt*.json"))]


if __name__ == "__main__":
    unittest.main()
