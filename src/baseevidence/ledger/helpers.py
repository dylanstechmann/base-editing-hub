"""Shared ledger validation, serialization, and coverage helpers."""

from __future__ import annotations

import copy
import hashlib
import json
import math
from collections.abc import Callable, Iterator, Mapping, Sequence
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any

from .. import _strict_json
from .config import LedgerConfig
from .vocab import (
    CALIBRATION_GATE_NAMES,
    COMBINATION_SELECTOR_KINDS,
    DELIVERY_SELECTOR_KINDS,
    GENOMIC_SELECTOR_KINDS,
    LONGEVITY_SELECTOR_KINDS,
    PLANT_SELECTOR_KINDS,
    REGENERATIVE_SELECTOR_KINDS,
    REPRODUCTIVE_SELECTOR_KINDS,
    SHA256_RE,
    STATUS_PRECEDENCE,
)

_MAX_ERROR_TEXT_BYTES = 256
_MAX_ERROR_SAMPLE_KEYS = 8

_NATIVE_MEASURED_IDENTIFIER_STATUSES = frozenset({
    "measured_declared",
    "measured_bound_declared",
    "measured_negative_declared",
    "measured_observed_zero_declared",
    "measured_adverse_present_declared",
    "measured_positive_declared",
    "measured_assessed_declared",
    "sufficient_for_research_parameterization",
})

_CONTEXT_ONLY_NATIVE_STATUSES = frozenset({
    "measured_context_only",
    "measured_context_only_ineligible_for_naive_rechallenge",
    "measured_context_only_genomic_mirror",
})

_NATIVE_IDENTIFIER_BLOCKS = {
    "measured_context_only_ineligible_for_naive_rechallenge": (
        "blocked_insufficient",
        "native_persistent_context_only",
        "The matching native record is persistent context only and cannot substitute for eligible measured rechallenge evidence.",
    ),
    "measured_context_only": (
        "blocked_insufficient",
        "native_terminal_mirror_context_only",
        "The matching D5 terminal or post-discontinuation mirror is context only and cannot substitute for eligible measured evidence.",
    ),
    "not_assessed": (
        "blocked_missing",
        "native_identifier_not_assessed",
        "A requested native identifier is not_assessed or missing; it is not measured-complete evidence.",
    ),
    "missing": (
        "blocked_missing",
        "native_identifier_not_assessed",
        "A requested native identifier is not_assessed or missing; it is not measured-complete evidence.",
    ),
    "unevaluable": (
        "blocked_unevaluable",
        "native_identifier_unevaluable",
        "A requested native identifier is explicitly unevaluable; it is not measured-complete evidence.",
    ),
    "insufficient": (
        "blocked_insufficient",
        "native_identifier_insufficient",
        "A requested native identifier is insufficient; present but weak evidence is not complete.",
    ),
    "not_selected": (
        "blocked_insufficient",
        "native_identifier_not_selected",
        "A requested native occurrence is not_selected by the native domain allocation; unselected evidence cannot satisfy measured coverage.",
    ),
    "inferred_only": (
        "blocked_unevaluable",
        "native_identifier_inferred_only",
        "A requested native identifier is inferred_only; derived or model inference is not direct measured evidence.",
    ),
    "synthetic_declared": (
        "blocked_synthetic",
        "native_identifier_synthetic",
        "A requested native identifier is synthetic_declared; model or synthetic metadata cannot pass an empirical gate.",
    ),
    "synthetic_only": (
        "blocked_synthetic",
        "native_identifier_synthetic",
        "A requested native identifier is synthetic_only; model or synthetic metadata cannot pass an empirical gate.",
    ),
    "present_model_only": (
        "blocked_synthetic",
        "native_identifier_synthetic",
        "A requested native identifier is present_model_only; model or synthetic metadata cannot pass an empirical gate.",
    ),
    "measured_context_only_genomic_mirror": (
        "blocked_insufficient",
        "native_genomic_mirror_context_only",
        "The matching genomic D6 terminal or post-discontinuation mirror is context only and cannot substitute for eligible measured evidence.",
    ),
    "derived_only_declared": (
        "blocked_unevaluable",
        "native_identifier_derived_only",
        "A requested native identifier is derived_only_declared; derived inference cannot satisfy direct measured coverage.",
    ),
    "model_only_declared": (
        "blocked_synthetic",
        "native_identifier_model_only",
        "A requested native identifier is model_only_declared; model metadata cannot pass an empirical gate.",
    ),
    "qc_only_declared": (
        "blocked_insufficient",
        "native_identifier_qc_only",
        "A requested native identifier is qc_only_declared; QC-only metadata is not a measured observation.",
    ),
    "proxy_only_declared": (
        "blocked_unevaluable",
        "native_identifier_proxy_only",
        "A requested native identifier is proxy_only_declared; proxy evidence is not direct measured evidence.",
    ),
}

_NATIVE_COVERAGE_ELIGIBILITY_REASONS: dict[str, str] = {
    "endpoint_role_not_gate_required": "A requested endpoint has a proxy role, wrong-target/unselected D5 subgate role, or is not a role required by this native gate; its native measured status is preserved but cannot satisfy selected-domain measured coverage.",
    "endpoint_arm_not_gate_selected": "An endpoint occurrence is on an arm not selected by this domain evidence ledger; hazard or other unselected-arm observations cannot satisfy endpoint coverage.",
    "endpoint_unit_not_gate_selected": "An endpoint occurrence is on an independent unit not selected by this domain evidence ledger; unselected-unit observations cannot satisfy endpoint coverage.",
    "endpoint_assay_not_gate_eligible": "An endpoint occurrence uses an assay/QC not gate-eligible for this domain; it cannot satisfy measured endpoint coverage.",
    "endpoint_observation_not_measured": "An endpoint occurrence is not measured_declared; its native status is preserved but it cannot satisfy measured endpoint coverage.",
    "unit_or_arm_not_gate_selected": "A requested independent unit is observed only on arms not selected by this domain evidence ledger; its native measured status is preserved but cannot satisfy selected-domain measured coverage.",
    "assay_role_not_gate_required": "A requested assay has no direct native observation on a gate-required endpoint and selected arm; proxy, unselected-role, or unselected-arm measurements cannot satisfy measured coverage.",
    "assay_required_qc_not_passed": "A requested assay lacks a complete set of direct passing required native QC components.",
    "assay_qc_only_not_measurement": "A requested assay is QC-only/registered without a native measurement observation; its native QC status is preserved but coverage is not_assessed for measurement.",
    "assay_no_measurement_observation": "A requested assay has no native measurement observation; coverage is not_assessed for measurement.",
    "unit_no_gate_eligible_measured_observation": "A requested independent unit has no gate-eligible measured domain observation on a required direct endpoint, selected arm, and eligible assay/QC; unit provenance alone or zero measurements are not measured-complete coverage.",
    "region_role_not_gate_required": "A requested region occurrence has a proxy, other_measurement, or non-spatial/non-clone endpoint role rather than a direct D3 spatial/clone role; its native status is preserved but it cannot satisfy selected-domain region coverage.",
    "region_endpoint_not_gate_required": "A requested region occurrence is on an endpoint not required by this native gate.",
    "region_arm_not_gate_selected": "A requested region occurrence is on an arm not selected by this domain evidence ledger; hazard or other unselected arms cannot satisfy region coverage.",
    "region_observation_not_measured": "A requested region occurrence is not measured_declared; its native status is preserved but it cannot satisfy measured region coverage.",
    "region_assay_not_gate_eligible": "A requested region occurrence uses an assay/QC not gate-eligible for this domain; it cannot satisfy measured region coverage.",
    "region_measurement_not_gate_required": "A requested region occurrence uses a measurement kind not required by its native gate; it cannot satisfy measured region coverage.",
    "region_not_observed": "A requested region is inventoried but has no observed native occurrence; its coverage is not_assessed rather than measured-complete.",
    "exposure_occurrence_not_selected": "A requested organismal-exposure occurrence is not_selected by the native domain allocation; its native status and reasons are retained and cannot satisfy coverage.",
    "exposure_occurrence_not_assessed": "A requested organismal-exposure occurrence is not_assessed; missing evidence is not measured coverage.",
    "exposure_occurrence_not_measured": "A requested organismal-exposure occurrence is proxy, synthetic, inferred, insufficient, or otherwise not direct measured evidence; its native status and reasons are retained.",
    "exposure_analyte_not_observed": "A declared organismal-exposure analyte has no measured native occurrence in this domain; declaration is not measured coverage.",
    "exposure_matrix_not_observed": "A declared organismal-exposure matrix has no measured native occurrence in this domain; declaration is not measured coverage.",
    "immune_occurrence_not_selected": "A requested immune-pathology occurrence is outside the native domain allocation; its native status remains visible but cannot satisfy coverage.",
    "immune_occurrence_not_assessed": "A requested immune-pathology occurrence is not_assessed; missing evidence is not measured coverage.",
    "immune_occurrence_not_measured": "A requested immune-pathology occurrence is synthetic, inferred, proxy, QC-failing, or otherwise not direct measured evidence; its native status and reasons are retained.",
    "immune_antigen_id_not_observed": "A declared immune-pathology antigen has no native observation occurrence in this domain.",
    "immune_matrix_id_not_observed": "A declared immune-pathology matrix has no native observation occurrence in this domain.",
    "immune_cell_type_id_not_observed": "A declared immune-pathology cell type has no native observation occurrence in this domain.",
    "immune_endpoint_id_not_observed": "A declared immune-pathology endpoint requirement has no native observation occurrence in this domain.",
    "immune_outcome_id_not_observed": "A declared immune-pathology outcome has no native observation occurrence in this domain.",
    "immune_organ_id_not_observed": "A declared immune-pathology organ has no native observation occurrence in this domain.",
    "reproductive_requirement_time_not_gate_selected": "A measured-looking reproductive/developmental occurrence is absent from native requirement_time_accounting or is not selected for this domain gate; it cannot satisfy selected gate coverage.",
    "reproductive_occurrence_not_assessed": "A requested reproductive/developmental occurrence is not_assessed; missing evidence is not measured coverage.",
    "reproductive_occurrence_not_measured": "A requested reproductive/developmental occurrence is synthetic, inferred, proxy, QC-failing, unselected, or otherwise not direct measured evidence eligible in native requirement_time_accounting.",
    "reproductive_parent_id_not_observed": "An inventoried parent has no native observation occurrence in this domain.",
    "reproductive_mating_id_not_observed": "An inventoried mating has no native observation occurrence in this domain.",
    "reproductive_pregnancy_id_not_observed": "An inventoried pregnancy has no native observation occurrence in this domain.",
    "reproductive_birth_cohort_id_not_observed": "An inventoried birth cohort has no native observation occurrence in this domain.",
    "reproductive_conceptus_id_not_observed": "An inventoried conceptus has no native observation occurrence in this domain.",
    "reproductive_offspring_id_not_observed": "An inventoried offspring has no native observation occurrence in this domain.",
    "reproductive_generation_id_not_observed": "An inventoried generation has no native observation occurrence in this domain.",
    "reproductive_support_episode_id_not_observed": "An inventoried support episode has no native observation occurrence in this domain.",
    "reproductive_endpoint_id_not_observed": "An inventoried reproductive/developmental requirement endpoint has no native observation occurrence in this domain.",
    "reproductive_unit_id_not_observed": "An inventoried typed reproductive/developmental subject or D5 transition has no native observation occurrence; assignment, litter, and device clusters are not unit IDs.",
    "plant_requirement_time_not_gate_selected": "A plant occurrence is absent from native requirement_time_accounting or is not gate-selected; declarations, process definitions, ancestors, comparators, and other scopes cannot satisfy selected coverage.",
    "plant_occurrence_not_assessed": "A requested plant occurrence is not_assessed; missing evidence is not measured coverage or observed zero.",
    "plant_occurrence_not_measured": "A requested plant occurrence is synthetic, inferred, unresolved, bounded, QC-failing, unselected, or otherwise not direct measured evidence eligible in native requirement_time_accounting; its detection state remains distinct.",
    "plant_qc_only_not_measurement": "A requested plant QC record is not an observation assessment and cannot supply measured coverage; QC-only, failed, sibling, ancestor, or protocol QC never substitutes for measurement.",
    "plant_unit_id_not_observed": "An inventoried typed plant subject has no native observation occurrence in this domain; transitions and process definitions are not measured unit events.",
    "plant_donor_id_not_observed": "An inventoried donor has no native observation occurrence in this domain; founder, lineage, explant, or culture IDs cannot substitute for a donor.",
    "plant_founder_id_not_observed": "An inventoried founding line has no native observation occurrence in this domain; descendants or ancestors cannot substitute for the founder.",
    "plant_culture_id_not_observed": "An inventoried culture has no native observation occurrence in this domain; an explant or vessel is not a culture measurement.",
    "plant_assignment_cluster_id_not_observed": "An inventoried assignment cluster has no native observation occurrence in this domain; cluster membership alone is not measured coverage.",
    "plant_lineage_id_not_observed": "An inventoried progeny line has no native observation occurrence in this domain; founders, siblings, ancestors, and lineage links cannot substitute for the line.",
    "plant_generation_id_not_observed": "An inventoried sexual or apomictic generation index has no native observation occurrence in this domain; clonal cycles and source labels cannot substitute for it.",
    "plant_clonal_cycle_id_not_observed": "An inventoried clonal-cycle index has no native observation occurrence in this domain; sexual generations and apomictic cycles cannot substitute for it.",
    "plant_explant_id_not_observed": "An inventoried explant has no native observation occurrence in this domain; a culture is not an explant measurement.",
    "plant_propagule_id_not_observed": "An inventoried ramet/propagule has no native observation occurrence in this domain; another cycle or founding line cannot substitute for it.",
    "plant_cross_id_not_observed": "An inventoried cross has no native observation occurrence in this domain; seed lots and other crosses cannot substitute for it.",
    "plant_seed_id_not_observed": "An inventoried seed lot has no native observation occurrence in this domain; a cross or progeny line cannot substitute for the seed lot.",
    "plant_endpoint_id_not_observed": "An inventoried plant requirement endpoint has no native observation occurrence in this domain.",
    "longevity_occurrence_not_selected": "A longevity/aging occurrence is outside its native selected requirement/time, pathology, survival/risk, or terminal scope; another record or registry cannot substitute.",
    "longevity_occurrence_not_assessed": "A requested longevity/aging occurrence is not_assessed; missing evidence is not measured coverage or observed zero.",
    "longevity_occurrence_not_measured": "A requested longevity/aging occurrence is synthetic, inferred, unknown, conflicting, QC-failing, unselected, competing, or otherwise not eligible direct measured native evidence; its native state remains distinct.",
    "longevity_qc_only_not_measurement": "A requested longevity/aging QC record is not an observation, pathology, survival/risk, or terminal measurement occurrence and cannot supply measured coverage.",
    "longevity_unit_id_not_observed": "An inventoried independent organism has no native occurrence in this domain; another arm, stratum, site, phase, survivor, comparator, or source cannot substitute.",
    "longevity_source_aggregate_not_unit_complete": "A source aggregate is inventory only and cannot replace unit-complete survival distribution, terminal disposition, and conserved risk records.",
    **{
        f"longevity_{kind[:-1]}_not_observed": (
            f"An inventoried longevity/aging {kind[:-1]} has no native occurrence in this domain; independent registries, other occurrences, arms, strata, sites, challenges, phases, mirrors, survivors, comparators, and sources cannot be stitched into coverage."
        )
        for kind in LONGEVITY_SELECTOR_KINDS
        if kind not in {"unit_ids", "qc_ids"}
    },
    "regenerative_occurrence_not_selected": "A regenerative-repair occurrence is outside its native selected requirement/time, analysis set, or domain scope; another record, registry, or source cannot substitute.",
    "regenerative_occurrence_not_assessed": "A requested regenerative-repair occurrence is not_assessed; missing evidence is not measured coverage or an observed zero.",
    "regenerative_occurrence_not_measured": "A requested regenerative-repair occurrence is synthetic, inferred, unknown, conflicting, QC-failing, unselected, analysis-incomplete, or otherwise not eligible direct measured native evidence; its native state remains distinct.",
    "regenerative_qc_only_not_measurement": "A requested regenerative-repair QC record is not an observation, adverse-outcome, or terminal-disposition measurement occurrence and cannot supply measured coverage.",
    "regenerative_unit_id_not_observed": "An inventoried independent organism has no native occurrence in this domain; another unit, wound, arm, stratum, cohort, time, terminal cohort, control, support, withdrawal/durability mirror, or source cannot substitute.",
    **{
        f"regenerative_{kind[:-1]}_not_observed": (
            f"An inventoried regenerative-repair {kind[:-1]} has no native occurrence in this domain; independent registries, other occurrences, units, wounds, arms, strata, cohorts, endpoints, modalities, batches, QC, references, times, terminal dispositions, supports, withdrawals, mirrors, and sources cannot be stitched into coverage."
        )
        for kind in REGENERATIVE_SELECTOR_KINDS
        if kind not in {"unit_ids", "qc_ids"}
    },
    "combination_occurrence_not_selected": "A combination-interaction occurrence is outside its exact selected requirement/unit/time analysis set; another component, regimen, arm, unit, stratum, assay, QC record, mirror, or source cannot substitute.",
    "combination_occurrence_not_assessed": "A requested combination-interaction occurrence is not_assessed; missing evidence is not measured coverage or observed zero.",
    "combination_occurrence_not_measured": "A requested combination-interaction occurrence is synthetic, inferred, unknown, conflicting, QC-failing, unselected, or otherwise not direct measured eligible evidence.",
    "combination_persistent_context_only_not_eligible": "A persistent context-only rechallenge record remains occurrence-local and cannot replace eligible naive-rechallenge or other measured evidence.",
    "combination_mirror_context_only_not_eligible": "D5 terminal and post-discontinuation mirrors are context only and cannot substitute for eligible measured domain occurrences.",
    "combination_qc_only_not_measurement": "A combination-interaction QC record without a whole measured occurrence is inventory only and cannot supply measured coverage.",
    "combination_unit_id_not_observed": "An inventoried independent unit has no eligible native occurrence in this domain; another arm, regimen, component set, stratum, time, assay, mirror, or source cannot substitute.",
    **{
        f"combination_{kind[:-1]}_not_observed": (
            f"An inventoried combination-interaction {kind[:-1]} has no whole native occurrence in this domain; component members, exact A/B/AB/control component sets, registries, occurrences, arms, units, strata, times, assays, QC, mirrors, and sources cannot be stitched into coverage."
        )
        for kind in COMBINATION_SELECTOR_KINDS
        if kind not in {"unit_ids", "qc_ids"}
    },
    "delivery_occurrence_not_selected": "A requested delivery-cell coverage occurrence is outside its exact selected requirement/unit/time analysis set; another occurrence, registry, unit, arm, stratum, region, assay, time, comparator, persistence record, or source cannot substitute.",
    "delivery_occurrence_not_assessed": "A requested delivery-cell coverage occurrence is not_assessed; missing evidence is not measured coverage or observed zero.",
    "delivery_occurrence_not_measured": "A requested delivery-cell coverage occurrence is synthetic, derived, model, proxy, QC-only, inferred, insufficient, or otherwise not direct measured evidence; its native status remains visible but cannot satisfy measured coverage.",
    "delivery_qc_only_not_measurement": "A requested delivery-cell coverage QC record is not a native measurement observation; QC-only metadata cannot substitute for measured coverage.",
    "delivery_assay_qc_only_not_measurement": "A requested delivery-cell coverage assay has QC records but no native measurement observation; QC-only metadata cannot substitute for measured coverage.",
    "delivery_assay_no_measurement_observation": "A requested delivery-cell coverage assay has no native measurement observation; coverage is not_assessed for measurement.",
    "delivery_unit_id_not_observed": "A requested delivery-cell coverage independent unit has no native observation occurrence in this domain; allocation or cluster metadata alone is not measured coverage.",
    **{
        f"delivery_{kind[:-1]}_not_observed": (
            f"A declared delivery-cell coverage {kind[:-1]} identifier has no native observation occurrence in this domain; "
            "declaration or registry backfill is not measured coverage."
        )
        for kind in DELIVERY_SELECTOR_KINDS
    },
    "genomic_occurrence_not_selected": "A requested genomic-instability/oncogenic occurrence is outside its exact selected requirement/unit/time analysis set; another occurrence, registry, unit, arm, stratum, tissue, assay, time, clone, lesion, pathology, terminal, mirror, or source cannot substitute.",
    "genomic_occurrence_not_assessed": "A requested genomic-instability/oncogenic occurrence is not_assessed; missing evidence is not measured coverage or observed zero.",
    "genomic_occurrence_not_measured": "A requested genomic-instability/oncogenic occurrence is synthetic, derived, model, proxy, QC-only, inferred, unknown, conflicting, unevaluable, unselected, or otherwise not direct measured eligible evidence.",
    "genomic_mirror_context_only_not_eligible": "D6 terminal and post-discontinuation mirrors are occurrence-local context only and never eligible measured coverage.",
    "genomic_qc_only_not_measurement": "A requested genomic-instability QC record without a whole measured occurrence is inventory only and cannot supply measured coverage.",
    "genomic_assay_qc_only_not_measurement": "A requested genomic-instability assay has QC records but no native measurement observation; QC-only is not measurement.",
    "genomic_assay_no_measurement_observation": "A requested genomic-instability assay has no native measurement observation; assay registration is not measurement.",
    "genomic_unit_id_not_observed": "An inventoried genomic-instability unit has no eligible native occurrence in this domain; arm, stratum, site, assignment, tissue, assay, time, clone, lesion, pathology, terminal, mirror, or source context cannot substitute.",
    **{
        f"genomic_{kind[:-1]}_not_observed": (
            f"An inventoried genomic-instability/oncogenic {kind[:-1]} has no whole native occurrence in this domain; source, model, design, species, population, exposure, arm, role, control, stratum, cohort, site, assignment, unit, tissue, organ, requirement, assay, QC, observation, time, clone, lineage, lesion, pathology, terminal, mirror, and other records cannot be stitched into coverage."
        )
        for kind in GENOMIC_SELECTOR_KINDS
        if kind not in {"unit_ids", "qc_ids", "assay_ids"}
    },
}

_LONGEVITY_NOT_ASSESSED_COVERAGE_CODES = frozenset({
    "longevity_occurrence_not_assessed",
    "longevity_qc_only_not_measurement",
    *(f"longevity_{kind[:-1]}_not_observed" for kind in LONGEVITY_SELECTOR_KINDS),
})
_REGENERATIVE_NOT_ASSESSED_COVERAGE_CODES = frozenset({
    "regenerative_occurrence_not_assessed",
    "regenerative_qc_only_not_measurement",
    *(f"regenerative_{kind[:-1]}_not_observed" for kind in REGENERATIVE_SELECTOR_KINDS),
})
_COMBINATION_NOT_ASSESSED_COVERAGE_CODES = frozenset({
    "combination_occurrence_not_assessed",
    "combination_qc_only_not_measurement",
    *(f"combination_{kind[:-1]}_not_observed" for kind in COMBINATION_SELECTOR_KINDS),
})
_GENOMIC_NOT_ASSESSED_COVERAGE_CODES = frozenset({
    "genomic_occurrence_not_assessed",
    "genomic_qc_only_not_measurement",
    "genomic_assay_qc_only_not_measurement",
    "genomic_assay_no_measurement_observation",
    "genomic_unit_id_not_observed",
    *(f"genomic_{kind[:-1]}_not_observed" for kind in GENOMIC_SELECTOR_KINDS),
})
_DELIVERY_NOT_ASSESSED_COVERAGE_CODES = frozenset({
    "delivery_occurrence_not_assessed",
    "delivery_occurrence_not_selected",
    "delivery_occurrence_not_measured",
    "delivery_qc_only_not_measurement",
    "delivery_assay_qc_only_not_measurement",
    "delivery_assay_no_measurement_observation",
    "delivery_unit_id_not_observed",
    *(f"delivery_{kind[:-1]}_not_observed" for kind in DELIVERY_SELECTOR_KINDS),
})
_REPRODUCTIVE_NOT_ASSESSED_COVERAGE_CODES = frozenset({
    "reproductive_occurrence_not_assessed",
    *(f"reproductive_{kind[:-1]}_not_observed" for kind in REPRODUCTIVE_SELECTOR_KINDS),
})
_PLANT_NOT_ASSESSED_COVERAGE_CODES = frozenset({
    "plant_occurrence_not_assessed",
    "plant_qc_only_not_measurement",
    *(f"plant_{kind[:-1]}_not_observed" for kind in PLANT_SELECTOR_KINDS),
})


@dataclass(frozen=True, slots=True)
class SourcePlan:
    """Single-pass validated source plan shared between preflight and materialization."""

    source_id: str
    schema_id: str
    scope_id: str
    pin: Mapping[str, Any]
    raw_bytes: bytes
    raw_stats: _strict_json.RawJsonStats
    report: Mapping[str, Any]
    raw_accounting: dict[str, int] = field(default_factory=dict)
    domain_plans: dict[str, Any] = field(default_factory=dict)
    adapter_usage: dict[str, Any] = field(default_factory=dict)
    identifier_cache: Mapping[str, Any] | None = None
    extra: dict[str, Any] = field(default_factory=dict)


def _truncate_utf8(value: str, maximum_bytes: int = _MAX_ERROR_TEXT_BYTES) -> str:
    if maximum_bytes <= 0:
        return ""
    pieces: list[str] = []
    prefix_bytes = [0]
    total = 0
    truncated = False
    for char in value:
        encoded = char.encode("utf-8", "backslashreplace")
        if total + len(encoded) > maximum_bytes:
            truncated = True
            break
        pieces.append(encoded.decode("utf-8"))
        total += len(encoded)
        prefix_bytes.append(total)
    if not truncated:
        return "".join(pieces)
    length = len(value)
    suffix_builders = (
        lambda omitted: f"... ({omitted} chars omitted)",
        lambda omitted: f"... ({omitted} omitted)",
        lambda omitted: f"...{omitted}",
        lambda omitted: "...",
    )
    for suffix_builder in suffix_builders:
        for prefix_length in range(len(pieces), -1, -1):
            omitted = length - prefix_length
            suffix = suffix_builder(omitted)
            if prefix_bytes[prefix_length] + len(suffix.encode("utf-8")) <= maximum_bytes:
                return "".join(pieces[:prefix_length]) + suffix
    return "".join(pieces)


def _bounded_repr(value: Any, maximum_bytes: int = _MAX_ERROR_TEXT_BYTES) -> str:
    return _strict_json.bounded_repr(value, max_bytes=maximum_bytes)


def _bounded_key_sample(keys: Sequence[str], *, limit: int = _MAX_ERROR_SAMPLE_KEYS) -> str:
    ordered = sorted(keys)
    shown = [_bounded_repr(key, 64) for key in ordered[:limit]]
    omitted = len(ordered) - len(shown)
    if omitted:
        shown.append(f"... ({omitted} more omitted)")
    return _truncate_utf8(", ".join(shown), _MAX_ERROR_TEXT_BYTES * 2)


def _mapping(value: Any, name: str) -> Mapping[str, Any]:
    if not isinstance(value, Mapping) or any(
        not isinstance(key, str) or _strict_json.contains_surrogate(key) for key in value
    ):
        raise ValueError(f"{name} must be an object with string keys")
    return value


def _sequence(value: Any, name: str) -> Sequence[Any]:
    if isinstance(value, (str, bytes, bytearray)) or not isinstance(value, Sequence):
        raise ValueError(f"{name} must be an array")
    return value


def _keys(
    value: Mapping[str, Any],
    *,
    required: set[str],
    name: str,
    optional: set[str] = frozenset(),
) -> None:
    missing = sorted(required - value.keys())
    unknown = sorted(value.keys() - required - optional)
    if missing:
        raise ValueError(f"{name} is missing required field(s): {_bounded_key_sample(missing)}")
    if unknown:
        raise ValueError(f"{name} has unknown field(s): {_bounded_key_sample(unknown)}")


def _text(value: Any, name: str, *, maximum: int = 200) -> str:
    if not isinstance(value, str) or not value.strip() or _strict_json.contains_surrogate(value):
        raise ValueError(f"{name} must be a nonempty string")
    if len(value) > maximum:
        raise ValueError(f"{name} exceeds {maximum} characters")
    return value


def _boolean(value: Any, name: str) -> bool:
    if type(value) is not bool:
        raise ValueError(f"{name} must be a boolean")
    return value


def _count(value: Any, name: str, *, minimum: int, maximum: int) -> int:
    if type(value) is not int or not minimum <= value <= maximum:
        raise ValueError(f"{name} must be an integer from {minimum} to {maximum}")
    return value


def _string_array(
    value: Any, name: str, *, maximum_items: int = 256, maximum_text: int = 4000,
) -> list[str]:
    items = _sequence(value, name)
    if len(items) > maximum_items:
        raise ValueError(f"{name} exceeds {maximum_items} entries")
    return [_text(item, f"{name}[{index}]", maximum=maximum_text) for index, item in enumerate(items)]


def _id_list(value: Any, name: str, *, max_ids_per_kind: int = 256) -> list[str]:
    items = _string_array(value, name, maximum_items=max_ids_per_kind, maximum_text=200)
    if len(set(items)) != len(items):
        raise ValueError(f"{name} must contain exact unique IDs")
    return sorted(items)


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    return _strict_json._unique_object(pairs)


def _reject_constant(value: str) -> None:
    _strict_json._reject_constant(value)


def _finite_float(value: str) -> float:
    number = float(value)
    if not math.isfinite(number):
        raise ValueError(f"non-finite JSON number is not allowed: {_truncate_utf8(value)}")
    return number


def _json_exact_equal(
    left: Any,
    right: Any,
    *,
    max_nesting: int = 128,
    max_nodes: int = 2_000_000,
) -> bool:
    try:
        stack: list[tuple[Any, Any, int]] = [(left, right, 1)]
        nodes = 0
        while stack:
            current_left, current_right, depth = stack.pop()
            if depth > max_nesting:
                return False
            nodes += 1
            if nodes > max_nodes:
                return False
            if isinstance(current_left, Mapping):
                if not isinstance(current_right, Mapping) or len(current_left) != len(current_right):
                    return False
                for key, value in current_left.items():
                    if not isinstance(key, str) or key not in current_right:
                        return False
                    stack.append((value, current_right[key], depth + 1))
                continue
            if isinstance(current_left, (list, tuple)):
                if (
                    not isinstance(current_right, (list, tuple))
                    or len(current_left) != len(current_right)
                ):
                    return False
                stack.extend(zip(current_left, current_right, [depth + 1] * len(current_left), strict=True))
                continue
            if current_left is None or current_right is None:
                if current_left is not None or current_right is not None:
                    return False
                continue
            if isinstance(current_left, bool) or isinstance(current_right, bool):
                if not (
                    isinstance(current_left, bool)
                    and isinstance(current_right, bool)
                    and current_left is current_right
                ):
                    return False
                continue
            if isinstance(current_left, str):
                if not isinstance(current_right, str) or current_left != current_right:
                    return False
                continue
            if isinstance(current_left, (int, float, Decimal)):
                if type(current_left) is not type(current_right) or current_left != current_right:
                    return False
                continue
            return False
        return True
    except (TypeError, ValueError, KeyError, OverflowError, RecursionError, ArithmeticError):
        return False


def _cached_plan_current_report(
    document: Any,
    cached_plan: Mapping[str, Any],
    source_id: str,
    scope_id: str,
    pin: Any,
    label: str,
) -> Mapping[str, Any]:
    if not isinstance(document, Mapping):
        raise ValueError(f"source {source_id} {label} report must be a JSON object")
    if not isinstance(cached_plan, Mapping):
        raise ValueError(f"source {source_id} {label} cached plan must be an object")
    if not isinstance(scope_id, str):
        raise ValueError(f"source {source_id} {label} scope_id must be a string")
    if cached_plan.get("source_id") != source_id or not isinstance(cached_plan.get("source_id"), str):
        raise ValueError(f"source {source_id} {label} cached plan source_id does not match current source")
    if cached_plan.get("scope_id") != scope_id or not isinstance(cached_plan.get("scope_id"), str):
        raise ValueError(f"source {source_id} {label} cached plan scope_id does not match current scope")
    if document.get("scope_id") != scope_id:
        raise ValueError(f"source {source_id} {label} document scope_id does not match current scope")
    if not isinstance(pin, Mapping):
        raise ValueError(f"source {source_id} {label} current pin must be an object")
    cached_pin = cached_plan.get("pin")
    if not isinstance(cached_pin, Mapping):
        raise ValueError(f"source {source_id} {label} cached plan pin must be an object")
    for pin_name, pin_value in (("current pin", pin), ("cached plan pin", cached_pin)):
        bytes_value = pin_value.get("bytes")
        sha_value = pin_value.get("sha256")
        path_value = pin_value.get("path")
        if type(bytes_value) is not int or bytes_value < 0:
            raise ValueError(
                f"source {source_id} {label} {pin_name} bytes must be a nonnegative integer"
            )
        if not isinstance(sha_value, str) or SHA256_RE.fullmatch(sha_value) is None:
            raise ValueError(
                f"source {source_id} {label} {pin_name} sha256 must be 64 lowercase hexadecimal characters"
            )
        if path_value is not None and not isinstance(path_value, str):
            raise ValueError(f"source {source_id} {label} {pin_name} path must be a string")
    if not _json_exact_equal(pin, cached_pin):
        raise ValueError(f"source {source_id} {label} cached plan pin does not match current pin")
    if "native_report" not in cached_plan:
        raise ValueError(f"source {source_id} {label} cached plan is missing native_report")
    cached_report = cached_plan["native_report"]
    if cached_report is document:
        return document
    if not isinstance(cached_report, Mapping):
        raise ValueError(
            f"source {source_id} {label} cached plan native_report must be an object"
        )
    if not _json_exact_equal(cached_report, document):
        raise ValueError(
            f"source {source_id} {label} cached plan native_report does not match current document"
        )
    return document


def _pointer_token(value: str) -> str:
    return value.replace("~", "~0").replace("/", "~1")


def _source_ref(source: Mapping[str, Any], pointer: str) -> dict[str, str]:
    return {
        "source_id": source["source_id"],
        "sha256": source["sha256"],
        "json_pointer": pointer,
    }


def _domain_ref(source: Mapping[str, Any], domain: Mapping[str, Any]) -> dict[str, str]:
    return _source_ref(source, domain["json_pointer"])


def _native_declaration(source: Mapping[str, Any], domain: Mapping[str, Any]) -> dict[str, Any]:
    gate = domain["native_gate"]
    return {
        "source_ref": _domain_ref(source, domain),
        "native_status": domain["evidence_status"],
        "native_statuses": copy.deepcopy(domain["native_statuses"]),
        "native_gate_name": None if gate is None else gate["name"],
        "native_gate_pointer": None if gate is None else gate["json_pointer"],
        "native_gate_passed": None if gate is None else gate["gate_passed"],
    }


def _base_source(
    source_id: str,
    schema_id: str,
    kind_field: str,
    kind: str,
    pin: Mapping[str, Any],
    scope_id: str,
) -> dict[str, Any]:
    return {
        "source_id": source_id,
        "schema_id": schema_id,
        kind_field: kind,
        "bytes": pin["bytes"],
        "sha256": pin["sha256"],
        "scope_id": scope_id,
        "scope_provenance": "declared_unverified",
        "scope_authenticated": False,
    }


def _entry_native_status(entry: Mapping[str, Any]) -> str:
    status = entry["status"]
    if status in ("not_assessed", "insufficient"):
        return status
    if entry["provenance"]["record_kind"] == "synthetic":
        return "synthetic_only"
    return status


def _measured_domain(
    ledger_key: str,
    domain: str,
    gate_name: str,
    ledger: Mapping[str, Any],
    gates: Mapping[str, Any],
    identifiers: dict[str, list[str]],
    id_statuses: list[dict[str, Any]],
) -> dict[str, Any]:
    native_entry = ledger[ledger_key]
    gate = gates[gate_name]
    entries = native_entry if isinstance(native_entry, list) else [native_entry]
    native_statuses = sorted({
        f"{_entry_native_status(entry)}|record_kind={entry['provenance']['record_kind']}"
        for entry in entries
    })
    return {
        "domain": domain,
        "json_pointer": f"/evidence_ledger/{ledger_key}",
        "evidence_status": gate["evidence_status"],
        "native_statuses": native_statuses,
        "identifier_inventory": identifiers,
        "native_identifier_statuses": id_statuses,
        "native_gate": {
            "name": gate_name,
            "json_pointer": f"/evidence_gates/{gate_name}",
            "gate_passed": gate[
                "gate_passed_for_research_parameterization"
                if gate_name in CALIBRATION_GATE_NAMES.values()
                else "gate_passed_for_research_evidence"
            ],
        },
        "native_evidence_snapshot": copy.deepcopy(native_entry),
        "native_gate_snapshot": copy.deepcopy(gate),
    }


def _empirical_domain(
    domain: str,
    gate: Mapping[str, Any],
    identifiers: dict[str, list[str]],
    id_statuses: list[dict[str, Any]],
    evidence_snapshot: Mapping[str, Any],
) -> dict[str, Any]:
    pointer = f"/evidence_gates/{_pointer_token(domain)}"
    occurrence_statuses = sorted({
        f"{item['status']}|record_kind={item['record_kind']}"
        for item in id_statuses
    })
    if not occurrence_statuses:
        occurrence_statuses = [f"{gate['evidence_status']}|record_kind=unavailable"]
    return {
        "domain": domain,
        "json_pointer": pointer,
        "evidence_status": gate["evidence_status"],
        "native_statuses": occurrence_statuses,
        "identifier_inventory": identifiers,
        "native_identifier_statuses": id_statuses,
        "native_gate": {
            "name": domain,
            "json_pointer": pointer,
            "gate_passed": gate["gate_passed_for_research_evidence"],
        },
        "native_evidence_snapshot": copy.deepcopy(evidence_snapshot),
        "native_gate_snapshot": copy.deepcopy(gate),
    }


def _empirical_unit_statuses(entry: Mapping[str, Any], key: str, pointer: str) -> list[dict[str, Any]]:
    record_kind = entry["provenance"]["record_kind"]
    if entry["status"] in ("not_assessed", "insufficient"):
        status = entry["status"]
    else:
        status = "measured_declared" if record_kind == "measured" else "synthetic_declared"
    return [
        {
            "id_kind": "unit_id",
            "id": row["unit_id"],
            "status": status,
            "record_kind": record_kind,
            "json_pointer": f"/evidence_ledger/{pointer}/{key}/{index}/unit_id",
        }
        for index, row in enumerate(entry[key])
    ]


def _coverage_eligibility_fields(
    native_status: str,
    eligible: bool,
    codes: Sequence[str],
    coverage_status: str,
) -> dict[str, Any]:
    return {
        "native_empirical_status": native_status,
        "coverage_eligible": bool(eligible),
        "coverage_status": coverage_status,
        "coverage_ineligibility_codes": sorted(set(codes)),
    }


def _native_coverage_eligibility_blocks(items: Sequence[Mapping[str, Any]]) -> list[tuple[str, str, str]]:
    """Return fail-closed blocks for requested IDs that are ineligible for gate coverage."""
    groups: dict[tuple[str, str], list[Mapping[str, Any]]] = {}
    for item in items:
        groups.setdefault((item["id_kind"], item["id"]), []).append(item)
    blocks: dict[str, tuple[str, str, str]] = {}
    for (_id_kind, _identifier), entries in groups.items():
        if any(
            item.get("coverage_eligible") is True
            and item["status"] in _NATIVE_MEASURED_IDENTIFIER_STATUSES
            for item in entries
        ):
            continue
        codes = sorted({
            code
            for item in entries
            for code in item.get("coverage_ineligibility_codes", ())
        })
        for code in codes:
            reason = _NATIVE_COVERAGE_ELIGIBILITY_REASONS.get(
                code, f"Requested native identifier is coverage-ineligible: {code}."
            )
            blocks[code] = ("blocked_insufficient", code, reason)
    return sorted(blocks.values(), key=lambda block: (STATUS_PRECEDENCE[block[0]], block[1]))


def _native_identifier_blocks(
    items: Sequence[Mapping[str, Any]], *, eligible_over_context: bool = False,
) -> list[tuple[str, str, str]]:
    """Return fail-closed blocks without letting same-source context-only mirrors poison eligible occurrences."""
    blocks: dict[str, tuple[str, str, str]] = {}
    # M2.2: key eligible_ids by (source_id, id_kind, id) and suppress ONLY context-only statuses on that source.
    eligible_ids = {
        (item.get("source_id", ""), item["id_kind"], item["id"])
        for item in items
        if eligible_over_context
        and item.get("coverage_eligible") is True
        and item.get("native_empirical_status") in _NATIVE_MEASURED_IDENTIFIER_STATUSES
    }
    for item in items:
        native_status = item["status"]
        if native_status in _NATIVE_MEASURED_IDENTIFIER_STATUSES:
            continue
        if (
            eligible_over_context
            and native_status in _CONTEXT_ONLY_NATIVE_STATUSES
            and (item.get("source_id", ""), item["id_kind"], item["id"]) in eligible_ids
        ):
            continue
        block = _NATIVE_IDENTIFIER_BLOCKS.get(native_status)
        if block is None:
            block = (
                "blocked_unevaluable",
                "native_identifier_status_not_measured",
                f"Requested native identifier status {native_status!r} is not an accepted measured status.",
            )
        blocks[block[1]] = block
    return sorted(blocks.values(), key=lambda block: (STATUS_PRECEDENCE[block[0]], block[1]))


def _id_gap_strings(
    requirement: Mapping[str, Any],
    missing: Mapping[str, list[str]],
    kinds: Sequence[str],
) -> list[str]:
    labels = {
        "region_ids": "region_id", "locus_ids": "locus_id", "axis_ids": "axis_id",
        "feature_ids": "feature_id", "cell_type_ids": "cell_type_id", "perturbation_ids": "perturbation_id",
        "endpoint_ids": "endpoint_id", "outcome_ids": "outcome_id", "unit_ids": "unit_id", "assay_ids": "assay_id",
        "organ_ids": "organ_id", "analyte_ids": "analyte_id", "antigen_ids": "antigen_id", "matrix_ids": "matrix_id",
        "parent_ids": "parent_id", "mating_ids": "mating_id", "pregnancy_ids": "pregnancy_id",
        "birth_cohort_ids": "birth_cohort_id", "conceptus_ids": "conceptus_id", "offspring_ids": "offspring_id",
        "generation_ids": "generation_id", "support_episode_ids": "support_episode_id",
        "donor_ids": "donor_id", "founder_ids": "founder_id", "culture_ids": "culture_id",
        "assignment_cluster_ids": "assignment_cluster_id", "lineage_ids": "lineage_id",
        "clonal_cycle_ids": "clonal_cycle_id", "explant_ids": "explant_id", "propagule_ids": "propagule_id",
        "cross_ids": "cross_id", "seed_ids": "seed_id", "qc_ids": "qc_id",
    }
    selectors_map = requirement.get("selectors")
    return sorted({
        f"{labels.get(kind, kind[:-1])}:{identifier}"
        for kind in kinds
        for identifier in missing.get(kind, ())
        if identifier in (
            selectors_map.get(kind, ()) if isinstance(selectors_map, Mapping) else requirement.get(kind, ())
        )
    })


def _strict_json_serialized_size(
    value: Any,
    level: int = 0,
    canonical_number: Callable[[Any], str] = _strict_json.canonical_number,
    *,
    compact: bool = False,
) -> int:
    """Exact UTF-8 byte size of encoded report without the trailing newline."""
    if compact:
        writer = _strict_json.CanonicalSizeWriter(None, ensure_ascii=False, indent=None, label="cross-model safety ledger")
        _strict_json.emit_canonical(value, writer)
        return writer.finish()

    token_cache: dict[str, int] = {}
    container_cache: dict[tuple[int, int], int] = {}

    def token_size(text: str) -> int:
        cached = token_cache.get(text)
        if cached is None:
            cached = len(json.dumps(text, allow_nan=False).encode("utf-8"))
            if len(text) <= 512:
                token_cache[text] = cached
        return cached

    def emit_size(item: Any, depth: int) -> int:
        if item is None:
            return 4
        if item is True:
            return 4
        if item is False:
            return 5
        if isinstance(item, Decimal):
            return len(canonical_number(item).encode("utf-8"))
        if type(item) is int:
            return len(str(item))
        if type(item) is float:
            return len(json.dumps(item, allow_nan=False).encode("utf-8"))
        if isinstance(item, str):
            return token_size(item)
        if isinstance(item, Mapping):
            cache_key = (id(item), depth)
            cached = container_cache.get(cache_key)
            if cached is not None:
                return cached
            if any(not isinstance(key, str) for key in item):
                raise ValueError("cross-model safety ledger object keys must be strings")
            if not item:
                return 2
            total = 2
            for index, key in enumerate(sorted(item)):
                if index:
                    total += 2
                total += 2 * (depth + 1)
                total += token_size(key)
                total += 2
                total += emit_size(item[key], depth + 1)
            total += 1 + 2 * depth + 1
            container_cache[cache_key] = total
            return total
        if isinstance(item, Sequence) and not isinstance(item, (str, bytes, bytearray)):
            cache_key = (id(item), depth)
            cached = container_cache.get(cache_key)
            if cached is not None:
                return cached
            if not item:
                return 2
            total = 2
            for index, child in enumerate(item):
                if index:
                    total += 2
                total += 2 * (depth + 1)
                total += emit_size(child, depth + 1)
            total += 1 + 2 * depth + 1
            container_cache[cache_key] = total
            return total
        raise ValueError(f"unsupported cross-model safety ledger value type: {type(item).__name__}")

    return emit_size(value, level)


def _encode_exposure_aware(
    report: Mapping[str, Any],
    canonical_number: Callable[[Any], str] = _strict_json.canonical_number,
    *,
    max_bytes: int | None = None,
    compact: bool = False,
) -> bytes:
    """Encode ledger canonically via ``_strict_json.CanonicalWriter`` (M3.2)."""
    limit = LedgerConfig().max_output_bytes if max_bytes is None else max_bytes
    if compact:
        return _strict_json.encode_canonical_json(
            report,
            max_bytes=limit,
            ensure_ascii=False,
            indent=None,
            trailing_newline=True,
            label="cross-model safety ledger",
        )
    writer = _strict_json.CanonicalWriter(
        limit,
        ensure_ascii=True,
        indent=2,
        label="cross-model safety ledger",
    )
    pending: list[tuple[Any, ...]] = [("value", report, 1)]
    exhausted = object()
    while pending:
        entry = pending.pop()
        action = entry[0]
        if action == "raw":
            writer.write(entry[1])
            continue
        if action in ("mapping_items", "sequence_items"):
            iterator: Iterator[Any] = entry[1]
            depth: int = entry[2]
            index: int = entry[3]
            item = next(iterator, exhausted)
            if item is exhausted:
                continue
            pending.append((action, iterator, depth, index + 1))
            if action == "mapping_items":
                key, child = item
                writer.check_string(key, extra_bytes=2 + (1 if index else 0))
                key_bytes = writer.encode_string(key, "object key", is_key=True)
                prefix = (b",\n" if index else b"") + writer.indent_bytes(depth) + key_bytes + b": "
                pending.append(("value", child, depth + 1))
                pending.append(("raw", prefix))
            else:
                pending.append(("value", item, depth + 1))
                prefix = (b",\n" if index else b"") + writer.indent_bytes(depth)
                pending.append(("raw", prefix))
            continue
        current, depth = entry[1], entry[2]
        if current is None:
            writer.write(b"null")
        elif current is True:
            writer.write(b"true")
        elif current is False:
            writer.write(b"false")
        elif isinstance(current, Decimal):
            writer.write(canonical_number(current).encode("utf-8"))
        elif type(current) is int:
            writer.write(str(current).encode("ascii"))
        elif type(current) is float:
            writer.write(json.dumps(current, allow_nan=False).encode("ascii"))
        elif isinstance(current, str):
            writer.check_string(current)
            writer.write(writer.encode_string(current, "string value"))
        elif isinstance(current, Mapping):
            if any(not isinstance(key, str) for key in current):
                raise ValueError("cross-model safety ledger object keys must be strings")
            if not current:
                writer.write(b"{}")
                continue
            items = iter([(key, current[key]) for key in sorted(current)])
            writer.write(b"{\n")
            pending.append(("raw", b"\n" + writer.indent_bytes(depth - 1) + b"}"))
            pending.append(("mapping_items", items, depth, 0))
        elif isinstance(current, Sequence) and not isinstance(current, (str, bytes, bytearray)):
            if not current:
                writer.write(b"[]")
                continue
            writer.write(b"[\n")
            pending.append(("raw", b"\n" + writer.indent_bytes(depth - 1) + b"]"))
            pending.append(("sequence_items", iter(current), depth, 0))
        else:
            raise ValueError(f"unsupported cross-model safety ledger value type: {type(current).__name__}")
    writer.write(b"\n")
    return writer.finish()


def _schema_source_parts(
    source_id: str,
    schema_id: str,
    analysis_kind_field: str,
    analysis_kind: str,
    pin: Mapping[str, Any],
    scope_id: str,
    fields: Mapping[str, Any],
) -> tuple[dict[str, Any], Mapping[str, Any]]:
    base = _base_source(
        source_id, schema_id, analysis_kind_field, analysis_kind, pin, scope_id,
    )
    return base, fields


def _schema_source_result(
    base: Mapping[str, Any], fields: Mapping[str, Any],
) -> dict[str, Any]:
    result = dict(base)
    result.update(fields)
    return result


def _schema_symbolic_object_size(
    entries: Sequence[tuple[str, Any]],
    level: int,
    canonical_number: Callable[[Any], str] = _strict_json.canonical_number,
) -> int:
    if not entries:
        return 2
    total = 2
    for index, (key, value) in enumerate(sorted(entries, key=lambda item: item[0])):
        if index:
            total += 2
        total += 2 * (level + 1)
        total += _strict_json_serialized_size(key, 0, canonical_number)
        total += 2
        total += _strict_json_serialized_size(value, level + 1, canonical_number)
    return total + 1 + 2 * level + 1


def _schema_json_stats(
    value: Any,
    config_spec: Mapping[str, Any],
    ledger_config: LedgerConfig,
    *,
    source_id: str | None = None,
) -> tuple[int, int, int]:
    label = config_spec["raw_label"]
    prefix = f"source {source_id}: " if source_id else ""
    node_limit = ledger_config.by_const_name(config_spec["json_nodes"])
    nesting_limit = ledger_config.by_const_name(config_spec["json_nesting"])
    string_limit = ledger_config.by_const_name(config_spec["json_string_bytes"])
    nodes = 0
    max_depth = 0
    string_bytes = 0
    stack: list[tuple[str, Any, int]] = [("seq", iter((value,)), 0)]
    while stack:
        kind, it, parent_depth = stack[-1]
        try:
            item = next(it)
        except StopIteration:
            stack.pop()
            continue
        if kind == "map":
            key, current = item
            if isinstance(key, str):
                string_bytes += len(key.encode("utf-8"))
                if string_bytes > string_limit:
                    raise ValueError(
                        f"{prefix}{label} raw JSON string bytes exceed {string_limit} (used {string_bytes})"
                    )
        else:
            current = item
        depth = parent_depth + 1
        nodes += 1
        if nodes > node_limit:
            raise ValueError(f"{prefix}{label} raw JSON nodes exceed {node_limit} (used {nodes})")
        if depth > max_depth:
            max_depth = depth
        if depth > nesting_limit:
            raise ValueError(f"{prefix}{label} raw JSON nesting exceeds {nesting_limit} (used {depth})")
        if isinstance(current, str):
            string_bytes += len(current.encode("utf-8"))
            if string_bytes > string_limit:
                raise ValueError(
                    f"{prefix}{label} raw JSON string bytes exceed {string_limit} (used {string_bytes})"
                )
        elif isinstance(current, Mapping):
            stack.append(("map", iter(current.items()), depth))
        elif isinstance(current, Sequence) and not isinstance(current, (str, bytes, bytearray)):
            stack.append(("seq", iter(current), depth))
    return nodes, max_depth, string_bytes


def _sequence_length(document: Mapping[str, Any], key: str) -> int:
    items = document.get(key)
    if isinstance(items, Sequence) and not isinstance(items, (str, bytes, bytearray)):
        return len(items)
    return 0


def _raw_structural_work(
    document: Mapping[str, Any],
    config_spec: Mapping[str, Any],
    ledger_config: LedgerConfig,
    *,
    source_id: str | None = None,
) -> tuple[int, int]:
    label = config_spec["raw_label"]
    prefix = f"source {source_id}: " if source_id else ""
    registry_items = sum(
        _sequence_length(document, key) for key in config_spec["raw_registry_keys"]
    )
    registry_limit = ledger_config.by_const_name(config_spec["raw_registry_items"])
    if registry_items > registry_limit:
        raise ValueError(
            f"{prefix}{label} raw registry items exceed {registry_limit} (used {registry_items}) before native validation"
        )
    arms = document.get("arms", ())
    arm_units: dict[Any, int] = {}
    if isinstance(arms, Sequence) and not isinstance(arms, (str, bytes, bytearray)):
        for arm in arms:
            if not isinstance(arm, Mapping):
                continue
            arm_id = arm.get("arm_id")
            if config_spec["raw_validate_arm_ids"] and arm_id is not None and not isinstance(arm_id, str):
                raise ValueError(f"{prefix}{label} raw arm_id must be a string")
            arm_units[arm_id] = _sequence_length(arm, "analyzed_unit_ids")
    schedule_work = 0
    requirements = document.get("requirements", ())
    if isinstance(requirements, Sequence) and not isinstance(requirements, (str, bytes, bytearray)):
        for requirement in requirements:
            if isinstance(requirement, Mapping):
                requirement_arm_id = requirement.get("arm_id")
                if (
                    config_spec["raw_validate_arm_ids"]
                    and requirement_arm_id is not None
                    and not isinstance(requirement_arm_id, str)
                ):
                    raise ValueError(f"{prefix}{label} raw requirement arm_id must be a string")
                schedule_work += _sequence_length(requirement, "schedule") * max(
                    1, arm_units.get(requirement_arm_id, 0),
                )
    occurrence_work = sum(
        _sequence_length(document, key) for key in config_spec["raw_occurrence_keys"]
    ) * (
        1 + _sequence_length(document, "assays") + _sequence_length(document, "qc_records")
    ) + schedule_work
    structure_limit = ledger_config.by_const_name(config_spec["raw_structure_work"])
    if occurrence_work > structure_limit:
        raise ValueError(
            f"{prefix}{label} raw structural/work bound exceeds {structure_limit} (used {occurrence_work}) before native validation"
        )
    return registry_items, occurrence_work


class _Sha256StreamingWriter(_strict_json._BaseCanonicalWriter):
    def __init__(self, *, ensure_ascii: bool = True) -> None:
        super().__init__(max_bytes=None, ensure_ascii=ensure_ascii, indent=None, label="identifier_cache")
        self._hasher = hashlib.sha256()

    def check_bytes(self, count: int) -> None:
        return None

    def write(self, chunk: bytes) -> None:
        self._hasher.update(chunk)

    def write_zeros(self, count: int) -> None:
        if count > 0:
            self._hasher.update(b"0" * count)

    def check_string(self, value: str, *, extra_bytes: int = 0) -> None:
        return None

    def hexdigest(self) -> str:
        return self._hasher.hexdigest()


def _schema_context_id(
    prefix: str,
    value: Any,
    source_sha256: str,
    canonical_json: Callable[[Any], bytes] | None = None,
) -> str:
    preimage = {"source_sha256": source_sha256, "context": value}
    if canonical_json is None:
        encoded = _strict_json.encode_canonical_json(preimage, ensure_ascii=False, indent=None)
    else:
        encoded = canonical_json(preimage)
    return f"{prefix}:{hashlib.sha256(encoded).hexdigest()}"


def _status_list_serialized_size_from_account(
    status_bytes_sum: int, status_count: int, list_level: int,
) -> int:
    if not status_count:
        return 2
    return status_bytes_sum + (2 * list_level + 4) * status_count + (2 * list_level + 2)


def enforce_schema_aggregate_preflight(
    resources: Sequence[Mapping[str, Any]],
    schema_config: Mapping[str, Any],
    ledger_config: LedgerConfig,
) -> None:
    label = schema_config["aggregate_label"]
    status_limit = ledger_config.by_const_name(schema_config["status_records"])
    status_records = sum(item["preflight_status_records"]["used"] for item in resources)
    if status_records > status_limit:
        raise ValueError(f"aggregate {label} adapter status records exceed {status_limit} (used {status_records})")
    work_limit = ledger_config.by_const_name(schema_config["status_work"])
    status_work = sum(item["preflight_status_work"]["used"] for item in resources)
    if status_work > work_limit:
        raise ValueError(f"aggregate {label} adapter status work exceeds {work_limit} (used {status_work})")
    serialized_limit = ledger_config.by_const_name(schema_config["serialized_bound"])
    serialized_lower_bound = sum(item["serialized_lower_bound_bytes"]["used"] for item in resources)
    if serialized_lower_bound > serialized_limit:
        raise ValueError(
            f"aggregate {label} adapter serialized lower bound exceeds {serialized_limit} (used {serialized_lower_bound})"
        )
    for key, limit_name in schema_config.get("aggregate_resource_limits", {}).items():
        used = sum(item[key]["used"] for item in resources)
        limit = ledger_config.by_const_name(limit_name)
        if used > limit:
            raise ValueError(f"aggregate {label} adapter {key} exceeds {limit} (used {used})")
    nesting_name = schema_config.get("json_nesting")
    if nesting_name is not None:
        nesting_limit = ledger_config.by_const_name(nesting_name)
        max_nesting = max((item["json_nesting"]["used"] for item in resources), default=0)
        if max_nesting > nesting_limit:
            raise ValueError(
                f"aggregate {label} adapter json_nesting exceeds {nesting_limit} (used {max_nesting})"
            )


def _to_v2_compact_source(
    result: Mapping[str, Any],
    report: Mapping[str, Any],
    registry_fields: Sequence[str],
    *,
    drop_fields: Sequence[str],
) -> dict[str, Any]:
    source_sha = result["sha256"]
    domains_v2: list[dict[str, Any]] = []
    id_index: dict[str, Any] = {}
    domain_gates: dict[str, Any] = {}
    for dom in result.get("native_domains", ()):
        statuses_v2: list[dict[str, Any]] = []
        for st in dom.get("native_identifier_statuses", ()):
            ctx = st.get("native_occurrence_context")
            st_copy = {k: v for k, v in st.items() if k != "native_occurrence_context"}
            if isinstance(ctx, Mapping):
                ptr = ctx.get("native_occurrence_pointer") or st.get("json_pointer")
                cid = _schema_context_id(
                    "context",
                    {"pointer": ptr, "occurrence_id": st.get("native_occurrence_id")},
                    source_sha,
                )
                st_copy["context_id"] = cid
                if ptr is not None:
                    st_copy["native_occurrence_context_pointer"] = ptr
            statuses_v2.append(st_copy)
        dom_copy: dict[str, Any] = {
            "domain": dom["domain"],
            "json_pointer": dom["json_pointer"],
            "evidence_status": dom["evidence_status"],
            "native_statuses": dom["native_statuses"],
            "identifier_inventory": dom["identifier_inventory"],
            "native_identifier_statuses": statuses_v2,
            "native_gate": dom["native_gate"],
        }
        for count_key in (
            "native_selector_occurrence_count",
            "native_selector_status_count",
            "native_identifier_record_count",
        ):
            if count_key in dom:
                dom_copy[count_key] = dom[count_key]
        domains_v2.append(dom_copy)
        id_index[dom["domain"]] = dom["identifier_inventory"]
        domain_gates[dom["domain"]] = {
            "evidence_status": dom["evidence_status"],
            "native_gate": dom["native_gate"],
        }
    drop_set = set(drop_fields)
    compact = {k: v for k, v in result.items() if k not in drop_set}
    compact["native_domains"] = domains_v2
    if compact.get("native_scope") is None:
        compact["native_scope"] = copy.deepcopy(report.get("research_scope") or report.get("scope"))
    compact["native_scope_key"] = report.get("scope_key") or result["schema_id"]
    compact["native_registry_counts"] = {
        field: len(report[field])
        for field in registry_fields
        if field in report and isinstance(report[field], Sequence)
    }
    compact["native_domain_gates"] = domain_gates
    compact["native_identifier_index"] = id_index
    return compact
