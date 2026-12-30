"""Empirical check of the repository's editing-window prior on measured BE-dataHIVE data.

The benchmark asks one narrow question: do measured per-position editing
fractions concentrate inside the repository's canonical SpCas9 CBE/ABE window
(4-8) more than outside it? A secondary CBE 4-7 grouping preserves the older
narrowed CGBE comparison. Window membership is a design heuristic, not an
efficiency prediction, and no sequence-context, abundance, chromatin or energy
terms are modelled here.
"""

from __future__ import annotations

import hashlib
import json
import math
import statistics
from pathlib import Path
from typing import Any

from baseevidence.audit import parse_json
from baseevidence.datasets import ROWS_NAME, validate_dataset_receipt

SCHEMA_ID = "baseevidence-behive-window-benchmark/1"
WINDOWS = {"CBE": (4, 8), "ABE": (4, 8)}
SECONDARY_CBE_WINDOW = (4, 7)
SUBFAMILY_WINDOWS: dict[str, tuple[int, int]] = {
    "ABE_canonical": (4, 8),
    "ABE_CP": (4, 12),
    "CBE_canonical": (4, 8),
    "CBE_CP": (4, 12),
    "CGBE": (4, 7),
}
SUBFAMILY_EDITABLE_BASE: dict[str, str] = {
    "ABE_canonical": "A",
    "ABE_CP": "A",
    "CBE_canonical": "C",
    "CBE_CP": "C",
    "CGBE": "C",
}
SUBFAMILY_PREFERRED_5P_MOTIF: dict[str, str] = {
    "ABE_canonical": "TA",
    "ABE_CP": "TA",
    "CBE_canonical": "TC",
    "CBE_CP": "TC",
    "CGBE": "TC",
}
READ_POSITIONS = tuple(range(1, 21))
COMPLEMENT = {"A": "T", "C": "G", "G": "C", "T": "A"}
LIMITS = [
    "Window membership is one geometric prior; it is not an efficiency prediction or a guide-ranking score.",
    "Only protospacer positions 1-20 with a non-null measured fraction are used; flanking Position_-11..0 and Position_21..30 are excluded.",
    "The sample is a deterministic fixed-offset stride (about 2000 rows per endpoint), not a uniform random sample; study and editor groups are descriptive, not population estimates.",
    "No abundance, sequence-context, chromatin, cell-state, PAM strength or energy terms are modelled.",
    "AUC here is P(in-window fraction > out-of-window fraction) with average ranks for ties; 0.5 is no discrimination.",
    "Top-level overall and by_editor_class tables are not filtered to the editor's editable base (preserving backward compatibility), so part of their window advantage reflects where editable bases occur; stratified_calibration filters strictly to A or C and separates canonical ABE/CBE, CGBE, and CP subfamilies.",
    "Study 3 reports percent in Position_n while other studies report fractions; the unit scale is decided once per study (any measured value above 1.0 marks the study as percent) and every record of a percent study is divided by 100. Pooling still mixes source scales and the grouped statistics remain descriptive, not population estimates.",
]


def reverse_complement(sequence: str) -> str:
    return "".join(COMPLEMENT.get(base, base) for base in reversed(sequence))


def editor_class(base_editor):
    """ABE* names are ABE; every other nonempty editor name is folded into CBE."""
    if not isinstance(base_editor, str) or not base_editor.strip():
        return None
    return "ABE" if base_editor.strip().upper().startswith("ABE") else "CBE"


def editor_subfamily(base_editor):
    """Separate canonical ABE/CBE from CGBE and circularly-permuted (CP) shifted-window editors."""
    if not isinstance(base_editor, str) or not base_editor.strip():
        return None
    upper = base_editor.strip().upper()
    if "CGBE" in upper:
        return "CGBE"
    if "CP" in upper:
        return "ABE_CP" if upper.startswith("ABE") else "CBE_CP"
    if upper.startswith("ABE"):
        return "ABE_canonical"
    return "CBE_canonical"


def _mismatches_within(left, right, limit=1):
    """Count substituted bases, stopping once limit is exceeded."""
    differences = 0
    for base, other in zip(left, right):
        if base != other:
            differences += 1
            if differences > limit:
                return differences
    return differences


def map_record(record):
    """Resolve the gRNA-relative 1-based coordinates without trusting protospace_position alone.

    In BE-dataHIVE, protospace_position indexes full_context_sequence (0-based),
    while the 40 nt sequence field is centred so the protospacer starts at
    offset 10. Position_n is 1-based from the gRNA 5' end. This function checks
    those claims directly and falls back to an explicit sequence search; a
    reverse-complement match flips the analysis sequence so position n always
    counts from the gRNA 5' end.

    Some rows carry a 5' extra G in the grna field (or one substituted base),
    so a clean single-mismatch placement at the expected offset is accepted
    before the reverse-complement and free search fallbacks.
    """
    grna, sequence = record.get("grna"), record.get("sequence")
    if not isinstance(grna, str) or not isinstance(sequence, str) or len(grna) != 20 or len(sequence) < 20:
        return {"category": "missing_fields"}
    if sequence == grna:
        return {"category": "grna_only_sequence", "sequence": sequence, "offset": 0}
    if len(sequence) >= 30 and sequence[10:30] == grna:
        return {"category": "expected_offset_holds", "sequence": sequence, "offset": 10}
    if len(sequence) >= 29 and sequence[9:29] == grna:
        return {"category": "off_by_one_minus", "sequence": sequence, "offset": 9}
    if len(sequence) >= 31 and sequence[11:31] == grna:
        return {"category": "off_by_one_plus", "sequence": sequence, "offset": 11}
    if len(sequence) >= 30 and _mismatches_within(sequence[10:30], grna) <= 1:
        return {"category": "expected_offset_one_mismatch", "sequence": sequence, "offset": 10}
    if len(sequence) == 20 and _mismatches_within(sequence, grna) <= 1:
        return {"category": "expected_offset_one_mismatch", "sequence": sequence, "offset": 0}
    rc = reverse_complement(sequence)
    if len(sequence) >= 30 and rc[10:30] == grna:
        return {"category": "reverse_complement", "sequence": rc, "offset": 10}
    index = sequence.find(grna)
    if index >= 0:
        return {"category": "found_elsewhere", "sequence": sequence, "offset": index}
    index = rc.find(grna)
    if index >= 0:
        return {"category": "reverse_complement_elsewhere", "sequence": rc, "offset": index}
    return {"category": "missing"}


def _average_ranks(values):
    order = sorted(range(len(values)), key=lambda index: values[index])
    ranks = [0.0] * len(values)
    start = 0
    while start < len(order):
        end = start
        while end + 1 < len(order) and values[order[end + 1]] == values[order[start]]:
            end += 1
        rank = (start + end) / 2.0 + 1.0
        for position in range(start, end + 1):
            ranks[order[position]] = rank
        start = end + 1
    return ranks


def auc_in_window(values, in_window):
    """Rank-based P(in-window > out-of-window), ties at average rank; None when a side is empty."""
    positives = sum(in_window)
    negatives = len(values) - positives
    if positives == 0 or negatives == 0:
        return None
    ranks = _average_ranks(values)
    rank_sum = sum(rank for rank, positive in zip(ranks, in_window) if positive)
    return (rank_sum - positives * (positives + 1) / 2.0) / (positives * negatives)


def cohens_d(inside, outside):
    if len(inside) < 2 or len(outside) < 2:
        return None
    pooled = ((len(inside) - 1) * statistics.variance(inside)
              + (len(outside) - 1) * statistics.variance(outside)) / (len(inside) + len(outside) - 2)
    if pooled <= 0:
        return None
    return (statistics.fmean(inside) - statistics.fmean(outside)) / math.sqrt(pooled)


def group_stats(observations):
    inside = [value for value, window in observations if window]
    outside = [value for value, window in observations if not window]
    return {
        "n_in_window": len(inside),
        "n_out_of_window": len(outside),
        "mean_in_window": statistics.fmean(inside) if inside else None,
        "mean_out_of_window": statistics.fmean(outside) if outside else None,
        "median_in_window": statistics.median(inside) if inside else None,
        "median_out_of_window": statistics.median(outside) if outside else None,
        "auc_in_window": auc_in_window([value for value, _ in observations], [window for _, window in observations]),
        "cohens_d": cohens_d(inside, outside),
    }


def build_report(records, rows_path, receipt=None):
    mapping = {}
    prepared = []
    skipped = {"editor_class": 0, "endpoint": 0, "coordinate_mapping": 0, "value": 0}
    per_class_mapping = {}
    literal_holds = 0
    offset_shifts = {}
    units = {}
    used_before = 0
    used_after = 0
    for record in records:
        if record.get("_endpoint") not in (None, "bystander"):
            skipped["endpoint"] += 1
            continue
        kind = editor_class(record.get("base_editor"))
        if kind is None:
            skipped["editor_class"] += 1
            continue
        grna, sequence, declared = record.get("grna"), record.get("sequence"), record.get("protospace_position")
        if isinstance(grna, str) and isinstance(sequence, str) and type(declared) is int and sequence[declared:declared + 20] == grna:
            literal_holds += 1
        mapped = map_record(record)
        category = mapped["category"]
        mapping[category] = mapping.get(category, 0) + 1
        per_class_mapping.setdefault(kind, {})
        per_class_mapping[kind][category] = per_class_mapping[kind].get(category, 0) + 1
        if category in ("missing", "missing_fields"):
            skipped["coordinate_mapping"] += 1
            continue
        used_after += 1
        if category != "expected_offset_one_mismatch":
            used_before += 1
        shift = mapped["offset"] - 10
        offset_shifts[shift] = offset_shifts.get(shift, 0) + 1
        measured = []
        for position in READ_POSITIONS:
            value = record.get(f"Position_{position}")
            if value is None:
                continue
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
                skipped["value"] += 1
                continue
            measured.append((position, float(value)))
        prepared.append({
            "kind": kind,
            "subfamily": editor_subfamily(record.get("base_editor")),
            "editor_name": str(record.get("base_editor")).strip(),
            "study": str(record.get("study_id")),
            "sequence": mapped["sequence"],
            "offset": mapped["offset"],
            "measured": measured,
        })

    study_scale = {}
    for item in prepared:
        study = item["study"]
        scale = study_scale.get(study, "fraction")
        if any(value > 1.0 for _, value in item["measured"]):
            scale = "percent"
        study_scale[study] = scale

    observations = []
    subfamily_unfiltered: dict[str, list[tuple[float, bool]]] = {}
    subfamily_editable: dict[str, list[tuple[float, bool]]] = {}
    editor_editable: dict[str, list[tuple[float, bool]]] = {}
    context_values: dict[str, dict[str, list[float]]] = {}
    pos_values: dict[str, dict[int, list[float]]] = {}

    for item in prepared:
        study = item["study"]
        over = any(value > 1.0 for _, value in item["measured"])
        counts = units.setdefault(study, {"records_fraction": 0, "records_percent": 0, "records_with_any_value_over_1": 0, "records_all_values_le_1": 0})
        counts[f"records_{'percent' if over else 'fraction'}"] += 1
        counts["records_with_any_value_over_1" if over else "records_all_values_le_1"] += 1
        divisor = 100.0 if study_scale[study] == "percent" else 1.0
        window = WINDOWS[item["kind"]]
        subfam = item["subfamily"]
        sub_win = SUBFAMILY_WINDOWS[subfam]
        target_base = SUBFAMILY_EDITABLE_BASE[subfam]
        seq = item["sequence"].upper()
        offset = item["offset"]
        protospacer = seq[offset : offset + 20]
        for position, value in item["measured"]:
            norm_value = value / divisor
            observations.append({
                "editor_class": item["kind"],
                "study": study,
                "position": position,
                "in_window": window[0] <= position <= window[1],
                "value": norm_value,
            })
            in_sub_win = sub_win[0] <= position <= sub_win[1]
            subfamily_unfiltered.setdefault(subfam, []).append((norm_value, in_sub_win))
            if len(protospacer) >= position and protospacer[position - 1] == target_base:
                subfamily_editable.setdefault(subfam, []).append((norm_value, in_sub_win))
                editor_editable.setdefault(item["editor_name"], []).append((norm_value, in_sub_win))
                pos_values.setdefault(subfam, {}).setdefault(position, []).append(norm_value)
                if in_sub_win:
                    abs_idx = offset + (position - 1)
                    prev_base = seq[abs_idx - 1] if abs_idx > 0 else ""
                    if prev_base in "ACGT":
                        motif = prev_base + target_base
                        context_values.setdefault(subfam, {}).setdefault(motif, []).append(norm_value)
    units_by_study = {
        study: {
            "scale": study_scale[study],
            "values_divided_by": 100 if study_scale[study] == "percent" else 1,
            "records_fraction": counts["records_fraction"],
            "records_percent": counts["records_percent"],
            "records_with_any_value_over_1": counts["records_with_any_value_over_1"],
            "records_all_values_le_1": counts["records_all_values_le_1"],
        }
        for study, counts in sorted(units.items())
    }
    all_by_class = {kind: [(item["value"], item["in_window"]) for item in observations if item["editor_class"] == kind]
                    for kind in sorted(WINDOWS)}
    cbe_positions = [(item["value"], item["position"]) for item in observations if item["editor_class"] == "CBE"]
    by_study = {}
    for item in observations:
        by_study.setdefault(item["study"], []).append((item["value"], item["in_window"]))

    context_priors: dict[str, Any] = {}
    for subfam in sorted(context_values):
        motif_map = context_values[subfam]
        preferred = SUBFAMILY_PREFERRED_5P_MOTIF[subfam]
        motifs_out = {}
        pref_obs: list[tuple[float, bool]] = []
        for motif, vals in sorted(motif_map.items()):
            motifs_out[motif] = {
                "n": len(vals),
                "mean": statistics.fmean(vals) if vals else None,
                "median": statistics.median(vals) if vals else None,
            }
            is_pref = motif == preferred
            pref_obs.extend((v, is_pref) for v in vals)
        context_priors[subfam] = {
            "preferred_motif": preferred,
            "motifs": motifs_out,
            "preferred_vs_other_in_window": group_stats(pref_obs),
        }

    per_position_mean_editable = {
        subfam: {
            str(pos): round(statistics.fmean(vals), 6)
            for pos, vals in sorted(positions.items())
            if vals
        }
        for subfam, positions in sorted(pos_values.items())
    }

    stratified_calibration = {
        "subfamily_windows_1based": {subfam: list(win) for subfam, win in sorted(SUBFAMILY_WINDOWS.items())},
        "subfamily_editable_base": dict(sorted(SUBFAMILY_EDITABLE_BASE.items())),
        "by_subfamily_unfiltered": [
            {"subfamily": subfam, "window_1based": list(SUBFAMILY_WINDOWS[subfam]), **group_stats(items)}
            for subfam, items in sorted(subfamily_unfiltered.items())
        ],
        "by_subfamily_editable_base": [
            {
                "subfamily": subfam,
                "editable_base": SUBFAMILY_EDITABLE_BASE[subfam],
                "window_1based": list(SUBFAMILY_WINDOWS[subfam]),
                **group_stats(items),
            }
            for subfam, items in sorted(subfamily_editable.items())
        ],
        "by_editor_editable_base": [
            {
                "editor": ed_name,
                "subfamily": editor_subfamily(ed_name),
                "editable_base": SUBFAMILY_EDITABLE_BASE[editor_subfamily(ed_name)],
                **group_stats(items),
            }
            for ed_name, items in sorted(editor_editable.items())
        ],
        "context_priors_in_window": context_priors,
        "per_position_mean_editable": per_position_mean_editable,
    }
    report = {
        "schema_id": SCHEMA_ID,
        "in_silico_only": True,
        "status": "window_prior_discrimination_reported_not_efficiency_prediction",
        "inputs": {
            "rows_path": Path(rows_path).as_posix(),
            "receipt_verified": receipt is not None,
            "receipt_warning": None if receipt else "no pinned dataset receipt verified; measured rows are unpinned",
            "rows_sha256": receipt.get("rows_sha256") if receipt else None,
            "receipt_row_count": receipt.get("row_count") if receipt else None,
            "receipt_retrieved_utc": receipt.get("retrieved_utc") if receipt else None,
        },
        "windows_1based": {**{kind: list(window) for kind, window in WINDOWS.items()},
                           "cbe_4_7": list(SECONDARY_CBE_WINDOW)},
        "coordinate_mapping": {
            "rule": "protospace_position indexes full_context_sequence 0-based; the 40 nt sequence is centred on the protospacer at offset 10; Position_n is 1-based from the gRNA 5' end. A single-substitution placement at the expected offset (10, or 0 for 20 nt rows) is accepted as expected_offset_one_mismatch before the reverse-complement and free-search fallbacks.",
            "counts": dict(sorted(mapping.items())),
            "literal_protospace_slice_holds": literal_holds,
            "found_offset_shift_from_10": dict(sorted(offset_shifts.items())),
            "by_editor_class": {kind: dict(sorted(counts.items())) for kind, counts in sorted(per_class_mapping.items())},
        },
        "coverage": {
            "records_total": len(records),
            "records_used": used_after,
            "records_used_before_mapping_fix": used_before,
            "records_used_before_mapping_fix_basis": "current used rows minus expected_offset_one_mismatch; the parent mapping rule was not re-run",
            "records_used_after_mapping_fix": used_after,
            "skipped_editor_class": skipped["editor_class"],
            "skipped_other_endpoint": skipped["endpoint"],
            "skipped_coordinate_mapping": skipped["coordinate_mapping"],
            "skipped_nonfinite_value": skipped["value"],
            "observations_in_window": sum(item["in_window"] for item in observations),
            "observations_out_of_window": sum(not item["in_window"] for item in observations),
        },
        "units_by_study": units_by_study,
        "overall": group_stats([(item["value"], item["in_window"]) for item in observations]),
        "by_editor_class": [{"editor_class": kind, **group_stats(items)} for kind, items in sorted(all_by_class.items())],
        "by_cbe_window": {
            "cbe_4_8": group_stats([(value, 4 <= position <= 8) for value, position in cbe_positions]),
            "cbe_4_7": group_stats([(value, 4 <= position <= 7) for value, position in cbe_positions]),
        },
        "by_study": [{"study_id": study, **group_stats(items)} for study, items in sorted(by_study.items())],
        "stratified_calibration": stratified_calibration,
        "interpretation": (
            "Means are unit-normalized per study: a study with any measured value above 1.0 is treated as percent and "
            "every record in that study is divided by 100, including its records whose own values stay at or below 1.0. "
            "Above 0.5 AUC means measured fractions are higher inside the heuristic window than outside; the effect is a "
            "sanity check on window geometry, not evidence that a window position guarantees editing."
        ),
        "limits": list(LIMITS),
    }
    return report


def load_records(path):
    records = []
    for number, line in enumerate(Path(path).read_bytes().splitlines(), 1):
        if not line.strip():
            continue
        record = parse_json(line)
        if not isinstance(record, dict):
            raise ValueError(f"row {number} is not a JSON object")
        records.append(record)
    if not records:
        raise ValueError("no rows to benchmark")
    return records


def format_markdown(report):
    lines = [
        "# BE-dataHIVE window-prior benchmark",
        "",
        "Measured per-position editing fractions versus the repository's heuristic windows "
        f"(CBE {report['windows_1based']['CBE'][0]}-{report['windows_1based']['CBE'][1]}, "
        f"ABE {report['windows_1based']['ABE'][0]}-{report['windows_1based']['ABE'][1]}; 1-based). "
        f"Secondary narrowed CBE window {report['windows_1based']['cbe_4_7'][0]}-"
        f"{report['windows_1based']['cbe_4_7'][1]} is kept for the CGBE comparison.",
        "",
        f"Rows: {report['coverage']['records_total']} read, "
        f"{report['coverage']['records_used_before_mapping_fix']} usable before and "
        f"{report['coverage']['records_used_after_mapping_fix']} usable after the one-mismatch mapping fix; "
        f"mapping {dict(sorted(report['coordinate_mapping']['counts'].items()))}.",
        "",
        "Detected units per study (a percent-scale study divides every record by 100): "
        + ", ".join(f"study {study}={entry['scale']} (fraction-classified rows {entry['records_fraction']}, "
                    f"percent-classified rows {entry['records_percent']}, values divided by {entry['values_divided_by']})"
                    for study, entry in report["units_by_study"].items())
        + ".",
        "",
        "| Group | n in | n out | mean in | mean out | median in | median out | AUC | Cohen's d |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]

    def row(label, stats):
        def number(value, digits=4):
            return "-" if value is None else f"{value:.{digits}f}"
        return (f"| {label} | {stats['n_in_window']} | {stats['n_out_of_window']} | "
                f"{number(stats['mean_in_window'])} | {number(stats['mean_out_of_window'])} | "
                f"{number(stats['median_in_window'])} | {number(stats['median_out_of_window'])} | "
                f"{number(stats['auc_in_window'], 3)} | {number(stats['cohens_d'], 3)} |")

    lines.append(row("overall", report["overall"]))
    for entry in report["by_editor_class"]:
        lines.append(row(f"editor class {entry['editor_class']}", entry))
    for key, stats in sorted(report["by_cbe_window"].items()):
        lines.append(row(f"CBE window {key}", stats))
    for entry in report["by_study"]:
        lines.append(row(f"study {entry['study_id']}", entry))

    strat = report.get("stratified_calibration") or {}
    if strat.get("by_subfamily_editable_base"):
        lines += [
            "",
            "## Stratified calibration (subfamily & editable-base filtered)",
            "",
            "Separates canonical ABE/CBE (4-8), CGBE (4-7), and circularly-permuted CP editors (4-12) and filters positions strictly to the editor's editable base (`A` or `C`).",
            "",
            "| Subfamily (base, window) | n in | n out | mean in | mean out | median in | median out | AUC | Cohen's d |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
        for entry in strat["by_subfamily_editable_base"]:
            win = entry["window_1based"]
            lines.append(row(f"{entry['subfamily']} ({entry['editable_base']}, {win[0]}-{win[1]})", entry))

    if strat.get("context_priors_in_window"):
        lines += [
            "",
            "## 5'-dinucleotide sequence-context priors (in-window editable bases)",
            "",
            "| Subfamily | Preferred motif | Preferred mean | Other mean | Motif AUC | Per-motif means |",
            "| --- | --- | ---: | ---: | ---: | --- |",
        ]
        for subfam, ctx in sorted(strat["context_priors_in_window"].items()):
            stats = ctx["preferred_vs_other_in_window"]
            m_in = "-" if stats["mean_in_window"] is None else f"{stats['mean_in_window']:.4f}"
            m_out = "-" if stats["mean_out_of_window"] is None else f"{stats['mean_out_of_window']:.4f}"
            m_auc = "-" if stats["auc_in_window"] is None else f"{stats['auc_in_window']:.3f}"
            breakdown = ", ".join(
                f"{m}={d['mean']:.4f} (n={d['n']})"
                for m, d in sorted(ctx["motifs"].items())
                if d["mean"] is not None
            )
            lines.append(f"| {subfam} | `{ctx['preferred_motif']}` | {m_in} | {m_out} | {m_auc} | {breakdown} |")

    lines += ["", report["interpretation"], "", "## Limits", ""]
    lines += [f"- {limit}" for limit in report["limits"]]
    return "\n".join(lines) + "\n"


def run_benchmark(rows_path, out_dir, receipt_path=None, verify_required=True):
    rows_path = Path(rows_path)
    receipt = None
    if receipt_path is not None:
        receipt_path = Path(receipt_path)
        receipt = parse_json(receipt_path.read_bytes())
        validate_dataset_receipt(receipt, receipt_path.name, base_dir=receipt_path.parent)
        if receipt["rows_sha256"] != hashlib.sha256(rows_path.read_bytes()).hexdigest():
            raise ValueError("rows file does not match the pinned receipt")
    elif verify_required:
        raise ValueError("a verified dataset receipt is required; pass receipt_path or verify_required=False")
    report = build_report(load_records(rows_path), rows_path, receipt=receipt)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
    (out_dir / "report.md").write_text(format_markdown(report), encoding="utf-8")
    return report


def _repo_root():
    for parent in Path(__file__).resolve().parents:
        if (parent / "pyproject.toml").is_file():
            return parent
    return Path(__file__).resolve().parents[2]


def default_paths():
    root = _repo_root()
    dataset = root / "data" / "datasets" / "be_datahive"
    return dataset / ROWS_NAME, dataset / "receipt-be-datahive.json", root / "results" / "behive-window-benchmark"
