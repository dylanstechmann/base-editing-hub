import json
import tempfile
import unittest
from pathlib import Path

from baseevidence.behive_benchmark import (
    auc_in_window,
    build_report,
    editor_class,
    load_records,
    map_record,
    run_benchmark,
)

COMPLEMENT = {"A": "T", "C": "G", "G": "C", "T": "A"}


def rc(sequence):
    return "".join(COMPLEMENT[base] for base in reversed(sequence))


def record(grna, editor, study, inside, outside, reverse=False, null=()):
    sequence = "A" * 10 + grna + "C" * 10
    if reverse:
        sequence = rc(sequence)
    row = {"grna": grna, "sequence": sequence, "protospace_position": 11, "pam_index": 31,
           "base_editor": editor, "study_id": study}
    for position in range(-11, 31):
        row[f"Position_{position}"] = None
    for position in range(1, 21):
        row[f"Position_{position}"] = None if position in null else (inside if 4 <= position <= 8 else outside)
    return row


class MappingChecks(unittest.TestCase):
    def test_forward_mapping_holds_at_the_derived_offset(self):
        grna = "ACGTTGCAAGTCCTAGGATG"
        mapped = map_record(record(grna, "BE4", 1, 0.8, 0.1))
        self.assertEqual(mapped["category"], "expected_offset_holds")
        self.assertEqual(mapped["offset"], 10)
        self.assertEqual(mapped["sequence"][10:30], grna)

    def test_reverse_complement_mapping_flips_the_analysis_sequence(self):
        grna = "ACGTTGCAAGTCCTAGGATG"
        mapped = map_record(record(grna, "BE4", 1, 0.8, 0.1, reverse=True))
        self.assertEqual(mapped["category"], "reverse_complement")
        self.assertEqual(mapped["sequence"][10:30], grna)

    def test_off_by_one_and_missing_are_named(self):
        grna = "ACGTTGCAAGTCCTAGGATG"
        plus = "A" * 11 + grna + "A" * 9
        minus = "A" * 9 + grna + "A" * 11
        self.assertEqual(map_record({"grna": grna, "sequence": plus})["category"], "off_by_one_plus")
        self.assertEqual(map_record({"grna": grna, "sequence": minus})["category"], "off_by_one_minus")
        self.assertEqual(map_record({"grna": grna, "sequence": "G" * 40})["category"], "missing")

    def test_editor_class_prefix_rule(self):
        self.assertEqual(editor_class("ABE8e"), "ABE")
        self.assertEqual(editor_class("ABEmax"), "ABE")
        self.assertEqual(editor_class("BE4"), "CBE")
        self.assertEqual(editor_class("elgan-OPTI-CGBE"), "CBE")
        self.assertIsNone(editor_class(""))


class BenchmarkChecks(unittest.TestCase):
    def rows(self):
        return [
            record("ACGTTGCAAGTCCTAGGATG", "BE4", 1, 0.8, 0.1),
            record("TTTTCCCCAAAAGGGGTTTT", "CDA", 1, 0.7, 0.2, null=(1,)),
            record("GGGGAAAACCCCGGGGAAAA", "BE4", 2, 0.6, 0.05, reverse=True),
            record("GCGCGCGCGCGCGCGCGCGC", "ABE8e", 2, 0.9, 0.3),
        ]

    def test_window_auc_is_above_half_and_counts_are_exact(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "rows.jsonl"
            path.write_text("".join(json.dumps(row) + "\n" for row in self.rows()), encoding="utf-8")
            report = build_report(load_records(path), path)
        coverage = report["coverage"]
        self.assertEqual(coverage["records_total"], 4)
        self.assertEqual(coverage["records_used"], 4)
        self.assertEqual(report["coordinate_mapping"]["counts"]["reverse_complement"], 1)
        self.assertEqual(report["overall"]["n_in_window"], 17)
        self.assertEqual(report["overall"]["n_out_of_window"], 62)
        self.assertGreater(report["overall"]["auc_in_window"], 0.9)
        self.assertGreater(report["overall"]["mean_in_window"], report["overall"]["mean_out_of_window"])
        by_class = {entry["editor_class"]: entry for entry in report["by_editor_class"]}
        self.assertEqual((by_class["CBE"]["n_in_window"], by_class["CBE"]["n_out_of_window"]), (12, 47))
        self.assertEqual((by_class["ABE"]["n_in_window"], by_class["ABE"]["n_out_of_window"]), (5, 15))

    def test_skips_editorless_and_unmappable_rows(self):
        rows = [{"grna": "A" * 20, "sequence": "A" * 40, "base_editor": "", "study_id": 1},
                {"grna": "T" * 20, "sequence": "G" * 40, "base_editor": "BE4", "study_id": 1},
                record("ACGTTGCAAGTCCTAGGATG", "BE4", 1, 0.8, 0.1)]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "rows.jsonl"
            path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
            report = build_report(load_records(path), path)
        self.assertEqual(report["coverage"]["records_used"], 1)
        self.assertEqual(report["coverage"]["skipped_editor_class"], 1)
        self.assertEqual(report["coverage"]["skipped_coordinate_mapping"], 1)

    def test_tie_auc_is_one_half(self):
        self.assertEqual(auc_in_window([1.0, 1.0, 1.0, 1.0], [True, True, False, False]), 0.5)

    def test_run_writes_deterministic_json_and_markdown(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "rows.jsonl"
            path.write_text("".join(json.dumps(row) + "\n" for row in self.rows()), encoding="utf-8")
            out = Path(directory) / "out"
            first = run_benchmark(path, out)
            first_json = (out / "report.json").read_bytes()
            second = run_benchmark(path, out)
            self.assertEqual(first, second)
            self.assertEqual((out / "report.json").read_bytes(), first_json)
            self.assertIn("| overall |", (out / "report.md").read_text(encoding="utf-8"))
            self.assertEqual(first["schema_id"], "baseevidence-behive-window-benchmark/1")
            self.assertTrue((out / "report.json").read_bytes().endswith(b"\n"))


if __name__ == "__main__":
    unittest.main()
