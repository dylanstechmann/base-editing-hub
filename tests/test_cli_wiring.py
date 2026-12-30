import io
import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from baseevidence import atomic_io
from baseevidence import cli as cli_module
from baseevidence.cli import _data_root, main

REPO_ROOT = Path(__file__).resolve().parents[1]


def receipt(name="be-datahive"):
    return {"kind": "dataset", "dataset": name, "row_count": 1}


class NativeOutputPublicationRegressionMixin:
    native_command = ""
    native_dataset = Path()
    native_temporary_prefix = ""

    def run_native_command(self, target):
        raw_stdout = io.BytesIO()
        stdout = io.TextIOWrapper(raw_stdout, encoding="utf-8")
        stderr = io.StringIO()
        try:
            with mock.patch.object(cli_module.sys, "stdout", stdout), \
                    mock.patch.object(cli_module.sys, "stderr", stderr):
                try:
                    main([self.native_command, "--dataset", str(self.native_dataset), "--out", str(target)])
                except SystemExit as error:
                    code = error.code
                else:
                    code = 0
        finally:
            stdout.flush()
        return code, raw_stdout.getvalue(), stderr.getvalue()

    def _assert_no_temp_artifacts(self, root, target):
        prefixes = tuple(
            prefix
            for prefix in (self.native_temporary_prefix, f".{target.name}.tmp-")
            if prefix
        )
        self.assertFalse(any(item.name.startswith(prefixes) for item in root.iterdir()))

    def test_cli_post_link_revalidation_failure_removes_only_published_inode(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "revalidation-failure.json"
            real_pass = cli_module._native_verification_pass
            calls = {"n": 0}

            def corrupting_pass(*args, **kwargs):
                result = real_pass(*args, **kwargs)
                calls["n"] += 1
                if calls["n"] == 1:
                    target.write_bytes(b"SYNTHETIC TEST-ONLY post-link corruption")
                return result

            with mock.patch.object(cli_module, "_native_verification_pass", side_effect=corrupting_pass):
                code, stdout, stderr = self.run_native_command(target)
            self.assertEqual(2, code)
            self.assertEqual(b"", stdout)
            self.assertNotIn("Traceback", stderr)
            self.assertFalse(target.exists())
            self._assert_no_temp_artifacts(root, target)

    def test_cli_post_link_fsync_failure_removes_only_published_inode(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "fsync-failure.json"
            real_fsync = cli_module.os.fsync

            def failing_parent_fsync(fd):
                if stat.S_ISDIR(cli_module.os.fstat(fd).st_mode):
                    raise OSError("SYNTHETIC TEST-ONLY parent fsync failure")
                return real_fsync(fd)

            with mock.patch.object(cli_module.os, "fsync", side_effect=failing_parent_fsync):
                code, stdout, stderr = self.run_native_command(target)
            self.assertEqual(2, code)
            self.assertEqual(b"", stdout)
            self.assertNotIn("Traceback", stderr)
            self.assertFalse(target.exists())
            self._assert_no_temp_artifacts(root, target)

    def test_cli_post_link_revalidation_failure_preserves_racing_replacement(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "racer-replacement.json"
            winner = b"SYNTHETIC TEST-ONLY racer replacement after link"
            real_pass = cli_module._native_verification_pass
            calls = {"n": 0}

            def racing_pass(*args, **kwargs):
                result = real_pass(*args, **kwargs)
                calls["n"] += 1
                if calls["n"] == 1:
                    target.unlink()
                    target.write_bytes(winner)
                return result

            with mock.patch.object(cli_module, "_native_verification_pass", side_effect=racing_pass):
                code, stdout, stderr = self.run_native_command(target)
            self.assertEqual(2, code)
            self.assertEqual(b"", stdout)
            self.assertNotIn("Traceback", stderr)
            self.assertEqual(winner, target.read_bytes())
            self._assert_no_temp_artifacts(root, target)

    def test_cli_pre_existing_destination_is_preserved(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "existing.json"
            sentinel = b"SYNTHETIC TEST-ONLY existing output sentinel"
            target.write_bytes(sentinel)
            code, stdout, stderr = self.run_native_command(target)
            self.assertEqual(2, code)
            self.assertEqual(b"", stdout)
            self.assertNotIn("Traceback", stderr)
            self.assertIn("append-only", stderr)
            self.assertEqual(sentinel, target.read_bytes())
            self._assert_no_temp_artifacts(root, target)

    def test_cli_link_race_preserves_racing_destination(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "raced.json"
            winner = b"SYNTHETIC TEST-ONLY concurrent race winner"
            real_write = cli_module._write_exclusive

            def racing_write(path, data):
                real_write(path, data)
                target.write_bytes(winner)

            with mock.patch.object(cli_module, "_write_exclusive", side_effect=racing_write):
                code, stdout, stderr = self.run_native_command(target)
            self.assertEqual(2, code)
            self.assertEqual(b"", stdout)
            self.assertNotIn("Traceback", stderr)
            self.assertIn("append-only", stderr)
            self.assertEqual(winner, target.read_bytes())
            self._assert_no_temp_artifacts(root, target)

    def test_cli_broken_pipe_stdout_preserves_published_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target = root / "broken-pipe.json"
            broken = mock.Mock()
            broken.buffer.write.side_effect = BrokenPipeError("TEST closed pipe")
            stderr = io.StringIO()
            with mock.patch.object(cli_module.sys, "stdout", broken), \
                    mock.patch.object(cli_module.sys, "stderr", stderr), \
                    self.assertRaises(SystemExit) as caught:
                main([self.native_command, "--dataset", str(self.native_dataset), "--out", str(target)])
            self.assertEqual(2, caught.exception.code)
            self.assertTrue(target.is_file())
            self.assertGreater(target.stat().st_size, 0)
            self.assertNotIn("Traceback", stderr.getvalue())
            self._assert_no_temp_artifacts(root, target)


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


class AtomicIOPublicationAndCLIErgonomicsTests(unittest.TestCase):
    def test_write_exclusive_atomic_fallback_without_dir_fd_and_non_hardlink_fs(self):
        payload = b'{"ok":true}\n'
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            target_no_dir_fd = root / "no-dir-fd.json"
            with mock.patch.object(atomic_io.os, "supports_dir_fd", set()):
                atomic_io.write_exclusive_atomic(target_no_dir_fd, payload, revalidate=True)
            self.assertEqual(target_no_dir_fd.read_bytes(), payload)
            self.assertEqual([item.name for item in root.iterdir()], ["no-dir-fd.json"])

            import errno
            for err_no in (errno.EOPNOTSUPP, errno.EPERM):
                with self.subTest(err_no=err_no):
                    target = root / f"no-hardlink-{err_no}.json"
                    with mock.patch.object(
                        atomic_io.os,
                        "link",
                        side_effect=OSError(err_no, "hardlink unsupported"),
                    ):
                        atomic_io.write_exclusive_atomic(target, payload, revalidate=True)
                    self.assertEqual(target.read_bytes(), payload)
                    self.assertFalse(
                        any(item.name.startswith(f".{target.name}.tmp-") for item in root.iterdir())
                    )

    def test_write_stdout_bytes_propagates_broken_pipe_and_supports_stringio(self):
        broken = mock.Mock()
        broken.buffer.write.side_effect = BrokenPipeError("broken")
        with mock.patch.object(atomic_io.sys, "stdout", broken):
            with self.assertRaises(BrokenPipeError):
                atomic_io.write_stdout_bytes(b"hello\n")

        buf = io.StringIO()
        with redirect_stdout(buf):
            atomic_io.write_stdout_bytes("café\n".encode("utf-8"))
        self.assertEqual(buf.getvalue(), "café\n")

    def test_cli_version_lazy_imports_and_clean_runtime_errors(self):
        version_probe = (
            "import sys; from baseevidence.cli import main\n"
            "try:\n    main(['--version'])\n"
            "except SystemExit:\n    pass\n"
            "mods = sorted(m for m in sys.modules if m == 'baseevidence' or m.startswith('baseevidence.'))\n"
            "print(len(mods)); print(','.join(mods))"
        )
        res = subprocess.run(
            [sys.executable, "-B", "-c", version_probe],
            cwd=REPO_ROOT,
            env=dict(os.environ, PYTHONPATH=str(REPO_ROOT / "src")),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(res.returncode, 0, res.stderr)
        ver_mod_count = int(res.stdout.strip().splitlines()[1])
        self.assertLessEqual(ver_mod_count, 10, res.stdout)

        count_probe = (
            "import sys; from baseevidence.cli import main; "
            "main(['change-class', 'A', 'G', '--coordinate-system', 'reference_forward_strand']); "
            "mods = sorted(m for m in sys.modules if m == 'baseevidence' or m.startswith('baseevidence.')); "
            "print(len(mods)); print(','.join(mods))"
        )
        res2 = subprocess.run(
            [sys.executable, "-B", "-c", count_probe],
            cwd=REPO_ROOT,
            env=dict(os.environ, PYTHONPATH=str(REPO_ROOT / "src")),
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(res2.returncode, 0, res2.stderr)
        mod_count = int(res2.stdout.strip().splitlines()[1])
        self.assertLessEqual(mod_count, 10, res2.stdout)

        with tempfile.TemporaryDirectory() as directory:
            bad_json = Path(directory) / "bad.json"
            bad_json.write_text("{bad", encoding="utf-8")
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as stderr, self.assertRaises(SystemExit) as caught:
                main(["assess-delivery-coverage-evidence", "--dataset", str(bad_json)])
            self.assertEqual(caught.exception.code, 2)
            err_text = stderr.getvalue()
            self.assertIn("error:", err_text)
            self.assertNotIn("usage:", err_text)
            self.assertNotIn("simulate-clonal-dynamics", err_text)

    def test_cli_quiet_and_summary_flags(self):
        demo = REPO_ROOT / "examples" / "delivery_cell_coverage_empirical_demo.json"
        with tempfile.TemporaryDirectory() as directory:
            out_quiet = Path(directory) / "quiet.json"
            out_summary = Path(directory) / "summary.json"
            with redirect_stdout(io.StringIO()) as stdout_q:
                self.assertEqual(
                    main(["assess-delivery-coverage-evidence", "--dataset", str(demo), "--out", str(out_quiet), "--quiet"]),
                    0,
                )
            self.assertEqual(stdout_q.getvalue(), "")
            self.assertTrue(out_quiet.is_file())

            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()) as stderr_q, self.assertRaises(SystemExit) as caught:
                main(["assess-delivery-coverage-evidence", "--dataset", str(demo), "--quiet"])
            self.assertEqual(caught.exception.code, 2)
            self.assertIn("--quiet requires --out", stderr_q.getvalue())

            with redirect_stdout(io.StringIO()) as stdout_s:
                self.assertEqual(
                    main(["assess-delivery-coverage-evidence", "--dataset", str(demo), "--out", str(out_summary), "--summary"]),
                    0,
                )
            summary = json.loads(stdout_s.getvalue())
            self.assertEqual(summary["out"], str(out_summary))
            self.assertEqual(summary["maximum_positive_claim"], "none")
            self.assertEqual(out_summary.read_bytes(), out_quiet.read_bytes())

    def test_wave26_to_29_commands_succeed_under_stringio_redirect(self):
        demos = (
            ("assess-regenerative-repair-evidence", "regenerative_repair_empirical_demo.json"),
            ("assess-combination-interaction-evidence", "combination_interaction_empirical_demo.json"),
            ("assess-genomic-instability-oncogenic-evidence", "genomic_instability_oncogenic_empirical_demo.json"),
            ("assess-delivery-coverage-evidence", "delivery_cell_coverage_empirical_demo.json"),
        )
        for cmd, filename in demos:
            with self.subTest(cmd=cmd):
                buf = io.StringIO()
                with redirect_stdout(buf):
                    self.assertEqual(main([cmd, "--dataset", str(REPO_ROOT / "examples" / filename)]), 0)
                parsed = json.loads(buf.getvalue())
                self.assertIn("schema_id", parsed)


if __name__ == "__main__":
    unittest.main()
