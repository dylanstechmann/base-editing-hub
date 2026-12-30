"""Tests for empirical MIT vs. CFD off-target calibration (Wave D.2)."""

from __future__ import annotations

import hashlib
import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from baseevidence.cli import main
from baseevidence.offtarget_benchmark import (
    SCHEMA_ID,
    average_precision,
    default_paths,
    evaluate_kleinstiver2015,
    evaluate_tsai2015,
    format_markdown,
    roc_auc,
    run_offtarget_benchmark,
    spearman_rho,
    write_benchmark_outputs,
)


def _write_pinned_fixture(base_dir: Path, name: str, rel_name: str, content: str) -> tuple[Path, Path]:
    raw_dir = base_dir / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    raw_path = raw_dir / rel_name
    raw_bytes = content.encode("utf-8")
    raw_path.write_bytes(raw_bytes)
    sha = hashlib.sha256(raw_bytes).hexdigest()
    receipt = {
        "kind": "dataset",
        "fetch": "url_file",
        "dataset": name,
        "source_url": f"https://example.org/{rel_name}",
        "queries": [f"https://example.org/{rel_name}"],
        "retrieved_utc": "2026-12-13T00:00:00+00:00",
        "row_count": 1,
        "bytes": len(raw_bytes),
        "auth": "none",
        "rows_sha256": sha,
        "raw_path": f"raw/{rel_name}",
        "raw_sha256": sha,
        "scope": "Synthetic unit-test fixture.",
        "limits": "Unit-test fixture only.",
    }
    receipt_path = base_dir / f"receipt-{name}.json"
    receipt_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    return raw_path, receipt_path


MINI_TSAI = "\n".join(
    [
        "#Chromosome\tStart\tEnd\tName\tGUIDE-Seq Reads\tStrand\tCells\tTargetsite\tTarget_Sequence\tOfftarget_Sequence\t20 bp protospacer # mismatches\t3 bp PAM # mismatches\tMismatch Total",
        "chr1\t1\t24\tG1_on\t1000\t+\tU2OS\tG1\tGGGGGGGGGGAAAAAAAAAANGG\tGGGGGGGGGGAAAAAAAAAAAGG\t0\t0\t0",
        "chr1\t100\t123\tG1_ot1\t200\t+\tU2OS\tG1\tGGGGGGGGGGAAAAAAAAAANGG\tAGGGGGGGGGAAAAAAAAAAAGG\t1\t0\t1",
        "chr1\t200\t223\tG1_ot2\t50\t+\tU2OS\tG1\tGGGGGGGGGGAAAAAAAAAANGG\tGGGGGGGGGGAAAAACAAAAAGG\t1\t0\t1",
        "chr1\t300\t323\tG1_ot3\t10\t+\tU2OS\tG1\tGGGGGGGGGGAAAAAAAAAANGG\tGGGGGGGGGGAAAAACCAAAAGA\t2\t1\t3",
        "chr1\t400\t423\tG1_bulge\t20\t+\tU2OS\tG1\tGGGGGGGGGGAAAAAAAAAANGG\tGGGGGGGGGG-AAAAAAAAAAGG\t1\t0\t1",
        "chr1\t500\t520\ttru_G1\t30\t+\tU2OS\ttru_G1\tGGGGGGGGAAAAAAAAAANGG\tGGGGGGGGAAAAAAAAAAAGG\t0\t0\t0",
    ]
) + "\n"

MINI_KLEINSTIVER = "\n".join(
    [
        "sgRNA_seq,off_seq,Read,label",
        "GGGGGGGGGGAAAAAAAAAANGG,AGGGGGGGGGAAAAAAAAAAAGG,500,1",
        "GGGGGGGGGGAAAAAAAAAANGG,AAGGGGGGGGAAAAAAAAAAAGG,120,1",
        "GGGGGGGGGGAAAAAAAAAANGG,GGGGGGGGGGAAAAAAAACCAGA,0,0",
        "GGGGGGGGGGAAAAAAAAAANGG,GGGGGGGGGGAAAAAAACCCATT,0,0",
        "GGGGGGGGGGAAAAAAAAAANGG,GGGGGGGGGGAAAAACCCCCAGG,0,0",
    ]
) + "\n"


class TestOfftargetBenchmarkMath(unittest.TestCase):
    def test_roc_auc_exact_and_ties(self):
        self.assertIsNone(roc_auc([], [0.1, 0.2]))
        self.assertIsNone(roc_auc([0.5], []))
        self.assertAlmostEqual(roc_auc([0.9, 0.8], [0.2, 0.1]), 1.0)
        self.assertAlmostEqual(roc_auc([0.1, 0.2], [0.8, 0.9]), 0.0)
        self.assertAlmostEqual(roc_auc([0.5, 0.5], [0.5, 0.5]), 0.5)
        self.assertAlmostEqual(roc_auc([0.5, 0.9], [0.5, 0.1]), 0.875)

    def test_average_precision_and_spearman(self):
        self.assertIsNone(average_precision([], [0.1]))
        self.assertAlmostEqual(average_precision([0.9, 0.8], [0.2, 0.1]), 1.0)
        self.assertIsNone(spearman_rho([1.0, 2.0], [1.0, 2.0]))
        self.assertIsNone(spearman_rho([1.0, 1.0, 1.0], [1.0, 2.0, 3.0]))
        self.assertAlmostEqual(spearman_rho([1.0, 2.0, 3.0, 4.0], [10.0, 20.0, 30.0, 40.0]), 1.0)
        self.assertAlmostEqual(spearman_rho([1.0, 2.0, 3.0, 4.0], [40.0, 30.0, 20.0, 10.0]), -1.0)


class TestOfftargetBenchmarkFixtures(unittest.TestCase):
    def test_synthetic_end_to_end_and_receipt_enforcement(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tsai_raw, tsai_rcpt = _write_pinned_fixture(
                root / "tsai", "guideseq-tsai2015", "nbt.3117-S2.txt", MINI_TSAI
            )
            kl_raw, kl_rcpt = _write_pinned_fixture(
                root / "kl", "guideseq-kleinstiver2015", "Kleinstiver_5gRNA_wholeDataset.csv", MINI_KLEINSTIVER
            )

            report = run_offtarget_benchmark(
                tsai_raw=tsai_raw,
                tsai_receipt=tsai_rcpt,
                kleinstiver_raw=kl_raw,
                kleinstiver_receipt=kl_rcpt,
                repo_root=root,
            )
            self.assertEqual(report["schema_id"], SCHEMA_ID)
            self.assertTrue(report["inputs"]["guideseq_tsai2015"]["receipt_verified"])
            self.assertTrue(report["inputs"]["guideseq_kleinstiver2015"]["receipt_verified"])

            ts = report["datasets"]["guideseq_tsai2015"]
            self.assertEqual(ts["total_rows"], 6)
            self.assertEqual(ts["scored_canonical_20nt_sites"], 4)
            self.assertEqual(ts["scored_offtarget_sites"], 3)
            self.assertEqual(ts["excluded_truncated_sgrna_rows"], 1)
            self.assertEqual(ts["excluded_invalid_rows"], 1)

            kl = report["datasets"]["guideseq_kleinstiver2015"]
            self.assertEqual(kl["active_sites"], 2)
            self.assertEqual(kl["inactive_sites"], 3)
            self.assertEqual(kl["classification_strata"]["offtarget_1_to_4mm_all_pams"]["mit_roc_auc"], 1.0)
            self.assertEqual(kl["classification_strata"]["offtarget_1_to_4mm_all_pams"]["cfd_roc_auc"], 1.0)

            md = format_markdown(report)
            self.assertIn("Empirical Off-Target Calibration", md)
            self.assertIn("bulge/non-ACGT", md)

            # Writing outputs is deterministic
            out_dir = root / "out"
            json_path, md_path = write_benchmark_outputs(report, out_dir)
            self.assertTrue(json_path.is_file())
            self.assertTrue(md_path.is_file())
            self.assertEqual(json.loads(json_path.read_text(encoding="utf-8")), report)

            # Missing receipt fails closed unless allow_unverified=True
            with self.assertRaises(ValueError):
                run_offtarget_benchmark(
                    tsai_raw=tsai_raw,
                    tsai_receipt=root / "missing.json",
                    kleinstiver_raw=kl_raw,
                    kleinstiver_receipt=kl_rcpt,
                    allow_unverified=False,
                )

            unverified = run_offtarget_benchmark(
                tsai_raw=tsai_raw,
                tsai_receipt=root / "missing.json",
                kleinstiver_raw=kl_raw,
                kleinstiver_receipt=kl_rcpt,
                allow_unverified=True,
            )
            self.assertFalse(unverified["inputs"]["guideseq_tsai2015"]["receipt_verified"])
            self.assertTrue(unverified["inputs"]["guideseq_kleinstiver2015"]["receipt_verified"])

            # Tampered raw file fails receipt verification
            tsai_raw.write_text(MINI_TSAI + "\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                run_offtarget_benchmark(
                    tsai_raw=tsai_raw,
                    tsai_receipt=tsai_rcpt,
                    kleinstiver_raw=kl_raw,
                    kleinstiver_receipt=kl_rcpt,
                )

            # Passing a different raw file than the receipt's raw_path fails closed
            other_raw = root / "tsai" / "raw" / "other.txt"
            other_raw.write_text(MINI_TSAI, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "does not match receipt raw_path"):
                run_offtarget_benchmark(
                    tsai_raw=other_raw,
                    tsai_receipt=tsai_rcpt,
                    kleinstiver_raw=kl_raw,
                    kleinstiver_receipt=kl_rcpt,
                )

    def test_cli_benchmark_offtarget_on_fixtures(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            tsai_raw, tsai_rcpt = _write_pinned_fixture(
                root / "tsai", "guideseq-tsai2015", "nbt.3117-S2.txt", MINI_TSAI
            )
            kl_raw, kl_rcpt = _write_pinned_fixture(
                root / "kl", "guideseq-kleinstiver2015", "Kleinstiver_5gRNA_wholeDataset.csv", MINI_KLEINSTIVER
            )
            out_dir = root / "report"
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = main(
                    [
                        "benchmark-offtarget",
                        "--tsai-raw",
                        str(tsai_raw),
                        "--tsai-receipt",
                        str(tsai_rcpt),
                        "--kleinstiver-raw",
                        str(kl_raw),
                        "--kleinstiver-receipt",
                        str(kl_rcpt),
                        "--out-dir",
                        str(out_dir),
                    ]
                )
            self.assertEqual(rc, 0)
            payload = json.loads(buf.getvalue())
            self.assertEqual(payload["schema_id"], SCHEMA_ID)
            self.assertTrue((out_dir / "report.json").is_file())
            self.assertTrue((out_dir / "report.md").is_file())


class TestPinnedOfftargetCalibrationReport(unittest.TestCase):
    def test_pinned_datasets_match_committed_report(self):
        paths = default_paths()
        committed = paths["out_dir"] / "report.json"
        self.assertTrue(committed.is_file(), f"missing committed report: {committed}")
        expected = json.loads(committed.read_text(encoding="utf-8"))
        # Verify committed report matches fresh deterministic run on pinned datasets
        recomputed = run_offtarget_benchmark(
            tsai_raw=paths["tsai_raw"],
            tsai_receipt=paths["tsai_receipt"],
            kleinstiver_raw=paths["kleinstiver_raw"],
            kleinstiver_receipt=paths["kleinstiver_receipt"],
        )
        self.assertEqual(recomputed, expected)
        self.assertTrue(recomputed["inputs"]["guideseq_tsai2015"]["receipt_verified"])
        self.assertTrue(recomputed["inputs"]["guideseq_kleinstiver2015"]["receipt_verified"])
        # Sanity checks on real empirical signal
        kl_1_4 = recomputed["datasets"]["guideseq_kleinstiver2015"]["classification_strata"][
            "offtarget_1_to_4mm_all_pams"
        ]
        self.assertGreater(kl_1_4["cfd_roc_auc"], kl_1_4["mit_roc_auc"])
        self.assertGreater(kl_1_4["cfd_pr_auc"], kl_1_4["mit_pr_auc"])
        ts_seed = recomputed["datasets"]["guideseq_tsai2015"]["offtarget_by_seed_status"]["seed_intact_0mm"]
        self.assertGreater(ts_seed["cfd_spearman_reads"], ts_seed["mit_spearman_reads"])

    def test_evaluators_handle_empty_or_invalid_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            p1 = Path(tmp) / "empty_tsai.txt"
            p1.write_text("Targetsite\tTarget_Sequence\tOfftarget_Sequence\tGUIDE-Seq Reads\n", encoding="utf-8")
            res1 = evaluate_tsai2015(p1)
            self.assertEqual(res1["scored_canonical_20nt_sites"], 0)
            self.assertIsNone(res1["all_canonical_sites"]["mit_spearman_reads"])

            p2 = Path(tmp) / "empty_kl.csv"
            p2.write_text("sgRNA_seq,off_seq,Read,label\n", encoding="utf-8")
            res2 = evaluate_kleinstiver2015(p2)
            self.assertEqual(res2["scored_sites"], 0)
            self.assertIsNone(res2["classification_strata"]["offtarget_1_to_4mm_all_pams"]["cfd_roc_auc"])
            # format_markdown handles None metrics cleanly
            empty_report = run_offtarget_benchmark(
                tsai_raw=p1,
                tsai_receipt=None,
                kleinstiver_raw=p2,
                kleinstiver_receipt=None,
                allow_unverified=True,
            )
            self.assertIn("n/a", format_markdown(empty_report))


if __name__ == "__main__":
    unittest.main()
