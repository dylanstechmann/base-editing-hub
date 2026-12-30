import contextlib
import hashlib
import importlib.util
import io
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "scripts" / "colab_dispatch.py"
SPEC = importlib.util.spec_from_file_location("colab_dispatch", SCRIPT)
assert SPEC and SPEC.loader
dispatch = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(dispatch)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class ColabDispatchTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.notebook = self.root / "burst.ipynb"
        self.notebook.write_text(json.dumps(dispatch.template_notebook()), encoding="utf-8")
        self.asset = self.root / "loci.fa"
        self.asset.write_bytes(b">chr21\nACGT\n")
        self.out = self.root / "receipts.jsonl"
        patcher = mock.patch.object(dispatch.shutil, "which", return_value=None)
        patcher.start()
        self.addCleanup(patcher.stop)

    def tearDown(self):
        self.tmp.cleanup()

    def run_cli(self, *extra: str) -> tuple[int, str, str]:
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            try:
                code = dispatch.main(
                    [
                        "--notebook", str(self.notebook),
                        "--assets", str(self.asset),
                        "--backend", "session",
                        "--gpu", "T4",
                        "--out", str(self.out),
                        *extra,
                    ]
                )
            except SystemExit as exc:
                code = exc.code
        return code, stdout.getvalue(), stderr.getvalue()

    def records(self) -> list[dict]:
        return [json.loads(line) for line in self.out.read_text(encoding="utf-8").splitlines()]

    def test_receipt_fields_and_hashes(self):
        code, stdout, stderr = self.run_cli()
        self.assertEqual(code, 0, stderr)
        self.assertEqual(len(self.records()), 1)
        record = self.records()[0]
        self.assertEqual(record["schema_id"], dispatch.SCHEMA_ID)
        self.assertEqual(record["notebook"], {"path": str(self.notebook), "sha256": sha256(self.notebook)})
        self.assertEqual(record["assets"], [{"path": str(self.asset), "sha256": sha256(self.asset)}])
        self.assertEqual(record["backend"], "session")
        self.assertEqual(record["requested_gpu"], "T4")
        self.assertIsNone(record["runtime_observed"])
        self.assertEqual(record["result_sha256"], {})
        self.assertRegex(record["dispatched_utc"], r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
        self.assertEqual(record["dispatch_status"], "planned")
        self.assertIn("record-only", record["dispatch_detail"])
        joined = " ".join(record["limits"])
        for fragment in ("no guaranteed machine type", "untrusted", "Secrets"):
            self.assertIn(fragment, joined)
        self.assertIn("planned", stdout)

    def test_appends_and_refuses_non_jsonl(self):
        self.assertEqual(self.run_cli()[0], 0)
        self.assertEqual(self.run_cli("--gpu", "CPU only", "--gpu", "CPU only")[0], 0)
        self.assertEqual(len(self.records()), 2)
        before = self.out.read_text(encoding="utf-8")
        self.out.write_text(before + "not json\n", encoding="utf-8")
        corrupt = self.out.read_text(encoding="utf-8")
        code, _stdout, stderr = self.run_cli()
        self.assertEqual(code, 2)
        self.assertIn("append refusal", stderr)
        self.assertEqual(self.out.read_text(encoding="utf-8"), corrupt)

    def test_refuses_duplicate_key_existing_line(self):
        self.out.write_text('{"dispatch_status": "planned", "dispatch_status": "observed"}\n', encoding="utf-8")
        before = self.out.read_bytes()
        code, _stdout, stderr = self.run_cli()
        self.assertEqual(code, 2)
        self.assertIn("append refusal", stderr)
        self.assertIn("Duplicate JSON key", stderr)
        self.assertEqual(self.out.read_bytes(), before)

    def test_bare_record_only_stays_planned(self):
        code, _stdout, stderr = self.run_cli()
        self.assertEqual(code, 0, stderr)
        self.assertEqual(self.records()[0]["dispatch_status"], "planned")

    def test_runtime_observed_marks_observed(self):
        code, _stdout, stderr = self.run_cli("--runtime-observed", "T4 runtime")
        self.assertEqual(code, 0, stderr)
        record = self.records()[0]
        self.assertEqual(record["dispatch_status"], "observed")
        self.assertEqual(record["runtime_observed"], "T4 runtime")
        self.assertIn("actual run", record["dispatch_detail"])

    def test_result_alone_marks_observed(self):
        result = self.root / "scan.tsv"
        result.write_bytes(b"chr21\t1\t2\n")
        code, _stdout, stderr = self.run_cli("--result", str(result))
        self.assertEqual(code, 0, stderr)
        record = self.records()[0]
        self.assertEqual(record["dispatch_status"], "observed")
        self.assertIn("1 result file(s)", record["dispatch_detail"])

    def test_appends_after_file_lacking_trailing_newline(self):
        self.assertEqual(self.run_cli()[0], 0)
        self.out.write_text(self.out.read_text(encoding="utf-8").rstrip("\n"), encoding="utf-8")
        self.assertEqual(self.run_cli()[0], 0)
        self.assertEqual(len(self.records()), 2)

    def test_missing_trailing_newline_keeps_existing_bytes_as_prefix(self):
        original = b'{"schema_id": "existing", "dispatch_status": "planned"}'
        self.out.write_bytes(original)
        self.assertEqual(self.run_cli()[0], 0)
        after_first = self.out.read_bytes()
        self.assertTrue(after_first.startswith(original))
        self.assertEqual(after_first[len(original):len(original) + 1], b"\n")
        self.assertEqual(self.run_cli()[0], 0)
        after_second = self.out.read_bytes()
        self.assertTrue(after_second.startswith(after_first))
        records = self.records()
        self.assertEqual(len(records), 3)
        self.assertEqual(records[0]["schema_id"], "existing")
        for record in records[1:]:
            self.assertEqual(record["schema_id"], dispatch.SCHEMA_ID)

    def test_three_appends_to_empty_locked_file_keep_lines_intact(self):
        self.assertEqual(self.run_cli()[0], 0)
        self.assertEqual(self.run_cli()[0], 0)
        self.assertEqual(self.run_cli()[0], 0)
        self.assertEqual(len(self.records()), 3)
        self.assertTrue(self.out.read_bytes().endswith(b"\n"))

    def test_result_files_are_hashed(self):
        result = self.root / "scan.tsv"
        result.write_bytes(b"chrom\tstart\tend\nchr21\t1\t2\n")
        code, _stdout, stderr = self.run_cli("--result", str(result), "--runtime-observed", "T4 runtime")
        self.assertEqual(code, 0, stderr)
        record = self.records()[0]
        self.assertEqual(record["result_sha256"], {str(result): sha256(result)})
        self.assertEqual(record["runtime_observed"], "T4 runtime")
        self.assertEqual(record["dispatch_status"], "observed")

    def test_missing_result_is_an_error(self):
        code, _stdout, stderr = self.run_cli("--result", str(self.root / "absent.tsv"))
        self.assertEqual(code, 2)
        self.assertIn("result not found", stderr)
        self.assertFalse(self.out.exists())

    def test_execute_without_tools_stays_planned(self):
        code, _stdout, _stderr = self.run_cli("--execute")
        self.assertEqual(code, 0)
        record = self.records()[0]
        self.assertEqual(record["dispatch_status"], "tool_unavailable")
        self.assertIsNone(record["runtime_observed"])

    def test_execute_with_fake_tool_probe(self):
        completed = subprocess.CompletedProcess(args=["uvx"], returncode=0, stdout="ok", stderr="")
        with mock.patch.object(dispatch.shutil, "which", return_value="/usr/bin/uvx"), mock.patch.object(
            dispatch.subprocess, "run", return_value=completed
        ) as run:
            code, _stdout, _stderr = self.run_cli("--execute", "--backend", "runtime")
        self.assertEqual(code, 0)
        self.assertEqual(self.records()[0]["dispatch_status"], "tool_ready")
        invoked = run.call_args.args[0]
        self.assertIn(dispatch.COLAB_MCP_SHA, " ".join(invoked))

    def test_execute_with_evidence_prefers_observed(self):
        completed = subprocess.CompletedProcess(args=["uvx"], returncode=0, stdout="ok", stderr="")
        result = self.root / "scan.tsv"
        result.write_bytes(b"chr21\t1\t2\n")
        with mock.patch.object(dispatch.shutil, "which", return_value="/usr/bin/uvx"), mock.patch.object(
            dispatch.subprocess, "run", return_value=completed
        ):
            code, _stdout, _stderr = self.run_cli("--execute", "--result", str(result))
        self.assertEqual(code, 0)
        self.assertEqual(self.records()[0]["dispatch_status"], "observed")

    def test_enterprise_probe_uses_gcloud(self):
        code, _stdout, _stderr = self.run_cli("--execute", "--backend", "enterprise")
        self.assertEqual(code, 0)
        self.assertEqual(self.records()[0]["dispatch_status"], "tool_unavailable")
        self.assertEqual(self.records()[0]["backend"], "enterprise")

    def test_unknown_backend_and_missing_notebook(self):
        code, _stdout, _stderr = self.run_cli("--backend", "bogus")
        self.assertEqual(code, 2)
        code, _stdout, stderr = self.run_cli("--notebook", str(self.root / "absent.ipynb"))
        self.assertEqual(code, 2)
        self.assertIn("notebook not found", stderr)

    def test_print_template_is_minimal_valid_notebook(self):
        stdout = io.StringIO()
        with contextlib.redirect_stdout(stdout):
            self.assertEqual(dispatch.main(["--print-template"]), 0)
        notebook = json.loads(stdout.getvalue())
        self.assertEqual(notebook["nbformat"], 4)
        self.assertEqual(len(notebook["cells"]), 1)
        self.assertEqual(notebook["cells"][0]["cell_type"], "code")

    def test_committed_template_matches_print_output(self):
        template = REPO_ROOT / "docs" / "template.ipynb"
        self.assertTrue(template.is_file())
        self.assertEqual(template.read_text(encoding="utf-8"), json.dumps(dispatch.template_notebook(), indent=2) + "\n")
        self.assertIn(template, dispatch.find_templates())

    def test_find_templates_prefers_notebooks_dir(self):
        docs = self.root / "docs"
        docs.mkdir()
        (docs / "kept.ipynb").write_text("{}", encoding="utf-8")
        self.assertEqual(dispatch.find_templates(self.root), [docs / "kept.ipynb"])
        notebooks = self.root / "notebooks"
        notebooks.mkdir()
        (notebooks / "primary.ipynb").write_text("{}", encoding="utf-8")
        self.assertEqual(dispatch.find_templates(self.root), [notebooks / "primary.ipynb", docs / "kept.ipynb"])


if __name__ == "__main__":
    unittest.main()
