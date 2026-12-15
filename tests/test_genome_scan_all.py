import contextlib
import gzip
import hashlib
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from concurrent.futures import Future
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


def _acgt(length: int) -> str:
    alphabet = "ACGT"
    blocks = []
    counter = 0
    while sum(len(block) for block in blocks) < length:
        digest = hashlib.sha256(f"{length}:{counter}".encode()).digest()
        blocks.append("".join(alphabet[byte % 4] for byte in digest))
        counter += 1
    return "".join(blocks)[:length]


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


_SUBMIT_ORDER: list[str] = []


class _RecordingExecutor(driver.ProcessPoolExecutor):
    def submit(self, fn, payload):
        _SUBMIT_ORDER.append(payload["chromosome"])
        return super().submit(fn, payload)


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
            "--receipt", str(self.receipt_dir),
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

    def _add_chromosome(self, chrom: str, repeat: int = 0) -> None:
        records = [
            (f"{chrom}_a", "AAAACCCC" + GUIDE + "AGG" + "TTTTGGGG"),
            (f"{chrom}_b", "GGGGTTTT" + GUIDE + "TGG" + "CCCCAAAA"),
        ]
        if repeat:
            records.append((f"{chrom}_pad", _acgt(repeat)))
        path = self.fasta_dir / f"{chrom}.fa.gz"
        _write_fasta(path, records)
        digest = _digest(path)
        self.hashes_by_name[f"{chrom}.fa.gz"] = digest
        self.hashes.write_text(json.dumps(self.hashes_by_name), encoding="utf-8")
        _receipt(self.receipt_dir / f"receipt-{chrom}.json", chrom, f"https://example.test/{chrom}.fa.gz", digest)

    def _run_with_dirs(self, out: Path, cache: Path, *extra: str) -> tuple[int, str, str]:
        stdout, stderr = io.StringIO(), io.StringIO()
        args = self._argv("--out-dir", str(out), "--cache-dir", str(cache), *extra)
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = driver.main(args)
        return code, stdout.getvalue(), stderr.getvalue()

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
        self.assertFalse((self.out / ".aggregate.md.tmp").exists())
        self.assertFalse((self.out / ".aggregate.json.tmp").exists())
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
        markdown = (self.out / "aggregate.md").read_text(encoding="utf-8")
        self.assertIn("| chr1 | resumed |", markdown)
        self.assertIn("| chr2 | scanned |", markdown)
        self.assertNotIn("| chr1 | scanned |", markdown)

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

    def test_aggregate_hits_sort_by_mismatches_then_canonical_chromosome(self):
        def hit(chrom: str, mismatches: int, start: int) -> tuple[str, dict]:
            return chrom, {
                "total_mismatches": mismatches,
                "forward_span": [start, start + 19],
                "strand": "+",
            }

        hits = [hit("chr10", 4, 50), hit("chr2", 0, 10), hit("chr10", 0, 20), hit("chr2", 4, 5)]
        per_chromosome = {
            chrom: {"status": "scanned", "report_sha256": "0" * 64, "wall_seconds": 1.0, "hits": 2,
                    "exact_hits": 0, "counts_by_risk_tier": {}, "indexed_sites": 1, "reference_bases": 10}
            for chrom in ("chr10", "chr2")
        }
        aggregate = driver.build_aggregate(guide=GUIDE, manifest_hashes={}, per_chromosome=per_chromosome, hits=hits, failures={"chr10": "x"})
        order = [(entry["chromosome"], entry["total_mismatches"]) for entry in aggregate["hits"]]
        self.assertEqual(order, [("chr2", 0), ("chr10", 0), ("chr2", 4), ("chr10", 4)])
        self.assertEqual(list(aggregate["per_chromosome"]), ["chr2", "chr10"])
        self.assertEqual(list(aggregate["failures"]), ["chr10"])

    def test_cache_path_sanitizes_a_non_alnum_token(self):
        cache = driver._cache_path(self.cache, "chr1", "a-b_c!9")
        self.assertEqual(cache, self.cache / f"chr1.abc9{driver.CACHE_SUFFIX}")

    def test_remove_cache_unlinks_own_token_temps_only(self):
        self.cache.mkdir(parents=True)
        cache = driver._cache_path(self.cache, "chr1", "abc-123")
        temp_prefix = f".{cache.name}."
        own = self.cache / f"{temp_prefix}abc123.own12345.tmp"
        legacy = self.cache / f"{temp_prefix}legacy99.tmp"
        foreign = self.cache / f"{temp_prefix}deadbeef01.frgn2345.tmp"
        sidecar = Path(str(cache) + "-wal")
        for path in (cache, sidecar, own, legacy, foreign):
            path.write_bytes(b"x")
        driver._remove_cache(cache, "abc-123")
        self.assertFalse(cache.exists())
        self.assertFalse(sidecar.exists())
        self.assertFalse(own.exists())
        self.assertTrue(legacy.exists(), "an untokenized legacy temp is left for the age-based sweep")
        self.assertTrue(foreign.exists())

    def test_jobs_two_matches_sequential_results(self):
        baseline_out, baseline_cache = self.root / "out-seq", self.root / "cache-seq"
        self.assertEqual(self._run_with_dirs(baseline_out, baseline_cache)[0], 0)
        parallel_out, parallel_cache = self.root / "out-par", self.root / "cache-par"
        code, stdout, _ = self._run_with_dirs(parallel_out, parallel_cache, "--jobs", "2")
        self.assertEqual(code, 0)
        self.assertEqual(stdout.count("PROGRESS "), 2)
        baseline = json.loads((baseline_out / "aggregate.json").read_text(encoding="utf-8"))
        parallel = json.loads((parallel_out / "aggregate.json").read_text(encoding="utf-8"))
        self.assertEqual(parallel["failures"], {})
        self.assertEqual(parallel["hits"], baseline["hits"])
        self.assertEqual(parallel["totals"]["total_hits"], baseline["totals"]["total_hits"])
        self.assertEqual(parallel["totals"]["indexed_sites"], baseline["totals"]["indexed_sites"])
        for chrom in ("chr1", "chr2"):
            base_report = json.loads((baseline_out / f"report-{chrom}.json").read_text(encoding="utf-8"))
            parallel_report = json.loads((parallel_out / f"report-{chrom}.json").read_text(encoding="utf-8"))
            self.assertEqual(parallel_report["hits"], base_report["hits"])
            self.assertEqual(parallel_report["index"]["indexed_pam_sites"], base_report["index"]["indexed_pam_sites"])
            self.assertEqual(parallel_report["summary"]["counts_by_risk_tier"], base_report["summary"]["counts_by_risk_tier"])

    def test_jobs_two_resume_skips_finished_chromosome(self):
        self.assertEqual(self._run()[0], 0)
        self._report("chr2").unlink()
        builds = self.root / "builds.txt"
        real_build = driver.build_index

        def counting_build(*args, **kwargs):
            with builds.open("a", encoding="utf-8") as handle:
                handle.write("build\n")
            return real_build(*args, **kwargs)

        with mock.patch.object(driver, "build_index", counting_build):
            code, _, _ = self._run("--resume", "--jobs", "2")
        self.assertEqual(code, 0)
        self.assertEqual(len(builds.read_text(encoding="utf-8").splitlines()), 1)
        aggregate = json.loads((self.out / "aggregate.json").read_text(encoding="utf-8"))
        self.assertEqual(aggregate["per_chromosome"]["chr1"]["status"], "skipped")
        self.assertEqual(aggregate["per_chromosome"]["chr2"]["status"], "scanned")

    def _corrupt_source(self, chrom: str) -> None:
        path = self.fasta_dir / f"{chrom}.fa.gz"
        path.write_bytes(b"\x1f\x8b\x08\x00definitely-not-gzip")
        digest = _digest(path)
        self.hashes_by_name[f"{chrom}.fa.gz"] = digest
        self.hashes.write_text(json.dumps(self.hashes_by_name), encoding="utf-8")
        _receipt(self.receipt_dir / f"receipt-{chrom}.json", chrom, f"https://example.test/{chrom}.fa.gz", digest)

    def test_jobs_two_corrupt_chromosome_fails_only_that(self):
        self._corrupt_source("chr2")
        code, _, stderr = self._run("--jobs", "2")
        self.assertEqual(code, 1)
        self.assertIn("chr2", stderr)
        self.assertTrue(self._report("chr1").is_file())
        self.assertFalse(self._report("chr2").exists())
        aggregate = json.loads((self.out / "aggregate.json").read_text(encoding="utf-8"))
        self.assertIn("chr2", aggregate["failures"])
        self.assertEqual(aggregate["per_chromosome"]["chr1"]["status"], "scanned")

    def test_jobs_validation(self):
        parser = driver.build_parser()
        self.assertEqual(parser.parse_args(self._argv("--jobs", "32")).jobs, 32)
        cases = {
            "0": "argument --jobs: must be between 1 and 32, got 0",
            "33": "argument --jobs: must be between 1 and 32, got 33",
            "many": "argument --jobs: must be an integer in 1..32, got 'many'",
        }
        for value, message in cases.items():
            stderr = io.StringIO()
            with self.subTest(value=value), contextlib.redirect_stderr(stderr):
                with self.assertRaises(SystemExit):
                    parser.parse_args(self._argv("--jobs", value))
            self.assertIn(message, stderr.getvalue())

    def test_jobs_two_report_sha_mismatch_becomes_failure(self):
        with mock.patch.object(driver, "_sha256_bytes", return_value="0" * 64):
            code, _, stderr = self._run("--jobs", "2")
        self.assertEqual(code, 1)
        self.assertIn("report SHA-256 mismatch", stderr)
        aggregate = json.loads((self.out / "aggregate.json").read_text(encoding="utf-8"))
        self.assertEqual(aggregate["totals"]["chromosomes_completed"], 0)
        self.assertEqual(sorted(aggregate["failures"]), ["chr1", "chr2"])
        self.assertFalse(self._report("chr1").exists())
        self.assertFalse(self._report("chr2").exists())

    def test_jobs_two_disk_backpressure_still_completes(self):
        calls = []
        free = 5 * driver.GB

        def fake_free(path):
            calls.append(Path(path))
            return free

        with mock.patch.object(driver, "_free_bytes", side_effect=fake_free):
            code, _, stderr = self._run("--jobs", "2", "--min-free-gb", "5")
        self.assertEqual(code, 0, stderr)
        self.assertTrue(self._report("chr1").is_file())
        self.assertTrue(self._report("chr2").is_file())
        self.assertGreater(len(calls), 4)
        self.assertFalse((self.out / driver.LOCK_NAME).exists())

    def test_admission_bounds_in_flight_and_waits_on_low_free_gate(self):
        self.out.mkdir(parents=True, exist_ok=True)
        self.cache.mkdir(parents=True, exist_ok=True)
        chroms = [f"chr{n}" for n in range(1, 8)]
        for chrom in chroms:
            (self.fasta_dir / f"{chrom}.fa.gz").write_bytes(b"x")

        class FakeExecutor:
            max_in_flight = 0
            events: list[tuple[str, str]] = []
            meta: dict[Future, tuple[str, str]] = {}
            live = 0

            def __init__(self, max_workers=None, mp_context=None):
                pass

            def submit(self, _fn, payload):
                chrom = payload["chromosome"]
                body = json.dumps({"hits": [], "summary": {"counts_by_risk_tier": {}}, "index": {"indexed_pam_sites": 1}, "references_scanned": {}}).encode()
                (Path(payload["out_dir"]) / f"report-{chrom}.json").write_bytes(body)
                future = Future()
                FakeExecutor.meta[future] = (chrom, hashlib.sha256(body).hexdigest())
                FakeExecutor.live += 1
                FakeExecutor.max_in_flight = max(FakeExecutor.max_in_flight, FakeExecutor.live)
                FakeExecutor.events.append(("low" if state["low"] else "high", "submit"))
                return future

            def shutdown(self, wait=True, cancel_futures=False):
                pass

        state = {"low": True, "waits_low": 0}
        executor = FakeExecutor

        def fake_free(_path):
            return 5 * driver.GB if state["low"] else 1000 * driver.GB

        def fake_wait(pending, return_when=None):
            futures = list(pending)
            FakeExecutor.max_in_flight = max(FakeExecutor.max_in_flight, len(futures))
            if not futures:
                return set(), set()
            if state["low"]:
                executor.events.append(("low", "wait"))
                targets = futures[:1]
            else:
                executor.events.append(("high", "wait"))
                targets = futures
            for future in targets:
                chrom, sha = executor.meta[future]
                future.set_result({"chromosome": chrom, "ok": True, "report_sha256": sha, "wall_seconds": 0.001})
                FakeExecutor.live -= 1
            return set(targets), set(futures) - set(targets)

        def flip_after_two_low_waits(*_args, **_kwargs):
            state["waits_low"] += 1
            if state["waits_low"] >= 2:
                state["low"] = False
            return fake_wait(*_args, **_kwargs)

        args = mock.Mock(jobs=3, min_free_gb=5, block_size=64, keep_cache=False)
        verified = {f"{chrom}.fa.gz": "0" * 64 for chrom in chroms}
        sources = {f"{chrom}.fa.gz": f"https://example.test/{chrom}.fa.gz" for chrom in chroms}
        per_chromosome: dict = {}
        failures: dict = {}
        with mock.patch.object(driver, "ProcessPoolExecutor", FakeExecutor), \
                mock.patch.object(driver, "_free_bytes", side_effect=fake_free), \
                mock.patch.object(driver, "wait", side_effect=flip_after_two_low_waits):
            driver._run_parallel(
                args=args,
                remaining=list(chroms),
                fasta_dir=self.fasta_dir,
                cache_dir=self.cache,
                out_dir=self.out,
                guide=GUIDE,
                verified=verified,
                sources=sources,
                per_chromosome=per_chromosome,
                hit_pairs=[],
                failures=failures,
                log_path=self.out / "log.jsonl",
            )
        self.assertEqual(failures, {})
        self.assertEqual(len(per_chromosome), len(chroms))
        low_events = [kind for phase, kind in FakeExecutor.events if phase == "low"]
        self.assertGreaterEqual(len(low_events), 2)
        self.assertEqual(low_events[0], "submit")
        for index, kind in enumerate(low_events[1:], 1):
            self.assertEqual(kind, "wait" if index % 2 else "submit", low_events)
        self.assertEqual(FakeExecutor.max_in_flight, 3)
        self.assertGreater(FakeExecutor.events.count(("high", "submit")), 1)

    def test_jobs_three_scans_all_and_deletes_caches(self):
        self._add_chromosome("chr3")
        baseline_out, baseline_cache = self.root / "out-three-seq", self.root / "cache-three-seq"
        code, _, _ = self._run_with_dirs(baseline_out, baseline_cache, "--chromosomes", "chr1", "chr2", "chr3")
        self.assertEqual(code, 0)
        parallel_out, parallel_cache = self.root / "out-three-par", self.root / "cache-three-par"
        code, stdout, stderr = self._run_with_dirs(parallel_out, parallel_cache, "--chromosomes", "chr1", "chr2", "chr3", "--jobs", "3")
        self.assertEqual(code, 0, stderr)
        self.assertEqual(stdout.count("PROGRESS "), 3)
        self.assertEqual(list(parallel_cache.iterdir()), [])
        aggregate = json.loads((parallel_out / "aggregate.json").read_text(encoding="utf-8"))
        baseline = json.loads((baseline_out / "aggregate.json").read_text(encoding="utf-8"))
        self.assertEqual(aggregate["totals"]["chromosomes_completed"], 3)
        self.assertEqual(aggregate["hits"], baseline["hits"])
        for chrom in ("chr1", "chr2", "chr3"):
            report = json.loads((parallel_out / f"report-{chrom}.json").read_text(encoding="utf-8"))
            self.assertFalse(report["cache_retained"])
            self.assertEqual(report["hits"], json.loads((baseline_out / f"report-{chrom}.json").read_text(encoding="utf-8"))["hits"])

    def test_largest_chromosome_is_submitted_first(self):
        self._add_chromosome("chr1", repeat=3000)
        self._add_chromosome("chr3", repeat=800)
        sizes = {chrom: driver._fasta_size(self.fasta_dir, chrom) for chrom in ("chr1", "chr2", "chr3")}
        self.assertEqual(len(set(sizes.values())), 3, sizes)
        expected = sorted(sizes, key=lambda chrom: -sizes[chrom])
        _SUBMIT_ORDER.clear()
        with mock.patch.object(driver, "ProcessPoolExecutor", _RecordingExecutor):
            code, _, stderr = self._run("--chromosomes", "chr1", "chr2", "chr3", "--jobs", "3")
        self.assertEqual(code, 0, stderr)
        self.assertEqual(_SUBMIT_ORDER, expected)

    def test_new_executor_exposes_requested_worker_count(self):
        executor = driver._new_executor(3)
        try:
            self.assertEqual(getattr(executor, "max_workers", executor._max_workers), 3)
        finally:
            executor.shutdown()

    def test_jobs_three_scans_overlap_in_wall_time(self):
        self._add_chromosome("chr3")
        real_build = driver.build_index
        delays = {"chr1": 0.6, "chr2": 0.8, "chr3": 1.0}

        def timed_build(fasta, cache, **kwargs):
            chrom = Path(fasta).name.split(".")[0]
            (self.root / f"start-{chrom}").write_text(repr(time.monotonic()), encoding="utf-8")
            time.sleep(delays[chrom])
            built = real_build(fasta, cache, **kwargs)
            (self.root / f"end-{chrom}").write_text(repr(time.monotonic()), encoding="utf-8")
            return built

        started = time.monotonic()
        with mock.patch.object(driver, "build_index", timed_build):
            code, _, stderr = self._run("--chromosomes", "chr1", "chr2", "chr3", "--jobs", "3")
        elapsed = time.monotonic() - started
        self.assertEqual(code, 0, stderr)
        self.assertLess(elapsed, 3.0)
        starts = [float((self.root / f"start-{chrom}").read_text(encoding="utf-8")) for chrom in delays]
        ends = [float((self.root / f"end-{chrom}").read_text(encoding="utf-8")) for chrom in delays]
        self.assertLess(max(starts), min(ends))

    def test_jobs_two_keep_cache_retains_both_caches(self):
        out, cache = self.root / "out-keep", self.root / "cache-keep"
        code, stdout, stderr = self._run_with_dirs(out, cache, "--jobs", "2", "--keep-cache")
        self.assertEqual(code, 0, stderr)
        self.assertIn("2 cache file(s) retained", stdout)
        for chrom in ("chr1", "chr2"):
            self.assertTrue(list(cache.glob(f"{chrom}*{driver.CACHE_SUFFIX}")))
            report = json.loads((out / f"report-{chrom}.json").read_text(encoding="utf-8"))
            self.assertTrue(report["cache_retained"])
        aggregate = json.loads((out / "aggregate.json").read_text(encoding="utf-8"))
        self.assertEqual(aggregate["totals"]["chromosomes_completed"], 2)

    def test_jobs_two_without_keep_cache_deletes_caches(self):
        out, cache = self.root / "out-drop", self.root / "cache-drop"
        code, _, stderr = self._run_with_dirs(out, cache, "--jobs", "2")
        self.assertEqual(code, 0, stderr)
        self.assertEqual(list(cache.glob(f"*{driver.CACHE_SUFFIX}")), [])
        for chrom in ("chr1", "chr2"):
            report = json.loads((out / f"report-{chrom}.json").read_text(encoding="utf-8"))
            self.assertFalse(report["cache_retained"])

    def test_sqlite_tmpdir_is_visible_to_scans_and_restored(self):
        sentinel = "/sentinel/sqlite-tmpdir"
        original = os.environ.get("SQLITE_TMPDIR")

        def restore():
            if original is None:
                os.environ.pop("SQLITE_TMPDIR", None)
            else:
                os.environ["SQLITE_TMPDIR"] = original

        self.addCleanup(restore)
        os.environ["SQLITE_TMPDIR"] = sentinel
        seen = self.root / "sqlite-env.txt"
        real_build = driver.build_index

        def recording_build(fasta, cache, **kwargs):
            with seen.open("a", encoding="utf-8") as handle:
                handle.write(os.environ.get("SQLITE_TMPDIR", "") + "\n")
            return real_build(fasta, cache, **kwargs)

        with mock.patch.object(driver, "build_index", recording_build):
            code, _, stderr = self._run()
            self.assertEqual(code, 0, stderr)
            self.assertEqual(os.environ["SQLITE_TMPDIR"], sentinel)
            parallel_out, parallel_cache = self.root / "out-env", self.root / "cache-env"
            code, _, stderr = self._run_with_dirs(parallel_out, parallel_cache, "--jobs", "2")
            self.assertEqual(code, 0, stderr)
            self.assertEqual(os.environ["SQLITE_TMPDIR"], sentinel)
        lines = seen.read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(lines), 4)
        self.assertEqual(lines[:2], [str(self.cache)] * 2)
        self.assertEqual(lines[2:], [str(parallel_cache)] * 2)

    def test_single_submit_allowed_below_free_gate(self):
        self.out.mkdir(parents=True, exist_ok=True)
        self.cache.mkdir(parents=True, exist_ok=True)
        chroms = [f"chr{n}" for n in range(1, 4)]
        for chrom in chroms:
            (self.fasta_dir / f"{chrom}.fa.gz").write_bytes(b"x")

        class FakeExecutor:
            in_flight = 0
            max_in_flight = 0
            meta: dict = {}

            def __init__(self, max_workers=None, mp_context=None):
                pass

            def submit(self, _fn, payload):
                chrom = payload["chromosome"]
                body = json.dumps({"hits": [], "summary": {"counts_by_risk_tier": {}}, "index": {"indexed_pam_sites": 1}, "references_scanned": {}}).encode()
                (Path(payload["out_dir"]) / f"report-{chrom}.json").write_bytes(body)
                future = Future()
                FakeExecutor.meta[future] = (chrom, hashlib.sha256(body).hexdigest())
                FakeExecutor.in_flight += 1
                FakeExecutor.max_in_flight = max(FakeExecutor.max_in_flight, FakeExecutor.in_flight)
                return future

            def shutdown(self, wait=True, cancel_futures=False):
                pass

        def fake_wait(pending, return_when=None):
            futures = list(pending)
            if not futures:
                return set(), set()
            (future,) = futures
            chrom, sha = FakeExecutor.meta[future]
            future.set_result({"chromosome": chrom, "ok": True, "report_sha256": sha, "wall_seconds": 0.001})
            FakeExecutor.in_flight -= 1
            return {future}, set()

        args = mock.Mock(jobs=3, min_free_gb=5, block_size=64, keep_cache=False)
        verified = {f"{chrom}.fa.gz": "0" * 64 for chrom in chroms}
        sources = {f"{chrom}.fa.gz": f"https://example.test/{chrom}.fa.gz" for chrom in chroms}
        per_chromosome: dict = {}
        failures: dict = {}
        with mock.patch.object(driver, "ProcessPoolExecutor", FakeExecutor), \
                mock.patch.object(driver, "_free_bytes", return_value=4 * driver.GB), \
                mock.patch.object(driver, "wait", side_effect=fake_wait):
            driver._run_parallel(
                args=args,
                remaining=list(chroms),
                fasta_dir=self.fasta_dir,
                cache_dir=self.cache,
                out_dir=self.out,
                guide=GUIDE,
                verified=verified,
                sources=sources,
                per_chromosome=per_chromosome,
                hit_pairs=[],
                failures=failures,
                log_path=self.out / "log.jsonl",
            )
        self.assertEqual(failures, {})
        self.assertEqual(len(per_chromosome), 3)
        self.assertEqual(FakeExecutor.max_in_flight, 1)

    def test_failure_rows_follow_canonical_order(self):
        aggregate = driver.build_aggregate(
            guide=GUIDE,
            manifest_hashes={},
            per_chromosome={},
            hits=[],
            failures={"chr10": "bad", "chr2": "worse"},
            chromosomes=["chr2", "chr10"],
        )
        self.assertEqual(list(aggregate["failures"]), ["chr2", "chr10"])
        markdown = driver._aggregate_markdown(aggregate)
        self.assertLess(markdown.index("| chr2 | failed"), markdown.index("| chr10 | failed"))

    def test_fork_requirement_is_documented_and_enforced(self):
        self.assertIn("fork", driver.build_parser().format_help())
        with mock.patch.object(driver.multiprocessing, "get_context", side_effect=ValueError("no fork")):
            code, _, stderr = self._run("--jobs", "2")
        self.assertEqual(code, 1)
        self.assertIn("fork", stderr)
        self.assertIn("--jobs 1", stderr)
        self.assertFalse(self.out.exists())
        self.assertEqual(self._run()[0], 0)

    def test_startup_sweep_is_token_scoped_and_ages_foreign_temps(self):
        self.cache.mkdir(parents=True)
        self.out.mkdir(parents=True)
        def report_temp_name(chrom: str) -> str:
            return f".{driver._report_path(self.out, chrom).name}.tmp"

        aged_report_temp = self.out / report_temp_name("chr1")
        aged_outside_scope = self.out / report_temp_name("chr9")
        aged_aggregate_temp = self.out / ".aggregate.json.tmp"
        aged_aggregate_md_temp = self.out / ".aggregate.md.tmp"
        near_miss = self.out / (report_temp_name("chr1") + ".bak")
        aged = (aged_report_temp, aged_outside_scope, aged_aggregate_temp, aged_aggregate_md_temp, near_miss)
        for path in aged:
            path.write_bytes(b"x")
        four_hours_ago = time.time() - 4 * 60 * 60
        for path in aged:
            os.utime(path, (four_hours_ago, four_hours_ago))
        token = "abc123def0"
        own = self.cache / f".chr1{driver.CACHE_SUFFIX}.{token}.k2m4p9.tmp"
        old_foreign = self.cache / f".chr2{driver.CACHE_SUFFIX}.deadbeef01.z3x8q1.tmp"
        recent_foreign = self.cache / f".chr1{driver.CACHE_SUFFIX}.cafebabef0.r7t2w5.tmp"
        old_unselected = self.cache / f".chr9{driver.CACHE_SUFFIX}.feedface00.n4b6v8.tmp"
        old_legacy = self.cache / f".chr1{driver.CACHE_SUFFIX}.j9h3g7.tmp"
        complete_chr9 = self.cache / f"chr9{driver.CACHE_SUFFIX}"
        for path in (own, old_foreign, recent_foreign, old_unselected, old_legacy, complete_chr9):
            path.write_bytes(b"x")
        three_hours_ago = time.time() - 3 * 60 * 60
        for path in (old_foreign, old_unselected, old_legacy):
            os.utime(path, (three_hours_ago, three_hours_ago))
        with mock.patch.object(driver.uuid, "uuid4", return_value=mock.Mock(hex=token)):
            code, _, stderr = self._run()
        self.assertEqual(code, 0, stderr)
        self.assertTrue(own.exists(), "a fresh temp can only be foreign; sweep is age-based")
        self.assertFalse(old_foreign.exists())
        self.assertTrue(recent_foreign.exists())
        self.assertTrue(old_unselected.exists())
        self.assertFalse(old_legacy.exists(), "untokenized legacy temp is still swept")
        self.assertTrue(complete_chr9.exists())
        self.assertFalse(aged_report_temp.exists())
        self.assertFalse(aged_aggregate_temp.exists())
        self.assertFalse(aged_aggregate_md_temp.exists())
        self.assertTrue(near_miss.exists(), "a name the writer never produces is left alone")
        self.assertTrue(aged_outside_scope.exists())

    def test_startup_sweep_with_keep_cache_preserves_recent_foreign_and_complete(self):
        self.cache.mkdir(parents=True)
        stale = self.cache / f".chr1{driver.CACHE_SUFFIX}.deadbeef01.q1w2e3.tmp"
        recent = self.cache / f".chr1{driver.CACHE_SUFFIX}.cafebabe03.a4s5d6.tmp"
        complete_chr9 = self.cache / f"chr9{driver.CACHE_SUFFIX}"
        for path in (stale, recent, complete_chr9):
            path.write_bytes(b"x")
        three_hours_ago = time.time() - 3 * 60 * 60
        os.utime(stale, (three_hours_ago, three_hours_ago))
        code, stdout, stderr = self._run("--keep-cache")
        self.assertEqual(code, 0, stderr)
        self.assertIn("2 cache file(s) retained", stdout)
        self.assertFalse(stale.exists())
        self.assertTrue(recent.exists())
        self.assertTrue(complete_chr9.exists())
        for chrom in ("chr1", "chr2"):
            self.assertTrue(list(self.cache.glob(f"{chrom}*{driver.CACHE_SUFFIX}")))
            report = json.loads(self._report(chrom).read_text(encoding="utf-8"))
            self.assertTrue(report["cache_retained"])

    def test_concurrent_runs_same_chromosome_share_cache_dir_isolated(self):
        slow_dir = self.root / "slow" / "raw"
        slow_dir.mkdir(parents=True)
        slow_receipts = self.root / "slow"
        slow_fasta = slow_dir / "chr1.fa.gz"
        _write_fasta(slow_fasta, [("chr1_a", "AAAACCCC" + GUIDE + "AGG" + "TTTTGGGG"), ("chr1_pad", _acgt(120_000))])
        slow_digest = _digest(slow_fasta)
        slow_hashes = self.root / "slow-hashes.json"
        slow_hashes.write_text(json.dumps({"chr1.fa.gz": slow_digest}), encoding="utf-8")
        _receipt(slow_receipts / "receipt-chr1.json", "chr1", "https://example.test/slow/chr1.fa.gz", slow_digest)
        cache = self.root / "cache-shared"
        results: dict[str, tuple[int, str]] = {}
        slow_in_metadata = threading.Event()
        fast_done = threading.Event()
        scanner_module = sys.modules["baseevidence.offtarget_scanner"]
        real_metadata = scanner_module.index_metadata
        first_metadata = [True]

        def holding_metadata(cache_path, *args, **kwargs):
            if first_metadata[0]:
                first_metadata[0] = False
                slow_in_metadata.set()
                self.assertTrue(fast_done.wait(15), "fast run did not finish while slow metadata was held")
            return real_metadata(cache_path, *args, **kwargs)

        def launch(name: str, out: Path, fasta: Path, hashes: Path, receipts: Path) -> None:
            args = [
                "--fasta-dir", str(fasta),
                "--out-dir", str(out),
                "--cache-dir", str(cache),
                "--expected-hashes", str(hashes),
                "--receipt", str(receipts),
                "--protospacer", GUIDE,
                "--chromosomes", "chr1",
                "--block-size", "64",
                "--min-free-gb", "0",
            ]
            stdout, stderr = io.StringIO(), io.StringIO()
            try:
                with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                    results[name] = (driver.main(args), stderr.getvalue())
            finally:
                if name == "fast":
                    fast_done.set()

        slow = threading.Thread(
            target=launch, args=("slow", self.root / "probe-b", slow_dir, slow_hashes, slow_receipts)
        )
        fast = threading.Thread(
            target=launch, args=("fast", self.root / "probe-a", self.fasta_dir, self.hashes, self.receipt_dir)
        )
        previous = os.environ.get("GENOME_INDEX_TEST_DELAY")
        os.environ["GENOME_INDEX_TEST_DELAY"] = "0.3"
        try:
            slow.start()
            deadline = time.monotonic() + 15
            while not list(cache.glob(f".chr1*{driver.CACHE_SUFFIX}*.tmp")) and time.monotonic() < deadline:
                time.sleep(0.01)
            self.assertTrue(list(cache.glob(f".chr1*{driver.CACHE_SUFFIX}*.tmp")), "slow build temp never appeared")
            os.environ.pop("GENOME_INDEX_TEST_DELAY", None)
            with mock.patch.object(scanner_module, "index_metadata", holding_metadata):
                self.assertTrue(slow_in_metadata.wait(15), "slow run never reached its scan")
                fast.start()
                fast.join(30)
                slow.join(30)
        finally:
            if previous is None:
                os.environ.pop("GENOME_INDEX_TEST_DELAY", None)
            else:
                os.environ["GENOME_INDEX_TEST_DELAY"] = previous
        self.assertFalse(fast.is_alive())
        self.assertFalse(slow.is_alive())
        self.assertEqual(results["fast"][0], 0, results["fast"][1])
        self.assertEqual(results["slow"][0], 0, results["slow"][1])
        for out in (self.root / "probe-a", self.root / "probe-b"):
            self.assertTrue((out / "report-chr1.json").is_file())
            aggregate = json.loads((out / "aggregate.json").read_text(encoding="utf-8"))
            self.assertEqual(aggregate["failures"], {})
            self.assertEqual(aggregate["totals"]["chromosomes_completed"], 1)
        leftovers = [path.name for path in cache.iterdir() if f"{driver.CACHE_SUFFIX}" in path.name]
        self.assertEqual(leftovers, [])

    def _crashing_build(self, real_build, *, crash_once: bool):
        flag = self.root / "chr2-crashed-once"

        def crashing_build(fasta, cache, **kwargs):
            chrom = Path(fasta).name.split(".")[0]
            (self.root / f"built-{chrom}").write_text("x", encoding="utf-8")
            if chrom == "chr2" and (not crash_once or not flag.exists()):
                flag.write_text("x", encoding="utf-8")
                deadline = time.monotonic() + 15
                while not (self.root / "built-chr3").exists() and time.monotonic() < deadline:
                    time.sleep(0.01)
                time.sleep(0.3)
                os._exit(3)
            return real_build(fasta, cache, **kwargs)

        return crashing_build

    def test_broken_pool_retry_recovers_after_single_break(self):
        self._add_chromosome("chr3")
        real_build = driver.build_index
        sizes = {"chr1": 100, "chr2": 300, "chr3": 200}
        with mock.patch.object(driver, "build_index", self._crashing_build(real_build, crash_once=True)), \
                mock.patch.object(driver, "_fasta_size", side_effect=lambda _dir, chrom: sizes[chrom]):
            code, _, stderr = self._run("--chromosomes", "chr1", "chr2", "chr3", "--jobs", "2")
        self.assertEqual(code, 0, stderr)
        for chrom in ("chr1", "chr2", "chr3"):
            self.assertTrue(self._report(chrom).is_file())
        aggregate = json.loads((self.out / "aggregate.json").read_text(encoding="utf-8"))
        self.assertEqual(aggregate["failures"], {})
        self.assertEqual(aggregate["totals"]["chromosomes_completed"], 3)
        log_lines = (self.out / "per-chromosome.log").read_text(encoding="utf-8").splitlines()
        self.assertFalse([line for line in log_lines if '"failed"' in line])

    def test_repeated_crash_only_fails_the_culprit_after_quarantine(self):
        self._add_chromosome("chr3")
        self._add_chromosome("chr4")
        real_build = driver.build_index
        sizes = {"chr1": 100, "chr2": 300, "chr3": 200, "chr4": 150}
        with mock.patch.object(driver, "build_index", self._crashing_build(real_build, crash_once=False)), \
                mock.patch.object(driver, "_fasta_size", side_effect=lambda _dir, chrom: sizes[chrom]):
            code, _, stderr = self._run("--chromosomes", "chr1", "chr2", "chr3", "chr4", "--jobs", "2")
        self.assertEqual(code, 1)
        self.assertIn("BrokenProcessPool", stderr)
        self.assertIn("QUARANTINE", stderr)
        self.assertEqual(stderr.count("INFO: pool collapse"), driver.PROCESS_CRASH_ATTEMPTS + 1)
        for chrom in ("chr1", "chr3", "chr4"):
            self.assertTrue(self._report(chrom).is_file())
        self.assertFalse(self._report("chr2").exists())
        aggregate = json.loads((self.out / "aggregate.json").read_text(encoding="utf-8"))
        self.assertIn("BrokenProcessPool", aggregate["failures"]["chr2"])
        self.assertIn(f"after {driver.PROCESS_CRASH_ATTEMPTS + 1} pool collapses", aggregate["failures"]["chr2"])
        self.assertEqual(list(aggregate["failures"]), ["chr2"])
        self.assertEqual(aggregate["totals"]["chromosomes_completed"], 3)
        self.assertEqual(aggregate["totals"]["chromosomes_failed"], 1)
        self.assertIn("| chr2 | failed |", (self.out / "aggregate.md").read_text(encoding="utf-8"))
        failed_log = [json.loads(line) for line in (self.out / "per-chromosome.log").read_text(encoding="utf-8").splitlines() if '"failed"' in line]
        self.assertEqual([entry["chromosome"] for entry in failed_log], ["chr2"])
        self.assertGreater(failed_log[0]["wall_seconds"], 0.0)
        self.assertFalse((self.out / driver.LOCK_NAME).exists())

    def _report_then_die(self, real_build, *, keep_cache: bool):
        def report_then_die(fasta, cache, **kwargs):
            chrom = Path(fasta).name.split(".")[0]
            if chrom != "chr2":
                return real_build(fasta, cache, **kwargs)
            real_build(fasta, cache, **kwargs)
            report = driver.scan_indexed_reference(
                GUIDE,
                genome_fasta=Path(fasta),
                index_cache=Path(cache),
                pam=driver.PAM,
                max_mismatches=driver.MAX_MISMATCHES,
                seed_length=driver.SEED_LENGTH,
                score_model=driver.SCORE_MODEL,
                build=False,
                verify_index=True,
                block_size=kwargs["block_size"],
            )
            report["source_file_sha256"] = self.hashes_by_name["chr2.fa.gz"]
            report["source_url"] = "https://example.test/chr2.fa.gz"
            report["cache_retained"] = keep_cache
            report["driver"] = {
                "pam_pattern": driver.PAM,
                "max_mismatches": driver.MAX_MISMATCHES,
                "score_model": driver.SCORE_MODEL,
                "seed_length": driver.SEED_LENGTH,
                "index_verified": True,
            }
            driver._write_json(self._report("chr2"), report)
            os._exit(4)

        return report_then_die

    def test_crash_after_a_complete_report_still_counts_as_success(self):
        real_build = driver.build_index
        with mock.patch.object(driver, "build_index", self._report_then_die(real_build, keep_cache=False)):
            code, _, stderr = self._run("--jobs", "2")
        self.assertEqual(code, 0, stderr)
        self.assertTrue(self._report("chr1").is_file())
        self.assertTrue(self._report("chr2").is_file())
        aggregate = json.loads((self.out / "aggregate.json").read_text(encoding="utf-8"))
        self.assertEqual(aggregate["failures"], {})
        self.assertEqual(aggregate["per_chromosome"]["chr2"]["status"], "scanned")
        self.assertEqual(aggregate["per_chromosome"]["chr2"]["hits"], 2)
        log_lines = [json.loads(line) for line in (self.out / "per-chromosome.log").read_text(encoding="utf-8").splitlines()]
        chr2_ok = [entry for entry in log_lines if entry["chromosome"] == "chr2" and entry["status"] == "ok"]
        self.assertEqual(len(chr2_ok), 1)
        self.assertGreater(chr2_ok[0]["wall_seconds"], 0.0)
        self.assertFalse([entry for entry in log_lines if entry["status"] == "failed"])
        self.assertFalse(list(self.cache.glob(f"chr2*{driver.CACHE_SUFFIX}")))
        self.assertFalse(list(self.cache.glob(f".chr2*{driver.CACHE_SUFFIX}*.tmp")))

    def test_crash_after_a_complete_report_with_keep_cache_retains_cache(self):
        real_build = driver.build_index
        with mock.patch.object(driver, "build_index", self._report_then_die(real_build, keep_cache=True)):
            code, _, stderr = self._run("--jobs", "2", "--keep-cache")
        self.assertEqual(code, 0, stderr)
        aggregate = json.loads((self.out / "aggregate.json").read_text(encoding="utf-8"))
        self.assertEqual(aggregate["failures"], {})
        self.assertEqual(aggregate["per_chromosome"]["chr2"]["status"], "scanned")
        report = json.loads(self._report("chr2").read_text(encoding="utf-8"))
        self.assertTrue(report["cache_retained"])
        self.assertTrue(list(self.cache.glob(f"chr2*{driver.CACHE_SUFFIX}")))
        self.assertFalse(list(self.cache.glob(f".chr2*{driver.CACHE_SUFFIX}*.tmp")))
        self.assertFalse((self.out / driver.LOCK_NAME).exists())

    def test_resume_rejects_malformed_report_shape(self):
        self.assertEqual(self._run()[0], 0)
        baseline = json.loads(self._report("chr1").read_text(encoding="utf-8"))

        def drop_forward_span(report):
            report["hits"][0].pop("forward_span")

        cases = [
            ("hits", lambda report: report.__setitem__("hits", ["not-an-object"]), "must be"),
            ("references_scanned", lambda report: report.__setitem__("references_scanned", []), "must map"),
            ("summary", lambda report: report.__setitem__("summary", []), "must be"),
            ("counts_by_risk_tier", lambda report: report["summary"].__setitem__("counts_by_risk_tier", []), "must map"),
            ("index", lambda report: report.__setitem__("index", "not-an-object"), "must be"),
            ("indexed_sites", lambda report: report["index"].__setitem__("indexed_sites", "many"), "must be an integer"),
            ("reference_bases", lambda report: report["index"].__setitem__("reference_bases", "many"), "must be an integer"),
            ("index_verified", lambda report: report.__setitem__("index_verified", "yes"), "must be a boolean"),
            ("forward_span", drop_forward_span, "must be a span"),
            ("strand", lambda report: report["hits"][0].pop("strand"), "must be a string"),
            ("mismatches", lambda report: report["hits"][0].pop("total_mismatches"), "must be an integer"),
        ]
        for label, mutate, message in cases:
            self._report("chr2").unlink(missing_ok=True)
            broken = json.loads(json.dumps(baseline))
            mutate(broken)
            self._report("chr1").write_text(json.dumps(broken), encoding="utf-8")
            code, _, stderr = self._run("--resume")
            self.assertEqual(code, 1, label)
            self.assertIn(label, stderr)
            self.assertIn(message, stderr)
            aggregate = json.loads((self.out / "aggregate.json").read_text(encoding="utf-8"))
            self.assertIn(label, aggregate["failures"]["chr1"])
            self.assertEqual(aggregate["per_chromosome"]["chr2"]["status"], "scanned")
        self._report("chr2").unlink(missing_ok=True)
        span_object = json.loads(json.dumps(baseline))
        start, end = span_object["hits"][0]["forward_span"]
        span_object["hits"][0]["forward_span"] = {"start": start, "end": end}
        self._report("chr1").write_text(json.dumps(span_object), encoding="utf-8")
        code, _, stderr = self._run("--resume")
        self.assertEqual(code, 0, stderr)
        aggregate = json.loads((self.out / "aggregate.json").read_text(encoding="utf-8"))
        self.assertEqual(aggregate["per_chromosome"]["chr1"]["status"], "skipped")
        self.assertEqual(aggregate["hits"][0]["forward_span"], [start, end])

    def test_resume_accepts_mismatches_alias_and_normalizes_it(self):
        self.assertEqual(self._run()[0], 0)
        self._report("chr2").unlink()
        alias = json.loads(self._report("chr1").read_text(encoding="utf-8"))
        mismatches = alias["hits"][0].pop("total_mismatches")
        alias["hits"][0]["mismatches"] = mismatches
        self._report("chr1").write_text(json.dumps(alias), encoding="utf-8")
        code, _, stderr = self._run("--resume")
        self.assertEqual(code, 0, stderr)
        aggregate = json.loads((self.out / "aggregate.json").read_text(encoding="utf-8"))
        self.assertEqual(aggregate["per_chromosome"]["chr1"]["status"], "skipped")
        self.assertEqual(aggregate["hits"][0]["total_mismatches"], mismatches)

    def test_resume_rejects_disagreeing_mismatch_fields(self):
        self.assertEqual(self._run()[0], 0)
        broken = json.loads(self._report("chr1").read_text(encoding="utf-8"))
        broken["hits"][0]["mismatches"] = broken["hits"][0]["total_mismatches"] + 1
        self._report("chr1").write_text(json.dumps(broken), encoding="utf-8")
        code, _, stderr = self._run("--resume")
        self.assertEqual(code, 1)
        self.assertIn("disagrees", stderr)
        self.assertIn("total_mismatches", stderr)

    def test_submit_oserror_enters_quarantine_without_hanging(self):
        class ForkFailingExecutor(driver.ProcessPoolExecutor):
            def submit(self, fn, payload):
                raise BlockingIOError(11, "fork: resource temporarily unavailable")

        with mock.patch.object(driver, "ProcessPoolExecutor", ForkFailingExecutor):
            code, _, stderr = self._run("--jobs", "2")
        self.assertEqual(code, 1)
        self.assertIn("QUARANTINE", stderr)
        self.assertIn("BlockingIOError", stderr)
        self.assertIn("submit failed in single-worker quarantine after", stderr)
        aggregate = json.loads((self.out / "aggregate.json").read_text(encoding="utf-8"))
        self.assertEqual(sorted(aggregate["failures"]), ["chr1", "chr2"])
        for message in aggregate["failures"].values():
            self.assertIn("BlockingIOError", message)
            self.assertIn("pool collapses", message)
        self.assertFalse((self.out / driver.LOCK_NAME).exists())

    def test_submit_oserror_terminates_inflight_worker_and_requeues_once(self):
        scans = self.root / "scans.txt"
        real_build = driver.build_index
        real_scan = driver.scan_indexed_reference

        def marking_build(fasta, cache, **kwargs):
            chrom = Path(fasta).name.split(".")[0]
            (self.root / f"building-{chrom}").write_text("x", encoding="utf-8")
            return real_build(fasta, cache, **kwargs)

        def counting_scan(*args, **kwargs):
            chrom = Path(kwargs["genome_fasta"]).name.split(".")[0]
            with scans.open("a", encoding="utf-8") as handle:
                handle.write(chrom + "\n")
            return real_scan(*args, **kwargs)

        root = self.root
        cache = self.cache
        temp_during_delay: list[str] = []

        class SecondSubmitFailsExecutor(driver.ProcessPoolExecutor):
            calls = 0

            def submit(self, fn, payload):
                type(self).calls += 1
                if type(self).calls == 2:
                    deadline = time.monotonic() + 15
                    while not (root / "building-chr1").exists() and time.monotonic() < deadline:
                        time.sleep(0.01)
                    assert (root / "building-chr1").exists(), "chr1 never started before second submit"
                    # Poll on the main thread (never a live concurrent thread across fork)
                    # until the worker creates its build temp during GENOME_INDEX_TEST_DELAY.
                    while not list(cache.glob(f".chr*{driver.CACHE_SUFFIX}*.tmp")) and time.monotonic() < deadline:
                        time.sleep(0.01)
                    if list(cache.glob(f".chr*{driver.CACHE_SUFFIX}*.tmp")):
                        temp_during_delay.append(os.environ.get("GENOME_INDEX_TEST_DELAY", ""))
                    raise BlockingIOError(11, "fork: resource temporarily unavailable")
                return super().submit(fn, payload)

        sizes = {"chr1": 300, "chr2": 200}

        previous = os.environ.get("GENOME_INDEX_TEST_DELAY")
        os.environ["GENOME_INDEX_TEST_DELAY"] = "1.0"
        try:
            with mock.patch.object(driver, "ProcessPoolExecutor", SecondSubmitFailsExecutor), \
                    mock.patch.object(driver, "build_index", marking_build), \
                    mock.patch.object(driver, "scan_indexed_reference", counting_scan), \
                    mock.patch.object(driver, "_fasta_size", side_effect=lambda _dir, chrom: sizes[chrom]):
                code, _, stderr = self._run("--jobs", "2")
        finally:
            if previous is None:
                os.environ.pop("GENOME_INDEX_TEST_DELAY", None)
            else:
                os.environ["GENOME_INDEX_TEST_DELAY"] = previous
        self.assertEqual(temp_during_delay, ["1.0"], "build temp must exist while the delay hook sleeps")
        self.assertEqual(code, 0, stderr)
        self.assertIn("BlockingIOError", stderr)
        self.assertIn("pool collapse 1", stderr)
        self.assertEqual(sorted(scans.read_text(encoding="utf-8").splitlines()), ["chr1", "chr2"])
        for chrom in ("chr1", "chr2"):
            self.assertTrue(self._report(chrom).is_file())
        aggregate = json.loads((self.out / "aggregate.json").read_text(encoding="utf-8"))
        self.assertEqual(aggregate["failures"], {})
        self.assertEqual(aggregate["totals"]["chromosomes_completed"], 2)
        leftovers = [path.name for path in self.cache.iterdir() if driver.CACHE_SUFFIX in path.name]
        self.assertEqual(leftovers, [])
        self.assertFalse((self.out / driver.LOCK_NAME).exists())

    def test_sigint_terminates_workers_promptly_and_removes_lock(self):
        real_build = driver.build_index

        def slow_build(fasta, cache, **kwargs):
            chrom = Path(fasta).name.split(".")[0]
            (self.root / f"started-{chrom}").write_text("x", encoding="utf-8")
            time.sleep(30)
            return real_build(fasta, cache, **kwargs)

        # Send SIGINT from an isolated child process rather than a live thread in this process
        # so the parent process remains strictly single-threaded when fork() runs.
        helper_code = (
            "import os, pathlib, signal, sys, time; "
            "root = pathlib.Path(sys.argv[1]); pid = int(sys.argv[2]); "
            "deadline = time.monotonic() + 10; "
            "exec('while len(list(root.glob(\"started-*\"))) < 2 and time.monotonic() < deadline: time.sleep(0.02)'); "
            "time.sleep(0.2); os.kill(pid, signal.SIGINT)"
        )
        sender = subprocess.Popen([sys.executable, "-B", "-c", helper_code, str(self.root), str(os.getpid())])
        try:
            with mock.patch.object(driver, "build_index", slow_build):
                started = time.monotonic()
                code, _, stderr = self._run("--jobs", "2")
                elapsed = time.monotonic() - started
        finally:
            sender.wait(timeout=15)
        self.assertEqual(code, 130)
        self.assertLess(elapsed, 10.0)
        self.assertIn("INTERRUPTED", stderr)
        self.assertFalse((self.out / driver.LOCK_NAME).exists())

    def test_disk_threshold_refusal(self):
        code, _, stderr = self._run("--min-free-gb", "100000000")
        self.assertEqual(code, 1)
        self.assertIn("free disk", stderr)
        self.assertFalse(self.out.exists())

    def test_configurable_pam_chunk_count_and_whole_genome_specificity(self):
        code, _, stderr = self._run(
            "--pam", "NGN",
            "--max-mismatches", "3",
            "--score-model", "both",
            "--seed-length", "8",
            "--chunk-count", "4",
        )
        self.assertEqual(code, 0, stderr)
        aggregate = json.loads((self.out / "aggregate.json").read_text(encoding="utf-8"))
        self.assertEqual(aggregate["pam_pattern"], "NGN")
        self.assertEqual(aggregate["max_mismatches"], 3)
        self.assertEqual(aggregate["seed_length"], 8)
        self.assertIn("whole_genome_mit_specificity_score", aggregate["totals"])
        self.assertIn("whole_genome_cfd_specificity_score", aggregate["totals"])
        self.assertGreaterEqual(aggregate["totals"]["whole_genome_mit_specificity_score"], 0.0)
        self.assertLessEqual(aggregate["totals"]["whole_genome_mit_specificity_score"], 100.0)

    def test_multi_guide_batch_builds_index_once_per_chromosome(self):
        real_build = driver.build_index
        with mock.patch.object(driver, "build_index", wraps=real_build) as build_spy:
            code, _, stderr = self._run(
                "--protospacers", f"primary={GUIDE}", f"alt={OTHER}",
                "--chunk-count", "5",
            )
        self.assertEqual(code, 0, stderr)
        # 2 chromosomes, 2 guides -> index built exactly 2 times (once per chromosome), NOT 4!
        self.assertEqual(build_spy.call_count, 2)
        batch = json.loads((self.out / "batch-aggregate.json").read_text(encoding="utf-8"))
        self.assertEqual(batch["schema_id"], driver.BATCH_AGGREGATE_SCHEMA)
        self.assertEqual(batch["guide_count"], 2)
        self.assertEqual([g["guide_id"] for g in batch["guides"]], ["primary", "alt"])
        self.assertTrue((self.out / "batch-aggregate.md").is_file())
        self.assertTrue((self.out / "primary" / "aggregate.json").is_file())
        self.assertTrue((self.out / "alt" / "aggregate.json").is_file())

    def test_multi_guide_batch_guards_overwrite_resumes_and_parallelizes(self):
        # 1. Parallel batch run with --jobs 2
        code, _, stderr = self._run(
            "--protospacers", f"primary={GUIDE}", f"alt={OTHER}",
            "--chunk-count", "5",
            "--jobs", "2",
        )
        self.assertEqual(code, 0, stderr)
        first_batch = json.loads((self.out / "batch-aggregate.json").read_text(encoding="utf-8"))
        first_primary = json.loads((self.out / "primary" / "aggregate.json").read_text(encoding="utf-8"))

        # 2. Re-running without --resume must refuse even if only per-guide reports exist
        (self.out / "batch-aggregate.json").unlink()
        (self.out / "batch-aggregate.md").unlink()
        code, _, stderr = self._run(
            "--protospacers", f"primary={GUIDE}", f"alt={OTHER}",
            "--chunk-count", "5",
        )
        self.assertEqual(code, 1)
        self.assertIn("output report exists", stderr)

        # 3. Re-running with --resume skips already-completed chromosomes (0 index builds!)
        real_build = driver.build_index
        with mock.patch.object(driver, "build_index", wraps=real_build) as build_spy:
            code, _, stderr = self._run(
                "--protospacers", f"primary={GUIDE}", f"alt={OTHER}",
                "--chunk-count", "5",
                "--resume",
            )
        self.assertEqual(code, 0, stderr)
        self.assertEqual(build_spy.call_count, 0)
        resumed_batch = json.loads((self.out / "batch-aggregate.json").read_text(encoding="utf-8"))
        resumed_primary = json.loads((self.out / "primary" / "aggregate.json").read_text(encoding="utf-8"))
        self.assertEqual(resumed_batch["guides"], first_batch["guides"])
        self.assertEqual(resumed_primary["hits"], first_primary["hits"])
        self.assertTrue(all(v["status"] == "skipped" for v in resumed_primary["per_chromosome"].values()))


if __name__ == "__main__":
    unittest.main()
