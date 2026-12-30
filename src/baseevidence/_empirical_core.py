"""Shared empirical validation plumbing and structural report verification.

Pure Python 3.11+ standard-library core extracted across the 13 empirical
domain validators (Waves 16-29) and the cross-model safety ledger.
"""

from __future__ import annotations

import heapq
import math
from collections.abc import Callable, Collection, Mapping, Sequence
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any

from ._strict_json import (
    DEFAULT_MAX_BLOCKING_REASON_TEXT_BYTES,
    DEFAULT_MAX_NATIVE_NUMBER,
    compact_diagnostic_token,
    contains_surrogate,
    encode_canonical_json,
    json_exact_equal,
    truncate_utf8_bytes,
)

DEFAULT_MAX_GAPS_RETAINED = 512
DEFAULT_MAX_BLOCKING_REASONS = 20_000
DEFAULT_MAX_BLOCKING_REASON_BYTES = 4_000_000
DEFAULT_DIAGNOSTIC_SAMPLE_LIMIT = 8
DEFAULT_MAX_DECIMAL_DIGITS = 4000
MEASURED_COMPLETE_STATUSES = frozenset({"measured_complete_for_research_evidence"})


class Issues:
    """O(1)-deduplicating bounded blocking-issue collector."""

    def __init__(
        self,
        budget: Any = None,
        *,
        max_reasons: int = DEFAULT_MAX_BLOCKING_REASONS,
        max_reason_bytes: int = DEFAULT_MAX_BLOCKING_REASON_BYTES,
        max_reason_text_bytes: int = DEFAULT_MAX_BLOCKING_REASON_TEXT_BYTES,
    ) -> None:
        self.codes: list[str] = []
        self.reasons: list[str] = []
        self._reason_set: set[str] = set()
        self._code_set: set[str] = set()
        self._reason_bytes = 0
        self.budget = budget
        self.max_reasons = max_reasons
        self.max_reason_bytes = max_reason_bytes
        self.max_reason_text_bytes = max_reason_text_bytes

    @property
    def reason_bytes(self) -> int:
        return self._reason_bytes

    def add(self, code: str, message: str) -> None:
        stored_message = truncate_utf8_bytes(message, self.max_reason_text_bytes)
        if stored_message not in self._reason_set:
            message_bytes = len(stored_message.encode("utf-8"))
            if self.budget is not None and hasattr(self.budget, "charge_blocking_reason"):
                self.budget.charge_blocking_reason(message_bytes)
            else:
                if self._reason_bytes + message_bytes > self.max_reason_bytes:
                    raise ValueError(f"blocking reason bytes exceed {self.max_reason_bytes}")
                if len(self.reasons) + 1 > self.max_reasons:
                    raise ValueError(f"blocking reasons exceed {self.max_reasons}")
            self._reason_set.add(stored_message)
            self.reasons.append(stored_message)
            self._reason_bytes += message_bytes
        if code not in self._code_set:
            self._code_set.add(code)
            self.codes.append(code)

    def extend(self, items: Sequence[tuple[str, str]]) -> None:
        for code, message in items:
            self.add(code, message)


class Gaps:
    """Bounded deterministic gap collector."""

    def __init__(
        self,
        *,
        max_retained: int = DEFAULT_MAX_GAPS_RETAINED,
        sort_key: Callable[[Any], Any] | None = None,
    ) -> None:
        self.count = 0
        self.retained: list[dict[str, Any]] = []
        self.max_retained = max_retained
        self._sort_key = sort_key if sort_key is not None else encode_canonical_json

    def add(self, gap: dict[str, Any]) -> None:
        self.count += 1
        if len(self.retained) < self.max_retained:
            self.retained.append(gap)

    def payload(self) -> dict[str, Any]:
        return {
            "gap_count": self.count,
            "gaps": sorted(self.retained, key=self._sort_key),
            "gaps_truncated": self.count > len(self.retained),
        }


def require_mapping(value: Any, name: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping) or any(
        not isinstance(key, str) or contains_surrogate(key) for key in value
    ):
        raise ValueError(f"{name} must be an object with string keys containing Unicode scalar values")
    return value


def require_sequence(value: Any, name: str) -> Sequence[Any]:
    if isinstance(value, (str, bytes, bytearray)) or not isinstance(value, Sequence):
        raise ValueError(f"{name} must be an array")
    return value


def bounded_key_names(
    keys: Collection[str],
    *,
    sample_limit: int = DEFAULT_DIAGNOSTIC_SAMPLE_LIMIT,
    token_bytes: int = 160,
    max_total_bytes: int = 768,
) -> str:
    sampled = heapq.nsmallest(sample_limit, keys)
    if not sampled:
        return ""
    omitted = len(keys) - len(sampled)
    suffix = f" ({omitted} omitted; {len(keys)} total)" if omitted else ""
    rendered = ", ".join(repr(compact_diagnostic_token(key, max_bytes=token_bytes)) for key in sampled) + suffix
    if len(rendered.encode("utf-8")) > max_total_bytes:
        budget = max(16, (max_total_bytes - len(suffix.encode("utf-8")) - 4 * len(sampled)) // len(sampled))
        rendered = ", ".join(repr(compact_diagnostic_token(key, max_bytes=budget)) for key in sampled) + suffix
    return rendered


def require_keys(
    value: Mapping[str, Any],
    *,
    required: Collection[str],
    optional: Collection[str] = (),
    name: str,
    sample_limit: int = DEFAULT_DIAGNOSTIC_SAMPLE_LIMIT,
    max_error_bytes: int = DEFAULT_MAX_BLOCKING_REASON_TEXT_BYTES,
) -> None:
    required_set = set(required)
    allowed_set = required_set | set(optional)
    missing = sorted(required_set - value.keys())
    if missing:
        raise ValueError(
            truncate_utf8_bytes(f"{name} is missing required field(s): {', '.join(missing)}", max_error_bytes)
        )
    unknown = value.keys() - allowed_set
    if unknown:
        rendered = bounded_key_names(unknown, sample_limit=sample_limit)
        raise ValueError(truncate_utf8_bytes(f"{name} has unknown field(s): {rendered}", max_error_bytes))


def require_text(value: Any, name: str, *, maximum: int = 200) -> str:
    if not isinstance(value, str) or not value.strip() or len(value) > maximum or contains_surrogate(value):
        raise ValueError(f"{name} must be a nonempty Unicode-scalar string of at most {maximum} characters")
    return value


def require_nullable_text(value: Any, name: str, *, maximum: int = 4000) -> str | None:
    return None if value is None else require_text(value, name, maximum=maximum)


def require_boolean(value: Any, name: str) -> bool:
    if type(value) is not bool:
        raise ValueError(f"{name} must be a boolean")
    return value


def require_nullable_boolean(value: Any, name: str) -> bool | None:
    return None if value is None else require_boolean(value, name)


def require_integer(
    value: Any,
    name: str,
    *,
    nullable: bool = False,
    positive: bool = False,
    max_number: Decimal = DEFAULT_MAX_NATIVE_NUMBER,
) -> int | None:
    if value is None and nullable:
        return None
    if type(value) is not int:
        raise ValueError(f"{name} must be an integer (booleans are not integers)")
    if value < 0 or (positive and value == 0):
        raise ValueError(f"{name} must be {'positive' if positive else 'nonnegative'}")
    if value > max_number:
        raise ValueError(f"{name} exceeds the native integer bound")
    return value


def require_decimal(
    value: Any,
    name: str,
    *,
    nullable: bool = False,
    nonnegative: bool = False,
    positive: bool = False,
    max_digits: int = DEFAULT_MAX_DECIMAL_DIGITS,
    max_number: Decimal = DEFAULT_MAX_NATIVE_NUMBER,
) -> Decimal | None:
    if value is None and nullable:
        return None
    if type(value) is bool or (type(value) not in (int, float, Decimal) and not isinstance(value, Decimal)):
        raise ValueError(f"{name} must be a finite decimal number (booleans are not numbers)")
    if type(value) is int:
        result = Decimal(value)
    elif type(value) is float:
        if not math.isfinite(value):
            raise ValueError(f"{name} must be finite")
        result = Decimal.from_float(0.0 if value == 0.0 else value)
    else:
        result = value
    if not result.is_finite():
        raise ValueError(f"{name} must be finite within the native decimal/digit bound")
    parts = result.as_tuple()
    if (
        len(parts.digits) > max_digits
        or abs(parts.exponent) > max_digits
        or result.copy_abs() > max_number
    ):
        raise ValueError(f"{name} must be finite within the native decimal/digit bound")
    if result == 0:
        result = Decimal(0)
    if nonnegative and result < 0:
        raise ValueError(f"{name} must be nonnegative")
    if positive and result <= 0:
        raise ValueError(f"{name} must be positive")
    return result


def require_fraction(
    value: Any,
    name: str,
    *,
    nullable: bool = False,
    max_digits: int = DEFAULT_MAX_DECIMAL_DIGITS,
    max_number: Decimal = DEFAULT_MAX_NATIVE_NUMBER,
) -> Decimal | None:
    result = require_decimal(
        value,
        name,
        nullable=nullable,
        nonnegative=True,
        max_digits=max_digits,
        max_number=max_number,
    )
    if result is not None and result > 1:
        raise ValueError(f"{name} must be between 0 and 1")
    return result


def to_exact_decimal(value: int | float | Decimal | str, name: str = "value") -> Decimal:
    """Convert numeric values cleanly without IEEE-754 binary float drift on decimal literals."""
    if type(value) is bool:
        raise ValueError(f"{name} must be numeric, not bool")
    if isinstance(value, Decimal):
        if not value.is_finite():
            raise ValueError(f"{name} must be finite")
        return value
    if type(value) is int:
        return Decimal(value)
    if type(value) is float:
        if not math.isfinite(value):
            raise ValueError(f"{name} must be finite")
        return Decimal(str(0.0 if value == 0.0 else value))
    if isinstance(value, str):
        parsed = Decimal(value)
        if not parsed.is_finite():
            raise ValueError(f"{name} must be finite")
        return parsed
    raise ValueError(f"{name} must be a finite numeric value")


def decimal_ge_gap(end_value: int | float | Decimal, start_value: int | float | Decimal, required_gap: int | float | Decimal) -> bool:
    """Return True iff ``end_value - start_value >= required_gap`` in exact decimal arithmetic."""
    return (to_exact_decimal(end_value) - to_exact_decimal(start_value)) >= to_exact_decimal(required_gap)


def decimal_gt_gap(end_value: int | float | Decimal, start_value: int | float | Decimal, required_gap: int | float | Decimal) -> bool:
    """Return True iff ``end_value - start_value > required_gap`` in exact decimal arithmetic."""
    return (to_exact_decimal(end_value) - to_exact_decimal(start_value)) > to_exact_decimal(required_gap)


def decimal_le_sum(value: int | float | Decimal, left: int | float | Decimal, right: int | float | Decimal) -> bool:
    """Return True iff ``value <= left + right`` in exact decimal arithmetic."""
    return to_exact_decimal(value) <= (to_exact_decimal(left) + to_exact_decimal(right))


def decimal_eq_sum(total: int | float | Decimal, *parts: int | float | Decimal) -> bool:
    """Return True iff ``total == sum(parts)`` in exact decimal arithmetic."""
    return to_exact_decimal(total) == sum((to_exact_decimal(p) for p in parts), Decimal(0))


def is_non_applicable_populated(
    domain: str,
    *,
    entry: Mapping[str, Any] | None = None,
    requirements: Sequence[Mapping[str, Any]] = (),
    observations: Sequence[Mapping[str, Any]] = (),
    extra_records: Sequence[Mapping[str, Any]] = (),
    populated: bool | None = None,
) -> bool:
    """Detect populated records or non-``not_assessed`` ledger entries on a not-applicable domain."""
    if populated:
        return True
    if entry is not None:
        if entry.get("status") not in (None, "not_assessed"):
            return True
        if entry.get("required_requirement_ids"):
            return True
    if any(req.get("domain") == domain for req in requirements):
        return True
    if any(obs.get("domain") == domain for obs in observations):
        return True
    if any(rec.get("domain") == domain for rec in extra_records):
        return True
    return False


def resolve_overall_completeness(
    all_domains: Sequence[str],
    applicable_domains: Sequence[str],
    gates: Mapping[str, Mapping[str, Any]],
    *,
    treated_evidence_present: bool = True,
    extra_ok: bool = True,
) -> tuple[bool, list[str], str]:
    """Compute ``(overall_complete, blocking_domains, overall_status)`` across all domains.

    Always inspects *all_domains* so blocked non-applicable domains (C1.2) force
    ``overall_complete=False`` and prevent ``measured_complete_for_research_evidence`` (C1.3).
    """
    applicable_set = set(applicable_domains)
    blocking_domains = [
        domain
        for domain in all_domains
        if gates[domain].get("blocking_reasons")
        or gates[domain].get("blocking_codes")
        or (domain in applicable_set and not gates[domain].get("gate_passed_for_research_evidence"))
    ]
    overall_complete = (
        bool(applicable_domains)
        and extra_ok
        and treated_evidence_present
        and not blocking_domains
    )
    relevant = applicable_set | set(blocking_domains)
    statuses = {gates[domain]["evidence_status"] for domain in all_domains if domain in relevant}
    if overall_complete:
        overall_status = "measured_complete_for_research_evidence"
    elif not applicable_domains and not blocking_domains:
        overall_status = "not_applicable"
    elif len(statuses) == 1:
        only_status = next(iter(statuses))
        overall_status = "insufficient" if only_status == "measured_complete_for_research_evidence" else only_status
    else:
        overall_status = next(
            (
                status
                for status in ("not_assessed", "insufficient", "inferred_only", "synthetic_only")
                if status in statuses
            ),
            "insufficient",
        )
    return overall_complete, blocking_domains, overall_status


def check_symmetric_cross_domain_consistency(
    values_by_domain: Mapping[str, Any],
    code: str,
    message: str,
) -> dict[str, list[tuple[str, str]]]:
    """Flag all domains symmetrically when cross-domain declarations disagree (never trusting D1 implicitly)."""
    result: dict[str, list[tuple[str, str]]] = {domain: [] for domain in values_by_domain}
    items = list(values_by_domain.items())
    if len(items) < 2:
        return result
    first_val = items[0][1]
    if any(val != first_val for _, val in items[1:]):
        for domain in values_by_domain:
            result[domain].append((code, message))
    return result


@dataclass(frozen=True)
class EmpiricalReportSpec:
    """Declarative specification for structural verification of an emitted empirical report."""

    schema_id: str
    label: str
    analysis_kind: str
    domains: tuple[str, ...]
    domain_codes: Mapping[str, str] | None = None
    domain_ledger_keys: Mapping[str, str] | None = None
    core_domain_codes: Collection[str] = ()
    required_report_keys: Collection[str] = ()
    optional_report_keys: tuple[str, ...] = ()
    reject_unexpected_report_keys: bool = False
    registry_fields: tuple[str, ...] = ()
    object_fields: tuple[str, ...] = ()
    input_schema_id: str | None = None
    input_schema_id_in_report: bool = False
    scope_key: str | None = None
    claim_keys: tuple[str, ...] = ()
    readiness_keys: tuple[str, ...] | None = None
    nonclaims: Mapping[str, str] = field(default_factory=dict)
    method_limitations: tuple[str, ...] = ()
    expected_claim_gate_reasons: tuple[str, ...] | None = None
    expected_readiness_reasons: tuple[str, ...] | None = None
    native_model_classes: Collection[str] | None = None
    native_design_classes: Collection[str] | None = None
    registry_count_fields: tuple[str, ...] | None = None
    input_summary_count_keys: Mapping[str, str] = field(default_factory=dict)
    resource_usage_count_keys: Mapping[str, str] = field(default_factory=dict)
    limit_keys: Mapping[str, str] = field(default_factory=dict)
    record_kind_extractor: Callable[[Mapping[str, Any]], dict[str, int]] | None = None
    era: str = "era_b"  # "era_a" (Waves 16-26) or "era_b" (Waves 27-29)
    unit_id_field: str = "unit_id"
    arm_analyzed_units_field: str | None = "analyzed_unit_ids"
    arm_allocated_units_field: str | None = "allocated_unit_ids"
    arm_enrolled_units_field: str | None = "enrolled_unit_ids"
    component_units_field: str | None = "unit_ids"
    require_treated_for_complete: bool = True
    check_contrast_support_vs_arms: bool = False
    passed_gate_statuses: frozenset[str] = MEASURED_COMPLETE_STATUSES
    passed_overall_statuses: frozenset[str] = MEASURED_COMPLETE_STATUSES
    extra_verifier: Callable[[Mapping[str, Any]], None] | None = None


def _inconsistent(source_id: str, label: str, detail: str) -> ValueError:
    return ValueError(f"source {source_id} {label} structural/mirror invariants are inconsistent: {detail}")


def _verify_header_and_policy(
    report: Mapping[str, Any],
    spec: EmpiricalReportSpec,
    source_id: str,
    expected_nonclaims: Mapping[str, str],
    expected_limitations: Sequence[str],
) -> None:
    if spec.input_schema_id_in_report and report.get("input_schema_id") != spec.input_schema_id:
        raise _inconsistent(source_id, spec.label, "input_schema_id mismatch")
    if report.get("analysis_kind") != spec.analysis_kind:
        raise _inconsistent(source_id, spec.label, "analysis_kind mismatch")
    if spec.scope_key is not None and report.get("scope_key") != spec.scope_key:
        raise _inconsistent(source_id, spec.label, "scope_key mismatch")
    if report.get("research_only") is not True:
        raise _inconsistent(source_id, spec.label, "research_only must be true")
    if report.get("scope_provenance") != "declared_unverified":
        raise _inconsistent(source_id, spec.label, "scope_provenance must be declared_unverified")
    if report.get("scope_authenticated") is not False:
        raise _inconsistent(source_id, spec.label, "scope_authenticated must be false")
    if "biological_validation_status" in report and report["biological_validation_status"] != "not_established_by_this_tool":
        raise _inconsistent(source_id, spec.label, "biological_validation_status mismatch")

    expected_claim_set = set(spec.claim_keys)
    if spec.era == "era_b":
        claim_flags = require_mapping(report.get("claim_flags"), "claim_flags")
        if expected_claim_set and set(claim_flags.keys()) != expected_claim_set:
            raise _inconsistent(source_id, spec.label, "claim_flags keys mismatch")
        if any(val is not False for val in claim_flags.values()):
            raise _inconsistent(source_id, spec.label, "claim_flags must all be false")

        readiness = require_mapping(report.get("readiness"), "readiness")
        r_keys = set(spec.readiness_keys) if spec.readiness_keys is not None else expected_claim_set
        if r_keys and set(readiness.keys()) != r_keys:
            raise _inconsistent(source_id, spec.label, "readiness keys mismatch")
        for key, entry in readiness.items():
            gate = require_mapping(entry, f"readiness.{key}")
            if gate.get("claim_supported") is not False or gate.get("status") != "not_established_by_this_tool":
                raise _inconsistent(source_id, spec.label, f"readiness.{key} gate status/claim_supported mismatch")
            reasons = gate.get("blocking_reasons")
            if not isinstance(reasons, Sequence) or isinstance(reasons, (str, bytes)) or not reasons:
                raise _inconsistent(source_id, spec.label, f"readiness.{key}.blocking_reasons invalid")
            if spec.expected_readiness_reasons is not None and list(reasons) != list(spec.expected_readiness_reasons):
                raise _inconsistent(source_id, spec.label, f"readiness.{key}.blocking_reasons mismatch")

        nonclaims = require_mapping(report.get("nonclaims"), "nonclaims")
        if dict(nonclaims) != dict(expected_nonclaims):
            raise _inconsistent(source_id, spec.label, "nonclaims dictionary mismatch")
    else:
        if "biological_and_clinical_claim_gates" in report:
            bio_gates = require_mapping(
                report["biological_and_clinical_claim_gates"], "biological_and_clinical_claim_gates"
            )
            if expected_claim_set and set(bio_gates.keys()) != expected_claim_set:
                raise _inconsistent(source_id, spec.label, "biological_and_clinical_claim_gates keys mismatch")
            for key, entry in bio_gates.items():
                gate = require_mapping(entry, f"biological_and_clinical_claim_gates.{key}")
                if gate.get("claim_supported") is not False or gate.get("status") != "not_established_by_this_tool":
                    raise _inconsistent(source_id, spec.label, f"biological_and_clinical_claim_gates.{key} mismatch")
                reasons = gate.get("blocking_reasons")
                if not isinstance(reasons, Sequence) or isinstance(reasons, (str, bytes)) or not reasons:
                    raise _inconsistent(source_id, spec.label, f"biological_and_clinical_claim_gates.{key}.blocking_reasons invalid")
                if spec.expected_claim_gate_reasons is not None and list(reasons) != list(spec.expected_claim_gate_reasons):
                    raise _inconsistent(source_id, spec.label, f"biological_and_clinical_claim_gates.{key}.blocking_reasons mismatch")

        readiness = require_mapping(report.get("readiness"), "readiness")
        r_keys = set(spec.readiness_keys) if spec.readiness_keys is not None else expected_claim_set
        if r_keys and set(readiness.keys()) != r_keys:
            raise _inconsistent(source_id, spec.label, "readiness keys mismatch")
        if any(val is not False for val in readiness.values()):
            raise _inconsistent(source_id, spec.label, "readiness values must all be false")

        expected_nonclaims_list = [
            {
                "code": code,
                "status": "not_established_by_this_tool",
                "claim_supported": False,
                "blocking_reasons": [expected_nonclaims[code]],
            }
            for code in sorted(expected_nonclaims)
        ]
        if list(require_sequence(report.get("nonclaims"), "nonclaims")) != expected_nonclaims_list:
            raise _inconsistent(source_id, spec.label, "nonclaims list mismatch")

    if list(require_sequence(report.get("method_limitations"), "method_limitations")) != list(expected_limitations):
        raise _inconsistent(source_id, spec.label, "method_limitations mismatch")

    if "inference_boundaries" in report:
        ib = require_mapping(report["inference_boundaries"], "inference_boundaries")
        for key, val in ib.items():
            if type(val) is bool and val is not False:
                raise _inconsistent(source_id, spec.label, f"inference_boundaries.{key} must be false")

    if "scope" in report and report["scope"] is not None:
        sc = require_mapping(report["scope"], "scope")
        if "scope_id" in sc and "scope_id" in report and sc["scope_id"] != report["scope_id"]:
            raise _inconsistent(source_id, spec.label, "scope.scope_id mismatch")
        for key, val in sc.items():
            if (key.endswith("_performed") or key == "ex_vivo_records_promote_native_gates") and type(val) is bool and val is not False:
                raise _inconsistent(source_id, spec.label, f"scope.{key} must be false")
            if key.startswith("single_") and type(val) is bool and val is not True:
                raise _inconsistent(source_id, spec.label, f"scope.{key} must be true")


def _verify_registries_and_summaries(
    report: Mapping[str, Any],
    spec: EmpiricalReportSpec,
    source_id: str,
) -> None:
    count_fields = spec.registry_count_fields if spec.registry_count_fields is not None else spec.registry_fields
    actual_counts = {name: len(report[name]) for name in count_fields if name in report}

    input_summary = require_mapping(report.get("input_summary"), "input_summary")
    resource_usage = require_mapping(report.get("resource_usage"), "resource_usage")

    if "registry_counts" in input_summary:
        if dict(require_mapping(input_summary["registry_counts"], "input_summary.registry_counts")) != actual_counts:
            raise _inconsistent(source_id, spec.label, "input_summary.registry_counts mismatch")
    for summary_key, reg_name in spec.input_summary_count_keys.items():
        if summary_key in input_summary and reg_name in actual_counts:
            if input_summary[summary_key] != actual_counts[reg_name]:
                raise _inconsistent(source_id, spec.label, f"input_summary.{summary_key} mismatch")

    if "registry_counts" in resource_usage:
        if dict(require_mapping(resource_usage["registry_counts"], "resource_usage.registry_counts")) != actual_counts:
            raise _inconsistent(source_id, spec.label, "resource_usage.registry_counts mismatch")
    for ru_key, reg_name in spec.resource_usage_count_keys.items():
        if ru_key in resource_usage and reg_name in actual_counts:
            ru_entry = require_mapping(resource_usage[ru_key], f"resource_usage.{ru_key}")
            if ru_entry.get("used") != actual_counts[reg_name]:
                raise _inconsistent(source_id, spec.label, f"resource_usage.{ru_key}.used mismatch")

    if spec.record_kind_extractor is not None:
        expected_rk = spec.record_kind_extractor(report)
        if "record_kind_counts" in input_summary:
            if dict(require_mapping(input_summary["record_kind_counts"], "input_summary.record_kind_counts")) != expected_rk:
                raise _inconsistent(source_id, spec.label, "input_summary.record_kind_counts mismatch")
        if "record_kind_counts" in resource_usage:
            if dict(require_mapping(resource_usage["record_kind_counts"], "resource_usage.record_kind_counts")) != expected_rk:
                raise _inconsistent(source_id, spec.label, "resource_usage.record_kind_counts mismatch")

    if "dataset_limitations" in input_summary and input_summary["dataset_limitations"] != report.get("limitations"):
        raise _inconsistent(source_id, spec.label, "input_summary.dataset_limitations mismatch")
    if "native_eligible_design" in input_summary and spec.native_model_classes and spec.native_design_classes:
        expected_native = (
            report.get("model_class") in spec.native_model_classes
            and report.get("design_class") in spec.native_design_classes
        )
        if input_summary["native_eligible_design"] is not expected_native:
            raise _inconsistent(source_id, spec.label, "input_summary.native_eligible_design mismatch")
    if "inventory_only_contexts" in input_summary and "inventory_records" in report:
        expected_ctx = sorted({item["context"] for item in report["inventory_records"] if isinstance(item, Mapping) and "context" in item})
        if list(input_summary["inventory_only_contexts"]) != expected_ctx:
            raise _inconsistent(source_id, spec.label, "input_summary.inventory_only_contexts mismatch")
    if "pairwise_interaction_claims" in input_summary and input_summary["pairwise_interaction_claims"] is not False:
        raise _inconsistent(source_id, spec.label, "input_summary.pairwise_interaction_claims must be false")

    if spec.check_contrast_support_vs_arms and "contrast_support" in report and "arms" in report:
        contrast = require_mapping(report["contrast_support"], "contrast_support")
        arms = report["arms"]
        strata = report.get("strata", ())
        if arms and strata and "stratum_contrasts" in contrast:
            sc = require_sequence(contrast["stratum_contrasts"], "contrast_support.stratum_contrasts")
            if not sc:
                raise _inconsistent(source_id, spec.label, "contrast_support.stratum_contrasts cannot be empty when arms/strata are populated")

    if "longitudinal_design" in report and "longitudinal_summary" in report:
        ld = report["longitudinal_design"]
        ls = report["longitudinal_summary"]
        if (ld is None) != (ls is None):
            raise _inconsistent(source_id, spec.label, "longitudinal_design vs longitudinal_summary presence mismatch")
        if ld is not None and ls is not None:
            ld_m = require_mapping(ld, "longitudinal_design")
            ls_m = require_mapping(ls, "longitudinal_summary")
            for field_name in ("design_id", "primary_time", "followup_times", "withdrawal_time", "turnover_times", "redose_times", "substrate_transition_times"):
                if field_name in ld_m and field_name in ls_m and ld_m[field_name] != ls_m[field_name]:
                    raise _inconsistent(source_id, spec.label, f"longitudinal_summary.{field_name} mismatch")
            for bool_field in ("no_locf_or_time_pooling", "persistence_not_cell_coverage_durability"):
                if bool_field in ls_m and ls_m[bool_field] is not True:
                    raise _inconsistent(source_id, spec.label, f"longitudinal_summary.{bool_field} must be true")

    if "cessation_design" in report and "cessation_summary" in report:
        cd = report["cessation_design"]
        cs = report["cessation_summary"]
        if (cd is None) != (cs is None):
            raise _inconsistent(source_id, spec.label, "cessation_design vs cessation_summary presence mismatch")
        if cd is not None and cs is not None:
            cd_m = require_mapping(cd, "cessation_design")
            cs_m = require_mapping(cs, "cessation_summary")
            for field_name in ("cessation_event_id", "administration_cessation_status", "administration_cessation_time"):
                if field_name in cd_m and field_name in cs_m and cd_m[field_name] != cs_m[field_name]:
                    raise _inconsistent(source_id, spec.label, f"cessation_summary.{field_name} mismatch")
            for bool_field in (
                "permanent_edit_is_not_clone_persistence",
                "exposure_persistence_distinct_from_cessation",
            ):
                if bool_field in cs_m and cs_m[bool_field] is not True:
                    raise _inconsistent(source_id, spec.label, f"cessation_summary.{bool_field} must be true")


def _connected_component_count(
    unit_ids: Sequence[str],
    unit_component_map: Mapping[str, str],
    component_parent: Mapping[str, str],
) -> int:
    def find_root(cid: str) -> str:
        cur = cid
        seen: set[str] = set()
        while cur in component_parent and component_parent[cur] != cur and cur not in seen:
            seen.add(cur)
            cur = component_parent[cur]
        return cur

    roots: set[str] = set()
    for uid in unit_ids:
        cid = unit_component_map.get(uid)
        if cid is not None:
            roots.add(find_root(cid))
    return len(roots)


def _verify_conservation_and_assessments(
    report: Mapping[str, Any],
    spec: EmpiricalReportSpec,
    source_id: str,
    live_limits: Mapping[str, Any],
) -> None:
    arms = report.get("arms")
    units = report.get("units") or report.get("organisms") or report.get("independent_units")

    if "allocation_conservation" in report and arms is not None:
        alloc_rows = require_sequence(report["allocation_conservation"], "allocation_conservation")
        arm_by_id = {a["arm_id"]: a for a in arms if isinstance(a, Mapping) and "arm_id" in a}
        if len(alloc_rows) != len(arm_by_id):
            raise _inconsistent(source_id, spec.label, "allocation_conservation row count mismatch")
        seen_arms: set[str] = set()
        for raw_row in alloc_rows:
            row = require_mapping(raw_row, "allocation_conservation[]")
            arm_id = row.get("arm_id")
            if arm_id not in arm_by_id or arm_id in seen_arms:
                raise _inconsistent(source_id, spec.label, "allocation_conservation arm_id mismatch")
            seen_arms.add(arm_id)
            arm = arm_by_id[arm_id]
            if (
                spec.arm_analyzed_units_field
                and spec.arm_analyzed_units_field in arm
                and "analyzed_n" in row
            ):
                if row["analyzed_n"] != len(arm[spec.arm_analyzed_units_field]):
                    raise _inconsistent(source_id, spec.label, "allocation_conservation.analyzed_n mismatch")
            if (
                spec.arm_allocated_units_field
                and spec.arm_allocated_units_field in arm
                and "allocated_n" in row
            ):
                if row["allocated_n"] != len(arm[spec.arm_allocated_units_field]):
                    raise _inconsistent(source_id, spec.label, "allocation_conservation.allocated_n mismatch")
            if (
                spec.arm_enrolled_units_field
                and spec.arm_enrolled_units_field in arm
                and "enrolled_n" in row
            ):
                if row["enrolled_n"] != len(arm[spec.arm_enrolled_units_field]):
                    raise _inconsistent(source_id, spec.label, "allocation_conservation.enrolled_n mismatch")
            if all(k in row for k in ("allocated_n", "analyzed_n", "excluded_n", "unknown_analysis_n")):
                if row["allocated_n"] != row["analyzed_n"] + row["excluded_n"] + row["unknown_analysis_n"]:
                    raise _inconsistent(source_id, spec.label, "allocation_conservation sum mismatch")

    if "independence_accounting" in report and arms is not None:
        ind_rows = require_sequence(report["independence_accounting"], "independence_accounting")
        arm_by_id = {a["arm_id"]: a for a in arms if isinstance(a, Mapping) and "arm_id" in a}
        if len(ind_rows) != len(arm_by_id):
            raise _inconsistent(source_id, spec.label, "independence_accounting row count mismatch")
        components = report.get("assignment_components", ())
        unit_comp_map: dict[str, str] = {}
        if units is not None:
            for u in units:
                if isinstance(u, Mapping) and spec.unit_id_field in u and "assignment_component_id" in u:
                    unit_comp_map[u[spec.unit_id_field]] = u["assignment_component_id"]
        comp_parent: dict[str, str] = {}
        if isinstance(components, Sequence):
            for c in components:
                if isinstance(c, Mapping) and "component_id" in c:
                    cid = c["component_id"]
                    parent = c.get("parent_component_id") or cid
                    comp_parent[cid] = parent
                    if not unit_comp_map and spec.component_units_field and spec.component_units_field in c:
                        for uid in c[spec.component_units_field]:
                            unit_comp_map[uid] = cid
        for raw_row in ind_rows:
            row = require_mapping(raw_row, "independence_accounting[]")
            arm_id = row.get("arm_id")
            if arm_id not in arm_by_id:
                raise _inconsistent(source_id, spec.label, "independence_accounting arm_id mismatch")
            arm = arm_by_id[arm_id]
            if (
                spec.arm_analyzed_units_field
                and spec.arm_analyzed_units_field in arm
                and "analyzed_independent_component_n" in row
                and unit_comp_map
            ):
                expected_n = _connected_component_count(
                    arm[spec.arm_analyzed_units_field], unit_comp_map, comp_parent
                )
                if row["analyzed_independent_component_n"] != expected_n:
                    raise _inconsistent(source_id, spec.label, "independence_accounting.analyzed_independent_component_n mismatch")

    unit_prov_map: dict[str, str] = {}
    if isinstance(units, Sequence):
        for u in units:
            if isinstance(u, Mapping) and spec.unit_id_field in u and isinstance(u.get("provenance"), Mapping):
                unit_prov_map[u[spec.unit_id_field]] = u["provenance"].get("record_kind", "")

    if "observation_assessments" in report and "observations" in report:
        obs_list = report["observations"]
        assess_list = require_sequence(report["observation_assessments"], "observation_assessments")
        if len(assess_list) != len(obs_list):
            raise _inconsistent(source_id, spec.label, "observation_assessments count mismatch")
        obs_by_id = {o["observation_id"]: o for o in obs_list if isinstance(o, Mapping) and "observation_id" in o}
        seen_obs: set[str] = set()
        for raw_row in assess_list:
            row = require_mapping(raw_row, "observation_assessments[]")
            oid = row.get("observation_id")
            if oid not in obs_by_id or oid in seen_obs:
                raise _inconsistent(source_id, spec.label, "observation_assessments observation_id mismatch")
            seen_obs.add(oid)
            orig = obs_by_id[oid]
            for mirrored in ("domain", "requirement_id", "assay_id", "arm_id", spec.unit_id_field, "status"):
                if mirrored in orig and mirrored in row and row[mirrored] != orig[mirrored]:
                    raise _inconsistent(source_id, spec.label, f"observation_assessments.{mirrored} mismatch")
            for exact_mirrored in ("scheduled_time", "actual_time", "native_value"):
                if exact_mirrored in orig and exact_mirrored in row and not json_exact_equal(row[exact_mirrored], orig[exact_mirrored]):
                    raise _inconsistent(source_id, spec.label, f"observation_assessments.{exact_mirrored} mismatch")
            emp_status = row.get("empirical_status")
            codes = row.get("blocking_codes")
            reasons = row.get("blocking_reasons")
            if emp_status in ("measured_eligible", "measured_declared"):
                if orig.get("status") != "measured":
                    raise _inconsistent(source_id, spec.label, f"{emp_status} row cannot have non-measured status")
                if codes or reasons:
                    raise _inconsistent(source_id, spec.label, f"{emp_status} row cannot have blocking codes/reasons")
                uid = orig.get(spec.unit_id_field)
                if emp_status == "measured_eligible" and uid in unit_prov_map and unit_prov_map[uid] != "measured":
                    raise _inconsistent(source_id, spec.label, "measured_eligible row references non-measured unit")
            if bool(codes) != bool(reasons):
                raise _inconsistent(source_id, spec.label, "observation_assessments blocking_codes vs blocking_reasons mismatch")

    if "administration_assessments" in report and "administration_records" in report:
        admin_list = report["administration_records"]
        admin_assess = require_sequence(report["administration_assessments"], "administration_assessments")
        if len(admin_assess) != len(admin_list):
            raise _inconsistent(source_id, spec.label, "administration_assessments count mismatch")
        admin_by_id = {
            a["administration_id"]: a
            for a in admin_list
            if isinstance(a, Mapping) and "administration_id" in a
        }
        seen_admin: set[str] = set()
        for raw_row in admin_assess:
            row = require_mapping(raw_row, "administration_assessments[]")
            aid = row.get("administration_id")
            if aid not in admin_by_id or aid in seen_admin:
                raise _inconsistent(source_id, spec.label, "administration_assessments administration_id mismatch")
            seen_admin.add(aid)
            orig = admin_by_id[aid]
            for mirrored in ("unit_id", "arm_id"):
                if mirrored in orig and mirrored in row and row[mirrored] != orig[mirrored]:
                    raise _inconsistent(source_id, spec.label, f"administration_assessments.{mirrored} mismatch")
            for exact_mirrored in ("scheduled_time", "actual_time"):
                if exact_mirrored in orig and exact_mirrored in row and not json_exact_equal(row[exact_mirrored], orig[exact_mirrored]):
                    raise _inconsistent(source_id, spec.label, f"administration_assessments.{exact_mirrored} mismatch")
            emp_status = row.get("empirical_status")
            codes = row.get("blocking_codes")
            reasons = row.get("blocking_reasons")
            if emp_status in ("measured_eligible", "measured_declared") and (codes or reasons):
                raise _inconsistent(source_id, spec.label, f"{emp_status} administration row cannot have blocking codes/reasons")
            if bool(codes) != bool(reasons):
                raise _inconsistent(source_id, spec.label, "administration_assessments blocking_codes vs blocking_reasons mismatch")

    if "qc_assessments" in report and "qc_records" in report:
        qc_list = report["qc_records"]
        qc_assess = require_sequence(report["qc_assessments"], "qc_assessments")
        if len(qc_assess) != len(qc_list):
            raise _inconsistent(source_id, spec.label, "qc_assessments count mismatch")
        qc_by_id = {q["qc_id"]: q for q in qc_list if isinstance(q, Mapping) and "qc_id" in q}
        seen_qc: set[str] = set()
        for raw_row in qc_assess:
            row = require_mapping(raw_row, "qc_assessments[]")
            qid = row.get("qc_id")
            if qid not in qc_by_id or qid in seen_qc:
                raise _inconsistent(source_id, spec.label, "qc_assessments qc_id mismatch")
            seen_qc.add(qid)
            orig = qc_by_id[qid]
            if "declared_status" in row and row["declared_status"] != orig.get("status"):
                raise _inconsistent(source_id, spec.label, "qc_assessments.declared_status mismatch")
            if "qc_complete" in row:
                expected_complete = (
                    orig.get("status") == "passed"
                    and isinstance(orig.get("provenance"), Mapping)
                    and orig["provenance"].get("record_kind") == "measured"
                    and orig.get("direct_empirical") is True
                    and orig.get("direct_measurement") is True
                )
                if row["qc_complete"] is not expected_complete:
                    raise _inconsistent(source_id, spec.label, "qc_assessments.qc_complete mismatch")

    if "adverse_assessments" in report and "adverse_records" in report:
        adv_list = report["adverse_records"]
        adv_assess = require_sequence(report["adverse_assessments"], "adverse_assessments")
        if len(adv_assess) != len(adv_list):
            raise _inconsistent(source_id, spec.label, "adverse_assessments count mismatch")
        adv_by_id = {a["adverse_id"]: a for a in adv_list if isinstance(a, Mapping) and "adverse_id" in a}
        seen_adv: set[str] = set()
        for raw_row in adv_assess:
            row = require_mapping(raw_row, "adverse_assessments[]")
            aid = row.get("adverse_id")
            if aid not in adv_by_id or aid in seen_adv:
                raise _inconsistent(source_id, spec.label, "adverse_assessments adverse_id mismatch")
            seen_adv.add(aid)
            orig = adv_by_id[aid]
            for mirrored in sorted(row.keys() & orig.keys()):
                if not json_exact_equal(row[mirrored], orig[mirrored]):
                    raise _inconsistent(source_id, spec.label, f"adverse_assessments.{mirrored} mismatch")
            codes = row.get("blocking_codes")
            reasons = row.get("blocking_reasons")
            if row.get("empirical_status") == "measured_eligible" and (orig.get("status") != "measured" or codes or reasons):
                raise _inconsistent(source_id, spec.label, "adverse_assessments.empirical_status mismatch")
            if bool(codes) != bool(reasons):
                raise _inconsistent(source_id, spec.label, "adverse_assessments blocking_codes vs blocking_reasons mismatch")

    resource_usage = require_mapping(report.get("resource_usage"), "resource_usage")
    if "independent_unit_floor" in resource_usage and resource_usage["independent_unit_floor"] != 2:
        raise _inconsistent(source_id, spec.label, "resource_usage.independent_unit_floor must be 2")
    if "completeness_floor_is_not_power" in resource_usage and resource_usage["completeness_floor_is_not_power"] is not True:
        raise _inconsistent(source_id, spec.label, "resource_usage.completeness_floor_is_not_power must be true")

    if "limits" in resource_usage and live_limits:
        limits_map = require_mapping(resource_usage["limits"], "resource_usage.limits")
        for key, const_name in spec.limit_keys.items():
            if key in limits_map and const_name in live_limits and limits_map[key] != live_limits[const_name]:
                raise _inconsistent(source_id, spec.label, f"resource_usage.limits.{key} mismatch")
        for key, val in limits_map.items():
            upper = key.upper()
            if upper in live_limits and val != live_limits[upper]:
                raise _inconsistent(source_id, spec.label, f"resource_usage.limits.{key} mismatch")
    elif live_limits:
        for ru_key, const_name in spec.limit_keys.items():
            if ru_key in resource_usage and isinstance(resource_usage[ru_key], Mapping) and const_name in live_limits:
                if resource_usage[ru_key].get("limit") != live_limits[const_name]:
                    raise _inconsistent(source_id, spec.label, f"resource_usage.{ru_key}.limit mismatch")

    if "budget" in resource_usage:
        budget = require_mapping(resource_usage["budget"], "resource_usage.budget")
        req_by_d = budget.get("required_combinations_by_domain")
        cand_by_d = budget.get("candidate_scopes_by_domain")
        if isinstance(req_by_d, Mapping) and "required_combinations" in budget:
            if budget["required_combinations"] != sum(req_by_d.values()):
                raise _inconsistent(source_id, spec.label, "budget.required_combinations sum mismatch")
        if isinstance(cand_by_d, Mapping) and "candidate_scopes" in budget:
            if budget["candidate_scopes"] != sum(cand_by_d.values()):
                raise _inconsistent(source_id, spec.label, "budget.candidate_scopes sum mismatch")

        gates = require_mapping(report.get("evidence_gates"), "evidence_gates")
        if "domain_resource_accounting" in resource_usage and spec.domain_codes is not None:
            dra = require_mapping(resource_usage["domain_resource_accounting"], "resource_usage.domain_resource_accounting")
            for code, domain in spec.domain_codes.items():
                if code in dra:
                    d_acc = require_mapping(dra[code], f"domain_resource_accounting.{code}")
                    if isinstance(req_by_d, Mapping) and code in req_by_d and d_acc.get("required_combinations") != req_by_d[code]:
                        raise _inconsistent(source_id, spec.label, f"domain_resource_accounting.{code}.required_combinations mismatch")
                    if isinstance(cand_by_d, Mapping) and code in cand_by_d and d_acc.get("candidate_scopes") != cand_by_d[code]:
                        raise _inconsistent(source_id, spec.label, f"domain_resource_accounting.{code}.candidate_scopes mismatch")
                    if domain in gates and "blocking_reasons" in d_acc:
                        if d_acc["blocking_reasons"] != len(gates[domain].get("blocking_reasons", ())):
                            raise _inconsistent(source_id, spec.label, f"domain_resource_accounting.{code}.blocking_reasons mismatch")

        total_gate_reasons = sum(len(g.get("blocking_reasons", ())) for g in gates.values() if isinstance(g, Mapping))
        total_obs_reasons = 0
        if "observation_assessments" in report:
            total_obs_reasons = sum(
                len(row.get("blocking_reasons", ()))
                for row in report["observation_assessments"]
                if isinstance(row, Mapping)
            )
        if "blocking_reasons" in budget:
            if total_gate_reasons == 0 and total_obs_reasons == 0 and budget["blocking_reasons"] != 0:
                raise _inconsistent(source_id, spec.label, "budget.blocking_reasons must be 0 when no blocking reasons exist")
            if total_gate_reasons > 0 and budget["blocking_reasons"] == 0:
                raise _inconsistent(source_id, spec.label, "budget.blocking_reasons cannot be 0 when gate blocking reasons exist")

        any_registries = any(bool(report.get(r)) for r in spec.registry_fields)
        if any_registries and "index_work" in budget and budget["index_work"] <= 0:
            raise _inconsistent(source_id, spec.label, "budget.index_work must be positive for populated registries")
        if report.get("assignment_components") and "graph_work" in budget and budget["graph_work"] <= 0:
            raise _inconsistent(source_id, spec.label, "budget.graph_work must be positive when assignment_components exist")
        if report.get("requirements"):
            rc = report.get("research_completeness", {})
            applicable_codes = rc.get("applicable_domain_codes", ()) if isinstance(rc, Mapping) else ()
            if applicable_codes:
                for work_field in ("required_combinations", "candidate_scopes", "common_completer_work", "schedule_work"):
                    if work_field in budget and budget[work_field] <= 0:
                        raise _inconsistent(source_id, spec.label, f"budget.{work_field} must be positive when requirements are active")

    rc_ru = resource_usage.get("required_combinations")
    cs_ru = resource_usage.get("candidate_scopes")
    if isinstance(rc_ru, Mapping) and "used" in rc_ru:
        by_d = rc_ru.get("by_domain")
        if isinstance(by_d, Mapping) and rc_ru["used"] != sum(by_d.values()):
            raise _inconsistent(source_id, spec.label, "resource_usage.required_combinations.used sum mismatch")
    if isinstance(cs_ru, Mapping) and "used" in cs_ru:
        by_d = cs_ru.get("by_domain")
        if isinstance(by_d, Mapping) and cs_ru["used"] != sum(by_d.values()):
            raise _inconsistent(source_id, spec.label, "resource_usage.candidate_scopes.used sum mismatch")
    ru_by_domain = resource_usage.get("by_domain")
    if isinstance(ru_by_domain, Mapping):
        cs_by_d = cs_ru.get("by_domain") if isinstance(cs_ru, Mapping) else None
        for d, d_ru in ru_by_domain.items():
            if not isinstance(d_ru, Mapping):
                continue
            if isinstance(cs_by_d, Mapping) and d in cs_by_d and "candidate_scopes" in d_ru:
                if d_ru["candidate_scopes"] != cs_by_d[d]:
                    raise _inconsistent(source_id, spec.label, f"resource_usage.by_domain.{d}.candidate_scopes mismatch")


def _verify_domains_gates_and_completeness(
    report: Mapping[str, Any],
    spec: EmpiricalReportSpec,
    source_id: str,
) -> None:
    expected_domains = set(spec.domains)
    gates = require_mapping(report.get("evidence_gates"), "evidence_gates")
    if set(gates.keys()) != expected_domains:
        raise _inconsistent(source_id, spec.label, "evidence_gates domain keys mismatch")

    ledger = require_mapping(report.get("evidence_ledger"), "evidence_ledger")
    ledger_keys = spec.domain_ledger_keys or {d: d for d in spec.domains}
    scope_app = None
    if isinstance(report.get("research_scope"), Mapping):
        da = report["research_scope"].get("domain_applicability")
        if isinstance(da, Mapping):
            scope_app = da

    code_by_domain = {d: c for c, d in spec.domain_codes.items()} if spec.domain_codes else {}
    summaries = report.get("domain_summaries")
    if summaries is not None:
        summaries_map = require_mapping(summaries, "domain_summaries")
        if set(summaries_map.keys()) != expected_domains:
            raise _inconsistent(source_id, spec.label, "domain_summaries domain keys mismatch")
    else:
        summaries_map = None

    observations = report.get("observations")
    adverse_records = report.get("adverse_records")

    for domain in spec.domains:
        gate = require_mapping(gates[domain], f"evidence_gates.{domain}")
        if gate.get("domain") != domain:
            raise _inconsistent(source_id, spec.label, f"evidence_gates.{domain}.domain mismatch")
        l_key = ledger_keys.get(domain, domain)
        l_entry = ledger.get(l_key)
        if isinstance(l_entry, Mapping) and "limitations" in gate:
            if gate["limitations"] != l_entry.get("limitations"):
                raise _inconsistent(source_id, spec.label, f"evidence_gates.{domain}.limitations mismatch")
        d_code = code_by_domain.get(domain)
        if scope_app is not None and d_code in scope_app and "applicability" in gate:
            g_app = require_mapping(gate["applicability"], f"evidence_gates.{domain}.applicability")
            s_app = require_mapping(scope_app[d_code], f"research_scope.domain_applicability.{d_code}")
            if g_app.get("applicable") != s_app.get("applicable"):
                raise _inconsistent(source_id, spec.label, f"evidence_gates.{domain}.applicability.applicable mismatch")
            if "applicable" in gate and gate["applicable"] != g_app.get("applicable"):
                raise _inconsistent(source_id, spec.label, f"evidence_gates.{domain}.applicable mismatch")

        g_passed = gate.get("gate_passed_for_research_evidence")
        g_status = gate.get("evidence_status")
        g_codes = gate.get("blocking_codes", ())
        g_reasons = gate.get("blocking_reasons", ())
        expected_passed = (g_status in spec.passed_gate_statuses) and not g_codes and not g_reasons
        if g_passed is not expected_passed:
            raise _inconsistent(source_id, spec.label, f"evidence_gates.{domain}.gate_passed_for_research_evidence mismatch")
        if g_passed and isinstance(l_entry, Mapping):
            if l_entry.get("status") != "sufficient_for_research_evidence":
                raise _inconsistent(source_id, spec.label, f"evidence_gates.{domain} passed despite non-sufficient ledger entry")
            if isinstance(l_entry.get("provenance"), Mapping) and l_entry["provenance"].get("record_kind") != "measured":
                raise _inconsistent(source_id, spec.label, f"evidence_gates.{domain} passed despite non-measured ledger provenance")

        if summaries_map is not None:
            summary = require_mapping(summaries_map[domain], f"domain_summaries.{domain}")
            if "gap_count" in summary and "gaps" in summary:
                gap_count = summary["gap_count"]
                gaps = require_sequence(summary["gaps"], f"domain_summaries.{domain}.gaps")
                if not isinstance(gap_count, int) or gap_count < len(gaps):
                    raise _inconsistent(source_id, spec.label, f"domain_summaries.{domain}.gap_count mismatch")
                if "gaps_truncated" in summary and summary["gaps_truncated"] is not (gap_count > len(gaps)):
                    raise _inconsistent(source_id, spec.label, f"domain_summaries.{domain}.gaps_truncated mismatch")
                if g_passed and gap_count > 0:
                    raise _inconsistent(source_id, spec.label, f"domain_summaries.{domain} passed gate with gap_count > 0")
            if "required_role_slot_count" in summary and "fulfilled_role_slot_count" in summary:
                req_slots = summary["required_role_slot_count"]
                ful_slots = summary["fulfilled_role_slot_count"]
                if not isinstance(req_slots, int) or not isinstance(ful_slots, int) or ful_slots < 0 or ful_slots > req_slots:
                    raise _inconsistent(source_id, spec.label, f"domain_summaries.{domain}.fulfilled_role_slot_count out of range")
                if "requirement_rows" in summary and isinstance(summary["requirement_rows"], Sequence):
                    rows = summary["requirement_rows"]
                    if len(rows) != req_slots:
                        raise _inconsistent(source_id, spec.label, f"domain_summaries.{domain}.required_role_slot_count vs requirement_rows mismatch")
                    expected_fulfilled = sum(
                        1
                        for r in rows
                        if isinstance(r, Mapping)
                        and (r.get("observation_ids") or r.get("record_ids") or r.get("observed_n", 0) > 0)
                    )
                    # Only check exact equality if requirement_rows carries record_ids/observation_ids
                    if rows and isinstance(rows[0], Mapping) and ("record_ids" in rows[0] or "observation_ids" in rows[0]):
                        if ful_slots != expected_fulfilled:
                            raise _inconsistent(source_id, spec.label, f"domain_summaries.{domain}.fulfilled_role_slot_count mismatch")

            if isinstance(observations, Sequence):
                dom_obs = [o for o in observations if isinstance(o, Mapping) and o.get("domain") == domain]
                dom_adv = [a for a in (adverse_records or ()) if isinstance(a, Mapping) and a.get("domain") == domain]
                if "positive_record_ids" in summary:
                    exp_pos = sorted(
                        [o["observation_id"] for o in dom_obs if o.get("detection_status") == "positive"]
                        + [a["adverse_id"] for a in dom_adv if a.get("detection_status") == "positive"]
                    )
                    if list(summary["positive_record_ids"]) != exp_pos:
                        raise _inconsistent(source_id, spec.label, f"domain_summaries.{domain}.positive_record_ids mismatch")
                if "negative_record_ids" in summary:
                    exp_neg = sorted(
                        [o["observation_id"] for o in dom_obs if o.get("detection_status") == "negative"]
                        + [a["adverse_id"] for a in dom_adv if a.get("detection_status") == "negative"]
                    )
                    if list(summary["negative_record_ids"]) != exp_neg:
                        raise _inconsistent(source_id, spec.label, f"domain_summaries.{domain}.negative_record_ids mismatch")
                if "observed_zero_record_ids" in summary:
                    exp_zero = sorted(o["observation_id"] for o in dom_obs if o.get("detection_status") == "observed_zero")
                    if list(summary["observed_zero_record_ids"]) != exp_zero:
                        raise _inconsistent(source_id, spec.label, f"domain_summaries.{domain}.observed_zero_record_ids mismatch")
                if "below_lod_record_ids" in summary:
                    exp_lod = sorted(o["observation_id"] for o in dom_obs if o.get("detection_status") == "below_lod")
                    if list(summary["below_lod_record_ids"]) != exp_lod:
                        raise _inconsistent(source_id, spec.label, f"domain_summaries.{domain}.below_lod_record_ids mismatch")
                if "below_loq_record_ids" in summary:
                    exp_loq = sorted(o["observation_id"] for o in dom_obs if o.get("detection_status") == "below_loq")
                    if list(summary["below_loq_record_ids"]) != exp_loq:
                        raise _inconsistent(source_id, spec.label, f"domain_summaries.{domain}.below_loq_record_ids mismatch")

    rc = require_mapping(report.get("research_completeness"), "research_completeness")
    if "native_eligible_design" in rc and spec.native_model_classes and spec.native_design_classes:
        exp_native = (
            report.get("model_class") in spec.native_model_classes
            and report.get("design_class") in spec.native_design_classes
        )
        if rc["native_eligible_design"] is not exp_native:
            raise _inconsistent(source_id, spec.label, "research_completeness.native_eligible_design mismatch")
    if "all_core_domains_applicable" in rc and scope_app is not None and spec.core_domain_codes:
        exp_core = all(scope_app[c]["applicable"] for c in spec.core_domain_codes if c in scope_app)
        if rc["all_core_domains_applicable"] is not exp_core:
            raise _inconsistent(source_id, spec.label, "research_completeness.all_core_domains_applicable mismatch")
    if "applicable_domain_codes" in rc and scope_app is not None and spec.domain_codes is not None:
        exp_app_codes = [c for c in sorted(spec.domain_codes) if scope_app.get(c, {}).get("applicable")]
        if list(rc["applicable_domain_codes"]) != exp_app_codes:
            raise _inconsistent(source_id, spec.label, "research_completeness.applicable_domain_codes mismatch")
    if "completed_domain_codes" in rc and spec.domain_codes is not None:
        exp_comp = [c for c in sorted(spec.domain_codes) if gates[spec.domain_codes[c]]["gate_passed_for_research_evidence"]]
        if list(rc["completed_domain_codes"]) != exp_comp:
            raise _inconsistent(source_id, spec.label, "research_completeness.completed_domain_codes mismatch")
    if "blocking_domain_codes" in rc and spec.domain_codes is not None:
        exp_blk = [c for c in sorted(spec.domain_codes) if not gates[spec.domain_codes[c]]["gate_passed_for_research_evidence"]]
        if list(rc["blocking_domain_codes"]) != exp_blk:
            raise _inconsistent(source_id, spec.label, "research_completeness.blocking_domain_codes mismatch")

    overall_key = (
        "overall_gate_passed_for_research_evidence"
        if "overall_gate_passed_for_research_evidence" in rc
        else "gate_passed_for_research_evidence"
    )
    overall_passed = rc.get(overall_key)
    overall_status = rc.get("evidence_status")
    if type(overall_passed) is not bool:
        raise _inconsistent(source_id, spec.label, "overall_gate_passed must be a boolean")
    if overall_passed is True:
        if overall_status not in spec.passed_overall_statuses:
            raise _inconsistent(source_id, spec.label, "overall_gate_passed=true requires measured_complete status")
        if any(not gates[d]["gate_passed_for_research_evidence"] for d in spec.domains if gates[d].get("applicable", True)):
            raise _inconsistent(source_id, spec.label, "overall_gate_passed=true despite failing domain gate")
        if rc.get("blocking_reasons"):
            raise _inconsistent(source_id, spec.label, "overall_gate_passed=true cannot have blocking_reasons")
        if "treated_scope_measured" in rc and rc["treated_scope_measured"] is not True:
            raise _inconsistent(source_id, spec.label, "overall_gate_passed=true requires treated_scope_measured=true")
        if "treated_index_exposure_measured" in rc and rc["treated_index_exposure_measured"] is not True:
            raise _inconsistent(source_id, spec.label, "overall_gate_passed=true requires treated_index_exposure_measured=true")
    elif overall_passed is False:
        if overall_status in spec.passed_overall_statuses:
            raise _inconsistent(source_id, spec.label, "overall_gate_passed=false cannot emit measured_complete status")
        applicable_domains = [d for d in spec.domains if gates[d].get("applicable", True)]
        if (
            applicable_domains
            and all(gates[d]["gate_passed_for_research_evidence"] for d in spec.domains if gates[d].get("applicable", True))
            and not any(gates[d].get("blocking_reasons") or gates[d].get("blocking_codes") for d in spec.domains)
            and not rc.get("blocking_reasons")
            and not rc.get("blocking_gate_ids")
            and not rc.get("blocking_domains")
        ):
            raise _inconsistent(source_id, spec.label, "overall_gate_passed=false despite all domains passing with no blockers")

    if "maximum_positive_claim" in rc:
        expected_claim = "eligible_for_scoped_human_review" if overall_passed else "none"
        if rc["maximum_positive_claim"] != expected_claim:
            raise _inconsistent(source_id, spec.label, "research_completeness.maximum_positive_claim mismatch")

    if spec.era == "era_b" and "blocking_reasons" in rc:
        rc_reasons = set(require_sequence(rc["blocking_reasons"], "research_completeness.blocking_reasons"))
        gate_reasons = {r for g in gates.values() for r in g.get("blocking_reasons", ())}
        if not gate_reasons.issubset(rc_reasons):
            raise _inconsistent(source_id, spec.label, "research_completeness.blocking_reasons missing gate blocking reasons")
        if overall_passed and rc_reasons:
            raise _inconsistent(source_id, spec.label, "passing completeness cannot carry blocking_reasons")
        if overall_passed is False and not rc_reasons:
            raise _inconsistent(source_id, spec.label, "failing completeness must carry blocking_reasons")


def verify_emitted_report_v1(
    document: Mapping[str, Any],
    spec: EmpiricalReportSpec,
    *,
    source_id: str = "native report",
    limits: Mapping[str, Any] | None = None,
    nonclaims: Mapping[str, str] | None = None,
    limitations: Sequence[str] | None = None,
) -> dict[str, Any]:
    """Structurally verify an emitted Wave 16-29 empirical report without invoking ``_build_report``."""
    report = require_mapping(document, f"source {source_id}")
    if report.get("schema_id") != spec.schema_id:
        raise ValueError(f"source {source_id} has unsupported {spec.label} schema")
    missing = sorted(set(spec.required_report_keys) - report.keys())
    if missing:
        raise ValueError(f"source {source_id} is missing native report fields: {', '.join(missing)}")
    if spec.reject_unexpected_report_keys:
        allowed = set(spec.required_report_keys) | set(spec.optional_report_keys)
        unexpected = report.keys() - allowed
        if unexpected:
            raise _inconsistent(source_id, spec.label, f"unexpected report field(s): {bounded_key_names(unexpected)}")

    for reg_field in spec.registry_fields:
        if reg_field in report:
            seq = require_sequence(report[reg_field], reg_field)
            for idx, item in enumerate(seq):
                require_mapping(item, f"{reg_field}[{idx}]")
    for obj_field in spec.object_fields:
        if obj_field in report and report[obj_field] is not None:
            require_mapping(report[obj_field], obj_field)

    expected_nonclaims = nonclaims if nonclaims is not None else spec.nonclaims
    expected_limitations = limitations if limitations is not None else spec.method_limitations
    live_limits = limits if limits is not None else {}

    _verify_header_and_policy(report, spec, source_id, expected_nonclaims, expected_limitations)
    _verify_registries_and_summaries(report, spec, source_id)
    _verify_conservation_and_assessments(report, spec, source_id, live_limits)
    _verify_domains_gates_and_completeness(report, spec, source_id)

    if spec.extra_verifier is not None:
        spec.extra_verifier(report)

    return dict(report)
