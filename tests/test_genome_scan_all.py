import contextlib
import gzip
import hashlib
import importlib.util
import io
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT = REPO_ROOT / "scripts" / "genome_scan_all.py"
SPEC = importlib.util.spec_from_file_location("genome_scan_all", SCRIPT)
assert SPEC and SPEC.loader
driver = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(driver)

GUIDE = "TGACTGAAGGGCATGTGTTC"
OTHER = "ACGTACGTACGTACGTACGT"


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write_fasta(path: Path, records: list[tuple[str, str]]) -> None:
    text = "".join(f">{name}\n{sequence}\n" for name, sequence in records)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(gzip.compress(text.encode("utf-8")))


def _receipt(path: Path, name: str, source_url: str, digest: str) -> None:
    payload = {
        "kind": "dataset",
        "fetch": "url_file",
        "dataset": name,
        "source_url": source_url,
        "queries": [source_url],
        "retrieved_utc": datetime(2026, 12, 11, tzinfo=timezone.utc).isoformat(),
        "row_count": 1,
        "bytes": 123,
        "rows_sha256": digest,
        "raw_path": f"raw/{name}.fa.gz",
        "raw_sha256": digest,
        "scope": "tiny fixture",
        "limits": "tiny fixture",
    }
    path.write_text(json.dumps(payload), encoding="utf-8")


class GenomeScanAllChecks(unittest.TestCase):
    def setUp(self):
        self._temp = tempfile.TemporaryDirectory()
        self.addCleanup(self._temp.cleanup)
        self.root = Path(self._temp.name)
        self.fasta_dir = self.root / "pinned" / "raw"
        self.fasta_dir.mkdir(parents=True)
        self.receipt_dir = self.root / "pinned"
        self.out = self.root / "out"
        self.cache = self.root / "cache"
        self.hashes = self.root / "hashes.json"
        self.hashes_by_name = {}
        for chrom in ("chr1", "chr2"):
            _write_fasta(
                self.fasta_dir / f"{chrom}.fa.gz",
                [(f"{chrom}_a", "AAAACCCC" + GUIDE + "AGG" + "TTTTGGGG"), (f"{chrom}_b", "GGGGTTTT" + GUIDE + "TGG" + "CCCCAAAA")],
            )
            digest = _digest(self.fasta_dir / f"{chrom}.fa.gz")
            self.hashes_by_name[f"{chrom}.fa.gz"] = digest
            _receipt(
                self.receipt_dir / f"receipt-{chrom}.json",
                chrom,
                f"https://example.test/{chrom}.fa.gz",
                digest,
            )
        self.hashes.write_text(json.dumps(self.hashes_by_name), encoding="utf-8")

    def _argv(self, *extra: str) -> list[str]:
        return [
            "--fasta-dir", str(self.fasta_dir),
            "--out-dir", str(self.out),
            "--cache-dir", str(self.cache),
            "--expected-hashes", str(self.hashes),
            "--receipt", str(self.receipt_dir / "receipt-chr1.json"),
            "--receipt", str(self.receipt_dir / "receipt-chr2.json"),
            "--chromosomes", "chr1", "chr2",
            "--block-size", "64",
            "--min-free-gb", "0",
            *extra,
        ]

    def _run(self, *extra: str) -> tuple[int, str, str]:
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = driver.main(self._argv(*extra))
        return code, stdout.getvalue(), stderr.getvalue()

    def _report(self, chrom: str) -> Path:
        return self.out / f"report-{chrom}.json"

    def test_success_scans_both_and_writes_aggregate(self):
        code, stdout, _ = self._run()
        self.assertEqual(code, 0)
        self.assertEqual(stdout.count("PROGRESS "), 2)
        self.assertTrue(self._report("chr1").is_file())
        self.assertTrue(self._report("chr2").is_file())
        aggregate = json.loads((self.out / "aggregate.json").read_text(encoding="utf-8"))
        self.assertEqual(aggregate["totals"]["total_hits"], 4)
        self.assertEqual(aggregate["totals"]["chromosomes_completed"], 2)
        self.assertEqual(len(aggregate["source_manifest_sha256"]), 2)
        self.assertFalse(list(self.cache.glob("*.sqlite")))
        self.assertTrue((self.out / "per-chromosome.log").is_file())
        self.assertTrue((self.out / "aggregate.md").is_file())
        report = json.loads(self._report("chr1").read_text(encoding="utf-8"))
        self.assertEqual(report["source_file_sha256"], self.hashes_by_name["chr1.fa.gz"])
        self.assertEqual(report["source_url"], "https://example.test/chr1.fa.gz")
        self.assertFalse(report["cache_retained"])
        self.assertEqual(report["driver"], {
            "pam_pattern": driver.PAM,
            "max_mismatches": driver.MAX_MISMATCHES,
            "score_model": driver.SCORE_MODEL,
            "seed_length": driver.SEED_LENGTH,
            "index_verified": True,
        })
        self.assertFalse((self.out / driver.LOCK_NAME).exists())

    def test_resume_skips_finished_chromosome(self):
        self.assertEqual(self._run()[0], 0)
        finished = self._report("chr1").read_bytes()
        self._report("chr2").unlink()
        real_build = driver.build_index
        with mock.patch.object(driver, "build_index", wraps=real_build) as build:
            code, _, _ = self._run("--resume")
            self.assertEqual(build.call_count, 1)
        self.assertEqual(code, 0)
        self.assertEqual(self._report("chr1").read_bytes(), finished)
        aggregate = json.loads((self.out / "aggregate.json").read_text(encoding="utf-8"))
        self.assertEqual(aggregate["per_chromosome"]["chr1"]["status"], "skipped")

    def test_resume_rescans_empty_report(self):
        self.assertEqual(self._run()[0], 0)
        self._report("chr2").write_bytes(b"")
        code, _, _ = self._run("--resume")
        self.assertEqual(code, 0)
        self.assertGreater(self._report("chr2").stat().st_size, 0)

    def test_hash_mismatch_fails_before_build(self):
        self.hashes_by_name["chr2.fa.gz"] = "0" * 64
        self.hashes.write_text(json.dumps(self.hashes_by_name), encoding="utf-8")
        with mock.patch.object(driver, "build_index") as build:
            code, _, stderr = self._run()
            self.assertEqual(build.call_count, 0)
        self.assertEqual(code, 1)
        self.assertIn("SHA-256 mismatch", stderr)

    def test_wrong_protospacer_on_existing_report_fails(self):
        self.assertEqual(self._run()[0], 0)
        self._report("chr2").unlink()
        report = json.loads(self._report("chr1").read_text(encoding="utf-8"))
        report["protospacer"] = OTHER
        self._report("chr1").write_text(json.dumps(report), encoding="utf-8")
        code, _, stderr = self._run("--resume")
        self.assertEqual(code, 1)
        self.assertIn("protospacer", stderr)

    def _rewrite_source(self, chrom: str) -> None:
        path = self.fasta_dir / f"{chrom}.fa.gz"
        _write_fasta(path, [(f"{chrom}_a", "AAAACCCC" + GUIDE + "AGG" + "TTTTGGGG")])
        digest = _digest(path)
        self.hashes_by_name[f"{chrom}.fa.gz"] = digest
        self.hashes.write_text(json.dumps(self.hashes_by_name), encoding="utf-8")
        _receipt(self.receipt_dir / f"receipt-{chrom}.json", chrom, f"https://example.test/{chrom}.fa.gz", digest)

    def test_resume_detects_changed_raw_source_hash(self):
        self.assertEqual(self._run()[0], 0)
        finished = self._report("chr1").read_bytes()
        self._rewrite_source("chr1")
        code, _, stderr = self._run("--resume")
        self.assertEqual(code, 1)
        self.assertIn("source_file_sha256", stderr)
        self.assertIn("does not match", stderr)
        self.assertEqual(self._report("chr1").read_bytes(), finished)
        aggregate = json.loads((self.out / "aggregate.json").read_text(encoding="utf-8"))
        self.assertIn("source_file_sha256", aggregate["failures"]["chr1"])
        self.assertEqual(aggregate["per_chromosome"]["chr2"]["status"], "skipped")

    def test_resume_detects_changed_max_mismatches(self):
        self.assertEqual(self._run()[0], 0)
        finished = self._report("chr1").read_bytes()
        with mock.patch.object(driver, "MAX_MISMATCHES", driver.MAX_MISMATCHES + 1):
            code, _, stderr = self._run("--resume")
        self.assertEqual(code, 1)
        self.assertIn("driver.max_mismatches", stderr)
        self.assertEqual(self._report("chr1").read_bytes(), finished)

    def test_resume_rejects_wrong_schema_report(self):
        self.assertEqual(self._run()[0], 0)
        self._report("chr1").write_text(json.dumps({"schema_id": "wrong/1"}), encoding="utf-8")
        code, _, stderr = self._run("--resume")
        self.assertEqual(code, 1)
        self.assertIn("wrong schema", stderr)
        aggregate = json.loads((self.out / "aggregate.json").read_text(encoding="utf-8"))
        self.assertEqual(aggregate["totals"]["chromosomes_failed"], 1)
        self.assertIn("wrong schema", aggregate["failures"]["chr1"])

    def test_failure_continues_and_first_chromosome_still_scans(self):
        self.assertEqual(self._run()[0], 0)
        self._report("chr1").unlink()
        self._report("chr2").write_text("{not json", encoding="utf-8")
        code, stdout, stderr = self._run("--resume")
        self.assertEqual(code, 1)
        self.assertIn("not valid JSON", stderr)
        self.assertTrue(self._report("chr1").is_file())
        aggregate = json.loads((self.out / "aggregate.json").read_text(encoding="utf-8"))
        self.assertEqual(aggregate["per_chromosome"]["chr1"]["status"], "scanned")
        self.assertIn("chr2", aggregate["failures"])
        self.assertIn("failed |", (self.out / "aggregate.md").read_text(encoding="utf-8"))

    def test_lockfile_refuses_concurrent_run_and_is_removed(self):
        self.out.mkdir(parents=True)
        lock = self.out / driver.LOCK_NAME
        lock.write_text("1234", encoding="utf-8")
        code, _, stderr = self._run()
        self.assertEqual(code, 1)
        self.assertIn("lock", stderr)
        self.assertFalse(self._report("chr1").exists())
        lock.unlink()
        self.assertEqual(self._run()[0], 0)
        self.assertFalse(lock.exists())

    def test_disk_guard_uses_cache_filesystem_when_smaller(self):
        real = driver._free_bytes
        with mock.patch.object(driver, "_free_bytes", side_effect=lambda path: 100 if Path(path) == self.cache else real(path)):
            code, _, stderr = self._run("--min-free-gb", "0.0000002")
        self.assertEqual(code, 1)
        self.assertIn("free disk", stderr)

    def test_subset_aggregate_scope_and_escaped_pipe(self):
        entry = {"status": "scanned", "report_sha256": "0" * 64, "wall_seconds": 1.0, "hits": 0,
                 "exact_hits": 0, "counts_by_risk_tier": {}, "indexed_sites": 1, "reference_bases": 10}
        aggregate = driver.build_aggregate(
            guide=GUIDE, manifest_hashes={}, per_chromosome={"chrM": entry}, hits=[], failures={"chr1": "bad|thing"}, chromosomes=["chrM"]
        )
        self.assertEqual(aggregate["scope"], "chromosome_subset_substitution_scan_chrM")
        self.assertEqual(aggregate["chromosomes_expected"], ["chrM"])
        markdown = driver._aggregate_markdown(aggregate)
        self.assertIn("subset: chrM", markdown)
        self.assertNotIn("Whole-genome", markdown)
        self.assertIn("bad\\|thing", markdown)

    def test_aggregate_hits_sort_by_mismatches_then_chromosome(self):
        def hit(chrom: str, mismatches: int, start: int) -> tuple[str, dict]:
            return chrom, {
                "total_mismatches": mismatches,
                "forward_span": [start, start + 19],
                "strand": "+",
            }

        hits = [hit("chr2", 4, 50), hit("chr1", 0, 10), hit("chr2", 0, 20), hit("chr1", 4, 5)]
        per_chromosome = {
            chrom: {"status": "scanned", "report_sha256": "0" * 64, "wall_seconds": 1.0, "hits": 2,
                    "exact_hits": 0, "counts_by_risk_tier": {}, "indexed_sites": 1, "reference_bases": 10}
            for chrom in ("chr1", "chr2")
        }
        aggregate = driver.build_aggregate(guide=GUIDE, manifest_hashes={}, per_chromosome=per_chromosome, hits=hits, failures={})
        order = [(entry["chromosome"], entry["total_mismatches"]) for entry in aggregate["hits"]]
        self.assertEqual(order, [("chr1", 0), ("chr2", 0), ("chr1", 4), ("chr2", 4)])

    def test_disk_threshold_refusal(self):
        code, _, stderr = self._run("--min-free-gb", "100000000")
        self.assertEqual(code, 1)
        self.assertIn("free disk", stderr)
        self.assertFalse(self.out.exists())


if __name__ == "__main__":
    unittest.main()
