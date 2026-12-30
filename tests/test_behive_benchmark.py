import json
import tempfile
import unittest
from pathlib import Path

from baseevidence.behive_benchmark import (
    auc_in_window,
    build_report,
    default_paths,
    editor_class,
    editor_subfamily,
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

    def test_five_prime_extra_g_is_accepted_as_one_mismatch(self):
        guide = "TTACAGATACGTCGCTAGGG"
        grna = "G" + guide[1:]
        sequence = "A" * 10 + guide + "C" * 10
        mapped = map_record({"grna": grna, "sequence": sequence})
        self.assertEqual(mapped["category"], "expected_offset_one_mismatch")
        self.assertEqual(mapped["offset"], 10)

    def test_short_one_substitution_sequence_is_accepted_at_offset_zero(self):
        grna = "ACGTTGCAAGTCCTAGGATG"
        sequence = "TCGTTGCAAGTCCTAGGATG"
        mapped = map_record({"grna": grna, "sequence": sequence})
        self.assertEqual(mapped["category"], "expected_offset_one_mismatch")
        self.assertEqual(mapped["offset"], 0)

    def test_two_substitutions_fall_through(self):
        grna = "ACGTTGCAAGTCCTAGGATG"
        sequence = "A" * 10 + "TCGTTGCAAGTCCTAGGATT" + "C" * 10
        self.assertEqual(map_record({"grna": grna, "sequence": sequence})["category"], "missing")

    def test_editor_class_prefix_rule(self):
        self.assertEqual(editor_class("ABE8e"), "ABE")
        self.assertEqual(editor_class("ABEmax"), "ABE")
        self.assertEqual(editor_class("BE4"), "CBE")
        self.assertEqual(editor_class("elgan-OPTI-CGBE"), "CBE")
        self.assertIsNone(editor_class(""))
        self.assertEqual(editor_subfamily("ABE8e"), "ABE_canonical")
        self.assertEqual(editor_subfamily("ABE-CP1040"), "ABE_CP")
        self.assertEqual(editor_subfamily("BE4"), "CBE_canonical")
        self.assertEqual(editor_subfamily("BE4-CP1028"), "CBE_CP")
        self.assertEqual(editor_subfamily("elgan-OPTI-CGBE"), "CGBE")
        self.assertIsNone(editor_subfamily(""))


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
        self.assertIn("expected_offset_one_mismatch", coverage["records_used_before_mapping_fix_basis"])
        self.assertEqual(report["coordinate_mapping"]["counts"]["reverse_complement"], 1)
        self.assertEqual(report["overall"]["n_in_window"], 20)
        self.assertEqual(report["overall"]["n_out_of_window"], 59)
        self.assertGreater(report["overall"]["auc_in_window"], 0.9)
        self.assertGreater(report["overall"]["mean_in_window"], report["overall"]["mean_out_of_window"])
        by_class = {entry["editor_class"]: entry for entry in report["by_editor_class"]}
        self.assertEqual((by_class["CBE"]["n_in_window"], by_class["CBE"]["n_out_of_window"]), (15, 44))
        self.assertEqual((by_class["ABE"]["n_in_window"], by_class["ABE"]["n_out_of_window"]), (5, 15))
        self.assertEqual(report["windows_1based"]["CBE"], [4, 8])
        self.assertEqual(report["by_cbe_window"]["cbe_4_8"]["n_in_window"], 15)
        self.assertEqual(report["by_cbe_window"]["cbe_4_7"]["n_in_window"], 12)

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

    def test_percent_rows_are_normalized_before_observation(self):
        percent = record("ACGTTGCAAGTCCTAGGATG", "BE4", 7, 80.0, 10.0)
        fraction = record("TTTTCCCCAAAAGGGGTTTT", "BE4", 8, 0.8, 0.1)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "rows.jsonl"
            path.write_text("".join(json.dumps(row) + "\n" for row in (percent, fraction)), encoding="utf-8")
            report = build_report(load_records(path), path)
        self.assertEqual(report["units_by_study"]["7"]["scale"], "percent")
        self.assertEqual(report["units_by_study"]["7"]["values_divided_by"], 100)
        self.assertEqual(report["units_by_study"]["8"]["scale"], "fraction")
        self.assertAlmostEqual(report["overall"]["mean_in_window"], 0.8)
        self.assertAlmostEqual(report["overall"]["mean_out_of_window"], 0.1)
        self.assertEqual(report["overall"]["auc_in_window"], 1.0)

    def test_scale_is_decided_per_study_not_per_record(self):
        high = record("ACGTTGCAAGTCCTAGGATG", "BE4", 9, 80.0, 10.0)
        low = record("TTTTCCCCAAAAGGGGTTTT", "BE4", 9, 0.8, 0.1)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "rows.jsonl"
            path.write_text("".join(json.dumps(row) + "\n" for row in (high, low)), encoding="utf-8")
            report = build_report(load_records(path), path)
        units = report["units_by_study"]["9"]
        self.assertEqual(units["scale"], "percent")
        self.assertEqual(units["values_divided_by"], 100)
        self.assertEqual(units["records_with_any_value_over_1"], 1)
        self.assertEqual(units["records_all_values_le_1"], 1)
        self.assertEqual(units["records_percent"], 1)
        self.assertEqual(units["records_fraction"], 1)
        self.assertAlmostEqual(report["overall"]["mean_in_window"], (0.8 + 0.008) / 2)
        self.assertAlmostEqual(report["overall"]["mean_out_of_window"], (0.1 + 0.001) / 2)
        self.assertEqual(report["overall"]["auc_in_window"], 0.75)

    def test_default_paths_use_the_renamed_receipt(self):
        _, receipt, _ = default_paths()
        self.assertEqual(receipt.name, "receipt-be-datahive.json")

    def test_tie_auc_is_one_half(self):
        self.assertEqual(auc_in_window([1.0, 1.0, 1.0, 1.0], [True, True, False, False]), 0.5)

    def test_run_writes_deterministic_json_and_markdown(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "rows.jsonl"
            path.write_text("".join(json.dumps(row) + "\n" for row in self.rows()), encoding="utf-8")
            out = Path(directory) / "out"
            first = run_benchmark(path, out, verify_required=False)
            first_json = (out / "report.json").read_bytes()
            second = run_benchmark(path, out, verify_required=False)
            self.assertEqual(first, second)
            self.assertEqual((out / "report.json").read_bytes(), first_json)
            self.assertIn("| overall |", (out / "report.md").read_text(encoding="utf-8"))
            self.assertEqual(first["schema_id"], "baseevidence-behive-window-benchmark/1")
            self.assertTrue((out / "report.json").read_bytes().endswith(b"\n"))

    def test_stratified_calibration_subfamilies_editable_base_and_context_priors(self):
        # Construct records with TC vs AC in-window cytosines for canonical CBE, CGBE, and CP-CBE
        # Position 4=C preceded by T (pos 3=T) -> TC high (0.9); Position 6=C preceded by A (pos 5=A) -> AC low (0.2)
        grna_cbe = "GGTCTACGGGGGTTTTTTTT"  # pos 4='C'(prev T -> TC), pos 6='C'? wait: 1G 2G 3T 4C 5T 6A 7C...
        # 1:G 2:G 3:T 4:C 5:A 6:C 7:G 8:G 9:G 10:G 11:T 12:C 13:G 14:G 15:G 16:G 17:G 18:G 19:G 20:G
        grna_cbe = "GGTCACGGGGTCGGGGGGGG"
        row_cbe = record(grna_cbe, "BE4", 1, 0.2, 0.05)
        row_cbe["Position_4"] = 0.9  # TC in window
        row_cbe["Position_6"] = 0.2  # AC in window
        row_cgbe = record(grna_cbe, "A3G-CGBE", 1, 0.3, 0.02)
        row_cp = record(grna_cbe, "BE4-CP1028", 1, 0.4, 0.05)
        row_cp["Position_12"] = 0.8  # shifted window 4-12
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "strat.jsonl"
            path.write_text("".join(json.dumps(r) + "\n" for r in (row_cbe, row_cgbe, row_cp)), encoding="utf-8")
            report = build_report(load_records(path), path)
        strat = report["stratified_calibration"]
        by_sub = {entry["subfamily"]: entry for entry in strat["by_subfamily_editable_base"]}
        self.assertEqual(set(by_sub), {"CBE_canonical", "CGBE", "CBE_CP"})
        # Only C positions (pos 4, 6, 12 -> 2 in window 4-8, 1 out for CBE_canonical; 3 in window 4-12 for CBE_CP)
        self.assertEqual((by_sub["CBE_canonical"]["n_in_window"], by_sub["CBE_canonical"]["n_out_of_window"]), (2, 1))
        self.assertEqual((by_sub["CBE_CP"]["n_in_window"], by_sub["CBE_CP"]["n_out_of_window"]), (3, 0))
        ctx = strat["context_priors_in_window"]["CBE_canonical"]
        self.assertEqual(ctx["preferred_motif"], "TC")
        self.assertAlmostEqual(ctx["motifs"]["TC"]["mean"], 0.9)
        self.assertAlmostEqual(ctx["motifs"]["AC"]["mean"], 0.2)
        self.assertEqual(ctx["preferred_vs_other_in_window"]["auc_in_window"], 1.0)


if __name__ == "__main__":
    unittest.main()
