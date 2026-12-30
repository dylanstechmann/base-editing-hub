"""Shared bounded I/O, validation, arithmetic, and evidence-gate helpers for Waves 11-15 simulators.

Pure Python 3.11+ standard-library helper module shared across clonal_dynamics,
spatial_clonal_dynamics, epigenetic_dynamics, epigenetic_calibration, and
pigmentation_dynamics.
"""

from __future__ import annotations

import json
import math
from collections.abc import Collection, Mapping, Sequence
from decimal import Decimal, localcontext
from pathlib import Path
from typing import Any

from ._strict_json import (
    DEFAULT_MAX_JSON_NESTING,
    CanonicalWriter,
    bounded_repr,
    contains_surrogate,
    emit_canonical,
    loads_strict_json,
    read_regular_bounded,
    validate_json_limits,
)

DEFAULT_MAX_SIMULATOR_NODES = 5_000_000
DEFAULT_MAX_INT_DIGITS = 4_000
DEFAULT_MAX_DECIMAL_DIGITS = 4_000
DEFAULT_MAX_COUNT = 1_000_000_000_000_000
ACTIVE_ID_JSON_DELIMITER_BYTES = 4
GRID_TOLERANCE = 1e-9
LN2 = math.log(2.0)

CLONE_ROLES = (
    "resident",
    "preexisting_somatic",
    "intended_clean",
    "unintended_bystander",
    "unintended_off_target",
    "other_engineered",
)


def load_simulator_json(
    path: str | Path,
    *,
    max_bytes: int,
    label: str,
    nesting_error: str | None = None,
) -> dict[str, Any]:
    """Read a bounded regular UTF-8 JSON file and parse strictly without recursion bombs."""
    raw = read_regular_bounded(path, max_bytes, label)
    try:
        document = loads_strict_json(
            raw,
            label,
            parse_mode="float",
            max_nesting=DEFAULT_MAX_JSON_NESTING,
            max_nodes=DEFAULT_MAX_SIMULATOR_NODES,
            max_int_digits=DEFAULT_MAX_INT_DIGITS,
            max_decimal_digits=DEFAULT_MAX_DECIMAL_DIGITS,
        )
    except RecursionError as error:
        raise ValueError(nesting_error or f"{label} JSON nesting is too deep") from error
    except ValueError as error:
        if "JSON nesting" in str(error):
            raise ValueError(nesting_error or f"{label} JSON nesting is too deep") from error
        raise
    if not isinstance(document, dict):
        raise ValueError(f"{label} must be a JSON object")
    return document


def validate_simulator_input_limits(
    document: Any,
    label: str,
    *,
    max_nesting: int = DEFAULT_MAX_JSON_NESTING,
    max_nodes: int = DEFAULT_MAX_SIMULATOR_NODES,
    nesting_error: str | None = None,
) -> None:
    """Enforce O(depth) nesting and node limits on in-memory simulator inputs."""
    try:
        validate_json_limits(
            document,
            label,
            max_nesting=max_nesting,
            max_nodes=max_nodes,
        )
    except RecursionError as error:
        raise ValueError(nesting_error or f"{label} JSON nesting is too deep") from error
    except ValueError as error:
        message = str(error)
        if "JSON nesting" in message:
            raise ValueError(nesting_error or f"{label} JSON nesting is too deep") from error
        if "object keys must be Unicode-scalar strings" in message:
            raise ValueError(f"{label} must be an object with string keys") from error
        raise


def encode_simulator_report(report: Mapping[str, Any], *, max_bytes: int, label: str) -> bytes:
    """Stream deterministic strict-finite ASCII JSON with indent=2, aborting at *max_bytes*."""
    if max_bytes < 1:
        raise ValueError(f"{label} exceeds {max_bytes} serialized bytes")
    writer = CanonicalWriter(
        max_bytes,
        ensure_ascii=True,
        indent=2,
        label=label,
    )
    emit_canonical(report, writer, max_nesting=DEFAULT_MAX_JSON_NESTING)
    writer.write(b"\n")
    return writer.finish()


def require_mapping(value: Any, name: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping) or any(
        not isinstance(key, str) or contains_surrogate(key) for key in value
    ):
        raise ValueError(f"{name} must be an object with string keys")
    return value


def require_sequence(value: Any, name: str) -> Sequence[Any]:
    if isinstance(value, (str, bytes, bytearray)) or not isinstance(value, Sequence):
        raise ValueError(f"{name} must be a sequence")
    return value


def require_keys(
    value: Mapping[str, Any],
    *,
    required: Collection[str],
    optional: Collection[str] = frozenset(),
    name: str,
) -> None:
    required_set = set(required)
    allowed_set = required_set | set(optional)
    missing = sorted(required_set - value.keys())
    unknown = sorted(value.keys() - allowed_set)
    if missing:
        raise ValueError(f"{name} is missing required field(s): {', '.join(missing)}")
    if unknown:
        sample = ", ".join(bounded_repr(key) for key in unknown[:8])
        if len(unknown) > 8:
            sample = f"{sample} ({len(unknown) - 8} omitted; {len(unknown)} total)"
        raise ValueError(f"{name} has unknown field(s): {sample}")


def bounded_missing_extra_message(
    prefix: str,
    missing: Collection[str],
    extra: Collection[str],
) -> str:
    missing_list = [bounded_repr(key) for key in sorted(missing)[:8]]
    extra_list = [bounded_repr(key) for key in sorted(extra)[:8]]
    return f"{prefix} (missing={missing_list}, unknown={extra_list})"


def require_text(value: Any, name: str, *, maximum: int = 200, allow_empty: bool = False) -> str:
    if not isinstance(value, str) or contains_surrogate(value) or (not allow_empty and not value.strip()):
        raise ValueError(f"{name} must be a {'string' if allow_empty else 'nonempty string'}")
    if len(value) > maximum:
        raise ValueError(f"{name} exceeds {maximum} characters")
    return value


def require_number(value: Any, name: str) -> float:
    if type(value) not in (int, float):
        raise ValueError(f"{name} must be a finite number (booleans are not numbers)")
    try:
        number = float(value)
    except (OverflowError, ValueError) as error:
        raise ValueError(f"{name} must be a finite number") from error
    if not math.isfinite(number):
        raise ValueError(f"{name} must be a finite number (booleans are not numbers)")
    return number


def require_fraction(value: Any, name: str) -> float:
    number = require_number(value, name)
    if not 0.0 <= number <= 1.0:
        raise ValueError(f"{name} must be between 0 and 1")
    return number


def require_nonnegative(value: Any, name: str) -> float:
    number = require_number(value, name)
    if number < 0.0:
        raise ValueError(f"{name} must be nonnegative")
    return number


def require_boolean(value: Any, name: str) -> bool:
    if type(value) is not bool:
        raise ValueError(f"{name} must be a boolean")
    return value


def require_count(value: Any, name: str, *, nullable: bool = False) -> int | None:
    if nullable and value is None:
        return None
    if type(value) is not int or not 0 <= value <= DEFAULT_MAX_COUNT:
        qualifier = "null or " if nullable else ""
        raise ValueError(f"{name} must be {qualifier}an integer from 0 to {DEFAULT_MAX_COUNT}")
    return value


def grid_index(
    value: float,
    step: float,
    name: str,
    *,
    step_field: str = "step_years",
) -> int:
    quotient = value / step
    if not math.isfinite(quotient):
        raise ValueError(f"{name} / {step_field} must be a finite grid index")
    nearest = round(quotient)
    if not math.isclose(quotient, nearest, rel_tol=0.0, abs_tol=GRID_TOLERANCE):
        raise ValueError(f"{name} must align with the {step_field} grid")
    return int(nearest)


def validate_time_grid(
    horizon_value: Any,
    step_value: Any,
    *,
    horizon_field: str,
    step_field: str,
    max_horizon: float,
    max_steps: int,
) -> tuple[float, float, int]:
    horizon = require_number(horizon_value, horizon_field)
    step = require_number(step_value, step_field)
    if not 0.0 < horizon <= max_horizon:
        raise ValueError(f"{horizon_field} must be greater than 0 and at most {max_horizon}")
    if not 0.0 < step <= horizon:
        raise ValueError(f"{step_field} must be greater than 0 and no greater than {horizon_field}")
    step_count = grid_index(horizon, step, horizon_field, step_field=step_field)
    if not 1 <= step_count <= max_steps:
        raise ValueError(f"{horizon_field} / {step_field} must produce 1..{max_steps} steps")
    return horizon, step, step_count


def validate_window_bounds(
    window: Mapping[str, Any],
    *,
    horizon: float,
    step: float,
    step_count: int,
    name: str,
    horizon_field: str,
    step_field: str,
) -> tuple[float, float, int, int]:
    start = require_number(window["start_year"] if "start_year" in window else window["start_time"], f"{name}.start")
    end = require_number(window["end_year"] if "end_year" in window else window["end_time"], f"{name}.end")
    start_key = "start_year" if "start_year" in window else "start_time"
    end_key = "end_year" if "end_year" in window else "end_time"
    if start < 0.0 or end > horizon or not start < end:
        raise ValueError(f"{name} requires 0 <= {start_key} < {end_key} <= {horizon_field}")
    start_step = grid_index(start, step, f"{name}.{start_key}", step_field=step_field)
    end_step = grid_index(end, step, f"{name}.{end_key}", step_field=step_field)
    if not 0 <= start_step < end_step <= step_count:
        raise ValueError(f"{name} boundaries must describe a nonempty aligned interval")
    return start, end, start_step, end_step


def log_sum_exp(
    values: Sequence[float | None],
    *,
    error_message: str = "log-sum-exp produced a non-finite value",
) -> float | None:
    """Return a finite log sum, or None only when every input is structural zero."""
    present = [value for value in values if value is not None]
    if not present:
        return None
    maximum = max(present)
    total = math.fsum(math.exp(value - maximum) for value in present)
    result = maximum + math.log(total)
    if not math.isfinite(result):
        raise ValueError(error_message)
    return result


def linear_from_log(log_value: float | None, *, null_for_none: bool = False) -> tuple[float | None, bool]:
    """Return linear display value and whether a positive state underflowed to zero."""
    if log_value is None:
        return (None if null_for_none else 0.0), False
    linear = math.exp(log_value)
    return linear, linear == 0.0


def role_log_totals(
    clones: Sequence[Mapping[str, Any]],
    log_values: Sequence[float | None],
) -> dict[str, float | None]:
    return {
        role: log_sum_exp([
            log_value
            for clone, log_value in zip(clones, log_values, strict=True)
            if clone["role"] == role
        ])
        for role in CLONE_ROLES
    }


def log2_difference(final: float, initial: float) -> float | int:
    """Compute a finite base-2 log ratio without requiring a linear ratio."""
    log_ratio = final - initial
    if math.isfinite(log_ratio):
        result = log_ratio / LN2
        if math.isfinite(result):
            return result
    scale = max(1.0, abs(final), abs(initial))
    result = ((final / scale) / LN2 - (initial / scale) / LN2) * scale
    if math.isfinite(result):
        return result
    with localcontext() as context:
        context.prec = 80
        exact = (Decimal.from_float(final) - Decimal.from_float(initial)) / Decimal.from_float(LN2)
        as_float = float(exact)
        return as_float if math.isfinite(as_float) else int(exact)


def comparison_delta(
    current_linear: float | None,
    reference_linear: float | None,
    current_log: float | None,
    reference_log: float | None,
    current_underflow: bool,
    reference_underflow: bool,
    *,
    null_linear_status: str | None = None,
) -> dict[str, Any]:
    """Compare display fractions without hiding underflowed log-state changes."""
    log2_ratio = (
        log2_difference(current_log, reference_log)
        if current_log is not None and reference_log is not None
        else None
    )
    if null_linear_status is not None and (current_linear is None or reference_linear is None):
        return {
            "linear_delta": None,
            "status": null_linear_status,
            "log2_ratio": log2_ratio,
        }
    underflowed = current_underflow or reference_underflow
    assert current_linear is not None and reference_linear is not None
    return {
        "linear_delta": None if underflowed else current_linear - reference_linear,
        "status": "underflowed_operand" if underflowed else "defined",
        "log2_ratio": log2_ratio,
    }


def preflight_active_id_budgets(
    window_collections: Sequence[Sequence[Mapping[str, Any]]],
    *,
    max_references: int,
    max_json_bytes: int,
    max_characters: int | None = None,
    reference_error: str | None = None,
    character_error: str | None = None,
    json_bytes_error: str | None = None,
) -> dict[str, int]:
    """Count sampled active-ID references, characters, and JSON bytes without building samples."""
    references = 0
    characters = 0
    json_bytes = 0
    for windows in window_collections:
        for window in windows:
            sampled_references = window["end_step"] - window["start_step"]
            references += sampled_references
            window_id = window["id"]
            characters += len(window_id) * sampled_references
            encoded_id_bytes = len(json.dumps(window_id, ensure_ascii=True))
            json_bytes += sampled_references * (encoded_id_bytes + ACTIVE_ID_JSON_DELIMITER_BYTES)
    if references > max_references:
        raise ValueError(
            reference_error
            or f"sampled active-ID reference budget exceeds {max_references} across scenarios; reduce overlapping windows or steps"
        )
    if max_characters is not None and characters > max_characters:
        raise ValueError(
            character_error
            or f"sampled active-ID character budget exceeds {max_characters} across scenarios; reduce ID lengths, overlapping windows, or steps"
        )
    if json_bytes > max_json_bytes:
        raise ValueError(
            json_bytes_error
            or f"sampled active-ID JSON byte budget exceeds {max_json_bytes} across scenarios; reduce ID lengths, overlapping windows, or steps"
        )
    return {
        "active_id_references": references,
        "active_id_characters": characters,
        "active_id_json_bytes": json_bytes,
    }


def compensated_add(total: float, compensation: float, value: float) -> tuple[float, float]:
    """Neumaier accumulation; retain the raw total and compensation separately."""
    updated = total + value
    if abs(total) >= abs(value):
        compensation += (total - updated) + value
    else:
        compensation += (value - updated) + total
    return updated, compensation


def decay_and_integrated_fraction(exponent: float) -> tuple[float, float]:
    """Return ``exp(-exponent)`` and ``(1 - exp(-exponent)) / exponent`` safely."""
    if math.isinf(exponent):
        return 0.0, 0.0
    if exponent == 0.0:
        return 1.0, 1.0
    relaxation = -math.expm1(-exponent)
    return math.exp(-exponent), relaxation / exponent


def validate_evidence_provenance(
    value: Any,
    name: str,
    *,
    record_kinds: Collection[str],
    extra_fields: Sequence[tuple[str, int]] = (),
    invalid_kind_message: str | None = None,
) -> dict[str, Any]:
    """Validate an evidence-ledger provenance object."""
    provenance = require_mapping(value, name)
    required = {"record_kind", "source_description", *(field for field, _ in extra_fields)}
    require_keys(provenance, required=required, name=name)
    record_kind = provenance["record_kind"]
    if record_kind not in record_kinds:
        raise ValueError(invalid_kind_message or f"{name}.record_kind must be one of {', '.join(record_kinds)}")
    result: dict[str, Any] = {
        "record_kind": record_kind,
        "source_description": require_text(
            provenance["source_description"], f"{name}.source_description", maximum=4000
        ),
    }
    for field, max_len in extra_fields:
        result[field] = require_text(provenance[field], f"{name}.{field}", maximum=max_len)
    return result


def validate_animal_accounting(value: Any, name: str) -> dict[str, int | None]:
    """Validate the 6-field cohort accounting block shared by calibration & pigmentation."""
    accounting = require_mapping(value, name)
    fields = ("enrolled", "dosed", "surviving", "early_deaths", "necropsied", "excluded")
    require_keys(accounting, required=set(fields), name=name)
    return {field: require_count(accounting[field], f"{name}.{field}", nullable=True) for field in fields}


def base_simulator_evidence_gate(
    entry: Mapping[str, Any],
    name: str,
    *,
    synthetic_root: bool,
    synthetic_root_reason: str,
    synthetic_provenance_reason: str,
    sufficient_status: str,
    passed_key: str,
) -> tuple[dict[str, Any], list[str]]:
    """Build the initial fail-closed simulator evidence gate from declared entry status/provenance."""
    provenance = entry["provenance"]
    status = entry["status"]
    reasons: list[str] = []
    if synthetic_root:
        reasons.append(synthetic_root_reason)
    if provenance["record_kind"] != "measured":
        reasons.append(synthetic_provenance_reason)
    if status == "not_assessed":
        reasons.append(f"{name} is not_assessed; missing evidence is not a pass.")
    elif status == "insufficient":
        reasons.append(f"{name} is declared insufficient; present but weak evidence is not a pass."
                       if passed_key == "gate_passed_for_research_parameterization"
                       else f"{name} is declared insufficient; weak evidence is not a pass.")
    elif status != sufficient_status:
        reasons.append(f"{name} does not declare sufficient research evidence.")
    if status in ("not_assessed", "insufficient"):
        evidence_status = status
    elif synthetic_root or provenance["record_kind"] == "synthetic":
        evidence_status = "synthetic_only"
    else:
        evidence_status = "insufficient"
    gate = {
        "evidence_status": evidence_status,
        "source_provenance": provenance,
        passed_key: False,
        "blocking_reasons": reasons,
    }
    return gate, reasons


def finish_simulator_evidence_gate(
    gate: dict[str, Any],
    reasons: list[str],
    *,
    passed_key: str,
    passed_status: str,
) -> dict[str, Any]:
    gate[passed_key] = not reasons
    if not reasons:
        gate["evidence_status"] = passed_status
    return gate


def validate_oncogenic_animal_accounting(
    oncogenic: Mapping[str, Any],
    reasons: list[str],
    *,
    incomplete_message: str,
    positive_message: str,
    initial_denom_message: str,
    final_denom_message: str,
) -> None:
    """Apply shared cohort conservation checks for animal oncogenic accounting."""
    accounting = oncogenic["animal_accounting"]
    if any(value is None for value in accounting.values()):
        reasons.append(incomplete_message)
        return
    if accounting["enrolled"] <= 0 or accounting["dosed"] <= 0 or accounting["necropsied"] <= 0:
        reasons.append(positive_message)
    if accounting["dosed"] > accounting["enrolled"]:
        reasons.append("Dosed animals exceed enrolled animals.")
    if accounting["enrolled"] != accounting["surviving"] + accounting["early_deaths"] + accounting["excluded"]:
        reasons.append("Animal accounting does not reconcile enrolled with surviving plus early deaths plus excluded.")
    if accounting["necropsied"] > accounting["surviving"] + accounting["early_deaths"]:
        reasons.append("Necropsied animals exceed surviving plus early-death animals.")
    if oncogenic["initial_denominator"] != accounting["dosed"]:
        reasons.append(initial_denom_message)
    if oncogenic["final_denominator"] != accounting["necropsied"]:
        reasons.append(final_denom_message)
