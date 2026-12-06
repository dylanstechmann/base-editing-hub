"""Batch multi-target strategy triage pipeline (JSON / CSV input -> ranked JSON + RFC-4180 CSV)."""

from __future__ import annotations

import csv
import io
from pathlib import Path
from typing import Any, Sequence

from baseevidence.audit import parse_json
from baseevidence.delivery import DELIVERY_TISSUES
from baseevidence.prime_editing import analyze_prime_site
from baseevidence.reversible_editors import analyze_adar_rna, analyze_promoter_crispri_a
from baseevidence.site_analysis import analyze_site, get_locus
from baseevidence.strategy import infer_default_tissue, recommend_strategy

SCHEMA_ID = "baseevidence-batch-triage/1"

BATCH_CSV_COLUMNS: tuple[str, ...] = (
    "id",
    "locus",
    "tissue",
    "require_reversible",
    "chemistry",
    "recommended_modality",
    "top_delivery_vehicle",
    "top_delivery_tier",
    "sequence_fit_tier",
    "base_editor_candidates",
    "zero_bystander_candidates",
    "best_base_editor",
    "best_base_protospacer",
    "best_base_pam",
    "prime_candidates",
    "prime_warning_free_candidates",
    "silent_helper_count",
    "adar_triplet",
    "crispri_candidates",
    "key_bottleneck",
)


def _parse_bool(raw: Any, *, field_name: str) -> bool | None:
    if raw is None:
        return None
    if isinstance(raw, bool):
        return raw
    if isinstance(raw, str):
        val = raw.strip().lower()
        if val == "":
            return None
        if val in ("true", "1", "yes"):
            return True
        if val in ("false", "0", "no"):
            return False
    raise ValueError(f"Invalid boolean value for {field_name}: {raw!r}")


def _parse_opt_int(raw: Any, *, field_name: str) -> int | None:
    if raw is None:
        return None
    if isinstance(raw, bool):
        raise ValueError(f"Invalid integer value for {field_name}: {raw!r}")
    if isinstance(raw, int):
        return raw
    if isinstance(raw, str):
        val = raw.strip()
        if val == "":
            return None
        try:
            return int(val)
        except ValueError as exc:
            raise ValueError(f"Invalid integer value for {field_name}: {raw!r}") from exc
    raise ValueError(f"Invalid integer value for {field_name}: {raw!r}")


def parse_batch_csv_text(text: str) -> list[dict[str, Any]]:
    """Parse CSV text into normalized target-row dicts."""
    lines = [ln for ln in text.splitlines() if ln.strip() and not ln.lstrip().startswith("#")]
    if not lines:
        raise ValueError("Batch CSV input is empty")
    reader = csv.DictReader(lines)
    if not reader.fieldnames:
        raise ValueError("Batch CSV input is missing a header row")
    rows: list[dict[str, Any]] = []
    for idx, raw_row in enumerate(reader, start=1):
        row = {str(k).strip(): (v.strip() if isinstance(v, str) else v) for k, v in raw_row.items() if k is not None}
        if not any(v not in (None, "") for v in row.values()):
            continue
        item: dict[str, Any] = {}
        if row.get("id"):
            item["id"] = row["id"]
        if row.get("locus"):
            item["locus"] = row["locus"]
        if row.get("sequence"):
            item["sequence"] = row["sequence"]
        pos = _parse_opt_int(row.get("position"), field_name=f"row {idx} position")
        if pos is not None:
            item["position"] = pos
        if "alt" in row and row["alt"] != "":
            item["alt"] = row["alt"]
        elif "alt" in row and row.get("sequence") and not row.get("locus"):
            item["alt"] = ""
        frame = _parse_opt_int(row.get("frame"), field_name=f"row {idx} frame")
        if frame is not None:
            item["frame"] = frame
        if row.get("coding_strand"):
            item["coding_strand"] = row["coding_strand"]
        tss = _parse_opt_int(row.get("tss_position"), field_name=f"row {idx} tss_position")
        if tss is not None:
            item["tss_position"] = tss
        if row.get("gene_strand"):
            item["gene_strand"] = row["gene_strand"]
        if row.get("tissue"):
            item["tissue"] = row["tissue"]
        rev = _parse_bool(row.get("require_reversible"), field_name=f"row {idx} require_reversible")
        if rev is not None:
            item["require_reversible"] = rev
        rows.append(item)
    if not rows:
        raise ValueError("Batch CSV input contained no target rows")
    return rows


def load_batch_targets(path: str | Path) -> list[dict[str, Any]]:
    """Load target rows from a JSON (.json) or CSV (.csv) file."""
    target_path = Path(path)
    if not target_path.is_file():
        raise ValueError(f"Batch input file not found: {target_path}")
    suffix = target_path.suffix.lower()
    if suffix == ".csv":
        return parse_batch_csv_text(target_path.read_text(encoding="utf-8"))
    raw = parse_json(target_path.read_bytes())
    if isinstance(raw, dict):
        if not isinstance(raw.get("targets"), list):
            raise ValueError("Batch JSON object must contain a 'targets' list")
        items = raw["targets"]
    elif isinstance(raw, list):
        items = raw
    else:
        raise ValueError("Batch JSON input must be a list of targets or an object with a 'targets' list")
    if not items:
        raise ValueError("Batch input contains no targets")
    for idx, item in enumerate(items, start=1):
        if not isinstance(item, dict):
            raise ValueError(f"Batch target #{idx} must be a JSON object")
    return items


def run_batch_triage(
    targets: Sequence[dict[str, Any]],
    *,
    default_tissue: str | None = None,
    default_require_reversible: bool = False,
    epeg_motif: str | None = "tevopreQ1",
) -> dict[str, Any]:
    """Run unified strategy triage and guide counts across a batch of target variants."""
    if not targets:
        raise ValueError("targets must be a non-empty sequence")
    if default_tissue is not None and default_tissue not in DELIVERY_TISSUES:
        raise ValueError(f"Unknown default_tissue '{default_tissue}'. Expected one of: {', '.join(sorted(DELIVERY_TISSUES))}")

    results: list[dict[str, Any]] = []
    counts_by_mod: dict[str, int] = {}
    counts_by_tier: dict[str, int] = {}
    rev_count = 0

    for idx, spec in enumerate(targets, start=1):
        if not isinstance(spec, dict):
            raise ValueError(f"Batch target #{idx} must be a mapping")
        locus_id = spec.get("locus")
        if locus_id is not None and not isinstance(locus_id, str):
            raise ValueError(f"Batch target #{idx} 'locus' must be a string")
        locus_id = locus_id.strip() if isinstance(locus_id, str) and locus_id.strip() else None

        row_id = str(spec.get("id") or locus_id or f"target_{idx}").strip()
        row_rev_opt = _parse_bool(spec.get("require_reversible"), field_name=f"{row_id}.require_reversible")
        row_rev = default_require_reversible if row_rev_opt is None else row_rev_opt
        if row_rev:
            rev_count += 1

        row_tissue = spec.get("tissue")
        if isinstance(row_tissue, str):
            row_tissue = row_tissue.strip() or None
        elif row_tissue is not None:
            raise ValueError(f"Invalid tissue for {row_id}: {row_tissue!r}")

        if locus_id is not None:
            loc = get_locus(locus_id)
            seq_val = spec.get("sequence") if spec.get("sequence") is not None else loc["starting_sequence"]
            pos_val = _parse_opt_int(spec.get("position"), field_name=f"{row_id}.position")
            if pos_val is None:
                pos_val = loc["position"]
            alt_val = spec.get("alt") if spec.get("alt") is not None else loc["target_alt"]
            frame_val = _parse_opt_int(spec.get("frame"), field_name=f"{row_id}.frame")
            if frame_val is None:
                frame_val = loc.get("frame")
            cs_val = spec.get("coding_strand") or loc.get("coding_strand", "+")
            tss_val = _parse_opt_int(spec.get("tss_position"), field_name=f"{row_id}.tss_position")
            if tss_val is None:
                tss_val = loc.get("tss_position")
            gs_val = spec.get("gene_strand") or loc.get("gene_strand", "+")
            tissue_val = row_tissue or default_tissue or infer_default_tissue(loc)
        else:
            seq_val = spec.get("sequence")
            pos_val = _parse_opt_int(spec.get("position"), field_name=f"{row_id}.position")
            alt_val = spec.get("alt")
            if seq_val is None or pos_val is None or alt_val is None:
                raise ValueError(f"Target '{row_id}' must declare either 'locus' or all of 'sequence', 'position', and 'alt'")
            frame_val = _parse_opt_int(spec.get("frame"), field_name=f"{row_id}.frame")
            cs_val = spec.get("coding_strand") or "+"
            tss_val = _parse_opt_int(spec.get("tss_position"), field_name=f"{row_id}.tss_position")
            gs_val = spec.get("gene_strand") or "+"
            tissue_val = row_tissue or default_tissue or "ex_vivo_cells"

        strat = recommend_strategy(
            locus_id=locus_id,
            sequence=seq_val,
            position=pos_val,
            alt=alt_val,
            frame=frame_val,
            coding_strand=cs_val,
            tss_position=tss_val,
            gene_strand=gs_val,
            tissue=tissue_val,
            require_reversible=row_rev,
            epeg_motif=epeg_motif,
        )
        top_opt = strat["ranked_options"][0]

        is_single_alt = len(str(alt_val).strip()) == 1
        chemistry = "indel"
        be_total = 0
        be_zero = 0
        best_be_editor = None
        best_be_proto = None
        best_be_pam = None
        if is_single_alt:
            site_rep = analyze_site(seq_val, position=pos_val, alt=alt_val, frame=frame_val, coding_strand=cs_val)
            chemistry = site_rep["chemistry"]
            be_total = site_rep["summary"]["total_candidates"]
            be_zero = site_rep["summary"]["zero_bystander_candidates"]
            if site_rep["candidates"]:
                top_be = site_rep["candidates"][0]
                best_be_editor = top_be["editor"]
                best_be_proto = top_be["protospacer"]
                best_be_pam = top_be["pam"]

        prime_rep = analyze_prime_site(
            seq_val,
            position=pos_val,
            alt=alt_val,
            epeg_motif=epeg_motif,
            frame=frame_val,
            coding_strand=cs_val,
        )
        pe_total = prime_rep["summary"]["total_candidates"]
        pe_clean = prime_rep["summary"]["warning_free_candidates"]
        silent_helpers = len(prime_rep["candidates"][0].get("silent_helper_mutations", [])) if prime_rep["candidates"] else 0

        clean_seq = "".join(str(seq_val).split()).upper()
        ref_base = clean_seq[pos_val - 1]
        adar_triplet = None
        if is_single_alt and ((cs_val == "+" and ref_base == "A") or (cs_val == "-" and ref_base == "T")):
            adar_rep = analyze_adar_rna(seq_val, position=pos_val, frame=frame_val, coding_strand=cs_val, shield_bystanders=True)
            adar_triplet = adar_rep["triplet_context"]

        crispri_count = None
        if tss_val is not None:
            prom_rep = analyze_promoter_crispri_a(seq_val, tss_position=tss_val, mode="crispri", gene_strand=gs_val)
            crispri_count = prom_rep["summary"]["total_candidates"]

        rec_mod = strat["recommended_modality"]
        deliv_tier = strat["top_delivery_tier"]
        counts_by_mod[rec_mod] = counts_by_mod.get(rec_mod, 0) + 1
        counts_by_tier[deliv_tier] = counts_by_tier.get(deliv_tier, 0) + 1

        results.append(
            {
                "id": row_id,
                "locus": locus_id,
                "tissue": tissue_val,
                "require_reversible": row_rev,
                "chemistry": chemistry,
                "recommended_modality": rec_mod,
                "recommended_modality_name": strat["recommended_modality_name"],
                "top_delivery_vehicle": strat["top_delivery_vehicle"],
                "top_delivery_vehicle_name": top_opt["top_delivery_vehicle_name"],
                "top_delivery_tier": deliv_tier,
                "sequence_fit_tier": top_opt["sequence_fit_tier"],
                "base_editor_candidates": be_total,
                "zero_bystander_candidates": be_zero,
                "best_base_editor": best_be_editor,
                "best_base_protospacer": best_be_proto,
                "best_base_pam": best_be_pam,
                "prime_candidates": pe_total,
                "prime_warning_free_candidates": pe_clean,
                "silent_helper_count": silent_helpers,
                "adar_triplet": adar_triplet,
                "crispri_candidates": crispri_count,
                "key_bottleneck": strat["key_bottleneck"],
            }
        )

    return {
        "schema_id": SCHEMA_ID,
        "in_silico_and_literature_only": True,
        "inputs": {
            "target_count": len(results),
            "default_tissue": default_tissue,
            "default_require_reversible": default_require_reversible,
            "epeg_motif": epeg_motif,
        },
        "summary": {
            "total_targets": len(results),
            "reversible_required_count": rev_count,
            "counts_by_recommended_modality": dict(sorted(counts_by_mod.items())),
            "counts_by_delivery_tier": dict(sorted(counts_by_tier.items())),
        },
        "results": results,
    }


def format_batch_csv(report: dict[str, Any]) -> str:
    """Serialize a batch triage report into RFC-4180 CSV with LF line endings."""
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(BATCH_CSV_COLUMNS)
    for row in report["results"]:
        writer.writerow(["" if row.get(col) is None else row[col] for col in BATCH_CSV_COLUMNS])
    return buf.getvalue()
